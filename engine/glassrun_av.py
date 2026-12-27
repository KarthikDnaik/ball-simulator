"""Sound, finishing and the sync gate for glassrun.py. Every sound is an impact: struck glass bells (right marble), marimba (left marble),
a small sleigh-bell shake on the strong melody hits, plus a very quiet roll while a marble rides the chrome rails."""
import os, json, subprocess, wave
import numpy as np
SR = 48000; FPS = 30; HERE = os.path.dirname(os.path.abspath(__file__)); T0 = 0.35
hz = lambda m: 440. * 2 ** ((m - 69) / 12)
def _modal(f, parts, dur, att=.0015):
    t = np.arange(int(SR * dur)) / SR; y = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in parts if f * r < 18000); return y * np.minimum(1, t / att)
def glass(m, g=1.):
    f = hz(m); y = _modal(f, [(1, 1., .62), (2, .30, .40), (3, .16, .22), (4.02, .20, .13), (6.8, .07, .06), (10.1, .04, .03)], 2.4)
    n = int(.012 * SR); y[:n] += .10 * np.random.default_rng(m).standard_normal(n) * np.exp(-np.arange(n) / (.003 * SR)); return .34 * g * y
def marimba(m, g=1.):
    f = hz(m); y = _modal(f, [(1, 1., .55), (2, .16, .35), (3.98, .30, .12), (9.9, .08, .035)], 2.0, .002); return .42 * g * y
def sleigh(seed):
    r = np.random.default_rng(seed); n = int(.22 * SR); t = np.arange(n) / SR; y = 0
    for f in r.uniform(4200, 9800, 26): y = y + r.uniform(.3, 1) * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / r.uniform(.02, .07))
    return .010 * y * np.minimum(1, t / .001)
def pluck(m, g=1.):
    f = hz(m); y = _modal(f, [(1, 1., .75), (2, .55, .42), (3, .30, .25), (4, .16, .16), (5.02, .09, .09)], 2.2, .001); return .36 * g * y
def drum(f0, g=1., d=.34):
    t = np.arange(int(SR * d * 2.2)) / SR; f = f0 * (1 + .9 * np.exp(-t / .022)); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / d); n = int(.02 * SR); y[:n] += .25 * np.random.default_rng(7).standard_normal(n) * np.exp(-np.arange(n) / (.004 * SR)); return .5 * g * y * np.minimum(1, t / .001)
def boom(g=1.):
    n = int(2.2 * SR); t = np.arange(n) / SR; y = np.sin(2 * np.pi * np.cumsum(34 + 46 * np.exp(-t / .07)) / SR) * np.exp(-t / .55); x = np.fft.rfft(np.random.default_rng(11).standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); x = np.fft.irfft(x * np.exp(-f / 260), n); x /= abs(x).max()
    return .62 * g * (y + .55 * x * np.exp(-t / .38)) * np.minimum(1, t / .002)
def soundtrack(plan):
    import glassrun as G
    world = plan.get('world', 'xmas'); lead = pluck if world == 'desert' else glass
    T = plan['T']; N = round(T * SR); out = np.zeros((N, 2)); q = plan['song']['q']
    def add(t, y, pan, g=1.):          # circular: tails wrap to the start, so the loop has no click
        i = (int(round(t * SR)) + np.arange(len(y))) % N; a = (pan + 1) * np.pi / 4; np.add.at(out[:, 0], i, g * y * np.cos(a)); np.add.at(out[:, 1], i, g * y * np.sin(a))
    for j, (t, m, d) in enumerate(plan['song']['mel']):
        strong = abs((t / q) % 2) < 1e-3; add(t + T0, lead(m, 1. if strong else .86), .28); add(t + T0, glass(m + 12, .16), .5)
        if world == 'storm': add(t + T0, marimba(m, .38), .2); add(t + T0, pluck(m - 12, .45), .1)
        if strong and world in ('xmas', 'newyear'): add(t + T0, sleigh(j % 5), .1)
    for t, m, ch, d in plan['song']['acc']:
        add(t + T0, marimba(m), -.32)
        if world == 'storm': add(t + T0, drum(58, .95, .42), -.1)
        elif world == 'desert': add(t + T0, drum(92, .55, .20), -.1)
        elif world == 'newyear': add(t + T0, drum(64, .55, .22), -.1)
        for x in ch[1:]: add(t + T0, marimba(x, .30), -.15)
    for t in plan['song'].get('dum', ()): add(t + T0, boom(.72), 0)          # a meteor lands on every big note
    ev = G.lane_events(plan['song']); rng = np.random.default_rng(3); roll = np.zeros((N, 2))
    for k, pan in (('L', -.4), ('R', .4)):
        for t, g in ev[k]:
            if g > .9:
                n = int((g - G.TAU - .14) * SR); x = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); x *= np.exp(-((np.log(np.maximum(f, 1)) - np.log(620)) / .5) ** 2); x = np.fft.irfft(x, n); x /= abs(x).max(); e = np.sin(np.linspace(0, np.pi, n)) ** .5; add(t + G.TAU, x * e, pan, .018)
    n = int(1.9 * SR); t = np.arange(n) / SR; wet = np.zeros_like(out)
    for c in (0, 1):
        ir = np.random.default_rng(20 + c).standard_normal(n) * np.exp(-t / .42) * np.minimum(1, t / .012); I = np.fft.rfft(ir, N) if n <= N else None
        F = np.fft.rfftfreq(N, 1 / SR); wet[:, c] = np.fft.irfft(np.fft.rfft(out[:, c]) * I * np.exp(-F / 5200) * (1 - np.exp(-F / 180)), N)
    wet *= .16 * np.sqrt((out ** 2).mean() / (wet ** 2).mean()) * 2.2; y = out + wet; y = np.tanh(y / abs(y).max() * 1.0) / np.tanh(1.0) * .80
    return y
