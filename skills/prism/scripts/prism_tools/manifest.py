# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Experiment manifest: one JSON file that says what was run, on what, under which plan.

The manifest is the anchor that the claim ledger, freeze lock, cost ledger and handoff point at.
`validate` checks structure and internal consistency, and recomputes input hashes when files are present.

Limits: a valid manifest shows the record is complete and consistent. It does not show that the
experiment was a good test of the hypothesis, that the timestamps are honest, or that the
preregistration was followed in spirit. Those need a human or an independent auditor.
"""
from __future__ import annotations

import os
import re
import subprocess

from .common import Report, is_sha256, now_utc, parse_time, sha256_file
from .hashing import hash_path

FORMAT = "prism-manifest/1"
MODES = ("lightweight", "rigorous")
STATUSES = ("planned", "frozen", "run", "reported", "retracted")
ROLES = ("train", "dev", "test", "sealed", "config", "code", "reference", "other")
EVIDENCE_LEVELS = ("anecdotal", "exploratory", "development", "held-out", "sealed", "independent-replication")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")


def git_state(path: str) -> dict:
    """Best-effort git commit and dirty flag; empty dict if git or a repository is unavailable."""
    try:
        commit = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True,
                                timeout=20, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", path, "status", "--porcelain"], capture_output=True, text=True,
                               timeout=20, check=True).stdout.strip() != ""
        return {"commit": commit, "dirty": dirty}
    except (OSError, subprocess.SubprocessError):
        return {}


def create(experiment_id: str, title: str, mode: str, question: str, inputs: list, base: str,
           evidence_level: str = "development", config: str | None = None, repo: str | None = None) -> dict:
    """inputs: list of (role, path) pairs. Paths are stored relative to base when possible."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    entries = []
    for role, path in inputs:
        full = path if os.path.isabs(path) else os.path.join(base, path)
        entry = {"path": path.replace(os.sep, "/"), "role": role, "sha256": hash_path(full)["sha256"]}
        if role == "sealed":
            entry["custodian"] = "TO-FILL"
        entries.append(entry)
    manifest = {
        "format": FORMAT,
        "experiment_id": experiment_id,
        "title": title,
        "mode": mode,
        "status": "planned",
        "question": question,
        "evidence_level": evidence_level,
        "hypotheses": [{"id": "H1", "statement": "TO-FILL", "falsified_if": "TO-FILL"}],
        "metrics": {"primary": "TO-FILL", "secondary": []},
        "baselines": [],
        "controls": [],
        "seeds": {"development": [], "reporting": []},
        "inputs": entries,
        "code": git_state(repo or base),
        "preregistration": {"ref": "", "registered_at": ""},
        "budget": {"limit": None, "unit": ""},
        "created_at": now_utc(),
        "frozen_at": "",
        "run_at": "",
    }
    if config:
        full = config if os.path.isabs(config) else os.path.join(base, config)
        manifest["config"] = {"path": config.replace(os.sep, "/"), "sha256": hash_path(full, config=True)["sha256"]}
    return manifest


def _strict(manifest: dict) -> bool:
    return manifest.get("mode") == "rigorous"


