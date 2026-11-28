# TicWatch Pro 5 部署记录：新游戏 + 返回逻辑 + ADB 5555

## 1. 旧游戏已删除

在手表上执行：

```text
adb uninstall com.dsh.galgame
adb uninstall com.dsh.galgame.llj
```

结果：

```text
Success
Success
```

## 2. 新游戏已安装

- `com.dsh.galgame`：千恋万花 route 版
- `com.dsh.galgame.llj`：LimeLight Lemonade Jam route 版

安装时间：2026-11-08 16:18

## 3. 返回逻辑实测

### 千恋万花

1. 启动 → 主页面
2. 点“开始游戏”进入章节
3. 按 Android 返回键
4. 回到主页面（截图 `post_back.png`）
5. 主页面再按返回 → 退出到手表桌面/设置

### LimeLight

同样流程：

1. 启动 → 主页面
2. 进入章节
3. 返回 → 主页面（截图 `back_llj.png`）
4. 主页面再返回 → 退出软件

重启手表后再测千恋万花，返回逻辑仍然正常。

## 4. ADB 固定到 5555

### 当前设置

```text
service.adb.tcp.port = 5555
persist.adb.tcp.port = 5555
```

### Magisk 模块

模块目录：

```text
/data/adb/modules/adb5555
```

`service.sh`：

```sh
#!/system/bin/sh
resetprop service.adb.tcp.port 5555 2>/dev/null
setprop service.adb.tcp.port 5555 2>/dev/null
stop adbd 2>/dev/null
start adbd 2>/dev/null
```

### 重启验证

重启手表后：

```text
adb mdns services
adb-C102X37190329  _adb._tcp  192.168.3.12:5555
```

连接：

```bash
adb connect 192.168.3.12:5555
```

已验证 `adb devices` 显示：

```text
192.168.3.12:5555  device  product:dace  model:TicWatch_Pro_5
```

### 注意

- 5555 是 legacy ADB TCP 端口；无线调试的 TLS 随机端口仍会存在（本次是 46401），但日常调试直接用 5555。
- 关 WiFi 后任何 ADB 都连不上；需要调试时先在手表上开 WiFi，再连 5555。
- 不要把“无线调试”关闭后长期不连；Magisk 模块只负责 adbd 端口，WiFi 仍需开启。

## 5. 当前状态

- 手表电量：约 81%
- 未插电
- 两款新游戏已安装
- 返回逻辑已实测
- 5555 重启后仍可用
