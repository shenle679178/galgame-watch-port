import json, os, glob, shutil, re, collections

SRC = r'D:\dsh\yuankong_rpk'
OUT = r'D:\dsh\yuankong-pack'
COMMON = os.path.join(SRC, 'common')
SCRIPTS = os.path.join(COMMON, 'script')
for sub in ['images/bg', 'images/chara', 'images/cg', 'images/ui', 'scripts']:
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

# ---------- scripts ----------
raw = {}
speaker_by_char = collections.defaultdict(collections.Counter)
files = sorted(glob.glob(os.path.join(SCRIPTS, '*.txt')),
               key=lambda p: int(''.join(c for c in os.path.basename(p) if c.isdigit())))
for f in files:
    d = json.load(open(f, encoding='utf-8'))
    for k, v in d.items():
        try:
            pid = int(k)
        except Exception:
            continue
        raw[pid] = v
        if v.get('c') and v.get('s'):
            speaker_by_char[str(v['c'])][v['s']] += 1

ids = sorted(raw)
missing_pages = [i for i in range(1, max(ids) + 1) if i not in raw]

# insert a visible gap marker so the reader is not silently skipped
items = []
last_bg = ''
for pid in ids:
    if items:
        prev = items[-1][0]
        if pid > prev + 1:
            gap = pid - prev - 1
            items.append((prev + 0.5, {
                'b': last_bg or 'black',
                't': f'（原 RPK 缺少 {prev + 1}–{pid - 1} 共 {gap} 页，疑似删减场景；以下从 {pid} 继续）',
            }))
    v = raw[pid]
    if v.get('b'):
        last_bg = str(v['b'])
    items.append((pid, v))

# ---------- image inventory ----------
bg_files = sorted(glob.glob(os.path.join(COMMON, 'bcgi', '*.jpg')))
chara_files = sorted(glob.glob(os.path.join(COMMON, 'cimg', '*.png')))
bg_names = {os.path.basename(p) for p in bg_files}
bg_stems = {os.path.splitext(x)[0] for x in bg_names}
chara_stems = {os.path.splitext(os.path.basename(p))[0] for p in chara_files}

# copy backgrounds once
for p in bg_files:
    shutil.copy2(p, os.path.join(OUT, 'images/bg', os.path.basename(p)))
for p in chara_files:
    shutil.copy2(p, os.path.join(OUT, 'images/chara', os.path.basename(p)))

# character fallback: same base + nearest numeric suffix
by_base = collections.defaultdict(list)
for stem in chara_stems:
    base = stem.rsplit('_', 1)[0]
    try:
        num = int(stem.rsplit('_', 1)[1])
    except Exception:
        num = 0
    by_base[base].append((num, stem))

def fallback_for(missing: str) -> str:
    if missing in chara_stems:
        return missing
    base = missing.rsplit('_', 1)[0]
    try:
        num = int(missing.rsplit('_', 1)[1])
    except Exception:
        num = 0
    candidates = by_base.get(base) or []
    if candidates:
        return min(candidates, key=lambda x: abs(x[0] - num))[1]
    if chara_stems:
        return sorted(chara_stems)[0]
    return ''

# collect all c refs (including missing)
crefs = set()
for v in raw.values():
    if v.get('c'):
        crefs.add(str(v['c']).replace('.png', ''))
for ref in sorted(crefs):
    if ref not in chara_stems:
        mapped = fallback_for(ref)
        print('char fallback', ref, '->', mapped)
        if mapped:
            shutil.copy2(os.path.join(COMMON, 'cimg', mapped + '.png'),
                         os.path.join(OUT, 'images/chara', ref + '.png'))

# character definitions: every referenced id + all existing
characters = []
seen = set()
for ref in sorted(crefs):
    if ref in seen:
        continue
    seen.add(ref)
    img_stem = ref if ref in chara_stems else fallback_for(ref)
    name = ''
    if speaker_by_char.get(ref):
        name = speaker_by_char[ref].most_common(1)[0][0].strip('【】')
    elif speaker_by_char.get(img_stem):
        name = speaker_by_char[img_stem].most_common(1)[0][0].strip('【】')
    characters.append({
        'id': ref,
        'name': name or ref,
        'image': f'images/chara/{img_stem}.png',
    })
for stem in sorted(chara_stems):
    if stem in seen:
        continue
    seen.add(stem)
    name = speaker_by_char[stem].most_common(1)[0][0].strip('【】') if speaker_by_char.get(stem) else stem
    characters.append({'id': stem, 'name': name, 'image': f'images/chara/{stem}.png'})

# backgrounds
backgrounds = []
for p in bg_files:
    stem = os.path.splitext(os.path.basename(p))[0]
    backgrounds.append({'id': stem, 'image': f'images/bg/{os.path.basename(p)}', 'title': stem})

# CG list from image-config; all paths point to bcgi files
ic = json.load(open(os.path.join(COMMON, 'image-config.txt'), encoding='utf-8'))
cg_list = []
cg_ids = set()
for idx, path in enumerate(ic.get('cg', [])):
    base = os.path.basename(path)
    stem = os.path.splitext(base)[0]
    if base not in bg_names:
        print('CG missing', base)
        continue
    cg_list.append({'id': stem, 'image': f'images/bg/{base}', 'order': idx + 1, 'title': stem})
    cg_ids.add(stem)

# ---------- segment scripts ----------
segments = []
start = 0
for i, (pid, v) in enumerate(items):
    length = i - start + 1
    if v.get('co') or length >= 500 or i == len(items) - 1:
        segments.append(items[start:i + 1])
        start = i + 1

