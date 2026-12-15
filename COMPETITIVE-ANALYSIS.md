# Competitive and methodological audit of existing research-agent skills

Date of inspection: 2026-12-15. Inspector: Claude (the PRISM implementer), so this is **not an independent review**. Astra or another auditor should recheck the claims below before anyone quotes them.

## Method and its limits

- **Repositories:** I read the GitHub API metadata (licence, default branch, HEAD commit) and the README at that HEAD. For ARIS I downloaded the full README (243,538 bytes) to a scratch folder and searched it locally. For the other four I used a summarising fetch of the repository page, so details beyond the first ~100k characters of those pages were not read.
- **What I did not do:** I did not install or run any of these skills, open their individual SKILL.md files (except as quoted in READMEs), or read the full text of the papers. Abstracts only.
- **No third-party text, code or templates are copied into PRISM.** Ideas that overlap are listed here with attribution. Licences are recorded below in case Frank wants to reuse anything later.
- "Not visible" means I did not find it in what I read. It does not mean the project lacks it.

## Sources and inspected versions

| Project | Link | HEAD inspected | Licence (GitHub API / README) | Scale (self-reported) |
|---|---|---|---|---|
| ARIS (Auto-Research-In-Sleep) | https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep | `676f77f0b4bb` (2026-12-14) | MIT / MIT | 65+ skills (tech report), 79 bundled (README v0.4.22) |
| Scientific Agent Skills (K-Dense) | https://github.com/K-Dense-AI/scientific-agent-skills | `157fc7be3a4b` (2026-12-14) | MIT; per-skill licences in SKILL.md metadata | 177 skills, 100+ databases |
| Research Agent Skills (Kalaris Labs) | https://github.com/KalarisLabs/research-agent-skills | `b91814608970` (2026-12-09) | API: NOASSERTION; README badge: MIT. **Check the LICENSE file before any reuse** | 283 skills, 13 categories |
| AI-Research-SKILLs (Orchestra) | https://github.com/Orchestra-Research/AI-Research-SKILLs | `773a52944ba4` (2026-06-16) | MIT | 98 skills, 23 categories (README counts disagree: 87 vs 98) |
| auto-empirical-research-skills (CoPaper.AI / Stanford REAP) | https://github.com/niaodian/auto-empirical-research-skills | `684b91846b57` (2026-09-21) | API: NOASSERTION; README badge: CC BY-SA 4.0 (ShareAlike); upstream licences differ | "23,000+" (English) vs "1,096" (Chinese README) |

Papers (abstracts read on arXiv, 2026-12-15):

| Paper | What it actually shows |
|---|---|
| Kassis et al., *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*, arXiv:2609.00065 (v2, 2 Sep 2026) | Context-budget measurements only: 163 skill descriptions use 7.1 % of a 200k window; 29 of 46 workflows would overflow if every reference loaded. The authors state that they report **no task-level evaluation** and no selection rate. |
| Pasha et al., *What Makes an Agent Skill Effective?*, arXiv:2612.12725 (v1, 8 Dec 2026) | On 12 SWE-bench Lite issues a skill raised resolve rate 30.6 % → 88.9 % (Haiku 4.5) and 80.6 % → 100 % (Sonnet 5); on 12 purpose-built tasks, no measurable effect. Leave-one-out over procedure / examples / validation / recovery: each section ≤ 6.9 points (too small to resolve at n = 12); removing the procedure delays the first correct edit most (p < 0.001). 24 tasks, 2 models, one harness. |
| Beel, Kan, Baumgart, *Evaluating Sakana's AI Scientist: Bold Claims, Mixed Results, and a Promising Future?*, arXiv:2502.14297 (v3, Oct 2025) | Independent evaluation: poor novelty assessment (established ideas labelled novel), 42 % of experiments failed on coding errors, hallucinated numerical results in some papers, median five citations, USD 6–15 and ~3.5 h of human involvement per paper. |
| Yang, Li, Li, *ARIS: Autonomous Research via Adversarial Multi-Agent Collaboration*, arXiv:2605.03042 (May 2026) | Architecture report. The abstract names "a plausible unsupported success" as the main failure mode and describes a three-stage evidence check (integrity verification, result-to-claim mapping, claim auditing). **No quantitative results or controlled comparison in the abstract.** |

