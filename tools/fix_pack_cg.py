# -*- coding: utf-8 -*-
"""剔除伪 CG：有些移植包把"循环动画/动效"也登记进 cg.json（如 DRACU 的 monoloop_motion），
剧本里每行都带它当默认值 → 运行时 cg 非空 → 立绘被屏蔽、背景被一帧动图盖住。

规则：cg 表里 id 命中动画占位命名的条目删掉；剧本里引用这些 id 的行清空 cg。
用法: python fix_pack_cg.py <pack_dir> [...]
"""
import json, os, re, sys, glob

PAT = re.compile(r"^(monoloop|mono_?loop|motion|anim|loop|dynamic)", re.I)

def main(pack):
    cgp = os.path.join(pack, "cg.json")
    if not os.path.exists(cgp):
        print(f"{os.path.basename(pack)}: 无 cg.json"); return
    d = json.load(open(cgp, encoding="utf-8"))
    cgs = d.get("cg") or []
    keep, drop = [], []
    for o in cgs:
        (drop if PAT.match(o.get("id") or "") else keep).append(o)
    if not drop:
        print(f"{os.path.basename(pack)}: cg 表 {len(cgs)} 条，无伪 CG")
        return
    drop_ids = {o["id"] for o in drop}
    # 重排 order
    for i, o in enumerate(keep, 1):
        o["order"] = i
    d["cg"] = keep
    json.dump(d, open(cgp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cleared = 0
    for p in glob.glob(os.path.join(pack, "scripts", "*.json")):
        data = json.load(open(p, encoding="utf-8"))
        hit = False
        for ln in data.get("lines") or []:
            if ln.get("cg") in drop_ids:
                ln["cg"] = None
                cleared += 1
                hit = True
        if hit:
            json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{os.path.basename(pack)}: 删除伪 CG {len(drop)} 个 {sorted(drop_ids)}，剧本清空 {cleared} 行")

if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
