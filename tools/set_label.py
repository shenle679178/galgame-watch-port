# -*- coding: utf-8 -*-
"""改 AndroidManifest 的 application label（UTF-8 安全，绕开 cmd 的 GBK 代码页）。
用法: python set_label.py <manifest.xml> "<label>"
"""
import re, sys, os

def main(path, label):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    # 只改 application 标签上的 label，activity 的 label 不动
    m = re.search(r"<application\b[^>]*>", s)
    if not m:
        print("no <application> tag"); return 1
    tag = m.group(0)
    if 'android:label="' in tag:
        newtag = re.sub(r'android:label="[^"]*"', 'android:label="%s"' % label, tag, count=1)
    else:
        newtag = tag.replace("<application", '<application\n        android:label="%s"' % label, 1)
    s = s.replace(tag, newtag, 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print("label ->", label)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
