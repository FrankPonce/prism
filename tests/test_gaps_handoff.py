# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Gap registry guard-rails (budgets, approvals, sealed data, stalls) and handoff generation."""
import copy
import os
import subprocess
import unittest

from helpers import TempDirCase
from prism_tools import gaps, handoff


def registry():
    return {
        "format": "prism-gaps/1",
        "mode": "rigorous",
        "project": "synthetic example",
        "budget": {"max_cycles": 4, "max_cycles_per_gap": 3, "max_cost": 10, "stall_cycles": 2,
                   "process_review_every": 3},
        "sealed_sets": ["GEN-1"],
        "gaps": [{
            "id": "G1",
            "limitation": "unseen exclusion markers are silently dropped from parsed requests",
            "evidence": ["BABEL-0 README: 6/6 wrong on unseen exclusion markers"],
            "severity": "high", "uncertainty": "medium", "status": "investigating",
            "root_cause": {"type": "architectural", "hypothesis": "lexicon has no compositional polarity"},
            "attempts": [{"cycle": 1, "summary": "ground unknown spans with encoder cosine similarity"}],
            "literature": [{"ref": "negation-probing-2023", "discipline": "NLP", "stance": "negative"}],
            "candidates": [{"method": "span tagger plus verifier head", "assessment": {
                "relevance": 3, "evidence_strength": 2, "constraint_fit": 3, "overlap": "partial",
                "benefits_and_failure_modes": "catches polarity; may overfit implementer wording",
                "min_experiment_cost": "1 day CPU, 0 USD"}}],
            "proposed_experiments": [{"id": "P1", "level": "experimental",
                                      "design": "train span tagger on development set, test on minimal pairs",
                                      "falsified_if": "tagger misses more than 1 of 6 exclusion pairs",
                                      "uses_data": [{"set": "babel-dev", "purpose": "develop"},
                                                    {"set": "GEN-1", "purpose": "confirm"}]}],
        }],
        "cycles": [{"n": 1, "date": "2026-12-15T10:00:00Z", "gaps_touched": ["G1"], "level": "experimental",
                    "cost": 0, "implementer": "claude", "audited_by": "astra", "decision": "continue",
                    "severity_after": {"G1": "high"}}],
        "process_reviews": [{"cycle": 1, "literature_coverage": "NLP only so far"}],
    }


