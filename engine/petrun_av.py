"""PETRUN: sound (piano + marimba + glass, only when the marble hits a head), HUD with flag / country / name of the tune, final file, asset download."""
import os, sys, json, math, subprocess, urllib.request
import numpy as np, cv2
import petrun as E, eras_av as V, glassrun_av as A
SR = V.SR; HERE = E.HERE
FURN = 'sofa_02 ArmChair_01 wooden_bookshelf_worn modern_wooden_cabinet potted_plant_01 potted_plant_02 potted_plant_04 cardboard_box_01 wicker_basket_01 vintage_grandfather_clock_01 fancy_picture_frame_01 hanging_picture_frame_01 Ottoman_01 Television_01 Ukulele_01 vintage_day_bed Rockingchair_01 pachira_aquatica_01 scandinavian_masonry_heater'.split()
def fetch(D):
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'ball-simulator/1.0'}), timeout=90).read(); api = 'https://api.polyhaven.com/files/'
    def save(p, u):
        if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); b = get(u); open(p, 'wb').write(b)
    for n in FURN:
        g = json.loads(get(api + n))['gltf']['1k']['gltf']; save(f'{D}/{n}/{n}.gltf', g['url'])
        for k, v in g['include'].items(): save(f'{D}/{n}/{k}', v['url'])
    for n in ('herringbone_parquet', 'white_plaster_02', 'quatrefoil_jacquard_fabric'):
        g = json.loads(get(api + n))
        for k, s, r in (('Diffuse', 'diff', '2k'), ('nor_gl', 'nor', '2k'), ('Rough', 'rough', '1k')): save(f'{D}/tex/{n}_{s}.jpg', g[k][r]['jpg']['url'])
    print('assets ok')
def soundtrack():
    N = round(E.T * SR); out = np.zeros((N, 2)); wet = np.zeros(N)
    def add(t, y, pan, rev=0.): i = (int(round(t * SR)) + np.arange(len(y))) % N; a = (pan + 1) * np.pi / 4; np.add.at(out[:, 0], i, y * np.cos(a) * 1.3); np.add.at(out[:, 1], i, y * np.sin(a) * 1.3); np.add.at(wet, i, y * rev)
    for j, (u, kd, ms) in enumerate(E.N_):
        t = E.HT[j]; p = -.35 * E.YH[j]; new = u % 8 == 0
        if kd == 'k': m = ms[0]; add(t, V.piano(m, .95), p, .35); add(t, A.marimba(m, .55), p, .2); add(t, A.glass(m + 12, .22), .3, .4)
        elif kd == 'B': lo, hi = ms; add(t, V.piano(lo, 1.), -.15, .3); add(t, V.piano(hi, .75), -.1, .3); add(t, A.marimba(lo, .9), -.1, .2); add(t, A.drum(60, .75, .22), 0)
        else:
            for m in ms: add(t, V.piano(m, .72), p, .35); add(t, A.pluck(m, .30), .2, .3)
            add(t, V.piano(66 if ms[0] == 70 else 65, .4), 0, .3); add(t, A.marimba(ms[1], .4), .2, .2); add(t, A.drum(92, .28, .14), 0)
        if new: add(t, A.glass(ms[0] + 12, .35), .4, .6); add(t, A.boom(.16), 0, .1)
    n = int(1.6 * SR); t = np.arange(n) / SR; F = np.fft.rfftfreq(N, 1 / SR); w = np.zeros((N, 2)); S = np.fft.rfft(wet)
    for c in (0, 1): ir = np.random.default_rng(20 + c).standard_normal(n) * np.exp(-t / .30) * np.minimum(1, t / .012); w[:, c] = np.fft.irfft(S * np.fft.rfft(ir, N) * np.exp(-F / 5200) * (1 - np.exp(-F / 180)), N)
    w *= .30 * np.sqrt((out ** 2).mean() / (w ** 2).mean()); y = out + w; y = np.tanh(1.5 * y / abs(y).max()) / np.tanh(1.5) * .86
    return y * np.minimum(1, (N - np.arange(N)) / (.03 * SR))[:, None] ** 1.5
