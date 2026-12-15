# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Frozen-artifact integrity: write a lock file of hashes, later check nothing changed.

Use: freeze the code commit, scorer, configs and evaluation inputs *before* the reporting run;
check again before reporting and before any reproduction.

Limits:
- Detects change after the lock was written. It cannot tell whether the frozen artifacts were
  already wrong, or whether someone looked at them. Hashing does not stop an agent reading sealed data;
  only custody (keeping the data where the agent has no access) does that.
- If an attacker can rewrite both the artifact and the lock file, the check proves nothing. Store the
  lock hash somewhere the implementer cannot edit (a commit message, the custodian's notes, an audit file).
"""
from __future__ import annotations

import os

from .common import Report, is_sha256, load_json, now_utc, rel_posix, sha256_bytes, write_json, dump_json
from .hashing import hash_path

LOCK_VERSION = "prism-freeze/1"


def create_lock(paths: list, base: str, label: str = "", note: str = "") -> dict:
    artifacts = {}
    for p in paths:
        full = p if os.path.isabs(p) else os.path.join(base, p)
        if not os.path.exists(full):
            raise FileNotFoundError(f"cannot freeze missing artifact: {p}")
        rel = rel_posix(os.path.abspath(full), os.path.abspath(base))
        artifacts[rel] = hash_path(full)
    lock = {"format": LOCK_VERSION, "label": label, "frozen_at": now_utc(), "note": note, "artifacts": artifacts}
    lock["lock_sha256"] = lock_digest(lock)
    return lock


def lock_digest(lock: dict) -> str:
    body = {k: v for k, v in lock.items() if k != "lock_sha256"}
    return sha256_bytes(dump_json(body).encode("utf-8"))


def write_lock(lock: dict, path: str) -> None:
    write_json(path, lock)


def check_lock(lock_path: str, base: str) -> Report:
    report = Report("freeze-check")
    try:
        lock = load_json(lock_path)
    except (OSError, ValueError) as exc:
        report.error("LOCK_UNREADABLE", f"cannot read lock file: {exc}", lock_path)
        return report
    if lock.get("format") != LOCK_VERSION:
        report.error("LOCK_FORMAT", f"unexpected format {lock.get('format')!r}", lock_path)
        return report
    recorded = lock.get("lock_sha256")
    if recorded != lock_digest(lock):
        report.error("LOCK_TAMPERED", "lock file content does not match its own digest (edited after freezing?)",
                     lock_path)
    for rel, entry in sorted(lock.get("artifacts", {}).items()):
        full = os.path.join(base, rel)
        if not os.path.exists(full):
            report.error("MISSING", "frozen artifact is missing", rel)
            continue
        expected = entry.get("sha256")
        if not is_sha256(expected):
            report.error("BAD_HASH", "recorded hash is not a SHA-256 hex digest", rel)
            continue
        current = hash_path(full)
        if entry.get("kind") == "directory" and current.get("kind") == "directory":
            old, new = entry.get("entries", {}), current.get("entries", {})
            for f in sorted(set(old) - set(new)):
                report.error("MISSING", "file removed from frozen directory", f"{rel}/{f}")
            for f in sorted(set(new) - set(old)):
                report.error("ADDED", "file added to frozen directory", f"{rel}/{f}")
            for f in sorted(set(old) & set(new)):
                if old[f] != new[f]:
                    report.error("MODIFIED", "file content changed since freezing", f"{rel}/{f}")
            if current["sha256"] != expected and not any(
                    x.severity == "error" and x.where.startswith(rel + "/") for x in report.findings):
                report.error("MODIFIED", "directory hash changed", rel)
        elif current.get("sha256") != expected:
            report.error("MODIFIED", "content changed since freezing", rel)
    report.data = {"label": lock.get("label"), "frozen_at": lock.get("frozen_at"),
                   "artifacts": len(lock.get("artifacts", {}))}
    if report.ok:
        report.info("INTACT", f"{report.data['artifacts']} frozen artifact(s) unchanged")
    return report
