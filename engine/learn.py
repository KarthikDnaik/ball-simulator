#!/usr/bin/env python3
"""Learn what gets views on Ball_simulator and pick the next marble videos' songs, instruments and title.

data/history.json  : list of posted videos {date, slot, post_id, mode, songs, fams, title_idx, title, views, likes, age_h}
usage:
  python3 learn.py update metrics.json   # metrics.json = [{post_id, views, likes, sent_at}] pulled from Buffer list_posts(includeMetrics)
  python3 learn.py pick YYYY-MM-DD 2     # prints a plan JSON: [{songs:[..], fams:[..], title_idx:k, why:".."}, ...]
  python3 learn.py add  YYYY-MM-DD slot post_id meta.json   # record a new post
  python3 learn.py report                # what is working, for the summary to Karthik
Score = views of posts at least 20 h old (likes/views as a tie-breaker). 70% exploit the best options, 30% try something new.
"""
import sys, os, json, random, datetime, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
HIST = os.path.join(HERE, '..', 'data', 'history.json')
FAMS = ['cymbal', 'speaker', 'handpan', 'pad', 'bar']
NTITLES = 8

def load():
    try: return json.load(open(HIST))
    except Exception: return []
def save(h):
    os.makedirs(os.path.dirname(HIST), exist_ok=True); json.dump(h, open(HIST, 'w'), ensure_ascii=False, indent=1)

def scored(h):
    return [x for x in h if x.get('mode') == 'marble' and x.get('views') is not None and x.get('age_h', 0) >= 20]

def table(h, key):
    agg = {}
    for x in scored(h):
        vals = x[key] if isinstance(x[key], list) else [x[key]]
        for v in vals: agg.setdefault(v, []).append(x['views'])
    return {k: (statistics.mean(v), len(v)) for k, v in agg.items()}

def pick_ranked(options, tab, n, rng, explore):
    known = sorted([o for o in options if o in tab], key=lambda o: -tab[o][0])
    unknown = [o for o in options if o not in tab]; rng.shuffle(unknown)
    out = []
    for i in range(n):
        pool_new = [o for o in unknown if o not in out]; pool_best = [o for o in known if o not in out]
        if pool_new and (rng.random() < explore or not pool_best): out.append(pool_new[0])
        elif pool_best: out.append(pool_best[0] if rng.random() < 0.75 or len(pool_best) == 1 else pool_best[1])
        else:
            rest = [o for o in options if o not in out]
            if not rest: break
            out.append(rng.choice(rest))
    return out

def pick(day, count):
    from viral import SONGS
    h = load(); rng = random.Random(day)
    ts, tf, tt = table(h, 'songs'), table(h, 'fams'), table(h, 'title_idx')
    recent = [x for x in h if x.get('mode') == 'marble'][-1:]   # don't repeat yesterday's last songs
    recent_songs = {s for x in recent for s in x['songs']}
    plans = []
    for i in range(count):
        explore = 0.3
        options = [s for s in SONGS if s not in recent_songs]
        if len(options) < 3: options = list(SONGS)
        songs = pick_ranked(options, ts, 3, rng, explore)
        fams = pick_ranked(FAMS, tf, 3, rng, explore)
        ti = pick_ranked(list(range(NTITLES)), tt, 1, rng, explore if i == 0 else 0.5)[0]
        recent_songs |= set(songs)
        why = (f"songs avg views {[round(ts[s][0]) if s in ts else 'new' for s in songs]}, "
               f"title #{ti} avg {round(tt[ti][0]) if ti in tt else 'new'}")
        plans.append(dict(songs=songs, fams=fams, title_idx=ti, why=why))
    return plans

def update(path):
    h = load(); m = {x['post_id']: x for x in json.load(open(path))}
    now = datetime.datetime.now(datetime.timezone.utc)
    for x in h:
        if x.get('post_id') in m:
            y = m[x['post_id']]; x['views'] = y.get('views'); x['likes'] = y.get('likes')
            if y.get('sent_at'):
                st = datetime.datetime.fromisoformat(y['sent_at'].replace('Z', '+00:00')); x['age_h'] = round((now - st).total_seconds() / 3600, 1)
    save(h)

def add(day, slot, post_id, meta_path):
    h = load(); m = json.load(open(meta_path))
    h.append(dict(date=day, slot=slot, post_id=post_id, mode=m.get('mode'), songs=m.get('songs', []),
                  fams=m.get('instruments', []), title_idx=m.get('title_idx'), title=m.get('title'), views=None, likes=None, age_h=0))
    save(h)

def report():
    h = load(); s = scored(h)
    if not s: print('no scored videos yet'); return
    best = max(s, key=lambda x: x['views'])
    print(f"{len(s)} marble videos scored, avg {round(statistics.mean(x['views'] for x in s))} views; best {best['views']} ({best['title']})")
    for key in ('songs', 'fams', 'title_idx'):
        t = sorted(table(h, key).items(), key=lambda kv: -kv[1][0])[:3]
        print(key, 'top:', ', '.join(f"{k} {round(v[0])} ({v[1]})" for k, v in t))

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'update': update(sys.argv[2])
    elif c == 'pick': print(json.dumps(pick(sys.argv[2], int(sys.argv[3])), ensure_ascii=False, indent=1))
    elif c == 'add': add(*sys.argv[2:6])
    elif c == 'report': report()
