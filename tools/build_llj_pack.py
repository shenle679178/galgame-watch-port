import zipfile, json, os, shutil, re, collections
from PIL import Image
import io

SRC = r'D:\dsh\qqyd_rpk\llj.rpk'
OUT = r'D:\dsh\llj_pack'
SRCNAME = 'LimeLight Lemonade Jam'
if os.path.exists(OUT): shutil.rmtree(OUT)
for d in ['images/chara', 'images/bg', 'images/cg', 'images/ui', 'scripts']:
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
z = zipfile.ZipFile(SRC)

# pages
pages = {}
for n in z.namelist():
    if n.startswith('common/script/') and n.endswith('.txt'):
        d = json.loads(z.read(n).decode('utf-8'))
        for k, v in d.items():
            try: pages[int(k)] = v
            except: pass
ids = sorted(pages)
missing = [i for i in range(1, max(ids)+1) if i not in pages]
print('pages', len(pages), 'missing', len(missing), 'max', max(ids))

# image inventories
char_files = {os.path.splitext(os.path.basename(n))[0]: n for n in z.namelist() if n.startswith('common/cimg/') and n.endswith('.png')}
bg_files = {os.path.splitext(os.path.basename(n))[0]: n for n in z.namelist() if n.startswith('common/bcgi/') and n.endswith(('.jpg','.png'))}
cg_files = {os.path.splitext(os.path.basename(n))[0]: n for n in z.namelist() if n.startswith('common/evig/') and n.endswith(('.jpg','.png'))}
for k, n in char_files.items():
    with z.open(n) as s, open(os.path.join(OUT, 'images/chara', k+'.png'), 'wb') as f: shutil.copyfileobj(s, f)
for k, n in bg_files.items():
    ext = os.path.splitext(n)[1]
    with z.open(n) as s, open(os.path.join(OUT, 'images/bg', k+ext), 'wb') as f: shutil.copyfileobj(s, f)
for k, n in cg_files.items():
    ext = os.path.splitext(n)[1]
    with z.open(n) as s, open(os.path.join(OUT, 'images/cg', k+ext), 'wb') as f: shutil.copyfileobj(s, f)
for src, dst in [('pages/detail/board.png','images/ui/board.png'), ('common/title_bg.jpg','images/ui/title_bg.jpg'), ('common/title_bg.png','images/ui/title_bg.png'), ('common/logo.png','images/ui/logo.png')]:
    if src in z.namelist():
        with z.open(src) as s, open(os.path.join(OUT, dst), 'wb') as f: shutil.copyfileobj(s, f)
if not os.path.exists(os.path.join(OUT,'images/ui/title_bg.jpg')) and os.path.exists(os.path.join(OUT,'images/ui/title_bg.png')):
    shutil.copy(os.path.join(OUT,'images/ui/title_bg.png'), os.path.join(OUT,'images/ui/title_bg.jpg'))

# character definitions + fallback
speaker = collections.defaultdict(collections.Counter)
for v in pages.values():
    c = str(v.get('c') or '').split('?')[0]
    s = str(v.get('s') or '').strip('【】')
    if c and s: speaker[c][s] += 1
refs = {str(v.get('c') or '').split('?')[0] for v in pages.values() if v.get('c')}
chars = []
for ref in sorted(refs):
    img = ref if ref in char_files else ''
    if not img:
        # nearest same prefix
        base = ref.rsplit('_',1)[0]
        cand = [x for x in char_files if x.rsplit('_',1)[0] == base]
        if not cand: cand = list(char_files)
        if not cand: continue
        img = min(cand, key=lambda x: abs(len(x)-len(ref)))
    name = speaker[ref].most_common(1)[0][0] if speaker.get(ref) else (speaker.get(img, collections.Counter()).most_common(1)[0][0] if speaker.get(img) else ref)
    chars.append({'id': ref, 'name': name, 'image': f'images/chara/{img}.png'})
for ref, n in char_files.items():
    if ref not in refs:
        name = speaker[ref].most_common(1)[0][0] if speaker.get(ref) else ref
        chars.append({'id': ref, 'name': name, 'image': f'images/chara/{ref}.png'})

# backgrounds
bgs = [{'id': k, 'image': f'images/bg/{k}{os.path.splitext(n)[1]}', 'title': k} for k, n in bg_files.items()]
# cgs
cgs = [{'id': k, 'image': f'images/cg/{k}{os.path.splitext(n)[1]}', 'title': k, 'order': i+1} for i,(k,n) in enumerate(cg_files.items())]

# segments
segments = []; start = 0
for i in range(len(ids)):
    v = pages[ids[i]]
    if v.get('co') or i-start+1 >= 500 or i == len(ids)-1:
        segments.append(ids[start:i+1]); start = i+1
