# -*- coding: utf-8 -*-
"""剧情树重构 v5：按"男主 + 女主线 / 选择线"重算所有作品的路线，并按场景重新切块。

两种形态：
  A 一男主多女主 → 共通线 + N 条女主线（用角色台词占比峰值 + 专属 CG 定边界）
  B 一男主一女主/无分支 → 共通线（+ 若有选项则按选项切）

块大小不再硬卡 500：按背景切换点切，限制在 200–900 行。

用法: python routes_v5.py            # 全部
      python routes_v5.py 千恋万花    # 单部
"""
import json, os, re, sys, collections

# 每部的女主名单（人工确认，按台词量排序）
HEROINES = {
    "ATRI": ["亚托莉"],
    "CLANNAD": ["渚", "杏", "风子", "琴美", "智代"],
    "DRACU": ["梓", "美羽", "艾莉娜"],
    "柠檬乐队": ["惠凪", "莉莉子", "那优花", "美玖", "杏珠", "月望"],
    "千恋万花": ["芳乃", "茉子", "丛雨", "蕾娜", "小春", "芦花"],
    "夏日口袋": ["羽未", "白羽", "苍", "紬", "识"],
    "夏末白夜": ["辉夜奏"],
    "天使嚣嚣": ["乃爱", "来海", "天音"],
    "小小身影": ["苏幼晴"],
    "猫娘恋人": ["amber", "琉璃"],
    "永恒星辰": ["时语", "星弥"],
    "海蓝星": ["小希"],
    "缘之空": ["穹", "奈绪", "瑛", "一叶", "初佳"],
    "魔女审判": ["樱羽艾玛", "二阶堂希罗", "橘雪莉", "宝生玛格"],
    "飞鸟会长": ["飞鸟"],
    "猫町夜话": ["凛", "柚"],
    "完蛋男同学": [],
    "gal高手": ["莫楚玲", "晓夜", "白纤语"],
    "魔女的夜宴": ["宁宁", "爱瑠", "憧子"],
    "命运石之门": [],
    "石头门0": [],
}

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

MIN_BLOCK, MAX_BLOCK = 200, 900
WIN = 300          # 滑窗
THRESH = 0.22      # 女主占比阈值
GAP = 900          # 允许的间隔（行）


def norm_spk(s):
    """说话人规范化：去掉【】/[]/「」和空白，兼容各种移植版的写法。"""
    if not s:
        return ""
    return re.sub(r"[【】\[\]「」\s]", "", s)


def load_lines(pack):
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
        out.extend(data.get("lines") or [])
    return out