node_of = {}
for si, seg in enumerate(segments, 1):
    for li, (pid, v) in enumerate(seg):
        if isinstance(pid, int):
            node_of[pid] = (f'chunk{si}', li)

index_nodes = []
for si, seg in enumerate(segments, 1):
    nid = f'chunk{si}'
    lines = []
    for pid, v in seg:
        b = str(v.get('b') or '')
        b = os.path.splitext(b)[0]  # tolerate b01b.jpg
        c = str(v.get('c') or '').replace('.png', '')
        cg = str(v.get('cg') or '')
        cg_id = os.path.splitext(os.path.basename(cg))[0] if cg else ''
        zraw = str(v.get('z') or '')
        scale = 1 if zraw == 's' else 2 if zraw == 'l' else 0
        lines.append({
            'speaker': v.get('s') or '',
            'text': v.get('t') or '',
            'bg': b,
            'chara': c,
            'cg': cg_id,
            'scale': scale,
        })
    choices = []
    last = seg[-1][1]
    if last.get('co'):
        for n in range(1, 6):
            text = last.get(f'c{n}')
            target = last.get(f'c{n}t')
            if not text or target is None:
                continue
            try:
                tpid = int(target)
            except Exception:
                continue
            loc = node_of.get(tpid)
            if loc:
                choices.append({'text': text, 'next': f'{loc[0]}#{loc[1]}'})
    node = {
        'id': nid,
        'title': f'第{si}段',
        'bg': lines[0]['bg'] if lines else '',
        'lineCount': len(lines),
        'next': f'chunk{si + 1}' if si < len(segments) else '',
    }
    if choices:
        node['choices'] = choices
        node['next'] = ''
    index_nodes.append(node)
    with open(os.path.join(OUT, 'scripts', f'{nid}.json'), 'w', encoding='utf-8') as f:
        json.dump({'lines': lines}, f, ensure_ascii=False, separators=(',', ':'))

# ---------- UI ----------
for src, dst in [
    (os.path.join(SRC, 'pages/detail/board.png'), 'images/ui/board.png'),
    (os.path.join(COMMON, 'title_bg.png'), 'images/ui/title_bg.png'),
    (os.path.join(COMMON, 'title_bg.png'), 'images/ui/title_bg.jpg'),
    (os.path.join(COMMON, 'logo.png'), 'images/ui/logo.png'),
    (os.path.join(COMMON, 'back.png'), 'images/ui/back.png'),
    (os.path.join(COMMON, 'go.png'), 'images/ui/go.png'),
]:
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(OUT, dst))

manifest = {
    'title': '缘之空',
    'subtitle': '小米手环移植版 · Android 小屏',
    'version': '1.0.1',
    'startNode': 'chunk1',
    'theme': {
        'background': '#F7F4EF', 'surface': '#FFFFFF', 'surfaceAlt': '#F0E6D2',
        'accent': '#8FA8C8', 'text': '#232525', 'muted': '#6B7280',
        'danger': '#C05050', 'cornerDp': 12,
    },
    'typography': {'textSp': 15, 'speakerSp': 14, 'minTextSp': 14, 'maxTextSp': 20, 'lineHeight': 1.3},
    'entry': {'buttons': [
        {'id': 'start', 'label': '开始游戏', 'icon': '', 'action': 'start'},
        {'id': 'continue', 'label': '从上次开始', 'icon': '', 'action': 'continue'},
        {'id': 'save', 'label': '读取存档', 'icon': '', 'action': 'save'},
        {'id': 'more', 'label': '更多', 'icon': '', 'action': 'more'},
    ]},
    'save': {'slots': 5, 'thumbnail': True},
    'gestures': {
        'tap': 'nextPage', 'longPress': 'clearText',
        'swipeLeft': 'none', 'swipeRight': 'prevPage',
        'swipeUp': 'none', 'swipeDown': 'menu',
    },
}
saves = {
    'slots': 5,
    'fields': [
        {'key': 'time', 'label': '时间', 'enabled': True},
        {'key': 'nodeTitle', 'label': '进度', 'enabled': True},
        {'key': 'thumbnail', 'label': '缩略图', 'enabled': True},
    ],
    'thumbnail': True,
    'autoSave': False,
}

for name, obj in [('manifest.json', manifest), ('saves.json', saves),
                  ('characters.json', {'characters': characters}),
                  ('backgrounds.json', {'backgrounds': backgrounds}),
                  ('cg.json', {'cg': cg_list}),
                  ('script-index.json', {'start': 'chunk1', 'nodes': index_nodes})]:
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

print('pages', len(ids), 'missing pages', len(missing_pages), 'segments', len(segments))
print('backgrounds', len(backgrounds), 'characters', len(characters), 'cg', len(cg_list))
print('lines', sum(len(n.get('lines', [])) for n in []) if False else sum(n['lineCount'] for n in index_nodes))
print('choice nodes', sum(1 for n in index_nodes if n.get('choices')))
print('script MB', round(sum(os.path.getsize(os.path.join(OUT, 'scripts', x)) for x in os.listdir(os.path.join(OUT, 'scripts'))) / 1048576, 2))
print('OUT', OUT)
with open(os.path.join(OUT, 'character-speakers.json'), 'w', encoding='utf-8') as f:
    json.dump({k: v.most_common(5) for k, v in speaker_by_char.items()}, f, ensure_ascii=False, indent=2)
