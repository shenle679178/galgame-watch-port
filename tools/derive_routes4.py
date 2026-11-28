#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 pack 反推 routes.json —— v4 混合法（最终版）。

v3 的残留问题：49001-52000 段里 lh 占比最高，被标成"芦花线"，
但该段 CG 前缀是 ev5（小春线）。只靠角色占比会串线。

v4 用两条独立证据交叉：
  A. 角色占比（v3 的分箱峰值法）-> 定"第一条角色线从哪开始"（共通线在哪结束）
  B. CG 前缀（ev1/ev2/... 的中位数）-> 定每条 H 线的中心，相邻中点即边界
实测千恋万花：
  ev1 16962 / ev2 25457 / ev3 33948 / ev4 45861 / ev5 52838 / ev6 55067
  中点切出来的边界 ≈ 10000 / 21000 / 29700 / 39900 / 49300 / 53950 / 55901
  与人工判定的 10001 / 19001 / 28001 / 39001 / 49001 / 53925 基本重合。

label 用段内 top 角色；若段内 top 角色与 CG 归属不一致，会把候选一起打出来，
交给模型（或人）复核 —— 脚本自己不瞎猜。

用法:
  python derive_routes4.py <pack> [-o out.json] [--compare known.json] [--debug]
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from route_schema import validate_routes, validate_coverage  # noqa: E402
from derive_routes3 import load, base_of, prefix_of  # noqa: E402

EV_RE = re.compile(r"^ev\d")
MIN_CG = 150


