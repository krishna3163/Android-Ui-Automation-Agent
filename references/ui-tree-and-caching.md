# UI Tree Serialization & Screen Caching

The biggest cost driver in AI-driven mobile automation is sending full-screen images to a vision model on every step. Serializing the live `AccessibilityNodeInfo` tree into a compact, pruned JSON payload cuts token usage dramatically and enables deterministic caching.

## 1. Compact JSON Output Schema

```json
{
  "package": "com.example.shop",
  "screenSignature": "a91f4c2b8e10",
  "screenSize": [1080, 2400],
  "densityDpi": 420,
  "timestampMs": 1735467290000,
  "nodes": [
    {
      "nodeId": "n_1",
      "resourceId": "com.example.shop:id/search_input",
      "text": "",
      "contentDescription": "Search products",
      "className": "EditText",
      "boundsInScreen": [48, 132, 920, 258],
      "clickable": true,
      "editable": true,
      "scrollable": false,
      "enabled": true,
      "focused": false,
      "checkable": false,
      "checked": false
    },
    {
      "nodeId": "n_2",
      "resourceId": "com.example.shop:id/btn_cart",
      "text": "Cart",
      "contentDescription": "Shopping cart, 2 items",
      "className": "ImageButton",
      "boundsInScreen": [936, 132, 1044, 258],
      "clickable": true,
      "editable": false,
      "scrollable": false,
      "enabled": true,
      "focused": false,
      "checkable": false,
      "checked": false
    }
  ]
}
```

## 2. Pruning Rules (Keep Tokens Tiny)

Drop a node from the serialized JSON (while still recursing into its children) when ALL of the following hold:

- It is not clickable, editable, scrollable, checkable, or long-clickable.
- It has empty `text` and empty `contentDescription`.
- It has no meaningful `resourceId` needed as an anchor.

Drop a node and its entire subtree when ANY of the following hold:

- `isVisibleToUser == false`.
- Bounding rectangle has zero or negative width or height (`right <= left || bottom <= top`).
- Bounding rectangle lies completely outside the screen bounds (`[0, 0, screenWidth, screenHeight]`).

Shorten `className` to its simple name (`android.widget.Button` -> `Button`) to save tokens while preserving role semantics.

## 3. Kotlin Recursive Serializer

```kotlin
import android.graphics.Rect
import android.view.accessibility.AccessibilityNodeInfo
import org.json.JSONArray
import org.json.JSONObject
import java.security.MessageDigest

class UiTreeSerializer(
    private val screenWidth: Int,
    private val screenHeight: Int,
    private val densityDpi: Int
) {
    private var counter = 0

    fun serialize(root: AccessibilityNodeInfo?): JSONObject {
        counter = 0
        val nodesArray = JSONArray()
        val idTokens = mutableListOf<String>()

        if (root != null) {
            walk(root, nodesArray, idTokens)
        }

        val pkg = root?.packageName?.toString().orEmpty()
        val sig = computeSignature(pkg, idTokens)

        return JSONObject().apply {
            put("package", pkg)
            put("screenSignature", sig)
            put("screenSize", JSONArray().put(screenWidth).put(screenHeight))
            put("densityDpi", densityDpi)
            put("timestampMs", System.currentTimeMillis())
            put("nodes", nodesArray)
        }
    }

    private fun walk(
        node: AccessibilityNodeInfo,
        out: JSONArray,
        idTokens: MutableList<String>
    ) {
        if (!node.isVisibleToUser) return

        val rect = Rect()
        node.getBoundsInScreen(rect)
        if (rect.width() <= 0 || rect.height() <= 0) return
        if (rect.right <= 0 || rect.bottom <= 0 || rect.left >= screenWidth || rect.top >= screenHeight) {
            return
        }

        val resId = node.viewIdResourceName.orEmpty()
        val text = node.text?.toString().orEmpty().trim()
        val desc = node.contentDescription?.toString().orEmpty().trim()
        val isInteractive = node.isClickable || node.isEditable || node.isScrollable ||
            node.isCheckable || node.isLongClickable

        if (isInteractive || text.isNotEmpty() || desc.isNotEmpty()) {
            counter += 1
            val simpleClass = node.className?.toString()?.substringAfterLast('.') ?: "View"

            if (resId.isNotEmpty()) {
                idTokens.add("$simpleClass:$resId")
            } else if (isInteractive) {
                idTokens.add("$simpleClass:${if (text.isNotEmpty()) text else desc}")
            }

            out.put(JSONObject().apply {
                put("nodeId", "n_$counter")
                put("resourceId", resId)
                put("text", text)
                put("contentDescription", desc)
                put("className", simpleClass)
                put("boundsInScreen", JSONArray()
                    .put(rect.left).put(rect.top).put(rect.right).put(rect.bottom))
                put("clickable", node.isClickable)
                put("editable", node.isEditable)
                put("scrollable", node.isScrollable)
                put("enabled", node.isEnabled)
                put("focused", node.isFocused)
                put("checkable", node.isCheckable)
                put("checked", node.isChecked)
            })
        }

        for (i in 0 until node.childCount) {
            val child = node.getChild(i) ?: continue
            walk(child, out, idTokens)
        }
    }

    private fun computeSignature(pkg: String, tokens: List<String>): String {
        val normalized = (listOf(pkg) + tokens.distinct().sorted()).joinToString("|")
        val digest = MessageDigest.getInstance("SHA-256").digest(normalized.toByteArray())
        return digest.joinToString("") { "%02x".format(it) }.take(12)
    }
}
```

## 4. Screen Signature Caching & Delta Diffs

- **Cache Hit**: When `screenSignature` matches a previously mapped screen, look up the cached element map or next playbook step directly. Zero LLM call required.
- **Delta Diffs**: When an action stays on the same screen (for example, typing into a search box or toggling a checkbox), send only `{ added, removed, changed }` nodes instead of the full tree. This typically reduces token count by 70%-90%.
- **Volatility Note**: Dynamic text like timestamps or counters can mutate `screenSignature`. If a screen has volatile counters, hash only `package`, `resourceId`, and `className` for the layout signature, and keep `text` strictly for selector matching.
