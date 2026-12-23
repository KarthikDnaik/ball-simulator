"""Worlds for glassrun.py. The track, marbles, song and sync are shared; each world gives scenery, sky, light, palette and marble colours.
storm = doomsday city under a torn green sky; desert = dune planet with two moons; newyear = night skyline, 2027 sign, fireworks on the beat.
Original scenery only: no film characters, logos, creatures or film music."""
import math, os
import numpy as np
PALETTE = {
 'storm': dict(gold=dict(col=(.50, .56, .54), rough=.24), copper=dict(col=(.16, .17, .17), rough=.35), lacq=dict(col=(.01, .012, .012)), snow=dict(col=(.075, .08, .08), rough=.95),
               dome=dict(col=(.5, .2, .05), emis=(1, .30, .03), es=1.3), bulb=dict(emis=(.02, .95, .26), es=1.7), star=dict(emis=(.10, 1, .40), es=2.2), red=dict(col=(.02, .25, .1))),
 'desert': dict(gold=dict(col=(.95, .60, .26), rough=.22), lacq=dict(col=(.0, .085, .10)), snow=dict(col=(.72, .37, .14), rough=.95), dome=dict(col=(.0, .30, .33), emis=(.0, .4, .45), es=.25),
                bulb=dict(emis=(1, .50, .13), es=5.), red=dict(col=(.0, .22, .25))),
 'newyear': dict(gold=dict(col=(1., .62, .24), rough=.16), lacq=dict(col=(.012, .006, .03)), snow=dict(col=(1., .62, .24), metal=1., rough=.2), dome=dict(emis=(1, .20, .65), es=1.4), bulb=dict(emis=(1, .60, .24), es=6.)),
}
LUMPS = dict(storm=120, desert=110, newyear=0)
L_, R__ = .46, -.46
MARBLES = dict(xmas=(('L', L_, (.80, .002, .012), (1, .10, .08)), ('R', R__, (.0, .30, .30), (.10, .80, .62))),
 storm=(('L', L_, (.0, .42, .10), (.3, 1, .4)), ('R', R__, (.85, .10, .0), (1, .55, .05))), desert=(('L', L_, (.0, .13, .60), (.05, .55, .95)), ('R', R__, (.85, .16, .0), (1, .55, .08))),
 newyear=(('L', L_, (.62, .0, .36), (1, .25, .75)), ('R', R__, (.02, .10, .80), (.15, .65, 1))))
FLASH = dict(xmas=((1, .42, .30), (.35, .95, 1)), storm=((.25, 1, .45), (1, .52, .12)), desert=((.25, .60, 1), (1, .60, .18)), newyear=((1, .30, .80), (.35, .70, 1)))
LOOK = dict(
 xmas=dict(amb=(.12, .16, .62), amb_s=.55, refl=(.75, .82, 1), refl_s=.30, sun=1.1, sun_c=(.42, .52, 1), sun_r=(48, 0, 140), key=17, key_c=(1, .80, .60), exp=.25),
 storm=dict(amb=(.24, .32, .34), amb_s=.55, refl=(.9, 1, .95), refl_s=.36, sun=1.7, sun_c=(.62, .95, .84), sun_r=(52, 0, 150), key=20, key_c=(1, .86, .70), exp=.30),
 desert=dict(amb=(.52, .34, .55), amb_s=.62, refl=(1, .84, .70), refl_s=.38, sun=3.6, sun_c=(1, .60, .30), sun_r=(66, 0, 150), key=9, key_c=(1, .86, .70), exp=.05),
 newyear=dict(amb=(.20, .12, .55), amb_s=.50, refl=(1, .80, .95), refl_s=.36, sun=.7, sun_c=(.55, .45, 1), sun_r=(48, 0, 140), key=20, key_c=(1, .82, .66), exp=.25))

# ------------------------------------------------------------------ skies (equirectangular, linear RGB)
def _grid(hw, hh): el = np.linspace(-90, 90, hh)[:, None] * np.ones((1, hw)); u = (np.arange(hw) + .5) / hw; ph = (.5 - u) * 2 * np.pi; return el, np.ones((hh, 1)) * ph[None]
def _dir(el, ph): c = np.cos(np.radians(el)); return np.stack([c * np.cos(ph), c * np.sin(ph), np.sin(np.radians(el))], -1)
def _heading(path): d = path.P(.9) - path.P(-3.2); return math.atan2(d[1], d[0])
def _noise(el, ph, rng, k=4., s=.06, o=6, ridged=False):
    from glassrun import fbm
    return fbm(np.cos(ph) * k + el * s + 20, np.sin(ph) * k + el * s * .7 + 20, rng, o, ridged)
def sky_storm(hw, hh, rng, path):
    el, ph = _grid(hw, hh); D = _dir(el, ph); h0 = _heading(path) + .02; c = _dir(np.array(15.), np.array(h0)); ang = np.degrees(np.arccos(np.clip(D @ c, -1, 1)))
    e1 = np.array([-math.sin(h0), math.cos(h0), 0]); e2 = np.cross(c, e1); a = np.arctan2(D @ e2, D @ e1); n = _noise(el, ph, rng); n2 = _noise(el, ph, rng, 9, .12)
    cl = np.clip(.5 + .9 * n + .35 * n2, 0, 1); sky = cl[..., None] * np.array([.020, .075, .062]) + np.array([.004, .010, .012])
    sp = .5 + .5 * np.sin(3 * a + 5.2 * np.log(ang + 1.5) + 2.2 * n); arm = np.exp(-ang / 15) * sp ** 1.6 * (.6 + .8 * cl); sky += arm[..., None] * np.array([.03, .80, .34]) * 1.25
    core = np.exp(-(ang / 2.6) ** 2); sky += core[..., None] * np.array([.75, 1.6, 1.1]) * 1.7; sky += (np.exp(-ang / 7) * .5)[..., None] * np.array([.1, 1, .5])
    hz = np.exp(-np.clip(el, 0, None) / 7) * (.45 + .55 * np.clip(.5 + n, 0, 1)); sky += hz[..., None] * np.array([.42, .13, .02]) * .9          # burning horizon
    # jagged lightning
    for b in range(11):
        x = (.5 - (h0 + (rng.uniform(-.5, .5) if b < 4 else rng.uniform(0, 6.28))) / (2 * np.pi)) % 1 * hw; y = hh * (.5 + rng.uniform(.17, .26)); st = [(x, y, 1.)]
        while st:
            x, y, w = st.pop()
            while y > hh * .505 and w > .12:
                nx, ny = x + rng.normal(0, 5), y - rng.uniform(3, 8); m = 9
                for t in np.linspace(0, 1, m):
                    i, j = int(y + (ny - y) * t), int(x + (nx - x) * t) % hw
                    for dj, g in ((-2, .12), (-1, .5), (0, 1.), (1, .5), (2, .12)): sky[i, (j + dj) % hw] += np.array([.55, 1.25, .95]) * g * w * .55
                if rng.random() < .10 and w > .5: st.append((nx, ny, w * .5))
                x, y = nx, ny
    return np.clip(sky, 0, 4)
