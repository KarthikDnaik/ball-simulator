"""WORLDCLOCK: who gets the New Year first? The marble hops over 36 country flags in the real order in which midnight reaches them (The Blue Danube, 1866).
  python3 worldclock.py build|render|final|check --work W [...]    same options as eras.py, which does the scene and the rendering"""
import sys, os, math, json, argparse, subprocess
import numpy as np, cv2
import eras as E
HERE = E.HERE
# flag, name, city, UTC offset on 1 Jan 2027 (checked with the IANA time zone data: southern summer time included)
C = [('ki', 'KIRIBATI', 'KIRITIMATI', '+14'), ('nz', 'NEW ZEALAND', 'AUCKLAND', '+13'), ('to', 'TONGA', "NUKU'ALOFA", '+13'), ('fj', 'FIJI', 'SUVA', '+12'), ('au', 'AUSTRALIA', 'SYDNEY', '+11'), ('pg', 'PAPUA NEW GUINEA', 'PORT MORESBY', '+10'),
     ('jp', 'JAPAN', 'TOKYO', '+9'), ('kr', 'SOUTH KOREA', 'SEOUL', '+9'), ('ph', 'PHILIPPINES', 'MANILA', '+8'), ('cn', 'CHINA', 'BEIJING', '+8'), ('my', 'MALAYSIA', 'KUALA LUMPUR', '+8'), ('id', 'INDONESIA', 'JAKARTA', '+7'), ('vn', 'VIETNAM', 'HANOI', '+7'), ('th', 'THAILAND', 'BANGKOK', '+7'),
     ('bd', 'BANGLADESH', 'DHAKA', '+6'), ('np', 'NEPAL', 'KATHMANDU', '+5:45'), ('in', 'INDIA', 'NEW DELHI', '+5:30'), ('pk', 'PAKISTAN', 'KARACHI', '+5'), ('ae', 'UAE', 'DUBAI', '+4'), ('sa', 'SAUDI ARABIA', 'RIYADH', '+3'), ('ke', 'KENYA', 'NAIROBI', '+3'), ('tr', 'TURKEY', 'ISTANBUL', '+3'), ('ru', 'RUSSIA', 'MOSCOW', '+3'),
     ('eg', 'EGYPT', 'CAIRO', '+2'), ('za', 'SOUTH AFRICA', 'JOHANNESBURG', '+2'), ('gr', 'GREECE', 'ATHENS', '+2'), ('de', 'GERMANY', 'BERLIN', '+1'), ('fr', 'FRANCE', 'PARIS', '+1'), ('it', 'ITALY', 'ROME', '+1'), ('ng', 'NIGERIA', 'LAGOS', '+1'), ('gb', 'UNITED KINGDOM', 'LONDON', '+0'),
     ('ar', 'ARGENTINA', 'BUENOS AIRES', '-3'), ('br', 'BRAZIL', 'RIO', '-3'), ('ca', 'CANADA', 'TORONTO', '-5'), ('us', 'USA', 'NEW YORK', '-5'), ('mx', 'MEXICO', 'MEXICO CITY', '-6')]
D9 = (1, 1, 1, 1, 2, 1, 2, 1, 2); PH = ((62, 62, 66, 69, 69, 81, 81, 78, 78), (62, 62, 66, 69, 69, 81, 81, 79, 79), (61, 61, 64, 71, 71, 83, 83, 79, 79), (61, 61, 64, 71, 71, 83, 83, 78, 78))
E.Q = .4; E.MEL = [(m, d) for p in PH for m, d in zip(p, D9)]
def _n():
    b = 0; o = []
    for m, d in E.MEL: o.append((b, m, d)); b += d
    assert b == 48 and abs(b * E.Q - E.T) < 1e-9 and len(o) == len(C); return o
