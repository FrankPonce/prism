# Statistical analysis that survives an audit

## Defaults (change them only for a stated reason)

- **Proportions:** Wilson score interval, which behaves well near 0 and 1 and at small n. Always report the count and denominator ("94/400, 23.5 %, 95 % CI 19.6–27.9 %").
- **Paired comparisons on the same items:** exact McNemar / sign test on discordant pairs, reported with the counts (for example "34/17, p = 0.024").
- **Means and other statistics:** bootstrap CI that resamples at the **independent unit** (dialogue, stream, participant, school), not at the turn or event level. LIQUID CORTEX preregistered a stream-level cluster bootstrap over 5 seeds with a win required in ≥ 4/5 seeds.
- **Several primary tests:** correct for multiplicity (Holm is a good default) or designate one primary test. Most projects forget this. Say which you did.
- **Seeds:** report the spread across seeds next to the interval over items. Both are sources of variance.
- **Effect size first, p-value second.** State the smallest effect that would matter before looking.

## Things that inflate results

- Choosing the threshold, layer, prompt or checkpoint on the test set. Choose on development or calibration data.
- Reporting the best of several runs or seeds.
- Excluding "broken" items after seeing which arm they hurt.
- Mixing data from different authors or sources into one number. Report per source, then pooled.
- A metric that rewards answering. Report wrong answers and abstentions next to correct answers.
- Judging free text with an AI judge whose verdicts are not tied to the exact output (hash-bind verdicts, for example `ID#turn@hash8`, so a changed output is never scored by an old verdict).

## Qualitative analysis

- Freeze the codebook version before coding the confirmatory part of the material. Record later changes in the journal with reasons.
- Code independently, then compare. Use `prism.py blind-commit` so each coder's first pass is fixed before seeing the other's. Report agreement and how disagreements were resolved.
- Search for negative cases and report them.
- Ledger evidence points to coded excerpts (`artifact` with hash) or transcript locations (`observation`).

## Writing numbers

Copy from `results.json`. Then run `report-scan` to catch numbers that no claim backs. Use `<!-- prism:ignore -->` only for numbers that are not findings (dates, section numbers, parameters).
