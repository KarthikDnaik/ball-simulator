#!/usr/bin/env python3
"""Character-driven Shorts (styles that get millions of views in this niche).

  evolve : emoji stream into a rainbow neon flask; two of a kind merge into the next stage
           (bacteria -> ... -> robot, mouse -> ... -> dragon, cherry -> ... -> watermelon ...).
           A ladder of "?" silhouettes at the top reveals each stage as it is unlocked.
  stairs : a character bounces down neon stairs; every step is the next note of a real song
           IN ITS REAL RHYTHM. 3 songs per video, "Guess all 3 songs", answers flash at the end.

usage: python3 viral.py --seed N --mode evolve|stairs --out v.mp4 --meta v.json [--title-idx K]
Emoji art: Microsoft Fluent Emoji (MIT), see assets/emoji/LICENSE.md
"""
import math, os, json, wave, argparse, subprocess
import numpy as np, skia
from PIL import Image
from bounce import (W, H, FPS, SR, CX, ANTON, INTER, INTERB, inst, mfreq, ease_io, ease_out, hsv, C, AA, text_c)

HERE = os.path.dirname(os.path.abspath(__file__))
EMO = os.path.join(HERE, 'assets', 'emoji')
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

_cache = {}
def sprite(cp):
    if cp not in _cache:
        p = os.path.join(EMO, cp + '.webp')
        im = Image.open(p).convert('RGBA')
        a = np.asarray(im).astype(np.float32); m = a[..., 3] > 128
        col = tuple(int(v) for v in a[m][:, :3].mean(0)) if m.any() else (255, 255, 255)
        img = skia.Image.MakeFromEncoded(skia.Data.MakeFromFileName(p)).withDefaultMipmaps()
        _cache[cp] = (img, col)
    return _cache[cp]

def draw_sprite(c, cp, x, y, r, ang=0.0, alpha=255, sil=None):
    img, _ = sprite(cp); s = r * 1.12
    p = skia.Paint(AntiAlias=True)
    if alpha < 255: p.setAlphaf(max(0, alpha) / 255)
    if sil is not None: p.setColorFilter(skia.ColorFilters.Blend(sil, skia.BlendMode.kSrcIn))
    c.save(); c.translate(x, y)
    if ang: c.rotate(math.degrees(ang))
    c.drawImageRect(img, skia.Rect(-s, -s, s, s), SAMP, p); c.restore()

def soft_glow(c, x, y, r, rgb, a):
    c.drawCircle(x, y, r, AA(Color=C(rgb, a), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.5)))

def nebula_bg(rng, hue):
    s = skia.Surface(W, H); c = s.getCanvas(); c.clear(skia.Color(10, 12, 26))
    for k in range(5):
        x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.uniform(350, 700)
        h = hue + rng.uniform(-50, 50)
        c.drawCircle(x, y, r, skia.Paint(Shader=skia.GradientShader.MakeRadial(
            skia.Point(x, y), r, [C(hsv(h, 0.6, 0.45), 120), C(hsv(h, 0.6, 0.2), 0)])))
    for k in range(260):
        x, y = rng.uniform(0, W), rng.uniform(0, H); a = rng.uniform(40, 200)
        c.drawCircle(x, y, rng.uniform(0.8, 2.4), AA(Color=skia.Color(255, 255, 255, int(a))))
    return s.makeImageSnapshot()

def outlined(c, s, x, y, tf, size, fill, stroke=(0, 0, 0), sw=10, maxw=None):
    f = skia.Font(tf, size); w = f.measureText(s)
    if maxw and w > maxw: f = skia.Font(tf, size * maxw / w); w = maxw
    c.drawString(s, x - w / 2, y, f, AA(Style=skia.Paint.kStroke_Style, StrokeWidth=sw,
                 StrokeJoin=skia.Paint.kRound_Join, Color=C(stroke, 230)))
    c.drawString(s, x - w / 2, y, f, AA(Color=fill))

# ====================================================================== EVOLVE
CHAINS = {  # name: (codepoints small -> final, start word, final word)
    'life':    ('1f9a0 1f41b 1f41f 1f438 1f98e 1f412 1f98d 1f9b8 1f916', 'Bacteria', 'Robot'),
    'animals': ('1f42d 1f439 1f430 1f431 1f436 1f98a 1f43c 1f42f 1f432', 'Mouse', 'Dragon'),
    'fruit':   ('1f352 1f353 1f347 1f34a 1f34e 1f351 1f34d 1f965 1f349', 'Cherry', 'Watermelon'),
    'laugh':   ('1f610 1f642 1f60a 1f600 1f604 1f606 1f602 1f923 1f480', 'Meh', 'Dead'),
    'space':   ('2728 2604-fe0f 1faa8 1f311 1f30d 1fa90 2b50 2600-fe0f 1f573-fe0f', 'Stardust', 'Black Hole'),
    'egg':     ('1f95a 1f423 1f425 1f414 1f983 1f99a 1f985 1f409', 'Egg', 'Dragon'),
}
EVO_SONGS = ['Ode to Joy', 'Twinkle Twinkle Little Star', 'Canon in D', 'Für Elise', 'In the Hall of the Mountain King']

