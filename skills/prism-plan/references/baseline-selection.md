# Choosing baselines and controls

A result is only as informative as what it is compared with. Choose comparisons before seeing outcomes, and report all of them.

## Minimum set

1. **Trivial baseline:** majority class, "always ask", position-only, text-blind, last value carried forward, no intervention. It shows how much of the score the task gives away for free. Historical case: in LIQUID CORTEX a text-blind position baseline scored 0.47 on one split, which exposed templated label sequences in the training data.
2. **Current practice:** what the user or field does today (the shipping app policy, standard care, the existing curriculum).
3. **Strongest fair competitor:** the best published or obvious alternative, tuned with the same effort and data as your method. A weak baseline makes any method look good.
4. **Simple version of your own idea:** a stateless MLP next to the recurrent model, a rule next to the learned component. In LIQUID CORTEX the simplest controller (a stateless MLP on message and elapsed time) tied or beat every recurrent one.
5. **Upper bound or oracle**, where it means something: privileged information, gold inputs, human performance.

## Fairness rules

- Same data access, same tuning budget, same evaluation engine and precision. (Automata lesson: measure models at full precision *and* in the deployed quantisation, in one engine per comparison.)
- Tune baselines on development data with a rule written in advance, never on the test set.
- When a competitor is an LLM used as a classifier, check label order and prompt artefacts first. One Automata arm's bias came almost entirely from label order (507 → 107 false activations when it was reversed).
- Report cost (latency, memory, money) next to quality. A small quality gain can come with a large cost.

## For non-computational work

- Trials: wait-list or active control (to separate attention effects), usual care.
- Qualitative: comparison cases (sites, groups) chosen to differ in the factor of interest; negative cases.
- Historical: the counterfactual case where the proposed cause was absent.
