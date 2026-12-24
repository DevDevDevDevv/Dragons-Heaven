"""hull.py : skins for something very large, drawn as the airship of the film is drawn: swollen bodies covered with a labyrinth of plates.

A body is a function that gives a point for (s, t), both 0 to 1, along it and round it. Its skin is cut into cells of about a metre and a half; the
cells grow together into plates that wind round each other, each a little higher or lower than the next. The lines between them are real gaps, since
the painter draws its ink where a surface ends. Metres, Unreal's axes: X ahead, Y to starboard, Z up."""
import bpy, math, os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXP = os.path.join(ROOT, 'ArtCollection', 'Environment', 'Ship', 'Exports')
KIND = dict(wall=1.0, paint=.9, metal=.8, dark=.7, cloth=.6, sign=.5, glass=.4, lamp=.3, leaf=.2, goods=.1, water=.04)      # as in citykit
TAU = 2 * math.pi


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def step(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Skin:
    """faces of four corners in blocks, with a colour and a kind for each"""
    def __init__(self):
        self.p, self.c, self.u = [], [], []

    def quads(self, P, colour, kind='paint', size=0., uv=None):
        """P: (n, 4, 3), counter-clockwise from outside; colour: one, or one a face"""
        P = np.asarray(P, float).reshape(-1, 4, 3)
        if not len(P):
            return
        c = np.empty((len(P), 4))
        c[:, :3] = rgb(colour) if isinstance(colour, str) else colour
        c[:, 3] = KIND[kind]
        self.p.append(P), self.c.append(c)
        q = np.zeros((len(P), 4, 3))
        q[:, :, 2] = size
        if uv is not None:
            q[:, :, :2] = uv
        self.u.append(q)

    def grid(self, P, colour, kind='paint', flip=False):
        """a sheet of points (n, m, 3)"""
        a = np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]], 2).reshape(-1, 4, 3)
        self.quads(a[:, ::-1] if flip else a, colour, kind)

    def box(self, c, s, colour, kind='paint', R=None):
        x, y, z = [q / 2 for q in s]
        P = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
        P = (P if R is None else P @ np.asarray(R).T) + np.asarray(c, float)
        self.quads(P[[(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]], colour, kind)

    def tube(self, pts, r, colour, kind='metal', n=14, cap=True):
        """a pipe along points; r one number or one a point"""
        pts = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(r, float), (len(pts),))
        d = np.gradient(pts, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        up = np.array([0, 0, 1.]) if abs(d[0][2]) < .9 else np.array([1., 0, 0])
        a = np.linspace(0, TAU, n + 1)
        G = []
        u = np.cross(up, d[0])
        for q, e, k in zip(pts, d, r):
            u = u - e * (u @ e)                                               # handed on from ring to ring: a pipe may turn upright on its way
            if np.linalg.norm(u) < 1e-3:
                u = np.cross(e, [e[1], e[2], e[0]] if abs(e.sum()) < 1.7 else [1., 0, 0])
            u = u / np.linalg.norm(u)
            w = np.cross(e, u)
            G.append(q + k * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        G = np.array(G)
        self.grid(G, colour, kind, flip=True)
        if cap:
            for i, f in ((0, False), (-1, True)):
                m = np.broadcast_to(pts[i], G[i].shape)
                self.grid(np.stack([m, G[i]]), colour, kind, flip=f)

    def lathe(self, prof, o, colour, kind='metal', n=40, axis=(0, 0, 1)):
        """a profile of (radius, height), turned round an axis"""
        a = np.linspace(0, TAU, n + 1)
        ax = np.asarray(axis, float) / np.linalg.norm(axis)
        ref = np.array([1., 0, 0]) if abs(ax[0]) < .9 else np.array([0, 1., 0])
        u = np.cross(ax, ref); u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        G = np.array([np.asarray(o, float) + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) + h * ax for r, h in prof])
        self.grid(G, colour, kind, flip=True)

    def add(self, other, flip_y=False):
        for p, c, u in zip(other.p, other.c, other.u):
            self.p.append((p * [1, -1, 1])[:, ::-1] if flip_y else p), self.c.append(c), self.u.append(u[:, ::-1] if flip_y else u)

    def count(self):
        return 2 * sum(len(q) for q in self.p)

    def build(self, name, export=True):
        assert np.isfinite(np.concatenate(self.p)).all(), name + ' has broken corners'
        P, C, U = np.concatenate(self.p) * [1, -1, 1], np.concatenate(self.c), np.concatenate(self.u)
        P, U = P[:, ::-1], U[:, ::-1]                                      # mirrored, so the faces are turned round
        key = np.round(P.reshape(-1, 3), 3)
        V, idx = np.unique(key, axis=0, return_inverse=True)
        idx = idx.reshape(-1, 4)
        ok = np.array([(idx[:, i] != idx[:, (i + 1) % 4]) for i in range(4)]).sum(0)
        good = ok == 4
        me = bpy.data.meshes.new(name)
        faces = [tuple(f) for f in idx[good]]
        keep = list(np.where(good)[0])
        corner = [np.arange(4)] * len(faces)
        for j in np.where(ok == 3)[0]:                                     # a corner has run into its neighbour
            f, use = idx[j], []
            for i in range(4):
                if f[i] != f[(i + 1) % 4]:
                    use.append(i)
            if len({f[i] for i in use}) == 3:
                faces.append(tuple(f[i] for i in use)), keep.append(j), corner.append(np.array(use))
        me.from_pydata(V.tolist(), [], faces)
        n = np.array([len(f) for f in faces])
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        uv, uw = me.uv_layers.new(name='UVMap'), me.uv_layers.new(name='Ids')
        keep = np.array(keep)
        ca.data.foreach_set('color_srgb', np.repeat(C[keep], n, 0).astype(np.float32).ravel())
        u = np.concatenate([U[j][q] for j, q in zip(keep, corner)])
        uv.data.foreach_set('uv', u[:, :2].astype(np.float32).ravel())
        ids = np.random.default_rng(3).random(len(U))[keep]
        uw.data.foreach_set('uv', np.stack([np.repeat(ids, n), u[:, 2]], 1).astype(np.float32).ravel())
        me.materials.append(bpy.data.materials.get('M_DH_Ship') or bpy.data.materials.new('M_DH_Ship'))
        me.update()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(32))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob['tris'] = int((n - 2).sum())
        if export:
            os.makedirs(EXP, exist_ok=True)
            bpy.ops.object.select_all(action='DESELECT')
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', bake_space_transform=True,
                                     add_leaf_bones=False, bake_anim=False, use_tspace=False, colors_type='SRGB')
        return ob


