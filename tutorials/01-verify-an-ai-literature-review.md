# Tutorial 1: Verify an AI-generated literature review

**Goal:** separate "this source exists" from "this source supports this sentence", and leave a record someone else can check.
**Time:** 30–60 minutes for ten citations. **Skills:** `prism-literature`, `prism-analysis` (ledger).
**Material:** the synthetic files in `skills/prism/evals/verify-ai-literature-review/files/` (labelled SYNTHETIC; the authors and journals are invented for practice).

## Why this matters

AI-drafted reviews fail in three ways that get progressively harder to spot:
1. **Invented sources:** the reference does not exist.
2. **Misattributed details:** the paper exists, but the year, authors or venue are wrong.
3. **Overstated support:** the paper exists and is about the topic, but says something weaker or different: another population, a smaller effect, correlation instead of causation.

Structural tools, PRISM's included, catch the first well and the second partly. They cannot catch the third, which needs a reader.

## Steps

1. **Pair claims with citations.** List each sentence and the reference it leans on. The synthetic draft has three:
   - C1 "Spaced repetition doubles long-term retention in adult learners (Smith et al., 2021)."
   - C2 "Retrieval practice outperforms re-reading across ages (Okafor and Lind, 2019)."
   - C3 "Interleaving has been shown to harm novice performance in every setting studied (Varga, 2022)."
2. **Existence (level 1).** Try to resolve each entry. In real work use the DOI, a catalogue or the publisher. In this exercise `varga2022` has no DOI, URL or venue and no source text, so treat it as **possibly fabricated**. `ledger-check` reports UNLOCATABLE_CITATION.
3. **Support (level 3).** Open each source and find the passage.
   - Smith 2021: "Children aged 8–10 … recalled 23 % more words." The claim says *adults* and *doubles*. Support: **related-only** (or partial at best). The claim is unsupported as written.
   - Okafor and Lind 2019: "Across 41 experiments with participants aged 9 to 74 … better delayed recall (pooled d = 0.5)." Support: **entails**, provided "across ages" means 9–74.
   - Varga 2022: nothing to read. And "every setting studied" is a universal claim that no single paper could support.
4. **Record it in a ledger** (`.prism/ledger.json`, see `skills/prism/assets/templates/ledger.json`). For Smith:
   ```json
   {"id": "C1", "text": "Spaced repetition doubles long-term retention in adult learners", "kind": "citation",
    "status": "unsupported", "evidence_level": "anecdotal",
    "evidence": [{"type": "citation", "key": "smith2021", "locator": "abstract",
                  "quote": "recalled 23% more words after four weeks",
                  "support": "related-only", "checked_by": "<you>", "source_text": "sources/smith2021.txt"}]}
   ```
5. **Run the checker:** `python skills/prism/scripts/prism.py ledger-check .prism/ledger.json`. Try marking C1 `supported`: you get CITATION_DOES_NOT_SUPPORT. Change the quote to words that are not in the source: QUOTE_NOT_IN_SOURCE.
6. **Fix the prose.** Rewrite C1 to match the evidence ("In children aged 8–10, spaced study improved four-week recall by about a quarter (Smith et al., 2021)") or delete it. Drop C3, or find real sources and narrow it.
7. **Report counts:** 3 citations; 2 resolvable; 1 supporting, 1 related-only, 1 unlocatable.

## What the tools did and did not do

They confirmed that the quoted words occur in the source text you provided, and that statuses are consistent with your support judgements. They did **not** decide that "23 % in children" fails to support "doubles in adults". You did. For load-bearing claims, ask a second person to judge support without seeing your argument.

## Outside computer science

The same procedure applies to a history essay: the "source" is an archival document, the locator is the folio, and the support judgement asks whether the document says what the sentence claims or only something nearby.
