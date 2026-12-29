---
name: android-ui-automation-agent
description: Build, run, test, and debug low-cost Android UI automation using an on-device AccessibilityService, UI Automator, ADB, compact JSON UI tree serialization, accessibility assertions, and replayable zero-credit automation playbooks. Use whenever the user asks to automate Android apps, inspect or serialize screen layouts/buttons to JSON, execute CLICK/SET_TEXT/SCROLL/SWIPE/BACK/WAIT_FOR commands, run accessibility audits (missing labels, <48dp touch targets, disabled-but-clickable, duplicate labels), debug Android UI flows, or turn repeated screenshot-based tasks into fast, low-token/low-credit deterministic playbooks.
---
# Android UI Automation Agent

An engineering and execution workflow for reliable, low-cost Android UI automation, testing, and debugging. It replaces expensive per-step screenshot vision calls with a structured JSON UI tree from an on-device `AccessibilityService`, paired with UI Automator for app startup and system dialogs, and compiles repeated tasks into replayable zero-credit playbooks.

## When to Use

- Building or hooking up an on-device `AccessibilityService` with UI Automator (`UiDevice`, `BySelector`, `dumpWindowHierarchy`) and ADB.
- Serializing Android screen layouts, buttons, text fields, and bounds into compact JSON so an AI agent knows exact element positions without analyzing screenshots.
- Executing structured JSON actions (`CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`) against live Android apps.
- Running automated accessibility assertions and generating defect snapshots for QA and debugging.
- Converting repeated tasks into cached, deterministic playbooks to drastically reduce LLM token/credit usage and speed up execution.

## Core Cost-Optimization Rule

Follow the **Tree-First, Playbook-First Escalation Ladder** to minimize credits and latency:

1. **Tier 0 - Cached Playbook Replay (0 LLM credits, 0 screenshots):** If a verified JSON playbook matches the target task and screen signature, execute steps deterministically using saved selector chains (`resourceId` -> `contentDescription` -> `text` -> relative `bounds`).
2. **Tier 1 - Compact JSON Diff (minimal text tokens):** On a new or changed screen, serialize only visible, pruned nodes (or just the diff from the previous tree). Never send a screenshot when `resourceId`, `text`, or `contentDescription` uniquely identifies the target.
3. **Tier 2 - Targeted Vision Fallback (high credits, last resort):** Capture and analyze a screenshot ONLY when the UI tree is opaque (OpenGL/Unity games, raw `Canvas`, unlabeled custom icons, or broken WebViews) or when a Tier 0/1 selector fails twice. Once the element is found, record its bounds ratio and nearby anchor into the playbook so future runs stay at Tier 0.

## Workflow

### 1. Architecture & Setup

Combine two complementary Android layers:

- **On-Device `AccessibilityService`**: Reads `rootInActiveWindow` in real time, executes `ACTION_CLICK` / `ACTION_SET_TEXT` / `GestureDescription`, and listens for `TYPE_WINDOW_STATE_CHANGED` / `TYPE_WINDOW_CONTENT_CHANGED` events to replace blind `sleep()` calls.
- **UI Automator Harness**: Handles cold app launches, cross-app transitions, permission/system prompts, and `dumpWindowHierarchy()` fallback when the accessibility bridge is blocked.

Enable the service and forward the local bridge port over ADB (details and full Kotlin code in `references/architecture-and-setup.md`):

```bash
adb shell settings put secure enabled_accessibility_services <pkg>/<pkg>.AgentAccessibilityService
adb shell settings put secure accessibility_enabled 1
adb forward tcp:8765 tcp:8765
```

### 2. Serialize UI Tree to Compact JSON

Walk `rootInActiveWindow` recursively and keep the payload tiny for agent reasoning and caching:

- Prune invisible, zero-area, off-screen, or non-interactive wrapper nodes that add no semantic text.
- Emit only essential fields per node: `nodeId`, `resourceId`, `text`, `contentDescription`, `className`, `boundsInScreen` (`[left, top, right, bottom]`), and compact interaction flags (`clickable`, `editable`, `scrollable`, `enabled`, `focused`, `checkable`, `checked`).
- Compute a deterministic `screenSignature` hash from `packageName` plus sorted key `resourceId` values and structural hints so repeated visits hit cache instantly.
- Send only node diffs after actions when the screen stays on the same `screenSignature`.

See `references/ui-tree-and-caching.md` for the full Kotlin serializer, JSON schema, and diffing logic.

### 3. Execute Structured Agent Actions

Accept strict JSON commands and route each to the fastest reliable primitive:

