# Fast Build & Testing Guide (Android / Gradle / Multi-Language)

Apply incremental compilation, targeted builds, parallel execution, caching, and a layered test pyramid so code changes verify in seconds instead of minutes.

## 1. Fast Compile / Build (Android + Gradle)

Enable these flags once in `gradle.properties`:

```properties
org.gradle.daemon=true
org.gradle.parallel=true
org.gradle.caching=true
org.gradle.configuration-cache=true
kotlin.incremental=true
```

Core build rules:

- **Incremental builds only**: Skip `./gradlew clean` unless changing AGP, Gradle, or NDK/ABI settings.
- **Targeted module builds**: Build only the modified module instead of the entire repo:
  ```bash
  ./gradlew :agent-service:assembleDebug
  ```
- **Single-ABI dev builds**: Skip unused native ABIs during local testing:
  ```bash
  ./gradlew :app:assembleDebug -Pandroid.injected.build.abi=arm64-v8a
  ```
- **Incremental delta install**: Push only changed DEX/resource slices over ADB:
  ```bash
  adb install -r --fastdeploy app-debug.apk
  ```
- **Cross-language fast caching & tooling**:
  - C/C++/Rust: `ccache` / `sccache`, parallel `make -j` / `cmake --build --parallel`, fast linkers `lld` / `mold`.
  - JS/TS: `vite` / `esbuild` / `swc`, monorepo caching via Turborepo / Nx.

## 2. Layered Test Pyramid (Fastest First)

Run cheap, device-free checks first and reserve full device E2E suites for final verification:

| Layer | What It Tests | Typical Speed | Command |
| --- | --- | --- | --- |
| **1. Python / Logic Unit** | Tree hashing, diffing, A11y rules, playbook validation (no device) | < 1 s | `pytest -x -n auto -k "test_name"` |
| **2. JVM Unit Tests** | Kotlin serializer, bitmask flags, `O(1)` selector index (no emulator) | 2-8 s | `./gradlew :agent-service:testDebugUnitTest --tests "*UiTreeSerializerTest*" --fail-fast` |
| **3. Targeted Playbook** | Single changed UI flow as `BATCH` replay (0 LLM credits) | 0.5-3 s | `python3 scripts/fast_bridge_client.py compile flow.json` |
| **4. Full Device E2E** | Complete smoke/regression suite on device or emulator | 30-180 s | `./gradlew :app:connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.class=com.example.SmokeTest` |

## 3. Targeted Test, Fail-Fast & Parallel Commands

- **Python**: `pytest path/to/test.py -k "test_name" -x -n auto`
- **JS/TS (Vitest / Jest)**: `npx vitest run file.test.ts` / `npx jest --onlyChanged --bail --maxWorkers=50%`
- **Go**: `go test ./pkg/... -run TestName -failfast`
- **Rust**: `cargo test test_name -- --fail-fast`
- **Playbook `BATCH` mode**: Set `"haltOnFail": true` so execution stops on the very first missed selector or failed `postCondition`, returning only `failIdx` and the compact JSON delta diff.

## 4. Watch Mode During Development

- **JS/TS**: `npx vitest` or `npx jest --watch` to re-run only tests linked to changed files on save.
- **Android / Kotlin**: Use `./gradlew :agent-service:testDebugUnitTest --continuous` for live JVM feedback before deploying to a device.

## 5. Recommended Dev Loop

1. Edit serializer, selector, or assertion logic.
2. Run Layer 1 (Python) or Layer 2 (JVM unit) with `--fail-fast`.
3. Only when green, run targeted module build + `adb install -r --fastdeploy`.
4. Replay only the affected playbook `BATCH` (`haltOnFail: true`, 0 LLM credits).
5. Run the full connected E2E suite once before merging or releasing.
