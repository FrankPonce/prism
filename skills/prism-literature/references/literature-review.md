# Literature review, gap-driven discovery and method assessment

## Topic review (orientation)

- Use a scoping protocol: databases, years, inclusion and exclusion rules, and when to stop. For a systematic review, follow PRISMA 2020 and record counts at each screening stage.
- Prefer primary sources, systematic reviews and meta-analyses over secondary summaries. Note retractions and corrections, and check the publisher page.
- Record recency on purpose. An independent evaluation of an automated "AI scientist" found that its papers had a median of five citations, mostly older than 2020, and that it mislabelled established techniques as novel. Coverage gaps are a typical failure of automated reviews.

## Gap-driven discovery (searches conditioned on what is blocking progress)

A broad topic search finds what is popular. A gap-driven search finds what might fix *this* failure. For each open gap:

1. **Phrase the limitation in observable terms** ("negation and exclusion markers unseen in training are dropped silently"), not as a topic ("semantic parsing").
2. **Phrase the suspected root cause** ("the lexicon has no compositional representation of polarity").
3. **Search across fields** that have faced the same structure. For example: negation scope in clinical NLP (NegEx-style rules); polarity in sentiment analysis; formal semantics; verification in program synthesis.
4. **Search for failure:** "<method> limitations", "did not replicate", "negative result", "fails when".
5. **Log the search** so it can be audited and so the same search is not repeated next cycle (the gap registry flags duplicate investigations).

## Assessing a discovered method (write into `candidates[].assessment`)

| Criterion | Question | Scale |
|---|---|---|
| relevance | Does it address this limitation's suspected root cause, not just the topic? | 0–3 |
| evidence_strength | Replicated? Independent? Effect sizes? Comparable settings? | 0–3 |
| constraint_fit | Works within the project's limits (on-device, offline, licence, budget, data)? | 0–3 |
| overlap | Already implemented here, or by a competitor? none / partial / full | text |
| benefits_and_failure_modes | What improves if it works; how it typically fails | text |
| min_experiment_cost | Cheapest experiment that could falsify its usefulness here | text (time, money) |

Prefer high relevance and a cheap falsifying experiment over strong evidence from a distant setting.

## Contradictory and negative evidence

Actively search for it and record it. A method with ten positive papers and one careful failed replication in your setting is a risk, not a sure thing. When the literature is silent, say "no evidence found (searched X, Y on date)" rather than "no evidence exists".
