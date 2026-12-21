"""chkglb.py : re-imports each exported GLB into an empty file, compares bone positions with the Blender source, renders them"""
import bpy, os, sys
import numpy as np
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import mkblend as mb, tk_look as tl
ROOT = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection'
NAME, SHORT = 'Mech01_Tollkeeper', 'Tollkeeper'
SAMPLES = [('idle-loop', 0, 'hand_L'), ('walk-loop', 20, 'foot_L'), ('cannon_deploy', 116, 'muzzle_cannon'), ('fall_back', 92, 'head'), ('turn_left_90', 84, 'chest'), ('rise', 60, 'spade'), ('melee_ram', 36, 'ram_tip_L')]
VIEWS = {'': [('idle-loop', 0, (-32, 7, (0, -.1, 6.3), 14.4)), ('cannon_deploy', 116, (-40, 9, (0, -.3, 5.4), 14.4)), ('fall_back', 92, (60, 12, (0, 3.2, 4.4), 14.4))],
         '_LOD1': [('walk-loop', 20, (-32, 7, (0, -.1, 6.3), 14.4))], '_LOD2': [('melee_ram', 36, (-32, 7, (0, -.1, 6.3), 14.4))]}


def act(name):
    return next(q for q in bpy.data.actions if q.name == name or q.name.startswith(name))


def pose(rig, an, f):
    a = act(an)
    rig.animation_data_create()
    rig.animation_data.use_nla = False
    rig.animation_data.action = a
    if len(a.slots):
        rig.animation_data.action_slot = a.slots[0]
    bpy.context.scene.frame_set(int(a.frame_range[0]) + f)
    bpy.context.view_layer.update()


def sample(rig):
    out = []
    for an, f, b in SAMPLES:
        pose(rig, an, f)
        out.append(np.array(rig.matrix_world @ rig.pose.bones[b].head))
    return np.array(out)


bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'Mecha', 'Blender', NAME + '.blend'))
A = sample(bpy.data.objects[SHORT])
names = sorted(a.name for a in bpy.data.actions)
ims = []
for sfx, views in VIEWS.items():
    p = os.path.join(ROOT, 'Mecha', 'Exports', NAME + sfx + '.glb')
    if not os.path.exists(p):
        print('CHK no file', p)
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=p)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    M = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() == rig]
    print(f'CHK {os.path.basename(p)} {os.path.getsize(p) / 1e6:.1f} MB: armature {rig.name}, {len(rig.data.bones)} bones, {len(M)} meshes, {sum(len(q.vertices) - 2 for o in M for q in o.data.polygons)} tris, '
          f'{sum(len(o.data.vertices) for o in M)} verts, most bones on one vertex {max(len(v.groups) for o in M for v in o.data.vertices)}')
    print('CHK   materials', sorted({s.material.name for o in M for s in o.material_slots if s.material}), 'images', [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0]])
    got = sorted(a.name for a in bpy.data.actions)
    print('CHK   clips', len(got), ' '.join(f'{a.name}:{int(a.frame_range[1] - a.frame_range[0])}' for a in bpy.data.actions), '| missing', [n for n in names if not any(g == n or g.startswith(n) for g in got)])
    B = sample(rig)
    print('CHK   bone position against the Blender source, mm:', ' '.join(f'{an}/{b} {np.linalg.norm(q - r) * 1000:.1f}' for (an, f, b), q, r in zip(SAMPLES, A, B)))
    tl.studio('hero')
    tl.cycles(12)
    for an, f, v in views:
        pose(rig, an, f)
        tl.camera(*v)
        q = os.path.join(W, 'glb_chk_tmp.png')
        tl.shot(q, 560, 700)
        ims.append(mb.read_img(q))
mb.write_img(os.path.join(W, 'glb_check.png'), np.concatenate(ims, 1))
print('CHK picture done')
