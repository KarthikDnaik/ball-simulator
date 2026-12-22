#!/usr/bin/env python3
"""Ball_simulator - "Guess all songs" marble wall (Satisfy3DVerse style, Karthik's reference of 20 Dec 2026).

Bright off-white wall; colourful speakers, chrome drums, cube speakers and handpans mounted on chrome pegs;
a glass marble with an orange swirl hops down from one to the next and every hit plays the next melody note
(phonk-style cowbell + 808 + sleigh bells arrangement of public-domain melodies). Wavy chrome harp-rails
carry the marble between songs. 3D lettering on the wall ("Guess all songs", the genre word, like & follow,
subscribe, @Ball_simulator) casts soft shadows. The camera follows the marble smoothly; ends on a perfect loop.

  python3 wall.py all  --seed N --work DIR --out v.mp4 --meta v.json [--songs "A|B"] [--fams "speaker,cube"] [--title-idx K]
  python3 wall.py build/render/final ... (render is resumable: --start A --end B)
"""
import sys, os, json, math, argparse, subprocess, glob, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS = 30; W, H = 1080, 1920; SR = 44100
RW, RH = [int(x) for x in os.environ.get('WALL_RES', '720x1280').split('x')]
SPP = int(os.environ.get('WALL_SPP', '12'))
RB = 0.17                       # marble radius
G = np.array([0, 0, -11.0])
BACK_S = 0.5                    # cross-fade back to frame 0 for the loop
FONTS = os.path.join(HERE, 'assets', 'fonts')
FAMS = ['speaker', 'drum', 'cube', 'handpan']
TITLES = [
    "Guess all songs 🎵 #satisfying #marble #shorts",
    "Can you guess the songs? 🎶 (marble music) #satisfying #shorts",
    "Marble plays songs 🎵 guess them all! #asmr #satisfying #shorts",
    "Guess the song 🎄 marble music machine #christmas #satisfying #shorts",
]

# ----------------------------------------------------------------------------- plan
def make_plan(seed, songs=None, fams=None, genre='PHONK', track=None):
    from viral import SONGS
    rng = np.random.default_rng(seed)
    if track: return plan_from_track(seed, fams, track, rng)
    names = list(SONGS)
    if not songs:
        rng.shuffle(names); songs = names[:2]
    songs = [s for s in songs if s in SONGS][:2]
    if not fams:
        fams = list(rng.choice(FAMS, 2, replace=False))
    fams = [f if f in FAMS else FAMS[i % 4] for i, f in enumerate(list(fams)[:2])]
    while len(fams) < 2: fams.append([f for f in FAMS if f not in fams][0])
    notes = []; t = 1.0; beats = []
    for si, name in enumerate(songs):
        beat, mel = SONGS[name]; beat = max(0.22, min(beat, 0.34)); t0 = t
        # play whole musical phrases: stop where a 2-bar phrase ends (cum beats % 8 == 0), longest one that fits in 10 s
        cum = 0.0; stop = None
        for i, (m, b) in enumerate(mel):
            cum += b
            if abs(cum / 8 - round(cum / 8)) < 1e-6 and cum * beat <= 10.0: stop = i
        if stop is None or sum(b for _, b in mel[:stop + 1]) * beat < 4.5:
            stop = len(mel) - 1; cum = 0.0
            for i, (m, b) in enumerate(mel):
                cum += b
                if cum * beat > 6.4 and b >= 1.0: stop = i; break
        for m, b in mel[:stop + 1]:
            notes.append((t, m, si, b * beat)); t += b * beat
        beats.append((t0, t, beat))
        t += 1.1 if si == 0 else 0.0   # rail between the songs
    t_end = notes[-1][0]
    # hit points: zig-zag down the wall
    pts = []; x = -0.6; z = 0.0; dirx = 1
    for i, (tn, m, si, _d) in enumerate(notes):
        if i:
            dt = tn - notes[i - 1][0]; trans = notes[i - 1][2] != si
            if trans:
                x = 0.55 if x < 0 else -0.55; z -= 1.2
            else:
                # Karthik (21 Dec): keep a clear gap between blocks like the reference (never clustered / touching):
                # ~1.5-2 block heights between hits, diagonal steps across the frame
                step = rng.uniform(0.55, 0.85) * dirx
                if abs(x + step) > 0.8: dirx = -dirx; step = -step
                if rng.random() < 0.2: dirx = -dirx
                x += step; z -= 0.78 + 0.45 * min(dt, 0.9)
        pts.append([x, 0.0, z])
    return dict(seed=seed, songs=songs, fams=fams, genre=genre, notes=notes, pts=pts, beats=beats,
                t_end=t_end, total=t_end + 1.6 + BACK_S)

def zigzag(notes, rng):
    pts = []; x = -0.6; z = 0.0; dirx = 1
    for i, (tn, m, si, _d) in enumerate(notes):
        if i:
            dt = tn - notes[i - 1][0]; trans = notes[i - 1][2] != si
            if trans:
                x = 0.55 if x < 0 else -0.55; z -= 1.2
            else:
                # Karthik (21 Dec): keep a clear gap between blocks like the reference (never clustered / touching):
                # ~1.5-2 block heights between hits, diagonal steps across the frame
                step = rng.uniform(0.55, 0.85) * dirx
                if abs(x + step) > 0.8: dirx = -dirx; step = -step
                if rng.random() < 0.2: dirx = -dirx
                x += step; z -= 0.78 + 0.45 * min(dt, 0.9)
        pts.append([x, 0.0, z])
    return pts

def plan_from_track(seed, fams, info, rng):
    """Karthik (21 Dec): real popular songs (NCS, free for YouTube with credit). The marble lands on the track's beats.
    Two sections like the reference: halfway it rides a rail for ~1.1 s (music keeps playing), then a new instrument set."""
    if not fams: fams = list(rng.choice(FAMS, 2, replace=False))
    fams = [f if f in FAMS else FAMS[i % 4] for i, f in enumerate(list(fams)[:2])]
    while len(fams) < 2: fams.append([f for f in FAMS if f not in fams][0])
    h = info['hits']; mid = h[-1] / 2
    k = min(range(len(h)), key=lambda i: abs(h[i] - mid))
    notes = []
    for i, t in enumerate(h):
        if i <= k: si = 0
        elif t - h[k] < 1.1: continue
        else: si = 1
        notes.append([1.0 + t, 60, si, 0.0])
    for i in range(len(notes)): notes[i][3] = (notes[i + 1][0] - notes[i][0]) if i + 1 < len(notes) else 0.5
    notes = [tuple(n) for n in notes]
    beats = [(notes[0][0], notes[k][0] + 0.3, 0.5), (notes[k + 1][0], notes[-1][0] + 0.5, 0.5)]
    t_end = notes[-1][0]
    tr = info['track']
    return dict(seed=seed, songs=[tr['title']], fams=fams, genre=info['genre_word'], notes=notes, pts=zigzag(notes, rng),
                beats=beats, t_end=t_end, total=t_end + 1.6 + BACK_S,
                audio=dict(path=info['audio'], seg_start=info['seg_start']), credit=info['credit'],
                track=dict(title=tr['title'], artist=tr['artist'], path=tr['path']))

