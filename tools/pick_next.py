# -*- coding: utf-8 -*-
"""从软件库里挑接下来要调试的 N 个（状态 ⬜ / ⚠️ 优先，🚧 待生产排后）。

用法: python pick_next.py [N]
读 galgame-wear/SOFTWARE_LIBRARY.md 的表格。
"""
import os, re, sys

LIB = os.path.join(r"C:\Users\1\Documents\deepseek-harness\default-workspace",
                   "galgame-wear", "SOFTWARE_LIBRARY.md")
MARK = {"⬜": 0, "⚠️": 1, "🔄": 2, "🚧": 3, "✅": 9, "🚫": 8}


def rows():
    out = []
    with open(LIB, encoding="utf-8") as f:
        for ln in f:
            if not ln.startswith("|"):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 4 or set(cells[0]) <= set("-: "):
                continue
            if cells[0] in ("ID",):
                continue
            sid = cells[0]
            name = cells[1]
            status = next((c for c in cells if c and c[0] in MARK), "")
            out.append({"id": sid, "name": name, "status": status,
                        "cells": cells})
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rs = rows()
    todo = [r for r in rs if MARK.get(r["status"][:1] if r["status"] else "", 5) <= 3
            and not r["status"].startswith("✅")]
    todo.sort(key=lambda r: MARK.get(r["status"][:1] if r["status"] else "", 5))
    if not todo:
        print("软件库里全部通过，没有待调试的。")
        return
    print(f"待调试 {len(todo)} 个，本次取 {n} 个：")
    for r in todo[:n]:
        print(f"  [{r['status']}] {r['id']:<18} {r['name']}")
    rest = todo[n:]
    if rest:
        print("剩余：" + "、".join(r["name"] for r in rest))


if __name__ == "__main__":
    main()
