# 5.13: puts the fitted AGPL items into models/clothes-agpl (catalog, thumbs, colour masks) and models/proxies-agpl (hair).
import os, sys, json, glob, shutil, subprocess, re
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/mh/scripts'); import agpl_pick as A
SRC = '/home/claude/mh/agpl'; FIT = sys.argv[1]; PUB = sys.argv[2]
meta = {a['id']: a for a in json.load(open(f'{SRC}/assets.json'))['assets']}
log = json.load(open(f'{FIT}/fit_log.json'))
CD = f'{PUB}/clothes-agpl'; HD = f'{PUB}/proxies-agpl'
for d in (CD, HD): shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
os.makedirs(f'{CD}/thumbs')
old = {c['id'] for c in json.load(open(f'{PUB}/clothes/catalog.json'))}
pretty = lambda s: re.sub(r'\s+', ' ', re.sub(r'[_\-]+', ' ', s)).strip().capitalize()
def info(folder):
    m = meta.get(folder) or {}
    return m.get('name') or pretty(folder), m.get('author') or 'MakeHuman community', m.get('license') or 'AGPL'
cat, hair, skipped = [], [], []
for kind, folder, line in log:
    if not line or line.startswith('FAIL'): skipped.append((folder, 'failed')); continue
    cid, nv = line.split()[0], int(line.split()[1])
    if nv > 70000: skipped.append((folder, f'too heavy ({nv})')); continue
    name, author, lic0 = info(folder); name = A.RENAME.get(folder, name)
    src_dir = f'{SRC}/{kind}/hm08/{folder}'
    files = [f for f in glob.glob(f'{FIT}/{kind}/{cid}*') if os.path.basename(f).split('.')[0] in (cid, cid + '_n')]
    if kind == 'clothes':
        if cid in old: skipped.append((folder, 'already in the clothes')); continue
        for f in files: shutil.copy(f, CD)
        th = sorted(glob.glob(f'{src_dir}/*.thumb'))
        try: Image.open(th[0]).convert('RGB').resize((96, 96), Image.LANCZOS).save(f'{CD}/thumbs/{cid}.jpg', quality=85)
        except Exception: Image.new('RGB', (96, 96), '#2a2535').save(f'{CD}/thumbs/{cid}.jpg')
        cat.append({'id': cid, 'name': name, 'slot': A.slot(folder), 'license': 'AGPL-3.0', 'author': author, 'source': f'MakeHuman legacy AGPL master pack ({folder})'})
    else:
        key = 'a_' + re.sub(r'[^a-z0-9]+', '', folder.lower())[:24]
        d = json.load(open(f'{FIT}/hair/{cid}.json'))
        for f in files:
            base = os.path.basename(f); shutil.copy(f, f'{HD}/{key}{base[len(cid):]}')
        if d.get('map'): d['map'] = key + d['map'][len(cid):]
        if d.get('normalMap'): d['normalMap'] = key + d['normalMap'][len(cid):]
        lum = 0.3
        if d.get('map'):
            a = np.asarray(Image.open(f"{HD}/{d['map']}").convert('RGBA').resize((256, 256))).astype(np.float32) / 255; m = a[..., 3] > 0.5
            if m.any(): lum = float((a[..., :3][m] @ np.array([0.2126, 0.7152, 0.0722])).mean())
        else: skipped.append((folder, 'no picture')); continue
        d.update({'id': key, 'name': name, 'lum': [round(max(0.04, lum), 4)] * 2, 'seeThrough': True, 'license': 'AGPL-3.0', 'author': author})
        json.dump(d, open(f'{HD}/{key}.json', 'w')); hair.append((key, name))
json.dump(cat, open(f'{CD}/catalog.json', 'w'), indent=0)
subprocess.run([sys.executable, '/home/claude/mh/scripts/colour_masks.py', CD], capture_output=True)
cat = json.load(open(f'{CD}/catalog.json'))
for c in cat: c['trim'] = bool(json.load(open(f"{CD}/{c['id']}.json")).get('trim'))
json.dump(cat, open(f'{CD}/catalog.json', 'w'), indent=0)
json.dump(hair, open(f'{HD}/hair.json', 'w'))
shutil.copy(f'{SRC}/LICENSE', f'{CD}/LICENSE'); shutil.copy(f'{SRC}/LICENSE', f'{HD}/LICENSE')
print(len(cat), 'clothes', len(hair), 'hair', 'skipped', skipped)
