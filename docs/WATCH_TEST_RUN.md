# 手表实测记录：ATRI / 小小的身影，重叠的内心

> 实测日期 2026-11-10 22:35–23:50
> 设备 TicWatch Pro 5（dace，Wear OS，466×466，320dpi），无线 adb
> 本文件是"上机实测"这条线的开工文档：以后所有软件实测都照这个流程做。

## 一、结论（当前状态）

| 作品 | 包名 | APK | 剧本行 | 背景 | 立绘 | CG | 状态 |
|---|---|---|---:|---:|---:|---:|---|
| ATRI -My Dear Moments- | `com.dsh.galgame.atri` | 25.6 MB | 12,188 | 12,179 行 | 4,723 行 | 993 行 | ✅ 可玩 |
| 小小的身影，重叠的内心 | `com.dsh.galgame.tinyshadows` | 27.2 MB | 2,503 | 2,503 行 | 762 行 | 17 行 | ✅ 可玩 |

两台都能：装上去 → 开始游戏 → 背景+立绘+CG 正常 → 文字清晰 → 左上角点一下进控制中心 → 存档/读档/快存/快读。

审计脚本（`_tools/audit_apk.py`）对两个包的结论都是 **全部引用可解析，0 断链**：

```
atri:        bg 12179 引用 0 断 | chara 4723 引用 0 断 | cg 993 引用 0 断
tinyshadows: bg  2503 引用 0 断 | chara  762 引用 0 断 | cg  17 引用 0 断
```

## 二、这轮修掉的 7 个 bug

### 1. 「装了新版但画面没变」——包名后缀必须带点（最坑的一个）

`_tools/build_apk.ps1` 把 `-Suffix atri` 直接拼到 applicationId：

```kotlin
applicationId = "com.dsh.galgame" + gradleProperty("appSuffix")
```

传 `atri` 装出来是 `com.dsh.galgameatri`（没有点），传 `.atri` 才是 `com.dsh.galgame.atri`。
所以 `adb install -r` 每次都 Success，但装进了另一个包，`am start com.dsh.galgame.atri` 跑的还是 22:35 那份旧 APK —— 修复全都没生效，白测 40 分钟。

**规矩**：Suffix 一律带前导点，装完必须核对

```powershell
adb shell dumpsys package com.dsh.galgame.atri | Select-String lastUpdateTime
adb shell "md5sum $(adb shell pm path com.dsh.galgame.atri | sed 's/package://')"
# 与本机 dist\xxx.apk 的 Get-FileHash -Algorithm MD5 对齐
```

### 2. 剧本行的 `bg` 字段里塞的是 CG 名 / 角色名 / 清屏指令

ATRI 原包的 `background` 字段混了四种东西：真背景（`bg002`）、CG（`ev001a` 993 行）、角色（`hurt`/`item099` 37 行）、清屏（`none1`/`none2` 362 行）。
运行时 `pack.backgrounds["ev001a"]` 查不到 → `bg = null` → **整屏黑**，1417 行受影响。

修法 `_tools/fix_pack_media.py`：按 `bg → cg → chara → 清屏` 重新分派。

- `ev*` 在 CG 表里 → 写进 `line.cg`（正文里真的插 CG 了，这是 ATRI 第一次有正文 CG）
- 在角色表里 → 写进 `line.chara`
- `none*` → 清空
- 查不到的 → 清空（由第 4 条兜底）

### 3. 立绘映射把道具图当人物（"凯瑟琳是一双鞋"）

`add_chara.py` 把 `images/chara/` 下 23 张图全当人物池，而 ATRI 的包里有 19 张是道具/特效：
鞋（`item028`）、日历、铃铛、相册、YES/NO 垫、爆闪、烟雾、纯黑/白/蓝渐变、空白 `none1/none2`。

更严重的是 `characters.json` 里 **id 复用**：52 个说话人挤进 23 个 id（`ATd1p1f1` 同时是"夏生/富田/亚托莉的声音"），
`PackLoader` 用 Map 装载 → 后者覆盖前者 → **说话人名显示错乱**。

修法 `_tools/fix_chara_map.py`：

- 以**说话人名本身**做 id，一个说话人一条，绝不重名
- 只从规则指定的图池取图，多个图时按台词文本 md5 稳定选（读起来像随台词换表情）
- 主角/声音/播报 → 不显示立绘（galgame 常规表现，第一人称主角不该有立绘）

