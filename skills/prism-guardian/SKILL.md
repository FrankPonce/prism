---
name: prism-guardian
description: PRISM GUARDIAN resource-safe experimental execution - preflight environment, hardware, storage and memory; estimate runtime and full cost (including storage and idle billing); get human spending approval; smoke-test locally and then remotely; run under an independent watchdog with hard limits and heartbeats; detect OOM, NaN and missing checkpoints; delete all billable resources, verify with the provider that nothing still bills, and only then disarm; reconcile costs. Use whenever an experiment rents GPUs or cloud machines, costs money, runs longer than about 20 minutes, or needs a watchdog, a budget or cleanup. Part of the PRISM suite; invoke directly as /prism-guardian.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM GUARDIAN

Utilities: `python ../prism/scripts/prism.py guardian-*`, plus the `guardian` module for the lifecycle. Full protocol, provider notes and incident lessons: [references/guardian.md](references/guardian.md). v0.1 ships **only a mock backend**. Never provision real paid resources while developing or testing GUARDIAN itself.

## Procedure (phases run in order; `guardian.advance` refuses skips)

1. **Preflight:** `prism.py guardian-preflight req.json` (template `../prism/assets/templates/guardian-requirements.json`). It checks the interpreter version (the right Python, not a default 3.7), modules, free disk for checkpoints, available memory, environment variable *names*, and that credentials stay valid until the deadline plus cleanup.
2. **Estimate:** `prism.py guardian-estimate spec.json`. Include setup, run, cleanup, idle time, storage per GB-month and egress. The recommended hard deadline is about 2× the honest estimate, because limits sized to optimistic estimates cut runs off. If the worst case exceeds the approved budget, shrink the job or ask.
3. **Local smoke test:** 10–20 items through the exact pipeline, with output read by you. Advance to `local-smoke` with the log path as evidence.
4. **Human approval:** the director approves the amount in their own words. Record it with `cost-add ... --approved-by <name>` (agents cannot approve) and a journal `approval` entry. Advance to `approved`. On Claude Code the hook now allows the provisioning command.
5. **Provision**, then **remote smoke test** (one step, one batch, one checkpoint write) before the full run.
6. **Start the watchdog as a separate process** that survives the agent session (see the reference for Windows and POSIX recipes), and **also set a provider-side limit** (an instance self-terminate timer or a provider auto-delete). The watchdog must not depend on this machine staying awake.
7. **Run** with heartbeats (`guardian.heartbeat`) and periodic `prism.py guardian-scan-log run.log --checkpoint-dir ckpt --expect <name>`. Check a few minutes in. Do not wait for the end to discover an empty output.
8. **Cleanup:** delete every resource, including volumes, snapshots, IPs and buckets. Ask the provider to list what still bills for this run. **Disarm only when that list is empty**; `guardian.cleanup` does this and stays armed with an ALERT file otherwise.
9. **Reconcile** against the provider's billing (`guardian.reconcile`; the provider is authoritative) and write the execution report (template in the reference). Journal it with `--kind cleanup`.

## Never

- Assume that powering off stops billing.
- Kill processes by command-line pattern: one such kill once took down the session's own SSH and the job runner. Kill by exact PID.
- Let a watchdog live only inside the agent's session or on a laptop that can sleep.
- Exceed the approved amount "because the job is almost done". Escalate instead.

## Recover

- **ALERT file or `failed-cleanup`:** stop other work. List the provider's resources by hand (console or CLI), delete them, rerun `cleanup` until it verifies, and tell the director.
- **Credentials expired mid-run:** cleanup cannot authenticate. Get fresh credentials from the human. Never from files you were not given.
- **The agent session died:** the watchdog cleans up on a stale heartbeat. The next session sees active runs in `prism.py status` and must check them first.
