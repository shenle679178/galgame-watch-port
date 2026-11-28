# -*- coding: utf-8 -*-
"""RPK 清点：识别作品名、包名、资源结构，判断可逆向性。
用法: python rpk_inventory.py <rpk_dir> [out.json]
"""
import json, os, re, sys, zipfile, collections

IMG = (".png", ".jpg", ".jpeg", ".webp")
AUD = (".mp3", ".wav", ".ogg", ".m4a", ".aac")

def norm(name):
    n = os.path.splitext(name)[0]
    n = re.sub(r"\s*\(\d+\)\s*$", "", n)
    n = re.sub(r"\s+", " ", n).strip()
    return n

def read_json(z, names, cands):
    for c in cands:
        if c in names:
            try:
                return json.loads(z.read(c).decode("utf-8", "replace"))
            except Exception:
                pass
    return None

def probe(path):
    rec = {"file": os.path.basename(path), "mb": round(os.path.getsize(path) / 1048576, 1)}
    try:
        z = zipfile.ZipFile(path)
    except Exception as e:
        rec["error"] = f"zip: {e}"
        return rec
    names = set(z.namelist())
    rec["entries"] = len(names)
    cnt = collections.Counter()
    for n in names:
        low = n.lower()
        if low.endswith(IMG):
            cnt["img"] += 1
        elif low.endswith(AUD):
            cnt["audio"] += 1
        elif low.endswith(".txt"):
            cnt["txt"] += 1
        elif low.endswith(".json"):
            cnt["json"] += 1
        elif low.endswith(".jsc"):
            cnt["jsc"] += 1
        elif n.endswith("/"):
            cnt["dir"] += 1
        else:
            cnt["other"] += 1
    rec.update(dict(cnt))

    man = read_json(z, names, ("manifest.json", "manifest-watch.json", "app.json",
                               "pages/index/manifest.json"))
    if man:
        def pick(*keys):
            for k in keys:
                v = man.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
            return None
        t = pick("name", "title", "appName", "app_name", "label")
        if isinstance(t, dict):
            t = t.get("zh-CN") or t.get("default") or next(iter(t.values()), None)
        rec["title"] = t
        rec["pkg"] = pick("package", "packageName", "app", "id", "bundleName")
        rec["version"] = pick("versionName", "version")
        rec["man_keys"] = list(man.keys())[:12]
    i18n = read_json(z, names, ("i18n/zh-CN.json", "i18n/defaults.json"))
    if i18n:
        rec["i18n"] = {k: v for k, v in list(i18n.items())[:6] if isinstance(v, (str, int))}

    # 剧本/配置目录特征
    dirs = collections.Counter()
    for n in names:
        p = n.split("/")
        if len(p) > 1 and p[0]:
            dirs[p[0]] += 1
    rec["top_dirs"] = dict(dirs.most_common(8))

    # 剧本样本：找几个 txt 看前 80 字节
    txts = sorted(n for n in names if n.lower().endswith(".txt"))
    if txts:
        try:
            head = z.read(txts[0])[:120].decode("utf-8", "replace")
            rec["txt_sample"] = txts[0] + " :: " + head.replace("\n", "\\n")[:100]
        except Exception:
            pass
    rec["txt_files"] = len(txts)
    z.close()
    return rec

def main(root, out=None):
    files = [os.path.join(root, f) for f in os.listdir(root) if f.lower().endswith(".rpk")]
    # 归一化去重，保留体积最大的副本
    best = {}
    for p in files:
        k = norm(os.path.basename(p))
        if k not in best or os.path.getsize(p) > os.path.getsize(best[k]):
            best[k] = p
    recs = []
    for k in sorted(best):
        r = probe(best[k])
        r["norm"] = k
        recs.append(r)
    # 按识别出的 title/包名再归并一次，找出真正重复的作品
    groups = collections.defaultdict(list)
    for r in recs:
        key = (r.get("title") or "") + "|" + (r.get("pkg") or "")
        groups[key].append(r)
    out_data = {"files": recs, "groups": {k: [x["file"] for x in v] for k, v in groups.items()}}
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(out_data, f, ensure_ascii=False, indent=1)
    # 控制台
    print(f"{'title':<26}{'pkg':<34}{'MB':>6}{'img':>6}{'txt':>6}{'jsc':>5}  file")
    for r in sorted(recs, key=lambda x: (x.get("title") or "zz")):
        print(f"{(r.get('title') or '?')[:24]:<26}{(r.get('pkg') or '?')[:32]:<34}"
              f"{r['mb']:>6}{r.get('img',0):>6}{r.get('txt',0):>6}{r.get('jsc',0):>5}  {r['file']}")
    print(f"\n归一化文件 {len(recs)} 个，按 title+pkg 归并后 {len(groups)} 组")
    for k, v in groups.items():
        if len(v) > 1:
            print("  重复组:", k, "->", [x["file"] for x in v])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
