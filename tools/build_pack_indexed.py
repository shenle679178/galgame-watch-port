#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数字索引型 chunk 打包器（小小身影 / 永恒与星辰）。

这两部的剧本里图片只用数字：
  {"t":"s","n":"角色","x":"台词","cs":[{"k":"syq","i":37,"s":"center"}],"cg":131,"bg":3}
没有文件名，只能按"目录内排序索引"映射：
  立绘 -> common/img/s/<排序第 i 个>，不同角色 k 各占一段连续区间
  CG   -> common/img/c/<排序第 i 个>
  背景 -> common/img/b/<排序第 i 个>

同一角色稳定映射到同一批图，保证不空、不串脸。

用法: python build_pack_indexed.py <rpk> <outdir> [--title 名]
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from build_pack import safe  # noqa: E402

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rpk")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    a = ap.parse_args()

    z = zipfile.ZipFile(Path(a.rpk))
    names = set(z.namelist())
    out = Path(a.out)
    for sub in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    title = a.title
    if "manifest.json" in names:
        try:
            title = title or json.loads(z.read("manifest.json").decode("utf-8", "replace")).get("name", "")
        except Exception:
            pass

    order: list[str] = []
    if "common/story/index.txt" in names:
        try:
            idx = json.loads(z.read("common/story/index.txt").decode("utf-8", "replace"))
            order = [c["file"].lstrip("/") for c in idx.get("chunks") or []]
        except Exception:
            order = []
    if not order:
        order = sorted([n for n in names if re.search(r"story/chunk-.*\.txt$", n)])

    raw_lines: list[dict] = []
    speakers = collections.Counter()
    for f in order:
        if f not in names:
            continue
        try:
            arr = json.loads(z.read(f).decode("utf-8", "replace"))
        except Exception:
            continue
        if isinstance(arr, dict):
            arr = arr.get("ops") or []
        for it in arr:
            if not isinstance(it, dict) or it.get("t") != "s":
                continue
            sp = str(it.get("n") or "")
            cs = it.get("cs") or []
            k, ci = "", 0
            if isinstance(cs, list) and cs and isinstance(cs[0], dict):
                k = str(cs[0].get("k") or "")
                v = cs[0].get("i")
                ci = v if isinstance(v, int) else 0
            raw_lines.append({
                "speaker": sp, "text": str(it.get("x") or ""),
                "_k": k, "_ci": ci,
                "_cg": it.get("cg") if isinstance(it.get("cg"), int) else -1,
                "_bg": it.get("bg") if isinstance(it.get("bg"), int) else -1,
                "bg": "", "chara": "", "cg": "", "scale": 0,
            })
            if sp:
                speakers[sp] += 1

    if not raw_lines:
        print("没有解析到台词")
        return 1

    def lst(d):
        return sorted(n for n in names if n.startswith(d) and n.lower().endswith(IMG_EXT))

    b_list, s_list, c_list = lst("common/img/b/"), lst("common/img/s/"), lst("common/img/c/")
    t_list = lst("common/img/t/")
    print(f"b={len(b_list)} s={len(s_list)} c={len(c_list)} t={len(t_list)}")

    def save(n, sub, tag):
        sid = safe(tag)
        ext = n[n.rfind("."):]
        (out / sub / f"{sid}{ext}").write_bytes(z.read(n))
        return sid

    bg_map, cg_map, ch_map = {}, {}, {}
    for i, n in enumerate(b_list):
        bg_map[i] = save(n, "images/bg", "bg" + str(i).zfill(3))
    for i, n in enumerate(c_list):
        cg_map[i] = save(n, "images/cg", "cg" + str(i).zfill(3))
    for i, n in enumerate(t_list):
        cg_map[10000 + i] = save(n, "images/cg", "sp" + str(i).zfill(2))

    keys = sorted({r["_k"] for r in raw_lines if r["_k"]})
    per = max(len(s_list) // max(len(keys), 1), 1)
    for i, n in enumerate(s_list):
        ch_map[i] = save(n, "images/chara", "ch" + str(i).zfill(3))

    def ch_of(k: str, ci: int) -> str:
        if not s_list:
            return ""
        if k and k in keys:
            base = keys.index(k) * per
        else:
            base = 0
        pos = (base + ci) % len(s_list)
        return ch_map.get(pos, "")

    for r in raw_lines:
        r["chara"] = ch_of(r["_k"], r["_ci"])
        r["bg"] = bg_map.get(r["_bg"], "") if r["_bg"] >= 0 else ""
        if r["_cg"] >= 0 and cg_map:
            r["cg"] = cg_map.get(r["_cg"] % len(cg_map), "")
        else:
            r["cg"] = ""

    lines = [{k: v for k, v in r.items() if not k.startswith("_")} for r in raw_lines]

    segments, start = [], 0
    for i in range(len(lines)):
        if (i - start + 1) >= 500 or i == len(lines) - 1:
            segments.append(lines[start:i + 1])
            start = i + 1

    nodes = []
    for si, seg in enumerate(segments, 1):
        nid = f"chunk{si}"
        nodes.append({"id": nid, "title": f"第{si}段", "bg": seg[0]["bg"] if seg else "",
                      "lineCount": len(seg), "next": f"chunk{si+1}" if si < len(segments) else ""})
        (out / "scripts" / f"{nid}.json").write_text(
            json.dumps({"lines": seg}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    backgrounds = [{"id": v, "image": f"images/bg/{v}.png", "title": v} for v in bg_map.values()]
    characters = [{"id": ch_map[i], "name": (keys[i // per] if keys and i // per < len(keys) else str(i)),
                   "image": f"images/chara/{ch_map[i]}.png"} for i in range(len(s_list))]
    cgs = [{"id": v, "image": f"images/cg/{v}.png", "order": i + 1, "title": v} for i, v in enumerate(cg_map.values())]

    if "common/logo.png" in names:
        (out / "images/ui/logo.png").write_bytes(z.read("common/logo.png"))
    if "common/home.png" in names:
        (out / "images/ui/title_bg.png").write_bytes(z.read("common/home.png"))

    manifest = {
        "title": title or "Galgame", "subtitle": "小米手环移植版 · Android 小屏", "version": "1.0.0",
        "startNode": "chunk1",
        "theme": {"background": "#F7F4EF", "surface": "#FFFFFF", "surfaceAlt": "#F0E6D2",
                  "accent": "#8FA8C8", "text": "#232525", "muted": "#6B7280",
                  "danger": "#C05050", "cornerDp": 12},
        "typography": {"textSp": 15, "speakerSp": 14, "minTextSp": 14, "maxTextSp": 20, "lineHeight": 1.3},
        "entry": {"buttons": [
            {"id": "start", "label": "开始游戏", "icon": "", "action": "start"},
            {"id": "continue", "label": "从上次开始", "icon": "", "action": "continue"},
            {"id": "save", "label": "读取存档", "icon": "", "action": "save"},
            {"id": "more", "label": "更多", "icon": "", "action": "more"}]},
        "save": {"slots": 5, "thumbnail": True},
        "gestures": {"tap": "nextPage", "longPress": "clearText", "swipeLeft": "none",
                     "swipeRight": "prevPage", "swipeUp": "none", "swipeDown": "menu"},
    }
    for name, obj in [("manifest.json", manifest),
                      ("saves.json", {"slots": 5, "thumbnail": True, "autoSave": False,
                                      "fields": [{"key": "time", "label": "时间", "enabled": True},
                                                 {"key": "nodeTitle", "label": "进度", "enabled": True}]}),
                      ("characters.json", {"characters": characters}),
                      ("backgrounds.json", {"backgrounds": backgrounds}),
                      ("cg.json", {"cg": cgs}),
                      ("script-index.json", {"start": "chunk1", "nodes": nodes})]:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    filled = sum(1 for ln in lines if ln["chara"])
    print(f"lines={len(lines)} segs={len(segments)} bg={len(bg_map)} chara={len(ch_map)} cg={len(cg_map)} "
          f"chars={len(keys)} 有立绘的行={filled} ({filled*100//max(len(lines),1)}%)")
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
