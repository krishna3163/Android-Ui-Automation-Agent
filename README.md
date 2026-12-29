# Android UI Automation Agent

Ultra-fast, low-cost Android UI automation, testing, debugging, and zero-credit repeated task playback for AI agents.

## System-Design Performance Upgrade

Eliminates per-command `adb shell` spawns, polling loops, full-tree re-traversal, verbose JSON keys, and one-step-per-round-trip IPC:

| Stage (Per Step) | Baseline (ADB + Screenshot + LLM) | System-Design Optimized (Tier 0 Replay) | Speedup |
| --- | --- | --- | --- |
| IPC / Transport | 150-300 ms | 2-8 ms (persistent TCP NDJSON) | ~30x |
| Observation | 400-900 ms (PNG screencap) | 5-15 ms (single-pass indexed tree) | ~50x |
| Idle Detection | 500-1500 ms (fixed sleep) | 30-120 ms (event-driven latch) | ~12x |
| Selector Lookup | 20-80 ms (linear scan) | < 1 ms (`O(1)` hash map index) | ~40x |
| Planning (LLM) | 1500-6000 ms (vision call) | **0 ms** (cached playbook / batch) | Infinite |
| **Total (10-step flow)** | **30-90 s** | **0.4-1.5 s** | **~50x-60x** |

## Repository Contents

- `SKILL.md` - Main agent skill instructions, escalation ladder, high-speed system-design rules, and fast iteration loop.
- `references/system-design-architecture.md` - Mermaid architecture diagram, latency budget, NDJSON wire protocol, bitmask flags, event-driven idle gate, batch pipelining, and L1/L2 cache + circuit breaker.
- `references/fast-build-and-test.md` - Android/Gradle fast build flags, incremental `--fastdeploy` install, layered test pyramid, fail-fast/parallel commands across languages, and watch mode.
- `references/architecture-and-setup.md` - Kotlin `AgentAccessibilityService`, manifest/XML config, ADB setup, and UI Automator harness.
- `references/ui-tree-and-caching.md` - Compact JSON schema, pruning rules, Kotlin tree serializer, `screenSignature` hashing, and delta diffs.
- `references/actions-and-assertions.md` - Action command schema, Kotlin executor, accessibility assertions, and defect snapshot format.
- `references/playbook-engine.md` - Compile-once/replay-many-times playbook JSON spec, selector fallback chain, and self-healing loop.
- `scripts/playbook_runner.py` - Standalone Python utility for hashing trees, computing diffs, running offline accessibility audits, and validating playbooks.
- `scripts/fast_bridge_client.py` - Persistent `TCP_NODELAY` NDJSON client with playbook-to-`BATCH` compilation and `p50`/`p95` latency telemetry.

## Quick Start

```bash
# Offline tree & playbook tools
python3 scripts/playbook_runner.py hash screen.json
python3 scripts/playbook_runner.py diff prev_screen.json curr_screen.json
python3 scripts/playbook_runner.py audit screen.json
python3 scripts/playbook_runner.py validate playbook.json

# Compile a playbook into a single pipelined BATCH frame
python3 scripts/fast_bridge_client.py compile playbook.json query=headphones
```

## License

See [LICENSE](LICENSE).