def sky_desert(hw, hh, rng, path):
    el, ph = _grid(hw, hh); e = np.clip(el, 0, 90); t = np.clip(e / 46, 0, 1)[..., None] ** .8
    st = [np.array(c) for c in ((1.05, .47, .16), (.78, .26, .22), (.30, .12, .30), (.055, .045, .19))]; k = t * 3; i = np.clip(k.astype(int), 0, 2); f = k - i; S = np.array(st); sky = S[i[..., 0]] * (1 - f) + S[i[..., 0] + 1] * f
    n = _noise(el * 3.2, ph, rng, 3, .07); b = np.clip(n * 1.8, 0, 1) * np.exp(-((el - 13) / 11) ** 2); sky += b[..., None] * np.array([.55, .20, .12]) * .6
    s_ = rng.random((hh, hw)) > .9993; sky += (s_ * np.clip((el - 22) / 25, 0, 1) * rng.uniform(.2, 1, (hh, hw)))[..., None]
    D = _dir(el, ph); h0 = _heading(path)
    for az, e0, r, col in ((h0 - .02, 11.5, 6.5, (1., .84, .68)), (h0 + 1.75, 19, 8.5, (1., .74, .56)), (h0 + 2.12, 27, 3., (.72, .80, 1.)), (h0 + 3.9, 18, 9., (1., .74, .56)), (h0 + 4.3, 26, 3.2, (.72, .80, 1.))):
        c = _dir(np.array(float(e0)), np.array(az)); an = np.degrees(np.arccos(np.clip(D @ c, -1, 1))); q = an / r; m = np.clip((1 - q) * r * 3.2, 0, 1); e1 = np.array([-math.sin(az), math.cos(az), 0]); e2 = np.cross(c, e1); px, py = D @ e1 / math.sin(math.radians(r)), D @ e2 / math.sin(math.radians(r))
        nz = np.sqrt(np.clip(1 - px ** 2 - py ** 2, 0, 1)); sh = np.clip(.62 * px + .28 * py + .62 * nz, 0, 1) ** .8
        from glassrun import fbm
        cr = np.zeros_like(m); cr[m > 0] = fbm(px[m > 0] * 3 + 9 + az, py[m > 0] * 3 + 9, np.random.default_rng(5), 5)
        disc = (sh * (.88 + .55 * cr))[..., None] * np.array(col) * 1.02; sky = sky * (1 - m[..., None] * .92) + disc * m[..., None]; sky += (np.exp(-np.clip(an - r, 0, None) / 3.5) * .10 * (1 - m))[..., None] * np.array(col)
    return np.clip(sky, 0, 3)
def sky_newyear(hw, hh, rng, path):
    el, ph = _grid(hw, hh); e = np.clip(el, 0, 90)[..., None]; sky = np.array([.012, .010, .055]) * np.ones((hh, hw, 1)) + np.exp(-e / 13) * np.array([.26, .055, .30]) + np.exp(-e / 5) * np.array([.35, .14, .10])
    n = np.clip(.4 + 1.2 * _noise(el, ph, rng, 3, .08), 0, 1); sky += (n * np.exp(-np.clip(el - 4, 0, None) / 20))[..., None] * np.array([.09, .035, .13]); s_ = rng.random((hh, hw)) > .9990; sky += (s_ * np.clip((el - 10) / 20, 0, 1) * rng.uniform(.2, 1, (hh, hw)))[..., None]
    return sky
SKIES = dict(storm=sky_storm, desert=sky_desert, newyear=sky_newyear)

# ------------------------------------------------------------------ shared helpers
class C:                                    # attribute access to build()'s namespace
    def __init__(s, d): s.__dict__.update(d)
def window_mat(c, name, cols, base, lit=.42, es=1.6, sx=1.6, sz=2.0):
    """facade with a grid of windows, some lit (object space, so instances may be turned freely)"""
    m = c.mat(name, base, .1, .55, bump=.4, bscale=3., var=.45); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; K = nt.links.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); ad = N('ShaderNodeMath'); cb = N('ShaderNodeCombineXYZ'); K(tc.outputs['Object'], sp.inputs[0]); K(sp.outputs[0], ad.inputs[0]); K(sp.outputs[1], ad.inputs[1]); K(ad.outputs[0], cb.inputs[0]); K(sp.outputs[2], cb.inputs[1])
    bt = N('ShaderNodeTexBrick'); bt.offset = 0; bt.inputs['Scale'].default_value = 1; bt.inputs['Brick Width'].default_value = 1 / sx; bt.inputs['Row Height'].default_value = 1 / sz; bt.inputs['Mortar Size'].default_value = .11; bt.inputs['Mortar Smooth'].default_value = 0
    bt.inputs['Color1'].default_value = (0, 0, 0, 1); bt.inputs['Color2'].default_value = (1, 1, 1, 1); bt.inputs['Mortar'].default_value = (0, 0, 0, 1); K(cb.outputs[0], bt.inputs['Vector'])
    rp = N('ShaderNodeValToRGB'); e = rp.color_ramp; e.interpolation = 'CONSTANT'; e.elements[0].position = 0; e.elements[0].color = (.006, .008, .012, 1); e.elements[1].position = 1 - lit; e.elements[1].color = (*cols[0], 1)
    for i, q in enumerate(cols[1:], 1): x = e.elements.new(1 - lit + lit * i / len(cols)); x.color = (*q, 1)
    K(bt.outputs['Color'], rp.inputs[0]); K(rp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es; m.cycles.emission_sampling = 'NONE'; return m
def ground_mesh(c, m, amp, near=1.6, ramp=5., f=.10, dune=False, trench=.45):
    from glassrun import fbm, MB
    n = 300; g = np.linspace(-48, 48, n); X, Y = np.meshgrid(g, g, indexing='ij'); D = np.min([np.hypot(X - a, Y - b) for a, b in zip(c.path.x[::40], c.path.y[::40])], 0)
    if dune:
        q = X * .55 + Y * .32 + 2.6 * fbm(X * .05 + 9, Y * .05 + 9, c.rng, 3) * 3; s = (q / 7.5) % 1; Z = np.where(s < .72, s / .72, (1 - s) / .28) ** 1.25 * (.55 + .8 * np.clip(.5 + fbm(X * .06 + 30, Y * .06 + 30, c.rng, 2), 0, 1)) * amp
    else: Z = (fbm(X * f + 9, Y * f + 5, c.rng, 6) + .25) * amp
    Z = Z * np.clip((D - near) / ramp, 0, 1) - trench * np.clip(1.15 - D, 0, 1); mb = MB(); mb.add(np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]); mb.obj('ground', [m])
    return lambda x, y: float(Z[min(max(int(round((x + 48) / 96 * (n - 1))), 0), n - 1), min(max(int(round((y + 48) / 96 * (n - 1))), 0), n - 1)])
