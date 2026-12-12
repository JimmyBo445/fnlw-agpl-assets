# Fits MakeHuman (.mhclo) clothes onto the two FNLW bodies and writes a compact file per item for the Promo Studio.
# Run with: python3 fit_clothes.py <out_dir> <item_dir> [<item_dir> ...]
import sys, os, json, base64, re
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NB = 13380  # body vertices (the rest of the base mesh are helpers)

def load_obj(p):
    V, VT, F = [], [], []
    for l in open(p, errors='ignore'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('f '):
            F.append([[int(t) - 1 if t else -1 for t in (c.split('/') + [''])[:2]] for c in l.split()[1:]])
    return np.array(V), np.array(VT) if VT else None, F

BASE, _, _BF = load_obj(os.path.join(ROOT, 'mpfb2/src/mpfb/data/3dobjs/base.obj'))
BFACES = [[v for v, _ in f] for f in _BF if max(v for v, _ in f) < 13380]
to_b = lambda X: np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1) * 0.1   # MakeHuman (y up, dm) -> Blender (z up, m)
to_mh = lambda Y: np.stack([Y[:, 0], Y[:, 2], -Y[:, 1]], 1) * 10.0

BODIES = {}
for g in ['male', 'female']:
    d = np.load(os.path.join(ROOT, f'work/{g}.npz'))
    P, W = d['P'], d['W']
    Y = to_b(BASE)
    off = (P - Y[:NB]).mean(0)
    Y = Y + off
    D = P - Y[:NB]
    tree = cKDTree(Y[:NB])
    dist, nn = tree.query(Y[NB:], k=8)
    w = 1.0 / np.maximum(dist, 1e-6) ** 2; w /= w.sum(1, keepdims=True)
    Ph = Y[NB:] + (D[nn] * w[..., None]).sum(1)
    Wh = (W[nn] * w[..., None]).sum(1)
    Pf = np.vstack([P, Ph]); Wf = np.vstack([W, Wh])
    # body normals (for checking which way clothes face) and the parts that must stay covered
    BN = np.zeros_like(P)
    for f in BFACES:
        for i in range(1, len(f) - 1):
            n = np.cross(P[f[i]] - P[f[0]], P[f[i + 1]] - P[f[0]]); BN[[f[0], f[i], f[i + 1]]] += n
    BN /= np.maximum(np.linalg.norm(BN, axis=1, keepdims=True), 1e-9)
    Hb = P[:, 2].max() - P[:, 2].min(); z = (P[:, 2] - P[:, 2].min()) / Hb
    hips = np.where((z > 0.47) & (z < 0.53) & (np.abs(P[:, 0]) < 0.09 * Hb))[0]
    chest = np.where((z > 0.69) & (z < 0.75) & (np.abs(P[:, 0]) < 0.1 * Hb) & (P[:, 1] < P[:, 1].mean()))[0]
    BODIES[g] = dict(Pmh=to_mh(Pf - off), off=off, W=Wf, names=[str(n).replace(':', '') for n in d['names']], P=P, BN=BN, tree=cKDTree(P), hips=hips, chest=chest)

def parse_mhclo(p):
    info = {'scale': {}, 'refs': [], 'delete': [], 'material': None, 'obj': None, 'name': None}
    mode = None
    for raw in open(p, errors='ignore'):
        l = raw.split('#')[0].strip()
        if not l: continue
        t = l.split()
        if mode == 'verts' and re.match(r'^-?\d', t[0]) and len(t) in (1, 9):
            info['refs'].append([float(x) for x in t]); continue
        if mode == 'delete' and re.match(r'^\d', t[0]):
            i = 0
            while i < len(t):
                if i + 2 < len(t) and t[i + 1] == '-': info['delete'] += list(range(int(t[i]), int(t[i + 2]) + 1)); i += 3
                else: info['delete'].append(int(t[i])); i += 1
            continue
        k = t[0]
        if k in ('x_scale', 'y_scale', 'z_scale'): info['scale'][k[0]] = (int(t[1]), int(t[2]), float(t[3]))
        elif k == 'verts': mode = 'verts'
        elif k == 'delete_verts': mode = 'delete'
        elif k == 'material': info['material'] = l.split(None, 1)[1]
        elif k == 'obj_file': info['obj'] = l.split(None, 1)[1]
        elif k == 'name': info['name'] = l.split(None, 1)[1]
        # other keys (material, weights file...) can come after 'verts 0' and don't end it
    return info

def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()

