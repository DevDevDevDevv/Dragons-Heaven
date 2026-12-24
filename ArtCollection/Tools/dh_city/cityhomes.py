"""cityhomes : the houses that can be hers. From the street they are the houses of cityhouses.py, line for line; their ground floor is hollow, with
real openings for the windows, a door that opens (a mesh of its own), rooms, floors and ceilings. home_drum_a becomes own_drum_a, and so on.
What stands in the rooms is furniture (furniture.py) and can be carried out: here is only the list of it.
Metres, the frame of the house: the street lies along -y, and seen from there x runs to the left (Unreal's axes)."""
import json
import os
import bpy
from citykit import *
import citynew as N
import cityhouses as H
import furniture as F
from citynew import BRICK, SLATE, CREAM, SAGE, STRAW

FLOOR, SPLIT, ROOF = .59, 3.70, 3.48                                     # the floor of the rooms, where the upper storeys begin, and the ceiling
T = .38                                                                  # how thick the outer walls are
HOMES = {}


def home(like, door):
    def f(fn):
        HOMES[fn.__name__] = dict(fn=fn, like=like, door=door)
        return fn
    return f


# ================================================================== walls that run round a room
def disc(o, r, n=24):
    """the same corners a turned wall of the kit has, so that nothing changes outside"""
    return [(o[0] + r * math.cos(TAU * i / n), o[1] + r * math.sin(TAU * i / n)) for i in range(n)]


def rect(c, s, r=0., seg=4):
    x, y = s[0] / 2, s[1] / 2
    if r <= 0:
        return [(c[0] - x, c[1] - y), (c[0] + x, c[1] - y), (c[0] + x, c[1] + y), (c[0] - x, c[1] + y)]
    P = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            P.append((c[0] + sx * (x - r) + r * math.cos(a), c[1] + sy * (y - r) + r * math.sin(a)))
    return P


class Loop:
    """a closed line round a house, turning left"""
    def __init__(self, pts):
        self.p = np.asarray(pts, float)
        d = np.roll(self.p, -1, 0) - self.p
        self.l = np.linalg.norm(d, axis=1)
        self.d = d / self.l[:, None]
        self.s = np.concatenate([[0], np.cumsum(self.l)])
        self.n = np.stack([self.d[:, 1], -self.d[:, 0]], 1)
        m = self.n + np.roll(self.n, 1, 0)
        self.m = m / (m * self.n).sum(1)[:, None]                         # the corner moves so far when the walls move by one

    def near(self, q):
        t = np.clip(((np.asarray(q, float) - self.p) * self.d).sum(1), 0, self.l)
        e = np.linalg.norm(self.p + self.d * t[:, None] - q, axis=1)
        i = int(e.argmin())
        return float(self.s[i] + t[i])

    def at(self, s, off=0.):
        s = s % self.s[-1]
        i = min(int(np.searchsorted(self.s, s, 'right')) - 1, len(self.p) - 1)
        t = s - self.s[i]
        if self.l[i] - t < 2e-4:                                             # marks are rounded: just before a corner is the corner
            i, t = (i + 1) % len(self.p), 0
        return self.p[i] + (self.m[i] * off if t < 2e-4 else self.d[i] * t + self.n[i] * off)

    def inner(self, off):
        return self.p + self.m * off


def hole(x, y, yaw, w, lo, hi, door=False, style=0, frame=True):
    return dict(c=V(x, y), yaw=yaw, w=w, lo=lo, hi=hi, door=door, style=style, frame=frame)


def round_hole(o, r, a, w, lo, hi, **q):
    t = math.radians(a)
    return hole(o[0] + r * math.sin(t), o[1] - r * math.cos(t), a, w, lo, hi, **q)


def strip(k, loop, S, z0, z1, o0, o1, paint, kind=None, inward=False):
    """a band of wall between the places S, at an offset below and one above"""
    P = [(*loop.at(s, o0), z0) for s in S] + [(*loop.at(s, o1), z1) for s in S]
    n = len(S)
    Q = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    k.add(P, [q[::-1] for q in Q] if inward else Q, paint, kind)


