#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用 RPK -> galgame-wear pack 打包器（scriptdata-json 系）。

支持:
  common/script/scriptData*.txt   {pageId: {t,b,cg,c,s,z,co,c1..c5,c1t..c5t}}
  common/script/gallery_rules.txt  或 common/image-config.txt  (CG 清单)
  common/cimg  立绘   common/bcgi|bg  背景/CG   common/evig  CG

用法:
  python build_pack.py <rpk> <outdir> [--title 名字] [--pkg 包名]
"""

from __future__ import annotations

import argparse
import collections
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
CODE_EXT = (".txt", ".json", ".js")


def open_src(p: Path):
    if p.is_dir():
        return None, p
    return zipfile.ZipFile(p), None


def list_files(z, d, rel=""):
    if z is not None:
        return [n for n in z.namelist() if not n.endswith("/")]
    return [str(x.relative_to(d)).replace("\\", "/") for x in d.rglob("*") if x.is_file()]


def read_text(z, d, rel):
    if z is not None:
        return z.read(rel).decode("utf-8", "replace")
    return (d / rel).read_text(encoding="utf-8", errors="replace")


def read_bytes(z, d, rel):
    if z is not None:
        return z.read(rel)
    return (d / rel).read_bytes()


def detect(z, d, names):
    def cnt(pat):
        return sum(1 for n in names if re.search(pat, n))
    info = {
        "chara": next((p for p in ("common/cimg/", "common/chara/", "common/images/chara/")
                       if cnt(re.escape(p)) > 0), ""),
        "cg": next((p for p in ("common/evig/", "common/cg/", "common/images/cg/")
                    if cnt(re.escape(p)) > 0), ""),
        "bg": next((p for p in ("common/bcgi/", "common/bg/", "common/images/bg/")
                    if cnt(re.escape(p)) > 0), ""),
        "script": next((p for p in ("common/script/",) if cnt(re.escape(p)) > 0), ""),
    }
    return info


def norm_id(s: str) -> str:
    return re.sub(r"\.(png|jpg|jpeg|webp)$", "", str(s or ""), flags=re.I)


_BAD = re.compile(r"[^\w\u3040-\u30ff\u4e00-\u9fff.\-]+")


def safe(s: str) -> str:
    """文件名安全化：立绘 ID 里可能带 ?dress=私服&pose=1 这类参数。"""
    t = _BAD.sub("_", str(s or "")).strip("._")
    return (t[:72] or "x")


def parse_scripts(z, d, info, names):
    files = [n for n in names if n.startswith(info["script"]) and re.search(r"scriptData\d+\.txt$", n, flags=re.I)]
    files.sort(key=lambda p: int(re.findall(r"\d+", p)[-1]))
    raw: dict[int, dict] = {}
    speakers = collections.defaultdict(collections.Counter)
    for f in files:
        try:
            obj = json.loads(read_text(z, d, f))
        except Exception:
            continue
        for k, v in obj.items():
            try:
                pid = int(k)
            except Exception:
                continue
            raw[pid] = v
            if v.get("c") and v.get("s"):
                speakers[norm_id(v["c"])][str(v["s"]).strip("【】")] += 1
    return raw, speakers


def cg_list(z, d, info, names):
    """返回 [(id, path)]，path 是 rpk 内相对路径。"""
    out: list[tuple[str, str]] = []
    seen = set()
    # 1) gallery_rules.txt / image-config.txt
    for cfg in ("common/script/gallery_rules.txt", "common/image-config.txt",
                "common/gallery.json", "common/gallery.txt"):
        if cfg not in names:
            continue
        try:
            obj = json.loads(read_text(z, d, cfg))
        except Exception:
            continue
        groups = obj.get("cg_groups") if isinstance(obj, dict) else None
        if groups:
            for g in groups:
                for fn in g.get("files") or []:
                    stem = norm_id(fn)
                    for base in (info["cg"], info["bg"]):
                        p = base + fn
                        if p in names and stem not in seen:
                            seen.add(stem)
                            out.append((stem, p))
                            break
        cgs = obj.get("cg") if isinstance(obj, dict) else None
        if isinstance(cgs, list):
            for path in cgs:
                base = str(path).split("/")[-1]
                stem = norm_id(base)
                if stem in seen:
                    continue
                for p in (info["cg"] + base, info["bg"] + base):
                    if p in names:
                        seen.add(stem)
                        out.append((stem, p))
                        break
        if out:
            break
    # 2) 兜底：目录下所有图
    if not out:
        for n in names:
            if info["cg"] and n.startswith(info["cg"]) and n.lower().endswith(IMG_EXT):
                stem = norm_id(n.split("/")[-1])
                if stem not in seen:
                    seen.add(stem)
                    out.append((stem, n))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rpk")
    ap.add_argument("out")
    ap.add_argument("--title", default="")
    ap.add_argument("--max-pages", type=int, default=0)
    a = ap.parse_args()

    src = Path(a.rpk)
    out = Path(a.out)
    z, d = open_src(src)
    names = set(list_files(z, d))
    info = detect(z, d, names)
    print("layout:", info)

    # 标题
    title = a.title
    for mf in ("manifest.json", "manifest-watch.json"):
        if mf in names:
            try:
                title = title or json.loads(read_text(z, d, mf)).get("name", "")
            except Exception:
                pass

    # 全屏 UI 资源
    for sub in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    raw, speakers = parse_scripts(z, d, info, names)
    ids = sorted(raw)
    if a.max_pages:
        ids = ids[: a.max_pages]
    print("pages:", len(ids), "range", ids[0] if ids else 0, "-", ids[-1] if ids else 0)

    # 缺页占位
    items: list[tuple[float, dict]] = []
    last_bg = ""
    for pid in ids:
        if items and isinstance(items[-1][0], int) and pid > items[-1][0] + 1:
            items.append((items[-1][0] + 0.5, {
                "b": last_bg or "black",
                "t": f"（原包缺少 {items[-1][0] + 1}-{pid - 1} 共 {pid - items[-1][0] - 1} 页）",
            }))
        v = raw[pid]
        if v.get("b"):
            last_bg = norm_id(v["b"]).split("/")[-1]
        items.append((pid, v))

    # 立绘
    chara_names = sorted({n.split("/")[-1] for n in names
                          if info["chara"] and n.startswith(info["chara"]) and n.lower().endswith(IMG_EXT)})
    chara_stems = {norm_id(x) for x in chara_names}
    def _base(s: str) -> str:
        s = str(s).split("?")[0].split("@")[0]
        s = re.sub(r"[_-]?\d+$", "", s)
        return s.split("_")[0].strip()

    def _num(s: str) -> int:
        m = re.search(r"(\d+)$", str(s).split("?")[0].split("@")[0])
        return int(m.group(1)) if m else 0

    by_base = collections.defaultdict(list)
    for stem in chara_stems:
        by_base[_base(stem)].append((_num(stem), stem))

    def fallback(missing: str) -> str:
        if missing in chara_stems:
            return missing
        cand = by_base.get(_base(missing)) or []
        if cand:
            num = _num(missing)
            return min(cand, key=lambda x: abs(x[0] - num))[1]
        return ""

    crefs: set[str] = set()
    for v in raw.values():
        if v.get("c"):
            crefs.add(norm_id(v["c"]).split("/")[-1])
    actual: dict[str, str] = {}
    for ref in crefs:
        if ref in chara_stems:
            actual[ref] = ref
        else:
            fb = fallback(ref)
            if fb:
                actual[ref] = fb
    for stem in sorted(set(actual.values())):
        p = next((n for n in names if n.endswith("/" + stem + ".png")), None)
        if p:
            (out / "images/chara" / f"{safe(stem)}.png").write_bytes(read_bytes(z, d, p))
    chara_out = {ref: safe(st) for ref, st in actual.items()}

    # 背景
    bg_paths = [n for n in names if info["bg"] and n.startswith(info["bg"]) and n.lower().endswith(IMG_EXT)]
    backgrounds = []
    for p in bg_paths:
        fn = p.split("/")[-1]
        (out / "images/bg" / fn).write_bytes(read_bytes(z, d, p))
        backgrounds.append({"id": norm_id(fn), "image": f"images/bg/{fn}", "title": norm_id(fn)})

    # CG
    cgs = cg_list(z, d, info, names)
    cg_out = []
    for i, (stem, p) in enumerate(cgs, 1):
        fn = p.split("/")[-1]
        dst = out / "images/cg" / fn
        if not dst.exists():
            dst.write_bytes(read_bytes(z, d, p))
        cg_out.append({"id": stem, "image": f"images/cg/{fn}", "order": i, "title": stem})

    # 角色表
    characters = []
    for stem in sorted(set(actual.values())):
        nm = speakers[stem].most_common(1)[0][0] if speakers.get(stem) else stem
        characters.append({"id": safe(stem), "name": nm, "image": f"images/chara/{safe(stem)}.png"})

    # 分段
    segments, start = [], 0
    for i, (pid, v) in enumerate(items):
        if v.get("co") or (i - start + 1) >= 500 or i == len(items) - 1:
            segments.append(items[start:i + 1])
            start = i + 1
    node_of = {}
    for si, seg in enumerate(segments, 1):
        for li, (pid, v) in enumerate(seg):
            if isinstance(pid, int):
                node_of[pid] = (f"chunk{si}", li)

    index_nodes = []
    for si, seg in enumerate(segments, 1):
        nid = f"chunk{si}"
        lines = []
        for pid, v in seg:
            lines.append({
                "speaker": v.get("s") or "",
                "text": v.get("t") or "",
                "bg": norm_id(v.get("b") or "").split("/")[-1],
                "chara": chara_out.get(norm_id(v.get("c") or "").split("/")[-1], ""),
                "cg": norm_id(v.get("cg") or "").split("/")[-1],
                "scale": 1 if str(v.get("z")) == "s" else 2 if str(v.get("z")) == "l" else 0,
            })
        choices = []
        last = seg[-1][1]
        if last.get("co"):
            for n in range(1, 6):
                txt, tgt = last.get(f"c{n}"), last.get(f"c{n}t")
                if not txt or tgt is None:
                    continue
                try:
                    tp = int(tgt)
                except Exception:
                    continue
                loc = node_of.get(tp)
                if loc:
                    choices.append({"text": txt, "next": f"{loc[0]}#{loc[1]}"})
        node = {"id": nid, "title": f"第{si}段", "bg": lines[0]["bg"] if lines else "",
                "lineCount": len(lines), "next": f"chunk{si+1}" if si < len(segments) else ""}
        if choices:
            node["choices"] = choices
            node["next"] = ""
        index_nodes.append(node)
        (out / "scripts" / f"{nid}.json").write_text(
            json.dumps({"lines": lines}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # UI
    for cand, dst in [("common/title_bg.png", "images/ui/title_bg.png"),
                      ("common/logo.png", "images/ui/logo.png"),
                      ("pages/detail/board.png", "images/ui/board.png"),
                      ("common/back.png", "images/ui/back.png"),
                      ("common/go.png", "images/ui/go.png")]:
        if cand in names:
            (out / dst).parent.mkdir(parents=True, exist_ok=True)
            (out / dst).write_bytes(read_bytes(z, d, cand))

    manifest = {
        "title": title or "Galgame",
        "subtitle": "小米手环移植版 · Android 小屏",
        "version": "1.0.0",
        "startNode": "chunk1",
        "theme": {"background": "#F7F4EF", "surface": "#FFFFFF", "surfaceAlt": "#F0E6D2",
                  "accent": "#8FA8C8", "text": "#232525", "muted": "#6B7280",
                  "danger": "#C05050", "cornerDp": 12},
        "typography": {"textSp": 15, "speakerSp": 14, "minTextSp": 14, "maxTextSp": 20, "lineHeight": 1.3},
        "entry": {"buttons": [
            {"id": "start", "label": "开始游戏", "icon": "", "action": "start"},
            {"id": "continue", "label": "从上次开始", "icon": "", "action": "continue"},
            {"id": "save", "label": "读取存档", "icon": "", "action": "save"},
            {"id": "more", "label": "更多", "icon": "", "action": "more"},
        ]},
        "save": {"slots": 5, "thumbnail": True},
        "gestures": {"tap": "nextPage", "longPress": "clearText", "swipeLeft": "none",
                     "swipeRight": "prevPage", "swipeUp": "none", "swipeDown": "menu"},
    }
    saves = {"slots": 5, "fields": [
        {"key": "time", "label": "时间", "enabled": True},
        {"key": "nodeTitle", "label": "进度", "enabled": True},
        {"key": "thumbnail", "label": "缩略图", "enabled": True}],
        "thumbnail": True, "autoSave": False}

    for name, obj in [("manifest.json", manifest), ("saves.json", saves),
                      ("characters.json", {"characters": characters}),
                      ("backgrounds.json", {"backgrounds": backgrounds}),
                      ("cg.json", {"cg": cg_out}),
                      ("script-index.json", {"start": "chunk1", "nodes": index_nodes})]:
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"segments={len(segments)} choices={sum(1 for n in index_nodes if n.get('choices'))} "
          f"chars={len(characters)} bg={len(backgrounds)} cg={len(cg_out)}")
    print("lines:", sum(n["lineCount"] for n in index_nodes))
    print("OUT", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
