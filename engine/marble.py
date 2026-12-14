#!/usr/bin/env python3
"""3D marble music machine (Blender/Cycles), in the style of the big "Guess all songs" marble channels.

A glossy striped marble drops through a hanging machine of instruments (chrome cymbals, blue speaker
cones, handpans, black glow pads, xylophone bars). Every hit is the next note of a public-domain song
in its real rhythm; each song gets its own instrument family. Camera follows the marble with shallow
depth of field in front of a blurry bright-windowed hall.

  build : python3 marble.py build  --seed N --variant K --work DIR
  render: python3 marble.py render --work DIR --start A --end B      (chunkable, resumable)
  final : python3 marble.py final  --work DIR --out v.mp4 --meta v.json [--title-idx K]
  all   : python3 marble.py all    --seed N --variant K --work DIR --out v.mp4 --meta v.json
Renders at 640x1138 (Cycles, 8 spp + OpenImageDenoise with albedo/normal, light motion blur, ~12 s/frame on 2 CPU cores)
and upscales to 1080x1920 with a light sharpen. Env MARBLE_RES / MARBLE_SPP / MARBLE_MBLUR / MARBLE_SHUTTER override.
"""
import sys, os, json, math, argparse, subprocess, glob, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FPS = 30; W, H = 1080, 1920; SR = 44100
# render quality (Karthik 14 Dec: 'quality low, not smooth') - sharper render, motion blur, more samples
RW, RH = [int(x) for x in os.environ.get('MARBLE_RES', '640x1138').split('x')]
SPP = int(os.environ.get('MARBLE_SPP', '8'))
MBLUR = os.environ.get('MARBLE_MBLUR', '1') == '1'
RB = 0.22           # marble radius
G = np.array([0, 0, -13.0])
HOLD_S, BACK_S = 1.7, 0.35

# ----------------------------------------------------------------------------- plan (pure python)
def make_plan(seed, variant, songs_override=None, fams_override=None):
    from viral import SONGS
    rng = np.random.default_rng(seed)
    names = list(SONGS)
    k = variant * 3 + variant // 3
    songs = [names[(k + j) % len(names)] for j in range(3)]
    fams_all = ['cymbal', 'speaker', 'handpan', 'pad', 'bar']
    fams = [fams_all[(variant * 2 + j) % 5] for j in range(3)]
    if songs_override: songs = [x for x in songs_override if x in SONGS][:3] or songs
    if fams_override: fams = [x for x in fams_override if x in fams_all][:3] or fams
    notes = []; t = 0.55
    for si, name in enumerate(songs):
        beat, mel = SONGS[name]; tot = 0.0
        for m, b in mel:
            notes.append((t, m, si)); t += b * beat; tot += b * beat
            if tot > 6.6 and b >= 1.0: break
        t += 0.85  # rail ride between songs
    # positions: descending helix with jitter; bigger move for longer gaps
    th = 0.0; z = 0.0; pts = []
    for i, (tn, m, si) in enumerate(notes):
        if i:
            dt = tn - notes[i - 1][0]; trans = notes[i - 1][2] != si
            if trans: th += 1.6; z -= 1.8
            else: th += 0.40 + 0.40 * min(dt, 1.0); z -= 0.30 + 0.55 * min(dt, 1.0)
        r = 2.3 + 0.3 * math.sin(i * 1.7)
        pts.append([r * math.cos(th), r * math.sin(th), z])
    end_t = notes[-1][0]
    return dict(seed=seed, variant=variant, songs=songs, fams=fams, notes=notes, pts=pts, t_end=end_t,
                total=end_t + 0.9 + HOLD_S + BACK_S)

