"""The buildings of the city. Each is a function that draws into a Kit; CATALOG gives the ground it needs (front, depth) and where it belongs.
The front looks along -Y, the origin is the middle of the plot on the ground. Shapes follow the towers that were here first: turned drums,
ribbed domes, rings, long lantern drops, thick rounded walls, and machines bolted on wherever somebody needed them."""
from citykit import *

CATALOG = {}


def house(w, d, *kinds, n=1):
    def f(fn):
        for i in range(n):
            nm = fn.__name__ + ('_' + 'abcd'[i] if n > 1 else '')
            CATALOG[nm] = dict(fn=fn, w=w, d=d, kinds=kinds, var=i)
        return fn
    return f


def foot(k, w, d, r=1.2, h=.55, paint='wall3'):
    k.rbox((0, 0), (w, d), r, -1.6, h, paint, .06, solid=True)


def roof_kit(k, x0, x1, y0, y1, z, n=4, tall=True):
    """what gathers on a roof over the years"""
    put = []
    for _ in range(40):
        if len(put) >= n:
            break
        x, y = k.r.uniform(x0, x1), k.r.uniform(y0, y1)
        if all(math.hypot(x - a, y - b) > 2.6 for a, b in put):
            put.append((x, y))
    for i, (x, y) in enumerate(put):
        t = (i + int(k.r.integers(0, 2))) % 6
        if t == 0:
            k.tank((x, y, z), k.r.uniform(.8, 1.15), k.r.uniform(1.5, 2.1), k.r.choice(['ivory', 'blue', 'green']), 1.0, k.r.choice(['red', 'teal']))
        elif t == 1:
            k.box((x, y, z + .5), (1.9, 1.3, 1.0), 'gray')
            for s in (-.45, .45):
                k.lathe([(.38, 0), (.38, .12), (.30, .16)], 'charcoal', (x + s, y, z + 1.0), 10)
            k.tube([(x + .95, y, z + .4), (x + 1.7, y, z + .4), (x + 1.7, y, z)], .07, 'bronze', 6)
        elif t == 2 and tall:
            k.mast((x, y, z), k.r.uniform(3, 5.2))
        elif t == 3:
            k.lathe([(.34, 0), (.34, 1.3), (.62, 1.5), (.62, 1.8), (.1, 2.2)], 'bronze', (x, y, z), 10)
        elif t == 4 and tall:
            k.dish((x, y, z), k.r.uniform(.8, 1.2), k.r.uniform(-60, 60), 45)
        else:
            k.box((x, y, z + .35), (1.5, .8, .7), 'wood')
            for q in range(4):
                k.ball((x - .5 + q * .33, y, z + .85), .32, 'leaf' if q % 2 else 'leaf2', 7, 5)


def bay(k, xs, zs, w=1.1, h=1.5, styles=(0, 3, 4), p=.94):
    for z in zs:
        s = int(k.r.choice(styles))
        for x in xs:
            if k.r.random() < p:
                k.window(x, z, w, h, s)


def sides(k, w, d, fn, back=True):
    """the frame of each other wall in turn: fn(k, length of the wall, which)"""
    for yaw, L, off, i in ((90, d, w / 2, 1), (-90, d, w / 2, 2)) + (((180, w, d / 2, 3),) if back else ()):
        with k.push((0, 0, 0), yaw):
            with k.push((0, -off, 0)):
                fn(k, L, i)


def dome_open(k, o, r, z, n=6):
    x, y, _ = o
    for i in range(n):
        a = TAU * i / n
        k.cyl((x + math.cos(a) * r, y + math.sin(a) * r, z), (x + math.cos(a) * r, y + math.sin(a) * r, z + 2.3), .11, 'trim', n=6)
    k.ring((x, y, z + 2.35), r * 1.02, .14, 'trim', n=18)


def back_half(k, w, y0, y1, r, z0, z1, paint='wall'):
    """the closed rear of a house whose front is open; the corners are rounded like those of the floor above"""
    P = [(-w / 2, y0), (w / 2, y0)] + [(w / 2 - r + r * math.cos(a), y1 - r + r * math.sin(a)) for a in np.linspace(0, PI / 2, 5)] + [(-w / 2 + r - r * math.sin(a), y1 - r + r * math.cos(a)) for a in np.linspace(0, PI / 2, 5)]
    k.prism(P, z0, z1, paint)


# ================================================================== homes
@house(15, 15, 'home', n=2)
def home_drum(k, v):
    """a turned drum with a smaller one on its shoulder"""
    foot(k, 14.4, 14.4, 5)
    R, H = (6.0, 7.2) if v == 0 else (6.3, 10.4)
    k.lathe_house([(R + .55, .4), (R + .15, 1.4), (R, 2.2), (R, H - .6), (R + .35, H - .3), (R + .35, H), (R - .1, H + .05)])
    k.lathe([(R - .3, 3.55), (R + .28, 3.65), (R + .28, 3.85), (R - .3, 3.95)], 'trim', n=24, cap=False)
    k.rail([(math.cos(a) * (R - .1), math.sin(a) * (R - .1), H) for a in np.linspace(0, TAU, 13)[:-1]], .95, True, 2.2)
    r2, z = 3.4, H
    k.push((-1.2, 1.6, 0))
    k.lathe_house([(r2, z - .3), (r2, z + 3.4), (r2 + .3, z + 3.6), (r2 + .3, z + 3.9)])
    if v == 0:
        k.dome((0, 0, z + 3.9), r2, 2.4, 'teal', 8)
    else:
        k.lathe_house([(r2 + .2, z + 3.9), (r2 * .55, z + 5.6), (r2 * .5, z + 6.8), (r2 * .8, z + 7.2), (r2 * .8, z + 7.7), (.3, z + 9.6)], 'red')
    k.around((0, 0, 0), r2, z + 1.9, 7, lambda i: k.window(0, 0, .8, 1.2, 1 if i % 2 else 0))
    k.pop()
    k.around((0, 0, 0), R, 0, 12, lambda i: k.window(0, 2.2, 1.0, 1.4, 3 if i % 3 else 0), skip=(0,))
    k.around((0, 0, 0), R, 0, 10, lambda i: k.window(0, 5.3, 1.05, 1.5, (2 if i % 2 else 4)) if i % 5 != 4 else k.vent(0, 5.4), a0=8)
    if v == 1:
        k.around((0, 0, 0), R, 0, 10, lambda i: k.window(0, 8.3, .9, 1.2, 1), a0=20)
        with k.push((0, -R - .05, 0)):
            k.balcony(0, 4.45, 2.8, 1.25)
    with k.push((0, -R - .42, .42)):
        k.door(0, 1.5, 2.5, 1, 'teal' if v == 0 else 'red')
    a = math.radians(55)
    k.pipe([(math.cos(a) * (R + .75), math.sin(a) * (R + .75), 0), (math.cos(a) * (R + .4), math.sin(a) * (R + .4), 2), (math.cos(a) * (R + .4), math.sin(a) * (R + .4), H - 1), (math.cos(a) * (R - 1), math.sin(a) * (R - 1), H + .9)], .15)
    with k.push((R * .72, -R * .84, 0)):
        k.cyl((0, 0, 3.6), (0, -.9, 3.9), .05, 'charcoal', n=5)
        k.pod((0, -.9, 3.1), .24)


@house(20, 17, 'home')
def home_trio(k, v):
    """three drums of one family, grown into each other"""
    foot(k, 19, 16, 5)
    for (x, y, r, h, top) in ((-4.6, 1.2, 4.7, 12.5, 0), (3.6, 1.8, 5.2, 8.2, 1), (.2, -3.2, 3.6, 5.2, 2)):
        with k.push((x, y, 0)):
            k.lathe_house([(r + .4, .4), (r, 1.7), (r, h * .55), (r + .25, h * .57), (r + .25, h * .60), (r - .1, h * .62), (r - .15, h - .3), (r + .2, h - .1), (r + .2, h + .15)])
            if top == 0:
                k.lathe_house([(r + .1, h + .15), (r * .72, h + 1.6), (r * .66, h + 2.4), (r * .95, h + 2.8), (r * .95, h + 3.2), (r * .2, h + 5.0), (.06, h + 7.0)], 'red')
            elif top == 1:
                k.dome((0, 0, h + .15), r * .98, 3.0, 'teal', 10)
            else:
                k.rail([(math.cos(a) * r * .97, math.sin(a) * r * .97, h + .15) for a in np.linspace(0, TAU, 11)[:-1]], .95, True, 2)
            k.around((0, 0, 0), r - .02, 0, 8, lambda i: k.window(0, 2.5, .95, 1.4, 3), a0=22, skip=(3, 4, 5) if top == 2 else ())
            if h > 6:
                k.around((0, 0, 0), r - .12, 0, 9, lambda i: k.window(0, h * .62 + 1.4, .95, 1.3, 1 if i % 2 else 2), a0=5)
            if h > 10:
                k.around((0, 0, 0), r - .12, 0, 8, lambda i: k.window(0, h - 1.5, .8, 1.0, 1), a0=14)
    with k.push((.2, -3.2 - 3.65 - .35, .42)):
        k.door(0, 1.5, 2.5, 1, 'red')
    with k.push((-4.6, 1.2 - 4.65, 0)):
        k.balcony(-.4, 7.0, 3.0, 1.3)
    k.pipe([(8.9, 1.2, 0), (8.9, 1.2, 7.6), (7.0, 1.2, 9.3), (4, 1.6, 10.6)], .16, 'green')
    k.box((1.0, 1.2, 6.2), (3.2, 2.2, 2.2), 'wall2')


