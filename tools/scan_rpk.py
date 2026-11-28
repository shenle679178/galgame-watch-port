#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描 RPK（Vela 应用包 = zip）内部结构，判定剧本/素材的组织方式。

输出 JSON + 控制台摘要：
  - 顶层目录分布
  - 脚本候选（script*/story/*.txt/*.json）
  - 图片目录（cimg/bcgi/evig/background/character...）
  - 判定 kind: scriptdata-json / story-flow / custom / unknown
"""

from __future__ import annotations

import collections
import json
import re
import sys
import zipfile
from pathlib import Path

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
SCRIPT_HINT = re.compile(r"(script|story|scenario|text|novel|dialog|event)", re.I)


def classify(names: list[str]) -> dict:
    files = [n for n in names if not n.endswith("/")]
    tops = collections.Counter(n.split("/")[0] for n in files)
    imgs = [n for n in files if n.lower().endswith(IMG_EXT)]
    txts = [n for n in files if n.lower().endswith((".txt", ".json", ".js", ".ts"))]
    scripts = [n for n in txts if SCRIPT_HINT.search(n)]
    # scriptData 一族
    scriptdata = [n for n in files if re.search(r"scriptData\d+\.txt$", n, re.I)]
    # common/story 事件流
    story = [n for n in files if re.search(r"(^|/)story/", n, re.I) and n.lower().endswith((".txt", ".json"))]
    img_dirs = collections.Counter("/".join(n.split("/")[:-1]) for n in imgs)
    big = sorted(files, key=lambda n: 0)[:0]
    kind = "unknown"
    if scriptdata:
        kind = "scriptdata-json"
    elif story or (scripts and "story" in " ".join(story).lower()):
        kind = "story-flow"
    elif scripts:
        kind = "custom-json"
    return {
        "files": len(files), "images": len(imgs), "texts": len(txts),
        "kind": kind,
        "top": tops.most_common(12),
        "scriptdata": scriptdata[:3],
        "story": story[:5],
        "scripts": [s for s in scripts if s not in scriptdata][:8],
        "img_dirs": img_dirs.most_common(10),
        "sample_imgs": imgs[:3],
    }


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]]
    out = {}
    for p in paths:
        try:
            with zipfile.ZipFile(p) as z:
                names = z.namelist()
                info = classify(names)
                sizes = {}
                for n in names:
                    if not n.endswith("/"):
                        try:
                            sizes[n] = z.getinfo(n).file_size
                        except Exception:
                            pass
                info["largest"] = sorted(sizes.items(), key=lambda kv: -kv[1])[:5]
        except Exception as e:  # noqa: BLE001
            out[p.name] = {"error": f"{type(e).__name__}: {e}"}
            print(f"{p.name}: ERROR {e}")
            continue
        out[p.name] = info
        print(f"\n=== {p.name}  [{info['kind']}]  files={info['files']} imgs={info['images']} texts={info['texts']}")
        print("  top:", info["top"][:6])
        print("  scriptdata:", info["scriptdata"])
        print("  story:", info["story"])
        print("  scripts:", info["scripts"])
        print("  img_dirs:", info["img_dirs"][:5])
        print("  largest:", [(n.split('/')[-1], round(s / 1048576, 2)) for n, s in info["largest"]])
    Path("_tools/rpk_scan.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
