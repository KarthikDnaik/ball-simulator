#!/usr/bin/env python3
"""Bounce Theory - satisfying ball-simulation Shorts generator.

usage: python3 bounce.py --seed 123 --mode grow|escape|multiply --out v.mp4 --meta v.json
Every video: 1080x1920 @30fps, ~18-35 s, each bounce plays the next note of a public-domain
melody, ends on a payoff (flash + push-in) and loops perfectly back to its first frame.
Requires: pip install skia-python numpy ; ffmpeg on PATH ; Anton + Inter fonts (falls back to default).
"""
import math, sys, os, json, wave, argparse, colorsys, subprocess, random
import numpy as np
import skia

W, H, FPS = 1080, 1920, 30
CX, CY = 540, 960
SR = 44100

# ------------------------------------------------------------------ fonts
def _tf(paths):
    for p in paths:
        if os.path.exists(p):
            return skia.Typeface.MakeFromFile(p)
    return skia.Typeface('Arial', skia.FontStyle.Bold())
ANTON = _tf(['/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf'])
INTER = _tf(['/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'])
INTERB = _tf(['/usr/share/fonts/opentype/inter/Inter-Black.otf'])

# ------------------------------------------------------------------ music (public domain)
MELODIES = {
    'In the Hall of the Mountain King': (
        [59,61,62,64,66,62,66, 65,61,65, 64,60,64, 59,61,62,64,66,62,66,71, 69,66,62,66,69],
        [66,68,70,71,73,70,73, 74,70,74, 73,70,73, 66,68,70,71,73,70,73, 74,70,74, 73]),
    'Für Elise': (
        [76,75,76,75,76,71,74,72,69, 60,64,69,71, 64,68,71,72, 64,76,75,76,75,76,71,74,72,69, 60,64,69,71, 64,72,71,69],
        None),
    'Ode to Joy': (
        [64,64,65,67,67,65,64,62,60,60,62,64,64,62,62, 64,64,65,67,67,65,64,62,60,60,62,64,62,60,60],
        [62,62,64,60,62,64,65,64,60,62,64,65,64,62,60,62,55]),
    'Canon in D': (
        [78,76,74,73,71,69,71,73, 74,73,71,69,67,66,67,64],
        [62,66,69,67,66,62,66,64, 62,59,62,69,67,71,69,67]),
    'Twinkle Twinkle Little Star': (
        [60,60,67,67,69,69,67, 65,65,64,64,62,62,60],
        [67,67,65,65,64,64,62, 67,67,65,65,64,64,62]),
}

def melody_seq(name, n):
    a, b = MELODIES[name]
    base = a + (b or []) + a
    seq, k = [], 0
    while len(seq) < n:
        shift = 12 if (k % 2 == 1 and max(base) < 80) else 0
        seq += [m + shift for m in base]; k += 1
    return seq

def inst(kind, freq, dur=0.6, amp=0.5):
    n = int(SR * dur); t = np.arange(n) / SR
    att = np.minimum(1, t / 0.002)
    if kind == 'mallet':
        s = (np.sin(2*np.pi*freq*t) + 0.35*np.sin(4*np.pi*freq*t)*np.exp(-t*14)
             + 0.25*np.sin(2*np.pi*freq*3.93*t)*np.exp(-t*30) + 0.25*np.sin(np.pi*freq*t)*np.exp(-t*5)) * np.exp(-t*7)
    elif kind == 'bell':
        s = (np.sin(2*np.pi*freq*t)*np.exp(-t*3) + 0.5*np.sin(2*np.pi*freq*2.76*t)*np.exp(-t*6)
             + 0.3*np.sin(2*np.pi*freq*5.4*t)*np.exp(-t*12) + 0.2*np.sin(2*np.pi*freq*8.93*t)*np.exp(-t*20))
    elif kind == 'piano':
        s = sum((0.6 ** (h - 1)) * np.sin(2*np.pi*freq*h*t) * np.exp(-t*(3 + 2*h)) for h in range(1, 7))
    else:  # pluck (Karplus-Strong)
        p = max(2, int(SR / freq)); rng = np.random.default_rng(int(freq))
        buf = rng.uniform(-1, 1, p); s = np.zeros(n)
        for i in range(n):
            s[i] = buf[i % p]
            buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.996
    return amp * s * att

def mfreq(m): return 440 * 2 ** ((m - 69) / 12)

# ------------------------------------------------------------------ draw helpers
def ease_io(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def hsv(h, s=0.85, v=1.0):
    r, g, b = colorsys.hsv_to_rgb((h % 360) / 360, s, v); return (int(r*255), int(g*255), int(b*255))
def C(rgb, a=255): return skia.Color(rgb[0], rgb[1], rgb[2], int(max(0, min(255, a))))
def AA(**k): return skia.Paint(AntiAlias=True, **k)
STROKE = skia.Paint.kStroke_Style

def text_c(c, s, x, y, tf, size, color, scale=1.0):
    f = skia.Font(tf, size); w = f.measureText(s)
    c.save(); c.translate(x, y); c.scale(scale, scale)
    c.drawString(s, -w / 2, 0, f, AA(Color=color)); c.restore()

def draw_ball(c, x, y, r, rgb, glow=True, outline=True):
    if glow:
        c.drawCircle(x, y, r*1.08, AA(Color=C(rgb, 120), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(5, r*0.25))))
    light = tuple(min(255, int(v*0.55 + 115)) for v in rgb); dark = tuple(int(v*0.55) for v in rgb)
    c.drawCircle(x, y, r, AA(Shader=skia.GradientShader.MakeRadial(skia.Point(x - r*0.35, y - r*0.4), r*1.5,
                 [C(light), C(rgb), C(dark)], [0, 0.45, 1])))
    if outline:
        c.drawCircle(x, y, r, AA(Style=STROKE, StrokeWidth=max(3, r*0.07), Color=skia.Color(255, 255, 255)))

def draw_ring(c, x, y, R, rgb, glow_a, sw=12):
    c.drawCircle(x, y, R, AA(Style=STROKE, StrokeWidth=sw*2.2, Color=C(rgb, glow_a),
                 MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22)))
    c.drawCircle(x, y, R, AA(Style=STROKE, StrokeWidth=sw, Color=skia.Color(245, 245, 255)))

# ------------------------------------------------------------------ modes
class Base:
    HOLD, BACK = 0.5, 0.4   # end right on the payoff (long post-payoff tails lost viewers)
    TRIM_START = True       # cut the silent drop before the first hit (hook in the first frame)
    NOTE_GAP, RIPPLES = 0.035, True
    def __init__(self, rng):
        self.rng = rng
        self.hue0 = rng.uniform(0, 360)
        self.events = []  # (t, kind, x, y, hue)
    def hits_before(self, t):
        return self.hit_t[:np.searchsorted(self.hit_t, t, side='right')]

