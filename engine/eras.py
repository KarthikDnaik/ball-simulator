"""ERAS: one marble hops along xylophone keys over a lake and every bar the GRAPHICS jump some years ahead (1980 vector lines -> 2027).
Format learned from Karthik's reference of 27 Dec 2026: finished look first, then the ugly start, one visible upgrade about every 2.4 s, progress bar.
Each upgrade spreads from the marble's own hit, the sound upgrades too, and a note only sounds when the marble hits a key.
  python3 eras.py build|render|final|check --work W [--secs 560] [--out F.mp4 --meta F.json]      (render is resumable)"""
import os, sys, json, math, argparse, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TH = os.path.join(HERE, 'assets', 'themes'); ER = os.path.join(TH, 'eras')
FPS = 30; Q = .6; T0 = .2; V = 2.6; T = 32 * Q; L = V * T; NF = round(T * FPS); R = .30; G = 10.
MEL = [(72,1.5),(72,.5),(72,1),(76,1),(74,1.5),(72,.5),(74,1),(76,1),(72,1.5),(72,.5),(76,1),(79,1),(81,3),(81,1),(79,1.5),(76,.5),(76,1),(72,1),(74,1.5),(72,.5),(74,1),(76,1),(72,1.5),(69,.5),(69,1),(67,1),(72,3),(67,1)]
CHORD = {0: (48,55,64), 4: (43,59,65), 8: (48,55,64), 12: (53,57,60), 15: (53,57,60), 16: (48,55,64), 20: (43,59,65), 24: (53,57,60), 26: (55,59,65), 28: (48,55,64)}
# (first beat, id, year, label, w, h, spp)
ERAS = [(1.5, 'e80', 1980, 'VECTOR LINES', 540, 960, 6), (4, 'e85', 1985, '8-BIT', 108, 192, 4), (7, 'e96', 1996, 'LOW POLY', 270, 480, 4), (10, 'e01', 2001, 'TEXTURES', 432, 768, 6), (12, 'e05', 2005, 'SHADOWS', 540, 960, 6),
        (16, 'e10', 2010, 'HD DETAIL', 810, 1440, 4), (20, 'e15', 2015, 'REFLECTIONS', 810, 1440, 4), (24, 'e20', 2020, 'RAY TRACING', 810, 1440, 5), (28, 'e27', 2027, 'HAPPY NEW YEAR', 810, 1440, 6)]
WIPE = 10
# things another format may change before build()/look() (see worldclock.py)
KEYIMG = None; KLX = .82; LOW = [(8.35, .62, 1.05), (18.0, .75, 1.)]; TILT = 0.; SUSCOW = True; FWB = ((28, 5), (31, 4), (0, 2)); FILL27 = 130; LMARK = []; EXTRA = ('storm',)
CAST = [('dragon', 10.6, 1, 1.9), ('astro', 13, -1, 1.7), ('monkey', 18.5, 1, 1.5), ('trex', 24.5, -1, 2.3), ('robot', 30.5, 1, 2.4), ('alien', 36, -1, 1.6), ('strongk', 41.5, 1, 1.7), ('biped', 46.4, -1, 1.6), ('cow', 1.7, -1, 1.3), ('zombie', 48.6, 1, 1.7)]
def notes():
    b = 0; o = []
    for m, d in MEL: o.append((b, m, d)); b += d
    assert b == 32, b; return o
N_ = notes(); HB = [b for b, _, _ in N_]; assert all(e[0] in HB for e in ERAS)
HT = [T0 + b * Q for b in HB]
kz = lambda m: .55 + .045 * (m - 67)
yp = lambda x: 1.0 * math.sin(2 * math.pi * 2 * x / L) + .35 * math.sin(2 * math.pi * 3 * x / L + 1)
xt = lambda t: V * (t - T0)
def pos(t):
    """marble centre at time t: a real parabola between two hits"""
    n = math.floor((t - T0) / T); u = t - n * T; i = max(k for k, h in enumerate(HT) if h <= u + 1e-9); a = HT[i]; z0 = kz(N_[i][1]); j = (i + 1) % len(N_); d = N_[i][2] * Q; z1 = kz(N_[j][1]); s = u - a
    v = (z1 - z0 + .5 * G * d * d) / d; x = xt(t); return x, yp(x), z0 + v * s - .5 * G * s * s + .08 + R
def era_at(f):
    """(era now, previous era or None, frames since the upgrade)"""
    t = f / FPS
    if t < T0 + ERAS[0][0] * Q - 1e-6: return 'e27', None, 99
    k = max(i for i, e in enumerate(ERAS) if T0 + e[0] * Q <= t + 1e-6); f0 = math.ceil((T0 + ERAS[k][0] * Q) * FPS - 1e-6); n = f - f0
    return ERAS[k][1], (([e[1] for e in ERAS])[k - 1] if n < WIPE else None), n
def jobs():
    J = {}
    for f in range(NF):
        a, b, n = era_at(f); J.setdefault(a, set()).add(f)
        if b: J.setdefault(b, set()).add(f)
    return {e[1]: sorted(J[e[1]]) for e in ERAS}

