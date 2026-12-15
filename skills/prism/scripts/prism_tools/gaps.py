# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Research gap registry for bounded recursive research (see references/recursive-research.md).

The registry is a JSON file listing what currently blocks progress, the evidence for each limitation,
what was already tried, which methods might help, and which experiments are proposed. Cycles record
each research iteration and its audited decision.

`validate` enforces the guard-rails that stop recursion from becoming open-ended:
- iteration budgets (total cycles, cycles per gap, cost);
- human approval for strategic changes;
- no tuning on sealed evaluation sets, and no reuse of a sealed set version for a second confirmation;
- an audit on every completed cycle;
- duplicate-investigation and stall (diminishing-return) detection;
- periodic process reviews (is the research process itself biased?).

`next_step` turns the registry into a recommendation: continue, redirect, terminate or escalate.
It recommends; the human research director decides.

Limits: duplicate detection is lexical (token overlap), so a reworded repeat of an old experiment can
pass. Severity ratings are judgements; the registry records them, it does not make them objective.
"""
from __future__ import annotations

import re

from .common import Report, parse_time

FORMAT = "prism-gaps/1"
SEVERITY = {"critical": 4, "high": 3, "medium": 2, "low": 1}
UNCERTAINTY = {"high": 3, "medium": 2, "low": 1}
GAP_STATUS = ("open", "investigating", "resolved", "accepted-limitation", "abandoned", "escalated")
CLOSED = ("resolved", "accepted-limitation", "abandoned")
ROOT_TYPES = ("implementation", "architectural", "data", "methodological", "measurement", "feasibility", "unknown")
LEVELS = ("experimental", "methodological", "strategic")
DECISIONS = ("continue", "redirect", "terminate", "escalate")
PURPOSES = ("develop", "tune", "select", "confirm")
ASSESSMENT_FIELDS = ("relevance", "evidence_strength", "constraint_fit", "overlap", "benefits_and_failure_modes",
                     "min_experiment_cost")
AGENT_NAMES = ("claude", "assistant", "agent", "codex", "gpt", "gemini", "astra", "auto")
_TOKEN = re.compile(r"[a-z0-9]+")
STOP = {"the", "a", "an", "of", "to", "and", "or", "in", "on", "for", "with", "is", "are", "be", "by", "at", "as",
        "it", "that", "this", "from", "we", "our"}


def tokens(text: str) -> set:
    return {t for t in _TOKEN.findall((text or "").lower()) if t not in STOP}


def jaccard(a: str, b: str) -> float:
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _human(name: str) -> bool:
    return bool(name) and name.strip().lower() not in AGENT_NAMES


def validate(reg: dict, duplicate_threshold: float = 0.75) -> Report:
    r = Report("gaps-validate")
    if reg.get("format") != FORMAT:
        r.error("FORMAT", f"format must be {FORMAT!r}")
    rigorous = reg.get("mode", "rigorous") == "rigorous"
    flag = r.error if rigorous else r.warn
    budget = reg.get("budget") or {}
    sealed = set(reg.get("sealed_sets") or [])
    gaps = reg.get("gaps") or []
    cycles = reg.get("cycles") or []

    ids = set()
    confirm_uses = {}
    all_designs = []  # (where, text) for duplicate detection
    for i, g in enumerate(gaps):
        gid = g.get("id") or f"gaps[{i}]"
        if g.get("id") in ids:
            r.error("DUPLICATE_ID", "gap id used twice", gid)
        ids.add(g.get("id"))
        for key in ("limitation", "severity", "uncertainty", "status"):
            if not g.get(key):
                r.error("MISSING_FIELD", f"gap lacks '{key}'", gid)
        if g.get("severity") and g["severity"] not in SEVERITY:
            r.error("BAD_SEVERITY", f"severity must be one of {list(SEVERITY)}", gid)
        if g.get("uncertainty") and g["uncertainty"] not in UNCERTAINTY:
            r.error("BAD_UNCERTAINTY", f"uncertainty must be one of {list(UNCERTAINTY)}", gid)
        if g.get("status") and g["status"] not in GAP_STATUS:
            r.error("BAD_STATUS", f"status must be one of {GAP_STATUS}", gid)
        if not g.get("evidence"):
            r.error("NO_EVIDENCE", "a limitation needs supporting evidence (result, failure ids, audit note)", gid)
        root = g.get("root_cause") or {}
        if root.get("type") and root["type"] not in ROOT_TYPES:
            r.error("BAD_ROOT_TYPE", f"root_cause.type must be one of {ROOT_TYPES}", gid)
        if not root.get("type"):
            flag("NO_ROOT_CAUSE", "say whether the weakness looks implementation-specific, architectural, data, "
                 "methodological, measurement or feasibility (or 'unknown')", gid)
        if g.get("status") == "resolved" and not g.get("resolution"):
            r.error("NO_RESOLUTION", "resolved gaps must say how, with evidence", gid)
        if g.get("status") in ("abandoned", "accepted-limitation") and not g.get("resolution"):
            r.error("NO_RESOLUTION", "closing a gap without solving it needs a stated reason", gid)

        attempts = g.get("attempts") or []
        max_per_gap = budget.get("max_cycles_per_gap")
        if max_per_gap is not None and len(attempts) > int(max_per_gap):
            r.error("GAP_BUDGET_EXCEEDED", f"{len(attempts)} attempts against a per-gap budget of {max_per_gap}", gid)
        for a in attempts:
            all_designs.append((f"{gid} attempt (cycle {a.get('cycle')})", a.get("summary", ""), "attempt"))

        lit = g.get("literature") or []
        stances = {x.get("stance") for x in lit if isinstance(x, dict)}
        if g.get("candidates") and rigorous and not stances & {"contradicts", "negative"}:
            r.warn("ONE_SIDED_LITERATURE", "no contradicting or negative evidence recorded for this gap's "
                   "candidate methods; search for it before investing", gid)
        disciplines = {x.get("discipline") for x in lit if isinstance(x, dict) and x.get("discipline")}
        if SEVERITY.get(g.get("severity"), 0) >= 3 and len(disciplines) <= 1 and lit:
            r.info("SINGLE_DISCIPLINE", "all literature for a high-severity gap comes from one discipline; "
                   "consider adjacent fields", gid)
        for k, c in enumerate(g.get("candidates") or []):
            missing = [f for f in ASSESSMENT_FIELDS if (c.get("assessment") or {}).get(f) in (None, "")]
            if missing:
                flag("MISSING_ASSESSMENT", f"candidate '{c.get('method', k)}' lacks {missing}", gid)

        for k, p in enumerate(g.get("proposed_experiments") or []):
            where = f"{gid}.proposed[{p.get('id', k)}]"
            level = p.get("level")
            if level not in LEVELS:
                r.error("BAD_LEVEL", f"level must be one of {LEVELS}", where)
            if not p.get("falsified_if"):
                flag("NOT_FALSIFIABLE", "proposed experiment has no stated result that would count against it", where)
            if level == "strategic" and not _human((p.get("approval") or {}).get("by", "")):
                r.error("STRATEGIC_WITHOUT_APPROVAL", "strategic changes need a named human approver before they run",
                        where)
            for use in p.get("uses_data") or []:
                name, purpose = use.get("set"), use.get("purpose")
                if purpose not in PURPOSES:
                    r.error("BAD_PURPOSE", f"data purpose must be one of {PURPOSES}", where)
                if name in sealed and purpose in ("develop", "tune", "select"):
                    r.error("SEALED_TUNING", f"sealed set {name!r} used to {purpose}; use development data", where)
                if name in sealed and purpose == "confirm":
                    confirm_uses.setdefault(name, []).append(where)
            all_designs.append((where, p.get("design", ""), "proposal"))

    for name, uses in confirm_uses.items():
        if len(uses) > 1:
            r.error("SEALED_REUSE", f"sealed set {name!r} is the confirmation set for {len(uses)} experiments; "
                    "each new cycle needs a new, versioned confirmation set (e.g. name@v2)", "; ".join(uses))

    for a in range(len(all_designs)):
        for b in range(a + 1, len(all_designs)):
            wa, ta, ka = all_designs[a]
            wb, tb, kb = all_designs[b]
            if "proposal" in (ka, kb) and jaccard(ta, tb) >= duplicate_threshold:
                r.warn("DUPLICATE_INVESTIGATION", f"'{wb}' closely repeats '{wa}' (token overlap "
                       f"{jaccard(ta, tb):.2f}); say what is different or drop it", wb)
    for a in range(len(gaps)):
        for b in range(a + 1, len(gaps)):
            if jaccard(gaps[a].get("limitation", ""), gaps[b].get("limitation", "")) >= duplicate_threshold:
                r.warn("DUPLICATE_GAP", f"gaps {gaps[a].get('id')} and {gaps[b].get('id')} describe the same "
                       "limitation; merge them", gaps[b].get("id", ""))

    max_cycles = budget.get("max_cycles")
    if max_cycles is not None and len(cycles) > int(max_cycles):
        r.error("BUDGET_EXHAUSTED", f"{len(cycles)} cycles run against a budget of {max_cycles}")
    spent = sum(float(c.get("cost", 0) or 0) for c in cycles)
    if budget.get("max_cost") is not None and spent > float(budget["max_cost"]):
        r.error("COST_EXCEEDED", f"cycles cost {spent:g} against a budget of {budget['max_cost']}")
    last_time = None
    for c in cycles:
        where = f"cycle {c.get('n')}"
        if c.get("decision") not in DECISIONS:
            r.error("BAD_DECISION", f"decision must be one of {DECISIONS}", where)
        if not c.get("audited_by"):
            r.error("UNAUDITED_CYCLE", "every completed cycle needs an independent audit of its evidence", where)
        elif c.get("audited_by") == c.get("implementer"):
            r.warn("SELF_AUDIT", "the implementer audited their own cycle; this is not independent", where)
        if c.get("level") == "strategic" and not _human(c.get("approved_by", "")):
            r.error("STRATEGIC_WITHOUT_APPROVAL", "a strategic cycle ran without a named human approver", where)
        t = parse_time(c.get("date", ""))
        if t and last_time and t < last_time:
            r.warn("CYCLE_ORDER", "cycles are not in date order", where)
        last_time = t or last_time

    every = int(budget.get("process_review_every", 3))
    reviews = sorted(int(p.get("cycle", 0)) for p in reg.get("process_reviews") or [])
    if cycles:
        last_cycle = max(int(c.get("n", 0)) for c in cycles)
        last_review = reviews[-1] if reviews else 0
        if last_cycle - last_review >= every:
            r.warn("PROCESS_REVIEW_DUE", f"no review of the research process itself in the last {every} cycles "
                   "(literature coverage, evaluation bias, collaboration bias)")

    for gid, why in stalled_gaps(reg):
        r.warn("STALLED", why, gid)
    r.data = {"gaps": len(gaps), "open": sum(1 for g in gaps if g.get("status") not in CLOSED),
              "cycles": len(cycles), "cost": spent}
    return r


def stalled_gaps(reg: dict) -> list:
    """A gap is stalled when its severity did not fall over its last `stall_cycles` recorded cycles."""
    window = int((reg.get("budget") or {}).get("stall_cycles", 2))
    out = []
    for g in reg.get("gaps") or []:
        if g.get("status") in CLOSED:
            continue
        history = [SEVERITY.get((c.get("severity_after") or {}).get(g.get("id")), None)
                   for c in reg.get("cycles") or [] if g.get("id") in (c.get("gaps_touched") or [])]
        history = [h for h in history if h is not None]
        if len(history) >= window + 1:
            recent = history[-(window + 1):]
            if all(recent[k + 1] >= recent[k] for k in range(window)):
                out.append((g.get("id"), f"severity has not fallen over the last {window} cycles; "
                                         "redirect, change level, or escalate"))
    return out


def priority(g: dict) -> int:
    return SEVERITY.get(g.get("severity"), 0) * UNCERTAINTY.get(g.get("uncertainty"), 1)


def next_step(reg: dict) -> dict:
    report = validate(reg)
    reasons = []
    hard = {"BUDGET_EXHAUSTED", "COST_EXCEEDED", "GAP_BUDGET_EXCEEDED", "STRATEGIC_WITHOUT_APPROVAL",
            "SEALED_TUNING", "SEALED_REUSE"}
    blocking = [f for f in report.findings if f.severity == "error" and f.code in hard]
    if blocking:
        reasons += [f"{f.code}: {f.message}" for f in blocking]
        return {"decision": "escalate", "reasons": reasons, "focus": None, "report": report.as_dict()}
    open_gaps = [g for g in reg.get("gaps") or [] if g.get("status") not in CLOSED]
    if not open_gaps:
        return {"decision": "terminate", "reasons": ["no open gaps: write up, including what was abandoned"],
                "focus": None, "report": report.as_dict()}
    stalled = dict(stalled_gaps(reg))
    movable = [g for g in open_gaps if g.get("id") not in stalled and g.get("status") != "escalated"]
    if not movable:
        reasons.append("every open gap is stalled or escalated: diminishing returns")
        return {"decision": "escalate", "reasons": reasons + [f"{k}: {v}" for k, v in stalled.items()],
                "focus": None, "report": report.as_dict()}
    focus = max(movable, key=priority)
    if stalled:
        reasons.append(f"redirect away from stalled gap(s) {sorted(stalled)}")
        return {"decision": "redirect", "reasons": reasons, "focus": focus.get("id"), "report": report.as_dict()}
    budget = reg.get("budget") or {}
    if budget.get("max_cycles") is not None and len(reg.get("cycles") or []) >= int(budget["max_cycles"]):
        return {"decision": "escalate", "reasons": ["cycle budget fully used: the human decides whether to extend"],
                "focus": focus.get("id"), "report": report.as_dict()}
    reasons.append(f"highest priority open gap is {focus.get('id')} (severity x uncertainty = {priority(focus)})")
    return {"decision": "continue", "reasons": reasons, "focus": focus.get("id"), "report": report.as_dict()}


def search_queries(gap: dict, adjacent: list | None = None) -> list:
    """Gap-conditioned literature queries: built from the observed limitation and suspected root cause,
    not from the project's topic. Deterministic, so the search plan itself can be reviewed and logged."""
    limitation = gap.get("limitation", "")
    cause = (gap.get("root_cause") or {}).get("hypothesis", "")
    core = " ".join(sorted(tokens(limitation)))[:120]
    cause_terms = " ".join(sorted(tokens(cause)))[:100]
    queries = [
        f"{core}",
        f"{core} {cause_terms}".strip(),
        f"{core} failure analysis OR negative result OR did not replicate",
        f"{core} systematic review OR meta-analysis",
        f"{cause_terms} remedy method evaluation".strip(),
    ]
    for c in gap.get("candidates") or []:
        m = c.get("method", "")
        if m:
            queries.append(f"{m} limitations OR criticism OR failure modes")
    for d in adjacent or gap.get("adjacent_disciplines") or []:
        queries.append(f"{core} {d}")
    seen, out = set(), []
    for q in queries:
        q = " ".join(q.split())
        if q and q not in seen:
            seen.add(q)
            out.append(q)
    return out
