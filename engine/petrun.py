"""PETRUN: one song, eight names. A glass marble hops over the heads of fat furry animals that sit on a giant floor piano, and every 2 s it rolls into
the next country's room, where the same tune (Flea Waltz, anonymous, traditional) is named after another animal: cat, dog, monkey, pig, donkey, flea... cutlets.
  python3 petrun.py build|render|final|check|sound --work W [--assets DIR] [--secs 560] [--frames 0,60 --res 405x720 --spp 8 --test] [--out F.mp4 --meta F.json]
Furniture: Poly Haven CC0, fetched by `petrun.py fetch --assets DIR`. All animals are made in code (no third-party models). Render is resumable."""
import os, sys, json, math, argparse, time, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; U = .25; T0 = .2; T = 64 * U; NF = round(T * FPS); S = .8; L = 64 * S; V = S / U; R = .30; G = 22.; TOP = .965
# (start in eighths, kind of hit): k = kitten-size pick-up notes, B = big bass animal, c = chord animal
A_ = [(0, 'k', (75,)), (1, 'k', (73,))]
FS, FC, DS, CS = ('B', (54, 66)), ('c', (70, 78)), ('B', (51, 63)), ('B', (49, 61)); CC = ('c', (71, 77))
def _phr(o, *r): return [(o, 'k', (75,)), (o + 1, 'k', (73,))] + [(o + 2 + 2 * i, *q) for i, q in enumerate(r)]
N_ = _phr(0, FS, FC, FC) + _phr(8, FS, FC, FC) + _phr(16, FS, FC, DS, FC, CS, CC, CC) + _phr(32, CS, CC, CC) + _phr(40, CS, CC, CC) + _phr(48, CS, CC, DS, CC, FS, FC, FC)
HT = [T0 + n[0] * U for n in N_]; SZ = {'k': .66, 'c': .92, 'B': 1.10}
ROOMS = [('jp', 'JAPAN', 'I STEPPED ON THE CAT', 'cat', (.80, .27, .17)), ('kr', 'KOREA', 'CAT DANCE', 'cat2', (.07, .42, .42)), ('ru', 'RUSSIA', 'DOG WALTZ', 'dog', (.12, .20, .55)), ('mx', 'MEXICO', 'THE LITTLE MONKEYS', 'monkey', (.86, .48, .06)),
         ('cz', 'CZECHIA', 'PIG WALTZ', 'pig', (.30, .13, .48)), ('hu', 'HUNGARY', 'DONKEY MARCH', 'donkey', (.10, .38, .14)), ('de', 'GERMANY', 'FLEA WALTZ', 'flea', (.88, .60, .22)), ('pl', 'POLAND', 'CUTLETS', 'cutlet', (.55, .05, .10))]
COATS = dict(cat=['orange', 'cream', 'orange', 'cream2'], cat2=['calico', 'black', 'grey', 'siam'], dog=['golden', 'spot', 'golden', 'choco'], monkey=['m1'], pig=['p1'], donkey=['d1'], flea=['f1'], cutlet=['c1'])
YH = [(.34 if i % 2 else -.34) * (1.25 if n[1] != 'k' else .8) + .28 * math.sin(2 * math.pi * 3 * n[0] / 64) for i, n in enumerate(N_)]      # the row zigzags, so every face is seen
def ztop(i): return TOP * SZ[N_[i][1]] + KZ
KZ = .16                                  # top of the white keys
def pos(t):
    n = math.floor((t - T0) / T); u = t - n * T; i = max(k for k, h in enumerate(HT) if h <= u + 1e-9); j = (i + 1) % len(N_); a = HT[i]; d = ((N_[j][0] - N_[i][0]) % 64) * U; z0, z1 = ztop(i), ztop(j); v = (z1 - z0 + .5 * G * d * d) / d; s = u - a
    return V * (t - T0), YH[i] + (YH[j] - YH[i]) * s / d, z0 + v * s - .5 * G * s * s + R