ATRI 的实际可用图池只有 4 张人形图（原 RPK `9PATRI1.5.1.rpk` 就只有这些）：

| 图 | 内容 | 分配 |
|---|---|---|
| `itemATRI.png` | 亚托莉（水手服，336×480） | 亚托莉 / アトリ |
| `ATd1p1f1.png` | 白发男性全身（336×480） | 男性配角 17 人 |
| `sd004a.png` | 亚托莉 Q 版（卡通） | 女性配角 21 人 |
| `sd005a.png` | 亚托莉 Q 版（水中） | 备用 |

`夏生`（男主第一人称）+ 11 个"声音/广播/电视/日记"类 → 无立绘。

### 4. 背景不继承 → 大量台词掉进纯黑

`tinyshadows` 的 `line.bg` 只有 72 行有值，`script-index` 里 5 个 chunk 的 `node.bg` 还是空的。
运行时代码是 `val bgId = line.bg ?: node.bg` → 两者都空 → 黑屏（实测 `chunk2:1 b=-` 就是纯黑）。

两级修法：

- 运行时（`GameScreen.kt`）：`lastBg` 记住最近一张有效背景，空就沿用，**跨 chunk 也延续**；`node.bg`/`line.bg` 查不到表就跳过
- 数据层（`_tools/fix_pack_bg.py`）：把空 bg 全填成上一张有效背景，并给 `script-index` 的节点补 bg（读档直接进某块时也非黑）
  - ATRI 补 1,465 行 / 6 个节点
  - tinyshadows 补 2,431 行 / 5 个节点

### 5. 白字直接压在图上，浅色背景糊成一片

`GameScreen` 原本叠 `images/ui/board.png` 当文字底板，但 ATRI 的 `images/ui/` 只有 `logo.png`，tinyshadows 只有 `logo.png`+`title_bg.png` —— **没有一个包有 board.png**，等于没有底板。

改成纯 Compose 绘制：

```kotlin
Brush.verticalGradient(
    0.00f to Color.Transparent, 0.48f to Color.Transparent,
    0.66f to Color.Black.copy(alpha = 0.42f),
    0.82f to Color.Black.copy(alpha = 0.70f),
    1.00f to Color.Black.copy(alpha = 0.88f),
)
```

同时给正文和说话人加 `Shadow(Color.Black, Offset(0f,1f), blurRadius = 6f)`，字号从 `fontSize*0.68 ∈ [11,20]` 提到 `*0.72 ∈ [15,22]`。

### 6. 滑动手势叫不出控制中心 → 加左上角热区

`detectGalgameGestures` 的 tap / longPress 都能用 adb 合成（实测验证过），只有带位移的 swipe 不行：
`input swipe`、`input motionevent` 逐事件发、800ms 慢滑、1500ms 长滑，全都识别不到。
真实手指大概率没问题（同一事件路径），但**不能靠这个来验收**。

加了一个 36dp 静默热区（无涟漪、无视觉），左上角点一下就开控制中心：

```kotlin
Box(Modifier.align(Alignment.TopStart).size(36.dp)
    .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) { onMenu() })
```

实测：点 (28,28) → 控制中心（返回游戏 / 保存 / 加载 / 快速存档 / 快速读档 / 返回主页 / 设置 / 自动 / 快进…）。

### 7. CG 图缺失会让整屏黑掉

`if (cg != null)` 分支直接画 CG，图加载失败时 `AssetImage` 只画个空 Box → 黑屏。
加了 `cgOk` 预检（IO 线程 decode 一次），失败就回退到背景层：

```kotlin
var cgOk by remember(cg?.image) { mutableStateOf(cg != null) }
LaunchedEffect(cg?.image) { cgOk = if (cg == null) false else withContext(Dispatchers.IO) { images.load(cg.image) != null } }
val chara = if (cg == null || !cgOk) line.chara?.let { pack.characters[it] } else null
```

## 三、实测方法（下次照做）

### 装

```powershell
$adb = "C:\Users\1\AppData\Local\Android\Sdk\platform-tools\adb.exe"
& $adb connect 192.168.3.12:5555          # 无线调试；已有 tls transport 时省略
& $adb shell input keyevent KEYCODE_WAKEUP # 不唤醒的话，所有 tap 都白点（屏幕是熄的）
& $adb shell settings put system screen_off_timeout 1800000   # 30 分钟不熄屏
& $adb install -t "galgame-wear\dist\atri-android-debug.apk"
& $adb shell am start -n com.dsh.galgame.atri/com.dsh.galgame.MainActivity
```