def track(plan):
    notes, P = plan['notes'], np.array(plan['pts'])
    nfr = int(plan['total'] * FPS) + 1
    start = P[0] + np.array([-1.2, 0, 1.3])
    segs = [(0.0, notes[0][0], 'rail', start, P[0])]
    for i in range(1, len(notes)):
        kind = 'rail' if notes[i - 1][2] != notes[i][2] else 'hop'
        segs.append((notes[i - 1][0], notes[i][0], kind, P[i - 1], P[i]))
    last = P[-1]; out = last + np.array([1.6 if last[0] < 0.3 else -1.6, 0, -1.9])
    segs.append((notes[-1][0], plan['total'] + 0.6, 'exit', last, out))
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
            e = s * s * (3 - 2 * s) if kind == 'rail' else s * s
            p = rail_point(p0, p1, e)
        tr.append(p)
    return np.array(tr), segs

def rail_point(p0, p1, s):
    """wavy rail: straight line plus a sine wave, sagging a little"""
    p = (1 - s) * p0 + s * p1
    L = np.linalg.norm(p1 - p0)
    return p + np.array([0, 0, 0.22 * math.sin(s * math.pi * 2.0) * min(1, L / 2) - 0.12 * math.sin(s * math.pi)])

# ----------------------------------------------------------------------------- scene
THEMES = json.load(open(os.path.join(HERE, 'themes.json')))
def theme_dir(name): return os.path.join(HERE, 'assets', 'themes', name)
def choose_theme(track, seed, avoid=()):
    """Karthik (21 Dec, 2nd reference = BK3D Game-of-Thrones wall): every video gets its OWN themed wall that fits the song
    (real Sketchfab props, public-domain paintings in frames, palette, particles). Song words/moods decide; no repeats."""
    t = ((track or {}).get('title', '') + ' ' + ' '.join((track or {}).get('moods', []) or [])).lower()
    rules = [('royal', ('royal', 'king', 'queen', 'crown', 'empire')), ('horror', ('devil', 'mortal', 'cradle', 'demon', 'blank', 'invisible', 'dark', 'ghost')),
             ('space', ('sky', 'ark', 'star', 'space', 'shine', 'light', 'dream', 'heaven', 'moon', 'cloud')),
             ('samurai', ('fear', 'invinc', 'hero', 'warrior', 'fight', 'blade', 'control')), ('ocean', ('on & on', 'savannah', 'ocean', 'sea', 'wave', 'where we')),
             ('dragon', ('dragon', 'fire', 'burn', 'legend', 'myth', 'why we lose')), ('egypt', ('egypt', 'desert', 'gold', 'nekozilla')),
             ('jungle', ('feel good', 'jungle', 'wild', 'tropic', 'summer'))]
    ok = [n for n in THEMES if os.path.exists(os.path.join(theme_dir(n), 'credits.json'))] or list(THEMES)
    for name, keys in rules:
        if name in ok and name not in avoid and any(k in t for k in keys): return name
    pool = [n for n in ok if n not in avoid] or ok
    return pool[seed % len(pool)]