@house(25, 14, 'home', 'work')
def home_vaults(k, v):
    """three barrel vaults side by side: the oldest way to build here"""
    foot(k, 24.6, 13.6, .6)
    for i in range(3):
        x = -8 + 8 * i
        h = (3.6, 4.4, 3.2)[i]
        k.box((x, .3, h / 2 + .4), (7.7, 12, h), 'wall', solid=True)
        k.vault(x - 3.95, x + 3.95, -6.1, 6.6, h + .4, 3.3, 'wall2' if i != 1 else 'teal', 10, ends='wall', solid=True)
        for y in (-5.9, -2, 2, 6.3):
            th = np.linspace(0, PI, 9)
            k.tube([(x - 4.02 * math.cos(a), y, h + .4 + 3.38 * math.sin(a)) for a in th], .13, 'trim', 5, joint=False)
        with k.push((x, -5.72, 0)):
            with k.push((0, 0, .5)):
                k.door(-1.6 if i != 1 else 0, 1.35, 2.35, 0, ('teal', 'red', 'blue')[i])
            if i != 1:
                k.window(1.5, 2.3, 1.2, 1.4, 4)
            else:
                k.window(-2.6, 2.3, .8, 1.3, 0), k.window(2.6, 2.3, .8, 1.3, 0)
            with k.push((0, -.12, 0)):
                k.window(0, h + 1.9, 1.5, 1.5, 1)
        with k.push((x, 6.3, 0), 180):
            k.window(-1.5, 2.4, 1.1, 1.3), k.window(1.5, 2.4, 1.1, 1.3)
    for s in (-1, 1):
        with k.push((s * 11.85, 0, 0), 90 * s):
            for q in (-3.6, 0, 3.6):
                k.window(q, 2.4, 1.0, 1.3, 3)
    k.pipe([(-4, -6.0, 0), (-4, -6.0, 4.6), (-4, -1, 5.0), (-4, 5, 5.0)], .13)
    k.tank((4, 4.4, 4.8), .8, 1.4, 'blue', .8)
    with k.push((4, -5.8, 0)):
        k.cyl((0, 0, 3.6), (0, -1, 3.8), .05, 'charcoal', n=5)
        k.pod((0, -1, 3.0), .24)


@house(30, 17, 'flat', n=2)
def flat_terrace(k, v):
    """homes stepped back floor over floor, thick walls with rounded corners, an arcade below"""
    foot(k, 29.6, 16.6, 2.5)
    k.rbox((0, 1.8), (28.6, 12.2), 2.4, .5, 4.3, 'wall')
    for i in range(8):                                                       # the arcade
        x = -12.6 + 25.2 * i / 7
        k.lathe([(.55, .5), (.42, .9), (.36, 3.0), (.6, 3.5), (.6, 3.8)], 'trim', (x, -6.6, 0), 10)
        k.drum((x, -6.6), .45, .5, 3.8, 6)
    k.rbox((0, -.3), (29, 15.4), 2.8, 3.8, 4.45, 'wall2', .1)
    fl = 5 if v == 0 else 7
    z, y0, d = 4.45, -.0, 14.2
    for f in range(fl):
        w = 27.6 - 2.1 * f if v == 0 else 27.0 - (4.5 if f > 4 else 0) - (4.5 if f > 5 else 0)
        dd = d - 1.35 * f if v == 0 else 12.2
        yc = 7.0 - dd / 2
        xo = 0 if v == 0 else (-2.2 if f > 4 else 0)
        k.rbox((xo, yc), (w, dd), 2.6, z, z + 3.0, 'wall')
        k.rbox((xo, yc - .15), (w + .5, dd + .5), 2.8, z + 2.82, z + 3.12, 'trim')
        n = int((w - 4) / 2.7)
        with k.push((xo, yc - dd / 2, z)):
            for i in range(n):
                x = -(n - 1) * 1.35 + 2.7 * i
                q = k.r.random()
                if q < .72:
                    k.window(x, 1.55, 1.25, 1.6, 3 if f % 2 else 4)
                elif q < .86:
                    k.vent(x, 1.5)
                if v == 1 and (i + f) % 3 == 0:
                    k.balcony(x, .15, 2.4, 1.2, f % 2)
            if v == 0:
                k.box((0, -.72, .35), (w - 3.4, .5, .6), 'clay')           # planters along the terrace
                for i in range(int(w / 1.3)):
                    k.ball((-w / 2 + 2.2 + i * 1.3 * (w - 4.4) / max(w - 1.3, 1), -.72, .75), .36, 'leaf' if i % 3 else 'leaf2', 7, 5)
        for s in (-1, 1):
            with k.push((xo + s * w / 2, yc, z), 90 * s):
                for q in np.arange(-dd / 2 + 3.2, dd / 2 - 2.6, 3.0):
                    k.window(q, 1.6, .95, 1.4, 0)
        with k.push((xo, yc + dd / 2, z), 180):
            for i in range(n):
                k.window(-(n - 1) * 1.35 + 2.7 * i, 1.6, .95, 1.3, 0)
        z += 3.0
    with k.push((0, 7.9, .5), 180):                                          # the back door and the store rooms
        k.door(-3.4, 1.4, 2.4, 0, 'green'), k.vent(8.8, 1.9)
        for x in (-9.6, -6.6, 0, 3.0, 6.0):
            k.window(x, 1.9, 1.0, 1.2, 0)
    with k.push((0, -4.32, .5)):
        k.door(0, 1.9, 2.7, 1, 'red')
        for x in (-10.5, -7, -3.6, 3.6, 7, 10.5):
            k.window(x, 1.7, 1.6, 1.7, 2)
    roof_kit(k, -8 if v == 0 else -10, 8 if v == 0 else 3, 2.5, 5, z + .1, 5)
    if v == 1:
        k.pipe([(13.4, -3.4, 4), (13.4, -3.4, 19)], .2, 'green'), k.pipe([(12.8, -4.6, 4), (12.8, -4.6, 16)], .12)
        k.dome((-9.2, 1.0, z - 3), 3.4, 2.6, 'teal', 8)
    else:
        k.dome((0, 4, z), 3.0, 2.4, 'teal', 8)


@house(18, 18, 'flat', 'tower')
def flat_hive(k, v):
    """a tall turned tower of flats with rooms bolted on as pods"""
    foot(k, 17.4, 17.4, 6)
    P = [(8.2, .4), (7.2, 2.6), (6.7, 5), (6.7, 12.4), (7.4, 13), (7.4, 13.9), (6.3, 14.5), (6.0, 24), (7.0, 24.8), (7.0, 25.9), (5.4, 26.6), (5.0, 34), (6.4, 35), (6.6, 36.2), (4.2, 37.4), (3.4, 39), (3.9, 39.6), (3.7, 40.6), (.5, 44), (.08, 48)]
    k.lathe_house(P, 'wall')
    for z, r in ((13.45, 7.45), (25.35, 7.05), (35.6, 6.6)):
        k.ring((0, 0, z), r, .26, 'teal', n=24)
    for z, r, n, a in ((3.8, 6.95, 9, 20), (7.2, 6.68, 10, 0), (10.6, 6.68, 10, 18), (16.6, 6.24, 9, 0), (19.6, 6.15, 9, 20), (22.4, 6.06, 9, 0), (28.6, 5.3, 8, 0), (31.8, 5.1, 8, 22)):
        k.around((0, 0, 0), r, z, n, lambda i: k.window(0, 0, 1.05, 1.55, (0, 3, 1)[(i + int(z)) % 3]), a0=a, skip=(int(z) % n,))
    for i, (a, z) in enumerate(((35, 8.4), (150, 11), (262, 18), (80, 21.5), (205, 30), (330, 28.5))):
        with k.push((0, 0, 0), a):
            r = 1.75
            y = -8.2 if z < 24 else -7.0
            k.mass = True
            k.lathe([(r * .25, -r * 1.7), (r * .92, -r * .7), (r, r * .5), (r * .55, r * 1.35), (r * .1, r * 2.3)], 'ivory', (0, y, z), 16)
            k.mass = False
            for q in (-1, 0, 1):
                with k.push((0, y, z), q * 48):
                    with k.push((0, -r * .97, 0)):
                        k.window(0, 0, .7, .9, 1)
            k.cyl((0, -4, z - 2), (0, y, z - 1), .22, 'bronze'), k.cyl((0, -4, z + 1.2), (0, y, z + .8), .16, 'bronze')
            k.ball((0, y, z), r * 1.0, 'ivory', 6, 4) if False else None
    for a in (110, 118, 300):
        q = math.radians(a)
        c, s = math.cos(q), math.sin(q)
        k.pipe([(c * 8.4, s * 8.4, 0), (c * 7.0, s * 7.0, 4), (c * 6.95, s * 6.95, 12), (c * 7.7, s * 7.7, 13.4), (c * 6.6, s * 6.6, 15), (c * 6.2, s * 6.2, 24)], .17, 'green' if a > 200 else 'bronze')
    with k.push((0, -7.95, .45)):
        k.door(0, 1.8, 2.7, 1, 'red')
    k.mast((1.6, 0, 40), 6)


