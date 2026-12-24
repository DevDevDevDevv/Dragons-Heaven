"""av_moves_look.py -- <out.png> <Sneak_PullUp|Sneak_Vault|Sneak_Scurry|Roll> [pictures] [views az,el;az,el] : the moves of av_moves.py on the finished Avocet, in the place they are done"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, av_anim as A, av_moves as M, tk_look as tl
ROOT = os.path.join(os.path.dirname(W), 'Characters')
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'Blender', 'Character01_Avocet.blend'))
rig = bpy.data.objects['Avocet_Rig']
rig.animation_data_clear()
mb.workbench(cavity=True)
bpy.context.scene.display.shading.color_type = 'TEXTURE'
M.stage(a[1])
n = int(a[2]) if len(a) > 2 else 10
R = M.Roll() if a[1] == 'Roll' else None
f, T, loop = (R.pose, R.T, 0) if R else A.CLIPS[a[1]]
rows = []
for v in (a[3] if len(a) > 3 else '90,3').split(';'):
    az, el = map(float, v.split(','))
    row = []
    for i in range(n):
        u = i / (n if loop else n - 1)
        A.apply(rig, A.drape(f(u)) if a[1] != 'Roll' else f(u))
        M.place(a[1], u * T)
        bpy.context.view_layer.update()
        tl.camera(az, el, (0, -.10, .80), 2.5)
        tl.shot(a[0] + '.t.png', 420, 520)
        row.append(mb.read_img(a[0] + '.t.png'))
    rows.append(np.concatenate(row, 1))
os.remove(a[0] + '.t.png')
mb.write_img(a[0], np.concatenate(rows[::-1], 0))
