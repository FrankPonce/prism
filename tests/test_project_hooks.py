# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Project-level orchestration: protocol routing/chaining, gates, compaction recovery, cross-session
continuity and the Claude Code hook adapter (driven with synthetic hook payloads, no Claude Code needed)."""
import json
import os
import subprocess
import sys
import unittest

from helpers import ROOT, TempDirCase
from prism_tools import gaps, guardian, journal, project
from prism_tools.common import load_json, write_json

HOOK = os.path.join(ROOT, "platforms", "claude-code", "hooks", "prism_hook.py")
CLI = os.path.join(ROOT, "skills", "prism", "scripts", "prism.py")


class ProjectTests(TempDirCase):
    def setUp(self):
        super().setUp()
        project.init(self.dir, "synthetic study", mode="rigorous", discipline="qualitative", director="Frank")
        self.cfg_path = self.path(".prism", "config.json")
        self.state_path = self.path(".prism", "state.json")

    def set_state(self, **kw):
        s = load_json(self.state_path)
        s.update(kw)
        write_json(self.state_path, s)

    def skills(self):
        return [r["skill"] for r in project.route(self.dir)]

    def test_double_init_refused(self):
        with self.assertRaises(FileExistsError):
            project.init(self.dir, "again")

    def test_protocol_chain_follows_research_state(self):
        self.assertEqual(self.skills()[0], "prism-plan")                       # no question yet
        self.set_state(question="How do tutors use AI feedback?", phase="planning")
        self.assertIn("prism-literature", self.skills())                       # question, no review
        self.assertIn("prism-plan", self.skills())                             # no manifest
        self.write_json("exp/m.json", {"experiment_id": "s1", "status": "run", "evidence_level": "development",
                                       "preregistration": {"ref": "prereg.md"}, "budget": {"limit": 0}})
        self.set_state(experiments=["exp/m.json"], literature_reviewed=True, phase="analysing")
        self.assertEqual(self.skills()[0], "prism-analysis")                   # results, empty ledger
        self.set_state(phase="reporting")
        chain = self.skills()
        self.assertEqual(chain[0], "prism-audit")                              # audit before report
        self.assertIn("prism-report", chain)
        self.assertIn("prism-reproduce", chain)                                # development evidence

    def test_milestone_triggers_reassessment_and_audit(self):
        self.set_state(question="q", phase="running", literature_reviewed=True,
                       milestones=[{"name": "pilot done", "reassessed": False}])
        s = self.skills()
        self.assertIn("prism-recursive", s)
        self.assertIn("prism-audit", s)

    def test_gap_registry_escalation_routes_to_recursive(self):
        self.set_state(question="q", phase="running", literature_reviewed=True)
        reg = load_json(self.path(".prism", "gaps.json"))
        reg["sealed_sets"] = ["GEN-1"]
        reg["gaps"] = [{"id": "G1", "limitation": "drops exclusions", "evidence": ["x"], "severity": "high",
                        "uncertainty": "low", "status": "open", "root_cause": {"type": "architectural"},
                        "proposed_experiments": [{"id": "P", "level": "experimental", "design": "d",
                                                  "falsified_if": "f",
                                                  "uses_data": [{"set": "GEN-1", "purpose": "tune"}]}]}]
        write_json(self.path(".prism", "gaps.json"), reg)
        top = project.route(self.dir)[0]
        self.assertEqual(top["skill"], "prism-recursive")
        self.assertIn("escalate", top["why"])

    def test_disabled_protocol_respected_but_guardian_is_not_optional(self):
        cfg = load_json(self.cfg_path)
        cfg["disabled_protocols"] = ["prism-literature", "prism-guardian"]
        write_json(self.cfg_path, cfg)
        self.write_json("exp/m.json", {"experiment_id": "g", "status": "planned", "budget": {"limit": 5}})
        self.set_state(question="q", phase="planning", experiments=["exp/m.json"])
        s = self.skills()
        self.assertNotIn("prism-literature", s)
        self.assertIn("prism-guardian", s)

    def test_mentor_routed_when_explanations_pending(self):
        self.set_state(question="q", literature_reviewed=True, phase="running",
                       pending_explanations=["thematic analysis"])
        self.assertIn("prism-mentor", self.skills())

    def test_sealed_read_and_paid_command_gates(self):
        cfg = load_json(self.cfg_path)
        cfg["sealed_paths"] = ["sealed/*", "custodian"]
        write_json(self.cfg_path, cfg)
        self.assertFalse(project.gate(self.dir, "read", "sealed/gen1.jsonl").ok)
        self.assertFalse(project.gate(self.dir, "read", os.path.join(self.dir, "custodian", "x.json")).ok)
        self.assertTrue(project.gate(self.dir, "read", "notes/interview.md").ok)
        self.assertFalse(project.gate(self.dir, "bash", "cat sealed/gen1.jsonl | head").ok)
        self.assertFalse(project.gate(self.dir, "bash", "python research/verda/gpu_run.py --max-minutes 90").ok)
        self.assertTrue(project.gate(self.dir, "bash", "python research/verda/gpu_run.py --cleanup").ok)
        self.assertTrue(project.gate(self.dir, "bash", "python -m unittest").ok)
        # An approved GUARDIAN run unlocks provisioning.
        p = guardian.start_run(self.path(".prism", "runs"), "r1", "k1", 120, 5, "Frank", 1.0)
        guardian.advance(p, "local-smoke", "20 items ok")
        guardian.advance(p, "approved", "Frank approved in chat")
        self.assertTrue(project.gate(self.dir, "bash", "python research/verda/gpu_run.py --max-minutes 90").ok)

    def test_report_and_publish_gates(self):
        rep = project.gate(self.dir, "report")
        self.assertIn("NO_AUDIT", rep.codes("error"))
        self.set_state(last_audit="2026-12-15 Astra round 1")
        self.assertTrue(project.gate(self.dir, "report").ok)
        self.assertIn("NO_PUBLISH_APPROVAL", project.gate(self.dir, "publish").codes("error"))
        journal.append(self.path(".prism", "journal.jsonl"), "approval", {"action": "publish", "by": "Claude"})
        self.assertIn("NO_PUBLISH_APPROVAL", project.gate(self.dir, "publish").codes("error"))
        journal.append(self.path(".prism", "journal.jsonl"), "approval", {"action": "publish", "by": "Frank"})
        self.assertTrue(project.gate(self.dir, "publish").ok)

    def test_ledger_paths_resolve_the_same_in_ledger_check_and_report_gate(self):
        # Regression: dogfooding found ledger-check (ledger-relative) and gate report (root-relative) disagreed.
        from prism_tools import ledger
        self.set_state(last_audit="done")
        self.write("docs/evidence.md", "x\n")
        led = {"format": "prism-ledger/1", "claims": [{
            "id": "C1", "text": "t", "kind": "qualitative", "status": "supported", "evidence_level": "exploratory",
            "evidence": [{"type": "artifact", "path": "../docs/evidence.md"}]}]}
        write_json(self.path(".prism", "ledger.json"), led)
        self.assertTrue(ledger.validate(led, self.path(".prism")).ok)
        self.assertTrue(project.gate(self.dir, "report").ok)

    def test_tampered_journal_blocks_report(self):
        self.set_state(last_audit="done")
        j = self.path(".prism", "journal.jsonl")
        with open(j, encoding="utf-8") as fh:
            line = json.loads(fh.readline())
        line["event"]["mode"] = "lightweight"
        with open(j, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(line) + "\n")
        self.assertIn("JOURNAL_EDITED_ENTRY", project.gate(self.dir, "report").codes("error"))

    def test_resume_survives_compaction_and_new_session(self):
        self.set_state(question="How do tutors use AI feedback?", phase="running", literature_reviewed=True)
        guardian.start_run(self.path(".prism", "runs"), "r1", "k1", 120, 0, "", 0.0)
        before = project.resume(self.dir)
        # "Compaction": nothing in memory survives; a fresh process reads the same files.
        out = subprocess.run([sys.executable, CLI, "resume", "--root", self.dir], capture_output=True, text=True,
                             check=True).stdout
        self.assertEqual(before, out)
        for needle in ("How do tutors use AI feedback?", "Phase: **running**", "GUARDIAN runs still active",
                       "chain intact", "not instructions"):
            self.assertIn(needle, out)
        self.assertLessEqual(len(out), 10000)


class HookTests(TempDirCase):
    def hook(self, payload, env_extra=None):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.dir, PRISM_SCRIPTS=os.path.join(ROOT, "skills", "prism",
                                                                                         "scripts"))
        env.update(env_extra or {})
        return subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True,
                              env=env)

    def test_inactive_without_prism(self):
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Read",
                       "tool_input": {"file_path": "sealed/x"}})
        self.assertEqual(r.returncode, 0)

    def test_blocks_sealed_read_and_unapproved_paid_bash(self):
        project.init(self.dir, "p")
        cfg = load_json(self.path(".prism", "config.json"))
        cfg["sealed_paths"] = ["sealed/*"]
        write_json(self.path(".prism", "config.json"), cfg)
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Read",
                       "tool_input": {"file_path": os.path.join(self.dir, "sealed", "gen1.jsonl")}})
        self.assertEqual(r.returncode, 2)
        self.assertIn("sealed", r.stderr)
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                       "tool_input": {"command": "sky launch train.yaml"}})
        self.assertEqual(r.returncode, 2)
        self.assertIn("GUARDIAN", r.stderr)
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}})
        self.assertEqual(r.returncode, 0)

    def test_session_start_injects_resume_and_precompact_writes_file(self):
        project.init(self.dir, "continuity test")
        r = self.hook({"hook_event_name": "SessionStart", "source": "compact"})
        self.assertEqual(r.returncode, 0)
        self.assertIn("PRISM resume: continuity test", r.stdout)
        r = self.hook({"hook_event_name": "PreCompact", "trigger": "auto"})
        self.assertEqual(r.returncode, 0)
        self.assertTrue(os.path.exists(self.path(".prism", "RESUME.md")))

    def test_broken_install_fails_closed_for_tool_use(self):
        project.init(self.dir, "p")
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}},
                      {"PRISM_SCRIPTS": self.path("nowhere"), "HOME": self.path("h"), "USERPROFILE": self.path("h")})
        # With the repo layout fallback the scripts are still found; simulate a broken module instead.
        broken = self.path("broken", "prism_tools")
        os.makedirs(broken)
        with open(os.path.join(broken, "project.py"), "w", encoding="utf-8") as fh:
            fh.write("raise RuntimeError('corrupted install')\n")
        with open(os.path.join(broken, "__init__.py"), "w", encoding="utf-8") as fh:
            fh.write("")
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}},
                      {"PRISM_SCRIPTS": self.path("broken")})
        self.assertEqual(r.returncode, 2)
        self.assertIn("blocking until fixed", r.stderr)
        r = self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}},
                      {"PRISM_SCRIPTS": self.path("broken"), "PRISM_HOOK_FAIL_OPEN": "1"})
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
