# Playbook Engine: Zero-Credit Repeated Task Automation

The primary way to slash AI credits/quotas on repeated Android tasks is **Compile Once, Replay Many Times**:

1. **First run (Explore / Record)**: Use the compact JSON UI tree (vision screenshot only as last resort). Verify each step, then save the action sequence and resilient selector chains into a JSON playbook.
2. **Repeated runs (Replay Mode)**: Execute the playbook deterministically with a local runner (`0` LLM calls, `0` screenshot analyses).
3. **Self-healing (Exception Only)**: Wake the LLM only if a step fails to match or its post-condition fails after retry. Send only the compact JSON diff for single-step recovery, then patch the playbook once verified.

## 1. Playbook JSON Schema

```json
{
  "playbookId": "shop_add_item_to_cart",
  "version": 1,
  "package": "com.example.shop",
  "variables": ["query"],
  "steps": [
    {
      "stepId": "s1_tap_search",
      "expectedScreenSignature": "a91f4c2b8e10",
      "action": "CLICK",
      "selectors": [
        { "resourceId": "com.example.shop:id/search_input" },
        { "contentDescription": "Search products" },
        { "relBounds": [0.45, 0.08] }
      ],
      "postCondition": { "focused": true, "resourceId": "com.example.shop:id/search_input" },
      "timeoutMs": 3000
    },
    {
      "stepId": "s2_enter_query",
      "action": "SET_TEXT",
      "selectors": [
        { "resourceId": "com.example.shop:id/search_input" }
      ],
      "valueTemplate": "${query}",
      "postCondition": { "textContains": "${query}" },
      "timeoutMs": 3000
    }
  ]
}
```

## 2. Selector Chain Rules

Always store at least 2 fallback selectors per step when available:

1. **Primary**: `resourceId` (fastest, survives translations and theme changes).
2. **Secondary**: `contentDescription` or `text` (survives minor resource renames).
3. **Tertiary**: `relBounds` (`[centerX / screenWidth, centerY / screenHeight]`) normalized to `[0.0, 1.0]` so it works across screen resolutions.

Never save raw `nodeId` (`n_12`) or absolute pixel coordinates (`[540, 192]`) as the primary selector in a playbook.

## 3. Credit-Savings Breakdown

| Execution Mode | Screenshot Calls | LLM Calls (10-step flow) | Typical Latency |
| --- | --- | --- | --- |
| Screenshot-every-step vision agent | 10-12 | 10-12 (high cost) | 30-90s |
| JSON UI tree agent (new/unmapped flow) | 0-1 | 10 (low text cost) | 10-25s |
| Cached playbook replay (repeated task) | 0 | **0** | **2-5s** |
| Cached playbook + 1 self-heal step | 0-1 | 1 | 4-8s |

## 4. Playbook Replay & Self-Heal Algorithm

```text
for each step in playbook.steps:
    1. Wait for AccessibilityService idle event (quietMs=350, timeoutMs=step.timeoutMs)
    2. Observe compact JSON tree (no screenshot)
    3. Try selectors in order until one matches an enabled node
    4. If matched:
         - Execute action (CLICK / SET_TEXT / SCROLL / SWIPE / BACK)
         - Wait for idle event
         - Verify step.postCondition
         - If verified -> continue to next step (0 credits used)
    5. If selector missing or postCondition failed (after 1 retry):
         - Compute compact diff against last valid tree snapshot
         - Call LLM ONCE with: failed step goal + compact JSON diff
           (attach screenshot ONLY if tree has no semantic labels)
         - Execute recovery action and verify postCondition
         - If verified -> update playbook selectors for this step (bumps version)
         - Else -> abort and log defect snapshot with hierarchy JSON
```

## 5. Best Practices for Parameterized Tasks

- Extract dynamic inputs (`query`, `recipient`, `amount`, `date`) into `variables` using `${varName}` placeholders so one playbook covers thousands of repeated runs.
- Run `assert_accessibility()` during the first recording pass and flag screens with missing `resourceId` or `contentDescription` so developers can add labels and eliminate screenshot fallbacks permanently.
- Keep playbooks small and modular (one goal per playbook, 3-15 steps) so sub-flows like `login`, `dismiss_banners`, and `open_settings` can be reused across tests.
