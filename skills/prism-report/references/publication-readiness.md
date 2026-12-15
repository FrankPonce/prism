# Publication readiness checklist

Mechanical (scripts):
- [ ] `prism.py gate publish --root .` passes: ledger valid, journal intact, costs within cap, audit recorded, and human publish approval in the journal
- [ ] `prism.py report-scan` finds no unbacked numbers
- [ ] `prism.py freeze-check` passes for the reported run
- [ ] `prism.py inject-scan` is clean on the manuscript and supplementary files

Human judgement:
- [ ] Primary outcome reported as preregistered; deviations listed
- [ ] Negative results and limitations specific and visible (not only in an appendix)
- [ ] Every citation verified at the support level for load-bearing claims
- [ ] Independent audit or review done, by whom, with which independence level
- [ ] Data and code availability statement; licences of datasets and third-party code checked; ShareAlike or non-commercial terms respected
- [ ] Personal data removed or consented; ethics approval cited where required
- [ ] AI assistance disclosed per venue policy
- [ ] Authorship and contribution statement agreed by the humans involved
- [ ] The director has read the final version and approved this venue

Never optimise the manuscript against an AI reviewer's score. Use reviewer feedback to find weaknesses, then fix the evidence or narrow the claim.
