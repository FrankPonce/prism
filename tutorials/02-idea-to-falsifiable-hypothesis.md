# Tutorial 2: Turn an idea into a falsifiable hypothesis

**Goal:** go from a vague hunch to a hypothesis that a stranger could test and that a plausible result would refute.
**Skills:** `prism-plan` (see its `references/hypothesis-formulation.md`).

## Worked example A, ecology (synthetic, illustrative; outside computer science)

**Idea:** "Urban noise is bad for birds."

1. **Make it observable.** Which birds, and bad how? → "Great tits in noisy urban parks sing at a higher minimum frequency than great tits in quiet parks."
2. **Make it risky.** It is refuted if minimum song frequency does not differ, or is lower in noisy parks.
3. **Scope it.** "In breeding-season dawn chorus recordings from 20 parks in one city, matched for vegetation."
4. **Compare and threshold.** "A difference of at least 200 Hz in median minimum frequency, with a 95 % interval excluding 0, using park as the resampling unit."
5. **Rival explanation.** Noisy parks have different vegetation, and vegetation changes sound transmission. Separate the two by matching on vegetation, or by measuring it and including it in the model.
6. **Write the manifest and preregistration** before recording.

## Worked example B, REI II (historical, sanitised)

**Idea (the owner's question):** "Are we making REI smart, or just a good agent?"

1. *Observable:* "smart" becomes completing requests from task classes REI was never coded for: unseen relations, compositions, question forms, domains, transfer.
2. *Risky:* a low share correct, or a high share wrong, on custodian-written items would refute "smart". The implementer expected a low baseline, and said so in advance.
3. *Scope:* one frozen, tagged commit; items written and held by a custodian; at least 25 per class.
4. *Comparison:* a control class of already-supported requests for calibration. Wrong answers are reported beside correct ones, and safe fails separately.
5. *Rival:* "REI looks smart because the items resemble what the implementer coded". Controlled by custody: the implementer never sees the items.

## Checklist

- [ ] Could a result you consider plausible refute it?
- [ ] Does it name the population or material, the measure and the comparison?
- [ ] Is there a rival explanation, and an observation that separates the two?
- [ ] Is the threshold or pattern fixed before data?
- [ ] Is it in the manifest with `falsified_if`? (`prism.py manifest-check` reports NOT_FALSIFIABLE otherwise.)

## Exercise

Make one of these falsifiable: "Our tutoring chatbot helps students"; "Remote work hurts innovation"; "This medieval chronicle was written later than claimed."
