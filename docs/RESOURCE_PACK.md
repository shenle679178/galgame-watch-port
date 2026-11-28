# 资源包规范（Resource Pack）

换 Galgame 只替换 `app/src/main/assets/resource-pack/`，不改 Kotlin。所有路径相对资源包根目录；图片放在 `images/` 下。

## 1. 目录

```
resource-pack/
  manifest.json
  characters.json
  backgrounds.json
  cg.json
  script.json
  saves.json
  images/
    bg/      背景
    chara/   立绘
    cg/      CG
```

## 2. manifest.json

```json
{
  "title": "标题",
  "subtitle": "副标题",
  "version": "1.0.0",
  "startNode": "start",
  "theme": {
    "background": "#070B14", "surface": "#141C30", "surfaceAlt": "#1D2742",
    "accent": "#E8C37A", "text": "#F4F7FF", "muted": "#93A0C0",
    "danger": "#E07A7A", "cornerDp": 16
  },
  "typography": {
    "textSp": 17, "speakerSp": 15, "minTextSp": 14,
    "maxTextSp": 20, "lineHeight": 1.35
  },
  "entry": {"buttons": [
    {"id": "start", "label": "开始游戏", "icon": "▶", "action": "start"},
    {"id": "save",  "label": "存档",   "icon": "▣", "action": "save"},
    {"id": "cg",    "label": "CG",     "icon": "◈", "action": "cg"},
    {"id": "story", "label": "剧情",   "icon": "⌘", "action": "story"}
  ]},
  "save": {"slots": 6, "thumbnail": true},
  "gestures": {
    "tap": "nextPage", "longPress": "clearText",
    "swipeLeft": "prevPage", "swipeRight": "none",
    "swipeUp": "menu", "swipeDown": "menu"
  }
}
```

- 入口按钮：数量/顺序/文字/图标/动作全部来自 `buttons`；未知 `action` 会提示。
- `textSp` 最终被限制在 `10..20`，字体不会超过 20sp。
- 手势动作：`nextPage`、`prevPage`、`clearText`、`menu`、`none`；`none` 显式无效果。
- `startNode` 找不到时回退到第一个节点。

## 3. characters.json

```json
{"characters": [
  {"id": "noir", "name": "诺瓦", "image": "images/chara/noir.png",
   "anchorX": 0.5, "anchorY": 1.0, "scale": 1.0}
]}
```

- `id`：剧本 `line.chara` 引用。
- `image`：立绘路径，支持 png/webp。
- `anchorX/anchorY`、`scale` 预留给引擎定位；当前 Demo 使用居中底部。

## 4. backgrounds.json

```json
{"backgrounds": [
  {"id": "bg040c", "image": "images/bg/bg040c.webp", "title": "列车内"}
]}
```

- `id` 被 `node.bg` / `line.bg` 引用。

## 5. cg.json

```json
{"cg": [
  {"id": "cg01", "image": "images/cg/cg01.webp", "order": 1, "title": "星夜列车"}
]}
```

- 列表按 `order` 排序；CG 页面左右切换、清屏、捏合缩放、左滑退出。

## 6. script.json

```json
{
  "start": "start",
  "nodes": [
    {
      "id": "start",
      "title": "序章 · 星夜列车",
      "bg": "bg035a",
      "lines": [
        {"speaker": "诺瓦", "text": "台词", "chara": "noir",
         "bg": "bg040c", "cg": "cg01", "voice": "noi0001"}
      ],
      "next": "choice"
    },
    {
      "id": "choice",
      "title": "选择",
      "bg": "bg040c",
      "lines": [{"speaker": "", "text": "要现在上车吗？"}],
      "choices": [
        {"text": "上车", "next": "routeA"},
        {"text": "看看", "next": "routeB"}
      ]
    }
  ]
}
```

- `node.bg` 是默认背景；`line.bg` 覆盖。
- `line.cg` 非空时显示 CG，隐藏立绘。
- `line.chara` 为空时隐藏立绘；切换角色/表情只需换 ID。
- `next` 指向下一节点；`choices` 在节点最后一句后弹出。
- `voice` 仅记录文件名，当前不播放音频。

## 7. saves.json

```json
{
  "slots": 6,
  "fields": [
    {"key": "time", "label": "时间", "enabled": true},
    {"key": "nodeTitle", "label": "剧情节点", "enabled": true},
    {"key": "thumbnail", "label": "缩略图", "enabled": true}
  ],
  "thumbnail": true,
  "autoSave": false
}
```

- `slots` 槽位数；`fields` 控制存档页显示字段（`time`/`nodeTitle`/`thumbnail`）。
- 存档写入本地 `SharedPreferences`；缩略图当前用背景图路径。
- 预留 `autoSave`，当前未启用。

## 8. 替换步骤

1. 删除或备份 `app/src/main/assets/resource-pack/`。
2. 放入新游戏的 `manifest.json`、`characters.json`、`backgrounds.json`、`cg.json`、`script.json`、`saves.json`、`images/`。
3. 保证 `script.json` 中 `bg/chara/cg` 的 ID 在对应 JSON 中存在。
4. `gradle assembleDebug` 重新打包；不需要改 Kotlin。

## 9. 圆形安全区

- 目标 466×466，逻辑约 233dp 半径；当前 UI 使用 227dp 模拟器验证。
- 底部文字面板宽 78%、底边距 48dp，保证 2–3 行文字落在圆内。
- 顶栏徽章/菜单在顶部中心，返回键在左侧中部，避免圆形四角裁切。
