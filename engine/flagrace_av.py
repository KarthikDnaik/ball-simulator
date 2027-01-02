"""FLAGRACE: sound (every note of the Can-Can is the whole pack landing, splashes sit on the beat after a fall), live ranking, captions and final file."""
import os, sys, json, math, subprocess
import numpy as np, cv2
import flagrace as E, eras_av as V, glassrun_av as A
SR = V.SR; HERE = E.HERE
BAR = ['C', 'G', 'C', 'C', 'G', 'G', 'C', 'G'] * 2 + ['C', 'G', 'C', 'C', 'G', 'G', 'C', 'C']; TRI = dict(C=(48, 55, 60, 64), G=(43, 55, 59, 65))
def splash(g=1.):
    n = int(1.1 * SR); t = np.arange(n) / SR; x = np.fft.rfft(np.random.default_rng(5).standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); x = np.fft.irfft(x * np.exp(-((np.log(f + 60) - math.log(1300)) / .9) ** 2), n); x /= abs(x).max(); return .55 * g * x * np.exp(-t / .20) * np.minimum(1, t / .002) + .22 * g * np.sin(2 * np.pi * np.cumsum(70 + 120 * np.exp(-t / .05)) / SR) * np.exp(-t / .14) * np.minimum(1, t / .002)
def soundtrack():
    N = round(E.T * SR); out = np.zeros((N, 2)); wet = np.zeros(N); c = E.C()
    def add(t, y, pan, rev=0.): i = (int(round(t * SR)) + np.arange(len(y))) % N; a = (pan + 1) * np.pi / 4; np.add.at(out[:, 0], i, y * np.cos(a) * 1.3); np.add.at(out[:, 1], i, y * np.sin(a) * 1.3); np.add.at(wet, i, y * rev)
    for j, (b, m, d) in enumerate(E.N_):
        t = E.HT[j]; w = int(b // 16); s = 1. if b % 2 == 0 else .88 if b % 1 == 0 else .78; full = w / 2; ch = TRI[BAR[int(b // 2)]]
        add(t, V.piano(m, s), .05, .4); add(t, A.marimba(m, .55 * s), .2, .25); add(t, A.glass(m, (.35 + .25 * full) * s), .3, .4)
        if w: add(t, V.piano(m + 12, .35 * s), -.1, .4); add(t, A.glass(m + 12, .22 * w * s), -.3, .5)
        if b % 1 == 0:
            on = b % 2 == 0
            if on: add(t, V.piano(ch[0], .95), -.25, .35); add(t, V.piano(ch[0] - 12, .6), -.2, .3)
            for q in ch[1:]: add(t, V.piano(q, .26 if on else .42), -.3, .35)
            add(t, A.drum(62 if on else 96, .62 if on else .34, .22), 0, .08)
        else: add(t, A.drum(120, .14, .10), 0)
        if b in E.OUT: add(t, A.boom(.30), 0, .25)
        if b in E.SPL: add(t, splash(1.15), 0, .25)
        if b in (0, E.FIN): add(t, A.boom(.42), 0, .3)
    n = int(2.2 * SR); t = np.arange(n) / SR; F = np.fft.rfftfreq(N, 1 / SR); w = np.zeros((N, 2)); S = np.fft.rfft(wet)
    for k in (0, 1): ir = np.random.default_rng(20 + k).standard_normal(n) * np.exp(-t / .38) * np.minimum(1, t / .015); w[:, k] = np.fft.irfft(S * np.fft.rfft(ir, N) * np.exp(-F / 4800) * (1 - np.exp(-F / 180)), N)
    w *= .34 * np.sqrt((out ** 2).mean() / (w ** 2).mean()); y = out + w; y = np.tanh(1.6 * y / abs(y).max()) / np.tanh(1.6) * .86
    return y * np.minimum(1, (N - np.arange(N)) / (.02 * SR))[:, None] ** 1.5
def sound(work): A.save(soundtrack(), work + '/audio.wav'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', work + '/audio.wav', '-c:a', 'aac', '-b:a', '256k', work + '/a.m4a']); return A.check(work, work + '/a.m4a')
def picture(p):
    im = cv2.resize(cv2.imread(p), (1080, 1920), interpolation=cv2.INTER_LANCZOS4); s = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); k = np.clip((s.max(2).astype(np.float32) - 215) / 40, 0, 1)[..., None]; b = s * k; gl = .16 * cv2.GaussianBlur(b, (0, 0), 3) + .12 * cv2.GaussianBlur(b, (0, 0), 12); gl = cv2.resize(np.clip(gl, 0, 255).astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_CUBIC)
    im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.5), -.35, 0); im = 255 - cv2.multiply(255 - im, 255 - gl, scale=1 / 255.); x = np.arange(256) / 255.; x = np.clip(x + .32 * (x * x * (3 - 2 * x) - x), 0, 1); im = cv2.LUT(im, (x * 255).astype(np.uint8)); h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); u = np.arange(256) / 255.; h[..., 1] = cv2.LUT(h[..., 1], (255 * np.clip(u * (1.42 - .36 * u), 0, 1)).astype(np.uint8)); return cv2.cvtColor(h, cv2.COLOR_HSV2BGR)
