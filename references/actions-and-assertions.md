# Agent Actions & Accessibility Assertions

## 1. Structured Action Command Schema

Every agent decision emits a single JSON command object:

```json
{ "action": "CLICK", "target": { "resourceId": "com.example.shop:id/btn_cart" } }
{ "action": "SET_TEXT", "target": { "resourceId": "com.example.shop:id/search_input" }, "value": "wireless mouse" }
{ "action": "SCROLL", "target": { "className": "RecyclerView" }, "direction": "FORWARD" }
{ "action": "SWIPE", "from": [540, 1800], "to": [540, 600], "durationMs": 300 }
{ "action": "BACK" }
{ "action": "WAIT_FOR", "target": { "text": "Order confirmed" }, "timeoutMs": 5000 }
```

## 2. Selector Resolution Order

When locating a target node in the current live `AccessibilityNodeInfo` tree, resolve strictly in this priority order (most resilient first):

1. `resourceId` (exact match, optionally scoped by `text` or `contentDescription` if repeated in a list)
2. `contentDescription` (exact match, then case-insensitive substring)
3. `text` (exact match, then case-insensitive substring)
4. `nodeId` (only valid if the tree has not changed since the last snapshot)
5. Relative screen coordinates `[cx / screenWidth, cy / screenHeight]` (fallback for unlabeled icons or custom `Canvas` views)

## 3. Kotlin Action Dispatcher

```kotlin
import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.graphics.Rect
import android.os.Bundle
import android.view.accessibility.AccessibilityNodeInfo

class AgentActionExecutor(private val service: AgentAccessibilityService) {

    fun clickNode(node: AccessibilityNodeInfo): Boolean {
        var current: AccessibilityNodeInfo? = node
        while (current != null) {
            if (current.isClickable && current.isEnabled) {
                if (current.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                    return true
                }
            }
            current = current.parent
        }
        val rect = Rect()
        node.getBoundsInScreen(rect)
        return service.tapAt(rect.exactCenterX(), rect.exactCenterY())
    }

    fun setText(node: AccessibilityNodeInfo, value: String): Boolean {
        node.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, value)
        }
        return node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
    }

    fun scroll(node: AccessibilityNodeInfo, forward: Boolean): Boolean {
        val action = if (forward) {
            AccessibilityNodeInfo.ACTION_SCROLL_FORWARD
        } else {
            AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD
        }
        return node.performAction(action)
    }

    fun swipe(x1: Float, y1: Float, x2: Float, y2: Float, durationMs: Long = 300L): Boolean {
        val path = Path().apply {
            moveTo(x1, y1)
            lineTo(x2, y2)
        }
        val stroke = GestureDescription.StrokeDescription(path, 0L, durationMs)
        val gesture = GestureDescription.Builder().addStroke(stroke).build()
        return service.dispatchGesture(gesture, null, null)
    }

    fun back(): Boolean =
        service.performGlobalAction(AccessibilityService.GLOBAL_ACTION_BACK)
}
```

## 4. Automated Accessibility Assertions

Run these deterministic checks after every screen transition (0 LLM credits):

| Rule ID | Severity | Condition | Why It Matters |
| --- | --- | --- | --- |
| `A11Y_MISSING_LABEL` | `HIGH` | Interactive node (`clickable` or `editable`) has empty `text` AND empty `contentDescription` | Screen readers announce "Unlabeled button" and agents must fall back to screenshots |
| `A11Y_TOUCH_TARGET_SMALL` | `MEDIUM` | Interactive node width OR height `< ceil(48 * densityDpi / 160)` px | Hard to tap reliably for users and prone to mis-taps |
| `A11Y_DISABLED_CLICKABLE` | `MEDIUM` | `enabled == false && clickable == true` | Confuses both assistive tech and automated clickers |
| `A11Y_DUPLICATE_LABEL` | `LOW` | Two or more visible interactive nodes share identical `(className, label)` where label is non-empty | Ambiguous focus announcements and unstable selector matching |

## 5. Defect Snapshot Format

Whenever an assertion fails or a flow step cannot verify its post-condition, emit a compact defect record:

```json
{
  "defectId": "def_20261229_001",
  "ruleId": "A11Y_TOUCH_TARGET_SMALL",
  "severity": "MEDIUM",
  "package": "com.example.shop",
  "screenSignature": "a91f4c2b8e10",
  "node": {
    "nodeId": "n_14",
    "resourceId": "com.example.shop:id/icon_close",
    "className": "ImageButton",
    "boundsInScreen": [980, 120, 1044, 184],
    "measuredDp": [24.4, 24.4],
    "minRequiredDp": 48.0
  },
  "hierarchySnapshotPath": "snapshots/def_20261229_001_tree.json"
}
```
