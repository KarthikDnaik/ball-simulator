#!/usr/bin/env python3
"""Render a day's ball_simulator Shorts, every video a different style where possible.
usage: python3 daily.py YYYY-MM-DD outdir [count=6]
writes outdir/v1..vN.mp4 + .json and outdir/manifest.json"""
import sys, os, json, random, subprocess, datetime
from concurrent.futures import ThreadPoolExecutor
day = sys.argv[1]; outdir = sys.argv[2]; count = int(sys.argv[3]) if len(sys.argv) > 3 else 6
os.makedirs(outdir, exist_ok=True)
base = int(datetime.date.fromisoformat(day).strftime('%Y%m%d')) * 10
rnd = random.Random(base)
ALL = ['duo', 'grow', 'escape', 'multiply', 'colorwar', 'shrink']
modes = []
while len(modes) < count:
    batch = ALL[:]; rnd.shuffle(batch)
    if not modes and day <= '2026-11-28': batch.remove('duo'); batch.insert(0, 'duo')  # Karthik asked: next video uses the FAAAH voice
    if modes and batch[0] == modes[-1]: batch.append(batch.pop(0))
    modes += batch
modes = modes[:count]
here = os.path.dirname(os.path.abspath(__file__))
def job(i):
    m = modes[i]; v = os.path.join(outdir, f'v{i+1}.mp4'); j = os.path.join(outdir, f'v{i+1}.json')
    r = subprocess.run([sys.executable, os.path.join(here, 'bounce.py'), '--seed', str(base + i), '--mode', m,
                        '--out', v, '--meta', j], capture_output=True, text=True)
    if r.returncode != 0: return dict(index=i+1, mode=m, error=r.stderr[-800:])
    d = json.load(open(j)); d.update(index=i+1, file=os.path.basename(v)); return d
with ThreadPoolExecutor(max_workers=3) as ex:
    res = list(ex.map(job, range(count)))
json.dump(res, open(os.path.join(outdir, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
for r in res: print(r.get('index'), r.get('mode'), r.get('duration'), r.get('title') or r.get('error'))
