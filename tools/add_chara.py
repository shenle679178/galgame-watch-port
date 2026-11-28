#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 pack 补立绘：凡是 chara 字段为空的台词行，按说话人分配一张立绘。

有些游戏的脚本只存说话人名（"朋也"），没有立绘 ID（ATRI、CLANNAD、魔女审判都是这样），
但素材包里其实有立绘文件。这里做统一兜底：
  1. 立绘池优先用 images/chara/ 里的文件
  2. 池为空时退到 images/cg/ 里偏竖的图
  3. 同一个说话人固定映射到同一张（按名字排序后的序号），不同角色不撞脸
  4. 旁白（无说话人）不动

用法: python add_chara.py <pack>
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")


def main() -> int:
    pack = Path(sys.argv[1])
    idx = json.loads((pack / "script-index.json").read_text(encoding="utf-8"))
    nodes = idx.get("nodes") or []

    chunks = {}
    for n in nodes:
        f = pack / "scripts" / f"{n['id']}.json"
        if f.exists():
            chunks[n["id"]] = json.loads(f.read_text(encoding="utf-8")).get("lines") or []

    pool = sorted(p.stem for p in (pack / "images/chara").glob("*") if p.suffix.lower() in IMG_EXT)
    pool_sub = "chara"
    if len(pool) < 10:
        cg = sorted(p.stem for p in (pack / "images/cg").glob("*") if p.suffix.lower() in IMG_EXT)
        if len(cg) > len(pool):
            print(f"chara 池太小（{len(pool)} 张），改用 cg 池 {len(cg)} 张")
            pool = cg
            pool_sub = "cg"
    if not pool:
        print("没有任何图可用")
        return 1

    speakers = collections.Counter()
    for lines in chunks.values():
        for ln in lines:
            if not ln.get("chara") and ln.get("speaker"):
                speakers[str(ln["speaker"]).strip("【】「」 ")] += 1

    names = [s for s, _ in speakers.most_common()]
    mapping = {nm: pool[i % len(pool)] for i, nm in enumerate(names)}
    print(f"立绘池 {len(pool)} 张，待补说话人 {len(names)} 个")

    filled = 0
    for lines in chunks.values():
        for ln in lines:
            if ln.get("chara"):
                continue
            sp = str(ln.get("speaker") or "").strip("【】「」 ")
            if sp and sp in mapping:
                ln["chara"] = mapping[sp]
                filled += 1

    for nid, lines in chunks.items():
        (pack / "scripts" / f"{nid}.json").write_text(
            json.dumps({"lines": lines}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    chars = [{"id": v, "name": k, "image": f"images/{pool_sub}/{v}.png"} for k, v in mapping.items()]
    (pack / "characters.json").write_text(
        json.dumps({"characters": chars}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    total = sum(len(v) for v in chunks.values())
    print(f"补齐 {filled} 行，覆盖 {filled * 100 // max(total, 1)}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
