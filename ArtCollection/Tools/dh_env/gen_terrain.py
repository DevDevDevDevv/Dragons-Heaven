"""Dragon's Heaven desert: dune terrain and stratified rocks (run inside Blender).
All design coordinates are Unreal ones in metres (X forward to the city, Y right, Z up).
Blender vertices are written as (X, -Y, Z) so the FBX arrives un-mirrored in Unreal.
"""
import bpy, math, os, json, time
import numpy as np

ROOT = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment'
EXP = os.path.join(ROOT, 'Exports')
os.makedirs(EXP, exist_ok=True)
LOG = []


def log(*a):
    LOG.append(' '.join(str(x) for x in a))
    with open(os.path.join(ROOT, 'gen_log.txt'), 'w') as f:
        f.write('\n'.join(LOG))


# ------------------------------------------------------------------ noise
def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xffffffff
    h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff
    h = h ^ (h >> 16)
    return h


def perlin(x, y, seed=0):
    x = np.asarray(x, np.float64)
    y = np.asarray(y, np.float64)
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = x - x0
    fy = y - y0
    u = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def g(ix, iy, dx, dy):
        a = (_hash(ix, iy, seed) & 0xffff) / 65535.0 * 2 * np.pi
        return np.cos(a) * dx + np.sin(a) * dy

    n00 = g(x0, y0, fx, fy)
    n10 = g(x0 + 1, y0, fx - 1, fy)
    n01 = g(x0, y0 + 1, fx, fy - 1)
    n11 = g(x0 + 1, y0 + 1, fx - 1, fy - 1)
    return (n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v   # about -0.7..0.7


def fbm(x, y, seed=0, octaves=4, gain=0.5):
    out = 0.0
    amp = 1.0
    f = 1.0
    tot = 0.0
    for o in range(octaves):
        out = out + amp * perlin(x * f, y * f, seed + o * 31)
        tot += amp
        amp *= gain
        f *= 2.0
    return out / tot * 1.4                                                    # about -1..1


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ design
WIND = np.array([0.26, 0.9656])            # wind blows toward +Y (left to right), slightly forward
WIND = WIND / np.linalg.norm(WIND)
WPERP = np.array([WIND[1], -WIND[0]])       # along the crests, points mostly +X
ARENA_C = np.array([70.0, 5.0])
ARENA_R = np.array([190.0, 66.0])


def dune_profile(t, crest=0.74):
    """t in 0..1 along the wind. Gentle windward rise, steep slip face. Returns (height 0..1, slip mask, crest mask)."""
    s = t / crest
    wind = np.sin(np.clip(s, 0, 1) * np.pi / 2) ** 1.6
    q = (t - crest) / (1 - crest)
    slip = 1 - sstep(0.0, 1.0, np.clip(q, 0, 1)) ** 0.85
    h = np.where(t < crest, wind, slip)
    slipmask = sstep(0.0, 0.06, q) * (1 - sstep(0.82, 1.0, q))
    crestmask = np.exp(-((t - crest) / 0.035) ** 2)
    return h, slipmask, crestmask


CIRCUIT_C = np.array([38.0, 10.0])          # the mech walks an oval here: keep it gentle


def wadi_line(X):
    return -31.0 + 10.0 * np.sin(X / 70.0 + 0.6) + 5.0 * np.sin(X / 23.0 + 1.3)


def height(X, Y):
    """Returns dict of arrays: z, slip, crest, pan (hard ground), windward, gravel, wadi."""
    a = X * WIND[0] + Y * WIND[1]          # along wind
    b = X * WPERP[0] + Y * WPERP[1]        # along crests
    r = np.sqrt(X * X + Y * Y)
    # ---- deflation basin: a long oval that runs toward the city gate, with a ragged dune-eaten edge
    e = np.sqrt(((X - ARENA_C[0]) / ARENA_R[0]) ** 2 + ((Y - ARENA_C[1]) / ARENA_R[1]) ** 2)
    e = e + 0.55 * fbm(X / 110.0, Y / 110.0, 5, 3) + 0.20 * fbm(X / 30.0, Y / 30.0, 6, 2)
    road = np.exp(-((Y - 5 - 18 * np.sin(X / 260.0)) / 26.0) ** 2) * sstep(150, 300, X) * (1 - sstep(700, 1000, X))
    basin = np.clip((1 - sstep(0.74, 1.16, e)) + road, 0, 1)
    circuit = np.exp(-((X - CIRCUIT_C[0]) / 30.0) ** 2 - ((Y - CIRCUIT_C[1]) / 22.0) ** 2)
    far = sstep(450, 1600, r)
    # ---- megadunes: huge lazy ridges well outside the basin, the smaller dunes ride on them
    lam0 = 430.0
    warp0 = 90.0 * fbm(b / 700.0, a / 900.0, 7, 3) + 25.0 * fbm(b / 160.0, a / 300.0, 8, 2)
    ph0 = (a + warp0) / lam0 + 0.62
    t0 = ph0 - np.floor(ph0)
    h0, s0, c0 = dune_profile(t0, 0.78)
    cell0 = np.floor(ph0)
    A0 = np.clip(sstep(-0.25, 0.45, fbm(X / 600.0 + cell0 * 1.7, Y / 600.0, 9, 3)) + far, 0, 1) * (0.7 + 0.3 * np.sin(cell0 * 7.31 + 1.0) ** 2)
    sunside = 1 - sstep(-50.0, 40.0, Y - ARENA_C[1])     # the sun sits toward -Y: keep giants there farther off so they do not shade the basin
    A0 = A0 * sstep(1.45 + 1.5 * sunside, 2.4 + 1.6 * sunside, e) * (1 + 0.5 * far) * (1 - sstep(3800, 5000, r))
    H0 = 36.0
    # ---- big transverse dunes
    lam1 = 112.0
    warp1 = 30.0 * fbm(b / 260.0, a / 520.0, 11, 3) + 9.0 * fbm(b / 70.0, a / 150.0, 12, 2)
    ph1 = (a + warp1) / lam1 + 0.27
    t1 = ph1 - np.floor(ph1)
    h1, s1, c1 = dune_profile(t1)
    cell = np.floor(ph1)
    amp_cell = 0.62 + 0.38 * np.sin(cell * 12.9898 + 4.1) ** 2
    A1 = (0.45 + 0.55 * sstep(-0.5, 0.5, fbm(X / 420.0, Y / 420.0, 21, 3))) * amp_cell
    A1 = A1 * (0.55 + 0.45 * sstep(-0.35, 0.25, fbm(b / 190.0 + cell * 3.7, cell * 9.1, 23, 2)))   # barchan horns
    A1 = A1 * (1 - basin) * (1 - 0.7 * far) * (1 - 0.45 * s0 * A0)
    H1 = 16.0
    # ---- small dunes: ride the windward slopes and march across the basin floor as low barchans
    lam2 = 31.0
    warp2 = 7.0 * fbm(b / 60.0, a / 90.0, 31, 3)
    ph2 = (a + warp2) / lam2
    t2 = ph2 - np.floor(ph2)
    h2, s2, c2 = dune_profile(t2, 0.70)
    cell2 = np.floor(ph2)
    patch2 = sstep(-0.2, 0.5, fbm(X / 150.0, Y / 150.0, 33, 3))
    horn2 = 0.35 + 0.65 * sstep(-0.3, 0.3, fbm(b / 55.0 + cell2 * 2.3, cell2 * 5.7, 34, 2))
    inbasin = sstep(-0.06, 0.20, fbm(X / 95.0, Y / 95.0, 35, 3)) * 0.70 * (1 - 0.80 * circuit)
    A2 = patch2 * horn2 * (1 - 0.85 * s1) * (1 - far) * (1 - basin) + inbasin * horn2 * basin * (1 - 0.6 * road)
    H2 = 2.2
    # ---- broad base relief
    base = 5.0 * fbm(X / 900.0, Y / 900.0, 41, 3) + 1.2 * fbm(X / 170.0, Y / 170.0, 42, 3) * (1 - 0.7 * basin)
    base = base + 55.0 * sstep(2600, 5200, r)          # the world rims up far away
    # ---- the basin floor is not flat: swells, a hollow, a dry wash and loose sand tongues
    und = (2.6 * fbm(X / 85.0, Y / 85.0, 71, 3) + 0.60 * fbm(X / 21.0, Y / 21.0, 72, 2)) * (1 - 0.55 * circuit)
    swell = 4.6 * np.exp(-((X - 168.0) / 78.0) ** 2 - ((Y + 6.0) / 58.0) ** 2) \
        - 2.4 * np.exp(-((X + 52.0) / 55.0) ** 2 - ((Y - 18.0) / 45.0) ** 2) \
        + 6.0 * np.exp(-((X - 335.0) / 95.0) ** 2 - ((Y - 46.0) / 70.0) ** 2)
    dw = np.abs(Y - wadi_line(X)) + 2.2 * fbm(X / 9.0, Y / 9.0, 73, 2)
    wspan = sstep(-120.0, -60.0, X) * (1 - sstep(250.0, 310.0, X))
    wadi = (1 - sstep(3.0, 8.5, dw)) * basin * wspan
    wbank = np.exp(-((dw - 9.5) / 2.6) ** 2) * basin * wspan            # a low levee along the wash
    tongue = sstep(-0.06, 0.16, fbm(b / 42.0 + 3.1, a / 170.0, 81, 3)) * basin * (1 - wadi)
    floor = (und + swell) * basin - 1.25 * wadi + 0.28 * wbank + 0.30 * tongue * (1 - 0.7 * circuit)
    # sand drifts lapping onto the basin edge
    drift = 0.9 * sstep(0.35, 0.9, basin) * (1 - sstep(0.9, 1.0, basin)) * (0.5 + 0.5 * fbm(X / 35.0, Y / 35.0, 51, 2))
    z = base + H0 * A0 * h0 + H1 * A1 * h1 + H2 * A2 * h2 + drift + floor
    micro = 0.05 * fbm(X / 6.0, Y / 6.0, 61, 2) * (1 - basin * (1 - tongue))
    z = z + micro
    slip = np.clip(s1 * sstep(0.12, 0.45, A1) + 0.7 * s2 * sstep(0.15, 0.5, A2) + s0 * sstep(0.1, 0.4, A0), 0, 1)
    crest = np.clip(c1 * sstep(0.12, 0.4, A1) + 0.6 * c2 * sstep(0.2, 0.5, A2) + c0 * sstep(0.1, 0.4, A0), 0, 1)
    windward = np.clip((1 - slip) * np.maximum(sstep(0.15, 0.6, A1) * sstep(0.1, 0.7, t1 / 0.74), sstep(0.1, 0.5, A0) * sstep(0.1, 0.7, t0 / 0.78)), 0, 1)
    loose = np.clip(tongue + sstep(0.10, 0.35, A2), 0, 1)
    pan = basin * (1 - sstep(0.0, 0.5, A1)) * (1 - 0.92 * loose)
    gravel = pan * sstep(0.0, 0.22, fbm(X / 46.0, Y / 46.0, 91, 3) + 0.3 * fbm(X / 11.0, Y / 11.0, 92, 2)) * (1 - wadi)
    gravel = np.clip(gravel + 0.8 * wbank * (1 - loose), 0, 1)
    return dict(z=z, slip=slip, crest=crest, pan=pan, windward=windward, gravel=gravel, wadi=wadi)


def axis(inner, step, growth, outer):
    xs = list(np.arange(0.0, inner + 1e-6, step))
    s = step
    while xs[-1] < outer:
        s *= growth
        xs.append(xs[-1] + s)
    xs = np.array(xs)
    return np.concatenate([-xs[:0:-1], xs])


def new_mesh_object(name, verts, faces_quads, uvs_per_vert=None, smooth=True, sharp_angle=None, tris=None):
    """verts (N,3) in Blender coords; faces as (F,4) int array (and optional (T,3))."""
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    nq = 0 if faces_quads is None else len(faces_quads)
    nt = 0 if tris is None else len(tris)
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', np.asarray(verts, np.float32).ravel())
    loops = []
    if nq:
        loops.append(np.asarray(faces_quads, np.int32).ravel())
    if nt:
        loops.append(np.asarray(tris, np.int32).ravel())
    loops = np.concatenate(loops)
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(nq + nt)
    starts = np.concatenate([np.arange(nq, dtype=np.int32) * 4, nq * 4 + np.arange(nt, dtype=np.int32) * 3])
    totals = np.concatenate([np.full(nq, 4, np.int32), np.full(nt, 3, np.int32)])
    me.polygons.foreach_set('loop_start', starts)
    me.polygons.foreach_set('loop_total', totals)
    me.update(calc_edges=True)
    me.validate()
    if uvs_per_vert is not None:
        for k, uv in enumerate(uvs_per_vert):
            layer = me.uv_layers.new(name='UV%d' % k)
            layer.data.foreach_set('uv', np.asarray(uv, np.float32)[loops].ravel())
    me.polygons.foreach_set('use_smooth', np.full(nq + nt, smooth, bool))
    if sharp_angle is not None:
        try:
            me.set_sharp_from_angle(angle=math.radians(sharp_angle))
        except Exception as ex:
            log('sharp failed', ex)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(ob_names, fname):
    bpy.ops.object.select_all(action='DESELECT')
    for n in ob_names:
        bpy.data.objects[n].select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[ob_names[0]]
    path = os.path.join(EXP, fname)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE',
                             use_mesh_modifiers=False, bake_space_transform=True, add_leaf_bones=False,
                             bake_anim=False, use_tspace=False)
    log('exported', fname, os.path.getsize(path))


