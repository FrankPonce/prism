# From idea to falsifiable hypothesis

## The five checks

1. **Observable.** Name the measurement or observation that would show it. "REI understands exclusions" is not observable. "On requests with unseen exclusion markers, the parsed action leaves the excluded items untouched" is.
2. **Risky.** Some plausible result must contradict it. If every outcome can be read as support, it is not a hypothesis yet.
3. **Specific about scope.** Population, setting and conditions: "on implementer-written development requests in one calendar world" is a different claim from "on independent users' requests".
4. **Comparative where possible.** Against what? A baseline, a prior result, chance, or a competing explanation.
5. **Pre-stated threshold or pattern.** For quantitative work, a minimum effect worth caring about. For qualitative work, what pattern in the material would count against the interpretation ("if teachers who distrust the tool describe the same checking behaviour as those who trust it, trust is not the driver").

## Rival explanations

For each hypothesis, list at least one rival that predicts the same headline result, and design one observation that separates them. Historical example (LIQUID CORTEX, Automata): the hypothesis was "a continuous-time recurrent controller makes better decisions over an event stream than stateless models". The rival "recurrent state carries author-specific structure, not useful history" predicts the same in-distribution scores. The separating tests were: reset state at every event, and shuffle event order. Both *improved* recurrent models by 3–9 points, which supports the rival.

## Templates

- Quantitative: "Compared with <baseline>, <intervention> changes <primary metric> on <population/data tier> by at least <minimum effect>; falsified if the 95 % interval for the difference excludes <minimum effect> or includes 0 in the wrong direction."
- Qualitative: "<Phenomenon> is shaped by <process> for <group> in <setting>; weakened if negative cases show <alternative pattern>, or if the pattern disappears outside <sampling condition>."
- Historical: "<Event/change> happened <when/how> because of <cause>; weakened if independent sources date it differently, or if <cause> is absent where the change still occurs."

## Illustrative example outside computer science (synthetic)

Idea: "Mindfulness helps nurses." Falsifiable version: "Among ward nurses in two hospitals, an 8-week mindfulness course reduces Maslach emotional-exhaustion scores at 3 months by at least 3 points compared with a wait-list control; falsified if the 95 % CI for the difference lies above −3. Rival: any group activity reduces exhaustion (control: an 8-week social-activity group)."
