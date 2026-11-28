# 缘之空 APK（PPSSPP 包）检查结论

## 文件

- URL 下载：`D:\dsh\downloads\yzk_full.apk`
- 大小：1,501,563,475 bytes（1.43 GB）
- SHA256 未与用户原始 URL 对齐，但 ZIP 完整性测试通过
- APK 结构：115 个条目
- 最大条目：`assets/sdcard/Android/obb/psp.yzk/缘之空.iso`
  - 压缩后：1,487,551,215 bytes
  - 解压后：1,720,958,976 bytes

## 这不是普通素材 APK

它是 **PPSSPP 模拟器 APK + 一个 PSP ISO**，不是与 Vela RPK 同源的 Android 资源包。

ISO 解出到：

`D:\dsh\yuankong_psp.iso`

ISO 内容：

| 文件 | 大小 | 说明 |
|---|---:|---|
| `PSP_GAME/SYSDIR/data/gmdata.bin` | 194,186,448 | **2271 张 PNG 直接拼接**，480×272 为主 |
| `PSP_GAME/SYSDIR/data/gmcode.bin` | 6,578,781 | 编译后的脚本/字节码，非 39,597 页 JSON |
| `PSP_GAME/SYSDIR/win32main.exe` | 2,084,929 | Windows/PSP 引擎 |
| `PSP_GAME/SYSDIR/data/A/*.mp3` | 18,174 个 | 语音 |
| `PSP_GAME/SYSDIR/data/sound/*.mp3` | BGM | — |

`gmdata.bin` 的 2271 张 PNG 已 carve 到：

`D:\dsh\psp_png\`

## 为什么补不了 RPK 的缺页/差分

### 1. 立绘不是同一套资源

- RPK `cimg`：411 张 PNG，典型尺寸 `385×562`、`285×622`、`270×567`
- PSP `gmdata`：2271 张 PNG，典型尺寸 `480×272`、`316×296`、`153×259`

对 RPK 的 411 张 cimg 做 SHA256 对比：

**0 张与 PSP PNG 字节完全一致。**

这不是命名不同的问题，而是 **PSP 版立绘/场景分辨率与裁切方式不同**。把 PSP 图直接塞进 RPK 会变成低清、比例不对的混搭。

### 2. 剧本不是 RPK 的 JSON 页

RPK 剧本是 `scriptData*.txt`，共 39,481 页、最大页号 39,597，缺 39385–39500。

PSP 的 `gmcode.bin` 是编译后的字节码，没有可直读的 `"39385"` 页块；头部：

`0b000000 1f777c373537105f145e1e43000000...`

没有 RPK 那种 `{page: {s,t,b,c}}` 的页结构。要把 PSP 剧本对齐到 RPK 的 39,597 页，需要先逆向 PGM/AMTSYS 字节码；现有 ISO 不是可直接合并的“未删减 RPK”。

## 结论

这个 APK 是 **PSP 模拟器封装**，不是同一套 PC/Vela 资源：

- 想补 RPK 的 **156 张原立绘差分**：PSP 图分辨率/裁切不同，不能原样替换。
- 想补 **39385–39500 共 116 页**：PSP 脚本是编译字节码，不是 RPK 页数据。

因此这个 APK **补不了现有 RPK 的原图/原页**。它能提供的是同作品 PSP 版的低清参考素材；如果做“低清替代版”，会改变画风/比例，不等于还原。

## 现有可用版本

当前 Android 端仍以 `galgame-wear/dist/yuankong-android-debug.apk` 为准：

- 39,481 原始页 + 1 条缺口占位
- 259/259 CG
- 156 个缺失立绘用同角色最近表情回退
- 81 个懒加载块、4 个选项

要精确补齐，需要 **PC 版/Android 同源资源包**，或 **未删减的 Vela RPK**；PSP ISO 不是同源。
