"""cloths.py: cloth that lies and hangs as cloth does, and the flag of the Empire with its arms, for walls, poles and banners."""
import math
import os
import sys
import numpy as np
W = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [W, os.path.join(os.path.dirname(W), 'dh_city')]
from inside_shell import BRASS, TAU

NODES = []                                                                    # where the cloth in hand bends
GREEN, GOLD, BLUE, CREAM, RED = '#3F7A4A', '#D9A93A', '#2F4E8C', '#EFE6CC', '#A33A2E'


def cloth(k, G, paint, t=.018):
    """a closed piece over the grid G (n, m, 3), as thick as t"""
    G = np.asarray(G, float)
    n, m = G.shape[:2]
    a, b = np.gradient(G, axis=0), np.gradient(G, axis=1)
    N = np.cross(a, b)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    P = np.concatenate([(G + N * t / 2).reshape(-1, 3), (G - N * t / 2).reshape(-1, 3)])
    q, o = lambda i, j: i * m + j, n * m
    F = [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(n - 1) for j in range(m - 1)]
    F += [tuple(o + e for e in f[::-1]) for f in F]
    rim = [q(i, 0) for i in range(n)] + [q(n - 1, j) for j in range(1, m)] + [q(i, m - 1) for i in range(n - 2, -1, -1)] + [q(0, j) for j in range(m - 2, 0, -1)]
    F += [(p, o + p, o + r, r) for p, r in zip(rim, rim[1:] + rim[:1])]
    k.add(P, F, paint, 'cloth')


def cover(k, x0, x1, y0, y1, top, foot, paint, seed=0, hem=None):
    """a sack that lies on a block and hangs over its two long sides; foot: how high above the ground it ends in front and behind"""
    g = np.random.default_rng(seed)
    n, f = 13, g.uniform(0, 6, 4)
    e = .035
    R = []
    for i, u in enumerate(np.linspace(0, 1, n)):
        x = x0 + (x1 - x0) * u
        a = foot[0] + .05 * math.sin(u * 9 + f[0]) + .03 * math.sin(u * 21 + f[1])
        b = foot[1] + .05 * math.sin(u * 8 + f[2]) + .03 * math.sin(u * 19 + f[3])
        w = .5 + .5 * math.sin(u * 17 + f[1])                                  # the folds of what hangs
        R.append([(x, y0 - e - .055 * w, a), (x, y0 - e - .035 * w, (a + top) / 2), (x, y0 - e * .8, top - .05), (x, y0 + .02, top + .012), (x, y0 + (y1 - y0) * .33, top + .012 + .012 * w),
                  (x, y0 + (y1 - y0) * .66, top + .012 + .010 * (1 - w)), (x, y1 - .02, top + .012), (x, y1 + e * .8, top - .05), (x, y1 + e + .035 * w, (b + top) / 2), (x, y1 + e + .055 * w, b)])
    cloth(k, R, paint)
    if hem:
        for s in (0, -1):
            P = np.array([r[s] for r in R]) + [0, 0, .06]
            for a, b in zip(P, P[1:]):
                k.cyl(a, b, .014, hem, n=5, cap=False)


# ---------------------------------------------------------------------------------------------- the flag
def _strip(k, f, U, lo, hi, e, paint, back):
    """what lies between two lines over U, on the cloth f(u, v, e)"""
    U, lo, hi = np.asarray(U, float), np.asarray(lo, float), np.asarray(hi, float)
    if NODES:                                                                 # it bends where the cloth under it bends, or it would dive into it
        V_ = np.unique(np.round(np.concatenate([U, [q for q in NODES[0] if U[0] < q < U[-1]]]), 5))
        U, lo, hi = V_, np.interp(V_, U, lo), np.interp(V_, U, hi)
    A, B = [f(u, a, e) for u, a in zip(U, lo)], [f(u, b, e) for u, b in zip(U, hi)]
    n = len(U)
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    k.add(A + B, [q[::-1] for q in F] if back else F, paint, 'cloth')


