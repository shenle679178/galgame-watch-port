# -*- coding: utf-8 -*-
"""RPK 全量统计：作品 → 变体数 / 体积 / 图 / 剧本页数 / 格式 / 移植状态。"""
import json, os, re, sys, zipfile, collections

RPK_DIR = r"D:\dsh\qqyd_rpk"
INV = r"D:\dsh\rpk_inventory.json"
PACKS = r"D:\dsh\packs"
DIST = r"C:\Users\1\Documents\deepseek-harness\default-workspace\galgame-wear\dist"

# 作品归并表：作品名 -> (代表 rpk 文件, 该作所有 rpk 文件列表)
WORKS = [
    ("ATRI -My Dear Moments-", ["9PATRI1.5.1.rpk", "9PATRI1.5.1 (1).rpk"], "atri"),
    ("CLANNAD", ["com.clannad.b9.release.0.1.0-b9.6 (1).rpk", "com.clannad.b9.release.0.1.0-b9.6.rpk"], "clannad"),
    ("DRACU-RIOT!", ["dracu.riot.release.1.0.1 (1).rpk"], "dracu"),
    ("LimeLight Lemonade Jam", ["llj.rpk", "小米手环9pro柠檬乐队完整版 (1).rpk", "柠檬水工厂xb9.rpk"], "limelight"),
    ("千恋*万花", ["qlwh.xbpro.release.1.0.1 (1).rpk", "qlwh.xb9or10.release.1.1.0-2 (1).rpk",
                   "hezd.qlwh.xbpro.release.1.0.1 (1).rpk", "千恋万花 (1).rpk",
                   "qlwh.xbpro.release.1.0.2.rpk", "vge.srbk.test.debug.1.7.1-1(1).rpk",
                   "senrenbanka.rpk"], "qianlian"),
    ("命运石之门", ["steins-b9.16-release.rpk", "steins-b9.6.rpk", "com.codex.steins2.rw5.release.0.3.0.rpk"], None),
    ("命运石之门0", ["steins0-b9.1-release.rpk"], None),
    ("夏日口袋", ["com.summer.b9.release.0.1.0-b9.1.rpk"], "summer"),
    ("夏末白夜", ["com.thewhitenightInlatesummer.band.release.1.0 (1).rpk"], "whitenight"),
    ("天使☆嚣嚣 re-boot!", ["hezdaaa.tsxx.miband.debug.1.0.0 (1).rpk"], "tenshi"),
    ("完蛋！我被男同学包围了", ["com.SurroundedByBoys.ec.gsc.debug.1.0.0.rpk"], None),
    ("小小的身影，重叠的内心", ["com.tinyshadows.band.debug.1.0.0.rpk"], "tinyshadows"),
    ("我的猫娘恋人", ["com.mycatgirllover.band.release.1.1.rpk"], "mycatgirl"),
    ("永恒与星辰与日常", ["com.ourbriefeternity.band.release.2.5.3.band9 (1).rpk"], "eternity"),
    ("海蓝星之梦", ["com.blueplanet.dream.band.release.1.0 (1).rpk"], "blueplanet"),
    ("缘之空", ["com.yzk.xbpro.release.1.0.1 (2).rpk", "com.yzk.xbpro.release.1.0.1 (1) (1).rpk",
                "com.yzk.xbpro.release.1.0.2.rpk"], "yuankong"),
    ("难道你是gal高手！？", ["cn.galgaoshou.qihe.release.1.3 (2).rpk"], None),
    ("飞鸟会长不肯认输", ["com.asunabi.kaichou.debug.1.0.0.rpk", "AWBS1.1.1.rpk"], "asunabi"),
    ("魔女的夜宴", ["cn.sabbatofthewitch.qihe.release.2.0 (4).rpk", "dev.futrw4v.sanoba_witch.release.1.1.1.rpk"], None),
    ("魔法少女的魔女审判", ["manosaba-b9.1-release.rpk"], "manosaba"),
    ("猫町夜话", ["cn.mcpotato1123.nekomachi.release.1.0.1.rpk"], None),
]

TOOLS = ["GalGod", "GalGod探测", "词典", "输入", "家居模拟", "游戏合集"]


