"""Glass marble run: two glass marbles race a brass track through a lit village and PLAY the song (Karthik's reference, 22 Dec 2026:
"output like the video I sent").  Right marble = melody, left marble = accompaniment. A note only sounds when a marble hits a bar.
The track is a closed loop and lasts exactly one pass of the song, so the Short loops with no cut.

  python3 glassrun.py build  --work W
  python3 glassrun.py render --work W [--start A --end B] [--res 720x1280] [--spp 24]     (resumable)
  python3 glassrun.py final  --work W --out F.mp4 --meta F.json
  python3 glassrun.py check  --work W --video F.mp4        (sound against impact, measured on the finished file)
"""
import os, sys, json, math, argparse, subprocess, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; SR = 48000
XM = os.path.join(HERE, 'assets', 'themes', 'xmas')
V = 5.0; R = 0.21; LANE = 0.46; ZT = 4.2; G = 10.0; T0 = 0.35; LIFT = 0.10; TAU = 0.36
RAIL_DZ = math.sqrt((R + 0.028) ** 2 - 0.13 ** 2)

# ------------------------------------------------------------------ song (public domain, J. Pierpont 1857)
CH = {'B': (47, 54, 63), 'Bb': (46, 53, 62), 'C': (48, 55, 64), 'F': (53, 57, 60), 'G': (55, 59, 65), 'D': (50, 57, 66), 'E': (52, 56, 59), 'Am': (57, 60, 64), 'Cm': (48, 55, 63), 'Fm': (53, 56, 60), 'Dm': (50, 57, 65)}
# melody: (midi, beats); chords per bar ("X" = one hit then a long chrome-rail ride, "X Y" / "X*" = hits on both halves). All loops last exactly 20.0 s.
SONGS = {
 'Jingle Bells': (4, [(76,1),(76,1),(76,2),(76,1),(76,1),(76,2),(76,1),(79,1),(72,1.5),(74,.5),(76,4),(77,1),(77,1),(77,1.5),(77,.5),(77,1),(76,1),(76,1),(76,.5),(76,.5),(76,1),(74,1),(74,1),(76,1),(74,2),(79,2),
    (76,1),(76,1),(76,2),(76,1),(76,1),(76,2),(76,1),(79,1),(72,1.5),(74,.5),(76,4),(77,1),(77,1),(77,1.5),(77,.5),(77,1),(76,1),(76,1),(76,.5),(76,.5),(79,1),(79,1),(77,1),(74,1),(72,4)],
    'C|C|C*|C|F*|C*|D*|G*|C|C|C*|C|F*|C*|G*|C'),
 'Deck the Halls': (4, [(79,1.5),(77,.5),(76,1),(74,1),(72,1),(74,1),(76,1),(72,1),(74,.5),(76,.5),(77,.5),(74,.5),(76,1.5),(74,.5),(72,1),(71,1),(72,2)] * 2 + [(74,1.5),(76,.5),(77,1),(74,1),(76,1.5),(77,.5),(79,1),(74,1),(76,.5),(78,.5),(79,1),(81,.5),(83,.5),(84,1),(83,1),(81,1),(79,2),
    (79,1.5),(77,.5),(76,1),(74,1),(72,1),(74,1),(76,1),(72,1),(81,.5),(81,.5),(81,.5),(81,.5),(79,1.5),(77,.5),(76,1),(74,1),(72,2)],
    'C|C|G C|G C|C|C|G C|G C|G|C|C D|D G|C|C|F C|G C'),
 'We Wish You a Merry Christmas': (3, [(72,1),(72,.5),(74,.5),(72,.5),(71,.5),(69,1),(69,1),(69,1),(74,1),(74,.5),(76,.5),(74,.5),(72,.5),(71,1),(67,1),(67,1),(76,1),(76,.5),(77,.5),(76,.5),(74,.5),(72,1),(69,1),(67,.5),(67,.5),(69,1),(74,1),(71,1),(72,2),(67,1),
    (72,1),(72,1),(72,1),(71,2),(71,1),(72,1),(71,1),(69,1),(67,2),(74,1),(76,1),(74,1),(72,1),(79,1),(67,1),(67,.5),(67,.5),(69,1),(74,1),(71,1),(72,2),(67,1)],
    'C|F|D|G|E|Am|G|C|C|G|D|G|C|C|G|C'),
 'Ode to Joy': (4, [(76,1),(76,1),(77,1),(79,1),(79,1),(77,1),(76,1),(74,1),(72,1),(72,1),(74,1),(76,1),(76,1.5),(74,.5),(74,2),(76,1),(76,1),(77,1),(79,1),(79,1),(77,1),(76,1),(74,1),(72,1),(72,1),(74,1),(76,1),(74,1.5),(72,.5),(72,2),
    (74,1),(74,1),(76,1),(72,1),(74,1),(76,.5),(77,.5),(76,1),(72,1),(74,1),(76,.5),(77,.5),(76,1),(74,1),(72,1),(74,1),(67,2),(76,1),(76,1),(77,1),(79,1),(79,1),(77,1),(76,1),(74,1),(72,1),(72,1),(74,1),(76,1),(74,1.5),(72,.5),(72,2)],
    'C|G|C|C G|C|G|C|G C|G C|G C|G E|Am D|C|G|C|G C'),
 'In the Hall of the Mountain King': (8, [(57,1),(59,1),(60,1),(62,1),(64,1),(60,1),(64,2),(63,1),(59,1),(63,2),(62,1),(58,1),(62,2),(57,1),(59,1),(60,1),(62,1),(64,1),(60,1),(64,1),(69,1),(67,1),(64,1),(60,1),(64,1),(67,4),(64,1),(66,1),(68,1),(69,1),(71,1),(68,1),(71,2),(72,1),(68,1),(72,2),(71,1),(68,1),(71,2),(64,1),(66,1),(68,1),(69,1),(71,1),(68,1),(71,2),(72,1),(68,1),(72,2),(71,4)] + [(m + 12, b) for m, b in [(57,1),(59,1),(60,1),(62,1),(64,1),(60,1),(64,2),(63,1),(59,1),(63,2),(62,1),(58,1),(62,2),(57,1),(59,1),(60,1),(62,1),(64,1),(60,1),(64,1),(69,1),(67,1),(64,1),(60,1),(64,1),(67,4),(64,1),(66,1),(68,1),(69,1),(71,1),(68,1),(71,2),(72,1),(68,1),(72,2),(71,1),(68,1),(71,2),(64,1),(66,1),(68,1),(69,1),(71,1),(68,1),(71,2),(72,1),(68,1),(72,2),(71,4)]],
    'Am*|B Bb|Am*|C*|E*|E*|E*|E*|Am*|B Bb|Am*|C*|E*|E*|E*|E*'),
 'Für Elise': (6, [(76,1),(75,1),(76,1),(71,1),(74,1),(72,1),(69,3),(60,1),(64,1),(69,1),(71,3),(64,1),(68,1),(71,1),(72,3),(64,1),(76,1),(75,1),(76,1),(75,1),(76,1),(71,1),(74,1),(72,1),(69,3),(60,1),(64,1),(69,1),(71,3),(64,1),(72,1),(71,1),(69,4),(76,1),(75,1)] * 2, 'Am|Am|E|Am|Am|Am|E|Am|Am|Am|E|Am|Am|Am|E|Am'),
 'Auld Lang Syne': (4, [(72,1.5),(72,.5),(72,1),(76,1),(74,1.5),(72,.5),(74,1),(76,1),(72,1.5),(72,.5),(76,1),(79,1),(81,3),(81,1),(79,1.5),(76,.5),(76,1),(72,1),(74,1.5),(72,.5),(74,1),(76,1),(72,1.5),(69,.5),(69,1),(67,1),(72,3),(81,1),
    (79,1.5),(76,.5),(76,1),(72,1),(74,1.5),(72,.5),(74,1),(81,1),(79,1.5),(76,.5),(76,1),(79,1),(81,3),(81,1),(79,1.5),(76,.5),(76,1),(72,1),(74,1.5),(72,.5),(74,1),(76,1),(72,1.5),(69,.5),(69,1),(67,1),(72,3),(67,1)],
    'C|G|C|F|C|G|F G|C|C|G|C|F|C|G|F G|C'),
}
def fifth():
    """Beethoven, Symphony No. 5, opening (first published 1809). unit = eighth note, 128 units = 20 s, close to concert tempo.
    The famous da-da-da-DUM is played by both marbles together; 'dum' lists the big notes, where the doomsday world drops its meteors."""
    M = []; A = []; u = 0; Cm, G = (48, 55, 63), (43, 59, 65)
    def mot(n, last, low):                       # both marbles, an octave apart
        nonlocal u
        for k, (m, d) in enumerate([(n, 1)] * 3 + [(last, 9)]): M.append((u, m, d)); A.append((u, m - low, (m - low,), d)); u += d
    def run(ns, ch, at):
        nonlocal u
        u0 = u
        for m, d in ns: M.append((u, m, d)); u += d
        for a, c in zip(at, ch): A.append((u0 + a, c[0], c, 4))
    s3 = [(67,1)]*3 + [(63,1)] + [(68,1)]*3 + [(67,1)] + [(75,1)]*3 + [(72,5)]; s4 = [(67,1)]*3 + [(62,1)] + [(68,1)]*3 + [(67,1)] + [(77,1)]*3 + [(74,5)]
    mot(67, 63, 12); mot(65, 62, 12); run(s3, (Cm,) * 3, (3, 7, 11)); run(s4, (G,) * 3, (3, 7, 11))
    run([(79,1),(79,1),(77,1),(75,1),(67,1),(67,1),(65,1),(63,1),(79,1),(79,1),(77,1),(75,4),(72,4),(79,9)], (Cm, Cm, Cm, (53, 56, 60), (43, 55, 59)), (3, 7, 11, 15, 19))
    mot(68, 65, 12); run(s3, (Cm,) * 3, (3, 7, 11)); run(s4, (G,) * 3, (3, 7, 11)); assert u == 128, u
    q = 20.0 / u; return dict(name="Beethoven's 5th Symphony", T=20.0, mel=[(a * q, m, d * q) for a, m, d in M], acc=[(a * q, b, c, d * q) for a, b, c, d in A], q=q, dum=[x * q for x in (3, 15, 35, 51, 67, 75, 87, 107, 123)])
