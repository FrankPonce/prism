---
name: prism-audit
description: PRISM adversarial audit and multi-agent collaboration - independently check another agent's (or your own earlier) research claims against artifacts, try to break results with controls, ablations and corrupted inputs, collect blind initial assessments before discussion, resolve disagreements by evidence and escalate to the human. Use when asked to review, audit, critique or sanity-check research, results, a paper draft or an experiment; when setting up roles between several agents (strategist, engineer, auditor, evaluator); or before reporting any finding. Part of the PRISM suite; invoke directly as /prism-audit.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM audit

Utilities: `python ../prism/scripts/prism.py`. Roles and the exchange protocol: [references/multi-agent-collaboration.md](references/multi-agent-collaboration.md).

## Procedure

1. **Fix your independence status first.** Who wrote the work? Are you the same model family, the same session, or someone with access to the implementer's reasoning? Record it. A same-model audit in a fresh context is useful, but it is not independent verification.
2. **Blind first assessment.** Before reading the implementer's interpretation, read only the question, the design and the raw results. Write your assessment and commit it: `prism.py blind-open <reg> --round <id> --expected <you> --expected <other> --question "..."`, then `blind-commit`. After every expected party has committed, `blind-reveal`.
3. **Mechanical checks:** `freeze-check`, `manifest-check`, `ledger-check`, `report-scan`, `journal-verify`, and `dupes` where there is a train/test split. Each failure is a finding.
4. **Adversarial checks.** Read [references/adversarial-auditing.md](references/adversarial-auditing.md). Rerun what you can. Try the controls the implementer did not: shuffled labels, corrupted model, trivial baseline, a different data author, a different seed.
5. **Claim-by-claim verdict:** supported / overstated / unsupported / cannot tell, with the evidence. Update the ledger's `confirmations` (with your `independence`) or `contradicted_by`.
6. **Disagreements:** resolve them by new evidence when a cheap discriminating test exists. Otherwise escalate to the human director with both positions, the evidence for each, and the test that would decide it. Agreement between agents is not evidence.
7. Record the audit in `state.json` → `last_audit` and in the journal (`--kind audit`). Use `../prism/assets/templates/audit-request.md` when the auditor is outside this session.

## Validate

- `blind-check` passes (no COMMITTED_AFTER_REVEAL or ASSESSMENT_CHANGED).
- Every claim in the report has a verdict, and every "overstated" verdict has a proposed rewording.

## Recover

- **You read the interpretation before writing your assessment:** say so in the audit record. Do not pretend it was blind.
- **You cannot rerun something** (no access, cost): mark the verdict "cannot tell" and list the access needed.
- **The implementer disputes a finding:** ask for the discriminating test, not for more argument.

## Example (historical, sanitised)

In the Automata project an auditor (Astra, a different model family) reviewed each pushed commit and returned hash-bound verdict files. The implementer treated these as strong input, not orders: where the repository's evidence contradicted an audit suggestion, the implementer did the better-supported thing and recorded the disagreement. Audits corrected several claims. They were retracted explicitly in the docs, for example "rehearsal improves the gym", which was not significant at the deployed quantisation.
