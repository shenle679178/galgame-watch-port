package com.dsh.mapcn;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.TextView;

import org.osmdroid.config.Configuration;
import org.osmdroid.tileprovider.MapTileProviderArray;
import org.osmdroid.tileprovider.modules.IArchiveFile;
import org.osmdroid.tileprovider.modules.MBTilesFileArchive;
import org.osmdroid.tileprovider.modules.MapTileFileArchiveProvider;
import org.osmdroid.tileprovider.modules.MapTileModuleProviderBase;
import org.osmdroid.tileprovider.tilesource.BitmapTileSourceBase;
import org.osmdroid.tileprovider.util.SimpleRegisterReceiver;
import org.osmdroid.util.GeoPoint;
import org.osmdroid.views.MapView;
import org.osmdroid.views.overlay.Marker;

import java.io.File;
import java.util.Locale;

public class MapActivity extends Activity implements SensorEventListener {

    private static final String TAG = "MapCN";
    private static final String DB_NAME = "liuzhou.mbtiles";
    private static final double DEF_LAT = 24.3264;
    private static final double DEF_LON = 109.4281;
    private static final int ZMIN = 8, ZMAX = 17;

    private final Handler ui = new Handler(Looper.getMainLooper());

    private MapView map;
    private TextView info;
    private Marker me;
    private MBTilesFileArchive archive;
    private Location lastLoc;

    private CompassView compass;
    private SensorManager sm;
    private float azimuth = 0f;
    private boolean hasCompass = false;
    private boolean gpsRegistered = false;

    private final LocationListener gpsListener = new LocationListener() {
        @Override
        public void onLocationChanged(Location location) {
            applyLocation(location);
        }

        @Override
        public void onProviderEnabled(String provider) {
            if (LocationManager.GPS_PROVIDER.equals(provider)) startGps();
        }

        @Override
        public void onProviderDisabled(String provider) {
            if (LocationManager.GPS_PROVIDER.equals(provider)) {
                if (info != null) info.setText("GPS 已关闭，点击打开");
            }
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        Configuration.getInstance().load(this, getPreferences(MODE_PRIVATE));
        Configuration.getInstance().setUserAgentValue("com.dsh.mapcn");
        Configuration.getInstance().setOsmdroidBasePath(new File(getCacheDir(), "osmdroid"));
        Configuration.getInstance().setOsmdroidTileCache(new File(getCacheDir(), "tiles"));

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);

        File dbf = findDb();
        if (dbf == null) {
            root.addView(errorView("找不到 " + DB_NAME));
            setContentView(root);
            return;
        }

        try {
            archive = MBTilesFileArchive.getDatabaseFileArchive(dbf);
            archive.setIgnoreTileSource(true);
        } catch (Throwable t) {
            root.addView(errorView("打开 MBTiles 失败:\n" + t));
            setContentView(root);
            return;
        }

        BitmapTileSourceBase src = new BitmapTileSourceBase("MBTiles", ZMIN, ZMAX, 256, ".png") {
        };

        IArchiveFile[] archives = new IArchiveFile[]{archive};
        MapTileProviderArray provider = new MapTileProviderArray(src, null,
                new MapTileModuleProviderBase[]{
                        new MapTileFileArchiveProvider(new SimpleRegisterReceiver(this), src, archives)
                });

        map = new MapView(this, provider);
        map.setUseDataConnection(false);
        map.setMultiTouchControls(true);
        map.setBuiltInZoomControls(false);
        map.setTilesScaledToDpi(true);
        map.getController().setZoom(15.0);
        double[] c = Geo.wgs2gcj(DEF_LAT, DEF_LON);
        map.getController().setCenter(new GeoPoint(c[0], c[1]));

        root.addView(map, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        me = new Marker(map);
        me.setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_CENTER);
        me.setTitle("我");
        me.setIcon(getResources().getDrawable(android.R.drawable.presence_online, null));
        map.getOverlays().add(me);

        // 底部信息条
        info = new TextView(this);
        info.setTextColor(Color.WHITE);
        info.setTextSize(9);
        info.setBackgroundColor(Color.parseColor("#99000000"));
        info.setPadding(dp(7), dp(3), dp(7), dp(3));
        info.setText("准备定位…");
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        lp.bottomMargin = dp(44);
        root.addView(info, lp);
        info.setClickable(true);
        info.setOnClickListener(v -> onLocationBoxClick());

        // 单击地图 = 回到我的位置（MapEventsOverlay 才能拿到单击）
        map.getOverlays().add(new org.osmdroid.views.overlay.MapEventsOverlay(
                new org.osmdroid.events.MapEventsReceiver() {
                    @Override
                    public boolean singleTapConfirmedHelper(GeoPoint p) {
                        goToMe();
                        return true;
                    }

                    @Override
                    public boolean longPressHelper(GeoPoint p) {
                        return false;
                    }
                }));

        // 指南针（右上）
        compass = new CompassView(this);
        FrameLayout.LayoutParams lp3 = new FrameLayout.LayoutParams(dp(36), dp(36));
        lp3.gravity = Gravity.TOP | Gravity.END;
        lp3.topMargin = dp(24);
        lp3.rightMargin = dp(28);
        root.addView(compass, lp3);

        setContentView(root);

        // 传感器
        sm = (SensorManager) getSystemService(SENSOR_SERVICE);
        if (sm != null) {
            Sensor rot = sm.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR);
            if (rot != null) {
                sm.registerListener(this, rot, SensorManager.SENSOR_DELAY_UI);
                hasCompass = true;
            } else {
                Sensor mag = sm.getDefaultSensor(Sensor.TYPE_MAGNETIC_FIELD);
                if (mag != null) {
                    sm.registerListener(this, mag, SensorManager.SENSOR_DELAY_UI);
                    hasCompass = true;
                }
            }
        }