class Evolve:
    VC = (540, 1080); VR = 430; NECK = 74
    def __init__(self, rng, variant=None):
        self.rng = rng
        k = int(rng.integers(len(CHAINS))) if variant is None else variant % len(CHAINS)
        self.chain_name = list(CHAINS)[k]
        cps, self.a_word, self.z_word = CHAINS[self.chain_name]
        self.cps = cps.split(); self.T = len(self.cps)
        rf = 228; r0 = 25
        q = (rf / r0) ** (1 / (self.T - 1))
        self.rad = [r0 * q ** k for k in range(self.T)]
        self.hue = rng.uniform(0, 360)

    def simulate(self):
        rng = self.rng; sdt = 0.13 * 2 ** (9 - self.T); res = None
        for attempt in range(10):
            res = self._run(rng, spawn_dt=sdt)
            if res == 'early': sdt *= 1.22
            elif res == 'late': sdt *= 0.85
            elif res: return res
        return None

    def _run(self, rng, spawn_dt):
        T, rad = self.T, self.rad
        vx, vy = self.VC; R = self.VR; nk = self.NECK
        jy = vy - math.sqrt(R * R - nk * nk)  # neck/circle junction
        P = np.zeros((0, 2)); Q = np.zeros((0, 2)); tier = np.zeros(0, int); ang = np.zeros(0); age = np.zeros(0)
        ids = np.zeros(0, int); nid = 0
        sub = 4; dt = 1 / (FPS * sub); G = 2400.0
        pre = 1.6; t = -pre; next_spawn = -pre; frames = []; events = []; t_final = None
        best = 0; unlocked = {0: -9.0}
        weights = np.array([0.46, 0.32, 0.22])
        while True:
            if t_final is None and t >= next_spawn:
                k = int(rng.choice(3, p=weights))
                if self.T <= 8: k = min(k, 1)
                P = np.vstack([P, [vx + rng.uniform(-6, 6), -60]]); Q = np.vstack([Q, P[-1] - [0, 650 * dt]])
                tier = np.append(tier, k); ang = np.append(ang, rng.uniform(-0.3, 0.3)); age = np.append(age, 1.0)
                ids = np.append(ids, nid); nid += 1
                unlocked.setdefault(k, t)
                next_spawn += spawn_dt
            for _ in range(sub):
                n = len(P)
                if n == 0: t += dt; continue
                V = (P - Q) * 0.997; Q = P.copy(); P = P + V; P[:, 1] += G * dt * dt
                age += dt
                r = np.array([rad[k] for k in tier]) * np.minimum(1, 0.55 + age / 0.18 * 0.45)
                for it in range(2):
                    D = P[:, None, :] - P[None, :, :]; dist = np.sqrt((D ** 2).sum(-1)) + 1e-6
                    rs = r[:, None] + r[None, :]
                    ov = rs - dist; np.fill_diagonal(ov, 0)
                    same = (tier[:, None] == tier[None, :])
                    # gentle pull between identical items so merges keep happening
                    pull = same & (dist < rs * 1.9) & (ov <= 0)
                    m = r ** 2; w = m[None, :] / (m[:, None] + m[None, :])
                    push = np.where(ov > 0, ov * w * 0.9, 0) - np.where(pull, 0.35, 0)
                    np.fill_diagonal(push, 0)
                    P = P + ((D / dist[..., None]) * push[..., None]).sum(1)
                    # container
                    dx = P[:, 0] - vx; dy = P[:, 1] - vy; d = np.sqrt(dx * dx + dy * dy) + 1e-6
                    in_neck = (P[:, 1] < jy + 10) & (np.abs(dx) <= nk)
                    out = (d > R - r) & ~in_neck
                    P[out, 0] = vx + dx[out] / d[out] * (R - r[out]); P[out, 1] = vy + dy[out] / d[out] * (R - r[out])
                    neck = P[:, 1] < jy + 10
                    lim = np.maximum(nk - r, 0)
                    P[neck, 0] = np.clip(P[neck, 0], vx - lim[neck], vx + lim[neck])
                ang += (P[:, 0] - Q[:, 0]) / np.maximum(r, 1) * 0.8
                # merges
                D = P[:, None, :] - P[None, :, :]; dist = np.sqrt((D ** 2).sum(-1))
                cand = (tier[:, None] == tier[None, :]) & (dist < (r[:, None] + r[None, :]) * 1.04)
                np.fill_diagonal(cand, False)
                I, J = np.nonzero(np.triu(cand))
                if len(I):
                    used = set(); keep = np.ones(len(P), bool); add = []
                    for i, j in zip(I, J):
                        if i in used or j in used or tier[i] >= T - 1: continue
                        used |= {i, j}; keep[i] = keep[j] = False
                        nt = tier[i] + 1; mp = (P[i] + P[j]) / 2; mv = ((P[i] - Q[i]) + (P[j] - Q[j])) / 2
                        add.append((mp, mv, nt, (ang[i] + ang[j]) / 2))
                        events.append((t, 'merge', mp[0], mp[1], int(nt)))
                        if nt not in unlocked: unlocked[nt] = t; events.append((t, 'unlock', mp[0], mp[1], int(nt)))
                        if nt == T - 1 and t_final is None: t_final = t
                    if add:
                        P = P[keep]; Q = Q[keep]; tier = tier[keep]; ang = ang[keep]; age = age[keep]; ids = ids[keep]
                        for mp, mv, nt, a in add:
                            P = np.vstack([P, mp]); Q = np.vstack([Q, mp - mv * 0.5]); tier = np.append(tier, nt)
                            ang = np.append(ang, a); age = np.append(age, 0.0); ids = np.append(ids, nid); nid += 1
                t += dt
            if t >= 0:
                r = np.array([rad[k] for k in tier]) * np.minimum(1, 0.55 + age / 0.18 * 0.45)
                frames.append((P.copy(), r, tier.copy(), ang.copy(), age.copy(), ids.copy()))
            if t_final is not None and t > t_final + 1.25: break
            if t > 34: return 'late'
            if len(P) > 3:
                vyy = P[:, 1] - Q[:, 1]
                if ((P[:, 1] < jy - 60) & (np.abs(vyy) < 0.5)).sum() > 2: return 'late'  # stacked up the neck
        if t_final < 18: return 'early'
        self.frames = frames; self.events = [e for e in events if e[0] >= -0.05]
        self.unlocked = unlocked; self.t_final = t_final
        return len(frames)

    # ---------------------------------------------------------------- render
    def setup(self):
        self.bg = nebula_bg(self.rng, self.hue)
        self.vessel = self._vessel_path()

    def _vessel_path(self):
        vx, vy = self.VC; R = self.VR + 6; nk = self.NECK + 6
        jy = vy - math.sqrt(R * R - nk * nk)
        p = skia.Path(); p.moveTo(vx - nk, -60); p.lineTo(vx - nk, jy)
        a0 = math.degrees(math.atan2(jy - vy, -nk))  # ~ -99 deg (left junction)
        a1 = math.degrees(math.atan2(jy - vy, nk))   # ~ -81 deg (right junction)
        # skia sweep > 0 is clockwise on screen; the short way between the junctions is over the top, so go the long way
        p.arcTo(skia.Rect(vx - R, vy - R, vx + R, vy + R), a0, -(360 - ((a1 - a0) % 360)), False)
        p.lineTo(vx + nk, -60)
        return p

    def frame(self, c, f, ph, u):
        t = f / FPS
        c.drawImage(self.bg, 0, 0)
        if ph == 'sim': P, r, tier, ang, age, ids = self.frames[f]
        else: P, r, tier, ang, age, ids = self.frames[-1]
        # merge pulse
        since = 9.0
        for e in reversed(self.events):
            if e[0] <= t: since = t - e[0]; break
        # vessel (rainbow neon, hue rotates)
        rot = (t * 40) % 360
        sh = skia.GradientShader.MakeSweep(self.VC[0], self.VC[1],
             [C(hsv(h + rot)) for h in range(0, 361, 30)], None, skia.TileMode.kClamp, 0, 360)
        glow = 0.6 + 0.4 * math.exp(-since * 8)
        c.drawPath(self.vessel, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=30, Shader=sh,
                   MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18), Alphaf=0.55 * glow))
        c.drawPath(self.vessel, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=11, Shader=sh))
        c.drawPath(self.vessel, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3,
                   Color=skia.Color(255, 255, 255, 150)))
        # bodies, biggest last
        order = np.argsort(r)
        fin = self.T - 1
        for i in order:
            k = int(tier[i]); pop = 1 + 0.28 * math.exp(-age[i] * 9) * math.sin(min(age[i] * 22, math.pi)) if age[i] < 0.4 else 1
            rr = r[i] * pop
            if k == fin:
                tt = t - self.t_final if ph == 'sim' else 1.25 + u
                rr *= 1 + 0.12 * math.exp(-max(tt, 0) * 3)
                soft_glow(c, P[i, 0], P[i, 1], rr * 1.25, (255, 230, 140), 120 + 60 * math.sin(t * 6))
            draw_sprite(c, self.cps[k], P[i, 0], P[i, 1], rr, ang[i] * (0.35 if k >= 5 else 1))
        # merge bursts
        for e in reversed(self.events):
            if e[0] > t: continue
            v = (t - e[0]) / 0.45
            if v >= 1:
                if t - e[0] > 2: break
                continue
            _, col = sprite(self.cps[e[4]]); R0 = self.rad[e[4]]
            c.drawCircle(e[2], e[3], R0 * (1 + 0.8 * ease_out(v)), AA(Style=skia.Paint.kStroke_Style,
                         StrokeWidth=10 * (1 - v) + 1, Color=C(col, 230 * (1 - v))))
            rng = np.random.default_rng(int(e[0] * 1000))
            for s in range(10):
                a = rng.uniform(0, 2 * math.pi); sp = rng.uniform(0.8, 1.6) * R0 * 1.4
                c.drawCircle(e[2] + math.cos(a) * sp * ease_out(v), e[3] + math.sin(a) * sp * ease_out(v),
                             5 * (1 - v) + 1, AA(Color=C((255, 255, 255) if s % 3 == 0 else col, 255 * (1 - v))))
        # final burst rings (like a boss reveal)
        if self.t_final is not None and t >= self.t_final:
            tt = (t - self.t_final) if ph == 'sim' else 1.25 + u
            fi = [i for i in range(len(tier)) if tier[i] == fin]
            if fi:
                x, y = P[fi[0]]
                for k in range(3):
                    v = ((tt - k * 0.18) % 1.1) / 1.1
                    if tt - k * 0.18 < 0: continue
                    c.drawCircle(x, y, self.rad[fin] * (1.05 + 0.55 * v), AA(Style=skia.Paint.kStroke_Style,
                                 StrokeWidth=5, Color=skia.Color(255, 255, 255, int(200 * (1 - v)))))
            if tt < 0.25:
                c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color=skia.Color(255, 255, 255, int(220 * (1 - tt / 0.25)))))
        # evolution ladder (silhouettes until unlocked)
        n = self.T; size = min(52, 900 / n / 2 * 0.88); gap = 900 / n; y0 = 200
        panel = skia.RRect.MakeRectXY(skia.Rect(60, y0 - 82, W - 60, y0 + 82), 40, 40)
        c.drawRRect(panel, AA(Color=skia.Color(10, 10, 24, 225)))
        c.drawRRect(panel, AA(Style=skia.Paint.kStroke_Style, StrokeWidth=3, Color=skia.Color(255, 255, 255, 70)))
        for k in range(n):
            x = 90 + gap * (k + 0.5)
            ut = self.unlocked.get(k)
            got = ut is not None and ut <= t
            rr = size * (1.25 if k == n - 1 else 1)
            if got:
                v = t - ut; pop = 1 + 0.6 * math.exp(-v * 6) * abs(math.sin(min(v * 14, math.pi))) if v < 0.6 else 1
                if k == n - 1: soft_glow(c, x, y0, rr * 1.2, (255, 215, 90), 160)
                draw_sprite(c, self.cps[k], x, y0, rr * pop)
            else:
                draw_sprite(c, self.cps[k], x, y0, rr, sil=skia.Color(0, 0, 0, 200))
                text_c(c, "?", x, y0 + 22, ANTON, 62, skia.Color(255, 255, 255, 170))
            if k < n - 1:
                ax = x + gap / 2
                c.drawString("›", ax - 8, y0 + 14, skia.Font(INTERB, 40), AA(Color=skia.Color(255, 255, 255, 110)))
        # caption (one line, like the big accounts)
        if self.t_final is not None and t >= self.t_final:
            cap = f"{self.z_word.upper()} UNLOCKED!"
        else:
            cap = f"{self.a_word} → {self.z_word}?"
        outlined(c, cap, W / 2, 1700, INTERB, 64, skia.Color(255, 255, 255), sw=8, maxw=960)

    def audio(self, total_s, song, instrument):
        from bounce import melody_seq
        out = np.zeros(int(SR * (total_s + 2)))
        merges = [e for e in self.events if e[1] == 'merge']
        seq = melody_seq(song, len(merges) + 2); last = -1; j = 0
        for e in merges:
            if e[0] - last < 0.06: continue
            last = e[0]; k = e[4]
            m = seq[j] - (12 if k >= 6 else 0); j += 1
            s = inst(instrument, mfreq(m), 0.7, 0.32 + 0.03 * k)
            st = int(e[0] * SR); out[st:st + len(s)] += s
            if k >= 4:  # heavier thump for big merges
                n = int(SR * 0.25); tt = np.arange(n) / SR
                out[st:st + n] += (0.25 + 0.05 * k) * np.sin(2 * np.pi * (70 * tt + 30 * (1 - np.exp(-tt * 12)) / 12)) * np.exp(-tt * 14)
        for e in self.events:
            if e[1] == 'unlock' and e[4] >= 2:
                st = int(e[0] * SR)
                for q, iv in enumerate((0, 7, 12, 19)):
                    s = inst('bell', mfreq(84 + iv), 0.5, 0.10); o = st + int(q * 0.045 * SR); out[o:o + len(s)] += s
        # final
        st = int(self.t_final * SR); n = int(SR * 2.0); tt = np.arange(n) / SR
        root = seq[max(0, j - 1)] % 12 + 48
        ch = sum(inst('mallet', mfreq(root + iv), 2.0, 0.28) for iv in (0, 12, 16, 19, 24, 28))
        boom = 1.0 * np.sin(2 * np.pi * (50 * tt + 40 * (1 - np.exp(-tt * 5)) / 5)) * np.exp(-tt * 3)
        out[st:st + n] += ch[:n] + boom
        return out