def river(c, m, rocks=True, nr=430):
    from glassrun import MB
    S = c.S; k = len(S); rv = MB(); a = c.path.P(S, .62, 0); b = c.path.P(S, -.62, 0); a[:, 2] = b[:, 2] = -.12; rv.add(np.r_[a, b], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]); rv.obj('river', [m])
    if rocks:
        bk = MB()
        for q in (1, -1): p = c.path.P(c.rng.uniform(0, c.path.L, nr), q * c.rng.uniform(.62, .84, nr), 0); p[:, 2] = -.02; bk.blobs(p, c.rng.uniform(.11, .25, (nr, 3)) * [1, 1, .75], 0, 1, c.rng, .28)
        bk.obj('banks', [rocks if rocks is not True else c.snow])
def particles(c, mats, n, up_, size, spread=6, shape=0, name='p'):
    """field repeats every H and moves exactly H per loop, so it loops"""
    from glassrun import MB
    H = 7.; NF = c.NF; per = n // len(mats)
    for mi, m in enumerate(mats):
        a = c.rng.uniform(0, c.path.L, per); u = c.rng.uniform(-spread, spread, per); u = np.where(np.abs(u) < 1.3, np.sign(u) * (1.3 + np.abs(u)), u) if shape else u; p = c.path.P(a, u)   # confetti stays out of the camera's lane; z = c.rng.uniform(0, H, per); mb = MB()
        for o in (0, H):
            q = np.stack([p[:, 0], p[:, 1], z + o], 1)
            if shape == 0: mb.blobs(q, c.rng.uniform(*size, per), 0, 0)
            else:
                for x in q:
                    r = c.rng.normal(size=(2, 3)); r /= np.linalg.norm(r, axis=1, keepdims=True); s_ = c.rng.uniform(*size); mb.add([x + r[0] * s_, x + r[1] * s_ * .6, x - r[0] * s_, x - r[1] * s_ * .6], [(0, 1, 2, 3)], 0, False)
        o = mb.obj(name, [m])
        for f, zz in ((-1, 0 if up_ < 0 else -H), (NF, -H if up_ < 0 else 0)): o.location = (0, 0, zz - up_ * (H / NF) * (1 if f < 0 else 0) * 0); o.keyframe_insert('location', frame=f if f > 0 else 0)
def arches(c, mb, A0, A1, NA, rr, tube, m, strip=None, base=.75, legs=True, pts=44):
    p = c.path
    for i in range(NA):
        x = A0 + (A1 - A0) * i / (NA - 1); an = np.linspace(-.25, np.pi + .25, pts); mb.tube(p.P(x + 0 * an, rr * np.cos(an), base + rr * np.sin(an)), tube, m, 8)
        if strip is not None: s_ = strip[i % len(strip)] if isinstance(strip, (list, tuple)) else strip; mb.tube(p.P(x - tube - .01 + 0 * an, (rr - .03) * np.cos(an), base + (rr - .03) * np.sin(an)), .032, s_, 6)
        if legs:
            for q in (1, -1): mb.tube([p.P(x, q * rr * .97, base - .4), p.P(x, q * rr * .97, -4.1)], tube * .9, m, 8)
def flash_light(c, times, e, col, rot=(35, 10, 0)):
    import bpy
    l = bpy.data.lights.new('flash', 'SUN'); l.color = col; l.energy = 0; o = bpy.data.objects.new('flash', l); o.rotation_euler = tuple(math.radians(x) for x in rot); c.sc.collection.objects.link(o)
    for t in sorted(times):
        f = t * 30
        for df, v in ((-1, 0), (0, e), (2, e * .25), (3.5, e * .7), (9, 0)): l.energy = v; l.keyframe_insert('energy', frame=f + df)
def clear(c, x, y, r): return all(math.hypot(x - a, y - b) > r + q for a, b, q in c.occ)
def face(c, s, q): t = c.path.T(s); return math.atan2(t[1], t[0]) + (0 if q > 0 else np.pi)     # model's -Y side faces the track
def pedestal(c, mb, role, x, q, h, tz, m, top, r=1.1, turn=0., wd=None, lamp=(1, .7, .4), e=26):
    p = c.spot(x, q, 2.4, .85)
    if p is None: return
    t = c.path.T(x); mb.lathe([(r * 1.12, 0), (r, .4), (r * .92, tz - .35), (r + .08, tz - .2), (r + .08, tz), (0, tz)], (p[0], p[1], 0), m, 14, [m, m, m, top, top]); c.put(role, (p[0], p[1], tz), h, face(c, x, q) - q * .75 + turn, None, wd); c.light((p[0] - t[0] * 1.3, p[1] - t[1] * 1.3, tz + 1.7), e, lamp)

