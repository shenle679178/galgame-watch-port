# RPK 格式逆向

小米手环（Vela 系统）上的视觉小说应用包。本文记录从 160 个实际 RPK 里逆出来的结构。

## 1. 外层：就是个 zip

`unzip -l xxx.rpk` 直接能看到内容。文件名 `*.rpk` 只是约定，去掉后缀照样能解开。

```
manifest.json              包名/版本/设计宽度/路由
manifest-watch.json        手表专用清单（部分包只有这个）
app.js                     应用入口，注册全局能力
pages/index/index.js       主页：封面、开始、继续、CG、设置
pages/detail/detail.js     阅读器核心
pages/cgs/cgs.js           CG 鉴赏
pages/lct/lct.js           路线图 / 剧情树
pages/more/more.js         更多
pages/settings/*.js        设置
common/script/scriptDataN.txt   剧本分块
common/image-config.txt         图片清单
common/{evig,bcgi,cimg}/        图片实体（CG / 背景 / 立绘）
i18n/                           多语言
META-INF/CERT                   签名
```

## 2. manifest.json

```json
{
  "package": "com.liuyuze61.ATRI",
  "name": "ATRI",
  "versionName": "1.5.1",
  "minPlatformVersion": 1000,
  "icon": "/common/logo.png",
  "deviceTypeList": ["watch"],
  "features": [
    {"name": "system.router"},
    {"name": "system.storage"},
    {"name": "system.prompt"},
    {"name": "system.file"}
  ],
  "config": {
    "logLevel": "log",
    "designWidth": 336,
    "debug": true
  },
  "router": {
    "entry": "pages/index",
    "pages": {
      "pages/index": {"component": "index"},
      "pages/detail": {"component": "detail"}
    }
  }
}
```

**`config.designWidth` 是关键**：336 → Band 9 Pro/10 Pro（336×480）；212 → Band 10 标准版（212×520）。

实测 160 个包的画布分布：

| 画布 | 数量 | 设备 |
|---|---:|---|
| 336×480 | 129 | 9 Pro / 10 Pro |
| 212×520 | 27 | Band 10 |
| 192×400 | 2 | 小屏兼容 |
| 432×514 | 1 | Watch 5 |
| 216×257 | 1 | 异常包 |

## 3. 两代工具链

| 代 | `packageInfo.toolkit` | 代码形态 | 可改性 |
|---|---|---|---|
| 旧 | 1.1.3（ATRI 2025-04） | `pages/*/*.jsc` 编译字节码 | 只能换素材 |
| 新 | 2.0.x（2025-09 之后） | `pages/*/*.js` 明文 | 能改逻辑 |

判断方法：看 `pages/detail/` 下是 `.jsc` 还是 `.js`。

## 4. 阅读器核心（detail.js）

关键设计是**剧本按块懒加载**：

```js
async loadMinimalChunk(t) {
  uri = `/common/script/scriptData${t}.txt`
  file.readText({
    uri,
    success: s => {
      parseChunkMinimal(s, t)
      addScriptsSparse(...)
      cleanupOldChunks(t)     // 读完清旧块
    }
  })
}
```

手环内存只有几十 MB，所以作者把剧本切成 100+ 个 70–90 KB 的小块，翻到哪读到哪，读完就释放。

**这条设计直接对应到我们的 Android 实现**：`ScriptStore.lines(nodeId)` 按 chunk 读，不整包解析。

## 5. 剧本格式（实测 7 种）

### 5.1 JSON 页表（最常见）

```json
{
  "1": {"b": "画面_黒", "t": "『这位客人』"},
  "2": {"b": "画面_黒", "s": "将臣", "t": "「嗯嗯……」"},
  "3": {"b": "朝武_自室a", "s": "将臣", "t": "「这、这里是……」",
        "c": "芳乃/私服/1/17_top", "cg": "ev101a"}
}
```

字段：`b` 背景、`s` 说话人、`t` 台词、`c` 立绘、`cg` CG、`co` 选项标记、`z` 缩放。

**注意页号不一定从 1 开始**：千恋万花的 `scriptData112.txt` 从 `55501` 起，`scriptData65.txt` 从 `32001` 起。检测格式时不能用 `"1"` 写死。

### 5.2 对话数组

```json
[
  {
    "background": "海_夕方",
    "dialogues": [
      {"character": "亚托莉", "text": "「主人，我们走吧」"},
      {"character": "", "text": "海风吹过"}
    ],
    "cgImage": "",
    "characters": ["亚托莉"]
  }
]
```

### 5.3 KiriKiri 指令流

```json
[[0, "*com_part_1"], [2, "空_青空"], [3, "柊史", "「糟糕，要死了」"], [5, "sd612a"]]
```

指令码：`0` 标签、`1` 章节、`2` 背景、`3` 对话（说话人, 台词）、`4` 选项、`5` CG 或立绘、`6` 跳转。

### 5.4 帧表（命运石之门）

```json
{
  "frames": [["说话人", "台词", ...], ...],
  "views":  [["图层1", x, y, w, h, ...], ...]
}
```

**关键坑**：`views` 与 `frames` 长度可能不同（稀疏视图）。
- 长度相同 → `view = views[i]`
- 长度不同 → 帧里第 3 项才是视图索引，`view = views[frames[i][2]]`

### 5.5 VM 指令流（夏日口袋）

```json
[{"op": "set", "variable": 30001, "value": 1920},
 {"op": "text", "speaker": "", "text": "終章クリアフラグで..."},
 {"op": "jumpScene", "scene": 6, "target": 2}]
```

### 5.6 webpack 内嵌 JS 对象（猫町夜话）

