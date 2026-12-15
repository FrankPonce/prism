# Licence decision record

**Decision (2026-12-15, Frank, in chat): Apache License 2.0** for all of PRISM (code, skills, documentation, templates, tests). SPDX identifier: `Apache-2.0`.

## How it is applied

- `LICENSE`: the official, unmodified text from https://www.apache.org/licenses/LICENSE-2.0.txt (202 lines). SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` is checked by `tests/test_licensing.py`.
- `NOTICE`: copyright line, AI-assistance note, and the statement that no third-party content is included.
- Every Python file starts with `# SPDX-License-Identifier: Apache-2.0` and the copyright line (after the shebang where there is one). JSON files cannot hold comments, so they are covered by `LICENSE` and `NOTICE`.
- Every `SKILL.md` has `license: Apache-2.0 (LICENSE and NOTICE are bundled in the distribution)` (the Agent Skills `license` field). `CITATION.cff` has `license: Apache-2.0`; `prism_tools.__license__ = "Apache-2.0"`.
- **Distribution:** `tools/build_zip.py` places `LICENSE` and `NOTICE` in every skill folder, in `_platforms/` and in `_prism/`. A user who installs one skill folder therefore still receives the licence and notice, as Apache-2.0 §4(a) and §4(d) require.

## Third-party content and dependency check (2026-12-15)

| Item | Finding | Compatibility |
|---|---|---|
| Python dependencies | AST scan of every `.py` file: only standard-library modules (enforced by `tests/test_licensing.py`) plus PRISM's own modules. No packages are installed or bundled. | No obligations. The Python standard library (PSF licence) is not redistributed |
| Competitor skills (ARIS MIT, K-Dense MIT, Orchestra MIT, Kalaris unclear, CoPaper CC BY-SA badge) | Read for `COMPETITIVE-ANALYSIS.md`; no text, code or templates copied; ideas cited with links | No obligations. Copying any Kalaris or CoPaper text later would need its licence checked first (ShareAlike would conflict with Apache-2.0 for that text) |
| skill-creator (Anthropic) | Used as a tool (its validator) and for the eval-case layout convention; no files copied | No obligations |
| Papers cited (arXiv 2609.00065, 2612.12725, 2502.14297, 2605.03042, 2603.28052) | Short factual summaries in our own words; no figures or long quotes | Fair citation |
| Agent Skills specification, Claude Code and Codex docs | Facts (field limits, install paths) restated; no text copied | No obligations |
| Historical examples (REI II, Automata) | The owner's own projects; sanitised summaries | The owner is the licensor |
| Eval fixtures (`skills/prism/evals/*/files/`) | Synthetic, written for PRISM; invented authors and journals marked SYNTHETIC | Covered by Apache-2.0 |

Result: PRISM contains no third-party material that would restrict Apache-2.0 licensing.

## Earlier options considered

Apache-2.0 for code plus CC BY 4.0 for documentation (the original recommendation), MIT for everything, or Apache-2.0 for everything (chosen). A single licence keeps distribution simple. Apache-2.0 adds an explicit patent grant and the NOTICE mechanism.
