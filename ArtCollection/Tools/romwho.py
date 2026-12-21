"""romwho.py : names the pieces that collide in chosen poses"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, bpy
import mkblend as mb, mkclip
from tk_model import make
import tk_rig, tk_pose as tp
from mkanim import Clip
a = sys.argv[sys.argv.index('--') + 1:]
T = [('rest', {})]
for q in a:                      # each argument: name:ch=val,ch=val;pair|pair
    n, r = q.split(':')
    T.append((n, {k.split('=')[0]: float(k.split('=')[1]) for k in r.split(',')}))
mb.reset()
m = make('LOD1')
ob = tk_rig.make_armature()
G = mkclip.Groups(m)
lab = mkclip.labels(m)
cy = tk_rig.cylinders()
own = {frozenset((q['barrel'], q['rod'])) for q in cy.values()}
c = Clip('rom', len(T) - 1)
for k in {k for _, d in T for k in d}:
    c[k] = [d.get(k, 0) for _, d in T]
act = tp.keys(ob, tp.Pose(c))
mkclip.report(G, ob, [], None)
B0 = {}
tp.use(ob, act)
for f, (n, _) in enumerate(T):
    bpy.context.scene.frame_set(f)
    H, lo, Tr = G.hits(ob)
    L = sorted(((v - G.base.get(k, 0), k) for k, v in H.items() if frozenset(k) not in own and v - G.base.get(k, 0) >= 5), reverse=True)
    for d, (p, q) in L[:9]:
        print(f'[{n}] {p} x {q} +{d}: ', mkclip.who(G, lab, Tr, p, q))
