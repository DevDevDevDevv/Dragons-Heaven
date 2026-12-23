"""av_fuller.py -- look <out.png> [k]   before and after, side by side
   av_fuller.py -- pack [k]           writes the .blend and the three FBX files
Gives Avocet a little more body: arms, legs, hips and trunk grow round their bones by one smooth movement of space, so clothes, straps and
armour go along with what is under them and nothing that fitted before can cut into anything now. Head, hands and feet stay as they are.
It works on the finished .blend (her face and hair were drawn there by hand) and marks it, so it is never done twice. k: strength"""
import sys, os, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix
from av_rig import J
ROOT = os.path.join(os.path.dirname(W), 'Characters')
FILE = os.path.join(ROOT, 'Blender', 'Character01_Avocet.blend')
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def curve(t, stops):
    """smooth from stop to stop"""
    x, y = np.array(stops).T
    i = np.clip(np.searchsorted(x, t) - 1, 0, len(x) - 2)
    return y[i] + (y[i + 1] - y[i]) * sm(0, 1, (t - x[i]) / (x[i + 1] - x[i]))


# from, to, radius of the limb, growth along it (0 at its beginning, 1 at its end), how much of it goes to the inner side
LIMBS = [
    (J['thigh'], J['calf'], .092, [(-.22, 0), (.12, .150), (.40, .155), (.80, .105), (1.0, .085), (1.18, 0)], .35),
    (J['calf'], J['foot'], .062, [(-.18, 0), (.06, .085), (.32, .150), (.62, .115), (.88, .070), (1.05, 0)], .60),
    (J['upperarm'], J['lowerarm'], .060, [(-.35, 0), (.10, .120), (.42, .170), (.80, .120), (1.0, .100), (1.20, 0)], 1.),
    (J['lowerarm'], J['hand'], .050, [(-.20, 0), (.08, .100), (.30, .150), (.65, .090), (.96, .020), (1.05, 0)], 1.),
]
TRUNK = [(.83, 0), (.93, .095), (1.02, .080), (1.09, .085), (1.17, .070), (1.29, .055), (1.38, .035), (1.45, .030), (1.488, 0)]


def grow(V, k=1.):
    D = np.zeros_like(V)
    near = lambda q, a, b: np.minimum(q, 1) * (1 - sm(a, b, q))              # grows with the distance inside the limb, is carried along outside it, and ends
    for a, b, r, g, inner in LIMBS:
        for s in (1, -1):
            m = np.array([s, 1, 1])
            A, B = a * m, b * m
            ax = B - A
            t = (V - A) @ ax / (ax @ ax)
            R = V - A - t[:, None] * ax
            d = np.linalg.norm(R, axis=1) + 1e-9
            n = R / d[:, None]
            side = sm(-.004, .045, V[:, 0] * s) * (1 - (1 - inner) * sm(0, .8, -n[:, 0] * s))
            D += n * (curve(np.clip(t, -.9, 1.9), [(-1, 0)] + g + [(2, 0)]) * r * near(d / r, 1.5, 2.5) * side)[:, None]
    z = V[:, 2]
    c = np.stack([0 * z, np.interp(z, [.9, 1.09, 1.3, 1.45], [.012, .012, .02, .018]), z], 1)
    R = V - c
    d = np.linalg.norm(R, axis=1) + 1e-9
    D += R / d[:, None] * (curve(np.clip(z, .5, 1.9), [(.4, 0)] + TRUNK + [(2, 0)]) * .135 * near(d / .135, 1.35, 2.2))[:, None]
    return V + D * k


