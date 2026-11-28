# 移植模板：任意 PC / 安卓 galgame → 手表版

> 这份文件是把 21 部作品（160 个 RPK）逆向完之后提炼出的**制作逻辑 + 数据契约 + 流水线**。
> 目标：给一部新游戏，能按这里的判断树一路做到能装的 APK，不用重新摸。

---

## 一、逆向结论：这些 RPK 到底是什么

`*.rpk` 是 **Xiaomi Vela 手表应用的打包格式**（本质是 zip），里面是「一个 JS 阅读器 + 一堆素材」：

```
manifest.json          包名/应用名/设计宽度/页面路由（designWidth=336）
manifest-watch.json    手表专用清单
app.js                 应用入口（1.6 KB，注册全局能力）
pages/index/index.js   主页：封面、开始游戏、继续、CG、设置
pages/detail/detail.js 阅读器核心（60 KB）：翻页、渲染、存档、懒加载剧本
pages/cgs/cgs.js       CG 鉴赏
pages/lct/lct.js       流程图 / 剧情树
pages/more/more.js     更多
pages/settings/...     字号、行距、翻页方式、屏幕常亮
common/script/scriptDataN.txt   剧本分块（每块约 500 页）
common/image-config.txt         图片清单：{cg, characters, backgrounds} 三个数组
common/{evig,bcgi,cimg}/        图片实体（CG / 背景 / 立绘）
i18n/                    多语言
META-INF/CERT            签名
```

**两代工具链**：
| 代 | `packageInfo.toolkit` | 代码形态 | 能否改 |
|---|---|---|---|
| 旧 | 1.1.3（ATRI 2025-04） | `pages/*/*.jsc` 编译字节码 | 不能改，只能替换素材/剧本 |
| 新 | 2.0.x（2025-09 之后） | `pages/*/*.js` 明文 | 能改逻辑 |

### 阅读器的关键设计（detail.js 逆向）

```js
// 剧本懒加载：按块读，读完清旧块（手表内存只有几十 MB）
loadMinimalChunk(t) {
  uri = `/common/script/scriptData${t}.txt`
  file.readText({ uri, success: s => { parseChunkMinimal(s, t); addScriptsSparse(...); cleanupOldChunks(t) } })
}
```

对应到我们 Android 版就是 `ScriptStore.lines(nodeId)` —— 同一个思路，按 chunk 读、不整包解析。

---

## 二、作者的制作工作流（反推）

1. **从 PC 版提取素材** —— 立绘、CG、背景、剧本全量导出；
2. **规范尺寸** —— 统一缩到 **设计宽度 336**（横版作品用 320×180）；立绘保持原比例不裁（出现过 242×926 的长条）；
3. **选格式** —— 需要透明的立绘用 PNG，背景/CG 用 JPEG；实测平均 **6–41 KB/张**（PNG 8-bit / JPEG q60-70）；
4. **结构化剧本** —— 转成 `{"页码": {"b":背景名, "s":说话人, "t":台词}}` 的页表，按 ~500 页切成 `scriptDataN.txt`；
5. **写清单** —— `image-config.txt` 里按 `cg / characters / backgrounds` 三分类列出所有图片路径；
6. **套模板工程** —— `app.js` + 6 个页面（index/detail/cgs/lct/more/settings）基本不变，只改数据；
7. **打包** —— 用 Vela 工具链打成 RPK，签名。

**这套流程的本质是「数据驱动 + 固定渲染器」**：渲染器写一次，每部游戏只换数据。

---

## 三、数据契约（RPK 侧，要能读也能写）

### 剧本页表（`common/script/scriptDataN.txt`）
```json
{
  "1": { "b": "画面_黒.jpg", "t": "『这位客人』" },
  "2": { "b": "画面_黒.jpg", "s": "将臣", "t": "「嗯嗯……」" },
  "3": { "b": "朝武_自室a.jpg", "s": "将臣", "t": "「这、这里是……」", "c": "芳乃/私服/1/17_top.png", "cg": "ev101a.jpg" }
}
```
- `b` 背景文件名、`s` 说话人、`t` 台词、`c` 立绘指令、`cg` CG 名、`co` 选项标记

