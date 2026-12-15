# Provenance of the methodology (Phase 1 recovery)

Recovered on 2026-12-15 by Claude, read-only, from the sources below. No raw transcripts were copied. Transcripts were scanned with a local keyword counter, and only counts were looked at (see "Transcript scan"). Personal contact details, credentials and unrelated projects are excluded.

**Legend:** H = historical practice, observed in the sources. P = new in PRISM, proposed and not yet practised. H→P = historical practice that PRISM formalises or mechanises.

## Sources

| Id | Source | Version |
|---|---|---|
| S1 | REI II `docs/rei-ii/SESSION-STATE.md` (worktree `D:\automata-rei2`, branch `claude/rei2-start`) | commit 2274142, 2026-12-15 |
| S2 | REI II `docs/rei-ii/MACHINE-EVAL-PROTOCOL.md` | 45af6c5, 2026-12-14 |
| S3 | REI II `docs/rei-ii/GEN-1.md` | 7359847, 2026-12-15 |
| S4 | REI II `docs/rei-ii/REVIEW-EXCHANGE.md` | d550076, 2026-12-13 |
| S5 | REI II `docs/rei-ii/ASTRA-QUESTIONS.md` | 0f51f38, 2026-12-14 |
| S6 | REI II `research/rei2/babel/README.md` (BABEL-0) | 22beab1, 2026-12-15 |
| S7 | REI II `research/rei2/transfer3/README.md` (TRANSFER-3, 3b) | f18dcf8, 2026-12-14 |
| S8 | REI II `research/rei2/compose/README.md` (PLAN-1) | f243576, 2026-12-14; drift commit ca72bdf |
| S9 | Automata `docs/research/HANDOFF.md` §0000, §1, §2, §8 (main checkout, read only) | 198eb53, 2026-12-12 |
| S10 | Automata `docs/research/AUTOMATA-RESEARCH-REPORT.md` §4.15, §4.17 (LIQUID CORTEX) | 198eb53 |
| S11 | Claude Code project memories across the three local account dirs (`~/.claude`, `~/.claude-abo`, `~/.claude-fiu`): files on preregistration before claims, results over speed, Astra messages as input not orders, blind expert labelling, smoke tests, Verda time-limit headroom, recovering lost context, citing sources, dataset authoring policy, compute routing | file dates 2026-11-07 … 2026-12-14 |

## Recovered protocols

| Protocol | Status | Source(s) | Where in PRISM |
|---|---|---|---|
| Freeze code, scorer and data, then run the reporting seed once | H→P | S1 rules, S7 ("Seed 1 used to fix the harness; seed 2 run once"), S8 (frozen e309495, fresh seeds 100–104) | `freeze`, `manifest-check` SEED_REUSE / RUN_BEFORE_FREEZE; prism-plan/preregistration.md |
| Implementer-written sets are development evidence only | H→P | S1, S6, S7 | Evidence levels; `ledger-check` OVERCLAIM_LEVEL |
| Custodian-held sealed benchmarks; implementer never sees items; retire once seen | H→P | S2, S3 | `sealed_paths` gate and hook; `gaps-check` SEALED_TUNING / SEALED_REUSE; data-collection.md |
| Machine-authored eval from ≥ 3 isolated model families, per-family reporting | H | S2 | experimental-design.md (author independence) |
| Wilson intervals; paired exact tests; cluster bootstrap with Holm (preregistered) | H | S3, S9 (p-values with discordant counts), S10 | statistical-analysis.md |
| Ablations, oracle/upper bounds, corrupted and reset/shuffle controls | H | S8 ablations, S1 (privileged copy-gold), S10 (reset/shuffle) | baseline-selection.md, adversarial-auditing.md |
| Report negative results; retract wrong claims explicitly | H | S9 §8 ("retract wrong claims explicitly"), S10 (H0 fails), S6 "Not shown" | prism-report; ledger `retracted` status |
| Reproduce before building; record drift, frozen results stand | H | S6 (PLAN-1 reproduced at e309495; ablation drift 0.464 → 0.263 via ca72bdf) | prism-reproduce; `numcheck` |
| Independent auditor of a different model family; hash-bound verdicts; disagree with evidence | H | S9 §1, S11 (Astra messages are input), S4 | multi-agent-collaboration.md |
| Compact review packets (one decision, one counterexample, discriminating test) | H→P | S4 | `assets/templates/audit-request.md` |
| Handoffs with RESUME HERE across context resets and accounts | H→P | S1, S9, S11 (recovering lost context) | `.prism/`, `resume`, `handoff`, SessionStart and PreCompact hooks |
| Paid compute only on approval; cap; ledger; reconcile; on-demand only | H→P | S9 §2, S11 (compute routing) | `cost-add`, GUARDIAN, `gate bash` |
| Instance-side shutdown timers; PC sleep defeated the watchdog | H→P | S9 §8 (CICADA, $9.48 vs $8 ceiling) | guardian.md; watchdog independence layers |
| Limits ≈ 2× honest estimate | H→P | S11 (Verda time-limit headroom) | `guardian-estimate` deadline factor |
| Smoke test before every long run; check a few minutes in | H→P | S11 (smoke tests), S9 §8 | GUARDIAN phases local-smoke / remote-smoke |
| Kill by exact PID; never pattern-kill | H | S9 §2, §8 | prism-guardian "Never" |
| Data from approved authors only; separate provenance for self vs frontier data | H | S9 §1, S11 (dataset authoring policy) | data-collection.md |
| Blind expert labels; no verify-after designs for ground truth | H | S11 (blind expert protocol) | `blind-*` commit-reveal (P mechanism for an H principle) |
| Pilots are hypotheses; confirm with fresh seeds or a sealed panel | H | S11 (preregister before claims) | preregistration.md |
| Closed lines listed with "don't reopen without a new idea" | H | S9 §0000 | recursive-research.md §6 |
| Avoid topics of failing eval items when authoring training data | H | S9 §2 | data-collection.md |
| Hash-bind semantic verdicts to outputs | H | S9 §2 | statistical-analysis.md |
| Tie each rule and figure to its source | H | S11 (cite sources) | ledger; this file |
| Gap registry with budgets, stall detection and process reviews | P | n/a (formalises the S1/S9 practice of prose queues and audit rounds) | `gaps.py`, recursive-research.md |
| Claim epistemic states (provenance, uncertainty, contradiction, independence of confirmation) | P | n/a | `ledger.py` |
| Citation support with quote-in-source check | P | n/a | `ledger.py` |
| Hash-chained journal | P | n/a | `journal.py` |
| Prompt-injection scanner | P | n/a | `inject_scan.py` |
| MENTOR concept record | P | n/a (educational goal stated by the owner) | `mentor.py` |
| Mock-backed watchdog with verified cleanup | P | n/a (formalises S9 incidents) | `guardian.py` |

## Transcript scan

A Python script counted lines containing methodology keywords across every `*.jsonl` transcript in the three account dirs. It printed only totals (for example "audit" 8,855 lines, "sealed" 2,604, "preregist" 1,479, "custodian" 222, "Wilson" 107) and per-project line counts. No transcript content was read or copied. The counts confirm that these practices recur across projects. They are not evidence of how well the practices were followed.

## Exclusions

Credentials and key paths beyond their existence; the owner's email and phone; unrelated projects (clothing shop, hackathons, design work); the content of private evaluation data.
