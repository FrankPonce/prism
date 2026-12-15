# Preregistration and freezing in practice

**Why:** results chosen after seeing data look stronger than they are. Preregistration separates confirmatory from exploratory work, and freezing makes the confirmatory run checkable.

## Lightweight vs rigorous

- **Lightweight:** write the primary question, primary metric and decision rule in the journal before you run (`journal-append --kind decision`). Label everything else exploratory.
- **Rigorous:** full template (`../prism/assets/templates/preregistration.md`), journalled. If the field has a registry (OSF, AsPredicted, clinical trial registries) and the human director agrees, register there too. External registration is a publication step, so it needs approval.

## Sequence for a confirmatory run

1. Preregister (date, journal hash).
2. Build and debug on development data and seeds only.
3. **Freeze:** commit the code; `prism.py freeze <code> <scorer> <configs> <inputs> --out freeze.lock.json`; record the lock hash in the journal and the manifest (`status: frozen`, `frozen_at`).
4. Smoke test the frozen pipeline on development data.
5. Run the reporting seed once (`status: run`, `run_at`).
6. `freeze-check` again before reporting. If anything changed, the run is invalid. Say so and rerun from a new freeze.

## Deviations

Record every deviation with date, reason and whether it was made before or after seeing outcomes. Report deviations in the write-up. A deviation is not a failure. Hiding one is.

## Historical cases

- **Pilots that did not survive.** In an earlier project of the owner's, positive 5–20-seed pilots for two new mechanisms both failed preregistered replication. Only the large-effect result survived. Lesson: treat pilots as hypotheses; confirm with fresh seeds or a sealed panel.
- **Reproducibility regression (PLAN-1).** The PLAN-1 composition results were frozen at commit e309495 and reproduce exactly there. A later commit (ca72bdf, a planner change in another work item) carried the message "PLAN-1 frozen metrics unchanged". That was true of the headline metrics, but the raw-lexicon ablation drifted from 0.464 to 0.263. The frozen numbers stand and the drift is recorded. A commit message is a claim; check it with `numcheck` against a rerun.
