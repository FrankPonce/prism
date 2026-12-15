# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Cost tracking: over-cap spend, self-approval, overruns and malformed rows."""
import unittest

from helpers import TempDirCase
from prism_tools import cost

BUDGET = {"currency": "USD", "cap": 50.0, "warn_fraction": 0.8, "require_approval_above": 0}


class CostTests(TempDirCase):
    def test_free_local_work_needs_no_approval(self):
        led = self.path("cost.csv")
        cost.add_entry(led, BUDGET, "smoke-1", "local-cpu", 0.2, "cpu-hours", 0.0)
        rep = cost.summarize(cost.read_ledger(led), BUDGET)
        self.assertTrue(rep.ok, rep.render())
        self.assertEqual(rep.data["total"], 0.0)

    def test_paid_run_without_human_approver_refused(self):
        with self.assertRaises(cost.BudgetRefused):
            cost.add_entry(self.path("c.csv"), BUDGET, "gpu-1", "gpu", 1.5, "hours", 4.10)

    def test_agent_cannot_approve_spend(self):
        with self.assertRaises(cost.BudgetRefused):
            cost.add_entry(self.path("c.csv"), BUDGET, "gpu-1", "gpu", 1.5, "hours", 4.10, approved_by="Claude")

    def test_over_cap_refused(self):
        led = self.path("c.csv")
        cost.add_entry(led, BUDGET, "gpu-1", "gpu", 10, "hours", 45.0, approved_by="owner")
        with self.assertRaises(cost.BudgetRefused):
            cost.add_entry(led, BUDGET, "gpu-2", "gpu", 3, "hours", 9.48, approved_by="owner")

    def test_overrun_against_estimate_is_reported(self):
        # Historical shape: a run with an $8 ceiling billed $9.48 because the local watchdog slept.
        led = self.path("c.csv")
        cost.add_entry(led, BUDGET, "cicada", "gpu", 5.45, "hours", 9.48, estimate=8.0, approved_by="owner")
        rep = cost.summarize(cost.read_ledger(led), BUDGET)
        self.assertIn("OVERRUN", rep.codes("warning"))

    def test_hand_edited_ledger_problems(self):
        led = self.write("c.csv", "timestamp,run_id,resource,quantity,unit,cost,currency,estimate,approved_by,note\n"
                                  "t,r1,gpu,1,h,abc,USD,,owner,\n"
                                  "t,r2,gpu,1,h,-3,USD,,owner,\n"
                                  "t,r3,gpu,1,h,2,EUR,,owner,\n"
                                  "t,r4,gpu,1,h,60,USD,,,\n")
        codes = cost.summarize(cost.read_ledger(led), BUDGET).codes("error")
        for c in ("BAD_NUMBER", "NEGATIVE_COST", "CURRENCY_MISMATCH", "UNAPPROVED_SPEND", "OVER_CAP"):
            self.assertIn(c, codes)

    def test_near_cap_warning(self):
        led = self.path("c.csv")
        cost.add_entry(led, BUDGET, "gpu-1", "gpu", 1, "h", 41.0, approved_by="owner")
        self.assertIn("NEAR_CAP", cost.summarize(cost.read_ledger(led), BUDGET).codes("warning"))


if __name__ == "__main__":
    unittest.main()