E.N_ = _n(); E.HB = [n[0] for n in E.N_]; E.HT = [E.T0 + b * E.Q for b in E.HB]; E.kz = lambda m: .52 + .034 * (m - 61)
E.era_at = lambda f: ('e27', None, 99); E.jobs = lambda: {e[1]: (list(range(E.NF)) if e[1] == 'e27' else []) for e in E.ERAS}
E.KEYIMG = [f'{HERE}/assets/flags/{c[0]}.png' for c in C]; E.KLX = .95; E.LOW = [(4.4, 1.0, .22), (14.0, 1.1, .25)]; E.TILT = .30; E.SUSCOW = False; E.FILL27 = 300; E.EXTRA = ('storm', 'desert')
E.FWB = tuple((12 * p + b, n) for p in range(4) for b, n in ((4, 2), (7, 1), (10, 2))) + ((0, 2),)
E.LMARK = [('taj', 32.5, 1, 6.3, 3.3, 2.6, 0.), ('temple', 41.5, -1, 6.0, 3.0, 2.4, 0.), ('eiffel', 47.5, 1, 5.2, 7.2, 1.7, .4), ('bigben', 3.4, -1, 4.9, 7.2, 1.1, 0.), ('liberty', 11.0, 1, 4.8, 6.6, 1.3, 0.)]
E.CAST = [('palm', 9.8, -1, 2.7), ('palm', 18.0, 1, 2.8), ('dragon', 21.0, 1, 2.0), ('astro', 15.5, -1, 1.6), ('monkey', 26.0, -1, 1.5), ('camel', 34.5, -1, 1.9), ('alien', 39.0, 1, 1.6), ('robot', 44.5, -1, 2.2), ('biped', 1.2, 1, 1.6)]
CAP = [(-1., 2.4, 'WHO GETS 2027 FIRST?'), (3.4, 8.2, 'WHERE ARE YOU WATCHING FROM?'), (9.4, 13.4, 'WHICH COUNTRY IS MISSING?'), (14.6, 18.7, 'DID YOU FIND YOUR FLAG?')]
CH = {62: (50, 57, 62, 66), 61: (45, 55, 61, 64)}

def soundtrack():
    import eras_av as V, glassrun_av as A; SR = V.SR; N = round(E.T * SR); out = np.zeros((N, 2)); wet = np.zeros(N); fw = {b for b, _ in E.FWB}
    def add(t, y, pan, rev=0.): i = (int(round(t * SR)) + np.arange(len(y))) % N; a = (pan + 1) * np.pi / 4; np.add.at(out[:, 0], i, y * np.cos(a) * 1.3); np.add.at(out[:, 1], i, y * np.sin(a) * 1.3); np.add.at(wet, i, y * rev)
    for j, (b, m, d) in enumerate(E.N_):
        t = E.HT[j]; k = b % 12; up = m > 72; s = 1. if k in (4, 0) else .86
        if up: add(t, A.glass(m, s * .85), .25, .6); add(t, V.piano(m, .5), .2, .5); add(t, V.piano(m - 5 if m != 83 else 76, .35), -.2, .5); add(t, A.pluck(m - 12, .4), -.1, .3)
        else: add(t, V.piano(m, s), 0, .5); add(t, V.piano(m - 12, .55), -.1, .4); add(t, A.marimba(m, .55), .1, .3); add(t, A.glass(m, .35), .3, .5)
        if k == 4:                                                       # the big waltz downbeat
            root = (50, 45, 45, 50)[b // 12]
            for q in (root - 12, root, root + 7): add(t, V.piano(q, .8 if q < root + 7 else .4), -.2, .4)
            add(t, A.drum(58, .7, .24), 0)
        else: add(t, A.drum(88, .22, .2), 0)
        if b in fw: add(t, A.boom(.42 if k == 4 else .28), 0, .3)
    n = int(2.2 * SR); t = np.arange(n) / SR; F = np.fft.rfftfreq(N, 1 / SR); w = np.zeros((N, 2)); S = np.fft.rfft(wet)
    for c in (0, 1): ir = np.random.default_rng(20 + c).standard_normal(n) * np.exp(-t / .45) * np.minimum(1, t / .015); w[:, c] = np.fft.irfft(S * np.fft.rfft(ir, N) * np.exp(-F / 4800) * (1 - np.exp(-F / 180)), N)
    w *= .36 * np.sqrt((out ** 2).mean() / (w ** 2).mean()); y = out + w; y = np.tanh(1.5 * y / abs(y).max()) / np.tanh(1.5) * .84
    return y * np.minimum(1, (N - np.arange(N)) / (.045 * SR))[:, None] ** 1.5
_f = {}
def flag(i):
    if i not in _f:
        im = cv2.imread(E.KEYIMG[i], cv2.IMREAD_UNCHANGED); im = im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]); h = 150; w = min(300, round(im.shape[1] * h / im.shape[0])); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); box = im[..., 3].min() > 200; p = np.zeros((h + 24, w + 24, 4), np.uint8)
        if box: cv2.rectangle(p, (3, 3), (w + 20, h + 20), (0, 0, 0, 255), -1); cv2.rectangle(p, (7, 7), (w + 16, h + 16), (255, 255, 255, 255), -1)
        a = im[..., 3:].astype(np.float32) / 255; z = p[12:-12, 12:-12]; z[:] = np.dstack([z[..., :3] * (1 - a) + im[..., :3] * a, np.maximum(z[..., 3], im[..., 3])]); _f[i] = (p[..., :3].copy(), p[..., 3].copy())
    return _f[i]
