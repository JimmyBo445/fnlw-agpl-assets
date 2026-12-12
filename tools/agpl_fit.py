# 5.13: fits every chosen item of the MakeHuman AGPL master pack (clothes → models/clothes-agpl, hair → models/proxies-agpl).
import os, sys, json, glob, subprocess
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/claude/mh/scripts'); import agpl_pick as A
SRC = '/home/claude/mh/agpl'; OUT = sys.argv[1]
meta = {a['id']: a for a in json.load(open(f'{SRC}/assets.json'))['assets']}
todo = [('clothes', d) for d in sorted(glob.glob(f'{SRC}/clothes/hm08/*'))] + [('hair', d) for d in sorted(glob.glob(f'{SRC}/hair/hm08/*'))]
todo = [t for t in todo if os.path.basename(t[1]) not in A.SKIP]
def run(t):
    kind, d = t; out = f'{OUT}/{kind}'; os.makedirs(out, exist_ok=True)
    env = {**os.environ, **({'KEEP_ALPHA': '1'} if kind == 'hair' else {})}
    r = subprocess.run([sys.executable, '/home/claude/mh/scripts/fit_bind.py', out, d], capture_output=True, text=True, env=env, timeout=900)
    return t, r.stdout.strip() + (r.stderr[-200:] if not r.stdout.strip() else '')
res = []
with ThreadPoolExecutor(2) as ex:
    for (kind, d), line in ex.map(run, todo):
        print(kind, os.path.basename(d), line[:160], flush=True); res.append((kind, os.path.basename(d), line))
json.dump(res, open(f'{OUT}/fit_log.json', 'w'))
print('DONE')
