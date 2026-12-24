"""Compares what is drawn with what is solid, room by room, between the knee and the head of whoever stands there.
    run.ps1 dh_ship\\drawn.py "[room ...]"
AIR: solid, but nothing drawn within a hand's breadth or two.  GHOST: drawn, but one walks through."""
import collections
import json
import math
import os
import sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
A = json.load(open(os.path.join(DATA, 'airship.json'), encoding='utf-8'))
B = json.load(open(os.path.join(DATA, 'airship_solid.json'), encoding='utf-8'))
ALL = [(b, B['kinds'][b[8]]) for g, L in B['groups'].items() if g not in ('Station', 'Gangways') for b in L if not (len(b) > 9 and b[9])]
C = .1


def grow(M, n):
    for _ in range(n):
        O = M.copy()
        for ax in range(3):
            a, b = [slice(None)] * 3, [slice(None)] * 3
            a[ax], b[ax] = slice(1, None), slice(None, -1)
            O[tuple(a)] |= M[tuple(b)]
            O[tuple(b)] |= M[tuple(a)]
        M = O
    return M


def heaps(P, r):
    key = collections.defaultdict(list)
    for p in P:
        key[tuple((p // r).astype(int))].append(p)
    left, out = set(key), []
    while left:
        a, got = [left.pop()], []
        while a:
            c = a.pop()
            got += key[c]
            for d in np.ndindex(3, 3, 3):
                e = (c[0] + d[0] - 1, c[1] + d[1] - 1, c[2] + d[2] - 1)
                if e in left:
                    left.discard(e)
                    a.append(e)
        out.append(np.array(got))
    return sorted(out, key=lambda q: -len(q))


only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
sums = collections.Counter()
LIN = {}
hist = collections.Counter()
for r in A['rooms']:
    f = os.path.join(HERE, '..', '..', 'Environment', 'Ship', 'Inside', 'SM_DH_S_%s.fbx' % r['id'])
    if only and r['id'] not in only or not os.path.exists(f):
        continue
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    bpy.ops.import_scene.fbx(filepath=f)
    b = r['box']
    lo = np.array([b[0] + .1, b[1] + .1, r['z'] + .35])
    N = np.ceil((np.array([b[2] - .1, b[3] - .1, r['z'] + 1.75]) - lo) / C).astype(int)
    D, S = np.zeros(N, bool), np.zeros(N, bool)
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        m = o.data
        m.calc_loop_triangles()
        V = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get('co', V)
        M = np.array(o.matrix_world)
        V = (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * [1, -1, 1]
        F = np.empty(len(m.loop_triangles) * 3, int)
        m.loop_triangles.foreach_get('vertices', F)
        T = V[F.reshape(-1, 3)]
        T = T[(T[:, :, 2].max(1) > lo[2]) & (T[:, :, 2].min(1) < lo[2] + N[2] * C)]
        L = np.max([np.linalg.norm(T[:, i] - T[:, i - 1], axis=1) for i in range(3)], axis=0)
        W = np.maximum(np.ceil(L / (C * .8)).astype(int), 1)
        for n in np.unique(W):
            t = T[W == n]
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    q = np.floor((t[:, 0] * (i / n) + t[:, 1] * (j / n) + t[:, 2] * (1 - (i + j) / n) - lo) / C).astype(int)
                    q = q[((q >= 0) & (q < N)).all(1)]
                    D[q[:, 0], q[:, 1], q[:, 2]] = True
    G = [lo[i] + (np.arange(N[i]) + .5) * C for i in range(3)]
    # how far the drawn wall stands out into the room, for every hand's breadth along it: ribs, pillars, panels
    lin = []
    gaps = [(d[e][0], d[e][1], d['w'] / 2 + .25) for d in A['doors'] for e in ('from', 'to')] + [(d[e][0], d[e][1], d['w'] / 2 + .25) for q in A['stairs'] for d in q['doors'] for e in ('from', 'to')]
    gaps += [(o['wall'][0], o['wall'][1], .8) for v in A['vents'] for o in v['openings']] + [(w['at'][0], w['at'][1], w['w'] / 2 + .3) for w in A['ways']] + [(l['at'][0], l['at'][1], 1.3) for l in A['ladders']]
    gaps += [(p['at'][0], p['at'][1], .7) for p in A['places'] if p.get('room') == r['id']]
    o = r['outline']
    lvl = D[:, :, 2:].sum(2) >= 4                                        # not a single pipe or a sill, but something that stands
    for a, c in zip(o, o[1:] + o[:1]):
        L = math.dist(a, c)
        d = np.array([(c[0] - a[0]) / L, (c[1] - a[1]) / L])
        n = np.array([-d[1], d[0]])                                      # the outline turns so that the room lies on this side
        u = np.arange(C / 2, L, C)
        dep = np.zeros(len(u))
        for t in np.arange(.15, .75, C):
            q = np.array(a) + u[:, None] * d + n * t
            i = np.floor((q - lo[:2]) / C).astype(int)
            ok = ((i >= 0) & (i < N[:2])).all(1)
            hit = np.zeros(len(u), bool)
            hit[ok] = lvl[i[ok, 0], i[ok, 1]]
            dep = np.where(hit, t + C / 2, dep)
        for j, x in enumerate(u):
            q = np.array(a) + x * d
            if any(math.hypot(q[0] - g[0], q[1] - g[1]) < g[2] + .3 and abs(z_ - r['z']) < 99 for g, z_ in ((g, r['z']) for g in gaps)):
                dep[j] = 0
            # what is furniture has its own boxes
            hist[round(float(dep[j]), 1)] += 1
        lin.append((a, c, dep.tolist()))
    LIN[r['id']] = lin
    for q, kind in ALL:
        x, y, z, l, w, h, pitch, yaw = q[:8]
        e = math.hypot(l, w, h) / 2 + .2
        if x + e < lo[0] or x - e > G[0][-1] or y + e < lo[1] or y - e > G[1][-1] or z + e < lo[2] or z - e > G[2][-1]:
            continue
        s = [slice(*np.searchsorted(G[i], ((x, y, z)[i] - e, (x, y, z)[i] + e))) for i in range(3)]
        gx, gy, gz = np.meshgrid(*(G[i][s[i]] - (x, y, z)[i] for i in range(3)), indexing='ij')
        p, a = math.radians(pitch), math.radians(yaw)
        X = np.array([math.cos(p) * math.cos(a), math.cos(p) * math.sin(a), math.sin(p)])
        Y = np.array([-math.sin(a), math.cos(a), 0])
        Z = np.cross(X, Y)
        on = np.ones(gx.shape, bool)
        for v, k in ((X, l), (Y, w), (Z, h)):
            on &= np.abs(gx * v[0] + gy * v[1] + gz * v[2]) <= k / 2 + .05
        S[tuple(s)] |= on
    # chairs and leaves give way on purpose, chests are things of their own
    free = np.zeros(N, bool)
    for k, rm, x, y, zz, yaw, l, w, h in A['props']:
        if rm == r['id'] and k in ('chair', 'mat', 'curtain', 'clothes_line', 'chest', 'palm', 'orange_tree', 'planter'):
            e = math.hypot(l, w) / 2 + .25
            i = [slice(*np.searchsorted(G[j], (c - e, c + e))) for j, c in ((0, x), (1, y))]
            free[i[0], i[1]] = True
    rim = S & ~(np.roll(S, 1, 0) & np.roll(S, -1, 0) & np.roll(S, 1, 1) & np.roll(S, -1, 1))
    air = rim & ~grow(D, 3) & ~free
    ghost = D & ~grow(S, 3) & ~free
    for what, M in (('AIR', air), ('GHOST', ghost)):
        for h in heaps(np.argwhere(M) * C + lo + C / 2, .3):
            if len(h) < (60 if what == 'AIR' else 40):
                break
            a, c = h.min(0), h.max(0)
            m = (a + c) / 2
            near = sorted((math.dist(p[2:4], m[:2]), p[0]) for p in A['props'] if p[1] == r['id'])[:2]
            sums[what] += 1
            print('%-6s %-14s x %.1f..%.1f y %.1f..%.1f z +%.1f..%.1f  %d  %s' % (what, r['id'], a[0], c[0], a[1], c[1], a[2] - r['z'], c[2] - r['z'], len(h), ['%s %.1f' % (n, d) for d, n in near]), flush=True)
print(dict(sums))
print('how far the drawn walls stand out, tenths of a metre along them:', sorted(hist.items()))
if not only:                                                             # what stands out half a metre and more becomes solid: posts.json, read by plan_check.py and plan_solid.py
    out = []
    for r in A['rooms']:
        P_ = [p[2:8] for p in A['props'] if p[1] == r['id']]
        for a, c, d in LIN.get(r['id'], ()):
            L = math.dist(a, c)
            e, run = ((c[0] - a[0]) / L, (c[1] - a[1]) / L), None
            for j, v in enumerate(d + [0]):
                if v >= .45:
                    run = run or [j, j, []]
                    run[1] = j
                    run[2].append(v)
                elif run:
                    u, ln, m = (run[0] + run[1] + 1) / 2 * C, (run[1] - run[0] + 1) * C, min(sorted(run[2])[len(run[2]) // 2], .65)
                    x, y = a[0] + e[0] * u - e[1] * m / 2, a[1] + e[1] * u + e[0] * m / 2
                    near = False                                         # a piece of furniture has boxes of its own
                    for px, py, _, yaw, l, w in P_:
                        q, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                        near |= abs((x - px) * q + (y - py) * s_) < l / 2 + .25 + ln / 3 and abs((y - py) * q - (x - px) * s_) < w / 2 + .25 + ln / 3
                    if not near and ln >= .3:
                        out.append([r['id'], round(x, 2), round(y, 2), round(math.degrees(math.atan2(e[1], e[0])), 1), round(ln, 2), round(m, 2), 3.])
                    run = None
        if r['id'] == 'dome':                                            # the bench along its low wall
            o = r['outline']
            for a, c in zip(o, o[1:] + o[:1]):
                L = math.dist(a, c)
                e = ((c[0] - a[0]) / L, (c[1] - a[1]) / L)
                out.append(['dome', round((a[0] + c[0]) / 2 - e[1] * .34, 2), round((a[1] + c[1]) / 2 + e[0] * .34, 2), round(math.degrees(math.atan2(e[1], e[0])), 1), round(L - .8, 2), .68, .47])
    json.dump(out, open(os.path.join(HERE, 'posts.json'), 'w', newline='\n'), separators=(',', ':'))
    print(len(out), 'pillars and ledges')
