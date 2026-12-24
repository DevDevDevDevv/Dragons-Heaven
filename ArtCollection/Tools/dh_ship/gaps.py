"""Finds every place aboard where she can fall: through a gap out of the ship, or over an edge without a railing.
    run.ps1 dh_ship\\gaps.py "[CELL]"        reads airship.json and airship_solid.json (DH_PLAN: another airship.json, the solids beside it)
Works on a grid. A column of air wide and high enough for her is where she can be; from the hiding place in the hold it spreads as she can walk, jump, climb and fall.
'OUT' lines: where that air leaves the ship while she flies (all hatches shut). 'EDGE' lines: floor beside a drop of more than 2.5 m with nothing before it."""
import collections
import json
import math
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
PLAN = os.environ.get('DH_PLAN') or os.path.join(DATA, 'airship.json')
A = json.load(open(PLAN, encoding='utf-8'))
B = json.load(open(os.path.join(os.path.dirname(PLAN), 'airship_solid.json'), encoding='utf-8'))
arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
C = float(arg[0]) if arg else .2
if not arg:
    arg = ['.2']
LO, HI = np.array([-112., -72., 2.]), np.array([136., 72., 82.])
N = np.ceil((HI - LO) / C).astype(int)
R = .32                                                                  # her capsule: 32 cm wide on each side, 1.74 m high, steps of 42 cm
S = np.zeros(N, bool)                                                    # solid
K = np.zeros(N, np.uint8)                                                # 1 floor, 2 stair, 3 rail, 4 thing
kinds = B['kinds']


def fill(b, code):
    x, y, z, l, w, h, pitch, yaw = b[:8]
    p, q = math.radians(pitch), math.radians(yaw)
    F = np.array([math.cos(p) * math.cos(q), math.cos(p) * math.sin(q), math.sin(p)])
    Rt = np.array([-math.sin(q), math.cos(q), 0])
    U = np.cross(F, Rt)
    ext = np.abs(F) * l / 2 + np.abs(Rt) * w / 2 + np.abs(U) * h / 2
    c = np.array([x, y, z])
    a = np.maximum(np.floor((c - ext - LO) / C).astype(int), 0)
    e = np.minimum(np.ceil((c + ext - LO) / C).astype(int) + 1, N)
    if (e <= a).any():
        return
    X = [LO[i] + (np.arange(a[i], e[i]) + .5) * C - c[i] for i in range(3)]
    # a thin wall still fills the cell it stands in
    m = [max(v / 2, C * .52) for v in (l, w, h)]
    if not pitch and yaw % 90 == 0:
        if yaw % 180:
            m = [m[1], m[0], m[2]]
        s = tuple(slice(a[i] + np.searchsorted(X[i], -m[i]), a[i] + np.searchsorted(X[i], m[i])) for i in range(3))
        S[s] = True
        K[s] = np.maximum(K[s], code)
        return
    gx, gy, gz = np.meshgrid(*X, indexing='ij')
    inside = np.ones(gx.shape, bool)
    for ax, k in ((F, m[0]), (Rt, m[1]), (U, m[2])):
        inside &= np.abs(gx * ax[0] + gy * ax[1] + gz * ax[2]) <= k
    s = tuple(slice(a[i], e[i]) for i in range(3))
    S[s] |= inside
    K[s] = np.where(inside, np.maximum(K[s], code), K[s])


CODE = dict(floor=1, stair=2, rail=3)
for g, L in B['groups'].items():
    if g in ('Station', 'Gangways'):
        continue
    for b in L:
        if len(b) > 9 and b[9]:
            continue
        fill(b, CODE.get(kinds[b[8]], 4 if kinds[b[8]] in ('thing', 'soft', 'machine') else 0))
# what is shut while she flies
for w in A['ways']:
    x, y, z = w['at']
    if w['kind'] == 'ladder':
        fill([x, y, z - .14, 1.45, 1.45, .24, 0, 0], 1)
    elif w['kind'] != 'ramp':
        ax = abs(w['out'][0] - x) > abs(w['out'][1] - y)
        s = .12 * np.sign((w['out'][0] - x) if ax else (w['out'][1] - y))
        fill([x + s * ax, y + s * (not ax), z + w['h'] / 2, .14 if ax else w['w'], w['w'] if ax else .14, w['h'], 0, 0], 0)
