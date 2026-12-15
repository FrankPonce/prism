---
name: prism-reproduce
description: PRISM reproduction protocol - freeze artifacts before a reporting run, then reproduce a reported finding from its recorded commit, data hashes, config and seeds, compare every number against the claim ledger, and record drift as a finding. Use when asked to reproduce, replicate or rerun a result (your own, a colleague's, a paper's), to check whether a refactor or a later commit (HEAD) changed or drifted frozen numbers, to prepare a confirmatory run, or before publishing. Part of the PRISM suite; invoke directly as /prism-reproduce.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM reproduce

Utilities: `python ../prism/scripts/prism.py`. Details and the replication ladder: [references/reproduction.md](references/reproduction.md).

## Procedure

1. **Identify exactly what is claimed:** the ledger ids, numbers, commit, inputs (hashes) and seeds. If any of these is missing, the first finding is "not reproducible as reported", and you then ask for them.
2. **Recreate the environment** at the recorded commit, in a clean checkout or worktree. Record the interpreter, library versions, hardware and precision. Never modify the original working copy.
3. **Check the inputs:** `prism.py hash <data>` against the manifest, and `freeze-check` against the lock if one exists.
4. **Run as documented** with the recorded seeds. If you must deviate (missing data, different hardware), record each deviation before seeing the outcome.
5. **Compare:** put the rerun's outputs in a results file and run `prism.py numcheck .prism/ledger.json rerun-results.json`. Classify each claim as exact / within stated tolerance / drifted / failed.
6. **Then check later commits.** Rerun at HEAD too. If HEAD differs from the frozen commit, the drift is a separate finding: the frozen result still stands, and the later change is a reproducibility regression to explain.
7. Record the outcome in the ledger (`confirmations` with `method: reproduction` and your independence level) and in the journal.

## Validate

- Every claimed number has a rerun value and a classification.
- Deviations were recorded before the comparison.

## Recover

- **Nondeterminism:** run several times and report the spread. Pin threads and batch size, and use one engine (for example `-np 1` for llama.cpp comparisons).
- **Missing artifacts:** reproduce what you can and list what is missing. Never fill gaps with guesses.
- **Your rerun disagrees with the paper:** report both, then look for the cause (version, data, seed) before concluding which is right.

## Example (historical, sanitised)

BABEL-0 began with reproduction. `compose/evaluate.py final` at the frozen commit e309495 reproduced every PLAN-1 figure exactly (learned lexicon 1.000 on withheld compositions, 0.117 on withheld paraphrases, retrieval 0.078, raw-lexicon ablation 0.464). At HEAD the headline figures were unchanged but the raw-lexicon ablation was 0.263, traced to a later planner commit whose message said the frozen metrics were unchanged. The frozen numbers stand; the drift is recorded as a reproducibility regression.
