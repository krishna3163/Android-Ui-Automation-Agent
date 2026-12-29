#!/usr/bin/env python3
"""Smart Git-diff analyzer that selects minimal Android/Gradle build & test commands."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any


RULES = [
    ("ui", ("screen", "compose", "activity", "fragment", "res/layout", "theme", "ui/")),
    ("database", ("dao", "room", "database", "migration", "entity", "schema")),
    ("backend", ("service", "shizuku", "diagnostics", "provider", "engine", "worker", "repository")),
    ("security", ("androidmanifest.xml", "security", "permission", "crypto", "keystore", "network_security")),
    ("build_deps", ("build.gradle", "settings.gradle", "gradle.properties", "libs.versions.toml", "gradle/")),
]


def get_git_changed_files(base_ref: str = "HEAD") -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", base_ref],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return [line.strip() for line in out.splitlines() if line.strip()]
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []


def classify_changes(files: list[str], module: str = ":app", low_ram: bool = False) -> dict[str, Any]:
    categories: set[str] = set()
    affected_files: dict[str, list[str]] = {}

    for f in files:
        lower = f.lower()
        matched = False
        for cat, keywords in RULES:
            if any(k in lower for k in keywords):
                categories.add(cat)
                affected_files.setdefault(cat, []).append(f)
                matched = True
        if not matched:
            categories.add("other")
            affected_files.setdefault("other", []).append(f)

    worker_flag = " --max-workers=2" if low_ram else ""
    commands: list[str] = []

    if not files:
        return {
            "changedFiles": [],
            "categories": [],
            "recommendedCommands": [f"./gradlew {module}:testDebugUnitTest --fail-fast{worker_flag}"],
            "note": "No changed files detected; run targeted unit tests as sanity check.",
        }

    if "build_deps" in categories:
        commands.append(f"./gradlew {module}:assembleDebug --configure-on-demand{worker_flag}")
        commands.append(f"./gradlew {module}:check{worker_flag}")
    else:
        commands.append(f"./gradlew {module}:assembleDebug --configure-on-demand{worker_flag}")

    if "ui" in categories:
        commands.append(f"./gradlew {module}:lintDebug{worker_flag}")
        commands.append("python3 scripts/playbook_runner.py audit snapshots/latest_screen.json")
    if "database" in categories or "backend" in categories or "other" in categories:
        commands.append(f"./gradlew {module}:testDebugUnitTest --fail-fast{worker_flag}")
    if "security" in categories:
        commands.append(f"./gradlew {module}:lintDebug{worker_flag}")
        commands.append("# Run manifest, exported-component, and permission audit before merge")

    deduped = list(dict.fromkeys(commands))
    return {
        "module": module,
        "lowRamMode": low_ram,
        "changedFiles": files,
        "categories": sorted(categories),
        "affectedByCategory": affected_files,
        "recommendedCommands": deduped,
        "finalVerificationNote": (
            "Changed-file selection speeds up inner loops; still run full regression "
            "and real-device backend verification before merging or releasing."
        ),
    }


def main() -> int:
    args = sys.argv[1:]
    module = ":manager"
    low_ram = False
    explicit_files: list[str] = []

    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--module" and i + 1 < len(args):
            module = args[i + 1]
            i += 2
        elif arg == "--low-ram":
            low_ram = True
            i += 1
        elif arg == "--files":
            explicit_files = args[i + 1 :]
            break
        else:
            explicit_files.append(arg)
            i += 1

    files = explicit_files if explicit_files else get_git_changed_files()
    result = classify_changes(files, module=module, low_ram=low_ram)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
