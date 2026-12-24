"""cityhangar : the bay behind the pages Mech and Research of the watch. The machine stands on the turntable at the origin and looks along -y, the camera
stands before it and sees the rear wall: a round gate under a dragon's back, and through it the desert with the city, painted flat like the background of a cel.
bay = the room, view = what lies outside (a mesh of its own, with a material that needs no light). Nobody walks here: no blocks."""
from citykit import *
import cityrooms as rooms
from cityrooms import shelves, FILL, case, barrel, tires, bottles, ladder, tools, bench, poster, arm
from citynew import star, fin, thruster, reactor, machine_leg, tiles, flag

CATALOG = {}
HALF, SPRING, CROWN, REAR, FRONT = 25., 11., 23.5, 15., -34.              # half the width, where the vault begins, its top, and the two ends
GATE, SILL = 12.6, 6.6                                                      # the gate: its radius, and the height of its middle


def thing(fn):
    CATALOG[fn.__name__] = dict(fn=fn, w=52, d=52, kinds=('stage',), var=0)
    return fn


def shell(k):
    """walls, vault and the rear wall with its round gate"""
    n = 36
    a = np.linspace(PI, 0, n + 1)
    out = [(-HALF, 0.)] + [(HALF * math.cos(q), SPRING + (CROWN - SPRING) * math.sin(q)) for q in a] + [(HALF, 0.)]
    low = -math.asin(min(1, (SILL - .9) / GATE))                             # the gate is a circle cut off by its threshold
    b = np.linspace(PI - low, low, n + 1)
    gate = [(GATE * math.cos(b[0]), .0)] + [(GATE * math.cos(q), SILL + GATE * math.sin(q)) for q in b] + [(GATE * math.cos(b[-1]), .0)]
    m = len(out)
    P = [(x, y, z) for y in (REAR, REAR + 2.2) for x, z in gate + out]
    F = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
    k.add(P, F, 'wall2', 'wall')
    R = [(x, y, z) for y in (REAR, REAR + 2.2) for x, z in gate]              # the thickness of the wall in the gate
    k.add(R, [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)], 'trim', 'wall')
    for r, t, y, p in ((GATE + .55, .55, REAR - .1, 'red'), (GATE + 1.35, .22, REAR - .12, 'bronze'), (GATE + .02, .16, REAR - .5, 'bronze')):
        k.ring((0, y, SILL), r, t, p, (0, 1, 0), 72, 8)
    for i in range(24):                                                      # rivets of the ring, and the plates of the dragon's back above it
        q = TAU * i / 24
        if SILL + math.sin(q) * (GATE + .55) > .6:
            k.lathe([(.17, 0), (.17, .10), (.08, .16)], 'bronze', (math.cos(q) * (GATE + .55), REAR - .62, SILL + math.sin(q) * (GATE + .55)), 8, (0, -1, 0))
    for i in range(15):
        q = math.radians(24 + 132 * i / 14)
        s = 1.0 + .75 * math.sin(math.pi * i / 14)
        o, d, u = V(math.cos(q) * (GATE + 1.5), REAR - .1, SILL + math.sin(q) * (GATE + 1.5)), V(math.cos(q), 0, math.sin(q)), V(-math.sin(q), 0, math.cos(q))
        k.hull_free([o + d * h * s + u * w * s + V(0, y, 0) for h, w in ((-.2, -.75), (-.2, .75), (.55, .85), (1.55, .30), (.95, -.35)) for y in ((-.34, .1) if h < .9 else (-.12, .05))], 'ivory' if i % 2 else 'cream', 'paint')
    # the vault and the walls at the sides, seen from within
    prof = out[1:-1]
    q = len(prof)
    k.add([(x, y, z) for y in (FRONT, REAR + .5) for x, z in prof], [(i, i + 1, q + i + 1, q + i) for i in range(q - 1)], 'green', 'metal')
    k.add([(x * 1.03, y, z * 1.03) for y in (FRONT, REAR + 2.2) for x, z in prof], [(i, i + 1, q + i + 1, q + i)[::-1] for i in range(q - 1)], 'green', 'metal')      # and from without, against the sun
    for s in (-1, 1):
        k.box((s * (HALF + .5), (FRONT + REAR) / 2, SPRING / 2), (1.0, REAR - FRONT + 4, SPRING + .4), 'wall2')
    k.box((0, FRONT - .5, 13), (2 * HALF + 4, 1.0, 28), 'wall3')
    k.box((0, (FRONT + REAR) / 2, -.5), (2 * HALF + 4, REAR - FRONT + 6, .96), 'wall3')
    for y in np.linspace(FRONT + 3, REAR - 1.2, 7):                          # ribs
        k.tube([(HALF * .985 * math.cos(t), y, SPRING + (CROWN - SPRING) * .985 * math.sin(t)) for t in np.linspace(0, PI, 25)], .42, 'charcoal', 6, joint=False)
        for s in (-1, 1):
            k.hull_free([(s * (HALF - a_), y + b_, z) for a_, z, w in ((0, 0, .9), (1.7, 0, .9), (0, SPRING + .6, .7), (.7, SPRING + .6, .7)) for b_ in (-w, w)], 'wall3', 'wall')
            k.box((s * (HALF - .7), y, SPRING - .2), (1.8, 1.9, .5), 'bronze')
            k.box((s * (HALF - 1.55), y, 1.0), (.5, 2.0, 2.0), 'red')


