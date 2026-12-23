"""The Sun Gate: two unequal towers, a great arch with its doors standing open, and the wheel of the first machine set upright on top.
Drawn like the houses: the front looks along -Y, zero is the level of the road. The road itself is ground, nothing lies across it.
The opening is 28 m wide and 31 m high: the biggest walker passes with its weapons raised."""
from citykit import *

STONE, STONE2, STONE3, TRIM, PALE = '#E3C390', '#D3AC72', '#B98F5C', '#EFE0B8', '#F1E7CC'
RO, SP = 14., 17.                                       # half the opening, and where its arch springs
RP = 17.2                                               # half the hall behind it
TX = 68.                                                # the towers stand this far out, where the walls end


def arc(r, n, z=SP):
    return [(r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, PI, n + 1)]


def over(k, r, top, y0, y1, paint, n=24, kind='wall', w=None):
    """the masonry over an arch of radius r, up to a flat top"""
    A = arc(r, n)
    U = [(x if w is None else x / r * w, top) for x, _ in A]
    m = n + 1
    P = [(x, y, z) for y in (y0, y1) for S in (A, U) for x, z in S]
    F = []
    for i in range(n):
        F += [(i, i + 1, m + i + 1, m + i), (2 * m + i, 3 * m + i, 3 * m + i + 1, 2 * m + i + 1), (i, 2 * m + i, 2 * m + i + 1, i + 1), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i)]
    F += [(0, m, 3 * m, 2 * m), (n, 2 * m + n, 3 * m + n, m + n)]
    k.add(P, F, paint, kind)
    for i in range(0, n, 3):
        j = min(i + 3, n)
        lo = min(A[i][1], A[j][1])
        k.hull([(x, y, z) for y in (y0, y1) for x, z in ((A[i][0], A[i][1]), (A[j][0], A[j][1]), (A[i][0], top), (A[j][0], top))])


def band(k, r0, r1, y0, y1, paint, n=28, kind=None, foot=-5.):
    """an arch with its two legs"""
    def line(r):
        return [(r, foot)] + arc(r, n) + [(-r, foot)]
    I, O = line(r0), line(r1)
    m = len(I)
    P = [(x, y, z) for y in (y0, y1) for S in (I, O) for x, z in S]
    F = []
    for i in range(m - 1):
        F += [(i, i + 1, m + i + 1, m + i), (2 * m + i, 3 * m + i, 3 * m + i + 1, 2 * m + i + 1), (i, 2 * m + i, 2 * m + i + 1, i + 1), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i)]
    F += [(0, m, 3 * m, 2 * m), (m - 1, 3 * m - 1, 4 * m - 1, 2 * m - 1)]
    k.add(P, F, paint, kind)


def stones(k, r0, r1, y, d, n, a, b, every=1, skip=()):
    """wedge stones round an arch, standing out by turns"""
    for i in range(n):
        if i in skip:
            continue
        t0, t1 = PI * (i + .04) / n, PI * (i + .96) / n
        e = d * (1.0 if i % 2 else .62)
        P = [(math.cos(t) * r, q, SP + math.sin(t) * r) for q in (y, y - e) for t, r in ((t0, r0), (t1, r0), (t1, r1), (t0, r1))]
        k.add(P, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], a if i % 2 else b, 'wall')


def plate(k, r, z, a, w, h, paint='bronze', t=.22):
    """a riveted plate that somebody bent round the tower to keep it together"""
    d = math.degrees(w / r) / 2
    k.lathe([(r - .3, z - h / 2), (r + t, z - h / 2), (r + t, z + h / 2), (r - .3, z + h / 2)], paint, (0, 0, 0), 6, arc=(a - 90 - d, a - 90 + d))
    for i in range(5):
        for s in (-1, 1):
            q = math.radians(a - 90 + d * .9 * (i / 2 - 1))
            k.ball(((r + t) * math.cos(q), (r + t) * math.sin(q), z + s * h * .42), .13, 'charcoal', 6, 4)