def room_at(t): return int(((t - T0) / U + 1e-6) % 64 // 8)

# ---------------------------------------------------------------- animals
def noise3(p, f, seed=0):
    r = np.random.default_rng(seed); o = 0
    for k in range(7): d = r.normal(size=3); d /= np.linalg.norm(d); o = o + np.sin(f * r.uniform(.7, 1.5) * (p @ d) + r.uniform(0, 6.28))
    return o / 2.6
def smooth(a, b, x): q = np.clip((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
def mix(a, b, m): return a * (1 - m[:, None]) + np.array(b) * m[:, None]
def coat(name, p):
    """base colour at points p (n,3); the animal looks along -x, head centre (0,0,.66)"""
    x, y, z = p.T; n = len(p); c = np.ones((n, 3)); face = smooth(.0, -.22, x) * smooth(.40, .50, z); muz = np.exp(-(((x + .30) / .13) ** 2 + (y / .16) ** 2 + ((z - .56) / .10) ** 2)); chest = smooth(.02, -.16, x) * smooth(.52, .40, z) * smooth(.30, .16, abs(y)); w = noise3(p, 9, 3) * .35
    stripes = smooth(.15, .55, np.sin(21 * (x * .9 + .25 * abs(y)) + w * 1.6)) * smooth(-.02, .12, x) + smooth(.2, .6, np.cos(26 * y)) * smooth(.80, .88, z) * smooth(.12, .0, x) + smooth(.3, .7, np.sin(34 * z)) * smooth(.24, .32, abs(y)) * smooth(.12, 0, x)
    if name in ('orange', 'cream', 'cream2'):
        a, b = {'orange': ((.80, .26, .035), (.42, .09, .008)), 'cream': ((.86, .55, .25), (.60, .27, .08)), 'cream2': ((.88, .38, .09), (.55, .16, .03))}[name]; c = mix(c * a, b, np.clip(stripes, 0, 1) * .85); return mix(c, (.95, .88, .78), np.clip(muz * 1.6 + chest, 0, 1))
    if name == 'calico': c = c * (.93, .89, .82); q = noise3(p + 3, 5.2, 11); c = mix(c, (.75, .24, .03), smooth(.35, .5, q)); c = mix(c, (.018, .015, .015), smooth(.45, .55, noise3(p + 9, 5.0, 5))); return mix(c, (.95, .9, .84), np.clip(muz * 1.5 + chest, 0, 1))
    if name == 'black': return mix(c * (.017, .016, .02), (.92, .90, .88), np.clip(chest * 1.2 + muz * 1.3 + smooth(.13, .09, z) * smooth(0, -.12, x), 0, 1))
    if name == 'grey': return mix(mix(c * (.23, .25, .30), (.09, .10, .13), np.clip(stripes, 0, 1) * .8), (.8, .8, .82), np.clip(muz * 1.5 + chest, 0, 1))
    if name == 'siam': return mix(c * (.88, .76, .58), (.085, .04, .022), np.clip(np.exp(-(((x + .3) / .2) ** 2 + (y / .2) ** 2 + ((z - .6) / .16) ** 2)) * 1.5 + smooth(.93, 1.0, z) * smooth(.12, .16, abs(y)) + smooth(.12, .08, z), 0, 1))
    if name == 'golden': return mix(c * (.74, .37, .10), (.93, .78, .55), np.clip(muz * 1.4 + chest, 0, 1))
    if name == 'choco': return mix(c * (.16, .065, .025), (.62, .34, .15), np.clip(muz * 1.4 + chest + np.exp(-(((abs(y) - .15) / .05) ** 2 + ((z - .83) / .035) ** 2)) * face, 0, 1))
    if name == 'spot': q = smooth(.25, .4, noise3(p + 1, 5, 21)); q = np.maximum(q, smooth(.29, .33, abs(y)) * smooth(.4, .5, z)); q = np.maximum(q, smooth(.03, .08, y) * face * smooth(.60, .66, z)); return mix(c * (.93, .90, .85), (.10, .045, .02), q)
    if name == 'm1': f = np.clip(np.exp(-(((y / .24) ** 2 + ((z - .60) / .19) ** 2) ** 2)) * smooth(-.08, -.2, x) * 1.5 + smooth(.40, .43, abs(y)) * smooth(.5, .55, z) * smooth(.05, .0, x), 0, 1); return mix(mix(c * (.20, .085, .03), (.70, .42, .23), f), (.50, .27, .12), chest * .9)
    if name == 'p1': return mix(c * (.90, .42, .40), (.93, .55, .52), np.clip(muz + chest, 0, 1))
    if name == 'd1': r = np.clip(muz * 2.2 + smooth(-.33, -.40, x) + chest * .8, 0, 1); e = np.exp(-(((abs(y) - .15) / .13) ** 2 + ((z - .72) / .13) ** 2) ** 2) * face; c = mix(c * (.25, .22, .21), (.88, .84, .78), np.clip(r + e * .9, 0, 1)); return mix(c, (.03, .025, .025), smooth(1.22, 1.32, z) + smooth(.045, .02, abs(y)) * smooth(.2, .3, x) * smooth(.45, .6, z))
    if name == 'f1': return mix(c * (.23, .055, .012), (.07, .015, .006), smooth(.55, .9, np.sin(24 * x)) * smooth(.15, .25, x))
    if name == 'c1': q = noise3(p, 34, 5) * .5 + noise3(p, 70, 8) * .5; return mix(c * (.72, .33, .065), (.36, .125, .018), smooth(.1, 1.0, q))
FUR = dict(cat=.075, cat2=.075, dog=.095, monkey=.07, pig=0, donkey=.06, flea=0, cutlet=0)

def build(work, assets):
    import bpy, bmesh, cv2; from mathutils import Vector, Matrix
    os.makedirs(work, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1; rng = np.random.default_rng(7)
    def mat(name, col=(1, 1, 1), rough=.5, metal=0., emi=0., img=None, nor=None, rgh=None, attr=None, coatw=0., objcol=False, sheen=0., scale=None, sss=0., mul=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coatw; I['Sheen Weight'].default_value = sheen; vec = None
        if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.06, .02, .01); I['Subsurface Scale'].default_value = 1.
        if scale: g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; nt.links.new(g.outputs['Position'], mp.inputs[0]); vec = mp.outputs[0]
        def tx(p, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = cs; t.projection = 'BOX' if vec else 'FLAT'; t.projection_blend = .15; (nt.links.new(vec, t.inputs[0]) if vec else None); return t.outputs[0]
        if img:
            o = tx(img, 'sRGB')
            if mul: q = nt.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1; nt.links.new(o, q.inputs[6]); q.inputs[7].default_value = (*mul, 1); o = q.outputs[2]
            nt.links.new(o, I['Base Color'])
        if nor: n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tx(nor, 'Non-Color'), n.inputs[1]); nt.links.new(n.outputs[0], I['Normal'])
        if rgh: nt.links.new(tx(rgh, 'Non-Color'), I['Roughness'])
        if attr: a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = attr; nt.links.new(a.outputs['Color'], I['Base Color'])
        if emi: I['Emission Color'].default_value = (*col, 1); I['Emission Strength'].default_value = emi
        if objcol: oi = nt.nodes.new('ShaderNodeObjectInfo'); nt.links.new(oi.outputs['Color'], I['Emission Color']); I['Emission Strength'].default_value = 2.6
        return m
    def link(name, me, m, col, loc=(0, 0, 0), rot=(0, 0, 0), sc_=1): o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = (sc_,) * 3 if not hasattr(sc_, '__len__') else sc_; col.objects.link(o); (me.materials.append(m) if m and me and not me.materials else None); return o
    def mesh(fn, sm=True):
        b = bmesh.new(); fn(b); me = bpy.data.meshes.new('m'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [sm] * len(me.polygons)); return me
    def ell(b, c, r, rot=None, seg=24): M = Matrix.Translation(c) @ (rot or Matrix()) @ Matrix.Diagonal((*r, 1)); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg * 2 // 3, radius=1, matrix=M)
    def cone(b, c, r1, r2, h, rot=None, sq=(1, 1), seg=20): bmesh.ops.create_cone(b, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=Matrix.Translation(c) @ (rot or Matrix()) @ Matrix.Diagonal((*sq, 1, 1)))
    def tube(P, r, seg=8):
        cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; s = cu.splines.new('POLY'); s.points.add(len(P) - 1); s.use_smooth = True
        for q, p in zip(s.points, P): q.co = (*p, 1)
        cu.use_fill_caps = True; o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return me
    ry = lambda a: Matrix.Rotation(a, 4, 'Y'); rx = lambda a: Matrix.Rotation(a, 4, 'X'); rz = lambda a: Matrix.Rotation(a, 4, 'Z')
    M = dict(white=mat('eyewhite', (.95, .95, .93), .08, coatw=1), pupil=mat('pupil', (.004, .004, .005), .05, coatw=1), glint=mat('glint', (1, 1, 1), .3, emi=3.5), nose=mat('nose', (.85, .22, .22), .25, coatw=.6), dnose=mat('dnose', (.012, .01, .01), .15, coatw=1), pink=mat('pink', (.88, .34, .32), .6), line=mat('line', (.02, .01, .01), .4), whisk=mat('whisk', (.95, .95, .95), .4), tongue=mat('tongue', (.85, .12, .16), .3, coatw=.5), lemon=mat('lemon', (.95, .72, .03), .35, coatw=.4), herb=mat('herb', (.05, .32, .03), .5), plate=mat('plate', (.93, .93, .95), .08, coatw=1), gold=mat('gold', (.95, .62, .20), .22, 1.))
    IR = {k: mat('iris_' + k, c, .06, coatw=1, emi=.12) for k, c in dict(green=(.22, .62, .10), amber=(.95, .45, .03), blue=(.06, .32, .90), brown=(.17, .06, .02)).items()}
    def animal(kind, ct):
        """two collections: eyes open / eyes squeezed happily shut"""
        b = bmesh.new(); el = lambda *a, **k: ell(b, *a, **k)
        if kind == 'cutlet':
            el((0, 0, .52), (.27, .43, .44)); el((.0, .16, .40), (.26, .36, .34)); el((0, -.14, .62), (.25, .32, .32))
        elif kind == 'flea':
            el((.38, 0, .46), (.50, .33, .37)); el((0, 0, .66), (.31, .33, .30)); el((.1, 0, .5), (.3, .3, .3))
        else:
            el((.42, 0, .37), (.48, .45, .37)); el((.06, 0, .36), (.28, .36, .32)); el((0, 0, .66), (.31, .37, .30))
            for s in (-1, 1): el((-.20, s * .16, .075), (.15, .10, .08)); el((.55, s * .38, .12), (.24, .13, .12))
        cat = kind.startswith('cat')
        if cat:
            for s in (-1, 1): cone(b, (.03, s * .235, .93), .15, .012, .30, rx(-s * .30), (.62, 1)); el((-.27, s * .065, .575), (.085, .085, .065))
            el((-.25, 0, .52), (.07, .07, .05))
            for i in range(26): q = i / 25; el((.86 + .10 * math.sin(q * 3), .30 + .10 * math.sin(q * 4), .22 + .86 * q), (.062, .062, .07), seg=10)
        if kind == 'dog':
            el((-.30, 0, .57), (.20, .15, .115)); el((-.24, 0, .50), (.14, .11, .07))
            for s in (-1, 1): el((.02, s * .375, .64), (.14, .055, .25), rx(s * .22)); el((.0, s * .30, .85), (.12, .10, .06), rx(-s * .5))
            for i in range(12): q = i / 11; el((.86 + .16 * q, .05, .42 + .34 * q), (.075 - .03 * q,) * 3, seg=10)
        if kind == 'monkey':
            el((-.22, 0, .555), (.14, .21, .135))
            for s in (-1, 1): el((.03, s * .43, .69), (.05, .125, .135)); el((-.24, s * .13, .74), (.07, .12, .08))
            for i in range(34): q = i / 33; a = q * 5.6; rr = .30 * (1 - .55 * q); el((.88, .42 + rr * math.sin(a) * .8, .25 + .75 * min(1, q * 1.6) + (.2 * math.sin(a) if q > .5 else 0)), (.04, .04, .045), seg=10)
        if kind == 'pig':
            el((-.26, 0, .57), (.13, .16, .13)); cone(b, (-.38, 0, .575), .13, .125, .10, ry(math.pi / 2), (.85, 1.1))
            for s in (-1, 1): cone(b, (-.07, s * .25, .90), .135, .02, .26, rz(0) @ rx(-s * .55) @ ry(-.75), (.45, 1))
            for i in range(24): q = i / 23; a = q * 9; el((.90 + .16 * q, .07 * math.sin(a), .52 + .07 * math.cos(a) + .1 * q), (.03, .03, .03), seg=8)
        if kind == 'donkey':
            el((-.30, 0, .56), (.23, .185, .165)); el((-.40, 0, .53), (.13, .175, .13))
            for s in (-1, 1): el((.06, s * .27, 1.10), (.065, .10, .32), rx(-s * .28))
            for i in range(14): q = i / 13; el((.88 + .10 * q, .1, .5 - .35 * q), (.035 + (.04 if q > .75 else 0),) * 3, seg=8)
        me = bpy.data.meshes.new('b'); b.to_mesh(me); b.free(); o = bpy.data.objects.new('b', me); sc.collection.objects.link(o)
        md = o.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = .013; md.use_smooth_shade = True; s_ = o.modifiers.new('s', 'SMOOTH'); s_.factor = .5; s_.iterations = 9 if kind != 'cutlet' else 4
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); n = len(me.vertices); P = np.zeros(n * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); Nn = np.zeros(n * 3); me.vertices.foreach_get('normal', Nn); Nn = Nn.reshape(-1, 3)
        if kind == 'cutlet': P += Nn * (.016 * noise3(P, 30, 1) + .012 * noise3(P, 75, 2) + .010 * noise3(P, 140, 4))[:, None]
        P[:, 2] *= TOP / P[(abs(P[:, 0]) < .1) & (abs(P[:, 1]) < .1), 2].max()
        me.vertices.foreach_set('co', P.ravel()); C = np.clip(coat(ct, P), 0, 1); at = me.color_attributes.new('coat', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[C, np.ones(n)].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()
        rough = {'pig': .42, 'flea': .16, 'cutlet': .62}.get(kind, .8); skin = mat(f'skin_{kind}_{ct}', rough=rough, attr='coat', coatw=1. if kind == 'flea' else .25 if kind == 'pig' else 0, sheen=.3 if kind == 'pig' else 0, sss=.0)
        base = bpy.data.collections.new(f'AN_{kind}_{ct}'); op = bpy.data.collections.new(f'OP_{kind}_{ct}'); sh = bpy.data.collections.new(f'SH_{kind}_{ct}'); link('skin', me, skin, base)
        def snap(y, z, off=0.): k = np.argmin((P[:, 1] - y) ** 2 + (P[:, 2] - z) ** 2 + 1e3 * (P[:, 0] > 0)); d = np.hypot(P[:, 1] - y, P[:, 2] - z); w = d < .03; return float(P[w, 0].min()) - off if w.any() else float(P[k, 0]) - off
        ey, ez, er = dict(cat=(.155, .70, .098), cat2=(.155, .70, .098), dog=(.145, .72, .082), monkey=(.115, .715, .080), pig=(.155, .72, .072), donkey=(.17, .74, .085), flea=(.15, .70, .12), cutlet=(.14, .66, .10))[kind]; clear = [(0., s * ey, ez, er * 1.0) for s in (-1, 1)]
        # fur: real hair curves
        ln = FUR[kind]
        if ln:
            me.calc_loop_triangles(); tr = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', tr); tr = tr.reshape(-1, 3); a, b_, c_ = (P[tr[:, i]] for i in range(3)); ar = np.linalg.norm(np.cross(b_ - a, c_ - a), axis=1); cnt = 30000; r = np.random.default_rng(3); ti = r.choice(len(tr), cnt, p=ar / ar.sum()); u = np.sqrt(r.random(cnt)); v = r.random(cnt); w = np.c_[1 - u, u * (1 - v), u * v]; pt = (P[tr[ti]] * w[..., None]).sum(1); nn = (Nn[tr[ti]] * w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; cl = (C[tr[ti]] * w[..., None]).sum(1)
            keep = pt[:, 2] > .02
            for _, yy, zz, rr in clear: keep &= ~((np.hypot(pt[:, 1] - yy, pt[:, 2] - zz) < rr * .95) & (pt[:, 0] < 0))
            keep &= ~((np.hypot(pt[:, 1], pt[:, 2] - .61) < .035) & (pt[:, 0] < -.2)); pt, nn, cl = pt[keep], nn[keep], cl[keep]; m = len(pt); x, y, z = pt.T
            l = ln * (1 + .35 * noise3(pt, 16, 2)) * r.uniform(.65, 1.15, m); l *= 1 - .55 * smooth(-.02, -.22, x) * smooth(.42, .5, z); l *= 1 - .6 * smooth(.92, 1.0, z); l *= 1 + .5 * smooth(-.02, -.12, x) * smooth(.5, .42, z) * smooth(.12, .2, z); l *= np.where(np.hypot(x, y) < .13, np.where(z > .85, .45, 1), 1)
            flow = np.c_[.55 * np.ones(m), .25 * np.sign(y) * np.minimum(1, abs(y) * 5), -.75 * np.ones(m)]; fc = smooth(0, -.2, x) * smooth(.4, .5, z); rad = np.c_[np.zeros(m), y, z - .6]; rad /= np.linalg.norm(rad, axis=1)[:, None] + .05; flow = flow * (1 - fc[:, None]) + rad * fc[:, None]; flow -= nn * (flow * nn).sum(1)[:, None]; flow += .28 * np.stack([noise3(pt, 22, s) for s in (31, 32, 33)], 1) + r.normal(0, .13, (m, 3)); d0 = nn * .75 + flow * .55; d0 /= np.linalg.norm(d0, axis=1)[:, None]; d1 = nn * .25 + flow * 1.; d1 /= np.linalg.norm(d1, axis=1)[:, None]
            Q = np.stack([pt - nn * .004, pt + d0 * l[:, None] * .36, pt + (d0 * .62 + d1 * .10) * l[:, None], pt + (d0 * .72 + d1 * .40) * l[:, None]], 1).astype(np.float32)
            hc = bpy.data.hair_curves.new('fur'); hc.add_curves([4] * m); hc.attributes['position'].data.foreach_set('vector', Q.ravel()); ra = hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(np.array([.0042, .0036, .0024, .0005], np.float32), m)); cc = hc.attributes.new('coat', 'FLOAT_COLOR', 'CURVE'); cj = np.clip(cl * r.uniform(.78, 1.22, m)[:, None], 0, 1); cc.data.foreach_set('color', np.c_[cj, np.ones(m)].ravel().astype(np.float32)); hc.materials.append(mat(f'fur_{kind}_{ct}', rough=.55, attr='coat', sheen=.25)); base.objects.link(bpy.data.objects.new('fur', hc))
        # face
        iris = {'cat': 'green', 'cat2': 'amber', 'dog': 'brown', 'monkey': 'brown', 'pig': 'blue', 'donkey': 'brown', 'flea': 'amber', 'cutlet': 'brown'}[kind]; iris = 'blue' if ct == 'siam' else 'amber' if ct in ('cream', 'grey') else iris; whit = kind in ('flea', 'cutlet', 'pig', 'monkey')
        sph = lambda r, sg=28: mesh(lambda q: ell(q, (0, 0, 0), r, seg=sg))
        for s in (-1, 1):
            ex = snap(s * ey, ez) + er * .52; e_ = Vector((ex, s * ey, ez)); look = Vector((-1, s * .10, .22)).normalized(); R3 = look.to_track_quat('X', 'Z').to_matrix().to_4x4()
            link('eye', sph((er,) * 3), M['white'] if whit else IR[iris], op, e_)
            if whit: link('ir', mesh(lambda q: ell(q, (er * .52, 0, 0), (er * .54, er * .64, er * .64), seg=24)), IR[iris], op, e_, R3.to_euler())
            sx = (.42 if cat else .62) if not whit else .42; link('pu', mesh(lambda q: ell(q, (er * .56, 0, 0), (er * .55, er * sx, er * (.68 if cat else .62 if not whit else .42)), seg=24)), M['pupil'], op, e_, R3.to_euler())
            for a_, b_, g_ in ((.32, .36, .20), (-.28, -.25, .10)): link('gl', sph((er * g_,) * 3, 12), M['glint'], op, e_ + (R3 @ Vector((1, 0, 0))) * er * .97 + Vector((-.012, er * a_, er * b_)))
            arc = [(snap(s * ey + er * .95 * math.cos(q), ez + er * .75 * math.sin(q) - er * .25, .016 + ln * .35), s * ey + er * .95 * math.cos(q), ez + er * .75 * math.sin(q) - er * .25) for q in np.linspace(.12, math.pi - .12, 14)]; link('shut', tube(arc, .015), M['line'], sh)
            if cat:
                link('inear', mesh(lambda q: cone(q, (0, 0, 0), .095, .008, .20, None, (.35, 1))), M['pink'], base, (-.055, s * .235, .935), (rx(-s * .30) @ ry(.06)).to_euler())
                for k in range(3): p0 = Vector((snap(s * .10, .575) - .01, s * .11, .565 + .02 * k)); link('wh', tube([tuple(p0 + Vector((-.03 * math.sin(q * 2.2), s * .40 * q, (.05 * (k - 1)) * q - .05 * q * q))) for q in np.linspace(0, 1, 8)], .0035), M['whisk'], base)
            if kind == 'monkey': link('nl', sph((.012, .016, .010), 10), M['line'], base, (snap(s * .035, .60, .002), s * .035, .60))
            if kind in ('pig', 'donkey'): yy, zz = (.045, .575) if kind == 'pig' else (.075, .56); link('nl', sph((.014, .024 if kind == 'pig' else .022, .036 if kind == 'pig' else .028), 12), M['line'], base, (snap(s * yy, zz, .0), s * yy, zz))
            if kind in ('flea', 'cutlet'):
                for k in range(3 if kind == 'flea' else 1):
                    x0 = .05 + .24 * k; link('leg', tube([(x0, s * .22, .36), (x0 - .05, s * .46, .44 - .05 * k), (x0 - .10, s * .52, .16), (x0 - .20, s * .56, .02)] if kind == 'flea' else [(-.02, s * .40, .46), (-.12, s * .56, .40), (-.18, s * .60, .56)], .026 if kind == 'flea' else .022), M['line'] if kind == 'flea' else skin, base)
                if kind == 'flea': link('ant', tube([(-.12, s * .12, .88), (-.22, s * .26, 1.06), (-.34, s * .34, 1.12)], .013), M['line'], base); link('antb', sph((.032,) * 3, 14), M['line'], base, (-.34, s * .34, 1.12))
            if kind in ('pig', 'monkey', 'cutlet'): link('blush', sph((.012, .055, .035), 14), M['nose' if kind != 'pig' else 'pink'], base, (snap(s * .23, .595, -.004), s * .23, .595))
        def smile(y0, z0, w, d, r_=.0085, off=.02): return tube([(snap(y0 + w * q, z0 + d * (q * q - 1), off), y0 + w * q, z0 + d * (q * q - 1)) for q in np.linspace(-1, 1, 14)], r_)
        if cat:
            link('nose', mesh(lambda q: ell(q, (0, 0, 0), (.028, .042, .027))), M['nose'], base, (snap(0, .612, .012), 0, .612))
            for s in (-1, 1): link('mouth', smile(s * .036, .562, .036, .022, .0075, .030), M['line'], base)
        if kind == 'dog': link('nose', sph((.045, .065, .045)), M['dnose'], base, (snap(0, .625, -.005), 0, .63)); link('tongue', mesh(lambda q: ell(q, (0, 0, 0), (.022, .055, .10))), M['tongue'], base, (snap(0, .47, .0), 0, .455), (0, .25, 0)); link('collar', mesh(lambda q: ell(q, (0, 0, 0), (.05, .05, .05))), M['gold'], base, (snap(0, .35, .06), 0, .35))
        if kind in ('monkey', 'flea', 'cutlet', 'pig', 'donkey'): zz, w = dict(monkey=(.53, .11), flea=(.54, .08), cutlet=(.50, .10), pig=(.44, .08), donkey=(.485, .09))[kind]; link('mouth', smile(0, zz, w, .045, .010, .006), M['line'], base)
        if kind == 'cutlet':
            link('plate', mesh(lambda q: (cone(q, (0, 0, .03), .40, .60, .05, seg=48), cone(q, (0, 0, .012), .30, .40, .024, seg=48))), M['plate'], base); link('lemon', mesh(lambda q: ell(q, (0, 0, 0), (.13, .13, .10))), M['lemon'], base, (-.30, .34, .12))
            for k in range(9): link('herb', sph((.05, .035, .02), 10), M['herb'], base, (-.36 + .05 * rng.random(), -.34 + .16 * rng.random(), .08 + .06 * rng.random()), tuple(rng.uniform(0, 3, 3)))
        for c in (op, sh): i = bpy.data.objects.new('bi', None); i.instance_type = 'COLLECTION'; i.instance_collection = base; c.objects.link(i)
        return op, sh
    AN = {(k, c): animal(k, c) for k, cs in COATS.items() for c in cs}; print('animals', len(AN), flush=True)
    tile = bpy.data.collections.new('TILE')
    def inst(name, col, loc, rot, s, to=tile): o = bpy.data.objects.new(name, None); o.instance_type = 'COLLECTION'; o.instance_collection = col; o.location = loc; o.rotation_euler = rot; o.scale = (s,) * 3 if not hasattr(s, '__len__') else s; to.objects.link(o); return o
    # ---- giant floor piano
    ivory = [mat(f'ivory{i}', tuple(.72 * (.22 + .78 * v / max(r[4])) for v in r[4]), .16, coatw=.6) for i, r in enumerate(ROOMS)]; ebony = mat('ebony', (.012, .011, .012), .13, coatw=1)
    def bev(lx, ly, lz, w=.025):
        def fn(b): bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((lx, ly, lz, 1))); bmesh.ops.bevel(b, geom=b.edges[:], offset=w, segments=3, profile=.5, affect='EDGES')
        return fn
    wks = [mesh(bev(S - .045, 3.7, .30)) for _ in ROOMS]; [w_.materials.append(m_) for w_, m_ in zip(wks, ivory)]; bk = mesh(bev(S * .56, 1.55, .34, .04)); bk.materials.append(ebony); hits = {n[0]: i for i, n in enumerate(N_)}
    def cyc(ob, prop, seq):                                      # keyframes that repeat every T
        for k in (-1, 0, 1):
            for f, v in seq:
                fr = f + k * NF
                if -NF <= fr <= 2 * NF: setattr(ob, prop, v); ob.keyframe_insert(prop, frame=fr)
    for i in range(64):
        x = i * S; o = link(f'KEY{i}', wks[i // 8], None, tile, (x, .45, KZ - .15))
        if i % 7 not in (2, 6): link(f'BK{i}', bk, None, tile, (x + S / 2, 1.52, KZ + .02))
        if i in hits:
            m_ = ivory[i // 8].copy(); m_.name = f'KG{hits[i]}'; I_ = m_.node_tree.nodes['Principled BSDF'].inputs; q_ = ROOMS[i // 8][4]; I_['Emission Color'].default_value = (*[.12 + .88 * v / max(q_) for v in q_], 1); o.data = o.data.copy(); o.data.materials[0] = m_; t = HT[hits[i]] * FPS; cyc(o, 'location', [(t - 1, (x, .45, KZ - .15)), (t + 1.5, (x, .45, KZ - .20)), (t + 9, (x, .45, KZ - .15))])
    link('frame1', mesh(bev(L, .16, .34, .03)), mat('lacquer', (.25, .02, .02), .15, coatw=1), tile, (L / 2, -1.50, .10)); link('frame2', mesh(bev(L, .22, .50, .03)), bpy.data.materials['lacquer'], tile, (L / 2, 2.42, .18))
    # ---- the hit animals
    for i, (u, kd, _) in enumerate(N_):
        kind = ROOMS[u // 8][3]; cs = COATS[kind]; op, sh = AN[kind, cs[(i * 3 + u // 8) % len(cs)] if kind != 'cat' or i else 'orange']; s = SZ[kd]; x = u * S; t = HT[i] * FPS; w = 1.; yaw = .10 * math.sin(i * 2.1); r = (0, 0, yaw); q = s
        o1 = inst(f'HIT{i}o', op, (x, YH[i], KZ), r, s); o2 = inst(f'HIT{i}s', sh, (x, YH[i], KZ), r, s); sq = lambda z: (s * (1 + (1 - z) * .55), s * (1 + (1 - z) * .55), s * z); seq = [(t - 1.2, sq(1.)), (t, sq(.985)), (t + 2.2, sq(.70)), (t + 5.5, sq(1.13)), (t + 9, sq(.94)), (t + 13, sq(1.03)), (t + 17, sq(1.))]
        for o in (o1, o2): cyc(o, 'scale', seq)
        for o, on in ((o1, True), (o2, False)):
            for k in (-1, 0, 1):
                for f, v in ((math.floor(t) - 12, not on), (math.ceil(t), on), (math.ceil(t) + 22, not on)):
                    if -NF <= f + k * NF <= 2 * NF: o.hide_render = v; o.keyframe_insert('hide_render', frame=f + k * NF)
    # ---- rooms
    X = assets + '/tex/'; fl = mat('floor', img=X + 'herringbone_parquet_diff.jpg', nor=X + 'herringbone_parquet_nor.jpg', rgh=X + 'herringbone_parquet_rough.jpg', scale=(11 / L,) * 3, mul=(.85, .62, .45)); link('FLOOR', mesh(lambda b: bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=1)), fl, tile, (L / 2, 0, 0), sc_=(L / 2, 6, 1))
    rug = mat('rug', img=X + 'quatrefoil_jacquard_fabric_diff.jpg', nor=X + 'quatrefoil_jacquard_fabric_nor.jpg', rough=.95, scale=(26 / L,) * 3, mul=(.9, .55, .45)); link('RUG', mesh(bev(L, 6.4, .05, .01)), rug, tile, (L / 2, .4, .02)); W2 = 5.6; H = 5.4; RL = 8 * S; x0 = -.5 * S - .1
    trim = mat('trim', (.90, .86, .78), .35); bulb = mat('bulb', (1, .62, .28), emi=5.); cl = mat('ceil', (.80, .72, .62), .9); strip = [mat(f'strip{i}', tuple(min(1, .25 + .9 * c) for c in r[4]), emi=2.4) for i, r in enumerate(ROOMS)]
    link('CEIL', mesh(lambda b: bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=1)), cl, tile, (L / 2, 0, H), (math.pi, 0, 0), (L / 2, 6, 1))
    lib = {}
    def lo(role):
        if role in lib: return lib[role]
        bf = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{assets}/{role}/{role}.gltf'); new = [o for o in bpy.data.objects if o not in bf]; bpy.context.view_layer.update(); col = bpy.data.collections.new('P_' + role); A = np.array([tuple(o.matrix_world @ Vector(v)) for o in new if o.type == 'MESH' for v in o.bound_box]); a, b = A.min(0), A.max(0)
        for o in new:
            for z in list(o.users_collection): z.objects.unlink(o)
            col.objects.link(o)
        col.instance_offset = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2]); lib[role] = (col, b - a); return lib[role]
    def put(role, x, side, k=2.4, dy=0., z=0., turn=0.):       # stands against the left (+1) or right (-1) wall, front towards the piano
        col, d = lo(role); y = side * (W2 - .12 - dy - d[1] * k / 2); inst('f_' + role, col, (x, y, z), (0, 0, (0 if side > 0 else math.pi) + turn), k); return d * k
    FUR_ = [[('sofa_02', 3.2, -1, 2.3), ('potted_plant_01', .8, 1, 2.6), ('wooden_bookshelf_worn', 3.4, 1, 2.2), ('Ukulele_01', 5.6, 1, 2.8)], [('ArmChair_01', 2.2, 1, 2.6), ('modern_wooden_cabinet', 3.4, -1, 2.3), ('potted_plant_04', 5.4, 1, 3.4), ('wicker_basket_01', 5.6, -1, 2.6)], [('scandinavian_masonry_heater', 3.2, 1, 1.9), ('sofa_02', 3.4, -1, 2.3), ('cardboard_box_01', 5.6, 1, 2.6)], [('pachira_aquatica_01', 1.2, 1, 2.4), ('Rockingchair_01', 3.2, -1, 2.6), ('vintage_grandfather_clock_01', 4.0, 1, 2.1), ('potted_plant_02', 5.5, -1, 2.8)],
            [('vintage_day_bed', 3.2, -1, 2.0), ('Television_01', 3.2, 1, 2.8), ('Ottoman_01', 5.3, 1, 2.6)], [('wooden_bookshelf_worn', 3.2, -1, 2.2), ('ArmChair_01', 3.0, 1, 2.6), ('wicker_basket_01', 5.4, 1, 2.8), ('potted_plant_01', .9, -1, 2.6)], [('vintage_grandfather_clock_01', 1.6, -1, 2.1), ('sofa_02', 3.6, 1, 2.3), ('potted_plant_04', 4.6, -1, 3.2)], [('scandinavian_masonry_heater', 3.0, -1, 1.9), ('modern_wooden_cabinet', 3.4, 1, 2.3), ('pachira_aquatica_01', 5.6, -1, 2.3)]]
    def arch(b, w=8.2, h=4.75):                                 # partition with a round-topped opening
        n = 28; A = [(-w / 2, 0)] + [(-w / 2 * math.cos(math.pi * i / n), h - w / 2 * .62 + w / 2 * .62 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(w / 2, 0)]; B = []
        for (y, z) in A:
            if y <= -w / 2 + 1e-6: B.append((-6, z))
            elif y >= w / 2 - 1e-6: B.append((6, z))
            else: B.append((y * 6 / (w / 2), H + .1))
        for xx, fl_ in ((-.11, 1), (.11, 0)):
            va = [b.verts.new((xx, *p)) for p in A]; vb = [b.verts.new((xx, *p)) for p in B]
            for i in range(len(A) - 1): b.faces.new((va[i], va[i + 1], vb[i + 1], vb[i]) if fl_ else (vb[i], vb[i + 1], va[i + 1], va[i]))
            if fl_: first = va
        for i in range(len(A) - 1): b.faces.new((first[i], va[i], va[i + 1], first[i + 1]))
    arcp = [(-4.1, z) for z in np.linspace(.05, 2., 6)] + [(-4.1 * math.cos(math.pi * i / 40), 4.75 - 2.542 + 2.542 * math.sin(math.pi * i / 40)) for i in range(41)] + [(4.1, z) for z in np.linspace(2., .05, 6)]
    for i, (_, _, _, kind, c) in enumerate(ROOMS):
        xs = x0 + i * RL; wm = mat(f'wall{i}', img=X + 'white_plaster_02_diff.jpg', nor=X + 'white_plaster_02_nor.jpg', rough=.85, scale=(13 / L,) * 3, mul=c)
        for s in (-1, 1): link('wall', mesh(bev(RL, .1, H, .001)), wm, tile, (xs + RL / 2, s * W2, H / 2)); link('skirt', mesh(bev(RL, .12, .42, .02)), trim, tile, (xs + RL / 2, s * (W2 - .06), .21)); link('rail', mesh(bev(RL, .10, .14, .02)), trim, tile, (xs + RL / 2, s * (W2 - .06), H - .3))
        link('arch', mesh(arch, False), wm, tile, (xs, .30, 0)); link('led', tube([(-.13, y * .99 + .30, z * .995) for y, z in arcp], .045), strip[i], tile, (xs, 0, 0))
        for k, (role, x, s, sz) in enumerate(FUR_[i]): put(role, xs + x + .2, s, sz, .12)
        for s in (-1, 1):
            for x, role, k_ in ((3.2, 'hanging_picture_frame_01', 3.4), (5.3, 'fancy_picture_frame_01', 3.0)) if (i + s) % 2 else ((1.4, 'fancy_picture_frame_01', 3.2),): put(role, xs + x, s, k_, .02, 3.1)
        # lamps: a glowing globe on a cord over each side + one soft ceiling light
        for s in (-1, 1): link('cord', mesh(lambda b: cone(b, (0, 0, 0), .012, .012, 1.3)), M['line'], tile, (xs + RL / 2, s * 2.7, H - .6)); link('globe', mesh(lambda b: ell(b, (0, 0, 0), (.24,) * 3)), bulb, tile, (xs + RL / 2, s * 2.7, H - 1.4))
        la = bpy.data.lights.new('ROOM', 'AREA'); la.shape = 'RECTANGLE'; la.size = 4.; la.size_y = 5.; la.energy = 1000; la.color = (1, .80, .58)
        lf = bpy.data.lights.new('KEYL', 'AREA'); lf.size = 1.6; lf.energy = 260; lf.color = (1, .86, .70)
        for j in (-1, 0, 1):
            o = bpy.data.objects.new('ROOM', la); o.location = (xs + RL / 2 + j * L, 0, H - .1); sc.collection.objects.link(o); o.visible_camera = False
        # spectators beside the piano
        cs = COATS[kind]
        for k, (dx, y, s) in enumerate(((1.6, -2.35, .8), (3.4, -2.8, 1.05), (5.2, -2.3, .7), (2.6, 3.25, .95), (4.6, 3.1, .75))): op, sh = AN[kind, cs[(k * 2 + 1) % len(cs)]]; tt = T0 + (xs + dx) / V; ph = tt * FPS; o = inst(f'SPEC{i}_{k}', op, (xs + dx, y, .045), (0, 0, 0), s); a0 = math.atan2(y, 2.6); cyc(o, 'rotation_euler', [(ph - 34, (0, 0, a0 * .55)), (ph - 8, (0, 0, a0 * 1.0)), (ph + 14, (0, 0, a0 * 1.9)), (ph + 40, (0, 0, a0 * 1.9)), (ph + 46, (0, 0, a0 * .55))]); cyc(o, 'location', [(ph - 30 + 15 * q + e, (xs + dx, y, .045 + (.16 if e else 0))) for q in range(4) for e in (0, 5)])
    # follow light: soft key from behind the camera so the faces are always lit
    # ---- marble (glass, twisted ribbons)
    A = bpy.data.objects.new('MARBLE', None); sc.collection.objects.link(A); gm = bpy.data.materials.new('GLASS'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear(); g = nt.nodes.new('ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = 0; g.inputs['IOR'].default_value = 1.45; ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(g.outputs[0], ou.inputs[0]); link('M_glass', mesh(lambda b: ell(b, (0, 0, 0), (R,) * 3, seg=72)), gm, sc.collection).parent = A
    for k, col in enumerate(((1, .10, .02), (1, .80, .12), (.02, .35, 1), (1, .04, .30))):
        P = []; F = []; n = 48
        for i in range(n + 1):
            z = -.24 + .48 * i / n; r = .215 * math.sqrt(max(0, 1 - (z / .245) ** 2)); a = k * math.pi / 2 + 4.2 * z / .24
            for j in range(5): rr = r * (.12 + .88 * j / 4); a2 = a + .35 * j / 4; P.append((rr * math.cos(a2), rr * math.sin(a2), z))
        for i in range(n):
            for j in range(4): q = i * 5 + j; F.append((q, q + 1, q + 6, q + 5))
        me = bpy.data.meshes.new('rb'); me.from_pydata(P, [], F); me.polygons.foreach_set('use_smooth', [True] * len(F)); link('core', me, mat(f'core{k}', col, .3, emi=.8), sc.collection).parent = A
    turns = round(L / R / 2 / math.pi)
    for f in range(-2, NF + 3): p = pos(f / FPS); A.location = p; A.rotation_euler = (.45 * math.sin(2 * math.pi * f / NF), 2 * math.pi * turns * f / NF, .3); A.keyframe_insert('location', frame=f); A.keyframe_insert('rotation_euler', frame=f)
    # ---- little hearts and stars that fly off each hit (mesh rewritten every frame)
    sp = bpy.data.meshes.new('SPK'); sm = mat('spk', (1, .5, .2), attr='col', emi=1.); nt = sm.node_tree; nt.links.new(next(n for n in nt.nodes if n.type == 'ATTRIBUTE').outputs['Color'], nt.nodes['Principled BSDF'].inputs['Emission Color']); nt.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.2; link('SPK', sp, sm, sc.collection)
    # ---- instances of the tile, camera
    for i in range(-1, 3): inst(f'T{i}', tile, (i * L, 0, 0), (0, 0, 0), 1, sc.collection)
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(54); cam.rotation_mode = 'QUATERNION'; lq = None; w = 2 * math.pi / T; fo = bpy.data.objects.new('FOL', lf); sc.collection.objects.link(fo)
    zz = np.array([pos(f / FPS)[2] for f in range(NF)]); K_ = np.exp(-.5 * (np.arange(-40, 41) / 14.) ** 2); K_ /= K_.sum(); zf = np.convolve(np.r_[zz[-40:], zz, zz[:40]], K_, 'valid'); yy = np.array([pos(f / FPS)[1] for f in range(NF)]); yf = np.convolve(np.r_[yy[-40:], yy, yy[:40]], K_, 'valid')
    for f in range(-2, NF + 3):
        t = f / FPS; x, y, z = pos(t); ys = yf[f % NF]; loc = Vector((x - 3.75 - .25 * math.sin(w * 2 * t), 1.05 * ys + .30 * math.sin(w * 2 * t + .6), 2.62 + .20 * math.sin(w * 3 * t) + .35 * (zf[f % NF] - 1.5))); tg = Vector((x + 2.6, 1.0 * ys + .06, 1.02 + .25 * (zf[f % NF] - 1.5))); q_ = (tg - loc).to_track_quat('-Z', 'Y')
        if lq and q_.dot(lq) < 0: q_.negate()
        lq = q_; cam.location = loc; cam.rotation_quaternion = q_; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); fo.location = (x - 3.2, -1.6, 4.3); fo.rotation_euler = (Vector((x + 1.4, 0, .6)) - fo.location).to_track_quat('-Z', 'Y').to_euler(); fo.keyframe_insert('location', frame=f)
    fo.visible_glossy = True; cd.dof.use_dof = True; cd.dof.focus_distance = 4.5; cd.dof.aperture_fstop = 2.0
    for a in bpy.data.actions:
        for ly in a.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR' if fc.data_path in ('color',) or len(fc.keyframe_points) > NF else 'BEZIER'
    wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (1, .72, .50, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .60; wd.light_settings.distance = 3.
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.use_adaptive_sampling = False; c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces_render = 1; c.use_light_tree = False; c.max_bounces = 5; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 5; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    sc.cycles_curves.shape = 'RIBBONS'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = .30; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .35; sc.render.use_persistent_data = True
    json.dump(dict(T=T, nfr=NF, hits=[(t, i) for i, t in enumerate(HT)], credits=[]), open(work + '/plan.json', 'w')); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=work + '/scene.blend', compress=False); print('built', len(bpy.data.objects), 'objects', flush=True)

def _shape(kind, n=20):
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    if kind: p = np.c_[16 * np.sin(q) ** 3, 13 * np.cos(q) - 5 * np.cos(2 * q) - 2 * np.cos(3 * q) - np.cos(4 * q)] / 16
    else: r = np.where(np.arange(n) % 4 < 1, 1., np.where(np.arange(n) % 4 == 2, .42, .62)); p = np.c_[np.sin(q), np.cos(q)] * r[:, None]
    return p
def sparks(f):
    import bpy
    V_, F_, C_ = [], [], []; cols = ((1, .12, .22), (1, .62, .08), (.15, .75, 1), (1, .30, .65))
    for i, t in enumerate(HT):
        for sh in (0, 1):
            s = f / FPS + sh * T - t
            if not 0 <= s < .75: continue
            r = np.random.default_rng(i * 7 + 1); x, y0, z = N_[i][0] * S - sh * L, YH[i], ztop(i)
            for k in range(9):
                a = 2 * math.pi * (k + r.random()) / 9; v = r.uniform(1.4, 2.4); p = np.array([x - .15 + .5 * math.cos(a) * v * s + V * .35 * s, y0 + math.sin(a) * v * s * 1.05, z + .1 + r.uniform(1.6, 3.) * s - 4.2 * s * s]); q = _shape(k % 3 != 0) * r.uniform(.05, .085) * min(1, s / .06) * max(0, 1 - (s / .75) ** 3); w = r.uniform(-.5, .5) + s * 3 * r.uniform(-1, 1); c, d = math.cos(w), math.sin(w); q = q @ np.array([[c, d], [-d, c]]); n = len(V_); V_ += [(p[0], p[1] - a_, p[2] + b_) for a_, b_ in q]; F_.append(list(range(n, n + len(q)))); C_ += [(*cols[k % 4], 1)] * len(q)
    for i, t in enumerate(HT): q = (f / FPS - t + 1 / 60) % T; bpy.data.materials[f'KG{i}'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.2 * math.exp(-q / .28) if q < 2 else 0.
    me = bpy.data.objects['SPK'].data; me.clear_geometry(); me.from_pydata(V_ or [(0, 0, -50)] * 3, [], F_ or [[0, 1, 2]]); a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.array(C_ or [(0, 0, 0, 1)] * 3, np.float32).ravel()); me.update()
def render(work, secs, frames=None, res=None, spp=None, out='frames'):
    import bpy; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=work + '/scene.blend'); sc = bpy.context.scene; d = f'{work}/{out}'; os.makedirs(d, exist_ok=True); w, h = res or (810, 1440); sc.render.resolution_x, sc.render.resolution_y = w, h; sc.cycles.samples = spp or 8; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; J = [f for f in (frames or range(NF)) if not os.path.exists(f'{d}/{f:04d}.png')]; n = 0
    for f in J:
        if time.time() - t0 > secs: break
        sparks(f); sc.frame_set(f); sc.cycles.seed = f; sc.render.filepath = f'{d}/tmp_{f:04d}.png'; bpy.ops.render.render(write_still=True); os.replace(f'{d}/tmp_{f:04d}.png', f'{d}/{f:04d}.png'); n += 1; print(f'frame {f} {(time.time() - t0) / n:.1f} s each', flush=True)
    print(f'done {n}, left {len(J) - n}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('--work', default='.'); p.add_argument('--assets', default='/home/claude/w/dl'); p.add_argument('--secs', type=float, default=1e9); p.add_argument('--out'); p.add_argument('--meta'); p.add_argument('--frames'); p.add_argument('--res'); p.add_argument('--spp', type=int); p.add_argument('--test', action='store_true'); a = p.parse_args(); W = os.path.abspath(a.work)
    if a.cmd == 'build': build(W, a.assets)
    elif a.cmd == 'render': render(W, a.secs, [int(x) for x in a.frames.split(',')] if a.frames else None, [int(x) for x in a.res.split('x')] if a.res else None, a.spp, 'test' if a.test else 'frames')
    else:
        import petrun_av as V2
        if a.cmd == 'final': sys.exit(0 if V2.final(W, a.out, a.meta) else 1)
        elif a.cmd == 'sound': V2.sound(W)
        elif a.cmd == 'fetch': V2.fetch(a.assets)
        else: import glassrun_av as A; sys.exit(0 if A.check(W, a.out) else 1)
