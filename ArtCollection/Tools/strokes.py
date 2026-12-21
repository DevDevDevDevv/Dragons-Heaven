"""strokes.py : working range of every cylinder over the whole clip set; saves the parent bone motions for anchor studies"""
import sys, os, time, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np
import tk_pose as tp, tk_anim as ta, tk_yield as ty, tk_clips
from tk_common import STROKE
Y = ty.Yield('LOD1')
cy = tp.cylinders()
bones = sorted({q[k] for q in cy.values() for k in ('pa', 'pb')})
rng, keep = {}, {}
for k, fn in tk_clips.CLIPS.items():
    c = fn()
    p = ta.finish(c, Y)
    keep[c.name] = {b: (p.D[b][0].astype(np.float32), p.D[b][1].astype(np.float32)) for b in bones}
    for q, v in p.stroke.items():
        r = rng.setdefault(q, [9, 0, '', ''])
        if v.min() < r[0]:
            r[0], r[2] = float(v.min()), f'{c.name} f{int(np.argmin(v))}'
        if v.max() > r[1]:
            r[1], r[3] = float(v.max()), f'{c.name} f{int(np.argmax(v))}'
    print('STK did', c.name, flush=True)
for q, r in sorted(rng.items()):
    lo, hi = STROKE[q.split('|')[0]]
    print(f'STK {q:8s} {r[0]:.3f} ({r[2]}) to {r[1]:.3f} ({r[3]})   table {lo}-{hi}')
pickle.dump(keep, open(os.path.join(W, 'bonemotion.pkl'), 'wb'))
