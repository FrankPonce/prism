# Reporting

## Structure that keeps claims honest

1. **Question and why it matters.**
2. **What was done**: design, data tiers and authors, baselines, controls, preregistration link, deviations.
3. **Results**: primary outcome first, exactly as preregistered, with denominators and intervals. Then secondary results. Then exploratory, labelled as such.
4. **What did not work**: negative results and failed replications, with the same care as the positives.
5. **Not shown / limitations**: the specific claims the evidence does *not* support (scope, data authorship, sample, setting, metric validity).
6. **Reproducibility**: commit, freeze lock hash, commands, where data live, licence.
7. **AI assistance disclosure**: which systems did what (drafting, coding, analysis, review), and how outputs were verified.

## Language calibrated to evidence level

| Evidence level | Acceptable phrasing |
|---|---|
| anecdotal / exploratory | "we observed", "in this pilot", "suggests" |
| development | "on development data written by the implementer", "not held out" |
| held-out | "on a held-out set, evaluated once at commit X" |
| sealed | "on a custodian-held sealed set" |
| independent-replication | "replicated by <who> on <new data>" |

Never write "proves", "demonstrates generally" or "state of the art" without a matching level and a comparison.

## Disclosure norms

Do not use tools designed to hide AI involvement from readers or detectors. Disclose according to the venue's policy, and when in doubt, disclose more. The researcher remains responsible for every claim.

## Figures and tables

Every figure value comes from the results file. Show uncertainty. Mark synthetic data "synthetic" in the caption.
