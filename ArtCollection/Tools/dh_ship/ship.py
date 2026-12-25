"""ship.py : the Imperial airship from outside, after three frames of the film.
   ship.py -- meshes [part,part]          writes the FBX files and ship.json
   ship.py -- look <out.png> <view>       a picture: side, front, back, under, near, all"""
import sys, os, json, math, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, mathutils
import numpy as np
from hull import *

PLAN = os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data', 'airship.json')
RED, RED2, NAVY = '#A33A2E', '#8E3A38', '#2E3F63'
GREEN, YELLOW, BLUE, CREAM = '#3F7A4A', '#D9A93A', '#2F4E8C', '#E9DEBE'     # the Empire's own


def noise(p, k):
    return math.sin(p[0] * .071 * k + p[2] * .13 + 1.3) * math.sin(p[1] * .083 * k - p[0] * .031 + .4) + .5 * math.sin(p[0] * .19 * k + p[1] * .11 + p[2] * .23)


def shade(c, f):
    return np.clip(rgb(c) * f, 0, 1)


def blue(p, n, r):
    """teal and blue on the flanks, verdigris with rust above, night blue below"""
    up, z = n[2], p[2]
    if up > .42:
        c = ['#7FA58A', '#8FB095', '#74988A', '#86A07C', '#6A8E88'][r.integers(5)]
        if noise(p, 1.0) > .62:
            c = ['#8A6B45', '#77593C', '#94784E'][r.integers(3)]
    elif z < 16 or up < -.35:
        c = ['#3C5880', '#324A70', '#46648C', '#2C3F60'][r.integers(4)]
    else:
        lo = z < 28
        c = (['#5588A6', '#4C7B9E', '#446F92', '#5480A4'] if lo else ['#6CA3B8', '#76ABBA', '#6299B2', '#73A6AE', '#5B90AC'])[r.integers(4 if lo else 5)]
        q = r.random()
        c = '#4A69A0' if q < .05 else '#7E5A58' if q < .06 else c
    return shade(c, r.uniform(.90, 1.07))


def green(p, n, r):
    """the ribbed back: dark verdigris, older than the rest"""
    c = ['#5F8A78', '#547C70', '#6B9480', '#4C6F6A', '#688A6E'][r.integers(5)]
    if noise(p, 1.3) > .55:
        c = ['#75603F', '#66523A', '#80704A'][r.integers(3)]
    if p[2] < 30:
        c = ['#476E88', '#3D6079', '#527C96', '#3A5674'][r.integers(4)]
    if p[2] < 14:
        c = ['#32496B', '#2B3E5C', '#3B5478'][r.integers(3)]
    return shade(c, r.uniform(.88, 1.07))


def steel(p, n, r):
    c = ['#6E93AC', '#5C809C', '#7FA0B0', '#4F708E', '#86969C'][r.integers(5)]
    return shade(c if noise(p, 2.) < .8 else '#7A5A44', r.uniform(.88, 1.06))


def even(f, n=900):
    """walks along a closed or open line at one speed"""
    u = np.linspace(0, 1, n)
    q = f(u)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return lambda s: np.interp(np.asarray(s), d / d[-1], u), d[-1]


# ---------------------------------------------------------------------------------------------- the two side hulls
A, B, CX, CY = 90., 28.2, 20., 62.
PROFILE = np.array([(33., 7.6), (23., 7.8), (15., 9.0), (8., 12.6), (2.2, 19.), (.4, 25.), (0., 31.), (.6, 46.), (6.5, 53.6), (13.5, 59.2), (22., 63.2), (33., 65.6)])


def outline(u):
    a = u * TAU
    e = 2 / 4.2
    c, s = np.cos(a), np.sin(a)
    x = np.sign(c) * np.abs(c) ** e
    return np.stack([x, np.sign(s) * np.abs(s) ** e], 1)


_ou, _ = even(lambda u: outline(u) * [A, B], 4000)
_pd = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(PROFILE, axis=0).T))])
LOBE_U, LOBE_V = 2 * (A + B) * 1.79, _pd[-1]


def lobe(s, t):
    """the starboard one; s begins at the nose and goes over the outer side (+Y) to the tail and back along the inner side"""
    s = np.mod(np.asarray(s, float), 1)
    o = outline(_ou(s))
    q = np.asarray(t, float) * _pd[-1]
    # rounded where the profile bends
    k = np.linspace(-1, 1, 7) * 1.5
    d, z = np.mean([np.interp(q + j, _pd, PROFILE[:, 0]) for j in k], 0), np.mean([np.interp(q + j, _pd, PROFILE[:, 1]) for j in k], 0)
    d = np.where(q < .01, 33., np.where(q > _pd[-1] - .01, 33., np.minimum(d, 32.9)))
    w = B * (1 - d / 33)
    tail = 1 - .16 * step(.2, 1., -o[:, 0])                                   # a little slimmer behind
    return np.stack([CX + o[:, 0] * (A - d), CY + o[:, 1] * w * tail, z], 1)


def lobe_len(z):
    """how far round the profile a height on the flank is, 0 to 1"""
    return np.interp(z, PROFILE[3:8, 1], _pd[3:8]) / _pd[-1]


def flank_s(x):
    """where on the outer side of the hull a place along the ship is, 0 to .5"""
    s = np.linspace(.02, .48, 900)
    p = lobe(s, np.full(900, .5))
    return float(np.interp(-x, -p[:, 0], s))


def cuts():
    """everything that is cut out of the hull, from the plan of the decks: (place in the wall of the room, width, height, the way it looks, what it is)"""
    if cuts.all is None:
        out = []
        P = json.load(open(PLAN, encoding='utf-8'))
        for r in P['rooms']:
            for w in r.get('windows', []):
                if r['id'] not in ('dome', 'garden'):                         # these two have glass of their own: the dome, and the roof over the winter garden
                    out.append((np.array(w['at'], float), float(w['w']), float(w['h']), w['face'], 'window'))
        for w in P['ways']:
            x, y, z = w['at']
            f = dict(ramp='x+', bridge='y+' if y > 0 else 'y-', gantry='x-', ladder='z-')[w['kind']]
            if w['kind'] != 'ramp':
                out.append((np.array([x, y, z + (0 if f == 'z-' else w['h'] / 2)], float), w['w'] + .3, w['h'] + (.3 if f == 'z-' else 0), f, 'way'))
        for d in P['doors']:                                                  # where a gangway goes over into one of the side hulls
            y0, y1 = sorted((abs(d['from'][1]), abs(d['to'][1])))
            if y0 < 34.4 < y1:                                                # there lies the cut
                q = np.sign(d['from'][1] + d['to'][1])
                out.append((np.array([d['from'][0], q * 34.4, d['from'][2] + d['h'] / 2]), d['w'] + .4, d['h'] + .3, 'y+' if q > 0 else 'y-', 'passage'))
        cuts.all = out
    return cuts.all


cuts.all = None


def cut_hole(which, margin=.75):
    """for plates(): the cells that make room. which: the ways a wall looks"""
    C = [(c, w + (.4 if kd == 'passage' else 0), h + (.4 if kd == 'passage' else 0), f) for c, w, h, f, kd in cuts() if f in which]      # nothing may stand up in a passage
    def f(P):
        off = np.zeros(len(P), bool)
        for c, w, h, face in C:
            i = 'xyz'.index(face[0])
            j, k = [(1, 2), (0, 2), (0, 1)][i]
            off |= (np.abs(P[:, j] - c[j]) < w / 2 + margin) & (np.abs(P[:, k] - c[k]) < h / 2 + margin) & (np.abs(P[:, i] - c[i]) < 7.5)
        return off
    return f