def binshare(seq: list[str], chars: list[str], binw: int) -> tuple[dict, int]:
    n = len(seq)
    nb = (n + binw - 1) // binw
    out = {}
    for c in chars:
        row = []
        for b in range(nb):
            seg = seq[b * binw:min((b + 1) * binw, n)]
            row.append(seg.count(c) / max(len(seg), 1))
        out[c] = row
    return out, nb


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", default="")
    ap.add_argument("--compare", default="")
    ap.add_argument("--bin", type=int, default=500)
    ap.add_argument("--thresh", type=float, default=0.22)
    ap.add_argument("--min-run", type=int, default=1500)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()

    pack = Path(a.pack)
    nodes, chars, cg, pages = load(pack)
    n = len(pages)
    seq = [p[1] for p in pages]
    name_map: dict[str, str] = {}
    for c in chars:
        name_map.setdefault(base_of(c["id"]), (c.get("name") or "").strip("【】") or c["id"])
    counts = collections.Counter(x for x in seq if x)
    chars_sorted = [c for c, _ in counts.most_common()]

    # ---- A. 角色峰值段，只为拿"第一条角色线起点"
    share, nb = binshare(seq, chars_sorted, a.bin)
    first_line_start = None
    for c in chars_sorted:
        row = share[c]
        flags = [v >= a.thresh for v in row]
        best = None
        i = 0
        while i < nb:
            if not flags[i]:
                i += 1
                continue
            j = i
            while j < nb and flags[j]:
                j += 1
            if (j - i) * a.bin >= a.min_run and (best is None or (j - i) > (best[1] - best[0])):
                best = (i, j)
            i = j
        if best:
            s = best[0] * a.bin + 1
            if first_line_start is None or s < first_line_start:
                first_line_start = s
    if first_line_start is None:
        first_line_start = int(n * 0.18) + 1

    # ---- B. CG 前缀 -> 中心页
    by: dict[str, list[int]] = collections.defaultdict(list)
    for i, (_c, _b, cgp) in enumerate(pages):
        if cgp:
            by[cgp].append(i + 1)
    ev = [(v[len(v) // 2], p) for p, v in by.items()
          if EV_RE.match(p) and len(v) >= MIN_CG and v[len(v) // 2] >= first_line_start]
    ev.sort()
    if a.debug:
        print("CG 中心:", [(p, m) for m, p in ev])

    # ---- C. 定边界
    lines: list[tuple[int, int]] = []
    if ev:
        st = first_line_start
        for i, (med, p) in enumerate(ev):
            end = n if i == len(ev) - 1 else (med + ev[i + 1][0]) // 2
            if end < st:
                continue
            lines.append((st, end))
            st = end + 1
        lines[-1] = (lines[-1][0], n)
    else:
        lines = [(first_line_start, n)]

    # chunk 边界
    chunk_start: dict[str, int] = {}
    cur = 0
    for nid, _b, _c in pages:
        if nid not in chunk_start:
            chunk_start[nid] = cur
        cur += 1
    chunk_list = list(dict.fromkeys(p[0] for p in pages))
    chunk_end = {nid: (chunk_start[chunk_list[i + 1]] - 1 if i + 1 < len(chunk_list) else n - 1)
                 for i, nid in enumerate(chunk_list)}

    used: set[str] = set()
    routes = []
    for (s, e) in lines:
        ids = [nid for nid in chunk_list
               if chunk_start[nid] <= e - 1 and chunk_end[nid] >= s - 1 and nid not in used]
        if not ids:
            continue
        used.update(ids)
        seg = seq[s - 1:e]
        cc = collections.Counter(x for x in seg if x)
        cgu = collections.Counter(pages[i][2] for i in range(s - 1, e) if pages[i][2])
        top = cc.most_common(1)[0][0] if cc else ""
        rid = re.sub(r"[^a-z0-9_]", "", (top or "").lower())[:14] or f"r{len(routes)+1}"
        lname = (name_map.get(top) or top).split("_")[0]
        routes.append({
            "id": rid,
            "label": (lname[:10] + "线"),
            "startPage": s,
            "endPage": e,
            "character": top,
            "cgPrefix": cgu.most_common(1)[0][0] if cgu else "",
            "nodeIds": ids,
        })

    # 相邻同角色段合并（CG 编号不按剧情顺序排时会被切碎）
    merged: list[dict] = []
    for r in routes:
        if merged and r["character"] and merged[-1]["character"] == r["character"]:
            merged[-1]["endPage"] = r["endPage"]
            merged[-1]["nodeIds"].extend(r["nodeIds"])
        else:
            merged.append(r)
    routes = merged
    seen_ids: set[str] = set()
    for i, r in enumerate(routes):
        if r["id"] in seen_ids:
            r["id"] = f'{r["id"]}{i + 1}'
        seen_ids.add(r["id"])

    common_nodes = [nid for nid in chunk_list if nid not in used]
    data = {
        "common": {"id": "common", "label": "共通线", "startPage": 1,
                   "endPage": max(first_line_start - 1, 0), "nodeIds": common_nodes},
        "routes": routes,
    }

    print(f"pack {pack.name}  页 {n}  chunk {len(chunk_list)}")
    print(f"  共通线              1-{first_line_start-1}")
    for r in routes:
        seg = seq[r["startPage"] - 1:r["endPage"]]
        cc = collections.Counter(x for x in seg if x).most_common(3)
        cgu = collections.Counter(pages[i][2] for i in range(r["startPage"] - 1, r["endPage"]) if pages[i][2]).most_common(3)
        print(f"  {r['label']:10s} {r['startPage']:>7}-{r['endPage']:<7} {len(r['nodeIds']):>3}块 "
              f"cg={r['cgPrefix'] or '-':5s} 角色={[(k, round(v/max(len(seg),1),2)) for k,v in cc]} cg分布={[k for k,_ in cgu]}")

    allnodes = set(chunk_list)
    ccg = {prefix_of(c["id"]) for c in cg if prefix_of(c["id"])}
    known_chars = {base_of(c["id"]) for c in chars}
    errs = validate_routes(data, node_ids=allnodes, known_chars=known_chars,
                           known_cg_prefixes=ccg, min_routes=1)
    if not errs:
        errs = validate_coverage(data, allnodes)
    print("校验:", "PASS" if not errs else "")
    for er in errs[:10]:
        print("  -", er)

    if a.compare:
        known = json.loads(Path(a.compare).read_text(encoding="utf-8"))
        print("\n对比已知:")
        for kr in [known["common"]] + known.get("routes", []):
            print(f"  {kr['label']:10s} {kr.get('startPage'):>7}-{kr.get('endPage'):<7}")

    out = Path(a.out) if a.out else pack / "routes.derived.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("写出:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
