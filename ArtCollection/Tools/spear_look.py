"""spear_look.py -- <out.png> <clip[,clip]> [pictures] [az,el] : clips of av_fight/av_spear on the Avocet with the staff in her hands, a row each; prints where point and butt are, and how near the shaft comes to her"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix
import mkblend as mb, av_anim as A, av_fight as F, av_spear as SP, tk_look as tl
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(W), 'Characters', 'Blender', 'Character01_Avocet.blend'))
rig = bpy.data.objects['Avocet_Rig']
rig.animation_data_clear()
mb.workbench(cavity=True)
bpy.context.scene.display.shading.color_type = 'TEXTURE'
g = F.WH.GRIP
bpy.ops.mesh.primitive_cylinder_add(radius=.016, depth=F.WH.LEN - .25, vertices=10)
rod = bpy.context.object
rod.data.transform(Matrix.Translation((0, 0, (F.WH.LEN - .25) / 2 - g)))
bpy.ops.mesh.primitive_cone_add(radius1=.035, depth=.25, vertices=6)
top = bpy.context.object
top.data.transform(Matrix.Translation((0, 0, F.WH.LEN - .125 - g)))
C = SP.clips()
n = int(a[2]) if len(a) > 2 else 8
az, el = map(float, (a[3] if len(a) > 3 else '90,6').split(','))
rows = []
for name in a[1].split(','):
    c = C['Spear_' + name]
    row = []
    m = c.marks
    ts = np.unique(np.r_[np.linspace(0, m.get('hit0', .1), 3), np.linspace(m.get('hit0', .1), m.get('hit1', .2), 3), np.linspace(m.get('hit1', .2), c.T, n - 4)[1:]])
    for t in ts:
        p = c.pose(min(t / c.T, 1.))
        A.apply(rig, A.drape(p))
        r = c.root(t)
        rig.location = (-r[1], -r[0], 0) if rig.parent is None else rig.location
        R, o = p.tool
        M = Matrix([[*map(float, R[i]), float(o[i])] for i in range(3)] + [[0, 0, 0, 1]])
        for q in (rod, top):
            q.matrix_world = rig.matrix_world @ M if False else Matrix.Translation(rig.location) @ M
        bpy.context.view_layer.update()
        T = [o + R @ np.array(F.TOOL[k]) for k in ('tip', 'butt')]
        gap = {}
        for b, w in (('head', .11), ('spine_03', .14), ('pelvis', .15), ('thigh_l', .08), ('thigh_r', .08), ('calf_l', .06), ('calf_r', .06)):
            q = np.asarray(p.world(b)[1])
            q = q + (np.array((0, 0, .08)) if b == 'head' else 0)
            s = np.clip(np.dot(q - T[1], T[0] - T[1]) / np.dot(T[0] - T[1], T[0] - T[1]), 0, 1)
            gap[b] = np.linalg.norm(q - (T[1] + (T[0] - T[1]) * s)) - w
        b = min(gap, key=gap.get)
        print('SEE %-15s %.2f tip %s butt %s nearest %s %.0f mm' % (name, t, np.round(T[0], 2), np.round(T[1], 2), b, gap[b] * 1000), flush=True)
        tl.camera(az, el, (0, -.75, .85), 3.4)
        tl.shot(a[0] + '.t.png', 440, 330)
        row.append(mb.read_img(a[0] + '.t.png'))
    rows.append(np.concatenate(row, 1))
os.remove(a[0] + '.t.png')
k = max(r.shape[1] for r in rows)
rows = [np.concatenate([r, np.ones((r.shape[0], k - r.shape[1], r.shape[2]), r.dtype)], 1) if r.shape[1] < k else r for r in rows]
sys.path.insert(0, W)
im = np.concatenate(rows[::-1], 0)
mb.write_img(a[0], im)