class Grow(Base):
    title = ("EVERY BOUNCE =", "BIGGER + FASTER")
    hook, pill = "Will it fill the circle?", "Wait for 100%..."
    def simulate(self):
        rng = self.rng; R = self.R = 430
        G = rng.uniform(1300, 1700); r = r0 = rng.uniform(20, 26); grow = rng.uniform(3.2, 4.0)
        x, y = CX + rng.uniform(-80, 80), CY - rng.uniform(200, 280)
        vx, vy = rng.choice([-1, 1]) * rng.uniform(380, 620), 0.0
        sub = 16; dt = 1 / (FPS * sub); t = 0; n = 0; fr = []
        while True:
            fr.append((x, y, r, n))
            for _ in range(sub):
                vy += G*dt; x += vx*dt; y += vy*dt; t += dt
                dx, dy = x - CX, y - CY; d = math.hypot(dx, dy)
                if d + r >= R:
                    nx, ny = dx/d, dy/d; vn = vx*nx + vy*ny
                    if vn > 0:
                        vx -= 2*vn*nx; vy -= 2*vn*ny; sp = math.hypot(vx, vy)
                        ns = max(900, min(sp*1.012, 3600)); vx, vy = vx/sp*ns, vy/sp*ns
                        r = min(r + grow, R - 2); n += 1
                        self.events.append((t, 'note', x + nx*r, y + ny*r, self.hue0 + n*9))
                    x, y = CX + nx*(R - r), CY + ny*(R - r)
            if r >= R - 6 or t > 40: break
        fr.append((CX, CY, R - 2, n))
        self.fr = fr; self.t_end = t; self.r0 = r0
        return len(fr)
    def world(self, c, f, ph, u, pulse, since):
        R = self.R
        if ph == 'sim': x, y, r, n = self.fr[f]
        elif ph == 'hold': x, y, r, n = self.fr[-1]
        else:
            ex, ey, er, en = self.fr[-1]; sx, sy, sr, _ = self.fr[0]; e = ease_io(u)
            x, y, r, n = ex + (sx-ex)*e, ey + (sy-ey)*e, er + (sr-er)*e, round(en*(1-e))
        bc = hsv(self.hue0 + n*9)
        c.save(); c.translate(CX, CY); c.scale(pulse, pulse); c.translate(-CX, -CY)
        draw_ring(c, CX, CY, R + 7, bc, 90 + 140*math.exp(-since*9)); c.restore()
        if ph == 'sim':
            for k in range(14, 0, -2):
                if f - k < 0: continue
                px, py, pr, pn = self.fr[f - k]
                c.drawCircle(px, py, pr, AA(Style=STROKE, StrokeWidth=4, Color=C(hsv(self.hue0 + pn*9), 150*(1 - k/15))))
        draw_ball(c, x, y, r, bc)
        fill = 100 if ph == 'hold' else int(((r / (R - 2)) ** 2) * 100)
        self.stats = ("BOUNCES", str(n), "FILLED", f"{fill}%", fill / 100, bc)

class Escape(Base):
    TRIM_START = False  # world() uses absolute time; already hits within ~0.5 s
    title = ("WILL THE BALL", "ESCAPE?")
    hook, pill = "Only one way out...", "Wait for the last ring..."
    def simulate(self):
        rng = self.rng
        for attempt in range(40):
            self.events = []
            nr = int(rng.integers(8, 12)); Rin, Rout = 120, 470
            self.rings = []
            for i in range(nr):
                Rk = Rin + i*(Rout - Rin)/(nr - 1)
                gap = max(math.radians(rng.uniform(34, 46)), 2*math.asin(min(0.99, 30/Rk))*1.5)
                w = (1 if i % 2 == 0 else -1) * rng.uniform(0.7, 1.5)
                self.rings.append([Rk, gap, rng.uniform(0, 2*math.pi), w, None])  # broken time
            br = 16; G = rng.uniform(1100, 1500)
            x, y = CX, CY; vx, vy = rng.uniform(-400, 400), -rng.uniform(100, 300)
            sub = 16; dt = 1/(FPS*sub); t = 0; k = 0; n = 0; fr = []; t_last = None
            while True:
                fr.append((x, y, n, k))
                for _ in range(sub):
                    vy += G*dt; x += vx*dt; y += vy*dt; t += dt
                    if k < nr:
                        Rk, gap, a0, w, _ = self.rings[k]
                        dx, dy = x - CX, y - CY; d = math.hypot(dx, dy)
                        if d + br >= Rk - 5:
                            a = math.atan2(dy, dx); rel = (a - (a0 + w*t)) % (2*math.pi)
                            if rel < gap and (rel*Rk > br and (gap - rel)*Rk > br):
                                self.rings[k][4] = t; k += 1
                                self.events.append((t, 'break', x, y, self.hue0 + (k-1)*28))
                                if k == nr: t_last = t
                            else:
                                nx, ny = dx/d, dy/d; vn = vx*nx + vy*ny
                                if vn > 0:
                                    vx -= 2*vn*nx; vy -= 2*vn*ny; sp = math.hypot(vx, vy)
                                    ns = max(1000, min(sp*1.01, 2300)); vx, vy = vx/sp*ns, vy/sp*ns
                                    n += 1; self.events.append((t, 'note', x + nx*br, y + ny*br, self.hue0 + k*28))
                                x, y = CX + nx*(Rk - 5 - br), CY + ny*(Rk - 5 - br)
                if t_last is not None and t - t_last > 0.7: break
                if t > 38: break
            if t_last is not None and 14 <= t_last <= 28: break
        self.fr = fr; self.t_end = t; self.nr = nr; self.br = br
        return len(fr)
    def world(self, c, f, ph, u, pulse, since):
        t = f / FPS
        if ph == 'sim': x, y, n, k = self.fr[f]
        elif ph == 'hold': x, y, n, k = self.fr[-1]
        else:
            en = self.fr[-1][2]; x, y, _, _ = self.fr[0]; e = ease_io(u)
            n, k = round(en*(1-e)), 0
        tt = min(t, self.t_end)
        for i, (Rk, gap, a0, w, tb) in enumerate(self.rings):
            rgb = hsv(self.hue0 + i*28)
            if ph == 'back':
                s = ease_out((u*1.6 - (self.nr - 1 - i)*0.04))
                if s <= 0: continue
                Rd = Rk * s; alpha = 255*min(1, s)
            elif tb is not None and t >= tb:
                v = (t - tb) / 0.7
                if v < 1:  # shatter: dashed ring expanding + fading
                    p = AA(Style=STROKE, StrokeWidth=8*(1-v)+2, Color=C(rgb, 255*(1-v)),
                           PathEffect=skia.DashPathEffect.Make([18, 26], v*60))
                    c.drawCircle(CX, CY, Rk*(1 + 0.35*ease_out(v)), p)
                continue
            else:
                Rd = Rk; alpha = 255
            ang = math.degrees(a0 + w*(tt if ph != 'back' else 0)); gd = math.degrees(gap)
            oval = skia.Rect(CX - Rd, CY - Rd, CX + Rd, CY + Rd)
            glow = 70 + (150*math.exp(-since*9) if i == k else 0)
            c.drawArc(oval, ang + gd, 360 - gd, False, AA(Style=STROKE, StrokeWidth=20, Color=C(rgb, glow*alpha/255),
                      MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12)))
            c.drawArc(oval, ang + gd, 360 - gd, False, AA(Style=STROKE, StrokeWidth=9, StrokeCap=skia.Paint.kRound_Cap,
                      Color=C(rgb, alpha)))
        bc = hsv(self.hue0 + k*28 + n*3)
        if ph == 'sim':
            for j in range(12, 0, -2):
                if f - j < 0: continue
                px, py, _, _ = self.fr[f - j]
                c.drawCircle(px, py, self.br, AA(Style=STROKE, StrokeWidth=3, Color=C(bc, 150*(1 - j/13))))
        if ph == 'sim' and -60 < x < W + 60 and -60 < y < H + 60:
            draw_ball(c, x, y, self.br, bc)
        elif ph == 'back' and u > 0.55:
            draw_ball(c, x, y, self.br*ease_out((u - 0.55)/0.45), bc)
        if ph == 'hold':
            text_c(c, "ESCAPED!", CX, CY + 50, ANTON, 170, skia.Color(255, 255, 255), 1 + 0.4*math.exp(-u*7))
        left = 0 if ph == 'hold' else (round(self.nr*ease_io(u)) if ph == 'back' else self.nr - k)
        self.stats = ("RINGS LEFT", str(left), "BOUNCES", str(n), 1 - left/self.nr, bc)