### 图片清单（`common/image-config.txt`）
```json
{
  "cg":          ["/common/evig/ev101a.jpg", ...],
  "characters":  ["/common/cimg/aq01_1.png", ...],
  "backgrounds": ["/common/bcgi/ecall.jpg", ...]
}
```

### 目录约定
| 目录 | 放什么 | 命名 |
|---|---|---|
| `common/evig/` | CG、特效 | `ev101a.jpg`、`ef_丸.png` |
| `common/bcgi/` | 背景 | `朝武_自室a.jpg` |
| `common/cimg/` | 立绘（含分层 body/face） | `ch_<md5>_body.png`、`ch_<md5>_face.png` |
| `common/script/` | 剧本块 | `scriptData1..N.txt` |

---

## 四、我们 Android 版的对应格式（pack）

RPK 的字段一一对应到 pack，渲染器换成 Kotlin/Compose（`galgame-wear` 工程）：

| RPK | 我们的 pack | 说明 |
|---|---|---|
| `scriptDataN.txt` 页表 | `scripts/chunkN.json` + `script-index.json` | 块大小按场景切（200–972 行），不再固定 500 |
| `image-config.json` | `backgrounds.json` / `characters.json` / `cg.json` | 带 `id/image/order` |
| `b/s/t` | `bg/speaker/text` | 同义 |
| `c`（`body?face=x`） | `chara`（先离线合成分层立绘） | 见下 |
| `cg` | `cg` | 直接对应 |
| 无 | `routes.json` | 剧情树：共通线 + 女主线 |
| 无 | `manifest.json` 的 `font` | PUA 字体加密作品需要 |

**额外能力（RPK 没有、我们加的）**：
- 分层立绘离线合成（DRACU 的 body+face、飞鸟会长的 16×20、魔女夜宴的 45 body × 1838 face）
- PUA 字体渲染（命运石之门/0：包内带 ttf，用 `Font(assetManager, path)` 加载）
- 剧情树（共通线 + 女主线，按角色台词峰值切）
- 文字底板用 Compose 渐变（RPK 依赖 `board.png`，多数包没有）

---

## 五、给一部新游戏，怎么判断怎么做（决策树）

### 第 1 步：认出引擎

| 特征 | 引擎 | 提取工具 |
|---|---|---|
| `.xp3`、`data.xp3`、`startup.tjs` | KiriKiri | GARbro / krkrz 分析 |
| `data.unity3d`、`*_Data/`、`sharedassets` | Unity | **AssetStudio / UnityPy**（我们已有 UnityPy 1.25.4 + TypeTreeGeneratorAPI） |
| `www/`、`js/plugins/`、`.rpgmvp` | RPG Maker MV/MZ | 直接读 `.json` + 解 `.rpgmvp` |
| `GameData/`、`.pak`、`script.rpy` | Ren'Py | unrpyc + rpa 解包 |
| `.ks`、`*.txt` 明文指令数组 | KiriKiri 移植版 | 直接读（魔女的夜宴就是这样） |
| 自研 `.dat`/加密 | 需逆向 | 先抓运行时的文件读取 |

### 第 2 步：认出剧本载体（决定了工作量）

