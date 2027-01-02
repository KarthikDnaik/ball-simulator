"""FLAGRACE: six marbles painted as country flags race along a 96-key piano over the sea and play the Can-Can. Every note = all marbles landing together.
The key under the last one drops away every few bars until one flag crosses the finish; then the others fall back in for the next race (that is the loop).
  python3 flagrace.py plan|build|render|final|sound|check --work W [--assets DIR] [--secs 560] [--frames 0,60 --res 405x720 --spp 8 --test] [--out F.mp4 --meta F.json]
DIR holds qwantani/belfast puresky HDRs from Poly Haven (fetch). The race is scripted by race(seed): change SEED, FL or LAND for a new race. Render is resumable."""
import os, sys, json, math, argparse, time
import numpy as np, warnings; warnings.filterwarnings("ignore", category=DeprecationWarning)
HERE = os.path.dirname(os.path.abspath(__file__)); THM = os.path.join(HERE, 'assets', 'themes'); FPS = 30; Q = .4; T0 = .2; T = 48 * Q; NF = round(T * FPS); V = 4.8; P = V * Q / 2; NK = 96; L = V * T; R = .48; G = 22.; LP = 1.0; WZ = -1.7
_H = [(60, 2), (62, .5), (65, .5), (64, .5), (62, .5), (67, 1), (67, 1), (67, .5), (69, .5), (64, .5), (65, .5), (62, 1), (62, 1), (62, .5), (65, .5), (64, .5), (62, .5)]; _1 = [(60, .5), (72, .5), (71, .5), (69, .5), (67, .5), (65, .5), (64, .5), (62, .5)]; _2 = [(60, .5), (67, .5), (62, .5), (64, .5), (60, 1), (67, 1)]
MEL = _H + _1 + _H + _1 + _H + _2
def notes():
    b = 0; o = []
    for m, d in MEL: o.append((b, m + 12, d)); b += d
    assert b == 48, b; return o
