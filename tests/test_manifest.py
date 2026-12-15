# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Experiment manifest creation and validation against broken manifests."""
import copy
import unittest

from helpers import TempDirCase
from prism_tools import manifest


def good(base_hash):
    return {
        "format": "prism-manifest/1",
        "experiment_id": "transfer-3b",
        "title": "Deceptive near-matches in procedure reuse",
        "mode": "rigorous",
        "status": "reported",
        "question": "Does verifying borrowed procedures against the new problem prevent wrong answers?",
        "evidence_level": "development",
        "hypotheses": [{"id": "H1", "statement": "Unverified reuse ships wrong answers",
                        "falsified_if": "unverified reuse ships 0 wrong answers on 400 problems"}],
        "metrics": {"primary": "wrong answers shipped", "secondary": ["mean nodes"]},
        "baselines": ["solve from scratch"],
        "controls": ["surface retrieval"],
        "seeds": {"development": [1], "reporting": [2]},
        "inputs": [{"path": "gen.py", "role": "code", "sha256": base_hash}],
        "code": {"commit": "f18dcf8", "dirty": False},
        "preregistration": {"ref": "prereg.md", "registered_at": "2026-12-14T08:00:00Z"},
        "budget": {"limit": 0, "unit": "USD"},
        "created_at": "2026-12-14T07:00:00Z",
        "frozen_at": "2026-12-14T09:00:00Z",
        "run_at": "2026-12-14T10:00:00Z",
    }


class ManifestTests(TempDirCase):
    def setUp(self):
        super().setUp()
        p = self.write("gen.py", "print('generator')\n")
        self.h = manifest.file_digest(p)

    def test_good_manifest_passes(self):
        rep = manifest.validate(good(self.h), self.dir)
        self.assertTrue(rep.ok, rep.render())

    def test_create_then_validate_flags_placeholders(self):
        m = manifest.create("exp-1", "t", "rigorous", "q?", [("code", "gen.py")], self.dir)
        rep = manifest.validate(m, self.dir)
        self.assertFalse(rep.ok)
        self.assertIn("NOT_FALSIFIABLE", rep.codes("error"))
        self.assertIn("NO_PRIMARY_METRIC", rep.codes("error"))

    def test_lightweight_mode_downgrades_to_warnings(self):
        m = manifest.create("exp-1", "t", "lightweight", "q?", [("code", "gen.py")], self.dir)
        rep = manifest.validate(m, self.dir)
        self.assertTrue(rep.ok, rep.render())
        self.assertIn("NOT_FALSIFIABLE", rep.codes("warning"))

    def test_input_changed_after_recording(self):
        self.write("gen.py", "print('generator, edited')\n")
        self.assertIn("HASH_MISMATCH", manifest.validate(good(self.h), self.dir).codes("error"))

    def test_reporting_seed_reused_from_development(self):
        m = good(self.h)
        m["seeds"] = {"development": [1, 2], "reporting": [2]}
        self.assertIn("SEED_REUSE", manifest.validate(m, self.dir).codes("error"))

    def test_run_before_freeze(self):
        m = good(self.h)
        m["run_at"] = "2026-12-14T08:30:00Z"
        self.assertIn("RUN_BEFORE_FREEZE", manifest.validate(m, self.dir).codes("error"))

    def test_preregistration_after_run(self):
        m = good(self.h)
        m["preregistration"]["registered_at"] = "2026-12-15T00:00:00Z"
        self.assertIn("PREREG_AFTER_RUN", manifest.validate(m, self.dir).codes("error"))

    def test_rigorous_requires_preregistration(self):
        m = good(self.h)
        m["preregistration"] = {"ref": "", "registered_at": ""}
        self.assertIn("NO_PREREGISTRATION", manifest.validate(m, self.dir).codes("error"))

    def test_dirty_tree_at_freeze(self):
        m = good(self.h)
        m["code"]["dirty"] = True
        self.assertIn("DIRTY_TREE", manifest.validate(m, self.dir).codes("error"))

    def test_sealed_input_without_custodian_or_exposed(self):
        m = good(self.h)
        m["inputs"].append({"path": "sealed.jsonl", "role": "sealed", "sha256": "a" * 64,
                            "implementer_access": True})
        codes = manifest.validate(m, self.dir).codes("error")
        self.assertIn("NO_CUSTODIAN", codes)
        self.assertIn("SEALED_EXPOSED", codes)

    def test_malformed_fields(self):
        m = copy.deepcopy(good(self.h))
        m["experiment_id"] = "bad id with spaces"
        m["mode"] = "yolo"
        m["inputs"][0]["sha256"] = "1234"
        m["inputs"].append(dict(m["inputs"][0]))
        codes = manifest.validate(m, self.dir).codes("error")
        for c in ("BAD_ID", "BAD_MODE", "BAD_HASH", "DUPLICATE_INPUT"):
            self.assertIn(c, codes)

    def test_missing_required_field(self):
        m = good(self.h)
        del m["question"]
        self.assertIn("MISSING_FIELD", manifest.validate(m, self.dir).codes("error"))

    def test_retracted_needs_reason(self):
        m = good(self.h)
        m["status"] = "retracted"
        self.assertIn("NO_RETRACTION_REASON", manifest.validate(m, self.dir).codes("error"))


if __name__ == "__main__":
    unittest.main()
