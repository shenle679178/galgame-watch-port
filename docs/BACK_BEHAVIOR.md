# Android 返回键逻辑

## 旧行为

游戏内任何页面按 Android 返回键，系统直接 `finish()` 当前 Activity，表现为直接退出整个软件。

## 新行为

在 `GalgameRoot` 顶层注册 `BackHandler`：

```kotlin
BackHandler {
    if (screen == Screen.Entry) {
        activity.finish()
    } else {
        autoPlay = false
        fastForward = false
        fastBackward = false
        screen = Screen.Entry
    }
}
```

结果：

- 游戏页、菜单、CG、存档、剧情树、设置、更多页：按返回 → **回到主页面**
- 主页面再按返回 → **退出软件**
- 返回主页会停止自动播放/快进/快退
- `GameState` 不销毁，回到主页后仍可“从上次开始”或读档继续

## 右滑退出问题

你看到的“任何页面右滑都退出”不是 Compose 的 BackHandler 触发的，而是 Wear OS 的
**window swipe-to-dismiss**：系统在 Activity 层直接把窗口滑掉，BackHandler 收不到。

修正：

仅在 Activity 上写 `android:windowSwipeToDismiss="false"` 被系统忽略，必须放到 **主题**：

`app/src/main/res/values/styles.xml`

```xml
<style name="AppTheme" parent="@android:style/Theme.DeviceDefault.NoActionBar">
    <item name="android:windowSwipeToDismiss">false</item>
    <item name="android:windowNoTitle">true</item>
</style>
```

`AndroidManifest.xml` 使用：

```xml
android:theme="@style/AppTheme"
```

同时保留：

```xml
android:enableOnBackInvokedCallback="true"
```

主页面退出改成**双击返回**：

```kotlin
if (screen == Screen.Entry) {
    val now = System.currentTimeMillis()
    if (now - lastBackAt in 1..1600) activity.finish()
    else { lastBackAt = now; toast = "再按一次返回退出" }
}
```

实测（LimeLight）：

- LLJ 主页面边缘右滑：**停留在主页面**
- LLJ 游戏章节页边缘右滑：**停留在游戏**
- 主页面快速连按两次返回：**退出软件**
- 游戏内按返回：**回主页面**

## 注意

页面左上角箭头仍按原有导航逻辑返回上一级（例如设置 → 菜单），它和 Android 系统返回键不是同一条路径。  
系统返回键统一回主页面；主页面再按才退出。

## 构建产物

- `dist/qianlian-route-android-debug.apk`（37.4 MB，`com.dsh.galgame`）
- `dist/limelight-android-debug.apk`（36.2 MB，`com.dsh.galgame.llj`）

两个 APK 都已重新编译并安装到手表。