def _disc(k, f, c, rx, rz, e, paint, back, n=17, up=1., down=1.):
    t = np.linspace(-1, 1, n)
    t = np.sin(t * math.pi / 2)
    s = np.sqrt(np.clip(1 - t * t, 0, 1))
    _strip(k, f, c[0] + rx * t, c[1] - rz * down * s, c[1] + rz * up * s, e, paint, back)


def _poly(k, f, P, e, paint, back):
    k.add([f(u, v, e) for u, v in P], [tuple(range(len(P)))[::-1] if back else tuple(range(len(P)))], paint, 'cloth')


def arms(k, f, c, s, back=False, e=.006):
    """the arms of the Empire about c, half their height s: a shield in a ring of stars, coffee and tobacco at its sides, the crown over it. Layers of paint, e apart"""
    x, z = c
    for q in (-1, 1):                                                         # the branches
        for i in range(9):
            t = math.radians(-78 + i * 17)
            m = np.array([x + q * .74 * s * math.cos(t), z - .04 * s + .80 * s * math.sin(t)])
            d = np.array([-q * math.sin(t), math.cos(t)])
            for r, l in ((.62, .30), (-.62, .30)):                            # a leaf to either side of the stem
                a = np.array([d[0] * math.cos(r) - d[1] * math.sin(r), d[0] * math.sin(r) + d[1] * math.cos(r)]) * l * s
                o = np.array([-a[1], a[0]]) * .26
                _poly(k, f, [m, m + a * .5 - o, m + a, m + a * .5 + o], e, ('#2F6A3C', '#4F8A4A')[i % 2], back)
            if i % 2:
                _disc(k, f, m + q * np.array([-.06, 0]) * s, .045 * s, .045 * s, 2 * e, RED, back, 7)
    _disc(k, f, (x, z - .06 * s), .60 * s, .60 * s, 2 * e, GOLD, back, 25)
    _disc(k, f, (x, z - .06 * s), .56 * s, .56 * s, 3 * e, BLUE, back, 25)
    for i in range(16):
        t = TAU * i / 16
        p = (x + .475 * s * math.cos(t), z - .06 * s + .475 * s * math.sin(t))
        r = .042 * s
        _poly(k, f, [(p[0], p[1] - r), (p[0] + r, p[1]), (p[0], p[1] + r), (p[0] - r, p[1])], 4 * e, CREAM, back)
    _disc(k, f, (x, z - .06 * s), .385 * s, .385 * s, 4 * e, CREAM, back, 21)
    _disc(k, f, (x, z - .06 * s), .35 * s, .35 * s, 5 * e, GREEN, back, 21)
    for a, b in ((.33, .055), (.055, .33)):                                   # the cross, and the globe of rings on it
        U = np.linspace(x - a * s, x + a * s, 5)
        _strip(k, f, U, [z - .06 * s - b * s] * 5, [z - .06 * s + b * s] * 5, 6 * e if a > b else 6.5 * e, RED, back)
    _disc(k, f, (x, z - .06 * s), .19 * s, .19 * s, 7 * e, GOLD, back, 15)
    _disc(k, f, (x, z - .06 * s), .145 * s, .145 * s, 8 * e, BLUE, back, 13)
    U = np.linspace(x - .15 * s, x + .15 * s, 5)
    _strip(k, f, U, z - .08 * s + (U - x) * .35 - .018 * s, z - .08 * s + (U - x) * .35 + .022 * s, 9 * e, GOLD, back)
    w = .30 * s                                                               # the crown
    U = np.linspace(x - w, x + w, 9)
    v = (U - x) / w
    _strip(k, f, U, np.full(9, z + .60 * s), z + (.70 + .27 * np.sqrt(np.clip(1 - v * v * .82, 0, 1))) * s, 3 * e, '#8E3A38', back)
    _strip(k, f, U, z + (.665 + .27 * np.sqrt(np.clip(1 - v * v * .82, 0, 1))) * s, z + (.715 + .27 * np.sqrt(np.clip(1 - v * v * .82, 0, 1))) * s, 4 * e, GOLD, back)
    _strip(k, f, U, np.full(9, z + .57 * s), np.full(9, z + .68 * s), 4 * e, GOLD, back)
    for q in (-.92, -.46, 0., .46, .92):
        p = x + q * w
        top = z + (.70 + .27 * math.sqrt(1 - q * q * .82)) * s
        r = .035 * s
        _strip(k, f, np.array([p - r, p + r]), [z + .66 * s] * 2, [top] * 2, 4 * e, GOLD, back)
        _disc(k, f, (p, z + .625 * s), .028 * s, .028 * s, 5 * e, RED if abs(q) == .46 else CREAM, back, 7)
    _disc(k, f, (x, z + 1.0 * s), .055 * s, .055 * s, 4 * e, GOLD, back, 9)
    _strip(k, f, np.array([x - .022 * s, x + .022 * s]), [z + 1.03 * s] * 2, [z + 1.16 * s] * 2, 4 * e, GOLD, back)
    _strip(k, f, np.array([x - .07 * s, x + .07 * s]), [z + 1.08 * s] * 2, [z + 1.12 * s] * 2, 4.5 * e, GOLD, back)