        ensureLocation();
    }

    private boolean hasFineLocation() {
        return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    private void ensureLocation() {
        if (hasFineLocation()) {
            startGps();
            return;
        }
        if (info != null) info.setText("需要 GPS 权限，点击授权");
        requestPermissions(new String[]{
                Manifest.permission.ACCESS_FINE_LOCATION,
                Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
    }

    private void onLocationBoxClick() {
        if (!hasFineLocation()) {
            requestPermissions(new String[]{
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
            return;
        }
        LocationManager lm = (LocationManager) getSystemService(LOCATION_SERVICE);
        if (lm != null && (!lm.isLocationEnabled() || !lm.isProviderEnabled(LocationManager.GPS_PROVIDER))) {
            startActivity(new Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS));
            return;
        }
        startGps();
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    /** 表冠旋转 = 缩放 */
    @Override
    public boolean dispatchGenericMotionEvent(MotionEvent ev) {
        if (map != null && ev.getActionMasked() == MotionEvent.ACTION_SCROLL) {
            float d = ev.getAxisValue(MotionEvent.AXIS_SCROLL);
            if (d == 0f) d = ev.getAxisValue(MotionEvent.AXIS_RELATIVE_Y);
            if (d != 0f) {
                double z = map.getZoomLevelDouble() + (d > 0 ? 0.5 : -0.5);
                z = Math.max(ZMIN, Math.min(ZMAX, z));
                map.getController().setZoom(z);
                refreshInfo();
                return true;
            }
        }
        return super.dispatchGenericMotionEvent(ev);
    }

    // ---------------- 传感器 ----------------

    @Override
    public void onSensorChanged(SensorEvent e) {
        if (e.sensor.getType() == Sensor.TYPE_ROTATION_VECTOR) {
            float[] r = new float[9];
            SensorManager.getRotationMatrixFromVector(r, e.values);
            float[] o = new float[3];
            SensorManager.getOrientation(r, o);
            azimuth = (float) ((Math.toDegrees(o[0]) + 360) % 360);
        } else if (e.sensor.getType() == Sensor.TYPE_MAGNETIC_FIELD) {
            float x = e.values[0], y = e.values[1];
            azimuth = (float) ((Math.toDegrees(Math.atan2(y, x)) + 360) % 360);
        } else {
            return;
        }
        if (compass != null) compass.setAzimuth(azimuth);
        refreshInfo();
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) {
    }

    // ---------------- 地图 ----------------

    private File findDb() {
        File[] cands = {
                new File(getExternalFilesDir(null), DB_NAME),
                new File("/sdcard/" + DB_NAME),
                new File(getFilesDir(), DB_NAME)
        };
        for (File f : cands) if (f != null && f.exists()) return f;
        return null;
    }

    private View errorView(String msg) {
        TextView tv = new TextView(this);
        tv.setText(msg);
        tv.setTextColor(Color.parseColor("#FF7043"));
        tv.setTextSize(10);
        tv.setGravity(Gravity.CENTER);
        tv.setPadding(dp(20), dp(20), dp(20), dp(20));
        return tv;
    }

    private void goToMe() {
        if (map == null) return;
        double[] g = lastLoc != null
                ? Geo.wgs2gcj(lastLoc.getLatitude(), lastLoc.getLongitude())
                : Geo.wgs2gcj(DEF_LAT, DEF_LON);
        map.getController().animateTo(new GeoPoint(g[0], g[1]));
    }

    private void startGps() {
        if (!hasFineLocation()) {
            if (info != null) info.setText("需要 GPS 权限，点击授权");
            return;
        }
        LocationManager lm = (LocationManager) getSystemService(LOCATION_SERVICE);
        if (lm == null) {
            if (info != null) info.setText("本机没有定位服务");
            return;
        }
        if (!lm.isLocationEnabled()) {
            if (info != null) info.setText("定位总开关关闭，点击打开");
            return;
        }
        if (!lm.hasProvider(LocationManager.GPS_PROVIDER)) {
            if (info != null) info.setText("本机没有 GPS 硬件");
            return;
        }
        if (!lm.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
            if (info != null) info.setText("GPS 已关闭，点击打开");
            return;
        }
        try {
            // 只使用手表自己的 GPS。不使用 NETWORK/PASSIVE，避免离线和连手机时拿到手机定位。
            Location last = lm.getLastKnownLocation(LocationManager.GPS_PROVIDER);
            if (last != null && isRecent(last)) applyLocation(last);
            if (!gpsRegistered) {
                lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f,
                        gpsListener, Looper.getMainLooper());
                gpsRegistered = true;
            }
            if (info != null && lastLoc == null) info.setText("正在搜索 GPS 卫星…");
        } catch (SecurityException e) {
            Log.w(TAG, "no permission", e);
            if (info != null) info.setText("GPS 权限被拒绝，点击授权");
        } catch (Exception e) {
            Log.w(TAG, "gps error", e);
            if (info != null) info.setText("GPS 启动失败：" + e.getClass().getSimpleName());
        }
    }

    private boolean isRecent(Location l) {
        long age = System.currentTimeMillis() - l.getTime();
        return age >= 0 && age < 10 * 60 * 1000L;
    }

    private void stopGps() {
        LocationManager lm = (LocationManager) getSystemService(LOCATION_SERVICE);
        if (lm != null && gpsRegistered) {
            try { lm.removeUpdates(gpsListener); } catch (Exception ignored) { }
            gpsRegistered = false;
        }
    }

    private void applyLocation(Location l) {
        if (l == null || map == null) return;
        lastLoc = l;
        double[] g = Geo.wgs2gcj(l.getLatitude(), l.getLongitude());
        ui.post(() -> {
            GeoPoint p = new GeoPoint(g[0], g[1]);
            if (me != null) me.setPosition(p);
            map.getController().animateTo(p);
            map.invalidate();
            refreshInfo();
        });
    }

    private void refreshInfo() {
        if (info == null || map == null) return;
        String dir = compassName(azimuth);
        if (lastLoc == null) {
            info.setText(String.format(Locale.US, "z%.1f   %s %.0f°   %s",
                    map.getZoomLevelDouble(), dir, azimuth,
                    gpsRegistered ? "正在搜索 GPS 卫星…" : "未定位"));
            return;
        }
        double[] g = Geo.wgs2gcj(lastLoc.getLatitude(), lastLoc.getLongitude());
        info.setText(String.format(Locale.US, "z%.1f   %s %.0f°   ±%.0fm",
                map.getZoomLevelDouble(), dir, azimuth, lastLoc.getAccuracy()));
    }

    private String compassName(float az) {
        String[] n = {"北", "东北", "东", "东南", "南", "西南", "西", "西北"};
        int i = (int) Math.round(az / 45.0) % 8;
        return n[i];
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != 1) return;
        boolean granted = grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED
                && hasFineLocation();
        if (granted) {
            startGps();
        } else if (info != null) {
            info.setText("GPS 权限被拒绝，点击去设置授权");
            info.setOnClickListener(v -> {
                Intent i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + getPackageName()));
                startActivity(i);
            });
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (map != null) map.onResume();
        if (hasFineLocation()) startGps();
    }

    @Override
    protected void onPause() {
        super.onPause();
        stopGps();
        if (map != null) map.onPause();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        stopGps();
        if (sm != null) sm.unregisterListener(this);
        try {
            if (archive != null) archive.close();
        } catch (Exception ignored) {
        }
    }
}