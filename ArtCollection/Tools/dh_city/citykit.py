"""citykit : building blocks of the city inside the walls (run in Blender through run.ps1).

Everything is modelled in metres in Unreal's axes (X, Y, Z up; the front of a building looks along -Y) and mirrored when it is written.
A whole building is one mesh with one material: the paint of a face is its vertex colour, and the colour's alpha says what it is (KIND),
so a street of houses costs one draw a mesh however many paints are on it. Collision is a handful of convex blocks drawn along with the walls."""
import bpy, bmesh, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXP = os.path.join(ROOT, 'ArtCollection', 'Environment', 'City', 'Exports')
PI, TAU = math.pi, 2 * math.pi
# what a face is: the material reads this from the alpha of the vertex colour, in tenths
KIND = dict(wall=1.0, paint=.9, metal=.8, dark=.7, cloth=.6, sign=.5, glass=.4, lamp=.3, leaf=.2, goods=.1, water=.04)
PAINT = dict(ivory='#E6DEC6', red='#B7573F', blue='#6F90A6', green='#7F875A', bronze='#93804E', gray='#A1978A', charcoal='#4D4741', stone='#D6AC62', teal='#5FA59B',
             wall='#F4EFE4', wall2='#D9D0BF', wall3='#BFB4A2', trim='#E9DDBE', dark='#2E2A2B', wood='#8A6240', wood2='#A97C4E', rust='#8E4E2C', soot='#5C4A40', leaf='#6F8A4C',
             leaf2='#8FA35A', trunk='#8B7048', clay='#C07A4C', clay2='#A65F3A', glass='#3E5560', lamp='#FFE2A0', water='#5C9AA0', cloth='#E8E2D4', cloth2='#C9BFAE', rose='#C98A78',
             ochre='#C9963F', cream='#EFE3C2', indigo='#4A5378', sand='#E6CF93', fruit='#D9813A', melon='#8FA04A', plum='#7A4A5E', paper='#EADFC0', steel='#8E8B84')
DEF = dict(metal='metal bronze steel rust charcoal gray'.split(), dark=['dark'], leaf='leaf leaf2'.split(), lamp=['lamp'], wall='wall wall2 wall3'.split(), cloth='cloth cloth2'.split(), water=['water'])
KINDOF = {p: k for k, ps in DEF.items() for p in ps}


def V(*a):
    return np.array(a, float)


def rot(yaw=0., pitch=0., roll=0.):
    y, p, r = np.radians([yaw, pitch, roll])
    cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), np.cos(r), np.sin(r)
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])


def frame(axis):
    a = np.asarray(axis, float)
    a = a / (np.linalg.norm(a) + 1e-12)
    ref = V(0, 0, 1) if abs(a[2]) < .9 else V(1, 0, 0)
    u = np.cross(ref, a)
    u /= np.linalg.norm(u)
    return u, np.cross(a, u), a


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


