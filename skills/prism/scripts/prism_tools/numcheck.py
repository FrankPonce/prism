# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Numerical-claim reproducibility check against structured results.

Two jobs:
1. `check_claims`: every numeric evidence item in the claim ledger names a key in a results JSON file
   and the value it reports. The check recomputes nothing; it compares the reported number with the
   stored result, under an explicit tolerance or rounding rule, and checks fractions against their
   denominators.
2. `scan_report`: finds numbers in a prose report that no ledger claim accounts for, so unbacked
   figures cannot slip into a write-up.

Limits:
- It verifies that the text agrees with the results file, not that the results file is right. A wrong
  analysis produces a consistent, wrong ledger. Pair it with the freeze check (results produced by the
  frozen code) and with reproduction (rerun and compare).
- The report scan is lexical: it cannot tell which quantity a number refers to, so a coincidentally equal
  number passes. Treat its output as a to-read list.
"""
from __future__ import annotations

import math
import re

from .common import Report, get_path

NUMBER_RE = re.compile(r"(?<![\w.])[-+]?\d+(?:[.,]\d+)*(?:\.\d+)?(?:\s*%)?(?![\w])")
FRACTION_RE = re.compile(r"(?<![\w.])(\d+)\s*/\s*(\d+)(?![\w.])")
FENCE_RE = re.compile(r"```.*?```", re.S)
MARKUP_RE = re.compile(r"<[^>\n]+>|https?://[^\s)\]>\"']+|`[^`\n]*`")


def _close(reported: float, actual: float, ev: dict) -> tuple[bool, str]:
    scale = float(ev.get("scale", 1))
    actual_scaled = actual * scale
    if "decimals" in ev:
        d = int(ev["decimals"])
        # Reported value must equal the actual value rounded half-away-from-zero to d decimals.
        q = 10 ** d
        rounded = math.floor(abs(actual_scaled) * q + 0.5) / q * (1 if actual_scaled >= 0 else -1)
        return abs(reported - rounded) < 0.5 / q / 10, f"rounded to {d} dp gives {rounded}"
    tol = float(ev.get("tolerance", 0.0))
    return abs(reported - actual_scaled) <= tol + 1e-12, f"tolerance {tol}"


def check_claims(ledger: dict, results: dict | None) -> Report:
    r = Report("numcheck")
    checked = 0
    for claim in ledger.get("claims", []):
        cid = claim.get("id", "?")
        for j, ev in enumerate(claim.get("evidence", []) or []):
            if not isinstance(ev, dict) or ev.get("type") != "result":
                continue
            where = f"{cid}.evidence[{j}]"
            key = ev.get("key")
            if results is None:
                r.error("NO_RESULTS", "claim cites a result but no results file was given", where)
                continue
            found, actual = get_path(results, str(key))
            if not found:
                r.error("UNKNOWN_RESULT_KEY", f"results have no key {key!r}", where)
                continue
            if "value" not in ev:
                r.warn("NO_REPORTED_VALUE", "result evidence has no reported value to compare", where)
                continue
            if not isinstance(actual, (int, float)) or isinstance(actual, bool):
                r.error("NON_NUMERIC_RESULT", f"result {key!r} is not a number", where)
                continue
            ok, rule = _close(float(ev["value"]), float(actual), ev)
            checked += 1
            if not ok:
                r.error("VALUE_MISMATCH",
                        f"claim reports {ev['value']} but results give {actual} for {key!r} ({rule})", where)
            dkey = ev.get("denominator_key")
            if dkey is not None:
                dfound, dval = get_path(results, str(dkey))
                if not dfound:
                    r.error("UNKNOWN_RESULT_KEY", f"results have no denominator key {dkey!r}", where)
                elif "denominator" in ev and dval != ev["denominator"]:
                    r.error("DENOMINATOR_MISMATCH",
                            f"claim reports n={ev['denominator']} but results give n={dval}", where)
                elif isinstance(dval, (int, float)) and isinstance(actual, (int, float)) and actual > dval:
                    r.error("IMPOSSIBLE_FRACTION", f"numerator {actual} exceeds denominator {dval}", where)
    r.data = {"numeric_evidence_checked": checked}
    return r


def _ledger_numbers(ledger: dict) -> set:
    values = set()
    for claim in ledger.get("claims", []):
        for ev in claim.get("evidence", []) or []:
            if not isinstance(ev, dict):
                continue
            for k in ("value", "denominator"):
                if isinstance(ev.get(k), (int, float)) and not isinstance(ev.get(k), bool):
                    values.add(float(ev[k]))
        for k in ("numbers",):
            for v in claim.get(k, []) or []:
                if isinstance(v, (int, float)):
                    values.add(float(v))
    return values


THOUSANDS_RE = re.compile(r"^[-+]?\d{1,3}(,\d{3})+(\.\d+)?$")


def _to_number_text(token: str) -> str:
    """'1,471' -> '1471' (thousands); '0,983' -> '0.983' (decimal comma); otherwise unchanged."""
    if THOUSANDS_RE.match(token) and not token.lstrip("+-").startswith("0,"):
        return token.replace(",", "")
    if token.count(",") == 1 and "." not in token:
        return token.replace(",", ".")
    return token


def scan_report(text: str, ledger: dict, ignore_upto: int = 10) -> Report:
    """Flags numbers in a report that match no ledger value. Lines containing 'prism:ignore' are skipped,
    as are fenced code blocks, inline code, HTML tags, URLs, years 1900-2100 and integers up to `ignore_upto`."""
    r = Report("report-scan")
    known = _ledger_numbers(ledger)
    body = FENCE_RE.sub("", text)
    flagged = 0
    for lineno, line in enumerate(body.splitlines(), 1):
        if "prism:ignore" in line:
            continue
        line = MARKUP_RE.sub(" ", line)  # HTML tags, URLs and inline code are not claims
        for m in NUMBER_RE.finditer(line):
            token = m.group(0).replace(" ", "")
            pct = token.endswith("%")
            raw = _to_number_text(token.rstrip("%"))
            try:
                val = float(raw)
            except ValueError:
                continue
            if val.is_integer() and (abs(val) <= ignore_upto or 1900 <= val <= 2100) and not pct:
                continue
            candidates = {val, val / 100.0} if pct else {val}
            if not any(any(abs(c - k) <= 1e-9 + 1e-6 * abs(k) for k in known) for c in candidates):
                flagged += 1
                r.warn("UNLEDGERED_NUMBER", f"{token!r} matches no value in the claim ledger", f"line {lineno}")
    r.data = {"unledgered_numbers": flagged}
    return r
