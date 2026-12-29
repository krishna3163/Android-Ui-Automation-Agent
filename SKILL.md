---
name: android-ui-automation-agent
description: Build, run, test, and debug ultra-fast, low-cost Android UI automation using an on-device AccessibilityService, UI Automator, persistent TCP NDJSON bridge, single-pass indexed UI tree serialization, batch action pipelining, real Android OS backend verification (DeviceDiagnosticsEngine), 5-layer bug detection, smart Git-diff build selection, accessibility assertions, fast incremental build/test workflows, and zero-credit replayable playbooks. Use whenever the user asks to automate Android apps, serialize screen layouts/buttons to compact JSON, optimize automation speed/latency/system design, verify real OS backend state, speed up Android/Gradle builds and tests, execute CLICK/SET_TEXT/SCROLL/SWIPE/BACK/WAIT_FOR or BATCH commands, run accessibility or security audits, or turn repeated screenshot-based tasks into fast, zero-credit deterministic playbooks.
---
# Android UI Automation Agent

An engineering and execution workflow for ultra-fast, low-cost Android UI automation, real OS backend verification, testing, and debugging. It combines an on-device `AccessibilityService` with UI Automator, a persistent NDJSON socket bridge, single-pass indexed tree caching, pipelined batch execution, smart Git-diff build/test selection, and zero-credit replayable playbooks.

## When to Use

- Building or optimizing an on-device `AccessibilityService` + UI Automator harness with ADB.
- Serializing Android screen layouts, buttons, text fields, and bounds into compact JSON without per-step screenshots.
- Executing single (`CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`) or pipelined (`BATCH`) JSON commands at sub-100ms latency.
- Verifying actual Android OS backend state (`dumpsys`, `settings`, `DeviceDataProvider<T>`) instead of trusting UI toggles or `exitCode == 0`.
- Running inline accessibility assertions, 5-layer bug detection, and standardized `diagnostics/` reports.
- Speeding up Android/Gradle compiles (including low-RAM 1-2 worker presets), incremental `--fastdeploy` installs, and smart Git-diff testing.
- Converting repeated screenshot-based tasks into cached, deterministic zero-credit playbooks.

## Core Cost & Speed Ladder

1. **Tier 0 - Pipelined Playbook Replay (0 LLM credits, 0 screenshots, 1 IPC round-trip):** Pack consecutive deterministic steps into a single `BATCH` frame over a persistent TCP NDJSON socket using saved selector chains (`resourceId` -> `contentDescription` -> `text` -> relative `bounds`).
2. **Tier 1 - Compact JSON Diff (minimal text tokens):** On a new or changed screen, send only visible, pruned nodes using short wire keys (`i`, `r`, `t`, `d`, `c`, `b`, bitmask `f`) or just `{added, removed, changed}` deltas.
3. **Tier 2 - Targeted Vision Fallback (last resort):** Capture a screenshot ONLY when the UI tree is opaque (`Canvas`, OpenGL/Unity, unlabeled custom icons, broken WebViews) or after a Tier 0/1 selector misses twice. Cache the anchor back into the playbook immediately so future runs stay at Tier 0.

## Golden Rule for Backend Verification

**Command execution success (`exitCode == 0`) != feature success.** Always re-read actual Android OS state via `DeviceDiagnosticsEngine` / `DeviceDataProvider<T>` (or read-only `adb shell dumpsys` / `settings`) and compare `expected` vs `actual`. Keep missing or unreadable values `null` (unknown), never fake `0` or `true`. See `references/device-backend-verification.md`.

## High-Speed System Design Principles

- **Persistent NDJSON Socket (`TCP_NODELAY`)**: Replace per-command `adb shell` spawns (~150-300ms each) with one long-lived socket via `adb forward tcp:8765 tcp:8765` (< 8ms round-trip).
- **Event-Driven Idle Gate**: Replace `sleep()` polling with a debounced `AccessibilityEvent` listener + `CountDownLatch` (`80-150ms` quiet window for native UI, `250-400ms` for WebViews).
- **Single-Pass Indexed DFS + Inline A11y**: Walk `rootInActiveWindow` once to build `O(1)` lookup maps (`byResId`, `byDesc`, `byText`), compute `screenSignature`, and run accessibility assertions in the same traversal.
- **Short-Key Bitmask Wire Format**: Encode flags as a single integer bitmask `f` (`1=clickable, 2=editable, 4=scrollable, 8=enabled, 16=focused, 32=checkable, 64=checked`) and omit empty strings to cut payload size by 60%-75%.
- **L1/L2 Cache + Circuit Breaker**: Keep hot `screenSignature` mappings in RAM LRU (L1) and verified playbooks on disk (L2). Trip a step's circuit breaker to Tier 1 diff recovery after 2 consecutive misses, then promote the healed selector back to L1/L2 once verified.

## Workflow

1. **Architecture & Setup**: Combine `AccessibilityService` with UI Automator and forward `tcp:8765` over ADB (`references/architecture-and-setup.md`).
2. **Serialize UI Tree to Compact JSON**: Walk `rootInActiveWindow` once, prune wrappers, hash `screenSignature`, and diff deltas (`references/ui-tree-and-caching.md`).
3. **Execute Actions & Batch Pipelines**: Route `CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`, and `BATCH` (`haltOnFail: true`) (`references/actions-and-assertions.md`).
4. **Verify UI + Real OS Backend**: Check inline A11y assertions, re-read actual device state via `DeviceDiagnosticsEngine` (`references/device-backend-verification.md`), and log redacted defects under `diagnostics/`.
5. **Fast Build & Smart Git-Diff Testing**: Run `scripts/smart_build_selector.py` (`--low-ram` on 8GB PCs for 1-2 Gradle workers), follow the layered test pyramid (`references/fast-build-and-test.md`), and compile verified flows into replayable playbooks (`references/playbook-engine.md`).

## Bundled Resources

- `references/system-design-architecture.md`: Mermaid architecture diagram, latency budget, NDJSON wire protocol, bitmask flags, event-driven idle gate, batch pipelining, and L1/L2 cache + circuit breaker.
- `references/device-backend-verification.md`: `DeviceDiagnosticsEngine`, `DeviceDataProvider<T>`, expected-vs-actual OS state verification, low-RAM Gradle preset, 5-layer bug detection matrix, `diagnostics/` report bundle, and multi-agent QA separation.
- `references/fast-build-and-test.md`: Android/Gradle fast build flags, incremental `--fastdeploy` install, layered test pyramid, fail-fast/parallel commands across languages, and watch mode.
- `references/architecture-and-setup.md`: Kotlin `AgentAccessibilityService`, XML config, manifest, ADB commands, and UI Automator harness.
- `references/ui-tree-and-caching.md`: Compact JSON schema, Kotlin single-pass serializer, `screenSignature` hashing, and delta diffs.
- `references/actions-and-assertions.md`: Command schemas, Kotlin action executor, inline accessibility assertions, and defect snapshot format.
- `references/playbook-engine.md`: Playbook JSON spec, selector fallback chain, and credit-savings breakdown.
- `scripts/playbook_runner.py`: Offline Python utility for `screenSignature` hashing, tree diffing, accessibility audits, and playbook validation.
- `scripts/fast_bridge_client.py`: Persistent `TCP_NODELAY` NDJSON client with playbook-to-`BATCH` compilation and `p50`/`p95` latency telemetry.
- `scripts/smart_build_selector.py`: Git-diff analyzer that selects minimal Android/Gradle build & test commands (with `--low-ram` 2-worker mode).
