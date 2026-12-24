"""citynew : what the city was given when it grew: the guild's hall, the house of design, high houses and walks above the street.
The same kit, paints and habits as cityhouses.py. New here: rooms one walks into, with furniture that can be sat on (k.seat), people at their
work (k.post), places the game knows by name (k.mark) and the way in (k.way)."""
from citykit import *
import cityrooms as rooms
from cityrooms import shelves, FILL, row, cabinet, counter, carpet, poster, clock, lamp, plant, case, tools, gauge, gear, bench, bottles, tires, arm, barrel, stool, ledger, helmet, teapot, pick, CLOTH, METAL, CLAY, ladder, spring, oilcan, broom, pot, basket
from cityhouses import foot, roof_kit, bay, sides, palm, agave, table, crates

CATALOG = {}


def house(w, d, *kinds, n=1):
    def f(fn):
        for i in range(n):
            nm = fn.__name__ + ('_' + 'abcd'[i] if n > 1 else '')
            CATALOG[nm] = dict(fn=fn, w=w, d=d, kinds=kinds, var=i)
        return fn
    return f


class inside:
    """what is drawn within stands in a room and has its own blocks"""
    def __init__(self, k):
        self.k = k

    def __enter__(self):
        self.k.quiet += 1
        self.k.indoor += 1

    def __exit__(self, *_):
        self.k.quiet -= 1
        self.k.indoor -= 1


# ================================================================== walls and rooms
def wall(k, L, h, t, holes=(), paint='wall', z0=0.):
    """a wall along x with openings one can walk through: outer face at y = 0, t thick towards +y. holes: (middle, width, top[, sill])"""
    x = -L / 2
    for c, w, top, *s in sorted(holes) + [(L / 2 + 1e3, 2e3, h)]:
        a = min(c - w / 2, L / 2)
        if a - x > .02:
            k.box(((x + a) / 2, t / 2, (z0 + h) / 2), (a - x, t, h - z0), paint, solid=True)
        if c > L:
            break
        if h - top > .02:
            k.box((c, t / 2, (top + h) / 2), (w, t, h - top), paint, solid=True)
        if s and s[0] - z0 > .02:
            k.box((c, t / 2, (z0 + s[0]) / 2), (w, t, s[0] - z0), paint, solid=True)
        x = c + w / 2


def gable(k, r, z, h, t, paint='wall', n=18):
    """the half round end of a vault: outer face at y = 0"""
    P = [(-r * math.cos(a), z + h * math.sin(a)) for a in np.linspace(0, PI, n + 1)]
    m = len(P)
    was, k.mass = k.mass, True
    k.add([(x, y, q) for y in (0, t) for x, q in P], [tuple(range(m)), tuple(m + i for i in range(m))[::-1]] + [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], paint, 'wall')
    k.mass = was
    k.hull([(x, y, q) for y in (0, t) for x, q in P])