| 载体 | 特征 | 我们已有的适配器 |
|---|---|---|
| `{"页号":{"b/s/t"}}` JSON 页表 | 千恋/LimeLight/DRACU/天使/缘之空/飞鸟 | `build_pack.py` |
| `[{"background","dialogues":[{character,text}]}]` | ATRI/完蛋男同学 | `build_pack_story.py` |
| `[{章节,画面,characters,cgImage,dialogues}]` story 块 | gal高手 | `rpk2pack_a.build_story_chunks` |
| KiriKiri `.ks` 指令数组 `[2,"bg"],[3,"说话人","台词"]` | 魔女的夜宴 | `majyo_build.py` |
| `{"frames":[[说话人,台词,...]], "views":[[图层...]]}` 帧表 | 命运石之门/0 | `steins_build.py` |
| webpack 内嵌 JS 对象（unquoted keys） | 猫町夜话 | `nekoma_build.py`（含 JS→JSON 状态机） |
| `[{"op":"text"/"image"/"jumpScene"}]` VM 指令流 | 夏日口袋 | `build_pack_summer.py` |
| TSV 行 `s\t说话人\t台词` | 小小身影/猫娘/永恒/海蓝星/夏末白夜 | `build_pack_tsv.py` |
| `op:"image"` 分层指令 | 夏日口袋 | `build_pack_summer.py` |

**判断方法**：随便打开一个剧本文件看前 200 字节：
- 以 `{"1":` 开头 → 页表
- 以 `[{` 开头且含 `"dialogues"` → 对话数组
- 以 `[[0,"*标签"],[2,"背景"],[3,"说话人","台词"]]` → KiriKiri 指令
- 以 `[{"op":` 开头 → VM 指令流
- 以 `{"frames":[` 开头 → 帧表
- 全是 `\ue000` 这种 PUA 字符 → **字体加密**，必须连字体一起提取

### 第 3 步：认出立绘形态

| 形态 | 判断 | 处理 |
|---|---|---|
| 单张整图 | `cimg/` 里每角色几张 336×480 | 直接映射 |
| body + face 分层 | 有 `char_data.txt` / `*-map.txt` 带坐标 | 离线合成（`dracu_chara_fix.py`） |
| 数字索引 | `cs[{"k":"syq","i":37}]` + 排序图片 | `build_pack_indexed.py` |
| 切片（眼睛/嘴） | 图片只有 80×70 | 说明是极简移植，只能放弃或换源 |

### 第 4 步：跑流水线

```
probe_new_game.py  →  判断引擎/载体/立绘形态，输出建议
        ↓
（引擎对应提取器）→ 导出 script / bg / chara / cg 到 <work>/
        ↓
build_*.py（选对应格式适配器）→ 生成 pack
        ↓
fix_pack_media.py  →  洗 bg 字段里错位的 CG/角色/清屏引用
fix_chara_map.py   →  按说话人重建立绘映射（id=说话人名，绝不重名）
fix_pack_bg.py     →  补全空背景（跨块继承）
fix_pack_cg.py     →  剔除 monoloop 这类伪 CG
routes_v5.py       →  剧情树（共通线 + 女主线）+ 按场景切块
        ↓
audit_apk.py（打包后）→ 三类资源 0 断链
        ↓
build_apk.ps1 -Suffix .xxx -Label 作品名  →  APK
```

---

## 六、工具链（21 部验证过的脚本）

| 脚本 | 作用 | 关键参数 |
|---|---|---|
| `_tools/rpk_inventory.py` | 清点一批 RPK，识别作品名/包名/资源规模 | 目录 → json |
| `_tools/probe_new_game.py` | **新游戏入口**：自动判断引擎/剧本载体/立绘形态 | 游戏目录 |
| `_tools/rpk2pack_a.py` | 三种主流剧本形态的通用转换器 | pack 目录 + rules |
| `_tools/{nekoma,majyo,steins}_build.py` | 三部特殊格式的专用转换器 | — |
| `_tools/build_pack*.py` | 页表 / 指令流 / TSV / 分层 四种格式 | — |
| `_tools/fix_pack_media.py` | 洗 `bg` 字段里混入的 CG/角色/清屏 | pack 目录 |
| `_tools/fix_chara_map.py` | 按说话人重建立绘映射 | pack + rules.json |
| `_tools/fix_pack_bg.py` | 空背景补上一张（跨块） | pack 目录 |
| `_tools/fix_pack_cg.py` | 剔除伪 CG（monoloop 等） | pack 目录 |
| `_tools/routes_v5.py` | 剧情树 + 按场景切块 | pack 名 |
| `_tools/audit_apk.py` | 打包后资源审计（0 断链才算过） | apk |
| `_tools/build_apk.ps1` | 构建单个 APK（带启动器名字） | Pack/Suffix/OutName/Label |
| `_tools/build_all*.py` | 批量构建（21 部 / 15 部 / 指定） | — |
| `_tools/test_drive.py` | 装机实测：跳章截图 + 控制中心 + 测完卸载 | 关键字 |
| `_tools/install_all.py` | 批量装机 | — |
| `_tools/watch_keepalive.ps1` | 手表无线调试保活 | — |

