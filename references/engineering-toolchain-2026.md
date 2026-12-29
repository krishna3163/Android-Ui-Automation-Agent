# Curated Android Engineering Toolchain (2026)

A lean, non-redundant production toolchain optimized for **8GB RAM / Pentium-class Windows PCs** paired with **physical Android devices** and **GitHub Actions** cloud CI.

## 1. Top 12 Core Investments

1. **Android Studio / VS Code CLI** - Primary IDE for profiling/Compose previews; VS Code + CLI for low-RAM daily edits and scripts.
2. **Kotlin + Jetpack Compose + Material 3 + KSP** - Core language, UI, design system, and fast symbol processing.
3. **Figma + Google Stitch + Material Theme Builder** - Design tokens, prototyping, and UI exploration.
4. **Gradle (Daemon, Build Cache, Configuration Cache, Profiler)** - Incremental, repeatable builds (`--max-workers=2` locally).
5. **Gemini CLI** - Primary implementation agent.
6. **OpenAI Codex** - Independent QA, testing, and verification agent (separate Git worktree/branch).
7. **Android Lint + Detekt + Ktlint** - Static analysis and formatting enforcement.
8. **JUnit + MockK + Compose UI Test + UI Automator** - Layered unit, component, and cross-app testing.
9. **ADB + Shizuku + `scrcpy` + `DeviceDiagnosticsEngine`** - Real Android OS backend inspection and physical device interaction.
10. **Perfetto + Macrobenchmark + LeakCanary** - System traces, startup benchmarks, and memory leak detection.
11. **MobSF + Semgrep + Gitleaks + OWASP MASVS** - Security, secret scanning, and mobile vulnerability audits.
12. **GitHub Actions + GlitchTip + Timber** - Cloud CI builds, automated scans, crash tracking, and structured logging.

## 2. Local (8GB RAM PC) vs Cloud (GitHub Actions) Split

| Run Locally (Fast, Low Memory) | Run in GitHub Actions (Cloud CI) |
| --- | --- |
| `scripts/smart_build_selector.py --low-ram` | Full `:manager:assembleDebug` & R8 release builds |
| Targeted unit tests (`--fail-fast`, `--max-workers=2`) | Detekt + Ktlint + Android Lint |
| `adb install -r --fastdeploy` + `scrcpy` | Gitleaks + Semgrep + CodeQL security scans |
| Playbook `BATCH` replay + real OS backend check | Artifact upload (APK + redacted `diagnostics/` report) |

## 3. Deduplication Rules (Avoid Installing Duplicates)

| Avoid Maintaining Multiple | Keep Instead |
| --- | --- |
| Multiple AI coding agents editing the same files | One Developer agent (Gemini) + one QA agent (Codex) in separate worktrees |
| `Maestro` + `Espresso` + `Appium` + `UI Automator` + custom agent | Compose UI Test + UI Automator / `android-ui-automation-agent` |
| Multiple crash reporters | GlitchTip + Timber + Logcat |
| Multiple Kotlin formatters | Ktlint + Detekt |
| Multiple API clients | Postman or Bruno |
| Multiple local databases | Room + DataStore |
| Heavy self-hosted monitoring (`Grafana`/`Prometheus`) | Local `diagnostics/` JSON bundle + GlitchTip |

## 4. Deferred Tools (Add Only When Required)

Skip until real multi-user, server, or multi-OEM scale justifies the overhead: `SonarQube`, `AWS Device Farm`, `BrowserStack`, `Firebase Test Lab`, `PostgreSQL`, `Realm`, `Ktor`, `Grafana`, `Prometheus`, and `n8n`.

## 5. Multi-Agent Role Separation

- **Developer Agent (Gemini)**: Implements feature/fix on an isolated branch/worktree.
- **QA Agent (Codex)**: Independently builds, runs tests, verifies real OS backend state, and checks regressions.
- **Human Approval**: Reviews redacted `diagnostics/final-audit.md` and merges manually.

## 6. Reusable CI Template

Copy `templates/android-ci.yml` into your Android app repository at `.github/workflows/android-ci.yml` to offload heavy builds, Lint, unit tests, Gitleaks, and Semgrep to GitHub Actions automatically.
