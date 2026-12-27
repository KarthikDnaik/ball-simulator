"""Worlds for glassrun.py. The track, marbles, song and sync are shared; each world gives scenery, sky, light, palette and marble colours.
storm = doomsday: asteroid growing in a burning sky, DOOMSDAY gate + 10..1 countdown boards, falling landmarks, a meteor on every big note; desert = dune planet with two moons; newyear = night skyline, 2027 sign, fireworks on the beat.
Original scenery only: no film characters, logos, creatures or film music."""
import math, os
import numpy as np
PALETTE = {
 'storm': dict(gold=dict(col=(.80, .42, .17), rough=.22), copper=dict(col=(.20, .14, .11), rough=.35), lacq=dict(col=(.014, .012, .012)), snow=dict(col=(.08, .07, .065), rough=.95),
               dome=dict(col=(.5, .05, .01), emis=(1, .12, .0), es=.55), bulb=dict(emis=(1, .34, .03), es=1.6), star=dict(emis=(1, .30, .04), es=1.2), red=dict(col=(.30, .02, .01))),
 'desert': dict(gold=dict(col=(.95, .60, .26), rough=.22), lacq=dict(col=(.0, .085, .10)), snow=dict(col=(.72, .37, .14), rough=.95), dome=dict(col=(.0, .30, .33), emis=(.0, .4, .45), es=.25),
                bulb=dict(emis=(1, .50, .13), es=5.), red=dict(col=(.0, .22, .25))),
 'newyear': dict(gold=dict(col=(1., .62, .24), rough=.16), lacq=dict(col=(.012, .006, .03)), snow=dict(col=(1., .62, .24), metal=1., rough=.2), dome=dict(emis=(1, .20, .65), es=1.4), bulb=dict(emis=(1, .60, .24), es=6.)),
}
LUMPS = dict(storm=120, desert=110, newyear=0)
L_, R__ = .46, -.46
MARBLES = dict(xmas=(('L', L_, (.80, .002, .012), (1, .10, .08)), ('R', R__, (.0, .30, .30), (.10, .80, .62))),
 storm=(('L', L_, (.0, .10, .85), (.10, .60, 1)), ('R', R__, (.85, .01, .01), (1, .22, .08))), desert=(('L', L_, (.0, .13, .60), (.05, .55, .95)), ('R', R__, (.85, .16, .0), (1, .55, .08))),
 newyear=(('L', L_, (.62, .0, .36), (1, .25, .75)), ('R', R__, (.02, .10, .80), (.15, .65, 1))))
