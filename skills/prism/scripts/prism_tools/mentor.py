# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""PRISM MENTOR: a project-local record of explained concepts, explanation triggers and a glossary.

The record (`mentor.json`) lists each methodology, algorithm, paradigm or statistical technique that was
explained, when, in which mode and why, and separately what evidence exists that the researcher
understands it. Exposure is not understanding: `understanding.evidence` only rises when the researcher
answers questions correctly, explains it back, or applies it independently. Never set it from the mere
fact that an explanation was given.

`decide` says whether to explain now, give a short refresher, or stay quiet, from the trigger, the
mode and the record, so the researcher is not buried in theory during routine work.
"""
from __future__ import annotations

import os

from .common import Report, load_json, now_utc, write_json

FORMAT = "prism-mentor/1"
MODES = ("expert", "researcher", "student", "tutor")
TRIGGERS = ("new-methodology", "consequential-decision", "surprising-result", "direction-change", "routine",
            "researcher-request")
CATEGORIES = ("paradigm", "algorithm", "experimental-method", "statistical-technique", "qualitative-method",
              "research-practice", "tool")
EVIDENCE = ("none", "self-report", "answered-questions", "explained-back", "applied-independently")
SECTIONS = ("intuition", "technical", "why_here", "alternatives", "assumptions_and_failure_modes",
            "interpreting_results", "doing_it_yourself")


def load(path: str) -> dict:
    if os.path.exists(path):
        return load_json(path)
    return {"format": FORMAT, "mode": "researcher", "concepts": {}}


def decide(record: dict, concept_id: str, trigger: str, mode: str | None = None) -> dict:
    """Returns {"action": "explain"|"refresher"|"none", "sections": [...], "questions": bool, "why": str}."""
    if trigger not in TRIGGERS:
        raise ValueError(f"trigger must be one of {TRIGGERS}")
    mode = mode or record.get("mode", "researcher")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    seen = record.get("concepts", {}).get(concept_id)
    understood = seen and seen.get("understanding", {}).get("evidence") in ("explained-back", "applied-independently")
    if trigger == "researcher-request":
        return {"action": "explain", "sections": list(SECTIONS), "questions": mode in ("student", "tutor"),
                "why": "the researcher asked"}
    if trigger == "routine":
        return {"action": "none", "sections": [], "questions": False, "why": "routine operation: do not interrupt"}
    if seen is None:
        if mode == "expert":
            return {"action": "refresher", "sections": ["why_here", "alternatives", "assumptions_and_failure_modes"],
                    "questions": False, "why": "new to this project; expert mode gives rationale, not tutorial"}
        return {"action": "explain", "sections": list(SECTIONS), "questions": mode in ("student", "tutor"),
                "why": f"first use in this project ({trigger})"}
    # Seen before.
    if trigger in ("surprising-result", "direction-change"):
        return {"action": "refresher", "sections": ["interpreting_results", "assumptions_and_failure_modes"],
                "questions": mode == "tutor", "why": f"{trigger}: revisit how to read the evidence"}
    if understood or mode in ("expert", "researcher"):
        return {"action": "none", "sections": [], "questions": False,
                "why": "already explained" + (" and understanding demonstrated" if understood else "")}
    return {"action": "refresher", "sections": ["intuition", "doing_it_yourself"], "questions": True,
            "why": "explained before but understanding not yet demonstrated"}


def record_explanation(path: str, concept_id: str, name: str, category: str, trigger: str, mode: str,
                       context: str, summary: str, sources: list | None = None) -> dict:
    if category not in CATEGORIES:
        raise ValueError(f"category must be one of {CATEGORIES}")
    data = load(path)
    c = data["concepts"].setdefault(concept_id, {"name": name, "category": category, "explanations": [],
                                                 "understanding": {"evidence": "none", "notes": []}})
    c["explanations"].append({"at": now_utc(), "trigger": trigger, "mode": mode, "context": context,
                              "summary": summary, "sources": sources or []})
    write_json(path, data)
    return c


def record_understanding(path: str, concept_id: str, evidence: str, note: str) -> dict:
    if evidence not in EVIDENCE:
        raise ValueError(f"evidence must be one of {EVIDENCE}")
    data = load(path)
    c = data["concepts"][concept_id]
    c["understanding"]["evidence"] = evidence
    c["understanding"]["notes"].append({"at": now_utc(), "evidence": evidence, "note": note})
    write_json(path, data)
    return c


def validate(record: dict) -> Report:
    r = Report("mentor-check")
    if record.get("format") != FORMAT:
        r.error("FORMAT", f"format must be {FORMAT!r}")
    if record.get("mode") not in MODES:
        r.error("BAD_MODE", f"mode must be one of {MODES}")
    for cid, c in sorted((record.get("concepts") or {}).items()):
        if c.get("category") not in CATEGORIES:
            r.error("BAD_CATEGORY", f"category must be one of {CATEGORIES}", cid)
        u = c.get("understanding") or {}
        if u.get("evidence") not in EVIDENCE:
            r.error("BAD_EVIDENCE", f"understanding.evidence must be one of {EVIDENCE}", cid)
        elif u.get("evidence") not in ("none",) and not u.get("notes"):
            r.error("UNDERSTANDING_WITHOUT_EVIDENCE", "understanding raised with no recorded note of how it was shown",
                    cid)
        if not c.get("explanations"):
            r.warn("NEVER_EXPLAINED", "concept listed but no explanation recorded", cid)
    return r


def glossary(record: dict) -> str:
    lines = ["# Glossary of methods encountered in this project", "",
             "Generated from the PRISM MENTOR record. 'Understanding' records evidence, not exposure.", ""]
    by_cat = {}
    for cid, c in (record.get("concepts") or {}).items():
        by_cat.setdefault(c.get("category", "other"), []).append((c.get("name", cid), cid, c))
    for cat in sorted(by_cat):
        lines += [f"## {cat.replace('-', ' ').capitalize()}", ""]
        for name, cid, c in sorted(by_cat[cat]):
            last = (c.get("explanations") or [{}])[-1]
            lines.append(f"- **{name}** (`{cid}`): {last.get('summary', '')} "
                         f"First met: {(c.get('explanations') or [{}])[0].get('context', '?')}. "
                         f"Understanding evidence: {c.get('understanding', {}).get('evidence', 'none')}.")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
