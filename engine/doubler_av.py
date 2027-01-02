"""DOUBLER: sound (every note is a hit, the marble's voice grows from a tiny glass bead to a deep bell), HUD with the real size, loop (the universe shrinks into the marble), final file."""
import os, sys, json, math, subprocess, urllib.request
import numpy as np, cv2
import doubler as E, eras_av as V, glassrun_av as A
SR = V.SR; HERE = E.HERE
MODELS = 'croissant food_lychee_01 football garden_gnome fire_hydrant island_tree_02 moon_rock_01 moon_rock_03 moon_rock_05 flower_gazania fern_02'.split(); TEX = 'brown_mud_leaves_01 forrest_ground_01 leafy_grass aerial_grass_rock aerial_rocks_02 rock_face snow_02'.split()
PLAN = '2k_earth_daymap 2k_earth_clouds 2k_moon 2k_mars 2k_jupiter 2k_saturn 2k_neptune 2k_ceres_fictional 8k_stars_milky_way'.split()
def fetch(D):
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'ball-simulator/1.0'}), timeout=120).read(); api = 'https://api.polyhaven.com/files/'; sss = 'https://www.solarsystemscope.com/textures/download/'
    def save(p, u):
        if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); b = get(u); open(p, 'wb').write(b)
    for n in MODELS:
        g = json.loads(get(api + n))['gltf']['1k']['gltf']; save(f'{D}/{n}/{n}.gltf', g['url'])
        for k, v in g['include'].items(): save(f'{D}/{n}/{k}', v['url'])
    for n in TEX:
        g = json.loads(get(api + n))
        for k, s in (('Diffuse', 'diff'), ('nor_gl', 'nor')): save(f'{D}/tex/{n}_{s}.jpg', g[k]['2k']['jpg']['url'])
    for n in PLAN: save(f'{D}/sss/{n}.jpg', sss + n + '.jpg')
    save(f'{D}/sss/2k_saturn_ring_alpha.png', sss + '2k_saturn_ring_alpha.png'); print('assets ok')
CH = {0: 'C', 2: 'C', 4: 'F', 6: 'C', 8: 'F', 10: 'C', 12: 'G', 14: 'C', 16: 'C', 18: 'F', 20: 'C', 22: 'G', 24: 'C', 26: 'F', 28: 'C', 30: 'G', 32: 'C', 34: 'C', 36: 'F', 38: 'C', 40: 'F', 42: 'C', 44: 'G', 46: 'C'}; TRI = dict(C=(48, 55, 64), F=(41, 57, 65), G=(43, 55, 62))
def soundtrack():
    N = round(E.T * SR); out = np.zeros((N, 2)); wet = np.zeros(N)
    def add(t, y, pan, rev=0.): i = (int(round(t * SR)) + np.arange(len(y))) % N; a = (pan + 1) * np.pi / 4; np.add.at(out[:, 0], i, y * np.cos(a) * 1.3); np.add.at(out[:, 1], i, y * np.sin(a) * 1.3); np.add.at(wet, i, y * rev)
    for j, (b, m, d) in enumerate(E.N_):
        t = E.HT[j]; g = j / 41; s = 1. if b % 4 == 0 else .9; sp = max(0, (j - 20) / 21)
        add(t, V.piano(m, s * (.45 + .55 * min(1, 2.2 * g))), .05, .3 + .5 * sp); add(t, A.glass(m, .75 - .25 * g), .15, .3 + .4 * sp); add(t, A.glass(m + 12, .30), .35, .4 + .4 * sp); add(t, A.marimba(m - 12, .25 + .5 * g), -.1, .2)
        if b in CH:
            for q, n in enumerate(TRI[CH[b]]): add(t, V.piano(n, (.8 if q == 0 else .42) * (.55 + .5 * g)), -.25 + .15 * q, .35 + .4 * sp)
            if g > .3: add(t, V.piano(TRI[CH[b]][0] - 12, .55 * g), -.1, .3)
        add(t, A.drum(84 - 34 * g, .22 + .62 * g, .16 + .14 * g), 0, .1)
        if j in (20, 30, 37, 41): add(t, A.boom(.34), 0, .3)
    n = int(2.4 * SR); t = np.arange(n) / SR; F = np.fft.rfftfreq(N, 1 / SR); w = np.zeros((N, 2)); S = np.fft.rfft(wet)
    for c in (0, 1): ir = np.random.default_rng(20 + c).standard_normal(n) * np.exp(-t / .55) * np.minimum(1, t / .015); w[:, c] = np.fft.irfft(S * np.fft.rfft(ir, N) * np.exp(-F / 4800) * (1 - np.exp(-F / 180)), N)
    w *= .42 * np.sqrt((out ** 2).mean() / (w ** 2).mean()); y = out + w; y = np.tanh(1.5 * y / abs(y).max()) / np.tanh(1.5) * .86
    return y * np.minimum(1, (N - np.arange(N)) / (.03 * SR))[:, None] ** 1.5