def save(y, fn):
    with wave.open(fn, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())

# patterns copied from the most-viewed marble videos (YouTube search, 22 Dec 2026): 224M, 21M, 3.3M and 1.5M views
TITLES = ['{SONG} Marble Music', '{song} - Marble Music #shorts', '2 Marbles Playing {song} in Harmony 🎵 #simulation #satisfying #shorts', '{song} - Marble Music #satisfying #christmas #music']
COMPOSER = {'Ride of the Valkyries': 'Wagner, 1856', "Beethoven's 5th Symphony": 'Beethoven, 1808', 'Jingle Bells': 'J. Pierpont, 1857', 'Ode to Joy': 'Beethoven', 'In the Hall of the Mountain King': 'Grieg', 'Für Elise': 'Beethoven'}
_N = ' Original scene, not connected to any film: no film music, characters or footage.'
WORLD_TEXT = dict(
 xmas=dict(place='a snowy Christmas village', emoji='🎄', ask='One of the characters stole a Christmas present. Who is SUS? 👀 And how many ducks did you find? Comment below!', tags='#christmas #merrychristmas #sus', note='', titles=None),
 storm=dict(place='doomsday with a whole hero team watching', emoji='☄️', ask='One of the characters on the sign caused this. Who is SUS? 👀 And how many ducks did you find? Comment below!', tags='#doomsday #superhero #sus', note=_N, titles=['DOOMSDAY Marble Music ☄️ {song}', '{song} - Marble Music ☄️ DOOMSDAY #satisfying #shorts']),
 desert=dict(place='the dunes of a two-moon desert planet', emoji='🏜️', ask='Did you recognise the song? Comment below!', tags='#desert #scifi', note=_N, titles=['DESERT PLANET Marble Music 🏜️ {song}', '{song} - Marble Music in the dunes 🏜️ #satisfying #shorts']),
 newyear=dict(place='a New Year skyline', emoji='🎆', ask='One of the party guests is a time traveller from the future. Who is SUS? 👀 And how many ducks did you find? Comment below!', tags='#newyear #happynewyear #sus', note='', titles=['HAPPY NEW YEAR 2027 Marble Music 🎆', 'Happy New Year 2027 🎆 {song} - Marble Music #shorts']))
def finish(img, handle, side):
    import cv2
    im = cv2.resize(img, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    s = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); m = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY); k = np.clip((m.astype(np.float32) - 172) / 83, 0, 1)[..., None]; b = s.astype(np.float32) * k
    gl = .42 * cv2.GaussianBlur(b, (0, 0), 2.6) + .40 * cv2.GaussianBlur(b, (0, 0), 9) + .22 * cv2.GaussianBlur(b, (0, 0), 26); gl = cv2.resize(np.clip(gl, 0, 255).astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_CUBIC)
    im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0); inv = cv2.multiply(255 - im, 255 - gl, scale=1 / 255.); im = 255 - inv     # screen
    x, y = (742, 548) if side else (64, 1296); h, w = handle.shape[:2]; r = im[y:y + h, x:x + w]; a = handle[..., None].astype(np.float32) / 255 * .85; im[y:y + h, x:x + w] = (r * (1 - a) + 255 * a).astype(np.uint8)
    return im
def handle_img():
    from PIL import Image, ImageDraw, ImageFont
    f = next((os.path.join(d, n) for d, _, ns in os.walk(os.path.join(HERE, 'assets', 'fonts')) for n in ns if 'Comic' in n), None); f = ImageFont.truetype(f, 36); im = Image.new('L', (300, 54)); ImageDraw.Draw(im).text((4, 4), '@Ball_simulator', font=f, fill=255); return np.array(im)
