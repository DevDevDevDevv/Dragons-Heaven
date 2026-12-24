"""What stands aboard is solid in the shape it is drawn in: draws every piece of furniture alone, feels it from above and below, and writes its shape as few upright boxes.
    run.ps1 dh_ship\\solids.py "[KIND,KIND]"        writes solids.json beside airship.json's tools; plan_solid.py puts the boxes from it (no entry: one box as before)
Key: kind and size and what it looks like (its number in the plan). A box: [x, y, z, l, w, h] in the frame of the piece."""
import collections
import json
import math
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'dh_city')]
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from inside_shell import *
import inside_things as T
import inside_marks
import inside_more
import inside_third

DATA = os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
P = json.load(open(os.environ.get('DH_PLAN') or os.path.join(DATA, 'airship.json'), encoding='utf-8'))
OUT = os.path.join(HERE, 'solids.json')
PAPER = {'library', 'records', 'intel', 'bindery', 'chart', 'archive', 'training', 'adjutant', 'listening'}
HEAD = 1.85                                                              # she stands upright under what is higher
FLAT = .16                                                               # differences she does not notice


def draw(kind, l, w, h, seed):
    k = Kit(1)
    k.zones, k.indoor = (), 1
    T.put(k, kind, l, w, h, seed)
    return k


LEAVES = {'palm', 'orange_tree', 'planter'}                               # leaves give way: only the pot and the stem stop her


def feel(k, l, w, h, leaves=False):
    """the drawn piece as heights over a grid: top of what stands on the floor, and what hangs over it higher than she is"""
    if not k.v:
        return None
    V = np.concatenate([np.asarray(v, float).reshape(-1, 3) for v in k.v])
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in f) for f in k.f if len(f) > 2])
    c = float(np.clip(max(l, w) / 44, .07, .2))
    lo, hi = V.min(0), V.max(0)
    # what sticks out of the place it has in the plan does not count: the rooms keep their ways free
    a, b = np.maximum(lo[:2], [-l / 2 - .05, -w / 2 - .05]), np.minimum(hi[:2], [l / 2 + .05, w / 2 + .05])
    n = np.maximum(np.ceil((b - a) / c - .01).astype(int), 1)
    d = (b - a) / n
    hits = [[[] for _ in range(n[1])] for _ in range(n[0])]
    g = np.floor((V[:, :2] - a) / d - 1e-6).astype(int)
    for (i, j), z in zip(g, V[:, 2]):
        if 0 <= i < n[0] and 0 <= j < n[1]:
            hits[i][j].append(z)
    down = Vector((0, 0, -1))
    for i in range(n[0]):
        for j in range(n[1]):
            for u, v in ((.5, .5), (.2, .3), (.8, .7)):
                z = hi[2] + 1
                for _ in range(14):
                    q = tree.ray_cast(Vector((a[0] + (i + u) * d[0], a[1] + (j + v) * d[1], z)), down)[0]
                    if q is None:
                        break
                    hits[i][j].append(q.z)
                    z = q.z - .004
    top, low, high = np.zeros(tuple(n)), np.zeros(tuple(n)), np.zeros(tuple(n))
    AX = [Vector(q) for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]

    def shut(i, j, z0, z1):
        """the hollow of a cupboard or a container is not a place to stand in: no side of it is open"""
        x, y = a[0] + (i + .5) * d[0], a[1] + (j + .5) * d[1]
        return not any(all(tree.ray_cast(Vector((x, y, z0 + (z1 - z0) * q)), v)[0] is None for q in (.2, .5, .8)) for v in AX)
    for i in range(n[0]):
        for j in range(n[1]):
            t = 0.
            for z in sorted(hits[i][j]):
                if leaves and z > 1.0:
                    break
                if z > h + .6 and z - t >= HEAD:                         # chains and hoists over it, higher than the piece itself
                    break
                if z - t >= HEAD and high[i, j] == 0 and not shut(i, j, t, z):
                    low[i, j] = z                                        # from here on it hangs over her
                    high[i, j] = z
                elif high[i, j]:
                    high[i, j] = z
                else:
                    t = max(t, z)
            top[i, j] = t if t > .1 else 0.
    return top, low, high, a, d