def flag_on(k, f, w, h, back=False, e=.006):
    """green, a golden lozenge, the arms: painted on f(u, v, e), u from -w/2 to w/2, v from -h/2 to h/2, e out of the cloth"""
    U = np.linspace(-w / 2, w / 2, 41)
    NODES[:] = [U]
    _strip(k, f, U, np.full(41, -h / 2), np.full(41, h / 2), 0, GREEN, back)
    for s in (-1, 1):                                                         # a braid of gold round it
        _strip(k, f, U, np.full(41, s * h * .482 - .012 * h), np.full(41, s * h * .482 + .012 * h), e, GOLD, back)
        V_ = np.linspace(s * w * .488 - .0075 * w, s * w * .488 + .0075 * w, 3)
        _strip(k, f, V_, np.full(3, -h * .47), np.full(3, h * .47), e, GOLD, back)
    a = w * .445
    U = np.concatenate([np.linspace(-a, 0, 19), np.linspace(0, a, 19)[1:]])
    b = (1 - np.abs(U) / a) * h * .43
    _strip(k, f, U, -b, b, e, GOLD, back)
    b = b * .955
    _strip(k, f, U * .955, -b, b, 2 * e, '#E3BA55', back)
    sub = lambda u, v, d: f(u, v, d + 2 * e)
    arms(k, sub, (0, -h * .015), h * .27, back, e)
    NODES.clear()


def flag_wall(k, x, z, w, h, seed=0):
    """the flag as it hangs from a brass pole on a wall, frame of a wall"""
    q = seed % 7
    def f(u, v, e):
        d = .5 - v / h                                                       # nothing at the pole, most at the foot
        return (x + u * (1 - .012 * d), -.17 - .055 * (.25 + .75 * d) * math.sin(u * TAU / (w / 5.5) + q) - e, z + v - .03 * d * abs(math.sin(u * 3.1 + q)))
    flag_on(k, f, w, h, e=.005 if h < 3 else .008)
    U = np.linspace(-w / 2, w / 2, 41)                                       # fringe
    _strip(k, f, U, np.full(41, -h / 2 - .045 * h), np.full(41, -h / 2 + .004), .002, '#B98420', False)
    r = .03 + h * .006
    k.cyl((x - w / 2 - .22, -.17, z + h / 2 + r), (x + w / 2 + .22, -.17, z + h / 2 + r), r, BRASS, n=10)
    for s in (-1, 1):
        k.ball((x + s * (w / 2 + .25), -.17, z + h / 2 + r), r * 2., BRASS, 12, 8, 'metal')
        k.cyl((x + s * w * .40, -.02, z + h / 2 + r), (x + s * w * .40, -.17, z + h / 2 + r), r * .8, BRASS, n=8), k.lathe([(r * 2.4, 0), (r * 2.4, .03), (r * 1.2, .05)], BRASS, (x + s * w * .40, -.02, z + h / 2 + r), 12, (0, -1, 0), 'metal')
        with k.push((x + s * (w / 2 + .04), -.17, z + h / 2 - .02)):        # a cord with a tassel
            k.cyl((0, 0, 0), (0, -.02, -h * .22), .012, GOLD, n=5), k.lathe([(.015, 0), (.045, -.05), (.05, -.20), (.03, -.21)], GOLD, (0, -.02, -h * .22), 9, kind='cloth')
