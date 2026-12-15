# GUARDIAN: protocol, independence of the watchdog, provider notes, incident lessons

## Lifecycle

`preflight → local-smoke → approved → provisioned → remote-smoke → full-run → cleanup → (verified) → disarmed`

State lives in `.prism/runs/<run>.guardian.json` with an idempotency key. A second run with the same key is refused while the first is active (duplicate-execution protection). `disarmed` can only be set by a verified cleanup.

## Watchdog independence (fail safe when the agent crashes, loses connectivity or runs out of context)

Use three layers. Any one of them should be enough to stop the spend.

1. **Provider-side limit** (strongest): an instance-side `shutdown -h +N` *plus* a provider-side delete or auto-terminate where the provider offers one. Shutdown alone may leave storage billing; check the provider's documentation.
2. **Local detached watchdog:** `python scripts/prism.py guardian-watchdog <state> --mock-backend <file> --interval 30` started outside the agent session:
   - Windows: Task Scheduler task running `pythonw` at a fixed time, or `start "" /b pythonw ...`. Keep the PC awake: an overnight sleep defeated exactly this layer once.
   - POSIX: `nohup ... &`, `systemd-run --user --on-active=...`, or cron.
   In v0.1 the watchdog CLI only drives the mock backend. A real adapter must implement `guardian.Backend` (`provision`, `delete`, `list_billable`, `billed_total`) from the provider's official API documentation, and be tested against the mock's failure scenarios first.
3. **Dead-man check on the watchdog:** a second scheduler runs `prism.py guardian-health <state> --max-silence 300` and alerts if an armed watchdog has stopped ticking.

## Execution report (write after every paid run)

```
Run id / idempotency key / commit / manifest:
Approved by, amount, date:
Estimate (expected / worst case / deadline) vs actual (minutes, cost):
Phases with timestamps and evidence:
Signals seen (OOM, NaN, stalls, missing checkpoints):
Cleanup: resources deleted, provider verification output, disarm time:
Reconciliation: ledger vs provider bill; difference explained:
Lessons:
```

## Incident lessons from the Automata project (historical; Verda GPU cloud, 2026-12)

- **PC sleep defeated the watchdog** (CICADA, 2026-12-12): the work fitted in about 45 min, but the PC slept, so the local watchdog and scheduled task never deleted the instance at its 90-min deadline. 327 min were billed, and the run cost $9.48 against an $8 ceiling. Lesson: provider- or instance-side timers, and keep the PC awake.
- **Orphaned volumes:** deleting instances left OS volumes attached and billing. The runner was changed to delete them. Lesson: verify with the provider's resource list, not with "delete returned OK". The mock backend's `orphan_volume` fault reproduces this.
- **Limit too tight** (NeuroLab II): a run hit its 100-minute limit with 1 of 16 sets verified, because the estimate was optimistic. Lesson: a deadline of about 2× the honest estimate costs nothing if the job ends itself.
- **Wrong interpreter:** the default `python` (3.7) deployed an instance and then crashed. Lesson: preflight the interpreter before provisioning.
- **Broad kill:** `pkill -f` on a pattern killed the job runner itself (its arguments matched). Lesson: exact PIDs only.
- **Manifest overwrite on a case-insensitive disk:** `MANIFEST.json` overwrote `manifest.json`. Lesson: distinct names; preflight the target filesystem.
- **Missing upload:** a forgotten input file silently produced no output. Lesson: remote smoke test plus checking logs as soon as each artefact arrives.
- **Local runs over about 20 minutes** were moved to rented GPUs on the owner's instruction, on-demand only (never interruptible spot), within an explicit cumulative cap. Every spend was logged and reconciled against the balance after each run.
- **Smoke first:** a 10–20 item smoke test before every long run, and a check 3–5 minutes into the real run. An LLM arm once returned empty labels from a chat-template quirk that only showed at the end.

## Provider-agnostic checklist

- [ ] Preflight passed (interpreter, modules, disk, memory, credentials valid past the deadline)
- [ ] Estimate includes storage, idle and egress; deadline ≈ 2× estimate; worst case within approval
- [ ] Human approval recorded (name, amount, date)
- [ ] Local smoke test passed; remote smoke test passed
- [ ] Provider-side limit set; local watchdog detached; dead-man check scheduled
- [ ] Heartbeats and log scanning running; checkpoints written and resumable
- [ ] Cleanup deleted all resource types; the provider lists nothing billing; then disarmed
- [ ] Reconciled with the provider's bill; execution report journalled