# ====================================================================== STAIRS
# (midi, beats). Public-domain melodies, real rhythms.
SONGS = {
    'Jingle Bells': (0.30, [(64,1),(64,1),(64,2),(64,1),(64,1),(64,2),(64,1),(67,1),(60,1.5),(62,.5),(64,4),
                            (65,1),(65,1),(65,1.5),(65,.5),(65,1),(64,1),(64,1),(64,.5),(64,.5),(64,1),(62,1),(62,1),(64,1),(62,2),(67,2)]),
    'We Wish You a Merry Christmas': (0.36, [(62,1),(67,1),(67,.5),(69,.5),(67,.5),(66,.5),(64,1),(64,1),(64,1),(69,1),(69,.5),(71,.5),
                            (69,.5),(67,.5),(66,1),(62,1),(62,1),(71,1),(71,.5),(72,.5),(71,.5),(69,.5),(67,1),(64,1),(62,.5),(62,.5),(64,1),(69,1),(66,1),(67,2)]),
    'Ode to Joy': (0.36, [(64,1),(64,1),(65,1),(67,1),(67,1),(65,1),(64,1),(62,1),(60,1),(60,1),(62,1),(64,1),(64,1.5),(62,.5),(62,2),
                          (64,1),(64,1),(65,1),(67,1),(67,1),(65,1),(64,1),(62,1),(60,1),(60,1),(62,1),(64,1),(62,1.5),(60,.5),(60,2)]),
    'Twinkle Twinkle Little Star': (0.40, [(60,1),(60,1),(67,1),(67,1),(69,1),(69,1),(67,2),(65,1),(65,1),(64,1),(64,1),(62,1),(62,1),(60,2),
                          (67,1),(67,1),(65,1),(65,1),(64,1),(64,1),(62,2)]),
    'Für Elise': (0.20, [(76,1),(75,1),(76,1),(75,1),(76,1),(71,1),(74,1),(72,1),(69,3),(60,1),(64,1),(69,1),(71,3),(64,1),(68,1),(71,1),(72,3),
                         (64,1),(76,1),(75,1),(76,1),(75,1),(76,1),(71,1),(74,1),(72,1),(69,3),(60,1),(64,1),(69,1),(71,3),(64,1),(72,1),(71,1),(69,4)]),
    'In the Hall of the Mountain King': (0.24, [(59,1),(61,1),(62,1),(64,1),(66,1),(62,1),(66,2),(65,1),(61,1),(65,2),(64,1),(60,1),(64,2),
                         (59,1),(61,1),(62,1),(64,1),(66,1),(62,1),(66,1),(71,1),(69,1),(66,1),(62,1),(66,1),(69,4)]),
    'Happy Birthday': (0.34, [(67,.75),(67,.25),(69,1),(67,1),(72,1),(71,2),(67,.75),(67,.25),(69,1),(67,1),(74,1),(72,2),
                         (67,.75),(67,.25),(79,1),(76,1),(72,1),(71,1),(69,1),(77,.75),(77,.25),(76,1),(72,1),(74,1),(72,2)]),
    'Mary Had a Little Lamb': (0.34, [(64,1),(62,1),(60,1),(62,1),(64,1),(64,1),(64,2),(62,1),(62,1),(62,2),(64,1),(67,1),(67,2),
                         (64,1),(62,1),(60,1),(62,1),(64,1),(64,1),(64,1),(64,1),(62,1),(62,1),(64,1),(62,1),(60,4)]),
    'Old MacDonald Had a Farm': (0.32, [(67,1),(67,1),(67,1),(62,1),(64,1),(64,1),(62,2),(71,1),(71,1),(69,1),(69,1),(67,3),(62,1),
                         (67,1),(67,1),(67,1),(62,1),(64,1),(64,1),(62,2),(71,1),(71,1),(69,1),(69,1),(67,4)]),
    # ---- added 13 Dec 2026: bigger public-domain library so songs never repeat for days
    'Silent Night': (0.30, [(67,1.5),(69,.5),(67,1),(64,3),(67,1.5),(69,.5),(67,1),(64,3),(74,2),(74,1),(71,3),(72,2),(72,1),(67,3),
                            (69,2),(69,1),(72,1.5),(71,.5),(69,1),(67,1.5),(69,.5),(67,1),(64,3)]),
    'Deck the Halls': (0.28, [(67,1.5),(65,.5),(64,1),(62,1),(60,1),(62,1),(64,1),(60,1),(62,.5),(64,.5),(65,.5),(62,.5),(64,1.5),(62,.5),(60,1),(59,1),(60,2),
                              (67,1.5),(65,.5),(64,1),(62,1),(60,1),(62,1),(64,1),(60,1)]),
    'Joy to the World': (0.30, [(72,2),(71,1.5),(69,.5),(67,3),(65,1),(64,2),(62,2),(60,3),(67,1),(69,3),(69,1),(71,3),(71,1),(72,3)]),
    'Carol of the Bells': (0.28, [(72,1),(71,.5),(72,.5),(69,1)] * 4 + [(76,1),(74,.5),(76,.5),(72,1)] * 4),
    'O Christmas Tree': (0.36, [(67,.75),(72,.25),(72,.5),(72,1.5),(74,.5),(76,.75),(76,.25),(76,1.5),(76,.5),(74,.5),(76,.5),(77,1),(71,1),(74,1),(72,2)]),
    'Hark the Herald Angels Sing': (0.30, [(62,1),(67,1.5),(67,.5),(66,1),(67,1),(71,1),(71,1),(69,2),(74,1),(74,1.5),(74,.5),(72,1),(71,1),(69,1),(71,2)]),
    'O Come All Ye Faithful': (0.28, [(67,1),(67,2),(62,1),(67,2),(69,2),(62,4),(71,2),(69,1),(71,1),(72,2),(71,2),(69,4)]),
    'Good King Wenceslas': (0.30, [(67,1),(67,1),(67,1),(69,1),(67,1),(67,1),(62,2),(64,1),(62,1),(64,1),(66,1),(67,2),(67,2)]),
    'Auld Lang Syne': (0.30, [(60,1),(65,1.5),(65,.5),(65,1),(69,1),(67,1.5),(65,.5),(67,1),(69,.5),(67,.5),(65,1.5),(65,.5),(69,1),(72,1),(74,3)]),
    'Tetris Theme (Korobeiniki)': (0.22, [(76,1),(71,.5),(72,.5),(74,1),(72,.5),(71,.5),(69,1),(69,.5),(72,.5),(76,1),(74,.5),(72,.5),(71,1.5),(72,.5),(74,1),(76,1),(72,1),(69,1),(69,2),
                              (74,1.5),(77,.5),(81,1),(79,.5),(77,.5),(76,1.5),(72,.5),(76,1),(74,.5),(72,.5),(71,1),(71,.5),(72,.5),(74,1),(76,1),(72,1),(69,1),(69,2)]),
    'Can-Can': (0.26, [(60,1),(62,.5),(65,.5),(64,.5),(62,.5),(67,1),(67,1),(67,.5),(69,.5),(64,.5),(65,.5),(62,1),(62,1),(62,.5),(65,.5),(64,.5),(62,.5),
                       (60,.5),(72,.5),(71,.5),(69,.5),(67,.5),(65,.5),(64,.5),(62,.5),(60,2)]),
    'Turkish March (Mozart)': (0.42, [(71,.25),(69,.25),(68,.25),(69,.25),(72,1),(74,.25),(72,.25),(71,.25),(72,.25),(76,1),(77,.25),(76,.25),(75,.25),(76,.25),
                       (83,.25),(81,.25),(80,.25),(81,.25),(83,.25),(81,.25),(80,.25),(81,.25),(84,2)]),
    'Eine kleine Nachtmusik': (0.34, [(67,1),(62,.5),(67,1),(62,.5),(67,.5),(62,.5),(67,.5),(71,.5),(74,2),(72,1),(69,.5),(72,1),(69,.5),(72,.5),(69,.5),(66,.5),(69,.5),(62,2)]),
    'The Entertainer': (0.48, [(74,.25),(75,.25),(76,.25),(84,.5),(76,.25),(84,.5),(76,.25),(84,1.25),(84,.25),(86,.25),(87,.25),(88,.25),(84,.25),(86,.25),(88,.5),(83,.25),(86,.5),(84,1.5)]),
    'Here Comes the Bride': (0.40, [(60,1),(65,.75),(65,.25),(65,2),(60,1),(67,.75),(64,.25),(65,2),(60,1),(65,.75),(70,.25),(70,1),(69,.75),(67,.25),(65,.75),(64,.25),(65,.75),(67,.25),(65,2)]),
    'Greensleeves': (0.26, [(69,1),(72,2),(74,1),(76,1.5),(77,.5),(76,1),(74,2),(71,1),(67,1.5),(69,.5),(71,1),(72,2),(69,1),(69,1.5),(68,.5),(69,1),(71,2),(68,1),(64,2)]),
    'Amazing Grace': (0.32, [(67,1),(72,2),(76,.5),(72,.5),(76,2),(74,1),(72,2),(69,1),(67,2),(67,1),(72,2),(76,.5),(72,.5),(76,2),(74,1),(79,4)]),
    'When the Saints Go Marching In': (0.24, [(60,1),(64,1),(65,1),(67,4),(60,1),(64,1),(65,1),(67,4),(60,1),(64,1),(65,1),(67,2),(64,2),(60,2),(64,2),(62,4)]),
    'Oh! Susanna': (0.28, [(60,.5),(62,.5),(64,1),(67,1),(67,1.5),(69,.5),(67,1),(64,1),(60,1.5),(62,.5),(64,1),(64,1),(62,1),(60,1),(62,3)]),
    'Row Row Row Your Boat': (0.28, [(60,1.5),(60,1.5),(60,1),(62,.5),(64,1.5),(64,1),(62,.5),(64,1),(65,.5),(67,3),(72,.5),(72,.5),(72,.5),(67,.5),(67,.5),(67,.5),
                       (64,.5),(64,.5),(64,.5),(60,.5),(60,.5),(60,.5),(67,1),(65,.5),(64,1),(62,.5),(60,3)]),
    'Frère Jacques': (0.30, [(60,1),(62,1),(64,1),(60,1)] * 2 + [(64,1),(65,1),(67,2)] * 2 + [(67,.5),(69,.5),(67,.5),(65,.5),(64,1),(60,1)] * 2),
    'London Bridge Is Falling Down': (0.28, [(67,1.5),(69,.5),(67,1),(65,1),(64,1),(65,1),(67,2),(62,1),(64,1),(65,2),(64,1),(65,1),(67,2),
                       (67,1.5),(69,.5),(67,1),(65,1),(64,1),(65,1),(67,2),(62,2),(67,2),(64,1),(60,3)]),
    'Brahms Lullaby': (0.32, [(64,.5),(64,.5),(67,2),(64,.5),(64,.5),(67,2),(64,.5),(67,.5),(72,1),(71,1.5),(69,.5),(69,1),(67,1),
                       (62,.5),(64,.5),(65,1),(62,1),(62,.5),(64,.5),(65,2),(62,.5),(65,.5),(71,.5),(69,.5),(67,1),(71,1),(72,3)]),
    'Pop Goes the Weasel': (0.26, [(60,1),(60,.5),(62,1),(62,.5),(64,.5),(67,.5),(64,.5),(60,1.5),(60,1),(60,.5),(62,1),(62,.5),(64,1.5),(60,1),(55,.5),
                       (60,1),(60,.5),(62,1),(62,.5),(64,.5),(67,.5),(64,.5),(60,1.5),(69,1.5),(62,1),(65,.5),(64,1.5),(60,1.5)]),
    'La Cucaracha': (0.26, [(60,.5),(60,.5),(60,.5),(65,1.5),(69,1),(60,.5),(60,.5),(60,.5),(65,1.5),(69,1),(65,1),(65,.5),(64,.5),(64,.5),(62,.5),(62,.5),(60,2)]),
    'Morning Mood (Grieg)': (0.28, [(67,1),(64,1),(62,1),(60,1),(62,1),(64,1),(67,1),(64,1),(62,1),(60,1),(62,.5),(64,.5),(62,.5),(64,.5),(67,1),(64,1),(67,1),(69,1),(64,1),(69,1),(67,1),(64,1),(62,1),(60,2)]),
    'Yankee Doodle': (0.28, [(60,.5),(60,.5),(62,.5),(64,.5),(60,.5),(64,.5),(62,1),(60,.5),(60,.5),(62,.5),(64,.5),(60,1),(59,1),
                       (60,.5),(60,.5),(62,.5),(64,.5),(65,.5),(64,.5),(62,.5),(60,.5),(59,.5),(55,.5),(57,.5),(59,.5),(60,1),(60,1)]),
}
CHRISTMAS = {'Jingle Bells', 'We Wish You a Merry Christmas', 'Silent Night', 'Deck the Halls', 'Joy to the World', 'Carol of the Bells',
             'O Christmas Tree', 'Hark the Herald Angels Sing', 'O Come All Ye Faithful', 'Good King Wenceslas', 'Auld Lang Syne'}
