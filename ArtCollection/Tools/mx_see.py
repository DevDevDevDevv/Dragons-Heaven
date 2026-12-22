"""mx_see.py -- <prefix> <out.png> <mods|all> <entry|exit> <t0,t1,...|every:dt[:from:to]> <az,el,tx,ty,tz,scale> [cols] [w,h] : clay contact sheet of the
pilot getting in or out. Frames run left to right, top to bottom"""
import sys, os, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import bpy, mkblend as mb, mechpose as mp, mx_anim as ma, av_anim as A, tk_look as tl
from mx_pilot import Exit
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]
pre, out, mods, which, times, view = a[:6]
cols = int(a[6]) if len(a) > 6 else 5
w, h = map(int, a[7].split(',')) if len(a) > 7 else (420, 520)
C, RG, MD = (importlib.import_module(pre + s) for s in ('_common', '_rig', '_model'))
S = ma.script(RG, C)
E = S if which == 'entry' else Exit(S, S.foot_of_ladder, RG.AWAY)
L = E.length()
print(f'{which} lasts {L:.1f} s; marks', [(round(t, 1), n) for t, n in S.marks], 'foot of ladder', round(S.foot_of_ladder, 1))
worst = {}
for f in np.arange(0, L, 1 / 15):
    for q in E.pose(f)[1]:
        k, v = q.split()
        worst.setdefault(k, []).append((round(float(f), 1), float(v)))
for k, v in worst.items():
    run = [v[0]]
    out_ = []
    for x in v[1:]:
        if x[0] - run[-1][0] > .2:
            out_.append(run)
            run = []
        run.append(x)
    out_.append(run)
    print('REACH', k, '; '.join(f'{r[0][0]}-{r[-1][0]}s up to {max(q[1] for q in r):.2f}' for r in out_))
if times.startswith('every:'):
    q = [float(x) for x in times.split(':')[1:]]
    T_ = np.arange(q[1] if len(q) > 1 else 0, (q[2] if len(q) > 2 else L) + 1e-6, q[0])
else:
    T_ = [float(x) for x in times.split(',')]
mb.reset()
m = Model(pre)
for k in (MD.MODS if mods == 'all' else mods.split(',')):
    importlib.import_module(f'{pre}_{k}').build(m)
objs = mb.build(m, pack_uv=False)
bone = {}
for o, g, b in m.parts:
    bone.setdefault(o, b if isinstance(b, str) else 'root')
rig, me = ma.bring_pilot(bpy.context.scene.collection, 'See')
mb.workbench()
for ob in objs.values():                                         # the glass would hide her
    if 'Glass' in ob.name:
        ob.hide_render = True
az, el, x, y, z, s = map(float, view.split(','))
sc = bpy.context.scene
ims = []
B = RG.bones()


def value(L_, t):
    K = L_
    if t <= K[0][0]:
        return K[0][1]
    for p, q in zip(K, K[1:]):
        if t <= q[0]:
            k = (t - p[0]) / max(q[0] - p[0], 1e-6)
            k = k * k * (3 - 2 * k)
            return tuple(np.array(p[1]) + (np.array(q[1]) - np.array(p[1])) * k)
    return K[-1][1]


for t in T_:
    W_ = mp.solve(mp.world(B, {b: value(v, t) for b, v in E.mech.items()}), B, getattr(RG, 'IK', ()))
    W_.update(mp.aim(W_, C.CYL))
    for n, ob in objs.items():
        ob.matrix_world = Matrix(W_[bone[n]].tolist())
    A.apply(rig, E.pose(float(t))[0])
    bpy.context.view_layer.update()
    tl.camera(az, el, (x, y, z), s)
    tl.shot(out + '.t.png', w, h)
    ims.append(mb.read_img(out + '.t.png'))
os.remove(out + '.t.png')
while len(ims) % cols:
    ims.append(np.ones_like(ims[0]))
rows = [np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)]
mb.write_img(out, np.concatenate(rows[::-1], 0))
