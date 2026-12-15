---
name: prism-mentor
description: PRISM MENTOR pedagogical transparency - keep the human researcher an active, learning participant by explaining newly introduced paradigms, algorithms, experimental methods and statistical techniques at the moments they matter (new method, consequential decision, surprising result, change of direction), at Expert, Researcher, Student or Tutor depth, with a project-local record of what was explained, optional comprehension questions and a glossary. Use when the user asks "why this method", "explain", "teach me", "what does this result mean", sets a learning mode, or when PRISM routes a pending explanation. Part of the PRISM suite; invoke directly as /prism-mentor.
license: See LICENSE in the PRISM repository (licence pending owner decision)
metadata:
  suite: prism
  version: "0.1.0"
---

# PRISM MENTOR

The researcher directs the research, so they need to understand the methods well enough to judge them, and eventually to use them without you. Utilities: `python ../prism/scripts/prism.py`. Explanation template and modes: [references/mentor.md](references/mentor.md).

## Procedure

1. **Decide whether to explain:** `prism.py mentor-decide .prism/mentor.json --concept <id> --trigger <t>`. The triggers are `new-methodology`, `consequential-decision`, `surprising-result`, `direction-change`, `researcher-request` and `routine`. The mode comes from `.prism/config.json` → `mentor.mode` unless the user sets one. It returns explain / refresher / none and which sections to cover.
2. **Explain** only the sections it lists, in the order of the template: intuition, technical core, why here, alternatives and why not, assumptions and failure modes, how to read the results, doing it yourself. Use the project's own data and numbers wherever you can.
3. **Offer questions** when the decision says so (student and tutor modes). In tutor mode, ask before telling. Questions are optional for the researcher; never block work on them.
4. **Record:** `prism.py mentor-record .prism/mentor.json --concept <id> --name ... --category ... --trigger ... --mode ... --context "<where it came up>" --summary "<one or two sentences>"`. Then remove the concept from `state.json` → `pending_explanations`.
5. **Record understanding only with evidence:** `mentor-understood --evidence answered-questions|explained-back|applied-independently --note "<what they did>"`. Hearing an explanation is exposure, not understanding.
6. **Glossary** on request or at milestones: `prism.py mentor-glossary .prism/mentor.json`.

## Do not

- Interrupt routine operations (the `routine` trigger always returns none).
- Explain the same concept again in expert or researcher mode unless the result was surprising or the direction changed.
- Present your preferred method without its alternatives and the reason they lost.

## Recover

- **The researcher says "too much":** switch to a lighter mode in config and journal the preference.
- **An explanation was wrong:** correct it explicitly, record the correction in the concept's explanation list, and check any decision that relied on it.

## Example (historical concept, illustrative explanation)

Concept `wilson-interval`, trigger `new-methodology`, mode `student`. Intuition: with 94 failures in 400 trials, the true failure rate is uncertain, and the Wilson interval gives a range that stays sensible near 0 % and 100 %, where the textbook "±2 SE" breaks down. Technical: it inverts the score test. Why here: binary outcomes and small classes in GEN-1. Alternatives: Clopper-Pearson (conservative), bootstrap (needs clustering). Failure mode: it assumes independent trials, so items generated from one template are not independent. Reading it: 94/400 gives about 19.6–27.9 %. Do it yourself: compute it for 6/6. Question: "Why is the interval for 6/6 not [100 %, 100 %]?"
