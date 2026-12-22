"""mx_ratio.py -- <prefix> : length of every hydraulic cylinder in every pose of the rig, over its length at rest, against its stroke"""
import sys, os, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, mechpose as mp
from mechkit import xf
pre = sys.argv[sys.argv.index('--') + 1:][0]
C, RG = importlib.import_module(pre + '_common'), importlib.import_module(pre + '_rig')
B = RG.bones()
S = {n: [] for n in C.CYL}
for p, q in RG.POSES.items():
    W_ = mp.solve(mp.world(B, q), B, getattr(RG, 'IK', ()))
    for n, c in C.CYL.items():
        d = np.linalg.norm(xf(W_[c['pb']], c['b']) - xf(W_[c['pa']], c['a'])) / np.linalg.norm(c['b'] - c['a'])
        S[n].append((round(float(d), 2), p))
for n, r in S.items():
    if n.endswith('_R'):
        continue
    lo, hi = min(r), max(r)
    st = C.CYL[n]['stroke']
    L = np.linalg.norm(C.CYL[n]['b'] - C.CYL[n]['a'])
    print(f'RATIO {n:14s} {L:5.2f} m  {lo[0]:.2f} ({lo[1]}) .. {hi[0]:.2f} ({hi[1]})  stroke {st[0]:.2f}-{st[1]:.2f}', '' if st[0] <= lo[0] and hi[0] <= st[1] else '  <<<')