@house(26, 22, 'home', 'formal')
def home_court(k, v):
    """a house round its own yard, a tree in the middle of it"""
    foot(k, 25.6, 21.6, 1.5)
    for c, s, h in (((0, 7.4), (25, 6.4), 8.2), ((-9.4, -2.4), (6.2, 13.4), 6.2), ((9.4, -2.4), (6.2, 13.4), 5.2)):
        k.rbox(c, s, 1.4, .5, h, 'wall', .12)
        k.rbox(c, (s[0] + .4, s[1] + .4), 1.5, h - .45, h - .1, 'trim')
    k.box((-4.4, -8.7, 1.8), (4.2, .7, 2.7), 'wall2', solid=True), k.box((4.4, -8.7, 1.8), (4.2, .7, 2.7), 'wall2', solid=True)
    for s in (-1, 1):
        k.lathe([(.75, .4), (.6, 1.0), (.55, 3.6), (.85, 4.0), (.85, 4.4)], 'trim', (s * 2.1, -8.7, 0), 12)
        k.drum((s * 2.1, -8.7), .6, .4, 4.4, 6)
        k.pod((s * 2.1, -8.7, 5.4), .42)
    k.ring((0, -8.7, 4.2), 2.1, .3, 'teal', (0, 1, 0), 24, 6)
    with k.push((0, 4.2, .5)):
        k.door(0, 1.7, 2.6, 1, 'blue')
        bay(k, (-4.4, 4.4), (1.7,), 1.3, 1.6, (2,))
        for x in (-4.5, 0, 4.5):                                               # the wings stand before the outer bays
            k.window(x, 5.4, 1.1, 1.5, 2)
        k.balcony(0, 4.1, 5.6, 1.4, 1)
    for x, h in ((-9.4, 6.2), (9.4, 5.2)):
        with k.push((x, -9.1, .5)):
            k.window(0, 1.8, 1.8, 1.7, 4)
            if h > 6:
                k.window(0, 4.3, 1.2, 1.1, 1)
        for s in (-1, 1):
            with k.push((x + s * 3.1, -2.4, .5), 90 * s):
                bay(k, (-3.4, 0, 3.4), (1.8,), 1.0, 1.4, (0, 4))
    with k.push((0, 10.6, .5), 180):
        bay(k, (-9, -5, 0, 5, 9), (1.8, 5.2), 1.0, 1.4, (0,))
    k.lathe([(1.7, .5), (1.8, 1.1), (1.5, 1.15), (1.5, .95), (.2, .95)], 'clay', (0, -1.6, 0), 16)
    k.drum((0, -1.6), 1.7, .5, 1.1, 8)
    palm(k, (0, -1.6, .9), 6.5)
    k.dome((-8.2, 7.4, 8.2), 2.8, 2.3, 'teal', 8)
    roof_kit(k, -2, 10, 6.5, 8.5, 8.2, 3)


# ================================================================== trade
def arch_front(k, xs, z, h, w, paint='wall'):
    for x in xs:
        k.box((x, .4, z + h / 2), (w, .9, h), paint, solid=True)


@house(25, 13, 'shop', n=3)
def shop_row(k, v):
    """three open shops with homes above"""
    foot(k, 24.6, 12.6, .6, .3)
    H = (7.6, 9.8, 7.0)[v]
    back_half(k, 24.4, .7, 6.0, .9, .25, 3.7)
    k.rbox((0, .9), (24.7, 10.5), 1.0, 3.56, 3.80, 'trim')
    for x in (-11.66, -3.93, 3.93, 11.66):
        k.box((x, -1.7, 2.0), (1.1, 5.0, 3.5), 'wall', solid=True)
    for i in range(3):
        with k.push((-7.85 + 7.85 * i, -3.95, .3)):
            k.shop(0, 6.5, 3.05, 4.4, (v + i) % 4, ((0, 0, 4, 1), (4, 0, 4, 1), (0, 1, 4, 1), (4, 1, 4, 1), (0, 2, 4, 1), (4, 2, 4, 1))[(v * 3 + i) % 6], top=3.45)
    k.rbox((0, .9), (24.4, 10.2), .9, 3.7, H, 'wall', .12)
    k.rbox((0, .9), (24.9, 10.7), 1.0, H - .5, H - .15, 'trim')
    with k.push((0, -4.2, 0)):
        for i, x in enumerate((-10, -7, -4, -1, 2, 5, 8, 10.6)):
            if i % 4 == 2:
                k.vent(x - .4, 6.1)
            else:
                k.window(x, 6.1, 1.15, 1.35, (4, 0, 2)[v])
            if v == 1:
                k.window(x, 8.5, .9, .9, 1)
        k.blade((-3.9, 3.95, -11.7)[v], 6.2, 1.1, 3.3, ((0, 3, 1, 2), (1, 3, 1, 2), (2, 3, 1, 2))[v])
        k.blade((11.7, -11.7, 4.0)[v], 6.0, 1.0, 3.0, ((3, 3, 1, 2), (4, 3, 1, 2), (5, 3, 1, 2))[v])
    for s in (-1, 1):
        with k.push((s * 12.2, 1, 0), 90 * s):
            bay(k, (-2.8, .6, 3.4), (5.9,), 1.0, 1.3, (0,))
            k.pipe([(-4, -.15, 0), (-4, -.15, H - .6)], .10)
    with k.push((0, 6.0, 0), 180):
        bay(k, (-9, -5.4, -1.8, 1.8, 5.4, 9), (2.0, 5.9), .95, 1.3, (0,), .8)
        k.pipe([(7.2, -.2, 0), (7.2, -.2, H)], .16, 'green')
    if v == 2:
        for x in (-7.8, 0, 7.8):
            k.vault(x - 3.9, x + 3.9, -4.1, 5.9, H, 2.0, 'teal' if x else 'red', 8, ends='wall')
    else:
        roof_kit(k, -10, 10, -1.6, 4.4, H, 6)
        if v == 0:
            k.sheet([(-9, -2.8, H + 2.6), (-2, -2.8, H + 2.6)], [(-9, 2.8, H + 2.2), (-2, 2.8, H + 2.2)], 'cloth', 6, .35)
            for x in (-9, -2):
                for y in (-2.8, 2.8):
                    k.cyl((x, y, H), (x, y, H + 2.6), .05, 'wood', n=5)
        else:
            with k.push((3, -3.6, H + 2.6)):
                k.board((0, 0, 0), 9.0, 3.4, (4, 6, 4, 2))
                for x in (-4, 0, 4):
                    k.cyl((x, .2, -2.6), (x, .2, 1.8), .09, 'charcoal'), k.cyl((x, .2, 1), (x, 2.6, -2.6), .06, 'charcoal')


@house(14, 14, 'shop', 'corner')
def shop_corner(k, v):
    """a round shop under a stack of rings and lanterns"""
    foot(k, 13.6, 13.6, 5, .3)
    R = 5.6
    k.lathe_house([(R, .3), (R, .9)], 'wood')
    k.lathe_house([(R * .55, .3), (R * .55, 3.6)], 'wall3')
    for i in range(10):
        a = TAU * (i + .5) / 10
        k.cyl((math.cos(a) * R * .97, math.sin(a) * R * .97, .3), (math.cos(a) * R * .97, math.sin(a) * R * .97, 3.7), .17, 'trim', n=8)
    for i in range(20):
        a = TAU * i / 20
        k.ball((math.cos(a) * R * .93, math.sin(a) * R * .93, 1.08), .2, ('fruit', 'melon', 'clay', 'plum')[i % 4], 7, 5, 'goods')
    k.lathe_house([(R + .1, 3.5), (R + 1.1, 3.55), (R + 1.1, 3.75), (R * .98, 4.4), (R * .94, 7.6), (R * 1.12, 8.0), (R * 1.12, 8.5), (R * .8, 8.9), (R * .62, 9.6)])
    k.around((0, 0, 0), R * .95, 6.0, 9, lambda i: k.window(0, 0, 1.2, 1.5, 2 if i % 2 else 1))
    k.dome((0, 0, 9.5), R * .62, 2.8, 'red', 10, 'trim')
    k.around((0, 0, 0), R + 1.0, 3.2, 10, lambda i: k.pod((0, 0, -.35), .2))
    for i in range(10):                                                     # a skirt of cloth all round
        with k.push((0, 0, 0), 36 * i):
            q = (R + 1.05) * math.tan(PI / 10)
            k.sheet([(-q, -R - 1.05, 3.6), (q, -R - 1.05, 3.6)], [(-q * 1.22, -R - 2.2, 3.0), (q * 1.22, -R - 2.2, 3.0)], 'cloth', 3, .04)
    with k.push((0, -R * .95 - .1, 0)):
        k.blade(3.0, 7.6, 1.2, 4.2, (6, 3, 1, 2)), k.board((0, -.1, 4.35 + 3.0), 3.6, .8, (0, 2, 4, 1))
    k.mast((0, 0, 14.5), 3.2)


