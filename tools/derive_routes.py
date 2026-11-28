#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从已生成的 pack 反推 routes.json（共通线 / 角色线），零模型调用。

原理：每个 chunk 里的 lines 带 chara（立绘 ID）和 cg（CG ID）。
  1. chara 归一化成角色基名（fn / ca01 / cy ...）
  2. 每 chunk 算主导角色与占比
  3. 连续同角色主导的 chunk 合并成角色线，其余归共通线
  4. cg 字段出现的前缀（ev1/ev2...）作为该线的交叉证据

用法：
  python derive_routes.py <pack目录> [-o routes.json] [--compare 已知routes.json] [--title 名字]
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

CHAR_SUFFIX = re.compile(r"[_-]?\d+$")
CG_PREFIX = re.compile(r"^([a-zA-Z]+\d+?[a-zA-Z]?)")
SKIP_CHARS = {"", "none", "null", "-"}


def norm_char(raw: str) -> str:
    s = (raw or "").strip()
    if s in SKIP_CHARS:
        return ""
    s = s.replace(".png", "")
    s = CHAR_SUFFIX.sub("", s)          # ca01_04 -> ca01 , fn_2 -> fn
    return s.lower()


def cg_prefix(raw: str) -> str:
    s = (raw or "").strip().replace(".jpg", "").replace(".png", "")
    if not s:
        return ""
    m = CG_PREFIX.match(s)
    if not m:
        return ""
    p = m.group(1)
    return re.sub(r"\d+$", "", p).lower() + re.match(r".*?(\d)", s).group(1) if re.match(r".*?(\d)", s) else ""


def load_pack(pack: Path):
    idx = json.loads((pack / "script-index.json").read_text(encoding="utf-8"))
    nodes = idx.get("nodes") or []
    chars = json.loads((pack / "characters.json").read_text(encoding="utf-8")).get("characters") or []
    cg = json.loads((pack / "cg.json").read_text(encoding="utf-8")).get("cg") or []
    known_chars = {c["id"] for c in chars if c.get("id")}
    known_cg = {c["id"] for c in cg if c.get("id")}
    chunks = {}
    for n in nodes:
        p = pack / "scripts" / f"{n['id']}.json"
        if p.exists():
            chunks[n["id"]] = json.loads(p.read_text(encoding="utf-8")).get("lines") or []
    return nodes, chars, known_chars, known_cg, chunks


