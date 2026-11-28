#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 pack 里的图片文件名全部改成纯 ASCII。

原因：Android 打包（aapt2/zip）不保证非 ASCII 文件名带 UTF-8 flag，
装到机器上会变成 mojibake（おじい様 -> πüèπüÿπüäµºÿ），
运行时按 JSON 里的原名查不到文件，立绘直接不显示。

做法：非 ASCII 名改成 a<md5前10>，再把所有 json 里的引用一起换掉。
用法: python ascii_names.py <pack> [<pack> ...]
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
ASCII_OK = re.compile(r"^[A-Za-z0-9._\-]+$")


def ascii_stem(stem: str) -> str:
    if ASCII_OK.match(stem):
        return stem
    return "a" + hashlib.md5(stem.encode("utf-8")).hexdigest()[:12]


def process(pack: Path) -> None:
    mapping: dict[str, str] = {}
    renamed = 0
    for sub in ("bg", "chara", "cg", "ui"):
        d = pack / "images" / sub
        if not d.exists():
            continue
        for f in list(d.iterdir()):
            if not f.is_file():
                continue
            if ASCII_OK.match(f.stem):
                continue
            new = ascii_stem(f.stem)
            target = d / (new + f.suffix)
            if target.exists():
                new = new + "_" + hashlib.md5(f.name.encode()).hexdigest()[:4]
                target = d / (new + f.suffix)
            f.rename(target)
            mapping[f.stem] = new
            renamed += 1

    if not mapping:
        print(f"{pack.name}: 已是纯 ASCII，跳过")
        return

    def walk(obj):
        if isinstance(obj, str):
            if obj in mapping:
                return mapping[obj]
            if "/" in obj:
                head, _, tail = obj.rpartition("/")
                stem, dot, ext = tail.partition(".")
                if stem in mapping:
                    return f"{head}/{mapping[stem]}" + (f".{ext}" if dot else "")
            return obj
        if isinstance(obj, list):
            return [walk(x) for x in obj]
        if isinstance(obj, dict):
            return {k: walk(v) for k, v in obj.items()}
        return obj

    touched = 0
    for jf in list(pack.glob("*.json")) + list((pack / "scripts").glob("*.json")):
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except Exception:
            continue
        new = walk(data)
        if new != data:
            jf.write_text(json.dumps(new, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            touched += 1

    print(f"{pack.name}: 改名 {renamed} 个文件，更新 {touched} 个 json")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        process(Path(p))
