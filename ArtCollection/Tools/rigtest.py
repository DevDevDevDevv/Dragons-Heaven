"""rigtest.py : builds LOD1 on the rig, checks the rest pose, then poses each joint group and renders"""
import sys, os, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, bpy, math
from mechkit import *
import mechkit, mkblend as mb
from tk_model import make
import tk_rig, tk_pose as tp
from mkanim import Clip
t0 = time.time()
mb.reset()
m = make('LOD1')
ob = tk_rig.make_armature()
objs = mb.build(m, pack_uv=False, armature=ob)
used = {b if isinstance(b, str) else None for _, _, b in m.parts} | {k for _, _, b in m.parts if isinstance(b, dict) for k in b}
used.discard(None)
miss = sorted(b for b in used if b not in ob.data.bones)
print('bones', len(ob.data.bones), 'deform', sum(b.use_deform for b in ob.data.bones), 'missing', miss)
dg = bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()
dev = {b.name: max(abs(x) for r in (b.matrix.inverted_safe() @ b.bone.matrix_local - __import__('mathutils').Matrix.Identity(4)) for x in r) for b in ob.pose.bones if b.bone.use_deform}
bad = sorted(((v, k) for k, v in dev.items() if v > 2e-3), reverse=True)
print('rest pose deviation', [(k, round(v, 4)) for v, k in bad[:12]])
# one frame per test pose
T = [
    ('rest', {}),
    ('arms forward', dict(La_sw=70, Ra_sw=70, La_el=10, Ra_el=10)),
    ('arms open', dict(La_ab=60, Ra_ab=60)),
    ('elbows', dict(La_el=90, Ra_el=90, La_gr=1, Ra_gr=1)),
    ('crouch', dict(pz=-1.5, py=.35, ppitch=14, w_pitch=12, n_pitch=-14)),
    ('deep', dict(pz=-2.1, py=.5, ppitch=30, w_pitch=22, n_pitch=-25, t1=30, t2=20)),
    ('gun', dict(gun=97, recoil=0)),
    ('recoil', dict(gun=97, recoil=.55, ram=.9, w_yaw=20, n_yaw=-20)),
    ('stride', dict(Lf_y=-1.3, Rf_y=1.3, Rf_hl=30, pz=-.25, pyaw=-7, w_yaw=12)),
    ('step up', dict(Lf_y=-.5, Lf_z=1.1, Lf_pitch=20, Lf_tc=30, px=-.4, proll=-3)),
    ('twist', dict(w_yaw=35, w_roll=8, n_yaw=20)),
    ('bend', dict(w_pitch=40, n_pitch=20, h_pitch=15, jaw=12)),
]
c = Clip('rom', len(T) - 1)
keys = {k for _, d in T for k in d}
for k in keys:
    c[k] = [d.get(k, 0) for _, d in T]
p = tp.Pose(c)
act = tp.keys(ob, p)
tp.use(ob, act)
print('setup', round(time.time() - t0, 1), 's')
sc = bpy.context.scene
t = time.time()
cy = tk_rig.cylinders()
from mathutils import Vector
for f in range(len(T)):
    sc.frame_set(f)
    pb = ob.pose.bones
    line = []
    for k, q in cy.items():
        L = (pb[q['barrel']].head - pb[q['rod']].head).length
        line.append(L)
    if f == 0:
        L0 = line
    z = {S: round(min((pb[f'foot_{S}'].head - pb[f'ik_ankle_{S}'].head).length, 9), 4) for S in 'LR'}
    print(f, T[f][0], 'ankle error', z, 'strokes', {k: round(a / b, 2) for k, a, b in zip(cy, line, L0) if abs(a / b - 1) > .12})
print('eval', round((time.time() - t) / len(T), 3), 's/frame')
mb.workbench()
V = [(-35, 8), (90, 4)]
cells = []
for f in range(len(T)):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    mb.sheet(os.path.join(W, f'rom_{f:02d}.png'), views=V, size=(440, 470), target=(0, -.3, 5.6), scale=12.6, cols=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, 'rigtest.blend'))
