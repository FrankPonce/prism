---
name: prism-plan
description: PRISM research planning - turn an idea into a falsifiable question and hypotheses, pick a design that fits the discipline, choose fair baselines and controls, size the study, and preregister before data. Use when the user has a research idea, asks "how should I test this", wants a study or experiment designed, needs baselines, a power analysis, a sampling plan, or a preregistration, in any field (lab, field, clinical, computational, qualitative, humanities). Part of the PRISM suite; invoke directly as /prism-plan.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM plan

The utilities live in the core skill: `python ../prism/scripts/prism.py` (relative to this folder). Read `../prism/SKILL.md` for the invariants if it is not already loaded.

## Procedure

0. **Plan on one page** before building anything: milestones, budgets, kill criteria and roles. Read [references/research-planning.md](references/research-planning.md).
1. **Question.** Write the question in one sentence and classify it with `../prism/references/discipline-selection.md`. If it is vague ("is my model smart?"), split it into questions that evidence can answer (see the example). Record it in `.prism/state.json` → `question`.
2. **Hypotheses.** For each one, write the prediction *and* the result that would count against it. Read [references/hypothesis-formulation.md](references/hypothesis-formulation.md). Include the boring prediction ("no difference") when it is plausible.
3. **Design.** Pick units, conditions, assignment, blinding and the evidence tiers: which data are development, held-out or sealed, and who is custodian. Read [references/experimental-design.md](references/experimental-design.md).
4. **Baselines and controls.** At least one simple baseline, the strongest fair competitor, and controls that would expose a broken pipeline. Read [references/baseline-selection.md](references/baseline-selection.md).
5. **Size and budget.** Run a power analysis, or for qualitative work write a sampling and saturation argument. Write time and money budgets. Anything paid goes through `prism-guardian`.
6. **Manifest.** `prism.py manifest-new --id <id> --title ... --mode <mode> --question ... --input dev=<path> ... --out experiments/<id>/manifest.json`, fill every TO-FILL, add the path to `state.json` → `experiments`.
7. **Preregister (rigorous mode).** Copy `../prism/assets/templates/preregistration.md` and fill it in. Journal it with `prism.py journal-append .prism/journal.jsonl --kind decision --event '{"action":"preregister","ref":"<path>"}'`, then put the reference and time in the manifest. Read [references/preregistration.md](references/preregistration.md).
8. **Explain the design choice** to the researcher if `prism.py mentor-decide` says so (trigger `consequential-decision`).

## Validate

- `prism.py manifest-check experiments/<id>/manifest.json`: no NOT_FALSIFIABLE, NO_PRIMARY_METRIC, NO_BASELINE or SEED_REUSE.
- Every hypothesis has a falsification condition someone else could check without asking you.
- The design states which data the implementer may never see.

## Recover

- **Already looked at the test data:** that data is now development evidence. Say so in the manifest (`evidence_level: development`) and plan a fresh held-out or sealed set.
- **The question turns out to be several questions:** split it into one manifest each, with its own primary metric.
- **No fair baseline exists:** build the simplest credible one yourself and label it; never report a number with no comparison.

## Example (historical, sanitised)

Owner's question in REI II: "Are we making REI smart or just a good agent?" Split into: (a) on requests from task classes REI was never coded for, what share does she complete correctly, and what share does she get wrong? (b) is the competence coming from implementer-written rules? Design: a held-out "novel competence" benchmark whose items are written and held by a human custodian. The implementer builds only the runner and scorer. Results are reported per novelty class with Wilson intervals, with wrong answers reported beside correct ones and safe fails separately. A run counts only on a clean, tagged commit.