FLASH = dict(xmas=((1, .42, .30), (.35, .95, 1)), storm=((.25, .60, 1), (1, .30, .10)), desert=((.25, .60, 1), (1, .60, .18)), newyear=((1, .30, .80), (.35, .70, 1)))
LOOK = dict(
 xmas=dict(amb=(.12, .16, .62), amb_s=.55, refl=(.75, .82, 1), refl_s=.30, sun=1.1, sun_c=(.42, .52, 1), sun_r=(48, 0, 140), key=17, key_c=(1, .80, .60), exp=.25),
 storm=dict(amb=(.17, .22, .36), amb_s=.55, refl=(.82, .88, 1), refl_s=.34, sun=1.5, sun_c=(1, .52, .28), sun_r=(58, 0, 150), key=20, key_c=(1, .88, .76), exp=.25),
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
    """burning horizon under heavy smoke"""
    el, ph = _grid(hw, hh); e = np.clip(el, 0, 90); n = _noise(el * 2.2, ph, rng, 4, .07); n2 = _noise(el * 2.2, ph, rng, 10, .16); cl = np.clip(.5 + 1.1 * n + .5 * n2, 0, 1); lit = np.clip(.5 + 1.6 * (n - _noise(el * 2.2 + 3, ph, np.random.default_rng(1), 4, .07) * .3), 0, 1)
    sky = np.array([.010, .009, .016]) + (cl ** 2.2)[..., None] * np.array([.20, .040, .018]) * (.35 + np.exp(-e / 26))[..., None]
    sky += (np.exp(-e / 5.) * (.35 + .6 * cl))[..., None] * np.array([.72, .17, .015]) + (np.exp(-e / 2.2) * .5)[..., None] * np.array([.95, .42, .06]); sky *= (1 - .55 * np.clip((.42 - cl) * 3, 0, 1) * np.clip(e / 10, 0, 1))[..., None]
    return np.clip(sky, 0, 3)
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
        a = c.rng.uniform(0, c.path.L, per); u = c.rng.uniform(-spread, spread, per); u = np.where(np.abs(u) < 1.3, np.sign(u) * (1.3 + np.abs(u)), u) if shape else u; p = c.path.P(a, u); z = c.rng.uniform(0, H, per); mb = MB()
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
def _fx_mat(name, strength, noise=0., soft=1.):
    """additive glow: colour and strength come from the object colour, edges fade out"""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new
    O = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); tr = N('ShaderNodeBsdfTransparent'); ad = N('ShaderNodeAddShader'); oi = N('ShaderNodeObjectInfo'); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    iv = N('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; K(lw.outputs['Facing'], iv.inputs[1]); pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = soft; K(iv.outputs[0], pw.inputs[0])
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY'; K(pw.outputs[0], m1.inputs[0]); K(oi.outputs['Alpha'], m1.inputs[1]); m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = strength; K(m1.outputs[0], m2.inputs[0]); last = m2
    K(oi.outputs['Color'], em.inputs[0]); K(em.outputs[0], ad.inputs[0]); K(tr.outputs[0], ad.inputs[1]); K(ad.outputs[0], O.inputs[0]); m.cycles.emission_sampling = 'NONE'
    if noise:
        tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise; nz.inputs['Detail'].default_value = 3; rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .40; rp.color_ramp.elements[1].position = .66; m3 = N('ShaderNodeMath'); m3.operation = 'MULTIPLY'; K(tc.outputs['Object'], nz.inputs['Vector']); K(nz.outputs[0], rp.inputs[0]); K(rp.outputs[0], m3.inputs[0]); K(last.outputs[0], m3.inputs[1]); last = m3
    K(last.outputs[0], em.inputs[1]); return m
def _flame_mat(c):
    """rising flames: noise scrolls down through the mesh, so tongues climb"""
    import bpy
    m = bpy.data.materials.new('flame'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new; O = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); tr = N('ShaderNodeBsdfTransparent'); ad = N('ShaderNodeAddShader')
    tc = N('ShaderNodeTexCoord'); oi = N('ShaderNodeObjectInfo'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.2, 3.2, 1.7); K(tc.outputs['Object'], mp.inputs[0])
    for f, z in ((0, 0.), (c.NF, -34.)): mp.inputs['Location'].default_value = (0, 0, z); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
    va = N('ShaderNodeVectorMath'); K(mp.outputs[0], va.inputs[0]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 37; K(oi.outputs['Random'], mu.inputs[0]); K(mu.outputs[0], va.inputs[1]); nz = N('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 3; nz.inputs['Scale'].default_value = 1.; K(va.outputs[0], nz.inputs['Vector'])
    sp = N('ShaderNodeSeparateXYZ'); K(tc.outputs['Object'], sp.inputs[0]); a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = -.36; a.inputs[2].default_value = .20; K(sp.outputs[2], a.inputs[0]); b = N('ShaderNodeMath'); K(nz.outputs[0], b.inputs[0]); K(a.outputs[0], b.inputs[1])
    lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; d = N('ShaderNodeMath'); d.operation = 'MULTIPLY_ADD'; d.inputs[1].default_value = -.42; K(lw.outputs['Facing'], d.inputs[0]); K(b.outputs[0], d.inputs[2])
    rp = N('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position = .30; e[0].color = (0, 0, 0, 1); e[1].position = .62; e[1].color = (1, .50, .05, 1); x = rp.color_ramp.elements.new(.42); x.color = (.75, .10, .008, 1); K(d.outputs[0], rp.inputs[0]); K(rp.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.15; K(em.outputs[0], ad.inputs[0]); K(tr.outputs[0], ad.inputs[1]); K(ad.outputs[0], O.inputs[0]); m.cycles.emission_sampling = 'NONE'
    for ac in bpy.data.actions:
        for l in getattr(ac, 'layers', []):
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if 'default_value' in fc.data_path:
                            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    return m
class Cast:
    """real character models that keep their own animation (looped); every use is an instance"""
    def __init__(s, c, themes=('storm',)):
        import json; s.c = c; s.dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'themes'); s.cr = {}; s.lib = {}
        for th in themes: s.cr.update({m['role']: dict(m, _p=os.path.join(s.dir, th, m['file'])) for m in json.load(open(os.path.join(s.dir, th, 'credits.json')))['models']})
    def load(s, role):
        if role in s.lib: return s.lib[role]
        import bpy; from mathutils import Vector; sc = s.c.sc; m = s.cr[role]; bf = set(bpy.data.objects); ba = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=m['_p']); new = [o for o in bpy.data.objects if o not in bf]
        for ac in set(bpy.data.actions) - ba:
            for l in ac.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            if len(fc.keyframe_points) > 1 and not fc.modifiers: fc.modifiers.new('CYCLES')
        sc.frame_set(8); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
        for o in new:
            if o.type == 'MESH' and not o.name.startswith('Icosphere'): e = o.evaluated_get(dg); me = e.to_mesh(); P += [e.matrix_world @ v.co for v in list(me.vertices)[::5]]; e.to_mesh_clear()
        A = np.array([tuple(p) for p in P]); lo, hi = A.min(0), A.max(0); col = bpy.data.collections.new('C_' + role)
        for o in new:
            for z in list(o.users_collection): z.objects.unlink(o)
            if o.type != 'MESH' or not o.name.startswith('Icosphere'): col.objects.link(o)
        col.instance_offset = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]); s.lib[role] = (col, hi - lo); sc.frame_set(0)
        if m not in s.c.used: s.c.used.append(m)
        return s.lib[role]
    def put(s, role, p, h, face, bob=0., ph=0.):
        """h = height; the model's front (-Y) looks along `face` - 90 deg"""
        import bpy; col, d = s.load(role); o = bpy.data.objects.new('ch_' + role, None); o.instance_type = 'COLLECTION'; o.instance_collection = col; o.scale = (h / d[2],) * 3; o.location = tuple(p); o.rotation_euler = (0, 0, face); s.c.sc.collection.objects.link(o)
        if bob:
            for f in range(0, s.c.NF + 5, 5): t = f / 30; o.location = (p[0], p[1], p[2] + bob * abs(math.sin(2 * math.pi * 1.2 * t + ph))); o.rotation_euler = (0, 0, face + .16 * math.sin(2 * math.pi * .6 * t + ph)); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        return o
def xmas_cast(d):
    """Christmas characters: a team on the MERRY CHRISTMAS sign, one on every ledge beside the track; the elf sits on a present; five ducks in Santa hats"""
    c = C(d); import bpy; from mathutils import Vector; from glassrun import MB; path = c.path; up = c.up; K = Cast(c, ('storm', 'xmas')); red = c.mat('sgn', (.30, .008, .012), 0, .95); gold = c.gold; txt = c.mat('sgt', (.4, .3, .12), 0, .5, (1, .74, .30), 1.1); GO, BR = c.GO, c.BR; bulbm = c.mat('sgb', (1, .8, .5), 0, .5, (1, .72, .34), 2.2); snw = c.mat('sgs', (.85, .90, 1), 0, .8)
    TURN = dict(duck=-.5)
    def char(role, x, u, z, h, ph=0.):
        p, t, l = c.frame_at(x); a = math.atan2(t[1], t[0]) - np.pi / 2; q = p + l * u + up * z; duck = role == 'duck'; o = K.put(role, q, h, a + TURN.get(role, 0.), 0., ph)
        if duck: e = K.put('hat', q + up * h * .80 - t * h * .10 + l * h * .06, h * .46, a - .5); e.rotation_euler = (0, 0, a - .5)
        return q, t, l
    # sign
    x0, w, h, z = 9.0, 4.5, 1.25, 2.15; p, t, l = c.frame_at(x0); a = math.atan2(t[1], t[0]); X = np.array([[t[0], t[1], 0], [l[0], l[1], 0], [0, 0, 1.]]); ce = p + up * (z + h / 2); bb = MB(); bb.box(ce + t * .1, (.16, w, h), 0, ax=X)
    for zz in (z, z + h): bb.box(p + up * zz + t * .08, (.24, w + .16, .10), 1, ax=X)
    bb.box(p + up * (z + h + .09) + t * .08, (.30, w + .24, .09), 3, ax=X)
    for q in (1, -1): bb.box(ce + l * q * w / 2 + t * .08, (.24, .10, h + .1), 1, ax=X); g = p + l * q * (w / 2 + .12); bb.tube([g + up * (z + h), g - up * (p[2] + .3)], .10, 1, 8); c.occ.append((g[0], g[1], .4))
    n = 26; bb.blobs(np.array([p + l * ((i + .5) / n - .5) * w + up * zz - t * .07 for i in range(n) for zz in (z, z + h)]), .045, 2, 1); bb.obj('sign', [red, gold, bulbm, snw])
    fnt = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts', 'Anton-Regular.ttf'); cu = bpy.data.curves.new('mc', 'FONT'); cu.body = 'MERRY CHRISTMAS'; cu.font = bpy.data.fonts.load(fnt); cu.align_x = 'CENTER'; cu.extrude = .03; o = bpy.data.objects.new('mc', cu); c.sc.collection.objects.link(o); bpy.context.view_layer.update(); k = min((w - .35) / o.dimensions.x, (h - .30) / o.dimensions.y); cu.materials.append(txt); v = [Vector(q) for q in o.bound_box]; ym = (min(q.y for q in v) + max(q.y for q in v)) / 2; o.scale = (k,) * 3; o.rotation_euler = (np.pi / 2, 0, a - np.pi / 2); o.location = ce - up * ym * k - t * .02
    for i, (r, u, hh) in enumerate((('nutc', 1.75, 1.45), ('elf', .90, 1.15), ('santa', 0., 1.55), ('elf2', -.88, 1.35), ('duck', -1.70, .85))): char(r, x0, u, z + h + .13, hh, i)
    for q in (1.3, -1.3): c.light(p - t * 2.2 + up * 4.6 + l * q, 42, (1, .88, .72), .5)
    # ledges beside the track
    lb = MB()
    for i, (x, r, hh) in enumerate(((18.2, 'nutc', 1.5), (27.3, 'duck', .95), (36.5, 'santa', 1.6), (59.5, 'elf2', 1.45), (68.7, 'duck', .95), (73.3, 'monkey', 1.5), (78., 'elf', 1.25), (82.5, 'duck', .95), (91.7, 'santa', 1.6), (96.3, 'duck', .95))):
        sd = 1 if i % 2 else -1; q, t, l = char(r, x, sd * 1.72, 1.55, hh, i); a = math.atan2(t[1], t[0]); lb.box(q - up * .06, (.95, 1.05, .10), 3, a); lb.box(q - up * .14, (1.0, 1.10, .10), 1, a); g = path.P(x, sd * 1.72, 0); lb.tube([q - up * .1, g], .085, 1, 8); lb.blobs(np.array([q - up * .14 - t * .52 + l * e for e in np.linspace(-.5, .5, 7)]), .04, 2, 1); c.light(q - t * 1.7 + up * 1.1, 55, (1, .90, .76), .4)
    lb.obj('ledges', [red, gold, bulbm, snw])