def build(plan, work):
    import bpy, mathutils
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rng = np.random.default_rng(plan['seed'])
    tr, segs = track(plan); nfr = len(tr)
    WALLY = 0.42

    def mat(name, col, metal=0.0, rough=0.35, coat=0.0, emis=None, es=0.0, trans=0.0, ior=1.45):
        m = bpy.data.materials.new(name)
        try: m.use_nodes = True
        except Exception: pass
        b = m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        if coat: b.inputs['Coat Weight'].default_value = coat
        if trans: b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
        if emis is not None:
            b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = es
        return m
    def smooth(o):
        if hasattr(o.data, 'polygons'):
            for p in o.data.polygons: p.use_smooth = True
        return o
    def put(o, m, parent=None):
        if m is not None: o.data.materials.append(m)
        smooth(o)
        if parent: o.parent = parent
        return o
    chrome = mat('chrome', (0.93, 0.93, 0.95), 1, 0.06)
    railm = mat('railsteel', (0.42, 0.43, 0.45), 1, 0.18)
    brushed = mat('brushed', (0.8, 0.8, 0.82), 1, 0.28)
    brass = mat('brass', (0.95, 0.72, 0.35), 1, 0.2)
    white = mat('white', (0.95, 0.95, 0.95), 0, 0.45)
    black = mat('black', (0.02, 0.02, 0.02), 0.2, 0.3, coat=0.5)
    TH = THEMES.get(plan.get('theme') or '', None)
    dark_wall = bool(TH) and sum(TH['wall']) < 1.2
    letters = mat('letters', (0.9, 0.88, 0.8) if dark_wall else (0.06, 0.06, 0.065), 0.25, 0.35, coat=0.4)
    pal = {'orange': (1.0, 0.33, 0.05), 'blue': (0.05, 0.55, 0.95), 'green': (0.25, 0.85, 0.35),
           'pink': (1.0, 0.12, 0.55), 'lime': (0.35, 0.95, 0.2), 'tang': (1.0, 0.42, 0.05)}
    if TH:
        A, B = [tuple(c) for c in TH['blocks']]; mixc = tuple((a + b) / 2 for a, b in zip(A, B))
        pal = {'orange': A, 'blue': B, 'green': A, 'pink': B, 'lime': A, 'tang': mixc}
    plastic = {k: mat('pl_' + k, c, 0, 0.32, coat=0.6) for k, c in pal.items()}

    # ---------- wall + world + light
    zmin, zmax = min(p[2] for p in plan['pts']) - 8, max(p[2] for p in plan['pts']) + 6
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, WALLY, (zmin + zmax) / 2), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.object; wall.scale = (40, zmax - zmin + 10, 1)
    put(wall, mat('wall', tuple(TH['wall']) if TH else (0.9, 0.9, 0.89), 0, 0.9))
    w = bpy.data.worlds.new('w'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.93, 0.95, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.42
    hdr = os.path.join(HERE, 'assets', 'hdri', 'studio_small_09_1k.hdr')   # Poly Haven, CC0: real studio reflections for chrome/brass
    if os.path.exists(hdr):
        nt = w.node_tree; bg = nt.nodes['Background']; out = nt.nodes['World Output']
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
        bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.inputs[1].default_value = 0.55
        nt.links.new(env.outputs['Color'], bg2.inputs['Color'])
        lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(lp.outputs['Is Glossy Ray'], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(bg2.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
    sun.data.energy = 4.6; sun.data.angle = math.radians(6); sun.data.color = (1.0, 0.98, 0.95)
    sun.rotation_euler = (math.radians(-50), math.radians(-40), 0)   # from upper-left-front -> shadows down-right on the wall

    # ---------- marble: clear glass shell with an orange swirl core
    bpy.ops.mesh.primitive_uv_sphere_add(radius=RB, segments=48, ring_count=24)
    core_m = mat('swirl', (1, 0.3, 0.05), 0, 0.08, coat=1.0)
    nt = core_m.node_tree; b = nt.nodes.get('Principled BSDF')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 2.5
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position = 0.42; cr.color_ramp.elements[0].color = (0.75, 0.03, 0.01, 1)
    cr.color_ramp.elements[1].position = 0.52; cr.color_ramp.elements[1].color = (1.0, 0.42, 0.06, 1)
    if TH:
        cc = TH['core']; cr.color_ramp.elements[1].color = (cc[0], cc[1], cc[2], 1)
        cr.color_ramp.elements[0].color = (cc[0] * 0.45, cc[1] * 0.45, cc[2] * 0.45, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    ball = put(bpy.context.object, core_m); ball.name = 'marble'; ball.rotation_mode = 'QUATERNION'

    # ---------- instruments (face the camera, marble lands on the top edge)
    flashes = []
    cols_sp = ['orange', 'blue', 'green']; cols_cu = ['pink', 'lime', 'tang']
    def peg(root, side, length=0.42, hook_m=None):
        """chrome arm from the back of the instrument to the wall, plus a ball rivet on the wall"""
        a = Vector((0.16 * side, 0.12, 0.05)); bw = Vector((0.32 * side, WALLY - 0.01, 0.12))
        d = bw - a
        bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=d.length, location=(a + bw) / 2)
        o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
        put(o, hook_m or chrome, root)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=bw); put(bpy.context.object, chrome, root)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, location=(0.2 * side, -0.02, 0.36)); put(bpy.context.object, chrome, root)
    def instrument(fam, loc, i, deco=False):
        root = bpy.data.objects.new(f'inst{i}', None); sc.collection.objects.link(root)
        root.location = loc; root.rotation_mode = 'XYZ'
        fm = mat(f'flash{i}', (0.9, 0.9, 0.9), 0, 0.4, emis=(1, 1, 1), es=0.0)
        side = 1 if (i % 2) else -1
        if fam == 'speaker':
            col = plastic[cols_sp[i % 3]]
            bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.27, depth=0.2, rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.05; bv.segments = 4; put(o, col, root)
            for k in range(4):   # lugs
                a = k * math.pi / 2 + math.pi / 4
                bpy.ops.mesh.primitive_cube_add(size=0.11, location=(0.27 * math.cos(a), 0, 0.27 * math.sin(a)))
                o = bpy.context.object; o.rotation_euler = (0, -a, 0); bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.02; bv.segments = 2
                put(o, col, root)
            bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.2, radius2=0.06, depth=0.08, location=(0, -0.08, 0), rotation=(-math.pi / 2, 0, 0))
            put(bpy.context.object, fm, root)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.018, location=(0, -0.1, 0), rotation=(math.pi / 2, 0, 0))
            put(bpy.context.object, white, root)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0, -0.11, 0)); put(bpy.context.object, chrome, root)
            # T-pin on top (the marble's contact point)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.12, location=(0, 0, 0.31)); put(bpy.context.object, chrome, root)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.16, location=(0, 0, 0.37), rotation=(0, math.pi / 2, 0)); put(bpy.context.object, chrome, root)
            top = 0.39
        elif fam == 'drum':
            bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.24, depth=0.3, rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.03; bv.segments = 3; put(o, brushed, root)
            # reference look: chrome body, recessed chrome cone face, brass hub, thin ring that lights up on a hit
            bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.075, radius2=0.215, depth=0.1, location=(0, -0.11, 0), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; o.modifiers.new('s', 'SOLIDIFY').thickness = 0.01; put(o, chrome, root)
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.07, depth=0.12, location=(0, -0.15, 0), rotation=(math.pi / 2, 0, 0))
            o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.015; bv.segments = 3; put(o, brass, root)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.225, minor_radius=0.018, location=(0, -0.155, 0), rotation=(math.pi / 2, 0, 0))
            put(bpy.context.object, fm, root)
            top = 0.24
        elif fam == 'cube':
            col = plastic[cols_cu[i % 3]]
            bpy.ops.mesh.primitive_cube_add(size=0.44)
            o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.04; bv.segments = 3; put(o, col, root)
            bpy.ops.mesh.primitive_plane_add(size=0.34, location=(0, -0.225, 0), rotation=(math.pi / 2, 0, 0)); put(bpy.context.object, fm, root)
            for k in range(-3, 4):   # grille bars
                bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.34, location=(k * 0.05, -0.232, 0)); put(bpy.context.object, black, root)
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.08, depth=0.03, location=(0, -0.24, 0), rotation=(math.pi / 2, 0, 0))
            put(bpy.context.object, brushed, root)
            top = 0.22
        else:  # handpan: silver dome FACING the camera (front view), centre note lights up, 6 dark tone fields
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24)
            o = bpy.context.object; o.scale = (0.28, 0.11, 0.28); o.location = (0, -0.02, 0); put(o, brushed, root)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(0, -0.115, 0)); o = bpy.context.object; o.scale = (1, 0.45, 1)
            put(o, fm, root)
            for k in range(6):
                a = k / 6 * 2 * math.pi
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0.17 * math.cos(a), -0.1, 0.17 * math.sin(a)))
                o = bpy.context.object; o.scale = (1, 0.35, 1); put(o, black, root)
            top = 0.28
        peg(root, side, hook_m=black if fam == 'handpan' else chrome)
        if deco:
            root.scale = (0.8, 0.8, 0.8)
        return root, fm, top

    notes, Pts = plan['notes'], np.array(plan['pts'])
    occupied = [(p[0], p[2], RB + 0.05) for p in Pts]   # (x, z, radius): marble positions; instruments added below
    hits = []
    for i, (tn, mnote, si, *_r) in enumerate(notes):
        fam = plan['fams'][si]
        probe = instrument(fam, (0, 0, 0), i)
        root, fm, top = probe
        p = Pts[i]; root.location = (p[0], 0.0, p[2] - RB - top)
        root.rotation_euler = (0, rng.uniform(-0.12, 0.12), 0)
        occupied.append((p[0], p[2] - RB - top, 0.4))
        hits.append((root, fm, tn))
    # decorative instruments of the same song's family, away from the marble's path (fill the frame like the reference)
    di = 1000
    # keep empty patches of wall for the lettering all the way down (beside the marble path, opposite side)
    reserved = []; zr_ = Pts[0][2] - 2.6
    while zr_ > Pts[-1][2] - 0.5:
        nb = [p[0] for p in Pts if abs(p[2] - zr_) < 0.4] or [Pts[int(np.argmin([abs(p[2] - zr_) for p in Pts]))][0]]
        xr_ = 1.0 if min(abs(1.0 - x_) for x_ in nb) > min(abs(-1.0 - x_) for x_ in nb) else -1.0
        reserved.append((xr_, zr_, 0.85, 0.42)); zr_ -= rng.uniform(1.15, 1.5)
    def in_reserved(x, z, m=0.0):
        return any(abs(x - a) < w + m and abs(z - b) < h + m for (a, b, w, h) in reserved)
    for si in range(2):
        idx = [i for i, n in enumerate(notes) if n[2] == si]
        zs = [Pts[i][2] for i in idx]
        for k in range(14):
            z = rng.uniform(min(zs) - 0.4, max(zs) + 0.4); x = rng.uniform(-1.25, 1.25)
            near = min(np.hypot(Pts[i][0] - x, Pts[i][2] - z) for i in idx)
            if near < 0.72 or in_reserved(x, z, 0.3) or any(np.hypot(ox - x, oz - z) < 0.62 for ox, oz, _r in occupied): continue
            root, fm, top = instrument(plan['fams'][si], (x, 0.05, z), di, deco=True); di += 1
            occupied.append((x, z, 0.38))
            root.rotation_euler = (0, rng.uniform(-0.3, 0.3), 0)

    # ---------- wavy harp rails (song change, start and exit) + decorative rails
    def harp_rail(p0, p1, n=70, deco=False):
        pts = np.array([rail_point(np.array(p0), np.array(p1), k / n) for k in range(n + 1)])
        for q in pts[::6]: occupied.append((q[0], q[2] - 0.1, 0.25))
        under = pts - np.array([0, 0, RB * 0.92])
        for dy in (-0.07, 0.07):
            cv = bpy.data.curves.new('rail', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.02; cv.bevel_resolution = 4
            sp = cv.splines.new('POLY'); sp.points.add(len(under) - 1)
            for k, q in enumerate(under): sp.points[k].co = (q[0], q[1] + dy, q[2], 1)
            o = bpy.data.objects.new('rail', cv); sc.collection.objects.link(o); o.data.materials.append(railm)
        for k in range(2, n - 1, 5):   # hanging U loops under the rail
            c = under[k]
            cv = bpy.data.curves.new('loop', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.011; cv.bevel_resolution = 3
            sp = cv.splines.new('POLY'); m = 12; sp.points.add(m)
            for j in range(m + 1):
                a = math.pi * j / m
                sp.points[j].co = (c[0], c[1] - 0.07 * math.cos(a), c[2] - 0.16 * math.sin(a), 1)
            o = bpy.data.objects.new('loop', cv); sc.collection.objects.link(o); o.data.materials.append(railm)
            if k % 10 == 2:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(c[0], c[1] + 0.07, c[2] + 0.02)); put(bpy.context.object, chrome)
                bpy.ops.mesh.primitive_cylinder_add(radius=0.01, depth=WALLY, location=(c[0], WALLY / 2 + 0.04, c[2]), rotation=(math.pi / 2, 0, 0))
                put(bpy.context.object, chrome)
    for (t0, t1, kind, p0, p1) in segs:
        if kind in ('rail', 'exit'): harp_rail(p0, p1)
    for k in range(4):
        z = rng.uniform(Pts[-1][2] - 1, Pts[0][2] + 1); x = rng.uniform(-1.4, 0.0)
        near = min(np.hypot(p[0] - x - 0.8, p[2] - z) for p in Pts)
        if near > 1.0 and not any(in_reserved(x + u * 1.7, z, 0.3) for u in (0, 0.5, 1)): harp_rail(np.array([x, 0.08, z]), np.array([x + 1.3, 0.08, z + rng.uniform(-0.3, 0.3)]), deco=True)

    # ---------- 3D lettering on the wall
    def text3d(s, x, z, size, font, rot=0.0):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = s
        cu.font = bpy.data.fonts.load(os.path.join(FONTS, font)); cu.size = size; cu.extrude = 0.03 if 'Kalam' in font else 0.045
        cu.bevel_depth = 0.0 if 'Kalam' in font else 0.005; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        o = bpy.data.objects.new('txt', cu); sc.collection.objects.link(o)
        o.location = (x, WALLY - 0.06, z); o.rotation_euler = (math.pi / 2, rot, 0); o.data.materials.append(letters)
        return o
    def free(x, z, halfw, halfh):
        return min((max(abs(x - ox) - halfw, 0) ** 2 + max(abs(z - oz) - halfh, 0) ** 2) ** 0.5 - r for (ox, oz, r) in occupied)
    def place(s_, font, size, z_pref, zr=0.8, rot=0.0, need=0.12):
        lines = s_.split('\n'); halfw = max(len(l) for l in lines) * size * 0.31; halfh = len(lines) * size * 0.6
        best = None
        for zz in np.linspace(z_pref + zr, z_pref - zr, 9):
            for xx in np.linspace(-1.2 + halfw * 0.5, 1.2 - halfw * 0.5, 13):
                c = free(xx, zz, halfw, halfh) - 0.02 * abs(zz - z_pref)
                if best is None or c > best[0]: best = (c, xx, zz)
        if best[0] < need: return False
        text3d(s_, best[1], best[2], size, font, rot); occupied.append((best[1], best[2], max(halfw, halfh) * 1.15))
        return True
    p0 = Pts[0]
    place("Guess\nthe\nsong" if plan.get("audio") else "Guess\nall\nsongs", 'Kalam-Regular.ttf', 0.6, p0[2] + 2.0, 0.5, -0.05, need=-1)
    place(plan['genre'], 'ComicRelief-Bold.ttf', 0.62, p0[2] - 0.9, 1.4, 0.04, need=-0.05)
    place("@Ball_simulator", 'ComicRelief-Bold.ttf', 0.26, p0[2] - 1.6, 0.7, 0.05)
    words = [("Like &\nFollow", 'Kalam-Regular.ttf', 0.42), ("subscribe", 'Kalam-Regular.ttf', 0.42), ("@Ball_simulator", 'ComicRelief-Bold.ttf', 0.3),
             (plan['genre'], 'ComicRelief-Bold.ttf', 0.5), ("Guess\nthe song", 'Kalam-Regular.ttf', 0.4), ("subscribe", 'Kalam-Regular.ttf', 0.42)]
    # ---------- themed decor: real Sketchfab props + public-domain paintings in black frames
    cred = json.load(open(os.path.join(theme_dir(plan['theme']), 'credits.json'))) if TH and os.path.exists(os.path.join(theme_dir(plan['theme']), 'credits.json')) else {'models': [], 'paintings': []}
    paints = list(cred['paintings']); rng.shuffle(paints); models = list(cred['models']); rng.shuffle(models)
    used_credit = {'models': [], 'paintings': []}
    frame_m = mat('frame', (0.015, 0.015, 0.015), 0.1, 0.35, coat=0.3)
    def fit_painting(pi, x, z, wmax, hmax):
        """largest frame (down to 55 %) that does not touch any block, rail, text or prop"""
        asp = paints[pi % len(paints)].get('aspect', 1.33)
        for sc_ in (1.0, 0.85, 0.7, 0.55):
            w_ = min(wmax, hmax * asp) * sc_; h_ = w_ / asp
            if free(x, z, w_ / 2 + 0.05, h_ / 2 + 0.05) > 0.06: return sc_
        return None
    def painting(pi, x, z, wmax, hmax):
        P_ = paints[pi % len(paints)]; asp = P_.get('aspect', 1.33)
        w_ = min(wmax, hmax * asp); h_ = w_ / asp
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, WALLY - 0.03, z)); fr = bpy.context.object
        fr.scale = (w_ + 0.09, 0.05, h_ + 0.09); bv = fr.modifiers.new('b', 'BEVEL'); bv.width = 0.01; bv.segments = 2; put(fr, frame_m)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, WALLY - 0.058, z), rotation=(math.pi / 2, 0, 0)); pl = bpy.context.object
        pl.scale = (w_, h_, 1)
        im = bpy.data.materials.new('img'); im.use_nodes = True; tnt = im.node_tree; bsdf = tnt.nodes.get('Principled BSDF')
        tx = tnt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(theme_dir(plan['theme']), P_['file']))
        tnt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.55
        pl.data.materials.append(im)
        if P_ not in used_credit['paintings']: used_credit['paintings'].append(P_)
        return w_ / 2, h_ / 2
    def prop(mi, x, z, size):
        M_ = models[mi % len(models)]
        before = set(bpy.data.objects)
        try: bpy.ops.import_scene.gltf(filepath=os.path.join(theme_dir(plan['theme']), M_['file']))
        except Exception as e: print('prop import failed', M_['file'], e, file=sys.stderr); return None
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o, do_unlink=True)
        new = [o for o in new if o.name in bpy.data.objects]
        for o in new:
            o.animation_data_clear()
        bpy.context.view_layer.update()
        pts_ = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
        if not pts_: return None
        lo = Vector((min(p.x for p in pts_), min(p.y for p in pts_), min(p.z for p in pts_)))
        hi = Vector((max(p.x for p in pts_), max(p.y for p in pts_), max(p.z for p in pts_)))
        dim = hi - lo; k = size / max(dim.x, dim.z, 1e-6)
        k = min(k, 0.9 / max(dim.y, 1e-6))          # never sticks out more than 0.9 from the wall
        root_ = bpy.data.objects.new('prop', None); sc.collection.objects.link(root_)
        ctr = (lo + hi) / 2
        for o in new:
            if o.parent is None:
                mw = o.matrix_world.copy(); o.parent = root_; o.matrix_world = mw
        root_.scale = (k, k, k)
        root_.location = (x - ctr.x * k, WALLY - 0.02 - hi.y * k, z - ctr.z * k)
        if M_ not in used_credit['models']: used_credit['models'].append(M_)
        return dim.x * k / 2, dim.z * k / 2
    kinds = []
    for j in range(len(reserved)):
        kinds.append(['prop', 'paint', 'text', 'paint', 'prop', 'paint', 'text'][j % 7] if TH else 'text')
    pi_ = 0; mi_ = 0; wi = 0
    for (xr_, zr_, w_, h_), kd in zip(reserved, kinds):
        if kd == 'paint' and paints:
            f_ = fit_painting(pi_, xr_, zr_, 1.2, 0.8)
            if f_ is None: kd = 'text'
            else:
                hw, hh = painting(pi_, xr_, zr_, 1.2 * f_, 0.8 * f_); pi_ += 1; occupied.append((xr_, zr_, max(hw, hh))); continue
        if kd == 'prop' and models:
            psz = next((z_ for z_ in (1.45, 1.2, 0.95, 0.75) if free(xr_ * 0.8, zr_, z_ / 2 + 0.04, z_ / 2 + 0.04) > 0.05), None)
            if psz is None: kd = 'text'
            else:
                r_ = prop(mi_, xr_ * 0.8, zr_, psz); mi_ += 1
                if r_: occupied.append((xr_ * 0.8, zr_, max(r_))); continue
        sw, f, sz = words[wi % len(words)]
        if kd == 'skip': continue
        lines = sw.split('\n'); sz = min(sz, w_ / (max(len(l) for l in lines) * 0.25), h_ * 2 / (len(lines) * 1.1))
        hw = max(len(l) for l in lines) * sz * 0.25; hh = len(lines) * sz * 0.6
        if free(xr_, zr_, hw, hh) < 0.02: continue
        text3d(sw, xr_, zr_, sz, f, rng.uniform(-0.06, 0.06)); occupied.append((xr_, zr_, max(hw, hh))); wi += 1

    if TH and models:   # hero props: at least one every ~3.5 units of wall, as big as the free space allows
        last = 1e9; zz = Pts[0][2] + 0.5
        while zz > Pts[-1][2] - 0.5:
            if last - zz > 3.2:
                best = None
                for xx in (-1.25, -1.0, 1.0, 1.25):
                    psz = next((z_ for z_ in (1.4, 1.15, 0.95) if free(xx, zz, z_ / 2 + 0.03, z_ / 2 + 0.03) > 0.04), None)
                    if psz and (best is None or psz > best[0]): best = (psz, xx)
                if best:
                    r_ = prop(mi_, best[1], zz, best[0]); mi_ += 1
                    if r_: occupied.append((best[1], zz, max(r_))); last = zz
            zz -= 0.4
    if TH and paints:
        zz = Pts[0][2] + 1.5
        while zz > Pts[-1][2] - 1.0:
            for xx in (-1.45, 1.45):
                f_ = fit_painting(pi_, xx, zz, 0.95, 0.66)
                if f_ is not None and rng.random() < 0.7:
                    hw, hh = painting(pi_, xx, zz, 0.95 * f_, 0.66 * f_); pi_ += 1; occupied.append((xx, zz, max(hw, hh)))
            zz -= 0.9

    # ---------- animation: marble roll + instrument wobble/flash
    sc.frame_start = 0; sc.frame_end = nfr - 1; sc.render.fps = FPS
    q = mathutils.Quaternion()
    for f in range(nfr):
        p = tr[f]; ball.location = tuple(p); ball.keyframe_insert('location', frame=f)
        if f:
            v = tr[f] - tr[f - 1]; spd = np.linalg.norm(v)
            if spd > 1e-6:
                ax = np.cross([0, -1, 0], v); ax /= np.linalg.norm(ax) + 1e-9
                q = mathutils.Quaternion(Vector(ax), spd / RB) @ q
        ball.rotation_quaternion = q; ball.keyframe_insert('rotation_quaternion', frame=f)
    for (root, fm, tn) in hits:
        fh = int(round(tn * FPS)); r0 = root.rotation_euler.copy(); l0 = root.location.copy()
        bs = fm.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
        bs.default_value = 0.0; bs.keyframe_insert('default_value', frame=max(fh - 1, 0))
        root.keyframe_insert('rotation_euler', frame=max(fh - 1, 0)); root.keyframe_insert('location', frame=max(fh - 1, 0))
        for k in range(0, 18):
            f = fh + k; amp = math.exp(-k / 4.0)
            root.rotation_euler = (r0[0] + 0.10 * amp * math.sin(k * 1.4), r0[1] + 0.06 * amp * math.sin(k * 1.1 + 1), r0[2])
            root.location = (l0[0], l0[1], l0[2] - 0.045 * amp * math.cos(k * 1.2))
            root.keyframe_insert('rotation_euler', frame=f); root.keyframe_insert('location', frame=f)
            bs.default_value = 6.0 * math.exp(-k / 3.0); bs.keyframe_insert('default_value', frame=f)
        root.rotation_euler = r0; root.location = l0
        root.keyframe_insert('rotation_euler', frame=fh + 18); root.keyframe_insert('location', frame=fh + 18)
        bs.default_value = 0.0; bs.keyframe_insert('default_value', frame=fh + 18)

    # ---------- camera: slightly from the upper left, follows the marble with a smooth (2-way) lag
    def sm(a, k):
        a = a.copy()
        for i in range(1, len(a)): a[i] = a[i - 1] + k * (a[i] - a[i - 1])
        for i in range(len(a) - 2, -1, -1): a[i] = a[i + 1] + k * (a[i] - a[i + 1])
        return a
    cz = sm(tr[:, 2], 0.07); cx = sm(tr[:, 0], 0.04) * 0.15   # front camera: stay near the wall's centre so lettering on both sides fits
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = 46; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
    for f in range(nfr):
        tgt = Vector((cx[f], 0.1, cz[f] - 0.35))
        cp = tgt + Vector((0.0, -9.2, 0.35))   # Karthik (21 Dec): straight FRONT view, never sideways
        cam.location = cp; cam.rotation_euler = (tgt - cp).to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    for fc in (cam.animation_data.action.fcurves if cam.animation_data and hasattr(cam.animation_data.action, 'fcurves') else []):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

    # ---------- render settings
    r = sc.render
    r.engine = 'CYCLES'; r.resolution_x = RW; r.resolution_y = RH; r.resolution_percentage = 100
    r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = 0.35
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
    except Exception: pass
    cy.max_bounces = 6; cy.glossy_bounces = 2; cy.diffuse_bounces = 1; cy.transmission_bounces = 4; cy.transparent_max_bounces = 2
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.blur_glossy = 1.0
    try:
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('WALL_EXPOSURE', '0.8'))
    except Exception: pass
    for m in bpy.data.materials:
        try: m.cycles.emission_sampling = 'NONE'
        except Exception: pass
    # ---------- floating particles (embers / gold dust / stars / petals / bubbles / leaves) like the BK3D reference
    if TH and TH.get('particles'):
        kind = TH['particles']
        pc = {'embers': ((1.0, 0.45, 0.08), 9.0), 'gold': ((1.0, 0.8, 0.3), 6.0), 'stars': ((0.9, 0.95, 1.0), 8.0),
              'sakura': ((1.0, 0.62, 0.75), 0.0), 'bubbles': ((0.85, 0.95, 1.0), 0.0), 'leaves': ((0.35, 0.7, 0.2), 0.0)}[kind]
        pm = mat('particle', pc[0], 0, 0.3, emis=pc[0] if pc[1] else None, es=pc[1])
        if kind == 'bubbles': pm = mat('bubble', (0.9, 0.97, 1.0), 0, 0.02, trans=0.9, ior=1.33)
        zlo, zhi = min(p[2] for p in Pts) - 2.0, max(p[2] for p in Pts) + 3.0
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.014 if kind in ('embers', 'gold', 'stars') else 0.03)
        base = bpy.context.object; put(base, pm)
        if kind in ('sakura', 'leaves'): base.scale = (1.0, 0.25, 0.7)
        n_par = int(26 * (zhi - zlo) / 4)
        for k in range(n_par):
            o = base if k == 0 else base.copy()
            if k: sc.collection.objects.link(o)
            x0, y0, z0 = rng.uniform(-1.6, 1.6), rng.uniform(WALLY - 0.9, WALLY - 0.08), rng.uniform(zlo, zhi)
            dz = (1.0 if kind in ('embers', 'gold', 'bubbles') else -0.8) * rng.uniform(0.6, 1.4)
            o.location = (x0, y0, z0); o.keyframe_insert('location', frame=0)
            o.location = (x0 + rng.uniform(-0.4, 0.4), y0, z0 + dz * nfr / FPS / 6); o.keyframe_insert('location', frame=nfr - 1)
            o.rotation_euler = (rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6))
            if o.animation_data and o.animation_data.action and hasattr(o.animation_data.action, 'fcurves'):
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    json.dump(used_credit if TH else {'models': [], 'paintings': []}, open(os.path.join(work, 'decor_credits.json'), 'w'), indent=1, ensure_ascii=False)

    r.image_settings.file_format = 'PNG'; r.image_settings.compression = 15
    os.makedirs(os.path.join(work, 'frames'), exist_ok=True)
    r.filepath = os.path.join(work, 'frames', '####')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, 'scene.blend'))
    return nfr