class Multiply(Base):
    title = ("EVERY BOUNCE =", "+1 BALL")
    hook, pill = "How many by the end?", "Wait for the end..."
    def simulate(self):
        rng = self.rng; R = self.R = 440; br = self.br = rng.uniform(13, 17)
        G = rng.uniform(1100, 1500); cap = int(rng.integers(140, 230)); self.cap = cap
        balls = [[CX + rng.uniform(-60, 60), CY - 250, rng.choice([-1, 1])*rng.uniform(300, 500), 0.0, 0]]
        sub = 8; dt = 1/(FPS*sub); t = 0; last = -9; fr = []; nb = 0
        while True:
            fr.append((np.array([(b[0], b[1], b[4]) for b in balls]), nb))
            for _ in range(sub):
                t += dt; new = []
                for b in balls:
                    b[3] += G*dt; b[0] += b[2]*dt; b[1] += b[3]*dt
                    dx, dy = b[0] - CX, b[1] - CY; d = math.hypot(dx, dy)
                    if d + br >= R:
                        nx, ny = dx/d, dy/d; vn = b[2]*nx + b[3]*ny
                        if vn > 0:
                            b[2] -= 2*vn*nx; b[3] -= 2*vn*ny; sp = math.hypot(b[2], b[3])
                            ns = max(850, min(sp, 1900)); b[2], b[3] = b[2]/sp*ns, b[3]/sp*ns
                            nb += 1
                            cool = max(0.07, 0.75*math.exp(-t/6.5))
                            if t - last >= cool and len(balls) + len(new) < cap:
                                last = t; a = rng.uniform(0.35, 0.9)*rng.choice([-1, 1])
                                ca, sa = math.cos(a), math.sin(a)
                                idx = len(balls) + len(new)
                                new.append([b[0], b[1], b[2]*ca - b[3]*sa, b[2]*sa + b[3]*ca, idx])
                                self.events.append((t, 'note', b[0] + nx*br, b[1] + ny*br, self.hue0 + idx*7))
                        b[0], b[1] = CX + nx*(R - br), CY + ny*(R - br)
                balls += new
            if len(balls) >= cap or t > 30: break
        self.fr = fr; self.t_end = t; self.final = len(balls)
        return len(fr)
    def world(self, c, f, ph, u, pulse, since):
        R = self.R
        if ph == 'sim': pts, nb = self.fr[f]; cnt = len(pts)
        else:
            pts, nb = self.fr[-1]; cnt = len(pts)
            if ph == 'back':
                e = ease_io(u); s0 = self.fr[0][0][0]
                pts = pts.copy(); pts[:, 0] += (s0[0] - pts[:, 0])*e; pts[:, 1] += (s0[1] - pts[:, 1])*e
                cnt = max(1, round(cnt*(1 - e) + e)); nb = round(nb*(1 - e))
        bc = hsv(self.hue0 + (cnt - 1)*7)
        c.save(); c.translate(CX, CY); c.scale(pulse, pulse); c.translate(-CX, -CY)
        draw_ring(c, CX, CY, R + 7, bc, 90 + 140*math.exp(-since*9)); c.restore()
        many = len(pts) > 40
        order = range(len(pts)) if ph != 'back' else range(len(pts) - 1, -1, -1)
        for i in order:
            px, py, idx = pts[i]
            if ph == 'back' and idx > 0 and u > 0.92: continue
            draw_ball(c, px, py, self.br, hsv(self.hue0 + idx*7), glow=not many, outline=True)
        self.stats = ("BALLS", str(cnt), "BOUNCES", str(nb), cnt / self.cap, bc)



