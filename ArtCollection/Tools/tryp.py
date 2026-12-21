"""tryp.py : poses from try_poses.py (POSES = [(name, {channel: value})...], VIEWS, optional post(c)) -> checks and one sheet"""
import sys, os, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, tk_rig, tk_pose as tp, tk_anim as ta, tk_yield as ty
from tk_model import make
from mkanim import Clip
import try_poses as T
Y = ty.Yield('LOD1')
mb.reset()
m = make('LOD1'); ob = tk_rig.make_armature(); mb.build(m, pack_uv=False, armature=ob); mb.workbench()
floor = ta.grid_floor()
P = T.POSES
c = Clip('try', len(P) - 1)
for k in {k for _, d in P for k in d}:
    c[k] = [d.get(k, 0) for _, d in P]
if hasattr(T, 'post'):
    T.post(c, Y)
for S in 'LR':
    c[f'dynP{S}'] = 0; c[f'dynS{S}'] = 0
p = tp.Pose(c)
sm = ty.smooth_max
ty.smooth_max = lambda x, **k: np.asarray(x, float) + (np.asarray(x) > 0) * 1.
ta.armour(c, Y, p, 1)
p = tp.Pose(c); p.stroke = p.rams()
base = ta.rest_hits(Y)
own = {frozenset((q['barrel'], q['rod'])) for q in tp.cylinders().values()}
for i, (n, _) in enumerate(P):
    H = ta.overlaps(p, Y, i)
    L = sorted(((h - base.get(k, 0), k) for k, h in H.items() if frozenset(k) not in own and h - base.get(k, 0) >= 8), reverse=True)
    low = {b: round(float((ta.world(p, Y, b, i))[:, 2].min()), 2) for b in Y.G.V}
    lo = sorted(low.items(), key=lambda q: q[1])[:6]
    st = {k: round(float(v[i]), 2) for k, v in p.stroke.items() if not (ta.STROKE[k.split('|')[0]][0] - .004 <= v[i] <= ta.STROKE[k.split('|')[0]][1] + .004)}
    rel = {}
    for S in 'LR':
        M = p.D[f'foot_{S}'][0][i].T @ p.D[f'shin_{S}'][0][i]
        rel[S] = round(float(np.degrees(np.arctan2(M[2, 1], M[2, 2]))))
    print(f'[{n}] reach ' + ' '.join(f'{p.reach[S][i] / ta.LEG:.2f}' for S in 'LR') + f' ankle {rel} knee ' + ' '.join(f'{p.kneex[S][i]:.0f}' for S in 'LR') + f' | lowest {lo} | strokes {st} | ' + ', '.join(f'{a}x{b}:{d}' for d, (a, b) in L[:12]))
tp.use(ob, tp.keys(ob, p))
rows = []
for i in range(len(P)):
    bpy.context.scene.frame_set(i); bpy.context.view_layer.update()
    tmp = os.path.join(W, f'try_{i}.png')
    mb.sheet(tmp, T.VIEWS, size=getattr(T, 'SIZE', (420, 360)), target=getattr(T, 'TARGET', (0, -.5, 3.2)), scale=getattr(T, 'SCALE', 11), cols=len(T.VIEWS))
    rows.append(mb.read_img(tmp)); os.remove(tmp)
mb.write_img(os.path.join(W, 'try.png'), np.concatenate(rows[::-1], 0))
