"""Claim-to-evidence ledger validation.

Every claim a report makes gets a row: what is claimed, how strong the evidence is, and pointers to
the evidence (a result key, an artifact with its hash, a citation, an observation such as field notes or
an interview code). The validator checks that the pointers exist and agree, and that claims are not
labelled stronger than their evidence level allows.

Limits:
- Structural citation checks are NOT factual verification. A bibliography entry with authors, title,
  year and DOI can still be invented, misattributed, or say something different from what the claim
  says. Someone has to open the source and read the cited passage (record that in `verified_by`).
- An observation pointer (for example to an interview transcript) shows where to look, not that the
  interpretation is sound.
"""
from __future__ import annotations

import os

from .common import Report, is_sha256, load_json, sha256_file
from .manifest import EVIDENCE_LEVELS
from .numcheck import check_claims

FORMAT = "prism-ledger/1"
KINDS = ("quantitative", "qualitative", "citation", "methodological", "negative")
STATUSES = ("supported", "partially-supported", "unsupported", "contested", "retracted", "hypothesis")
EVIDENCE_TYPES = ("result", "artifact", "citation", "observation")
CONFIRMATORY_LEVELS = ("held-out", "sealed", "independent-replication")
BIB_REQUIRED = ("authors", "title", "year")
BIB_LOCATORS = ("doi", "url", "venue", "isbn", "archive")


def _load_bib(path: str) -> dict:
    data = load_json(path)
    entries = data.get("entries", data) if isinstance(data, dict) else data
    return {e.get("key"): e for e in entries if isinstance(e, dict) and e.get("key")}


def validate(ledger: dict, base: str, results: dict | None = None, bibliography: dict | None = None) -> Report:
    r = Report("ledger-validate")
    if ledger.get("format") != FORMAT:
        r.error("FORMAT", f"format must be {FORMAT!r}")

    # Results file pinned by hash, if the ledger names one.
    res_ref = ledger.get("results")
    if results is None and isinstance(res_ref, dict) and res_ref.get("path"):
        res_path = os.path.join(base, res_ref["path"])
        if os.path.exists(res_path):
            if res_ref.get("sha256") and sha256_file(res_path) != res_ref["sha256"]:
                r.error("RESULTS_CHANGED", "results file differs from the hash recorded in the ledger", res_ref["path"])
            results = load_json(res_path)
        else:
            r.error("RESULTS_MISSING", "ledger names a results file that does not exist", res_ref["path"])
    bib_ref = ledger.get("bibliography")
    if bibliography is None and isinstance(bib_ref, str):
        bib_path = os.path.join(base, bib_ref)
        if os.path.exists(bib_path):
            bibliography = _load_bib(bib_path)
        else:
            r.error("BIBLIOGRAPHY_MISSING", "ledger names a bibliography that does not exist", bib_ref)

    ids = set()
    counts = {s: 0 for s in STATUSES}
    for i, claim in enumerate(ledger.get("claims", [])):
        cid = claim.get("id") or f"claims[{i}]"
        if not claim.get("id"):
            r.error("NO_ID", "claim has no id", cid)
        elif claim["id"] in ids:
            r.error("DUPLICATE_ID", "claim id used twice", cid)
        ids.add(claim.get("id"))
        if not claim.get("text"):
            r.error("NO_TEXT", "claim has no text", cid)
        kind, status, level = claim.get("kind"), claim.get("status"), claim.get("evidence_level")
        if kind not in KINDS:
            r.error("BAD_KIND", f"kind must be one of {KINDS}", cid)
        if status not in STATUSES:
            r.error("BAD_STATUS", f"status must be one of {STATUSES}", cid)
        else:
            counts[status] += 1
        if level not in EVIDENCE_LEVELS:
            r.error("BAD_EVIDENCE_LEVEL", f"evidence_level must be one of {EVIDENCE_LEVELS}", cid)
        evidence = claim.get("evidence") or []
        if status in ("supported", "partially-supported") and not evidence:
            r.error("UNSUPPORTED_CLAIM", "claim is marked supported but cites no evidence", cid)
        if claim.get("confirmatory") and level not in CONFIRMATORY_LEVELS:
            r.error("OVERCLAIM_LEVEL", f"claim is labelled confirmatory but rests on '{level}' evidence", cid)
        if claim.get("confirmatory") and status == "hypothesis":
            r.error("OVERCLAIM_LEVEL", "a hypothesis cannot be confirmatory", cid)
        if status == "retracted" and not (claim.get("retraction") or {}).get("reason"):
            r.error("NO_RETRACTION_REASON", "retracted claims must keep their reason", cid)
        if kind == "citation" and not any(isinstance(e, dict) and e.get("type") == "citation" for e in evidence):
            r.error("CITATION_WITHOUT_SOURCE", "citation claim has no citation evidence", cid)
        if kind == "quantitative" and status in ("supported", "partially-supported") and not any(
                isinstance(e, dict) and e.get("type") in ("result", "artifact", "citation") for e in evidence):
            r.error("NUMBER_WITHOUT_RESULT", "quantitative claim cites no result, artifact or source", cid)
        for j, ev in enumerate(evidence):
            where = f"{cid}.evidence[{j}]"
            if not isinstance(ev, dict) or ev.get("type") not in EVIDENCE_TYPES:
                r.error("BAD_EVIDENCE", f"evidence type must be one of {EVIDENCE_TYPES}", where)
                continue
            t = ev["type"]
            if t == "artifact":
                path = ev.get("path")
                full = os.path.join(base, path) if path else ""
                if not path or not os.path.exists(full):
                    r.error("ARTIFACT_MISSING", f"artifact {path!r} not found", where)
                elif ev.get("sha256"):
                    if not is_sha256(ev["sha256"]):
                        r.error("BAD_HASH", "artifact sha256 is malformed", where)
                    elif os.path.isfile(full) and sha256_file(full) != ev["sha256"]:
                        r.error("ARTIFACT_CHANGED", f"{path} differs from the hash the claim recorded", where)
                else:
                    r.warn("ARTIFACT_UNPINNED", "artifact evidence has no hash, so later edits go unnoticed", where)
            elif t == "citation":
                key = ev.get("key")
                if bibliography is None:
                    r.error("NO_BIBLIOGRAPHY", "citation evidence but no bibliography", where)
                elif key not in bibliography:
                    r.error("UNKNOWN_CITATION", f"no bibliography entry {key!r}", where)
                else:
                    entry = bibliography[key]
                    missing = [f for f in BIB_REQUIRED if not entry.get(f)]
                    if missing:
                        r.error("INCOMPLETE_CITATION", f"bibliography entry lacks {missing}", where)
                    if not any(entry.get(f) for f in BIB_LOCATORS):
                        r.error("UNLOCATABLE_CITATION", "entry has no DOI, URL, venue, ISBN or archive", where)
                    if not entry.get("verified_by"):
                        r.warn("CITATION_NOT_VERIFIED",
                               "nobody has recorded reading this source; structure is not verification", where)
                if not ev.get("locator"):
                    r.warn("NO_LOCATOR", "citation has no page/section locator for the supporting passage", where)
            elif t == "observation":
                if not ev.get("ref"):
                    r.error("BAD_EVIDENCE", "observation evidence needs a ref", where)
    if any(isinstance(e, dict) and e.get("type") == "result" for c in ledger.get("claims", [])
           for e in (c.get("evidence") or [])):
        num = check_claims(ledger, results)
        r.findings.extend(num.findings)
        r.data.update(num.data)
    r.data["status_counts"] = counts
    r.info("LIMIT", "structural citation checks are not factual verification; read the cited passages")
    return r