def newyear_cast(c, neon):
    """party guests on the 2027 sign and on neon ledges beside the track; five ducks in party hats"""
    from glassrun import MB; path = c.path; up = c.up; K = Cast(c, ('storm',)); hatm = c.mat('phat', (1, .10, .45), 0, .5, (1, .10, .45), .5); dot = c.mat('phatd', (1, .85, .3), 0, .4, (1, .8, .3), 1.2); dark = c.mat('ledge', (.02, .015, .04), .3, .4); TURN = dict(duck=-.5)
    def char(role, x, u, z, h):
        p, t, l = c.frame_at(x); a = math.atan2(t[1], t[0]) - np.pi / 2; q = p + l * u + up * z; K.put(role, q, h, a + TURN.get(role, 0.))
        if role == 'duck': o_ = q + up * h * .93 - t * h * .10 + l * h * .06; m = MB(); m.lathe([(h * .19, 0), (h * .02, h * .52), (0, h * .53)], o_, 0, 18); m.lathe([(h * .20, -.01), (h * .22, h * .03), (h * .19, h * .06)], o_, 1, 18); m.blobs(o_ + up * h * .55, h * .06, 1, 1); m.obj('phat', [hatm, dot])
        return q, t, l
    p, t, l = c.frame_at(11.)
    import bpy; bpy.context.view_layer.update(); o = bpy.data.objects['2027']; top = o.dimensions.y + 2.45 + .34
    for r, u, h in (('astro', 1.85, 1.35), ('biped', .92, 1.35), ('monkey', .02, 1.30), ('strongk', -.88, 1.30), ('duck', -1.80, .85)): char(r, 11., u, top, h)
    for q in (1.2, -1.2): c.light(p - t * 2.2 + up * (top + 1.0) + l * q, 210, (1, .94, .88), .5)
    lb = MB()
    for i, (x, r, h) in enumerate(((18.5, 'monkey', 1.5), (27., 'duck', .95), (35.5, 'zombie', 1.55), (58., 'alien', 1.5), (70., 'duck', .95), (76.5, 'strongk', 1.5), (83., 'duck', .95), (90., 'astro', 1.5), (96.5, 'duck', .95))):
        sd = 1 if i % 2 else -1; q, t, l = char(r, x, sd * 1.72, 1.55, h); a = math.atan2(t[1], t[0]); lb.box(q - up * .07, (.95, 1.05, .12), 0, a); lb.box(q - up * .07, (1.02, 1.12, .045), 1 + i % 5, a); lb.tube([q - up * .1, path.P(x, sd * 1.72, 0) * [1, 1, 0] - up * .3], .085, 6, 8); c.light(q - t * 1.7 + up * 1.1, 55 if r == 'duck' else 230, (1, .94, .88), .4)
    lb.obj('ledges', [dark] + list(neon) + [c.gold])
