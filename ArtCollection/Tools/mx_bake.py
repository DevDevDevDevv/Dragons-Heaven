"""mx_bake.py -- <prefix> <workdir> <size> : like hv_bake, but the machine stands with its cockpit open and its ladder out (the rig's
'board' pose), so that the interior is baked in the light it is seen in"""
import sys, os, time, pickle, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, mkvis, mkbake, mechpose as mp, bpy
pre, out, size = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(out, exist_ok=True)
MD, RG, C = (importlib.import_module(pre + s) for s in ('_model', '_rig', '_common'))
t0 = time.time()
mb.reset()
m = MD.make()
mp.apply(m, RG.bones(), C.CYL, RG.POSES['board'], getattr(RG, 'IK', ()))
objs = mb.build(m, tex=4096, pad_px=4)
vis = mkvis.rigid_visibility(objs, m, rays=32)
m.chart_k = mkvis.chart_density(objs, m, vis)
mb.reset()
objs = mb.build(m, tex=4096, pad_px=4)
for name, ob in objs.items():
    ob.data.attributes.new('vis', 'INT', 'FACE').data.foreach_set('value', vis[name].astype(np.int32))
pickle.dump(dict(layout=m.layout, chart_k=m.chart_k, vis=vis), open(os.path.join(out, 'layout.pkl'), 'wb'))
print('geometry', round(time.time() - t0), 's', flush=True)
mkbake.run(out, int(size), ao=6, spp=3)
print('baked', round(time.time() - t0), 's')
