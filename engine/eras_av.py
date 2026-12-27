"""ERAS: sound that upgrades with the picture, the reveal ring that spreads from the hit, the year counter and the final file."""
import os, sys, json, math, subprocess
import numpy as np, cv2
import eras as E, glassrun_av as A
from PIL import Image, ImageDraw, ImageFont
SR = 48000; HERE = E.HERE; IDS = [e[1] for e in E.ERAS]; X0, Y0, BW, BH, SEG = 150, 512, 780, 22, 12
def sq(m, g, d=.16, duty=.5): t = np.arange(int(SR * .5)) / SR; p = (t * A.hz(m)) % 1; return g * (np.where(p < duty, 1., -1.)) * np.exp(-t / d) * np.minimum(1, t / .001) * .16
def tri(m, g, d=.25): t = np.arange(int(SR * .7)) / SR; p = (t * A.hz(m)) % 1; return g * np.round((4 * abs(p - .5) - 1) * 7) / 7 * np.exp(-t / d) * np.minimum(1, t / .001) * .26
def fm(m, g, r=3.5, i=2.4, d=.5): t = np.arange(int(SR * 1.6)) / SR; f = A.hz(m); return g * .28 * np.sin(2 * np.pi * f * t + i * np.exp(-t / .12) * np.sin(2 * np.pi * f * r * t)) * np.exp(-t / d) * np.minimum(1, t / .001)
def piano(m, g):
    f = A.hz(m); y = 0; t = np.arange(int(SR * 2.4)) / SR
    for k in range(1, 9): fk = f * k * math.sqrt(1 + .0004 * k * k); y = y + (np.sin(2 * np.pi * fk * t) + .7 * np.sin(2 * np.pi * fk * 1.0009 * t)) * (.75 ** k) * np.exp(-t * (1.1 + .55 * k)) * (fk < 16000)
    n = int(.01 * SR); y[:n] += .3 * np.random.default_rng(m).standard_normal(n) * np.exp(-np.arange(n) / (.002 * SR)); return .20 * g * y * np.minimum(1, t / .0012)
