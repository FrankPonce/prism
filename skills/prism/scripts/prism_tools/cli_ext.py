# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Command-line registration for the project, journal, blind, injection, MENTOR and GUARDIAN commands."""
from __future__ import annotations

import json
import os
import sys
import time

from . import blind, guardian, inject_scan, journal, mentor, project
from .common import load_json


def register(sub) -> None:
    s = sub.add_parser("init", help="enable PRISM for a project (creates .prism/)")
    s.add_argument("--root", default=".")
    s.add_argument("--project", required=True)
    s.add_argument("--mode", choices=("lightweight", "rigorous"), default="lightweight")
    s.add_argument("--discipline", choices=project.DISCIPLINES, default="mixed")
    s.add_argument("--mentor-mode", choices=mentor.MODES, default="researcher")
    s.add_argument("--director", default="")
    s.add_argument("--cap", type=float, default=0.0)
    for name in ("status", "route", "resume"):
        s = sub.add_parser(name)
        s.add_argument("--root", default=".")
    s = sub.add_parser("gate", help="mechanical check before read | bash | report | publish")
    s.add_argument("action", choices=("read", "bash", "report", "publish"))
    s.add_argument("target", nargs="?", default="")
    s.add_argument("--root", default=".")

    s = sub.add_parser("journal-append")
    s.add_argument("journal")
    s.add_argument("--kind", required=True, choices=journal.KINDS)
    s.add_argument("--event", required=True, help="JSON object")
    s = sub.add_parser("journal-verify")
    s.add_argument("journal")
    s.add_argument("--expect-head")

    s = sub.add_parser("blind-open")
    s.add_argument("registry")
    s.add_argument("--round", required=True)
    s.add_argument("--expected", action="append", required=True)
    s.add_argument("--question", required=True)
    s = sub.add_parser("blind-commit")
    s.add_argument("registry")
    s.add_argument("--round", required=True)
    s.add_argument("--assessor", required=True)
    s.add_argument("--file", required=True)
    s = sub.add_parser("blind-reveal")
    s.add_argument("registry")
    s.add_argument("--round", required=True)
    s = sub.add_parser("blind-check")
    s.add_argument("registry")
    s.add_argument("--dir", required=True)

    s = sub.add_parser("inject-scan")
    s.add_argument("paths", nargs="+")

    s = sub.add_parser("mentor-decide")
    s.add_argument("record")
    s.add_argument("--concept", required=True)
    s.add_argument("--trigger", required=True, choices=mentor.TRIGGERS)
    s.add_argument("--mode", choices=mentor.MODES)
    s = sub.add_parser("mentor-record")
    s.add_argument("record")
    s.add_argument("--concept", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--category", required=True, choices=mentor.CATEGORIES)
    s.add_argument("--trigger", required=True, choices=mentor.TRIGGERS)
    s.add_argument("--mode", required=True, choices=mentor.MODES)
    s.add_argument("--context", required=True)
    s.add_argument("--summary", required=True)
    s = sub.add_parser("mentor-understood")
    s.add_argument("record")
    s.add_argument("--concept", required=True)
    s.add_argument("--evidence", required=True, choices=mentor.EVIDENCE)
    s.add_argument("--note", required=True)
    s = sub.add_parser("mentor-glossary")
    s.add_argument("record")

    s = sub.add_parser("guardian-preflight")
    s.add_argument("requirements", help="JSON file")
    s = sub.add_parser("guardian-estimate")
    s.add_argument("spec", help="JSON file")
    s = sub.add_parser("guardian-scan-log")
    s.add_argument("log")
    s.add_argument("--checkpoint-dir")
    s.add_argument("--expect", action="append", default=[])
    s = sub.add_parser("guardian-health")
    s.add_argument("state")
    s.add_argument("--max-silence", type=int, default=300)
    s = sub.add_parser("guardian-watchdog", help="run as a separate process; mock backend only in v0.1")
    s.add_argument("state")
    s.add_argument("--mock-backend", required=True, help="path of the mock provider file")
    s.add_argument("--interval", type=float, default=30)
    s.add_argument("--max-ticks", type=int, default=0, help="0 = until disarmed")


def dispatch(a, emit) -> int | None:
    c = a.cmd
    if c == "init":
        made = project.init(a.root, a.project, a.mode, a.discipline, a.mentor_mode, a.director, a.cap)
        print(f"PRISM enabled in {os.path.join(a.root, project.DIR)}: {', '.join(made)}")
        print("Next: set roles.director, sealed_paths and custodian in .prism/config.json, then `prism.py status`.")
        return 0
    if c == "route":
        for x in project.route(a.root):
            print(f"{x['priority']:3d} {x['skill']}: {x['why']}")
        return 0
    if c == "resume":
        print(project.resume(a.root), end="")
        return 0
    if c == "status":
        print(project.resume(a.root), end="")
        rep = project.gate(a.root, "report")
        print()
        return emit(rep, a.json)
    if c == "gate":
        return emit(project.gate(a.root, a.action, a.target), a.json)
    if c == "journal-append":
        e = journal.append(a.journal, a.kind, json.loads(a.event))
        print(f"appended seq {e['seq']} head {e['hash']}")
        return 0
    if c == "journal-verify":
        return emit(journal.verify(a.journal, a.expect_head), a.json)
    if c == "blind-open":
        blind.open_round(a.registry, a.round, a.expected, a.question)
        print(f"opened round {a.round}; each assessor writes their file BEFORE reading anyone else's")
        return 0
    if c == "blind-commit":
        x = blind.commit(a.registry, a.round, a.assessor, a.file)
        print(f"committed {a.assessor}: {x['sha256']}")
        return 0
    if c == "blind-reveal":
        blind.reveal(a.registry, a.round)
        print(f"round {a.round} revealed; assessments may now be exchanged")
        return 0
    if c == "blind-check":
        return emit(blind.check(a.registry, a.dir), a.json)
    if c == "inject-scan":
        return emit(inject_scan.scan_paths(a.paths), a.json)
    if c == "mentor-decide":
        print(json.dumps(mentor.decide(mentor.load(a.record), a.concept, a.trigger, a.mode), indent=2))
        return 0
    if c == "mentor-record":
        mentor.record_explanation(a.record, a.concept, a.name, a.category, a.trigger, a.mode, a.context, a.summary)
        print(f"recorded explanation of {a.concept} (understanding unchanged: exposure is not understanding)")
        return 0
    if c == "mentor-understood":
        mentor.record_understanding(a.record, a.concept, a.evidence, a.note)
        print(f"recorded {a.evidence} for {a.concept}")
        return 0
    if c == "mentor-glossary":
        print(mentor.glossary(mentor.load(a.record)), end="")
        return 0
    if c == "guardian-preflight":
        return emit(guardian.preflight(load_json(a.requirements)), a.json)
    if c == "guardian-estimate":
        e = guardian.estimate(load_json(a.spec))
        print(json.dumps(e, indent=2))
        return 0 if e["within_budget"] else 1
    if c == "guardian-scan-log":
        with open(a.log, encoding="utf-8", errors="replace") as fh:
            return emit(guardian.scan_log(fh.read(), a.expect, a.checkpoint_dir), a.json)
    if c == "guardian-health":
        return emit(guardian.watchdog_health(a.state, a.max_silence), a.json)
    if c == "guardian-watchdog":
        backend = guardian.MockBackend(a.mock_backend)
        ticks = 0
        while True:
            result = guardian.watchdog_tick(a.state, backend)
            print(f"{time.strftime('%H:%M:%S')} watchdog: {result}", flush=True)
            ticks += 1
            if result in ("disarmed", "cleaned") or (a.max_ticks and ticks >= a.max_ticks):
                return 0 if result in ("disarmed", "cleaned", "ok") else 1
            time.sleep(a.interval)
    return None


if __name__ == "__main__":  # pragma: no cover
    sys.exit("use scripts/prism.py")
