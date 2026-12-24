"""What grows and lies about in the open desert: dry grass, thorn, a creeping gourd, a fleshy rosette, loose stones. Small, light meshes that stand in
their thousands; the first UV holds how far a point swings in the wind (u: a number of its own for every stalk, v: height in metres)."""
from citykit import *

FLORA = {}
STRAW = ('#D9BC74', '#CDAA5C', '#E3CC8C', '#B8924C', '#D3B469')
SAGE = ('#8C9468', '#9DA277', '#7B835C', '#A9A982')
GRAIN = ('#DCC48C', '#CDAE70')
TWIG = ('#8A6A48', '#6E5238', '#A08058')
STONE = ('#C08E58', '#A97646', '#D2A56C', '#94663E')


def wild(n=1, far=60):
    def f(fn):
        for i in range(n):
            FLORA['wild_' + fn.__name__ + ('_' + 'abcd'[i] if n > 1 else '')] = dict(fn=fn, var=i, far=far)
        return fn
    return f


def blade(k, base, way, high, lean, wide, c0, c1, bits=3, droop=.35):
    """one stalk of grass: flat, tapering, bent over by its own weight; the foot is darker than the tip"""
    r = k.r
    d = V(math.cos(way), math.sin(way), 0)
    s = V(-math.sin(way + .5), math.cos(way + .5), 0)
    own = float(r.random())
    P, UV = [], []
    for i in range(bits + 1):
        t = i / bits
        p = V(*base, 0) + d * (lean * t + droop * lean * t * t) + V(0, 0, high * (t - .22 * droop * t * t))
        w = wide * (1 - t) ** .7
        P += [p - s * w / 2, p + s * w / 2] if i < bits else [p]
        UV += [(own, p[2])] * (2 if i < bits else 1)
    a, b = np.array(hexrgb(c0)), np.array(hexrgb(c1))
    for i in range(bits):
        t = (i + .5) / bits
        c = '#%02X%02X%02X' % tuple(int(q * 255) for q in a * (1 - t) + b * t)
        f = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if i < bits - 1 else (2 * i, 2 * i + 1, 2 * i + 2)
        k.add([P[q] for q in f], [tuple(range(len(f)))], c, 'leaf', [[UV[q] for q in f]])


def stone(k, p, r, c, flat=.62):
    q = k.r.normal(size=(9, 3))
    q /= np.linalg.norm(q, axis=1)[:, None]
    q *= k.r.uniform(.8, 1.1, 9)[:, None]
    k.hull_free(q * [r, r * .82, r * flat] + V(*p) + V(0, 0, r * flat * .45), c, 'paint')


def tidy(k):
    k.zones, k.quiet = (), 1


@wild(3)
def grass(k, v):
    tidy(k)
    n, hi, wd = ((15, .42, .030), (24, .78, .036), (9, .26, .026))[v]
    r = k.r
    for i in range(n):
        a = TAU * (i * .618) + r.uniform(-.3, .3)
        q = math.sqrt((i + .5) / n)
        h = hi * r.uniform(.65, 1.05) * (1.1 - .35 * q)
        blade(k, (math.cos(a) * q * hi * .16, math.sin(a) * q * hi * .16), a + r.uniform(-.4, .4), h, h * (.18 + .75 * q), wd * r.uniform(.8, 1.2), '#8E6C36', STRAW[r.integers(5)], 3 if v < 2 else 2)
    if v == 1:                                                                 # a few stand up with seed on them
        for i in range(4):
            a = r.uniform(0, TAU)
            h = hi * r.uniform(1.25, 1.5)
            b = (math.cos(a) * .05, math.sin(a) * .05)
            blade(k, b, a, h, h * .22, .016, '#A8854A', '#E3CC8C', 3, .2)
            t = V(*b, 0) + V(math.cos(a), math.sin(a), 0) * h * .25 + V(0, 0, h * .95)
            for j in range(5):                                                 # small round grains to both sides of the stalk; near the eye big pointed ones looked like paper
                e, q, z = a + PI / 2 + j * 2.4, 1 - .09 * j, h * .97 - .046 * j
                g = V(*b, 0) + V(math.cos(a), math.sin(a), 0) * h * (.25 - .010 * j) + V(0, 0, z)
                s_, o_ = V(math.cos(e), math.sin(e), 0) * .0125 * q, V(math.cos(e), math.sin(e), 0) * .010
                k.add([g + o_ + s_ * u + V(0, 0, w * q) for u, w in ((0, -.026), (1, -.011), (1, .012), (0, .030), (-1, .012), (-1, -.011))], [(0, 1, 2, 3, 4, 5)], GRAIN[j % 2], 'leaf', [[(.5, z)] * 6])


