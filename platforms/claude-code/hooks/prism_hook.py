#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Claude Code hook adapter for PRISM (platform-specific; the skills themselves do not depend on it).

Events handled (configure in .claude/settings.json, see ../settings.example.json):
- PreToolUse: before Read/Grep/Glob/Edit/Write/NotebookEdit, block access to sealed paths; before Bash or
  PowerShell, block commands that touch sealed paths or provision paid resources without an approved GUARDIAN
  run. Blocking uses exit code 2 with the reason on stderr (Claude Code shows it to the model).
- SessionStart (startup, resume, compact, clear): print the PRISM resume brief to stdout, which Claude Code
  adds as context. This is the continuity mechanism after context compaction or in a new session/account.
- PreCompact: write .prism/RESUME.md so the state survives even if the summary loses it. Never blocks.

If the project has no .prism/config.json the hook does nothing. If the hook itself fails while PRISM is
enabled, PreToolUse fails closed (blocks) and says why: a broken guard must not silently stop guarding.
Set PRISM_HOOK_FAIL_OPEN=1 to override while repairing it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = [
    os.environ.get("PRISM_SCRIPTS", ""),
    os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", ""), ".claude", "skills", "prism", "scripts"),
    os.path.join(os.path.expanduser("~"), ".claude", "skills", "prism", "scripts"),
    os.path.join(os.path.expanduser("~"), ".agents", "skills", "prism", "scripts"),
    os.path.normpath(os.path.join(HERE, "..", "..", "..", "skills", "prism", "scripts")),
]
PATH_KEYS = ("file_path", "path", "notebook_path")
READ_TOOLS = ("Read", "Grep", "Glob", "Edit", "Write", "NotebookEdit", "MultiEdit")
SHELL_TOOLS = ("Bash", "PowerShell")


def _load_tools():
    for c in CANDIDATES:
        if c and os.path.exists(os.path.join(c, "prism_tools", "project.py")):
            sys.path.insert(0, c)
            from prism_tools import project  # noqa: WPS433
            return project
    raise ImportError("PRISM scripts not found; set PRISM_SCRIPTS to <skills>/prism/scripts")


def handle(payload: dict) -> tuple:
    """Returns (exit_code, stdout_text, stderr_text)."""
    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    if not os.path.exists(os.path.join(root, ".prism", "config.json")):
        return 0, "", ""
    project = _load_tools()
    event = payload.get("hook_event_name", "")
    if event == "PreToolUse":
        tool = payload.get("tool_name", "")
        tin = payload.get("tool_input") or {}
        problems = []
        if tool in READ_TOOLS:
            for k in PATH_KEYS:
                if tin.get(k):
                    rep = project.gate(root, "read", tin[k])
                    problems += [f.message for f in rep.findings if f.severity == "error"]
            if tool == "Glob" and tin.get("pattern"):
                rep = project.gate(root, "read", tin["pattern"])
                problems += [f.message for f in rep.findings if f.severity == "error"]
        elif tool in SHELL_TOOLS:
            rep = project.gate(root, "bash", tin.get("command", ""))
            problems += [f.message for f in rep.findings if f.severity == "error"]
        if problems:
            return 2, "", "PRISM blocked this action: " + " | ".join(problems)
        return 0, "", ""
    if event == "SessionStart":
        return 0, project.resume(root), ""
    if event == "PreCompact":
        text = project.resume(root)
        with open(os.path.join(root, ".prism", "RESUME.md"), "w", encoding="utf-8") as fh:
            fh.write(text)
        return 0, "", ""
    return 0, "", ""


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw or "{}")
    except ValueError:
        payload = {}
    try:
        code, out, err = handle(payload)
    except Exception as exc:  # noqa: BLE001
        event = payload.get("hook_event_name", "")
        if event == "PreToolUse" and os.environ.get("PRISM_HOOK_FAIL_OPEN") != "1":
            sys.stderr.write(f"PRISM hook error ({exc}); blocking until fixed. Set PRISM_HOOK_FAIL_OPEN=1 to bypass "
                             "while repairing.\n")
            return 2
        sys.stderr.write(f"PRISM hook error: {exc}\n")
        return 0
    if out:
        sys.stdout.write(out)
    if err:
        sys.stderr.write(err + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