def turntable(k):
    """what the machine stands on"""
    k.lathe([(7.6, .02), (7.6, .10), (7.2, .14)], 'charcoal', n=64), k.lathe([(7.0, .10), (7.0, .42), (6.7, .56), (.01, .56)], 'gray', n=64), k.ring((0, 0, .50), 6.86, .07, 'bronze', n=64, m=6)
    k.lathe([(5.2, .565), (4.75, .57)], 'red', n=64, cap=False), k.lathe([(4.6, .565), (4.5, .57)], 'cream', n=64, cap=False), k.lathe([(1.5, .565), (1.2, .57)], 'bronze', n=40, cap=False)
    for i in range(16):
        q = TAU * i / 16
        with k.push((math.cos(q) * 6.0, math.sin(q) * 6.0, .57), math.degrees(q)):
            k.box((0, 0, 0), (1.15, .32, .03), 'ochre' if i % 2 else 'charcoal')
        k.lathe([(.16, 0), (.16, .10), (.09, .15)], 'lamp', (math.cos(q + .196) * 7.32, math.sin(q + .196) * 7.32, .12), 10, kind='lamp')
    for i in range(8):                                                       # joints of the plates
        q = TAU * i / 8 + .2
        k.box((math.cos(q) * 3.0, math.sin(q) * 3.0, .562), (3.0, .05, .012), 'charcoal', R=rot(math.degrees(q)))


def crane(k, s):
    """an arm that reaches for the machine from the gantry: shoulder, elbow, a claw with its lamp"""
    a, b, c = V(s * 14.6, 6.5, 11.2), V(s * 11.6, 5.0, 15.4), V(s * 7.4, 2.2, 14.0)
    k.lathe([(1.2, 0), (1.2, .3), (.8, .5), (.7, 2.2), (1.0, 2.4), (1.0, 3.0)], 'charcoal', (a[0], a[1], 8.2), 18), k.ball(a, .95, 'bronze', 16, 10)
    k.cyl(a, b, .62, 'red', .5, 14), k.cyl(a + V(s * .5, .5, .6), b + V(s * .5, .3, -.9), .16, 'steel', n=8), k.ball(b, .74, 'charcoal', 16, 10), k.cyl(b - V(0, .85, 0), b + V(0, .85, 0), .44, 'bronze', n=14)
    k.cyl(b, c, .46, 'red', .34, 14), k.lathe([(.50, 0), (.50, .35)], 'cream', b + (c - b) * .34, 14, tuple(c - b)), k.ball(c, .5, 'charcoal', 14, 9)
    d = V(-s * .55, -.35, -.75) / np.linalg.norm(V(.55, .35, .75))
    k.cyl(c, c + d * 1.0, .28, 'steel', .4, 12), k.lathe([(.38, 0), (.02, .03)], 'lamp', c + d * 1.02, 12, tuple(d), 'lamp', cap=False)
    u, v, _ = frame(d)
    for i in range(3):
        e = u * math.cos(TAU * i / 3) + v * math.sin(TAU * i / 3)
        k.tube([c + d * .8 + e * .35, c + d * 1.5 + e * .8, c + d * 2.1 + e * .42], .12, 'steel', 7)
    k.tube([a + V(0, .7, .2), (a + b) / 2 + V(s * .9, .8, -.2), b + V(s * .3, .8, .2), (b + c) / 2 + V(0, .6, .9), c + V(0, .3, .4)], .09, 'charcoal', 6)