def shell(k, loop, prof, holes, dado, high=CREAM, cut=None, floor=FLOOR, top=SPLIT, roof=ROOF, t=T, room=None):
    """an outer wall with a room behind it. prof: (height, how far it swells out) from below; cut(point): true where another room is, no wall there.
    room(point): the paint of the room that lies on the outer side there, or None: such a stretch stands straight and is finished like an inner wall"""
    side = lambda s: room(loop.at(s, .12)) if room else None
    L = loop.s[-1]
    for h in holes:                                                          # where along the wall each opening is
        u = V(math.cos(math.radians(h['yaw'])), math.sin(math.radians(h['yaw'])))
        h['s'] = loop.near(h['c'] - u * h['w'] / 2), loop.near(h['c'] + u * h['w'] / 2)
        h['u'] = u
    free = lambda s: min([min((s - e) % L, (e - s) % L) for h in holes for e in (*h['s'], (h['s'][0] + ((h['s'][1] - h['s'][0]) % L) / 2) % L)] or [1])
    s0 = max(np.linspace(0, L, 400, endpoint=False), key=free)               # the line is begun where no opening is
    rel = lambda s: (s - s0) % L
    span = [(rel(h['s'][0]), rel(h['s'][1]), h) for h in holes]
    B = sorted({round(q, 4) for q in [0., L] + [rel(s) for s in loop.s[:-1]] + [e for a, b, _ in span for e in (a, b)]})
    B = [b for i, b in enumerate(B) if i == 0 or b - B[i - 1] > .002]
    if cut:                                                                  # where walls run into each other they end to the hand's breadth
        B = sorted(set(B) | {round(a + (b - a) * j / max(1, int((b - a) / .10)), 4) for a, b in zip(B[:-1], B[1:]) for j in range(1, int((b - a) / .10))})
    off = lambda z: float(np.interp(z, [q[0] for q in prof], [q[1] for q in prof]))
    zs = lambda lo, hi, more: sorted({round(q, 4) for q in [lo, hi] + [q for q in more if lo < q < hi]})
    was, k.quiet = k.quiet, k.quiet + 1
    solid = []
    for a, b in zip(B[:-1], B[1:]):
        m = (a + b) / 2
        if cut and cut(loop.at(s0 + m, -t / 2)):
            solid.append(None)
            continue
        h = next((h for x, y, h in span if x < m < y), None)
        solid.append((a, b, h))
        S = [s0 + a, s0 + b]
        gaps = [(h['lo'], h['hi'])] if h else []
        there = side(s0 + m)
        shut = lambda q: not any(x < q < y for x, y in gaps)
        Z = zs(prof[0][0], top, [q[0] for q in prof] + [q for g in gaps for q in g])
        mass, k.mass = k.mass, True
        for x, y in zip(Z[:-1], Z[1:]):
            if shut((x + y) / 2) and not there:
                strip(k, loop, S, x, y, off(x), off(y), 'wall', 'wall')
        k.mass = mass
        k.indoor += 1
        if there:
            Z = zs(prof[0][0], top, [floor + .95] + [q for g in gaps for q in g])
            for x, y in zip(Z[:-1], Z[1:]):
                if shut((x + y) / 2):
                    strip(k, loop, S, x, y, 0, 0, there if y <= floor + .951 else high, 'paint')
            for x, y, o, p in ((floor, floor + .13, .035, 'wood'), (floor + .92, floor + 1.0, .045, 'wood'), (roof - .16, roof, .03, there)):
                if shut((x + y) / 2):
                    strip(k, loop, S, x, y, o, o, p)
                    for z, up in ((y, 1), (x, 0)):
                        P = [(*loop.at(s, 0), z) for s in S] + [(*loop.at(s, o), z) for s in S]
                        k.add(P, [(0, 1, 3, 2) if up else (0, 1, 3, 2)[::-1]], p)
        Z = zs(floor - .06, roof + .05, [floor + .95] + [q for g in gaps for q in g])
        for x, y in zip(Z[:-1], Z[1:]):
            if shut((x + y) / 2):
                strip(k, loop, S, x, y, -t, -t, dado if y <= floor + .951 else high, 'paint', True)
        for x, y, o, p in ((floor, floor + .13, .035, 'wood'), (floor + .92, floor + 1.0, .045, 'wood'), (roof - .16, roof, .03, dado)):      # skirting, a rail, and a painted line under the ceiling
            if shut((x + y) / 2):
                strip(k, loop, S, x, y, -t - o, -t - o, p, None, True)
                for z, up in ((y, 1), (x, 0)):
                    P = [(*loop.at(s, -t), z) for s in S] + [(*loop.at(s, -t - o), z) for s in S]
                    k.add(P, [(0, 1, 3, 2)[::-1] if up else (0, 1, 3, 2)], p)
        if h:                                                                # the top of the opening, and the sill
            for z, up in ((h['hi'], 0), (h['lo'], 1)):
                P = [(*loop.at(s, -.22 if h['frame'] else 0 if there else off(z)), z) for s in S] + [(*loop.at(s, -t), z) for s in S]
                k.add(P, [(0, 1, 3, 2) if up else (0, 1, 3, 2)[::-1]], high, 'paint')
        k.indoor -= 1
    k.indoor += 1
    for a, b, h in span:                                                     # its sides
        for s, left in ((a, 1), (b, 0)):
            if cut and cut(loop.at(s0 + s, -t / 2)):
                continue
            Z = zs(h['lo'], h['hi'], [q[0] for q in prof])
            for x, y in zip(Z[:-1], Z[1:]):
                o = (-.22, -.22) if h['frame'] else (0, 0) if side(s0 + s) else (off(x), off(y))
                P = [(*loop.at(s0 + s, o[0]), x), (*loop.at(s0 + s, -t), x), (*loop.at(s0 + s, -t), y), (*loop.at(s0 + s, o[1]), y)]
                k.add(P, [(0, 1, 2, 3) if left else (3, 2, 1, 0)], high, 'paint')
    k.indoor -= 1
    # what stands in the way: a block for every stretch that hardly bends; windows are closed for people, doorways open
    run = []

    def close():
        if run:
            S = [run[0][0]] + [e[1] for e in run]
            k.hull([(*loop.at(s0 + s, 0 if o > 0 and side(s0 + s) else o), z) for s in S for z, o in ((prof[0][0] - .3, off(prof[0][0])), (min(2.0, top), off(2.0)), (top, off(top)), (prof[0][0] - .3, -t), (top, -t))])
        run.clear()
    for e in solid:
        if e is None or (e[2] and e[2]['door']):
            close()
            if e:
                h = e[2]
                k.hull([(*loop.at(s0 + s, o), z) for s in e[:2] for z in (h['hi'], top) for o in (off(z), -t)])
            continue
        if run:
            d0, d1 = [loop.at(s0 + q[1]) - loop.at(s0 + q[0]) for q in (run[0], e)]
            bend = abs(math.degrees(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0 @ d1)))
            if bend > 3 or bool(side(s0 + run[0][0] + .01)) != bool(side(s0 + e[1] - .01)):
                close()
        run.append(e)
    close()
    for h in holes:
        if h['frame'] and not (cut and cut(loop.at(sum(h['s']) / 2 if h['s'][1] > h['s'][0] else h['s'][1], -t / 2))):
            (doorway if h['door'] else window)(k, loop, h, t, off)
    k.quiet = was


def _out(loop, h, off):
    """how far the wall stands out before the opening, seen from its middle"""
    n = V(h['u'][1], -h['u'][0])
    return max(float((loop.at(s, off(z)) - h['c']) @ n) for s in (*h['s'], loop.near(h['c'])) for z in (h['lo'], h['hi'], (h['lo'] + h['hi']) / 2))


def window(k, loop, h, t, off):
    """the kit's window without its glass: bars, and the desert air"""
    e, w, hh, z = _out(loop, h, off), h['w'], h['hi'] - h['lo'], (h['lo'] + h['hi']) / 2
    with k.push((*h['c'], 0), h['yaw']):
        with k.push((0, -e, 0)):
            k.quad = lambda *a, **q: None
            k._window(0, z, w, hh, h['style'], 'trim')
            del k.quad
            for x in ((0,) if w < 1.4 else (-w / 4, w / 4)):
                k.box((x, .10, z), (.045, .05, hh), 'wood')
            for q in (-.17, .17) if hh > 1.2 else (0,):
                k.box((0, .10, z + q * hh), (w, .045, .045), 'wood')
        k.indoor += 1
        for s in (-1, 1):
            k.box((s * (w / 2 + .06), t + .02, z), (.12, .05, hh + .24), 'wood')
        k.box((0, t + .02, z + hh / 2 + .06), (w + .30, .06, .12), 'wood'), k.box((0, t + .05, z - hh / 2 - .03), (w + .34, .20, .06), 'wood2')
        k.indoor -= 1


def doorway(k, loop, h, t, off):
    """the frame of the kit's door, without the leaf"""
    e, w, hh = _out(loop, h, off), h['w'], h['hi'] - h['lo']
    with k.push((*h['c'], h['lo']), h['yaw']):
        with k.push((0, -e, 0)):
            for s in (-1, 1):
                k.box((s * (w / 2 + .14), -.03, hh / 2), (.28, .66, hh), 'trim')
                k.block((s * (w / 2 + .14), -.03, hh / 2), (.28, .66, hh))
            k.box((0, -.09, hh + .16), (w + .9, .82, .32), 'trim')
            if h['style'] == 1:
                r = w * .5 + .30
                c = r * .92
                k.half_moon(0, hh + .30, r, c, -.34, .30, 'trim'), k.half_moon(0, hh + .30, r * .80, c * .78, -.42, 0, 'trim'), k.half_moon(0, hh + .33, r * .60, c * .56, -.45, 0, 'lamp')
                k.box((0, -.45, hh + .33 + c * .28), (.06, .06, c * .56), 'trim')
            k.box((0, -.62, FLOOR - h['lo'] - .22), (w + 1.1, 1.0, .40), 'wall3')
        k.indoor += 1
        for s in (-1, 1):
            k.box((s * (w / 2 + .07), t + .02, hh / 2 + .05), (.16, .06, hh + .1), 'wood')
        k.box((0, t + .02, hh + .10), (w + .44, .08, .16), 'wood')
        k.box((0, t / 2 - e / 2, FLOOR - h['lo'] - .012), (w, t + e + .3, .03), 'wood2')
        k.indoor -= 1


