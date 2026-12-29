---
name: android-ui-automation-agent
description: Build, run, test, and debug ultra-fast, low-cost Android UI automation using an on-device AccessibilityService, UI Automator, persistent TCP NDJSON bridge, single-pass indexed UI tree serialization, batch action pipelining, accessibility assertions, fast incremental build/test workflows, and zero-credit replayable playbooks. Use whenever the user asks to automate Android apps, serialize screen layouts/buttons to compact JSON, optimize automation speed/latency/system design, speed up Android/Gradle builds and tests, execute CLICK/SET_TEXT/SCROLL/SWIPE/BACK/WAIT_FOR or BATCH commands, run accessibility audits (missing labels, <48dp touch targets, disabled-but-clickable, duplicate labels), or turn repeated screenshot-based tasks into fast, zero-credit deterministic playbooks.
---
# Android UI Automation Agent

An engineering and execution workflow for ultra-fast, low-cost Android UI automation, testing, and debugging. It combines an on-device `AccessibilityService` with UI Automator, a persistent NDJSON socket bridge, single-pass indexed tree caching, pipelined batch execution, incremental build/test discipline, and zero-credit replayable playbooks.

## When to Use

- Building or optimizing an on-device `AccessibilityService` + UI Automator harness with ADB.
- Serializing Android screen layouts, buttons, text fields, and bounds into compact JSON without per-step screenshots.
- Executing single (`CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`) or pipelined (`BATCH`) JSON commands at sub-100ms latency.
- Running inline accessibility assertions and logging defect snapshots with hierarchy context.
- Speeding up Android/Gradle compiles, incremental installs, and layered unit-to-E2E testing loops.
- Converting repeated screenshot-based tasks into cached, deterministic zero-credit playbooks.

## Core Cost & Speed Ladder

Follow the **Tree-First, Playbook-First Escalation Ladder**:

1. **Tier 0 - Pipelined Playbook Replay (0 LLM credits, 0 screenshots, 1 IPC round-trip):** Pack consecutive deterministic steps into a single `BATCH` frame over a persistent TCP NDJSON socket using saved selector chains (`resourceId` -> `contentDescription` -> `text` -> relative `bounds`).
2. **Tier 1 - Compact JSON Diff (minimal text tokens):** On a new or changed screen, send only visible, pruned nodes using short wire keys (`i`, `r`, `t`, `d`, `c`, `b`, bitmask `f`) or just `{added, removed, changed}` deltas.
3. **Tier 2 - Targeted Vision Fallback (last resort):** Capture a screenshot ONLY when the UI tree is opaque (`Canvas`, OpenGL/Unity, unlabeled custom icons, broken WebViews) or after a Tier 0/1 selector misses twice. Cache the anchor back into the playbook immediately so future runs stay at Tier 0.

## High-Speed System Design Principles

Apply all five optimizations by default (full architecture and latency budget in `references/system-design-architecture.md`):

- **Persistent NDJSON Socket (`TCP_NODELAY`)**: Replace per-command `adb shell` spawns (~150-300ms each) with one long-lived socket via `adb forward tcp:8765 tcp:8765` (< 8ms round-trip).
- **Event-Driven Idle Gate**: Replace `sleep()` polling with a debounced `AccessibilityEvent` listener + `CountDownLatch` (`80-150ms` quiet window for native UI, `250-400ms` for WebViews).
- **Single-Pass Indexed DFS + Inline A11y**: Walk `rootInActiveWindow` once to build `O(1)` lookup maps (`byResId`, `byDesc`, `byText`), compute `screenSignature`, and run accessibility assertions in the same traversal.
- **Short-Key Bitmask Wire Format**: Encode flags as a single integer bitmask `f` (`1=clickable, 2=editable, 4=scrollable, 8=enabled, 16=focused, 32=checkable, 64=checked`) and omit empty strings to cut payload size by 60%-75%.
- **L1/L2 Cache + Circuit Breaker**: Keep hot `screenSignature` mappings in RAM LRU (L1) and verified playbooks on disk (L2). Trip a step's circuit breaker to Tier 1 diff recovery after 2 consecutive misses, then promote the healed selector back to L1/L2 once verified.

## Workflow

### 1. Architecture & Setup

Combine the on-device `AccessibilityService` (live tree, `performAction`, `dispatchGesture`, reactive event bus) with UI Automator (cold app launches, cross-app transitions, permission dialogs, XML dump fallback).

```bash
adb shell settings put secure enabled_accessibility_services <pkg>/<pkg>.AgentAccessibilityService
adb shell settings put secure accessibility_enabled 1
adb forward tcp:8765 tcp:8765
```

See `references/architecture-and-setup.md` for full Kotlin service, manifest, XML config, and UI Automator code.

### 2. Serialize UI Tree to Compact JSON