def gantries(k):
    for s in (-1, 1):
        k.box((s * 18.6, -2, 8.0), (11.0, 32, .4), 'bronze'), k.box((s * 13.2, -2, 8.0), (.3, 32, .75), 'red')
        for i in range(16):
            k.box((s * 13.03, -17.0 + 2 * i, 8.0), (.04, .9, .55), 'charcoal' if i % 2 else 'cream')
        k.rail([(s * 13.3, -18, 8.2), (s * 13.3, 14, 8.2)], 1.1, False, 2.2)
        for y in (-17, -9, -1, 7, 13.5):
            k.cyl((s * 13.9, y, .0), (s * 13.9, y, 7.9), .30, 'charcoal', n=12), k.lathe([(.55, 0), (.55, .25), (.34, .5)], 'bronze', (s * 13.9, y, 0), 12), k.cyl((s * 13.9, y, 6.0), (s * 16.4, y, 7.8), .16, 'charcoal', n=8)
        crane(k, s)
        for i, y in enumerate((-14, -6, 2, 10.5)):                           # lamps under the gallery
            k.lathe([(.6, 0), (.2, .4), (.07, .5)], 'green', (s * 16.6, y, 6.9), 16), k.lathe([(.54, .03), (.003, .03)], 'lamp', (s * 16.6, y, 6.9), 14, kind='lamp', cap=False), k.cyl((s * 16.6, y, 7.3), (s * 16.6, y, 7.9), .03, 'charcoal', n=4)
        for y, p, q in ((-3, 'red', 'cream'), (9, 'indigo', 'ochre')):       # banners along the walls
            with k.push((s * (HALF - 2.2), y, 0), -90 * s):
                flag(k, 0, 19.0 if y > 0 else 18.4, 3.2, 6.6, p, q)


