"""inside_things.py : what stands in the rooms of the airship. Every thing keeps to the length, width and height the plan gives it, since the crew walks round exactly that.
Frame of a thing: its middle on the floor, x along its length, y across it, z up. For what one works at, somebody stands at -x and looks along +x."""
import math
import numpy as np
from citykit import TAU, PI, V, rot
import cityrooms as R
from cloths import arms
from inside_shell import plating, lines, flat, sweep, quads, BONE, BRASS, SOOT, WARM, REDS

THINGS = {}
STEEL, IRON, OLIVE, TIN, GLASSY = '#7F8E92', '#55524F', '#6F7A55', '#B9B7AC', '#8FC3C4'


def thing(*names, solid=True):
    def f(fn):
        for n in names:
            THINGS[n] = (fn, solid)
        return fn
    return f


def put(k, kind, l, w, h, seed):
    """draws one thing in the frame in hand, with one block for what stands in the way"""
    fn, solid = THINGS[kind]
    k.r = np.random.default_rng(seed)
    k.quiet += 1
    fn(k, l, w, h)
    k.quiet -= 1
    if solid and h > .2:
        k.block((0, 0, h / 2), (l, w, h))


def legs(k, l, w, h, paint=IRON, t=.06, inset=.08):
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * (l / 2 - inset), sy * (w / 2 - inset), h / 2), (t, t, h), paint)


def dials(k, x, y0, y1, z, r, n, face=(-1, 0, 0), paint='bronze'):
    for y in np.linspace(y0, y1, n) if n > 1 else [(y0 + y1) / 2]:
        R.gauge(k, (x, float(y), z), r, face, paint)


def lamps(k, x, ys, z, r=.03, tones=(WARM, '#D9573A', '#7FBF7A')):
    for i, y in enumerate(ys):
        k.lathe([(r, 0), (r, .02), (.4 * r, .035)], tones[int(k.r.integers(len(tones)))], (x, float(y), z), 8, (-1, 0, 0), 'lamp')


def body(k, c, s, r, z0, z1, paint, bevel=.06):
    k.rbox(c, s, r, z0, z1, paint, bevel, solid=False)


# ---------------------------------------------------------------------------------------------- the hold
@thing('tank_cradle')
def tank_cradle(k, l, w, h):
    """a hover tank of the Empire on its cradle"""
    for x in (-l * .3, l * .3):
        k.box((x, 0, .28), (.7, w * .9, .56), IRON, 'metal')
        for s in (-1, 1):
            sweep(k, [(x, s * w * .42, .5), (x, s * w * .47, 1.0), (x, s * w * .44, 1.5)], [.2, .16, .10], BONE, n=8)
            k.cyl((x - .5, s * w * .40, .30), (x + .5, s * w * .40, .30), .16, 'bronze', n=10)
    # hull: a swollen beetle
    T = np.linspace(0, 1, 13)
    C = ['#6B7F5C', '#5F7352', '#75885F', '#66795A']
    L, W, z = l * .92, w * .82, 1.35

    def at(u, q):
        t, a = u, q * TAU
        x = (t - .5) * L
        s = np.power(np.clip(1 - np.abs(2 * t - 1) ** 3.2, 0, 1), .5)
        y = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7 * W / 2 * (s * .85 + .15 * (s > 0))
        zz = np.sin(a)
        zz = z + np.where(zz > 0, zz * 1.0, zz * .62) * (s * .9 + .1)
        P = np.stack([x, y, zz], 1)
        N = np.stack([(2 * t - 1) ** 5 * 1.5, np.cos(a) / W * 3, np.sin(a)], 1)
        return P, N / np.linalg.norm(N, axis=1)[:, None]
    plating(k, at, np.linspace(.004, .996, 15), np.linspace(0, 1, 19), C, 21, gap=.03, rise=(0, .03, .06, .10), snakes=.5)
    for s in (-1, 1):
        k.lathe([(.9, 0), (1.0, .12), (.85, .3), (.5, .34)], '#4C5A58', (-L * .25, s * W * .40, .78), 18, (0, s * .25, -1))
        k.lathe([(.8, 0), (.9, .12), (.75, .3), (.45, .34)], '#4C5A58', (L * .27, s * W * .36, .78), 18, (0, s * .25, -1))
        k.box((0, s * W * .47, 1.45), (L * .55, .10, .42), REDS)
    # turret and gun
    k.lathe([(1.45, 0), (1.5, .25), (1.2, .72), (.7, .95), (.02, 1.0)], '#5F7352', (-.4, 0, 2.2), 22)
    k.lathe([(.42, 0), (.42, .12), (.30, .22), (.02, .24)], '#6B7F5C', (-.9, .35, 3.1), 14)
    k.cyl((.7, 0, 2.62), (l * .46, 0, 2.80), .17, STEEL, r1=.13, n=12)
    k.cyl((l * .43, 0, 2.785), (l * .49, 0, 2.81), .21, '#4C5A58', n=12)
    k.lathe([(.34, 0), (.36, .2), (.22, .4)], '#4C5A58', (.6, 0, 2.61), 14, (1, 0, .05))
    k.cyl((L * .5 - .30, -.72, 1.5), (L * .5 - .30, .72, 1.5), .07, '#4C5A58', n=8)      # the bar that carries both lamps
    for y in (-.5, .5):
        k.lathe([(.10, 0), (.12, .50), (.17, .72), (.17, .78)], '#4C5A58', (L * .5 - .78, y * 1.4, 1.5), 12, (1, 0, 0), 'metal')
        k.lathe([(.16, 0), (.16, .06), (.05, .1)], WARM, (L * .5, y * 1.4, 1.5), 12, (1, 0, 0), 'lamp')
    R.ladder(k, (-l * .5 + .05, w * .3, 0), 1.7, 90, 14)


@thing('column')
def column(k, l, w, h):
    r = min(l, w) / 2
    t = np.linspace(0, 1, 14)
    P = [(0, 0, h * q) for q in t]
    sweep(k, P, r * (.62 + .38 * np.abs(2 * t - 1) ** 2.4), BONE, up=(1, 0, 0), n=12)
    k.lathe([(r * 1.0, 0), (r * 1.0, .25), (r * .8, .42)], IRON, n=12)
    for i in range(5):
        a = TAU * i / 5
        c, s = math.cos(a), math.sin(a)
        sweep(k, [(c * r * .8, s * r * .8, .1), (c * r * .72, s * r * .72, h * .5), (c * r * 1.05, s * r * 1.05, h - .1)], [.09, .06, .10], '#7E8C80', n=6)
    for z in (1.7, 1.95):
        k.lathe([(r * .92, 0), (r * .92, .16)], REDS if z < 1.8 else '#D9A93A', (0, 0, z), 12)
    k.lathe([(.2, 0), (.22, .1), (.12, .3)], WARM, (0, -r * .75, 2.6), 10, (0, -1, 0), 'lamp')


def shade(c, f):
    return '#%02X%02X%02X' % tuple(min(255, max(0, int(int(c[i:i + 2], 16) * f))) for i in (1, 3, 5))


@thing('crate', 'crate_big')
def crate(k, l, w, h):
    big = h > 2.4
    T = (['#8C7A58', '#7E6D4E', '#97855F'], ['#6F7A55', '#66714E', '#7A855E'], ['#6B8590', '#60798A', '#77909A'])[int(k.r.integers(3))]
    n = 1
    if big:                                                                   # a stack
        n = 2 if h < 4 else 3
    z = 0
    for i in range(n):
        q = h / n
        d = .0 if i == 0 else float(k.r.uniform(-.06, .06))
        a, b = l - .1 - (.12 * i), w - .1 - (.12 * i)
        c = T[int(k.r.integers(3))]
        k.box((d, 0, z + q / 2), (a - .04, b - .04, q - .08), shade(c, .55))
        nb = max(3, int(round((q - .1) / .26)))                                # boards lying across, each a little different, with a gap between them
        for j in range(nb):
            t = shade(c, float(k.r.uniform(.86, 1.10)))
            zz = z + .05 + (q - .1) * (j + .5) / nb
            k.box((d + float(k.r.uniform(-.008, .008)), 0, zz), (a, b, (q - .1) / nb - .022), t)
        nb = max(3, int(round(b / .34)))                                       # the lid
        for j in range(nb):
            k.box((d, -b / 2 + b * (j + .5) / nb, z + q - .03), (a + .02, b / nb - .02, .05), shade(c, float(k.r.uniform(.92, 1.14))))
        for sx in (-1, 1):
            for zz in (z + .09, z + q - .09):
                k.box((d, sx * (b / 2 + .012), zz), (a + .06, .05, .12), IRON, 'metal')
                k.box((d + sx * (a / 2 + .012), 0, zz), (.05, b + .06, .12), IRON, 'metal')
            m = max(1, int(a / 1.1))
            for j in range(m + 1):
                x = d - a / 2 + a * j / m
                k.box((x, sx * (b / 2 + .015), z + q / 2), (.10, .05, q - .1), IRON, 'metal')
            m = max(1, int(b / 1.1))
            for j in range(m + 1):
                k.box((d + sx * (a / 2 + .015), -b / 2 + b * j / m, z + q / 2), (.05, .10, q - .1), IRON, 'metal')
            if k.r.random() < .6:
                y = sx * (b / 2 + .008)
                k.lathe([(min(a, q) * .24, 0), (min(a, q) * .24, .012)], REDS, (d + a * .12, y, z + q / 2), 20, (0, sx, 0))
                k.lathe([(min(a, q) * .13, 0), (min(a, q) * .13, .02)], 'cream', (d + a * .12, y, z + q / 2), 16, (0, sx, 0))
        z += q
    if h > 1.2 and not big and k.r.random() < .5:
        k.cyl((-l * .3, 0, h - .02), (l * .3, 0, h + .10), .05, 'wood2', n=6)


@thing('winch')
def winch(k, l, w, h):
    k.box((0, 0, .12), (l, w, .24), IRON, 'metal')
    k.lathe([(h * .55, 0), (h * .55, .08), (h * .30, .1), (h * .30, w * .5), (h * .55, w * .5 + .02), (h * .55, w * .5 + .1)], STEEL, (-l * .1, -w * .28, h * .62), 22, (0, 1, 0))
    for i in range(7):
        k.ring((-l * .1, -w * .16 + i * .16, h * .62), h * .33, .05, '#8E4E2C', (0, 1, 0), 18, 5)
    R.gear(k, (-l * .1, w * .38, h * .62), h * .42, .1, 'bronze', (0, 1, 0), 16)
    body(k, (l * .32, 0), (l * .3, w * .7), .1, .24, h * .95, '#7E5A58')
    k.cyl((l * .18, 0, h * .6), (-l * .1, 0, h * .6), .09, 'bronze', n=8)
    R.gauge(k, (l * .16, -w * .1, h * .75), .1, (-1, 0, 0))


