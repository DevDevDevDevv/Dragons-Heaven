"""av_loco.py -- look <out.png> <clip> [views az,el;az,el] [pictures] : a clip of av_anim.py on the finished Avocet, one row for each view
   av_loco.py -- bake <clip[,clip]>                              : writes A_Avocet_<clip>.fbx for the game"""
import sys, os, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix
import mkblend as mb, av_anim as A, av_rest, av_cover, av_sneak, av_duty, av_moves, av_open
ROOT = os.path.join(os.path.dirname(W), 'Characters')
a = sys.argv[sys.argv.index('--') + 1:]
if a[0] == 'look':
    import tk_look as tl
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'Blender', 'Character01_Avocet.blend'))
    ob, rig = bpy.data.objects['SK_Avocet_LOD0'], bpy.data.objects['Avocet_Rig']
    rig.animation_data_clear()
    sc = bpy.context.scene
    mb.workbench(cavity=True)
    sc.display.shading.color_type = 'TEXTURE'
    "Rest" in a[2] and av_rest.stage(a[2])
    "Cover" in a[2] and av_cover.stage(a[2])
    "Sneak" in a[2] and av_sneak.stage(a[2])
    "Duty" in a[2] and av_duty.stage(a[2])
    f, T, loop = A.CLIPS[a[2]]
    n = int(a[4]) if len(a) > 4 else 8
    rows = []
    for v in (a[3] if len(a) > 3 else '90,3;-35,6').split(';'):
        az, el = map(float, v.split(','))
        row = []
        for i in range(n):
            A.apply(rig, f(i / (n if loop else n - 1)) if "Rest_Sit" in a[2] or a[2] in ("Duty_Write", "Duty_Eat") else A.drape(f(i / (n if loop else n - 1))))
            bpy.context.view_layer.update()
            flat = any(w in a[2] for w in ('Lie', 'Crawl', 'Taken', 'Lain'))                                  # lying she needs a wide picture
            tl.camera(az, el, ((0, .45, .62) if 'Lie' in a[2] else (0, 0, .62)) if flat else (0, .02, .86), 2.3 if flat else 1.95)
            tl.shot(a[1] + '.t.png', *((620, 400) if flat else (380, 560)))
            row.append(mb.read_img(a[1] + '.t.png'))
        rows.append(np.concatenate(row, 1))
    os.remove(a[1] + '.t.png')
    mb.write_img(a[1], np.concatenate(rows[::-1], 0))
else:
    import av_build as AB
    mb.reset()
    sc = bpy.context.scene
    FPS = 60
    sc.render.fps = FPS
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
    RM = Matrix.Rotation(math.radians(90), 3, 'Z')
    arm = AB.armature('Armature', RM, 100.)
    arm.animation_data_create()
    for n in a[1].split(','):
        f, T, loop = A.CLIPS[n]
        N = int(round(T * FPS))
        act = bpy.data.actions.new('X_A_Avocet_' + n)
        arm.animation_data.action = act
        last = {}
        for i in range(N + 1):
            A.apply(arm, f((i % N) / N if loop else i / N), RM, 100., i, last)
        if hasattr(arm.animation_data, 'action_slot') and act.slots:
            arm.animation_data.action_slot = act.slots[0]
        sc.frame_start, sc.frame_end = 0, N
        for o in bpy.context.selected_objects:
            o.select_set(False)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.fbx(filepath=os.path.join(ROOT, 'Exports', f'A_Avocet_{n}.fbx'), use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP',
                                 apply_unit_scale=True, global_scale=1., object_types={'ARMATURE'}, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                                 bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.)
        print('CLIP', n, N, 'frames', round(N / FPS, 3), 's')
