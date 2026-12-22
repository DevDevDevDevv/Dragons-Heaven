"""mx_pack.py -- <prefix> <workdir> <texture size> : the finished Blender file of a crewed mech.

One object per component, each with its origin on its own joint and hung rigidly on that joint's bone; collections by component with
armour and mechanics apart; PBR textures with a tangent-space normal map; rig with self-aiming hydraulics; the pilot; entry and exit actions."""
import sys, os, time, pickle, importlib, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
import mkblend as mb, mkgame as mg, tk_look as tl, mechpose as mp, mx_mat as mm, mx_anim as ma
pre, wd, size = sys.argv[sys.argv.index('--') + 1:][:3]
size = int(size)
MD, RG, C = (importlib.import_module(pre + s) for s in ('_model', '_rig', '_common'))
NAME, SHORT = MD.NAME, MD.SHORT
ROOT = os.path.join(os.path.dirname(W), getattr(MD, 'FOLDER', 'Mecha'))
TEX, SRC = os.path.join(ROOT, 'Textures'), os.path.join(wd, 'tex')
os.makedirs(TEX, exist_ok=True)
os.makedirs(os.path.join(ROOT, 'Blender'), exist_ok=True)
t0 = time.time()
say = lambda *q: print('PACK', round(time.time() - t0), *q, flush=True)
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

# ---------------------------------------------------------------- geometry, built as it was baked, then brought back to rest
BONES = RG.bones()
m = MD.make()
Wb = mp.apply(m, BONES, C.CYL, RG.POSES['board'], getattr(RG, 'IK', ()))
bone_of = {}
for o, g, b in m.parts:
    bone_of.setdefault(o, set()).add(b if isinstance(b, str) else None)
bad = {o: b for o, b in bone_of.items() if len(b) != 1 or None in b}
assert not bad, bad
bone_of = {o: next(iter(b)) for o, b in bone_of.items()}
m.chart_k = D['chart_k']
work = bpy.data.collections.new('work')
sc.collection.children.link(work)
objs = mb.build(m, coll=work, tex=4096, pad_px=4, layout=D['layout'])
for n, ob in objs.items():
    ob.data.attributes.new('hidden', 'INT', 'FACE').data.foreach_set('value', (~D['vis'][n]).astype(np.int32))
    mg.triangulate(ob)
mg.bake_normals(list(objs.values()), {k: f'{SRC}/{k}_objn.png' for k in 'AB'}, {k: T[k]['Normal'] for k in 'AB'}, size, spp=4)
mats = [mg.game_material(f'M_{SHORT}_Armour', T['A']), mg.game_material(f'M_{SHORT}_Machinery', T['B'])]
for mt in mats:
    mt.use_backface_culling = False
HEAD = {n: Vector(h) for n, h, t, p in BONES}
glass = mm.glass(f'M_{SHORT}_Glass')
tris = 0
for n, ob in objs.items():
    mg.delete_faces(ob, mg.face_attr(ob.data, 'hidden') == 1)
    mg.assign(ob, mats)
    if 'Glass' in n:
        ob.data.materials.clear()
        ob.data.materials.append(glass)
        ob.data.polygons.foreach_set('material_index', np.zeros(len(ob.data.polygons), np.int32))
    # back from the boarding pose to rest, and the origin onto the joint
    b = bone_of[n]
    M = Matrix.Translation(-HEAD[b]) @ Matrix(np.linalg.inv(Wb[b]).tolist())
    me = ob.data
    cn = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get('vector', cn)
    me.transform(M)
    me.normals_split_custom_set((cn.reshape(-1, 3) @ np.array(M.to_3x3()).T).tolist())
    if mg.KEEP in me.attributes:
        me.attributes.remove(me.attributes[mg.KEEP])
    tris += len(me.polygons)
say('geometry', tris, 'triangles in', len(objs), 'objects')

# ---------------------------------------------------------------- rig
arm = bpy.data.armatures.new(SHORT + '_Rig')
rig = bpy.data.objects.new(SHORT + '_Rig', arm)
top = bpy.data.collections.new(NAME)
sc.collection.children.link(top)
top.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for n, h, t, p in BONES:
    e = arm.edit_bones.new(n)
    e.head, e.tail = Vector(h), Vector(t)
    e.align_roll(Vector((0, 0, 1)))
    e.use_connect = False
    if p:
        e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
arm.display_type = 'STICK'
rig.show_in_front = True
groups = {}
for n, h, t, p in BONES:
    g = 'Hydraulics' if n.startswith('hyd_') else 'Access' if n in getattr(RG, 'ACCESS_BONES', ()) else 'Controls' if n.startswith('ik_') else 'Body'
    if g not in groups:
        groups[g] = arm.collections.new(g)
    groups[g].assign(arm.bones[n])