def ball_track(plan):
    """per-frame marble center + flags: ballistic hops between hits; rail rides at song changes,
    at the start and after the end."""
    notes, P = plan['notes'], np.array(plan['pts'])
    nfr = int(plan['total'] * FPS) + 1
    segs = []  # (t0, t1, kind, p0, p1)
    th0 = math.atan2(P[0][1], P[0][0]) - 1.2
    start = np.array([2.0 * math.cos(th0), 2.0 * math.sin(th0), P[0][2] + 1.3])
    segs.append((0.0, notes[0][0], 'rail', start, P[0]))
    for i in range(1, len(notes)):
        kind = 'rail' if notes[i - 1][2] != notes[i][2] else 'hop'
        segs.append((notes[i - 1][0], notes[i][0], kind, P[i - 1], P[i]))
    last = P[-1]; thl = math.atan2(last[1], last[0]) + 1.3
    out = np.array([2.6 * math.cos(thl), 2.6 * math.sin(thl), last[2] - 1.4])
    segs.append((notes[-1][0], plan['total'] + 0.5, 'exit', last, out))
    tr = []
    for f in range(nfr):
        t = f / FPS
        for (t0, t1, kind, p0, p1) in segs:
            if t0 <= t <= t1 + 1e-9: break
        d = max(t1 - t0, 1e-3); s = min(max((t - t0) / d, 0), 1)
        if kind == 'hop':
            v0 = (p1 - p0) / d - 0.5 * G * d
            p = p0 + v0 * (t - t0) + 0.5 * G * (t - t0) ** 2
        else:
            # rail: smooth curve with sag, accelerating like gravity
            e = s * s * (3 - 2 * s) if kind == 'rail' else s * s
            mid = (p0 + p1) / 2 + np.array([0, 0, -0.25])
            p = (1 - e) ** 2 * p0 + 2 * (1 - e) * e * mid + e * e * p1
        tr.append(p)
    return np.array(tr), segs