def render_frames(work, a, b):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, 'scene.blend'))
    sc = bpy.context.scene
    todo = [f for f in range(a, b + 1) if not os.path.exists(os.path.join(work, 'frames', f'{f:04d}.png'))]
    if not todo: return
    sc.frame_start = todo[0]; sc.frame_end = todo[-1]
    sc.render.filepath = os.path.join(work, 'frames', '####'); sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)

# ----------------------------------------------------------------------------- audio: phonk arrangement
def _env(n, att, dec):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(att, 1e-4)) * np.exp(-t / dec)
def cowbell(f, dur=0.42, amp=0.5):
    """pitched 808-style cowbell: two detuned square waves, band-limited, fast decay (the phonk lead)"""
    n = int(SR * dur); t = np.arange(n) / SR
    sq = lambda fr: np.sign(np.sin(2 * np.pi * fr * t)) * 0.5 + 0.5 * np.sin(2 * np.pi * fr * t)
    s = sq(f) + 0.7 * sq(f * 1.4836)
    s = np.convolve(s, np.ones(6) / 6, mode='same')
    return amp * s * _env(n, 0.002, 0.11) * 0.6
def kick(amp=0.9):
    n = int(SR * 0.45); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 28)) / SR
    return amp * np.tanh(2.2 * np.sin(ph)) * np.exp(-t * 6.5)
