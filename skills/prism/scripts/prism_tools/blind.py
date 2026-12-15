# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Commit-reveal for blind initial assessments (reduces and exposes cross-agent anchoring).

Procedure: every assessor (agent or human) writes an independent assessment file *before* seeing
anyone else's, then records its SHA-256 here (`commit`). Only when all expected assessors have
committed does the coordinator `reveal` the round. `check` later proves that each assessment file is
the one committed, and that every commitment predates the reveal.

Limits:
- It proves that a judgement existed before the reveal and was not edited afterwards. It cannot prove
  the assessor had no other channel to the others' views (shared memory, a shared transcript, the same
  model's priors). Isolation is a procedure; this tool only makes violations of timing visible.
- Very short assessments ("yes") can be guessed from their hash. Keep the files substantive, or add a
  private random line before committing.
"""
from __future__ import annotations

import os

from .common import Report, load_json, now_utc, parse_time, sha256_file, write_json

FORMAT = "prism-blind/1"


def _load(path: str) -> dict:
    if os.path.exists(path):
        return load_json(path)
    return {"format": FORMAT, "rounds": {}}


def open_round(path: str, round_id: str, expected: list, question: str) -> dict:
    data = _load(path)
    if round_id in data["rounds"]:
        raise ValueError(f"round {round_id!r} already exists")
    data["rounds"][round_id] = {"question": question, "expected": sorted(expected), "opened_at": now_utc(),
                                "commitments": {}, "revealed_at": ""}
    write_json(path, data)
    return data


def commit(path: str, round_id: str, assessor: str, assessment_file: str) -> dict:
    data = _load(path)
    rnd = data["rounds"].get(round_id)
    if rnd is None:
        raise ValueError(f"no round {round_id!r}")
    if rnd.get("revealed_at"):
        raise ValueError("round already revealed: a commitment now could be anchored on the others")
    if assessor in rnd["commitments"]:
        raise ValueError(f"{assessor} already committed; a changed assessment must be a new, labelled round")
    rnd["commitments"][assessor] = {"sha256": sha256_file(assessment_file), "file": os.path.basename(assessment_file),
                                    "committed_at": now_utc()}
    write_json(path, data)
    return rnd["commitments"][assessor]


def reveal(path: str, round_id: str, force: bool = False) -> dict:
    data = _load(path)
    rnd = data["rounds"][round_id]
    missing = sorted(set(rnd["expected"]) - set(rnd["commitments"]))
    if missing and not force:
        raise ValueError(f"cannot reveal: no commitment yet from {missing}")
    rnd["revealed_at"] = now_utc()
    rnd["revealed_with_missing"] = missing
    write_json(path, data)
    return rnd


def check(path: str, assessments_dir: str) -> Report:
    r = Report("blind-check")
    data = _load(path)
    if data.get("format") != FORMAT:
        r.error("FORMAT", f"format must be {FORMAT!r}")
    for rid, rnd in sorted(data.get("rounds", {}).items()):
        revealed = parse_time(rnd.get("revealed_at", ""))
        if not revealed:
            r.info("NOT_REVEALED", "round not revealed yet", rid)
        for who in rnd.get("expected", []):
            if who not in rnd.get("commitments", {}):
                r.error("NO_COMMITMENT", f"{who} never committed a blind assessment", rid)
        for who, c in sorted(rnd.get("commitments", {}).items()):
            where = f"{rid}/{who}"
            t = parse_time(c.get("committed_at", ""))
            if revealed and (t is None or t > revealed):
                r.error("COMMITTED_AFTER_REVEAL", "assessment committed after others were revealed (anchoring risk)",
                        where)
            f = os.path.join(assessments_dir, c.get("file", ""))
            if not os.path.exists(f):
                r.error("ASSESSMENT_MISSING", f"{c.get('file')} not found", where)
            elif sha256_file(f) != c.get("sha256"):
                r.error("ASSESSMENT_CHANGED", "assessment edited after commitment", where)
        if rnd.get("revealed_with_missing"):
            r.warn("FORCED_REVEAL", f"revealed before {rnd['revealed_with_missing']} committed", rid)
    return r
