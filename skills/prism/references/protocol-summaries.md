# Protocol summaries (fallback when a specialist skill is not installed)

Each line is the minimum version of the specialist protocol. The full versions live in the `prism-*` skills.

- **prism-plan:** state the question and its type; write hypotheses that each say what result would falsify them; choose the primary metric, baselines (simple, strong and oracle/upper bound where meaningful) and controls before seeing data; size the sample; in rigorous mode preregister and record it in the manifest.
- **prism-literature:** search from the current limitation as well as the topic; include contradicting and negative findings and adjacent disciplines; verify that every cited source exists and that the cited passage supports the exact claim (quote + locator + support judgement); log search strings and dates.
- **prism-analysis:** collect data under the frozen plan; report effect sizes with intervals (Wilson for proportions, bootstrap clustered at the right unit) and denominators; correct for multiple comparisons when there are several primary tests; every reported number goes in the ledger and passes `numcheck`.
- **prism-audit:** an auditor who did not do the work checks claims against artifacts, reruns what it can, tries to break the result (controls, ablations, corrupted inputs), and commits a blind first assessment before reading the implementer's account; disagreements are settled by evidence or escalated to the human.
- **prism-reproduce:** freeze, then reproduce from the recorded commit and inputs; compare against the ledger with numcheck; record drift as a finding, not a correction.
- **prism-recursive:** at each milestone, update the gap registry, ask the seven reassessment questions, choose experimental / methodological / strategic refinement, respect budgets and human gates, stop when evidence says so.
- **prism-mentor:** explain new methods, consequential decisions, surprising results and direction changes at the depth the mode asks; record what was explained; never record understanding without evidence.
- **prism-guardian:** preflight, estimate (including storage and idle billing), local smoke, human approval, remote smoke, run under an independent watchdog with hard limits and heartbeats, delete everything, verify with the provider that nothing bills, then disarm and reconcile.
- **prism-report:** every claim from the ledger with its evidence level; negative results and deviations included; limitations specific; AI assistance disclosed; publication only with the human director's recorded approval.
