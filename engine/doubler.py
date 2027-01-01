"""DOUBLER: a glass marble doubles its size with EVERY hit. It starts at 1 cm beside a die and 42 hits later it is bigger than the star Arcturus.
The world is one true-to-scale line-up (object n is about 2^n cm) on a logarithmic spiral; the camera pulls back by a factor of 2 per hit, so the picture never runs out.
  python3 doubler.py fetch|build|render|final|check|sound --work W [--assets DIR] [--secs 560] [--frames 0,60 --res 405x720 --spp 8 --test] [--out F.mp4 --meta F.json]
Everything lives in view units: scene = true size / 2^lam(t) cm, turned by -lam*TH. Frames -PRE..-1 are the morning scene again, used for the loop (the universe ends up inside the marble).
Render is resumable."""
import os, sys, json, math, argparse, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); THM = os.path.join(HERE, 'assets', 'themes'); FPS = 30; Q = .4375; T0 = .2; T = 48 * Q; NF = round(T * FPS); PRE = 16
_A = [(60, 1), (60, 1), (67, 1), (67, 1), (69, 1), (69, 1), (67, 2), (65, 1), (65, 1), (64, 1), (64, 1), (62, 1), (62, 1), (60, 2)]; _B = [(67, 1), (67, 1), (65, 1), (65, 1), (64, 1), (64, 1), (62, 2)]
MEL = _A + _B + _B + _A
def notes():
    b = 0; o = []
    for m, d in MEL: o.append((b, m + 12, d)); b += d
    assert b == 48, b; return o
N_ = notes(); HT = [T0 + b * Q for b, _, _ in N_]; M = len(N_); assert M == 42
CM = 1.; MT = 100.; KM = 1e5
# id, label, size text, true height in cm (marble lands on top), model
OBJ = [('dice', 'DICE', '1.6 cm', 1.6), ('lychee', 'LYCHEE', '4 cm', 3.4), ('croissant', 'CROISSANT', '6 cm', 6.), ('duck', 'RUBBER DUCK', '10 cm', 10.), ('football', 'FOOTBALL', '22 cm', 22.), ('gnome', 'GARDEN GNOME', '45 cm', 45.), ('hydrant', 'FIRE HYDRANT', '80 cm', 80.),
       ('astro', 'HUMAN', '1.8 m', 180.), ('trex', 'T. REX', '4 m', 400.), ('house', 'HOUSE', '8 m', 800.), ('tree', 'OLD TREE', '14 m', 1400.), ('ship', 'PIRATE SHIP', '30 m', 3000.), ('taj', 'TAJ MAHAL', '73 m', 7300.), ('liberty', 'STATUE OF LIBERTY', '93 m', 9300.),
       ('pyramid', 'GREAT PYRAMID', '139 m', 13900.), ('eiffel', 'EIFFEL TOWER', '330 m', 33000.), ('burj', 'BURJ KHALIFA', '828 m', 82800.), ('vesuv', 'MOUNT VESUVIUS', '1.3 km', 1.28e5), ('fuji', 'MOUNT FUJI', '3.8 km', 3.78e5), ('kili', 'KILIMANJARO', '5.9 km', 5.9e5), ('everest', 'MOUNT EVEREST', '8.8 km', 8.85e5),
       ('phobos', 'PHOBOS', '22 km', 22 * KM), ('comet', 'COMET HALE-BOPP', '60 km', 60 * KM), ('lutetia', 'ASTEROID LUTETIA', '100 km', 100 * KM), ('amalthea', 'AMALTHEA', '167 km', 167 * KM), ('mimas', 'MIMAS', '396 km', 396 * KM), ('ceres', 'CERES', '940 km', 940 * KM), ('pluto', 'PLUTO', '2,377 km', 2377 * KM),
       ('moon', 'THE MOON', '3,474 km', 3474 * KM), ('mars', 'MARS', '6,779 km', 6779 * KM), ('earth', 'EARTH', '12,742 km', 12742 * KM), ('kepler', 'KEPLER-22b', '27,000 km', 27000 * KM), ('neptune', 'NEPTUNE', '49,244 km', 49244 * KM), ('saturn', 'SATURN', '116,460 km', 116460 * KM), ('jupiter', 'JUPITER', '139,820 km', 139820 * KM),
       ('barnard', "BARNARD'S STAR", '260,000 km', 2.6e5 * KM), ('cygni', '61 CYGNI', '925,000 km', 9.25e5 * KM), ('sun', 'THE SUN', '1.39 million km', 1.3927e6 * KM), ('sirius', 'SIRIUS', '2.4 million km', 2.38e6 * KM), ('bellatrix', 'BELLATRIX', '8 million km', 8.0e6 * KM), ('pollux', 'POLLUX', '12.6 million km', 1.26e7 * KM), ('arcturus', 'ARCTURUS', '35 million km', 3.53e7 * KM)]
assert len(OBJ) == M; GR = 21                                                                    # from this object on we are in space
H_ = [o[3] / 2. ** n for n, o in enumerate(OBJ)]; assert all(.7 < h < 2. for h in H_), H_
C_ = 3.3; TH = math.radians(8.5); R1 = .5                                                          # spiral radius at scale 1, turn per doubling, marble radius at scale 1
STAR = dict(barnard=(1, .035, .006), cygni=(1, .16, .012), sun=(1, .44, .035), sirius=(.30, .55, 1), bellatrix=(.05, .17, 1), pollux=(1, .25, .02), arcturus=(1, .11, .010)); STARE = dict(barnard=1.15, cygni=1.25, sun=1.7, sirius=1.6, bellatrix=1.3, pollux=1.3, arcturus=1.2)
ss = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1., max(0., x)))
def lam(t):
    """log2 of the view scale: n + .5 at hit n, straight in between (slower on the long notes), corners rounded"""
    def raw(t):
        if t <= HT[0]: return .5 + (t - HT[0]) / (2 * Q)
        if t >= HT[-1]: return M - .5 + (t - HT[-1]) / (2 * Q)
        i = max(k for k, h in enumerate(HT) if h <= t); return i + .5 + (t - HT[i]) / (HT[i + 1] - HT[i])
    return sum(raw(t + d) for d in (-.16, -.08, 0, .08, .16)) / 5
def cur(t): return -1 if t < HT[0] - 1e-9 else max(k for k, h in enumerate(HT) if h <= t + 1e-9)
def dia(t):
    """true diameter / 2^(cur+1) cm: doubles at the hit with a little overshoot"""
    i = cur(t)
    if i < 0: return 1.
    s = t - HT[i]; return 1 - .5 * math.exp(-s / .035) * math.cos(s / .05) if s < .5 else 1.
def sp(n, lm): r = C_ * 2. ** (n - lm); a = (n - lm) * TH; return r * math.cos(a), r * math.sin(a)                                  # point n of the spiral in view units
def top(n, lm): n = n % M if 0 <= n < M else n; return (H_[n] if 0 <= n < M else 1.3) * 2. ** (n - lm)
def pos(t):
    """centre and radius of the marble in view units"""
    lm = lam(t); i = cur(t); t1 = HT[i + 1] if i + 1 < M else HT[-1] + 2 * Q; t0 = HT[i] if i >= 0 else HT[0] - 2 * Q; u = (t - t0) / (t1 - t0); lg = t1 - t0 > 1.5 * Q
    a, b = sp(i, lm), sp(i + 1, lm); za, zb = top(i, lm), top(i + 1, lm); r = R1 * dia(t) * 2. ** (i + 1 - lm); hop = (1.75 if lg else 1.05) * 2. ** (i + .9 - lm)
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, za + (zb - za) * u + 4 * hop * u * (1 - u) + r, r

