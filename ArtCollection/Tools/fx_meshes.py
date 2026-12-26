"""Small meshes that the blasts, shots and beams of the war machines are drawn with. Run: run.ps1 fx_meshes.py
Writes ArtCollection/FX/Exports/SM_DH_*.fbx, in metres, X ahead, Z up. Vertex colours carry what the materials need."""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector, noise

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'FX', 'Exports')
os.makedirs(OUT, exist_ok=True)
ONLY = [x for x in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if x.startswith('SM_')]      # names: only these are written
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def lin(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)


def finish(name, bm, colour=None, uvs=None, smooth=True, angle=None):
    """colour(vertex, face) -> rgba; uvs: list of functions (vertex, loop) -> (u, v)"""
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    if angle:
        for e in bm.edges:
            e.smooth = len(e.link_faces) < 2 or e.calc_face_angle(0) < math.radians(angle)
    layers = [bm.loops.layers.uv.new('UV%d' % i) for i in range(len(uvs or [0]))]
    ck = bm.loops.layers.color.new('Col')
    for f in bm.faces:
        for l in f.loops:
            l[ck] = colour(l.vert, f) if colour else (1, 1, 1, 1)
            for i, u in enumerate(uvs or []):
                l[layers[i]].uv = u(l.vert, l)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(bpy.data.materials.get('Paint') or bpy.data.materials.new('Paint'))
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if ONLY and name not in ONLY:
        return
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='EDGE', colors_type='LINEAR', add_leaf_bones=False, bake_anim=False)
    print(name, len(me.vertices), 'verts', len(me.polygons), 'tris', [round(x, 3) for x in ob.dimensions])


def puff(name, seed, bumps, flat):
    """A head of smoke: round billows of several sizes grown out of one another. Red is 0 in the folds between them and 1 on their crowns."""
    rnd = random.Random(seed)
    heads = []
    for i in range(bumps):
        z = 1 - 2 * (i + .5) / bumps
        a = i * 2.39996 + rnd.uniform(-.35, .35)
        d = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z * flat))
        size = rnd.uniform(.17, .27) if i % 3 else rnd.uniform(.25, .33)
        heads.append((d.normalized() * (.47 - size * .82), size))
    # smaller ones on the big ones
    for c, s in list(heads):
        for _ in range(2):
            d = (c.normalized() + Vector((rnd.gauss(0, .55), rnd.gauss(0, .55), rnd.gauss(0, .55)))).normalized()
            heads.append((c + d * s * .72, s * rnd.uniform(.38, .55)))
    heads.append((Vector((0, 0, 0)), .30))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    fold = {}
    for v in bm.verts:
        d = v.co.normalized()
        hits = []
        for c, s in heads:
            b = d.dot(c)
            q = b * b - c.length_squared + s * s
            if q > 0:
                hits.append(b + math.sqrt(q))
        hits.sort(reverse=True)
        r = hits[0]
        second = hits[1] if len(hits) > 1 else r - .1
        fold[v.index] = min((r - second) / .035, 1.0)
        v.co = d * r
    bm.verts.ensure_lookup_table()
    key = {tuple(round(x, 5) for x in v.co): fold[v.index] for v in bm.verts}
    me = bpy.data.meshes.new('tmp')
    lay = bm.verts.layers.float.new('fold')
    for v in bm.verts:
        v[lay] = fold[v.index]
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('tmp', me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = .34
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_mesh(ob.evaluated_get(dg).to_mesh())
    lay = bm.verts.layers.float.get('fold')
    keep = {tuple(round(x, 4) for x in v.co): (v[lay] if lay else 1.0) for v in bm.verts}
    bpy.data.objects.remove(ob)
    finish(name, bm, lambda v, f: (keep.get(tuple(round(x, 4) for x in v.co), 1.0), 1, 1, 1), [lambda v, l: (v.co.x + .5, .5 - v.co.z), lambda v, l: (v.co.y + .5, .5)])


puff('SM_DH_Puff1', 3, 15, .9)
puff('SM_DH_Puff2', 11, 12, .8)
puff('SM_DH_Puff3', 23, 18, 1.0)

# ---- a lump of packed sand and stone, about a metre through
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
for v in bm.verts:
    n = noise.noise(v.co * 3.1 + Vector((7, 3, 1)))
    v.co *= 1 + .55 * n
    v.co.z *= .8
finish('SM_DH_Clod', bm, lambda v, f: (max(0, min(1, .5 + f.normal.dot(Vector((.3, .5, .8))) * .5)),) * 3 + (1,), [lambda v, l: (v.co.x, v.co.y)], smooth=False)

# ---- a ball of light, one metre in radius, fine enough to be torn
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
finish('SM_DH_Dome', bm, None, [lambda v, l: (math.atan2(v.co.y, v.co.x) / math.tau + .5, v.co.z * .5 + .5)])

# ---- a beam: one metre long from its beginning, one metre through
bm = bmesh.new()
N = 28
rings = [[bm.verts.new((x, .5 * math.cos(i * math.tau / N), .5 * math.sin(i * math.tau / N))) for i in range(N)] for x in (0, .25, .5, .75, 1)]
for a, b in zip(rings, rings[1:]):
    for i in range(N):
        bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
finish('SM_DH_Tube', bm, None, [lambda v, l: (v.co.x, math.atan2(v.co.z, v.co.y) / math.tau + .5)])


def lathe(bm, rows, n=20):
    """rows: x, radius, colour; faces remember the colour of the row they start from"""
    paint = bm.faces.layers.int.get('p') or bm.faces.layers.int.new('p')
    old = None
    for x, r, c in rows:
        ring = [bm.verts.new((x, r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n))) for i in range(n)]
        if old:
            for i in range(n):
                f = bm.faces.new((old[i], old[(i + 1) % n], ring[(i + 1) % n], ring[i]))
                f[paint] = was
        old, was = ring, c
    return paint