class Duo(Base):
    HOLD, BACK = 0.8, 0.4   # let the final FAAAH land, then snap back
    title = ("EVERY TIME THEY TOUCH =", "FAAAH!")
    hook, pill = "Watch them touch...", "Wait for the last one..."
    def simulate(self):
        rng = self.rng; R = self.R = 430
        for attempt in range(30):
            self.events = []
            G = rng.uniform(1200, 1500); r = 36.0; grow = rng.uniform(9, 12) * (1 if attempt == 0 else (0.85 + 0.3*rng.random()))
            A = [CX - 150, CY - 150, rng.uniform(250, 450), 0.0]; B = [CX + 150, CY - 60, -rng.uniform(250, 450), 0.0]
            sub = 16; dt = 1/(FPS*sub); t = 0; n = 0; fr = []; cool = 0
            while True:
                fr.append(((A[0], A[1]), (B[0], B[1]), r, n))
                for _ in range(sub):
                    t += dt
                    for b in (A, B):
                        b[3] += G*dt; b[0] += b[2]*dt; b[1] += b[3]*dt
                        dx, dy = b[0] - CX, b[1] - CY; d = math.hypot(dx, dy)
                        if d + r >= R:
                            nx, ny = dx/d, dy/d; vn = b[2]*nx + b[3]*ny
                            if vn > 0:
                                b[2] -= 2*vn*nx; b[3] -= 2*vn*ny; sp = math.hypot(b[2], b[3])
                                ns = max(800, min(sp*1.01, 2600)); b[2], b[3] = b[2]/sp*ns, b[3]/sp*ns
                                self.events.append((t, 'note', b[0] + nx*r, b[1] + ny*r, self.hue0 + n*20))
                            b[0], b[1] = CX + nx*(R - r), CY + ny*(R - r)
                    dx, dy = B[0] - A[0], B[1] - A[1]; d = math.hypot(dx, dy) or 1e-6
                    if d < 2*r:
                        nx, ny = dx/d, dy/d
                        rel = (A[2] - B[2])*nx + (A[3] - B[3])*ny
                        if rel > 0:
                            A[2] -= rel*nx; A[3] -= rel*ny; B[2] += rel*nx; B[3] += rel*ny
                            for b in (A, B):
                                sp = math.hypot(b[2], b[3]); ns = max(700, sp); b[2], b[3] = b[2]/sp*ns, b[3]/sp*ns
                            if t - cool > 0.12:
                                n += 1; cool = t; r = min(r + grow, R/2 - 2)
                                self.events.append((t, 'faah', (A[0] + B[0])/2, (A[1] + B[1])/2, self.hue0 + n*20))
                        ov = 2*r - d
                        A[0] -= nx*ov/2; A[1] -= ny*ov/2; B[0] += nx*ov/2; B[1] += ny*ov/2
                if r >= R/2 - 4 or t > 36: break
            if 16 <= t <= 30: break
        fr.append(((CX - R/2 + 2, CY), (CX + R/2 - 2, CY), R/2 - 2, n))
        self.fr = fr; self.t_end = t; self.r0 = 36.0
        return len(fr)
    def world(self, c, f, ph, u, pulse, since):
        R = self.R; t = f / FPS
        if ph == 'sim': a, b, r, n = self.fr[f]
        elif ph == 'hold': a, b, r, n = self.fr[-1]
        else:
            (ea, eb, er, en) = self.fr[-1]; (sa, sb, sr, _) = self.fr[0]; e = ease_io(u)
            a = (ea[0] + (sa[0]-ea[0])*e, ea[1] + (sa[1]-ea[1])*e); b = (eb[0] + (sb[0]-eb[0])*e, eb[1] + (sb[1]-eb[1])*e)
            r = er + (sr - er)*e; n = round(en*(1 - e))
        ca, cb = hsv(self.hue0), hsv(self.hue0 + 180)
        # screen-shake on touches
        shake = 0
        for ev in reversed(self.events):
            if ev[1] != 'faah' or ev[0] > t: continue
            v = t - ev[0]
            if v < 0.25: shake = 14*(1 - v/0.25)
            break
        if ph == 'sim' and shake:
            c.translate(math.sin(t*90)*shake, math.cos(t*77)*shake)
        c.save(); c.translate(CX, CY); c.scale(pulse, pulse); c.translate(-CX, -CY)
        draw_ring(c, CX, CY, R + 7, hsv(self.hue0 + n*20), 90 + 140*math.exp(-since*9)); c.restore()
        if ph == 'sim':
            for k in range(12, 0, -3):
                if f - k < 0: continue
                pa, pb, pr, _ = self.fr[f - k]
                c.drawCircle(pa[0], pa[1], pr, AA(Style=STROKE, StrokeWidth=4, Color=C(ca, 140*(1 - k/13))))
                c.drawCircle(pb[0], pb[1], pr, AA(Style=STROKE, StrokeWidth=4, Color=C(cb, 140*(1 - k/13))))
        draw_ball(c, a[0], a[1], r, ca); draw_ball(c, b[0], b[1], r, cb)
        # FAAAH! pop text at each touch
        if ph == 'sim':
            for ev in self.events:
                if ev[1] != 'faah' or ev[0] > t: continue
                v = (t - ev[0]) / 0.7
                if v >= 1: continue
                rot = ((ev[0]*997) % 30) - 15
                c.save(); c.translate(ev[2], ev[3] - 40 - 60*ease_out(v)); c.rotate(rot)
                sc = 0.6 + 0.6*ease_out(min(1, v*4))
                text_c(c, "FAAAH!", 0, 0, ANTON, 110, skia.Color(255, 255, 255, int(255*(1 - v**2))), sc)
                c.restore()
        if ph == 'hold':
            text_c(c, "FAAAAAH!!", CX, CY + 50, ANTON, 190, skia.Color(255, 255, 255), 1 + 0.4*math.exp(-u*7))
        size = 100 if ph == 'hold' else int(100 * (r - self.r0) / (R/2 - 2 - self.r0))
        self.stats = ("TOUCHES", str(n), "SIZE", f"{max(0, size)}%", max(0, size)/100, hsv(self.hue0 + n*20))

TEAMS = [(('RED', (255, 70, 85)), ('BLUE', (60, 140, 255))),
         (('GREEN', (60, 220, 120)), ('PURPLE', (170, 90, 255))),
         (('ORANGE', (255, 150, 40)), ('CYAN', (40, 220, 235))),
         (('PINK', (255, 90, 190)), ('YELLOW', (255, 215, 50)))]

