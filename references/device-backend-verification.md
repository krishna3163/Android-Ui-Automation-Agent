# Real Android OS Backend Verification & 5-Layer Bug Detection

**Golden Rule:** Command execution success (`exitCode == 0`) or a toggled UI switch does **not** prove a feature worked. Always re-read the actual Android OS backend state and compare `expected` vs `actual`. Missing or unreadable values must be `null` (unknown), never silently defaulted to `0` or `true`.

## 1. `DeviceDiagnosticsEngine` Architecture

```text
DeviceDiagnosticsEngine
├── DeviceInfoProvider      (Android version, build fingerprint, model, ABI)
├── BatteryProvider         (level, temperature, charging state, health)
├── CpuProvider             (usage, frequency, thermal status)
├── MemoryProvider          (available RAM, process PSS, memory pressure)
├── NetworkProvider         (connectivity, Wi-Fi state, link capabilities)
├── ShizukuCommandExecutor  (allowlist, permission check, timeout, output cap, exit code)
└── DiagnosticReportEngine  (schema validation, redaction, compat notes, final report)
```

### Universal Provider Contract

```kotlin
interface DeviceDataProvider<T> {
    suspend fun isSupported(): Boolean
    suspend fun collect(): Result<T>
}

data class BatteryDiagnostics(
    val level: Int?,
    val temperature: Float?,
    val isCharging: Boolean?,
    val source: DataSource,
    val timestamp: Long
)
```

### Safe Shizuku / Shell Executor Rules

- Enforce a fixed command allowlist (never concatenate raw user input into shell commands).
- Set an execution timeout and output size limit to avoid hangs or OOM.
- Validate `exitCode`, handle empty output, permission denied, and OEM/API incompatibility explicitly.
- Parse and validate `dumpsys`, `settings`, and `/proc` text into typed Kotlin models before exposing to UI or tests.

## 2. Backend Verification Flow (Expected vs Actual)

```text
Trigger Feature -> Check Permission & API/OEM Support
  -> Execute Backend Operation -> Verify Exit Code
  -> Re-read Actual OS State (dumpsys / settings / provider)
  -> Compare Expected vs Actual
       ├── Match    -> Verified Success
       └── Mismatch -> Log Real Defect + Error Context
```

### Useful Read-Only ADB Inspection Commands

```bash
adb shell getprop ro.build.version.release
adb shell getprop ro.product.model
adb shell dumpsys battery
adb shell dumpsys meminfo <package_name>
adb shell dumpsys thermalservice
adb shell dumpsys connectivity
adb shell dumpsys power
adb shell dumpsys deviceidle
adb shell dumpsys package <package_name>
adb shell df -h
adb logcat -d -t 2000
adb logcat -d -b crash
```

Note: ADB shell permissions differ from normal app and Shizuku permissions, and outputs vary across Android versions and OEMs.

## 3. Low-RAM (8GB / Pentium-Class) Gradle Preset

Avoid blindly maximizing parallel workers on memory-constrained PCs (thrashing slows builds down). Start with 1-2 workers and tune from `--profile` timings:

```properties
org.gradle.daemon=true
org.gradle.parallel=true
org.gradle.workers.max=2
org.gradle.caching=true
org.gradle.configuration-cache=true
kotlin.incremental=true
```

Useful targeted commands:

```bash
./gradlew :manager:assembleDebug --configure-on-demand
./gradlew :manager:assembleDebug --profile
./gradlew :manager:assembleDebug --scan
./gradlew :manager:assembleDebug --offline
./gradlew :manager:lintDebug
./gradlew :manager:testDebugUnitTest
```

Additional build optimizations: **Dependency Locking**, **Dependency Verification**, **ABI-specific dev APKs**, **R8** for release size reduction, **KSP** instead of `kapt`, and **configuration avoidance**.

## 4. Five-Layer Bug Detection Matrix

| Layer | Focus | Recommended Tools / Methods |
| --- | --- | --- |
| **1. Static Analysis** | Issues without executing code | Android Lint, Detekt, Ktlint, SpotBugs (Java), dependency vulnerability scan |
| **2. Runtime Analysis** | Real failures while running | Logcat exception scan, StrictMode, ANR traces, LeakCanary, crash reports |
| **3. Behaviour Testing** | Expected vs actual logic | Unit, integration, UI Automator, Compose UI, regression, property-based |
| **4. Security Testing** | Unsafe components & leaks | Permission audit, exported components, Intent/WebView/storage checks, MobSF/Semgrep |
| **5. Performance Testing** | Real phone resource impact | CPU (Perfetto), RAM (`dumpsys meminfo`), battery (`batterystats`), startup (Macrobenchmark), JankStats |

High-priority advanced methods: **Fault Injection** (permission denied, timeout, Shizuku service death) and **Mutation Testing** (confirm tests actually catch real bugs rather than false-passing).

## 5. Standardized `diagnostics/` Report Bundle

```text
diagnostics/
├── build-report.json
├── test-report.json
├── crash-report.json
├── performance-report.json
├── security-report.json
├── compatibility-report.json
└── final-audit.md
```

Every recorded error should capture: `errorId`, module/feature, file & line, exception type, stack trace, Android version, app version/build SHA, Shizuku & permission state, reproduction steps, expected vs actual result, suggested fix, and verification status. **Redact tokens, personal data, and device identifiers** before sharing or uploading.

## 6. Physical Device & Role Separation

- **Test Matrix**: Cover Android versions (11, 13, 14, 15/16, 17 where available), OEMs (e.g., Motorola, Realme), Shizuku Wireless vs USB, permission denied, and service stop/reconnect recovery.
- **Multi-Agent QA Separation**: Keep implementation (e.g., Gemini) separate from independent build/test/QA verification (e.g., Codex) using isolated Git branches/worktrees, with final human approval before merge.
