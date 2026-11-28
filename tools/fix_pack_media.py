# -*- coding: utf-8 -*-
"""洗掉 pack 里错位的媒体引用。
原脚本常见问题：bg 字段里塞了 CG 名 / 角色名（ATRI 的 ev*、hurt、item099）；
运行时查不到背景表 → 静默黑屏。本脚本按 优先级 bg→cg→chara 重新分配。

规则（逐行）：
  v = line.bg
  if v in cg_ids and not line.cg:     line.cg = v;  line.bg = None
  elif v in chara_ids and not line.chara: line.chara = v; line.bg = None
  elif v in bg_ids:                   保持
  else:                               line.bg = None   (none1/none2/未知名 → 清屏)
节点级 bg 查不到 → 置 None（让行内数据决定）。

用法: python fix_pack_media.py <pack_dir> [--dry]
"""
import json, os, sys, shutil, collections

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def ids_of(pack, fn, key):
    p = os.path.join(pack, fn)
    if not os.path.exists(p):
        return set()
    return {o.get("id") for o in load(p).get(key) or [] if o.get("id")}

def main(pack, dry=False):
    bg_ids = ids_of(pack, "backgrounds.json", "backgrounds")
    cg_ids = ids_of(pack, "cg.json", "cg")
    ch_ids = ids_of(pack, "characters.json", "characters")
    print(f"pack={pack}  bg={len(bg_ids)} cg={len(cg_ids)} chara={len(ch_ids)}")

    sdir = os.path.join(pack, "scripts")
    stat = collections.Counter()
    moved = collections.defaultdict(list)
    for fn in sorted(os.listdir(sdir)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(sdir, fn)
        d = load(p)
        changed = False
        for ln in d.get("lines") or []:
            v = ln.get("bg")
            if not v or v in ("none", "-"):
                ln["bg"] = None if v in ("none", "-") else v
                continue
            if v.startswith("none"):
                # none / none1 / none2 = 清屏指令，不能当立绘或背景
                ln["bg"] = None
                stat["bg→clear"] += 1
                changed = True
                continue
            if v in bg_ids:
                stat["bg_ok"] += 1
                continue
            if v in cg_ids:
                if not ln.get("cg"):
                    ln["cg"] = v
                    stat["bg→cg"] += 1
                    if len(moved["ev"]) < 5:
                        moved["ev"].append(v)
                ln["bg"] = None
                changed = True
            elif v in ch_ids:
                if not ln.get("chara"):
                    ln["chara"] = v
                    stat["bg→chara"] += 1
                    if len(moved["ch"]) < 5:
                        moved["ch"].append(v)
                ln["bg"] = None
                changed = True
            else:
                stat["bg→clear"] += 1
                ln["bg"] = None
                changed = True
        if changed and not dry:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, separators=(",", ":"))

    # script-index 的节点级 bg
    ip = os.path.join(pack, "script-index.json")
    if os.path.exists(ip):
        d = load(ip)
        n_changed = 0
        for n in d.get("nodes") or []:
            v = n.get("bg")
            if v and v not in bg_ids:
                n["bg"] = None
                n_changed += 1
        if n_changed and not dry:
            with open(ip, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        stat["node_bg_cleared"] = n_changed

    print("结果:", dict(stat))
    if moved["ev"]:
        print("  转 CG 样例:", moved["ev"])
    if moved["ch"]:
        print("  转立绘样例:", moved["ch"])
    if dry:
        print("  (dry run，未写盘)")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    for p in args:
        main(p, dry)
