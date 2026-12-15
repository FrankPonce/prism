# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""PRISM GUARDIAN: resource-safe experimental execution (provider-agnostic, with a mock backend).

Lifecycle of a guarded run (each phase needs the previous one):
  preflight -> local-smoke -> approved -> provisioned -> remote-smoke -> full-run -> cleanup -> verified -> disarmed

Pieces:
- `preflight`: interpreter, modules, disk, memory, environment variable *names*, credential expiry.
- `estimate`: runtime and cost including setup, idle and storage billing; recommends a hard deadline at
  about twice the honest estimate (historical lesson: limits sized to optimistic estimates cut runs off).
- `start_run`: creates the run state with an idempotency key; refuses a duplicate active run and refuses
  paid work without a named human approver.
- `heartbeat` and `scan_log`: progress signals, plus detection of OOM, NaN, disk-full, kills, tracebacks and
  missing checkpoints.
- `watchdog_tick`: run by a separate process (not the agent session). On deadline, stalled heartbeat or
  projected overspend it deletes every billable resource, then asks the provider to list what still bills.
  It disarms only when that list is empty; otherwise it stays armed and writes an ALERT file.
- `MockBackend`: a file-backed fake provider with injectable faults, for tests and rehearsals.

Real providers: write an adapter implementing `Backend` only after reading the provider's official
documentation on resource lifecycle and billing. Powering off is not deleting: many providers keep
billing for stopped instances, attached volumes, snapshots, reserved IPs or storage.
"""
from __future__ import annotations

import datetime as _dt
import importlib.util
import os
import re
import shutil
import sys

from .common import Report, load_json, now_utc, parse_time, write_json

PHASES = ("preflight", "local-smoke", "approved", "provisioned", "remote-smoke", "full-run", "cleanup", "verified",
          "disarmed")
ACTIVE = ("preflight", "local-smoke", "approved", "provisioned", "remote-smoke", "full-run", "cleanup")
AGENT_NAMES = ("claude", "assistant", "agent", "codex", "gpt", "gemini", "astra", "auto", "watchdog")


class GuardianRefused(Exception):
    pass


class CredentialsExpired(Exception):
    pass


# ---------------------------------------------------------------- backends
class Backend:
    """Provider interface. Every method must reflect the provider's own view, never a local guess."""

    def provision(self, run_id: str, spec: dict) -> list:
        raise NotImplementedError

    def delete(self, resource_id: str) -> None:
        raise NotImplementedError

    def list_billable(self, run_id: str) -> list:
        raise NotImplementedError

    def billed_total(self, run_id: str) -> float:
        raise NotImplementedError


class MockBackend(Backend):
    """File-backed fake provider. Faults: delete_fails, expired_credentials, orphan_volume, stop_still_bills."""

    def __init__(self, path: str, faults=()):
        self.path = path
        self.faults = set(faults)
        if not os.path.exists(path):
            write_json(path, {"resources": {}, "billed": {}, "counter": 0})

    def _load(self):
        return load_json(self.path)

    def _save(self, data):
        write_json(self.path, data)

    def _auth(self):
        if "expired_credentials" in self.faults:
            raise CredentialsExpired("mock provider: credentials expired")

    def provision(self, run_id, spec):
        self._auth()
        data = self._load()
        made = []
        kinds = ["instance"] + (["volume"] if spec.get("volume_gb") else [])
        for kind in kinds:
            data["counter"] += 1
            rid = f"{kind}-{data['counter']}"
            data["resources"][rid] = {"run_id": run_id, "kind": kind, "state": "running"}
            made.append({"id": rid, "kind": kind})
        self._save(data)
        return made

    def stop(self, resource_id):
        self._auth()
        data = self._load()
        data["resources"][resource_id]["state"] = "stopped"
        self._save(data)

    def delete(self, resource_id):
        self._auth()
        if "delete_fails" in self.faults:
            raise RuntimeError(f"mock provider: delete of {resource_id} failed (HTTP 500)")
        data = self._load()
        res = data["resources"].get(resource_id)
        if res is None:
            return
        res["state"] = "deleted"
        if res["kind"] == "instance" and "orphan_volume" in self.faults:
            # Mirrors a real incident: deleting an instance left its OS volume attached and billing.
            data["counter"] += 1
            data["resources"][f"volume-orphan-{data['counter']}"] = {"run_id": res["run_id"], "kind": "volume",
                                                                    "state": "running"}
            self.faults.discard("orphan_volume")
        self._save(data)

    def list_billable(self, run_id):
        self._auth()
        out = []
        for rid, res in sorted(self._load()["resources"].items()):
            if res["run_id"] != run_id or res["state"] == "deleted":
                continue
            if res["state"] == "stopped" and res["kind"] == "instance" and "stop_still_bills" not in self.faults:
                continue
            out.append({"id": rid, "kind": res["kind"], "state": res["state"]})
        return out

    def billed_total(self, run_id):
        return float(self._load()["billed"].get(run_id, 0.0))

    def set_billed(self, run_id, amount):
        data = self._load()
        data["billed"][run_id] = amount
        self._save(data)


