#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""PRISM command-line utilities (Python 3.9+, standard library only).

Run `python scripts/prism.py <command> --help`. Every checking command prints a PASS/FAIL report
(or JSON with --json) and exits 0 on pass, 1 on failure, 2 on usage errors.

Commands
  hash            hash a file, directory or JSON config
  manifest-new    create an experiment manifest skeleton
  manifest-check  validate a manifest (recomputes input hashes when files are present)
  freeze          write a freeze lock for artifacts
  freeze-check    verify frozen artifacts are unchanged
  dupes           exact / normalised train-test duplicate detection
  ledger-check    validate a claim-to-evidence ledger (includes numeric checks)
  numcheck        check numeric claims against a results file
  report-scan     flag numbers in a report that no ledger claim backs
  cost-add        append a cost row (refuses over-cap or unapproved paid work)
  cost-report     summarise the cost ledger against the budget
  gaps-check      validate a research gap registry
  gaps-next       recommend continue / redirect / terminate / escalate
  gaps-queries    print gap-conditioned literature search queries
  handoff         generate a RESUME HERE handoff markdown file
  init / status / route / resume / gate      project-level PRISM (.prism/)
  journal-append / journal-verify            hash-chained experiment journal
  blind-open / -commit / -reveal / -check    commit-reveal blind assessments
  inject-scan     flag prompt-injection patterns in untrusted material
  mentor-*        PRISM MENTOR concept record and glossary
  guardian-*      PRISM GUARDIAN preflight, estimate, log scan, watchdog (mock backend), health
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from prism_tools import cli_ext, cost, dupes, freeze, gaps, handoff, hashing, ledger, manifest, numcheck  # noqa: E402
from prism_tools.common import dump_json, load_json, write_json  # noqa: E402