def bass808(f, dur, amp=0.55):
    n = int(SR * dur); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.5 * np.exp(-t * 30))) / SR
    return amp * np.tanh(1.8 * np.sin(ph)) * np.minimum(1, t / 0.005) * np.exp(-t * 1.6)
def hat(amp=0.12, open_=False):
    n = int(SR * (0.25 if open_ else 0.05)); t = np.arange(n) / SR
    x = np.random.default_rng(int(amp * 1e4) + n).standard_normal(n); x = x - np.convolve(x, np.ones(4) / 4, mode='same')
    return amp * x * np.exp(-t * (14 if open_ else 70))
def sleigh(amp=0.10, seed=0):
    """jingle bells shaker: cluster of tiny bright bell pings + noise"""
    n = int(SR * 0.18); t = np.arange(n) / SR; rng = np.random.default_rng(seed)
    s = np.zeros(n)
    for k in range(6):
        f = rng.uniform(4200, 7800); d = int(rng.uniform(0, 0.02) * SR)
        s[d:] += np.sin(2 * np.pi * f * t[:n - d]) * np.exp(-t[:n - d] * rng.uniform(35, 60))
    s += 0.4 * rng.standard_normal(n) * np.exp(-t * 60)
    return amp * s / 3
def clap(amp=0.3):
    n = int(SR * 0.2); t = np.arange(n) / SR
    x = np.random.default_rng(7).standard_normal(n); x = x - np.convolve(x, np.ones(8) / 8, mode='same')
    e = np.exp(-t * 30) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) * 40) * (t > 0.012)
    return amp * x * e

MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MIN = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
# hand-checked keys of the melodies in viral.SONGS (pitch class of the tonic, major?)
KEYS = {'Jingle Bells': (0, True), 'We Wish You a Merry Christmas': (7, True), 'Ode to Joy': (0, True),
        'Twinkle Twinkle Little Star': (0, True), 'Für Elise': (9, False), 'In the Hall of the Mountain King': (11, False),
        'Happy Birthday': (0, True), 'Mary Had a Little Lamb': (0, True), 'Old MacDonald Had a Farm': (7, True),
        'Silent Night': (0, True), 'Deck the Halls': (0, True), 'Joy to the World': (0, True), 'Carol of the Bells': (9, False),
        'O Christmas Tree': (0, True), 'Hark the Herald Angels Sing': (7, True), 'O Come All Ye Faithful': (7, True),
        'Good King Wenceslas': (7, True), 'Auld Lang Syne': (5, True), 'Tetris Theme (Korobeiniki)': (9, False),
        'Can-Can': (0, True), 'Turkish March (Mozart)': (9, False), 'Eine kleine Nachtmusik': (7, True),
        'The Entertainer': (0, True), 'Here Comes the Bride': (5, True), 'Greensleeves': (9, False), 'Amazing Grace': (0, True),
        'When the Saints Go Marching In': (0, True), 'Oh! Susanna': (0, True), 'Row Row Row Your Boat': (0, True),
        'Frère Jacques': (0, True), 'London Bridge Is Falling Down': (0, True), 'Brahms Lullaby': (0, True),
        'Pop Goes the Weasel': (0, True), 'La Cucaracha': (5, True), 'Morning Mood (Grieg)': (0, True), 'Yankee Doodle': (0, True)}
