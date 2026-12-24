"""What is seen from the airship: three heaps of cloud, an island, the sea, and the white that lies round the ship in the bank.
    sh ArtCollection/Tools/dh_wear/run.sh ../dh_ship/skies.py "look <png>"      or "meshes [isle,isle_b ...]"
Metres. A cloud is 100 m across and 50 m high, its base at 0; it is stretched where it is hung up (DHShipSky.cpp). Painted flat by dh_ship.py: these need normals only."""
import os, sys, math
import bpy, bmesh, numpy as np
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from hull import EXP
TAU = math.tau


def finish(ob, name, mat, smooth=True):
    ob.name = ob.data.name = name
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    ob.data.polygons.foreach_set('use_smooth', [smooth] * len(ob.data.polygons))
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name='UVMap')
    return ob


def mesh(name, V, F, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return finish(ob, name, mat, smooth)


def cloud(name, seed, n, tall):
    """balls heaped up, grown into one skin: flat below, cauliflower above"""
    r = np.random.default_rng(seed)
    balls = [(0, 0, 5, 17), (17, 2, 4, 13), (-17, -2, 4, 13), (0, 12, 3, 12), (0, -12, 3, 12), (29, 0, 3, 8), (-29, 1, 3, 8)]
    for i in range(n):                                                        # the body
        a, q = r.uniform(0, TAU), r.random() ** .6
        x, y = 36 * q * math.cos(a), 24 * q * math.sin(a)
        s = (15 - 8 * q) * r.uniform(.8, 1.25)
        balls.append((x, y, s * .45 + tall * (1 - q) ** 1.3 * r.uniform(.25, 1.) * 30, s))
    for i in range(n * 5):                                                    # knobs on it
        x, y, z, s = balls[r.integers(n + 7)]
        d = r.normal(size=3); d[2] = abs(d[2]) * .9; d /= np.linalg.norm(d)
        t = s * r.uniform(.26, .56)
        balls.append((x + d[0] * s * .86, y + d[1] * s * .86, z + d[2] * s * .86, t))
    bm = bmesh.new()
    for x, y, z, s in balls:
        v = bmesh.ops.create_icosphere(bm, subdivisions=3 if s > 7 else 2, radius=s)['verts']
        for q in v:
            q.co.x += x; q.co.y += y; q.co.z += z
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .75
    s = ob.modifiers.new('s', 'SMOOTH'); s.factor, s.iterations = .5, 3
    d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = .09
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me2
    P = np.array([v.co for v in me2.vertices])
    P[:, 2] = np.where(P[:, 2] < 2.2, 2.2 + (P[:, 2] - 2.2) * .12, P[:, 2])   # the base is flat, a little ragged
    lo, hi = P.min(0), P.max(0)
    P = (P - (lo + hi) / 2 * [1, 1, 0] - [0, 0, lo[2]]) * [100 / (hi[0] - lo[0])] * 2 + [0, 0, 0]
    P[:, 2] *= 50 / P[:, 2].max()
    P[:, :2] *= 100 / (P[:, 0].max() - P[:, 0].min())
    me2.vertices.foreach_set('co', P.astype(np.float32).ravel()); me2.update()
    return finish(ob, name, 'M_DH_ShipCloud')


# rock islands: towers of broken stone leaning on one another. (x, y, radius, height, lean x, lean y) in metres; the water stands at 0
ISLES = dict(
    a=[(0, 0, 40, 150, 7, -2), (-31, 15, 31, 106, -5, 3), (29, -11, 31, 90, 6, -3), (9, 34, 27, 66, 1, 6), (-14, -33, 25, 54, -3, -5), (47, 15, 19, 58, 6, 3), (-58, -7, 16, 44, -6, 0),
       (79, 27, 10, 34, 2, 1), (91, 12, 6, 15, 1, 0), (-84, 21, 8, 21, -2, 1), (0, 0, 66, 17, 0, 0), (26, 6, 50, 11, 0, 0)],
    b=[(-88, 4, 24, 78, -7, 0), (-66, -3, 27, 96, -4, 2), (-42, 5, 28, 88, 0, 3), (-18, -2, 27, 70, 2, -2), (6, 4, 26, 57, 3, 2), (29, -3, 23, 46, 3, -1), (50, 3, 19, 40, 4, 0),
       (93, 6, 13, 43, -4, 0), (117, -6, 7, 17, 0, 0), (-52, 24, 18, 32, 0, 5), (-9, -22, 17, 25, 0, -4), (-40, 2, 62, 12, 0, 0), (16, 1, 46, 9, 0, 0)],
    c=[(0, 0, 19, 142, 9, 2), (24, 9, 15, 104, 5, 4), (-23, 6, 16, 118, -8, 1), (-9, -25, 14, 82, -2, -7), (15, -29, 11, 56, 3, -5), (47, -8, 12, 71, 7, -1), (-52, -11, 11, 63, -6, -2),
       (35, 35, 9, 38, 2, 3), (-38, 33, 8, 29, -2, 2), (68, 17, 7, 24, 1, 1), (-3, 2, 41, 10, 0, 0)])
ARCH = dict(b=((50, 3, 27), (93, 6, 31), 7.5))                                # a bridge of stone the sea has left standing


def tower(r, x, y, q, h, lx, ly):
    """one tower: sides broken as rock breaks, straight up with ledges, a cap that is nearly flat; a low one is a heap of what fell down"""
    n = int(np.clip(q * .34 + 4, 7, 15))
    a = (np.arange(n) + r.uniform(-.30, .30, n)) / n * TAU
    side = r.uniform(.80, 1.16, n)
    low = h < q * .45
    T = [-.12 if not low else -.9, .0, .10, .24, .25, .47, .49, .72, .735, .90, 1.] if not low else [-.9, 0., .4, .8, 1.]
    W = [1.10, 1.06, 1.0, .97, .91, .88, .81, .77, .69, .62, .44] if not low else [1.25, 1.08, .86, .55, .25]
    # every tower has its ledges at heights of its own
    k_ = [0] * len(T) if low else [0, 0, 0] + [q_ for q_ in r.uniform(-.075, .075, 3) for _ in (0, 1)] + [0, 0]
    T = [t + d for t, d in zip(T, k_)]
    V, F = [], []
    for t, w in zip(T, W):
        bump = side * (1 + r.uniform(-.035, .035, n) * (3.2 if low else 1))
        g = q * w * bump
        top = np.zeros(n) if t < .8 else r.uniform(-.045, .045, n) * h * (.5 if low else 1)
        for k in range(n):
            V.append((x + g[k] * math.cos(a[k]) + lx * t * abs(t), y + g[k] * math.sin(a[k]) + ly * t * abs(t), h * t + top[k]))
    m = len(T)
    for j in range(m - 1):
        for k in range(n):
            p, q_ = j * n + k, j * n + (k + 1) % n
            F += [(p, q_, q_ + n), (p, q_ + n, p + n)] if (j + k) % 2 else [(p, q_, p + n), (q_, q_ + n, p + n)]
    V.append((x + lx, y + ly, h * 1.03))
    F += [((m - 1) * n + k, (m - 1) * n + (k + 1) % n, len(V) - 1) for k in range(n)]
    foot = np.array([V[n + k][:2] for k in range(n)])
    return V, F, foot


def isle(which='a', seed=5):
    """a rock in the sea, about 200 m across, and the surf round it: a flat ring at the height of the water. The first number of the UV is 0 on the rock,
    in the surf 1 at the foot of the rock and 2 where it ends"""
    r = np.random.default_rng(seed)
    V, F, feet = [], [], []
    for t in ISLES[which]:
        v, f, foot = tower(r, *t)
        F += [tuple(len(V) + k for k in q) for q in f]
        V += v; feet.append(foot)
    if which in ARCH:
        (x0, y0, z0), (x1, y1, z1), q = ARCH[which]
        n, m = 7, 9
        for j in range(m):
            t = j / (m - 1); w = q * (.72 + .55 * abs(2 * t - 1) ** 2)
            c = np.array([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + 4.5 * math.sin(math.pi * t)])
            for k in range(n):
                b = TAU * (k + .15 * ((j * 7 + k * 3) % 5 - 2) / 2) / n
                V.append(tuple(c + [0, w * .95 * math.cos(b), w * 1.05 * math.sin(b)]))
        o = len(V) - n * m
        for j in range(m - 1):
            for k in range(n):
                a, b = o + j * n + k, o + j * n + (k + 1) % n
                F += [(a, b, b + n), (a, b + n, a + n)]
    rock = len(F)
    # the surf: how far each place of the water is from the nearest rock
    from mathutils.geometry import intersect_point_line
    P = np.concatenate(feet); lo, hi = P.min(0) - 34, P.max(0) + 34
    g = 6.
    nx, ny = int((hi[0] - lo[0]) / g) + 1, int((hi[1] - lo[1]) / g) + 1
    X, Y = np.meshgrid(lo[0] + np.arange(nx + 1) * g, lo[1] + np.arange(ny + 1) * g)
    D = np.full(X.shape, 1e9)
    for f in feet:
        A, B = f, np.roll(f, -1, 0)
        ins = np.zeros(X.shape, bool); best = np.full(X.shape, 1e9)
        for (ax, ay), (bx, by) in zip(A, B):
            t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            best = np.minimum(best, np.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay)))
            ins ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-12) + ax)
        D = np.minimum(D, np.where(ins, -best, best))
    far = 30.
    at, UV = {}, {}
    def corner(i, j):
        if (i, j) not in at:
            at[i, j] = len(V); V.append((X[j, i], Y[j, i], 0.)); UV[len(V) - 1] = 1 + max(D[j, i], 0) / far
        return at[i, j]
    for j in range(ny):
        for i in range(nx):
            q = D[j:j + 2, i:i + 2]
            if q.min() < far and q.max() > -g * 1.5:
                F.append((corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)))
    ob = mesh('SM_DH_S_isle' + ('' if which == 'a' else '_' + which), V, F, 'M_DH_ShipIsle', False)
    uv = ob.data.uv_layers[0].data
    for k, l in enumerate(ob.data.loops):
        uv[k].uv = (min(UV[l.vertex_index], 2.) if l.vertex_index in UV else 0., .5)
    return ob


