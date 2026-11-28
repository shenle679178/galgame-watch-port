# -*- coding: utf-8 -*-
"""构建剩下 10 部还没带启动器名字的 APK（按体积从小到大，先易后难）。

已带名字不需要重建：atri / tinyshadows / dracu / qianlian / llj
用法: python build_rest.py
"""
import os, re, subprocess, sys, time

WS = r"C:\Users\1\Documents\deepseek-harness\default-workspace"
MANIFEST = os.path.join(WS, "galgame-wear", "app", "src", "main", "AndroidManifest.xml")
BUILD = os.path.join(WS, "_tools", "build_apk.ps1")

JOBS = [
    (r"D:\dsh\packs\whitenight",  ".whitenight",  "whitenight-android-debug.apk",  "夏末白夜"),
    (r"D:\dsh\packs\mycatgirl",   ".mycatgirl",   "mycatgirl-android-debug.apk",   "猫娘恋人"),
    (r"D:\dsh\packs\blueplanet",  ".blueplanet",  "blueplanet-android-debug.apk",  "海蓝星"),
    (r"D:\dsh\packs\asunabi",     ".asunabi",     "asunabi-android-debug.apk",     "飞鸟会长"),
    (r"D:\dsh\packs\manosaba",    ".manosaba",    "manosaba-android-debug.apk",    "魔女审判"),
    (r"D:\dsh\packs\eternity3",   ".eternity",    "eternity-android-debug.apk",    "永恒星辰"),
    (r"D:\dsh\packs\tenshi",      ".tenshi",      "tenshi-android-debug.apk",      "天使嚣嚣"),
    (r"D:\dsh\packs\clannad",     ".clannad",     "clannad-android-debug.apk",     "CLANNAD"),
    (r"D:\dsh\yuankong-pack",     ".yuankong",    "yuankong-android-debug.apk",    "缘之空"),
    (r"D:\dsh\packs\summer5",     ".summer",      "summer-android-debug.apk",      "夏日口袋"),
]


def set_label(label):
    with open(MANIFEST, encoding="utf-8") as f:
        s = f.read()
    m = re.search(r"<application\b[^>]*>", s)
    tag = m.group(0)
    new = re.sub(r'android:label="[^"]*"', 'android:label="%s"' % label, tag, count=1)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(tag, new, 1))


def main():
    t0 = time.time()
    for pack, suffix, apk, label in JOBS:
        if not os.path.isdir(pack):
            print(f"!! missing {pack}", flush=True)
            continue
        set_label(label)
        print(f"=== {label} [{suffix}] ===", flush=True)
        r = subprocess.run([
            "powershell", "-ExecutionPolicy", "Bypass", "-NoProfile",
            "-File", BUILD, "-Pack", pack, "-Suffix", suffix, "-OutName", apk,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("\n".join((r.stdout or "").strip().splitlines()[-2:]), flush=True)
        if r.returncode != 0:
            print((r.stderr or "")[-400:], flush=True)
    print(f"ALL DONE {(time.time()-t0)/60:.1f} min")


if __name__ == "__main__":
    main()
