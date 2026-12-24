"""What is seen from the airship: three heaps of cloud, an island, the sea, and the white that lies round the ship in the bank.
    sh ArtCollection/Tools/dh_wear/run.sh ../dh_ship/skies.py "look <png>"      or "meshes"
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


def isle():
    """a stack of bare rock, 200 m across, 150 high, steep on one side"""
    r = np.random.default_rng(5)
    nu, nv = 44, 16
    V, F = [], []
    lump = [(r.integers(2, 9), r.uniform(0, TAU), r.uniform(.03, .13)) for _ in range(9)]
    for j in range(nv):
        t = j / (nv - 1)
        step = math.floor(t * 6) / 6 * .55 + t * .45                          # ledges
        for i in range(nu):
            a = TAU * i / nu
            w = 1 + sum(k * math.sin(n * a + p + 2.2 * t) for n, p, k in lump)
            q = 100 * w * (1 - step) ** .62 * (.9 + .1 * math.cos(3 * a)) + 4 * (1 - t)
            V.append((q * math.cos(a) + 34 * t * t, q * .78 * math.sin(a), -12 + 162 * t * (.86 + .14 * math.sin(2 * a + 1))))
    for j in range(nv - 1):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            F.append((a, b, b + nu, a + nu))
    V.append((34, 0, 152)); F += [((nv - 1) * nu + i, (nv - 1) * nu + (i + 1) % nu, len(V) - 1) for i in range(nu)]
    return mesh('SM_DH_S_isle', V, F, 'M_DH_ShipIsle', False)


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


ALL = [lambda: cloud('SM_DH_S_cloud_a', 3, 13, 1.0), lambda: cloud('SM_DH_S_cloud_b', 8, 17, .55), lambda: cloud('SM_DH_S_cloud_c', 21, 11, 1.25), isle, sea, white]


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    a = ' '.join(a).split()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    obs = [f() for f in ALL]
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
        import look
        for o in obs[4:]:
            o.hide_render = True
        for i, o in enumerate(obs[:4]):
            o.location = ((i % 2) * 130 - 65, (i // 2) * 120 - 60, 0)
            o.data.materials[0].use_nodes = True
        sc = bpy.context.scene
        cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
        cam.data.lens, cam.data.clip_end = 40, 5000
        from mathutils import Vector
        cam.location = (0, -330, 70); cam.rotation_euler = (Vector((0, 0, 20)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 4; l.rotation_euler = (.8, .5, 0); sc.collection.objects.link(l)
        sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 1200, 675
        sc.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