N_ = notes(); HB = [n[0] for n in N_]; HT = [T0 + b * Q for b in HB]; M = len(N_)
FL = [('us', 'USA', (.05, .12, .8)), ('in', 'INDIA', (1, .38, .03)), ('br', 'BRAZIL', (.02, .75, .12)), ('jp', 'JAPAN', (1, .03, .08)), ('gb', 'UK', (.35, .05, .9)), ('fr', 'FRANCE', (.05, .3, 1))]; NM = len(FL)
OUT = [8, 14, 20, 28, 36]; SPL = [9, 15, 21, 29, 37]; FIN = 40; assert all(b in HB for b in OUT + SPL + [FIN]); SEED = 2917
sst = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., u)))
def race(seed):
    """offsets d[marble][onset] in keys, lanes y[marble][onset], order of elimination"""
    r = np.random.default_rng(seed); gone = list(r.permutation(NM)); win = gone.pop(); d = np.zeros((NM, M), int); alive = list(range(NM)); kout = {HB.index(b): g for b, g in zip(OUT, gone)}; marks = [0] + OUT + [44]; tg = {}
    for j in range(len(marks) - 1):
        al = [i for i in range(NM) if i not in gone[:j]]; a, b = marks[j], marks[j + 1]; n = len(al)
        def deal(last):
            o = list(r.permutation(al)); s = [int(v) for v in np.round(np.linspace(min(2, n // 2), -3 if n > 3 else -2 if n > 1 else 0, n))] if n > 1 else [0]
            if last is not None: o.remove(last); o.append(last)
            return dict(zip(o, s))
        mid = a + (b - a) * .5; tg[j] = (mid, deal(None) if n > 1 else {al[0]: 1}, deal(gone[j]) if j < len(gone) else {al[0]: 0})
    for k in range(M - 1):
        b = HB[k]; n = round(N_[k][2] * 2); j = max(q for q in range(len(marks) - 1) if marks[q] <= b) if b < 44 else len(marks) - 2; mid, t1, t2 = tg[j]
        for i in range(NM):
            if i in gone[:sum(o <= b for o in OUT)]: d[i, k + 1] = d[i, k]; continue
            w = (t1 if HB[k + 1] <= mid else t2).get(i, 0); w = 0 if b >= 42 else w; s = int(np.clip(w - d[i, k], -n, n)); s = int(np.clip(s, -2, 2)); s = 0 if s and n == 1 and r.random() < .25 else s; d[i, k + 1] = d[i, k] + s
    y0 = (np.arange(NM) - (NM - 1) / 2) * -LP; y = np.zeros((NM, M + 1)); y[:, 0] = y0
    for k in range(M):
        b = HB[k]; al = [i for i in range(NM) if i not in gone[:sum(o <= b for o in OUT)]]; n = len(al); sp = 1. + .16 * (NM - n) / NM * 2
        for i in range(NM):
            if i not in al: y[i, k + 1] = y[i, k]; continue
            t = ((n - 1) / 2 - al.index(i)) * sp if b < 43 else y0[i]; mv = (.55 if b < 43 else .8) * N_[k][2] if b < 47 else 9; y[i, k + 1] = y[i, k] + np.clip(t - y[i, k], -mv, mv)
    y[win, M] = y0[win]; return dict(d=d, y=y, gone=[int(g) for g in gone], win=int(win), seed=seed)
def score(c):
    """is it a good race? the loser is clearly last, the lead changes often, the winner was nearly out"""
    d = c['d']; s = 0
    for j, b in enumerate(OUT):
        k = HB.index(b); al = [i for i in range(NM) if i not in c['gone'][:j]]; rest = [d[i, k] for i in al if i != c['gone'][j]]
        if d[c['gone'][j], k] > min(rest) - 1: return -99
        if d[c['gone'][j], k - 3] <= min(d[i, k - 3] for i in rest and al if i != c['gone'][j]): s -= 1          # obvious too early
        if c['win'] in al and j in (2, 3, 4) and d[c['win'], k] == min(rest): s += 1.5
    for k in range(M):                                                                                            # nothing may leave the picture on the left or right
        for i in range(NM):
            if d[i, k] < -2 and abs(c['y'][i, k]) > 2.2 and HB[k] not in OUT: s -= .4
    ld = leaders(c); s += .8 * sum(a != b for a, b in zip(ld, ld[1:])); return s if d[:, -1][c['win']] == 0 else -99
def alive(c, k): return [i for i in range(NM) if i not in c['gone'][:sum(o <= HB[k] for o in OUT)]]
def leaders(c):
    o = []; cur = None
    for k in range(M):
        al = alive(c, k); m = max(c['d'][i, k] for i in al); best = [i for i in al if c['d'][i, k] == m]; cur = cur if cur in best else (None if k == 0 else best[0]); o.append(cur)
    return o
_C = {}
def C():
    if not _C:
        sd = SEED if SEED is not None else max(range(6000), key=lambda s: score(race(s))); _C.update(race(sd)); _C['ld'] = leaders(_C); _C['sc'] = score(_C)
    return _C
def pos(i, t):
    """marble i at time t (0..T): x, y, z, visible. Before T0 it is still the end of the last round"""
    c = C(); u = t; sh = 0.
    while u < T0 - 1e-9: u += T; sh -= L
    while u >= T0 + T - 1e-9: u -= T; sh += L
    k = max(q for q in range(M) if HT[q] <= u + 1e-9); s = u - HT[k]; dur = N_[k][2] * Q; o = c['gone'].index(i) if i in c['gone'] else None
    if o is not None and u >= T0 + OUT[o] * Q - 1e-9:
        ko = HB.index(OUT[o]); s = u - HT[ko]; back = T + T0 - u
        if back < .92: y = ((NM - 1) / 2 - i) * LP; return V * (u - T0) + sh, y, R + .5 * G * back * back, True
        x = V * (HT[ko] - T0) + c['d'][i, ko] * P + .78 * V * s; z = R - .5 * 15.5 * s * s - .25 * s; return x + sh, c['y'][i, ko], z, s < .75
    d0, d1 = c['d'][i, k], (c['d'][i, k + 1] if k + 1 < M else 0); e = s / dur; x = V * (u - T0) + (d0 + (d1 - d0) * e) * P; y = c['y'][i, k] + (c['y'][i, k + 1] - c['y'][i, k]) * sst(e); g = G if dur < .7 else 15.
    return x + sh, y, R + .5 * g * s * (dur - s), True
def collapse():
    """time at which every key 0..NK-1 sinks: just behind the last marble still racing"""
    c = C(); tc = np.full(NK, 1e9); ts = np.arange(T0, T0 + T + 2.5, 1 / 60)
    for t in ts:
        u = t if t < T0 + T else t - T; nl = 0 if t < T0 + T else L; n = sum(T0 + b * Q <= u + 1e-9 for b in OUT); al = [i for i in range(NM) if i not in c['gone'][:n]]; xm = min(pos(i, u)[0] for i in al) + nl
        for q in range(NK):
            if tc[q] > 1e8 and xm > q * P + 1.35: tc[q] = t
    for b, g in zip(OUT, c['gone']): q = round(b * 2 + c['d'][g, HB.index(b)]); tc[q] = T0 + b * Q; q2 = HB.index(b); busy = any(c['d'][i, q2] - c['d'][g, q2] == 1 for i in alive(c, q2)); tc[q + 1] = T0 + b * Q + (.07 if busy else 0)
    for q in range(1, NK): tc[q] = max(tc[q], tc[q - 1] + .035) if tc[q] - tc[q - 1] < .035 and not any(-.001 < tc[q] - T0 - b * Q < .08 for b in OUT) else tc[q]
    return tc

# ---------------------------------------------------------------- scene
def build(work, D_):
    import bpy, bmesh, cv2, colorsys; from mathutils import Vector, Matrix; from glassrun_worlds import Cast
    os.makedirs(work, exist_ok=True); c_ = C(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1; rng = np.random.default_rng(8); tile = bpy.data.collections.new('TILE')
    def mat(name, col=(.5, .5, .5), rough=.5, metal=0., emi=0., img=None, coat=0., nor=None, sc_=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .03; I['Emission Color'].default_value = (*col, 1); I['Emission Strength'].default_value = emi
        if img:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img, check_existing=True); nt.links.new(t.outputs[0], I['Base Color']); nt.links.new(t.outputs[0], I['Emission Color'])
        return m
    def mesh(fn, smooth=True):
        b = bmesh.new(); fn(b); me = bpy.data.meshes.new('m'); b.to_mesh(me); b.free()
        if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        return me
    def obj(name, me, m=None, col=tile, loc=(0, 0, 0), rot=(0, 0, 0), s=1.):
        o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = (s,) * 3 if not hasattr(s, '__len__') else s; col.objects.link(o)
        if m and not me.materials: me.materials.append(m)
        return o
    cube = lambda b, sx, sy, sz, x=0, y=0, z=0: bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    cone = lambda b, r1, r2, h, x=0, y=0, z=0, n=20, rx=None: bmesh.ops.create_cone(b, cap_ends=True, segments=n, radius1=r1, radius2=r2, depth=h, matrix=Matrix.Translation((x, y, z)) @ (rx or Matrix.Identity(4)))
    ball = lambda b, r, x=0, y=0, z=0, sx=1, sy=1, sz=1: bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=16, radius=r, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    # keys: one glossy bar over all lanes, colour and glow come from the object colour
    km = bpy.data.materials.new('KEY'); km.use_nodes = True; nt = km.node_tree; b = nt.nodes['Principled BSDF']; oi = nt.nodes.new('ShaderNodeObjectInfo'); nt.links.new(oi.outputs['Color'], b.inputs['Base Color']); nt.links.new(oi.outputs['Color'], b.inputs['Emission Color']); nt.links.new(oi.outputs['Alpha'], b.inputs['Emission Strength']); b.inputs['Roughness'].default_value = .30; b.inputs['Specular IOR Level'].default_value = .25; b.inputs['Coat Weight'].default_value = .30; b.inputs['Coat Roughness'].default_value = .03
    gold = mat('gold', (.95, .62, .20), .22, 1.); white = mat('white', (.85, .85, .83), .45); dark = mat('dark', (.015, .015, .02), .35)
    KW = NM * LP + .5
    def barf(b): cube(b, .84, KW, .17, 0, 0, -.085); bmesh.ops.bevel(b, geom=b.edges[:], offset=.045, segments=3, profile=.5, affect='EDGES')
    kme = mesh(barf); kme.materials.append(km); kme.materials.append(gold); n0 = len(kme.polygons); bm = bmesh.new(); bm.from_mesh(kme)
    for q in (-1, 1): cone(bm, .11, .11, 3.2, 0, q * (KW / 2 - .5), -1.76, 14); ball(bm, .075, 0, q * (KW / 2 - .22), .015)
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]: f.material_index = 1
    bm.to_mesh(kme); bm.free(); kme.polygons.foreach_set('use_smooth', [True] * len(kme.polygons))
    for n in range(-12, NK + 62): o = obj(f'K{n}', kme, None, sc.collection, (n * P, 0, 0))
    # flag marbles: the flag is painted on both halves, so it always reads from behind and after half a turn
    marb = []
    for i, (cc, _, _) in enumerate(FL):
        def fn(b_):
            bmesh.ops.create_uvsphere(b_, u_segments=72, v_segments=44, radius=R); uv = b_.loops.layers.uv.new('UVMap')
            for f in b_.faces:
                q = -1 if f.calc_center_median().x < 0 else 1
                for l in f.loops: v = l.vert.co / R; h = -v.y if q < 0 else v.y; w = v.z * .93 - q * v.x * .36; l[uv].uv = (min(.995, max(.005, .5 + h * .415)), min(.99, max(.01, .5 + w * .5)))
        o = obj(f'MB{i}', mesh(fn), mat(f'flag{i}', rough=.25, img=f'{HERE}/assets/flags/{cc}.png', emi=.16, coat=1.), sc.collection); marb.append(o); o.rotation_mode = 'XYZ'; yaw = 0.
        for f in range(-2, NF + 3):
            t = f / FPS; x, y, z, vis = pos(i, t); u = (t - T0) % T + T0; k = max(q for q in range(M) if HT[q] <= u + 1e-9); e = (u - HT[k]) / (N_[k][2] * Q); long = N_[k][2] >= 2; o.location = (x, y, z) if vis else (x, y, -30); o.scale = (1, 1, 1) if vis else (.001,) * 3
            o.rotation_euler = (.10 * math.sin(f * .11 * 2 * math.pi / 2.2 * 0 + i * 1.7 + 2 * math.pi * f * 5 / NF), .12 * math.sin(2 * math.pi * f * 7 / NF + i), .16 * math.sin(2 * math.pi * f * 4 / NF + 2 * i) + (math.pi * 2 * sst(e) if long else 0))
            for p_ in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(p_, frame=f)
    # crown for the leader
    bf = set(bpy.data.objects); cr = next(m for m in json.load(open(f'{THM}/royal/credits.json'))['models'] if m['name'] == 'Golden crown'); bpy.ops.import_scene.gltf(filepath=f'{THM}/royal/{cr["file"]}'); new = [o for o in bpy.data.objects if o not in bf]; bpy.context.view_layer.update(); A = np.array([tuple(o.matrix_world @ Vector(v)) for o in new if o.type == 'MESH' for v in o.bound_box]); lo, hi = A.min(0), A.max(0); cc = bpy.data.collections.new('CROWN')
    for o in new:
        for z in list(o.users_collection): z.objects.unlink(o)
        cc.objects.link(o)
    gm_ = mat('crowng', (1., .60, .10), .16, 1., emi=.35)
    for o in new:
        if o.type == 'MESH':
            for q in o.material_slots: q.material = gm_
    cc.instance_offset = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]); cw = bpy.data.objects.new('CRW', None); cw.instance_type = 'COLLECTION'; cw.instance_collection = cc; sc.collection.objects.link(cw); kc = .78 / max((hi - lo)[:2]); ld = c_['ld']
    for f in range(-2, NF + 3):
        t = f / FPS; u = (t - T0) % T + T0; k = max(q for q in range(M) if HT[q] <= u + 1e-9); e = (u - HT[k]) / min(.3, N_[k][2] * Q); a, b_ = ld[k - 1] if k else None, ld[k]; s = 1.
        if b_ is None: p, s = (0, 0, -40), .001
        else:
            p = np.array(pos(b_, t)[:3]); p[2] += .52
            if a != b_ and e < 1:
                if a is None: s = sst(e); p[2] += 1.2 * (1 - sst(e))
                else: p0 = np.array(pos(a, t)[:3]); p0[2] = max(p0[2], .4) + .52; w = sst(e); p = p0 * (1 - w) + p * w; p[2] += 1.5 * math.sin(math.pi * w)
            if u > T + T0 - .45: s = sst((T + T0 - u - .25) / .25)
        cw.location = tuple(p); cw.scale = (max(.001, kc * s),) * 3; cw.rotation_euler = (0, .10, 2 * math.pi * 3 * f / NF)
        for p_ in ('location', 'rotation_euler', 'scale'): cw.keyframe_insert(p_, frame=f)
    # ---- scenery, one tile of length L
    class Ctx: pass
    c = Ctx(); c.sc = sc; c.used = [cr]; c.NF = NF; K = Cast(c, ('storm', 'desert'))
    def put(role, p, h, face, bob=0., ph=0.): o = K.put(role, p, h, face, bob, ph); sc.collection.objects.unlink(o); tile.objects.link(o); return o
    def noisy(name, cols, rough, scale):
        m = mat(name, rough=rough); nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6; r = nt.nodes.new('ShaderNodeValToRGB'); tc = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(tc.outputs['Position'], n.inputs[0]); nt.links.new(n.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = .35; e[1].position = .65; e[0].color = (*cols[0], 1); e[1].color = (*cols[1], 1); nt.links.new(r.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Normal']); return m
    grass = noisy('grass', ((.035, .16, .015), (.12, .34, .03)), .8, 1.6); sand = noisy('sand', ((.62, .44, .22), (.80, .62, .36)), .9, 2.5); stone = noisy('stone', ((.50, .47, .42), (.72, .69, .62)), .7, 1.2); red = mat('red', (.72, .035, .015), .35, coat=.5)
    def isle(x, y, r, h=1.): obj('sand', mesh(lambda b: ball(b, r, 0, 0, 0, 1, 1, .16)), sand, loc=(x, y, WZ - .02 * r)); obj('grass', mesh(lambda b: ball(b, r * .80, 0, 0, 0, 1, 1, .24 * h)), grass, loc=(x, y, WZ + .01 * r)); return WZ + .01 * r + .8 * r * .24 * h - .06
    def torii(b):
        for q in (-1, 1): cone(b, .34, .28, 6.2, 0, q * 2.3, 3.1)
        cube(b, .42, 6.0, .42, 0, 0, 4.7)
        for j in range(24): y = (j - 11.5) / 11.5 * 3.9; z = 6.25 + .55 * abs(y / 3.9) ** 2.2; cube(b, .62, .37, .46, 0, y, z)
        cube(b, .22, .55, .9, 0, 0, 5.4)
    def top(b):
        for j in range(24): y = (j - 11.5) / 11.5 * 4.1; z = 6.60 + .60 * abs(y / 4.1) ** 2.2; cube(b, .85, .39, .24, 0, y, z)
    def christ(b):                                             # the statue above Rio, built from simple shapes
        for j in range(30): u = j / 29; z = 2.0 + u * 4.2; rf = lambda u: .80 - .28 * u + .10 * math.sin(u * 3); cone(b, rf(u - .017), rf(u + .017), .146, 0, 0, z, 18, Matrix.Diagonal((.72, 1, 1, 1)))
        cube(b, 1.7, 1.9, 2.0, 0, 0, 1.0); ball(b, .62, 0, 0, 6.15, .70, 1.15, .7); ball(b, .36, -.05, 0, 6.98, .9, .85, 1.18); ball(b, .36, .08, 0, 6.85, .8, .98, 1.1)
        for q in (-1, 1):
            for j in range(16): u = j / 15; ball(b, .34 - .10 * u, 0, q * (.5 + 2.35 * u), 6.15 - .05 * u - (.28 - .10 * u) * .55, .8, .7, 1.25 - .15 * u)
            ball(b, .17, 0, q * 3.05, 6.08, .5, 1.5, .8)
    face = lambda x, y: math.atan2(-y, -16.) + math.pi / 2
    LAND = [('liberty', 13, 9.2, 10., 3.6, 0), ('taj', 29, -13., 8., 7., 0), ('eiffel', 45, 11., 13.5, 4.8, .4), ('bigben', 60, -9.8, 12., 3.8, 0), ('torii', 74, 10.8, 1.15, 5.6, 0), ('christ', 88, -11., 1.6, 5.4, 0)]; occ = []
    for role, x, y, h, r, turn in LAND:
        z = isle(x, y, r, 1.5 if role == 'christ' else 1.); occ.append((x, y, r + 1)); a = face(x, y)
        if role == 'torii': obj('torii', mesh(torii, False), red, loc=(x, y, z - .2), rot=(0, 0, a - math.pi / 2)); obj('toriit', mesh(top, False), dark, loc=(x, y, z - .2), rot=(0, 0, a - math.pi / 2))
        elif role == 'christ': obj('christ', mesh(christ), stone, loc=(x, y, z - .1), rot=(0, 0, a - math.pi / 2 + math.pi), s=h)
        else: put(role, (x, y, z), h, a + turn)
        for j in range(3): q = a + math.pi / 2 + (j - 1) * 1.25 + .6; put('palm', (x - r * .72 * math.cos(j * 1.9 + 1.), y + r * .72 * math.sin(j * 1.9 + 1.), WZ + .1 * r), rng.uniform(2.4, 3.4), rng.uniform(0, 6.28))
    fan = [('monkey', 6.5, -5.2, 1.9), ('duck', 20.5, -5.4, 1.5), ('astro', 24., 5.6, 2.1), ('camel', 37., -5.8, 2.2), ('duck', 36., 5.4, 1.5), ('robot', 52., -6., 2.8), ('duck', 53.5, 5.5, 1.5), ('alien', 66.5, 5.6, 2.0), ('duck', 68.5, -5.4, 1.5), ('strongk', 79.5, -5.6, 2.0), ('duck', 82.5, 5.4, 1.5)]
    for i, (role, x, y, h) in enumerate(fan):                  # spectators on little rafts
        obj('raft', mesh(lambda b: cone(b, 1.15, 1.25, .5, n=36)), white, loc=(x, y, WZ + .12)); obj('raftr', mesh(lambda b: cone(b, 1.27, 1.27, .16, n=36)), red, loc=(x, y, WZ + .2)); occ.append((x, y, 1.6)); put(role, (x, y, WZ + .37), h, face(x, y * 2.2) + (-.5 if role in ('duck', 'robot') else 0), .22 if role in ('duck', 'strongk', 'astro') else 0., i)
    # all the flags on poles: everyone looks for their own
    import glob; codes = sorted(os.path.basename(f)[:-4] for f in glob.glob(HERE + '/assets/flags/*.png') if not f.endswith('np.png')); codes = [q for q in codes if q not in ('ru',)]; rng.shuffle(codes); nn = len(codes); pole = mesh(lambda b: (cone(b, .07, .05, 5.3, 0, 0, .92, 12), ball(b, .13, 0, 0, 3.6)))
    def cloth(b_):
        bmesh.ops.create_grid(b_, x_segments=22, y_segments=6, size=.5); uv = b_.loops.layers.uv.new('UVMap')
        for f in b_.faces:
            for l in f.loops: l[uv].uv = (l.vert.co.x + .5, l.vert.co.y + .5)
        for v in b_.verts: v.co = Vector((0, -(v.co.x + .5) * 2.1, v.co.y * 1.4))
    for j, q in enumerate(codes):
        s = 1 if j % 2 else -1; x = (j + .5) * L / nn; y = s * (4.55 if not any(abs(x - a) < 1.9 and a_ * s > 0 and abs(a_) < 7 for a, a_, r in occ) else 7.6); y = y if abs(x - (FIN * Q * V)) > 2 else s * 6.; obj('pole', pole, gold, loc=(x, y, 0)); o = obj(f'FG_{q}', mesh(cloth), mat('fg_' + q, rough=.7, img=f'{HERE}/assets/flags/{q}.png', emi=.10), loc=(x, y + (0 if s < 0 else 2.1), 2.75)); w = o.modifiers.new('W', 'WAVE'); w.use_normal = False; w.use_x = True; w.use_y = True; o['k'] = j
        o.modifiers.remove(w); o.shape_key_add(name='B')
        for m_ in range(2):
            sk = o.shape_key_add(name=f'S{m_}')
            for v in sk.data: u = -v.co.y / 2.1; v.co.x += .26 * math.sin(u * 7.5 + m_ * math.pi / 2) * min(1, u * 2.2); v.co.z += .05 * math.cos(u * 7.5 + m_ * math.pi / 2) * u
            sk.slider_min = -1
            for f in range(0, NF + 1, 3): sk.value = (math.cos if m_ == 0 else math.sin)(2 * math.pi * 12 * f / NF - j); sk.keyframe_insert('value', frame=f)
    # finish arch
    xf = FIN * Q * V + .3; bw, bb = mesh(lambda b: [cube(b, .5, .5, .5, 0, 0, 0)], False), None
    def chk(par):
        def fn(b):
            for q in (-1, 1):
                for iz in range(13):
                    for iy in range(2):
                        if (iz + iy) % 2 == par: cube(b, .62, .36, .55, 0, q * 4.35 + (iy - .5) * .36, -1.2 + iz * .62)
            for iy in range(26):
                for iz in (0, 1, 5, 6):
                    if (iz + iy) % 2 == par: cube(b, .5, .36, .36, 0, (iy - 12.5) * .36, 6.0 + iz * .36)
        return fn
    obj('chw', mesh(chk(0), False), white, loc=(xf, 0, 0)); obj('chb', mesh(chk(1), False), dark, loc=(xf, 0, 0)); obj('bnr', mesh(lambda b: cube(b, .44, 9.36, 1.12, 0, 0, 7.08), False), red, loc=(xf, 0, 0))
    fnt = bpy.data.fonts.load(os.path.join(HERE, 'assets', 'fonts', 'Anton-Regular.ttf')); cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'FINISH'; cu.font = fnt; cu.size = 1.28; cu.extrude = .05; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = 1.25; o0 = bpy.data.objects.new('t', cu); sc.collection.objects.link(o0); me = bpy.data.meshes.new_from_object(o0.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o0); me.materials.clear(); obj('fin', me, mat('ft', (1, .86, .5), .4, emi=1.2), loc=(xf - .30, 0, 7.06), rot=(math.pi / 2, 0, -math.pi / 2))
    # floating lantern buoys close to the track, far islands
    glow = mat('buoy', (1, .50, .12), .5, emi=3.)
    for j in range(24): s = 1 if j % 2 else -1; x = (j + .25) * L / 24; obj('buoy', mesh(lambda b: (ball(b, .24, 0, 0, .16))), glow, loc=(x, s * 3.75, WZ))
    for j in range(7): s = 1 if j % 2 else -1; x = (j + .6) * L / 7; isle(x, s * rng.uniform(24, 42), rng.uniform(6, 11), 1.6)
    for i in range(0, 4): o = bpy.data.objects.new(f'TILE{i}', None); o.instance_type = 'COLLECTION'; o.instance_collection = tile; o.location = (i * L, 0, 0); sc.collection.objects.link(o)
    o = bpy.data.objects.new('TILE-1', None); o.instance_type = 'COLLECTION'; o.instance_collection = tile; o.location = (-L, 0, 0); sc.collection.objects.link(o)
    # water
    w = mat('WATER', (.004, .085, .12), .05); w.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.0, .22, .26, 1); w.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .16; nt = w.node_tree; N = nt.nodes.new; Lk = nt.links.new; g = N('ShaderNodeNewGeometry'); tv = N('ShaderNodeValue'); tv.name = 'TIME'; hs = []
    for s, a in ((.55, 1.), (2.6, .30)): n = N('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = 3; Lk(g.outputs['Position'], n.inputs['Vector']); Lk(tv.outputs[0], n.inputs['W']); q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; Lk(n.outputs[0], q.inputs[0]); q.inputs[1].default_value = a; hs.append(q.outputs[0])
    a = N('ShaderNodeMath'); Lk(hs[0], a.inputs[0]); Lk(hs[1], a.inputs[1]); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .16; Lk(a.outputs[0], bp.inputs['Height']); Lk(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); obj('WATER', mesh(lambda b_: bmesh.ops.create_grid(b_, x_segments=2, y_segments=2, size=700)), w, sc.collection, (0, 0, WZ))
    # particles: one mesh, rewritten every frame
    oc = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); of = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]; me = bpy.data.meshes.new('FX'); me.from_pydata([(0, 0, -50)] * (NP * 6), [], [[k * 6 + a for a in f] for k in range(NP) for f in of]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); fm = mat('FXM', rough=.3); nt = fm.node_tree; at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'C'; b = nt.nodes['Principled BSDF']; nt.links.new(at.outputs[0], b.inputs['Base Color']); nt.links.new(at.outputs[0], b.inputs['Emission Color']); nt.links.new(at.outputs[1], b.inputs['Emission Strength']); obj('FX', me, fm, sc.collection)
    # camera
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(60); cd.clip_end = 1500; cam.rotation_mode = 'QUATERNION'; path = campath(); scr = []; lq = None
    for f in range(-2, NF + 3):
        p, tg = path(f); q = (Vector(tg) - Vector(p)).to_track_quat('-Z', 'Y')
        if lq and q.dot(lq) < 0: q.negate()
        lq = q; cam.location = p; cam.rotation_quaternion = q; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    # light: low sun from behind the camera so that the flags glow, sunset sky ahead
    hdf = D_ + '/belfast_sunset_puresky_2k.hdr'; h = cv2.imread(hdf, cv2.IMREAD_UNCHANGED); g_ = cv2.GaussianBlur(h.sum(2), (0, 0), 6); v_, u_ = np.unravel_index(g_.argmax(), g_.shape); su = (u_ + .5) / h.shape[1]; azs = math.radians(-9); wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes['Background']; t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(hdf); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = (.5 - su) * 2 * math.pi - azs; hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 1.9; gm = nt.nodes.new('ShaderNodeGamma'); gm.inputs[1].default_value = 1.15
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], hsv.inputs['Color']); nt.links.new(hsv.outputs[0], gm.inputs[0]); nt.links.new(gm.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .62
    s = bpy.data.lights.new('SUN', 'SUN'); s.energy = 4.2; s.color = (1, .80, .56); s.angle = math.radians(2); o = bpy.data.objects.new('SUN', s); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((-.72, .48, .62)).to_track_quat('Z', 'Y'); sc.collection.objects.link(o)
    s = bpy.data.lights.new('RIM', 'SUN'); s.energy = 1.6; s.color = (1, .55, .28); s.angle = math.radians(4); o = bpy.data.objects.new('RIM', s); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((.9, -.15, .22)).to_track_quat('Z', 'Y'); sc.collection.objects.link(o)
    r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.use_adaptive_sampling = False; c.use_light_tree = False; c.max_bounces = 5; c.diffuse_bounces = 1; c.glossy_bounces = 3; c.transmission_bounces = 2; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces_render = 1; wd.light_settings.distance = 5
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = .30; r.use_motion_blur = True; r.motion_blur_shutter = .32
    used = [dict(name=m['name'], user=m['user'], license=m['license'], url=m['url']) for m in K.c.used]
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=work + '/scene.blend'); write_plan(work, used); print('built', len(bpy.data.objects), 'objects')
NP = 1500
def campath():
    """smooth, periodic camera: behind the pack, closer as it gets smaller. Returns f -> (position, target)"""
    ts = np.arange(NF) / FPS; c = C(); D = []; Y = []
    for t in ts:
        u = t if t >= T0 else t + T; n = NM - sum(T0 + (b + 1.3) * Q <= u for b in OUT); n = NM if u > T + T0 - 1.5 else n; D.append({6: 11.2, 5: 10.8, 4: 9.9, 3: 8.9, 2: 7.9, 1: 5.9}[n]); al = [i for i in range(NM) if i not in c['gone'][:NM - n]]; Y.append(np.mean([pos(i, t)[1] for i in al]) * .8 if n < 6 else 0.)
    def sm(a, s): a = np.array(a); k = np.exp(-.5 * (np.arange(-60, 61) / s) ** 2); k /= k.sum(); return np.convolve(np.r_[a[-60:], a, a[:60]], k, 'valid')
    D, Y = sm(D, 14), sm(Y, 12)
    def at(f):
        g = f % NF; t = f / FPS; x = V * (t - T0) - .35; d = D[g]; sw = math.sin(2 * math.pi * 2 * t / T); return (x - d, Y[g] * .9 + .35 * sw, 1.05 + .36 * d), (x + 6.5, Y[g] * .55, .35 + .09 * (11.2 - d) - .62)
    return at
