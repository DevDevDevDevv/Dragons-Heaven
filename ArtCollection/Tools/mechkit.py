"""mechkit - procedural hard-surface / organic-shell modelling toolkit for Blender.

Everything is generated as clean quad grids with real geometry for panel grooves,
windows, rolled lips, hatches, hydraulics and hoses.  Every chart is laid out flat at
creation time so UVs are clean rectangles that only need packing.

Conventions: metres, Z up, machine faces -Y, +X is the machine's LEFT.
"""
import contextlib
import math
from math import pi, sin, cos, sqrt, radians, atan2
import numpy as np

EPS = 1e-9


# ------------------------------------------------------------------ quality switch
class Q:
    """Global level-of-detail switch. Same generators, fewer segments, fewer small parts."""
    seg = 1.0        # multiplier on radial segments
    res = 1.0        # multiplier on shell cell size (bigger = coarser)
    small = 0.0      # parts whose characteristic size is below this are skipped
    ribs = True      # ribbed hoses get real ribs
    feats = 0.0      # shell features smaller than this are skipped
    bead = 8         # segments around a rolled lip
    tol = 0.0        # allowed silhouette error in metres (0 = build everything as authored)
    lo = 5           # fewest sides a round part may have

    @staticmethod
    def s(n, lo=5):
        return max(min(lo, Q.lo) if Q.tol else lo, int(round(n * Q.seg)))

    @staticmethod
    def sr(n, r, lo=5, k=1.0):
        """sides for a round section of radius r: authored count, capped by the error tolerance"""
        m = Q.s(n, lo)
        if Q.tol <= 0:
            return m
        e = min(Q.tol / max(r, 1e-5), .95)
        return max(min(lo, Q.lo), min(m, int(math.ceil(k * pi / math.acos(1 - e)))))

    @staticmethod
    @contextlib.contextmanager
    def fine(small=1., tol=1., over=.2):
        """build a delicate assembly (hands) with tighter limits on the far levels, so it never falls apart"""
        a = Q.small, Q.tol
        if Q.small > over:
            Q.small, Q.tol = Q.small * small, Q.tol * tol
        try:
            yield
        finally:
            Q.small, Q.tol = a


def keep_rows(P, tol, must=()):
    """P (rows, k, 3): indices of the rows needed to stay within tol of the full set (greedy)"""
    n = len(P)
    keep = list(range(n))
    must = set(must) | {0, n - 1}
    if tol <= 0:
        return keep
    s = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1), 1e-9))])

    def span_err(a, b):
        if b - a < 2:
            return 0.
        w = ((s[a + 1:b] - s[a]) / (s[b] - s[a]))[:, None, None]
        return float(np.linalg.norm(P[a + 1:b] - (P[a] * (1 - w) + P[b] * w), axis=2).max())
    err = {i: (span_err(keep[q - 1], keep[q + 1]) if i not in must else 1e9) for q, i in enumerate(keep) if 0 < q < n - 1}
    while err:
        i = min(err, key=err.get)
        if err[i] > tol:
            break
        q = keep.index(i)
        keep.pop(q)
        del err[i]
        for z in (q - 1, q):
            if 0 < z < len(keep) - 1 and keep[z] not in must:
                err[keep[z]] = span_err(keep[z - 1], keep[z + 1])
    return keep


# ------------------------------------------------------------------ vector helpers
def v3(*a):
    return np.array(a, dtype=float)


def unit(a):
    a = np.asarray(a, float)
    l = np.linalg.norm(a, axis=-1, keepdims=True)
    return a / np.where(l < EPS, 1.0, l)


def dot(a, b):
    return np.sum(a * b, axis=-1, keepdims=True)


def frame(o, z, xh=(1, 0, 0)):
    """4x4 frame with origin o, Z axis z and X axis as close as possible to xh."""
    z = unit(np.asarray(z, float))
    x = np.asarray(xh, float)
    x = x - z * np.dot(x, z)
    if np.linalg.norm(x) < 1e-5:
        x = np.array([0., 1., 0.]) if abs(z[1]) < .9 else np.array([1., 0., 0.])
        x = x - z * np.dot(x, z)
    x = unit(x)
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    return M


def T(x=0, y=0, z=0):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def R(axis, deg):
    a = radians(deg)
    c, s = cos(a), sin(a)
    M = np.eye(4)
    if not isinstance(axis, str):
        axis = np.asarray(axis, float)
        ax = unit(axis)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        M[:3, :3] = np.eye(3) + s * K + (1 - c) * K @ K
    elif axis == 'X':
        M[1:3, 1:3] = [[c, -s], [s, c]]
    elif axis == 'Y':
        M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
    elif axis == 'Z':
        M[:2, :2] = [[c, -s], [s, c]]
    else:
        ax = unit(axis)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        M[:3, :3] = np.eye(3) + s * K + (1 - c) * K @ K
    return M


def S(x=1, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return np.diag([x, y, z, 1.0])


def xf(M, P):
    P = np.asarray(P, float)
    return P @ M[:3, :3].T + M[:3, 3]


MIRX = np.diag([-1., 1., 1., 1.])


# ------------------------------------------------------------------ curves
class Crv:
    """Cubic Hermite curve through points; mono=True avoids overshoot (for radii)."""

    def __init__(self, pts, ts=None, mono=False):
        P = np.asarray(pts, float)
        self.scalar = P.ndim == 1
        if self.scalar:
            P = P[:, None]
        n = len(P)
        if ts is None:
            if self.scalar:
                ts = np.linspace(0, 1, n)
            else:
                d = np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-6) ** .75
                ts = np.concatenate([[0], np.cumsum(d)])
                ts = ts / ts[-1]
        ts = np.asarray(ts, float)
        self.P, self.t = P, ts
        if n == 1:
            self.P = np.repeat(P, 2, 0)
            self.t = np.array([0., 1.])
            self.m = np.zeros_like(self.P)
            return
        h = np.diff(ts)[:, None]
        dl = np.diff(P, axis=0) / h
        m = np.zeros_like(P)
        if n == 2:
            m[:] = dl[0]
        else:
            for i in range(1, n - 1):
                if mono:
                    a, b = dl[i - 1], dl[i]
                    ok = a * b > 0
                    w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                    with np.errstate(divide='ignore', invalid='ignore'):
                        hm = (w1 + w2) / (w1 / a + w2 / b)
                    m[i] = np.where(ok, hm, 0)
                else:
                    m[i] = (dl[i - 1] * h[i] + dl[i] * h[i - 1]) / (h[i - 1] + h[i])
            m[0] = (3 * dl[0] - m[1]) / 2
            m[-1] = (3 * dl[-1] - m[-2]) / 2
            if mono:
                m[0] = np.where(m[0] * dl[0] < 0, 0, np.clip(m[0], -3 * abs(dl[0]), 3 * abs(dl[0])))
                m[-1] = np.where(m[-1] * dl[-1] < 0, 0, np.clip(m[-1], -3 * abs(dl[-1]), 3 * abs(dl[-1])))
        self.m = m

    def _loc(self, t):
        t = np.asarray(t, float)
        i = np.clip(np.searchsorted(self.t, t, side='right') - 1, 0, len(self.t) - 2)
        h = self.t[i + 1] - self.t[i]
        return i, h, (t - self.t[i]) / h

    def __call__(self, t):
        i, h, s = self._loc(t)
        h, s = h[..., None], s[..., None]
        s2, s3 = s * s, s * s * s
        r = ((2 * s3 - 3 * s2 + 1) * self.P[i] + (s3 - 2 * s2 + s) * h * self.m[i]
             + (-2 * s3 + 3 * s2) * self.P[i + 1] + (s3 - s2) * h * self.m[i + 1])
        return r[..., 0] if self.scalar else r

    def d(self, t):
        i, h, s = self._loc(t)
        h, s = h[..., None], s[..., None]
        s2 = s * s
        r = ((6 * s2 - 6 * s) * self.P[i] / h + (3 * s2 - 4 * s + 1) * self.m[i]
             + (-6 * s2 + 6 * s) * self.P[i + 1] / h + (3 * s2 - 2 * s) * self.m[i + 1])
        return r[..., 0] if self.scalar else r

    def arc(self, n=160):
        """map 0..1 arc length -> t"""
        t = np.linspace(0, 1, n)
        p = self(t)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        self.length = L[-1]
        return L / max(L[-1], EPS), t


def resample(pts, n):
    c = Crv(pts)
    a, t = c.arc()
    return c(np.interp(np.linspace(0, 1, n), a, t))


# ------------------------------------------------------------------ parametric surfaces
class Surf:
    sgn = 1.0

    def N(self, u, v):
        e = 2e-3
        u, v = np.asarray(u, float), np.asarray(v, float)
        a = self.P(np.clip(u + e, 0, 1), v) - self.P(np.clip(u - e, 0, 1), v)
        b = self.P(u, np.clip(v + e, 0, 1)) - self.P(u, np.clip(v - e, 0, 1))
        return unit(np.cross(a, b)) * self.sgn

    def at(self, u, v, h=0.0):
        u, v = np.array([u], float), np.array([v], float)
        return (self.P(u, v) + self.N(u, v) * h)[0]

    def frame(self, u, v, h=0.0):
        """Z = outward normal, X = direction of increasing u."""
        uu, vv = np.array([u], float), np.array([v], float)
        e = 2e-3
        p = self.P(uu, vv)[0]
        n = self.N(uu, vv)[0]
        x = (self.P(np.clip(uu + e, 0, 1), vv) - self.P(np.clip(uu - e, 0, 1), vv))[0]
        return frame(p + n * h, n, x)

    def line(self, pts, n=24, h=0.0):
        """curve in the (u,v) domain -> 3D polyline riding the surface at height h"""
        c = Crv(pts)
        uv = np.clip(c(np.linspace(0, 1, n)), 0, 1)
        return self.P(uv[:, 0], uv[:, 1]) + self.N(uv[:, 0], uv[:, 1]) * h