def noise_hit(g, d=.05): n = int(.3 * SR); return g * .16 * np.repeat(np.random.default_rng(4).standard_normal(n // 6 + 1), 6)[:n] * np.exp(-np.arange(n) / (d * SR))
def crackle(seed):                                      # firework: the thump, then a soft fading fizz
    return A.boom(.75)
def soundtrack():
    N = round(E.T * SR); out = np.zeros((N, 2)); wet = np.zeros(N)
    def add(t, y, pan, rev=0.): i = (int(round(t * SR)) + np.arange(len(y))) % N; a = (pan + 1) * np.pi / 4; np.add.at(out[:, 0], i, y * np.cos(a) * 1.3); np.add.at(out[:, 1], i, y * np.sin(a) * 1.3); np.add.at(wet, i, y * rev)
    for j, (b, m, d) in enumerate(E.N_):
        t = E.HT[j]; k = 8 if b < E.ERAS[0][0] else max(i for i, e in enumerate(E.ERAS) if e[0] <= b); ch = E.CHORD.get(b); up = any(e[0] == b for e in E.ERAS); s = 1. if b % 4 == 0 else .88
        if k == 0: add(t, sq(m, s, .13), 0)
        elif k == 1: add(t, sq(m, s, .20, .25), .1); add(t, sq(m + 12, .35, .08, .125), -.1); add(t, noise_hit(.7), 0)
        elif k == 2: add(t, fm(m, s), .1, .1); add(t, noise_hit(.5, .03), 0)
        elif k == 3: add(t, A.marimba(m, s), .1, .2); add(t, A.pluck(m, .55), .2, .2)
        elif k == 4: add(t, A.glass(m, s * .9), .1, .3); add(t, A.pluck(m, .6), .2, .2)
        elif k == 5: add(t, piano(m, s), .05, .35); add(t, A.glass(m + 12, .3), .3, .4)
        elif k == 6: add(t, piano(m, s), .05, .5); add(t, A.glass(m, .6), .3, .5); add(t, A.glass(m + 12, .3), .4, .5)
        else:
            add(t, piano(m, s), .05, .6); add(t, piano(m - 12, .6), -.1, .5); add(t, A.glass(m, .75), .35, .6); add(t, A.glass(m + 12, .4), -.35, .7); add(t, A.marimba(m - 12, .5), 0, .3)
        if ch:
            for q, n in enumerate(ch):
                if k == 0: continue
                if k == 1: add(t, tri(n, .8 if q == 0 else .35), -.1)
                elif k == 2: add(t, fm(n, .5 if q else .8, 1., 1.2), -.2, .1)
                elif k <= 4: add(t, A.marimba(n, .85 if q == 0 else .4), -.3, .2)
                else: add(t, piano(n, .9 if q == 0 else .5), -.25, .5); (add(t, piano(n - 12, .5), -.1, .4) if q == 0 and k >= 7 else None)
        if k >= 2: add(t, A.drum(62 if d > 1 or ch else 92, .55 if d > 1 or ch else .22, .24), 0)
        if up and k >= 1: add(t, A.boom(.22 + .05 * k), 0, .1)            # the upgrade lands
        if b in (0, 28, 31): add(t, crackle(j), 0, .35)
    n = int(2.2 * SR); t = np.arange(n) / SR; F = np.fft.rfftfreq(N, 1 / SR); w = np.zeros((N, 2)); S = np.fft.rfft(wet)
    for c in (0, 1): ir = np.random.default_rng(20 + c).standard_normal(n) * np.exp(-t / .5) * np.minimum(1, t / .015); w[:, c] = np.fft.irfft(S * np.fft.rfft(ir, N) * np.exp(-F / 4800) * (1 - np.exp(-F / 180)), N)
    w *= .42 * np.sqrt((out ** 2).mean() / (w ** 2).mean()); y = out + w; y = np.tanh(1.5 * y / abs(y).max()) / np.tanh(1.5) * .84
    return y * np.minimum(1, (N - np.arange(N)) / (.045 * SR))[:, None] ** 1.5
FO = os.path.join(HERE, 'assets', 'fonts', 'Anton-Regular.ttf'); _c = {}
def text(s, size, stroke, col=(255, 255, 255)):
    k = (s, size, stroke, col)
    if k not in _c: f = ImageFont.truetype(FO, size); b = ImageDraw.Draw(Image.new('L', (9, 9))).textbbox((0, 0), s, font=f, stroke_width=stroke); im = Image.new('RGBA', (b[2] - b[0] + 4, b[3] - b[1] + 4)); ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), s, font=f, fill=(*col, 255), stroke_width=stroke, stroke_fill=(0, 0, 0, 255)); a = np.array(im); _c[k] = (a[..., :3][..., ::-1].copy(), a[..., 3].copy())
    return _c[k]
def paste(im, p, cx, cy, sc=1., al=1.):
    rgb, a = p
    if abs(sc - 1) > .004: sz = (max(2, round(a.shape[1] * sc)), max(2, round(a.shape[0] * sc))); rgb = cv2.resize(rgb, sz, interpolation=cv2.INTER_LINEAR); a = cv2.resize(a, sz, interpolation=cv2.INTER_LINEAR)
    h, w = a.shape; x, y = round(cx - w / 2), round(cy - h / 2); x0, y0 = max(0, x), max(0, y); x1, y1 = min(1080, x + w), min(1920, y + h); a = a[y0 - y:y1 - y, x0 - x:x1 - x]; rgb = rgb[y0 - y:y1 - y, x0 - x:x1 - x]; m = cv2.merge([a] * 3).astype(np.float32) / 255 * al; r = im[y0:y1, x0:x1]; im[y0:y1, x0:x1] = (r * (1 - m) + rgb * m).astype(np.uint8)