# ------------------------------------------------------------------ doomsday city
def storm(d):
    c = C(d); from glassrun import MB, fbm; rng = c.rng; path = c.path; up = c.up; GO, CO, CH, LA, SN, BU = 0, 1, 2, 3, 4, 5; ST = 7; BR = 11; DK = 12
    rock = c.mat('ash', (.035, .037, .04), 0, .9, bump=1., bscale=2.2, var=.5); nt = rock.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; K = nt.links.new
    ge = N('ShaderNodeNewGeometry'); vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .42; nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.1; mv = N('ShaderNodeMixRGB'); mv.inputs[0].default_value = .22
    K(ge.outputs['Position'], nz.inputs['Vector']); K(ge.outputs['Position'], mv.inputs[1]); K(nz.outputs['Color'], mv.inputs[2]); K(mv.outputs[0], vo.inputs['Vector']); rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (.04, .95, .28, 1); rp.color_ramp.elements[1].position = .022; rp.color_ramp.elements[1].color = (0, 0, 0, 1); K(vo.outputs['Distance'], rp.inputs[0]); K(rp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.5; rock.cycles.emission_sampling = 'NONE'
    gz = ground_mesh(c, rock, 2.0, f=.13); stone = c.mat('rubble', (.06, .062, .065), 0, .9, bump=1., bscale=6, var=.5)
    en = c.mat('energy', (.0, .2, .08), 0, .12, (.03, .95, .34), .62, bump=1., bscale=5); nz2 = en.node_tree.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 1.6; r2 = en.node_tree.nodes.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position = .42; r2.color_ramp.elements[0].color = (.0, .10, .04, 1); r2.color_ramp.elements[1].position = .66; r2.color_ramp.elements[1].color = (.04, 1., .34, 1); g2 = en.node_tree.nodes.new('ShaderNodeNewGeometry'); en.node_tree.links.new(g2.outputs['Position'], nz2.inputs['Vector']); en.node_tree.links.new(nz2.outputs[0], r2.inputs[0]); en.node_tree.links.new(r2.outputs[0], en.node_tree.nodes['Principled BSDF'].inputs['Emission Color']); river(c, en, stone)
    # portal gate: glowing ring in a crown of black shards
    s0 = 11.; ce, t, l = c.frame_at(s0); ce = ce + [0, 0, 1.2]; mb = MB(); an = np.linspace(0, 2 * np.pi, 96, endpoint=False); ring = lambda r, o=0.: ce + r * (np.cos(an)[:, None] * l + np.sin(an)[:, None] * up) + t * o
    mb.tube(ring(2.05), .05, ST, 8, closed=True); mb.tube(ring(2.30, .1), .15, LA, 10, closed=True); mb.tube(ring(2.52, .0), .035, BU, 8, closed=True); mb.tube(ring(2.05, .35), .035, BU, 8, closed=True)
    for i in range(26):
        a = i * 2 * np.pi / 26 + rng.uniform(-.06, .06); dr = math.cos(a) * l + math.sin(a) * up; tg = -math.sin(a) * l + math.cos(a) * up; h = rng.uniform(.6, 2.0); w = rng.uniform(.13, .30); o = ce + dr * 2.42 + t * rng.uniform(.0, .3); tip = o + dr * h + tg * rng.uniform(-.5, .5) * h
        mb.add([o - tg * w, o + t * w, o + tg * w, o - t * w, tip], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], LA if i % 3 else GO, False)
    for q in (1, -1): mb.tube([ce + l * q * 2.0 - up * 1.4, ce + l * q * 2.5 - up * ce[2]], .22, LA, 6)
    c.light(path.P(s0 - 2, 0, 2.6), 130, (.3, 1, .5)); c.light(path.P(s0 + 1.5, 0, 1.4), 70, (.3, 1, .5))
    # shattered towers
    wm = window_mat(c, 'facade', ((1, .36, .06), (.10, .9, .4)), (.11, .115, .12), .16, 1.5, 2.8, 2.6); wm2 = window_mat(c, 'facade2', ((1, .42, .10),), (.13, .115, .10), .12, 1.5, 2.2, 2.2); T_ = []
    for k in range(8):
        w, H = rng.uniform(2.2, 3.4), rng.uniform(9, 16); tb = MB(); nb = 5; tilt = rng.uniform(-1, 1, 2)
        for i in range(nb):
            for j in range(nb):
                x, y = ((i + .5) / nb - .5) * w, ((j + .5) / nb - .5) * w; e = (x * tilt[0] + y * tilt[1]) / w; h = H * np.clip(.74 + .42 * e + rng.uniform(-.12, .12), .3, 1); tb.box((x, y, h / 2), (w / nb * 1.001, w / nb * 1.001, h), 0)
                if rng.random() < .5: tb.tube([(x, y, h - .2), (x + rng.uniform(-.3, .3), y + rng.uniform(-.3, .3), h + rng.uniform(.4, 1.6))], .035, 1, 4)
        for z in np.arange(1.5, H * .55, 1.5): tb.box((0, 0, z), (w + .16, w + .16, .10), 1)
        o = tb.obj('ruin', [wm if k % 2 else wm2, stone]); T_.append(o.data); c.bpy.data.objects.remove(o)
    ih = 0
    for x in np.arange(.5, path.L, 2.9):
        for q in (1, -1):
            if abs(((x - s0) + 50) % 100 - 50) < 2.2: continue
            p = c.spot(x + q * .6, q, 4.4 + rng.uniform(0, 1.5), 1.9)
            if p is None: continue
            z = min(gz(p[0], p[1]), .3) - .2; fc = face(c, x, q) - q * .5 + rng.uniform(-.2, .2)
            if ih % 4 == 0: c.put('ruin', (p[0], p[1], z), rng.uniform(8.5, 10.5), fc)
            elif ih % 4 == 2: c.put('ruin2', (p[0], p[1], z), 6.6, fc)
            else: o = c.bpy.data.objects.new('t', T_[ih % 8]); o.location = (p[0], p[1], z - .3); o.rotation_euler = (rng.uniform(-.09, .09), rng.uniform(-.09, .09), fc); o.scale = (.92,) * 3; c.sc.collection.objects.link(o)
            if ih % 3 == 0: f = p + (path.P(x) - p) * .5; c.light((f[0], f[1], 1.2), 130, (1, .34, .06), .4)
            ih += 1
    k = 0
    while k < 85:
        a = rng.uniform(0, 6.283); r_ = rng.uniform(2, 60); x, y = r_ * math.cos(a), r_ * math.sin(a)
        v = np.array([x, y]) - path.P(0.)[:2]; az = (math.atan2(v[1], v[0]) - _heading(path) + np.pi) % (2 * np.pi) - np.pi
        if path.dist(x, y) < 7.5 or not clear(c, x, y, 1.6) or (abs(az) < .27 and np.hypot(*v) > 8): k += .1; continue
        o = c.bpy.data.objects.new('t', T_[int(rng.integers(8))]); o.location = (x, y, -.5); o.rotation_euler = (rng.uniform(-.12, .12), rng.uniform(-.12, .12), a * 5); o.scale = (rng.uniform(.9, 1.3),) * 2 + (rng.uniform(.6, 1.15 if r_ > 24 else .8),); c.sc.collection.objects.link(o); c.occ.append((x, y, 1.6)); k += 1
    # broken ring tunnel with green light lines
    arches(c, mb, 41., 53., 8, 1.75, .10, LA, BU); 
    for x in np.linspace(41, 53, 8):
        for a in rng.uniform(.1, 3.0, 5):
            o = path.P(x, 1.80 * math.cos(a), .75 + 1.80 * math.sin(a)); dv = path.P(x, 2.6 * math.cos(a + .1), .75 + 2.6 * math.sin(a + .1)) - o; w = .09; tt = path.T(x); mb.add([o - tt * w, o + up * w, o + tt * w, o - up * w, o + dv * rng.uniform(.4, 1.1)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], LA, False)
    for x in (42.5, 47, 51.5): c.light(path.P(x, 0, 1.9), 42, (.3, 1, .5))
    # wrecks on the street, statues and wrecks on broken pillars beside the track
    for x, q, r_, w in ((21, 1, 'cars', 3.3), (29, -1, 'bus', 5.), (36, 1, 'cars', 3.3), (58, -1, 'cars', 3.3), (66, 1, 'bus', 5.), (74, -1, 'cars', 3.3), (88, 1, 'cars', 3.3), (95, -1, 'bus', 5.)):
        p = path.P(x, q * (3.6 if r_ == 'bus' else 2.9), 0); c.put(r_, (p[0], p[1], .02), 0, face(c, x, q) + np.pi / 2 + rng.uniform(-.5, .5), None, w); c.light((p[0], p[1], 1.9), 24, (1, .45, .14)); c.occ.append((p[0], p[1], 1.2))
    for r_, x, q, h, tz in (('angel', 4., 1, 2.4, 2.7), ('angel', 33., -1, 2.4, 3.0), ('angel', 61.5, 1, 2.4, 2.7), ('angel', 83., -1, 2.4, 3.0)): pedestal(c, mb, r_, x, q, h, tz, BR, GO, lamp=(.5, 1, .65), e=34)
    mb.obj('decor', [m if m is not c.brick else stone for m in c.MATS])
    # debris torn into the sky
    db = MB(); n = 520; a = rng.uniform(0, path.L, n); u = rng.uniform(2.4, 13, n) * rng.choice([-1, 1], n); p = path.P(a, u, rng.uniform(1.5, 13, n)); s_ = rng.uniform(.05, .32, n) ** 1.0; db.blobs(p, (s_[:, None] * rng.uniform(.6, 1.4, (n, 3))), 0, 1, rng, .35)
    for i in range(70): a = rng.uniform(0, path.L); q = path.P(a, rng.choice([-1, 1]) * rng.uniform(3.5, 12), rng.uniform(3, 12)); X = np.linalg.qr(rng.normal(size=(3, 3)))[0]; db.box(q, (rng.uniform(.4, 1.3), rng.uniform(.3, .9), rng.uniform(.08, .3)), 0, ax=X)
    db.obj('debris', [stone])
    particles(c, [c.mat('ember', (1, .4, .1), 0, .5, (1, .34, .05), 5.), c.mat('spark', (.3, 1, .5), 0, .5, (.15, 1, .42), 4.)], 3600, 1, (.006, .015))
    q = c.song['q']; flash_light(c, [.35 + b * 8 * q for b in (0, 4, 8, 12)], 2.6, (.55, 1, .78))