def song_key(ns):
    """Krumhansl key finding from (midi, seconds): returns (tonic pitch class, is_major)"""
    h = np.zeros(12)
    for m, d in ns: h[m % 12] += d
    best = None
    for k in range(12):
        for maj, prof in ((True, MAJ), (False, MIN)):
            c = np.corrcoef(h, np.roll(prof, k))[0, 1]
            if best is None or c > best[0]: best = (c, k, maj)
    return best[1], best[2]
def chords_for(k, maj):
    """diatonic triads usable for simple accompaniment: (root pc, [pcs])"""
    if maj: degs = [(0, [0, 4, 7]), (5, [5, 9, 0]), (7, [7, 11, 2]), (9, [9, 0, 4]), (2, [2, 5, 9])]
    else:   degs = [(0, [0, 3, 7]), (5, [5, 8, 0]), (7, [7, 11, 2]), (3, [3, 7, 10]), (8, [8, 0, 3])]
    return [((r + k) % 12, [(x + k) % 12 for x in pcs]) for r, pcs in degs]
def lead_tone(f, dur, amp=0.32):
    """bright piano/celesta lead: harmonics with a soft hammer, rings for the note's length"""
    n = int(SR * (dur + 0.35)); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3)
         + 0.18 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 6) + 0.08 * np.sin(2 * np.pi * 4.01 * f * t) * np.exp(-t * 9))
    env = np.minimum(1, t / 0.004) * np.exp(-t / max(0.35, dur * 0.9))
    rel = np.clip((dur + 0.35 - t) / 0.12, 0, 1)
    return amp * s * env * rel
def pad_chord(fs, dur, amp=0.06):
    n = int(SR * dur); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t + 1) for f in fs)
    env = np.minimum(1, t / 0.08) * np.clip((dur - t) / 0.15, 0, 1)
    return amp * s * env
def sub_bass(f, dur, amp=0.32):
    n = int(SR * dur); t = np.arange(n) / SR
    return amp * np.tanh(1.3 * np.sin(2 * np.pi * f * t)) * np.minimum(1, t / 0.01) * np.clip((dur - t) / 0.08, 0, 1) * np.exp(-t * 0.8)
def snare(amp=0.18):
    n = int(SR * 0.18); t = np.arange(n) / SR
    x = np.random.default_rng(11).standard_normal(n); x = x - np.convolve(x, np.ones(6) / 6, mode='same')
    return amp * (x * np.exp(-t * 28) + 0.6 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 35))

def make_audio(plan, total):
    if plan.get('audio'):
        with wave.open(plan['audio']['path']) as wf:
            sr = wf.getframerate(); y = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float64) / 32767
        if sr != SR:
            y = np.interp(np.arange(int(len(y) * SR / sr)) * sr / SR, np.arange(len(y)), y)
        # beats only, cut AT the marble's impacts: each note plays the song's drum hit from that exact moment until just
        # before the next impact (5 ms fade in, 60 ms fade out) -> nothing is heard that the marble didn't hit
        off = plan['audio']['seg_start'] - 1.0          # song time = video time + off
        n = int(SR * (total + 2)); out = np.zeros(n); notes = plan['notes']
        import librosa
        all_on = librosa.onset.onset_detect(y=y.astype(np.float32), sr=SR, units='time', backtrack=True, hop_length=256)
        for i, (tn, *_r) in enumerate(notes):
            nxt = notes[i + 1][0] if i + 1 < len(notes) else tn + 0.45
            nxt_drum = [t - off for t in all_on if t - off > tn + 0.06]       # next hi-hat / ghost note in the song
            end = min([nxt] + nxt_drum[:1]) - 0.008
            d = min(0.38, max(0.09, end - tn))
            a0 = int((tn + off - 0.004) * SR); L = int(d * SR)
            if a0 < 0 or a0 + L > len(y): continue
            seg = y[a0:a0 + L].copy()
            fi, fo = int(0.005 * SR), int(0.06 * SR); seg[:fi] *= np.linspace(0, 1, fi); seg[-fo:] *= np.linspace(1, 0, fo)
            v0 = int((tn - 0.004) * SR); out[v0:v0 + L] += seg[: n - v0]
        return out
    return synth_audio(plan, total)

def synth_audio(plan, total):
    """Karthik (21 Dec) hated the cowbell/clap 'phonk' version: now the tune itself leads, clearly, with real harmony.
    melody = piano/celesta that rings for each note's length; chords + bass picked per half-bar from the song's key;
    soft kick/snare groove; sleigh bells on 8ths (jingle-bells trend)."""
    from bounce import mfreq
    L = int(SR * (total + 2)); out = np.zeros(L)
    def at(t, s, g=1.0):
        st = int(t * SR)
        if st >= L or st < 0: return
        e = min(L, st + len(s)); out[st:e] += g * s[:e - st]
    notes = plan['notes']
    for (tn, m, si, *d) in notes:
        dur = d[0] if d else 0.3
        mm = m + 12 if m < 64 else m
        at(tn, lead_tone(mfreq(mm), dur))
    for si, (t0, t1, beat) in enumerate(plan['beats']):
        sn = [(tn, m, (d[0] if d else beat)) for (tn, m, s, *d) in notes if s == si]
        from viral import SONGS
        full = SONGS[plan['songs'][si]][1]   # key from the whole song; the final note (usually the tonic) counts extra
        name = plan['songs'][si]
        k, maj = KEYS[name] if name in KEYS else song_key([(m, b) for m, b in full] + [(full[-1][0], 4.0)])
        ch = chords_for(k, maj)
        span = 2 * beat; t = t0; k_ = 0
        while t < t1 - 1e-6:
            seg = [(m, max(0.0, min(tn + d, t + span) - max(tn, t))) for tn, m, d in sn if tn < t + span and tn + d > t]
            if seg:
                sc = lambda c: sum(w for m, w in seg if m % 12 in c[1]) + (0.15 if c[0] == k else 0)
                root, pcs = max(ch, key=sc)
            else: root, pcs = ch[0]
            dd = min(span, t1 - t) + 0.05
            at(t, pad_chord([mfreq(48 + (p - 48) % 12 + 12) if p >= 0 else 0 for p in pcs], dd))
            at(t, sub_bass(mfreq(36 + root), dd))
            for j in range(2):
                tb = t + j * beat
                if tb >= t1 - 1e-6: break
                at(tb, kick(0.55) if (k_ + j) % 2 == 0 else snare())
                at(tb, sleigh(0.07, seed=(k_ + j) * 2)); at(tb + beat / 2, sleigh(0.045, seed=(k_ + j) * 2 + 1))
            t += span; k_ += 2
    # rail rolling rumble between the songs
    idx = [i for i in range(1, len(notes)) if notes[i][2] != notes[i - 1][2]]
    if idx:
        t0 = plan['beats'][0][1]; t1 = notes[idx[0]][0]; n = int(max(t1 - t0, 0.2) * SR); tt = np.arange(n) / SR
        wn = np.convolve(np.random.default_rng(3).standard_normal(n), np.ones(50) / 50, mode='same')
        at(t0 + 0.05, 0.35 * wn * np.sin(np.pi * tt / max(tt[-1], 1e-3)))
    return out

