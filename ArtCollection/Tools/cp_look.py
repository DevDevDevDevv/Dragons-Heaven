"""cp_look.py <out> [views] : the parts on a quiet Castellan, in clay"""
import sys, os
W_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W_)
import mkblend as mb, ca_model as CA, cp_model as MD
from mechkit import *
a = sys.argv[sys.argv.index('--') + 1:]
mb.reset()
m = Model('look')
for o, g, b in CA.make('LOD1').parts:
    m.put('B_' + o, g, b)
parts = MD.make('LOD0').parts
for o, g, b in parts:
    m.put(o, g, b)
    print(o, b, sum(len(f) - 2 for f in g.F))
mb.build(m, pack_uv=False)
mb.workbench()
S = dict(whole=dict(views=[(-32, 6), (148, 12)], size=(1000, 1300), target=(0, -.4, 6.3), scale=14.5, cols=2),
         top=dict(views=[(-32, 14), (150, 16)], size=(1000, 900), target=(0, -.4, 9.), scale=8.0, cols=2),
         low=dict(views=[(-32, 8), (60, 8), (150, 10)], size=(760, 900), target=(0, .2, 2.8), scale=6.4, cols=3))
for k in a[1:] or S:
    mb.sheet(a[0] + '_' + k + '.png', **S[k])
