# -*- coding: utf-8 -*-
"""把 21 部一次性装到手表（测完不卸，这是用户明确要求的"全部安装"）。

用法: python install_all.py [关键字]
"""
import os, subprocess, sys, time

ADB = r"C:\Users\1\AppData\Local\Android\Sdk\platform-tools\adb.exe"
DIST = r"C:\Users\1\Documents\deepseek-harness\default-workspace\galgame-wear\dist"

APKS = [
    "nekoma-android-debug.apk", "steins0-android-debug.apk", "steins-android-debug.apk",
    "surrounded-android-debug.apk", "atri-android-debug.apk", "whitenight-android-debug.apk",
    "tinyshadows-android-debug.apk", "mycatgirl-android-debug.apk", "galgaoshou-android-debug.apk",
    "manosaba-android-debug.apk", "blueplanet-android-debug.apk", "asunabi-android-debug.apk",
    "majyo-android-debug.apk", "clannad-android-debug.apk", "tenshi-android-debug.apk",
    "limelight-android-debug.apk", "eternity-android-debug.apk", "qianlian-route-android-debug.apk",
    "dracu-android-debug.apk", "yuankong-android-debug.apk", "summer-android-debug.apk",
]


def sh(*args, timeout=600):
    r = subprocess.run([ADB] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    sh("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    ok = fail = 0
    t0 = time.time()
    for apk in APKS:
        if only and only not in apk:
            continue
        p = os.path.join(DIST, apk)
        if not os.path.exists(p):
            print(f"缺文件 {apk}", flush=True); fail += 1; continue
        mb = os.path.getsize(p) / 1048576
        r = sh("install", "-r", "-t", p)
        good = "Success" in r
        print(f"{'OK ' if good else 'FAIL'} {apk:<34}{mb:6.1f} MB  {r.strip()[-40:]}", flush=True)
        ok += 1 if good else 0
        fail += 0 if good else 1
    print(f"\n装好 {ok} 个，失败 {fail} 个，耗时 {(time.time()-t0)/60:.1f} 分钟")
    out = sh("shell", "pm", "list", "packages")
    gal = [l for l in out.splitlines() if "galgame" in l]
    print(f"设备上 galgame 包：{len(gal)} 个")
    df = sh("shell", "df", "-h", "/data")
    print(df.strip().splitlines()[-1] if df.strip() else "")


if __name__ == "__main__":
    main()