def skin(name, at=(0, 0, 0)):
    """the hull is solid as it is drawn: its triangles, as points closer than a cell"""
    import bpy
    old = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, '..', '..', 'Environment', 'Ship', 'Exports', 'SM_DH_S_%s.fbx' % name))
    for o in set(bpy.data.objects) - old:
        if o.type != 'MESH':
            continue
        m = o.data
        m.calc_loop_triangles()
        V = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get('co', V)
        M = np.array(o.matrix_world)
        V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        V = V * [1, -1, 1] + np.array(at)
        F = np.empty(len(m.loop_triangles) * 3, int)
        m.loop_triangles.foreach_get('vertices', F)
        P3 = V[F.reshape(-1, 3)]
        L = np.max([np.linalg.norm(P3[:, i] - P3[:, i - 1], axis=1) for i in range(3)], axis=0)
        for n in np.unique(np.ceil(L / (C * .45)).astype(int)):
            T3 = P3[np.ceil(L / (C * .45)).astype(int) == n]
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    q = ((T3[:, 0] * (i / n) + T3[:, 1] * (j / n) + T3[:, 2] * (1 - (i + j) / n) - LO) / C).astype(int) if n else ((T3[:, 0] - LO) / C).astype(int)
                    q = q[((q >= 0) & (q < N)).all(1)]
                    S[q[:, 0], q[:, 1], q[:, 2]] = True


if '--' in sys.argv:                                                     # in Blender: with the hull, and the great door shut
    sj = json.load(open(os.path.join(DATA, 'ship.json'), encoding='utf-8'))
    for q in sj['pieces']:
        if q['solid']:
            skin(q['mesh'][8:], q['at'])
    skin('door', sj['door'])
    r_ = sj['ramp']
    skin('ramp', (r_[0] - 27, 0, r_[2] - .9))
for l in A['lifts']:
    fill([l['at'][0], l['at'][1], l['floors'][0] - .08, l['l'] - .06, l['w'] - .06, .18, 0, 0], 1)
    for z in l['floors']:
        for dx, dy, a, b in ((0, l['w'] / 2 + .08, l['l'] + .24, .08), (0, -l['w'] / 2 - .08, l['l'] + .24, .08), (l['l'] / 2 + .08, 0, .08, l['w'] + .08), (-l['l'] / 2 - .08, 0, .08, l['w'] + .08)):
            fill([l['at'][0] + dx, l['at'][1] + dy, z + .6, a, b, 1.2, 0, 0], 3)
print('grid %s, %.0f %% solid' % (tuple(N), 100 * S.mean()), flush=True)

# ---- where her body fits, feet at the bottom of the cell
r = int(math.ceil(R / C))
disc = [(i, j) for i in range(-r, r + 1) for j in range(-r, r + 1) if math.hypot(max(abs(i) - .5, 0), max(abs(j) - .5, 0)) * C < R - .5 * C]


def shift(M, i, j):
    O = np.zeros_like(M)
    O[max(i, 0):N[0] + min(i, 0), max(j, 0):N[1] + min(j, 0)] = M[max(-i, 0):N[0] - max(i, 0), max(-j, 0):N[1] - max(j, 0)]
    return O


W = np.zeros_like(S)
for i, j in disc:
    W |= shift(S, i, j)
TALL = float(arg[1]) if len(arg) > 1 else 1.74                            # .95: crouching
hi = int(round(TALL / C))
Bad = np.zeros_like(S)
for k in range(0, hi):
    Bad[:, :, :N[2] - k] |= W[:, :, k:]
Free = ~Bad
Free[:, :, N[2] - hi:] = False
del Bad
Sup = np.zeros_like(S)                                                   # something under her feet
Sup[:, :, 1:] = W[:, :, :-1]
Stand = Free & Sup
print('places to stand: %.0f m2' % (Stand.sum() * C * C), flush=True)


def cell(p):
    return tuple(np.clip(((np.array(p) - LO) / C).astype(int), 0, N - 1))


# ---- the inside: rooms, passages, stairs, shafts
In = np.zeros_like(S)


def room(x0, y0, z0, x1, y1, z1, m=.35):
    a, b = cell((x0 - m, y0 - m, z0 - .6)), cell((x1 + m, y1 + m, z1 + .4))
    In[a[0]:b[0] + 1, a[1]:b[1] + 1, a[2]:b[2] + 1] = True