def stores(k):
    """what stands about: never before the machine, never higher than its knees in the middle"""
    with k.push((0, REAR - .1, 0)):
        for s in (-1, 1):
            with k.push((s * 19.4, 0, 0)):
                bench(k, (0, 0, 0), 3.4, 'red' if s > 0 else 'green'), tools(k, (0, -.04, 2.3), 3.2, 1.4), shelves(k, -4.4, -2.1, -.02, 0, 3.4, 5, FILL[3], .7, 'charcoal', 'steel'), shelves(k, 2.1, 4.4, -.02, 0, 3.4, 5, FILL[3], .7, 'charcoal', 'steel')
                poster(k, (0, -.05, 5.6), 5.2, 2.6, (0, 4, 4, 2) if s > 0 else (4, 4, 4, 2))
                star(k, (0, -.1, 12.4), 2.2, 'bronze', 'red', .24)
    machine_leg(k, (-18.6, 7.0, 0)), machine_leg(k, (18.8, -4.2, 0))
    for i in range(3):
        thruster(k, (17.4 + i * 1.7, 9.6 - .4 * i, 0), 1.35)
    for i in range(3):
        reactor(k, (-15.6 - i * 1.5, -1.8 + .3 * i, 0), 1.7)
    for x, y, h in ((-19.5, -4.0, 7.6), (-17.2, -5.2, 7.6), (18.2, 3.0, 7.6)):
        k.cyl((x, y, 7.9), (x, y, h - .2), .05, 'steel', n=5), arm(k, (x, y, h - .2), 1.25, 'ivory', 'red')
    for x, y, p, t in ((-11.6, 12.4, 'red', 'green'), (11.4, 12.6, 'green', 'wood2'), (-17.5, -12.5, 'wood2', 'red'), (17.6, -13.0, 'green', 'red')):
        case(k, (x, y, 0), 2.2, 1.6, 1.4, p), case(k, (x + .3, y + .1, 1.4), 1.5, 1.2, 1.0, t), case(k, (x + 1.9 * math.copysign(1, x), y - .3, 0), 1.2, 1.2, 1.0, 'wood')
    for x, y in ((-10.2, 11.2), (12.9, 10.6), (15.6, -9.6), (-15.9, -9.0)):
        [barrel(k, (x + dx, y + dy, 0), .45, 1.25, p) for dx, dy, p in ((0, 0, 'red'), (1.0, .2, 'green'), (.45, .9, 'rust'))]
    tires(k, (-20.6, -14, 0), 1.0, 4), tires(k, (20.8, 1.4, 0), 1.0, 4), ladder(k, (-20.4, 7.4, 0), 6.5, 80), ladder(k, (20.6, -4.0, 0), 6.5, -80)
    for s in (-1, 1):                                                        # shells for the guns in a rack
        for i in range(12):
            k.lathe([(.22, 0), (.24, .05), (.24, 1.3), (.20, 1.4), (.20, 1.7), (.11, 2.1), (.01, 2.25)], 'bronze' if i % 4 else 'red', (s * (9.0 + .56 * (i % 6)), 13.6 - .6 * (i // 6), .15), 14)
        k.box((s * 10.4, 13.3, .08), (3.6, 1.4, .16), 'wood')


def above(k):
    k.box((0, 3.0, 20.2), (2 * HALF - 8, .9, 1.2), 'red'), k.box((0, 3.0, 19.45), (2 * HALF - 8, 1.3, .22), 'charcoal'), k.box((0, 3.0, 20.9), (2 * HALF - 8, 1.3, .22), 'charcoal')
    for i in range(15):
        k.box((-19.6 + 2.8 * i, 2.5, 20.2), (.35, .12, 1.1), 'charcoal')
    k.box((4.0, 3.0, 18.7), (2.6, 2.2, 1.3), 'ochre'), k.cyl((4.0, 3.0, 18.2), (4.0, 3.0, 16.6), .09, 'steel', n=6), k.ring((4.0, 3.0, 16.1), .42, .12, 'steel', (0, 1, 0), 16, 7, arc=(-60, 240))
    for x in (-9.5, 0, 9.5):                                                 # the big lamps before the machine, that the camera does not see from below
        for y in (-12, -22):
            k.cyl((x, y, 23), (x, y, 19.8), .05, 'charcoal', n=4), k.lathe([(1.4, 0), (.5, .8), (.2, 1.1)], 'green', (x, y, 18.8), 18), k.lathe([(1.25, .08), (.003, .08)], 'lamp', (x, y, 18.8), 16, kind='lamp', cap=False)
    for s in (-1, 1):                                                        # chains that sag, and pipes along the vault
        P = [(s * (8 + 9 * t), 4.5, 18.9 - 3.2 * math.sin(PI * t) * (1.1 - t * .2)) for t in np.linspace(0, 1, 26)]
        for i in range(25):
            k.ring((np.array(P[i]) + P[i + 1]) / 2, .22, .055, 'steel', (0, 1, 0) if i % 2 else (0, 0, 1), 10, 5)
        k.tube([(s * 21.5, FRONT, 17.2), (s * 21.5, REAR, 17.2)], .32, 'bronze', 10), k.tube([(s * 22.4, FRONT, 15.8), (s * 22.4, REAR, 15.8)], .22, 'red', 8)


@thing
def bay(k, v):
    k.zones = ()
    k.indoor = 1
    shell(k)
    tiles(k, -24.6, 24.6, -30, REAR + 1.5, 0, 2.4, ('gray', '#A89E90', '#968C80'))
    for s in (-1, 1):                                                        # lanes on the floor
        k.box((s * 9.2, -8, .016), (.35, 44, .02), 'ochre')
        for i in range(10):
            k.box((s * 11.4, -20 + 3.0 * i, .016), (2.6, .6, .02), 'ochre' if i % 2 else 'charcoal', R=rot(28 * s))
    turntable(k), gantries(k), stores(k), above(k)


@thing
def view(k, v):
    """the desert outside, in flat layers from the back to the front; x is wide enough that no angle of the camera sees past it"""
    k.zones = ()
    H = lambda a, b, t: '#%02X%02X%02X' % tuple(int(round(255 * (p + (q - p) * t))) for p, q in zip(hexrgb(a), hexrgb(b)))
    order = [0]

    def flat(P, y, c):                                                       # each piece a hair before the one drawn before it, so that none of them flicker
        order[0] += 1
        k.add([(x, y - .004 * order[0], z) for x, z in P], [tuple(range(len(P)))], c, 'goods')
    S = ['#F6D59A', '#F3C98C', '#EDBf8E', '#D9BFA0', '#B4BCA6', '#86B0A8', '#5E9CA2', '#3F8496', '#2F6C86']
    n = 48
    for i in range(n):                                                       # the sky, from the haze up to the deep
        t = (i / n) ** .8 * (len(S) - 1)
        a, z0, z1 = int(t), -6 + 66 * i / n, -6 + 66 * (i + 1) / n
        flat([(-95, z0), (95, z0), (95, z1 + .1), (-95, z1 + .1)], 62, H(S[a], S[min(a + 1, 8)], t - a))
    sun = V(-10.5, 17.0)
    for r, c, y in ((9.6, '#F7DDA4', 61.8), (7.6, '#F9E4B0', 61.7), (6.0, '#F26B3A', 61.6)):
        flat([(sun[0] + r * math.cos(q), sun[1] + r * math.sin(q)) for q in np.linspace(0, TAU, 64, endpoint=False)], y, c)
    for i, (h, w) in enumerate(((-1.6, .34), (-2.9, .42), (-4.1, .5))):        # the lines the haze draws across the sun
        q = math.sqrt(36 - h * h)
        flat([(sun[0] - q - .3, sun[1] + h - w / 2), (sun[0] + q + .3, sun[1] + h - w / 2), (sun[0] + q + .3, sun[1] + h + w / 2), (sun[0] - q - .3, sun[1] + h + w / 2)], 61.5, '#F7DDA4')
    r = np.random.default_rng(7)
    for i, (x, z, w, c) in enumerate(((-34, 24, 26, '#F4E3BE'), (16, 28.5, 34, '#F1DDB8'), (30, 20, 22, '#F6E6C4'), (-22, 33, 20, '#CFDCC6'), (4, 12.2, 26, '#F6E0B0'), (48, 30, 26, '#D9E0C8'), (-52, 14, 22, '#F6E0B0'))):   # long clouds with a flat foot
        m = 9
        top = [(x - w / 2 + w * j / m, z + 1.5 * math.sin(PI * j / m) * (1.0 + .8 * r.random())) for j in range(m + 1)]
        P = [(x + w / 2, z), (x - w / 2, z)]
        for j in range(m):
            a, b = V(*top[j]), V(*top[j + 1])
            P += [tuple(a + (b - a) * t + V(0, .55 * math.sin(PI * t))) for t in np.linspace(0, 1, 6)[:-1]]
        flat(P, 60.8 - .1 * i, c), flat([(x - w * .38, z - .55), (x + w * .44, z - .55), (x + w * .40, z - .25), (x - w * .34, z - .25)], 60.0 - .1 * i, c)

    def ridge(y, z0, amp, step, c, seed, mesa=False):
        r = np.random.default_rng(seed)
        P, x = [(95, -8), (-95, -8)], -95.
        while x < 95:
            h = z0 + amp * r.uniform(.2, 1)
            w = step * r.uniform(.6, 1.5)
            if mesa:
                P += [(x, z0), (x + w * .16, z0 + (h - z0) * .55), (x + w * .22, h), (x + w * .62, h + r.uniform(-.1, .2)), (x + w * .70, z0 + (h - z0) * .5), (x + w * .84, z0)]
            else:
                P += [(x + w * t, z0 + (h - z0) * math.sin(PI * t) ** 1.6) for t in np.linspace(0, 1, 9)[:-1]]
            x += w
        P += [(95, z0)]
        for a, b in zip(P[2:-1], P[3:]):                                      # in upright strips: the outline is not convex
            if b[0] > a[0]:
                flat([(a[0], -8), (b[0], -8), b, a], y, c)
    ridge(58, 6.4, 5.2, 24, '#C98F7A', 3, True), ridge(56, 4.8, 3.6, 18, '#B9745F', 11, True)
    C = [('#8E5F5C', 53, 1.0), ('#6F4C55', 50, .82)]                          # the city on its rock: domes, towers with rings, and the wall
    r = np.random.default_rng(21)
    for c, y, f in C:
        x = -2.
        while x < 30:
            w, h = r.uniform(1.4, 3.2), r.uniform(3.0, 10.5) * f * (1.25 - abs(x - 15) / 26)
            b = 4.2
            kind = int(r.integers(4))
            flat([(x, 0), (x + w, 0), (x + w * .94, b + h), (x + w * .06, b + h)], y, c)
            m = x + w / 2
            if kind == 0:
                flat([(m + w * .62 * math.cos(q), b + h + w * .66 * math.sin(q)) for q in np.linspace(0, PI, 16)], y, c), flat([(m - .08, b + h), (m + .08, b + h), (m + .03, b + h + w * 1.3), (m - .03, b + h + w * 1.3)], y, c)
            elif kind == 1:
                flat([(m - w * .2, b + h), (m + w * .2, b + h), (m + .04, b + h + 4.4), (m - .04, b + h + 4.4)], y, c), flat([(m - w * .7, b + h * .84), (m + w * .7, b + h * .84), (m + w * .6, b + h * .92), (m - w * .6, b + h * .92)], y, c)
            elif kind == 2:
                flat([(m - w * .8, b + h - .2), (m + w * .8, b + h - .2), (m + w * .55, b + h + .5), (m - w * .55, b + h + .5)], y, c), flat([(m + w * .4 * math.cos(q), b + h + .5 + w * .4 * math.sin(q)) for q in np.linspace(0, PI, 12)], y, c)
            for j in range(int(h / 1.2)):
                if r.random() < .6:
                    q = x + w * r.uniform(.2, .7)
                    flat([(q, b + 1.1 * j + .5), (q + .22, b + 1.1 * j + .5), (q + .22, b + 1.1 * j + 1.0), (q, b + 1.1 * j + 1.0)], y - .1, '#F6C477')
            x += w * r.uniform(.75, 1.25)
        flat([(-6, -4), (36, -4), (34, 4.6), (-4, 4.6)], y - .2, H(c, '#5A3F4A', .25))
    ridge(46, 2.4, 2.6, 30, '#D9A25E', 5), ridge(41, 1.2, 2.2, 26, '#E6B66C', 8), ridge(35, -.4, 1.8, 22, '#F0C982', 13)
    flat([(-95, -8), (95, -8), (95, -.2), (-95, -.2)], 33, '#F0C982'), flat([(-95, -8), (95, -8), (95, -2.2), (-95, -2.2)], 30, '#F5D594')
    for p in ((0, -13, 14), (-12, -16, 11), (12, -16, 11), (-17, 4, 6), (17, 4, 6)):
        k.light(p, 30, 2200 if p[1] < 0 else 700)
    for x, z, s in ((-20, 20.5, 1.), (-17.6, 21.6, .8), (-23.4, 22.0, .7)):  # birds, or machines far away
        flat([(x - s, z + .35 * s), (x, z), (x, z + .16 * s), (x - s * .9, z + .45 * s)], 59, '#4A3B45'), flat([(x, z), (x + s, z + .35 * s), (x + s * .9, z + .45 * s), (x, z + .16 * s)], 59, '#4A3B45')
