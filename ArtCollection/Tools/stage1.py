"""stage 1: build the master, find permanently hidden faces, pack one texture layout, save the bake scene"""
import sys, os, time, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import mkblend as mb, mkvis, bpy
from tk_model import make
t0 = time.time()
mb.reset()
m = make()
objs = mb.build(m, tex=4096, pad_px=4)
vis = mkvis.rigid_visibility(objs, m)
m.chart_k = mkvis.chart_density(objs, m, vis)
mb.reset()
objs = mb.build(m, tex=4096, pad_px=4)
for name, ob in objs.items():
    a = ob.data.attributes.new('vis', 'INT', 'FACE')
    a.data.foreach_set('value', vis[name].astype(np.int32))
L = m.layout
pickle.dump(dict(layout=L, chart_k=m.chart_k), open(os.path.join(W, 'layout.pkl'), 'wb'))
for at, (sc, pos, rot, rects, idx) in L.items():
    print(at, 'charts', len(rects), 'area m2', round(float(np.sum(np.prod(rects, 1))), 1), 'px/m at 4K', round(sc * 4096))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(W, 'tk_bake.blend'), compress=False)
print('stage1', round(time.time() - t0), 's')