def twig(k, p, d, L, r0, c, depth, leaves):
    r = k.r
    q = p + d * L
    u, w, _ = frame(d)
    own = float(r.random())
    P = [p + u * r0, p - u * r0 * .5 + w * r0 * .87, p - u * r0 * .5 - w * r0 * .87, q]
    k.add(P, [(0, 1, 3), (1, 2, 3), (2, 0, 3)], c, 'leaf', [[(own, P[i][2]) for i in f] for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3))])
    if leaves:
        for i in range(leaves):
            t = p + d * L * r.uniform(.35, 1.02) + r.normal(size=3) * .018
            s = r.uniform(.028, .052)
            e, g = r.normal(size=3), r.normal(size=3)
            e, g = e / np.linalg.norm(e) * s, g / np.linalg.norm(g) * s * .55
            k.add([t - e, t - g, t + e, t + g], [(0, 1, 2, 3)], SAGE[r.integers(4)], 'leaf', [[(own, max(t[2], 0.))] * 4])
    if depth:
        for i in range(3 if depth > 1 else 2):
            e = d + r.normal(size=3) * .55
            e[2] = max(e[2], -.05) + .12
            twig(k, p + d * L * r.uniform(.5, .95), e / np.linalg.norm(e), L * r.uniform(.5, .75), r0 * .55, c, depth - 1, leaves)


@wild(2)
def thorn(k, v):
    """a: a low grey-green cushion, b: bare and dead, taller"""
    tidy(k)
    r = k.r
    for i in range(7 if v == 0 else 5):
        a = TAU * i * .618
        d = V(math.cos(a), math.sin(a), (.55 if v == 0 else 1.0) + r.uniform(0, .5))
        twig(k, V(math.cos(a) * .05, math.sin(a) * .05, -.03), d / np.linalg.norm(d), (.30 if v == 0 else .46) * r.uniform(.8, 1.15), .016 if v == 0 else .020, TWIG[r.integers(3)], 1 if v == 0 else 2, 6 if v == 0 else 0)


@wild()
def rosette(k, v):
    """thick pointed leaves in a ring, teal gone red at the tips"""
    tidy(k)
    r = k.r
    for ring, (n, L, up) in enumerate(((7, .40, .35), (6, .36, .75), (4, .28, 1.5))):
        for i in range(n):
            a = TAU * (i + .5 * ring) / n + r.uniform(-.1, .1)
            d = V(math.cos(a), math.sin(a), up * r.uniform(.8, 1.2))
            d /= np.linalg.norm(d)
            s = V(-math.sin(a), math.cos(a), 0)
            q = L * r.uniform(.85, 1.1)
            o = V(math.cos(a), math.sin(a), 0) * .04
            P = [o - s * .045, o + s * .045, o + d * q * .55 + s * .04, o + d * q * .55 - s * .04, o + d * q * .5 - V(0, 0, .03), o + d * q + V(0, 0, .03 * (1 if up < 1 else 0))]
            for f, c in (((0, 1, 2, 3), '#5E8478'), ((3, 2, 5), '#A8604A'), ((1, 0, 4), '#4A6A60'), ((2, 1, 4), '#4A6A60'), ((0, 3, 4), '#4A6A60'), ((3, 5, 4), '#7E4A3C'), ((5, 2, 4), '#7E4A3C')):
                k.add([P[j] for j in f], [tuple(range(len(f)))], c, 'leaf', [[(.5, 0.)] * len(f)])


