# Roadmap and longer-term research proposals (not part of v0.1)

Kept separate from the working v0.1 on purpose. Every item needs the owner's approval, and some need compute or money.

## Evaluation (highest priority)
1. Run `evaluation/PREREGISTRATION.md` with custodian-written tasks: PRISM vs no skill, unstructured multi-agent, and ARIS, at matched budgets. Needs model inference, so approval first.
2. Activation study with a trigger query set written by someone other than the implementer (the current set and the descriptions share an author, and the descriptions were adjusted until the lexical proxy passed).
3. Measure context cost: tokens loaded per session, with and without progressive disclosure.

## Mechanisms
4. GUARDIAN provider adapters (one at a time, each verified against official API and billing documentation, tested against the mock's failure scenarios, then a supervised minimal real run with approval).
5. Optional network-backed citation existence checks (Crossref, OpenAlex) as a separate, opt-in tool. They are off by default to keep v0.1 offline.
6. Near-duplicate (n-gram, MinHash) contamination screening, alongside the exact check.
7. Hooks for other platforms as they appear. The gate interface (`prism.py gate`) stays the stable contract.
8. Signed journal heads (for example git-signed tags) so that anchoring does not depend on trust in one file.

## Research questions PRISM could itself study
9. Does blind commit-reveal reduce anchoring between agent reviewers? (Measure agreement before and after reveal against ground truth.)
10. Do evidence-level labels change how readers rate the strength of claims?
11. Does gap-conditioned literature search find more relevant methods than topic search for the same limitation?
12. In MENTOR, does recorded understanding evidence predict the researcher's later independent use of a method?