PIX = dict(e80=1, e85=6, e96=3)
CAP = [(-1., 1.6, '47 YEARS OF GRAPHICS IN 19 SECONDS'), (2.9, 7.0, 'WHICH YEAR DID YOU START GAMING?'), (12.6, 16.6, 'ONE OF THEM NEVER UPGRADES... WHO?'), (17.4, 19.1, 'FOUND THE ONE WHO NEVER UPGRADED?')]
def hud(f):
    """drawn on its own layer so that it can be pixelated together with the 8-bit look"""
    e, prev, n = E.era_at(f); k = IDS.index(e); y, lab = E.ERAS[k][2], E.ERAS[k][3]; t = f / 30; start = n == 99 and t < 2; lay = np.zeros((1920, 1080, 4), np.uint8)
    if start: lab = 'THE GRAPHICS TODAY'
    pop = 1 + .28 * math.exp(-n / 3.2) if n < 30 else 1.; col = {'e80': (90, 255, 120), 'e85': (255, 225, 60)}.get(e, (255, 255, 255)); col = (255, 205, 80) if e == 'e27' else col
    if n < 6 and prev: a = E.ERAS[k - 1][2]; y = round(a + (y - a) * (n + 1) / 6)
    def put(p, cx, cy, s): z = lay[..., :3].copy(); al = lay[..., 3].copy(); rgb, a = p; w_, h_ = max(2, round(a.shape[1] * s)), max(2, round(a.shape[0] * s)); rgb = cv2.resize(rgb, (w_, h_)); a = cv2.resize(a, (w_, h_)); x, y_ = round(cx - w_ / 2), round(cy - h_ / 2); lay[y_:y_ + h_, x:x + w_, :3] = rgb; lay[y_:y_ + h_, x:x + w_, 3] = np.maximum(lay[y_:y_ + h_, x:x + w_, 3], a)
    put(text(str(y), 190, 11, col), 540, 300, pop); put(text(lab, 76, 8), 540, 445, 1 + .12 * math.exp(-n / 4) if n < 30 else 1.)
    fr = 1. if start else (k + min(1, (t - (E.T0 + E.ERAS[k][0] * E.Q)) / ((E.ERAS[k + 1][0] if k < 8 else 29) - E.ERAS[k][0]) / E.Q)) / 9; q = BW / SEG
    for i in range(SEG):
        x = int(X0 + i * q); on = min(1, max(0, fr * SEG - i)); cv2.rectangle(lay, (x, Y0), (int(x + q - 7), Y0 + BH), (0, 0, 0, 255), -1); cv2.rectangle(lay, (x + 3, Y0 + 3), (int(x + q - 10), Y0 + BH - 3), (95, 90, 85, 255), -1); u = i / (SEG - 1); c = (int(80 + 175 * (1 - u) ** 2), int(255 - 165 * u), 255)
        if on > .02: cv2.rectangle(lay, (x + 3, Y0 + 3), (int(x + 3 + (q - 13) * on), Y0 + BH - 3), (*c, 255), -1)
    p = PIX.get(e, 1)
    if p > 1: lay = cv2.resize(cv2.resize(lay, (1080 // p, 1920 // p), interpolation=cv2.INTER_AREA), (1080, 1920), interpolation=cv2.INTER_NEAREST)
    return lay
def era_img(work, e, f):
    im = cv2.imread(f'{work}/{e}/{f:04d}.png')
    if e == 'e85': yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]; d = np.array([[-.5, .25], [.5, -.25]])[yy % 2, xx % 2][..., None]; lv = np.array([4, 6, 5]); im = (np.clip(np.round(im / 255 * lv + d * .35) / lv, 0, 1) * 255).astype(np.uint8); return cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_NEAREST)
    if e == 'e96': yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]; b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[yy % 4, xx % 4][..., None] / 16. - .47; im = np.clip((np.round(im / 255 * 24 + b) / 24), 0, 1); return cv2.resize((im * 255).astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_NEAREST)
    im = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_LINEAR if e in ('e01', 'e05') else cv2.INTER_LANCZOS4)
    if e in ('e80', 'e10', 'e15', 'e20', 'e27'):
        g = dict(e80=1.6, e10=.35, e15=.45, e20=.6, e27=1.)[e]; s = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); m = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32); sat = s.max(2).astype(np.float32); kk = np.clip(((sat if e in ('e80', 'e27') else m) - (60 if e == 'e80' else 178)) / 80, 0, 1)[..., None]; b = s.astype(np.float32) * kk; gl = (.34 * cv2.GaussianBlur(b, (0, 0), 2.4) + .30 * cv2.GaussianBlur(b, (0, 0), 8) + .16 * cv2.GaussianBlur(b, (0, 0), 24)) * g; gl = cv2.resize(np.clip(gl, 0, 255).astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_CUBIC)
        if e != 'e80': im = cv2.addWeighted(im, 1.3, cv2.GaussianBlur(im, (0, 0), 1.5), -.3, 0)
        im = 255 - cv2.multiply(255 - im, 255 - gl, scale=1 / 255.)
    if e in ('e20', 'e27'):                                # colour grade
        h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); h[..., 1] = cv2.LUT(h[..., 1], np.clip(np.arange(256) * (1.12 if e == 'e20' else 1.22), 0, 255).astype(np.uint8)); im = cv2.cvtColor(h, cv2.COLOR_HSV2BGR)
    return im