---

## 七、验收清单（每部都要过）

1. `audit_apk.py`：**三类资源全部 0 断链**
2. 立绘：`characters` 表里每个 id 的图都存在、不是 <50×50 的占位图、多人共用不超过预期
3. 背景：`bg` 引用 100% 能解析（缺的用 `fix_pack_bg` 补）
4. 剧情树：`routes_v5` 覆盖 100% 块、各线不重叠
5. 装机实测：入口 → 有立绘的行 → 有 CG 的行 → 左上角热区开控制中心 → 存档
6. 体积：单部 20–100 MB（夏日口袋是特例，894 张背景全 PNG 导致 101 MB）
7. 测完卸载（除非用户要求保留）

---

## 八、21 部踩过的坑（新游戏直接避开）

| 坑 | 现象 | 根因 | 修法 |
|---|---|---|---|
| 包名后缀丢点 | 装新版但画面没变 | `-Suffix atri` → `com.dsh.galgameatri` | 后缀必须带前导点，装完核对 `lastUpdateTime` |
| `bg` 字段混入 CG 名 | 大量行黑屏 | 原脚本用 `background` 放当前大图 | `fix_pack_media.py` 按 bg→cg→chara 重分派 |
| 角色 id 复用 | 说话人名错乱 | 52 人挤 23 个 id，Map 后者覆盖前者 | `fix_chara_map.py`：id 用说话人名 |
| 立绘池混道具 | 凯瑟琳是一双鞋 | 把 `item028` 等道具图当人物 | 只从人工确认的人形图池取 |
| 伪 CG | 人物消失只剩一帧动图 | `cg` 表里有 `monoloop_motion` | `fix_pack_cg.py` 剔除 |
| 背景不继承 | 台词掉进纯黑 | 只有少数行有 `bg` | 运行时 `lastBg` 继承 + `fix_pack_bg.py` |
| 无文字底板 | 白字糊在浅色背景上 | 包内没有 `board.png` | Compose 渐变 + 文字阴影 |
| 立绘分层 | 满屏一只眼睛 | 把 face 切片当立绘 | 按 `char_data` 坐标合成 |
| PUA 字体加密 | 文字全是方块/乱码 | 文本存 PUA 码位 | 包内带 ttf + `Font(assetManager, path)` |
| 字体不能共用 | 石头门0 乱码 | 两部 PUA 映射不同 | 字体必须**按作品**打包 |
| 无线调试自关 | 所有 adb 操作失效 | 手表息屏/断连 | `watch_keepalive.ps1` 90 秒唤醒 |
| `exec-out screencap` | 截图损坏 | PowerShell 管道破坏二进制 | `shell screencap` 到 sdcard 再 `pull` |

---

## 九、给新游戏的输入清单（你只需要给这些）

- 游戏本体（PC 版目录 / 安卓 APK / 已经解包的资源目录都行）
- 或者：PC 版 + 引擎名（KiriKiri / Unity / RPG Maker / Ren'Py / 自研）
- 想保留的语言（原版日文 / 官方中文 / 汉化补丁）
- 是否需要剧情树（多女主作品建议要）

拿到之后我先跑 `probe_new_game.py` 出一份「能不能做、要多少工作量、预计多大」的报告，再动手。

---

## 十、探测脚本实测（`_tools/probe_new_game.py`）

给一部游戏（目录 / .rpk / .apk / .zip 都行），一条命令出报告：