def caption(txt):
    """white bold text with a black outline, as a (bgr, alpha) patch"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(HERE, 'assets', 'fonts', 'Anton-Regular.ttf'), 70); b = ImageDraw.Draw(Image.new('L', (9, 9))).textbbox((0, 0), txt, font=f, stroke_width=8); w, h = b[2] - b[0] + 8, b[3] - b[1] + 8
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, font=f, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255)); a = np.array(im); return a[..., :3][..., ::-1].astype(np.float32), a[..., 3:].astype(np.float32) / 255
def final(work, out, meta, frames='frames', title_idx=0):
    import cv2
    plan = json.load(open(os.path.join(work, 'plan.json'))); n = plan['nfr']; wav = os.path.join(work, 'audio.wav'); y_ = soundtrack(plan); y_ = y_ * np.minimum(1, (len(y_) - np.arange(len(y_))) / (.045 * SR))[:, None] ** 1.5; save(y_, wav); tmp = out + '.part.mp4'
    miss = [f for f in range(n) if not os.path.exists(os.path.join(work, frames, f'{f:04d}.png'))]; assert not miss, f'missing frames {miss[:5]}'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-maxrate', '26M', '-bufsize', '40M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-t', str(plan['T']), '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    h = handle_img()
    wo = plan.get('whiteout'); caps = [(a, b, *caption(t)) for a, b, t in plan.get('captions', ())]
    for f in range(n):
        im = finish(cv2.imread(os.path.join(work, frames, f'{f:04d}.png')), h, f < n // 2)
        for a, b, rgb, al in caps:
            if a <= f <= b: k = min(1, (f - a + 1) / 5, (b - f + 1) / 5); h_, w_ = al.shape[:2]; y0, x0 = 1400, (1080 - w_) // 2; r = im[y0:y0 + h_, x0:x0 + w_]; im[y0:y0 + h_, x0:x0 + w_] = (r * (1 - al * k) + rgb * al * k).astype(np.uint8)
        if wo and f > wo: k = ((f - wo) / (n - 1 - wo)) ** 1.25; im = cv2.addWeighted(im, 1 + .5 * k, np.full_like(im, (225, 246, 255)), k, 0)      # the asteroid lands, the loop restarts
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); ok = check(work, out); name = plan['song']['name']
    cr = '\n'.join(f"3D model: \"{m['name']}\" by {m['user']} ({m['license']}) {m['url']}" for m in plan['credits'])
    w = plan.get('world', 'xmas'); W = WORLD_TEXT[w]; T_ = W['titles'] or TITLES
    d = f"Two glass marbles race through {W['place']} and play {name} {W['emoji']} Every note is a marble hitting a glass bar.\n\n{W['ask']} New marble music every day, subscribe!\n\nMusic: {name} ({COMPOSER.get(name, 'traditional')}, public domain), arranged and performed by the marbles.{W['note']}\n{cr}\n\n#marblerun #marblemusic #satisfying {W['tags']} #simulation #shorts"
    if meta: json.dump(dict(mode='marble', engine='glassrun', song=name, songs=[name], fams=['glassrun'], instruments=['glass bells', 'marimba'], theme=dict(xmas='christmas-village').get(w, w), title_idx=title_idx, title=T_[title_idx % len(T_)].format(song=name, SONG=name.upper()), description=d, duration=plan['T'], sync_ok=ok), open(meta, 'w'), indent=1, ensure_ascii=False)
    return ok
def check(work, video):
    """measured on the finished file: is there a sound at every impact, and an impact at every sound?"""
    plan = json.load(open(os.path.join(work, 'plan.json'))); r = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout; y = np.frombuffer(r, np.float32)
    H = 96; k = len(y) // H; W = 512; e = np.array([np.sqrt((y[max(0, i * H):i * H + W] ** 2).mean() + 1e-10) for i in range(k)])
    pad = np.pad(y, (W, W)); S = np.abs(np.fft.rfft(np.stack([pad[i * H + W - W // 2:i * H + W + W // 2] for i in range(k)]) * np.hanning(W))); fl = np.maximum(0, np.log1p(20 * S[4:]) - np.log1p(20 * S[:-4])).sum(1); fl = np.r_[0, 0, fl, 0, 0]
    hits = np.array(sorted(set(round(t % plan['T'], 4) for t, _ in plan['hits']))); off = []; silent = 0; near = np.median(fl)
    for t in hits:
        a, b = int((t - .05) * SR / H), int((t + .05) * SR / H); w = fl[max(a, 0):b]; i = int(w.argmax())
        if w[i] < near * 4: silent += 1
        else: off.append((max(a, 0) + i) * H / SR - t)
    pk = [i for i in range(3, len(fl) - 3) if fl[i] == fl[i - 3:i + 4].max() and fl[i] > np.percentile([fl[int(t * SR / H) - 4:int(t * SR / H) + 6].max() for t in hits], 5) * .8]
    stray = [round(i * H / SR, 2) for i in pk if np.abs(hits - i * H / SR).min() > .05]; off = np.array(off or [999.]) * 1000
    ok = bool(silent == 0 and not stray and len(off) and np.abs(off).max() < 34)
    print(f'SYNC impacts {len(hits)} silent {silent} stray sounds {len(stray)} {stray[:6]} | offset ms median {np.median(off):.1f} worst {np.abs(off).max():.1f} | {"PASS" if ok else "FAIL"}'); return ok
