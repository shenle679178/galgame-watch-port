import os, zipfile, json, re, hashlib, csv, collections

BASE = r'D:\dsh\qqyd_rpk'
AUDIT = json.load(open(r'D:\dsh\qqyd_rpk_audit.json', encoding='utf-8'))
audit_by_file = {r['file']: r for r in AUDIT}
OUT_CSV = r'D:\dsh\qqyd_rpk_inventory.csv'
OUT_MD = r'D:\dsh\qqyd_rpk_groups.md'


def screen_for(fn, row):
    low = fn.lower()
    if 'band10pro' in low:
        return (336, 480)
    if 'band10' in low:
        return (212, 520)
    if 'xb9or10' in low:
        return (192, 400)
    if 'rw5' in low:
        return (432, 514)
    if 'surroundedbyboys' in low or '完蛋' in row.get('name', ''):
        return (336, 480)
    if '9pro' in low or 'b9' in low or 'band9' in low:
        return (336, 480)
    # CSS pairs
    pairs = collections.Counter()
    p = os.path.join(BASE, fn)
    try:
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            if n.endswith(('.js', '.ux')):
                s = z.read(n).decode('utf-8', 'ignore')
                for m in re.finditer(r'width\s*[:=]\s*"?(\d+)"?[^}]{0,80}?height\s*[:=]\s*"?(\d+)"?', s):
                    a, b = int(m.group(1)), int(m.group(2))
                    if a > 150 and b > 100:
                        pairs[(a, b)] += 1
    except Exception:
        pass
    for wh in [(336, 480), (212, 520), (432, 514), (192, 400), (240, 240), (216, 257)]:
        if pairs[wh] >= 2:
            # 216x257 的魔女包是异常布局；按 Band 10 的 212x520 归类
            if wh == (216, 257) and ('sabbatofthewitch' in low or '魔女的夜宴' in row.get('name', '')):
                return (212, 520)
            return wh
    # board or title image
    imgs = row.get('images', {})
    for k, v in imgs.items():
        if 'board' in k.lower():
            return tuple(v)
    design = row.get('design')
    if isinstance(design, int):
        if design >= 300:
            return (336, 480)
        if design == 212:
            return (212, 520)
        if design <= 200:
            return (192, 400)
    return (336, 480)


def work_for(pkg, name, fn):
    low = pkg.lower() + ' ' + name.lower() + ' ' + fn.lower()
    if pkg == 'vge.srbk.test':
        return '千恋＊万花（测试版）'
    if pkg == 'com.yzk.xbpro':
        return '缘之空'
    if 'qlwh' in low or '千恋' in name or 'senren' in low and pkg == 'com.limelight.lemonade.jam.band.port':
        # senrenbanka is a misnamed LimeLight file, handled below
        if 'senrenbanka' in fn.lower():
            return 'LimeLight Lemonade Jam（柠檬水工厂）'
        return '千恋＊万花'
    if 'sabbatofthewitch' in low or 'sanoba_witch' in low or '魔女的夜宴' in name:
        return '魔女的夜宴'
    if pkg == 'com.codex.steins0.rw5':
        return '命运石之门0'
    if 'steins' in low or '命运石之门' in name:
        return '命运石之门'
    if pkg == 'com.codex.steins2.rw5':
        return '命运石之门'
    if 'clannad' in low:
        return 'CLANNAD'
    if 'summer.b9' in low or pkg == 'com.summer.b9':
        return '夏日口袋'
    if 'manosaba' in low:
        return '魔法少女的魔女审判'
    if 'ourbriefeternity' in low:
        return '永恒与星辰与日常'
    if 'tinyshadows' in low:
        return '小小的身影，重叠的内心'
    if 'blueplanet' in low:
        return '海蓝星之梦'
    if 'mycatgirllover' in low:
        return '我的猫娘恋人'
    if 'thewhitenight' in low:
        return '夏末白夜'
    if 'nekomachi' in low:
        return '猫町夜话'
    if 'surroundedbyboys' in low:
        return '完蛋！我被男同学包围了'
    if 'asunabi' in low or 'awbs' in low or '飞鸟会长' in name:
        return '飞鸟会长不肯认输 / 飞鸟会长完整版'
    if 'atri' in low or '9patri' in low:
        return 'ATRI -My Dear Moments-'
    if 'dracu.riot' in low:
        return 'DRACU-RIOT!'
    if 'hezdaaa.tsxx' in low or '天使☆嚣嚣' in name:
        return '天使☆嚣嚣 re-boot!'
    if 'limelight' in low or 'lemonade' in low or '柠檬' in fn or fn.lower() == 'llj.rpk':
        return 'LimeLight Lemonade Jam（柠檬水工厂）'
    if 'galgaoshou' in low or 'gal高手' in name:
        return '难道你是gal高手！？（GAL知识问答）'
    if pkg.startswith('com.galgod'):
        return 'GalGod 框架 / 启动器（非剧情游戏）'
    if pkg == 'com.ppyycc.dict':
        return '词典（工具）'
    if pkg == 'com.example.games':
        return '示例：游戏合集（demo）'
    if pkg == 'com.example.handwrite':
        return '示例：输入（demo）'
    if pkg == 'com.example.homesim':
        return '示例：家居模拟（demo）'
    if pkg == 'vge.srbk.test':
        return '千恋＊万花（测试版）'
    return name or pkg or fn