Note: the ARIS README also links arXiv:2603.28052, which is *Meta-Harness* (Lee et al.), the work ARIS's `/meta-optimize` cites. It is not the ARIS report.

## Feature overlap

✔ = described in what I read; ~ = partial or described differently; · = not visible.

| Capability | ARIS | K-Dense | Kalaris | Orchestra | CoPaper | PRISM v0.1 |
|---|---|---|---|---|---|---|
| Cross-model / multi-agent review | ✔ executor + reviewer from another family; says same-family review "remains provisional" | · | ~ peer-review skill | ~ ARA rigor reviewer | · | ✔ roles + evidence exchange (`references/multi-agent-collaboration.md`) |
| Recursive / looped research | ✔ review loop, `MAX_ROUNDS` = 4 | · | · | ✔ two-loop autoresearch, no stated stop rule | · | ✔ gap registry + budgets (`gaps.py`) |
| Gap tracking | ~ `GAP_REPORT.md`, `DATA_NEEDED` markers | · | · | · | · | ✔ structured gap registry with validation |
| Literature discovery | ✔ arXiv, Semantic Scholar, OpenAlex, Exa, Gemini search | ✔ 100+ database skills | ✔ literature-review, PRISMA systematic review | ~ | ~ | ~ procedure + gap-conditioned queries; **no search integration** |
| Citation existence checks | ✔ `verify_papers.py` (arXiv, CrossRef, S2), `[UNVERIFIED]` tags, cross-check of .bib | · | ✔ Crossref/OpenAlex/arXiv; pilot 10/10 real, 8/8 corrupted | ✔ "never hallucinate references" | · | ~ structural only, offline |
| Claim-level support (entailment) | ✔ result-to-claim, `/paper-claim-audit`, claim nodes | · | ✔ `KEY_CLAIMS.json` in a case study | · | · | ✔ quote-in-source check + recorded support judgement (`ledger.py`) |
| Numeric claim vs result check | ~ "integrity verification" (implementation not inspected) | · | · | · | ✔ 19 numeric gold tasks recomputed | ✔ `numcheck.py`, report scan |
| Preregistration / freezing | · | · | ✔ preregistered case study | · | ~ "confirmatory test" skill | ✔ manifest timing checks, freeze lock |
| Sealed / custodian-held evaluation | · | · | · | · | · | ✔ custody protocol, sealed-set reuse check |
| Append-only experiment records | ~ traces under `.aris/traces` | · | · | ~ provenance tags | · | ✔ hash-chained journal (`journal.py`) |
| Prompt-injection safeguards | ✔ `injection-hygiene` doc, wiki scan | ✔ weekly Cisco AI Defense skill scan | ✔ scans each skill | · | ✔ security audit, OpenSSF | ✔ procedure + lexical scanner (`inject_scan.py`) |
| Cost / compute limits | ~ skips >4 GPU-hour jobs; cost view in ARIS-Code | · | · | · | · | ✔ cost ledger, human approver, cap |
| Human approval gates | ✔ for rebuttal promises, idea discovery receipts | · | · | · | ✔ intervention points | ✔ strategic changes, spend, publication |
| Discipline breadth | ML | life sciences, chemistry, medicine, physics… | broad | ML engineering | social sciences | method-level, includes qualitative/humanities; **no domain tooling** |
| Effectiveness evaluation | Reviewer score 5.0 → 7.5 on one run (README) | vendor blog: pyOpenMS 100 % vs 96 % (250 runs) | pilots: 21/23 vs blind LLM judge; routing hit@3 0.96 | none | rubric scenarios | **none yet**; preregistered protocol only |

## Demonstrated limitations (from the projects' own material)