def sea():
    """a disc as far as anybody can see, its rings closer together in the middle"""
    R = [0] + [150 * 1.55 ** i for i in range(12)]
    R[-1] = 24000
    V, F, n = [(0, 0, 0)], [], 64
    for q in R[1:]:
        V += [(q * math.cos(TAU * i / n), q * math.sin(TAU * i / n), 0) for i in range(n)]
    F += [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(len(R) - 2):
        for i in range(n):
            a, b = 1 + j * n + i, 1 + j * n + (i + 1) % n
            F.append((a, a + n, b + n, b))
    return mesh('SM_DH_S_sea', V, F, 'M_DH_ShipSea')


def white():
    """an egg round the ship, seen from inside"""
    nu, nv = 48, 24
    V, F = [], []
    for j in range(nv + 1):
        t = math.pi * j / nv
        for i in range(nu):
            a = TAU * i / nu
            V.append((285 * math.sin(t) * math.cos(a), 178 * math.sin(t) * math.sin(a), 135 * math.cos(t)))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            F.append((a, b, b + nu, a + nu))                                  # looks inward
    return mesh('SM_DH_S_white', V, F, 'M_DH_ShipWhite')


ALL = [lambda: cloud('SM_DH_S_cloud_a', 3, 13, 1.0), lambda: cloud('SM_DH_S_cloud_b', 8, 17, .55), lambda: cloud('SM_DH_S_cloud_c', 21, 11, 1.25), isle, lambda: isle('b', 11), lambda: isle('c', 23), sea, white]
NAMES = ('cloud_a', 'cloud_b', 'cloud_c', 'isle', 'isle_b', 'isle_c', 'sea', 'white')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    a = ' '.join(a).split()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    want = a[1].split(',') if a[0] == 'meshes' and len(a) > 1 else ('isle', 'isle_b', 'isle_c') if a[0] == 'look' else NAMES
    obs = [f() for n, f in zip(NAMES, ALL) if n in want]
    for o in obs:
        o.data.calc_loop_triangles()
        print(o.name, len(o.data.loop_triangles), 'tris', [round(x, 1) for x in o.dimensions])
    if a[0] == 'meshes':
        os.makedirs(EXP, exist_ok=True)
        for o in obs:
            # as in hull.build: the game counts Y to the other side
            P = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', P)
            P = P.reshape(-1, 3) * [1, -1, 1]; o.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); o.data.flip_normals()
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, o.name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', bake_space_transform=True, add_leaf_bones=False, bake_anim=False, use_tspace=False)
    else:
        # the three rocks in the light of the morning, in the three tones the game paints them in, and the water with a white ring
        tone = lambda c: tuple(((x / 255 + .055) / 1.055) ** 2.4 for x in bytes.fromhex(c)) + (1,)
        def flat(name, c):
            m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
            e, o = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value = tone(c); t.links.new(e.outputs[0], o.inputs[0]); return m
        M = [flat('lit', 'D9C39A'), flat('mid', 'A98C72'), flat('low', '5F6B7C'), flat('green', '7C8A4C'), flat('surf', 'E6EFEA'), flat('water', '3A849C')]
        S = np.array([.55, -.45, .70]); S = S / np.linalg.norm(S)
        for i, o in enumerate(obs):
            o.location = ((i - 1) * 290, 0, 0)
            o.data.materials.clear(); [o.data.materials.append(m) for m in M]
            for p in o.data.polygons:
                u = max(o.data.uv_layers[0].data[k].uv[0] for k in p.loop_indices); l = float(np.dot(p.normal, S))
                p.material_index = (4 if u < 1.45 else 5) if u >= 1 else 3 if p.normal.z > .74 and p.center.z > 9 else 0 if l > .52 else 1 if l > .10 else 2
        bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, -.2)); bpy.context.object.data.materials.append(M[5])
        sc = bpy.context.scene
        cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
        cam.data.lens, cam.data.clip_end = 42, 9000
        from mathutils import Vector
        sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True
        next(q for q in sc.world.node_tree.nodes if q.type == 'BACKGROUND').inputs[0].default_value = tone('C9D9C6')
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.render.resolution_x, sc.render.resolution_y = 1500, 620; sc.view_settings.view_transform = 'Standard'
        for name, at, to in (('', (120, -900, 230), (0, 0, 42)), ('_high', (-260, 780, 620), (0, 0, 10))):
            cam.location = at; cam.rotation_euler = (Vector(to) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = a[1].replace('.png', name + '.png'); bpy.ops.render.render(write_still=True)