def frame(work, plan, f, hd):
    e, p, n = E.era_at(f); im = era_img(work, e, f); lay = hud(f)
    if p:
        old = era_img(work, p, f); cx, cy = plan['scr'][f]; r = 2250 * ((n + 1) / E.WIPE) ** 1.7; m = np.zeros((1920, 1080), np.uint8); cv2.circle(m, (int(cx), int(cy)), int(r), 255, -1); im[m == 0] = old[m == 0]; g = np.zeros((480, 270), np.uint8); cv2.circle(g, (int(cx / 4), int(cy / 4)), int(r / 4), 255, 9); g = cv2.GaussianBlur(g, (0, 0), 4); g = cv2.merge([cv2.resize(g, (1080, 1920))] * 3); im = cv2.add(im, g)
    a = cv2.merge([lay[..., 3]] * 3); im = cv2.add(cv2.multiply(im, 255 - a, scale=1 / 255.), cv2.multiply(lay[..., :3], a, scale=1 / 255.)); t = f / 30
    for a_, b_, s in CAP:
        if a_ <= t <= b_: q = min(1, (t - a_ + .034) / .12, (b_ - t + .034) / .12); w = text(s, 60, 8); paste(im, w, 540, 1490, min(1, 980 / w[1].shape[1]) * (.9 + .1 * q), q)
    h, w = hd.shape; y, x = 1590, (1080 - w) // 2; r = im[y:y + h, x:x + w]; al = hd[..., None].astype(np.float32) / 255 * .7; im[y:y + h, x:x + w] = (r * (1 - al) + 255 * al).astype(np.uint8); return im
def gate(work, video): return A.check(work, video)
TITLE = 'Evolution of Graphics (1980-2027) 🎮 Marble Music #shorts'
def final(work, out, meta):
    plan = json.load(open(work + '/plan.json')); A.save(soundtrack(), work + '/audio.wav'); hd = A.handle_img(); J = E.jobs(); miss = [(e, f) for e in J for f in J[e] if not os.path.exists(f'{work}/{e}/{f:04d}.png')]; assert not miss, f'missing {len(miss)} {miss[:4]}'
    tmp = out + '.part.mp4'; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', work + '/audio.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '28M', '-bufsize', '45M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for f in range(E.NF): p.stdin.write(cv2.cvtColor(frame(work, plan, f, hd), cv2.COLOR_BGR2RGB).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); ok = gate(work, out)
    cr = '\n'.join(f"3D model: \"{m['name']}\" by {m['user']} ({m['license']}) {m['url']}" for m in plan['credits'])
    d = f"One marble hops through 47 years of graphics, from 1980 vector lines to 2027 🎆 Every note is the marble hitting a key, and the sound upgrades too.\n\nWhich year did YOU start gaming? 👇 And one character never upgrades... did you find who? 👀\n\nNew marble music every day, subscribe!\n\nMusic: Auld Lang Syne (traditional, public domain), arranged and performed by the marble. Original scene; the years are approximate.\nRocks, ships, lanterns, ducks and skies: Poly Haven (CC0)\n{cr}\n\n#marblerun #gaming #evolution #newyear #satisfying #shorts"
    if meta: json.dump(dict(mode='marble', engine='eras', fmt='upgrade', song='Auld Lang Syne', songs=['Auld Lang Syne'], fams=['eras'], instruments=['8-bit', 'FM', 'marimba', 'piano', 'glass bells'], theme='graphics-1980-2027', title=TITLE, description=d, duration=E.T, sync_ok=ok), open(meta, 'w'), ensure_ascii=False, indent=1)
    return ok
if __name__ == '__main__':      # soundtrack only: python3 eras_av.py WORK
    W = sys.argv[1]; A.save(soundtrack(), W + '/audio.wav'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', W + '/audio.wav', '-c:a', 'aac', '-b:a', '256k', W + '/a.m4a']); A.check(W, W + '/a.m4a')