Walk `rootInActiveWindow` once, pruning invisible, zero-area, off-screen, and non-semantic wrapper nodes. Compute `screenSignature` (12-char SHA-256 of `package` + sorted `resourceId`/interactive class tokens) and emit delta diffs when staying on the same screen.

See `references/ui-tree-and-caching.md` for the Kotlin serializer, schema, and caching rules.

### 3. Execute Actions & Batch Pipelines

Route each command to the fastest primitive:

- `CLICK`: Prefer `ACTION_CLICK` on node or clickable ancestor; fall back to `dispatchGesture` tap at bounds center.
- `SET_TEXT`: Focus and run `ACTION_SET_TEXT` with `ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE`.
- `SCROLL` / `SWIPE`: Prefer `ACTION_SCROLL_FORWARD`/`BACKWARD`, else `GestureDescription` stroke path.
- `BACK` / `HOME`: Use `performGlobalAction(GLOBAL_ACTION_BACK)` or `UiDevice.pressBack()`.
- `WAIT_FOR`: Wait on event-driven idle latch until selector appears or timeout expires.
- `BATCH`: Execute multiple verified steps in one IPC round-trip, halting immediately on the first missed selector or failed `postCondition` and returning the compact diff.

See `references/actions-and-assertions.md` for full schemas and Kotlin executor.

### 4. Run Inline Accessibility Assertions

Flag defects automatically during the single DFS pass (0 LLM credits):

- `A11Y_MISSING_LABEL` (`HIGH`): Interactive node lacks both `text` and `contentDescription`.
- `A11Y_TOUCH_TARGET_SMALL` (`MEDIUM`): Width or height `< ceil(48 * densityDpi / 160)` px.
- `A11Y_DISABLED_CLICKABLE` (`MEDIUM`): `enabled == false` while `clickable == true`.
- `A11Y_DUPLICATE_LABEL` (`LOW`): Multiple visible interactive nodes share identical `(className, label)`.

### 5. Agent Loop, Verification & Fast Iteration

1. **Observe**: Read L1 cached/indexed compact JSON tree (skip screenshot unless Tier 2 applies).
2. **Plan**: Replay matching playbook as a `BATCH` frame first; invoke LLM only for unmapped flows or circuit-breaker recovery.
3. **Act**: Execute single command or pipelined batch over persistent TCP NDJSON (`haltOnFail: true`).
4. **Wait on Event**: Release on debounced `AccessibilityEvent` latch instead of fixed sleeps.
5. **Verify**: Check `postCondition`, record inline A11y defects, and follow the layered test pyramid in `references/fast-build-and-test.md` (unit tests first, targeted module builds + `--fastdeploy`, full E2E last).
6. **Compile Playbook**: Save verified sequences with resilient selector chains (`resourceId` -> `contentDescription` -> `text` -> normalized `relBounds`).

## Gotchas

- **Stale `AccessibilityNodeInfo` references**: Never reuse cached `nodeId` handles across window transitions. Always resolve against the latest indexed snapshot via selector chains.
- **Unlabeled icon buttons**: Use a one-time screenshot to identify, then store normalized `relBounds` (`[cx/w, cy/h]`) so future runs never need vision.
- **Fixed sleeps kill throughput**: Always use the debounced event-driven idle gate with a hard `timeoutMs` cap.
- **Unnecessary clean builds**: Never run `./gradlew clean` or full-repo E2E suites during tight edit-test loops; use targeted module builds, caching, and `--fastdeploy`.
- **Batching past volatile screens**: Split `BATCH` frames before unpredictable dialogs, OTP prompts, or network-dependent payment confirmations.
- **Self-healing safety**: Update a playbook's selector chain only after the recovery step's `postCondition` passes.

## Bundled Resources

- `references/system-design-architecture.md`: Full Mermaid diagram, latency budget table, NDJSON wire protocol, bitmask encoding, event-driven idle gate, batch pipelining, and L1/L2 cache + circuit breaker.
- `references/fast-build-and-test.md`: Android/Gradle fast build flags, incremental `--fastdeploy` install, layered test pyramid, fail-fast/parallel commands across languages, and watch mode.
- `references/architecture-and-setup.md`: Kotlin `AgentAccessibilityService`, XML config, manifest, ADB commands, and UI Automator harness.
- `references/ui-tree-and-caching.md`: Compact JSON schema, Kotlin single-pass serializer, `screenSignature` hashing, and delta diffs.
- `references/actions-and-assertions.md`: Command schemas, Kotlin action executor, inline accessibility assertions, and defect snapshot format.
- `references/playbook-engine.md`: Compile-once/replay-many-times playbook JSON spec, selector fallback chain, and credit-savings breakdown.
- `scripts/playbook_runner.py`: Offline Python utility for `screenSignature` hashing, tree diffing, accessibility audits, and playbook validation.
- `scripts/fast_bridge_client.py`: Persistent `TCP_NODELAY` NDJSON client with playbook-to-`BATCH` compilation and `p50`/`p95` latency telemetry.
