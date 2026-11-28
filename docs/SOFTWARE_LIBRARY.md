# 软件库 / 调试台账

> 规则：每次说「调试 N 个软件」，从这里取状态为 ⬜ 的，按顺序做 N 个，做完把状态改掉。
> 查询工具：`python _tools/pick_next.py [N]` 直接打印接下来该做的 N 个。
> 状态：⬜ 未调试 · 🔄 调试中 · ✅ 已通过 · ⚠️ 有已知问题 · 🚧 待生产（没有 APK）· 🚫 阻塞

## 一、Galgame（有 APK 的 15 部）

| ID | 软件 | 包名 | APK | 台词行 | 状态 | 上次调试 | 已知问题 |
|---|---|---|---:|---:|---|---|---|
| gal-atri | ATRI | `com.dsh.galgame.atri` | 25.6 MB | 12,188 | ✅ | 2026-11-10 | 女配立绘只能用亚托莉 Q 版（原包无素材） |
| gal-tinyshadows | 小小的身影 | `com.dsh.galgame.tinyshadows` | 27.2 MB | 2,503 | ✅ | 2026-11-10 | 只有苏幼晴有立绘 |
| gal-dracu | DRACU-RIOT! | `com.dsh.galgame.dracu` | 38.8 MB | 52,787 | ✅ | 2026-11-11 | 立绘改分层合成（400 张，18412 行精确命中 + 12303 行角色兜底）；背景有纯黑占位图，属原设计 |
| gal-clannad | CLANNAD | `com.dsh.galgame.clannad` | 33.8 MB | 101,488 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过 |
| gal-summer | 夏日口袋 | `com.dsh.galgame.summer` | 101.0 MB | 81,040 | ⚠️ | 2026-11-11 | 已修立绘缺失（补齐 85 张重建）；剩两点：chunk1 开头几行是原包日文调试残留、立绘素材本身是 320×180 横向画幅（原包压缩，非本移植引入） |
| gal-tenshi | 天使☆嚣嚣 | `com.dsh.galgame.tenshi` | 35.6 MB | 61,436 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过 |
| gal-manosaba | 魔女审判 | `com.dsh.galgame.manosaba` | 29.2 MB | 33,219 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过（该作无 CG 触发点） |
| gal-asunabi | 飞鸟会长 | `com.dsh.galgame.asunabi` | 30.8 MB | 9,247 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过 |
| gal-blueplanet | 海蓝星之梦 | `com.dsh.galgame.blueplanet` | 29.7 MB | 10,070 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过 |
| gal-mycatgirl | 猫娘恋人 | `com.dsh.galgame.mycatgirl` | 27.5 MB | 2,565 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过 |
| gal-whitenight | 夏末白夜 | `com.dsh.galgame.whitenight` | 25.8 MB | 13,162 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过（立绘为横向画幅） |
| gal-eternity | 永恒与星辰 | `com.dsh.galgame.eternity` | 36.5 MB | 6,118 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过（该作无 CG 触发点） |
| gal-qianlian | 千恋万花 | `com.dsh.galgame` | 37.4 MB | 55,901 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过；6 条角色线 |
| gal-llj | 柠檬乐队 | `com.dsh.galgame.llj` | 36.2 MB | 68,229 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过；6 条角色线 |
| gal-yuankong | 缘之空 | `com.dsh.galgame.yuankong` | 40.0 MB | 39,482 | ✅ | 2026-11-11 | 立绘/背景/控制中心实测通过；5 条角色线 |
| gal-nekoma | 猫町夜话 | `com.dsh.galgame.nekoma` | 22.6 MB | 1,482 | ✅ | 2026-11-11 | JS 内嵌剧本（515 场景）；立绘 rin/yuzu × 6 表情；角色名已中文化 |
| gal-surrounded | 完蛋男同学 | `com.dsh.galgame.surrounded` | 25.4 MB | 328 | ✅ | 2026-11-11 | 原包就是一图流（背景即画面），无独立立绘 |
| gal-galgaoshou | gal高手 | `com.dsh.galgame.galgaoshou` | 28.7 MB | 4,231 | ✅ | 2026-11-11 | story 块 JSON；498 图、133 CG |
| gal-majyo | 魔女的夜宴 | `com.dsh.galgame.majyo` | 32.4 MB | 56,399 | ✅ | 2026-11-11 | KiriKiri .ks 剧本；99 背景 / 1,412 CG / 89 张 body+face 合成立绘 |
| gal-steins | 命运石之门 | `com.dsh.galgame.steins` | 24.4 MB | 33,710 | ✅ | 2026-11-11 | 帧表 + **PUA 字体加密**，靠包内 sg-original.ttf 渲染；894 条图层映射 |
| gal-steins0 | 命运石之门0 | `com.dsh.galgame.steins0` | 24.2 MB | 33,549 | ✅ | 2026-11-11 | 同上，视图是稀疏表（帧第 3 项为视图索引）；1729 条映射 |

