# 离线地图 GPS 修复

## 旧版的问题

旧版 `MapActivity.startGps()` 同时用了：

```java
LocationManager.GPS_PROVIDER
LocationManager.NETWORK_PROVIDER
LocationManager.PASSIVE_PROVIDER
```

而且先遍历 `getLastKnownLocation()`：

- 手表连手机时，`NETWORK_PROVIDER` / `PASSIVE_PROVIDER` 可能返回手机侧的位置
- 离线后没有 GPS fix，就停在这个旧位置
- 没有检查定位总开关 / GPS provider 是否开启
- 权限被拒绝后 `onRequestPermissionsResult()` 仍然直接启 GPS，界面没有明确的授权入口

所以当时“测试成功”很可能是拿到了手机的网络定位，不是手表自己的 GPS。

## 新版本

文件：`maps-cn/app/src/main/java/com/dsh/mapcn/MapActivity.java`

### 1. 只用手表 GPS

```java
LocationManager.GPS_PROVIDER
```

不再使用 `NETWORK_PROVIDER` / `PASSIVE_PROVIDER`，避免离线时读取手机位置。

### 2. 明确请求运行时权限

- `ACCESS_FINE_LOCATION`
- `ACCESS_COARSE_LOCATION`

未授权时底部状态栏显示：

```text
需要 GPS 权限，点击授权
```

点击会重新请求；拒绝后点击进入应用设置页。

Manifest 也补了：

```xml
<uses-feature android:name="android.hardware.location.gps" android:required="false" />
```

### 3. 检查定位总开关和 GPS provider

- `LocationManager.isLocationEnabled()`
- `LocationManager.hasProvider(GPS_PROVIDER)`
- `LocationManager.isProviderEnabled(GPS_PROVIDER)`

对应提示：

```text
定位总开关关闭，点击打开
GPS 已关闭，点击打开
本机没有 GPS 硬件
```

点击打开 `Settings.ACTION_LOCATION_SOURCE_SETTINGS`。

### 4. 生命周期

- `onResume()`：有权限就重新 `requestLocationUpdates`
- `onPause()`：`removeUpdates` 停止 GPS，省电
- `onDestroy()`：注销 listener

### 5. 定位更新

```java
lm.requestLocationUpdates(
    LocationManager.GPS_PROVIDER,
    1000L,
    0f,
    gpsListener,
    Looper.getMainLooper()
);
```

只接受 10 分钟内的 GPS `getLastKnownLocation`，并且继续等待新的 GPS fix。

## APK

`maps-cn/dist/maps-cn-gps.apk`（0.8 MB）

安装：

```powershell
adb connect 192.168.3.12:5555
adb install -r maps-cn\dist\maps-cn-gps.apk
```

安装后首次打开会在手表上弹出定位权限；允许“精确位置”。

如果系统没有弹窗，可手动授权：

```powershell
adb shell pm grant com.dsh.mapcn android.permission.ACCESS_FINE_LOCATION
adb shell pm grant com.dsh.mapcn android.permission.ACCESS_COARSE_LOCATION
adb shell appops set com.dsh.mapcn android:fine_location allow
```

## 测试方法

1. 手表开 WiFi 安装 APK，装完关 WiFi、断开手机。
2. 到室外空旷处打开离线地图。
3. 状态栏应从“正在搜索 GPS 卫星…”变成 `±Xm`。
4. 地图中心应移动到手表实际位置，而不是手机位置。
5. 如果提示“定位总开关关闭”或“GPS 已关闭”，点状态栏进入系统定位设置，打开“使用位置/GPS”。

## 手表实测

已安装到 TicWatch Pro 5，并实测：

- 首次启动弹出“要允许离线地图获取此设备的位置信息吗？”
- 选择“使用确切位置”后授权 `ACCESS_FINE_LOCATION`
- `dumpsys location` 中 `com.dsh.mapcn` 只注册了：

```text
gps provider: Request[@+1s0ms, HIGH_ACCURACY]
```

没有注册 `network provider`。
- 地图状态从“正在搜索 GPS 卫星…”变成 **±14m**，定位点落在柳州实际位置。

也就是说，离线时使用的是手表自己的 GNSS，不再依赖手机/网络定位。

注意：室内靠窗也可能拿到 fix；室外开阔处会更快。WiFi 开着只是为了 ADB，App 本身只用 GPS。