_r = {}
def ranks():
    """smoothed place of every flag in the row, for every frame (periodic)"""
    if not _r:
        c = E.C(); R_ = np.zeros((E.NF * 2, E.NM)); prev = list(range(E.NM))
        for f in range(E.NF * 2):
            t = (f % E.NF) / 30; u = t if t >= E.T0 - 1e-6 else t + E.T; k = max(q for q in range(E.M) if E.HT[q] <= u + 1e-6); al = E.alive(c, k)
            if u > E.T + E.T0 - .9 or k == 0: o = list(range(E.NM))
            else: o = sorted(al, key=lambda i: (-c['d'][i, k], i != c['ld'][k], prev.index(i))) + [g for g in reversed(c['gone']) if g not in al]
            prev = o; tg = np.array([o.index(i) for i in range(E.NM)], float); R_[f] = tg if f == 0 else R_[f - 1] + (tg - R_[f - 1]) * .30
        _r['R'] = R_[E.NF:]
    return _r['R']
def chip(i, out=False):
    k = ('c', i, out)
    if k not in _r:
        im = cv2.imread(f'{HERE}/assets/flags/{E.FL[i][0]}.png', cv2.IMREAD_UNCHANGED); im = im[..., :3] if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2BGR); im = cv2.resize(im, (132, 88), interpolation=cv2.INTER_AREA); p = np.zeros((104, 148, 4), np.uint8); cv2.rectangle(p, (0, 0), (147, 103), (0, 0, 0, 255), -1); cv2.rectangle(p, (4, 4), (143, 99), (255, 255, 255, 255), -1)
        if out: im = (cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) * .45).astype(np.uint8); cv2.line(im, (30, 10), (102, 78), (50, 50, 255), 11, cv2.LINE_AA); cv2.line(im, (102, 10), (30, 78), (50, 50, 255), 11, cv2.LINE_AA)
        p[8:96, 8:140, :3] = im; _r[k] = (p[..., :3].copy(), p[..., 3].copy())
    return _r[k]
