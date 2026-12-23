"""What stands inside the places one can walk into or look into: shelves, wares, tools and furniture, and the rooms of the open shops.
x runs along the front, y goes into the room, z is the floor's height. Small things carry no blocks of their own; the furniture under them does."""
from citykit import *

CLAY = ('clay', 'clay2', 'cream', 'teal', 'ochre', 'indigo')
CLOTH = ('red', 'ochre', 'indigo', 'rose', 'teal', 'cream', 'plum')
FOOD = ('fruit', 'melon', 'plum', 'red', 'ochre')
METAL = ('steel', 'bronze', 'charcoal', 'rust')


def pick(k, L):
    return L[int(k.r.integers(len(L)))]


# ---- wares
POTS = (([(.55, 0), (.95, .55), (1, .95), (.72, 1.5), (.42, 1.8), (.42, 2.05), (.58, 2.2), (.44, 2.2), (.36, 2.0)], .95),            # a jar
        ([(.42, 0), (.62, .5), (.56, 1.3), (.26, 2.1), (.22, 2.7), (.34, 2.9), (.24, 2.9), (.16, 2.6)], .60),                       # a bottle
        ([(.4, 0), (.5, .1), (.9, .55), (1.05, .95), (.96, .95), (.8, .55), (.3, .2)], 1.0),                                       # a bowl
        ([(.6, 0), (.8, .3), (.86, 1.2), (.7, 1.45), (.78, 1.5), (.5, 1.75), (.14, 1.85), (.16, 2.05), (.02, 2.1)], .86),            # a pot with a lid
        ([(.45, 0), (.6, .9), (.95, 1.9), (.86, 2.6), (.5, 3.0), (.6, 3.25), (.46, 3.25), (.36, 3.0)], .95))                        # a tall vase


def pot(k, o, s, paint, shape=0, band=None):
    P, r = POTS[shape]
    k.lathe([(a * s, b * s) for a, b in P], paint, o, 16, kind='goods', cap=True)
    if band:
        i = 1
        a, b = P[i], P[i + 1]
        at = lambda t: ((a[0] + (b[0] - a[0]) * t) * s + .004, (a[1] + (b[1] - a[1]) * t) * s)
        k.lathe([at(.25), at(.75)], band, o, 16, kind='goods', cap=False)


def plate(k, c, r, paint, ring_, axis=(0, -1, 0)):
    a = V(*axis)
    k.lathe([(r * .55, 0), (r, .035), (r, .05), (r * .62, .022), (.004, .022)], paint, c, 18, axis, 'goods')
    k.lathe([(r * .80, .042), (r * .70, .034)], ring_, c, 18, axis, 'goods', cap=False), k.lathe([(r * .3, .032), (.003, .032)], ring_, c, 12, axis, 'goods', cap=False)


def bolt(k, c, r, L, paint, core='cream', axis=(1, 0, 0)):
    """a roll of cloth lying along an axis"""
    a, c = V(*axis), V(*c)
    k.lathe([(r, 0), (r, L)], paint, c - a * L / 2, 14, axis, 'goods'), k.lathe([(r * .3, 0), (r * .3, L + .06)], 'wood2', c - a * (L / 2 + .03), 8, axis)
    k.lathe([(r * 1.015, L * .08), (r * 1.015, L * .15)], core, c - a * L / 2, 14, axis, 'goods', cap=False), k.lathe([(r * 1.015, L * .85), (r * 1.015, L * .92)], core, c - a * L / 2, 14, axis, 'goods', cap=False)


def folded(k, o, w, d, n, paints):
    x, y, z = o
    for i in range(n):
        h = .05 + .02 * k.r.random()
        k.box((x + k.r.uniform(-.012, .012), y, z + h / 2), (w * k.r.uniform(.93, 1), d, h * .94), paints[i % len(paints)], 'goods')
        z += h
    return z


def heap(k, o, r, paint, s=.07, n=3):
    """fruit piled in rings"""
    x, y, z = o
    for j in range(n):
        m = max(1, int(TAU * r * (1 - j / n) / (s * 2.1))) if r * (1 - j / n) > s else 1
        for i in range(m):
            a = TAU * i / m + j
            q = r * (1 - j / n) - s * .5 if m > 1 else 0
            k.ball((x + math.cos(a) * q, y + math.sin(a) * q, z + s * .7 + j * s * 1.35), s * k.r.uniform(.9, 1.06), paint, 9, 6, 'goods')
    k.lathe([(r * .9, 0), (r * .45, s * n)], paint, o, 9, kind='goods')


def basket(k, o, r, h, paint='ochre', fill=None):
    x, y, z = o
    k.lathe([(r * .74, 0), (r * .96, h * .9), (r * 1.04, h * .92), (r * 1.04, h), (r * .92, h), (r * .88, h * .8), (.01, h * .78)], 'wood2', o, 16)
    for q in (.25, .5, .75):
        k.lathe([(r * (.74 + .22 * q) + .012, h * q - .02), (r * (.74 + .22 * q) + .012, h * q + .02)], 'wood', o, 16, cap=False)
    if fill:
        heap(k, (x, y, z + h * .8), r * .85, fill, min(.085, r * .3))


def sack(k, o, r, h, fill):
    x, y, z = o
    k.lathe([(r * .8, 0), (r * 1.05, h * .25), (r, h * .7), (r * .86, h * .86), (r * 1.02, h * .94), (r * 1.0, h), (r * .84, h * .97), (r * .82, h * .9)], 'cloth2', o, 14, kind='goods', cap=False)
    k.lathe([(r * .84, h * .88), (r * .5, h * 1.02), (.01, h * 1.10)], fill, o, 14, kind='goods', cap=False)


def barrel(k, o, r, h, paint='wood', lid=True, tap=False):
    k.lathe([(r * .82, 0), (r * .96, h * .25), (r, h * .5), (r * .96, h * .75), (r * .82, h), (r * .74, h), (r * .74, h * .95), (.01, h * .95)], paint, o, 16)
    for q, e in ((.08, .86), (.3, .985), (.7, .985), (.92, .86)):
        k.lathe([(r * e + .012, h * q - .025), (r * e + .012, h * q + .025)], 'charcoal', o, 16, cap=False)
    if tap:
        x, y, z = o
        k.cyl((x, y - r, z + h * .2), (x, y - r - .13, z + h * .2), .025, 'bronze', n=6), k.cyl((x, y - r - .1, z + h * .2), (x, y - r - .1, z + h * .2 + .1), .015, 'bronze', n=5)


def tray(k, o, w, d, paint='wood2', fill=None, s=.065):
    """a shallow open crate, with fruit in rows"""
    x, y, z = o
    k.box((x, y, z + .02), (w, d, .04), paint)
    for a in (-1, 1):
        k.box((x + a * (w / 2 - .012), y, z + .08), (.025, d, .16), paint), k.box((x, y + a * (d / 2 - .012), z + .08), (w, .025, .16), paint)
    if fill:
        for i in range(max(1, int(w / (s * 2.05)))):
            for j in range(max(1, int(d / (s * 2.05)))):
                k.ball((x - w / 2 + s * 1.2 + i * s * 2.05, y - d / 2 + s * 1.2 + j * s * 2.05, z + .10 + k.r.uniform(0, .035)), s, fill, 9, 6, 'goods')


def loaf(k, o, s, yaw=0):
    with k.push(o, yaw):
        k.lathe([(math.cos(q) * s * .42, math.sin(q) * s) for q in np.linspace(-PI / 2, PI / 2, 8)], 'wood2', (0, 0, s * .3), 10, (1, 0, 0), 'goods', cap=False)
        for i in (-.4, 0, .4):
            k.box((i * s, 0, s * .68), (.05 * s, s * .5, .06 * s), 'cream', 'goods', R=rot(25))


def cheese(k, o, r, h, paint='ochre'):
    k.lathe([(r * .94, 0), (r, h * .2), (r, h * .8), (r * .94, h)], paint, o, 16, kind='goods')


def strand(k, c, n, s, paint, stalk='leaf2', L=None):
    """garlic, peppers or onions on a string, hanging down from c"""
    x, y, z = c
    L = L or n * s * .9
    k.cyl(c, (x, y, z - L), .008, 'wood', n=4)
    for i in range(n):
        a = i * 2.4
        k.ball((x + math.cos(a) * s * .7, y + math.sin(a) * s * .7, z - .06 - (L - .06) * i / n), s, paint, 8, 6, 'goods', 1.25)


def sausages(k, c, n=3):
    x, y, z = c
    for i in range(n):
        for j in range(2):
            k.lathe([(math.cos(q) * .034, math.sin(q) * .13) for q in np.linspace(-PI / 2, PI / 2, 7)], ('red', 'clay2')[(i + j) % 2], (x + j * .09, y, z - .14 - i * .27), 8, kind='goods', cap=False)
    k.cyl(c, (x, y, z - n * .27), .007, 'charcoal', n=3)


def ham(k, c):
    x, y, z = c
    k.lathe([(.02, 0), (.12, .06), (.15, .2), (.10, .42), (.035, .56), (.045, .62)], 'clay2', (x, y, z - .72), 12, kind='goods'), k.cyl((x, y, z - .1), c, .008, 'charcoal', n=4)


def herbs(k, c, paint='leaf2'):
    x, y, z = c
    k.cyl(c, (x, y, z - .12), .008, 'wood', n=4), k.lathe([(.025, 0), (.03, -.05), (.10, -.30), (.05, -.40), (.01, -.42)][::-1], paint, (x, y, z - .10), 9, kind='goods')


def spice(k, o, r, paint):
    """a cone of spice in a bowl"""
    pot(k, o, r, 'cream', 2), k.lathe([(r * .86, r * .75), (r * .4, r * 1.35), (.005, r * 1.85)], paint, o, 14, kind='goods', cap=False)


