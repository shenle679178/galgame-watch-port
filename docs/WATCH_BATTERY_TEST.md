# TicWatch Pro 5 实测：游戏耗电与改进

## 设备

- 型号：TicWatch Pro 5 / Android 13
- 屏幕：466×466，320dpi
- 电池：约 640mAh（系统 learned capacity）
- 测试时：**未插电**，AC/USB/Wireless 全部 false
- root：Magisk 可用

## 测试条件

- 游戏：千恋万花（`com.dsh.galgame`，route 省电版）
- 游戏内亮度：**40%**
- OLED 暗化：**15%**
- 文字速度：30ms，打字机限 30fps
- 屏幕常亮：仅游戏内
- 6 分 31 秒屏幕全亮，自动点击推进剧情
- 测试时 WiFi 保持（ADB 无线调试），Bluetooth 保持

## 实测结果

```text
Time on battery: 6m 31s
Screen on: 6m 31s (100%)
Screen on discharge: 8.38 mAh
Estimated power: 1.29 mAh/min
```

按 640mAh 电池换算：

- **约 5 分钟掉 1%**
- **约 77 mAh/小时；按 640mAh 约 12%/小时**
- 满电约 **8.3 小时**

对比你之前说的 **2 分钟 1%**（约 30%/h，3.3 小时）：

- 这次约 **2.4 倍续航**
- 还没算关 WiFi/蓝牙、亮度从 40% 再降到 30%、限制 CPU 等后续优化

## 已实际改的手表系统设置

```text
window_animation_scale=0
transition_animation_scale=0
animator_duration_scale=0
wake_gesture_enabled=0
double_tap_to_wake=0
screensaver_enabled=0
```

游戏内窗口亮度覆盖为 `0.4`，离开游戏恢复系统亮度。

## 还能继续榨的续航

### 立刻可做

1. 游戏设置里把 **屏幕亮度从 40% 降到 30%**
2. **画面暗化从 15% 提到 25–30%**
3. 玩的时候关 **WiFi / 蓝牙 / NFC**（这次为了 ADB 测试没关）
4. 关闭抬腕亮屏、AOD、动态表盘

### 需要下一次重打 APK

1. `ImageStore` 按屏幕尺寸降采样解码
2. 文字层独立重组，背景/立绘不跟着每字重组
3. 极省电模式：黑底、纯文字、无立绘
4. 自动播放/快进时 20fps

### root 层

- 限 CPU 最大频率（不要直接关大核）
- 降渲染分辨率 `wm size 400x400` 或 `336x336`
- 关闭 Google Play Services 后台（会损失部分 Wear 功能，逐项测试）

## 结论

在 **40% 亮度 + WiFi/BT 开着 + 30fps** 下已经做到 **约 5 分钟 1%**（约 8.3 小时），比原来的 2 分钟 1% 好约 2.4 倍。  
把亮度降到 30%、暗化 25%、关 WiFi/BT，并做图片降采样后，目标可以压到 **7–10 分钟 1%**，约 **10–14 小时**。
