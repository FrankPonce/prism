#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Build a deterministic ZIP of the PRISM skill suite: dist/prism-skills-v<version>.zip.

Contents: the ten skill folders (without evals/ and caches), each with its own copy of LICENSE
(Apache-2.0, unmodified) and NOTICE so a single installed skill still carries the licence; the platform
adapters under `_platforms/` (also with LICENSE and NOTICE); and LICENSE, NOTICE, README, PROVENANCE,
LICENSE-DECISION, CITATION and COMPETITIVE-ANALYSIS under `_prism/`. Timestamps and ordering are fixed,
so the same tree always produces the same bytes and SHA-256 (printed at the end).
Extracting into a skills directory puts each skill folder at the top level, as hosts expect.
"""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "prism", "scripts"))
from prism_tools import __version__  # noqa: E402

FIXED_TIME = (2026, 12, 15, 0, 0, 0)
SKIP_DIRS = {"evals", "__pycache__", ".pytest_cache"}
SKIP_EXT = (".pyc",)
LEGAL = ["LICENSE", "NOTICE"]
EXTRA = ["LICENSE", "NOTICE", "README.md", "assets/banner.svg", "assets/logo.svg", "assets/research-cycle.svg",
         "assets/evidence-levels.svg", "PROVENANCE.md", "LICENSE-DECISION.md", "CITATION.cff", "COMPETITIVE-ANALYSIS.md"]


def entries():
    out = []
    skills = os.path.join(ROOT, "skills")
    for name in sorted(os.listdir(skills)):
        base = os.path.join(skills, name)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for f in sorted(filenames):
                if f.endswith(SKIP_EXT):
                    continue
                full = os.path.join(dirpath, f)
                out.append((full, os.path.relpath(full, skills).replace(os.sep, "/")))
        for f in LEGAL:
            out.append((os.path.join(ROOT, f), f"{name}/{f}"))
    plat = os.path.join(ROOT, "platforms")
    for dirpath, dirnames, filenames in os.walk(plat):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for f in sorted(filenames):
            full = os.path.join(dirpath, f)
            out.append((full, "_platforms/" + os.path.relpath(full, plat).replace(os.sep, "/")))
    for f in LEGAL:
        out.append((os.path.join(ROOT, f), f"_platforms/{f}"))
    for f in EXTRA:
        out.append((os.path.join(ROOT, f), "_prism/" + f))
    return sorted(out, key=lambda x: x[1])


def build(dest_dir: str) -> str:
    os.makedirs(dest_dir, exist_ok=True)
    path = os.path.join(dest_dir, f"prism-skills-v{__version__}.zip")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for full, arc in entries():
            with open(full, "rb") as fh:
                data = fh.read()
            if not arc.endswith((".zip", ".png", ".pdf")):
                data = data.replace(b"\r\n", b"\n")  # identical bytes on Windows and POSIX checkouts
            info = zipfile.ZipInfo(arc, date_time=FIXED_TIME)
            info.external_attr = (0o755 if arc.endswith((".py", ".sh")) else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return path


if __name__ == "__main__":
    out = build(os.path.join(ROOT, "dist"))
    with open(out, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    with zipfile.ZipFile(out) as z:
        n = len(z.namelist())
    print(f"{out}\nfiles: {n}\nsha256: {digest}")
