# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Licensing is checked mechanically: the official text unmodified, notices present, SPDX headers on every
Python file, licence fields in skill metadata, standard-library-only imports, and LICENSE/NOTICE inside
every skill folder of the distributable ZIP."""
import ast
import glob
import hashlib
import importlib.util
import os
import re
import sys
import tempfile
import unittest
import zipfile

from helpers import ROOT

OFFICIAL_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
LOCAL_MODULES = {"prism_tools", "helpers", "build_zip"}


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class LicensingTests(unittest.TestCase):
    def test_license_is_official_unmodified_apache_2(self):
        with open(os.path.join(ROOT, "LICENSE"), "rb") as fh:
            data = fh.read().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(data).hexdigest(), OFFICIAL_SHA256)

    def test_notice_present(self):
        text = read(os.path.join(ROOT, "NOTICE"))
        self.assertIn("Copyright 2026", text)
        self.assertIn("Apache License, Version 2.0", text)

    def test_every_python_file_has_spdx_header(self):
        for f in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
            head = "".join(read(f).splitlines(True)[:3])
            self.assertIn("SPDX-License-Identifier: Apache-2.0", head, f)

    def test_metadata_declares_apache(self):
        for f in glob.glob(os.path.join(ROOT, "skills", "*", "SKILL.md")):
            self.assertRegex(read(f), r"(?m)^license: Apache-2\.0", f)
        self.assertRegex(read(os.path.join(ROOT, "CITATION.cff")), r"(?m)^license: Apache-2\.0$")
        self.assertIn("Apache License 2.0", read(os.path.join(ROOT, "README.md")))

    def test_only_standard_library_dependencies(self):
        if not hasattr(sys, "stdlib_module_names"):
            self.skipTest("needs Python 3.10+ for sys.stdlib_module_names")
        for f in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
            for node in ast.walk(ast.parse(read(f))):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module.split(".")[0]]
                for n in names:
                    self.assertTrue(n in sys.stdlib_module_names or n in LOCAL_MODULES or n.startswith("test_"),
                                    f"{f}: non-stdlib import {n}")

    def test_zip_carries_license_and_notice_in_every_skill(self):
        spec = importlib.util.spec_from_file_location("build_zip", os.path.join(ROOT, "tools", "build_zip.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(mod.build(d)) as z:
                names = set(z.namelist())
                lic = z.read("prism/LICENSE")
        self.assertEqual(hashlib.sha256(lic).hexdigest(), OFFICIAL_SHA256)
        tops = {n.split("/")[0] for n in names}
        for top in tops:
            self.assertIn(f"{top}/LICENSE", names, top)
            self.assertIn(f"{top}/NOTICE", names, top)


if __name__ == "__main__":
    unittest.main()
