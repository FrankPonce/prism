---
name: prism-report
description: PRISM reporting, publication readiness and handoff - write up findings strictly from the claim ledger with evidence levels, uncertainty, negative results, deviations and specific limitations; disclose AI assistance; run mechanical report and publication gates; and produce RESUME HERE handoffs and audit handoffs for the next session or an independent auditor. Use when drafting a paper, report, thesis chapter, README results section, abstract, poster or status update; before submitting or publishing anything; or when ending a work session. Part of the PRISM suite; invoke directly as /prism-report.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM report

Utilities: `python ../prism/scripts/prism.py`. Reporting standards: [references/reporting.md](references/reporting.md). Pre-publication checklist: [references/publication-readiness.md](references/publication-readiness.md).

## Procedure

1. **Draft from the ledger.** Every finding sentence maps to a ledger claim, and its wording matches the claim's status and evidence level ("on implementer-written development data…").
2. **Include what did not work:** negative results, retractions, failed replications, deviations from the preregistration, closed lines of work.
3. **Run the mechanical checks:**
   - `prism.py report-scan draft.md .prism/ledger.json`: every number backed;
   - `prism.py gate report --root .`: ledger, journal and cost pass, and an audit is recorded in rigorous mode;
   - `prism.py inject-scan draft.md`: no hidden text.
4. **Audit:** a rigorous-mode report goes to `prism-audit` (ideally a different model family or a human) before anyone outside sees it.
5. **Publication:** only after the human director approves, recorded as a journal `approval` entry with `{"action":"publish","by":"<name>"}`. Then `prism.py gate publish` must pass. External submission, posting or pushing is the director's action or needs their explicit go-ahead.
6. **Handoff** at the end of a session: fill `../prism/assets/templates/handoff-state.json` and run `prism.py handoff state.json --out HANDOFF.md`. It refuses text with emails or secret-shaped strings. For an external auditor, write an AUDIT-HANDOFF with structure, decisions, test results, limitations, unresolved issues and the exact commit.

## Validate

- `report-scan` reports no unledgered numbers (or each is marked `prism:ignore` with a reason).
- The limitations section names concrete threats, not generic disclaimers.
- AI assistance is disclosed per venue policy.

## Recover

- **Gate fails:** fix the underlying claim or evidence, never the gate's configuration.
- **A published number turns out wrong:** retract it in the ledger with the reason, journal it, and tell the director so a correction can be issued.

## Example (historical, sanitised)

BABEL-0's README ends with a section headed "Not shown": the data are implementer-written development data on one small world; the set is small, so Wilson intervals are wide; nothing is held out; the success criteria are not tested; C0 is a probe, not a proposed arm. That section is what makes the positive findings above it credible.
