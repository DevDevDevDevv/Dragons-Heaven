"""inside_shell.py : floors, walls and ceilings of the rooms in the Imperial airship, their openings, the passages between them, stairs, lifts, ladders and vents.

A room is the box of the plan. Its walls are not flat: they swell out at the foot and bend over into the ceiling, and are covered with plates that wind round each
other as the hull is outside; ribs like those of an animal carry them. Frame of a wall: x along it, the room lies at -y, z up from the floor (as in citykit).
Metres, the ship's own axes: X ahead, Y to starboard, Z up."""
import math
import os
import sys
import numpy as np
W = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [W, os.path.join(os.path.dirname(W), 'dh_city')]
from citykit import Kit, KIND, PAINT, TAU, PI, V, rot, hexrgb, frame
from hull import labyrinth

BONE, BRASS, SOOT, WARM, REDS = '#C9BFA0', '#B08A4A', '#2B2A30', 'lamp', '#A33A2E'
IRON_, STEEL_ = '#5B5F63', '#8F969A'
# the colours of each part of the ship: the lower wall, the upper wall, floor, ceiling, ribs, pipes, the line between lower and upper wall
LOOK = dict(
    Hold=dict(lo=['#476A78', '#4F7480', '#3F6070', '#557C86', '#42667A'], hi=['#5F8790', '#6A9096', '#577E8A'], floor=['#7F7B75', '#75716C', '#88837C'], ceil=['#3E5A68', '#466472', '#37505E'], rib='#94A396', pipe='bronze', line=REDS),
    Engines=dict(lo=['#7A5A44', '#8A6A4C', '#6A4E40', '#835F45'], hi=['#97764F', '#8B6C4A', '#A2835A'], floor=['#74695F', '#7D7166', '#6B6058'], ceil=['#5E4A3E', '#6B5445', '#524037'], rib='#B49868', pipe='#A5673A', line='#D9A93A'),
    Service=dict(lo=['#84967F', '#8FA08A', '#7A8C78', '#95A58D'], hi=['#D9CFB4', '#CFC5A9', '#E0D7BE'], floor=['#8B7F6C', '#837762', '#938874'], ceil=['#C6BC9F', '#BDB396', '#CDC4A9'], rib='#C9BFA0', pipe='bronze', line='#3F7A4A'),
    Crew=dict(lo=['#AE9462', '#B9A06E', '#A38A5A', '#C0A878'], hi=['#E2D6B8', '#DACDAE', '#E8DDC2'], floor=['#7A6350', '#725B49', '#826B57'], ceil=['#CDBF9C', '#C4B592', '#D4C7A6'], rib='#8E6B4A', pipe='bronze', line='#2F4E8C'),
    Works=dict(lo=['#748D9A', '#7F98A4', '#6A8391', '#869FAA'], hi=['#D5DAD2', '#CBD2CC', '#DCE0D8'], floor=['#757D7F', '#6D7577', '#7E8688'], ceil=['#AEB9B6', '#A5B1AF', '#B7C1BD'], rib='#A9B7B4', pipe='steel', line='#D9A93A'),
    Officers=dict(lo=['#7C4A34', '#86523A', '#70422E', '#8C5A40'], hi=['#E8DCC0', '#E0D3B5', '#EDE3CB'], floor=['#8A6240', '#7E5838', '#94693F'], ceil=['#DDD0B0', '#D5C7A5', '#E3D8BC'], rib=BRASS, pipe='bronze', line='#3F7A4A'),
    Research=dict(lo=['#BEC5BC', '#C9CEC4', '#B3BBB3', '#CFD3C8'], hi=['#E6E6DA', '#DEDFD3', '#ECEBE0'], floor=['#8E959A', '#868D92', '#979EA2'], ceil=['#D2D6CC', '#C9CEC5', '#DADDD3'], rib='#7E96A0', pipe='steel', line=REDS),
    Command=dict(lo=['#3E5478', '#37496B', '#465D82', '#40587E'], hi=['#C8B98A', '#BFB080', '#D0C296'], floor=['#74605C', '#7E6964', '#6A5754'], ceil=['#4B6188', '#435879', '#526A92'], rib='#B6924E', pipe='bronze', line=REDS),
    Roof=dict(lo=['#5F8A78', '#547C70', '#6B9480'], hi=['#8FB095', '#86A07C', '#7FA58A'], floor=['#74988A', '#6A8E88', '#7FA58A'], ceil=['#74988A', '#6A8E88'], rib='#A9B79A', pipe='bronze', line=REDS),
)
RED_ROOM = dict(lo=['#7E2B27', '#8A322C', '#742622', '#933A32'], hi=['#A8483A', '#9C4035', '#B25244'], floor=['#76503F', '#805846', '#6B4838'], ceil=['#6E2A27', '#7A322D'], rib=BRASS, pipe='bronze', line='#D9A93A')
OWN = dict(archive=RED_ROOM,
           command=dict(LOOK['Command'], lo=['#4A6590', '#435C84', '#54709B'], hi=['#D9CB9E', '#CFC092', '#E0D4AC'], floor=['#8A6240', '#7E5838', '#946B48'], ceil=['#5A76A2', '#527099', '#6480AA']),
           galley=dict(LOOK['Service'], lo=['#CFD8D2', '#C5CFC9', '#D8DFD9'], floor=['#B7A58C', '#8C6F5C', '#C4B49C']),
           washS=dict(LOOK['Crew'], lo=['#7FA9A6', '#8AB3AF', '#749E9B'], floor=['#9FB0AA', '#8FA29D', '#A9B9B3']),
           surgery=dict(LOOK['Crew'], lo=['#A9C4B8', '#B4CDC1', '#9EBAAE'], hi=['#EEF0E6', '#E6E9DE'], floor=['#B9C2B9', '#AEB8AF']),
           sickbay=dict(LOOK['Crew'], lo=['#A9C4B8', '#B4CDC1', '#9EBAAE'], hi=['#EEF0E6', '#E6E9DE'], floor=['#A89A86', '#9F917D']),
           cold=dict(LOOK['Service'], lo=['#A9C6D4', '#B6D0DB', '#9CBBCB'], hi=['#DCE9EE', '#E6F0F2'], floor=['#8FA6B2', '#9BB1BC'], ceil=['#C6DAE3', '#D2E3E9'], rib='#E2EEF1'),
           ammo=dict(LOOK['Hold'], lo=['#7B3B34', '#86443B', '#70342E'], hi=['#5F5A56', '#6A645F'], rib='#8A8378'),
           armoury=dict(LOOK['Service'], lo=['#5A5E58', '#646860', '#51554F'], hi=['#8E8B7E', '#989587']),
           anteroom=dict(LOOK['Research'], lo=['#E1E1D6', '#D8D9CE'], hi=['#EFEEE4', '#E8E7DC'], floor=['#C9CABF', '#5B5F62']),
           inner=dict(LOOK['Officers'], lo=['#D8CDB8', '#E1D7C4', '#CDC1AB'], floor=['#E6DEC6', '#7C3B33'], rib=BRASS),
           dome=dict(LOOK['Roof'], lo=['#74988A', '#7FA58A', '#6A8E88'], floor=['#8A6240', '#7E5838', '#94693F'], rib=BRASS))


def own_cloth(k):
    """the paint of the city dyes everything of the kind cloth by chance, one dye for a whole mesh; aboard every carpet and flag has the colour it was drawn with"""
    k.c = [(*c[:3], KIND['goods']) if abs(c[3] - KIND['cloth']) < .01 else c for c in k.c]
    return k


def look_of(room):
    return OWN.get(room['id'], LOOK[room['zone']])


# ---------------------------------------------------------------------------------------------- sheets of plates
def quads(k, Q, colours, kind='paint'):
    """Q: (n, 4, 3) in the frame in hand, turning left as seen from where they are looked at; colours: (n, 3)"""
    Q = np.asarray(Q, float).reshape(-1, 4, 3)
    if not len(Q):
        return
    R, t = k.xf[-1]
    k.v.append(Q.reshape(-1, 3) @ R.T + t)
    a = KIND[kind]
    c = np.broadcast_to(np.asarray(hexrgb(PAINT.get(colours, colours)) if isinstance(colours, str) else colours, float), (len(Q), 3))
    for i in range(len(Q)):
        o = k.n + 4 * i
        k.f.append((o, o + 1, o + 2, o + 3))
        k.c.append((float(c[i, 0]), float(c[i, 1]), float(c[i, 2]), a))
    n = len(Q)
    k.uv += [None] * n
    k.wid += [k.k] * n
    k.wsz += [1 if k.indoor else 0] * n
    k.big += [False] * n
    k.n += 4 * n


def lines(a, b, step, cuts=(), least=.22):
    """marks from a to b, not further apart than step, with every cut among them"""
    fix = sorted({round(q, 4) for q in cuts if a + 1e-3 < q < b - 1e-3} | {a, b})
    out = [fix[0]]
    for p, q in zip(fix, fix[1:]):
        n = max(1, int(round((q - p) / step)))
        out += [p + (q - p) * i / n for i in range(1, n + 1)]
    return np.array(out)


def plating(k, at, U, W, tones, seed, holes=(), gap=.022, rise=(.0, .012, .026, .045), snakes=.5, kind='paint', dark=SOOT, sink=.03, tone=None, shade=.62):
    """Plates over the surface at(u, w) -> points, normals (towards whoever looks). U, W: the marks of the grid. holes: (u0, u1, w0, w1) left open."""
    r = np.random.default_rng(int(seed))
    nu, nw = len(U) - 1, len(W) - 1
    if nu < 1 or nw < 1:
        return
    u, w = np.meshgrid(U, W, indexing='ij')
    P, N = at(u.ravel(), w.ravel())
    P, N = P.reshape(nu + 1, nw + 1, 3), N.reshape(nu + 1, nw + 1, 3)
    L, n = labyrinth(nu, nw, r, False, snakes)
    mu, mw = (U[:-1] + U[1:]) / 2, (W[:-1] + W[1:]) / 2
    off = np.zeros((nu, nw), bool)
    for a, b, c, d in holes:
        off |= ((mu > a - 1e-4) & (mu < b + 1e-4))[:, None] & ((mw > c - 1e-4) & (mw < d + 1e-4))[None]
    H = r.choice(rise, n)
    T = np.array([hexrgb(PAINT.get(q, q)) for q in tones])
    first = np.zeros(n, int)
    first[L.ravel()[::-1]] = np.arange(nu * nw)[::-1]
    row = first % nw
    pick = r.integers(0, len(T), n)
    C = T[pick] * r.uniform(.95, 1.04, n)[:, None]
    if tone is not None:                                                    # the colour depends on how high the plate begins
        for i in range(n):
            q = tone(mw[row[i]])
            if q is not None:
                q = [hexrgb(PAINT.get(x, x)) for x in q]
                C[i] = np.array(q[r.integers(len(q))]) * r.uniform(.95, 1.04)
    C = np.clip(C, 0, 1)
    pad = -np.ones((nu + 2, nw + 2), int)
    pad[1:-1, 1:-1] = np.where(off, -1, L)
    e0, e1 = pad[:-2, 1:-1] != L, pad[2:, 1:-1] != L
    f0, f1 = pad[1:-1, :-2] != L, pad[1:-1, 2:] != L
    du = np.linalg.norm(P[1:, :-1] - P[:-1, :-1], axis=2)
    dw = np.linalg.norm(P[:-1, 1:] - P[:-1, :-1], axis=2)
    gu, gw = np.minimum(gap / (du + 1e-6), .3), np.minimum(gap / (dw + 1e-6), .3)
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    na, nb, nc, nd = N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]
    bi = lambda s, t, A, B, Cc, D: (A * (1 - s)[..., None] + B * s[..., None]) * (1 - t)[..., None] + (D * (1 - s)[..., None] + Cc * s[..., None]) * t[..., None]
    s0, s1, t0, t1 = gu * e0, 1 - gu * e1, gw * f0, 1 - gw * f1
    cor = ((s0, t0), (s1, t0), (s1, t1), (s0, t1))
    h = H[L][..., None]
    Q = [bi(s, t, a, b, c, d) for s, t in cor]
    M = [bi(s, t, na, nb, nc, nd) for s, t in cor]
    top = [q + m * h for q, m in zip(Q, M)]
    bot = [q - m * sink for q, m in zip(Q, M)]
    on = ~off
    cc = C[L]
    # which way round do the corners go, seen along the normal
    way = np.einsum('ij,ij->i', np.cross((b - a).reshape(-1, 3), (d - a).reshape(-1, 3)), na.reshape(-1, 3)).sum()
    turn = (lambda X: X) if way > 0 else (lambda X: X[:, ::-1])
    on &= np.linalg.norm(np.cross(c - a, d - b), axis=2) > 1e-4                # what a slanting wall has pressed flat
    quads(k, turn(np.stack(top, 2)[on]), cc[on], kind)
    for (i, j), e in (((0, 1), f0), ((1, 2), e1), ((2, 3), f1), ((3, 0), e0)):
        m = on & e
        quads(k, turn(np.stack([bot[i], bot[j], top[j], top[i]], 2)[m]), cc[m] * shade, kind)
    E = P - N * sink
    quads(k, turn(np.stack([E[:-1, :-1], E[1:, :-1], E[1:, 1:], E[:-1, 1:]], 2)[on]), dark, 'dark')