class ColorWar(Base):
    TRIM_START = False  # world() uses absolute time; already hits within ~0.5 s
    hook, pill = "Pick a side...", "Comment your color..."
    NOTE_GAP, RIPPLES = 0.11, False
    N, X0, Y0, S = 24, 120, 540, 840
    DUR = 24.0
    def simulate(self):
        rng = self.rng
        (self.na, self.ca), (self.nb, self.cb) = TEAMS[int(rng.integers(len(TEAMS)))]
        self.title = (f"{self.na} vs {self.nb}", "WHO WINS?")
        N, S = self.N, self.S; ts = S / N; self.ts = ts
        for attempt in range(12):
            if self._run(rng, N, S, ts): break
        return len(self.fr)
    def _run(self, rng, N, S, ts):
        self.events = []
        g = np.zeros((N, N), np.int8); g[:, N//2:] = 1          # g[row, col]; 0 = A owns, 1 = B owns
        self.g0 = g.copy()
        br = 13; self.br = br; sp = rng.uniform(1050, 1250)
        def v():
            a = rng.uniform(0.3, 1.2) * rng.choice([-1, 1]) + (0 if rng.random() < .5 else math.pi)
            q = sp * rng.uniform(0.82, 1.18)
            return [q*math.cos(a), q*math.sin(a)]
        balls = [[S*0.25, S*0.3] + v() + [0], [S*0.75, S*0.7] + v() + [1], [S*0.25, S*0.7] + v() + [0], [S*0.75, S*0.3] + v() + [1]]
        for b in balls: b.append(math.hypot(b[2], b[3]))
        self.start = [(b[0], b[1]) for b in balls]
        sub = 8; dt = 1/(FPS*sub); t = 0; fr = []
        boosts = sorted([rng.uniform(7, 10), rng.uniform(13, 16)]); self.boosts = []
        while t < self.DUR:
            if boosts and t >= boosts[0]:
                boosts.pop(0); lose = 0 if (g == 0).mean() < 0.5 else 1
                lose = lose if rng.random() < 0.7 else 1 - lose
                q = sp * rng.uniform(1.0, 1.15)
                a = rng.uniform(0, 2*math.pi)
                own = np.argwhere(g == lose); rc = own[int(rng.integers(len(own)))]
                balls.append([(rc[1] + .5)*ts, (rc[0] + .5)*ts, q*math.cos(a), q*math.sin(a), lose, q])
                self.boosts.append((t, lose))
                self.events.append((t, 'break', self.X0 + (rc[1] + .5)*ts, self.Y0 + (rc[0] + .5)*ts, lose))
            fr.append((g.copy(), [(b[0], b[1], b[4]) for b in balls]))
            for _ in range(sub):
                t += dt
                for b in balls:
                    b[0] += b[2]*dt; b[1] += b[3]*dt
                    for k in range(8):
                        a = k * math.pi / 4
                        px, py = b[0] + br*math.cos(a), b[1] + br*math.sin(a)
                        ci, ri = int(px // ts), int(py // ts)
                        if 0 <= ci < N and 0 <= ri < N and g[ri, ci] != b[4]:
                            g[ri, ci] = b[4]
                            if abs(math.cos(a)) > abs(math.sin(a)): b[2] = -b[2]
                            else: b[3] = -b[3]
                            b[2] += rng.uniform(-25, 25); b[3] += rng.uniform(-25, 25)
                            m0 = math.hypot(b[2], b[3]); q = b[5]; b[2], b[3] = b[2]/m0*q, b[3]/m0*q
                            self.events.append((t, 'note', self.X0 + (ci + .5)*ts, self.Y0 + (ri + .5)*ts,
                                                0 if b[4] == 0 else 1))
                    if b[0] < br: b[0], b[2] = br, abs(b[2])
                    if b[0] > S - br: b[0], b[2] = S - br, -abs(b[2])
                    if b[1] < br: b[1], b[3] = br, abs(b[3])
                    if b[1] > S - br: b[1], b[3] = S - br, -abs(b[3])
        self.fr = fr; self.t_end = t
        return abs(float((g == 0).mean()) - 0.5) >= 0.07
    def world(self, c, f, ph, u, pulse, since):
        N, ts, X0, Y0 = self.N, self.ts, self.X0, self.Y0
        g, pos = self.fr[min(f, len(self.fr) - 1)]
        if ph == 'back':
            e = ease_io(u); g = g.copy()
            cols = np.arange(N)
            sweep = int(e * (N + 2))
            for col in range(min(sweep, N)):  # wave from the centre outwards back to the start split
                pass
            d = np.abs(cols - (N - 1) / 2)
            mask = d[None, :] >= (1 - e) * (N / 2 + 1) - 1
            g = np.where(mask, self.g0, g)
            pos = [(p[0] + (s[0] - p[0])*e, p[1] + (s[1] - p[1])*e, p[2], 1) for p, s in zip(pos, self.start)] + \
                  [(p[0], p[1], p[2], 1 - e) for p in pos[len(self.start):]]
        da = tuple(int(v*0.30) for v in self.ca); db = tuple(int(v*0.30) for v in self.cb)
        la = tuple(int(v*0.55) for v in self.ca); lb_ = tuple(int(v*0.55) for v in self.cb)
        c.drawRect(skia.Rect(X0 - 14, Y0 - 14, X0 + self.S + 14, Y0 + self.S + 14),
                   AA(Color=skia.Color(255, 255, 255, 40), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 16)))
        pa, pb = AA(Color=C(la)), AA(Color=C(lb_))
        ia, ib = AA(Color=C(da)), AA(Color=C(db))
        for r in range(N):
            for col in range(N):
                x, y = X0 + col*ts, Y0 + r*ts
                own = g[r, col]
                c.drawRect(skia.Rect(x, y, x + ts, y + ts), pa if own == 0 else pb)
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x + 3, y + 3, x + ts - 3, y + ts - 3), 5, 5), ia if own == 0 else ib)
        # flash recently flipped tiles
        if ph == 'sim':
            t = f / FPS
            for e_ in reversed(self.events):
                if e_[0] > t: continue
                v = (t - e_[0]) / 0.25
                if v >= 1: break
                col = self.ca if e_[4] == 0 else self.cb
                x, y = e_[2] - ts/2, e_[3] - ts/2
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x + 2, y + 2, x + ts - 2, y + ts - 2), 6, 6), AA(Color=C(col, 255*(1 - v))))
        c.drawRect(skia.Rect(X0, Y0, X0 + self.S, Y0 + self.S), AA(Style=STROKE, StrokeWidth=8, Color=skia.Color(245, 245, 255)))
        for p in pos:
            bx, by, tm = p[:3]; sc = p[3] if len(p) > 3 else 1
            if sc <= 0.02: continue
            col = self.ca if tm == 0 else self.cb
            c.drawCircle(X0 + bx, Y0 + by, (self.br + 9)*sc, AA(Color=C(col, 230), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8)))
            draw_ball(c, X0 + bx, Y0 + by, (self.br + 3)*sc, tuple(min(255, int(v*0.35 + 170)) for v in col))
        if ph == 'sim':
            t = f / FPS
            for bt_, tm in self.boosts:
                v = (t - bt_) / 1.3
                if 0 <= v < 1:
                    nm, col = (self.na, self.ca) if tm == 0 else (self.nb, self.cb)
                    a = 255 * min(1, (1 - v) * 3)
                    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(CX - 330, Y0 + 40, CX + 330, Y0 + 170), 30, 30), AA(Color=skia.Color(8, 8, 16, int(a*0.85))))
                    text_c(c, f"+1 {nm} BALL!", CX, Y0 + 135, ANTON, 96, C(col, a), 1 + 0.3*math.exp(-v*12))
        share = float((g == 0).mean())
        pa_, pb_ = round(share*100), 100 - round(share*100)
        if ph == 'hold':
            win, wc = (self.na, self.ca) if pa_ >= pb_ else (self.nb, self.cb)
            c.drawRect(skia.Rect(X0, Y0 + self.S/2 - 130, X0 + self.S, Y0 + self.S/2 + 110), AA(Color=skia.Color(8, 8, 16, 200)))
            text_c(c, f"{win} WINS!", CX, Y0 + self.S/2 + 50, ANTON, 160, C(wc), 1 + 0.4*math.exp(-u*7))
        self.stats = (self.na, f"{pa_}%", self.nb, f"{pb_}%", share, self.ca, C(self.cb), C(self.ca))

