import os, zipfile, json, hashlib, io, collections
from PIL import Image

BASE = r'D:\dsh\qqyd_rpk'
OUT = r'D:\dsh\qqyd_rpk_audit.json'

rows = []
for fn in sorted(os.listdir(BASE)):
    if not fn.lower().endswith('.rpk'):
        continue
    p = os.path.join(BASE, fn)
    sha = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    row = {'file': fn, 'size': os.path.getsize(p), 'sha256': sha,
           'package': '', 'name': '', 'version': '', 'design': None,
           'images': {}, 'entries': 0, 'error': ''}
    try:
        z = zipfile.ZipFile(p)
        row['entries'] = len(z.namelist())
        for mf in ['manifest.json', 'manifest-watch.json']:
            if mf in z.namelist():
                try:
                    m = json.loads(z.read(mf).decode('utf-8'))
                    row['package'] = m.get('package', row['package'])
                    row['name'] = m.get('name', row['name'])
                    row['version'] = m.get('versionName', row['version'])
                    cfg = m.get('config', {})
                    if isinstance(cfg, dict):
                        dw = cfg.get('designWidth')
                        if dw not in (None, ''):
                            row['design'] = dw
                except Exception:
                    pass
        for cf in ['config-watch.json']:
            if cf in z.namelist():
                try:
                    c = json.loads(z.read(cf).decode('utf-8'))
                    row['config'] = c
                except Exception:
                    pass
        # candidate images
        cand = []
        for n in z.namelist():
            low = n.lower()
            if low.endswith(('.png', '.jpg', '.jpeg')) and any(k in low for k in ('board', 'title_bg', 'logo', 'index', 'icon')):
                cand.append(n)
        # prioritize board/title
        cand.sort(key=lambda n: (0 if 'board' in n.lower() else 1 if 'title' in n.lower() else 2, len(n)))
        for n in cand[:8]:
            try:
                b = z.read(n)
                im = Image.open(io.BytesIO(b))
                row['images'][n] = list(im.size)
            except Exception:
                pass
    except Exception as e:
        row['error'] = str(e)
    rows.append(row)

json.dump(rows, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('rows', len(rows), 'unique sha', len({r['sha256'] for r in rows}))
from collections import Counter
print('sizes', Counter(tuple(max(r['images'].values(), key=lambda s: s[0] * s[1])) if r['images'] else None for r in rows).most_common(15))
print('\nFILE\tMB\tSHA8\tPACKAGE\tNAME\tDESIGN\tIMAGES')
for r in rows:
    imgs = ';'.join(f'{os.path.basename(k)}:{v[0]}x{v[1]}' for k, v in list(r['images'].items())[:3])
    print(f"{r['file']}\t{r['size']/1048576:.1f}\t{r['sha256'][:8]}\t{r['package']}\t{r['name']}\t{r['design']}\t{imgs}")