def painted(name, bm, colours, angle=32):
    p = bm.faces.layers.int['p']
    finish(name, bm, lambda v, f: colours[f[bm.faces.layers.int['p']]], [lambda v, l: (v.co.x, v.co.y)], angle=angle)


RED, IVORY, STEEL, BRASS, HOT = 0, 1, 2, 3, 4
COLS = [lin('#B23A24'), lin('#E9DFC2'), lin('#5B5A60'), lin('#C08A3C'), (3.0, 1.5, .5, 1)]
COLS[4] = (1.0, .55, .16, 1)

# ---- a shell: pointed ahead, a copper band behind, its middle at the origin
bm = bmesh.new()
rows = [(-.5, .001, STEEL), (-.5, .135, STEEL), (-.44, .15, BRASS), (-.36, .162, BRASS), (-.35, .15, IVORY), (.02, .15, RED), (.09, .147, IVORY)]
rows += [(.09 + .41 * t, .147 * math.sqrt(max(1 - t ** 2.1, 0)) + .004, STEEL if t > .78 else IVORY) for t in (.2, .4, .58, .74, .8, .9, .96)] + [(.505, .001, STEEL)]
lathe(bm, rows)
painted('SM_DH_Shell', bm, COLS)

# ---- a missile: slim, two sets of fins, a dark nozzle
bm = bmesh.new()
rows = [(-.56, .035, STEEL), (-.60, .066, STEEL), (-.60, .078, STEEL), (-.50, .09, IVORY), (-.10, .09, RED), (.0, .09, IVORY), (.33, .09, RED), (.40, .087, RED), (.50, .073, RED), (.57, .052, RED), (.62, .026, RED), (.64, .001, RED)]
p = lathe(bm, rows, 16)
for set_, (x0, x1, h, sweep) in enumerate(((-.58, -.38, .15, .10), (.10, .20, .08, .05))):
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        u, s = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a))) * .009
        base = [Vector((x0, 0, 0)) + u * .08, Vector((x1, 0, 0)) + u * .08, Vector((x1 - sweep, 0, 0)) + u * (.09 + h), Vector((x0 - sweep * .3, 0, 0)) + u * (.09 + h)]
        l = [bm.verts.new(v + s) for v in base]
        r = [bm.verts.new(v - s) for v in base]
        for f in [l, r[::-1]] + [[l[i], r[i], r[(i + 1) % 4], l[(i + 1) % 4]] for i in range(4)]:
            f = bm.faces.new(f)
            f[p] = STEEL if set_ == 0 else RED
painted('SM_DH_Missile', bm, COLS)