# ------------------------------------------------------------------ terrain mesh
def build_terrain():
    t0 = time.time()
    ga = axis(210.0, 1.5, 1.07, 5200.0)        # along wind: fine, so crests stay sharp
    gb = axis(230.0, 1.9, 1.07, 5200.0)        # along crests
    A, B = np.meshgrid(ga, gb, indexing='ij')
    X = A * WIND[0] + B * WPERP[0]
    Y = A * WIND[1] + B * WPERP[1]
    d = height(X, Y)
    na, nb = A.shape
    verts = np.stack([X, -Y, d['z']], -1).reshape(-1, 3)
    idx = np.arange(na * nb).reshape(na, nb)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    # winding: make normals point up in Blender
    v0, v1, v2 = verts[q[0, 0]], verts[q[0, 1]], verts[q[0, 2]]
    if np.cross(v1 - v0, v2 - v0)[2] < 0:
        q = q[:, ::-1]
    uv0 = np.stack([X / 100.0, Y / 100.0], -1).reshape(-1, 2)
    uv1 = np.stack([d['slip'], d['crest']], -1).reshape(-1, 2)
    uv2 = np.stack([d['pan'], d['windward']], -1).reshape(-1, 2)
    uv3 = np.stack([d['gravel'], d['wadi']], -1).reshape(-1, 2)
    ob = new_mesh_object('SM_DH_Terrain', verts, q, [uv0, uv1, uv2, uv3], smooth=True)
    log('terrain verts', len(verts), 'quads', len(q), 'z', float(d['z'].min()), float(d['z'].max()), 'sec', time.time() - t0)
    # reference samples for checking the import orientation
    pts = [(0, 0), (100, 0), (0, 100), (-80, -60), (250, 40), (900, 0), (38, 10), (58, 10), (38, 23), (18, 10), (38, -3)]
    ref = {}
    for (px, py) in pts:
        ref['%d,%d' % (px, py)] = float(height(np.array([float(px)]), np.array([float(py)]))['z'][0])
    json.dump({'wind': WIND.tolist(), 'ref': ref, 'arena_c': ARENA_C.tolist(), 'arena_r': ARENA_R.tolist()},
              open(os.path.join(ROOT, 'terrain_info.json'), 'w'), indent=1)
    export(['SM_DH_Terrain'], 'SM_DH_Terrain.fbx')