def boards(k, x0, x1, y0, y1, z, paints=('wood', '#7E5838', '#94693F'), w=.34):
    """a wooden floor of long planks along y"""
    n = max(1, int(round((x1 - x0) / w)))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        k.box(((a + b) / 2, (y0 + y1) / 2, z + .002), (b - a - .014, y1 - y0, .016), paints[(i * 5 + i // 3) % len(paints)], 'paint')


# cloth that has lain in the sun of this desert for years: brick, slate, cream, sage, straw
BRICK, SLATE, CREAM, SAGE, STRAW = '#A4664F', '#72808F', '#DDCDAA', '#8C9178', '#BFA071'


def old_boards(k, x0, x1, y0, y1, z, ways, w=.34, seed=5):
    """a floor that people have walked on for sixty years: planks of uneven length, some of them new, with nails at their ends; pale and bare where the ways run
    (ways: lines of (x, y)), dark along the walls. Its own dice, so that nothing else in the house changes"""
    r, tones = np.random.default_rng(seed), ('wood', '#7E5838', '#94693F', '#84603F', '#775236')
    n = max(1, int(round((x1 - x0) / w)))
    S = [(V(*a, 0), V(*b, 0)) for q in ways for a, b in zip(q, q[1:])]

    def trod(x, y):
        p = V(x, y, 0)
        return min(np.linalg.norm(a + (b - a) * np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1) - p) for a, b in S)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        m, y = (a + b) / 2, y0 - r.uniform(0, 2.5)
        while y < y1 - .05:
            e = y + r.uniform(2.3, 5.2)
            e = y1 if y1 - e < .8 else e
            s, t = max(y, y0), min(e, y1)
            y = e
            if t - s < .05:
                continue
            c = '#A07549' if r.random() < .05 else '#694731' if r.random() < .07 else tones[r.integers(5)]
            k.box((m, (s + t) / 2, z + .002), (b - a - .014, t - s - .012, .016), c, 'paint')
            top = z + .0125
            for q in (s + .07, t - .07):
                for x in (a + .07, b - .07):
                    k.add([(x - .009, q - .009, top), (x + .009, q - .009, top), (x + .009, q + .009, top), (x - .009, q + .009, top)], [(0, 1, 2, 3)], 'soot', 'paint')
            for _ in range(int((t - s) / 1.1) + 1):                          # worn places follow the grain and stay within their plank
                l, h, u = min(r.uniform(.25, .95), (t - s) * .4), (b - a) * r.uniform(.14, .33), m + (b - a) * r.uniform(-.08, .08)
                q = r.uniform(s + l * 1.12, t - l * 1.12)
                far, edge = trod(m, q), min(q - y0, y1 - q, m - x0, x1 - m)
                pale = r.random() < .85 * math.exp(-(far / .95) ** 2) + .05
                if not pale and r.random() > .10 + .4 * (edge < .8):
                    continue
                P = [(u, q, top + .0015)] + [(u + h * math.sin(v) * r.uniform(.75, 1.05), q + l * math.cos(v) * r.uniform(.8, 1.1), top + .0015) for v in np.linspace(TAU, 0, 11)[:-1]]
                k.add(P, [(0, i_ + 1, (i_ + 1) % 10 + 1) for i_ in range(10)], ('#9A7248', '#A67F54')[r.integers(2)] if pale else '#5F4230', 'paint')


def round_rug(k, o, r, P):
    x, y, z = o
    for i, (e, p) in enumerate(((1, P[0]), (.90, P[1]), (.84, P[2]), (.55, P[1]), (.51, P[0]))):
        k.lathe([(r * e, 0), (r * e, .012 + .003 * i), (.003, .012 + .003 * i)], p, (x, y, z), 40, kind='goods')


def crate(k, o, s, paint='wood2', yaw=0.):
    """a box of slats with a strap round it, s metres each way"""
    with k.push(o, yaw):
        k.box((0, 0, s / 2), (s * .96, s * .96, s * .98), 'soot')
        for a in (0, 90, 180, 270):
            with k.push((0, 0, 0), a):
                for i in range(4):
                    k.box((0, -s * .49, s * (.13 + .247 * i)), (s, .02, s * .21), paint)
                for q in (-1, 1):
                    k.box((q * s * .44, -s * .505, s / 2), (s * .11, .022, s), 'wood')
        for i in range(4):
            k.box((s * (-.372 + .248 * i), 0, s - .006), (s * .225, s, .02), paint)
        k.block((0, 0, s / 2), (s, s, s))


def low_stool(k, o, paint, yaw=0.):
    """faces -y"""
    with k.push(o, yaw):
        for i in range(3):
            a = TAU * i / 3 + .5
            k.cyl((math.cos(a) * .19, math.sin(a) * .19, 0), (math.cos(a) * .11, math.sin(a) * .11, .42), .022, 'wood', n=6)
        k.lathe([(.18, 0), (.205, .02), (.205, .04), (.02, .045)], 'wood2', (0, 0, .40), 14), k.lathe([(.185, 0), (.18, .045), (.02, .06)], paint, (0, 0, .43), 14, kind='goods')
        k.block((0, 0, .24), (.36, .36, .48)), k.seat((0, 0, 0), 0, .48, True)


def tiles(k, x0, x1, y0, y1, z, s=1.6, paints=('gray', '#A89E90', '#968C80')):
    nx, ny = max(1, int(round((x1 - x0) / s))), max(1, int(round((y1 - y0) / s)))
    for i in range(nx):
        for j in range(ny):
            k.box((x0 + (x1 - x0) * (i + .5) / nx, y0 + (y1 - y0) * (j + .5) / ny, z + .002), ((x1 - x0) / nx - .02, (y1 - y0) / ny - .02, .014), paints[(i * 7 + j * 5) % len(paints)], 'paint')


def panel(k, L, z0, z1, paint, rail='wood', skip=()):
    """the painted lower part of an inner wall that faces -y at y = 0; skip: stretches of x left out"""
    x = -L / 2
    for a, b in sorted(skip) + [(L / 2, L / 2)]:
        if a - x > .05:
            m, w = (x + a) / 2, a - x
            k.box((m, -.015, (z0 + z1) / 2), (w, .03, z1 - z0), paint), k.box((m, -.035, z1), (w, .07, .08), rail), k.box((m, -.03, z0 + .08), (w, .06, .16), rail)
        x = b


def daylight(k, x, z, w, h):
    """a window seen from within: a bright pane behind bars, on a wall that faces -y at y = 0"""
    k.box((x, -.02, z), (w, .03, h), 'lamp', 'lamp')
    for s in (-1, 1):
        k.box((x + s * (w / 2 + .06), -.05, z), (.12, .10, h + .24), 'wood')
        k.box((x, -.05, z + s * (h / 2 + .06)), (w, .10, .12), 'wood')
    for i in range(1, max(2, int(w / .5))):
        k.box((x - w / 2 + w * i / max(2, int(w / .5)), -.045, z), (.045, .04, h), 'wood')
    k.box((x, -.045, z + h * .18), (w, .04, .045), 'wood')
    k.box((x, -.12, z - h / 2 - .14), (w + .4, .24, .06), 'trim')


def shade(k, c, r=.4, drop=1.2, paint='green'):
    """a workshop lamp on a wire; c is where the wire is fixed"""
    x, y, z = c
    k.cyl((x, y, z), (x, y, z - drop), .014, 'charcoal', n=4), k.lathe([(r, 0), (r * .36, r * .55), (r * .13, r * .75)], paint, (x, y, z - drop - r * .7), 16), k.lathe([(r * .9, .03), (.003, .03)], 'lamp', (x, y, z - drop - r * .7), 14, kind='lamp', cap=False)


# ================================================================== furniture that can be used
def chair(k, o, yaw=0., paint='red', frame_='wood', arms=False):
    """faces -y"""
    with k.push(o, yaw):
        for x in (-.2, .2):
            k.box((x, -.19, .22), (.045, .045, .44), frame_), k.box((x, .20, .47), (.045, .045, .94), frame_, R=rot(0, 0, -4))
        k.box((0, 0, .43), (.47, .46, .05), frame_), k.box((0, -.01, .47), (.43, .42, .05), paint, 'goods')
        k.box((0, .215, .80), (.40, .035, .26), paint, 'goods', R=rot(0, 0, -4)), k.box((0, .205, .60), (.40, .025, .05), frame_)
        if arms:
            for x in (-.235, .235):
                k.box((x, 0, .68), (.05, .44, .035), frame_), k.box((x, -.18, .55), (.035, .035, .26), frame_)
        k.block((0, .02, .24), (.46, .46, .48)), k.block((0, .22, .7), (.46, .07, .5))
        k.seat((0, 0, 0), 0, .49)


def sofa(k, o, yaw=0., w=2.0, paint='red', cushion='ochre', legs='wood'):
    """a deep seat for w / .7 people; faces -y"""
    with k.push(o, yaw):
        n = max(1, int(round((w - .3) / .75)))
        k.box((0, .02, .20), (w, .80, .20), paint, 'goods'), k.box((0, .35, .56), (w, .20, .62), paint, 'goods', R=rot(0, 0, -7))
        for s in (-1, 1):
            k.box((s * (w / 2 - .08), .0, .38), (.17, .82, .40), paint, 'goods'), k.cyl((s * (w / 2 - .08), -.42, .60), (s * (w / 2 - .08), .38, .60), .105, paint, n=10, kind='goods')
            k.cyl((s * (w / 2 - .12), -.30, 0), (s * (w / 2 - .12), -.30, .12), .035, legs, n=6), k.cyl((s * (w / 2 - .12), .32, 0), (s * (w / 2 - .12), .32, .12), .035, legs, n=6)
        a = (w - .36) / n
        for i in range(n):
            x = -w / 2 + .18 + a * (i + .5)
            k.box((x, -.06, .37), (a - .03, .66, .15), paint, 'goods'), k.box((x, .235, .66), (a - .06, .14, .40), paint, 'goods', R=rot(0, 0, -9))
            k.seat((x, -.13, 0), 0, .45)
        k.box((w / 2 - .42, .12, .60), (.36, .13, .34), cushion, 'goods', R=rot(12, 0, -24))
        k.block((0, .0, .22), (w, .80, .44)), k.block((0, .36, .60), (w, .24, .56))


def pew(k, o, yaw=0., w=2.2, paint='wood2', back=False):
    """a long bench; faces -y"""
    with k.push(o, yaw):
        for s in (-1, 1):
            k.box((s * (w / 2 - .22), 0, .20), (.10, .34, .40), 'wood'), k.box((s * (w / 2 - .22), 0, .03), (.12, .44, .06), 'wood')
        k.box((0, 0, .43), (w, .42, .06), paint), k.box((0, 0, .26), (w - .5, .05, .08), 'wood')
        if back:
            k.box((0, .22, .78), (w, .05, .22), paint, R=rot(0, 0, -6)), [k.box((s * (w / 2 - .22), .2, .62), (.07, .05, .5), 'wood', R=rot(0, 0, -6)) for s in (-1, 1)]
        k.block((0, 0, .23), (w, .42, .46))
        n = max(1, int(w / .8))
        for i in range(n):
            k.seat(((i - (n - 1) / 2) * w / n, 0, 0), 0, .46)


def longtable(k, o, yaw=0., w=2.6, d=.9, paint='wood2', h=.76, wares=True):
    with k.push(o, yaw):
        k.box((0, 0, h - .03), (w, d, .06), paint), k.box((0, 0, h - .10), (w - .3, d - .2, .08), 'wood')
        for s in (-1, 1):
            k.box((s * (w / 2 - .3), 0, (h - .1) / 2), (.10, d * .7, h - .1), 'wood'), k.box((s * (w / 2 - .3), 0, .04), (.14, d * .9, .08), 'wood')
        k.block((0, 0, h / 2), (w, d, h))
        if wares:
            rooms.teapot(k, (w * .1, 0, h), .11, pick(k, ('bronze', 'teal', 'red')))
            for i in range(int(w / .6)):
                k.lathe([(.03, 0), (.045, .07), (.038, .07), (.002, .03)], ('cream', 'teal', 'red')[i % 3], (-w / 2 + .35 + .6 * i, .26 * (-1) ** i, h), 9)
            rooms.plate(k, (-w * .22, .05, h), .15, 'cream', 'red', (0, 0, 1))


def lowtable(k, o, r=.5, paint='wood2'):
    k.lathe([(r * .7, 0), (.09, .06), (.08, .34), (r, .38), (r, .43)], paint, o, 16), k.drum((o[0], o[1]), r * .95, o[2], o[2] + .43)


def desk(k, o, yaw=0., w=1.7, paint='green', chair_=True):
    """a writing desk; whoever works at it faces -y... the front with the panel looks to -y, the chair stands at +y"""
    with k.push(o, yaw):
        k.box((0, 0, .74), (w, .82, .05), 'wood2'), k.box((0, -.36, .40), (w - .1, .04, .64), paint)
        for s in (-1, 1):
            k.box((s * (w / 2 - .24), .02, .36), (.42, .70, .70), 'wood')
            for j in range(3):
                k.box((s * (w / 2 - .24), .38, .15 + .22 * j), (.36, .02, .18), paint), k.ball((s * (w / 2 - .24), .40, .15 + .22 * j), .018, 'bronze', 6, 4)
        k.box((0, .02, .775), (w * .5, .48, .012), 'teal' if paint != 'teal' else 'red', 'goods')
        ledger(k, (-.05, .06, .78), 180), k.box((w * .30, -.12, .80), (.30, .22, .05), 'paper', R=rot(8)), k.box((w * .31, -.10, .84), (.28, .2, .03), 'cream', R=rot(-6))
        k.cyl((-w * .36, -.18, .77), (-w * .36, -.18, 1.12), .014, 'bronze', n=6), k.lathe([(.13, 0), (.07, .09), (.02, .12)], 'green', (-w * .36, -.12, 1.08), 12), k.lathe([(.11, .01), (.002, .01)], 'lamp', (-w * .36, -.12, 1.08), 10, kind='lamp', cap=False)
        k.block((0, 0, .39), (w, .82, .78))
    if chair_:
        with k.push(o, yaw):
            chair(k, (0, .98, 0), 0, 'red' if paint != 'red' else 'teal', arms=True)


def drafting(k, o, yaw=0., paint='green'):
    """a tilted drawing board with a lamp and a stool; one stands or sits at its -y side"""
    with k.push(o, yaw):
        for s in (-1, 1):
            k.box((s * .62, .1, .5), (.06, .07, 1.0), 'charcoal'), k.box((s * .62, .05, .03), (.08, .7, .06), 'charcoal')
        k.box((0, .1, .35), (1.24, .05, .06), 'bronze')
        R = rot(0, 0, 32)
        k.box((0, 0, 1.08), (1.7, 1.05, .045), 'wood2', R=R), k.box((0, -.012, 1.105), (1.5, .88, .012), 'blue' if k.r.random() < .5 else 'paper', 'goods', R=R)
        q = lambda x, v, up=.03: tuple(V(0, 0, 1.085) + R @ V(x, v, up))
        for x0, y0, x1, y1 in ((-.5, -.2, .3, -.2), (-.5, -.2, -.5, .25), (-.5, .25, .3, .25), (.3, .25, .3, -.2), (-.3, 0, .55, 0), (0, -.32, 0, .34)):
            k.cyl(q(x0, y0), q(x1, y1), .006, 'cream', n=4)
        k.ring(q(-.1, .02), .16, .006, 'cream', tuple(R @ V(0, 0, 1)), 18, 4), k.box(q(0, -.40), (1.66, .05, .03), 'bronze', R=R), k.box(q(.2, .1), (1.1, .035, .02), 'red', R=R @ rot(0))
        k.cyl(q(.78, .45), (.9, .35, 1.9), .014, 'charcoal', n=5), k.cyl((.9, .35, 1.9), (.45, .0, 2.05), .012, 'charcoal', n=5), k.lathe([(.14, 0), (.06, .13), (.03, .17)], paint, (.45, 0, 1.90), 12), k.lathe([(.12, .02), (.002, .02)], 'lamp', (.45, 0, 1.90), 10, kind='lamp', cap=False)
        k.block((0, .05, .65), (1.6, .8, 1.3))


def board_of_missions(k, w=6.4, h=2.3):
    """the guild's wall of contracts: faces -y at y = 0, z from .75"""
    z = .75 + h / 2
    k.box((0, -.05, z), (w + .3, .10, h + .3), 'wood'), k.box((0, -.09, z), (w, .06, h), 'green', 'goods')
    k.box((0, -.16, z + h / 2 + .22), (w + .5, .32, .10), 'bronze')
    n = 7
    for i in range(n):                                                       # the papers, in columns by rank
        x = -w / 2 + w * (i + .5) / n
        k.box((x, -.13, z + h / 2 - .14), (w / n - .12, .02, .18), ('teal', 'teal', 'ochre', 'ochre', 'red', 'red', 'charcoal')[i], 'goods')
        for s in range(1 + min(i // 2 + (i % 2), 3)):
            k.ball((x - .12 + .12 * s, -.15, z + h / 2 - .14), .035, 'cream', 8, 5)
        for j in range(3):
            if k.r.random() < .16:
                continue
            q, a = z + h / 2 - .55 - .60 * j, k.r.uniform(-5, 5)
            R = rot(0, a)
            k.box((x + k.r.uniform(-.05, .05), -.128 - .004 * j, q), (.52, .012, .46), pick(k, ('paper', 'cream', '#DCCB9E')), 'goods', R=R)
            k.box((x, -.137 - .004 * j, q + .13), (.36, .008, .05), pick(k, ('red', 'indigo', 'charcoal')), 'goods', R=R)
            for r_ in range(3):
                k.box((x - .02 * r_, -.137 - .004 * j, q + .03 - .06 * r_), (.34 - .06 * r_, .008, .014), 'charcoal', 'goods', R=R)
            k.box((x + .10, -.138 - .004 * j, q - .15), (.10, .008, .08), pick(k, ('red', 'teal', 'ochre')), 'goods', R=R), k.ball((x, -.145, q + .20), .022, 'red', 6, 4)
    for s in (-1, 0, 1):
        x = s * w * .34
        k.cyl((x, -.1, z + h / 2 + .30), (x, -.55, z + h / 2 + .42), .018, 'bronze', n=5), k.lathe([(.13, 0), (.05, .10), (.02, .14)], 'green', (x, -.55, z + h / 2 + .28), 12), k.lathe([(.11, .02), (.002, .02)], 'lamp', (x, -.55, z + h / 2 + .28), 10, kind='lamp', cap=False)
    k.block((0, -.1, z), (w + .3, .2, h + .3))


def maptable(k, o, r=1.5):
    """the land around the city in relief, with flags on it"""
    x, y, z = o
    k.lathe([(r * .62, 0), (r * .55, .10), (r * .42, .18), (r * .46, .66), (r * .98, .74), (r * 1.06, .80), (r * 1.06, .92), (r * .98, .92)], 'wood', o, 8), k.lathe([(r * .98, .84), (.01, .84)], 'sand', o, 24, cap=False, kind='goods')
    k.ring((x, y, z + .92), r * 1.02, .03, 'bronze', n=8, m=5)
    for i in range(16):
        a, q = k.r.uniform(0, TAU), r * math.sqrt(k.r.uniform(.05, .72))
        s = k.r.uniform(.08, .22)
        k.lathe([(s, 0), (s * .6, s * .45), (s * .1, s * .7)], pick(k, ('ochre', 'clay', 'sand', 'clay2')), (x + q * math.cos(a), y + q * math.sin(a), z + .835), 9, kind='goods', cap=False, squash=.7)
    k.lathe([(.20, 0), (.20, .05), (.17, .06), (.16, .02), (.002, .02)], 'cream', (x, y, z + .84), 6, kind='goods'), [k.cyl((x + .07 * math.cos(q), y + .07 * math.sin(q), z + .85), (x + .07 * math.cos(q), y + .07 * math.sin(q), z + 1.0), .022, 'teal', .01, 6) for q in (0, 2.1, 4.2)]
    for i, (a, q, p) in enumerate(((.5, .7, 'red'), (2.2, .62, 'red'), (3.6, .75, 'teal'), (4.6, .5, 'red'), (5.6, .78, 'ochre'), (1.4, .4, 'teal'))):
        X, Y = x + r * q * math.cos(a), y + r * q * math.sin(a)
        k.cyl((X, Y, z + .84), (X, Y, z + 1.14), .006, 'charcoal', n=4), k.box((X + .05, Y, z + 1.11), (.10, .006, .06), p, 'goods')
    k.drum((x, y), r * 1.04, z, z + .92, 8)


def star(k, c, R, paint='bronze', core='red', depth=.16):
    """the guild's sign: a compass of eight points, facing -y"""
    x, y, z = c
    for i in range(8):
        a, L = TAU * i / 8, R * (1. if i % 2 == 0 else .62)
        d, s = V(math.cos(a), 0, math.sin(a)), V(-math.sin(a), 0, math.cos(a))
        o, w = V(x, y, z), R * (.15 if i % 2 == 0 else .11)
        P = [o + d * L, o + d * w * 1.6 + s * w, o + d * w * .2, o + d * w * 1.6 - s * w, o + d * w * 1.8 - V(0, depth, 0)]
        for j, f in enumerate(((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))):
            q = [P[g] for g in f]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            k.add(q, [(0, 1, 2) if n[1] < 0 else (0, 2, 1)], paint if j in (0, 1) else ('ivory' if i % 2 == 0 else paint))
    k.lathe([(R * .20, 0), (R * .20, depth * .9), (R * .13, depth * 1.4), (.004, depth * 1.4)], core, c, 16, (0, -1, 0))


def flag(k, x, z, w, h, paint, stripe='cream', mark='bronze'):
    """a long cloth hanging before a wall at y = 0, with a rod and a device on it"""
    k.cyl((x - w / 2 - .15, -.32, z), (x + w / 2 + .15, -.32, z), .05, 'bronze', n=8)
    for s in (-1, 1):
        k.cyl((x + s * w * .4, 0, z + .05), (x + s * w * .4, -.32, z), .035, 'charcoal', n=5)
    k.sheet([(x - w / 2, -.32, z), (x + w / 2, -.32, z)], [(x - w / 2, -.30, z - h), (x + w / 2, -.30, z - h)], paint, 8, .02, 'goods', .04)
    for q in (.10, .86):
        k.box((x, -.35, z - h * q), (w * .98, .03, .10), stripe, 'goods')
    star(k, (x, -.36, z - h * .42), w * .36, mark, 'red' if paint != 'red' else 'teal', .05)
    k.add([(x - w / 2, -.32, z - h), (x + w / 2, -.32, z - h), (x, -.32, z - h - w * .5)], [(0, 2, 1), (0, 1, 2)], paint, 'goods')


def fin(k, x, y, z, s, paint='ivory'):
    """one plate of a dragon's back, standing across x"""
    P = [(0, -.55, -.1), (0, .62, -.1), (0, .95, .55), (0, .70, 1.55), (0, .25, .95)]
    k.hull_free([(x + a, y + q[1] * s, z + q[2] * s) for q in P for a in ((-.13 * s, .13 * s) if q[2] < .9 else (-.03 * s, .03 * s))], paint, 'paint')


# ================================================================== the guild
@house(39, 31, 'guild')
def guild(k, v):
    """the hunters' and wayfarers' hall: a red vault with a dragon's back, a beacon that is seen from the desert, and a wall of contracts inside"""
    F = .30
    foot(k, 38.4, 30.2, 2.5, F)
    k.zones = ((-.2, 3.0), (4.0, 6.2))
    X, Y0, Y1, H = 12.6, -9.0, 11.6, 7.6                                        # the hall outside: half its width, its front, its back, where the vault begins
    with k.push((0, Y0, 0)):
        wall(k, 2 * X, H, .7, [(0, 5.2, 5.0)], 'wall', F - .3)
        for x in (-9.9, -6.2, 6.2, 9.9):
            k.window(x, 2.7, 1.3, 2.2, 2), k.window(x, 6.0, 1.0, 1.1, 1)
    for yaw in (90, -90):
        with k.push((0, (Y0 + Y1) / 2, 0), yaw):
            with k.push((0, -X, 0)):
                wall(k, Y1 - Y0 - 1.38, H, .7, (), 'wall2', F - .3)
                for x in ((-8.2, -4.6, -1.0, 2.6, 6.2) if yaw == -90 else (7.6,)):
                    k.window(x, 5.6, 1.2, 1.5, 2)
    with k.push((0, Y1, 0), 180):
        wall(k, 2 * X, H, .7, (), 'wall2', F - .3)
        for x in (-9.4, -5.6, 5.6, 9.4):
            k.window(x, 2.8, 1.2, 1.7, 0), k.window(x, 6.0, 1.2, 1.2, 0)
        k.door(0, 1.8, 2.7, 0, 'green'), k.vent(2.6, 4.6, .8), k.pipe([(-11.8, -.2, 0), (-11.8, -.2, 7)], .15)
    # the vault, its ribs and the dragon's back along it
    k.vault(-X - .35, X + .35, Y0 + .2, Y1 + .1, H, 7.9, 'red', 20, 'metal', t=.45, solid=False)
    k.hull([(q * math.cos(a), y, H + .9 + 7.0 * math.sin(a)) for a in np.linspace(0, PI, 13) for y, q in ((Y0 + .3, X), (Y1, X))])
    for y in np.linspace(Y0 + .3, Y1, 8):
        k.tube([(-(X + .42) * math.cos(a), y, H + 7.98 * math.sin(a)) for a in np.linspace(0, PI, 19)], .20, 'bronze', 6, joint=False)
    for i, y in enumerate(np.linspace(Y0 + 1.0, Y1 - 1.0, 9)):
        fin(k, 0, y, H + 7.85, 1.5 - .11 * abs(i - 2), 'ivory')
    for s in (-1, 1):
        k.box((s * (X + .1), (Y0 + Y1) / 2, H + .05), (1.1, Y1 - Y0 + .5, .5), 'trim')
    with k.push((0, Y0 - .02, 0)):
        gable(k, X, H, 7.55, .6), k.box((0, -.10, H + .1), (2 * X + 1.0, .9, .5), 'trim')
        k.tube([(-(X + .15) * math.cos(a), -.12, H + .1 + 7.8 * math.sin(a)) for a in np.linspace(0, PI, 25)], .42, 'trim', 7, joint=False)
        k.window(0, 11.2, 4.6, 4.6, 1)
        for a in range(24):
            q = TAU * a / 24
            k.box((3.45 * math.cos(q), -.06, 11.2 + 3.45 * math.sin(q)), (.34, .22, .20), 'bronze', R=rot(0, -math.degrees(q)))
        star(k, (0, -.42, 11.2), 2.5, 'bronze', 'red', .30)
        for s in (-1, 1):
            k.window(s * 7.2, 9.4, 1.1, 1.8, 2)
            flag(k, s * 4.35, 8.0, 1.5, 4.6, ('teal', 'red')[s > 0])
    with k.push((0, Y1 + .02, 0), 180):
        gable(k, X, H, 7.55, .6, 'wall2')
        for x in (-5, 0, 5):
            k.window(x, 10.6, 1.4, 1.9, 2)
    # the porch: two great posts, a canopy like a wing, the leaves of the gate folded back
    for s in (-1, 1):
        k.lathe([(.95, F), (.95, .9), (.62, 1.3), (.50, 4.9), (.9, 5.5), (.9, 5.9)], 'ivory', (s * 3.7, -12.6, 0), 14), k.drum((s * 3.7, -12.6), .62, F, 5.9)
        k.lathe([(.66, 1.9), (.655, 2.5)], 'red', (s * 3.7, -12.6, 0), 14, cap=False), k.pod((s * 3.7, -13.65, 4.5), .30), k.cyl((s * 3.7, -12.7, 5.2), (s * 3.7, -13.65, 5.1), .05, 'charcoal', n=5)
        with k.push((s * 2.72, Y0 - .05, F), s * 100):
            k.box((s * -1.25, 0, 2.3), (2.5, .16, 4.5), 'teal'), k.block((s * -1.25, 0, 2.3), (2.5, .2, 4.6))
            for q in (.5, 1.7, 2.9, 4.1):
                k.box((s * -1.25, 0, q), (2.46, .24, .12), 'bronze')
            k.ring((s * -2.1, -.16, 1.4), .16, .03, 'bronze', (0, 1, 0), 12, 5)
        k.box((s * 2.78, Y0 + .3, 2.6), (.30, 1.1, 5.0), 'trim', solid=True)
    k.box((0, Y0 + .3, 5.15), (6.1, 1.1, .42), 'trim')
    k.hull_free([(x, y, z) for x, y, z in [(s * 5.0, Y0 + .1, 6.0) for s in (-1, 1)] + [(s * 5.0, Y0 + .1, 6.35) for s in (-1, 1)] + [(s * 5.6, -13.6, 5.85) for s in (-1, 1)] + [(s * 5.6, -13.6, 6.1) for s in (-1, 1)] + [(0, -14.4, 6.7), (0, -14.4, 6.4), (0, Y0 + .1, 7.0)]], 'teal', 'metal')
    k.hull([(s * 5.2, y, z) for s in (-1, 1) for y, z in ((Y0, 6.1), (Y0, 6.6), (-13.6, 5.9), (-13.6, 6.3))])
    k.stairs((0, -15.25, 0), 0, 9.0, F, .62), k.board((0, -13.95, 5.35), 6.2, .95, (4, 1, 4, 1))
    for s in (-1, 1):
        plant(k, (s * 6.6, -11.2, F), 2.6, 'teal'), k.block((s * 6.6, -11.2, F + .3), (.9, .9, .7))
        with k.push((s * 8.8, Y0 - .55, F)):
            pew(k, (0, 0, 0), 0, 2.4, 'teal', True)
    # the beacon
    T = (-15.5, -8.2)
    k.lathe_house([(3.9, F), (3.2, 1.8), (2.75, 11), (2.6, 21), (4.0, 22.4), (4.0, 23.3), (3.7, 23.35)], 'wall', (*T, 0), 22)
    for z, r, p in ((7.2, 2.98, 'trim'), (14, 2.74, 'red'), (14.7, 2.73, 'red'), (20.8, 2.68, 'trim')):
        k.ring((*T, z), r, .17, p, n=22, m=6)
    k.around((*T, 0), 2.9, 4.4, 5, lambda i: k.window(0, 0, .7, 1.5, 2), skip=(0,)), k.around((*T, 0), 2.7, 11.6, 5, lambda i: k.window(0, 0, .7, 1.6, 2)), k.around((*T, 0), 2.65, 17.8, 6, lambda i: k.window(0, 0, .6, 1.5, 1))
    with k.push((T[0], T[1] - 3.35, F)):
        k.door(0, 1.3, 2.4, 1, 'red')
    k.rail([(T[0] + math.cos(a) * 3.75, T[1] + math.sin(a) * 3.75, 23.3) for a in np.linspace(0, TAU, 13)[:-1]], 1.0, True, 1.6, solid=False)
    k.lathe([(1.5, 23.3), (1.5, 24.0), (1.1, 24.2)], 'wall3', (*T, 0), 16), k.lathe([(.95, 24.2), (1.15, 25.4), (.95, 26.6)], 'lamp', (*T, 0), 14, kind='lamp')
    for i in range(6):
        a = TAU * i / 6
        k.cyl((T[0] + 1.9 * math.cos(a), T[1] + 1.9 * math.sin(a), 23.3), (T[0] + 1.9 * math.cos(a), T[1] + 1.9 * math.sin(a), 26.9), .12, 'bronze', n=6)
    k.lathe_house([(2.9, 26.8), (3.0, 27.1), (1.7, 28.4), (.8, 30.2), (.35, 32.0)], 'teal', (*T, 0), 18), k.ring((*T, 33.3), 1.15, .09, 'bronze', (1, .2, 0), 24, 6), k.ring((*T, 33.3), .95, .07, 'bronze', (.2, 1, .3), 24, 6), k.ball((*T, 33.3), .42, 'red', 12, 8), k.cyl((*T, 32), (*T, 35.2), .06, 'bronze', .02, 5)
    # the low wing: stores and beds for those who come late, a terrace on top
    k.rbox((15.75, .9), (6.5, 19.4), 1.1, F, 6.2, 'wall2', solid=True), k.rbox((15.9, .9), (6.8, 20.0), 1.3, 5.9, 6.45, 'trim')
    k.rail([(18.7, -8.4, 6.45), (18.7, 10.2, 6.45), (13.2, 10.2, 6.45)], .95, False, 1.8, solid=False), k.rail([(13.2, -8.6, 6.45), (18.7, -8.6, 6.45)], .95, False, 1.8, solid=False)
    with k.push((15.9, -8.8, F)):
        k.door(-1.2, 1.3, 2.4, 1, 'green'), k.window(1.2, 1.7, 1.2, 1.4, 4), k.window(-1.3, 4.6, 1.0, 1.3, 2), k.window(1.3, 4.6, 1.0, 1.3, 2), k.blade(2.7, 4.0, .9, 2.4, (3, 3, 1, 2))
    with k.push((19.0, .9, F), 90):
        for x in (-7, -3.6, 0, 3.6, 7):
            k.window(x, 1.9, 1.1, 1.4, 4), k.window(x, 4.6, 1.0, 1.2, 0)
        k.vent(5.3, 3.4, .7)
    roof_kit(k, 14.4, 17.4, -4, 8, 6.45, 4)
    k.awning(0, 0, 0, 0, 0) if False else None
    guild_inside(k, F, X - .7, Y0 + .7, Y1 - .7)


def guild_inside(k, f, X, Y0, Y1):
    """the hall: X is half its width. The gallery runs round three sides at 4.2; the middle is open up to the vault"""
    G = 4.2
    k.floor(-X, X, Y0 - 5.2, Y1, f)
    with inside(k):
        old_boards(k, -X, X, Y0, Y1, f, [((1.9, Y0), (1.9, 4.4)), ((-1.9, Y0), (-1.9, 4.4)), ((0, Y0), (0, 4.6)), ((-4, 5.0), (4, 5.0)), ((1.6, 0), (4.0, -1.2), (8.2, -.9), (10.4, -.9)), ((-1.6, -7.4), (-5, -7.9), (-10.9, -8.0)), ((-1.6, -2.8), (-3, 2), (-6, 4.4))])
        for a in (-1, 1):
            k.box((a * 1.62, (Y0 + 4.6) / 2, f + .012), (.12, 4.6 - Y0, .012), STRAW, 'goods')
        carpet(k, (0, -1.6, f + .035), 2.9, 11.4, (BRICK, CREAM, SLATE), flat=True)
        for z0, z1 in ((f, 1.35),):
            with k.push((0, Y1, 0)):
                panel(k, 2 * X, z0, z1, 'green')
            with k.push((0, Y0, 0), 180):
                panel(k, 2 * X, z0, z1, 'green', skip=[(-2.7, 2.7)])
            for yaw in (90, -90):
                with k.push((0, (Y0 + Y1) / 2, 0), yaw):
                    with k.push((0, X, 0)):
                        panel(k, Y1 - Y0, z0, z1, 'green')
        with k.push((0, Y0, 0), 180):
            for x in (-9.9, -6.2, 6.2, 9.9):
                daylight(k, x, 2.7, 1.2, 1.9), daylight(k, x, 6.0, .9, .9)
            k.lathe([(2.35, 0), (2.35, .05)], 'lamp', (0, -.12, 11.2), 28, (0, -1, 0), kind='lamp'), k.ring((0, -.2, 11.2), 2.42, .16, 'wood', (0, 1, 0), 28, 6), star(k, (0, -.2, 11.2), 2.3, 'charcoal', 'charcoal', .08)
        # ribs under the vault, beams across, lanterns
        for y in np.linspace(Y0 + 1.6, Y1 - 1.4, 6):
            k.tube([(-(X + .32) * math.cos(a), y, 7.6 + 7.35 * math.sin(a)) for a in np.linspace(.04, PI - .04, 17)], .17, 'wood', 6, joint=False)
            k.box((0, y, 7.9), (2 * X, .26, .34), 'wood'), [k.box((s * 3.4, y, 9.9), (.18, .18, 3.8), 'wood') for s in (-1, 1)]
            for s in (-1, 1):
                k.hull_free([(s * X, y - .1, 6.5), (s * X, y + .1, 6.5), (s * X, y - .1, 7.8), (s * X, y + .1, 7.8), (s * (X - 1.4), y - .1, 7.8), (s * (X - 1.4), y + .1, 7.8)], 'wood')
        for y in (-5.6, -.8, 4.0):
            k.cyl((0, y, 7.8), (0, y, 6.5), .03, 'charcoal', n=5), k.ring((0, y, 5.9), 1.15, .07, 'bronze', n=20, m=6)
            for i in range(6):
                a = TAU * i / 6
                k.cyl((1.15 * math.cos(a), y + 1.15 * math.sin(a), 5.9), (0, y, 6.5), .014, 'charcoal', n=4), k.pod((1.15 * math.cos(a), y + 1.15 * math.sin(a), 5.62), .17)
        # ---- the gallery
        g0 = -1.6                                                            # where its left arm begins, at the head of the stairs
        slabs = ((-X, -9.3, g0, Y1), (9.3, X, -5.2, Y1), (-9.3, 9.3, 7.3, Y1))
        for x0, x1, y0, y1 in slabs:
            k.box(((x0 + x1) / 2, (y0 + y1) / 2, G - .13), (x1 - x0, y1 - y0, .26), 'wood', solid=True), boards(k, x0, x1, y0, y1, G)
            k.floor(x0, x1, y0, y1, G)
        for x0, x1, y in ((-9.3, 9.3, 7.3),):
            k.box((0, y - .06, G - .16), (18.6, .16, .42), 'red'), k.box((0, y - .10, G - .02), (18.6, .20, .08), 'bronze')
        for x, y0, y1 in ((-9.3, g0, 7.3), (9.3, -5.2, 7.3)):
            s = -1 if x > 0 else 1
            k.box((x + s * .06, (y0 + y1) / 2, G - .16), (.16, y1 - y0, .42), 'red'), k.box((x + s * .10, (y0 + y1) / 2, G - .02), (.20, y1 - y0, .08), 'bronze')
        k.quiet -= 1
        k.rail([(-9.36, g0, G), (-9.36, 7.36, G), (9.36, 7.36, G), (9.36, -5.2, G), (X, -5.2, G)], 1.0, False, 1.5), k.rail([(-9.36, g0, G), (-10.0, g0, G)], 1.0, False, 1.5)
        k.stairs((-10.95, -7.9, f), 0, 1.75, G - f, 6.3, 'wood2', 'wood')
        k.rail([(-9.9, -7.7, f + .25), (-9.9, g0, G)], .95, False, 1.6, solid=False)
        k.quiet += 1
        for x, y in ((-9.4, 2.6), (9.4, -4.9), (9.4, 3.1), (-9.4, 7.2), (-4.9, 7.2), (4.9, 7.2), (9.4, 7.2)):
            k.lathe([(.26, f), (.26, f + .3), (.15, f + .5), (.13, 3.2), (.26, 3.6), (.30, G - .26)], 'wood', (x, y, 0), 10), k.drum((x, y), .17, f, G - .2), k.lathe([(.17, 1.5), (.17, 1.62)], 'bronze', (x, y, 0), 10, cap=False)
        # ---- the desk where one signs on
        with k.push((0, 6.3, f)):
            zc = counter(k, 0, 0, 6.6, 0, 'red', 'trim', .72)
            ledger(k, (-1.5, 0, zc), 180), ledger(k, (1.6, .02, zc), 176), k.lathe([(.07, 0), (.075, .02), (.05, .07), (.012, .08), (.015, .11)], 'bronze', (.15, -.12, zc), 12)
            for i, x in enumerate((-2.7, 2.75)):
                k.cyl((x, .1, zc), (x, .1, zc + .42), .02, 'bronze', n=6), k.lathe([(.17, 0), (.10, .15), (.03, .19)], ('green', 'green')[i], (x, 0, zc + .40), 14), k.lathe([(.15, .01), (.002, .01)], 'lamp', (x, 0, zc + .40), 12, kind='lamp', cap=False)
            for i in range(5):
                k.box((-.75 + .03 * (i % 2), .05, zc + .02 + .035 * i), (.34, .26, .03), ('paper', 'red', 'cream', 'teal', 'paper')[i], R=rot(-6 + 4 * i))
            k.mark('guild_desk', (0, -1.15, 0), 180)
            k.post('sell', (-1.5, 1.05, 0), 0, 'merchant', 'jars', 'desk'), k.post('sell', (1.7, 1.05, 0), 0, 'merchant', 'jars', 'desk2')
            k.post('buy', (-1.6, -1.25, 0), 180, 'customer', '', 'desk', True), k.post('buy', (2.4, -1.25, 0), 180, 'customer', '', 'desk2', True)
        with k.push((0, Y1, f)):                                              # pigeonholes and the strong room behind it
            def letters(k, x0, x1, y, z, room, j):
                n = 4
                for i in range(n):
                    x = x0 + (x1 - x0) * (i + .5) / n
                    k.box((x0 + (x1 - x0) * i / n, y, z + room / 2), (.03, .34, room), 'wood')
                    for q in range(int(k.r.integers(0, 4))):
                        k.box((x, y - .02, z + .025 + .03 * q), (.24, .26, .022), pick(k, ('paper', 'cream', 'rose', 'paper')), 'goods', R=rot(k.r.uniform(-7, 7)))
            shelves(k, -4.4, -1.1, -.02, 0, 2.9, 7, letters, .45), shelves(k, 1.1, 4.4, -.02, 0, 2.9, 7, letters, .45)
            k.box((0, -.10, 1.15), (1.5, .20, 2.3), 'charcoal'), k.box((0, -.22, 1.15), (1.24, .06, 2.04), 'steel'), k.lathe([(.30, 0), (.30, .05), (.10, .09)], 'bronze', (0, -.25, 1.2), 14, (0, -1, 0))
            for i in range(5):
                a = TAU * i / 5
                k.cyl((0, -.30, 1.2), (.38 * math.cos(a), -.30, 1.2 + .38 * math.sin(a)), .022, 'bronze', n=6)
            k.block((0, -.15, 1.2), (1.6, .3, 2.4)), clock(k, (0, -.03, 2.95), .34)
            for s in (-1, 1):
                cabinet(k, (s * 6.4, -.30, 0), 2.4, .5, 1.1, 4, 5, 'wood', 'bronze', 'green'), poster(k, (s * 6.4, -.03, 2.35), 2.6, 1.3, (0, 6, 4, 2) if s < 0 else (4, 6, 4, 2))
                case(k, (s * 9.4, -.6, 0), 1.0, .7, .8, 'red'), case(k, (s * 10.4, -.55, 0), .8, .6, .6, 'green'), case(k, (s * 9.6, -.6, .8), .7, .5, .45, 'wood2')
        # ---- the wall of contracts, under the right arm of the gallery
        with k.push((X, -.9, f), -90):
            with k.push((0, 0, 0), 0):
                board_of_missions(k)
            k.mark('guild_board', (0, -1.7, 0), 180)
            pew(k, (0, -3.35, 0), 180, 2.6)
            for x in (-2.0, 1.9):
                k.post('look', (x, -1.25, 0), 180, '', '', None, True)
            for s in (-1, 1):
                k.lathe([(.16, 0), (.13, .05), (.035, .10), (.03, 1.9)], 'bronze', (s * 3.75, -.35, 0), 12), k.pod((s * 3.75, -.35, 2.15), .20), k.block((s * 3.75, -.35, 1), (.3, .3, 2))
        # ---- the hearth and deep seats, under the left arm
        with k.push((-X, 4.4, f), 90):
            k.box((0, -.35, .55), (2.2, .7, 1.1), 'clay2', 'wall'), k.box((0, -.55, .55), (1.1, .5, .72), 'dark'), k.box((0, -.42, 1.2), (2.6, .95, .14), 'trim'), k.box((0, -.28, 2.35), (1.5, .56, 2.3), 'wall3')
            for i in range(3):
                k.cyl((-.35 + .12 * i, -.62, .28 + .06 * i), (.35 - .08 * i, -.55, .30 + .05 * i), .06, 'wood', n=7)
            k.lathe([(.22, 0), (.17, .14), (.05, .34), (.004, .46)], 'lamp', (0, -.6, .34), 9, kind='lamp'), k.block((0, -.4, 1.1), (2.5, .9, 2.2)), helmet(k, (-.8, -.45, 1.27), .15, 'ochre'), pot(k, (.8, -.45, 1.27), .13, 'teal', 0, 'cream'), rooms.plate(k, (0, -.56, 2.4), .42, 'indigo', 'cream')
            k.light((0, -1.3, .9), 5, 55)
        carpet(k, (-8.1, 4.4, f + .035), 3.4, 3.6, (SLATE, STRAW, BRICK), flat=True), lowtable(k, (-8.0, 4.4, f), .55)
        teapot(k, (-8.05, 4.5, f + .43), .11, 'bronze'), rooms.plate(k, (-7.75, 4.15, f + .43), .12, 'cream', 'teal', (0, 0, 1))
        sofa(k, (-8.1, 6.25, f), 0, 2.5, 'red', 'ochre'), sofa(k, (-8.1, 2.5, f), 180, 2.5, 'teal', 'rose'), sofa(k, (-6.0, 4.4, f), -90, 1.05, 'indigo', 'ochre') if False else None
        # ---- tables where parties meet, and the map
        maptable(k, (4.6, 2.2, f), 1.35)
        k.mark('guild_map', (4.6, .2, 0 + f), 180)
        for a, kind in ((-25, 'talk'), (55, 'talk'), (200, 'talk')):
            q = math.radians(a)
            k.post(kind, (4.6 + 2.0 * math.cos(q), 2.2 + 2.0 * math.sin(q), f), math.degrees(math.atan2(-math.cos(q), math.sin(q))), '', '', 'map', True)
        for i, (x, y) in enumerate(((-5.4, -4.6), (-5.4, -.9), (5.4, -5.4))):
            longtable(k, (x, y, f), 0, 2.8, .9), pew(k, (x, y - .92, f), 180, 2.6), pew(k, (x, y + .92, f), 0, 2.6)
        # ---- trophies, colours, the head of the first machine the guild brought down
        with k.push((0, Y1 - .02, 8.75)):
            k.lathe([(1.75, 0), (1.75, .12), (1.6, .2)], 'wood', (0, 0, 0), 24, (0, -1, 0))
            k.hull_free([(s * x, -y, z) for s in (-1, 1) for x, y, z in ((.75, .1, .9), (.95, .1, 0), (.7, .1, -.9), (.55, 1.0, .8), (.75, 1.25, .1), (.45, 1.15, -.85), (.2, 1.5, -.4))], 'ivory', 'paint'), k.box((0, -1.30, .18), (1.15, .25, .2), 'dark'), [k.box((s * .32, -1.42, .18), (.26, .05, .1), 'red', 'lamp') for s in (-1, 1)]
            for s in (-1, 1):
                k.hull_free([(s * .7, -.3, .6), (s * .9, -.6, .5), (s * .75, -.6, .85), (s * 1.75, -.35, 1.75)], 'bronze'), k.cyl((s * .95, -.3, 0), (s * 1.15, -.3, 0), .3, 'charcoal', n=12)
        for s in (-1, 1):
            for i, y in enumerate((-4.4, .4, 5.2)):
                with k.push((s * X, y, 0), -90 * s):
                    if s > 0 or y > -3:
                        flag(k, 0, 7.2, 1.1, 2.0, ('teal', 'red', 'indigo')[i])
        # ---- up on the gallery: books, maps, quiet seats with a view of the hall
        with k.push((0, Y1, G)):
            def books(k, x0, x1, y, z, room, j):
                x = x0
                while x < x1 - .05:
                    w_, h_ = k.r.uniform(.035, .075), room * k.r.uniform(.62, .92)
                    if k.r.random() < .93:
                        k.box((x + w_ / 2, y, z + h_ / 2), (w_ - .006, .24, h_), pick(k, ('red', 'teal', 'indigo', 'ochre', 'cream', 'green', 'plum', 'clay2')), 'goods')
                    x += w_
            for x0 in (-8.2, -4.9, 1.7, 5.0):
                shelves(k, x0, x0 + 3.1, -.02, 0, 2.6, 6, books, .4)
            daylight(k, 0, 1.6, 2.0, 1.5), desk(k, (0, -1.9, 0), 180, 1.8, 'red')
        for x, y, a in ((-10.6, 6.0, 90), (-10.6, 2.6, 90)):
            sofa(k, (x - .85, y, G), a, 1.9, 'green', 'ochre'), lowtable(k, (x + .55, y + 1.45, G), .32)
        for y in (-3.4, .2, 3.8):
            longtable(k, (X - .55, y, G), 90, 1.7, .8, 'wood2', .76, False), chair(k, (X - 1.5, y, G), 90, 'teal'), ledger(k, (X - .6, y + .3, G + .76), 90), k.pod((X - .35, y - .55, G + 1.15), .13)
        for x, y in ((-10.9, 9.2), (10.9, 9.2)):
            plant(k, (x, y, G), 1.9, 'indigo'), k.block((x, y, G + .3), (.6, .6, .6))
        for x, y, z, r, c in ((0, -5.6, 5.3, 11, 330), (0, 1.6, 5.3, 12, 380), (0, 9.1, 3.3, 6, 90), (X - 1.4, -.9, 3.2, 7, 130), (-9.4, 6.5, 3.2, 6, 80), (0, 8.9, 6.6, 8, 110)):
            k.light((x, y, z), r, c)
        for x, y in ((X - 1.2, -.9), (-9.9, 1.1), (0, 8.9), (-6.4, 9), (6.4, 9)):
            lamp(k, x, y, G - .26, .7, .14)
        # ---- the side to the left of the door is lived in too: rugs under the tables, stools drawn up, crates somebody has not carried upstairs yet
        carpet(k, (5.4, -5.4, f + .035), 3.7, 2.9, (SAGE, CREAM, BRICK), flat=True), round_rug(k, (4.6, 2.2, f + .012), 2.35, (SLATE, CREAM, BRICK))
        carpet(k, (8.0, 4.75, f + .035), 2.3, 1.7, (BRICK, STRAW, SAGE), flat=True)
        for a, r_, p in ((103, 1.85, 'teal'), (150, 1.9, 'clay'), (15, 2.0, 'ochre')):
            q = math.radians(a)
            low_stool(k, (4.6 + r_ * math.cos(q), 2.2 + r_ * math.sin(q), f), p, a - 90)
        crate(k, (3.85, -7.72, f), .78, 'wood2', 4), crate(k, (4.72, -7.80, f), .62, SAGE, -7), crate(k, (3.92, -7.75, f + .78), .50, 'wood', 17), basket(k, (5.45, -7.85, f), .27, .46, 'ochre')
        for i, (x, y, e) in enumerate(((5.38, -7.9, 5), (5.52, -7.8, -7), (5.45, -7.95, 11), (5.4, -7.76, -3))):
            k.cyl((x, y, f + .1), (x + math.sin(math.radians(e)) * .8, y - .03, f + .88 - .05 * i), .035, ('paper', CREAM, 'rose', 'paper')[i], n=8, kind='goods')
        k.block((5.45, -7.85, f + .3), (.5, .5, .6)), broom(k, (6.25, -8.0, f), 6, 0)
        barrel(k, (8.15, -6.55, f), .36, .78), k.lathe([(.47, 0), (.47, .035), (.01, .035)], 'wood2', (8.15, -6.55, f + .78), 20), k.drum((8.15, -6.55), .40, f, f + .8, 8)
        for a, p in ((95, BRICK), (205, 'teal'), (322, STRAW)):
            q = math.radians(a)
            low_stool(k, (8.15 + .86 * math.cos(q), -6.55 + .86 * math.sin(q), f), p, a - 90)
        for i in range(7):                                                   # a game of cards, not finished
            a = i * 2.4
            k.box((8.15 + .23 * math.cos(a), -6.55 + .23 * math.sin(a), f + .818 + .002 * i), (.062, .092, .003), (CREAM, 'paper', BRICK)[i % 3], 'goods', R=rot(47 * i))
        k.lathe([(.035, 0), (.045, .10), (.038, .10), (.002, .03)], 'teal', (8.40, -6.42, f + .815), 10), k.lathe([(.035, 0), (.045, .10), (.038, .10), (.002, .03)], 'clay', (7.93, -6.80, f + .815), 10)
        k.lathe([(.075, 0), (.075, .02), (.03, .03)], 'bronze', (8.17, -6.72, f + .815), 10), k.pod((8.17, -6.72, f + .97), .085), k.light((7.7, -6.6, 2.0), 5, 45)      # they play by a lantern
        crate(k, (8.0, 4.85, f + .05), .56, 'wood2', 8), low_stool(k, (7.15, 4.7, f + .05), 'red', 95), low_stool(k, (8.75, 4.55, f + .05), SLATE, -80), teapot(k, (8.0, 4.9, f + .62), .10, 'bronze')
        basket(k, (-11.35, 2.75, f), .32, .42, 'ochre'), k.block((-11.35, 2.75, f + .25), (.6, .6, .5))
        for i in range(5):                                                   # wood for the hearth
            k.cyl((-11.55 + .09 * i, 2.55 + .05 * (i % 2), f + .30 + .05 * (i % 3)), (-11.45 + .06 * i, 2.98 - .04 * (i % 2), f + .46 + .04 * (i % 3)), .05, ('wood', 'trunk')[i % 2], n=7)
    k.way((0, -17.2), (0, -13.0), (0, -7.6), (0, -3.0), (0, 1.2), (0, 4.4)), k.way((0, 1.2), (4.0, -1.2), (8.2, -.9), wide=.4), k.way((0, -3.0), (-3.0, 2.0), wide=.4)


# ================================================================== the house of design
def plinth(k, o, r, h, paint='trim', ring='bronze'):
    k.lathe([(r * 1.08, 0), (r * 1.08, .08), (r, .12), (r, h - .06), (r * 1.06, h)], paint, o, 16), k.ring((o[0], o[1], o[2] + h - .10), r * 1.02, .025, ring, n=16, m=5), k.drum((o[0], o[1]), r * 1.05, o[2], o[2] + h)


def thruster(k, o, s=1.):
    x, y, z = o
    k.lathe([(.16 * s, 0), (.42 * s, .02), (.36 * s, .28 * s), (.24 * s, .42 * s), (.24 * s, .5 * s), (.40 * s, .56 * s), (.44 * s, 1.1 * s), (.30 * s, 1.35 * s), (.10 * s, 1.4 * s)], 'steel', o, 16), k.lathe([(.36 * s, .015), (.002, .10 * s)], 'charcoal', o, 14, cap=False)
    for q in (.62, .98):
        k.ring((x, y, z + q * s), .43 * s, .03 * s, 'bronze', n=16, m=5)
    for i in range(6):
        a = TAU * i / 6
        k.tube([(x + .44 * s * math.cos(a), y + .44 * s * math.sin(a), z + .62 * s), (x + .5 * s * math.cos(a), y + .5 * s * math.sin(a), z + .45 * s), (x + .30 * s * math.cos(a), y + .30 * s * math.sin(a), z + .34 * s)], .022 * s, 'red' if i % 2 else 'bronze', 5)


def reactor(k, o, s=1.):
    """a cell of the kind that drives a Castellan"""
    x, y, z = o
    k.lathe([(.34 * s, 0), (.38 * s, .10 * s), (.30 * s, .16 * s)], 'charcoal', o, 14), k.lathe([(.23 * s, .16 * s), (.23 * s, .86 * s)], 'lamp', o, 14, kind='lamp', cap=False), k.lathe([(.30 * s, .86 * s), (.38 * s, .92 * s), (.30 * s, 1.06 * s), (.10 * s, 1.12 * s)], 'charcoal', o, 14)
    for i in range(6):
        a = TAU * i / 6
        k.cyl((x + .30 * s * math.cos(a), y + .30 * s * math.sin(a), z + .12 * s), (x + .30 * s * math.cos(a), y + .30 * s * math.sin(a), z + .94 * s), .028 * s, 'bronze', n=6)


def machine_leg(k, o):
    """the lower half of a machine's leg, standing in a frame, half of its plates off"""
    x, y, z = o
    with k.push(o):
        k.hull_free([(a * p, b, h) for a in (-1, 1) for p, b, h in ((.8, -1.5, .1), (.8, 1.0, .1), (.6, -1.2, .75), (.55, .8, .95), (.45, .1, 1.2))], 'red', 'paint'), k.box((0, -.2, .06), (1.7, 2.7, .14), 'charcoal')
        for s in (-1, 1):
            k.cyl((s * .42, .15, 1.1), (s * .38, .35, 3.6), .11, 'steel', n=10), k.cyl((s * .42, .15, 1.0), (s * .40, .25, 2.2), .17, 'bronze', n=10)
        k.hull_free([(a * p, b, h) for a in (-1, 1) for p, b, h in ((.42, -.55, 1.3), (.60, -.62, 2.4), (.52, -.5, 3.7), (.42, -.15, 1.4), (.55, -.1, 3.6))], 'red', 'paint'), k.box((0, -.64, 2.5), (.34, .10, 1.5), 'ivory')
        k.cyl((-.75, .2, 3.95), (.75, .2, 3.95), .42, 'charcoal', n=16), k.cyl((-.82, .2, 3.95), (.82, .2, 3.95), .26, 'bronze', n=14)
        k.hull_free([(a * p, b, h) for a in (-1, 1) for p, b, h in ((.4, -.35, 4.2), (.62, -.6, 5.6), (.62, .6, 5.6), (.4, .6, 4.2))], 'steel'), k.box((0, -.55, 5.0), (.8, .12, 1.0), 'red')
        for i in range(4):
            k.tube([(.2 - .12 * i, .55, 1.3), (.25 - .14 * i, .75, 2.4), (.2 - .12 * i, .62, 3.6)], .035, ('red', 'ochre', 'charcoal', 'teal')[i], 5)
        k.block((0, 0, 1.0), (1.8, 2.8, 2.0)), k.block((0, .1, 3.7), (1.5, 1.4, 3.6))


def gantry(k, x, y, z, w, h, reach=0.):
    """an overhead crane across x with a chain hoist"""
    for s in (-1, 1):
        k.box((x + s * w / 2, y, z + h / 2), (.28, .28, h), 'ochre', solid=True), k.box((x + s * w / 2, y, z + .08), (.5, 1.3, .16), 'charcoal')
        for q in (-1, 1):
            k.cyl((x + s * w / 2, y, z + h * .55), (x + s * w / 2, y + q * .55, z + .1), .06, 'ochre', n=6)
    k.box((x, y, z + h), (w + .5, .34, .5), 'ochre'), [k.box((x - w / 2 + w * (i + .5) / 7, y - .18, z + h), (w / 16, .02, .36), 'charcoal') for i in range(7)]
    k.box((x + reach, y, z + h - .42), (.8, .6, .4), 'charcoal'), k.cyl((x + reach, y, z + h - .6), (x + reach, y, z + h - 1.3), .035, 'steel', n=5), k.ring((x + reach, y, z + h - 1.45), .15, .04, 'steel', (0, 1, 0), 12, 6, arc=(-60, 240))


def blackboard(k, c, w, h):
    """sums and drawings in chalk; on a wall facing -y"""
    x, y, z = c
    k.box((x, y - .03, z), (w + .16, .06, h + .16), 'wood'), k.box((x, y - .07, z), (w, .03, h), 'leaf2', 'goods'), k.box((x, y - .14, z - h / 2 - .06), (w, .16, .04), 'wood')
    L = lambda a, b, c_, d: k.cyl((x + a * w / 2, y - .09, z + b * h / 2), (x + c_ * w / 2, y - .09, z + d * h / 2), .008, 'cream', n=4)
    k.ring((x - w * .28, y - .09, z), h * .30, .008, 'cream', (0, 1, 0), 22, 4), k.ring((x - w * .28, y - .09, z), h * .14, .008, 'cream', (0, 1, 0), 16, 4), L(-.94, 0, -.18, 0), L(-.56, -.82, -.56, .82), L(-.56, 0, -.30, .5)
    for i in range(6):
        k.box((x + w * .20 - .1 * (i % 3), y - .09, z + h * .36 - h * .13 * i), (w * (.34 - .05 * (i % 3)), .008, .022), 'cream', 'goods')
    L(.62, -.7, .62, .3), L(.62, -.7, .95, -.7), L(.62, -.6, .74, -.2), L(.74, -.2, .82, -.25), L(.82, -.25, .93, .25)


@house(38, 30, 'research')
def research(k, v):
    """the house of design: a workshop with a roof of north lights, a round laboratory under a dome that opens, and a tower for trying engines"""
    F = .30
    foot(k, 37.4, 29.4, 2.0, F)
    k.zones = ((-.2, 3.0), (3.6, 5.8))
    X0, X1, Y0, Y1, H = -16.8, 8.2, -8.0, 12.4, 7.4
    XM, W = (X0 + X1) / 2, X1 - X0
    with k.push((XM, Y0, 0)):
        wall(k, W, H, .6, [(-1.0, 7.0, 5.0)], 'wall', F - .3)
        for x in (-10.4, -7.6, 5.2, 8.0, 10.6):
            k.window(x, 2.7, 1.7, 2.6, 2 if abs(x) > 9 else 0)
        k.board((-1.0, -.12, 6.1), 7.4, 1.0, (0, 2, 4, 1)), k.box((-1.0, -.35, 5.25), (8.0, .7, .3), 'trim')
        k.awning(-1.0, 5.1, 7.6, 2.4)
    for yaw, L, off in ((90, Y1 - Y0 - 1.18, X1), (-90, Y1 - Y0 - 1.18, -X0)):
        with k.push((0, (Y0 + Y1) / 2, 0), yaw):
            with k.push((0, -off, 0)):
                wall(k, L, H, .6, [(3.1, 2.6, 3.6)] if yaw == 90 else (), 'wall2', F - .3)
                for x in ((-7.6, -4.4, -1.2, 2.0, 5.2, 8.0) if yaw == -90 else (-7.8, 7.6)):
                    k.window(x, 4.6, 1.5, 2.2, 0)
    with k.push((XM, Y1, 0), 180):
        wall(k, W, H, .6, (), 'wall2', F - .3)
        for x in (-9, -5.5, 2.5, 6, 9.5):
            k.window(x, 4.8, 1.7, 1.8, 0)
        k.door(-2, 2.2, 2.8, 0, 'green'), k.vent(6.2, 2.0, .9), k.pipe([(11.2, -.25, 0), (11.2, -.25, 7.0)], .18)
    # the roof: four teeth, glass towards the back
    n = 4
    k.box((XM, (Y0 + Y1) / 2, H + .12), (W + .5, .6, .3), 'trim') if False else None
    for s in (Y0 + .1, Y1 - .1):
        k.box((XM, s, H + .05), (W + .8, .9, .5), 'trim')
    for i in range(n):
        a, b = X0 + W * i / n, X0 + W * (i + 1) / n
        P = [(a - .1, H), (b, H), (b, H + 3.3)]
        k.hull_free([(x, y, z + t) for x, z in ((a - .1, H + .05), (b + .15, H + 3.35)) for t in (0, .32) for y in (Y0 - .25, Y1 + .25)], 'teal', 'metal')
        k.hull([(x, y, z) for x, z in P for y in (Y0, Y1)])
        for y in (Y0, Y1 - .4):
            k.hull_free([(x, y + t, z) for x, z in P for t in (0, .4)], 'wall')
        for j in range(9):
            y0, y1 = Y0 + .4 + (Y1 - Y0 - .8) * j / 9, Y0 + .4 + (Y1 - Y0 - .8) * (j + 1) / 9
            k.box((b, (y0 + y1) / 2, H + 1.7), (.08, y1 - y0 - .14, 2.7), 'glass', 'glass'), k.box((b, y0, H + 1.7), (.2, .12, 3.1), 'bronze')
            k.box((b - .06, (y0 + y1) / 2, H + 1.7), (.03, y1 - y0 - .14, 2.7), 'lamp', 'lamp')
        k.box((b, (Y0 + Y1) / 2, H + .25), (.3, Y1 - Y0, .4), 'trim'), k.box((b, (Y0 + Y1) / 2, H + 3.1), (.24, Y1 - Y0, .24), 'bronze')
    # folding gates
    for s in (-1, 1):
        for j in range(2):
            with k.push((XM - 1.0 + s * (3.6 + j * .55), Y0 - .1, F), s * (96 - 6 * j)):
                k.box((s * -.9, 0, 2.35), (1.75, .10, 4.6), 'green'), k.block((s * -.9, 0, 2.35), (1.75, .16, 4.6)), k.box((s * -.9, -.02, 3.3), (1.3, .14, 1.5), 'glass', 'glass'), [k.box((s * -.9, 0, q), (1.72, .16, .10), 'bronze') for q in (.4, 2.2, 4.4)]
    # the laboratory
    C = (12.9, .6)
    k.lathe_house([(5.5, F), (5.2, 1.0), (5.05, 6.2), (5.5, 6.7), (5.5, 7.4), (4.9, 7.7)], 'wall', (*C, 0), 26, solid=False)
    for i in range(20):
        a0 = TAU * (i + .5) / 20
        if abs(((math.degrees(a0) - 165.3 + 180) % 360) - 180) > 14:            # one walks in from the workshop
            k.hull([(C[0] + r * math.cos(a0 + s * PI / 20), C[1] + r * math.sin(a0 + s * PI / 20), z) for r in (4.6, 5.25) for s in (-1, 1) for z in (F, 7.4)])
    k.drum(C, 5.2, 7.3, 11.6, 0, 1.6)
    k.dome((*C, 7.7), 4.9, 4.7, 'teal', 10)
    for s in (-1, 1):                                                        # the shutter and the great glass
        k.box((C[0] + s * .85, C[1] - 3.4, 10.3), (.16, 2.8, 3.4), 'bronze', R=rot(0, 0, 38))
    k.cyl((C[0], C[1] - .5, 10.0), (C[0], C[1] - 5.2, 13.2), .62, 'ivory', .55, 14), k.cyl((C[0], C[1] - 5.2, 13.2), (C[0], C[1] - 5.9, 13.68), .70, 'bronze', n=14), k.ring((C[0], C[1] - 2.8, 11.57), .66, .07, 'red', (0, -4.7, 3.2), 14, 5)
    k.around((*C, 0), 5.15, 3.4, 9, lambda i: k.window(0, 0, 1.2, 2.2, 2), a0=10, skip=(6, 7)), k.ring((*C, 5.6), 5.12, .12, 'teal', n=26)
    # the tower for trying engines
    T = (12.6, 10.0)
    k.rbox(T, (5.4, 5.4), .7, F, 9.4, 'wall3', solid=True), k.rbox(T, (6.0, 6.0), .8, 9.1, 9.7, 'trim')
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((T[0] + sx * 2.1, T[1] + sy * 2.1, 14.7), (.3, .3, 10.2), 'ochre')
            for j in range(3):
                z = 10 + 3.2 * j
                k.cyl((T[0] + sx * 2.1, T[1] - 2.1 * sy, z), (T[0] + sx * 2.1, T[1] + 2.1 * sy, z + 3.0), .06, 'bronze', n=5) if sy > 0 else k.cyl((T[0] - 2.1 * sx, T[1] + sy * 2.1, z), (T[0] + 2.1 * sx, T[1] + sy * 2.1, z + 3.0), .06, 'bronze', n=5) if sx > 0 else None
    for z in (13.2, 16.4, 19.6):
        k.box((*T, z), (4.8, 4.8, .22), 'ochre') if z > 19 else [k.box((T[0] + s * 2.1, T[1], z), (.2, 4.4, .2), 'ochre') for s in (-1, 1)] + [k.box((T[0], T[1] + s * 2.1, z), (4.4, .2, .2), 'ochre') for s in (-1, 1)]
    k.lathe([(1.5, 12.0), (1.15, 13.4), (.62, 14.4), (.62, 14.9), (1.25, 15.4), (1.3, 17.6), (.9, 18.4), (.3, 19.5)], 'steel', (*T, 0), 18), k.lathe([(1.3, 12.02), (.004, 12.7)], 'charcoal', (*T, 0), 16, cap=False), [k.ring((*T, z), 1.32, .08, 'red', n=18, m=5) for z in (15.8, 17.0)]
    k.lathe([(1.7, 9.7), (1.9, 10.0), (1.3, 10.1), (.9, 9.8)], 'charcoal', (*T, 0), 16), k.mast((T[0], T[1], 19.7), 5), k.dish((T[0] - 1.6, T[1] - 1.6, 19.7), 1.2, 20, 40)
    with k.push((T[0] + 2.7, T[1], F), 90):
        k.door(0, 1.4, 2.4, 1, 'red'), k.window(0, 6.0, 1.4, 1.5, 0)
    k.pipe([(9.0, 10.8, 3.2), (9.9, 10.8, 3.2)], .3), k.pipe([(9.0, 11.6, 5.2), (9.9, 11.6, 5.2)], .22, 'red')
    # the yard before it
    for x, y in ((-15.9, -10.4), (6.6, -10.4)):
        agave(k, (x, y, F), .8)
    with k.push((12.9, -8.4, F)):                                             # a retired walker's foot, as a monument
        plinth(k, (0, 0, 0), 1.7, .7, 'wall3'), k.hull_free([(a * p, b, h + .7) for a in (-1, 1) for p, b, h in ((1.0, -1.6, 0), (1.1, 1.1, 0), (.8, -1.2, .8), (.7, .9, 1.2), (.5, .1, 1.7))], 'rust', 'paint'), k.cyl((0, .2, 2.0), (.15, .5, 4.0), .30, 'steel', n=12), k.block((0, 0, 1.4), (2.2, 2.8, 2.0))
    with k.push((4.2, -9.0, F)):
        pew(k, (0, 0, 0), 0, 2.4, 'teal', True)
    k.stairs((XM - 1.0, -15.0, 0), 0, 9.0, F, .62)
    research_inside(k, F, X0 + .6, X1 - .6, Y0 + .6, Y1 - .6, XM, C)


def research_inside(k, f, x0, x1, y0, y1, xm, C):
    G = 3.9
    k.floor(x0, x1, y0 - 6.0, y1, f), k.floor(C[0] - 4.4, C[0] + 4.4, C[1] - 4.4, C[1] + 4.4, f)
    with inside(k):
        tiles(k, x0, x1, y0, y1, f, 2.0)
        for x in (xm - 4.4, xm + 2.4):                                        # a painted lane from the gate to the stand
            k.box((x, (y0 + 6) / 2, f + .014), (.14, 6 - y0, .012), 'ochre', 'goods')
        for yaw, L, off in ((180, x1 - x0, -y0), (0, x1 - x0, y1), (90, y1 - y0, 0), (-90, y1 - y0, 0)):
            t = ((xm if yaw in (0, 180) else (x0 if yaw == 90 else x1)), (y0 if yaw == 180 else y1 if yaw == 0 else (y0 + y1) / 2), 0)
            with k.push(t, yaw):
                panel(k, L, f, 1.5, 'teal', 'wood', [(-4.6 + 2.0, 4.6)] if yaw == 180 else [(-2.6 - 1.4 + .8, -2.6 + 1.4 + .8)] if yaw == -90 and False else [(-4.8, -1.4)] if yaw == -90 else ())
        with k.push((xm, y0, 0), 180):
            for x in (-10.4, -7.6, 7.6 + .0, 10.4):
                daylight(k, x, 2.9, 1.5, 2.2)
        with k.push((x0, (y0 + y1) / 2, 0), 90):
            for x in (-8.0, -5.2, -2.0, 1.2, 4.4, 7.6):
                daylight(k, x, 5.3, 1.4, 1.3)
        # beams under the teeth
        for i in range(1, 4):
            x = x0 - .6 + (x1 - x0 + 1.2) * i / 4
            k.box((x, (y0 + y1) / 2, 7.25), (.30, y1 - y0, .42), 'bronze')
            for y in (y0 + 6.2, y1 - 6.2):
                k.box((x, y, (f + 7.1) / 2), (.30, .30, 7.1 - f), 'bronze', solid=True), k.box((x, y, f + .5), (.42, .42, 1.0), 'ochre')
        # ---- the stand: the leg of a machine under the crane
        S = (xm - 1.0, 5.2)
        k.box((S[0], S[1], f + .10), (7.4, 5.6, .20), 'wall3', solid=True), [k.box((S[0] - 3.7 + 7.4 * (i + .5) / 12, S[1] - 2.81, f + .11), (.36, .03, .16), 'ochre' if i % 2 else 'charcoal') for i in range(12)]
        machine_leg(k, (S[0], S[1] - .2, f + .2)), gantry(k, S[0], S[1] + .6, f + .2, 6.4, 6.3)
        ladder(k, (S[0] + 1.35, S[1] - .2, f + .2), 4.2, 90, 10), k.block((S[0] + 1.6, S[1] - .2, f + 1.4), (.9, .5, 2.6))
        case(k, (S[0] - 2.5, S[1] - 1.8, f + .2), .9, .5, .55, 'red'), oilcan(k, (S[0] - 2.4, S[1] - 1.8, f + .75), .09)
        k.post('work', (S[0] - .5, S[1] - 2.35, f + .2), 180, 'worker', '', 'stand', False), k.post('work', (S[0] + 2.6, S[1] + .3, f + .2), 90, 'worker', '', 'stand2', False)
        # ---- where a project is chosen: the drawings under glass, the wall of cards behind it
        D = (xm + 9.0, -2.4)
        with k.push((D[0], D[1], f)):
            k.box((0, 0, .45), (3.6, 1.3, .9), 'wood', solid=True), k.box((0, 0, .93), (3.9, 1.6, .08), 'bronze'), k.box((0, 0, .985), (3.6, 1.3, .03), 'blue', 'goods')
            for i in range(4):
                k.box((-1.35 + .9 * i, -.67, .5), (.74, .04, .6), 'teal'), k.ball((-1.35 + .9 * i, -.71, .5), .035, 'bronze', 6, 4)
            for a, b, c_, d in ((-1.5, -.4, -.4, -.4), (-1.5, -.4, -1.5, .4), (-1.5, .4, -.4, .4), (-.4, .4, -.4, -.4), (-1.5, 0, -.1, 0), (.3, -.45, .9, .45), (.9, .45, 1.5, -.45), (.3, -.45, 1.5, -.45), (.9, -.45, .9, .5)):
                k.cyl((a, b, 1.005), (c_, d, 1.005), .008, 'cream', n=4)
            k.ring((-.95, 0, 1.005), .28, .008, 'cream', n=18, m=4), k.ring((.9, -.1, 1.005), .18, .008, 'cream', n=16, m=4)
            reactor(k, (1.35, .3, 1.0), .34), gear(k, (-1.5, .45, 1.03), .12, .05, 'bronze', (0, 0, 1), 10)
            k.mark('research_desk', (0, -1.35, 0), 180), k.post('sell', (.2, 1.25, 0), 0, 'merchant', 'parts', 'design'), k.post('look', (-1.4, -1.35, 0), 180, '', '', 'design', True)
        # ---- drawing boards by the windows
        for i, y in enumerate((-4.6, -1.0, 2.6)):
            with k.push((x0 + 2.0, y, f), 90):
                drafting(k, (0, 0, 0), 0, ('green', 'red', 'teal')[i]), stool(k, (0, -.95, 0), 'red', .64) if i != 1 else None
                if i != 1:
                    k.seat((0, -.95, 0), 180, .66, True)
                k.post('work' if i == 1 else 'stool', (0, -.95, 0), 180, 'worker', '', 'draw%d' % i, False)
            k.pod((x0 + .5, y + 1.7, 3.4), .15)
        with k.push((x0, 7.2, f), 90):
            blackboard(k, (0, -.02, 1.95), 4.6, 1.7), k.post('work', (.9, -1.2, 0), 180, 'worker', '', 'chalk', False), chair(k, (-1.5, -2.2, 0), 180, 'red')
        # ---- the parts one can have, each on its stand along the front and the right wall
        for i, (x, y) in enumerate(((x0 + 1.6, y0 + 1.4), (x0 + 4.6, y0 + 1.3), (xm + 4.4, y0 + 1.5), (xm + 7.4, y0 + 1.5), (xm + 10.4, y0 + 1.5))):
            plinth(k, (x, y, f), .62, .82, ('red', 'teal', 'trim', 'red', 'teal')[i])
            o = (x, y, f + .82)
            if i == 0:
                thruster(k, o, .8)
            elif i == 1:                                                    # a plate of armour, cut to show its layers
                for j, p in enumerate(('ivory', 'red', 'steel', 'charcoal')):
                    k.hull_free([(x + a * (.42 - .05 * j), y - .10 + .09 * j + t, o[2] + b) for a, b in ((-1, .12), (1, .12), (-1.1, .7), (1.1, .7), (-.5, 1.12), (.5, 1.12)) for t in (0, .06)], p, 'paint')
            elif i == 2:
                reactor(k, o, .95)
            elif i == 3:                                                    # an eye
                k.lathe([(.10, 0), (.08, .5), (.05, .6)], 'charcoal', o, 10), k.ball((x, y, o[2] + .92), .34, 'ivory', 16, 10), k.cyl((x, y - .22, o[2] + .92), (x, y - .46, o[2] + .92), .19, 'charcoal', n=14), k.cyl((x, y - .44, o[2] + .92), (x, y - .47, o[2] + .92), .15, 'red', n=14, kind='lamp'), k.ring((x, y, o[2] + .92), .36, .03, 'bronze', (1, 0, .3), 18, 5)
            else:                                                           # a wrist with its gears
                k.cyl((x - .4, y, o[2] + .45), (x + .35, y, o[2] + .45), .13, 'steel', n=12), [gear(k, (x + q, y, o[2] + .45), .28 - .06 * j, .10, ('bronze', 'ochre', 'steel')[j], (1, 0, 0), 12) for j, q in enumerate((-.22, .02, .22))], k.box((x, y, o[2] + .06), (.6, .3, .12), 'wood'), [k.box((x + q, y, o[2] + .25), (.06, .2, .4), 'wood') for q in (-.36, .32)]
            k.lathe([(.05, 0), (.03, .04), (.02, .5)], 'bronze', (x + .85, y - .55, f), 8), k.box((x + .85, y - .55, f + .62), (.42, .05, .28), 'paper', R=rot(0, 0, 20))
            shade(k, (x, y, 7.1), .26, 2.6, 'green')
        # ---- benches, machines and stores
        with k.push((xm + 9.0, y1, f)):
            shelves(k, -3.2, 2.6, -.02, 0, 3.0, 5, FILL[3], .5), clock(k, (-4.4, -.03, 3.4), .32)
        with k.push((xm - 9.2, y1, f)):
            bench(k, (0, -.55, 0), 3.4), tools(k, (0, -.03, 1.95), 3.0, 1.2), k.post('work', (0, -1.55, 0), 180, 'worker', '', 'bench', False)
        with k.push((xm + 7.6, 6.4, f)):                                      # a lathe as long as a man
            k.box((0, 0, .35), (2.6, .7, .7), 'green', solid=True), k.box((0, 0, .78), (2.9, .5, .16), 'steel'), k.box((-1.05, 0, 1.12), (.7, .6, .6), 'green'), k.cyl((-.7, 0, 1.15), (-.5, 0, 1.15), .24, 'steel', n=14), k.cyl((-.5, 0, 1.15), (.8, 0, 1.15), .09, 'bronze', n=10), k.box((1.05, 0, 1.0), (.4, .4, .4), 'charcoal'), k.box((.1, -.25, .98), (.4, .5, .22), 'charcoal'), k.ring((.1, -.56, 1.0), .14, .02, 'bronze', (0, 1, 0), 12, 5)
            gauge(k, (-1.05, -.31, 1.15), .12), k.post('work', (.1, -.95, 0), 180, 'worker', '', 'lathe', False)
            k.block((0, 0, .8), (2.8, .7, 1.2))
        for i, (x, y) in enumerate(((xm + 5.0, 9.8), (xm + 6.1, 10.0), (xm - 5.6, 10.6), (xm - 4.4, 10.5))):
            barrel(k, (x, y, f), .34, .95, ('red', 'teal', 'ochre', 'green')[i]) if i < 2 else case(k, (x, y, f), 1.0, .8, .7, ('wood', 'red')[i - 2])
        for x, y in ((xm - 7.4, -3.4), (xm + 1.2, -3.6)):
            shade(k, (x, y, 7.0), .42, 1.7, 'green'), shade(k, (x, y + 6.5, 7.0), .42, 1.7, 'green')
        # ---- the round laboratory
        cx, cy = C
        k.lathe([(5.0, f + .004), (.01, f + .004)], 'indigo', (cx, cy, 0), 26, cap=False, kind='goods'), k.ring((cx, cy, f + .02), 3.6, .05, 'ochre', n=30, m=4), k.lathe([(4.62, f), (4.6, 7.3)], 'ivory', (cx, cy, 0), 26, cap=False) if False else None
        for i in range(24):                                                 # its wall from within, a rib between every two panels
            a = TAU * (i + .5) / 24
            if abs(((math.degrees(a) - 165.3 + 180) % 360) - 180) < 17:
                continue
            with k.push((cx, cy, 0), math.degrees(a) - 90):
                k.box((0, 4.56, (f + 7.3) / 2), (1.24, .06, 7.3 - f), 'ivory'), k.box((.61, 4.48, (f + 7.3) / 2), (.10, .14, 7.3 - f), 'bronze'), k.box((0, 4.49, f + .6), (1.2, .08, 1.2), 'teal')
                if i % 3 == 1:
                    k.box((0, 4.50, 3.2), (.8, .04, 1.7), 'lamp', 'lamp'), k.box((0, 4.47, 3.2), (.05, .05, 1.7), 'wood'), k.box((0, 4.47, 3.3), (.8, .05, .05), 'wood')
        for i in range(8):
            a = TAU * i / 8
            k.tube([(cx + 4.5 * math.cos(a) * math.cos(t), cy + 4.5 * math.sin(a) * math.cos(t), 7.3 + 4.3 * math.sin(t)) for t in np.linspace(0, 1.45, 7)], .09, 'bronze', 5, joint=False)
        k.lathe([(4.6 * math.cos(t), 7.3 + 4.4 * math.sin(t)) for t in np.linspace(1.5, 0, 9)], 'indigo', (cx, cy, 0), 24, cap=False, kind='goods')
        k.lathe([(1.5, f), (1.5, f + .22), (1.3, f + .30)], 'charcoal', (cx, cy, 0), 20), k.drum((cx, cy), 1.45, f, f + 2.6)
        reactor(k, (cx, cy, f + .3), 2.2), [k.ring((cx, cy, f + q), 1.05, .05, 'bronze', n=22, m=6) for q in (.9, 1.6, 2.3)]
        for i in range(5):                                                  # its lines to the desks
            a = math.radians(-120 + 60 * i)
            k.tube([(cx + 1.4 * math.cos(a), cy + 1.4 * math.sin(a), f + .12), (cx + 2.6 * math.cos(a + .2), cy + 2.6 * math.sin(a + .2), f + .06), (cx + 3.5 * math.cos(a), cy + 3.5 * math.sin(a), f + .06)], .05, ('red', 'charcoal')[i % 2], 6)
        for i, a in enumerate((-75, -15, 45, 105)):
            q = math.radians(a)
            with k.push((cx + 3.75 * math.cos(q), cy + 3.75 * math.sin(q), f), a - 90):
                k.box((0, 0, .42), (1.7, .7, .84), 'green', solid=True), k.box((0, .02, .87), (1.8, .8, .06), 'steel'), k.box((0, .24, 1.35), (1.6, .22, .9), 'charcoal'), k.block((0, .24, 1.35), (1.6, .24, .9))
                for j in range(3):
                    gauge(k, (-.5 + .5 * j, .12, 1.52), .16)
                for j in range(6):
                    k.ball((-.62 + .25 * j, .10, 1.16), .035, ('red', 'ochre', 'teal')[j % 3], 6, 4, kind='lamp' if j % 2 else None)
                k.tube([(-.4, -.15, .90), (-.4, -.15, 1.05), (-.35, -.2, 1.12)], .02, 'bronze', 5), ledger(k, (.35, -.12, .90), 180)
                if i in (0, 2):
                    k.post('work', (0, -.95, 0), 180, 'worker', '', 'lab%d' % i, False)
        for x, y, z, r, c in ((xm - 1, -3.6, 5.6, 11, 300), (xm - 1, 4.2, 6.2, 11, 300), (xm + 8, 1.0, 5.4, 9, 200), (xm - 9.6, 1.0, 5.4, 9, 200), (cx, cy, 4.2, 7, 190), (xm + 7, y0 + 1.5, 3.4, 6, 70), (xm - 9, 8.6, 3.8, 6, 90)):
            k.light((x, y, z), r, c)
    x = xm - 1.0
    k.way((x, -17), (x, -12.0), (x, -6.0), (x, -1.4)), k.way((x, -1.4), (xm + 3.6, -4.2), (xm + 7.8, -4.4), wide=.35)


# ================================================================== high houses
def storeys(k, w, d, z, n, dz, r, paint='wall', trim='trim', step=2.75, styles=(3, 4, 0), balc=.3, c=(0, 0), back=True):
    """n floors of a block with rounded corners: windows all round, balconies where somebody wanted one"""
    for f in range(n):
        q = z + f * dz
        k.rbox(c, (w, d), r, q, q + dz, paint, solid=True), k.rbox(c, (w + .4, d + .4), r + .2, q + dz - .2, q + dz + .08, trim)
        with k.push((c[0], c[1], q)):
            def front(k, L, i):
                m = max(1, int((L - 2 * r + .9) / step))
                for j in range(m):
                    x = (j - (m - 1) / 2) * step
                    u = k.r.random()
                    if u < balc and dz > 2.9:
                        k.window(x, 1.35, 1.2, 2.1, 0), k.balcony(x, .12, 2.3, 1.1, (f + i) % 2)
                    elif u < .90:
                        k.window(x, 1.55, 1.15, 1.55, styles[(f + i) % len(styles)])
                    else:
                        k.vent(x, 1.5)
            with k.push((0, -d / 2, 0)):
                front(k, w, 0)
            sides(k, w, d, front, back)


def flying_line(k, a, b, n=5, sag=.7):
    """washing or pennants between two points"""
    a, b = V(*a), V(*b)
    P = [a + (b - a) * t - V(0, 0, sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)]
    k.tube([tuple(p) for p in P], .018, 'charcoal', 4, joint=False)
    d = (b - a) / np.linalg.norm(b - a)
    for i in range(n):
        t = (i + .8) / (n + .6)
        p = a + (b - a) * t - V(0, 0, sag * 4 * t * (1 - t))
        w, h = .32, k.r.uniform(.5, .9)
        k.sheet([tuple(p - d * w), tuple(p + d * w)], [tuple(p - d * w * .9 - V(0, 0, h)), tuple(p + d * w * .9 - V(0, 0, h))], pick(k, CLOTH), 3, .02, 'goods', .03)


@house(24, 21, 'high', n=3)
def stack(k, v):
    """homes piled up over a street arcade, every pile set back or aside from the one below, gardens on what is left over"""
    foot(k, 23.4, 20.4, 2.0)
    P = (((21, 17, 3), (17, 14, 4), (12, 11, 3)), ((21, 17, 4), (14, 15, 3), (14, 10, 3)), ((21, 16, 2), (18, 13, 3), (13, 12, 5)))[v]
    O = (((0, .8), (-1.6, 1.8), (1.2, 2.6)), ((0, .8), (2.4, 1.6), (.2, 3.2)), ((0, .6), (1.0, 1.6), (-2.0, 1.6)))[v]
    k.rbox((0, .8), (21, 16.6), 1.6, .5, 4.4, 'wall3', solid=True), k.rbox((0, .4), (21.8, 18.2), 1.8, 4.2, 4.75, 'trim')
    with k.push((0, -7.5, .55)):
        for x in (-7.6, 7.6):
            k.window(x, 1.75, 3.4, 2.1, 0), k.awning(x, 3.35, 4.2, 1.7)
        k.door(0, 2.0, 2.7, 1, ('red', 'teal', 'green')[v]), k.board((-7.6, -.12, 3.75), 3.8, .55, (0, v, 4, 1)), k.board((7.6, -.12, 3.75), 3.8, .55, (4, v, 4, 1)), k.window(-3.2, 1.8, 1.1, 1.6, 4), k.window(3.2, 1.8, 1.1, 1.6, 4), k.blade(10.6, 2.0, .9, 2.3, (v, 3, 1, 2))
    for s in (-1, 1):
        for x in (3.4, 9.6):
            k.lathe([(.42, .5), (.3, .9), (.27, 3.4), (.46, 4.2)], 'trim', (s * x, -8.35, 0), 9), k.drum((s * x, -8.35), .34, .5, 4.2, 6)
    z, dz = 4.75, 3.15
    for i, ((w, d, n), c) in enumerate(zip(P, O)):
        storeys(k, w, d, z, n, dz, 1.8 - .3 * i, ('wall', 'wall2', 'wall')[i], 'trim', 2.7, ((3, 4, 0), (2, 1, 3), (0, 3, 1))[(v + i) % 3], .34, c)
        z += n * dz
        if i < 2:                                                           # the garden on its roof
            (w2, d2, _), c2 = P[i + 1], O[i + 1]
            x0, x1, y0, y1 = c[0] - w / 2 + .5, c[0] + w / 2 - .5, c[1] - d / 2 + .5, c[1] + d / 2 - .5
            k.rail([(x0, y1, z), (x0, y0, z), (x1, y0, z), (x1, y1, z)], .95, False, 1.9, solid=False)
            for x, y in ((x0 + .8, y0 + .8), (x1 - .8, y0 + .8), ((x0 + x1) / 2, y0 + .6)):
                if abs(x - c2[0]) > w2 / 2 + .6 or abs(y - c2[1]) > d2 / 2 + .5:
                    k.lathe([(.5, 0), (.66, .55), (.58, .6)], 'clay', (x, y, z), 10), [k.ball((x + .25 * math.cos(a), y + .25 * math.sin(a), z + .95 + .15 * (j % 2)), .42, 'leaf' if j % 2 else 'leaf2', 7, 5) for j, a in enumerate((0, 2, 4))]
            side = x1 if x1 - (c2[0] + w2 / 2) > (c2[0] - w2 / 2) - x0 else x0
            if abs(side - c2[0]) - w2 / 2 > 1.6:
                q = 1 if side == x1 else -1
                k.sheet([(c2[0] + q * w2 / 2, y0 + 3.0, z + 2.6), (c2[0] + q * w2 / 2, y1 - 2.0, z + 2.6)], [(side, y0 + 3.0, z + 2.1), (side, y1 - 2.0, z + 2.1)], ('ochre', 'red', 'teal')[(v + i) % 3], 5, .25), [k.cyl((side, y, z), (side, y, z + 2.15), .05, 'wood', n=6) for y in (y0 + 3.0, y1 - 2.0)]
            flying_line(k, (x0, y0 + .2, z + 1.6), (x1, y0 + .2, z + 1.6), 6)
    (w, d, n), c = P[2], O[2]
    k.rail([(c[0] + a * (w / 2 - .4), c[1] + b * (d / 2 - .4), z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .95, True, 1.9, solid=False)
    if v == 0:                                                              # a dovecote with a cap
        k.lathe_house([(2.3, z), (2.1, z + 3.4), (2.7, z + 3.8), (2.7, z + 4.2)], 'ivory', (c[0] + 2, c[1], 0), 16), k.dome((c[0] + 2, c[1], z + 4.2), 2.5, 2.6, 'red', 8)
    elif v == 1:
        k.tank((c[0] + 3, c[1], z), 1.9, 3.2, 'teal', 3.0, 'ivory'), k.vault(c[0] - 6, c[0] - 1, c[1] - 3.4, c[1] + 3.4, z, 2.6, 'green', solid=True)
    else:
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            k.cyl((c[0] + a * 2.2, c[1] + b * 2.2, z), (c[0] + a * 1.6, c[1] + b * 1.6, z + 5), .13, 'ochre', n=6)
        k.lathe([(2.6, z + 5), (2.7, z + 5.3), (.5, z + 6.6), (.1, z + 8.2)], 'red', (*c, 0), 16), k.lathe([(.7, z + 3.6), (.8, z + 4.4), (.3, z + 5.0)], 'bronze', (*c, 0), 14)
    roof_kit(k, c[0] - w / 2 + 1.4, c[0] + w / 2 - 1.4, c[1] - d / 2 + 1.4, c[1] + d / 2 - 1.4, z, 3)
    k.pipe([(-10.7, 3, 0), (-10.7, 3, 4.75 + P[0][2] * dz - .5)], .17), k.pipe([(10.72, 5.6, .4), (10.72, 5.6, 4.75 + P[0][2] * dz - .6)], .12, 'green')


@house(19, 19, 'high', 'spire', n=2)
def spire(k, v):
    """a slim tower that can be seen from every gate: flats below, a lantern room or a wind wheel on top"""
    foot(k, 18.4, 18.4, 5.5)
    if v == 0:
        P = [(7.4, .4), (6.4, 3), (6.0, 5.4), (6.6, 6.0), (6.6, 6.9), (5.5, 7.5), (5.0, 20), (4.6, 30), (6.2, 32.0), (6.6, 33.2), (6.6, 34.0), (4.4, 34.6), (4.2, 38.0), (5.0, 38.6), (5.0, 39.4)]
        k.lathe_house(P, 'wall'), k.dome((0, 0, 39.4), 4.6, 4.4, 'teal', 10)
        for z, r, p in ((6.5, 6.62, 'red'), (20, 5.08, 'teal'), (33.6, 6.62, 'red')):
            k.ring((0, 0, z), r, .22, p, n=24)
        for z, r, n, a in ((4.2, 6.2, 9, 20), (10, 5.42, 8, 0), (13.2, 5.3, 8, 22), (16.4, 5.16, 8, 0), (22.8, 4.9, 7, 0), (26, 4.8, 7, 25), (29, 4.66, 7, 0)):
            k.around((0, 0, 0), r, z, n, lambda i: k.window(0, 0, 1.05, 1.6, (3, 4, 1)[int(z) % 3]), a0=a, skip=(int(z) % n,))
        k.around((0, 0, 0), 4.35, 36.3, 10, lambda i: (k.box((0, -.05, 0), (1.9, .1, 2.5), 'lamp', 'lamp'), k.box((0, -.10, 0), (.1, .14, 2.6), 'bronze')))
        k.rail([(6.3 * math.cos(a), 6.3 * math.sin(a), 34.0) for a in np.linspace(0, TAU, 17)[:-1]], 1.0, True, 2.6, solid=False)
        for a in (40, 160, 280):                                             # balconies like shells
            with k.push((0, 0, 0), a):
                with k.push((0, -5.15, 17.4 + a / 60)):
                    k.lathe([(.3, -1.5), (1.2, -.5), (1.5, 0), (1.5, .95), (1.38, .95), (1.38, .05)], 'ivory', (0, 0, 0), 14), k.window(0, 1.3, 1.0, 1.9, 0)
        for a in (95, 215):
            q = math.radians(a)
            c, s = math.cos(q), math.sin(q)
            k.pipe([(c * 7.7, s * 7.7, 0), (c * 6.3, s * 6.3, 5), (c * 6.9, s * 6.9, 6.4), (c * 5.7, s * 5.7, 8), (c * 5.2, s * 5.2, 19)], .15, 'bronze')
        k.mast((0, 0, 43.6), 6)
    else:
        for i, (z0, z1, w) in enumerate(((.5, 9.0, 12.4), (9.0, 21.0, 10.4), (21.0, 31.0, 8.6))):
            Q = [(w / 2 * math.cos(TAU * (j + .5) / 8) / math.cos(PI / 8), w / 2 * math.sin(TAU * (j + .5) / 8) / math.cos(PI / 8)) for j in range(8)]
            k.prism(Q, z0, z1, ('wall3', 'wall', 'wall2')[i], .12), k.prism([(x * 1.05, y * 1.05) for x, y in Q], z1 - .3, z1 + .25, 'trim', .06)
            for j in range(8):
                with k.push((0, 0, 0), 45 * j):
                    with k.push((0, -w / 2, 0)):
                        for z in np.arange(z0 + (5.0 if i == 0 else 2.0), z1 - 1.2, 3.1):
                            u = k.r.random()
                            if u < .8:
                                k.window(0, z, 1.2, 1.6, (0, 3, 2)[i])
                            if u < .18 and i:
                                k.balcony(0, z - 1.4, 2.6, 1.1, 1)
        for a in range(8):                                                   # buttresses
            q = TAU * (a + .5) / 8
            k.hull_free([(math.cos(q) * r - math.sin(q) * t, math.sin(q) * r + math.cos(q) * t, z) for t in (-.32, .32) for r, z in ((5.6, .4), (7.9, .4), (5.6, 9.6), (6.7, 6.0))], 'wall3'), k.block((math.cos(q) * 7.0, math.sin(q) * 7.0, 2.5), (1.2, 1.2, 5))
        z = 31.25
        k.rail([(4.1 * math.cos(TAU * (j + .5) / 8), 4.1 * math.sin(TAU * (j + .5) / 8), z) for j in range(8)], 1.0, True, 1.8, solid=False)
        k.lathe_house([(2.6, z), (2.2, z + 6), (2.5, z + 6.5)], 'ivory', (0, 0, 0), 16), k.dome((0, 0, z + 6.5), 2.4, 2.0, 'red', 8), k.around((0, 0, 0), 2.45, z + 2.0, 4, lambda i: k.window(0, 0, .8, 1.5, 2))
        with k.push((0, -2.7, z + 6.2)):                                     # a wind wheel that feeds the lifts
            k.cyl((0, .4, 0), (0, -1.0, 0), .28, 'charcoal', n=10), k.lathe([(.5, 0), (.4, .4), (.05, .7)], 'red', (0, -.9, 0), 12, (0, -1, 0))
            for i in range(10):
                a = TAU * i / 10
                k.hull_free([(math.cos(a) * r - math.sin(a) * t, -.95 + e, math.sin(a) * r + math.cos(a) * t) for r, t, e in ((.6, -.12, 0), (.6, .12, .1), (4.1, -.45, -.05), (4.1, .45, .3), (.6, -.12, .05), (4.1, -.45, 0), (4.1, .45, .35))], 'ivory' if i % 2 else 'teal', 'paint')
            k.ring((0, -.85, 0), 2.6, .05, 'bronze', (0, 1, 0), 30, 5)
    with k.push((0, -(7.35 if v == 0 else 6.2), .45)):
        k.door(0, 1.8, 2.7, 1, ('red', 'teal')[v]), k.pod((-1.7, -.5, 2.7), .2), k.pod((1.7, -.5, 2.7), .2)


@house(31, 16, 'high')
def twins(k, v):
    """two towers of flats that have grown together: bridges between them on two floors"""
    foot(k, 30.4, 15.4, 2.2)
    for s, n, d in ((-1, 10, 12), (1, 7, 12.6)):
        c = (s * 9.2, .6)
        k.rbox(c, (11, d + .8), 1.6, .5, 4.5, 'wall3', solid=True), k.rbox(c, (11.6, d + 1.4), 1.8, 4.3, 4.8, 'trim')
        with k.push((c[0], c[1] - (d + .8) / 2, .55)):
            k.door(-s * 2.8, 1.5, 2.5, 1, 'teal' if s < 0 else 'red'), k.window(s * 1.3, 1.8, 3.2, 2.0, 0), k.awning(s * 1.3, 3.25, 4.0, 1.5)
        storeys(k, 10.2, d, 4.8, n, 3.05, 1.6, 'wall' if s < 0 else 'wall2', 'trim', 2.6, (3, 0, 4) if s < 0 else (2, 3, 1), .30, c)
        z = 4.8 + 3.05 * n
        k.rail([(c[0] + a * 4.7, c[1] + b * (d / 2 - .4), z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .95, True, 1.9, solid=False), roof_kit(k, c[0] - 3.6, c[0] + 3.6, c[1] - 4, c[1] + 4, z, 4)
    for z, p in ((13.95, 'red'), (23.1, 'teal')):                             # the bridges
        k.box((0, .6, z), (8.4, 3.2, .4), 'trim', solid=True), k.vault(-4.15, 4.15, -.9, 2.1, z + .2, .01, p, solid=False) if False else None
        k.box((0, .6, z + 1.55), (8.4, 2.6, 2.7), 'wall3', solid=True), k.hull_free([(x, .6 + b, z + h) for x in (-4.2, 4.2) for b, h in ((-1.6, 2.9), (1.6, 2.9), (0, 3.9))], p, 'metal')
        for yaw, y in ((0, -.72), (180, 1.92)):
            with k.push((0, y, z), yaw):
                for x in (-2.4, 0, 2.4):
                    k.window(x, 1.6, 1.5, 1.5, 0)
        for s in (-1, 1):
            k.hull_free([(s * 4.1, .6 + t, z - .2) for t in (-.3, .3)] + [(s * 2.0, .6 + t, z - .2) for t in (-.3, .3)] + [(s * 4.1, .6 + t, z - 2.2) for t in (-.3, .3)], 'bronze')
    flying_line(k, (-4.1, -3.2, 9.5), (4.6, -3.2, 10.2), 7), flying_line(k, (-4.1, -4.0, 18.6), (4.6, -4.2, 18.0), 7), flying_line(k, (-4.1, 4.2, 11.8), (4.6, 4.2, 12.6), 6)
    with k.push((0, .6, .55)):                                                # the passage below
        pew(k, (-1.4, 4.4, 0), 0, 2.4, 'teal', True), crates(k, (2.2, 4.6, 0), 4)


# ================================================================== up above the street
def tearoom(k, o, yaw=0.):
    """a kiosk where tea is sold; its counter looks to -y"""
    with k.push(o, yaw):
        k.box((0, .9, .5), (3.6, 2.2, 1.0), 'red', solid=True), k.box((0, .9, 1.04), (4.0, 2.6, .09), 'trim'), k.box((0, .9, .55), (3.64, 1.6, .5), 'cream', 'goods')
        for sx in (-1, 1):
            for sy in (0, 1.8):
                k.cyl((sx * 1.7, sy, 1.0), (sx * 1.7, sy, 2.7), .06, 'wood', n=6)
        k.lathe([(3.0, 2.6), (3.0, 2.7), (1.2, 3.35), (.25, 3.7), (.1, 4.1)], 'teal', (0, .9, 0), 8), k.block((0, .9, 1.9), (3.6, 1.9, 1.8))
        rooms.urn(k, (.9, .5, 1.08), .7) if hasattr(rooms, 'urn') else k.lathe([(.2, 0), (.26, .25), (.24, .55), (.06, .7), (.03, .8)], 'bronze', (.9, .5, 1.08), 12)
        for i in range(5):
            k.lathe([(.035, 0), (.05, .08), (.042, .08), (.002, .03)], ('cream', 'teal')[i % 2], (-1.2 + .3 * i, .05, 1.09), 8)
        teapot(k, (.35, .2, 1.09), .12, 'red'), k.pod((0, .2, 2.5), .16), k.board((0, -.42, 2.35), 2.6, .5, (0, 1, 4, 1))


@house(26, 24, 'lookout')
def lookout(k, v):
    """a public garden on three levels: tables, benches and a tea room high above the roofs of the quarter, with stairs all the way up"""
    foot(k, 25.4, 23.4, 3.0, .3)
    A, B = 4.2, 8.4
    k.zones = ((-.2, 2.6), (A - .3, A + 2.2), (B - .3, B + 2.2))
    # the body: a drum at the back that carries the top, a wide terrace before it
    k.rbox((0, 2.2), (22, 14.6), 2.6, .3, A - .1, 'wall', solid=True), k.rbox((0, 2.2), (22.6, 15.2), 2.8, A - .38, A, 'trim', solid=True)
    k.rbox((2.4, 4.4), (15, 9.6), 2.4, A, B - .1, 'wall2', solid=True), k.rbox((2.4, 4.4), (15.7, 10.3), 2.6, B - .38, B, 'trim', solid=True)
    with k.push((0, -5.1, .3)):
        for x in (-6.6, -2.2, 2.2, 6.6):
            k.window(x, 1.75, 2.6, 2.2, 0) if x > -3 else k.door(x, 1.9, 2.7, 1, 'teal')
        k.board((2.2, -.12, 3.35), 5.2, .65, (0, 2, 4, 1))
    sides(k, 22, 14.6, lambda k, L, i: None, False)
    for yaw, off in ((90, 11), (-90, 11)):
        with k.push((0, 2.2, .3), yaw):
            with k.push((0, -off, 0)):
                bay(k, (-3.2, 0, 3.2), (1.8,), 1.2, 1.6)
    with k.push((2.4, -.4, A)):
        for x in (-5.2, -2.6, 2.6, 5.2):
            k.window(x, 1.7, 1.5, 1.9, 1)
        k.door(0, 1.6, 2.5, 0, 'red')
    with k.push((0, 9.5, 0), 180):
        for x in (-8, -4, 0, 4, 8):
            k.window(x, 2.0, 1.2, 1.6, 0)
        for x in (-7, -2.4, 2):
            k.window(x, A + 1.8, 1.2, 1.6, 3)
    # stairs: along the front up to the terrace, then up the left flank
    k.stairs((-11.0, -6.6, .3), -90, 2.6, A - .3, 7.2), k.box((-2.45, -6.55, (A + .3) / 2 + .0), (2.7, 2.9, A - .3), 'wall3', solid=True)
    k.rail([(-10.8, -7.85, .55), (-3.8, -7.85, A), (-1.2, -7.85, A), (-1.2, -5.25, A), (10.9, -5.25, A), (10.9, 9.3, A)], 1.0, False, 1.7)
    k.rail([(-3.8, -5.3, A), (-10.6, -5.25, A)], 1.0, False, 1.7), k.rail([(-10.8, -5.0, A), (-10.8, 9.3, A)], 1.0, False, 1.7), k.rail([(-10.8, 9.3, A), (-5.4, 9.3, A)], 1.0, False, 1.7)
    k.stairs((-6.6, 0.2, A), 0, 2.2, B - A, 7.0), k.box((-6.6, 8.2, (A + B) / 2), (2.2, 2.05, B - A), 'wall3', solid=True)
    k.rail([(-7.65, .4, A + .3), (-7.65, 7.2, B), (-7.65, 9.15, B), (9.9, 9.15, B), (9.9, -.4, B), (-4.9, -.4, B), (-4.9, 7.0, B)], 1.0, False, 1.7), k.floor(-10.8, 10.9, -5.1, 9.3, A), k.floor(-5.2, 9.9, -.5, 9.2, B)
    k.floor(-7.7, -5.4, 7.2, 9.2, B)
    # on the terrace
    tearoom(k, (-8.7, 6.3, A), 0) if False else None
    for i, (x, y) in enumerate(((-.2, -3.0), (4.0, -3.1), (8.4, -2.6))):
        longtable(k, (x, y, A), 0, 1.5, .9, 'wood2', .76), chair(k, (x - 1.15, y, A), -90 + 180, 'red'), chair(k, (x + 1.15, y, A), -90, 'teal')
        k.cyl((x, y, A), (x, y, A + 2.6), .04, 'wood', n=6), k.lathe([(1.7, A + 2.25), (1.72, A + 2.3), (.1, A + 2.95), (.03, A + 3.15)], ('ochre', 'red', 'teal')[i], (x, y, 0), 10, kind='cloth')
    for x, y in ((-9.9, -4.2), (10.0, 1.2), (-9.9, 8.4)):
        k.lathe([(.55, 0), (.75, .6), (.66, .66)], 'clay', (x, y, A), 12), k.drum((x, y), .7, A, A + .66), [k.ball((x + .3 * math.cos(a), y + .3 * math.sin(a), A + 1.05 + .2 * (j % 2)), .5, 'leaf' if j % 2 else 'leaf2', 8, 6) for j, a in enumerate((0, 1.6, 3.1, 4.7))]
    with k.push((-9.3, 2.4, A), 90 + 180):
        pew(k, (0, 0, 0), 180, 2.4, 'teal', True)
    # and on the top
    tearoom(k, (6.4, 6.2, B), 0), k.post('sell', (6.4, 7.0, B), 0, 'merchant', 'food', 'tea')
    for i, x in enumerate((5.2, 6.4, 7.6)):
        stool(k, (x, 5.0, B), 'red', .52), k.seat((x, 5.0, B), 180, .54, True)
    for x, a in ((-2.6, 0), (1.6, 0)):
        pew(k, (x, 1.0, B), a, 2.4, 'teal', True)
    pew(k, (8.6, 2.2, B), 90, 2.4, 'teal', True)
    k.lathe([(.7, 0), (.6, .25), (.2, .35), (.14, 1.05), (.32, 1.15)], 'trim', (-.6, 6.4, B), 14), k.cyl((-.6, 6.6, B + 1.35), (-.6, 5.5, B + 1.55), .12, 'bronze', .16, 12), k.ring((-.6, 6.2, B + 1.38), .17, .03, 'red', (0, -1, .15), 12, 5), k.drum((-.6, 6.4), .5, B, B + 1.5)     # a telescope
    k.post('look', (2.6, -.0, B), 0, '', '', None, False) if False else None
    palm(k, (-3.4, 4.8, B), 3.4, .3, 9), k.lathe([(.7, 0), (.95, .7), (.8, .75)], 'clay2', (-3.4, 4.8, B), 14), k.drum((-3.4, 4.8), .85, B, B + .75)
    for x, y, z in ((9.6, -.1, B), (-4.7, -.1, B), (9.6, 8.9, B), (10.6, -4.9, A), (-10.5, -4.9, A)):
        k.cyl((x, y, z), (x, y, z + 2.6), .05, 'charcoal', n=6), k.pod((x, y, z + 2.65), .2)
    flying_line(k, (9.6, -.1, B + 2.5), (-4.7, -.1, B + 2.5), 12, .5), k.light((6.4, 5.4, B + 2.3), 6, 60), k.light((2, -3, A + 3), 8, 60)


@house(48, 8, 'walk')
def highwalk(k, v):
    """a walk above the street: stairs at both ends, a round place in the middle with a roof, benches and a view; one passes below it"""
    D, W, L = 5.6, 3.0, 23.6                                                    # height of the deck, its width, half the length with the stairs
    X = L - 9.0
    k.zones = ((-.2, 2.6), (D - .3, D + 2.2))
    k.box((0, 0, D - .2), (2 * X, W, .4), 'trim', solid=True)
    boards(k, -X, X, -W / 2 + .15, W / 2 - .15, D)
    k.lathe([(3.2, D - .8), (4.2, D - .4), (4.3, D - .02), (4.1, D)], 'trim', (0, 0, 0), 20), k.drum((0, 0), 4.2, D - .4, D, 16), k.lathe([(4.0, D + .02), (.01, D + .02)], 'wood2', (0, 0, 0), 20, cap=False)
    for x in (-X + .6, -7.6, 7.6, X - .6):
        for s in (-1, 1):
            k.hull_free([(x + a * .32, s * (.95 + b), z) for a in (-1, 1) for b, z in ((-.25, 0), (.45, 0), (-.25, D - 1.2), (.2, D - 1.2))], 'wall3'), k.block((x, s * 1.05, D / 2), (.66, .7, D - .4))
        k.vault(x - .34, x + .34, -1.3, 1.3, D - 1.3, .9, 'wall3', solid=False) if False else k.box((x, 0, D - .85), (.72, W + .1, .9), 'wall3')
    k.lathe([(1.0, 0), (.8, .5), (.55, 1.2), (.5, 3.4), (1.6, D - .9), (2.4, D - .5)], 'wall', (0, 0, 0), 16), k.drum((0, 0), .75, 0, D - .5)
    for s in (-1, 1):
        k.stairs((s * L, 0, 0), 90 * s, W, D, 9.0)
        a = math.acos(min(1, (W / 2) / 4.1))
        for q in (-1, 1):
            k.rail([(s * (L - .2), q * (W / 2 - .1), .3), (s * X, q * (W / 2 - .1), D), (s * 3.9, q * (W / 2 - .1), D)], 1.0, False, 2.0)
    for s in (-1, 1):
        k.rail([(3.95 * math.cos(t), s * 3.95 * math.sin(t), D) for t in np.linspace(.38, PI - .38, 9)], 1.0, False, 1.4)
        with k.push((0, s * 2.75, D), 0 if s > 0 else 180):
            pew(k, (0, 0, 0), 0, 2.2, 'teal', True)
    for i in range(6):
        a = TAU * (i + .5) / 6
        k.cyl((3.6 * math.cos(a), 3.6 * math.sin(a), D), (3.1 * math.cos(a), 3.1 * math.sin(a), D + 3.1), .07, 'bronze', n=6)
    k.lathe([(4.4, D + 2.9), (4.45, D + 3.05), (2.0, D + 4.0), (.3, D + 4.9), (.08, D + 6.4)], 'red', (0, 0, 0), 12, kind='metal'), k.lathe([(4.2, D + 2.95), (.3, D + 4.3)], 'cream', (0, 0, 0), 12, cap=False), k.pod((0, 0, D + 2.9), .24), k.light((0, 0, D + 2.6), 7, 70)
    for x in (-11.4, 11.4):
        for s in (-1, 1):
            k.cyl((x, s * 1.42, D), (x, s * 1.42, D + 2.6), .05, 'charcoal', n=6), k.pod((x, s * 1.42, D + 2.65), .18)
        k.box((x - 1.9 * (1 if x > 0 else -1), 1.15, D + .3), (1.6, .5, .6), 'clay', solid=True), [k.ball((x - 1.9 * (1 if x > 0 else -1) + .4 * (j - 1), 1.15, D + .75), .33, 'leaf' if j % 2 else 'leaf2', 7, 5) for j in range(3)]
    k.floor(-X, X, -W / 2, W / 2, D), k.floor(-4, 4, -4, 4, D)