class GapTests(unittest.TestCase):
    def test_good_registry(self):
        rep = gaps.validate(registry())
        self.assertTrue(rep.ok, rep.render())
        self.assertEqual(gaps.next_step(registry())["decision"], "continue")

    def test_tuning_on_sealed_set(self):
        r = registry()
        r["gaps"][0]["proposed_experiments"][0]["uses_data"].append({"set": "GEN-1", "purpose": "tune"})
        self.assertIn("SEALED_TUNING", gaps.validate(r).codes("error"))
        self.assertEqual(gaps.next_step(r)["decision"], "escalate")

    def test_second_confirmation_on_same_sealed_version(self):
        r = registry()
        p2 = copy.deepcopy(r["gaps"][0]["proposed_experiments"][0])
        p2.update({"id": "P2", "design": "rule based exclusion detector evaluated against held out pairs",
                   "uses_data": [{"set": "GEN-1", "purpose": "confirm"}]})
        r["gaps"][0]["proposed_experiments"].append(p2)
        self.assertIn("SEALED_REUSE", gaps.validate(r).codes("error"))

    def test_strategic_change_needs_human(self):
        r = registry()
        r["gaps"][0]["proposed_experiments"].append({
            "id": "P3", "level": "strategic", "design": "drop the symbolic parser and use a small LM",
            "falsified_if": "LM wrong-action rate above parser", "approval": {"by": "Claude"}})
        self.assertIn("STRATEGIC_WITHOUT_APPROVAL", gaps.validate(r).codes("error"))
        r["gaps"][0]["proposed_experiments"][-1]["approval"] = {"by": "Frank", "date": "2026-12-15"}
        self.assertNotIn("STRATEGIC_WITHOUT_APPROVAL", gaps.validate(r).codes("error"))

    def test_budget_exhausted(self):
        r = registry()
        r["cycles"] = [dict(r["cycles"][0], n=i) for i in range(1, 6)]
        self.assertIn("BUDGET_EXHAUSTED", gaps.validate(r).codes("error"))
        self.assertEqual(gaps.next_step(r)["decision"], "escalate")

    def test_cost_exceeded_and_unaudited_and_self_audit(self):
        r = registry()
        r["cycles"].append({"n": 2, "date": "2026-12-15T12:00:00Z", "gaps_touched": ["G1"], "level": "experimental",
                            "cost": 25, "implementer": "claude", "decision": "continue"})
        r["cycles"].append({"n": 3, "date": "2026-12-15T13:00:00Z", "gaps_touched": [], "level": "experimental",
                            "cost": 0, "implementer": "claude", "audited_by": "claude", "decision": "keep going"})
        rep = gaps.validate(r)
        for c in ("COST_EXCEEDED", "UNAUDITED_CYCLE", "BAD_DECISION"):
            self.assertIn(c, rep.codes("error"))
        self.assertIn("SELF_AUDIT", rep.codes("warning"))

    def test_stall_triggers_redirect_or_escalate(self):
        r = registry()
        for n in (2, 3):
            r["cycles"].append({"n": n, "date": f"2026-12-15T1{n}:00:00Z", "gaps_touched": ["G1"],
                                "level": "experimental", "cost": 0, "implementer": "claude", "audited_by": "astra",
                                "decision": "continue", "severity_after": {"G1": "high"}})
        rep = gaps.validate(r)
        self.assertIn("STALLED", rep.codes("warning"))
        self.assertEqual(gaps.next_step(r)["decision"], "escalate")
        r["gaps"].append({"id": "G2", "limitation": "paraphrase set is implementer written",
                          "evidence": ["README"], "severity": "medium", "uncertainty": "high", "status": "open",
                          "root_cause": {"type": "measurement"}})
        step = gaps.next_step(r)
        self.assertEqual(step["decision"], "redirect")
        self.assertEqual(step["focus"], "G2")

    def test_duplicate_investigation_detected(self):
        r = registry()
        r["gaps"][0]["proposed_experiments"][0]["design"] = "ground unknown spans with encoder cosine similarity"
        self.assertIn("DUPLICATE_INVESTIGATION", gaps.validate(r).codes("warning"))

    def test_missing_evidence_assessment_and_one_sided_literature(self):
        r = registry()
        g = r["gaps"][0]
        g["evidence"] = []
        g["literature"] = [{"ref": "x", "discipline": "NLP", "stance": "supports"}]
        del g["candidates"][0]["assessment"]["min_experiment_cost"]
        rep = gaps.validate(r)
        self.assertIn("NO_EVIDENCE", rep.codes("error"))
        self.assertIn("MISSING_ASSESSMENT", rep.codes("error"))
        self.assertIn("ONE_SIDED_LITERATURE", rep.codes("warning"))

    def test_process_review_due(self):
        r = registry()
        r["process_reviews"] = []
        r["cycles"] += [dict(r["cycles"][0], n=n) for n in (2, 3)]
        self.assertIn("PROCESS_REVIEW_DUE", gaps.validate(r).codes("warning"))

    def test_all_closed_terminates(self):
        r = registry()
        r["gaps"][0]["status"] = "accepted-limitation"
        r["gaps"][0]["resolution"] = "documented as a known limitation; out of scope for v1"
        self.assertEqual(gaps.next_step(r)["decision"], "terminate")

    def test_search_queries_are_gap_conditioned(self):
        qs = gaps.search_queries(registry()["gaps"][0], ["linguistics", "clinical NLP"])
        self.assertTrue(any("negative result" in q for q in qs))
        self.assertTrue(any("linguistics" in q for q in qs))
        self.assertTrue(any("span tagger plus verifier head limitations" in q for q in qs))
        self.assertEqual(len(qs), len(set(qs)))


class HandoffTests(TempDirCase):
    def state(self):
        return {"project": "synthetic", "where_to_work": "branch main", "read_first": ["README.md"],
                "current_direction": "finish v0.1", "next_steps": ["run tests"],
                "owner_actions": ["choose a licence"], "artifacts": {"gaps": "gaps.json"}}

    def test_generates_resume_here_with_commit_and_gaps(self):
        subprocess.run(["git", "init", "-q", self.dir], check=True)
        self.write_json("gaps.json", registry())
        text = handoff.generate(self.state(), self.dir)
        self.assertIn("RESUME HERE", text)
        self.assertIn("**Commit:**", text)
        self.assertIn("G1 [high/medium uncertainty", text)
        self.assertIn("Registry recommendation: **continue**", text)

    def test_missing_fields_refused(self):
        with self.assertRaises(handoff.HandoffRefused):
            handoff.generate({"project": "x"}, self.dir)

    def test_email_or_key_refused(self):
        s = self.state()
        s["lessons"] = ["contact someone at person@example.org"]
        with self.assertRaises(handoff.HandoffRefused):
            handoff.generate(s, self.dir)
        s["lessons"] = ["token sk-abcdefghijklmnopqrstuvwxyz123456"]
        with self.assertRaises(handoff.HandoffRefused):
            handoff.generate(s, self.dir)


if __name__ == "__main__":
    unittest.main()
