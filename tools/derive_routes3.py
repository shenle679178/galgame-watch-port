#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 pack 反推 routes.json —— v3 分箱峰值法。

v1(chunk-top) 阈值法几乎全不达标；v2(300页滑窗,0.40) 只捞到一条线。
v3 依据千恋万花的实测曲线（每 1000 页一格，占比 x10）：
  fn  0110221023 42433132 0100...
  mz  0101110110 00000000 44244223...
  cy  1110001010 00011000 00000000 234312232131...
真正有别的信号是"某角色占比突然抬到 0.25~0.45 并持续几千页"，
所以：500 页分箱 → 阈值 0.22 → 取长度 1500~16000 页内积分最高的连续段。

用法:
  python derive_routes3.py <pack> [-o out.json] [--compare known.json] [--debug]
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
    s = SUFFIX.sub("", s)
    s = SUFFIX.sub("", s)
    return re.sub(r"\d+$", "", s).lower()


def prefix_of(cg: str) -> str:
    m = CG_RE.match((cg or "").lower().replace(".jpg", "").replace(".png", ""))
    return m.group(1) if m else ""


def load(pack: Path):
    idx = json.loads((pack / "script-index.json").read_text(encoding="utf-8"))
    chars = json.loads((pack / "characters.json").read_text(encoding="utf-8")).get("characters") or []
    cg = json.loads((pack / "cg.json").read_text(encoding="utf-8")).get("cg") or []
    nodes = idx.get("nodes") or []
    pages: list[tuple[str, str, str]] = []
    for nd in nodes:
        f = pack / "scripts" / f"{nd['id']}.json"
        if not f.exists():
            continue
        for ln in json.loads(f.read_text(encoding="utf-8")).get("lines") or []:
            pages.append((nd["id"], base_of(str(ln.get("chara") or "")),
                          prefix_of(str(ln.get("cg") or ""))))
    return nodes, chars, cg, pages


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", default="")
    ap.add_argument("--compare", default="")
    ap.add_argument("--bin", type=int, default=500)
    ap.add_argument("--thresh", type=float, default=0.22)
    ap.add_argument("--min-run", type=int, default=1500)
    ap.add_argument("--max-run", type=int, default=16000)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()

    pack = Path(a.pack)
    nodes, chars, cg, pages = load(pack)
    n = len(pages)
    if not n:
        print("空 pack")
        return 1
    seq = [p[1] for p in pages]
    name_map: dict[str, str] = {}
    for c in chars:
        name_map.setdefault(base_of(c["id"]), (c.get("name") or "").strip("【】") or c["id"])

    counts = collections.Counter(x for x in seq if x)
    total = sum(counts.values()) or 1
    nb = (n + a.bin - 1) // a.bin

    # 分箱占比
    share: dict[str, list[float]] = {}
    for c in counts:
        row = []
        for b in range(nb):
            s, e = b * a.bin, min((b + 1) * a.bin, n)
            seg = seq[s:e]
            row.append(seg.count(c) / max(len(seg), 1))
        share[c] = row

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
            if a.min_run <= length <= a.max_run:
                area = sum(row[i:j])
                cands.append((area, i, j - 1, c, length))
            elif length > a.max_run:
                # 太长就滑窗切一段积分最高的
                best, bs = -1.0, i
                for st in range(i, j):
                    en = min(st + a.max_run // a.bin, j)
                    if (en - st) * a.bin < a.min_run:
                        break
                    ar = sum(row[st:en])
                    if ar > best:
                        best, bs = ar, st
                        best_en = en
                cands.append((best, bs, best_en - 1, c, (best_en - bs) * a.bin))
            i = j
        if a.debug and cands:
            pass

    cands.sort(key=lambda x: -x[0])
    kept: list[tuple[int, int, str, float]] = []
    for area, b0, b1, c, length in cands:
        s, e = b0 * a.bin, min((b1 + 1) * a.bin, n) - 1
        if all(e < k[0] or s > k[1] for k in kept) and not any(k[2] == c for k in kept):
            kept.append((s, e, c, area))
    kept.sort()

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
    for (s, e, c, area) in kept:
        ids = [nid for nid in chunk_list
               if chunk_start[nid] <= e and chunk_end[nid] >= s and nid not in used]
        if not ids:
            continue
        used.update(ids)
        cgu = collections.Counter(pages[i][2] for i in range(s, e + 1) if pages[i][2])
        routes.append({
            "id": c[:16],
            "label": (name_map.get(c, c) + "线")[:12],
            "startPage": s + 1,
            "endPage": e + 1,
            "character": c,
            "cgPrefix": cgu.most_common(1)[0][0] if cgu else "",
            "nodeIds": ids,
        })

    common_nodes = [nid for nid in chunk_list if nid not in used]
    data = {
        "common": {
            "id": "common", "label": "共通线",
            "startPage": 1,
            "endPage": (min(chunk_end[x] for x in common_nodes) + 1) if common_nodes else 0,
            "nodeIds": common_nodes,
        },
        "routes": routes,
    }

    print(f"pack {pack.name}  页 {n}  chunk {len(chunk_list)}  角色基名 {len(counts)}")
    for r in routes:
        print(f"  {r['label']:10s} {r['startPage']:>7}-{r['endPage']:<7} "
              f"{len(r['nodeIds']):>3}块 char={r['character']:<6} cg={r['cgPrefix'] or '-'}")
    print(f"  共通线              剩余 {len(common_nodes)} 块")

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
