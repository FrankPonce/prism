# Tutorial 3: Design a fair experiment

**Goal:** a design in which the result you hope for could fail to appear, and in which a broken pipeline would show itself.
**Skills:** `prism-plan`, `prism-guardian` if anything costs money.

## Example: TRANSFER-3 → TRANSFER-3b (historical, sanitised)

**Question:** can a solver reuse procedures from earlier cases to solve new problems more cheaply?

**First design (TRANSFER-3).** Retrieve a similar earlier case and adapt its procedure. Measure search nodes and the number of wrong procedures tried.
- Result: about 56× cheaper than solving from scratch, and **0 wrong procedures tried**.
- The flaw: a borrowed procedure only *ordered* a complete, fully checked search, so it could never produce a wrong answer. The zero was guaranteed by the design, not earned by the method.

**Fair redesign (TRANSFER-3b).**
1. Borrowed procedures solve the new problem **with the source case's checker**, as real reuse would. Now reuse *can* be wrong.
2. Add deceptive near-matches: problem families that look like a known case but have an extra constraint.
3. Arms: structural vs surface retrieval × unverified / verified against the new problem / verified + optimality bound. Baseline: solve from scratch.
4. The harness is frozen before the reporting run. Seed 1 was used to fix the harness; seed 2 was run once (400 problems).
5. Report wrong answers shipped, not just success.

**Result:** unverified structural reuse shipped **94/400** wrong answers (surface 79). Verification caught all of them for about 0.015 ms each. Feasibility checks missed 25/91 suboptimal answers; an optimality bound fixed that at the cost of most of the speed-up.

## The fairness checklist

1. **Can the bad outcome happen at all?** If not, the design cannot test the claim. Inject the failure deliberately once to make sure the metric sees it.
2. **Tiers:** what is development, held-out, sealed? Who is custodian?
3. **Baselines:** trivial, current practice, strongest fair competitor, the simple version of your idea.
4. **Controls:** corrupted model, shuffled labels, reset state. They should fail.
5. **Seeds:** development seeds for building; one pre-declared reporting seed, run once after freezing.
6. **Metrics:** one primary; harms (wrong answers, false activations) reported beside successes.
7. **Independence:** were the test items written by someone who did not write the system or its training data?
8. **Budget:** time, compute, money. Anything paid goes through GUARDIAN with a smoke test first.

## Outside computer science (illustrative)

A school trial of a reading app. Randomise *classes*, not pupils, because pupils in one class share a teacher. Have reading tests marked by people blind to condition. Use an active control (a non-reading app with equal screen time) so the comparison is not "app vs nothing". Preregister the primary outcome. The "can the bad outcome happen" check is a power analysis: could this sample detect the smallest effect you care about?