def frame(work, plan, f, hd):
    import eras_av as V; im = V.era_img(work, 'e27', f); t = f / 30; i = max([k for k, h in enumerate(E.HT) if h <= t + 1e-6], default=len(C) - 1); n = f - math.ceil(E.HT[i] * 30 - 1e-6) if t + 1e-6 >= E.HT[0] else 20; pop = 1 + .20 * math.exp(-n / 2.2); c = C[i]
    V.paste(im, flag(i), 540, 250, pop); a = V.text(c[1], 124, 9, (255, 214, 92)); fit = min(1, 960 / a[1].shape[1]); V.paste(im, a, 540, 405, fit * (1 + .10 * math.exp(-n / 2.2)))
    V.paste(im, V.text(f'2027 IN {c[2]}  (UTC{c[3]})', 50, 6), 540, 505)
    q = 860 / len(C)
    for j in range(len(C)):
        x = int(110 + j * q); on = j <= i if t >= E.HT[0] - 1e-6 else True; u = j / (len(C) - 1); col = (int(90 + 165 * (1 - u) ** 2), int(255 - 150 * u), 255) if on else (90, 86, 82); cv2.rectangle(im, (x, 560), (int(x + q - 3), 580), (0, 0, 0), -1); cv2.rectangle(im, (x + 2, 562), (int(x + q - 5), 578), col, -1)
    for a_, b_, s in CAP:
        if a_ <= t <= b_: z = min(1, (t - a_ + .034) / .12, (b_ - t + .034) / .12); w = V.text(s, 76, 9); V.paste(im, w, 540, 1480, min(1, 980 / w[1].shape[1]) * (.9 + .1 * z), z)
    h, w = hd.shape; y, x = 1590, (1080 - w) // 2; r = im[y:y + h, x:x + w]; al = hd[..., None].astype(np.float32) / 255 * .7; im[y:y + h, x:x + w] = (r * (1 - al) + 255 * al).astype(np.uint8); return im
TITLE = 'First Countries to Celebrate New Year 2027 🎆 Marble Music #shorts'
def final(work, out, meta):
    import glassrun_av as A; plan = json.load(open(work + '/plan.json')); A.save(soundtrack(), work + '/audio.wav'); hd = A.handle_img(); miss = [f for f in range(E.NF) if not os.path.exists(f'{work}/e27/{f:04d}.png')]; assert not miss, f'missing {len(miss)}'
    tmp = out + '.part.mp4'; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', work + '/audio.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '28M', '-bufsize', '45M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for f in range(E.NF): p.stdin.write(cv2.cvtColor(frame(work, plan, f, hd), cv2.COLOR_BGR2RGB).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); ok = A.check(work, out); cr = '\n'.join(f"3D model: \"{m['name']}\" by {m['user']} ({m['license']}) {m['url']}" for m in plan['credits'])
    d = f"Who gets 2027 first? One marble hops over 36 flags in the real order in which midnight reaches each country, from Kiribati to Mexico 🎆 Every note is the marble hitting a flag.\n\nWhere are you watching from? 👇 And which country is missing? Write it below and say Happy New Year!\n\nNew marble music every day, subscribe!\n\nMusic: The Blue Danube (Johann Strauss II, 1866, public domain), arranged and performed by the marble.\nTimes are for the city shown, as big countries have several time zones.\nRocks, ships, lanterns, ducks and sky: Poly Haven (CC0). Flags: public domain.\n{cr}\n\n#happynewyear #newyear2027 #countries #flags #marblerun #satisfying #shorts"
    if meta: json.dump(dict(mode='marble', engine='worldclock', fmt='worldclock', song='The Blue Danube', songs=['The Blue Danube'], fams=['eras'], instruments=['piano', 'glass bells', 'marimba'], theme='newyear-countries', title=TITLE, description=d, duration=E.T, sync_ok=ok), open(meta, 'w'), ensure_ascii=False, indent=1)
    return ok
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('--work', required=True); p.add_argument('--secs', type=float, default=560); p.add_argument('--out'); p.add_argument('--meta'); p.add_argument('--frames'); p.add_argument('--res'); p.add_argument('--spp', type=int); p.add_argument('--test', action='store_true'); a = p.parse_args(); W = os.path.abspath(a.work)
    if a.cmd == 'build': E.build(W)
    elif a.cmd == 'render': E.render(W, a.secs, ['e27'], [int(x) for x in a.frames.split(',')] if a.frames else None, [int(x) for x in a.res.split('x')] if a.res else None, a.spp, 'test_' if a.test else '')
    elif a.cmd == 'final': sys.exit(0 if final(W, a.out, a.meta) else 1)
    elif a.cmd == 'sound':
        import glassrun_av as A; A.save(soundtrack(), W + '/audio.wav'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', W + '/audio.wav', '-c:a', 'aac', '-b:a', '256k', W + '/a.m4a']); A.check(W, W + '/a.m4a')