def validate(manifest: dict, base: str | None = None) -> Report:
    r = Report("manifest-validate")
    flag = r.error if _strict(manifest) else r.warn

    def need(key, typ):
        if key not in manifest:
            r.error("MISSING_FIELD", f"required field '{key}' is absent")
            return False
        if not isinstance(manifest[key], typ):
            r.error("BAD_TYPE", f"'{key}' should be {typ.__name__ if isinstance(typ, type) else typ}")
            return False
        return True

    if manifest.get("format") != FORMAT:
        r.error("FORMAT", f"format must be {FORMAT!r}")
    for key, typ in (("experiment_id", str), ("title", str), ("mode", str), ("status", str), ("question", str),
                     ("hypotheses", list), ("inputs", list), ("seeds", dict), ("metrics", dict)):
        need(key, typ)
    if isinstance(manifest.get("experiment_id"), str) and not ID_RE.match(manifest["experiment_id"]):
        r.error("BAD_ID", "experiment_id may contain letters, digits, '.', '_' and '-' only (max 80)")
    if manifest.get("mode") not in MODES:
        r.error("BAD_MODE", f"mode must be one of {MODES}")
    status = manifest.get("status")
    if status not in STATUSES:
        r.error("BAD_STATUS", f"status must be one of {STATUSES}")
    level = manifest.get("evidence_level")
    if level is not None and level not in EVIDENCE_LEVELS:
        r.error("BAD_EVIDENCE_LEVEL", f"evidence_level must be one of {EVIDENCE_LEVELS}")

    for i, h in enumerate(manifest.get("hypotheses") or []):
        where = f"hypotheses[{i}]"
        if not isinstance(h, dict) or not h.get("id") or not h.get("statement"):
            r.error("BAD_HYPOTHESIS", "each hypothesis needs an id and a statement", where)
            continue
        if not h.get("falsified_if") or h.get("falsified_if") == "TO-FILL":
            flag("NOT_FALSIFIABLE", "hypothesis has no stated falsification condition", where)
        if h.get("statement") == "TO-FILL":
            flag("PLACEHOLDER", "hypothesis statement is still a placeholder", where)

    metrics = manifest.get("metrics") or {}
    if not metrics.get("primary") or metrics.get("primary") == "TO-FILL":
        flag("NO_PRIMARY_METRIC", "no primary metric fixed in advance")
    if not manifest.get("baselines"):
        flag("NO_BASELINE", "no baseline listed; a result without a comparison is hard to interpret")

    seeds = manifest.get("seeds") or {}
    dev, rep = set(map(str, seeds.get("development", []))), set(map(str, seeds.get("reporting", [])))
    if dev & rep:
        r.error("SEED_REUSE", f"reporting seeds were also used in development: {sorted(dev & rep)}")

    seen = set()
    for i, inp in enumerate(manifest.get("inputs") or []):
        where = f"inputs[{i}]"
        if not isinstance(inp, dict):
            r.error("BAD_INPUT", "input entries must be objects", where)
            continue
        path, role, digest = inp.get("path"), inp.get("role"), inp.get("sha256")
        if not path:
            r.error("BAD_INPUT", "input has no path", where)
            continue
        if path in seen:
            r.error("DUPLICATE_INPUT", f"input listed twice: {path}", where)
        seen.add(path)
        if role not in ROLES:
            r.error("BAD_ROLE", f"role must be one of {ROLES}", where)
        if not is_sha256(digest):
            r.error("BAD_HASH", "sha256 must be a 64-character lowercase hex digest", where)
        elif base is not None:
            full = path if os.path.isabs(path) else os.path.join(base, path)
            if os.path.exists(full):
                if hash_path(full)["sha256"] != digest:
                    r.error("HASH_MISMATCH", f"{path} no longer matches the recorded hash", where)
            else:
                r.warn("INPUT_ABSENT", f"{path} not present here, so its hash was not rechecked", where)
        if role == "sealed":
            custodian = inp.get("custodian")
            if not custodian or custodian == "TO-FILL":
                flag("NO_CUSTODIAN", "sealed input has no named custodian", where)
            if inp.get("implementer_access") is True:
                r.error("SEALED_EXPOSED", "sealed input is marked as accessible to the implementer", where)

    cfg = manifest.get("config")
    if isinstance(cfg, dict) and base is not None and cfg.get("path"):
        full = cfg["path"] if os.path.isabs(cfg["path"]) else os.path.join(base, cfg["path"])
        if os.path.exists(full) and hash_path(full, config=True)["sha256"] != cfg.get("sha256"):
            r.error("CONFIG_CHANGED", "config no longer matches its recorded canonical hash", "config")

    if status in ("frozen", "run", "reported"):
        code = manifest.get("code") or {}
        if not COMMIT_RE.match(str(code.get("commit", ""))):
            flag("NO_COMMIT", "a frozen or run experiment should name the exact code commit", "code")
        if code.get("dirty") is True:
            flag("DIRTY_TREE", "code was frozen from a working tree with uncommitted changes", "code")
        if not parse_time(manifest.get("frozen_at", "")):
            flag("NO_FREEZE_TIME", "status says frozen/run but frozen_at is missing or not ISO-8601")
        if not rep:
            flag("NO_REPORTING_SEED", "no reporting seed recorded")
    if status in ("run", "reported"):
        frozen, run = parse_time(manifest.get("frozen_at", "")), parse_time(manifest.get("run_at", ""))
        if not run:
            r.error("NO_RUN_TIME", "status says run/reported but run_at is missing or not ISO-8601")
        elif frozen and run < frozen:
            r.error("RUN_BEFORE_FREEZE", "run_at is earlier than frozen_at")
        prereg = manifest.get("preregistration") or {}
        reg = parse_time(prereg.get("registered_at", ""))
        if _strict(manifest) and not prereg.get("ref"):
            r.error("NO_PREREGISTRATION", "rigorous mode requires a preregistration reference")
        if reg and run and reg > run:
            r.error("PREREG_AFTER_RUN", "preregistration is dated after the run")
    if status == "retracted" and not manifest.get("retraction_reason"):
        r.error("NO_RETRACTION_REASON", "retracted experiments must say why")
    return r


def file_digest(path: str) -> str:
    return sha256_file(path)
