# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Structured handoff generation: a RESUME HERE file another session (or person) can start from cold.

Input: a small state JSON written by the agent (what to read, what is running, what is next, which
decisions wait on the human), plus optional pointers to the manifest, claim ledger, gap registry and
cost ledger. The generator adds the exact git commit and dirty flag and summarises the other artifacts,
so the handoff cannot silently disagree with them.

Privacy guard: the generator refuses to write a handoff that contains something shaped like an email
address, a private key or a common API-token format. It is a pattern check, so it can miss secrets in
unusual formats; it is a last line of defence, not a substitute for not pasting secrets.
"""
from __future__ import annotations

import os
import re

from .common import load_json, now_utc
from .cost import read_ledger, summarize
from .gaps import CLOSED, next_step, priority
from .manifest import git_state

REQUIRED = ("project", "where_to_work", "read_first", "current_direction", "next_steps")
SECRET_PATTERNS = {
    "email address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
}


class HandoffRefused(Exception):
    pass


def find_secrets(text: str) -> list:
    return [label for label, pat in SECRET_PATTERNS.items() if pat.search(text)]


def _bullets(items) -> list:
    return [f"- {x}" for x in (items or [])] or ["- (none)"]


def generate(state: dict, base: str, repo: str | None = None) -> str:
    missing = [k for k in REQUIRED if not state.get(k)]
    if missing:
        raise HandoffRefused(f"state is missing {missing}")
    git = git_state(repo or base)
    lines = [f"# Handoff: {state['project']}", "",
             f"## RESUME HERE · {state.get('date') or now_utc()}", ""]
    commit = git.get("commit", "unknown (not a git repository)")
    dirty = git.get("dirty")
    lines += [f"- **Commit:** `{commit}`" + (" **(working tree has uncommitted changes)**" if dirty else ""),
              f"- **Where to work:** {state['where_to_work']}", ""]
    lines += ["**Read in this order:**"] + [f"{i}. {x}" for i, x in enumerate(state["read_first"], 1)] + [""]
    lines += ["**Current direction:**", state["current_direction"], ""]
    lines += ["**Next steps (in order):**"] + [f"{i}. {x}" for i, x in enumerate(state["next_steps"], 1)] + [""]
    lines += ["**Waiting on the human:**"] + _bullets(state.get("owner_actions")) + [""]
    lines += ["**Running or unfinished:**"] + _bullets(state.get("in_flight")) + [""]
    lines += ["**Rules that still hold:**"] + _bullets(state.get("rules")) + [""]
    lines += ["**Lessons from this stretch:**"] + _bullets(state.get("lessons")) + [""]
    lines += ["**How to verify the state:**"] + _bullets(state.get("verify_commands")) + [""]

    refs = state.get("artifacts") or {}
    if refs.get("ledger") and os.path.exists(os.path.join(base, refs["ledger"])):
        ledger = load_json(os.path.join(base, refs["ledger"]))
        counts = {}
        for c in ledger.get("claims", []):
            counts[c.get("status", "?")] = counts.get(c.get("status", "?"), 0) + 1
        lines += ["## Claims (from the ledger)", "",
                  ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "(no claims)", ""]
        retracted = [c for c in ledger.get("claims", []) if c.get("status") == "retracted"]
        for c in retracted:
            lines.append(f"- Retracted {c.get('id')}: {(c.get('retraction') or {}).get('reason', '')}")
        if retracted:
            lines.append("")
    if refs.get("gaps") and os.path.exists(os.path.join(base, refs["gaps"])):
        reg = load_json(os.path.join(base, refs["gaps"]))
        open_gaps = sorted((g for g in reg.get("gaps", []) if g.get("status") not in CLOSED), key=priority,
                           reverse=True)
        lines += ["## Open research gaps (highest priority first)", ""]
        lines += [f"- {g.get('id')} [{g.get('severity')}/{g.get('uncertainty')} uncertainty, {g.get('status')}]: "
                  f"{g.get('limitation')}" for g in open_gaps] or ["- (none)"]
        rec = next_step(reg)
        lines += ["", f"Registry recommendation: **{rec['decision']}**. " + "; ".join(rec["reasons"]), ""]
    if refs.get("cost_ledger") and refs.get("budget"):
        cpath, bpath = os.path.join(base, refs["cost_ledger"]), os.path.join(base, refs["budget"])
        if os.path.exists(bpath):
            summary = summarize(read_ledger(cpath), load_json(bpath))
            d = summary.data
            lines += ["## Budget", "",
                      f"Spent {d['total']:.2f} of {d['cap']:.2f} {d['currency']}; remaining {d['remaining']:.2f}."]
            lines += [f"- {f.code}: {f.message}" for f in summary.findings]
            lines.append("")
    text = "\n".join(lines).rstrip() + "\n"
    found = find_secrets(text)
    if found:
        raise HandoffRefused(f"handoff text contains something that looks like: {', '.join(found)}; remove it")
    return text
