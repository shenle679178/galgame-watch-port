# 千恋＊万花 · 小米手环移植版 → Android 小屏

## 1. 结论

`千恋万花.rpk` 是 **Xiaomi Vela 手表 JS 应用**（非 APK），目标 **336×480 竖屏**。已在 PC 上跑通官方 Vela 模拟器，并把完整素材 + 55,901 页剧本移植到 Android 小屏 APK。

- APK：`dist/qianlian-android-debug.apk`（39.2 MB，debug）
- 完整剧本：**137 个懒加载分块 / 55,901 页 / 44 个选项节点**
- 立绘 140、背景 98、CG 570
- 实测：WearOS51 454×454 圆屏

## 2. 原版排版（源码 detail.ux）

| 层 | 规格 |
|---|---|
| 页面 | 336×480，白底，overflow hidden |
| 背景 | 全屏 `object-fit:cover` |
| 立绘 | 容器 336×480 居中；`height:100%; top:60px` |
| 渐变 | `board.png` 336×480 RGBA 渐变，alpha 0–255 |
| 角色名 | `top:290px; left:30px; 24px` 白色 |
| 正文 | `top:330px; left/right:15px; bottom:0`，默认 22px |
| 已读色 | `#d495d4` |
| 选项 | 宽 260px、30px、半透明黑底、圆角 10px |
| 控制中心 | 白色 86% 全屏、35px 菜单、米黄底 |

立绘缩放：`z=1 scale(.6) translate(50,45)`；`z=2 scale(1.2) translate(-20,15)`；其他 `scale(1) translate(0,40)`。

## 3. 操作（源码实际逻辑）

- 点击：下一页 / 先补完打字
- 右滑：上一页
- 下滑：控制中心
- 上滑：收起控制中心
- 长按：隐藏文本/渐变，点击恢复
- 控制中心：返回 / 保存 / 加载 / 快速存档 / 快速读档 / 返回主页 / 设置 / 流程图 / 自动播放 / 快进 / 快退

## 4. 素材与数据

| 内容 | 数量 | 位置 |
|---|---:|---|
| 立绘 | 140 PNG | `D:\dsh\qianlian-pack\images\chara` |
| 背景 | 98 JPG | `images\bg` |
| CG | 570 | `images\cg` |
| 剧本 | 55,901 页 / 112 源块 | `scripts\chunkN.json` + `script-index.json` |
| 角色名映射 | 140 | `character-speakers.json` |
| 标题/渐变/logo | — | `images\ui` |

角色：`lh`=芦花、`cy`=丛雨、`fn`=芳乃、`mz`=茉子、`ln`=蕾娜、`aq`=安晴、`bnm`=比奈实、`xc`=小春、`xsl`=玄十郎、`mjy`=美津叶、`ltl`=廉太郎。

压缩包：

- `dist/qianlian-pack.zip`（13.2 MB）
- `dist/qianlian-characters.zip`（3.4 MB）
- 原始源码：`D:\dsh\qianlian-src\qlwh-mibandported-main\`

## 5. Android 实现

### 启动/数据层

- `PackLoader` 只读 `script-index.json`（17 KB，137 节点元数据），不再一次解析 8 MB 全剧本。
- `ScriptStore` 按节点懒加载 `assets/resource-pack/scripts/chunkN.json`，LRU 缓存 4 块；启动/跨块不再 ANR。
- 选项目标用 `chunkN#line` 表示；生成器已把 44 个 `co` 选项从全局页号映射到分块坐标。

### 画面

- 全屏背景 → 全屏立绘（按 `z` 缩放）→ `board.png` 渐变（FillBounds）→ 底部文字。
- 字号取设置（默认 22px 映射到 15sp），白色/已读紫色，粗体可配。
- 文字 3 行分页 + 打字机；点击先补完本页，再翻页。
- 圆形屏安全区：左右 26dp、底部 44dp。

### 功能

- 入口：标题图 + 开始游戏 / 从上次开始 / 读取存档 / 更多。
- 更多：CG 鉴赏 / 剧情树 / 设置。
- 控制中心：白底 86%，保存/加载/快速存档/快速读档/主页/设置/流程图/自动/快进/快退。
- 设置：文本速度 5–40ms、字号 16–40px、自动速度 500–3000ms、屏幕常亮、粗体、仅跳过已读、未读/已读颜色。
- 存档：5 个常规槽 + 1 个快速槽（index 31）；节点/行号/缩略图。
- CG：570 张左右切换、清屏、捏合缩放、左滑退出。
- 剧情树：137 段，句数/已读状态，点击跳转。

## 6. 当前边界

1. 控制中心/设置是 Compose 重绘，不是 Vela 的逐像素复刻；位置/字号按圆屏安全区调整。
2. 流程图是 137 段列表，不是原版 `lct` 的图形路线图。
3. CG 鉴赏是单张全屏浏览，不是原版画廊网格；全部 570 张可看。
4. 存档为 5 常规槽，未实现原版“动态添加至 100 槽”。
5. “仅跳过已读”开关已存设置，快进逻辑仍会前进；未做按页读状态拦截。
6. 原 RPK 无音频文件，语音/BGM 未接入。
7. 454×454 圆屏适配；若上 336×480 方形手环屏，可把 15sp/安全区收紧到原版 22px 比例。

## 7. 模拟器复现

```powershell
# 启动 336x480 VVD
D:\dsh\node\node.exe C:\Users\1\Documents\qianlian\start_vvd.js
# 安装 RPK
adb -s emulator-5554 push "C:\Users\1\Downloads\千恋万花.rpk" /data/app/qlwh.xbpro.rpk
adb -s emulator-5554 shell pm install /data/app/qlwh.xbpro.rpk
adb -s emulator-5554 shell am start qlwh.xbpro
# Vela 没有 input/screencap，用 gRPC
node grpc_shot.js out.png
node grpc_mouse.js 168 400
```

AIoT-IDE：`D:\dsh\AIoT-IDE\AIoT IDE.exe`；启动前清空 `ELECTRON_RUN_AS_NODE`，否则走 Node 模式退出。
