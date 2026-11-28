# 手表续航优化：软件层 + root/系统层

## 已落的软件改动

### 1. 屏幕亮度只在游戏内生效

`App.kt` 现在只在 `Screen.Game` 设置：

```kotlin
lp.screenBrightness = settings.screenBrightness / 100f
win.attributes = lp
```

离开游戏（主菜单/设置/CG/剧情树）恢复系统亮度。  
设置里新增 **屏幕亮度 10–100%**，默认 **40%**。

### 2. 屏幕常亮只在游戏内

之前 `FLAG_KEEP_SCREEN_ON` 在整个 App 生命周期都开着；现在只在对局页添加，菜单页清除。

### 3. 文字打字机限制到 30fps

之前默认 `15ms/字`，UI 线程可能按 60fps 以上刷新；现在：

```kotlin
delay(maxOf(settings.textSpeed, 33).toLong())
```

设置默认 `30ms/字`；最低也不会低于 30fps。

### 4. OLED 画面暗化

设置新增 **画面暗化 0–60%（默认 15%）**，在游戏画面叠一层黑色：

```kotlin
.background(Color.Black.copy(alpha = settings.dimLevel / 100f))
```

OLED 上暗像素本身耗电更低，亮度+暗化叠加能明显降功耗。

### 5. 已重打的 APK

- `dist/qianlian-route-android-debug.apk`（39.2 MB，`com.dsh.galgame`）
- `dist/limelight-android-debug.apk`（36.2 MB，`com.dsh.galgame.llj`）

打开设置：

- 屏幕亮度：30–40%
- 画面暗化：20–30%
- 文本速度：30ms 或更慢

## 还能继续做的软件优化

1. `ImageStore` 现在是全尺寸解码；改成按屏幕尺寸 `inSampleSize` 解码，背景用 RGB_565。
2. 把“文字层”拆成独立 composable，打字机只重组文字，不带着背景/立绘/渐变一起重组。
3. 静态背景/立绘用 `Image` 固定层，禁止每帧重新测量/布局。
4. 自动播放/快进时降低刷新到 20fps；停止时彻底取消协程。
5. 菜单/CG/剧情树不保留 `KEEP_SCREEN_ON`，已做。
6. 增加“极省电模式”：无立绘、纯文字、黑底、30fps。

## root / 系统层（有 root 时）

### 先量基线

```bash
adb shell dumpsys batterystats --reset
# 玩 10 分钟
adb shell dumpsys batterystats com.dsh.galgame > battery.txt
adb shell dumpsys power
adb shell top -m 10 -s cpu
adb shell dumpsys gfxinfo com.dsh.galgame framestats
```

看三项：屏幕耗电、CPU 前几名、掉帧。

### 屏幕与系统

```bash
adb shell settings put system screen_brightness 30
adb shell settings put system screen_off_timeout 30000
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
```

关闭：

- Always-On Display
- 抬腕亮屏 / 倾斜唤醒
- WiFi、GPS、NFC（游戏不需要）
- 后台同步、Google Play Services（会导致部分 Wear 功能失效，逐项测试）
- 动态表盘、第三方后台

### CPU/GPU

路径因机型而异，先确认：

```bash
adb shell ls /sys/devices/system/cpu/cpu0/cpufreq/
adb shell cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
```

root 后：

```bash
su -c 'echo schedutil > /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor'
su -c 'echo 1200000 > /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq'
```

不要直接关大核到游戏卡顿；先限频、测帧率。

### 降渲染分辨率

```bash
adb shell wm size 336x336
adb shell wm density 320
```

先记录原值，随时可恢复：

```bash
adb shell wm size reset
adb shell wm density reset
```

### 注意

- 小米手环/部分 Wear 设备 bootloader 是否可解、能否 root，要看具体型号；没有 root 也能拿到“亮度 + 暗化 + 30fps + 只对局常亮”的大部分收益。
- 1 格/2 分钟要先确认“1 格”是 1% 还是电池图标的一格；用 batterystats 看实际 mAh，别只凭图标。

## 预期

- 软件层（亮度 40% + 暗化 15% + 30fps）：约 **2–3 倍**
- 系统/root（限频、关 AOD/ radios、降分辨率）：再加 **1.2–1.5 倍**
- 合计目标：**3–4 倍**；1%/2min 的 3.3 小时，压到 **10–13 小时** 是合理目标。