def sweep(k, pts, r, paint, up=None, n=8, kind=None, flat=1., cap=True):
    """a limb along points: r one number or one a point; flat: how thick it is across `up` compared with along it"""
    p = np.asarray(pts, float)
    r = np.broadcast_to(np.asarray(r, float), (len(p),))
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    a = np.arange(n) * TAU / n
    ref = np.asarray(up if up is not None else ((0, 0, 1.) if abs(d[len(d) // 2][2]) < .9 else (1., 0, 0)), float)
    P = []
    for q, e, s in zip(p, d, r):
        x = np.cross(ref, e)
        x /= np.linalg.norm(x) + 1e-9
        y = np.cross(e, x)
        P.append(q + s * (np.cos(a)[:, None] * x * flat + np.sin(a)[:, None] * y))
    P = np.concatenate(P)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]
    if cap:
        F += [tuple(range(n - 1, -1, -1)), tuple((len(p) - 1) * n + j for j in range(n))]
    k.quiet += 1
    k.add(P, F, paint, kind)
    k.quiet -= 1


# ---------------------------------------------------------------------------------------------- the plan of a room
class Edge:
    """one straight wall: its frame, its length, and how the walls beside it lean against it"""
    def __init__(self, i, a, b, before, after):
        self.i, self.a, self.b = i, np.array(a, float), np.array(b, float)
        d = self.b - self.a
        self.L = float(np.linalg.norm(d))
        self.d = d / self.L
        self.yaw = math.degrees(math.atan2(d[1], d[0]))
        self.n = np.array([-self.d[1], self.d[0]])                            # out of the room

        def slant(p, q):                                                      # how far the corner moves along this wall for every metre into the room
            t = math.atan2(p[0] * q[1] - p[1] * q[0], p[0] * q[0] + p[1] * q[1])
            return math.tan(-t / 2)                                           # 1 in a corner of a box, -1 where a corner stands out into the room
        self.m0, self.m1 = slant(before, self.d), slant(self.d, after)
        self.top = None                                                       # another height than the rest of the room

    def along(self, x, y):
        return float((np.array([x, y]) - self.a) @ self.d)

    def off(self, x, y):
        """how far a point is from this wall"""
        q = np.array([x, y]) - self.a
        u = float(q @ self.d)
        return math.hypot(float(q @ self.n), max(0, -u, u - self.L))

    def at(self, u, depth=0.):
        q = self.a + self.d * u - self.n * depth
        return float(q[0]), float(q[1])

    def lean(self, sec_at):
        """the surface of the wall with its ends cut to the corners, and drawn on round corners that stand out"""
        reach = min(2.2, self.L / 2)

        def f(u, w):
            P, N = sec_at(u, w)
            deep = np.maximum(-P[:, 1], 0)
            P = P.copy()
            x = P[:, 0]
            lo = self.m0 * deep if self.m0 > 0 else 0 * deep                  # into a corner: cut there; round one that stands out: drawn on to meet it
            hi = self.L - (self.m1 * deep if self.m1 > 0 else 0 * deep)
            x = np.minimum(np.maximum(x, lo), hi)
            if self.m0 < 0:
                x = x + self.m0 * deep * np.clip(1 - u / reach, 0, 1)
            if self.m1 < 0:
                x = x - self.m1 * deep * np.clip(1 - (self.L - u) / reach, 0, 1)
            P[:, 0] = x
            return P, N
        return f


class Shape:
    """the plan of a room: corners in order (anticlockwise in the ship's axes), and islands that are not part of it"""
    def __init__(self, r):
        x0, y0, x1, y1 = r['box']
        self.P = [tuple(map(float, q)) for q in (r.get('outline') or [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])]
        self.rings = [self.P] + [[tuple(map(float, q)) for q in h] for h in r.get('holes', [])]
        self.up = [tuple(map(float, u)) for u in r.get('up', ())]
        self.rings = [self._split(R) for R in self.rings]
        self.box = (min(q[0] for q in self.P), min(q[1] for q in self.P), max(q[0] for q in self.P), max(q[1] for q in self.P))
        self.E = []
        for g, R in enumerate(self.rings):
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(R, R[1:] + R[:1]))
            if (area > 0) == (g == 0):                                        # walls run with the room on their right hand
                R = R[::-1]
            n = len(R)
            D = [np.array(R[(i + 1) % n]) - np.array(R[i]) for i in range(n)]
            D = [d / np.linalg.norm(d) for d in D]
            self.E += [Edge(len(self.E) + i, R[i], R[(i + 1) % n], D[i - 1], D[(i + 1) % n]) for i in range(n)]
        self.slants = [e for e in self.E if abs(e.d[0]) > .01 and abs(e.d[1]) > .01]
        for e in self.E:                                                     # which walls go up further than the rest
            m = (e.a + e.b) / 2
            for u in self.up:
                if u[0] - .7 < m[0] < u[2] + .7 and u[1] - .7 < m[1] < u[3] + .7:
                    e.top = u[4]
        self.area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(self.P, self.P[1:] + self.P[:1]))) / 2

    def _split(self, R):
        """a corner more wherever a part that goes up begins or ends along a wall"""
        out = []
        for a, b in zip(R, R[1:] + R[:1]):
            out.append(a)
            T = []
            for u in self.up:
                if abs(a[1] - b[1]) < .01 and u[1] - .7 < a[1] < u[3] + .7:
                    T += [((x - a[0]) / (b[0] - a[0]), (x, a[1])) for x in (u[0], u[2])]
                elif abs(a[0] - b[0]) < .01 and u[0] - .7 < a[0] < u[2] + .7:
                    T += [((y - a[1]) / (b[1] - a[1]), (a[0], y)) for y in (u[1], u[3])]
            L = math.dist(a, b)
            out += [q for t, q in sorted(T) if .6 / L < t < 1 - .6 / L]
        return out

    def clamp(self, P):
        """points beyond a wall that runs askew are drawn back onto it: a grid laid over the room ends there"""
        P = np.array(P, float)
        for e in self.slants:
            q = P[:, :2] - e.a
            u, over = q @ e.d, q @ e.n
            on = (u > -1e-6) & (u < e.L + 1e-6) & (over > 0) & (over < e.L / 2 + 1e-3)
            P[on, :2] -= over[on, None] * e.n
        return P

    def wall_at(self, x, y):
        return min(self.E, key=lambda e: e.off(x, y))

    def has(self, x, y):
        q = False
        for R in self.rings:
            for (a, b), (c, d) in zip(R, R[1:] + R[:1]):
                if (b > y) != (d > y) and x < a + (y - b) * (c - a) / (d - b):
                    q = not q
        return q

    def outside(self, box=None):
        """rectangles of the box round the room that hold nothing of it, for floors and ceilings laid as a grid"""
        x0, y0, x1, y1 = box or self.box
        X = sorted({x0, x1} | {q[0] for R in self.rings for q in R if x0 < q[0] < x1})
        Y = sorted({y0, y1} | {q[1] for R in self.rings for q in R if y0 < q[1] < y1})
        out = []
        for a, c in zip(X, X[1:]):
            for b, d in zip(Y, Y[1:]):
                if not any(self.has(a + (c - a) * i / 6, b + (d - b) * j / 6) for i in range(1, 6) for j in range(1, 6)):
                    out.append((a, b, c, d))
        return out

    def marks(self):
        """every place where a wall ends, so that floors and ceilings are cut there"""
        return [q[0] for R in self.rings for q in R], [q[1] for R in self.rings for q in R]

    def inner(self, c):
        """the same plan with all its walls moved in by c"""
        out, i = [], 0
        for R in self.rings:
            out.append([e.at(e.m0 * c, c) for e in self.E[i:i + len(R)]])
            i += len(R)
        X, Y = [q[0] for q in out[0]], [q[1] for q in out[0]]
        return Shape(dict(box=(min(X), min(Y), max(X), max(Y)), outline=out[0], holes=out[1:]))

    def free(self, x, y, d):
        """in the room, and at least d from every wall"""
        return self.has(x, y) and all(e.off(x, y) >= d for e in self.E)

    def cross(self, x=None, y=None):
        """the stretches of a line across the room at this x (or y): from wall to wall"""
        S = []
        for R in self.rings:
            for (a, b), (c, d) in zip(R, R[1:] + R[:1]):
                p, q, u, v = (a, c, b, d) if x is not None else (b, d, a, c)
                t = x if x is not None else y
                if (p > t) != (q > t):
                    S.append(u + (t - p) * (v - u) / (q - p))
        S.sort()
        return list(zip(S[::2], S[1::2]))


class Section:
    """the line of a wall from the floor to where it meets the ceiling: a foot, a swelling, a cove"""
    def __init__(self, h, cove=None, swell=.10):
        self.h = h
        c = self.c = cove if cove is not None else min(1.5, h * .24)
        z = [0, .0, .30, .34, 1.0, 1.35, 1.40, 1.50, 1.55]
        y = [-.12, -.12, -.12, -.05, -swell, -.05, -.10, -.10, -.02]
        m = max(1, int((h - c - 1.55) / .8))
        for i in range(1, m + 1):
            z.append(1.55 + (h - c - 1.55) * i / m), y.append(-.02)
        for a in np.radians(np.linspace(0, 90, 6)[1:]):
            z.append(h - c + c * math.sin(a)), y.append(-.02 - c * (1 - math.cos(a)))
        z, y = np.array(z[1:]), np.array(y[1:])
        self.s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(z), np.diff(y)))])
        self.z, self.y = z, y
        d = np.stack([np.gradient(y, self.s), np.gradient(z, self.s)], 1)
        d /= np.linalg.norm(d, axis=1)[:, None]
        self.n = np.stack([-d[:, 1], d[:, 0]], 1)                             # towards the room, which lies at -y

    def of(self, z):
        """how far along the line a height is"""
        return float(np.interp(z, self.z, self.s))

    def at(self, u, w):
        y, z = np.interp(w, self.s, self.y), np.interp(w, self.s, self.z)
        n = np.stack([np.interp(w, self.s, self.n[:, 0]), np.interp(w, self.s, self.n[:, 1])], 1)
        return np.stack([u, y, z], 1), np.stack([np.zeros(len(u)), n[:, 0], n[:, 1]], 1)

    def line(self, off=0., z0=0., n=16):
        """points of the wall line, moved into the room by off"""
        w = np.linspace(self.of(z0), self.s[-1], n)
        P, N = self.at(np.zeros(n), w)
        return P + N * off


