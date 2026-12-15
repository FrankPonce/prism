# Worked example: recursive research in REI II and Automata (historical, sanitised)

**Label:** the events, numbers and commits are historical (sources: REI II `SESSION-STATE.md` at 2274142, `research/rei2/babel/README.md` at 22beab1, `research/rei2/transfer3/README.md` at f18dcf8, the Automata research report §4.15–4.17 and `HANDOFF.md` §0000 at 198eb53). The gap registry below is a **retrospective reconstruction**: the projects tracked these gaps in prose and audit rounds, not in this format. The severity ratings and level labels are the reconstructor's judgement. The machine-readable version is `examples/rei-ii-gap-registry.json` in the PRISM repository, and it passes `gaps-check`.

## Cycle A: experimental level, TRANSFER-3 → 3b (a measurement gap)

- **Milestone:** TRANSFER-3 showed that adapting retrieved procedures cut search cost about 56×, with "0 wrong procedures tried".
- **Reassessment Q2 (unverified assumptions):** could the design have produced a wrong answer at all? No. A borrowed procedure only ordered a complete, fully checked search. The zero was guaranteed by construction.
- **Gap:** "the evaluation cannot observe harmful reuse". Root cause: *measurement*.
- **Refinement (experimental):** TRANSFER-3b let borrowed procedures enforce only their source case's constraints, with deceptive near-matches. Frozen, seed 2, run once.
- **Result:** unverified structural reuse shipped **94/400** wrong answers (surface reuse 79). Verifying against the new problem's own constraints caught all of them for about 0.015 ms. Feasibility checks still missed 25/91 suboptimal answers.
- **Decision:** resolved into a rule (reuse only behind the new problem's verifier) and a next item (TRANSFER-3c, a procedure library always behind the verifier).

## Cycle B: methodological level, BABEL-0 (an architectural gap)

- **Milestone:** PLAN-1 composed withheld requests perfectly (1.000) but handled unseen synonyms poorly (0.117). NEURO-1 added a sentence encoder.
- **Audit-first step:** reproduce PLAN-1 at its frozen commit before building anything (exact). This also exposed the PLAN-1 ablation drift at HEAD (0.464 → 0.263, commit ca72bdf).
- **Baselines on a 58-request development set** (implementer-written, so development evidence only): PLAN-1 and NEURO-1 each dropped unseen exclusion markers **6/6**. The operation was right but the exclusion was silently ignored.
- **Reassessment Q4 (implementation or architecture?):** architectural. MiniLM cosine rated "including" vs "excluding" at 0.983, and context-substitution scores sat at 0.8–0.99 for almost everything. A similarity threshold cannot verify polarity, whatever the tuning.
- **Gap-driven discovery:** searches conditioned on "negation/exclusion scope lost in semantic parsing" reach clinical NLP negation detection, polarity in sentiment analysis, and verification in program synthesis. Candidate: span/role tagger plus a verification head over the frozen encoder (BABEL-1).
- **Refinement (methodological):** move from "similarity grounds unknown words" to "a learned verifier checks the candidate meaning", evaluated on minimal pairs. Owner action recorded: an independent paraphrase set, without which no BABEL result is more than development evidence.

## Cycle C: strategic level, "smart or just a good agent?" (human gate)

- **Trigger:** the owner's question on 15 Dec 2026.
- **Reassessment Q5 (wrong mechanism?):** the honest answer was "mostly a good agent so far". The competence came from implementer-written lexicons, schemas and rules, and every evaluation was implementer-written.
- **Refinement (strategic, approved by the owner):** make GEN-1, a held-out novel-competence benchmark, the headline measure. A human custodian writes and holds ≥ 25 items per novelty class. The implementer builds only the runner and scorer and never sees items. Runs count only on a clean tagged commit. Results come with Wilson intervals, wrong answers beside correct ones, and safe fails separately.
- **Guard-rail in action:** the next technical item (CONCEPT-2) must develop on the world's own facts and must never look at GEN-1 items. In the registry, GEN-1 is a sealed set; tuning on it is flagged SEALED_TUNING.

## Cycle D: terminate and redirect, LIQUID CORTEX (Automata)

- **Preregistered** (2026-12-12): H0 (state is needed), H1 (liquid beats the best non-liquid), H2 (elapsed-time advantage), H3 (sparsity at equal parameters). Stream-level cluster bootstrap, 5 seeds, Holm.
- **Result:** H0 failed. Recurrent minus stateless on state-dependent events: −0.025 [−0.065, +0.014]. The best controller was a stateless MLP plus elapsed time. Resetting or shuffling state *improved* recurrent models by 3–9 points.
- **Diagnosis (Q2/Q4):** the cross-author collapse (about 0.95 same-author vs 0.42–0.50 independent author) came mostly from templated training data: 94 label sequences in 250 streams; the author recoverable from representations.
- **Decision:** the liquid-advantage line was **closed** ("don't reopen without a new idea"). The data gap was redirected to LIQUID-GEN, preregistered but not run, which needs streams from new authors. This is termination done right: a negative result, reported, with the reason and the condition for reopening.

## What the process review would have flagged

- Literature and evaluation came overwhelmingly from the implementer's own writing (Q6, collaboration bias). The fix was custodian-held and other-author data (GEN-1, machine-authored sets from ≥ 3 model families with per-family reporting).
- One reviewer (Astra) dominated external review. Blind first assessments and a second family would reduce anchoring.