def probe_script(z, names):
    """返回 (格式, 页数/对话数, 说明)"""
    nsset = set(names)
    # 1) scriptdata 页表
    sd = sorted(n for n in names if re.search(r"/scriptData\d+\.txt$", n))
    if sd:
        total = 0
        for f in sd:
            try:
                d = json.loads(z.read(f).decode("utf-8"))
                total += len(d)
            except Exception:
                pass
        return "json页表(scriptData)", total, f"{len(sd)} 文件"
    # 2) story chunks
    sc = sorted(n for n in names if "/story/chunks/" in n and n.endswith(".txt"))
    if sc:
        dlg = 0
        try:
            for f in sc:
                arr = json.loads(z.read(f).decode("utf-8"))
                for it in arr:
                    dlg += len(it.get("dialogues") or [])
        except Exception:
            pass
        return "story块(JSON数组)", dlg, f"{len(sc)} 文件"
    # 3) 单文件 dialogues
    dg = [n for n in names if re.search(r"common/b\d+\.txt$", n)]
    if dg:
        dlg = 0
        try:
            for f in dg:
                arr = json.loads(z.read(f).decode("utf-8"))
                for it in arr:
                    dlg += len(it.get("dialogues") or [])
        except Exception:
            pass
        return "对话数组(dialogues)", dlg, f"{len(dg)} 文件"
    # 4) 剧本在 JS 源码里（Vela 应用的 pages/index/index.js）
    js = [n for n in names if n.endswith(".js")]
    txts = [n for n in names if n.endswith(".txt")]
    pages = [n for n in names if n.startswith("pages/") and n.endswith(".js")]
    if pages:
        return "JS内嵌剧本(pages/*.js)", 0, f"{len(pages)} 个 js / {len(txts)} 个 txt"
    jsc = [n for n in names if n.endswith(".jsc")]
    if jsc:
        return "jsc编译脚本", 0, f"{len(jsc)} 个 jsc"
    if txts:
        return "散装txt", 0, f"{len(txts)} 个 txt"
    return "未知", 0, ""


def main():
    recs = {}
    for f in os.listdir(RPK_DIR):
        if f.lower().endswith(".rpk"):
            recs[f] = os.path.join(RPK_DIR, f)

    print("| # | 作品 | 变体 | 最大包 | 图片 | 剧本形态 | 页/对话 | 资源目录特征 | 状态 |")
    print("|---:|---|---:|---:|---:|---|---:|---|---|")
    out_rows = []
    total_mb = 0
    for i, (title, files, pack) in enumerate(WORKS, 1):
        exist = [f for f in files if f in recs]
        if not exist:
            # 名字可能被归一化（猫町夜话手误）
            exist = [f for f in files if os.path.splitext(f)[0].strip() in
                     {os.path.splitext(x)[0].strip() for x in recs}]
        if not exist:
            print(f"| {i} | {title} | 0 | - | - | 文件缺失 | - | - | - |")
            continue
        best = max(exist, key=lambda f: os.path.getsize(recs[f]))
        mb = os.path.getsize(recs[best]) / 1048576
        total_mb += mb
        z = zipfile.ZipFile(recs[best])
        names = z.namelist()
        imgs = [n for n in names if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        dirs = collections.Counter("/".join(n.split("/")[:-1]).replace("common/", "")
                                   for n in imgs)
        feat = ", ".join(f"{k}:{v}" for k, v in dirs.most_common(3))
        fmt, cnt, note = probe_script(z, names)
        z.close()
        # 状态
        has_apk = pack and os.path.exists(os.path.join(DIST, f"{pack}-android-debug.apk"))
        has_apk2 = pack and os.path.exists(os.path.join(DIST, f"{pack}-route-android-debug.apk"))
        pk = pack and os.path.exists(os.path.join(PACKS, pack))
        if has_apk or has_apk2:
            status = "✅ 已出 APK"
        elif pk:
            status = "🔨 已解包未构建"
        else:
            status = "⬜ 未逆向"
        print(f"| {i} | {title} | {len(exist)} | {mb:.1f} MB | {len(imgs)} | {fmt} | {cnt or '-'} | {feat} | {status} |")
        out_rows.append({"title": title, "variants": len(exist), "mb": round(mb, 1),
                         "images": len(imgs), "fmt": fmt, "count": cnt, "state": status,
                         "file": best, "feat": feat})
    print(f"\n作品 {len(out_rows)} 部，代表包合计 {total_mb:.1f} MB")
    print("\n非 galgame（工具/App）: " + "、".join(TOOLS))
    with open(r"D:\dsh\rpk_stats.json", "w", encoding="utf-8") as f:
        json.dump(out_rows, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