def peak_of(lines, who):
    """该角色台词占比最高的滑窗中心（行号）与占比。"""
    n = len(lines)
    best = None
    step = WIN // 2
    for i in range(0, max(1, n - WIN + 1), step):
        part = lines[i:i + WIN]
        if not part:
            break
        c = sum(1 for l in part if norm_spk(l.get("speaker")) == who)
        r = c / len(part)
        if best is None or r > best[1]:
            best = (i + len(part) // 2, r)
    return best


def build_routes(name, lines):
    """每个女主取台词占比的峰值点，按峰值排序、相邻中点作边界。"""
    heroines = HEROINES.get(name, [])
    n = len(lines)
    if not heroines:
        return {"common": {"id": "common", "label": "共通线",
                           "startPage": 1, "endPage": n,
                           "character": "", "cgPrefix": ""},
                "routes": [], "mode": "single"}
    peaks = []
    for h in heroines:
        pk = peak_of(lines, h)
        if pk and pk[1] >= 0.10:          # 至少 10% 才认为有一条自己的线
            peaks.append((h, pk[0], pk[1]))
    # 单女主且没有分支 = 一条线走到底，不硬拆成"共通+女主线"
    if len(peaks) <= 1:
        return {"common": {"id": "common", "label": "共通线",
                           "startPage": 1, "endPage": n,
                           "character": peaks[0][0] if peaks else "", "cgPrefix": ""},
                "routes": [], "mode": "single"}
    if not peaks:
        return {"common": {"id": "common", "label": "共通线",
                           "startPage": 1, "endPage": n,
                           "character": "", "cgPrefix": ""},
                "routes": [], "mode": "single"}
    peaks.sort(key=lambda x: x[1])
    routes = []
    # 共通线 = 第一个女主的峰值之前；每条线从自己的峰值到下一个峰值，首尾相接不重叠
    common_end = max(1, peaks[0][1] - 1)
    for i, (h, c, r) in enumerate(peaks):
        start = c if i == 0 else peaks[i][1]
        end = (peaks[i + 1][1] - 1) if i + 1 < len(peaks) else n
        routes.append({"id": f"r{i+1}", "label": f"{h}线",
                       "startPage": start, "endPage": end,
                       "character": h, "cgPrefix": ""})
    return {"common": {"id": "common", "label": "共通线",
                       "startPage": 1, "endPage": common_end,
                       "character": "", "cgPrefix": ""},
            "routes": routes,
            "mode": "A" if len(routes) > 1 else "B"}


def split_blocks(lines):
    """按背景切换点切块，200–900 行。"""
    blocks, cur = [], []
    last_bg = None
    for ln in lines:
        bg = ln.get("bg")
        if cur and bg != last_bg and len(cur) >= MIN_BLOCK:
            blocks.append(cur); cur = []
        cur.append(ln)
        if bg:
            last_bg = bg
        if len(cur) >= MAX_BLOCK:
            blocks.append(cur); cur = []
    if cur:
        if blocks and len(cur) < MIN_BLOCK:
            blocks[-1].extend(cur)
        else:
            blocks.append(cur)
    return blocks


def main():
    only = sys.argv[1:]
    report = []
    for name, pack in PACKS:
        if only and name not in only:
            continue
        if not os.path.isdir(pack):
            print(f"{name}: pack 缺失"); continue
        lines = load_lines(pack)
        routes = build_routes(name, lines)
        # 重新切块
        blocks = split_blocks(lines)
        sdir = os.path.join(pack, "scripts")
        for f in os.listdir(sdir):
            if f.endswith(".json"):
                os.remove(os.path.join(sdir, f))
        nodes = []
        for i, part in enumerate(blocks):
            cid = f"chunk{i+1}"
            with open(os.path.join(sdir, cid + ".json"), "w", encoding="utf-8") as f:
                json.dump({"lines": part}, f, ensure_ascii=False, separators=(",", ":"))
            nodes.append({"id": cid, "title": f"第{i+1}段",
                          "bg": next((l.get("bg") for l in part if l.get("bg")), None),
                          "lineCount": len(part),
                          "next": f"chunk{i+2}" if i + 1 < len(blocks) else None})
        json.dump({"start": "chunk1", "nodes": nodes},
                  open(os.path.join(pack, "script-index.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))
        # 路线：把 startPage/endPage 换算成 nodeIds
        def page_to_nodes(a, b):
            out, acc = [], 0
            for i, part in enumerate(blocks):
                s, e = acc + 1, acc + len(part)
                if e >= a and s <= b:
                    out.append(f"chunk{i+1}")
                acc = e
            return out
        com = routes["common"]
        com["nodeIds"] = page_to_nodes(com["startPage"], com["endPage"])
        for r in routes["routes"]:
            r["nodeIds"] = page_to_nodes(r["startPage"], r["endPage"])
        json.dump(routes, open(os.path.join(pack, "routes.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        sizes = [len(b) for b in blocks]
        report.append((name, len(lines), len(blocks), f"{min(sizes)}-{max(sizes)}",
                       len(routes["routes"]) + 1,
                       [r["label"] for r in routes["routes"]][:7]))
    print(f"{'作品':<10}{'行数':>7}{'块数':>5}{'块大小':>10}{'线路':>5}  线名")
    for name, nl, nb, rng, nr, labels in report:
        print(f"{name:<10}{nl:>7}{nb:>5}{rng:>10}{nr:>5}  {'、'.join(labels)}")


if __name__ == "__main__":
    main()