# ---------------------------------------------------------------- scene
def build(work):
    import bpy, bmesh, cv2; from mathutils import Vector, Matrix, noise; from glassrun_worlds import Cast
    os.makedirs(work, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1; rng = np.random.default_rng(5)
    tile = bpy.data.collections.new('TILE'); SRC = {}
    def img(p, cs='sRGB'): im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = cs; return im
    def src(name, **k): m = bpy.data.materials.new(name); SRC[name] = dict(dict(img=None, tint=(1, 1, 1), nor=None, rgh=None, rough=.6, metal=0., emi=0., alpha=None, glow=False, scale=1.), **k); return m
    def obj(name, me, m, col=tile, loc=(0, 0, 0), rot=(0, 0, 0), sc_=1): o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = (sc_,) * 3 if not hasattr(sc_, '__len__') else sc_; col.objects.link(o); (me.materials.append(m) if m and not me.materials else None); return o
    def mesh(fn, smooth=True):
        b = bmesh.new(); fn(b); me = bpy.data.meshes.new('m'); b.to_mesh(me); b.free()
        if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        return me
    # keys: rounded wooden bars, one colour per pitch
    X = ER + '/tex/'; wd, wn, wr = img(X + 'wood_table_worn_diff.jpg'), img(X + 'wood_table_worn_nor.jpg', 'Non-Color'), img(X + 'wood_table_worn_rough.jpg', 'Non-Color')
    g0 = cv2.cvtColor(cv2.imread(X + 'wood_table_worn_diff.jpg'), cv2.COLOR_BGR2GRAY).astype(np.float32); g0 = np.clip((g0 / g0.mean() - 1) * 1.1 + 1, .25, 1.35) * 185; cv2.imwrite(work + '/wood_grey.png', g0.astype(np.uint8)); wg = img(work + '/wood_grey.png')
    pd_, pn, pr = img(X + 'weathered_planks_diff.jpg'), img(X + 'weathered_planks_nor.jpg', 'Non-Color'), img(X + 'weathered_planks_rough.jpg', 'Non-Color')
    import colorsys
    def bar(lx, ly, lz, bev=.05, flag=False):
        def fn(b):
            bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((lx, ly, lz, 1)))
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=3, profile=.5, affect='EDGES'); uv = b.loops.layers.uv.new('UVMap')
            for f in b.faces:
                ax = max(range(3), key=lambda i: abs(f.normal[i]))
                for l in f.loops:
                    c = l.vert.co
                    if flag: l[uv].uv = (.5 - c.y / ly * .985, .5 + c.x / lx * .985); continue
                    l[uv].uv = (c.y * .55 + .5, c.x * .55 + .5) if ax == 2 else ((c.y * .55, c.z * .55) if ax == 0 else (c.z * .55, c.x * .55))
        return mesh(fn)
    brass = src('brass', tint=(.95, .62, .20), rough=.25, metal=1.); post = src('post', img=pd_, nor=pn, rgh=pr); PM = sorted({m for _, m, _ in N_}); kmat = {}
    for i, m in enumerate(PM): c = colorsys.hsv_to_rgb((i / len(PM) * .92) % 1, .86, 1.); kmat[m] = c
    keys = []
    for i, (b, m, d) in enumerate(N_):
        prv = N_[i - 1][2]; lx = min(1.0, KLX * min(prv, d) * Q * V); x = b * Q * V; y = yp(x); ang = math.atan2(yp(x + .1) - yp(x - .1), .2); z = kz(m)
        o = obj(f'KEY{i}', bar(lx, 1.5, .16, flag=bool(KEYIMG)), (src(f'key{i}', img=wg, nor=wn, rgh=wr, tint=tuple(v ** 2 * 1.1 + .012 for v in kmat[m]), rough=.35, glow=True) if not KEYIMG else src(f'key{i}', img=img(KEYIMG[i]), rough=.3, glow=True, emi=.16)), loc=(x, y, z), rot=(0, 0, ang)); keys.append(o); o.color = (0, 0, 0, 1); t = HT[i] * FPS
        for f, g_, dz in ((t - .6, 0, 0), (t, 1, -.03), (t + 3, .75, -.07), (t + 8, .3, .015), (t + 14, .08, 0), (t + 22, 0, 0)): o.color = (g_, g_, g_, 1); o.keyframe_insert('color', frame=f); o.location = (x, y, z + dz); o.keyframe_insert('location', frame=f)
        for s in (-1, 1):
            dx, dy = -math.sin(ang) * s * .56, math.cos(ang) * s * .56; me = mesh(lambda b_: bmesh.ops.create_cone(b_, cap_ends=True, segments=16, radius1=.10, radius2=.075, depth=2.)); uvs = me.uv_layers.new(name='UVMap')
            for l in me.loops: v = me.vertices[l.vertex_index].co; uvs.data[l.index].uv = (math.atan2(v.y, v.x) / 6.283, v.z * .5)
            obj('post', me, post, loc=(x + dx, y + dy, z - 1.08)); obj('stud', mesh(lambda b_: bmesh.ops.create_uvsphere(b_, u_segments=16, v_segments=10, radius=.055)), brass, loc=(x + dx, y + dy, z + .085))
    # imported CC0 models: rocks, lanterns, ship, ducks
    lib = {}
    def lo(role):
        if role in lib: return lib[role]
        bf = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{ER}/{role}/{role}.gltf'); new = [o for o in bpy.data.objects if o not in bf]; bpy.context.view_layer.update(); col = bpy.data.collections.new('P_' + role)
        for o in new:
            if o.type == 'MESH' and 'boulder' in role:
                b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.remove_doubles(b_, verts=b_.verts, dist=1e-4); b_.to_mesh(o.data); b_.free()
        A = np.array([tuple(o.matrix_world @ Vector(v)) for o in new if o.type == 'MESH' for v in o.bound_box]); a, b = A.min(0), A.max(0)
        for o in new:
            for z in list(o.users_collection): z.objects.unlink(o)
            col.objects.link(o)
        col.instance_offset = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2]); lib[role] = (col, b - a, new); return lib[role]
    def put(role, p, size, rz, axis=2, sq=1.): col, d, _ = lo(role); o = bpy.data.objects.new('i_' + role, None); o.instance_type = 'COLLECTION'; o.instance_collection = col; k = size / d[axis]; o.scale = (k, k, k * sq); o.location = p; o.rotation_euler = (0, 0, rz); tile.objects.link(o); return o
    ROCK = ['namaqualand_boulder_02', 'namaqualand_boulder_05', 'boulder_01']
    # islets with the cast: they stand on a flat stone, facing the marble that comes towards them
    class Ctx: pass
    c = Ctx(); c.sc = sc; c.used = []; c.NF = NF; K = Cast(c, EXTRA); cast = CAST
    occ = []
    for role, x, q, h in cast:
        u = 4.1 if role == 'dragon' else 2.25 if h < 2 else 2.9; y = yp(x) + q * u; st = put('namaqualand_boulder_05', (x, y, -.55), 2.6, rng.uniform(0, 6.28), 0, .9); occ.append((x, y, 1.5))
        zt = -.55 + max((lambda v: v[2] - of[2] if math.hypot(v[0] - of[0], v[1] - of[1]) * st.scale[0] < .28 else -9)(ob.matrix_world @ v_.co) for ob in lib['namaqualand_boulder_05'][2] if ob.type == 'MESH' for of in [lib['namaqualand_boulder_05'][0].instance_offset] for v_ in ob.data.vertices) * st.scale[2]
        o = K.put(role, (x, y, zt - .03), h, math.atan2(yp(x - 2.4) - y, -2.4) + math.pi / 2, .10 if role == 'strongk' else 0, x); sc.collection.objects.unlink(o); tile.objects.link(o)
    for x, q, u, z in ((1.4, 1, 1.55, 0), (7.4, -1, 1.5, 0), (21.6, 1, 1.7, 0), (28., -1, 1.7, 0), (39., -1, 1.6, 0), (45.3, 1, 1.6, 0), (50.4 - L + L, -1, 1.6, 0)): put('rubber_duck_toy', (x % L, yp(x) + q * u, -.04), .55, math.atan2(-q, -1.2) + math.pi / 2)
    for role, x, q, u, h, rad, turn in LMARK:                              # famous buildings standing in the lake, each with its own flood lights
        y = yp(x) + q * u; o = K.put(role, (x, y, -.12), h, -math.pi / 2 + math.atan2(-y, -9.) + math.pi + turn, 0, x); sc.collection.objects.unlink(o); tile.objects.link(o); occ.append((x, y, rad + .5)); occ += [(x - k * 1.6, y - q * k * .25, .9) for k in range(1, 7)]
        for tl in (0, 1):
            for dx, dy, dz, en in ((-rad - 2.6, -q * 1.4, .7, 260), (-rad - 1.6, q * 1.6, h * .75, 170)):
                pl = bpy.data.lights.new('LMK', 'POINT'); pl.color = (1, .74, .46); pl.energy = en; pl.shadow_soft_size = .5; lo2 = bpy.data.objects.new('LMK', pl); lo2.location = (x + dx + tl * L, y + dy, dz); lo2.visible_glossy = False; sc.collection.objects.link(lo2)
    for i in range(46):
        x = rng.uniform(0, L); q = rng.choice((-1, 1)); u = rng.uniform(3.2, 11); s = rng.uniform(.9, 2.6) * (1 + .08 * u); y = yp(x) + q * u
        if any(math.hypot(x - a, y - b) < r + s * .55 for a, b, r in occ): continue
        occ.append((x, y, s * .5)); put(ROCK[int(rng.integers(3))], (x, y, -.35 * s * .5), s, rng.uniform(0, 6.28), 0, rng.uniform(.8, 1.5))
    lamps = []
    for x in np.arange(2.2, L - 1, L / 9): q = 1 if len(lamps) % 2 else -1; y = yp(x) + q * 1.32; me = mesh(lambda b_: bmesh.ops.create_cone(b_, cap_ends=True, segments=12, radius1=.06, radius2=.05, depth=2.2)); uvs = me.uv_layers.new(name='UVMap'); obj('lpost', me, post, loc=(x, y, -.1)); put('wooden_lantern_01', (x, y, .98), .42, .3); lamps.append((x, y, 1.18))
    put('dutch_ship_medium', (30, 17, -.9), 9.5, 2.2); put('dutch_ship_medium', (12, -21, -.9), 11, .9)
    # year sign, one per era, the track runs between the digits
    gx = 7.4; font = bpy.data.fonts.load(os.path.join(HERE, 'assets', 'fonts', 'Anton-Regular.ttf')); sgn = src('sign', tint=(1., .52, .10), rough=.22, metal=1., emi=.55)
    for e in ERAS:
        s_ = str(e[2])
        for part, q in ((s_[:2], 1), (s_[2:], -1)):
            cu = bpy.data.curves.new('t', 'FONT'); cu.body = part; cu.font = font; cu.size = 4.3; cu.extrude = .28; cu.bevel_depth = .035 if e[2] > 1996 else 0; cu.align_x = 'CENTER'; cu.resolution_u = 1 if e[2] < 1990 else 2 if e[2] < 2000 else 6; o0 = bpy.data.objects.new('t', cu); sc.collection.objects.link(o0); me = bpy.data.meshes.new_from_object(o0.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o0); me.materials.clear()
            obj(f'YEAR_{e[1]}_{q}', me, sgn, loc=(gx, yp(gx) + q * 2.75, .55), rot=(math.pi / 2, 0, -math.pi / 2))
    # sky lanterns (2027 only)
    lan = src('skylan', tint=(1, .24, .025), emi=2.6, rough=.8); lme = mesh(lambda b_: bmesh.ops.create_cone(b_, cap_ends=True, segments=14, radius1=.16, radius2=.24, depth=.5)); X27 = bpy.data.collections.new('X27')
    for i in range(70): x = rng.uniform(0, L); q = rng.choice((-1, 1)); u = rng.uniform(3, 20); o = obj('X27_lan', lme, lan, X27, (x, q * u, rng.uniform(2.5, 9) + .1 * u), (rng.uniform(-.1, .1), rng.uniform(-.1, .1), 0), rng.uniform(.8, 1.5))
    for i in range(-1, 3):
        for cl in (tile, X27): o = bpy.data.objects.new(f'{cl.name}_inst{i}', None); o.instance_type = 'COLLECTION'; o.instance_collection = cl; o.location = (i * L, 0, 0); sc.collection.objects.link(o)
    # water
    wat = bpy.data.materials.new('WATER'); obj('WATER', mesh(lambda b_: bmesh.ops.create_grid(b_, x_segments=2, y_segments=2, size=400)), wat, sc.collection)
    # marble
    A = bpy.data.objects.new('MARBLE', None); sc.collection.objects.link(A); sw = np.zeros((128, 256, 3), np.uint8); yy, xx = np.mgrid[0:128, 0:256]; s = np.sin(2 * np.pi * (2 * xx / 256 + .9 * yy / 128)); sw[:] = (30, 120, 255); sw[s > .35] = (250, 245, 240); sw[s < -.75] = (200, 60, 20); cv2.imwrite(work + '/swirl.png', sw)
    ms = src('marble', img=img(work + '/swirl.png'), rough=.12)
    def uvs(seg, rg):
        def fn(b_): bmesh.ops.create_uvsphere(b_, u_segments=seg, v_segments=rg, radius=R, calc_uvs=True) if b_.loops.layers.uv.new('UVMap') else None
        return fn
    for n_, sg, rg in (('M_lo', 10, 7), ('M_hi', 64, 40)): o = obj(n_, mesh(uvs(sg, rg), n_ == 'M_hi'), ms, sc.collection); o.parent = A
    gl = bpy.data.materials.new('GLASS'); o = obj('M_glass', mesh(uvs(72, 48)), gl, sc.collection); o.parent = A
    for k, col in enumerate(((1, .22, .02), (1, .85, .25), (.02, .35, 1), (1, .05, .25))):                 # twisted ribbons inside the glass
        P = [];F = []; n = 48
        for i in range(n + 1):
            z = -.24 + .48 * i / n; r = .205 * math.sqrt(max(0, 1 - (z / .245) ** 2)); a = k * math.pi / 2 + 4.2 * z / .24
            for j in range(5): rr = r * (.12 + .88 * j / 4); a2 = a + .35 * j / 4; P.append((rr * math.cos(a2), rr * math.sin(a2), z))
        for i in range(n):
            for j in range(4): q = i * 5 + j; F.append((q, q + 1, q + 6, q + 5))
        me = bpy.data.meshes.new('rb'); me.from_pydata(P, [], F); me.polygons.foreach_set('use_smooth', [True] * len(F)); m_ = bpy.data.materials.new(f'CORE{k}'); m_.use_nodes = True; b_ = m_.node_tree.nodes['Principled BSDF']; b_.inputs['Base Color'].default_value = (*col, 1); b_.inputs['Emission Color'].default_value = (*col, 1); b_.inputs['Emission Strength'].default_value = .30; o = obj('M_core', me, m_, sc.collection); o.parent = A
    A.rotation_mode = 'XYZ'
    for f in range(-2, NF + 3): p = pos(f / FPS); A.location = p; A.rotation_euler = (.45 * math.sin(2 * math.pi * f / NF), (p[0]) / R * round(L / R / 2 / math.pi) * 2 * math.pi * R / L, .3); A.keyframe_insert('location', frame=f); A.keyframe_insert('rotation_euler', frame=f)
    # sparks at each hit + fireworks (2027 only, on the hits of the last and first bar)
    def burst(name, t, centre, speed, n, size, col, life, grav, es, col_, trail=7, tw=.05):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); em = nt.nodes.new('ShaderNodeEmission'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); em.inputs[0].default_value = (*col, 1); nt.links.new(em.outputs[0], ou.inputs[0]); m['fx'] = 1; me = None
        o = bpy.data.objects.new(name, bpy.data.meshes.new(name)); base = bmesh.new(); bmesh.ops.create_icosphere(base, subdivisions=1, radius=1); bv = np.array([tuple(v.co) for v in base.verts]); bf_ = [[v.index for v in f.verts] for f in base.faces]; base.free()
        d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; sp = speed * (rng.uniform(.85, 1., n) if trail > 1 else rng.uniform(.3, 1., n)); V_ = []; F_ = []
        if trail == 1: d[:, 2] = abs(d[:, 2]) + .3
        o['p'] = 0; frames = range(0, int(life * FPS) + 1, 1); cnt = n * trail; o.data.from_pydata([(0, 0, -50)] * (cnt * len(bv)), [], [[k * len(bv) + a for a in fc] for k in range(cnt) for fc in bf_]); o.data.materials.append(m); col_.objects.link(o)
        def at(s): dr = 1.6; k = (1 - np.exp(-dr * s)) / dr if trail > 1 else s; return np.array(centre) + d * (sp * k)[:, None] + np.array([0, 0, -.5 * grav * s * s])
        # shape keys are heavy: store baked arrays, a frame handler writes the mesh
        arr = np.zeros((len(frames), cnt * len(bv), 3), np.float32)
        for fi in frames:
            s = fi / FPS
            for tr in range(trail):
                st = max(0, s - tr * tw); c0 = at(st); rad = size * (1 - .75 * tr / max(1, trail)) * max(0, 1 - (s / life) ** 3); arr[fi, tr * n * len(bv):(tr + 1) * n * len(bv)] = (c0[:, None] + bv[None] * rad).reshape(-1, 3)
        np.save(f'{work}/fx_{name}.npy', arr); FX.append(dict(name=name, t=t, es=es, life=life))
    FX = []; X_ = bpy.data.collections.new('FXC'); sc.collection.children.link(X_); X28 = bpy.data.collections.new('FW'); sc.collection.children.link(X28)
    for i, t in enumerate(HT):
        p = pos(t); burst(f'spk{i}', t, (p[0], p[1], p[2] - R), 3.2 if N_[i][2] > 1 else 2.2, 34 if N_[i][2] > 1 else 18, .015, (1, .62, .18), .5, 7., 26., X_, 1)
    COL = [(1, .42, .04), (.08, .42, 1), (1, .04, .16), (.10, 1, .25), (1, .70, .22), (.62, .10, 1)]
    def fw(t, k, big=1.): xc = xt(t); burst(f'fw{len(FX)}', t, (xc + rng.uniform(17, 27), yp(xc) + rng.uniform(-6.5, 6.5), rng.uniform(8.5, 15)), 8.5 * big, 120, .085 * big, COL[k % 6], 1.9, 1.2, 14., X28, 9, .035)
    k = 0
    for b, n in FWB:
        for _ in range(n): fw(T0 + b * Q + (T if b * Q < 1.9 else 0), k, rng.uniform(.8, 1.25)); k += 1
    # camera: behind the marble, looking ahead
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(56); cd.clip_end = 900; cam.rotation_mode = 'QUATERNION'; scr = []; zs = np.array([pos((f % NF) / FPS)[2] for f in range(NF)]); K_ = np.exp(-.5 * (np.arange(-40, 41) / 11.) ** 2); K_ /= K_.sum(); zf = np.convolve(np.r_[zs[-40:], zs, zs[:40]], K_, 'valid'); lq = None
    for f in range(-2, NF + 3):
        t = f / FPS; x, y, z = pos(t); g_ = f % NF; low = sum(a_ * math.exp(-.5 * ((t + k_ * T - c_) / w_) ** 2) for c_, w_, a_ in LOW for k_ in (-1, 0, 1)); swg = math.sin(2 * math.pi * t / T * 3); cz = 1.75 + .55 * zf[g_] - .95 * low + .25 * swg; yc = .72 * yp(x - 3.6) + .5 * math.sin(2 * math.pi * t / T * 2)
        cam.location = (x - 3.9, yc, cz); tg = Vector((x + 3.2, .62 * yp(x) + .38 * yp(x + 4), .55 + .55 * zf[g_] + 2.65 * low + TILT)); q_ = (tg - cam.location).to_track_quat('-Z', 'Y')
        if lq and q_.dot(lq) < 0: q_.negate()
        lq = q_; cam.rotation_quaternion = q_; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        if 0 <= f < NF: M = Matrix.Translation(cam.location) @ q_.to_matrix().to_4x4(); v = M.inverted() @ Vector((x, y, z)); k = .5 / math.tan(cd.angle_y / 2); scr.append((540 + v.x / -v.z * k * 1920, 960 - v.y / -v.z * k * 1920))
    cd.dof.aperture_fstop = 2.2; cd.dof.focus_distance = 4.1
    # lights
    hd = cv2.imread(X + 'qwantani_sunset_2k.hdr', cv2.IMREAD_UNCHANGED); g_ = cv2.GaussianBlur(hd.sum(2), (0, 0), 6); v_, u_ = np.unravel_index(g_.argmax(), g_.shape); el = max(math.radians(11), math.pi / 2 - (v_ + .5) / hd.shape[0] * math.pi); su = (u_ + .5) / hd.shape[1]; azs = math.radians(-13)
    print('sun at', u_, v_, 'elev', math.degrees(math.pi / 2 - (v_ + .5) / hd.shape[0] * math.pi)); D = Vector((math.cos(el) * math.cos(azs), math.cos(el) * math.sin(azs), math.sin(el))); ld = bpy.data.lights.new('SUN', 'SUN'); lo_ = bpy.data.objects.new('SUN', ld); lo_.rotation_mode = 'QUATERNION'; lo_.rotation_quaternion = D.to_track_quat('Z', 'Y'); sc.collection.objects.link(lo_)
    for i, p in enumerate(lamps):
        for tl in (0, 1):
            pl = bpy.data.lights.new('LAMP', 'POINT'); pl.color = (1, .55, .2); pl.energy = 30; pl.shadow_soft_size = .08; o = bpy.data.objects.new('LAMP', pl); o.location = (p[0] + tl * L, p[1], p[2]); sc.collection.objects.link(o)
    pl = bpy.data.lights.new('FWL', 'AREA'); pl.size = 14; o = bpy.data.objects.new('FWL', pl); sc.collection.objects.link(o)
    fl_ = bpy.data.lights.new('FILL', 'AREA'); fl_.size = 5; fl_.energy = 420; fl_.color = (1, .82, .66); fo = bpy.data.objects.new('FILL', fl_); fo.parent = cam; fo.location = (-2.5, 4.5, 2.5); fo.rotation_euler = (-.75, -.25, 0); fo.visible_glossy = False; sc.collection.objects.link(fo)
    for f in range(0, NF): t = f / FPS; e_ = sum(math.exp(-max(0, (t - (T0 + b * Q)) % T) / .45) for b, _ in FWB); o.location = (xt(t) + 9, 0, 13); o.rotation_euler = (0, -.6, 0); pl.energy = 5200 * e_; o.keyframe_insert('location', frame=f); pl.keyframe_insert('energy', frame=f)
    # imported materials -> source descriptions
    def up(sock, typ):
        st = [l.from_node for l in sock.links]; seen = set()
        while st:
            n = st.pop(0)
            if n in seen: continue
            seen.add(n)
            if n.type == typ and n.image: return n.image
            st += [l.from_node for i in n.inputs for l in i.links]
    for m in bpy.data.materials:
        if m.name in SRC or not m.use_nodes or m.name in ('WATER', 'GLASS') or m.name.startswith('CORE') or m.get('fx'): continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: em = next((n for n in m.node_tree.nodes if n.type == 'EMISSION'), None); SRC[m.name] = dict(img=up(em.inputs[0], 'TEX_IMAGE') if em else None, tint=tuple(em.inputs[0].default_value)[:3] if em else (.5, .5, .5), nor=None, rgh=None, rough=.6, metal=0., emi=0., alpha=None, glow=False, scale=1.); continue
        i = b.inputs; im = up(i['Base Color'], 'TEX_IMAGE'); a = i['Alpha']; SRC[m.name] = dict(img=im, tint=(1, 1, 1) if im else tuple(i['Base Color'].default_value)[:3], nor=up(i['Normal'], 'TEX_IMAGE'), rgh=None, rough=.55 if i['Roughness'].links else max(.2, i['Roughness'].default_value), metal=0. if i['Metallic'].links else min(.8, i['Metallic'].default_value), emi=0., alpha=(up(a, 'TEX_IMAGE') if a.links else None), glow=False, scale=1.)
    # low-detail versions of the meshes
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(('WATER', 'M_', 'spk', 'fw', 'YEAR', 'X27', 'KEY', 'post', 'stud', 'lpost')): continue
        n = len(o.data.polygons); md = o.modifiers.new('LOD', 'DECIMATE'); md.ratio = 1; o['np'] = n
    json.dump({k: {a: (b.name if hasattr(b, 'name') else b) for a, b in v.items()} for k, v in SRC.items()}, open(work + '/src.json', 'w'))
    for d in (bpy.data.images, bpy.data.materials, bpy.data.collections):
        for z in d: z.use_fake_user = True
    sc.render.engine = 'CYCLES'; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=work + '/scene.blend')
    cr = [dict(name=m['name'], user=m['user'], license=m['license'], url=m['url']) for m in c.used]
    json.dump(dict(T=T, nfr=NF, hits=[(t, i) for i, t in enumerate(HT)], scr=scr, fx=FX, credits=cr, sun=(su, azs, el), D=tuple(D)), open(work + '/plan.json', 'w')); print('built', len(bpy.data.objects), 'objects')

