# -*- coding: utf-8 -*-
"""RPK → Android pack 转换器（A 档：剧本是明文 txt 的那几部）。

支持三种剧本形态：
  scriptdata   {"1": {"b","s","t","c","cg"}}        飞鸟会长完整版 / senrenbanka
  story_chunks [{"background","characters":[{image}],"cgImage","dialogues":[]}]   难道你是gal高手
  dialogues    [{"background","dialogues":[{character,text}]}]                    完蛋！我被男同学包围了

图片只抽被剧本引用到的，文件名统一 ASCII 化（非 ASCII → a<md5前12>，同步改写引用）。
"""
import hashlib, io, json, os, re, shutil, sys, zipfile, collections

def ascii_name(name):
    base, ext = os.path.splitext(name)
    if all(ord(c) < 128 for c in name):
        return name
    h = hashlib.md5(name.encode("utf-8")).hexdigest()[:12]
    return f"a{h}{ext.lower()}"

def basename(p):
    if isinstance(p, dict):
        p = p.get("image") or p.get("img") or p.get("path") or ""
    if not isinstance(p, str):
        return ""
    return p.replace("\\", "/").rstrip("/").split("/")[-1]

class Rpk:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self.names = self.z.namelist()
        self.by_base = collections.defaultdict(list)
        for n in self.names:
            if n.endswith("/"):
                continue
            self.by_base[basename(n).lower()].append(n)

    def find(self, ref, hints=(".png", ".jpg", ".jpeg", ".webp")):
        """按 basename 找 rpk 内路径。"""
        if isinstance(ref, dict):
            ref = ref.get("image") or ref.get("img") or ref.get("path") or ""
        if not ref or not isinstance(ref, str):
            return None
        b = basename(ref).lower()
        cands = self.by_base.get(b)
        if cands:
            for c in cands:
                if c.lower().endswith(hints):
                    return c
            return cands[0]
        # 去掉扩展名再试（有些脚本引用不带后缀）
        stem = os.path.splitext(b)[0]
        for k, v in self.by_base.items():
            if os.path.splitext(k)[0] == stem and k.endswith(hints):
                return v[0]
        return None

    def read(self, path):
        return self.z.read(path)


def new_pack(out, title, subtitle, theme=None):
    if os.path.exists(out):
        shutil.rmtree(out)
    for d in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    return out


def write_manifest(out, title, subtitle, total_pages):
    man = {
        "title": title,
        "subtitle": subtitle,
        "version": "1.0.0",
        "startNode": "chunk1",
        "theme": {
            "background": "#F7F4EF", "surface": "#FFFFFF", "surfaceAlt": "#F0E6D2",
            "accent": "#8FA8C8", "text": "#232525", "muted": "#6B7280",
            "danger": "#C05050", "cornerDp": 12,
        },
        "typography": {"textSp": 15, "speakerSp": 14, "minTextSp": 14,
                       "maxTextSp": 20, "lineHeight": 1.3},
        "entry": {"buttons": [
            {"id": "start", "label": "开始游戏", "icon": "", "action": "start"},
            {"id": "continue", "label": "从上次开始", "icon": "", "action": "continue"},
            {"id": "save", "label": "读取存档", "icon": "", "action": "save"},
            {"id": "more", "label": "更多", "icon": "", "action": "more"},
        ]},
        "save": {"slots": 5, "thumbnail": True},
    }
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "saves.json"), "w", encoding="utf-8") as f:
        json.dump({"slots": 5, "fields": [
            {"key": "time", "label": "时间", "enabled": True},
            {"key": "nodeTitle", "label": "进度", "enabled": True},
        ], "thumbnail": True}, f, ensure_ascii=False)


def emit(out, lines, chunk_size=500, title=""):
    """把逐行数据写成 chunk + index。"""
    chunks = []
    for i in range(0, len(lines), chunk_size):
        part = lines[i:i + chunk_size]
        cid = f"chunk{len(chunks) + 1}"
        chunks.append((cid, part))
    nodes = []
    for i, (cid, part) in enumerate(chunks):
        first_bg = next((ln["bg"] for ln in part if ln.get("bg")), None)
        with open(os.path.join(out, "scripts", cid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"lines": part}, f, ensure_ascii=False, separators=(",", ":"))
        nodes.append({
            "id": cid, "title": f"第{i+1}段", "bg": first_bg,
            "lineCount": len(part),
            "next": chunks[i + 1][0] if i + 1 < len(chunks) else None,
        })
    with open(os.path.join(out, "script-index.json"), "w", encoding="utf-8") as f:
        json.dump({"start": chunks[0][0] if chunks else "chunk1", "nodes": nodes},
                  f, ensure_ascii=False, separators=(",", ":"))
    return len(chunks)


def emit_tables(out, bgs, chs, cgs):
    with open(os.path.join(out, "backgrounds.json"), "w", encoding="utf-8") as f:
        json.dump({"backgrounds": bgs}, f, ensure_ascii=False)
    with open(os.path.join(out, "characters.json"), "w", encoding="utf-8") as f:
        json.dump({"characters": chs}, f, ensure_ascii=False)
    with open(os.path.join(out, "cg.json"), "w", encoding="utf-8") as f:
        json.dump({"cg": cgs}, f, ensure_ascii=False)


def save_img(rpk, src, out, sub):
    """把 rpk 内图片写到 pack/images/<sub>/<ascii 名>，返回 ascii 文件名。"""
    name = ascii_name(basename(src))
    dst = os.path.join(out, "images", sub, name)
    if not os.path.exists(dst):
        with open(dst, "wb") as f:
            f.write(rpk.read(src))
    return name


# ---------------- 各作品适配器 ----------------