# ================================================================== rooms
def chord(P, x):
    """where a line at x runs through a room"""
    Y = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        if (a[0] - x) * (b[0] - x) <= 0 and abs(a[0] - b[0]) > 1e-6:
            Y.append(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
    return (min(Y), max(Y)) if len(Y) > 1 else None


def planks(k, P, z, seed, tones=('wood', '#7E5838', '#94693F', '#84603F', '#775236'), w=.27):
    """a floor of planks of uneven length, cut to the shape of the room, and what carries it"""
    r = np.random.default_rng(seed)
    P = np.asarray(P)
    k.add([(x, y, z - .012) for x, y in P], [tuple(range(len(P)))], 'soot')
    x0, x1 = P[:, 0].min(), P[:, 0].max()
    n = int(round((x1 - x0) / w))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        C = [c for c in (chord(P, a + .004), chord(P, b - .004), chord(P, (a + b) / 2)) if c]
        if not C:
            continue
        y0, y1 = max(min(c[0] for c in C), max(c[0] for c in C) - .22) - .04, min(max(c[1] for c in C), min(c[1] for c in C) + .22) + .04
        y = y0 - r.uniform(0, 2)
        while y < y1:
            e = y + r.uniform(1.7, 3.4)
            q0, q1 = max(y, y0), min(e, y1)
            if q1 - q0 > .05:
                k.box(((a + b) / 2, (q0 + q1) / 2, z - .008), (b - a - .010, q1 - q0 - .010, .016), tones[int(r.integers(len(tones)))], 'paint')
            y = e
    m = P.mean(0)
    k.hull([(m[0] + (x - m[0]), m[1] + (y - m[1]), q) for x, y in P[::max(1, len(P) // 24)] for q in (.2, z)])


def beams(k, P, z, paint, step=1.15, wood='wood'):
    """a ceiling with beams along y"""
    P = np.asarray(P)
    k.add([(x, y, z) for x, y in P], [tuple(range(len(P)))[::-1]], paint, 'paint')
    x0, x1 = P[:, 0].min(), P[:, 0].max()
    n = max(2, int(round((x1 - x0) / step)))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        c = chord(P, x)
        if c and c[1] - c[0] > .8:
            k.box((x, (c[0] + c[1]) / 2, z - .075), (.15, c[1] - c[0], .15), wood)


def partition(k, a, b, doors, dado, high=CREAM, t=.18, top=ROOF, other=None):
    """an inner wall from a to b with open doorways (distance along it, width, height)"""
    a, b = V(*a), V(*b)
    L = float(np.linalg.norm(b - a))
    yaw = math.degrees(math.atan2(*(b - a)[::-1]))
    with k.push((*((a + b) / 2), FLOOR), yaw):
        H_ = top - FLOOR + .04
        hs = [(d - L / 2, w, h) for d, w, h in doors]
        N.wall(k, L, H_, t, hs, high, -.03) if False else None
        x = -L / 2
        for c, w, h in sorted(hs) + [(L, L, 0)]:
            e = min(c - w / 2, L / 2)
            if e - x > .02:
                m, q = (x + e) / 2, e - x
                k.box((m, 0, (H_ + .95) / 2), (q, t, H_ - .95), high, 'paint'), k.box((m, 0, .46), (q, t, .98), dado, 'paint')
                k.box((m, 0, .065), (q, t + .07, .13), 'wood'), k.box((m, 0, .96), (q, t + .09, .08), 'wood')
                k.block((m, 0, H_ / 2), (q, t, H_))
            if c >= L:
                break
            k.box((c, 0, (h + H_) / 2), (w, t, H_ - h), high, 'paint'), k.block((c, 0, (h + H_) / 2), (w, t, H_ - h))
            for s in (-1, 1):
                k.box((c + s * (w / 2 + .03), 0, h / 2), (.14, t + .10, h), 'wood')
            k.box((c, 0, h + .05), (w + .34, t + .14, .15), 'wood2')
            x = c + w / 2


def steps(k, x, y, w):
    """from the street up to the threshold"""
    k.stairs((x, y - 1.15, 0), 0, w, .55, 1.15)


# ================================================================== the furnishing: what stands where when it becomes hers
class Lay:
    def __init__(self):
        self.L = []

    def put(self, i, x, y, yaw=0., z=0.):
        self.L.append((i, x, y, yaw, FLOOR + z))
        return self

    def on(self, o, r, a, i, more=0., z=0.):
        """with its back to a round wall, at an angle"""
        q = SIZES[i]
        w, back = q['size']['x'] / 200, (q['middle']['y'] + q['size']['y'] / 2) / 100
        d = math.sqrt(max(r * r - w * w, .1)) - back - .06 - more
        t = math.radians(a)
        return self.put(i, o[0] + d * math.sin(t), o[1] - d * math.cos(t), (a + 180 + 180) % 360 - 180, z)

    def flat(self, i, x, y, side, more=0., z=0.):
        """with its back to a straight wall. side: where the wall is, n s e w (n: +y); x, y: a point of the wall"""
        back = (SIZES[i]['middle']['y'] + SIZES[i]['size']['y'] / 2) / 100 + .02 + more
        dx, dy, yaw = dict(n=(0, -1, 0), s=(0, 1, 180), e=(-1, 0, -90), w=(1, 0, 90))[side]
        return self.put(i, x + dx * back, y + dy * back, yaw, z)


SIZES = {}


def way(x0, y0, x1, y1, w=.9):
    """a stretch of floor that has to stay free"""
    L = math.hypot(x1 - x0, y1 - y0)
    return dict(at=((x0 + x1) / 2, (y0 + y1) / 2), half=(L / 2, w / 2), yaw=math.degrees(math.atan2(y1 - y0, x1 - x0)))


def _drum(k, R, high, m, dado, second, tall):
    """the turned house: one round floor, a wall across it, and the washroom behind. m: -1 turns the plan round"""
    was = k.lathe_house, k.around, k.door
    once = dict(n=0)

    def house(prof, paint='wall', o=(0, 0, 0), n=24, solid=True):
        once['n'] += 1
        if once['n'] == 1:                                                   # the body: only what is over the ground floor stays solid
            r = float(np.interp(SPLIT, [q[1] for q in prof], [q[0] for q in prof]))
            once['prof'] = [(z, a - R) for a, z in prof if z < SPLIT] + [(SPLIT, r - R)]
            prof = [(r, SPLIT)] + [q for q in prof if q[1] > SPLIT]
        was[0](prof, paint, o, n, solid)

    def round_(o, r, z, n, fn, a0=0., skip=()):
        once['round'] = once.get('round', 0) + 1
        if once['round'] != 2:                                               # the second ring of windows is the one of the ground floor
            was[1](o, r, z, n, fn, a0, skip)
    k.lathe_house, k.around, k.door = house, round_, lambda *a, **q: None
    H.home_drum(k, tall)
    del k.lathe_house, k.around, k.door
    holes = [round_hole((0, 0), R, 30 * i, 1.0, 1.5, 2.9, style=3 if i % 3 else 0) for i in range(1, 12)]
    holes.append(hole(0, -R, 0, 1.5, .42, 2.92, door=True, style=1))
    loop = Loop(disc((0, 0), R))
    shell(k, loop, once['prof'], holes, dado)
    r = R - T
    I = loop.inner(-T)
    with N.inside(k):
        planks(k, loop.inner(-T + .1), FLOOR, 7 + tall), beams(k, loop.inner(-T + .1), ROOF, CREAM)
        y = r * .259
        x = r * .966
        partition(k, (-x - .1, y), (x + .1, y), sorted([(x + .1 - .55 * m, 1.05, 2.1), (x + .1 + 2.55 * m, .92, 2.1)]), dado)
        partition(k, (1.42 * m, y + .09), (1.42 * m, r * .966 + .08), [], second)
        # tiles where water is
        for i in range(12):
            for j in range(12):
                a, b = 1.72 + .34 * i, y + .30 + .34 * j
                if math.hypot(a + .17, b + .17) < r - .12:
                    k.box((a * m, b, FLOOR + .006), (.325, .325, .014), ('cream', SLATE)[(i + j) % 2], 'paint')
    steps(k, 0, -7.2, 2.6)
    return r, y


def _drum_ways(r, y, m):
    return [way(0, -r, 0, -.4, 1.2), way(0, -.4, -.55 * m, y + .9, 1.0), way(0, -.4, 2.55 * m, y - .5, .9), way(2.55 * m, y - .5, 2.55 * m, y + .8, .85)]


@home('home_drum_a', (0, -6.42, 1.5, 2.5, 'teal'))
def own_drum_a(k):
    r, y = _drum(k, 6.0, 7.2, 1, SAGE, SLATE, 0)
    O, L = (0, 0), Lay()
    # she comes in between the table and the kitchen; the sitting corner is on the left
    L.put('FurRugLong', -3.0, -1.1, 90), L.on(O, r, -75, 'FurSofa'), L.put('FurTableLow', -2.95, -1.15), L.on(O, r, -45, 'FurShelf'), L.put('FurPouf', -2.1, -2.3, 60), L.on(O, r, -105 + 9, 'FurLampFloor', .1)
    L.on(O, r, 45, 'FurStove'), L.on(O, r, 63, 'FurCounter'), L.on(O, r, 82, 'FurSink'), L.put('FurTableRound', 2.35, -1.75), L.put('FurChair', 2.35, -.92, 0), L.put('FurChair', 1.46, -2.50, 135)
    L.put('FurLampHang', 2.35, -1.75, 0, ROOF - FLOOR), L.put('FurTeaSet', 2.45, -1.75, 20, .755), L.on(O, r, -18, 'FurRack'), L.flat('FurTapestry', -3.1, y - .10, 'n', -.0, 1.85)
    L.flat('FurCabinet', -3.0, y - .13, 'n'), L.put('FurBooks', -3.2, y - .36, 10, .955)
    # the bedroom
    L.on(O, r, -165, 'FurBedLow'), L.on(O, r, -148, 'FurNightstand'), L.flat('FurWardrobe', 1.42 - .13, 3.05, 'e'), L.put('FurRugSmall', -2.6, 3.0, 20), L.flat('FurDesk', -3.35, y + .13, 's'), L.on(O, r, 173, 'FurPlant', .2)
    # the washroom
    L.on(O, r, 135, 'FurTub'), L.flat('FurBasin', 1.42 + .13, 2.55, 'w'), L.flat('FurPrivy', 1.42 + .13, 3.44, 'w'), L.put('FurLampShade', -2.3, 3.5, 0, ROOF - FLOOR), L.put('FurLampShade', 2.8, 3.0, 0, ROOF - FLOOR)
    return dict(rooms=[dict(name='', at=(0, 0), round=r)], ways=_drum_ways(r, y, 1), pieces=L.L)


@home('home_drum_b', (0, -6.72, 1.5, 2.5, 'red'))
def own_drum_b(k):
    r, y = _drum(k, 6.3, 10.4, -1, BRICK, SAGE, 1)
    O, L = (0, 0), Lay()
    # the plan turned round, and somebody who works at home
    L.put('FurRugRound', 2.9, -1.4), L.on(O, r, 74, 'FurSofaLong'), L.put('FurTableLow', 2.95, -1.45), L.put('FurArmchair', 1.75, -2.9, 150), L.on(O, r, 45, 'FurShelfWide'), L.on(O, r, 97, 'FurLampFloor', .1), L.on(O, r, 20, 'FurVase', .1)
    L.on(O, r, -45, 'FurCounter'), L.on(O, r, -63, 'FurStove'), L.on(O, r, -80, 'FurSink'), L.put('FurTableDining', -2.45, -1.7, 90), L.put('FurChair', -1.72, -1.25, -90 + 180 - 180), L.put('FurChair', -3.2, -1.25, 90), L.put('FurChair', -3.2, -2.2, 90)
    L.put('FurLampShade', -2.45, -1.7, 0, ROOF - FLOOR), L.put('FurLantern', -2.45, -1.4, 0, .765), L.on(O, r, -20, 'FurRack'), L.flat('FurClock', 1.75, y - .10, 'n', 0, 1.95)
    L.flat('FurDrafting', 3.7, y - .13, 'n', .35)
    L.on(O, r, 165, 'FurBedWide'), L.on(O, r, 142, 'FurNightstand'), L.flat('FurWardrobe', -1.42 + .13, 3.05, 'w'), L.on(O, r, 128, 'FurVase', .1), L.put('FurRugLong', 2.3, 2.75, 90), L.flat('FurTrunk', 3.0, y + .13, 's'), L.flat('FurMirror', 4.5, y + .13, 's'), L.flat('FurPicture', 3.0, y + .10, 's', 0, 1.75)
    L.on(O, r, -135, 'FurTub'), L.flat('FurBasin', -1.42 - .13, 2.7, 'e'), L.flat('FurPrivy', -1.42 - .13, 3.95, 'e'), L.put('FurLampShade', 2.2, 3.3, 0, ROOF - FLOOR), L.put('FurLampShade', -2.9, 3.1, 0, ROOF - FLOOR)
    return dict(rooms=[dict(name='', at=(0, 0), round=r)], ways=_drum_ways(r, y, -1), pieces=L.L)


@home('home_trio', (.2, -7.2, 1.5, 2.5, 'red'))
def own_trio(k):
    """three round rooms: the small one is the hall, the great one to the right for living, the left one for sleeping"""
    D = [((-4.6, 1.2), 4.7, 12.5), ((3.6, 1.8), 5.2, 8.2), ((.2, -3.2), 3.6, 5.2)]
    was = k.lathe_house, k.around
    prof, c = [], dict(r=0)

    def house(P, paint='wall', o=(0, 0, 0), n=24, solid=True):
        if P[0][1] < 1:
            r = float(np.interp(SPLIT, [q[1] for q in P], [q[0] for q in P]))
            prof.append([(z, a - D[len(prof)][1]) for a, z in P if z < SPLIT] + [(SPLIT, r - D[len(prof)][1])])
            P = [(r, SPLIT)] + [q for q in P if q[1] > SPLIT]
            c['r'] = 0
        was[0](P, paint, o, n, solid)

    def round_(o, r, z, n, fn, a0=0., skip=()):
        c['r'] += 1
        if c['r'] > 1:                                                       # the first ring of each drum is on the ground floor
            was[1](o, r, z, n, fn, a0, skip)
    k.lathe_house, k.around, k.door = house, round_, lambda *a, **q: None
    H.home_trio(k, 0)
    del k.lathe_house, k.around, k.door
    away = lambda p, me, more: any(math.hypot(p[0] - o[0], p[1] - o[1]) < r + more for j, (o, r, _) in enumerate(D) if j != me)
    rank = (1, 0, 2)                                                         # whose wall stands where two rooms meet
    loops = [Loop(disc(o, r)) for o, r, _ in D]
    paints = (SLATE, BRICK, SAGE)
    into = {0: (47.5,), 1: (-34.2,), 2: ()}
    for i, (o, r, _) in enumerate(D):
        holes = []
        for j in range(8):
            a = 22 + 45 * j
            t = math.radians(a)
            u = V(math.cos(t), math.sin(t))
            p = V(o[0] + r * math.sin(t), o[1] - r * math.cos(t))
            if not (i == 2 and j in (3, 4, 5)) and not any(away(p + u * e + V(math.sin(t), -math.cos(t)) * f, i, .10) for e in (-.62, 0, .62) for f in (0, .25)):
                holes.append(round_hole(o, r, a, .95, 1.8, 3.2, style=3))
        for a in into[i]:
            holes.append(round_hole(o, r, a, 1.25, .5, 2.8, door=True, frame=False))
        if i == 2:
            holes.append(hole(.2, -6.8, 0, 1.5, .42, 2.92, door=True, style=1))
        shell(k, loops[i], prof[i], holes, paints[i], cut=lambda p, i=i: any(rank[j] < rank[i] and math.hypot(p[0] - D[j][0][0], p[1] - D[j][0][1]) < D[j][1] - T * .5 for j in range(3) if j != i),
              room=lambda p, i=i: next((paints[j] for j in range(3) if j != i and rank[j] > rank[i] and math.hypot(p[0] - D[j][0][0], p[1] - D[j][0][1]) < D[j][1] - T), None))
    r0, r1, r2 = [r - T for _, r, _ in D]
    with N.inside(k):
        for i, z in ((2, 0), (0, .006), (1, .012)):
            planks(k, loops[i].inner(-T + .1), FLOOR + z, 21 + i, ('#94693F', '#A47A4C', '#8A6039') if i == 2 else ('wood', '#7E5838', '#94693F', '#84603F', '#775236')), beams(k, loops[i].inner(-T + .1), ROOF - z, CREAM)
        for i, a in ((0, 47.5), (1, -34.2)):                                 # the frames of the two inner doorways
            o, r = D[i][0], D[i][1]
            t = math.radians(a)
            with k.push((o[0] + (r - T / 2) * math.sin(t), o[1] - (r - T / 2) * math.cos(t), FLOOR), a):
                for s in (-1, 1):
                    k.box((s * .66, 0, 1.12), (.14, T + .26, 2.24), 'wood')
                k.box((0, 0, 2.27), (1.70, T + .32, .16), 'wood2'), k.box((0, 0, 0), (1.25, T + .40, .04), 'wood2')
        partition(k, (-4.6 - r0 - .1, 1.24), (-4.52, 1.24), [], BRICK), partition(k, (-4.6, 1.15), (-4.6, 1.2 + r0 + .08), [(1.0, .92, 2.1)], BRICK)
        for i in range(13):
            for j in range(13):
                a, b = -4.88 - .34 * i, 1.55 + .34 * j
                if math.hypot(a - .1 + 4.6, b + .17 - 1.2) < r0 - .16:
                    k.box((a, b, FLOOR + .012), (.325, .325, .014), ('cream', SAGE)[(i + j) % 2], 'paint')
    steps(k, .2, -8.0, 2.6)
    A, B, C, L = D[0][0], D[1][0], D[2][0], Lay()
    L.on(C, r2, -52, 'FurBench'), L.on(C, r2, 40, 'FurRack'), L.put('FurRugSmall', .2, -4.7, 0), L.put('FurLampShade', .1, -3.4, 0, ROOF - FLOOR), L.on(C, r2, 72, 'FurPalm', .5)
    L.put('FurRugWide', 5.7, 1.5, 90), L.on(B, r1, 90, 'FurSofaLong'), L.put('FurTableLow', 5.6, 1.8), L.put('FurArmchair', 4.6, 3.55, -20), L.on(B, r1, 134.5, 'FurShelfWide'), L.on(B, r1, 60, 'FurRadio' if False else 'FurLampFloor', .1)
    L.on(B, r1, 180, 'FurCounter'), L.on(B, r1, 200, 'FurStove'), L.on(B, r1, 162, 'FurSink'), L.put('FurTableDining', 1.9, 1.9, 90), L.put('FurChair', 1.15, 2.35, 90), L.put('FurChair', 1.15, 1.45, 90), L.put('FurChair', 2.65, 1.9, -90), L.put('FurLampHang', 1.9, 1.9, 0, ROOF - FLOOR), L.put('FurAgave', 1.9, 2.4, 0, .765)
    L.on(B, r1, 25, 'FurPlanter'), L.on(B, r1, 42, 'FurCabinet')
    L.on(A, r0, -45, 'FurBedCanopy'), L.on(A, r0, -20, 'FurNightstand'), L.on(A, r0, -75, 'FurTrunk'), L.on(A, r0, 8, 'FurMirror', .1), L.put('FurRugRound', -4.2, -.3), L.put('FurLampShade', -4.2, -.2, 0, ROOF - FLOOR), L.flat('FurWardrobe', -4.6 + .13, 4.15, 'w')
    L.on(A, r0, -135, 'FurTub'), L.flat('FurBasin', -7.0, 1.24 + .13, 's'), L.on(A, r0, -166, 'FurPrivy'), L.put('FurLampShade', -6.3, 2.9, 0, ROOF - FLOOR)
    inner = lambda i, a, q: (D[i][0][0] + (D[i][1] - T / 2 + q) * math.sin(math.radians(a)), D[i][0][1] - (D[i][1] - T / 2 + q) * math.cos(math.radians(a)))
    W = [way(.2, -7, .2, -3.6, 1.2), way(.2, -3.6, *inner(0, 47.5, -.9), 1.0), way(.2, -3.6, *inner(1, -34.2, -.9), 1.0), way(-2.9, -.5, -3.5, 2.15, .8), way(-3.5, 2.15, -5.5, 2.15, .8)]
    return dict(rooms=[dict(name='', at=o, round=r - T) for o, r, _ in (D[1], D[0], D[2])], ways=W, pieces=L.L)


@home('home_vaults', (0, -5.72, 1.35, 2.35, 'red'))
def own_vaults(k):
    """three long rooms under barrels: living in the middle, sleeping on the left, cooking and working on the right"""
    was = k.box, k.door, k.window
    n = dict(b=0)

    def box(c, s, paint, kind=None, R=None, solid=False):
        if s[1] == 12 and paint == 'wall':
            return
        was[0](c, s, paint, kind, R, solid)

    def door(x, w=1.5, h=2.5, *a, **q):
        n['b'] += 1
        if n['b'] != 2:                                                      # the doors of the side rooms stay, and stay shut
            was[1](x, w, h, *a, **q)

    def win(x, z, w=1.1, h=1.5, style=0, trim='trim'):
        if z > 3.5:
            was[2](x, z, w, h, style, trim)
    tank = k.tank
    k.box, k.door, k.window = box, door, win
    k.tank = lambda o, *a, **q: tank((o[0] + .55, *o[1:]), *a, **q)          # it stood half in the barrel, which nobody saw from outside
    vault = k.vault

    def barrel(x0, x1, y0, y1, z, h, paint, n=9, *a, **q):                   # hollow for whoever is in it: what hangs, hangs from the barrel itself
        q['solid'] = False
        vault(x0, x1, y0, y1, z, h, paint, n, *a, **q)
        cx, rx, t = (x0 + x1) / 2, (x1 - x0) / 2, .35
        arc = [[(cx - (rx - d) * math.cos(b), y, z + (h - d) * math.sin(b)) for d in (0, t) for y in (y0, y1)] for b in np.linspace(0, PI, n + 1)]
        for i in range(n):
            k.hull(arc[i] + arc[i + 1])
        for y in (y0 + .25, y1 - .25):
            k.hull([(cx - (rx - t) * math.cos(b), y + e, z + (h - t) * math.sin(b)) for b in np.linspace(0, PI, 7) for e in (0, .2 if y > (y0 + y1) / 2 else -.2)])
    k.vault = barrel
    H.home_vaults(k, 0)
    del k.box, k.door, k.window, k.tank, k.vault
    hs, X = (3.6, 4.4, 3.2), (-8, 0, 8)
    dados = (SLATE, STRAW, SAGE)
    with N.inside(k):
        for i in range(3):
            planks(k, rect((X[i], .3), (7.7 - 2 * T + .2, 12 - 2 * T + .2)), FLOOR, 40 + i)
    for i in range(3):
        x, top = X[i], hs[i] + .42
        H_ = []
        if i == 1:
            H_ += [hole(-2.6, -5.7, 0, .8, 1.65, 2.95), hole(2.6, -5.7, 0, .8, 1.65, 2.95), hole(0, -5.7, 0, 1.35, .5, 2.85, door=True)]
        else:
            H_ += [hole(x + 1.5, -5.7, 0, 1.2, 1.6, 3.0, style=4)]
        H_ += [hole(x + s * 1.5, 6.3, 180, 1.1, 1.75, 3.05) for s in (-1, 1)]
        for s in (-1, 1):
            if x + s * 8 in (-16, 16):
                H_ += [hole(x + s * 3.85, q, 90 * s, 1.0, 1.75, 3.05, style=3) for q in (-3.6, 0, 3.6)]
            else:
                H_ += [hole(x + s * 3.85, -1.4, 90 * s, 1.5, .5, 2.75, door=True, frame=False)]
        shell(k, Loop(rect((x, .3), (7.7, 12))), [(.4, 0), (top, 0)], H_, dados[i], top=top, roof=top - .02)
    with N.inside(k):
        for s in (-1, 1):                                                    # the deep passages between the vaults
            for q in (-1, 1):
                k.box((s * 4.0, -1.4 + q * .80, 1.67), (1.12, .12, 2.24), 'wood')
            k.box((s * 4.0, -1.4, 2.79), (1.20, 1.80, .14), 'wood2'), k.box((s * 4.0, -1.4, FLOOR - .013), (1.24, 1.5, .04), 'wood2'), k.block((s * 4.0, -1.4, FLOOR - .1), (1.1, 1.5, .2))
            for q in (-1, 1):
                k.block((s * 4.0, -1.4 + q * .95, 1.7), (.4, .3, 2.6))
        for i in range(3):                                                   # beams where the barrels begin
            for q in (-3.4, .3, 4.0) + ((2.6,) if i == 2 else ()):
                k.box((X[i], q, hs[i] + .34), (7.0, .16, .20), 'wood'), k.block((X[i], q, hs[i] + .34), (7.0, .16, .20))
        partition(k, (-11.55, 1.9), (-4.4, 1.9), [(2.0, .92, 2.1), (5.6, 1.0, 2.1)], SLATE, top=hs[0] + .4), partition(k, (-8, 1.99), (-8, 6.0), [], BRICK, top=hs[0] + .4)
        for s, y0 in ((0, 0),):
            for i in range(10):
                for j in range(12):
                    k.box((-11.27 + .34 * i, 2.22 + .325 * j, FLOOR + .006), (.325, .312, .014), ('cream', SLATE)[(i + j) % 2], 'paint')
    steps(k, 0, -6.8, 2.6)
    L = Lay()
    w = 3.85 - T
    L.put('FurRugWide', 0, 1.6), L.flat('FurSofaLong', 0, 6.3 - T, 'n', .05), L.put('FurTableLow', 0, 4.1), L.put('FurSofa', -2.3, 2.6, 90), L.put('FurArmchair', 2.3, 2.9, -90), L.flat('FurShelfWide', w, .9, 'e'), L.flat('FurShelf', -w, 4.7, 'w'), L.put('FurLampFloor', 2.9, 5.3)
    L.flat('FurTapestry', 0, 6.3 - T, 'n', 0, 2.05), L.flat('FurRack', -w, -4.4, 'w', .1), L.flat('FurCabinet', w, -4.0, 'e'), L.flat('FurClock', w, -4.0, 'e', 0, 1.75), L.put('FurLampHang', 0, .3, 0, hs[1] + .24 - FLOOR), L.put('FurPalm', -2.6, .4), L.flat('FurBench', -w, -3.2, 'w'), L.flat('FurVase', w, -5.0, 'e', .1), L.put('FurRugSmall', 0, -4.4)
    L.flat('FurBedCanopy', -8 - w, -3.0 + 1.2, 'w'), L.flat('FurNightstand', -8 - w, -.4 + .05, 'w'), L.flat('FurWardrobe', -8 + w, -4.0, 'e'), L.put('FurRugLong', -7.5, -3.9, 90), L.flat('FurTrunk', -9.0, -5.7 + T, 's'), L.put('FurLampShade', -8, -3.4, 0, hs[0] + .24 - FLOOR), L.flat('FurMirror', -8 + w, .7, 'e')
    L.flat('FurTub', -9.8, 6.3 - T, 'n', .05), L.flat('FurBasin', -8.13, 3.3, 'e'), L.flat('FurPrivy', -8 - w, 3.0, 'w'), L.put('FurLampShade', -9.8, 4.0, 0, hs[0] + .24 - FLOOR)
    L.flat('FurShelfWide', -8 + w, 4.4, 'e'), L.flat('FurCrate', -7.3, 6.3 - T, 'n'), L.flat('FurTrunk', -6.0, 6.3 - T, 'n'), L.put('FurLampShade', -6.2, 4.0, 0, hs[0] + .24 - FLOOR)
    L.flat('FurCounter', 7.0, 6.3 - T, 'n'), L.flat('FurSink', 8.4, 6.3 - T, 'n'), L.flat('FurStove', 9.7, 6.3 - T, 'n'), L.flat('FurBarrel', 11.0, 6.3 - T, 'n', .05), L.put('FurTableDining', 8.0, 2.6), L.put('FurChair', 7.5, 1.85, 180), L.put('FurChair', 8.5, 1.85, 180), L.put('FurChair', 7.5, 3.35, 0), L.put('FurChair', 8.5, 3.35, 0), L.put('FurLampHang', 8, 2.6, 0, hs[2] + .24 - FLOOR)
    L.flat('FurWorkbench', 8 + w, -1.8, 'e'), L.flat('FurDrafting', 9.3, -5.7 + T, 's', .25), L.flat('FurShelf', 8 - w, -4.3, 'w'), L.put('FurLampShade', 8.6, -3.4, 0, hs[2] + .24 - FLOOR), L.put('FurStool', 10.2, -2.2)
    W = [way(0, -5.6, 0, -1.4, 1.2), way(0, -1.4, -5.4, -1.4, 1.1), way(0, -1.4, 5.4, -1.4, 1.1), way(-5.4, -1.4, -5.95, 1.0, .9), way(-5.95, 1.0, -5.95, 2.8, .85), way(-5.95, .9, -9.55, .9, .8), way(-9.55, .9, -9.55, 2.7, .8), way(0, -1.4, 0, .4, 1.0)]
    return dict(rooms=[dict(name='', at=(X[i], .3), half=(w, 6 - T), high=(hs[i] + .4 - FLOOR)) for i in (1, 0, 2)], ways=W, pieces=L.L)


@home('home_court', (0, 4.2, 1.7, 2.6, 'blue'))
def own_court(k):
    """the great house round its yard: five rooms in a row, all of them looking at the palm"""
    was = k.rbox, k.door, k.window
    B = [((0, 7.4), (25, 6.4), 8.2), ((-9.4, -2.4), (6.2, 13.4), 6.2), ((9.4, -2.4), (6.2, 13.4), 5.2)]

    def rbox(c, s, r, z0, z1, paint, bevel=0., seg=4, **q):
        was[0](c, s, r, SPLIT if paint == 'wall' and z0 == .5 else z0, z1, paint, bevel, seg, **q)

    def win(x, z, w=1.1, h=1.5, style=0, trim='trim'):
        if z > 3.5:
            was[2](x, z, w, h, style, trim)
    k.rbox, k.door, k.window = rbox, lambda *a, **q: None, win
    H.home_court(k, 0)
    del k.rbox, k.door, k.window
    loops = [Loop(rect(c, s, 1.4)) for c, s, _ in B]
    R = [hole(x, 4.2, 0, 1.3, 1.4, 3.0, style=2) for x in (-4.4, 4.4)] + [hole(0, 4.2, 0, 1.7, .5, 3.1, door=True, style=1)] + [hole(x, 4.2, 0, 1.2, .5, 2.75, door=True, frame=False) for x in (-9.4, 9.4)]
    R += [hole(x, 10.6, 180, 1.0, 1.6, 3.0) for x in (-9, -5, 0, 5, 9)]
    TEAL = '#6E958D'
    shell(k, loops[0], [(.5, 0), (SPLIT, 0)], R, TEAL)
    for i, x in ((1, -9.4), (2, 9.4)):
        Q = [hole(x, -9.1, 0, 1.8, 1.45, 3.15, style=4), hole(x, 4.3, 180, 1.2, .5, 2.75, door=True, frame=False)]
        Q += [hole(x + s * 3.1, -2.4 + s * q, 90 * s, 1.0, 1.6, 3.0, style=(0, 4)[i - 1]) for s in (-1, 1) for q in (-3.4, 0, 3.4)]
        shell(k, loops[i], [(.5, 0), (SPLIT, 0)], Q, (BRICK, SAGE)[i - 1])
    with N.inside(k):
        for i in range(3):
            planks(k, loops[i].inner(-T + .1), FLOOR, 60 + i), beams(k, loops[i].inner(-T + .1), ROOF, CREAM)
        for x in (-9.4, 9.4):                                                # through two walls into the wings
            for s in (-1, 1):
                k.box((x + s * .66, 4.27, 1.67), (.14, .98, 2.26), 'wood'), k.block((x + s * .72, 4.27, 1.7), (.24, .6, 2.6))
            k.box((x, 4.27, 2.80), (1.70, 1.04, .15), 'wood2'), k.box((x, 4.27, FLOOR - .013), (1.25, 1.10, .04), 'wood2'), k.block((x, 4.27, FLOOR - .1), (1.25, 1.0, .2))
        y0, y1 = 4.2 + T - .05, 10.6 - T + .05
        partition(k, (-6.9 + .25, y0), (-6.9 + .25, y1), [(2.0, 1.2, 2.2)], TEAL), partition(k, (6.65, y0), (6.65, y1), [(2.0, 1.2, 2.2)], TEAL)
        # the washroom at the end of the left wing
        partition(k, (-12.5 + T - .05, -4.1), (-6.3 - T + .05, -4.1), [(4.35, .92, 2.1)], BRICK)
        for i in range(16):
            for j in range(14):
                k.box((-11.95 + .34 * i, -8.52 + .325 * j, FLOOR + .006), (.325, .312, .014), ('cream', BRICK)[(i + j) % 2], 'paint') if not (j < 3 and i in (0, 1, 14, 15)) else None
    steps(k, 0, -10.8, 3.4)
    L = Lay()
    yb, yf = 10.6 - T, 4.2 + T
    L.put('FurRugWide', 0, 7.6, 90), L.flat('FurSofaLong', 2.6, yb, 'n', .05), L.flat('FurSofa', -2.6, yb, 'n', .05), L.put('FurTableLow', -2.6, 8.55), L.put('FurTableLow', 2.6, 8.55), L.flat('FurShelfWide', 6.55, 9.0, 'e'), L.flat('FurArmchair', -6.55, 9.1, 'w', .1), L.flat('FurPalm', 5.7, yf, 's', .2), L.flat('FurVase', -5.6, yf, 's', .15)
    L.put('FurLampHang', -2.6, 7.4, 0, ROOF - FLOOR), L.put('FurLampHang', 2.6, 7.4, 0, ROOF - FLOOR), L.flat('FurTapestry', -2.6, yb, 'n', 0, 1.95), L.flat('FurPicture', 2.6, yb, 'n', 0, 1.95), L.flat('FurRack', 2.0, yf, 's', .15), L.flat('FurCabinet', -2.4, yf, 's'), L.put('FurModel', -2.4, yf + .25, 0, .955)
    L.flat('FurCounter', -10.6, yb, 'n'), L.flat('FurStove', -8.0 + .55, yb, 'n'), L.flat('FurSink', -9.2 + .25, yb, 'n'), L.put('FurTableDining', -9.4, 7.55), L.put('FurChair', -9.9, 8.3, 0), L.put('FurChair', -8.9, 8.3, 0), L.put('FurChair', -9.9, 6.8, 180), L.put('FurChair', -8.9, 6.8, 180), L.put('FurLampHang', -9.4, 7.55, 0, ROOF - FLOOR), L.flat('FurBarrel', -12.5 + T, 7.0, 'w', .05), L.put('FurHerbs', -10.6, 9.7, 0, ROOF - FLOOR)
    L.flat('FurDesk', 12.5 - T, 7.9, 'e'), L.flat('FurDrafting', 9.35, yb, 'n', .30), L.flat('FurShelf', 7.5, yb, 'n'), L.flat('FurWorkbench', 6.78, 8.3, 'w'), L.put('FurLampShade', 9.6, 7.5, 0, ROOF - FLOOR), L.put('FurRugRound', 9.4, 7.3)
    L.flat('FurBedWide', -12.5 + T, -.7, 'w'), L.flat('FurNightstand', -12.5 + T, .85, 'w'), L.flat('FurWardrobe', -6.3 - T, -2.4, 'e'), L.put('FurRugLong', -9.1, -.7), L.put('FurLampShade', -9.4, -.6, 0, ROOF - FLOOR), L.flat('FurScreen', -11.13, 4.3 - T, 'n', .10), L.flat('FurMirror', -6.3 - T, .9, 'e')
    L.flat('FurTub', -9.4, -9.1 + T, 's', .05), L.flat('FurBasin', -12.5 + T, -7.15, 'w'), L.flat('FurPrivy', -6.3 - T, -7.6, 'e'), L.put('FurLampShade', -9.4, -6.6, 0, ROOF - FLOOR), L.flat('FurPlant', -12.5 + T, -4.8, 'w', .1)
    L.flat('FurBedCanopy', 12.5 - T, -4.1, 'e'), L.flat('FurNightstand', 12.5 - T, -5.6, 'e'), L.flat('FurWardrobe', 6.3 + T, -7.0, 'w'), L.put('FurRugLong', 9.2, -4.1), L.put('FurLampShade', 9.4, -4.1, 0, ROOF - FLOOR), L.flat('FurShelf', 12.5 - T, -.75, 'e'), L.put('FurArmchair', 11.1, 2.6, -40), L.put('FurLampFloor', 11.65, 1.55), L.flat('FurTrunk', 9.4, -9.1 + T, 's'), L.flat('FurPlanter', 6.3 + T, .8, 'w')
    W = [way(0, 4.4, 0, 6.55, 1.2), way(-9.4, 6.0 + .53, 9.4, 6.53, 1.0) if False else way(-7.6, 6.53, 7.6, 6.53, 1.0), way(-9.4, 6.0, -9.4, 3.2, 1.0), way(-9.4, 6.0, -7.4, 6.3, .8), way(9.4, 6.2, 9.4, 3.2, 1.0), way(9.4, 6.2, 7.4, 6.4, .8), way(-8.6, 3.2, -7.8, -3.2, .8), way(-7.8, -3.2, -7.8, -5.0, .8), way(9.0, 3.2, 8.6, -6.4, .8)]
    return dict(rooms=[dict(name='', at=(0, 7.4), half=(12.5 - T, 3.2 - T)), dict(name='', at=(-9.4, -2.4), half=(3.1 - T, 6.7 - T)), dict(name='', at=(9.4, -2.4), half=(3.1 - T, 6.7 - T))], ways=W, pieces=L.L)


# ================================================================== the leaf of the door
def leaf(k, w, h, paint, style):
    """the kit's door, on its hinge: x from 0 to w"""
    x = w / 2
    w -= .03
    k.box((x, 0, h / 2), (w, .09, h - .02), paint)
    for s in (-1, 1):
        k.box((x, s * .055, h * .72), (w * .56, .02, h * .22), 'dark')
        for z in (h * .16, h * .34):
            k.box((x, s * .06, z), (w * .8, .03, .10), 'bronze')
        k.box((x, s * .06, .07), (w, .03, .14), 'bronze')
        k.cyl((x + w * .40, s * .05, h * .42), (x + w * .40, s * .13, h * .42), .022, 'bronze', n=6), k.ball((x + w * .40, s * .15, h * .42), .04, 'bronze', 8, 6)
    for z in (.3, h - .3):
        k.cyl((.0, 0, z - .08), (.0, 0, z + .08), .03, 'charcoal', n=6)
    k.block((x, 0, h / 2), (w, .09, h - .02))


# ================================================================== which houses, and what they are called
CITY = (1400., 30.)
LIST = (('HomeGate', 'own_drum_a', (-118.92, -44.87), 'The round house at the gate', 'Yours since the day you landed. One round floor, a stove, and a bed under the window.', 0, True),
        ('HomeLongVaults', 'own_vaults', (-93.8, -43.63), 'The three vaults', 'The oldest way to build here: three long rooms under barrels, and a workshop.', 4200, False),
        ('HomeBazaar', 'own_drum_b', (-45.75, 153.59), 'The red tower by the bazaar', 'Somebody drew flying machines here. The board is still at the wall.', 1900, False),
        ('HomeTrio', 'own_trio', (54.61, 162.82), 'The three drums', 'Three round rooms grown into each other, with a palm in the hall.', 3100, False),
        ('HomeTerrace', 'own_drum_a', (149.93, -160.41), 'The round house on the terrace', 'The same turned walls as at the gate, one step nearer to the sky.', 2300, False),
        ('HomeCourt', 'own_court', (103.82, -224.08), 'The house with the yard', 'Five rooms round a palm. People will ask how you came by it.', 7800, False))


def run(a, g):
    global SIZES
    SIZES.update({q['id']: q for q in json.load(open(os.path.join(g['DATA'], 'furniture.json'), encoding='utf-8'))['pieces']})
    if a[0] == 'homes':
        path = os.path.join(EXP, 'homes_info.json')
        info = json.load(open(path)) if os.path.exists(path) else {}
        for n in (a[1].split(',') if len(a) > 1 else HOMES):
            q = HOMES[n]
            k = Kit(sum(map(ord, q['like'])))
            d = q['fn'](k)
            ob, i = k.build('SM_DH_C_' + n, True)
            json.dump(dict(i, like=q['like']), open(os.path.join(EXP, n + '.json'), 'w'))
            print(n, i['tris'], 'tris', i['col'], 'blocks, windows left out', k.gone, i['lo'], i['hi'], flush=True)
            bpy.data.objects.remove(ob)
            x, y, w, h, paint = q['door']
            k = Kit(1)
            k.zones = ()
            k.quiet += 1
            leaf(k, w, h, paint, 1)
            ob, _ = k.build('SM_DH_C_' + n + '_leaf', True)
            bpy.data.objects.remove(ob)
            c = lambda v: round(v * 100, 1)
            xy = lambda p: dict(x=c(p[0]), y=c(p[1]))
            low = .5 if n in ('own_vaults', 'own_court') else .42
            info[n] = dict(id=n, rooms=[dict(name=r['name'], at=xy(r['at']), half=xy(r.get('half', (0, 0))), round=c(r.get('round', 0)), floor=c(FLOOR), high=c(r.get('high', ROOF - FLOOR))) for r in d['rooms']],
                           ways=[dict(at=dict(xy(r['at']), z=c(FLOOR)), half=dict(xy(r['half']), z=110), yaw=round(r['yaw'], 1)) for r in d['ways']],
                           door=dict(x=c(x - w / 2), y=c(y + .30), z=c(low + .01)), doorSize=dict(x=c(w), y=c(h)), leaf=g['MESH'] % (('SM_DH_C_' + n + '_leaf',) * 2),
                           pieces=[dict(id=i, at=dict(x=c(px), y=c(py), z=c(pz)), yaw=round(yaw, 1)) for i, px, py, yaw, pz in d['pieces']])
        json.dump(info, open(path, 'w'), indent=1)
        plan = json.load(open(os.path.join(os.path.dirname(EXP), 'city_plan.json')))
        L = []
        for i, sh, (x, y), name, text, price, start in LIST:
            b = min(plan['buildings'], key=lambda b: math.hypot(b['x'] - x, b['y'] - y))
            assert math.hypot(b['x'] - x, b['y'] - y) < .5 and b['m'] in (HOMES[sh]['like'], sh), (i, b)
            e = dict(id=i, name=name, text=text, shell=sh, price=price, at=dict(x=round((CITY[0] + b['x']) * 100, 1), y=round((CITY[1] + b['y']) * 100, 1), z=round(b['z'] * 100, 1)), yaw=b['yaw'])
            if start:
                e['bStart'] = True
            L.append(e)
        json.dump(dict(homes=L, shells=[info[n] for n in HOMES if n in info]), open(os.path.join(g['DATA'], 'homes.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
        print('homes.json', len(L), 'homes', sum(len(info[n]['pieces']) for n in info), 'pieces')
        return
    # a look: room <out> <shell> x,y,z,x,y,z,lens     kit metres, y as in the kit
    n, q = a[2], HOMES[a[2]]
    k = Kit(sum(map(ord, q['like'])))
    d = q['fn'](k)
    ob, i = k.build('SM_DH_C_' + n, False)
    lights = []
    made = {}
    for id_, x, y, yaw, z in d['pieces']:
        if id_ not in made:
            made[id_] = g['make'](id_, False)[0]
            made[id_].hide_render = True
        o = bpy.data.objects.new(id_, made[id_].data)
        o.location, o.rotation_euler = (x, -y, z), (0, 0, -math.radians(yaw))
        bpy.context.scene.collection.objects.link(o)
        lp = F.PIECES[id_]['lamp']
        if lp:
            p = rot(yaw) @ V(*lp[:3])
            lights.append((x + p[0], y + p[1], z + p[2], lp[3], lp[4]))
    v = [float(e) for e in a[3].split(',')]
    if v[6] < 0:                                                             # from above, with the roof off
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 3.2), plane_no=(0, 0, 1), clear_outer=True)
        bm.to_mesh(ob.data)
        v[6] = -v[6]
        lights = []
        g['scene'](a[1], (v[0], -v[1], v[2]), (v[3], -v[4], v[5]), v[6], lights, 2.2)
        return
    s = bpy.data.lights.new('s', 'SUN')
    s.energy = 3
    so = bpy.data.objects.new('s', s)
    so.rotation_euler = (.7, .5, .3)
    bpy.context.scene.collection.objects.link(so)
    g['scene'](a[1], (v[0], -v[1], v[2]), (v[3], -v[4], v[5]), v[6], [(x, y, z, w, f * 4) for x, y, z, w, f in lights], 1.6)
