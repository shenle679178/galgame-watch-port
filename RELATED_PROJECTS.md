# 同批次的其他手表项目（未包含在本仓库）

本仓库只收 galgame 移植这条线。同期还在 TicWatch Pro 5 上做过几个独立工程，
代码不在本仓库，这里只记录它们和本项目的技术交集：

| 项目 | 内容 | 和本项目的关系 |
|---|---|---|
| 离线地图 com.dsh.mapcn | 只用手表自带 GPS 的离线地图；修过「连手机时偷偷用手机定位」的坑 | 同一套 Wear OS 工程习惯、同样的 adb 无线调试流程 |
| 天气 com.dsh.weathercn | 国内天气源 + 手表小组件 | 同上 |
| 表盘 com.dsh.ticface | 表盘工程 | 同上 |

## 共用的技术点（本仓库里都有对应实现）

- **无线 ADB 保活**：	ools/watch_keepalive.ps1 —— 手表息屏会让 ADB 断开，脚本每 90 秒唤醒 + 续期息屏超时 + 掉线重连
- **端口固定**：Magisk 模块 + persist.adb.tcp.port=5555，重启后仍是 5555
- **批量装机**：	ools/install_all.py
- **真机实测**：	ools/test_drive.py（跳章 → 截图 → 控制中心 → 卸载）

## 关于「只用手表 GPS」

离线地图原先混用了 NETWORK_PROVIDER / PASSIVE_PROVIDER，连手机时会拿到手机侧位置，
看起来"定位成功"其实是借了手机的。改成只注册 GPS_PROVIDER + 运行时权限 + 只接受 10 分钟内的
旧 fix，dumpsys location 里就只剩 gps provider 一条。
这个坑和 galgame 项目里的「立绘看起来有其实没加载」属于同一类：**静默回退看起来正常，实际是错的**。
