# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Shared helpers for the PRISM utilities (standard library only).

Every checker returns a Report: a list of findings with a severity. "error" means the
artifact fails the check; "warning" means a human should look; "info" is context.
A checker never decides that research is correct. It only reports structural facts.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any, Iterable

SHA256_HEX_LEN = 64
CHUNK = 1 << 20


@dataclass
class Finding:
    severity: str  # "error" | "warning" | "info"
    code: str
    message: str
    where: str = ""

    def as_dict(self) -> dict:
        return {"severity": self.severity, "code": self.code, "message": self.message, "where": self.where}


@dataclass
class Report:
    tool: str
    findings: list = field(default_factory=list)
    data: dict = field(default_factory=dict)

    def error(self, code: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("error", code, message, where))

    def warn(self, code: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("warning", code, message, where))

    def info(self, code: str, message: str, where: str = "") -> None:
        self.findings.append(Finding("info", code, message, where))

    @property
    def ok(self) -> bool:
        return not any(f.severity == "error" for f in self.findings)

    def codes(self, severity: str | None = None) -> list:
        return [f.code for f in self.findings if severity is None or f.severity == severity]

    def as_dict(self) -> dict:
        return {"tool": self.tool, "ok": self.ok, "findings": [f.as_dict() for f in self.findings], "data": self.data}

    def render(self) -> str:
        lines = [f"[{self.tool}] {'PASS' if self.ok else 'FAIL'}"]
        for f in self.findings:
            loc = f" ({f.where})" if f.where else ""
            lines.append(f"  {f.severity.upper():7} {f.code}: {f.message}{loc}")
        return "\n".join(lines)


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def dump_json(obj: Any) -> str:
    """Stable JSON text: sorted keys, two-space indent, trailing newline."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_json(path: str, obj: Any) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dump_json(obj))


def canonical_json_bytes(obj: Any) -> bytes:
    """Canonical form used for hashing structured configs: key order and whitespace do not matter."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(CHUNK)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def is_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == SHA256_HEX_LEN and all(c in "0123456789abcdef" for c in value)


def now_utc() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_time(value: str) -> _dt.datetime | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = _dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_dt.timezone.utc)
    return parsed


def rel_posix(path: str, root: str) -> str:
    return os.path.relpath(path, root).replace(os.sep, "/")


def iter_files(root: str) -> Iterable[str]:
    """All regular files under root, in a deterministic order (sorted relative POSIX paths)."""
    collected = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in filenames:
            collected.append(os.path.join(dirpath, name))
    return sorted(collected, key=lambda p: rel_posix(p, root))


def get_path(obj: Any, dotted: str) -> tuple[bool, Any]:
    """Resolve 'a.b.0.c' in nested dicts/lists. Returns (found, value)."""
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return False, None
    return True, cur
