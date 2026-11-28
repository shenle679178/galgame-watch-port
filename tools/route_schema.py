#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
routes.json 契约 + 本地校验器。

用途：把"哪个段落属于共通线、哪条属于哪个角色线"这类判断交给免费模型去猜，
但判定权在本机脚本手里 —— 模型输出只要有一条不满足这里，就整份打回重写。
零 token 成本，且比人眼可靠。

契约（galgame-wear 的 PackLoader 已支持）：
{
  "common": {"id":"common","label":"共通线","startPage":1,"endPage":10000,
             "nodeIds":["chunk1","chunk2"]},
  "routes": [
    {"id":"fn","label":"芳乃线","startPage":10001,"endPage":19000,
     "character":"fn","cgPrefix":"ev1","nodeIds":["chunk25"]}
  ]
}
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ID_RE = re.compile(r"^[a-z0-9_]{1,16}$")


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def validate_routes(
    obj: Any,
    *,
    node_ids: set[str] | None = None,
    line_ranges: dict[str, tuple[int, int]] | None = None,
    known_chars: set[str] | None = None,
    known_cg_prefixes: set[str] | None = None,
    min_routes: int = 2,
) -> list[str]:
    """返回错误列表；空列表代表通过。所有参数都可选，传了就严格交叉校验。"""
    errs: list[str] = []
    if not isinstance(obj, dict):
        return ["顶层必须是对象"]
    common = obj.get("common")
    routes = obj.get("routes")
    if not isinstance(common, dict):
        errs.append("缺少 common 对象")
        common = {}
    if not isinstance(routes, list):
        errs.append("routes 必须是数组")
        routes = []

    if len(routes) < min_routes:
        errs.append(f"routes 至少 {min_routes} 条，当前 {len(routes)} 条")

    def check_route(r: dict[str, Any], where: str, need_char: bool) -> None:
        for f in ("id", "label", "startPage", "endPage", "nodeIds"):
            if f not in r:
                errs.append(f"{where} 缺字段 {f}")
        rid = str(r.get("id", ""))
        if rid and not ID_RE.match(rid):
            errs.append(f"{where} id 非法（只允许 a-z0-9_）：{rid}")
        sp, ep = r.get("startPage"), r.get("endPage")
        if not (_is_int(sp) and _is_int(ep)):
            errs.append(f"{where} startPage/endPage 必须是整数")
        elif sp > ep:
            errs.append(f"{where} startPage({sp}) > endPage({ep})")
        else:
            if line_ranges is not None:
                lo = line_ranges.get("__min__", (1, 10**9))[0]
                hi = line_ranges.get("__max__", (1, 10**9))[1]
                if sp < lo or ep > hi:
                    errs.append(f"{where} 页段 {sp}-{ep} 超出剧本范围 {lo}-{hi}")
        nids = r.get("nodeIds")
        if not isinstance(nids, list) or not nids:
            errs.append(f"{where} nodeIds 必须是非空数组")
        elif node_ids is not None:
            miss = [n for n in nids if n not in node_ids]
            if miss:
                errs.append(f"{where} nodeIds 不存在：{miss[:6]}")
        if need_char:
            ch = r.get("character")
            if not ch:
                errs.append(f"{where} 缺 character")
            elif known_chars is not None and ch not in known_chars:
                errs.append(f"{where} character 未在 characters.json 中：{ch}")
            cg = r.get("cgPrefix")
            if not cg:
                errs.append(f"{where} 缺 cgPrefix")
            elif known_cg_prefixes is not None and cg not in known_cg_prefixes:
                errs.append(f"{where} cgPrefix 不存在：{cg}")
        label = str(r.get("label", ""))
        if label and len(label) > 12:
            errs.append(f"{where} label 过长（≤12 字）：{label}")

    check_route(common, "common", need_char=False)

    seen_ids = set()
    for i, r in enumerate(routes):
        if not isinstance(r, dict):
            errs.append(f"routes[{i}] 不是对象")
            continue
        check_route(r, f"routes[{i}]", need_char=True)
        rid = r.get("id")
        if rid in seen_ids:
            errs.append(f"routes[{i}] id 重复：{rid}")
        seen_ids.add(rid)

    # 页段不能重叠（这是模型最容易犯的错）
    spans = []
    for name, r in [("common", common)] + [(f"routes[{i}]", r) for i, r in enumerate(routes) if isinstance(r, dict)]:
        sp, ep = r.get("startPage"), r.get("endPage")
        if _is_int(sp) and _is_int(ep) and sp <= ep:
            spans.append((sp, ep, name))
    spans.sort()
    for a, b in zip(spans, spans[1:]):
        if b[0] <= a[1]:
            errs.append(f"页段重叠：{a[2]}({a[0]}-{a[1]}) 与 {b[2]}({b[0]}-{b[1]})")

    # nodeIds 不能一号多用
    owner: dict[str, str] = {}
    all_routes = [("common", common)] + [(f"routes[{i}]", r) for i, r in enumerate(routes) if isinstance(r, dict)]
    for name, r in all_routes:
        for n in (r.get("nodeIds") or []):
            if n in owner and owner[n] != name:
                errs.append(f"node {n} 同时属于 {owner[n]} 和 {name}")
            owner[n] = name

    return errs


def validate_coverage(obj: dict[str, Any], all_node_ids: set[str]) -> list[str]:
    """覆盖性检查：每个剧本块必须被某条线认领，不能漏（漏了就是剧情树里看不到的孤儿段）。"""
    claimed: set[str] = set()
    common = obj.get("common") or {}
    claimed.update(common.get("nodeIds") or [])
    for r in obj.get("routes") or []:
        claimed.update(r.get("nodeIds") or [])
    missing = sorted(all_node_ids - claimed)
    if missing:
        return [f"有 {len(missing)} 个剧本块没被任何线认领：{missing[:10]}"]
    return []


if __name__ == "__main__":
    import sys
    p = Path(sys.argv[1])
    data = json.loads(p.read_text(encoding="utf-8"))
    errs = validate_routes(data)
    print("PASS" if not errs else "\n".join(errs))
