"""av_build.py : assembles the character in Blender: one mesh, five materials, skeleton, weights, face shapes.
  -- look <workdir> <out.png> <w> <h> <spp> "az,el,x,y,z,scale[;...]" [pose]   textured studio pictures
  -- pack <workdir> <texture size>                                          game files: textures, .blend, FBX with three detail levels"""
import sys, os, time, pickle, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
import ck, mkblend as mb, mkgame as mg, tk_look as tl
import av_rig as RG
t0 = time.time()
say = lambda *q: print('BUILD', round(time.time() - t0), *q, flush=True)
NAME, SHORT = 'Character01_Avocet', 'Avocet'
SLOTS = ['Skin', 'Hair', 'Eyes', 'Cloth', 'Gear']
MORPHS = ['blink', 'open', 'smile', 'brow', 'look_l', 'look_r', 'look_u', 'look_d']
MODS = ('av_head', 'av_hair', 'av_body', 'av_gear')             # the modules that make the parts, in order
ATLAS = dict(Skin='A', Hair='A', Eyes='A', Cloth='B', Gear='B')        # which texture set each material reads
CLIPS = True                                                         # make and export the animation clips with the model
PAINT = 'av_paint.py'
# another character on the same skeleton sets these and calls main(): see tp_build.py


def slot(p):
    return 'Eyes' if p.mat == 'eye' else {'Head': 'Skin', 'Hair': 'Hair', 'Cloth': 'Cloth', 'Gear': 'Gear'}[p.group]


def parts(res=1.):
    import importlib, av_body
    ck.RES = res
    av_body.SURF.clear()
    P = [ck.outward(p.done()) for m in MODS for p in importlib.import_module(m).build()]
    seen = {}
    for p in P:
        k = seen[p.name] = seen.get(p.name, 0) + 1
        if k > 1:
            p.name += '_x%d' % k
    return P


def mesh(P, UV, name, M=None, k=1.):
    """everything in one object"""
    M = np.eye(3) if M is None else np.asarray(M)
    V, N, F, T, S = [], [], [], [], []
    W_, off = {}, 0
    total = sum(len(p.V) for p in P)
    sh = {m: [] for m in MORPHS}
    for p in P:
        f, c = ck.tris(p.F)
        F.append(p.F[f[:, None], c] + off)
        T.append(UV[p.name][f[:, None], c])
        S += [SLOTS.index(slot(p))] * len(f)
        V.append(p.V)
        N.append(p.normals())
        assert p.W, p.name + ' has no weights'
        for b, w in p.W.items():
            W_.setdefault(b, np.zeros(total))[off:off + len(p.V)] += w
        for m in MORPHS:
            sh[m].append(p.morph.get(m, p.V))
        off += len(p.V)
    V, N, F, T = np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(T)
    used = np.unique(F)
    new = np.full(total, -1)
    new[used] = np.arange(len(used))
    F = new[F]
    tf = lambda X: (X[used] @ M.T * k)
    me = bpy.data.meshes.new(name)
    me.from_pydata(tf(V).tolist(), [], F.tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', T.reshape(-1, 2).astype(np.float32).ravel())
    me.polygons.foreach_set('material_index', S)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.normals_split_custom_set(((N[used] @ M.T)[F]).reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    tot = sum(W_.values())[used]
    assert tot.min() > .2, 'weak weights'
    for b, w in W_.items():
        w = w[used] / tot
        g = ob.vertex_groups.new(name=b)
        q = np.round(w, 3)
        for val in np.unique(q[q > .004]):
            g.add(np.nonzero(q == val)[0].tolist(), float(val), 'REPLACE')
    ob.shape_key_add(name='Basis')
    for m in MORPHS:
        X = np.concatenate(sh[m])
        if np.abs(X - V).max() > 1e-5:
            kb = ob.shape_key_add(name=m)
            kb.data.foreach_set('co', tf(X).astype(np.float32).ravel())
            kb.value = 0
    return ob


def armature(name, M=None, k=1.):
    M = Matrix.Identity(3) if M is None else M
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in RG.bones():
        e = arm.edit_bones.new(n)
        e.head, e.tail = M @ Vector(h) * k, M @ Vector(t) * k
        e.align_roll(Vector((0, 0, 1)) if abs((e.tail - e.head).normalized().z) < .95 else Vector(M @ Vector((0, -1, 0))))
        if p:
            e.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    ob.show_in_front = True
    return ob


def bind(ob, rig):
    miss = {g.name for g in ob.vertex_groups} - {b.name for b in rig.data.bones}
    assert not miss, miss
    ob.parent = rig
    ob.modifiers.new('Armature', 'ARMATURE').object = rig


def lower(ob, ratio, name):
    """a lighter copy: collapse edges, then take the shading normals over from the full model.
    The head stays whole: its drawn features float a fraction of a millimetre over the skin, and collapsing edges there would push one through the other."""
    import bmesh
    keep = {SLOTS.index(s) for s in ('Skin', 'Eyes') if s in SLOTS}

    def piece(nm, head):
        o = ob.copy()
        o.data = ob.data.copy()
        o.name = o.data.name = nm
        bpy.context.scene.collection.objects.link(o)
        o.modifiers.clear()
        o.shape_key_clear()
        o.parent = None
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index in keep) != head], context='FACES')
        bm.to_mesh(o.data)
        bm.free()
        return o

    def pick(*obs):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
    d, h = piece(name, False), piece(name + '_head', True) if keep else None
    pick(d)
    m = d.modifiers.new('D', 'DECIMATE')
    m.ratio = ratio
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='D')
    t = d.modifiers.new('N', 'DATA_TRANSFER')
    src = piece(name + '_src', False)
    t.object = src
    t.use_loop_data = True
    t.data_types_loops = {'CUSTOM_NORMAL'}
    t.loop_mapping = 'NEAREST_POLYNOR'
    bpy.ops.object.modifier_apply(modifier='N')
    bpy.data.objects.remove(src)
    if h:
        pick(d, h)
        bpy.ops.object.join()
    return d