def project(f):
    p, tg = campath()(f) if not hasattr(project, 'p') else project.p(f); p, tg = np.array(p), np.array(tg); w = tg - p; w /= np.linalg.norm(w); r = np.cross(w, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, w); k = .5 / math.tan(math.radians(30)) * 1920
    def go(q): v = np.array(q) - p; z = v @ w; return 540 + v @ r / z * k, 960 - v @ u / z * k, R / z * k
    return go
def write_plan(work, used):
    project.p = campath(); scr = [[project(f)(pos(i, f / FPS)[:3]) if pos(i, f / FPS)[3] else None for i in range(NM)] for f in range(NF)]
    json.dump(dict(T=T, nfr=NF, hits=[(t, i) for i, t in enumerate(HT)], credits=used, scr=scr, win=C()['win'], gone=C()['gone'], seed=C()['seed']), open(work + '/plan.json', 'w'))

def frame(f, cache={}):
    """keys (glow, press, collapse) and particles for frame f"""
    import bpy, colorsys; t = f / FPS; c = C()
    if not cache:
        cache['tc'] = collapse(); H = {}
        for k, h in enumerate(HT):
            for i in alive(c, k) + [c['gone'][j] for j, b in enumerate(OUT) if b == HB[k]]: q = H.setdefault(round(HB[k] * 2 + c['d'][i, k]), []); h in q or q.append(h)
        cache['H'] = H; cache['ob'] = {n: bpy.data.objects[f'K{n}'] for n in range(-12, NK + 62)}; cache['out'] = {round(b * 2 + c['d'][g, HB.index(b)]) for b, g in zip(OUT, c['gone'])}
    for n, o in cache['ob'].items():
        m, j = n % NK, n // NK; g = 0.; dz = 0.
        for h in [q + s for s in (0,) for q in cache['H'].get(m, [])] + ([h + T for h in cache['H'].get(m - NK, [])] + [h - T for h in cache['H'].get(m + NK, [])]):
            s = t - j * T - h
            if -.017 <= s < 1.2: g += math.exp(-max(0, s) / .16); dz -= .055 * math.exp(-max(0, s) / .09) * math.cos(max(0, s) * 24)
        s = t - j * T - cache['tc'][m]; col = colorsys.hsv_to_rgb((m / NK * 3) % 1, .97, .86); rz = 0.
        if s > 0: dz -= min(9., (3.6 if m not in cache['out'] else 11.) * s * s); rz = (.16 if m % 2 else -.16) * min(1, s * 1.6)
        o.location = (n * P, 0, dz); o.rotation_euler = (rz, 0, 0); o.color = (*[v ** 2.2 for v in col], .05 + 3.1 * min(1.2, g)); o.hide_render = bool(s > 1.6)
    # particles
    r = np.random.default_rng(3); X = []; S = []; Cc = []
    def add(x, s, col, e): X.append(x); S.append(np.broadcast_to(s, (len(x), 3)) if np.ndim(s) else np.full((len(x), 3), s)); Cc.append(np.tile([*col, e], (len(x), 1)))
    for k, h in enumerate(HT):
        for sh in (0, T, -T):
            s = t + sh - h
            if not 0 <= s < .42: continue
            for i in alive(c, k) + [c['gone'][j] for j, b in enumerate(OUT) if b == HB[k]]:
                q = np.random.default_rng(k * 10 + i); big = N_[k][2] >= 1; n = 9 if big else 5; a = q.uniform(0, 6.28, n); v = q.uniform(1.2, 2.8, n) * (1.3 if big else .9); x0 = np.array([V * (h - T0) + c['d'][i, k] * P - sh / T * L, c['y'][i, k], .05]); d = np.stack([np.cos(a) * v + .5 * V, np.sin(a) * v, q.uniform(1.6, 3.4, n)], 1); add(x0 + d * s + np.array([0, 0, -6.]) * s * s, .034 * (1 - (s / .42) ** 2), (1, .66, .22), 7.)
    for j, b in enumerate(SPL):
        s = t - (T0 + b * Q); i = c['gone'][j]
        if 0 <= s < 1.3:
            x0 = np.array(pos(i, T0 + b * Q)[:3]); x0[2] = WZ + .05; q = np.random.default_rng(50 + j); n = 340; a = q.uniform(0, 6.28, n); up = q.uniform(2.5, 8.5, n); v = q.uniform(.5, 2.6, n); d = np.stack([np.cos(a) * v, np.sin(a) * v, up], 1); x = x0 + d * s + np.array([0, 0, -9.]) * s * s; sz = q.uniform(.018, .055, n) * (x[:, 2] > WZ - .1) * (1 - (s / 1.3) ** 3); add(x, np.repeat(sz[:, None], 3, 1), (.75, .93, 1.), .55)
            for w_, n in ((1., 120), (.55, 80)): a = np.arange(n) * 2 * math.pi / n; rr = (.5 + 3.2 * s ** .7) * w_; add(x0 + np.stack([np.cos(a) * rr, np.sin(a) * rr, 0 * a], 1), (.10 * (1 - s / 1.3), .10 * (1 - s / 1.3), .02), (.8, .95, 1.), .6)
    s = t - (T0 + FIN * Q)
    if 0 <= s < 3.: 
        q = np.random.default_rng(77); n = 420; sd = np.where(np.arange(n) % 2, 1, -1); v = q.uniform(.5, 1., n); x0 = np.stack([np.full(n, V * FIN * Q + .8) + q.uniform(0, 3, n), sd * 3.6, np.full(n, .5)], 1); dr = 1.7; e = (1 - math.exp(-dr * s)) / dr; d = np.stack([q.uniform(4, 17, n), -sd * q.uniform(.5, 8., n), q.uniform(5, 15, n)], 1); x = x0 + d * e + np.array([1.2, 0, -1.5]) * s * s * .8; x[:, 1] += .25 * np.sin(s * 5 + q.uniform(0, 6, n)); pal = [(1, .05, .1), (1, .75, .03), (.03, .35, 1), (.05, .8, .2), (1, .25, .75), (1, 1, 1)]; fl = np.abs(np.sin(s * 9 + q.uniform(0, 6, n)))
        for m in range(6): w = np.arange(n) % 6 == m; add(x[w], np.stack([.075 + 0 * fl[w], .075 * fl[w] + .01, .075 * (1 - fl[w]) + .01], 1) * (1 - sst((s - 2.3) / .7)), pal[m], .55)
    X = np.concatenate(X)[:NP] if X else np.zeros((0, 3)); S = np.concatenate(S)[:NP] if len(S) else np.zeros((0, 3)); Cc = np.concatenate(Cc)[:NP] if len(Cc) else np.zeros((0, 4)); oc = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); co = np.full((NP, 6, 3), -50.); co[:len(X)] = X[:, None] + S[:, None] * oc[None]; cl = np.zeros((NP, 6, 4), np.float32); cl[:len(X)] = Cc[:, None]; me = bpy.data.objects['FX'].data; me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.color_attributes['C'].data.foreach_set('color', cl.ravel()); me.update()
    bpy.data.materials['WATER'].node_tree.nodes['TIME'].outputs[0].default_value = 1.2 * math.sin(2 * math.pi * f / NF)
