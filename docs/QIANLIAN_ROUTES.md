# 千恋＊万花 Android：剧情树路线修正

## 问题

之前的 `StoryScreen` 把 137 个 `chunkN` 全部平铺在一个列表里，只按段号排序。千恋万花是共通线 → 多名角色线的结构，平铺后无法判断当前段属于哪条线。

## 修正

剧情树现在先按路线分组，再显示该路线的段落：

```text
共通线 → 芳乃线 / 茉子线 / 丛雨线 / 蕾娜线 / 小春线 / 芦花线
```

界面顶部是横向滚动的路线标签，下面是该路线内的段列表和页范围。点击段落仍然按 `chunkN` 跳转。

## 路线边界

| 路线 | 页范围 | CG 前缀 | 依据 |
|---|---:|---|---|
| 共通线 | 1–10000 | — | 前 1 万页无角色专属 H CG，角色混合 |
| 芳乃线 | 10001–19000 | `ev1xx` | `ev111`–`ev118` 全部在 15490–18992，角色 `fn` 占主导 |
| 茉子线 | 19001–28000 | `ev2xx` | `ev211`–`ev218` 在 24190–28128，角色 `mz` 占主导 |
| 丛雨线 | 28001–39000 | `ev3xx` | `ev311`–`ev318` 在 31994–38610，角色 `cy` 占主导 |
| 蕾娜线 | 39001–49000 | `ev4xx` | `ev411`–`ev418` 在 44562–48621，角色 `ln` 占主导 |
| 小春线 | 49001–53924 | `ev5xx` | `ev502`–`ev508` 在 52297–53924，角色 `xc` 占主导 |
| 芦花线 | 53925–55901 | `ev6xx` | `ev603`–`ev608` 在 54453–55900，角色 `lh` 占主导 |

路由数据文件：`D:\dsh\qianlian-pack\routes.json`，随资源包一起打包到 APK。

## 实现文件

- `app/src/main/java/com/dsh/galgame/Model.kt`
  - 新增 `RouteInfo`
  - `ResourcePack.routes`
  - `PackLoader` 读取 `resource-pack/routes.json`
- `app/src/main/java/com/dsh/galgame/App.kt`
  - `StoryScreen` 路线标签 + 按 `nodeIds` 过滤
  - 显示路线页范围和 CG 前缀

## APK

`dist/qianlian-route-android-debug.apk`（39.2 MB）

截图：

- `dist/screenshots/qianlian_route_common.png`
- `dist/screenshots/qianlian_route_fn.png`

## 其他多角色包

同一套 `routes.json` 结构可以直接复用到其他多角色 RPK：

```json
{
  "common": {"id":"common","label":"共通线","startPage":1,"endPage":10000,"nodeIds":["chunk1"]},
  "routes": [
    {"id":"fn","label":"芳乃线","startPage":10001,"endPage":19000,"character":"fn","cgPrefix":"ev1","nodeIds":["chunk25","chunk26"]}
  ]
}
```

后续每个 RPK 移植时，按页范围/角色 ID/CG 前缀生成一份 `routes.json` 即可；剧情树不需要再改代码。