## 二、Galgame（待生产：RPK 有、还没出 APK）

| ID | 软件 | RPK | 图片 | 卡点 |
|---|---|---|---:|---|
（无 —— 2026-11-12 全部移植完毕）

## 三、其它自制软件

| ID | 软件 | 包名 | APK | 状态 | 备注 |
|---|---|---|---|---|---|
| app-watchface | DSH 表盘 | `com.dsh.watchface` | watchface/build/outputs/apk/debug/watchface-debug.apk (20 KB) | ⚠️ | 2026-11-11 可构建、可安装（v0.1.0）、卸载正常；渲染未在本表验证（切表盘会改用户设置，留给真人或模拟器）；`DSH` 静态标签仍未渲染 |
| app-ticface | TicWatch 表盘 | `com.dsh.ticface` | ticface/ | ✅ | 2026-11-11 确认在系统表盘列表，无启动图标（表盘类） |
| app-map | 柳州离线地图 | `com.dsh.mapcn` | maps-cn/ | ✅ | 2026-11-11 实测：离线地图渲染正常，GPS 搜索中 |
| app-weather | 国内天气 | `com.dsh.weathercn` | weather-cn/ | ✅ | 2026-11-11 实测：23° 阴 / 体感 26° / 湿度 83% 显示正常 |
| app-eink | 电子墨水模式 | `com.dsh.eink` | eink-mode/ | 🚫 用户不需要 | 2026-11-11 实测 UI 正常后按用户要求停用，工程保留但不装 |

## 四、这轮修掉的 bug

### 2026-11-11 · 启动器里全是 "Galgame Wear"

15 个 APK 的 `android:label` 都写死成 `Galgame Wear`，手表应用列表里完全分不清。

修法：
1. `AndroidManifest.xml` 的 label 由构建脚本按作品改写（`_tools/set_label.py`，UTF-8 直写 XML）
2. `_tools/build_all.py` 编排 15 部，中文 label 只在 Python 里处理 —— **PowerShell 5.1 按 ANSI 读 .ps1 文件，脚本里写中文会直接把解析搞崩**（这轮踩了一次）
3. label 表：ATRI / CLANNAD / DRACU / 千恋万花 / 柠檬乐队 / 夏日口袋 / 夏末白夜 / 天使嚣嚣 / 小小身影 / 猫娘恋人 / 永恒星辰 / 海蓝星 / 缘之空 / 飞鸟会长 / 魔女审判
4. 图标仍是系统默认（用户要求"不用设计图标，只标名字"）

验证：`aapt dump badging` → `application-label:'DRACU'`；手表应用列表显示 `DRACU`。

### 2026-11-11 · DRACU 立绘不显示（monoloop 伪 CG）

`cg.json` 里混进了 `monoloop_motion`（循环动效占位），剧本每行都带 `cg: "monoloop_motion"` 当默认值。
运行时 `cg` 非空 → 立绘被屏蔽、背景被那一帧动图盖住 —— 表现为「有背景有字，就是没有人物」。