@house(17, 15, 'shop', 'flat')
def shop_tall(k, v):
    """a narrow house of trade: shop, workshop, store and home, one on the other, and signs all the way up"""
    foot(k, 16.6, 14.6, 1, .3)
    back_half(k, 16.0, .2, 7.0, 1.0, .25, 4.2)
    k.rbox((0, .7), (16.4, 13.0), 1.1, 4.04, 4.30, 'trim')
    with k.push((0, 7.0, .3), 180):
        k.door(-4.6, 1.3, 2.3, 0, 'green'), k.vent(6.0, 2.6)
        for x in (-1.6, 1.4, 4.0):
            k.window(x, 2.1, 1.0, 1.3, 0)
    for x in (-7.4, 0, 7.4):
        k.box((x, -2.2, 2.2), (1.0, 6, 4), 'wall', solid=True)
    for i in (0, 1):
        with k.push((-3.7 + 7.4 * i, -4.9, .3)):
            k.shop(0, 6.3, 3.4, 5.0, 1 + 2 * i, ((0, 1, 4, 1), (4, 2, 4, 1))[i], top=3.95)
    z = 4.2
    for f, (w, d, h, r) in enumerate(((16, 12.6, 3.4, 1.0), (14.6, 11.6, 3.2, 1.6), (14.6, 11.6, 3.2, 1.6), (12.2, 10.2, 3.2, 3.0), (9.4, 8.6, 3.0, 4.0))):
        k.rbox((0, .7), (w, d), r, z, z + h, 'wall' if f % 2 == 0 else 'wall2', solid=True)
        k.rbox((0, .7), (w + .6, d + .6), r + .2, z + h - .2, z + h + .1, 'trim')
        n = int((w - 2.6) / 2.4)
        for yaw, L, off in ((0, w, d / 2 - .7), (90, d, w / 2), (-90, d, w / 2), (180, w, d / 2 + .7)):
            with k.push((0, 0, z), yaw):
                m = int((L - 2 * r - .6) / 2.3)
                with k.push((.7 if yaw == 90 else -.7 if yaw == -90 else 0, -off, 0)):
                    for i in range(m):
                        k.window(-(m - 1) * 1.15 + 2.3 * i, 1.7, 1.1, 1.5, (4, 0, 3, 2, 1)[f])
        z += h + .1
    with k.push((0, -5.6, 0)):
        k.board((-1.2, -.55, 9.4), 6.4, 3.2, (0, 6, 4, 2))
        k.blade(7.2, 9.6, 1.5, 6.0, (7, 3, 1, 2)), k.blade(-7.0, 7.4, 1.2, 3.8, (2, 3, 1, 2))
    k.lathe_house([(4.0, z - .1), (4.4, z + .6), (2.2, z + 1.8), (1.9, z + 3.2), (2.5, z + 3.6), (.3, z + 6.4)], 'teal', (0, .7, 0), 16)
    k.pipe([(8.25, 4, 0), (8.25, 4, 7.6), (7.6, 4, 8), (7.6, 4, 14)], .18, 'green')
    k.vent(0, 0) if False else None


@house(25, 20, 'inn', 'shop')
def inn(k, v):
    """the travellers' house: a wide dome, a veranda all round and lanterns under it"""
    foot(k, 24.6, 19.8, 4, .7)
    k.push((0, 1, 0))
    k.lathe_house([(7.6, .6), (7.4, 1.4), (7.4, 4.2), (10.6, 4.35), (10.6, 4.75), (7.3, 5.6), (7.1, 9.0), (7.7, 9.4), (7.7, 9.9)], n=28)
    k.dome((0, 0, 9.9), 7.3, 4.6, 'teal', 14, n=28)
    for i in range(14):
        a = TAU * i / 14                                                      # the way to the door stays free
        x, y = math.cos(a) * 10.1, math.sin(a) * 10.1
        if y < 8.4:
            k.lathe([(.32, .6), (.22, 1.0), (.2, 3.8), (.4, 4.3)], 'trim', (x, y, 0), 8)
            k.pod((x * .97, y * .97, 3.45), .2)
    k.around((0, 0, 0), 7.4, 2.4, 13, lambda i: k.window(0, .1, 1.5, 1.7, 2), skip=(0,))
    k.around((0, 0, 0), 7.15, 7.3, 14, lambda i: k.window(0, 0, 1.1, 1.6, 4 if i % 2 else 2))
    with k.push((0, -7.45, .65)):
        k.door(0, 2.2, 2.7, 1, 'red', crown=.46)
    with k.push((0, -10.7, 0)):
        k.board((0, 0, 5.3), 7.6, 1.6, (4, 1, 4, 1))
    with k.push((0, -7.2, 0)):
        k.balcony(0, 5.75, 6, 1.6)
    k.pop()
    for x in (-8.4, 8.4):
        for j in range(2):
            table(k, (x + (1.2 if j else -.6), -6.6 - 1.6 * j, .7))
    k.stairs((0, -10.7, 0), 0, 4.2, .68, 1.2)


@house(44, 25, 'market')
def market_hall(k, v):
    """the great market: ribs and a vault over stalls, open on every side"""
    foot(k, 43.6, 24.6, 2, .35)
    for x in np.linspace(-20.4, 20.4, 7):
        for s in (-1, 1):
            k.lathe([(1.0, .3), (.8, 1.0), (.55, 3.4), (.8, 5.2), (.9, 5.8)], 'trim', (x, s * 10.6, 0), 12)
            k.drum((x, s * 10.6), .75, .3, 5.8, 8)
        th = np.linspace(0, PI, 15)
        k.tube([(x, -10.6 * math.cos(a), 5.6 + 6.6 * math.sin(a)) for a in th], .38, 'teal', 8, joint=False)
    with k.push((0, 0, 0), 90):
        k.vault(-10.9, 10.9, -21, -3.4, 6.0, 6.9, 'wall2', 16, t=.3)
        k.vault(-10.9, 10.9, 3.4, 21, 6.0, 6.9, 'wall2', 16, t=.3)
        k.vault(-10.0, 10.0, -3.4, 3.4, 6.9, 8.4, 'red', 16, t=.3)          # the raised middle lets light in
    for s in (-1, 1):
        k.box((0, s * 10.8, 5.95), (42.4, 1.1, .5), 'trim')
        with k.push((0, 10.6 * s, 0), 0 if s < 0 else 180):
            k.board((0, -.9, 7.4), 9, 2.2, (0, 6, 4, 2))
            for x in np.linspace(-17, 17, 6):
                k.cyl((x, -.2, 5.8), (x, -.2, 4.9), .03, 'charcoal', n=4)
                k.pod((x, -.2, 4.2), .34)
        with k.push((s * 21.0, 0, 0), 90 * s):
            k.tube([(-10.9 * math.cos(q), -.1, 5.9 + 6.95 * math.sin(q)) for q in np.linspace(0, PI, 19)], .42, 'teal', 7, joint=False)
            for a in np.linspace(20, 160, 8):
                q = math.radians(a)
                k.cyl((math.cos(q) * 4, 0, 6.1 + math.sin(q) * 4), (math.cos(q) * 10.2, 0, 6.1 + math.sin(q) * 6.4), .12, 'bronze', n=5)
            k.ring((0, 0, 6.1), 4, .22, 'bronze', (0, 1, 0), 15, 5, arc=(0, 180))
    for i, x in enumerate((-15, -8.5, 8.5, 15)):
        for s in (-1, 1):
            with k.push((x, s * 4.4, .35), 0 if s < 0 else 180):
                stall_body(k, (i + (s > 0) * 2) % 4, cloth=False)


@house(31, 25, 'formal')
def exchange(k, v):
    """the house of the water guild: columns, a stepped drum, a great clock ring over the door"""
    foot(k, 30.6, 24.6, 1.5, 1.4)
    k.stairs((0, -14.4, 0), 0, 9, 1.4, 2.6)
    k.rbox((0, 2.2), (28, 17.4), 3.5, 1.4, 10.6, 'wall', .2)
    k.rbox((0, 1.0), (29.4, 20.8), 4, 9.4, 10.5, 'trim', .15)
    for x in np.linspace(-12.6, 12.6, 8):
        k.lathe([(.95, 1.4), (.95, 1.9), (.66, 2.3), (.58, 8.2), (.95, 8.9), (.95, 9.4)], 'ivory', (x, -8.6, 0), 14)
        k.drum((x, -8.6), .7, 1.4, 9.4, 6)
    k.lathe_house([(9.6, 10.5), (9.2, 11.2), (8.6, 16), (9.4, 16.6), (9.4, 17.5), (7.2, 18.4)], 'wall', (0, 2.4, 0), 28)
    k.dome((0, 2.4, 18.3), 7.0, 5.0, 'teal', 16, n=28)
    k.around((0, 2.4, 0), 8.9, 13.8, 14, lambda i: k.window(0, 0, 1.2, 2.6, 2), a0=12.8)
    with k.push((0, -6.55, 1.4)):
        k.door(0, 2.6, 3.8, 1, 'red')
        for x in (-10.8, -7.4, -4, 4, 7.4, 10.8):
            k.window(x, 2.4, 1.4, 2.4, 2), k.window(x, 6.0, 1.1, 1.3, 1)
    with k.push((0, -9.5, 13.6)):
        k.ring((0, 0, 0), 3.0, .36, 'bronze', (0, 1, 0), 28, 8), k.ring((0, 0, 0), 2.2, .14, 'teal', (0, 1, 0), 28, 5)
        k.lathe([(2.4, 0), (2.4, .2)], 'ivory', (0, .3, 0), 24, (0, -1, 0))
        for i in range(12):
            a = TAU * i / 12
            k.box((math.cos(a) * 1.9, 0, math.sin(a) * 1.9), (.16, .1, .5), 'charcoal', R=rot(0, math.degrees(-a) + 90, 0))
        k.box((.3, -.05, .5), (.14, .08, 1.7), 'red', R=rot(0, 32, 0)), k.box((-.5, -.05, .1), (.18, .08, 1.2), 'charcoal', R=rot(0, -78, 0))
        k.box((0, 1.9, -1.6), (2.2, 2.6, 3.2), 'wall2')
    sides(k, 28, 17.4, lambda k, L, i: k.push((0, 0, 0)) and ([k.window(x + (-2.2 if i == 2 else 2.2 if i == 1 else 0), 4.0, 1.3, 2.2, 2) for x in np.arange(-L / 2 + 4, L / 2 - 3, 3.4)] if i < 3 else None, k.pop()))
    with k.push((0, 10.9, 1.4), 180):
        k.door(0, 1.8, 2.8, 0, 'teal')
        for x in (-9.6, -6.4, -3.2, 3.2, 6.4, 9.6):
            k.window(x, 2.6, 1.3, 2.2, 2), k.window(x, 6.0, 1.1, 1.3, 1)
    for s in (-1, 1):
        k.pod((s * 6.2, -11.6, 4.4), .5)
        k.lathe([(.5, .8), (.3, 1.4), (.12, 1.8), (.12, 3.6)], 'charcoal', (s * 6.2, -11.6, 0), 8)


