# LimeLight Lemonade Jam Android 移植

## 批次

这是 9P/10P 宽屏首批新增游戏之一：

- **千恋万花**：已有路线版
- **LimeLight Lemonade Jam**：本批新增

## 数据

- 源 RPK：`D:\dsh\qqyd_rpk\llj.rpk`
- 页面：**68,229**
- 懒加载段：**141**
- 角色：210
- 背景：232
- CG：633
- 选项节点：8 个源 choice

## 路线树

按角色占优页段 + 剧情块划分：

| 路线 | 页范围 | 角色 |
|---|---:|---|
| 共通线 | 1–14999 | 混合 |
| 惠凪线 | 15000–21999 | hz |
| 莉莉子线 | 22000–34999 | llz |
| 那优花线 | 35000–39999 | nyh |
| 美玖线 | 40000–45999 | mj |
| 杏珠线 | 46000–57999 | xz |
| 月望线 | 58000–68229 | yw |

`routes.json` 与 `script-index.json` 一起在资源包里；剧情树按路线标签显示，不再平铺。

## APK

`dist/limelight-android-debug.apk`（36.2 MB）

包名：`com.dsh.galgame.llj`  
可以和千恋万花默认包 `com.dsh.galgame` 同时安装。

```powershell
adb install -r galgame-wear\dist\limelight-android-debug.apk
adb shell monkey -p com.dsh.galgame.llj 1
```

截图：

- `dist/screenshots/limelight_entry.png`
- `dist/screenshots/limelight_routes.png`

## 资源包

`dist/limelight-pack.zip`（13.9 MB）

## 说明

这次验证了“多角色包 -> 生成 routes.json -> APK 路线树”的批处理流程。下一批可继续接天使☆嚣嚣、缘之空、DRACU-RIOT!。
