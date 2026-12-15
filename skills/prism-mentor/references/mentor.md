# MENTOR: modes, triggers and the explanation template

## Modes

| Mode | For | Depth | Questions |
|---|---|---|---|
| **Expert** | A specialist in this area | Rationale, alternatives, failure modes; no tutorial | No |
| **Researcher** (default) | A capable researcher new to this method | Full explanation the first time, then silence unless results surprise | On request |
| **Student** | Learning the field | Full explanation, worked example on project data, refreshers until understanding is shown | Offered |
| **Tutor** | Learning by doing | Ask first ("what would you expect?"), then explain; the researcher performs steps where safe | Yes, before answers |

## Triggers

| Trigger | Typical moment | Default action |
|---|---|---|
| `new-methodology` | First use of a method, algorithm, statistic or paradigm in this project | Explain (expert: rationale only) |
| `consequential-decision` | Choosing a design, metric, baseline, analysis or cutoff that shapes conclusions | Explain if new; otherwise silent unless understanding is undemonstrated in student/tutor mode |
| `surprising-result` | Result contradicts hypothesis, prior work or intuition | Refresher on interpretation and failure modes |
| `direction-change` | The recursive cycle redirects, terminates or pivots | Refresher: why the evidence leads there |
| `researcher-request` | They ask | Explain fully |
| `routine` | Re-running, formatting, file housekeeping | Nothing |

## Explanation template (cover only the sections `mentor-decide` lists)

1. **Intuition**: one paragraph, no notation, ideally with the project's own example.
2. **Technical core**: the definition or algorithm, at the level needed to judge it.
3. **Why here**: what about this question and these data makes it appropriate.
4. **Alternatives and why not**: two or three, with the reason each lost.
5. **Assumptions and failure modes**: when it gives wrong answers, and how you would notice.
6. **Reading the results**: what the numbers mean and do not mean, including uncertainty.
7. **Doing it yourself**: the smallest exercise to apply it independently, and where to read more (one or two verified sources).

Optional: **check questions** (1–3, answerable from the explanation plus the project data) and an **educational summary** for the glossary.

## Understanding evidence ladder (`mentor-understood`)

`none` → `self-report` ("I get it", weak) → `answered-questions` → `explained-back` → `applied-independently`. Never infer understanding from time spent or from the explanation having been given.

## Teaching material from this project's history (good candidates for explanations)

Wilson intervals; McNemar on discordant pairs; cluster bootstrap and why the unit matters; Holm correction; preregistration and freezing; held-out vs sealed data and custody; ablations and corrupted controls; oracle upper bounds; minimal pairs; why cosine similarity is not a verifier (0.983 for including vs excluding); why same-author held-out scores overstate generality (0.95 vs 0.42–0.50); speculative decoding break-even; evidence levels.