def stat_chunk(lines: list[dict]) -> tuple[collections.Counter, collections.Counter]:
    cc, cg = collections.Counter(), collections.Counter()
    for ln in lines:
        ch = norm_char(str(ln.get("chara") or ""))
        if ch:
            cc[ch] += 1
        cgp = (str(ln.get("cg") or "")).split("_")[0]
        if cgp:
            cg[cgp] += 1
    return cc, cg


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", default="")
    ap.add_argument("--compare", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--min-run", type=int, default=3, help="连续多少个 chunk 同角色才认定为该角色线")
    ap.add_argument("--dominance", type=float, default=0.55, help="主导角色占比阈值")
    a = ap.parse_args()

    pack = Path(a.pack)
    nodes, chars, known_chars, known_cg, chunks = load_pack(pack)
    ids = [n["id"] for n in nodes if n["id"] in chunks]
    if not ids:
        print("没有可读的 chunk")
        return 1

    # 页段（按顺序累加 lineCount）
    start_page, page_of = 1, {}
    for n in nodes:
        nid = n["id"]
        cnt = max(int(n.get("lineCount") or len(chunks.get(nid, []))), 0)
        page_of[nid] = (start_page, start_page + max(cnt - 1, 0))
        start_page += cnt

    stats = {}
    for nid in ids:
        cc, cg = stat_chunk(chunks[nid])
        total = sum(cc.values()) or 1
        top, topn = (cc.most_common(1)[0] if cc else ("", 0))
        stats[nid] = {"cc": cc, "cg": cg, "top": top, "share": topn / total, "total": total}

    # 主导角色序列
    seq = [(nid, stats[nid]["top"], stats[nid]["share"]) for nid in ids]

    # 找连续同角色段（允许 1 个 chunk 的噪声断点）
    runs: list[list[str]] = []
    cur: list[str] = []
    for i, (nid, top, share) in enumerate(seq):
        strong = bool(top) and share >= a.dominance
        if strong and (not cur or (stats[cur[-1]]["top"] == top)):
            cur.append(nid)
        elif strong:
            runs.append(cur)
            cur = [nid]
        else:
            if cur:
                runs.append(cur)
                cur = []
    if cur:
        runs.append(cur)

    # 短段并回前一段
    merged: list[list[str]] = []
    for r in runs:
        if merged and len(r) < a.min_run:
            merged[-1].extend(r)
        else:
            merged.append(list(r))

    # 前导多角色部分 = 共通线
    first_char_run = merged[0][0] if merged else ids[0]
    head = ids[: ids.index(first_char_run)]

    routes, common_nodes = [], list(head)
    used_labels: dict[str, int] = {}
    for r in merged:
        if len(r) < a.min_run:
            common_nodes.extend(r)
            continue
        base = stats[r[0]]["top"]
        label_base = base
        for c in chars:
            if norm_char(c["id"]) == base:
                label_base = (c.get("name") or base).strip("【】")
                break
        label = f"{label_base}线"
        if label in used_labels:
            used_labels[label] += 1
            label = f"{label}{used_labels[label]}"
        else:
            used_labels[label] = 1
        # CG 交叉证据
        cgc = collections.Counter()
        for nid in r:
            cgc.update(stats[nid]["cg"])
        cgpref = ""
        for k, _v in cgc.most_common(3):
            if k in known_cg:
                cgpref = k
                break
        routes.append({
            "id": base[:16] or f"r{len(routes)+1}",
            "label": label[:12],
            "startPage": page_of[r[0]][0],
            "endPage": page_of[r[-1]][1],
            "character": base,
            "cgPrefix": cgpref,
            "nodeIds": r,
        })

    if not common_nodes and routes:
        common_nodes = routes[0].pop("nodeIds")
        routes = routes[1:]
    # 共通线里如果混进别人，整体置后
    common = {
        "id": "common", "label": "共通线",
        "startPage": page_of[common_nodes[0]][0] if common_nodes else 1,
        "endPage": page_of[common_nodes[-1]][1] if common_nodes else 0,
        "nodeIds": common_nodes,
    }
    data = {"common": common, "routes": routes}

    print(f"pack: {pack.name}  chunks: {len(ids)}  characters: {len(known_chars)}  cg: {len(known_cg)}")
    print(f"共通线 {len(common_nodes)} 块  角色线 {len(routes)} 条")
    for r in routes:
        print(f"  {r['label']:8s} {r['startPage']:>7}-{r['endPage']:<7} "
              f"{len(r['nodeIds']):>3}块  char={r['character']:<8} cg={r['cgPrefix'] or '-'}")

    allnodes = set(ids)
    known_cg_prefix = {p for p in (cg_prefix(i) for i in known_cg) if p}
    errs = validate_routes(data, node_ids=allnodes, known_chars=known_chars,
                           known_cg_prefixes=known_cg_prefix, min_routes=1)
    if not errs:
        errs = validate_coverage(data, allnodes)
    print("校验:", "PASS" if not errs else "")
    for e in errs[:12]:
        print("  -", e)

    if a.compare:
        known = json.loads(Path(a.compare).read_text(encoding="utf-8"))
        print("\n对比已知:")
        print("  已知共通线:", known["common"].get("startPage"), "-", known["common"].get("endPage"))
        for kr in known.get("routes", []):
            print(f"  {kr['label']:8s} {kr['startPage']:>7}-{kr['endPage']:<7}")

    out = Path(a.out) if a.out else pack / "routes.derived.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("写出:", out)
    return 0 if not errs else 1


if __name__ == "__main__":
    raise SystemExit(main())
