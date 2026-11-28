# -*- coding: utf-8 -*-
"""按作品单独重建一个带启动器名字的 APK（不碰其它作品）。
用法: python build_named.py <pack> <suffix> <apk> <label>
  suffix 传 "" 表示无后缀（applicationId 就是 com.dsh.galgame）
"""
import os, re, subprocess, sys, time

WS = r"C:\Users\1\Documents\deepseek-harness\default-workspace"
MANIFEST = os.path.join(WS, "galgame-wear", "app", "src", "main", "AndroidManifest.xml")
BUILD = os.path.join(WS, "_tools", "build_apk.ps1")


def set_label(label):
    with open(MANIFEST, encoding="utf-8") as f:
        s = f.read()
    m = re.search(r"<application\b[^>]*>", s)
    tag = m.group(0)
    new = re.sub(r'android:label="[^"]*"', 'android:label="%s"' % label, tag, count=1)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(tag, new, 1))


def main():
    pack, suffix, apk, label = sys.argv[1:5]
    if suffix.strip() in ("-", "none", "NONE", "noSuffix"):
        suffix = ""
    if not os.path.isdir(pack):
        print("pack missing", pack); return 1
    set_label(label)
    print(f"=== {label} [{suffix or '(无后缀)'}] ===", flush=True)
    t0 = time.time()
    r = subprocess.run([
        "powershell", "-ExecutionPolicy", "Bypass", "-NoProfile",
        "-File", BUILD, "-Pack", pack, "-Suffix", suffix, "-OutName", apk,
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join((r.stdout or "").strip().splitlines()[-3:]), flush=True)
    if r.returncode != 0:
        print((r.stderr or "")[-500:], flush=True)
    print(f"{(time.time()-t0)/60:.1f} min")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