def gear(k, c, r, t, paint, axis=(0, -1, 0), teeth=10):
    u, v, a = frame(axis)
    c = V(*c)
    P = []
    for i in range(teeth):
        for q, e in ((0, .80), (.22, .80), (.30, 1.), (.62, 1.), (.72, .80)):
            th = TAU * (i + q) / teeth
            P.append(c + (u * math.cos(th) + v * math.sin(th)) * r * e)
    P = np.array(P)
    m = len(P)
    k.add(np.concatenate([P, P + a * t]), [tuple(range(m))[::-1], tuple(m + i for i in range(m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], paint)
    k.lathe([(r * .28, 0), (r * .28, t + .03), (r * .12, t + .03), (r * .12, t + .005), (.003, t + .005)], 'charcoal', c, 12, axis)


def spring(k, o, r, h, paint='steel', turns=5):
    x, y, z = o
    for i in range(turns):
        k.ring((x, y, z + h * (i + .5) / turns), r, r * .17, paint, (.12, 0, 1), 12, 5)


def gauge(k, c, r, axis=(0, -1, 0), paint='bronze'):
    c, a = V(*c), V(*axis)
    k.lathe([(r, 0), (r, .06), (r * .84, .07), (r * .84, .05), (.004, .05)], paint, c, 16, axis), k.lathe([(r * .82, .055), (.004, .055)], 'cream', c, 16, axis, cap=False)
    u, v, _ = frame(axis)
    k.cyl(c + a * .062, c + a * .062 + (u + v * .7) * r * .55, .008, 'red', n=4)


def helmet(k, o, s, paint):
    """a flyer's helmet with goggles"""
    x, y, z = o
    k.lathe([(s, 0), (s * 1.04, s * .4), (s * .95, s * .95), (s * .6, s * 1.4), (.01, s * 1.55)], paint, o, 16, kind='goods')
    k.lathe([(s * 1.06, s * .45), (s * 1.08, s * .62)], 'charcoal', o, 16, cap=False)
    for a in (-1, 1):
        k.lathe([(s * .34, 0), (s * .34, s * .18), (s * .25, s * .2)], 'bronze', (x + a * s * .4, y - s * .86, z + s * .55), 12, (a * .25, -1, 0)), k.lathe([(s * .26, s * .185), (.003, s * .185)], 'glass', (x + a * s * .4, y - s * .86, z + s * .55), 12, (a * .25, -1, 0), 'paint', cap=False)


def oilcan(k, o, s, paint='red'):
    x, y, z = o
    k.lathe([(s, 0), (s, s * 1.2), (s * .3, s * 2.0), (s * .2, s * 2.2)], paint, o, 12), k.cyl((x, y, z + s * 2.1), (x + s * 1.6, y, z + s * 3.1), s * .1, 'bronze', s * .05, 6), k.ring((x - s * .9, y, z + s * 1.2), s * .55, s * .09, 'charcoal', (0, 1, 0), 12, 5)


def tin(k, o, r, h, paint, band='cream'):
    k.lathe([(r, 0), (r, h), (r * .9, h + .01), (r * .5, h + .01)], paint, o, 12), k.lathe([(r + .004, h * .3), (r + .004, h * .7)], band, o, 12, cap=False)


def tools(k, c, w, h):
    """a board of tools on a wall, seen from -y"""
    x, y, z = c
    k.box(c, (w, .04, h), 'green'), k.box((x, y - .01, z + h / 2 + .03), (w + .1, .08, .06), 'wood'), k.box((x, y - .01, z - h / 2 - .03), (w + .1, .08, .06), 'wood')
    n = int(w / .22)
    for i in range(n):
        q = x - w / 2 + w * (i + .5) / n
        y1, t = y - .05, z + h * .34
        s = i % 6
        if s == 0:                                                          # a spanner
            k.box((q, y1, t - .22), (.035, .02, .40), 'steel'), k.ring((q, y1, t), .045, .016, 'steel', (0, 1, 0), 10, 5), k.ring((q, y1, t - .45), .05, .017, 'steel', (0, 1, 0), 8, 5, arc=(100, 380))
        elif s == 1:                                                        # a hammer
            k.cyl((q, y1, t - .5), (q, y1, t), .016, 'wood2', n=6), k.box((q, y1, t), (.16, .05, .055), 'charcoal')
        elif s == 2:                                                        # a saw
            k.box((q, y1, t - .28), (.09, .008, .42), 'steel', R=rot(0, 0, 0)), k.box((q, y1, t), (.11, .03, .12), 'wood')
        elif s == 3:                                                        # a screwdriver and a chisel
            for e in (-.04, .05):
                k.cyl((q + e, y1, t - .11), (q + e, y1, t), .02, 'red' if e < 0 else 'ochre', n=7), k.cyl((q + e, y1, t - .30), (q + e, y1, t - .1), .008, 'steel', n=5)
        elif s == 4:                                                        # a coil of wire
            k.ring((q, y1, t - .08), .085, .022, 'bronze', (0, 1, 0), 16, 6), k.ring((q, y1 - .03, t - .09), .075, .018, 'rust', (0, 1, 0), 16, 6)
        else:                                                               # tongs
            for e in (-1, 1):
                k.cyl((q, y1, t - .12), (q + e * .05, y1, t - .45), .012, 'red', n=5), k.cyl((q, y1, t - .12), (q + e * .035, y1, t + .02), .013, 'steel', n=5)
        if i % 2 == 0:
            gear(k, (q, y - .03, z - h * .30), .07 + .025 * (i % 3), .03, pick(k, METAL), teeth=9)


# ---- furniture
def shelves(k, x0, x1, y, z, h, n, fill, depth=.42, paint='wood', back='wood2', solid=True, crown=True):
    """a set of shelves against a wall at y (its back), open towards -y. fill(k, x0, x1, y, z, room, row) lays the wares"""
    c, w = (x0 + x1) / 2, x1 - x0
    k.box((c, y - .02, z + h / 2), (w, .04, h), back)
    m = max(1, int(round(w / 1.5)))
    for i in range(m + 1):
        k.box((x0 + w * i / m, y - depth / 2, z + h / 2), (.07, depth, h), paint)
    k.box((c, y - depth / 2, z + .06), (w, depth, .12), paint)
    if crown:
        k.box((c, y - depth / 2 - .03, z + h + .04), (w + .14, depth + .08, .09), paint), k.box((c, y - depth / 2 - .02, z + h - .04), (w + .05, depth + .03, .05), 'bronze')
    for j in range(n):
        q = z + .12 + (h - .16) * j / n
        if j:
            k.box((c, y - depth / 2, q - .02), (w, depth - .02, .045), paint)
        for i in range(m):
            fill(k, x0 + w * i / m + .07, x0 + w * (i + 1) / m - .07, y - depth * .52, q + .005, (h - .16) / n - .06, j)
    if solid:
        k.block((c, y - depth / 2, z + h / 2), (w + .06, depth, h))


def row(put, step, skip=.08):
    """fills a shelf with things side by side; put(k, x, y, z, room, row, i) draws one"""
    def f(k, x0, x1, y, z, room, j):
        n = max(1, int((x1 - x0) / step))
        for i in range(n):
            if k.r.random() > skip:
                put(k, x0 + (x1 - x0) * (i + .5) / n, y, z, room, j, i)
    return f


def cabinet(k, c, w, d, h, rows, cols, paint='wood', knob='bronze', front='wood2'):
    """drawers, front towards -y"""
    x, y, z = c
    k.box((x, y, z + h / 2), (w, d, h), paint), k.box((x, y - .01, z + h + .02), (w + .08, d + .06, .05), 'trim'), k.box((x, y - .01, z + .04), (w + .04, d + .03, .08), 'charcoal')
    for i in range(cols):
        for j in range(rows):
            a, b = x - w / 2 + w * (i + .5) / cols, z + .1 + (h - .14) * (j + .5) / rows
            k.box((a, y - d / 2 - .01, b), (w / cols - .04, .03, (h - .14) / rows - .035), front), k.ball((a, y - d / 2 - .04, b), .022, knob, 8, 5)
    k.block((x, y, z + h / 2), (w, d, h))


def counter(k, x, y, w, z, paint='teal', top='trim', d=.62):
    """a shop's counter with panels, a rail for the feet and a stone top"""
    k.box((x, y, z + .50), (w, d, .96), 'wood', solid=True), k.box((x, y - .02, z + .05), (w + .06, d + .08, .10), 'charcoal')
    n = max(2, int(w / .85))
    for i in range(n):
        q = x - w / 2 + w * (i + .5) / n
        k.box((q, y - d / 2 - .015, z + .52), (w / n - .12, .04, .62), 'wood2'), k.box((q, y - d / 2 - .035, z + .52), (w / n - .26, .03, .46), paint)
        k.lathe([(.055, 0), (.055, .015), (.02, .03)], 'bronze', (q, y - d / 2 - .045, z + .52), 10, (0, -1, 0))
    k.box((x, y - .03, z + .92), (w + .08, d + .10, .07), 'bronze'), k.box((x, y, z + 1.0), (w + .22, d + .2, .08), top, solid=True)
    k.cyl((x - w / 2 + .1, y - d / 2 - .16, z + .2), (x + w / 2 - .1, y - d / 2 - .16, z + .2), .022, 'bronze', n=7)
    for a in (-1, 0, 1):
        k.cyl((x + a * (w / 2 - .15), y - d / 2, z + .2), (x + a * (w / 2 - .15), y - d / 2 - .16, z + .2), .018, 'bronze', n=6)
    return z + 1.045


def till(k, o, yaw=0):
    """a brass cash register"""
    with k.push(o, yaw):
        k.box((0, 0, .05), (.42, .40, .10), 'wood'), k.box((0, .05, .22), (.38, .26, .26), 'bronze'), k.hull_free([(a * .19, y, z) for a in (-1, 1) for y, z in ((.18, .35), (.18, .5), (.06, .5), (.0, .35))], 'bronze', 'metal')
        k.hull_free([(a * .17, y, z) for a in (-1, 1) for y, z in ((-.07, .10), (-.19, .10), (-.07, .30))], 'charcoal', 'metal')
        for i in range(5):
            for j in range(3):
                k.lathe([(.018, 0), (.018, .02)], 'cream' if (i + j) % 4 else 'red', (-.13 + i * .065, .215, .2), 6) if False else k.ball((-.13 + i * .065, .20 - .035 - .04 * j, .13 + .055 * j), .018, 'cream' if (i + j) % 4 else 'red', 6, 4)
        k.box((0, .055, .43), (.26, .02, .07), 'cream'), k.cyl((.19, .06, .3), (.27, .06, .3), .014, 'steel', n=5), k.cyl((.26, .06, .3), (.26, -.06, .42), .012, 'steel', n=5), k.ball((.26, -.06, .42), .026, 'red', 7, 5)


def scales(k, o):
    x, y, z = o
    k.lathe([(.12, 0), (.10, .03), (.02, .05), (.018, .44), (.03, .46), (.01, .50)], 'bronze', o, 12), k.cyl((x - .22, y, z + .43), (x + .22, y, z + .45), .013, 'bronze', n=6)
    for s in (-1, 1):
        k.lathe([(.02, 0), (.10, .03), (.11, .045), (.10, .045), (.02, .012)], 'bronze', (x + s * .21, y, z + .16 + s * .02), 12)
        for a in range(3):
            q = TAU * a / 3
            k.cyl((x + s * .21 + math.cos(q) * .1, y + math.sin(q) * .1, z + .2 + s * .02), (x + s * .21, y, z + .44), .005, 'charcoal', n=3)
    for i in range(3):
        k.lathe([(.03 - .006 * i, 0), (.03 - .006 * i, .05 - .01 * i), (.012, .06 - .01 * i)], 'bronze', (x - .06 + i * .07, y - .16, z), 8)


def ledger(k, o, yaw=0):
    with k.push(o, yaw):
        for s in (-1, 1):
            k.box((s * .12, 0, .018), (.235, .32, .03), 'paper', R=rot(0, -4 * s, 0))
            for i in range(6):
                k.box((s * .12, .11 - i * .042, .036), (.17, .008, .004), 'charcoal', R=rot(0, -4 * s, 0))
        k.box((0, 0, .004), (.5, .34, .012), 'red'), k.lathe([(.04, 0), (.045, .05), (.02, .07), (.022, .08)], 'indigo', (.34, .06, 0), 9), k.cyl((.34, .06, .06), (.40, .02, .24), .006, 'ivory', n=4)


def stool(k, o, paint='red', h=.62):
    x, y, z = o
    for i in range(3):
        a = TAU * i / 3
        k.cyl((x + math.cos(a) * .19, y + math.sin(a) * .19, z), (x + math.cos(a) * .10, y + math.sin(a) * .10, z + h - .06), .022, 'wood', n=6)
    k.ring((x, y, z + h * .35), .15, .012, 'bronze', n=12, m=5), k.lathe([(.17, 0), (.20, .03), (.18, .08), (.02, .095)], paint, (x, y, z + h - .08), 14, kind='goods')


def broom(k, o, lean=8, yaw=0):
    with k.push(o, yaw, 0, lean):
        k.cyl((0, 0, .3), (0, 0, 1.5), .016, 'wood2', n=6), k.lathe([(.14, 0), (.09, .22), (.03, .34)], 'ochre', (0, 0, 0), 10, squash=.4), k.lathe([(.075, .24), (.07, .27)], 'red', (0, 0, 0), 10, cap=False, squash=.45)


def plant(k, o, s=1., pot_='clay'):
    x, y, z = o
    pot(k, o, .22 * s, pot_, 2, 'cream')
    for i in range(11):
        a, e = TAU * i / 11 + k.r.uniform(-.2, .2), k.r.uniform(.35, .75) * s
        t = k.r.uniform(.25, .5) * s
        p = [V(x, y, z + .18 * s), V(x + math.cos(a) * t * .55, y + math.sin(a) * t * .55, z + .18 * s + e), V(x + math.cos(a) * t * 1.15, y + math.sin(a) * t * 1.15, z + .1 * s + e * .85)]
        w = V(-math.sin(a), math.cos(a), 0) * .055 * s
        P = [p[0] - w * .3, p[0] + w * .3, p[1] + w, p[1] - w, p[2]]
        k.add(P, [(0, 1, 2, 3), (3, 2, 4)], 'leaf' if i % 2 else 'leaf2', 'leaf'), k.add(V(*P) - V(0, 0, .004), [(3, 2, 1, 0), (4, 2, 3)], 'leaf' if i % 2 else 'leaf2', 'leaf')


def curtain(k, c, w, h, paint, stripe='cream', parts=2, open_=.12):
    """cloth in folds in a doorway, on a rod"""
    x, y, z = c
    k.cyl((x - w / 2 - .06, y, z + h), (x + w / 2 + .06, y, z + h), .022, 'bronze', n=7)
    for q in range(parts):
        a0, a1 = x - w / 2 + w * q / parts, x - w / 2 + w * (q + 1) / parts
        if parts == 2:
            a0, a1 = (a0, a1 - open_) if q == 0 else (a0 + open_, a1)
        n = 16
        top = [(a0 + (a1 - a0) * i / n, y + .035 * math.sin(i * PI / 2), z + h) for i in range(n + 1)]
        low = [(a0 + (a1 - a0) * i / n, y + .05 * math.sin(i * PI / 2 + .4), z + .03) for i in range(n + 1)]
        for e0, e1, p in ((0, .10, stripe), (.10, .16, paint), (.16, .20, stripe), (.20, 1, paint)):
            A = [V(*low[i]) * (1 - e0) + V(*top[i]) * e0 for i in range(n + 1)]
            B = [V(*low[i]) * (1 - e1) + V(*top[i]) * e1 for i in range(n + 1)]
            for i in range(n):
                k.add([A[i], A[i + 1], B[i + 1], B[i]], [(0, 1, 2, 3)], p, 'goods'), k.add([A[i], A[i + 1], B[i + 1], B[i]], [(3, 2, 1, 0)], p, 'goods')


def carpet(k, c, w, h, P=('red', 'cream', 'indigo'), flat=False):
    """a woven rug: bands, lozenges and fringes; on a wall facing -y, or flat on the floor"""
    with k.push(c, 0, 0, -90 if flat else 0):
        for i, (e, p) in enumerate(((0, P[0]), (.09, P[1]), (.13, P[2]), (.24, P[1]), (.27, P[0]))):
            k.box((0, -.012 - i * .003, 0), (w - 2 * e * min(w, h), .02, h - 2 * e * min(w, h)), p, 'goods')
        n = max(1, int(round(h / w * 1.2)))
        for i in range(n):
            z = (i - (n - 1) / 2) * h * .56 / n
            for s, p in ((.17, P[1]), (.12, P[2]), (.06, P[1])):
                s *= min(w, h)
                t = -.034 - .003 * (3 - s * 10)
                k.add([(-s, t, z), (0, t, z - s * 1.2), (s, t, z), (0, t, z + s * 1.2)], [(0, 1, 2, 3)], p, 'goods')
        for s in (-1, 1):
            for i in range(int(w / .07)):
                k.box((-w / 2 + .035 + i * .07, -.012, s * (h / 2 + .04)), (.012, .01, .09), 'cream', 'goods')


def robe(k, o, paint, belt, s=1.):
    """a dressmaker's figure with a coat on it"""
    x, y, z = o
    k.lathe([(.20, 0), (.18, .03), (.03, .06), (.025, .55)], 'wood', o, 12)
    k.lathe([(.30, .20), (.285, .45), (.19, .98), (.185, 1.05), (.225, 1.3), (.20, 1.44), (.07, 1.5), (.065, 1.56)], paint, o, 16, kind='goods', squash=.72)
    k.lathe([(.196, .97), (.193, 1.06)], belt, o, 16, kind='goods', cap=False, squash=.74), k.lathe([(.304, .21), (.297, .32)], belt, o, 16, kind='goods', cap=False, squash=.73)
    k.box((x, y - .155, z + 1.2), (.03, .02, .40), belt, 'goods'), k.lathe([(.05, 0), (.055, .06), (.01, .09)], 'wood2', (x, y, z + 1.54), 10)


def poster(k, c, w, h, cell):
    x, y, z = c
    k.box((x, y + .01, z), (w + .08, .035, h + .08), 'wood'), k.quad((x, y - .012, z), w, h, 'paper', 'sign', cell)


def clock(k, c, r):
    x, y, z = c
    k.lathe([(r, 0), (r, .07), (r * .86, .08), (r * .86, .055), (.004, .055)], 'wood', c, 20, (0, -1, 0)), k.lathe([(r * .85, .06), (.004, .06)], 'cream', c, 20, (0, -1, 0), cap=False)
    for i in range(12):
        a = TAU * i / 12
        k.box((x + math.sin(a) * r * .7, y - .064, z + math.cos(a) * r * .7), (.012, .006, .035), 'charcoal', R=rot(0, 0, 0) @ rot(0, math.degrees(a), 0))
    k.cyl((x, y - .07, z), (x + r * .4, y - .07, z + r * .25), .009, 'charcoal', n=4), k.cyl((x, y - .07, z), (x - r * .15, y - .07, z + r * .62), .007, 'charcoal', n=4)


def lamp(k, x, y, top, drop=.75, r=.16):
    k.cyl((x, y, top), (x, y, top - drop + .3), .012, 'charcoal', n=4), k.lathe([(.06, 0), (.05, .04)], 'bronze', (x, y, top - .04), 8), k.pod((x, y, top - drop), r)


def ladder(k, o, h, yaw=0, lean=12):
    with k.push(o, yaw, 0, -lean):
        for s in (-.2, .2):
            k.box((s, 0, h / 2), (.05, .06, h), 'wood2')
        for i in range(int(h / .3)):
            k.cyl((-.2, 0, .2 + i * .3), (.2, 0, .2 + i * .3), .018, 'wood', n=6)


def case(k, c, w, d, h, paint, stripes=True):
    """a packing case with iron corners"""
    x, y, z = c
    k.box((x, y, z + h / 2), (w, d, h), paint)
    for s in (-1, 1):
        k.box((x + s * (w / 2 - .05), y, z + h / 2), (.07, d + .025, h + .02), 'charcoal' if paint != 'charcoal' else 'bronze')
    for q in (.3, .66):
        k.box((x, y, z + h * q), (w * .98, d + .012, .012), 'soot')
    k.block((x, y, z + h / 2), (w, d, h))


# ---- the four trades
def _pots(k, x, y, z, room, j, i):
    s = (POTS_AT := (0, 3, 1, 2))[(i + j) % 4]
    top = max(b for _, b in POTS[s][0])
    pot(k, (x, y + k.r.uniform(-.03, .03), z), min(room * .92 / top, .155) * k.r.uniform(.82, 1), pick(k, CLAY), s, pick(k, ('cream', 'teal', 'indigo', 'red', None)))


def _cloths(k, x, y, z, room, j, i):
    P = [pick(k, CLOTH) for _ in range(6)]
    if (i + j) % 3 == 2:
        for a, b in ((-.08, 0), (.08, 0), (0, .13)):
            bolt(k, (x + a, y, z + .08 + b), .075, .34, pick(k, CLOTH), axis=(0, 1, 0))
    else:
        folded(k, (x, y, z), .34, .32, int(min(room * .85, .40) / .062), P)


def _foods(k, x, y, z, room, j, i):
    s = (i * 2 + j) % 6
    if s in (0, 3):
        tin(k, (x, y, z), .085, min(.22, room * .8), pick(k, ('red', 'green', 'indigo', 'ochre')))
    elif s == 1:
        pot(k, (x, y, z), min(.12, room / 2.3), pick(k, ('cream', 'clay', 'green')), 3)
    elif s == 2:
        for e in range(2 if room > .3 else 1):
            cheese(k, (x, y, z + e * .115), .135 - .02 * e, .11, ('ochre', 'cream')[e])
    elif s == 4:
        loaf(k, (x, y - .05, z), .15, 90), loaf(k, (x + .02, y + .09, z + .02), .14, 80)
    else:
        for e in (-.06, .06):
            pot(k, (x + e, y, z), min(.085, room / 3.2), pick(k, ('green', 'plum', 'glass')), 1)


def _parts(k, x, y, z, room, j, i):
    s = (i + j * 2) % 7
    if s == 0:
        gear(k, (x, y + .1, z + .13), .13, .05, pick(k, METAL), (0, -1, .15))
    elif s == 1:
        spring(k, (x - .05, y, z), .055, min(room * .8, .26)), spring(k, (x + .09, y, z), .04, min(room * .6, .18), 'bronze')
    elif s == 2:
        k.box((x, y, z + .09), (.30, .30, .18), pick(k, ('red', 'green', 'indigo', 'ochre'))), k.box((x, y - .155, z + .09), (.14, .01, .08), 'cream')
    elif s == 3:
        helmet(k, (x, y, z), min(.13, room / 1.7), pick(k, ('rust', 'green', 'indigo', 'cream')))
    elif s == 4:
        oilcan(k, (x, y, z), min(.075, room / 3.3), pick(k, ('red', 'green')))
    elif s == 5:
        k.lathe([(.05, 0), (.11, .02), (.11, .14), (.06, .16), (.05, .22)], 'steel', (x, y, z), 12), k.ring((x, y, z + .08), .125, .02, 'bronze', n=14, m=5)
    else:
        gauge(k, (x, y + .02, z + .13), .11), k.box((x, y + .06, z + .06), (.12, .10, .12), 'charcoal')


FILL = (row(_pots, .30), row(_cloths, .40, .04), row(_foods, .30, .04), row(_parts, .33, .05))


def on_counter(k, x0, x1, xs, y, z, goods):
    """what lies on the counter, with a gap where the seller stands"""
    if goods == 0:
        for i, q in enumerate(np.arange(x0 + .2, x1 - .1, .29)):
            if abs(q - xs) > .34:
                pot(k, (q, y - .08 + .16 * (i % 2), z), (.15, .12, .17, .11)[i % 4], CLAY[i % 6], (4, 2, 0, 3)[i % 4], ('cream', None, 'teal', 'red')[i % 4])
    elif goods == 1:
        for i, q in enumerate(np.arange(x0 + .35, x1 - .3, .74)):
            if abs(q - xs) > .55:
                for a, b in ((-.11, 0), (.11, 0), (0, .19)):
                    bolt(k, (q, y + a, z + .11 + b), .105, .66, pick(k, CLOTH), pick(k, ('cream', 'ochre')))
        k.box((xs, y + .02, z + .012), (.8, .42, .024), 'rose', 'goods'), k.box((xs + .1, y - .1, z + .03), (.5, .035, .012), 'ochre'), k.cyl((xs - .3, y + .06, z + .035), (xs - .12, y - .02, z + .035), .012, 'steel', n=5)
    elif goods == 2:
        for i, q in enumerate(np.arange(x0 + .14, x1 - .5, .54)):
            if abs(q - xs) > .34:
                if i % 3 == 1:
                    for a in (-.13, .13):
                        for b in (-.13, .13):
                            spice(k, (q + a, y + b, z), .115, ('red', 'ochre', 'leaf2', 'rust')[int(a > 0) * 2 + int(b > 0)])
                else:
                    tray(k, (q, y, z), .5, .56, 'wood2', FOOD[i % 5])
    else:
        for i, q in enumerate(np.arange(x0 + .1, x1 - .5, .38)):
            if abs(q - xs) > .30:
                s = i % 4
                if s == 0:
                    helmet(k, (q, y, z), .15, ('rust', 'green', 'indigo')[i % 3])
                elif s == 1:
                    gear(k, (q, y + .1, z + .17), .17, .06, 'bronze', (0, -1, .2), 12), gear(k, (q + .12, y - .1, z + .03), .10, .04, 'steel', (0, 0, 1), 9)
                elif s == 2:
                    tray(k, (q, y, z), .36, .5, 'green'), [k.lathe([(.03, 0), (.03, .03), (.015, .03), (.015, .09)], pick(k, METAL), (q - .12 + .08 * a, y - .18 + .09 * b, z + .04), 6) for a in range(4) for b in range(5)]
                else:
                    k.lathe([(.05, 0), (.09, .04), (.09, .24), (.05, .28), (.05, .34)], 'steel', (q, y, z), 12), gauge(k, (q, y - .09, z + .15), .07), k.ring((q, y, z + .06), .095, .014, 'red', n=12, m=5)


def hanging(k, x0, x1, y, z, goods):
    """a rod under the ceiling with something for sale on it"""
    k.cyl((x0, y, z), (x1, y, z), .022, 'bronze' if goods != 2 else 'wood', n=7)
    for i in range(int((x1 - x0) / .9) + 1):
        q = x0 + .12 + (x1 - x0 - .24) * i / max(1, int((x1 - x0) / .9))
        k.cyl((q, y, z), (q, y, z + .35), .010, 'charcoal', n=4)
    if goods == 0:
        for i, q in enumerate(np.arange(x0 + .2, x1, .34)):                 # cups and jugs on hooks
            k.cyl((q, y, z), (q, y, z - .07), .006, 'charcoal', n=3), k.ring((q, y, z - .11), .045, .012, CLAY[i % 6], (0, 1, 0), 10, 5), k.lathe([(.06, 0), (.085, .06), (.07, .16), (.08, .19), (.06, .19)], CLAY[i % 6], (q, y, z - .34), 12, kind='goods')
    elif goods == 1:
        for i, q in enumerate(np.arange(x0 + .22, x1 - .1, .40)):           # scarves
            p, L = CLOTH[(i * 3) % 7], .62 + .14 * (i % 3)
            k.sheet([(q - .15, y - .02, z + .01), (q + .15, y - .02, z + .01)], [(q - .14, y - .05, z - L), (q + .14, y - .05, z - L)], p, 5, 0, 'goods', .012, .03), k.box((q, y - .045, z - L * .8), (.29, .035, .05), 'cream', 'goods')
    elif goods == 2:
        for i, q in enumerate(np.arange(x0 + .18, x1, .27)):
            (lambda: strand(k, (q, y, z), 8, .042, 'red'), lambda: herbs(k, (q, y, z)), lambda: ham(k, (q, y, z)), lambda: strand(k, (q, y, z), 7, .05, 'cream'), lambda: sausages(k, (q - .04, y, z), 2))[i % 5]()
    else:
        for i, q in enumerate(np.arange(x0 + .22, x1, .42)):
            k.cyl((q, y, z), (q, y, z - .16), .008, 'charcoal', n=4)
            (lambda: gear(k, (q, y, z - .33), .18, .05, 'bronze', teeth=12), lambda: k.ring((q, y, z - .32), .16, .045, 'charcoal', (0, 1, 0), 18, 6), lambda: [k.ring((q, y + .02 * e, z - .3 - .02 * e), .14, .02, ('rust', 'red', 'bronze')[e], (.1 * e, 1, 0), 16, 5) for e in range(3)])[i % 3]()


def shop(k, x, w=5., h=3., d=3., goods=0, cell=(0, 0, 4, 1), awn=True, lamp_=True, top=None, seed=0):
    """an open shop front: a furnished room d deep, a counter, an awning and a painted board. The wall must be left open for it.
    top: how high the wall begins that stands over it; everything between the ceiling and there is closed"""
    k.push((x, 0, 0))
    flip = [('teal', 'cream'), ('red', 'ochre'), ('green', 'ochre'), ('indigo', 'bronze')][goods]
    if top:
        k.box((0, d / 2 - .12, (h + top) / 2 + .06), (w + .5, d + .30, top - h + .10), 'wall')
    k.indoor += 1
    k.box((0, d - .1, h / 2), (w, .2, h), 'cream', 'paint', solid=True)
    for s in (-1, 1):
        k.box((s * w / 2, d / 2, h / 2), (.24, d, h), 'cream', 'paint', solid=True)
    k.box((0, d / 2, .06), (w, d, .12), 'wood', solid=True)
    k.box((0, d / 2, h), (w, d, .14), 'wood2')
    k.indoor -= 1
    k.quiet += 1
    k.indoor += 1
    f, xl, xr, yb = .12, -w / 2 + .12, w / 2 - .12, d - .2
    # the shell: painted lower wall, a rail, boards and beams
    for z0, z1, p, t in ((f, .95, flip[0], .02), (.95, 1.02, 'wood', .05), (f, f + .14, 'wood', .045), (h - .2, h - .07, flip[1], .03)):
        k.box((0, yb - t / 2, (z0 + z1) / 2), (w - .24, t, z1 - z0), p)
        k.box((xl + t / 2, d / 2, (z0 + z1) / 2), (t, d - .1, z1 - z0), p), k.box((xr - t / 2, d / 2, (z0 + z1) / 2), (t, d - .1, z1 - z0), p)
    for i in range(1, int(d / .32)):
        k.box((0, i * .32, f + .001), (w - .24, .012, .008), 'soot')
    for i in range(int(w / 1.05) + 1):
        k.box((-w / 2 + .3 + i * (w - .6) / int(w / 1.05), d / 2, h - .15), (.14, d - .1, .18), 'wood')
    # behind the counter: shelves to the ceiling; beside them the way into the back room
    xs, cw = -w * .16, w * .56
    dx, dw = w * .355, w * .17
    n = 5 if h > 3.2 else 4
    shelves(k, xl + .06, w * .235, yb - .02, f, h - f - .34, n, FILL[goods], .44)
    k.box((dx, yb - .015, f + 1.02), (dw, .03, 2.04), 'dark'), k.box((dx, yb - .06, f + 2.1), (dw + .30, .12, .14), 'wood')
    for s in (-1, 1):
        k.box((dx + s * (dw / 2 + .07), yb - .06, f + 1.02), (.14, .12, 2.04), 'wood')
    curtain(k, (dx, yb - .10, f), dw, 1.98, CLOTH[(goods * 2) % 7], 'cream')
    k.block((dx, yb - .06, 1.1), (dw + .3, .16, 2.1))
    clock(k, (dx, yb - .005, f + 2.42), .17) if h > 3 else None
    # the counter
    zc = counter(k, xs, .55, cw, f, flip[0])
    on_counter(k, xs - cw / 2 + .55, xs + cw / 2, xs, .52, zc, goods)
    till(k, (xs - cw / 2 + .30, .60, zc)), scales(k, (xs + cw / 2 - .30, .56, zc)) if goods in (2, 3) else ledger(k, (xs + .05, .66, zc), 180) if goods == 0 else None
    stool(k, (xs - cw / 2 + .55, 1.55, f), CLOTH[goods], .66)
    hanging(k, xs - cw / 2 - .1, xs + cw / 2 + .1, .78, h - .52, goods)
    # the wall across from it, and the corner by the street
    with k.push((xr, 0, 0), -90):                                            # here x runs from the street inwards as -x, and the wall lies at y = 0
        L = lambda y: -y
        if goods == 0:
            for i in range(4):
                for j in range(3):
                    plate(k, (L(1.35 + i * .52), -.03, 1.30 + j * .46), .19 - .02 * ((i + j) % 2), CLAY[(i + j * 2) % 6], CLAY[(i * 3 + j + 3) % 6])
            cabinet(k, (L(2.1), -.24, f), 1.9, .42, .72, 3, 5)
            for i in range(5):
                pot(k, (L(1.4 + i * .36), -.25, f + .77), .12, CLAY[(i + 2) % 6], (3, 1)[i % 2], 'cream')
        elif goods == 1:
            carpet(k, (L(1.55), -.03, 1.72), 1.05, 1.75, ('red', 'cream', 'indigo')), carpet(k, (L(2.75), -.03, 1.72), 1.05, 1.75, ('indigo', 'ochre', 'red'))
            for i, y in enumerate((1.15, 1.42, 1.70, 1.98, 2.26, 2.54, 2.82, 3.08)):
                bolt(k, (L(y), -.17, f + .62), .10, 1.2, CLOTH[i % 7], 'cream', (0, .07, 1))
            k.block((L(2.1), -.18, .75), (2.2, .34, 1.3))
        elif goods == 2:
            for i in range(3):                                               # a stepped stand of crates
                for j in range(3):
                    tray(k, (L(1.45 + i * .62), -.72 + .23 * j + .02, f + .30 + .30 * j), .58, .44, 'wood2', FOOD[(i + j * 2) % 5])
            for j in range(3):
                k.box((L(2.07), -.60 + .23 * j, f + .14 + .15 * j), (1.86, .40, .28 + .30 * j), 'wood')
            k.block((L(2.07), -.45, .55), (1.9, .88, .9))
            poster(k, (L(2.07), -.03, 2.05), 1.5, .75, (4, 1, 4, 1) if False else (0, 2, 4, 1))
        else:
            tools(k, (L(2.05), -.04, 1.72), 2.1, 1.15)
            cabinet(k, (L(2.05), -.26, f), 2.1, .46, .78, 3, 6, 'charcoal', 'red', 'green')
            k.lathe([(.05, 0), (.05, .1)], 'charcoal', (L(1.5), -.26, f + .83), 8), k.box((L(1.5), -.26, f + 1.0), (.22, .13, .14), 'red'), k.box((L(1.5) + .15, -.26, f + 1.03), (.06, .14, .12), 'steel'), k.cyl((L(1.5) + .2, -.26, f + 1.0), (L(1.5) + .36, -.26, f + 1.0), .012, 'steel', n=5)
            gear(k, (L(2.3), -.08, f + .98), .16, .06, 'rust'), oilcan(k, (L(2.75), -.26, f + .83), .08)
    if goods == 0:
        pot(k, (xr - .34, .42, f), .30, 'clay', 4, 'cream'), pot(k, (xr - .32, .98, f), .22, 'teal', 0, 'cream'), k.block((xr - .33, .62, .6), (.52, .95, 1.0))
    elif goods == 1:
        robe(k, (xr - .38, .55, f), 'teal', 'ochre'), k.block((xr - .38, .55, .9), (.42, .38, 1.6)), robe(k, (xl + .42, .55, f), 'red', 'cream') if w > 6.4 else None
    elif goods == 2:
        barrel(k, (xr - .40, .50, f), .32, .85, tap=True), heap(k, (xr - .40, .50, f + .80), .25, 'melon', .10, 2), k.block((xr - .40, .50, .6), (.62, .62, 1.0))
    else:
        for i in range(4):
            k.cyl((xr - .22 - .13 * (i % 2), .3 + .12 * i, f), (xr - .16, .4 + .10 * i, f + 1.5 + .12 * i), .04, METAL[i], n=8)
        barrel(k, (xr - .28, .50, f), .27, .62, 'green'), k.block((xr - .28, .50, .6), (.5, .55, 1.0))
    # small things that make it lived in
    carpet(k, (w * .29, d * .52, f + .004), w * .2, d * .36, (CLOTH[(goods * 3) % 7], 'cream', CLOTH[(goods * 2 + 2) % 7]), flat=True)
    broom(k, (xl + .20, 1.35, f), 7, 90), case(k, (xl + .42, 2.25 if d > 3.6 else 1.8, f), .62, .46, .40, ('wood2', 'red', 'green', 'charcoal')[goods]) if d > 4 else None
    if d > 4:
        [lambda: pot(k, (xl + .42, 2.25, f + .40), .16, 'cream', 0, 'indigo'), lambda: folded(k, (xl + .42, 2.25, f + .4), .5, .36, 5, CLOTH), lambda: sack(k, (xl + .42, 2.85, f), .24, .5, 'ochre'), lambda: helmet(k, (xl + .42, 2.25, f + .4), .15, 'cream')][goods]()
    with k.push((xl, 0, 0), 90):
        poster(k, (1.6 if d < 4 else 1.9, -.03, 1.85), .62, 1.24, ((0, 3, 1, 2), (1, 3, 1, 2), (2, 3, 1, 2), (3, 3, 1, 2))[goods]), poster(k, (2.75, -.03, 1.95), .50, .5, ((5, 3, 1, 1), (4, 3, 1, 1), (0, 3, 1, 1), (2, 3, 1, 1))[goods]) if False else None
    plant(k, (w * .235 + .12, yb - .30, h - .34), .62) if False else None
    if lamp_:
        for s in (-.27, .27):
            lamp(k, s * w, d * .46, h - .07, .72)
        k.light((0, d * .42, h - .75), 5.6, 90)
        lamp(k, dx, yb - .55, h - .07, .5, .10)
    k.quiet -= 1
    k.indoor -= 1
    if awn:
        k.awning(0, h + .15, w + .5, 1.7)
    if cell:
        k.board((0, -.18, h + .85), w * .92, .9, cell)
    k.pop()


# ---- the other places
def teapot(k, o, s, paint):
    x, y, z = o
    pot(k, o, s, paint, 3), k.cyl((x + s * .6, y, z + s * .7), (x + s * 1.45, y, z + s * 1.5), s * .16, paint, s * .09, 7), k.ring((x - s * .95, y, z + s * .9), s * .42, s * .09, paint, (0, 1, 0), 12, 5)


def laid(k, o, n=3):
    """a table with tea on it"""
    x, y, z = o
    k.quiet += 1
    k.indoor += 1
    teapot(k, (x + .03, y + .02, z), .095, pick(k, ('teal', 'clay', 'indigo', 'cream')))
    for i in range(n):
        a = TAU * i / n + .4
        c = (x + math.cos(a) * .36, y + math.sin(a) * .36, z)
        k.lathe([(.075, 0), (.085, .012), (.03, .008)], 'cream', c, 12), k.lathe([(.028, .01), (.045, .06), (.038, .06), (.03, .035), (.002, .035)], ('cream', 'red', 'teal')[i % 3], c, 10)
    plate(k, (x - .16, y + .20, z), .10, 'cream', 'indigo', (0, 0, 1)), k.ball((x - .16, y + .20, z + .06), .04, 'ochre', 8, 5, 'goods')
    k.quiet -= 1
    k.indoor -= 1


def stall(k, g, cloth=True):
    """a market stall: 0 fruit, 1 cloth, 2 food with a stove, 3 machine parts. The seller stands behind it, right of the middle"""
    w, d = 3.8, 2.0
    top = [('teal', 'cream'), ('red', 'ochre'), ('green', 'ochre'), ('indigo', 'bronze')][g][0]
    k.box((0, .1, .48), (w, 1.1, .95), 'wood', solid=True), k.box((0, .02, .98), (w + .2, 1.4, .09), 'wood2')
    k.quiet += 1
    k.indoor += 1
    for i in range(5):                                                       # planks and a painted cloth along the front
        k.box((-w / 2 + w * (i + .5) / 5, -.455, .46), (w / 5 - .04, .02, .84), 'wood2')
    n = 10
    for i in range(n):
        a, b = -w / 2 - .06 + (w + .12) * i / n, -w / 2 - .06 + (w + .12) * (i + 1) / n
        for P in ([(a, -.69, .95), (b, -.69, .95), (b, -.69, .72), ((a + b) / 2, -.70, .60), (a, -.69, .72)],):
            k.add(P, [(0, 1, 2, 3, 4)], top if i % 2 else 'cream', 'goods'), k.add(V(*P) + V(0, .006, 0), [(4, 3, 2, 1, 0)], top if i % 2 else 'cream', 'goods')
    for s in (-1, 1):
        for y in (-d / 2 - .1, d / 2 + .3):
            k.cyl((s * (w / 2 + .12), y, 0), (s * (w / 2 + .12), y, 2.75 if y > 0 else 2.4), .055, 'wood', n=8), k.lathe([(.09, 0), (.09, .08), (.06, .12)], 'bronze', (s * (w / 2 + .12), y, 0), 8)
        k.cyl((s * (w / 2 + .12), -d / 2 - .1, 2.36), (s * (w / 2 + .12), d / 2 + .3, 2.70), .035, 'wood', n=6)
    for y, z in ((-d / 2 - .1, 2.36), (d / 2 + .3, 2.70)):
        k.cyl((-w / 2 - .12, y, z), (w / 2 + .12, y, z), .035, 'wood', n=6)
    if cloth:
        k.sheet([(-w / 2 - .4, d / 2 + .5, 2.85), (w / 2 + .4, d / 2 + .5, 2.85)], [(-w / 2 - .4, -d / 2 - .7, 2.35), (w / 2 + .4, -d / 2 - .7, 2.35)], 'cloth', 6, .12)
        k.sheet([(-w / 2 - .4, -d / 2 - .7, 2.35), (w / 2 + .4, -d / 2 - .7, 2.35)], [(-w / 2 - .4, -d / 2 - .74, 2.05), (w / 2 + .4, -d / 2 - .74, 2.05)], 'cloth', 4, 0, wave=.1)
    z = 1.025
    if g == 0:
        for i in range(6):                                                   # fruit in trays that lean to the street
            x = -1.62 + i * .56
            for j in range(2):
                with k.push((x, -.32 + .52 * j, z + .06 + .13 * j), 0, 0, 9):
                    tray(k, (0, 0, 0), .52, .50, 'wood2', FOOD[(i + j * 2) % 5], (.065, .08, .055)[(i + j) % 3])
        scales(k, (1.72, .1, z)), hanging(k, -1.75, -.1, d / 2 + .15, 2.45, 2)
        for i, x in enumerate((-1.55, -.95, -.35)):
            (sack if i % 2 else basket)(k, (x, 1.15, 0), .27, .5, *(('ochre',) if i % 2 else ('ochre', FOOD[i])))
        basket(k, (-1.3, -1.02, 0), .26, .34, fill='melon'), basket(k, (1.45, -1.02, 0), .26, .34, fill='plum')
    elif g == 1:
        for i in range(5):
            for a, b in ((-.12, 0), (.12, 0), (0, .20)):
                bolt(k, (-1.42 + i * .56, .30 + a * .9, z + .115 + b), .108, .5, CLOTH[(i * 3 + int(a * 9) + int(b * 5)) % 7], 'cream' if i % 2 else 'ochre')
        for i in range(6):
            folded(k, (-1.5 + i * .5, -.38, z), .42, .34, 3 + i % 3, [CLOTH[(i + q * 2) % 7] for q in range(5)])
        hanging(k, -1.78, 1.78, -d / 2 - .02, 2.28, 1) if not cloth else hanging(k, -1.78, -.3, d / 2 + .1, 2.52, 1)
        carpet(k, (-1.1, d / 2 + .26, 1.42), 1.25, 1.7, ('indigo', 'cream', 'red')), robe(k, (1.55, 1.15, 0), 'teal', 'ochre')
        k.block((-1.1, d / 2 + .26, 1.3), (1.25, .1, 1.9)), k.block((1.55, 1.15, .8), (.4, .3, 1.6))
    elif g == 2:
        k.box((-1.15, .1, z + .09), (1.15, .95, .18), 'charcoal'), k.box((-1.15, -.39, z + .09), (.7, .03, .10), 'lamp', 'lamp')
        k.lathe([(.36, 0), (.43, .08), (.40, .34), (.44, .36), (.38, .36), (.36, .28), (.003, .28)], 'charcoal', (-1.4, .1, z + .18), 18), k.lathe([(.36, .30), (.003, .33)], 'fruit', (-1.4, .1, z + .18), 14, kind='goods', cap=False)
        [k.ball((-1.4 + math.cos(a) * .2, .1 + math.sin(a) * .2, z + .49), .05, ('red', 'leaf2', 'cream')[i % 3], 8, 5, 'goods') for i, a in enumerate(np.linspace(0, 5.2, 6))]
        k.cyl((-1.3, .2, z + .45), (-1.05, .38, z + .95), .014, 'wood2', n=5)
        k.lathe([(.24, 0), (.27, .05), (.25, .30), (.27, .31), (.05, .36), (.04, .42)], 'bronze', (-.8, .15, z + .18), 16)
        k.cyl((-1.75, .55, z), (-1.75, .55, 3.55), .085, 'charcoal'), k.lathe([(.20, 0), (.02, .18)], 'charcoal', (-1.75, .55, 3.6), 10)
        for i in range(7):                                                   # skewers on a grill
            k.cyl((.0 + i * .085, -.35, z + .10), (.0 + i * .085, .2, z + .10), .007, 'wood', n=4), [k.ball((.0 + i * .085, -.22 + .11 * q, z + .10), .036, ('clay2', 'red', 'ochre')[(q + i) % 3], 7, 5, 'goods') for q in range(4)]
        k.box((.26, -.08, z + .035), (.72, .46, .07), 'charcoal'), k.box((.26, -.08, z + .074), (.62, .36, .01), 'lamp', 'lamp')
        for i in range(4):
            pot(k, (.85 + i * .24, -.42, z), .10, 'cream', 2, 'indigo'), k.lathe([(.08, .062), (.003, .07)], ('fruit', 'ochre')[i % 2], (.85 + i * .24, -.42, z), 10, kind='goods', cap=False)
        for i in range(6):
            pot(k, (.95 + (i % 3) * .27, .28, z + (i // 3) * .07), .10, 'cream', 2)
        hanging(k, -1.0, 1.75, d / 2 + .1, 2.50, 2)
        for i in range(3):
            stool(k, (-1.2 + i * 1.2, -1.27, 0), 'red', .55)
        k.box((0, -.80, 1.0), (w + .1, .34, .06), 'trim')
    else:
        for i in range(9):
            x = -1.65 + .40 * i
            (lambda: helmet(k, (x, .22, z), .15, pick(k, ('rust', 'green', 'indigo', 'cream'))), lambda: gear(k, (x, .34, z + .18), .18, .06, pick(k, METAL), (0, -1, .2), 12), lambda: spring(k, (x, .22, z), .08, .32))[i % 3]()
        for i in range(6):
            tray(k, (-1.55 + i * .60, -.36, z), .54, .40, ('green', 'red', 'charcoal')[i % 3])
            for a in range(4):
                for b in range(3):
                    q = (-1.55 + i * .60 - .18 + a * .12, -.47 + b * .11, z + .04)
                    (k.lathe([(.035, 0), (.035, .03), (.016, .03), (.016, .09)], METAL[(a + i) % 4], q, 6) if i % 3 == 0 else k.ring((q[0], q[1], q[2] + .02), .035, .013, METAL[(a + b + i) % 4], n=9, m=4) if i % 3 == 1 else k.cyl((q[0] - .04, q[1], q[2] + .025), (q[0] + .04, q[1], q[2] + .025), .025, METAL[(b + i) % 4], n=7))
        hanging(k, -1.75, -.2, d / 2 + .15, 2.5, 3), oilcan(k, (1.75, .15, z), .09)
        barrel(k, (-1.4, 1.15, 0), .27, .72, 'green'), case(k, (-.65, 1.15, 0), .7, .45, .45, 'red'), case(k, (-.6, 1.17, .45), .5, .38, .32, 'charcoal'), k.block((-1.4, 1.15, .4), (.5, .5, .8))
    k.cyl((0, -d / 2 - .1, 2.36), (0, -d / 2 - .1, 2.15), .012, 'charcoal', n=4), k.pod((0, -d / 2 - .1, 1.95), .13)
    for s in (-1, 1):
        for y in (-d / 2 - .1, d / 2 + .3):
            k.block((s * (w / 2 + .12), y, 1.3), (.14, .14, 2.6))
    if g in (0, 2):
        k.block((-.95, 1.15, .28), (1.7, .5, .56)) if g == 0 else None
    k.quiet -= 1
    k.indoor -= 1


def corner(k, R):
    """inside the round shop: a counter in a ring with a gap at the back, shelves of jars all round the core"""
    f = .3
    k.quiet += 1
    k.indoor += 1
    k.lathe([(R - .02, .30), (R - .02, .335), (.5, .335)], 'wood', (0, 0, 0), 40, cap=False)
    n = 18
    for i in range(n):                                                       # 0 looks to the street; the way in is at the back
        a = 360. / n * i
        if i == n // 2:
            continue
        with k.push((0, 0, 0), a):
            L = 2 * (R - .1) * math.tan(PI / n)
            for r0, r1, z0, z1, p in ((R - .66, R - .10, f, 1.24, 'wood'), (R - .74, R - .0, 1.24, 1.32, 'trim'), (R - .10, R - .05, 1.12, 1.20, 'bronze')):
                t = math.tan(PI / n) * 1.002
                P = [(-r0 * t, -r0, z0), (r0 * t, -r0, z0), (r1 * t, -r1, z0), (-r1 * t, -r1, z0), (-r0 * t, -r0, z1), (r0 * t, -r0, z1), (r1 * t, -r1, z1), (-r1 * t, -r1, z1)]
                k.add(P, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], p)
            k.hull([(s * r * math.tan(PI / n), -r, z) for s in (-1, 1) for r in (R - .74, R) for z in (f, 1.32)])
            k.box((0, -R + .08, .74), (L - .22, .04, .70), 'teal' if i % 2 else 'red'), k.box((0, -R + .065, .74), (L - .5, .04, .44), 'cream' if i % 2 else 'ochre')
            j = i % 6
            z, y = 1.32, -R + .38
            if i in (0, 1, 17):                                              # the seller's place stays free of tall things
                if i:
                    ledger(k, (0, y, z), 180) if i == 1 else plate(k, (0, y, z), .2, 'cream', 'indigo', (0, 0, 1))
            elif j == 2:
                for q in (-.5, 0, .5):
                    basket(k, (q, y, z), .23, .2, fill=FOOD[(i + int(q * 2)) % 5])
            elif j == 3:
                for q in range(5):
                    pot(k, (-.6 + q * .3, y + .1 * (q % 2), z), (.14, .11)[q % 2], CLAY[(q + i) % 6], (0, 3, 1, 2)[(q + i) % 4], 'cream')
            elif j == 4:
                for q in range(6):
                    spice(k, (-.45 + (q % 3) * .45, y - .13 + .28 * (q // 3), z), .13, ('red', 'ochre', 'leaf2', 'rust', 'plum', 'fruit')[q])
            elif j == 5:
                tray(k, (-.36, y, z), .6, .5, 'wood2', FOOD[i % 5]), tray(k, (.36, y, z), .6, .5, 'wood2', FOOD[(i + 2) % 5])
            elif j == 0:
                scales(k, (.2, y, z)), pot(k, (-.4, y, z), .16, 'clay', 4, 'teal')
            else:
                till(k, (.3, y + .05, z)), teapot(k, (-.3, y, z), .14, 'indigo')
    m = 12
    r = R * .55
    for i in range(m):                                                       # shelves round the core
        with k.push((0, 0, 0), 360. / m * i):
            w = 2 * (r + .02) * math.tan(PI / m)
            if i == m // 2:
                k.box((0, -r - .02, 1.4), (1.1, .06, 2.1), 'dark'), curtain(k, (0, -r - .12, f + .05), 1.06, 2.0, 'red', 'cream'), k.box((0, -r - .06, 2.45), (1.4, .16, .14), 'wood')
                continue
            shelves(k, -w / 2, w / 2, -r - .01, f + .03, 2.75, 5, FILL[0] if i % 2 else FILL[2], .36, crown=False)
    for i in range(10):
        with k.push((0, 0, 0), 36 * i + 18):
            k.cyl((-.8, -R + .55, 3.1), (.8, -R + .55, 3.1), .02, 'wood', n=6)
            for q in range(5):
                (lambda c: herbs(k, c), lambda c: strand(k, c, 7, .045, 'red'), lambda c: strand(k, c, 6, .05, 'cream'))[(q + i) % 3]((-.64 + q * .32, -R + .55, 3.1))
    for a in (0, 90, 180, 270):
        with k.push((0, 0, 0), a):
            k.light((0, -4.2, 2.7), 4.2, 45)
    k.quiet -= 1
    k.indoor -= 1


def bench(k, o, w=2.6, paint='green'):
    """a mechanic's bench: vice, drawers, work in progress. Stands against a wall at y = 0"""
    x, y, z = o
    with k.push((x, y, z)):
        k.box((0, -.6, .92), (w, 1.15, .10), 'wood2'), k.box((0, -1.17, .92), (w + .02, .03, .12), 'steel')
        for s in (-1, 1):
            k.box((s * (w / 2 - .32), -.6, .44), (.55, 1.0, .86), paint)
            for j in range(4):
                k.box((s * (w / 2 - .32), -1.115, .16 + .2 * j), (.47, .03, .17), 'steel'), k.box((s * (w / 2 - .32), -1.14, .20 + .2 * j), (.16, .02, .025), 'charcoal')
        k.box((0, -.6, .18), (w - 1.1, .9, .05), 'wood'), case(k, (0, -.6, .2), .7, .5, .34, 'red')
        k.block((0, -.6, .49), (w, 1.15, .98))
        k.box((-w / 2 + .3, -.95, 1.03), (.20, .24, .12), 'charcoal'), k.box((-w / 2 + .3, -1.12, 1.12), (.26, .05, .14), 'steel'), k.box((-w / 2 + .3, -.94, 1.12), (.26, .05, .14), 'steel'), k.cyl((-w / 2 + .3, -1.35, 1.1), (-w / 2 + .3, -.95, 1.1), .022, 'steel', n=6), k.cyl((-w / 2 + .18, -1.33, 1.1), (-w / 2 + .42, -1.33, 1.1), .012, 'bronze', n=5)
        gear(k, (.05, -.35, 1.16), .19, .07, 'bronze', (0, -1, .25), 12), gear(k, (.36, -.6, .975), .13, .05, 'steel', (0, 0, 1), 10), spring(k, (w / 2 - .75, -.45, .97), .06, .24), oilcan(k, (w / 2 - .25, -.35, .97), .085, 'red')
        k.box((-.25, -.85, .99), (.46, .32, .02), 'paper'), k.cyl((-.35, -.8, 1.01), (-.12, -.9, 1.01), .012, 'red', n=5), tin(k, (w / 2 - .5, -.75, .97), .07, .16, 'indigo')
        k.cyl((w / 2 - .12, -.2, .97), (w / 2 - .12, -.2, 1.5), .016, 'charcoal', n=5), k.cyl((w / 2 - .12, -.2, 1.5), (w / 2 - .45, -.55, 1.72), .014, 'charcoal', n=5), k.lathe([(.14, 0), (.05, .14), (.03, .18)], 'green', (w / 2 - .45, -.55, 1.58), 12), k.lathe([(.11, .02), (.003, .02)], 'lamp', (w / 2 - .45, -.55, 1.58), 10, kind='lamp', cap=False)


def bottles(k, o, h=1.35, P=('red', 'teal')):
    """gas bottles chained on a barrow"""
    x, y, z = o
    for i, p in enumerate(P):
        c = (x + .28 * i, y, z + .05)
        k.lathe([(.12, 0), (.125, .06), (.125, h * .78), (.05, h * .93), (.045, h)], p, c, 14), k.lathe([(.06, 0), (.06, .05)], 'bronze', (c[0], y, c[2] + h), 8), k.lathe([(.129, h * .5), (.129, h * .58)], 'cream', c, 14, cap=False)
    gauge(k, (x + .1, y - .1, z + h + .02), .05), k.ring((x + .5, y - .05, z + h * .6), .17, .022, 'rust', (1, 0, 0), 16, 5), k.ring((x + .53, y - .05, z + h * .58), .15, .022, 'red', (1, 0, 0), 16, 5)
    k.box((x + .14, y + .04, z + .04), (.66, .36, .05), 'charcoal'), k.block((x + .16, y, z + h / 2), (.62, .36, h))


def tires(k, o, r=.42, n=4):
    x, y, z = o
    for i in range(n):
        k.ring((x + .02 * (i % 2), y, z + .13 + .25 * i), r * .76, r * .30, 'charcoal', n=20, m=8), k.lathe([(r * .5, 0), (r * .5, .03)], 'steel', (x + .02 * (i % 2), y, z + .12 + .25 * i), 12)
    k.block((x, y, z + .125 * n), (r * 1.9, r * 1.9, .25 * n))


def arm(k, o, s=1., paint='ivory', band='red'):
    """a war machine's arm hanging from a hook: shoulder up, hand down"""
    x, y, z = o
    k.ball((x, y, z - .45 * s), .42 * s, 'charcoal', 16, 10), k.lathe([(.50, 0), (.55, .12), (.55, .62), (.40, .78)], paint, (x - .30 * s, y, z - .45 * s), 16, (1, 0, 0)) if s == 1 else None
    k.lathe([(.26 * s, 0), (.34 * s, .15 * s), (.30 * s, .95 * s), (.2 * s, 1.05 * s)], paint, (x, y, z - 1.75 * s), 14), k.lathe([(.345 * s, .5 * s), (.34 * s, .64 * s)], band, (x, y, z - 1.75 * s), 14, cap=False)
    k.lathe([(.24 * s, -.30 * s), (.24 * s, .30 * s)], 'charcoal', (x, y, z - 1.95 * s), 14, (1, 0, 0)), k.lathe([(.15 * s, -.33 * s), (.15 * s, .33 * s)], 'bronze', (x, y, z - 1.95 * s), 12, (1, 0, 0))
    k.lathe([(.20 * s, 0), (.36 * s, .2 * s), (.40 * s, .8 * s), (.26 * s, 1.15 * s)], paint, (x, y, z - 3.2 * s), 14), k.lathe([(.41 * s, .62 * s), (.405 * s, .76 * s)], band, (x, y, z - 3.2 * s), 14, cap=False)
    k.box((x, y, z - 3.35 * s), (.46 * s, .28 * s, .34 * s), 'charcoal')
    for i in range(4):
        q = x + (-.17 + .113 * i) * s
        k.cyl((q, y - .04 * s, z - 3.5 * s), (q, y - .10 * s, z - 3.72 * s), .048 * s, 'steel', n=8), k.cyl((q, y - .10 * s, z - 3.72 * s), (q, y + .02 * s, z - 3.92 * s), .043 * s, 'steel', n=8)
    k.cyl((x + .24 * s, y - .1 * s, z - 3.35 * s), (x + .34 * s, y - .16 * s, z - 3.6 * s), .05 * s, 'steel', n=8)
    k.tube([(x + .2 * s, y + .3 * s, z - 1.2 * s), (x + .42 * s, y + .42 * s, z - 1.9 * s), (x + .3 * s, y + .36 * s, z - 2.5 * s)], .035 * s, 'rust', 6)


def workshop(k):
    """the mechanics' yard, inside: x -10.1 to 10.1, from the street at y = -7.5 to the wall at 4.6, floor .2, ceiling 6.2"""
    f, yb = .2, 4.6
    k.quiet += 1
    k.indoor += 1
    for z0, z1, p, t in ((f, 1.3, 'green', .03), (1.3, 1.38, 'wood', .06), (5.4, 5.55, 'charcoal', .14)):
        k.box((0, yb - t / 2, (z0 + z1) / 2), (20.3, t, z1 - z0), p)
        for s in (-1, 1):
            k.box((s * (10.15 - t / 2), -1.4, (z0 + z1) / 2), (t, 12, z1 - z0), p)
    for i in range(10):                                                      # a floor of worn slabs
        for j in range(6):
            k.box((-9.09 + 2.02 * i, -6.4 + 2.0 * j, f + .002), (2.0, 1.98, .012), ('gray', '#A89E90', '#968C80')[(i * 7 + j * 5) % 3], 'paint')
    for x in np.linspace(-8.4, 8.4, 6):
        k.box((x, -1.6, 6.1), (.26, 12.2, .34), 'charcoal'), k.box((x, -1.6, 5.94), (.42, 12.2, .05), 'charcoal')
    for x0, x1, y0, y1 in ((-4.6, 2.6, -3.3, -3.18), (-4.6, 2.6, .5, .62), (-4.6, -4.48, -3.3, .62), (2.48, 2.6, -3.3, .62)):
        k.box(((x0 + x1) / 2, (y0 + y1) / 2, f + .006), (x1 - x0, y1 - y0, .012), 'ochre')
    with k.push((0, yb, f)):
        for i, x in enumerate((-8, -4.6, 5, 8.4)):
            bench(k, (x, 0, 0), 2.6, ('green', 'red')[i % 2])
        tools(k, (-8, -.04, 2.05), 2.6, 1.2), tools(k, (5, -.04, 2.05), 2.8, 1.2)
        for x0, x1, g in ((-5.9, -3.2, 3), (7.1, 9.7, 3)):
            for j in range(2):
                k.box(((x0 + x1) / 2, -.22, 1.75 + .62 * j), (x1 - x0, .42, .06), 'wood2'), FILL[g](k, x0, x1, -.22, 1.79 + .62 * j, .5, j + i)
                for q in (x0 + .2, x1 - .2):
                    k.hull_free([(q + a, y, z) for a in (-.03, .03) for y, z in ((-.02, 1.72 + .62 * j), (-.36, 1.72 + .62 * j), (-.02, 1.45 + .62 * j))], 'charcoal')
        # the great drill and the lathe between the benches, driven by belts from a shaft on the wall
        k.cyl((-10, -.55, 4.55), (10, -.55, 4.55), .06, 'steel', n=8)
        for x in (-9.4, -3, 3, 9.4):
            k.box((x, -.3, 4.55), (.12, .6, .3), 'charcoal')
        for x, q in ((-.9, .42), (1.7, .34)):
            k.lathe([(q, 0), (q, .16)], 'red', (x - .08, -.55, 4.55), 18, (1, 0, 0)), [k.box((x, -.55 + s * q * .8, 3.1), (.12, .015, 2.9), 'soot') for s in (-1, 1)]
        k.box((-.9, -.55, .25), (.9, .95, .5), 'charcoal'), k.box((-.9, -.3, 1.3), (.42, .38, 1.9), 'green'), k.box((-.9, -.62, 2.05), (.46, .95, .5), 'green'), k.lathe([(.16, 0), (.10, .3), (.04, .55)], 'steel', (-.9, -.95, 1.55), 12, (0, 0, -1) if False else (0, 0, 1)), k.cyl((-.9, -.95, 1.2), (-.9, -.95, 1.6), .03, 'steel', n=7), k.lathe([(.3, 0), (.3, .06)], 'steel', (-.9, -.9, .98), 14), k.cyl((-.9, -.9, .5), (-.9, -.9, 1.0), .07, 'steel', n=8)
        [k.cyl((-.6, -.8, 2.0), (-.6 + math.cos(a) * .34, -.8 + math.sin(a) * 0, 2.0 + math.sin(a) * .34), .015, 'steel', n=5) for a in (0, TAU / 3, 2 * TAU / 3)], k.block((-.9, -.55, 1.15), (.95, 1.0, 2.3))
        k.box((1.7, -.55, .4), (1.9, .55, .8), 'charcoal'), k.box((1.7, -.55, .84), (2.1, .6, .10), 'steel'), k.box((.95, -.55, 1.12), (.5, .5, .5), 'green'), k.cyl((1.2, -.55, 1.15), (2.3, -.55, 1.15), .07, 'bronze', n=12), k.lathe([(.18, 0), (.18, .1)], 'steel', (1.2, -.55, 1.15), 14, (1, 0, 0)), k.box((2.4, -.55, 1.05), (.26, .4, .36), 'green'), k.block((1.7, -.55, .7), (2.1, .65, 1.4))
        poster(k, (-2.1, -.03, 2.6), .9, 1.8, (2, 3, 1, 2)), clock(k, (.45, -.03, 3.1), .32), poster(k, (3.0, -.03, 2.5), .75, 1.5, (4, 3, 1, 2))
    # a machine's arm on the hoist, over a cradle
    k.cyl((5.6, -2.6, 5.7), (5.6, -2.6, 4.75), .035, 'charcoal', n=6), k.box((5.6, -2.6, 5.75), (.6, .5, .4), 'red'), k.ring((5.6, -2.6, 4.66), .11, .035, 'bronze', (0, 1, 0), 12, 6)
    arm(k, (5.6, -2.6, 4.6)), k.block((5.6, -2.6, 2.4), (1.0, 1.0, 4.2))
    case(k, (5.6, -2.6, f), 1.5, 1.1, .35, 'wood')
    for s in (-1, 1):                                                        # along the side walls
        with k.push((s * 10.12, 0, f), -90 * s):
            L = lambda y: -y * s if s > 0 else y
            q = (lambda y: -y) if s > 0 else (lambda y: y)
            shelves(k, *sorted((q(2.6), q(-.2))), -.02, 0, 2.7, 4, FILL[3], .55, 'charcoal', 'steel')
            tires(k, (q(-1.1), -.55, 0)), bottles(k, (q(-2.3) - .14, -.4, 0), P=('red', 'teal') if s > 0 else ('indigo', 'ochre')), barrel(k, (q(-3.4), -.42, 0), .32, .9, 'green'), barrel(k, (q(-4.1), -.42, 0), .32, .9, 'rust'), k.block((q(-3.75), -.42, .45), (1.35, .66, .9))
            poster(k, (q(-2.6), -.03, 2.9), 2.4, 1.2, (0, 4, 4, 2)), k.pipe([(q(-5.6), -.12, 0), (q(-5.6), -.12, 5.4)], .08, 'bronze')
    with k.push((-7.0, -3.6, f), 25):                                        # a flyer's sled with its cowling off
        k.lathe([(.12, -1.7), (.42, -1.3), (.52, -.3), (.48, .7), (.30, 1.4), (.22, 1.55)], 'ochre', (0, 0, .95), 16, (0, 1, 0)), k.lathe([(.34, 1.3), (.38, 1.6), (.28, 1.62), (.26, 1.4)], 'charcoal', (0, 0, .95), 14, (0, 1, 0), cap=False)
        k.box((0, .1, 1.45), (.36, .9, .14), 'rust', 'goods'), k.cyl((-.5, -.75, 1.45), (.5, -.75, 1.45), .025, 'steel', n=6), k.box((0, -.05, .62), (1.9, .5, .06), 'red')
        for a in (-1, 1):
            k.cyl((a * .5, -1.2, .12), (a * .5, 1.2, .12), .06, 'charcoal', n=8), k.cyl((a * .5, -.6, .12), (a * .2, -.6, .7), .035, 'steel', n=6), k.cyl((a * .5, .6, .12), (a * .2, .6, .7), .035, 'steel', n=6)
        k.block((0, 0, .8), (1.2, 3.2, 1.5)), tray(k, (1.35, .4, 0), .6, .45, 'green'), oilcan(k, (1.35, -.35, 0), .1), k.box((-1.2, .3, .03), (.9, .6, .05), 'ochre')
    stool(k, (3.6, -3.4, f), 'green'), case(k, (3.7, -1.9, f), .7, .5, .75, 'red'), ladder(k, (9.6, 3.0, f), 3.6, 90)
    for x in (-5.2, 0, 5.2):
        for y in (-4.6, .8):
            k.cyl((x, y, 6.2), (x, y, 5.3), .014, 'charcoal', n=4), k.lathe([(.36, 0), (.12, .22), (.05, .30)], 'green', (x, y, 5.05), 14), k.lathe([(.32, .03), (.003, .03)], 'lamp', (x, y, 5.05), 12, kind='lamp', cap=False)
        k.light((x, -1.6, 4.4), 8.5, 210)
    k.quiet -= 1
    k.indoor -= 1


def hangar(k):
    """the war machines' stable, inside: the middle stays open for them. x -15.8 to 15.8, y -13 to 15.4, floor .15"""
    f = .15
    k.quiet += 1
    k.indoor += 1
    for i in range(8):
        for j in range(7):
            k.box((-13.8 + 3.94 * i, -11.0 + 4.05 * j, f + .001), (3.91, 4.02, .012), ('gray', '#A89E90', '#968C80')[(i * 5 + j * 3) % 3], 'paint')
    for s in (-1, 1):
        for x0, x1, y0, y1, p in ((5.0, 5.25, -13, 12, 'ochre'), (5.0, 9.0, -13.0, -12.75, 'ochre')):
            k.box((s * (x0 + x1) / 2, (y0 + y1) / 2, f + .006), (x1 - x0, y1 - y0, .014), p)
        for i in range(7):
            k.box((s * 7.1, -12.2 + i * .9, f + .007), (3.2, .38, .013), 'ochre' if i % 2 == 0 else 'charcoal', R=rot(28 * s))
        k.box((s * 15.72, 1, 1.1), (.10, 28, 1.9), 'green'), k.box((s * 15.7, 1, 2.1), (.14, 28, .12), 'bronze')
    # stairs up to the gantries, along the side walls
    for s in (-1, 1):
        k.quiet -= 1
        k.stairs((s * 14.72, -4.6, f), 0, 1.5, 7.40, 10.4, 'steel', 'charcoal'), k.box((s * 14.75, 7.9, 7.40), (2.1, 4.2, .30), 'bronze', solid=True)
        k.rail([(s * 15.65, 5.8, 7.55), (s * 15.65, 10.0, 7.55), (s * 13.7, 10.0, 7.55)], 1.0, False, 2.0)
        k.rail([(s * 9.5, -5, 7.55), (s * 13.7, -5, 7.55), (s * 13.7, 5.6, 7.55)], 1.0, False, 2.2), k.rail([(s * 13.7, 10.0, 7.55), (s * 13.7, 13.0, 7.55), (s * 9.5, 13.0, 7.55)], 1.0, False, 2.2)
        k.block((s * 9.5, 4, 8.05), (.12, 18, 1.0))
        k.quiet += 1
        for y in (-1, 7):                                                   # what carries the arms over the gantries
            k.lathe([(.42, 0), (.42, .08), (.22, .16), (.18, 1.2), (.34, 1.3), (.34, 1.7), (.05, 1.95)], 'charcoal', (s * 9.95, y, 7.55), 14), k.drum((s * 9.95, y), .36, 7.55, 9.4)
        case(k, (s * 12.9, 11.6, 7.55), .9, .7, .7, 'red'), barrel(k, (s * 12.9, -4.3, 7.55), .3, .85, 'green'), k.block((s * 12.9, -4.3, 8.0), (.6, .6, .85)), tires(k, (s * 12.8, 12.3, 7.55), .4, 2) if s > 0 else None
    with k.push((0, 15.38, f)):                                              # the rear wall: benches, tools, stores
        for x, p in ((-8.2, 'green'), (-4.0, 'red'), (4.6, 'red'), (8.4, 'green')):
            bench(k, (x, 0, 0), 2.8, p), tools(k, (x, -.04, 2.1), 2.7, 1.25)
        shelves(k, -2.2, 2.8, -.02, 0, 3.2, 5, FILL[3], .6, 'charcoal', 'steel'), poster(k, (.2, -.03, 5.6), 5.6, 2.8, (0, 4, 4, 2)), clock(k, (-5.9, -.03, 5.4), .6)
        for x in (-11.4, 11.4):
            k.box((x, -.06, 5.2), (1.5, .04, 4.6), 'red', 'goods'), k.box((x, -.09, 6.2), (1.0, .03, 1.0), 'cream', 'goods', R=rot(0, 45)), k.ring((x, -.12, 6.2), .28, .05, 'indigo', (0, 1, 0), 18, 6), k.box((x, -.09, 3.2), (1.5, .03, .16), 'cream', 'goods'), k.cyl((x - .85, -.08, 7.55), (x + .85, -.08, 7.55), .05, 'bronze', n=7)
    # left: a machine's leg in its cradle; right: a gun on trestles, shells beside it
    with k.push((-7.6, 1.6, f)):
        for a in (-1, 1):
            for y in (-1.3, 1.3):
                k.cyl((a * 1.35, y, 0), (a * 1.15, y * .8, 4.9), .11, 'charcoal', n=8)
            k.cyl((a * 1.25, -1.1, 3.0), (a * 1.25, 1.1, 3.0), .08, 'charcoal', n=7)
        k.cyl((-1.2, 0, 4.9), (1.2, 0, 4.9), .14, 'red', n=8), k.box((0, 0, 4.7), (.5, .5, .5), 'charcoal')
        k.hull_free([(x, y, z) for x, y0, y1, z in ((-.55, -1.05, .95, 0), (.55, -1.05, .95, 0), (-.42, -.55, .75, .48), (.42, -.55, .75, .48)) for y in (y0, y1)], 'ivory', 'paint'), k.box((0, -1.0, .16), (.9, .25, .3), 'charcoal')
        k.lathe([(.28, 0), (.34, .3), (.52, 1.0), (.42, 1.75), (.30, 1.9)], 'ivory', (0, .12, .45), 16), k.lathe([(.53, .92), (.525, 1.1)], 'red', (0, .12, .45), 16, cap=False), k.lathe([(.36, -.5), (.36, .5)], 'charcoal', (0, .05, 2.5), 18, (1, 0, 0)), k.lathe([(.22, -.55), (.22, .55)], 'bronze', (0, .05, 2.5), 14, (1, 0, 0)), k.hull_free([(x, y, z) for x in (-.3, .3) for y, z in ((-.55, 2.3), (-.62, 2.7), (-.3, 3.05), (-.3, 2.1))], 'red', 'paint')
        k.lathe([(.34, 0), (.52, .35), (.60, 1.1), (.5, 1.6), (.3, 1.75)], 'ivory', (0, 0, 2.75), 16), k.tube([(.42, .45, 1.2), (.62, .5, 2.4), (.5, .45, 3.6)], .05, 'rust', 7), k.tube([(-.42, .45, 1.2), (-.62, .5, 2.4), (-.5, .45, 3.6)], .05, 'rust', 7)
        k.block((0, 0, 2.6), (2.9, 2.9, 5.2))
        ladder(k, (1.9, -.6, 0), 4.0, 90), case(k, (-2.0, -1.8, 0), .9, .6, .85, 'red'), tray(k, (-2.0, -1.8, .85), .7, .4, 'green'), bottles(k, (1.8, 1.4, 0))
    with k.push((7.6, 1.0, f)):
        for y in (-2.4, 1.6):
            for a in (-1, 1):
                k.cyl((a * .75, y, 0), (0, y, 1.35), .09, 'wood', n=7)
            k.box((0, y, 1.36), (.9, .3, .14), 'wood2')
        k.lathe([(.20, -3.9), (.27, -3.85), (.27, -3.35), (.17, -3.3), (.20, -.4), (.34, -.3), (.36, 1.2), (.48, 1.3), (.48, 2.5), (.3, 2.7)], 'gray', (0, 0, 1.85), 18, (0, 1, 0)), k.lathe([(.365, .1), (.365, .4)], 'red', (0, 0, 1.85), 18, (0, 1, 0), cap=False), k.lathe([(.13, -3.95), (.02, -3.93)], 'dark', (0, 0, 1.85), 12, (0, 1, 0), cap=False), k.box((0, 1.9, 2.4), (.4, .9, .3), 'charcoal'), k.block((0, -.6, 1.15), (1.5, 6.6, 2.4))
        for i in range(9):
            k.lathe([(.11, 0), (.12, .03), (.12, .6), (.10, .66), (.10, .78), (.05, .98), (.005, 1.05)], 'bronze' if i % 4 else 'red', (1.6 + .27 * (i % 3), -1.6 + .27 * (i // 3), .12), 12)
        k.box((1.87, -1.33, .06), (1.0, 1.0, .12), 'wood'), k.block((1.87, -1.33, .55), (.95, .95, 1.1)), case(k, (1.9, .6, 0), 1.2, .8, .7, 'green'), case(k, (1.9, .6, .7), .9, .7, .5, 'wood2'), barrel(k, (1.6, 1.7, 0), .34, .95, 'red'), barrel(k, (2.3, 1.8, 0), .34, .95, 'green'), k.block((1.95, 1.75, .48), (1.4, .75, .95))
    for x, y in ((-12.6, 14.0), (12.6, 14.0)):
        case(k, (x, y, f), 1.6, 1.2, 1.1, 'wood2'), case(k, (x + .2, y + .1, f + 1.1), 1.2, 1.0, .8, 'green'), case(k, (x - 1.4 * math.copysign(1, x), y - .1, f), .9, .9, .8, 'wood')
    with k.push((-15.65, 0, f), 90):
        tires(k, (-9.6, -.8, 0), .6, 5), tires(k, (-8.2, -.8, 0), .6, 3)
    with k.push((15.65, 0, f), -90):
        for i in range(3):
            barrel(k, (8.0 + i * .85, -.55, 0), .38, 1.0, ('green', 'red', 'rust')[i])
        k.block((8.85, -.55, .5), (2.5, .8, 1.0)), poster(k, (8.8, -.03, 3.2), 3.2, 1.6, (4, 2, 4, 1) if False else (4, 4, 4, 2))
    for s in (-1, 1):
        for y in (-8, 0, 8):
            k.cyl((s * 6.4, y, 21.4), (s * 6.4, y, 15.6), .03, 'charcoal', n=4), k.lathe([(.9, 0), (.35, .5), (.12, .7)], 'green', (s * 6.4, y, 15.0), 16), k.lathe([(.8, .06), (.003, .06)], 'lamp', (s * 6.4, y, 15.0), 14, kind='lamp', cap=False)
        for y in (-3, 5.5):
            k.lathe([(.42, 0), (.15, .25), (.05, .33)], 'green', (s * 11.6, y, 6.6), 14), k.lathe([(.37, .03), (.003, .03)], 'lamp', (s * 11.6, y, 6.6), 12, kind='lamp', cap=False), k.cyl((s * 11.6, y, 6.9), (s * 11.6, y, 7.3), .02, 'charcoal', n=4)
        k.light((s * 9.6, -5.5, 6.0), 13, 520), k.light((s * 8.0, 7.5, 6.0), 14, 620)
    k.light((0, 0, 14.5), 22, 1500)
    k.quiet -= 1
    k.indoor -= 1


def market(k):
    """between the stalls of the great market: a well house in the middle, banners, lamps, goods waiting"""
    f = .35
    k.quiet += 1
    k.indoor += 1
    for i in range(20):                                                      # tiles
        for j in range(9):
            k.box((-19.0 + 2.0 * i, -8.0 + 2.0 * j, f + .001), (1.98, 1.98, .012), ('#CDBB98', '#B98F6C', '#C4B08C')[(i + j) % 2 if (i + j) % 5 else 2], 'paint')
    k.lathe([(1.7, 0), (1.7, .16), (1.3, .17), (1.3, .62), (1.42, .66), (1.42, .74), (1.12, .74), (1.12, .3), (.01, .3)], 'trim', (0, 0, f), 24), k.lathe([(1.12, .56), (.01, .56)], 'water', (0, 0, f), 20, cap=False), k.lathe([(1.305, .28), (1.305, .48)], 'teal', (0, 0, f), 24, cap=False), k.lathe([(1.71, .03), (1.71, .12)], 'red', (0, 0, f), 24, cap=False)
    k.lathe([(.20, .3), (.16, 1.4), (.55, 1.55), (.62, 1.7), (.5, 1.66), (.12, 1.62), (.10, 2.3), (.26, 2.4), (.03, 2.8)], 'bronze', (0, 0, f), 18), k.drum((0, 0), 1.7, f, f + .16, r1=1.7), k.drum((0, 0), 1.42, f, f + .74), k.drum((0, 0), .3, f, f + 2.8)
    for i in range(6):
        a = TAU * i / 6
        pot(k, (math.cos(a) * 1.52, math.sin(a) * 1.52, f + .16), .14, CLAY[i], i % 2 * 3, 'cream')
    for i, x in enumerate((-17.5, -11.7, -5.6, 5.6, 11.7, 17.5)):            # banners from the ribs
        p = CLOTH[i % 7]
        k.cyl((x, -1.0, 9.6), (x, 1.0, 9.6), .04, 'bronze', n=6), k.cyl((x, 0, 9.6), (x, 0, 12.4), .015, 'charcoal', n=4)
        with k.push((x, 0, 0), 90):
            k.box((0, 0, 8.3), (1.7, .03, 2.5), p, 'goods'), k.box((0, 0, 7.25), (1.7, .04, .12), 'cream', 'goods'), k.box((0, 0, 8.6), (.8, .045, .8), 'cream', 'goods', R=rot(0, 45)), k.box((0, 0, 8.6), (.45, .06, .45), CLOTH[(i + 3) % 7], 'goods', R=rot(0, 45))
        for a in (-1, 0, 1):
            k.add([(x, -.85 + .57 * (a + 1), 7.1), (x, -.28 + .57 * (a + 1), 7.1), (x, -.57 + .57 * (a + 1), 6.75)], [(0, 1, 2)], p, 'goods'), k.add([(x - .02, -.85 + .57 * (a + 1), 7.1), (x - .02, -.28 + .57 * (a + 1), 7.1), (x - .02, -.57 + .57 * (a + 1), 6.75)], [(2, 1, 0)], p, 'goods')
    for i, x in enumerate((-11.7, 11.7)):                                     # what the traders have brought in, between the rows
        for j, (a, b) in enumerate(((-.9, -.5), (.1, -.6), (1.0, -.3), (-.5, .5), (.6, .5))):
            (lambda q: case(k, (*q, f), .85, .75, .7, ('wood2', 'green', 'red')[j % 3]), lambda q: (barrel(k, (*q, f), .34, .9), k.block((*q, f + .45), (.66, .66, .9))), lambda q: (sack(k, (*q, f), .34, .62, FOOD[j]), k.block((*q, f + .3), (.6, .6, .65))))[(i + j) % 3]((x + a, b))
        basket(k, (x - 1.7, .4, f), .3, .36, fill='fruit'), basket(k, (x + 1.8, -.4, f), .3, .36, fill='melon')
    for x in (-15, -8.5, 8.5, 15):
        for s in (-1, 1):
            with k.push((x, s * 4.4, f), 0 if s < 0 else 180):                 # a rug before every stall
                carpet(k, (0, -1.75, .02), 2.8, 1.2, (CLOTH[int(x) % 7], 'cream', CLOTH[int(x + s) % 7]), flat=True)
    for x in (-17.4, -5.8, 5.8, 17.4):
        for s in (-1, 1):
            plant(k, (x, s * 9.6, f), 2.4, ('clay', 'teal')[s > 0])
            k.block((x, s * 9.6, f + .4), (.7, .7, .8))
    for x in (-15, -8.5, 0, 8.5, 15):
        k.light((x, 0, 4.6), 8.5, 210)
    k.quiet -= 1
    k.indoor -= 1


def inn(k):
    """under the inn's veranda: a tea counter by the door, casks, plants, lights over the tables"""
    f = .7
    k.quiet += 1
    k.indoor += 1
    with k.push((3.4, -8.15, f), 10):
        z = counter(k, 0, 0, 1.9, 0, 'red', 'trim', .5)
        teapot(k, (-.55, 0, z), .16, 'bronze'), pot(k, (.0, .08, z), .15, 'indigo', 3, 'cream')
        for i in range(6):
            k.lathe([(.03, 0), (.045, .07), (.038, .07), (.002, .03)], ('cream', 'teal', 'red')[i % 3], (.35 + .11 * (i % 3), -.08 + .13 * (i // 3), z), 9)
        plate(k, (-.2, -.12, z), .13, 'cream', 'red', (0, 0, 1)), [loaf(k, (-.24 + .08 * i, -.12, z + .03), .07, 70) for i in range(2)]
    for x, r, p in ((-3.6, .36, 'wood'), (-4.4, .33, 'wood')):
        barrel(k, (x, -5.9 + (x + 3.6) * -.55, f), r, .95, p, tap=True), k.block((x, -5.9 + (x + 3.6) * -.55, f + .48), (r * 1.9, r * 1.9, .95))
    for a in range(0, 360, 45):
        q = math.radians(a + 22)
        x, y = math.cos(q) * 8.6, 1 + math.sin(q) * 8.6
        if y > -4:
            plant(k, (x, y, f), 1.7, ('clay', 'teal', 'indigo')[a // 45 % 3]), k.block((x, y, f + .3), (.55, .55, .6))
    carpet(k, (0, -7.6, f + .02), 1.9, 1.5, ('red', 'cream', 'indigo'), flat=True)
    k.light((-7.6, -6.6, 3.2), 5.5, 80), k.light((7.6, -6.6, 3.2), 5.5, 80), k.light((0, -7.8, 3.3), 5, 70)
    k.quiet -= 1
    k.indoor -= 1
