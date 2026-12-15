<div align="center">

<img src="assets/banner.svg" alt="PRISM: Protocol for Rigorous Investigation and Scientific Methodology. Human-directed. AI-accelerated. Evidence-governed." width="100%">

# PRISM v0.1

**Protocol for Rigorous Investigation and Scientific Methodology**<br>
*Human-directed. AI-accelerated. Evidence-governed.*

[![skills.sh](https://skills.sh/b/FrankPonce/prism)](https://skills.sh/frankponce/prism)
![Status](https://img.shields.io/badge/status-v0.1%20·%20untested%20on%20outcomes-a5b4fc?style=for-the-badge&labelColor=0d1117)
![Evidence](https://img.shields.io/badge/every%20claim-evidence--labelled-5fd4a8?style=for-the-badge&labelColor=0d1117)
![Skills](https://img.shields.io/badge/Agent%20Skills-10%20skills-e6edf3?style=for-the-badge&labelColor=0d1117)
![Python](https://img.shields.io/badge/tools-Python%20stdlib%20·%20140%20tests-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=0d1117)
![License](https://img.shields.io/badge/license-Apache--2.0-9da7b3?style=for-the-badge&labelColor=0d1117)

[**🧩 What is in it**](#what-is-in-it) · [**🔁 How it works**](#how-it-works) · [**📦 Install**](#install) · [**🚀 Use**](#use) · [**🧪 Tests**](#tests) · [**⚠️ Limits**](#limits-stated-plainly) · [**🎓 Tutorials**](tutorials/)

</div>

---

PRISM is a portable [Agent Skills](https://agentskills.io/specification) suite for doing research with AI agents without fooling yourself. It works across disciplines, including qualitative, historical and field research, not only machine learning. The human research director decides the question, scope, spending and publication. Agents plan, build, run and check. Every claim is traced to its evidence, and evidence outranks agent consensus.

> **Status:** v0.1, development evidence only. The deterministic tooling is tested (140 tests, which corrupt artifacts on purpose, plus licensing checks). **Whether PRISM improves research outcomes is untested.** A preregistered comparison against no skill, against unstructured multi-agent work and against ARIS is in [evaluation/PREREGISTRATION.md](evaluation/PREREGISTRATION.md). It has not been run. PRISM is not novel in having multi-agent review, recursive loops, literature review or auditing; see [COMPETITIVE-ANALYSIS.md](COMPETITIVE-ANALYSIS.md).

## What is in it

| Part | Where |
|---|---|
| Core orchestrator skill: routing, modes, invariants, project state | [skills/prism/SKILL.md](skills/prism/SKILL.md) |
| Specialist skills: plan, literature, analysis, audit, reproduce, recursive, mentor, guardian, report | `skills/prism-*/` |
| Recursive, gap-driven research protocol and a historical worked example | [skills/prism/references/recursive-research.md](skills/prism/references/recursive-research.md) |
| Roles: director, strategist, engineer, auditor, evaluator; evidence exchange and escalation | [skills/prism-audit/references/multi-agent-collaboration.md](skills/prism-audit/references/multi-agent-collaboration.md) |
| Standard-library Python utilities (manifest, hashing, freeze, duplicates, claim ledger, numeric checks, cost, gaps, journal, blind assessments, injection scan, MENTOR, GUARDIAN, project gates) | [skills/prism/scripts/](skills/prism/scripts/), reference: [utilities.md](skills/prism/references/utilities.md) |
| Templates | [skills/prism/assets/templates/](skills/prism/assets/templates/) |
| Claude Code hooks (optional, platform-specific) | [platforms/claude-code/](platforms/claude-code/) |
| Tutorials (6) | [tutorials/](tutorials/) |
| Example workflows and a historical gap registry | [examples/](examples/) |
| Where each practice came from (historical vs new) | [PROVENANCE.md](PROVENANCE.md) |
| Evaluation protocol (not run) and activation queries | [evaluation/](evaluation/) |
| Longer-term research proposals | [ROADMAP.md](ROADMAP.md) |
| README media, generated from code | [assets/make_media.py](assets/make_media.py) |

## How it works

<img src="assets/research-cycle.svg" alt="The PRISM research cycle: plan, run, analyse, audit, reassess and decide, around a human research director." width="100%">

Each milestone goes through an independent audit, a reassessment and an update of the gap registry, then ends in a decision to continue, redirect, terminate or escalate. Iteration and cost budgets, stall and duplicate detection, the ban on tuning against sealed sets, and human approval for strategic changes are enforced by `gaps-check` and `gaps-next`, not left to good intentions. Protocol: [recursive-research.md](skills/prism/references/recursive-research.md).

<img src="assets/evidence-levels.svg" alt="Evidence levels from anecdotal to independent replication." width="100%">

## Install

PRISM is ten skill folders. Install them **side by side**, because the specialists call the core skill's scripts at `../prism/scripts/prism.py`. Build the ZIP with `python tools/build_zip.py` (output in `dist/`), or copy `skills/*` directly.

**Claude Code** ([skills docs](https://code.claude.com/docs/en/skills)): personal skills live in `~/.claude/skills/<name>/SKILL.md`, project skills in `.claude/skills/<name>/SKILL.md`.
```powershell
Expand-Archive dist\prism-skills-v0.1.0.zip -DestinationPath $HOME\.claude\skills
```
Optional mechanical enforcement: copy `platforms/claude-code/hooks/prism_hook.py` to `<project>/.claude/hooks/` and merge `platforms/claude-code/settings.example.json` into `<project>/.claude/settings.json`. On Windows, if `python` is not on PATH, put the full interpreter path in the hook commands.

**Codex** ([skills docs](https://learn.chatgpt.com/docs/build-skills)): Codex reads `$HOME/.agents/skills` (user) and `.agents/skills` from the working directory up to the repository root (project).
```powershell
Expand-Archive dist\prism-skills-v0.1.0.zip -DestinationPath $HOME\.agents\skills
```
Codex has no PRISM hooks. Use `prism.py gate` in wrappers or scripts, and see [platforms/codex/AGENTS.md](platforms/codex/AGENTS.md).

**Other Agent Skills hosts:** copy the ten folders into the host's skills directory. The format follows the open specification (name, description, optional license/compatibility/metadata; references one level deep). Hosts without skill support can read `skills/prism/SKILL.md` as instructions.

## Use

```powershell
python $HOME\.claude\skills\prism\scripts\prism.py init --root . --project "My study" --mode rigorous --discipline qualitative --director "Your name"
```
```powershell
python $HOME\.claude\skills\prism\scripts\prism.py status --root .
```
Then work normally: describe the research in plain language. The core skill reads `.prism/`, routes to the relevant specialist protocols, and on Claude Code the hooks block sealed-data reads and unapproved paid provisioning, and restore context after compaction. Invoke a specialist directly (`/prism-audit`, `/prism-guardian`, …) whenever you want.

## Tests

```powershell
cd tests; python -m unittest
```
Requires Python 3.9+ (standard library only). The suite also passes on 3.7.9 and 3.12. <!-- prism:ignore (version numbers) --> It covers: tampered, added and missing frozen files; an edited lock; seed reuse; preregistration after the run; drifted and misrounded numbers; fabricated and non-supporting citations; quotes absent from sources; contradictions; weak "independent" confirmations; train/test leaks (and the paraphrase blind spot); unapproved, self-approved and over-cap spend; sealed-set tuning and reuse; unapproved strategic changes; stalled and duplicate investigations; an edited, truncated or reordered journal; late or edited blind assessments; hidden Unicode and injected instructions; GUARDIAN failure scenarios on a mock provider (interrupted session, failed cleanup, expired credentials, orphaned volume, stopped-but-billing instance, duplicate execution, silent watchdog); routing and chaining; gates; compaction and cross-session resume; the Claude Code hook (including fail-closed); and skill spec conformance.

## Limits, stated plainly

- Hashing and freeze locks detect change. They do not stop an agent reading sealed data; only custody does.
- No exact duplicates does not mean no contamination.
- Structural citation checks are not factual verification. The support judgement is a person's or a model's judgement.
- Gates only work when called. The Claude Code hooks call them automatically; elsewhere, wrappers must.
- GUARDIAN ships with a mock provider only. Real provider adapters must be written against official documentation and approved before use.
- The same model in an isolated context is not independent verification.

## Licence and citation

Licensed under the [Apache License 2.0](LICENSE) (SPDX: `Apache-2.0`). Attribution notices: [NOTICE](NOTICE). Every skill folder in the distributable ZIP carries its own copy of `LICENSE` and `NOTICE`, so a single installed skill still satisfies the licence's redistribution terms. Decision record and dependency check: [LICENSE-DECISION.md](LICENSE-DECISION.md). Citation metadata: [CITATION.cff](CITATION.cff).
