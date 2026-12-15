# Recursive research and gap-driven discovery

Research is not a line from question to paper. Each milestone changes what you know, and sometimes what you should be asking. PRISM makes that loop explicit and **bounded**: every cycle is justified by evidence, audited, budgeted, and able to end in "stop".

The machine-checkable state is `.prism/gaps.json` (template: `assets/templates/gaps.json`). It is validated by `prism.py gaps-check` and summarised by `prism.py gaps-next`. The operating procedure is the `prism-recursive` skill. A worked example from real history is in [recursive-worked-example.md](recursive-worked-example.md).

## 1. The cycle

```
milestone reached
  -> independent audit of the evidence             (prism-audit; blind first assessment)
  -> reassessment: the seven questions             (below)
  -> update the gap registry                       (gaps.json; severity, root cause, attempts)
  -> gap-driven literature discovery               (prism-literature; gaps-queries)
  -> choose a refinement level                     (experimental | methodological | strategic)
  -> human gate if strategic or over budget
  -> minimal falsifiable experiment                (prism-plan; manifest; GUARDIAN if paid)
  -> next milestone ... or terminate / redirect / escalate
```

Run `prism.py gaps-next .prism/gaps.json` at the reassessment step. It returns continue / redirect / terminate / escalate with reasons. The human director decides.

## 2. The seven reassessment questions (answer in the journal, `--kind decision`)

1. **What is currently preventing further progress?** Name the binding constraint, not a list of everything imperfect.
2. **Which assumptions remain unverified?** Data independence, metric validity, that the baseline is strong, that the mechanism is what helps.
3. **What are the fundamental feasibility constraints?** Device, latency, memory, budget, data availability, licences, ethics.
4. **Is the weakness implementation-specific or architectural?** A bug or tuning issue vs a limit of the approach (`root_cause.type`). Test it: would a perfect implementation of this design fix it? An oracle arm often answers this.
5. **Are we optimising the wrong mechanism?** Does the ablation show that the component we are improving matters? Is a simpler baseline already as good?
6. **What relevant methodologies have we not considered?** Use adjacent disciplines, and record contrary evidence and negative findings.
7. **What evidence would justify changing or abandoning the current direction?** Write the kill criterion *before* the next cycle.

## 3. Gap registry fields

| Field | Content |
|---|---|
| `limitation` | Observable statement of what fails |
| `evidence` | Results, failure IDs, audit notes that show it |
| `severity`, `uncertainty` | critical/high/medium/low; how sure you are about the limitation and its cause |
| `root_cause` | `type` (implementation, architectural, data, methodological, measurement, feasibility, unknown) and `hypothesis` |
| `attempts` | Previous attempts, with cycle numbers and outcomes |
| `literature` | Sources with `discipline` and `stance` (supports, contradicts, negative, method) |
| `candidates` | Methods, each with the six-criterion `assessment` |
| `proposed_experiments` | `level`, `design`, `falsified_if`, `uses_data` (set + purpose), `cost_estimate`, `approval` |
| `status` | open, investigating, resolved, accepted-limitation, abandoned, escalated; `resolution` when closed |

## 4. Three levels of refinement

| Level | Changes | Example | Gate |
|---|---|---|---|
| **Experimental** | Implementation, parameters, the next experiment within the same approach | Add a verifier step; fix a parser bug | Audit after |
| **Methodological** | Scientific approach to the same question: a new evaluation design, data source, analysis or method family | Replace an implementer-written test set with custodian-held items from independent authors | Audit before and after; journal the rationale |
| **Strategic** | The research question, its assumptions, or feasibility: pivot, narrow, or stop | "Are we making it smart or just a good agent?" leading to a new headline measure | **Human director approval required** (`gaps-check` → STRATEGIC_WITHOUT_APPROVAL) |

Escalate a level when the lower one stalls. Two cycles without a severity drop is the default stall signal (`budget.stall_cycles`).

## 5. Guard-rails against open-ended recursion

- **Iteration budgets:** `max_cycles`, `max_cycles_per_gap`, `max_cost`. Going over is an escalation to the human, never a silent continuation.
- **Diminishing returns:** a gap whose severity has not fallen across `stall_cycles` cycles is flagged STALLED. The recommendation becomes redirect or escalate.
- **Duplicate investigation detection:** proposed experiments that closely repeat earlier attempts are flagged (lexical, so explain any real difference).
- **Human approval gates** for strategic changes and spend.
- **Sealed data discipline:** never tune on sealed sets (SEALED_TUNING). Each new cycle confirms on a *new, versioned* set (SEALED_REUSE if a set version is used twice). New cycles develop on development evidence.
- **Independent audit of every cycle** (UNAUDITED_CYCLE; SELF_AUDIT warns).
- **Periodic process review** (every `process_review_every` cycles; PROCESS_REVIEW_DUE): is our literature coverage narrow? Is our evaluation biased toward our own data style? Are the agents anchoring on each other or on one reviewer? Record it in `process_reviews`.

## 6. Termination is a result

"Do not mistake perpetual experimentation for scientific progress." Terminate when:
- the primary question is answered, including a clear negative answer;
- the remaining gaps are accepted limitations with stated scope;
- the cost of the next informative experiment exceeds its value, as the director judges;
- the evidence shows that the approach cannot meet a feasibility constraint.

Write down what was closed and why. In the Automata project, closed lines were listed explicitly with "don't reopen without a new idea" (pruning and vocabulary trimming of the 1.7B model; a liquid-network advantage for the controller). That stops the same dead end being rediscovered.

## 7. Integration with MENTOR and GUARDIAN

- A change of direction or a surprising result triggers `mentor-decide --trigger direction-change|surprising-result`. Explain why the evidence led there before moving on.
- Any proposed experiment with a cost estimate above zero runs under `prism-guardian`, and its budget counts against `max_cost`.
