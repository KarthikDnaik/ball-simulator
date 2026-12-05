#!/usr/bin/env python3
"""Render a day's ball_simulator Shorts, every video a different style where possible.
usage: python3 daily.py YYYY-MM-DD outdir [count=6]
writes outdir/v1..vN.mp4 + .json and outdir/manifest.json"""
import sys, os, json, random, subprocess, datetime
from concurrent.futures import ThreadPoolExecutor
day = sys.argv[1]; outdir = sys.argv[2]; count = int(sys.argv[3]) if len(sys.argv) > 3 else 6
os.makedirs(outdir, exist_ok=True)
ALL = ['duo', 'grow', 'escape', 'multiply', 'colorwar', 'shrink']
def day_modes(d, count):
    rnd = random.Random(int(d.strftime('%Y%m%d')) * 10); ms = []
    while len(ms) < count:
        batch = ALL[:]; rnd.shuffle(batch)
        if not ms and d.isoformat() <= '2026-11-28': batch.remove('duo'); batch.insert(0, 'duo')  # Karthik asked: next video uses the FAAAH voice
        if ms and batch[0] == ms[-1]: batch.append(batch.pop(0))
        ms += batch
    return ms[:count]
D = datetime.date.fromisoformat(day)
base = int(D.strftime('%Y%m%d')) * 10
modes = day_modes(D, count)
# title rotation: how many times each mode was used since launch (2 videos/day) -> next title in that mode's list,
# so the same title doesn't come back for ~3 weeks
used = {m: 0 for m in ALL}
d = datetime.date(2026, 11, 17)
while d < D:
    for m in day_modes(d, 2): used[m] += 1
    d += datetime.timedelta(days=1)
tidx = []
for m in modes: tidx.append(used[m]); used[m] += 1
here = os.path.dirname(os.path.abspath(__file__))
def job(i):
    m = modes[i]; v = os.path.join(outdir, f'v{i+1}.mp4'); j = os.path.join(outdir, f'v{i+1}.json')
    r = subprocess.run([sys.executable, os.path.join(here, 'bounce.py'), '--seed', str(base + i), '--mode', m,
                        '--out', v, '--meta', j, '--title-idx', str(tidx[i])], capture_output=True, text=True)
    if r.returncode != 0: return dict(index=i+1, mode=m, error=r.stderr[-800:])
    d = json.load(open(j)); d.update(index=i+1, file=os.path.basename(v)); return d
with ThreadPoolExecutor(max_workers=3) as ex:
    res = list(ex.map(job, range(count)))
json.dump(res, open(os.path.join(outdir, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
for r in res: print(r.get('index'), r.get('mode'), r.get('duration'), r.get('title') or r.get('error'))
