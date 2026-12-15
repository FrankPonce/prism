# Example workflows

Labels: **[H]** historical and sanitised, **[S]** synthetic, **[I]** illustrative.

## W1. Lightweight: a master's student checks an AI-written background section [S]
1. "Check the background section of my thesis, my AI wrote it." → `prism` routes to `prism-literature`.
2. No `.prism/` exists, so the agent works inline: pair claims with citations, check existence, then support (tutorial 1).
3. Output: a table of citations with exists / accurate / support, and rewritten sentences. MENTOR (student mode) explains "related-only vs entails" once.

## W2. Rigorous: a computational experiment with a sealed benchmark [H]
1. `prism.py init --mode rigorous --discipline computational`. In `config.json`, set `sealed_paths` to the custodian's folder and `custodian` to the owner.
2. `prism-plan`: question split ("smart or good agent?"), GEN-1 design, manifest, preregistration journalled.
3. Engineer builds on development data. The hook blocks a stray read of the sealed folder.
4. Freeze (`freeze`), tag the commit; the custodian runs the frozen candidate and returns aggregates and opaque failure IDs.
5. `prism-analysis`: Wilson intervals per novelty class into `results.json`, claims into the ledger; `numcheck` passes.
6. `prism-audit`: a different model family commits a blind assessment, then audits. Verdicts go into the ledger.
7. Milestone → `prism-recursive`: reassessment, gap registry, next cycle on *new* development data and a versioned GEN-1@v2.
8. `prism-report`: the report gate passes, the director approves publication in the journal, and the publish gate passes.

## W3. Paid training run [H lessons, S run]
1. `prism-guardian`: preflight (interpreter, disk, memory, credentials until the deadline), estimate (storage and idle included; deadline = 2× estimate).
2. Local smoke on 20 items, then human approval of the amount (cost-add with the approver's name), then provision, then remote smoke.
3. Detached watchdog plus an instance-side shutdown timer plus a dead-man health check.
4. Run with heartbeats and log scans; delete everything; the provider's list is empty; disarm; reconcile; execution report.

## W4. Qualitative study [I]
1. Discipline `qualitative`. `prism-plan` with discipline selection: interviews, purposive sampling, saturation argument, reflexive memo, negative cases, ethics.
2. Codebook frozen before the confirmatory half. Two coders commit blind first codings (`blind-*`), then reconcile.
3. Ledger claims point to coded excerpts (hashed artifacts). Evidence levels: exploratory → development → (independent site) replication.

## W5. Recursive cycle with escalation [H]
See `skills/prism/references/recursive-worked-example.md` and `examples/rei-ii-gap-registry.json`:
```
python skills/prism/scripts/prism.py gaps-check examples/rei-ii-gap-registry.json
python skills/prism/scripts/prism.py gaps-next examples/rei-ii-gap-registry.json
python skills/prism/scripts/prism.py gaps-queries examples/rei-ii-gap-registry.json --gap G-EXCLUSION --adjacent "clinical NLP"
```
