"""mkpaint - paints the texture set of a machine in numpy, like a miniature painter would:
base coat, faded panels, ink in the recesses, chipped edges, grime runs, dust, then hand-painted markings.

Inputs are the maps written by mkbake.py and the same model object that produced the mesh, so every
armour shell can be addressed as (label, u, v) when a marking has to be placed.
"""
import math, os, struct, time, zlib
import numpy as np
from math import pi, sin, cos

F32 = np.float32


# ------------------------------------------------------------------ io
def save_png(path, a, level=4):
    """a: (H,W[,C]) uint8 or uint16, row 0 = bottom (texture convention)"""
    a = np.ascontiguousarray(a[::-1])
    if a.ndim == 2:
        a = a[..., None]
    h, w, c = a.shape
    bits = 16 if a.dtype == np.uint16 else 8
    if bits == 16:
        raw = a.astype('>u2').tobytes()
        b = np.frombuffer(raw, np.uint8).reshape(h, w * c * 2)
        bpp = c * 2
    else:
        b = a.reshape(h, w * c)
        bpp = c
    f = np.empty((h, b.shape[1] + 1), np.uint8)
    f[:, 0] = 1                                             # Sub filter
    f[:, 1:1 + bpp] = b[:, :bpp]
    f[:, 1 + bpp:] = b[:, bpp:] - b[:, :-bpp]
    co = zlib.compressobj(level)
    data = []
    for i in range(0, h, 256):
        data.append(co.compress(f[i:i + 256].tobytes()))
    data.append(co.flush())
    data = b''.join(data)

    def ck(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as fp:
        fp.write(b'\x89PNG\r\n\x1a\n' + ck(b'IHDR', struct.pack('>IIBBBBB', w, h, bits, {1: 0, 2: 4, 3: 2, 4: 6}[c], 0, 0, 0)) + ck(b'IDAT', data) + ck(b'IEND', b''))


def hexs(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F32)


# ------------------------------------------------------------------ noise
_rng = np.random.default_rng(1988)
_T = _rng.uniform(-1, 1, (64, 64, 64)).astype(F32).ravel()


def noise(P, f, seed=0):
    """value noise on points (n,3); f scalar or per-axis frequency"""
    q = P * np.asarray(f, F32) + F32(seed * 7.31 + 100.)
    i = np.floor(q)
    t = (q - i).astype(F32)
    i = i.astype(np.int32) & 63
    t = t * t * (3 - 2 * t)
    x0, y0, z0 = i[:, 0] * 4096, i[:, 1] * 64, i[:, 2]
    x1, y1, z1 = ((i[:, 0] + 1) & 63) * 4096, ((i[:, 1] + 1) & 63) * 64, (i[:, 2] + 1) & 63
    tx, ty, tz = t[:, 0], t[:, 1], t[:, 2]
    a = _T[x0 + y0 + z0] * (1 - tz) + _T[x0 + y0 + z1] * tz
    b = _T[x0 + y1 + z0] * (1 - tz) + _T[x0 + y1 + z1] * tz
    c = _T[x1 + y0 + z0] * (1 - tz) + _T[x1 + y0 + z1] * tz
    d = _T[x1 + y1 + z0] * (1 - tz) + _T[x1 + y1 + z1] * tz
    return (a * (1 - ty) + b * ty) * (1 - tx) + (c * (1 - ty) + d * ty) * tx


def fbm(P, f, o=3, seed=0, gain=.5):
    s, a, n = 0., 1., 0.
    f = np.asarray(f, F32)
    for k in range(o):
        s = s + a * noise(P, f * 2.03 ** k, seed + k * 13)
        n += a
        a *= gain
    return s / n * 1.5


def sst(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hash01(i, k=0):
    i = i.astype(np.uint32)
    x = (i * np.uint32(2654435761) + np.uint32((k * 40503 + 977) & 0xffffffff))
    x ^= x >> np.uint32(15)
    x = x * np.uint32(2246822519)
    x ^= x >> np.uint32(13)
    return (x & np.uint32(0xffff)).astype(F32) / 65535


# ------------------------------------------------------------------ signed distance shapes (metres, y up)
class Sh:
    """a shape: callable (x, y) -> signed distance, with a bounding radius"""

    def __init__(self, f, r):
        self.f, self.r = f, r

    def __call__(self, x, y):
        return self.f(x, y)

    def __or__(self, o):
        return Sh(lambda x, y: np.minimum(self(x, y), o(x, y)), max(self.r, o.r))

    def __and__(self, o):
        return Sh(lambda x, y: np.maximum(self(x, y), o(x, y)), min(self.r, o.r))

    def __sub__(self, o):
        return Sh(lambda x, y: np.maximum(self(x, y), -o(x, y)), self.r)

    def at(self, dx=0, dy=0, rot=0., s=1.):
        c, n = cos(math.radians(rot)), sin(math.radians(rot))

        def f(x, y):
            x, y = (x - dx) / s, (y - dy) / s
            return self(x * c + y * n, -x * n + y * c) * s
        return Sh(f, self.r * s + math.hypot(dx, dy))


def disc(r):
    return Sh(lambda x, y: np.hypot(x, y) - r, r)


def ringS(r, w):
    return Sh(lambda x, y: np.abs(np.hypot(x, y) - r) - w / 2, r + w)


def rect(w, h, rad=0.):
    def f(x, y):
        a, b = np.abs(x) - w / 2 + rad, np.abs(y) - h / 2 + rad
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - rad
    return Sh(f, math.hypot(w, h) / 2)


def tri(w, h):
    """upward triangle, base on y=-h/2"""
    n = v = None

    def f(x, y):
        a = -y - h / 2
        nx, ny = h, w / 2
        l = math.hypot(nx, ny)
        b = (np.abs(x) * nx + (y - h / 2) * ny) / l
        return np.maximum(a, b)
    return Sh(f, math.hypot(w / 2, h / 2) * 1.1)


def stripes(w, h, pitch, slant=45, duty=.5):
    t = math.tan(math.radians(slant))

    def f(x, y):
        q = (x + y * t) / pitch
        d = np.abs(q - np.floor(q) - .5) - duty / 2
        return np.maximum(d * pitch * cos(math.radians(slant)), rect(w, h)(x, y))
    return Sh(f, math.hypot(w, h) / 2)


def union(*s):
    s = list(s)
    return Sh(lambda x, y: np.minimum.reduce([q(x, y) for q in s]), max(q.r for q in s))


# ------------------------------------------------------------------ the writing of this world
def numeral(d, h, w=None, t=None):
    """counting script: a stem with d notches. Five notches close into a bar, so 5-9 stand on a foot"""
    w = w or h * .52
    t = t or h * .13
    parts = [rect(t, h).at(-w / 2 + t / 2, 0)]
    n = d % 5
    if d >= 5:
        parts.append(rect(w, t).at(0, -h / 2 + t / 2))
    top = h / 2 - t / 2
    for i in range(n):
        y = top - i * (h - t) / 5.2
        parts.append(rect(w * (.95 if i % 2 == 0 else .66), t * .92).at(-w / 2 + w * (.475 if i % 2 == 0 else .33), y))
    if d == 0:
        parts.append(ringS(h * .20, t * .9).at(w * .10, h * .12))
    s = union(*parts)
    return Sh(s.f, h * .75)


def number(txt, h, gap=.24):
    w = h * .52
    k = len(txt)
    return union(*[numeral(int(c), h).at((i - (k - 1) / 2) * (w + h * gap), 0) for i, c in enumerate(txt)])


def glyph(seed, h):
    """small stencil letter: strokes on a 3x4 lattice, cut by a stencil bridge"""
    r = np.random.default_rng(seed)
    w, t = h * .58, h * .16
    g = [(-w / 2 + t / 2), 0, (w / 2 - t / 2)]
    v = [(-h / 2 + t / 2), 0, (h / 2 - t / 2)]
    seg = [rect(t, h).at(g[0], 0), rect(t, h / 2).at(g[2], h / 4), rect(t, h / 2).at(g[2], -h / 4), rect(w, t).at(0, v[2]), rect(w, t).at(0, v[0]),
           rect(w, t).at(0, v[1]), rect(t, h * .62).at(0, 0, 32), rect(t, h * .5).at(0, h * .2)]
    n = r.integers(2, 5)
    pick = list(r.choice(len(seg), n, replace=False))
    if not {0, 3, 4} & set(pick):
        pick.append(0)
    s = union(*[seg[i] for i in pick])
    return s - rect(h * .05, h * 1.2).at((r.integers(0, 2) - .5) * w * .45, 0)


def text(seed, n, h, rows=1):
    """a stencilled service line of n glyphs"""
    r = np.random.default_rng(seed + 5)
    out = []
    for j in range(rows):
        k = n if j == 0 else max(2, n - int(r.integers(1, 3)))
        for i in range(k):
            if n > 4 and i == int(r.integers(2, 4)):
                continue
            out.append(glyph(seed * 97 + i + j * 31, h).at((i - (n - 1) / 2) * h * .78, -j * h * 1.45))
    s = union(*out)
    return Sh(s.f, h * .78 * n / 2 + h * 1.5 * rows)


def insignia(R):
    """the Raised Bar: an open toll ring, the bar lifted across it, a lantern hung below"""
    ring = ringS(R * .80, R * .13) - rect(R * .46, R * .7).at(R * .62, R * .62, -45)
    bar = rect(R * 2.02, R * .135).at(R * .10, R * .10, 45)
    notch = union(*[rect(R * .05, R * .30).at(R * (.10 + q), R * (.10 + q), 45) for q in (.28, .42, .56)])
    foot = disc(R * .15).at(-R * .60, -R * .60)
    lamp = tri(R * .34, R * .30).at(R * .12, -R * .22, 180) | rect(R * .34, R * .07).at(R * .12, -R * .03)
    return union(ring, bar - notch, foot, lamp)


def tally(n, h):
    """toll marks: four strokes and a slash"""
    out, x, r = [], 0., np.random.default_rng(n)
    t = h * .11
    for i in range(n):
        if i % 5 == 4:
            out.append(rect(t, h * 1.45).at(x - h * .72, 0, 62))
            x += h * .22
        else:
            out.append(rect(t, h * (1 + r.uniform(-.08, .08))).at(x, r.uniform(-.04, .04) * h, r.uniform(-5, 5)))
            x += h * .30
    s = union(*out)
    return Sh(lambda a, b: s(a + x / 2, b), x / 2 + h)


# ------------------------------------------------------------------ canvas
class Canvas:
    """one atlas. Markings are stamped in chart space, then everything is composited per texel"""

    def __init__(self, src, key, model, layout, size=4096):
        t = time.time()
        self.key, self.size, self.model = key, size, model
        n = np.load(os.path.join(src, f'bk_nrm_{key}.npy'), mmap_mode='r')
        self.mask = (np.abs(n[..., 0].astype(F32)) + np.abs(n[..., 1].astype(F32)) + np.abs(n[..., 2].astype(F32))) > .3
        self.src = src
        ids = np.load(os.path.join(src, f'bk_ids_{key}.npy'), mmap_mode='r')
        self.paint = np.rint(ids[..., 0]).astype(np.uint8)
        self.piece = np.rint(ids[..., 1]).astype(np.int32)
        self.piece[~self.mask] = -1
        self.shared = ids[..., 2] > .5
        self.layout = layout[key]
        H = size
        self.dec = np.zeros((H, H, 3), np.uint8)
        self.deca = np.zeros((H, H), np.uint8)
        self.ink = np.zeros((H, H), np.uint8)
        self.run = np.zeros((H, H), np.uint8)
        self.h = np.zeros((H, H), np.float16)          # metres, positive outward
        self.tags = {}
        self.placed = {}
        self.missed = set()
        for pi_, (o, g, b) in enumerate(model.parts):
            for tg in g.tags:
                if (pi_, tg['chart']) in self.layout[4]:
                    self.tags.setdefault(tg['label'], []).append((o, pi_, tg))
        print(f'CANVAS {key}: {self.mask.mean():.2f} covered, {sum(map(len, self.tags.values()))} shells, {time.time() - t:.0f}s')

    # ---- mapping
    def chart(self, pi_, tg):
        sc, pos, rot, rects, idx = self.layout
        k, lo, hi, un = idx[(pi_, tg['chart'])]
        S = self.size
        ext = np.maximum(hi - lo, 1e-6)
        sx, sy = rects[k] / ext * sc * S
        pad = 4 / 4096 * S
        return dict(lo=lo, sx=sx, sy=sy, ox=pos[k][0] * S + pad, oy=pos[k][1] * S + pad, rot=rot[k], id=pi_ * 64 + tg['chart'] % 64, hi=hi)

    def px(self, c, X, Y):
        a, b = (X - c['lo'][0]) * c['sx'], (Y - c['lo'][1]) * c['sy']
        return (b + c['ox'], a + c['oy']) if c['rot'] else (a + c['ox'], b + c['oy'])

    def xy(self, tg, u, v):
        return float(np.interp(u, tg['U'], tg['X'])), float(np.interp(v, tg['V'], tg['Y']))

    def basis(self, tg, u, v, up=(0, 0, 1)):
        """2x2 matrix: columns are the chart offsets of one metre to the right and one metre up on the surface"""
        s, M = tg['surf'], tg['M']
        e = 4e-3
        U, V = np.array([u]), np.array([v])
        u0, u1, v0, v1 = max(u - e, 0), min(u + e, 1), max(v - e, 0), min(v + e, 1)
        L = M[:3, :3]
        dX = np.interp(u1, tg['U'], tg['X']) - np.interp(u0, tg['U'], tg['X'])
        dY = np.interp(v1, tg['V'], tg['Y']) - np.interp(v0, tg['V'], tg['Y'])
        Pu = L @ (s.P(np.array([u1]), V) - s.P(np.array([u0]), V))[0] / max(dX, 1e-9)
        Pv = L @ (s.P(U, np.array([v1])) - s.P(U, np.array([v0])))[0] / max(dY, 1e-9)
        N = s.N(U, V)[0] @ np.linalg.inv(L)
        N = N / np.linalg.norm(N)
        up = np.asarray(up, float)
        if isinstance(up[0], str):
            up = np.array([0, 0, 1.])
        t = up - N * np.dot(up, N)
        if np.linalg.norm(t) < .12:
            t = -Pu - N * np.dot(-Pu, N)
        t = t / np.linalg.norm(t)
        r = np.cross(t, N)
        G = np.array([[Pu @ Pu, Pu @ Pv], [Pu @ Pv, Pv @ Pv]])
        Gi = np.linalg.inv(G)
        return np.stack([Gi @ [Pu @ r, Pv @ r], Gi @ [Pu @ t, Pv @ t]], 1)

    def region(self, tag, u, v, r, rot=0., up=(0, 0, 1), metric=True):
        """pixels of the shell within r metres of (u,v): returns (rows, cols, x, y) in local metres, y up"""
        o, pi_, tg = tag
        c = self.chart(pi_, tg)
        X0, Y0 = self.xy(tg, u, v)
        B = self.basis(tg, u, v, up) if metric else np.eye(2)
        a = math.radians(rot)
        B = B @ np.array([[cos(a), -sin(a)], [sin(a), cos(a)]])
        cor = np.array([B @ [q * r, w * r] for q in (-1, 1) for w in (-1, 1)])
        xs, ys = zip(*[self.px(c, X0 + d[0], Y0 + d[1]) for d in cor])
        S = self.size
        x0, x1 = max(0, int(min(xs)) - 1), min(S, int(max(xs)) + 2)
        y0, y1 = max(0, int(min(ys)) - 1), min(S, int(max(ys)) + 2)
        if x1 <= x0 or y1 <= y0:
            return None
        m = self.piece[y0:y1, x0:x1] == c['id']
        if not m.any():
            return None
        rr, cc = np.nonzero(m)
        tx, ty = cc + x0 + .5, rr + y0 + .5
        if c['rot']:
            A, Bb = ty - c['oy'], tx - c['ox']
        else:
            A, Bb = tx - c['ox'], ty - c['oy']
        dX, dY = A / c['sx'] + c['lo'][0] - X0, Bb / c['sy'] + c['lo'][1] - Y0
        Bi = np.linalg.inv(B)
        x, y = Bi[0, 0] * dX + Bi[0, 1] * dY, Bi[1, 0] * dX + Bi[1, 1] * dY
        k = (np.abs(x) < r) & (np.abs(y) < r)
        return rr[k] + y0, cc[k] + x0, x[k], y[k], math.sqrt(c['sx'] * c['sy'])

    # ---- marks
    def spot(self, tag, u, v, shape, rot, up, reach=.9, edge=.085):
        """nearest place to (u,v) where the marking clears openings, hatch lines, seams and other markings"""
        o, pi_, tg = tag
        q = np.linspace(-shape.r, shape.r, 72)
        gx, gy = np.meshgrid(q, q)
        ins = shape(gx, gy) < 0
        if not ins.any():
            return u, v, 1.
        bx, by = gx[ins], gy[ins]
        bb = (bx.min(), bx.max(), by.min(), by.max())
        W, H = tg['X'][-1], tg['Y'][-1]
        X0, Y0 = self.xy(tg, u, v)
        solid_, lines = [], []
        for f in tg['feats']:
            a0, a1 = np.interp(f['rect'][:2], tg['U'], tg['X'])
            b0, b1 = np.interp(f['rect'][2:], tg['V'], tg['Y'])
            (lines if f['kind'] in ('hatch', 'groove') else solid_).append((a0, a1, b0, b1))
        su = [float(np.interp(s[0], tg['U'], tg['X'])) for s in tg['su']]
        sv = [float(np.interp(s[0], tg['V'], tg['Y'])) for s in tg['sv']]
        mine = self.placed.setdefault((pi_, tg['chart']), [])
        a = math.radians(rot)
        Rm = np.array([[cos(a), -sin(a)], [sin(a), cos(a)]])
        cand = [(0., 0.)] + [(r * cos(t), r * sin(t)) for r in np.arange(.04, reach, .04) for t in np.arange(0, 2 * pi, pi / max(4, int(r / .04 * 2)))]
        for k in (1., .85, .7):
            lx, ly = np.meshgrid(np.linspace(bb[0] * k, bb[1] * k, 13), np.linspace(bb[2] * k, bb[3] * k, 9))
            L = np.stack([lx.ravel(), ly.ravel()])
            B = None
            for i, (dx, dy) in enumerate(cand):
                x, y = X0 + dx, Y0 + dy
                if not (0 < x < W and 0 < y < H):
                    continue
                if B is None or i % 24 == 0:
                    uu, vv = float(np.interp(x, tg['X'], tg['U'])), float(np.interp(y, tg['Y'], tg['V']))
                    B = self.basis(tg, uu, vv, up) @ Rm
                p = B @ L
                px, py = p[0] + x, p[1] + y
                if px.min() < edge or px.max() > W - edge or py.min() < edge or py.max() > H - edge:
                    continue
                if any(((px > a0 - .05) & (px < a1 + .05) & (py > b0 - .05) & (py < b1 + .05)).any() for a0, a1, b0, b1 in solid_):
                    continue
                bad = False
                for a0, a1, b0, b1 in lines:
                    out = ~((px > a0 - .03) & (px < a1 + .03) & (py > b0 - .03) & (py < b1 + .03))
                    inn = (px > a0 + .06) & (px < a1 - .06) & (py > b0 + .06) & (py < b1 - .06)
                    if not (out.all() or inn.all()):
                        bad = True
                        break
                if bad or any(px.min() < s + .035 and px.max() > s - .035 for s in su) or any(py.min() < s + .035 and py.max() > s - .035 for s in sv):
                    continue
                box = (px.min(), px.max(), py.min(), py.max())
                if any(box[0] < m[1] + .03 and box[1] > m[0] - .03 and box[2] < m[3] + .03 and box[3] > m[2] - .03 for m in mine):
                    continue
                mine.append(box)
                return float(np.interp(x, tg['X'], tg['U'])), float(np.interp(y, tg['Y'], tg['V'])), k
        return None

    def stamp(self, label, u, v, shape, color, alpha=1., rot=0., up=(0, 0, 1), which=None, wobble=.0035, seed=0, obj=None, layer='dec', free=True, edge=.085):
        """hand-painted marking; which selects one instance when several shells share a label"""
        n = 0
        for i, tag in enumerate(self.tags.get(label, [])):
            if which is not None and i != which:
                continue
            if obj is not None and tag[0] != obj:
                continue
            uu, vv, sh_ = u, v, shape
            if free:
                sp = self.spot(tag, u, v, shape, rot, up, edge=edge)
                if sp is None:
                    print('STAMP no room', label, tag[0], u, v)
                    continue
                uu, vv, k_ = sp
                if k_ < 1:
                    sh_ = shape.at(s=k_)
            g = self.region(tag, uu, vv, sh_.r * 1.05 + .01, rot, up)
            if g is None:
                continue
            rr, cc, x, y, ppm = g
            if wobble:
                Q = np.stack([x, y, np.full_like(x, seed * .37)], 1).astype(F32)
                w = noise(Q, 9., seed) * wobble + noise(Q, 34., seed + 3) * wobble * .45
            else:
                w = 0.
            a = np.clip(.5 - (sh_(x, y) + w) * ppm, 0, 1) * alpha
            k = a > .004
            rr, cc, a = rr[k], cc[k], a[k]
            if layer == 'dec':
                old = self.deca[rr, cc].astype(F32) / 255
                na = a + old * (1 - a)
                col = hexs(color) * 255
                o3 = self.dec[rr, cc].astype(F32)
                self.dec[rr, cc] = ((col[None] * a[:, None] + o3 * (old * (1 - a))[:, None]) / np.maximum(na, 1e-4)[:, None]).astype(np.uint8)
                self.deca[rr, cc] = (na * 255).astype(np.uint8)
            else:
                L = getattr(self, layer)
                L[rr, cc] = np.maximum(L[rr, cc], (a * 255).astype(np.uint8))
            n += 1
        if n == 0:
            self.missed.add((label, u, v))

    def band(self, label, axis, pos, width, color, which=None, obj=None, alpha=1., seed=0, lim=(0, 1)):
        """painted stripe running right across a shell at constant u or v (position of its centre, width in metres)"""
        for i, tag in enumerate(self.tags.get(label, [])):
            if (which is not None and i != which) or (obj is not None and tag[0] != obj):
                continue
            o, pi_, tg = tag
            c = self.chart(pi_, tg)
            r0, r1, c0, c1 = self._box(c)
            m = self.piece[r0:r1, c0:c1] == c['id']
            rr, cc = np.nonzero(m)
            rr, cc = rr + r0, cc + c0
            X, Y = self._inv(c, rr, cc)
            q, a0 = (X, np.interp(pos, tg['U'], tg['X'])) if axis == 'u' else (Y, np.interp(pos, tg['V'], tg['Y']))
            s, (l0, l1) = (Y, np.interp(lim, tg['V'], tg['Y'])) if axis == 'u' else (X, np.interp(lim, tg['U'], tg['X']))
            Q = np.stack([X, Y, np.zeros_like(X)], 1).astype(F32)
            d = np.abs(q - a0) - width / 2 + noise(Q, 6., seed) * .004 + noise(Q, 30., seed + 1) * .0015
            d = np.maximum(d, np.maximum(l0 - s, s - l1))
            a = np.clip(.5 - d * math.sqrt(c['sx'] * c['sy']), 0, 1) * alpha
            k = a > .004
            rr, cc, a = rr[k], cc[k], a[k]
            self.dec[rr, cc] = (hexs(color) * 255).astype(np.uint8)
            self.deca[rr, cc] = np.maximum(self.deca[rr, cc], (a * 255).astype(np.uint8))

    def _box(self, c):
        x0, y0 = self.px(c, c['lo'][0], c['lo'][1])
        x1, y1 = self.px(c, c['hi'][0], c['hi'][1])
        S = self.size
        return max(0, int(y0) - 1), min(S, int(y1) + 2), max(0, int(x0) - 1), min(S, int(x1) + 2)

    def _inv(self, c, rr, cc):
        tx, ty = cc + .5, rr + .5
        A, B = (ty - c['oy'], tx - c['ox']) if c['rot'] else (tx - c['ox'], ty - c['oy'])
        return A / c['sx'] + c['lo'][0], B / c['sy'] + c['lo'][1]

    def rivet(self, c, X, Y, r=.0105, h=.0022):
        """flush rivet: ring of ink, domed head"""
        x, y = self.px(c, X, Y)
        k = int(r * c['sx'] * 1.9) + 2
        i, j = int(y), int(x)
        S = self.size
        a, b, p, q = max(0, i - k), min(S, i + k + 1), max(0, j - k), min(S, j + k + 1)
        if b <= a or q <= p:
            return
        m = self.piece[a:b, p:q] == c['id']
        yy, xx = np.mgrid[a:b, p:q] + .5
        d = np.hypot((xx - x) / c['sx'], (yy - y) / c['sy'])
        if c['rot']:
            d = np.hypot((yy - y) / c['sx'], (xx - x) / c['sy'])
        dome = np.clip(1 - (d / r) ** 2, 0, 1) ** .5 * h
        self.h[a:b, p:q] = np.where(m, np.maximum(self.h[a:b, p:q], dome), self.h[a:b, p:q])
        ln = np.clip(1 - np.abs(d - r * 1.12) / (.0042), 0, 1) * 150
        self.ink[a:b, p:q] = np.where(m, np.maximum(self.ink[a:b, p:q], ln.astype(np.uint8)), self.ink[a:b, p:q])

    def detail(self, rivets=True, dashes=1.0, seed=3, skip=(), every=.125):
        """automatic trade detail: rivet rows along seams and hatches, dash marks, grime runs below openings"""
        rng = np.random.default_rng(seed)
        nr = nd = ns = nh = 0
        for label, lst in self.tags.items():
            for tag in lst:
                o, pi_, tg = tag
                if label in skip:
                    continue
                c = self.chart(pi_, tg)
                W, H = tg['X'][-1], tg['Y'][-1]
                if min(W, H) < .30:
                    continue
                rectsF = []
                for f in tg['feats']:
                    a0, a1 = np.interp(f['rect'][:2], tg['U'], tg['X'])
                    b0, b1 = np.interp(f['rect'][2:], tg['V'], tg['Y'])
                    rectsF.append((a0, a1, b0, b1, f['kind'], f))

                def free(x, y, m=.02):
                    return all(not (a - m < x < b + m and p - m < y < q + m) for a, b, p, q, _, _ in rectsF) and .03 < x < W - .03 and .03 < y < H - .03
                seams = [('u', np.interp(s[0], tg['U'], tg['X'])) for s in tg['su']] + [('v', np.interp(s[0], tg['V'], tg['Y'])) for s in tg['sv']]
                big = min(W, H) > .55

                def nearseam(x, y, m):
                    return any(abs((x if ax == 'u' else y) - p) < m for ax, p in seams)
                if rivets:
                    for ax, p in seams:
                        L = H if ax == 'u' else W
                        n = max(2, int(L / every))
                        for side in (-1, 1):
                            for i in range(n):
                                s = (i + .5) * L / n
                                x, y = (p + side * .058, s) if ax == 'u' else (s, p + side * .058)
                                if free(x, y):
                                    self.rivet(c, x, y)
                                    nr += 1
                    if big:
                        for a, b, p, q, kind, f in rectsF:
                            if kind not in ('hatch', 'hole') or min(b - a, q - p) < .16:
                                continue
                            m = .032
                            for (x0, y0, x1, y1) in ((a - m, p, a - m, q), (b + m, p, b + m, q), (a, p - m, b, p - m), (a, q + m, b, q + m)):
                                L = math.hypot(x1 - x0, y1 - y0)
                                n = max(2, int(L / .095))
                                for i in range(n):
                                    t = (i + .5) / n
                                    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                                    if free(x, y, .0):
                                        self.rivet(c, x, y, .0085, .0016)
                                        nr += 1
                # dash marks: the short double strokes that cover hand-drawn machines
                if dashes and big:
                    n = int(W * H * 3.4 * dashes + rng.uniform(0, 1))
                    for _ in range(n):
                        if seams and rng.uniform() < .55:
                            ax, p = seams[rng.integers(len(seams))]
                            s = rng.uniform(.08, .92)
                            off = rng.choice([-1, 1]) * rng.uniform(.10, .17)
                            x, y = (p + off, s * H) if ax == 'u' else (s * W, p + off)
                        else:
                            x, y = rng.uniform(.06, .94) * W, rng.uniform(.06, .94) * H
                        if not free(x, y, .07) or nearseam(x, y, .085):
                            continue
                        u, v = np.interp(x, tg['X'], tg['U']), np.interp(y, tg['Y'], tg['V'])
                        k = int(rng.choice([1, 2, 2, 3, 4]))
                        L = rng.uniform(.045, .13)
                        gap = rng.uniform(.026, .036)
                        ang = rng.choice([0, 90]) if rng.uniform() < .85 else rng.choice([45, -45])
                        sh = union(*[rect(L * rng.uniform(.75, 1.05), .0085).at(rng.uniform(-.006, .006), (i - (k - 1) / 2) * gap) for i in range(k)])
                        g = self.region(tag, u, v, sh.r + .05, ang)
                        if g is None:
                            continue
                        rr, cc, gx, gy, ppm = g
                        a = np.clip(.5 - sh(gx, gy) * ppm, 0, 1) * rng.uniform(.62, .9)
                        self.ink[rr, cc] = np.maximum(self.ink[rr, cc], (a * 255).astype(np.uint8))
                        nd += 1
                # ink hatching: short strokes standing in a row on a rim or a seam, the way a draughtsman turns a form
                if dashes and min(W, H) > .42:
                    for _ in range(int((W + H) * .62 * dashes + rng.uniform(0, 1))):
                        ln = [('u', .075, 1), ('u', W - .075, -1), ('v', .075, 1), ('v', H - .075, -1)]
                        ln += [(ax, p + d * .035, d) for ax, p in seams for d in (-1, 1)] * 2
                        ax, p, d = ln[rng.integers(len(ln))]
                        full = H if ax == 'u' else W
                        run = min(rng.uniform(.16, .62), full * .5)
                        s0 = rng.uniform(.10, max(.11, full - run - .10))
                        stp = rng.uniform(.021, .030)
                        nst = int(run / stp)
                        if nst < 4:
                            continue
                        top = rng.uniform(.045, .125)
                        peak = rng.uniform(.15, .85)
                        sl = rng.uniform(-.25, .25)
                        parts = []
                        for i in range(nst):
                            t = (i + .5) / nst
                            l = top * (1 - .72 * abs(t - peak) / max(peak, 1 - peak)) * rng.uniform(.80, 1.12)
                            s = s0 + i * stp + rng.uniform(-.002, .002)
                            q = p + d * l / 2
                            x, y = (q, s) if ax == 'u' else (s, q)
                            if not free(x, y, .03) or (nearseam(x, y, .004)):
                                continue
                            parts.append((x, y, l))
                        if len(parts) < 4:
                            continue
                        r0, r1, c0, c1 = self._box(c)
                        xs, ys = [q[0] for q in parts], [q[1] for q in parts]
                        ex = top
                        pa, pb = self.px(c, min(xs) - ex, min(ys) - ex), self.px(c, max(xs) + ex, max(ys) + ex)
                        x0, x1 = max(c0, int(min(pa[0], pb[0]))), min(c1, int(max(pa[0], pb[0])) + 1)
                        y0, y1 = max(r0, int(min(pa[1], pb[1]))), min(r1, int(max(pa[1], pb[1])) + 1)
                        if x1 <= x0 or y1 <= y0:
                            continue
                        rr, cc = np.nonzero(self.piece[y0:y1, x0:x1] == c['id'])
                        rr, cc = rr + y0, cc + x0
                        A, Bq = self._inv(c, rr, cc)
                        ds = np.full(len(rr), 1.)
                        for x, y, l in parts:
                            a_, b_ = (A - x, Bq - y) if ax == 'u' else (Bq - y, A - x)
                            b_ = b_ - a_ * sl * d
                            ds = np.minimum(ds, np.maximum(np.abs(a_) - l / 2, np.abs(b_) - .0034))
                        a = np.clip(.5 - ds * math.sqrt(c['sx'] * c['sy']), 0, 1) * rng.uniform(.55, .82)
                        self.ink[rr, cc] = np.maximum(self.ink[rr, cc], (a * 255).astype(np.uint8))
                        nh += 1
                # grime and rust running down from openings
                for a, b, p, q, kind, f in rectsF:
                    if kind not in ('hatch', 'slot', 'hole', 'groove'):
                        continue
                    if f['su'] * f['sv'] < .004:
                        continue
                    L = rng.uniform(.22, .55) * (1.7 if kind in ('hole', 'slot') else 1.)
                    g = self.region(tag, f['u'], f['v'], max(f['su'], f['sv']) / 2 + L)
                    if g is None:
                        continue
                    rr, cc, gx, gy, ppm = g
                    B = self.basis(tg, f['u'], f['v'])
                    # half extents of the opening in local right/up
                    Bi = np.linalg.inv(B)
                    hw = abs(Bi[0, 0]) * (b - a) / 2 + abs(Bi[0, 1]) * (q - p) / 2
                    hh = abs(Bi[1, 0]) * (b - a) / 2 + abs(Bi[1, 1]) * (q - p) / 2
                    d = -gy - hh * .80
                    Q = np.stack([gx * 30, gy * 1.1, np.full_like(gx, pi_ + f['u'] * 9)], 1).astype(F32)
                    s = .5 + .5 * noise(Q, 1., 5) + .35 * noise(Q * [2.7, 1.3, 1], 1., 9)
                    l = L * (.35 + .9 * np.clip(s, 0, 1))
                    m = np.clip(1 - d / l, 0, 1) ** 1.3 * sst(0., .045, d) * sst(hw * 1.02, hw * .80, np.abs(gx)) * np.clip(s * 1.3 - .25, 0, 1)
                    self.run[rr, cc] = np.maximum(self.run[rr, cc], (np.clip(m, 0, 1) * 235).astype(np.uint8))
                    ns += 1
        print(f'DETAIL {self.key}: {nr} rivets, {nd} dash marks, {nh} hatch rows, {ns} runs')

    # ---- compositing
    def composite(self, palette, names, wear=None, chunk=1 << 20, look=None):
        """returns base (uint8 sRGB), rough, metal, ao, height, emissive"""
        t0 = time.time()
        S = self.size
        lk = dict(chip='#5E5A52', primer='#6F4B3A', ink='#2B2521', dust='#A3927A', mud='#6A5A46', grime='#4C4034', rust='#70452E', patina='#64806E')
        lk.update(look or {})
        C = {k: hexs(v) for k, v in lk.items() if k not in ('lift', 'sand', 'chips', 'veil', 'open')}
        names = list(names)
        pal = np.stack([hexs(palette[n][0]) for n in names])
        rgh = np.array([palette[n][1] for n in names], F32)
        met = np.array([palette[n][2] for n in names], F32)
        ID = {n: i for i, n in enumerate(names)}
        isp = np.zeros(len(names), bool)
        isp[[ID[k] for k in ('ivory', 'cream', 'red', 'blue', 'green')]] = True
        base = np.zeros((S, S, 3), np.uint8)
        orm = np.zeros((S, S, 3), np.uint8)
        emi = np.zeros((S, S), np.uint8)
        pos = np.load(os.path.join(self.src, f'bk_pos_{self.key}.npy'), mmap_mode='r')
        nrm = np.load(os.path.join(self.src, f'bk_nrm_{self.key}.npy'), mmap_mode='r')
        occ = np.load(os.path.join(self.src, f'bk_occ_{self.key}.npy'), mmap_mode='r')
        flat = np.nonzero(self.mask.ravel())[0]
        hraw = self.h.reshape(-1)
        # per piece centre and axis for the optics
        lensinfo = {}
        for nm in ('lens', 'amber'):
            if nm not in ID:
                continue
            q = np.nonzero((self.paint == ID[nm]) & self.mask)
            if len(q[0]) == 0:
                continue
            pc = self.piece[q]
            Pq, Nq = pos[q].astype(F32), nrm[q].astype(F32)
            for k in np.unique(pc):
                w = pc == k
                ax = Nq[w].mean(0)
                ax /= max(np.linalg.norm(ax), 1e-6)
                ce = (Pq[w].min(0) + Pq[w].max(0)) / 2
                d = Pq[w] - ce
                r = np.linalg.norm(d - (d @ ax)[:, None] * ax, axis=1)
                lensinfo[int(k)] = (ce, ax, float(r.max()), float(np.ptp(Pq[w][:, 2])))
        for s in range(0, len(flat), chunk):
            ix = flat[s:s + chunk]
            P = pos.reshape(-1, 3)[ix].astype(F32)
            N = nrm.reshape(-1, 3)[ix].astype(F32)
            O = occ.reshape(-1, 3)[ix].astype(F32)
            p = self.paint.ravel()[ix]
            pc = self.piece.ravel()[ix]
            sh = self.shared.ravel()[ix]
            ao = np.where(sh, .88, O[:, 0])
            conv = np.clip(1 - O[:, 1], 0, 1)
            cav = np.where(sh, .95, O[:, 2])
            z, up = P[:, 2] + lk.get('lift', 0.), N[:, 2]
            paint = isp[p]
            col = pal[p].copy()
            R, Mt = rgh[p].copy(), met[p].copy()
            h = np.zeros(len(ix), F32)
            h1, h2, h3 = hash01(pc, 1), hash01(pc, 2), hash01(pc, 3)
            wb = np.zeros(len(ix), F32) if wear is None else wear(P, N).astype(F32)
            # ---------------- tone: every panel mixed separately, broad strokes, sun fade
            t1, t2 = fbm(P, .62, 3, 1), fbm(P, 2.4, 3, 2)
            br = fbm(P, (13., 13., 2.6), 2, 4)
            br2 = fbm(P, (3., 3., 17.), 2, 6)
            val = 1 + (h1 - .5) * .085 + t1 * .055 + t2 * .042 + br * .030 + br2 * .014
            col = col * val[:, None]
            col += (np.stack([t1 * .012 + (h2 - .5) * .020, t2 * .004, -t1 * .016 - (h2 - .5) * .022], 1) * paint[:, None])
            fade = sst(.15, .95, up) * (.65 + .35 * t1)
            lum = col.mean(1, keepdims=True)
            col = np.where(paint[:, None], col + (lum - col) * (fade * .26)[:, None] + (fade * .050)[:, None], col)
            # rubbed-out patches where the old coat is thin
            thin = sst(.30, .62, fbm(P, 1.15, 4, 8) + .18 * br) * paint
            col = col * (1 - .075 * thin[:, None]) + C['dust'] * (.045 * thin)[:, None]
            # painted light: shapes keep their volume even in flat light
            col *= (1 - .13 * sst(.1, .9, -up) + .035 * sst(.2, 1., up))[:, None]
            # ---------------- mechanical metals
            fr, st, cr, bz, dk = (p == ID['frame']), (p == ID['steel']), (p == ID['chrome']), (p == ID['bronze']), (p == ID['dark'])
            metal = fr | st | cr | bz | dk
            g1 = fbm(P, 46., 2, 21)
            if metal.any():
                col = np.where(metal[:, None], col * (1 + .07 * g1 + .05 * t2)[:, None], col)
                e = sst(.16, .62, conv + .10 * g1)
                bright = np.select([fr, st, cr, bz, dk], [.62, .42, .15, .55, .30], 0.)
                col = col + (e * bright)[:, None] * np.where(bz[:, None], hexs('#B79A5E') * .62, hexs('#A7A198') * .52)
                R = np.where(metal, R - .10 * e + .06 * t2, R)
                pat = sst(.10, .55, fbm(P, 3.6, 4, 31) + (1 - cav) * .9 - .12) * bz
                col = col + (C['patina'] * .92 - col) * (pat * .46)[:, None]
                R, Mt = R + pat * .22, Mt * (1 - .62 * pat)
                ru = sst(.34, .78, fbm(P, 4.4, 4, 37) + (1 - cav) * .8 - .02) * (fr * .55 + st * .62 + dk * .30)
                col = col + (C['rust'] - col) * (ru * .55)[:, None]
                R, Mt = R + ru * .22, Mt * (1 - .70 * ru)
                oil = sst(.34, .70, fbm(P, (2.2, 2.2, .8), 3, 43)) * (fr | st | cr)
                col *= (1 - .30 * oil)[:, None]
                R = R - .16 * oil
                h += g1 * np.where(fr, .00050, np.where(bz, .0003, .00012))
            rub = (p == ID['rubber']) | (p == ID['hose']) | (p == ID['hosered'])
            col = np.where(rub[:, None], col * (1 + .10 * g1 + .10 * t2)[:, None] + (sst(.2, 1., up) * .045)[:, None], col)
            inn = p == ID['inner']
            col = np.where(inn[:, None], col * (1 + .08 * t2)[:, None], col)
            # ---------------- markings go on before the wear
            da = self.deca.ravel()[ix].astype(F32) / 255
            if da.any():
                dc = self.dec.reshape(-1, 3)[ix].astype(F32) / 255
                old = np.clip(.97 - .30 * sst(.12, .75, fbm(P, 4.5, 4, 51)) - .10 * br, 0, 1)
                da = da * old
                dc = dc * (1 + t2 * .05 + br * .05)[:, None] * (1 - .10 * sst(.1, .9, -up))[:, None]
                col = col + (dc - col) * da[:, None]
                h += da * .00025
            # ---------------- chipped paint
            w1, w2 = fbm(P, 6.0, 4, 61), fbm(P, 27., 3, 67)
            edge = sst(.10, .58, conv)
            c_edge = edge * (.80 + .55 * w1 + .34 * w2) + wb * .22 * edge
            clus = sst(.22, .62, fbm(P, 1.05, 3, 71) + wb * .30)
            c_sp = (fbm(P, 11., 4, 73) + .25 * w2) * .80 + (clus - 1) * .42 + wb * .10
            cv = np.maximum(c_edge - .74, c_sp - .50)
            cv = np.where(paint, cv + lk.get('chips', 0.), -1)
            prim = sst(.0, .035, cv)
            bare = sst(.060, .105, cv)
            # scratches: thin, long, mostly near the working parts
            sc1 = np.abs(noise(P, (5., 5., 38.), 81) + .12 * w2)
            scr = sst(.020, .006, sc1) * sst(.30, .65, fbm(P, 1.7, 2, 83) + wb * .35) * paint
            col = col + (C['primer'] * (1 + .15 * w2)[:, None] - col) * (prim * .92)[:, None]
            col = col + (C['chip'] * (1 + .25 * w2)[:, None] - col) * bare[:, None]
            col = col + (C['dust'] * .86 - col) * (scr * (1 - prim) * .34)[:, None]
            # a light bevel where fresh paint catches the light next to a chip
            lip = sst(-.055, -.004, cv) * (1 - prim)
            col = col * (1 + .085 * lip)[:, None]
            R = R - .10 * bare + .05 * prim
            Mt = np.maximum(Mt, bare * .55)
            h -= prim * .0011 + bare * .0007 + scr * .0003
            # edges of sound paint are rubbed lighter
            rubd = edge * (1 - prim) * paint
            col = col + (np.array([.86, .82, .73], F32) - col) * (rubd * .16)[:, None]
            # ---------------- ink and occlusion
            gr = p == ID['groove']
            ink = np.maximum(self.ink.ravel()[ix].astype(F32) / 255 * (1 - prim), sst(.60, .26, cav) * np.where(sh, 0, .72))
            ink = np.maximum(ink, gr * .86)
            shade = np.clip(ao, 0, 1) ** .85
            tint = np.stack([.40 + .60 * shade, .365 + .635 * shade, .34 + .66 * shade], 1)
            col = col * tint
            col = col + (C['ink'] - col) * (ink * .84)[:, None]
            R = R + ink * .12
            # ---------------- runs, grime, dust, mud
            rn = self.run.ravel()[ix].astype(F32) / 255 * (1 - sst(.35, .9, up))
            rusty = sst(-.1, .5, fbm(P, .9, 2, 91))[:, None]
            col = col + ((C['grime'] * (1 - rusty) + C['rust'] * .92 * rusty) - col) * (rn * .52)[:, None]
            R = R + rn * .10
            stc = fbm(P, (15., 15., .95), 3, 95)
            vert = 1 - sst(.45, .95, np.abs(up))
            stain = sst(.16, .72, stc + .55 * fbm(P, .8, 2, 97) - .10) * vert * paint
            col = col + (C['grime'] - col) * (stain * .165)[:, None]
            gm = sst(.80, .30, ao + .22 * fbm(P, 3.2, 3, 101)) * (~gr)
            col = col + (C['grime'] * .86 - col) * (gm * .28)[:, None]
            low = np.clip((2.5 - z) / 2.5, 0, 1) ** 1.4
            du = np.clip((low * .62 + sst(.45, 1., up) * .30) * (.75 + .85 * fbm(P, 1.9, 3, 103)) + low * .25 * fbm(P, 12., 2, 105), 0, 1)
            col = col + (C['dust'] - col) * (du * .46)[:, None]
            R = R + (.90 - R) * du * .75
            Mt = Mt * (1 - du * .75)
            air = lk['open'](P) if 'open' in lk else 1.          # 0..1: how freely the wind gets at it
            if lk.get('veil'):                                   # fine dust over everything, thicker in broad drifts and lower down
                ve = lk['veil'] * np.clip(.55 + 1.1 * fbm(P, (.8, .8, .5), 4, 131) + .35 * br + .35 * sst(6., 1., z), 0, 1.4) * (.55 + .45 * sst(-.6, .5, up))
                ve = np.where((p == ID['lens']) | (p == ID['amber']), 0, ve) * air
                col = col + (C['dust'] - col) * ve[:, None]
                R, Mt = R + (.92 - R) * ve, Mt * (1 - ve)
            if lk.get('sand'):
                n1, n2 = fbm(P, 2.6, 3, 121), fbm(P, 17., 3, 123)
                lie = sst(-.45, .30, up)                         # it does not stay on what hangs over
                pocket = sst(.86, .42, ao + .16 * n1) * np.where(sh, 0, 1)
                crack = sst(.80, .40, cav + .10 * n2) * np.where(sh, 0, .75)
                ledge = sst(.62, .97, up + .16 * n1) * (.42 + .55 * n1 + .25 * n2)
                sa = np.clip(np.maximum(np.maximum(pocket, crack) * lie * (.72 + .9 * n1 + .3 * n2), ledge), 0, 1) * lk['sand']
                sa = np.where((p == ID['lens']) | (p == ID['amber']), 0, sa) * air
                col = col + (C['dust'] * (1.06 + .10 * g1 + .08 * n1)[:, None] - col) * sa[:, None]
                R, Mt = R + (.94 - R) * sa, Mt * (1 - sa)
                h += (sa * sst(.35, .8, sa) * .0008).astype(np.float32)
            md = sst(.28, .60, fbm(P, 7.5, 4, 107) + (1.05 - z) * .62 - .16) * (z < 1.5)
            col = col + (C['mud'] * (1 + .18 * g1)[:, None] - col) * (md * .72)[:, None]
            R, Mt = R + (.93 - R) * md, Mt * (1 - md)
            h += md * .0012
            # ---------------- glass
            em = np.zeros(len(ix), F32)
            for nm in ('lens', 'amber'):
                if nm not in ID:
                    continue
                w = np.nonzero(p == ID[nm])[0]
                for k in np.unique(pc[w]) if len(w) else ():
                    ce, ax, rm, zz = lensinfo[int(k)]
                    q = w[pc[w] == k]
                    d = P[q] - ce
                    if nm == 'lens':
                        r = np.linalg.norm(d - (d @ ax)[:, None] * ax, axis=1) / max(rm, 1e-5)
                        gl = np.exp(-((r) / .46) ** 2)
                        a, b, c_ = hexs('#17110F'), hexs('#5E2415'), hexs('#C9762F')
                        cc = a + (b - a) * sst(.92, .40, r)[:, None] + (c_ - b) * (gl * .80)[:, None]
                        ringk = np.exp(-((r - .70) / .045) ** 2)
                        cc = cc * (1 - .5 * ringk)[:, None]
                        col[q] = cc
                        em[q] = gl * .85
                        R[q], Mt[q] = .13, 0.
                    else:
                        t = d[:, 2] / max(zz, 1e-5) * 2
                        soot = sst(.45, 1., np.abs(t) + .22 * fbm(P[q], 8., 3, 111))
                        gl = np.exp(-(t / .62) ** 2)
                        col[q] = (hexs('#A4642B') * (.72 + .5 * gl)[:, None]) * (1 - .72 * soot)[:, None]
                        em[q] = gl * (1 - soot) * .95
                        R[q], Mt[q] = .28 + .4 * soot, 0.
            base.reshape(-1, 3)[ix] = (np.clip(col, 0, 1) * 255 + .5).astype(np.uint8)
            o3 = np.stack([np.clip(.25 + .75 * ao, 0, 1), np.clip(R, .08, 1), np.clip(Mt, 0, 1)], 1)
            orm.reshape(-1, 3)[ix] = (o3 * 255 + .5).astype(np.uint8)
            emi.ravel()[ix] = (em * 255).astype(np.uint8)
            hraw[ix] += h.astype(np.float16)
        print(f'PAINT {self.key}: {len(flat) / 1e6:.1f} M texels, {time.time() - t0:.0f}s', flush=True)
        self.base, self.orm, self.emi = base, orm, emi

    def object_normals(self):
        """geometry normal bent by the painted height, still in object space. (H,W,3) float16"""
        pos = np.load(os.path.join(self.src, f'bk_pos_{self.key}.npy'), mmap_mode='r')
        nrm = np.load(os.path.join(self.src, f'bk_nrm_{self.key}.npy'), mmap_mode='r')
        S = self.size
        out = np.empty((S, S, 3), np.float16)
        step = 256
        for a in range(0, S, step):
            r0, r1 = max(0, a - 1), min(S, a + step + 1)
            P, N = pos[r0:r1].astype(F32), nrm[r0:r1].astype(F32)
            H, pc = self.h[r0:r1].astype(F32), self.piece[r0:r1]
            ok = pc >= 0

            def diff(A, ax):
                f = np.roll(A, -1, ax) - A
                same = (np.roll(pc, -1, ax) == pc) & ok
                b = A - np.roll(A, 1, ax)
                sb = (np.roll(pc, 1, ax) == pc) & ok
                w = same.astype(F32) + sb
                if A.ndim == 3:
                    return (f * same[..., None] + b * sb[..., None]) / np.maximum(w, 1)[..., None]
                return (f * same + b * sb) / np.maximum(w, 1)
            Px, Py, hx, hy = diff(P, 1), diff(P, 0), diff(H, 1), diff(H, 0)
            r1_, r2_ = np.cross(Py, N), np.cross(N, Px)
            det = np.sum(Px * r1_, 2)
            g = np.sign(det)[..., None] * (r1_ * hx[..., None] + r2_ * hy[..., None])
            lim = np.abs(det)[..., None] * 1.2
            n = N * np.abs(det)[..., None] - np.clip(g, -lim, lim)
            l = np.linalg.norm(n, axis=2, keepdims=True)
            n = np.where(l > 1e-12, n / np.maximum(l, 1e-12), N)
            out[a:a + step] = n[a - r0:a - r0 + min(step, S - a)].astype(np.float16)
        return out


def fill(a, mask):
    """push-pull: spread painted colour into the gutters so mip levels never pick up black"""
    a = a.astype(F32)
    if a.ndim == 2:
        a = a[..., None]
    lv, w = [a * mask[..., None]], [mask.astype(F32)]
    while lv[-1].shape[0] > 1:
        A, M = lv[-1], w[-1]
        n = A.shape[0] // 2
        m4 = M.reshape(n, 2, n, 2).sum((1, 3))
        a4 = A.reshape(n, 2, n, 2, -1).sum((1, 3))
        w.append((m4 > 0).astype(F32))
        lv.append(a4 / np.maximum(m4, 1)[..., None])
    cur = lv[-1]
    for k in range(len(lv) - 2, -1, -1):
        up = cur.repeat(2, 0).repeat(2, 1)
        cur = np.where(w[k][..., None] > 0, lv[k], up)
    return cur[..., 0] if cur.shape[2] == 1 else cur


def half(a):
    n = a.shape[0] // 2
    b = a.astype(F32).reshape(n, 2, n, 2, -1).mean((1, 3))
    return b[..., 0] if a.ndim == 2 else b
