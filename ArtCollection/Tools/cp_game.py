"""cp_game.py -- <workdir> <texture size> : the parts that can be fitted to the Castellan, as static meshes with one pair of textures.
Bake and paint first: mx_bake.py cp <workdir> 2048, mx_paint.py cp <workdir> 2048. Each mesh has its origin on the bone it hangs on."""
import sys, os, pickle, math, json
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
import mkblend as mb, mkvis, mkgame as mg
import cp_model as MD, cp_rig as RG
wd, size = sys.argv[sys.argv.index('--') + 1:][:2]
size = int(size)
ROOT = os.path.join(os.path.dirname(W), 'Mecha')
SRC = os.path.join(wd, 'tex')
T = {k: {q: os.path.join(ROOT, 'Textures', f'{MD.NAME}_{k}_{q}.png') for q in ('BaseColor', 'ORM', 'Normal')} for k in 'AB'}
D = pickle.load(open(os.path.join(wd, 'layout.pkl'), 'rb'))
mb.reset()
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = .01
for k in 'AB':
    mg.reduce(f'{SRC}/{k}_base.png', T[k]['BaseColor'], size, True)
    mg.reduce(f'{SRC}/{k}_orm.png', T[k]['ORM'], size, False)
m = MD.make('MASTER')
m.chart_k = D['chart_k']
objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'])
for ob in objs.values():
    mg.triangulate(ob)
mg.bake_normals(list(objs.values()), {k: f'{SRC}/{k}_objn.png' for k in 'AB'}, {k: T[k]['Normal'] for k in 'AB'}, size, spp=4)
for ob in objs.values():
    bpy.data.objects.remove(ob)
m = MD.make('LOD0')
m.chart_k = D['chart_k']
bone_of = {o: b for o, g, b in m.parts}
objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'], suffix='_g')
HEAD = {b[0]: Vector(b[1]) for b in RG.bones()}
mats = [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ('MI_Fit_Armour', 'MI_Fit_Machinery')]
R_ = Matrix.Rotation(math.radians(90), 4, 'Z')
out = {}
for n, ob in objs.items():
    b = bone_of[n]
    mg.triangulate(ob)
    mg.assign(ob, mats)
    me = ob.data
    M = R_ @ Matrix.Scale(100, 4) @ Matrix.Translation(-HEAD[b])
    cn = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get('vector', cn)
    me.transform(M)
    me.normals_split_custom_set((cn.reshape(-1, 3) @ np.array(R_.to_3x3()).T).tolist())
    if mg.KEEP in me.attributes:
        me.attributes.remove(me.attributes[mg.KEEP])
    ob.parent = None
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    ob.matrix_world = Matrix()
    name = 'SM_DH_Fit_' + n.replace('__', '_')
    ob.name = me.name = name
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(ROOT, 'Exports', name + '.fbx'), use_selection=True, object_types={'MESH'}, bake_anim=False, mesh_smooth_type='FACE', use_tspace=True, path_mode='STRIP',
                             apply_unit_scale=True, global_scale=1.)
    out.setdefault(n.split('__')[0], []).append(dict(mesh=name, bone=b))
    print('FIT', name, b, len(me.polygons), flush=True)
json.dump(out, open(os.path.join(ROOT, 'Exports', 'Castellan_Parts.json'), 'w'), indent=1)
