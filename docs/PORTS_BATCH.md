# 批量移植记录（2026-11-10 凌晨批次）

从 `qqyd.zip` 的 336×480 宽屏 RPK 里挑出游戏，剥出剧本与素材，重建成 Android pack，再打成独立 APK。

## 一、成果总表

| # | 作品 | 段 | 台词行 | 角色 | 背景 | CG | 路线 | pack |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | DRACU-RIOT! | 138 | 52,787 | 15 | 100 | 222 | **5** | 14.9 MB |
| 2 | 天使☆嚣嚣 re-boot! | 130 | 61,436 | 156 | 120 | 637 | **5** | 20.8 MB |
| 3 | CLANNAD | 203 | 101,488 | 80 | 331 | 385 | 1 | 20.3 MB |
| 4 | 夏日口袋 | 163 | 81,040 | 80 | 0 | 0 | 1 | 27.1 MB |
| 5 | 魔法少女的魔女审判 | 67 | 33,219 | 25 | 0 | 172 | 1 | 10.6 MB |
| 6 | ATRI -My Dear Moments- | 25 | 12,188 | 52 | 38 | 29 | 1 | 5.0 MB |
| 7 | 夏末白夜 | 27 | 13,162 | 13 | 30 | 13 | 1 | 5.6 MB |
| 8 | 海蓝星之梦 | 21 | 10,070 | 17 | 80 | 17 | 1 | 9.0 MB |
| 9 | 飞鸟会长不肯认输 | 19 | 9,247 | 3 | 45 | 558 | 1 | 10.1 MB |
| 10 | 永恒与星辰与日常 | 13 | 6,118 | 0 | 39 | 7 | 1 | 4.2 MB |
| 11 | 我的猫娘恋人 | 6 | 2,565 | 43 | 41 | 43 | 1 | 6.1 MB |
| 12 | 小小的身影，重叠的内心 | 6 | 2,503 | 0 | 25 | 8 | 1 | 2.1 MB |

合计 **406,000+ 行剧本**、**1,860 张背景**、**2,100+ 张 CG**。

## 二、APK 清单

包名规则：`com.dsh.galgame` + suffix，互不覆盖，可同时安装。

| 作品 | APK | 包名 |
|---|---|---|
| DRACU-RIOT! | `dracu-android-debug.apk` | `com.dsh.galgame.dracu` |
| 天使☆嚣嚣 | `tenshi-android-debug.apk` | `com.dsh.galgame.tenshi` |
| ATRI | `atri-android-debug.apk` | `com.dsh.galgame.atri` |
| CLANNAD | `clannad-android-debug.apk` | `com.dsh.galgame.clannad` |
| 夏日口袋 | `summer-android-debug.apk` | `com.dsh.galgame.summer` |
| 魔女审判 | `manosaba-android-debug.apk` | `com.dsh.galgame.manosaba` |
| 飞鸟会长 | `asunabi-android-debug.apk` | `com.dsh.galgame.asunabi` |
| 我的猫娘恋人 | `mycatgirl-android-debug.apk` | `com.dsh.galgame.mycatgirl` |
| 夏末白夜 | `whitenight-android-debug.apk` | `com.dsh.galgame.whitenight` |
| 海蓝星之梦 | `blueplanet-android-debug.apk` | `com.dsh.galgame.blueplanet` |
| 永恒与星辰 | `eternity-android-debug.apk` | `com.dsh.galgame.eternity` |
| 小小身影 | `tinyshadows-android-debug.apk` | `com.dsh.galgame.tinyshadows` |
| 缘之空（路线版） | `yuankong-route-android-debug.apk` | `com.dsh.galgame.yuankong` |
| 千恋万花 | `qianlian-route-android-debug.apk` | `com.dsh.galgame` |
| LimeLight | `limelight-android-debug.apk` | `com.dsh.galgame.llj` |

安装：

```powershell
adb connect 192.168.3.12:5555
adb install -r galgame-wear\dist\<名字>-android-debug.apk
```

## 三、三种剧本格式（这次新写的解析器）

