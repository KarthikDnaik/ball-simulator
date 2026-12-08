#!/usr/bin/env python3
"""Mosaic fill: balls multiply inside an emoji-shaped neon outline until it is packed,
then a colour wave sweeps bottom->top and turns every ball into a pixel of the emoji picture.
Format modelled on the top-performing "Multiplying balls inside a <emoji> (Wait for the mosaic wave!)" Shorts.

usage: python3 mosaic.py --seed N --out v.mp4 --meta v.json [--emoji 1f34e] [--title-idx K]
~13-15 s, 1080x1920 @30 fps, loops back to its first frame.
"""
import os, sys, json, math, wave, argparse, subprocess, colorsys
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from PIL import Image, ImageFilter
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 1080, 1920, 30, 44100
BOX = 900                 # emoji drawn into a BOX x BOX square
CX, CY = W // 2, 1010     # its centre
R = 12.0                  # ball radius
G = 2200.0
SUB = 4

def AA(**k): return skia.Paint(AntiAlias=True, **k)
def C(rgb, a=255): return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(max(0, min(255, a))))
def ease_io(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def hsv(h, s=0.8, v=1.0):
    r, g, b = colorsys.hsv_to_rgb((h % 360) / 360, s, v); return (r * 255, g * 255, b * 255)

def font(name):
    for p in [f'/usr/share/fonts/truetype/google-fonts/ofl/anton/{name}.ttf', f'/usr/share/fonts/opentype/inter/{name}.otf']:
        if os.path.exists(p): return skia.Typeface.MakeFromFile(p)
    return skia.Typeface('Arial', skia.FontStyle.Bold())
ANTON, INTERB = font('Anton-Regular'), font('Inter-Black')
def text_c(c, s, x, y, tf, size, color, scale=1.0, maxw=None):
    f = skia.Font(tf, size); w = f.measureText(s)
    if maxw and w * scale > maxw: scale = maxw / w
    c.save(); c.translate(x, y); c.scale(scale, scale); c.drawString(s, -w / 2, 0, f, AA(Color=color)); c.restore()

# emojis that make clean, recognisable silhouettes (codepoint, name for titles)
EMOJIS = [('1f431', 'cat'), ('1f436', 'dog'), ('1f43c', 'panda'), ('1f438', 'frog'), ('1f437', 'pig'),
          ('1f42f', 'tiger'), ('1f98a', 'fox'), ('1f428', 'koala'), ('1f43b', 'bear'),
          ('1f42d', 'mouse'), ('1f439', 'hamster'), ('1f412', 'monkey'), ('1f427', 'penguin'),
          ('1f600', 'smiley'), ('1f602', 'laughing face'), ('1f60e', 'cool face'), ('1f480', 'skull'),
          ('1f47d', 'alien'), ('1f916', 'robot'), ('1f47b', 'ghost'), ('1f30d', 'earth'), ('1f349', 'watermelon'),
          ('1f383', 'pumpkin'), ('1f385', 'santa'), ('1f425', 'chick')]

def emoji_char(cp): return ''.join(chr(int(x, 16)) for x in cp.split('-'))

TITLES = [
    "Multiplying balls inside a {e} (Wait for the mosaic wave!) #satisfying #physics #simulation",
    "Can multiplying balls fill every tight corner of the {e}? #oddlysatisfying #physics #simulation",
    "1 Bounce = 2 Balls: How fast can they fill the {e}? #satisfying #simulation #asmr",
    "Filling a neon {e} with bouncing balls (Wait for the end!) #physics #satisfying #simulation",
]

# ----------------------------------------------------------------------------- shape
def load_shape(cp):
    im = Image.open(os.path.join(HERE, 'assets', 'emoji', f'{cp}.webp')).convert('RGBA')
    bb = im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox()
    im = im.crop(bb)
    s = BOX / max(im.size)
    im = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.LANCZOS)
    canvas = Image.new('RGBA', (BOX, BOX), (0, 0, 0, 0))
    canvas.paste(im, ((BOX - im.size[0]) // 2, (BOX - im.size[1]) // 2))
    rgba = np.asarray(canvas).astype(np.float32)
    mask = rgba[..., 3] > 110
    mask = ndimage.binary_fill_holes(ndimage.binary_opening(mask, iterations=3))
    lab, n = ndimage.label(mask)                       # keep the biggest piece only
    if n > 1:
        sizes = ndimage.sum(mask, lab, range(1, n + 1)); mask = lab == (1 + int(np.argmax(sizes)))
    inside = ndimage.distance_transform_edt(mask)
    outside = ndimage.distance_transform_edt(~mask)
    sdf = ndimage.gaussian_filter(inside - outside, 2.0)
    gy, gx = np.gradient(sdf)
    return rgba, mask, sdf, gx, gy

# ----------------------------------------------------------------------------- simulation
class Sim:
    def __init__(self, seed, cp):
        self.rng = np.random.default_rng(seed)
        self.cp = cp
        self.rgba, self.mask, self.sdf, self.gx, self.gy = load_shape(cp)
        self.ox, self.oy = CX - BOX / 2, CY - BOX / 2
        self.mtop = np.nonzero(self.mask.any(1))[0][0] + CY - BOX / 2
        area = self.mask.sum()
        self.target = int(0.86 * area / (math.pi * R * R))
        self.cap = int(1.22 * area / (math.pi * R * R))
        self.top = np.nonzero(self.mask.any(1))[0][0] + self.oy if False else None
        ys, xs = np.nonzero(self.sdf > 60)
        k = int(np.argmin(ys))                     # start near the top of the shape, well inside
        self.start = np.array([xs[k] + self.ox, ys[k] + 40 + self.oy], float)

    def field(self, p):
        x = np.clip(p[:, 0] - self.ox, 0, BOX - 1.001); y = np.clip(p[:, 1] - self.oy, 0, BOX - 1.001)
        xi, yi = x.astype(int), y.astype(int)
        return self.sdf[yi, xi], self.gx[yi, xi], self.gy[yi, xi]

    def run(self):
        rng = self.rng
        P = self.start[None, :].copy()
        a = rng.uniform(-0.6, 0.6); V = np.array([[700 * math.sin(a), 300.0]])
        idx = [0]; dt = 1 / (FPS * SUB); t = 0.0; last = -9
        frames, events = [], []
        tau = 1.75; t_full = None
        while True:
            frames.append((P.copy(), np.array(idx)))
            for _ in range(SUB):
                t += dt
                V[:, 1] += G * dt
                P += V * dt
                # ball-ball (3 relaxation passes so the pile doesn't compress into overlaps)
                for it in range(3):
                    if len(P) < 2: break
                    pairs = cKDTree(P).query_pairs(2 * R, output_type='ndarray')
                    if not len(pairs): break
                    i, j = pairs[:, 0], pairs[:, 1]
                    d = P[j] - P[i]; dist = np.linalg.norm(d, axis=1) + 1e-6; n = d / dist[:, None]
                    ov = (2 * R - dist)[:, None] * 0.5
                    np.add.at(P, i, -n * ov); np.add.at(P, j, n * ov)
                    if it == 0:
                        rv = ((V[j] - V[i]) * n).sum(1)
                        m = rv < 0
                        if m.any():
                            imp = (-(1.6) * rv[m] / 2)[:, None] * n[m]
                            np.add.at(V, i[m], -imp); np.add.at(V, j[m], imp)
                    s0, gx0, gy0 = self.field(P); hh = s0 < R
                    if hh.any():
                        nr = np.stack([gx0[hh], gy0[hh]], 1); nr /= (np.linalg.norm(nr, axis=1) + 1e-6)[:, None]
                        P[hh] += nr * (R - s0[hh])[:, None]
                # walls (shape)
                s, gx, gy = self.field(P)
                hit = s < R
                if hit.any():
                    nrm = np.stack([gx[hit], gy[hit]], 1); nn = np.linalg.norm(nrm, axis=1) + 1e-6; nrm /= nn[:, None]
                    P[hit] += nrm * (R - s[hit])[:, None]
                    vn = (V[hit] * nrm).sum(1)
                    bounce = vn < -25
                    Vh = V[hit]; Vh[vn < 0] -= (1.85 * vn[vn < 0])[:, None] * nrm[vn < 0]; V[hit] = Vh
                    hi = np.nonzero(hit)[0][bounce]
                    slow = P[np.linalg.norm(V, axis=1) < 250][:, 1]
                    full = len(P) >= self.cap or (len(P) >= 0.7 * self.target and len(slow) > 20 and np.sort(slow)[5] - self.mtop < 2.6 * R)
                    if full and t_full is None: t_full = t
                    if len(hi) and t_full is None:
                        cool = max(0.004, 0.33 * math.exp(-t / tau))
                        quota = min(len(hi), int((t - last) / cool), 12)
                        if quota > 0: last = t
                        for b in hi[:quota]:
                            ang = rng.uniform(0.5, 1.3) * rng.choice([-1, 1]); ca, sa = math.cos(ang), math.sin(ang)
                            nv = np.array([V[b, 0] * ca - V[b, 1] * sa, V[b, 0] * sa + V[b, 1] * ca])
                            P = np.vstack([P, P[b]]); V = np.vstack([V, nv]); idx.append(len(idx))
                            events.append((t, 'spawn', len(P)))
                for _k in range(3):  # hard containment: nothing may sit outside the outline
                    s2, gx2, gy2 = self.field(P); bad = s2 < R * 0.9
                    if not bad.any(): break
                    nr = np.stack([gx2[bad], gy2[bad]], 1); nr /= (np.linalg.norm(nr, axis=1) + 1e-6)[:, None]
                    P[bad] += nr * (R - s2[bad])[:, None]
                    vn2 = (V[bad] * nr).sum(1); Vb = V[bad]; Vb[vn2 < 0] -= vn2[vn2 < 0][:, None] * nr[vn2 < 0]; V[bad] = Vb
                sp = np.linalg.norm(V, axis=1); fast = sp > 2600
                if fast.any(): V[fast] *= (2600 / sp[fast])[:, None]
                V *= 0.9995
            if t_full is not None and t - t_full > 0.9: break
            if t > 16: t_full = t_full or t; break
        self.frames, self.events, self.t_full = frames, events, t_full
        # mosaic colour of every ball, sampled from the emoji under its final position
        Pf = frames[-1][0]
        cols = []
        for x, y in Pf:
            xi, yi = int(np.clip(x - self.ox, 3, BOX - 4)), int(np.clip(y - self.oy, 3, BOX - 4))
            patch = self.rgba[yi - 3:yi + 4, xi - 3:xi + 4]
            wts = patch[..., 3:4] / 255 + 1e-3
            cc = (patch[..., :3] * wts).sum((0, 1)) / wts.sum()
            hh, ss, vv = colorsys.rgb_to_hsv(*(np.clip(cc, 0, 255) / 255))
            cols.append(np.array(colorsys.hsv_to_rgb(hh, min(1, ss * 1.15), min(1, vv * 1.05))) * 255)
        self.mcol = np.array(cols)
        self.final = Pf
        return len(frames)

# ----------------------------------------------------------------------------- audio
def tone(f, dur, amp, kind='pluck'):
    n = int(SR * dur); t = np.arange(n) / SR
    if kind == 'pop':
        ph = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t * 60))) / SR
        return amp * np.sin(ph) * np.exp(-t * 35)
    if kind == 'bell':
        return amp * (np.sin(2*np.pi*f*t)*np.exp(-t*3) + 0.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*7)
                      + 0.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*14))
    return amp * (np.sin(2*np.pi*f*t) + 0.3*np.sin(4*np.pi*f*t)*np.exp(-t*12)) * np.exp(-t*9) * np.minimum(1, t/0.002)