def frames(k, which, at, panes=None):
    """a collar round each opening and its cheeks, from the skin to the wall of the room. at(c, face): where the skin is on that axis"""
    for c, w, h, face, kind in cuts():
        if not which(c, face, kind):
            continue
        i = 'xyz'.index(face[0])
        j, m = [(1, 2), (0, 2), (0, 1)][i]
        g = 1 if face[1] == '+' else -1
        out, inn = at(c, face) + g * .62, c[i] + (g * .15 if kind != 'passage' else -g * 5)
        col = {'window': '#2A3448', 'way': '#8E4640', 'passage': '#2E4260'}[kind]
        def p(a, b, d):
            q = np.zeros(3); q[i], q[j], q[m] = d, c[j] + a, c[m] + b
            return q
        W, H = w / 2, h / 2
        o = 1.75
        ring = lambda e, d: [p(-W - e, -H - e, d), p(W + e, -H - e, d), p(W + e, H + e, d), p(-W - e, H + e, d)]
        def strip(R0, R1, colour, kd='metal'):
            q = np.array([[R0[n], R0[(n + 1) % 4], R1[(n + 1) % 4], R1[n]] for n in range(4)])
            n_ = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]).sum(0)
            return q, colour, kd, n_
        def face_to(q, colour, kd, toward):
            for f in q:
                n_ = np.cross(f[1] - f[0], f[3] - f[0])
                k.quads([f if n_ @ toward(f.mean(0)) > 0 else f[::-1]], colour, kd)
        axis = np.zeros(3); axis[i] = g
        q, *_ = strip(ring(0, out), ring(o, out), 0)
        face_to(q, col, 'paint', lambda x: axis)                              # the collar, its edge down to the plates, and a lip
        q, *_ = strip(ring(o, out), ring(o, out - g * 1.6), 0)
        face_to(q, shade(col, .8), 'paint', lambda x: x - c - axis * ((x - c) @ axis))
        q, *_ = strip(ring(.0, out + g * .28), ring(.42, out + g * .28), 0)
        face_to(q, '#8E8B84' if kind == 'window' else YELLOW, 'metal', lambda x: axis)
        q, *_ = strip(ring(.42, out + g * .28), ring(.42, out), 0)
        face_to(q, '#6B6862', 'metal', lambda x: x - c - axis * ((x - c) @ axis))
        q, *_ = strip(ring(0, out + g * .28), ring(0, inn), 0)
        face_to(q, '#3A4C60', 'metal', lambda x: -(x - c - axis * ((x - c) @ axis)))
        if kind == 'window' and face[0] != 'z':
            for n in range(1, int(w / 2.4) + 1):                              # bars
                a = -W + w * n / (int(w / 2.4) + 1)
                s_ = [.16, .16, .16]; s_[i], s_[m] = .22, h
                k.box(p(a, 0, out - g * .1), s_, '#33404E', 'metal')
        if panes is not None and kind == 'window':
            f = np.array([p(-W, -H, out - g * .32), p(W, -H, out - g * .32), p(W, H, out - g * .32), p(-W, H, out - g * .32)])
            u = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
            n_ = np.cross(f[1] - f[0], f[3] - f[0])
            if n_ @ axis < 0:
                f, u = f[::-1], u[::-1]
            size = min(max(round(w / .2), 1), 31) + 32 * min(max(round(h / .25), 1), 31)
            panes.quads([f], '#3E5560', 'glass', size=size, uv=[u])


def lobe_at(c, face):
    """how far out the skin of a side hull is, straight before a place in a wall"""
    s, t = np.meshgrid(np.linspace(0, 1, 500), np.linspace(.1, .9, 120))
    p = lobe(s.ravel(), t.ravel())
    q = 1 if (abs(c[1]) > CY) else -1
    p = p[(p[:, 1] - CY) * q > 0]
    d = (p[:, 0] - c[0]) ** 2 + (p[:, 2] - c[2]) ** 2
    return float(np.sign(c[1]) * p[np.argmin(d), 1])


def signs(k, at, L, keep):
    """what the Empire has painted on the outer side: red letters nobody ashore can read, as in the film, and its arms"""
    f = Field(k, at, .25, float(lobe_len(34)), 2 * (A + B) * 1.79, LOBE_V, .60)      # x grows toward the tail, y up; metres from the middle of the flank
    f.keep = keep
    x = lambda q: -q                                                          # so that q grows toward the nose
    # the great eye near the nose, tied to a curl
    f.arc((x(47), 0), 8.6, 0, 360, 4.0, RED, 40), f.disc((x(47), 0), 2.9, RED)
    f.line((x(37), 0), (x(31), 0), 2.6, RED)
    f.arc((x(25), 3.2), 6.2, 180, 330, 3.6, RED)
    q_ = np.linspace(38, 67, 30)
    f.stroke(np.stack([-q_, np.interp(q_, [38, 43, 49, 55, 61, 67], [13.4, 14.6, 14.0, 11.2, 9.8, 9.8])], 1), 2.6, RED)
    # broken discs and bars
    f.arc((x(2), -1), 6.0, 90, 270, 4.4, RED2), f.fill([(x(-4), -8), (x(-9), -8), (x(-8), 2), (x(-5), 2)], RED2)
    f.fill([(x(17), -4), (x(13), -4), (x(13), 9), (x(17), 9)], RED2), f.line((x(-8), 11.5), (x(12), 11.5), 1.5, RED)
    f.arc((x(9), 14), 9.5, 92, 176, 3.4, RED), f.arc((x(22), 13.6), 7.5, 95, 178, 5.0, RED)
    # a wave
    f.arc((x(-17), 2.6), 4.2, 0, 180, 2.7, RED2), f.arc((x(-25.4), 2.6), 4.2, 180, 360, 2.7, RED2), f.line((x(-29.6), 2.6), (x(-29.6), 8), 2.7, RED2)
    # small ones by the nose
    f.arc((x(60), 1), 2.6, -40, 200, 1.4, RED), f.line((x(62), -2), (x(62), -8), 1.4, RED), f.line((x(58.5), -8), (x(65), -8), 1.3, RED)
    f.arc((x(69), 0), 2.8, 60, 300, 1.4, RED2)
    # the line behind
    f.stroke([(x(-70), 6), (x(-58), 4.4), (x(-46), 3.6), (x(-37), 3.6), (x(-37), 8.4)], 1.7, RED2), f.fill([(x(-44), 6), (x(-55), 6), (x(-55), 11), (x(-44), 11)], RED2)
    # the dark river along the lower side
    p = np.linspace(-76, 70, 70)
    f.stroke(np.stack([-p, -13.0 + 2.2 * np.sin(p * .075) + 1.4 * np.sin(p * .17 + 1)], 1), 2.4, NAVY)
    f.seams(L)
    # the arms of the Empire: a green field, a golden lozenge, a blue globe with its band
    c = (x(-56), -4.6)
    f.fill([(c[0] - 10, c[1] - 6.6), (c[0] + 10, c[1] - 6.6), (c[0] + 10, c[1] + 6.6), (c[0] - 10, c[1] + 6.6)], CREAM)
    g = Field(k, at, .25, float(lobe_len(34)), 2 * (A + B) * 1.79, LOBE_V, .72)
    g.fill([(c[0] - 9.2, c[1] - 5.8), (c[0] + 9.2, c[1] - 5.8), (c[0] + 9.2, c[1] + 5.8), (c[0] - 9.2, c[1] + 5.8)], GREEN)
    g = Field(k, at, .25, float(lobe_len(34)), 2 * (A + B) * 1.79, LOBE_V, .80)
    g.fill([(c[0] - 8.3, c[1]), (c[0], c[1] - 5.1), (c[0] + 8.3, c[1]), (c[0], c[1] + 5.1)], YELLOW)
    def paper(h):
        return Field(k, at, .25, float(lobe_len(34)), 2 * (A + B) * 1.79, LOBE_V, h)
    g = paper(.88)                                                            # the shield in its ring of stars, branches at its sides, the crown over it
    for q in (-1, 1):
        g.stroke([(c[0] + q * 1.0, c[1] - 3.4), (c[0] + q * 2.9, c[1] - 2.3), (c[0] + q * 3.7, c[1] - .2), (c[0] + q * 3.3, c[1] + 1.7)], .75, '#4F7A3E')
    g.disc((c[0], c[1] - .2), 2.65, BLUE)
    paper(.96).disc((c[0], c[1] - .2), 1.95, GREEN)
    g = paper(1.04)
    for i in range(12):
        t = TAU * (i + .5) / 12
        g.disc((c[0] + 2.3 * math.cos(t), c[1] - .2 + 2.3 * math.sin(t)), .17, CREAM, 6)
    g.line((c[0], c[1] - 1.7), (c[0], c[1] + 1.3), .5, RED), g.line((c[0] - 1.5, c[1] - .2), (c[0] + 1.5, c[1] - .2), .5, RED)
    g = paper(1.12)
    g.arc((c[0], c[1] - .2), 1.15, 0, 360, .3, YELLOW, 24)
    g.fill([(c[0] - 1.35, c[1] + 2.5), (c[0] + 1.35, c[1] + 2.5), (c[0] + 1.6, c[1] + 3.6), (c[0] - 1.6, c[1] + 3.6)], RED), g.line((c[0] - 1.4, c[1] + 2.55), (c[0] + 1.4, c[1] + 2.55), .4, '#B98420')
    g.arc((c[0] - .75, c[1] + 3.5), .75, 0, 180, .34, '#B98420'), g.arc((c[0] + .75, c[1] + 3.5), .75, 0, 180, .34, '#B98420'), g.disc((c[0], c[1] + 4.35), .33, '#B98420', 10)


