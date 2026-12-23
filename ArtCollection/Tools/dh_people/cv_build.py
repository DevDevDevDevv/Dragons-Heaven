"""cv_build.py -- mesh <part> <parts> [names]    every piece as a skinned FBX on the short skeleton, Characters/Civilians/Exports/SK_Civ_<name>.fbx
                -- clips                          the clips, A_Civ_<name>.fbx, and civil.json: list of pieces, clip lengths and walking speeds
                -- pose <out.png> <clip@t;...> <piece+piece+...> [az,el]    a look at poses with clothes on"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy, numpy as np
from mathutils import Matrix, Vector
import mkblend as mb, ck, cv_kit, cv_hair, cv_head, cv_wear, cv_anim as CA, av_anim as A

ROOT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Characters', 'Civilians')
EXP = os.path.join(ROOT, 'Exports')
RM = np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])                       # a quarter turn: they face +X in the game
SLOT = dict(skin=1, hair=2, main=3, second=4, trim=5, bottom=6, leather=7, acc=8, brow=9, iris=10, white=11, line=12, lip=13)
FIXED = dict(ink='#2A2224', mouth='#5E2B29', metal='#9A968A', dark='#3A3634', gold='#D0A548', wood='#8A6440', sole='#3A302A', glass='#7FA7A8', paper='#EFE4C4')


def names():
    out = ['face_' + f for f in cv_head.FACES] + ['hair_' + h for h in cv_hair.STYLES]
    out += [f'beard_{k}_{f}' for k in ('full', 'goat') for f in cv_head.FACES if f[0] == 'm']
    for t in cv_wear.TOPS:
        for c in (('f',) if t == 'wrap' else ('f', 'm', 's') if t in ('shirt', 'tunic', 'robe', 'vest') else ('f', 'm')):
            out.append(f'top_{t}_{c}')
    out += ['legs_' + q for q in ('trousers', 'sarouel', 'work', 'slim', 'skirt', 'midi', 'robe', 'sandals')]
    return out + ['gear_' + g for g in cv_wear.GEAR + ('crate', 'glasses', 'earrings')]


def belly(P):
    """the well-fed: the same clothes pushed out round the waist"""
    for p in P:
        V = p.done().V
        x, y, z = V.T
        k = np.exp(-((z - 1.085) / .130) ** 2) * (np.abs(x) < .24)
        r = np.maximum(np.hypot(x, y - .01), 1e-4)
        front = np.clip(-(y - .01) / r, 0, 1)
        d = k * (.018 + .052 * front ** 1.5) * np.clip(r / .10, 0, 1)
        arm = sum((w for b, w in p.W.items() if b.startswith(('upperarm', 'lowerarm', 'hand', 'clav'))), np.zeros(len(V)))
        d = d * (1 - np.clip(arm * 1.6, 0, 1))
        p.V = V + np.stack([x / r * d, (y - .01) / r * d, 0 * d], 1)
    return P


def crowd_piece(n):
    if n.startswith('top_') and n.endswith('_s'):
        return belly(cv_kit.piece(n[:-1] + 'm'))
    n, _, lod = n.partition('@')
    return cv_kit.piece(n, int(lod or 0))


def armature(name, M=RM, k=100.):
    ob = bpy.data.objects.new(name, bpy.data.armatures.new(name))
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    M = Matrix(M.tolist())
    for n, h, t, p in CA.bones():
        e = ob.data.edit_bones.new(n)
        e.head, e.tail = M @ Vector(h) * k, M @ Vector(t) * k
        e.align_roll(Vector((0, 0, 1)) if abs((e.tail - e.head).normalized().z) < .95 else Vector(M @ Vector((0, -1, 0))))
        if p:
            e.parent = ob.data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def shade(p):
    """how hollow the surface is round each vertex: folds and creases are painted darker, crests a touch lighter"""
    V, N = p.V, p.normals()
    key = np.unique(np.round(V * 2e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    E = np.concatenate([p.F[:, [0, 1]], p.F[:, [1, 2]], p.F[:, [2, 3]], p.F[:, [3, 0]]])
    E = E[E[:, 0] != E[:, 1]]
    a, b = np.concatenate([E, E[:, ::-1]]).T
    d = V[b] - V[a]
    l = np.linalg.norm(d, axis=1)
    c = np.sum(d * N[a], 1) / np.maximum(l, 1e-4)
    m = key.max() + 1
    s, w = np.bincount(key[a], c, m), np.bincount(key[a], minlength=m)
    c = (s / np.maximum(w, 1))
    for _ in range(2):
        s = np.bincount(key[a], c[key[b]], m)
        c = .4 * c + .6 * s / np.maximum(w, 1)
    return np.clip(1 - 1.5 * np.clip(c - .03, 0, .3), .60, 1.)[key]


def mesh(n, M=RM, k=100.):
    P = [p for p in crowd_piece(n)]
    V, NN, F, UV, CO, off = [], [], [], [], [], 0
    keys = sorted({q for p in P for q in p.morph}) if n.startswith(('face_', 'beard_')) and k > 1 else []
    MO = {q: [] for q in keys}
    W = {}
    total = sum(len(p.V) for p in P)
    for p in P:
        f, c = ck.tris(p.F)
        q = p.F[f[:, None], c]
        ok = np.linalg.norm(np.cross(p.V[q[:, 1]] - p.V[q[:, 0]], p.V[q[:, 2]] - p.V[q[:, 0]]), axis=1) > 1e-10
        f, c, q = f[ok], c[ok], q[ok]
        mats = p.M[f]
        sh = shade(p) if p.name.split('_')[0] not in ('eyew', 'iris', 'lash', 'brow', 'mouth') else np.ones(len(p.V))
        uv = p.C[f[:, None], c].copy()
        col = np.ones((len(q), 3, 4))
        for m in np.unique(mats):
            i = mats == m
            if m in SLOT:
                col[i, :, :3] = sh[q[i]][..., None]
                col[i, :, 3] = SLOT[m] / 25.
            else:
                col[i, :, :3] = np.array(mb.hexlin(FIXED[m])) * sh[q[i]][..., None]
                col[i, :, 3] = 0.
            if m == 'iris':
                v = p.V[q[i]]
                for s in (1, -1):
                    j = np.sign(v[:, :, 0].mean(1)) == s
                    if j.any():
                        w = v[j]
                        lo, hi = w.reshape(-1, 3).min(0), w.reshape(-1, 3).max(0)
                        t = (w - lo) / (hi - lo)
                        o = np.nonzero(i)[0][j]
                        uv[o] = np.stack([t[..., 0], t[..., 2]], -1)
            if m == 'skin' and n.startswith('face_'):                      # a breath of red on the cheeks, the nose and the ears
                v = p.V[q[i]]
                r = np.exp(-((np.abs(v[..., 0]) - .043) / .017) ** 2 - ((v[..., 2] - 1.532) / .012) ** 2) * (v[..., 1] < 0) + .8 * np.exp(-((np.abs(v[..., 0]) - .085) / .010) ** 2) * (np.abs(v[..., 2] - 1.55) < .03)
                col[i, :, 1] *= 1 - .20 * np.clip(r, 0, 1)
                col[i, :, 2] *= 1 - .22 * np.clip(r, 0, 1)
        for g in keys:
            v = p.morph.get(g)
            assert v is None or v.shape == p.V.shape, (n, p.name, g)
            MO[g].append(p.V if v is None else v)
        V.append(p.V), NN.append(p.normals()), F.append(q + off), UV.append(uv), CO.append(col)
        assert p.W, n + ' ' + p.name + ' has no weights'
        for b, w in p.W.items():
            W.setdefault(CA.to(b), np.zeros(total))[off:off + len(p.V)] += w
        off += len(p.V)
    V, NN, F, UV, CO = map(np.concatenate, (V, NN, F, UV, CO))
    used = np.unique(F)
    new = np.full(total, -1)
    new[used] = np.arange(len(used))
    me = bpy.data.meshes.new(n)
    me.from_pydata((V[used] @ M.T * k).tolist(), [], new[F].tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV.reshape(-1, 2).astype(np.float32).ravel())
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    ca.data.foreach_set('color', np.clip(CO, 0, 1).reshape(-1, 4).astype(np.float32).ravel())
    me.materials.append(bpy.data.materials.get('Civil') or bpy.data.materials.new('Civil'))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.normals_split_custom_set((NN[F] @ M.T).reshape(-1, 3).tolist())
    ob = bpy.data.objects.new('SK_Civ_' + n, me)
    bpy.context.scene.collection.objects.link(ob)
    if keys:
        ob.shape_key_add(name='Basis', from_mix=False)
        for q in keys:
            v = np.concatenate(MO[q])[used]
            if np.abs(v - V[used]).max() > 2e-5:
                ob.shape_key_add(name=q, from_mix=False).data.foreach_set('co', (v @ M.T * k).astype(np.float32).ravel())
    tot = sum(W.values())[used]
    assert tot.min() > .2, n + ' weak weights'
    for b, w in W.items():
        q = np.round(w[used] / tot, 3)
        if q.max() < .004:
            continue
        g = ob.vertex_groups.new(name=b)
        for val in np.unique(q[q > .004]):
            g.add(np.nonzero(q == val)[0].tolist(), float(val), 'REPLACE')
    return ob


def fbx(path, obs, **kw):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1., **kw)


def main(a):
    mb.reset()
    os.makedirs(EXP, exist_ok=True)
    sc = bpy.context.scene
    if a[0] == 'pose':
        rig = armature('Rig', np.eye(3), 1.)
        obs = []
        for i, q in enumerate(a[2].split(';')):
            c, t = q.split('@')
            r = armature('Rig%d' % i, np.eye(3), 1.)
            for n in (a[3].split(';')[i % len(a[3].split(';'))]).split('+'):
                o = mesh(n, np.eye(3), 1.)
                o.data.materials.clear()
                o.parent = r
                o.modifiers.new('Armature', 'ARMATURE').object = r
            A.apply(r, CA.short(CA.CLIPS[c][0](float(t))))
            r.location.x = i * 1.0
            obs.append(r)
        bpy.data.objects.remove(rig)
        mb.workbench(cavity=True)
        N = len(obs)
        v = [tuple(map(float, q.split(','))) for q in (a[4].split('/') if len(a) > 4 else ['-25,4'])]
        w = min(1900, 380 * N)
        mb.sheet(a[1], views=v, size=(w, int(w * 2.1 / N)), target=((N - 1) / 2, 0, .95), scale=max(N, 2.1), cols=1)
        return
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
    if a[0] == 'mesh':
        todo = a[3].split(',') if len(a) > 3 else [q for n in names()[int(a[1])::int(a[2])] for q in ([n] + ['%s@%d' % (n, i) for i in (1, 2, 3)] if n[:5] == 'face_' else [n])]
        arm = armature('Armature')
        for n in todo:
            o = mesh(n)
            o.parent = arm
            o.modifiers.new('Armature', 'ARMATURE').object = arm
            fbx(os.path.join(EXP, f'SK_Civ_{n.replace("@", "_L")}.fbx'), [arm, o], object_types={'ARMATURE', 'MESH'}, bake_anim=False, mesh_smooth_type='FACE', use_tspace=False, colors_type='SRGB')
            print('PIECE', n, len(o.data.polygons), flush=True)
            bpy.data.objects.remove(o)
    else:
        arm = armature('Armature')
        arm.animation_data_create()
        sc.render.fps = 30
        info = {}
        for n, (f, T) in CA.CLIPS.items():
            act = bpy.data.actions.new('A_Civ_' + n)
            arm.animation_data.action = act
            N = int(round(T * 30))
            last = {}
            for i in range(N + 1):
                A.apply(arm, CA.short(f((i % N) / N)), Matrix(RM.tolist()), 100., i, last)
            if hasattr(arm.animation_data, 'action_slot') and act.slots:
                arm.animation_data.action_slot = act.slots[0]
            sc.frame_start, sc.frame_end = 0, N
            fbx(os.path.join(EXP, f'A_Civ_{n}.fbx'), [arm], object_types={'ARMATURE'}, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.)
            info[n] = dict(length=N / 30, speed=CA.SPEED.get(n, (0,))[0])
            print('CLIP', n, N, flush=True)
        json.dump(dict(pieces=names(), clips=info), open(os.path.join(ROOT, 'civil.json'), 'w'), indent=1)


main(sys.argv[sys.argv.index('--') + 1:])
