"""tk_game.py -- : the Tollkeeper as the other crewed mechs are: one FBX per detail level in Mecha/Exports on the full rig, plus marker
bones for the thrusters. It takes the finished meshes out of Mech01_Tollkeeper.blend; that file and its textures are not touched.

jet_1..5 are the organ pipes under its back, jet_6 and jet_7 burn inside the bells round its shins."""
import sys, os, time, json, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
import mkblend as mb, mkgame as mg
from tk_common import v3, unit, J
import tk_rig as RG
ART = os.path.join(os.path.dirname(W), 'Mecha')
OUT, SHORT = os.path.join(ART, 'Exports'), 'Tollkeeper'
t0 = time.time()
say = lambda *q: print('GAME', round(time.time() - t0), *q, flush=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, 'Blender', 'Mech01_Tollkeeper.blend'))

EXTRA = []
for x, dz in ((.40, .0), (.60, .12), (.78, .28), (-.40, .05), (-.60, .2)):                 # tk_torso.exhaust
    a, b = v3(x, 1.14, 5.72 + dz), v3(x * 1.02, 1.34, 5.46 + dz)
    EXTRA.append((f'jet_{len(EXTRA) + 1}', b, unit(b - a), 'chest'))
for s, S in ((1, 'L'), (-1, 'R')):
    EXTRA.append((f'jet_{len(EXTRA) + 1}', J['ank'] * v3(s, 1, 1) + v3(0, .02, .10), v3(0, .12, -1), f'shin_{S}'))
EXTRA.append(('spade_tip', RG.TAIL[5], unit(RG.TAIL[5] - RG.TAIL[4]), 'spade'))
BONES = [(n, h, t, p) for n, h, t, p, x, d in RG.bone_table()] + [(n, p, p + unit(d) * .3, b) for n, p, d, b in EXTRA]
have = {b[0] for b in BONES}
assert len(have) == len(BONES)

src = {l: [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(l)] for l in ('LOD0', 'LOD1', 'LOD2')}
glow = mb.read_img(os.path.join(ART, 'Textures', 'Mech01_Tollkeeper_B_Emissive.png'))[..., :3].max(-1)
sc = bpy.data.scenes.new('Export')
bpy.context.window.scene = sc
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = .01
R_ = Matrix.Rotation(math.radians(90), 3, 'Z')
arm = bpy.data.armatures.new('Armature')
rig = bpy.data.objects.new('Armature', arm)
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for n, h, t, p in BONES:
    e = arm.edit_bones.new(n)
    e.head, e.tail = R_ @ Vector(h) * 100, R_ @ Vector(t) * 100
    e.align_roll(Vector((0, 0, 1)))
    e.use_connect = False
    if p:
        e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
u = lambda p: [round(float(q), 3) for q in (-p[1] * 100, -p[0] * 100, p[2] * 100)]    # Unreal: X ahead, Y to the right, Z up, in cm
json.dump(dict(cylinders=sorted(RG.cylinders()), bones={n: dict(at=u(h), to=u(t), parent=p) for n, h, t, p in BONES}), open(os.path.join(OUT, f'SK_{SHORT}.json'), 'w'), indent=0)

mats = [bpy.data.materials.new(f'MI_{SHORT}_{q}') for q in ('Armour', 'Machinery', 'Glow')]
for lod, objs in src.items():
    obs = []
    for o in objs:
        d = o.copy()
        d.data = o.data.copy()
        d.modifiers.clear()
        d.parent = None
        d.matrix_world = Matrix()
        sc.collection.objects.link(d)
        me = d.data
        mg.stash_normals(me)
        idx = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', idx)
        # what shines in the texture has a slot of its own: the lantern and the three eyes
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get('uv', uv)
        st = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('loop_start', st)
        c = np.add.reduceat(uv.reshape(-1, 2), st, axis=0) / np.diff(np.append(st, len(me.loops)))[:, None]
        n = glow.shape[0]
        g = glow[np.clip((c[:, 1] * n).astype(int), 0, n - 1), np.clip((c[:, 0] * n).astype(int), 0, n - 1)]
        lit = (idx == 1) & (g > .30)
        idx[lit] = 2
        if lit.any():
            say(lod, d.name, 'glowing faces', int(lit.sum()))
        me.materials.clear()
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', idx)
        obs.append(d)
    j = mg.join(obs, f'SK_{SHORT}') if len(obs) > 1 else obs[0]
    j.name = j.data.name = f'SK_{SHORT}_{lod}'
    me = j.data
    a = me.attributes[mg.KEEP]
    cn = np.empty(len(me.loops) * 3, np.float32)
    a.data.foreach_get('vector', cn)
    me.transform(R_.to_4x4() @ Matrix.Scale(100, 4))
    a.data.foreach_set('vector', (cn.reshape(-1, 3) @ np.array(R_).T).astype(np.float32).ravel())
    mg.apply_normals(me)
    me.attributes.remove(me.attributes[mg.KEEP])
    miss = {g.name for g in j.vertex_groups} - have
    assert not miss, miss
    j.parent = rig
    j.modifiers.new('Armature', 'ARMATURE').object = rig
    for o in sc.objects:
        o.select_set(o in (j, rig))
    bpy.context.view_layer.objects.active = rig
    f = os.path.join(OUT, f'SK_{SHORT}_{lod}.fbx')
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type='FACE',
                             use_tspace=True, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.)
    say(lod, len(me.polygons), 'tris', len(me.vertices), 'verts', round(os.path.getsize(f) / 1e6, 1), 'MB', [round(x) for x in j.dimensions], [s.name for s in me.materials])
    bpy.data.objects.remove(j)