for q in A['rooms']:
    b = q['box']
    room(b[0], b[1], q['z'], b[2], b[3], q['z'] + q['h'])
    for u in q.get('up', ()):
        room(u[0], u[1], q['z'], u[2], u[3], u[4])
    for u in q.get('wells', ()):
        room(u[0], u[1], q['z'] - 9, u[2], u[3], q['z'])
for d in A['doors'] + [d for s in A['stairs'] for d in s['doors']]:
    (x, y, z), (u, v, _) = d['from'], d['to']
    w = d['w'] / 2
    if d['along'] == 'x':
        room(min(x, u), y - w, z, max(x, u), y + w, z + d['h'])
    else:
        room(x - w, min(y, v), z, x + w, max(y, v), z + d['h'])
for s in A['stairs']:
    b = s['box']
    room(b[0], b[1], s['floors'][0], b[2], b[3], s['top'])
for l in A['ladders']:
    room(l['at'][0] - .6, l['at'][1] - .6, l['z'][0], l['at'][0] + .6, l['at'][1] + .6, l['z'][1])
for l in A['lifts']:
    room(l['at'][0] - l['l'] / 2, l['at'][1] - l['w'] / 2, l['floors'][0], l['at'][0] + l['l'] / 2, l['at'][1] + l['w'] / 2, l['floors'][-1] + 3)

# ---- everywhere she could get if she could fly: whatever leaves the inside is a hole
seeds = [cell((q[0], q[1], q[2] + .3)) for q in [p['at'] for p in A['places']]]
Seen = np.zeros_like(S)
front = np.zeros_like(S)
for s in seeds:
    for dz in range(4):
        if s[2] + dz < N[2] and Free[s[0], s[1], s[2] + dz]:
            front[s[0], s[1], s[2] + dz] = True
idx = np.argwhere(front)
Seen[front] = True
Out = []
while len(idx):
    nx = []
    for ax in range(3):
        for s in (-1, 1):
            q = idx.copy()
            q[:, ax] += s
            q = q[(q[:, ax] >= 0) & (q[:, ax] < N[ax])]
            ok = Free[q[:, 0], q[:, 1], q[:, 2]] & ~Seen[q[:, 0], q[:, 1], q[:, 2]]
            q = q[ok]
            if len(q):
                q = np.unique(q, axis=0)
                Seen[q[:, 0], q[:, 1], q[:, 2]] = True
                inn = In[q[:, 0], q[:, 1], q[:, 2]]
                if (~inn).any():
                    Out.append(q[~inn])
                nx.append(q[inn])
    idx = np.concatenate(nx) if nx else np.zeros((0, 3), int)


