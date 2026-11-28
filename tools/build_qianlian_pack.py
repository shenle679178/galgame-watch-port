import json, os, shutil, glob, collections, re

SRC = r'D:\dsh\qianlian-src\qlwh-mibandported-main\src'
OUT = r'D:\dsh\qianlian-pack'
COMMON = os.path.join(SRC, 'common')
SCRIPT = os.path.join(COMMON, 'script')

for sub in ['images/bg', 'images/chara', 'images/cg', 'images/ui']:
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

# collect scripts and speaker map
scripts = {}
speaker_by_char = collections.defaultdict(collections.Counter)
for f in glob.glob(os.path.join(SCRIPT, '*.txt')):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    m = re.search(r'scriptData(\d+)', os.path.basename(f))
    if not m:
        continue
    scripts[int(m.group(1))] = d
    for v in d.values():
        if isinstance(v, dict) and v.get('c') and v.get('s'):
            speaker_by_char[v['c']][v['s']] += 1

# images
bg_files = sorted(glob.glob(os.path.join(COMMON, 'bcgi', '*.jpg')))
chara_files = sorted(glob.glob(os.path.join(COMMON, 'cimg', '*.png')))
cg_files = sorted(glob.glob(os.path.join(COMMON, 'evig', '*')))

backgrounds = []
bg_ids = set()
for p in bg_files:
    stem = os.path.splitext(os.path.basename(p))[0]
    dst = f'images/bg/{os.path.basename(p)}'
    shutil.copy2(p, os.path.join(OUT, dst))
    backgrounds.append({'id': stem, 'image': dst, 'title': stem})
    bg_ids.add(stem)

characters = []
chara_ids = set()
for p in chara_files:
    stem = os.path.splitext(os.path.basename(p))[0]
    dst = f'images/chara/{os.path.basename(p)}'
    shutil.copy2(p, os.path.join(OUT, dst))
    name = ''
    if speaker_by_char.get(stem):
        name = speaker_by_char[stem].most_common(1)[0][0].strip('【】')
    characters.append({'id': stem, 'name': name or stem, 'image': dst})
    chara_ids.add(stem)

cg_list = []
cg_ids = set()
for idx, p in enumerate(cg_files):
    base = os.path.basename(p)
    stem = os.path.splitext(base)[0]
    dst = f'images/cg/{base}'
    shutil.copy2(p, os.path.join(OUT, dst))
    cg_list.append({'id': stem, 'image': dst, 'order': idx + 1, 'title': stem})
    cg_ids.add(stem)

# UI files
for name in ['board.png', 'title_bg.jpg', 'logo.png', 'back.png', 'go.png']:
    p = os.path.join(COMMON, name)
    if os.path.exists(p):
        shutil.copy2(p, os.path.join(OUT, 'images/ui', name))

# script nodes: one node per source chunk
nodes = []
chunk_keys = sorted(scripts.keys())
for pos, n in enumerate(chunk_keys):
    d = scripts[n]
    lines = []
    current_bg = ''
    for key in sorted(d.keys(), key=lambda x: int(x)):
        v = d[key]
        if not isinstance(v, dict):
            continue
        b = v.get('b') or current_bg
        current_bg = b
        cg = v.get('cg') or ''
        cg_id = os.path.splitext(os.path.basename(str(cg)))[0] if cg else ''
        lines.append({
            'speaker': v.get('s') or '',
            'text': v.get('t') or '',
            'bg': b if b in bg_ids else '',
            'chara': v.get('c') if v.get('c') in chara_ids else '',
            'cg': cg_id if cg_id in cg_ids else '',
            'scale': int(v.get('z') or 0),
        })
    node_id = f'chunk{n}'
    next_id = f'chunk{chunk_keys[pos + 1]}' if pos + 1 < len(chunk_keys) else None
    node = {
        'id': node_id,
        'title': f'第{pos + 1}段',
        'bg': lines[0]['bg'] if lines else '',
        'lines': lines,
    }
    if next_id:
        node['next'] = next_id
    nodes.append(node)

manifest = {
    'title': '千恋＊万花',
    'subtitle': '小米手环移植版 · Android 小屏',
    'version': '1.1.0',
    'startNode': 'chunk1',
    'theme': {
        'background': '#0A0D18', 'surface': '#141C30', 'surfaceAlt': '#1D2742',
        'accent': '#D495D4', 'text': '#FFFFFF', 'muted': '#B9C2D8',
        'danger': '#E07A7A', 'cornerDp': 12,
    },
    'typography': {'textSp': 17, 'speakerSp': 16, 'minTextSp': 14, 'maxTextSp': 20, 'lineHeight': 1.35},
    'entry': {'buttons': [
        {'id': 'start', 'label': '开始游戏', 'icon': '', 'action': 'start'},
        {'id': 'continue', 'label': '从上次开始', 'icon': '', 'action': 'continue'},
        {'id': 'save', 'label': '读取存档', 'icon': '', 'action': 'save'},
        {'id': 'more', 'label': '更多', 'icon': '', 'action': 'story'},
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

def write(name, obj):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

write('manifest.json', manifest)
write('saves.json', saves)
write('characters.json', {'characters': characters})
write('backgrounds.json', {'backgrounds': backgrounds})
write('cg.json', {'cg': cg_list})
write('script.json', {'start': 'chunk1', 'nodes': nodes})

print('backgrounds', len(backgrounds), 'characters', len(characters), 'cg', len(cg_list))
print('nodes', len(nodes), 'lines', sum(len(n['lines']) for n in nodes))
print('script MB', round(os.path.getsize(os.path.join(OUT, 'script.json')) / 1048576, 2))
print('OUT', OUT)

# reference catalog
with open(os.path.join(OUT, 'character-speakers.json'), 'w', encoding='utf-8') as f:
    json.dump({k: v.most_common(5) for k, v in speaker_by_char.items()}, f, ensure_ascii=False, indent=2)