@wild()
def gourd(k, v):
    """a vine that lies on the sand, with a few bitter melons nobody eats"""
    tidy(k)
    r = k.r
    for i, (a, L) in enumerate(((.3, 1.1), (2.2, .9), (4.4, 1.3))):
        p = V(0, 0, .02)
        for j in range(5):
            a += r.uniform(-.5, .5)
            q = p + V(math.cos(a), math.sin(a), 0) * L / 5
            s = V(-math.sin(a), math.cos(a), 0) * .010
            k.add([p - s, p + s, q + s, q - s], [(0, 1, 2, 3)], '#8C8A55', 'leaf', [[(.5, 0.)] * 4])
            for w in (-1, 1):
                o = q + s * 7 * w
                e, n = V(math.cos(a), math.sin(a), 0) * .055, s / .010 * .05
                k.add([q, o - e + n * w * .4 + (0, 0, .05), o + n * w + (0, 0, .035), o + e + n * w * .3 + (0, 0, .05)], [(0, 1, 2, 3) if w < 0 else (3, 2, 1, 0)], SAGE[r.integers(4)], 'leaf', [[(.4, .03)] * 4])
            p = q
        if i < 3:
            R = r.uniform(.07, .10)
            k.lathe([(R * .15, R * .02), (R * .8, R * .35), (R, R * .95), (R * .75, R * 1.6), (.004, R * 1.86)], ('#D8B65A', '#A9AE62', '#D8A04A')[i], (p[0], p[1], 0), 7, kind='paint', cap=False)


@wild(3, 80)
def stones(k, v):
    """a: a handful of small ones, b: a bigger one and what broke off it, c: flat shards"""
    tidy(k)
    r = k.r
    for i in range((6, 5, 6)[v]):
        a, q = TAU * i * .618, (.10 + .55 * i / 6) if v != 1 else (.0 if i == 0 else .34 + .12 * i)
        s = (r.uniform(.05, .13), (.30 if i == 0 else r.uniform(.06, .12)), r.uniform(.08, .17))[v]
        stone(k, (math.cos(a) * q, math.sin(a) * q, 0), s, STONE[r.integers(4)], (.66, .72, .28)[v])


@wild(4, 80)
def tuft(k, v):
    """two or three bushes that hold on to each other and to a stone, with grass in between: what stands alone out there does not stand long"""
    r = k.r
    G = ((('t0', 0, 0, 1.45), ('t0', .78, .30, 1.1), ('ro', .25, .82, 1.15), ('st', -.62, .35, 1.0)),
         (('t1', 0, 0, 1.25), ('t0', .62, -.42, 1.35), ('t0', -.55, -.55, 1.0), ('st', .10, .62, 1.7)),
         (('t0', 0, 0, 1.6), ('t0', -.86, .18, 1.2), ('gr', .55, .45, .9), ('gr', .30, -.72, .8), ('st', -.35, -.62, .8)),
         (('ro', 0, 0, 1.5), ('gr', .52, .20, 1.0), ('t1', -.48, .46, .85), ('st', .15, -.62, 1.3)))[v]
    for w, x, y, s in G:
        a = r.uniform(0, 360)
        with k.push((x, y, 0), a):
            R, t = k.xf[-1]
            k.xf[-1] = (R * s, t)
            if w[0] == 't':
                thorn(k, int(w[1]))
            elif w == 'ro':
                rosette(k, 0)
            elif w == 'gr':
                grass(k, 1)
            else:
                tidy(k)
                stone(k, (0, 0, 0), .20, STONE[r.integers(4)], .7)
                for i in range(3):
                    b = r.uniform(0, TAU)
                    stone(k, (math.cos(b) * .30, math.sin(b) * .30, 0), r.uniform(.04, .09), STONE[r.integers(4)], .7)
