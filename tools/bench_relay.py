#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""中转站模型测速 + JSON 能力基准。用真实任务形状测，别用"你好"。"""

from __future__ import annotations

import concurrent.futures as cf
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relay_client import chat_once, extract_json, load_sites  # noqa: E402

SYS = "你是数据结构化引擎，只输出 JSON，不要任何解释。"
USR = (
    "把下面三行台词判断归属角色，输出 JSON："
    '{"lines":[{"i":1,"char":"fn"},{"i":2,"char":"mz"},{"i":3,"char":"cy"}]}\n'
    "台词：\n1 芳乃：早上好\n2 茉子：早\n3 丛雨：嗯"
)


def one(site: dict, model: str) -> dict:
    t0 = time.monotonic()
    r = chat_once(site, model, [{"role": "system", "content": SYS},
                                {"role": "user", "content": USR}],
                  max_tokens=200, json_mode=True)
    ms = int((time.monotonic() - t0) * 1000)
    ok_json = False
    n_lines = 0
    if r.ok:
        try:
            obj = extract_json(r.text)
            ok_json = isinstance(obj, dict) and isinstance(obj.get("lines"), list)
            n_lines = len(obj.get("lines", [])) if ok_json else 0
        except Exception:
            pass
    return {"model": model, "ok": r.ok, "json": ok_json, "lines": n_lines,
            "ms": ms, "status": r.status, "err": r.error[:70], "usage": r.usage}


def main() -> int:
    sites = {s["id"]: s for s in load_sites()}
    site = sites[sys.argv[1]] if len(sys.argv) > 1 else sites["unorouter"]
    models = sys.argv[2:] or [
        "deepseek-v4-flash:free",
        "glm-5.3-flash:free",
        "gemini-3.6-flash:free",
        "qwen3.7-flash:free",
        "claude-haiku-4-5-20251001:free",
        "gpt-4o:free",
        "kimi-k2.5",
        "minimax-m3.1-flash:free",
    ]
    rows = []
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(one, site, m): m for m in models}
        for f in cf.as_completed(futs):
            r = f.result()
            rows.append(r)
            print(f"{'OK ' if r['json'] else '-- '}{r['model']:42s} {r['ms']:>6}ms "
                  f"json={r['json']} lines={r['lines']} {r['err']}", flush=True)
    rows.sort(key=lambda r: (not r["json"], r["ms"]))
    (Path(__file__).parent / "relay_bench.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    good = [r["model"] for r in rows if r["json"]]
    print("\nusable:", good)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
