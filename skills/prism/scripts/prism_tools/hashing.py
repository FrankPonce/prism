# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Dataset and configuration hashing.

What it does: gives a content fingerprint so two people can confirm they used the same bytes.
- Files: SHA-256 of the exact bytes.
- Directories: SHA-256 over a sorted list of "<relative posix path>\\0<file sha256>\\n" lines, so the
  hash changes if any file's content, name or presence changes, and does not depend on OS walk order.
- JSON configs: SHA-256 of a canonical serialisation, so key order and whitespace do not matter but
  any value change does.

Limits (state these when you report a hash):
- A matching hash shows the bytes are identical. It says nothing about whether the data are correct,
  representative, licensed, or free of contamination.
- Hashing does not stop anyone (human or agent) from reading a file. It only lets you detect change.
- Line-ending or encoding conversions (for example a Git autocrlf checkout) change file hashes even when
  the text "looks" the same. Record how the data were checked out.
"""
from __future__ import annotations

import json
import os

from .common import canonical_json_bytes, iter_files, rel_posix, sha256_bytes, sha256_file

ALGORITHM = "sha256"


def hash_directory(root: str, exclude: tuple = (".git",)) -> dict:
    entries = []
    for path in iter_files(root):
        rel = rel_posix(path, root)
        if any(rel == e or rel.startswith(e + "/") for e in exclude):
            continue
        entries.append((rel, sha256_file(path)))
    listing = "".join(f"{rel}\0{digest}\n" for rel, digest in entries).encode("utf-8")
    return {
        "kind": "directory",
        "algorithm": ALGORITHM,
        "sha256": sha256_bytes(listing),
        "files": len(entries),
        "entries": {rel: digest for rel, digest in entries},
    }


def hash_config(path: str) -> dict:
    """Canonical hash for JSON configs; byte hash (with a note) for anything else."""
    with open(path, "rb") as fh:
        raw = fh.read()
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"kind": "file", "algorithm": ALGORITHM, "sha256": sha256_bytes(raw), "canonical": False,
                "note": "not JSON: hashed as raw bytes, so formatting changes alter the hash"}
    return {"kind": "json-config", "algorithm": ALGORITHM, "sha256": sha256_bytes(canonical_json_bytes(obj)),
            "canonical": True}


def hash_path(path: str, config: bool = False) -> dict:
    if os.path.isdir(path):
        return hash_directory(path)
    if config:
        return hash_config(path)
    return {"kind": "file", "algorithm": ALGORITHM, "sha256": sha256_file(path), "bytes": os.path.getsize(path)}