def lights_on(k, at, rows, seed, ls, lt, cut=()):
    """rows of small windows that glow at dusk: most of the ship is lived in behind them"""
    r = np.random.default_rng(seed)
    for t, spans in rows:
        for s0, s1 in spans:
            n = int((s1 - s0) * ls / 2.6)
            for i in range(n):
                if r.random() < .16:
                    continue
                s = s0 + (i + .5) * (s1 - s0) / n
                w, h = .85 / ls, .62 / lt
                c = [(s - w, t - h), (s + w, t - h), (s + w, t + h), (s - w, t + h)]
                q = at(np.array([a for a, _ in c]), np.array([b for _, b in c]))
                m = np.cross(q[1] - q[0], q[3] - q[0]); m /= np.linalg.norm(m) + 1e-9
                mid = q.mean(0)
                if any(np.linalg.norm(mid - o) < max(ww, 3) for o, ww, _ in cut):
                    continue
                f = mid + (q - mid) * 1.34
                k.quads([f + m * .32], '#2A3448', 'metal')
                for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                    k.quads([[f[a] - m * .3, f[b] - m * .3, f[b] + m * .32, f[a] + m * .32]], '#2A3448', 'metal')
                k.quads([q + m * .37], '#3E5560', 'glass', size=2, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


GARDEN = (-8.4, 32.4, 37.4, 56.6)                                             # the opening over the winter garden in the port hull: x from, to; |y| from, to


def skylight(k, r):
    """a greenhouse on the back of the port hull: a shaft through the hull, a kerb, and a vault of iron and glass"""
    x0, x1, y0, y1 = GARDEN
    s, t = np.meshgrid(np.linspace(0, 1, 700), np.linspace(.4, 1., 240))
    P = lobe(s.ravel(), t.ravel())
    P = P[P[:, 2] > 50]
    top = lambda x, y: float(P[np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2), 2])
    kerb = max(top(x, y) for x in np.linspace(x0, x1, 9) for y in np.linspace(y0, y1, 5)) + 1.1
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        a, b = np.array(a), np.array(b)
        c, d = (a + b) / 2, np.abs(b - a)
        out = np.array([np.sign(c[0] - (x0 + x1) / 2) * (d[0] < .1), np.sign(c[1] - (y0 + y1) / 2) * (d[1] < .1)])
        q = c + out * .8
        size = (d[0] + 3.1 if d[0] > .1 else 1.5, d[1] if d[1] > .1 else 1.5)
        k.box((q[0], q[1], (kerb + 55.2) / 2), (size[0], size[1], kerb - 55.2), '#5C809C', 'paint'), k.box((q[0], q[1], kerb + .2), (size[0] + (.5 if d[0] > .1 else .25), size[1] + (.5 if d[0] > .1 else 0), .5), '#8E8B84', 'metal')
    vault = lambda x, u: np.array([x, y0 + (y1 - y0) * u, kerb + .4 + 5.6 * math.sin(math.pi * u) ** .8])
    U, X = np.linspace(0, 1, 11), np.linspace(x0, x1, 11)
    for x in X:
        k.tube([vault(x, u) for u in U], .26, '#7FA58A', 'metal', 8)
    for u in U[1:-1]:
        k.tube([vault(x0, u), vault(x1, u)], .17 if abs(u - .5) > .01 else .4, '#7FA58A', 'metal', 6)
    q = np.array([[vault(X[i], U[j]), vault(X[i + 1], U[j]), vault(X[i + 1], U[j + 1]), vault(X[i], U[j + 1])] for i in range(10) for j in range(10)])
    k.panes.quads(q, '#4F7F78', 'glass')
    for x, g in ((x0, -1), (x1, 1)):                                          # the two gables
        for j in range(10):
            a, b = vault(x, U[j]), vault(x, U[j + 1])
            f = np.array([[a[0], a[1], kerb + .3], [b[0], b[1], kerb + .3], b, a])
            k.panes.quads([f if g > 0 else f[::-1]], '#4F7F78', 'glass')
        for u in U[1:-1]:
            k.tube([(x, y0 + (y1 - y0) * u, kerb + .3), vault(x, u)], .15, '#7FA58A', 'metal', 6)