# ------------------------------------------------------------------ desert planet
def desert(d):
    c = C(d); from glassrun import MB, fbm; rng = c.rng; path = c.path; up = c.up; GO, CO, CH, LA, SN, BU, WI, ST, DO, RE = range(10); BR = 11
    sand = c.mat('sand', (.76, .38, .145), 0, .95, var=.16, bscale=.6); nt = sand.node_tree; N = nt.nodes.new; K = nt.links.new; ge = N('ShaderNodeNewGeometry'); wv = N('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 1.5; wv.inputs['Distortion'].default_value = 5.; wv.inputs['Detail'].default_value = 2; wv.inputs['Detail Scale'].default_value = .7; bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .06; K(ge.outputs['Position'], wv.inputs['Vector']); K(wv.outputs['Fac'], bp.inputs['Height']); K(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    gz = ground_mesh(c, sand, 5.2, 3.2, 10., dune=True); stone = c.mat('sandstone', (.50, .235, .095), 0, .9, bump=1., bscale=3.5, var=.35); bone = c.mat('bone', (.78, .66, .48), 0, .55, bump=.5, bscale=9, var=.18)
    wt = c.mat('oasis', (.02, .46, .46), .55, .07, (.0, .22, .22), .22, bump=1., bscale=6.); wt.node_tree.nodes['Bump'].inputs['Distance'].default_value = .2; river(c, wt, stone)
    MT = list(c.MATS); MT[BR] = stone; MT[14] = bone; mb = MB(); BO = 14
    # gate: real ruined arch the track shoots through, flanked by gold-capped obelisks
    s0 = 11.; ce, t, l = c.frame_at(s0); hd = math.atan2(t[1], t[0])
    for x, h in ((s0, 12.6), (63., 12.6)): p, t_, l_ = c.frame_at(x); c.put('arch', (p[0], p[1], -.4), h, math.atan2(t_[1], t_[0])); [c.occ.append(tuple(path.P(x, q * 2.2)[:2]) + (.9,)) for q in (1, -1)]; c.light(path.P(x - 2.2, 0, 2.), 55, (1, .62, .3))
    def obelisk(p, H, w):
        v = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; R0 = np.array(v) * w / 2; q = np.array([p[0], p[1], 0.]); a = np.r_[np.c_[R0, np.zeros(4)], np.c_[R0 * .68, np.full(4, H)]] + q; F = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]; mb.add(a, F, BR, False); mb.add(np.r_[np.c_[R0 * .70, np.full(4, H)], [[0, 0, H + w * .8]]] + q, [(i, (i + 1) % 4, 4) for i in range(4)], GO, False)
        for z in np.arange(1, H - .5, 1.25): mb.box(q + up * z, (w * (1 - .32 * z / H) + .05,) * 2 + (.07,), GO)
    for x, q, dd, H, w in ((s0 + .5, -1, 4.1, 9.5, 1.1), (s0 + .5, 1, 4.1, 9.5, 1.1), (27, -1, 3.4, 7.5, .9), (39, 1, 3.4, 7.5, .9), (39, -1, 3.4, 7.5, .9), (56, 1, 3.4, 7.5, .9), (75, -1, 3.4, 7.5, .9), (92, 1, 3.4, 7.5, .9)): p = path.P(x, q * dd); c.occ.append((p[0], p[1], .8)); obelisk(p, H, w)
    # big temple straight ahead of the opening shot, second one across the loop
    a0 = path.P(3.); tt = path.T(3.); nt_ = 0
    for dd in np.arange(12, 36, .5):
        for off in (-3, 3, -5, 5, 0, 7, -7):
            q = a0 + tt * dd + np.array([-tt[1], tt[0], 0]) * off
            if nt_ == 0 and path.dist(q[0], q[1]) > 8.8: c.put('temple', (q[0], q[1], -.6), 0, math.atan2(tt[1], tt[0]) + np.pi / 2 * -1, None, 10.5); c.occ.append((q[0], q[1], 6.)); nt_ = 1; c.light(tuple(q - tt * 6 + up * 2.5), 260, (1, .55, .22), 1.)
    for x, q in ((31, 1), (69, 1), (86, -1)):
        p = c.spot(x, q, 9.5, 4.6)
        if p is not None: c.put('temple', (p[0], p[1], -.5), 0, face(c, x, q) - q * .7, None, 8.); f = p + (path.P(x) - p) * .55; c.light((f[0], f[1], 2.), 90, (1, .55, .22))
    # rib-cage tunnel with hanging lanterns
    A0, A1, NA = 41., 53., 9
    for i in range(NA):
        x = A0 + (A1 - A0) * i / (NA - 1); r0 = 1.78 + .30 * math.sin(i / (NA - 1) * np.pi)
        for q in (1, -1): a = np.linspace(-.95, np.pi / 2 + .12, 30); w = np.linspace(.15, .045, 30) * (1 + .25 * np.sin(a * 2)); mb.tube(path.P(x + .32 * np.sin(a) ** 2, q * r0 * np.cos(a) * (1 + .1 * np.sin(a)), .55 + 1.25 * r0 * np.sin(a)), w, BO, 10); mb.tube([path.P(x + .2, q * r0 * .60, -.9), path.P(x + .2, q * (r0 * .75), -4.2)], [.13, .2], BO, 8)
        mb.blobs(path.P(x + .32, 0, .62 + 1.25 * r0), (.24, .24, .20), BO, 2)
        if i < NA - 1: x += .75; o = path.P(x, 0, .5 + 1.25 * r0); mb.tube([path.P(x - .45, 0, .62 + 1.25 * r0), path.P(x + 1.1, 0, .62 + 1.25 * r0)], .12, BO, 8); y = path.P(x, .55 * (-1) ** i, .15 + 1.25 * r0); mb.tube([o, y - up * .1], .012, GO, 4); mb.lathe([(0, .16), (.10, .08), (.10, .04)], y - up * .35, GO, 8); mb.lathe([(.075, .04), (.10, -.06), (.075, -.16)], y - up * .35, BU, 8); mb.lathe([(.10, -.16), (.05, -.21), (0, -.21)], y - up * .35, GO, 8)
    for x in (42.5, 47, 51.5): c.light(path.P(x, 0, 1.7), 42, (1, .58, .25))
    # palms along the water, tents, camels on stone pillars
    k = 0
    for x in np.arange(1.5, path.L, 2.1):
        q = 1 if k % 2 else -1; k += 1
        if 39.5 < x < 54: continue
        p = c.spot(x, q, 3.9 + rng.uniform(0, 1.3), 1.)
        if p is not None and k % 3: c.put('palms' if k % 4 == 1 else 'palm', (p[0], p[1], gz(p[0], p[1]) - .1), rng.uniform(4.6, 6.8), rng.uniform(0, 6))
    for x, q in ((17, 1), (24, -1), (35, -1), (57, -1), (67, -1), (78, 1), (90, -1), (97, 1)):
        p = c.spot(x, q, 4.6, 1.9)
        if p is not None: c.put('tent', (p[0], p[1], gz(p[0], p[1]) - .1), 3.0, face(c, x, q)); f = p + (path.P(x) - p) * .5; c.light((f[0], f[1], 1.5), 46, (1, .55, .2))
    for r_, x, q, tz, tn in (('camel', 5., 1, 2.7, np.pi), ('camel', 21., 1, 2.9, 0), ('camel', 36.5, 1, 2.7, np.pi), ('camel', 60., 1, 2.8, 0), ('camel', 72.5, 1, 2.8, np.pi), ('camel', 82., 1, 2.7, 0)): pedestal(c, mb, r_, x, q, 1.95, tz, BR, GO, 1.15, tn, lamp=(1, .72, .45), e=22)
    mb.obj('decor', MT)
    # layered mesas on the horizon
    from glassrun import fbm as F
    na, nr = 900, 90; aa, rr = np.meshgrid(np.linspace(0, 2 * np.pi, na, endpoint=False), np.linspace(0, 1, nr), indexing='ij'); RR = 46 + 50 * rr; mx, my = RR * np.cos(aa), RR * np.sin(aa); n = F(mx * .045 + 20, my * .045 + 20, rng, 5); h = np.clip((n + .03) * 5.5, 0, 1); st = np.floor(h * 4 + .35 * F(mx * .2 + 9, my * .2 + 9, rng, 3)) / 4 * .82 + h * .18
    hz = st * (13 + 5 * F(mx * .02 + 5, my * .02 + 5, rng, 2)) * np.clip(rr / .12, 0, 1) + 1.6 * F(mx * .1 + 3, my * .1 + 3, rng, 3) - .3; M = MB(); M.add(np.stack([mx, my, hz], -1).reshape(-1, 3), [(i * nr + j, ((i + 1) % na) * nr + j, ((i + 1) % na) * nr + j + 1, i * nr + j + 1) for i in range(na) for j in range(nr - 1)], 0, False)
    mm = c.mat('mesa', (.42, .16, .07), 0, .95, (.30, .085, .10), .20); nt = mm.node_tree; ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); wv = nt.nodes.new('ShaderNodeTexNoise'); wv.noise_dimensions = '1D'; wv.inputs['Scale'].default_value = 1.3; rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .35; rp.color_ramp.elements[0].color = (.26, .085, .045, 1); rp.color_ramp.elements[1].position = .65; rp.color_ramp.elements[1].color = (.60, .27, .11, 1); nt.links.new(ge.outputs['Position'], sp.inputs[0]); nt.links.new(sp.outputs[2], wv.inputs['W']); nt.links.new(wv.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); M.obj('mesas', [mm])
    particles(c, [c.mat('dust', (1, .75, .4), 0, .6, (1, .62, .28), .9)], 3000, -1, (.005, .012))

