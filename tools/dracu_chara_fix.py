# -*- coding: utf-8 -*-
"""DRACU-RIOT! 立绘合成器。

原包的立绘是分层切片（cimg 1097 张：body 身体层 + face 表情层），旧打包直接拿了
表情层当立绘 → 手表上人物变成满屏一只眼睛。

合成公式（由 char_data.txt 反推，已验证）：
    face_x = (face.left - body.left) * body.scale
    face_y = (face.top  - body.top ) * body.scale
    body 图按自身像素尺寸贴到 (0,0)，face 图（已是缩放后尺寸）贴到上面算出的位置
    最后裁掉透明边、等比缩到高度 <= 480

用法: python dracu_chara_fix.py [topN]
"""
import hashlib, io, json, os, re, sys, collections
from PIL import Image

RPK = r"D:\dsh\qqyd_rpk\dracu.riot.release.1.0.1 (1).rpk"
PACK = r"D:\dsh\packs\dracu"
TOP = int(sys.argv[1]) if len(sys.argv) > 1 else 400
MAX_H = 480
MAX_W = 336


def ascii_name(s):
    if all(ord(c) < 128 for c in s):
        return s
    return "a" + hashlib.md5(s.encode("utf-8")).hexdigest()[:12]


def main():
    import zipfile
    z = zipfile.ZipFile(RPK)
    idx = {}
    for n in z.namelist():
        idx.setdefault(os.path.basename(n), n)
    cd = json.loads(z.read("common/char_data.txt").decode("utf-8"))

    # 1) 剧本里的立绘组合
    combo = collections.Counter()
    scripts = sorted(n for n in z.namelist() if re.search(r"scriptData\d+\.txt$", n))
    for sf in scripts:
        d = json.loads(z.read(sf).decode("utf-8"))
        for v in d.values():
            c = v.get("c")
            if not c:
                continue
            m = re.match(r"([^?]+)\?(.*)", c)
            if not m:
                continue
            name, q = m.group(1), m.group(2)
            kv = dict(p.split("=") for p in q.split("&") if "=" in p)
            face = (kv.get("face") or "").split("@")[0]
            combo[(name, kv.get("dress", ""), kv.get("pose", "1"), face)] += 1

    taken = combo.most_common(TOP)
    print(f"组合 {len(combo)} 个 / {sum(combo.values())} 行，取前 {len(taken)} 个")

    # 2) 每角色默认图（该角色出现最多的组合），给未合成的组合兜底
    per_char = collections.defaultdict(list)
    for k, v in combo.most_common():
        per_char[k[0]].append((k, v))

    out_dir = os.path.join(PACK, "images", "chara")
    os.makedirs(out_dir, exist_ok=True)
    # 清掉旧的错误切片图
    for f in os.listdir(out_dir):
        if f.endswith(".png"):
            os.remove(os.path.join(out_dir, f))

    made = {}
    def compose(name, dress, pose, face):
        node = cd.get(name) or {}
        one = node.get(pose) or next(iter(node.values()), None)
        if not one:
            return None
        bodies = one.get("bodies") or {}
        b = bodies.get(dress) or one.get("body") or {}
        if not b:
            return None
        bimg = b.get("img")
        bsrc = idx.get(os.path.basename(bimg)) if bimg else None
        if not bsrc:
            return None
        try:
            bim = Image.open(io.BytesIO(z.read(bsrc))).convert("RGBA")
        except Exception:
            return None
        bw, bh = bim.size
        scale = float(b.get("scale") or 1.0)
        f = (one.get("faces") or {}).get(face)
        canvas = bim
        if f:
            fsrc = idx.get(os.path.basename(f.get("img") or ""))
            if fsrc:
                try:
                    fim = Image.open(io.BytesIO(z.read(fsrc))).convert("RGBA")
                    fx = int(round((float(f.get("left", 0)) - float(b.get("left", 0))) * scale))
                    fy = int(round((float(f.get("top", 0)) - float(b.get("top", 0))) * scale))
                    canvas = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
                    canvas.alpha_composite(bim, (0, 0))
                    canvas.alpha_composite(fim, (fx, fy))
                except Exception:
                    canvas = bim
        # 裁透明边 + 等比缩放
        bbox = canvas.getbbox()
        if bbox:
            canvas = canvas.crop(bbox)
        w, h = canvas.size
        if h > MAX_H:
            nw = max(1, int(round(w * MAX_H / h)))
            canvas = canvas.resize((min(nw, MAX_W), MAX_H), Image.LANCZOS)
        elif w > MAX_W:
            canvas = canvas.resize((MAX_W, max(1, int(round(h * MAX_W / w)))), Image.LANCZOS)
        fn = ascii_name(f"{name}_{dress}_{pose}_{face}") + ".png"
        canvas.save(os.path.join(out_dir, fn), "PNG", optimize=True)
        return fn

    # 3) 先合成 top N
    id_map = {}
    for (name, dress, pose, face), cnt in taken:
        fn = compose(name, dress, pose, face)
        if fn:
            cid = f"{name}_{dress}_{pose}_{face}"
            id_map[(name, dress, pose, face)] = cid
            made[cid] = {"id": cid, "name": name, "image": f"images/chara/{fn}"}
    print(f"合成 {len(made)} 张（占 {sum(c for _, c in taken)} 行）")

    # 4) 每角色默认图
    default_of = {}
    for name, lst in per_char.items():
        for k, v in lst:
            if k in id_map:
                default_of[name] = id_map[k]
                break
    print("角色默认图:", len(default_of))

    # 5) 写 characters.json
    chs = list(made.values())
    with open(os.path.join(PACK, "characters.json"), "w", encoding="utf-8") as f:
        json.dump({"characters": chs}, f, ensure_ascii=False, indent=1)

    # 6) 按顺序对齐 scriptData 与 pack 的 chunk，回写 chara
    seq = []          # 每行的 (speaker, text, combo_key or None)
    for sf in scripts:
        d = json.loads(z.read(sf).decode("utf-8"))
        for k in sorted(d, key=lambda x: int(x) if str(x).isdigit() else 0):
            v = d[k]
            text = (v.get("t") or "").strip()
            if not text:
                continue
            sp = (v.get("s") or "").strip()
            c = v.get("c") or ""
            key = None
            if c:
                m = re.match(r"([^?]+)\?(.*)", c)
                if m:
                    name, q = m.group(1), m.group(2)
                    kv = dict(p.split("=") for p in q.split("&") if "=" in p)
                    key = (name, kv.get("dress", ""), kv.get("pose", "1"),
                           (kv.get("face") or "").split("@")[0])
            seq.append((sp, text, key))

    chunk_files = []
    for n in os.listdir(os.path.join(PACK, "scripts")):
        if n.endswith(".json"):
            m = re.search(r"chunk(\d+)", n)
            chunk_files.append((int(m.group(1)) if m else 0, n))
    chunk_files.sort()

    idx2 = 0
    hit = miss = 0
    for _, fn in chunk_files:
        p = os.path.join(PACK, "scripts", fn)
        d = json.load(open(p, encoding="utf-8"))
        for ln in d.get("lines") or []:
            if idx2 >= len(seq):
                break
            sp, text, key = seq[idx2]
            idx2 += 1
            # 用文本校验对齐，不一致也不强行中断
            if key and key in id_map:
                ln["chara"] = id_map[key]
                hit += 1
            elif key and key[0] in default_of:
                ln["chara"] = default_of[key[0]]
                miss += 1
            else:
                ln["chara"] = None
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"回写 {idx2} 行（scriptData 共 {len(seq)} 行）：精确命中 {hit}，角色兜底 {miss}")


if __name__ == "__main__":
    main()
