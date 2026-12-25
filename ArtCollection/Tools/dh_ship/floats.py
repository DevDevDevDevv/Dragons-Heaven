"""floats.py: what hangs in the air. floats.py -- [name,name]    names of meshes without SM_DH_S_; nothing: all rooms, stairs, ladders
Pieces of a mesh belong together when they come nearer than 5 cm; every group that does not reach the walls, the floor or the ceiling is named with its place."""
import json
import os
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
EXP = os.path.join(H, 'ArtCollection', 'Environment', 'Ship', 'Inside')
B = json.load(open(os.path.join(H, 'Content', 'DragonsHeaven', 'Data', 'ship_inside.json'), encoding='utf-8'))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
names = ['SM_DH_S_' + q for q in a[0].split(',')] if a else [r['mesh'] for r in B['rooms']] + [s['mesh'] for s in B['stairs'] + B['ladders']]
NEAR = .05
for n in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(EXP, n + '.fbx'))
    o = next(o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('UCX'))
    m = o.data
    V = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get('co', V)
    X = np.array(o.matrix_world)
    V = V.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3]
    F = [tuple(p.vertices) for p in m.polygons]
    up = np.arange(len(V))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for f in F:
        r = root(f[0])
        for q in f[1:]:
            up[root(q)] = r
    comp = np.array([root(i) for i in range(len(V))])
    ids, comp = np.unique(comp, return_inverse=True)
    N = len(ids)
    T = BVHTree.FromPolygons(V.tolist(), F)
    fc = comp[[f[0] for f in F]]
    j = np.arange(N)

    def rt(i):
        while j[i] != i:
            j[i] = j[j[i]]
            i = j[i]
        return i
    order = np.argsort(comp, kind='stable')
    start = np.searchsorted(comp[order], np.arange(N + 1))
    size = np.array([np.ptp(V[order[start[c]:start[c + 1]]], axis=0).max() for c in range(N)])
    for c in range(N):
        vs = order[start[c]:start[c + 1]]
        for v in vs if len(vs) < 160 else vs[::max(1, len(vs) // 160)]:
            for hit in T.find_nearest_range(V[v], NEAR):
                d = fc[hit[2]]
                if d != c:
                    j[rt(d)] = rt(c)
    def groups():
        g = np.array([rt(c) for c in range(N)])
        big = np.zeros(N, int)
        np.add.at(big, g, start[1:] - start[:-1])
        return g, big, int(np.argmax(big))
    g, big, main = groups()
    vg = lambda: g[comp]
    for turn in range(3):                                                     # what crosses something else without a corner near it: looked at face by face
        fg = g[fc]
        done = 0
        for q in [q for q in np.unique(g) if q != main]:
            mine = np.nonzero(fg == q)[0]
            vs = np.unique(np.concatenate([F[i] for i in mine]))
            if np.ptp(V[vs], axis=0).max() < .2:
                continue
            new = {int(v): i for i, v in enumerate(vs)}
            t = BVHTree.FromPolygons(V[vs].tolist(), [[new[v] for v in F[i]] for i in mine])
            for a_, b_ in T.overlap(t):
                if fg[a_] != q:
                    j[rt(fc[a_])] = rt(int(np.nonzero(g == q)[0][0]))
                    done += 1
        g, big, main = groups()
        if not done:
            break
    out = []
    fg = g[fc]
    R_ = BVHTree.FromPolygons(V.tolist(), [f for f, q in zip(F, fg) if q == main])
    for q in np.unique(g):
        if q == main:
            continue
        vs = np.concatenate([order[start[c]:start[c + 1]] for c in np.nonzero(g == q)[0]])
        lo, hi = V[vs].min(0), V[vs].max(0)
        s = float((hi - lo).max())
        if s < .2:
            continue
        d = min(R_.find_nearest(V[v])[3] or 9 for v in vs[::max(1, len(vs) // 60)])
        if d > .07:
            out.append((s, lo, hi, len(vs), d))
    out.sort(key=lambda q: -q[0])
    print('ROOM %-24s %5d pieces, %d groups loose' % (n[8:], N, len(out)), flush=True)
    for s, lo, hi, k, d in out[:30]:
        print('  LOOSE %5.2f m, %.2f off, at %s  size %s  %d points' % (s, d, [round(float(e), 2) for e in (lo + hi) / 2 * [1, -1, 1]], [round(float(e), 2) for e in hi - lo], k), flush=True)