# ------------------------------------------------------------------ New Year skyline
def newyear(d):
    c = C(d); from glassrun import MB; bpy = c.bpy; rng = c.rng; path = c.path; up = c.up; GO, CO, CH, LA, SN, BU, WI, ST, DO, RE = range(10); NF = c.NF
    wt = c.mat('harbour', (.03, .025, .09), .75, .07, (.03, .01, .08), .12, bump=1., bscale=3.4); wt.node_tree.nodes['Bump'].inputs['Distance'].default_value = .16; ground_mesh(c, wt, .0, trench=0)
    neon = [c.mat(f'neon{i}', q, 0, .4, q, 3.2) for i, q in enumerate(((1, .12, .55), (.10, .55, 1), (1, .50, .08), (.55, .16, 1), (.08, 1, .60)))]; MT = list(c.MATS) + neon; NE = len(c.MATS); mb = MB()
    S = c.S
    for q in (1, -1):                                            # lit promenade edges in the water
        sh = [(-.28, -.3), (-.28, .10), (.28, .10), (.28, -.3)]; mb.prof(np.stack([path.P(S, q * 1.75 + a, 0) * [1, 1, 0] + [0, 0, b] for a, b in sh], 1), LA); mb.tube(path.P(S, q * 1.45, 0) * [1, 1, 0] + [0, 0, .10], .025, NE + (0 if q > 0 else 1), 5, closed=True)
        a = np.arange(0, path.L, .62); mb.blobs(path.P(a, q * 1.98, 0) * [1, 1, 0] + [0, 0, .16], .05, BU, 1)
    # 2027 sign over the track
    fnt = next((os.path.join(dd, n) for dd, _, ns in os.walk(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts')) for n in ns if 'Comic' in n), None); FB = bpy.data.fonts.load(fnt)
    face_m = c.mat('signface', (1, .8, .4), 0, .4, (1, .60, .20), 2.0)
    def sign(txt, x, width, z, m):
        cu = bpy.data.curves.new(txt, 'FONT'); cu.body = txt; cu.font = FB; cu.size = 1; cu.align_x = 'CENTER'; cu.extrude = .09; cu.bevel_depth = .018; o = bpy.data.objects.new(txt, cu); c.sc.collection.objects.link(o); bpy.context.view_layer.update(); w = o.dimensions.x; k = width / w; H = o.dimensions.y * k
        cu.materials.append(m); p, t, l = c.frame_at(x); h = math.atan2(t[1], t[0]); o.scale = (k,) * 3; o.rotation_euler = (np.pi / 2, 0, h - np.pi / 2); o.location = p + up * z
        o2 = o.copy(); o2.data = cu.copy(); o2.data.materials.clear(); o2.data.materials.append(c.gold); o2.data.extrude = .16; o2.data.bevel_depth = .05; o2.location = p + up * z + t * .17 * k; c.sc.collection.objects.link(o2)
        for q in (1, -1): mb.tube([path.P(x, q * (width / 2 - .1), z - .15), path.P(x, q * (width / 2 - .1), -4.2)], .12, GO, 10)
        mb.tube([path.P(x, width / 2, z - .15), path.P(x, -width / 2, z - .15)], .08, GO, 8); a = np.linspace(-width / 2, width / 2, int(width / .22)); mb.blobs(path.P(x - .1 + 0 * a, a, z - .15), .05, BU, 1); mb.blobs(path.P(x - .1 + 0 * a, a, z + H + .28), .05, BU, 1); mb.tube([path.P(x, width / 2, z + H + .28), path.P(x, -width / 2, z + H + .28)], .05, GO, 8); c.light(path.P(x - 1.6, 0, z + .6), 120, (1, .66, .3))
        for q in (1, -1): r_ = path.P(x, q * width / 2, 0); c.occ.append((r_[0], r_[1], .5))
    sign('2027', 11., 4.8, 2.45, face_m); sign('HAPPY NEW YEAR', 64., 7.4, 2.5, neon[0])
    # skyline
    fac = [window_mat(c, f'city{i}', cc, (.02, .02, .035), lit, 1.35, sx, sz) for i, (cc, lit, sx, sz) in enumerate((((( 1, .62, .25), (1, .80, .5), (.45, .7, 1)), .5, 2.2, 2.2), (((.35, .65, 1), (.8, .9, 1)), .42, 1.6, 2.6), (((1, .42, .75), (1, .7, .35), (.5, .4, 1)), .5, 2.6, 1.8), (((1, .72, .36),), .6, 3.0, 2.4)))]; T_ = []
    for k in range(10):
        w, w2, H = rng.uniform(1.6, 2.8), rng.uniform(1.6, 2.8), rng.uniform(5.5, 11); tb = MB(); z = 0; ws = np.array([w, w2])
        for lv in range(rng.integers(1, 4)): h = H * (.62 if lv == 0 else .24); tb.box((0, 0, z + h / 2), (*ws, h), 0); tb.box((0, 0, z + h), (*(ws + .10), .05), 1 + k % 5); z += h; ws = ws * .72
        if k % 2: tb.tube([(0, 0, z), (0, 0, z + H * .22)], [.06, .015], 6, 6); tb.blobs((0, 0, z + H * .22), .09, 1, 1)
        o = tb.obj('tower', [fac[k % 4]] + neon + [c.chrome]); T_.append(o.data); bpy.data.objects.remove(o)
    def tw(x, y, k=1., kz=1.): o = bpy.data.objects.new('t', T_[int(rng.integers(10))]); o.location = (x, y, -.2); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); o.scale = (k, k, k * kz); c.sc.collection.objects.link(o)
    # Ferris wheel ahead of the opening shot
    a0 = path.P(3.); tt = path.T(3.); done = 0
    for dd in np.arange(12, 34, .5):
        for off in (3, -3, 5, -5, 0, 7, -7):
            q = a0 + tt * dd + np.array([-tt[1], tt[0], 0]) * off
            if not done and path.dist(q[0], q[1]) > 6.: c.put('ferris', (q[0], q[1], -.2), 11.5, math.atan2(tt[1], tt[0]) - np.pi / 2 + .35); c.occ.append((q[0], q[1], 5.5)); done = 1; c.light(tuple(q - tt * 5 + up * 5), 420, (1, .3, .8), 1.5); c.light(tuple(q - tt * 4 + up * 1.5), 160, (.3, .6, 1), 1.)
    for r_, x, q, dd, rad, w in (('yacht', 20, 1, 3.9, 1.7, 4.8), ('yacht', 37, -1, 3.9, 1.7, 4.8), ('yacht', 72, 1, 3.9, 1.7, 4.8), ('yacht', 89, -1, 3.9, 1.7, 4.8), ('ferris', 80, 1, 7.5, 4.8, 9.5)):
        p = c.spot(x, q, dd, rad)
        if p is not None: c.put(r_, (p[0], p[1], -.25), 0, face(c, x, q) + (0 if r_ == 'ferris' else np.pi / 2 + .3), None, w); f = p + (path.P(x) - p) * .5; c.light((f[0], f[1], 3.), 80, (1, .5, .8))
    ih = 0
    for x in np.arange(.5, path.L, 2.5):
        for q in (1, -1):
            if abs(((x - 11) + 50) % 100 - 50) < 2.4 or abs(x - 64) < 2.4: continue
            p = c.spot(x + q * .5, q, 4.0 + rng.uniform(0, 1.6), 1.75)
            if p is not None: tw(p[0], p[1], rng.uniform(.85, 1.1), rng.uniform(.8, 1.15)); ih += 1
    k = 0
    while k < 200:
        a = rng.uniform(0, 6.283); r_ = rng.uniform(2, 62) ; x, y = r_ * math.cos(a), r_ * math.sin(a)
        if path.dist(x, y) < 7. or not clear(c, x, y, 1.9): k += .1; continue
        tw(x, y, rng.uniform(1., 1.5), rng.uniform(1., 1.35 if r_ < 26 else 2.1)); c.occ.append((x, y, 1.6)); k += 1
    # neon tunnel with mirror balls
    arches(c, mb, 41., 53., 11, 1.75, .07, LA, [NE + i for i in range(5)])
    for i, x in enumerate(np.linspace(42, 52, 6)): p = path.P(x, .85 * (-1) ** i, 2.0); mb.tube([p + up * .18, p + up * .34], .012, GO, 4); c.put('disco', tuple(p - up * .2), .4, x); mb.blobs(path.P(np.full(9, x), 1.62 * np.cos(np.linspace(.3, 2.84, 9)), .75 + 1.62 * np.sin(np.linspace(.3, 2.84, 9))), .04, BU, 1)
    for x, q in ((42.5, (1, .3, .7)), (47, (.4, .6, 1)), (51.5, (1, .6, .3))): c.light(path.P(x, 0, 1.6), 42, q)
    for x, q, z, w in ((26, 1, 6.5, 7.), (57, -1, 6.5, 7.), (76, -1, 7., 7.), (95, 1, 6.5, 7.), (4, -1, 7., 6.)): p = path.P(x, q * 6.5); c.put('balloons', (p[0], p[1], z), 0, x, None, w); p = path.P(x, q * 3.5); c.light((p[0], p[1], z + 1), 120, (1, .7, .5), 1.)
    mb.obj('decor', MT)
    # fireworks: one burst on strong melody notes, placed where the camera is looking
    fm = bpy.data.materials.new('fire'); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear(); O = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); oi = nt.nodes.new('ShaderNodeObjectInfo'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 5.; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ads = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(oi.outputs['Color'], em.inputs[0]); nt.links.new(oi.outputs['Alpha'], mu.inputs[0]); nt.links.new(mu.outputs[0], em.inputs[1]); nt.links.new(em.outputs[0], ads.inputs[0]); nt.links.new(tr.outputs[0], ads.inputs[1]); nt.links.new(ads.outputs[0], O.inputs[0]); fm.cycles.emission_sampling = 'NONE'
    FM = []
    for v in range(3):
        n = (110, 80, 150)[v]; i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); fb = MB()
        for dv in D: rr = rng.uniform(.88, 1.) * (1 if v != 2 else rng.choice([.55, 1.])); s_ = np.linspace(.42, 1, 5) * rr; pt = dv * s_[:, None] - up * (.16 * s_ ** 2)[:, None]; fb.tube(pt, np.array([.002, .005, .008, .011, .013]), 0, 4); fb.blobs(pt[-1], .026, 0, 0)
        o = fb.obj('burst', [fm]); FM.append(o.data); bpy.data.objects.remove(o)
    cols = ((1, .55, .15), (1, .15, .45), (.20, .60, 1), (.30, 1, .45), (.75, .30, 1), (1, .85, .5)); q = c.song['q']; bl = c.song['T'] / 32; V = 5.
    for i in range(32):
        t0 = .35 + i * bl; s_ = V * (t0 + .55); p = path.P(s_ - 3.2, 0, 1.78); hv = path.P(s_ + .9) - path.P(s_ - 3.2); h = math.atan2(hv[1], hv[0]) + (-1) ** i * rng.uniform(.06, .34); e = math.radians(rng.uniform(15, 31)); dist = rng.uniform(24, 34); pos = p + dist * np.array([math.cos(h) * math.cos(e), math.sin(h) * math.cos(e), math.sin(e)]); R0 = dist * rng.uniform(.13, .24); col = cols[int(rng.integers(6))]
        o = bpy.data.objects.new(f'fw{i}', FM[i % 3]); o.location = pos; o.rotation_euler = (0, 0, rng.uniform(0, 6)); c.sc.collection.objects.link(o)
        for w in (-NF, 0, NF):
            f = t0 * 30 + w
            if f < -60 or f > NF + 3: continue
            for df, sc_, al in ((-.6, .0, 0), (0, .06, 1.6), (3, .45, 1.5), (7, .72, 1.25), (13, .92, .95), (22, 1.03, .5), (34, 1.1, .12), (42, 1.12, 0), (43, 0, 0)): o.scale = (R0 * sc_,) * 3; o.color = (*col, al); o.keyframe_insert('scale', frame=f + df); o.keyframe_insert('color', frame=f + df)
        if not any(-60 <= t0 * 30 + w <= NF + 3 for w in (0,)): o.scale = (0,) * 3
    conf = [c.mat(f'conf{i}', q, .3, .35, q, .35) for i, q in enumerate(((1, .10, .45), (.08, .45, 1), (1, .68, .12), (.10, .9, .45)))]; particles(c, conf, 3000, -1, (.016, .034), 5, 1)
WORLDS = dict(storm=storm, desert=desert, newyear=newyear)
