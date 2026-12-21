"""hv_pack.py -- <prefix> <workdir> <texture size> : game asset. Detail levels with tangent normals, skeleton, organised .blend and one FBX per level"""
import sys, os, time, pickle, importlib, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
import mkblend as mb, mkvis, mkgame as mg, tk_look as tl
pre, wd, size = sys.argv[sys.argv.index('--') + 1:][:3]
size = int(size)
MD, RG = importlib.import_module(pre + '_model'), importlib.import_module(pre + '_rig')
NAME, SHORT = MD.NAME, MD.SHORT
ROOT = os.path.join(os.path.dirname(W), 'Vehicles')
TEX, SRC = os.path.join(ROOT, 'Textures'), os.path.join(wd, 'tex')
t0 = time.time()
say = lambda *q: print('PACK', round(time.time() - t0), *q, flush=True)
LN = [k for k in MD.LODS if k != 'MASTER']
D = pickle.load(open(os.path.join(wd, 'layout.pkl'), 'rb'))
mb.reset()
sc = bpy.context.scene
T = {k: {q: os.path.join(TEX, f'{NAME}_{k}_{q}.png') for q in ('BaseColor', 'ORM', 'Normal')} for k in 'AB'}
T['B']['Emissive'] = os.path.join(TEX, f'{NAME}_B_Emissive.png')
for k in 'AB':
    mg.reduce(f'{SRC}/{k}_base.png', T[k]['BaseColor'], size, True)
    mg.reduce(f'{SRC}/{k}_orm.png', T[k]['ORM'], size, False)
mg.emissive(f'{SRC}/B_base.png', f'{SRC}/B_emit.png', f'{wd}/em.png')
mg.reduce(f'{wd}/em.png', T['B']['Emissive'], size, True)


def armature(name, M=None, k=1.):
    M = Matrix.Identity(3) if M is None else M
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in RG.bones():
        e = arm.edit_bones.new(n)
        e.head, e.tail = M @ Vector(h) * k, M @ Vector(t) * k
        e.align_roll(Vector((0, 0, 1)))
        e.use_connect = False
        if p:
            e.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    ob.show_in_front = True
    return ob


rig = armature(SHORT + '_Rig')
L, mats = {}, None
for lod in LN:
    coll = bpy.data.collections.new(f'{SHORT}_{lod}')
    sc.collection.children.link(coll)
    m = MD.make(lod)
    m.chart_k = D['chart_k']
    objs = mb.build(m, coll=coll, tex=4096, pad_px=4, layout=D['layout'], suffix='_' + lod)
    vis = mkvis.rigid_visibility(objs, m, rays=32, grow=1 if lod == 'LOD0' else 0)
    for n, ob in objs.items():
        ob.data.attributes.new('hidden', 'INT', 'FACE').data.foreach_set('value', (~vis[n]).astype(np.int32))
        mg.triangulate(ob)
    obs = list(objs.values())
    if lod == 'LOD0':                       # one normal map set: shading normals are the true surface's on every level
        mg.bake_normals(obs, {k: f'{SRC}/{k}_objn.png' for k in 'AB'}, {k: T[k]['Normal'] for k in 'AB'}, size, spp=4)
        mats = [mg.game_material(f'MI_{SHORT}_Armour', T['A']), mg.game_material(f'MI_{SHORT}_Machinery', T['B'])]
    for ob in obs:
        mg.delete_faces(ob, mg.face_attr(ob.data, 'hidden') == 1)
        mg.assign(ob, mats)
    if lod != 'LOD0':
        obs = [mg.join(obs, f'SK_{SHORT}_{lod}')]
    for ob in obs:
        mg.finish_normals(ob)
        ob.parent = rig
        ob.modifiers.new('Armature', 'ARMATURE').object = rig
        miss = {g.name for g in ob.vertex_groups} - {b.name for b in rig.data.bones}
        assert not miss, miss
    L[lod] = obs
    say(lod, sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons), 'tris')

# ---- FBX: centimetres, nose along +X, so it stands right in Unreal with no correction
path = os.path.join(ROOT, 'Blender', NAME + '.blend')
for lod, obs in L.items():
    if lod != 'LOD0':
        sc.collection.children[f'{SHORT}_{lod}'].hide_viewport = sc.collection.children[f'{SHORT}_{lod}'].hide_render = True
tl.studio('hero')
tl.camera(-34, 10, (0, -1.2, 1.8), 12.6)
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
for q in (path + '1',):
    if os.path.exists(q):
        os.remove(q)
say('saved', path)
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = .01
R = Matrix.Rotation(math.radians(90), 3, 'Z')
rig.name = 'old'
new = armature('Armature', R, 100.)
for lod, obs in L.items():
    sc.collection.children[f'{SHORT}_{lod}'].hide_viewport = False
    ex = []
    for o in obs:
        d = o.copy()
        d.data = o.data.copy()
        sc.collection.objects.link(d)
        mg.stash_normals(d.data)
        d.parent = None
        d.modifiers.clear()
        d.data.transform(R.to_4x4() @ Matrix.Scale(100, 4))
        a = d.data.attributes[mg.KEEP]
        cn = np.empty(len(d.data.loops) * 3, np.float32)
        a.data.foreach_get('vector', cn)
        a.data.foreach_set('vector', (cn.reshape(-1, 3) @ np.array(R).T).astype(np.float32).ravel())
        mg.finish_normals(d)
        ex.append(d)
    j = mg.join(ex, f'SK_{SHORT}') if len(ex) > 1 else ex[0]
    if mg.KEEP in j.data.attributes:
        j.data.attributes.remove(j.data.attributes[mg.KEEP])
    j.name = j.data.name = f'SK_{SHORT}_x'
    j.parent = new
    j.modifiers.new('Armature', 'ARMATURE').object = new
    for o in bpy.context.selected_objects:
        o.select_set(False)
    j.select_set(True)
    new.select_set(True)
    bpy.context.view_layer.objects.active = new
    f = os.path.join(ROOT, 'Exports', f'SK_{SHORT}_{lod}.fbx')
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type='FACE', use_tspace=True,
                             use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.)
    say('FBX', f, round(os.path.getsize(f) / 1e6, 1), 'MB')
    bpy.data.objects.remove(j)
