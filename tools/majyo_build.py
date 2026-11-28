# -*- coding: utf-8 -*-
"""魔女的夜宴移植：剧本在 common/scn/*.ks.txt（KiriKiri 指令数组，明文中文）。

指令码：0/6 标签 · 1 章节标题 · 2 背景 · 3 对话[说话人,台词] · 4 选项 · 5 CG
剧本里没有立绘指令（原版就是「背景 + 文字 + CG」形式），所以不做立绘合成。

用法: python majyo_build.py
"""
import hashlib, json, os, re, shutil, sys, zipfile

RPK = r"D:\dsh\qqyd_rpk\cn.sabbatofthewitch.qihe.release.2.0 (4).rpk"
OUT = r"D:\dsh\packs\majyo"


def ascii_name(name):
    if all(ord(c) < 128 for c in name):
        return name
    return "a" + hashlib.md5(name.encode("utf-8")).hexdigest()[:12]


def main():
    z = zipfile.ZipFile(RPK)
    names = z.namelist()
    idx = {}
    for n in names:
        if n.endswith("/"):
            continue
        idx.setdefault(os.path.basename(n), n)

    scn = sorted(n for n in names if n.startswith("common/scn/") and n.endswith(".txt"))

    # CG 别名表：ev101aa -> /common/ev/ev101.png（1209 个别名对应 92 张图）
    ev_alias = {}
    try:
        rm = json.loads(z.read("common/runtime/resource-manifest.txt").decode("utf-8"))
        for k, v in (rm.get("paths", {}).get("ev") or {}).items():
            ev_alias[k] = v.lstrip("/").replace("common/", "")
    except Exception:
        pass
    print("CG 别名", len(ev_alias))

    # 立绘：sd 表里指向 /common/sd/*_body.png 的是立绘，face 表提供表情层（同尺寸直接叠加）
    sd_map = {}
    face_pool = []
    try:
        for k, v in (rm.get("paths", {}).get("sd") or {}).items():
            sd_map[k] = v.lstrip("/").replace("common/", "")
        fm = json.loads(z.read("common/runtime/character-face-map.txt").decode("utf-8"))
        face_pool = sorted({os.path.basename(v) for v in fm.values()})
    except Exception:
        pass
    # sd 表只映射到极少数 body，真正的 body 池是 sd 目录里全部 *_body.png
    body_pool = sorted({os.path.basename(n) for n in names if "/sd/" in n and "_body.png" in n})
    print("立绘指令", sum(1 for v in sd_map.values() if "_body.png" in v),
          "/ body 池", len(body_pool), "/ face 池", len(face_pool))

    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    for d in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)

    def make_chara(key, body_rel):
        import hashlib as _h
        # 原包 sd 短码只指向 1 张 body，按 key 哈希从 45 张 body 池里挑，视觉上有区分
        if body_pool:
            bfn = body_pool[int(_h.md5(key.encode()).hexdigest(), 16) % len(body_pool)]
        else:
            bfn = os.path.basename(body_rel)
        src = idx.get(bfn)
        if not src:
            return None
        out_name = ascii_name("ch_" + bfn.replace("_body.png", "") + ".png")
        dst = os.path.join(OUT, "images", "chara", out_name)
        if not os.path.exists(dst):
            try:
                from PIL import Image as _I
                import io as _io
                bi = _I.open(_io.BytesIO(z.read(src))).convert("RGBA")
                # face 层：按 body 名固定挑一张（原包没有 sd 短码到 face 的映射）
                if face_pool:
                    fi_name = face_pool[int(_h.md5(bfn.encode()).hexdigest(), 16) % len(face_pool)]
                    fsrc = idx.get(fi_name)
                    if fsrc:
                        fi = _I.open(_io.BytesIO(z.read(fsrc))).convert("RGBA")
                        if fi.size != bi.size:
                            fi = fi.resize(bi.size, _I.LANCZOS)
                        bi = bi.copy()
                        bi.alpha_composite(fi, (0, 0))
                bi.save(dst, "PNG", optimize=True)
            except Exception:
                return None
        chs.setdefault(key, {"id": key, "name": key, "image": f"images/chara/{out_name}"})
        return out_name

    def save(base, sub, exts=(".png", ".jpg", ".webp")):
        if base in ev_alias:                     # CG 别名 -> 真实文件名
            real = os.path.basename(ev_alias[base])
            base = os.path.splitext(real)[0]
        elif base in sd_map:                     # sd 短码 -> ev 图 或 body
            real = os.path.basename(sd_map[base])
            base = os.path.splitext(real)[0]
        for e in exts:
            src = idx.get(base + e)
            if src:
                fn = ascii_name(base + e)
                dst = os.path.join(OUT, "images", sub, fn)
                if not os.path.exists(dst):
                    with open(dst, "wb") as f:
                        f.write(z.read(src))
                return fn
        return None

    bgs, cgs, chs = {}, {}, {}
    lines = []
    order = 0
    cur_bg = None
    cur_chara = None
    chapters = []
    missing_bg = set()
    missing_cg = set()

    for sf in scn:
        try:
            arr = json.loads(z.read(sf).decode("utf-8"))
        except Exception:
            continue
        for item in arr:
            if not isinstance(item, list) or not item:
                continue
            code = item[0]
            if code == 2:                              # 背景
                name = item[1] if len(item) > 1 else None
                if not name:
                    continue
                fn = save(name, "bg")
                if fn:
                    key = name
                    bgs.setdefault(key, {"id": key, "image": f"images/bg/{fn}", "title": key})
                    cur_bg = key
                else:
                    missing_bg.add(name)
            elif code == 5:                            # CG 或 立绘
                name = item[1] if len(item) > 1 else None
                if not name:
                    continue
                body_rel = sd_map.get(name, "")
                if "_body.png" in body_rel:            # 立绘
                    fn = make_chara(name, body_rel)
                    if fn:
                        cur_chara = name
                        lines.append({"speaker": "", "text": "", "bg": cur_bg,
                                      "chara": name, "cg": None, "scale": 0})
                        continue
                    continue
                fn = save(name, "cg")
                if fn:
                    if name not in cgs:
                        order += 1
                        cgs[name] = {"id": name, "image": f"images/cg/{fn}",
                                     "order": order, "title": name}
                    lines.append({"speaker": "", "text": "", "bg": cur_bg,
                                  "chara": None, "cg": name, "scale": 0})
                else:
                    missing_cg.add(name)
            elif code == 3:                            # 对话
                sp = (item[0 + 1] or "").strip() if len(item) > 1 else ""
                text = (item[2] or "").strip() if len(item) > 2 else ""
                if not text:
                    continue
                lines.append({"speaker": sp, "text": text, "bg": cur_bg,
                              "chara": cur_chara if sp else None, "cg": None, "scale": 0})
            elif code == 1:                            # 章节标题
                t = (item[1] if len(item) > 1 else "") or ""
                if t.strip():
                    chapters.append(t.strip())

    # 去掉全空的 CG 占位行（只有 cg 没文字的行保留，用于显示 CG）
    lines = [ln for ln in lines if ln["text"] or ln["cg"]]

    CH = 500
    chunks = [lines[i:i + CH] for i in range(0, len(lines), CH)]
    nodes = []
    for i, part in enumerate(chunks):
        cid = f"chunk{i+1}"
        with open(os.path.join(OUT, "scripts", cid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"lines": part}, f, ensure_ascii=False, separators=(",", ":"))
        nodes.append({"id": cid, "title": f"第{i+1}段",
                      "bg": next((l["bg"] for l in part if l.get("bg")), None),
                      "lineCount": len(part),
                      "next": f"chunk{i+2}" if i + 1 < len(chunks) else None})
    json.dump({"start": "chunk1", "nodes": nodes},
              open(os.path.join(OUT, "script-index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    man = {
        "title": "魔女的夜宴", "subtitle": "小米手环移植版 · Android 小屏", "version": "1.0.0",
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
    }
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"slots": 5, "fields": [{"key": "time", "label": "时间", "enabled": True},
                                      {"key": "nodeTitle", "label": "进度", "enabled": True}],
               "thumbnail": True},
              open(os.path.join(OUT, "saves.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"backgrounds": list(bgs.values())},
              open(os.path.join(OUT, "backgrounds.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"characters": list(chs.values())},
              open(os.path.join(OUT, "characters.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"cg": list(cgs.values())},
              open(os.path.join(OUT, "cg.json"), "w", encoding="utf-8"), ensure_ascii=False)

    print(f"行 {len(lines)} / 块 {len(chunks)} / 背景 {len(bgs)} / CG {len(cgs)} / 章节标题 {len(chapters)}")
    if missing_bg:
        print("  缺背景图:", sorted(missing_bg)[:6], f"(共 {len(missing_bg)})")
    if missing_cg:
        print("  缺CG图:", sorted(missing_cg)[:6], f"(共 {len(missing_cg)})")
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
    print(f"pack {size/1048576:.1f} MB -> {OUT}")


if __name__ == "__main__":
    main()