def fit(item_dir, out_dir, tex_size=1024):
    mhclo = [f for f in os.listdir(item_dir) if f.endswith('.mhclo')][0]
    info = parse_mhclo(os.path.join(item_dir, mhclo))
    V, VT, F = load_obj(os.path.join(item_dir, info['obj']))
    refs = info['refs']
    assert len(refs) == len(V), (item_dir, len(refs), len(V))
    # split vertices on uv seams: one output vertex per (v, vt) pair
    key, out_v, out_vt, tris = {}, [], [], []
    for face in F:
        ids = []
        for v, vt in face:
            k = (v, vt)
            if k not in key: key[k] = len(out_v); out_v.append(v); out_vt.append(vt)
            ids.append(key[k])
        for i in range(1, len(ids) - 1): tris.append((ids[0], ids[i], ids[i + 1]))
    out_v = np.array(out_v); tris = np.array(tris, dtype=np.uint32)
    uv = VT[np.array(out_vt)] if VT is not None and min(out_vt) >= 0 else np.zeros((len(out_v), 2))
    mat = {}
    if info['material']:
        for l in open(os.path.join(item_dir, info['material']), errors='ignore'):
            t = l.split()
            if len(t) >= 2: mat[t[0]] = t[1:]
    res = {'name': info['name'], 'id': os.path.basename(item_dir.rstrip('/')), 'v': 2}
    # 5.9: fitted in the app on any body type: each vertex = 3 body vertices (weights) + an offset scaled by the body
    R = np.zeros((len(refs), 3), np.uint16); Wt = np.zeros((len(refs), 3), np.float32); Off = np.zeros((len(refs), 3), np.float32)
    for i, r in enumerate(refs):
        if len(r) == 1: R[i] = [int(r[0])] * 3; Wt[i] = [1, 0, 0]
        else: R[i] = [int(x) for x in r[:3]]; Wt[i] = r[3:6]; Off[i] = r[6:9]
    res['refs'] = b64(R); res['w'] = b64(Wt); res['off'] = b64(Off); res['nOrig'] = int(len(refs))
    res['src'] = b64(out_v.astype(np.uint16)); res['scale'] = {k: list(v) for k, v in info['scale'].items()}
    for g, B in BODIES.items():
        X = B['Pmh']
        sc = np.ones(3)
        for ax, i in (('x', 0), ('y', 1), ('z', 2)):
            if ax in info['scale']:
                a, b, den = info['scale'][ax]; sc[i] = abs(X[a, i] - X[b, i]) / den
        pos = (X[R] * Wt[..., None]).sum(1) + Off * sc
        pb = to_b(pos) + B['off']
        if g == 'male':
            cents = np.array([pb[[v for v, _ in f]].mean(0) for f in F]); fn = np.array([np.cross(pb[f[1][0]] - pb[f[0][0]], pb[f[2][0]] - pb[f[0][0]]) for f in F])
            _, nb = B['tree'].query(cents)
            if (np.sum(fn * B['BN'][nb], axis=1) < 0).mean() > 0.5:
                F = [list(reversed(f)) for f in F]; tris = tris[:, ::-1].copy(); res['flipped'] = True
        tm = trimesh.Trimesh(pb, np.array([[f[0][0], f[i][0], f[i + 1][0]] for f in F for i in range(1, len(f) - 1)]), process=False)
        res.setdefault('covers', {})
        for part in ('hips', 'chest'):
            ids = B[part]; o = B['P'][ids] - B['BN'][ids] * 0.04
            locs, ri, _ = tm.ray.intersects_location(o, B['BN'][ids], multiple_hits=False)
            hit = np.isin(ids, info['delete'])
            if len(ri): hit[ri[np.linalg.norm(locs - o[ri], axis=1) < 0.29]] = True
            res['covers'].setdefault(part, []).append(float(hit.mean()))
    res['hide'] = sorted(set(i for i in info['delete'] if i < NB))
    res['coverage'] = {k: round(min(v), 3) for k, v in res['covers'].items()}
    res['covers'] = {k: bool(min(v) >= (0.6 if k == 'hips' else 0.95)) for k, v in res['covers'].items()}
    res['count'] = int(len(out_v)); res['uv'] = b64(uv.astype(np.float32))
    res['index'] = b64(tris.astype(np.uint16 if len(out_v) < 65536 else np.uint32)); res['index32'] = len(out_v) >= 65536
    # textures: colour map (kept with see-through parts when it has them), plus the normal map
    def tex(keyname, suffix, keep_alpha, size=None):
        if keyname not in mat: return None
        src = os.path.join(item_dir, os.path.basename(mat[keyname][0]))
        if not os.path.exists(src): return None
        im = Image.open(src); im.thumbnail((size or tex_size, size or tex_size))
        alpha = keep_alpha and (os.environ.get('KEEP_ALPHA') == '1' or mat.get('transparent', ['False'])[0].lower() == 'true') and im.mode in ('RGBA', 'LA') and np.asarray(im.getchannel('A')).min() < 250  # only when the material says see-through
        name = f"{res['id']}{suffix}.{'png' if alpha else 'jpg'}"
        (im if alpha else im.convert('RGB')).save(os.path.join(out_dir, name), **({} if alpha else {'quality': 85}))
        return name
    res['map'] = tex('diffuseTexture', '', True)
    res['normalMap'] = tex('normalmapTexture', '_n', False, 512)
    res['color'] = [float(x) for x in mat.get('diffuseColor', ['1', '1', '1'])[:3]]
    res['seeThrough'] = bool(res['map'] and res['map'].endswith('.png'))
    with open(os.path.join(out_dir, res['id'] + '.json'), 'w') as fh: json.dump(res, fh)
    return res['id'], len(out_v), len(tris)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for d in sys.argv[2:]:
        try: print(*fit(d, out))
        except Exception as e: print('FAIL', d, repr(e))