# ------------------------------------------------------------------ rocks
def strata_rock(name, radius, height_m, layers, seed, shape='mesa', segs=44, bury=0.18):
    r = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    prof = np.ones(segs)
    for k in range(1, 8):
        prof += (0.30 / k) * r.random() * np.cos(th * k + r.random() * 6.28)
    prof *= 1 + 0.07 * (r.random(segs) - 0.5)
    for _ in range(int(r.integers(2, 6))):            # vertical clefts
        c = r.integers(0, segs)
        w = int(r.integers(1, 3))
        for j in range(-w, w + 1):
            prof[(c + j) % segs] *= 0.80 + 0.06 * abs(j)
    elong = 1 + 0.5 * r.random()
    rot = r.random() * 6.28
    if shape == 'yardang':                             # wind-carved ridge: blunt nose at -X (upwind), long tail toward +X
        prof = 0.50 + 0.50 * ((1 + np.cos(th)) / 2) ** 0.55
        prof = prof * (1 + 0.10 * np.cos(th * 3 + 1.0) + 0.06 * np.cos(th * 7 + 2.0) + 0.05 * (r.random(segs) - 0.5))
        elong = 2.6
        rot = 0.0
    rings = []       # (z, scale, shade, hard)
    z = -bury * height_m
    zs = []
    ths = r.random(layers) * 1.3 + 0.4
    ths = ths / ths.sum() * height_m * (1 + bury)
    lean = (r.random(2) - 0.5) * 0.12
    if shape == 'yardang':
        lean = np.array([0.22, 0.0])
    for i in range(layers):
        zn = (z + bury * height_m) / height_m
        zn = float(np.clip(zn, 0, 1))
        if shape == 'mesa':
            env = 1.0 - 0.16 * zn - 0.10 * zn ** 3 + 0.22 * (1 - zn) ** 4
        elif shape == 'spire':
            env = 0.34 + 0.66 * (1 - zn) ** 1.7 + (0.18 if i >= layers - 2 else 0.0)
        elif shape == 'yardang':                       # undercut foot, rounded back
            env = (0.78 + 0.22 * float(sstep(0.0, 0.3, zn))) * (1.0 - 0.55 * zn ** 2.5)
        elif shape == 'hoodoo':                        # thin stalk, heavy cap
            env = 0.46 + 0.24 * (1 - zn) ** 2 + 0.58 * math.exp(-((zn - 0.80) / 0.13) ** 2) - 0.25 * float(sstep(0.93, 1.0, zn))
        else:  # slab
            env = 1.0 - 0.30 * zn ** 2
        hard = (i % 2 == 0) or r.random() < 0.25
        inset = 0.0 if hard else 0.05 + 0.10 * r.random()
        sc = env * (1 - inset)
        shade = r.random()
        jit = 1 + 0.035 * (r.random(segs) - 0.5)
        rings.append((z, sc * 1.00, shade, hard, jit))
        rings.append((z + ths[i], sc * (0.985 if hard else 0.97), shade, hard, jit))
        z += ths[i]
    verts = []
    uv0 = []
    uv1 = []
    for (zz, sc, shade, hard, jit) in rings:
        rr = radius * sc * prof * jit
        x = np.cos(th) * rr * elong
        y = np.sin(th) * rr
        xr = x * np.cos(rot) - y * np.sin(rot) + lean[0] * zz
        yr = x * np.sin(rot) + y * np.cos(rot) + lean[1] * zz
        for j in range(segs):
            verts.append((xr[j], yr[j], zz))
            uv0.append((j / segs * max(1.0, round(radius / 6.0)), zz / 12.0))
            uv1.append((shade, 1.0 if hard else 0.0))
    nr = len(rings)
    quads = []
    for i in range(nr - 1):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            quads.append((a, b, b + segs, a + segs))
    # top cap
    top0 = (nr - 1) * segs
    cz = rings[-1][0] + 0.02 * height_m
    cx = float(np.mean([verts[top0 + j][0] for j in range(segs)]))
    cy = float(np.mean([verts[top0 + j][1] for j in range(segs)]))
    # inner ring for a slightly domed, weathered top
    inner0 = len(verts)
    for j in range(segs):
        vx, vy, vz = verts[top0 + j]
        verts.append((cx + (vx - cx) * 0.55, cy + (vy - cy) * 0.55, cz + 0.02 * height_m * r.random()))
        uv0.append((vx / 12.0, vy / 12.0))
        uv1.append((0.5, 2.0))
    for j in range(segs):
        a = top0 + j
        b = top0 + (j + 1) % segs
        quads.append((a, b, inner0 + (j + 1) % segs, inner0 + j))
    ci = len(verts)
    verts.append((cx, cy, cz + 0.03 * height_m))
    uv0.append((cx / 12.0, cy / 12.0))
    uv1.append((0.5, 2.0))
    tris = [(inner0 + j, inner0 + (j + 1) % segs, ci) for j in range(segs)]
    V = np.array(verts, np.float32)
    V[:, 1] *= -1.0                                    # to Blender space (mirror Y)
    Q = np.array(quads, np.int32)[:, ::-1]
    T = np.array(tris, np.int32)[:, ::-1]
    ob = new_mesh_object(name, V, Q, [np.array(uv0), np.array(uv1)], smooth=True, sharp_angle=38, tris=T)
    return ob


