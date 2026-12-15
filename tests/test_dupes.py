# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Train/test duplicate detection, with planted leaks and a demonstration of its blind spot."""
import json
import unittest

from helpers import TempDirCase
from prism_tools import dupes


class DupesTests(TempDirCase):
    def _jsonl(self, rel, rows):
        return self.write(rel, "".join(json.dumps(r) + "\n" for r in rows))

    def test_clean_split_passes_but_states_limit(self):
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "move my 3pm to Friday"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "text": "cancel the gym class"}])
        rep = dupes.check(tr, te, field="text")
        self.assertTrue(rep.ok)
        self.assertIn("LIMIT", rep.codes("info"))

    def test_exact_leak_is_caught(self):
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "cancel everything on Friday"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "text": "cancel everything on Friday"},
                                        {"id": "e2", "text": "who coaches the chess club?"}])
        rep = dupes.check(tr, te, field="text", level="exact")
        self.assertIn("TRAIN_TEST_OVERLAP", rep.codes("error"))
        self.assertEqual(rep.data["hits"], [{"test_id": "e1", "train_ids": ["t1"]}])

    def test_whitespace_and_case_variants(self):
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "Cancel  everything on Friday"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "text": "cancel everything on friday "}])
        self.assertTrue(dupes.check(tr, te, field="text", level="exact").ok)
        self.assertTrue(dupes.check(tr, te, field="text", level="whitespace").ok)
        self.assertFalse(dupes.check(tr, te, field="text", level="casefold").ok)

    def test_punctuation_variant_needs_alnum_level(self):
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "cancel everything, on Friday!"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "text": "Cancel everything on Friday"}])
        self.assertTrue(dupes.check(tr, te, field="text", level="casefold").ok)
        self.assertFalse(dupes.check(tr, te, field="text", level="alnum").ok)

    def test_paraphrase_is_invisible_documented_blind_spot(self):
        # This test passes *because* the check is blind: a paraphrase leak is not detected.
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "cancel everything on Friday except the gym class"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "text": "scrap all of Friday apart from the gym session"}])
        self.assertTrue(dupes.check(tr, te, field="text", level="alnum").ok)

    def test_internal_test_duplicates_warned(self):
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "a"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "text": "same item"}, {"id": "e2", "text": "same item"}])
        self.assertIn("TEST_INTERNAL_DUPLICATES", dupes.check(tr, te, field="text").codes("warning"))

    def test_plain_text_and_csv(self):
        tr = self.write("train.txt", "alpha beta\ngamma\n")
        te = self.write("test.txt", "gamma\ndelta\n")
        self.assertFalse(dupes.check(tr, te).ok)
        trc = self.write("train.csv", "id,text\n1,hello world\n")
        tec = self.write("test.csv", "id,text\n9,hello world\n")
        rep = dupes.check(trc, tec, field="text")
        self.assertEqual(rep.data["hits"][0]["test_id"], "9")

    def test_missing_field_raises(self):
        tr = self._jsonl("train.jsonl", [{"id": "t1", "text": "a"}])
        te = self._jsonl("test.jsonl", [{"id": "e1", "prompt": "a"}])
        with self.assertRaises(KeyError):
            dupes.check(tr, te, field="text")


if __name__ == "__main__":
    unittest.main()
