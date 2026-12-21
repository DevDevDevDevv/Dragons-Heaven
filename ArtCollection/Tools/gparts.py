"""gparts.py "<short> [step] [lod] [clips] [min_cm] [pairfilter]" (needs Blender for its BVH): do the machine's moving parts run
through one another in any clip? For every frame the parts are placed where the pose puts them, and every pair that is not
joined at a joint is tested surface against surface. Where two parts cross at rest (a ring round a drum, a neck in a collar)
they are meant to, so crossings near those places are left out. What is reported is how long the line of crossing is.
Cylinders are left to gaudit.py."""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np
import rigkit as rk
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
short = a[0]
step = int(a[1]) if len(a) > 1 else 3
lod = a[2] if len(a) > 2 else 'LOD1'
only = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None
least = float(a[4]) / 100 if len(a) > 4 else .08
pf = a[5].split(',') if len(a) > 5 else None
R = importlib.import_module(short + '_rig')
CL = importlib.import_module(short + '_clips')
t0 = time.time()
m = importlib.import_module(short + '_model').make(lod)
G = {}
for o, g, b in m.parts:
    if isinstance(b, str) and g.nv and not b.startswith('hyd_'):
        V, F = G.setdefault(b, ([], []))
        k = sum(len(v) for v in V)
        V.append(g.pos())
        F.extend([[i + k for i in f] for f in g.F])
PAR = {b[0]: b[3] for b in R.bone_list()}
P, FC, BS, T0 = {}, {}, {}, {}
for b, (V, F) in G.items():
    P[b] = np.concatenate(V)
    G[b] = F
    FC[b] = np.array([P[b][f].mean(0) for f in F])
    BS[b] = (P[b].mean(0), float(np.linalg.norm(P[b] - P[b].mean(0), axis=1).max()))
    T0[b] = BVHTree.FromPolygons(P[b].tolist(), F)
names = sorted(P)
PAIRS, DES = [], {}
D0 = .14
for i, A in enumerate(names):
    for B in names[i + 1:]:
        if PAR.get(A) == B or PAR.get(B) == A:
            continue
        if pf and not (A in pf or B in pf):
            continue
        PAIRS.append((A, B))
        if np.linalg.norm(BS[A][0] - BS[B][0]) < BS[A][1] + BS[B][1]:
            ov = T0[A].overlap(T0[B])
            if ov:
                DES[(A, B)] = (FC[A][sorted({i for i, j in ov})], FC[B][sorted({j for i, j in ov})])
print('PARTS setup', round(time.time() - t0, 1), 's', len(names), 'parts', len(PAIRS), 'pairs,', len(DES), 'cross at rest by design', flush=True)


def near(X, S):
    return np.sqrt(((X[:, None, :] - S[None, :, :]) ** 2).sum(-1)).min(1)


worst, where = {}, {}
for cn, fn in CL.CLIPS.items():
    if only and cn not in only:
        continue
    c = fn()
    p = R.finish(c, rk.cloud_cache(short)[0])
    for f in range(0, c.n + 1, step):
        tr, Cw = {}, {}
        for b in names:
            if b in p.D:
                Rb, tb = p.D[b][0][f], p.D[b][1][f]
                Cw[b] = Rb @ BS[b][0] + tb
        for A, B in PAIRS:
            if A not in Cw or B not in Cw or np.linalg.norm(Cw[A] - Cw[B]) > BS[A][1] + BS[B][1]:
                continue
            for b in (A, B):
                if b not in tr:
                    tr[b] = BVHTree.FromPolygons((P[b] @ p.D[b][0][f].T + p.D[b][1][f]).tolist(), G[b])
            ov = tr[A].overlap(tr[B])
            if not ov:
                continue
            ia = np.array([i for i, j in ov]); ib = np.array([j for i, j in ov])
            ca, cb = FC[A][ia], FC[B][ib]
            if (A, B) in DES:
                k = (near(ca, DES[(A, B)][0]) > D0) & (near(cb, DES[(A, B)][1]) > D0)
                ca, cb = ca[k], cb[k]
            if len(ca) < 2:
                continue
            cw = ca @ p.D[A][0][f].T + p.D[A][1][f]
            e = float(np.linalg.norm(cw.max(0) - cw.min(0)))
            if e > least:
                where.setdefault((A, B), {})
                if e > where[(A, B)].get(cn, (0, 0))[0]:
                    where[(A, B)][cn] = (e, f)
                if (A, B) not in worst or e > worst[(A, B)][0]:
                    worst[(A, B)] = (e, cn, f, tuple(ca.mean(0)), tuple(cb.mean(0)), len(ca))
print(f'PARTS {short} {lod}: every {step}th frame, {round(time.time() - t0, 1)} s')
rows = []
for (A, B), v in sorted(worst.items(), key=lambda t: -t[1][0]):
    cl = ' '.join(f'{k}:{round(e[0] * 100)}@{e[1]}' for k, e in sorted(where[(A, B)].items(), key=lambda t: -t[1][0]))
    rows.append(f'   {A:11s} x {B:11s} {v[0] * 100:5.0f} cm ({v[5]} faces) worst {v[1]} f{v[2]}; on {A} ({v[3][0]:.2f}, {v[3][1]:.2f}, {v[3][2]:.2f}), on {B} ({v[4][0]:.2f}, {v[4][1]:.2f}, {v[4][2]:.2f}) | {cl}')
print('   no part runs through another' if not rows else '\n'.join(rows[:70]))
if len(rows) > 70:
    print(f'   ... and {len(rows) - 70} more pairs')
