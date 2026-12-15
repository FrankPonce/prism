# Tutorial 4: Detect misleading benchmark results

**Goal:** before believing a score, find out what produced it.
**Skills:** `prism-audit`, `prism-analysis`.

## Case 1, LIQUID CORTEX: high score, wrong reason (historical, sanitised)

Controllers that decide when an assistant should retrieve context scored about **0.95** on held-out streams from the same author as the training data, and **0.42–0.50** on streams from an independent author.

Diagnostics that exposed it:
- 250 training streams contained only **94 distinct label sequences**, and 42/50 same-author held-out streams repeated a training sequence exactly. "Held-out" streams were near-copies.
- A **text-blind position baseline** scored 0.47 on one split, so labels were predictable without reading the messages.
- The **author was recoverable** from the models' inputs and representations (balanced accuracy 0.57–0.62, chance 0.33).
- **Resetting or shuffling** recurrent state *improved* recurrent models by 3–9 points. State was carrying author-specific structure, not useful history.

The preregistered conclusion: no advantage for the liquid networks, and the best controller was a stateless MLP plus elapsed time.

## Case 2, BABEL-0: a similarity score that cannot see the difference (historical, sanitised)

An on-device sentence encoder was tried for grounding unknown words. Context-substitution cosine scores sat at 0.8–0.99 for almost everything, so no threshold separated right from wrong. "Scrap everything on Friday **including** the gym class" grounded "including" to the *exclusion* marker at **0.983**. A score that is high for both a statement and its opposite cannot serve as a verifier.

## Case 3, the inflated "held-out" set (illustrative)

A paper reports 92 % on a "held-out" test. Questions to ask: who wrote the test? (The same people who wrote training prompts?) Was the threshold chosen on it? How many configurations were tried before this one?

## Checklist (run in this order)

1. **Provenance:** who wrote the test items, and did they also write training data or prompts?
2. **Overlap:** `prism.py dupes train.jsonl test.jsonl --field text --level alnum`. Zero hits is *not* proof of independence. Then look for templates (count distinct label sequences or structures).
3. **Trivial baselines:** text-blind, position-only, majority class. If they score well, the benchmark leaks.
4. **Author or source probe:** can a simple classifier tell which author or source an item came from? If so, the model may be learning that too.
5. **Selection:** was anything (threshold, prompt, checkpoint, seed) chosen on the test set? Were several runs tried and the best reported?
6. **Controls and ablations:** remove the claimed mechanism, corrupt the model, shuffle the state. If performance holds, the mechanism is not why the score is high.
7. **Harms beside success:** wrong answers, false activations, unsupported claims.
8. **Uncertainty:** denominators, intervals at the right unit, seed spread.
9. **Reviewer and judge scores:** treat them as diagnostics. A rising AI-reviewer score across rewrites without new evidence is a warning sign, not progress.
