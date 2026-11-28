# -*- coding: utf-8 -*-
"""21 部作品结构普查：判断属于哪种剧情树形态，输出可核对的数据。

模式 A：一男主多女主，每女主一条线 → 共通线 + 女主线（按 CG 前缀/角色占比切段）
模式 B：一男主一女主，多选择分支 → 共通线 + 选择线（按 choice 节点切段）

用法: python analyze_structure.py [pack名...]
"""
import json, os, re, sys, glob, collections

PACKS = [
    ("ATRI", "D:\\dsh\\packs\\atri"),
    ("CLANNAD", "D:\\dsh\\packs\\clannad"),
    ("DRACU", "D:\\dsh\\packs\\dracu"),
    ("柠檬乐队", "D:\\dsh\\llj_pack"),
    ("千恋万花", "D:\\dsh\\qianlian-pack"),
    ("夏日口袋", "D:\\dsh\\packs\\summer5"),
    ("夏末白夜", "D:\\dsh\\packs\\whitenight"),
    ("天使嚣嚣", "D:\\dsh\\packs\\tenshi"),
    ("小小身影", "D:\\dsh\\packs\\tinyshadows3"),
    ("猫娘恋人", "D:\\dsh\\packs\\mycatgirl"),
    ("永恒星辰", "D:\\dsh\\packs\\eternity3"),
    ("海蓝星", "D:\\dsh\\packs\\blueplanet"),
    ("缘之空", "D:\\dsh\\yuankong-pack"),
    ("魔女审判", "D:\\dsh\\packs\\manosaba"),
    ("飞鸟会长", "D:\\dsh\\packs\\asunabi"),
    ("猫町夜话", "D:\\dsh\\packs\\nekoma"),
    ("完蛋男同学", "D:\\dsh\\packs\\surrounded"),
    ("gal高手", "D:\\dsh\\packs\\galgaoshou"),
    ("魔女的夜宴", "D:\\dsh\\packs\\majyo"),
    ("命运石之门", "D:\\dsh\\packs\\steins"),
    ("石头门0", "D:\\dsh\\packs\\steins0"),
]

# 女性向角色名特征（中文/日文人名里常见的女性用字）
FEMALE_HINT = "子音花莉娜香美优凛柚苍白羽结衣纱雪爱琴凛音七海真由理红莉栖嘟嘟噜由季菲莉斯铃羽萌郁"


def load_chunks(pack):
    d = os.path.join(pack, "scripts")
    files = []
    for n in os.listdir(d):
        if n.endswith(".json"):
            m = re.search(r"chunk(\d+)", n)
            files.append((int(m.group(1)) if m else 0, n))
    files.sort()
    out = []
    for _, fn in files:
        data = json.load(open(os.path.join(d, fn), encoding="utf-8"))
        for ln in data.get("lines") or []:
            out.append(ln)
    return out


def analyze(name, pack):
    lines = load_chunks(pack)
    spk = collections.Counter()
    for ln in lines:
        s = (ln.get("speaker") or "").strip()
        if s:
            spk[s] += 1
    # CG 前缀聚类
    cg_pref = collections.Counter()
    for ln in lines:
        c = ln.get("cg")
        if c:
            m = re.match(r"([a-zA-Z]+)(\d)", c)
            cg_pref[m.group(0) if m else c[:3]] += 1
    # 选项节点
    idx_path = os.path.join(pack, "script-index.json")
    choices = 0
    chapters = 0
    if os.path.exists(idx_path):
        idx = json.load(open(idx_path, encoding="utf-8"))
        for n in idx.get("nodes") or []:
            # 选项存在 chunk 里（build 时把 co 转成了 choices），这里统计 500 行块
            chapters += 1
    # 每 500 行的主导说话人变化（粗略分段）
    seg = 500
    owners = []
    for i in range(0, len(lines), seg):
        part = lines[i:i + seg]
        c = collections.Counter((l.get("speaker") or "").strip() for l in part if l.get("speaker"))
        owners.append(c.most_common(1)[0][0] if c else "-")
    # 女性角色粗筛
    female = [s for s in spk if any(ch in s for ch in FEMALE_HINT) or s.endswith("さん")]
    return {
        "name": name, "pack": pack, "lines": len(lines),
        "speakers": len(spk), "top": spk.most_common(6),
        "female": sorted(female, key=lambda x: -spk[x])[:6],
        "cg_pref": cg_pref.most_common(6), "chunks": chapters,
        "owner_seq": owners[:16],
    }


def main():
    only = sys.argv[1:]
    rows = []
    for name, pack in PACKS:
        if only and name not in only:
            continue
        if not os.path.isdir(pack):
            print(f"{name}: pack 缺失 {pack}")
            continue
        rows.append(analyze(name, pack))
    print(f"{'作品':<10}{'行数':>7}{'说话人':>6}{'块':>5}  主要角色（台词量）")
    for r in rows:
        tops = "、".join(f"{s}:{n}" for s, n in r["top"][:4])
        print(f"{r['name']:<10}{r['lines']:>7}{r['speakers']:>6}{r['chunks']:>5}  {tops}")
    print()
    for r in rows:
        print(f"—— {r['name']} ——")
        print(f"   女性角色: {r['female']}")
        print(f"   CG 前缀: {r['cg_pref']}")
        print(f"   每500行主导: {r['owner_seq']}")
    with open(r"D:\dsh\structure_report.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print("\n已存 D:\\dsh\\structure_report.json")


if __name__ == "__main__":
    main()