class ShrinkSquare(Base):
    title = ("BOUNCING SQUARE BUT", "THE BORDER SHRINKS")
    hook, pill = "Will it get trapped?", "Wait for it..."
    def simulate(self):
        rng = self.rng
        s = self.s = rng.uniform(70, 90)
        for attempt in range(30):
            self.events = []
            L0 = 430.0; L = L0; d = rng.uniform(5.5, 8.5); sp = rng.uniform(650, 800)
            a = rng.uniform(0.6, 0.95)
            x, y = rng.uniform(-150, 150), rng.uniform(-150, 150)
            vx, vy = sp*math.cos(a)*rng.choice([-1, 1]), sp*math.sin(a)*rng.choice([-1, 1])
            sub = 16; dt = 1/(FPS*sub); t = 0; n = 0; fr = []
            while True:
                fr.append((x, y, L, n))
                for _ in range(sub):
                    t += dt; x += vx*dt; y += vy*dt; lim = L - s/2 - 6
                    hit = None
                    if abs(x) > lim: x = math.copysign(lim, x); vx = -vx; hit = (math.copysign(L, x), y)
                    if abs(y) > lim: y = math.copysign(lim, y); vy = -vy; hit = (x, math.copysign(L, y))
                    if hit:
                        n += 1; L = max(s/2 + 6, L - d)
                        k = min(1.015, 3200 / max(1, math.hypot(vx, vy))); vx *= k; vy *= k
                        self.events.append((t, 'note', CX + hit[0], CY + hit[1], self.hue0 + n*8))
                        lim = L - s/2 - 6; x = max(-lim, min(lim, x)); y = max(-lim, min(lim, y))
                if L <= s/2 + 6.5 or t > 40: break
            if 16 <= t <= 28: break
            d *= t / 22  # retune shrink speed toward ~22 s
        fr.append((0, 0, s/2 + 6, n))
        self.fr = fr; self.t_end = t; self.L0 = 430.0
        return len(fr)
    def world(self, c, f, ph, u, pulse, since):
        s = self.s
        if ph == 'sim': x, y, L, n = self.fr[f]
        elif ph == 'hold': x, y, L, n = self.fr[-1]
        else:
            e = ease_io(u); ex, ey, eL, en = self.fr[-1]; sx, sy, sL, _ = self.fr[0]
            x, y, L, n = ex + (sx-ex)*e, ey + (sy-ey)*e, eL + (sL-eL)*e, round(en*(1-e))
        bc = hsv(self.hue0 + n*8)
        Lp = L * pulse
        rr = skia.RRect.MakeRectXY(skia.Rect(CX - Lp, CY - Lp, CX + Lp, CY + Lp), 14, 14)
        c.drawRRect(rr, AA(Style=STROKE, StrokeWidth=26, Color=C(bc, 90 + 140*math.exp(-since*9)),
                    MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22)))
        c.drawRRect(rr, AA(Style=STROKE, StrokeWidth=12, Color=skia.Color(245, 245, 255)))
        if ph == 'sim':
            for k in range(14, 0, -2):
                if f - k < 0: continue
                px, py, _, pn = self.fr[f - k]
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(CX + px - s/2, CY + py - s/2, CX + px + s/2, CY + py + s/2), 10, 10),
                            AA(Style=STROKE, StrokeWidth=4, Color=C(hsv(self.hue0 + pn*8), 150*(1 - k/15))))
        r = skia.Rect(CX + x - s/2, CY + y - s/2, CX + x + s/2, CY + y + s/2)
        c.drawRRect(skia.RRect.MakeRectXY(r.makeOutset(4, 4), 12, 12), AA(Color=C(bc, 130), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
        light = tuple(min(255, int(v*0.55 + 115)) for v in bc); dark = tuple(int(v*0.55) for v in bc)
        c.drawRRect(skia.RRect.MakeRectXY(r, 10, 10), AA(Shader=skia.GradientShader.MakeLinear(
            [skia.Point(r.left(), r.top()), skia.Point(r.right(), r.bottom())], [C(light), C(bc), C(dark)], [0, 0.5, 1])))
        c.drawRRect(skia.RRect.MakeRectXY(r, 10, 10), AA(Style=STROKE, StrokeWidth=5, Color=skia.Color(255, 255, 255)))
        if ph == 'hold':
            text_c(c, "TRAPPED!", CX, CY + 210 + 60, ANTON, 150, skia.Color(255, 255, 255), 1 + 0.4*math.exp(-u*7))
        size = round(100 * (L - s/2 - 6) / (self.L0 - s/2 - 6))
        self.stats = ("BOUNCES", str(n), "SPACE LEFT", f"{max(0, size)}%", 1 - max(0, size)/100, bc)

MODES = {'grow': Grow, 'escape': Escape, 'multiply': Multiply, 'colorwar': ColorWar, 'shrink': ShrinkSquare, 'duo': Duo}

# ------------------------------------------------------------------ render
def render(mode, seed, out, meta_path, title_idx=None):
    rng = np.random.default_rng(seed)
    m = MODES[mode](rng)
    n_sim = m.simulate()
    hits0 = sorted(e[0] for e in m.events if e[1] in ('note', 'break', 'faah'))
    skip = int(max(0, hits0[0] - 0.25) * FPS) if (m.TRIM_START and hits0) else 0
    if skip:
        m.fr = m.fr[skip:]; n_sim -= skip; dt0 = skip / FPS
        m.events = [(e[0] - dt0,) + tuple(e[1:]) for e in m.events]
        if hasattr(m, 't_end'): m.t_end -= dt0
    m.hit_t = np.array([e[0] for e in m.events if e[1] in ('note', 'break', 'faah')])
    HOLD, BACK = int(m.HOLD*FPS), int(m.BACK*FPS)
    total = n_sim + HOLD + BACK; dur = total / FPS
    t_end = n_sim / FPS
    song = list(MELODIES)[int(rng.integers(len(MELODIES)))]
    instrument = ['mallet', 'bell', 'piano', 'pluck'][int(rng.integers(4))]
    accent = [(255, 210, 63), (90, 230, 255), (255, 120, 200), (140, 255, 140)][int(rng.integers(4))]
    bgh = rng.uniform(220, 290)
    bg = skia.Surface(W, H); bc_ = bg.getCanvas(); bc_.clear(skia.Color(8, 8, 16))
    bc_.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(CX, CY), 1100,
                 [C(hsv(bgh, 0.55, 0.22)), skia.Color(8, 8, 16)])))
    bg_img = bg.makeImageSnapshot()

    def frame(f, c):
        t = f / FPS
        if f < n_sim: ph, u = 'sim', 0
        elif f < n_sim + HOLD: ph, u = 'hold', (f - n_sim) / HOLD
        else: ph, u = 'back', (f - n_sim - HOLD) / (BACK - 1)
        hits = m.hits_before(min(t, t_end))
        since = (t - hits[-1]) if len(hits) and ph == 'sim' else 9
        pulse = 1 + 0.018*math.exp(-since*14)*math.cos(since*30)
        c.drawImage(bg_img, 0, 0)
        cam = 1 + 0.05*ease_io(min(f / n_sim, 1))
        if ph == 'hold': cam += 0.07*ease_out(u / 0.35)
        elif ph == 'back': cam = 1.12 - 0.12*ease_io(u)
        c.save(); c.translate(CX, CY); c.scale(cam, cam); c.translate(-CX, -CY)
        m.world(c, f, ph, u, pulse, since)
        # hit ripples
        if ph == 'sim' and m.RIPPLES:
            for e in reversed(m.events):
                if e[0] > t: continue
                v = (t - e[0]) / 0.35
                if v >= 1: break
                c.drawCircle(e[2], e[3], 10 + 70*ease_out(v), AA(Style=STROKE, StrokeWidth=6*(1-v)+1, Color=C(hsv(e[4]), 230*(1-v))))
        c.restore()
        la, va, lb, vb, prog, bcol = m.stats[:6]
        vbc = m.stats[6] if len(m.stats) > 6 else skia.Color(255, 255, 255)
        barc = m.stats[7] if len(m.stats) > 7 else C(accent)
        text_c(c, m.title[0], W/2, 250, INTER, 56, skia.Color(255, 255, 255, 215))
        tw = skia.Font(ANTON, 150).measureText(m.title[1])
        text_c(c, m.title[1], W/2, 400, ANTON, 150, C(accent), min(1.0, 960 / tw))
        by = 1570
        box = skia.RRect.MakeRectXY(skia.Rect(200, by - 120, 880, by + 150), 36, 36)
        c.drawRRect(box, AA(Color=skia.Color(255, 255, 255, 18)))
        c.drawRRect(box, AA(Style=STROKE, StrokeWidth=3, Color=skia.Color(255, 255, 255, 60)))
        pop = 1 + 0.12*math.exp(-since*16)
        big = 1 + 0.3*math.exp(-u*8) if ph == 'hold' else 1
        text_c(c, la, 370, by - 55, INTER, 34, skia.Color(255, 255, 255, 160))
        text_c(c, va, 370, by + 70, ANTON, 120, C(accent) if (ph == 'hold' and len(m.stats) < 7) else C(bcol), pop*big)
        text_c(c, lb, 710, by - 55, INTER, 34, skia.Color(255, 255, 255, 160))
        text_c(c, vb, 710, by + 70, ANTON, 120, vbc, pop)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(260, by + 100, 820, by + 116), 8, 8), AA(Color=skia.Color(255, 255, 255, 40)))
        bw = 560*min(1, max(0, prog))
        if bw > 2:
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(260, by + 100, 260 + bw, by + 116), 8, 8), AA(Color=barc))
        ha = 0
        if t < 3.0: ha = 1 - ease_io((t - 2.4) / 0.6)
        if ph == 'back': ha = ease_io((u - 0.5) / 0.5)
        if ha > 0: text_c(c, m.hook, W/2, 1810, INTERB, 60, skia.Color(255, 255, 255, int(255*ha)))
        if 3.4 < t < t_end:
            a = ease_io((t - 3.4) / 0.4); fnt = skia.Font(INTERB, 44); w = fnt.measureText(m.pill)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(W/2 - w/2 - 40, 1752, W/2 + w/2 + 40, 1840), 44, 44),
                        AA(Color=skia.Color(255, 255, 255, int(240*a))))
            c.drawString(m.pill, W/2 - w/2, 1812, fnt, AA(Color=skia.Color(10, 10, 20, int(255*a))))
        if ph == 'hold':
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color=skia.Color(255, 255, 255, int(255*math.exp(-u*10)))))

    # ---- audio
    L = int(SR*dur); out_a = np.zeros(L + SR*2)
    notes = [e for e in m.events if e[1] in ('note', 'break')]
    seq = melody_seq(song, len(notes) + 1)
    last_t = -1; j = 0
    for e in notes:
        if e[0] - last_t < m.NOTE_GAP: continue
        last_t = e[0]; s = inst(instrument, mfreq(seq[j]), 0.7, 0.45); j += 1
        st = int(e[0]*SR); out_a[st:st + len(s)] += s
        if e[1] == 'break':
            n = int(SR*0.4); tt = np.arange(n)/SR
            th = 0.6*np.sin(2*np.pi*(90*tt + 60*(1-np.exp(-tt*10))/10))*np.exp(-tt*9)
            sp = inst('bell', mfreq(seq[j - 1] + 24), 0.5, 0.18)
            out_a[st:st + n] += th; out_a[st:st + len(sp)] += sp
    faahs = [e for e in m.events if e[1] == 'faah']
    if faahs:
        fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'faah.wav')
        with wave.open(fp) as fw:
            fa = np.frombuffer(fw.readframes(fw.getnframes()), np.int16).astype(np.float32) / 32768
        fa = fa / (np.abs(fa).max() + 1e-6)
        track = np.zeros_like(out_a)
        for e in faahs:
            st = int(e[0]*SR); seg = fa[:max(0, len(track) - st)]
            track[st:] = 0; track[st:st + len(seg)] = seg * 0.95
        # duck the melody under the voice
        env = np.convolve(np.abs(track), np.ones(2000)/2000, mode='same')
        out_a = out_a * (1 - 0.55*np.clip(env*4, 0, 1)) + track
        st = int(t_end*SR) + int(0.05*SR)
        big = np.concatenate([fa, np.zeros(int(0.5*SR))]); dl = int(0.13*SR)
        big[dl:dl + len(fa)] += 0.45*fa; big[2*dl:2*dl + len(fa)] += 0.2*fa  # echo, no pitch change
        out_a[st:st + len(big)] += big[:max(0, len(out_a) - st)] * 0.9
    st = int(t_end*SR); n = int(SR*1.6); tt = np.arange(n)/SR
    root = seq[max(0, j - 1)] % 12 + 48
    chord = sum(inst(instrument if instrument != 'pluck' else 'mallet', mfreq(root + iv), 1.6, 0.3) for iv in (0, 12, 15 if song == 'In the Hall of the Mountain King' else 16, 19, 24))
    boom = 0.9*np.sin(2*np.pi*(55*tt + 40*(1-np.exp(-tt*6))/6))*np.exp(-tt*4)
    nz = np.random.default_rng(seed).standard_normal(n)*np.exp(-tt*18)*0.25
    out_a[st:st + n] += chord[:n] + boom + nz
    st2 = int((t_end + HOLD/FPS)*SR); n2 = int(SR*BACK/FPS); tt2 = np.arange(n2)/SR
    wn = np.convolve(np.random.default_rng(seed+1).standard_normal(n2), np.ones(40)/40, mode='same')
    out_a[st2:st2 + n2] += 0.6*wn*np.sin(np.pi*tt2/tt2[-1])
    out_a = np.tanh(out_a[:L]*1.2)*0.85
    fo = int(0.02*SR); out_a[-fo:] *= np.linspace(1, 0, fo)
    wav = out + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out_a*32767).astype(np.int16).tobytes())

    tmp = out + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast',
                          '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp],
                         stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    for f in range(total):
        frame(f, surf.getCanvas())
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out); os.remove(wav)

    # ---- metadata (title formats copied from the genre's most-viewed Shorts)
    short_song = song.replace('In the Hall of the ', '')
    n_hits = len(m.hit_t); nr = getattr(m, 'nr', 0); na, nb_ = getattr(m, 'na', ''), getattr(m, 'nb', '')
    final = getattr(m, 'final', 0)
    titles = {
        'grow': ["Bouncing ball but every time it bounces it gets bigger and faster 🤯",
                 f"Bouncing ball but every bounce plays {short_song} 🎵",
                 f"This ball needed {n_hits} bounces to fill the circle 😳",
                 "Will it fill the whole circle? (Watch the last bounce) 🤯",
                 f"Every bounce = bigger ball 🎵 {short_song} edition",
                 "Tiny ball vs giant circle... who wins? 😳",
                 f"It took exactly {n_hits} bounces 🤯 (I didn't expect that)",
                 "Growing ball but it speeds up every bounce 😵‍💫"],
        'escape': [f"Can the ball escape all {nr} rings? 😳",
                   f"{nr} spinning rings, 1 tiny gap 🤯 Will it escape?",
                   f"Ball escapes {nr} rings to {short_song} 🎵",
                   "Only one way out... can the ball find it? 😳",
                   f"Escape {nr} rings in under 30 seconds? 🤯",
                   "The last ring was the hardest 😭",
                   f"Bouncing ball vs {nr} rotating rings 😳",
                   "Every ring it breaks plays a note 🎵 Will it escape?"],
        'colorwar': [f"{na} vs {nb_} - who will win? 🤯",
                     f"Pong Wars: {na} vs {nb_} 😳",
                     f"Team {na} or team {nb_}? Pick now 👇",
                     f"{na} vs {nb_} but every hit steals a tile 🎵",
                     f"I bet you can't guess the winner: {na} vs {nb_} 😳",
                     f"{na} vs {nb_} territory war 🤯 Who wins?",
                     f"{na} vs {nb_} to {short_song} 🎵",
                     f"The comeback in {na} vs {nb_} 😭"],
        'shrink': ["Bouncing square but the border gets smaller 🤯",
                   f"Every bounce the walls close in 😳 ({n_hits} bounces)",
                   "Will the square get trapped? 😳",
                   f"Shrinking box but every hit plays {short_song} 🎵",
                   "The walls close in on every bounce 🤯",
                   "Bouncing square vs shrinking border... who wins? 😳",
                   f"{n_hits} bounces until the walls close 😵‍💫",
                   "This square has nowhere left to go 😭"],
        'duo': ["Every time they touch... FAAAH 😭",
                "2 balls but every time they touch they get bigger 🤯 FAAAH",
                "Every touch = FAAAH 😭 (I can't stop laughing)",
                "They keep touching and it keeps getting louder 😭 FAAAH",
                f"2 balls, {n_hits} hits, 1 FAAAH ending 😭",
                "Wait for the final FAAAH 😭🤣",
                "Bouncing balls but every hit is FAAAH 🤣",
                "They grow every time they touch... FAAAH 😭"],
        'multiply': ["Multiplying balls inside a circle 🤯",
                     "Every bounce = +1 ball 🤯",
                     f"1 ball became {final} balls 😳",
                     "Guess how many balls by the end? 🤯",
                     f"Every bounce adds a ball 🎵 {short_song} edition",
                     f"From 1 to {final} balls in seconds 😵‍💫",
                     "One ball turns into chaos 🤯",
                     f"Every bounce = +1 ball 🎵 played on {short_song}"],
    }[mode]
    if title_idx is None: title_idx = int(rng.integers(len(titles)))
    title = titles[title_idx % len(titles)] + " #satisfying #simulation #shorts"
    desc = (f"{m.title[0]} {m.title[1]} 🎵 Every hit plays the next note of {song}.\n\n"
            "Satisfying physics simulations made to relax your brain and keep you watching till the end. "
            "New simulation every day. Subscribe so you never miss the ending!\n\n"
            "#simulation #satisfying #physics #bouncingball #oddlysatisfying #shorts")
    meta = dict(mode=mode, seed=seed, song=song, instrument=instrument, duration=round(dur, 2),
                notes=len(notes), title=title[:100], description=desc)
    with open(meta_path, 'w') as fh: json.dump(meta, fh, ensure_ascii=False, indent=1)
    return meta, frame, total, n_sim

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--mode', choices=list(MODES), required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--meta', required=True)
    ap.add_argument('--title-idx', type=int, default=None)
    a = ap.parse_args()
    meta, *_ = render(a.mode, a.seed, a.out, a.meta, a.title_idx)
    print(json.dumps(meta, ensure_ascii=False))