# ----------------------------------------------------------------------------- blender scene
def build(plan, work):
    import bpy, mathutils
    from mathutils import Vector, Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rng = np.random.default_rng(plan['seed'])
    tr, segs = ball_track(plan)
    nfr = len(tr)

    # ---------- materials
    def P(m):
        nt = m.node_tree; return nt.nodes.get('Principled BSDF')
    def mat(name, col, metal=0.0, rough=0.3, coat=0.0, emis=None, es=0.0):
        m = bpy.data.materials.new(name)
        try: m.use_nodes = True
        except Exception: pass
        b = P(m); b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
        if coat: b.inputs['Coat Weight'].default_value = coat
        if emis is not None:
            b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = es
        return m
    chrome = mat('chrome', (0.92, 0.93, 0.95), 1, 0.07)
    steel = mat('steel', (0.75, 0.77, 0.8), 1, 0.22)
    darkmetal = mat('dark', (0.05, 0.05, 0.06), 0.6, 0.18, coat=1)
    gold = mat('gold', (1.0, 0.78, 0.42), 1, 0.15)
    blue = mat('bluesteel', (0.55, 0.78, 0.92), 1, 0.16)
    # marble: glossy orange with dark tiger stripes
    ball_m = bpy.data.materials.new('ball')
    try: ball_m.use_nodes = True
    except Exception: pass
    nt = ball_m.node_tree; b = P(ball_m)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 1.6
    wv.inputs['Distortion'].default_value = 7.0; wv.inputs['Detail'].default_value = 3
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.42; cr.color_ramp.elements[1].position = 0.5
    cr.color_ramp.elements[0].color = (0.035, 0.01, 0.004, 1); cr.color_ramp.elements[1].color = (1.0, 0.22, 0.02, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12; b.inputs['Coat Weight'].default_value = 1.0
    b.inputs['Subsurface Weight'].default_value = 0.05

    def obj_add(o, m):
        if m: o.data.materials.append(m)
        return o
    def smooth(o):
        for p in o.data.polygons: p.use_smooth = True
        return o

    # ---------- background hall: tall cylinder with big bright windows (blurred by DOF)
    zc = float(np.mean(np.array(plan['pts'])[:, 2]))
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=18, depth=90, location=(0, 0, zc), end_fill_type='NOTHING')
    hall = bpy.context.object
    hm = bpy.data.materials.new('hall')
    try: hm.use_nodes = True
    except Exception: pass
    hnt = hm.node_tree; hb = P(hm); hb.inputs['Base Color'].default_value = (0.30, 0.30, 0.31, 1); hb.inputs['Roughness'].default_value = 0.9
    tc = hnt.nodes.new('ShaderNodeTexCoord'); br = hnt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 0.05; br.inputs['Mortar Size'].default_value = 0.08
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.85, 0.88, 0.95, 1)
    br.inputs['Mortar'].default_value = (0, 0, 0, 1); br.offset = 0.0; br.squash = 1.8; br.squash_frequency = 1
    hnt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    hnt.links.new(br.outputs['Color'], hb.inputs['Emission Color']); hb.inputs['Emission Strength'].default_value = 0.55
    hall.data.materials.append(hm)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, min(p[2] for p in plan['pts']) - 10))
    obj_add(bpy.context.object, mat('floor', (0.30, 0.30, 0.31), 0, 0.6))
    w = bpy.data.worlds.new('w'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.33, 0.35, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.8

    # ---------- marble
    bpy.ops.mesh.primitive_uv_sphere_add(radius=RB, segments=48, ring_count=24)
    ball = smooth(obj_add(bpy.context.object, ball_m)); ball.name = 'marble'
    ball.rotation_mode = 'QUATERNION'

    # ---------- instruments
    def emis_mat(name, col):
        return mat(name, (0.02, 0.02, 0.02), 0.3, 0.2, emis=col, es=0.0)
    flash_mats = []
    hue_cols = [(1, .25, .2), (.25, .5, 1), (1, .8, .15), (.3, .9, .5), (.9, .35, .9), (1, .55, .15)]
    def instrument(fam, loc, normal, i, m):
        objs = []
        root = bpy.data.objects.new(f'inst{i}', None); sc.collection.objects.link(root)
        root.location = loc
        q = Vector((0, 0, 1)).rotation_difference(Vector(normal)); root.rotation_mode = 'QUATERNION'; root.rotation_quaternion = q
        fm = emis_mat(f'flash{i}', {'cymbal': (1, .75, .3), 'speaker': (.5, .8, 1), 'handpan': (.75, .4, 1),
                                    'pad': (1, .85, .3), 'bar': (1, .9, .7)}[fam])
        flash_mats.append(fm)
        def add(o, mt, par=True):
            o.data.materials.append(mt); smooth(o)
            if par: o.parent = root
            return o
        if fam == 'cymbal':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=12, location=(0, 0, -0.05))
            o = bpy.context.object; o.scale = (0.52, 0.52, 0.055); add(o, gold if i % 2 else chrome)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0, 0, -0.01)); o = bpy.context.object; o.scale = (1, 1, 0.5); add(o, chrome)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.012, location=(0, 0, -0.04)); add(bpy.context.object, fm)
        elif fam == 'speaker':
            bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.42, radius2=0.1, depth=0.22, location=(0, 0, -0.13))
            o = bpy.context.object; o.rotation_euler = (math.pi, 0, 0); add(o, blue)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.035, location=(0, 0, -0.03)); add(bpy.context.object, chrome)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(0, 0, -0.2)); o = bpy.context.object; o.scale = (1, 1, 0.6); add(o, chrome)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=0.18, location=(0, 0, -0.32)); add(bpy.context.object, darkmetal)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.01, location=(0, 0, -0.05)); add(bpy.context.object, fm)
        elif fam == 'handpan':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=20, location=(0, 0, -0.14))
            o = bpy.context.object; o.scale = (0.5, 0.5, 0.17); add(o, steel)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(0, 0, -0.005)); o = bpy.context.object; o.scale = (1, 1, 0.35); add(o, chrome)
            for k in range(7):
                a = k / 7 * 2 * math.pi
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08, location=(0.3 * math.cos(a), 0.3 * math.sin(a), -0.045))
                o = bpy.context.object; o.scale = (1, 1, 0.3); add(o, darkmetal)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.47, minor_radius=0.014, location=(0, 0, -0.14)); add(bpy.context.object, fm)
        elif fam == 'pad':
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.04)); o = bpy.context.object; o.scale = (0.7, 0.5, 0.07)
            mod = o.modifiers.new('bev', 'BEVEL'); mod.width = 0.03; mod.segments = 3; add(o, darkmetal)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.005)); o = bpy.context.object; o.scale = (0.56, 0.36, 0.01); add(o, fm)
        else:  # bar
            col = hue_cols[i % len(hue_cols)]
            bm = mat(f'bar{i}', col, 0.85, 0.2, coat=0.6)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.04)); o = bpy.context.object; o.scale = (0.8, 0.2, 0.075)
            mod = o.modifiers.new('bev', 'BEVEL'); mod.width = 0.025; mod.segments = 3; add(o, bm)
            for sx in (-0.28, 0.28):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.1, location=(sx, 0, 0.01)); add(bpy.context.object, chrome)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.0)); o = bpy.context.object; o.scale = (0.6, 0.08, 0.005); add(o, fm)
        # hanging string(s) up to the ceiling + clamp ball
        top = Vector(loc) + Vector((0, 0, 9))
        for off in ((0.0, 0.0),) if fam != 'bar' else ((-0.3, 0), (0.3, 0)):
            base = Vector(loc) + q @ Vector((off[0], off[1], -0.06))
            mid = (base + top) / 2; d = (top - base)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=d.length, location=mid)
            s = bpy.context.object; s.rotation_mode = 'QUATERNION'; s.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
            s.data.materials.append(chrome)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=base + q @ Vector((0, 0, 0.0)) + Vector((0, 0, 0.02)))
            smooth(obj_add(bpy.context.object, chrome))
        return root, fm

    notes, Pts = plan['notes'], np.array(plan['pts'])
    roots = []
    for i, (tn, mnote, si) in enumerate(notes):
        fam = plan['fams'][si]
        # surface tilts toward where the marble goes next
        nxt = Pts[min(i + 1, len(Pts) - 1)] - Pts[i]; hz = np.array([nxt[0], nxt[1], 0.0])
        hn = hz / (np.linalg.norm(hz) + 1e-6)
        nrm = np.array([0, 0, 1.0]) + 0.45 * hn; nrm /= np.linalg.norm(nrm)
        loc = Pts[i] - nrm * RB
        r, fm = instrument(fam, tuple(loc), tuple(nrm), i, mnote)
        r['hit'] = tn; roots.append((r, fm, tn, nrm))

    # ---------- rails (song changes, start, exit): twin chrome tubes with harp rungs + rivets
    def rail(p0, p1, kind, n=60):
        pts = []
        for k in range(n + 1):
            s = k / n; e = s * s * (3 - 2 * s) if kind == 'rail' else s * s
            mid = (p0 + p1) / 2 + np.array([0, 0, -0.25])
            pts.append((1 - s) ** 2 * p0 + 2 * (1 - s) * s * mid + s * s * p1)
        pts = np.array(pts)
        tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
        side = np.cross(tan, [0, 0, 1]); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
        for sgn in (-1, 1):
            cv = bpy.data.curves.new('rail', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.014; cv.bevel_resolution = 4
            sp = cv.splines.new('POLY'); sp.points.add(len(pts) - 1)
            for k, p in enumerate(pts):
                q = p + side[k] * sgn * RB * 0.62 - np.array([0, 0, RB * 0.78])
                sp.points[k].co = (*q, 1)
            o = bpy.data.objects.new('rail', cv); sc.collection.objects.link(o); o.data.materials.append(chrome)
        for k in range(0, n + 1, 3):  # rungs hanging under the track like a harp
            c = pts[k] - np.array([0, 0, RB * 0.78])
            a = c + side[k] * RB * 0.62; b2 = c - side[k] * RB * 0.62
            dlt = Vector(a - b2)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=dlt.length, location=tuple((a + b2) / 2))
            o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dlt)
            o.data.materials.append(chrome)
            if k % 6 == 0:
                for e2 in (a, b2):
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=tuple(e2)); smooth(obj_add(bpy.context.object, chrome))
                bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=4, location=tuple(c + np.array([0, 0, 2.0])))
                bpy.context.object.data.materials.append(chrome)
    for (t0, t1, kind, p0, p1) in segs:
        if kind in ('rail', 'exit'): rail(np.array(p0), np.array(p1), kind)

    # ---------- decorative distant instruments (depth layers, they blur nicely)
    for k in range(14):
        i = int(rng.integers(len(Pts))); base = Pts[i]
        a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(4.5, 7.5)
        loc = (base[0] + rr * math.cos(a), base[1] + rr * math.sin(a), base[2] + rng.uniform(-2, 1.5))
        fam = plan['fams'][notes[i][2]]
        nr = np.array([rng.uniform(-.5, .5), rng.uniform(-.5, .5), 1.0]); nr /= np.linalg.norm(nr)
        instrument(fam, loc, tuple(nr), 1000 + k, 60)

    # ---------- animation: marble
    sc.frame_start = 0; sc.frame_end = nfr - 1; sc.render.fps = FPS
    qrot = mathutils.Quaternion()
    for f in range(nfr):
        p = tr[f]; ball.location = tuple(p); ball.keyframe_insert('location', frame=f)
        if f:
            v = tr[f] - tr[f - 1]; sp = np.linalg.norm(v)
            if sp > 1e-6:
                ax = np.cross([0, 0, 1], v); ax /= np.linalg.norm(ax) + 1e-9
                qrot = mathutils.Quaternion(Vector(ax), sp / RB * 0.9) @ qrot
        ball.rotation_quaternion = qrot; ball.keyframe_insert('rotation_quaternion', frame=f)
    # instruments: wobble + dip + flash
    for (r, fm, tn, nrm) in roots:
        fh = int(round(tn * FPS)); q0 = r.rotation_quaternion.copy(); l0 = Vector(r.location)
        b = P(fm)
        b.inputs['Emission Strength'].default_value = 0.0; b.inputs['Emission Strength'].keyframe_insert('default_value', frame=max(fh - 1, 0))
        for k in range(0, 22):
            f = fh + k; amp = math.exp(-k / 5.0)
            ax = Vector((math.sin(tn * 7), math.cos(tn * 7), 0))
            r.rotation_quaternion = mathutils.Quaternion(ax, 0.16 * amp * math.sin(k * 1.25 + 0.3)) @ q0
            r.location = l0 - Vector(tuple(nrm)) * 0.07 * amp * math.cos(k * 1.1)
            r.keyframe_insert('rotation_quaternion', frame=f); r.keyframe_insert('location', frame=f)
            b.inputs['Emission Strength'].default_value = 14.0 * math.exp(-k / 4.0)
            b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        r.rotation_quaternion = q0; r.location = l0
        r.keyframe_insert('rotation_quaternion', frame=fh - 1); r.keyframe_insert('location', frame=fh - 1)
        r.keyframe_insert('rotation_quaternion', frame=fh + 22); r.keyframe_insert('location', frame=fh + 22)
        b.inputs['Emission Strength'].default_value = 0.6; b.inputs['Emission Strength'].keyframe_insert('default_value', frame=fh + 22)

    # ---------- camera: above/outside the marble, looking down the machine, smoothed both ways
    th = np.unwrap(np.arctan2(tr[:, 1], tr[:, 0]))
    def smooth2(a, k):
        a = a.copy()
        for i in range(1, len(a)): a[i] = a[i - 1] + k * (a[i] - a[i - 1])
        for i in range(len(a) - 2, -1, -1): a[i] = a[i + 1] + k * (a[i] - a[i + 1])
        return a
    ths = smooth2(th, 0.06); tz = smooth2(tr[:, 2], 0.12); tx = smooth2(tr[:, 0], 0.15); ty = smooth2(tr[:, 1], 0.15)
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = 30; cam.data.sensor_width = 36
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 1.2
    bpy.ops.object.light_add(type='AREA'); key = bpy.context.object; key.data.energy = 1800; key.data.size = 6
    key.data.color = (1.0, 0.97, 0.92)
    bpy.ops.object.light_add(type='AREA'); rim = bpy.context.object; rim.data.energy = 900; rim.data.size = 4
    rim.data.color = (0.8, 0.88, 1.0)
    for f in range(nfr):
        tgt = Vector((tx[f], ty[f], tz[f]))
        out = Vector((math.cos(ths[f]), math.sin(ths[f]), 0))
        side = Vector((-math.sin(ths[f]), math.cos(ths[f]), 0))
        cp = tgt + out * 2.1 - side * 1.0 + Vector((0, 0, 2.7))
        look = tgt + Vector((0, 0, -0.55)) - out * 0.2
        cam.location = cp; cam.rotation_euler = (look - cp).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.dof.focus_distance = (Vector(tuple(tr[f])) - cp).length
        cam.data.dof.keyframe_insert('focus_distance', frame=f)
        key.location = tgt + out * 3 + side * 3 + Vector((0, 0, 5)); key.rotation_euler = (tgt - key.location).to_track_quat('-Z', 'Y').to_euler()
        rim.location = tgt - out * 4 + Vector((0, 0, 1)); rim.rotation_euler = (tgt - rim.location).to_track_quat('-Z', 'Y').to_euler()
        for o in (key, rim): o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)

    # ---------- render settings
    r = sc.render
    r.engine = 'CYCLES'; r.resolution_x = RW; r.resolution_y = RH; r.resolution_percentage = 100
    r.use_persistent_data = True; r.use_motion_blur = MBLUR
    if MBLUR:
        r.motion_blur_shutter = float(os.environ.get('MARBLE_SHUTTER', '0.2'))
        try: sc.cycles.motion_blur_position = 'CENTER'
        except Exception: pass
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
    except Exception: pass
    cy.use_denoising = True; cy.max_bounces = 3; cy.glossy_bounces = 2; cy.diffuse_bounces = 1
    cy.transmission_bounces = 0; cy.transparent_max_bounces = 2; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    try:
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    for m in bpy.data.materials:  # emissive surfaces glow but are not sampled as lights (3x faster)
        try: m.cycles.emission_sampling = 'NONE'
        except Exception: pass
    r.image_settings.file_format = 'PNG'
    r.filepath = os.path.join(work, 'frames', '')
    os.makedirs(os.path.join(work, 'frames'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, 'scene.blend'))
    return nfr

