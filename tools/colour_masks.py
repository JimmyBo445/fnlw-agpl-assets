# 5.7: for each real clothing item, split its picture into a main colour and a trim colour (2-means on the pixels the
# model uses), so members can recolour it while keeping folds and shading. Writes <id>_m.png (white = trim) and
# adds "lum": [main, trim] and "trim": true/false to <id>.json.
import json, os, sys, base64
import numpy as np
from PIL import Image, ImageDraw
D = sys.argv[1]
cat = json.load(open(os.path.join(D, 'catalog.json')))
for c in cat:
    p = os.path.join(D, c['id'] + '.json'); d = json.load(open(p))
    if not d.get('map'): continue
    im = Image.open(os.path.join(D, d['map'])).convert('RGB').resize((256, 256))
    # only pixels the model really uses: paint its UV triangles
    uv = np.frombuffer(base64.b64decode(d['uv']), np.float32).reshape(-1, 2)
    idx = np.frombuffer(base64.b64decode(d['index']), np.uint32 if d.get('index32') else np.uint16).reshape(-1, 3)
    used = Image.new('L', (256, 256), 0); dr = ImageDraw.Draw(used)
    for tri in idx[:: max(1, len(idx) // 6000)]:
        pts = [(float(uv[i, 0]) % 1 * 255, (1 - float(uv[i, 1]) % 1) * 255) for i in tri]
        dr.polygon(pts, fill=255)
    m = np.asarray(used) > 0
    px = np.asarray(im, np.float32) / 255
    X = px[m] if m.sum() > 200 else px.reshape(-1, 3)
    # two clusters by colour
    c0, c1 = X[np.argmin(X.sum(1))], X[np.argmax(X.sum(1))]
    for _ in range(12):
        lab = np.linalg.norm(X - c0, axis=1) > np.linalg.norm(X - c1, axis=1)
        if lab.all() or (~lab).all(): break
        c0, c1 = X[~lab].mean(0), X[lab].mean(0)
    share1 = lab.mean()
    main_is_1 = share1 >= 0.5
    full = px.reshape(-1, 3)
    lab_full = (np.linalg.norm(full - c0, axis=1) > np.linalg.norm(full - c1, axis=1)).reshape(256, 256)
    trim_mask = ~lab_full if main_is_1 else lab_full
    lum = lambda v: float(0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2])
    cm, ct = (c1, c0) if main_is_1 else (c0, c1)
    minor = min(share1, 1 - share1)
    has_trim = bool(np.linalg.norm(cm - ct) > 0.18 and minor > 0.03)
    d['lum'] = [round(max(0.04, lum(cm)), 4), round(max(0.04, lum(ct)), 4)]
    d['trim'] = has_trim
    if has_trim:
        Image.fromarray((trim_mask * 255).astype(np.uint8)).save(os.path.join(D, c['id'] + '_m.png'))
        d['mask'] = c['id'] + '_m.png'
    else: d.pop('mask', None)
    json.dump(d, open(p, 'w'))
    print(c['id'], d['lum'], has_trim, round(minor, 2))