def render(work, secs, frames=None, res=None, spp=None, out='frames'):
    import bpy; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=work + '/scene.blend'); sc = bpy.context.scene; d = f'{work}/{out}'; os.makedirs(d, exist_ok=True); w, h = res or (810, 1440); sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; sc.cycles.samples = spp or 10; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; J = [f for f in (frames or range(NF)) if out == 'test' or not os.path.exists(f'{d}/{f:04d}.png')]; n = 0
    for f in J:
        if time.time() - t0 > secs: break
        t1 = time.time(); sc.frame_set(f); frame(f); sc.cycles.seed = f; sc.render.filepath = f'{d}/tmp_{f:04d}.png'; bpy.ops.render.render(write_still=True); os.replace(f'{d}/tmp_{f:04d}.png', f'{d}/{f:04d}.png'); n += 1; print(f'frame {f} {time.time() - t1:.1f} s', flush=True)
    print(f'done {n}, left {len(J) - n}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('--work', default='.'); p.add_argument('--assets', default='/home/claude/w/dl'); p.add_argument('--secs', type=float, default=1e9); p.add_argument('--out'); p.add_argument('--meta'); p.add_argument('--frames'); p.add_argument('--res'); p.add_argument('--spp', type=int); p.add_argument('--test', action='store_true'); a = p.parse_args(); W = os.path.abspath(a.work)
    if a.cmd == 'build': build(W, a.assets)
    elif a.cmd == 'render': render(W, a.secs, [int(x) for x in a.frames.split(',')] if a.frames else None, [int(x) for x in a.res.split('x')] if a.res else None, a.spp, 'test' if a.test else 'frames')
    elif a.cmd == 'plan':
        c = C(); print('seed', c['seed'], 'score', c['sc'], 'out', [FL[g][1] for g in c['gone']], 'winner', FL[c['win']][1]); print('leaders', [(HB[k], FL[i][0]) for k, i in enumerate(c['ld']) if i is not None and (k == 0 or c['ld'][k - 1] != i)]); print(c['d']); project.p = campath(); bad = [(f, FL[i][0], round(q[0]), round(q[1])) for f in range(NF) for g in [project(f)] for i in range(NM) for x in [pos(i, f / FPS)] if x[3] and x[2] > -1 for q in [g(x[:3])] if not (q[2] * .8 < q[0] < 1080 - q[2] * .8 and q[1] < 1560) and x[2] < 3]; print('outside', len(bad), bad[:12])
    elif a.cmd == 'fetch':
        import urllib.request; os.makedirs(a.assets, exist_ok=True); n = 'belfast_sunset_puresky'; f = f'{a.assets}/{n}_2k.hdr'; os.path.exists(f) or open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(f'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/{n}_2k.hdr', headers={'User-Agent': 'ball-simulator/1.0'})).read())
    else:
        import flagrace_av as AV
        if a.cmd == 'final': sys.exit(0 if AV.final(W, a.out, a.meta) else 1)
        elif a.cmd == 'sound': AV.sound(W)
        else: import glassrun_av as A; sys.exit(0 if A.check(W, a.out) else 1)