def sound(work): A.save(soundtrack(), work + '/audio.wav'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', work + '/audio.wav', '-c:a', 'aac', '-b:a', '256k', work + '/a.m4a']); return A.check(work, work + '/a.m4a')
def size(k):
    """2^k cm in words"""
    c = 2. ** k
    if c < 100: return f'{c:.0f} cm'
    m = c / 100
    if m < 1000: return f'{m:.1f} m' if m < 10 else f'{m:.0f} m'
    km = m / 1000
    if km < 1e6: return f'{km:.1f} km' if km < 10 else f'{km:,.0f} km'
    return f'{km / 1e6:.1f} MILLION km'
CAP = [(E.HT[14], E.HT[20] - .05, 'WHICH HIT BEATS THE SUN?'), (E.HT[30], E.HT[32], 'BIGGER THAN EARTH!'), (E.HT[37], E.HT[39], 'BIGGER THAN THE SUN!'), (E.HT[40], E.T - .55, 'WHAT COMES NEXT?')]
def picture(p, glow=0.):
    im = cv2.resize(cv2.imread(p), (1080, 1920), interpolation=cv2.INTER_LANCZOS4); s = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); k = np.clip((s.max(2).astype(np.float32) - 190) / 60, 0, 1)[..., None] * (s.max(2) - s.min(2).astype(np.float32) > 14)[..., None]; b = s * k
    gl = (.14 + .16 * glow) * cv2.GaussianBlur(b, (0, 0), 3) + (.12 + .5 * glow) * cv2.GaussianBlur(b, (0, 0), 13) + .55 * glow * cv2.GaussianBlur(b, (0, 0), 34); gl = cv2.resize(np.clip(gl, 0, 255).astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_CUBIC)
    im = cv2.addWeighted(im, 1.3, cv2.GaussianBlur(im, (0, 0), 1.5), -.3, 0); im = 255 - cv2.multiply(255 - im, 255 - gl, scale=1 / 255.); x = im.astype(np.float32) / 255; x = x * 1.10; x = np.clip(x, 0, 1); x = x + .10 * (x * x * (3 - 2 * x) - x) * 2
    h = cv2.cvtColor((np.clip(x, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2HSV); h[..., 1] = cv2.LUT(h[..., 1], np.clip(np.arange(256) * 1.16, 0, 255).astype(np.uint8)); return cv2.cvtColor(h, cv2.COLOR_HSV2BGR)
IR = 15                                                                                                  # last frames: the universe shrinks into the marble of frame 0
def shot(work, f):
    fr = lambda q: f'{work}/frames/{E.name(q)}'; t = f / 30; im = picture(fr(f), E.ss((t - 15.3) / 1.2)); q = f - (E.NF - IR)
    if q < 0: return im
    day = picture(fr(f - E.NF)); scr = json.load(open(work + '/plan.json'))['scr'] if not hasattr(shot, 's') else shot.s; shot.s = scr; cx, cy, r1 = scr[str(f - E.NF)]; u = (q + 1) / IR; e = u * u * (3 - 2 * u); R0 = 1330.; r = math.exp(math.log(R0) * (1 - e) + math.log(r1) * e); X = 540 + (cx - 540) * e; Y = 960 + (cy - 960) * e; k = r / 1101.
    M_ = np.float32([[k, 0, X - 540 * k], [0, k, Y - 960 * k]]); sm = cv2.warpAffine(im, M_, (1080, 1920), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(6, 3, 2)); yy, xx = np.mgrid[0:1920, 0:1080].astype(np.float32); d = np.sqrt((xx - X) ** 2 + (yy - Y) ** 2); a = np.clip(r - d + .5, 0, 1); rim = np.exp(-((d - r * .955) / (r * .035 + 1)) ** 2) * (d < r) * .75; hl = np.exp(-(((xx - X + .42 * r) / (.20 * r)) ** 2 + ((yy - Y + .55 * r) / (.11 * r)) ** 2)) * .6
    sh = sm.astype(np.float32); sh = sh + (255 - sh) * np.clip(rim + hl, 0, 1)[..., None]; a = a * (1 - E.ss((u - .72) / .28)); return (day * (1 - a[..., None]) + sh * a[..., None]).astype(np.uint8)
def hud(im, f, hd):
    t = f / 30; i = E.cur(t); n = (t - E.HT[i]) * 30 if i >= 0 else 30; e = math.exp(-max(n, 0) / 2.4); g = cv2.GaussianBlur(im[:600], (0, 0), 3); m = np.clip(1 - np.arange(600) / 600, 0, 1)[:, None, None] * .34; im[:600] = (im[:600] * (1 - m)).astype(np.uint8); sun = i >= 37
    V.paste(im, V.text('DOUBLES WITH EVERY HIT', 62, 7), 540, 214); back = f >= E.NF - 7; i = -1 if back else i; sun = sun and not back; q = V.text(size(i + 1), 168, 13, (255, 214, 70) if not sun else (255, 150, 60)); V.paste(im, q, 540, 336, min(min(1, 960 / q[1].shape[1]) * (1 + .16 * e), 1050 / q[1].shape[1]))
    x0, x1, y = 130, 950, 458; cv2.rectangle(im, (x0 - 5, y - 15), (x1 + 5, y + 15), (0, 0, 0), -1); p = (i + 1) / 42; cv2.rectangle(im, (x0, y - 10), (x1, y + 10), (80, 74, 70), -1); cv2.rectangle(im, (x0, y - 10), (int(x0 + (x1 - x0) * p), y + 10), (60, 200, 255), -1)
    for k, c in ((7, (255, 255, 255)), (30, (255, 150, 60)), (37, (40, 190, 255))): xx = int(x0 + (x1 - x0) * (k + .5) / 42); cv2.circle(im, (xx, y), 21, (0, 0, 0), -1, cv2.LINE_AA); cv2.circle(im, (xx, y), 16, c if i >= k else (110, 104, 98), -1, cv2.LINE_AA)
    for k, s in ((7, 'YOU'), (30, 'EARTH'), (37, 'SUN')): V.paste(im, V.text(s, 36, 5), int(x0 + (x1 - x0) * (k + .5) / 42), y + 46)
    nx = E.HT[i + 1] if i < 41 else 99; j = i + 1 if t > nx - .21 else i; lit = j == i and i >= 0 and t - E.HT[i] < 1. and f < E.NF - IR
    if 0 <= j < 42 and (j > i or lit): o = E.OBJ[j]; w = V.text(o[1], 86, 9); V.paste(im, w, 540, 1478, min(1, 940 / w[1].shape[1]) * (1 + (.12 * e if j == i else 0))); V.paste(im, V.text(o[2], 60, 7, (150, 225, 255)), 540, 1562)
    for a_, b_, s in CAP:
        if a_ <= t <= b_: z = min(1, (t - a_ + .034) / .12, (b_ - t + .034) / .12); w = V.text(s, 74, 9, (255, 255, 255)); V.paste(im, w, 540, 590, min(1, 960 / w[1].shape[1]) * (.9 + .1 * z), z)
    h, w = hd.shape; y, x = 1610, (1080 - w) // 2; r = im[y:y + h, x:x + w]; al = hd[..., None].astype(np.float32) / 255 * .75; im[y:y + h, x:x + w] = (r * (1 - al) + 255 * al).astype(np.uint8); return im
TITLE = 'TWINKLE TWINKLE LITTLE STAR Marble Music'
def final(work, out, meta):
    miss = [f for f in range(-E.PRE, E.NF) if not os.path.exists(f'{work}/frames/{E.name(f)}')]; assert not miss, f'missing {len(miss)}'; A.save(soundtrack(), work + '/audio.wav'); hd = A.handle_img(); tmp = out + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', work + '/audio.wav', '-vf', 'scale=out_color_matrix=bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-maxrate', '32M', '-bufsize', '48M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for f in range(E.NF): p.stdin.write(hud(shot(work, f), f, hd).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); ok = A.check(work, out); cr = json.load(open(work + '/plan.json'))['credits']
    d = "One glass marble doubles its size with every hit and plays Twinkle Twinkle Little Star. It starts at 1 cm beside a die, passes you, the Eiffel Tower, Mount Everest and the Moon... and 42 hits later it is bigger than a giant star. Every note is the marble landing on something, and all sizes are real (rounded).\n\nDid you recognise the song? Which hit made it bigger than the Sun? Comment below! New marble music every day, subscribe!\n\nLook up tonight: the Quadrantid meteor shower peaks on the night of 3-4 January 2027.\n\nMusic: Twinkle Twinkle Little Star (Ah! vous dirai-je, maman, traditional, 1761), arranged and performed by the marble.\nPlanet and sky textures: Solar System Scope (CC BY 4.0, solarsystemscope.com/textures), some recoloured. Small models and ground textures: Poly Haven (CC0).\n3D models (CC BY 4.0, Sketchfab): " + '; '.join(f"{m['name']} by {m['user']}" for m in cr) + ".\n\n#marblerun #marblemusic #satisfying #sizecomparison #space #planets #stars #quadrantids #twinkletwinklelittlestar #simulation #shorts"
    if meta: json.dump(dict(mode='marble', engine='doubler', fmt='doubler', song='Twinkle Twinkle Little Star', songs=['Twinkle Twinkle Little Star'], fams=['glass bells', 'piano', 'marimba'], instruments=['glass bells', 'piano', 'marimba'], theme='size-comparison-space', title=TITLE, description=d, duration=E.T, sync_ok=ok), open(meta, 'w'), ensure_ascii=False, indent=1)
    return ok