# ---- the print of a machine's foot: a pressed floor with the marks of its treads, and a rim of pushed sand. Second UV: how much floor;
# third: height (tenths of a centimetre-hundredth, as in the footprint of a person) and nearness to the outside
bm = bmesh.new()
NR, NA = 13, 56
prof = [(0, -.2), (.25, -.2), (.5, -.2), (.66, -.2), (.74, .4), (.80, 3.0), (.86, 7.0), (.93, 9.0), (1.0, 8.0), (1.1, 5.0), (1.22, 2.2), (1.36, .5), (1.55, -1.6)]
info = {}
rows = []
for r, h in prof:
    row = []
    for i in range(NA):
        a = i * math.tau / NA
        # a rounded box a little longer than wide
        c, s = math.cos(a), math.sin(a)
        k = 1 / (abs(c) ** 3.4 + abs(s) ** 3.4) ** (1 / 3.4)
        w = 1 + (.10 * noise.noise(Vector((c * 2.2, s * 2.2, 4))) if r > .8 else 0)
        x, y = c * k * r * w * .82, s * k * r * w * .60
        z = h * (1 + (.55 * noise.noise(Vector((c * 3.5, s * 3.5, r * 2))) if h > 1 else 0))
        if r < .7:
            z = -.2 + (1.6 if math.sin(x * 21) > .2 else 0)
        v = bm.verts.new((x, y, z / 100 + .012))
        info[v] = (1.0 if r < .76 else max(0, 1 - (r - .76) / .12), z / 10, max(0, min(1, (r - .7) / .8)))
        row.append(v)
        if r == 0:
            break
    rows.append(row)
for a, b in zip(rows, rows[1:]):
    for i in range(NA):
        j = (i + 1) % NA
        if len(a) == 1:
            bm.faces.new((a[0], b[i], b[j]))
        else:
            bm.faces.new((a[i], b[i], b[j], a[j]))
# (Blender writes V upside down for Unreal, so the third set's V is given as one minus it)
finish('SM_DH_MechPrint', bm, None, [lambda v, l: (v.co.x, v.co.y), lambda v, l: (info[v][0], 0), lambda v, l: (info[v][1], 1 - info[v][2])])

# ---- armour torn off a machine: bent plates about a metre across, painted outside, bare steel inside and along the torn edge
TORN = [lin('#B4452F'), lin('#E9DFC2'), lin('#B3A492'), lin('#C08A3C')]       # inside warm and light: a plate against the sky is no black hole


def plate(name, seed, outline, bend, top):
    """outline: points round it, X along, Y across; bend: how far it is curled about X, in radians over a metre; top: paint of the middle and of the rim"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    p = bm.faces.layers.int.new('p')
    cut = []                                                          # more points on the torn side, thrown in and out
    for i, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
        n = 6 if i in (0, 1) else 3
        for k in range(n):
            t = k / n
            q = Vector((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if n == 6 and k:
                q *= 1 + rnd.uniform(-.16, .10)
            cut.append(q)

    def lay(q, up):
        a = q.y * bend
        r = 1 / bend
        return Vector((q.x, math.sin(a) * (r + up), math.cos(a) * (r + up) - r))
    rings = [[lay(q * s, u) for q in cut] for s, u in ((.52, .075), (.93, .075), (1.0, .035), (1.0, -.02), (.95, -.045), (.5, -.045))]
    vs = [[bm.verts.new(v) for v in r] for r in rings]
    N = len(cut)
    for j, (a, b) in enumerate(zip(vs, vs[1:])):
        for i in range(N):
            f = bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
            f[p] = top[1] if j == 0 else STEEL
    f = bm.faces.new(vs[0])
    f[p] = top[0]
    f = bm.faces.new(vs[-1][::-1])
    f[p] = STEEL
    # a rib inside and two bolts outside
    for x0, x1, y, z0, z1, c in ((-.34, .30, 0, -.13, -.04, STEEL), (-.22, -.12, .16, .06, .115, BRASS), (.10, .20, .16, .06, .115, BRASS)):
        g = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(((x0 + x1) / 2, y, (z0 + z1) / 2 - (y * y * bend / 2))) @ Matrix.Diagonal((x1 - x0, .09, z1 - z0, 1)))
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f[p] = c
    painted(name, bm, TORN, angle=28)


plate('SM_DH_Plate1', 5, [(-.50, -.36), (.18, -.42), (.52, -.10), (.44, .36), (-.12, .40), (-.54, .22)], 1.2, (IVORY, RED))
plate('SM_DH_Plate2', 9, [(-.56, -.20), (.30, -.30), (.58, .02), (.36, .28), (-.40, .30)], 1.9, (RED, RED))
plate('SM_DH_Plate3', 14, [(-.34, -.40), (.32, -.34), (.40, .16), (.04, .46), (-.38, .30)], 1.0, (IVORY, IVORY))