# ---------------------------------------------------------------------------------------------- the labyrinth
def labyrinth(nu, nv, r, wrap=True, snakes=.55):
    """cells of a grid grown together: some to blocks, most to narrow ways that turn a corner or two"""
    L = -np.ones((nu, nv), int)
    n = 0
    for q in r.permutation(nu * nv):
        i, j = divmod(int(q), nv)
        if L[i, j] >= 0:
            continue
        L[i, j] = n
        if r.random() < snakes:
            d = [(1, 0), (0, 1), (-1, 0), (0, -1)][r.integers(4)]
            a, b = i, j
            for _ in range(r.integers(1, 4)):
                for _ in range(r.integers(2, 9) if d[0] else r.integers(1, 5)):
                    c, e = a + d[0], b + d[1]
                    if wrap:
                        c %= nu
                    if not (0 <= c < nu and 0 <= e < nv) or L[c, e] >= 0:
                        break
                    a, b = c, e
                    L[a, b] = n
                d = (d[1], d[0]) if r.random() < .5 else (-d[1], -d[0])
        else:
            w, h = r.integers(1, 8), r.integers(1, 5)
            for a in range(i, i + w):
                c = a % nu if wrap else a
                if c >= nu or L[c, j] >= 0 and a > i:
                    break
                for b in range(j, min(j + h, nv)):
                    if L[c, b] >= 0 and (c, b) != (i, j):
                        break
                    L[c, b] = n
        n += 1
    return L, n


