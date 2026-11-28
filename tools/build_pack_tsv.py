#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TSV 版 story chunk -> galgame-wear pack。

格式（国产移植框架通用）：
  common/story/index.txt   {"total":N,"chunks":[{"file":...,"start":..,"count":..}]}
  common/story/chunk-XXX.txt  每行 TAB 分隔：
      b\t<背景>      背景切换
      g\t<CG>        显示 CG
      s\t<说话人>\t<台词>
      p\t<角色>\t<槽位>\t<表情>   立绘
      h\t<角色>      隐藏立绘
      c\t<章节名>
      e              结束

图片：common/img/b 背景、common/img/t 或 cg* CG、common/img/w 立绘、common/img/s 表情

用法: python build_pack_tsv.py <rpk> <outdir> [--title 名]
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

    # 顺序
    order: list[str] = []
    if "common/story/index.txt" in names:
        try:
            idx = json.loads(z.read("common/story/index.txt").decode("utf-8", "replace"))
            order = [c["file"].lstrip("/") for c in idx.get("chunks") or []]
        except Exception:
            order = []
    if not order:
        order = sorted([n for n in names if re.search(r"story/chunk-.*\.txt$", n)])

    lines: list[dict] = []
    speakers = collections.Counter()
    cur_bg, cur_cg, cur_chara = "", "", ""
    bg_index = sorted(n for n in names if "img/b/" in n and n.lower().endswith(IMG_EXT))
    for f in order:
        if f not in names:
            continue
        txt = z.read(f).decode("utf-8", "replace")
        if txt.lstrip()[:1] in ("[", "{"):
            try:
                arr = json.loads(txt)
            except Exception:
                continue
            if isinstance(arr, dict):
                arr = arr.get("ops") or arr.get("frames") or []
            for it in arr:
                if not isinstance(it, dict):
                    continue
                if it.get("t") != "s":
                    continue
                sp = str(it.get("n") or "")
                bgv = it.get("bg")
                if isinstance(bgv, int) and 0 <= bgv < len(bg_index):
                    cur_bg = re.sub(r"\.[^.]+$", "", bg_index[bgv].split("/")[-1])
                elif isinstance(bgv, str) and bgv:
                    cur_bg = bgv
                cgv = it.get("cg")
                if isinstance(cgv, int) and cgv >= 0:
                    cur_cg = f"cg{cgv:02d}"
                cs = it.get("cs") or []
                if isinstance(cs, list) and cs and isinstance(cs[0], dict):
                    cur_chara = str(cs[0].get("k") or "")
                lines.append({"speaker": sp, "text": str(it.get("x") or ""), "bg": cur_bg,
                              "chara": cur_chara, "cg": cur_cg, "scale": 0})
                speakers[sp] += 1
            continue
        for raw in txt.split("\n"):
            if not raw.strip():
                continue
            p = raw.split("\t")
            k = p[0]
            if k == "s":
                sp = p[1] if len(p) > 1 else ""
                tx = p[2] if len(p) > 2 else ""
                lines.append({"speaker": sp, "text": tx, "bg": cur_bg,
                              "chara": cur_chara, "cg": cur_cg, "scale": 0})
                if sp:
                    speakers[sp] += 1
            elif k == "b":
                cur_bg = p[1] if len(p) > 1 else ""
                cur_cg = ""
            elif k == "g":
                cur_cg = p[1] if len(p) > 1 else ""
            elif k == "p":
                cur_chara = p[1] if len(p) > 1 else ""
            elif k == "h":
                cur_chara = ""
            elif k == "e":
                pass

    if not lines:
        print("没有解析到台词")
        return 1

    # 图片
    imgs = [n for n in names if n.lower().endswith(IMG_EXT)]
    by_dir = collections.defaultdict(list)
    for n in imgs:
        by_dir["/".join(n.split("/")[:-1])].append(n)

    def pick_dir(*cands):
        for c in cands:
            if by_dir.get(c):
                return c
        return ""

    bg_dir = pick_dir("common/img/b", "common/images/bg", "common/bg")
    cg_dir = pick_dir("common/img/t", "common/images/cg", "common/cg")
    chara_dir = pick_dir("common/img/w", "common/images/chara", "common/cimg")

    bg_out = []
    for n in by_dir.get(bg_dir, []):
        fn = n.split("/")[-1]
        (out / "images/bg" / fn).write_bytes(z.read(n))
        bg_out.append({"id": re.sub(r"\.[^.]+$", "", fn), "image": f"images/bg/{fn}",
                       "title": re.sub(r"\.[^.]+$", "", fn)})

    chara_out = {}
    for n in by_dir.get(chara_dir, []):
        fn = n.split("/")[-1]
        s = safe(re.sub(r"\.[^.]+$", "", fn))
        chara_out[re.sub(r"\.[^.]+$", "", fn)] = s
        (out / "images/chara" / f"{s}.png").write_bytes(z.read(n))

    cg_out = []
    for i, n in enumerate(by_dir.get(cg_dir, []), 1):
        fn = n.split("/")[-1]
        (out / "images/cg" / fn).write_bytes(z.read(n))
        cg_out.append({"id": re.sub(r"\.[^.]+$", "", fn), "image": f"images/cg/{fn}",
                       "order": i, "title": re.sub(r"\.[^.]+$", "", fn)})

    for ln in lines:
        ln["chara"] = chara_out.get(ln["chara"], "")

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

    for cand, dst in [("common/logo.png", "images/ui/logo.png"),
                      ("common/home.png", "images/ui/title_bg.png"),
                      ("common/title_bg.png", "images/ui/title_bg.png")]:
        if cand in names:
            (out / dst).parent.mkdir(parents=True, exist_ok=True)
            (out / dst).write_bytes(z.read(cand))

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
                      ("characters.json", {"characters": [{"id": safe(k), "name": k, "image": f"images/chara/{safe(k)}.png"}
                                                          for k in chara_out]}),
                      ("backgrounds.json", {"backgrounds": bg_out}),
                      ("cg.json", {"cg": cg_out}),
                      ("script-index.json", {"start": "chunk1", "nodes": nodes})]:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"chunks={len(order)} lines={len(lines)} segs={len(segments)} bg={len(bg_out)} "
          f"chara={len(chara_out)} cg={len(cg_out)} speakers={len(speakers)}")
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
