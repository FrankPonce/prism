# Adversarial auditing checklist

Work down the list. For each item, write found / not found / not checkable.

## Claims and evidence
- Does each headline claim appear in the ledger, with an evidence level that matches how the data were used? (Implementer-written or tuned-on data is development evidence.)
- Do the numbers in the text match the results file (`numcheck`, `report-scan`)?
- Are denominators, intervals and per-group breakdowns reported? Are wrong answers reported beside correct ones?
- Is anything said in the abstract or summary that the results section does not support?

## Design and leakage
- Did anyone see the test items, or tune on them (thresholds, prompts, checkpoints)?
- Was the reporting seed used during development (`manifest-check` → SEED_REUSE)?
- Exact and near-duplicate overlap; shared authors between training and evaluation data; templated generators.
- A text-blind or position-only baseline. If it scores well, the task leaks its labels.

## Robustness
- Ablations: remove each component. Does the claimed mechanism matter?
- Controls: corrupted model, shuffled labels, reset or shuffled state. (In LIQUID CORTEX, resetting or shuffling state *improved* recurrent models, which undercut the claimed mechanism.)
- Another seed, another data author, another engine or quantisation.
- Minimal pairs that flip one premise: "including" vs "excluding".

## Reproducibility
- Rerun from the recorded commit with the recorded inputs (`prism-reproduce`). Did later commits change any frozen number? Check, don't trust commit messages.

## Process
- Were negative results and deviations reported?
- Did the work optimise against a judge or reviewer score? Look for many reframings without new evidence.
- Did one agent's view anchor the others? Look at the blind commitments.

## Output
A table of claims and verdicts, the strongest objection, one discriminating test, and what result would change the verdict.
