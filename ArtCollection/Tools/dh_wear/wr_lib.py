"""shared by the clothing scripts: her present figure (the finished .blend), the movement of space that made her fuller, and the way out to the game"""
import sys, os, ast, math
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, TOOLS, os.path.join(TOOLS, 'dh_people')]
import bpy, numpy as np
from mathutils import Matrix, Vector
import ck
from av_rig import J

ROOT = os.path.join(os.path.dirname(TOOLS), 'Characters')
FILE = os.path.join(ROOT, 'Blender', 'Character01_Avocet.blend')
WEAR = os.path.join(ROOT, 'Clothing')                                  # Exports, Textures, Renders of the garments
WORK = os.path.join(os.environ.get('TEMP', WEAR), 'dh_wear')
for d in ('Exports', 'Textures', 'Renders'):
    os.makedirs(os.path.join(WEAR, d), exist_ok=True)
os.makedirs(WORK, exist_ok=True)


def _fuller():
    """grow(V) and turn(V, N) of av_fuller.py, which is a script and cannot be imported"""
    t = ast.parse(open(os.path.join(TOOLS, 'av_fuller.py'), encoding='utf8').read())
    keep = [n for n in t.body if isinstance(n, ast.FunctionDef) and n.name in ('curve', 'grow', 'turn') or isinstance(n, ast.Assign) and n.targets[0].id in ('sm', 'LIMBS', 'TRUNK')]
    g = dict(np=np, J=J)
    exec(compile(ast.Module(keep, []), 'av_fuller', 'exec'), g)
    return g


_F = _fuller()
K = 1.25                                                                # the strength it was used with (kept in the .blend as scene['fuller'])
grow, turn = lambda V: _F['grow'](V, K), lambda V, N: _F['turn'](V, N, K)


def near(A, B, block=2000):
    """for every point of A the number of the nearest one of B, and how far it is"""
    from mathutils.kdtree import KDTree
    t = KDTree(len(B))
    for i, p in enumerate(B.tolist()):
        t.insert(p, i)
    t.balance()
    q = [t.find(p) for p in A.tolist()]
    return np.array([x[1] for x in q]), np.array([x[2] for x in q])


def arrays(o):
    """points, triangles, corner normals, corner uv, material number of a mesh object"""
    me = o.data
    n, m = len(me.vertices), len(me.polygons)
    V, F, N, U, S = np.zeros(n * 3, np.float32), np.zeros(m * 3, np.int32), np.zeros(m * 9, np.float32), np.zeros(m * 6, np.float32), np.zeros(m, np.int32)
    me.vertices.foreach_get('co', V)
    me.loops.foreach_get('vertex_index', F)
    me.corner_normals.foreach_get('vector', N)
    me.uv_layers[0].data.foreach_get('uv', U)
    me.polygons.foreach_get('material_index', S)
    return V.reshape(-1, 3).astype(float), F.reshape(-1, 3), N.reshape(-1, 3, 3).astype(float), U.reshape(-1, 3, 2), S


def weights(o):
    """bone -> weight of every point"""
    n = len(o.data.vertices)
    W = {g.name: np.zeros(n) for g in o.vertex_groups}
    nm = [g.name for g in o.vertex_groups]
    for i, v in enumerate(o.data.vertices):
        for g in v.groups:
            W[nm[g.group]][i] = g.weight
    return W


def set_weights(o, W):
    o.vertex_groups.clear()
    tot = sum(W.values())
    assert tot.min() > .2, o.name + ' weak weights'
    # four bones at most, as the game keeps them
    names = list(W)
    A = np.stack([W[b] / tot for b in names])
    if len(names) > 4:
        A[A < np.sort(A, 0)[-4]] = 0
    A /= A.sum(0)
    for b, w in zip(names, A):
        q = np.round(w, 3)
        if q.max() <= .004:
            continue
        g = o.vertex_groups.new(name=b)
        for val in np.unique(q[q > .004]):
            g.add(np.nonzero(q == val)[0].tolist(), float(val), 'REPLACE')


def material(n, col='#999999'):
    import mkblend as mb
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = (*mb.hexlin(col), 1)
    return m


def open_her():
    bpy.ops.wm.open_mainfile(filepath=FILE)
    assert abs(bpy.context.scene['fuller'] - K) < 1e-6
    rig = bpy.data.objects['Avocet_Rig']
    rig.animation_data_clear()
    obs = [bpy.data.objects['SK_Avocet_LOD%d' % i] for i in range(3)]
    return rig, obs


def out_rig(rig):
    """the skeleton in centimetres facing +X, as the game has it"""
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
    T = Matrix.Scale(100., 4) @ Matrix.Rotation(math.radians(90), 4, 'Z')
    rig.name = 'old'
    arm = rig.copy()
    arm.data = rig.data.copy()
    arm.name = 'Armature'
    sc.collection.objects.link(arm)
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    arm.data.transform(T)
    return arm, T


def export(o, arm, T, path):
    """one mesh with its skeleton"""
    c = o.copy()
    c.data = o.data.copy()
    c.name = os.path.basename(path)[:-4]
    bpy.context.scene.collection.objects.link(c)
    c.parent = None
    L = np.zeros(len(c.data.loops) * 3, np.float32)
    c.data.corner_normals.foreach_get('vector', L)
    L = L.reshape(-1, 3) @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], np.float32)
    c.data.transform(T, shape_keys=True)
    c.data.normals_split_custom_set(L.tolist())
    c.parent = arm
    for m in [m for m in c.modifiers if m.type == 'ARMATURE']:
        c.modifiers.remove(m)
    c.modifiers.new('Armature', 'ARMATURE').object = arm
    for q in bpy.context.selected_objects:
        q.select_set(False)
    for q in (arm, c):
        q.hide_set(False)
        q.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.,
                             object_types={'ARMATURE', 'MESH'}, bake_anim=False, mesh_smooth_type='FACE', use_mesh_modifiers=False, use_tspace=False)
    print('FBX', os.path.basename(path), round(os.path.getsize(path) / 1e6, 2), 'MB', len(c.data.polygons), 'tris', flush=True)
    bpy.data.objects.remove(c)
