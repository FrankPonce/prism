---
name: prism-recursive
description: PRISM recursive research protocol - at each experimental milestone, audit the evidence, reassess what blocks progress, update a structured research gap registry, run gap-driven literature discovery, choose experimental, methodological or strategic refinement, and decide to continue, redirect, terminate or escalate within explicit iteration and cost budgets. Use when a milestone or experiment has finished, results are disappointing or surprising, progress has stalled, the user asks "what next", "are we on the right track", "should we pivot or stop", or a gap registry (.prism/gaps.json) exists. Part of the PRISM suite; invoke directly as /prism-recursive.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM recursive

Read `../prism/references/recursive-research.md` (the protocol) and `../prism/references/recursive-worked-example.md` (a real history). Utilities: `python ../prism/scripts/prism.py`.

## Procedure (one cycle)

1. **Audit first.** Invoke `prism-audit` on the milestone's claims before interpreting them yourself. A cycle without an audit is invalid (UNAUDITED_CYCLE).
2. **Reassess.** Answer the seven questions in the protocol, in the journal (`--kind decision`). Keep each answer short and point to evidence.
3. **Update `.prism/gaps.json`:** new gaps, severity and uncertainty changes, root-cause type, attempts (with this cycle's number), and status changes with resolutions.
4. **Discover.** For the top gap, generate queries with `prism.py gaps-queries .prism/gaps.json --gap <id> --adjacent "<field>"` and run `prism-literature` in gap-driven mode. Fill `literature` (with stance) and assess the `candidates`.
5. **Propose the minimal falsifiable experiment** at the lowest level that can move the gap: experimental, then methodological, then strategic. Strategic proposals need `approval.by` = the human director before anything runs.
6. **Check:** `prism.py gaps-check .prism/gaps.json`, then `prism.py gaps-next .prism/gaps.json`.
7. **Decide with the human** when the result is escalate, or when the proposal is strategic or over budget. Otherwise continue with `prism-plan` (manifest, preregistration) and `prism-guardian` if it costs money.
8. **Record the cycle** in `cycles` (n, date, gaps_touched, level, cost, implementer, audited_by, decision, severity_after). Set the milestone's `reassessed: true` in `state.json`. Run `mentor-decide --trigger direction-change` if the direction changed.

## Validate

- `gaps-check` passes. The decision matches `gaps-next`, or the journal says why it differs.
- Every proposed experiment has `falsified_if`, uses only development data for development, and confirms on a new versioned set.
- Each closed gap has a resolution with evidence.

## Recover

- **Budget exhausted (BUDGET_EXHAUSTED, COST_EXCEEDED):** stop and escalate with a summary: what was learned, what remains, and the cost of the next step.
- **STALLED:** change level (experimental → methodological → strategic) or redirect to another gap. Do not run a fourth variation of the same idea.
- **DUPLICATE_INVESTIGATION:** state what is genuinely different, or drop the proposal.
- **Someone tuned on sealed data (SEALED_TUNING):** that set is now development data. Record it, retire the set, and ask the custodian for a new version.

## Process review (every few cycles)

Ask whether the literature is narrow, whether the evaluation favours our own data style, and whether agents are anchoring on one reviewer. Record the answers in `process_reviews`. Reviewer approval is diagnostic only. Never run cycles to raise a reviewer's score.
