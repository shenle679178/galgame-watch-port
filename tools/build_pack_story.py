#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""story-flow / block-array 型 RPK -> galgame-wear pack。

两种输入格式（自动识别）：
  block:  common/b<数字>.txt = [{background, dialogues:[{character,text}]}]
  op:     common/story/<章节>/<分段>.txt = [{op:text|background|bodies|set|goto,...}]

图片按文件名规则切分：bg* -> 背景，ev*/cg*/<大写缩写>* -> CG，其余 -> 立绘。

用法:
  python build_pack_story.py <rpk> <outdir> [--title 名字] [--mode auto|block|op]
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


def norm(s: str) -> str:
    return re.sub(r"\.(png|jpg|jpeg|webp)$", "", str(s or ""), flags=re.I)


def num_of(p: str) -> int:
    m = re.findall(r"\d+", p.split("/")[-1])
    return int(m[-1]) if m else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rpk")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--mode", default="auto")
    a = ap.parse_args()

    src = Path(a.rpk)
    out = Path(a.out)
    z = zipfile.ZipFile(src)
    names = set(z.namelist())

    def rd(n):
        return z.read(n).decode("utf-8", "replace")

    title = a.title
    if "manifest.json" in names:
        try:
            title = title or json.loads(rd("manifest.json")).get("name", "")
        except Exception:
            pass

    for sub in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    imgs = [n for n in names if n.lower().endswith(IMG_EXT) and not n.startswith("common/ui/")
            and not n.startswith("pages/")]

    def is_bg(n):
        return re.match(r"^bg\d", n.split("/")[-1], re.I) is not None

    bg_files = [n for n in imgs if is_bg(n)]
    rest = [n for n in imgs if not is_bg(n)]
    cg_files = [n for n in rest if re.match(r"^(ev|cg|ATRI_|gallery)", n.split("/")[-1], re.I)]
    chara_files = [n for n in rest if n not in cg_files]

    mode = a.mode
    block_files = sorted([n for n in names if re.search(r"common/b\d+\.txt$", n)], key=num_of)
    story_files = [n for n in names if re.search(r"common/story/.+\.txt$", n)]
    if mode == "auto":
        mode = "block" if block_files and not story_files else "op"

    lines: list[dict] = []
    speakers = collections.Counter()
    if mode == "block":
        for f in block_files:
            try:
                blocks = json.loads(rd(f))
            except Exception:
                continue
            if not isinstance(blocks, list):
                continue
            for b in blocks:
                if not isinstance(b, dict):
                    continue
                bg = norm(b.get("background") or "")
                for d in b.get("dialogues") or []:
                    if not isinstance(d, dict):
                        continue
                    sp = str(d.get("character") or "")
                    lines.append({"speaker": sp, "text": str(d.get("text") or ""),
                                  "bg": bg, "chara": "", "cg": "", "scale": 0})
                    if sp:
                        speakers[sp] += 1
    else:
        chapters: dict[str, list[str]] = collections.defaultdict(list)
        for f in story_files:
            parts = f.split("/")
            chapters[parts[2]].append(f)
        for ch in sorted(chapters, key=lambda x: (len(x), x)):
            for f in sorted(chapters[ch], key=num_of):
                try:
                    ops = json.loads(rd(f))
                except Exception:
                    continue
                if isinstance(ops, dict):
                    ops = ops.get("ops") or []
                if not isinstance(ops, list):
                    continue
                cur_bg, cur_chara = "", ""
                for o in ops:
                    if not isinstance(o, dict):
                        continue
                    op = o.get("op")
                    if op == "background":
                        cur_bg = norm(o.get("image") or "")
                    elif op == "bodies":
                        im = o.get("images") or []
                        cur_chara = norm(im[0]) if im else ""
                    elif op == "text":
                        sp = str(o.get("speaker") or "")
                        lines.append({"speaker": sp, "text": str(o.get("text") or ""),
                                      "bg": cur_bg, "chara": cur_chara, "cg": "", "scale": 0})
                        if sp:
                            speakers[sp] += 1

    if not lines:
        print("没有解析到任何台词")
        return 1

    # 资源落盘
    bg_out = []
    for n in bg_files:
        fn = n.split("/")[-1]
        (out / "images/bg" / fn).write_bytes(z.read(n))
        bg_out.append({"id": norm(fn), "image": f"images/bg/{fn}", "title": norm(fn)})

    chara_out = {}
    for n in chara_files:
        fn = n.split("/")[-1]
        s = safe(norm(fn))
        chara_out[norm(fn)] = s
        (out / "images/chara" / f"{s}.png").write_bytes(z.read(n))

    cg_out = []
    for i, n in enumerate(cg_files, 1):
        fn = n.split("/")[-1]
        (out / "images/cg" / fn).write_bytes(z.read(n))
        cg_out.append({"id": norm(fn), "image": f"images/cg/{fn}", "order": i, "title": norm(fn)})

    for ln in lines:
        ln["chara"] = chara_out.get(ln["chara"], "")

    # 分段
    segments, start = [], 0
    for i in range(len(lines)):
        if (i - start + 1) >= 500 or i == len(lines) - 1:
            segments.append(lines[start:i + 1])
            start = i + 1

    nodes = []
    for si, seg in enumerate(segments, 1):
        nid = f"chunk{si}"
        nodes.append({"id": nid, "title": f"第{si}段",
                      "bg": seg[0]["bg"] if seg else "", "lineCount": len(seg),
                      "next": f"chunk{si+1}" if si < len(segments) else ""})
        (out / "scripts" / f"{nid}.json").write_text(
            json.dumps({"lines": seg}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    characters = [{"id": safe(sp), "name": sp, "image": ""}
                  for sp, _ in speakers.most_common(80)]

    for cand, dst in [("common/logo.png", "images/ui/logo.png"),
                      ("common/title_bg.png", "images/ui/title_bg.png"),
                      ("pages/detail/board.png", "images/ui/board.png")]:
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
                      ("characters.json", {"characters": characters}),
                      ("backgrounds.json", {"backgrounds": bg_out}),
                      ("cg.json", {"cg": cg_out}),
                      ("script-index.json", {"start": "chunk1", "nodes": nodes})]:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"mode={mode} lines={len(lines)} segs={len(segments)} bg={len(bg_out)} "
          f"chara={len(chara_files)} cg={len(cg_out)} speakers={len(speakers)}")
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