def fin(k, r0, r1, z1, w, paint, z0=-5., rin=20.):
    """a buttress in the frame of a wall: leans in from r0 on the ground to r1 at z1"""
    P = [(s * q, -r, z) for s in (-1, 1) for r, z, q in ((r0, z0, w * .62), (r0 - .3, 2.2, w * .58), (r1, z1, w * .42), (r1 - 2.0, z1 + 2.4, w * .36), (rin, z1 + 2.4, w * .36), (rin, z0, w * .62))]
    n = 6
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    k.add(P, F, paint, 'wall')


def slit(k, x, z, w=.9, h=3.):
    with k.fitted(x, z, w, h):
        _slit(k, x, z, w, h)


def _slit(k, x, z, w, h):
    """a tall window deep in its frame, round at the top, with a sill"""
    n = 7
    T = [(x + w / 2 * math.cos(t), z + h / 2 + w / 2 * math.sin(t)) for t in np.linspace(0, PI, n)]
    L = [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2)] + T
    H = h + w / 2
    k.k += 1
    k.size(w, H)
    k.add([(a, -.10, b) for a, b in L], [tuple(range(len(L)))], 'glass', 'glass', [[((a - x) / w + .5, (b - z + h / 2) / H) for a, b in L]])
    k.size()
    t = .34
    O = [(x - w / 2 - t, z - h / 2), (x + w / 2 + t, z - h / 2)] + [(x + (w / 2 + t) * math.cos(q), z + h / 2 + (w / 2 + t) * math.sin(q)) for q in np.linspace(0, PI, n)]
    m = len(L)
    P = [(a, y, b) for y in (.3, -.42) for S in (L, O) for a, b in S]
    F = []
    for i in range(m):
        j = (i + 1) % m
        F += [(i, m + i, m + j, j), (2 * m + i, 2 * m + j, 3 * m + j, 3 * m + i), (i, j, 2 * m + j, 2 * m + i), (m + i, 3 * m + i, 3 * m + j, m + j)]
    k.add(P, F, TRIM, 'wall')
    k.box((x, -.34, z - h / 2 - .16), (w + 1.1, .9, .34), TRIM, 'wall')


def leaf(k, s):
    """one half of the door, swung in against the wall of the hall. s: which side"""
    y0, w = -11.2, 13.6
    x0, x1 = s * (RO + .5), s * (RO + 1.6)
    L = [(0, .25), (w, .25)] + [(w - (w - q), SP + math.sqrt(max(w * w - (w - q) ** 2, 0)) - .6) for q in np.linspace(w, 0, 13)]
    n = len(L)
    for a, b, paint, g in ((x0 + s * .30, x1, 'teal', 0.), ):
        P = [(x, y0 + q, z) for x in (a, b) for q, z in L]
        F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        k.add(P, F, paint, 'paint')
    k.block(((x0 + x1) / 2, y0 + w / 2, 11), (1.1, w, 22))
    X = x0 + s * .15
    top = lambda q: SP + math.sqrt(max(w * w - (w - q) ** 2, 0)) - .6
    for q in (.5, w * .5, w - .5):                                           # straps and studs
        k.box((X, y0 + q, .25 + (top(q) - .5) / 2), (.5, 1.0, top(q) - .5), 'bronze')
    for z in (1.0, 6.6, 12.2, 16.6):
        k.box((X, y0 + w / 2, z), (.42, w, 1.1), 'bronze')
        for i in range(9):
            k.ball((X - s * .22, y0 + .8 + i * (w - 1.6) / 8, z), .2, 'charcoal', 7, 4)
    for r, p in ((5.6, 'red'), (4.1, 'ochre')):                              # half of the sun that they make together
        k.ring((X, y0 + w - .2, 20.6), r, .32, p, (1, 0, 0), 18, 6, arc=(0, 180) if frame((1, 0, 0))[0][1] == 0 else (90, 270))
    k.lathe([(2.9, 0), (2.9, .5), (2.2, .8), (.1, .9)], 'red', (X, y0 + w - .3, 20.6), 20, (-s, 0, 0))
    for z in (4, 10, 15.5):                                                  # hinges
        k.cyl((x0 + s * 1.2, y0 - .4, z - 1.1), (x0 + s * 1.2, y0 - .4, z + 1.1), .7, 'charcoal', n=10)


