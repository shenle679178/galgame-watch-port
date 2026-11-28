# -*- coding: utf-8 -*-
"""把背景补成"每行都有值"：空 bg 沿用上一行有效背景，跨 chunk 也延续。
配合运行时的背景继承，彻底消除"台词掉到黑屏"。

用法: python fix_pack_bg.py <pack_dir> [<pack_dir> ...]
"""
import json, os, sys, glob

def main(pack):
    def load(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    bgs = {o["id"] for o in load(os.path.join(pack, "backgrounds.json"))["backgrounds"]}
    idx_path = os.path.join(pack, "script-index.json")
    idx = load(idx_path) if os.path.exists(idx_path) else {"nodes": []}
    nodes = idx.get("nodes") or []
    order = [n["id"] for n in nodes] if nodes else sorted(
        os.path.basename(p)[:-5] for p in glob.glob(os.path.join(pack, "scripts", "*.json")))

    def key(nid):
        # chunk3 < chunk10 的自然序
        digits = "".join(c for c in nid if c.isdigit())
        return (int(digits) if digits else 0, nid)

    order.sort(key=key)
    carry = None
    filled = 0
    node_fill = 0
    for nid in order:
        p = os.path.join(pack, "scripts", nid + ".json")
        if not os.path.exists(p):
            continue
        d = load(p)
        lines = d.get("lines") or []
        for ln in lines:
            v = ln.get("bg")
            if v and v in bgs:
                carry = v
            else:
                if carry and v != carry:
                    ln["bg"] = carry
                    filled += 1
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))

    # 节点级 bg 也补上（读档直接进某块时用它）
    carry2 = None
    for n in sorted(nodes, key=lambda x: key(x["id"])):
        p = os.path.join(pack, "scripts", n["id"] + ".json")
        if os.path.exists(p):
            d = load(p)
            for ln in d.get("lines") or []:
                v = ln.get("bg")
                if v and v in bgs:
                    carry2 = v
                    break
        if not n.get("bg") and carry2:
            n["bg"] = carry2
            node_fill += 1
    if nodes:
        with open(idx_path, "w", encoding="utf-8") as f:
            json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))

    print(f"{os.path.basename(pack)}: 补 {filled} 行背景, {node_fill} 个节点 bg")

if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
