"""ck : character kit. Every surface is a function of (u, v), so the dense master, the game mesh and the paint all come from the same formula.

A Part holds vertices, quads, chart coordinates (metres) and the (u, v) each corner came from; painters work in (u, v) and in space.
"""
import math
import numpy as np
from math import pi, sin, cos, radians, sqrt
from mechkit import Crv, Loft, Arch, Surf, Geo, unit, frame, xf, v3, T, R, S, Q

TAU = 2 * pi
RES = 1.0           # grid density: 1 for the game mesh, 3 or 4 for the master


def n_(k, lo=2):
    return max(lo, int(round(k * RES)))


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def gauss(x, w):
    return np.exp(-(np.asarray(x, float) / w) ** 2)


class Part:
    def __init__(self, name, group, mat, atlas='B', dens=1.):
        self.name, self.group, self.mat, self.atlas, self.dens = name, group, mat, atlas, dens
        self.V, self.F, self.C, self.U, self.K = [], [], [], [], []      # vertices, faces (4), chart xy per corner, uv per corner, chart per face
        self.M = []                                                      # material name per face
        self.nv = self.nc = 0
        self.W, self.morph = {}, {}

    # ---- building
    def verts(self, P):
        P = np.asarray(P, float).reshape(-1, 3)
        b = self.nv
        self.V.append(P)
        self.nv += len(P)
        return b

    def faces(self, F, C, U, mat=None, chart=None):
        F = np.asarray(F, int).reshape(-1, 4)
        if chart is None:
            chart = self.nc
            self.nc += 1
        self.F.append(F)
        self.C.append(np.asarray(C, float).reshape(-1, 4, 2))
        self.U.append(np.asarray(U, float).reshape(-1, 4, 2))
        self.K.append(np.full(len(F), chart))
        self.M += [mat or self.mat] * len(F)
        return chart

    def grid(self, P, us, vs, closed=False, mat=None, x=None, y=None, flip=False, chart=None):
        """P (nu, nv, 3). closed: the last column joins the first and vs has one more entry than P has columns"""
        nu, nv = P.shape[:2]
        Pc = np.concatenate([P, P[:, :1]], 1) if closed else P
        if x is None:
            x = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pc, axis=0), axis=2).mean(1))])
        if y is None:
            y = np.concatenate([[0], np.cumsum(np.percentile(np.linalg.norm(np.diff(Pc, axis=1), axis=2), 75, axis=0))])
        b = self.verts(P)
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(Pc.shape[1] - 1), indexing='ij')
        i, j = i.ravel(), j.ravel()
        j1 = (j + 1) % nv
        q = [(i, j), (i + 1, j), (i + 1, j1), (i, j1)]
        qc = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        if flip:
            q, qc = q[::-1], qc[::-1]
        F = np.stack([b + a * nv + c for a, c in q], 1)
        C = np.stack([np.stack([x[a], y[c]], -1) for a, c in qc], 1)
        U = np.stack([np.stack([us[a], vs[c]], -1) for a, c in qc], 1)
        self.faces(F, C, U, mat, chart)
        return b

    def geo(self, g):
        """take over parts made with mechkit"""
        if not g.F:
            return self
        b = self.verts(g.pos())
        Fs, Cs, Ks, Ms = [], [], [], []
        for f, uv, c, m in zip(g.F, g.UV, g.C, g.M):
            for k in range(1, len(f) - 1, 2):                # fans of quads
                a = [f[0], f[k], f[k + 1], f[k + 2] if k + 2 < len(f) else f[k + 1]]
                w = [uv[0], uv[k], uv[k + 1], uv[k + 2] if k + 2 < len(f) else uv[k + 1]]
                Fs.append([i + b for i in a])
                Cs.append(w)
                Ks.append(c)
                Ms.append(m)
        Cs = np.asarray(Cs, float)
        self.F.append(np.asarray(Fs, int))
        self.C.append(Cs)
        self.U.append(np.zeros_like(Cs))
        self.K.append(np.asarray(Ks) + self.nc)
        self.M += Ms
        self.nc += len(g.charts)
        return self

    def done(self):
        if isinstance(self.V, list):
            self.V, self.F = np.concatenate(self.V), np.concatenate(self.F)
            self.C, self.U, self.K = np.concatenate(self.C), np.concatenate(self.U), np.concatenate(self.K)
            self.M = np.asarray(self.M)
        return self

    def normals(self, V=None):
        V = self.V if V is None else V
        F = self.F
        a = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        N = np.zeros_like(V)
        for k in range(4):
            np.add.at(N, F[:, k], a)
        # welded: coincident vertices share a normal (seams, caps)
        key = np.round(V * 2e5).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.ravel()
        M = np.zeros((inv.max() + 1, 3))
        np.add.at(M, inv, N)
        Mw = M[inv]
        good = np.linalg.norm(Mw, axis=1) > .35 * np.linalg.norm(N, axis=1)       # not across the knife edge of a cloth hem
        N = unit(np.where(good[:, None], Mw, N))
        return self.proxy(V, N) if getattr(self, 'proxy', None) else N