修法 `_tools/fix_pack_cg.py`：cg 表里 id 命中 `monoloop|motion|anim|loop|dynamic` 的条目删除，剧本引用同步清零。
dracu 删 1 个条目、清 119 行。其余 14 部 + 3 个独立 pack 都检查过，没有同类问题。

### 2026-11-11 · DRACU 人物变成满屏一只眼睛

打包时把**表情图层**（82×74 的切片）当成了完整立绘，GameScreen 按 `fillMaxHeight(1.02)` 拉满 → 屏幕上只剩一只巨大的眼睛。

根因：DRACU 的立绘是**分层素材**（`common/cimg` 1097 张 = body 身体层 + face 表情层），
`char_data.txt`（256 KB）里记录了每个图层的坐标：

```json
"直太": {"1": {
  "bodies": {"私服": {"img":"直太_直太a_body_私服_p1.png","left":696,"top":796,"w":341,"h":904,"scale":0.3503}},
  "faces":  {"14":  {"img":"直太_直太a_835.png","left":1049,"top":963,"w":198,"h":173}}
}}
```

合成公式（经三组假设对比验证，A 组正确）：

```
face_x = (face.left - body.left) * body.scale     // (1049-696)*0.3503 = 124
face_y = (face.top  - body.top ) * body.scale     // (963-796)*0.3503 = 58
canvas = body 图原尺寸(341×904)，face 图(69×60，已是缩放后尺寸) 贴到上面算出位置
再裁透明边 → 等比缩到高 480 → PNG8(250 色)
```

`_tools/dracu_chara_fix.py`：扫 107 个 scriptData 里的 6,162 种立绘指令 → 2,714 个 (角色,服装,pose,表情) 组合，
取出现次数前 400 个（覆盖 18,415 行）合成，其余 12,303 行回退到该角色最常用的一张。

体积：400 张 341×904 全彩 PNG 有 35.2 MB，缩到高 480 + 250 色后 **8.5 MB**，pack 23.2 MB，APK 38.8 MB。

顺带发现：`chunk` 与 `scriptData` 的行数不完全一致（52,733 vs 52,787，差 54 行是空台词占位），
所以回写 chara 用的是**顺序索引对齐**而不是文本匹配。

## 六、调试流程（2026-11-11 定的规矩）

**测完就卸。** 手表不是安装盘，测过的软件不留在设备上。

1. `pick_next.py N` 取 N 个待调试目标
2. 装机（`adb install -t`）→ 玩到能判断为止：入口、背景、立绘、CG、文字、控制中心、存读档
3. 发现 bug 就修数据/代码 → 重建 → 重装 → 复测
4. **测完 `pm uninstall` 卸掉，APK 留在 `galgame-wear/dist/` 归档**
5. 更新本文件的「状态 / 上次调试 / 已知问题」

保留不动的只有用户自己的常驻应用：`com.dsh.ticface`（表盘）、`com.dsh.mapcn`（地图）、`com.dsh.weathercn`（天气）、`com.dsh.watchface`。

卸载命令：

```powershell
$adb = "C:\Users\1\AppData\Local\Android\Sdk\platform-tools\adb.exe"
& $adb shell pm list packages | Select-String "com.dsh.galgame"
& $adb shell pm uninstall com.dsh.galgame.<后缀>
```

## 七、2026-11-13 夜间：剧情树重构 + 全部装机

- 21 部剧情树全部按「共通线 + 女主线」重建，块大小改为按背景切换点切（200–972 行），不再硬卡 500。
- 详细清单与踩坑见 [NIGHT_SHIFT_20261113.md](NIGHT_SHIFT_20261113.md)。
- 21 部 APK 重建完毕（合计 715.3 MB），全部装到手表，0 失败，设备剩余 18 GB。
- 立绘：魔女的夜宴（1 张 → 36 张）、命运石之门/0（0 张 → 各 48 张）已修；
  ATRI / 夏日口袋 / 夏末白夜 / 飞鸟会长 / 缘之空 的立绘缺口是原包素材不足，需要外部素材才能补。