def cover(H, A, most, least):
    """few boxes from the floor up that follow the heights: each time the one that gains most; to fill air counts against it"""
    n0, n1 = H.shape
    C, out = np.zeros_like(H), []
    v = np.sort(H[H > 0])
    if not len(v):
        return out
    lv, g = [], [v[0]]
    for q in v[1:]:                                                      # heights that lie close together are one
        if q - g[0] > .07:
            lv.append((len(g), float(np.quantile(g, .7))))
            g = []
        g.append(q)
    lv.append((len(g), float(np.quantile(g, .7))))
    lv = [q[1] for q in sorted(lv, reverse=True)[:14]]
    whole = H.sum() * A
    I, J = np.triu_indices(n0)
    while len(out) < most:
        best = (0,)
        for t in lv:
            w = np.where(H >= t - .1, np.maximum(np.minimum(H, t) - C, 0), np.maximum(H - C, 0) - 1.6 * (t - np.maximum(H, C)).clip(0))
            S = np.vstack([np.zeros((1, n1)), np.cumsum(w, 0)])
            R = np.cumsum(S[J + 1] - S[I], 1)
            R = np.hstack([np.zeros((len(I), 1)), R])
            m = np.minimum.accumulate(R, 1)
            G = R - m
            e = int(G.argmax())
            r, c1 = divmod(e, n1 + 1)
            if G[r, c1] > best[0]:
                c0 = int(np.nonzero(R[r, :c1 + 1] == m[r, c1])[0][0])
                best = (float(G[r, c1]), int(I[r]), int(J[r]) + 1, c0, c1, t)
        if best[0] * A < max(least * whole, .006):
            break
        _, i0, i1, j0, j1, t = best
        out.append((i0, i1, j0, j1, t))
        C[i0:i1, j0:j1] = np.maximum(C[i0:i1, j0:j1], t)
    # a box that lies in another one is not needed
    return [b for i, b in enumerate(out) if not any(j != i and c[0] <= b[0] and c[1] >= b[1] and c[2] <= b[2] and c[3] >= b[3] and c[4] >= b[4] for j, c in enumerate(out))]


def boxes(k, l, w, h, kind=''):
    s = feel(k, l, w, h, kind in LEAVES)
    if s is None:
        return None, 0
    top, low, high, a, d = s
    A = float(d[0] * d[1])
    plan = l * w * h
    off = float((h - np.minimum(top, h)).sum() * A) + max(0., l * w - top.size * A) * h
    if off < .14 * plan and not (top > h + .25).mean() > .15:
        return None, off / plan                                          # the one box of the plan fits
    big = max(l, w)
    out = []
    for i0, i1, j0, j1, t in cover(top, A, 2 if kind in LEAVES or kind == 'column' else 24 if big > 7 else 10 if big > 3 else 5, .02 if big > 7 else .04 if big > 3 else .07):
        out.append([a[0] + (i0 + i1) / 2 * d[0], a[1] + (j0 + j1) / 2 * d[1], t / 2, (i1 - i0) * d[0], (j1 - j0) * d[1], t])
    if kind == 'palm':                                                   # its stem
        out.append([0., 0., 1.4, .3, .3, 2.8])
    if high.any() and (high > 0).mean() > .08 and kind != 'column':                           # what hangs: from the lowest of it to its top
        z0 = float(np.quantile(low[low > 0], .1))
        for i0, i1, j0, j1, t in cover(np.where(high > 0, np.maximum(high - z0, .1), 0), A, 5 if big > 3 else 2, .08):
            out.append([a[0] + (i0 + i1) / 2 * d[0], a[1] + (j0 + j1) / 2 * d[1], z0 + t / 2, (i1 - i0) * d[0], (j1 - j0) * d[1], t])
    return [[round(float(e), 3) for e in b] for b in out], off / plan


if __name__ == '__main__':
    arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = set(arg[0].split(',')) if arg and arg[0] != 'all' else None
    res = json.load(open(OUT, encoding='utf-8')) if only and os.path.exists(OUT) else {}
    stat, t0, made = collections.defaultdict(list), time.time(), {}
    jobs = [('%s|%s|%s|%s|%d' % (q[0], *q[6:9], i), q[0], q[1], *q[6:9], i * 13 + 5) for i, q in enumerate(P['props'])]
    seen = {}
    for q in P['station']['props']:                                      # the same numbers as in station.py
        kind, l, w, h = q[0], *q[6:9]
        n = seen[kind, l, w, h] = seen.get((kind, l, w, h), -1) + 1
        many = dict(container=4, crates=3, crate=3, crate_big=3).get(kind, 2 if kind in ('shelf', 'bookcase', 'bunk', 'table') else 1)
        if n < many:
            jobs.append(('S|%s|%s|%s|%s' % (kind, l, w, h) + '|%d' % n, kind, '', l, w, h, 11 + n * 17))
    for key, kind, rm, l, w, h, seed in jobs:
        if only and kind not in only or kind in ('chair', 'mat', 'curtain', 'clothes_line', 'chest'):
            continue
        kd = 'books_both' if kind == 'shelf' and rm in PAPER else 'prep_table' if kind == 'workbench' and rm in ('galley', 'pantry') else kind
        if kd not in T.THINGS:
            continue
        b, off = boxes(draw(kd, l, w, h, seed), l, w, h, kind)
        res.pop(key, None)
        if b:
            res[key] = b
        stat[kind].append((len(b) if b else 1, off, bool(b)))
    json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
    for k, v in sorted(stat.items(), key=lambda q: -sum(e[0] for e in q[1])):
        print('%-18s %3d pieces %4d boxes, off %.2f, shaped %d' % (k, len(v), sum(e[0] for e in v), np.mean([e[1] for e in v]), sum(e[2] for e in v)))
    print('all: %d pieces, %d boxes, %.0f s' % (sum(map(len, stat.values())), sum(e[0] for v in stat.values() for e in v), time.time() - t0))