def render_frames(work, a, b):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, 'scene.blend'))
    sc = bpy.context.scene
    todo = [f for f in range(a, b + 1) if not os.path.exists(os.path.join(work, 'frames', f'{f:04d}.png'))]
    if not todo: return
    # contiguous runs keep persistent data warm
    sc.frame_start = todo[0]; sc.frame_end = todo[-1]
    sc.render.filepath = os.path.join(work, 'frames', '####')
    sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)

# ----------------------------------------------------------------------------- audio + compositing
def handpan(freq, dur=1.2, amp=0.4):
    n = int(SR * dur); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 2.2) + 0.5 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 3.5)
         + 0.25 * np.sin(2 * np.pi * freq * 3 * t) * np.exp(-t * 6) + 0.15 * np.sin(2 * np.pi * freq * 4.2 * t) * np.exp(-t * 12))
    return amp * s * np.minimum(1, t / 0.003)

def make_audio(plan, total):
    from bounce import inst, mfreq
    def mix(*xs):
        o = np.zeros(max(len(x) for x in xs))
        for x in xs: o[:len(x)] += x
        return o
    out = np.zeros(int(SR * (total + 2)))
    for (tn, m, si) in plan['notes']:
        fam = plan['fams'][si]; f = mfreq(m)
        if fam == 'cymbal': s = inst('bell', f, 1.0, 0.36)
        elif fam == 'speaker': s = mix(inst('mallet', f, 0.8, 0.42), inst('mallet', f / 2, 0.6, 0.14))
        elif fam == 'handpan': s = handpan(f, 1.2, 0.42)
        elif fam == 'pad': s = inst('piano', f, 1.0, 0.45)
        else: s = mix(inst('mallet', f * 2, 0.7, 0.30), inst('bell', f * 2, 0.5, 0.08))
        st = int(tn * SR); out[st:st + len(s)] += s
        n = int(SR * 0.05); tt = np.arange(n) / SR
        out[st:st + n] += 0.12 * np.random.default_rng(st).standard_normal(n) * np.exp(-tt * 90)  # contact tick
    # rail rolling rumble at song changes
    for i in range(1, len(plan['notes'])):
        if plan['notes'][i][2] != plan['notes'][i - 1][2]:
            t0, t1 = plan['notes'][i - 1][0] + 0.1, plan['notes'][i][0]
            n = int((t1 - t0) * SR); tt = np.arange(n) / SR
            wn = np.convolve(np.random.default_rng(i).standard_normal(n), np.ones(60) / 60, mode='same')
            out[int(t0 * SR):int(t0 * SR) + n] += 0.5 * wn * np.sin(np.pi * tt / max(tt[-1], 1e-3))
    return out

