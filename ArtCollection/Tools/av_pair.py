"""av_pair.py -- look <out.png> <pair> [pictures] [views az,el;az,el] [guard .blend] [from,to] : both people of a takedown together, on their finished models
   av_pair.py -- touch <pair> [guard .blend] [steps]   : how deep the two stand in each other and how far her hands are from him, moment by moment
A pair is (her clip, his clip, BEHIND): he stands at the middle, she BEHIND metres behind him, both face -Y."""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import mkblend as mb, av_anim as A, av_sneak
try:
    import av_take
except ImportError:
    av_take = None
ROOT = os.path.join(os.path.dirname(W), 'Characters', 'Blender')
PAIRS = {'Old': ('Sneak_Take', 'Sneak_Taken', av_sneak.BEHIND)}
if av_take:
    PAIRS.update(av_take.PAIRS)
try:
    import av_grab
    PAIRS.update(av_grab.PAIRS)                                              # face to face: the third says where both stand
except ImportError:
    av_grab = None
try:
    import av_quiet
    PAIRS.update(av_quiet.PAIRS)
except ImportError:
    pass


def load(guard):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'Character01_Avocet.blend'))
    her = bpy.data.objects['Avocet_Rig']
    hm = bpy.data.objects['SK_Avocet_LOD0']
    old = set(bpy.data.objects)
    with bpy.data.libraries.load(os.path.join(ROOT, guard)) as (src, dst):
        dst.objects = [n for n in src.objects]
    new = [o for o in bpy.data.objects if o not in old]
    his = next(o for o in new if o.type == 'ARMATURE')
    im = [o for o in new if o.type == 'MESH' and 'LOD0' in o.name] or [o for o in new if o.type == 'MESH' and not any(k in o.name for k in ('LOD1', 'LOD2'))]
    for o in [his] + im:
        if o.name not in bpy.context.scene.collection.all_objects:
            bpy.context.scene.collection.objects.link(o)
        o.hide_viewport = o.hide_render = False
    for r in (her, his):
        r.animation_data_clear()
    return her, [hm], his, im


STAFF = []


def staff(her, p):
    """the ward staff where her right hand has it, for the pairs drawn with it"""
    import av_fight as F
    if not STAFF:
        g = F.WH.GRIP
        bpy.ops.mesh.primitive_cylinder_add(radius=.016, depth=F.WH.LEN - .25, vertices=10)
        STAFF.append(bpy.context.object)
        STAFF[0].data.transform(Matrix.Translation((0, 0, (F.WH.LEN - .25) / 2 - g)))
        bpy.ops.mesh.primitive_cone_add(radius1=.035, depth=.25, vertices=6)
        STAFF.append(bpy.context.object)
        STAFF[1].data.transform(Matrix.Translation((0, 0, F.WH.LEN - .125 - g)))
    R, o = p.tool
    for q in STAFF:
        q.matrix_world = her.matrix_world @ Matrix([[*map(float, R[i]), float(o[i])] for i in range(3)] + [[0, 0, 0, 1]])


def pose(her, his, pair, t):
    f, g, b = PAIRS[pair]
    if callable(b):
        hp = A.CLIPS[f][0](t)
        A.apply(her, A.drape(hp))
        A.apply(his, A.drape(A.CLIPS[g][0](t)))
        for r, (x, y, a) in zip((her, his), b(t)):
            r.matrix_world = Matrix.Translation((float(x), float(y), 0)) @ Matrix.Rotation(float(np.radians(a)), 4, 'Z')
        if getattr(hp, 'tool', None) is not None and pair.endswith(('Shaft', 'Lever')):
            staff(her, hp)
        bpy.context.view_layer.update()
        return
    x, a = av_take.root(pair, t * A.CLIPS[f][1]) if pair != 'Old' else ((0, b, 0), 0)
    A.apply(her, A.drape(A.CLIPS[f][0](t)))
    A.apply(his, A.drape(A.CLIPS[g][0](t)))
    her.matrix_world = Matrix.Translation([float(k) for k in x]) @ Matrix.Rotation(float(np.radians(a)), 4, 'Z')
    his.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()


SOFT = ('tail_', 'tabard', 'scarf', 'hair_')