HEROES = ['1f431', '1f438', '1f436', '1f43c', '1f425', '1f437', '1f47b', '1f916', '1f60e', '1f47d', '1f428', '1f427']

class Stairs:
    def __init__(self, rng, variant=None):
        self.rng = rng
        names = list(SONGS)
        if variant is None:
            rng.shuffle(names); self.songs = names[:3]; self.hero = HEROES[int(rng.integers(len(HEROES)))]
        else:  # rotate so consecutive days never share a song; combos shift every cycle
            k = variant * 3 + variant // 3
            self.songs = [names[(k + j) % len(names)] for j in range(3)]
            self.hero = HEROES[variant % len(HEROES)]
        self.hue = rng.uniform(0, 360)

    def simulate(self):
        rng = self.rng; g = 3000.0
        notes = []; t = 0.35
        for si, name in enumerate(self.songs):
            beat, mel = SONGS[name]
            tot = 0
            for m, b in mel:
                if tot > 9.5 and b >= 1.5: notes.append((t, m, si)); t += b * beat; break
                notes.append((t, m, si)); t += b * beat; tot += b * beat
            else:
                pass
            t += 0.55  # breath between songs
        self.notes = notes
        # landing positions
        x = 540.0; y = 700.0; dirn = 1 if rng.random() < 0.5 else -1
        pads = []; hops = []
        x0, y0 = x - dirn * 150, y - 260  # start in the air
        prev = (x0, y0, 0.0)
        for i, (tn, m, si) in enumerate(notes):
            if i == 0:
                pads.append((x, y, m, si, tn)); continue
            dt = tn - notes[i - 1][0]
            step = 150 + 120 * min(dt, 1.0)
            if (x + dirn * step > 900) or (x + dirn * step < 180): dirn = -dirn
            x = float(np.clip(x + dirn * step, 180, 900))
            y = y + 95 + 160 * min(dt, 1.2)
            pads.append((x, y, m, si, tn))
        self.pads = pads
        # ball trajectory: piecewise parabolas between pads (landing at note times)
        R = 78
        self.R = R
        T_end = notes[-1][0]; self.t_end = T_end
        n = int((T_end + 0.0) * FPS) + 1
        tr = []
        # pre-hop from start point to first pad
        seg = [((x0, y0 - R), 0.0, (pads[0][0], pads[0][1] - R), pads[0][4])]
        for i in range(1, len(pads)):
            a, b = pads[i - 1], pads[i]
            seg.append(((a[0], a[1] - R), a[4], (b[0], b[1] - R), b[4]))
        for f in range(n):
            tt = f / FPS
            for (p0, t0, p1, t1) in seg:
                if t0 <= tt <= t1 + 1e-9: break
            d = max(t1 - t0, 1e-3); s = (tt - t0) / d
            vy0 = ((p1[1] - p0[1]) - 0.5 * g * d * d) / d
            bx = p0[0] + (p1[0] - p0[0]) * s; by = p0[1] + vy0 * (tt - t0) + 0.5 * g * (tt - t0) ** 2
            tr.append((bx, by))
        self.tr = tr
        ys = np.array([p[1] for p in tr])
        # camera: smooth, no lag (forward-backward exponential), ball at ~42% height
        a = 0.12; cam = ys.copy()
        for i in range(1, len(cam)): cam[i] = cam[i - 1] + a * (ys[i] - cam[i - 1])
        for i in range(len(cam) - 2, -1, -1): cam[i] = cam[i + 1] + a * (cam[i] - cam[i + 1])
        self.cam = cam - H * 0.42
        self.events = [(p[4], 'note', p[0], p[1], p[2]) for p in pads]
        return n

    def setup(self):
        self.bg = nebula_bg(self.rng, self.hue)
        rng = np.random.default_rng(int(self.hue * 100))
        self.stars = [(rng.uniform(0, W), rng.uniform(0, 4000), rng.uniform(1, 3), rng.uniform(0.15, 0.5)) for _ in range(140)]

    def frame(self, c, f, ph, u):
        t = f / FPS
        fl = min(f, len(self.tr) - 1)
        cam = self.cam[fl]
        c.drawImage(self.bg, 0, 0)
        for (sx, sy, sr, par) in self.stars:
            yy = (sy - cam * par) % 4000
            if yy < H: c.drawCircle(sx, yy, sr, AA(Color=skia.Color(255, 255, 255, 120)))
        c.save(); c.translate(0, -cam)
        # pads (stairs)
        nxt = sum(1 for p in self.pads if p[4] <= t)
        for i, (x, y, m, si, tn) in enumerate(self.pads):
            if y - cam < -100 or y - cam > H + 100: continue
            if i >= nxt + 5: continue
            fade = 1.0 if t < tn else max(0.25, 1 - (t - tn - 1.5) / 1.5) if t - tn > 1.5 else 1.0
            rgb = hsv(self.hue + (m % 12) * 30, 0.75, 1.0)
            hit = t >= tn
            v = t - tn
            dip = 16 * math.exp(-v * 9) * math.cos(v * 26) if hit and v < 0.8 else 0
            w2 = 100; yy = y + dip
            a = int((255 if hit else 160) * fade)
            rr = skia.RRect.MakeRectXY(skia.Rect(x - w2, yy, x + w2, yy + 26), 13, 13)
            if hit:
                c.drawRRect(rr, AA(Color=C(rgb, 160 + 95 * math.exp(-v * 5)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 16)))
            c.drawRRect(rr, AA(Color=C(rgb, a) if hit else C(rgb, 60)))
            c.drawRRect(rr, AA(Style=skia.Paint.kStroke_Style, StrokeWidth=4, Color=C(rgb, a)))
            if hit and v < 0.12:
                c.drawRRect(rr, AA(Color=skia.Color(255, 255, 255, int(255 * (1 - v / 0.12)))))
            if hit and v < 0.5:
                q = v / 0.5
                c.drawOval(skia.Rect(x - w2 * (1 + q), yy + 13 - 20 * (1 + 2 * q), x + w2 * (1 + q), yy + 13 + 20 * (1 + 2 * q)),
                           AA(Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - q) + 1, Color=C(rgb, 220 * (1 - q))))
                rng = np.random.default_rng(i)
                for s in range(8):
                    a2 = rng.uniform(math.pi, 2 * math.pi); sp = rng.uniform(80, 200)
                    c.drawCircle(x + math.cos(a2) * sp * q, yy + math.sin(a2) * sp * q + 300 * q * q, 5 * (1 - q) + 1, AA(Color=C(rgb, 255 * (1 - q))))
        # hero
        bx, by = self.tr[fl]
        # squash after landing
        last = max([p[4] for p in self.pads if p[4] <= t] or [-9])
        v = t - last; sq = 0.22 * math.exp(-v * 14) * math.cos(v * 30) if v < 0.5 else 0
        # spin in the air
        spin = math.sin(t * 2.1) * 0.35
        c.save(); c.translate(bx, by + self.R); c.scale(1 + sq, 1 - sq); c.translate(-bx, -(by + self.R))
        soft_glow(c, bx, by, self.R * 1.1, (255, 255, 255), 50)
        draw_sprite(c, self.hero, bx, by, self.R, spin)
        c.restore()
        c.restore()
        # HUD: big caption + song counter (only)
        c.drawRect(skia.Rect(0, 0, W, 430), skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [skia.Point(0, 0), skia.Point(0, 430)], [skia.Color(8, 10, 22, 235), skia.Color(8, 10, 22, 0)])))
        si = max([p[3] for p in self.pads if p[4] <= t + 0.2] or [0])
        outlined(c, "GUESS ALL 3 SONGS", W / 2, 250, ANTON, 112, skia.Color(255, 255, 255), sw=14, maxw=980)
        pill = f"SONG {si + 1} / 3"; fnt = skia.Font(INTERB, 44); w = fnt.measureText(pill)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(W / 2 - w / 2 - 34, 300, W / 2 + w / 2 + 34, 372), 36, 36),
                    AA(Color=C(hsv(self.hue + si * 120, 0.7, 1.0), 235)))
        c.drawString(pill, W / 2 - w / 2, 352, fnt, AA(Color=skia.Color(12, 12, 24)))
        if ph != 'sim':
            # answers
            a = ease_out(min(1, u / 0.15) if ph == 'hold' else 1)
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color=skia.Color(0, 0, 0, int(150 * a))))
            outlined(c, "ANSWERS", W / 2, 760, ANTON, 120, C((255, 220, 80)), sw=14)
            for k, name in enumerate(self.songs):
                vk = (u * self.HOLD - 0.12 * k) / 0.2 if ph == 'hold' else 1
                if vk <= 0: continue
                s = 1 + 0.25 * math.exp(-vk * 4) if vk < 1 else 1
                c.save(); c.translate(W / 2, 900 + k * 130); c.scale(s, s)
                outlined(c, f"{k + 1}. {name}", 0, 0, INTERB, 66, skia.Color(255, 255, 255), sw=10, maxw=980)
                c.restore()
            outlined(c, "How many did you get?", W / 2, 1340, INTERB, 56, C((255, 220, 80)), sw=8)
    HOLD = 1.6

    def audio(self, total_s, song, instrument):
        out = np.zeros(int(SR * (total_s + 2)))
        kinds = ['piano', 'mallet', 'bell']
        for (tn, m, si) in self.notes:
            k = kinds[si % 3]
            s = inst(k, mfreq(m), 0.9, 0.42)
            st = int(tn * SR); out[st:st + len(s)] += s
            # soft landing thump + low octave for body
            n = int(SR * 0.12); tt = np.arange(n) / SR
            out[st:st + n] += 0.18 * np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 40)
            b = inst('mallet', mfreq(m - 24), 0.5, 0.12); out[st:st + len(b)] += b
        # resolve chord on the last note
        st = int(self.t_end * SR); m = self.notes[-1][1]
        ch = sum(inst('mallet', mfreq(m - 12 + iv), 1.8, 0.2) for iv in (0, 4, 7, 12))
        out[st:st + len(ch)] += ch
        return out