if 'Hydraulics' in groups:
    groups['Hydraulics'].is_visible = False
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
for n in C.CYL:
    for s, o in (('a', 'b'), ('b', 'a')):
        c = rig.pose.bones[f'hyd_{n}_{s}'].constraints.new('DAMPED_TRACK')
        c.name, c.target, c.subtarget, c.track_axis = 'Aim at the other half', rig, f'hyd_{n}_{o}', 'TRACK_Y'
for ik in getattr(RG, 'IK', ()):
    up, lo, end, on = ik[:4]
    # the tip of the lower bone is the joint itself, so a plain two-bone chain solves to the rest pose when nothing has moved
    c = rig.pose.bones[lo].constraints.new('IK')
    c.name, c.target, c.subtarget, c.chain_count, c.use_stretch = 'Hold ' + on, rig, on, 2, False
    if len(ik) > 5:
        c.pole_target, c.pole_subtarget = rig, ik[5]
        ub, lb = arm.bones[up], arm.bones[lo]
        a0, a1 = ub.head_local, ub.tail_local
        w_ = (lb.tail_local - a0).cross(arm.bones[ik[5]].head_local - a0).cross(a1 - a0)
        xa = ub.matrix_local.to_3x3().col[0]
        ang = xa.angle(w_)
        c.pole_angle = -ang if xa.cross(w_).dot(a1 - a0) > 0 else ang
    if len(ik) > 4:
        for t_, c_ in ik[4]:
            c = rig.pose.bones[t_].constraints.new('COPY_ROTATION')
            c.name, c.target, c.subtarget = 'Follows ' + c_, rig, c_

# ---------------------------------------------------------------- collections
COMP = [('Head', 'Head_and_Sensors'), ('Torso', 'Torso'), ('Arms', 'Arms'), ('Legs', 'Legs'), ('Weapons', 'Weapons'), ('Cockpit', 'Cockpit'), ('Armor', 'Armor'), ('Internals', 'Mechanical_Internals')]
CO = {}
for i, (k, title) in enumerate(COMP):
    c = bpy.data.collections.new(f'{SHORT}_{i + 1}_{title}')
    top.children.link(c)
    CO[k] = c
    c.color_tag = f'COLOR_0{i + 1}'


def sub(k, what):
    n = f'{CO[k].name}_{what}'
    c = bpy.data.collections.get(n)
    if c is None:
        c = bpy.data.collections.new(n)
        CO[k].children.link(c)
    return c


ACCESS = ('Tray', 'Ladder', 'Rail', 'Handrail', 'Step', 'Lift', 'Ramp', 'Winch', 'Stirrup', 'Access')
SEATED = ('Seat', 'Harness', 'Control', 'Instrument', 'Periscope', 'Equipment', 'Floor', 'Interior', 'Panel')
for n, ob in objs.items():
    k = n.split('.')[0]
    if k not in CO:                                                 # a weapon on its own
        c = sub('Weapons', k)
    elif k == 'Cockpit':
        c = sub(k, 'Boarding_Gear' if any(q in n for q in ACCESS) else 'Interior' if any(q in n for q in SEATED) else 'Shell_and_Canopy')
    elif k in ('Armor', 'Internals'):
        c = CO[k]
    else:
        c = sub(k, 'Armor' if '_Armor' in n else 'Mechanics')
    for u in list(ob.users_collection):
        u.objects.unlink(ob)
    c.objects.link(ob)
    b = bone_of[n]
    db = arm.bones[b]
    ob.name = ob.data.name = f'{SHORT}_{n.split(".", 1)[1]}' if '.' in n else f'{SHORT}_{n}'
    ob.parent, ob.parent_type, ob.parent_bone = rig, 'BONE', b
    ob.matrix_parent_inverse = (db.matrix_local @ Matrix.Translation((0, db.length, 0))).inverted()
    ob.matrix_basis = Matrix.Translation(HEAD[b])
bpy.data.collections.remove(work)
bpy.context.view_layer.update()
# proof: at rest every object must stand where its joint is
off = max((o.matrix_world.translation - HEAD[bone_of[n]]).length for n, o in objs.items())
say('rest check: worst joint offset', round(off * 1000, 3), 'mm')
assert off < 2e-3, off

# ---------------------------------------------------------------- pilot, actions, scene
info = ma.animate(rig, RG, C, top, SHORT, say) if hasattr(RG, 'IK') else None
tl.studio('hero')
v = getattr(RG, 'CAMERA', (-34, 8, 0, -.8, 5., 13.))
cam = tl.camera(*v[:2], v[2:5], v[5])
cam.name = f'{SHORT}_Presentation_Camera'
st = bpy.data.collections.new('Presentation_Studio')
sc.collection.children.link(st)
for o in list(sc.collection.objects):
    sc.collection.objects.unlink(o)
    st.objects.link(o)
sc.camera = cam
tl.cycles(96)
sc.render.resolution_x, sc.render.resolution_y = 1600, 1800
path = os.path.join(ROOT, 'Blender', NAME + '.blend')
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
if os.path.exists(path + '1'):
    os.remove(path + '1')
say('saved', path, round(os.path.getsize(path) / 1e6, 1), 'MB')