def build_scriptdata(rpk, out, title, subtitle, script_files, bg_prefixes, cg_prefixes,
                     chara_prefixes=()):
    bgs, cgs, chs = {}, {}, {}
    lines = []
    page = 0
    for sf in script_files:
        d = json.loads(rpk.read(sf).decode("utf-8"))
        for k in sorted(d, key=lambda x: int(x) if str(x).isdigit() else 0):
            v = d[k]
            page += 1
            text = (v.get("t") or "").strip()
            if not text:
                continue
            sp = (v.get("s") or "").strip()
            bgref = v.get("b") or ""
            cgref = v.get("cg") or ""
            cref = v.get("c") or ""

            bg = None
            if bgref:
                src = rpk.find(bgref, bg_prefixes) if bg_prefixes else rpk.find(bgref)
                if src:
                    name = save_img(rpk, src, out, "bg")
                    bgs.setdefault(os.path.splitext(basename(src))[0],
                                   {"id": os.path.splitext(basename(src))[0],
                                    "image": f"images/bg/{name}",
                                    "title": os.path.splitext(basename(src))[0]})
                    bg = os.path.splitext(basename(src))[0]

            cg = None
            if cgref:
                src = rpk.find(cgref, cg_prefixes) if cg_prefixes else rpk.find(cgref)
                if src:
                    name = save_img(rpk, src, out, "cg")
                    cid = os.path.splitext(basename(src))[0]
                    if cid not in cgs:
                        cgs[cid] = {"id": cid, "image": f"images/cg/{name}",
                                    "order": len(cgs) + 1, "title": cid}
                    cg = cid

            chara = None
            if cref and sp:
                # c 形如 body?face=b0015h 或 单张图名
                body = cref.split("?")[0]
                src = rpk.find(body + ".png", chara_prefixes) or rpk.find(body, chara_prefixes) \
                    if chara_prefixes else rpk.find(body)
                if src:
                    name = save_img(rpk, src, out, "chara")
                    cid = os.path.splitext(basename(src))[0]
                    chs.setdefault(sp, {"id": sp, "name": sp,
                                        "image": f"images/chara/{name}"})
                    chara = sp

            lines.append({"speaker": sp, "text": text, "bg": bg,
                          "chara": chara, "cg": cg, "scale": 0})
    n = emit(out, lines)
    write_manifest(out, title, subtitle, len(lines))
    emit_tables(out, list(bgs.values()), list(chs.values()), list(cgs.values()))
    return len(lines), n, len(bgs), len(chs), len(cgs)


def build_story_chunks(rpk, out, title, subtitle, chunk_files, img_root="/common/images/"):
    bgs, cgs, chs = {}, {}, {}
    lines = []
    for sf in chunk_files:
        arr = json.loads(rpk.read(sf).decode("utf-8"))
        for item in arr:
            bg = None
            bimg = item.get("background") or ""
            if bimg:
                src = rpk.find(bimg)
                if src:
                    name = save_img(rpk, src, out, "bg")
                    bid = os.path.splitext(basename(src))[0]
                    bgs.setdefault(bid, {"id": bid, "image": f"images/bg/{name}", "title": bid})
                    bg = bid
            cg = None
            cimg = item.get("cgImage") or ""
            if cimg:
                src = rpk.find(cimg)
                if src:
                    name = save_img(rpk, src, out, "cg")
                    cid = os.path.splitext(basename(src))[0]
                    if cid not in cgs:
                        cgs[cid] = {"id": cid, "image": f"images/cg/{name}",
                                    "order": len(cgs) + 1, "title": cid}
                    cg = cid
            # 每场最多一个立绘：取 characters 里 slot=center 的第一个
            chara = None
            for c in (item.get("characters") or []):
                src = rpk.find(c.get("image") or "")
                if src:
                    name = save_img(rpk, src, out, "chara")
                    key = c.get("key") or os.path.splitext(basename(src))[0]
                    chs.setdefault(key, {"id": key, "name": key,
                                         "image": f"images/chara/{name}"})
                    chara = key
                    break
            for d in (item.get("dialogues") or []):
                text = (d.get("text") or "").strip()
                if not text:
                    continue
                sp = (d.get("character") or "").strip()
                lines.append({"speaker": sp, "text": text, "bg": bg,
                              "chara": chara if sp else None, "cg": cg, "scale": 0})
    n = emit(out, lines)
    write_manifest(out, title, subtitle, len(lines))
    emit_tables(out, list(bgs.values()), list(chs.values()), list(cgs.values()))
    return len(lines), n, len(bgs), len(chs), len(cgs)


def build_dialogues(rpk, out, title, subtitle, script_files):
    bgs, cgs, chs = {}, {}, {}
    lines = []
    for sf in script_files:
        arr = json.loads(rpk.read(sf).decode("utf-8"))
        for item in arr:
            bg = None
            bimg = item.get("background") or ""
            if bimg:
                src = rpk.find(bimg)
                if src:
                    name = save_img(rpk, src, out, "bg")
                    bid = os.path.splitext(basename(src))[0]
                    bgs.setdefault(bid, {"id": bid, "image": f"images/bg/{name}", "title": bid})
                    bg = bid
            for d in (item.get("dialogues") or []):
                text = (d.get("text") or "").strip()
                if not text:
                    continue
                sp = (d.get("character") or "").strip()
                lines.append({"speaker": sp, "text": text, "bg": bg,
                              "chara": None, "cg": None, "scale": 0})
    n = emit(out, lines)
    write_manifest(out, title, subtitle, len(lines))
    emit_tables(out, list(bgs.values()), list(chs.values()), list(cgs.values()))
    return len(lines), n, len(bgs), len(chs), len(cgs)


if __name__ == "__main__":
    print("用 run_batch_a.py 调用，不要直接跑")
