# Data collection

## Provenance first

For every dataset record: source, author(s), licence and terms, collection date, version or hash (`prism.py hash`), who may see it (tier), and whether any author of it also wrote your training data or prompts. Put the hash in the manifest's `inputs`.

## Rules carried over from practice

- **External datasets are evaluation-only** until the human director approves them for training, after checking the licence. ShareAlike licences can propagate to derived data.
- **Training-data authors must avoid the topics of failing evaluation items**, not just their exact text. Otherwise the test is taught.
- **Only approved authors create data.** If data come from models, record which models, prompts and filters, and keep their provenance separate (frontier-written vs self-generated vs corrective).
- **Synthetic data must be labelled synthetic** everywhere it appears, including figures.
- **Smoke-test collection pipelines** on a handful of items and read the output before scaling up. A chat-template quirk can silently produce empty labels.
- **Replay through the real system.** An apparent model failure can be an application bug. In one Automata case the time resolver couldn't read correct Portuguese and Finnish time phrases.

## Human participants

Follow the institution's ethics process. Collect informed consent, minimise personal data, pseudonymise, and keep the key separate. Personal data never go into prompts for external services without the participant's consent and the director's approval.

## Custody of held-out and sealed data

- The custodian stores sealed files where implementers and their agents cannot read them, outside every repository the agent can open. List those paths in `.prism/config.json` → `sealed_paths` so the hook or gate blocks accidental reads.
- The custodian computes hashes, runs the frozen candidate, and returns aggregates and opaque failure IDs only.
- Once an implementer has seen items or failure texts, the set is retired to development.
