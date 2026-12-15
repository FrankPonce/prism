# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Static tests of the skill suite: Agent Skills spec conformance, progressive-disclosure budgets, link
integrity, templates, the historical example, and a deterministic *proxy* for activation.

The activation tests here are lexical proxies only. Real activation, missed-activation and
instruction-following tests need model runs (`evals/` cases and `evaluation/activation/trigger-queries.json`),
which cost inference and were not run for v0.1.
"""
import glob
import json
import os
import re
import unittest

from helpers import ROOT
from prism_tools import gaps, inject_scan

SKILLS = os.path.join(ROOT, "skills")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\]\(([^)#\s]+)(#[^)]*)?\)")
STOP = set("a an and or the of to in on for with is are be by at as it that this from use when user any your you "
           "can into than then via - part prism suite invoke directly also".split())


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def frontmatter(path):
    text = read(path)
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise AssertionError(f"{path}: no YAML frontmatter")
    meta, current = {}, None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        if line.startswith("  ") and current:
            k, _, v = line.strip().partition(":")
            meta.setdefault(current, {})[k.strip()] = v.strip()
        else:
            k, _, v = line.partition(":")
            current = k.strip()
            meta[current] = v.strip() if v.strip() else {}
    return meta, m.group(2)


def toks(text):
    return {t for t in re.findall(r"[a-z]+", text.lower()) if t not in STOP and len(t) > 2}


class SpecConformance(unittest.TestCase):
    def skill_dirs(self):
        return sorted(d for d in glob.glob(os.path.join(SKILLS, "*")) if os.path.isdir(d))

    def test_suite_has_core_and_specialists(self):
        names = [os.path.basename(d) for d in self.skill_dirs()]
        for n in ("prism", "prism-plan", "prism-literature", "prism-analysis", "prism-audit", "prism-reproduce",
                  "prism-recursive", "prism-mentor", "prism-guardian", "prism-report"):
            self.assertIn(n, names)

    def test_frontmatter_follows_agent_skills_spec(self):
        for d in self.skill_dirs():
            meta, body = frontmatter(os.path.join(d, "SKILL.md"))
            name = meta.get("name")
            self.assertEqual(name, os.path.basename(d), f"{d}: name must match directory")
            self.assertTrue(NAME_RE.match(name) and len(name) <= 64, name)
            self.assertTrue(0 < len(meta.get("description", "")) <= 1024, f"{name}: description length")
            if "compatibility" in meta:
                self.assertLessEqual(len(meta["compatibility"]), 500)
            for k, v in (meta.get("metadata") or {}).items():
                self.assertTrue(v.startswith('"') or not v.replace(".", "").isdigit(),
                                f"{name}: metadata.{k} must be a string")
            allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
            self.assertFalse(set(meta) - allowed, f"{name}: non-standard keys {set(meta) - allowed}")

    def test_progressive_disclosure_budgets(self):
        for d in self.skill_dirs():
            meta, body = frontmatter(os.path.join(d, "SKILL.md"))
            lines = body.count("\n")
            words = len(body.split())
            self.assertLess(lines, 500, f"{d}: SKILL.md body over 500 lines")
            self.assertLess(words * 1.4, 5000, f"{d}: SKILL.md body likely over 5000 tokens ({words} words)")

    def test_all_relative_links_resolve(self):
        for md in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
            if "-workspace" in md or os.sep + "evals" + os.sep in md:
                continue
            text = read(md)
            for m in LINK_RE.finditer(text):
                target = m.group(1)
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                full = os.path.normpath(os.path.join(os.path.dirname(md), target))
                self.assertTrue(os.path.exists(full), f"{md}: broken link {target}")

    def test_specialists_reference_core_utilities_that_exist(self):
        cli = os.path.join(SKILLS, "prism", "scripts", "prism.py")
        self.assertTrue(os.path.exists(cli))
        for d in self.skill_dirs():
            if os.path.basename(d) == "prism":
                continue
            body = read(os.path.join(d, "SKILL.md"))
            self.assertIn("../prism/", body, f"{d} should point at the core utilities")

    def test_skill_text_has_no_injection_or_hidden_text(self):
        paths = [d for d in self.skill_dirs()]
        rep = inject_scan.Report("x")
        for d in paths:
            for f in glob.glob(os.path.join(d, "**", "*"), recursive=True):
                if os.path.isfile(f) and os.sep + "evals" + os.sep not in f and f.endswith((".md", ".py", ".json")):
                    inject_scan.scan_text(read(f), f, rep)
        self.assertEqual(rep.codes("error"), [], rep.render())

    def test_templates_parse_and_historical_example_validates(self):
        for f in glob.glob(os.path.join(SKILLS, "prism", "assets", "templates", "*.json")):
            json.loads(read(f))
        reg = json.loads(read(os.path.join(ROOT, "examples", "rei-ii-gap-registry.json")))
        self.assertTrue(gaps.validate(reg).ok)
        self.assertIn("HISTORICAL", reg["project"])

    def test_eval_cases_follow_case_layout(self):
        for case in glob.glob(os.path.join(SKILLS, "prism", "evals", "*")):
            if not os.path.isdir(case):
                continue
            name = os.path.basename(case)
            self.assertTrue(os.path.exists(os.path.join(case, "prompt.md")), name)
            y = open(os.path.join(case, "case.yaml"), encoding="utf-8").read()
            self.assertIn(f"name: {name}", y)
            self.assertIn('schema_version: "1.1"', y)
            self.assertTrue(glob.glob(os.path.join(case, "graders", "*.md")), name)


class ActivationProxy(unittest.TestCase):
    """Lexical proxy: each should-trigger query must share at least two content words with its target skill's
    description, and the descriptions of different specialists must not be near-duplicates (which would invite
    activating the wrong one)."""

    def setUp(self):
        self.desc = {}
        for d in glob.glob(os.path.join(SKILLS, "*")):
            if os.path.isdir(d):
                self.desc[os.path.basename(d)] = frontmatter(os.path.join(d, "SKILL.md"))[0]["description"]
        self.queries = json.loads(read(os.path.join(ROOT, "evaluation", "activation", "trigger-queries.json")))

    def test_balanced_query_set(self):
        pos = [q for q in self.queries if q["should_trigger"]]
        neg = [q for q in self.queries if not q["should_trigger"]]
        self.assertGreaterEqual(len(pos), 8)
        self.assertGreaterEqual(len(neg), 8)
        self.assertTrue({q["skill"] for q in pos} >= set(self.desc))

    def test_targets_share_vocabulary_with_queries(self):
        for q in self.queries:
            if q["should_trigger"]:
                overlap = toks(q["query"]) & toks(self.desc[q["skill"]])
                self.assertGreaterEqual(len(overlap), 2, f"{q['skill']} vs {q['query']!r}: {overlap}")

    def test_specialist_descriptions_are_distinct(self):
        names = [n for n in self.desc if n != "prism"]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                ta, tb = toks(self.desc[a]), toks(self.desc[b])
                j = len(ta & tb) / len(ta | tb)
                self.assertLess(j, 0.35, f"{a} and {b} descriptions overlap {j:.2f}")


if __name__ == "__main__":
    unittest.main()


class ZipBuild(unittest.TestCase):
    def test_zip_is_deterministic_and_complete(self):
        import hashlib
        import importlib.util
        import tempfile
        import zipfile
        spec = importlib.util.spec_from_file_location("build_zip", os.path.join(ROOT, "tools", "build_zip.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            pa, pb = mod.build(a), mod.build(b)
            with open(pa, "rb") as fa, open(pb, "rb") as fb:
                self.assertEqual(hashlib.sha256(fa.read()).hexdigest(), hashlib.sha256(fb.read()).hexdigest())
            with zipfile.ZipFile(pa) as z:
                names = z.namelist()
        skills = [d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d))]
        for s in skills:
            self.assertIn(f"{s}/SKILL.md", names)
        self.assertFalse([n for n in names if "/evals/" in n or n.endswith(".pyc")])
        self.assertIn("prism/scripts/prism.py", names)


class Media(unittest.TestCase):
    def test_media_regenerates_identically_and_is_valid_svg(self):
        import importlib.util
        import xml.dom.minidom
        spec = importlib.util.spec_from_file_location("make_media", os.path.join(ROOT, "assets", "make_media.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for name, fn in (("banner.svg", mod.banner), ("logo.svg", mod.logo), ("research-cycle.svg", mod.cycle),
                         ("evidence-levels.svg", mod.evidence)):
            text = fn()
            xml.dom.minidom.parseString(text)
            self.assertEqual(text, read(os.path.join(ROOT, "assets", name)), f"{name} is stale: run make_media.py")
            self.assertNotIn("<script", text)