def build_audio(sim, dur, t_wave0, t_wave1, t_back, path):
    L = int(SR * dur) + SR; out = np.zeros(L)
    scale = [0, 2, 4, 7, 9]  # pentatonic, climbs with the ball count
    last = -1
    for (t, _, n) in sim.events:
        if t - last < 0.028: continue
        last = t
        step = int(min(1, n / max(1, sim.target)) * 24)
        m = 60 + 12 * (step // 5) + scale[step % 5]
        s = tone(440 * 2 ** ((m - 69) / 12), 0.25, 0.22); pp = tone(500 + 300 * min(1, n / sim.target), 0.08, 0.12, 'pop'); s[:len(pp)] += pp
        st = int(t * SR); out[st:st + len(s)] += s[:max(0, L - st)]
    # mosaic wave: fast rising bell arpeggio
    k = 0; tt = t_wave0
    while tt < t_wave1:
        m = 72 + [0, 4, 7, 12, 16, 19, 24][k % 7] + 12 * (k // 14 % 1)
        s = tone(440 * 2 ** ((m - 69) / 12), 0.9, 0.18, 'bell'); st = int(tt * SR); out[st:st + len(s)] += s[:max(0, L - st)]
        tt += (t_wave1 - t_wave0) / 14; k += 1
    st = int(t_wave1 * SR)
    for m in (60, 64, 67, 72, 76):
        s = tone(440 * 2 ** ((m - 69) / 12), 1.6, 0.16, 'bell'); out[st:st + len(s)] += s[:max(0, L - st)]
    n = int(SR * 0.4); t = np.arange(n) / SR
    out[st:st + n] += 0.5 * np.sin(2 * np.pi * (60 * t + 30 * (1 - np.exp(-t * 8)) / 8)) * np.exp(-t * 7)
    st = int(t_back * SR); n = int(SR * 0.5); t = np.arange(n) / SR
    wn = np.convolve(np.random.default_rng(1).standard_normal(n), np.ones(30) / 30, mode='same')
    out[st:st + n] += 0.35 * wn * np.sin(np.pi * t / t[-1])
    out = np.tanh(out[:int(SR * dur)] * 1.3) * 0.8
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())

# ----------------------------------------------------------------------------- render
def render(seed, out, meta_path, cp=None, title_idx=None):
    rng = np.random.default_rng(seed)
    if cp is None: cp, name = EMOJIS[int(rng.integers(len(EMOJIS)))]
    else: name = dict(EMOJIS).get(cp, 'emoji')
    sim = Sim(seed, cp); n_sim = sim.run()
    HOLD0, WAVE, HOLD1, BACK = int(0.15 * FPS), int(1.5 * FPS), int(1.3 * FPS), int(0.7 * FPS)
    f_wave0 = n_sim + HOLD0; f_wave1 = f_wave0 + WAVE; f_back = f_wave1 + HOLD1; total = f_back + BACK
    dur = total / FPS
    hue0 = rng.uniform(0, 360)
    # neon outline image
    edge = sim.mask ^ ndimage.binary_erosion(sim.mask, iterations=5)
    avg = sim.rgba[sim.mask][:, :3].mean(0)
    h, s_, v_ = colorsys.rgb_to_hsv(*(avg / 255)); glow_rgb = np.array(colorsys.hsv_to_rgb(h, min(1, s_ * 1.3 + 0.2), 1.0)) * 255
    glow = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))
    core = Image.fromarray((edge * 255).astype(np.uint8))
    ga = np.asarray(glow).astype(np.float32) / 255; ca = np.asarray(core).astype(np.float32) / 255
    img = np.zeros((BOX, BOX, 4), np.float32)
    img[..., :3] = glow_rgb * ga[..., None] * 1.6 + 255 * ca[..., None]
    img[..., 3] = np.clip(ga * 1.6 + ca, 0, 1) * 255
    img[..., :3] = np.clip(img[..., :3], 0, 255)
    outline = skia.Image.fromarray(img.astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)
    ghost = sim.rgba.copy(); ghost[..., 3] *= 0.0
    ghost_img = skia.Image.fromarray(ghost.astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)
    bg = skia.Surface(W, H); b = bg.getCanvas(); b.clear(skia.Color(8, 8, 18))
    b.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(CX, CY), 1100,
               [C(np.array(glow_rgb) * 0.18), skia.Color(8, 8, 18)])))
    bg_img = bg.makeImageSnapshot()
    spawn_t = np.array([e[0] for e in sim.events]) if sim.events else np.array([0.0])
    accent = (255, 214, 64)
    E = emoji_char(cp)
    ytop, ybot = sim.final[:, 1].min(), sim.final[:, 1].max()

    def frame(f, c):
        t = f / FPS
        c.drawImage(bg_img, 0, 0)
        if f < n_sim: P, ids = sim.frames[f]; ph = 'sim'
        else: P, ids = sim.frames[-1]; ph = 'post'
        k = np.searchsorted(spawn_t, min(t, sim.t_full), side='right') - 1
        since = (t - spawn_t[k]) if (k >= 0 and ph == 'sim') else 9
        pulse = 1 + 0.012 * math.exp(-since * 20)
        cam = 1 + 0.035 * ease_io(min(f / n_sim, 1))
        if f >= f_wave1 and f < f_back: cam += 0.05 * ease_out((f - f_wave1) / 8)
        elif f >= f_back: cam = (1.085) - 0.085 * ease_io((f - f_back) / (BACK - 1))
        c.save(); c.translate(CX, CY); c.scale(cam, cam); c.translate(-CX, -CY)
        c.drawImage(ghost_img, sim.ox, sim.oy)
        c.save(); c.translate(CX, CY); c.scale(pulse, pulse); c.translate(-CX, -CY)
        c.drawImage(outline, sim.ox, sim.oy); c.restore()
        # wave front (bottom -> top)
        wy = None
        if f >= f_wave0:
            u = min(1, (f - f_wave0) / WAVE); wy = ybot + 30 - (ybot - ytop + 60) * ease_io(u)
        shrink = 1.0; keep_first_only = False
        if f >= f_back:
            u = (f - f_back) / (BACK - 1); shrink = 1 - ease_io(min(1, u * 1.4)); keep_first_only = True
        for n_, (x, y) in enumerate(P):
            i = ids[n_]
            base = hsv(hue0 + i * 1.3, 0.75, 1.0)
            r = R; col = base
            if wy is not None and y >= wy:
                d = (y - wy) / 60.0
                col = sim.mcol[n_] if d > 1 else tuple(np.array(base) * (1 - d) + sim.mcol[n_] * d)
                if d < 1.2: r = R * (1 + 0.28 * math.sin(min(1, d) * math.pi))
            if keep_first_only:
                if i == 0:
                    sx, sy = sim.start; e = ease_io((f - f_back) / (BACK - 1))
                    x, y = x + (sx - x) * e, y + (sy - y) * e; col = tuple(np.array(sim.mcol[n_]) * (1 - e) + np.array(hsv(hue0)) * e)
                else:
                    r *= shrink
                    if r < 0.6: continue
            light = tuple(min(255, v * 0.55 + 115) for v in col); dark = tuple(v * 0.6 for v in col)
            c.drawCircle(x, y, r, AA(Shader=skia.GradientShader.MakeRadial(skia.Point(x - r * .35, y - r * .4), r * 1.5,
                         [C(light), C(col), C(dark)], [0, .45, 1])))
        c.restore()
        # HUD
        cnt = len(P) if f < f_back else max(1, round(len(P) * shrink))
        text_c(c, "EVERY BOUNCE = +1 BALL", W / 2, 230, INTERB, 54, skia.Color(255, 255, 255, 225))
        pop = 1 + 0.10 * math.exp(-since * 18)
        text_c(c, f"{cnt}", W / 2, 400, ANTON, 150, C(accent), pop)
        fill = min(100, int(100 * len(P) / sim.target)) if f < f_back else int(100 * shrink)
        by = 1600
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(240, by, 840, by + 22), 11, 11), AA(Color=skia.Color(255, 255, 255, 40)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(240, by, 240 + 600 * fill / 100, by + 22), 11, 11), AA(Color=C(accent)))
        text_c(c, f"{fill}% FULL", W / 2, by + 90, ANTON, 72, skia.Color(255, 255, 255))
        if t < 2.2 or f >= f_back + BACK // 2:
            a = 1 - ease_io((t - 1.6) / 0.6) if t < 2.2 else ease_io((f - f_back - BACK // 2) / (BACK // 2))
            text_c(c, f"Can it fill the {name}?", W / 2, 1780, INTERB, 58, skia.Color(255, 255, 255, int(255 * a)), maxw=980)
        elif f < f_wave0:
            a = ease_io((t - 2.2) / 0.3); fnt = skia.Font(INTERB, 46); s = "Wait for the mosaic wave..."; w = fnt.measureText(s)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(W/2 - w/2 - 40, 1735, W/2 + w/2 + 40, 1825), 45, 45), AA(Color=skia.Color(255, 255, 255, int(240 * a))))
            c.drawString(s, W/2 - w/2, 1797, fnt, AA(Color=skia.Color(10, 10, 20, int(255 * a))))
        if f_wave1 <= f < f_back:
            u = (f - f_wave1) / FPS
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color=skia.Color(255, 255, 255, int(200 * math.exp(-u * 9)))))

    wav = out + '.wav'
    build_audio(sim, dur, f_wave0 / FPS, f_wave1 / FPS, f_back / FPS, wav)
    tmp = out + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-i', wav, '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-profile:v', 'high', '-level', '4.1', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp],
                         stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    for f in range(total):
        frame(f, surf.getCanvas())
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out); os.remove(wav)
    ti = (title_idx if title_idx is not None else int(rng.integers(len(TITLES)))) % len(TITLES)
    title = TITLES[ti].format(e=E)
    desc = (f"Every bounce adds a ball... can they fill every corner of the {name} {E}? Wait for the mosaic wave! 🌈\n\n"
            "Comment the next emoji you want filled 👇\n\n#satisfying #physics #simulation #oddlysatisfying #asmr #shorts")
    meta = dict(mode='mosaic', seed=seed, emoji=cp, name=name, balls=len(sim.final), duration=round(dur, 2), title=title[:100], description=desc)
    json.dump(meta, open(meta_path, 'w'), ensure_ascii=False, indent=1)
    return meta

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, required=True); ap.add_argument('--out', required=True); ap.add_argument('--meta', required=True)
    ap.add_argument('--emoji'); ap.add_argument('--title-idx', type=int)
    a = ap.parse_args()
    print(json.dumps(render(a.seed, a.out, a.meta, a.emoji, a.title_idx), ensure_ascii=False))
