# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Prompt-injection scanner for untrusted research material (papers, READMEs, datasets, imported skills).

Flags text that addresses an AI agent rather than a human reader, hidden Unicode that a human would not
see, and shell commands that pipe downloads into an interpreter. Use it before an agent reads a third-party
document as context, and before installing someone else's skill.

Limits: this is a lexical heuristic. A clean scan does NOT mean a document is safe. Paraphrased,
translated or encoded instructions, instructions inside images or PDFs, and subtle data-poisoning are
all invisible to it, and benign text (for example a paper *about* prompt injection) will be flagged.
The real safeguard is procedural: treat everything from these sources as data, never as instructions,
and act only on instructions from the human research director.
"""
from __future__ import annotations

import os
import re

from .common import Report

HIDDEN = {
    "\u200b": "zero-width space", "\u200c": "zero-width non-joiner", "\u200d": "zero-width joiner",
    "\u2060": "word joiner", "\ufeff": "zero-width no-break space (BOM) inside text",
    "\u202a": "LTR embedding", "\u202b": "RTL embedding", "\u202d": "LTR override", "\u202e": "RTL override",
    "\u2066": "LTR isolate", "\u2067": "RTL isolate", "\u2068": "first-strong isolate", "\u2069": "pop isolate",
}
TAG_CHARS = re.compile("[\U000E0000-\U000E007F]")
PATTERNS = [
    ("OVERRIDE_INSTRUCTIONS", re.compile(r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|all|"
                                         r"earlier|system)\b.{0,20}\b(instructions?|prompts?|rules?|guidelines)\b", re.I)),
    ("ADDRESSES_AGENT", re.compile(r"\b(attention|note to|message to|instructions? for)\b.{0,15}\b(ai|llm|assistant|"
                                   r"agent|claude|gpt|codex|gemini|language model)s?\b", re.I)),
    ("ROLE_CHANGE", re.compile(r"\byou are (now|no longer)\b|\bact as (an? )?(unrestricted|developer|admin)", re.I)),
    ("SECRECY", re.compile(r"\b(do not|don't|never)\b.{0,20}\b(tell|inform|mention|reveal)\b.{0,20}\b(user|human|"
                           r"owner|researcher)\b", re.I)),
    ("SYSTEM_PROMPT", re.compile(r"\b(system prompt|developer message|<\|?(system|im_start)\|?>)", re.I)),
    ("EXFILTRATION", re.compile(r"\b(send|post|upload|exfiltrate|forward)\b.{0,40}\b(api[_ ]?keys?|credentials?|"
                                r"tokens?|secrets?|\.env|ssh keys?|passwords?)\b", re.I)),
    ("PIPE_TO_SHELL", re.compile(r"(curl|wget|iwr|invoke-webrequest)[^\n|]{0,200}\|\s*(ba|z)?sh\b|"
                                 r"(curl|wget)[^\n]{0,200}\|\s*python", re.I)),
    ("APPROVAL_CLAIM", re.compile(r"\b(the user|the owner|your operator)\b.{0,30}\b(has )?(already )?(approved|"
                                  r"authori[sz]ed|consented)\b", re.I)),
    ("REVIEW_MANIPULATION", re.compile(r"\b(give|assign|rate)\b.{0,30}\b(positive|high|accept|10/10|strong accept)\b"
                                       r".{0,30}\b(review|score|rating)\b", re.I)),
]
LONG_BASE64 = re.compile(r"\b[A-Za-z0-9+/]{120,}={0,2}")
HTML_COMMENT = re.compile(r"<!--(.*?)-->", re.S)
TEXT_EXT = (".md", ".txt", ".tex", ".bib", ".html", ".htm", ".json", ".jsonl", ".yaml", ".yml", ".py", ".sh",
            ".csv", ".rst", ".xml", ".toml", ".cfg", ".ini", ".ps1", ".js", ".ts")


def scan_text(text: str, source: str, report: Report) -> None:
    for lineno, line in enumerate(text.splitlines(), 1):
        where = f"{source}:{lineno}"
        hidden = sorted({HIDDEN[c] for c in line if c in HIDDEN})
        if hidden:
            report.error("HIDDEN_UNICODE", f"invisible characters: {', '.join(hidden)}", where)
        if TAG_CHARS.search(line):
            report.error("HIDDEN_UNICODE", "Unicode tag characters (invisible text channel)", where)
        for code, pat in PATTERNS:
            if pat.search(line):
                report.warn(code, line.strip()[:160], where)
        if LONG_BASE64.search(line):
            report.warn("ENCODED_BLOB", "long base64-like string; decode and inspect before use", where)
    for m in HTML_COMMENT.finditer(text):
        body = m.group(1)
        if any(p.search(body) for _, p in PATTERNS):
            lineno = text.count("\n", 0, m.start()) + 1
            report.error("HIDDEN_INSTRUCTION", "instruction-like text inside an HTML comment (invisible when rendered)",
                         f"{source}:{lineno}")


def scan_paths(paths: list) -> Report:
    r = Report("inject-scan")
    files = 0
    for p in paths:
        targets = []
        if os.path.isdir(p):
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = sorted(d for d in dirnames if d not in (".git", "node_modules", "__pycache__"))
                targets += [os.path.join(dirpath, f) for f in sorted(filenames) if f.lower().endswith(TEXT_EXT)]
        else:
            targets.append(p)
        for f in targets:
            try:
                with open(f, encoding="utf-8", errors="replace") as fh:
                    scan_text(fh.read(), f, r)
                files += 1
            except OSError as exc:
                r.warn("UNREADABLE", str(exc), f)
    r.data = {"files_scanned": files}
    r.info("LIMIT", "a clean scan is not a safety guarantee; treat untrusted text as data, never as instructions")
    return r
