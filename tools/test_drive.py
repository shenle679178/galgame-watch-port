# -*- coding: utf-8 -*-
"""批量实测：对每部作品「装 → 跳到有立绘/有 CG 的位置截图 → 开控制中心 → 卸」。

跳章用 run-as 直接写 SharedPreferences（debug 包），不用点几百次。

用法:
  python test_drive.py qianlian            # 只测名字含 qianlian 的
  python test_drive.py                    # 测列表里全部
"""
import json, os, re, subprocess, sys, time

ADB = r"C:\Users\1\AppData\Local\Android\Sdk\platform-tools\adb.exe"
WS = r"C:\Users\1\Documents\deepseek-harness\default-workspace"
DIST = os.path.join(WS, "galgame-wear", "dist")
SHOTS = os.path.join(WS, "shots")
TMP = os.path.join(os.environ.get("TEMP", r"C:\Windows\Temp"), "td")

TARGETS = [
    # 名字, 包名, APK 文件名, pack 目录
    ("千恋万花",   "com.dsh.galgame",             "qianlian-route-android-debug.apk",   r"D:\dsh\qianlian-pack"),
    ("柠檬乐队",   "com.dsh.galgame.llj",         "limelight-android-debug.apk",        r"D:\dsh\llj_pack"),
    ("夏末白夜",   "com.dsh.galgame.whitenight",  "whitenight-android-debug.apk",       r"D:\dsh\packs\whitenight"),
    ("猫娘恋人",   "com.dsh.galgame.mycatgirl",   "mycatgirl-android-debug.apk",        r"D:\dsh\packs\mycatgirl"),
    ("海蓝星",     "com.dsh.galgame.blueplanet",  "blueplanet-android-debug.apk",       r"D:\dsh\packs\blueplanet"),
    ("飞鸟会长",   "com.dsh.galgame.asunabi",     "asunabi-android-debug.apk",          r"D:\dsh\packs\asunabi"),
    ("魔女审判",   "com.dsh.galgame.manosaba",    "manosaba-android-debug.apk",         r"D:\dsh\packs\manosaba"),
    ("永恒星辰",   "com.dsh.galgame.eternity",    "eternity-android-debug.apk",         r"D:\dsh\packs\eternity3"),
    ("天使嚣嚣",   "com.dsh.galgame.tenshi",      "tenshi-android-debug.apk",           r"D:\dsh\packs\tenshi"),
    ("CLANNAD",    "com.dsh.galgame.clannad",     "clannad-android-debug.apk",          r"D:\dsh\packs\clannad"),
    ("缘之空",     "com.dsh.galgame.yuankong",    "yuankong-android-debug.apk",         r"D:\dsh\yuankong-pack"),
    ("夏日口袋",   "com.dsh.galgame.summer",      "summer-android-debug.apk",           r"D:\dsh\packs\summer5"),
    ("gal高手",   "com.dsh.galgame.galgaoshou", "galgaoshou-android-debug.apk",  r"D:\dsh\packs\galgaoshou"),
    ("完蛋男同学", "com.dsh.galgame.surrounded",  "surrounded-android-debug.apk",  r"D:\dsh\packs\surrounded"),
    ("猫町夜话",   "com.dsh.galgame.nekoma",      "nekoma-android-debug.apk",      r"D:\dsh\packs\nekoma"),
    ("魔女的夜宴", "com.dsh.galgame.majyo",       "majyo-android-debug.apk",       r"D:\dsh\packs\majyo"),
    ("命运石之门", "com.dsh.galgame.steins",      "steins-android-debug.apk",      r"D:\dsh\packs\steins"),
    ("命运石之门0", "com.dsh.galgame.steins0",    "steins0-android-debug.apk",     r"D:\dsh\packs\steins0"),
]