def _arclen_table(fn, nv=97):
    """fn(theta[nv]) -> (m,nv,3). returns theta lookup by normalised arc length, shape (m,nv)"""
    raise NotImplementedError


class Arch(Surf):
    """Arched ribbon: u runs along a spine path, v runs across it.

    w / d: per-knot half widths and drops, either scalars or (v<0 side, v>0 side) pairs.
    """

    def __init__(self, path, side, w, d, n=2.0, out=None, amax=90, bumps=(), ts=None, soft=0.):
        self.path = Crv(path, ts)
        self.soft = None
        k = len(path)
        t = self.path.t
        side = np.asarray(side, float)
        if side.ndim == 1:
            side = np.repeat(side[None], k, 0)
        self.side = Crv(side, t)

        def two(a):
            a = [(x, x) if np.isscalar(x) else x for x in (a if hasattr(a, '__len__') else [a] * k)]
            a = np.asarray(a, float)
            return Crv(a[:, 0], t, True), Crv(a[:, 1], t, True)
        self.wl, self.wr = two(w)
        self.dl, self.dr = two(d)
        self.n = Crv([n] * k if np.isscalar(n) else n, t, True)
        am = [amax] * k if np.isscalar(amax) else amax
        self.al, self.ar = two(am)
        self.bumps = bumps
        self.arcs = self.path.arc()
        if soft:
            # frames turn more slowly than the spine, so deep sections do not fold over tight bends
            us = np.linspace(0, 1, 121)
            Tt = unit(self.path.d(np.interp(us, *self.arcs)))
            W_ = np.exp(-.5 * ((us[:, None] - us[None]) / soft) ** 2)
            self.soft = (us, unit(W_ @ Tt / W_.sum(1, keepdims=True)))
        self.flip = 1.0
        if out is not None:
            m = np.array([.5])
            _, _, _, Nn, _ = self._fr(m)
            if np.dot(Nn[0], np.asarray(out, float)) < 0:
                self.flip = -1.0
        self._table()
        self.sgn = 1.0
        u, v = np.array([.5]), np.array([.5])
        _, _, _, Nn, _ = self._fr(u)
        if np.dot(Surf.N(self, u, v)[0], Nn[0]) < 0:
            self.sgn = -1.0

    def _fr(self, u):
        t = np.interp(u, *self.arcs)
        c = self.path(t)
        Tn = unit(self.path.d(t))
        if self.soft is not None:
            Tn = unit(np.stack([np.interp(u, self.soft[0], self.soft[1][:, k]) for k in range(3)], -1))
        Sd = self.side(t)
        Sd = unit(Sd - Tn * dot(Sd, Tn))
        Nn = np.cross(Tn, Sd) * self.flip
        return t, c, Sd, Nn, Tn

    def _sec(self, t, th, neg):
        n = self.n(t)
        w = np.where(neg, self.wl(t), self.wr(t))
        d = np.where(neg, self.dl(t), self.dr(t))
        sn, cs = np.sin(th), np.cos(th)
        X = np.sign(sn) * np.abs(sn) ** (2 / n) * w
        Z = (1 - np.sign(cs) * np.abs(cs) ** (2 / n)) * d
        return X, Z, w, d

    def _table(self, nu=41, nv=61):
        us = np.linspace(0, 1, nu)
        t = np.interp(us, *self.arcs)
        s = np.linspace(0, 1, nv)
        self.tab = []
        for neg, am in ((True, self.al), (False, self.ar)):
            A = np.radians(am(t))[:, None] * s[None]
            X, Z, _, _ = self._sec(np.repeat(t[:, None], nv, 1), A * (-1 if neg else 1), np.full(A.shape, neg))
            L = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.hypot(np.diff(X, axis=1), np.diff(Z, axis=1)), 1)], 1)
            L /= np.maximum(L[:, -1:], EPS)
            self.tab.append(np.stack([np.interp(s, L[i], A[i]) for i in range(nu)]))

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        sh = u.shape
        u, v = u.ravel(), v.ravel() * 2 - 1
        t, c, Sd, Nn, Tn = self._fr(u)
        neg = v < 0
        a = np.abs(v)
        nu, nv = self.tab[0].shape
        fu, fv = u * (nu - 1), a * (nv - 1)
        iu, iv = np.clip(fu.astype(int), 0, nu - 2), np.clip(fv.astype(int), 0, nv - 2)
        fu, fv = fu - iu, fv - iv
        th = np.zeros_like(u)
        for k, m in ((0, neg), (1, ~neg)):
            tb = self.tab[k]
            q = ((1 - fu) * (1 - fv) * tb[iu, iv] + fu * (1 - fv) * tb[iu + 1, iv]
                 + (1 - fu) * fv * tb[iu, iv + 1] + fu * fv * tb[iu + 1, iv + 1])
            th = np.where(m, q * (-1 if k == 0 else 1), th)
        X, Z, w, d = self._sec(t, th, neg)
        p = c + Sd * X[:, None] - Nn * Z[:, None]
        if self.bumps:
            rd = unit(Sd * (X / np.maximum(w, .02) ** 2)[:, None] + Nn * ((d - Z) / np.maximum(d, .02) ** 2)[:, None] + Nn * .05)
            vv = (v + 1) / 2
            for (u0, v0, ru, rv, h) in self.bumps:
                p = p + rd * (h * np.exp(-((u - u0) / ru) ** 2 - ((vv - v0) / rv) ** 2))[:, None]
        return p.reshape(sh + (3,))


class Loft(Surf):
    """Closed superellipse loft. r per knot: scalar, (rx,ry) or (x+,x-,y+,y-)."""

    def __init__(self, c, r, n=2.2, x=(1, 0, 0), y=None, phase=0.0, bumps=(), ts=None, flat=False):
        self.path = Crv(c, ts)
        k = len(c)
        t = self.path.t
        rr = []
        for q in r:
            if np.isscalar(q):
                q = (q,) * 4
            elif len(q) == 2:
                q = (q[0], q[0], q[1], q[1])
            rr.append(q)
        self.r = Crv(np.asarray(rr, float), t, True)
        self.n = Crv([n] * k if np.isscalar(n) else n, t, True)
        x = np.asarray(x, float)
        self.xh = Crv(np.repeat(x[None], k, 0) if x.ndim == 1 else x, t)
        self.yfix = None if y is None else np.asarray(y, float)
        self.phase = phase
        self.bumps = bumps
        self.arcs = self.path.arc()
        self.flat = flat
        self._table()
        self.sgn = 1.0
        u, v = np.array([.5]), np.array([.13])
        cc = self._fr(u)[1]
        if np.dot(Surf.N(self, u, v)[0], (self.P(u, v) - cc)[0]) < 0:
            self.sgn = -1.0

    def _fr(self, u):
        t = np.interp(u, *self.arcs)
        c = self.path(t)
        Tn = unit(self.path.d(t))
        X = self.xh(t)
        if self.yfix is not None:
            X = unit(X)
            Y = unit(np.broadcast_to(self.yfix, X.shape))
        else:
            X = unit(X - Tn * dot(X, Tn))
            Y = np.cross(Tn, X)
        return t, c, X, Y, Tn

    def _sec(self, t, th):
        n = self.n(t)
        r = self.r(t)
        cs, sn = np.cos(th), np.sin(th)
        rx = np.where(cs >= 0, r[..., 0], r[..., 1])
        ry = np.where(sn >= 0, r[..., 2], r[..., 3])
        return np.sign(cs) * np.abs(cs) ** (2 / n) * rx, np.sign(sn) * np.abs(sn) ** (2 / n) * ry

    def _table(self, nu=41, nv=129):
        us = np.linspace(0, 1, nu)
        t = np.interp(us, *self.arcs)
        s = np.linspace(0, 1, nv)
        th = 2 * pi * (s + self.phase)
        tt = np.repeat(t[:, None], nv, 1)
        X, Y = self._sec(tt, np.repeat(th[None], nu, 0))
        L = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.hypot(np.diff(X, axis=1), np.diff(Y, axis=1)), 1)], 1)
        L /= np.maximum(L[:, -1:], EPS)
        self.tab = np.stack([np.interp(s, L[i], th) for i in range(nu)])

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        sh = u.shape
        u, v = u.ravel(), v.ravel()
        t, c, X, Y, Tn = self._fr(u)
        nu, nv = self.tab.shape
        w = np.floor(v)
        vm = v - w
        fu, fv = u * (nu - 1), vm * (nv - 1)
        iu, iv = np.clip(fu.astype(int), 0, nu - 2), np.clip(fv.astype(int), 0, nv - 2)
        fu, fv = fu - iu, fv - iv
        tb = self.tab
        th = ((1 - fu) * (1 - fv) * tb[iu, iv] + fu * (1 - fv) * tb[iu + 1, iv]
              + (1 - fu) * fv * tb[iu, iv + 1] + fu * fv * tb[iu + 1, iv + 1])
        a, b = self._sec(t, th)
        p = c + X * a[:, None] + Y * b[:, None]
        if self.bumps:
            rd = unit(p - c)
            for (u0, v0, ru, rv, h) in self.bumps:
                dv = np.abs(vm - v0)
                dv = np.minimum(dv, 1 - dv)
                p = p + rd * (h * np.exp(-((u - u0) / ru) ** 2 - (dv / rv) ** 2))[:, None]
        return p.reshape(sh + (3,))