def sound(work): A.save(soundtrack(), work + '/audio.wav'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', work + '/audio.wav', '-c:a', 'aac', '-b:a', '256k', work + '/a.m4a']); return A.check(work, work + '/a.m4a')
_f = {}
def flag(cc):
    if cc not in _f:
        w, h = 225, 150; im = np.zeros((h, w, 3), np.uint8); W_, R_ = (255, 255, 255), (38, 20, 206)
        if cc == 'hu': im[:50] = (57, 41, 206); im[50:100] = W_; im[100:] = (77, 112, 71)
        elif cc == 'pl': im[:75] = W_; im[75:] = (60, 20, 220)
        elif cc == 'cz': im[:75] = W_; im[75:] = (26, 20, 215); cv2.fillPoly(im, [np.array([[0, 0], [w // 2, h // 2], [0, h]])], (126, 69, 17), cv2.LINE_AA)
        else: q = cv2.imread(f'{HERE}/assets/flags/{cc}.png', cv2.IMREAD_UNCHANGED); q = q if q.ndim == 3 else cv2.cvtColor(q, cv2.COLOR_GRAY2BGR); im = cv2.resize(q[..., :3], (min(270, round(q.shape[1] * h / q.shape[0])), h), interpolation=cv2.INTER_AREA)
        h, w = im.shape[:2]; p = np.zeros((h + 24, w + 24, 4), np.uint8); cv2.rectangle(p, (3, 3), (w + 20, h + 20), (0, 0, 0, 255), -1); cv2.rectangle(p, (7, 7), (w + 16, h + 16), (255, 255, 255, 255), -1); p[12:-12, 12:-12, :3] = im; _f[cc] = (p[..., :3].copy(), p[..., 3].copy())
    return _f[cc]
CAP = [(-1., 1.95, 'ONE SONG, 8 CRAZY NAMES'), (6.3, 10.1, 'WHAT DO YOU CALL THIS SONG?'), (12.3, 14.05, 'WAIT FOR POLAND...'), (14.25, 15.95, 'POLAND... WHY?!')]
def picture(p):
    im = cv2.resize(cv2.imread(p), (1080, 1920), interpolation=cv2.INTER_LANCZOS4); s = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); k = np.clip((s.max(2).astype(np.float32) - 205) / 50, 0, 1)[..., None] * (s.max(2) - s.min(2).astype(np.float32) > 14)[..., None]; b = s * k; gl = .16 * cv2.GaussianBlur(b, (0, 0), 3) + .16 * cv2.GaussianBlur(b, (0, 0), 14); gl = cv2.resize(np.clip(gl, 0, 255).astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_CUBIC)
    im = cv2.addWeighted(im, 1.3, cv2.GaussianBlur(im, (0, 0), 1.5), -.3, 0); im = 255 - cv2.multiply(255 - im, 255 - gl, scale=1 / 255.)
    x = im.astype(np.float32) / 255; x = x + .10 * (x * x * (3 - 2 * x) - x) * 2; h = cv2.cvtColor((np.clip(x, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2HSV); h[..., 1] = cv2.LUT(h[..., 1], np.clip(np.arange(256) * 1.20, 0, 255).astype(np.uint8)); return cv2.cvtColor(h, cv2.COLOR_HSV2BGR)
def hud(im, f, hd):
    t = f / 30; i = 0 if t < E.T0 else E.room_at(t); t0 = E.T0 + i * 2.; n = (t - t0) * 30 if t >= E.T0 else 30; e = math.exp(-max(n, 0) / 2.4); cc, land, name, _, _ = E.ROOMS[i]
    g = cv2.GaussianBlur(im[:620], (0, 0), 3); m = np.clip(1 - np.arange(620) / 620, 0, 1)[:, None, None] * .30; im[:620] = (im[:620] * (1 - m)).astype(np.uint8)
    V.paste(im, flag(cc), 540, 203, 1 + .22 * e); V.paste(im, V.text(land, 74, 8), 540, 352); q = V.text(f'"{name}"', 122, 10, (255, 214, 70)); V.paste(im, q, 540, 468, min(min(1, 930 / q[1].shape[1]) * (1 + .13 * e), 1030 / q[1].shape[1]))
    for j in range(8): x = 540 + (j - 3.5) * 74; on = j <= i; cv2.circle(im, (int(x), 566), 19, (0, 0, 0), -1, cv2.LINE_AA); c = tuple(int(255 * min(1, .25 + v)) for v in E.ROOMS[j][4][::-1]) if on else (96, 92, 88); cv2.circle(im, (int(x), 566), int(14 + (6 * e if j == i else 0)), c, -1, cv2.LINE_AA)
    for a_, b_, s in CAP:
        if a_ <= t <= b_: z = min(1, (t - a_ + .034) / .12, (b_ - t + .034) / .12); w = V.text(s, 78, 9); V.paste(im, w, 540, 1500, min(1, 960 / w[1].shape[1]) * (.9 + .1 * z), z)
    h, w = hd.shape; y, x = 1610, (1080 - w) // 2; r = im[y:y + h, x:x + w]; al = hd[..., None].astype(np.float32) / 255 * .75; im[y:y + h, x:x + w] = (r * (1 - al) + 255 * al).astype(np.uint8); return im
TITLE = 'CAT DANCE Marble Music'
def final(work, out, meta):
    miss = [f for f in range(E.NF) if not os.path.exists(f'{work}/frames/{f:04d}.png')]; assert not miss, f'missing {len(miss)}'; A.save(soundtrack(), work + '/audio.wav'); hd = A.handle_img(); tmp = out + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', work + '/audio.wav', '-vf', 'scale=out_color_matrix=bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-maxrate', '34M', '-bufsize', '50M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for f in range(E.NF): p.stdin.write(hud(picture(f'{work}/frames/{f:04d}.png'), f, hd).tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); ok = A.check(work, out)
    d = "One glass marble hops over a row of fluffy animals and plays the song that every country names after a different animal: Cat Dance in Korea, Dog Waltz in Russia, Pig Waltz in Czechia, Donkey March in Hungary... and Cutlets in Poland. Every note is the marble landing on a head.\n\nDid you recognise the song? What do you call it in your country? Comment below! New marble music every day, subscribe!\n\nMusic: Flea Waltz / Der Flohwalzer / Neko Funjatta (traditional, composer unknown), arranged and performed by the marble.\nNames of the tune: Wikipedia, \"Flohwalzer\".\nAnimals and scene: original. Furniture, plants and textures: Poly Haven (CC0).\n\n#marblerun #marblemusic #satisfying #cat #catdance #nekofunjatta #animals #piano #simulation #shorts"
    if meta: json.dump(dict(mode='marble', engine='petrun', fmt='petrun', song='Flea Waltz (Cat Dance)', songs=['Flea Waltz (Cat Dance)'], fams=['piano'], instruments=['piano', 'marimba', 'glass bells'], theme='one-song-8-animals', title=TITLE, description=d, duration=E.T, sync_ok=ok), open(meta, 'w'), ensure_ascii=False, indent=1)
    return ok
