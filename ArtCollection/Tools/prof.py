import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mechkit as mk
cnt = {}
depth = [0]
lod = ['']
def wrap(name):
    f = getattr(mk, name)
    def w(*a, **k):
        depth[0] += 1
        try:
            r = f(*a, **k)
        finally:
            depth[0] -= 1
        if depth[0] == 0:
            gs = r if isinstance(r, tuple) else (r,)
            t = sum(g.ntri() for g in gs)
            c = cnt.setdefault(lod[0], {}).setdefault(name, [0, 0])
            c[0] += 1; c[1] += t
        return r
    setattr(mk, name, w)
for n in ('shell', 'solid', 'lathe', 'cyl', 'ring', 'box', 'prism', 'tube', 'bolt', 'rivet', 'spring', 'eye', 'hydraulic', 'lens'):
    wrap(n)
import tk_common
for n in ('bolt_ring', 'bearing', 'bottle', 'finbox', 'junction', 'pump', 'valve', 'gearcase', 'servo', 'clamp', 'rail', 'rung', 'filler', 'inner_frame'):
    if hasattr(tk_common, n):
        f = getattr(tk_common, n)
from tk_model import make
for l in ('LOD0', 'LOD1', 'LOD2'):
    lod[0] = l
    m = make(l)
    print(l, sum(m.tris().values()))
    for k, v in sorted(cnt[l].items(), key=lambda q: -q[1][1]):
        print(f'   {k:10s} n={v[0]:5d} tris={v[1]:7d}  avg={v[1]/max(v[0],1):.0f}')