# ====================================================================== render
MODES = {'evolve': Evolve, 'stairs': Stairs}

def render(mode, seed, out, meta_path, title_idx=None):
    rng = np.random.default_rng(seed)
    m = MODES[mode](rng, title_idx)
    n_sim = m.simulate()
    if not n_sim: raise SystemExit('simulation failed')
    m.setup()
    HOLD = int(getattr(m, 'HOLD', 0.5) * FPS) if mode == 'stairs' else int(0.45 * FPS)
    BACK = int(0.35 * FPS)
    total = n_sim + HOLD + BACK; dur = total / FPS
    song = EVO_SONGS[int(rng.integers(len(EVO_SONGS)))]
    instrument = ['mallet', 'bell', 'piano'][int(rng.integers(3))]

    first = skia.Surface(W, H); m.frame(first.getCanvas(), 0, 'sim', 0); first_img = first.makeImageSnapshot()
    def frame(f, c):
        if f < n_sim: m.frame(c, f, 'sim', 0)
        elif f < n_sim + HOLD: m.frame(c, f, 'hold', (f - n_sim) / max(HOLD - 1, 1))
        else:
            u = (f - n_sim - HOLD) / max(BACK - 1, 1)
            m.frame(c, f, 'hold', 1.0)
            p = skia.Paint(); p.setAlphaf(ease_io(u)); c.drawImage(first_img, 0, 0, SAMP, p)

    # audio
    a = m.audio(dur, song, instrument)
    L = int(SR * dur); a = a[:L]
    st = int((n_sim + HOLD) / FPS * SR); n2 = L - st
    if n2 > 10:
        tt = np.arange(n2) / SR
        wn = np.convolve(np.random.default_rng(seed).standard_normal(n2), np.ones(40) / 40, mode='same')
        a[st:] += 0.5 * wn * np.sin(np.pi * tt / tt[-1])
    a = np.tanh(a * 1.15) * 0.85
    fo = int(0.02 * SR); a[-fo:] *= np.linspace(1, 0, fo)
    wav = out + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
    tmp = out + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast',
                          '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    for f in range(total):
        frame(f, surf.getCanvas())
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out); os.remove(wav)

    # ---- metadata
    if mode == 'evolve':
        A, Z = m.a_word, m.z_word
        titles = [f"{A} to {Z} evolution 🤯 (wait for the end)",
                  f"Every merge evolves... {A} → {Z} 😳",
                  f"Can a {A.lower()} become a {Z.lower()}? 🤯",
                  f"{A} → {Z} in {m.T} merges 😱",
                  f"Merge until it becomes a {Z.lower()} 🤯",
                  f"Guess the final form 👀 ({A} evolution)",
                  f"{A} evolution but it gets out of hand 😭",
                  f"From {A.lower()} to {Z.lower()} 🤯 merge simulation"]
        desc = (f"Two of the same merge into the next stage: {A} → ... → {Z}. Did you guess the final form? 👀\n\n"
                "Satisfying merge simulations, new one every day. Subscribe for the next evolution!\n\n"
                "#simulation #satisfying #evolution #merge #oddlysatisfying #shorts")
    else:
        titles = ["Guess all 3 songs 🎵 (only 1% can)",
                  "Can you guess all 3 songs? 🎵🤯",
                  "Every step plays a note... guess the songs 🎵",
                  "Guess the 3 songs 👀🎵 (answers at the end)",
                  "Only real ones get all 3 songs 🎵😳",
                  "This stair plays 3 songs 🎵 guess them all",
                  "Guess the song challenge 🎵 (3 songs)",
                  "Bouncing down the stairs plays 3 songs 🎵🤯"]
        desc = ("Every step plays the next note. Can you name all 3 songs before the answers? Comment your score! 🎵\n\n"
                "Satisfying music simulations, new one every day. Subscribe for tomorrow's songs!\n\n"
                "#guessthesong #simulation #satisfying #music #oddlysatisfying #shorts")
    if title_idx is None: title_idx = int(rng.integers(len(titles)))
    title = titles[title_idx % len(titles)] + " #satisfying #simulation #shorts"
    meta = dict(mode=mode, seed=seed, duration=round(dur, 2), title=title[:100], description=desc)
    if mode == 'evolve': meta.update(chain=m.chain_name, song=song, merges=sum(1 for e in m.events if e[1] == 'merge'))
    else: meta.update(songs=m.songs, hero=m.hero)
    with open(meta_path, 'w') as fh: json.dump(meta, fh, ensure_ascii=False, indent=1)
    return meta

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--mode', choices=list(MODES), required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--meta', required=True)
    ap.add_argument('--title-idx', type=int, default=None)
    a = ap.parse_args()
    print(json.dumps(render(a.mode, a.seed, a.out, a.meta, a.title_idx), ensure_ascii=False))
