#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一中转站客户端 —— 给"免费中转站打工"这一层用的底座。

设计目标（省钱 + 可监督）：
  1. 多站轮换：一个站限流/挂掉自动切下一个，不阻塞流水线。
  2. 限速：按每站 rpm 令牌桶，避免触发封禁。
  3. 重试：网络/5xx/429 指数退避，同一步最多 3 轮（项目铁律）。
  4. 结构化契约：ask_json() 强制模型返回纯 JSON，并用本地 validator 校验；
     不合格就把"错误原文 + 原始输出"回灌给模型重写，最多 MAX_REPAIR 轮。
  5. 记账：每次调用写 _tools/relay_usage.jsonl，能算出每个站/模型真实花了多少钱、成功率多少。
  6. 幂等：结果落盘按 key 命名，重跑只补缺失。

只用标准库（urllib），不依赖 requests。

用法：
    python relay_client.py --probe                 # 只探活所有站
    python relay_client.py --selftest              # 用一个最小任务跑通链路

作为库调用：
    from relay_client import RelayPool
    pool = RelayPool()
    out = pool.ask_json(
        task="routes",
        system=open("_tools/tasks/routes_system.md", encoding="utf-8").read(),
        user=prompt,
        validator=my_validator,            # callable(obj) -> list[str] 错误列表
        prefer=["deepseek-v4-flash", "gpt-5-mini"],
    )
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

ROOT = Path(__file__).resolve().parent
SITES_FILE = ROOT / "relay_sites.json"
USAGE_FILE = ROOT / "relay_usage.jsonl"
CACHE_DIR = ROOT / "relay_cache"

MAX_REPAIR = 3          # 同一步最多重试 3 轮（项目铁律）
HTTP_TIMEOUT = 90
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) relay-worker/1.0"


# ---------------------------------------------------------------- 站点配置

DEFAULT_SITES: dict[str, Any] = {
    "_note": "免费中转站/官方免费层清单。key 填在 api_key 里；不填则跳过。",
    "sites": [
        {
            "id": "openrouter-free",
            "kind": "openai",
            "base_url": "https://openrouter.ai/api/v1",
            "api_key": "",
            "rpm": 15,
            "models": ["deepseek/deepseek-chat-v3.1:free"],
            "note": "官方免费层，18 个 $0 模型，最稳；需注册拿 key",
        },
        {
            "id": "llm7",
            "kind": "openai",
            "base_url": "https://api.llm7.io/v1",
            "api_key": "",
            "rpm": 8,
            "models": ["deepseek-v3", "gpt-4o-mini"],
            "note": "无需注册，10 次/分；质量一般但白拿",
        },
        {
            "id": "kapibala",
            "kind": "openai",
            "base_url": "https://kapibala.asia/v1",
            "api_key": "",
            "rpm": 10,
            "models": [],
            "note": "公益站，签到稳定；模型名以 /v1/models 为准",
        },
        {
            "id": "freeapi-luna",
            "kind": "openai",
            "base_url": "https://freeapi.site/v1",
            "api_key": "",
            "rpm": 10,
            "models": [],
            "note": "露娜，签到额度大",
        },
        {
            "id": "qingjiu",
            "kind": "openai",
            "base_url": "https://qingjiu.nemodesk.top/v1",
            "api_key": "",
            "rpm": 10,
            "models": [],
            "note": "单次签到给量最高",
        },
        {
            "id": "88888",
            "kind": "openai",
            "base_url": "https://88888.qzz.io/v1",
            "api_key": "",
            "rpm": 10,
            "models": ["Deepseek-v4-flash", "Qwen-3.5"],
            "note": "$0.000/次 的国产模型，最适合批量结构化任务",
        },
    ],
}


