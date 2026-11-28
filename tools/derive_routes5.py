#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""speaker 版路线推导 —— 给"多线并行、立绘/CG 字段缺失"的游戏用（缘之空）。

缘之空的实测分布（每 2000 页一格，占比 x10）：
  悠   22211222222231121222   男主，全程
  穹   01121100000000000000   2000-12000
  奈绪  00000123200000000000   10000-18000
  瑛   00000000022321000000   18000-28000
  一叶  00000000000001121000   26000-34000
立绘字段是 cc06_02 这种差分 ID（452 个），CG 字段全空，所以 v4 的 CG 中点法失效。
但台词 speaker 名非常干净 —— 直接用说话人占比分段。

用法: python derive_routes5.py <pack> [-o out.json] [--debug]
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", default="")
    ap.add_argument("--bin", type=int, default=500)
    ap.add_argument("--thresh", type=float, default=0.12)
    ap.add_argument("--min-run", type=int, default=2000)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()

    pack = Path(a.pack)
    idx = json.loads((pack / "script-index.json").read_text(encoding="utf-8"))
    nodes = idx.get("nodes") or []
    seq: list[str] = []
    chunk_of: list[str] = []
    for n in nodes:
        f = pack / "scripts" / f"{n['id']}.json"
        if not f.exists():
            continue
        for ln in json.loads(f.read_text(encoding="utf-8")).get("lines") or []:
            seq.append(str(ln.get("speaker") or "").strip("【】「」 "))
            chunk_of.append(n["id"])
    n = len(seq)
    if not n:
        print("空 pack")
        return 1

    sp = collections.Counter(x for x in seq if x)
    if a.debug:
        print("speakers:", sp.most_common(10))
    main_char = sp.most_common(1)[0][0]          # 男主
    print(f"pages={n} speakers={len(sp)} 主角={main_char}")

    nb = (n + a.bin - 1) // a.bin
    share: dict[str, list[float]] = {}
    for c, tot in sp.most_common(12):
        if c == main_char or tot < a.min_run // 2:
            continue
        row = []
        for b in range(nb):
            seg = seq[b * a.bin:(b + 1) * a.bin]
            row.append(seg.count(c) / max(len(seg), 1))
        share[c] = row
        if a.debug:
            print(f"  {c:6s} " + "".join(str(min(int(v * 10), 9)) for v in row))

    cands = []
    for c, row in share.items():
        flags = [v >= a.thresh for v in row]
        i = 0
        while i < nb:
            if not flags[i]:
                i += 1
                continue
            j = i
            while j < nb and flags[j]:
                j += 1
            length = (j - i) * a.bin
            if length >= a.min_run:
                cands.append((sum(row[i:j]), i, j - 1, c, length))
            i = j

    cands.sort(key=lambda x: -x[0])
    kept = []
    for area, b0, b1, c, length in cands:
        s, e = b0 * a.bin, min((b1 + 1) * a.bin, n) - 1
        if all(e < k[0] or s > k[1] for k in kept) and not any(k[2] == c for k in kept):
            kept.append((s, e, c, area))
    kept.sort()

    # chunk 边界
    chunk_start: dict[str, int] = {}
    cur = 0
    for nid, _x in zip(nodes, []):
        pass
    seen = {}
    for i, nid in enumerate(chunk_of):
        if nid not in seen:
            seen[nid] = i
    order = list(dict.fromkeys(chunk_of))
    chunk_end = {}
    for i, nid in enumerate(order):
        chunk_end[nid] = seen[order[i + 1]] - 1 if i + 1 < len(order) else n - 1

    used: set[str] = set()
    routes = []
    for (s, e, c, area) in kept:
        ids = [nid for nid in order if seen[nid] <= e and chunk_end[nid] >= s and nid not in used]
        if not ids:
            continue
        used.update(ids)
        routes.append({
            "id": re.sub(r"[^a-z0-9_]", "", c.lower())[:14] or f"r{len(routes)+1}",
            "label": c[:10] + "线",
            "startPage": s + 1,
            "endPage": e + 1,
            "character": c,
            "cgPrefix": "",
            "nodeIds": ids,
        })

    common_nodes = [nid for nid in order if nid not in used]
    data = {
        "common": {"id": "common", "label": "共通线", "startPage": 1,
                   "endPage": (min(chunk_end[x] for x in common_nodes) + 1) if common_nodes else 0,
                   "nodeIds": common_nodes},
        "routes": routes,
    }

    print(f"共通线 {len(common_nodes)} 块")
    for r in routes:
        print(f"  {r['label']:8s} {r['startPage']:>7}-{r['endPage']:<7} {len(r['nodeIds']):>3}块")

    out = Path(a.out) if a.out else pack / "routes.derived.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("写出:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
