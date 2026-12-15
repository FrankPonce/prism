# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Claim ledger and numeric reproducibility checks with wrong numbers, missing evidence and fake citations.

Numbers echo sanitised historical results (labelled in tutorials/): the PLAN-1 raw-lexicon ablation was
0.464 at the frozen commit and 0.263 at a later HEAD; TRANSFER-3b unverified structural reuse shipped 94
wrong answers out of 400.
"""
import unittest

from helpers import TempDirCase
from prism_tools import ledger, manifest, numcheck

RESULTS = {"plan1": {"raw_lexicon": {"success": 0.4642, "paraphrase": 0.311}},
           "transfer3b": {"structural_unverified": {"wrong": 94, "n": 400}}}


def claim(cid, value, key="plan1.raw_lexicon.success", **extra):
    ev = {"type": "result", "key": key, "value": value}
    ev.update(extra)
    return {"id": cid, "text": "t", "kind": "quantitative", "status": "supported", "evidence_level": "development",
            "evidence": [ev]}


class NumcheckTests(TempDirCase):
    def test_rounded_value_matches(self):
        rep = numcheck.check_claims({"claims": [claim("C1", 0.464, decimals=3)]}, RESULTS)
        self.assertTrue(rep.ok, rep.render())

    def test_drifted_value_is_caught(self):
        # The later-HEAD number reported as if it were the frozen result.
        rep = numcheck.check_claims({"claims": [claim("C1", 0.263, decimals=3)]}, RESULTS)
        self.assertIn("VALUE_MISMATCH", rep.codes("error"))

    def test_wrong_rounding_is_caught(self):
        rep = numcheck.check_claims({"claims": [claim("C1", 0.47, decimals=2)]}, RESULTS)
        self.assertIn("VALUE_MISMATCH", rep.codes("error"))

    def test_percent_scale(self):
        ok = numcheck.check_claims({"claims": [claim("C1", 46.4, decimals=1, scale=100)]}, RESULTS)
        self.assertTrue(ok.ok, ok.render())

    def test_tolerance(self):
        self.assertTrue(numcheck.check_claims({"claims": [claim("C1", 0.46, tolerance=0.005)]}, RESULTS).ok)
        self.assertFalse(numcheck.check_claims({"claims": [claim("C1", 0.45, tolerance=0.005)]}, RESULTS).ok)

    def test_fraction_with_wrong_denominator(self):
        c = claim("C2", 94, key="transfer3b.structural_unverified.wrong",
                  denominator_key="transfer3b.structural_unverified.n", denominator=200)
        self.assertIn("DENOMINATOR_MISMATCH", numcheck.check_claims({"claims": [c]}, RESULTS).codes("error"))

    def test_fraction_correct(self):
        c = claim("C2", 94, key="transfer3b.structural_unverified.wrong",
                  denominator_key="transfer3b.structural_unverified.n", denominator=400)
        self.assertTrue(numcheck.check_claims({"claims": [c]}, RESULTS).ok)

    def test_unknown_key(self):
        rep = numcheck.check_claims({"claims": [claim("C1", 1.0, key="plan1.learned.success")]}, RESULTS)
        self.assertIn("UNKNOWN_RESULT_KEY", rep.codes("error"))

    def test_report_scan_flags_unledgered_numbers(self):
        led = {"claims": [claim("C1", 0.464), claim("C2", 94, key="x", denominator=400)]}
        text = ("The raw ablation reached 0.464. Unverified reuse shipped 94/400 wrong answers.\n"
                "It was also 37.5% faster.\n"
                "```\nignored 123.45 in code\n```\n"
                "Seed 2 was run once in 2026.\n"
                "A figure we never measured: 0.91 <!-- prism:ignore -->\n")
        rep = numcheck.scan_report(text, led)
        flagged = [f.message for f in rep.findings]
        self.assertEqual(len(flagged), 1, flagged)
        self.assertIn("37.5%", flagged[0])

    def test_report_scan_ignores_markup_urls_and_inline_code(self):
        text = ('<img src="a.svg" width="100%">\n![b](https://img.shields.io/badge/x-139%20tests-3776AB)\n'
                'Run `prism.py --max-minutes 90`. Unbacked: 0.77\n')
        rep = numcheck.scan_report(text, {"claims": []})
        self.assertEqual([f.message for f in rep.findings], ["'0.77' matches no value in the claim ledger"])

    def test_report_scan_number_formats(self):
        led = {"claims": [claim("C1", 1471), claim("C2", 0.983)]}
        rep = numcheck.scan_report("1,471 events; cosine 0,983 (decimal comma)", led)
        self.assertEqual(rep.findings, [])


class LedgerTests(TempDirCase):
    def setUp(self):
        super().setUp()
        self.res = self.write_json("results.json", RESULTS)
        self.write_json("refs.json", {"entries": [
            {"key": "wilson1927", "authors": ["E. B. Wilson"], "title": "Probable inference, the law of succession, "
             "and statistical inference", "year": 1927, "venue": "JASA", "verified_by": "F. (read p. 209)"},
            {"key": "ghost2024", "authors": ["A. Nonymous"], "title": "A paper an assistant may have invented",
             "year": 2024},
        ]})
        self.write("notes/interview-07.md", "coded segment\n")
        self.art_hash = manifest.file_digest(self.path("notes/interview-07.md"))

    def base_ledger(self, claims):
        return {"format": "prism-ledger/1", "results": {"path": "results.json",
                "sha256": manifest.file_digest(self.res)}, "bibliography": "refs.json", "claims": claims}

    def test_good_ledger(self):
        claims = [claim("C1", 0.464, decimals=3),
                  {"id": "C2", "text": "Wilson intervals are used for proportions", "kind": "citation",
                   "status": "supported", "evidence_level": "anecdotal",
                   "evidence": [{"type": "citation", "key": "wilson1927", "locator": "p. 209"}]},
                  {"id": "C3", "text": "Participants describe the tool as a 'second reader'", "kind": "qualitative",
                   "status": "partially-supported", "evidence_level": "exploratory",
                   "evidence": [{"type": "artifact", "path": "notes/interview-07.md", "sha256": self.art_hash}]}]
        rep = ledger.validate(self.base_ledger(claims), self.dir)
        self.assertTrue(rep.ok, rep.render())

    def test_supported_without_evidence(self):
        c = {"id": "C1", "text": "PRISM improves research quality", "kind": "quantitative", "status": "supported",
             "evidence_level": "anecdotal", "evidence": []}
        self.assertIn("UNSUPPORTED_CLAIM", ledger.validate(self.base_ledger([c]), self.dir).codes("error"))

    def test_development_evidence_labelled_confirmatory(self):
        c = claim("C1", 0.464, decimals=3)
        c["confirmatory"] = True
        self.assertIn("OVERCLAIM_LEVEL", ledger.validate(self.base_ledger([c]), self.dir).codes("error"))

    def test_fabricated_and_incomplete_citations(self):
        claims = [{"id": "C1", "text": "x", "kind": "citation", "status": "supported", "evidence_level": "anecdotal",
                   "evidence": [{"type": "citation", "key": "smith2023"}]},
                  {"id": "C2", "text": "y", "kind": "citation", "status": "supported", "evidence_level": "anecdotal",
                   "evidence": [{"type": "citation", "key": "ghost2024", "locator": "p. 1"}]}]
        rep = ledger.validate(self.base_ledger(claims), self.dir)
        self.assertIn("UNKNOWN_CITATION", rep.codes("error"))
        self.assertIn("UNLOCATABLE_CITATION", rep.codes("error"))
        self.assertIn("CITATION_NOT_VERIFIED", rep.codes("warning"))
        self.assertIn("LIMIT", rep.codes("info"))

    def test_changed_results_file(self):
        led = self.base_ledger([claim("C1", 0.464, decimals=3)])
        self.write_json("results.json", {"plan1": {"raw_lexicon": {"success": 0.263}}})
        codes = ledger.validate(led, self.dir).codes("error")
        self.assertIn("RESULTS_CHANGED", codes)
        self.assertIn("VALUE_MISMATCH", codes)

    def test_changed_artifact(self):
        c = {"id": "C3", "text": "q", "kind": "qualitative", "status": "supported", "evidence_level": "exploratory",
             "evidence": [{"type": "artifact", "path": "notes/interview-07.md", "sha256": self.art_hash}]}
        self.write("notes/interview-07.md", "recoded after the fact\n")
        self.assertIn("ARTIFACT_CHANGED", ledger.validate(self.base_ledger([c]), self.dir).codes("error"))

    def test_retraction_and_duplicates(self):
        c1 = claim("C1", 0.464, decimals=3)
        c1["status"] = "retracted"
        c2 = claim("C1", 0.464, decimals=3)
        codes = ledger.validate(self.base_ledger([c1, c2]), self.dir).codes("error")
        self.assertIn("NO_RETRACTION_REASON", codes)
        self.assertIn("DUPLICATE_ID", codes)

    def test_quantitative_claim_backed_only_by_observation(self):
        c = {"id": "C9", "text": "94 wrong answers", "kind": "quantitative", "status": "supported",
             "evidence_level": "development", "evidence": [{"type": "observation", "ref": "chat"}]}
        self.assertIn("NUMBER_WITHOUT_RESULT", ledger.validate(self.base_ledger([c]), self.dir).codes("error"))


if __name__ == "__main__":
    unittest.main()
