#!/usr/bin/env python3
"""Render a day's ball_simulator Shorts, every video a different style where possible.
usage: python3 daily.py YYYY-MM-DD outdir [count=6]
writes outdir/v1..vN.mp4 + .json and outdir/manifest.json"""
import sys, os, json, random, subprocess, datetime
from concurrent.futures import ThreadPoolExecutor
day = sys.argv[1]; outdir = sys.argv[2]; count = int(sys.argv[3]) if len(sys.argv) > 3 else 6
os.makedirs(outdir, exist_ok=True)
ALL = ['duo', 'grow', 'escape', 'multiply', 'colorwar', 'shrink']   # classic engine (bounce.py)
NEW = ['evolve', 'marble']   # evolve: viral.py (2D, ~1 min); marble: marble.py (3D Blender/Cycles, ~60-70 min)
# ('stairs' = 2D guess-the-song in viral.py, still available)
NEW_FROM = datetime.date(2026, 12, 6)
MARBLE_ONLY_FROM = datetime.date(2026, 12, 8)  # Karthik (8 Dec): only marble videos from now on
def day_modes(d, count):
    if d >= MARBLE_ONLY_FROM:
        return ['marble'] * count
    if d >= NEW_FROM:  # every day: one merge-evolution + one guess-the-song, order alternates
        ms = ['marble', 'evolve']  # Karthik: everyone loved the marble video -> marble every day, in the 11:00 slot
        while len(ms) < count: ms += ms
        return ms[:count]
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
# rotation index per mode = how many times it was used before (2 videos/day): picks the title, and for
# evolve also the chain (life, animals, fruit, laugh, space, egg), so nothing repeats back-to-back
used = {}
d = datetime.date(2026, 11, 17)
while d < D:
    for m in day_modes(d, 2): used[m] = used.get(m, 0) + 1
    d += datetime.timedelta(days=1)
tidx = []
for m in modes: tidx.append(used.get(m, 0)); used[m] = used.get(m, 0) + 1
here = os.path.dirname(os.path.abspath(__file__))
learned = []
if 'marble' in modes:
    lp = subprocess.run([sys.executable, os.path.join(here, 'learn.py'), 'pick', day, str(modes.count('marble'))], capture_output=True, text=True)
    try: learned = json.loads(lp.stdout[lp.stdout.index('['):]); json.dump(learned, open(os.path.join(outdir, 'learned_plan.json'), 'w'), ensure_ascii=False, indent=1)
    except Exception: learned = []
def job(i):
    m = modes[i]; v = os.path.join(outdir, f'v{i+1}.mp4'); j = os.path.join(outdir, f'v{i+1}.json')
    if m == 'marble' and D >= datetime.date(2026, 12, 23):     # Karthik (22 Dec): "output like the video I sent" = glass marble run
        sys.path.insert(0, here); import glassrun as gr
        try: hist = [x for x in json.load(open(os.path.join(here, '..', 'data', 'history.json'))) if x.get('songs')]
        except Exception: hist = []
        plan = json.load(open(os.path.join(here, 'trend_calendar.json'))); names = dict(xmas='christmas-village'); day = plan['days'].get(D.isoformat())
        if day and day.get('world'): world, song = day['world'], day['song']
        else:                                                      # no trend entry: the world and song used longest ago
            lw = {x.get('theme'): k for k, x in enumerate(hist)}; ls = {x['songs'][0]: k for k, x in enumerate(hist)}
            world = min(plan['evergreen_worlds'], key=lambda n: lw.get(n, -1)); song = min(plan['evergreen_songs'], key=lambda n: ls.get(n, -1))
        if world == 'storm': song = 'Ride of the Valkyries'     # the meteors are written to this song
        w = os.path.join(outdir, f'work{i+1}'); g = [sys.executable, os.path.join(here, 'glassrun.py')]
        ti = sum(x.get('theme') == names.get(world, world) for x in hist) + i     # rotates that world's title patterns
        steps = [] if os.path.exists(os.path.join(w, 'scene.blend')) else [g + ['build', '--work', w, '--seed', str(base + i), '--world', world, '--song', song]]
        steps += [g + ['render', '--work', w], g + ['final', '--work', w, '--out', v, '--meta', j, '--title-idx', str(ti)]]
        for st in steps:
            r = subprocess.run(st, capture_output=True, text=True)
            if r.returncode != 0: return dict(index=i+1, mode=m, error=(r.stdout + r.stderr)[-800:])
        d = json.load(open(j))
        if not d.get('sync_ok'): return dict(index=i+1, mode=m, error='SYNC GATE FAILED - do not post: ' + r.stdout[-300:])
        d.update(index=i+1, file=os.path.basename(v)); return d
    if m == 'marble':
        extra = []
        if i < len(learned):  # songs / instruments / title chosen by learn.py from past views
            L = learned[i]; extra = ['--songs', '|'.join(L['songs']), '--fams', ','.join(L['fams'])]
            ti = L['title_idx']
        else: ti = tidx[i]
        r = subprocess.run([sys.executable, os.path.join(here, 'wall.py'), 'all', '--seed', str(base + i),
                            '--title-idx', str(ti), '--work', os.path.join(outdir, f'work{i+1}'),
                            '--out', v, '--meta', j] + extra, capture_output=True, text=True)
    elif m == 'mosaic':
        sys.path.insert(0, here); import mosaic as _mo
        cp = _mo.EMOJIS[(tidx[i] * 7) % len(_mo.EMOJIS)][0]   # step 7 through the list so animals/faces/objects alternate
        r = subprocess.run([sys.executable, os.path.join(here, 'mosaic.py'), '--seed', str(base + i), '--emoji', cp,
                            '--title-idx', str(tidx[i]), '--out', v, '--meta', j], capture_output=True, text=True)
    else:
        eng = 'viral.py' if m in ('evolve', 'stairs') else 'bounce.py'
        r = subprocess.run([sys.executable, os.path.join(here, eng), '--seed', str(base + i), '--mode', m,
                            '--out', v, '--meta', j, '--title-idx', str(tidx[i])], capture_output=True, text=True)
    if r.returncode != 0: return dict(index=i+1, mode=m, error=r.stderr[-800:])
    d = json.load(open(j)); d.update(index=i+1, file=os.path.basename(v), title_idx=tidx[i]); return d
with ThreadPoolExecutor(max_workers=1 if modes.count('marble') > 1 else 3) as ex:  # marbles one after another so v1 is ready first
    res = list(ex.map(job, range(count)))
json.dump(res, open(os.path.join(outdir, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
for r in res: print(r.get('index'), r.get('mode'), r.get('duration'), r.get('title') or r.get('error'))
