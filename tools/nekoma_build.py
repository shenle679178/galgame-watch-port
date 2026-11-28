# -*- coding: utf-8 -*-
"""猫町夜话移植：剧本内嵌在 pages/index/index.js 的 JS 数组里（unquoted keys），
先把它转成 JSON，再按 500 行切块，抽 bg/chara/cg。

用法: python nekoma_build.py
"""
import hashlib, io, json, os, re, shutil, sys, zipfile

RPK = r"D:\dsh\qqyd_rpk\cn.mcpotato1123.nekomachi.release.1.0.1.rpk"
OUT = r"D:\dsh\packs\nekoma"
MAX_W = 336


def js_to_json(s):
    """把 JS 对象字面量转 JSON：只给"紧跟冒号的裸标识符"加引号，字符串内容不动。"""
    out = []
    i, n = 0, len(s)
    instr = None
    while i < n:
        c = s[i]
        if instr:
            if c == "\\":
                out.append(s[i:i + 2]); i += 2; continue
            if c == instr:
                out.append('"'); instr = None; i += 1; continue
            out.append(c); i += 1; continue
        if c in ('"', "'"):
            instr = c; out.append('"'); i += 1; continue
        if c.isalpha() or c == "_":
            j = i
            while j < n and (s[j].isalnum() or s[j] == "_"):
                j += 1
            word = s[i:j]
            k = j
            while k < n and s[k] in " \t\r\n":
                k += 1
            if k < n and s[k] == ":":
                out.append('"%s"' % word)
            else:
                out.append(word)
            i = j; continue
        out.append(c); i += 1
    return "".join(out)


def fix_escapes(s):
    """JS 的 \\xb7 之类还原成字符。"""
    return re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), s)


def ascii_name(name):
    if all(ord(c) < 128 for c in name):
        return name
    return "a" + hashlib.md5(name.encode("utf-8")).hexdigest()[:12]


def main():
    z = zipfile.ZipFile(RPK)
    js = z.read("pages/index/index.js").decode("utf-8", "replace")
    # 剧本是 webpack 分块的，数组被拆散：直接逐个抓 {id:"cX-YY" ...} 对象
    scenes_raw = []
    i = 0
    while True:
        m = re.search(r'\{id:"(c\d+-\d+)"', js[i:])
        if not m:
            break
        start = i + m.start()
        depth = 0
        instr = None
        j = start
        while j < len(js):
            c = js[j]
            if instr:
                if c == "\\":
                    j += 2
                    continue
                if c == instr:
                    instr = None
            else:
                if c in ('"', "'"):
                    instr = c
                elif c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        break
            j += 1
        scenes_raw.append(js[start:j + 1])
        i = j + 1

    seen = set()
    data = []
    for raw in scenes_raw:
        try:
            obj = json.loads(js_to_json(fix_escapes(raw)))
        except Exception:
            continue
        sid = obj.get("id")
        if sid and sid not in seen:
            seen.add(sid)
            data.append(obj)
    data.sort(key=lambda o: (o.get("chapter", 0), int(str(o.get("id", "0-0")).split("-")[-1])))
    print("场景数", len(data))

    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    for d in ("images/bg", "images/chara", "images/cg", "images/ui", "scripts"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)

    names = z.namelist()
    idx = {os.path.basename(n): n for n in names if not n.endswith("/")}

    def save(kind, fname, sub):
        import shutil as sh
        src = idx.get(fname)
        if not src:
            return None
        dst_name = ascii_name(fname)
        dst = os.path.join(OUT, "images", sub, dst_name)
        if not os.path.exists(dst):
            with open(dst, "wb") as f:
                f.write(z.read(src))
        return dst_name

    bgs, chs, cgs = {}, {}, {}
    lines = []
    order = 0
    for sc in data:
        bgid = None
        if sc.get("bg"):
            fn = save("bg", sc["bg"] + ".png", "bg")
            if fn:
                bgid = sc["bg"]
                bgs.setdefault(bgid, {"id": bgid, "image": f"images/bg/{fn}", "title": bgid})
        cgid = None
        if sc.get("cg"):
            fn = save("cg", sc["cg"] + ".png", "cg")
            if fn:
                cgid = sc["cg"]
                if cgid not in cgs:
                    order += 1
                    cgs[cgid] = {"id": cgid, "image": f"images/cg/{fn}", "order": order, "title": cgid}
        # 场景立绘：取第一个 chars 项
        chara = None
        for c in (sc.get("chars") or []):
            who = c.get("who"); pose = c.get("pose") or "normal"
            key = f"{who}_{pose}"
            fn = save("chara", key + ".png", "chara")
            if fn:
                chs.setdefault(key, {"id": key, "name": who, "image": f"images/chara/{fn}"})
                chara = key
                break
        for ln in (sc.get("lines") or []):
            text = (ln.get("text") or "").strip()
            if not text:
                continue
            who = (ln.get("who") or "").strip()
            # 第一人称 "me" 不显示立绘；其余有名字的显示
            show = chara if who and who != "me" else None
            lines.append({"speaker": "" if who == "me" else who, "text": text,
                          "bg": bgid, "chara": show, "cg": cgid, "scale": 0})

    # 分块
    CH = 500
    nodes = []
    chunks = [lines[i:i + CH] for i in range(0, len(lines), CH)]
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
        "title": "猫町夜话", "subtitle": "小米手环移植版 · Android 小屏", "version": "1.0.0",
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

    print(f"行 {len(lines)} / 块 {len(chunks)} / 背景 {len(bgs)} / 立绘 {len(chs)} / CG {len(cgs)}")
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
    print(f"pack {size/1048576:.1f} MB -> {OUT}")


if __name__ == "__main__":
    main()
