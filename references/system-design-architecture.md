# High-Speed System Design Architecture

This architecture eliminates the five classic bottlenecks in Android UI automation: per-command `adb shell` process spawns, polling loops, full-tree re-traversal, verbose JSON keys, and one-step-per-round-trip IPC.

## 1. End-to-End Architecture

```mermaid
flowchart LR
    Agent["AI Agent (Tier 1/2)"] -->|Only on miss / new flow| Runner["Playbook & Batch Runner"]
    Runner <-->|Persistent TCP NDJSON (adb forward)| Bridge["On-Device Socket Server"]
    Bridge --> Pipeline["Batch Pipeline Executor"]
    Pipeline --> Index["O(1) Node Index + Inline A11y"]
    Index <--> Cache["L1 RAM LRU Cache (screenSig)"]
    Cache <--> Disk["L2 Disk Playbooks / Registry"]
    EventBus["AccessibilityEvent Bus"] -->|Debounced Signal (no polling)| Index
    Pipeline -->|Fast Path| A11y["AccessibilityService performAction"]
    Pipeline -->|Fallback| UIA["UI Automator / GestureDescription"]
```

## 2. Latency Budget: Baseline vs. Optimized

| Stage (Per Step) | Baseline (ADB + Screenshot + LLM) | System-Design Optimized (Tier 0 Replay) | Speedup |
| --- | --- | --- | --- |
| IPC / Transport | 150-300 ms (`adb shell` spawn) | 2-8 ms (persistent TCP NDJSON) | ~30x |
| Observation | 400-900 ms (screencap PNG) | 5-15 ms (single-pass indexed tree) | ~50x |
| Idle Detection | 500-1500 ms (fixed `sleep`) | 30-120 ms (event-driven latch) | ~12x |
| Selector Lookup | 20-80 ms (linear scan / XPath) | < 1 ms (`O(1)` hash map index) | ~40x |
| Planning (LLM) | 1500-6000 ms (vision call) | **0 ms** (cached playbook / batch) | Infinite |
| **Total (10-step flow)** | **30-90 s** | **0.4-1.5 s** | **~50x-60x** |

## 3. Persistent NDJSON Wire Protocol

Keep one TCP socket open via `adb forward tcp:8765 tcp:8765` (with `TCP_NODELAY` enabled). Send one compact JSON object per line (`\n`-delimited).

### Request (Single or Pipelined Batch)

```json
{"id":"req_42","op":"BATCH","haltOnFail":true,"steps":[{"op":"CLICK","sel":{"r":"com.app:id/search"},"waitMs":800},{"op":"SET_TEXT","sel":{"r":"com.app:id/search"},"v":"headphones","post":{"tc":"headphones"}}]}
```

### Response (Minimal Status)

```json
{"id":"req_42","ok":true,"done":2,"sig":"a91f4c2b8e10","latMs":94,"defects":0}
```

On failure, return only the failing step index and the compact delta diff:

```json
{"id":"req_42","ok":false,"done":1,"failIdx":1,"err":"SELECTOR_MISS","diff":{"add":[],"rem":[],"chg":[]}}
```

## 4. Ultra-Compact Node Encoding (Bitmask Flags)

Use short wire keys and a single integer bitmask `f` for interaction flags to cut payload size by 60%-75%:

| Short Key | Full Field | Type |
| --- | --- | --- |
| `i` | `nodeId` | string (`n1`) |
| `r` | `resourceId` | string (omitted if empty) |
| `t` | `text` | string (omitted if empty) |
| `d` | `contentDescription` | string (omitted if empty) |
| `c` | `className` | simple name (`Btn`, `Edit`, `Txt`, or class suffix) |
| `b` | `boundsInScreen` | `[l, t, r, b]` int array |
| `f` | `flags` | bitmask int (see below) |

Flag bitmask `f`:

- `1` (`1 << 0`): `clickable`
- `2` (`1 << 1`): `editable`
- `4` (`1 << 2`): `scrollable`
- `8` (`1 << 3`): `enabled`
- `16` (`1 << 4`): `focused`
- `32` (`1 << 5`): `checkable`
- `64` (`1 << 6`): `checked`

Omit empty strings (`r`, `t`, `d`) and expand short keys back to full names only inside developer-facing defect reports.

## 5. Single-Pass Indexed Tree + Inline Accessibility Audit

Walk `rootInActiveWindow` **once** per screen change and simultaneously:

1. Prune invisible/off-screen/zero-area subtrees immediately (early exit).
2. Populate `O(1)` lookup maps:
   - `byResId[resId]`
   - `byDesc[desc.lowercase()]`
   - `byText[text.lowercase()]`
3. Evaluate accessibility assertions inline (`A11Y_MISSING_LABEL`, `A11Y_TOUCH_TARGET_SMALL`, `A11Y_DISABLED_CLICKABLE`, `A11Y_DUPLICATE_LABEL`).
4. Compute `screenSignature` (12-char SHA-256 of `package` + sorted `resourceId`/interactive class tokens).

Never traverse the tree a second time for assertions or selector lookup.

## 6. Reactive Event-Driven Idle Gate (Zero Polling)

Replace `while { Thread.sleep(50) }` loops with a debounced `ScheduledExecutorService` + `CountDownLatch`:

- On each `TYPE_WINDOW_STATE_CHANGED`, `TYPE_WINDOW_CONTENT_CHANGED`, or `TYPE_VIEW_SCROLLED`, reset a single debounce timer (`quietMs = 80-150ms` for native views, `250-400ms` for WebViews).
- When the debounce fires without new events, release all waiters on the latch instantly and mark the snapshot dirty so the next read rebuilds once.
- Add a hard `timeoutMs` cap so animations or live tickers never stall the runner.

## 7. Speculative Batch Pipelining

When replaying a known playbook segment with consecutive deterministic steps, pack up to `N` steps (recommended `N <= 10`) into a single `BATCH` frame:

- On-device executor runs step `k`, waits on the event-driven idle gate, checks `postCondition`, and immediately runs step `k+1` without talking to the host PC or LLM.
- If any step fails its selector or `postCondition`, the executor halts immediately at step `k`, returns `failIdx: k` and the compact delta diff, and leaves the UI untouched for single-step Tier 1 recovery.

## 8. Two-Level Cache & Adaptive Circuit Breaker

- **L1 Cache (On-Device RAM LRU, max 128 screens)**: Maps `screenSignature -> compiled selector offsets + known defects`. Lookup takes `< 1 ms`.
- **L2 Cache (Local Disk JSON/SQLite)**: Persists verified playbooks, selector fallback chains, and historical failure counts across sessions.
- **Circuit Breaker per Playbook Step**:
  - `CLOSED` (normal): Execute Tier 0 selector chain directly.
  - `OPEN` (after 2 consecutive failures on same step): Skip repeated retries, trigger Tier 1 compact diff recovery immediately.
  - `HALF_OPEN` (after recovery patch): Run the patched selector; if verified on 2 runs, close circuit and persist updated playbook version to L2.