def finalize(work, out_path, meta_path, title_idx=None):
    import skia
    from bounce import ease_io, ease_out
    plan = json.load(open(os.path.join(work, 'plan.json')))
    files = sorted(glob.glob(os.path.join(work, 'frames', '*.png')))
    nfr = plan['nfr']; assert len(files) >= nfr, f'only {len(files)}/{nfr} frames rendered'
    n_back = int(BACK_S * FPS); n_main = nfr - n_back; t_hold = plan['t_end'] + 0.9
    TF = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf')
    INTERB = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Black.otf')
    ANTON = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf')
    samp = skia.SamplingOptions(skia.CubicResampler.Mitchell())
    def load(f): return skia.Image.open(files[f])
    first = load(0)
    def floaty(c, s, x, y, size, a):
        f = skia.Font(TF, size); w = f.measureText(s)
        c.drawString(s, x - w / 2 + 3, y + 4, f, skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, int(90 * a)),
                     MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4)))
        c.drawString(s, x - w / 2, y, f, skia.Paint(AntiAlias=True, Color=skia.Color(235, 235, 240, int(215 * a))))
    def outlined(c, s, x, y, tf, size, col, sw=10, maxw=980):
        f = skia.Font(tf, size); w = f.measureText(s)
        if w > maxw: f = skia.Font(tf, size * maxw / w); w = maxw
        c.drawString(s, x - w / 2, y, f, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=sw,
                     StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color(0, 0, 0, 220)))
        c.drawString(s, x - w / 2, y, f, skia.Paint(AntiAlias=True, Color=col))
    total = nfr / FPS
    a = make_audio(plan, total); L = int(SR * total); a = a[:L]
    st = int((n_main / FPS) * SR); n2 = L - st
    if n2 > 10:
        tt = np.arange(n2) / SR
        wn = np.convolve(np.random.default_rng(1).standard_normal(n2), np.ones(40) / 40, mode='same')
        a[st:] += 0.4 * wn * np.sin(np.pi * tt / tt[-1])
    last_m = plan['notes'][-1][1]
    from bounce import inst, mfreq
    ch = sum(inst('bell', mfreq(last_m - 12 + iv), 1.8, 0.16) for iv in (0, 4, 7, 12))
    s0 = int(plan['t_end'] * SR); a[s0:s0 + len(ch)] += ch[:max(0, L - s0)]
    a = np.tanh(a * 1.1) * 0.85; fo = int(0.02 * SR); a[-fo:] *= np.linspace(1, 0, fo)
    wav = out_path + '.wav'
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((a * 32767).astype(np.int16).tobytes())
    tmp = out_path + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-i', wav, '-vf', 'unsharp=5:5:0.45:5:5:0.0', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                          '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    for f in range(nfr):
        c = surf.getCanvas(); t = f / FPS
        img = load(f) if f < len(files) else load(len(files) - 1)
        c.drawImageRect(img, skia.Rect(0, 0, W, H), samp)
        if f >= n_main:  # loop back to the first frame
            u = (f - n_main) / max(n_back - 1, 1); pnt = skia.Paint(); pnt.setAlphaf(ease_io(u))
            c.drawImageRect(first, skia.Rect(0, 0, W, H), samp, pnt)
        # floating handwritten texts (like the big marble channels), drifting slowly
        drift = math.sin(t * 0.6) * 18
        floaty(c, "Guess all songs", W * 0.5, 330 + drift, 96, 1.0)
        floaty(c, "@Ball_simulator", W * 0.3, 1180 - drift, 44, 0.55)
        floaty(c, "like & subscribe", W * 0.72, 1520 + drift, 46, 0.5)
        si = max([n[2] for n in plan['notes'] if n[0] <= t + 0.2] or [0])
        if f < n_main and t < t_hold:
            pill = f"SONG {si + 1} / 3"; fnt = skia.Font(INTERB, 40); w = fnt.measureText(pill)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(W / 2 - w / 2 - 30, 380, W / 2 + w / 2 + 30, 444), 32, 32),
                        skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 215)))
            c.drawString(pill, W / 2 - w / 2, 427, fnt, skia.Paint(AntiAlias=True, Color=skia.Color(20, 20, 26)))
        if t >= t_hold and f < n_main:
            u = (t - t_hold); al = ease_out(min(1, u / 0.15))
            c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color=skia.Color(0, 0, 0, int(140 * al))))
            outlined(c, "ANSWERS", W / 2, 760, ANTON, 120, skia.Color(255, 220, 80), sw=14)
            for k, name in enumerate(plan['songs']):
                vk = (u - 0.12 * k) / 0.2
                if vk <= 0: continue
                s = 1 + 0.25 * math.exp(-vk * 4) if vk < 1 else 1
                c.save(); c.translate(W / 2, 900 + k * 130); c.scale(s, s)
                outlined(c, f"{k + 1}. {name}", 0, 0, INTERB, 66, skia.Color(255, 255, 255), sw=10)
                c.restore()
            outlined(c, "How many did you get?", W / 2, 1340, INTERB, 56, skia.Color(255, 220, 80), sw=8)
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out_path); os.remove(wav)
    titles = ["Guess all 3 songs 🎵 (marble music machine)",
              "Marble music machine 🎵 can you guess all 3 songs?",
              "Only 1% can guess all 3 songs 🎵😳",
              "This marble plays 3 songs 🎵 guess them all",
              "Guess the songs 🎵 (answers at the end)",
              "Satisfying marble machine plays 3 songs 🤯🎵",
              "Can you name all 3 songs? 🎵 marble machine",
              "Marble run but every hit is a note 🎵 guess the songs"]
    if title_idx is None: title_idx = plan['variant']
    title = titles[title_idx % len(titles)] + " #satisfying #simulation #shorts"
    desc = ("A marble drops through a machine of cymbals, speakers, handpans and bars, and every hit plays the next note. "
            "Can you name all 3 songs before the answers? Comment your score! 🎵\n\n"
            "Satisfying music simulations, new one every day. Subscribe for tomorrow's songs!\n\n"
            "#guessthesong #marblemusic #satisfying #simulation #oddlysatisfying #shorts")
    meta = dict(mode='marble', seed=plan['seed'], duration=round(total, 2), title=title[:100], description=desc,
                songs=plan['songs'], instruments=plan['fams'], title_idx=title_idx % len(titles))
    json.dump(meta, open(meta_path, 'w'), ensure_ascii=False, indent=1)
    return meta

