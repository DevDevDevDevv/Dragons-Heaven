"""av_unholster.py -- [go]
The Avocet was drawn with a stand-in for her signal pistol standing in the thigh holster: a block, a grip and a ring that are part of her
body. Now that the pistol is a thing of its own (wp_pistol.py) which she can draw, the stand-in has to go, or there would be two.
This takes it out of all three detail levels of Character01_Avocet.blend and, with `go`, saves the file and writes the three FBX the game
reads (SK_Avocet_LOD0/1/2). Without `go` it only reports what it would remove. Nothing else of her is touched."""
import sys, os, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, bmesh, numpy as np
from mathutils import Matrix
from mechkit import frame, unit, v3
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
GO = 'go' in a
ROOT = os.path.join(os.path.dirname(W), 'Characters')
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'Blender', 'Character01_Avocet.blend'))
# the holster's own axes, as av_gear.holster() lays them: x forwards, y up the thigh, z out of it
O = v3(-.212, .010, .840)
n = unit(v3(-1, -.10, .10))
M = frame(O, n, unit(np.cross(v3(0, .16, 1), n)))
Mi = np.linalg.inv(M)
work = bpy.data.collections['Avocet_LOD0']


def islands(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, out = set(), []
    P = np.array([v.co[:] for v in bm.verts]) @ Mi[:3, :3].T + Mi[:3, 3]
    near = (np.abs(P[:, 0]) < .08) & (P[:, 1] > .0) & (P[:, 1] < .17) & (np.abs(P[:, 2]) < .06)
    for i in np.nonzero(near)[0]:
        if i in seen:
            continue
        todo, isl = [bm.verts[i]], []
        seen.add(int(i))
        while todo:
            v = todo.pop()
            isl.append(v.index)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in seen:
                    seen.add(o.index)
                    todo.append(o)
        out.append(np.array(isl))
    bm.free()
    return P, out


def stand_in(P, isl):
    """the pistol's pieces: small things that stand wholly above the holster's mouth, in front of its back plate"""
    q = P[isl]
    lo, hi, c = q.min(0), q.max(0), q.mean(0)
    return len(isl) < 400 and lo[1] > .055 and hi[1] < .16 and lo[2] > -.002 and hi[2] < .03 and abs(c[0]) < .05, lo, hi


for L in (0, 1, 2):
    ob = bpy.data.objects['SK_Avocet_LOD%d' % L]
    P, isl = islands(ob.data)
    kill = []
    for q in isl:
        yes, lo, hi = stand_in(P, q)
        if len(q) < 3000:
            print('LOD', L, 'piece', len(q), 'verts', np.round(lo, 3), np.round(hi, 3), 'OUT' if yes else '')
        if yes:
            kill += q.tolist()
    print('LOD', L, len(ob.data.vertices), 'verts,', len(kill), 'to go', flush=True)
    if GO and kill:
        home = list(ob.users_collection)
        if work not in home:
            work.objects.link(ob)
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_mode(type='VERT')
        bpy.ops.mesh.select_all(action='DESELECT')
        bpy.ops.object.mode_set(mode='OBJECT')
        sel = np.zeros(len(ob.data.vertices), bool)
        sel[kill] = True
        ob.data.vertices.foreach_set('select', sel)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.delete(type='VERT')
        bpy.ops.object.mode_set(mode='OBJECT')
        if work not in home:
            work.objects.unlink(ob)
        print('LOD', L, 'now', len(ob.data.vertices), 'verts', len(ob.data.shape_keys.key_blocks) if ob.data.shape_keys else 0, 'shapes', flush=True)


def export_lod(L, path):
    """as the game's skeleton was first made: turned to face +x, in centimetres, bones at rest"""
    scn = bpy.context.scene
    rig, src = bpy.data.objects['Avocet_Rig'], bpy.data.objects['SK_Avocet_LOD%d' % L]
    rc = rig.copy(); rc.data = rig.data.copy(); rc.name = rc.data.name = 'Armature'
    rc.animation_data_clear()
    for k in list(rc.users_collection):
        k.objects.unlink(rc)
    work.objects.link(rc)
    for pb in rc.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    rc.data.pose_position = 'REST'
    mc = src.copy(); mc.data = src.data.copy(); mc.name = mc.data.name = 'SK_Avocet_x' + ('' if L == 0 else str(L))
    for k in list(mc.users_collection):
        k.objects.unlink(mc)
    work.objects.link(mc)
    mc.parent = rc; mc.matrix_parent_inverse = Matrix.Identity(4)
    for m in mc.modifiers:
        if m.type == 'ARMATURE':
            m.object = rc
    X = Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Scale(100, 4)
    mc.data.transform(X, shape_keys=True); mc.data.update()
    rc.data.transform(X)
    bpy.context.view_layer.update()
    old = scn.unit_settings.scale_length
    try:
        scn.unit_settings.scale_length = .01
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        rc.select_set(True); mc.select_set(True); bpy.context.view_layer.objects.active = rc
        with bpy.context.temp_override(active_object=rc, object=rc, selected_objects=[rc, mc], selected_editable_objects=[rc, mc]):
            bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type='FACE',
                                     use_mesh_modifiers=False, use_tspace=False, primary_bone_axis='Y', secondary_bone_axis='X', axis_forward='-Z', axis_up='Y',
                                     apply_scale_options='FBX_SCALE_NONE', use_armature_deform_only=False)
    finally:
        scn.unit_settings.scale_length = old
        md = mc.data; bpy.data.objects.remove(mc); bpy.data.meshes.remove(md)
        ad = rc.data; bpy.data.objects.remove(rc); bpy.data.armatures.remove(ad)
        bpy.context.view_layer.update()
    print('FBX', os.path.basename(path), round(os.path.getsize(path) / 1e3), 'kB', flush=True)


if GO:
    for L in (0, 1, 2):
        export_lod(L, os.path.join(ROOT, 'Exports', 'SK_Avocet_LOD%d.fbx' % L))
    bpy.ops.wm.save_mainfile()
    print('saved', bpy.data.filepath)