- 类名是 `com.dsh.galgame.MainActivity`（namespace 固定），不是 `<applicationId>.MainActivity`
- 想强制刷新已装的同包：先 `pm uninstall <包名>` 再 `pm install -t <apk>`；
  `pm install` 要用 `/data/local/tmp/` 下的文件，`/sdcard` 会被 system_server 的 fuse 权限挡住

### 截图

`adb exec-out screencap -p > x.png` 在 PowerShell 里会把 PNG 写坏（读出来是 malformed）。
用两步：

```powershell
& $adb shell screencap -p /sdcard/s.png
& $adb pull /sdcard/s.png "$out\x.png"
```

### 跳章（不用点几百次）

`SaveStore` 存的是 SharedPreferences `shared_prefs/galgame_saves.xml`，debug 包可以 `run-as` 直接写：

```powershell
& $adb shell am force-stop com.dsh.galgame.atri
& $adb push "$env:TEMP\saves_atri.xml" /data/local/tmp/saves_atri.xml
& $adb shell run-as com.dsh.galgame.atri cp /data/local/tmp/saves_atri.xml shared_prefs/galgame_saves.xml
# 启动 → 读取存档 → 槽 1 → 直接落到目标 chunk:line
```

xml 内容（**不要带 BOM**，PowerShell 的 `Out-File -Encoding utf8` 会加）：

```xml
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="read_pages">[]</string>
    <string name="slots">[{"index":0,"time":1794324600000,"nodeId":"chunk1","nodeTitle":"第1段","lineIndex":425,"thumbnail":""}]</string>
    <string name="read_nodes">[]</string>
</map>
```

### 验收

1. `_tools/audit_apk.py <apk>` — 所有媒体引用必须 0 断链
2. 装 → 开始 → 连点推进 → 截图看：背景、立绘、CG、文字、说话人名
3. 点左上角 36dp → 控制中心 → 快速存档 → 返回主页 → 读取存档 → 进度对得上
4. `dumpsys meminfo` 看 PSS（两个包都在 79–91 MB，稳定）

## 四、仪表/工具（本轮新增）

| 文件 | 用途 |
|---|---|
| `_tools/audit_apk.py` | APK 内资源完整性审计：三类资源表登记数、图是否存在、剧本每行引用的 bg/chara/cg 能否解析，输出"断链"计数 |
| `_tools/fix_pack_media.py` | 洗掉 `line.bg` 里错位的 CG/角色/清屏引用，重新分派到 cg/chara/null |
| `_tools/fix_chara_map.py` | 按说话人重建 `characters.json`（id=说话人名，消除覆盖），只从指定图池取图，支持按台词哈希稳定选图 |
| `_tools/fix_pack_bg.py` | 把空 `line.bg` 填成上一张有效背景（跨 chunk），并给 `script-index` 节点补 bg |

## 五、待人工确认

- **手指上滑是否能呼出控制中心**：adb 合成 swipe 测不出来（见 bug 6）。现在有左上角热区可以替代，手指能滑就更好。
- **ATRI 的立绘策略**：原包只有 4 张人形图，女配角用的是亚托莉 Q 版（`sd004a`），凯瑟琳说话时会出现卡通亚托莉。要更真只能换源（原版 PC 立绘），当前包里没有。
- **小小身影只有苏幼晴有立绘**：94 张 143×380 立绘全是 `syq` 差分；林默（男主）等 21 个说话人不显示立绘。这是"男主无立绘"的标准做法，是否接受。

## 六、还没做的

- 其余 11 部（缘之空、DRACU、天使☆嚣嚣、CLANNAD、夏日口袋、魔女审判、飞鸟会长、海蓝星、猫娘恋人、夏末白夜、永恒）**没跑这轮的四步修复**，它们大概率同样有 bg 错位、立绘错配、背景不继承的问题。
  批量跑法：`fix_pack_media.py <pack>` → `fix_chara_map.py <pack> <rules>` → `fix_pack_bg.py <pack>` → `build_apk.ps1`（Suffix 记得带点）。
- 立绘规则（哪个说话人配哪张图）目前是手写的，11 部要各写一份 `_chara_rules.json`。
