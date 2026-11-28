# -*- coding: utf-8 -*-
"""APK 内资源完整性审计（对齐 Model.kt 的真实 schema）。
用法: python audit_apk.py <apk> [<apk> ...]
检查项：
  1. 三类资源表(bg/chara/cg)里的 image 路径是否真实存在于 images/
  2. 剧本每行引用的 bg/chara/cg id 是否在表中登记（查不到=运行时静默丢图/黑屏）
  3. 有说话人的行里，立绘缺失比例
"""
import json, sys, zipfile, collections, os

B = "assets/resource-pack/"

def audit(apk):
    print("=" * 74)
    print("APK:", os.path.basename(apk), f"({os.path.getsize(apk)/1048576:.1f} MB)")
    z = zipfile.ZipFile(apk)
    names = set(z.namelist())
    files_in_images = {n[len(B):] for n in names if n.startswith(B + "images/")}

    def load(fn):
        p = B + fn
        if p not in names:
            print(f"  !! 缺 {fn}")
            return None
        return json.loads(z.read(p).decode("utf-8"))

    man = load("manifest.json") or {}
    print(f"  标题: {man.get('title')}  start={man.get('startNode')}")
    tcount = collections.Counter()
    for n in files_in_images:
        parts = n.split("/")
        tcount[parts[1] if len(parts) > 2 else "(root)"] = tcount.get(parts[1] if len(parts) > 2 else "(root)", 0) + 1
    print(f"  images 实体: {len(files_in_images)}  {dict(tcount)}")

    def tbl(fn, key):
        d = load(fn)
        out = {}
        if not d:
            return out
        for o in d.get(key) or []:
            i = o.get("id")
            if i:
                out[i] = o
        return out

    bgs = tbl("backgrounds.json", "backgrounds")
    chs = tbl("characters.json", "characters")
    cgs = tbl("cg.json", "cg")

    for label, t in (("backgrounds", bgs), ("characters", chs), ("cg", cgs)):
        miss = [v.get("image") for v in t.values() if v.get("image") not in files_in_images]
        print(f"  {label}: 登记 {len(t)}  图缺失 {len(miss)}" + (f"  例: {miss[:3]}" if miss else ""))

    # 剧本
    idx = load("script-index.json")
    nodes = (idx or {}).get("nodes") or []
    chunk_files = sorted(n[len(B + "scripts/"):] for n in names if n.startswith(B + "scripts/"))
    print(f"  节点 {len(nodes)}  chunk 文件 {len(chunk_files)}")

    stat = collections.Counter()
    dangling = collections.Counter()
    d_sample = collections.defaultdict(list)
    for f in chunk_files:
        d = json.loads(z.read(B + "scripts/" + f).decode("utf-8"))
        for ln in d.get("lines") or []:
            stat["lines"] += 1
            sp = (ln.get("speaker") or "").strip()
            if sp:
                stat["speaker_lines"] += 1
            for fld, table in (("bg", bgs), ("chara", chs), ("cg", cgs)):
                v = ln.get(fld)
                if not v or v in ("none", "-"):
                    continue
                stat[f"ref_{fld}"] += 1
                if v not in table:
                    dangling[fld] += 1
                    if len(d_sample[fld]) < 4:
                        d_sample[fld].append((f, sp, v))
            # 立绘覆盖率：有说话人的行里，chara 有效或被 CG 覆盖
            if sp:
                has = bool(ln.get("chara")) or bool(ln.get("cg"))
                if has:
                    stat["speaker_with_img"] += 1
        # 节点级 bg 也查一次
    for n in nodes:
        v = n.get("bg")
        if v and v not in ("none", "-") and v not in bgs:
            dangling["node_bg"] += 1
            if len(d_sample["node_bg"]) < 4:
                d_sample["node_bg"].append((n.get("id"), "node", v))

    print(f"  剧本行 {stat['lines']}  有说话人 {stat['speaker_lines']}  该有图且有图 {stat['speaker_with_img']}")
    ok = True
    for fld in ("bg", "chara", "cg", "node_bg"):
        if stat[f"ref_{fld}"] or dangling[fld]:
            tag = "OK" if not dangling[fld] else "断链"
            print(f"    {fld:8s} 引用 {stat.get('ref_'+fld,0):6d}  断 {dangling[fld]:5d}  {tag}"
                  + ("" if not dangling[fld] else f"   例: {d_sample[fld]}"))
            if dangling[fld]:
                ok = False
    # 图命中率
    hit = len(files_in_images) - sum(
        1 for v in list(bgs.values()) + list(chs.values()) + list(cgs.values())
        if v.get("image") not in files_in_images)
    print("  结论:", "全部引用可解析" if ok else "存在断链（运行时静默无图）")
    return ok

if __name__ == "__main__":
    for a in sys.argv[1:]:
        audit(a)
