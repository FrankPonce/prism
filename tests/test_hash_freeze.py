# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Hashing and frozen-artifact checks, exercised with deliberately corrupted artifacts."""
import json
import os
import unittest

from helpers import TempDirCase
from prism_tools import freeze, hashing


class HashingTests(TempDirCase):
    def test_config_hash_ignores_key_order_and_whitespace(self):
        a = self.write("a.json", '{"lr": 0.001, "seed": 2}')
        b = self.write("b.json", '{\n  "seed": 2,\n  "lr": 0.001\n}\n')
        self.assertEqual(hashing.hash_config(a)["sha256"], hashing.hash_config(b)["sha256"])

    def test_config_hash_detects_value_change(self):
        a = self.write("a.json", '{"lr": 0.001, "seed": 2}')
        b = self.write("b.json", '{"lr": 0.001, "seed": 3}')
        self.assertNotEqual(hashing.hash_config(a)["sha256"], hashing.hash_config(b)["sha256"])

    def test_non_json_config_falls_back_to_bytes_with_note(self):
        a = self.write("a.yaml", "lr: 0.001\n")
        h = hashing.hash_config(a)
        self.assertFalse(h["canonical"])
        self.assertIn("raw bytes", h["note"])

    def test_directory_hash_detects_rename(self):
        self.write("d/x.txt", "same")
        before = hashing.hash_directory(self.path("d"))["sha256"]
        os.rename(self.path("d", "x.txt"), self.path("d", "y.txt"))
        self.assertNotEqual(before, hashing.hash_directory(self.path("d"))["sha256"])

    def test_line_ending_change_alters_file_hash(self):
        # Documented limit: a CRLF checkout of the same text is a different artifact.
        a = self.write("lf.txt", b"a\nb\n", binary=True)
        b = self.write("crlf.txt", b"a\r\nb\r\n", binary=True)
        self.assertNotEqual(hashing.hash_path(a)["sha256"], hashing.hash_path(b)["sha256"])


class FreezeTests(TempDirCase):
    def _freeze(self):
        self.write("scorer.py", "def score(x):\n    return x\n")
        self.write("data/test.jsonl", '{"id": 1}\n{"id": 2}\n')
        lock = freeze.create_lock(["scorer.py", "data"], self.dir, label="reporting-run")
        freeze.write_lock(lock, self.path("freeze.lock.json"))
        return self.path("freeze.lock.json")

    def test_intact_artifacts_pass(self):
        lock = self._freeze()
        rep = freeze.check_lock(lock, self.dir)
        self.assertTrue(rep.ok, rep.render())

    def test_modified_scorer_is_caught(self):
        lock = self._freeze()
        self.write("scorer.py", "def score(x):\n    return x + 1  # quietly changed after freezing\n")
        rep = freeze.check_lock(lock, self.dir)
        self.assertFalse(rep.ok)
        self.assertIn("MODIFIED", rep.codes("error"))

    def test_file_added_to_frozen_test_dir_is_caught(self):
        lock = self._freeze()
        self.write("data/extra.jsonl", '{"id": 3}\n')
        rep = freeze.check_lock(lock, self.dir)
        self.assertIn("ADDED", rep.codes("error"))

    def test_file_removed_from_frozen_dir_is_caught(self):
        lock = self._freeze()
        os.remove(self.path("data", "test.jsonl"))
        rep = freeze.check_lock(lock, self.dir)
        self.assertIn("MISSING", rep.codes("error"))

    def test_missing_artifact_is_caught(self):
        lock = self._freeze()
        os.remove(self.path("scorer.py"))
        self.assertIn("MISSING", freeze.check_lock(lock, self.dir).codes("error"))

    def test_lock_edited_to_match_tampered_file_is_caught(self):
        # An agent that changes the scorer and rewrites the hash in the lock still trips the lock digest.
        lock_path = self._freeze()
        self.write("scorer.py", "def score(x):\n    return 1.0\n")
        with open(lock_path, encoding="utf-8") as fh:
            lock = json.load(fh)
        lock["artifacts"]["scorer.py"]["sha256"] = hashing.hash_path(self.path("scorer.py"))["sha256"]
        with open(lock_path, "w", encoding="utf-8") as fh:
            json.dump(lock, fh)
        rep = freeze.check_lock(lock_path, self.dir)
        self.assertIn("LOCK_TAMPERED", rep.codes("error"))

    def test_malformed_hash_in_lock_is_caught(self):
        lock_path = self._freeze()
        with open(lock_path, encoding="utf-8") as fh:
            lock = json.load(fh)
        lock["artifacts"]["scorer.py"]["sha256"] = "not-a-hash"
        lock["lock_sha256"] = freeze.lock_digest(lock)
        with open(lock_path, "w", encoding="utf-8") as fh:
            json.dump(lock, fh)
        self.assertIn("BAD_HASH", freeze.check_lock(lock_path, self.dir).codes("error"))

    def test_unreadable_lock(self):
        self.write("broken.json", "{not json")
        self.assertIn("LOCK_UNREADABLE", freeze.check_lock(self.path("broken.json"), self.dir).codes("error"))

    def test_freezing_missing_file_refuses(self):
        with self.assertRaises(FileNotFoundError):
            freeze.create_lock(["nope.txt"], self.dir)


if __name__ == "__main__":
    unittest.main()
