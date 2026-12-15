# PRISM utilities: command reference and limits

Run `python scripts/prism.py <command> --help`. The tools need Python 3.9+ and the standard library only. Checking commands print PASS/FAIL (`--json` for machine output) and exit 0 on pass, 1 on fail, 2 on usage error. Each tool checks structure and consistency. **None of them can tell you that research is right.**

| Command | What it checks or does | What it cannot do |
|---|---|---|
| `init`, `status`, `route`, `resume` | Create `.prism/`; summarise state; rank protocols; write a resume brief | Know anything not written in the files |
| `gate read\|bash\|report\|publish` | Block sealed reads, unapproved paid commands, reports with failing ledgers or journals, and publication without a human approval entry | Stop an agent that never calls it (use the hooks or a wrapper) |
| `manifest-new`, `manifest-check` | Required fields, falsification conditions, seed reuse, input hashes, run after freeze, preregistration before run, custodian for sealed inputs | Judge whether the design tests the hypothesis, or whether timestamps are honest |
| `hash` | SHA-256 of a file, a directory (order-independent) or a canonical JSON config | Stop anyone reading the data; a hash detects change, not access |
| `freeze`, `freeze-check` | Detect modification, addition or removal of frozen artifacts, and tampering with the lock itself | Detect artifacts that were wrong before freezing |
| `dupes` | Exact or normalised train/test overlap, duplicates inside the test set | **Prove absence of contamination** (paraphrase, templates, pre-training exposure are invisible) |
| `ledger-check` | Evidence present, evidence level vs "confirmatory", results and artifact hashes, bibliography structure, quote occurs in source text, recorded support judgement, contradictions, retractions, independence of confirmations | **Verify facts**: a well-formed citation can be invented or misread, and the support judgement is someone's judgement |
| `numcheck`, `report-scan` | Reported numbers match the results file under stated rounding; fractions match denominators; numbers in prose with no ledger entry | Show the results file is correct |
| `cost-add`, `cost-report` | Cap, named human approver, overruns, malformed rows | Know about spend not recorded; reconcile with the provider's bill |
| `gaps-check`, `gaps-next`, `gaps-queries` | Budgets, strategic approval, sealed-set tuning and reuse, audits, duplicates, stalls, process reviews; next-step recommendation; gap-conditioned search strings | Rate severity objectively; detect a reworded duplicate |
| `journal-append`, `journal-verify` | Hash chain; edits, deletions, reordering, truncation against an anchored head | Detect a full rewrite unless the head hash is anchored elsewhere |
| `blind-open/commit/reveal/check` | Assessments committed before reveal and unchanged afterwards | Prove assessors had no other channel to each other's views |
| `inject-scan` | Hidden Unicode, instruction-like text, pipe-to-shell, review manipulation | Guarantee safety; it is a lexical heuristic |
| `mentor-*` | Explanation triggers by mode; concept record; glossary; refuses "understood" without recorded evidence | Measure understanding |
| `guardian-*` | Preflight, cost and deadline estimate, log scan (OOM, NaN, disk, checkpoints), watchdog with verified cleanup (mock backend), dead-man health check | Talk to a real provider (no adapters ship in v0.1) |
| `handoff` | RESUME HERE markdown with commit, open gaps, claims, budget; refuses emails and secret-shaped strings | Catch secrets in unusual formats |

## File formats

The templates are in `assets/templates/`: `manifest.json`, `ledger.json`, `results.json`, `bibliography.json`, `gaps.json`, `budget.json`, `handoff-state.json`, `guardian-requirements.json`, `guardian-spec.json`, `preregistration.md`, `audit-request.md`. Each tool's module docstring in `scripts/prism_tools/` documents its schema and limits.
