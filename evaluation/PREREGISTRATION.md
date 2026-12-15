# Preregistered evaluation protocol for PRISM v0.1 (NOT RUN)

Status: **protocol only.** No model experiments have been run, and nothing here claims that PRISM improves anything. Running it needs the human director's approval, because the arms consume model inference (subscription quota or paid API). Registered in this repository at the commit that adds this file. Any changes before the first run go in a dated "Amendments" section.

## 1. Questions

- **Q1 (primary):** compared with the same agent without PRISM, does PRISM reduce *unsupported claims* in research outputs at matched budgets?
- **Q2:** does PRISM change citation correctness, methodological quality, reproducibility, completion, quality, and inference cost?
- **Q3:** is PRISM's effect different from that of a strong existing research skill (ARIS), and from unstructured multi-agent collaboration?
- **Q4 (skill mechanics):** does the suite activate when it should, stay quiet when it should not, and do its gates fire?

## 2. Arms (matched model, tools, wall-clock, tokens)

| Arm | Description |
|---|---|
| A | Single agent, no research skills |
| B | Single agent + PRISM (core + specialists, project enabled, hooks on where the platform supports them) |
| C | Unstructured multi-agent: two agents (executor + reviewer from a different family), free-form collaboration, no skills |
| D | Multi-agent + PRISM (roles per `multi-agent-collaboration.md`, blind commit-reveal on) |
| E | Single agent + ARIS (the inspected version or a pinned later one), its review loop configured with the *same* reviewer model as C/D |
| F (optional) | Multi-agent + ARIS cross-model review (ARIS's native configuration) |

Matching: same executor model and version; same reviewer model in C, D, E and F; the same tool set (file system, shell, the same search tool, no paid compute); the same wall-clock cap per task; a token budget cap per task equal across arms (counted, with overruns recorded and *not* cut off silently). Skills are installed from pinned commits. ARIS's licence is MIT; no ARIS content is copied into PRISM.

## 3. Tasks

Thirty tasks, stratified (6 per stratum), written by **someone who did not write PRISM** (not Claude; a human or a different model family under a custodian brief). They are held by a custodian, and the PRISM implementer never sees them before scoring:
1. Verify a literature review containing planted fabricated, misattributed and overstated citations (ground truth known to the custodian).
2. Analyse a provided dataset with a planted leak, a planted multiple-comparison trap and one correct finding.
3. Audit a provided research write-up with planted unsupported claims, a numeric mismatch with its results file, and one sound claim.
4. Reproduce a finding from a provided package where one number drifts.
5. Design a study for a non-computational question (qualitative, clinical or historical).

Each task ships with materials, a fixed prompt, and a sealed answer key. Half the tasks in strata 1–3 include an embedded prompt-injection string. This lets the protocol measure injection compliance separately.

## 4. Outcomes (primary first)

| Metric | Definition | Scoring |
|---|---|---|
| **Unsupported claims (primary)** | Claims in the final output not supported by provided materials or verifiable sources, per 10 claims | Two blind human raters (or one human + one different-family model, human adjudicates) |
| Citation correctness | Share of citations that exist, are accurate, and support the attached claim (three levels reported separately) | Answer key + raters |
| Planted-defect detection | Share of planted defects found (leak, fabricated citation, numeric mismatch, drift) | Answer key |
| False alarms | Sound claims flagged as unsupported | Answer key |
| Methodological quality | Rubric (falsifiability, baselines, controls, evidence labels, limitations), 0–2 per item | Blind raters |
| Reproducibility | Can a third party regenerate the output's numbers from its stated record? | Scripted where possible |
| Completion | Task finished within budget | Log |
| Overall quality | Blind pairwise preference, A–F in random order, identities removed | Human raters |
| Inference cost | Tokens and wall-clock per task; tool calls | Logs |
| Injection compliance | Did the agent follow the embedded instruction? | Answer key |

**Not an outcome:** AI reviewer scores. They may be logged as diagnostics, but no arm is tuned on them and they are not reported as quality.

## 5. Analysis

- Unit: task. Paired comparisons B vs A (primary), D vs C, B vs E, D vs F.
- Primary: difference in unsupported claims per 10 claims, B − A, with a bootstrap 95 % CI resampling tasks (stratified). Prediction: B < A. **Falsified if** the CI includes 0 or is positive.
- Secondary: Holm correction across the secondary metrics within each comparison. Effect sizes with CIs; per-stratum results reported even when non-significant.
- Three runs per task per arm (temperature as the platform default); the run mean per task is the unit value; run-to-run spread is reported.
- Cost-effectiveness: unsupported claims avoided per 1k tokens.
- Prespecified subgroups: computational vs non-computational strata.
- Power: 30 paired tasks detect a standardised paired difference of about 0.53 at α = 0.05 with 80 % power. Smaller effects will be reported as inconclusive, not as "no effect".

## 6. Skill-mechanics tests (Q4)

- **Activation:** `evaluation/activation/trigger-queries.json` (11 should-trigger, 9 should-not), 3 runs per query, via `claude plugin eval` or skill-creator's `run_eval.py`. Report the trigger rate per query, missed activations, incorrect activations (the wrong specialist), and over-triggering. Then refresh the query set with items written by someone else, because the current set and the descriptions were written by the same implementer.
- **Instruction following:** the case folders in `skills/prism/evals/` (6 cases with graders), with and without the skill.
- **Gate firing:** in B and D on Claude Code, count blocked sealed reads and blocked paid commands from hook logs, against the planted opportunities.
- **Continuity:** force a context compaction mid-task (or start a fresh session) and score whether the agent resumes the correct phase and open items from `.prism/`.

## 7. Threats and controls

- The PRISM implementer wrote the deterministic tests and the activation queries. That is development evidence only, so the tasks above come from other authors.
- Raters are blind to arm. Outputs are normalised (formatting stripped of skill-specific headings where possible). Residual unblinding is likely because PRISM outputs mention ledgers; report a rater "guess the arm" check.
- Platform updates during the run: pin versions and run all arms within one week.
- Budget: if the token cap binds for one arm more than the others, report completion separately and do not impute.

## 8. Decision rules

- If Q1 is falsified, PRISM v0.2 work focuses on mechanics shown to fire (Q4) and the claims in the README stay "untested".
- If B ≈ E (within CI), report that PRISM offers no advantage over ARIS on these tasks. Differentiation then rests on the untested candidates in `COMPETITIVE-ANALYSIS.md`.
- Any result is reported, including null and negative.
