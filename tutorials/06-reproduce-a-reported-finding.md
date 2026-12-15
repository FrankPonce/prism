# Tutorial 6: Reproduce a reported finding

**Goal:** establish whether a number can be regenerated from its record, and treat any drift as a finding.
**Skills:** `prism-reproduce`.

## Historical case: PLAN-1 and the drifting ablation (sanitised)

PLAN-1 (a learned lexicon plus a generic grammar and bounded planner for calendar requests) was frozen at commit `e309495` and evaluated once on fresh seeds 100–104. Reported: learned lexicon 1.000 plan success on withheld compositions, 0.117 on withheld paraphrases, retrieval 0.078, and a raw-precision-lexicon ablation of **0.464**.

A day later (15 Dec 2026), BABEL-0 began by reproducing PLAN-1:
- At `e309495`, `evaluate.py final` reproduced **every** figure exactly.
- At HEAD the headline figures were unchanged, but the raw-lexicon ablation was **0.263**.
- The cause was a later planner change (`ca72bdf`) made for a different work item. Its commit message said "PLAN-1 frozen metrics unchanged", which was true for the headline metrics but not for the ablation.
- Resolution: the frozen numbers stand (they reproduce at their commit), and the drift is recorded as a reproducibility regression. Nobody "updated" the paper number to the new value.

## Steps you can practise (on any project with a results file)

1. **Collect the record:** commit, inputs and their hashes, config, seeds, command line, and the ledger claims with their values.
2. **Clean environment:** `git worktree add ../repro <commit>`. Never reuse a dirty working copy.
3. **Check inputs:** `prism.py hash <data>` against the manifest; `prism.py freeze-check freeze.lock.json --base ../repro`.
4. **Rerun** exactly as documented, writing outputs to `rerun-results.json` with the same keys.
5. **Compare:** `prism.py numcheck .prism/ledger.json rerun-results.json`. Mismatches appear as VALUE_MISMATCH, with the rounding rule used.
6. **Then check HEAD:** rerun at the current commit. A difference here is drift: investigate which commit introduced it (`git bisect` with the rerun as the test).
7. **Record:** for each claim, exact / within tolerance / drifted / failed, as a ledger `confirmations` entry (`method: reproduction`). Journal the finding.

The test suite contains this case in miniature: `tests/test_ledger_numcheck.py::test_drifted_value_is_caught` reports 0.263 against a frozen 0.464.

## Outside computer science (illustrative)

Reanalysing a published survey: obtain the data and code from the replication package, check the file hashes match the package's manifest, and rerun. A table that differs in the third decimal is a rounding question. One that differs in sign is a finding, and should go to the original authors before anyone else.
