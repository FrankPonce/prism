# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""GUARDIAN failure scenarios on the mock backend: no real provider is contacted."""
import datetime as dt
import os
import unittest

from helpers import TempDirCase
from prism_tools import guardian
from prism_tools.common import load_json

T0 = dt.datetime(2026, 12, 15, 9, 0, tzinfo=dt.timezone.utc)


class GuardianTests(TempDirCase):
    def run_to_full(self, faults=(), hourly=1.0, approved=5.0, deadline=60):
        self.backend = guardian.MockBackend(self.path("provider.json"), faults)
        p = guardian.start_run(self.path("runs"), "r1", "exp-7-seed2", deadline, approved, "Frank", hourly, 600, T0)
        guardian.advance(p, "local-smoke", "smoke log: 20 items ok")
        guardian.advance(p, "approved", "owner approved in chat 2026-12-15")
        guardian.provision(p, self.backend, {"volume_gb": 50})
        guardian.advance(p, "remote-smoke", "remote smoke: 1 step ok")
        guardian.advance(p, "full-run", "launched")
        return p

    def test_happy_path_disarms_only_after_verified_cleanup(self):
        p = self.run_to_full()
        state = guardian.cleanup(p, self.backend)
        self.assertEqual(state["phase"], "disarmed")
        self.assertEqual(self.backend.list_billable("r1"), [])
        self.backend.set_billed("r1", 0.8)
        self.assertTrue(guardian.reconcile(p, self.backend, 0.8).ok)

    def test_preflight_catches_environment_problems(self):
        rep = guardian.preflight({"python_min": "99.0", "modules": ["definitely_not_a_module_xyz"],
                                  "disk_path": self.dir, "disk_free_gb": 10 ** 9, "memory_gb": 64,
                                  "_available_memory_bytes": 8 * 10 ** 9, "env_vars": ["PRISM_UNSET_VAR_123"],
                                  "credentials_expire_at": "2026-12-15T09:20:00Z", "deadline_minutes": 60}, now=T0)
        for code in ("PYTHON_TOO_OLD", "MODULE_MISSING", "DISK", "MEMORY", "ENV_MISSING",
                     "CREDENTIALS_EXPIRE_DURING_RUN"):
            self.assertIn(code, rep.codes("error"))

    def test_estimate_includes_storage_idle_and_headroom(self):
        e = guardian.estimate({"setup_min": 10, "run_min": 45, "cleanup_min": 5, "idle_min": 10, "hourly_rate": 1.2,
                               "storage_gb": 200, "storage_rate_gb_month": 0.1, "approved_budget": 2.0})
        self.assertEqual(e["honest_minutes"], 70)
        self.assertEqual(e["deadline_minutes"], 140)
        self.assertGreater(e["worst_case_cost"], e["expected_cost"])
        self.assertFalse(e["within_budget"])
        self.assertTrue(any("storage" in n for n in e["notes"]))

    def test_unapproved_paid_run_and_agent_approval_refused(self):
        with self.assertRaises(guardian.GuardianRefused):
            guardian.start_run(self.path("runs"), "r1", "k", 60, 5, "", 1.0)
        with self.assertRaises(guardian.GuardianRefused):
            guardian.start_run(self.path("runs"), "r1", "k", 60, 5, "Claude", 1.0)

    def test_duplicate_execution_refused(self):
        self.run_to_full()
        with self.assertRaises(guardian.GuardianRefused):
            guardian.start_run(self.path("runs"), "r2", "exp-7-seed2", 60, 5, "Frank", 1.0)

    def test_skipping_smoke_tests_refused(self):
        p = guardian.start_run(self.path("runs"), "r1", "k", 60, 5, "Frank", 1.0)
        with self.assertRaises(guardian.GuardianRefused):
            guardian.advance(p, "approved", "skip the local smoke")
        with self.assertRaises(guardian.GuardianRefused):
            guardian.provision(p, guardian.MockBackend(self.path("pv.json")), {})

    def test_interrupted_session_stalled_heartbeat_triggers_cleanup(self):
        p = self.run_to_full()
        # The agent session died: no heartbeat for 20 minutes, stall limit is 10.
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=5)), "ok")
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=20)), "cleaned")
        self.assertEqual(self.backend.list_billable("r1"), [])

    def test_heartbeat_keeps_run_alive_until_deadline(self):
        p = self.run_to_full()
        guardian.heartbeat(p, 50, T0 + dt.timedelta(minutes=15))
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=20)), "ok")
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=61)), "cleaned")

    def test_projected_overspend_triggers_cleanup(self):
        p = self.run_to_full(hourly=10.0, approved=2.0, deadline=600)
        guardian.heartbeat(p, 1, T0 + dt.timedelta(minutes=14))
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=15)), "cleaned")

    def test_failed_cleanup_stays_armed_and_alerts(self):
        p = self.run_to_full(faults=("delete_fails",))
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=61)), "cleanup-failed")
        state = load_json(p)
        self.assertTrue(state["watchdog"]["armed"])
        self.assertEqual(state["phase"], "failed-cleanup")
        self.assertTrue(os.path.exists(p.replace(".guardian.json", ".ALERT.txt")))
        self.assertIn("CLEANUP_FAILED", guardian.watchdog_health(p, 300, T0 + dt.timedelta(minutes=62)).codes("error"))
        # The provider recovers; the next tick retries and only then disarms.
        self.backend.faults.discard("delete_fails")
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=63)), "cleaned")

    def test_expired_credentials_block_disarm(self):
        p = self.run_to_full()
        self.backend.faults.add("expired_credentials")
        self.assertEqual(guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=61)), "cleanup-failed")
        self.assertTrue(load_json(p)["watchdog"]["armed"])

    def test_orphaned_volume_is_found_by_provider_side_verification(self):
        p = self.run_to_full(faults=("orphan_volume",))
        state = guardian.cleanup(p, self.backend)
        self.assertEqual(state["phase"], "disarmed")
        self.assertEqual(self.backend.list_billable("r1"), [])

    def test_stopped_instance_can_still_bill(self):
        b = guardian.MockBackend(self.path("pv.json"), ("stop_still_bills",))
        res = b.provision("r9", {})
        b.stop(res[0]["id"])
        self.assertEqual(len(b.list_billable("r9")), 1, "powering off is not deleting")

    def test_watchdog_failure_detected_by_dead_man_check(self):
        p = self.run_to_full()
        guardian.watchdog_tick(p, self.backend, T0 + dt.timedelta(minutes=1))
        rep = guardian.watchdog_health(p, 300, T0 + dt.timedelta(minutes=30))
        self.assertIn("WATCHDOG_SILENT", rep.codes("error"))

    def test_disarm_cannot_be_set_by_hand(self):
        p = self.run_to_full()
        guardian.advance(p, "cleanup", "starting cleanup")
        guardian.advance(p, "verified", "claims verified")
        with self.assertRaises(guardian.GuardianRefused):
            guardian.advance(p, "disarmed", "trust me")

    def test_log_scan_finds_oom_nan_and_missing_checkpoints(self):
        log = "step 10 loss=1.23\nstep 11 loss=nan\nRuntimeError: CUDA error: out of memory\nNo space left on device\n"
        os.makedirs(self.path("ckpt"))
        open(self.path("ckpt", "step-1000.pt"), "w").close()
        rep = guardian.scan_log(log, ["step-1000.pt", "step-2000.pt"], self.path("ckpt"))
        for code in ("OOM", "NAN", "DISK_FULL", "MISSING_CHECKPOINT"):
            self.assertIn(code, rep.codes("error"))
        self.assertTrue(guardian.scan_log("step 1 loss=0.9\nstep 2 loss=0.8\n").ok)

    def test_reconciliation_mismatch(self):
        p = self.run_to_full()
        guardian.cleanup(p, self.backend)
        self.backend.set_billed("r1", 9.48)
        codes = guardian.reconcile(p, self.backend, 8.0).codes("error")
        self.assertIn("COST_MISMATCH", codes)
        self.assertIn("OVER_APPROVAL", codes)


if __name__ == "__main__":
    unittest.main()