# ---------------------------------------------------------------- scene
def build(work, assets):
    import bpy, bmesh, cv2; from mathutils import Vector, Matrix, noise
    os.makedirs(work, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = -PRE; sc.frame_end = NF - 1; rng = np.random.default_rng(8); X = assets + '/tex/'; SS = assets + '/sss/'
    img = lambda p, cs='sRGB': (lambda im: (setattr(im.colorspace_settings, 'name', cs), im)[1])(bpy.data.images.load(p, check_existing=True))
    used = []; cr = {}
    for th in ('storm', 'xmas', 'ocean'):
        for m in json.load(open(f'{THM}/{th}/credits.json'))['models']: cr[m.get('role') or m['name']] = dict(m, p=f'{THM}/{th}/{m["file"]}')
    def mat(name, col=(.8, .8, .8), rough=.6, metal=0., emi=0., ecol=None, im=None, nor=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if emi: b.inputs['Emission Color'].default_value = (*(ecol or col), 1); b.inputs['Emission Strength'].default_value = emi
        if im: n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; nt.links.new(n.outputs[0], b.inputs['Base Color'])
        if nor: n = nt.nodes.new('ShaderNodeTexImage'); n.image = nor; k = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs[0], k.inputs['Color']); nt.links.new(k.outputs[0], b.inputs['Normal'])
        return m
    def mesh(fn, smooth=True):
        b = bmesh.new(); fn(b); me = bpy.data.meshes.new('m'); b.to_mesh(me); b.free()
        if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        return me
    def newcol(name): return bpy.data.collections.new(name)
    def link(name, me, m, col, loc=(0, 0, 0), rot=(0, 0, 0), s=1):
        o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = s if hasattr(s, '__len__') else (s,) * 3; col.objects.link(o)
        if m and not me.materials: me.materials.append(m)
        return o
    def sphere(b, seg=96, rg=64, r=.5): b.loops.layers.uv.new('UVMap'); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=rg, radius=r, calc_uvs=True)
    def box(b, x, y, z, sx, sy, sz, mi=0):
        n0 = len(b.faces); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((sx, sy, sz, 1))); b.faces.ensure_lookup_table()
        for f in b.faces[n0:]: f.material_index = mi
    # ---- every object as a collection of height 1, centred, standing on z = 0
    def load(key, path, keep=None, dec=None, frame=8):
        bf = set(bpy.data.objects); ba = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in bf]
        for ac in set(bpy.data.actions) - ba:
            for l in ac.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            if len(fc.keyframe_points) > 1 and not fc.modifiers: fc.modifiers.new('CYCLES')
        sc.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get(); P = []; col = newcol('O_' + key)
        for o in new:
            bad = o.type == 'MESH' and (o.name.startswith('Icosphere') or (keep and not keep(o)))
            for z in list(o.users_collection): z.objects.unlink(o)
            if bad or o.type in ('LIGHT', 'CAMERA'): continue
            col.objects.link(o)
        sc.collection.children.link(col); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        for o in col.objects:
            if o.type != 'MESH': continue
            e = o.evaluated_get(dg); me = e.to_mesh(); P += [tuple(e.matrix_world @ v.co) for v in me.vertices]; e.to_mesh_clear()
            if dec: md = o.modifiers.new('d', 'DECIMATE'); md.ratio = dec
        sc.collection.children.unlink(col); A = np.array(P); lo, hi = A.min(0), A.max(0); col.instance_offset = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]); return col, hi - lo
    LIB = {}; gl = lambda n: f'{assets}/{n}/{n}.gltf'
    def role(key, r, **k): LIB[key] = load(key, cr[r]['p'], **k); used.append(cr[r])
    def made(key, fn, d=(1, 1, 1)): col = newcol('O_' + key); fn(col); LIB[key] = (col, np.array(d, float))
    # die
    def dice(c):
        def f(b): bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation((0, 0, .5))); bmesh.ops.bevel(b, geom=b.edges[:], offset=.13, segments=6, profile=.5, affect='EDGES')
        link('die', mesh(f), mat('die', (.62, .012, .02), .18), c); w = mat('pip', (.9, .9, .86), .35); g = .24; F = {(0, -1): [(-g, -g), (g, g), (0, 0), (-g, g), (g, -g)], (-1, 0): [(-g, -g), (g, g), (0, 0)], (1, 0): [(-g, 0), (g, 0), (-g, g), (g, g), (-g, -g), (g, -g)], (0, 1): [(0, 0)], 'top': [(-g, -g), (g, g), (-g, g), (g, -g)]}
        for k, P in F.items():
            for a, h in P:
                if k == 'top': link('p', mesh(lambda b: bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=10, radius=.085)), w, c, (a, h, .998), (0, 0, 0), (1, 1, .12))
                else: nx, ny = k; link('p', mesh(lambda b: bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=10, radius=.085)), w, c, (nx * .498 - ny * a, ny * .498 + nx * a, .5 + h), (0, 0, 0), (.12 if nx else 1, .12 if ny else 1, 1))
    made('dice', dice)
    LIB['lychee'] = load('lychee', gl('food_lychee_01')); LIB['croissant'] = load('croissant', gl('croissant')); LIB['duck'] = load('duck', f'{THM}/eras/rubber_duck_toy/rubber_duck_toy.gltf'); LIB['football'] = load('football', gl('football'), keep=lambda o: 'inflated' in o.name); LIB['gnome'] = load('gnome', gl('garden_gnome'))
    LIB['hydrant'] = load('hydrant', gl('fire_hydrant'), keep=lambda o: 'aged' not in o.name); role('astro', 'astro'); role('trex', 'trex', frame=20); role('house', 'shop'); LIB['tree'] = load('tree', gl('island_tree_02'), dec=.22); role('ship', 'Pirate Ship'); role('taj', 'taj'); role('liberty', 'liberty'); role('eiffel', 'eiffel')
    def pyramid(c):
        def f(b):
            n = 34
            for i in range(n): s = 1.62 * (1 - i / n); box(b, 0, 0, (i + .5) / n, s, s, 1 / n * .98)
        m = mat('pyr', (.60, .40, .20), .9); nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 17; br.inputs['Color1'].default_value = (.66, .43, .20, 1); br.inputs['Color2'].default_value = (.46, .29, .13, 1); br.inputs['Mortar'].default_value = (.16, .09, .04, 1); mp = nt.nodes.new('ShaderNodeVectorMath'); mp.operation = 'DOT_PRODUCT'; cb = nt.nodes.new('ShaderNodeCombineXYZ'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0]); ad = nt.nodes.new('ShaderNodeMath'); nt.links.new(sx.outputs[0], ad.inputs[0]); nt.links.new(sx.outputs[1], ad.inputs[1]); nt.links.new(ad.outputs[0], cb.inputs[0]); nt.links.new(sx.outputs[2], cb.inputs[1]); nt.links.new(cb.outputs[0], br.inputs['Vector']); nt.links.new(br.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); link('pyr', mesh(f, False), m, c)
    made('pyramid', pyramid, (1.62, 1.62, 1))
    def burj(c):
        def f(b):
            for k in range(3):
                a = k * 2 * math.pi / 3 + math.pi / 2
                for i in range(9): h = .20 + .060 * i + .020 * k; d = .098 - .0105 * i; bmesh.ops.create_cone(b, cap_ends=True, segments=20, radius1=.030, radius2=.030, depth=h, matrix=Matrix.Translation((d * math.cos(a), d * math.sin(a), h / 2)))
            for r, h in ((.036, .74), (.024, .83), (.013, .91), (.006, 1.)): bmesh.ops.create_cone(b, cap_ends=True, segments=16, radius1=r, radius2=r * .8, depth=h, matrix=Matrix.Translation((0, 0, h / 2)))
        m = mat('burj', (.34, .42, .52), .16, .75); nt = m.node_tree; N = nt.nodes.new; tc = N('ShaderNodeTexCoord'); wv = N('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 24; cr_ = N('ShaderNodeValToRGB'); cr_.color_ramp.elements[0].position = .62; cr_.color_ramp.elements[1].position = .75; nt.links.new(tc.outputs['Object'], wv.inputs[0]); nt.links.new(wv.outputs[1], cr_.inputs[0]); b_ = nt.nodes['Principled BSDF']; b_.inputs['Emission Color'].default_value = (1, .62, .25, 1); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .30; nt.links.new(cr_.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b_.inputs['Emission Strength']); o = link('burj', mesh(f, False), m, c); o.scale = (1.7, 1.7, 1)
    made('burj', burj)
    # mountains: a round grid pushed up, steeper than real so that the next one still fits beside it
    rk, rn, sn, snn = img(X + 'rock_face_diff.jpg'), img(X + 'rock_face_nor.jpg', 'Non-Color'), img(X + 'snow_02_diff.jpg'), None
    def mountain(key, prof, snow, rocky, tint, crater=0., lava=False, rad=1.25, seed=0):
        def go(c):
            nr, na = 120, 220; V_ = []; F_ = []
            for i in range(nr + 1):
                q = i / nr; r = rad * q
                for j in range(na):
                    a = 2 * math.pi * j / na; x, y = r * math.cos(a), r * math.sin(a); z = prof(q); p = Vector((x * 1.7 + seed, y * 1.7, seed * .7)); rg = 1 - abs(noise.noise(p * 1.3)) * 2; d = noise.hetero_terrain(p * 2.2, .8, 2.1, 6, .6, noise_basis='PERLIN_ORIGINAL'); rid = math.cos(a * 7 + 3 * noise.noise(p)) * .5
                    z += rocky * (.30 * (d - .8) + .22 * (rg - .5) + .10 * rid) * ss(q * 5) * (1 - ss((q - .7) / .3)) * (1 - .35 * q); z = z if q > crater else z - .09 * (1 - (q / max(crater, 1e-6)) ** 2); V_.append((x, y, max(z, -.02) if q < .985 else -.03))
            for i in range(nr):
                for j in range(na): a, b = i * na + j, i * na + (j + 1) % na; F_.append((a, a + na, b + na, b))
            me = bpy.data.meshes.new(key); me.from_pydata(V_, [], F_); me.polygons.foreach_set('use_smooth', [True] * len(F_)); zt = max(v[2] for v in V_); k = 1 / zt
            m = bpy.data.materials.new('mt_' + key); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b_ = nt.nodes['Principled BSDF']; b_.inputs['Roughness'].default_value = .8; tc = N('ShaderNodeTexCoord'); ge = N('ShaderNodeNewGeometry')
            def tx(im, s): t_ = N('ShaderNodeTexImage'); t_.image = im; t_.projection = 'BOX'; t_.projection_blend = .3; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (s, s, s); L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], t_.inputs[0]); return t_
            r_ = tx(rk, 1.5); mi = N('ShaderNodeMix'); mi.data_type = 'RGBA'; mi.blend_type = 'MULTIPLY'; mi.inputs[0].default_value = 1; L(r_.outputs[0], mi.inputs[6]); mi.inputs[7].default_value = (*tint, 1); sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0]); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 6; L(tc.outputs['Object'], nz.inputs[0]); sn_ = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sn_.inputs[0])
            mr = N('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; L(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = .55; mr.inputs[2].default_value = -.275; ad = N('ShaderNodeMath'); L(sx.outputs[2], ad.inputs[0]); L(mr.outputs[0], ad.inputs[1]); ad2 = N('ShaderNodeMath'); ad2.operation = 'MULTIPLY_ADD'; L(sn_.outputs[2], ad2.inputs[0]); ad2.inputs[1].default_value = .45; L(ad.outputs[0], ad2.inputs[2]); rp = N('ShaderNodeMapRange'); rp.inputs[1].default_value = snow + .25; rp.inputs[2].default_value = snow + .33; L(ad2.outputs[0], rp.inputs[0]); m2 = N('ShaderNodeMix'); m2.data_type = 'RGBA'; L(rp.outputs[0], m2.inputs[0]); L(mi.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = (.86, .90, .97, 1)
            g_ = N('ShaderNodeMapRange'); g_.inputs[1].default_value = .30; g_.inputs[2].default_value = .08; L(ad.outputs[0], g_.inputs[0]); m3 = N('ShaderNodeMix'); m3.data_type = 'RGBA'; L(g_.outputs[0], m3.inputs[0]); L(m2.outputs[2], m3.inputs[6]); m3.inputs[7].default_value = (.045, .085, .025, 1); L(m3.outputs[2], b_.inputs['Base Color']); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .03; L(nz.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b_.inputs['Normal'])
            link(key, me, m, c, s=(1, 1, k))
            if lava:
                lv = mat('lava', (1, .16, .01), .6, 0, 7., (1, .13, .012)); z0 = (prof(0) - .09) * k; link('lavapool', mesh(lambda b: bmesh.ops.create_circle(b, cap_ends=True, segments=40, radius=crater * rad * .95)), lv, c, (0, 0, z0 + .055))
                for a0, ln in ((3.3, .62), (2.6, .40), (4.3, .48), (.4, .5)):
                    P = []; Fc = []; n = 50
                    for i in range(n + 1):
                        q = crater + .005 + (ln) * i / n; a = a0 + .16 * math.sin(i * .25 + a0); j = int(a / 2 / math.pi * na) % na; w = .035 * (1 - .6 * i / n) / max(q, .1) * .35
                        for s_ in (-1, 1): aa = a + s_ * w; ii = min(nr, int(q * nr)); jj = int(round(aa / 2 / math.pi * na)) % na; zz = max(V_[ii * na + jj][2], V_[min(nr, ii + 1) * na + jj][2], V_[max(0, ii - 1) * na + jj][2]); P.append((rad * q * math.cos(aa), rad * q * math.sin(aa), zz * k + .012))
                    for i in range(n): Fc.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
                    me2 = bpy.data.meshes.new('lv'); me2.from_pydata(P, [], Fc); link('lavaflow', me2, lv, c)
        made(key, go, (2 * rad, 2 * rad, 1))
    mountain('vesuv', lambda q: (1 - q) ** 1.35 if q > .13 else (1 - .13) ** 1.35, 9., .22, (.50, .36, .30), crater=.13, lava=True, seed=3)
    mountain('fuji', lambda q: (1 - q) ** 1.75 if q > .07 else (1 - .07) ** 1.75, .48, .12, (.32, .36, .50), crater=.06, seed=11, rad=1.45)
    mountain('kili', lambda q: (1 - q ** 1.5) ** 1.5 * (1 if q > .2 else 1), .62, .30, (.62, .46, .32), seed=23, rad=1.3)
    mountain('everest', lambda q: (1 - q) ** 1.05, .22, .62, (.50, .50, .58), seed=41, rad=1.3)
    # small worlds: bumpy rocks with craters
    def rock(key, axes, tint, seed, ncr, big=None, amp=.10):
        def go(c):
            def f(b): bmesh.ops.create_icosphere(b, subdivisions=6, radius=.5)
            me = mesh(f); r2 = np.random.default_rng(seed); cc = r2.normal(size=(ncr, 3)); cc /= np.linalg.norm(cc, axis=1)[:, None]; rr = .05 + .22 * r2.random(ncr) ** 3; cols = [(Vector(c_), r_) for c_, r_ in zip(cc, rr)]
            if big: cols.append((Vector(big[0]).normalized(), big[1]))
            for v in me.vertices:
                d = v.co.normalized(); h = amp * noise.hetero_terrain(d * 1.6 + Vector((seed, 0, 0)), .9, 2., 6, .5) * .5
                for c_, r_ in cols:
                    q = (d - c_).length / r_
                    if q < 1.35: h += r_ * (-.24 * (1 - q * q) if q < 1 else 0) + r_ * .09 * math.exp(-((q - 1) / .16) ** 2)
                    if big and r_ == big[1] and q < .22: h += r_ * .10 * (1 - q / .22)
                v.co = Vector(d * (.5 + h * .5)); v.co = Vector((v.co.x * axes[0], v.co.y * axes[1], v.co.z * axes[2]))
            z = [v.co.z for v in me.vertices]; lo, hi = min(z), max(z)
            for v in me.vertices: v.co = Vector((v.co.x, v.co.y, v.co.z - lo)) / (hi - lo)
            m = mat('rk_' + key, tint, .92); nt = m.node_tree; N = nt.nodes.new; tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 9; rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*[v * .45 for v in tint], 1); rp.color_ramp.elements[1].color = (*[min(1, v * 1.5) for v in tint], 1); rp.color_ramp.elements[0].position = .32; rp.color_ramp.elements[1].position = .68; nt.links.new(tc.outputs['Object'], nz.inputs[0]); nt.links.new(nz.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .03; nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); link(key, me, m, c)
        made(key, go)
    rock('phobos', (1.25, 1.05, .95), (.34, .25, .19), 2, 60, ((-.5, -.9, .1), .55)); rock('comet', (1.25, 1., .85), (.20, .30, .36), 5, 24, amp=.22); rock('lutetia', (1.3, 1., .9), (.42, .38, .33), 7, 50, ((.3, -1, .3), .5)); rock('amalthea', (1.4, 1.05, .95), (.55, .15, .06), 9, 40, amp=.14); rock('mimas', (1, 1, 1), (.58, .58, .60), 12, 110, ((-.45, -.95, .35), .46), amp=.03)
    def planet(key, tex=None, tint=None, emi=0., tilt=.3, yaw=0., cloud=False, ring=False, rough=.75, bump=0.):
        def go(c):
            m = bpy.data.materials.new('pl_' + key); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; col = None
            if tex: t_ = N('ShaderNodeTexImage'); t_.image = img(SS + tex + '.jpg'); col = t_.outputs[0]
            if tint and col: mi = N('ShaderNodeMix'); mi.data_type = 'RGBA'; mi.blend_type = 'MULTIPLY'; mi.inputs[0].default_value = 1; L(col, mi.inputs[6]); mi.inputs[7].default_value = (*tint, 1); col = mi.outputs[2]
            if key == 'pluto':                                          # the pale heart-shaped plain
                tc = N('ShaderNodeTexCoord'); big = None
                for c_, r_ in (((-.17, -.43, .10), .19), ((.06, -.47, .12), .18), ((-.05, -.47, -.04), .17)):
                    vd = N('ShaderNodeVectorMath'); vd.operation = 'DISTANCE'; L(tc.outputs['Object'], vd.inputs[0]); vd.inputs[1].default_value = c_; mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = r_; mr.inputs[2].default_value = r_ - .03; L(vd.outputs['Value'], mr.inputs[0])
                    if big: mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(big, mx.inputs[0]); L(mr.outputs[0], mx.inputs[1]); big = mx.outputs[0]
                    else: big = mr.outputs[0]
                mi = N('ShaderNodeMix'); mi.data_type = 'RGBA'; L(big, mi.inputs[0]); L(col, mi.inputs[6]); mi.inputs[7].default_value = (.92, .80, .64, 1); col = mi.outputs[2]
            if cloud: ct = N('ShaderNodeTexImage'); ct.image = img(SS + '2k_earth_clouds.jpg', 'Non-Color'); mi = N('ShaderNodeMix'); mi.data_type = 'RGBA'; L(ct.outputs[0], mi.inputs[0]); L(col, mi.inputs[6]); mi.inputs[7].default_value = (.95, .97, 1, 1); col = mi.outputs[2]
            if emi:                                                     # a star: granules, darker spots, brighter middle
                nt.nodes.remove(b); e = N('ShaderNodeEmission'); tc = N('ShaderNodeTexCoord'); n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 15; n1.inputs['Detail'].default_value = 9; n1.inputs['Roughness'].default_value = .66; n1.inputs['Distortion'].default_value = .35; L(tc.outputs['Object'], n1.inputs[0]); rp = N('ShaderNodeValToRGB'); E0 = rp.color_ramp.elements; E0[0].position = .34; E0[1].position = .66; E0[0].color = (*[v ** 1.25 * .30 for v in tint], 1); E0[1].color = (*[min(1, v * 1.7 + .05) for v in tint], 1); L(n1.outputs[0], rp.inputs[0]); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; L(lw.outputs['Facing'], ma.inputs[0]); ma.inputs[1].default_value = -.55 * emi; ma.inputs[2].default_value = 1.25 * emi; L(rp.outputs[0], e.inputs[0]); L(ma.outputs[0], e.inputs[1]); L(e.outputs[0], nt.nodes['Material Output'].inputs[0])
            else:
                L(col, b.inputs['Base Color'])
                if bump: bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .012; L(t_.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
                if key in ('earth', 'neptune', 'kepler', 'mars'): lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .22; b.inputs['Emission Color'].default_value = (*dict(earth=(.12, .40, 1), neptune=(.08, .22, 1), kepler=(.10, .9, .75), mars=(1, .30, .10))[key], 1); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(lw.outputs['Facing'], mu.inputs[0]); mu.inputs[1].default_value = .9; L(mu.outputs[0], b.inputs['Emission Strength'])
            o = link(key, mesh(lambda b_: sphere(b_, 128, 80)), m, c, (0, 0, .5), (tilt, 0, yaw))
            if ring:
                V_ = []; F_ = []; n = 200; me = bpy.data.meshes.new('ring')
                for i in range(n): a = 2 * math.pi * i / n; V_ += [(.5 * r * math.cos(a), .5 * r * math.sin(a), 0) for r in (1.24, 2.27)]
                F_ = [(2 * i, 2 * i + 1, (2 * i + 3) % (2 * n), (2 * i + 2) % (2 * n)) for i in range(n)]; me.from_pydata(V_, [], F_); uv = me.uv_layers.new(name='UVMap')
                for l in me.loops: uv.data[l.index].uv = (l.vertex_index % 2, .5)
                m2 = mat('ring', (1, 1, 1), .8); nt = m2.node_tree; t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = img(SS + '2k_saturn_ring_alpha.png'); b = nt.nodes['Principled BSDF']; nt.links.new(t_.outputs[0], b.inputs['Base Color']); nt.links.new(t_.outputs[1], b.inputs['Alpha']); b.inputs['Emission Strength'].default_value = .25; nt.links.new(t_.outputs[0], b.inputs['Emission Color']); link('ring', me, m2, c, (0, 0, .5), (tilt, .12, 0))
        made(key, go)
    planet('ceres', '2k_ceres_fictional', bump=.5); planet('pluto', '2k_moon', (1.45, 1.02, .68), yaw=0., bump=.3); planet('moon', '2k_moon', (1.25, 1.22, 1.16), yaw=1.57, tilt=.1, bump=.6); planet('mars', '2k_mars', (1.2, .95, .85), yaw=.6, bump=.4); planet('earth', '2k_earth_daymap', (1.25, 1.25, 1.25), cloud=True, yaw=2.9, tilt=.38, rough=.45); planet('kepler', '2k_neptune', (.30, 2.2, 1.1), rough=.4, cloud=True, yaw=.8, tilt=.9); planet('neptune', '2k_neptune', (.9, 1., 1.3)); planet('saturn', '2k_saturn', (1.1, 1., .85), ring=True, tilt=.38); planet('jupiter', '2k_jupiter', (1.15, 1.02, .92), tilt=.06)
    for k_, c_ in STAR.items(): planet(k_, tint=c_, emi=STARE[k_])
    # ---- scattered small things, one set per doubling
    gem = [load(f's_{n}', gl(n))[0] for n in ('moon_rock_01', 'moon_rock_03', 'moon_rock_05')]; flo = [load(f's_{n}', gl(n)) for n in ('flower_gazania', 'fern_02')]; D_ = {}
    def tree_(b):
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=.05, radius2=.04, depth=.3, matrix=Matrix.Translation((0, 0, .15)))
        for i in range(8):
            z, r, h = .20 + .10 * i, .33 * (1 - i / 8.6), .20; ap = b.verts.new((0, 0, z + h)); n = 22; rg_ = np.random.default_rng(i); V2 = []
            for j in range(n): a = 2 * math.pi * (j + .3 * rg_.random()) / n; q = r * (1.08 if j % 2 else .66) * rg_.uniform(.88, 1.1); V2.append(b.verts.new((q * math.cos(a), q * math.sin(a), z - (.05 if j % 2 else 0) * rg_.uniform(.6, 1.3))))
            for j in range(n): b.faces.new((V2[j], V2[(j + 1) % n], ap))
    tc_ = newcol('S_tree'); link('t', mesh(tree_, False), mat('conif', (.022, .075, .030), .75), tc_); hc = []
    for i, (w, h, c_) in enumerate(((.5, .5, (.55, .42, .34)), (.42, 1.1, (.34, .38, .46)), (.36, 1.7, (.25, .29, .38)))):
        k = newcol(f'S_house{i}'); ms = mat(f'hs{i}', c_, .6); nt = ms.node_tree; N = nt.nodes.new; tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0]); ad = N('ShaderNodeMath'); nt.links.new(sx.outputs[0], ad.inputs[0]); nt.links.new(sx.outputs[1], ad.inputs[1]); cb = N('ShaderNodeCombineXYZ'); nt.links.new(ad.outputs[0], cb.inputs[0]); nt.links.new(sx.outputs[2], cb.inputs[1]); br = N('ShaderNodeTexBrick'); br.offset = 0; br.inputs['Scale'].default_value = 5; br.inputs['Mortar Size'].default_value = .032; br.inputs['Brick Width'].default_value = .45; br.inputs['Row Height'].default_value = .5; br.inputs['Color1'].default_value = (1, .58, .22, 1); br.inputs['Color2'].default_value = (.02, .02, .03, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1); br.inputs['Bias'].default_value = -.1; nt.links.new(cb.outputs[0], br.inputs['Vector']); b_ = nt.nodes['Principled BSDF']; nt.links.new(br.outputs[0], b_.inputs['Emission Color']); b_.inputs['Emission Strength'].default_value = 1.3; link('h', mesh(lambda b: box(b, 0, 0, h / 2, w, w, h), False), ms, k); hc.append(k)
    cl = newcol('S_cloud'); cm = mat('cloud', (.95, .95, .97), 1., 0, .10, (1, .80, .68)); r3 = np.random.default_rng(3)
    def puff(b):
        bmesh.ops.create_icosphere(b, subdivisions=5, radius=1)
        for v in b.verts: d = v.co.normalized(); v.co = d * (1 + .22 * noise.turbulence(d * 1.7 + Vector((i * 3., 0, 0)), 5, True) - .08)
    for i in range(20): a = r3.uniform(0, 6.28); q = r3.random() ** .7; s_ = (1 - .6 * q) * r3.uniform(.24, .40); link('c', mesh(puff), cm, cl, (.95 * q * math.cos(a), .55 * q * math.sin(a), s_ * .5), s=(s_ * 1.2, s_, s_ * .72))
    def inst(name, col, loc, rz, s, par): o = bpy.data.objects.new(name, None); o.instance_type = 'COLLECTION'; o.instance_collection = col; o.location = loc; o.rotation_euler = (0, 0, rz) if not hasattr(rz, '__len__') else rz; o.scale = (s,) * 3; o.parent = par; par.users_collection[0].objects.link(o); return o
    # ---- keyframed anchors: one per object and one per set
    root = newcol('WORLD'); sc.collection.children.link(root); FR = list(range(-PRE - 1, NF + 2)); LM = {f: lam(f / FPS) for f in FR}
    def key(o, n, z=0., rise=True, j0=-4.6, j1=6.4, wob=None):
        fs = [f for f in FR if j0 <= n - LM[f] <= j1]
        if not fs: return False
        for f in fs:
            lm = LM[f]; j = n - lm; k = 2. ** j; x, y = (0, 0) if wob == 'set' else sp(n, lm); g = ss((j1 - j) / 1.5) if rise else 1.
            o.location = (x, y, z * k); o.scale = (k * max(g, 1e-6),) * 3; o.rotation_euler = (0, 0, j * TH); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        if fs[-1] < FR[-1]: o.scale = (1e-6,) * 3; o.keyframe_insert('scale', frame=fs[-1] + 1)
        o['span'] = [fs[0], fs[-1]]; return True
    YAW = dict(trex=.5, astro=.0, duck=-.2, croissant=.25, ship=.9, house=-1.40, gnome=.0, dice=.5, taj=.0, eiffel=.3, pyramid=.55, liberty=.0, burj=.2)
    for n, (k_, _, _, h) in enumerate(OBJ):
        a = bpy.data.objects.new(f'A{n:02d}_{k_}', None); root.objects.link(a); key(a, n, j1=6.4 if n < GR else 5.4); col, d = LIB[k_]; s = H_[n] / d[2]; inst('i_' + k_, col, (0, 0, 0), -math.pi / 2 + YAW.get(k_, 0), s, a)
        if k_ == 'football': pass
        if k_ == 'comet':                                              # two tails, blue gas and white dust
            for w, c_, e_, az, ln in ((.28, (.10, .42, 1), .55, -1.25, 6.), (.50, (1, .80, .55), .30, -.95, 4.5)):
                V_ = []; F_ = []
                for i in range(25):
                    for j in range(20): q = i / 24; r = (.45 + w * 1.6 * q); an = 2 * math.pi * j / 20; V_.append((r * math.cos(an), q * ln, r * math.sin(an)))
                F_ = [(i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j) for i in range(24) for j in range(20)]; me = bpy.data.meshes.new('tail'); me.from_pydata(V_, [], F_); me.polygons.foreach_set('use_smooth', [True] * len(F_)); m = bpy.data.materials.new('tail'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*c_, 1); tr = N('ShaderNodeBsdfTransparent'); ad = N('ShaderNodeAddShader'); tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0]); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = 0; mr.inputs[2].default_value = ln; mr.inputs[3].default_value = e_; mr.inputs[4].default_value = 0; L(sx.outputs[1], mr.inputs[0]); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; iv = N('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; L(lw.outputs['Facing'], iv.inputs[1]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(mr.outputs[0], mu.inputs[0]); pw = N('ShaderNodeMath'); pw.operation = 'POWER'; L(iv.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 2.6; L(pw.outputs[0], mu.inputs[1]); L(mu.outputs[0], em.inputs[1]); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1]); ou = N('ShaderNodeOutputMaterial'); L(ad.outputs[0], ou.inputs[0]); o = link('tail', me, m, root, (0, 0, H_[n] * .5), (.55, 0, -math.pi / 2 - az)); o.parent = a
    def clear(n, x, y, r):                                              # free of the marble's road and of the big objects?
        for k in range(-3, 5):
            px, py = sp(n + k, n); w = .95 * 2. ** k * (1.35 if 0 <= n + k < M and OBJ[n + k][0] in ('taj', 'pyramid', 'vesuv', 'fuji', 'kili', 'everest', 'ship') else .9)
            if math.hypot(x - px, y - py) < w + r: return False
            qx, qy = sp(n + k + 1, n); u = np.linspace(0, 1, 9)
            if min(math.hypot(x - px - (qx - px) * v, y - py - (qy - py) * v) for v in u) < .35 * 2. ** k + r: return False
        return True
    for n in range(-3, 47):
        a = bpy.data.objects.new(f'SET{n}', None); root.objects.link(a)
        if not key(a, n, j0=-4.2, j1=5.2, wob='set'): bpy.data.objects.remove(a); continue
        cnt = 30 if n < GR else 15; got = 0
        for _ in range(600):
            if got >= cnt: break
            ang = rng.uniform(-1.25, 1.35); r = C_ * 2 ** rng.uniform(.0, 1.) * 1.1; x, y = r * math.cos(ang), r * math.sin(ang)
            if n < 3: kind, s = ('rock', rng.uniform(.18, .55)) if rng.random() < .62 else ('fl', rng.uniform(.5, .9))
            elif n < 8: kind, s = ('rock', rng.uniform(.2, .6)) if rng.random() < .25 else ('fl', rng.uniform(.5, 1.))
            elif n < 12: kind, s = ('tree', rng.uniform(.6, 1.3)) if rng.random() < .45 else ('fl', rng.uniform(.4, .8))
            elif n < 16: kind, s = ('house', rng.uniform(.25, .5) * (1 if n < 15 else .7)) if rng.random() < .5 else ('tree', rng.uniform(.3, .6))
            elif n < 21: kind, s = ('cloud', rng.uniform(.35, .7)) if rng.random() < .55 else ('house' if n < 18 else 'cloud', rng.uniform(.10, .18) if n < 18 else .4)
            else: kind, s = 'rock', rng.uniform(.05, .22)
            if n < GR and not clear(n, x, y, s * .45): continue
            z = 0.
            if kind == 'cloud': z = rng.uniform(.10, .8)
            if n >= GR: z = rng.uniform(-1.8, 3.2); 
            if n >= GR and not clear(n, x, y, .5): continue
            got += 1; rz = rng.uniform(0, 6.28)
            if kind == 'rock': inst('r', gem[int(rng.integers(3))], (x, y, z), (rng.uniform(0, 6) if n >= GR else 0, rng.uniform(0, 6) if n >= GR else 0, rz), s / .11, a)
            elif kind == 'fl': c_, d = flo[int(rng.integers(2))]; inst('f', c_, (x, y, z), rz, s * 1.5 / max(d), a)
            elif kind == 'tree': inst('t', tc_, (x, y, z), rz, s, a)
            elif kind == 'house': inst('h', hc[int(rng.integers(3))], (x, y, z), ang, s, a)
            else: inst('c', cl, (x, y, z), ang + 1.57 + rng.uniform(-.5, .5), s, a)
    # ---- ground: a planet-sized cap; its pictures change with the scale and cross-fade for ever
    V_ = [(0, 0, 0)]; F_ = []; A_ = np.r_[np.geomspace(2e-4, .3, 60), np.linspace(.33, math.pi - .02, 60)]; na = 160
    for a in A_: V_ += [(math.sin(a) * math.cos(2 * math.pi * j / na), math.sin(a) * math.sin(2 * math.pi * j / na), math.cos(a) - 1) for j in range(na)]
    F_ = [(0, 1 + j, 1 + (j + 1) % na) for j in range(na)] + [(1 + i * na + j, 1 + (i + 1) * na + j, 1 + (i + 1) * na + (j + 1) % na, 1 + i * na + (j + 1) % na) for i in range(len(A_) - 1) for j in range(na)]
    me = bpy.data.meshes.new('GROUND'); me.from_pydata(V_, [], F_); me.polygons.foreach_set('use_smooth', [True] * len(F_)); gm = bpy.data.materials.new('GROUND'); gm.use_nodes = True; nt = gm.node_tree; N = nt.nodes.new; L = nt.links.new; b_ = nt.nodes['Principled BSDF']; b_.inputs['Roughness'].default_value = .88; ge = N('ShaderNodeNewGeometry')
    LV = [(-2, 'brown_mud_leaves_01', (1.0, .9, .78)), (2.5, 'forrest_ground_01', (.95, .95, .75)), (7, 'leafy_grass', (.75, .95, .55)), (11, 'leafy_grass', (.55, .78, .42)), (14.5, 'aerial_grass_rock', (.75, .95, .62)), (18, 'aerial_rocks_02', (.55, .72, .62)), (22, 'aerial_rocks_02', (.35, .55, .75))]; acc = None
    def val(name): v = N('ShaderNodeValue'); v.name = name; return v.outputs[0]
    for i, (k, tx, tn) in enumerate(LV):
        mp = N('ShaderNodeMapping'); mp.name = f'MAP{i}'; L(ge.outputs['Position'], mp.inputs[0]); t_ = N('ShaderNodeTexImage'); t_.image = img(X + tx + '_diff.jpg'); L(mp.outputs[0], t_.inputs[0]); mi = N('ShaderNodeVectorMath'); mi.operation = 'MULTIPLY'; L(t_.outputs[0], mi.inputs[0]); mi.inputs[1].default_value = tn; sc2 = N('ShaderNodeVectorMath'); sc2.operation = 'SCALE'; L(mi.outputs[0], sc2.inputs[0]); L(val(f'W{i}'), sc2.inputs['Scale'])
        if acc is None: acc = sc2.outputs[0]
        else: ad = N('ShaderNodeVectorMath'); L(acc, ad.inputs[0]); L(sc2.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    # large soft colour patches so the repeat never shows
    mp = N('ShaderNodeMapping'); mp.name = 'MAPN'; L(ge.outputs['Position'], mp.inputs[0]); nz = N('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value = 7; nz.inputs['Scale'].default_value = .35; L(mp.outputs[0], nz.inputs[0]); rp = N('ShaderNodeMapRange'); rp.inputs[1].default_value = .3; rp.inputs[2].default_value = .7; rp.inputs[3].default_value = .5; rp.inputs[4].default_value = 1.35; L(nz.outputs[0], rp.inputs[0]); s3 = N('ShaderNodeVectorMath'); s3.operation = 'SCALE'; L(acc, s3.inputs[0]); L(rp.outputs[0], s3.inputs['Scale'])
    tc = N('ShaderNodeTexCoord'); vm = N('ShaderNodeVectorMath'); vm.inputs[1].default_value = (0, 0, 1); L(tc.outputs['Object'], vm.inputs[0]); mp2 = N('ShaderNodeMapping'); mp2.inputs['Rotation'].default_value = (1.1, .25, 2.2); L(vm.outputs[0], mp2.inputs[0]); ev = N('ShaderNodeTexEnvironment'); ev.image = img(SS + '2k_earth_daymap.jpg'); L(mp2.outputs[0], ev.inputs[0]); ec = N('ShaderNodeTexEnvironment'); ec.image = img(SS + '2k_earth_clouds.jpg', 'Non-Color'); L(mp2.outputs[0], ec.inputs[0]); m1 = N('ShaderNodeMix'); m1.data_type = 'RGBA'; L(ec.outputs[0], m1.inputs[0]); L(ev.outputs[0], m1.inputs[6]); m1.inputs[7].default_value = (.95, .97, 1, 1); m2 = N('ShaderNodeMix'); m2.data_type = 'RGBA'; L(val('EARTH'), m2.inputs[0]); L(s3.outputs[0], m2.inputs[6]); L(m1.outputs[2], m2.inputs[7]); L(m2.outputs[2], b_.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .12; L(acc, bp.inputs['Height']); L(bp.outputs[0], b_.inputs['Normal'])
    cam_ = N('ShaderNodeCameraData'); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = 45; mr.inputs[2].default_value = 170; L(cam_.outputs['View Distance'], mr.inputs[0]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(mr.outputs[0], mu.inputs[0]); L(val('FADE'), mu.inputs[1]); tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(mu.outputs[0], mx.inputs[0]); L(b_.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], nt.nodes['Material Output'].inputs[0]); G = link('GROUND', me, gm, sc.collection)
    # ---- the marble: clear glass, four glowing ribbons
    A = bpy.data.objects.new('MARBLE', None); sc.collection.objects.link(A); gl_ = bpy.data.materials.new('GLASS'); gl_.use_nodes = True; nt = gl_.node_tree; nt.nodes.clear(); g = nt.nodes.new('ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = 0; g.inputs['IOR'].default_value = 1.45; ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(g.outputs[0], ou.inputs[0]); link('M_glass', mesh(lambda b: bmesh.ops.create_uvsphere(b, u_segments=96, v_segments=64, radius=1)), gl_, sc.collection).parent = A
    for k, col in enumerate(((1, .10, .02), (1, .74, .08), (.02, .35, 1), (1, .04, .34))):
        P = []; F = []; n = 56
        for i in range(n + 1):
            z = -.66 + 1.32 * i / n; r = .50 * math.sqrt(max(0, 1 - (z / .672) ** 2)); a = k * math.pi / 2 + 1.05 * z / .24
            for j in range(5): rr = r * (.34 + .66 * j / 4); a2 = a + .30 * j / 4; P.append((rr * math.cos(a2), rr * math.sin(a2), z))
        for i in range(n):
            for j in range(4): q = i * 5 + j; F.append((q, q + 1, q + 6, q + 5))
        me = bpy.data.meshes.new('rb'); me.from_pydata(P, [], F); me.polygons.foreach_set('use_smooth', [True] * len(F)); link('core', me, mat(f'core{k}', col, .3, emi=.9), sc.collection).parent = A
    for f in FR:
        t = f / FPS; x, y, z, r = pos(t); A.location = (x, y, z); A.scale = (r,) * 3; A.rotation_euler = (.5 * math.sin(2 * math.pi * f / NF), 2 * math.pi * 11 * f / NF, .3)
        for c_ in ('location', 'scale', 'rotation_euler'): A.keyframe_insert(c_, frame=f)
    spk = bpy.data.meshes.new('SPK'); sm = mat('spk', (1, .5, .2), emi=1.); nt = sm.node_tree; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'col'; b = nt.nodes['Principled BSDF']; nt.links.new(at.outputs['Color'], b.inputs['Base Color']); nt.links.new(at.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.6; link('SPK', spk, sm, sc.collection)
    # ---- camera
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('CAM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(58); cd.clip_end = 6000; cam.rotation_mode = 'QUATERNION'; scr = {}; lq = None; w = 2 * math.pi / T
    Z = np.array([pos(f / FPS)[2] for f in FR]); K_ = np.exp(-.5 * (np.arange(-40, 41) / 8.) ** 2); K_ /= K_.sum(); zf = np.convolve(np.r_[[Z[0]] * 40, Z, [Z[-1]] * 40], K_, 'valid'); zm = zf[PRE + 1:-2].mean()
    for i, f in enumerate(FR):
        t = f / FPS; x, y, z, r = pos(t); dz = zf[i] - zm; loc = Vector((-2.35 - .35 * math.sin(w * 2 * t), -1.15 + .45 * math.sin(w * 3 * t), 3.15 + .30 * math.sin(w * 2 * t + 1) + .80 * dz)); tg = Vector((5.2, .95 + .20 * math.sin(w * 2 * t), 1.50 + .95 * dz)); q_ = (tg - loc).to_track_quat('-Z', 'Y')
        if lq and q_.dot(lq) < 0: q_.negate()
        lq = q_; cam.location = loc; cam.rotation_quaternion = q_; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); v = (Matrix.Translation(loc) @ q_.to_matrix().to_4x4()).inverted() @ Vector((x, y, z)); k = .5 / math.tan(cd.angle_y / 2) * 1920; scr[f] = (540 + v.x / -v.z * k, 960 - v.y / -v.z * k, r / -v.z * k)
    cd.dof.use_dof = True; cd.dof.focus_distance = 5.0; cd.dof.aperture_fstop = 5.
    # ---- lights: one warm low sun, a soft fill from behind the camera
    sl = bpy.data.lights.new('SUN', 'SUN'); sl.angle = .03; so = bpy.data.objects.new('SUN', sl); so.rotation_euler = Vector((-.50, -.80, .62)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(so)
    fl = bpy.data.lights.new('FILL', 'AREA'); fl.size = 5; fl.color = (1, .86, .72); fo = bpy.data.objects.new('FILL', fl); fo.location = (-3.5, 3.0, 6.); fo.rotation_euler = (Vector((3, 0, .6)) - fo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(fo); fo.visible_glossy = False
    # ---- sky: real dusk sky that goes over into the Milky Way
    wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True; wd.light_settings.distance = 4.; nt = wd.node_tree; N = nt.nodes.new; L = nt.links.new; bg = nt.nodes['Background']; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.name = 'ROT'; mp.inputs['Rotation'].default_value = (0, 0, 0); L(tc.outputs['Generated'], mp.inputs[0]); e1 = N('ShaderNodeTexEnvironment'); e1.image = img(f'{THM}/eras/tex/qwantani_dusk_2_2k.hdr', 'Linear Rec.709'); L(mp.outputs[0], e1.inputs[0]); mp3 = N('ShaderNodeMapping'); mp3.name = 'ROTS'; mp3.inputs['Rotation'].default_value = (1.05, .0, 1.75); L(tc.outputs['Generated'], mp3.inputs[0]); e2 = N('ShaderNodeTexEnvironment'); e2.image = img(SS + '8k_stars_milky_way.jpg'); L(mp3.outputs[0], e2.inputs[0]); gx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], gx.inputs[0]); rp = N('ShaderNodeValToRGB'); E0 = rp.color_ramp.elements; E0[0].position = .0; E0[0].color = (1.0, .50, .22, 1); E0[1].position = .62; E0[1].color = (.07, .16, .52, 1); e_ = E0.new(.20); e_.color = (.70, .34, .42, 1); L(gx.outputs[2], rp.inputs[0]); tm = N('ShaderNodeVectorMath'); tm.operation = 'MULTIPLY'; L(e1.outputs[0], tm.inputs[0]); L(rp.outputs[0], tm.inputs[1]); s1 = N('ShaderNodeVectorMath'); s1.operation = 'SCALE'; L(tm.outputs[0], s1.inputs[0]); s2 = N('ShaderNodeVectorMath'); s2.operation = 'SCALE'; L(e2.outputs[0], s2.inputs[0]); ad = N('ShaderNodeVectorMath'); L(s1.outputs[0], ad.inputs[0]); L(s2.outputs[0], ad.inputs[1])
    for nm, sk in (('DUSK', s1), ('STARS', s2)): v = N('ShaderNodeValue'); v.name = nm; L(v.outputs[0], sk.inputs['Scale'])
    L(ad.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.
    for o in root.objects:                                              # outside its time every child is really switched off
        if o.parent and 'span' in o.parent:
            a_, b_ = o.parent['span']
            for f, h in ((FR[0] - 2, a_ > FR[0]), (a_ - 1, a_ > FR[0]), (a_, False), (b_ + 1, b_ < FR[-1])): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    for a in bpy.data.actions:
        for ly in a.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path in ('location', 'scale', 'rotation_euler', 'rotation_quaternion') and len(fc.keyframe_points) > 20 and not fc.modifiers:
                            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.use_adaptive_sampling = False; c.use_light_tree = False; c.max_bounces = 6; c.diffuse_bounces = 1; c.use_fast_gi = True; c.fast_gi_method = 'REPLACE'; c.ao_bounces_render = 1; c.glossy_bounces = 2; c.transmission_bounces = 6; c.transparent_max_bounces = 10; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = .25; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .32; sc.render.use_persistent_data = True
    json.dump(dict(T=T, nfr=NF, hits=[(t, i) for i, t in enumerate(HT)], scr=scr, credits=[dict(name=m['name'], user=m['user'], license=m['license'], url=m['url']) for m in used]), open(work + '/plan.json', 'w')); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=work + '/scene.blend', compress=False); print('built', len(bpy.data.objects), 'objects', flush=True)

def star(n=10): q = np.linspace(0, 2 * math.pi, n, endpoint=False); r = np.where(np.arange(n) % 2 == 0, 1., .42); return np.c_[np.sin(q), np.cos(q)] * r[:, None]
def frame(f):
    """everything that is not keyframed: ground pictures, sky, lights, sparks, shooting stars"""
    import bpy; from mathutils import Vector
    t = f / FPS; lm = lam(t); nt = bpy.data.materials['GROUND'].node_tree; K = [-2, 2.5, 7, 11, 14.5, 18, 22]; W = []
    for i, k in enumerate(K):
        a = K[i - 1] if i else -99; b = K[i + 1] if i < len(K) - 1 else 99; c = lm + 1.5; W.append(ss((c - a) / (k - a)) if c < k else 1 - ss((c - k) / (b - k)))
    for i, k in enumerate(K): m = nt.nodes[f'MAP{i}']; s = 2. ** (lm - k) / 7.; m.inputs['Scale'].default_value = (s, s, s); m.inputs['Rotation'].default_value = (0, 0, lm * TH); m.inputs['Location'].default_value = (.37 * i, .61 * i, 0); nt.nodes[f'W{i}'].outputs[0].default_value = W[i] / sum(W)
    s = 2. ** (lm % 3 - 1.5) ; m = nt.nodes['MAPN']; m.inputs['Scale'].default_value = (.5,) * 3; m.inputs['Rotation'].default_value = (0, 0, lm * TH); m.inputs['Location'].default_value = (-lm * 1.2, 0, 0)
    G = bpy.data.objects['GROUND']; rho = min(1200., 607. * 2. ** (20 - lm)); q = ss((lm - 20.7) / 2.6); G.scale = (rho,) * 3; G.location = (-.35 * rho * q, 0, -1.55 * rho * q); G.hide_render = lm > 24.2; nt.nodes['EARTH'].outputs[0].default_value = ss((lm - 18.6) / 1.8); nt.nodes['FADE'].outputs[0].default_value = 1 - ss((lm - 18.) / 1.5)
    sky = ss((lm - 16.5) / 5.); wn = bpy.context.scene.world.node_tree.nodes; wn['DUSK'].outputs[0].default_value = .62 * (1 - sky) ** 1.5; wn['STARS'].outputs[0].default_value = .22 + 5.5 * sky ** 2
    sl = bpy.data.lights['SUN']; sl.energy = 5.6 - 1.5 * sky; sl.color = tuple(a + (b - a) * sky for a, b in zip((1, .56, .28), (1, .95, .88))); bpy.data.lights['FILL'].energy = 420 - 220 * sky
    V_, F_, C_ = [], [], []; cols = ((1, .62, .08), (1, .85, .35), (.2, .65, 1), (1, .25, .45)); cam = bpy.data.objects['CAM']; R = np.array(cam.matrix_world.to_3x3()); up, rt = R[:, 1], R[:, 0]
    for i, h in enumerate(HT):
        a = t - h
        if not 0 <= a < .8: continue
        r = np.random.default_rng(i * 7 + 1); x, y = sp(i, lm); z = top(i, lm); k = 2. ** (i + .5 - lm); big = N_[i][2] > 1
        for j in range(16 if big else 10):
            an = 2 * math.pi * (j + r.random()) / (16 if big else 10); v = r.uniform(2., 3.4); p = np.array([x + math.cos(an) * v * a * k, y + math.sin(an) * v * a * k, z + k * (.1 + r.uniform(1.6, 3.2) * a - 4. * a * a)]); q = star() * r.uniform(.07, .13) * k * min(1, a / .05) * max(0, 1 - (a / .8) ** 3); w = r.uniform(-1, 1) + 4 * a * r.uniform(-1, 1); cs, sn = math.cos(w), math.sin(w); q = q @ np.array([[cs, sn], [-sn, cs]]); n = len(V_); V_ += [tuple(p + rt * u + up * v2) for u, v2 in q]; F_.append(list(range(n, n + len(q)))); C_ += [(*cols[j % 4], 1)] * len(q)
    # shooting stars: one starts on every second hit, two on the long notes
    for i, h in enumerate(HT):
        for s_ in range(2 if N_[i][2] > 1 else (1 if i % 2 == 0 else 0)):
            a = (t - h) / .62
            if not 0 <= a < 1: continue
            r = np.random.default_rng(i * 31 + s_ + 5); lf = r.random() < .6; az = r.uniform(.30, .58) if lf else r.uniform(-.06, .2); el = r.uniform(.30, .40); d = np.array([-.55 if lf else .55, -.30]); ln = .23; e0 = min(1, a / .45); e1 = max(0, (a - .30) / .70); P = [np.array([az, el]) + d * (ln * 2.2) * e for e in (e1 * .9, .2 * e1 + .8 * e0, e0)]; D = 900.
            cv = lambda p: np.array([math.cos(p[0]) * math.cos(p[1]), math.sin(p[0]) * math.cos(p[1]), math.sin(p[1])]) * D
            A, B, H = cv(P[0]), cv(P[1]), cv(P[2]); ax = H - A; L_ = np.linalg.norm(ax) + 1e-6; ax /= L_; side = np.cross(ax, H / D); wd_ = 2.4 * (1 - a ** 4); n = len(V_); V_ += [tuple(A), tuple(H - ax * 4 + side * wd_), tuple(H + ax * 3), tuple(H - ax * 4 - side * wd_)]; F_.append([n, n + 1, n + 2, n + 3]); C_ += [(.05, .12, .3, 1), (1.6, 1.8, 2.2, 1), (2, 2, 2.2, 1), (1.6, 1.8, 2.2, 1)]
    me = bpy.data.objects['SPK'].data; me.clear_geometry(); me.from_pydata(V_ or [(0, 0, -5000)] * 3, [], F_ or [[0, 1, 2]]); a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.array(C_ or [(0, 0, 0, 1)] * 3, np.float32).ravel()); me.update()
def name(f): return f'{f + PRE:04d}.png'
def render(work, secs, frames=None, res=None, spp=None, out='frames'):
    import bpy; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=work + '/scene.blend'); sc = bpy.context.scene; d = f'{work}/{out}'; os.makedirs(d, exist_ok=True); w, h = res or (810, 1440); sc.render.resolution_x, sc.render.resolution_y = w, h; sc.cycles.samples = spp or 7; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; J = [f for f in (frames or range(-PRE, NF)) if out == 'test' or not os.path.exists(f'{d}/{name(f)}')]; n = 0
    for f in J:
        if time.time() - t0 > secs: break
        t1 = time.time(); sc.frame_set(f); frame(f); sc.cycles.seed = f + PRE; sc.render.filepath = f'{d}/tmp_{name(f)}'; bpy.ops.render.render(write_still=True); os.replace(f'{d}/tmp_{name(f)}', f'{d}/{name(f)}'); n += 1; print(f'frame {f} {time.time() - t1:.1f} s, mean {(time.time() - t0) / n:.1f}', flush=True)
    print(f'done {n}, left {len(J) - n}')

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('--work', default='.'); p.add_argument('--assets', default='/home/claude/w/dl'); p.add_argument('--secs', type=float, default=1e9); p.add_argument('--out'); p.add_argument('--meta'); p.add_argument('--frames'); p.add_argument('--res'); p.add_argument('--spp', type=int); p.add_argument('--test', action='store_true'); a = p.parse_args(); W = os.path.abspath(a.work)
    if a.cmd == 'build': build(W, a.assets)
    elif a.cmd == 'render': render(W, a.secs, [int(x) for x in a.frames.split(',')] if a.frames else None, [int(x) for x in a.res.split('x')] if a.res else None, a.spp, 'test' if a.test else 'frames')
    else:
        import doubler_av as V2
        if a.cmd == 'final': sys.exit(0 if V2.final(W, a.out, a.meta) else 1)
        elif a.cmd == 'sound': V2.sound(W)
        elif a.cmd == 'fetch': V2.fetch(a.assets)
        else: import glassrun_av as A; sys.exit(0 if A.check(W, a.out) else 1)