# ---------------------------------------------------------------- preflight and estimates
def available_memory_bytes() -> int | None:
    try:
        if sys.platform == "win32":
            import ctypes

            class MEMSTAT(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMSTAT()
            m.dwLength = ctypes.sizeof(MEMSTAT)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return int(m.ullAvailPhys)
            return None
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError):
        return None


def preflight(req: dict, now: _dt.datetime | None = None) -> Report:
    """req keys (all optional): python_min "3.10", modules [..], disk_path, disk_free_gb, memory_gb,
    env_vars [names], credentials_expire_at ISO, deadline_minutes."""
    r = Report("guardian-preflight")
    now = now or _dt.datetime.now(_dt.timezone.utc)
    if req.get("python_min"):
        need = tuple(int(x) for x in str(req["python_min"]).split("."))
        if sys.version_info[:len(need)] < need:
            r.error("PYTHON_TOO_OLD", f"Python {sys.version.split()[0]} < {req['python_min']} "
                    f"(interpreter: {sys.executable})")
    for mod in req.get("modules", []):
        if importlib.util.find_spec(mod) is None:
            r.error("MODULE_MISSING", f"module {mod!r} not importable in {sys.executable}")
    if req.get("disk_free_gb") is not None:
        free = shutil.disk_usage(req.get("disk_path", ".")).free / 1e9
        if free < float(req["disk_free_gb"]):
            r.error("DISK", f"{free:.1f} GB free, {req['disk_free_gb']} GB needed (checkpoints, logs, caches)")
    if req.get("memory_gb") is not None:
        avail = req.get("_available_memory_bytes", available_memory_bytes())
        if avail is None:
            r.warn("MEMORY_UNKNOWN", "could not read available memory; check by hand")
        elif avail / 1e9 < float(req["memory_gb"]):
            r.error("MEMORY", f"{avail / 1e9:.1f} GB available, {req['memory_gb']} GB needed")
    for name in req.get("env_vars", []):
        if not os.environ.get(name):
            r.error("ENV_MISSING", f"environment variable {name} is not set (value never printed)")
    if req.get("credentials_expire_at"):
        exp = parse_time(req["credentials_expire_at"])
        end = now + _dt.timedelta(minutes=float(req.get("deadline_minutes", 0)) + 30)
        if exp is None:
            r.error("CREDENTIALS_EXPIRY", "credentials_expire_at is not ISO-8601")
        elif exp <= now:
            r.error("CREDENTIALS_EXPIRED", "credentials already expired: cleanup would fail")
        elif exp < end:
            r.error("CREDENTIALS_EXPIRE_DURING_RUN", "credentials expire before the deadline plus cleanup margin; "
                    "the watchdog would be unable to delete resources")
    return r


def estimate(spec: dict) -> dict:
    """spec: setup_min, run_min, cleanup_min, hourly_rate, storage_gb, storage_rate_gb_month, idle_min,
    egress_gb, egress_rate_gb, approved_budget, deadline_factor (default 2)."""
    setup, run, clean = (float(spec.get(k, 0)) for k in ("setup_min", "run_min", "cleanup_min"))
    idle = float(spec.get("idle_min", 10))
    factor = float(spec.get("deadline_factor", 2.0))
    honest_min = setup + run + clean + idle
    deadline_min = max(honest_min * factor, honest_min + 15)
    rate = float(spec.get("hourly_rate", 0))
    storage_hour = float(spec.get("storage_gb", 0)) * float(spec.get("storage_rate_gb_month", 0)) / 730.0
    egress = float(spec.get("egress_gb", 0)) * float(spec.get("egress_rate_gb", 0))
    expected = honest_min / 60 * (rate + storage_hour) + egress
    worst = deadline_min / 60 * (rate + storage_hour) + egress
    out = {"honest_minutes": honest_min, "deadline_minutes": deadline_min, "expected_cost": round(expected, 4),
           "worst_case_cost": round(worst, 4), "notes": []}
    if spec.get("storage_gb"):
        out["notes"].append("storage keeps billing until deleted, including after the instance stops")
    budget = spec.get("approved_budget")
    out["within_budget"] = budget is None or worst <= float(budget)
    if not out["within_budget"]:
        out["notes"].append(f"worst case {worst:.2f} exceeds the approved budget {budget}; shrink the job or ask")
    return out