def gear(k, c, r, t, paint='bronze', teeth=16, spin=0.):
    with k.push(c):
        k.lathe([(r * .98, 0), (r * .98, t), (r * .80, t), (r * .78, t * .55), (r * .34, t * .5), (r * .32, t * 1.25), (r * .12, t * 1.4)], paint, (0, 0, 0), 28, (0, -1, 0))
        k.ring((0, -t * .9, 0), r * .56, r * .05, 'red', (0, 1, 0), 22, 5)
        for i in range(teeth):
            a = 360. * i / teeth + spin
            q = math.radians(a)
            k.box((math.cos(q) * r * 1.05, -t * .5, math.sin(q) * r * 1.05), (r * .20, t, r * .17), paint, R=rot(0, -a))
        for i in range(6):
            q = TAU * i / 6 + .3
            k.box((math.cos(q) * r * .56, -t * .62, math.sin(q) * r * .56), (r * .46, t * .35, r * .13), 'charcoal', R=rot(0, -math.degrees(q)))


def house(k):
    """the gatehouse with the arch"""
    W, D, top = 43., 15., 45.
    for s in (-1, 1):                                                        # the piers, thinner where the hall is
        x0, x1 = RP, W
        k.box((s * (x0 + x1) / 2, 0, top / 2 - 3), (x1 - x0, 2 * D, top + 6), STONE, 'wall', solid=True)
        for y0, y1 in ((-D, -D + 3.4), (D - 3.4, D)):                        # in front and behind it comes in to the opening
            k.box((s * (RO + RP) / 2, (y0 + y1) / 2, SP / 2 - 3), (RP - RO + .02, y1 - y0, SP + 6), STONE, 'wall', solid=True)
            k.box((s * (RO + RP) / 2, (y0 + y1) / 2, (SP + top) / 2), (RP - RO + .02, y1 - y0, top - SP), STONE, 'wall', solid=True)
    over(k, RP, top, -D + 3.4, D - 3.4, STONE)
    for y0, y1 in ((-D, -D + 3.4), (D - 3.4, D)):
        over(k, RO, top, y0, y1, STONE)
    # ---- front and back dress
    for q, S in ((0, 1), (180, .8)):
        with k.push((0, 0, 0), q):
            y = -D
            band(k, RO - .05, RO + 1.5, y - 3.2 * S, y + .5, TRIM, kind='wall')
            band(k, RO + 1.5, RO + 2.5, y - 2.5 * S, y + .5, 'red')
            band(k, RO + 2.5, RO + 3.3, y - 2.7 * S, y + .5, 'bronze')
            band(k, RO + 3.3, RO + 6.6, y - 1.2 * S, y + .5, STONE2, kind='wall')
            stones(k, RO + 3.6, RO + 6.4, y - 1.1 * S, .9, 21, TRIM, STONE, skip=(10,))
            for s in (-1, 1):                                                # courses down the legs
                for i in range(6):
                    k.box((s * (RO + 5.0), y - 1.3 * S, 2.0 + i * 2.75), (2.8, 1.4 if i % 2 else 1.0, 2.35), TRIM if i % 2 else STONE, 'wall')
                k.box((s * (RO + 3.4), y - 2.0 * S, .1), (7.8, 5.2 * S, 3.4), STONE3, 'wall', solid=True)      # feet
                k.box((s * (RO + 3.4), y - 2.0 * S, 1.95), (8.2, 5.6 * S, .4), TRIM, 'wall')
            # keystone: the drop, in a ring
            k.hull_free([(x * w, y - d, z) for x in (-1, 1) for w, d, z in ((2.1, 4.0 * S, SP + RO + .8), (2.1, 0, SP + RO + .8), (3.1, 4.4 * S, SP + RO + 8.6), (3.1, 0, SP + RO + 8.6))], PALE)
            k.ring((0, y - 4.3 * S, SP + RO + 5.0), 2.0, .34, 'teal', (0, 1, 0), 24, 8)
            k.lathe([(1.5, 0), (1.5, .4), (.1, .9)], 'red', (0, y - 4.1 * S, SP + RO + 5.0), 20, (0, -1, 0))
            # the string courses and what carries the parapet
            for z, h, o, p in ((SP + RO + 9.4, .7, .8, TRIM), (24.0, .5, .5, STONE2)):
                for s in (-1, 1):
                    a, b = (9.0 if z > 30 else RO + 7.0), W
                    k.box((s * (a + b) / 2, y - o / 2, z), (b - a, o + .4, h), p, 'wall')
            for i in range(29):
                x = -W + 1.6 + i * (2 * W - 3.2) / 28
                k.hull_free([(x + u, y - v, z) for u in (-.45, .45) for v, z in ((-.3, 42.2), (.2, 42.2), (1.9, 44.6), (1.9, 45.2), (-.3, 45.2))], STONE3)
            k.box((0, y - .9, 45.6), (2 * W + .8, 3.0, .9), TRIM, 'wall')
            for i in range(20):                                              # the parapet: rounded teeth
                x = -W + 2.2 + i * (2 * W - 4.4) / 19
                if abs(x) < 7:
                    continue
                k.rbox((x, y - 1.6), (2.9, 1.2), .5, 45.9, 48.9, STONE, .5, 3, solid=False)
            k.box((0, y - 1.6, 46.7), (2 * W, .7, 1.5), STONE2, 'wall')
            # rows of small windows
            for s in (-1, 1):
                for i in range(6):
                    with k.push((s * (22.4 + i * 3.6), y, 0)):
                        slit(k, 0, 35.6, 1.0, 3.0)
                for i in range(4):
                    with k.push((s * (25.0 + i * 4.6), y, 0)):
                        slit(k, 0, 9.4, .8, 1.9)
            # the great cloths with the city's writing
            for s, c in ((-1, 0), (1, 2)):
                x = s * 31.
                k.cyl((x - 4.6, y - 1.5, 31.6), (x + 4.6, y - 1.5, 31.6), .22, 'bronze', n=8)
                for e in (-1, 1):
                    k.ball((x + e * 4.7, y - 1.5, 31.6), .42, 'red', 10, 6), k.cyl((x + e * 3.4, y + .2, 32.3), (x + e * 3.4, y - 1.5, 31.6), .12, 'charcoal', n=6)
                k.quad((x, y - 1.35, 23.4), 7.6, 15.6, 'paper', 'sign', (c + (4 if q else 0), 3, 1, 2))
                k.box((x, y - 1.12, 23.4), (7.9, .10, 15.9), PAINT['charcoal'], 'cloth')
                k.cyl((x - 4.0, y - 1.3, 15.4), (x + 4.0, y - 1.3, 15.4), .16, 'charcoal', n=7)
            # lanterns on arms beside the arch
            for s in (-1, 1):
                x = s * (RO + 8.6)
                k.tube([(x, y + .2, 21.4), (x, y - 3.4, 22.2), (x, y - 4.2, 21.0)], .16, 'bronze', 8), k.ring((x, y - 1.8, 21.8), .8, .10, 'bronze', (1, 0, 0), 14, 5)
                k.pod((x, y - 4.2, 18.6), 1.15)
    # ---- the sign over the keystone
    k.board((0, -D - 2.6, 42.9), 27.0, 6.0, (0, 0, 4, 1)), k.box((0, -D - 1.4, 42.9), (26, 2.4, 5.4), STONE3, 'wall')
    for s in (-1, 1):
        k.pod((s * 15.2, -D - 3.2, 41.6), .9), k.cyl((s * 15.2, -D, 44), (s * 15.2, -D - 3.2, 43.2), .10, 'charcoal', n=6)
    # ---- the hall
    for y in np.linspace(-D + 5.6, D - 5.6, 4):
        band(k, RP - .95, RP + .2, y - .75, y + .75, TRIM, kind='wall')
        band(k, RP - 1.15, RP - .85, y - .28, y + .28, 'bronze')
    for i, y in enumerate((-5.4, 0, 5.4)):                                   # lanterns from the vault
        k.cyl((0, y, SP + RP), (0, y, SP + 9.4), .07, 'charcoal', n=5), k.pod((0, y, SP + 7.0), 1.05)
    for s in (-1, 1):
        k.box((s * (RP - .35), 0, 1.0), (.9, 2 * D - 6.8, 2.6), STONE3, 'wall'), k.box((s * (RP - .4), 0, 2.4), (1.1, 2 * D - 6.8, .35), TRIM, 'wall')
        leaf(k, s)
        for y in (6.6, 9.4):                                                 # a watchman's door and window behind the leaf
            with k.push((s * RP, y, 0), -90 * s):
                k.box((0, -.6, 5.0), (1.9, .5, .3), TRIM, 'wall'), k.pod((0, -1.0, 6.2), .3)
        with k.push((s * (RP - .8), 8.0, 0), -90 * s):
            k.door(0, 1.5, 2.6, 1, 'red', step=False)
    k.box((0, 0, 45.4), (2 * W, 2 * D - 2, .8), STONE2, 'wall', solid=True)      # the walk on top