- `CLICK`: Prefer `node.performAction(ACTION_CLICK)` on the target or nearest clickable ancestor; fall back to `dispatchGesture` tap at the bounds center for non-standard views.
- `SET_TEXT`: Focus the node and invoke `ACTION_SET_TEXT` with `ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE`; clear existing text first when replacing.
- `SCROLL` / `SWIPE`: Use `ACTION_SCROLL_FORWARD`/`BACKWARD` on scrollable containers, or `GestureDescription` stroke paths for directional swipes.
- `BACK` / `HOME`: Use `performGlobalAction(GLOBAL_ACTION_BACK)` or `UiDevice.pressBack()`.
- `WAIT_FOR`: Poll accessibility events until a matching selector appears or timeout expires.

See `references/actions-and-assertions.md` for the full command schema and Kotlin dispatcher.

### 4. Run Accessibility Assertions

On every new screen (or during test/debug runs), audit all interactive nodes automatically with zero LLM credits:

- **Missing label**: Clickable/editable node lacks both `text` and `contentDescription`.
- **Small touch target**: Width or height is under `48dp` (computed as `48 * densityDpi / 160` px).
- **Disabled-but-clickable**: Node reports `enabled == false` while `clickable == true`.
- **Duplicate focusable labels**: Multiple visible sibling/interactive nodes share the exact same label and role without distinct `resourceId`s or context.

Log every defect with `screenSignature`, `nodeId`, `resourceId`, `className`, `boundsInScreen`, severity, and the compact hierarchy snapshot.

### 5. Agent Loop, Verification & Playbook Compilation

Run the closed verification loop:

1. **Observe**: Read compact JSON tree (skip screenshot unless Tier 2 applies).
2. **Plan**: Match current `screenSignature` against cached playbooks first; call the LLM only for unmapped steps or recovery.
3. **Act**: Dispatch one structured JSON command.
4. **Wait for Idle/Event**: Wait for `TYPE_WINDOW_STATE_CHANGED` / `TYPE_WINDOW_CONTENT_CHANGED` settle window (typically 300-800ms quiet time, capped at timeout).
5. **Verify**: Confirm expected post-condition (`text`, `resourceId`, or `screenSignature` transition) and run accessibility assertions.
6. **Compile Playbook**: After a new flow passes, save the step sequence as a reusable JSON playbook with fallback selector chains (`resourceId` -> `contentDescription` -> `text` -> relative `bounds`).

Use `scripts/playbook_runner.py` to hash trees, compute deltas, run accessibility assertions offline on dumped JSON trees, and validate playbook schemas.

## Gotchas

- **Stale `AccessibilityNodeInfo` references**: Never reuse cached `nodeId` handles across window transitions. Always resolve against the latest tree snapshot using selector chains.
- **Unlabeled icon buttons**: When a node has no `resourceId`, `text`, or `contentDescription`, use a one-time screenshot to identify it, then save its relative bounds `(cx/width, cy/height)` and sibling anchor in the playbook so later runs do not need vision.
- **Animations and loading spinners**: Acting before animations settle causes missed clicks. Wait for window idle events plus a short debounce instead of hard-coding long sleeps.
- **System permission dialogs**: `AccessibilityService` can miss overlay permission prompts on some OEM ROMs. Handle system prompts through UI Automator (`By.pkg("com.android.permissioncontroller")` or package installer).
- **Token bloat from deep layouts**: Deep `FrameLayout`/`LinearLayout` wrappers inflate JSON 5x-10x. Always flatten non-semantic wrappers during serialization.
- **Self-healing safety**: When a cached playbook step fails on a changed app UI, fall back to Tier 1 (compact JSON diff) for single-step recovery and only auto-update the playbook after post-condition verification succeeds.

## Bundled Resources

- `references/architecture-and-setup.md`: Full Kotlin `AgentAccessibilityService`, XML config, manifest snippet, ADB enablement, and UI Automator harness setup.
- `references/ui-tree-and-caching.md`: Compact JSON schema, Kotlin recursive tree serializer with pruning, `screenSignature` hashing, and delta diff format.
- `references/actions-and-assertions.md`: Command schemas (`CLICK`, `SET_TEXT`, `SCROLL`, `SWIPE`, `BACK`, `WAIT_FOR`), Kotlin action executor, accessibility assertion engine, and defect log format.
- `references/playbook-engine.md`: Compile-once/replay-many-times playbook JSON spec, selector fallback chain, self-healing loop, and credit-saving patterns.
- `scripts/playbook_runner.py`: Standalone Python utility for `screenSignature` hashing, tree diffing, offline accessibility assertions, and playbook validation.