def plates(skin, at, nu, nv, tint, seed=1, wrap=True, gap=.13, rise=.42, hole=None, snakes=.55, kind='paint', low=.30, flip=False):
    """at(s, t): points (n, 3) of the body; tint(point, normal, a number of the plate's own, dice) gives its colour; hole(points): True where nothing is drawn"""
    r = np.random.default_rng(seed)
    s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij')
    P = at(s.ravel(), t.ravel()).reshape(nu + 1, nv + 1, 3)
    dU, dV = np.gradient(P, axis=0), np.gradient(P, axis=1)
    if wrap:
        dU[0] = dU[-1] = (P[1] - P[-2]) / 2
    N = np.cross(dU, dV)
    N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9
    if flip:
        N = -N
    L, n = labyrinth(nu, nv, r, wrap, snakes)
    H = r.choice([.08, .16, .26, .36, 1.], n, p=[.25, .27, .24, .16, .08]) * rise
    mid = (P[:-1, :-1] + P[1:, 1:]) / 2
    nor = N[:-1, :-1]
    first = np.zeros(n, int)
    first[L.ravel()[::-1]] = np.arange(nu * nv)[::-1]
    col = np.array([tint(mid.reshape(-1, 3)[k], nor.reshape(-1, 3)[k], r) for k in first])
    off = hole(mid.reshape(-1, 3)).reshape(nu, nv) if hole is not None else np.zeros((nu, nv), bool)
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    na, nb, nc, nd = N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]
    un = lambda x: x / (np.linalg.norm(x, axis=2)[..., None] + 1e-9)
    len_u, len_v = np.linalg.norm(b - a, axis=2), np.linalg.norm(d - a, axis=2)
    gu, gv = np.minimum(gap / (len_u + 1e-6), .3), np.minimum(gap / (len_v + 1e-6), .3)
    ro = lambda x, k, ax: np.roll(x, k, ax)
    e0, e1 = ro(L, 1, 0) != L, ro(L, -1, 0) != L                            # is there a gap on this side
    f0, f1 = ro(L, 1, 1) != L, ro(L, -1, 1) != L
    if not wrap:
        e0[0], e1[-1] = True, True
    f0[:, 0], f1[:, -1] = True, True
    u0, u1, v0, v1 = gu * e0, 1 - gu * e1, gv * f0, 1 - gv * f1
    bi = lambda u, v, A, B, C, D: (A * (1 - u)[..., None] + B * u[..., None]) * (1 - v)[..., None] + (D * (1 - u)[..., None] + C * u[..., None]) * v[..., None]
    h = H[L][..., None]
    Q = [bi(u, v, a, b, c, d) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    M = [un(bi(u, v, na, nb, nc, nd)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    T = [q + m * h for q, m in zip(Q, M)]
    B = [q - m * low for q, m in zip(Q, M)]
    on = ~off
    cc = col[L]
    turn = (lambda X: X[:, ::-1]) if flip else (lambda X: X)
    skin.quads(turn(np.stack(T, 2)[on]), cc[on], kind)
    for (i, j), e in (((0, 1), f0), ((1, 2), e1), ((2, 3), f1), ((3, 0), e0)):
        m = on & e
        skin.quads(turn(np.stack([B[i], B[j], T[j], T[i]], 2)[m]), cc[m] * .62, kind)
    E = P - N * low                                                          # what lies at the bottom of the gaps
    g = np.stack([E[:-1, :-1], E[1:, :-1], E[1:, 1:], E[:-1, 1:]], 2)
    skin.quads(turn(g[on]), '#1B2230', 'dark')
    return L


# ---------------------------------------------------------------------------------------------- signs painted on a body
class Field:
    """a flat piece of paper laid over a body: (x, y) in metres to a point on the skin"""
    def __init__(self, skin, at, s0, t0, ls, lt, lift=.50, flip=False):
        self.k, self.at, self.o, self.l, self.h, self.flip = skin, at, (s0, t0), (ls, lt), lift, flip
        self.keep = None
        self.laid = []                                                        # what has been painted, flat: four corners each

    def __call__(self, xy):
        xy = np.asarray(xy, float).reshape(-1, 2)
        f = lambda x, y: self.at(self.o[0] + x / self.l[0], self.o[1] + y / self.l[1])
        p, e = f(xy[:, 0], xy[:, 1]), .05
        n = np.cross(f(xy[:, 0] + e, xy[:, 1]) - p, f(xy[:, 0], xy[:, 1] + e) - p)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        return p + n * self.h * (-1 if self.flip else 1), n * (-1 if self.flip else 1)

    def band(self, A, B, colour):
        """what lies between two lines with the same number of points"""
        A, B = np.asarray(A, float), np.asarray(B, float)
        if self.keep is not None:                                              # nothing is painted over a window: cut up finely, and left out there
            C = [A + (B - A) * t for t in np.linspace(0, 1, 5)]
            mid = lambda P, Q: self((P[:-1] + P[1:] + Q[:-1] + Q[1:]) / 4)[0]
            if any(self.keep(mid(P, Q)).any() for P, Q in zip(C[:-1], C[1:])):
                keep, self.keep = self.keep, None
                fine = lambda X: np.stack([np.interp(np.linspace(0, len(X) - 1, 3 * (len(X) - 1) + 1), np.arange(len(X)), X[:, i]) for i in (0, 1)], 1)
                for P, Q in zip(C[:-1], C[1:]):
                    P, Q = fine(P), fine(Q)
                    off = keep(mid(P, Q))
                    i = 0
                    while i < len(off):
                        j = i
                        while j < len(off) and not off[j]:
                            j += 1
                        if j > i:
                            self.band(P[i:j + 1], Q[i:j + 1], colour)
                        i = j + 1
                self.keep = keep
                return
        (a, na), (b, nb) = self(A), self(B)
        self.laid.append(np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1))
        area = np.sum((B[:-1, 0] - A[:-1, 0]) * (A[1:, 1] - A[:-1, 1]) - (B[:-1, 1] - A[:-1, 1]) * (A[1:, 0] - A[:-1, 0]))
        turn = (area > 0) == self.flip
        W = lambda X: X[:, ::-1] if turn else X
        self.k.quads(W(np.stack([a[:-1], b[:-1], b[1:], a[1:]], 1)), colour)
        d = self.h + .1
        self.k.quads(W(np.stack([a[1:], a[1:] - na[1:] * d, a[:-1] - na[:-1] * d, a[:-1]], 1)), rgb(colour) * .5)
        self.k.quads(W(np.stack([b[:-1], b[:-1] - nb[:-1] * d, b[1:] - nb[1:] * d, b[1:]], 1)), rgb(colour) * .5)

    def stroke(self, pts, w, colour):
        """a brush of one width along a line"""
        p = np.asarray(pts, float)
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        q = np.stack([-d[:, 1], d[:, 0]], 1) * w / 2
        self.band(p - q, p + q, colour)

    def arc(self, c, r, a0, a1, w, colour, n=0):
        a = np.radians(np.linspace(a0, a1, n or max(6, int(abs(a1 - a0) / 7))))
        self.stroke(np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1), w, colour)

    def disc(self, c, r, colour, n=26):
        a = np.linspace(0, TAU, n + 1)
        ring = np.stack([np.cos(a), np.sin(a)], 1)
        for r0, r1 in zip(np.linspace(.01, r, 4)[:-1], np.linspace(.01, r, 4)[1:]):
            self.band(np.asarray(c) + ring * r0, np.asarray(c) + ring * r1, colour)

    def line(self, a, b, w, colour):
        self.stroke(np.linspace(a, b, max(3, int(np.linalg.norm(np.subtract(b, a)) / 1.5))), w, colour)

    def fill(self, quad, colour, n=8):
        """four corners"""
        a, b, c, d = [np.asarray(q, float) for q in quad]
        t = np.linspace(0, 1, n)[:, None]
        for u0, u1 in zip(np.linspace(0, 1, n)[:-1], np.linspace(0, 1, n)[1:]):
            f = lambda u: (a + (b - a) * u) * (1 - t) + (d + (c - d) * u) * t
            self.band(f(u0), f(u1), colour)

    def seams(self, L, colour='#5A2420', w=.17):
        """the gaps between the plates run on through what is painted over them"""
        nu, nv = L.shape
        Q = np.concatenate(self.laid)
        lo, hi = Q.min(1), Q.max(1)
        def on(p):
            hit = np.zeros(len(p), bool)
            for q, a, b in zip(Q, lo, hi):
                m = np.where(((p > a) & (p < b)).all(1))[0]
                if not len(m):
                    continue
                e = np.roll(q, -1, 0) - q
                c = e[None, :, 0] * (p[m][:, None, 1] - q[None, :, 1]) - e[None, :, 1] * (p[m][:, None, 0] - q[None, :, 0])
                hit[m] |= (c >= -1e-6).all(1) | (c <= 1e-6).all(1)
            return hit
        I, J = np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij')
        for ax in (0, 1):
            m = np.roll(L, -1, ax) != L
            if ax:
                m[:, -1] = False
            i, j = I[m], J[m]
            a = np.stack([(i + 1) / nu if ax == 0 else i / nu, j / nv if ax == 0 else (j + 1) / nv], 1)
            d = np.array([0, 1 / nv] if ax == 0 else [1 / nu, 0])
            to = lambda q: (q - self.o) * self.l
            for k in range(5):
                p, q = to(a + d * k / 5), to(a + d * (k + 1) / 5)
                g = on((p + q) / 2) & on(p * .96 + q * .04) & on(q * .96 + p * .04)
                if not g.any():
                    continue
                side = np.array([w / 2, 0] if ax == 0 else [0, w / 2])
                P = [self(x)[0] + self(x)[1] * .05 for x in (p[g] - side, p[g] + side, q[g] + side, q[g] - side)]
                P = np.stack(P if (ax == 0) != self.flip else P[::-1], 1)
                self.k.quads(P, colour, 'dark')