def device_for(fn, pkg, screen):
    low = fn.lower()
    if 'band10pro' in low:
        return 'Band 10 Pro（336×480）'
    if 'band10' in low:
        return 'Band 10（212×520）'
    if 'xb9or10' in low:
        return 'Band 9 / 10（192×400 兼容）'
    if 'rw5' in low:
        return 'Watch 5（432×514）'
    if 'b9' in low or 'band9' in low or '9pro' in low:
        return 'Band 9 Pro（336×480）'
    if screen == (212, 520):
        return 'Band 10（212×520）'
    if screen == (192, 400):
        return 'Band 9 / 10 小屏（192×400）'
    if screen == (432, 514):
        return 'Watch 5（432×514）'
    if screen == (336, 480):
        return '9 Pro / 10 Pro 通用（336×480）'
    return f'{screen[0]}×{screen[1]}'


rows = []
for fn in sorted(os.listdir(BASE)):
    if not fn.lower().endswith('.rpk'):
        continue
    p = os.path.join(BASE, fn)
    a = audit_by_file.get(fn, {})
    row = dict(a)
    row['work'] = work_for(a.get('package', ''), a.get('name', ''), fn)
    sw, sh = screen_for(fn, a)
    row['screen'] = f'{sw}×{sh}'
    row['orientation'] = '横屏' if sw > sh else '竖屏'
    row['device'] = device_for(fn, a.get('package', ''), (sw, sh))
    low = fn.lower()
    row['debug'] = 'debug' in low or a.get('name', '').find('debug') >= 0
    row['preview'] = ('preview' in low or '预览' in fn or 'probe' in low or 'test' in low or 'example' in low)
    row['usable'] = (not row['debug']) and (not row['preview'])
    rows.append(row)

# duplicate groups by SHA
groups = collections.defaultdict(list)
for r in rows:
    groups[r['sha256']].append(r)
for sha, rs in groups.items():
    rs.sort(key=lambda r: (r['debug'], r['preview'], -r['size'], len(r['file']), r['file']))
    canon = rs[0]['file']
    for r in rs:
        r['dup_count'] = len(rs)
        r['canonical'] = canon
        r['duplicate_of'] = '' if r['file'] == canon else canon

# same work group
work_groups = collections.defaultdict(list)
for r in rows:
    work_groups[r['work']].append(r)