def materials(T):
    out = []
    for s in SLOTS:
        m = mg.game_material(f'MI_{SHORT}_{s}', T[ATLAS[s]])
        m.use_backface_culling = True
        out.append(m)
    return out


def main(a):
    mode, wd = a[:2]
    UV = pickle.load(open(os.path.join(wd, 'uv.pkl'), 'rb'))
    TD = os.path.join(wd, 'tex')
    mb.reset()
    P = parts()
    if mode == 'look':
        ob = mesh(P, UV, SHORT)
        for m in materials({k: dict(BaseColor=f'{TD}/{k}_base.png', ORM=f'{TD}/{k}_orm.png', Normal=f'{TD}/{k}_normal.png') for k in 'AB'}):
            ob.data.materials.append(m)
        say('tris', len(ob.data.polygons))
        out, w, h, spp, views = a[2], int(a[3]), int(a[4]), int(a[5]), a[6]
        if len(a) > 7:
            import av_anim
            rig = armature('Rig')
            bind(ob, rig)
        tl.studio('hero')
        for l in [o for o in bpy.data.objects if o.type == 'LIGHT']:            # the studio is built for vehicles: bring the lamps in
            l.location *= .24
            l.data.energy *= .24 ** 2
            l.data.size *= .24
            l.location.z += .6
        tl.cycles(spp)
        ims = []
        for q in (a[7].split(';') if len(a) > 7 else [None]):
            if q:
                av_anim.still(rig, ob, q)
            for v in views.split(';'):
                az, el, x, y, z, s = map(float, v.split(','))
                tl.camera(az, el, (x, y, z), s)
                tl.shot(out + '.t.png', w, h)
                ims.append(mb.read_img(out + '.t.png'))
        os.remove(out + '.t.png')
        mb.write_img(out, np.concatenate(ims, 1))
        say('picture', out)
    else:
        size = int(a[2])
        ROOT = os.path.join(os.path.dirname(W), 'Characters')
        for d in ('Textures', 'Blender', 'Exports', 'Renders'):
            os.makedirs(os.path.join(ROOT, d), exist_ok=True)
        T = {k: {q: os.path.join(ROOT, 'Textures', f'{NAME}_{k}_{q}.png') for q in ('BaseColor', 'ORM', 'Normal')} for k in 'AB'}
        for k in 'AB':
            for q, s in (('BaseColor', 'base'), ('ORM', 'orm'), ('Normal', 'normal')):
                mg.reduce(f'{TD}/{k}_{s}.png', T[k][q], size, q == 'BaseColor')
        ms = materials(T)
        rig = armature(SHORT + '_Rig')
        L0 = mesh(P, UV, f'SK_{SHORT}_LOD0')
        for m in ms:
            L0.data.materials.append(m)
        objs = [L0, lower(L0, .48, f'SK_{SHORT}_LOD1'), lower(L0, .20, f'SK_{SHORT}_LOD2')]
        sc = bpy.context.scene
        for i, o in enumerate(objs):
            c = bpy.data.collections.new(f'{SHORT}_LOD{i}')
            sc.collection.children.link(c)
            sc.collection.objects.unlink(o)
            c.objects.link(o)
            bind(o, rig)
            c.hide_viewport = c.hide_render = i > 0
            say('LOD', i, len(o.data.polygons), 'tris')
        if CLIPS:
            import av_anim
            acts = av_anim.clips(rig)
        tl.studio('hero')
        tl.camera(-28, 5, (0, 0, .9), 2.1)
        path = os.path.join(ROOT, 'Blender', NAME + '.blend')
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile()
        if os.path.exists(path + '1'):
            os.remove(path + '1')
        say('saved', path)
        # ---- FBX: centimetres, facing +X
        sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
        RM = Matrix.Rotation(math.radians(90), 3, 'Z')
        rig.name = 'old'
        arm = armature('Armature', RM, 100.)
        opt = dict(use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.)

        def export(f, obs, **kw):
            for o in bpy.context.selected_objects:
                o.select_set(False)
            for o in obs:
                o.hide_set(False)
                o.select_set(True)
            bpy.context.view_layer.objects.active = arm
            f = os.path.join(ROOT, 'Exports', f)
            bpy.ops.export_scene.fbx(filepath=f, **opt, **kw)
            say('FBX', os.path.basename(f), round(os.path.getsize(f) / 1e6, 1), 'MB')
        X0 = mesh(P, UV, f'SK_{SHORT}_x', np.array(RM), 100.)
        for m in ms:
            X0.data.materials.append(m)
        for i, r in enumerate((None, .48, .20)):
            o = X0 if r is None else lower(X0, r, f'SK_{SHORT}_x{i}')
            bind(o, arm)
            export(f'SK_{SHORT}_LOD{i}.fbx', [arm, o], object_types={'ARMATURE', 'MESH'}, bake_anim=False, mesh_smooth_type='FACE', use_tspace=False)
            if r is None:
                o.hide_render = True
            else:
                bpy.data.objects.remove(o)
        for n, (act, f0, f1) in (av_anim.clips(arm, RM, 100., 'X_').items() if CLIPS else ()):
            arm.animation_data.action = act
            if hasattr(arm.animation_data, 'action_slot') and act.slots:
                arm.animation_data.action_slot = act.slots[0]
            sc.frame_start, sc.frame_end = f0, f1
            export(f'A_{SHORT}_{n}.fbx', [arm], object_types={'ARMATURE'}, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                   bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.)


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
