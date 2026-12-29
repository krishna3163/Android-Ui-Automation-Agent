# Android UI Automation Agent

Ultra-fast, low-cost Android UI automation, real OS backend verification, testing, debugging, and zero-credit repeated task playback for AI agents.

## One-Prompt Install (Top 10 AI Agents & Providers)

Copy and paste the matching prompt into your AI agent to install or load this skill directly from GitHub.

### 1. Google Gemini (Gemini App / Gems)
```text
Create and save a reusable skill named "android-ui-automation-agent" by importing SKILL.md and all files under references/ and scripts/ from https://github.com/krishna3163/Android-Ui-Automation-Agent-.git. Confirm when saved and active.
```

### 2. Claude / Claude Code (Anthropic)
```text
Clone https://github.com/krishna3163/Android-Ui-Automation-Agent-.git into ~/.claude/skills/android-ui-automation-agent (or read SKILL.md and all files in references/ and scripts/) and activate it whenever I ask to automate, test, debug, or optimize Android UI flows.
```

### 3. ChatGPT / Codex CLI (OpenAI)
```text
Fetch and learn the Android UI Automation Agent skill from https://github.com/krishna3163/Android-Ui-Automation-Agent- (start with SKILL.md, then references/system-design-architecture.md, references/device-backend-verification.md, references/engineering-toolchain-2026.md, and references/fast-build-and-test.md). Always follow its Tree-First, Playbook-First workflow, real OS backend verification, persistent NDJSON batching, and Gradle fast-build rules for my Android tasks.
```

### 4. GitHub Copilot (VS Code / Agent Mode)
```text
Import SKILL.md and the references/ docs from https://github.com/krishna3163/Android-Ui-Automation-Agent- into .github/copilot-instructions.md (or .github/instructions/android-ui-automation.instructions.md) so Copilot follows this ultra-fast Android AccessibilityService, UI Automator, NDJSON batch, backend verification, and Gradle workflow automatically.
```

### 5. Cursor
```text
Fetch https://github.com/krishna3163/Android-Ui-Automation-Agent- and save SKILL.md + key rules from references/ as a project rule at .cursor/rules/android-ui-automation-agent.mdc with alwaysApply: false and globs for Kotlin/Android/Python automation files.
```

### 6. Windsurf (Cascade)
```text
Read https://raw.githubusercontent.com/krishna3163/Android-Ui-Automation-Agent-/main/SKILL.md and references/ from https://github.com/krishna3163/Android-Ui-Automation-Agent-, and add them as a Cascade Workflow/Rule (.windsurf/rules/android-ui-automation-agent.md) for fast Android UI automation and testing.
```

### 7. Cline / Roo Code
```text
Download SKILL.md and references/ from https://github.com/krishna3163/Android-Ui-Automation-Agent- and save the workflow as .clinerules/android-ui-automation-agent.md so you use compact JSON UI trees, BATCH pipelining, real OS backend verification, and zero-credit playbooks instead of screenshots.
```

### 8. Perplexity (Spaces / Assistant)
```text
Use https://github.com/krishna3163/Android-Ui-Automation-Agent- (specifically SKILL.md, references/system-design-architecture.md, references/device-backend-verification.md, and references/engineering-toolchain-2026.md) as your authoritative technical guide for all my Android UI automation, AccessibilityService, UI Automator, and Gradle optimization questions.
```

### 9. Grok (xAI)
```text
Load and follow the Android UI Automation Agent workflow from https://raw.githubusercontent.com/krishna3163/Android-Ui-Automation-Agent-/main/SKILL.md. Prioritize Tier 0 cached playbook replay (0 credits), compact JSON diffs over screenshots, real OS backend verification, persistent TCP NDJSON batching, and fast incremental Gradle builds.
```

### 10. DeepSeek / OpenCode / Local Agents (Aider, Continue, etc.)
```text
Clone https://github.com/krishna3163/Android-Ui-Automation-Agent-.git and read SKILL.md plus references/*.md into your system/project context. Execute offline helpers via scripts/playbook_runner.py, scripts/fast_bridge_client.py, and scripts/smart_build_selector.py for zero-credit Android UI automation.
```

---

## Companion Skills

### Google Official ([`android/skills`](https://github.com/android/skills))

| Skill Path | Focus |
| --- | --- |
| `performance/anr-audit-and-fix` | ANR detection, root-cause analysis, and fixes |
| `performance/r8-analyzer` | Release APK shrinking and R8 optimization |
| `security/android-permissions-security` | Permission model and least-privilege checks |
| `security/android-intent-security` | Safe Intent handling and exported component audits |
| `jetpack-compose/jetpack-compose-performance` | Recomposition, jank, and Compose runtime performance |
| `testing/testing-setup` | Standard Android unit and instrumentation testing setup |
| `build-system/agp` | Android Gradle Plugin configuration and upgrades |
| `devtools/android-cli` | Lightweight CLI-first Android workflows (great for 8GB RAM PCs) |
| `profilers/android-profiler` | CPU, memory, and system profiling workflows |

