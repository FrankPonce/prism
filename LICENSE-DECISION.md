# Licence decision (pending the owner)

No licence has been applied. Until the owner chooses one, all rights are reserved by default. The SKILL.md files say "licence pending owner decision".

## Recommendation

**Code (`skills/*/scripts/`, `platforms/`, `tools/`, `tests/`): Apache-2.0.** It is permissive like MIT, with an explicit patent grant and a NOTICE mechanism for attribution, and it is common for agent skills (several of Anthropic's published skills use it).

**Documentation and protocols (SKILL.md files, references, tutorials): CC BY 4.0.** It allows reuse in courses and papers with attribution, which suits a teaching portfolio piece.

Alternatives:
- **MIT for everything:** simplest, and matches ARIS, K-Dense and Orchestra. No patent clause.
- **Apache-2.0 for everything:** one licence, but awkward for prose that people quote in slides.
- **Avoid ShareAlike (CC BY-SA)** unless you want derivatives to stay open. It complicates use in institutional course material.

Third-party content: none is copied into PRISM (see COMPETITIVE-ANALYSIS.md), so no upstream licence constrains the choice.

**Decision needed from Frank:** which option? After the decision, add `LICENSE` (and `NOTICE` if Apache), update the `license:` field in each SKILL.md and `CITATION.cff`, and rebuild the ZIP.