```powershell
python _tools\probe_new_game.py D:\dsh\qqyd_rpk\qlwh.xbpro.release.1.0.1 (1).rpk
```

2026-11-14 用 6 部真身验证过，识别结果全部正确：

| 输入 | 引擎 | 剧本载体 | 图片规格 |
|---|---|---|---|
| `qlwh.xbpro`（千恋万花） | Vela 移植版 | JSON 页表 | 819 张，336×480 为主，PNG/JPEG 混合，15 KB/张 |
| `senrenbanka`（千恋日文版） | Vela 移植版 | JSON 页表 | 877 张，含 242×926 长条立绘，13 KB/张 |
| `cn.sabbatofthewitch`（魔女的夜宴） | Vela 移植版 | KiriKiri 指令数组 | 2080 张，212×520，PNG，6 KB/张 |
| `steins-b9.16`（命运石之门） | Vela 移植版 | **PUA 字体加密** | 1453 张，320×180 + 1350×189，15 KB/张 |
| `9PATRI1.5.1`（ATRI） | Vela 移植版 | 对话数组 | 90 张，336×480，PNG，41 KB/张 |
| `com.summer.b9`（夏日口袋） | Vela 移植版 | VM 指令流 | 1336 张，320×180，JPEG 为主，11 KB/张 |

三个反推出来的**通用规律**：

1. **设计宽度 = 336**（ATRI/千恋/魔女夜宴都是 336 宽的整数倍关系）；横版作品用 **320×180**（命运石之门、夏日口袋）。
2. **立绘不裁原比例**：出现过 242×926、1350×189 这种极端长条，渲染层用 `ContentScale.Fit` 兜着，不预裁。
3. **格式按透明度选**：需要透明的立绘/特效用 PNG（8-bit 调色板，6–41 KB），不透明的背景/CG 用 JPEG（q60–70，10–20 KB）。整包平均压到 **6–41 KB/张**，这是 RPK 能做到 14 MB 装下 55,901 行 + 819 张图的关键。

---

## 十一、原版素材到底藏在哪（以 ATRI 为例，KiriKiri/XP3）