def sh(*args, timeout=120):
    r = subprocess.run([ADB] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


def shot(name):
    os.makedirs(SHOTS, exist_ok=True)
    local = os.path.join(SHOTS, name + ".png")
    sh("shell", "screencap", "-p", "/sdcard/s.png")
    r = subprocess.run([ADB, "pull", "/sdcard/s.png", local], capture_output=True)
    return os.path.exists(local)


def screens_text():
    sh("shell", "uiautomator dump /sdcard/ui.xml >/dev/null 2>&1")
    r = subprocess.run([ADB, "shell", "cat", "/sdcard/ui.xml"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return re.findall(r'text="([^"]+)"', r.stdout or "")


def find_first(pack, field):
    """在 pack 的 chunk 里找第一个 field 非空的行，返回 (chunk_id, line_index)。"""
    sdir = os.path.join(pack, "scripts")
    files = []
    for n in os.listdir(sdir):
        if n.endswith(".json"):
            m = re.search(r"chunk(\d+)", n)
            files.append((int(m.group(1)) if m else 0, n))
    files.sort()
    for _, fn in files:
        d = json.load(open(os.path.join(sdir, fn), encoding="utf-8"))
        for i, ln in enumerate(d.get("lines") or []):
            if ln.get(field):
                return fn[:-5], i
    return None, None


def write_save(pkg, chunk_id, line_index):
    os.makedirs(TMP, exist_ok=True)
    slots = [{"index": 0, "time": 1794400000000, "nodeId": chunk_id,
              "nodeTitle": chunk_id, "lineIndex": line_index, "thumbnail": ""}]
    xml = ("<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
           '    <string name="read_pages">[]</string>\n'
           '    <string name="slots">' + json.dumps(slots, ensure_ascii=False).replace('"', "&quot;") + "</string>\n"
           '    <string name="read_nodes">[]</string>\n</map>\n')
    p = os.path.join(TMP, "saves.xml")
    open(p, "w", encoding="utf-8", newline="\n").write(xml)
    sh("push", p, "/data/local/tmp/td_saves.xml")
    sh("shell", f"run-as {pkg} mkdir -p shared_prefs")
    sh("shell", f"run-as {pkg} cp /data/local/tmp/td_saves.xml shared_prefs/galgame_saves.xml")


def jump(pkg, chunk_id, line_index, shot_name, wait=9):
    """写存档 → 重启 → 读取存档 → 槽1 → 截图"""
    sh("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    sh("shell", "am", "force-stop", pkg)
    write_save(pkg, chunk_id, line_index)
    sh("shell", "am", "start", "-n", f"{pkg}/com.dsh.galgame.MainActivity")
    time.sleep(wait)
    sh("shell", "input", "tap", "130", "345")      # 读取存档
    time.sleep(2)
    sh("shell", "input", "tap", "340", "240")      # 槽1 读取
    time.sleep(4)
    return shot(shot_name)


def test_one(name, pkg, apk, pack, do_build_install=True):
    print(f"\n=== {name} ===", flush=True)
    sh("shell", "settings", "put", "system", "screen_off_timeout", "1800000")
    sh("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    apk_path = os.path.join(DIST, apk)
    if not os.path.exists(apk_path):
        print("  APK 缺失，跳过"); return
    r = sh("install", "-r", "-t", apk_path, timeout=300)
    if "Success" not in r:
        print("  安装失败:", r[-200:]); return
    print("  安装 OK", flush=True)

    ci, li = find_first(pack, "chara")
    gi, gj = find_first(pack, "cg")
    print(f"  首个立绘 {ci}:{li} / 首个CG {gi}:{gj}", flush=True)

    if not ci:            # 该作没有独立立绘（原包就是一图流），从第一行看
        ci, li = "chunk1", 0
    if ci:
        jump(pkg, ci, li, f"td_{pkg.split('.')[-1]}_chara")
        t = screens_text()
        print("  立绘页文字:", " / ".join(t[:3]) if t else "(无)", flush=True)
    if gj is not None and gj >= 0:
        jump(pkg, gi, gj, f"td_{pkg.split('.')[-1]}_cg")

    # 控制中心
    sh("shell", "input", "tap", "28", "28")
    time.sleep(2)
    shot(f"td_{pkg.split('.')[-1]}_menu")
    t = screens_text()
    print("  控制中心:", " / ".join(t[:4]) if t else "(无)", flush=True)

    r = sh("shell", "pm", "uninstall", pkg)
    print("  卸载:", r.strip()[-20:], flush=True)


def main():
    only = [x for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else []) if x]
    for name, pkg, apk, pack in TARGETS:
        if only and not any(o.lower() in (name + pkg + apk).lower() for o in only):
            continue
        try:
            test_one(name, pkg, apk, pack)
        except Exception as e:
            print(f"  !! {name} 异常: {e}")


if __name__ == "__main__":
    main()