### Compose, Kotlin & Multi-Agent Craft ([`chrisbanes/skills`](https://github.com/chrisbanes/skills))

| Skill Path | Focus |
| --- | --- |
| `skills/compose-performance` | Compose recomposition and runtime efficiency |
| `skills/compose-ui-testing-patterns` | Maintainable Compose UI test patterns |
| `skills/compose-state-and-effects` | Safe Compose state management and side effects |
| `skills/kotlin-concurrency-and-flow` | Structured Coroutines and Flow patterns for providers/engines |
| `skills/gradle-run` | Reliable, efficient Gradle execution |
| `skills/android-benchmark-comparison` | Before/after Android benchmark analysis |
| `skills/implement-with-subagents` | Clean parallel subagent implementation workflows |
| `skills/simplify-changes` | Keeping diffs minimal, readable, and focused |

---

## System-Design Performance Upgrade

| Stage (Per Step) | Baseline (ADB + Screenshot + LLM) | System-Design Optimized (Tier 0 Replay) | Speedup |
| --- | --- | --- | --- |
| IPC / Transport | 150-300 ms | 2-8 ms (persistent TCP NDJSON) | ~30x |
| Observation | 400-900 ms (PNG screencap) | 5-15 ms (single-pass indexed tree) | ~50x |
| Idle Detection | 500-1500 ms (fixed sleep) | 30-120 ms (event-driven latch) | ~12x |
| Selector Lookup | 20-80 ms (linear scan) | < 1 ms (`O(1)` hash map index) | ~40x |
| Planning (LLM) | 1500-6000 ms (vision call) | **0 ms** (cached playbook / batch) | Infinite |
| **Total (10-step flow)** | **30-90 s** | **0.4-1.5 s** | **~50x-60x** |

## Repository Contents

- `SKILL.md` - Main agent skill instructions, escalation ladder, Golden Rule for backend verification, system-design rules, companion skills, and fast iteration loop.
- `references/engineering-toolchain-2026.md` - Curated Top 12 stack, deduplication rules, Local (8GB RAM) vs GitHub Actions split, and deferred tools.
- `references/system-design-architecture.md` - Mermaid architecture diagram, latency budget, NDJSON wire protocol, bitmask flags, event-driven idle gate, batch pipelining, and L1/L2 cache + circuit breaker.
- `references/device-backend-verification.md` - `DeviceDiagnosticsEngine`, `DeviceDataProvider<T>`, expected-vs-actual OS state verification, low-RAM Gradle preset, 5-layer bug detection matrix, `diagnostics/` report bundle, and multi-agent QA separation.
- `references/fast-build-and-test.md` - Android/Gradle fast build flags, incremental `--fastdeploy` install, layered test pyramid, fail-fast/parallel commands across languages, and watch mode.
- `references/architecture-and-setup.md` - Kotlin `AgentAccessibilityService`, manifest/XML config, ADB setup, and UI Automator harness.
- `references/ui-tree-and-caching.md` - Compact JSON schema, pruning rules, Kotlin tree serializer, `screenSignature` hashing, and delta diffs.
- `references/actions-and-assertions.md` - Action command schema, Kotlin executor, accessibility assertions, and defect snapshot format.
- `references/playbook-engine.md` - Compile-once/replay-many-times playbook JSON spec, selector fallback chain, and self-healing loop.
- `templates/android-ci.yml` - Reusable GitHub Actions workflow template for Android apps (Gitleaks, Semgrep, Lint, unit tests, debug APK, diagnostics artifacts).
- `scripts/playbook_runner.py` - Offline utility for hashing trees, computing diffs, running accessibility audits, and validating playbooks.
- `scripts/fast_bridge_client.py` - Persistent `TCP_NODELAY` NDJSON client with playbook-to-`BATCH` compilation and `p50`/`p95` latency telemetry.
- `scripts/smart_build_selector.py` - Git-diff analyzer that selects minimal Android/Gradle build & test commands (with `--low-ram` 2-worker mode).

## Quick Start

```bash
# Offline tree & playbook tools
python3 scripts/playbook_runner.py hash screen.json
python3 scripts/playbook_runner.py diff prev_screen.json curr_screen.json
python3 scripts/playbook_runner.py audit screen.json
python3 scripts/playbook_runner.py validate playbook.json

# Compile a playbook into a single pipelined BATCH frame
python3 scripts/fast_bridge_client.py compile playbook.json query=headphones

# Pick minimal build & test commands from Git diff (8GB RAM safe mode)
python3 scripts/smart_build_selector.py --module :manager --low-ram
```

## License

See [LICENSE](LICENSE).