剧本被编译进 147 KB 的压缩 JS 里，键名不带引号：

```js
{id:"c1-01",bg:"教室",speaker:"凛",text:"「早上好」"}
```

要用状态机把 JS 对象字面量转成 JSON（先处理转义，再逐对象提取）。

### 5.7 TSV 行

```
s	苏幼晴	「你来了」
b	教室_昼
p	syq	0	37
```

## 6. 图片清单

```json
{
  "cg":          ["/common/evig/ev101a.jpg", ...],
  "characters":  ["/common/cimg/aq01_1.png", ...],
  "backgrounds": ["/common/bcgi/ecall.jpg", ...]
}
```

三分类，路径相对包根。千恋万花 636 CG / 140 立绘 / 98 背景。

## 7. 图片规格（实测）

| 作品 | 主尺寸 | 格式 | 平均 |
|---|---|---|---|
| ATRI | 336×480 | PNG | 41 KB/张 |
| 千恋万花 | 336×480 + 长条立绘 242×926 | PNG/JPEG 混合 | 15 KB |
| 命运石之门 | 320×180 横版 + 1350×189 长条 | PNG/JPEG | 21 KB |
| 魔女的夜宴 | 212×520 立绘 / 432×514 CG | PNG | 6 KB |
| 夏日口袋 | 320×180 | JPEG 为主 | 14 KB |

**规律**：设计宽度 336（或横版 320），立绘保持原比例不裁，格式按透明度选（透明 PNG / 不透明 JPEG）。

## 8. 立绘的三种组织方式

### 8.1 单张整图

`cimg/aq01_1.png` 就是一张完整立绘，直接映射。

### 8.2 body + face 分层（DRACU、飞鸟会长、魔女的夜宴）

有 `char_data.txt` / `*-map.txt` 给坐标：

```
face_x = (face.left - body.left) * body.scale
face_y = (face.top  - body.top ) * body.scale
```

离线合成一张，body 放 (0,0)，face 按坐标叠上去。

### 8.3 数字索引（小小身影、永恒与星辰）

```json
{"cs": [{"k": "syq", "i": 37}]}
```

`i` 是排序后图片列表的序号，角色 key 各占一段区间。

## 9. 加密情况

| 层 | 是否加密 | 处理 |
|---|---|---|
| zip 外层 | 明文 | 直接解 |
| 剧本 | 明文 | 直接读 |
| 文本字符 | 可能 PUA 加密 | 包内带 ttf，用 `Font(assetManager, path)` 加载 |
| 立绘 .tlg | 可能加密 | 标准 TLG5/6 可解；`EMF4/1`/`UMF4/1` 是 E-mote 模型 |

**PUA 字体加密**（命运石之门）：文本存 `\ue000-\uf8ff` 私有区码位，靠作品自带 ttf 渲染。
必须把字体打进包里，而且**字体不能跨作品共用**（两部作品 PUA 映射不同）。

**E-mote**（ATRI）：`fgimage.xp3` 里 1194 个 `.tlg` 头是 `EMF4/1` / `UMF4/1`，
不是静态图而是 E-mote 动态立绘模型。`FreeMote.Tlg.CheckTlg()` 全部返回 false。
这类作品没有"一张完整立绘"可解，只能运行时截图，或另找官方立绘 PNG。

## 10. XP3（PC 原版）的结构对照

要拿原版高清素材，PC 版是 KiriKiri XP3：

| XP3 包 | 内容 | 对应 RPK |
|---|---|---|
| `fgimage.xp3` | 立绘（.tlg 或 PNG） | `common/cimg` |
| `bgimage.xp3` | 背景 | `common/bcgi` |
| `evimage.xp3` / `vol1.xp3` | CG（`ev*.png`） | `common/evig` |
| `scn.xp3` | 剧本（`.ks.scn`） | `common/script` |

**XP3 索引结构**（自己写解析器时）：

```python
magic = b'XP3\r\n \n\x1a\x8bg\x01'      # 11 字节
dir_offset = int64(data, 11)             # 偏移 11 处的 8 字节
if uint32(data, dir_offset) == 0x80:     # 二次跳转
    dir_offset = int64(data, dir_offset + 9)
header_type = data[dir_offset]           # 0 = 明文，1 = zlib
if header_type == 0:
    size = int64(data, dir_offset + 1)
    hdr  = data[dir_offset + 9 : dir_offset + 9 + size]
else:
    packed   = int64(data, dir_offset + 1)
    unpacked = int64(data, dir_offset + 9)   # 注意：多了 8 字节
    hdr = zlib.decompress(data[dir_offset + 17 : dir_offset + 17 + packed])
```

段结构：`sig(4) + size(8)`，`File` 段里套 `info`（文件名/大小/加密标志）和 `segm`（偏移）。
`segm` 每条 **28 字节**：`int32 compressed + int64 offset + int64 size + int64 packed_size`。

`info` 里的 `enc != 0` 表示**文件内容加密**，要用 GARbro 选对应游戏名解密（如 `Senren * Banka`）。

## 11. 从 RPK 到 Android pack 的字段映射

| RPK | Android pack |
|---|---|
| `scriptDataN.txt` 页表 | `scripts/chunkN.json` + `script-index.json` |
| `image-config.txt` | `backgrounds.json` / `characters.json` / `cg.json` |
| `b` / `s` / `t` / `cg` | `bg` / `speaker` / `text` / `cg` |
| `c`（`body?face=x`） | `chara`（离线合成后的单张） |
| 无 | `routes.json`（剧情树） |
| 无 | `manifest.font`（PUA 字体） |