def boulder(name, size, seed, cuts=26):
    r = np.random.default_rng(seed)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    P = np.array([v.co[:] for v in bm.verts], np.float64)
    for _ in range(cuts):
        n = r.standard_normal(3)
        n /= np.linalg.norm(n)
        dcut = 0.55 + 0.4 * r.random()
        over = P @ n - dcut
        P = P - np.maximum(over, 0)[:, None] * n[None, :]
    P *= np.array([1.0 + 0.5 * r.random(), 0.8 + 0.4 * r.random(), 0.55 + 0.35 * r.random()]) * size
    P[:, 2] += 0.12 * size
    for v, p in zip(bm.verts, P):
        v.co = p
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name='UV0')
    uv1 = me.uv_layers.new(name='UV1')
    for l in me.loops:
        co = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (math.atan2(co.y, co.x) / 6.283 * 3.0, co.z / 6.0)
        uv1.data[l.index].uv = (0.5 + 0.3 * math.sin(co.z * 1.7), 1.0)
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(30))
    except Exception:
        pass
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def scree(name, seed, count, radius):
    """A scatter of small stones as one mesh (one draw call): denser and bigger toward the middle."""
    import bmesh
    r = np.random.default_rng(seed)
    bm = bmesh.new()
    for k in range(count):
        ang = r.random() * 6.283
        d = radius * r.random() ** 0.8
        size = (0.10 + 0.42 * r.random() ** 2.2) * (1.25 - 0.6 * d / radius)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2 if size > 0.3 else 1, radius=1.0)
        vs = res['verts']
        P = np.array([v.co[:] for v in vs], np.float64)
        for _ in range(9):
            nrm = r.standard_normal(3)
            nrm /= np.linalg.norm(nrm)
            over = P @ nrm - (0.55 + 0.4 * r.random())
            P = P - np.maximum(over, 0)[:, None] * nrm[None, :]
        P *= np.array([1.0 + 0.6 * r.random(), 0.8 + 0.4 * r.random(), 0.5 + 0.4 * r.random()]) * size
        ca, sa = math.cos(ang * 3.1), math.sin(ang * 3.1)
        P = np.stack([P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca, P[:, 2]], -1)
        P += np.array([math.cos(ang) * d, math.sin(ang) * d, 0.16 * size])
        for v, pp in zip(vs, P):
            v.co = pp
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name='UV0')
    uv1 = me.uv_layers.new(name='UV1')
    for l in me.loops:
        co = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (co.x / 3.0, co.y / 3.0 + co.z)
        uv1.data[l.index].uv = (0.5 + 0.3 * math.sin(co.x * 1.7 + co.y), 1.0)
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_rocks():
    specs = [
        ('SM_DH_Rock_MesaA', 30.0, 26.0, 13, 101, 'mesa'),
        ('SM_DH_Rock_MesaB', 46.0, 38.0, 17, 102, 'mesa'),
        ('SM_DH_Rock_MesaFar', 220.0, 120.0, 15, 103, 'mesa'),
        ('SM_DH_Rock_SpireA', 9.0, 34.0, 15, 104, 'spire'),
        ('SM_DH_Rock_SpireB', 6.5, 22.0, 12, 105, 'spire'),
        ('SM_DH_Rock_SlabA', 12.0, 5.5, 6, 106, 'slab'),
        ('SM_DH_Rock_SlabB', 7.0, 3.2, 5, 107, 'slab'),
        ('SM_DH_Rock_YardangA', 4.2, 5.2, 9, 108, 'yardang'),
        ('SM_DH_Rock_YardangB', 2.6, 3.0, 7, 109, 'yardang'),
        ('SM_DH_Rock_Hoodoo', 3.0, 9.5, 11, 110, 'hoodoo'),
    ]
    names = []
    for (n, rad, hh, lay, seed, shape) in specs:
        strata_rock(n, rad, hh, lay, seed, shape, segs=64 if rad > 100 else 44)
        export([n], n + '.fbx')
        names.append(n)
    for i, (sz, seed) in enumerate([(2.2, 201), (1.3, 202), (0.7, 203), (3.4, 204)]):
        n = 'SM_DH_Boulder_%s' % 'ABCD'[i]
        boulder(n, sz, seed)
        export([n], n + '.fbx')
        names.append(n)
    for i, (seed, cnt, rad) in enumerate([(301, 26, 7.0), (302, 16, 4.5)]):
        n = 'SM_DH_Scree_%s' % 'AB'[i]
        scree(n, seed, cnt, rad)
        export([n], n + '.fbx')
        names.append(n)
    log('rocks', names)


def run():
    try:
        # start from an empty scene
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        build_terrain()
        build_rocks()
        log('ALL DONE')
    except Exception:
        import traceback
        log('ERROR', traceback.format_exc())


run()
