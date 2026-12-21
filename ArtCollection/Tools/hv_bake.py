"""hv_bake.py -- <prefix> <workdir> <size> : build the master, find hidden faces, pack one texture layout, bake the geometry maps"""
import sys, os, time, pickle, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, mkvis, mkbake, bpy
pre, out, size = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(out, exist_ok=True)
make = importlib.import_module(pre + '_model').make
t0 = time.time()
mb.reset()
m = make()
objs = mb.build(m, tex=4096, pad_px=4)
vis = mkvis.rigid_visibility(objs, m, rays=32)
m.chart_k = mkvis.chart_density(objs, m, vis)
mb.reset()
objs = mb.build(m, tex=4096, pad_px=4)
for name, ob in objs.items():
    ob.data.attributes.new('vis', 'INT', 'FACE').data.foreach_set('value', vis[name].astype(np.int32))
pickle.dump(dict(layout=m.layout, chart_k=m.chart_k), open(os.path.join(out, 'layout.pkl'), 'wb'))
print('geometry', round(time.time() - t0), 's', flush=True)
mkbake.run(out, int(size), ao=6, spp=3)
print('baked', round(time.time() - t0), 's')