@house(27, 27, 'formal', 'bath')
def bathhouse(k, v):
    """domes over warm water, steam pipes and a tiled front"""
    foot(k, 26.6, 26.6, 6, .6)
    k.lathe_house([(9.2, .6), (8.8, 1.6), (8.8, 6.4), (9.3, 6.8), (9.3, 7.3)], n=28, o=(0, 2, 0))
    k.dome((0, 2, 7.3), 8.7, 5.6, 'blue', 16, 'trim', 28)
    for i, (x, y, r, h) in enumerate(((-8.6, -5.6, 4.0, 4.8), (8.6, -5.6, 4.0, 4.8), (-9, 8.2, 3.4, 4.2), (9, 8.2, 3.4, 4.2))):
        k.lathe_house([(r + .25, .6), (r, 1.4), (r, h), (r + .3, h + .2), (r + .3, h + .5)], o=(x, y, 0), n=20)
        k.dome((x, y, h + .5), r * .98, r * .7, 'teal' if i < 2 else 'blue', 8)
        k.around((x, y, 0), r, 2.8, 7, lambda i: k.window(0, 0, .7, 1.0, 1), a0=-60 if x > 0 else 60)
    k.box((0, -8.2, 2.9), (9.6, 5.6, 4.8), 'wall', solid=True)
    k.vault(-4.9, 4.9, -11.2, -5, 5.2, 3.0, 'teal', 10, ends='wall')
    with k.push((0, -11.05, .6)):
        k.door(0, 2.2, 2.9, 1, 'blue'), k.window(-3.2, 2, 1.1, 2.2, 2), k.window(3.2, 2, 1.1, 2.2, 2)
        k.board((0, -.1, 5.7), 4.0, 1.0, (4, 0, 4, 1))
    k.around((0, 2, 0), 8.8, 4.6, 12, lambda i: k.window(0, 0, 1.0, 1.5, 2), a0=15, skip=(0, 11, 10, 1))
    for a in (100, 128, 160):
        q = math.radians(a)
        c, s = math.cos(q), math.sin(q)
        k.pipe([(c * 12.6, 2 + s * 10.4, 0), (c * 12.6, 2 + s * 10.4, 3), (c * 9.6, 2 + s * 9.6, 3), (c * 9.6, 2 + s * 9.6, 9), (c * 9.6, 2 + s * 9.6, 11.5)], .26, 'bronze')
        k.lathe([(.3, 0), (.55, .3), (.55, .7), (.2, .9)], 'charcoal', (c * 9.6, 2 + s * 9.6, 11.5), 10)


# ================================================================== works
@house(37, 26, 'works')
def works(k, v):
    """vaulted sheds, a stack, pipes between them, a door for wagons"""
    foot(k, 36.6, 25.6, .5, .25)
    for i, x in enumerate((-11.9, 0, 11.9)):
        k.box((x, 1.5, 3.6), (11.7, 21, 6.8), 'wall', solid=True)
        k.vault(x - 5.95, x + 5.95, -9.4, 12.4, 7.0, 4.2, ('green', 'rust', 'green')[i], 10, 'metal', ends='wall2')
        for y in np.linspace(-9, 12, 6):
            k.tube([(x - 6.0 * math.cos(a), y, 7.0 + 4.28 * math.sin(a)) for a in np.linspace(0, PI, 8)], .16, 'charcoal', 5, joint=False)
        with k.push((x, -9.0, .25)):
            k.box((0, .05, 2.6), (5.6, .3, 5.2), 'dark')
            for q in range(6 if i != 1 else 3):
                k.box((0, -.16, .45 + q * .86 + (2.6 if i == 1 else 0)), (5.5, .16, .8), 'gray' if q % 2 else 'steel')
            for s in (-1, 1):
                k.box((s * 3.1, -.25, 2.8), (.5, .7, 5.6), 'bronze')
            k.box((0, -.25, 5.5), (6.8, .7, .5), 'bronze')
            k.window(0, 8.4, 2.2, 1.6, 0)
            k.pod((-4.6, -.9, 4.4), .3), k.cyl((-4.6, 0, 5.0), (-4.6, -.9, 5.0), .06, 'charcoal')
    with k.push((0, 1.5, 0)):
        sides(k, 35.4, 21, lambda k, L, i: [k.window(x, 4.6, 2.0, 1.2, 0) for x in np.arange(-8 if i < 3 else -15, 9 if i < 3 else 16, 3.9)])
    k.lathe_house([(3.1, .2), (2.6, 2), (1.9, 12), (1.8, 21), (2.3, 21.8), (2.3, 23), (1.7, 23.4)], 'wall3', (6, 9.2, 0), 16)
    k.lathe([(1.95, 15), (1.95, 17)], 'red', (6, 9.2, 0), 16, cap=False), k.lathe([(2.36, 22), (2.36, 22.9)], 'charcoal', (6, 9.2, 0), 16, cap=False)
    k.pipe([(-16, 4, 7.6), (-16, 4, 12.6), (-6, 4, 13.4), (4.2, 9, 13.4)], .55, 'bronze', 2.8)
    k.pipe([(17.9, -6, 0), (17.9, -6, 6), (17.9, 9, 6), (17.9, 9, 0)], .32, 'green', 3)
    k.tank((-6, 5, 10.4), 1.6, 3.0, 'ivory', 1.4)
    with k.push((0, -9.2, 0)):
        k.board((-11.9, -.3, 6.8), 5, 1.1, (0, 2, 4, 1)), k.board((11.9, -.3, 6.8), 5, 1.1, (4, 2, 4, 1))


@house(29, 23, 'works')
def tanks(k, v):
    """water and oil: three great vessels, valves and a gauge house"""
    foot(k, 28.6, 22.6, 1, .3)
    for i, (x, y, r, h) in enumerate(((-8, 3.4, 5.4, 11), (4, 4.6, 4.6, 14), (11, -4.4, 2.6, 8))):
        k.lathe_house([(r, .3), (r, h), (r * .82, h + 1.0), (r * .3, h + 1.6)], ('ivory', 'blue', 'ivory')[i], (x, y, 0), 24)
        for q in np.arange(1.6, h, 2.6):
            k.ring((x, y, q), r * 1.01, .09, 'bronze', n=24, m=5)
        k.lathe([(r * 1.015, h * .62), (r * 1.015, h * .74)], ('red', 'ivory', 'teal')[i], (x, y, 0), 24, cap=False)
        k.rail([(x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, h + 1.0) for a in np.linspace(0, TAU, 9)[:-1]], .9, True, 2.4, solid=False)
        a = math.radians(-70 + 30 * i)                                      # a ladder
        c, s = math.cos(a), math.sin(a)
        for q in (-.22, .22):
            k.cyl((x + c * (r + .28) - s * q, y + s * (r + .28) + c * q, .3), (x + c * (r + .28) - s * q, y + s * (r + .28) + c * q, h + 1.6), .04, 'charcoal', n=4)
        for q in np.arange(.8, h + 1.4, .5):
            k.cyl((x + c * (r + .28) + s * .22, y + s * (r + .28) - c * .22, q), (x + c * (r + .28) - s * .22, y + s * (r + .28) + c * .22, q), .025, 'charcoal', n=4)
    k.rbox((-6.6, -7.6), (9, 4.8), 1, .3, 3.9, 'wall', .1), k.rbox((-6.6, -7.6), (9.6, 5.4), 1.2, 3.8, 4.2, 'trim')
    with k.push((-6.6, -10.0, .3)):
        k.door(-2.4, 1.3, 2.3, 0, 'green'), k.window(1.2, 2, 2.6, 1.2, 0)
    k.pipe([(-8, -2, 1.2), (3, -2, 1.2), (3, -4.6, 1.2), (8.6, -4.6, 1.2)], .42, 'bronze', 2.2)
    k.pipe([(4, 0, .9), (4, -8.4, .9), (13.6, -8.4, .9), (13.6, -8.4, -.4)], .3, 'green', 2.2)
    for x, y in ((-2, -2), (3, -3.4), (4, -6)):
        k.cyl((x, y, 1.2), (x, y, 2.1), .08, 'charcoal'), k.ring((x, y, 2.1), .42, .06, 'red', n=12, m=5)
    roof_kit(k, -9, -4, -8.6, -6.6, 4.2, 2, False)


