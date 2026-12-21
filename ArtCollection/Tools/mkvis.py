"""Which faces can ever be seen? A face hidden by its own rigid part stays hidden in every pose."""
import math, time
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def sphere_dirs(n):
    i = np.arange(n) + .5
    ph = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** .5) * i
    return np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)


def rigid_visibility(objs, model, rays=56, eps=2e-3, grow=1, extra=None):
    """returns {object name: bool array per face}; objs from mkblend.build.
    Every face is probed from its centre and from points close to its corners, then the visible set is grown
    by `grow` rings so nothing at the edge of an opening is lost."""
    t0 = time.time()
    groups, res = {}, {}
    for name, ob in objs.items():
        me = ob.data
        nf = len(me.polygons)
        pi = np.empty(nf, np.int32)
        me.attributes['piece'].data.foreach_get('value', pi)
        pi //= 64
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        nr = np.empty(nf * 3, np.float32)
        me.polygons.foreach_get('normal', nr)
        nr = nr.reshape(-1, 3)
        ce = np.empty(nf * 3, np.float32)
        me.polygons.foreach_get('center', ce)
        ce = ce.reshape(-1, 3)
        polys = [tuple(p.vertices) for p in me.polygons]
        res[name] = np.ones(nf, bool)
        for k in np.unique(pi):
            b = model.parts[k][2]
            key = b if isinstance(b, str) else f'hose{k}'
            groups.setdefault(key, []).append((name, np.nonzero(pi == k)[0], co, polys, ce, nr))
    D = sphere_dirs(rays * 2)
    DV = [Vector(d) for d in D]
    tot = hid = 0
    for key, lst in groups.items():
        V, P, base = [], [], 0
        for name, ids, co, polys, ce, nr in lst:
            used = np.unique(np.concatenate([np.array(polys[i]) for i in ids]))
            mp = {int(v): base + j for j, v in enumerate(used)}
            V += co[used].tolist()
            P += [[mp[v] for v in polys[i]] for i in ids]
            base += len(used)
        tree = BVHTree.FromPolygons(V, P, all_triangles=False)
        cast = tree.ray_cast
        for name, ids, co, polys, ce, nr in lst:
            dots = nr[ids] @ D.T
            # big cells of the far levels are not flat: start the probes above both possible diagonals
            warp = np.array([np.linalg.norm(co[p[0]] - co[p[1]] + co[p[2]] - co[p[3]]) / 4 if len(p) == 4 else 0. for p in (polys[i] for i in ids)], np.float32)
            lift = nr[ids] * (eps + 1.15 * warp)[:, None]
            org = ce[ids] + lift
            out = res[name]
            for q, i in enumerate(ids):
                row = dots[q]
                cand = np.argsort(-row)[:rays]
                cand = cand[row[cand] > .02]
                vis = False
                pts = [org[q]]
                cs = co[list(polys[i])]
                if np.ptp(cs, 0).max() > .03:
                    pts += [cs[j] * .90 + ce[i] * .10 + lift[q] for j in range(0, len(cs), 1 if len(cs) <= 4 else 2)]
                for pt in pts:
                    o = Vector(pt)
                    for c in cand:
                        if cast(o, DV[c], 60.)[0] is None:
                            vis = True
                            break
                    if vis:
                        break
                out[i] = vis
                tot += 1
                hid += not vis
    for name, ob in objs.items():
        polys = [tuple(p.vertices) for p in ob.data.polygons]
        v = res[name]
        for _ in range(grow):
            seen = set()
            for i in np.nonzero(v)[0]:
                seen.update(polys[i])
            v = np.array([v[i] or any(q in seen for q in p) for i, p in enumerate(polys)], bool)
        res[name] = v
    hid = sum(int((~v).sum()) for v in res.values())
    print(f'VIS {tot} faces, {hid} permanently hidden ({100 * hid / max(tot, 1):.0f}%), {time.time() - t0:.0f}s')
    return res


def chart_density(objs, model, vis):
    """density multiplier per chart from the visible share of its area"""
    A, S = {}, {}
    for name, ob in objs.items():
        me = ob.data
        nf = len(me.polygons)
        pc = np.empty(nf, np.int32)
        me.attributes['piece'].data.foreach_get('value', pc)
        ar = np.empty(nf, np.float32)
        me.polygons.foreach_get('area', ar)
        A[name] = (pc, ar)
    k = {}
    # rebuild full chart ids (piece stores chart % 64) by walking the faces in build order
    byobj = {}
    for pi, (o, g, b) in enumerate(model.parts):
        byobj.setdefault(o, []).append((pi, g))
    for name, lst in byobj.items():
        ar, v = A[name][1], vis[name]
        base = 0
        for pi, g in lst:
            n = len(g.F)
            C = np.array(g.C, int)
            if n:
                tot = np.bincount(C, ar[base:base + n], len(g.charts))
                see = np.bincount(C, ar[base:base + n] * v[base:base + n], len(g.charts))
                fr = see / np.maximum(tot, 1e-12)
                for c in range(len(g.charts)):
                    if g.charts[c][1] is None:       # shared charts keep full density
                        k[(pi, c)] = .12 if fr[c] < .02 else (.55 if fr[c] < .25 else 1.)
            base += n
    return k
