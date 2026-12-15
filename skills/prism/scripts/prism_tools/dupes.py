# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Exact (and normalised-exact) train/test duplicate detection.

Reads records from .jsonl (optionally one field), .csv (optionally one column) or plain text (one record
per line), and reports test records whose text also occurs in the training set.

Normalisation levels:
- "exact": byte-identical text after stripping the trailing newline.
- "whitespace": also collapses runs of whitespace and trims.
- "casefold": also case-folds and applies Unicode NFKC.
- "alnum": also removes everything except letters and digits (catches punctuation-only edits).

Limits (say these whenever you report "no duplicates"):
- Zero exact duplicates is NOT evidence of no contamination. Paraphrases, translations, templated
  near-copies, shared topics, and test items seen during pre-training are all invisible to this check.
  (Historical example: a benchmark of independently written streams had no exact copies of training
  streams, yet a text-blind position baseline still separated the splits, because the label sequences were templated.)
- It only checks the files you give it. It cannot see what a pre-trained model was trained on.
- Consider an n-gram overlap check and a topic check as well, and above all custody of the test set.
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata

from .common import Report, sha256_bytes

LEVELS = ("exact", "whitespace", "casefold", "alnum")
_WS = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[\W_]+", re.UNICODE)


def normalise(text: str, level: str) -> str:
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    out = text.rstrip("\r\n")
    if level in ("whitespace", "casefold", "alnum"):
        out = _WS.sub(" ", out).strip()
    if level in ("casefold", "alnum"):
        out = unicodedata.normalize("NFKC", out).casefold()
    if level == "alnum":
        out = _NON_ALNUM.sub("", out)
    return out


def read_records(path: str, field: str | None = None) -> list:
    """Returns a list of (record_id, text). record_id is 'line N' unless a JSON 'id' field exists."""
    records = []
    lower = path.lower()
    with open(path, "r", encoding="utf-8", newline="") as fh:
        if lower.endswith(".jsonl"):
            for n, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                obj = json.loads(line)
                if field:
                    if field not in obj:
                        raise KeyError(f"{path} line {n}: field {field!r} missing")
                    value = obj[field]
                    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True)
                else:
                    text = json.dumps(obj, sort_keys=True, ensure_ascii=False)
                rid = str(obj.get("id", f"line {n}")) if isinstance(obj, dict) else f"line {n}"
                records.append((rid, text))
        elif lower.endswith(".csv"):
            reader = csv.DictReader(fh)
            for n, row in enumerate(reader, 2):
                if field:
                    if field not in row:
                        raise KeyError(f"{path}: column {field!r} missing")
                    text = row[field]
                else:
                    text = ",".join(row[k] or "" for k in reader.fieldnames or [])
                records.append((row.get("id") or f"row {n}", text))
        else:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    records.append((f"line {n}", line))
    return records


def find_duplicates(train: list, test: list, level: str = "exact", min_chars: int = 1) -> dict:
    index = {}
    for rid, text in train:
        key = normalise(text, level)
        if len(key) >= min_chars:
            index.setdefault(sha256_bytes(key.encode("utf-8")), []).append(rid)
    hits, internal = [], {}
    for rid, text in test:
        key = normalise(text, level)
        if len(key) < min_chars:
            continue
        digest = sha256_bytes(key.encode("utf-8"))
        internal.setdefault(digest, []).append(rid)
        if digest in index:
            hits.append({"test_id": rid, "train_ids": index[digest]})
    repeated = [ids for ids in internal.values() if len(ids) > 1]
    return {"level": level, "train_records": len(train), "test_records": len(test),
            "overlapping_test_records": len(hits), "hits": hits, "test_internal_duplicates": repeated}


def check(train_path: str, test_path: str, field: str | None = None, level: str = "whitespace",
          min_chars: int = 1) -> Report:
    r = Report("dupes")
    result = find_duplicates(read_records(train_path, field), read_records(test_path, field), level, min_chars)
    r.data = result
    if result["hits"]:
        r.error("TRAIN_TEST_OVERLAP",
                f"{result['overlapping_test_records']}/{result['test_records']} test records also occur in training "
                f"(level={level})")
    if result["test_internal_duplicates"]:
        r.warn("TEST_INTERNAL_DUPLICATES", f"{len(result['test_internal_duplicates'])} duplicate groups inside the "
               "test set inflate its effective size")
    r.info("LIMIT", "no exact overlap is not proof of no contamination: paraphrases, templates and "
           "pre-training exposure are invisible to this check")
    return r