def storm_cast(c, K, mb, stone, BR, GO):
    """an original hero team on the sign, one suspicious character on every number, a reaper that comes closer, five ducks to find"""
    import bpy; from glassrun import MB; path = c.path; up = c.up; rng = c.rng
    cape = [c.mat(f'cape{i}', q, 0, .7, q, .18) for i, q in enumerate(((.75, .01, .01), (.02, .08, .70), (.80, .45, .02), (.35, .02, .55), (.02, .42, .12)))]
    TURN = dict(duck=-.5, trex=0., robot=-.5)                                  # extra yaw so faces, not backs, look at the camera
    def on(role, x, u, z, h, cp=None, bob=0., ph=0.):
        p, t, l = c.frame_at(x); a = math.atan2(t[1], t[0]) - np.pi / 2; q = p + l * u + up * z; K.put(role, q + t * .06, h, a + TURN.get(role, 0.), bob, ph)
        if cp is not None:                                                       # wind-blown cape
            m = MB(); n = 14; w = 8; V_ = []
            for i in range(n):
                k = i / (n - 1)
                for j in range(w): e = j / (w - 1) - .5; V_.append(q + t * (.10 + .16 * h * k + .05 * h * math.sin(6 * k + 3 * e)) + l * h * (e * (.26 + .40 * k) - .42 * k ** 1.3) + up * h * (.80 - .62 * k + .05 * math.sin(7 * k + 4 * e)))
            m.add(V_, [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(n - 1) for j in range(w - 1)], 0); m.obj('cape', [cape[cp]])
        return q, t
    for i, (r, u, h) in enumerate((('strongk', 1.72, 1.35), ('biped', .88, 1.40), ('monkey', .02, 1.25), ('alien', -.80, 1.30), ('duck', -1.66, .85))): q, t = on(r, 11., u, 3.62, h, i, .05 if r == 'duck' else 0., i)
    p, t, l = c.frame_at(11.); c.light(p - t * 2.0 + up * 4.7 + l * 1.2, 34, (1, .90, .78), .5); c.light(p - t * 2.0 + up * 4.7 - l * 1.2, 34, (1, .90, .78), .5)
    for i, r in enumerate(('astro', 'monkey', 'zombie', 'cow', 'alien', 'reaper', 'strongk', 'biped', 'reaper', 'duck')):
        x = 19.4 + 8.15 * i; sd_ = 1 if i % 2 else -1; w_ = 1.62; h = dict(cow=1.0, duck=.95, reaper=1.75).get(r, 1.4); q, t = on(r, x, sd_ * w_, 2.12, h, None, .06 if r in ('cow', 'duck') else 0., i)      # stands beside the number, on its own ledge
        a_ = math.atan2(t[1], t[0]); mb.box(q - up * .06, (.9, 1.05, .10), BR, a_); mb.box(q - up * .12 - t * .46, (.05, 1.05, .16), GO, a_); mb.tube([q - up * .1, path.P(x, sd_ * w_, 0) * [1, 1, 0]], .09, GO, 8); c.light(q - t * 1.7 + up * 1.0, 60, (1, .92, .82), .4)
    # characters on broken pillars at marble height, right beside the track
    for x, q_, r, h in ((24.5, -1, 'duck', .9), (31.5, 1, 'zombie', 1.8), (40.5, -1, 'monkey', 1.8), (48., 1, 'duck', .9), (56.5, -1, 'reaper', 2.2), (64.5, 1, 'astro', 1.8), (72.5, -1, 'duck', .9), (80.5, 1, 'reaper', 2.6), (89., -1, 'alien', 1.7)):
        p = c.spot(x, q_, 2.5, .7)
        if p is None: print('no spot', r, x); continue
        tz = path.P(x)[2] - .35; r_ = .62; mb.lathe([(r_ * 1.2, -.3), (r_, .5), (r_ * .9, tz - .3), (r_ * 1.12, tz - .15), (r_ * 1.12, tz), (0, tz)], (p[0], p[1], 0), BR, 12, [BR, BR, GO, GO, BR]); tt = path.T(x); fc = math.atan2(tt[1], tt[0]) - np.pi / 2 - q_ * .45
        K.put(r, (p[0], p[1], tz), h, fc + TURN.get(r, 0.), .07 if r == 'duck' else 0., x); b = path.P(x - 2.0, q_ * 1.5, 1.2); c.light(b, 95, (1, .90, .80), .4)
    # giants: placed where the camera looks for a few seconds
    def giant(role, sc_, az, h, rad, turn, zz=-.3, D0=12, e=420):
        cam = path.P(sc_ - 3.2); hv = path.P(sc_ + .9) - cam; h0 = math.atan2(hv[1], hv[0])
        for da in (0, .05, -.05, .1, -.1, .16, -.16, .22, -.22, .3, -.3):
            for D in np.arange(D0, 34, 1.):
                b = h0 + az + da; q = cam[:2] + D * np.array([math.cos(b), math.sin(b)])
                if path.dist(*q) > rad + 1.6 and clear(c, q[0], q[1], rad):
                    o = K.put(role, (q[0], q[1], zz), h, b + np.pi / 2 + np.pi + turn); c.occ.append((q[0], q[1], rad)); bk = np.array([math.cos(b), math.sin(b), 0]); g = np.array([q[0], q[1], 0]); c.light(g - bk * (rad + 2) + up * h * .8, e, (1, .84, .68), .8); print('giant', role, 'dist', D); return o, g, b
                
        print('no place', role)
    T_ = giant('trex', 26., .10, 2.7, 2.6, -.5, zz=3.5, D0=16, e=260); (mb.lathe([(2.7, -.4), (2.3, 1.2), (2.05, 3.2), (2.2, 3.35), (2.2, 3.5), (0, 3.5)], T_[1], BR, 16, [BR, BR, GO, GO, BR]) if T_ else None); giant('robot', 55., .05, 9.0, 2.2, -1.2, D0=19, e=1100); K_ = giant('ufo', 80., .10, 1.7, 1.6, 0., 7.6, D0=19)
    if K_:                                                                       # the UFO steals a cow
        o, g, b = K_; bm = MB(); bm.lathe([(1.7, 0.), (.55, 7.7)], (0, 0, 0), 0, 28); e = bm.obj('beam', [_fx_mat('beamm', .30, 0, .9)]); e.location = tuple(g); e.color = (.55, 1, .45, .5); cw = K.put('cow', g + up * 1., 1.7, b + np.pi / 2 + np.pi + .7)
        for f in range(0, c.NF + 10, 10): t = f / 30; cw.location = tuple(g + up * (.6 + 5.6 * np.clip((t - 12.5) / 6, 0, 1))); cw.rotation_euler = (.35 * math.sin(t * 1.7), .3 * math.sin(t * 1.3), t * 1.1); cw.keyframe_insert('location', frame=f); cw.keyframe_insert('rotation_euler', frame=f)
    # a dragon crosses the sky behind the numbers
    dr = K.put('dragon', (0, 0, 40), 2.8, 0.)
    for f in range(0, c.NF + 6, 6):
        t = f / 30; w = (t % 6.67) / 6.67; s_ = 5. * t; cam = path.P(s_ - 3.2, 0, 1.78); hv = path.P(s_ + .9) - path.P(s_ - 3.2); h0 = math.atan2(hv[1], hv[0]); b = h0 + .62 - 1.24 * w; e_ = math.radians(8.5 + 2.5 * math.sin(6 * w)); D = 25.; dr.location = tuple(cam + D * np.array([math.cos(b) * math.cos(e_), math.sin(b) * math.cos(e_), math.sin(e_)])); dr.rotation_euler = (0, 0, b - np.pi / 2 + np.pi / 2 - .5 + np.pi); dr.keyframe_insert('location', frame=f); dr.keyframe_insert('rotation_euler', frame=f)
