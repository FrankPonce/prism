# Project state (`.prism/`) and continuity

Created by `prism.py init`. Everything an agent needs to resume lives here and in the project's own files, not in any assistant's memory. That matters when the researcher switches accounts or platforms, because memories do not move with them.

| File | Purpose | Written by |
|---|---|---|
| `config.json` | Mode, discipline, mentor mode, roles, custodian, `sealed_paths`, `sealed_sets`, `paid_command_patterns`, enforcement switches, `disabled_protocols` | The human director (agents propose changes) |
| `state.json` | `phase` (framing → planning → frozen → running → analysing → auditing → reporting → done), `question`, `milestones` (`{name, date, reassessed}`), `experiments` (manifest paths), `literature_reviewed`, `pending_explanations`, `last_audit` | Agents, at each transition |
| `journal.jsonl` | Hash-chained log: decisions, freezes, runs, results, deviations, retractions, audits, approvals, cleanups | Agents and humans, append only |
| `ledger.json` | Claims and their evidence | Analysis and reporting |
| `gaps.json` | Research gap registry and cycles | `prism-recursive` |
| `mentor.json` | Concepts explained and evidence of understanding | `prism-mentor` |
| `budget.json`, `cost.csv` | Cap, approval threshold, spend rows | `prism-guardian`, `cost-add` |
| `runs/*.guardian.json` | Guarded execution state; `*.ALERT.txt` on failed cleanup | GUARDIAN |
| `RESUME.md` | Last resume brief (written before compaction by the Claude Code hook) | Hook or `resume` |

## Session protocol

1. **Start:** `prism.py status --root .` (automatic on Claude Code). Deal first with any active or failed GUARDIAN run it lists.
2. **During:** update `state.json` at phase changes and milestones. Journal every decision a later reader would ask "why?" about.
3. **Before stopping, or when context is low:** journal what is in flight. If the work spans days, write a handoff (`prism.py handoff state.json --out HANDOFF.md`) that names the exact commit and lists in order what the next session must do first.
4. **Anchor:** put the journal head hash (`journal-verify` prints it) in a commit message or the auditor's notes, so a rewrite becomes detectable.

## Historical note

This design comes from the REI II and Automata projects. There a `SESSION-STATE.md` with a "RESUME HERE" section and a `HANDOFF.md` carried work across context resets and across three Claude accounts whose memory folders are separate. One recorded lesson: a claim made from memory ("the wake lock is fixed") was wrong because the command that would have fixed it never ran. So verify state from files, not from recollection.
