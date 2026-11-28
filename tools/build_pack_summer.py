#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""夏日口袋（op=image 分层）专用打包器。

它的素材不在 bg*/ev* 命名体系里：全部图片是 common/images/i<数字>.jpg，
剧本用 {"op":"image","layer":N,"image":"i12210"} 逐层贴图。
按实测 layer 分布：0/1 出现最多（2994+1395）= 背景层；7 及其他 = 人物/特效层。

输出 pack 时统一转 PNG（渲染层按 .png 约定加载）。

用法: python build_pack_summer.py <rpk> <outdir> [--title 名]
"""

from __future__ import annotations

import argparse
import collections
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from build_pack import safe  # noqa: E402

from PIL import Image  # noqa: E402

BG_LAYERS = {0, 1}


def to_png(raw: bytes) -> bytes | None:
    try:
        im = Image.open(io.BytesIO(raw))
        im = im.convert("RGBA") if im.mode not in ("RGB", "RGBA") else im
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=False, compress_level=6)
        return buf.getvalue()
    except Exception:
        return None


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

    # 剧本顺序
    scenes = sorted([n for n in names if re.search(r"common/story/.*\.txt$", n)],
                    key=lambda p: [int(x) for x in re.findall(r"\d+", p)] or [0])

    lines: list[dict] = []
    speakers = collections.Counter()
    used_bg: set[str] = set()
    used_chara: set[str] = set()
    cur_bg, cur_other = "", ""
    layers: dict[int, str] = {}
    used_other: set[str] = set()

    for f in scenes:
        try:
            obj = json.loads(z.read(f).decode("utf-8", "replace"))
        except Exception:
            continue
        ops = obj.get("ops") if isinstance(obj, dict) else obj
        if not isinstance(ops, list):
            continue
        for o in ops:
            if not isinstance(o, dict):
                continue
            op = o.get("op")
            if op == "image":
                img = str(o.get("image") or "")
                L = o.get("layer")
                L = int(L) if isinstance(L, int) else 0
                layers[L] = img
                if L in BG_LAYERS:
                    cur_bg = img
                    used_bg.add(img)
                else:
                    cur_other = img
                    used_other.add(img)
            elif op == "clear":
                L = o.get("layer")
                L = int(L) if isinstance(L, int) else 0
                layers.pop(L, None)
                if L in BG_LAYERS:
                    cur_bg = ""
                else:
                    cur_other = ""
            elif op == "text":
                sp = str(o.get("speaker") or "")
                lines.append({"speaker": sp, "text": str(o.get("text") or ""),
                              "bg": cur_bg, "chara": cur_other, "cg": "", "scale": 0})
                if sp:
                    speakers[sp] += 1

    if not lines:
        print("没有解析到台词")
        return 1

    def write_img(src_name: str, dst_dir: str, tag: str) -> str:
        """把 i<数字>.jpg 转 png 落盘，返回安全 id。"""
        cand = [n for n in names if n.split("/")[-1].startswith(src_name + ".")]
        if not cand:
            return ""
        raw = z.read(cand[0])
        png = to_png(raw)
        if png is None:
            return ""
        sid = safe(src_name)
        (out / dst_dir / f"{sid}.png").write_bytes(png)
        return sid

    bg_map: dict[str, str] = {}
    for img in used_bg:
        sid = write_img(img, "images/bg", "bg")
        if sid:
            bg_map[img] = sid

    chara_map: dict[str, str] = {}
    cg_map: dict[str, str] = {}
    for img in used_other:
        cand = [n for n in names if n.split("/")[-1].startswith(img + ".")]
        if not cand:
            continue
        raw = z.read(cand[0])
        try:
            im = Image.open(io.BytesIO(raw))
            h, w = im.height, im.width
        except Exception:
            continue
        png = to_png(raw)
        if png is None:
            continue
        sid = safe(img)
        if h >= w:
            (out / "images/chara" / f"{sid}.png").write_bytes(png)
            chara_map[img] = sid
        else:
            (out / "images/cg" / f"{sid}.png").write_bytes(png)
            cg_map[img] = sid

    last_bg = ""
    for ln in lines:
        b = bg_map.get(ln["bg"], "")
        if b:
            last_bg = b
        else:
            b = last_bg
        ln["bg"] = b
        raw_o = ln["chara"]
        if raw_o in chara_map:
            ln["chara"] = chara_map[raw_o]
        elif raw_o in cg_map:
            ln["chara"] = ""
            ln["cg"] = cg_map[raw_o]
        else:
            ln["chara"] = ""

    backgrounds = [{"id": v, "image": f"images/bg/{v}.png", "title": k} for k, v in bg_map.items()]
    characters = [{"id": v, "name": v, "image": f"images/chara/{v}.png"} for v in chara_map.values()]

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

    if "common/logo.png" in names:
        (out / "images/ui/logo.png").write_bytes(z.read("common/logo.png"))

    manifest = {
        "title": title or "夏日口袋", "subtitle": "小米手环移植版 · Android 小屏", "version": "1.0.0",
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
                      ("cg.json", {"cg": [{"id": v, "image": f"images/cg/{v}.png", "order": i + 1, "title": k}
                                          for i, (k, v) in enumerate(cg_map.items())]}),
                      ("script-index.json", {"start": "chunk1", "nodes": nodes})]:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"lines={len(lines)} segs={len(segments)} bg={len(bg_map)} chara={len(chara_map)} "
          f"layers={sorted(layers)[:8]} speakers={len(speakers)}")
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
