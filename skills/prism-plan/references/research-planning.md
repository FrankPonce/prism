# Research planning

## One-page plan (write before any build)

1. **Question and why it matters.** Who would change what they do if they knew the answer?
2. **What is already known.** Pointer to the literature log (`prism-literature`).
3. **Approach** and why it fits the question type (`../prism/references/discipline-selection.md`).
4. **Milestones**, each with a deliverable and a check. Add them to `state.json` → `milestones` with `reassessed: false`. Each milestone triggers `prism-recursive` and `prism-audit`.
5. **Budgets:** time, compute, money, participant hours, and the iteration budget for recursive cycles (`gaps.json` → `budget`).
6. **Risks and kill criteria:** what result or cost would make you stop or redirect. Write it now, while you are not yet attached to the project.
7. **Roles:** who directs (a human), who builds, who audits, who evaluates, who holds sealed data.
8. **Open decisions for the human**, each phrased as one question with the options.

## Ordering principle

Do the cheapest experiment that could kill the idea first. Historical example: before building learned heads for a language compiler (BABEL-1), the team reproduced the earlier frozen system exactly and ran simple baselines on a small development set. That surfaced the dominant failure, silently dropped exclusion conditions (6/6 wrong for both prior systems), before any training effort was spent.

## Product vs research questions

Keep them apart. A product-readiness question ("is it safe to ship?") needs different metrics (wrong-action rate, false activations, latency on the target device) from a research question ("does mechanism M generalise?"). One number rarely answers both.
