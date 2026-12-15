# Designing a fair experiment or study

## Evidence tiers (decide before any data are touched)

| Tier | Who sees it | Used for | Reported as |
|---|---|---|---|
| Development | Implementer, freely | Building, debugging, selecting | Development evidence only |
| Held-out | Implementer runs it once, aggregates only | Checking one frozen candidate | Held-out result (one run) |
| Sealed | Custodian only, implementer never | Final confirmation | Sealed result, with custody record |
| Independent replication | Someone else, new data or new authors | Confirming generality | Replication |

Rules:
- A set is **retired** to development once anyone implementing the system has seen its items or per-item errors. Failure IDs may be shared; failure texts may not, until retirement.
- **Versioned confirmation.** Each new research cycle gets a new confirmation set (`GEN-1@v2`), never a second look at the old one. `gaps-check` flags SEALED_REUSE.
- **Author independence.** If you, or a model of the same family, wrote both the training data and the test items, the test measures fit to your own style. LIQUID CORTEX scored about 0.95 on same-author held-out streams and 0.42–0.50 on streams from an independent author. Use different authors, ideally ones who never saw the training data.

## Design checklist

- **Unit of analysis and resampling** (person, dialogue, stream, class): intervals must resample at that unit.
- **Assignment:** randomise where you can. When you can't, say how comparability is argued.
- **Blinding:** graders, coders and judges blind to condition. AI judges see no system names.
- **Seeds:** development seeds are for building. The reporting seed is fixed in advance and run once, after freezing (PLAN-1 used dev seeds 0–2, reporting seeds 100–104).
- **Controls:**
  - *negative/corrupted controls:* shuffled labels, a corrupted model, an empty input. They should fail, and if they don't, the pipeline is leaking;
  - *oracle/upper bound:* privileged information, to show headroom;
  - *ablations:* remove one component at a time.
- **Pre-specified primary metric.** Secondary metrics are reported but do not decide the claim.
- **Safety and honesty metrics next to success.** Report wrong answers and false activations beside correct ones. A system that answers more often can score higher while doing more harm.
- **Smoke test first.** A 10–20 item run before any long run, and a check a few minutes into the real run.

## Common traps (with historical cases)

- **Unverified reuse looks efficient.** TRANSFER-3: adapting retrieved procedures cut search cost about 56× and produced "0 wrong procedures", because the borrowed procedure could never return a wrong answer in that design. TRANSFER-3b changed the design so that borrowed procedures enforced only their source case's constraints. Unverified structural reuse then shipped **94/400** wrong answers. The first design could not have revealed the failure.
- **Development wins that do not replicate.** In TRANSFER-3 structural retrieval beat surface retrieval on the development seed (66 vs 621 nodes) but not at the reporting seed.
- **Similarity is not equivalence.** BABEL-0: MiniLM cosine rated "including" vs "excluding" at 0.983. A similarity threshold cannot verify polarity, so a verifier must check meaning, not closeness.