def wheel(k):
    """the wheel over the arch"""
    Z, R = 87., 34.
    c = V(0, 0, Z)
    # its cradle
    k.box((0, 0, 48.2), (15, 13, 5.6), STONE, 'wall'), k.box((0, 0, 51.2), (12, 11, 1.0), TRIM, 'wall'), k.box((0, 0, 52.4), (9, 9.6, 2.6), 'bronze')
    for s in (-1, 1):
        A = [(s * 37, 45), (s * 26, 45), (s * 21.5, 55.4), (s * 25.2, 65.8), (s * 30.4, 62.4)][::-s]
        P = [(x, y, z) for y in (-4.6, 4.6) for x, z in A]
        n = len(A)
        k.mass = True
        k.add(P, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], STONE, 'wall')
        k.mass = False
        for y in (-4.9, 4.9):
            k.cyl((s * 33.5, y, 46), (s * 27.0, y, 62), .7, 'bronze', n=8)
        k.box((s * 31, 0, 46.4), (15, 11, 2.0), TRIM, 'wall')
        for z in (50.4, 55.2):
            with k.push((s * 29.3, -4.6, 0)):
                slit(k, 0, z, .8, 1.5)
    k.ring(c, R, 3.3, PALE, (0, 1, 0), 72, 12, 'wall')
    k.ring(c, R - 4.0, 1.0, 'teal', (0, 1, 0), 60, 8)
    k.ring(c, R + 3.7, .75, 'bronze', (0, 1, 0), 60, 6)
    for y in (-3.1, 3.1):
        k.ring(c + V(0, y, 0), R + .6, .45, 'red', (0, 1, 0), 60, 6)
    for i in range(16):                                                      # clamps, with a lamp in every second one
        a = 360. * i / 16 + 11.25
        q = math.radians(a)
        d = V(math.cos(q), 0, math.sin(q))
        e = V(-d[2], 0, d[0])
        k.hull_free([c + d * (R + u) + e * w + V(0, h, 0) for u, w, h in [(u * a_, w * b_, h * c_) for u in (-1, 1) for w in (-1, 1) for h in (-1, 1) for a_, b_, c_ in ((4.5, 1.9, 3.1), (3.4, 2.3, 3.1), (3.4, 1.9, 4.2))]], STONE2 if i % 2 else STONE)
        for w in (-1, 1):
            k.ring(c + d * R + e * w * 2.5, 3.75, .35, 'bronze', e, 20, 6)
        k.box(c + d * (R + 4.0), (1.4, 5.0, 2.6), 'bronze', R=rot(0, -a))
        for y in (-1, 1):
            k.lathe([(1.15, 0), (1.15, .5), (.95, .7)], 'charcoal', c + d * R + V(0, y * 4.2, 0), 14, (0, y, 0)), k.lathe([(.85, 0), (.8, .25), (.1, .45)], 'lamp', c + d * R + V(0, y * 4.8, 0), 12, (0, y, 0))
    for i in range(8):                                                       # spokes
        a = TAU * i / 8
        d = V(math.cos(a), 0, math.sin(a))
        e = V(-math.sin(a), 0, math.cos(a))
        k.cyl(c + d * 6, c + d * (R - 4), 1.05, 'bronze', .75, 10)
        for s in (-1, 1):
            k.cyl(c + d * 7 + e * s * 2.4, c + d * 17.5, .28, 'charcoal', n=6)
        k.ball(c + d * 17.5, 1.5, 'red', 12, 8)
    k.ring(c, 17.5, .62, 'ivory', (0, 1, 0), 48, 8)
    for y in (-1, 1):                                                        # the hub, a sun on both sides
        k.lathe([(7.0, 0), (7.4, 1.6), (6.6, 2.6), (5.2, 3.0), (5.0, 3.6), (3.4, 4.8), (.1, 5.4)], 'red', c, 32, (0, y, 0))
        k.ring(c + V(0, y * 2.7, 0), 5.9, .35, 'ochre', (0, 1, 0), 30, 6)
        for i in range(16):
            q = TAU * i / 16
            k.ball(c + V(math.cos(q) * 6.9, y * 2.2, math.sin(q) * 6.9), .34, 'charcoal', 6, 4)
    for i, a in enumerate((205, 222, 239, 301, 318, 335)):                   # drops that hang inside the wheel
        q = math.radians(a)
        p = c + V(math.cos(q), 0, math.sin(q)) * (R - 5)
        if p[2] > 60:
            h = 3.0 + (i * 7) % 4
            k.cyl(p, p - V(0, 0, h), .07, 'charcoal', n=5), k.pod(p - V(0, 0, h + 1.6), .8)