@house(26, 26, 'works', 'tower')
def cooler(k, v):
    """the still: a tall waisted tower that takes water out of the night air"""
    foot(k, 25.6, 25.6, 6, .4)
    prof = [(10.6, 3.6), (8.6, 9), (7.0, 16), (6.3, 23), (6.6, 29), (7.4, 34), (7.7, 34.3), (7.0, 34.2), (6.2, 29), (5.9, 23)]
    k.lathe_house(prof[:6], 'wall', n=30)
    k.lathe([(6.95, 34.06), (.1, 34.08)], 'dark', n=30, cap=False)
    for i in range(20):
        a, b = TAU * i / 20, TAU * (i + 1) / 20
        k.cyl((math.cos(a) * 10.9, math.sin(a) * 10.9, .3), (math.cos(b) * 10.5, math.sin(b) * 10.5, 3.7), .2, 'gray', n=6), k.cyl((math.cos(b) * 10.9, math.sin(b) * 10.9, .3), (math.cos(a) * 10.5, math.sin(a) * 10.5, 3.7), .2, 'gray', n=6)
    k.drum((0, 0), 10.9, .3, 3.7, 12)
    k.lathe([(9.6, .3), (9.6, 3.4)], 'water', n=24, cap=False)
    for z, r, c in ((12.4, 7.85, 'teal'), (23, 6.4, 'red'), (32.6, 7.25, 'teal')):
        k.ring((0, 0, z), r, .28, c, n=30)
    for a in (15, 105, 200, 285):
        q = math.radians(a)
        c, s = math.cos(q), math.sin(q)
        k.pipe([(c * 12.2, s * 12.2, 0), (c * 12.2, s * 12.2, 3.2), (c * 9.4, s * 9.4, 7.6), (c * 7.6, s * 7.6, 14)], .34, 'bronze')
    with k.push((0, -10.9, .4)):
        k.box((0, -.5, 1.8), (5, 2.4, 3.4), 'wall2', solid=True)
        with k.push((0, -1.7, 0)):
            k.door(0, 1.4, 2.4, 0, 'green')


@house(23, 18, 'works', 'shop')
def workshop(k, v):
    """an open yard shop where machines are mended"""
    foot(k, 22.6, 17.6, .6, .2)
    k.box((0, 6.6, 3.2), (22, 4, 6), 'wall', solid=True)
    for s in (-1, 1):
        k.box((s * 10.6, 0, 3.2), (.9, 15, 6), 'wall', solid=True)
    k.box((0, 0, 6.5), (22.6, 17.2, .5), 'wall2', solid=True)
    for x in (-3.7, 3.7):
        k.lathe([(.6, .2), (.45, .8), (.4, 5.4), (.7, 6.2)], 'bronze', (x, -7.6, 0), 10), k.drum((x, -7.6), .5, .2, 6.2, 6)
    with k.push((0, 4.5, .2)):
        for i, x in enumerate((-8, -4.6, 5, 8.4)):
            k.box((x, -.6, .5), (2.6, 1.1, 1.0), 'wood'), k.box((x, -.6, 1.05), (2.8, 1.3, .1), 'steel')
            for q in range(4):
                k.box((x - .9 + q * .6, -.6, 1.25), (.3, .3, .3 + .1 * q), ('red', 'steel', 'bronze', 'charcoal')[q], 'goods')
        for x in np.arange(-9, 9.4, .7):
            k.box((x, -.08, 2.8 + .25 * math.sin(x * 3)), (.16, .06, .9), 'steel' if int(x * 3) % 2 else 'rust')
        k.box((0, -.05, 4.8), (20, .1, .1), 'charcoal')
    with k.push((-1, -1.4, .2)):                                             # an engine on trestles
        k.lathe([(.5, -2.2), (1.0, -1.9), (1.1, -.6), (.8, -.4), (.8, .5), (1.15, .7), (1.15, 1.8), (.4, 2.4)], 'green', (0, 0, 1.7), 14, (1, 0, 0))
        k.block((0, 0, 1.4), (4.6, 2.2, 2.6))
        for s in (-1.3, 1.2):
            k.cyl((s, -.9, 0), (s, 0, 1.2), .1, 'charcoal'), k.cyl((s, .9, 0), (s, 0, 1.2), .1, 'charcoal')
        for a in range(6):
            q = TAU * a / 6
            k.cyl((-.4, math.cos(q) * .95, 1.7 + math.sin(q) * .95), (1.0, math.cos(q) * 1.1, 1.7 + math.sin(q) * 1.1), .09, 'bronze', n=6)
    k.cyl((-10, -1.4, 6.0), (10, -1.4, 6.0), .2, 'red'), k.box((2, -1.4, 5.7), (.9, .7, .6), 'charcoal'), k.cyl((2, -1.4, 5.4), (2, -1.4, 3.4), .04, 'charcoal', n=4)
    k.ring((2, -1.4, 3.2), .2, .05, 'bronze', (0, 1, 0), 10, 5)
    with k.push((0, -8.6, 0)):
        k.board((0, 0, 7.4), 8, 1.4, (4, 2, 4, 1)), k.blade(-10.4, 5, 1.1, 2.6, (4, 3, 1, 2))
    roof_kit(k, -9, 9, 0, 6, 6.75, 6)
    with k.push((0, 8.6, 0), 180):
        for x in (-8, -4.4, 4.4, 8):
            k.window(x, 3.7, 1.8, 1.1, 0)
        k.door(0, 1.5, 2.5, 0, 'red'), k.vent(2.2, 4.4, .8), k.pipe([(10.4, -.2, 0), (10.4, -.2, 6)], .14, 'green')
    sides(k, 22, 15, lambda k, L, i: [k.window(x, 3.6, 1.8, 1.1, 0) for x in ((-4, 0, 4) if i < 3 else (-8, -4, 0, 4, 8))] if i < 3 else None, False)


@house(19, 17, 'works')
def pump(k, v):
    """a wind pump over a well house: the wheel is the sign that there is water"""
    foot(k, 18.6, 16.6, 3, .3)
    k.lathe_house([(6.6, .3), (6.0, 1.2), (5.6, 5.0), (6.0, 5.4), (6.0, 5.9), (3.6, 7.2), (2.6, 7.8)], n=22)
    k.around((0, 0, 0), 5.8, 2.8, 8, lambda i: k.window(0, 0, 1.0, 1.4, 1), skip=(0,))
    with k.push((0, -6.35, .35)):
        k.door(0, 1.5, 2.5, 1, 'blue')
    for i in range(4):
        a = TAU * (i + .5) / 4
        k.cyl((math.cos(a) * 3.2, math.sin(a) * 3.2, 7), (math.cos(a) * .9, math.sin(a) * .9, 18.6), .18, 'charcoal', n=6)
    for z, r in ((10, 2.6), (13, 1.95), (16, 1.35)):
        k.ring((0, 0, z), r, .08, 'bronze', n=4, m=5)
    k.lathe([(.7, -1.3), (.9, -.6), (.9, .9), (.3, 1.6)], 'red', (0, .2, 19), 12, (0, -1, 0))
    for i in range(12):
        with k.push((0, -1.6, 19), 0, 30 * i, 0):
            k.box((0, 0, 2.3), (.82, .08, 2.7), 'ivory' if i % 3 else 'teal', 'metal', R=rot(18))
            k.cyl((0, 0, .2), (0, 0, 3.6), .05, 'charcoal', n=4)
    k.ring((0, -1.6, 19), 3.5, .09, 'bronze', (0, 1, 0), 24, 5)
    k.box((0, 3.4, 19), (.12, 2.8, 2.2), 'teal'), k.cyl((0, 1, 19), (0, 3, 19), .09, 'charcoal')
    k.pipe([(4.8, -3.8, 4.2), (7.2, -5.4, 4.2), (7.2, -5.4, 0)], .24, 'bronze')
    k.tank((-6.4, 4.8, 0), 1.7, 3.4, 'ivory', 1.8)


