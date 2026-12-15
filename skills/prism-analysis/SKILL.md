---
name: prism-analysis
description: PRISM data collection and analysis - collect data under a frozen plan, check train/test overlap, compute effect sizes with honest uncertainty (Wilson intervals, clustered bootstrap, multiple-comparison correction), code qualitative material with an audit trail, and turn results into ledger claims whose numbers are mechanically checked against the results file. Use when the user has results to analyse (for example k failures out of n), asks whether a difference is significant or needs a confidence interval, wants to compare systems or conditions, codes interviews or texts, or is about to write numbers into a report. Part of the PRISM suite; invoke directly as /prism-analysis.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM analysis

Utilities: `python ../prism/scripts/prism.py`.

## Procedure

1. **Check the inputs before analysing.**
   - `prism.py freeze-check <lock>`: the reporting run used the frozen artifacts.
   - `prism.py manifest-check <manifest>`: timing, seeds, hashes.
   - `prism.py dupes train.jsonl test.jsonl --field text --level casefold`: then state the limit. No exact overlap does not mean no contamination.
2. **Collect** under the plan. Read [references/data-collection.md](references/data-collection.md). Log exclusions with reasons as you go, not afterwards.
3. **Analyse the pre-registered primary outcome first**, exactly as planned. Then secondary and exploratory analyses, labelled as such. Read [references/statistical-analysis.md](references/statistical-analysis.md).
4. **Write results to a structured file** (`results.json`): counts with denominators, estimates, intervals, per-group breakdowns. Prose numbers are copied from this file, never retyped from memory.
5. **Make claims.** One ledger entry per claim, with evidence level, uncertainty and `result` evidence carrying `value`, `decimals` or `tolerance`, and the denominator. Negative results get entries too (`kind: negative`).
6. **Check:** `prism.py ledger-check .prism/ledger.json`, then `prism.py report-scan <draft.md> .prism/ledger.json` to find numbers in the prose that no claim backs.
7. **Surprises:** if a result contradicts the hypothesis or prior work, do not explain it away. Record it, run `mentor-decide --trigger surprising-result`, and add or update a gap (`prism-recursive`).

## Validate

- `numcheck` / `ledger-check` show no VALUE_MISMATCH, DENOMINATOR_MISMATCH, UNKNOWN_RESULT_KEY or OVERCLAIM_LEVEL.
- Every interval names its method and its resampling unit.
- Exploratory results are labelled exploratory in the ledger and in the text.

## Recover

- **A number in the draft does not match the results:** the results file wins. Fix the text, and if the wrong number was already shared, record a correction in the journal.
- **The analysis plan was not followed:** report both the planned and the actual analysis, and list it as a deviation.
- **Results changed on rerun:** stop. That is a reproducibility finding (`prism-reproduce`), not a reason to choose the better run.

## Example (historical, sanitised)

TRANSFER-3b reporting run (seed 2, frozen, 400 problems). Structural reuse without verification: 281/400 correct and **94/400 wrong answers shipped**. With verification against the new problem's constraints: 375/400 correct, 0 wrong. The 94 enter the ledger as `{"type":"result","key":"structural_unverified.wrong","value":94,"denominator_key":"structural_unverified.n","denominator":400}` with a Wilson interval (about 0.19–0.28) at evidence level `development` (an implementer-written generator).