class Sub(Surf):
    """Part of another surface. u0,u1 constants or f(v); v0,v1 constants, knot lists or f(u)."""

    def __init__(self, base, u=(0, 1), v=(0, 1)):
        self.b = base

        def mk(q):
            if callable(q):
                return q
            if np.isscalar(q):
                return lambda s, q=q: np.full(np.shape(s), float(q))
            c = Crv(list(q), None, True)
            return lambda s, c=c: c(s)
        self.u0, self.u1 = mk(u[0]), mk(u[1])
        self.v0, self.v1 = mk(v[0]), mk(v[1])
        self.sgn = 1.0
        a = np.array([.5])
        uu, vv = self.map(a, a)
        if np.dot(Surf.N(self, a, a)[0], base.N(uu, vv)[0]) < 0:
            self.sgn = -1.0

    def map(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        a, b = self.u0(v), self.u1(v)
        uu = a + (b - a) * u
        c, d = self.v0(u), self.v1(u)
        return uu, c + (d - c) * v

    def P(self, u, v):
        return self.b.P(*self.map(u, v))


class Offset(Surf):
    def __init__(self, base, h):
        self.b, self.h, self.sgn = base, h, base.sgn

    def P(self, u, v):
        h = self.h(u, v)[..., None] if callable(self.h) else self.h
        return self.b.P(u, v) + self.b.N(u, v) * h

    def N(self, u, v):
        return self.b.N(u, v) if not callable(self.h) else Surf.N(self, u, v)


class Xf(Surf):
    """Transformed copy of a surface."""

    def __init__(self, base, M):
        self.b, self.M = base, M
        self.sgn = 1.0
        a = np.array([.5])
        n = base.N(a, a)[0] @ np.linalg.inv(M[:3, :3])
        if np.dot(Surf.N(self, a, a)[0], n) < 0:
            self.sgn = -1.0

    def P(self, u, v):
        return xf(self.M, self.b.P(u, v))


# ------------------------------------------------------------------ geometry container
class Geo:
    def __init__(self):
        self.V = []          # list of (n,3)
        self.VN = []         # analytic normals, nan where unknown
        self.nv = 0
        self.F = []          # list of index lists
        self.UV = []         # per face: list of (x,y) in chart metres
        self.C = []          # per face chart id
        self.M = []          # per face material name
        self.charts = []     # (density, share key)
        self.W = None        # optional per vertex weights: dict bone -> array
        self.keep = False    # never dropped by the level-of-detail switch
        self.tags = []       # painted-surface registry: where each armour shell lives in its chart

    # -- building
    def verts(self, P, N=None):
        P = np.asarray(P, float).reshape(-1, 3)
        i = self.nv
        self.V.append(P)
        self.VN.append(np.full(P.shape, np.nan) if N is None else np.asarray(N, float).reshape(-1, 3))
        self.nv += len(P)
        return i

    def chart(self, dens=1.0, share=None):
        self.charts.append((dens, share))
        return len(self.charts) - 1

    def face(self, idx, uv, chart, mat):
        self.F.append(list(map(int, idx)))
        self.UV.append([(float(a), float(b)) for a, b in uv])
        self.C.append(chart)
        self.M.append(mat)

    def grid(self, P, x, y, mat, dens=1.0, share=None, wrapv=False, chart=None, uvoff=(0, 0)):
        """P (nu,nv,3); x,y 1d chart coords. wrapv closes the v direction (y needs nv+1 entries)."""
        nu, nv = P.shape[:2]
        b = self.verts(P)
        c = self.chart(dens, share) if chart is None else chart
        m = nv if wrapv else nv - 1
        for i in range(nu - 1):
            for j in range(m):
                j1 = (j + 1) % nv
                self.F.append([b + i * nv + j, b + (i + 1) * nv + j, b + (i + 1) * nv + j1, b + i * nv + j1])
                self.UV.append([(x[i] + uvoff[0], y[j] + uvoff[1]), (x[i + 1] + uvoff[0], y[j] + uvoff[1]),
                                (x[i + 1] + uvoff[0], y[j + 1] + uvoff[1]), (x[i] + uvoff[0], y[j + 1] + uvoff[1])])
                self.C.append(c)
                self.M.append(mat)
        return b

    # -- combining
    def add(self, o):
        if o is None:
            return self
        b, c0 = self.nv, len(self.charts)
        if o.W is not None or self.W is not None:
            raise ValueError('weighted geos must be added to a Model directly')
        if Q.small > 0 and o.nv and not o.keep:
            P = o.pos()
            if np.linalg.norm(P.max(0) - P.min(0)) < Q.small:
                self.charts += o.charts          # keep chart numbering so every LOD shares one atlas
                self.tags += [dict(t, chart=t['chart'] + c0) for t in o.tags]
                return self
        self.V += o.V
        self.VN += o.VN
        self.nv += o.nv
        self.F += [[i + b for i in f] for f in o.F]
        self.UV += o.UV
        self.C += [c + c0 for c in o.C]
        self.M += o.M
        self.charts += o.charts
        self.tags += [dict(t, chart=t['chart'] + c0) for t in o.tags]
        return self

    def pos(self):
        return np.concatenate(self.V, 0) if self.V else np.zeros((0, 3))

    def nrm(self):
        return np.concatenate(self.VN, 0) if self.VN else np.zeros((0, 3))

    def xf(self, M):
        P = self.pos()
        if len(P):
            N = self.nrm()
            self.V = [xf(M, P)]
            self.VN = [unit(N @ np.linalg.inv(M[:3, :3]))]
        for t in self.tags:
            t['M'] = M @ t['M']
        return self

    def copy(self):
        g = Geo()
        g.V = [self.pos().copy()] if self.nv else []
        g.VN = [self.nrm().copy()] if self.nv else []
        g.nv = self.nv
        g.F = [list(f) for f in self.F]
        g.UV = [list(u) for u in self.UV]
        g.C = list(self.C)
        g.M = list(self.M)
        g.charts = list(self.charts)
        g.tags = [dict(t) for t in self.tags]
        return g

    def mat(self, a, b=None):
        """mat('new') recolours all, mat('old','new') swaps"""
        self.M = [a if b is None else (b if m == a else m) for m in self.M]
        return self

    def density(self, k):
        self.charts = [(d * k, s) for d, s in self.charts]
        return self

    def share(self, key):
        self.charts = [(d, f'{key}#{i}') for i, (d, s) in enumerate(self.charts)]
        return self

    def ntri(self):
        return sum(len(f) - 2 for f in self.F)


def merge(*gs):
    g = Geo()
    for o in gs:
        if isinstance(o, (list, tuple)):
            o = merge(*o)
        g.add(o)
    return g


# ------------------------------------------------------------------ SHELL
def _warp(u, v, c):
    if c <= 0:
        return u, v
    x, y = 2 * np.asarray(u, float) - 1, 2 * np.asarray(v, float) - 1
    a = x * np.sqrt(np.maximum(1 - c * y * y / 2, 0))
    b = y * np.sqrt(np.maximum(1 - c * x * x / 2, 0))
    return (a + 1) / 2, (b + 1) / 2


class _Warped(Surf):
    def __init__(self, b, c):
        self.b, self.c, self.sgn = b, c, b.sgn

    def P(self, u, v):
        return self.b.P(*_warp(u, v, self.c))

    def N(self, u, v):
        return self.b.N(*_warp(u, v, self.c))


SC = .60   # fraction of a feature side that stays straight


def _outline(s, t, hu, hv, ru, rv):
    """perimeter point of unit square -> rounded rectangle"""
    if abs(abs(t) - 1) < 1e-7:
        a = abs(s)
        if a <= SC:
            return s / SC * (hu - ru), math.copysign(hv, t)
        al = (a - SC) / (1 - SC) * pi / 4
        return math.copysign(hu - ru + ru * sin(al), s), math.copysign(hv - rv + rv * cos(al), t)
    a = abs(t)
    if a <= SC:
        return math.copysign(hu, s), t / SC * (hv - rv)
    al = (a - SC) / (1 - SC) * pi / 4
    return math.copysign(hu - ru + ru * cos(al), s), math.copysign(hv - rv + rv * sin(al), t)


def feat(kind, u, v, su, sv, r=None, **k):
    """Shell feature. kind: hole | groove | plate | recess | slot
    su,sv: size in metres along u and v; r: corner radius."""
    d = dict(kind=kind, u=u, v=v, su=su, sv=sv, r=r if r is not None else .35 * min(su, sv))
    d.update(k)
    return d


def slots(u, v, n, gap, su, sv, axis='u', **k):
    """row of n slots centred on (u,v); gap in metres between centres (converted later)"""
    return [dict(feat(k.get('kind', 'slot'), u, v, su, sv, r=.49 * min(su, sv), **{a: b for a, b in k.items() if a != 'kind'}),
                 shift=((i - (n - 1) / 2) * gap, axis)) for i in range(n)]


def shell(surf, t=.05, res=.16, corner=0., su=(), sv=(), feats=(), bead=None, mat='ivory', mat_in='inner',
          mat_rim=None, closed=False, dens=1.0, dens_in=.35, inres=1.8, label=''):
    """Thick armour shell with engraved seams, shaped features and a rolled lip.

    su / sv: seams across the shell at constant u / v: (position, width, depth)
    """
    res = res * Q.res
    W = _Warped(surf, corner)
    mat_rim = mat_rim or mat
    g = Geo()

    def sc_u(u, v, e=4e-3):
        u, v = np.array([u]), np.array([v])
        a, b = np.clip(u - e, 0, 1), np.clip(u + e, 0, 1)
        return float(np.linalg.norm(W.P(b, v) - W.P(a, v)) / (b - a)[0])

    def sc_v(u, v, e=4e-3):
        u, v = np.array([u]), np.array([v])
        a, b = np.clip(v - e, 0, 1), np.clip(v + e, 0, 1)
        return float(np.linalg.norm(W.P(u, b) - W.P(u, a)) / (b - a)[0])

    # ---- resolve features
    F = []
    for f in feats:
        f = dict(f)
        if min(f['su'], f['sv']) < Q.feats:
            continue
        if 'shift' in f:
            d, ax = f['shift']
            if ax == 'u':
                f['u'] += d / sc_u(f['u'], f['v'])
            else:
                f['v'] += d / sc_v(f['u'], f['v'])
        a, b = sc_u(f['u'], f['v']), sc_v(f['u'], f['v'])
        f['a'], f['b'] = a, b
        f['hu'], f['hv'] = f['su'] / 2 / a, f['sv'] / 2 / b
        m = f.get('margin', min(.05, .22 * min(f['su'], f['sv'])) + f.get('lip', 0))
        f['Au'], f['Av'] = f['hu'] + m / a, f['hv'] + m / b
        u0, u1, v0, v1 = f['u'] - f['Au'], f['u'] + f['Au'], f['v'] - f['Av'], f['v'] + f['Av']
        if min(u0, v0) < .004 or max(u1, v1) > .996:
            print('SHELL', label, 'feature outside domain, skipped', f['kind'], round(f['u'], 2), round(f['v'], 2),
                  [round(x, 3) for x in (u0, u1, v0, v1)])
            continue
        f['rect'] = (u0, u1, v0, v1)
        clash = False
        for o in F:
            r = o['rect']
            if u0 < r[1] - 1e-4 and u1 > r[0] + 1e-4 and v0 < r[3] - 1e-4 and v1 > r[2] + 1e-4:
                clash = True
                print('SHELL', label, 'feature overlap, skipped', f['kind'], round(f['u'], 2), round(f['v'], 2))
                break
        if not clash:
            F.append(f)

    # ---- grid lines
    def lines(axis):
        hard, seam = [0., 1.], {}
        for (pos, w, d) in (su if axis == 0 else sv):
            s = sc_u(pos, .5) if axis == 0 else sc_v(.5, pos)
            w = w / s
            e = .28 * w
            for p, h in ((pos - w / 2, 0.), (pos - w / 2 + e, -d), (pos + w / 2 - e, -d), (pos + w / 2, 0.)):
                hard.append(p)
                seam[p] = h
        for f in F:
            c, A = (f['u'], f['Au']) if axis == 0 else (f['v'], f['Av'])
            hard += [c - A, c + A]
        hard = sorted(hard)
        soft = []
        for f in F:
            c, A = (f['u'], f['Au']) if axis == 0 else (f['v'], f['Av'])
            size = f['su'] if axis == 0 else f['sv']
            k = (1 - SC)
            ss = [-SC, SC] if size < .05 else [-1 + k / 2, -SC, SC, 1 - k / 2]
            if size > .22:
                ss = [-1 + k / 3, -1 + 2 * k / 3, -SC, SC, 1 - 2 * k / 3, 1 - k / 3]
            soft += [c + A * s for s in ss]
        L = list(hard)
        # merge coincident hard lines
        out = [L[0]]
        for p in L[1:]:
            if p - out[-1] < 1.2e-3:
                if p in seam and out[-1] not in seam:
                    out[-1] = p
                continue
            out.append(p)
        tol = .012 / np.mean([sc_u(.5, .5) if axis == 0 else sc_v(.5, .5)])
        for p in sorted(soft):
            if min(abs(p - q) for q in out) > tol:
                out.append(p)
        out = sorted(out)
        # subdivide
        full = [out[0]]
        for a, b in zip(out[:-1], out[1:]):
            m = (a + b) / 2
            s = np.mean([sc_u(m, q) if axis == 0 else sc_v(q, m) for q in (.2, .5, .8)])
            k = max(1, int(math.ceil((b - a) * s / res - .15)))
            full += [a + (b - a) * (i + 1) / k for i in range(k)]
        full = np.array(full)
        hh = np.zeros(len(full))
        for p, h in seam.items():
            i = int(np.argmin(abs(full - p)))
            if abs(full[i] - p) < 2e-3:
                hh[i] = h
        return full, hh

    U, hU = lines(0)
    Vv, hV = lines(1)
    if Q.tol > 0:
        for axis in (0, 1):
            L, hh = (U, hU) if axis == 0 else (Vv, hV)
            must = {i for i in range(len(L)) if hh[i] != 0}
            must |= {i + d for i in must for d in (-1, 1) if 0 <= i + d < len(L)}
            for f in F:
                c, A = (f['u'], f['Au']) if axis == 0 else (f['v'], f['Av'])
                a, b = int(np.argmin(abs(L - (c - A)))), int(np.argmin(abs(L - (c + A))))
                must |= {a, b}
                if b - a > 2:
                    must |= {int(np.argmin(abs(L - (c - A * SC)))), int(np.argmin(abs(L - (c + A * SC))))}
            if closed and axis == 1:
                must |= {len(L) // 3, 2 * len(L) // 3}
            g1, g2 = np.meshgrid(L, np.linspace(0, 1, 13), indexing='ij')
            k = keep_rows(W.P(g1, g2) if axis == 0 else W.P(g2, g1), Q.tol, must)
            if axis == 0:
                U, hU = U[k], hU[k]
            else:
                Vv, hV = Vv[k], hV[k]
    nu, nv = len(U), len(Vv)
    UU, VV = np.meshgrid(U, Vv, indexing='ij')
    P0 = W.P(UU, VV)
    N0 = W.N(UU, VV)
    H = np.minimum(hU[:, None], hV[None])
    Po = P0 + N0 * H[..., None]

    # chart coords (average metric lengths)
    X = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=2).mean(1))])
    Y = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=1), axis=2).mean(0))])
    cx = lambda u: np.interp(u, U, X)
    cy = lambda v: np.interp(v, Vv, Y)

    nvw = nv - 1 if closed else nv
    bo = g.verts(Po[:, :nvw], np.where(H[..., None] == 0, N0, np.nan)[:, :nvw])
    io = lambda i, j: bo + i * nvw + (j % nvw if closed else j)
    ch = g.chart(dens)
    g.tags.append(dict(label=label, chart=ch, surf=W, U=U, X=X, V=Vv, Y=Y, M=np.eye(4), su=list(su), sv=list(sv), feats=F, mat=mat, closed=closed))

    cut = np.zeros((nu - 1, nv - 1), bool)
    for f in F:
        u0, u1, v0, v1 = f['rect']
        f['i0'], f['i1'] = int(np.argmin(abs(U - u0))), int(np.argmin(abs(U - u1)))
        f['j0'], f['j1'] = int(np.argmin(abs(Vv - v0))), int(np.argmin(abs(Vv - v1)))
        cut[f['i0']:f['i1'], f['j0']:f['j1']] = True
    for i in range(nu - 1):
        for j in range(nv - 1):
            if not cut[i, j]:
                g.face([io(i, j), io(i + 1, j), io(i + 1, j + 1), io(i, j + 1)],
                       [(X[i], Y[j]), (X[i + 1], Y[j]), (X[i + 1], Y[j + 1]), (X[i], Y[j + 1])], ch, mat)

    def perim(i0, i1, j0, j1):
        return ([(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)]
                + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)])

    holes = []
    for f in F:
        i0, i1, j0, j1 = f['i0'], f['i1'], f['j0'], f['j1']
        ring = perim(i0, i1, j0, j1)
        K = len(ring)
        uc, vc = (U[i0] + U[i1]) / 2, (Vv[j0] + Vv[j1]) / 2
        Au, Av = (U[i1] - U[i0]) / 2, (Vv[j1] - Vv[j0]) / 2
        st = [((U[i] - uc) / Au, (Vv[j] - vc) / Av) for i, j in ring]
        kind = f['kind']
        fm = f.get('mat', mat)
        em = f.get('emat', fm)
        w, d = f.get('w', .03), f.get('d', .025)
        if kind == 'groove':          # engraved outline, flush centre
            prof = [(0, 0, mat), (.2 * w, -d, 'groove'), (.8 * w, -d, 'groove'), (w, 0, 'groove')]
            fill = (0., fm)
        elif kind == 'plate':         # raised, bolted-on plate
            h, c = f.get('h', .03), f.get('c', .015)
            prof = [(0, 0, mat), (.004, h - c, em), (c, h, em)]
            fill = (h, fm)
        elif kind == 'hatch':         # groove, then slightly proud access cover
            h = f.get('h', .012)
            prof = [(0, 0, mat), (.2 * w, -d, 'groove'), (.75 * w, -d, 'groove'), (w, h - .006, em), (w + .012, h, em)]
            fill = (h, fm)
        elif kind == 'recess':        # sunk pocket
            c = f.get('c', .012)
            prof = [(0, 0, mat), (c, -c, em), (c + .006, -d, em), (c + .02, -d - .008, fm)]
            fill = (-d - .008, fm)
        elif kind == 'slot':          # dark vent slot
            prof = [(0, 0, mat), (.2 * min(f['su'], f['sv']), -d * .5, em), (.26 * min(f['su'], f['sv']), -d, 'dark')]
            fill = (-d, 'dark')
        elif kind == 'hole':          # window right through the shell, rolled rim
            lp = f.get('lip', .05)
            if lp > 0:
                h = f.get('h', lp * .75)
                prof = [(-lp * .95, 0, mat), (-lp * .70, h * .80, em), (-lp * .35, h, em), (0., h * .72, em),
                        (lp * .16, 0., em), (lp * .16, -t, em)]
            else:
                prof = [(0, 0, mat), (.012, -.012, em), (.012, -t, em)]
            fill = None
        else:
            raise ValueError(kind)

        # the surface between the rect and the outline
        prev = [io(i, j) for i, j in ring]
        prevuv = [(X[i], Y[j]) for i, j in ring]
        path, last = 0., None
        loop_uv2 = None
        for q, (ins, hgt, m) in enumerate(prof):
            if last is not None:
                path += math.hypot(ins - last[0], hgt - last[1])
            else:
                path = ins
            last = (ins, hgt)
            uvp, pp = [], []
            for (s, tt) in st:
                a, b = _outline(s, tt, f['hu'] - ins / f['a'], f['hv'] - ins / f['b'],
                                max(f['r'] - ins, .004) / f['a'], max(f['r'] - ins, .004) / f['b'])
                pp.append((uc + a, vc + b))
                ins2 = min(path, .42 * min(f['su'], f['sv']))
                a, b = _outline(s, tt, f['hu'] - ins2 / f['a'], f['hv'] - ins2 / f['b'],
                                max(f['r'] - ins2, .004) / f['a'], max(f['r'] - ins2, .004) / f['b'])
                uvp.append((cx(uc + a), cy(vc + b)))
            pu, pv = np.array([p[0] for p in pp]), np.array([p[1] for p in pp])
            if kind == 'hole' and q == len(prof) - 1:
                # last hole loop sits exactly on the inner surface
                pos = W.P(pu, pv) - W.N(pu, pv) * t
            else:
                pos = W.P(pu, pv) + W.N(pu, pv) * hgt
            b0 = g.verts(pos, W.N(pu, pv) if fill is not None and q == len(prof) - 1 else None)
            cur = [b0 + k for k in range(K)]
            for k in range(K):
                k1 = (k + 1) % K
                g.face([prev[k], prev[k1], cur[k1], cur[k]], [prevuv[k], prevuv[k1], uvp[k1], uvp[k]], ch,
                       mat if q == 0 else prof[q][2])
            prev, prevuv, loop_uv2 = cur, uvp, pp
        if fill is not None:
            hgt, m = fill
            ni, nj = i1 - i0, j1 - j0
            # Coons patch in parameter space
            G = np.zeros((ni + 1, nj + 1, 2))
            Gt = np.zeros((ni + 1, nj + 1, 2))
            idx = -np.ones((ni + 1, nj + 1), int)
            for k, (i, j) in enumerate(ring):
                G[i - i0, j - j0] = loop_uv2[k]
                Gt[i - i0, j - j0] = prevuv[k]
                idx[i - i0, j - j0] = prev[k]
            for A in (G, Gt):
                for i in range(1, ni):
                    a = (U[i0 + i] - U[i0]) / (U[i1] - U[i0])
                    for j in range(1, nj):
                        b = (Vv[j0 + j] - Vv[j0]) / (Vv[j1] - Vv[j0])
                        A[i, j] = ((1 - a) * A[0, j] + a * A[ni, j] + (1 - b) * A[i, 0] + b * A[i, nj]
                                   - (1 - a) * (1 - b) * A[0, 0] - a * (1 - b) * A[ni, 0]
                                   - (1 - a) * b * A[0, nj] - a * b * A[ni, nj])
            if ni > 1 and nj > 1:
                gu, gv = G[1:-1, 1:-1, 0], G[1:-1, 1:-1, 1]
                dome = f.get('dome', 0.)
                hh = hgt
                if dome:
                    sa = np.linspace(-1, 1, ni + 1)[1:-1, None]
                    sb = np.linspace(-1, 1, nj + 1)[None, 1:-1]
                    hh = hgt + dome * ((1 - sa ** 2) * (1 - sb ** 2))[..., None]
                b0 = g.verts(W.P(gu, gv) + W.N(gu, gv) * hh, None if dome else W.N(gu, gv))
                idx[1:-1, 1:-1] = b0 + np.arange((ni - 1) * (nj - 1)).reshape(ni - 1, nj - 1)
            for i in range(ni):
                for j in range(nj):
                    g.face([idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]],
                           [Gt[i, j], Gt[i + 1, j], Gt[i + 1, j + 1], Gt[i, j + 1]], ch, m)
        else:
            holes.append((f, ring, prev))

    # ---- inner surface (coarser)
    must_u, must_v = {0, nu - 1}, {0, nv - 1}
    for f, _, _ in holes:
        must_u |= set(range(f['i0'], f['i1'] + 1))
        must_v |= set(range(f['j0'], f['j1'] + 1))

    def pick(L, must, XX):
        out, last = [], -9
        for i in range(len(L)):
            if i in must or XX[i] - last > inres * res:
                out.append(i)
                last = XX[i]
        if len(out) > 2 and (len(L) - 2) == out[-2] and out[-2] not in must:
            out.pop(-2)
        return out
    Iu, Iv = pick(U, must_u, X), pick(Vv, must_v, Y)
    Pi = P0 - N0 * t

    def refine(I, P, XX, lim):
        """on flared plates a coarse inner layer would cut through the outer one: add rows until it stays inside"""
        I = sorted(I)
        k = 0
        while k < len(I) - 1:
            a, b = I[k], I[k + 1]
            if b - a > 1:
                q = np.arange(a + 1, b)
                w = ((XX[q] - XX[a]) / max(XX[b] - XX[a], 1e-9))[:, None, None]
                dev = np.linalg.norm(P[q] - (P[a] * (1 - w) + P[b] * w), axis=2).max(1)
                if dev.max() > lim:
                    I.insert(k + 1, int(q[np.argmax(dev)]))
                    continue
            k += 1
        return I
    Iu, Iv = refine(Iu, Pi, X, .33 * t), refine(Iv, Pi.transpose(1, 0, 2), Y, .33 * t)
    Pi = Pi[np.ix_(Iu, Iv)]
    nvi = len(Iv) - 1 if closed else len(Iv)
    bi = g.verts(Pi[:, :nvi])
    pu, pv = {i: a for a, i in enumerate(Iu)}, {j: a for a, j in enumerate(Iv)}
    ii = lambda i, j: bi + pu[i] * nvi + (pv[j] % nvi if closed else pv[j])
    ci = g.chart(dens * dens_in)
    hcut = np.zeros((nu, nv), bool)
    for f, _, _ in holes:
        hcut[f['i0']:f['i1'], f['j0']:f['j1']] = True
    for a in range(len(Iu) - 1):
        for b in range(len(Iv) - 1):
            i, i_, j, j_ = Iu[a], Iu[a + 1], Iv[b], Iv[b + 1]
            if hcut[i, j]:
                continue
            g.face([ii(i, j), ii(i, j_), ii(i_, j_), ii(i_, j)],
                   [(X[i], Y[j]), (X[i], Y[j_]), (X[i_], Y[j_]), (X[i_], Y[j])], ci, mat_in)
    for f, ring, loop in holes:
        K = len(ring)
        uc, vc = (U[f['i0']] + U[f['i1']]) / 2, (Vv[f['j0']] + Vv[f['j1']]) / 2
        Au, Av = (U[f['i1']] - U[f['i0']]) / 2, (Vv[f['j1']] - Vv[f['j0']]) / 2
        ins = f.get('lip', .05) * .16 if f.get('lip', .05) > 0 else .012
        uvp = []
        for i, j in ring:
            a, b = _outline((U[i] - uc) / Au, (Vv[j] - vc) / Av, f['hu'] - ins / f['a'], f['hv'] - ins / f['b'],
                            max(f['r'] - ins, .004) / f['a'], max(f['r'] - ins, .004) / f['b'])
            uvp.append((cx(uc + a), cy(vc + b)))
        for k in range(K):
            k1 = (k + 1) % K
            a, b = ring[k], ring[k1]
            g.face([ii(*a), loop[k], loop[k1], ii(*b)],
                   [(X[a[0]], Y[a[1]]), uvp[k], uvp[k1], (X[b[0]], Y[b[1]])], ci, mat_in)

    # ---- rim
    def rim(loop):
        K = len(loop)
        Lp = np.array([P0[i, j] for i, j in loop])
        Ln = np.array([N0[i, j] for i, j in loop])
        Tn = unit(np.roll(Lp, -1, 0) - np.roll(Lp, 1, 0))
        E = unit(np.cross(Tn, Ln))
        ins = []
        for i, j in loop:
            i_ = min(max(i, 1), nu - 2)
            j_ = j if closed else min(max(j, 1), nv - 2)
            ins.append(P0[i_, j_])
        sg = np.sum(E * (Lp - np.array(ins)), 1)
        if sg.sum() < 0:
            E = -E
        if bead:
            rb = bead
            nb = max(4, int(Q.bead))
            hh = min(t / 2, rb * .98)
            e0 = sqrt(rb * rb - hh * hh)
            a0 = -math.acos(hh / rb)
            a1 = 2 * pi - (pi + a0)  # symmetric exit on the inner side
            angs = np.linspace(a0, pi - a0, nb + 1)
            prof = [(e0 + rb * sin(a), -t / 2 + rb * cos(a)) for a in angs][1:-1]
        else:
            k = 3 if Q.bead > 4 else 1
            angs = np.linspace(0, pi, k + 2)[1:-1]
            prof = [(t / 2 * sin(a), -t / 2 + t / 2 * cos(a)) for a in angs]
        cr = g.chart(dens * .8)
        seglen = np.linalg.norm(np.roll(Lp, -1, 0) - Lp, axis=1)
        xs = np.concatenate([[0], np.cumsum(seglen)])
        prev = [io(i, j) for i, j in loop]
        y0, last = 0., (0., 0.)
        for (e, h) in prof:
            y1 = y0 + math.hypot(e - last[0], h - last[1])
            last = (e, h)
            b0 = g.verts(Lp + E * e + Ln * h)
            cur = [b0 + k for k in range(K)]
            for k in range(K):
                k1 = (k + 1) % K
                g.face([prev[k], cur[k], cur[k1], prev[k1]],
                       [(xs[k], y0), (xs[k], y1), (xs[k + 1], y1), (xs[k + 1], y0)], cr, mat_rim)
            prev, y0 = cur, y1
        y1 = y0 + math.hypot(last[0], last[1] + t)
        keys = [k for k, (i, j) in enumerate(loop) if i in pu and j in pv]
        for a in range(len(keys)):
            ka = keys[a]
            kb = keys[(a + 1) % len(keys)]
            span = (kb - ka) % K or K
            outer = [prev[(ka + s) % K] for s in range(span + 1)]
            xu = [xs[ka + s] if ka + s <= K else xs[(ka + s) % K] + xs[K] for s in range(span + 1)]
            idx = [ii(*loop[ka])] + [ii(*loop[kb])] + outer[::-1]
            g.face(idx, [(xu[0], y1), (xu[-1], y1)] + [(x, y0) for x in xu[::-1]], cr, mat_rim)

    if closed:
        rim([(0, j) for j in range(nv - 1)])
        rim([(nu - 1, j) for j in range(nv - 1)][::-1])
    else:
        rim(perim(0, nu - 1, 0, nv - 1))
    return _compact(g)


