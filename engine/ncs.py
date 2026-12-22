"""Popular, legally free music for the marble Shorts: NoCopyrightSounds (ncs.io).

Karthik (21 Dec): "I want trending songs to each video ... fair and square, no copyright excuses."
NCS tracks (Mortals, Royalty, Fearless, Heroes Tonight, Invincible, the Funk/phonk remixes ...) are some of the
most-played songs on YouTube, and NCS lets independent creators use them free on YouTube, monetised videos included,
as long as the description carries the credit block below (https://ncs.io/usage-policy).
Never commit the mp3s to the public repo; they are downloaded fresh at render time.

  python3 ncs.py list                    # library sorted by plays
  python3 ncs.py prep --work W [--slug mortals] [--exclude a,b]   # pick + download + cut the drop + find hits
"""
import os, re, json, sys, argparse, subprocess, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYLISTS = ['ncs-top-100', 'ascension-phonk', 'gaming-music-2026', 'geometry-dash-ahh-music']
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
SR = 44100

def fetch(url, timeout=40):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()

def records(html):
    h = html.replace('\\"', '"')
    out = []
    for m in re.finditer(r'\{"id":"rec[^"]+","slug":"[^"]*","path":"(/[^"]+)".*?"playsTo":[^}]*\}', h):
        s = m.group(0)
        def g(k, pat='"([^"]*)"'):
            r = re.search('"' + k + '":' + pat, s); return r.group(1) if r else None
        mp3 = g('mp3')
        if not mp3: continue
        sped = re.search(r'"a":"sped-up","l":"Sped Up","mp3":"([^"]+)"', s)
        out.append(dict(path=m.group(1), title=g('title').encode().decode('unicode_escape', 'ignore') if g('title') else '',
                        artist=g('artist') or '', genre=(g('genre') or '').replace('\\u0026', '&'),
                        plays=int(g('plays', r'(\d+)') or 0), bpm=int(g('bpm', r'(\d+)') or 0), energy=g('energy') or '',
                        youtube=g('youtube') or '', mp3=mp3, sped=sped.group(1) if sped else None))
    return out

def library(cache=os.path.join('/tmp', 'ncs_library.json')):
    if os.path.exists(cache): return json.load(open(cache))
    lib = {}
    for pl in PLAYLISTS:
        for url in (f'https://ncs.io/playlist/{pl}', f'https://ncs.io/playlists/{pl}'):
            try: html = fetch(url).decode('utf8', 'ignore')
            except Exception: continue
            rs = records(html)
            if rs:
                for r in rs: lib.setdefault(r['path'], r)
                break
    lib = sorted(lib.values(), key=lambda r: -r['plays'])
    if lib: json.dump(lib, open(cache, 'w'))
    return lib

def genre_word(g):
    g = g.lower()
    for k, w in (('phonk', 'PHONK'), ('funk', 'PHONK'), ('witch', 'PHONK'), ('trap', 'TRAP'), ('dubstep', 'DUBSTEP'),
                 ('drum', 'DnB'), ('house', 'HOUSE'), ('bass', 'BASS')):
        if k in g: return w
    return 'EDM'

def credit(r):
    artist = r['artist']; title = r['title']
    lines = [f"Song: {artist} - {title} [NCS Release]", "Music provided by NoCopyrightSounds",
             f"Free Download/Stream: http://ncs.io{r['path']}"]
    if r.get('youtube'): lines.append(f"Watch: {r['youtube']}")
    return '\n'.join(lines)

def pick(lib, exclude=(), seed=0):
    """popular first: big hits get picked most, phonk/funk/trap (the ball-video trend) weighted up; no recent repeats"""
    rng = np.random.default_rng(seed)
    pool = [r for r in lib if r['path'].strip('/') not in exclude and r['title'] not in exclude and r['energy'] != 'low']
    if not pool: pool = lib
    w = np.array([np.log10(max(r['plays'], 10)) ** 3 * (1.6 if genre_word(r['genre']) in ('PHONK', 'TRAP') else 1.0)
                  for r in pool])
    top = np.argsort(-w)[:25]
    return pool[int(rng.choice(top, p=w[top] / w[top].sum()))]

