"""gnear.py <short> <bone> x y z [radius]: which materials and face charts of a bone's parts lie near a rest-space point"""
import sys, importlib
import numpy as np
short, bone = sys.argv[1], sys.argv[2]
P0 = np.array([float(a) for a in sys.argv[3:6]])
rad = float(sys.argv[6]) if len(sys.argv) > 6 else .12
m = importlib.import_module(short + '_model').make('LOD1')
for name, g, b in m.parts:
    if b != bone:
        continue
    V = g.pos() if callable(getattr(g, 'pos', None)) else np.concatenate([np.asarray(v, float).reshape(-1, 3) for v in g.V])
    V = np.asarray(V, float).reshape(-1, 3)
    d = np.linalg.norm(V - P0, axis=1)
    near = set(np.where(d < rad)[0])
    if not near:
        continue
    seen = {}
    for f, mat, ch in zip(g.F, g.M, g.C):
        if any(i in near for i in f):
            c = V[list(f)].mean(0)
            k = (mat, ch)
            seen.setdefault(k, []).append(c)
    for (mat, ch), cs in seen.items():
        cs = np.array(cs)
        print(f'{name}: material {mat}, chart {ch}, {len(cs)} faces near, centred {cs.mean(0).round(2)}; chart spans {[tuple(np.round(x, 2)) for x in (V[[i for f, c in zip(g.F, g.C) if c == ch for i in f]].min(0), V[[i for f, c in zip(g.F, g.C) if c == ch for i in f]].max(0))]}')
