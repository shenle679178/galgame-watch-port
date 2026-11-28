#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 pack 反推 routes.json —— 滑窗法（v2，替换 v1 的 chunk-top 法）。

v1 的问题：共通线里多角色混排，单块 top1 占比只有 0.15~0.25，阈值法几乎全不达标，
结果把整部剧本吞成一条"茉子线"。

v2 思路（贴近 galgame 真实结构）：
  1. 把全部 chunk 摊平成页序列，每页取立绘基名（fn01_1 -> fn）
  2. 对每个角色做 300 页滑窗，算该角色在窗口内的占比
  3. 占比 > 0.40 且连续长度 > 2500 页的区间 = 该角色线的候选
  4. 各角色取自己最长的候选，互相重叠时保留更长的
  5. 按起点排序，区间外的页 = 共通线
  6. 边界对齐到 chunk 边界，nodeIds 用 chunk

用法:
  python derive_routes2.py <pack> [-o out.json] [--compare known.json] [--debug]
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

SUFFIX = re.compile(r"[_-]?\d+$")
CG_RE = re.compile(r"([a-z]+\d)")
SKIP = {"", "none", "null", "-"}


def base_of(raw: str) -> str:
    s = (raw or "").strip().replace(".png", "")
    if s.lower() in SKIP:
        return ""
    s = SUFFIX.sub("", s)          # fn01_1 -> fn01
    s = SUFFIX.sub("", s)          # fn01   -> fn
    s = re.sub(r"\d+$", "", s)
    return s.lower()


def prefix_of(cg: str) -> str:
    m = CG_RE.match((cg or "").lower().replace(".jpg", "").replace(".png", ""))
    return m.group(1) if m else ""


def load(pack: Path):
    idx = json.loads((pack / "script-index.json").read_text(encoding="utf-8"))
    chars = json.loads((pack / "characters.json").read_text(encoding="utf-8")).get("characters") or []
    cg = json.loads((pack / "cg.json").read_text(encoding="utf-8")).get("cg") or []
    nodes = idx.get("nodes") or []
    pages: list[tuple[str, str, str]] = []      # (chunkId, base, cgPrefix)
    for n in nodes:
        f = pack / "scripts" / f"{n['id']}.json"
        if not f.exists():
            continue
        for ln in json.loads(f.read_text(encoding="utf-8")).get("lines") or []:
            pages.append((n["id"], base_of(str(ln.get("chara") or "")),
                          prefix_of(str(ln.get("cg") or ""))))
    return nodes, chars, cg, pages


def longest_run(flags: list[bool], min_len: int) -> tuple[int, int] | None:
    best = None
    i, n = 0, len(flags)
    while i < n:
        if not flags[i]:
            i += 1
            continue
        j = i
        while j < n and flags[j]:
            j += 1
        if j - i >= min_len and (best is None or (j - i) > (best[1] - best[0])):
            best = (i, j - 1)
        i = j
    return best


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", default="")
    ap.add_argument("--compare", default="")
    ap.add_argument("--window", type=int, default=300)
    ap.add_argument("--step", type=int, default=50)
    ap.add_argument("--thresh", type=float, default=0.40)
    ap.add_argument("--min-run", type=int, default=2500)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()

    pack = Path(a.pack)
    nodes, chars, cg, pages = load(pack)
    n = len(pages)
    if not n:
        print("空 pack")
        return 1
    seq = [p[1] for p in pages]
    name_map = {}
    for c in chars:
        name_map.setdefault(base_of(c["id"]), (c.get("name") or "").strip("【】") or c["id"])

    counts = collections.Counter(x for x in seq if x)
    order = [c for c, _ in counts.most_common()]
    if a.debug:
        print("角色分布:", counts.most_common(12))

    # 前缀和
    pre = {c: [0] * (n + 1) for c in order}
    for i, b in enumerate(seq):
        for c in order:
            pre[c][i + 1] = pre[c][i] + (1 if b == c else 0)

    spans: list[tuple[int, int, str, float]] = []
    for c in order:
        if counts[c] < a.min_run:
            continue
        flags = [False] * n
        for s in range(0, n - a.window + 1, a.step):
            e = s + a.window - 1
            share = (pre[c][e + 1] - pre[c][s]) / a.window
            if share >= a.thresh:
                for k in range(s, e + 1):
                    flags[k] = True
        run = longest_run(flags, a.min_run)
        if run:
            spans.append((run[0], run[1], c, counts[c] / n))
            if a.debug:
                print(f"  候选 {c:6s} {run[0]+1}-{run[1]+1} 共{run[1]-run[0]+1}页 占总比{counts[c]/n:.2%}")

    # 重叠时保留更长的
    spans.sort(key=lambda x: -(x[1] - x[0]))
    kept: list[tuple[int, int, str, float]] = []
    for sp in spans:
        if all(sp[1] < k[0] or sp[0] > k[1] for k in kept):
            kept.append(sp)
    kept.sort()

    # 页 -> chunk 边界对齐
    chunk_start: dict[str, int] = {}
    cur = 0
    for nid, _b, _c in pages:
        if nid not in chunk_start:
            chunk_start[nid] = cur
        cur += 1
    chunk_list = [nid for nid in dict.fromkeys(p[0] for p in pages)]
    chunk_end = {}
    for i, nid in enumerate(chunk_list):
        chunk_end[nid] = chunk_start[chunk_list[i + 1]] - 1 if i + 1 < len(chunk_list) else n - 1

    used: set[str] = set()
    routes = []
    for (s, e, c, share) in kept:
        ids = [nid for nid in chunk_list
               if chunk_start[nid] <= e and chunk_end[nid] >= s and nid not in used]
        if not ids:
            continue
        used.update(ids)
        cgu = collections.Counter()
        for i in range(s, e + 1):
            if pages[i][2]:
                cgu[pages[i][2]] += 1
        label = name_map.get(c, c)
        routes.append({
            "id": c[:16],
            "label": (label + "线")[:12],
            "startPage": s + 1,
            "endPage": e + 1,
            "character": c,
            "cgPrefix": cgu.most_common(1)[0][0] if cgu else "",
            "nodeIds": ids,
        })

    common_nodes = [nid for nid in chunk_list if nid not in used]
    # 共通线按页段连续性重组：只取最前面的连续块
    data = {
        "common": {
            "id": "common", "label": "共通线",
            "startPage": 1,
            "endPage": (min(chunk_end[x] for x in common_nodes) + 1) if common_nodes else 0,
            "nodeIds": common_nodes,
        },
        "routes": routes,
    }

    print(f"pack {pack.name}  页 {n}  chunk {len(chunk_list)}  角色基名 {len(order)}")
    for r in routes:
        print(f"  {r['label']:10s} {r['startPage']:>7}-{r['endPage']:<7} "
              f"{len(r['nodeIds']):>3}块 char={r['character']:<6} cg={r['cgPrefix'] or '-'}")
    print(f"  共通线     {'':>7} 剩余 {len(common_nodes)} 块")

    allnodes = set(chunk_list)
    ccg = {prefix_of(c["id"]) for c in cg if prefix_of(c["id"])}
    known_chars = {base_of(c["id"]) for c in chars}
    errs = validate_routes(data, node_ids=allnodes, known_chars=known_chars,
                           known_cg_prefixes=ccg, min_routes=1)
    if not errs:
        errs = validate_coverage(data, allnodes)
    print("校验:", "PASS" if not errs else "")
    for e in errs[:10]:
        print("  -", e)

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
