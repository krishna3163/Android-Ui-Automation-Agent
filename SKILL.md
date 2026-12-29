---
name: android-ui-automation-agent
description: Build, run, test, and debug ultra-fast, low-cost Android UI automation using an on-device AccessibilityService, UI Automator, persistent TCP NDJSON bridge, single-pass indexed UI tree serialization, batch action pipelining, real Android OS backend verification (DeviceDiagnosticsEngine), 5-layer bug detection, smart Git-diff build selection, accessibility assertions, fast incremental build/test workflows, and zero-credit replayable playbooks. Use whenever the user asks to automate Android apps, serialize screen layouts/buttons to compact JSON, optimize automation speed/latency/system design, verify real OS backend state, speed up Android/Gradle builds and tests, execute CLICK/SET_TEXT/SCROLL/SWIPE/BACK/WAIT_FOR or BATCH commands, run accessibility or security audits, or turn repeated screenshot-based tasks into fast, zero-credit deterministic playbooks.
---
# Android UI Automation Agent

An engineering and execution workflow for ultra-fast, low-cost Android UI automation, real OS backend verification, testing, and debugging.

## Core Cost & Speed Ladder

1. **Tier 0 - Pipelined Playbook Replay (0 LLM credits, 0 screenshots, 1 IPC round-trip):** Pack consecutive deterministic steps into a single `BATCH` frame over a persistent TCP NDJSON socket using saved selector chains (`resourceId` -> `contentDescription` -> `text` -> relative `bounds`).
2. **Tier 1 - Compact JSON Diff (minimal text tokens):** Send only visible, pruned nodes using short wire keys (`i`, `r`, `t`, `d`, `c`, `b`, bitmask `f`) or `{added, removed, changed}` deltas.
3. **Tier 2 - Targeted Vision Fallback (last resort):** Capture a screenshot ONLY when the UI tree is opaque (`Canvas`, OpenGL/Unity, unlabeled icons, broken WebViews) or after a Tier 0/1 selector misses twice. Cache the anchor into the playbook immediately.

## Golden Rule for Backend Verification

**Command execution success (`exitCode == 0`) != feature success.** Always re-read actual Android OS state via `DeviceDiagnosticsEngine` / `DeviceDataProvider<T>` (or read-only `adb shell dumpsys` / `settings`) and compare `expected` vs `actual`. Keep missing or unreadable values `null` (unknown), never fake `0` or `true`.

## Workflow

1. **Architecture & Setup**: Combine `AccessibilityService` with UI Automator and forward `tcp:8765` over ADB (`references/architecture-and-setup.md`).
2. **Serialize UI Tree to Compact JSON**: Walk `rootInActiveWindow` once, prune wrappers, build `O(1)` maps, hash `screenSignature`, and diff deltas (`references/ui-tree-and-caching.md`).
3. **Execute Actions & Batch Pipelines**: Route `CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`, and `BATCH` (`haltOnFail: true`) (`references/actions-and-assertions.md`, `references/system-design-architecture.md`).
4. **Verify UI + Real OS Backend**: Check inline A11y assertions, re-read actual device state via `DeviceDiagnosticsEngine` (`references/device-backend-verification.md`), and log redacted defects under `diagnostics/`.
5. **Fast Build, Smart Git-Diff Testing & Cloud CI**: Run `scripts/smart_build_selector.py` (`--low-ram` on 8GB PCs for 1-2 Gradle workers), follow the layered test pyramid (`references/fast-build-and-test.md`), offload heavy builds/scans to GitHub Actions (`templates/android-ci.yml`, `references/engineering-toolchain-2026.md`), and compile verified flows into replayable playbooks (`references/playbook-engine.md`).

## Companion Skills

### Google Official (`android/skills`)

Pair this runtime automation engine with [android/skills](https://github.com/android/skills):

- `performance/anr-audit-and-fix` - ANR detection, root-cause analysis, and fixes.
- `performance/r8-analyzer` - Release APK shrinking and R8 optimization.
- `security/android-permissions-security` - Permission model and least-privilege checks.
- `security/android-intent-security` - Safe Intent handling and exported component audits.
- `jetpack-compose/jetpack-compose-performance` - Recomposition, jank, and Compose runtime performance.
- `testing/testing-setup` - Standard Android unit/instrumentation testing setup.
- `build-system/agp` - Android Gradle Plugin configuration and upgrades.
- `devtools/android-cli` - Lightweight CLI-first Android workflows (ideal for low-RAM PCs).
- `profilers/android-profiler` - CPU, memory, and system profiling workflows.

### Compose, Kotlin & Multi-Agent Craft (`chrisbanes/skills`)

Pair with [chrisbanes/skills](https://github.com/chrisbanes/skills):

- `skills/compose-performance` - Compose recomposition and runtime efficiency.
- `skills/compose-ui-testing-patterns` - Maintainable Compose UI test patterns.
- `skills/compose-state-and-effects` - Safe Compose state management and side effects.
- `skills/kotlin-concurrency-and-flow` - Structured Coroutines and Flow patterns for providers/engines.
- `skills/gradle-run` - Reliable, efficient Gradle execution.
- `skills/android-benchmark-comparison` - Before/after Android benchmark analysis.
- `skills/implement-with-subagents` - Clean parallel subagent implementation workflows.
- `skills/simplify-changes` - Keeping diffs minimal, readable, and focused.

## Bundled Resources

- `references/engineering-toolchain-2026.md`: Curated Top 12 stack, deduplication rules, Local (8GB RAM) vs GitHub Actions split, and multi-agent QA separation.
- `references/system-design-architecture.md`: Mermaid architecture diagram, latency budget, NDJSON wire protocol, bitmask flags, event-driven idle gate, batch pipelining, and L1/L2 cache + circuit breaker.
- `references/device-backend-verification.md`: `DeviceDiagnosticsEngine`, `DeviceDataProvider<T>`, expected-vs-actual OS state verification, low-RAM Gradle preset, 5-layer bug detection matrix, `diagnostics/` report bundle, and multi-agent QA separation.
- `references/fast-build-and-test.md`: Android/Gradle fast build flags, incremental `--fastdeploy` install, layered test pyramid, fail-fast/parallel commands across languages, and watch mode.
- `references/architecture-and-setup.md`: Kotlin `AgentAccessibilityService`, XML config, manifest, ADB commands, and UI Automator harness.
- `references/ui-tree-and-caching.md`: Compact JSON schema, Kotlin single-pass serializer, `screenSignature` hashing, and delta diffs.
- `references/actions-and-assertions.md`: Command schemas, Kotlin action executor, inline accessibility assertions, and defect snapshot format.
- `references/playbook-engine.md`: Playbook JSON spec, selector fallback chain, and credit-savings breakdown.
- `templates/android-ci.yml`: Reusable GitHub Actions CI template (Gitleaks, Semgrep, Lint, unit tests, debug APK, diagnostics artifacts).
- `scripts/playbook_runner.py`: Offline Python utility for `screenSignature` hashing, tree diffing, accessibility audits, and playbook validation.
- `scripts/fast_bridge_client.py`: Persistent `TCP_NODELAY` NDJSON client with playbook-to-`BATCH` compilation and `p50`/`p95` latency telemetry.
- `scripts/smart_build_selector.py`: Git-diff analyzer that selects minimal Android/Gradle build & test commands (with `--low-ram` 2-worker mode).
