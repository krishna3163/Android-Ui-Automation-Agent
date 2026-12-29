# Android UI Automation Agent

Low-cost Android UI automation, testing, debugging, and zero-credit repeated task playback for AI agents.

## Why This Exists

Most AI mobile agents send a full screenshot to a vision model on every step, which burns tokens/credits and adds latency. This skill switches to a **Tree-First, Playbook-First** workflow:

1. **Tier 0 - Cached Playbook Replay (0 LLM credits, 0 screenshots):** Replays repeated flows deterministically using saved selector chains (`resourceId` -> `contentDescription` -> `text` -> relative `bounds`).
2. **Tier 1 - Compact JSON Diff:** Serializes live `AccessibilityNodeInfo` trees into pruned JSON (and diffs after actions) instead of screenshots.
3. **Tier 2 - Targeted Vision Fallback:** Uses screenshots only as a last resort for opaque views (`Canvas`, games, unlabeled icons) and caches the anchor for future runs.

## Repository Contents

- `SKILL.md` - Main agent skill instructions and escalation ladder.
- `references/architecture-and-setup.md` - Kotlin `AgentAccessibilityService`, manifest/XML config, ADB setup, and UI Automator harness.
- `references/ui-tree-and-caching.md` - Compact JSON schema, pruning rules, Kotlin tree serializer, `screenSignature` hashing, and delta diffs.
- `references/actions-and-assertions.md` - Action command schema (`CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`), Kotlin executor, accessibility assertions, and defect snapshot format.
- `references/playbook-engine.md` - Compile-once/replay-many-times playbook JSON spec, selector fallback chain, and self-healing loop.
- `scripts/playbook_runner.py` - Standalone Python utility for hashing trees, computing diffs, running offline accessibility audits, and validating playbooks.

## Quick Start (Python Helper)

```bash
python3 scripts/playbook_runner.py hash screen.json
python3 scripts/playbook_runner.py diff prev_screen.json curr_screen.json
python3 scripts/playbook_runner.py audit screen.json
python3 scripts/playbook_runner.py validate playbook.json
```

## License

See [LICENSE](LICENSE).