def reach():
    """how far the walls of each room come past the skin, on a grid: (room, |y| of the wall, the way it looks, xs, zs, metres[x, z])"""
    if reach.all is None:
        P = json.load(open(PLAN, encoding='utf-8'))
        g = lambda f, n, m: f(*[q.ravel() for q in np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij')])
        L = g(lobe, 900, 200)
        out = []
        # the parts of a room that are higher than the rest count as rooms of their own
        high = [dict(id=r['id'] + '.up%d' % i, box=q[:4], z=r['z'], h=q[4] - r['z']) for r in P['rooms'] for i, q in enumerate(r.get('up') or [])]
        for r in P['rooms'] + high:
            if r['id'] in ('dome', 'roof'):
                continue
            x0, y0, x1, y1 = r['box']
            a, b = sorted((abs(y0), abs(y1))) if y0 * y1 > 0 else (0, max(abs(y0), abs(y1)))
            X, Z = np.linspace(x0, x1, max(3, int((x1 - x0) / 1.5))), np.linspace(r['z'], r['z'] + r['h'], 7)
            mid = abs(y0 + y1) / 2 < 30
            M = [np.full((len(X), len(Z)), -99.) for _ in range(2)]
            for i, x in enumerate(X):
                if mid:
                    q = mid_section(np.clip(x, X0, X1))
                    M[0][i] = b - np.interp(Z, q[:, 1], np.maximum.accumulate(q[::-1, 0])[::-1])
                    continue
                n = L[np.abs(L[:, 0] - x) < .8]
                for j, z in enumerate(Z):
                    ys = n[np.abs(n[:, 2] - z) < .8, 1]
                    if len(ys):
                        M[0][i, j], M[1][i, j] = b - ys.max(), ys.min() - a
            side = 0 if mid and y0 * y1 < 0 else np.sign(y0 + y1)
            for w, face, o in ((0, b, 1), (1, a, -1)):
                out.append((r['id'], face, o, X, Z, M[w]))
                reach.side[(r['id'], o)] = (side, mid, r)
        reach.all = out
    return reach.all


reach.all, reach.side = None, {}


def rooms_hole(mid, side):
    """for plates(): nothing of the hull hangs in a room"""
    B = [r for (id_, o), (s, m, r) in (reach(), reach.side)[1].items() if o > 0 and m == mid and (s == side or mid)]
    def f(P):
        off = np.zeros(len(P), bool)
        for r in B:
            x0, y0, x1, y1 = r['box']
            y0, y1 = (y0, y1) if mid else sorted((abs(y0), abs(y1)))
            e = .2
            off |= (P[:, 0] > x0 - e) & (P[:, 0] < x1 + e) & (P[:, 1] > y0 - e) & (P[:, 1] < y1 + e) & (P[:, 2] > r['z'] - e) & (P[:, 2] < r['z'] + r['h'] + e)
        return off
    return f


def through(side):
    """where somebody walks: every door with its passage and every stair house, as boxes in |y|, a hand wider than they are"""
    if side not in through.all:
        P, out = json.load(open(PLAN, encoding='utf-8')), []
        for d in P['doors'] + [d for s in P['stairs'] for d in s['doors']]:
            a, b, w = d['from'], d['to'], d['w'] / 2 + .3
            x = abs(a[0] - b[0]) > .05
            lo, hi = [min(a[i], b[i]) - (.3 if x == (i == 0) else w) for i in (0, 1)], [max(a[i], b[i]) + (.3 if x == (i == 0) else w) for i in (0, 1)]
            out.append((lo + [a[2] - .05], hi + [a[2] + d['h'] + .3]))
        for s in P['stairs']:
            b = s['box']
            out.append(([b[0] - .35, b[1] - .35, s['floors'][0] - .3], [b[2] + .35, b[3] + .35, s['top'] + .5]))
        L = []
        for lo, hi in out:
            if (lo[1] + hi[1]) * side > 0 or lo[1] * hi[1] < 0:
                y = sorted((lo[1] * side, hi[1] * side))
                L.append((np.array([lo[0], y[0], lo[2]]), np.array([hi[0], y[1], hi[2]])))
        through.all[side] = L
    return through.all[side]


through.all = {}


def open_box(k, side, c, size, *look):
    """a box of the hull without the places where somebody walks through it"""
    c, h = np.array(c, float), np.array(size, float) / 2
    parts = [(c - h, c + h)]
    for lo, hi in through(side):
        rest = []
        for a, b in parts:
            if not ((a < hi - .01) & (b > lo + .01)).all():
                rest.append((a, b))
                continue
            for i in range(3):                                               # what lies before, beside and over the opening stays
                if a[i] < lo[i] - .05:
                    q = b.copy(); q[i] = lo[i]
                    rest.append((a.copy(), q))
                if b[i] > hi[i] + .05:
                    q = a.copy(); q[i] = hi[i]
                    rest.append((q, b.copy()))
                a, b = a.copy(), b.copy()
                a[i], b[i] = max(a[i], lo[i]), min(b[i], hi[i])
        parts = rest
    for a, b in parts:
        k.box(tuple((a + b) / 2), tuple(b - a), *look)


def bays(k, mid, side, where=lambda x: True):
    """where a room comes past the skin the hull goes round it: a plated box with ribs. |y| throughout; the caller mirrors"""
    T = .6
    for id_, face, o, X, Z, M in reach():
        s, m, r = reach.side[(id_, o)]
        if m != mid or s not in (0, side) or not where((X[0] + X[-1]) / 2) or M.max() <= -.3 or M.max() > 8:
            continue
        on = M > -.3
        xs, zs = X[on.any(1)], Z[on.any(0)]
        x0, x1, z0, z1 = X[0], X[-1], Z[0], Z[-1]
        a, b = max(xs.min() - 1.9, x0 - T), min(xs.max() + 1.9, x1 + T)
        c, d = max(zs.min() - 1.6, z0 - T), min(zs.max() + 1.6, z1 + T)
        deep = M.max() + 1.6
        mids = face - o * (deep / 2)
        col, rib = '#4F7F92', '#8A6B45'
        open_box(k, side, ((a + b) / 2, face + o * T / 2, (c + d) / 2), (b - a, T, d - c), col, 'paint')
        if d > z1:
            open_box(k, side, ((max(a, x0) + min(b, x1)) / 2, mids, z1 + T / 2), (min(b, x1) - max(a, x0), deep, T), shade(col, 1.12), 'paint')
        if c < z0:
            open_box(k, side, ((max(a, x0) + min(b, x1)) / 2, mids, z0 - T / 2), (min(b, x1) - max(a, x0), deep, T), shade(col, .8), 'paint')
        if a < x0:
            open_box(k, side, (x0 - T / 2, mids, (c + d) / 2), (T, deep, d - c), shade(col, .95), 'paint')
        if b > x1:
            open_box(k, side, (x1 + T / 2, mids, (c + d) / 2), (T, deep, d - c), shade(col, .95), 'paint')
        for x in np.arange(a + 1.2, b - .6, 3.1):                              # ribs and a rail
            open_box(k, side, (x, face + o * (T + .12), (c + d) / 2), (.45, .5, d - c + .3), rib, 'metal')
        open_box(k, side, ((a + b) / 2, face + o * (T + .1), d - .5), (b - a + .2, .4, .35), '#26324A', 'metal')


def make_side(side):
    k = Skin()
    here = 'y+' if side > 0 else 'y-'
    away = 'y-' if side > 0 else 'y+'
    cc = [(c * [1, side, 1], w, h) for c, w, h, f, kd in cuts() if f == here]
    sk = cut_hole((here,))
    inside = rooms_hole(False, side)
    bays(k, False, side)
    over = lambda P, e=0.: (side < 0) & (P[:, 0] > GARDEN[0] - e) & (P[:, 0] < GARDEN[1] + e) & (P[:, 1] > GARDEN[2] - e) & (P[:, 1] < GARDEN[3] + e)
    dome = lambda P: np.hypot(P[:, 0] - 62, P[:, 1] - 62) < 13.2
    L = plates(k, lobe, int(LOBE_U / 1.75), int(LOBE_V / 1.7), blue, seed=11 if side > 0 else 23, hole=lambda P: sk(P * [1, side, 1]) | dome(P) & (P[:, 2] > 50) | (over(P, .9) & (P[:, 2] > 50)) | inside(P))
    keep_ = cut_hole((here,), 1.7)
    signs(k, lobe, L, lambda P: keep_(P * [1, side, 1]))
    rows = [(lobe_len(z), sp) for z, sp in ((44.6, ((.015, .075), (.44, .49), (.55, .70), (.76, .93), (.955, .995))), (40.4, ((.02, .07), (.56, .64), (.80, .94), (.96, .99))), (17.6, ((.10, .19), (.24, .27), (.31, .42), (.58, .72), (.80, .95))), (15.2, ((.14, .24), (.33, .38), (.62, .78))))]
    lights_on(k, lobe, rows, 5, LOBE_U, LOBE_V, cc)
    # the dome of the lookout
    o = (62, 62, 62.4)
    k.lathe([(17.5, -3), (17.5, 1.2), (16, 2.6), (14.4, 2.9), (14.2, 4.2)], o, shade('#7FA58A', .95), 'paint')
    a = np.linspace(0, math.pi / 2, 9)
    k.panes = Skin()
    k.panes.lathe([(13.6 * math.cos(q), 3.9 + 7.6 * math.sin(q)) for q in a], o, '#3E5560', 'glass', 36)
    for i in range(12):
        t = TAU * i / 12
        k.tube([(o[0] + 13.9 * math.cos(q) * math.cos(t), o[1] + 13.9 * math.cos(q) * math.sin(t), o[2] + 3.9 + 7.9 * math.sin(q)) for q in np.linspace(0, 1.42, 9)], .42, '#5D7A7C', 'metal', 6)
    k.lathe([(4.2, 10.9), (4.4, 11.8), (3, 12.9), (.05, 13.4)], o, '#8A6B45', 'metal', 20)
    for z, r in ((7.0, 12.8), (9.6, 9.3)):
        k.lathe([(r - .3, z - .35), (r + .45, z - .35), (r + .45, z + .35), (r - .3, z + .35)], o, '#5D7A7C', 'metal', 36)
    # smaller bumps on its back, vents, hatches
    r = np.random.default_rng(8)
    for x, y, q in ((26, 60, 6.5), (6, 66, 4.6), (-14, 58, 5.4), (-34, 64, 4.0), (40, 72, 3.2), (12, 50, 3.0)):
        if side < 0 and over(np.array([[x, y, 60.]]), q + 1.5)[0]:
            continue
        z = 63.2 if abs(y - 62) < 6 else 60.5
        k.lathe([(q * 1.15, -2.5), (q * 1.15, .6), (q, 1.1)] + [(q * math.cos(b), 1.1 + q * .62 * math.sin(b)) for b in np.linspace(.1, 1.56, 7)], (x, y, z), green(np.array([x, y, z]), None, r), 'paint', 26)
    for i in range(26):
        s, t = r.uniform(.03, .97), r.choice([.23, .30, .62, .70, .78])
        p, e = lobe([s, s + .001], [t, t]), lobe([s], [t + .002])[0]
        n = np.cross(p[1] - p[0], e - p[0]); n /= np.linalg.norm(n)
        u = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
        R = np.stack([u, np.cross(n, u), n], 1)
        w = r.uniform(1.6, 4.2), r.uniform(1.2, 2.6)
        if over(p[:1], 4.)[0]:
            continue
        k.box(p[0] + n * .5, (w[0], w[1], 1.3), blue(p[0], n, r), R=R), k.box(p[0] + n * 1.1, (w[0] * .78, w[1] * .7, .5), '#26324A', 'dark', R=R)
    # the small gun boat that hangs under its nose
    o = np.array([98., 70, 13.5])
    k.lathe([(.05, -3.4), (3.4, -3.0), (6.2, -1.4), (7.4, .4), (7.0, 1.6), (4.6, 2.9), (4.4, 6.4)], o, '#5FA0AE', 'paint', 30)
    k.lathe([(5.2, -2.45), (5.3, -2.6), (3.2, -3.4), (3.1, -3.2)], o, '#26324A', 'dark', 30)
    for q in (-1, 1):
        k.tube([o + [4, q * 1.4, .2], o + [13.5, q * 1.4, -.3]], [.62, .48], '#4D5A66', 'metal', 10), k.tube([o + [12.6, q * 1.4, -.28], o + [14.4, q * 1.4, -.35]], .72, '#33404E', 'metal', 10)
    # engines: a bundle of pipes out of the tail
    for y, z, q, x0, x1 in ((50, 24, 6.4, -146, -48), (64, 20, 5.6, -134, -56), (76, 26, 6.6, -150, -44), (56, 37, 6.8, -152, -46), (70, 40, 6.2, -142, -48), (82, 38, 4.4, -122, -40), (47, 48, 4.6, -128, -34), (62, 51, 5.0, -138, -36)):
        c = np.array([y, z])
        pipe = lambda s, t, c=c, q=q, x0=x0, x1=x1: np.stack([x1 + (x0 - x1) * t, c[0] + q * (1 + .05 * np.sin(t * 19)) * np.cos(s * TAU), c[1] + q * (1 + .05 * np.sin(t * 19)) * np.sin(s * TAU)], 1)
        plates(k, pipe, max(14, int(q * TAU / 1.9)), int((x1 - x0) / 2.6), steel, seed=int(y * 7 + z), snakes=.35, rise=.35, low=.22, flip=True)
        for x in np.arange(x0 + 9, x1 - 6, 17.):
            k.lathe([(q * .98, -.9), (q + .85, -.9), (q + .85, .9), (q * .98, .9)], (x, *c), '#3E5876', 'metal', 26, (1, 0, 0))
        k.lathe([(q * .72, 8), (q * .80, 2), (q * 1.0, -1.6), (q * 1.22, -4.4), (q * 1.30, -4.2), (q * 1.14, .4), (q * 1.02, 2)], (x0, *c), '#6B5648', 'metal', 28, (1, 0, 0))
        k.lathe([(.05, 7.9), (q * .74, 8)], (x0, *c), '#FF9A4A', 'lamp', 28, (1, 0, 0))
    if side < 0:
        skylight(k, r)
    # what joins it to the middle
    for x in (-34, 6, 46, 78) if side > 0 else (-34, 46, 78):
        k.tube([(x, 26, 50), (x, 31, 55), (x, 38, 57.5), (x, 46, 58)], [4.6, 4.4, 4.0, 3.2], '#4F7488', 'paint', 16)
    out, glass = Skin(), Skin()
    out.add(k, side < 0), glass.add(k.panes, side < 0)
    frames(out, lambda c, f, kd: f == here and abs(c[1]) > 40, lobe_at, glass)
    out.panes = glass
    return out


# ---------------------------------------------------------------------------------------------- the middle hull with its ribbed back
def curve(xs, ys):
    xs, ys = np.array(xs, float), np.array(ys, float)
    def f(x):
        k = np.linspace(-1, 1, 9) * 5.
        return np.mean([np.interp(np.asarray(x) + j, xs, ys) for j in k], 0)
    return f


X0, X1 = -109., 112.
M_W = curve([-109, -100, -90, -60, 80, 100, 112], [28.4, 30.5, 32.5, 34, 34, 32.6, 31.6])
M_B = curve([-109, 112], [4, 4])
M_T = curve([-109, -98, -84, -76, -34, -26, -6, 10, 24, 48, 80, 104, 112], [54, 62, 69, 70, 71, 77, 91, 95, 92, 79, 67, 60, 57])
SECT = np.array([(0, 0), (.84, 0), (.95, 1.5), (1, 5.5), (1, 38), (.95, 44), (.70, .40), (.42, .60), (.22, .83), (.10, .97), (0, 1.)])      # how wide; metres over the keel, then share of what is left up to the back


def mid_section(x):
    """half a section, from the keel up to the back"""
    w, b, t = float(M_W(x)), float(M_B(x)), float(M_T(x))
    q = SECT.copy()
    flat = float(step(-92, -80, x) * (1 - step(-32, -24, x)))                  # broad under the platform on the roof
    q[6:10, 0] = q[6:10, 0] * (1 - flat) + np.array([.80, .66, .58, .52]) * flat
    q[6:, 1] = 44 + q[6:, 1] * (t - b - 44)
    q[:, 1] += b
    return q * [w, 1]


def middle(s, t):
    """s along the ship from the tail, t round it: from the keel up the port side, over the back and down to starboard"""
    s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
    out = np.empty((len(s), 3))
    for u in np.unique(s):
        m = s == u
        x = X0 + u * (X1 - X0)
        q = mid_section(x)
        full = np.concatenate([q * [-1, 1], (q[::-1])[1:]])
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(full, axis=0).T))])
        g = t[m] * d[-1]
        k = np.linspace(-1, 1, 7) * 1.1
        y, z = np.mean([np.interp(np.clip(g + j, 0, d[-1]), d, full[:, 0]) for j in k], 0), np.mean([np.interp(np.clip(g + j, 0, d[-1]), d, full[:, 1]) for j in k], 0)
        y = np.where((t[m] <= 0) | (t[m] >= 1), 0, y)
        rib = .7 * (np.sin(x * TAU / 8.5) > .55) * step(50, 60, z)              # the ribs of the back
        out[m] = np.stack([np.full(m.sum(), x), y * (1 + rib * .03), z + rib * step(.2, .9, np.abs(np.gradient(z)) * 0 + 1)], 1)
    return out