# ---------------------------------------------------------------- era looks
def look(e, plan, S, work):
    """switch the whole open scene to era e"""
    import bpy, cv2
    sc = bpy.context.scene; D = plan['D']; k = [x[1] for x in ERAS].index(e); E = lambda *n: e in n; flat = k <= 3
    TS = dict(e80=8, e85=16, e96=8, e01=64, e05=128).get(e)
    def small(name, n):
        if not n: return bpy.data.images[name]
        key = f'{name}@{n}'
        if key in bpy.data.images: return bpy.data.images[key]
        im = bpy.data.images[name]; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = cv2.resize(a.reshape(h, w, 4), (n, n), interpolation=cv2.INTER_AREA); o = bpy.data.images.new(key, n, n, alpha=True); o.colorspace_settings.name = im.colorspace_settings.name; o.pixels.foreach_set(a.ravel()); o.update(); o.pack(); return o
    def make(m, s, keep=False):
        ee = 'e85' if keep and k > 1 else e; kk = 1 if keep and k > 1 else k; fl = kk <= 3; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; Lk = nt.links.new; out = N('ShaderNodeOutputMaterial'); m.use_backface_culling = False
        def M(op, a, b=None, c=None):
            n = N('ShaderNodeMath'); n.operation = op
            for i, v in enumerate((a, b, c)):
                if v is None: continue
                (Lk(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v))
            return n.outputs[0]
        def VM(op, a, b, sc_=None):
            n = N('ShaderNodeVectorMath'); n.operation = op
            for i, v in enumerate((a, b)):
                if v is None: continue
                (Lk(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v))
            if sc_ is not None: (Lk(sc_, n.inputs['Scale']) if hasattr(sc_, 'links') else setattr(n.inputs['Scale'], 'default_value', sc_))
            return n.outputs[1 if op == 'DOT_PRODUCT' else 0]
        ts = 16 if keep and k > 1 else TS; alpha = None
        if s['img']:
            t = N('ShaderNodeTexImage'); t.image = small(s['img'], ts); t.interpolation = 'Closest' if kk <= 2 else 'Linear'; col = VM('MULTIPLY', t.outputs[0], tuple(s['tint']))
            if s['alpha']: ta = N('ShaderNodeTexImage'); ta.image = small(s['alpha'], None if kk > 2 else 64); alpha = ta.outputs[1]
        else: c = N('ShaderNodeRGB'); c.outputs[0].default_value = (*s['tint'], 1); col = VM('MULTIPLY', c.outputs[0], (1, 1, 1))
        glow = 0.
        if s['glow']: glow = N('ShaderNodeValue'); glow.name = 'GLOW'; glow = glow.outputs[0]
        if fl:
            geo = N('ShaderNodeNewGeometry'); nn = geo.outputs['True Normal' if kk <= 2 else 'Normal']; dl = VM('DOT_PRODUCT', nn, (-.45, -.35, .82))
            if ee == 'e80':
                w = N('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = 1.5; hs = N('ShaderNodeHueSaturation'); nm = VM('NORMALIZE', col, None); hs.inputs['Saturation'].default_value = 2.2; Lk(nm, hs.inputs['Color']); c2 = VM('SCALE', hs.outputs[0], None, M('ADD', M('MULTIPLY', w.outputs[0], 1.25), M('MULTIPLY', glow, .6)))
            else:
                sh = M('MULTIPLY_ADD', M('MAXIMUM', dl, -.35), .75, .52)
                if ee == 'e85': sh = M('ADD', M('MULTIPLY', M('GREATER_THAN', dl, .25), .55), .5)
                c2 = VM('SCALE', col, None, M('ADD', M('MULTIPLY', sh, 1.25), M('ADD', M('MULTIPLY', glow, 1.6), min(.6, s['emi']))))
            sf = N('ShaderNodeEmission'); Lk(c2, sf.inputs[0]); sf = sf.outputs[0]
        elif kk == 4:
            d = N('ShaderNodeBsdfDiffuse'); Lk(col, d.inputs[0]); em = N('ShaderNodeEmission'); Lk(VM('SCALE', col, None, M('ADD', .36 + min(1, s['emi']), M('MULTIPLY', glow, 1.8))), em.inputs[0]); ad = N('ShaderNodeAddShader'); Lk(d.outputs[0], ad.inputs[0]); Lk(em.outputs[0], ad.inputs[1]); sf = ad.outputs[0]
        else:
            b = N('ShaderNodeBsdfPrincipled'); Lk(col, b.inputs['Base Color']); b.inputs['Metallic'].default_value = s['metal']; b.inputs['Roughness'].default_value = s['rough']
            if s['rgh']: t = N('ShaderNodeTexImage'); t.image = bpy.data.images[s['rgh']]; Lk(M('MULTIPLY', t.outputs[0], .75), b.inputs['Roughness'])
            if s['nor']: t = N('ShaderNodeTexImage'); t.image = bpy.data.images[s['nor']]; t.image.colorspace_settings.name = 'Non-Color'; nm = N('ShaderNodeNormalMap'); nm.inputs[0].default_value = 1.2; Lk(t.outputs[0], nm.inputs[1]); Lk(nm.outputs[0], b.inputs['Normal'])
            if s['glow']: b.inputs['Coat Weight'].default_value = .6 if kk > 5 else 0.; b.inputs['Coat Roughness'].default_value = .08
            if m.name == 'marble': b.inputs['Coat Weight'].default_value = 1.; b.inputs['Coat Roughness'].default_value = .02; b.inputs['Roughness'].default_value = .4 if kk == 5 else .08
            Lk(col, b.inputs['Emission Color']); es = M('ADD', M('MULTIPLY', glow, 1.7), s['emi'] if ee == 'e27' or s['emi'] < 1 else 0.); Lk(es, b.inputs['Emission Strength']); sf = b.outputs[0]
        if alpha: tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); Lk(M('GREATER_THAN', alpha, .5), mx.inputs[0]); Lk(tr.outputs[0], mx.inputs[1]); Lk(sf, mx.inputs[2]); sf = mx.outputs[0]
        Lk(sf, out.inputs[0])
    cowm = {s.material.name for o in bpy.data.collections['C_cow'].all_objects if o.type == 'MESH' for s in o.material_slots if s.material} if SUSCOW else set()      # the sus one never upgrades
    for name, s in S.items():
        if name in bpy.data.materials: make(bpy.data.materials[name], s, name in cowm)
    for m in bpy.data.materials:
        if m.get('fx') and m.node_tree: n = next((n for n in m.node_tree.nodes if n.type == 'EMISSION'), None); n.inputs[1].default_value = (5. if m.name.startswith('spk') else 2.4) if k >= 5 else 1.
    g = bpy.data.materials['GLASS']; g.use_nodes = True; nt = g.node_tree; nt.nodes.clear(); b = nt.nodes.new('ShaderNodeBsdfGlass'); b.inputs['Roughness'].default_value = 0; b.inputs['IOR'].default_value = 1.45; o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0], o.inputs[0])
    # water
    m = bpy.data.materials['WATER']; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; Lk = nt.links.new; out = N('ShaderNodeOutputMaterial'); tc = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeMapping'); Lk(tc.outputs['Position'], mp.inputs[0]); vl = N('ShaderNodeValue'); vl.name = 'TIME'
    def ramp(sock, stops, itp='LINEAR'):
        r = N('ShaderNodeValToRGB'); r.color_ramp.interpolation = itp; el = r.color_ramp.elements
        while len(el) < len(stops): el.new(.5)
        for x, (p, c) in zip(el, stops): x.position = p; x.color = (*c, 1)
        Lk(sock, r.inputs[0]); return r.outputs[0]
    if k <= 4:
        if e == 'e80':
            sp = N('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Position'], sp.inputs[0]); cam = N('ShaderNodeCameraData'); mx = None
            for ax in (0, 1):
                a = N('ShaderNodeMath'); a.operation = 'PINGPONG'; Lk(sp.outputs[ax], a.inputs[0]); a.inputs[1].default_value = L / 26 / 2 if ax == 0 else 1.; d = N('ShaderNodeMath'); d.operation = 'MULTIPLY_ADD'; Lk(cam.outputs['View Z Depth'], d.inputs[0]); d.inputs[1].default_value = .0016; d.inputs[2].default_value = .004; l = N('ShaderNodeMath'); l.operation = 'LESS_THAN'; Lk(a.outputs[0], l.inputs[0]); Lk(d.outputs[0], l.inputs[1])
                if mx is None: mx = l.outputs[0]
                else: q = N('ShaderNodeMath'); q.operation = 'MAXIMUM'; Lk(mx, q.inputs[0]); Lk(l.outputs[0], q.inputs[1]); mx = q.outputs[0]
            fd = N('ShaderNodeMapRange'); Lk(cam.outputs['View Z Depth'], fd.inputs[0]); fd.inputs[1].default_value = 4; fd.inputs[2].default_value = 60; fd.inputs[3].default_value = .55; fd.inputs[4].default_value = .05; q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; Lk(mx, q.inputs[0]); Lk(fd.outputs[0], q.inputs[1]); em = N('ShaderNodeEmission'); em.inputs[0].default_value = (.02, .55, .9, 1); Lk(q.outputs[0], em.inputs[1]); sf = em.outputs[0]
        else:
            vo = N('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '4D'; vo.feature = 'DISTANCE_TO_EDGE' if k >= 3 else 'F1'; vo.inputs['Scale'].default_value = {1: .55, 2: .5, 3: .9, 4: .9}[k]; Lk(vl.outputs[0], vo.inputs['W'])
            if k == 3: sn = N('ShaderNodeVectorMath'); sn.operation = 'SNAP'; sn.inputs[1].default_value = (.045,) * 3; Lk(tc.outputs['Position'], sn.inputs[0]); Lk(sn.outputs[0], vo.inputs['Vector'])
            else: Lk(tc.outputs['Position'], vo.inputs['Vector'])
            c = ramp(vo.outputs[0], {1: [(0, (.01, .12, .75)), (.62, (.05, .35, 1)), ], 2: [(0, (.02, .16, .42)), (.5, (.03, .22, .52)), (.8, (.05, .30, .62))], 3: [(0, (.30, .62, .70)), (.05, (.05, .30, .45)), (.5, (.02, .16, .32))], 4: [(0, (.32, .62, .68)), (.05, (.05, .28, .42)), (.5, (.02, .15, .30))]}[k], 'CONSTANT' if k <= 2 else 'LINEAR')
            em = N('ShaderNodeEmission'); Lk(c, em.inputs[0]); sf = em.outputs[0]
            if k == 4: em.inputs[1].default_value = .4; d = N('ShaderNodeBsdfDiffuse'); Lk(c, d.inputs[0]); ad = N('ShaderNodeAddShader'); Lk(d.outputs[0], ad.inputs[0]); Lk(em.outputs[0], ad.inputs[1]); sf = ad.outputs[0]
    else:
        b = N('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (.004, .022, .034, 1); b.inputs['Roughness'].default_value = .04 if k > 5 else .16; b.inputs['IOR'].default_value = 1.36; hs = []
        for s, w in ((.9, 1.), (3.6, .30)):
            n = N('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = 3; mm = N('ShaderNodeMapping'); mm.inputs['Scale'].default_value = (1, .42, 1); Lk(tc.outputs['Position'], mm.inputs[0]); Lk(mm.outputs[0], n.inputs['Vector']); Lk(vl.outputs[0], n.inputs['W']); q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; Lk(n.outputs[0], q.inputs[0]); q.inputs[1].default_value = w; hs.append(q.outputs[0])
        a = N('ShaderNodeMath'); Lk(hs[0], a.inputs[0]); Lk(hs[1], a.inputs[1]); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .34 if k > 5 else .8; bp.inputs['Distance'].default_value = .10; Lk(a.outputs[0], bp.inputs['Height']); Lk(bp.outputs[0], b.inputs['Normal']); sf = b.outputs[0]
    Lk(sf, out.inputs[0])
    # sky: what the camera sees and what lights the scene
    hn = 'qwantani_dusk_2' if e == 'e27' else 'qwantani_sunset'; su, azs, el = plan['sun']; X = ER + f'/tex/{hn}_2k.hdr'; w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; Lk = nt.links.new; out = N('ShaderNodeOutputWorld'); tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = -(azs - (math.pi - su * 2 * math.pi) if False else 0); Lk(tc.outputs['Generated'], mp.inputs[0])
    # equirect u for direction phi is .5 - phi/2pi, so rotate the lookup until the sun sits at azs
    ph_img = (.5 - su) * 2 * math.pi; mp.inputs['Rotation'].default_value[2] = ph_img - azs; bg = N('ShaderNodeBackground'); Lk(bg.outputs[0], out.inputs[0])
    if e == 'e80': bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
    else:
        if k <= 4:
            fn = f'{work}/sky_{e}.png'; h = cv2.imread(X, cv2.IMREAD_UNCHANGED); h = cv2.resize(h, (1024, 512), interpolation=cv2.INTER_AREA); h = h * .38; h = np.clip(h / (h + .75) * 1.25, 0, 1) ** (1 / 2.2); hv = cv2.cvtColor(h.astype(np.float32), cv2.COLOR_BGR2HSV); hv[..., 1] = np.minimum(1, hv[..., 1] * 1.7); h = cv2.cvtColor(hv, cv2.COLOR_HSV2BGR); hh = h.copy()
            if k == 1:                                            # colour bands and a square-pixel sun
                h = np.zeros((512, 1024, 3), np.float32); px = np.mgrid[0:512, 0:1024] // 3; stp = [(0, (.55, .10, .16)), (150, (.75, .16, .30)), (186, (.72, .25, .62)), (210, (.45, .35, .95)), (228, (.25, .55, 1.)), (243, (.25, .80, 1.))]
                for y0, c_ in stp: h[y0:] = c_
                for (y0, _), (_, c0) in zip(stp[1:], stp): h[y0:y0 + 6][(px[0] + px[1])[y0:y0 + 6] % 2 == 0] = c0
                sx = int(su * 1024); yy, xx = np.mgrid[0:512, 0:1024]; h[((yy // 3 * 3 - 238) ** 2 + (xx // 3 * 3 - sx) ** 2) < 30 ** 2] = (.75, 1, 1)
            elif k == 2: r = h.mean(1, keepdims=True); h = np.repeat(cv2.resize(r, (1, 512)), 8, 1); h = np.clip(h * (.8, .92, 1.08), 0, 1)
            elif k == 3: h = cv2.resize(h, (160, 80), interpolation=cv2.INTER_AREA)
            cv2.imwrite(fn, (np.clip(h, 0, 1) * 255).astype(np.uint8)); im = bpy.data.images.load(fn, check_existing=False)
        else: im = bpy.data.images.load(X, check_existing=True)
        t = N('ShaderNodeTexEnvironment'); t.image = im; t.interpolation = 'Closest' if k == 1 else 'Linear'; Lk(mp.outputs[0], t.inputs[0]); Lk(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = dict(e10=.42, e15=.42, e20=.42, e27=.05).get(e, 1.)
        if k >= 5: hs = N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.55 if e == 'e27' else 1.4; ga = N('ShaderNodeGamma'); ga.inputs[1].default_value = 1.45 if e == 'e27' else 1.12; Lk(t.outputs[0], hs.inputs['Color']); Lk(hs.outputs[0], ga.inputs[0]); Lk(ga.outputs[0], bg.inputs[0])
    # objects of this era
    for o in bpy.data.objects:
        n = o.name
        if n.startswith('YEAR_'): o.hide_render = n.split('_')[1] != e
        elif n.startswith('M_lo'): o.hide_render = k > 2
        elif n.startswith('M_hi'): o.hide_render = not 3 <= k <= 6
        elif n.startswith(('M_glass', 'M_core')): o.hide_render = k < 7
        elif n.startswith('X27_inst') or n.startswith('fw'): o.hide_render = e != 'e27'
        elif n.startswith('spk'): o.hide_render = k < 1
        elif o.type == 'LIGHT': o.hide_render = not {'SUN': k >= 4, 'LAMP': k >= 6, 'FWL': e == 'e27', 'FILL': k >= 5, 'LMK': k >= 6}[n.split('.')[0]]
        md = o.modifiers.get('LOD') if o.type == 'MESH' else None
        if md:
            np_ = max(1, o['np']); cow = SUSCOW and o.name in {q.name for q in bpy.data.collections['C_cow'].all_objects}; tgt = (260 if k <= 2 else 1500 if k <= 4 else 1e9); tgt = 200 if cow and k > 2 else tgt; md.ratio = min(1, max(tgt / np_, .0005)); md.show_render = md.show_viewport = md.ratio < 1
        if o.type == 'MESH' and k == 5: o.visible_glossy = False
        elif o.type == 'MESH': o.visible_glossy = True
    ld = bpy.data.lights['SUN']; ld.energy = dict(e05=3.0, e10=4.5, e15=4.5, e20=4.5, e27=.35).get(e, 0); ld.color = (1, .80, .55) if e == 'e05' else (1, .62, .34); ld.angle = 0 if k <= 5 else math.radians(1.6)
    bpy.data.lights['FILL'].energy = FILL27 if e == 'e27' else 420
    for l in bpy.data.lights:
        if l.name.startswith('LAMP'): l.energy = 10 if k < 8 else 24
    c = sc.cycles; c.device = 'CPU'; c.use_denoising = k >= 3; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.use_adaptive_sampling = False; c.use_fast_gi = k >= 5; c.fast_gi_method = 'REPLACE'; c.ao_bounces_render = 1; c.max_bounces = 0 if k <= 4 else (2 if k == 5 else 6); c.diffuse_bounces = 0 if k <= 4 else 1; c.glossy_bounces = 0 if k <= 4 else (1 if k == 5 else 3); c.transmission_bounces = 0 if k < 7 else 5; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; w.light_settings.distance = 4
    c.pixel_filter_type = 'BOX' if k in (1, 2) else 'BLACKMAN_HARRIS'; c.filter_width = 1.5 if k > 2 else .6
    sc.view_settings.view_transform = 'Standard' if k <= 4 else 'AgX'; sc.view_settings.look = 'None' if k <= 4 else ('AgX - Punchy' if e == 'e27' else 'AgX - Medium High Contrast'); sc.view_settings.exposure = 0 if k <= 4 else dict(e10=.55, e15=.55, e20=.5, e27=.75)[e]
    sc.camera.data.dof.use_dof = k >= 7; sc.render.use_motion_blur = e == 'e27'; sc.render.motion_blur_shutter = .35
def fx(f, plan, work, cache={}):
    import bpy
    for i, t in enumerate(HT):
        s = (f / FPS - t + 1 / 60) % T; n = bpy.data.materials[f'key{i}'].node_tree.nodes.get('GLOW')
        if n: n.outputs[0].default_value = math.exp(-s / .22) if s < 1.5 else 0.
    for q in plan['fx']:
        a = cache.get(q['name'])
        if a is None: a = cache[q['name']] = np.load(f"{work}/fx_{q['name']}.npy")
        o = bpy.data.objects[q['name']]; i = f - math.ceil(q['t'] * FPS - 1e-6); sh = 0
        if i < 0 and f + NF - math.ceil(q['t'] * FPS - 1e-6) < len(a): i += NF; sh = -L
        if q['name'].startswith('fw') and q['t'] >= T and i >= NF: i -= NF
        on = 0 <= i < len(a); o['on'] = int(on)
        if on: o.data.vertices.foreach_set('co', (a[i] + np.array([sh, 0, 0], np.float32)).ravel()); o.data.update(); o.location = (0, 0, 0)
        else: o.location = (0, 0, -900)
def render(work, secs, only=None, frames=None, res=None, spp=None, out=''):
    import bpy; t0 = time.time(); plan = json.load(open(work + '/plan.json')); S = json.load(open(work + '/src.json')); bpy.ops.wm.open_mainfile(filepath=work + '/scene.blend'); sc = bpy.context.scene; done = 0; tot = 0
    for e in ERAS:
        if only and e[1] not in only: continue
        J = frames or jobs()[e[1]]; d = f'{work}/{out}{e[1]}'; os.makedirs(d, exist_ok=True); J = [f for f in J if not os.path.exists(f'{d}/{f:04d}.png')]; tot += len(J)
        if not J or time.time() - t0 > secs: continue
        look(e[1], plan, S, work); w, h = e[4:6] if not res else (res[0], res[1]) if e[4] > res[0] else e[4:6]; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; sc.cycles.samples = spp or e[6]; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; te = time.time(); n0 = done
        for f in J:
            if time.time() - t0 > secs: break
            sc.frame_set(f); fx(f, plan, work); bpy.data.materials['WATER'].node_tree.nodes['TIME'].outputs[0].default_value = 1.4 * math.sin(2 * math.pi * f / NF); sc.render.filepath = f'{d}/tmp_{f:04d}.png'; bpy.ops.render.render(write_still=True); os.replace(f'{d}/tmp_{f:04d}.png', f'{d}/{f:04d}.png'); done += 1
        print(f'ERA {e[1]} {done - n0} frames, {(time.time() - te) / max(1, done - n0):.1f} s each', flush=True)
    print(f'done {done}, left {tot - done}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('--work', required=True); p.add_argument('--secs', type=float, default=560); p.add_argument('--out'); p.add_argument('--meta'); p.add_argument('--only'); p.add_argument('--frames'); p.add_argument('--res'); p.add_argument('--spp', type=int); p.add_argument('--test', action='store_true'); a = p.parse_args(); W = os.path.abspath(a.work)
    if a.cmd == 'build': build(W)
    elif a.cmd == 'render': render(W, a.secs, a.only.split(',') if a.only else None, [int(x) for x in a.frames.split(',')] if a.frames else None, [int(x) for x in a.res.split('x')] if a.res else None, a.spp, 'test_' if a.test else '')
    else: import eras_av; (eras_av.final(W, a.out, a.meta) if a.cmd == 'final' else sys.exit(0 if eras_av.gate(W, a.out) else 1))
