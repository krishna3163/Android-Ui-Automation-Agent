#!/usr/bin/env python3
"""Offline utilities for Android UI tree hashing, diffing, accessibility audits, and playbook checks."""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


def compute_screen_signature(tree: dict[str, Any], include_text: bool = False) -> str:
    pkg = tree.get("package", "")
    tokens: list[str] = []
    for node in tree.get("nodes", []):
        cls = node.get("className", "View")
        res_id = node.get("resourceId", "")
        if res_id:
            tokens.append(f"{cls}:{res_id}")
        elif include_text:
            label = node.get("text") or node.get("contentDescription") or ""
            if label:
                tokens.append(f"{cls}:{label}")
    raw = "|".join([pkg, *sorted(set(tokens))])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def diff_trees(prev_tree: dict[str, Any], curr_tree: dict[str, Any]) -> dict[str, Any]:
    def key_fn(n: dict[str, Any]) -> str:
        return n.get("resourceId") or f"{n.get('className')}:{n.get('boundsInScreen')}"

    prev_map = {key_fn(n): n for n in prev_tree.get("nodes", [])}
    curr_map = {key_fn(n): n for n in curr_tree.get("nodes", [])}

    added = [curr_map[k] for k in curr_map if k not in prev_map]
    removed = [prev_map[k] for k in prev_map if k not in curr_map]
    changed = []
    for k in curr_map:
        if k in prev_map:
            old, new = prev_map[k], curr_map[k]
            fields = ("text", "contentDescription", "enabled", "focused", "checked", "boundsInScreen")
            deltas = {f: new.get(f) for f in fields if old.get(f) != new.get(f)}
            if deltas:
                changed.append({"key": k, "nodeId": new.get("nodeId"), "changes": deltas})

    return {
        "screenSignature": curr_tree.get("screenSignature") or compute_screen_signature(curr_tree),
        "addedCount": len(added),
        "removedCount": len(removed),
        "changedCount": len(changed),
        "added": added,
        "removed": removed,
        "changed": changed,
    }


def run_accessibility_assertions(tree: dict[str, Any]) -> list[dict[str, Any]]:
    defects: list[dict[str, Any]] = []
    density_dpi = int(tree.get("densityDpi", 420))
    min_px = math.ceil(48 * density_dpi / 160)
    seen_labels: dict[tuple[str, str], list[str]] = {}

    for node in tree.get("nodes", []):
        is_interactive = any(
            bool(node.get(flag, False))
            for flag in ("clickable", "editable", "checkable")
        )
        if not is_interactive:
            continue

        node_id = node.get("nodeId", "")
        res_id = node.get("resourceId", "")
        cls = node.get("className", "View")
        text = (node.get("text") or "").strip()
        desc = (node.get("contentDescription") or "").strip()
        label = text or desc
        bounds = node.get("boundsInScreen", [0, 0, 0, 0])
        width = max(0, bounds[2] - bounds[0])
        height = max(0, bounds[3] - bounds[1])

        if not label:
            defects.append({
                "ruleId": "A11Y_MISSING_LABEL",
                "severity": "HIGH",
                "nodeId": node_id,
                "resourceId": res_id,
                "className": cls,
                "boundsInScreen": bounds,
            })
        else:
            seen_labels.setdefault((cls, label), []).append(node_id)

        if width < min_px or height < min_px:
            defects.append({
                "ruleId": "A11Y_TOUCH_TARGET_SMALL",
                "severity": "MEDIUM",
                "nodeId": node_id,
                "resourceId": res_id,
                "className": cls,
                "boundsInScreen": bounds,
                "measuredPx": [width, height],
                "minRequiredPx": min_px,
            })

        if node.get("enabled") is False and node.get("clickable") is True:
            defects.append({
                "ruleId": "A11Y_DISABLED_CLICKABLE",
                "severity": "MEDIUM",
                "nodeId": node_id,
                "resourceId": res_id,
                "className": cls,
                "boundsInScreen": bounds,
            })

    for (cls, label), node_ids in seen_labels.items():
        if len(node_ids) > 1:
            defects.append({
                "ruleId": "A11Y_DUPLICATE_LABEL",
                "severity": "LOW",
                "className": cls,
                "label": label,
                "nodeIds": node_ids,
            })

    return defects


def validate_playbook(playbook: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for req in ("playbookId", "package", "steps"):
        if req not in playbook:
            errors.append(f"Missing required field: {req}")
    steps = playbook.get("steps", [])
    if not isinstance(steps, list) or not steps:
        errors.append("steps must be a non-empty list")
        return errors
    valid_actions = {"CLICK", "SET_TEXT", "SCROLL", "SWIPE", "BACK", "HOME", "WAIT_FOR"}
    for i, step in enumerate(steps):
        action = step.get("action")
        if action not in valid_actions:
            errors.append(f"Step {i}: invalid action '{action}'")
        if action in {"CLICK", "SET_TEXT", "WAIT_FOR"} and not step.get("selectors"):
            errors.append(f"Step {i}: '{action}' requires at least one selector")
    return errors


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: playbook_runner.py <audit|diff|hash|validate> <file.json> [file2.json]")
        return 1

    cmd = sys.argv[1]
    data1 = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))

    if cmd == "hash":
        print(compute_screen_signature(data1))
    elif cmd == "audit":
        print(json.dumps(run_accessibility_assertions(data1), indent=2))
    elif cmd == "diff":
        if len(sys.argv) < 4:
            print("diff requires two JSON tree files")
            return 1
        data2 = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
        print(json.dumps(diff_trees(data1, data2), indent=2))
    elif cmd == "validate":
        errs = validate_playbook(data1)
        print(json.dumps({"valid": not errs, "errors": errs}, indent=2))
        return 0 if not errs else 2
    else:
        print(f"Unknown command: {cmd}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
