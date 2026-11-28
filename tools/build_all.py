# -*- coding: utf-8 -*-
"""批量重建所有作品的 APK，并给每部自己的启动器名字。

中文 label 只在 Python 里写入 AndroidManifest（UTF-8），
PowerShell 只接收 ASCII 参数（PS 5.1 按 ANSI 读脚本，中文会乱码）。

用法:
  python build_all.py            # 全部
  python build_all.py dracu      # 只构建名字含 dracu 的
"""
import json, os, re, subprocess, sys, time

WS = r"C:\Users\1\Documents\deepseek-harness\default-workspace"
MANIFEST = os.path.join(WS, "galgame-wear", "app", "src", "main", "AndroidManifest.xml")
BUILD = os.path.join(WS, "_tools", "build_apk.ps1")

JOBS = [
    # pack, suffix, apk 名, 启动器显示名
    (r"D:\dsh\packs\atri",         ".atri",        "atri-android-debug.apk",        "ATRI"),
    (r"D:\dsh\packs\tinyshadows3", ".tinyshadows", "tinyshadows-android-debug.apk", "小小身影"),
    (r"D:\dsh\packs\dracu",        ".dracu",       "dracu-android-debug.apk",       "DRACU"),
    (r"D:\dsh\packs\whitenight",   ".whitenight",  "whitenight-android-debug.apk",  "夏末白夜"),
    (r"D:\dsh\packs\mycatgirl",    ".mycatgirl",   "mycatgirl-android-debug.apk",   "猫娘恋人"),
    (r"D:\dsh\packs\blueplanet",   ".blueplanet",  "blueplanet-android-debug.apk",  "海蓝星"),
    (r"D:\dsh\packs\manosaba",     ".manosaba",    "manosaba-android-debug.apk",    "魔女审判"),
    (r"D:\dsh\packs\asunabi",      ".asunabi",     "asunabi-android-debug.apk",     "飞鸟会长"),
    (r"D:\dsh\packs\tenshi",       ".tenshi",      "tenshi-android-debug.apk",      "天使嚣嚣"),
    (r"D:\dsh\packs\eternity3",    ".eternity",    "eternity-android-debug.apk",    "永恒星辰"),
    (r"D:\dsh\packs\clannad",      ".clannad",     "clannad-android-debug.apk",     "CLANNAD"),
    (r"D:\dsh\qianlian-pack",      ".qianlian",    "qianlian-android-debug.apk",    "千恋万花"),
    (r"D:\dsh\llj_pack",           ".llj",         "limelight-android-debug.apk",   "柠檬乐队"),
    (r"D:\dsh\yuankong-pack",      ".yuankong",    "yuankong-android-debug.apk",    "缘之空"),
    (r"D:\dsh\packs\summer5",      ".summer",      "summer-android-debug.apk",      "夏日口袋"),
]


def set_label(label):
    with open(MANIFEST, encoding="utf-8") as f:
        s = f.read()
    m = re.search(r"<application\b[^>]*>", s)
    if not m:
        raise SystemExit("no <application> tag")
    tag = m.group(0)
    if 'android:label="' in tag:
        new = re.sub(r'android:label="[^"]*"', 'android:label="%s"' % label, tag, count=1)
    else:
        new = tag.replace("<application", '<application\n        android:label="%s"' % label, 1)
    s = s.replace(tag, new, 1)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ""
    start = 0
    for a in sys.argv[1:]:
        if a.startswith("--from="):
            start = int(a.split("=")[1])
    t0 = time.time()
    for pack, suffix, apk, label in JOBS[start:]:
        if only and only not in apk and only not in label and only not in suffix:
            continue
        if not os.path.isdir(pack):
            print(f"!! pack missing {pack}")
            continue
        set_label(label)
        print(f"=== {label} [{suffix}] ===", flush=True)
        r = subprocess.run([
            "powershell", "-ExecutionPolicy", "Bypass", "-NoProfile",
            "-File", BUILD, "-Pack", pack, "-Suffix", suffix, "-OutName", apk,
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = (r.stdout or "").strip().splitlines()
        print("\n".join(out[-3:]), flush=True)
        if r.returncode != 0:
            print((r.stderr or "")[-600:], flush=True)
    print(f"ALL DONE {(time.time()-t0)/60:.1f} min")


if __name__ == "__main__":
    main()