MOUTH = (6.6, 4.6, 12.6)                                                     # half its width, floor and lintel


def make_middle(which):
    k = Skin()
    ch, low = cut_hole(('y+', 'y-')), cut_hole(('z-',))
    half = -X0 / (X1 - X0)
    inside = rooms_hole(True, 0)
    for s in (-1, 1):
        q = Skin(); q.panes = None
        bays(q, True, s, lambda x: (x > 0) == (which == 'fore'))
        k.add(q, s < 0)
    x0, x1 = (0., half) if which == 'aft' else (half, 1.)
    def hole(P):
        off = np.zeros(len(P), bool)
        off |= (P[:, 0] > -77.5) & (P[:, 0] < -32.5) & (np.abs(P[:, 1]) < 16.5) & (P[:, 2] > 60)
        return off | inside(P) | ch(P) & (np.abs(P[:, 1]) > 26) & (np.abs(P[:, 1]) < 36) | low(P) & (P[:, 2] < 5)
    at = lambda s, t: middle(x0 + (x1 - x0) * np.asarray(s, float), t)
    plates(k, at, int((x1 - x0) * (X1 - X0) / 1.75), 116, green, seed=31 if which == 'aft' else 37, wrap=False, hole=hole)
    r = np.random.default_rng(4 if which == 'aft' else 9)
    k.panes = Skin()
    frames(k, lambda c, f, kd: (c[0] > 0) == (which == 'fore') and (f[0] == 'z' or f[0] == 'y' and abs(c[1]) < 40), lambda c, f: 4. if f[0] == 'z' else np.sign(c[1]) * float(M_W(c[0])))
    wall(k, which, r)
    if which == 'fore':
        end = middle(np.ones(120), np.linspace(0, 1, 120))
        make_bow(k, end, r)
    else:
        make_roof(k, r)
        for y in (-7, 0, 7):                                                  # the rudder engines
            q = 3.6 if y else 4.6
            k.tube([(-106, y, 31 + 4 * (y == 0)), (-140, y, 31 + 4 * (y == 0))], q, '#5C809C', 'metal', 24), k.lathe([(q * .8, 5), (q, 0), (q * 1.25, -3.6), (q * 1.34, -3.3), (q * 1.1, 1)], (-140, y, 31 + 4 * (y == 0)), '#6B5648', 'metal', 24, (1, 0, 0))
            k.lathe([(.05, 4.9), (q * .8, 5)], (-140, y, 31 + 4 * (y == 0)), '#FF9A4A', 'lamp', 24, (1, 0, 0))
        for s in (-1, 1):                                                     # two long hoods lie over the pipes, ribbed like the back
            def hood(u, t, s=s):
                x = -140 + 104 * u
                w = 6 + 9 * np.sin(np.clip(u * 1.08, 0, 1) * math.pi) ** .7
                a_ = math.pi * t
                q = np.stack([x, 31 + 8 * (1 - u) + w * np.cos(a_), 47 + 9 * np.sin(u * math.pi) ** .8 + w * .55 * np.sin(a_)], 1)
                return q * [1, s, 1]
            plates(k, hood, 58, 16, green, seed=71 + s, wrap=False, snakes=.3, rise=.5, flip=s > 0)
            plates(k, lambda u, t: hood(u, t) * [1, 1, .985], 40, 10, lambda p, n, r_: shade('#26324A', r_.uniform(.8, 1.2)), seed=81 + s, wrap=False, flip=s < 0)
    # machinery along the seam between back and flank: pipes, boxes, ducts
    for s in (-1, 1):
        for i in range(60):
            x = r.uniform(-104, -2) if which == 'aft' else r.uniform(2, 100)
            if which == 'aft' and -80 < x < -30:
                continue
            q = mid_section(x)
            j = r.uniform(5.2, 7.4)
            y, z = np.interp(j, np.arange(11), q[:, 0]), np.interp(j, np.arange(11), q[:, 1])
            c = np.array([x, s * y, z])
            col = green(c, None, r)
            if r.random() < .5:
                l = r.uniform(6, 18)
                k.tube([c + [-l, 0, .4], c + [-l * .4, s * .8, 1.6], c + [l * .4, s * .6, 1.6], c + [l, 0, .2]], r.uniform(.5, 1.5), shade('#4F7488', r.uniform(.7, 1.1)), 'metal', 10)
            else:
                w = r.uniform(2, 6, 3) * [1.3, .7, .7]
                k.box(c, w, col), k.box(c + [0, s * .4, w[2] * .55], w * [.7, .8, .5], '#26324A', 'metal')
    rows = [(t, ((.05, .30), (.42, .62), (.70, .93))) for t in (.235, .765)] + [(t, ((.12, .55), (.66, .88))) for t in (.275, .725)]
    lights_on(k, lambda s, t: at(s, t), [], 3, 126, 200)
    return k