def clusters(P, reach):
    """points to heaps, by a coarse grid"""
    P = np.asarray(P, float) * C + LO + C / 2
    key = collections.defaultdict(list)
    for i, p in enumerate(P):
        key[tuple((p // reach).astype(int))].append(i)
    left, out = set(key), []
    while left:
        a = [left.pop()]
        got = []
        while a:
            c = a.pop()
            got += key[c]
            for d in np.ndindex(3, 3, 3):
                e = (c[0] + d[0] - 1, c[1] + d[1] - 1, c[2] + d[2] - 1)
                if e in left:
                    left.discard(e)
                    a.append(e)
        out.append(P[got])
    return sorted(out, key=lambda q: -len(q))


def where(p):
    n = [q['id'] for q in A['rooms'] if q['box'][0] - 1.5 <= p[0] <= q['box'][2] + 1.5 and q['box'][1] - 1.5 <= p[1] <= q['box'][3] + 1.5 and q['z'] - 1 <= p[2] <= max([q['z'] + q['h']] + [u[4] for u in q.get('up', ())]) + 1]
    n += ['stair.' + s['id'] for s in A['stairs'] if s['box'][0] - 1 <= p[0] <= s['box'][2] + 1 and s['box'][1] - 1 <= p[1] <= s['box'][3] + 1 and s['floors'][0] - 1 <= p[2] <= s['top'] + 1]
    return ' '.join(n)


STEP3 = np.array([N[1] * N[2], N[2], 1])
MARK = np.zeros(int(np.prod(N)), np.int32)


def once(f):
    """every place once, without sorting"""
    MARK[f] = np.arange(len(f), dtype=np.int32)
    return f[MARK[f] == np.arange(len(f), dtype=np.int32)]


def spread(start):
    """how many steps from here to everywhere, until it is below the ship"""
    D = np.full(MARK.shape, -1, np.int16)
    F = Free.reshape(-1)
    q = once(np.asarray(start) @ STEP3)
    D[q] = 0
    n = 0
    while len(q) and n < 900:
        n += 1
        nx = []
        for s in STEP3:
            for w in (s, -s):
                p = q + w                                               # the rim of the grid is never free
                p = p[F[p] & (D[p] < 0)]
                D[p] = n
                nx.append(p)
        q = once(np.concatenate(nx))
        if len(q) and (q % N[2] <= 2).any():
            break
    return D.reshape(N)


for ax in range(3):                                                      # the rim
    s = [slice(None)] * 3
    for e in (0, -1):
        s[ax] = e
        Free[tuple(s)] = False
res = dict(out=[], edge=[])
roof = [q for q in A['rooms'] if q['use'] == 'open'][0]
# from the first cells outside the rooms on: does one come under the ship from there?
for it in range(12 if Out else 0):
    X = np.concatenate(Out)
    P_ = X * C + LO
    rb = roof['box']
    X = X[~((P_[:, 0] > rb[0] - 2) & (P_[:, 0] < rb[2] + 2) & (P_[:, 2] > roof['z'] - 1))]
    if not len(X):
        break
    D = spread(X)
    low = np.argwhere(D[:, :, 2] >= 0)
    if not len(low):
        print('CLOSED: no way under the ship', flush=True)
        break
    v = low[np.argmin(D[low[:, 0], low[:, 1], 2])]
    p = np.array([v[0], v[1], 2])
    way = [p.copy()]
    while D[tuple(p)] > 0:
        for ax, s in ((2, 1), (0, 1), (0, -1), (1, 1), (1, -1), (2, -1)):
            q = p.copy()
            q[ax] += s
            if (q >= 0).all() and (q < N).all() and D[tuple(q)] == D[tuple(p)] - 1:
                p = q
                break
        way.append(p.copy())
    way = np.array(way[::-1]) * C + LO + C / 2
    tight = way[:max(3, int(3 / C))]
    print('WAY OUT  ' + '  '.join('(%.1f %.1f %.1f)' % tuple(w) for w in way[::max(1, len(way) // 9)]), where(way[0]), flush=True)
    a = cell(way[0])
    s3 = tuple(slice(max(v - int(1.2 / C), 0), v + int(1.2 / C) + 1) for v in a)
    Free[s3] = False                                                     # shut, and look for the next one
    Out = [o[Free[o[:, 0], o[:, 1], o[:, 2]]] for o in Out]
    Out = [o for o in Out if len(o)]

for q in clusters(np.concatenate(Out), 1.0) if Out else []:
    a, b = q.min(0), q.max(0)
    print('OUT   x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f  %d  %s' % (a[0], b[0], a[1], b[1], a[2], b[2], len(q), where(q.mean(0))), flush=True)
    res['out'].append([*a, *b])

# ---- edges: she stands, and one step further there is nothing for 2.5 m
deep = int(2.5 / C)
Any = np.zeros_like(S)                                                   # something to land on within 2.5 m below
for k in range(1, deep + 1):
    Any[:, :, k:] |= Stand[:, :, :N[2] - k]
Deck = np.zeros_like(S)                                                  # she stands on a floor or a stair, not on a piece of furniture
for i, j in disc:
    Deck[:, :, 1:] |= shift((K == 1) | (K == 2), i, j)[:, :, :-1]
for i, j in disc:
    Deck[:, :, 1:] &= ~shift(K == 4, i, j)[:, :, :-1]
Drop = Free & Seen & ~Any & ~Stand
E = np.zeros_like(S)
for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    E |= shift(Stand & Seen & Deck, i, j) & Drop
for q in clusters(np.argwhere(E), .8):
    if len(q) * C < .4:
        continue
    a, b = q.min(0), q.max(0)
    print('EDGE  x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f  %d  %s' % (a[0], b[0], a[1], b[1], a[2], b[2], len(q), where(q.mean(0))), flush=True)
    res['edge'].append([*a, *b])
json.dump(res, open(os.path.join(HERE, '..', '..', '..', 'Saved', 'Team', 'ship_gaps.json'), 'w'), default=float)
