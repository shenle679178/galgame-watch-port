#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""端到端闭环测试：模板 → 免费站模型 → 本地校验 → 不合格打回。
用假的多角色剧本块统计，验证监督层真的能拦住错答案。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from relay_client import RelayPool  # noqa: E402
from route_schema import validate_routes, validate_coverage  # noqa: E402

SYS = (ROOT / "tasks" / "routes_system.md").read_text(encoding="utf-8")

USER = """作品名: 测试作品
总页数: 2400
CG 前缀候选: ev1, ev2, ev3
角色表: fn=芳乃, mz=茉子, cy=丛雨
剧本块（ID 起始页 结束页 主导角色 TOP3 | 专属CG前缀 | 选项文本）:
chunk1 1 400 fn:40% mz:35% cy:25% | - | -
chunk2 401 800 fn:34% mz:33% cy:33% | - | 「要跟谁一起回去？」
chunk3 801 1200 fn:88% mz:6% cy:6% | ev1 | -
chunk4 1201 1600 mz:90% fn:5% cy:5% | ev2 | -
chunk5 1601 2000 cy:91% mz:5% fn:4% | ev3 | -
chunk6 2001 2400 fn:45% mz:30% cy:25% | - | -
"""

NODES = {"chunk1", "chunk2", "chunk3", "chunk4", "chunk5", "chunk6"}
CHARS = {"fn", "mz", "cy"}
CG = {"ev1", "ev2", "ev3"}


def validator(obj) -> list[str]:
    errs = validate_routes(obj, node_ids=NODES, known_chars=CHARS, known_cg_prefixes=CG)
    if not errs:
        errs = validate_coverage(obj, NODES)
    return errs


def main() -> int:
    pool = RelayPool(models_per_site=3)
    out = pool.ask_json(SYS, USER, validator,
                        prefer=["deepseek", "flash", "glm", "gemini"],
                        max_tokens=1200, tag="pipeline-selftest")
    print("ok:", out.get("ok"), "site:", out.get("site"), "model:", out.get("model"),
          "repairs:", out.get("repairs"))
    if out.get("ok"):
        print(json.dumps(out["data"], ensure_ascii=False, indent=2))
    else:
        print("problems:", out.get("problems"))
        print("last_text:", out.get("last_text", "")[:600])
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