def wall(k, L, sec, look, holes, seed, cell=.8, ribs=(), pipes=True, rib_r=.17, edge=None, bands=()):
    """holes: (u0, u1, z0, z1). bands: heights at which another deck begins; the wall takes the colours of its foot there again."""
    H = [(a, b, sec.of(max(c, 0)), sec.of(min(d, sec.h))) for a, b, c, d in holes]
    U = lines(0, L, cell, [q for h in H for q in h[:2]])
    marks = [sec.of(z) for z in (.34, 1.38, 1.52)]
    split = sec.of(1.52), sec.of(1.38)
    B = [(sec.of(b - .16), sec.of(b + .02), sec.of(b + 1.3)) for b in bands]

    def tone(w):
        for a, b, c in B:
            if a < w < b:
                return [look['line']]
            if b < w < c:
                return look['lo']
        return [look['line']] if split[1] < w < split[0] else look['hi'] if w > split[0] else ['#4B4644', '#544E4B'] if w < marks[0] else look['lo']
    # the band between the two halves must not be grown over: three sheets, one above the other
    at = edge.lean(sec.at) if edge else sec.at
    zones = [(0, marks[0], 1.), (marks[0], marks[1], .5), (marks[1], marks[2], 1.), (marks[2], sec.s[-1], .45)]
    for i, (a, b, s) in enumerate(zones):
        R = lines(a, b, .62 if sec.h < 16 else .9, [q for h in H for q in h[2:] if a + .02 < q < b - .02] + [q for x in B for q in x if a + .02 < q < b - .02], .02)
        plating(k, at, U, R, look['hi'], seed * 7 + i, H, tone=tone, snakes=s, rise=(.02,) if i in (0, 2) else (.0, .01, .022, .04))
    for u in ribs:
        rib(k, u, sec, look['rib'], rib_r)
    if pipes:
        r = np.random.default_rng(seed + 99)
        z = sec.h - sec.c - .28
        runs = [(0, L)]
        for a, b, c, d in holes:
            if d > z - .35:
                runs = [q for x0, x1 in runs for q in ((x0, min(x1, a - .3)), (max(x0, b + .3), x1)) if q[1] - q[0] > 1.2]
        for x0, x1 in runs:
            for j, (dz, rr) in enumerate(((0, .075), (-.19, .045), (.17, .05))):
                k.quiet += 1
                k.cyl((x0 + .05, -.12 - rr * .5, z + dz), (x1 - .05, -.12 - rr * .5, z + dz), rr, look['pipe'] if j != 1 else '#6E7F78', n=8, cap=False)
                for x in np.arange(x0 + .7 + j * .23, x1 - .3, 2.6):
                    k.flange((x, -.12 - rr * .5, z + dz), (1, 0, 0), rr * 1.45, 'bronze' if j != 1 else 'steel', 8)
                k.quiet -= 1


def cheek(k, sec, u, paint, way):
    """closes the hollow behind the cove where a wall ends at the edge of a higher part; way: +1 seen from beyond the wall's end, -1 from before its beginning"""
    P = sec.line(0, max(1.6, sec.h - sec.c), 9)
    pts = [(u, .02, sec.h)] + [(u, float(q[1]), float(q[2])) for q in P]
    F = [(0, i, i + 1) for i in range(1, len(pts) - 1)]                       # going up the cove as seen from +x the hollow lies to the left hand
    k.quiet += 1
    k.add(pts, [f[::-1] for f in F] if way > 0 else F, paint, 'paint')
    k.quiet -= 1


def sheer(k, L, h, look, holes, seed, bands=(), ribs=(), rib_r=.24):
    """a wall that begins at a ceiling and goes straight up: the sides of a shaft. Frame of a wall, z from its lower edge"""
    B = [(b - .16, b + .02, b + 1.3) for b in bands]

    def tone(w):
        for a, b, c in B:
            if a < w < b:
                return [look['line']]
            if b < w < c:
                return look['lo']
        return look['hi']
    at = lambda u, w: (np.stack([u, np.full(len(u), -.02), w], 1), np.broadcast_to([0., -1., 0.], (len(u), 3)).copy())
    plating(k, at, lines(0, L, 1., [q for e in holes for q in e[:2]]), lines(0, h, .9, [q for e in holes for q in e[2:4]] + [q for x in B for q in x if .02 < q < h - .02], .02), look['hi'], seed,
            [e[:4] for e in holes], tone=tone, snakes=.5, rise=(.0, .012, .026, .045))
    for u in ribs:
        z = np.linspace(-.25, h, 13)
        t = np.linspace(0, 1, 13)
        sweep(k, np.column_stack([np.full(13, u), np.full(13, -.08), z]), rib_r * (1.2 - .45 * t + .25 * np.exp(-((t - .1) / .06) ** 2)), look['rib'], up=(1, 0, 0), n=8, kind='paint', flat=1.25)
    k.quiet += 1
    sweep(k, [(0, -.05, .02), (L / 2, -.05, .02), (L, -.05, .02)], .34, look['rib'], up=(0, 1, 0), n=9, kind='paint')      # the lip over the lower ceiling
    sweep(k, [(0, -.05, h - .1), (L, -.05, h - .1)], .24, look['rib'], up=(0, 1, 0), n=8, kind='paint')
    k.quiet -= 1


def rib(k, u, sec, paint, r=.17):
    """a bone along the wall: thick at the foot, a knuckle at breast height, thin where it bends over"""
    P = sec.line(.06, 0, 15) + [u, 0, 0]
    t = np.linspace(0, 1, 15)
    sweep(k, P, r * (1.35 - .75 * t + .18 * np.exp(-((t - .28) / .06) ** 2)), paint, up=(1, 0, 0), n=8, kind='paint', flat=1.25)
    k.quiet += 1
    k.box((u, -.20, .12), (r * 3.0, .42, .24), '#55504C')
    k.quiet -= 1


# ---------------------------------------------------------------------------------------------- floors and ceilings
def minus(rect, holes):
    """a rectangle without some others: a list of rectangles"""
    out = [tuple(rect)]
    for h in holes:
        new = []
        for a, b, c, d in out:                                                # x0, y0, x1, y1
            x0, y0, x1, y1 = max(a, h[0]), max(b, h[1]), min(c, h[2]), min(d, h[3])
            if x0 >= x1 or y0 >= y1:
                new.append((a, b, c, d))
                continue
            new += [q for q in ((a, b, x0, d), (x1, b, c, d), (x0, b, x1, y0), (x0, y1, x1, d)) if q[2] - q[0] > .02 and q[3] - q[1] > .02]
        out = new
    return out


def flat(z, up, shape=None):
    n = np.array([0, 0, 1. if up else -1.])

    def at(u, w):
        P = np.stack([u, w, np.full(len(u), z)], 1)
        return (shape.clamp(P) if shape is not None else P), np.broadcast_to(n, (len(u), 3)).copy()
    return at


def floor(k, box, z, look, holes, seed, cell=1.5, style='plates', shape=None):
    """holes: (x0, y0, x1, y1); shape: the plan of the room, if it is not a box"""
    x0, y0, x1, y1 = box
    holes = list(holes) + (shape.outside(box) if shape is not None else [])
    H = [(a, c, b, d) for a, b, c, d in holes]
    cx, cy = [q for h in holes for q in (h[0], h[2])], [q for h in holes for q in (h[1], h[3])]
    if shape is not None:
        cx, cy = cx + shape.marks()[0], cy + shape.marks()[1]
    if style == 'planks':
        plating(k, flat(z, True, shape), lines(x0, x1, 2.4, cx), lines(y0, y1, .26, cy), look['floor'], seed, H, gap=.008, rise=(0,), snakes=0, sink=.02, kind='paint')
    elif style == 'tiles':
        tiles(k, z, lines(x0, x1, 1., cx), lines(y0, y1, 1., cy), look['floor'], H, shape)
    else:
        plating(k, flat(z, True, shape), lines(x0, x1, cell, cx), lines(y0, y1, cell, cy), look['floor'], seed, H, gap=.02, rise=(0, .004), snakes=.35, sink=.03, kind='metal' if style == 'steel' else 'paint')


def tiles(k, z, U, T, two, holes, shape=None):
    A, B, C = [], [], []
    g = .012
    for i in range(len(U) - 1):
        for j in range(len(T) - 1):
            mu, mt = (U[i] + U[i + 1]) / 2, (T[j] + T[j + 1]) / 2
            if any(a < mu < b and c < mt < d for a, b, c, d in holes):
                continue
            (A if (i + j) % 2 else B).append([(U[i] + g, T[j] + g, z), (U[i + 1] - g, T[j] + g, z), (U[i + 1] - g, T[j + 1] - g, z), (U[i] + g, T[j + 1] - g, z)])
            C.append([(U[i], T[j], z - .012), (U[i + 1], T[j], z - .012), (U[i + 1], T[j + 1], z - .012), (U[i], T[j + 1], z - .012)])
    c = (lambda q: whole(shape.clamp(np.reshape(q, (-1, 3))).reshape(-1, 4, 3))) if shape is not None else (lambda q: q)
    quads(k, c(A), two[0]), quads(k, c(B), two[-1]), quads(k, c(C), SOOT, 'dark')


def whole(Q):
    """without those that were pressed flat"""
    Q = np.asarray(Q, float)
    return Q[np.linalg.norm(np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]), axis=1) > 1e-4] if len(Q) else Q


def ceiling(k, box, z, look, holes, seed, cell=1.7, shape=None):
    x0, y0, x1, y1 = box
    holes = list(holes) + (shape.outside(box) if shape is not None else [])
    H = [(a, c, b, d) for a, b, c, d in holes]
    cx, cy = [q for h in holes for q in (h[0], h[2])], [q for h in holes for q in (h[1], h[3])]
    if shape is not None:
        cx, cy = cx + shape.marks()[0], cy + shape.marks()[1]
    plating(k, flat(z, False, shape), lines(x0, x1, cell, cx), lines(y0, y1, cell, cy), look['ceil'], seed, H,
            gap=.03, rise=(0, .03, .07, .12), snakes=.6)


def upright(k, a, b, z0, z1, tones, seed, holes=(), cell=.9, high=.75, rise=(.0, .012, .026), snakes=.4, tone=None, kind='paint'):
    """a flat wall over the line from a to b, seen from its right hand; holes: (u0, u1, z0, z1) from its foot"""
    a, b = np.array(a, float), np.array(b, float)
    L = float(np.linalg.norm(b - a))
    if L < .05 or z1 - z0 < .05:
        return
    d = (b - a) / L
    n = np.array([d[1], -d[0], 0.])
    at = lambda u, w: (np.column_stack([a[0] + d[0] * u, a[1] + d[1] * u, z0 + w]), np.broadcast_to(n, (len(u), 3)).copy())
    plating(k, at, lines(0, L, cell, [q for h in holes for q in h[:2]]), lines(0, z1 - z0, high, [q for h in holes for q in h[2:4]]), tones, seed, [h[:4] for h in holes], tone=tone, rise=rise, snakes=snakes, kind=kind)


def solid_wall(k, L, h, holes, t=.6):
    """collision of a wall: blocks round its holes"""
    for a, b, c, d in minus((0, 0, L, h), [(q[0], q[2], q[1], q[3]) for q in holes]):
        k.block(((a + c) / 2, t / 2, (b + d) / 2), (c - a, t, d - b))


# ---------------------------------------------------------------------------------------------- rims, passages, leaves
def oval(w, h, z0=0., n=22, corner=.45):
    """the line of an opening, from its left foot over the top to its right foot, with round shoulders"""
    r = min(corner, w * .45, h * .45)
    P = [(-w / 2, z0), (-w / 2, z0 + h - r)]
    P += [(-w / 2 + r - r * math.cos(a), z0 + h - r + r * math.sin(a)) for a in np.linspace(0, PI / 2, 6)[1:]]
    P += [(w / 2 - r + r * math.sin(a), z0 + h - r + r * math.cos(a)) for a in np.linspace(0, PI / 2, 6)]
    P += [(w / 2, z0)]
    out = [P[0]]
    for q in P[1:]:
        if math.dist(q, out[-1]) > .02:
            out.append(q)
    return np.array(out)