class Kit:
    def __init__(self, seed=1):
        self.v, self.f, self.c, self.uv, self.wid, self.wsz, self.big = [], [], [], [], [], [], []
        self.mass = False                   # what is drawn now is a wall that windows sit in
        self.fit = []                       # windows and doors: where they are, to be set on their wall at the end
        self.strict = True                  # leave out openings that something thick stands before
        self.n = 0
        self.xf = [(np.eye(3), np.zeros(3))]
        self.col = []                       # convex blocks: arrays of points
        self.r = np.random.default_rng(seed)
        self.k = 0
        self.sz = 0                         # how large the window in hand is: the rooms behind the glass are built from it

    # ---- placing
    def push(self, t=(0, 0, 0), yaw=0., pitch=0., roll=0., R=None):
        R0, t0 = self.xf[-1]
        self.xf.append((R0 @ (rot(yaw, pitch, roll) if R is None else R), R0 @ np.asarray(t, float) + t0))
        return self

    def pop(self):
        self.xf.pop()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.pop()

    def add(self, P, F, paint, kind=None, uv=None):
        """uv: one (u, v) a corner for every face, or nothing"""
        R, t = self.xf[-1]
        P = np.asarray(P, float) @ R.T + t
        self.v.append(P)
        rgb = hexrgb(PAINT.get(paint, paint))
        a = KIND[kind or KINDOF.get(paint, 'paint')]
        for i, f in enumerate(F):
            self.f.append(tuple(int(q) + self.n for q in f))
            self.c.append(rgb + (a,))
            self.uv.append(uv[i] if uv is not None else None)
            self.wid.append(self.k)
            self.wsz.append(self.sz if kind == 'glass' else 0)
            self.big.append(self.mass)
        self.n += len(P)

    def size(self, w=0, h=0):
        """the glass drawn next is so large: width in steps of 20 cm, height in steps of 25 cm, in one number"""
        self.sz = min(max(int(round(w / .2)), 1), 31) + 32 * min(max(int(round(h / .25)), 1), 31) if w else 0

    def hull_free(self, P, paint, kind='wall'):
        """the solid that is stretched over some points"""
        P = np.asarray(P, float)
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in P]
        r = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges)
        bm.verts.index_update()
        bm.verts.ensure_lookup_table()
        self.add([v.co[:] for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], paint, kind)
        bm.free()

    # ---- solids
    def box(self, c, s, paint, kind=None, R=None, solid=False):
        x, y, z = [q / 2 for q in s]
        P = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
        if R is not None:
            P = P @ R.T
        P = P + np.asarray(c, float)
        was, self.mass = self.mass, self.mass or solid
        self.add(P, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], paint, kind)
        self.mass = was
        if solid:
            self.hull(P)

    def hull(self, P):
        R, t = self.xf[-1]
        self.col.append(np.asarray(P, float) @ R.T + t)

    def block(self, c, s, yaw=0.):
        """collision only"""
        x, y, z = [q / 2 for q in s]
        P = np.array([[a * x, b * y, d * z] for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]) @ rot(yaw).T + np.asarray(c, float)
        self.hull(P)

    def drum(self, o, r, z0, z1, n=10, r1=None):
        """collision only: an upright cylinder"""
        r1 = r if r1 is None else r1
        self.hull([(o[0] + q * math.cos(TAU * i / n), o[1] + q * math.sin(TAU * i / n), z) for z, q in ((z0, r), (z1, r1)) for i in range(n)])

    def prism(self, poly, z0, z1, paint, bevel=0., kind=None, solid=True, top=None, foot=0.):
        """an upright block over a polygon that turns left; bevel rounds the upper edge, foot lets the wall batter outwards at the ground"""
        poly = np.asarray(poly, float)
        n = len(poly)
        d = np.roll(poly, -1, 0) - poly
        nn = np.stack([d[:, 1], -d[:, 0]], 1)
        nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9
        m = nn + np.roll(nn, 1, 0)
        m /= np.maximum((m * nn).sum(1), .3)[:, None]
        rows = [(z0, foot)] + ([(z0 + (z1 - z0) * .35, foot * .35)] if foot else [])
        rows += [(z1 - bevel, 0)] + ([(z1 - bevel * .3, -bevel * .35), (z1, -bevel)] if bevel else [])
        P = np.concatenate([np.column_stack([poly + m * o, np.full(n, z)]) for z, o in rows])
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rows) - 1) for i in range(n)]
        was, self.mass = self.mass, True
        self.add(P, F, paint, kind)
        self.add(P[-n:], [tuple(range(n))], top or paint, kind if top is None else None)
        if z0 > .6 and self.xf[-1][1][2] + z0 > .6:                              # seen from the street below
            self.add(P[:n], [tuple(range(n - 1, -1, -1))], paint, kind)
        self.mass = was
        if solid:
            q = P[:n].copy(), P[-2 * n:-n].copy() if bevel else P[-n:].copy()
            q[1][:, 2] = z1
            self.hull(np.concatenate(q))

    def rbox(self, c, s, r, z0, z1, paint, bevel=0., seg=4, **k):
        """a block with rounded corners: c (x, y), s (x, y)"""
        x, y = s[0] / 2, s[1] / 2
        r = min(r, x * .999, y * .999)
        P = []
        for (sx, sy, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
            for i in range(seg + 1):
                a = math.radians(a0 + 90 * i / seg)
                P.append((c[0] + sx * (x - r) + r * math.cos(a), c[1] + sy * (y - r) + r * math.sin(a)))
        self.prism(P, z0, z1, paint, bevel, **k)

    def lathe(self, prof, paint, o=(0, 0, 0), n=20, axis=(0, 0, 1), kind=None, cap=True, arc=None, squash=1.):
        u, v, a = frame(axis) if tuple(axis) != (0, 0, 1) else (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
        o = np.asarray(o, float)
        full = arc is None
        th = np.linspace(0, TAU, n, endpoint=False) if full else np.radians(np.linspace(arc[0], arc[1], n))
        m = len(prof)
        P = np.array([o + a * z + (u * math.cos(t) + v * math.sin(t) * squash) * max(r, 1e-3) for r, z in prof for t in th])
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n if full else n - 1)]
        if cap and full:
            if prof[0][0] > .02:
                F.append(tuple(range(n - 1, -1, -1)))
            if prof[-1][0] > .02:
                F.append(tuple((m - 1) * n + i for i in range(n)))
        was, self.mass = self.mass, self.mass or kind == 'wall'
        self.add(P, F, paint, kind)
        self.mass = was

    def cyl(self, a, b, r, paint, r1=None, n=8, kind=None, solid=False, cap=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        self.lathe([(r, 0), (r if r1 is None else r1, L)], paint, a, n, (b - a) / L, kind, cap)
        if solid:
            u, v, _ = frame(b - a)
            self.hull([p + (u * math.cos(TAU * i / 6) + v * math.sin(TAU * i / 6)) * q for p, q in ((a, r), (b, r if r1 is None else r1)) for i in range(6)])

    def tube(self, pts, r, paint, n=8, kind=None, joint=True):
        pts = [np.asarray(p, float) for p in pts]
        for i in range(len(pts) - 1):
            self.cyl(pts[i], pts[i + 1], r, paint, n=n, kind=kind)
            if i and joint:
                self.ball(pts[i], r * 1.04, paint, n, 5, kind)

    def flange(self, p, axis, r, paint='bronze', n=10):
        self.lathe([(r, -r * .22), (r, r * .22)], paint, p, n, axis)

    def ball(self, c, r, paint, n=12, m=8, kind=None, sz=1.):
        self.lathe([(math.cos(q) * r, math.sin(q) * r * sz) for q in np.linspace(-PI / 2, PI / 2, m + 1)], paint, c, n, kind=kind, cap=False)

    def ring(self, c, R, r, paint, axis=(0, 0, 1), n=24, m=6, kind=None, arc=None):
        u, v, a = frame(axis) if tuple(axis) != (0, 0, 1) else (V(1, 0, 0), V(0, 1, 0), V(0, 0, 1))
        c = np.asarray(c, float)
        full = arc is None
        th = np.linspace(0, TAU, n, endpoint=False) if full else np.radians(np.linspace(arc[0], arc[1], n))
        P = np.array([c + (u * math.cos(t) + v * math.sin(t)) * (R + r * math.cos(s)) + a * r * math.sin(s) for t in th for s in np.linspace(0, TAU, m, endpoint=False)])
        F = [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n if full else n - 1) for j in range(m)]
        if not full:
            F += [tuple(range(m - 1, -1, -1)), tuple((n - 1) * m + j for j in range(m))]
        self.add(P, F, paint, kind)

    def vault(self, x0, x1, y0, y1, z, h, paint, n=9, kind=None, t=.35, ends=None, solid=True):
        """half a barrel lying along Y between y0 and y1, rising h above z"""
        th = np.linspace(0, PI, n + 1)
        cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
        out = np.array([(cx - rx * math.cos(a), z + h * math.sin(a)) for a in th])
        inn = np.array([(cx - (rx - t) * math.cos(a), z + (h - t) * math.sin(a)) for a in th])
        q = len(out)
        P = np.array([(a, y, b) for y in (y0, y1) for S in (out, inn) for a, b in S])
        F = []
        for i in range(n):
            F += [(i, i + 1, 2 * q + i + 1, 2 * q + i)[::-1], (q + i, q + i + 1, 3 * q + i + 1, 3 * q + i), (i, i + 1, q + i + 1, q + i), (2 * q + i, 2 * q + i + 1, 3 * q + i + 1, 3 * q + i)[::-1]]
        F += [(0, q, 3 * q, 2 * q), (n, 2 * q + n, 3 * q + n, q + n)]
        was, self.mass = self.mass, True
        self.add(P, F, paint, kind)
        if ends:
            for y in (y0 + .25, y1 - .25):
                E = np.array([(a, y, b) for a, b in inn])
                self.add(np.concatenate([E, E + [0, .2 if y > (y0 + y1) / 2 else -.2, 0]]), [tuple(range(q)) if y < (y0 + y1) / 2 else tuple(range(q))[::-1], tuple(q + i for i in range(q))[::-1 if y < (y0 + y1) / 2 else 1]] + [(i, (i + 1) % q, q + (i + 1) % q, q + i) for i in range(q)], ends)
        if solid:
            self.hull([(a, y, b) for y in (y0, y1) for a, b in out[::2]])
        self.mass = was

    def sheet(self, A, B, paint, n=6, sag=0., kind='cloth', t=.05, wave=0.):
        """cloth between two edges, each a pair of points; stripes come from the material"""
        (a0, a1), (b0, b1) = [[np.asarray(p, float) for p in e] for e in (A, B)]
        P, UV = [], []
        for i in range(n + 1):
            u = i / n
            p, q = a0 + (b0 - a0) * u, a1 + (b1 - a1) * u
            for j in range(n + 1):
                w = j / n
                P.append(p + (q - p) * w - V(0, 0, sag * 4 * u * (1 - u) + wave * abs(math.sin(w * PI * 4)) * u))
                UV.append((w, u))
        m = n + 1
        F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n) for j in range(n)]
        uv = [[UV[q] for q in f] for f in F]
        P = np.array(P)
        e = np.cross(P[n] - P[0], P[-1] - P[0])                              # one side of the cloth, and the other
        e = e / (np.linalg.norm(e) + 1e-9)
        k = P[F[0][1]] - P[F[0][0]], P[F[0][2]] - P[F[0][0]]
        s = 1 if np.dot(np.cross(*k), e) > 0 else -1
        self.add(P + e * t / 2 * s, F, paint, kind, uv)
        self.add(P - e * t / 2 * s, [f[::-1] for f in F], paint, kind, [q[::-1] for q in uv])

    def quad(self, c, w, h, paint, kind, cell=None, back=False, t=.0):
        """a flat picture in the wall frame: x along the wall, outward along -y. cell: which picture of the sign sheet (column, row, columns wide, rows high)"""
        x, y, z = c
        P = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
        if cell is None:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        else:
            a, b, cw, ch = cell
            e = .012
            u0, u1, v0, v1 = (a + e) / 8, (a + cw - e) / 8, 1 - (b + ch - e) / 8, 1 - (b + e) / 8
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        self.k += 1
        if kind == 'glass':
            self.size(w, h)
        self.add(P, [(0, 1, 2, 3)], paint, kind, [uv])
        if back:
            Q = np.array(P) + [0, t, 0]
            self.add(Q[[1, 0, 3, 2]], [(0, 1, 2, 3)], paint, kind, [uv])
        self.size()

    # ---- parts of a front: the frame stands on the wall, x to the right as seen from the street... outward is -y
    def fitted(self, x, z, w, h, door=False):
        """what is drawn inside belongs to one opening: it is moved out or in until it sits on its wall, and left out where there is none to sit on"""
        kit = self

        class In:
            def __enter__(s):
                s.a = len(kit.v), len(kit.f)

            def __exit__(s, *_):
                R, t = kit.xf[-1]
                kit.fit.append(dict(v=(s.a[0], len(kit.v)), f=(s.a[1], len(kit.f)), R=R.copy(), t=t.copy(), x=x, z=z, w=w, h=h, door=door))
        return In()

    def settle(self):
        """windows sit on their walls: nothing buried in the plaster, nothing standing off it"""
        from mathutils.bvhtree import BVHTree
        P = np.concatenate(self.v)
        F = [f for f, b in zip(self.f, self.big) if b]
        self.moved, self.gone = 0, []
        if not F or not self.fit:
            return
        T = BVHTree.FromPolygons(P.tolist(), F)
        drop = set()
        for q in self.fit:
            n = q['R'] @ V(0, -1, 0)
            D = []
            for a, b in ((0, 0), (-.42, -.42), (.42, -.42), (-.42, .42), (.42, .42)):
                p = q['R'] @ V(q['x'] + a * q['w'], 0, q['z'] + b * q['h']) + q['t']
                hit, nn, _, dist = T.ray_cast((p + n * 1.1).tolist(), (-n).tolist(), 2.0)
                D.append(None if hit is None or float(np.dot(nn, n)) < .05 else 1.1 - dist)
            more, corner = [], False
            if D[0] is None or sum(d is None for d in D) > 1:                    # inside another part of the house, or over a corner
                drop.update(range(*q['f']))
                self.gone.append([round(float(c), 1) for c in q['R'] @ V(q['x'], 0, q['z']) + q['t']])
                continue
            for a, b in ((0, .49), (-.47, 0), (.47, 0), (0, -.25)) if q['door'] else ((0, -.49), (0, .49), (-.47, 0), (.47, 0), (-.47, -.49), (.47, -.49), (0, -.25)):     # a round wall is furthest out along its ridge, and one that swells at the foot at the lower edge
                p = q['R'] @ V(q['x'] + a * q['w'], 0, q['z'] + b * q['h']) + q['t']
                hit, nn, _, dist = T.ray_cast((p + n * 1.1).tolist(), (-n).tolist(), 2.0)
                more.append(1.1 - dist if hit is not None and float(np.dot(nn, n)) > .3 and abs(1.1 - dist - D[0]) < .35 else D[0])
                corner = corner or (self.strict and not q['door'] and hit is not None and .35 <= 1.1 - dist - D[0])
            e = max([d for d in D if d is not None] + more)
            if corner or max(D[0] - d for d in D if d is not None) > .30:                  # half of it would hang in the air
                drop.update(range(*q['f']))
                self.gone.append([round(float(c), 1) for c in q['R'] @ V(q['x'], 0, q['z']) + q['t']])
                continue
            if abs(e) > .015:
                self.moved += 1
                for i in range(*q['v']):
                    self.v[i] = self.v[i] + n * e
        if drop:
            keep = [i for i in range(len(self.f)) if i not in drop]
            for nm in ('f', 'c', 'uv', 'wid', 'wsz', 'big'):
                L = getattr(self, nm)
                setattr(self, nm, [L[i] for i in keep])

    def window(self, x, z, w=1.1, h=1.5, style=0, trim='trim'):
        with self.fitted(x, z, w, h):
            self._window(x, z, w, h, style, trim)

    def _window(self, x, z, w, h, style, trim):
        t = .16
        if style == 1:                                                          # round, ringed like a ship's
            r = min(w, h) / 2
            self.lathe([(r * 1.32, -.3), (r * 1.32, .16), (r * 1.02, .24), (r * 1.0, .06)], trim, (x, 0, z), 14, (0, -1, 0), cap=False)
            P = [(x + math.cos(a) * r, -.07, z + math.sin(a) * r) for a in np.linspace(0, TAU, 14, endpoint=False)]
            self.k += 1
            self.size(2 * r, 2 * r)
            self.add(P, [tuple(range(14))], 'glass', 'glass', [[(.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)]])
            self.size()
            return
        self.quad((x, -.06, z), w, h, 'glass', 'glass')
        for s in (-1, 1):
            self.box((x + s * (w / 2 + t / 2), .04, z), (t, .52, h + .02), trim)
        if style == 2:                                                          # arched head
            self.ring((x, -.10, z + h / 2 - .02), w / 2 + t / 2, .11, trim, (0, 1, 0), 9, 4, arc=(0, 180) if frame((0, 1, 0))[0][2] == 0 else (0, 360))
        self.box((x, .015, z + h / 2 + t / 2), (w + 2 * t, .57, t), trim)
        self.box((x, -.055, z - h / 2 - t / 2), (w + 3.4 * t, .71, t), trim)
        if style == 3:                                                          # a hood against the sun
            self.box((x, -.36, z + h / 2 + .32), (w + .6, 1.10, .10), 'wall2', R=rot(0, 0, 20))
        if style == 4:                                                          # shutters
            for s in (-1, 1):
                self.box((x + s * (w * .75 + t), -.12, z), (w * .46, .09, h), 'teal', R=rot(s * 14))
        if w > 1.3:
            self.box((x, -.09, z), (.07, .08, h), trim)

    def door(self, x, w=1.5, h=2.5, style=0, paint='teal', trim='trim', step=True, crown=None):
        with self.fitted(x, h / 2, w, h, True):
            self._door(x, w, h, style, paint, trim, step, crown)

    def half_moon(self, x, z, r, high, y0, y1, paint, kind=None, n=13):
        """a slab whose outline is half an ellipse standing on its flat side, from depth y0 (outside) to y1"""
        a = np.linspace(0, PI, n)
        O = [(x + math.cos(t) * r, z + math.sin(t) * high) for t in a]
        P = [(px, y, pz) for y in (y0, y1) for px, pz in O]
        F = [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        self.add(P, F, paint, kind)

    def _door(self, x, w, h, style, paint, trim, step, crown=None):
        self.box((x, -.05, h / 2), (w, .14, h), paint)
        for s in (-1, 1):
            self.box((x + s * (w / 2 + .14), -.03, h / 2), (.28, .66, h), trim)
        self.box((x, -.09, h + .16), (w + .9, .82, .32), trim)
        self.box((x, -.13, h * .72), (w * .56, .04, h * .22), 'dark')
        self.cyl((x + w * .34, -.12, h * .45), (x + w * .34, -.26, h * .45), .05, 'bronze', n=6)
        for z in (h * .16, h * .34):
            self.box((x, -.13, z), (w * .8, .05, .10), 'bronze')
        self.box((x, -.14, .05), (w, .14, .14), 'bronze')                       # a kick plate; the foot of a wall that swells outwards never shows through the door
        if style == 1:
            r = w * .5 + .30                                                    # a half moon stands on the lintel, with a lit fan in it; it never hangs into the doorway
            c = r * .92 if crown is None else crown
            self.half_moon(x, h + .30, r, c, -.34, .30, trim)
            self.half_moon(x, h + .30, r * .80, c * .78, -.42, 0, trim)
            self.half_moon(x, h + .33, r * .60, c * .56, -.45, 0, 'lamp')
            self.box((x, -.45, h + .33 + c * .28), (.06, .06, c * .56), trim)
        if step:
            self.box((x, -.62, -.12), (w + 1.1, 1.0, .44), 'wall3', solid=False)

    def shop(self, x, w=5., h=3., d=3., goods=0, cell=(0, 0, 4, 1), awn=True, lamp=True, top=None):
        """an open shop front: a real room d deep with shelves and wares, a counter, an awning and a painted board. The wall must be left open for it.
        top: how high the wall begins that stands over it; everything between the ceiling and there is closed"""
        if top:
            self.box((x, d / 2 - .12, (h + top) / 2 + .06), (w + .5, d + .30, top - h + .10), 'wall')
        self.box((x, d - .1, h / 2), (w, .2, h), 'wall3')
        for s in (-1, 1):
            self.box((x + s * (w / 2 + .0), d / 2, h / 2), (.24, d, h), 'wall3')
        self.box((x, d / 2, .06), (w, d, .12), 'wood')
        self.box((x, d / 2, h), (w, d, .14), 'soot')
        for z in (.95, 1.65, 2.3):                                              # shelves
            self.box((x, d - .45, z), (w - .5, .5, .07), 'wood2')
            n = int(w / .5)
            for i in range(n):
                if self.r.random() < .82:
                    q = x - w / 2 + .5 + (w - 1.) * (i + .5) / n
                    p = [('clay', 'clay2', 'cream', 'teal'), ('red', 'ochre', 'indigo', 'rose'), ('fruit', 'melon', 'plum', 'cream'), ('steel', 'bronze', 'charcoal', 'red')][goods][self.r.integers(4)]
                    s = self.r.uniform(.14, .21)
                    if goods in (0, 2):
                        self.lathe([(s * .6, 0), (s, s * .8), (s * .8, s * 1.6), (s * .4, s * 1.9), (s * .5, s * 2.2)], p, (q, d - .45, z + .03), 8, kind='goods')
                    else:
                        self.box((q, d - .45, z + .04 + s), (s * 1.7, .32, s * 2), p, 'goods')
        self.box((x - w * .16, .55, .55), (w * .56, .62, 1.0), 'wood')          # counter
        self.box((x - w * .16, .55, 1.09), (w * .60, .80, .09), 'trim')
        self.wares(x - w * .42, x + w * .10, .55, 1.135, goods)
        if lamp:
            for s in (-.25, .25):
                self.cyl((x + s * w, d * .5, h), (x + s * w, d * .5, h - .45), .02, 'charcoal', n=4)
                self.pod((x + s * w, d * .5, h - .75), .16)
        if awn:
            self.awning(x, h + .15, w + .5, 1.7)
        if cell:
            self.board((x, -.18, h + .85), w * .92, .9, cell)

    def wares(self, x0, x1, y, z, goods):
        """what lies out on a counter: bowls of fruit, rolls of cloth, jars, or machine parts, and a pair of scales"""
        r, q = self.r, x0
        P = [('clay', 'clay2', 'cream', 'teal'), ('red', 'ochre', 'indigo', 'rose'), ('fruit', 'melon', 'plum', 'red'), ('steel', 'bronze', 'charcoal', 'rust')][goods % 4]
        i = int(r.integers(4))
        while q < x1 - .3:
            p = P[i % 4]
            if i % 5 == 3:                                                  # the scales
                c = (q + .25, y, z)
                self.cyl(c, (c[0], y, z + .46), .02, 'bronze', n=6), self.lathe([(.11, 0), (.09, .03)], 'charcoal', c, 10), self.cyl((c[0] - .2, y, z + .44), (c[0] + .2, y, z + .44), .014, 'bronze', n=5)
                for s in (-1, 1):
                    self.lathe([(.02, 0), (.10, .035), (.105, .04)], 'bronze', (c[0] + s * .2, y, z + .2 + s * .03), 10), self.cyl((c[0] + s * .2, y, z + .23), (c[0] + s * .2, y, z + .44), .006, 'charcoal', n=3)
                q += .62
            elif goods % 4 == 0:
                s = r.uniform(.10, .15)
                self.lathe([(s * .55, 0), (s, s * .9), (s * .85, s * 1.7), (s * .35, s * 2.1), (s * .5, s * 2.5)], p, (q + s, y + r.uniform(-.12, .12), z), 10, kind='goods')
                q += s * 2 + .08
            elif goods % 4 == 1:                                            # rolls of cloth, piled
                for a, b in ((0, 0), (.17, 0), (.085, .145)):
                    self.cyl((q + .1 + a, y - .28, z + .08 + b), (q + .1 + a, y + .28, z + .08 + b), .08, P[int(r.integers(4))], n=9, kind='goods')
                q += .48
            elif goods % 4 == 2:                                            # a basket, heaped
                self.lathe([(.13, 0), (.20, .13), (.215, .13)], 'wood2', (q + .2, y, z), 12, cap=False)
                for a in range(8):
                    t = TAU * a / 7
                    k = .0 if a == 7 else .115
                    self.ball((q + .2 + math.cos(t) * k, y + math.sin(t) * k, z + (.21 if a == 7 else .135)), .068, p if a % 3 else P[(i + 1) % 4], 7, 5, 'goods')
                q += .5
            else:
                s = r.uniform(.10, .14)
                self.lathe([(s, 0), (s, s * .5), (s * .5, s * .55), (s * .5, s * 1.3), (s * .8, s * 1.35), (s * .8, s * 1.7), (s * .2, s * 1.75)], p, (q + s, y + r.uniform(-.1, .1), z), 10, kind='goods')
                q += s * 2 + .1
            i += 1

    def awning(self, x, z, w, d=1.6, drop=.75):
        self.sheet([(x - w / 2, 0, z), (x + w / 2, 0, z)], [(x - w / 2, -d, z - drop), (x + w / 2, -d, z - drop)], 'cloth', 6, .10)
        self.sheet([(x - w / 2, -d, z - drop), (x + w / 2, -d, z - drop)], [(x - w / 2, -d - .03, z - drop - .30), (x + w / 2, -d - .03, z - drop - .30)], 'cloth', 4, 0, wave=.10)
        for s in (-1, 1):
            self.cyl((x + s * w * .48, 0, z - drop * .95), (x + s * w * .48, -d, z - drop - .02), .035, 'charcoal', n=5)

    def board(self, c, w, h, cell, back=False):
        """a painted sign on the wall"""
        x, y, z = c
        self.box((x, y + .02, z), (w + .16, .10, h + .16), 'charcoal')
        self.quad((x, y - .045, z), w, h, 'paper', 'sign', cell)

    def blade(self, x, z, w, h, cell, out=.35):
        """a sign that stands out from the wall and is read along the street"""
        with self.push((x, -out - w / 2, z), 90):
            self.box((0, 0, 0), (w + .14, .16, h + .14), 'charcoal')
            self.quad((0, -.09, 0), w, h, 'paper', 'sign', cell)
        with self.push((x, -out - w / 2, z), -90):
            self.quad((0, -.09, 0), w, h, 'paper', 'sign', cell)
        for q in (-.35, .35):
            self.cyl((x, 0, z + q * h), (x, -out - .05, z + q * h), .04, 'charcoal', n=5)

    def pod(self, c, r, hang=False):
        """the city's lantern: the same long drop that hangs from its towers, with a lit belt"""
        self.lathe([(r * .10, -r * 1.7), (r * .8, -r * .7)], 'ivory', c, 8, cap=False)
        self.lathe([(r * .8, -r * .7), (r, r * .25)], 'lamp', c, 8, cap=False)
        self.lathe([(r * 1.08, r * .25), (r * .95, r * .5), (r * .35, r * 1.3), (r * .05, r * 2.1)], 'teal', c, 8)

    def balcony(self, x, z, w=2.6, d=1.2, style=0):
        self.box((x, -d / 2, z - .10), (w, d, .20), 'wall2', solid=False)
        for s in (-1, 1):
            self.cyl((x + s * w * .36, 0, z - .8), (x + s * w * .36, -d * .8, z - .16), .07, 'bronze', n=5)
        if style == 0:
            for i in range(int(w / .42) + 1):
                q = x - w / 2 + .06 + (w - .12) * i / int(w / .42)
                self.cyl((q, -d + .06, z), (q, -d + .06, z + .95), .025, 'charcoal', n=4)
            self.box((x, -d + .06, z + .98), (w, .09, .07), 'bronze')
            for s in (-1, 1):
                self.box((x + s * (w / 2 - .04), -d / 2, z + .98), (.07, d, .07), 'bronze')
                self.box((x + s * (w / 2 - .04), -d / 2, z + .5), (.05, d, .05), 'bronze')
        else:
            self.box((x, -d + .07, z + .45), (w, .14, .95), 'wall')
            for s in (-1, 1):
                self.box((x + s * (w / 2 - .07), -d / 2, z + .45), (.14, d, .95), 'wall')

    def vent(self, x, z, s=.7):
        """an air unit bolted to the wall, with its drain"""
        self.box((x, -.28, z), (s * 1.4, .56, s), 'gray')
        self.lathe([(s * .40, 0), (s * .40, .06), (s * .34, .08)], 'charcoal', (x - s * .2, -.56, z), 12, (0, -1, 0))
        self.lathe([(s * .10, 0), (s * .10, .12)], 'red', (x - s * .2, -.56, z), 6, (0, -1, 0))
        for i in range(3):
            self.box((x + s * .45, -.57, z - s * .25 + i * s * .25), (s * .34, .03, .06), 'charcoal')
        self.tube([(x + s * .5, -.2, z - s * .5), (x + s * .5, -.14, z - s * .5 - 1.4)], .035, 'bronze', 5, joint=False)

    def pipe(self, pts, r=.12, paint='bronze', every=2.4):
        self.tube(pts, r, paint, 8)
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = np.asarray(a, float), np.asarray(b, float)
            L = np.linalg.norm(b - a)
            for i in range(1, int(L / every) + 1):
                self.flange(a + (b - a) * min(i * every / L, .98), b - a, r * 1.5, 'charcoal' if i % 2 else paint)

    def tank(self, o, r, h, paint='ivory', legs=1.2, band='red'):
        x, y, z = o
        self.lathe([(r * .5, legs - .1), (r, legs + .15), (r, legs + h * .85), (r * .82, legs + h), (r * .2, legs + h * 1.12)], paint, o, 14)
        self.lathe([(r * 1.03, legs + h * .3), (r * 1.03, legs + h * .42)], band, o, 14, cap=False)
        for i in range(4):
            a = TAU * (i + .5) / 4
            self.cyl((x + math.cos(a) * r * .75, y + math.sin(a) * r * .75, z), (x + math.cos(a) * r * .75, y + math.sin(a) * r * .75, z + legs + .3), .07, 'charcoal', n=5)
        self.ring((x, y, z + legs + h * .72), r * 1.02, .05, 'bronze', n=14, m=5)

    def dish(self, o, r, yaw=30, tilt=40, paint='ivory'):
        with self.push(o, yaw):
            self.cyl((0, 0, 0), (0, 0, r * .8), r * .09, 'charcoal', n=6)
            ax = V(0, -math.cos(math.radians(tilt)), math.sin(math.radians(tilt)))
            c = V(0, 0, r * .9)
            self.lathe([(r * q, r * .36 * q * q) for q in (.03 / r, .25, .5, .75, 1.)] + [(r * q, r * .36 * q * q - r * .07) for q in (1.03, .75, .5, .25, .05 / min(r, 1.))], paint, c, 16, ax)
            for i in range(3):
                a = TAU * i / 3
                u, v, _ = frame(ax)
                self.cyl(c + (u * math.cos(a) + v * math.sin(a)) * r * .8 + ax * r * .2, c + ax * r * .75, .03, 'charcoal', n=4)
            self.ball(c + ax * r * .75, r * .10, 'red', 8, 5)

    def mast(self, o, h, arms=3):
        x, y, z = o
        self.cyl(o, (x, y, z + h), .06, 'charcoal', .02, 5)
        for i in range(arms):
            q = z + h * (.5 + .14 * i)
            w = h * (.22 - .05 * i)
            self.cyl((x - w, y, q), (x + w, y, q), .03, 'charcoal', n=4)
        self.ball((x, y, z + h), .09, 'red', 6, 4)

    def lathe_house(self, prof, paint='wall', o=(0, 0, 0), n=24, solid=True):
        was, self.mass = self.mass, True
        self.lathe(prof, paint, o, n)
        self.mass = was
        if solid:
            for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
                if z1 - z0 > .8:
                    self.drum(o, r0, z0, z1, 10, r1)

    def around(self, o, r, z, n, fn, a0=0., skip=()):
        """calls fn(i) in the frame of a wall that curves round o: place windows and doors on a drum"""
        for i in range(n):
            if i in skip:
                continue
            a = a0 + 360. * i / n                            # 0 looks to the street
            with self.push(o, a):
                with self.push((0, -r, z)):
                    fn(i)

    def dome(self, o, r, h, paint='teal', ribs=8, rib='bronze', n=24, finial=True, over=1.):
        x, y, z = o
        prof = [(r * math.cos(t), h * math.sin(t)) for t in np.linspace(0, PI / 2 * .97, 9)]
        self.lathe(prof, paint, o, n, cap=False)
        for i in range(ribs):
            a = TAU * i / ribs
            self.tube([(x + math.cos(a) * r * math.cos(t) * 1.012, y + math.sin(a) * r * math.cos(t) * 1.012, z + h * math.sin(t) * 1.012) for t in np.linspace(0, PI / 2 * .93, 6)], max(.05, r * .022), rib, 5, joint=False)
        self.ring(o, r * 1.02, r * .045, 'trim', n=n, m=6)
        if finial:
            q = max(r * .12, .15)
            self.lathe([(q * 1.3, 0), (q * 1.3, q * .8), (q * .7, q * 1.2), (q, q * 2.2), (q * .3, q * 3.4), (q * .06, q * 6)], 'ivory', (x, y, z + h * .97), 10)
        self.hull([(x + math.cos(TAU * i / 8) * r * q, y + math.sin(TAU * i / 8) * r * q, z + h * w) for q, w in ((1, 0), (.75, .66), (.2, 1)) for i in range(8)])

    def rail(self, pts, h=1.0, closed=False, post=1.6, solid=True):
        pts = [np.asarray(p, float) for p in pts]
        for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])):
            L = np.linalg.norm(b - a)
            n = max(1, int(L / post))
            for i in range(n + 1):
                p = a + (b - a) * i / n
                self.cyl(p, p + [0, 0, h], .045, 'charcoal', n=5)
            for z in (h, h * .55):
                self.cyl(a + [0, 0, z], b + [0, 0, z], .04, 'bronze', n=5)
            if solid:
                m, d = (a + b) / 2, b - a
                self.block(m + [0, 0, h / 2], (L, .12, h), math.degrees(math.atan2(d[1], d[0])))

    def stairs(self, o, yaw, w, rise, run, paint='wall3', side='wall2'):
        """a flight that climbs along +y of its frame; one ramp stands for it in collision so nobody stumbles"""
        with self.push(o, yaw):
            n = max(2, int(round(rise / .19)))
            for i in range(n):
                y0 = run * i / n
                self.box((0, (y0 + run) / 2, rise * (i + .5) / n), (w, run - y0, rise / n - (.006 if i == n - 1 else 0)), paint)
            for s in (-1, 1):
                P = [(s * (w / 2 + q), y, z) for q in (0, .28) for y, z in ((-.2, -.3), (run, -.3), (run, rise + .22), (-.2, .24))]
                F = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
                self.add(P, F if s > 0 else [f[::-1] for f in F], side)
                self.hull(P)
            self.hull([(s * w / 2, y, z) for s in (-1, 1) for y, z in ((-.25, -.3), (-.05, .02), (run, rise), (run, -.3))])

    # ---- out
    def build(self, name, export=True):
        self.settle()
        me = bpy.data.meshes.new(name)
        P = np.concatenate(self.v) * [1, -1, 1]
        me.from_pydata(P.tolist(), [], [tuple(reversed(f)) for f in self.f])
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        uv = me.uv_layers.new(name='UVMap')
        uw = me.uv_layers.new(name='Ids')
        rng = np.random.default_rng(len(self.f))
        ids = {}
        C, U, W = [], [], []
        for f, c, q, w, z in zip(self.f, self.c, self.uv, self.wid, self.wsz):
            t = ids.setdefault(w, float(rng.random()))
            C += [c] * len(f)
            U += list(reversed(q)) if q is not None else [(0, 0)] * len(f)
            W += [(t, float(z))] * len(f)
        ca.data.foreach_set('color_srgb', np.asarray(C, np.float32).ravel())
        uv.data.foreach_set('uv', np.asarray(U, np.float32).ravel())
        uw.data.foreach_set('uv', np.asarray(W, np.float32).ravel())
        m = bpy.data.materials.get('M_DH_City') or bpy.data.materials.new('M_DH_City')
        me.materials.append(m)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        seen = set()
        for f0 in bm.faces:                                         # closed pieces are turned outside out; open sheets keep the side they were drawn on
            if f0.index in seen:
                continue
            isl, st, shut = [], [f0], True
            seen.add(f0.index)
            while st:
                f = st.pop()
                isl.append(f)
                for e in f.edges:
                    shut &= len(e.link_faces) == 2
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            st.append(g)
            if shut:
                bmesh.ops.recalc_face_normals(bm, faces=isl)
        bm.to_mesh(me)
        bm.free()
        me.update()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(38))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob['tris'] = sum(len(f) - 2 for f in self.f)
        obs = [ob]
        for i, pts in enumerate(self.col):
            bm = bmesh.new()
            for p in np.asarray(pts) * [1, -1, 1]:
                bm.verts.new(p)
            r = bmesh.ops.convex_hull(bm, input=bm.verts)
            bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
            cm = bpy.data.meshes.new('UCX_%s_%02d' % (name, i))
            bm.to_mesh(cm)
            bm.free()
            co = bpy.data.objects.new(cm.name, cm)
            bpy.context.scene.collection.objects.link(co)
            co.hide_render = True
            obs.append(co)
        if export:
            os.makedirs(EXP, exist_ok=True)
            bpy.ops.object.select_all(action='DESELECT')
            for o in obs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', bake_space_transform=True,
                                     add_leaf_bones=False, bake_anim=False, use_tspace=False, colors_type='SRGB')
        for o in obs[1:]:
            bpy.data.objects.remove(o)
        lo, hi = P.min(0), P.max(0)
        return ob, dict(moved=self.moved, gone=len(self.gone), tris=int(ob['tris']), col=len(self.col), lo=[round(float(x), 2) for x in lo * [1, 1, 1]], hi=[round(float(x), 2) for x in hi])
