"""av_tex.py -- <workdir> <size> : lays out the two atlases and paints the character.
Every part is painted on its own, from its formula coordinates (u, v), its place on the body and the dense master's normals.
Writes <workdir>/tex/{A,B}_{base,orm,normal}.png and uv.pkl (chart coordinates of every face corner)"""
import sys, os, time, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
import ck, mkblend as mb, mkpaint as mp
from mkpaint import fbm, noise, sst, hexs
a = sys.argv[sys.argv.index('--') + 1:]
wd, SIZE = a[0], int(a[1])
TD = os.path.join(wd, 'tex')
os.makedirs(TD, exist_ok=True)
t0 = time.time()
say = lambda *q: print('TEX', round(time.time() - t0), *q, flush=True)
import av_head, av_hair, av_body, av_gear


def make(res):
    ck.RES = res
    av_body.SURF.clear()
    P = [ck.outward(p.done()) for m in (av_head, av_hair, av_body, av_gear) for p in m.build()]
    seen = {}
    for p in P:
        k = seen[p.name] = seen.get(p.name, 0) + 1
        if k > 1:
            p.name += '_x%d' % k
    return P


def to_uv(p, C):
    out = np.zeros_like(C)
    for k in range(p.nc):
        f = p.K == k
        if f.any() and (p.name, k) in lay:
            m, s, q, r = lay[p.name, k]
            c = (C[f] - m) * s
            out[f] = (c[..., ::-1] if r else c) + q
    return out


if __name__ != '__main__':
    raise ImportError('script')
G = make(1.)
print('turned outwards:', *[p.name for p in G if getattr(p, 'turned', 0)])
say('game', sum(len(ck.tris(p.F)[0]) for p in G), 'tris', len(G), 'parts')

# ------------------------------------------------------------------ layout
lay = {}
for A in 'AB':
    R, key = [], []
    for p in G:
        if p.atlas != A:
            continue
        mn, mx = np.full((p.nc, 2), 1e9), np.full((p.nc, 2), -1e9)
        for c in range(4):
            np.minimum.at(mn, p.K, p.C[:, c])
            np.maximum.at(mx, p.K, p.C[:, c])
        for k in range(p.nc):
            if mx[k, 0] >= mn[k, 0]:
                R.append(np.maximum((mx[k] - mn[k]) * p.dens, .0008))
                key.append((p.name, k, mn[k], p.dens))
    sc, pos, rot = mb.pack(R, 6 / 4096)
    for (n, k, m, d), q, r in zip(key, pos, rot):
        lay[n, k] = (m, d * sc, q + 3 / 4096, bool(r))
    say('atlas', A, len(R), 'charts', round(4096 * sc / 1000, 2), 'px per mm at density 1, filled', round(float(np.sum(np.prod(R, 1))) * sc * sc, 2))
for p in G:
    p.T = to_uv(p, p.C)
pickle.dump({p.name: p.T for p in G}, open(os.path.join(wd, 'uv.pkl'), 'wb'))

# ------------------------------------------------------------------ light that reaches each vertex
off = np.cumsum([0] + [len(p.V) for p in G])
Fa = [[int(i) + o for i in dict.fromkeys(f)] for p, o in zip(G, off) if not getattr(p, 'fixed', False) for f in p.F.tolist()]      # the drawn cards of the face cast no shade
bvh = BVHTree.FromPolygons(np.concatenate([p.V for p in G]).tolist(), [f for f in Fa if len(f) > 2])
i = np.arange(32) + .5
ph = i * 2.399963
DIRS = np.stack([np.sqrt(i / 32) * np.cos(ph), np.sqrt(i / 32) * np.sin(ph), np.sqrt(1 - i / 32)], 1)
for p in G:
    p.N = p.normals()
    ao = np.empty(len(p.V))
    reach = .10 if p.group == 'Hair' else .16
    tt = np.cross(p.N, np.where(np.abs(p.N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))
    tt = ck.unit(tt)
    bb = np.cross(p.N, tt)
    O = p.V + p.N * .0012
    D = tt[:, None] * DIRS[None, :, :1] + bb[:, None] * DIRS[None, :, 1:2] + p.N[:, None] * DIRS[None, :, 2:]
    for j in range(len(O)):
        s = 0.
        o = O[j].tolist()
        for d in D[j].tolist():
            h = bvh.ray_cast(o, d, reach)[3]
            s += 1. if h is None else min(1., h / reach) ** 1.5 * .8
        ao[j] = s / 32
    p.ao = ao
    if ao.mean() < .25:
        print('  dark part', p.name, round(float(ao.mean()), 2))
say('occlusion')

# ------------------------------------------------------------------ tangents of the game mesh, as Unreal will build them
for p in G:
    f, k = ck.tris(p.F)
    p.tf, p.tk = f, k
    vi = p.F[f[:, None], k]
    me = bpy.data.meshes.new(p.name)
    me.from_pydata(p.V.tolist(), [], vi.tolist())
    me.uv_layers.new(name='UV').data.foreach_set('uv', p.T[f[:, None], k].reshape(-1, 2).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(vi), bool))
    me.normals_split_custom_set(p.N[vi].reshape(-1, 3).tolist())
    me.calc_tangents()
    t, s = np.empty(len(me.loops) * 3), np.empty(len(me.loops))
    me.loops.foreach_get('tangent', t)
    me.loops.foreach_get('bitangent_sign', s)
    p.tan, p.sg = t.reshape(-1, 3, 3), s.reshape(-1, 3)
    bpy.data.meshes.remove(me)