# ---------------------------------------------------------------- run state
def _state_path(state_dir: str, run_id: str) -> str:
    return os.path.join(state_dir, f"{run_id}.guardian.json")


def start_run(state_dir: str, run_id: str, idempotency_key: str, deadline_minutes: float, approved_cost: float,
              approved_by: str, hourly_rate: float, stall_after_s: int = 900, now: _dt.datetime | None = None) -> str:
    now = now or _dt.datetime.now(_dt.timezone.utc)
    os.makedirs(state_dir, exist_ok=True)
    for f in os.listdir(state_dir):
        if f.endswith(".guardian.json"):
            other = load_json(os.path.join(state_dir, f))
            if other.get("idempotency_key") == idempotency_key and other.get("phase") in ACTIVE + ("failed-cleanup",):
                raise GuardianRefused(f"run {other['run_id']} with the same idempotency key is still active "
                                      f"({other['phase']}): refusing duplicate execution")
    if hourly_rate > 0 and (not approved_by or approved_by.strip().lower() in AGENT_NAMES):
        raise GuardianRefused("paid execution needs a named human approver")
    path = _state_path(state_dir, run_id)
    if os.path.exists(path):
        raise GuardianRefused(f"run id {run_id} already used")
    state = {"run_id": run_id, "idempotency_key": idempotency_key, "phase": "preflight", "history": [],
             "started_at": now.isoformat(), "deadline": (now + _dt.timedelta(minutes=deadline_minutes)).isoformat(),
             "stall_after_s": stall_after_s, "approved_cost": approved_cost, "approved_by": approved_by,
             "hourly_rate": hourly_rate, "heartbeat_at": now.isoformat(), "progress": 0, "resources": [],
             "watchdog": {"armed": True, "last_tick": ""}, "alerts": []}
    write_json(path, state)
    return path


def advance(path: str, phase: str, evidence: str) -> dict:
    """Moves to the next phase only in order, and only with evidence (a log path, a smoke result)."""
    state = load_json(path)
    cur = state["phase"]
    if phase not in PHASES:
        raise GuardianRefused(f"unknown phase {phase}")
    if cur not in PHASES or PHASES.index(phase) != PHASES.index(cur) + 1:
        raise GuardianRefused(f"cannot go from {cur} to {phase}: phases run in order {PHASES}")
    if phase == "disarmed":
        raise GuardianRefused("only the cleanup verification may disarm the watchdog")
    if not evidence:
        raise GuardianRefused(f"moving to {phase} needs evidence")
    state["history"].append({"from": cur, "to": phase, "at": now_utc(), "evidence": evidence})
    state["phase"] = phase
    write_json(path, state)
    return state


def provision(path: str, backend: Backend, spec: dict) -> dict:
    state = load_json(path)
    if state["phase"] != "approved":
        raise GuardianRefused("provision only after local smoke test and approval")
    state["resources"] = backend.provision(state["run_id"], spec)
    write_json(path, state)
    return advance(path, "provisioned", f"resources {[x['id'] for x in state['resources']]}")


def heartbeat(path: str, progress: int, now: _dt.datetime | None = None) -> None:
    state = load_json(path)
    state["heartbeat_at"] = (now or _dt.datetime.now(_dt.timezone.utc)).isoformat()
    state["progress"] = progress
    write_json(path, state)


LOG_SIGNALS = [
    ("OOM", re.compile(r"out of memory|OutOfMemoryError|CUDA error: out of memory|MemoryError|oom-kill", re.I)),
    ("NAN", re.compile(r"\b(loss|grad(ient)?(_norm)?|value)\s*[:=]\s*(nan|inf)\b|\bNaN detected\b", re.I)),
    ("DISK_FULL", re.compile(r"No space left on device|disk quota exceeded", re.I)),
    ("KILLED", re.compile(r"^Killed$|signal 9|SIGKILL", re.I | re.M)),
    ("TRACEBACK", re.compile(r"^Traceback \(most recent call last\):", re.M)),
]


def scan_log(text: str, expected_checkpoints: list = (), checkpoint_dir: str | None = None) -> Report:
    r = Report("guardian-log")
    for code, pat in LOG_SIGNALS:
        m = pat.search(text)
        if m:
            line = text.count("\n", 0, m.start()) + 1
            r.error(code, text[m.start():m.start() + 120].splitlines()[0], f"log line {line}")
    for ck in expected_checkpoints:
        if checkpoint_dir is not None and not os.path.exists(os.path.join(checkpoint_dir, ck)):
            r.error("MISSING_CHECKPOINT", f"expected checkpoint {ck} not found", checkpoint_dir)
    return r


