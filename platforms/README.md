# Platform adapters

The skills in `skills/` are platform-independent Agent Skills. They work as instructions plus standard-library scripts on any host. This folder holds optional adapters that add **mechanical enforcement** where a platform allows it. Instructions alone do not guarantee compliance, so prefer an adapter or a wrapper wherever one exists.

| Platform | Activation | Enforcement | Continuity |
|---|---|---|---|
| Claude Code | Automatic from skill descriptions; explicit `/prism`, `/prism-*` | `claude-code/hooks/prism_hook.py` on PreToolUse: blocks sealed reads and unapproved paid commands; fails closed if broken | SessionStart injects `prism.py resume`; PreCompact writes `.prism/RESUME.md` |
| Codex | Automatic from skill descriptions; explicit invocation | No hook adapter; use `prism.py gate` in wrapper scripts (see `codex/AGENTS.md`) | `prism.py resume` at session start (AGENTS.md instruction) |
| Other Agent Skills hosts | Per host | Wrappers calling `prism.py gate` | `prism.py resume` |

## Wrapper pattern (any platform)

```bash
# run-guarded.sh: refuse to run a command PRISM's gate rejects
python "$PRISM_SCRIPTS/prism.py" gate bash "$*" --root . || exit 1
exec "$@"
```

The stable contract is the gate command: `prism.py gate read|bash|report|publish [target] --root <project>`. It exits 0 when allowed and 1 when blocked, with reasons.