def storm(d):
    c = C(d); import bpy; from mathutils import Vector, Quaternion; from glassrun import MB, fbm; rng = c.rng; path = c.path; up = c.up; GO, CO, CH, LA, SN, BU = 0, 1, 2, 3, 4, 5; ST = 7; BR = 11; DK = 12; NF = c.NF; V = 5.
    def cracks(m, scale, col, w, es, coord='Position'):
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; K = nt.links.new
        ge = N('ShaderNodeNewGeometry' if coord == 'Position' else 'ShaderNodeTexCoord'); vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = scale; nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale * 2.6; mv = N('ShaderNodeMixRGB'); mv.inputs[0].default_value = .22
        K(ge.outputs[coord], nz.inputs['Vector']); K(ge.outputs[coord], mv.inputs[1]); K(nz.outputs['Color'], mv.inputs[2]); K(mv.outputs[0], vo.inputs['Vector']); rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*col, 1); rp.color_ramp.elements[1].position = w; rp.color_ramp.elements[1].color = (0, 0, 0, 1); x = rp.color_ramp.elements.new(w * .5); x.color = (.8, .07, .004, 1); K(vo.outputs['Distance'], rp.inputs[0]); K(rp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es; m.cycles.emission_sampling = 'NONE'
    rock = c.mat('ash', (.045, .036, .032), 0, .9, bump=1., bscale=2.2, var=.5); cracks(rock, .42, (1, .36, .02), .024, .95)
    gz = ground_mesh(c, rock, 2.0, f=.13); stone = c.mat('rubble', (.07, .06, .055), 0, .9, bump=1., bscale=6, var=.5)
    en = c.mat('lava', (.10, .02, .0), 0, .35, (1, .3, .03), .95, bump=1., bscale=5); N = en.node_tree.nodes.new; K = en.node_tree.links.new; nz2 = N('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 1.6; r2 = N('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position = .40; r2.color_ramp.elements[0].color = (.10, .008, .0, 1); r2.color_ramp.elements[1].position = .68; r2.color_ramp.elements[1].color = (1, .42, .03, 1); x = r2.color_ramp.elements.new(.52); x.color = (.85, .10, .006, 1); g2 = N('ShaderNodeNewGeometry'); K(g2.outputs['Position'], nz2.inputs['Vector']); K(nz2.outputs[0], r2.inputs[0]); K(r2.outputs[0], en.node_tree.nodes['Principled BSDF'].inputs['Emission Color']); river(c, en, stone)
    mb = MB(); hd = lambda s: math.atan2(*((path.P(s + .9) - path.P(s - 3.2))[:2][::-1])); fire = _flame_mat(c)
    fl = MB(); pr = [(.0, 0.), (.30, .05), (.42, .35), (.36, .9), (.24, 1.4), (.10, 1.8), (.0, 2.05)]; fl.lathe(pr, (0, 0, 0), 0, 18); fo = fl.obj('flame', [fire]); FL = fo.data; bpy.data.objects.remove(fo)
    def flame(p, k, light=0.): o = bpy.data.objects.new('fl', FL); o.location = tuple(p); o.scale = (k * rng.uniform(.8, 1.1), k * rng.uniform(.8, 1.1), k * rng.uniform(.9, 1.4)); o.rotation_euler = (0, 0, rng.uniform(0, 6)); c.sc.collection.objects.link(o); (c.light((p[0], p[1], p[2] + .9 * k), light, (1, .36, .08), .4) if light else None)
    # ---- DOOMSDAY gate, then a board for every number of the countdown
    fnt = next(os.path.join(dd, n) for dd, _, ns in os.walk(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts')) for n in ns if 'Anton' in n); FB = bpy.data.fonts.load(fnt); digit = c.mat('digit', (.35, .0, .0), 0, .6, (1, .035, .0), .85); digit2 = c.mat('digit2', (.25, .15, .03), 0, .7, (1, .66, .16), 1.0); board = c.mat('board', (.004, .004, .004), 0, .8); hz = c.mat('hazard', (.9, .48, .02), 0, .5)
    def gate(txt, x, w, h, z, m):
        p, t, l = c.frame_at(x); a = math.atan2(t[1], t[0]); R = np.array([[t[0], t[1], 0], [l[0], l[1], 0], [0, 0, 1.]]); bb = MB(); ce = p + up * (z + h / 2)
        bb.box(ce + t * .10, (.16, w, h), 0, ax=R)
        for zz in (z, z + h): bb.box(p + up * zz + t * .08, (.24, w + .16, .10), 1, ax=R)
        for q in (1, -1):
            bb.box(ce + l * q * w / 2 + t * .08, (.24, .10, h + .1), 1, ax=R); g = p + l * q * max(w / 2 + .12, 1.75); bb.tube([g + up * (z + h * .6), g - up * (p[2] + .3)], .11, 1, 8); bb.tube([g + up * (z + h * .5), p + l * q * w / 2 + up * (z + h * .5)], .07, 1, 8); c.occ.append((g[0], g[1], .5))
            for i in range(int(w / .5)): u = -w / 2 + (i + .5) * w / int(w / .5); bb.box(p + l * u + up * (z + (0 if q > 0 else h)) - t * .045, (.02, .24, .085), 2, ax=R)
        bb.obj('board', [board, c.gold, hz]); cu = bpy.data.curves.new('n' + txt, 'FONT'); cu.body = txt; cu.font = FB; cu.size = 1; cu.align_x = 'CENTER'; cu.extrude = .03; o = bpy.data.objects.new('n' + txt, cu); c.sc.collection.objects.link(o); bpy.context.view_layer.update(); k = min((w - .30) / o.dimensions.x, (h - .26) / o.dimensions.y); cu.materials.append(m)
        bb_ = [Vector(v) for v in o.bound_box]; ym = (min(v.y for v in bb_) + max(v.y for v in bb_)) / 2; o.scale = (k,) * 3; o.rotation_euler = (np.pi / 2, 0, a - np.pi / 2); o.location = ce - up * ym * k - t * .02; c.light(ce - t * 1.3 - up * .5, 7, (1, .45, .20))
    cast = Cast(c)
    s0 = 11.; gate('DOOMSDAY', s0, 4.3, 1.4, 2.15, digit)
    for i in range(10): gate(str(10 - i), 19.4 + 8.15 * i, 1.75, 1.5, 2.15, digit2 if i < 7 else digit)
    storm_cast(c, cast, mb, stone, BR, GO)
    # ---- world landmarks, burning and falling, each placed where the camera looks for a few seconds
    def landmark(role, sc_, az, h, rad, turn, tilt, wd=None):
        cam = path.P(sc_ - 3.2); best = None
        for da in (0, .05, -.05, .10, -.10, .16, -.16, .22, -.22, .3, -.3):
            for D in np.arange(17, 34, 1.):
                b = hd(sc_) + az + da; q = cam[:2] + D * np.array([math.cos(b), math.sin(b)])
                if path.dist(*q) > rad + 1.7 and clear(c, q[0], q[1], rad): best = (q, b, D); break
            if best: break
        if not best: print('NO PLACE', role); return
        q, b, D = best; o = c.put(role, (q[0], q[1], -.5), h, 0., None, wd); o.rotation_mode = 'QUATERNION'; ax = Vector((math.cos(b), math.sin(b), 0)); o.rotation_quaternion = Quaternion(ax, tilt) @ Quaternion((0, 0, 1), b - np.pi / 2 + turn); c.occ.append((q[0], q[1], rad)); print('landmark', role, 'at', q.round(1), 'dist', D)
        for r_ in np.arange(6, D, 1.5): g = cam[:2] + r_ * np.array([math.cos(b), math.sin(b)]); c.occ.append((g[0], g[1], .8))        # keep the view to it free
        back = -np.array([math.cos(b), math.sin(b), 0]); sd = np.array([-back[1], back[0], 0]); g = np.array([q[0], q[1], 0]); c.light(g + back * (rad + 3) + up * 3.0, 520, (1, .62, .38), 1.); c.light(g + back * (rad + 2) + sd * 3 + up * 8, 620, (1, .86, .74), 1.)
        for k in range(5):
            w = g + back * rad * .9 + sd * rng.uniform(-1, 1) * rad + up * rng.uniform(-.2, .2)
            if role != 'taj' and path.dist(w[0], w[1]) > 3.2: flame(w, rng.uniform(1.2, 2.2))
    landmark('liberty', 0., .20, 12.5, 1.9, 0., -.09); landmark('eiffel', 27., .08, 12.5, 2.6, .4, -.14); landmark('bigben', 50., .08, 12.5, 1.6, 0., .14); landmark('taj', 72., .06, 5., 4.4, 0., 0., 9.5)
    # ---- shattered city, kept low so the asteroid stays in view
    wm = window_mat(c, 'facade', ((1, .30, .04), (1, .55, .18)), (.13, .11, .10), .22, 2.0, 2.8, 2.6); wm2 = window_mat(c, 'facade2', ((1, .36, .06),), (.15, .12, .10), .16, 2.0, 2.2, 2.2); T_ = []
    for k in range(8):
        w, H = rng.uniform(2.2, 3.4), rng.uniform(6, 9.5); tb = MB(); nb = 5; tilt = rng.uniform(-1, 1, 2)
        for i in range(nb):
            for j in range(nb):
                x, y = ((i + .5) / nb - .5) * w, ((j + .5) / nb - .5) * w; e = (x * tilt[0] + y * tilt[1]) / w; h = H * np.clip(.74 + .42 * e + rng.uniform(-.12, .12), .3, 1); tb.box((x, y, h / 2), (w / nb * 1.001, w / nb * 1.001, h), 0)
                if rng.random() < .5: tb.tube([(x, y, h - .2), (x + rng.uniform(-.3, .3), y + rng.uniform(-.3, .3), h + rng.uniform(.4, 1.6))], .035, 1, 4)
        for z in np.arange(1.5, H * .55, 1.5): tb.box((0, 0, z), (w + .16, w + .16, .10), 1)
        o = tb.obj('ruin', [wm if k % 2 else wm2, stone]); T_.append((o.data, H)); bpy.data.objects.remove(o)
    ih = 0
    for x in np.arange(.5, path.L, 2.9):
        for q in (1, -1):
            p = c.spot(x + q * .6, q, 4.6 + rng.uniform(0, 1.5), 1.9)
            if p is None: continue
            z = min(gz(p[0], p[1]), .3) - .2; fc = face(c, x, q) - q * .5 + rng.uniform(-.2, .2)
            if ih % 4 == 0: c.put('ruin', (p[0], p[1], z), rng.uniform(5.6, 7.0), fc); H = 6.
            elif ih % 4 == 2: c.put('ruin2', (p[0], p[1], z), 5.0, fc); H = 4.9
            else: me, H = T_[ih % 8]; H *= .75; o = bpy.data.objects.new('t', me); o.location = (p[0], p[1], z - .3); o.rotation_euler = (rng.uniform(-.13, .13), rng.uniform(-.13, .13), fc); o.scale = (.92, .92, .75); c.sc.collection.objects.link(o)
            f = path.P(x)[:2] - p[:2]; f = f / np.linalg.norm(f)
            if ih % 2 == 0: flame((p[0] + f[0] * .6, p[1] + f[1] * .6, H * .72), rng.uniform(1.1, 1.7), 90)
            if ih % 3 == 1: flame((p[0] + f[0] * 2.0, p[1] + f[1] * 2.0, -.1), rng.uniform(.9, 1.4), 90)
            ih += 1
    k = 0
    while k < 85:
        a = rng.uniform(0, 6.283); r_ = rng.uniform(2, 60); x, y = r_ * math.cos(a), r_ * math.sin(a)
        if path.dist(x, y) < 7.5 or not clear(c, x, y, 1.6): k += .1; continue
        me, H = T_[int(rng.integers(8))]; kz = rng.uniform(.55, .85); o = bpy.data.objects.new('t', me); o.location = (x, y, -.5); o.rotation_euler = (rng.uniform(-.12, .12), rng.uniform(-.12, .12), a * 5); o.scale = (rng.uniform(.9, 1.3),) * 2 + (kz,); c.sc.collection.objects.link(o); c.occ.append((x, y, 1.6)); k += 1
        if int(k) % 2 == 0: flame((x, y, H * kz * .8 - .5), rng.uniform(1.6, 2.8))
    for x, q, r_, w in ((21, 1, 'cars', 3.3), (29, -1, 'bus', 5.), (36, 1, 'cars', 3.3), (44, -1, 'cars', 3.3), (58, -1, 'cars', 3.3), (66, 1, 'bus', 5.), (74, -1, 'cars', 3.3), (88, 1, 'cars', 3.3), (95, -1, 'bus', 5.)):
        p = path.P(x, q * (3.6 if r_ == 'bus' else 2.9), 0); c.put(r_, (p[0], p[1], .02), 0, face(c, x, q) + np.pi / 2 + rng.uniform(-.5, .5), None, w); flame((p[0], p[1], .4), .75, 40)
    mb.box((0, 0, -30), (.1, .1, .1), GO); mb.obj('decor', [m if m is not c.brick else stone for m in c.MATS])
    db = MB(); n = 260; a = rng.uniform(0, path.L, n); u = rng.uniform(3., 13, n) * rng.choice([-1, 1], n); p = path.P(a, u, rng.uniform(.5, 7, n)); s_ = rng.uniform(.04, .22, n); db.blobs(p, (s_[:, None] * rng.uniform(.6, 1.4, (n, 3))), 0, 1, rng, .35); db.obj('debris', [stone])
    particles(c, [c.mat('ember', (1, .4, .1), 0, .5, (1, .30, .02), 2.4), c.mat('spark', (1, .6, .2), 0, .5, (1, .52, .08), 2.4)], 3400, 1, (.007, .017))
    # ---- the asteroid: always ahead of the camera, bigger every second, lands on the last big note
    from glassrun import ICO
    v, f = ICO[2]; v = np.array(v, float); f = np.array(f)
    for _ in range(3):                                            # refine to a dense sphere
        E = {}; nv = list(v); nf = []
        def mid(a, b):
            k_ = (a, b) if a < b else (b, a)
            if k_ not in E: m_ = nv[a] + nv[b]; E[k_] = len(nv); nv.append(m_ / np.linalg.norm(m_))
            return E[k_]
        for a, b, g in f.tolist(): x, y, z = mid(a, b), mid(b, g), mid(g, a); nf += [(a, x, z), (b, y, x), (g, z, y), (x, y, z)]
        v = np.array(nv); f = np.array(nf)
    v /= np.linalg.norm(v, axis=1, keepdims=True); r = 1 + .16 * fbm(v[:, 0] * 1.6 + 9 + v[:, 2], v[:, 1] * 1.6 + 5 - v[:, 2] * .8, rng, 6)
    for _ in range(38): g = rng.normal(size=3); g /= np.linalg.norm(g); w = rng.uniform(.10, .36); q = np.linalg.norm(v - g, axis=1) / w; r += w * .22 * (np.clip(q, 0, 1) ** 2 - 1) * (q < 1) + w * .07 * np.exp(-((q - 1.05) / .16) ** 2)
    ab = MB(); ab.add(v * r[:, None], f, 0); am = c.mat('asteroid', (.085, .066, .058), 0, .95, var=.45, bscale=1., bump=1.); cracks(am, 2.6, (1, .46, .05), .055, 1.25, 'Object'); ast = ab.obj('asteroid', [am])
    # comet glow: one soft painted card behind the rock, always facing the camera (x = tail direction, in rock radii)
    RA = 8.; gh, gw_ = 384, 576; gy, gx = np.meshgrid(np.linspace(-3, 3, gh), np.linspace(-3, 6, gw_), indexing='ij'); rr = np.hypot(gx, gy); wd = np.clip(1.05 - gx * .13, .1, None); st = .75 + .5 * fbm(gx * .35 + 5, gy * 2.6 + 9, rng, 4)
    I1 = np.exp(-np.clip(rr - .95, 0, None) / .42); I2 = np.exp(-1.6 * (gy / wd) ** 2) * np.clip(1 - gx / 5.6, 0, 1) ** 1.6 * np.clip(gx + .4, 0, 1) * st; ed = np.clip((3 - abs(gy)) / 1.2, 0, 1) * np.clip((gx + 3) / 1.2, 0, 1) * np.clip((6 - gx) / 1.2, 0, 1); I_ = np.clip(I1 + .8 * I2, 0, 1.2) * ed
    px = np.stack([1.15 * I_, .52 * I_ ** 1.7, .10 * I_ ** 3.2, np.ones_like(I_)], -1).astype(np.float32); gi = bpy.data.images.new('comet', gw_, gh, float_buffer=True); gi.colorspace_settings.name = 'Linear Rec.709'; gi.pixels.foreach_set(px.ravel()); gi.filepath_raw = os.path.join(c.work, 'comet.exr'); gi.file_format = 'OPEN_EXR'; gi.save()
    gm = bpy.data.materials.new('comet'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new; O = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); tr = N('ShaderNodeBsdfTransparent'); ad = N('ShaderNodeAddShader'); ti = N('ShaderNodeTexImage'); ti.image = gi; ti.extension = 'CLIP'; tc = N('ShaderNodeTexCoord'); K(tc.outputs['UV'], ti.inputs[0]); K(ti.outputs[0], em.inputs[0]); K(em.outputs[0], ad.inputs[0]); K(tr.outputs[0], ad.inputs[1]); K(ad.outputs[0], O.inputs[0]); gm.cycles.emission_sampling = 'NONE'
    me = bpy.data.meshes.new('card'); me.from_pydata([(-3, -3, 0), (6, -3, 0), (6, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(gm); card = bpy.data.objects.new('comet', me); c.sc.collection.objects.link(card); card.rotation_mode = 'QUATERNION'; card.scale = (RA,) * 3
    tE = c.song['dum'][-1] + .35; l = bpy.data.lights.new('astl', 'POINT'); l.color = (1, .42, .14); l.shadow_soft_size = 3; al = bpy.data.objects.new('astl', l); c.sc.collection.objects.link(al)
    for fr in range(-2, NF + 3, 2):
        t = fr / 30; s = V * t; k = np.clip(t / tE, 0, 1.05); D = 78 * (1 - k) ** .8 + 15 if k < 1 else 15.; elv = math.radians(12.5 - 3.5 * k); az = hd(s) - math.radians(8.5 * (1 - k) + 1.5); cp = path.P(s - 3.2, 0, 1.78); dv = np.array([math.cos(az) * math.cos(elv), math.sin(az) * math.cos(elv), math.sin(elv)]); p = cp + dv * D
        ast.location = p; ast.scale = (RA,) * 3; ast.rotation_euler = (.25 * t, .13 * t, az + .1 * t)
        sd = np.array([-math.sin(az), math.cos(az), 0]); td = up * .8 - sd * .75 + dv * .55; from mathutils import Matrix; ex = td - dv * (td @ dv); ex = ex / np.linalg.norm(ex); ez = -dv; ey = np.cross(ez, ex); card.location = p + dv * RA * 1.25; card.rotation_quaternion = Matrix(np.stack([ex, ey, ez], 1).tolist()).to_quaternion(); card.keyframe_insert('location', frame=fr); card.keyframe_insert('rotation_quaternion', frame=fr)
        for o in (ast,): o.keyframe_insert('location', frame=fr); o.keyframe_insert('scale', frame=fr)
        ast.keyframe_insert('rotation_euler', frame=fr)
        al.location = cp + dv * max(D - RA - 3, 5); l.energy = 60 + 900 * k ** 2; al.keyframe_insert('location', frame=fr); l.keyframe_insert('energy', frame=fr)
    # ---- a meteor strikes on every big note
    fx = _fx_mat('blast', 1.8, 2.2, 1.2); fg = _fx_mat('blastglow', 2.2, 0, 1.8); mt = MB(); mt.blobs((0, 0, 0), .30, 0, 2, rng, .15); 
    for j in range(4): x = np.linspace(0, 1, 10); mt.tube(np.c_[0 * x, 0 * x, x * (6.5 - 1.2 * j)], (.36 - .07 * j) * (1 - x) ** .8 + .003, 0, 12, cap=False)
    o = mt.obj('met', [_fx_mat('metm', .62, 0, 1.3)]); MM = o.data; bpy.data.objects.remove(o); bm = MB(); n = 26; dv = rng.normal(size=(n, 3)); dv[:, 2] = abs(dv[:, 2]); dv /= np.linalg.norm(dv, axis=1, keepdims=True); bm.blobs(dv * rng.uniform(.25, .68, (n, 1)), rng.uniform(.26, .46, n), 0, 2, rng, .10); o = bm.obj('blast', [fx]); BM = o.data; bpy.data.objects.remove(o)
    sm = MB()
    for i in range(70): g = rng.normal(size=3); g[2] = abs(g[2]) + .2; g /= np.linalg.norm(g); x = np.linspace(.45, 1, 5) * rng.uniform(.8, 1.5); sm.tube(g * x[:, None] - up * (.22 * x ** 2)[:, None], np.array([.002, .006, .011, .016, .020]), 0, 4)
    o = sm.obj('spray', [_fx_mat('spraym', 2.2, 0, .2)]); SM = o.data; bpy.data.objects.remove(o)
    def keys(o, seq, col, fr, R):
        for df, sc_, a_ in seq: o.scale = (R * sc_,) * 3; o.color = (*col, a_); o.keyframe_insert('scale', frame=fr + df); o.keyframe_insert('color', frame=fr + df)
    for i, t in enumerate(c.song['dum'][:-1]):
        t = t + .35; fr = t * 30; s = V * (t + .5); q = (1, -1)[i % 2]; b = hd(s) + q * rng.uniform(.13, .20); D = rng.uniform(15, 19); cp = path.P(s - 3.2, 0, 1.78); p = np.array([cp[0] + D * math.cos(b), cp[1] + D * math.sin(b), rng.uniform(3.6, 4.6)]); R = rng.uniform(2.6, 3.3)
        sd = np.array([-math.sin(b), math.cos(b), 0]); dr = up * 1. + sd * q * .55 + np.array([math.cos(b), math.sin(b), 0]) * .5; dr /= np.linalg.norm(dr); o = bpy.data.objects.new('meteor', MM); c.sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(dr).to_track_quat('Z', 'Y'); o.color = (1, .33, .035, 1)
        for df, dd, k_ in ((-15, 24, 0), (-14, 22.4, 1.9), (0, 0, 1.9), (.5, 0, 0)): o.location = p + dr * dd; o.scale = (k_,) * 3; o.keyframe_insert('location', frame=fr + df); o.keyframe_insert('scale', frame=fr + df)
        for me, col, seq in ((BM, (1, .30, .05), ((-.5, 0, 0), (0, .25, 1.6), (3, .72, 1.5), (7, 1., 1.0), (14, 1.25, .5), (24, 1.45, .16), (34, 1.55, 0), (35, 0, 0))), (SM, (1, .50, .14), ((-.5, 0, 0), (0, .2, 1.4), (4, .95, 1.3), (10, 1.5, .8), (20, 1.95, .25), (28, 2.1, 0), (29, 0, 0)))):
            o = bpy.data.objects.new('fx', me); o.location = p; o.rotation_euler = (0, 0, rng.uniform(0, 6)); c.sc.collection.objects.link(o); keys(o, seq, col, fr, R)
        l = bpy.data.lights.new('bl', 'POINT'); l.color = (1, .48, .16); l.shadow_soft_size = 1.5; o = bpy.data.objects.new('bl', l); o.location = p - np.array([math.cos(b), math.sin(b), 0]) * 3 + up * 1.5; c.sc.collection.objects.link(o)
        for df, e in ((-15, 0), (-1, 200), (0, 2600), (4, 1500), (12, 450), (28, 0)): l.energy = e; l.keyframe_insert('energy', frame=fr + df)
    flash_light(c, [x + .35 for x in c.song['dum']], (.7), (1, .62, .36))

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
    newyear_cast(c, neon)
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
        t0 = .35 + i * bl; s_ = V * (t0 + .55); p = path.P(s_ - 3.2, 0, 1.78); hv = path.P(s_ + .9) - path.P(s_ - 3.2); h = math.atan2(hv[1], hv[0]) + (-1) ** i * rng.uniform(.06, .34); e = math.radians(rng.uniform(15, 31)); dist = rng.uniform(24, 34); pos = p + dist * np.array([math.cos(h) * math.cos(e), math.sin(h) * math.cos(e), math.sin(e)]); R0 = dist * rng.uniform(.13, .24)
        if i < 4 or i > 29: h = math.atan2(hv[1], hv[0]) + (.27, .20, .33, .24)[i % 4]; e = math.radians((13, 17, 12, 16)[i % 4]); pos = p + dist * np.array([math.cos(h) * math.cos(e), math.sin(h) * math.cos(e), math.sin(e)]); R0 = dist * .11      # keep the guests on the 2027 sign clear
        col = cols[int(rng.integers(6))]
        o = bpy.data.objects.new(f'fw{i}', FM[i % 3]); o.location = pos; o.rotation_euler = (0, 0, rng.uniform(0, 6)); c.sc.collection.objects.link(o)
        for w in (-NF, 0, NF):
            f = t0 * 30 + w
            if f < -60 or f > NF + 3: continue
            for df, sc_, al in ((-.6, .0, 0), (0, .06, 1.6), (3, .45, 1.5), (7, .72, 1.25), (13, .92, .95), (22, 1.03, .5), (34, 1.1, .12), (42, 1.12, 0), (43, 0, 0)): o.scale = (R0 * sc_,) * 3; o.color = (*col, al); o.keyframe_insert('scale', frame=f + df); o.keyframe_insert('color', frame=f + df)
        if not any(-60 <= t0 * 30 + w <= NF + 3 for w in (0,)): o.scale = (0,) * 3
    conf = [c.mat(f'conf{i}', q, .3, .35, q, .35) for i, q in enumerate(((1, .10, .45), (.08, .45, 1), (1, .68, .12), (.10, .9, .45)))]; particles(c, conf, 3000, -1, (.016, .034), 5, 1)
WORLDS = dict(storm=storm, desert=desert, newyear=newyear)
