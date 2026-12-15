# Reproduction and replication

## Ladder (state which rung you reached)

1. **Re-execution:** same code, same data, same environment → same numbers.
2. **Reproduction:** same code and data, your environment → same numbers within a stated tolerance.
3. **Robustness:** same data, reasonable analysis or seed changes → same conclusion.
4. **Replication:** new data (new participants, new authors, a new site) → same conclusion.
5. **Generalisation:** a different population or setting → the claim extends, or its scope is narrowed.

Rungs 1–2 test the record. Rungs 3–5 test the finding. In the ledger, only rung 4 or above justifies `evidence_level: independent-replication`, and only when done by someone other than the original author (human or different model family).

## Freezing for future reproduction

- Commit everything that produces the reported numbers, including the scorer and the analysis script.
- `prism.py freeze` those paths plus the inputs. Put the lock hash in the journal and the manifest.
- Keep large raw outputs outside git but hashed. Record their location (historically `D:/automata-eval/` with a `frozen-hashes.txt`).
- Record the exact command line for each reported number next to it in the results file or README.

## Typical causes of drift

- Shared code changed for another purpose (PLAN-1's ablation drift came from a planner change made for a different work item).
- Library or model version updates, or a quantisation change.
- Different thread counts or batching (llama.cpp CPU vs CUDA and parallel slots changed a few items).
- Line-ending conversion changing file hashes (configure `.gitattributes`).
- Undeclared dependence on a cached file.

## Non-computational reproduction (illustrative)

- Qualitative: a second analyst applies the frozen codebook to a held-back subset. Report agreement and divergent readings.
- Historical: re-locate each cited archival source, confirm the quote and its context, and record any source that cannot be found.
- Lab: follow the methods section exactly. Every place you had to guess is a reporting gap in the original.
