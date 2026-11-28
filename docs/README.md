# Galgame Wear — TicWatch 5 Pro 自用模板

自用、不公开的 Wear OS Galgame 模板。资源包驱动：换游戏只改 `app/src/main/assets/resource-pack/`，不改代码。

- 目标设备：TicWatch 5 Pro，1.43" 圆形 AMOLED，466×466，Wear OS 3.5
- 实际验证：Wear OS 4 模拟器 454×454（同一套 dp 布局；见截图）
- 技术：Kotlin + Jetpack Compose，`pointerInput` 手写手势，未使用 Wear OS 7 新 API
- APK：`dist/galgame-wear-debug.apk`（debug 签名，41.2 MB）

## 1. 已实现

| 模块 | 状态 |
| --- | --- |
| 入口页 | 配置化按钮（数量/顺序/图标/文字/动作），2×2 自适应，48dp |
| 游戏主界面 | 背景层 → 立绘层 → 文字层；文字层最后绘制，不被立绘遮挡 |
| 文字分页 | 按 466 圆形可视区实测，字号 17sp（≤20sp），超长在文字层内分页，不缩字号 |
| 手势 | 单击下一页、长按清字、左滑上一页、右滑显式禁用、上下滑菜单 |
| 菜单 | 存档/读档/快进/剧情树/返回主页/退出，滚动列表，48dp |
| CG | 左右切换、清屏、双指缩放、左滑退出 |
| 存档 | 6 槽配置、时间/节点/缩略图、保存/读取、本地 SharedPreferences |
| 剧情树 | 节点标题/ID/句数/已读状态，点击跳转 |
| 资源包 | manifest/characters/backgrounds/cg/script/saves + images |
| 低谷调度器 | 独立 Python 模块，低价继续、峰时暂停，见 `scheduler/` |

## 2. 构建 / 安装

```powershell
$env:JAVA_HOME='C:\Users\1\android\jdk-17.0.20.1+1'
$env:ANDROID_HOME='C:\Users\1\AppData\Local\Android\Sdk'
cd C:\Users\1\Documents\deepseek-harness\default-workspace\galgame-wear
C:\Users\1\android\gradle-8.13\bin\gradle.bat assembleDebug --no-daemon
adb install -r app\build\outputs\apk\debug\app-debug.apk
adb shell am start -n com.dsh.galgame/.MainActivity
```

模拟器（本机）：

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\emulator\emulator.exe" -avd WearOS4 -no-window -no-audio -no-boot-anim -gpu swiftshader_indirect
```

## 3. 截图

| 入口 | 游戏 + 长文本分页 |
| --- | --- |
| ![入口](dist/screenshots/screenshot_entry7.png) | ![游戏](dist/screenshots/screenshot_page1.png) |

| CG | 剧情树 |
| --- | --- |
| ![CG](dist/screenshots/screenshot_cg1.png) | ![剧情树](dist/screenshots/screenshot_story4.png) |

| 菜单 | 长按清字 |
| --- | --- |
| ![菜单](dist/screenshots/screenshot_menu1.png) | ![长按](dist/screenshots/screenshot_longpress.png) |

## 4. 资源包

完整 schema、字段、默认值、替换步骤见 [RESOURCE_PACK.md](RESOURCE_PACK.md)。

```
app/src/main/assets/resource-pack/
  manifest.json     入口按钮、主题、字体、手势映射、存档槽
  characters.json   角色 ID → 立绘路径/锚点/缩放
  backgrounds.json  背景 ID → 图片
  cg.json           CG 列表/顺序/标题
  script.json       节点、台词、选项、跳转
  saves.json        存档槽/字段
  images/bg|chara|cg
```

当前示例资源取自 `Galgame_Assets/full_cn`（完整中文版），只放了 4 背景 + 7 角色 + 4 CG + 5 节点，用于验证模板；换完整游戏时替换整个 `resource-pack/`。

## 5. 低谷价格调度（独立模块）

`scheduler/` 与 App 完全解耦：

- 低谷窗口 `22:00–08:00` → 继续当前任务（每个窗口只触发一次）
- 峰时窗口 `09:00–18:00`（工作日）→ 暂停；其他高价时段同样暂停
- 不启动新任务；`continueCommand` / `pauseCommand` 为空时只写日志
- 价格 provider 预留：`manual_time` / `static`，可替换
- 使用：

```powershell
scheduler\run_scheduler.cmd --once --at "2026-11-02T12:00:00+08:00"   # pause
scheduler\run_scheduler.cmd --once --at "2026-11-02T23:00:00+08:00"   # continue
scheduler\run_scheduler.cmd --daemon
```

实测：

```
decision=pause reason=peak 09:00-18:00 -> pause
decision=continue reason=manual_time 22:00-08:00 -> low
```

详见 `scheduler/README.md`。

## 6. 已知限制

- 示例 APK 使用 454×454 模拟器验证；TicWatch 466×466 的 dp 布局相同，圆形安全边距已按 227dp 半径处理。
- 存档缩略图当前用背景图路径，未做实时截图；字段已预留。
- 快捷菜单项多于首屏时可滚动；符合“滚动列表 + 大按钮”。
- 音频未接入播放；资源包只放图/文本，语音字段保留。
- 自用 debug APK，不做发布、签名、上架。
