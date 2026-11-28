# -*- coding: utf-8 -*-
"""新游戏探测：给一部 PC / 安卓 galgame（目录、.rpk、.apk、.zip、.xp3 都行），
判断引擎、剧本载体、立绘形态、图片规格，输出「能不能做 + 走哪条适配器」的报告。

用法: python probe_new_game.py <目录或文件>
"""
import io, json, os, re, sys, zipfile

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
TXT_EXT = (".txt", ".json", ".ks", ".csv", ".tsv")

ENGINE_HINTS = [
    ("KiriKiri", [".xp3", "startup.tjs"]),
    ("Unity", ["data.unity3d", "sharedassets0.assets", "globalgamemanagers", "assembly-csharp.dll"]),
    ("RPG Maker MV/MZ", ["www/js/rpg_core.js", "www/data/", "rmmz_core.js"]),
    ("Ren'Py", [".rpa", "renpy/", "script.rpy"]),
    ("Vela 手表移植版", ["manifest-watch.json", "pages/index/index.jsc", "pages/index/index.js"]),
]


class Src:
    """统一目录 / 压缩包的访问。"""

    def __init__(self, root):
        self.root = root
        self.zip = None
        if os.path.isfile(root) and zipfile.is_zipfile(root):
            self.zip = zipfile.ZipFile(root)
            self.names = [n for n in self.zip.namelist() if not n.endswith("/")]
        else:
            self.names = []
            for r, _, fs in os.walk(root):
                for f in fs:
                    p = os.path.join(r, f)
                    self.names.append(os.path.relpath(p, root).replace("\\", "/"))
        self.names_low = [n.lower() for n in self.names]

    def read(self, name, limit=None):
        if self.zip:
            b = self.zip.read(name)
            return b[:limit] if limit else b
        p = name if os.path.isabs(name) else os.path.join(self.root, name)
        with open(p, "rb") as f:
            return f.read(limit) if limit else f.read()

    def size(self, name):
        if self.zip:
            return self.zip.getinfo(name).file_size
        p = name if os.path.isabs(name) else os.path.join(self.root, name)
        return os.path.getsize(p)


def detect_engine(src):
    hits = []
    for name, hints in ENGINE_HINTS:
        score = sum(1 for h in hints if any(h in n for n in src.names_low))
        if score:
            hits.append((name, score))
    hits.sort(key=lambda x: -x[1])
    return hits[0][0] if hits else "未知"


def detect_script(src):
    cands = []
    for n, low in zip(src.names, src.names_low):
        if not low.endswith(TXT_EXT):
            continue
        try:
            sz = src.size(n)
        except Exception:
            continue
        if 2000 <= sz <= 400000:
            cands.append((abs(sz - 60000), n))
    cands.sort()
    votes, samples = {}, {}
    for _, n in cands[:60]:
        try:
            raw = src.read(n, 6000)
        except Exception:
            continue
        t = None
        for enc in ("utf-8", "gbk", "shift_jis", "utf-16"):
            try:
                t = raw.decode(enc, errors="ignore")
                break
            except Exception:
                continue
        if not t:
            continue
        s = t.lstrip("\ufeff \r\n\t")
        kind = None
        if re.match(r'\{\s*"\d+"\s*:', s):
            kind = "JSON 页表"
        elif s.startswith("[") and '"dialogues"' in s:
            kind = "对话数组"
        elif s.startswith("[") and '"op"' in s:
            kind = "VM 指令流"
        elif s.startswith("[[") and re.search(r"\[\s*[23]\s*,", s):
            kind = "KiriKiri 指令数组"
        elif s.startswith("{"):
            try:
                d = json.loads(s if s.rstrip().endswith("}") else s + "}")
                if isinstance(d, dict) and "frames" in d:
                    kind = "帧表"
            except Exception:
                pass
        if not kind:
            pua = len(re.findall(r"[\ue000-\uf8ff]", s))
            if pua > len(s) * 0.15:          # 超过 15% 才算字体加密（少量特殊符号不算）
                kind = "PUA 字体加密文本"
        if not kind and s.count("\t") > 10:
            kind = "TSV 行"
        if kind:
            votes[kind] = votes.get(kind, 0) + 1
            if kind not in samples:
                samples[kind] = n
            if sum(votes.values()) >= 8:
                break
    if votes:
        best = max(votes.items(), key=lambda x: x[1])
        return best[0], samples.get(best[0])
    return "未知", None