@thing('console')
def console(k, l, w, h):
    """a desk of dials: one stands at -x"""
    n = 7
    P = [(-l * .42, 0), (-l * .42, h * .60), (-l * .5, h * .66), (-l * .5, h * .70), (l * .05, h * .82), (l * .18, h * 1.0), (l * .18, h * 1.42), (l * .30, h * 1.5), (l * .5, h * 1.5), (l * .5, 0)]
    m = len(P)
    Q = [(x, y, z) for y in (-w / 2, w / 2) for x, z in P]
    k.add(Q, [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [(i, m + i, m + (i + 1) % m, (i + 1) % m)[::-1] for i in range(m)], '#4F6B74', 'metal')
    for s in (-1, 1):
        k.box((0, s * (w / 2 + .02), h * .45), (l * .9, .05, h * .86), '#7E5A58')
    # its back, seen where it stands free: doors with slits, a red ring, cables that go into the floor
    n_ = max(2, int(w / 1.1))
    for i in range(n_):
        y = -w / 2 + w * (i + .5) / n_
        k.box((l * .5 + .015, y, h * .72), (.04, w / n_ - .10, h * 1.34), ('#5A7780', '#647F87')[i % 2], 'metal')
        if i % 2 == 0:
            for j in range(6):
                k.box((l * .5 + .045, y, h * (.30 + j * .09)), (.03, w / n_ - .34, .035), '#2F3A40', 'dark', R=rot(0, 25))
        else:
            k.lathe([(.20, 0), (.22, .04), (.15, .05)], REDS, (l * .5 + .03, y, h * .95), 20, (1, 0, 0)), k.lathe([(.09, .02), (.09, .06), (.02, .07)], 'cream', (l * .5 + .03, y, h * .95), 14, (1, 0, 0))
            for q in (-.12, 0, .12):
                sweep(k, [(l * .5 + .03, y + q, h * .55), (l * .5 + .12, y + q, h * .30), (l * .5 + .06, y + q * 1.6, .02)], .03, ('#8E4E2C', SOOT, '#6E7F78')[int(q * 10) % 3], n=6)
        for sz in (.12, 1.32):
            for sy in (-1, 1):
                k.lathe([(.025, 0), (.02, .02)], 'bronze', (l * .5 + .035, y + sy * (w / n_ / 2 - .12), h * sz), 6, (1, 0, 0))
    k.box((l * .40, 0, h * 1.52), (l * .24, w + .06, .05), 'bronze', 'metal')
    # the slanting plate with keys, levers and lamps
    a = math.atan2(h * .12, l * .55)
    k.push((-l * .22, 0, h * .765), 0, -math.degrees(a))
    for i in range(int(w / .12)):
        for j in range(3):
            if k.r.random() < .75:
                k.box((-.14 + j * .11, -w / 2 + .12 + i * .12, .02), (.06, .06, .05), ('cream', REDS, '#D9A93A', '#3E5478', TIN)[int(k.r.integers(5))])
    for i in range(3):
        y = (-.32 + i * .32) * w
        k.cyl((.20, y, 0), (.14, y, .2), .016, STEEL, n=6)
        k.ball((.14, y, .21), .035, (REDS, 'cream', '#D9A93A')[i], 10, 6)
    k.pop()
    # upright: dials, a round pane that glows
    x = l * .18 - .012
    k.lathe([(h * .17, 0), (h * .17, .03), (h * .145, .04)], 'bronze', (x, 0, h * 1.21), 22, (-1, 0, 0))
    k.lathe([(h * .14, 0), (h * .14, .045)], '#7FD0B8', (x, 0, h * 1.21), 22, (-1, 0, 0), 'lamp')
    for s in (-1, 1):
        dials(k, x, s * w * .17, s * w * .44, h * 1.29, h * .075, 3)
        lamps(k, x, np.linspace(s * w * .15, s * w * .45, 5), h * 1.12, .025)
    sweep(k, [(l * .4, -w * .3, h * 1.5), (l * .4, -w * .3, h * 1.7), (l * .5, -w * .3, h * 1.95), (l * .9, -w * .3, h * 2.05)], .05, 'bronze', n=8)


@thing('crane')
def crane(k, l, w, h):
    k.lathe([(1.2, 0), (1.25, .3), (.9, .5)], IRON, n=20)
    t = np.linspace(0, 1, 10)
    sweep(k, [(-.2 + .5 * math.sin(q * 1.6), 0, .4 + (h - 1.0) * q) for q in t], .42 - .16 * t, '#D9A93A', up=(0, 1, 0), n=10)
    sweep(k, [(.2, 0, h - .9), (1.4, 0, h - .25), (2.6, 0, h - .3), (3.6, 0, h - .9)], [.28, .24, .19, .12], '#D9A93A', up=(0, 1, 0), n=10)
    k.cyl((-.4, 0, h * .45), (1.3, 0, h - .45), .10, STEEL, n=8)
    k.cyl((3.55, 0, h - .95), (3.55, 0, h * .55), .03, 'charcoal', n=5)
    k.ring((3.55, 0, h * .55 - .2), .2, .05, 'rust', (0, 1, 0), 14, 6, arc=(-200, 60))
    body(k, (-.9, 0), (1.3, 1.5), .3, .5, 2.3, '#7E5A58')
    k.box((-.24, 0, 1.75), (.04, 1.0, .7), GLASSY, 'lamp')
    for z in np.arange(1.2, h - 1.5, .8):
        k.ring((.12, 0, z), .44, .05, 'charcoal', (0, 0, 1), 14, 5)


@thing('shelf')
def shelf(k, l, w, h):
    """tins, boxes, folded cloth: from both sides"""
    n = max(3, int(round(h / .55)))
    for sx in (-1, 1):
        k.box((sx * (l / 2 - .03), 0, h / 2), (.06, w, h), '#7D6A4E', 'paint')
    k.box((0, 0, h / 2), (.05, w, h), '#7D6A4E')
    P = ['#A33A2E', '#6F7A55', '#6B8590', '#C9963F', '#E9DEBE', '#8C7A58', '#B9B7AC', '#4A5378']
    for i in range(n + 1):
        z = min(h * i / n, h - .02)
        k.box((0, 0, max(z, .06)), (l - .06, w, .04), '#8C7A58')
        if i == n:
            break
        gap = h / n - .06
        for s in (-1, 1):
            x = -l / 2 + .12
            while x < l / 2 - .3:
                d = float(k.r.uniform(.16, .46))
                q = float(k.r.uniform(.45, .95)) * gap
                e = w * .42
                c = P[int(k.r.integers(len(P)))]
                x1 = min(x + d, l / 2 - .08)
                if abs((x + x1) / 2) > .05 + d / 2 or True:
                    u = k.r.random()
                    m = (x + x1) / 2
                    if u < .12:
                        pass
                    elif u < .45 and d < .34:
                        r = min(d / 2, e / 2) * .95
                        for j in range(max(1, int(q / .22))):
                            k.lathe([(r, 0), (r, min(.2, q))], c if j % 2 else TIN, (m, s * w * .24, z + .03 + j * .21), 10)
                    else:
                        k.box((m, s * w * .24, z + .03 + q / 2), (x1 - x - .03, e, q), c)
                        if k.r.random() < .5:
                            k.box((m, s * (w * .24 + e / 2 + .004), z + .03 + q * .55), ((x1 - x) * .5, .008, q * .3), 'paper')
                x = x1


def spokes(k, c, r, axis=1, paint=REDS, n=4):
    """what holds the ring of a hand wheel to its axle; axis: 0 along x, 1 along y"""
    for i in range(n // 2):
        a = PI * i / (n // 2) + .4
        d = (0, math.cos(a) * r, math.sin(a) * r) if axis == 0 else (math.cos(a) * r, 0, math.sin(a) * r)
        k.cyl(tuple(p - q for p, q in zip(c, d)), tuple(p + q for p, q in zip(c, d)), r * .07, paint, n=5)


@thing('shell_rack')
def shell_rack(k, l, w, h):
    for sx in (-1, 0, 1):
        k.box((sx * (l / 2 - .05), 0, h / 2), (.1, w, h), IRON, 'metal')
    for z in np.arange(.22, h - .3, .36):
        for x in np.arange(-l / 2 + .28, l / 2 - .2, .34):
            if abs(x) < .16:
                continue
            for s in (-1, 1):
                k.lathe([(.12, 0), (.12, w * .24), (.10, w * .34), (.02, w * .47)], ('#C9963F', '#B08A4A')[int(k.r.integers(2))], (float(x), 0, float(z)), 10, (0, s, 0), 'metal')
                k.lathe([(.125, 0), (.125, .05)], REDS, (float(x), s * w * .22, float(z)), 10, (0, s, 0))
        k.box((0, 0, z - .16), (l, w * .9, .05), STEEL, 'metal')


@thing('meat_rack')
def meat_rack(k, l, w, h):
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl((sx * (l / 2 - .05), sy * (w / 2 - .05), 0), (sx * (l / 2 - .05), sy * (w / 2 - .05), h), .04, STEEL, n=8)
    for sy in (-1, 1):
        k.cyl((-l / 2, sy * w * .25, h - .05), (l / 2, sy * w * .25, h - .05), .04, STEEL, n=8)
    for x in (-l / 2 + .05, 0, l / 2 - .05):                                  # the bars rest on these
        k.cyl((x, -w / 2 + .02, h - .05), (x, w / 2 - .02, h - .05), .035, STEEL, n=8)
    for i, x in enumerate(np.linspace(-l / 2 + .4, l / 2 - .4, 6)):
        y = (-1) ** i * w * .22
        k.cyl((x, y, h - .1), (x, y, h - .4), .012, 'charcoal', n=5)
        k.lathe([(.03, 0), (.14, .15), (.20, .5), (.17, .9), (.08, 1.15), (.02, 1.2)], '#A8483A', (x, y, h - .38), 10, (0, 0, -1))
        k.box((x + .02, y, h - .95), (.05, .30, .7), '#E9DEBE')
    for x in (-l * .3, 0, l * .3):
        R.sack(k, (x, 0, 0), .26, .5, '#E6CF93')


@thing('cabinet')
def cabinet(k, l, w, h):
    k.box((0, 0, h / 2), (l, w, h), '#CFD3C8')
    k.box((0, 0, .06), (l + .02, w + .02, .12), IRON)
    n = max(2, int(l / .7))
    for s in (-1, 1):
        for i in range(n):
            x = -l / 2 + l * (i + .5) / n
            k.box((x, s * (w / 2 + .01), h * .70), (l / n - .08, .03, h * .50), '#3E5560', 'dark')
            for z in (h * .52, h * .68, h * .84):
                k.box((x, s * (w / 2 + .012), z - .06), (l / n - .12, .035, .02), '#CFD3C8')
                for q in np.linspace(-.3, .3, 5):
                    a = float(k.r.uniform(.08, .17))
                    k.box((x + q * l / n, s * (w / 2 + .014), z - .05 + a / 2), (.06, .036, a), ('#7FA9A6', REDS, '#C9963F', '#E9DEBE', '#6F7A55')[int(k.r.integers(5))])
            k.box((x, s * (w / 2 + .012), h * .24), (l / n - .08, .03, h * .34), '#BEC5BC')
            k.ball((x + l / n * .32, s * (w / 2 + .04), h * .30), .03, 'bronze', 8, 6)
    k.box((0, w / 2 + .03, h * .94), (.34, .01, .09), REDS)
    k.box((0, -w / 2 - .03, h * .94), (.34, .01, .09), REDS)


@thing('counter', 'bar')
def counter(k, l, w, h):
    k.box((0, 0, h * .48), (l - .1, w - .16, h * .88), '#7C4A34')
    k.box((0, 0, h - .03), (l, w, .07), '#A97C4E')
    n = max(2, int(l / .8))
    for i in range(n):
        x = -l / 2 + l * (i + .5) / n
        for s in (-1, 1):
            k.box((x, s * (w / 2 - .07), h * .5), (l / n - .14, .03, h * .6), '#8C5A40')
    r = k.r
    for x in np.arange(-l / 2 + .3, l / 2 - .2, .42):
        u = r.random()
        if u < .3:
            R.tin(k, (x, 0, h), .07, .18, ('#A33A2E', '#3F7A4A', '#4A5378')[int(r.integers(3))])
        elif u < .5:
            k.lathe([(.05, 0), (.055, .16), (.02, .22), (.02, .3)], ('#3F7A4A', '#7E5838', '#C9963F')[int(r.integers(3))], (x, .08, h), 9)
        elif u < .62:
            R.ledger(k, (x, -.05, h), 12)
        elif u < .75:
            R.plate(k, (x, 0, h + .015), .12, 'cream', '#4A5378', (0, 0, 1))


# ---------------------------------------------------------------------------------------------- machines
@thing('speeder_cradle')
def speeder_cradle(k, l, w, h):
    for sx in (-1, 1):
        sweep(k, [(sx * l * .30, -w * .45, 0), (sx * l * .30, -w * .42, h * .5), (sx * l * .30, 0, h * .62), (sx * l * .30, w * .42, h * .5), (sx * l * .30, w * .45, 0)], .09, BONE, up=(1, 0, 0), n=8)
    t = np.linspace(0, 1, 11)
    P = [((q - .5) * l * .95, 0, h * .78 + .12 * math.sin(q * 3)) for q in t]
    sweep(k, P, .06 + .34 * np.sin(np.clip(t * 1.1, 0, 1) * PI) ** .8, ('#A33A2E', '#5F7352', '#3E5478')[int(k.r.integers(3))], up=(0, 1, 0), n=12, flat=1.2)
    for s in (-1, 1):
        k.lathe([(.05, 0), (.24, .12), (.28, .6), (.2, 1.3), (.1, 1.5)], STEEL, (l * .06, s * .48, h * .70), 14, (-1, 0, 0))
        k.cyl((l * .30, s * .1, h * .95), (l * .24, s * .42, h * 1.06), .03, 'charcoal', n=6)
        k.box((-l * .18, s * .62, h * .72), (1.0, .5, .06), '#C9963F')
    k.rbox((-l * .10, 0), (1.2, .42), .18, h * .95, h * 1.08, '#7C4A34', .05, solid=False)
    k.lathe([(.12, 0), (.14, .06), (.05, .1)], WARM, (l * .46, 0, h * .85), 10, (1, 0, 0), 'lamp')


@thing('truck')
def truck(k, l, w, h):
    c = OLIVE
    k.box((0, 0, .75), (l * .96, w * .55, .3), IRON, 'metal')
    for x in (-l * .32, -l * .12, l * .33):
        for s in (-1, 1):
            k.lathe([(.35, -.18), (.52, -.16), (.55, 0), (.52, .16), (.35, .18)], 'charcoal', (x, s * w * .40, .55), 18, (0, 1, 0))
            k.lathe([(.26, 0), (.24, .05), (.05, .08)], 'cream', (x, s * (w * .40 + .16), .55), 14, (0, s, 0))
    body(k, (l * .30, 0), (l * .34, w * .9), .35, .9, h * .93, c, .25)
    body(k, (l * .44, 0), (l * .13, w * .74), .25, .85, h * .52, c, .15)
    k.box((l * .455, 0, h * .74), (.06, w * .7, h * .22), GLASSY, 'lamp')
    for s in (-1, 1):
        k.box((l * .32, s * (w * .45 + .005), h * .72), (l * .14, .03, h * .2), '#3E5560', 'dark')
        k.lathe([(.16, 0), (.18, .1), (.10, .14)], WARM, (l * .505 - .1, s * w * .28, h * .40), 12, (1, 0, 0), 'lamp')
    for s in (-1, 1):
        k.box((-l * .17, s * w * .46, 1.25), (l * .56, .06, .5), c)
    k.box((-l * .45, 0, 1.25), (.06, w * .9, .5), c)
    k.box((-l * .17, 0, 1.0), (l * .58, w * .92, .08), 'wood')
    for x in np.linspace(-l * .43, l * .09, 4):
        sweep(k, [(x, -w * .45, 1.3), (x, -w * .43, h * .85), (x, 0, h * .99), (x, w * .43, h * .85), (x, w * .45, 1.3)], .035, 'charcoal', up=(1, 0, 0), n=6)
    A = np.linspace(-1, 1, 9)
    G = np.array([[(x, a * w * .46, h * .84 + .16 * h * (1 - abs(a) ** 2.5)) for a in A] for x in np.linspace(-l * .44, l * .10, 5)])
    q = np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2).reshape(-1, 4, 3)
    quads(k, q, '#A89A6E', 'cloth'), quads(k, q[:, ::-1] - [0, 0, .02], '#7E7352', 'cloth')
    k.lathe([(.4, 0), (.4, .01)], 'cream', (l * .30, w * .452, h * .5), 18, (0, 1, 0))
    k.lathe([(.4, 0), (.4, .01)], 'cream', (l * .30, -w * .452, h * .5), 18, (0, -1, 0))


@thing('engine_block')
def engine_block(k, l, w, h):
    """an engine as large as a house: a row of swollen chambers, a shaft through them all, pipes thicker than a person"""
    n = max(4, int(round(l / 5.2)))
    d = l / n
    k.box((0, 0, .5), (l, w * .8, 1.0), '#453F3E', 'metal')
    zc = h * .52
    for i in range(n):
        x = -l / 2 + d * (i + .5)
        T = (['#8A5A3C', '#7D5136', '#966545'], ['#A5673A', '#97602F', '#B27244'])[i % 2]

        def at(u, q, x=x):
            a = q * TAU
            r = (h * .42) * (np.sin(np.clip(u, .02, .98) * PI) ** .32)
            P = np.stack([x + (u - .5) * d * .94, np.cos(a) * r * (w / h) * .98, zc + np.sin(a) * r], 1)
            N = np.stack([(u - .5) * .8, np.cos(a), np.sin(a)], 1)
            return P, N / np.linalg.norm(N, axis=1)[:, None]
        plating(k, at, np.linspace(.02, .98, 7), np.linspace(0, 1, 23), T, 40 + i, gap=.04, rise=(0, .04, .09, .15), snakes=.55, kind='metal')
        k.lathe([(h * .30, 0), (h * .30, .28)], '#D9A93A' if i % 2 else REDS, (x - d * .52, 0, zc), 24, (1, 0, 0), 'metal')
        for s in (-1, 1):
            sweep(k, [(x, s * w * .43, zc + .6), (x, s * w * .52, zc - .6), (x, s * w * .46, .9), (x, s * w * .30, .5)], [.30, .36, .33, .26], '#B49868', up=(1, 0, 0), n=10)
            k.lathe([(.46, 0), (.46, .12), (.40, .18)], 'bronze', (x + d * .24, s * w * .455, zc + .2), 16, (0, s, 0)), k.cyl((x + d * .24, s * w * .26, zc + .2), (x + d * .24, s * w * .456, zc + .2), .34, '#7E8C80', n=14)
            k.cyl((x, s * w * .24, h * .74), (x, s * w * .285, h * .95), .20, 'bronze', n=10), k.box((x, s * w * .287, h * .945), (.55, .86, .30), '#6E4A34', 'metal')      # a saddle under the long pipe
            k.lathe([(.36, .10), (.34, .20)], '#FF9A3C', (x + d * .24, s * w * .455, zc + .2), 16, (0, s, 0), 'lamp')
            if i % 2 == 0:
                R.gauge(k, (x - d * .22, s * w * .49, 1.55), .22, (0, s, 0))
                k.cyl((x - d * .22, s * w * .22, 1.55), (x - d * .22, s * w * .488, 1.55), .08, 'bronze', n=8), k.cyl((x - d * .22, s * w * .39, .9), (x - d * .22, s * w * .39, 1.55), .06, 'bronze', n=8)
        k.lathe([(.55, 0), (.45, .5), (.62, .7), (.40, 1.1)], '#6E7F78', (x, 0, h * .92), 16)
    for s in (-1, 1):
        sweep(k, [(-l / 2 + .6, s * w * .28, h * .93), (0, s * w * .30, h * .99), (l / 2 - .6, s * w * .28, h * .93)], .34, '#7E8C80', n=12)
        k.box((0, s * w * .43, .12), (l, w * .12, .24), '#D9A93A')
    k.cyl((-l / 2 - .1, 0, zc), (l / 2 + .1, 0, zc), .5, STEEL, n=14)
    for s in (-1, 1):
        R.gear(k, (s * (l / 2 - .05), 0, zc), h * .24, .22, 'bronze', (1, 0, 0), 18)


@thing('pump_block')
def pump_block(k, l, w, h):
    k.box((0, 0, .15), (l, w, .3), IRON, 'metal')
    r = min(w, h) * .36
    k.lathe([(r * .7, 0), (r, .25), (r, l * .42), (r * .7, l * .5)], '#6E7F78', (-l * .42, -w * .18, .3 + r), 20, (1, 0, 0), 'metal')
    k.lathe([(r * .8, 0), (r * .86, h * .42), (r * .5, h * .58), (.05, h * .62)], '#A5673A', (l * .26, w * .12, .3), 18, kind='metal')
    k.tube([(-l * .1, -w * .18, .3 + 2 * r), (-l * .1, -w * .18, h * .92), (l * .26, -w * .1, h * .92), (l * .26, w * .1, h * .8)], .13, 'bronze', 10)
    k.ring((l * .26, -w * .42, h * .42), .3, .035, REDS, (0, 1, 0), 20, 6), spokes(k, (l * .26, -w * .42, h * .42), .3)
    k.cyl((l * .26, -w * .43, h * .42), (l * .26, 0, h * .42), .05, 'bronze', n=8)
    dials(k, -l * .42 - .01, -w * .18 - r * .34, -w * .18 + r * .34, .3 + r * 1.1, .14, 2)
    for x in (-l * .3, 0):
        k.ring((x, -w * .18, .3 + r), r * 1.03, .06, 'bronze', (1, 0, 0), 20, 5)


@thing('boiler', 'water_tank')
def boiler(k, l, w, h):
    lie = l > w * 1.3
    if lie:
        r = min(w, h) * .46
        c = '#6E8FA0'
        k.lathe([(r * .3, 0), (r * .85, .25), (r, .7), (r, l - .7), (r * .85, l - .25), (r * .3, l)], c, (-l / 2, 0, h * .54), 26, (1, 0, 0), 'metal')
        for x in np.linspace(-l * .36, l * .36, 4):
            k.ring((x, 0, h * .54), r * 1.01, .07, 'bronze', (1, 0, 0), 26, 5)
            k.box((x, 0, h * .12), (.4, w * .7, h * .24), IRON, 'metal')
    else:
        r = min(l, w) * .47
        k.lathe([(r * .95, 0), (r, .2), (r, h * .62), (r * .8, h * .82), (r * .35, h * .93), (r * .3, h)], '#A5673A', n=26, kind='metal')
        for z in (.4, h * .34, h * .62):
            k.ring((0, 0, z), r * 1.01, .07, 'bronze', (0, 0, 1), 26, 5)
        k.lathe([(r * .30, 0), (r * .30, .12), (r * .22, .16)], IRON, (0, -r * .97, h * .22), 16, (0, -1, 0), 'metal')
        k.lathe([(r * .20, .14), (r * .20, .175)], '#FF8A33', (0, -r * .97, h * .22), 16, (0, -1, 0), 'lamp')
    y = -(w * .5 if lie else r) * .98
    dials(k, 0, 0, 0, 0, .001, 0)
    for i, x in enumerate((-.5, 0, .5)):
        q = y if lie else -math.sqrt(max(.01, r * r - x * x)) - .10          # on a standing one they follow its round belly
        R.gauge(k, (x, q, h * .56), .15, (0, -1, 0)), k.cyl((x, q + .02, h * .56), (x, q + (1.2 if lie else .5), h * .56), .05, 'bronze', n=7)
    k.tube([(l * .3, 0, h * (.8 if lie else .55)), (l * .3, 0, h * 1.12), (l * .3, w * .4, h * 1.12), (l * .3, w * .46, h * (.7 if lie else 1.0))][:3], .12, 'bronze', 10)
    k.lathe([(.20, 0), (.20, .08)], BRASS, (l * .3, w * .4, h * 1.12), 12, (0, 1, 0), 'metal')
    k.ring((l * .30, y - .12, h * .42), .22, .03, REDS, (0, 1, 0), 18, 6), spokes(k, (l * .30, y - .12, h * .42), .22)
    k.cyl((l * .30, y - .13, h * .42), (l * .30, y * .4, h * .42), .04, 'bronze', n=6)


@thing('cable_drum')
def cable_drum(k, l, w, h):
    r = min(w, h) * .47
    k.lathe([(r, 0), (r, .12), (r * .62, .14), (r * .62, l * .86), (r, l * .88), (r, l)], '#7E5A58', (-l / 2, 0, r + .12), 26, (1, 0, 0), 'metal')
    for x in np.linspace(-l * .38, l * .38, 22):
        k.ring((x, 0, r + .12), r * .66, .07, '#8E8B84', (1, 0, 0), 22, 5)
    R.gear(k, (l * .47, 0, r + .12), r * .85, .16, 'bronze', (1, 0, 0), 22)
    for x in (-l * .5, l * .5):
        sweep(k, [(x, -w * .4, 0), (x, 0, r + .12), (x, w * .4, 0)], .11, IRON, up=(1, 0, 0), n=8)
    k.box((0, 0, .08), (l, w * .8, .16), IRON, 'metal')


@thing('drum')
def drum(k, l, w, h):
    """a washing drum of copper"""
    r = min(w, h) * .44
    for x in (-l * .42, l * .42):
        sweep(k, [(x, -w * .4, 0), (x, 0, h * .54), (x, w * .4, 0)], .1, IRON, up=(1, 0, 0), n=8)
    k.lathe([(r * .7, 0), (r, .15), (r, l * .64), (r * .7, l * .78)], '#B0703F', (-l * .39, 0, h * .54), 24, (1, 0, 0), 'metal')
    for x in np.linspace(-l * .3, l * .3, 4):
        k.ring((x, 0, h * .54), r * 1.01, .05, 'bronze', (1, 0, 0), 24, 5)
    k.box((0, -r * .98, h * .60), (l * .34, .08, h * .26), '#8A5230', 'metal')
    k.ring((-l * .5, 0, h * .54), .3, .035, REDS, (1, 0, 0), 20, 6), k.cyl((-l * .52, 0, h * .54), (-l * .36, 0, h * .54), .05, IRON, n=8)
    for a in range(3):                                                        # the spokes of its wheel
        c, q = math.cos(a * PI / 3) * .3, math.sin(a * PI / 3) * .3
        k.cyl((-l * .5, -c, h * .54 - q), (-l * .5, c, h * .54 + q), .018, REDS, n=5)
    k.tube([(l * .3, 0, h * .54 + r), (l * .3, 0, h), (l * .3, w * .4, h)], .07, 'bronze', 8)


@thing('oven')
def oven(k, l, w, h):
    body(k, (0, 0), (l, w), .12, 0, h, '#C9C3B4', .1)
    for y in np.linspace(-w * .33, w * .33, 3):
        for z in (h * .30, h * .66):
            k.box((l / 2 + .02, y, z), (.05, w * .27, h * .27), IRON, 'metal')
            k.box((l / 2 + .05, y, z + .02), (.03, w * .16, h * .08), '#FF9A3C', 'lamp')
            k.cyl((l / 2 + .10, y - w * .1, z + h * .10), (l / 2 + .10, y + w * .1, z + h * .10), .02, 'bronze', n=6)
    k.tube([(0, 0, h), (0, 0, h + .8), (-l * .6, 0, h + 1.2)], .16, 'bronze', 10)


@thing('stove')
def stove(k, l, w, h):
    if l < 3:                                                                 # a round stove to sit round
        r = min(l, w) * .42
        k.lathe([(r * .9, .12), (r, .3), (r * .92, h * .4), (r * .6, h * .55), (r * .5, h * .62)], '#7E2B27', n=20, kind='metal')
        for i in range(4):
            a = TAU * (i + .5) / 4
            k.cyl((math.cos(a) * r * .8, math.sin(a) * r * .8, 0), (math.cos(a) * r * .7, math.sin(a) * r * .7, .2), .06, IRON, n=6)
        k.cyl((0, 0, h * .6), (0, 0, h + 2.4), r * .26, IRON, n=12)
        for i in range(3):
            a = TAU * i / 3 - PI / 2
            d = (math.cos(a), math.sin(a), 0)
            k.lathe([(r * .30, 0), (r * .30, .05)], IRON, (d[0] * r * .92, d[1] * r * .92, h * .24), 12, d, 'metal')
            k.lathe([(r * .22, .03), (r * .22, .065)], '#FF8A33', (d[0] * r * .92, d[1] * r * .92, h * .24), 12, d, 'lamp')
        k.ring((0, 0, h * .42), r * 1.02, .035, 'bronze', n=22, m=6)
        k.lathe([(.13, 0), (.15, .1), (.1, .2), (.02, .22)], '#4A5378', (r * .3, 0, h * .60), 12)
        return
    k.box((0, 0, h * .46), (l, w, h * .84), '#8E8B84', 'metal')
    k.box((0, 0, h - .05), (l + .06, w + .06, .10), IRON, 'metal')
    for s in (-1, 1):
        for x in np.arange(-l / 2 + .7, l / 2 - .3, 1.25):
            k.box((x, s * (w / 2 + .01), h * .5), (.95, .05, h * .5), IRON, 'metal')
            k.cyl((x - .35, s * (w / 2 + .07), h * .72), (x + .35, s * (w / 2 + .07), h * .72), .02, 'bronze', n=6)
            k.lathe([(.28, 0), (.28, .015)], '#2B2A30', (x, s * w * .25, h), 16)
            u = k.r.random()
            if u < .35:
                R.pot(k, (x, s * w * .25, h + .02), .42, ('#A33A2E', '#4A5378', '#B0703F')[int(k.r.integers(3))])
            elif u < .7:
                k.lathe([(.24, 0), (.26, .3), (.25, .32), (.23, .3), (.22, .04)], '#B9B7AC', (x, s * w * .25, h + .02), 16, kind='metal')
                k.lathe([(.225, .22), (.01, .225)], ('#C9963F', '#8E4E2C', '#7F875A')[int(k.r.integers(3))], (x, s * w * .25, h + .02), 16, cap=False)
            elif u < .85:
                k.lathe([(.01, 0), (.2, .02), (.23, .06)], IRON, (x, s * w * .25, h + .02), 16, kind='metal')
                k.cyl((x + .2, s * w * .25, h + .07), (x + .55, s * w * .25, h + .12), .018, 'wood', n=6)
    # the hood above, on its own pipes
    z = h + 1.35
    P = np.array([(sx * l * .5, sy * w * .52, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(sx * l * .42, sy * w * .2, z + .55) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    k.add(P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], '#B0703F', 'metal')
    for x in (-l * .25, l * .25):
        k.cyl((x, 0, z + .5), (x, 0, z + 2.6), .2, 'bronze', n=12)
    for x in np.linspace(-l * .44, l * .44, 9):
        k.cyl((x, w * .5, z), (x, w * .5, z - .22), .008, 'charcoal', n=4)
        k.box((x, w * .5, z - .34), (.05, .02, .25), TIN, 'metal')


# ---------------------------------------------------------------------------------------------- workshops
@thing('workbench', 'lab_table')
def workbench(k, l, w, h):
    lab = l > 4
    k.box((0, 0, h - .04), (l, w, .08), '#A97C4E' if not lab else '#D8D9CE')
    legs(k, l, w, h - .08, IRON, .09)
    k.box((0, 0, .3), (l - .2, w - .2, .05), '#7D6A4E')
    for x in np.linspace(-l * .4, l * .4, 5):
        k.box((x, 0, .42), (l * .13, w * .5, .2), ('#7E5A58', '#6F7A55', '#8C7A58')[int(k.r.integers(3))])
    if lab:
        for x in np.arange(-l / 2 + .3, l / 2 - .2, .36):
            u, y = k.r.random(), float(k.r.uniform(-.3, .3)) * w
            c = ('#7FC3A8', '#D9813A', '#6FA8C9', '#C94F3F', '#D9C25A')[int(k.r.integers(5))]
            if u < .35:
                k.lathe([(.09, 0), (.10, .05), (.03, .17), (.03, .26), (.04, .27)], c, (x, y, h), 12)
            elif u < .6:
                k.cyl((x, y, h), (x, y, h + .46), .012, STEEL, n=6)
                k.ball((x + .09, y, h + .36), .07, c, 12, 8)
                k.cyl((x, y, h + .36), (x + .05, y, h + .36), .01, 'bronze', n=5)
                k.lathe([(.05, 0), (.05, .08), (.02, .11)], 'bronze', (x + .09, y, h), 10)
            elif u < .8:
                R.spring(k, (x, y, h), .07, .24, 'bronze')
            else:
                k.box((x, y, h + .07), (.24, .2, .14), '#3E5478', 'metal')
                R.gauge(k, (x, y - .11, h + .08), .05, (0, -1, 0))
    else:
        R._parts(k, 0, 0, h, l * .4, 0, 0) if False else None
        v = -w / 2 + .19                                                      # the vice at the edge
        k.box((-l * .36, v, h + .09), (.22, .16, .18), '#4F6B74', 'metal')
        k.box((-l * .36, v - .11, h + .16), (.20, .06, .10), STEEL, 'metal')
        k.cyl((-l * .36, v - .02, h + .13), (-l * .36, v - .30, h + .13), .02, STEEL, n=6)
        R.gear(k, (l * .05, 0, h + .04), .16, .06, 'bronze', (0, 0, 1), 12)
        R.oilcan(k, (l * .22, .1, h), .085)
        R.spring(k, (l * .33, -.1, h), .06, .2)
        k.cyl((-l * .1, .1, h + .03), (l * .02, -.2, h + .03), .02, REDS, n=6)
        k.lathe([(.07, 0), (.02, .34), (.12, .42), (.02, .5)], '#3F7A4A', (l * .44, w * .3, h), 12)


@thing('lathe')
def lathe_(k, l, w, h):
    body(k, (0, 0), (l * .9, w * .6), .1, 0, h * .5, '#4F6B74', .04)
    k.box((0, 0, h * .53), (l, w * .5, .10), STEEL, 'metal')
    body(k, (-l * .36, 0), (l * .24, w * .6), .1, h * .55, h * .98, '#7E5A58', .05)
    k.lathe([(.2, 0), (.22, .12), (.12, .2)], STEEL, (-l * .24, 0, h * .78), 16, (1, 0, 0))
    k.cyl((-l * .2, 0, h * .78), (l * .24, 0, h * .78), .07, 'bronze', n=12)
    k.lathe([(.12, 0), (.12, .3), (.03, .42)], STEEL, (l * .36, 0, h * .78), 14, (-1, 0, 0))
    k.box((l * .38, 0, h * .66), (.4, w * .3, .3), '#7E5A58')
    k.ring((l * .5, 0, h * .78), .16, .02, 'bronze', (1, 0, 0), 16, 6), spokes(k, (l * .5, 0, h * .78), .16, 0, 'bronze'), k.cyl((l * .36, 0, h * .78), (l * .5, 0, h * .78), .03, STEEL, n=7)
    k.ring((0, -w * .36, h * .56), .13, .018, 'bronze', (0, 1, 0), 16, 6), spokes(k, (0, -w * .36, h * .56), .13, 1, 'bronze'), k.cyl((0, -w * .2, h * .56), (0, -w * .37, h * .56), .025, STEEL, n=7)


@thing('engine_stand', 'arm_stand')
def stand(k, l, w, h):
    for x in (-l * .36, l * .36):
        for s in (-1, 1):
            k.cyl((x, s * w * .44, 0), (x, s * w * .03 if h <= 2.6 else s * w * .1, h * .42), .08, '#D9A93A', n=8)
        k.cyl((x, -w * .44, .1), (x, w * .44, .1), .07, '#D9A93A', n=8)
    if h > 2.6:                                                               # an arm of a machine
        t = np.linspace(0, 1, 9)
        sweep(k, [(-l * .42 + l * .42 * q, 0, h * .5 + .1 * math.sin(q * 3)) for q in t], .34 + .16 * np.sin(t * PI), '#DAD2BC', up=(0, 1, 0), n=14)
        k.ball((.05, 0, h * .52), .48, 'bronze', 16, 10)
        sweep(k, [(l * .04 + l * .34 * q, 0, h * .52 + .3 * q * q) for q in t], .38 - .10 * t, '#DAD2BC', up=(0, 1, 0), n=14)
        k.lathe([(.5, 0), (.56, .2), (.4, .4)], REDS, (-l * .40, 0, h * .5), 18, (-1, 0, 0))
        for i in range(4):
            y = -.24 + i * .16
            sweep(k, [(l * .38, y, h * .62), (l * .45, y * 1.3, h * .66), (l * .49, y * 1.3, h * .55)], [.075, .065, .045], STEEL, n=7)
        for s in (-1, 1):
            k.cyl((-l * .2, s * .3, h * .64), (l * .2, s * .28, h * .66), .05, 'bronze', n=8)
        k.tube([(-l * .3, .4, h * .4), (-l * .1, .6, h * .2), (l * .1, .7, .05)], .04, 'charcoal', 6)
        return
    zc = h * .62
    k.cyl((-l * .36, 0, h * .42), (l * .36, 0, h * .42), .09, '#D9A93A', n=9)  # the beam the engine lies on
    for x in (-l * .22, l * .12):
        k.box((x, 0, h * .42 + .08), (.30, .62, .16), '#6E4A34')
    k.lathe([(.30, 0), (.20, .24), (.05, .34)], REDS, (l * .27, 0, zc), 14, (1, 0, 0), 'metal')
    k.lathe([(.35, 0), (.62, .2), (.7, .8), (.62, 1.6), (.45, 2.2), (.55, 2.6), (.3, 3.0)], '#6E7F78', (-l * .32, 0, zc), 22, (1, 0, 0), 'metal')
    for i in range(9):
        a = TAU * i / 9
        k.lathe([(.13, 0), (.15, .1), (.15, .42), (.09, .5)], '#A5673A', (-l * .12, math.cos(a) * .55, zc + math.sin(a) * .55), 10, (0, math.cos(a), math.sin(a)), 'metal')
    for i in range(12):
        a = TAU * i / 12
        k.box((l * .30, math.cos(a) * .36, zc + math.sin(a) * .36), (.05, .10, .5), TIN, 'metal', R=rot(0, 0, math.degrees(a) - 90))
    for i in range(4):
        R.gear(k, (-l * .1 + i * .5, -w * .38, .03), .16, .06, 'bronze', (0, 0, 1), 12)


@thing('weapon_rack')
def weapon_rack(k, l, w, h):
    turn = w > l                                                               # its long side may lie across
    L, D = (w, l) if turn else (l, w)
    k.push((0, 0, 0), 90 if turn else 0)
    for sx in (-1, 1):
        k.box((sx * (L / 2 - .05), 0, h / 2), (.1, D * .8, h), '#7D6A4E')
    k.box((0, 0, .12), (L, D * .9, .24), '#7D6A4E')
    k.box((0, 0, h - .06), (L, D * .5, .12), '#7D6A4E')
    k.box((0, 0, h * .55), (L, .06, .10), '#7D6A4E')
    for s in (-1, 1):
        for x in np.arange(-L / 2 + .24, L / 2 - .1, .26):
            y = s * D * .22
            if k.r.random() < .1:
                continue
            q = 1.25 if k.r.random() < .75 else .95
            k.box((x, y, .24 + .16), (.06, .13, .32), '#7E5838')
            k.box((x, y * .96, .24 + .42), (.05, .11, .26), IRON, 'metal')
            k.cyl((x, y * .92, .24 + .5), (x, y * .7, .24 + q), .02, STEEL, n=7)
            k.box((x, y * 1.02 + s * .05, .24 + .42), (.035, .10, .14), IRON, 'metal')
    k.box((0, D * .40, h * .62), (L - .1, .025, .04), REDS), k.box((0, -D * .40, h * .62), (L - .1, .025, .04), REDS)
    k.pop()


@thing('gun_frame')
def gun_frame(k, l, w, h):
    for sx in (-1, 1):
        sweep(k, [(sx * l * .3, -w * .45, 0), (sx * l * .3, 0, h * .55), (sx * l * .3, w * .45, 0)], .08, '#D9A93A', up=(1, 0, 0), n=8)
    k.cyl((-l * .5, 0, h * .66), (l * .3, 0, h * .66), .12, STEEL, r1=.16, n=14)
    k.lathe([(.18, 0), (.18, .3)], IRON, (-l * .5, 0, h * .66), 14, (1, 0, 0), 'metal')
    body(k, (l * .30, 0), (l * .32, w * .3), .06, h * .5, h * .9, '#5F7352', .05)
    k.tube([(l * .3, w * .2, h * .6), (l * .36, w * .4, h * .3), (l * .3, w * .45, .05)], .05, 'charcoal', 7)
    dials(k, l * .13, -.1, .1, h * .95, .06, 2)


@thing('sandbags')
def sandbags(k, l, w, h):
    n = int(h / .26)
    for i in range(n):
        for j, x in enumerate(np.arange(-l / 2 + .4, l / 2 - .2, .74)):
            for y in (-w * .25, w * .25):
                if i > n - 3 and k.r.random() < .3:
                    continue
                q = x + (.36 if i % 2 else 0)
                if q > l / 2 - .3:
                    continue
                k.push((q, y + k.r.uniform(-.05, .05), i * .25 + .13), float(k.r.uniform(-6, 6)))
                k.lathe([(.03, -.38), (.16, -.32), (.2, 0), (.16, .32), (.03, .38)], ('#C2A878', '#B79C6C', '#CDB486')[int(k.r.integers(3))], (0, 0, 0), 8, (1, 0, 0), 'cloth', squash=1.6)
                k.pop()


@thing('glass_screen')
def glass_screen(k, l, w, h):
    for x in np.linspace(-l / 2, l / 2, 5):
        k.box((x, 0, h / 2), (.09, w, h), STEEL, 'metal')
    for z in (.45, h - .05):
        k.box((0, 0, z), (l, w * .8, .10), STEEL, 'metal')
    k.box((0, 0, .22), (l, w * .6, .44), '#4F6B74')
    for a in np.linspace(-l / 2, l / 2, 5)[:-1]:
        k.box((a + l / 8, 0, .5 + (h - .6) / 2), (l / 4 - .1, .03, .06), '#A9C6D4', 'metal')


@thing('press')
def press(k, l, w, h):
    k.box((0, 0, .35), (l * .8, w * .8, .7), IRON, 'metal')
    for s in (-1, 1):
        k.cyl((s * l * .34, 0, .6), (s * l * .34, 0, h - .2), .09, 'bronze', n=10)
    k.box((0, 0, h - .18), (l * .9, w * .4, .24), '#7E5A58', 'metal')
    k.cyl((0, 0, h * .52), (0, 0, h), .07, STEEL, n=10)
    k.box((0, 0, h * .5), (l * .56, w * .56, .12), IRON, 'metal')
    k.ring((0, 0, h + .02), .42, .035, REDS, n=22, m=6)
    k.cyl((-.42, 0, h + .02), (.42, 0, h + .02), .025, REDS, n=6)
    k.box((0, 0, .82), (.5, .36, .22), 'paper')


# ---------------------------------------------------------------------------------------------- tables, seats, beds
@thing('table', solid=True)
def table(k, l, w, h):
    k.rbox((0, 0), (l, w), .08, h - .06, h, '#A97C4E', .015, solid=False)
    for x in (-l * .38, l * .38) if l > 2 else (0,):
        k.box((x, 0, h * .46), (.10, w * .5, h * .9), '#7E5838')
        k.box((x, 0, .05), (.12, w * .8, .10), '#7E5838')
    k.box((0, 0, h * .3), (l * .74, .07, .09), '#7E5838')
    r = k.r
    for x in np.arange(-l / 2 + .4, l / 2 - .2, .62):
        for s in (-1, 1):
            u = r.random()
            if u < .5:
                R.plate(k, (x, s * w * .24, h + .012), .12, TIN, '#8E8B84', (0, 0, 1))
            if u < .35:
                k.lathe([(.04, 0), (.045, .1)], ('#4A5378', '#E9DEBE', '#A33A2E')[int(r.integers(3))], (x + .2, s * w * .2, h), 9)
    if l > 3 and r.random() < .8:
        k.lathe([(.08, 0), (.10, .12), (.05, .26), (.06, .3)], '#6F90A6', (float(r.uniform(-1, 1)), 0, h), 12)


@thing('bench', solid=False)
def bench(k, l, w, h):
    turn = w > l
    L, D = (w, l) if turn else (l, w)
    k.push((0, 0, 0), 90 if turn else 0)
    k.rbox((0, 0), (L, D), .06, h - .05, h, '#A97C4E', .01, solid=False)
    for x in (-L * .4, 0, L * .4) if L > 4 else (-L * .38, L * .38):
        k.box((x, 0, h * .45), (.07, D * .8, h * .9), '#7E5838')
    k.block((0, 0, h / 2), (L, D, h))
    k.pop()


@thing('chair', solid=False)
def chair(k, l, w, h):
    """looks along +x"""
    legs(k, .46, .46, h, '#7E5838', .045, .03)
    k.rbox((0, 0), (.48, .48), .08, h - .05, h + .02, '#7E2B27', .02, solid=False)
    sweep(k, [(-.21, -.2, h), (-.27, -.2, h + .3), (-.30, -.12, h + .48), (-.31, 0, h + .52), (-.30, .12, h + .48), (-.27, .2, h + .3), (-.21, .2, h)], .025, '#7E5838', up=(1, 0, 0), n=6)
    k.box((-.27, 0, h + .3), (.03, .32, .2), '#7E2B27')
    k.block((0, 0, h / 2), (.46, .46, h))


@thing('sofa', solid=False)
def sofa(k, l, w, h):
    """seat towards -y; its long side along x"""
    k.rbox((0, 0), (l, w), .12, .1, h - .04, '#7E5838', .03, solid=False)
    n = max(2, int(l / .85))
    for i in range(n):
        k.rbox((-l / 2 + l * (i + .5) / n, -w * .08), (l / n - .04, w * .72), .1, h - .1, h + .06, '#A33A2E', .05, solid=False)
        k.rbox((-l / 2 + l * (i + .5) / n, w * .38), (l / n - .04, w * .2), .08, h, h + .5, '#A33A2E', .06, solid=False)
    for s in (-1, 1):
        k.rbox((s * (l / 2 - .07), 0), (.16, w), .07, .1, h + .22, '#7E2B27', .05, solid=False)
    for sx in (-1, 1):                                                        # its feet
        for sy in (-1, 1):
            k.lathe([(.035, 0), (.05, .05), (.045, .14)], BRASS, (sx * (l / 2 - .16), sy * (w / 2 - .14), 0), 9, kind='metal')
    k.block((0, 0, h / 2), (l, w, h)), k.block((0, w * .4, h * .9), (l, w * .2, h * 1.2))


@thing('bed', solid=False)
def bed(k, l, w, h):
    """the head at -x"""
    k.box((0, 0, h * .4), (l, w, .16), '#7E5838')
    legs(k, l, w, h * .5, '#7E5838', .08, .06)
    k.rbox((0, 0), (l - .06, w - .06), .08, h * .5, h - .06, '#E8E2D4', .04, solid=False)
    k.rbox((l * .12, 0), (l * .74, w), .08, h * .55, h, ('#4A5378', '#7E2B27', '#6F7A55')[int(k.r.integers(3))], .05, solid=False)
    k.rbox((-l * .37, 0), (.40, w * .72), .12, h - .08, h + .08, '#F1ECDF', .06, solid=False)
    k.box((-l / 2 + .02, 0, h * .85), (.06, w, h * .9), '#7E5838')
    k.block((0, 0, h / 2), (l, w, h))


@thing('bunk')
def bunk(k, l, w, h):
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl((sx * (l / 2 - .04), sy * (w / 2 - .04), 0), (sx * (l / 2 - .04), sy * (w / 2 - .04), h + .12), .035, '#6E7F78', n=7)
    for i, z in enumerate((.42, h - .42)):
        c = ('#6F7A55', '#7E5A58', '#5F7386')[int(k.r.integers(3))]
        k.box((0, 0, z - .06), (l, w, .08), '#6E7F78', 'metal')
        k.rbox((0, 0), (l - .1, w - .1), .06, z - .02, z + .10, '#E8E2D4', .03, solid=False)
        k.rbox((l * .12, 0), (l * .72, w - .06), .06, z, z + .13, c, .03, solid=False)
        k.box((l * .30, 0, z + .135), (.16, w - .08, .02), 'cream')
        k.rbox((-l * .38, 0), (.34, w * .6), .1, z + .08, z + .20, '#F1ECDF', .05, solid=False)
    k.box((-l * .46, w * .3, h - .75), (.08, .12, .12), WARM)
    for z in np.arange(.6, h - .3, .3):
        k.cyl((l / 2 - .04, -w / 2 + .04, z), (l / 2 - .04, w / 2 - .04, z), .018, STEEL, n=5)       # from post to post


@thing('locker', 'locker_row')
def locker(k, l, w, h):
    n = max(1, int(round(l / .5)))
    c = ('#6E8088', '#7A8C78')[int(k.r.integers(2))]
    k.box((0, 0, h / 2), (l, w, h), c)
    for i in range(n):
        x = -l / 2 + l * (i + .5) / n
        for s in (-1, 1) if l > 1 else (-1, 1):
            k.box((x, s * (w / 2 + .008), h * .5), (l / n - .05, .025, h - .16), ('#7F98A4', '#8FA08A', '#748D9A')[int(k.r.integers(3))])
            for z in (h * .84, h * .87, h * .90):
                k.box((x, s * (w / 2 + .022), z), (l / n * .5, .012, .012), SOOT, 'dark')
            k.box((x + l / n * .3, s * (w / 2 + .03), h * .5), (.03, .03, .14), 'bronze')
            if k.r.random() < .25:
                k.box((x, s * (w / 2 + .023), h * .66), (l / n * .4, .008, .16), ('#E9DEBE', '#A33A2E')[int(k.r.integers(2))])
    if l > 2:
        for x in np.arange(-l / 2 + .4, l / 2 - .3, .7):
            if k.r.random() < .7:
                R.helmet(k, (x, 0, h), .3, ('#5F7352', '#6F7A55')[int(k.r.integers(2))])


@thing('desk')
def desk(k, l, w, h):
    """one sits at -x"""
    k.rbox((0, 0), (l, w), .04, h - .05, h, '#A97C4E', .01, solid=False)
    for s in (-1, 1):
        k.box((0, s * (w / 2 - .24), h * .46), (l - .08, .42, h * .88), '#7C4A34')
        for z in (h * .22, h * .5, h * .76):
            k.box((-l / 2 + .03, s * (w / 2 - .24), z), (.03, .36, h * .22), '#8C5A40')
            k.ball((-l / 2 + .005, s * (w / 2 - .24), z), .02, 'bronze', 8, 5)
    k.box((-.05, 0, h + .006), (.42, .34, .012), 'paper')
    k.box((-.02, .06, h + .014), (.3, .22, .01), '#F1ECDF', R=rot(14))
    k.lathe([(.09, 0), (.03, .03), (.015, .05), (.015, .3)], BRASS, (l * .26, -w * .32, h), 12)
    k.lathe([(.14, 0), (.10, .09), (.03, .12)], '#3F7A4A', (l * .22, -w * .32, h + .28), 14)
    k.lathe([(.11, -.004), (.02, -.002)], WARM, (l * .22, -w * .32, h + .285), 12, cap=False)
    R.ledger(k, (l * .16, w * .3, h), 8)
    k.lathe([(.035, 0), (.035, .06)], '#3E5478', (l * .2, 0, h), 8)
    k.box((l * .3, w * .1, h + .06), (.2, .12, .12), IRON), k.ring((l * .3, w * .1, h + .15), .08, .015, IRON, (1, 0, 0), 12, 5, arc=(0, 180))


@thing('curtain', solid=False)
def curtain(k, l, w, h):
    k.cyl((-l / 2, 0, h), (l / 2, 0, h), .02, STEEL, n=6)
    for x in (-l / 2, l / 2):
        k.cyl((x, 0, 0), (x, 0, h + .05), .022, STEEL, n=6)
    n = 25
    X = np.linspace(-l / 2 + .05, l / 2 - .1, n)
    Y = .045 * np.sin(np.arange(n) * PI / 2)
    A, B = np.column_stack([X, Y, np.full(n, .15)]), np.column_stack([X, Y, np.full(n, h - .02)])
    q = np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1)
    quads(k, q, '#CFE0D6', 'cloth'), quads(k, q[:, ::-1] + [0, .008, 0], '#CFE0D6', 'cloth')
    k.block((0, 0, h / 2), (l, .08, h))


@thing('partition')
def partition(k, l, w, h):
    k.box((0, 0, h / 2), (l, w * .6, h), '#7C4A34')
    n = max(2, int(l / 1.2))
    for s in (-1, 1):
        for i in range(n):
            x = -l / 2 + l * (i + .5) / n
            k.box((x, s * w * .34, h * .28), (l / n - .16, .03, h * .4), '#8C5A40')
            k.box((x, s * w * .34, h * .74), (l / n - .16, .03, h * .38), '#E8DCC0')
    k.box((0, 0, h), (l + .04, w, .08), BRASS, 'metal')


@thing('clothes_line')
def clothes_line(k, l, w, h):
    for sx in (-1, 1):
        k.cyl((sx * l / 2, 0, 0), (sx * l / 2, 0, h), .04, 'wood', n=7)
        k.cyl((sx * l / 2, -w / 2, h), (sx * l / 2, w / 2, h), .03, 'wood', n=6)
    for y in (-w * .4, w * .4):
        k.cyl((-l / 2, y, h), (l / 2, y, h), .01, 'cream', n=4)
        x = -l / 2 + .3
        while x < l / 2 - .7:
            d = float(k.r.uniform(.45, .8))
            c = ('#E8E2D4', '#6F7A55', '#C9BFAE', '#5F7386', '#E9DEBE')[int(k.r.integers(5))]
            q = float(k.r.uniform(.8, 1.3))
            k.sheet(((x, y, h), (x + d, y, h)), ((x + .03, y + .04, h - q), (x + d - .03, y + .04, h - q)), c, 4, 0, 'cloth', .02, .0)
            x += d + float(k.r.uniform(.06, .3))


@thing('basins')
def basins(k, l, w, h):
    k.box((0, 0, .40), (l, w * .34, .80), '#6E7F78')
    k.box((0, 0, h * .72), (l, .06, h * .55), '#7E5838')
    for s in (-1, 1):
        for x in np.arange(-l / 2 + .55, l / 2 - .3, 1.05):
            k.lathe([(.10, 0), (.24, .12), (.30, .2), (.27, .2), (.2, .12), (.03, .06)], '#F1ECDF', (x, s * w * .34, .66), 18)
            k.cyl((x, s * w * .34, 0), (x, s * w * .34, .68), .05, 'bronze', n=8)
            k.tube([(x, s * .05, 1.02), (x, s * .20, 1.06), (x, s * .24, .98)], .018, 'bronze', 7)
            k.lathe([(.22, 0), (.22, .02)], 'bronze', (x, s * .035, h * .95), 20, (0, s, 0))
            k.lathe([(.19, .015), (.19, .026)], '#A9C6CE', (x, s * .035, h * .95), 20, (0, s, 0), 'metal')
            if k.r.random() < .4:
                k.box((x + .4, s * .07, .95), (.22, .03, .4), ('#E8E2D4', '#A33A2E')[int(k.r.integers(2))], 'cloth')


# ---------------------------------------------------------------------------------------------- barriers, boards, papers
@thing('barrier')
def barrier(k, l, w, h):
    k.lathe([(.22, 0), (.22, h * .8), (.14, h * .95)], IRON, (-l / 2 + .25, 0, 0), 14)
    k.lathe([(.12, 0), (.12, h * .8)], IRON, (l / 2 - .15, 0, 0), 10)
    n = 9
    for i in range(n):
        a, b = -l / 2 + .2 + (l - .3) * i / n, -l / 2 + .2 + (l - .3) * (i + 1) / n
        k.cyl((a, 0, h * .86), (b, 0, h * .86), .06, ('#3F7A4A', '#D9A93A')[i % 2], n=9)
    k.box((-l / 2 + .05, 0, h * .86), (.4, .3, .3), REDS)


@thing('bars')
def bars(k, l, w, h):
    for x in np.arange(-l / 2 + .06, l / 2, .16):
        k.cyl((x, 0, 0), (x, 0, h), .022, IRON, n=6)
    for z in (.1, h * .5, h):
        k.box((0, 0, z), (l, .07, .06), IRON, 'metal')


@thing('board')
def board(k, l, w, h):
    """a blackboard seen from +x"""
    z = 1.0
    k.box((0, 0, z + h * .35), (.08, w, h * .9), '#7E5838')
    k.box((.045, 0, z + h * .35), (.02, w - .2, h * .8), '#35463F', 'dark')
    for y in (-w * .4, w * .4):
        k.box((0, y, .5), (.08, .1, 1.0), '#7E5838')
    L = lambda a, b: k.box((.058, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (.006, math.dist(a, b), .02), 'cream', R=rot(0, 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
    o = z + h * .35
    P = [(-.5, o - .7), (-.42, o - .1), (-.6, o + .1), (-.5, o + .45), (-.15, o + .5), (-.12, o + .72), (.12, o + .72), (.15, o + .5), (.5, o + .45), (.6, o + .1), (.42, o - .1), (.5, o - .7), (.2, o - .7), (.08, o - .15), (-.08, o - .15), (-.2, o - .7), (-.5, o - .7)]
    for a, b in zip(P, P[1:]):
        L(a, b)
    for i, (a, b) in enumerate((((.6, o + .3), (1.3, o + .5)), ((.12, o + .62), (1.2, o + .8)), ((.5, o - .5), (1.3, o - .5)))):
        L(a, b)
        for j in range(2):
            L((b[0] + .06, b[1] - j * .1), (b[0] + .5 - .1 * j, b[1] - j * .1))
    for j in range(7):
        L((-w * .42, o + .6 - j * .16), (-w * .42 + .5 + (j * 37 % 5) * .12, o + .6 - j * .16))


@thing('files')
def files(k, l, w, h):
    """a wall of drawers and boxes, from both sides; a ladder on a rail"""
    turn = w > l
    L, D = (w, l) if turn else (l, w)
    k.push((0, 0, 0), 90 if turn else 0)
    k.box((0, 0, h / 2), (L, D, h), '#6E4A30')
    n, m = int(L / .42), int(h / .34)
    for s in (-1, 1):
        for i in range(n):
            for j in range(m):
                x, z = -L / 2 + L * (i + .5) / n, .1 + (h - .2) * (j + .5) / m
                c = ('#A97C4E', '#9C7146', '#B58856', '#8A6240')[int(k.r.integers(4))]
                k.box((x, s * (D / 2 + .008), z), (L / n - .04, .03, (h - .2) / m - .04), c)
                k.box((x, s * (D / 2 + .026), z + .02), (.14, .008, .07), 'paper')
        k.cyl((-L / 2, s * (D / 2 + .14), h - .15), (L / 2, s * (D / 2 + .14), h - .15), .025, BRASS, n=7)
        for x in np.linspace(-L / 2 + .1, L / 2 - .1, max(2, int(L / 1.2) + 1)):
            k.cyl((x, s * D / 2, h - .15), (x, s * (D / 2 + .14), h - .15), .018, BRASS, n=6)
    k.pop()


@thing('plan_chest')
def plan_chest(k, l, w, h):
    turn = w > l
    L, D = (w, l) if turn else (l, w)
    k.push((0, 0, 0), 90 if turn else 0)
    k.box((0, 0, h / 2), (L, D, h), '#7C4A34')
    k.box((0, 0, h), (L + .06, D + .06, .05), '#A97C4E')
    n = max(1, int(round(L / 1.5)))
    for s in (-1, 1):
        for i in range(n):
            for j in range(5):
                x, z = -L / 2 + L * (i + .5) / n, .1 + (h - .16) * (j + .5) / 5
                k.box((x, s * (D / 2 + .008), z), (L / n - .08, .03, (h - .16) / 5 - .04), '#8C5A40')
                for q in (-.3, .3):
                    k.box((x + q * L / n, s * (D / 2 + .03), z), (.10, .02, .03), BRASS)
    for i in range(3):
        k.cyl((-L * .3, -D * .2 + i * .14, h + .07), (L * .2, -D * .1 + i * .14, h + .07), .045, ('paper', '#6FA8C9', 'paper')[i], n=9)
    k.pop()


@thing('drawing_table')
def drawing_table(k, l, w, h):
    """one stands at -x"""
    for s in (-1, 1):
        k.cyl((.15, s * w * .36, 0), (.05, s * w * .36, h * .72), .04, IRON, n=7)
        k.cyl((-.2, s * w * .36, .03), (.42, s * w * .36, .03), .035, IRON, n=7)
    k.cyl((.05, -w * .36, h * .7), (.05, w * .36, h * .7), .035, BRASS, n=8)
    for s in (-1, 1):                                                         # the board is held by two arms
        k.cyl((.05, s * w * .28, h * .7), (0, s * w * .28, h * .81), .03, IRON, n=7), k.lathe([(.06, -.02), (.06, .02)], BRASS, (.05, s * w * .28, h * .7), 10, (0, 1, 0), 'metal')
    with k.push((0, 0, h * .80), 0, -34):
        k.box((0, 0, 0), (l * .95, w * .9, .05), '#A97C4E')
        k.box((0, 0, .03), (l * .8, w * .76, .01), ('#F1ECDF', '#6FA8C9')[int(k.r.integers(2))], 'cloth')
        for i in range(6):
            k.box((float(k.r.uniform(-.25, .25)), float(k.r.uniform(-.4, .4)), .037), (float(k.r.uniform(.02, .4)), float(k.r.uniform(.02, .5)), .004), '#3E5478')
        k.box((-.1, 0, .045), (.05, w * .86, .02), '#7E5838')
    k.lathe([(.12, 0), (.08, .08), (.02, .1)], '#3F7A4A', (.18, -w * .34, h * 1.25), 12)
    k.cyl((.3, -w * .4, h * .95), (.18, -w * .34, h * 1.3), .012, BRASS, n=5)


@thing('map_table')
def map_table(k, l, w, h):
    turn = w > l
    L, D = (w, l) if turn else (l, w)
    k.push((0, 0, 0), 90 if turn else 0)
    k.rbox((0, 0), (L, D), .2, h - .12, h - .02, '#7C4A34', .03, solid=False)
    k.rbox((0, 0), (L * .8, D * .7), .2, 0, h - .1, '#6E4A30', .02, solid=False)
    k.rbox((0, 0), (L - .2, D - .2), .15, h - .03, h, '#E6D7A6', .005, solid=False, kind='lamp')
    r = np.random.default_rng(5)
    q = np.array([(x, .10 * D * math.sin(x * 1.7) + .06 * D * math.sin(x * 4.1)) for x in np.linspace(-L * .46, L * .46, 30)])
    A = np.column_stack([q, np.full(30, h + .004)])
    B = np.column_stack([q[:, 0], np.full(30, D * .44), np.full(30, h + .004)])
    quads(k, np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1), '#7FB3BF')
    sweep(k, A + [0, 0, .004], .014, '#7E5838', n=5)
    for i in range(9):
        x, y = float(r.uniform(-L * .42, L * .42)), float(r.uniform(-D * .4, D * .4))
        k.cyl((x, y, h), (x, y, h + .12), .008, STEEL, n=4)
        k.box((x + .04, y, h + .1), (.08, .006, .05), (REDS, '#3F7A4A', '#3E5478')[i % 3])
    k.box((L * .30, -D * .3, h + .03), (.24, .10, .06), REDS), k.box((-L * .2, D * .25, h + .03), (.24, .10, .06), REDS)
    k.pop()


@thing('radio_mast')
def radio_mast(k, l, w, h):
    r = min(l, w) * .34
    k.lathe([(r * 1.3, 0), (r * 1.3, .4), (r, .6)], '#4F6B74', n=22, kind='metal')
    k.lathe([(r * .5, .5), (r * .42, h)], IRON, n=16, kind='metal')
    for j, z in enumerate(np.arange(.95, h - .5, .62)):
        k.lathe([(r * .9, 0), (r * .95, .05), (r * .9, .10)], 'bronze', (0, 0, z), 22, kind='metal')
        for i in range(8):
            a = TAU * (i + .5 * (j % 2)) / 8
            c, s = math.cos(a) * r * .78, math.sin(a) * r * .78
            k.lathe([(.07, 0), (.10, .10), (.09, .24), (.03, .32)], '#FFC46B', (c, s, z + .1), 10, kind='lamp')
            k.cyl((c, s, z + .02), (c, s, z + .12), .06, IRON, n=8)
    for i in range(3):
        a = TAU * i / 3
        k.tube([(math.cos(a) * r * 1.2, math.sin(a) * r * 1.2, .3), (math.cos(a) * r * 1.6, math.sin(a) * r * 1.6, 1.4), (math.cos(a) * r * .6, math.sin(a) * r * .6, h)], .035, 'charcoal', 6)


# ---------------------------------------------------------------------------------------------- medicine
@thing('surgery_table')
def surgery_table(k, l, w, h):
    k.lathe([(.34, 0), (.34, .08), (.12, .2), (.12, h * .8)], STEEL, n=16)
    k.rbox((0, 0), (l, w * .75), .25, h - .16, h, '#CFE0D6', .05, solid=False)
    k.rbox((-l * .4, 0), (.34, w * .5), .12, h - .02, h + .08, '#F1ECDF', .04, solid=False)
    z = 3.2                                                                   # the lamp with many arms
    k.cyl((0, 0, z), (0, 0, z + 1.8), .07, STEEL, n=8), k.lathe([(.26, 0), (.26, -.06), (.12, -.16)], STEEL, (0, 0, z + 1.8), 16)
    k.lathe([(.5, 0), (.42, .16), (.1, .22)], '#CFD8D2', (0, 0, z - .2), 22)
    k.lathe([(.02, -.002), (.44, -.005)], '#F4F7E8', (0, 0, z - .2), 22, cap=False, kind='lamp')
    for i in range(6):
        a = TAU * i / 6
        c, s = math.cos(a), math.sin(a)
        sweep(k, [(c * .3, s * .3, z), (c * .9, s * .9, z + .25), (c * 1.1, s * 1.1, z - .3)], .03, STEEL, n=6)
        k.lathe([(.16, 0), (.10, .12), (.03, .15)], '#CFD8D2', (c * 1.1, s * 1.1, z - .42), 12)
        k.lathe([(.02, 0), (.13, -.004)], '#F4F7E8', (c * 1.1, s * 1.1, z - .42), 12, cap=False, kind='lamp')
    k.box((l * .3, w * .8, h * .8), (.6, .4, .04), STEEL, 'metal'), k.cyl((l * .3, w * .8, 0), (l * .3, w * .8, h * .8), .03, STEEL, n=6)
    for i in range(5):
        k.box((l * .3 - .2 + i * .1, w * .8, h * .8 + .03), (.02, .24, .02), TIN, 'metal')


# ---------------------------------------------------------------------------------------------- research, archive, command
@thing('barrel')
def barrel(k, l, w, h):
    """the great barrel, cut open, on trestles"""
    zc = h * .56
    r = min(w * .40, h * .36)
    for x in np.linspace(-l * .38, l * .38, 4):
        for s in (-1, 1):
            k.cyl((x, s * w * .48, 0), (x, s * w * .16, zc - r * .8), .10, '#7E5838', n=8)
        k.box((x, 0, zc - r * .95), (.3, w * .6, .18), '#7E5838')
    n = 9
    for i in range(n):
        a, b = -l / 2 + l * i / n, -l / 2 + l * (i + 1) / n
        cut = 3 <= i <= 5
        rr = r * (1.12 if i in (0, 8) else 1.)
        T = ['#7F8E92', '#74848A', '#8A999C']

        def at(u, q, rr=rr):
            t = np.radians(-52 + q * (284 if cut else 360) + (0 if not cut else 0))
            t = np.radians(150 + q * 240) if cut else q * TAU
            P = np.stack([u, np.cos(t) * rr, zc + np.sin(t) * rr], 1)
            return P, np.stack([np.zeros(len(u)), np.cos(t), np.sin(t)], 1)
        plating(k, at, lines(a, b, .7), np.linspace(0, 1, 17), T, 60 + i, gap=.03, rise=(0, .02, .05), snakes=.4, kind='metal')
        e = np.linspace(0, 1, 17)                                              # the inner skin, seen where it is cut open
        I0, I1 = at(np.full(17, a), e, rr - .10)[0], at(np.full(17, b), e, rr - .10)[0]
        quads(k, np.stack([I0[:-1], I1[:-1], I1[1:], I0[1:]], 1), '#5A5048', 'metal')
        k.ring((a, 0, zc), rr * 1.03, .09, 'bronze', (1, 0, 0), 28, 6)
        if cut:                                                               # inside: coils that glow a little
            for x in np.linspace(a + .2, b - .2, 4):
                k.ring((x, 0, zc), r * .74, .07, ('#A5673A', '#C94F3F')[int(k.r.integers(2))], (1, 0, 0), 22, 6)
            x = (a + b) / 2                                                   # the core and its coils are held from the skin
            for t in (math.radians(210), math.radians(270), math.radians(330)):
                k.cyl((x, 0, zc), (x, math.cos(t) * r, zc + math.sin(t) * r), .05, 'bronze', n=7)
            for t in (math.radians(210), math.radians(330)):
                k.cyl((a, math.cos(t) * r * .74, zc + math.sin(t) * r * .74), (b, math.cos(t) * r * .74, zc + math.sin(t) * r * .74), .05, 'bronze', n=7)
            k.cyl((a, 0, zc), (b, 0, zc), r * .30, '#FF7A33', n=14, kind='lamp')
    k.ring((l / 2, 0, zc), r * 1.12, .14, 'bronze', (1, 0, 0), 28, 7)
    k.lathe([(r * 1.04, 0), (r * 1.02, .03)], SOOT, (l / 2 - .1, 0, zc), 24, (1, 0, 0), 'dark')
    R.ladder(k, (0, -w * .5, 0), h * .75, 0, 14)


@thing('lens_stand')
def lens_stand(k, l, w, h):
    k.lathe([(l * .4, 0), (l * .4, .16), (l * .16, .3), (.09, .4), (.09, h * .5)], IRON, n=20)
    zc = h * .66
    k.ring((0, 0, zc), h * .30, .08, 'bronze', (0, 1, 0), 32, 8)
    k.lathe([(.02, -.14), (h * .18, -.09), (h * .28, 0), (h * .18, .09), (.02, .14)], '#9FD6D0', (0, 0, zc), 28, (0, 1, 0), 'metal')
    k.ring((0, 0, zc), h * .36, .035, STEEL, (1, 0, 0), 32, 6)
    for i in range(5):
        a = TAU * i / 5
        c, s = math.cos(a) * l * .40, math.sin(a) * w * .40
        k.cyl((c, s, 0), (c, s, h * .34), .03, 'bronze', n=6)
        k.lathe([(.02, -.05), (.12, 0), (.02, .05)], ('#C94F3F', '#9FD6D0')[i % 2], (c, s, h * .42), 14, (0, 1, 0), 'metal')
        k.ring((c, s, h * .42), .13, .018, 'bronze', (0, 1, 0), 16, 5)


@thing('round_shelf')
def round_shelf(k, l, w, h):
    """long side along y, books on the side of the middle of the room (-x) and behind"""
    k.box((0, 0, h / 2), (.06, w, h), '#5E2320')
    for s in (-1, 1):
        k.box((0, s * (w / 2 - .04), h / 2), (l, .08, h), '#7C3B2C')
    n = int(h / .46)
    for i in range(n + 1):
        z = h * i / n
        k.box((0, 0, min(max(z, .03), h - .02)), (l, w, .04), '#8C4A36')
        if i == n:
            break
        for s in (-1, 1):
            y = -w / 2 + .12
            while y < w / 2 - .14:
                t = float(k.r.uniform(.05, .13))
                q = float(k.r.uniform(.6, .9)) * (h / n - .05)
                if k.r.random() > .08:
                    k.box((s * l * .25, y + t / 2, z + .03 + q / 2), (l * .36, t - .01, q), ('#A33A2E', '#4A5378', '#C9963F', '#3F7A4A', '#E9DEBE', '#6E4A30', '#7E2B27')[int(k.r.integers(7))])
                    if k.r.random() < .4:
                        k.box((s * (l * .25 + l * .182), y + t / 2, z + .03 + q * .7), (.006, t * .7, .04), BRASS)
                y += t
    k.lathe([(.1, 0), (.12, .1), (.05, .2)], WARM, (-l * .5, 0, h - .2), 10, kind='lamp')


@thing('plans_case')
def plans_case(k, l, w, h):
    """Dragon Fire on red, under glass, lit from inside. Somebody stands at +x and looks along -x"""
    k.lathe([(max(l, w) * .62, 0), (max(l, w) * .62, .1), (max(l, w) * .5, .16)], BRASS, n=8, kind='metal')
    body(k, (0, 0), (l * .72, w * .76), .12, .14, h * .72, '#5E2320', .05)
    k.rbox((0, 0), (l * .92, w * .96), .12, h * .72, h * .80, BRASS, .02, solid=False, kind='metal')
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl((sx * l * .42, sy * w * .44, h * .78), (sx * l * .42, sy * w * .44, h * 1.02), .025, BRASS, n=7)
    for s in (-1, 1):
        k.cyl((-l * .42, s * w * .44, h * 1.02), (l * .42, s * w * .44, h * 1.02), .02, BRASS, n=6)
        k.cyl((s * l * .42, -w * .44, h * 1.02), (s * l * .42, w * .44, h * 1.02), .02, BRASS, n=6)
    k.box((0, 0, h * .81), (l * .8, w * .84, .02), '#B7302A', 'cloth')
    for s in (-1, 1):
        k.box((s * l * .39, 0, h * .84), (.03, w * .8, .03), WARM)
    for y in (-w * .46, w * .46):
        k.lathe([(.05, 0), (.03, .2), (.05, .3), (.09, .36), (.03, .44)], BRASS, (0, y, h * .8), 12, kind='metal')


@thing('lion')
def lion(k, l, w, h):
    """a lion of brass, lying, looking along +x"""
    k.box((0, 0, .3), (l, w, .6), '#CDC1AB')
    k.box((0, 0, .62), (l * .92, w * .84, .06), BRASS)
    t = np.linspace(0, 1, 8)
    sweep(k, [(-l * .40 + l * .56 * q, 0, .95 + .34 * q * q) for q in t], .26 + .16 * np.sin(t * PI), BRASS, up=(0, 1, 0), n=12, kind='metal')
    k.ball((l * .24, 0, 1.55), .42, BRASS, 16, 10, 'metal')
    for i in range(12):
        a = TAU * i / 12
        sweep(k, [(l * .22, math.cos(a) * .30, 1.55 + math.sin(a) * .30), (l * .14, math.cos(a) * .52, 1.55 + math.sin(a) * .52)], [.13, .04], '#93723A', n=6, kind='metal')
    k.ball((l * .37, 0, 1.45), .20, BRASS, 12, 8, 'metal')
    for s in (-1, 1):
        sweep(k, [(l * .12, s * .26, 1.1), (l * .20, s * .32, .78), (l * .46, s * .32, .72)], [.17, .13, .11], BRASS, n=9, kind='metal')
        sweep(k, [(-l * .30, s * .26, 1.0), (-l * .18, s * .42, .8), (-l * .06, s * .42, .72)], [.22, .15, .10], BRASS, n=9, kind='metal')
        k.ball((l * .40, s * .12, 1.60), .035, REDS, 8, 6, 'lamp')
    sweep(k, [(-l * .42, 0, 1.0), (-l * .48, .2, .8), (-l * .36, .46, .7), (-l * .16, .54, .72)], [.05, .045, .04, .09], BRASS, n=7, kind='metal')


@thing('dais')
def dais(k, l, w, h):
    for i in range(3):
        q = 1 - i * .16
        k.rbox((0, 0), (l * q, w * q), .8 * q, h * i / 3, h * (i + 1) / 3, ('#4A4148', '#7E2B27', '#8A322C')[i], .02, solid=False, kind='paint')
        k.rbox((0, 0), (l * q + .02, w * q + .02), .8 * q, h * (i + 1) / 3 - .06, h * (i + 1) / 3 - .03, BRASS, 0, solid=False, kind='metal')


@thing('throne')
def throne(k, l, w, h):
    """looks along +x"""
    k.lathe([(.5, -.26), (.5, .08), (.18, .2), (.18, .36), (.30, .44)], BRASS, n=16, kind='metal')
    k.rbox((0, 0), (l * .66, w * .62), .15, .4, .56, '#7E2B27', .05, solid=False)
    t = np.linspace(-1, 1, 11)
    for i in range(7):
        a = math.radians(-54 + 18 * i)
        sweep(k, [(-l * .30, math.sin(a) * .24, .5), (-l * .36, math.sin(a) * .46, 1.2), (-l * .32, math.sin(a) * .56, h - .1 - .5 * abs(math.sin(a)))], [.07, .085, .03], BONE, n=7)
    k.rbox((-l * .30, 0), (.12, w * .46), .05, .56, 1.5, '#8A322C', .05, solid=False)
    for s in (-1, 1):
        for x in (-l * .26, l * .14):
            k.cyl((x, s * w * .28, .50), (x, s * w * .37, .91), .035, BRASS, n=7)
        sweep(k, [(-l * .3, s * w * .36, .9), (l * .1, s * w * .38, .92), (l * .30, s * w * .36, .82)], [.07, .08, .06], BRASS, n=8, kind='metal')
        for j in range(3):
            k.lathe([(.03, 0), (.03, .03)], (WARM, REDS, '#7FD0B8')[j], (l * .1 - j * .1, s * w * .38, .99), 8, kind='lamp')


@thing('globe')
def globe(k, l, w, h):
    r = min(l, w) * .40
    zc = h - r - .06
    for i in range(3):
        a = TAU * i / 3
        sweep(k, [(math.cos(a) * r * .8, math.sin(a) * r * .8, 0), (math.cos(a) * r * .3, math.sin(a) * r * .3, zc * .4), (math.cos(a) * r * 1.1, math.sin(a) * r * 1.1, zc)], .035, '#7E5838', n=7)
    k.ball((0, 0, zc), r, '#6E9BAE', 24, 16)
    g = np.random.default_rng(4)
    for i in range(16):
        a, b = g.uniform(0, TAU), g.uniform(-.9, .9)
        d = V(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
        k.lathe([(r * g.uniform(.12, .30), 0), (.02, r * .03)], ('#C9A25A', '#8E9B5A')[i % 2], tuple(V(0, 0, zc) + d * r * .985), 9, tuple(d))
    k.ring((0, 0, zc), r * 1.1, .03, BRASS, (0, 0, 1), 32, 6, 'metal')
    k.ring((0, 0, zc), r * 1.07, .025, BRASS, (.3, 1, 0), 32, 6, 'metal')


@thing('old_machine')
def old_machine(k, l, w, h):
    """a machine of the first war: a barrel on two short legs, a slit to see through"""
    k.rbox((0, 0), (l, w), .4, 0, .25, '#4A4148', .05, solid=False)
    z = .25
    for s in (-1, 1):
        sweep(k, [(0, s * .85, h * .46), (.25, s * 1.05, h * .30), (-.1, s * 1.05, z + .2)], [.30, .26, .2], '#8A6A4C', n=10, kind='metal')
        k.rbox((.1, s * 1.05), (1.3, .7), .15, z, z + .28, '#6A4E40', .06, solid=False, kind='metal')
        sweep(k, [(0, s * 1.15, h * .72), (.3, s * 1.45, h * .56), (1.0, s * 1.4, h * .46)], [.26, .22, .17], '#8A6A4C', n=10, kind='metal')
        k.ball((0, s * 1.12, h * .72), .36, 'bronze', 14, 8)
    k.lathe([(.7, 0), (1.05, .3), (1.15, 1.2), (1.0, 1.9), (.55, 2.25), (.05, 2.35)], '#7A5A44', (0, 0, h * .42), 24, kind='metal')
    for zz in (.35, 1.1, 1.8):
        k.ring((0, 0, h * .42 + zz), 1.13 if zz < 1.5 else 1.03, .06, 'bronze', n=28, m=6)
    k.box((1.02, 0, h * .42 + 1.5), (.14, .8, .14), SOOT, 'dark')
    k.cyl((.9, 1.4, h * .46), (2.2, 1.4, h * .44), .10, STEEL, n=10)
    k.lathe([(.18, 0), (.18, .4), (.10, .5)], IRON, (1.0, -1.4, h * .46), 10, (1, 0, 0), 'metal')
    k.cyl((-.8, .4, h * .8), (-.9, .4, h * 1.0), .12, IRON, n=10)
    k.box((l * .5 + .01, 0, .16), (.02, .7, .12), BRASS)


@thing('machine_model')
def machine_model(k, l, w, h):
    k.push((0, 0, 0))
    k.lathe([(1.2, 0), (1.2, .3), (1.0, .4)], '#7C4A34', n=22)
    for s in (-1, 1):
        sweep(k, [(0, s * .3, h * .52), (.12, s * .42, h * .32), (-.05, s * .42, .5)], [.17, .15, .13], '#DAD2BC', n=9)
        k.rbox((.06, s * .42), (.6, .3), .08, .4, .52, STEEL, .03, solid=False)
        sweep(k, [(0, s * .52, h * .80), (.05, s * .72, h * .64), (.35, s * .7, h * .52)], [.15, .12, .09], '#DAD2BC', n=9)
        k.ball((0, s * .52, h * .82), .2, REDS, 12, 8)
    k.rbox((0, 0), (.6, .9), .2, h * .56, h * .86, '#DAD2BC', .12, solid=False)
    k.rbox((0, 0), (.42, .80), .12, h * .46, h * .60, STEEL, .05, solid=False)            # its hips, so that the body rests on the legs
    k.box((.31, 0, h * .72), (.05, .4, .3), '#3E5478')
    k.lathe([(.14, 0), (.17, .14), (.1, .28), (.02, .32)], '#DAD2BC', (0, 0, h * .87), 14)
    k.box((.14, 0, h * .92), (.06, .2, .05), '#7FD0B8', 'lamp')
    k.pop()


@thing('banner', solid=False)
def banner(k, l, w, h):
    """hangs down a wall behind it (+y)"""
    z = 5.0
    c = ('#3F7A4A', '#A33A2E', '#3E5478')[int(k.r.integers(3))]
    k.cyl((-l / 2 - .1, -.06, z), (l / 2 + .1, -.06, z), .04, BRASS, n=8)
    P = [(-l / 2, -.08, z), (-l / 2, -.08, z - h + .5), (0, -.08, z - h), (l / 2, -.08, z - h + .5), (l / 2, -.08, z)]
    k.add(P, [(0, 1, 2, 3, 4)], c, 'cloth')
    arms(k, lambda u, v, e: (u, -.084 - e, z - h * .42 + v), (0, 0), l * .44, e=.004)
    k.box((0, -.09, z - h * .74), (l * .7, .012, .1), 'cream', 'cloth'), k.box((0, -.09, z - .3), (l * .9, .012, .08), '#D9A93A', 'cloth')
    for q in (-1, 1):
        k.ball((q * (l / 2 + .12), -.06, z), .07, BRASS, 10, 6), k.cyl((q * l * .40, -.06, z), (q * l * .40, .55, z), .025, BRASS, n=7)      # held from the wall


@thing('case')
def case(k, l, w, h):
    k.box((0, 0, h * .36), (l, w, h * .72), '#7C4A34')
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * (l / 2 - .02), sy * (w / 2 - .02), h * .88), (.04, .04, h * .34), BRASS, 'metal')
    k.box((0, 0, h * 1.04), (l, w, .03), BRASS, 'metal') if False else None
    for s in (-1, 1):
        k.box((0, s * (w / 2 - .02), h * 1.04), (l, .04, .03), BRASS, 'metal'), k.box((s * (l / 2 - .02), 0, h * 1.04), (.04, w, .03), BRASS, 'metal')
    k.box((0, 0, h * .73), (l * .94, w * .9, .02), '#A33A2E', 'cloth')
    u = int(k.r.integers(3))
    if u == 0:
        R.helmet(k, (-l * .25, 0, h * .74), .34, '#93804E'), k.box((l * .15, 0, h * .77), (l * .5, .06, .05), STEEL, 'metal')
    elif u == 1:
        for i in range(4):
            k.lathe([(.09, 0), (.09, .02)], (BRASS, TIN, REDS, BRASS)[i], (-l * .35 + i * l * .23, 0, h * .75), 12)
    else:
        sweep(k, [(-l * .4, -.1, h * .77), (0, .05, h * .77), (l * .4, .15, h * .77)], [.02, .03, .015], STEEL, n=6), k.ball((-l * .4, -.1, h * .78), .05, BRASS, 8, 6)


# ---------------------------------------------------------------------------------------------- comfort
@thing('round_table')
def round_table(k, l, w, h):
    r = l / 2
    k.lathe([(.3, 0), (.3, .05), (.06, .12), (.06, h - .04)], '#7E5838', n=14)
    k.lathe([(r, 0), (r, .04)], '#7C4A34', (0, 0, h - .05), 24)
    n = 32
    th = np.arange(n) * TAU / n
    rr = r * (1.02 + .02 * np.cos(th * 8))
    P = np.concatenate([np.column_stack([np.cos(th) * r * .98, np.sin(th) * r * .98, np.full(n, h)]), np.column_stack([np.cos(th) * rr, np.sin(th) * rr, h - .22 - .03 * np.cos(th * 8)])])
    k.add(P, [tuple(range(n))] + [(n + i, n + (i + 1) % n, (i + 1) % n, i) for i in range(n)], '#F1ECDF', 'cloth')
    for a in (.35, .35 + PI):
        R.plate(k, (math.cos(a) * r * .6, math.sin(a) * r * .6, h + .012), .13, 'cream', BRASS, (0, 0, 1))
        k.lathe([(.03, 0), (.008, .02), (.008, .1), (.035, .14), (.04, .2)], '#CFE0D6', (math.cos(a + .5) * r * .6, math.sin(a + .5) * r * .6, h), 9)
    k.lathe([(.05, 0), (.07, .1), (.03, .2), (.05, .25)], '#4A5378', (0, 0, h), 12)
    for i in range(5):
        a = TAU * i / 5
        k.cyl((0, 0, h + .2), (math.cos(a) * .1, math.sin(a) * .1, h + .42), .006, 'leaf', n=4)
        k.ball((math.cos(a) * .1, math.sin(a) * .1, h + .43), .035, ('#D9573A', '#E9DEBE')[i % 2], 8, 5)


@thing('gramophone')
def gramophone(k, l, w, h):
    legs(k, l * .7, w * .7, h * .5, '#7E5838', .05)
    k.rbox((0, 0), (l * .75, w * .75), .05, h * .46, h * .62, '#7C4A34', .02, solid=False)
    k.lathe([(.22, 0), (.22, .015)], '#2B2A30', (0, 0, h * .63), 20)
    k.lathe([(.07, .016), (.07, .02)], REDS, (0, 0, h * .63), 12)
    sweep(k, [(-.24, 0, h * .62), (-.26, 0, h * .80), (-.10, 0, h * .92)], [.02, .03, .05], BRASS, n=8, kind='metal')
    a = V(.75, 0, .5)
    k.lathe([(.05, 0), (.08, .12), (.16, .28), (.34, .42), (.33, .43), (.14, .30), (.03, .1)], BRASS, (-.12, 0, h * .90), 18, tuple(a), 'metal', cap=False)


@thing('palm')
def palm(k, l, w, h):
    k.lathe([(.34, 0), (.44, .5), (.48, .56), (.40, .56), (.38, .48)], '#C07A4C', n=18)
    k.lathe([(.39, .46), (.02, .48)], '#5C4A40', n=16, cap=False)
    t = np.linspace(0, 1, 6)
    sweep(k, [(.12 * q * q, 0, .46 + (h * .55) * q) for q in t], .09 - .03 * t, 'trunk', n=8)
    for i in range(9):
        a = TAU * i / 9 + .2
        c, s = math.cos(a), math.sin(a)
        for j in range(5):
            u, v = j / 5, (j + 1) / 5
            f = lambda q: V(.12 + c * 1.05 * q, s * 1.05 * q, .46 + h * .55 + .55 * math.sin(q * 2.2) - .55 * q * q)
            p, q = f(u), f(v)
            n = V(-s, c, 0)
            wa, wb = .16 * math.sin(max(u, .08) * PI) + .02, .16 * math.sin(min(v, .97) * PI) + .02
            Q = np.array([[p - n * wa - [0, 0, .05], q - n * wb - [0, 0, .05], q, p], [p, q, q + n * wb - [0, 0, .05], p + n * wa - [0, 0, .05]]])
            quads(k, Q, 'leaf' if i % 2 else 'leaf2', 'leaf'), quads(k, Q[:, ::-1] - [0, 0, .004], 'leaf', 'leaf')


@thing('deck_chair', solid=False)
def deck_chair(k, l, w, h):
    """looks along +x"""
    for s in (-1, 1):
        k.cyl((-l * .45, s * w * .45, 1.0), (l * .40, s * w * .45, .05), .025, '#A97C4E', n=6)
        k.cyl((-l * .40, s * w * .42, .05), (l * .30, s * w * .42, .56), .025, '#A97C4E', n=6)
    k.sheet(((-l * .44, -w * .42, .98), (-l * .44, w * .42, .98)), ((l * .28, -w * .42, .5), (l * .28, w * .42, .5)), ('#A33A2E', '#3F7A4A', '#4A5378')[int(k.r.integers(3))], 6, .16, 'cloth', .02)
    k.block((0, 0, .25), (l * .9, w, .5))


@thing('telescope')
def telescope(k, l, w, h):
    """looks along +x"""
    for i in range(3):
        a = TAU * i / 3 + .4
        k.cyl((math.cos(a) * .5, math.sin(a) * .5, 0), (0, 0, h * .66), .035, '#7E5838', n=7)
    k.ball((0, 0, h * .70), .10, BRASS, 12, 8, 'metal')
    a = V(1, 0, .28)
    a = a / np.linalg.norm(a)
    o = V(0, 0, h * .78)
    k.lathe([(.05, -.75), (.05, -.45), (.08, -.45), (.08, .1), (.115, .1), (.115, .75), (.135, .75), (.135, .82)], BRASS, tuple(o), 16, tuple(a), 'metal')
    k.lathe([(.11, 0), (.02, .03)], '#9FD6D0', tuple(o + a * .80), 14, tuple(a), 'metal', cap=False)
    k.ring(tuple(o - a * .2 + V(0, -.16, 0)), .08, .014, REDS, (0, 1, 0), 12, 5)


@thing('mat', solid=False)
def mat(k, l, w, h):
    U, T = np.linspace(-l / 2, l / 2, 8), np.linspace(-w / 2, w / 2, 7)
    for i in range(7):
        for j in range(6):
            k.box(((U[i] + U[i + 1]) / 2, (T[j] + T[j + 1]) / 2, h / 2), (l / 7 - .03, w / 6 - .03, h), ('#6F7A55', '#7A855E', '#66714E')[(i * 3 + j * 5) % 3], 'cloth')
    n = 40
    a = np.linspace(0, TAU, n)
    A, B = np.column_stack([np.cos(a) * w * .36, np.sin(a) * w * .36, np.full(n, h + .006)]), np.column_stack([np.cos(a) * w * .34, np.sin(a) * w * .34, np.full(n, h + .006)])
    quads(k, np.stack([B[:-1], A[:-1], A[1:], B[1:]], 1), 'cream', 'cloth')


# ---------------------------------------------------------------------------------------------- above
@thing('mast')
def mast(k, l, w, h):
    t = np.linspace(0, 1, 8)
    sweep(k, [(0, 0, h * q) for q in t], .20 - .13 * t, BONE, up=(1, 0, 0), n=9)
    for z in (h * .55, h * .75):
        k.cyl((-.7, 0, z), (.7, 0, z), .03, 'bronze', n=6)
    k.lathe([(.16, 0), (.2, .12), (.12, .3), (.02, .34)], WARM, (0, 0, h), 12, kind='lamp')
    k.lathe([(.36, 0), (.36, .2), (.24, .3)], IRON, n=12)


@thing('railing')
def railing(k, l, w, h):
    for x in np.linspace(-l / 2, l / 2, max(3, int(l / 1.6))):
        sweep(k, [(x, 0, 0), (x, .05, h * .5), (x, 0, h)], [.06, .045, .04], BONE, n=6)
    for z in (h, h * .55):
        k.cyl((-l / 2, 0, z), (l / 2, 0, z), .04, 'bronze', n=7)


@thing('chest')
def chest(k, l, w, h):
    """a strong box with a lid; one opens it from +x. l is how deep it is, w how wide"""
    c = ('#6F7A55', '#7C4A34', '#5F7386')[int(k.r.integers(3))]
    k.rbox((0, 0), (l, w), .04, .04, h * .62, c, .01, solid=False)
    n = 7
    a = np.linspace(0, PI, n)
    P = [(-math.cos(q) * l / 2, y, h * .64 + math.sin(q) * h * .34) for y in (-w / 2, w / 2) for q in a]
    k.add(P, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]], c)
    for y in (-w * .34, w * .34):
        k.box((l / 2 + .005, y, h * .33), (.03, .09, h * .6), 'bronze')
        Q = [(-math.cos(q) * (l / 2 + .012), y + e, h * .64 + math.sin(q) * (h * .34 + .012)) for e in (-.045, .045) for q in a]
        k.add(Q, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], 'bronze')
    k.box((l / 2 + .02, 0, h * .60), (.05, .16, .16), BRASS, 'metal')
    k.lathe([(.022, 0), (.022, .01)], SOOT, (l / 2 + .045, 0, h * .59), 8, (1, 0, 0), 'dark')
    k.box((l / 2 + .03, 0, h * .60 + .1), (.02, .05, .03), WARM)
    for s in (-1, 1):
        k.ring((0, s * (w / 2 + .02), h * .42), .07, .014, 'bronze', (0, 1, 0), 12, 5, arc=(180, 360))