def turn(V, N, k):
    """the shading normals of the moved surface"""
    e = 1e-4
    Jc = np.stack([(grow(V + np.eye(3)[i] * e, k) - grow(V - np.eye(3)[i] * e, k)) / (2 * e) for i in range(3)], 2)
    M = np.linalg.inv(Jc).transpose(0, 2, 1)
    n = np.einsum('nij,nj->ni', M, N)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def fuller(o, k):
    me = o.data
    n = len(me.vertices)
    V = np.zeros(n * 3, np.float32)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3).astype(float)
    L = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', L)
    N = np.zeros(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get('vector', N)
    N = turn(V[L], N.reshape(-1, 3).astype(float), k)
    new = grow(V, k)
    for kb in (me.shape_keys.key_blocks if me.shape_keys else ()):
        X = np.zeros(n * 3, np.float32)
        kb.data.foreach_get('co', X)
        kb.data.foreach_set('co', (new + X.reshape(-1, 3) - V).astype(np.float32).ravel())
    me.vertices.foreach_set('co', new.astype(np.float32).ravel())
    me.normals_split_custom_set(N.tolist())
    me.update()
    d = np.linalg.norm(new - V, axis=1)
    print('FULLER', o.name, n, 'points, farthest move %.1f mm, head and hands %.2f mm' % (d.max() * 1000, d[(V[:, 2] > 1.52) | (np.abs(V[:, 0]) > .52)].max() * 1000))


def show(o, on):
    for c in o.users_collection:
        c.hide_viewport = c.hide_render = not on
    o.hide_render = not on
    o.hide_viewport = not on


a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=FILE)
obs = [bpy.data.objects['SK_Avocet_LOD%d' % i] for i in range(3)]
rig = bpy.data.objects['Avocet_Rig']
sc = bpy.context.scene
assert not sc.get('fuller'), 'already done'
print('AT', [tuple(round(x, 4) for x in o.matrix_world.to_translation()) for o in obs], obs[0].dimensions[:])
k = float(a[2 if a[0] == 'look' else 1]) if len(a) > (2 if a[0] == 'look' else 1) else 1.
if a[0] == 'look':
    import tk_look as tl, mkblend as mb, av_anim
    tl.cycles(20)
    ims = []
    for step in range(2):
        if step:
            fuller(obs[0], k)
        row = []
        for pose, az in (('Idle@0', 0), ('Idle@0', -32), ('Idle@0', 90), ('Idle@0', 180), ('Run@.3', 60)):
            rig.animation_data.action = None
            av_anim.still(rig, obs[0], pose)
            tl.camera(az, 4, (0, .02, .88), 1.95)
            tl.shot(a[1] + '.t.png', 420, 800)
            row.append(mb.read_img(a[1] + '.t.png'))
        ims.append(np.concatenate(row, 1))
    os.remove(a[1] + '.t.png')
    mb.write_img(a[1], np.concatenate(ims[::-1], 0))
else:
    for o in obs:
        fuller(o, k)
    sc['fuller'] = k
    bpy.ops.wm.save_mainfile(compress=True)
    if os.path.exists(FILE + '1'):
        pass                                                          # the copy before this step is left alone
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
    T = Matrix.Scale(100., 4) @ Matrix.Rotation(math.radians(90), 4, 'Z')
    rig.animation_data_clear()
    rig.name = 'old'
    arm = rig.copy()
    arm.data = rig.data.copy()
    arm.name = 'Armature'
    sc.collection.objects.link(arm)
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    arm.data.transform(T)
    for i, o in enumerate(obs):
        c = o.copy()
        c.data = o.data.copy()
        c.name = 'SK_Avocet_x' + ('' if i == 0 else str(i))
        sc.collection.objects.link(c)
        c.parent = None
        L = np.zeros(len(c.data.loops) * 3, np.float32)
        c.data.corner_normals.foreach_get('vector', L)
        L = L.reshape(-1, 3) @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], np.float32)
        c.data.transform(T, shape_keys=True)
        c.data.normals_split_custom_set(L.tolist())
        c.parent = arm
        for m in [m for m in c.modifiers]:
            if m.type == 'ARMATURE':
                m.object = arm
        for q in bpy.context.selected_objects:
            q.select_set(False)
        for q in (arm, c):
            q.hide_set(False)
            q.select_set(True)
        bpy.context.view_layer.objects.active = arm
        f = os.path.join(ROOT, 'Exports', 'SK_Avocet_LOD%d.fbx' % i)
        bpy.ops.export_scene.fbx(filepath=f, use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.,
                                 object_types={'ARMATURE', 'MESH'}, bake_anim=False, mesh_smooth_type='FACE', use_mesh_modifiers=False, use_tspace=False)
        print('FBX', os.path.basename(f), round(os.path.getsize(f) / 1e6, 2), 'MB', len(c.data.polygons))
        bpy.data.objects.remove(c)
