> **仓库分工**
> - 本仓库（**galgame-watch-port**）：文档、工具链、Compose 阅读器源码、RPK 逆向资料。纯代码，2 MB。
> - 素材仓库（**[galgame-watch-assets](https://github.com/shenle679178/galgame-watch-assets)**）：160 个 RPK 原包 + 20 个移植 APK，2.4 GB。
>
> 分开的原因：代码要长期维护、不该被版权投诉或体积限制牵连；素材本质是分发，单独存放。

---
# Galgame Watch Port — 小米手环 Vela 视觉小说 → Android / Wear OS 移植

把小米手环（Xiaomi Band 9 Pro / 10 Pro）上以 **Vela JS 应用**（`.rpk`）形式发布的视觉小说，逆向并移植成 **Android / Wear OS 原生应用**（Kotlin + Jetpack Compose）。

本仓库只包含**代码、文档、工具链**。原始游戏素材、RPK 包、APK 均不在此仓库内。

---

## 这是什么

小米手环 9 Pro / 10 Pro 用 Vela 系统（RTOS），部分视觉小说/游戏被移植成 `.rpk` 应用
（本质是 zip：`manifest.json` + `pages/*.js` + `common/` 素材）。

这些 RPK 有几个特点：
- 设计画布 **336×480**（9 Pro / 10 Pro）或 **212×520**（Band 10 标准版）
- 剧本被切成 `common/script/scriptDataN.txt`（每块约 500 页）
- 素材按 `common/{evig,bcgi,cimg}` 三分类（CG / 背景 / 立绘）
- 阅读器（`pages/detail/detail.js`）按块懒加载剧本，读完清旧块 —— 内存只有几十 MB

本项目把这条链路整个搬到了 Android：
**RPK 解包 → 剧本结构化 → 素材规范化 → 打包成资源包 → Compose 渲染**。

并且补齐了 RPK 没有的能力：剧情树（共通线 + 角色线）、分层立绘离线合成、PUA 字体解密渲染、
自定义文字底板、存档/读档/CG 画廊/设置页。

---

## 仓库结构

```
docs/           移植方法论与踩坑记录（先读 PORTING_TEMPLATE.md）
tools/          Python 工具链：解包、格式转换、资源清洗、剧情树推导、审计
android/        Kotlin + Compose 阅读器源码（不含素材）
shots/          运行截图
rpk-analysis/   RPK 格式逆向资料
```

### 核心文档

| 文档 | 内容 |
|---|---|
| [PORTING_TEMPLATE.md](docs/PORTING_TEMPLATE.md) | **总纲**：RPK 解剖、作者的制作工作流、7 种剧本格式、4 类引擎、小屏构图算法 |
| [RPK_INVENTORY.md](docs/RPK_INVENTORY.md) | 160 个 RPK 的清点与作品归并 |
| [RESOURCE_PACK.md](docs/RESOURCE_PACK.md) | 资源包格式（manifest / script-index / characters / routes） |
| [QIANLIAN_ROUTES.md](docs/QIANLIAN_ROUTES.md) | 剧情树路线推导（共通线 + 6 条角色线） |
| [PORTS_IMAGES_FIX.md](docs/PORTS_IMAGES_FIX.md) | 立绘覆盖率从 0% 修到 100% 的四种成因 |
| [WATCH_BATTERY_TEST.md](docs/WATCH_BATTERY_TEST.md) | 手表实测耗电与优化（1%/2min → 5min/1%） |
| [NIGHT_SHIFT_20261113.md](docs/NIGHT_SHIFT_20261113.md) | 21 部批量重构剧情树 + 全量装机记录 |

---

## 技术栈

**Android 端**
- Kotlin 2.x + Jetpack Compose（Wear OS）
- 资源包驱动：`manifest.json` + `script-index.json` + `scripts/chunkN.json` + `characters/backgrounds/cg/routes.json`
- 懒加载剧本（避免一次性解析 8 MB JSON 导致 ANR）
- `Font(assetManager, path)` 加载作品自带字体（解决 PUA 字符加密）
- `windowSwipeToDismiss=false` 写在 **theme** 里才能压住 Wear OS 的右滑退出

**工具链（Python）**
- `zipfile` 解 RPK / XP3（含加密索引：zlib + 二次跳转）
- 7 种剧本格式适配器：JSON 页表、对话数组、KiriKiri 指令流、帧表、VM 指令流、webpack 内嵌 JS 对象、TSV
- 图片：Pillow 缩放/量化/alpha 包围盒分析
- 剧情树：说话人台词占比滑窗 + CG 前缀中位数双证据交叉定界

---

## 移植一部新作品的流水线

```
probe_new_game.py       判断引擎 / 剧本载体 / 立绘形态
        ↓
（引擎对应提取器）      KiriKiri: GARbro / Unity: UnityPy / Ren'Py: rpatool
        ↓
build_*.py              选对应格式适配器 → 生成 pack
        ↓
fix_pack_media.py       洗 bg 字段里错位的 CG/角色/清屏引用
fix_chara_map.py        按说话人重建立绘映射（id = 说话人名）
fix_pack_bg.py          空背景跨块继承
fix_pack_cg.py          剔除 monoloop 这类伪 CG
routes_v5.py            剧情树（共通线 + 角色线）+ 按场景切块
        ↓
audit_apk.py            三类资源 0 断链
        ↓
build_apk.ps1           出 APK（-Suffix 必须带前导点）
```

---

## 已处理的作品类型

| 引擎/格式 | 代表作 | 关键难点 |
|---|---|---|
| KiriKiri XP3 + JSON 页表 | 千恋万花、DRACU、天使☆嚣嚣、缘之空、LimeLight | XP3 加密索引（zlib + 二次跳转），立绘 1901×3260 超高清需按宽 18% 缩放 |
| KiriKiri + 帧表 | 命运石之门 / 0 | **PUA 字体加密**：文本存私有区码位，靠包内 ttf 渲染；views 稀疏时用帧里第 3 项作视图索引 |
| KiriKiri + .ks 指令流 | 魔女的夜宴 | 指令码 2=背景 3=对话 5=CG/立绘；sd 表 292 条只映射到 1 张 body，需从 45 张池按哈希取 |
| Unity | 星空列车与白的旅行 | UnityPy 提 Texture2D；原版 1280×720 / 2560×1440 / 900×1677 三套比例 |
| E-mote 动态立绘 | ATRI | `fgimage.xp3` 里是 `EMF4/1`/`UMF4/1` 模型，非静态图，需运行时截图 |
| 自定义格式 | 猫町夜话（webpack 内嵌 JS）、夏日口袋（VM 指令流） | 写状态机把 JS 对象转 JSON |

---

## 小屏构图（这是最容易做错的一步）

原版 PC 是 1280×720，手表 336×480。**直接截图后整体缩放，人物只剩 35% 屏高**：

| 方案 | 做法 | 人物高度 | 副作用 |
|---|---|---:|---|
| A（错误） | 整幅画面截图后等比缩到 336 宽 | **170 px = 35% 屏高** | 上下各 145 px 黑边，浪费 60% 屏幕 |
| B | 背景拉伸铺满 + 立绘独立 75% | **360 px = 75% 屏高** | 背景变形 |
| C（推荐） | 背景按比例裁切铺满 + 立绘独立 75% | **360 px = 75% 屏高** | 左右各裁约 30% |

**规则：背景和立绘分开处理。立绘永远独立按屏高缩放，绝不跟背景一起缩。**

原版立绘 1901×3260（3.8 MB）→ 移植版 347×946（57 KB）→ 手表显示 120×360。
面积压到 5.3%，体积压到 1/68。

---

## 版权说明

本仓库**不含任何游戏素材、RPK 包、APK**。所有文档中的作品名仅用于说明技术方案。
素材版权归原开发商/发行商所有。移植产物仅供个人在小屏设备上阅读自用。

---

## 演进记录

- 2026-11：从千恋万花起步 → 15 部 → 21 部 → 全部重构剧情树 → 21 部全量装机
- 剧情树从「全部平铺」改为「共通线 + 角色线」，用说话人占比 + CG 前缀双证据定界
- 立绘覆盖率从多处 0% 修到 100%（四种成因：脚本无立绘 ID / 数字索引 / op 名不匹配 / 非 ASCII 文件名乱码）
- 手表实测耗电从 1%/2min 优化到约 5min/1%（亮度 40% + OLED 暗化 15% + 30fps 打字机 + 只在游戏内常亮）