# ================================================================== soldiers
@house(37, 17, 'mil')
def barracks(k, v):
    """battered walls, slit windows, a roof to stand on"""
    foot(k, 36.6, 16.6, .4, .4)
    P = [(-17.6, -6.6), (-16.4, -7.8), (16.4, -7.8), (17.6, -6.6), (17.6, 6.6), (16.4, 7.8), (-16.4, 7.8), (-17.6, 6.6)]
    Q = [(x * .955, y * .90) for x, y in P]
    k.prism(Q, .3, 8.4, 'wall2', .15, foot=.75)
    k.prism([(x * 1.02, y * 1.04) for x, y in Q], 8.0, 9.2, 'wall3', .2)
    for s in (-1, 1):
        for x in np.arange(-15, 15.1, 3.0):
            k.box((x, s * 7.1, 9.65), (1.7, .6, 1.0), 'wall3', solid=True)
        with k.push((0, 7.3 * s, 0), 0 if s < 0 else 180):
            for x in np.arange(-13.6, 14, 3.4):
                if abs(x) > 2 or s > 0:
                    k.window(x, 2.6, .55, 1.4, 0), k.box((x, -.3, 3.7), (1.4, .7, .25), 'wall3', R=rot(0, 0, 16))
                k.window(x, 6.2, 1.3, .7, 0)
    with k.push((0, -7.55, .4)):
        k.box((0, .1, 2.0), (6.4, 1.0, 4.2), 'wall3', solid=True)
        with k.push((0, -.42, 0)):
            k.door(0, 2.4, 2.9, 0, 'green'), k.board((0, -.05, 3.95), 4.6, .8, (0, 5, 4, 1))
        for x in (-4.4, 4.4):
            k.cyl((x, -.3, 3), (x, -1.1, 3.3), .06, 'charcoal'), k.pod((x, -1.1, 2.6), .26)
    for x in (-17.2, 17.2):
        with k.push((x * .955, 0, .4), 90 if x > 0 else -90):
            k.window(-3, 2.4, .5, 1.4, 0), k.window(3, 2.4, .5, 1.4, 0), k.vent(0, 5.4, .9)
    k.dish((-11, 1, 9.2), 1.7, 20, 35), k.mast((12, 2, 9.2), 7, 4), k.tank((5, 2.6, 9.2), 1.2, 2, 'green', 1)
    k.rbox((0, 1.5), (6, 6), .5, 9.0, 11.6, 'wall2', .1)


@house(33, 27, 'mil')
def command(k, v):
    """the garrison's headquarters: a broken pyramid with a watch bridge and a listening dish"""
    foot(k, 32.6, 26.6, .5, .6)
    P = [(-15, -8), (-10, -12), (10, -12), (15, -8), (15, 8), (10, 12), (-10, 12), (-15, 8)]
    z = .5
    for f, (q, h) in enumerate(((.98, 6.4), (.80, 5.2), (.60, 4.6))):
        k.prism([(x * q * .96, y * q * .94) for x, y in P], z, z + h, 'wall2' if f != 1 else 'wall', .2, foot=.9)
        k.prism([(x * q, y * q) for x, y in P], z + h - .5, z + h + .2, 'wall3', .1)
        with k.push((0, -12 * q * .94 - .1, z)):
            n = int(9 * q)
            for i in range(n):
                x = (i - (n - 1) / 2) * 2.1
                if f or abs(x) > 2.4:
                    k.window(x, h * .55, 1.2, .8, 0)
        with k.push((0, 12 * q * .94 + .1, z), 180):
            for i in range(int(8 * q)):
                k.window((i - (int(8 * q) - 1) / 2) * 2.3, h * .55, 1.2, .8, 0)
        for s in (-1, 1):
            with k.push((s * 15 * q * .96 + s * .1, 0, z), 90 * s):
                for x in np.arange(-6 * q, 6.1 * q, 2.6):
                    k.window(x, h * .55, 1.1, .8, 0)
        z += h + .2
    k.rbox((0, -2), (15, 6), 2.8, z, z + 2.8, 'green', .3)
    with k.push((0, -5.02, z)):
        for x in np.arange(-5.4, 5.5, 1.55):
            k.window(x, 1.5, 1.4, 1.1, 0)
    k.lathe_house([(2.2, z), (1.6, z + 1.4), (1.4, z + 4)], 'charcoal', (4.4, 4.4, 0), 14)
    k.dish((4.4, 4.4, z + 3.4), 3.4, -30, 42), k.mast((-6, 4, z), 9, 4), k.mast((-4.4, 5, z), 6, 3)
    with k.push((0, -12.35, .6)):
        k.box((0, .4, 2.6), (7.4, 1.8, 5.2), 'wall3', solid=True)
        with k.push((0, -.55, 0)):
            k.door(0, 2.8, 3.4, 0, 'green'), k.board((0, -.05, 4.5), 5.4, .9, (4, 5, 4, 1))
    k.stairs((0, -14.6, 0), 0, 6, .6, 1.2)
    for s in (-1, 1):
        k.cyl((s * 6.6, -12.9, .6), (s * 6.6, -12.9, 9.6), .11, 'charcoal'), k.sheet([(s * 6.6, -13.0, 9.3), (s * 6.6, -13.0, 5.0)], [(s * 6.6 + 1.7, -13.0, 9.2), (s * 6.6 + 1.7, -13.0, 5.3)], 'red', 4, 0, 'paint')