def prepare(r, work, seg_len=15.0, sped=None):
    """download, cut the most energetic part (the drop), find the hits the marble lands on"""
    import librosa
    os.makedirs(work, exist_ok=True)
    use_sped = bool(r.get('sped')) and (sped if sped is not None else r['bpm'] and r['bpm'] < 100)
    url = r['sped'] if use_sped else r['mp3']
    mp3 = os.path.join(work, 'track.mp3')
    open(mp3, 'wb').write(fetch(url, 120))
    y, _ = librosa.load(mp3, sr=SR, mono=True)
    hop = 512
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    onset = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=SR, hop_length=hop)
    bt = librosa.frames_to_time(beats, sr=SR, hop_length=hop)
    fr = lambda t: int(t * SR / hop)
    # best window = loudest + busiest, starting on a beat, skipping the intro
    best = None; dur = len(y) / SR
    for b in bt:
        if b < 8 or b + seg_len > dur - 3: continue
        a, e = fr(b), fr(b + seg_len)
        sc = rms[a:e].mean() * 1.0 + 0.002 * onset[a:e].mean() + 0.3 * rms[a:fr(b + 2)].mean()
        if best is None or sc > best[0]: best = (sc, b)
    s0 = best[1] if best else max(0.0, min(30.0, dur / 3))
    # hits: every beat, plus strong off-beat onsets (makes it feel like the marble plays the track)
    seg_b = [t - s0 for t in bt if s0 <= t < s0 + seg_len]
    on_fr = librosa.onset.onset_detect(onset_envelope=onset, sr=SR, hop_length=hop, backtrack=False)
    on_t = librosa.frames_to_time(on_fr, sr=SR, hop_length=hop)
    strong = np.percentile(onset[on_fr], 70) if len(on_fr) else 0
    extra = [t - s0 for t, f in zip(on_t, on_fr) if s0 <= t < s0 + seg_len and onset[f] >= strong]
    cand = sorted(seg_b + extra); hits = []
    for t in cand:
        if not hits or t - hits[-1] >= 0.2: hits.append(round(float(t), 3))
    sf = os.path.join(work, 'track_full.wav')
    import wave
    a = y; a = a / (np.abs(a).max() + 1e-6) * 0.95
    with wave.open(sf, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((a * 32767).astype(np.int16).tobytes())
    os.remove(mp3)
    # Karthik (21 Dec): "I needed only beats, not the entire music" -> keep only the beat (drums + bass) of the drop,
    # split with Demucs; the marble's hits are re-detected on the drum stem so every hit lands on a drum hit.
    try:
        beat_wav, s0_beat, hits_b = beat_only(y, s0, seg_len, work)
        if len(hits_b) >= 12: hits = hits_b
        sf, s0 = beat_wav, s0_beat
    except Exception as e:
        print('beat split failed, full track used:', e, file=sys.stderr)
    info = dict(track=r, seg_start=round(float(s0), 3), hits=hits, tempo=float(np.atleast_1d(tempo)[0]), sped=use_sped,
                genre_word=genre_word(r['genre']), credit=credit(r), audio=sf)
    json.dump(info, open(os.path.join(work, 'track.json'), 'w'), indent=1, ensure_ascii=False)
    open(USED, 'a').write(r['title'] + '\n' + r['path'].strip('/') + '\n')
    return info

USED = '/tmp/ncs_used.txt'   # tracks picked earlier in this run (so v1 and v2 never share a song)
PAD = 1.5
def beat_only(y, s0, seg_len, work):
    import wave, librosa, shutil
    a = y[max(0, int((s0 - PAD) * SR)): int((s0 + seg_len + PAD + 1) * SR)]
    seg = os.path.join(work, 'seg.wav')
    with wave.open(seg, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((a / (np.abs(a).max() + 1e-6) * 0.95 * 32767).astype(np.int16).tobytes())
    od = os.path.join(work, 'stems')
    subprocess.run([sys.executable, '-m', 'demucs', '-n', 'htdemucs', '-o', od, seg], check=True, capture_output=True)
    sd = os.path.join(od, 'htdemucs', 'seg')
    def ld(n):
        x, _ = librosa.load(os.path.join(sd, n + '.wav'), sr=SR, mono=True); return x
    # Karthik (22 Dec): "totally out of sync" -> the drum stem also had hi-hats/bass going on between the marble's hits.
    # Now: hits = the song's KICK + SNARE hits only (found on the Demucs drum stem, low and mid bands), and the audio is
    # ONLY those hits (wall.py cuts each one out at the exact moment the marble lands), so sound = impact, always.
    drums = ld('drums'); n = len(drums)
    mix = drums / (np.abs(drums).max() + 1e-6) * 0.95
    out = os.path.join(work, 'beat.wav')
    with wave.open(out, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())
    hop = 256
    S = np.abs(librosa.stft(drums, n_fft=2048, hop_length=hop)); fq = librosa.fft_frequencies(sr=SR, n_fft=2048)
    def band_on(lo, hi):
        b_ = S[(fq >= lo) & (fq < hi)]; e = np.log1p(b_.sum(0)); d = np.maximum(0, np.diff(e, prepend=e[0])); return d / (d.max() + 1e-9)
    env = np.maximum(band_on(30, 160), band_on(160, 3000))          # kick or snare
    fr = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=hop, backtrack=False, delta=0.08, wait=int(0.18 * SR / hop))
    thr = np.percentile(env[fr], 35) if len(fr) else 0
    ts = [librosa.frames_to_time(f, sr=SR, hop_length=hop) - PAD for f in fr if env[f] >= thr]
    hits = []
    for t in ts:
        if 0 <= t < seg_len and (not hits or t - hits[-1] >= 0.22): hits.append(round(float(t), 3))
    shutil.rmtree(od, ignore_errors=True); os.remove(seg)
    return out, PAD, hits

def recent_tracks(n=20):
    used = open(USED).read().split('\n') if os.path.exists(USED) else []
    p = os.path.join(HERE, '..', 'data', 'history.json')
    try: h = json.load(open(p))
    except Exception: return [u for u in used if u]
    out = [u for u in used if u]
    for e in h[-n:]:
        out += [x for x in (e.get('songs') or []) if isinstance(x, str)]
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['list', 'prep'])
    ap.add_argument('--work'); ap.add_argument('--slug'); ap.add_argument('--exclude', default='')
    ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args(); lib = library()
    if a.cmd == 'list':
        for r in lib: print(f"{r['plays']:>11,}  {r['bpm']:>3}  {r['genre'][:16]:16}  {r['artist']} - {r['title']}  {r['path']}")
    else:
        if a.slug: r = next(x for x in lib if x['path'].strip('/').lower() == a.slug.lower())
        else: r = pick(lib, set(filter(None, a.exclude.split(','))) | set(recent_tracks()), a.seed)
        info = prepare(r, a.work); print(json.dumps({k: v for k, v in info.items() if k != 'hits'}, ensure_ascii=False))
        print('hits', len(info['hits']), info['hits'][:12], file=sys.stderr)