同一批 RPK 里其实有三种完全不同的数据组织方式：

### 1. `scriptData*.txt`（JSON 页表）
```
{"1": {"t": "台词", "b": "背景", "cg": "x.jpg", "c": "立绘", "s": "说话人",
       "co": true, "c1": "选项", "c1t": 目标页}}
```
适用：DRACU-RIOT!、天使☆嚣嚣、千恋万花、缘之空、LimeLight
解析器：`_tools/build_pack.py`

### 2. `story/<章>/<段>.txt`（指令流）
```
[{"op":"background","image":"bg051f"}, {"op":"bodies","images":["cgms21"]},
 {"op":"text","speaker":"朋也","text":"「…？」"}]
```
适用：CLANNAD、夏日口袋、魔女审判（后者包一层 `{"format":2,"ops":[...]}`）
解析器：`_tools/build_pack_story.py`

### 3. `story/chunk-XXX.txt`（TSV / JSON 混排）
```
s	说话人	台词
b	背景名
g	cg02
p	角色	槽位	表情
```
适用：我的猫娘恋人、夏末白夜、海蓝星之梦、小小身影、永恒与星辰
（其中小小身影/永恒与星辰是同一格式的 JSON 变体）
解析器：`_tools/build_pack_tsv.py`

## 四、路线推导：从手工判线到全自动

`_tools/derive_routes4.py`（黑盒版）用两条独立证据：
- **角色立绘占比**（500 页分箱，阈值 0.22）→ 定共通线在哪里结束
- **专属 CG 中位数**（`ev1`/`ev2`… 的中位页）→ 相邻中点即边界

在千恋万花上复现 6 条线，与人工判定误差 < 2200 页；在 DRACU-RIOT 上出 5 条（エリナ/ニコラ/莉音/美羽/梓），在天使☆嚣嚣上出 5 条。

`_tools/derive_routes5.py`（speaker 版）给"立绘字段是差分 ID、CG 字段全空"的游戏用。缘之空就是这种：

```
悠   22211222222231121222   男主，全程
穹   01121100000000000000   2000-12000
奈绪  00000123200000000000   10000-18000
瑛   00000000022321000000   18000-28000
一叶  00000000000001121000   26000-34000
初佳  0000000000000000000122132122113  33500-39500
```

推出来的缘之空路线：

| 路线 | 页段 |
|---|---|
| 穹线 | 6001–8500 |
| 奈绪线 | 10501–16500 |
| 瑛线 | 18001–25000 |
| 一叶线 | 26501–33500 |
| 初佳线 | 33501–39482 |

之前那版只有一条"瑛线 2501-39482"（算法退化），这次 5 条全部拆出来了。

## 五、已知限制

| 作品 | 问题 | 影响 |
|---|---|---|
| 夏日口袋 | 背景/CG 文件名不符合 `bg*`/`ev*` 规则，识别为 0 | 纯文字阅读正常，没有背景图 |
| 魔女审判 | 同上（背景在 `common/img/...` 另一套命名） | 同上 |
| 小小身影 / 永恒与星辰 | JSON 变体的立绘字段 `cs[].k` 映射不到图片 | 无立绘，文字与背景正常 |
| 命运石之门 / 0 | `story/*/*.txt` 是 `{"frames":[[...]]}` 帧表，台词另存 | 未移植 |
| 飞鸟会长 / 魔女夜宴 / 完蛋 | 自定义脚本格式未逆向 | 飞鸟已移植（19 段），其余未做 |

## 六、构建注意事项

- `build_apk.ps1` 每次构建前必须清 `app/build/intermediates/compressed_assets`，否则上次残留会锁住 `.jar` 导致 `FileSystemException`
- 必须 `--no-daemon`：daemon 在连续构建时会死锁（实测卡 50 分钟无输出）
- 脚本里不能写中文注释（PowerShell 5.1 按 ANSI 读 UTF-8 无 BOM，中文会把字符串解析断掉，导致变量全空）
- 单部构建耗时 1.4–3.5 分钟