@house(41, 35, 'mil', 'hangar')
def hangar(k, v):
    """the stable of the war machines: a vault high enough for one to walk in"""
    foot(k, 40.6, 34.6, .5, .15)
    for s in (-1, 1):
        k.box((s * 17.6, 1.5, 6), (3.6, 30, 12), 'wall2', solid=True)
        for y in np.linspace(-11, 15, 6):
            k.box((s * 19.6, y, 5.0), (1.2, 1.6, 10), 'wall3', R=rot(0, -5 * s, 0))
        with k.push((s * 19.45, 1.5, 0), 90 * s):
            for y in np.arange(-8.4, 13, 5.2):                                 # midway between the buttresses
                k.window(s * (y - 1.5), 7.4, 2.2, 1.2, 0)
    A = [(-19.0, .1)] + [(-19.0 * math.cos(a), 12 + 11.2 * math.sin(a)) for a in np.linspace(0, PI, 19)] + [(19.0, .1)]
    m = len(A)                                                               # the rear wall fills the vault to its crown
    k.mass = True
    k.add([(x, y, z) for y in (15.4, 16.56) for x, z in A], [tuple(range(m))[::-1], tuple(m + i for i in range(m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], 'wall3')
    k.mass = False
    k.hull([(x, y, z) for y in (15.4, 16.5) for x, z in A])
    with k.push((0, 16.56, 0), 180):
        for x in (-12, -6, 0, 6, 12):
            k.window(x, 8.2, 2.2, 1.4, 0)
        for x in (-6, 0, 6):
            k.window(x, 15.4, 1.8, 1.8, 1)
        k.door(-9.4, 1.6, 2.6, 0, 'green'), k.vent(9, 3.2, 1.0), k.vent(5.6, 3.2, 1.0)
        k.pipe([(15.2, -.3, 0), (15.2, -.3, 11)], .2, 'green'), k.box((0, -.16, 11.6), (35, .4, .5), 'trim')
    k.vault(-19.4, 19.4, -13.6, 16.6, 12, 11.5, 'green', 18, 'metal', t=.7)
    for y in np.linspace(-13.4, 16.4, 7):
        k.tube([(-19.5 * math.cos(a), y, 12 + 11.6 * math.sin(a)) for a in np.linspace(0, PI, 15)], .34, 'charcoal', 6, joint=False)
    k.ring((0, -13.9, 12), 19.2, .8, 'wall3', (0, 1, 0), 3, 4, arc=(-1, 1)) if False else None
    for s in (-1, 1):                                                        # leaves of the door, run back
        for i in range(2):
            k.box((s * (17.8 - i * 1.6), -14.4 - i * .5, 7), (4.6, .4, 13.6), 'gray' if i else 'steel', solid=i == 0)
        for q in range(4):
            k.box((s * 17.0, -14.8, 1.6 + 3.6 * q), (5.4, .3, .5), 'red' if q % 2 else 'bronze')
    for s in (-1, 1):                                                        # gantries inside
        k.box((s * 11.6, 4, 7.4), (4.2, 18, .3), 'bronze', solid=True)
        k.rail([(s * 9.5, -5, 7.55), (s * 9.5, 13, 7.55)], 1.0, False, 2.2, solid=False)
        for y in (-4, 4, 12):
            k.cyl((s * 9.8, y, .15), (s * 9.8, y, 7.3), .2, 'charcoal', solid=True)
        for y in (-1, 7):
            k.cyl((s * 9.5, y, 9), (s * 5.4, y, 9.4), .26, 'red'), k.lathe([(.5, 0), (.7, .3), (.4, .7)], 'steel', (s * 5.4, y, 9.4), 10, (-s, 0, 0))
    k.cyl((-16, 2, 17.6), (16, 2, 17.6), .5, 'red'), k.box((3, 2, 16.8), (2.6, 2, 1.4), 'charcoal'), k.cyl((3, 2, 16), (3, 2, 12.6), .08, 'charcoal', n=5)
    for x in (-13, 13):
        k.pod((x, -14.8, 11.4), .7)
    with k.push((0, -14.0, 0)):
        k.box((0, .3, 21.4), (15, .8, 3.2), 'wall3'), k.board((0, -.2, 21.4), 13, 2.4, (0, 5, 4, 1))
    for x, y in ((-6, 13), (-2, 13.4), (6, 13)):
        crates(k, (x, y, .15))


@house(13, 13, 'mil', 'tower')
def watch(k, v):
    """a watchtower"""
    foot(k, 12.6, 12.6, 1, .4)
    P = [(math.cos(TAU * i / 6) * 4.6, math.sin(TAU * i / 6) * 4.6) for i in range(6)]
    k.prism(P, .3, 9, 'wall2', foot=1.2), k.prism([(x * .82, y * .82) for x, y in P], 9, 21, 'wall', foot=.8)
    k.prism([(x * 1.02, y * 1.02) for x, y in P], 8.7, 9.4, 'wall3', .1)
    k.lathe_house([(3.8, 20.4), (6.0, 21.8), (6.0, 23), (5.6, 23.1)], 'wall3', n=18)
    k.rail([(math.cos(a) * 5.6, math.sin(a) * 5.6, 23) for a in np.linspace(0, TAU, 13)[:-1]], 1.05, True, 1.6)
    k.lathe_house([(3.2, 23), (3.2, 26.4)], 'glass', n=12)
    for i in range(12):
        a = TAU * i / 12
        k.cyl((math.cos(a) * 3.2, math.sin(a) * 3.2, 23), (math.cos(a) * 3.2, math.sin(a) * 3.2, 26.4), .1, 'charcoal', n=5)
    k.lathe_house([(5.0, 26.2), (5.0, 26.6), (2.0, 28.2), (.5, 28.8), (.1, 31)], 'red', n=18)
    for a in range(6):
        with k.push((0, 0, 0), 60 * a):
            with k.push((0, -3.35, 0)):
                for z in (12.5, 16.5):
                    k.window(0, z, .5, 1.4, 0)
    with k.push((0, -4.95, .4)):
        k.door(0, 1.4, 2.4, 0, 'green')
    k.lathe([(.5, 0), (1.0, .3), (1.0, 1.0), (.9, 1.05)], 'charcoal', (0, -6.0, 24.4), 14, (0, -.95, -.3)), k.lathe([(.88, 1.0), (.88, 1.04)], 'lamp', (0, -6.0, 24.4), 14, (0, -.95, -.3))
    k.pipe([(4.4, 2.6, 0), (3.9, 2.3, 9), (3.4, 2.0, 20)], .14)


# ================================================================== street furniture (also used inside the houses)
def table(k, o, stools=3):
    x, y, z = o
    k.lathe([(.34, 0), (.08, .1), (.07, .7), (.55, .74), (.55, .80)], 'wood2', o, 12)
    k.drum((x, y), .45, z, z + .8, 6)
    for i in range(stools):
        a = TAU * i / stools + .4
        k.lathe([(.18, 0), (.14, .06), (.12, .4), (.22, .44), (.22, .50)], 'red', (x + math.cos(a) * .95, y + math.sin(a) * .95, z), 8)
    k.lathe([(.07, 0), (.10, .08), (.05, .2), (.06, .24)], 'clay', (x + .15, y, z + .8), 7)


def crates(k, o, n=5):
    x, y, z = o
    for a, b, c, s, p in ((0, 0, 0, 1.1, 'wood2'), (1.15, .1, 0, .95, 'wood'), (.45, -.05, 1.1, .9, 'wood2'), (-.95, .3, 0, .8, 'green'), (.2, 1.05, 0, .9, 'wood'))[:n]:
        R = rot(k.r.uniform(-12, 12))
        k.box((x + a, y + b, z + c + s / 2), (s, s, s), p, R=R, solid=True)
        for q in (-.36, .36):
            k.box((x + a, y + b, z + c + s / 2 + q * s), (s * 1.04, s * 1.04, s * .09), 'charcoal', R=R)


def palm(k, o, h, lean=.6, n=11):
    x, y, z = o
    p = [(x + lean * t * t, y + .2 * math.sin(t * 2), z + h * t) for t in np.linspace(0, 1, 7)]
    for i in range(6):
        k.cyl(p[i], p[i + 1], .24 - .02 * i, 'trunk', .21 - .02 * i, 8), k.ring(p[i + 1], .22 - .02 * i, .05, 'wood', n=8, m=4)
    c = np.array(p[-1])
    for i in range(n):
        a = TAU * i / n + k.r.uniform(-.2, .2)
        L, up = k.r.uniform(2.1, 2.9), k.r.uniform(.3, 1.1)
        d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        P, F = [], []
        for j in range(6):
            t = j / 5
            m = c + d * L * t + V(0, 0, up * 2.2 * t - (up * 1.5 + 2.0) * t * t)
            w = .42 * math.sin(PI * min(1, .12 + t * .9)) ** .7 * (1 - .55 * t)
            P += [m - s * w - [0, 0, w * .7], m, m + s * w - [0, 0, w * .7]]
        for j in range(5):
            for q in (0, 1):
                f = (j * 3 + q, j * 3 + q + 1, j * 3 + q + 4, j * 3 + q + 3)
                F += [f, f[::-1]]
        k.add(P, F, 'leaf' if i % 3 else 'leaf2')
    for i in range(4):
        k.ball(c + [math.cos(i * 1.7) * .25, math.sin(i * 1.7) * .25, -.25], .16, 'ochre', 8, 5, 'goods')


def agave(k, o, r=.7, n=12):
    for i in range(n):
        a, e = TAU * i * .382, math.radians(28 + 50 * i / n)
        d = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        s = V(-math.sin(a), math.cos(a), 0)
        c = np.asarray(o, float)
        w = r * .16
        P = [c - s * w * .7, c + s * w * .7, c + d * r * .55 + s * w - [0, 0, .02], c + d * r * .55 - s * w - [0, 0, .02], c + d * r, c + d * r * .5 - [0, 0, w * .8], c - [0, 0, w * .5]]
        k.add(P, [(0, 1, 2, 3), (3, 2, 4), (6, 5, 2, 1), (0, 3, 5, 6), (5, 4, 2), (3, 4, 5)], 'leaf2' if i % 2 else 'leaf')


def stall_body(k, g, cloth=True):
    """a market stall: 0 fruit and jars, 1 cloth, 2 food with a stove, 3 machine parts"""
    w, d = 3.8, 2.0
    k.box((0, .1, .48), (w, 1.1, .95), 'wood', solid=True), k.box((0, .02, .98), (w + .2, 1.4, .09), 'wood2')
    for s in (-1, 1):
        for y in (-d / 2 - .1, d / 2 + .3):
            k.cyl((s * (w / 2 + .12), y, 0), (s * (w / 2 + .12), y, 2.75 if y > 0 else 2.4), .055, 'wood', n=6)
    if cloth:
        k.sheet([(-w / 2 - .4, d / 2 + .5, 2.85), (w / 2 + .4, d / 2 + .5, 2.85)], [(-w / 2 - .4, -d / 2 - .7, 2.35), (w / 2 + .4, -d / 2 - .7, 2.35)], 'cloth', 6, .12)
        k.sheet([(-w / 2 - .4, -d / 2 - .7, 2.35), (w / 2 + .4, -d / 2 - .7, 2.35)], [(-w / 2 - .4, -d / 2 - .74, 2.05), (w / 2 + .4, -d / 2 - .74, 2.05)], 'cloth', 4, 0, wave=.1)
    if g == 0:
        for i in range(4):
            x = -1.45 + i * .97
            k.box((x, -.1, 1.12), (.86, 1.0, .2), 'wood')
            for a in range(3):
                for b in range(3):
                    k.ball((x - .26 + a * .26, -.42 + b * .3, 1.27 + .05 * ((a + b) % 2)), .13, ('fruit', 'melon', 'plum', 'ochre')[i], 14, 10, 'goods')
        for x in (-1.2, .1, 1.3):
            k.lathe([(.16, 0), (.27, .28), (.2, .6), (.1, .7), (.13, .8)], 'clay', (x, .95, 0), 9)
    elif g == 1:
        for i in range(6):
            k.lathe([(.11, 0), (.11, .95)], ('red', 'indigo', 'ochre', 'teal', 'rose', 'cream')[i], (-1.6 + i * .5, -.4 + .1 * (i % 2), 1.14), 8, (.12, .98, .1), 'goods')
        k.cyl((-w / 2, .9, 2.25), (w / 2, .9, 2.25), .04, 'wood', n=5)
        for i in range(4):
            k.sheet([(-1.75 + i * .92, .88, 2.25), (-1.0 + i * .92, .88, 2.25)], [(-1.75 + i * .92, .95, 1.15), (-1.0 + i * .92, .95, 1.15)], ('rose', 'teal', 'ochre', 'indigo')[i], 4, .02, 'goods', wave=.03)
    elif g == 2:
        k.lathe([(.44, 0), (.5, .3), (.42, .5), (.46, .52)], 'charcoal', (-1.1, .05, 1.02), 12), k.lathe([(.40, .46), (.05, .5)], 'fruit', (-1.1, .05, 1.02), 12, cap=False)
        k.lathe([(.34, 0), (.4, .4), (.36, .42)], 'bronze', (.0, .1, 1.02), 12), k.cyl((1.0, .5, 1), (1.0, .5, 3.6), .09, 'charcoal')
        for i in range(5):
            k.lathe([(.05, 0), (.13, .08), (.12, .09)], 'cream', (.5 + i * .3, -.4, 1.03), 8)
        for i in range(3):
            k.lathe([(.17, 0), (.13, .05), (.12, .42), (.2, .46), (.2, .52)], 'red', (-1.2 + i * 1.2, -1.25, 0), 8)
    else:
        for i in range(12):
            x, y = -1.7 + .31 * i, -.35 + .32 * (i % 3)
            (k.ring((x, y, 1.1), .12, .045, 'steel', n=9, m=5) if i % 3 == 0 else k.cyl((x, y, 1.03), (x, y, 1.3), .09, 'bronze', n=6) if i % 3 == 1 else k.box((x, y, 1.13), (.2, .24, .2), 'red', 'goods'))
        k.lathe([(.28, 0), (.32, .1), (.32, .6), (.2, .75)], 'green', (1.3, .95, 0), 9)
    k.cyl((0, -d / 2 - .2, 2.3), (0, -d / 2 - .2, 2.15), .02, 'charcoal', n=4), k.pod((0, -d / 2 - .2, 1.9), .13)