1. **Reviewer score as the stopping signal.** ARIS's auto-review loop repeats "until score ≥ `POSITIVE_THRESHOLD` (default 6/10) or `MAX_ROUNDS` (default 4)". Its showcase reports the score rising from 5.0 to 7.5 over a night of 20+ experiments and reframing. ARIS adds a rule against hiding weaknesses "to game a positive score", but the loop's success condition is still an AI reviewer's opinion. That is Goodhart-prone: reframing and claim-killing can raise the score without the underlying evidence getting stronger. PRISM treats reviewer approval as diagnostic and terminates on evidence, budget and diminishing returns (see `references/recursive-research.md`).
2. **No task-level evidence for the largest library.** The Scientific Agent Skills paper measures context footprint only and says so.
3. **Skill effects are task-dependent.** Pasha et al. found a large effect where the agent had to locate the defect and none where the issue already named it. Any PRISM effect is likely to be similarly conditional, so the evaluation (`evaluation/PREREGISTRATION.md`) stratifies by task type.
4. **Self-reported pilots with small n.** Kalaris's figures (21/23, 10/10, 8/8) come from one small answering and judging model; the README says so. CoPaper's reported counts disagree between pages (19 vs 17 numeric tasks; 42 vs 37 behavioural).
5. **Integrity concern.** Some skills listed in the CoPaper collection are marketed as reducing AI-writing signatures and passing detectors such as Turnitin. That conflicts with disclosure norms. PRISM requires disclosure of AI assistance (`references/reporting.md`).
6. **The base-rate problem of autonomous research.** The independent AI Scientist evaluation (42 % experiment failures, hallucinated numbers, novelty misjudged) is the failure profile every system here, PRISM included, has to guard against.

## Unverified assumptions (about them and about PRISM)

- I assume the README descriptions match the code. I did not run any of the projects.
- ARIS's "integrity verification" and "result-to-claim" may already do deterministic numeric checks similar to `numcheck.py`. If so, that part of PRISM is not differentiated.
- Kalaris may have sealed-data or custody guidance in files I did not read.
- **PRISM's own effectiveness is entirely unmeasured.** Nothing here shows that PRISM improves research outcomes. Its checks catch the corrupted artifacts in its own test suite (written by the same implementer), which is development evidence only.

## Where PRISM could be genuinely different (hypotheses to test, not claims)

Novelty is **not** claimed for multi-agent review, recursive loops, literature review, citation checking or adversarial auditing. ARIS and Kalaris already do these. The candidates below are what remains after the comparison. Each needs the evaluation in `evaluation/PREREGISTRATION.md`, run against ARIS with matched budgets, before anyone calls it an advantage.

1. **Custody-based evaluation hygiene.** Sealed sets held by a human custodian, versioned confirmation sets that retire once seen, development-versus-confirmatory evidence levels enforced on every claim. None of this was visible in the five projects.
2. **Evidence-governed termination.** Stop, redirect or escalate based on budgets, stalled severity, duplicate investigations and human gates, never on a reviewer score.
3. **Deterministic, offline integrity checks with adversarial tests.** Timing checks (preregistration before run, run after freeze), seed reuse, lock tampering, sealed-set tuning, numeric drift: each comes with a test built on a deliberately corrupted artifact. No network or model call is needed.
4. **Method-level discipline coverage.** Qualitative, humanities and field-science procedures are first-class (`references/discipline-selection.md`) rather than every question being forced into a benchmark.
5. **Commit-reveal blind assessment.** Each assessor hashes their independent judgement before seeing anyone else's, so anchoring is detectable after the fact (`blind.py`).

## Implications for PRISM v0.1 (actions taken)

- Added: claim epistemic states (provenance, uncertainty, contradictions, independent confirmation), citation entailment fields with a quote-in-source check, commit-reveal blind assessments, a hash-chained experiment journal, a prompt-injection scanner and procedure, discipline-aware method selection, and skill activation and instruction-following test cases.
- The evaluation protocol now includes ARIS as an arm, with matched model, tools, wall-clock and token budgets.
- Licence and attribution: nothing copied. If text from ARIS (MIT) or K-Dense (MIT) is ever reused, keep their copyright notice. Kalaris and CoPaper licences need checking first; CC BY-SA would impose ShareAlike on derived text.