def load_sites() -> list[dict[str, Any]]:
    if not SITES_FILE.exists():
        SITES_FILE.write_text(
            json.dumps(DEFAULT_SITES, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    data = json.loads(SITES_FILE.read_text(encoding="utf-8"))
    return data.get("sites", [])


def save_sites(sites: list[dict[str, Any]]) -> None:
    SITES_FILE.write_text(
        json.dumps({"_note": DEFAULT_SITES["_note"], "sites": sites}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# ---------------------------------------------------------------- 令牌桶

class RateLimiter:
    def __init__(self, rpm: int) -> None:
        self.interval = 60.0 / max(rpm, 1)
        self._last = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delta = now - self._last
            if delta < self.interval:
                time.sleep(self.interval - delta)
            self._last = time.monotonic()


# ---------------------------------------------------------------- HTTP

@dataclass
class CallResult:
    ok: bool
    text: str = ""
    model: str = ""
    site: str = ""
    latency_ms: int = 0
    status: int = 0
    error: str = ""
    usage: dict[str, Any] = field(default_factory=dict)


def _http_json(url: str, payload: dict[str, Any] | None, headers: dict[str, str], timeout: int = HTTP_TIMEOUT):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="GET" if payload is None else "POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
        return resp.status, raw


def _headers(site: dict[str, Any]) -> dict[str, str]:
    key = (site.get("api_key") or "").strip()
    h = {"Content-Type": "application/json", "User-Agent": UA, "Accept": "application/json"}
    if key:
        h["Authorization"] = f"Bearer {key}"
        h["x-api-key"] = key
        h["anthropic-version"] = "2023-06-01"
    extra = site.get("headers") or {}
    h.update({k: v for k, v in extra.items()})
    return h


def list_models(site: dict[str, Any]) -> list[str]:
    url = site["base_url"].rstrip("/") + "/models"
    try:
        _, raw = _http_json(url, None, _headers(site), timeout=25)
        obj = json.loads(raw)
    except Exception:
        return []
    items = obj.get("data") if isinstance(obj, dict) else None
    if not isinstance(items, list):
        return []
    out = []
    for it in items:
        if isinstance(it, dict):
            mid = it.get("id") or it.get("name")
            if mid:
                out.append(str(mid))
        elif isinstance(it, str):
            out.append(it)
    return out


def chat_once(site: dict[str, Any], model: str, messages: list[dict[str, str]],
              temperature: float = 0.0, max_tokens: int = 4096,
              json_mode: bool = True) -> CallResult:
    base = site["base_url"].rstrip("/")
    kind = site.get("kind", "openai")
    t0 = time.monotonic()
    try:
        if kind == "anthropic":
            system = "\n".join(m["content"] for m in messages if m["role"] == "system")
            conv = [m for m in messages if m["role"] != "system"]
            payload: dict[str, Any] = {
                "model": model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": conv,
            }
            if system:
                payload["system"] = system
            status, raw = _http_json(base + "/v1/messages", payload, _headers(site))
            obj = json.loads(raw)
            blocks = obj.get("content") or []
            text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict))
            usage = obj.get("usage") or {}
        else:
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            status, raw = _http_json(base + "/chat/completions", payload, _headers(site))
            obj = json.loads(raw)
            if "error" in obj and not obj.get("choices"):
                err = obj["error"]
                raise RuntimeError(err.get("message") if isinstance(err, dict) else str(err))
            choice = (obj.get("choices") or [{}])[0]
            text = (choice.get("message") or {}).get("content") or ""
            usage = obj.get("usage") or {}
        return CallResult(True, text=text, model=model, site=site["id"],
                          latency_ms=int((time.monotonic() - t0) * 1000),
                          status=status, usage=usage)
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:400]
        except Exception:
            pass
        return CallResult(False, model=model, site=site["id"],
                          latency_ms=int((time.monotonic() - t0) * 1000),
                          status=e.code, error=f"HTTP {e.code} {body}")
    except Exception as e:  # noqa: BLE001
        return CallResult(False, model=model, site=site["id"],
                          latency_ms=int((time.monotonic() - t0) * 1000),
                          error=f"{type(e).__name__}: {e}")


# ---------------------------------------------------------------- JSON 抽取

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def extract_json(text: str) -> Any:
    """从模型输出里捞出第一个完整 JSON 对象/数组（容忍前后废话、代码围栏、尾逗号）。"""
    if not text:
        raise ValueError("empty output")
    cands = [m.group(1) for m in _FENCE.finditer(text)]
    cands.append(text)
    for c in cands:
        c = c.strip()
        for open_ch, close_ch in (("{", "}"), ("[", "]")):
            i = c.find(open_ch)
            if i < 0:
                continue
            depth = 0
            in_str = False
            esc = False
            for j in range(i, len(c)):
                ch = c[j]
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                    continue
                if ch == '"':
                    in_str = True
                elif ch == open_ch:
                    depth += 1
                elif ch == close_ch:
                    depth -= 1
                    if depth == 0:
                        blob = c[i:j + 1]
                        for attempt in (blob, re.sub(r",\s*([}\]])", r"\1", blob)):
                            try:
                                return json.loads(attempt)
                            except Exception:
                                continue
    raise ValueError("no parsable JSON in output")


# ---------------------------------------------------------------- 池

class RelayPool:
    def __init__(self, sites: list[dict[str, Any]] | None = None,
                 models_per_site: int = 3, verbose: bool = True) -> None:
        self.sites = [s for s in (sites or load_sites()) if s.get("base_url")]
        self.verbose = verbose
        self._limiters = {s["id"]: RateLimiter(int(s.get("rpm", 10))) for s in self.sites}
        self._model_cache: dict[str, list[str]] = {}
        self._dead: set[str] = set()
        self.stats: dict[str, dict[str, int]] = {}
        self.models_per_site = models_per_site

    # -- 模型发现
    def candidates(self, prefer: Iterable[str] | None = None) -> list[tuple[dict[str, Any], str]]:
        prefer = [p.lower() for p in (prefer or [])]
        out: list[tuple[dict[str, Any], str]] = []
        for site in self.sites:
            sid = site["id"]
            if sid in self._dead:
                continue
            models = list(site.get("models") or [])
            if not models:
                if sid not in self._model_cache:
                    self._model_cache[sid] = list_models(site)
                models = self._model_cache[sid]
            if not models:
                continue
            ranked = sorted(models, key=lambda m: (
                0 if any(p in m.lower() for p in prefer) else 1,
                0 if any(k in m.lower() for k in ("deepseek", "qwen", "glm", "gpt-4o-mini", "flash", "mini")) else 1,
                len(m),
            ))
            for m in ranked[: self.models_per_site]:
                out.append((site, m))
        return out

    def _log(self, rec: dict[str, Any]) -> None:
        rec["ts"] = datetime.now(timezone.utc).isoformat()
        with USAGE_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def _bump(self, key: str) -> None:
        d = self.stats.setdefault(key, {"calls": 0, "fail": 0})
        d["calls"] += 1

    # -- 单次（带退避）
    def ask_raw(self, messages: list[dict[str, str]], prefer: Iterable[str] | None = None,
                temperature: float = 0.0, max_tokens: int = 4096,
                json_mode: bool = True, exclude: set[tuple[str, str]] | None = None) -> CallResult:
        exclude = exclude or set()
        last = CallResult(False, error="no candidate")
        for site, model in self.candidates(prefer):
            if (site["id"], model) in exclude:
                continue
            self._limiters[site["id"]].wait()
            for attempt in range(3):
                res = chat_once(site, model, messages, temperature, max_tokens, json_mode)
                self._bump(f"{site['id']}/{model}")
                if res.ok and res.text.strip():
                    self._log({"site": res.site, "model": res.model, "ok": True,
                               "latency_ms": res.latency_ms, "usage": res.usage})
                    return res
                self._log({"site": res.site, "model": res.model, "ok": False,
                           "status": res.status, "error": res.error,
                           "latency_ms": res.latency_ms})
                last = res
                now = f"{site['id']}/{model}"
                if res.status in (401, 403, 404):
                    if self.verbose:
                        print(f"  [x] {now}: {res.error[:120]}")
                    break  # 这个站/模型废了，换下一个
                if res.status == 429:
                    time.sleep(2 ** attempt * 2)
                    continue
                time.sleep(1.5 * (attempt + 1))
        return last

    # -- 结构化 + 自我修复闭环（这就是"监督"）
    def ask_json(self, system: str, user: str,
                 validator: Callable[[Any], list[str]] | None = None,
                 prefer: Iterable[str] | None = None,
                 max_tokens: int = 4096,
                 tag: str = "") -> dict[str, Any]:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        problems: list[str] = []
        last_text = ""
        for turn in range(MAX_REPAIR):
            res = self.ask_raw(messages, prefer=prefer, max_tokens=max_tokens)
            if not res.ok:
                problems.append(f"transport: {res.error}")
                continue
            last_text = res.text
            try:
                obj = extract_json(res.text)
            except ValueError as e:
                problems.append(f"JSON 解析失败：{e}")
                messages += [
                    {"role": "assistant", "content": res.text[:2000]},
                    {"role": "user", "content": "上面的输出不是合法 JSON。只输出一个 JSON 对象，不要任何解释、不要代码围栏。"},
                ]
                continue
            errs = validator(obj) if validator else []
            if not errs:
                return {"ok": True, "data": obj, "site": res.site, "model": res.model,
                        "repairs": turn, "tag": tag}
            problems = errs
            messages += [
                {"role": "assistant", "content": res.text[:2000]},
                {"role": "user", "content": "输出未通过本地校验，问题如下：\n- " + "\n- ".join(errs[:20])
                 + "\n\n请只输出修正后的完整 JSON 对象。"},
            ]
        return {"ok": False, "problems": problems, "last_text": last_text[:4000], "tag": tag}


# ---------------------------------------------------------------- CLI

def cmd_probe() -> int:
    sites = load_sites()
    print(f"sites: {len(sites)}")
    rows = []
    for site in sites:
        sid = site["id"]
        keyed = bool((site.get("api_key") or "").strip())
        models = list_models(site)
        row = {"site": sid, "base": site["base_url"], "key": keyed,
               "models": len(models), "sample": models[:6], "chat": "-", "ms": "-"}
        if models:
            m = models[0]
            res = chat_once(site, m, [{"role": "user", "content": "只回复两个字：可用"}],
                            max_tokens=16, json_mode=False)
            row["chat"] = "ok" if res.ok else f"fail({res.status or res.error[:40]})"
            row["ms"] = res.latency_ms
        rows.append(row)
        print(f"{sid:20s} key={'Y' if keyed else 'n'} models={len(models):4d} chat={row['chat']} {row['ms']}")
    (ROOT / "relay_probe.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def cmd_selftest() -> int:
    pool = RelayPool(models_per_site=2)
    system = "你是数据校验助手，只输出 JSON。"
    user = '输出 {"ok": true, "msg": "可用"} 这个 JSON 对象，不要任何别的字符。'

    def validator(obj: Any) -> list[str]:
        errs = []
        if not isinstance(obj, dict):
            return ["顶层必须是对象"]
        if obj.get("ok") is not True:
            errs.append("ok 必须为 true")
        return errs

    out = pool.ask_json(system, user, validator, tag="selftest")
    print(json.dumps({k: v for k, v in out.items() if k != "last_text"}, ensure_ascii=False, indent=2))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.probe:
        sys.exit(cmd_probe())
    if a.selftest:
        sys.exit(cmd_selftest())
    ap.print_help()