def valkyries():
    """Wagner, Ride of the Valkyries (1856, public domain): 8 bars of 9/8 in 20 s. 'dum' = the long call notes, where meteors land."""
    B, Fs, D, F5, A, A4, C6, As = 71, 66, 74, 78, 81, 69, 85, 82; Bm, Dm, Am, Fm = (47, 54, 62), (50, 57, 66), (45, 57, 64), (42, 58, 61)
    bars = [((B, Fs, B, D, B), Bm), ((D, B, D, F5, D), Bm), ((F5, D, F5, A, A4), Dm), ((D, A4, D, F5, A4), Dm), ((D, A4, D, F5, D), Dm), ((F5, D, F5, A, F5), Dm), ((A, F5, A, C6, 73), Am), ((F5, 73, F5, As, F5), Fm)]
    q = 20.0 / (18 * len(bars)); M = []; AC = []
    for i, (n, ch) in enumerate(bars):
        u = i * 18
        for m, d in zip(n, (3, 1, 2, 6, 6)): M.append((u * q, m, d * q)); u += d
        for k in (0, 6, 12): AC.append(((i * 18 + k) * q, ch[0] if k != 12 else ch[1], ch, 6 * q))
    return dict(name='Ride of the Valkyries', T=20.0, mel=M, acc=AC, q=q, dum=[(i * 18 + 6) * q for i in range(8)] + [138 * q])
def get_song(name):
    if name == 'Ride of the Valkyries': return valkyries()
    if name == "Beethoven's 5th Symphony": return fifth()
    bt, M_, ch = SONGS[name]; tot = sum(d for _, d in M_); bars = ch.split('|'); assert tot == bt * len(bars), (name, tot, bt * len(bars))
    q = 20.0 / tot; b = 0; M = []
    for m, d in M_: M.append((b * q, m, d * q)); b += d
    A = []; bl = bt * q
    for i, c in enumerate(bars):
        two = c.split() if ' ' in c else [c[:-1]] * 2 if c.endswith('*') else [c]
        for j, x in enumerate(two):
            c3 = CH[x]; same = len(two) == 2 and two[0] == two[1] and j == 1
            A.append((i * bl + j * bl / 2, c3[1] if same else c3[0], c3[1:] if same else c3, bl / len(two)))
    return dict(name=name, T=20.0, mel=M, acc=A, q=q)

# ------------------------------------------------------------------ path
class Path:
    def __init__(s, L):
        th = np.linspace(0, 2 * np.pi, 20001); r = 1 + .12 * np.cos(2 * th) + .062 * np.cos(5 * th + .6)
        x, y = r * np.cos(th), r * np.sin(th); d = np.hypot(np.diff(x), np.diff(y)); S = np.r_[0, np.cumsum(d)]; k = L / S[-1]; x, y = x * k, y * k; S = S * k; k = 1.
        s.L = L; g = np.linspace(0, L, 8001); s.g = g
        # start the loop on the straightest stretch, so the opening shot looks down the track at the clock and the tree
        hd = np.unwrap(np.arctan2(np.gradient(np.interp(g, S * k, y * k)), np.gradient(np.interp(g, S * k, x * k)))); w = int(17 / L * 8000)
        turn = [abs(hd[(i + w) % 8000] + (2 * np.pi if i + w >= 8000 else 0) - hd[i]) for i in range(8000)]; o = g[int(np.argmin(turn))]; x, y = np.interp((g + o + 4.5) % L, S, x), np.interp((g + o + 4.5) % L, S, y); S = g
        s.x = np.interp(g, S * k, x * k); s.y = np.interp(g, S * k, y * k)
        s.z = ZT + .35 * np.sin(2 * np.pi * g / L * 2) + .22 * np.sin(2 * np.pi * g / L * 3 + 1)
    def P(s, a, u=0., w=0.):
        a = np.mod(np.asarray(a, float), s.L); p = np.stack([np.interp(a, s.g, q) for q in (s.x, s.y, s.z)], -1)
        t = s.T(a); n = np.stack([-t[..., 1], t[..., 0], 0 * t[..., 0]], -1)          # n = left
        return p + n * np.asarray(u, float)[..., None] + np.array([0, 0, 1.]) * np.asarray(w, float)[..., None]
    def T(s, a):
        e = .03; q = lambda b: np.stack([np.interp(np.mod(b, s.L), s.g, c) for c in (s.x, s.y)], -1)
        d = q(np.asarray(a, float) + e) - q(np.asarray(a, float) - e); d = d / np.linalg.norm(d, axis=-1, keepdims=True)
        return np.concatenate([d, np.zeros(d.shape[:-1] + (1,))], -1)
    def dist(s, x, y): return np.hypot(s.x - x, s.y - y).min()

def lane_events(song):
    """left lane u=+LANE accompaniment, right lane u=-LANE melody -> [(t, dur_to_next)] on a circle of length T"""
    out = {}
    for k, ev in (('L', song['acc']), ('R', song['mel'])):
        t = [e[0] + T0 for e in ev]; n = len(t)
        out[k] = [(t[i], (t[(i + 1) % n] - t[i]) % song['T']) for i in range(n)]
    return out
def height(ev, T, t):
    """marble centre above the bar-contact height at time t (0 exactly at every impact)"""
    t = t % T
    i = max([j for j, e in enumerate(ev) if e[0] <= t + 1e-9], default=len(ev) - 1)
    a, g = ev[i]; x = (t - a) % T
    if g <= 0.9: return .5 * G * x * (g - x)
    v0 = (LIFT + .5 * G * TAU ** 2) / TAU; td = math.sqrt(2 * LIFT / G)
    if x < TAU: return v0 * x - .5 * G * x * x
    if x > g - td: return LIFT - .5 * G * (x - (g - td)) ** 2
    return LIFT

# ------------------------------------------------------------------ geometry helpers
class MB:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.sm = []; s.n = 0
    def add(s, v, f, m=0, smooth=True):
        s.v.append(np.asarray(v, float)); s.f += [tuple(int(i) + s.n for i in q) for q in f]; s.m += [m] * len(f); s.sm += [smooth] * len(f); s.n += len(v)
    def tube(s, pts, r, m=0, n=8, closed=False, cap=True):
        p = np.asarray(pts, float); k = len(p); r = np.broadcast_to(r, (k,))
        t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        up = np.array([0, 0, 1.]) if abs(t[:, 2]).max() < .95 else np.array([.3, .95, .1])
        a = np.cross(t, up); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-12; b = np.cross(a, t)
        an = np.arange(n) / n * 2 * np.pi
        vv = (p[:, None] + r[:, None, None] * (np.cos(an)[None, :, None] * a[:, None] + np.sin(an)[None, :, None] * b[:, None])).reshape(-1, 3)
        f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % k) * n + (j + 1) % n, ((i + 1) % k) * n + j) for i in range(k if closed else k - 1) for j in range(n)]
        if cap and not closed: f += [tuple(range(n))[::-1], tuple((k - 1) * n + j for j in range(n))]
        s.add(vv, f, m)
    def prof(s, rings, m=0, closed=True, smooth=False):
        """rings: (k, n, 3) cross-sections swept along k"""
        q = np.asarray(rings); k, n = q.shape[:2]
        s.add(q.reshape(-1, 3), [(i * n + j, i * n + (j + 1) % n, ((i + 1) % k) * n + (j + 1) % n, ((i + 1) % k) * n + j) for i in range(k if closed else k - 1) for j in range(n)], m, smooth)
    def box(s, c, d, m=0, rot=0., ax=None):
        x, y, z = [q / 2 for q in d]; v = np.array([(a * x, b * y, e * z) for e in (-1, 1) for b in (-1, 1) for a in (-1, 1)])
        if ax is not None: v = v @ np.asarray(ax)
        elif rot: ca, sa = math.cos(rot), math.sin(rot); v = v @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])
        s.add(v + np.asarray(c), [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m, False)
    def lathe(s, prof, c=(0, 0, 0), m=0, n=20, mats=None):
        a = np.arange(n) / n * 2 * np.pi; k = len(prof); c = np.asarray(c, float)
        v = np.array([(r * math.cos(q), r * math.sin(q), z) for r, z in prof for q in a]) + c
        for i in range(k - 1):
            s.add(v[i * n:(i + 2) * n], [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], mats[i] if mats else m)
    def blobs(s, pos, scale, m=0, sub=1, rng=None, jit=0.):
        pos = np.atleast_2d(pos); v, f = ICO[sub]; scale = np.broadcast_to(np.asarray(scale, float), (len(pos), 3)) if np.ndim(scale) != 1 or len(np.atleast_1d(scale)) != len(pos) else np.repeat(np.asarray(scale, float)[:, None], 3, 1)
        nv = len(v); vv = v[None] * scale[:, None]
        if jit: vv = vv * (1 + jit * rng.uniform(-1, 1, (len(pos), nv, 1)))
        s.v.append((vv + pos[:, None]).reshape(-1, 3)); F = (f[None] + (np.arange(len(pos)) * nv)[:, None, None]).reshape(-1, 3) + s.n
        s.f += [tuple(q) for q in F.tolist()]; s.m += [m] * len(F); s.sm += [True] * len(F); s.n += nv * len(pos)
    def obj(s, name, mats, col=None):
        import bpy
        me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(s.v).tolist(), [], s.f)
        for q in mats: me.materials.append(q)
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', s.sm); me.update()
        o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o
def _ico():
    p = (1 + 5 ** .5) / 2; v = np.array([(-1,p,0),(1,p,0),(-1,-p,0),(1,-p,0),(0,-1,p),(0,1,p),(0,-1,-p),(0,1,-p),(p,0,-1),(p,0,1),(-p,0,-1),(-p,0,1)], float)
    f = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    out = {}
    for lv in range(4):
        v = v / np.linalg.norm(v, axis=1, keepdims=True); out[lv] = (v.copy(), np.array(f)); c = {}; V_ = v.tolist(); nf = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in c: c[k] = len(V_); V_.append(((np.array(V_[a]) + np.array(V_[b])) / 2).tolist())
            return c[k]
        for a, b, d in f: x, y, z = mid(a, b), mid(b, d), mid(d, a); nf += [(a, x, z), (b, y, x), (d, z, y), (x, y, z)]
        v, f = np.array(V_), nf
    return out
