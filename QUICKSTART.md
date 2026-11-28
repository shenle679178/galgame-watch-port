# 快速开始

## 环境

- Python 3.12（Pillow、numpy）
- Kotlin + Compose（Android 工程在 ndroid/）
- Java 17 + Android SDK 35 + Gradle 8.13

## 只看文档

读 [docs/PORTING_TEMPLATE.md](docs/PORTING_TEMPLATE.md) 和 [rpk-analysis/RPK_FORMAT.md](rpk-analysis/RPK_FORMAT.md)。

## 把一部 RPK 转成 Android 资源包

`ash
# 1. 判断格式
python tools/probe_new_game.py /path/to/game.rpk

# 2. 解包（RPK 就是 zip）
unzip game.rpk -d game_src

# 3. 选对应格式的转换器
python tools/build_pack.py        game_src out_pack   # JSON 页表
python tools/build_pack_story.py  game_src out_pack   # 对话数组
python tools/build_pack_tsv.py    game_src out_pack   # TSV
python tools/majyo_build.py                           # KiriKiri 指令流
python tools/steins_build.py steins                   # 帧表

# 4. 清洗
python tools/fix_pack_media.py out_pack
python tools/fix_chara_map.py  out_pack rules.json
python tools/fix_pack_bg.py    out_pack
python tools/fix_pack_cg.py    out_pack

# 5. 剧情树
python tools/routes_v5.py <pack名>

# 6. 审计 + 构建
python tools/audit_apk.py out_pack
powershell -File tools/build_apk.ps1 -Pack out_pack -Suffix .xxx -OutName game.apk
`

**注意**：-Suffix 必须带前导点（.atri），否则会装成 com.dsh.galgameatri 而覆盖不到旧包。

## 打包进 Android 工程

资源包结构见 [docs/RESOURCE_PACK.md](docs/RESOURCE_PACK.md)，放进 pp/src/main/assets/resource-pack/，
pplicationId = "com.dsh.galgame" + suffix。