def tower(k, s, H):
    """H > 0: the tall one with the dome; otherwise the lower one with the lantern"""
    tall = H
    with k.push((s * TX, 0, 0)):
        g = .22
        def groove(r0, z0, r1, z1, n):
            """a wall with shadow joints"""
            out = []
            for i in range(n):
                a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
                ra, rb = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
                out += [(ra, a + g), (rb, b - g), (rb - .28, b - g * .9), (rb - .28, b + g * .9)]
            return out
        N = 56
        k.lathe([(31.5, -7), (31.2, 1.6), (30.6, 2.4), (29.4, 2.6)], STONE3, n=N, kind='wall', cap=False)
        k.lathe([(29.4, 2.6)] + groove(29.2, 2.8, 27.6, 36, 5) + [(27.6, 36.4)], STONE, n=N, kind='wall', cap=False)
        k.lathe([(27.6, 36.2), (29.3, 37.2), (29.3, 38.6), (26.0, 39.2)], TRIM, n=N, kind='wall', cap=False)
        k.lathe([(29.36, 37.5), (29.36, 38.3)], 'teal', n=N, cap=False)
        k.drum((0, 0), 31, -7, 3, 14), k.drum((0, 0), 29.2, 3, 38.6, 14, 28.2)
        for i in range(16):                                                  # buttresses; none where the arch and the wall are
            a = 360. * (i + .5) / 16
            away = abs((a - (270 if s < 0 else 90) + 180) % 360 - 180), abs((a - (90 if s < 0 else 270) + 180) % 360 - 180)
            if away[0] < 26 or away[1] < 26:
                continue
            with k.push((0, 0, 0), a):
                fin(k, 33.6, 27.6, 27.5 if i % 2 else 23.0, 4.2, STONE2)
                k.box((0, -33.2, 1.1), (5.6, 2.4, 3.0), STONE3, 'wall', solid=True)
        def ringed(r, z, n, w, h, a0=0., only=None):
            for i in range(n):
                a = a0 + 360. * i / n
                if only and not only(a % 360):
                    continue
                with k.push((0, 0, 0), a), k.push((0, -r, 0)):
                    slit(k, 0, z, w, h)
        free = lambda a: abs((a - (270 if s < 0 else 90) + 180) % 360 - 180) > 38 and abs((a - (90 if s < 0 else 270) + 180) % 360 - 180) > 34
        ringed(27.86, 32.4, 32, 1.0, 2.6, 5.6, free)
        ringed(28.75, 12.2, 16, .9, 2.0, 0, free)
        # a door at the foot, with its own light, on the side of the desert
        with k.push((0, 0, 0), 22 * s), k.push((0, -30.4, 0)):
            k.rbox((0, .2), (6.4, 3.4), .8, -3, 6.2, STONE2, .3, 3), k.box((0, -.2, 6.4), (7.2, 3.6, .5), TRIM, 'wall')
            with k.push((0, -1.5, 0)):
                k.door(0, 2.0, 3.0, 1, 'red'), k.window(-2.3, 2.4, .7, 1.2), k.window(2.3, 2.4, .7, 1.2)
            for q in (-2.6, 2.6):
                k.pod((q, -2.3, 4.6), .32)
        for a, z, w, h, p in ((-38, 20, 7, 3.4, 'bronze'), (40, 33.6 - 15, 5, 5, 'green'), (152, 22, 8, 4, 'bronze'), (205, 14, 5, 3, 'rust')):
            plate(k, 28.5 - (z - 14) * .05, z, a, w, h, p)
        if tall:
            k.lathe([(26.0, 39.2)] + groove(25.6, 39.4, 24.4, 60, 3) + [(24.4, 60.2)], STONE, n=N, kind='wall', cap=False)
            k.drum((0, 0), 25.6, 38.6, 60, 14, 24.6)
            for i in range(24):                                              # flat ribs up to the gallery
                with k.push((0, 0, 0), 15. * i + 7.5):
                    k.box((0, -25.0, 50.2), (1.1, 1.6, 20.4), STONE2, 'wall'), k.box((0, -25.6, 61.4), (1.5, 3.4, 2.4), STONE3, 'wall', R=rot(0, 0, 24))
            ringed(25.1, 47.2, 24, 1.3, 4.2)
            ringed(24.7, 55.4, 24, .8, 1.5)
            k.lathe([(24.4, 60.0), (27.6, 62.6), (28.6, 63.0), (28.6, 64.4), (21.6, 64.6)], TRIM, n=N, kind='wall', cap=False)
            k.lathe([(28.66, 63.2), (28.66, 64.1)], 'red', n=N, cap=False)
            k.rail([(27.9 * math.cos(TAU * i / 28), 27.9 * math.sin(TAU * i / 28), 64.4) for i in range(28)], 1.3, True, 3.2, solid=False)
            for i in range(14):
                q = TAU * i / 14
                k.pod((27.9 * math.cos(q), 27.9 * math.sin(q), 67.2), .5), k.cyl((27.9 * math.cos(q), 27.9 * math.sin(q), 64.4), (27.9 * math.cos(q), 27.9 * math.sin(q), 66.6), .09, 'charcoal', n=5)
            k.lathe([(21.6, 64.6)] + groove(21.4, 64.8, 20.4, 84, 3) + [(20.4, 84.2)], STONE, n=N, kind='wall', cap=False)
            for i in range(18):
                with k.push((0, 0, 0), 20. * i), k.push((0, -21.3, 0)):
                    slit(k, 0, 71.4, 1.7, 5.0)
            for i in range(18):
                with k.push((0, 0, 0), 20. * i + 10):
                    k.box((0, -20.8, 74.2), (1.0, 1.4, 18.6), STONE2, 'wall')
            ringed(20.7, 80.6, 18, .9, 1.4)
            k.lathe([(20.4, 83.8), (23.4, 86.2), (23.8, 87.6), (23.8, 88.8), (20.0, 89.2)], TRIM, n=N, kind='wall', cap=False)
            k.lathe([(23.86, 87.7), (23.86, 88.6)], 'teal', n=N, cap=False)
            k.dome((0, 0, 89.0), 20.0, 15.5, 'teal', 16, 'bronze', 48)
            k.lathe([(4.6, 0), (4.6, 1.2), (3.0, 1.8), (2.8, 7.0), (4.2, 7.8), (4.3, 9.0), (1.4, 11.2), (.7, 14.0), (.25, 24)], PALE, (0, 0, 103.4), 20, kind='wall')
            k.lathe([(2.95, 2.4), (2.95, 6.4)], 'lamp', (0, 0, 103.4), 20, cap=False)
            k.ring((0, 0, 119), 1.5, .2, 'red', n=16), k.ring((0, 0, 121.4), 1.0, .16, 'red', n=14)
            for i in range(8):                                               # long drops on brackets below the dome
                with k.push((0, 0, 0), 45. * i + 22.5):
                    k.tube([(0, -23.0, 87.0), (0, -26.4, 88.0), (0, -27.2, 86.6)], .16, 'bronze', 7), k.pod((0, -27.2, 84.0), 1.25)
        else:
            k.lathe([(26.0, 39.2)] + groove(25.6, 39.4, 23.8, 54, 2) + [(23.8, 54.2)], STONE, n=N, kind='wall', cap=False)
            k.drum((0, 0), 25.6, 38.6, 54, 14, 23.8)
            ringed(25.0, 46.6, 20, 1.2, 3.6)
            for i in range(20):
                with k.push((0, 0, 0), 18. * i + 9):
                    k.box((0, -24.8, 46.8), (1.1, 1.6, 14.6), STONE2, 'wall'), k.box((0, -25.2, 55.0), (1.5, 3.2, 2.2), STONE3, 'wall', R=rot(0, 0, 24))
            k.lathe([(23.8, 53.8), (27.2, 56.2), (28.4, 56.6), (28.4, 58.2), (15.0, 58.4)], TRIM, n=N, kind='wall', cap=False)
            k.lathe([(28.46, 56.8), (28.46, 57.9)], 'red', n=N, cap=False)
            k.rail([(27.7 * math.cos(TAU * i / 28), 27.7 * math.sin(TAU * i / 28), 58.2) for i in range(28)], 1.3, True, 3.2, solid=False)
            k.lathe([(18.4, 58.2), (18.0, 59.6), (16.4, 60.0), (15.6, 61.0), (15.4, 70.4)], STONE, n=40, kind='wall', cap=False)
            for i in range(14):
                with k.push((0, 0, 0), 360. * i / 14), k.push((0, -15.7, 0)):
                    slit(k, 0, 64.8, 1.4, 4.0)
            k.lathe([(15.4, 70.0), (18.0, 72.2), (18.4, 73.4), (14.6, 73.8)], TRIM, n=40, kind='wall', cap=False)
            k.lathe([(14.7, 73.6), (.1, 73.7)], STONE3, n=40, kind='wall', cap=False)
            # the lantern: a cage of twelve posts round a light that is seen from far out
            k.lathe([(6.4, 73.6), (6.9, 75.0), (6.9, 82.0), (6.0, 83.6)], 'lamp', n=28, cap=False)
            for i in range(12):
                q = TAU * i / 12
                k.tube([(math.cos(q) * r, math.sin(q) * r, h) for r, h in ((13.4, 73.6), (13.8, 79), (12.6, 84.4))], .55, 'bronze', 8)
            for h in (77.4, 81.0):
                k.ring((0, 0, h), 13.8, .3, 'charcoal', n=36, m=6)
            k.lathe([(14.8, 84.2), (15.2, 85.0), (14.8, 86.0), (9.0, 90.2), (6.4, 91.0), (6.4, 92.4), (4.4, 95.0), (1.4, 97.0), (.8, 101), (.2, 110)], 'red', n=40, kind='paint')
            k.lathe([(6.5, 91.1), (6.5, 92.2)], PALE, n=28, kind='wall', cap=False)
            k.ring((0, 0, 86.0), 14.9, .3, 'bronze', n=40, m=6)
            # what the watch has collected on its terrace
            with k.push((0, 0, 58.3)):
                k.tank((0, -22.4, 0), 2.6, 5.2, 'green'), k.tank((5.6, -21.4, 0), 1.9, 3.6), k.dish((-15.2, -16.4, 0), 3.6, 40, 35), k.mast((16.0, -15.4, 0), 17, 4)
                k.tank((-3, 22.0, 0), 2.4, 4.4, 'ivory', band='teal'), k.dish((15.5, 15.5, 0), 2.6, 200, 40)
            k.pipe([(3.0, -27.6, 55.0), (3.0, -27.6, 40.6), (3.0, -30.4, 38.0), (3.0, -30.4, 27)], .42, 'bronze', 5.0)


def ropes(k):
    for s, z, q in ((1, 86, 58), (1, 66, 24), (-1, 71, 52), (-1, 58, 18)):
        a = math.radians(q)
        p0, p1 = V(s * (TX - (22 if s > 0 else 17)), 0, z), V(s * math.cos(a) * 37.6, 0, 87 + math.sin(a) * 37.6)
        P = [p0 + (p1 - p0) * t - V(0, 0, 14 * t * (1 - t)) for t in np.linspace(0, 1, 9)]
        k.tube(P, .20, 'charcoal', 6, joint=False)
        for i in (2, 4, 6):                                                  # pennants on the lower ropes
            if q < 30:
                k.pod(P[i] - V(0, 0, 2.2), .7), k.cyl(P[i], P[i] - V(0, 0, 1.0), .05, 'charcoal', n=4)


def gate(k, v=0):
    k.strict = False                                                         # its loopholes sit between ribs on purpose
    house(k), wheel(k), tower(k, 1, True), tower(k, -1, False), ropes(k)


GATE = dict(gate=dict(fn=gate, var=0, far=0))