def outward(p):
    """turn a part whose faces wind inwards the right way round, so that game engines draw its outside"""
    if getattr(p, 'fixed', False):                     # a sheet: wound when it was made
        return p
    f, c = tris(p.F)
    v = p.V[p.F[f[:, None], c]] - p.V.mean(0)
    if np.sum(v[:, 0] * np.cross(v[:, 1], v[:, 2])) < 0:
        p.F, p.C, p.U = p.F[:, ::-1].copy(), p.C[:, ::-1].copy(), p.U[:, ::-1].copy()
        p.turned = True
    return p


# ------------------------------------------------------------------ surfaces
class Disp(Surf):
    """a surface pushed out along its normal by h(u, v) metres: folds, seams, padding"""

    def __init__(self, base, h):
        self.b, self.h, self.sgn = base, h, base.sgn

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        s = u.shape
        u, v = u.ravel(), v.ravel()
        return (self.b.P(u, v) + self.b.N(u, v) * np.asarray(self.h(u, v))[:, None]).reshape(*s, 3)

    def N(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        e = 2e-3
        a = self.P(np.clip(u + e, 0, 1), v) - self.P(np.clip(u - e, 0, 1), v)
        b = self.P(u, v + e) - self.P(u, v - e)
        return unit(np.cross(a, b)) * self.sgn


class Fold:
    """cloth folds in the (u, v) square of a surface: crisp ridges with a soft valley beside them"""

    def __init__(self, Lu, Lv, wrap=True):
        self.L, self.wrap, self.q = (Lu, Lv), wrap, []

    def add(self, pts, w, a, side=1, sharp=1.25, valley=.45):
        """pts: polyline in (u, v); w half width, a height in metres; side: which flank carries the valley"""
        self.q.append((np.asarray(pts, float), w, a, side, sharp, valley))
        return self

    def __call__(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        out = np.zeros(u.shape)
        Lu, Lv = self.L
        for pts, w, a, side, sharp, val in self.q:
            c = Crv(pts)
            q = c(np.linspace(0, 1, 15))
            for sh in ((-1, 0, 1) if self.wrap else (0,)):
                x, y = u * Lu, (v + sh) * Lv
                if y.max() < q[:, 1].min() * Lv - 4 * w or y.min() > q[:, 1].max() * Lv + 4 * w:
                    continue
                best, sd, ss = np.full(u.shape, 1e9), np.zeros(u.shape), np.zeros(u.shape)
                for i in range(14):
                    ax, ay = q[i, 0] * Lu, q[i, 1] * Lv
                    dx, dy = q[i + 1, 0] * Lu - ax, q[i + 1, 1] * Lv - ay
                    L2 = dx * dx + dy * dy + 1e-12
                    t = np.clip(((x - ax) * dx + (y - ay) * dy) / L2, 0, 1)
                    ex, ey = x - ax - t * dx, y - ay - t * dy
                    d = ex * ex + ey * ey
                    k = d < best
                    best = np.where(k, d, best)
                    sd = np.where(k, np.sign(dx * ey - dy * ex), sd)
                    ss = np.where(k, (i + t) / 14, ss)
                d = np.sqrt(best) / w
                fade = np.sin(np.clip(ss, 0, 1) * pi) ** .55
                out += a * fade * (np.exp(-d ** sharp) - val * np.exp(-((d - 1.7) / .75) ** 2) * (sd * side > 0))
        return out


def surface(part, S_, nu, nv, closed=True, us=None, vs=None, cap0=0., cap1=0., mat=None, flip=False, u0=0., u1=1.):
    """sample S_(u, v) into the part. cap0/cap1: length of the rounded end in metres (0 leaves it open, -1 closes it flat)"""
    us = np.linspace(u0, u1, n_(nu) + 1) if us is None else refine(us)
    if closed:
        vs = np.linspace(0, 1, n_(nv, 4) + 1) if vs is None else refine(vs)
        g = S_.P(*np.meshgrid(us, vs[:-1], indexing='ij'))
    else:
        vs = np.linspace(0, 1, n_(nv) + 1) if vs is None else refine(vs)
        g = S_.P(*np.meshgrid(us, vs, indexing='ij'))
    rows, uu = list(g), list(us)
    for end, cap in ((0, cap0), (1, cap1)):
        if not cap:
            continue
        r0, r1 = (g[0], g[1]) if end == 0 else (g[-1], g[-2])
        c = r0.mean(0)
        d = unit(c - r1.mean(0))
        if cap < 0:
            ex, par = [c + (r0 - c) * .55, c + (r0 - c) * .02], (.45, .98)
        else:
            ang = np.radians((30, 60, 88) if RES < 2 else (12, 24, 36, 48, 60, 72, 88))
            ex, par = [c + (r0 - c) * cos(a) + d * cap * sin(a) for a in ang], [a / (pi / 2) for a in ang]
        if end == 0:
            rows, uu = ex[::-1] + rows, [us[0] - .02 * q for q in par[::-1]] + uu
        else:
            rows, uu = rows + ex, uu + [us[-1] + .02 * q for q in par]
    if closed:                                                  # wind the faces so that they look outwards
        k = len(us) // 2
        a, b = g[k], g[min(k + 1, len(g) - 1)] if k + 1 < len(g) else g[k]
        a0 = g[k - 1]
        n = np.cross(b - a0, np.roll(a, -1, 0) - np.roll(a, 1, 0))
        flip = float(np.sum((a - a.mean(0)) * n)) < 0
    part.grid(np.stack(rows), np.asarray(uu), vs, closed, mat, flip=flip)
    return part


def refine(q):
    """subdivide a hand-placed list of grid lines to the current density"""
    q = np.asarray(q, float)
    k = n_(1, 1)
    if k == 1:
        return q
    return np.append((q[:-1, None] + np.diff(q)[:, None] * np.arange(k) / k).ravel(), q[-1])


def wrong_way(P, N):
    """does a grid with these points wind against its own normals?"""
    n = np.cross(P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1])
    return float(np.sum(n * N[:-1, :-1])) < 0


def panel(part, S_, nu, nv, t=.004, us=None, vs=None, mat=None, hem=0.):
    """cloth with two sides: S_ is open in v. v runs 0..0.5 on the outside and 0.5..1 back along the lining"""
    us = np.linspace(0, 1, n_(nu) + 1) if us is None else refine(us)
    vs = np.linspace(0, 1, n_(nv) + 1) if vs is None else refine(vs)
    U, V = np.meshgrid(us, vs, indexing='ij')
    P, N = S_.P(U, V), S_.N(U.ravel(), V.ravel()).reshape(*U.shape, 3)
    f, b = P + N * t / 2, P - N * t / 2
    if hem:                                                     # a rolled hem: slightly thicker along the borders
        e = np.minimum(np.minimum(V, 1 - V) * np.linalg.norm(P[:, -1] - P[:, 0], axis=1)[:, None], 1.)
        k = np.exp(-(e / .012) ** 4)[..., None] * hem
        f, b = f + N * k, b - N * k
    side = lambda j, j1: P[:, j] + unit(P[:, j] - P[:, j1]) * t * .5
    ring = np.concatenate([f, side(-1, -2)[:, None], b[:, ::-1], side(0, 1)[:, None]], 1)
    flat = np.concatenate([P, P[:, -1:], P[:, ::-1], P[:, :1]], 1)
    d0, d1 = unit(P[0] - P[1]).mean(0) * t * .5, unit(P[-1] - P[-2]).mean(0) * t * .5
    g = np.concatenate([(flat[0] + d0)[None], ring, (flat[-1] + d1)[None]])
    nv_ = len(vs)
    vv = np.concatenate([vs * .498, [.5], .5 + (1 - vs[::-1]) * .498, [.999], [1.]])
    part.grid(g, np.concatenate([[-.001], us, [1.001]]), vv, True, mat, flip=wrong_way(P, N))
    return part


def ring_band(part, S_, u0, u1, nu, nv, t, mat=None, v0=0., v1=1.):
    """a strap or band lying on a closed surface between u0 and u1, with rounded edges"""
    us = np.linspace(u0, u1, n_(nu) + 1)
    vs = np.linspace(v0, v1, n_(nv, 4) + 1)
    full = v0 == 0. and v1 == 1.
    vq = vs[:-1] if full else vs
    U, V = np.meshgrid(us, vq, indexing='ij')
    P, N = S_.P(U, V), S_.N(U.ravel(), V.ravel()).reshape(*U.shape, 3)
    k = np.ones(len(us))
    top = P + N * t
    e0, e1 = P[:1] - N[:1] * t * .4, P[-1:] - N[-1:] * t * .4
    m0, m1 = P[:1] + N[:1] * t * .6 + unit(P[:1] - P[1:2]) * t * .35, P[-1:] + N[-1:] * t * .6 + unit(P[-1:] - P[-2:-1]) * t * .35
    part.grid(np.concatenate([e0, m0, top, m1, e1]), np.concatenate([[-.02, -.01], (us - u0) / (u1 - u0), [1.01, 1.02]]), vs if full else vs, full, mat, flip=wrong_way(P, N))
    return part


def mirror(part, name=None, swap=('_l', '_r')):
    """the same part on the other side of the body"""
    part.done()
    q = Part(name or part.name + '_m', part.group, part.mat, part.atlas, part.dens)
    q.V = part.V * [-1, 1, 1]
    q.F, q.C, q.U, q.K, q.M = part.F[:, ::-1].copy(), part.C[:, ::-1].copy(), part.U[:, ::-1].copy(), part.K.copy(), part.M.copy()
    q.nv, q.nc = part.nv, part.nc
    fl = lambda b: b[:-2] + swap[1] if b.endswith(swap[0]) else b[:-2] + swap[0] if b.endswith(swap[1]) else b
    q.W = {fl(b): w.copy() for b, w in part.W.items()}
    q.morph = {k: m * [-1, 1, 1] for k, m in part.morph.items()}
    return q


# ------------------------------------------------------------------ skin
def seg_dist(V, a, b):
    d = b - a
    t = np.clip((V - a) @ d / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(V - a - t[:, None] * d, axis=1)


def skin(part, bones, names, p=5., scale=None, smooth=.004):
    """weights by closeness to bone segments, from a short list of bones that may move this part"""
    part.done()
    if isinstance(names, str):
        part.W = {names: np.ones(len(part.V))}
        return part
    D = np.stack([np.maximum(seg_dist(part.V, *bones[n]) * (1 if scale is None else scale.get(n, 1)), 0) + smooth for n in names])
    w = D ** -p
    w /= w.sum(0)
    w[w < .03] = 0
    # at most four influences
    if len(names) > 4:
        cut = np.sort(w, 0)[-4]
        w[w < cut] = 0
    w /= w.sum(0)
    part.W = {n: w[i] for i, n in enumerate(names) if w[i].max() > 0}
    return part


def skin_u(part, stops, axis=0):
    """weights along the surface's own u: stops [(u, bone), ...]"""
    part.done()
    u = np.zeros(len(part.V))
    u[part.F.ravel()] = part.U.reshape(-1, 2)[:, axis]
    s, acc = [q[0] for q in stops], {}
    for i, (q, b) in enumerate(stops):
        y = np.zeros(len(s))
        y[i] = 1
        acc[b] = acc.get(b, 0) + np.interp(u, s, y)
    part.W = {b: w for b, w in acc.items() if w.max() > 0}
    return part


# ------------------------------------------------------------------ texture space
def raster(size, tri, *attrs):
    """tri (t, 3, 2) in pixels. returns the covered pixel numbers and the attributes interpolated there"""
    lo = np.floor(tri.min(1) - .5).astype(int)
    hi = np.ceil(tri.max(1) + .5).astype(int)
    lo, hi = np.clip(lo, 0, size - 1), np.clip(hi, 1, size)
    ext = np.maximum((hi - lo).max(1), 1)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(det) > 1e-9
    pix, idx, bw, worst = [], [], [], []
    lev = np.ceil(np.log2(ext)).astype(int)
    for L in np.unique(lev[ok]):
        k = 1 << L
        ids = np.nonzero(ok & (lev == L))[0]
        ox, oy = np.meshgrid(np.arange(k), np.arange(k))
        ox, oy = ox.ravel(), oy.ravel()
        step = max(1, int(6e6 // (k * k)))
        for s in range(0, len(ids), step):
            i = ids[s:s + step]
            x, y = lo[i, 0, None] + ox, lo[i, 1, None] + oy
            px, py = x + .5, y + .5
            d = det[i, None]
            w1 = ((px - a[i, 0, None]) * (c[i, 1, None] - a[i, 1, None]) - (c[i, 0, None] - a[i, 0, None]) * (py - a[i, 1, None])) / d
            w2 = ((b[i, 0, None] - a[i, 0, None]) * (py - a[i, 1, None]) - (px - a[i, 0, None]) * (b[i, 1, None] - a[i, 1, None])) / d
            e = np.minimum(.75 * np.maximum(ext[i, None], 1) / np.abs(d), .6)                   # cover pixels the border only touches
            m = (w1 > -e) & (w2 > -e) & (w1 + w2 < 1 + e) & (x < size) & (y < size)
            r, q = np.nonzero(m)
            w1, w2 = w1[r, q], w2[r, q]
            worst.append(np.minimum(np.minimum(w1, w2), 1 - w1 - w2))                     # below zero: outside, only touched
            pix.append(y[r, q] * size + x[r, q])
            idx.append(i[r])
            b3 = np.clip(np.stack([1 - w1 - w2, w1, w2], 1), 0, 1)
            bw.append((b3 / b3.sum(1, keepdims=True)).astype(np.float32))
    pix, idx, bw = np.concatenate(pix), np.concatenate(idx), np.concatenate(bw)
    o = np.lexsort((-np.minimum(np.concatenate(worst), 0), pix))
    pix, idx, bw = pix[o], idx[o], bw[o]
    first = np.nonzero(np.concatenate([[True], pix[1:] != pix[:-1]]))[0]
    pix, idx, bw = pix[first], idx[first], bw[first]
    return pix, idx, [np.einsum('nk,nk...->n...', bw, A[idx].astype(np.float32)) for A in attrs]


def tris(F):
    """quads to triangles: index pairs (face, corner)"""
    m = len(F)
    f = np.repeat(np.arange(m), 2)
    k = np.tile([[0, 1, 2], [0, 2, 3]], (m, 1))
    good = F[f, k[:, 1]] != F[f, k[:, 2]]
    good &= (F[f, k[:, 0]] != F[f, k[:, 2]]) & (F[f, k[:, 0]] != F[f, k[:, 1]])
    return f[good], k[good]
