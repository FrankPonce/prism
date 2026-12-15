#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Regenerate .prism/self-results.json: test counts and ZIP hash, so the self-ledger's numbers are checkable."""
import hashlib, json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"))
res = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_zip  # noqa: E402
z = build_zip.build(os.path.join(ROOT, "dist"))
skills = [d for d in os.listdir(os.path.join(ROOT, "skills")) if os.path.isdir(os.path.join(ROOT, "skills", d))]
out = {"tests": {"run": res.testsRun, "failures": len(res.failures), "errors": len(res.errors)},
       "skills": {"count": len(skills)},
       "zip": {"sha256": hashlib.sha256(open(z, "rb").read()).hexdigest()},
       "python": sys.version.split()[0]}
with open(os.path.join(ROOT, ".prism", "self-results.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(out, fh, indent=2, sort_keys=True); fh.write("\n")
print(json.dumps(out, indent=2))
