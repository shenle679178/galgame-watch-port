# -*- coding: utf-8 -*-
"""命运石之门 / 命运石之门0 移植。

两个关键点：
1. 剧本在 common/story/NN/MM.txt，格式 {"frames":[[说话人,台词,flag,日期,章节,"ch:line"],...],"views":[[图层,...],...]}
2. **文字是 PUA 编码**（0xE000+），必须配 common/sg-original.ttf 字体才能显示 —— 所以 pack 里带字体，
   由 App 用自定义字体渲染（见 GameScreen 的 fontFile 支持）。

图层名 → 图片路径 的映射在 pages/index/index.js 的 `let n={bg0:"05/09.png",...}` 里。

用法: python steins_build.py [steins|steins0]
"""
import hashlib, io, json, os, re, shutil, sys, zipfile

JOBS = {
    "steins": dict(
        rpk=r"D:\dsh\qqyd_rpk\steins-b9.16-release.rpk",
        out=r"D:\dsh\packs\steins",
        title="命运石之门",
    ),
    "steins0": dict(
        rpk=r"D:\dsh\qqyd_rpk\steins0-b9.1-release.rpk",
        out=r"D:\dsh\packs\steins0",
        title="命运石之门0",
    ),
}


def ascii_name(name):
    if all(ord(c) < 128 for c in name):
        return name
    return "a" + hashlib.md5(name.encode("utf-8")).hexdigest()[:12]


def parse_image_map(js):
    """从 index.js 里抓 `xxx:"路径"` 的图片映射对象。"""
    m = re.search(r'let n=\{([^}]{100,})\}', js)
    if not m:
        m = re.search(r'o=\{([^}]{100,})\}', js)
    if not m:
        return {}
    body = m.group(1)
    return dict(re.findall(r'([A-Za-z0-9_\-]+):"([^"]+)"', body))