def wall(k, which, r):
    """the flat ends of the middle hull"""
    x, g = (X1, 1) if which == 'fore' else (X0, -1)
    q = mid_section(x)
    side = lambda z: np.interp(z, q[:, 1], np.maximum.accumulate(q[::-1, 0])[::-1])
    holes = cut_hole(('x+' if g > 0 else 'x-',), .6)
    at = lambda s, t: np.stack([np.full(len(s), x + g * .1), 33 * (2 * np.asarray(s, float) - 1), 3.6 + 56 * np.asarray(t, float)], 1)
    def hole(P):
        off = np.abs(P[:, 1]) > side(P[:, 2]) - .4
        if g > 0:
            off |= (np.abs(P[:, 1]) < MOUTH[0] + .9) & (P[:, 2] < MOUTH[2] + .9)
        return off | (P[:, 2] > q[-1, 1] - 1) | holes(P)
    plates(k, at, 38, 33, lambda p, n, r_: shade(['#3E5E78', '#46687F', '#35506A', '#4C7480', '#566A6E', '#6B5648'][r_.integers(6)], r_.uniform(.85, 1.08)), seed=61 + g, wrap=False, hole=hole, rise=.6, flip=g < 0)
    e = middle(np.full(140, 1. if g > 0 else 0.), np.linspace(0, 1, 140))
    k.tube(np.concatenate([e, e[1:2]]) + [-g * .4, 0, 0], 1.25, '#324A66', 'metal', 12, cap=False)
    k.grid(np.stack([e + [-g * .2, 0, 0], np.stack([np.full(140, x - g * .2), e[:, 1] * 0, np.clip(e[:, 2], 14, 50)], 1)]), '#1B2230', 'dark') if False else None
    frames(k, lambda c, f, kd: f[0] == 'x' and (c[0] > 0) == (g > 0), lambda c, f: x + g * .1, k.panes)


