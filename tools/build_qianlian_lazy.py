import json, os, glob, re

SRC = r'D:\dsh\qianlian-src\qlwh-mibandported-main\src\common\script'
OUT = r'D:\dsh\qianlian-pack'
SCRIPTS = os.path.join(OUT, 'scripts')
os.makedirs(SCRIPTS, exist_ok=True)

# Load all pages by numeric id
pages = {}
for f in glob.glob(os.path.join(SRC, 'scriptData*.txt')):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    for k, v in d.items():
        try:
            pid = int(k)
        except Exception:
            continue
        if isinstance(v, dict):
            pages[pid] = v

ids = sorted(pages.keys())
print('pages', len(ids), 'range', ids[0], ids[-1])

# segment: end at choice page or every 500 pages
segments = []
start = 0
for i, pid in enumerate(ids):
    v = pages[pid]
    length = i - start + 1
    if v.get('co') or length >= 500 or i == len(ids) - 1:
        segments.append(ids[start:i + 1])
        start = i + 1

print('segments', len(segments))

# build page -> (nodeId, lineIndex)
node_of = {}
for si, seg in enumerate(segments, 1):
    for li, pid in enumerate(seg):
        node_of[pid] = (f'chunk{si}', li)

index_nodes = []
for si, seg in enumerate(segments, 1):
    nid = f'chunk{si}'
    lines = []
    for pid in seg:
        v = pages[pid]
        cg = v.get('cg') or ''
        cg_id = os.path.splitext(os.path.basename(str(cg)))[0] if cg else ''
        lines.append({
            'speaker': v.get('s') or '',
            'text': v.get('t') or '',
            'bg': v.get('b') or '',
            'chara': v.get('c') or '',
            'cg': cg_id,
            'scale': int(v.get('z') or 0),
        })
    node = {
        'id': nid,
        'title': f'第{si}段',
        'bg': lines[0]['bg'] if lines else '',
        'lineCount': len(lines),
        'next': f'chunk{si + 1}' if si < len(segments) else '',
    }
    choices = []
    last = pages[seg[-1]]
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
            if not loc:
                continue
            choices.append({'text': text, 'next': f'{loc[0]}#{loc[1]}'})
    if choices:
        node['choices'] = choices
        node['next'] = ''
    index_nodes.append(node)
    with open(os.path.join(SCRIPTS, f'{nid}.json'), 'w', encoding='utf-8') as f:
        json.dump({'lines': lines}, f, ensure_ascii=False, separators=(',', ':'))

with open(os.path.join(OUT, 'script-index.json'), 'w', encoding='utf-8') as f:
    json.dump({'start': 'chunk1', 'nodes': index_nodes}, f, ensure_ascii=False, separators=(',', ':'))

# update manifest start node
mp = os.path.join(OUT, 'manifest.json')
manifest = json.load(open(mp, encoding='utf-8'))
manifest['startNode'] = 'chunk1'
json.dump(manifest, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

print('index MB', round(os.path.getsize(os.path.join(OUT, 'script-index.json')) / 1048576, 2))
print('scripts MB', round(sum(os.path.getsize(os.path.join(SCRIPTS, x)) for x in os.listdir(SCRIPTS)) / 1048576, 2))
print('choice nodes', sum(1 for n in index_nodes if n.get('choices')))
