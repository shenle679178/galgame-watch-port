# -*- coding: utf-8 -*-
"""A 档批量转换：把 3 部"剧本明文"的未移植 RPK 转成 pack。
  1) 完蛋！我被男同学包围了   com.SurroundedByBoys.ec.gsc
  2) 难道你是gal高手！？      cn.galgaoshou.qihe
  3) 飞鸟会长完整版            com.asunabi.kaichou（含 body+face 立绘合成）
"""
import io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import rpk2pack_a as R

RPK_DIR = r"D:\dsh\qqyd_rpk"
PACK_DIR = r"D:\dsh\packs"


def build_surrounded():
    src = os.path.join(RPK_DIR, "com.SurroundedByBoys.ec.gsc.debug.1.0.0.rpk")
    out = R.new_pack(os.path.join(PACK_DIR, "surrounded"), "完蛋！我被男同学包围了", "")
    rpk = R.Rpk(src)
    n = R.build_dialogues(rpk, out, "完蛋！我被男同学包围了", "小米手环移植版 · Android 小屏",
                          ["common/b101.txt"])
    print(f"[surrounded] 行 {n[0]} 块 {n[1]} 背景 {n[2]} 立绘 {n[3]} CG {n[4]}")


def build_galgaoshou():
    src = os.path.join(RPK_DIR, "cn.galgaoshou.qihe.release.1.3 (2).rpk")
    out = R.new_pack(os.path.join(PACK_DIR, "galgaoshou"), "难道你是gal高手！？", "")
    rpk = R.Rpk(src)
    files = sorted((n for n in rpk.names if n.startswith("common/story/chunks/") and n.endswith(".txt")),
                   key=lambda x: int(x.rsplit("-", 1)[-1].split(".")[0]))
    n = R.build_story_chunks(rpk, out, "难道你是gal高手！？", "小米手环移植版 · Android 小屏", files)
    print(f"[galgaoshou] 行 {n[0]} 块 {n[1]} 背景 {n[2]} 立绘 {n[3]} CG {n[4]}")


def build_asunabi():
    """飞鸟会长完整版：body+face 合成立绘。"""
    src = os.path.join(RPK_DIR, "com.asunabi.kaichou.debug.1.0.0.rpk")
    title = "飞鸟会长不肯认输（完整版）"
    out = R.new_pack(os.path.join(PACK_DIR, "asunabi2"), title, "")
    rpk = R.Rpk(src)
    cd = json.loads(rpk.read("common/char_data.txt").decode("utf-8"))
    # 每个 body -> {body_img, faces:{face_name:{img,left,top,w,h}}}
    meta = {}
    for body, node in cd.items():
        one = node.get("1") or next(iter(node.values()))
        b = one.get("body") or {}
        meta[body] = {"body_img": b.get("img") or (body + ".png"),
                      "faces": one.get("faces") or {}}
    files = sorted((n for n in rpk.names if n.startswith("common/script/scriptData") and n.endswith(".txt")),
                   key=lambda x: int(x.replace("common/script/scriptData", "").split(".")[0]))

    bgs, cgs, chs = {}, {}, {}
    lines = []
    made = 0
    cache = {}
    for sf in files:
        d = json.loads(rpk.read(sf).decode("utf-8"))
        for k in sorted(d, key=lambda x: int(x) if str(x).isdigit() else 0):
            v = d[k]
            text = (v.get("t") or "").strip()
            if not text:
                continue
            sp = (v.get("s") or "").strip()
            bg = None
            bref = v.get("b") or ""
            if bref and bref.lower() not in ("white", "black"):
                srcp = rpk.find(bref if "." in bref else bref + ".jpg") or rpk.find(bref if "." in bref else bref + ".png")
                if srcp:
                    name = R.save_img(rpk, srcp, out, "bg")
                    bid = os.path.splitext(os.path.basename(srcp))[0]
                    bgs.setdefault(bid, {"id": bid, "image": f"images/bg/{name}", "title": bid})
                    bg = bid
            chara = None
            cref = (v.get("c") or "").strip()
            if cref:
                body = cref.split("?")[0]
                face = ""
                if "face=" in cref:
                    face = cref.split("face=")[1]
                key = f"{body}__{face}" if face else body
                if key not in cache:
                    cache[key] = compose_chara(rpk, out, body, face, meta)
                    if cache[key]:
                        made += 1
                if cache[key]:
                    chs.setdefault(key, {"id": key, "name": sp or key,
                                         "image": f"images/chara/{cache[key]}"})
                    chara = key
            lines.append({"speaker": sp, "text": text, "bg": bg,
                          "chara": chara, "cg": None, "scale": 0})
    n = R.emit(out, lines)
    R.write_manifest(out, title, "完整版 · Android 小屏", len(lines))
    R.emit_tables(out, list(bgs.values()), list(chs.values()), list(cgs.values()))
    print(f"[asunabi2] 行 {len(lines)} 块 {n} 背景 {len(bgs)} 立绘 {len(chs)}（合成 {made} 张）")


def compose_chara(rpk, out, body, face, meta):
    """把 cimg 的 body 图 + face 图合成一张立绘。"""
    m = meta.get(body)
    if not m:
        return None
    bpath = rpk.find(m["body_img"])
    if not bpath:
        return None
    try:
        body_im = Image.open(io.BytesIO(rpk.read(bpath))).convert("RGBA")
    except Exception:
        return None
    W, H = 336, 480
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(body_im, (0, 40)) if body_im.width <= W and body_im.height <= H - 40 \
        else canvas.alpha_composite(body_im, (0, 0))
    if face and face in m["faces"]:
        f = m["faces"][face]
        fpath = rpk.find(f["img"])
        if fpath:
            try:
                fim = Image.open(io.BytesIO(rpk.read(fpath))).convert("RGBA")
                tw, th = int(round(f["w"])), int(round(f["h"]))
                if tw > 0 and th > 0:
                    fim = fim.resize((tw, th), Image.LANCZOS)
                    canvas.alpha_composite(fim, (int(round(f["left"])), int(round(f["top"]))))
            except Exception:
                pass
    name = R.ascii_name(f"{body}__{face or 'base'}.png")
    dst = os.path.join(out, "images", "chara", name)
    canvas.save(dst, "PNG", optimize=True)
    return name


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "surrounded"):
        build_surrounded()
    if which in ("all", "galgaoshou"):
        build_galgaoshou()
    if which in ("all", "asunabi"):
        build_asunabi()