# ---------------------------------------------------------------- watchdog
def cleanup(path: str, backend: Backend) -> dict:
    """Delete everything, then verify with the provider. Disarm only on an empty billable list."""
    state = load_json(path)
    run_id = state["run_id"]
    errors = []
    try:
        for res in backend.list_billable(run_id):
            try:
                backend.delete(res["id"])
            except Exception as exc:  # noqa: BLE001 - every failure must be recorded, never swallowed
                errors.append(f"delete {res['id']}: {exc}")
        # A second pass catches resources the provider created as side effects (orphaned volumes).
        for res in backend.list_billable(run_id):
            try:
                backend.delete(res["id"])
            except Exception as exc:  # noqa: BLE001
                errors.append(f"delete {res['id']}: {exc}")
        left = backend.list_billable(run_id)
    except CredentialsExpired as exc:
        left, errors = None, errors + [f"credentials: {exc}"]
    state = load_json(path)
    if left == [] and not errors:
        state["phase"] = "disarmed"
        state["watchdog"]["armed"] = False
        state["history"].append({"to": "disarmed", "at": now_utc(), "evidence": "provider lists no billable resources"})
    else:
        state["phase"] = "failed-cleanup"
        state["watchdog"]["armed"] = True
        msg = f"CLEANUP NOT VERIFIED for {run_id}: still billing {left}; errors {errors}. Human action needed."
        state["alerts"].append({"at": now_utc(), "message": msg})
        with open(path.replace(".guardian.json", ".ALERT.txt"), "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")
    write_json(path, state)
    return state


def watchdog_tick(path: str, backend: Backend, now: _dt.datetime | None = None) -> str:
    now = now or _dt.datetime.now(_dt.timezone.utc)
    state = load_json(path)
    state["watchdog"]["last_tick"] = now.isoformat()
    write_json(path, state)
    if not state["watchdog"].get("armed"):
        return "disarmed"
    reasons = []
    if now >= parse_time(state["deadline"]):
        reasons.append("deadline reached")
    hb = parse_time(state["heartbeat_at"])
    if state["phase"] in ("remote-smoke", "full-run") and (now - hb).total_seconds() > state["stall_after_s"]:
        reasons.append(f"no heartbeat for {(now - hb).total_seconds():.0f}s (stalled or agent gone)")
    started = parse_time(state["started_at"])
    projected = (now - started).total_seconds() / 3600 * float(state.get("hourly_rate", 0))
    if state.get("approved_cost") is not None and projected > float(state["approved_cost"]):
        reasons.append(f"projected cost {projected:.2f} above approved {state['approved_cost']}")
    if state["phase"] == "failed-cleanup":
        reasons.append("retrying failed cleanup")
    if state["phase"] == "verified":
        reasons.append("run finished: final cleanup")
    if not reasons:
        return "ok"
    state["alerts"].append({"at": now.isoformat(), "message": "watchdog cleanup: " + "; ".join(reasons)})
    write_json(path, state)
    result = cleanup(path, backend)
    return "cleaned" if result["phase"] == "disarmed" else "cleanup-failed"


def watchdog_health(path: str, max_silence_s: int, now: _dt.datetime | None = None) -> Report:
    """Dead-man check for the watchdog itself; run from a second scheduler (cron, Task Scheduler)."""
    r = Report("guardian-watchdog-health")
    now = now or _dt.datetime.now(_dt.timezone.utc)
    state = load_json(path)
    if not state["watchdog"].get("armed"):
        r.info("DISARMED", "watchdog disarmed after verified cleanup")
        return r
    last = parse_time(state["watchdog"].get("last_tick", ""))
    if last is None or (now - last).total_seconds() > max_silence_s:
        r.error("WATCHDOG_SILENT", "an armed watchdog has not ticked recently: resources may be unguarded")
    if state["phase"] == "failed-cleanup":
        r.error("CLEANUP_FAILED", "cleanup could not be verified; check the provider console now")
    return r


def reconcile(path: str, backend: Backend, ledger_cost: float, tolerance: float = 0.01) -> Report:
    r = Report("guardian-reconcile")
    state = load_json(path)
    billed = backend.billed_total(state["run_id"])
    if abs(billed - ledger_cost) > tolerance:
        r.error("COST_MISMATCH", f"provider billed {billed:.2f}, ledger records {ledger_cost:.2f}; the provider is "
                "authoritative: correct the ledger and find the gap")
    if billed > float(state.get("approved_cost") or 0) + tolerance:
        r.error("OVER_APPROVAL", f"billed {billed:.2f} above the approved {state.get('approved_cost')}")
    if state.get("phase") != "disarmed":
        r.error("NOT_DISARMED", f"run is in phase {state.get('phase')}, not verified clean")
    r.data = {"billed": billed, "ledger": ledger_cost}
    return r