def rim(k, w, h, paint, z0=0., r=.13, y=-.10, closed=False, corner=.45, second=None):
    """a bone round an opening, in the frame of the wall, its middle at x = 0"""
    P = oval(w + r * 1.2, h + r * .6, z0, corner=corner + r)
    if closed:
        Q = P[::-1] * [1, -1] + [0, 2 * z0 + h + r * .6]
        P = np.concatenate([oval(w + r * 1.2, h / 2 + r * .6, z0 + h / 2, corner=corner + r), (oval(w + r * 1.2, h / 2 + r * .6, 0, corner=corner + r) * [1, -1] + [0, z0 + h / 2])[::-1]])
        P = np.concatenate([P, P[:1]])
    pts = np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]])
    sweep(k, pts, r, paint, up=(0, 1, 0), n=8, kind='paint', cap=not closed)
    if second:
        q = np.column_stack([P[:, 0] * (1 + .22 / max(w, .5)), np.full(len(P), y + .04), (P[:, 1] - z0) * (1 + .13 / max(h, .5)) + z0])
        sweep(k, q, r * .55, second, up=(0, 1, 0), n=6, kind='paint', cap=not closed)


def shoulders(k, w, h, z0, paint, y=-.04, corner=.45):
    """what is left between a square hole and its round rim"""
    r = min(corner, w * .45, h * .45)
    for s in (-1, 1):
        a = np.linspace(0, PI / 2, 6)
        c = (s * (w / 2 - r), z0 + h - r)
        arc = [(c[0] + s * r * math.cos(q), y, c[1] + r * math.sin(q)) for q in a]
        tip = (s * w / 2, y, z0 + h)
        for p, q in zip(arc, arc[1:]):
            k.quiet += 1
            f = [(0, 1, 2)] if s > 0 else [(0, 2, 1)]
            k.add([p, tip, q], [tuple(f[0])[::1]], paint, 'paint')
            k.quiet -= 1


def passage(w, h, D, kind, zone, pace=1.):
    """what lies between two rooms: x across, y from -D/2 to D/2, z up from the floor. The leaf hangs in the middle."""
    k = Kit(int(w * 100 + h * 10 + D))
    k.zones, k.indoor = (), 1
    L = LOOK[zone]
    n = max(1, int(round(D / .9)))
    T = lines(-D / 2, D / 2, .8)
    O = oval(w, h)
    S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(O, axis=0).T))])

    def at(u, q):
        x, z = np.interp(q, S, O[:, 0]), np.interp(q, S, O[:, 1])
        e = .02
        dx, dz = np.interp(q + e, S, O[:, 0]) - np.interp(q - e, S, O[:, 0]), np.interp(q + e, S, O[:, 1]) - np.interp(q - e, S, O[:, 1])
        m = np.hypot(dx, dz) + 1e-9
        return np.stack([x, u, z], 1), np.stack([dz / m, np.zeros(len(u)), -dx / m], 1)
    plating(k, at, T, lines(0, S[-1], .7, [1.0, S[-1] - 1.0]), L['lo'] + L['hi'][:1], 5, snakes=.3, rise=(0, .012, .02), gap=.02)
    plating(k, flat(0, True), lines(-w / 2 - .06, w / 2 + .06, .6), T, ['#55504C', '#4B4644', '#5F5A55'], 6, rise=(0, .004), snakes=.2, kind='metal')
    for y in (-D / 2, D / 2):
        with k.push((0, y, 0), 0 if y < 0 else 180):
            rim(k, w, h, L['rib'], y=-.08, r=.15 if w < 5 else .3, second=L['line'])
            shoulders(k, w + .02, h + .02, 0, L['rib'], y=-.02)
    k.quiet += 1
    for y in np.linspace(-D / 2, D / 2, n + 1)[1:-1] if D > 1.5 else ():
        if abs(y) < .3:
            continue
        P = oval(w - .1, h - .05)
        sweep(k, np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]]), .06, L['rib'], up=(0, 1, 0), n=6, kind='paint')
    P = oval(w - .02, h - .02)
    for y in (-.17, .17):                                                     # the groove the leaves run in
        sweep(k, np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]]), .07, '#3A3638', up=(0, 1, 0), n=6, kind='dark')
    for s in (-1, 1):                                                         # a line of light over the threshold
        k.box((s * (w / 2 - .06), 0, 1.9), (.05, min(D * .3, .5), .28), WARM)
    k.quiet -= 1
    k.block((0, 0, -.2), (w, D, .4))
    k.block((0, 0, h + .2), (w + .8, D, .4))
    for s in (-1, 1):
        k.block((s * (w / 2 + .2), 0, h / 2), (.4, D, h))
    return k


def tunnel(k, w, h, y0, y1, look):
    """a passage without leaves, from y0 out to y1, where the wall of a room begins: walls, floor and the frame on the room's side"""
    T, O = lines(y0, y1, .8), oval(w, h)
    S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(O, axis=0).T))])

    def at(u, q):
        x, z = np.interp(q, S, O[:, 0]), np.interp(q, S, O[:, 1])
        dx, dz = np.interp(q + .02, S, O[:, 0]) - np.interp(q - .02, S, O[:, 0]), np.interp(q + .02, S, O[:, 1]) - np.interp(q - .02, S, O[:, 1])
        m = np.hypot(dx, dz) + 1e-9
        return np.stack([x, u, z], 1), np.stack([dz / m, np.zeros(len(u)), -dx / m], 1)
    plating(k, at, T, lines(0, S[-1], .7, [1.0, S[-1] - 1.0]), look['lo'] + look['hi'][:1], 5, snakes=.3, rise=(0, .012, .02), gap=.02)
    plating(k, flat(0, True), lines(-w / 2 - .06, w / 2 + .06, .6), T, ['#55504C', '#4B4644', '#5F5A55'], 6, rise=(0, .004), snakes=.2, kind='metal')
    with k.push((0, y1, 0), 180):
        rim(k, w, h, look['rib'], y=-.08, r=.15, second=look['line'])
        shoulders(k, w + .02, h + .02, 0, look['rib'], y=-.02)
    k.quiet += 1
    P = oval(w - .1, h - .05)
    sweep(k, np.column_stack([P[:, 0], np.full(len(P), (y0 + y1) / 2), P[:, 1]]), .06, look['rib'], up=(0, 1, 0), n=6, kind='paint')
    for s in (-1, 1):
        k.box((s * (w / 2 - .06), (y0 + y1) / 2, 1.9), (.05, .4, .28), WARM)
    k.quiet -= 1


def lift_gate(w, h):
    """the gate of a cargo way: one piece that goes up into the deck above. Steel sections riveted on five posts, a striped foot, two eyes to look through, the sign of the ship"""
    k = Kit(int(w * 77 + h * 13))
    k.zones, k.indoor = (), 1
    k.quiet += 1
    O = np.array(oval(w, h))
    R_ = O[O[:, 0] >= -1e-6]
    R_ = R_[np.argsort(R_[:, 1])]
    wide = lambda z: float(np.interp(z, R_[:, 1], R_[:, 0]))
    foot, n = .62, max(3, int(round((h - .62) / 1.15)))
    Z = [0, foot] + [foot + (h - foot) * (i + 1) / n for i in range(n)]
    C = ('#5F7378', '#6B7F80', '#586A70')

    def plate(z0, z1, y, t, c, inset=0., kind='metal'):
        q = np.linspace(z0, z1, 7)
        P = [(wide(z) - inset, y, z) for z in q] + [(-wide(z) + inset, y, z) for z in q[::-1]]
        P = [p for i, p in enumerate(P) if i == 0 or math.dist(p, P[i - 1]) > 1e-4]
        k.add(P, [tuple(range(len(P)))[::1 if t < 0 else -1]], c, kind)
    for i, (a, b) in enumerate(zip(Z, Z[1:])):
        for t in (-1, 1):
            plate(a, b, t * .07, t, '#33363A', kind='dark')                     # what one sees in the joints
            if i:
                plate(a + .035, b - .035, t * .085, t, C[(i * 2 + (t > 0)) % 3], .05)
    q = np.linspace(0, h, 25)                                                 # its edge all round
    for s in (-1, 1):
        for a, b in zip(q, q[1:]):
            F = [(s * wide(a), -.07, a), (s * wide(b), -.07, b), (s * wide(b), .07, b), (s * wide(a), .07, a)]
            k.add(F, [(0, 1, 2, 3)[::-1] if s > 0 else (0, 1, 2, 3)], '#4B4644', 'dark')
    k.box((0, 0, .03), (w, .16, .06), SOOT, 'dark')                           # rubber where it meets the floor
    if w < 5:
        k.box((0, 0, -.12), (w, .12, .28), SOOT, 'dark')                      # behind an outside hatch the way goes down at once
    for t in (-1, 1):
        y = t * .09
        m = int(w / .42)                                                      # yellow and black across the foot
        for i in range(-1, m + 1):
            x0, d = -w / 2 + w * i / m, w / m
            P = [(x0, .08), (x0 + d / 2, .08), (x0 + d / 2 + .34, foot - .04), (x0 + .34, foot - .04)]
            P = [(max(-w / 2 + .04, min(w / 2 - .04, x)), z) for x, z in P]
            if P[1][0] - P[0][0] > .01 or P[2][0] - P[3][0] > .01:
                k.add([(x, y, z) for x, z in P], [(0, 1, 2, 3)[::1 if t < 0 else -1]], '#D9A93A', 'paint')
        k.box((0, t * .13, foot), (2 * wide(foot) - .06, .12, .10), IRON_, 'metal')
        for i, z in enumerate(Z[2:-1]):                                       # ribs along the joints
            k.box((0, t * .11, z), (2 * wide(z) - .10, .07, .08), '#7E8C86', 'metal')
        for x in np.linspace(-w * .40, w * .40, 5 if w > 5 else 3 if w > 2.5 else 2):      # the posts, with bolts
            top = h - .12
            while wide(top) < abs(x) + .14 and top > 1:
                top -= .05
            k.box((float(x), t * .13, (foot + top) / 2), (.20, .10, top - foot), '#7E5A58', 'metal')
            for z in np.arange(foot + .30, top - .1, .57):
                if abs(x) < .1 and abs(z - h * .56) < min(w, h) * .155 + .06:
                    continue                                                  # there the sign sits
                k.lathe([(.040, 0), (.040, .025), (.015, .04)], BRASS, (float(x), t * .18, float(z)), 8, (0, t, 0), 'metal')
        for s in (-1, 1) if w > 2.5 else (0,):                                # two eyes at the height of a head
            c = (s * w * (.30 if w > 5 else .20), t * .09, 1.72)
            k.lathe([(.27, 0), (.27, .07), (.21, .10), (.20, .04)], BRASS, c, 22, (0, t, 0), 'metal', cap=False), k.lathe([(.21, .035), (.004, .036)], '#2E4A55', c, 22, (0, t, 0), 'dark', cap=False)
            for i in range(6):
                a = TAU * i / 6
                k.lathe([(.022, 0), (.022, .02)], IRON_, (c[0] + math.cos(a) * .24, t * .165, c[2] + math.sin(a) * .24), 6, (0, t, 0), 'metal')
        if w < 5:                                                             # the smaller hatches: a wheel that draws their bolts
            c = (0, t * .24, 1.12)
            k.ring(c, .24, .025, REDS, (0, 1, 0), 24, 6), k.cyl((0, t * .07, 1.12), (0, t * .25, 1.12), .045, 'bronze', n=9)
            for i in range(3):
                a = PI * i / 3 + .3
                k.cyl((-math.cos(a) * .24, t * .24, 1.12 - math.sin(a) * .24), (math.cos(a) * .24, t * .24, 1.12 + math.sin(a) * .24), .016, REDS, n=5)
            continue
        c = (0, t * .185, h * .56)                                             # the sign: a red ring about a pale eye
        r = min(w, h) * .155
        k.lathe([(r, 0), (r, .02), (r * .66, .021)], REDS, c, 32, (0, t, 0), 'paint', cap=False), k.lathe([(r * .66, .021), (.004, .022)], '#E8DDBE', c, 32, (0, t, 0), 'paint', cap=False)
        k.ring(c, r * 1.03, .035, IRON_, (0, 1, 0), 32, 6, 'metal')
        for s in (-1, 1):                                                     # grips for whoever must lift it by hand
            k.cyl((s * w * .10 - .22, t * .24, foot + .32), (s * w * .10 + .22, t * .24, foot + .32), .025, BRASS, n=7)
            for q in (-1, 1):
                k.cyl((s * w * .10 + q * .20, t * .07, foot + .32), (s * w * .10 + q * .20, t * .24, foot + .32), .02, BRASS, n=6)
    k.quiet -= 1
    k.block((0, 0, h / 2), (w, .2, h))
    return k


