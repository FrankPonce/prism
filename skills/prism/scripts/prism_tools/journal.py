# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Append-only experiment journal: a hash-chained JSON Lines file.

Each entry stores the hash of the previous entry, so editing, deleting or reordering any past entry
breaks the chain from that point on. Record decisions, freezes, runs, results, retractions and
deviations from the preregistration as they happen.

Limits: anyone who can rewrite the whole file can rebuild a consistent chain. Anchor the head hash
somewhere the writer cannot edit (a git commit, the custodian's notes, an auditor's verdict file) and
pass it to `verify(expect_head=...)` to detect a rewrite or a truncated tail.
"""
from __future__ import annotations

import json
import os

from .common import Report, canonical_json_bytes, now_utc, parse_time, sha256_bytes

GENESIS = "0" * 64
KINDS = ("decision", "freeze", "run", "result", "deviation", "retraction", "audit", "note", "approval", "cleanup")


def _entry_hash(entry: dict) -> str:
    body = {k: entry[k] for k in ("seq", "time", "kind", "event", "prev")}
    return sha256_bytes(canonical_json_bytes(body))


def read(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def append(path: str, kind: str, event: dict) -> dict:
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    entries = read(path)
    if entries:
        rep = verify(path)
        if not rep.ok:
            raise ValueError("journal is already broken; record the damage and start a new, linked journal")
    prev = entries[-1]["hash"] if entries else GENESIS
    entry = {"seq": len(entries) + 1, "time": now_utc(), "kind": kind, "event": event, "prev": prev}
    entry["hash"] = _entry_hash(entry)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")
    return entry


def verify(path: str, expect_head: str | None = None) -> Report:
    r = Report("journal-verify")
    try:
        entries = read(path)
    except (OSError, ValueError) as exc:
        r.error("UNREADABLE", str(exc), path)
        return r
    prev, last_time = GENESIS, None
    for i, e in enumerate(entries, 1):
        where = f"entry {i}"
        if e.get("seq") != i:
            r.error("SEQ_GAP", f"expected seq {i}, found {e.get('seq')} (deleted or reordered entry)", where)
        if e.get("prev") != prev:
            r.error("BROKEN_CHAIN", "prev hash does not match the previous entry", where)
        try:
            if _entry_hash(e) != e.get("hash"):
                r.error("EDITED_ENTRY", "entry content does not match its hash", where)
        except KeyError as exc:
            r.error("MALFORMED_ENTRY", f"missing field {exc}", where)
        t = parse_time(e.get("time", ""))
        if t and last_time and t < last_time:
            r.warn("TIME_REVERSED", "timestamp earlier than the previous entry", where)
        last_time = t or last_time
        prev = e.get("hash", "")
    if expect_head is not None and prev != expect_head:
        r.error("HEAD_MISMATCH", "the journal head differs from the anchored hash (rewritten or truncated)")
    r.data = {"entries": len(entries), "head": prev}
    return r
