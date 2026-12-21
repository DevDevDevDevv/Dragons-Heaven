import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, time
import tk_yield as ty, tk_motion as mo, tk_pose as tp, tk_anim as ta
from mkanim import Clip
from try_poses import K, F4, H1, SL
Y = ty.Yield('LOD1')
t=time.time()
L = dict(K=mo.kneel(Y, K), F4=mo.kneel(Y, F4, lean=12, fists=dict(L=(2.3, -3.6), R=(-2.3, -3.4))), H1=mo.kneel(Y, H1, knees='L', lean=12), SL=mo.kneel(Y, SL, lean=-8), REST={})
print('solve time', round(time.time()-t,1))
for n, d in L.items():
    c = Clip('x', 1)
    for k, v in d.items(): c[k] = v
    p = tp.Pose(c)
    print(n, {k: round(v, 2) for k, v in d.items() if k[0] != 'x'})
    for S in 'LR':
        Q = np.concatenate([ta.world(p, Y, b, 0) for b in ta.FEET[S]])
        i = np.argsort(Q[:, 2])[:6]
        print('   foot', S, 'contact y', np.round(Q[i, 1], 2), 'x', np.round(Q[i, 0], 2), 'ankle', np.round(tp.put(p.D[f'foot_{S}'], tp.ANK * np.array([1 if S=='L' else -1,1,1]))[0], 2), 'knee', np.round(p.knee[S][0], 2))