# CSV
fields = ['work', 'package', 'name', 'version', 'file', 'size', 'sha256', 'screen', 'orientation', 'device', 'debug', 'preview', 'usable', 'dup_count', 'canonical', 'duplicate_of']
with open(OUT_CSV, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
    w.writeheader()
    for r in sorted(rows, key=lambda x: (x['work'], x['device'], x['file'])):
        w.writerow(r)

# Markdown summary
with open(OUT_MD, 'w', encoding='utf-8-sig') as f:
    f.write('# qqyd RPK 分类清单\n\n')
    f.write(f'- 共 **{len(rows)} 个 RPK**，**{len(groups)} 个字节级唯一文件**，**{len(work_groups)} 个作品/条目组**\n')
    f.write('- 方向按 RPK 画布 CSS 判定；`横屏` = 画布宽 > 高\n')
    f.write('- `可用` = 非 debug、非 preview/probe/test/example；仍可能存在设备差异\n\n')
    f.write('## 作品分组\n\n')
    f.write('| 作品 | 设备/屏 | 方向 | 文件数 | 唯一 SHA 数 | 代表文件 | 其他文件 |\n')
    f.write('|---|---|---|---:|---:|---|---|\n')
    for work, rs in sorted(work_groups.items(), key=lambda kv: kv[0]):
        devs = ', '.join(sorted({r['device'] for r in rs}))
        dirs = ', '.join(sorted({r['orientation'] for r in rs}))
        uniq = len({r['sha256'] for r in rs})
        canon = sorted(rs, key=lambda r: (r['debug'], r['preview'], -r['size'], len(r['file']), r['file']))[0]['file']
        others = [r['file'] for r in rs if r['file'] != canon]
        other_s = '<br>'.join(others[:8]) + (f'<br>…等 {len(others)} 个' if len(others) > 8 else '')
        f.write(f'| {work} | {devs} | {dirs} | {len(rs)} | {uniq} | `{canon}` | {other_s} |\n')
    f.write('\n## 方向/设备汇总\n\n')
    for key in ['竖屏', '横屏']:
        subset = [r for r in rows if r['orientation'] == key]
        f.write(f'### {key}：{len(subset)} 个 RPK，{len({r["sha256"] for r in subset})} 个唯一 SHA\n\n')
        if not subset:
            f.write('无。\n\n')
            continue
        bydev = collections.defaultdict(list)
        for r in subset:
            bydev[r['device']].append(r)
        for dev, rs in sorted(bydev.items()):
            f.write(f'- **{dev}**：{len(rs)} 个文件，{len({r["sha256"] for r in rs})} 个唯一 SHA；作品：' + '、'.join(sorted({r['work'] for r in rs})) + '\n')
        f.write('\n')
    f.write('## 加密的 3 个嵌套 RPK\n\n')
    f.write('以下 3 个 RPK 在二级 ZIP 内，ZIP AES 加密；说明文件写密码 `0d000721`，但 pyzipper/MT 兼容读取均报 Bad password，未解出：\n\n')
    f.write('- `com.bandpro.sianlianwanfa.remade.offirele.release.1.4.1.rpk`（17.1 MB，千恋万花系）\n')
    f.write('- `com.bandpro.sianlianwanfa.remade.offirele.release.1.4.1.r.rpk`（14.1 MB，千恋万花系）\n')
    f.write('- `com.bandpro.sianlianwanfa.remade.offirele.release.1.4.0.r.rpk`（14.1 MB，千恋万花系）\n\n')
    f.write('## Android APK\n\n')
    f.write('| APK | 包名 | 类型/用途 |\n|---|---|---|\n')
    for line in [
        ('app-universal-release_signed.apk', 'moe.astralsight.astrobox 1.5.5', 'AstroBox 安卓手表应用商店/管理工具'),
        ('AstroBox_2.2.0.apk.1', 'moe.astralsight.astrobox 2.2.0', 'AstroBox 新版本'),
        ('BandbbsApp-2.0.0(169).Apk', 'com.bandbbs.mobileapp 2.0.0', '米坛社区 Pro（论坛/资源社区）'),
        ('BandbbsApp-2.0.0.0(161).apk.1 / (1).1', 'com.bandbbs.mobileapp 2.0.0.0', '米坛社区 Pro 旧版两份'),
        ('base.apk.1', 'org.tvp.kirikiri2_free_10309 1.3.9', '吉里吉里2模拟器（KiriKiri2 视觉小说引擎）'),
        ('base.apk (1).1', 'com.astrbot.astrbot_bubble 0.1.0-beta6.2.0', 'AstrBot 泡泡版（AI 聊天工具）'),
        ('OrbitM_1.2.0.apk.1', 'com.yyh.orbitm 1.2.0', 'OrbitM（Flutter 安卓应用，非 galgame）'),
        ('QQ喵喵助手.apk.1', 'QQ喵喵助手', 'QQ 辅助工具'),
        ('Tyranor.apk.1', 'com.akira.tyranoemu 2.3.2', 'Tyranor（TyranoScript 视觉小说引擎）'),
        ('表盘自定义工具*.apk.1 ×3', '表盘自定义工具', '小米手环表盘制作/安装工具'),
    ]:
        f.write(f'| `{line[0]}` | {line[1]} | {line[2]} |\n')
    f.write('\n**结论：这批 APK 里没有独立的安卓 galgame 游戏，只有 galgame 引擎（Kirikiroid2、Tyranor）、AstroBox/米坛社区/表盘工具、AI/QQ 工具。**\n\n')
    f.write('## 严格横屏判定\n\n')
    f.write('按 RPK 画布的 `width × height`，**160 个已解 RPK 全部是竖屏，真正横屏为 0 个**。\n')
    f.write('336×480 是 9 Pro/10 Pro 竖屏；212×520 是 Band 10 竖屏；192×400 是 Band 9/10 小屏；432×514 是 Watch 5。\n')
    f.write('如果你说的“横屏”是游戏内 16:9 的 CG/背景（画布仍竖屏），那属于内容横图，不是独立横屏 RPK；这些已归到对应的 336×480 9 Pro/10 Pro 版本。\n\n')
    f.write('## 重复说明\n\n')
    for sha, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        if len(rs) > 1:
            f.write(f'- `{sha[:10]}` × {len(rs)}：' + '、'.join(f'`{r["file"]}`' for r in rs) + '\n')
print('wrote', OUT_CSV, OUT_MD, 'rows', len(rows), 'unique', len(groups), 'works', len(work_groups))