# ----------------------------------------------------------------------------- cli
if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'render', 'final', 'all'])
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--variant', type=int, default=0)
    ap.add_argument('--work', required=True); ap.add_argument('--out'); ap.add_argument('--meta')
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=10 ** 6)
    ap.add_argument('--title-idx', type=int, default=None)
    ap.add_argument('--songs', default=None, help='"A|B|C" exact song names (learn.py picks them)')
    ap.add_argument('--fams', default=None, help='"cymbal,speaker,pad"')
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    if a.cmd in ('build', 'all'):
        plan = make_plan(a.seed, a.variant, a.songs.split('|') if a.songs else None, a.fams.split(',') if a.fams else None)
        nfr = int(plan['total'] * FPS) + 1; plan['nfr'] = nfr
        json.dump(plan, open(os.path.join(a.work, 'plan.json'), 'w'), ensure_ascii=False)
        build(plan, a.work); print('built', nfr, 'frames', plan['songs'], plan['fams'])
    if a.cmd in ('render', 'all'):
        plan = json.load(open(os.path.join(a.work, 'plan.json')))
        render_frames(a.work, a.start, min(a.end, plan['nfr'] - 1))
    if a.cmd in ('final', 'all'):
        print(json.dumps(finalize(a.work, a.out, a.meta, a.title_idx), ensure_ascii=False))