def tree(obs):
    d = bpy.context.evaluated_depsgraph_get()
    V, F, G, n = [], [], [], 0
    for o in obs:
        e = o.evaluated_get(d)
        m = e.to_mesh()
        co = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get('co', co)
        M = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        V.append(co)
        names = [g.name for g in o.vertex_groups]
        g = [names[max(v.groups, key=lambda q: q.weight).group] if v.groups else '' for v in m.vertices]
        G += g
        F += [[i + n for i in p.vertices] for p in m.polygons if not g[p.vertices[0]].startswith(SOFT)]
        n += len(co)
        e.to_mesh_clear()
    V = np.concatenate(V)
    return V, BVHTree.FromPolygons(V.tolist(), F), np.array(G)


def deep(V, T, pick):
    """the points of V lying inside of the closed-ish body T, by the parity of three rays"""
    out = []
    for i in np.nonzero(pick)[0]:
        p = Vector(V[i])
        q = T.find_nearest(p, .25)
        if q[0] is None:
            continue
        votes = 0
        for d in ((.13, .97, .2), (-.9, .2, .39), (.31, -.42, .85)):
            d, o, c = Vector(d).normalized(), p.copy(), 0
            while c < 40:
                h = T.ray_cast(o, d)
                if h[0] is None:
                    break
                c += 1
                o = h[0] + d * 1e-4
            votes += c % 2
        if votes >= 2:
            out.append((q[3], i))
    return out


SKIN = ('head', 'neck_01', 'spine_01', 'spine_02', 'spine_03', 'pelvis', 'clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'look':
        import tk_look as tl
        n = int(a[3]) if len(a) > 3 else 9
        her, hm, his, im = load(a[5] if len(a) > 5 else 'Character13_Guard.blend')
        lo, hi = map(float, a[6].split(',')) if len(a) > 6 else (0., 1.)
        mb.workbench(cavity=True)
        bpy.context.scene.display.shading.color_type = 'TEXTURE'
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -.01))
        bpy.context.object.scale = (2.4, 4.4, .02)
        rows = []
        for v in (a[4] if len(a) > 4 else '90,4;-40,12').split(';'):
            az, el = map(float, v.split(','))
            row = []
            for i in range(n):
                pose(her, his, a[2], lo + (hi - lo) * i / (n - 1))
                tl.camera(az, el, (0, -.40 if callable(PAIRS[a[2]][2]) else .15, .72), 2.7)
                tl.shot(a[1] + '.t.png', 520, 420)
                row.append(mb.read_img(a[1] + '.t.png'))
            rows.append(np.concatenate(row, 1))
        os.remove(a[1] + '.t.png')
        mb.write_img(a[1], np.concatenate(rows[::-1], 0))
    else:
        her, hm, his, im = load(a[2] if len(a) > 2 else 'Character13_Guard.blend')
        n = int(a[3]) if len(a) > 3 else 14
        T = A.CLIPS[PAIRS[a[1]][0]][1]
        for i in range(n):
            t = i / (n - 1)
            pose(her, his, a[1], t)
            V, _, G = tree(hm)
            U, B, H = tree(im)
            pick = np.array([g.startswith(SKIN) for g in G])
            pick &= np.arange(len(V)) % 3 == 0
            h = np.array(her.matrix_world @ her.pose.bones['head'].matrix @ Vector((0, .09, 0)))
            pick &= (G != 'head') | (np.linalg.norm(V - h, axis=1) < .115)
            K = np.array([not k.startswith(SOFT) for k in H])
            U, H = U[K], H[K]
            a_, b_ = H[U[:, 2].argmin()], G[np.where(pick, V[:, 2], 9).argmin()]
            d = deep(V, B, pick)
            worst = {}
            for k, j in d:
                w = worst.setdefault(G[j], [0, 0.])
                w[0] += 1
                w[1] = max(w[1], k)
            reach = {S: B.find_nearest(Vector(her.matrix_world @ her.pose.bones['middle_01_' + S].head))[3] for S in 'lr'}
            low = U[:, 2].min(), V[pick][:, 2].min()
            print('%.2f s  hands l %.0f r %.0f mm from him | floor his %.0f %s hers %.0f %s | %s' % (t * T, reach['l'] * 1000, reach['r'] * 1000, low[0] * 1000, a_, low[1] * 1000, b_,
                  ', '.join('%s %.0f mm (%d)' % (g, w[1] * 1000, w[0]) for g, w in sorted(worst.items(), key=lambda q: -q[1][1])[:7]) or 'apart'))
