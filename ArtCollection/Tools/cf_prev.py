"""cf_prev.py <view[,view]> [with] : clay previews of Curfew, alone or hanging at the Castellan's side ('with')"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
import cf_model as MD, ca_model as CA, cf_common as C, ca_common, ca_rig, mkblend as mb, mechpose as mp
from mechkit import *
a = sys.argv[sys.argv.index('--') + 1:]
mb.reset()
m = MD.make()
print('SWORD', m.ntri() if hasattr(m, 'ntri') else sum(g.ntri() for o, g, b in m.parts), 'tris')
if len(a) > 1:
    k = CA.make('LOD1')
    mp.apply(k, ca_rig.bones(), ca_common.CYL, ca_rig.POSES[a[2] if len(a) > 2 else 'rest'], ca_rig.IK)
    m.parts += k.parts
mb.build(m, pack_uv=False)
mb.workbench()
V = dict(C.VIEWS, carry=dict(views=[(60, 6), (0, 4), (100, 12), (20, 50)], size=(900, 1000), target=(.8, 0, 6.0), scale=11, cols=2), hip=dict(views=[(50, 8), (100, 10), (0, 4), (75, 50)], size=(1000, 900), target=(1.7, .2, 5.6), scale=5.0, cols=2))
for v in a[0].split(','):
    mb.sheet(os.path.join(W, f'cf_see_{v}.png'), **V[v])