def make_bow(k, end, r):
    """a dark tangle of machines, the two prongs, and the mouth from which the tanks go out"""
    # the prongs: wrecks of plate and pipe, black with ink
    dark = lambda p, n, r_: shade(['#33475E', '#3E5876', '#2B3A50', '#4F6A78', '#47606A', '#5B4A48'][r_.integers(6)], r_.uniform(.8, 1.1))
    for s in (-1, 1):
        for i, (y, z, l, w, h) in enumerate(((13.0, 33.5, 33, 7.4, 9.0), (15.0, 25.5, 22, 5.2, 4.6), (9.0, 42.0, 24, 4.6, 4.2))):
            def prong(u, t, y=y, z=z, l=l, w=w, h=h, i=i):
                a_, q = u * TAU, (1 - t ** 2.2 * .72) * (1 + .13 * np.sin(t * 23 + i) + .08 * np.sin(t * 51))
                c_, s_ = np.cos(a_), np.sin(a_)
                e = 2 / 3.
                return np.stack([111 + (l + 10) * t + 2.2 * np.sin(a_ * 3) * t, s * (y - 4.5 * t) + w * q * np.sign(c_) * np.abs(c_) ** e, z - 2.5 * t + h * q * np.sign(s_) * np.abs(s_) ** e], 1)
            plates(k, prong, 30, int((l + 10) / 1.05), dark, seed=90 + i * 3 + s, snakes=.6, rise=1.7, low=.3, gap=.10, kind='metal')
            tip = prong(np.linspace(0, 1, 31), np.ones(31))
            c_ = tip.mean(0)
            G_ = np.stack([tip, c_ + (tip - c_) * .6 + [1.6, 0, 0], np.broadcast_to(c_ + [2.0, 0, 0], tip.shape)])
            k.grid(G_, '#26324A', 'metal')
            for _ in range(12):
                u, t = r.random(), r.uniform(.1, .95)
                p = prong(np.array([u]), np.array([t]))[0]
                o_ = p - [p[0], s * (y - 4.5 * t), z - 2.5 * t]
                o_ = o_ / np.linalg.norm(o_)
                k.tube([p - o_ * .3, p + o_ * .9 + [1.5, 0, 0], p + o_ * .9 + [r.uniform(3, 8), 0, 0], p + [r.uniform(8, 10), 0, 0] - o_ * .5], r.uniform(.2, .5), ['#6E93AC', '#26324A', '#7A5A44', '#4F6A78'][r.integers(4)], 'metal', 8)
    for i in range(90):                                                       # gear between them
        a_ = r.uniform(0, TAU)
        p = np.array([r.uniform(111.5, 119), r.uniform(-19, 19), r.uniform(17.5, 43)])
        if r.random() < .55:
            k.box(p, r.uniform(1.2, 5.0, 3), ['#33475E', '#3E5876', '#26324A', '#4F6A78', '#6B5648'][r.integers(5)], 'metal')
        else:
            k.tube([p, p + [r.uniform(1, 5), r.uniform(-5, 5), r.uniform(-4, 4)], p + [0, r.uniform(-8, 8), r.uniform(-7, 7)]], r.uniform(.3, .9), ['#5C809C', '#2B3A50', '#7A5A44'][r.integers(3)], 'metal', 9)
    for y, z, l in ((-6, 41, 26), (-2, 42, 21), (3, 41.5, 29), (7, 42, 19), (0, 38, 34)):      # feelers
        k.tube([(112, y, z), (112 + l, y * 1.1, z + 2.4)], [.35, .08], '#26324A', 'metal', 6)
    # a brow over the windows of the bridge
    k.box((114.2, 0, 52.6), (5, 42, 1.4), '#4F6A78', 'paint'), k.box((113.4, 0, 45.2), (3.4, 42, 1.2), '#33475E', 'metal')
    # the mouth: frame, teeth, lamps
    w, z0, z1 = MOUTH
    for s in (-1, 1):
        k.box((113, s * (w + .9), (z0 + z1) / 2), (3.4, 1.8, z1 - z0 + 1.2), '#8E4640', 'paint'), k.box((114.9, s * (w + .6), (z0 + z1) / 2), (.6, 1.0, z1 - z0), YELLOW, 'paint')
        for z in (6, 8.4, 10.8):
            k.box((115.3, s * (w + .6), z), (.4, .7, .7), '#FFE2A0', 'lamp')
        k.box((110, s * (w + .15), (z0 + z1) / 2), (4.2, .3, z1 - z0), '#2B3A50', 'metal')
    k.box((113, 0, z1 + .9), (3.4, 2 * w + 3.6, 1.8), '#3E5876', 'metal'), k.box((111.4, 0, z1 + .1), (1.4, 2 * w, .2), '#26324A', 'metal')
    for i, y in enumerate(np.linspace(-w + .7, w - .7, 9)):
        k.box((114.9, y, z1 + .1), (.7, 1.1, 1.3), YELLOW if i % 2 else '#2E2A2B', 'paint')


def make_roof(k, r):
    """the platform on the back, where a machine can stand"""
    z = 72.
    x0, x1, y0, y1 = -45.4, -35.6, -8.4, -1.6                                   # the head of the stair (its house is part of the inside)
    for a, b, c, d in ((-77.5, x0, -17, 17), (x1, -32.5, -17, 17), (x0, x1, -17, y0), (x0, x1, y1, 17)):
        k.box(((a + b) / 2, (c + d) / 2, z - .5), (b - a, d - c, 1.0), '#5D6A6C', 'metal')
    for a, b, c, d in ((-78, -76.5, -17.5, 17.5), (-33, -32, -17.5, 17.5), (-78, -32, -17.5, -16.6), (-78, -32, 16.6, 17.5)):
        k.box(((a + b) / 2, (c + d) / 2, z - 7), (b - a, d - c, 12), '#3A5566', 'paint')
    k.box((-32.2, 0, z + .3), (.9, 34.6, 7), '#3E5E78', 'paint'), k.box((-32.5, 0, z + 3.9), (1.5, 35, .5), YELLOW, 'paint')
    for x in np.arange(-75, -34, 5.0):
        for c, d in (((-16, 16),) if not x0 < x < x1 else ((-16, y0), (y1, 16))):
            k.box((x, (c + d) / 2, z + .03), (.35, d - c, .1), '#3E4A50', 'metal')
    a = np.linspace(0, TAU, 41)
    ring = np.stack([-62 + np.cos(a) * 11, np.sin(a) * 11, np.full(41, z + .12)], 1)
    r2 = np.stack([-62 + np.cos(a) * 9.6, np.sin(a) * 9.6, np.full(41, z + .12)], 1)
    k.quads(np.stack([r2[:-1], ring[:-1], ring[1:], r2[1:]], 1), YELLOW)
    for s in (-1, 1):
        k.box((-62, s * 4.2, z + .1), (9, 1.4, .12), YELLOW), k.box((-55, s * 16.6, z + .55), (45, .5, 1.1), '#8E4640')
        for x in np.arange(-77, -32, 4.5):
            k.tube([(x, s * 16.6, z), (x, s * 16.6, z + 1.9)], .09, YELLOW, 'metal', 6)
        for h in (1.35, 1.9):
            k.tube([(-77, s * 16.6, z + h), (-33, s * 16.6, z + h)], .07, YELLOW, 'metal', 6)
        for x in (-76, -34):
            k.box((x, s * 15.4, z + .6), (.8, .8, 1.2), '#FFE2A0', 'lamp')
    k.box((-62, 0, z + .1), (1.4, 8.4, .12), YELLOW)


