# Citation verification: existence is not support

There are three levels, and each needs its own check.

| Level | Question | How | PRISM support |
|---|---|---|---|
| 1. Existence | Is there such a work? | Resolve DOI/URL/ISBN; search a catalogue (Crossref, OpenAlex, publisher, library) | `bibliography.json` must have authors, title, year and a locator; `verified_by` records who resolved it |
| 2. Accuracy | Are authors, year, venue, title right? | Compare with the catalogue record | Manual, recorded in `verified_by` |
| 3. Support | Does the cited passage support *this* claim, at *this* strength? | Read the passage; record quote + locator; judge entails / partial / related-only / contradicts | `quote`, `locator`, `support`, `checked_by`, optional `source_text` (local text of the source); `ledger-check` verifies the quote occurs in it |

`ledger-check` mechanically catches: missing entries, missing fields, quotes that do not occur in the provided source text, "supported" claims whose evidence is judged related-only or contradicting, and support never judged. It **cannot** tell whether a judgement of "entails" is correct. For important claims, get the support judgement from someone other than the person who wrote the claim, ideally blind: they see the passage and the claim, not the argument it serves.

## Procedure for an AI-generated reference list

1. Extract every (claim, citation) pair, not just the reference list.
2. Level 1 for all entries. Flag any that do not resolve as **possibly fabricated**.
3. Level 2 for all that resolve.
4. Level 3 for every pair that carries weight in the argument. Expect claims to be stronger than their sources: wrong population, wrong effect size, correlation reported as causation.
5. Put the outcome in the ledger: `unsupported` and `retracted` claims stay visible, with reasons.
6. Report counts: N citations, N resolved, N accurate, N supporting / partial / related-only / contradicting / unchecked.