def hud(im, f, hd):
    t = f / 30; c = E.C(); u = t if t >= E.T0 - 1e-6 else t + E.T; g = np.clip(1 - np.arange(520) / 520, 0, 1)[:, None, None] * .30; im[:520] = (im[:520] * (1 - g)).astype(np.uint8); pulse = lambda b: math.exp(-max(0, u - E.T0 - b * E.Q) / .10) if u >= E.T0 + b * E.Q - 1e-6 else 0.
    won = E.T0 + E.FIN * E.Q <= u + 1e-6 and u < E.T + E.T0 - 1.5; w = V.text('WHICH FLAG WINS?', 128, 11, (255, 255, 255)); k = min(1, 960 / w[1].shape[1])
    if won: nm = E.FL[c['win']][1]; w = V.text(f'{nm} WINS!', 150, 13, (255, 210, 60)); k = min(1, 980 / w[1].shape[1]); V.paste(im, w, 540, 250, k * (1 + .22 * pulse(E.FIN)))
    else: V.paste(im, w, 540, 250, k * (1 + .07 * pulse(0)))
    R_ = ranks()[f]; n_out = sum(E.T0 + b * E.Q <= u + 1e-6 for b in E.OUT) if u < E.T + E.T0 - .9 else 0; gone = c['gone'][:n_out]
    for i in sorted(range(E.NM), key=lambda i: -R_[i]): x = 540 + (R_[i] - (E.NM - 1) / 2) * 160; pu = pulse(E.OUT[c['gone'].index(i)]) if i in gone else 0; V.paste(im, chip(i, i in gone), x, 410, 1.06 * (1 + .35 * pu) if not (R_[i] < .5 and i not in gone) else 1.13)
    for j in range(E.NM): V.paste(im, V.text(str(j + 1), 44, 6, (255, 214, 70) if j == 0 else (255, 255, 255)), 540 + (j - (E.NM - 1) / 2) * 160, 496)
    for j, b in enumerate(E.OUT):
        s = u - E.T0 - b * E.Q
        if 0 <= s + 1e-6 < 1.15: z = min(1, (1.15 - s) / .12); w = V.text(f'{E.FL[c["gone"][j]][1]} OUT!', 132, 13, (255, 70, 60)); V.paste(im, w, 540, 640, min(1, 960 / w[1].shape[1]) * (1 + .35 * math.exp(-s / .07)) * (.9 + .1 * z), z)
    for a_, b_, s in CAP:
        if a_ <= u <= b_: z = min(1, (u - a_ + .034) / .12, (b_ - u + .034) / .12); w = V.text(s, 82, 9); V.paste(im, w, 540, 1490, min(1, 960 / w[1].shape[1]) * (.9 + .1 * z), z)
    h, w = hd.shape; y, x = 1610, (1080 - w) // 2; r = im[y:y + h, x:x + w]; al = hd[..., None].astype(np.float32) / 255 * .8; im[y:y + h, x:x + w] = (r * (1 - al) + 255 * al).astype(np.uint8); return im
CAP = [(E.T - .15, E.T + E.T0 + 1, 'PICK ONE NOW!'), (0., 2.9, 'PICK ONE NOW!'), (E.T0 + 22.5 * E.Q, E.T0 + 27.5 * E.Q, 'IS YOUR FLAG STILL IN?'), (E.T0 + 41.5 * E.Q, E.T - 1.2, 'DID YOU PICK IT?'), (E.T - 1.1, E.T - .2, 'NEXT RACE!')]
TITLE = 'CAN CAN Marble Music'
def final(work, out, meta):
    miss = [f for f in range(E.NF) if not os.path.exists(f'{work}/frames/{f:04d}.png')]; assert not miss, f'missing {len(miss)}'; A.save(soundtrack(), work + '/audio.wav'); hd = A.handle_img(); tmp = out + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', work + '/audio.wav', '-vf', 'scale=out_color_matrix=bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '30M', '-bufsize', '45M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for f in range(E.NF): p.stdin.write(hud(picture(f'{work}/frames/{f:04d}.png'), f, hd).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); ok = A.check(work, out); cr = json.load(open(work + '/plan.json'))['credits']
    d = "Six marbles painted as country flags race along a rainbow piano over the sea and play the Can-Can. Every note is the marbles landing on the keys, and every few bars the key under the last one drops away.\n\nDid you recognise the song? Which flag did you pick, and which country should race next? Comment below! New marble music every day, subscribe!\n\nThe race is an animation made for fun: USA, India, Brazil, Japan, UK, France. Can you find your own flag beside the track?\n\nMusic: Can-Can (Galop infernal from Orpheus in the Underworld, Jacques Offenbach, 1858, public domain), arranged and performed by the marbles.\nSky: Poly Haven (CC0). Flags: public domain.\n3D models (CC BY 4.0, Sketchfab): " + '; '.join(f"{m['name']} by {m['user']}" for m in cr) + ".\n\n#marblerun #marblemusic #satisfying #marblerace #countries #flags #cancan #simulation #shorts"
    if meta: json.dump(dict(mode='marble', engine='flagrace', fmt='flagrace', song='Can-Can', songs=['Can-Can'], fams=['piano', 'marimba', 'glass bells'], instruments=['piano', 'marimba', 'glass bells'], theme='six-country-flags', title=TITLE, description=d, duration=E.T, sync_ok=ok), open(meta, 'w'), ensure_ascii=False, indent=1)
    return ok