def floor_hatch(w):
    """the lid of the hatch in the belly: ribs crosswise, a ring to pull on, a yellow edge. Its middle at 0"""
    k = Kit(int(w * 91))
    k.zones, k.indoor = (), 1
    k.quiet += 1
    k.box((0, 0, 0), (w + .04, w + .04, .14), '#4B4644', 'dark')
    for t in (-1, 1):
        for i in range(4):
            for j in range(4):
                q = (w - .16) / 4
                k.box(((i - 1.5) * q, (j - 1.5) * q, t * .075), (q - .03, q - .03, .03), ('#6B6660', '#75706A', '#7E7973')[(i * 2 + j) % 3], 'metal')
        for s in (-1, 1):
            k.box((s * (w / 2 - .04), 0, t * .08), (.07, w, .025), '#D9A93A', 'paint'), k.box((0, s * (w / 2 - .04), t * .08), (w - .15, .07, .025), '#D9A93A', 'paint')
        k.ring((0, 0, t * .105), .13, .02, BRASS, (0, 0, 1), 20, 6, 'metal'), k.box((0, .13, t * .10), (.12, .06, .04), IRON_, 'metal')
    k.quiet -= 1
    return k


def lift_gate_small(l):
    """the gate at a stop of a lift, 1.2 m high, its middle at 0: a lattice of steel under a red rail. It sinks into the floor while the lift is there"""
    k = Kit(int(l * 31))
    k.zones, k.indoor = (), 1
    k.quiet += 1
    W = l / 2 + .02
    k.box((0, 0, .56), (2 * W, .07, .08), REDS, 'paint'), k.box((0, 0, -.52), (2 * W, .06, .16), '#D9A93A', 'paint'), k.box((0, 0, .05), (2 * W, .035, .05), '#6E6A64', 'metal')
    n = max(4, int(round(2 * W / .42)))
    for i in range(n + 1):
        x = -W + .03 + (2 * W - .06) * i / n
        k.box((x, 0, .02), (.045, .045, 1.0), '#6E6A64', 'metal')
    for i in range(n):
        a, b = -W + .03 + (2 * W - .06) * i / n, -W + .03 + (2 * W - .06) * (i + 1) / n
        for z0, z1 in ((-.44, .03), (.07, .52)):
            k.cyl((a, .012, z0), (b, .012, z1), .013, STEEL_, n=5), k.cyl((a, -.012, z1), (b, -.012, z0), .013, STEEL_, n=5)
    for i in range(int(2 * W / .24)):                                         # black across the yellow foot
        x = -W + .08 + i * .24
        for t in (-1, 1):
            P = [(x, -.59), (x + .10, -.59), (x + .19, -.45), (x + .09, -.45)]
            if P[2][0] < W:
                k.add([(p, t * .032, z) for p, z in P], [(0, 1, 2, 3)[::1 if t < 0 else -1]], SOOT, 'dark')
    k.quiet -= 1
    return k


def leaf(w, h, kind, side):
    """one half of a door, shut: its inner edge at x = 0, reaching to side * w/2. Two for each door; safes and vaults have one round leaf on a hinge (side 0)."""
    k = Kit(int(w * 77 + h * 13))
    k.zones, k.indoor = (), 1
    k.quiet += 1
    if side == 0:                                                             # the door of a vault: a wheel, bolts all round
        A, B = ('#8E8B84', '#6F6C68') if kind == 'vault' else (BRASS, '#7E2B27')
        P = [(x, z) for x, z in oval(w, h)]
        n = len(P)
        Q = [(x, y, z) for y in (-.16, .16) for x, z in P]
        k.add(Q, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)], B, 'metal')
        for y in (-1, 1):
            c = (0, y * .16, h * .5)
            R = min(w, h) * .40
            k.lathe([(R, 0), (R, .05), (R * .86, .09), (R * .84, .05), (R * .30, .05), (R * .28, .14), (.02, .16)], A, c, 28, (0, y, 0), 'metal')
            k.ring((0, y * .36, h * .5), R * .42, .035, REDS if kind == 'safe' else 'bronze', (0, 1, 0), 24, 6)
            for i in range(5):
                a = TAU * i / 5
                k.cyl((0, y * .36, h * .5), (R * .42 * math.cos(a), y * .36, h * .5 + R * .42 * math.sin(a)), .024, 'bronze', n=6)
            k.cyl((0, y * .2, h * .5), (0, y * .40, h * .5), .07, 'bronze', n=10)
            for i in range(14):
                a = TAU * i / 14
                k.lathe([(.05, 0), (.05, .03), (.02, .045)], 'bronze', (R * .93 * math.cos(a), y * .20, h * .5 + R * .93 * math.sin(a)), 8, (0, y, 0))
        k.quiet -= 1
        k.block((0, 0, h / 2), (w, .34, h))
        return k
    # two halves that meet in a line which winds like the teeth of a cog
    s = side
    z = np.linspace(0, h, 9)
    edge = np.array([0, 0, .16, .16, -.12, -.12, .10, .10, 0]) * min(1, w / 2.4) * s * (1 if s > 0 else -1)
    O = oval(w, h)
    half = O[O[:, 0] * s >= -1e-6]
    if s < 0:
        half = half[np.argsort(half[:, 1])]
    else:
        half = half[np.argsort(half[:, 1])]
    step = []
    for i in range(1, 9):
        step += [(edge[i], z[i - 1]), (edge[i], z[i])]
    mid = [(x, q) for x, q in step]
    out = [(x, q) for x, q in half]
    poly = mid + out[::-1]                                                    # up the middle, down the outer edge
    A = {'gate': ('#5F6E72', '#7E5A58'), 'slide': ('#7E9088', '#A38B5C')}.get(kind, ('#7E9088', '#A38B5C'))
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    n = len(poly)
    tri = tessellate_polygon([[Vector((x, q, 0)) for x, q in poly]])
    for y, t in ((-.07, 1), (.07, -1)):
        F = []
        for a, b, c in tri:
            p, q, r = (np.array(poly[i]) for i in (a, b, c))
            ccw = np.cross(q - p, r - p) > 0
            F.append((a, b, c) if ccw == (t > 0) else (c, b, a))
        k.add([(x, y, q) for x, q in poly], F, A[0], 'metal')
    turn = sum((poly[(i + 1) % n][0] - poly[i][0]) * (poly[(i + 1) % n][1] + poly[i][1]) for i in range(n)) > 0      # clockwise in x, z
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    k.add([(x, -.07, q) for x, q in poly] + [(x, .07, q) for x, q in poly], F if turn else [f[::-1] for f in F], '#4B4644', 'dark')
    W2 = w / 2
    for y, t in ((-.07, -1), (.07, 1)):
        for a, b, zz, hh, c in ((.24, .86, .22, h * .30, A[1]), (.24, .80, h * .40, h * .16, '#4E6A78'), (.24, .72, h * .62, h * .24, A[1])):
            x0, x1 = s * a * W2 / 1.0, s * b * W2
            k.box(((x0 + x1) / 2, y + t * .012, zz + hh / 2), (abs(x1 - x0), .03, hh), c, 'paint')
        if kind == 'gate':
            for q in np.arange(.5, h - .4, .9):
                k.cyl((s * .30, y + t * .05, q), (s * W2 * .92, y + t * .05, q + .25), .05, 'bronze', n=6)
        else:
            k.lathe([(.11, 0), (.11, .03), (.05, .05)], 'bronze', (s * .30, y, 1.08), 10, (0, t, 0))
    k.quiet -= 1
    k.block((s * W2 / 2, 0, h / 2), (W2, .2, h))
    return k


def window(k, w, h, z0, look, D=1.6, round_=False, bars=True, flare=.25):
    """an eye in the ship: a socket through the wall to the hull, in the frame of the wall, its middle at x = 0. D: how deep"""
    e = np.linspace(0, TAU, 29)
    f = lambda a, q, s=2.6: math.copysign(abs(q) ** (2 / s), q)
    line = lambda gx, gz: np.array([((w / 2 + gx) * f(0, math.cos(t)), z0 + h / 2 + (h / 2 + gz) * f(0, math.sin(t))) for t in e])
    A, B = line(.0, .0), line(flare, flare)
    P0, P1 = np.column_stack([A[:, 0], np.full(29, -.02), A[:, 1]]), np.column_stack([B[:, 0], np.full(29, D), B[:, 1]])
    G = [P0 + (P1 - P0) * t for t in np.linspace(0, 1, 4)]
    for a, b, c in zip(G, G[1:], (look['lo'][0], look['lo'][1], '#4B5A66')):
        quads(k, np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1), c)          # seen from inside the socket
    # between the round eye and the square hole of the wall
    sq = np.array([(np.clip((w / 2 + .001) * 1.6 * math.cos(t), -w / 2, w / 2), z0 + h / 2 + np.clip((h / 2) * 1.6 * math.sin(t), -h / 2, h / 2)) for t in e])
    S = np.column_stack([sq[:, 0], np.full(29, -.03), sq[:, 1]])
    quads(k, np.stack([P0[:-1], S[:-1], S[1:], P0[1:]], 1), look['rib'])
    C = line(.05, .05)
    sweep(k, np.column_stack([C[:, 0], np.full(29, -.08), C[:, 1]]), .11, look['rib'], up=(0, 1, 0), n=8, kind='paint', cap=False)
    k.quiet += 1
    if bars:
        y = min(.35, D * .4)
        gx = flare * y / D
        m = max(1, int(w / 1.5))
        for i in range(1, m):
            x = -w / 2 + w * i / m
            q = (h / 2 + gx) * (1 - abs(2 * x / (w + 2 * gx)) ** 2.6) ** (1 / 2.6)
            k.box((x, y, z0 + h / 2), (.07, .09, 2 * q), '#4B4644', 'dark')
        q = (w / 2 + gx)
        k.box((0, y, z0 + h * .5), (2 * q, .09, .07), '#4B4644', 'dark')
        E = line(gx, gx)
        sweep(k, np.column_stack([E[:, 0], np.full(29, y), E[:, 1]]), .07, '#4B4644', up=(0, 1, 0), n=6, kind='dark', cap=False)
    k.quiet -= 1
    k.block((0, .45, z0 + h / 2), (w + .4, .1, h + .4))


