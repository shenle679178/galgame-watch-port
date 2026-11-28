# -*- coding: utf-8 -*-
"""按说话人重建立绘映射（修正 add_chara.py 的道具图错配与 id 覆盖问题）。

问题成因：
  1) characters.json 的 id 复用（ATRI 52 个说话人挤进 23 个 id），PackLoader 用
     Map 装载，同名 id 后者覆盖前者 → 说话人名显示错乱。
  2) 立绘池里混入道具/特效图（鞋、日历、爆闪、烟雾），角色显示成一双鞋。

本脚本：
  - 以「说话人名」为 id，重建 characters.json（一说话人一条，绝不重名）
  - 只从规则指定的图池取图；一个角色多张图时按台词文本哈希稳定选图（读起来像换表情）
  - 主角 / 声音 / 播报类 → 不显示立绘（galgame 常规表现）
  - 同时改写 scripts/*.json 的 chara 字段

用法:
  python fix_chara_map.py <pack_dir> <rules.json>
rules.json 格式:
  {
    "map":   {"亚托莉": ["images/chara/itemATRI.png"], "水菜萌": ["images/chara/sd004a.png"]},
    "default": ["images/chara/ATd1p1f1.png"],   // 未列出的说话人；null 表示不显示
    "no_image": ["夏生", "广播", "电视"]         // 强制不显示立绘
  }
"""
import json, os, sys, glob, hashlib, collections

def h32(s):
    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16)

def main(pack, rules_path):
    rules = json.load(open(rules_path, encoding="utf-8"))
    rmap = rules.get("map") or {}
    default = rules.get("default")
    no_image = set(rules.get("no_image") or [])

    sdir = os.path.join(pack, "scripts")
    files = sorted(glob.glob(os.path.join(sdir, "*.json")))

    # 1) 先统计说话人
    speakers = collections.Counter()
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for ln in d.get("lines") or []:
            s = (ln.get("speaker") or "").strip()
            if s:
                speakers[s] += 1

    # 2) 决定每个说话人的图池
    def pool_for(name):
        if name in no_image:
            return None
        if name in rmap:
            return rmap[name] or None
        return default or None

    # 3) 建立 characters 表（id = 说话人名 或 说话人名#k）
    chars = []          # 输出行
    index = {}          # (name, img) -> id
    def reg(name, img):
        key = (name, img)
        if key in index:
            return index[key]
        cid = name if all(o["name"] != name for o in chars) else f"{name}#{len(index)}"
        index[key] = cid
        chars.append({"id": cid, "name": name, "image": img})
        return cid

    stat = collections.Counter()
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for ln in d.get("lines") or []:
            s = (ln.get("speaker") or "").strip()
            old = ln.get("chara")
            pool = pool_for(s) if s else None
            if not pool:
                if old:
                    stat["cleared"] += 1
                ln["chara"] = None
                continue
            img = pool[h32((ln.get("text") or "") + (s or "")) % len(pool)]
            ln["chara"] = reg(s, img)
            stat["set"] += 1
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))

    out = os.path.join(pack, "characters.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"characters": chars}, f, ensure_ascii=False, indent=1)

    print(f"pack={pack}")
    print(f"  说话人 {len(speakers)}  登记角色 {len(chars)}  行立绘 {stat['set']}  清除 {stat['cleared']}")
    imgs = collections.Counter(o["image"] for o in chars)
    for k, v in imgs.items():
        print(f"    {v:4d} 个角色使用  {k}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
