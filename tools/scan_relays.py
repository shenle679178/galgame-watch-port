#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量探测中转站域名可达性（本机可连 ≠ 能用，但不可连一定不能用）。"""

from __future__ import annotations

import concurrent.futures as cf
import json
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

HOSTS = """
openrouter.ai api.llm7.io
agentrouter.org matrix.mzsjai.com free.supxh.xin seekai.cc nofx.one vsllm.com docode.cc
true-sota.com api.hcnsec.cn vyceai.com chatanywhere.tech aaawinn.xyz livelove.dev
newapi.hkkkj.qzz.io tokeness.ai api.iamhc.cn new.xinjianya.top ai.baipiao.co
myapi.creitingameplays.com laisiai.tw.cpolar.io api.futureppo.top beizhi.dedyn.io
ai.chuyel.top kiosapi.com muyuan.do ai.furry.vg free.v36.cm bmapi.020212.xyz
www.mcgrox.top chuan.sylu.cc hjmapi.923578.xyz ai.hybgzs.com newapi.makelove.cloud
free-llm.cups.moe www.uselunora.com api.juziai.cc x666.me fufu.iqach.top ai.1tim.com
88888.qzz.io sharellm.net ultrarouter.org api520.pro freeapi.dgbmc.top v-api.de5.net
aiyiwei.vip api456.me sub.100xlabs.space freeapi.site api.aisz.mom api.cheapcodex.online
api.hlool.top ai.huaibao.top apichat.budsin.dev moyuu.cc ai.qaq.al
sunapi.5201201314.top cli.999554.xyz tierflow.cn 7891vip.cc.cd api.camel-hub.com
unorouter.com ai.daoyivip.com cheaprouter.cc ai.wxctf.com api.319274.xyz api.careke.cn
api.dzzi.ai api.fri5.top api.fuka.win api.jiushi.xin api.jumengai.net fast.qianxing.pro
gemai.huchan.cn i.orangepie.org juziqishui.net kapibala.asia liangjiewis.com
mjj.boluoapi.cn monkeyapi.apimonkey.online nikoapi.xyz open.selart.cc qingjiu.nemodesk.top
shufulei.net tokenmetro.com wqdsjhaoai.site www.aaaapi.fun www.sheapi.top xingya.site
generativelanguage.googleapis.com api.groq.com api.cloudflare.com api.mistral.ai
api-inference.modelscope.cn open.bigmodel.cn api.siliconflow.cn
""".split()

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def hit(host: str, path: str, timeout: int = 6):
    url = f"https://{host}{path}"
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            body = r.read(400).decode("utf-8", "replace")
            return r.status, int((time.monotonic() - t0) * 1000), body
    except urllib.error.HTTPError as e:
        try:
            body = e.read(400).decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, int((time.monotonic() - t0) * 1000), body
    except Exception as e:  # noqa: BLE001
        return 0, int((time.monotonic() - t0) * 1000), f"{type(e).__name__}: {e}"[:80]


def probe(host: str):
    code, ms, body = hit(host, "/v1/models")
    api_alive = code in (200, 401, 403, 404, 405)
    if code == 0:
        code2, ms2, body2 = hit(host, "/")
        return {"host": host, "status": code2, "ms": ms2,
                "alive": code2 in (200, 301, 302, 401, 403),
                "v1": False, "note": body2[:80]}
    return {"host": host, "status": code, "ms": ms, "alive": True, "v1": api_alive,
            "note": body[:80]}


def main() -> int:
    seen, hosts = set(), []
    for h in HOSTS:
        if h not in seen:
            seen.add(h)
            hosts.append(h)
    rows = []
    with cf.ThreadPoolExecutor(max_workers=28) as ex:
        for r in ex.map(probe, hosts):
            rows.append(r)
            flag = "OK " if r["alive"] else "-- "
            print(f"{flag}{r['host']:38s} {r['status']:>4} {r['ms']:>5}ms v1={r['v1']}", flush=True)
    (Path(__file__).parent / "relay_scan.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = [r["host"] for r in rows if r["alive"]]
    v1 = [r["host"] for r in rows if r["v1"]]
    print(f"\nalive {len(ok)}/{len(rows)}   openai-compatible {len(v1)}")
    print("V1:", ", ".join(v1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
