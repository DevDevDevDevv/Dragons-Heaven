"""cf_look.py <out> <az,el[;az,el]> <move:t,t,t> [move:t,t...] : clay pictures of the movements, one row for each. A bone's name in front of the views (hand_R/40,10) looks at it closely"""
import sys, os
W_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W_)
from cf_common import *
import cf_model as MD, ca_model as CA, ca_common, cf_moves as MV, mkblend as mb, mechpose as mp
from mechkit import *
a = sys.argv[sys.argv.index('--') + 1:]
out, views, rows = a[0], a[1].split(';'), a[2:]
base = CA.make('LOD0' if '/' in a[1] else 'LOD2').parts + MD.make('LOD1').parts
ims = []
for r in rows:
    n, ts = r.split(':')
    line = []
    for t in ts.split(','):
        W, c = MV.pose(n, float(t), True)
        W.update(mp.aim(W, ca_common.CYL))
        P = {b: np.concatenate([g.pos() for o, g, bb in base if bb == b]) for b in {b for _, _, b in base}}
        # the blade against his own body
        E = xf(W['sword'], np.array([hs(0, s, z) for s in np.arange(.9, 6.1, .2) for z in (-.3, 0, .15)]))
        near = []
        for b, q in P.items():
            if b in ('sword', 'rack', 'root', 'latch_1', 'latch_2'):
                continue
            q = xf(W[b], q)[::2]
            d = np.sqrt(((q[:, None] - E[None]) ** 2).sum(-1).min())
            if d < .22:
                near.append((round(float(d), 2), b))
        low = xf(W['sword'], hs(0, TIP_, -.24))[2]
        print(f'{n} {t} tip z {low:.2f}', sorted(near)[:6])
        mb.reset()
        m = Model('look')
        for o, g, b in base:
            m.put(o, g.copy().xf(W[b]), b)
        mb.build(m, pack_uv=False)
        mb.workbench()
        for v in views:
            near_, v = v.split('/') if '/' in v else ('', v)
            az, el = map(float, v.split(','))
            at = W[near_] @ np.append({b[0]: b[1] for b in MV.ca_rig.bones()}[near_], 1.) if near_ else (-.2, -1.4, 6.3)
            f = os.path.join(W_, 'cf_see_tmp.png')
            mb.sheet(f, views=[(az, el)], size=(420, 420), target=tuple(at[:3]), scale=2.4 if near_ else 15.5, cols=1)
            line.append(mb.read_img(f))
    ims.append(line)
w = max(len(l) for l in ims)
blank = np.ones_like(ims[0][0]) * .5
ims = [np.concatenate(l + [blank] * (w - len(l)), 1) for l in ims]
mb.write_img(os.path.join(W_, f'cf_see_{out}.png'), np.concatenate(ims[::-1], 0))
