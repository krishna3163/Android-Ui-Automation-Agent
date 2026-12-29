# Architecture & Setup

Combine an on-device `AccessibilityService` for fast, live UI tree inspection and action execution with UI Automator for cold app launches, cross-app transitions, and system permission dialogs.

## 1. Component Overview

- **`AgentAccessibilityService` (on-device Kotlin)**: Walks `rootInActiveWindow`, emits compact JSON, executes `performAction` / `dispatchGesture`, and tracks `TYPE_WINDOW_STATE_CHANGED` / `TYPE_WINDOW_CONTENT_CHANGED` events for idle detection.
- **Local Bridge (`localhost:8765`)**: Lightweight HTTP or WebSocket server exposed over `adb forward tcp:8765 tcp:8765` so the agent script sends JSON commands and reads tree snapshots without disk I/O overhead.
- **UI Automator Test Runner**: Handles launching target packages, dismissing OS/permission dialogs (`com.android.permissioncontroller`), pressing hardware keys, and calling `dumpWindowHierarchy()` as fallback.

## 2. Manifest & Service Config

`res/xml/accessibility_service_config.xml`:

```xml
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged|typeViewClicked|typeViewScrolled"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:accessibilityFlags="flagDefault|flagReportViewIds|flagRetrieveInteractiveWindows|flagIncludeNotImportantViews"
    android:canPerformGestures="true"
    android:canRetrieveWindowContent="true"
    android:notificationTimeout="100" />
```

`AndroidManifest.xml` service entry:

```xml
<service
    android:name=".AgentAccessibilityService"
    android:exported="false"
    android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
    <intent-filter>
        <action android:name="android.accessibilityservice.AccessibilityService" />
    </intent-filter>
    <meta-data
        android:name="android.accessibilityservice"
        android:resource="@xml/accessibility_service_config" />
</service>
```

## 3. Minimal Kotlin `AgentAccessibilityService` Skeleton

```kotlin
package com.example.uiagent

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class AgentAccessibilityService : AccessibilityService() {

    @Volatile
    var lastEventTimeMs: Long = 0L

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event == null) return
        when (event.eventType) {
            AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED,
            AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED,
            AccessibilityEvent.TYPE_VIEW_SCROLLED -> {
                lastEventTimeMs = SystemClock.uptimeMillis()
            }
        }
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        instance = null
        super.onDestroy()
    }

    fun waitForIdle(quietMs: Long = 350L, timeoutMs: Long = 5000L): Boolean {
        val start = SystemClock.uptimeMillis()
        while (SystemClock.uptimeMillis() - start < timeoutMs) {
            if (SystemClock.uptimeMillis() - lastEventTimeMs >= quietMs) {
                return true
            }
            SystemClock.sleep(50L)
        }
        return false
    }

    fun tapAt(x: Float, y: Float, durationMs: Long = 80L): Boolean {
        val path = Path().apply { moveTo(x, y) }
        val stroke = GestureDescription.StrokeDescription(path, 0L, durationMs)
        val gesture = GestureDescription.Builder().addStroke(stroke).build()
        return dispatchGesture(gesture, null, null)
    }

    companion object {
        @Volatile
        var instance: AgentAccessibilityService? = null
    }
}
```

## 4. ADB Setup & Verification Commands

Run these once per device session:

```bash
# 1. Verify device connectivity
adb devices

# 2. Install the agent helper APK
adb install -r agent-accessibility.apk

# 3. Enable the AccessibilityService
PKG=com.example.uiagent
adb shell settings put secure enabled_accessibility_services "$PKG/.AgentAccessibilityService"
adb shell settings put secure accessibility_enabled 1

# 4. Forward the local agent bridge port
adb forward tcp:8765 tcp:8765

# 5. Disable animations for faster, more deterministic testing (optional)
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0

# 6. Verify service is active
adb shell settings get secure enabled_accessibility_services
```

## 5. UI Automator Harness Snippet

Use UI Automator for app launch, system prompt handling, and fallback hierarchy dumps:

```kotlin
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.Until
import java.io.ByteArrayOutputStream

class UiAutomatorHarness {
    private val device = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())

    fun launchApp(packageName: String, timeoutMs: Long = 5000L): Boolean {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val intent = context.packageManager.getLaunchIntentForPackage(packageName) ?: return false
        context.startActivity(intent)
        return device.wait(Until.hasObject(By.pkg(packageName).depth(0)), timeoutMs)
    }

    fun allowSystemPermissionIfVisible(timeoutMs: Long = 1500L): Boolean {
        val allowBtn = device.wait(
            Until.findObject(By.res("com.android.permissioncontroller:id/permission_allow_button")),
            timeoutMs
        ) ?: device.findObject(
            By.res("com.android.permissioncontroller:id/permission_allow_foreground_only_button")
        )
        return if (allowBtn != null) {
            allowBtn.click()
            true
        } else {
            false
        }
    }

    fun dumpXmlHierarchy(): String {
        val out = ByteArrayOutputStream()
        device.dumpWindowHierarchy(out)
        return out.toString(Charsets.UTF_8.name())
    }
}
```
