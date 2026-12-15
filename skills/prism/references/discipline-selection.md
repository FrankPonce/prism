# Discipline-aware method selection

Choose the method to fit the question. Do not fit the question to the method. A computational benchmark is the right tool for some questions and the wrong one for most of science and scholarship. Before you propose a design, classify the question, then pick from the matching row. Record the choice and its rationale in the manifest's `question` and `hypotheses` fields, or in the study protocol.

## 1. Classify the question

| Question type | Typical form | Primary evidence |
|---|---|---|
| Causal / interventional | "Does X change Y?" | Randomised or controlled comparison; quasi-experiment when you cannot randomise |
| Predictive / engineering | "Does system A do task T better than B?" | Held-out evaluation, ablations, baselines, cost |
| Descriptive / measurement | "How common is X? How large is Y?" | Representative sample, validated instrument, uncertainty |
| Explanatory / mechanistic | "Why does X happen? Through what process?" | Process tracing, mediation, mechanism experiments, case comparison |
| Interpretive / meaning | "How do people understand or experience X?" | Qualitative data, reflexive analysis, thick description |
| Historical / textual | "What happened, what did this text mean, how did it travel?" | Sources and their provenance, criticism of sources, corroboration |
| Formal / theoretical | "Does Y follow from assumptions A?" | Proof, counterexample, simulation as a sanity check |
| Design / normative | "What should be done, built or valued?" | Argument from explicit criteria, stakeholder evidence, trade-off analysis |

## 2. Method families and what "rigour" means in each

| Family | Rigour looks like | Pre-commitment device | Typical threats |
|---|---|---|---|
| Computational benchmark | Frozen code and data, held-out or sealed test, strong baselines, ablations, controls, seeds | Preregistration + freeze lock | Leakage, tuning on test, weak baselines, cherry-picked seeds |
| Lab or field experiment | Randomisation, blinding, power analysis, manipulation checks | Registered report / preregistration | Demand effects, attrition, multiple outcomes |
| Clinical / health | Protocol registration, allocation concealment, CONSORT-style reporting, ethics approval | Trial registry | Selective outcome reporting, small samples |
| Survey / measurement | Sampling frame, validated instruments, response-rate reporting, weighting | Analysis plan before fieldwork | Non-response, measurement invariance |
| Quasi-experimental / observational | Identification strategy stated in advance (DiD, RD, IV, matching), robustness and placebo tests | Pre-analysis plan | Confounding, specification search |
| Qualitative (interviews, ethnography) | Explicit sampling logic, audit trail, reflexivity, negative-case analysis, member checking where appropriate, saturation argued not asserted | Protocol + coding frame versions in the journal | Confirmation bias, over-claiming generality |
| Historical / archival / textual | Provenance of every source, source criticism, corroboration across independent sources, contrary evidence engaged | Research log of searches and archives consulted | Survivorship of sources, anachronism, single-source claims |
| Formal / theoretical | Assumptions stated, proofs checked (ideally mechanically), boundary cases | None needed beyond the statement | Hidden assumptions |
| Design / normative | Criteria fixed before options are judged, stakeholders identified | Criteria list in the journal | Post-hoc rationalisation |

## 3. How PRISM's tools map across disciplines

- **Claim ledger:** in qualitative and humanities work, `artifact` evidence points to coded excerpts, field notes or archival images (with hashes). `observation` evidence points to locations in transcripts. `citation` evidence carries a quote and locator. The evidence-level ladder still applies: one interview is exploratory, while a pattern that survives negative-case analysis across a purposive sample is stronger.
- **Freeze lock:** freeze the codebook version and the analysis plan before you code the confirmatory half of the material, just as you would freeze a scorer.
- **Duplicate detection:** in text corpora, check that the training or illustration set and the analysed set do not overlap.
- **Blind assessments:** independent coders commit their codes before comparing (`prism.py blind-*`). That is commit-reveal for inter-coder reliability.
- **Gap registry:** works unchanged. Limitations can be methodological ("our sample is only urban schools") as well as technical.

## 4. Worked contrast (illustrative)

The same topic, three questions:
- "Does an AI feedback tool raise essay grades?" Causal. Randomise classes and preregister the primary outcome and grading rubric. Blind the graders to condition.
- "How do teachers decide whether to trust the tool's feedback?" Interpretive. Run semi-structured interviews with purposive sampling, a reflexive memo and negative cases ("teachers who never use it"). Report themes with excerpts; no p-values.
- "When did written-feedback practices change in Finnish schools?" Historical. Use curricula, inspection reports and teacher journals with provenance, and corroborate across source types.

Forcing the second or third question into a benchmark would produce numbers that answer none of them.