node_of = {}
for si, seg in enumerate(segments,1):
    for li,pid in enumerate(seg): node_of[pid] = (f'chunk{si}', li)
index_nodes = []
for si, seg in enumerate(segments,1):
    lines=[]; choices=[]
    for pid in seg:
        v=pages[pid]; b=str(v.get('b') or ''); b=os.path.splitext(b)[0]
        c=str(v.get('c') or '').split('?')[0]
        cg=str(v.get('cg') or ''); cg=os.path.splitext(os.path.basename(cg))[0]
        lines.append({'speaker':v.get('s') or '', 'text':v.get('t') or '', 'bg':b, 'chara':c, 'cg':cg, 'scale':0})
    last=pages[seg[-1]]
    if last.get('co'):
        for n in range(1,6):
            txt=last.get(f'c{n}'); t=last.get(f'c{n}t')
            if not txt or t is None: continue
            loc=node_of.get(int(t))
            if loc: choices.append({'text':txt, 'next':f'{loc[0]}#{loc[1]}'})
    nd={'id':f'chunk{si}','title':f'第{si}段','bg':lines[0]['bg'] if lines else '','lineCount':len(lines),'next':f'chunk{si+1}' if si<len(segments) else ''}
    if choices: nd['choices']=choices; nd['next']=''
    index_nodes.append(nd)
    json.dump({'lines':lines}, open(os.path.join(OUT,'scripts',f'chunk{si}.json'),'w',encoding='utf-8'), ensure_ascii=False, separators=(',',':'))

# ranges + routes
ranges={}; cur=1
for n in index_nodes:
    ranges[n['id']]=(cur,cur+n['lineCount']-1); cur+=n['lineCount']
def ids_in(a,b): return [n['id'] for n in index_nodes if ranges[n['id']][0]<=b and ranges[n['id']][1]>=a]
routes={
 'source':'page blocks / heroine character blocks',
 'common':{'id':'common','label':'共通线','startPage':1,'endPage':14999,'nodeIds':ids_in(1,14999)},
 'routes':[
  {'id':'hz','label':'惠凪线','startPage':15000,'endPage':21999,'character':'hz','nodeIds':ids_in(15000,21999)},
  {'id':'llz','label':'莉莉子线','startPage':22000,'endPage':34999,'character':'llz','nodeIds':ids_in(22000,34999)},
  {'id':'nyh','label':'那优花线','startPage':35000,'endPage':39999,'character':'nyh','nodeIds':ids_in(35000,39999)},
  {'id':'mj','label':'美玖线','startPage':40000,'endPage':45999,'character':'mj','nodeIds':ids_in(40000,45999)},
  {'id':'xz','label':'杏珠线','startPage':46000,'endPage':57999,'character':'xz','nodeIds':ids_in(46000,57999)},
  {'id':'yw','label':'月望线','startPage':58000,'endPage':max(ids),'character':'yw','nodeIds':ids_in(58000,max(ids))},
 ]}
manifest={
 'title':SRCNAME,'subtitle':'Android 小屏移植版','version':'1.0.1','startNode':'chunk1',
 'theme':{'background':'#F7F4EF','surface':'#FFFFFF','surfaceAlt':'#F0E6D2','accent':'#8FA8C8','text':'#232525','muted':'#6B7280','danger':'#C05050','cornerDp':12},
 'typography':{'textSp':15,'speakerSp':14,'minTextSp':14,'maxTextSp':20,'lineHeight':1.3},
 'entry':{'buttons':[{'id':'start','label':'开始游戏','action':'start'},{'id':'continue','label':'从上次开始','action':'continue'},{'id':'save','label':'读取存档','action':'save'},{'id':'more','label':'更多','action':'more'}]},
 'save':{'slots':5,'thumbnail':True},
 'gestures':{'tap':'nextPage','longPress':'clearText','swipeLeft':'none','swipeRight':'prevPage','swipeUp':'none','swipeDown':'menu'},
}
saves={'slots':5,'fields':[{'key':'time','label':'时间','enabled':True},{'key':'nodeTitle','label':'进度','enabled':True},{'key':'thumbnail','label':'缩略图','enabled':True}],'thumbnail':True,'autoSave':False}
for name,obj in [('manifest.json',manifest),('saves.json',saves),('characters.json',{'characters':chars}),('backgrounds.json',{'backgrounds':bgs}),('cg.json',{'cg':cgs}),('script-index.json',{'start':'chunk1','nodes':index_nodes}),('routes.json',routes)]:
    json.dump(obj,open(os.path.join(OUT,name),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('segments',len(segments),'lines',sum(n['lineCount'] for n in index_nodes),'chars',len(chars),'bgs',len(bgs),'cg',len(cgs))
print('routes',[(r['label'],len(r['nodeIds'])) for r in [routes['common']]+routes['routes']])