> 依据：[2DIPW/atri_extract_toolbox](https://github.com/2DIPW/atri_extract_toolbox) 的资源包索引，
> 以及 [lictex/atri-composite](https://github.com/lictex/atri-composite) 的立绘组装说明（实测可用）。

ATRI 原版（Steam 版，KiriKiri 引擎）有 5 个 XP3 包，**素材按用途分在不同包里**：

| XP3 包 | 里面的文件 | 是什么 | 用什么处理 |
|---|---|---|---|
| **`fgimage.xp3`** | `.tlg` 零件（身体/脸/表情/手臂分开） | **角色立绘**（分层） | GARbro 解包 → `atri-composite` 按坐标组装 → PNG |
| **`bgimage.xp3`** | 背景图 + 场景效果图 | **背景** | GARbro 解包（导出 PNG/JPG） |
| **`vol1.xp3`** | `ev*.png` 剧情 CG、`sd*.png` Q 版小剧场 CG、`b*.ks.scn` 剧本 | **CG + 剧本** | GARbro 解 ev/sd；剧本用 FreeMote 的 `PsbDecompile.exe` 反编译成 JSON |
| `data.xp3` | `image/*` 系统图、`bgm/*.ogg`、`sound/*.ogg`、`video/*` | UI/音乐/音效/过场 | GARbro（手表版通常全砍） |
| `voice.xp3` | `system/*.opus` | 系统语音 | 手表版砍掉 |

**三个关键认识**：

1. **立绘是"零件"不是整图**。`fgimage.xp3` 里每个角色拆成 身体 + 脸 + 表情 + 手臂 多张 `.tlg`，
   文件名不能改（`atri-composite` 靠文件名拼）。要得到完整立绘必须组装 —— 这就是为什么半成品移植包里
   立绘只有个位数（组装成本高），我们必须走"组装或另找整图"两条路。
2. **CG 是现成的整图**（`ev*.png`），直接解出来就是，不需要处理。
3. **背景也是现成整图**（`bgimage.xp3`），但原版是 **1280×720 横版**，要塞进 336×480 竖屏必须做处理（见下节）。

**其它引擎的素材位置对照**：

| 引擎 | 立绘 | CG | 背景 | 剧本 |
|---|---|---|---|---|
| KiriKiri | `fgimage.xp3`（.tlg 零件） | `vol*.xp3` 的 `ev*.png` | `bgimage.xp3` | `*.ks.scn`（FreeMote 反编译） |
| Unity | `sharedassets*.assets` 里的 Sprite/Texture2D | 同上（按名字找 `ev`/`cg`） | 同上（`bg`） | `resources.assets` 里的 TextAsset，或自研二进制 |
| RPG Maker MV | `www/img/pictures`、`www/img/faces` | `www/img/pictures` | `www/img/parallaxes` | `www/data/Map*.json` + `CommonEvents.json` |
| Ren'Py | `game/images/`（按标签命名） | 同左 | 同左 | `game/*.rpy`（unrpyc 还原） |

---

## 十二、小屏构图：为什么"直接截图"会人物过小，作者怎么解的

### 直接缩放的代价（算给你看）

原版 1280×720 横版 → 若要塞进 336 宽的屏幕：
- 等比缩放：336×189，屏幕高 480 → **上下各留 145 px 黑边，浪费 60% 屏幕，人物只剩 189 px 高**
- 裁中间竖条（336:480 = 7:10）：从 1280×720 里只能取 **504×720**（39% 宽度）→ 场景左右被砍，人物常被切掉半边

这两种都是"人物过小 / 场景过大"的根源。

### 作者实际用的办法：**立绘和背景分开处理**

我量了 21 部的实际尺寸（`Image.alpha` 包围盒统计）：

| 作品 | 立绘尺寸 | 立绘内容占屏 | 背景尺寸 | 策略 |
|---|---|---:|---|---|
| ATRI | 336×480 画布 | 277×331 = **69% 高 / 82% 宽** | 336×480 | 竖屏独立立绘 |
| 千恋万花 | 347×946（原比例不裁） | **100% 填充** | 336×480 | 长条立绘 + 铺满背景 |
| 命运石之门 | 133×288、176×282 | 100% 填充 | 320×180 | 横版整套（信箱式） |
| 魔女的夜宴 | 212×520 | 100% 填充 | 432×514 | 长条立绘 |
| 夏日口袋 | 320×180 画布 | — | 320×180 | 横版整套 |

**四条规则**（可以照抄）：

1. **背景**：裁切或拉伸到**铺满**屏幕（336×480），允许变形/丢边角 —— 背景只负责氛围；
2. **立绘**：**独立贴图**，保留原比例，按"高度占屏幕 70–100%"缩放，底部对齐（`Alignment.BottomCenter` + `fillMaxHeight(1.02) + fillMaxWidth(0.86) + ContentScale.Fit`），**绝不和背景一起缩放**；
3. **CG**：保持横版比例，信箱式居中显示（不裁人物脸），或 `ContentScale.Crop` 铺满（看 CG 是不是人物特写）；
4. **文字**：底部渐变底板 + 文字阴影（不要指望原版有 `board.png`）。

按这四条做出来的效果就是：**背景填满屏幕、人物占屏 70% 以上、CG 不被裁掉主体**，也就是"人物不小、场景不大"。

### 如果原版立绘是"零件"（ATRI 这类）

组装后**先按人物的实际像素高度缩放到目标高度**（比如让立绘占屏 75% = 360 px），再贴到底部；
不要先缩背景再叠立绘，那样人物高度会随背景一起缩水。

### 实测对比（本机原版素材，2026-11-14）

本机有《星空列车与白的旅行》的原版 Unity 素材（`_game/trial/*_Data/data.unity3d` 840 MB）
和原版安卓 APK（`F:\dsh\Downloads\base.apk` 1.6 GB），用它做了三方案对照：

- 原版背景 **1280×720**、CG **2560×1440**、立绘 **900×1677 / 1500×1200 / 900×1500**（比例不统一）
- 屏幕 **336×480**

| 方案 | 做法 | 人物高度 | 副作用 |
|---|---|---:|---|
| A | 原版画面截图后整体等比缩到 336 宽 | **170 px = 35% 屏高** | 上下各 145 px 黑边，浪费 60% 屏幕 |
| B | 背景直接拉伸铺满 + 立绘独立缩到 75% | **360 px = 75% 屏高** | 背景被横向拉宽（云会变形） |
| C | 背景按比例**裁切**铺满 + 立绘独立 75% | **360 px = 75% 屏高** | 左右各裁掉约 30%（构图收紧，人物更突出） |

**A 的人物只有 C 的 47%** —— 这就是「直接截下来人物过小」的量化结果。

对比图：`shots/compose_compare2.png`

结论：**背景和立绘必须分开处理**，用 C（裁切）或 B（拉伸），立绘永远独立按屏高缩放，绝不跟背景一起缩。

---

## 十三、实测：ATRI 的立绘不是静态图，是 E-mote 动态模型

> 2026-11-14 实测。下载了 ATRI 原版（Steam 版种子）的 `fgimage.xp3`（237 MB），
> 用 GARbro 打开、提取 1194 个 `.tlg`（147 MB），逐个验头。

### 目录结构（GARbro 里直接可见）

```
fgimage.xp3/
  アトリ/        tatr01.pbd    tatr01_1_334.tlg(2.2MB)  tatr01_1_700.tlg(1.4MB) ...
  キャサリン/    サダ/  凛々花/  壱司/  水菜萌/  夏生/  unknown/
  emotion.csv  facezoom.csv  standoff.csv  tai01.sinso ...
```

### 关键：文件头是 `EMF4/1` 和 `UMF4/1`，不是 `TLG5.0`/`TLG6.0`

```
tatr01_511.tlg      45 4d 46 34 2f 31 01 73   = "EMF4/1" 
tatr01_l_334.tlg    55 4d 46 34 2f 31 01 73   = "UMF4/1"
```

`FreeMote.Tlg.TlgNative.CheckTlg()` 对这些文件全部返回 false，
GARbro 选"另存为 PNG"报「无效的文件格式」。

**EMF4/UMF4 是 E-mote 的模型/动作数据格式**（E-mote 是 Live2D 的竞品，做角色动态立绘）。
ATRI 的女主亚托莉是 E-mote 动态立绘，所以 `fgimage.xp3` 里没有一张完整的静态立绘 ——
全是分层零件 + 动作数据。

**这解释了移植版为什么只有 4 张人形图**：作者要从 E-mote 运行时里逐帧截图/或另找立绘 PNG，
成本远高于"解 xp3 拿 PNG"，所以只做了几个主要姿势，其余女配只能用 Q 版顶替。

### 对模板的修正

| 作品类型 | 立绘在哪 | 能不能直接解 | 做法 |
|---|---|---|---|
| 传统静态立绘（YuzuSoft 等） | `fgimage.xp3` 里的 PNG / TLG | **能**（GARbro / FreeMote.Tlg） | 解出来就是整图，直接缩放 |
| **E-mote 动态立绘（ATRI）** | `fgimage.xp3` 里的 `EMF4`/`UMF4` 模型 | **不能** | 要 E-mote 运行时截图，或找官方/同人立绘 PNG |
| Unity（星空列车） | `data.unity3d` 的 Sprite/Texture2D | 能（UnityPy） | 见第四章实测 |

**判断方法**：解出任意 `.tlg`，读前 8 字节 —— `TLG5.0`/`TLG6.0` 是静态图，`EMF4/1`/`UMF4/1` 是 E-mote 模型。

### 静态立绘的对照样本（千恋万花，YuzuSoft）

`Senren Banka` 的 XP3 布局（nyaa 做种 24）：

| 包 | 大小 | 内容 |
|---|---|---|
| `fgimage.xp3` | 336.6 MB | 立绘（YuzuSoft 用 PNG） |
| `bgimage.xp3` | 289.7 MB | 背景 |
| `evimage.xp3` | 752.7 MB | CG |
| `scn.xp3` | 142.3 MB | 剧本 |
| `data.xp3` / `voice.xp3` / `video*.xp3` | 960 / 1233 / 3414 MB | 系统/语音/视频（手表版全砍） |

只取 fgimage + bgimage 就够做立绘/背景对比，1.4 GB 而不是整个 9.5 GB。

---

## 十四、完整的原版 → 移植版数据（千恋万花实测，2026-11-14）

### 拿到了什么

nyaa 上 `Senren Banka`（做种 24，9.49 GB / 44 文件）只下两个包：

| 包 | 大小 | 内容 |
|---|---|---|
| `fgimage.xp3` | 336.6 MB | 立绘 |
| `bgimage.xp3` | 289.7 MB | 背景 |

GARbro 打开时必须选对加密方案（列表里的 **`Senren * Banka`**，选 NoCrypt 只能列目录不能解码）。
选对之后 `F4` 勾「提取图像 / 另存为 PNG」，1716 张全部解出，**没有一张失败**。

### 原版立绘的真实尺寸

```
１芳乃/  芳乃a_1907.png    1901 × 3260    3.8 MB
１芳乃/  芳乃b_1994.png    1947 × 3317    3.3 MB
５小春/  小春b_2120.png    1866 × 3146    1.7 MB
```

**YuzuSoft 的立绘是 1.9K × 3.3K 的超高清分层图，单张 2–4 MB**（为 4K 屏准备）。
目录按角色分：`１芳乃 / ２茉子 / ３ムラサメ / ４レナ / ５小春 / ６芦花 / ７みづは / ８廉太郎 / １１比奈実` ——
**和剧情树推出来的女主名单（芳乃/茉子/丛雨/蕾娜/小春/芦花）完全一致**，反向验证了 `routes_v5` 的判线是对的。

### 移植版的对应尺寸

```
pack 里：aq01_1.png   347 × 946   57 KB
```

| 环节 | 尺寸 | 体积 |
|---|---|---|
| 原版 | 1901 × 3260 | 3.8 MB |
| 移植版 pack | 347 × 946 | 57 KB |
| 手表实际显示 | ~120 × 360（占屏高 75%） | — |

**缩放比例：宽 18.3%、高 29%（不是等比！原版是 0.583 的宽高比，移植版是 0.367）**
**面积压缩到 5.3%，体积压缩到 1/68。**

也就是说作者做了两件事：
1. **裁掉两侧留白**（原版 1894×3254 的内容区，两侧透明边去掉）
2. **按"宽 18%"缩放**，让立绘在 336 宽的屏上占约 60 宽的可见宽度、360 高的可见高度

### 背景包（bgimage.xp3，289.7 MB）

同样是 YuzuSoft 加密，同一方案可解。原版背景是 1280×720（同 Unity 作品），
移植版缩到 336×480 满屏 —— 和第十二章的裁切结论一致。

### 对比图

`shots/orig_vs_port.png`：原版 1901×3260（3.8 MB）｜移植版 347×946（57 KB）｜手表 336×480 显示效果。

### 这条链路的完整命令序列

```powershell
# 1. 取种子元数据（只要 30 秒，不用下整个 9.5 GB）
aria2c --bt-metadata-only=true --bt-save-metadata=true <magnet>

# 2. 只下需要的包（--select-file 用 torrent 里的文件序号）
aria2c -T xxx.torrent --select-file=34,35 --seed-time=0

# 3. GARbro 打开 → 加密方案选对应游戏名 → F4 → 勾「提取图像」→「另存为 PNG」→ 提取
#    （选 NoCrypt 时只能列目录，"另存为 PNG" 会报「无效的文件格式」）

# 4. 输出了 1716 张 PNG，直接看尺寸就能算出作者用了多少缩放
```