# ---------------------------------------------------------------------------------------------- what moves
def make_leg():
    """one of eight: a foot as large as a house; its own zero is where it leaves the hull, it reaches 9 m down when it is out"""
    k = Skin()
    k.tube([(0, 0, .6), (0, 0, -5.4)], 1.7, '#8E8B84', 'metal', 20), k.tube([(0, 0, .5), (0, 0, -1.5)], 2.5, '#5C809C', 'paint', 20)
    k.lathe([(2.5, -1.8), (3.0, -1.8), (3.0, -1.0), (2.5, -1.0)], (0, 0, 0), '#A33A2E', 'paint', 20)
    for s in (-1, 1):
        k.tube([(s * 4.2, 0, .3), (s * 1.2, 0, -4.6)], .7, '#6B5648', 'metal', 12)
    k.box((0, 0, -6.2), (9, 6.4, 1.8), '#4F708E', 'paint'), k.box((0, 0, -7.6), (11.5, 8, 1.2), '#3A5566', 'paint'), k.box((0, 0, -8.6), (12.6, 9, .8), '#33404E', 'metal')
    for x in (-5, 5):
        for y in (-3, 3):
            k.lathe([(1.0, 0), (1.0, 1.0), (.6, 1.4), (.05, 1.4)], (x, y, -7.1), '#8E8B84', 'metal', 12)
    return k


def make_ramp():
    """the tongue of the mouth: hinge at its own zero, 22.6 m long, lies out ahead"""
    k = Skin()
    w, l = MOUTH[0] - .35, 22.6
    k.box((l / 2, 0, -.35), (l, 2 * w, .7), '#5D6A6C', 'metal')
    for x in np.arange(1.2, l, 1.3):
        k.box((x, 0, .05), (.3, 2 * w - 1.4, .12), '#3E4A50', 'metal')
    for s in (-1, 1):
        k.box((l / 2, s * (w - .25), .22), (l, .5, .5), YELLOW, 'paint'), k.tube([(0, s * (w - 1), -.6), (10, s * (w - 1), -1.0)], .3, '#8E8B84', 'metal', 10)
    k.box((l - .4, 0, -.1), (.9, 2 * w, .7), '#8E4640', 'paint')
    return k


def make_door():
    """the shutter of the mouth, let down from above behind the ramp: ribs, and two rows of windows one can really look through"""
    k = Skin()
    w, h = 2 * MOUTH[0], MOUTH[2] - MOUTH[1]
    ys, zs = np.linspace(-w / 2, w / 2, 6), [0, 1.0, 2.9, 4.3, 6.2, h]
    for i in range(5):
        for j in range(5):
            y, z, a, b = (ys[i] + ys[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2, ys[i + 1] - ys[i], zs[j + 1] - zs[j]
            if j in (1, 3):                                                   # open: posts at its sides
                for q in (-1, 1):
                    k.box((0, y + q * (a / 2 - .2), z), (.5, .4, b), '#4F6A78', 'paint')
                for q in (-1, 1):                                             # bars: nobody climbs through
                    k.box((0, y + q * (a - .8) / 6, z), (.16, .09, b), '#8E8B84', 'metal')
                k.box((0, y, z - b / 2 + .06), (.62, a - .7, .16), '#8E8B84', 'metal'), k.box((0, y, z + b / 2 - .06), (.62, a - .7, .16), '#8E8B84', 'metal')
            else:
                k.box((0, y, z), (.5, a, b), ['#4F6A78', '#46687F'][(i + j) % 2], 'paint')
                k.box((.3, y, z), (.12, a * .8, b * .6), '#3E5E78', 'paint'), k.box((-.3, y, z), (.12, a * .8, b * .6), '#5C7886', 'paint')
    for y in ys:
        k.box((0, y, h / 2), (.8, .28, h), '#33475E', 'metal')
    k.box((0, 0, .15), (.9, w, .3), YELLOW, 'paint')
    return k


def make_panes():
    """glass for those who see the ship from outside; aboard it is taken away"""
    k = Skin()
    for n in ('starboard', 'port', 'aft', 'fore'):
        k.add(HULL.get(n) or PARTS[n]().panes)
    return k


HULL = {}
def hull_part(n, f):
    def g():
        k = f()
        HULL[n] = k.panes
        return k
    return g


PARTS = dict(starboard=hull_part('starboard', lambda: make_side(1)), port=hull_part('port', lambda: make_side(-1)), aft=hull_part('aft', lambda: make_middle('aft')), fore=hull_part('fore', lambda: make_middle('fore')),
             panes=make_panes, leg=make_leg, ramp=make_ramp, door=make_door)
LEGS = [(x, s * y, 9.0) for x, y in ((72, 62), (-30, 62), (103, 23.5), (-80, 20)) for s in (-1, 1)]
RAMP = (112.2, 0, MOUTH[1] + .35)
DOOR = (110.2, 0, MOUTH[1])


def check():
    """is every room of the plan inside the skin, or inside a bay of its own"""
    for id_, face, out, x, z, by in reach():
        m = by.max()
        if m > -.3:
            print('ROOM', id_, 'reaches the skin: %.1f m past it' % m, '(a bay goes round it)' if m < 6 else 'TOO FAR', 'x %.0f z %.0f' % tuple(np.array([(a, b) for a in x for b in z])[by.argmax()]))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    t0 = time.time()
    if a[0] == 'meshes':
        for n in (a[1].split(',') if len(a) > 1 else PARTS):
            k = PARTS[n]()
            ob = k.build('SM_DH_S_' + n)
            print(n, ob['tris'], 'tris', [round(v, 1) for v in ob.dimensions], round(time.time() - t0, 1), flush=True)
            bpy.data.objects.remove(ob)
        json.dump(dict(note='Written by ArtCollection/Tools/dh_ship/ship.py. What the ship is made of outside, metres. The inside: ship_inside.json, the same form.', legs=LEGS, ramp=RAMP, door=DOOR,
                       pieces=[dict(mesh='SM_DH_S_' + n, at=[0, 0, 0], solid=n != 'panes', **({'glass': True} if n == 'panes' else {})) for n in ('starboard', 'port', 'aft', 'fore', 'panes')]),
                  open(os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data', 'ship.json'), 'w'), indent=1)
        check()
    else:
        from look import picture
        obs = {}
        check()
        for n in ('starboard', 'port', 'aft', 'fore', 'panes'):
            obs[n] = PARTS[n]().build('SM_DH_S_' + n, False)
            print(n, obs[n]['tris'], round(time.time() - t0, 1), flush=True)
        for i, p in enumerate(LEGS):
            o = PARTS['leg']().build('leg%d' % i, False); o.location = (p[0], -p[1], p[2])
        o = PARTS['ramp']().build('ramp', False); o.location = (RAMP[0], -RAMP[1], RAMP[2]); o.rotation_euler = (0, math.radians(12), 0)
        picture(a[1], a[2].split(','))
        print('done', round(time.time() - t0, 1), flush=True)