def _compact(g):
    P, N = g.pos(), g.nrm()
    used = np.zeros(len(P), bool)
    for f in g.F:
        used[f] = True
    if used.all():
        g.V, g.VN = [P], [N]
        return g
    mp = np.cumsum(used) - 1
    g.F = [[int(mp[i]) for i in f] for f in g.F]
    g.V, g.VN = [P[used]], [N[used]]
    g.nv = int(used.sum())
    return g


# ------------------------------------------------------------------ solids
def solid(loft, nu=8, nv=16, cap=.02, mat='frame', dens=.7, share=None, mats=None, open_ends=False):
    """closed loft with softly rounded ends"""
    if Q.tol > 0:
        r_ = loft.r(np.linspace(0, 1, 7))
        nv = Q.sr(nv, float(r_.mean()), 6, 1.5)
        nv = max(Q.lo, nv + nv % 2)
    else:
        nu, nv = max(2, int(round(nu / max(Q.res ** .5, 1)))), Q.s(nv, 6)
    g = Geo()
    us = np.linspace(0, 1, nu + 1)
    if Q.tol > 0:
        a_, b_ = np.meshgrid(us, np.arange(8) / 8, indexing='ij')
        us = us[keep_rows(loft.P(a_, b_), Q.tol)]
        nu = len(us) - 1
    vs = np.arange(nv) / nv
    UU, VV = np.meshgrid(us, vs, indexing='ij')
    P = loft.P(UU, VV)
    rows = [P[i] for i in range(nu + 1)]
    rowm = [mat] * (nu + 1)
    if cap > 0 and not open_ends:
        for end in (0, 1):
            r0 = P[0] if end == 0 else P[-1]
            c = r0.mean(0)
            d = unit(P[0].mean(0) - P[1].mean(0)) if end == 0 else unit(P[-1].mean(0) - P[-2].mean(0))
            rad = np.linalg.norm(r0 - c, axis=1).mean()
            extra = []
            for a in ((35, 70, 90) if Q.bead > 4 else (60,) if cap > Q.tol else ()):
                a = radians(a)
                k = 1 - (1 - cos(a)) * min(cap / rad, .95)
                extra.append(c + (r0 - c) * k + d * cap * sin(a))
            if extra:
                rows = extra[::-1] + rows if end == 0 else rows + extra
    P = np.stack(rows)
    nu = len(rows) - 1
    x = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    per = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2).mean(0)
    y = np.concatenate([[0], np.cumsum(per)])
    b = g.grid(P, x, y, mat, dens, share, wrapv=True)
    if not open_ends:
        for end, row in ((0, 0), (1, nu)):
            ids = [b + row * nv + j for j in range(nv)]
            q = P[row]
            c = q.mean(0)
            ax = unit(q[0] - c)
            nn = unit(np.cross(q[0] - c, q[nv // 4] - c))
            ay = np.cross(nn, ax)
            uv = [(float(np.dot(p - c, ax)), float(np.dot(p - c, ay))) for p in q]
            c2 = g.chart(dens * .8, None if share is None else f'{share}c{end}')
            g.face(ids if end else ids[::-1], uv if end else uv[::-1], c2, mat)
    return g


def lathe(prof, segs=24, M=None, mat='steel', dens=.7, share=None, phase=0., arc=1.0, smooth=True):
    """revolve [(r,z[,mat])...] around local Z. r=0 makes a pole."""
    segs = Q.sr(segs, max(p[0] for p in prof), 5)
    g = Geo()
    pr = [(p[0], p[1]) for p in prof]
    ms = [p[2] if len(p) > 2 else None for p in prof]
    full = np.concatenate([[0], np.cumsum([math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pr[:-1], pr[1:])])])
    if Q.tol > 0 and len(pr) > 3:
        must = {i for i, x in enumerate(ms) if x} | {i - 1 for i, x in enumerate(ms) if x}
        must |= {i for i, p in enumerate(pr) if p[0] < 1e-6}
        k = keep_rows(np.array([[(a, b, 0.)] for a, b in pr]), Q.tol, {i for i in must if i >= 0})
        pr, ms, full = [pr[i] for i in k], [ms[i] for i in k], full[k]
    a = 2 * pi * (np.arange(segs) / segs + phase)
    ca, sa = np.cos(a), np.sin(a)
    ys = full
    rm = max(max(p[0] for p in pr), 1e-4)
    xs = np.linspace(0, 2 * pi * rm, segs + 1)
    c = g.chart(dens, share)
    prev = None
    cur_m = mat
    for q, (r, z) in enumerate(pr):
        if ms[q]:
            cur_m = ms[q]
        if r < 1e-6:
            b = g.verts([(0, 0, z)])
            cur = [b] * segs
            pole = True
        else:
            b = g.verts(np.stack([r * ca, r * sa, np.full(segs, z)], 1))
            cur = [b + k for k in range(segs)]
            pole = False
        if prev is not None:
            pc, ppole = prev
            for k in range(segs):
                k1 = (k + 1) % segs
                uv = [(ys[q - 1], xs[k]), (ys[q - 1], xs[k + 1]), (ys[q], xs[k + 1]), (ys[q], xs[k])]
                if pole and ppole:
                    continue
                if pole:
                    g.face([pc[k], pc[k1], cur[0]], [uv[0], uv[1], (ys[q], (xs[k] + xs[k + 1]) / 2)], c, cur_m)
                elif ppole:
                    g.face([pc[0], cur[k1], cur[k]], [(ys[q - 1], (xs[k] + xs[k + 1]) / 2), uv[2], uv[3]], c, cur_m)
                else:
                    g.face([pc[k], pc[k1], cur[k1], cur[k]], uv, c, cur_m)
        prev = (cur, pole)
    if M is not None:
        g.xf(M)
    return g


def cyl(r, z0, z1, ch=.01, segs=24, M=None, mat='steel', **k):
    """chamfered cylinder"""
    ch = min(ch, abs(z1 - z0) * .45, r * .6)
    return lathe([(0, z0), (r - ch, z0), (r, z0 + ch), (r, z1 - ch), (r - ch, z1), (0, z1)], segs, M, mat, **k)


def ring(r0, r1, z0, z1, ch=.008, segs=28, M=None, mat='steel', **k):
    ch = min(ch, abs(z1 - z0) * .4, (r1 - r0) * .4)
    return lathe([(r0, z0 + ch), (r0 + ch, z0), (r1 - ch, z0), (r1, z0 + ch), (r1, z1 - ch), (r1 - ch, z1),
                  (r0 + ch, z1), (r0, z1 - ch), (r0, z0 + ch)], segs, M, mat, **k)


def box(sx, sy, sz, ch=.015, M=None, mat='frame', taper=(1, 1), shift=(0, 0), dens=.7, share=None, base=False):
    """chamfered box centred on the origin (or sitting on z=0 when base=True); taper scales the top"""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    ch = min(ch, hx * .8, hy * .8, hz * .8)
    g = Geo()
    pts, key = [], {}
    for ax in range(3):
        for sg in (-1, 1):
            for a in (-1, 1):
                for b in (-1, 1):
                    p = [0, 0, 0]
                    h = [hx, hy, hz]
                    o = [q for q in range(3) if q != ax]
                    p[ax] = sg * h[ax]
                    p[o[0]] = a * (h[o[0]] - ch)
                    p[o[1]] = b * (h[o[1]] - ch)
                    key[(ax, sg, a, b)] = len(pts)
                    k = (p[2] + hz) / (2 * hz)
                    fx, fy = 1 + (taper[0] - 1) * k, 1 + (taper[1] - 1) * k
                    pts.append((p[0] * fx + shift[0] * k, p[1] * fy + shift[1] * k, p[2] + (hz if base else 0)))
    plain = Q.tol > 0 and ch <= Q.tol * 3.5
    if plain:                                           # the bevel is below the error limit: six faces
        cor = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        key = {(ax, sg, a, b): cor.index(((sg, a, b), (a, sg, b), (a, b, sg))[ax]) for (ax, sg, a, b) in key}
        pts = []
        for a, b, c in cor:
            k = (c + 1) / 2
            pts.append((a * hx * (1 + (taper[0] - 1) * k) + shift[0] * k, b * hy * (1 + (taper[1] - 1) * k) + shift[1] * k, c * hz + (hz if base else 0)))
    b0 = g.verts(pts)
    P = np.array(pts)
    charts = {}
    for ax in range(3):
        for sg in (-1, 1):
            charts[(ax, sg)] = g.chart(dens, None if share is None else f'{share}{ax}{sg}')

    def uvp(i, ax):
        o = [q for q in range(3) if q != ax]
        return (P[i][o[0]], P[i][o[1]])

    def put(ids, ax, sg):
        g.face([b0 + i for i in ids], [uvp(i, ax) for i in ids], charts[(ax, sg)], mat)
    for ax in range(3):
        for sg in (-1, 1):
            put([key[(ax, sg, -1, -1)], key[(ax, sg, 1, -1)], key[(ax, sg, 1, 1)], key[(ax, sg, -1, 1)]], ax, sg)
    for a1, a2 in (() if plain else ((0, 1), (0, 2), (1, 2))):
        a3 = 3 - a1 - a2
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                def kk(ax, sg, oth_ax, oth_s, s3):
                    o = [q for q in range(3) if q != ax]
                    d = {oth_ax: oth_s, a3: s3}
                    return key[(ax, sg, d[o[0]], d[o[1]])]
                ids = [kk(a1, s1, a2, s2, -1), kk(a1, s1, a2, s2, 1), kk(a2, s2, a1, s1, 1), kk(a2, s2, a1, s1, -1)]
                put(ids, a1 if a1 != 0 else a2, s1 if a1 != 0 else s2)
    for sx_ in (() if plain else (-1, 1)):
        for sy_ in (-1, 1):
            for sz_ in (-1, 1):
                put([key[(0, sx_, sy_, sz_)], key[(1, sy_, sx_, sz_)], key[(2, sz_, sx_, sy_)]], 2, sz_)
    if M is not None:
        g.xf(M)
    return g


def prism(pts, h, ch=.012, M=None, mat='frame', dens=.7, share=None, mid=False):
    """extrude a 2D outline (CCW) along local Z with chamfered edges"""
    q = np.asarray(pts, float)
    a = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    if a < 0:
        q = q[::-1]
    per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1))])
    if Q.tol > 0 and len(q) > 5:
        lp = np.concatenate([q, q[:1]])
        k = keep_rows(np.concatenate([lp, np.zeros((len(lp), 1))], 1)[:, None], Q.tol, (len(q) // 2, len(q) // 4, len(q) * 3 // 4))
        per = per[k]
        q = q[k[:-1]]
    n = len(q)
    e1 = unit(q - np.roll(q, 1, 0))
    e2 = unit(np.roll(q, -1, 0) - q)
    n1 = np.stack([e1[:, 1], -e1[:, 0]], 1)
    n2 = np.stack([e2[:, 1], -e2[:, 0]], 1)
    mi = unit(n1 + n2)
    k = 1 / np.maximum(np.sum(mi * n1, 1), .5)
    ch = min(ch, h * .4)
    ins = q - mi * (k * ch)[:, None]
    z0, z1 = (-h / 2, h / 2) if mid else (0, h)
    g = Geo()
    plain = Q.tol > 0 and ch <= Q.tol * 3.5
    if plain:
        ins, ch = q, 0.

    def lv(a, z):
        return g.verts(np.concatenate([a, np.full((n, 1), z)], 1))
    l0 = lv(ins, z0)
    l1, l2 = (l0, None) if plain else (lv(q, z0 + ch), lv(q, z1 - ch))
    l3 = lv(ins, z1)
    l2 = l3 if plain else l2
    c0, c1, cs = (g.chart(dens, None if share is None else f'{share}{s}') for s in 'abs')
    g.face([l0 + i for i in range(n)][::-1], [tuple(p) for p in ins][::-1], c0, mat)
    g.face([l3 + i for i in range(n)], [tuple(p) for p in ins], c1, mat)
    for i in range(n if not plain else 0):
        j = (i + 1) % n
        g.face([l0 + i, l0 + j, l1 + j, l1 + i], [ins[i], ins[j], q[j], q[i]], c0, mat)
        g.face([l1 + i, l1 + j, l2 + j, l2 + i], [(per[i], 0), (per[i + 1], 0), (per[i + 1], h), (per[i], h)], cs, mat)
        g.face([l2 + i, l2 + j, l3 + j, l3 + i], [q[i], q[j], ins[j], ins[i]], c1, mat)
    for i in range(n if plain else 0):
        j = (i + 1) % n
        g.face([l1 + i, l1 + j, l2 + j, l2 + i], [(per[i], 0), (per[i + 1], 0), (per[i + 1], h), (per[i], h)], cs, mat)
    if M is not None:
        g.xf(M)
    return g


def link2d(p0, r0, p1, r1, waist=1.0, n=7):
    """outline of a two-boss link plate, waist<1 pinches the middle"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = unit(p1 - p0)
    q = np.array([-d[1], d[0]])
    a0 = np.linspace(pi / 2, 3 * pi / 2, n)
    a1 = np.linspace(-pi / 2, pi / 2, n)
    A = [p0 + r0 * (cos(a) * d + sin(a) * q) for a in a0]
    B = [p1 + r1 * (cos(a) * d + sin(a) * q) for a in a1]
    m0, m1 = (p0 + p1) / 2, (r0 + r1) / 2 * waist
    if waist < .98:
        return np.array(A + [m0 - q * m1] + B + [m0 + q * m1])
    return np.array(A + B)


def tube(pts, r, segs=10, mat='hose', n=None, rib=0., ribh=.18, caps=True, dens=.6, share=None, collars=None, smooth=True,
         cmat='steel'):
    """swept tube. rib = spacing of ribs in metres (0 = smooth). r scalar or list along the path."""
    segs = Q.sr(segs, float(np.max(r)), 4, 1.15)
    c = Crv(pts) if smooth else None
    if smooth:
        a, t = c.arc()
        L = c.length
        if rib and Q.ribs:
            k = max(2, int(round(L / rib)))
            s = np.concatenate([[(i + o) / k for o in (0., .30, .42, .88)] for i in range(k)] + [[1.]])
            rr = np.concatenate([[1., 1., 1 + ribh, 1 + ribh] for i in range(k)] + [[1.]])
            # square-ish ribs read as segmented hose
            s, ix = np.unique(np.round(s, 6), return_index=True)
            rr = rr[ix]
        else:
            m = n or max(4, int(L / (.09 * max(Q.res, 1)) + 4))
            m = max(3, int(round(m / max(Q.res ** .5, 1)))) if Q.res > 1 else m
            s = np.linspace(0, 1, m + 1)
            if Q.tol > 0:
                s = np.linspace(0, 1, 33)
                s = s[keep_rows(c(np.interp(s, a, t))[:, None], Q.tol * 1.2, (16,) if L > .5 else ())]
            rr = np.ones(len(s))
        P = c(np.interp(s, a, t))
    else:
        P = np.asarray(pts, float)
        s = np.linspace(0, 1, len(P))
        rr = np.ones(len(P))
    if np.isscalar(r):
        rad = rr * r
    else:
        rad = rr * np.interp(s, np.linspace(0, 1, len(r)), r)
    Tn = unit(np.gradient(P, axis=0))
    x = np.array([0, 0, 1.]) if abs(Tn[0][2]) < .9 else np.array([1., 0, 0])
    x = unit(x - Tn[0] * np.dot(x, Tn[0]))
    X = [x]
    for i in range(1, len(P)):
        x = X[-1] - Tn[i] * np.dot(X[-1], Tn[i])
        X.append(unit(x))
    X = np.array(X)
    Yy = np.cross(Tn, X)
    an = 2 * pi * np.arange(segs) / segs
    G = P[:, None] + rad[:, None, None] * (X[:, None] * np.cos(an)[None, :, None] + Yy[:, None] * np.sin(an)[None, :, None])
    g = Geo()
    Lc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    y = np.linspace(0, 2 * pi * float(np.max(rad)), segs + 1)
    b = g.grid(G, Lc, y, mat, dens, share, wrapv=True)
    if caps:
        for row in (0, len(P) - 1):
            ids = [b + row * segs + j for j in range(segs)]
            uv = [(float(rad[row] * cos(w)), float(rad[row] * sin(w))) for w in an]
            cc = g.chart(dens, None if share is None else f'{share}cap')
            g.face(ids if row else ids[::-1], uv if row else uv[::-1], cc, mat)
    g.s = s
    g.path = P
    if collars is None:
        collars = []
    r0 = r if np.isscalar(r) else max(r)
    out = g
    if collars:
        for q in collars:
            i = int(np.argmin(abs(s - q)))
            z = Tn[i] * (1 if q < .5 else -1)
            off = 0
            F = frame(P[i], z, X[i])
            k = lathe([(0, -.2 * r0), (r0 * 1.25, -.2 * r0), (r0 * 1.42, 0), (r0 * 1.42, r0 * .9), (r0 * 1.2, r0 * 1.15), (r0 * 1.2, r0 * 1.9),
                       (r0 * .9, r0 * 2.0)], max(8, segs), F, cmat, dens=.5, share='collar' if share is None else share + 'col')
            out = merge(out, k)
        out.s, out.path = s, P
    return out


def bolt(M, r=.03, h=None, mat='steel', washer=True):
    h = h or r * .8
    g = Geo()
    if washer:
        g.add(lathe([(0, -r * .3), (r * 1.45, -r * .3), (r * 1.45, r * .12), (0, r * .12)], 10, M, mat, dens=.4, share='bolt_w'))
    g.add(lathe([(r, 0), (r, h - r * .18), (r * .82, h), (0, h)], 6, M, mat, dens=.4, share='bolt_h'))
    return g


def rivet(M, r=.02, mat='steel'):
    return lathe([(r, -r * .2), (r * .96, r * .25), (r * .6, r * .62), (0, r * .72)], 8, M, mat, dens=.4, share='rivet')


def bolts_on(surf, uvs, r=.03, h=0., mat='steel', kind=bolt):
    g = Geo()
    for u, v in uvs:
        g.add(kind(surf.frame(u, v, h), r, mat=mat))
    return g


def spring(p0, p1, r, wire, turns=6, segs=6, mat='steel', per=14):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    F = frame(p0, p1 - p0, (1, 0, .1))
    L = np.linalg.norm(p1 - p0)
    if Q.tol > .008:
        g = tube([p0, p1], r, 8, mat, n=1, dens=.4)
        return g
    n = int(turns * Q.s(per, 7))
    a = np.linspace(0, 2 * pi * turns, n + 1)
    z = np.interp(np.linspace(0, 1, n + 1), [0, .04, .96, 1], [wire, wire * 1.6, L - wire * 1.6, L - wire])
    pts = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
    return tube(xf(F, pts), wire, segs, mat, smooth=False, dens=.4)


# ------------------------------------------------------------------ engineering assemblies
def eye(M, r, w, mat='bronze', pin=True, pinmat='steel'):
    """clevis eye: ring with a pin through it. local Z is the pin axis."""
    g = ring(r * .42, r, -w / 2, w / 2, .12 * r, 18, M, mat, dens=.5, share='eye')
    if pin:
        g.add(lathe([(0, -w * .72), (r * .36, -w * .72), (r * .42, -w * .66), (r * .42, w * .66), (r * .36, w * .72), (0, w * .72)], 12, M, pinmat,
                    dens=.4, share='eyepin'))
    return g


STROKES = []      # (barrel eye, rod eye, rod inner end, barrel mouth, radius) of every cylinder built


def hydraulic(p0, p1, r, pin=(1, 0, 0), barrel=.58, mat='frame', rodmat='chrome', cap='steel', ext=0.0, ribs=2, port=None, eye0=1.0, eye1=1.0, stroke=None):
    """Hydraulic cylinder from p0 (barrel eye) to p1 (rod eye). Returns (barrel_geo, rod_geo).

    stroke = (shortest, longest) working length over rest length: sizes barrel and rod so that the rod neither
    punches through the barrel's base nor leaves its mouth anywhere in that range
    """
    p0, p1, pin = np.asarray(p0, float), np.asarray(p1, float), unit(pin)
    ax = unit(p1 - p0)
    L = np.linalg.norm(p1 - p0)
    F = frame(p0, ax, pin)
    er = r * .95 * eye0
    a0 = er * .75
    b1 = L * barrel
    er1 = r * .85 * eye1
    in_ = max(b1 - L * .40, a0 + r)
    if stroke:
        k0, k1 = stroke
        lo = a0 + r * .30 + (1 - k0) * L
        need = lo + (k1 - 1) * L + r * .75
        top = k0 * L - er1 * 1.15 - r * .25
        b1 = min(max(b1, need), top)
        in_ = min(lo, b1 - (k1 - 1) * L - r * .4)
        if need > top + 1e-4:
            print(f'STROKE cylinder at {np.round(p0, 2)}: {k0:.2f}-{k1:.2f} of {L:.2f} m is {need - top:.3f} m more than one stage can do')
    P = [(0, a0), (r * .72, a0), (r * .8, a0 + r * .1), (r * 1.16, a0 + r * .25, cap), (r * 1.16, a0 + r * .75), (r, a0 + r * .85, mat)]
    for i in range(ribs):
        z = a0 + r * .85 + (b1 - a0 - r * 1.9) * (i + 1) / (ribs + 1)
        P += [(r, z - r * .13), (r * 1.09, z - r * .09), (r * 1.09, z + r * .09), (r, z + r * .13)]
    P += [(r, b1 - r * .95), (r * 1.2, b1 - r * .85, cap), (r * 1.2, b1 - r * .2), (r * 1.05, b1 - r * .08), (r * .74, b1, 'rubber'),
          (r * .62, b1 + r * .12), (r * .56, b1 + r * .12)]
    B = lathe(P, 18, F, mat, dens=.6)
    B.add(eye(frame(p0, pin, ax), er, r * 1.15, cap))
    # bolted gland
    for k in range(6):
        a = k * pi / 3
        B.add(bolt(F @ T(r * 1.03 * cos(a), r * 1.03 * sin(a), b1 - r * .14), r * .10, washer=False))
    # ports with a rigid line between them
    q = unit(np.cross(ax, pin)) if port is None else unit(np.asarray(port, float) - ax * np.dot(port, ax))
    z0, z1 = a0 + r * 1.35, b1 - r * 1.5
    if z1 - z0 > r * 1.2:
        for z in (z0, z1):
            B.add(cyl(r * .22, 0, r * .55, r * .04, 8, frame(p0 + ax * z + q * r * .9, q, ax), 'bronze', dens=.4, share='port'))
        a, b = p0 + ax * z0 + q * r * 1.32, p0 + ax * z1 + q * r * 1.32
        B.add(tube([a, a + (q * .25 + ax * .22) * r, b + (q * .25 - ax * .22) * r, b], r * .11, 6, 'bronze', n=8, dens=.4, share='hline'))
    e1 = L - er1 * .75
    # the rod continues inside the barrel so the joint can extend
    STROKES.append((p0, p1, in_, b1, r, a0, er1))
    Rr = r * .52
    RD = lathe([(0, in_), (Rr, in_), (Rr, e1 - r * .35), (r * .78, e1 - r * .25, cap), (r * .78, e1), (r * .5, e1 + r * .08), (0, e1 + r * .08)], 14, F, rodmat,
               dens=.5)
    RD.add(eye(frame(p1, pin, ax), er1, r * .95, cap))
    return B, RD


def lens(M, r, depth=None, mat='lens', rimmat='frame', hood=0.):
    """recessed glass optic with stepped barrel; local +Z looks out"""
    d = depth or r * 1.1
    g = lathe([(r * 1.35, -d), (r * 1.35, -r * .1), (r * 1.22, r * .06), (r * 1.06, r * .06), (r, 0), (r * .96, -r * .18, 'dark'),
               (r * .86, -r * .24)], 22, M, rimmat, dens=.8)
    g.add(lathe([(r * .88, -r * .26), (r * .70, -r * .10), (r * .42, 0), (0, r * .045)], 20, M, mat, dens=1.2))
    if hood:
        h = Arch([(0, r * 1.32, -r * .1), (0, r * 1.36, hood)], (1, 0, 0), r * 1.2, r * .9, out=(0, 1, 0))
        g.add(shell(Xf(h, M), .02, .08, 0, mat=rimmat, mat_in='dark', dens=.6))
    return g


# ------------------------------------------------------------------ MODEL: collects parts per object
class Model:
    def __init__(self, name):
        self.name = name
        self.parts = []     # (object, geo, weights)
        self.n = 0
        self.density = {}   # object -> texture density multiplier
        self.chart_k = {}   # (part, chart) -> density multiplier, set from visibility

    def put(self, obj, geo, bone, mirror=None):
        """bone: name, or dict name->per-vertex weight array"""
        if geo is None or not geo.charts:
            return
        self.parts.append((obj, geo, bone))

    def hose(self, obj, geo_tube, stops):
        """skin a tube across bones. stops: [(s, bone), ...] with s along the tube 0..1"""
        P = geo_tube.pos()
        path = geo_tube.path
        s = geo_tube.s
        # nearest path sample per vertex
        w = {}
        best = np.zeros(len(P))
        for a in range(0, len(P), 4096):
            d = np.linalg.norm(P[a:a + 4096, None] - path[None], axis=2)
            best[a:a + 4096] = s[np.argmin(d, 1)]
        ss = [q[0] for q in stops]
        bones = [q[1] for q in stops]
        acc = {}
        for i, b in enumerate(bones):
            y = [0.] * len(ss)
            y[i] = 1.
            f = np.interp(best, ss, y)
            f = f * f * (3 - 2 * f)
            acc[b] = acc.get(b, 0) + f
        tot = sum(acc.values())
        self.parts.append((obj, geo_tube, {b: a / tot for b, a in acc.items()}))

    def tris(self):
        d = {}
        for o, g, b in self.parts:
            d[o] = d.get(o, 0) + g.ntri()
        return d