def image_stats(src, limit=150):
    imgs = [n for n, low in zip(src.names, src.names_low) if low.endswith(IMG_EXT)]
    if not imgs:
        return {"count": 0}
    try:
        from PIL import Image
    except ImportError:
        return {"count": len(imgs)}
    import collections
    sizes, fmts = collections.Counter(), collections.Counter()
    total, ok = 0, 0
    step = max(1, len(imgs) // limit)
    for n in imgs[::step][:limit]:
        try:
            b = src.read(n)
            total += len(b)
            im = Image.open(io.BytesIO(b))
            sizes[im.size] += 1
            fmts[im.format] += 1
            ok += 1
        except Exception:
            pass
    return {"count": len(imgs), "sizes": sizes.most_common(5), "fmts": dict(fmts),
            "avg_kb": round(total / max(1, ok) / 1024)}


ADVICE = {
    "JSON 页表": "build_pack.py（页表适配器，字段 b/s/t/c/cg/co）",
    "对话数组": "build_pack_story.py（[{background,dialogues:[{character,text}]}]）",
    "KiriKiri 指令数组": "majyo_build.py（指令码 2=背景 3=对话 5=CG或立绘 4=选项）",
    "帧表": "steins_build.py（frames/views 对应；views 稀疏时用帧里的视图索引）",
    "TSV 行": "build_pack_tsv.py",
    "VM 指令流": "build_pack_summer.py（op: text/image/jumpScene/if 等）",
    "PUA 字体加密文本": "必须连 ttf 一起提取（pack 里加 font 字段，App 用自定义字体渲染）",
}


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else ""
    if not root or not os.path.exists(root):
        print("用法: python probe_new_game.py <游戏目录或 .rpk/.apk/.zip>"); return
    src = Src(root)
    print(f"探测: {root}")
    print(f"条目: {len(src.names)}")
    if src.zip:
        print("（按压缩包直接读内部，无需解包）")

    engine = detect_engine(src)
    kind, sample = detect_script(src)
    st = image_stats(src)
    print(f"\n引擎: {engine}")
    print(f"剧本载体: {kind}" + (f"   样例 {sample}" if sample else ""))
    if st.get("count"):
        print(f"图片: {st['count']} 张，常见尺寸 {st['sizes']}，格式 {st['fmts']}，平均 {st['avg_kb']} KB")
    else:
        print("图片: 0 张（可能资源在别的包里）")

    print("\n=== 建议 ===")
    print("剧本 →", ADVICE.get(kind, "需要人工确认（把某个 txt 前 500 字节发我）"))
    if engine == "Unity":
        print("素材 → AssetStudio / UnityPy 导出 Sprite+Texture2D（本机已有 UnityPy 1.25.4 + TypeTreeGeneratorAPI）")
    elif engine == "KiriKiri":
        print("素材 → GARbro 解 .xp3；立绘常按角色目录，`.ks` 里是 [2,背景][3,说话人,台词]")
    elif engine == "Ren'Py":
        print("素材 → rpatool 解 .rpa，unrpyc 反编译 .rpyc")
    elif engine == "RPG Maker MV/MZ":
        print("素材 → 直接读 www/data/*.json；.rpgmvp 去掉 16 字节头再按 png 解")
    elif engine == "Vela 手表移植版":
        print("素材 → 直接 zip 解出 common/，走 rpk2pack 流程")
    print("流水线 → probe → 提取 → build_* → fix_pack_media/chara/bg/cg → routes_v5 → audit_apk → build_apk")


if __name__ == "__main__":
    main()