# ---------------------------------------------------------------------------------------------- arches across a room
def arch(k, a, b, z, h, paint, drop, r=.2, n=15, power=2.):
    """a bone from a to b under the ceiling (z + h): highest in the middle, drop lower at both ends"""
    a, b = np.array([*a, 0.]), np.array([*b, 0.])
    t = np.linspace(0, 1, n)
    P = a + (b - a) * t[:, None]
    P[:, 2] = z + h - .02 - r - drop * np.abs(2 * t - 1) ** power
    d = (b - a) / np.linalg.norm(b - a)
    sweep(k, P, r * (.85 + .35 * np.abs(2 * t - 1) ** 2), paint, up=(d[1], -d[0], 0), n=8, kind='paint', flat=1.3)


def glyph(k, c, s, seed, paint=REDS, y=-.05):
    """one of the great red signs of the hull, on a wall: c (x, z) its middle, s how high"""
    r = np.random.default_rng(int(seed))
    t = s * .11
    x, z = c
    R = s / 2 - t
    side = np.array(hexrgb(paint)) * .55

    def arc(o, q, a0, a1):
        return [(x + o[0] * R + q * R * math.cos(e), z + o[1] * R + q * R * math.sin(e)) for e in np.radians(np.linspace(a0, a1, max(6, int(abs(a1 - a0) / 9))))]

    def band(P, w0=1., w1=1.):
        """a brush stroke along points of the wall; its ends may be thinner"""
        P = np.array([p for i, p in enumerate(P) if not i or math.dist(p, P[i - 1]) > 1e-4])
        d = np.diff(P, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        closed = math.dist(P[0], P[-1]) < 1e-3
        a = np.concatenate([[d[-1] if closed else d[0]], d])
        b = np.concatenate([d, [d[0] if closed else d[-1]]])
        n = np.stack([-(a + b)[:, 1], (a + b)[:, 0]], 1)
        n /= np.maximum((n * np.stack([-a[:, 1], a[:, 0]], 1)).sum(1), .5)[:, None]
        q = np.linspace(0, 1, len(P))
        w = t * np.interp(q, [0, .25, .75, 1], [w0, 1, 1, w1])[:, None]
        A, B = P - n * w, P + n * w
        f = lambda Q, yy: np.column_stack([Q[:, 0], np.full(len(Q), yy), Q[:, 1]])
        F, G = (f(A, y), f(B, y)), (f(A, y + .06), f(B, y + .06))
        quads(k, np.stack([F[0][:-1], F[0][1:], F[1][1:], F[1][:-1]], 1), paint)
        quads(k, np.stack([G[0][:-1], G[0][1:], F[0][1:], F[0][:-1]], 1), side), quads(k, np.stack([F[1][:-1], F[1][1:], G[1][1:], G[1][:-1]], 1), side)
        if not closed:
            quads(k, [[F[0][0], F[1][0], G[1][0], G[0][0]], [F[1][-1], F[0][-1], G[0][-1], G[1][-1]]], side)

    def disc(o, q):
        k.lathe([(q * R, 0), (q * R, .06)], paint, (x + o[0] * R, y + .06, z + o[1] * R), 20, (0, -1, 0))
    kind = int(r.integers(0, 6))
    if kind == 0:                                                             # an eye
        band(arc((0, 0), 1, 0, 360)), disc((0, 0), .40)
    elif kind == 1:                                                           # an insect with two feelers
        band(arc((0, -.25), .72, 200, 520), .5, .5), band(arc((-.62, .95), .55, -90, 40), 1, .3), band(arc((.62, .95), .55, 270, 140), 1, .3)
    elif kind == 2:                                                           # a snail
        P = [((.18 + .82 * q) * math.cos(-q * 9.4), (.18 + .82 * q) * math.sin(-q * 9.4)) for q in np.linspace(0, 1, 52)]
        band([(x + u * R, z + v * R) for u, v in P], .5, .3)
    elif kind == 3:                                                           # a moon under a beam
        band([(x - R * 1.1, z + R * .95), (x + R * 1.1, z + R * .95)]), band(arc((0, .05), .85, 185, 355), .3, .3), disc((0, .1), .26)
    elif kind == 4:                                                           # a wave
        band(arc((-.52, 0), .52, 170, 0) + arc((.52, 0), .52, 180, 360)[1:], .4, .4), disc((-.52, -.45), .22), disc((.52, .45), .22)
    else:                                                                     # an open hand
        band(arc((0, 0), 1, 40, 320), .4, .4), band([(x - R * .2, z), (x + R * 1.15, z)], .6, 1)


# ---------------------------------------------------------------------------------------------- stairs, lifts, ladders, vents
def sides(b):
    """the four walls of a box: where each begins, how it is turned (x along it, the room at -y), how long it is"""
    x0, y0, x1, y1 = b
    return {'y+': ((x0, y1), 0, x1 - x0), 'y-': ((x1, y0), 180, x1 - x0), 'x+': ((x1, y1), -90, y1 - y0), 'x-': ((x0, y0), 90, y1 - y0)}


def side_of(b, x, y):
    return min((abs(y - b[3]), 'y+'), (abs(y - b[1]), 'y-'), (abs(x - b[2]), 'x+'), (abs(x - b[0]), 'x-'))[1]


def along(b, q, x, y):
    return {'y+': x - b[0], 'y-': b[2] - x, 'x+': b[3] - y, 'x-': y - b[1]}[q]


def carve(k, lo, hi):
    """takes everything that lies in a box out of what has been drawn so far; a face that reaches over its edge is cut there"""
    P = np.concatenate(k.v)
    lo, hi = np.array(lo, float), np.array(hi, float)
    k.v = [P]                                                                 # the points one after the other, as the faces count them
    new, n = [], len(P)
    F, C, UV, W_, Z_, B_ = [], [], [], [], [], []
    for f, c, u, w, z, b in zip(k.f, k.c, k.uv, k.wid, k.wsz, k.big):
        q = P[list(f)]
        if (q.max(0) <= lo).any() or (q.min(0) >= hi).any():
            F.append(f), C.append(c), UV.append(u), W_.append(w), Z_.append(z), B_.append(b)
            continue
        if (q.min(0) >= lo).all() and (q.max(0) <= hi).all():
            continue
        rest, out = q, []                                                     # what is left of the face lies in the box on every side looked at so far
        for i in range(3):
            for g, e in ((1, lo[i]), (-1, hi[i])):
                d = (rest[:, i] - e) * g                                      # > 0: still inside
                A, Z = [], []
                for a, b_, da, db in zip(rest, np.roll(rest, -1, 0), d, np.roll(d, -1)):
                    (A if da >= 0 else Z).append(a)
                    if da * db < 0:
                        m = a + (b_ - a) * da / (da - db)
                        A.append(m), Z.append(m)
                if len(Z) > 2:
                    out.append(np.array(Z))
                rest = np.array(A)
                if len(rest) < 3:
                    break
            if len(rest) < 3:
                break
        for o in ([q] if len(rest) < 3 else out):
            F.append(tuple(range(n, n + len(o)))), C.append(c), UV.append(None if len(rest) >= 3 else u), W_.append(w), Z_.append(z), B_.append(b)
            new.append(o)
            n += len(o)
    P = np.concatenate([P] + new)
    use = np.zeros(n, bool)
    for f in F:
        use[list(f)] = True
    at = np.cumsum(use) - 1                                                   # points no face needs any more go
    k.v = [P[use]]
    k.f, k.c, k.uv, k.wid, k.wsz, k.big, k.n = [tuple(int(at[i]) for i in f) for f in F], C, UV, W_, Z_, B_, int(use.sum())


def outer(k, s, q, L, zb, H, rooms):
    """the outer wall of a stair house as a wall of the rooms it stands in: foot, two colours with a line between, ribs, a cornice, a lamp and a sign by the door.
    Frame of the wall from inside; the rooms lie at +y, .3 off"""
    sinks = []
    for r, look in rooms:
        f = r['z'] - zb                                                       # its floor and its ceiling, from the foot of the house
        c = min(f + r['h'], s['top'] - zb + .5)
        D = [e for e in H if f - .5 < e[2] < f + 1.]
        g = r['h'] > 7.5
        rr = .16 if not g else .22
        B = [u for u in np.linspace(0, L, max(1, int(round(L / 3.1))) + 1)[1:-1]]
        for a, b, *_ in D:                                                    # a rib stands beside a door, not in it
            B = [(a - .55 if u < (a + b) / 2 else b + .55) if a - .5 < u < b + .5 else u for u in B]
        B = [u for i, u in enumerate(sorted(B)) if .8 < u < L - .8]
        B = [u for i, u in enumerate(B) if i == 0 or u - B[i - 1] > 1.]
        k.quiet += 1
        for u in B + [-.3, L + .3]:
            end = u < 0 or u > L
            y = .30 if end else .36
            sweep(k, [(u, y, max(f, 0) + .02), (u, y, (max(f, 0) + c) / 2), (u, y, c)], [rr * 1.25, rr, rr * .8], look['rib'], up=(1, 0, 0), n=8, kind='paint')
            k.box((u, y + .03, max(f, 0) + .14), (rr * 2.9, rr * 2.4 if end else .34, .28), '#55504C')
        for z in ([c - .10] if c < f + r['h'] - .02 or not g else []) + ([c - .10] if g else []):
            sweep(k, [(-.3, .34, z), (L / 2, .34, z), (L + .3, .34, z)], .13, look['rib'], up=(0, 1, 0), n=8, kind='paint')
        k.quiet -= 1
        for a, b, d0, d1 in D:
            u = b + .42 if b + .9 < L else a - .42                            # the sign: steps and an arrow
            if .3 < u < L - .3:
                z = d0 + 1.75
                k.box((u, .37, z), (.52, .05, .52), '#2F4E8C', 'paint'), k.box((u, .362, z), (.58, .04, .58), 'cream')
                for i in range(4):
                    k.box((u + .15 - i * .10, .40, z - .16 + i * .045), (.10, .012, .09 + i * .09), 'cream')
                k.box((u + .10, .40, z + .15), (.05, .012, .12), 'cream', R=rot(0, 45)), k.box((u + .06, .40, z + .17), (.13, .012, .04), 'cream')
            m = (a + b) / 2
            if d1 + .5 < c:                                                   # a lamp over the door
                k.lathe([(.10, 0), (.12, .05), (.05, .09)], 'bronze', (m, .33, d1 + .34), 10, (0, 1, 0)), k.cyl((m, .36, d1 + .34), (m, .52, d1 + .30), .02, 'bronze', n=6)
                k.lathe([(.03, 0), (.11, .06), (.12, .14), (.02, .24)], WARM, (m, .52, d1 + .14), 12, kind='lamp'), k.ring((m, .52, d1 + .22), .135, .012, BRASS, n=14, m=5)
        if not D and L > 5:                                                   # a long wall without a door: pipes with a valve, and a lamp
            w = sorted([0.] + B + [L])
            j = max(range(len(w) - 1), key=lambda i: w[i + 1] - w[i])
            m = (w[j] + w[j + 1]) / 2
            for i, (o, t) in enumerate(((-.16, .055), (.02, .04), (.17, .05))):
                k.cyl((m + o + .7, .40, max(f, 0) + .02), (m + o + .7, .40, c - .1), t, (look['pipe'], '#6E7F78', look['pipe'])[i], n=8, cap=False)
                for z in np.arange(max(f, 0) + .5 + .2 * i, c - .4, 1.4):
                    k.flange((m + o + .7, .40, z), (0, 0, 1), t * 1.5, 'bronze' if i != 1 else 'steel', 8)
            k.ring((m + .54, .52, max(f, 0) + 1.25), .13, .018, REDS, (0, 1, 0), 16, 6), k.cyl((m + .54, .40, max(f, 0) + 1.25), (m + .54, .53, max(f, 0) + 1.25), .016, 'steel', n=6)
            z = max(f, 0) + 1.75
            k.box((m - .45, .355, z), (1.1, .05, .74), '#8A6240'), k.box((m - .45, .38, z), (1.0, .012, .64), '#3F5A48')      # a board with papers
            for i, (x, y_, p) in enumerate(((-.30, .08, 'paper'), (.02, -.06, '#F1ECDF'), (.30, .05, '#E6C9A0'))):
                k.box((m - .45 + x, .392, z + y_), (.24, .008, .32), p, R=rot(0, (-4, 3, 6)[i]))


def stair_house(s, rooms=None):
    """a stair of its own: walls inside and outside, landings, two flights side by side along X"""
    k = Kit(len(s['id']) * 31 + 7)
    k.zones, k.indoor = (), 1
    x0, y0, x1, y1 = s['box']
    zb, top = s['floors'][0], s['top']
    h = top - zb
    look = dict(LOOK['Works'], lo=['#6F7F7C', '#7A8A86', '#657572'], hi=['#C9C3AE', '#BFB9A3', '#D1CCB8'], rib=BONE)
    S = sides(s['box'])
    holes, far_ = {q: [] for q in S}, {}
    for d in s['doors']:
        x, y, z = d['from']
        w = side_of(s['box'], x, y)
        u = along(s['box'], w, x, y)
        holes[w].append((u - d['w'] / 2, u + d['w'] / 2, z - zb, z - zb + d['h']))
        far_[(w, round(u, 2), round(z - zb, 2))] = math.dist(d['from'][:2], d['to'][:2])
    for q, ((ox, oy), yaw, L) in S.items():
        with k.push((ox, oy, zb), yaw):
            H = holes[q]
            U, R = lines(0, L, .9, [a for e in H for a in e[:2]]), lines(0, h, .75, [a for e in H for a in e[2:]] + [f - zb + 1.4 for f in s['floors']])
            plane = lambda y, n: (lambda u, w: (np.stack([u, np.full(len(u), y), w], 1), np.broadcast_to([0., n, 0.], (len(u), 3)).copy()))
            tone = lambda w: look['lo'] if any(-.1 < w - (f - zb) < 1.4 for f in s['floors']) else look['hi']
            plating(k, plane(0, -1), U, R, look['hi'], 11 + L, H, tone=tone, snakes=.4)
            U = lines(-.3, L + .3, .9, [a for e in H for a in e[:2]])
            near_ = (rooms or {}).get(q, [])
            cut = [a for e in H for a in e[2:]]
            Z = sorted({0., h} | {round(r_['z'] - zb + d, 3) for r_, _ in near_ for d in (0, .34, 1.38, 1.52, r_['h']) if .02 < r_['z'] - zb + d < h - .02})

            def skin(w, near_=near_):
                for r_, l_ in near_:
                    d = w + zb - r_['z']
                    if 0 < d < r_['h']:
                        return ['#4B4644', '#544E4B'] if d < .34 else l_['lo'] if d < 1.38 else [l_['line']] if d < 1.52 else l_['hi']
                return ['#6E8088', '#64757E', '#7A8C92']
            for i, (a, b) in enumerate(zip(Z, Z[1:])):                       # each colour a sheet of its own, so that no plate grows from one into the next
                plating(k, plane(.3, 1), U, lines(a, b, .75, cut, .02), skin((a + b) / 2), 17 + L + i, H, snakes=.45, rise=(0, .012, .026) if b - a > .4 else (.02,))
            outer(k, s, q, L, zb, H, near_)
            for a, b, c, d in H:
                with k.push(((a + b) / 2, 0, c)):
                    rim(k, b - a, d - c, BONE, r=.1, y=-.05)
                    with k.push((0, .3, 0), 180):
                        rim(k, b - a, d - c, BONE, r=.13, y=-.05, second=REDS)
                    P = oval(b - a, d - c)
                    A = np.column_stack([P[:, 0], np.full(len(P), -.02), P[:, 1]])
                    quads(k, np.stack([A[:-1], A[1:], A[1:] + [0, .34, 0], A[:-1] + [0, .34, 0]], 1)[:, ::-1], '#5F6A66')
                    shoulders(k, b - a, d - c, 0, BONE, y=-.03)
                    with k.push((0, .3, 0), 180):
                        shoulders(k, b - a, d - c, 0, BONE, y=-.03)
                    k.box(((0), .13, -.02), (b - a + .2, .40, .04), '#55504C', 'metal')      # the threshold
                    D = far_[(q, round((a + b) / 2, 2), round(c, 2))]
                    if D > .5:                                               # the room lies further off: a short passage goes over to it
                        tunnel(k, b - a, d - c, .3, D, look)
    # the lid
    plating(k, flat(top, False), lines(x0, x1, 1.2), lines(y0, y1, 1.2), look['hi'], 5, rise=(0, .03))
    k.quiet += 1
    k.rbox(((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0 + .6, y1 - y0 + .6), .5, top + .02, top + .5, '#5F7E78', .3, solid=False)
    k.quiet -= 1
    k.block(((x0 + x1) / 2, (y0 + y1) / 2, top + .25), (x1 - x0 + .6, y1 - y0 + .6, .5))
    near, far = (x1, x0) if s['flip'] else (x0, x1)
    o = 1 if far > near else -1
    land = 1.8
    run = abs(x1 - x0) - 2 * land
    ym = (y0 + y1) / 2
    lanes = (y0 + 1.6, y1 - 1.6)
    # landings: at every floor and between the flights
    def slab(xa, xb, ya, yb, z):
        a, b = min(xa, xb), max(xa, xb)
        k.quiet += 1
        k.box(((a + b) / 2, (ya + yb) / 2, z - .09), (b - a, yb - ya, .18), '#6B6660', 'metal')
        k.quiet -= 1
        k.block(((a + b) / 2, (ya + yb) / 2, z - .1), (b - a, yb - ya, .2))
        plating(k, flat(z + .004, True), lines(a, b, .6), lines(ya, yb, .6), ['#75706A', '#6B6660', '#7E7973'], int(z * 10) % 97, rise=(0,), snakes=.2, kind='metal', sink=.004)
    zs = [s['flights'][0][0]] + [f[1] for f in s['flights']]
    for i, z in enumerate(zs):
        a = near if i % 2 == 0 else far
        slab(a, a + (o if i % 2 == 0 else -o) * land, y0, y1, z)
    if True:                                                                  # the ground floor goes all the way under the first flight
        slab(near + o * land, far, y0, y1, zs[0])
    for i, (a, b) in enumerate(s['flights']):
        up = 1 if i % 2 == 0 else -1
        x = (near + o * land) if i % 2 == 0 else (far - o * land)
        y = lanes[i % 2]
        yaw = -90 if o * up > 0 else 90                                      # the flight climbs along +y of its own frame
        k.stairs((x, y, a), yaw, 2.35, b - a, run, '#8B857B', '#5D6A68')
        e = x + o * up * run
        for q in (-1.28, 1.28):                                               # a hand rail along both sides
            yy = y + q
            if (q < 0) == (i % 2 == 0) and abs(yy - y0) < .5 or abs(yy - y1) < .5:
                continue
            k.quiet += 1
            sweep(k, [(x, yy, a + 1.0), ((x + e) / 2, yy, (a + b) / 2 + 1.0), (e, yy, b + 1.0)], .045, BRASS, n=7)
            for t in np.linspace(.04, .96, 6):
                k.cyl((x + (e - x) * t, yy, a + (b - a) * t + .1), (x + (e - x) * t, yy, a + (b - a) * t + 1.0), .025, 'charcoal', n=5)
            k.quiet -= 1
            k.hull([(X, yy + d, Z + dz) for X, Z in ((x, a), (e, b)) for d in (-.04, .04) for dz in (.1, 1.0)])
    # the last landing is railed towards the shaft
    zt = zs[-1]
    a = near + o * land if len(zs) % 2 else far - o * land
    k.rail([(a, lanes[0] - 1.3 if len(zs) % 2 else lanes[0] - 1.3, zt), (a, lanes[0] + 1.3, zt)], 1.0)
    for z in s['floors']:
        k.quiet += 1
        k.lathe([(.22, 0), (.20, -.08), (.12, -.14)], WARM, ((x0 + x1) / 2, ym, z + 3.0), 14)
        k.cyl(((x0 + x1) / 2, ym, z + 3.0), ((x0 + x1) / 2, ym, min(z + 3.35, top)), .02, 'charcoal', n=5)
        for q in (y0 + .06, y1 - .06):
            k.box(((x0 + x1) / 2, q, z + 2.2), (.7, .08, .16), WARM)
        k.quiet -= 1
    return k


def ladder(l, walls=()):
    """rungs from one floor to the next, the well they go up in, and a rail round the hole above"""
    k = Kit(int(l['at'][0]) + 300)
    k.zones, k.indoor = (), 1
    (x, y), (z0, z1) = l['at'], l['z']
    with k.push((x, y, 0), l['yaw']):                                        # one climbs looking along +x
        k.quiet += 1
        for s in (-.24, .24):
            k.cyl((.30, s, z0), (.30, s, z1 + 1.15), .036, BRASS, n=8), k.ball((.30, s, z1 + 1.15), .05, BRASS, 8, 6, 'metal')
            k.box((.30, s, z0 + .015), (.16, .13, .03), IRON_, 'metal'), k.lathe([(.055, 0), (.055, .10), (.04, .12)], IRON_, (.30, s, z0 + .03), 9, kind='metal')      # its feet
        for z in np.arange(z0 + .3, z1 + .02, .3):
            k.cyl((.30, -.24, z), (.30, .24, z), .02, 'steel', n=6)
        for z in [q - .10 for q in l.get('stops', ())] + [z1 - .10]:          # held by the edge of every floor it goes through
            k.box((.42, 0, z), (.26, .62, .035), IRON_, 'metal')
            for s in (-.24, .24):
                k.lathe([(.055, -.03), (.055, .03)], IRON_, (.30, s, z), 8, kind='metal')
        for a, b, d in walls:                                                 # and by the wall, where there is one within reach
            for z in np.arange(max(a, z0) + 1.2, min(b, z1) - .5, 2.4):
                for s in (-.24, .24):
                    k.cyl((.30, s, z), (d + .04, s, z), .02, IRON_, n=6), k.box((d - .02, s, z), (.03, .12, .12), IRON_, 'metal')
        if not any(b - a > (z1 - z0) * .5 for a, b, _ in walls):             # free in the room: two stays from the floor to the first deck
            t = min([q for q in l.get('stops', ()) if q > z0 + 1] + [z1]) - .10
            for s in (-.24, .24):
                sweep(k, [(.95, s * 1.6, z0 + .02), (.62, s * 1.25, z0 + (t - z0) * .45), (.46, s * 1.1, t)], .032, IRON_, n=7)
                k.box((.95, s * 1.6, z0 + .015), (.18, .14, .03), IRON_, 'metal')
                for f in (.25, .5, .75):
                    z, x = z0 + (t - z0) * f, .95 - .49 * min(1, f * 1.4)
                    k.cyl((.30, s, z), (x, s * (1.6 - .5 * f), z), .016, IRON_, n=5)
        k.quiet -= 1
    return k


def well(k, l, za, look):
    """the shaft of a ladder between the ceiling below (za) and the floor above"""
    (x, y), z1 = l['at'], l['z'][1]
    if z1 - za > .05:
        for q, ((ox, oy), yaw, L) in sides((x - .55, y - .55, x + .55, y + .55)).items():
            with k.push((ox, oy, za), yaw):
                at = lambda u, w: (np.stack([u, np.zeros(len(u)), w], 1), np.broadcast_to([0., -1, 0.], (len(u), 3)).copy())
                plating(k, at, lines(0, L, .55), lines(0, z1 - za, .5), look['lo'], int(x * 3) % 50, rise=(0, .015), snakes=.3)
                k.block((L / 2, .1, (z1 - za) / 2), (L, .2, z1 - za))


def lift_parts(l, ceil):
    """the cage a lift runs in, one piece; and what moves, its floor at z = 0. ceil: how high the rooms at its stops are"""
    x, y = l['at']
    a, b = l['l'] / 2, l['w'] / 2
    F = l['floors']
    c, m = Kit(3), Kit(4)
    for k in (c, m):
        k.zones, k.indoor = (), 1
        k.quiet += 1
    big = l['l'] > 5
    look = LOOK['Service']
    # between two rooms: a closed shaft
    for z, zc, zn in zip(F, ceil, F[1:]):
        if zn - zc > .05:
            for q, ((ox, oy), yaw, L) in sides((x - a, y - b, x + a, y + b)).items():
                with c.push((ox, oy, zc), yaw):
                    at = lambda u, w: (np.stack([u, np.zeros(len(u)), w], 1), np.broadcast_to([0., -1, 0.], (len(u), 3)).copy())
                    plating(c, at, lines(0, L, .8), lines(0, zn - zc, .6), look['lo'], 9, rise=(0, .02), snakes=.4)
                    c.block((L / 2, .15, (zn - zc) / 2), (L, .3, zn - zc))
    posts = [(sx * (a - .06), sy * (b - .06)) for sx in (-1, 1) for sy in (-1, 1)]
    for px, py in posts:
        c.cyl((x + px, y + py, F[0]), (x + px, y + py, F[-1] + (ceil[-1] - F[-1]) - .02), .09 if big else .055, BRASS if not big else '#8A9A8C', n=8)
    top = ceil[-1]
    for sx in (-1, 1):
        c.box((x + sx * (a - .06), y, top - .15), (.14, 2 * b, .22), '#6E6A64', 'metal')
    c.cyl((x - .5, y, top - .35), (x + .5, y, top - .35), .28, 'bronze', n=16)
    if not big:                                                               # a cage of brass round the smaller one, open towards -y
        for z, zc in zip(F, ceil):
            for q, ((ox, oy), yaw, L) in sides((x - a, y - b, x + a, y + b)).items():
                if q == 'y-':
                    continue
                with c.push((ox, oy, z), yaw):
                    for u in np.arange(.3, L - .1, .3):
                        c.cyl((u, 0, .1), (u, 0, min(zc - z, 3.2)), .016, BRASS, n=5)
                    for w in (.1, 1.1, 2.1, 3.1):
                        if w < zc - z:
                            c.box((L / 2, 0, w), (L, .04, .05), BRASS, 'metal')
                    c.block((L / 2, 0, 1.6), (L, .1, 3.2))
    else:                                                                     # a rail round the hole of the greater one, open on the side of the workshop's middle
        g = .08
        for z in F:                                                           # a fence at every stop where the plan has one, with a mesh and a striped foot
            for p, q in (((x - a - g, y - b - g), (x - a - g, y + b + g)), ((x - a - g, y + b + g), (x + a + g, y + b + g)), ((x + a + g, y + b + g), (x + a + g, y - b - g))):
                p, q = np.array(p), np.array(q)
                L, s_ = float(np.linalg.norm(q - p)), abs(q[0] - p[0]) > .1
                n = int(round(L / 1.25))
                M = (p + q) / 2
                for zz, d, hh, paint in ((1.14, .08, .08, '#D9A93A'), (.62, .04, .05, '#6E6A64'), (.12, .06, .20, '#55524F')):
                    c.box((M[0], M[1], z + zz), (L if s_ else d, d if s_ else L, hh), paint, 'paint' if zz > 1 else 'metal')
                for i in range(n + 1):
                    e = p + (q - p) * i / n
                    c.box((e[0], e[1], z + .57), (.08, .08, 1.14), '#55524F', 'metal')
                    if i < n:
                        f = p + (q - p) * (i + 1) / n
                        for j in range(3):
                            u, v = e + (f - e) * j / 3, e + (f - e) * (j + 1) / 3
                            for z0, z1 in ((.22, .60), (.64, 1.10)):
                                c.cyl((u[0], u[1], z + z0), (v[0], v[1], z + z1), .012, STEEL_, n=5), c.cyl((u[0], u[1], z + z1), (v[0], v[1], z + z0), .012, STEEL_, n=5)
    # what moves
    m.box((0, 0, -.12), (2 * a - .16, 2 * b - .16, .24), '#6B6660', 'metal')
    plating(m, flat(.004, True), lines(-a + .1, a - .1, .75), lines(-b + .1, b - .1, .75), ['#7E7973', '#75706A', '#6B6660'], 8, rise=(0,), snakes=.3, kind='metal', sink=.004)
    m.block((0, 0, -.12), (2 * a - .16, 2 * b - .16, .24))
    for sx in (-1, 1):
        m.box((sx * (a - .3), 0, .006), (.2, 2 * b - .4, .012), '#D9A93A')
    m.cyl((a - .45, b - .45, 0), (a - .45, b - .45, 1.0), .05, 'charcoal', n=8)
    m.box((a - .45, b - .45, 1.1), (.28, .2, .3), REDS)
    m.ball((a - .45, b - .58, 1.12), .05, WARM, 10, 6)
    if not big:
        for sx, sy in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
            m.cyl((sx * (a - .2), sy * (b - .2), 0), (sx * (a - .2), sy * (b - .2), 2.5), .035, BRASS, n=6)
        m.box((0, 0, 2.55), (2 * a - .3, 2 * b - .3, .1), '#7C4A34')
        m.lathe([(.2, 0), (.17, -.08), (.1, -.12)], WARM, (0, 0, 2.5), 12)
        for sx, d in ((-1, 0), (1, 0), (0, 1)):
            for w in (.5, 1.0):
                A = (sx * (a - .2), -(b - .2), w) if sx else (-(a - .2), b - .2, w)
                B = (sx * (a - .2), b - .2, w) if sx else (a - .2, b - .2, w)
                m.cyl(A, B, .025, BRASS, n=6)
    else:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.cyl((sx * (a - .25), sy * (b - .25), 0), (sx * (a - .25), sy * (b - .25), 1.3), .06, '#8A9A8C', n=8)
    return c, m


VW, VH = 1.24, 1.04                                                          # how wide and high the shafts of the vents are inside


def vent(v, rooms):
    """the inside of a net: a square shaft along its lines, a branch to every opening, ribs, seams, a little light"""
    k = Kit(len(v['id']) * 17)
    k.zones, k.indoor = (), 1
    P = [np.array(p) for p in v['points']]
    seg = [(P[a], P[b]) for a, b in v['lines']]
    for o in v['openings']:
        w = np.array([o['wall'][0], o['wall'][1], P[o['point']][2]])
        if np.linalg.norm(w - P[o['point']]) > .05:
            seg.append((P[o['point']], w))
    T = ['#5E7078', '#566870', '#66787F', '#4E6068']
    R = VW / 2
    boxes = []                                                                # each piece as a box; a wall is only drawn where no other piece goes on
    for a, b in seg:
        d = b - a
        end = R if True else 0
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        ax = int(np.argmax(np.abs(d)))
        q0, q1 = lo.copy(), hi.copy()
        for i in range(2):
            if i != ax:
                q0[i] -= R
                q1[i] += R
        for p in (a, b):                                                      # a joint is as wide as the shaft, an opening ends at its wall
            if any(np.allclose(p, x) for x in P):
                if p[ax] <= lo[ax] + 1e-6:
                    q0[ax] = lo[ax] - R
                else:
                    q1[ax] = hi[ax] + R
        boxes.append((q0[0], q0[1], q1[0], q1[1]))
    z = P[0][2]
    X = sorted({round(q, 3) for b in boxes for q in (b[0], b[2])})
    Y = sorted({round(q, 3) for b in boxes for q in (b[1], b[3])})
    inn = lambda x, y: any(b[0] < x < b[2] and b[1] < y < b[3] for b in boxes)
    mouths = [np.array(o['wall'][:2]) for o in v['openings']]
    seed = 1
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            x0, x1, y0, y1 = X[i], X[i + 1], Y[j], Y[j + 1]
            if not inn((x0 + x1) / 2, (y0 + y1) / 2):
                continue
            seed += 1
            U, W_ = lines(x0, x1, .62), lines(y0, y1, .62)
            plating(k, flat(z - VH / 2, True), U, W_, T, seed, rise=(0, .004), snakes=.2, gap=.012, sink=.015, kind='metal')
            plating(k, flat(z + VH / 2, False), U, W_, T, seed + 50, rise=(0, .01), snakes=.2, gap=.012, sink=.015, kind='metal')
            for (px, py), (qx, qy), n, probe in (((x0, y1), (x1, y1), (0, -1), (0, 1)), ((x0, y0), (x1, y0), (0, 1), (0, -1)), ((x1, y0), (x1, y1), (-1, 0), (1, 0)), ((x0, y0), (x0, y1), (1, 0), (-1, 0))):
                m = np.array([(px + qx) / 2, (py + qy) / 2])
                if inn(m[0] + probe[0] * .02, m[1] + probe[1] * .02):
                    continue
                if any(np.linalg.norm(m - g) < .1 for g in mouths):
                    continue
                L = math.dist((px, py), (qx, qy))
                e = np.array([qx - px, qy - py]) / L

                def at(u, w, p=np.array([px, py]), e=e, n=n):
                    return np.column_stack([p[0] + e[0] * u, p[1] + e[1] * u, z - VH / 2 + w]), np.broadcast_to([n[0], n[1], 0.], (len(u), 3)).copy()
                plating(k, at, lines(0, L, .62), lines(0, VH, .52), T, seed + 100 + int(L * 7), rise=(0, .01), snakes=.2, gap=.012, sink=.015, kind='metal')
    k.quiet += 1
    for a, b in seg:                                                          # a rib every two metres; every third one carries a lamp
        L = np.linalg.norm(b - a)
        d = (b - a) / (L + 1e-9)
        s = np.array([-d[1], d[0], 0])
        for i, t in enumerate(np.arange(1.2, L - .3, 2.0)):
            c = a + d * t
            for q in (-1, 1):
                k.box(tuple(c + s * q * (R - .03)), (abs(d[0]) * .08 + abs(s[0]) * .06, abs(d[1]) * .08 + abs(s[1]) * .06, VH), '#8A9A8C', 'metal')
            k.box(tuple(c + [0, 0, VH / 2 - .03]), (abs(d[0]) * .08 + abs(s[0]) * VW, abs(d[1]) * .08 + abs(s[1]) * VW, .06), '#8A9A8C', 'metal')
            if i % 3 == 1:
                k.box(tuple(c + s * (R - .07) + [0, 0, .22]), (abs(d[0]) * .24 + abs(s[0]) * .05, abs(d[1]) * .24 + abs(s[1]) * .05, .10), '#FFB45E' if i % 2 else WARM, 'lamp')
        k.cyl(tuple(a + s * (R - .09) + [0, 0, VH / 2 - .14]), tuple(b + s * (R - .09) + [0, 0, VH / 2 - .14]), .035, 'bronze', n=6, cap=False)
    k.quiet -= 1
    return k


def grille():
    """the cover of a vent, standing in the wall: x across, z up from the floor, the room at -y; hinged at its left edge"""
    k = Kit(5)
    k.zones, k.indoor = (), 1
    k.quiet += 1
    w, h, z0 = 1.0, .9, .2
    for x in (-w / 2, w / 2):
        k.box((x, -.03, z0 + h / 2), (.09, .08, h + .09), '#6E7F78', 'metal')
    for z in (z0, z0 + h):
        k.box((0, -.03, z), (w + .09, .08, .09), '#6E7F78', 'metal')
    for i in range(6):
        z = z0 + .12 + i * (h - .16) / 6
        k.box((0, -.02, z), (w - .08, .10, .022), '#4E5E62', 'metal', R=rot(0, 0, 32))
    for x in (-w / 2 + .02, w / 2 - .02):
        for z in (z0 + .02, z0 + h - .02):
            k.lathe([(.03, 0), (.03, .02), (.01, .03)], 'bronze', (x, -.07, z), 8, (0, -1, 0))
    k.quiet -= 1
    k.block((0, 0, z0 + h / 2), (w, .12, h))
    return k