# ----------------------------------------------------------------------------- final video
def decor_credits(work):
    p = os.path.join(work, 'decor_credits.json')
    if not os.path.exists(p): return ''
    c = json.load(open(p)); out = []
    for m in c.get('models', []): out.append(f"3D model: \"{m['name']}\" by {m['user']} ({m['license']}) {m['url']}")
    if c.get('paintings'): out.append('Paintings (public domain, Art Institute of Chicago): ' + '; '.join(f"{p['title']}" for p in c['paintings'])[:300])
    return ('\n\n' + '\n'.join(out)) if out else ''

def finalize(work, out_path, meta_path, title_idx=0):
    plan = json.load(open(os.path.join(work, 'plan.json')))
    files = sorted(glob.glob(os.path.join(work, 'frames', '*.png')))
    nfr = plan['nfr']; assert len(files) >= nfr, f'only {len(files)}/{nfr} frames rendered'
    import cv2
    n_back = int(BACK_S * FPS); n_main = nfr - n_back
    total = nfr / FPS
    a = make_audio(plan, total)[:int(SR * total)]
    # loop: fade the music out over the cross-fade so the restart is seamless
    nb = int(BACK_S * SR); a[-nb:] *= np.linspace(1, 0, nb) ** 2
    if plan.get('audio'): a = a / (np.abs(a).max() + 1e-6) * 0.95      # mastered track: keep it as it is
    else:
        a = a / (np.abs(a).max() + 1e-6) * 0.85
        a = np.tanh(a * 1.15) / np.tanh(1.15) * 0.89
    wav = out_path + '.wav'
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((a * 32767).astype(np.int16).tobytes())
    tmp = out_path + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                          '-r', str(FPS), '-i', '-', '-i', wav, '-vf', 'unsharp=5:5:0.35:5:5:0.0', '-c:v', 'libx264', '-crf', '16',
                          '-preset', 'medium', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1', '-c:a', 'aac', '-b:a', '192k',
                          '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    first = cv2.resize(cv2.imread(files[0]), (W, H), interpolation=cv2.INTER_LANCZOS4)
    for f in range(nfr):
        img = cv2.resize(cv2.imread(files[min(f, len(files) - 1)]), (W, H), interpolation=cv2.INTER_LANCZOS4)
        if f >= n_main:
            u = (f - n_main) / max(n_back - 1, 1); u = u * u * (3 - 2 * u)
            img = cv2.addWeighted(img, 1 - u, first, u, 0)
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out_path); os.remove(wav)
    title = TITLES[(title_idx or 0) % len(TITLES)]
    if plan.get('audio'):   # one real song per video
        title = (title.replace('Guess all songs', 'Guess the song').replace('guess the songs', 'guess the song')
                 .replace('Can you guess the songs?', 'Can you guess the song?').replace('guess them all!', 'guess it!'))
    desc = (f"A marble falls through a wall of speakers, drums and cubes, and every hit plays the next note. "
            f"Can you guess both songs? Comment your answers! 🎵\n\nSatisfying marble music, new one every day. "
            f"Subscribe for tomorrow's songs!\n\n#guessthesong #marblemusic #phonk #satisfying #simulation #shorts")
    if plan.get('credit'):
        tr = plan['track']
        desc = (f"A marble falls down a wall of speakers, drums and cubes and lands on every beat of {tr['title']} 🎵 "
                f"Did you recognise the song? Comment below!\n\nSatisfying marble music, new one every day. Subscribe! "
                f"\n\n{plan['credit']}{decor_credits(work)}\n\n#marblemusic #satisfying #ncs #{plan['genre'].lower()} #simulation #shorts")
    meta = dict(mode='marble', engine='wall', seed=plan['seed'], duration=round(nfr / FPS, 2), title=title[:100],
                description=desc, songs=plan['songs'], instruments=plan['fams'], title_idx=(title_idx or 0) % len(TITLES), track=plan.get('track'), theme=plan.get('theme'))
    json.dump(meta, open(meta_path, 'w'), ensure_ascii=False, indent=1)
    return meta

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'render', 'final', 'all'])
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--work', required=True)
    ap.add_argument('--out'); ap.add_argument('--meta'); ap.add_argument('--title-idx', type=int, default=0)
    ap.add_argument('--songs'); ap.add_argument('--fams'); ap.add_argument('--genre', default='PHONK')
    ap.add_argument('--ncs', help="'auto' or an ncs.io slug: use a real NCS song (default auto)", default='auto')
    ap.add_argument('--theme', help='force a theme from themes.json')
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=10 ** 6)
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    if a.cmd in ('build', 'all'):
        info = None
        if a.ncs and a.ncs != 'off':
            import ncs
            lib = ncs.library()
            r = (next(x for x in lib if x['path'].strip('/').lower() == a.ncs.lower()) if a.ncs != 'auto'
                 else ncs.pick(lib, set(ncs.recent_tracks()), a.seed))
            tj = os.path.join(a.work, 'track.json')
            try: info = json.load(open(tj)) if os.path.exists(tj) and json.load(open(tj))['track']['path'] == r['path'] else ncs.prepare(r, a.work)
            except Exception as e:   # ncs.io unreachable: keep the day's post going with the synth melodies, and say so
                print('NCS FAILED, synth music used:', e, file=sys.stderr); info = None
        plan = make_plan(a.seed, a.songs.split('|') if a.songs else None, a.fams.split(',') if a.fams else None, a.genre, info)
        TU = '/tmp/themes_used.txt'
        avoid = set(open(TU).read().split()) if os.path.exists(TU) else set()
        try:
            hist = json.load(open(os.path.join(HERE, '..', 'data', 'history.json')))
            avoid |= {e.get('theme') for e in hist[-3:] if e.get('theme')}
        except Exception: pass
        plan['theme'] = a.theme or choose_theme((info or {}).get('track'), a.seed, avoid)
        open(TU, 'a').write(plan['theme'] + '\n')
        plan['nfr'] = build(plan, a.work)
        json.dump(plan, open(os.path.join(a.work, 'plan.json'), 'w'))
        print('built', plan['songs'], plan['fams'], plan['nfr'], 'frames', file=sys.stderr)
    if a.cmd in ('render', 'all'):
        plan = json.load(open(os.path.join(a.work, 'plan.json')))
        render_frames(a.work, a.start, min(a.end, plan['nfr'] - 1))
    if a.cmd in ('final', 'all'):
        print(json.dumps(finalize(a.work, a.out, a.meta, a.title_idx), ensure_ascii=False))