ICO = _ico()

def fbm(x, y, rng, octv=6, ridged=False):
    out = 0; a = 1.; tot = 0
    for o in range(octv):
        n = 64; g = rng.uniform(-1, 1, (n, n)); fx, fy = x * 2 ** o, y * 2 ** o; ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int); u, w = fx - ix, fy - iy
        u, w = u * u * (3 - 2 * u), w * w * (3 - 2 * w); q = lambda i, j: g[i % n, j % n]
        v = (q(ix, iy) * (1 - u) + q(ix + 1, iy) * u) * (1 - w) + (q(ix, iy + 1) * (1 - u) + q(ix + 1, iy + 1) * u) * w
        out = out + a * ((1 - 2 * abs(v)) if ridged else v); tot += a; a *= .5
    return out / tot

# ------------------------------------------------------------------ scene
def build(work, seed=1, song_name='Jingle Bells', world='xmas'):
    import bpy
    from mathutils import Vector, Matrix
    os.makedirs(work, exist_ok=True); rng = np.random.default_rng(seed)
    song = get_song(song_name); T = song['T']; NF = round(T * FPS); path = Path(V * T); ev = lane_events(song)
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    sc.frame_start = 0; sc.frame_end = NF - 1; sc.render.fps = FPS

    def mat(name, col, metal=0., rough=.5, emis=None, es=0., coat=0., bump=0., bscale=20., var=0.):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs
        I['Base Color'].default_value = (*col, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat
        if emis: I['Emission Color'].default_value = (*emis, 1); I['Emission Strength'].default_value = es; m.cycles.emission_sampling = 'NONE'
        if bump or var:
            tc = nt.nodes.new('ShaderNodeNewGeometry'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = bscale; nz.inputs['Detail'].default_value = 4
            nt.links.new(tc.outputs['Position'], nz.inputs['Vector'])
            if bump:
                bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .05
                nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], I['Normal'])
            if var:
                mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (*[c * (1 - var) for c in col], 1); mx.inputs[2].default_value = (*[min(1, c * (1 + var)) for c in col], 1)
                nt.links.new(nz.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[0], I['Base Color'])
        return m
    gold = mat('gold', (.95, .56, .2), 1, .2); copper = mat('copper', (.62, .26, .1), 1, .3); chrome = mat('chrome', (.86, .88, .95), 1, .12)
    lacq = mat('lacquer', (.006, .012, .014), .3, .16, coat=1.); snow = mat('snow', (.80, .86, .97), 0, .65, bump=.5, bscale=9)
    bulb = mat('bulb', (1, .8, .5), 0, .5, (1, .50, .13), 6); wing = mat('window', (1, .6, .2), 0, .5, (1, .43, .06), 1.35); star = mat('star', (1, .9, .6), 0, .4, (1, .66, .24), 3.2)
    dome = mat('dome', (.9, .75, .5), 0, .2, (1, .62, .26), 1.6, coat=1.); red = mat('ribbon', (.62, .012, .02), 0, .35, coat=.5); wood = mat('redwood', (.17, .022, .018), 0, .6, bump=.6, bscale=5, var=.5)
    brick = mat('stone', (.20, .12, .09), 0, .85, bump=1., bscale=4, var=.7); dark = mat('dark', (.02, .017, .02), 0, .6); green = mat('needles', (.018, .075, .04), 0, .7, bump=1, bscale=35, var=.6)
    nt = brick.node_tree; bt = nt.nodes.new('ShaderNodeTexBrick'); ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); ad = nt.nodes.new('ShaderNodeMath'); cb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(ge.outputs['Position'], sp.inputs[0]); nt.links.new(sp.outputs[0], ad.inputs[0]); nt.links.new(sp.outputs[1], ad.inputs[1]); nt.links.new(ad.outputs[0], cb.inputs[0]); nt.links.new(sp.outputs[2], cb.inputs[1]); nt.links.new(cb.outputs[0], bt.inputs['Vector'])
    bt.inputs['Scale'].default_value = 2.3; bt.inputs['Mortar Size'].default_value = .035; bt.inputs['Color1'].default_value = (.30, .13, .085, 1); bt.inputs['Color2'].default_value = (.13, .085, .075, 1); bt.inputs['Mortar'].default_value = (.035, .03, .035, 1); nt.links.new(bt.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .04; bp.invert = True; nt.links.new(bt.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    bark = mat('bark', (.06, .035, .02), 0, .9); bau_r = mat('bauble_r', (.75, .02, .03), .7, .12, coat=1); bau_g = mat('bauble_g', (1, .65, .2), 1, .12)
    import glassrun_worlds as gw
    if world != 'xmas':
        pal = gw.PALETTE[world]; loc = dict(gold=gold, copper=copper, lacq=lacq, snow=snow, bulb=bulb, dome=dome, star=star, red=red)
        for k_, v_ in pal.items():
            I = loc[k_].node_tree.nodes['Principled BSDF'].inputs
            if 'col' in v_: I['Base Color'].default_value = (*v_['col'], 1)
            if 'rough' in v_: I['Roughness'].default_value = v_['rough']
            if 'metal' in v_: I['Metallic'].default_value = v_['metal']
            if 'emis' in v_: I['Emission Color'].default_value = (*v_['emis'], 1); I['Emission Strength'].default_value = v_['es']; loc[k_].cycles.emission_sampling = 'NONE'
    MATS = [gold, copper, chrome, lacq, snow, bulb, wing, star, dome, red, wood, brick, dark, green, bark, bau_r, bau_g]
    GO, CO, CH, LA, SN, BU, WI, ST, DO, RE, WO, BR, DK, GR, BK, BR_, BG = range(17)

    # ---- track furniture along the whole loop
    S = np.linspace(0, path.L, 700, endpoint=False); one = np.ones_like(S); mb = MB(); BE = .98
    def strip(u, w, hw, hh, m, bev=.02):
        sh = [(-hw, -hh + bev), (-hw, hh - bev), (-hw + bev, hh), (hw - bev, hh), (hw, hh - bev), (hw, -hh + bev), (hw - bev, -hh), (-hw + bev, -hh)]
        mb.prof(np.stack([path.P(S, u + a, w + b) for a, b in sh], 1), m)
    for sd in (1, -1):
        strip(sd * BE, .02, .075, .11, LA)
        for w in (.135, -.02, -.105): strip(sd * (BE - .078), w, .010, .012, GO, .004)
        strip(sd * (BE), .135, .05, .012, GO, .004); strip(sd * BE, -.17, .03, .03, CO, .01)
    # snow lying on the beams
    nlump = 170 if world == 'xmas' else gw.LUMPS[world]
    a = rng.uniform(0, path.L, 170)[:nlump]; sd = rng.choice([-1, 1], 170); L_ = rng.uniform(.08, .34, 170)
    for x, q, l in zip(a, sd, L_):
        t = path.T(x); ang = math.atan2(t[1], t[0]); v, f = ICO[2]; vv = v * np.array([l, .085, .035 + .03 * l]) * (1 + .12 * rng.uniform(-1, 1, (len(v), 1)))
        ca, sa = math.cos(ang), math.sin(ang); mb.add(vv @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]) + path.P(x, q * (BE + .02), .145), f, SN)
    # bars, springs, rails, ties
    bars = []; rails = []
    for k, u0 in (('L', LANE), ('R', -LANE)):
        out = 1 if u0 > 0 else -1; td = math.sqrt(2 * LIFT / G)
        for i, (t, g) in enumerate(ev[k]):
            bars.append((k, i, t, u0)); s0 = V * t
            mb.box(path.P(s0, out * (BE - .13), -.06), (.16, .13, .17), GO, math.atan2(*path.T(s0)[1::-1]))
            mb.box(path.P(s0, out * (BE - .25), -.045), (.05, .16, .05), CO, math.atan2(*path.T(s0)[1::-1]))
            for e in (-.05, .05): mb.blobs(path.P(s0 + e, out * (BE - .2), -.05), .017, DO, 1)
            h = np.linspace(0, 1, 90); an = h * 2 * np.pi * 6.5; ce = path.P(s0, u0, 0.)
            mb.tube(ce + np.stack([.085 * np.cos(an), .085 * np.sin(an), -.055 - .30 * h], 1), .014, GO, 6)
            mb.lathe([(0, -.42), (.11, -.42), (.115, -.37), (0, -.37)], ce, CO, 16)
            if g > .9:
                a0, a1 = V * (t + TAU - .10), V * (t + g - td) ; q = np.linspace(a0, a1, max(8, int((a1 - a0) / .12)))
                w = LIFT + R - RAIL_DZ + .0 * q
                fl = np.clip((a0 + .35 - q) / .35, 0, 1) ** 2 * -.05                      # rail mouth dips to catch the marble
                for e in (-.13, .13): mb.tube(path.P(q, u0 + e, w + fl), .028, CH, 10)
                rails.append((k, a0, a1))
                for x in np.arange(a0 + .35, a1 - .1, .78):
                    wr = LIFT + R - RAIL_DZ
                    mb.tube([path.P(x, u0 - out * .13, wr - .03), path.P(x, u0, wr - .15), path.P(x, u0 + out * .13, wr - .03)], .021, GO, 6)
                    mb.tube([path.P(x, u0 + out * .13, wr - .035), path.P(x, out * (BE - .03), -.07)], .021, GO, 6)
                    mb.tube([path.P(x, u0, wr - .15), path.P(x, u0, wr - .55)], .016, CH, 6); mb.tube([path.P(x, u0, wr - .55), path.P(x, out * BE, wr - .62)], .016, GO, 6)
    # columns, finials, arched brackets
    NC = 34; CS = (np.arange(NC) + .5) * path.L / NC
    for i, x in enumerate(CS):
        for q in (1, -1):
            top = path.P(x, q * (BE + .06), -.12); H = top[2]; b = (top[0], top[1], 0)
            pr = [(.27, 0), (.27, .12), (.20, .2), (.20, .42), (.13, .5), (.13, .62), (.10, .68), (.10, H - 1.15), (.15, H - 1.08), (.15, H - .98), (.115, H - .94), (.115, H - .72), (.17, H - .66), (.21, H - .42), (.17, H - .22), (.24, H - .12), (.24, H), (0, H)]
            mb.lathe(pr, b, 0, 18, [GO, GO, LA, GO, GO, GO, LA, GO, GO, GO, LA, GO, GO, GO, GO, LA, LA])
            f = path.P(x, q * BE, .14); mb.lathe([(.10, -.02), (.12, .03), (.10, .07), (.078, .08)], f, LA, 16); mb.blobs(f + [0, 0, .085], (.075, .075, .06), DO, 2)
            y = path.L / NC; an = np.linspace(0, np.pi, 22)      # copper arch to the next column
            mb.tube(path.P(x + y / 2 - (y / 2 - .1) * np.cos(an), q * (BE + .05), -1.35 + 1.05 * np.sin(an)), .045, CO, 8)
            mb.tube(path.P(x + y / 2 - (y / 2 - .22) * np.cos(an), q * (BE + .05), -1.35 + .92 * np.sin(an)), .018, GO, 6)
            for e in (-1, 1):                                    # scroll
                sp = np.linspace(0, 1, 26); rr = .22 * (1 - .75 * sp); aa = sp * 8
                mb.tube(path.P(x + e * (.36 - rr * np.cos(aa)), q * (BE + .06), -.72 + rr * np.sin(aa)), .022, GO, 6)
    mb.obj('track', MATS)

    # ---- glass bars (own objects: dip + flash on impact)
    gm = bpy.data.materials.new('barglass'); gm.use_nodes = True; nt = gm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (.42, .52, .66, 1); b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = 1; b.inputs['Metallic'].default_value = .15
    oi = nt.nodes.new('ShaderNodeObjectInfo'); sx = nt.nodes.new('ShaderNodeSeparateColor'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = 2.4; mu.inputs[2].default_value = .03
    nt.links.new(oi.outputs['Alpha'], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Emission Strength']); nt.links.new(oi.outputs['Color'], b.inputs['Emission Color'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 3, 3); mp.inputs['Rotation'].default_value = (0, 0, .5); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.; rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .35; rp.color_ramp.elements[1].position = .68; rp.color_ramp.elements[0].color = (.24, .33, .48, 1); rp.color_ramp.elements[1].color = (.72, .82, .95, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs[0]); nt.links.new(nz.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs['Base Color']); gm.cycles.emission_sampling = 'NONE'
    def rounded(w, l, h, r=.07, n=6):
        o = []
        for cx, cy, a0 in ((w/2-r, l/2-r, 0), (-w/2+r, l/2-r, 90), (-w/2+r, -l/2+r, 180), (w/2-r, -l/2+r, 270)):
            for j in range(n + 1): a = math.radians(a0 + 90 * j / n); o.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        k = len(o); P = np.array(o); v = np.concatenate([np.c_[P * .95, np.full(k, z)] if e else np.c_[P, np.full(k, z)] for z, e in ((-h, 1), (-h + .012, 0), (-.012, 0), (0, 1))])
        return v, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(3) for j in range(k)] + [tuple(range(k))[::-1], tuple(3 * k + j for j in range(k))]
    q = MB(); q.add(*rounded(.36, .44, .055)); q.sm = [False] * len(q.f); bo = q.obj('bar', [gm]); bmesh = bo.data; bpy.data.objects.remove(bo)
    def kf(o, path_, val, fr):
        setattr(o, path_, val); o.keyframe_insert(path_, frame=fr)
    for k, i, t, u0 in bars:
        o = bpy.data.objects.new(f'bar_{k}{i}', bmesh); sc.collection.objects.link(o); p = Vector(path.P(V * t, u0 * 1.03, 0.)); tt = path.T(V * t); o.rotation_euler = (0, 0, math.atan2(tt[1], tt[0]))
        f0 = t * FPS; fc_ = gw.FLASH[world][k == 'R']
        for w in (-NF, 0, NF):
            f = f0 + w
            if f < -30 or f > NF + 5: continue
            kf(o, 'color', (*fc_, 0), f - .5); kf(o, 'location', p, f)
            kf(o, 'color', (*fc_, 1), f + .5)
            for j in range(1, 16):
                kf(o, 'location', p + Vector((0, 0, -.055 * math.exp(-j / 4.) * math.sin(j * 1.25))), f + j)
                kf(o, 'color', (*fc_, math.exp(-j / 2.6)), f + .5 + j)
            kf(o, 'location', p, f + 17); kf(o, 'color', (*fc_, 0), f + 17)

    # ---- marbles: clear glass, coloured swirl + gold flakes inside
    gl = bpy.data.materials.new('glass'); gl.use_nodes = True; nt = gl.node_tree; nt.nodes.clear(); O = nt.nodes.new('ShaderNodeOutputMaterial')
    g_ = nt.nodes.new('ShaderNodeBsdfGlass'); g_.inputs['IOR'].default_value = 1.10; g_.inputs['Roughness'].default_value = 0; g_.inputs['Color'].default_value = (.97, .99, 1, 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); mxo = nt.nodes.new('ShaderNodeMath'); mxo.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Shadow Ray'], mxo.inputs[0]); nt.links.new(lp.outputs['Is Diffuse Ray'], mxo.inputs[1]); nt.links.new(mxo.outputs[0], mx.inputs[0]); nt.links.new(g_.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], O.inputs[0])
    ctl = []
    for k, u0, col, c2 in gw.MARBLES[world]:
        e = bpy.data.objects.new('marble_' + k, None); sc.collection.objects.link(e); e.rotation_mode = 'QUATERNION'
        sh = MB(); sh.add(ICO[3][0] * R, ICO[3][1]); so = sh.obj('shell_' + k, [gl]); so.parent = e; so.modifiers.new('s', 'SUBSURF').render_levels = 1
        cm = mat('swirl_' + k, col, .45, .14, col, .12, coat=1.); cm2 = mat('swirl2_' + k, c2, .5, .16, c2, .10)
        core = MB()
        for j, (ph, mm, wd) in enumerate(((0, 0, .132), (np.pi, 0, .132), (np.pi / 2, 1, .08))):
            zz = np.linspace(-1, 1, 40); rr = wd * np.sqrt(np.clip(1 - zz ** 2, 0, 1)) + .003; tw = zz * 1.9 + ph
            gr = []
            for lat in np.linspace(.08, 1, 8): gr.append(np.stack([rr * lat * np.cos(tw + lat * .9), rr * lat * np.sin(tw + lat * .9), zz * .142], 1))
            gr = np.array(gr); n1, n2 = gr.shape[:2]
            core.add(gr.reshape(-1, 3), [(a * n2 + c, a * n2 + c + 1, (a + 1) * n2 + c + 1, (a + 1) * n2 + c) for a in range(n1 - 1) for c in range(n2 - 1)], mm)
        d = rng.normal(size=(26, 3)); d = d / np.linalg.norm(d, axis=1, keepdims=True) * rng.uniform(.10, .175, (26, 1)); core.blobs(d, rng.uniform(.004, .010, 26), 2, 0)
        co = core.obj('core_' + k, [cm, cm2, gold]); co.parent = e; co.modifiers.new('t', 'SOLIDIFY').thickness = .012
        base = Matrix.Rotation(1.1, 3, 'X')
        for f in range(-1, NF + 2):
            t = f / FPS; s0 = V * t; h = height(ev[k], T, t); e.location = path.P(s0, u0, h + R); tt = path.T(s0); ax = Vector((-tt[1], tt[0], 0))
            turns = round(V * T / (2 * math.pi * R) * .30); m3 = Matrix.Rotation(2 * math.pi * turns * t / T, 3, ax) @ Matrix.Rotation(math.atan2(tt[1], tt[0]), 3, 'Z') @ base
            qn = m3.to_quaternion()
            if f > -1 and qn.dot(prev) < 0: qn.negate()
            prev = qn; e.rotation_quaternion = qn; e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
        ctl.append(e)

    # ---- placing helper + real models
    occ = []; AD = os.path.join(HERE, 'assets', 'themes', world); up = np.array([0, 0, 1.]); ih = 0
    def frame_at(s0): t = path.T(s0); return path.P(s0), t, np.array([-t[1], t[0], 0])
    def spot(s0, side, dist, rad):
        for d in np.arange(dist, dist + 6, .4):
            p = path.P(s0, side * d, 0)
            if path.dist(p[0], p[1]) > rad + 1.25 and all(math.hypot(p[0] - a, p[1] - b) > rad + r for a, b, r in occ): occ.append((p[0], p[1], rad)); return p
        return None
    cred = json.load(open(os.path.join(AD, 'credits.json'))); lib = {}; used = []
    def model(role):
        if role in lib: return lib[role]
        m = next(x for x in cred['models'] if x['role'] == role); bf = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(AD, m['file'])); new = [o for o in bpy.data.objects if o not in bf]
        for o in new: o.animation_data_clear()
        bpy.context.view_layer.update(); P = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
        lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = bpy.data.collections.new('M_' + role)
        for o in new:
            for z in list(o.users_collection): z.objects.unlink(o)
            c.objects.link(o)
        for o in new:
            for ms in o.material_slots:
                if ms.material: ms.material.cycles.emission_sampling = 'NONE'
        c.instance_offset = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)); lib[role] = (c, hi - lo); used.append(m); return lib[role]
    def put(role, p, h, face, parent=None, wd=None):
        c, d = model(role); o = bpy.data.objects.new('I_' + role, None); o.instance_type = 'COLLECTION'; o.instance_collection = c; k = h / d.z if wd is None else wd / max(d.x, d.y)
        o.scale = (k,) * 3; o.location = p; o.rotation_euler = (0, 0, face); sc.collection.objects.link(o)
        if parent: o.parent = parent
        return o
    def light(p, e, col=(1, .55, .22), r=.25):
        l = bpy.data.lights.new('p', 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = r; o = bpy.data.objects.new('p', l); o.location = p; sc.collection.objects.link(o); return o

    if world == 'xmas':
        # ---- ground, river, banks
        n = 260; g1 = np.linspace(-46, 46, n); X, Y = np.meshgrid(g1, g1, indexing='ij'); D = np.min([np.hypot(X - a, Y - b) for a, b in zip(path.x[::40], path.y[::40])], 0)
        Z = (fbm(X * .10 + 9, Y * .10 + 5, rng, 5) * 1.1 + .15) * np.clip((D - 1.6) / 5, 0, 1) - .45 * np.clip(1.15 - D, 0, 1)
        gd = MB(); gd.add(np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]); gd.obj('ground', [snow])
        def ground(x, y): i, j = np.clip(((np.array([x, y]) + 46) / 92 * (n - 1)).round().astype(int), 0, n - 1); return float(Z[i, j])
        water = mat('water', (.10, .26, .75), .85, .10, (.0, .05, .30), .10, bump=1., bscale=6.5); water.node_tree.nodes['Bump'].inputs['Distance'].default_value = .22
        rv = MB(); q0 = path.P(S, .62, 0); q1 = path.P(S, -.62, 0); q0[:, 2] = q1[:, 2] = -.12; k = len(S); rv.add(np.r_[q0, q1], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]); rv.obj('river', [water])
        bk = MB(); 
        for q in (1, -1):
            a = np.sort(rng.uniform(0, path.L, 430)); p = path.P(a, q * rng.uniform(.62, .84, 430), 0); p[:, 2] = -.02
            bk.blobs(p, rng.uniform(.11, .24, (430, 3)) * [1, 1, .75], BR, 1, rng, .2); bk.blobs(p + [0, 0, .09], rng.uniform(.12, .23, (430, 3)) * [1, 1, .55], SN, 1, rng, .1)
        bk.obj('banks', MATS)

        # ---- clock gate, big tree, tunnel, train positions (seconds into the loop)
        def frame_at(s0): t = path.T(s0); return path.P(s0), t, np.array([-t[1], t[0], 0])
        cg = MB(); s0 = 11.0; c, t, l = frame_at(s0); c = c + [0, 0, 1.15]; ang = np.linspace(0, 2 * np.pi, 96, endpoint=False)
        ring = lambda r, o=0.: c + r * (np.cos(ang)[:, None] * l + np.sin(ang)[:, None] * np.array([0, 0, 1.])) + t * o
        for r_, o, w, m in ((2.55, 0, .10, GO), (2.55, .34, .10, GO), (2.02, 0, .055, GO), (2.02, .34, .055, GO), (2.28, .17, .13, LA)): cg.tube(ring(r_, o), w, m, 10, closed=True)
        for i in range(12):
            a = i * np.pi / 6; dr = math.cos(a) * l + math.sin(a) * np.array([0, 0, 1.]); cg.tube([c + dr * 2.06 - t * .06, c + dr * 2.5 - t * .06], .05, ST if i % 3 == 0 else GO, 8)
        a = np.arange(60) * np.pi / 30; cg.blobs(c + 2.68 * (np.cos(a)[:, None] * l + np.sin(a)[:, None] * np.array([0, 0, 1.])) - t * .02, .035, BU, 1)
        def gear(cg, ce, r, ax1, ax2, m, teeth=14):
            a = np.linspace(0, 2 * np.pi, 60, endpoint=False); cg.tube(ce + r * (np.cos(a)[:, None] * ax1 + np.sin(a)[:, None] * ax2), r * .13, m, 8, closed=True)
            for i in range(teeth): b = i * 2 * np.pi / teeth; cg.blobs(ce + r * 1.17 * (math.cos(b) * ax1 + math.sin(b) * ax2), r * .085, m, 0)
            for i in range(5): b = i * 2 * np.pi / 5; cg.tube([ce, ce + r * (math.cos(b) * ax1 + math.sin(b) * ax2)], r * .06, m, 6)
            cg.blobs(ce, r * .2, RE, 2)
        up = np.array([0, 0, 1.]); gear(cg, c + l * 1.25 + up * .55, .42, l, up, CO); gear(cg, c + l * 1.62 - up * .10, .24, l, up, GO, 10); cg.tube([c + l * .95 + up * 1.75, c + l * 1.25 + up * .55, c + l * 1.32 - up * .35], .035, GO, 8); cg.blobs(c + l * 1.34 - up * .45, .13, GO, 2)
        for q in (1, -1): cg.tube([c + l * q * 1.9 - up * 1.75, c + l * q * 2.3 - up * c[2]], .13, GO, 10)
        # stone clock-house beside the gate with arched windows and bells
        def tower(p, face, H, w, mbx):
            ca, sa = math.cos(face), math.sin(face); A1 = np.array([ca, sa, 0]); A2 = np.array([-sa, ca, 0]); p = np.array([p[0], p[1], 0.])
            mbx.box(p + up * H / 2, (w, w, H), BR, face)
            for z in (.3, H * .36, H * .68, H): mbx.box(p + up * z, (w + .22, w + .22, .12), BR, face); mbx.box(p + up * (z + .09), (w + .26, w + .26, .07), SN, face)
            mbx.lathe([(w * .86, H + .1), (w * .5, H + .95), (.05, H + 1.9), (0, H + 1.95)], p, SN, 8); mbx.blobs(p + up * (H + 2.05), .12, ST, 1)
            for A, B in ((A1, A2), (A2, A1), (-A1, A2), (-A2, A1)):
                for z in (H * .17, H * .5, H * .82):
                    for o in (-.24, .24):
                        q = p + A * (w / 2 + .012) + B * o * w + up * z; ww, hh = w * .15, w * .30; an = np.linspace(0, np.pi, 9)
                        pts = [q - B * ww / 1 * .8 - up * hh, q + B * ww * .8 - up * hh] + [q + B * ww * .8 * math.cos(x) + up * ww * .9 * math.sin(x) for x in an]
                        mbx.add(pts, [tuple(range(len(pts)))], WI, False); mbx.tube(pts + [pts[0]], .025, GO, 6); mbx.tube([q - up * hh + A * .01, q + up * ww * .9 + A * .01], .014, DK, 5); mbx.box(q - up * (hh + .04) + A * .05, (.12, w * .34, .07), SN, math.atan2(A[1], A[0]))
            for A, B in ((A1, A2), (A2, A1), (-A1, A2), (-A2, A1)): mbx.blobs([p + A * (w / 2 + .1) + B * w * x + up * (H * .68 - .14 - .22 * math.sin((x + .5) * np.pi * 2) ** 2) for x in np.linspace(-.5, .5, 12)], .04, BU, 1)
        p = path.P(s0 + .5, -4.0); occ.append((p[0], p[1], 1.6)); tower(p, math.atan2(t[1], t[0]), 7.2, 2.0, cg)
        p = path.P(s0 + 1.2, 4.9); occ.append((p[0], p[1], 1.5)); tower(p, math.atan2(t[1], t[0]), 5.6, 1.7, cg)
        cg.obj('clock', MATS); light(path.P(s0 - 6, 0, 3.0), 110); light(path.P(s0 - 1.1, 0, 1.7), 60); light(path.P(s0 + 2, -1.6, 1.2), 90)
        for q, hh in ((-1, .9), (-1, 1.6)): put('bell', path.P(s0 - .55, q * 2.75, hh), .75, math.atan2(t[1], t[0]) + 1.57)

        def tree(H, lv, br, lights=True, sub=1, snowy=.8, cs=.052):
            """drooping branch clumps with snow, garland, baubles, star"""
            m = MB(); m.lathe([(H * .035, 0), (H * .02, H * .9)], (0, 0, 0), BK, 8); W = H * .36; P1 = []; S1 = []; P2 = []; S2 = []
            for i in range(lv):
                z = H * (.10 + .84 * (i / lv) ** .92); r = W * (1 - i / lv) ** .85 + H * .012; nb = max(4, int(br * (1 - i / lv) + 4))
                for j in range(nb):
                    a = 2 * np.pi * (j + rng.uniform(-.25, .25)) / nb + i * .7
                    for fr, sz in ((1., 1.), (.80, 1.05), (.55, 1.2)):
                        if fr < 1 and i > lv * .7: continue
                        s_ = H * cs * (1.25 - .7 * i / lv) * sz * rng.uniform(.8, 1.2); q = np.array([r * fr * math.cos(a), r * fr * math.sin(a), z + (1 - fr) * H * .05 - .01 * H])
                        P1.append(q); S1.append((s_ * 1.25, s_ * 1.25, s_ * .75))
                        if rng.random() < snowy: P2.append(q + [0, 0, s_ * .50]); S2.append((s_ * .92, s_ * .92, s_ * .42))
            m.blobs(P1, np.array(S1), GR, sub, rng, .30); m.blobs(P2, np.array(S2), SN, sub, rng, .22)
            rz = lambda z: W * (1 - np.clip((z / H - .10) / .84, 0, 1)) ** .85 + H * .03
            if lights:
                for i in range(min(lv, 22) // 2 + 1):
                    z0 = H * (.13 + .80 * i / (min(lv, 22) // 2 + 1)); k = int(30 * (1 - i / (min(lv, 22) // 2 + 2)) * H / 4) + 8; a = np.arange(k) / k * 2 * np.pi; z = z0 - H * .014 * np.abs(np.sin(a * 4)); r = rz(z) + H * (cs + .012)
                    m.blobs(np.stack([r * np.cos(a), r * np.sin(a), z], 1), .012 * H ** .5 * 1.25, BU, 1)
                k = int(9 * H); z = H * rng.uniform(.12, .85, k); a = rng.uniform(0, 6.28, k); r = rz(z) + H * (cs + .006); q = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
                m.blobs(q[::2], .013 * H ** .5 * 2, BR_, 2); m.blobs(q[1::2], .013 * H ** .5 * 1.8, BG, 2)
                for aa in (0, np.pi / 2): 
                    n_ = 8; R1, R2 = H * .062, H * .026; pts = [(0, 0, H * 1.005)]
                    for x in range(2 * n_): b = x * np.pi / n_ + np.pi / 2; rr = (R1 if x % 4 == 0 else R1 * .7 if x % 2 == 0 else R2); pts.append((rr * math.cos(b) * math.cos(aa), rr * math.cos(b) * math.sin(aa), H * 1.005 + rr * math.sin(b)))
                    m.add(pts, [(0, 1 + x, 1 + (x + 1) % (2 * n_)) for x in range(2 * n_)], ST, False)
            o = m.obj('tree', MATS); me = o.data; bpy.data.objects.remove(o); return me
        def inst(me, p, k=1., rot=0.):
            o = bpy.data.objects.new('i', me); o.location = p; o.scale = (k,) * 3; o.rotation_euler = (0, 0, rot); sc.collection.objects.link(o); return o
        big = tree(9., 34, 58, sub=1, snowy=.85, cs=.034); mid = tree(4.5, 20, 28, cs=.042); wild = [tree(4., 10, 9, False, 1, .55 + .2 * i) for i in range(3)]
        # big tree straight ahead of the opening shot, where the track bends away
        a0 = path.P(3.); tt = path.T(3.); best = None
        for d in np.arange(9, 30, .5):
            for off in (0, -1, 1, -2, 2, -3, 3, -4, 4):
                q = a0 + tt * d + np.array([-tt[1], tt[0], 0]) * off
                if path.dist(q[0], q[1]) > 4.3 and (best is None): best = q
        print('big tree', best)
        if best is not None: occ.append((best[0], best[1], 3.6)); inst(big, (best[0], best[1], 0)); light((best[0], best[1], 5.), 500, (1, .62, .3), 2.)

        # ---- lit arch tunnel
        tn = MB(); A0, A1 = 41., 53.; NA = 7
        for i in range(NA):
            x = A0 + (A1 - A0) * i / (NA - 1); an = np.linspace(-.25, np.pi + .25, 44); rr = 1.75
            pt = lambda r_, e=0.: path.P(x + e, r_ * np.cos(an), .75 + r_ * np.sin(an))
            tn.tube(pt(rr), .085, LA, 10); tn.tube(pt(rr - .1, -.07), .02, GO, 6); tn.tube(pt(rr + .1, -.07), .02, GO, 6); tn.blobs(path.P(np.full(30, x - .1), (rr - .13) * np.cos(np.linspace(0, np.pi, 30)), .75 + (rr - .13) * np.sin(np.linspace(0, np.pi, 30))), .036, BU, 1)
            a = np.linspace(.35, np.pi - .35, 26); tn.blobs(path.P(np.full(26, x), (rr + .08) * np.cos(a), .75 + (rr + .08) * np.sin(a)), np.c_[np.full(26, .13), np.full(26, .13), rng.uniform(.05, .10, 26)], SN, 1, rng, .15)
            for q in (1, -1):
                tn.tube([path.P(x, q * 1.72, .4), path.P(x, q * 1.72, -4.0)], .075, LA, 10)
                for w in (.35, -.3, -1.2): tn.lathe([(.10, -.09), (.125, 0), (.10, .09)], path.P(x, q * 1.72, w), GO, 14)
                b = path.P(x - .12, q * 1.70, .62); tv = path.T(x); nv = np.array([-tv[1], tv[0], 0])       # bow
                for e in (1, -1): tn.tube([b, b + nv * e * .16 + up * .11, b + nv * e * .22, b + nv * e * .15 - up * .07, b], [.02, .045, .05, .045, .02], RE, 8); tn.tube([b, b + nv * e * .10 - up * .30], [.03, .02], RE, 6)
                tn.blobs(b, .045, RE, 1)
            if i < NA - 1:
                y = (A1 - A0) / (NA - 1)
                for a in (0.05, .55, 1.05, np.pi / 2, 2.09, 2.59, 3.09):
                    e = np.linspace(0, y, 9); sag = -.10 * np.sin(e / y * np.pi) if a not in (np.pi / 2,) else 0 * e
                    tn.tube(path.P(x + e, rr * math.cos(a), .75 + rr * math.sin(a) + sag), .014, GO, 5)
                    e = np.linspace(.1, y - .1, 9); tn.blobs(path.P(x + e, rr * math.cos(a), .72 + rr * math.sin(a) - .10 * np.sin(e / y * np.pi)), .028, BU, 1)
                for a, dl in ((.95, .35), (2.2, .5), (1.3, .62)):       # hanging stars
                    q = path.P(x + y * (.3 + .4 * (a % 1)), 1.7 * math.cos(a), .75 + 1.7 * math.sin(a)); tn.tube([q, q - up * dl], .005, GO, 4); q = q - up * (dl + .08); tv = path.T(x); nv = np.array([-tv[1], tv[0], 0]); pts = [q]
                    for z in range(16): b = z * np.pi / 8 + np.pi / 2; r_ = .12 if z % 4 == 0 else .075 if z % 2 == 0 else .03; pts.append(q + nv * r_ * math.cos(b) + up * r_ * math.sin(b))
                    tn.add(pts, [(0, 1 + z, 1 + (z + 1) % 16) for z in range(16)], ST, False)
        tn.obj('tunnel', MATS)
        for i in range(NA - 1):
            x = A0 + (A1 - A0) * (i + .0) / (NA - 1); tt = path.T(x); put('bell', path.P(x - .05, 0, 1.92), .55, math.atan2(tt[1], tt[0]) + 1.57 + i)
        for x in (42.5, 47, 51.5): light(path.P(x, 0, 1.9), 60)

        # ---- viaduct + train crossing under the track
        s1 = 26.; cc = path.P(s1, 3.4); RT = 7.2; tz = 1.35; vd = MB(); an = np.linspace(0, 2 * np.pi, 200, endpoint=False); cir = lambda r_, z, a=an: np.stack([cc[0] + r_ * np.cos(a), cc[1] + r_ * np.sin(a), np.full(np.shape(a), z)], -1)
        vd.prof(np.stack([cir(RT - .55, tz - .4), cir(RT - .55, tz), cir(RT + .55, tz), cir(RT + .55, tz - .4)], 1), BR); vd.prof(np.stack([cir(RT - .62, tz - .02), cir(RT - .60, tz + .06), cir(RT + .60, tz + .06), cir(RT + .62, tz - .02)], 1), SN)
        for r_ in (-.27, .27): vd.tube(cir(RT + r_, tz + .13), .022, CH, 6, closed=True)
        for a in np.linspace(0, 2 * np.pi, 150, endpoint=False): vd.box(cir(RT, tz + .085, np.array([a]))[0], (.75, .09, .05), BK, a)
        NP = 26
        for i in range(NP):
            a = i * 2 * np.pi / NP; q = cir(RT, 0, np.array([a]))[0]
            if path.dist(q[0], q[1]) > 1.0: vd.box((q[0], q[1], tz / 2 - .2), (1.0, .4, tz), BR, a)
            for r_ in (-.6, .6): b = cir(RT + r_, tz + .1, np.array([a]))[0]; vd.tube([b, b + up * .28], .022, GO, 6); vd.blobs(b + up * .32, .045, BU, 1)
        vd.obj('viaduct', MATS); tp = bpy.data.objects.new('train', None); tp.location = (cc[0], cc[1], tz + .15); sc.collection.objects.link(tp)
        # time the train so its carriages roll under the track just ahead of the marbles at both crossings
        sg = np.linspace(s1 - 16, s1 + 16, 3201); pg = path.P(sg); rd = np.hypot(pg[:, 0] - cc[0], pg[:, 1] - cc[1]) - RT; X_ = [float(sg[i]) for i in np.where(np.sign(rd[1:]) != np.sign(rd[:-1]))[0]]
        th_ = [math.atan2(*(path.P(x)[:2] - cc[:2])[::-1]) for x in X_]; tm = [(x - 7.5) / V for x in X_]; best = None
        for k in (1, -1, 2, -2):
            w_ = 2 * np.pi * k / T; mid_ = -np.sign(k) * 4.6 / RT; err = [abs((th_[-1] - (th_[0] + w_ * (tm[-1] - tm[0])) + np.pi) % (2 * np.pi) - np.pi)]
            if best is None or err[0] + .15 * abs(k) < best[0]: best = (err[0] + .15 * abs(k), w_, k, th_[0] - mid_ - w_ * tm[0])
        _, w0, k, hit = best; dr = int(np.sign(k)); tcross = 0.; print('train crossings', X_, 'turns', k, 'err', round(best[0], 2))
        for f in (-1, NF + 1): tp.rotation_euler = (0, 0, hit + w0 * (f / FPS - tcross)); tp.keyframe_insert('rotation_euler', frame=f)
        CL = 1.75
        for i in range(1, 11):
            a = -dr * (i * (CL + .22) + .35) / RT; cr = MB()
            cr.box((0, 0, .48), (.74, CL, .62), WO); cr.box((0, 0, .16), (.66, CL - .1, .10), DK); cr.box((0, 0, .84), (.80, CL + .06, .07), GO); cr.box((0, 0, .53), (.76, CL + .01, .02), GO)
            x = np.linspace(-.42, .42, 9); zz = .87 + .20 * np.sqrt(np.clip(1 - (x / .44) ** 2, 0, 1)); prf = [(a_, b_) for a_, b_ in zip(x, zz)] + [(.42, .86), (-.42, .86)]
            cr.prof(np.array([[(p_, y, z_) for p_, z_ in prf] for y in (-CL / 2 - .04, CL / 2 + .04)]), SN, closed=False, smooth=True); 
            for y in (-CL / 2 - .04, CL / 2 + .04): cr.add([(p_, y, z_) for p_, z_ in prf], [tuple(range(len(prf)))], SN, False)
            for q in (1, -1):
                for y in np.linspace(-CL / 2 + .2, CL / 2 - .2, 5): cr.box((q * .372, y, .66), (.012, .23, .25), WI); cr.box((q * .377, y, .66), (.012, .015, .25), DK)
                for y in (-.55, -.3, .3, .55): cr.tube([(q * .27, y, .09), (q * .31, y, .09)], .09, GO, 14)
            o = cr.obj('car', MATS); o.parent = tp; o.location = (RT * math.cos(a), RT * math.sin(a), 0); o.rotation_euler = (0, 0, a)
        put('loco', (RT, 0, .0), 1.45, 0. if dr > 0 else np.pi, tp); light(path.P(s1 - 4, 3., -1.), 70)

        # ---- houses with snow roofs, lit windows and fairy lights
        def house(w, d, h, ph, mbh, wallm):
            """front faces -Y"""
            mbh.box((0, 0, h / 2), (w, d, h), wallm); r = h + ph
            for y in (-d / 2, d / 2): mbh.add([(-w / 2, y, h), (w / 2, y, h), (0, y, r)], [(0, 1, 2)], wallm, False)
            for y in np.arange(-d/2, d/2+.01, d): 
                for x in (-w / 2, w / 2): mbh.box((x, y, h / 2), (.12, .12, h), GO if wallm == BR else DK)
            sl = math.atan2(ph, w / 2); ov = .32; ln = math.hypot(ph, w / 2) + ov
            for q in (1, -1):
                c_ = np.array([q * (w / 4 + ov / 2 * math.cos(sl)), 0, h + ph / 2 - ov / 2 * math.sin(sl)]); ax = np.array([[math.cos(sl), 0, -q * math.sin(sl)], [0, 1, 0], [q * math.sin(sl), 0, math.cos(sl)]])
                mbh.box(c_ + [0, 0, .05], (ln, d + .5, .09), DK, ax=ax)
                nx, ny = 14, 14; gx, gy = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(-.5, .5, ny), indexing='ij'); th = .20 * (1 - np.maximum(abs(gx), abs(gy)) ** 6 * 64 * .75) + .03 * fbm(gx * 6 + rng.uniform(0, 9), gy * 6, rng, 3)
                vv = np.stack([gx * (ln + .1), gy * (d + .62) + .02 * np.sin(gx * 30), th + .07], -1).reshape(-1, 3) @ ax + c_ + [0, 0, .05]; mbh.add(vv, [(i * nx + j, (i + 1) * nx + j, (i + 1) * nx + j + 1, i * nx + j + 1) for i in range(nx - 1) for j in range(nx - 1)], SN)
                for y in (-d / 2 - .28, d / 2 + .28): e = np.linspace(-.5, .5, int(ln / .19)); mbh.blobs(np.stack([e * ln, 0 * e + y, 0 * e - .01], 1) @ ax + c_, .042, BU, 1)
                e = np.linspace(-.5, .5, int(d / .22)); mbh.blobs(np.stack([0 * e + ln / 2, e * d, 0 * e - .05 - .04 * abs(np.sin(e * 25))], 1) @ ax + c_ if q > 0 else np.stack([0 * e - ln / 2, e * d, 0 * e - .05], 1) @ ax + c_, .04, BU, 1)
            def win(ce, ww, hh, f, g):    # f normal, g horizontal
                f, g, ce = np.array(f, float), np.array(g, float), np.array(ce, float); q = [ce - g * ww - up * hh, ce + g * ww - up * hh, ce + g * ww + up * hh, ce - g * ww + up * hh]
                mbh.add(q, [(0, 1, 2, 3)], WI, False); mbh.tube(q + [q[0]], .035, DK, 6); mbh.tube([ce - up * hh, ce + up * hh], .016, DK, 5); mbh.tube([ce - g * ww, ce + g * ww], .016, DK, 5); mbh.box(ce - up * (hh + .05) + f * .07, (.16 if abs(f[0]) > .5 else 2 * ww + .2, .16 if abs(f[1]) > .5 else 2 * ww + .2, .08), SN)
            for y, f in ((-d / 2 - .012, (0, -1, 0)), (d / 2 + .012, (0, 1, 0))):
                for x in (-w * .27, w * .27): win((x, y, h * .30 if h < 2.4 else h * .26), w * .10, .30, f, (1, 0, 0))
                win((0, y, h + ph * .32), w * .11, .26, f, (1, 0, 0))
                if h > 2.4:
                    for x in (-w * .25, w * .25): win((x, y, h * .70), w * .10, .32, f, (1, 0, 0))
            for x, f in ((w / 2 + .012, (1, 0, 0)), (-w / 2 - .012, (-1, 0, 0))):
                for y in np.linspace(-d * .3, d * .3, 3): win((x, y, h * .45), d * .07, .32, f, (0, 1, 0))
            mbh.box((w * .28, d * .2, r + .15), (.36, .36, 1.1), BR); mbh.box((w * .28, d * .2, r + .74), (.44, .44, .12), SN)
            a = np.linspace(0, 2 * np.pi, 20); mbh.tube(np.stack([.2 * np.cos(a), 0 * a - d / 2 - .06, h * .72 + .2 * np.sin(a)], 1) if h < 2.4 else np.stack([.2 * np.cos(a), 0 * a - d / 2 - .06, h * .5 + .2 * np.sin(a)], 1), .05, GR, 6)
        HM = []
        for w, d_, h, ph, m in ((3.4, 3.8, 1.9, 1.9, WO), (3.0, 3.4, 3.0, 1.7, WO), (3.2, 3.6, 2.8, 1.8, BR), (2.8, 3.2, 1.8, 1.7, BR)): q = MB(); house(w, d_, h, ph, q, m); o = q.obj('house', MATS); HM.append(o.data); bpy.data.objects.remove(o)
        ih = 0
        for x in np.arange(1., path.L, 3.1):
            for q in (1, -1):
                dd = 5.0 + rng.uniform(0, 1.6)
                if abs(((x - 11) + 50) % 100 - 50) < 3: continue
                p = spot(x + q * .8, q, dd, 2.55)
                if p is None or math.hypot(p[0] - cc[0], p[1] - cc[1]) < 10. and abs(math.hypot(p[0] - cc[0], p[1] - cc[1]) - RT) < 3.0: 
                    if p is not None: occ.pop()
                    continue
                t = path.T(x + q * .8); fc = math.atan2(t[1], t[0]) + (0 if q > 0 else np.pi) - q * (.72 + rng.uniform(-.15, .2))       # -Y side faces the track
                z = min(ground(p[0], p[1]), .4) - .05
                if ih % 4 == 1: put('hut', (p[0], p[1], z), 3.3, fc)
                elif ih % 7 == 3: put('shop', (p[0], p[1], z), 5.0, fc + np.pi / 2 * -1)
                elif ih % 9 == 5: put('xmashouse', (p[0], p[1], z - .1), 5.6, fc)
                else: o = inst(HM[ih % 4], (p[0], p[1], z), 1.12 + rng.uniform(-.06, .12), fc)
                if ih % 2 == 0: f = p + (path.P(x + q * .8) - p) * .45; light((f[0], f[1], 1.7), 45)
                ih += 1
        gw.xmas_cast(dict(locals()))
        # ---- lamps, decorated trees, characters close to the track
        for i, x in enumerate(np.arange(2., path.L, 4.6)):
            q = 1 if i % 2 else -1; p = path.P(x, q * 2.35, 0)
            if abs(math.hypot(p[0] - cc[0], p[1] - cc[1]) - RT) < 1. or 40 < x < 54: continue
            put('lamp', (p[0], p[1], -.02), 3.7, i); h_ = 3.35; light((p[0], p[1], 3.2), 26, r=.12); occ.append((p[0], p[1], .3))
            lb = MB(); lb.blobs([(0, 0, 0)], (.10, .10, .15), WI, 1); inst_o = lb.obj('lampglow', MATS); inst_o.location = (p[0], p[1], 3.05)
        for x, q, d_ in ((20, 1, 3.4), (33.5, -1, 3.3), (38, 1, 3.2), (57, 1, 3.3), (64, -1, 3.2), (72, 1, 3.4), (80, -1, 3.2), (90, 1, 3.2), (97, -1, 3.3)):
            p = spot(x, q, d_, 1.0)
            if p is not None and abs(math.hypot(p[0] - cc[0], p[1] - cc[1]) - RT) > 1.6: inst(mid, (p[0], p[1], ground(p[0], p[1]) - .1), 1.15, x); 
        pd = MB()
        for role, x, q, h, tz_ in (('reindeer', 86.5, 1, 2.0, 3.0), ('snowman', 60.5, -1, 1.7, 2.7), ('gifts', 67.5, 1, 1.0, 3.2), ('sleigh', 76.5, -1, 1.8, 2.6), ('snowman', 6., 1, 1.5, 2.6), ('gifts', 35.5, 1, 1.0, 3.1)):
            p = spot(x, q, 2.4, .85)
            if p is None: continue
            t = path.T(x); fc = math.atan2(t[1], t[0]) + (0 if q > 0 else np.pi) - q * .75; r_ = 1.15
            pd.lathe([(r_, 0), (r_, tz_ - .1), (r_ + .08, tz_ - .08), (r_ + .08, tz_), (0, tz_)], (p[0], p[1], 0), BR, 24, [BR, GO, GO, SN]); a = np.arange(26) / 26 * 2 * np.pi; pd.blobs(np.stack([p[0] + (r_ + .1) * np.cos(a), p[1] + (r_ + .1) * np.sin(a), np.full(26, tz_ - .14)], 1), .04, BU, 1)
            put(role, (p[0], p[1], tz_), h, fc if role != 'reindeer' else fc + .0); light((p[0] + t[0] * -1.2, p[1] + t[1] * -1.2, tz_ + 1.6), 30)
        # little stone bridges over the river, strung with lights
        for x in (18.5, 36., 58.5, 70., 83., 94.):
            t = path.T(x); e = np.linspace(-2.6, 2.6, 22); zz = .95 * np.cos(e / 2.6 * np.pi / 2) ** 1 + .1
            rg = lambda o, dz: np.stack([path.P(x, u_, 0)[:2].tolist() + [z_ + dz] for u_, z_ in zip(e, zz)]) + t * o
            pd.prof(np.stack([rg(-.55, -.35), rg(-.55, .05), rg(.55, .05), rg(.55, -.35)], 1), BR, closed=False); pd.prof(np.stack([rg(-.50, .04), rg(-.45, .10), rg(.45, .10), rg(.5, .04)], 1), SN, closed=False)
            for o in (-.55, .55):
                pd.tube(rg(o, .48), .03, DK, 6); pd.blobs(rg(o, .54)[::2], .05, BU, 1)
                for z in rg(o, .05)[::2]: pd.tube([z, z + up * .43], .02, DK, 5)
        pd.obj('decor', MATS)
        # ---- forest and mountains
        k = 0
        while k < 330:
            a = rng.uniform(0, 2 * np.pi); r_ = rng.uniform(3, 41); x, y = r_ * math.cos(a), r_ * math.sin(a); dd = path.dist(x, y)
            if dd < 6.5 or any(math.hypot(x - o[0], y - o[1]) < o[2] + 1.3 for o in occ) or abs(math.hypot(x - cc[0], y - cc[1]) - RT) < 2: k += .2; continue
            inst(wild[int(k) % 3], (x, y, ground(x, y) - .1), rng.uniform(.8, 1.7), a * 7); k += 1
        na, nr = 1100, 130; aa, rr = np.meshgrid(np.linspace(0, 2 * np.pi, na, endpoint=False), np.linspace(0, 1, nr), indexing='ij'); RR = 42 + 55 * rr; mx_, my_ = RR * np.cos(aa), RR * np.sin(aa)
        hz = np.clip(rr / .55, 0, 1) ** 1.3 * (6 + 19 * np.clip(fbm(mx_ * .035 + 20, my_ * .035 + 20, rng, 7, True), 0, 1) ** 1.25 + 5 * fbm(mx_ * .02 + 3, my_ * .02 + 7, rng, 2)) - .3
        mt = MB(); mt.add(np.stack([mx_, my_, hz], -1).reshape(-1, 3), [(i * nr + j, ((i + 1) % na) * nr + j, ((i + 1) % na) * nr + j + 1, i * nr + j + 1) for i in range(na) for j in range(nr - 1)], 0, True)
        mm = mat('mountain', (.2, .25, .4), 0, .9); nt = mm.node_tree; b = nt.nodes['Principled BSDF']; ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .52; rp.color_ramp.elements[1].position = .74
        rp.color_ramp.elements[0].color = (.018, .025, .055, 1); rp.color_ramp.elements[1].color = (.62, .72, .95, 1); nt.links.new(ge.outputs['Normal'], sp.inputs[0]); nt.links.new(sp.outputs[2], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs['Base Color']); b.inputs['Emission Color'].default_value = (.02, .04, .13, 1); b.inputs['Emission Strength'].default_value = .5; mm.cycles.emission_sampling = 'NONE'
        mt.obj('mountains', [mm])
        # ---- falling snow: field repeats every 7 units and falls exactly 7 units per loop
        H = 7.; nfl = 5200; a = rng.uniform(0, path.L, nfl); u = rng.uniform(-6, 6, nfl); p = path.P(a, u); z = rng.uniform(0, H, nfl); fl = MB(); sz = rng.uniform(.007, .017, nfl)
        flm = mat('flake', (1, 1, 1), 0, .8, (.75, .85, 1), .55)
        for o in (0, H): fl.blobs(np.stack([p[:, 0], p[:, 1], z + o], 1), sz, 0, 0)
        fo = fl.obj('snowfall', [flm])
        for f, z in ((-1, 0), (NF, -H)): fo.location = (0, 0, z + (H / NF if f < 0 else 0)); fo.keyframe_insert('location', frame=f)

    else: gw.WORLDS[world](dict(locals()))

    # ---- sky, moon, camera
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; hw, hh = 2048, 1024
    if world == 'xmas':
        el = np.linspace(-90, 90, hh)[:, None]; az = np.linspace(0, 2 * np.pi, hw, endpoint=False)[None]; e = np.clip(el / 60, 0, 1)
        sky = np.array([.030, .050, .165])[None, None] * (1 - e[..., None]) + np.array([.004, .008, .040])[None, None] * e[..., None]; sky = np.broadcast_to(sky, (hh, hw, 3)).copy()
        for n_, el0, col, wd in ((3, 17, (.01, .50, .36), 9), (5, 25, (.02, .34, .46), 9), (2, 31, (.20, .10, .46), 13)):
            ph = rng.uniform(0, 6); cen = el0 + 6 * np.sin(n_ * az + ph) + 3 * np.sin(2 * n_ * az + 1.3 * ph); d = el - cen; I_ = np.exp(-np.clip(d, 0, None) / wd) * np.exp(-np.clip(-d, 0, None) / 1.8) * (.55 + .45 * np.sin(az * 46 + 5 * np.sin(az * 5))) * (.5 + .5 * np.sin(az * 2 + ph)) ; sky += I_[..., None] * np.array(col) * 1.15
        ns = 1500; iy = (hh * (.5 + rng.uniform(.04, .5, ns))).astype(int).clip(0, hh - 1); sky[iy, rng.integers(0, hw, ns)] += (rng.uniform(.15, 1.3, ns) ** 2)[:, None]
    else: sky = gw.SKIES[world](hw, hh, rng, path)
    LK = gw.LOOK[world]
    im = bpy.data.images.new('sky', hw, hh, float_buffer=True); im.pixels.foreach_set(np.concatenate([sky, np.ones((hh, hw, 1))], -1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(work, 'sky.exr'); im.file_format = 'OPEN_EXR'; im.save()
    en = nt.nodes.new('ShaderNodeTexEnvironment'); en.image = im; nt.links.new(en.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (*LK['amb'], 1); amb.inputs[1].default_value = LK['amb_s']
    h1 = nt.nodes.new('ShaderNodeTexEnvironment'); h1.image = bpy.data.images.load(os.path.join(HERE, 'assets', 'hdri', 'studio_small_09_1k.hdr')); tn_ = nt.nodes.new('ShaderNodeMixRGB'); tn_.blend_type = 'MULTIPLY'; tn_.inputs[0].default_value = 1; tn_.inputs[2].default_value = (*LK['refl'], 1); nt.links.new(h1.outputs[0], tn_.inputs[1]); gb = nt.nodes.new('ShaderNodeBackground'); nt.links.new(tn_.outputs[0], gb.inputs[0]); gb.inputs[1].default_value = LK['refl_s']
    lp = nt.nodes.new('ShaderNodeLightPath'); m1 = nt.nodes.new('ShaderNodeMixShader'); m2 = nt.nodes.new('ShaderNodeMixShader'); mxo = nt.nodes.new('ShaderNodeMath'); mxo.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Camera Ray'], mxo.inputs[0]); nt.links.new(lp.outputs['Is Transmission Ray'], mxo.inputs[1])
    nt.links.new(lp.outputs['Is Glossy Ray'], m1.inputs[0]); nt.links.new(amb.outputs[0], m1.inputs[1]); nt.links.new(gb.outputs[0], m1.inputs[2]); nt.links.new(mxo.outputs[0], m2.inputs[0]); nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(bg.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], nt.nodes['World Output'].inputs[0])
    sun = bpy.data.lights.new('moon', 'SUN'); sun.energy = LK['sun']; sun.color = LK['sun_c']; sun.angle = .06; so = bpy.data.objects.new('moon', sun); so.rotation_euler = tuple(math.radians(x) for x in LK['sun_r']); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(68); cam.clip_end = 300
    kl = light((0, 0, 0), LK['key'], LK['key_c'], .4); co.rotation_mode = kl.rotation_mode = 'QUATERNION'; prev = None
    for f in range(-1, NF + 2):
        s0 = V * f / FPS; p = Vector(path.P(s0 - 3.2, 0, 1.78)); tg = Vector(path.P(s0 + .9, 0, .55)); q = (tg - p).to_track_quat('-Z', 'Y')
        if prev is not None and q.dot(prev) < 0: q.negate()
        prev = q; co.location = p; co.rotation_quaternion = q; co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_quaternion', frame=f)
        kl.location = path.P(s0 - 1.1, 0, 2.3); kl.keyframe_insert('location', frame=f)
    cam.dof.use_dof = True; cam.dof.focus_distance = 3.6; cam.dof.aperture_fstop = 5.6

    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.use_adaptive_sampling = False; c.adaptive_threshold = .03
    c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces_render = 1; c.max_bounces = 5; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 160; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.use_light_tree = True; c.seed = 7
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .30; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.look = 'None'; sc.view_settings.exposure = LK['exp']
    json.dump(dict(engine='glassrun', whiteout=int((song['dum'][-1] + .35) * FPS) if world == 'storm' else None, captions=[(6, 84, 'ONE OF THEM DID THIS... WHO?'), (150, 235, 'HOW MANY DUCKS?')] if world == 'storm' else [(6, 90, 'SOMEONE STOLE A GIFT... WHO?'), (120, 205, 'HOW MANY DUCKS?')] if world == 'xmas' else [(6, 90, 'ONE IS FROM THE FUTURE... WHO?'), (120, 205, 'HOW MANY DUCKS?')] if world == 'newyear' else [], world=world, song=song, T=T, nfr=NF, seed=seed, credits=used, hits=sorted([(t, k) for k in ev for t, _ in ev[k]])), open(os.path.join(work, 'plan.json'), 'w'))
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, 'scene.blend'), compress=True)
    print('built', NF, 'frames', len(bpy.data.objects), 'objects', sum(len(m.polygons) for m in bpy.data.meshes), 'faces; houses', ih)

def render(work, start, end, res, spp, out='frames'):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, 'scene.blend')); sc = bpy.context.scene; d = os.path.join(work, out); os.makedirs(d, exist_ok=True)
    sc.render.resolution_x, sc.render.resolution_y = res; sc.cycles.samples = spp; sc.render.threads_mode = 'AUTO'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
    for f in range(start, end + 1):
        fn = os.path.join(d, f'{f:04d}.png')
        if os.path.exists(fn): continue
        sc.frame_set(f); sc.render.filepath = fn[:-4] + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(fn[:-4] + '.part.png', fn)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build', 'render', 'final', 'check']); ap.add_argument('--work', required=True); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=-1); ap.add_argument('--res', default='810x1440'); ap.add_argument('--spp', type=int, default=4)
    ap.add_argument('--song', default='Jingle Bells'); ap.add_argument('--world', default='xmas'); ap.add_argument('--title-idx', type=int, default=0); ap.add_argument('--out'); ap.add_argument('--meta'); ap.add_argument('--video'); ap.add_argument('--frames', default='frames'); a = ap.parse_args()
    if a.cmd == 'build': build(a.work, a.seed, a.song, a.world)
    elif a.cmd == 'render':
        n = json.load(open(os.path.join(a.work, 'plan.json')))['nfr']; render(a.work, a.start, n - 1 if a.end < 0 else a.end, tuple(map(int, a.res.split('x'))), a.spp, a.frames)
    else:
        import glassrun_av as av
        av.final(a.work, a.out, a.meta, a.frames, a.title_idx) if a.cmd == 'final' else sys.exit(0 if av.check(a.work, a.video) else 1)
