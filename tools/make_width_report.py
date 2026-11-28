import csv, collections, os

rows = list(csv.DictReader(open(r'D:\dsh\qqyd_rpk_inventory.csv', encoding='utf-8-sig')))
for r in rows:
    r['w'] = int(r['screen'].split('×')[0])
    r['h'] = int(r['screen'].split('×')[1])


def canon_key(r):
    return (r['debug'] == 'True', r['preview'] == 'True', -int(r['size']), len(r['file']), r['file'])


def canon(rs):
    return sorted(rs, key=canon_key)[0]


out = r'D:\dsh\qqyd_rpk_width.md'
with open(out, 'w', encoding='utf-8-sig') as f:
    f.write('# qqyd RPK 宽度分类（宽/窄）\n\n')
    f.write('- 不是横屏/竖屏分类：以下全部是竖屏画布，只按 **宽度** 分。\n')
    f.write(f'- 共 {len(rows)} 个已解 RPK；另有 3 个二级加密 RPK 无法读取，见末尾。\n\n')
    f.write('## 总表\n\n')
    f.write('| 规格 | 文件数 | 唯一 SHA | 设备判定 |\n|---|---:|---:|---|\n')
    labels = {
        336: '336×480 宽屏（9 Pro / 10 Pro）',
        212: '212×520 窄屏（Band 10 标准）',
        192: '192×400 更窄（Band 9/10 小屏）',
        432: '432×514（Watch 5）',
        216: '216×257（特殊异常包）',
    }
    for w in sorted({r['w'] for r in rows}, reverse=True):
        rs = [r for r in rows if r['w'] == w]
        f.write(f'| {labels.get(w, str(w))} | {len(rs)} | {len({r["sha256"] for r in rs})} | {", ".join(sorted({r["device"] for r in rs}))} |\n')

    for w in [336, 212, 192, 432, 216]:
        rs = [r for r in rows if r['w'] == w]
        f.write(f'\n## {labels.get(w, str(w))}\n\n')
        f.write(f'**{len(rs)} 个文件，{len({r["sha256"] for r in rs})} 个唯一 SHA。**\n\n')
        by = collections.defaultdict(list)
        for r in rs:
            by[r['work']].append(r)
        f.write('| 作品 | 文件数 | 唯一 SHA | 代表 RPK | 设备/备注 |\n')
        f.write('|---|---:|---:|---|---|\n')
        for work, x in sorted(by.items()):
            c = canon(x)
            f.write(f'| {work} | {len(x)} | {len({r["sha256"] for r in x})} | `{c["file"]}` | {c["device"]} |\n')
        # Narrow classes: list all files compactly
        if w in (212, 192, 432, 216):
            f.write('\n**该规格的全部文件名：**\n\n')
            for work, x in sorted(by.items()):
                f.write(f'- **{work}**：' + '、'.join(f'`{r["file"]}`' for r in sorted(x, key=lambda r: r['file'])) + '\n')

    f.write('\n## 怎么选\n\n')
    f.write('- **小米手环 10 Pro / 9 Pro**：选 **336×480 宽屏**；文件名带 `band9`/`b9`/`9Pro` 的优先给 9 Pro，带 `band10pro` 的给 10 Pro，未标的 336 包按通用处理。\n')
    f.write('- **小米手环 10 标准版**：选 **212×520 窄屏**；目前只有《魔女的夜宴》和《难道你是gal高手！？》。\n')
    f.write('- **Band 9 小屏 / 10 小屏兼容**：选 **192×400**（千恋万花 `xb9or10`）。\n')
    f.write('- **Watch 5**：432×514 的 Steins;Gate 版本，不归 10 Pro。\n')
    f.write('- 216×257 是 quiz 的异常包，不建议当正常设备版本。\n')
    f.write('\n## 加密未解\n\n')
    f.write('3 个二级加密 RPK 未解出（密码说明 `0d000721` 读取失败）：\n\n')
    f.write('- `com.bandpro.sianlianwanfa.remade.offirele.release.1.4.1.rpk`\n')
    f.write('- `com.bandpro.sianlianwanfa.remade.offirele.release.1.4.1.r.rpk`\n')
    f.write('- `com.bandpro.sianlianwanfa.remade.offirele.release.1.4.0.r.rpk`\n')
print('wrote', out)