def _emit(report, as_json: bool) -> int:
    print(json.dumps(report.as_dict(), indent=2, sort_keys=True) if as_json else report.render())
    return 0 if report.ok else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="prism", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("hash")
    s.add_argument("path")
    s.add_argument("--config", action="store_true", help="canonical JSON hash (key order ignored)")

    s = sub.add_parser("manifest-new")
    s.add_argument("--id", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--mode", choices=manifest.MODES, default="lightweight")
    s.add_argument("--question", required=True)
    s.add_argument("--input", action="append", default=[], metavar="ROLE=PATH")
    s.add_argument("--config-file")
    s.add_argument("--evidence-level", choices=manifest.EVIDENCE_LEVELS, default="development")
    s.add_argument("--base", default=".")
    s.add_argument("--out", required=True)

    s = sub.add_parser("manifest-check")
    s.add_argument("manifest")
    s.add_argument("--base", help="directory input paths are relative to (default: manifest's directory)")

    s = sub.add_parser("freeze")
    s.add_argument("paths", nargs="+")
    s.add_argument("--base", default=".")
    s.add_argument("--label", default="")
    s.add_argument("--note", default="")
    s.add_argument("--out", required=True)

    s = sub.add_parser("freeze-check")
    s.add_argument("lock")
    s.add_argument("--base", default=".")

    s = sub.add_parser("dupes")
    s.add_argument("train")
    s.add_argument("test")
    s.add_argument("--field", help="JSONL field or CSV column holding the text")
    s.add_argument("--level", choices=dupes.LEVELS, default="whitespace")
    s.add_argument("--min-chars", type=int, default=1)

    s = sub.add_parser("ledger-check")
    s.add_argument("ledger")
    s.add_argument("--base")

    s = sub.add_parser("numcheck")
    s.add_argument("ledger")
    s.add_argument("results")

    s = sub.add_parser("report-scan")
    s.add_argument("report")
    s.add_argument("ledger")
    s.add_argument("--ignore-upto", type=int, default=10)

    s = sub.add_parser("cost-add")
    s.add_argument("--ledger", required=True)
    s.add_argument("--budget", required=True)
    s.add_argument("--run-id", required=True)
    s.add_argument("--resource", required=True)
    s.add_argument("--quantity", type=float, required=True)
    s.add_argument("--unit", required=True)
    s.add_argument("--cost", type=float, default=0.0)
    s.add_argument("--estimate", type=float)
    s.add_argument("--approved-by", default="")
    s.add_argument("--note", default="")

    s = sub.add_parser("cost-report")
    s.add_argument("--ledger", required=True)
    s.add_argument("--budget", required=True)

    for name in ("gaps-check", "gaps-next"):
        s = sub.add_parser(name)
        s.add_argument("registry")
    s = sub.add_parser("gaps-queries")
    s.add_argument("registry")
    s.add_argument("--gap", required=True)
    s.add_argument("--adjacent", action="append", default=[])

    s = sub.add_parser("handoff")
    s.add_argument("state")
    s.add_argument("--base", default=".")
    s.add_argument("--repo")
    s.add_argument("--out", required=True)

    cli_ext.register(sub)

    for sp in sub.choices.values():
        sp.add_argument("--json", action="store_true", help="machine-readable output")
    a = p.parse_args(argv)

    try:
        handled = cli_ext.dispatch(a, _emit)
        if handled is not None:
            return handled
        if a.cmd == "hash":
            print(dump_json(hashing.hash_path(a.path, config=a.config)), end="")
            return 0
        if a.cmd == "manifest-new":
            pairs = []
            for item in a.input:
                if "=" not in item:
                    p.error("--input must be ROLE=PATH")
                role, path = item.split("=", 1)
                pairs.append((role, path))
            m = manifest.create(a.id, a.title, a.mode, a.question, pairs, a.base, a.evidence_level, a.config_file)
            write_json(a.out, m)
            print(f"wrote {a.out}; fill every TO-FILL before freezing")
            return 0
        if a.cmd == "manifest-check":
            base = a.base or os.path.dirname(os.path.abspath(a.manifest))
            return _emit(manifest.validate(load_json(a.manifest), base), a.json)
        if a.cmd == "freeze":
            lock = freeze.create_lock(a.paths, a.base, a.label, a.note)
            freeze.write_lock(lock, a.out)
            print(f"wrote {a.out} ({len(lock['artifacts'])} artifacts); lock_sha256 {lock['lock_sha256']}")
            print("record this lock hash somewhere the implementer cannot edit (commit message, custodian notes)")
            return 0
        if a.cmd == "freeze-check":
            return _emit(freeze.check_lock(a.lock, a.base), a.json)
        if a.cmd == "dupes":
            return _emit(dupes.check(a.train, a.test, a.field, a.level, a.min_chars), a.json)
        if a.cmd == "ledger-check":
            base = a.base or os.path.dirname(os.path.abspath(a.ledger))
            return _emit(ledger.validate(load_json(a.ledger), base), a.json)
        if a.cmd == "numcheck":
            return _emit(numcheck.check_claims(load_json(a.ledger), load_json(a.results)), a.json)
        if a.cmd == "report-scan":
            with open(a.report, encoding="utf-8") as fh:
                text = fh.read()
            rep = numcheck.scan_report(text, load_json(a.ledger), a.ignore_upto)
            _emit(rep, a.json)
            return 0 if not rep.findings else 1
        if a.cmd == "cost-add":
            row = cost.add_entry(a.ledger, load_json(a.budget), a.run_id, a.resource, a.quantity, a.unit, a.cost,
                                 a.estimate, a.approved_by, a.note)
            print(json.dumps(row, indent=2))
            return 0
        if a.cmd == "cost-report":
            return _emit(cost.summarize(cost.read_ledger(a.ledger), load_json(a.budget)), a.json)
        if a.cmd == "gaps-check":
            return _emit(gaps.validate(load_json(a.registry)), a.json)
        if a.cmd == "gaps-next":
            rec = gaps.next_step(load_json(a.registry))
            if a.json:
                print(json.dumps(rec, indent=2, sort_keys=True))
            else:
                print(f"decision: {rec['decision']}" + (f" (focus {rec['focus']})" if rec["focus"] else ""))
                for reason in rec["reasons"]:
                    print(f"  - {reason}")
                print("This is a recommendation; the human research director decides.")
            return 0
        if a.cmd == "gaps-queries":
            reg = load_json(a.registry)
            match = [g for g in reg.get("gaps", []) if g.get("id") == a.gap]
            if not match:
                print(f"no gap {a.gap!r}", file=sys.stderr)
                return 2
            for q in gaps.search_queries(match[0], a.adjacent or None):
                print(q)
            return 0
        if a.cmd == "handoff":
            text = handoff.generate(load_json(a.state), a.base, a.repo)
            with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print(f"wrote {a.out}")
            return 0
    except (cost.BudgetRefused, handoff.HandoffRefused, cli_ext.guardian.GuardianRefused) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