def main():
    key = sys.argv[1] if len(sys.argv) > 1 else "steins"
    cfg = JOBS[key]
    z = zipfile.ZipFile(cfg["rpk"])
    names = z.namelist()
    idx = {}
    for n in names:
        if not n.endswith("/"):
            idx.setdefault(n, n)
    # 图片在 common/images/（第一作）或 common/img/（0 作）下，映射里的相对路径两种都要试
    base_by_path = {}
    for n in names:
        if n.endswith("/"):
            continue
        for marker in ("/images/", "/img/"):
            if marker in n:
                rel = n.split(marker, 1)[1]
                base_by_path[rel] = n
                break

    # 1) 图片映射
    js = z.read("pages/index/index.js").decode("utf-8", "replace")
    imap = parse_image_map(js)
    print(f"图片映射 {len(imap)} 条")

    # 2) 字体
    out = cfg["out"]
    if os.path.exists(out):
        shutil.rmtree(out)
    for d in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts", "fonts"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    font_src = None
    for f in ("common/sg-original.ttf", "common/font.ttf"):
        if f in names:
            font_src = f
            break
    if font_src:
        with open(os.path.join(out, "fonts", "main.ttf"), "wb") as f:
            f.write(z.read(font_src))
        print("字体:", font_src, z.getinfo(font_src).file_size, "B")

    bgs, chs, cgs = {}, {}, {}
    lines = []
    order = 0

    def save_layer(name, sub="bg"):
        rel = imap.get(name)
        if not rel:
            return None
        src = base_by_path.get(rel)
        if not src:
            return None
        fn = ascii_name(os.path.basename(rel))
        dst = os.path.join(out, "images", sub, fn)
        if not os.path.exists(dst):
            with open(dst, "wb") as f:
                f.write(z.read(src))
        return fn

    story = sorted(n for n in names if re.match(r"common/story/\d+/\d+\.txt$", n))
    print("剧本文件", len(story))
    for sf in story:
        try:
            d = json.loads(z.read(sf).decode("utf-8"))
        except Exception:
            continue
        frames = d.get("frames") or []
        views = d.get("views") or []
        for i, fr in enumerate(frames):
            if not isinstance(fr, list) or len(fr) < 2:
                continue
            speaker = (fr[0] or "").strip()
            text = (fr[1] or "").strip()
            if not text:
                continue
            bg_id = chara_id = None
            # 第一作 views 与 frames 一一对应；0 则是"稀疏视图"，帧里第 3 项才是视图索引
            if len(views) == len(frames):
                view = views[i] if i < len(views) else []
            else:
                vidx = fr[2] if len(fr) > 2 and isinstance(fr[2], int) else 0
                view = views[vidx] if 0 <= vidx < len(views) else []
            for layer in view or []:
                if not layer:
                    continue
                lname = layer[0]
                if lname.startswith("bg"):
                    fn = save_layer(lname)
                    if fn:
                        bg_id = os.path.splitext(fn)[0]
                        bgs.setdefault(bg_id, {"id": bg_id,
                                               "image": f"images/bg/{fn}", "title": lname})
                elif lname.startswith("p") and "_" in lname:
                    fn = save_layer(lname, "chara")
                    if fn:
                        lid = os.path.splitext(fn)[0]
                        chs.setdefault(lid, {"id": lid, "name": lid, "image": f"images/chara/{fn}"})
                        chara_id = lid
            lines.append({"speaker": speaker, "text": text, "bg": bg_id,
                          "chara": chara_id if speaker else None, "cg": None, "scale": 0})

    CH = 500
    chunks = [lines[i:i + CH] for i in range(0, len(lines), CH)]
    nodes = []
    for i, part in enumerate(chunks):
        cid = f"chunk{i+1}"
        with open(os.path.join(out, "scripts", cid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"lines": part}, f, ensure_ascii=False, separators=(",", ":"))
        nodes.append({"id": cid, "title": f"第{i+1}段",
                      "bg": next((l["bg"] for l in part if l.get("bg")), None),
                      "lineCount": len(part),
                      "next": f"chunk{i+2}" if i + 1 < len(chunks) else None})
    json.dump({"start": "chunk1", "nodes": nodes},
              open(os.path.join(out, "script-index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    man = {
        "title": cfg["title"], "subtitle": "小米手环移植版 · Android 小屏", "version": "1.0.0",
        "startNode": "chunk1",
        "font": "fonts/main.ttf",
        "theme": {"background": "#070B14", "surface": "#141C30", "surfaceAlt": "#1D2742",
                  "accent": "#E8C37A", "text": "#F4F7FF", "muted": "#93A0C0",
                  "danger": "#E07A7A", "cornerDp": 12},
        "typography": {"textSp": 15, "speakerSp": 14, "minTextSp": 14, "maxTextSp": 20, "lineHeight": 1.3},
        "entry": {"buttons": [
            {"id": "start", "label": "开始游戏", "icon": "", "action": "start"},
            {"id": "continue", "label": "从上次开始", "icon": "", "action": "continue"},
            {"id": "save", "label": "读取存档", "icon": "", "action": "save"},
            {"id": "more", "label": "更多", "icon": "", "action": "more"}]},
        "save": {"slots": 5, "thumbnail": True},
    }
    json.dump(man, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"slots": 5, "fields": [{"key": "time", "label": "时间", "enabled": True},
                                      {"key": "nodeTitle", "label": "进度", "enabled": True}],
               "thumbnail": True},
              open(os.path.join(out, "saves.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"backgrounds": list(bgs.values())},
              open(os.path.join(out, "backgrounds.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"characters": list(chs.values())},
              open(os.path.join(out, "characters.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"cg": []},
              open(os.path.join(out, "cg.json"), "w", encoding="utf-8"), ensure_ascii=False)

    print(f"行 {len(lines)} / 块 {len(chunks)} / 背景 {len(bgs)} / 立绘 {len(chs)}")
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
    print(f"pack {size/1048576:.1f} MB -> {out}")


if __name__ == "__main__":
    main()
