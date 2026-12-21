"""lodtest.py [names] : build the game levels on the master layout, drop permanently hidden faces, report and render"""
import sys, os, time, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, bpy, bmesh
from mechkit import *
import mkblend as mb, mkvis, tk_look as tl
from tk_model import make
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['LOD0,LOD1,LOD2']
names = a[0].split(',')
render = len(a) > 1
D = pickle.load(open(os.path.join(W, 'layout.pkl'), 'rb'))


def cull(objs, vis):
    n = 0
    for name, ob in objs.items():
        kill = np.nonzero(~vis[name])[0]
        if not len(kill):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values())


for nm in names:
    mb.reset()
    m = make(nm)
    m.chart_k = D['chart_k']
    objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'])
    vis = mkvis.rigid_visibility(objs, m, rays=40, grow=1 if nm == 'LOD0' else 0)
    before = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values())
    # what is eating the budget
    kind = {}
    for pi_, (o, g, b) in enumerate(m.parts):
        t = {}
        for f, c in zip(g.F, g.C):
            k = 'shell' if any(tg['chart'] <= c < tg['chart'] + 8 for tg in g.tags) else ('shared' if g.charts[c][1] else 'solid')
            t[k] = t.get(k, 0) + len(f) - 2
        for k, v in t.items():
            kind[k] = kind.get(k, 0) + v
    after = cull(objs, vis)
    print(f'LODTEST {nm}: {before} -> {after} tris', {k: v for k, v in kind.items()})
    print('   ', {o: sum(len(p.vertices) - 2 for p in ob.data.polygons) for o, ob in sorted(objs.items(), key=lambda q: -len(q[1].data.polygons))})
    if render:
        tl.apply(list(objs.values()), os.path.join(W, 'tex'))
        tl.studio('hero')
        tl.cycles(10)
        tl.camera(-32, 7, (0, -.1, 6.3), 14.4)
        tl.shot(os.path.join(W, f'lod_{nm}.png'), 700, 860)
        tl.camera(150, 10, (0, -.1, 6.3), 14.4)
        tl.shot(os.path.join(W, f'lod_{nm}_r.png'), 700, 860)
