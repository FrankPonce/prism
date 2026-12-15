# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Claim-to-evidence ledger validation.

Every claim a report makes gets a row: what is claimed, how strong the evidence is, and pointers to
the evidence (a result key, an artifact with its hash, a citation, an observation such as field notes or
an interview code). The validator checks that the pointers exist and agree, and that claims are not
labelled stronger than their evidence level allows.

Limits:
- Structural citation checks are NOT factual verification. A bibliography entry with authors, title,
  year and DOI can still be invented, misattributed, or say something different from what the claim
  says. Someone has to open the source and read the cited passage (record that in `verified_by`).
- Paths (results file, bibliography, artifacts, source texts) are relative to the directory that holds the
  ledger file. `ledger-check` and `gate report` use the same rule.
- An observation pointer (for example to an interview transcript) shows where to look, not that the
  interpretation is sound.
"""
from __future__ import annotations

import os
import re
import unicodedata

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


SUPPORT = ("entails", "partial", "related-only", "contradicts", "not-checked")
INDEPENDENCE = ("human", "different-model-family", "same-model-isolated", "same-session")
STRONG_INDEPENDENCE = ("human", "different-model-family")
_WS = re.compile(r"\s+")


def _norm(text: str) -> str:
    return _WS.sub(" ", unicodedata.normalize("NFKC", text or "")).strip().casefold()


def _check_entailment(r: Report, ev: dict, claim: dict, base: str, where: str) -> None:
    """Existence of a source is not support. Record the passage and a judgement of what it supports."""
    support = ev.get("support")
    if support is not None and support not in SUPPORT:
        r.error("BAD_SUPPORT", f"support must be one of {SUPPORT}", where)
        return
    if support in (None, "not-checked"):
        r.warn("SUPPORT_NOT_CHECKED", "nobody has judged whether the cited passage supports this claim", where)
    elif support in ("related-only", "contradicts") and claim.get("status") in ("supported", "partially-supported"):
        r.error("CITATION_DOES_NOT_SUPPORT", f"the cited passage is judged '{support}', yet the claim is marked "
                f"{claim.get('status')}", where)
    elif support == "entails" and not ev.get("quote"):
        r.warn("NO_QUOTE", "support is judged 'entails' but the supporting passage is not recorded", where)
    if support in ("entails", "partial") and not ev.get("checked_by"):
        r.warn("SUPPORT_UNATTRIBUTED", "record who judged the support (and whether they saw the claim first)", where)
    src = ev.get("source_text")
    if src and ev.get("quote"):
        full = os.path.join(base, src)
        if not os.path.exists(full):
            r.error("SOURCE_TEXT_MISSING", f"source text {src!r} not found", where)
        else:
            with open(full, encoding="utf-8", errors="replace") as fh:
                if _norm(ev["quote"]) not in _norm(fh.read()):
                    r.error("QUOTE_NOT_IN_SOURCE", "the quoted passage does not occur in the source text", where)


def _check_epistemics(r: Report, claim: dict, cid: str, ids_all: set) -> None:
    status = claim.get("status")
    prov = claim.get("provenance")
    if prov is not None and not (isinstance(prov, dict) and prov.get("author") and prov.get("created_at")):
        r.error("BAD_PROVENANCE", "provenance needs at least author and created_at", cid)
    unc = claim.get("uncertainty")
    if isinstance(unc, dict) and "interval" in unc:
        iv = unc["interval"]
        if not (isinstance(iv, list) and len(iv) == 2 and all(isinstance(x, (int, float)) for x in iv)
                and iv[0] <= iv[1]):
            r.error("BAD_INTERVAL", "uncertainty.interval must be [low, high] with low <= high", cid)
        elif not unc.get("method"):
            r.warn("INTERVAL_METHOD", "say how the interval was computed (e.g. Wilson, bootstrap)", cid)
    if claim.get("kind") == "quantitative" and status in ("supported", "partially-supported") and not unc:
        r.warn("NO_UNCERTAINTY", "quantitative claim reports no uncertainty", cid)
    contra = claim.get("contradicted_by") or []
    for ref in contra:
        if isinstance(ref, str) and ref.startswith("claim:") and ref[6:] not in ids_all:
            r.error("UNKNOWN_CONTRADICTION", f"{ref} does not exist in this ledger", cid)
    if contra and status == "supported" and not claim.get("contradiction_resolution"):
        r.error("UNRESOLVED_CONTRADICTION", "claim has recorded contradicting evidence but is marked supported; "
                "mark it contested or record how the contradiction was resolved", cid)
    confs = claim.get("confirmations") or []
    author = (prov or {}).get("author") if isinstance(prov, dict) else None
    strong = []
    for k, c in enumerate(confs):
        where = f"{cid}.confirmations[{k}]"
        if c.get("independence") not in INDEPENDENCE:
            r.error("BAD_INDEPENDENCE", f"independence must be one of {INDEPENDENCE}", where)
            continue
        if c.get("outcome") == "failed" and status in ("supported", "partially-supported"):
            r.error("FAILED_CONFIRMATION_IGNORED", "an independent confirmation failed but the claim stays supported",
                    where)
        if c.get("independence") == "same-model-isolated":
            r.warn("NOT_FULLY_INDEPENDENT", "the same model in an isolated context shares training and biases; "
                   "this is not fully independent confirmation", where)
        if c.get("outcome") == "confirmed" and c.get("independence") in STRONG_INDEPENDENCE and \
                (not author or c.get("by") != author):
            strong.append(c)
    if claim.get("evidence_level") == "independent-replication" and not strong:
        r.error("WEAK_CONFIRMATION", "independent-replication needs a confirmed replication by a human or a "
                "different model family, not the claim's author", cid)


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
    ids_all = {c.get("id") for c in ledger.get("claims", []) if isinstance(c, dict)}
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
                _check_entailment(r, ev, claim, base, where)
            elif t == "observation":
                if not ev.get("ref"):
                    r.error("BAD_EVIDENCE", "observation evidence needs a ref", where)
        _check_epistemics(r, claim, cid, ids_all)
    if any(isinstance(e, dict) and e.get("type") == "result" for c in ledger.get("claims", [])
           for e in (c.get("evidence") or [])):
        num = check_claims(ledger, results)
        r.findings.extend(num.findings)
        r.data.update(num.data)
    r.data["status_counts"] = counts
    r.info("LIMIT", "structural citation checks are not factual verification; read the cited passages")
    return r