MASTER = {p.name: p for p in make(3.)}
assert all(p.name in MASTER and MASTER[p.name].nc == p.nc for p in G)
say('master', sum(len(p.F) * 2 for p in MASTER.values()), 'tris')


def relief(p):
    """master normals, and how strongly the surface bulges (+) or folds in (-) at each vertex"""
    N, E = p.normals(), np.concatenate([p.F[:, [i, (i + 1) % 4]] for i in range(4)])
    E = np.concatenate([E, E[:, ::-1]])
    d = p.V[E[:, 1]] - p.V[E[:, 0]]
    L = np.linalg.norm(d, axis=1)
    ok = L > 1e-7
    n = len(p.V)
    w = np.bincount(E[ok, 0], minlength=n)
    h = np.bincount(E[ok, 0], -np.sum(d[ok] * N[E[ok, 0]], 1) / L[ok], n) / np.maximum(w, 1)
    for _ in range(2):
        h = (h + np.bincount(E[:, 0], h[E[:, 1]], n)) / (1 + np.bincount(E[:, 0], minlength=n))
    return N, h


exec(compile(open(os.path.join(W, 'av_paint.py'), encoding='utf8').read(), 'av_paint.py', 'exec'))

for A in 'AB':
    n = SIZE * SIZE
    base, orm, nrm, mask = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros(n, bool)
    nrm[:] = (.5, .5, 1.)
    for p in G:
        if p.atlas != A:
            continue
        f, k = p.tf, p.tk
        vi = p.F[f[:, None], k]
        pix, idx, (P, N, uv, C, ao, Tn, sg) = ck.raster(SIZE, p.T[f[:, None], k] * SIZE, p.P0[vi], p.N[vi], p.U[f[:, None], k], p.C[f[:, None], k], p.ao[vi][..., None], p.tan, p.sg[..., None])
        if not len(pix):
            continue
        q = Px()
        q.part, q.P, q.u, q.v, q.x, q.y, q.ao = p, P, uv[:, 0], uv[:, 1], C[:, 0], C[:, 1], ao[:, 0]
        q.chart, q.mat = p.K[f][idx], p.M[f][idx]
        Nm, h = ck.unit(N), np.zeros(len(pix), np.float32)
        m = MASTER.pop(p.name)
        if p.mat != 'eye':
            mN, mh = relief(m)
            mC = m.C.copy()
            live = np.zeros(p.nc, bool)
            for c in range(p.nc):
                g, s = p.K == c, m.K == c
                if not s.any() or not g.any() or np.ptp(p.U[g][..., 0]) < 1e-9:
                    continue
                live[c] = True
                if p.name != 'face':
                    for ax in (0, 1):
                        us, ii = np.unique(p.U[g][..., ax].ravel(), return_index=True)
                        mC[s, :, ax] = np.interp(m.U[s][..., ax], us, p.C[g][..., ax].ravel()[ii])
            mf, mk = ck.tris(m.F)
            g = live[m.K[mf]]
            if g.any():
                mf, mk = mf[g], mk[g]
                mv = m.F[mf[:, None], mk]
                px2, _, (n2, h2) = ck.raster(SIZE, to_uv(m, mC)[mf[:, None], mk] * SIZE, mN[mv], mh[mv][..., None])
                at = np.minimum(np.searchsorted(px2, pix), len(px2) - 1)
                hit = px2[at] == pix
                Nm[hit] = ck.unit(n2[at[hit]])
                h[hit] = h2[at[hit], 0]
        q.N, q.h = Nm.astype(np.float32), h
        c, r, me_, bump = paint(q)
        B_ = np.cross(N, Tn) * np.sign(sg)
        ts = ck.unit(np.stack([np.sum(Nm * Tn, 1), np.sum(Nm * B_, 1), np.sum(Nm * N, 1)], 1))
        ts[:, 2] = np.maximum(ts[:, 2], .12)
        if bump is not None:
            ts[:, :2] += bump
        base[pix], mask[pix] = c, True
        one = np.ones(len(pix), np.float32)
        orm[pix] = np.stack([one if p.group == 'Head' else np.clip(q.ao * 1.12, 0, 1), r * one, me_ * one], 1)       # a face takes no soft shading: its shadows are drawn
        nrm[pix] = ck.unit(ts) * .5 + .5
    say('painted', A, round(float(mask.mean()), 3))
    for nm, arr in (('base', base), ('orm', orm), ('normal', nrm)):
        im, mm = arr.reshape(SIZE, SIZE, 3), mask.reshape(SIZE, SIZE).copy()
        fill_ = im[mm][::97].mean(0)
        for _ in range(6):                                   # bleed outwards
            acc, cnt = np.zeros_like(im), np.zeros((SIZE, SIZE), np.float32)
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                r_ = np.roll(mm, (dy, dx), (0, 1))
                acc += np.roll(im, (dy, dx), (0, 1)) * r_[..., None]
                cnt += r_
            new = ~mm & (cnt > 0)
            im[new] = acc[new] / cnt[new][:, None]
            mm |= new
        im[~mm] = (.5, .5, 1.) if nm == 'normal' else fill_
        mp.save_png(f'{TD}/{A}_{nm}.png', (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))
    del base, orm, nrm
say('done')
