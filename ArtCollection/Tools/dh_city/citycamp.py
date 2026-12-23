"""What people put up outside the city and in its back corners: the raiders' camps, sewn and bolted together out of what they took; the Empire's
field posts, all of one pattern; and the few things by which a gang marks a street as its own. Same kit, same material as the city."""
from citykit import *
from cityhouses import crates

CAMP = {}


def prop(n=1, far=260):
    def f(fn):
        for i in range(n):
            CAMP[fn.__name__ + ('_' + 'abcd'[i] if n > 1 else '')] = dict(fn=fn, var=i, far=far)
        return fn
    return f


HIDE = ('#B08A5E', '#9A6F48', '#C2A272', '#8A5A3E', '#A4553A')
RED, GREEN, OCHRE, BLACK = '#A8392B', '#46573F', '#C08A34', '#2A2426'


# ---------------------------------------------------------------------------------------------- marks, flat in x and z, seen from -y and from behind
def flat(k, pts, c, y=0., both=True):
    P = [(x, y, z) for x, z in pts]
    k.add(P, [tuple(range(len(P)))], c, 'goods')
    if both:
        k.add([(x, -y, z) for x, z in pts], [tuple(range(len(P)))[::-1]], c, 'goods')


def eye(k, x, z, r, y=-.03, both=True):
    """the raiders': an eye that has been awake too long"""
    a = np.linspace(0, PI, 10)
    lid = [(x - r * math.cos(t), z - .52 * r * math.sin(t)) for t in a] + [(x + r * math.cos(t), z + .52 * r * math.sin(t)) for t in a[1:-1]]
    flat(k, lid, RED, y, both)
    flat(k, [(x + .40 * r * math.cos(t), z + .40 * r * math.sin(t)) for t in np.linspace(0, TAU, 14, endpoint=False)], '#E8DCC0', y * 1.4, both)
    flat(k, [(x + .20 * r * math.cos(t), z + .20 * r * math.sin(t)) for t in np.linspace(0, TAU, 10, endpoint=False)], BLACK, y * 1.8, both)
    for s, L in ((-.5, .6), (0, .95), (.5, .7)):
        flat(k, [(x + (s - .07) * r, z - .5 * r), (x + (s * 1.1) * r, z - (.5 + L) * r), (x + (s + .07) * r, z - .5 * r)], RED, y, both)


def sun(k, x, z, r, c=GREEN, y=-.03, both=True):
    """the Empire's: a disc in eight rays"""
    flat(k, [(x + .42 * r * math.cos(t), z + .42 * r * math.sin(t)) for t in np.linspace(0, TAU, 18, endpoint=False)], c, y, both)
    for i in range(8):
        a = TAU * i / 8
        d, e = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        flat(k, [(x + d[0] * p + e[0] * q, z + d[1] * p + e[1] * q) for p, q in ((.54 * r, -.09 * r), (r, -.05 * r), (r, .05 * r), (.54 * r, .09 * r))][::-1], c, y, both)


def heron(k, x, z, r, c='#D2A24A', y=-.03, both=True):
    """the harbour gang's: a heron's wing, five feathers"""
    for i in range(5):
        a = math.radians(8 + 27 * i)
        L = r * (1.5 - .17 * i)
        o = (x - .62 * r, z - .55 * r)
        d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        flat(k, [(o[0] + d[0] * p * L + e[0] * q * r, o[1] + d[1] * p * L + e[1] * q * r) for p, q in ((.12, -.03), (.55, -.10), (.92, -.08), (1.0, .03), (.70, .10), (.12, .04))], c, y, both)


def skin(k, A, B, c, n=5, sag=.12, patches=2, wave=0.):
    """a sheet of hide or canvas between two edges, with a few patches sewn on"""
    k.sheet(A, B, c, n, sag, 'goods', .04, wave)
    a0, a1, b0, b1 = [np.asarray(p, float) for p in (*A, *B)]
    nrm = np.cross(a1 - a0, b0 - a0)
    nrm /= np.linalg.norm(nrm) + 1e-9
    if nrm[2] < 0:
        nrm = -nrm
    at = lambda u, w: a0 + (b0 - a0) * u + ((a1 + (b1 - a1) * u) - (a0 + (b0 - a0) * u)) * w - V(0, 0, sag * 4 * u * (1 - u))
    for _ in range(patches):
        u, w, s, t = k.r.uniform(.15, .75), k.r.uniform(.1, .72), k.r.uniform(.08, .15), k.r.uniform(.10, .2)
        q = [at(u, w), at(u, w + t), at(u + s, w + t * k.r.uniform(.8, 1.1)), at(u + s, w + .02)]
        P = [p + nrm * .06 for p in q]
        F = (0, 1, 2, 3) if np.dot(np.cross(P[1] - P[0], P[3] - P[0]), nrm) > 0 else (3, 2, 1, 0)
        k.add(P, [F], HIDE[int(k.r.integers(5))], 'goods')


def rope(k, a, b, r=.012):
    k.cyl(a, b, r, '#C8B48A', n=4, kind='goods')


def stake(k, p, d):
    k.cyl(np.asarray(p) - V(0, 0, .25), np.asarray(p) + V(d[0] * .08, d[1] * .08, .16), .03, 'wood', n=5)


def plate(k, x, z, w, h, c, y=0., roll=0., kind='metal'):
    """a piece of some machine's armour, its rivets along the edge"""
    with k.push((x, y, z), 0, roll):
        k.prism([(-w / 2, -.03), (w / 2, -.03), (w / 2, .03), (-w / 2, .03)], -h / 2, h / 2, c, .02, kind, solid=False)
        for i in range(3):
            for s in (-1, 1):
                k.lathe([(.035, 0), (.02, .025)], 'steel', ((i - 1) * w * .4, -.03, s * h * .42), 6, (0, -1, 0))


# ---------------------------------------------------------------------------------------------- raiders
@prop(2)
def camp_tent(k, v):
    """a low ridge tent for three, open in front"""
    L, w, h = ((4.2, 1.9, 2.1), (3.4, 1.6, 1.8))[v]
    c = (HIDE[0], HIDE[3])[v], (HIDE[2], HIDE[1])[v]
    k.cyl((0, -L / 2 - .3, h), (0, L / 2 + .2, h - .15), .045, 'wood2', n=6)
    for y, s in ((-L / 2, 1), (L / 2, 1)):
        for q in (-1, 1):
            k.cyl((q * w * .92, y, -.2), (-q * .16, y, h + .28 * (y < 0) + .12), .045, 'wood', n=6)
    for s in (-1, 1):
        skin(k, [(0, -L / 2 - .15, h), (0, L / 2 + .1, h - .15)], [(s * w, -L / 2 + .1, .02), (s * w, L / 2, .02)], c[s > 0], 6, .10, 3)
        for y in (-L * .35, L * .1, L * .42):
            rope(k, (s * w * .72, y, h * .28), (s * (w + .7), y, 0)), stake(k, (s * (w + .7), y, 0), (s, 0))
        P = [(s * w, y, z) for y in (-L / 2, L / 2) for z in (-.2, .1)] + [(s * .12, y, h - .05) for y in (-L / 2, L / 2)] + [(s * w * .9, y, -.2) for y in (-L / 2, L / 2)]
        k.hull(P)
    skin(k, [(0, L / 2, h - .15), (0, L / 2, h - .15)], [(-w, L / 2, 0), (w, L / 2, 0)], c[1], 4, 0, 1)
    k.hull([(-w, L / 2 - .05, 0), (w, L / 2 - .05, 0), (0, L / 2 - .05, h - .2), (-w, L / 2 + .1, 0), (w, L / 2 + .1, 0), (0, L / 2 + .1, h - .2)])
    skin(k, [(-.05, -L / 2 - .1, h - .1), (-w * .5, -L / 2 - .02, h * .5)], [(-w * .30, -L / 2 - .25, .05), (-w * .95, -L / 2 + .05, .02)], c[0], 4, 0, 0)
    for i, x in enumerate((-.62, .55)):                                          # beds
        k.box((x * w * .7, .25, .06), (.7, 2.0, .10), HIDE[(i * 2 + v + 1) % 5], 'goods', R=rot(6 * (-1) ** i)), k.lathe([(.12, -.3), (.12, .3)], ('#6A3A30', '#4F5A5E')[i], (x * w * .7, 1.2, .17), 8, (1, 0, 0), 'goods')
    rope(k, (0, -L / 2 - .3, h), (0, -L / 2 - 1.8, 0)), stake(k, (0, -L / 2 - 1.8, 0), (0, -1))


@prop(far=420)
def camp_yurt(k, v):
    """the chief's: a round tent hung on the ribs of a machine"""
    n, R, H = 12, 3.3, 2.1
    a = [TAU * (i + .5) / n - PI / 2 for i in range(n)]
    for i in range(n):
        p, q = a[i], a[(i + 1) % n]
        A, B = V(math.cos(p) * R, math.sin(p) * R, 0), V(math.cos(q) * R, math.sin(q) * R, 0)
        up, top = V(0, 0, H), V(0, 0, 3.7)
        skin(k, [top + A * .12, top + B * .12], [A * 1.08 + up, B * 1.08 + up], HIDE[(i * 2) % 3], 4, .16, 1)
        if i != n - 1:                                                           # the way in faces -y
            skin(k, [A + up, B + up], [A * 1.03, B * 1.03], HIDE[(i + 1) % 2 * 3], 3, 0, 1)
            k.hull([m + V(0, 0, z) for m in (A * .98, B * .98, A * 1.06, B * 1.06) for z in (-.2, H)])
        k.tube([A * 1.32 + V(0, 0, -.2), A * 1.22 + V(0, 0, 1.6), A * .86 + V(0, 0, 3.2), A * .30 + V(0, 0, 4.5)], .085 if i % 2 else .06, 'rust' if i % 2 else 'bronze', 6)
        for z, f in ((.9, 1.27), (2.3, 1.09)):
            k.ring(A * f + V(0, 0, z), .10, .03, 'steel', n=8, m=4)
    k.lathe([(.5, 3.65), (.42, 4.0), (.30, 4.1)], 'charcoal', n=10)
    for s in (-1, 1):
        skin(k, [(s * .95, -R * 1.02, H), (s * .5, -R * 1.02, H)], [(s * 1.05, -R * 1.1, .05), (s * .85, -R * 1.12, .05)], RED, 3, 0, 0)
    k.lathe([(1.05, 0), (1.0, .06)], '#6A3A30', (0, 0, 0), 16, kind='goods')
    k.lathe([(.5, 0), (.5, .5), (.44, .54)], 'wood2', (0, .4, 0), 12)
    k.box((0, 2.0, .28), (1.9, .9, .5), 'wood'), k.box((0, 2.0, .58), (2.0, 1.0, .14), RED, 'goods'), k.box((0, 2.42, 1.0), (1.8, .14, .9), HIDE[3], 'goods')
    for x in (-1.8, 1.8):
        k.pod((x, 1.0, 2.0), .16)
    with k.push((0, -R * 1.10, 2.72), 0, 0, 0):
        flat(k, [(-1.0, -.42), (1.0, -.42), (1.0, .5), (-1.0, .5)], '#D8C49A', -.01)
        eye(k, 0, .12, .56, -.03)


@prop(2)
def camp_lean(k, v):
    """a roof against the sun, with somebody's things under it"""
    w = 3.4
    for x in (-w / 2, w / 2):
        k.cyl((x, 1.0, -.3), (x, 1.05, 2.5), .06, 'wood', n=6, solid=True), k.cyl((x, -1.5, -.3), (x * 1.05, -1.55, 1.75), .05, 'wood2', n=6, solid=True)
        rope(k, (x * 1.05, -1.55, 1.7), (x * 1.3, -2.9, 0)), stake(k, (x * 1.3, -2.9, 0), (0, -1))
    skin(k, [(-w / 2 - .2, 1.15, 2.5), (w / 2 + .2, 1.15, 2.5)], [(-w / 2 - .2, -1.75, 1.7), (w / 2 + .2, -1.75, 1.7)], HIDE[v * 2 + 1], 7, .22, 4)
    skin(k, [(-w / 2, 1.05, 2.45), (w / 2, 1.05, 2.45)], [(-w / 2, 1.2, .3), (w / 2, 1.2, .3)], HIDE[2 - v], 5, 0, 3)
    k.block((0, 1.12, 1.1), (w, .16, 2.4))
    if v == 0:
        crates(k, (-.7, .3, -.02), 3), k.lathe([(.30, 0), (.34, .3), (.34, .7), (.30, .95)], 'rust', (1.15, .5, 0), 12)
        k.box((.95, -.55, .06), (.75, 1.6, .1), HIDE[4], 'goods')
    else:                                                                        # a workbench with a stripped engine on it
        k.box((0, .55, .86), (2.6, .75, .08), 'wood')
        for x in (-1.15, 1.15):
            k.box((x, .55, .42), (.1, .7, .84), 'wood2')
        k.lathe([(.2, -.45), (.27, -.3), (.27, .25), (.16, .45)], 'gray', (-.3, .5, 1.18), 12, (1, 0, .05)), k.ring((-.3, .5, 1.18), .29, .04, 'rust', (1, 0, 0), 14)
        k.box((.75, .55, 1.0), (.5, .35, .2), 'red'), k.cyl((.3, .4, .92), (.6, .75, .92), .02, 'steel', n=5), k.tube([(-1.0, .6, .9), (-1.1, .3, 1.0), (-1.2, .2, .4), (-1.1, .1, .02)], .03, 'charcoal', 5)
        k.block((0, .55, .45), (2.6, .75, .9))


@prop(3)
def camp_wall(k, v):
    """four metres of wall: armour and pipe, wired to posts"""
    k.r = np.random.default_rng(71 + v)
    for x in (-2, -.68, .66, 2):
        k.cyl((x, .12, -.5), (x + k.r.uniform(-.1, .1), .16, k.r.uniform(2.3, 2.9)), .075, 'rust', n=6)
        k.cyl((x, .15, 1.5), (x + .1, 1.1, -.1), .05, 'wood', n=5)
    for z in (.7, 1.7):
        k.cyl((-2.1, .04, z), (2.1, .04, z + k.r.uniform(-.1, .1)), .045, 'charcoal', n=6)
    x = -2.0
    C = ['rust', 'gray', 'green', 'red', 'ivory', 'bronze', 'charcoal', 'ochre']
    while x < 1.9:
        w = min(k.r.uniform(.6, 1.15), 2.1 - x)
        h = k.r.uniform(1.5, 2.3)
        plate(k, x + w / 2, h / 2 + k.r.uniform(-.05, .12), w * 1.06, h, C[int(k.r.integers(8))], -.05 - .05 * k.r.random(), k.r.uniform(-5, 5))
        x += w
    for _ in range(3):
        plate(k, k.r.uniform(-1.6, 1.6), k.r.uniform(.4, 1.8), k.r.uniform(.3, .6), k.r.uniform(.3, .6), C[int(k.r.integers(8))], -.16, k.r.uniform(-25, 25))
    if v == 1:
        with k.push((0, 0, 0)):
            eye(k, .2, 1.45, .62, -.20, False)
    for i in range(5):                                                           # what keeps people from climbing over
        q = -1.7 + .85 * i
        k.cyl((q, .1, 2.0), (q + k.r.uniform(-.25, .25), -.45, 2.75), .03, 'steel', .006, n=5)
    k.block((0, .02, 1.05), (4.1, .42, 2.5))


@prop(far=420)
def camp_gate(k, v):
    """two fingers of a dead machine, and a rope of rags between them"""
    for s in (-1, 1):
        p = [(s * 2.9, 0, -.5), (s * 3.2, 0, 1.6), (s * 2.9, 0, 3.4), (s * 1.9, 0, 4.7)]
        for i, r in enumerate((.42, .34, .24)):
            a, b = np.array(p[i]), np.array(p[i + 1])
            k.cyl(a, b, r, ('rust', 'gray', 'rust')[i], r * .78, 10, solid=True), k.lathe([(r * .9, -r * .7), (r * .9, r * .7)], 'charcoal', b, 10, (0, 1, 0))
            if i:
                k.cyl(a + V(-s * .3, .22, 0), b + V(-s * .1, .16, -.2), .05, 'steel', n=6)
        k.cyl(p[3], (s * 1.2, 0, 4.9), .15, 'charcoal', .02, 8)
    r = [(x, 0, 4.35 - .5 * (1 - (x / 2.2) ** 2)) for x in np.linspace(-2.2, 2.2, 9)]
    for a, b in zip(r[:-1], r[1:]):
        rope(k, a, b, .02)
    for i, q in enumerate(r[1:-1]):
        if i != 3:
            k.sheet([(q[0] - .13, 0, q[2]), (q[0] + .13, 0, q[2])], [(q[0] - .10, .03, q[2] - .55 - .2 * (i % 3)), (q[0] + .12, .05, q[2] - .5 - .2 * (i % 2))], (RED, HIDE[2], BLACK)[i % 3], 3, 0, 'goods')
    k.lathe([(.05, -.42), (.36, -.2), (.44, .05), (.30, .35), (.06, .45)], 'ivory', (0, -.02, 3.25), 12)      # the faceplate of the machine
    for s in (-1, 1):
        k.lathe([(.13, 0), (.08, .05)], RED, (s * .17, -.36, 3.32), 8, (0, -1, .1), 'goods')
    k.sheet([(-.4, .02, 3.0), (.4, .02, 3.0)], [(-.34, .05, 2.45), (.34, .05, 2.5)], RED, 3, 0, 'goods')


@prop(far=700)
def camp_tower(k, v):
    """a platform on four legs of pipe; one stands up there and looks out"""
    h, r = 4.6, 1.25
    for x in (-1, 1):
        for y in (-1, 1):
            k.cyl((x * r * 1.35, y * r * 1.35, -.5), (x * r, y * r, h + 2.3), .085, 'rust' if x * y > 0 else 'gray', n=7, solid=True)
    for i, (a, b) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))):
        f = lambda c, z: (c[0] * r * (1.35 - .35 * z / h), c[1] * r * (1.35 - .35 * z / h), z)
        k.cyl(f(a, .5), f(b, 2.4), .04, 'charcoal', n=5), k.cyl(f(b, 2.4), f(a, 4.3), .04, 'charcoal', n=5)
        A, B = V(a[0] * r, a[1] * r, 0), V(b[0] * r, b[1] * r, 0)
        if i != 1:
            k.cyl(A + V(0, 0, h + 1.0), B + V(0, 0, h + 1.0), .035, 'steel', n=5)
            m = (A + B) / 2
            with k.push((m[0], m[1], h + .5), math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))):
                plate(k, -.55, 0, 1.25, .9, ('green', 'gray', 'rust', 'red')[i], -.05, 3), plate(k, .65, -.06, 1.1, .85, ('rust', 'red', 'ochre', 'charcoal')[i], -.02, -4)
                k.block((0, 0, 0), (2 * r, .14, 1.0))
    k.box((0, 0, h - .05), (2 * r + .3, 2 * r + .3, .1), 'wood', solid=True)
    for i in range(12):                                                          # ladder on the open side
        k.cyl((r * 1.35 + .10 - .034 * i, -.24, .2 + .42 * i), (r * 1.35 + .10 - .034 * i, .24, .2 + .42 * i), .025, 'steel', n=5)
    for s in (-.26, .26):
        k.cyl((r * 1.35 + .14, s, -.1), (r + .04, s, h + .9), .035, 'charcoal', n=5)
    q = r * 1.25
    skin(k, [(-q, -q, h + 2.35), (q, -q, h + 2.2)], [(-q, q, h + 2.1), (q, q, h + 2.25)], HIDE[1], 6, .25, 4)
    k.pod((-r, -r - .3, h + 1.7), .18)
    k.sheet([(-.5, -r - .14, h + .95), (.5, -r - .14, h + .95)], [(-.45, -r - .2, h - .9), (.42, -r - .2, h - .7)], '#D8C49A', 4, 0, 'goods')
    with k.push((0, -r - .18, 0)):
        eye(k, 0, h + .28, .40, -.05, False)
    k.posts.append([0, 0, h, 270]) if hasattr(k, 'posts') else None


@prop(far=200)
def camp_fire(k, v):
    """a fire in a cut-down drum, stones, a pot, logs and a seat out of a wreck"""
    for i in range(11):
        a = TAU * i / 11
        k.ball((math.cos(a) * .78, math.sin(a) * .78, .06), .15 + .05 * (i % 3), 'gray', 6, 4, sz=.7)
    k.lathe([(.46, -.1), (.52, .36), (.47, .36), (.42, .1)], 'rust', n=12, cap=False), k.lathe([(.44, .2), (.05, .3)], 'soot', n=10, cap=False)
    for i in range(6):
        a = TAU * i / 6 + .3
        k.cyl((math.cos(a) * .36, math.sin(a) * .36, .2), (-math.cos(a) * .05, -math.sin(a) * .05, .62), .05, 'dark', n=5)
    for i in range(5):
        a = TAU * i / 5
        k.lathe([(.12, .22), (.09, .45), (.01, .72 + .1 * (i % 2))], 'lamp', (math.cos(a) * .14, math.sin(a) * .14, 0), 6)
    for i in range(3):
        a = TAU * i / 3 + .5
        k.cyl((math.cos(a) * 1.0, math.sin(a) * 1.0, -.1), (math.cos(a) * .06, math.sin(a) * .06, 1.75), .03, 'charcoal', n=5)
    k.cyl((0, 0, 1.7), (0, 0, 1.2), .012, 'charcoal', n=4), k.lathe([(.10, .82), (.24, .90), (.26, 1.08), (.22, 1.2)], 'charcoal', n=12)
    k.drum((0, 0), .85, -.2, .7, 8)
    for a, L in ((100, 1.7), (215, 1.5)):
        q = math.radians(a)
        with k.push((math.cos(q) * 2.0, math.sin(q) * 2.0, .2), a):
            k.lathe([(.20, -L / 2), (.22, 0), (.19, L / 2)], 'trunk', (0, 0, 0), 9, (0, 1, 0)), k.block((0, 0, 0), (.4, L, .4))
    q = math.radians(-20)
    with k.push((math.cos(q) * 2.1, math.sin(q) * 2.1, 0), -20):
        k.box((0, 0, .26), (.7, .7, .3), 'charcoal'), k.box((0, 0, .44), (.66, .66, .1), HIDE[4], 'goods'), k.box((.36, 0, .82), (.14, .66, .8), HIDE[4], 'goods', R=rot(0, 12))
    k.lights.append([0, 0, 1.0, 9, 6.0])


@prop(2)
def camp_supply(k, v):
    """what they took: crates of three different makers, drums, cans, a net over the heap"""
    if v == 0:
        crates(k, (-.5, 0, -.02), 5)
        for x, y, c in ((1.55, -.5, 'blue'), (1.7, .35, 'rust'), (2.35, -.1, 'red')):
            k.lathe([(.30, 0), (.32, .03), (.30, .3), (.32, .33), (.30, .6), (.32, .63), (.30, .92)], c, (x, y, 0), 12)
        skin(k, [(-1.3, -.7, 1.7), (1.0, -.7, 2.1)], [(-1.5, 1.4, .9), (1.2, 1.4, 1.0)], '#7E7450', 5, .1, 1)
    else:
        for i in range(3):
            k.lathe([(.30, 0), (.32, .03), (.30, .3), (.32, .33), (.30, .6), (.32, .63), (.30, .92)], ('green', 'rust', 'ochre')[i], (-.9 + .66 * i, 0, .32), 12, (0, 1, 0))
        k.lathe([(.30, 0), (.32, .3), (.30, .92)], 'gray', (-.55, 0, .88), 12, (0, 1, 0)), k.lathe([(.30, 0), (.32, .3), (.30, .92)], 'rust', (.1, 0, .88), 12, (0, 1, 0))
        for i in range(5):
            with k.push((1.25 + .02 * i, -.1 + .24 * i, .24), 4 * i):
                k.box((0, 0, 0), (.36, .17, .46), ('green', 'red', 'ochre')[i % 3], 'metal'), k.ring((0, 0, .27), .08, .02, 'charcoal', (0, 1, 0), 8, 4)
        k.box((.2, -1.0, .2), (1.6, .5, .4), 'green', 'metal'), k.box((.2, -1.0, .43), (1.64, .54, .08), 'charcoal'), k.box((-.45, -1.26, .24), (.12, .04, .14), 'steel'), k.box((.85, -1.26, .24), (.12, .04, .14), 'steel')


@prop(far=600)
def camp_banner(k, v):
    k.tube([(0, 0, -.5), (.06, 0, 2.4), (-.05, 0, 4.4), (.05, 0, 6.6)], .055, 'wood', 6), k.drum((0, 0), .1, -.3, 3, 6)
    k.cyl((-.95, 0, 6.05), (.98, 0, 6.2), .04, 'rust', n=6)
    k.sheet([(-.85, 0, 6.06), (.85, 0, 6.18)], [(-.78, .10, 3.2), (.70, .14, 3.55)], '#D8C49A', 7, 0, 'goods', wave=.05)
    with k.push((0, .04, 0)):
        eye(k, 0, 5.15, .66, -.09, False)
    with k.push((0, .04, 0), 180):
        eye(k, 0, 5.15, .66, -.09, False)
    k.lathe([(.05, -.2), (.17, -.1), (.2, .05), (.1, .2)], 'ivory', (.05, 0, 6.8), 9)
    for x, L in ((-.92, 1.3), (.95, 1.0)):
        k.sheet([(x - .08, 0, 6.1), (x + .08, 0, 6.1)], [(x - .05, .06, 6.1 - L), (x + .07, .08, 6.0 - L)], RED, 3, 0, 'goods')
    for i in range(5):
        k.ball((.3 * math.cos(i * 1.25), .3 * math.sin(i * 1.25), .02), .17, 'gray', 6, 4, sz=.7)


@prop(far=420)
def camp_wreck(k, v):
    """a wagon they caught: on its side skid, half its skin gone"""
    with k.push((0, 0, .25), 0, 0, 14):
        k.rbox((0, 0), (2.5, 6.4), .4, .4, 1.0, 'charcoal', .1, solid=False), k.block((0, 0, .8), (2.7, 6.4, 1.3))
        k.rbox((0, -2.2), (2.4, 2.0), .6, 1.0, 1.7, 'cream', .1, solid=False), k.block((0, -2.2, 1.6), (2.4, 2.0, 1.4))
        for x in (-1.1, 1.1):
            for y in (-3.05, -1.35):
                k.cyl((x, y, 1.6), (x * .86, y * .98, 2.6), .06, 'cream', n=6)
        k.box((0, -1.35, 2.6), (2.0, .14, .12), 'cream'), k.box((0, -3.0, 2.6), (2.0, .14, .12), 'cream')
        for y in (0, .9, 1.8, 2.7):
            k.tube([(-1.2, y, 1.0), (-1.15, y, 1.9), (0, y, 2.3), (1.15, y, 1.9), (1.2, y, 1.0)][:5 if y < 2 else 3], .045, 'rust', 6)
        plate(k, 0, 0, .1, .1, 'rust')
        with k.push((-1.22, .5, 1.5), -90):
            plate(k, 0, 0, 1.6, .9, 'cream', 0, 4)
        for y in (-2.0, .6, 2.6):
            k.lathe([(.30, -.42), (.46, -.25), (.46, .2), (.18, .42)], 'teal' if y != .6 else 'rust', (1.35, y, .45), 12)
    k.lathe([(.30, -.42), (.46, -.25), (.46, .2), (.18, .42)], 'teal', (-2.2, 1.4, .30), 12, (.9, .2, .3))
    for i in range(6):
        with k.push((k.r.uniform(-3, 2.6), k.r.uniform(-3.6, 3.6), .05), k.r.uniform(0, 180)):
            k.box((0, 0, 0), (k.r.uniform(.3, .8), k.r.uniform(.2, .4), .04), ('cream', 'rust', 'charcoal')[i % 3], 'metal', R=rot(0, k.r.uniform(-14, 14)))


@prop(far=300)
def camp_spikes(k, v):
    """beams welded crosswise: nothing on skids gets past"""
    for x in (-1.5, 0, 1.5):
        with k.push((x, .15 * x, .62), 20 * x):
            for d in ((1, 1, .9), (-1, 1, .9), (.1, -1.2, .9)):
                d = np.array(d) / np.linalg.norm(d)
                k.box((0, 0, 0), (.13, .13, 2.0), 'rust', R=np.stack(frame(d), 1))
        k.block((x, .15 * x, .5), (1.1, 1.1, 1.2))
    for z in (.5, .8):
        rope(k, (-1.5, -.3, z), (1.5, .1, z + .1), .015)


# ---------------------------------------------------------------------------------------------- the Empire in the field
@prop(far=420)
def post_tent(k, v):
    """a squad's tent: a pattern some office drew, and every one the same"""
    L, w, h = 6.0, 2.2, 2.7
    for y in np.linspace(-L / 2, L / 2, 4):
        k.tube([(-w, y, -.2), (-w, y, 1.55), (0, y, h), (w, y, 1.55), (w, y, -.2)], .045, 'steel', 6)
    for s in (-1, 1):
        k.sheet([(0, -L / 2 - .3, h + .05), (0, L / 2 + .3, h + .05)], [(s * (w + .3), -L / 2 - .3, 1.45), (s * (w + .3), L / 2 + .3, 1.45)], GREEN, 6, .06, 'goods')
        k.sheet([(s * (w + .3), -L / 2 - .3, 1.45), (s * (w + .3), L / 2 + .3, 1.45)], [(s * (w + .32), -L / 2 - .3, 1.18), (s * (w + .32), L / 2 + .3, 1.18)], OCHRE, 6, 0, 'goods')
        k.sheet([(s * w, -L / 2, 1.55), (s * w, L / 2, 1.55)], [(s * w * 1.02, -L / 2, 0), (s * w * 1.02, L / 2, 0)], '#59694C', 5, 0, 'goods')
        k.block((s * w, 0, .75), (.14, L, 1.7))
        for y in (-L / 2, 0, L / 2):
            rope(k, (s * (w + .3), y, 1.45), (s * (w + 1.2), y, 0)), stake(k, (s * (w + 1.2), y, 0), (s, 0))
        k.sheet([(s * w, -L / 2, 1.55), (s * .75, -L / 2, 2.25)], [(s * w, -L / 2, 0), (s * .95, -L / 2 - .06, 0)], '#59694C', 4, 0, 'goods'), k.block((s * 1.55, -L / 2, 1), (1.3, .12, 2))
    k.add([(-w, L / 2, 0), (w, L / 2, 0), (w, L / 2, 1.55), (0, L / 2, h), (-w, L / 2, 1.55)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], '#59694C', 'goods'), k.block((0, L / 2, 1.1), (2 * w, .12, 2.4))
    with k.push((0, L / 2 + .02, 0), 180):
        sun(k, 0, 1.35, .75, OCHRE, -.02, False)
    for x in (-1, 1):
        k.box((x * 1.45, 1.2, .38), (.8, 2.0, .08), '#8C7F5C', 'goods'), k.box((x * 1.45, 1.95, .48), (.6, .3, .12), 'cream', 'goods')
        for y in (.3, 2.1):
            k.box((x * 1.45, y, .18), (.7, .05, .36), 'steel')
        k.block((x * 1.45, 1.2, .22), (.8, 2.0, .45))
    k.pod((0, 0, 2.2), .14)


@prop(2, 420)
def post_wall(k, v):
    """a section of folding barricade: armour on a frame, a slot to fire through, ochre and green"""
    k.prism([(-1.5, -.09), (1.5, -.09), (1.5, .09), (-1.5, .09)], .06, 1.02, GREEN, .03, 'metal', solid=False)
    if v == 0:
        k.prism([(-1.5, -.09), (1.5, -.09), (1.5, .09), (-1.5, .09)], 1.18, 1.62, GREEN, .03, 'metal', solid=False)
        for x in (-1.35, -.45, .45, 1.35):
            k.box((x, .0, 1.1), (.14, .14, .24), 'steel')
    for i in range(6):
        flat(k, [(-1.42 + .48 * i, .72), (-1.20 + .48 * i, .72), (-1.06 + .48 * i, .96), (-1.28 + .48 * i, .96)], OCHRE, -.095, False)
    with k.push((0, 0, 0)):
        sun(k, .95, .42, .24, OCHRE, -.095, False)
    for x in (-1.1, 1.1):
        k.cyl((x, .09, 1.1), (x, 1.0, 0), .045, 'steel', n=6), k.box((x, .5, .03), (.1, 1.2, .06), 'steel')
        for z in (.2, .55, .9):
            k.lathe([(.035, 0), (.02, .03)], 'steel', (x * 1.2, -.09, z), 6, (0, -1, 0))
    k.block((0, 0, .8 if v == 0 else .5), (3.0, .26, 1.7 if v == 0 else 1.1))


@prop(far=900)
def post_mast(k, v):
    """the ear of the post: a lattice mast with a dish, a box of valves at its foot"""
    h = 9.5
    for i in range(3):
        a, b = TAU * i / 3, TAU * (i + 1) / 3
        f = lambda t, z: (math.cos(t) * (.42 - .026 * z), math.sin(t) * (.42 - .026 * z), z)
        k.cyl(f(a, -.3), f(a, h), .035, 'steel', n=5)
        for j in range(9):
            z = j * 1.05
            k.cyl(f(a, z), f(b, z + 1.05), .018, 'steel', n=4)
        k.cyl(f(a, h * .75), (math.cos(a) * 4.2, math.sin(a) * 4.2, 0), .012, 'charcoal', n=4), stake(k, (math.cos(a) * 4.2, math.sin(a) * 4.2, 0), (math.cos(a), math.sin(a)))
    k.drum((0, 0), .45, -.3, 4, 6)
    k.lathe([(.12, 0), (.55, .14), (.86, .42), (.92, .44), (.6, .10), (.05, -.05)], 'cream', (0, -.25, h - 1.4), 18, (0, -1, .35), 'metal'), k.cyl((0, -.25, h - 1.4), (0, -1.0, h - 1.15), .025, 'steel', n=5), k.ball((0, -1.0, h - 1.15), .07, RED, 8, 5, 'metal')
    k.cyl((0, 0, h), (0, 0, h + 1.8), .02, 'steel', n=4), k.lathe([(.09, 0), (.09, .16)], 'lamp', (0, 0, h + .1), 8)
    for z, w in ((h + .6, .7), (h + 1.0, .5), (h + 1.4, .34)):
        k.cyl((-w, 0, z), (w, 0, z), .014, 'steel', n=4)
    k.box((.9, .2, .5), (.8, .55, 1.0), GREEN, 'metal', solid=True), k.box((.9, -.1, .62), (.6, .04, .42), 'charcoal'), k.tube([(.5, .2, .8), (.3, .1, 1.2), (.2, 0, 1.6)], .03, 'charcoal', 5)
    for i in range(3):
        k.lathe([(.05, 0), (.05, .02)], ('lamp', OCHRE, 'lamp')[i], (.72 + .18 * i, -.12, .72), 8, (0, -1, 0))


@prop(2)
def post_crate(k, v):
    """ammunition, stacked as the manual says"""
    L = [(0, 0, 0), (1.32, 0, 0), (0, .72, 0), (1.32, .72, 0), (.2, .1, .5), (1.4, .3, .5)] if v == 0 else [(0, 0, 0), (.04, .02, .5)]
    for i, (x, y, z) in enumerate(L):
        with k.push((x - (.66 if v == 0 else 0), y - (.36 if v == 0 else 0), z), k.r.uniform(-3, 3)):
            k.box((0, 0, .24), (1.24, .62, .44), '#51613F', 'metal'), k.box((0, 0, .47), (1.28, .66, .06), OCHRE if i % 3 == 1 else '#3E4C33', 'metal')
            for s in (-1, 1):
                k.box((s * .44, 0, .24), (.05, .66, .48), 'steel'), k.box((s * .64, 0, .3), (.04, .24, .05), 'charcoal')
            sun(k, 0, .24, .13, OCHRE, -.315, False)
    if v == 1:
        for i in range(4):
            k.lathe([(.075, 0), (.075, .5), (.05, .62), (.005, .76)], 'bronze', (.9 + .17 * (i % 2), -.1 + .17 * (i // 2), 0), 9)


@prop(far=600)
def post_flag(k, v):
    k.lathe([(.32, -.3), (.30, .12), (.09, .2), (.06, 7.4)], 'steel', n=8), k.ball((0, 0, 7.5), .11, 'bronze', 8, 6), k.drum((0, 0), .12, -.3, 4, 6)
    k.sheet([(.06, 0, 7.2), (.06, 0, 5.5)], [(2.5, .22, 7.05), (2.45, .30, 5.45)], OCHRE, 8, .03, 'goods', wave=.03)
    with k.push((0, 0, 0), 5):
        sun(k, 1.24, 6.3, .62, GREEN, -.09, False)
    with k.push((0, 0, 0), 185):
        sun(k, -1.24, 6.3, .62, GREEN, -.09, False)


@prop(far=200)
def post_desk(k, v):
    """the officer's table: the map, the orders, the set. What a scout comes for"""
    k.box((0, 0, .78), (1.9, .95, .06), '#8A7450', 'goods')
    for x in (-.8, .8):
        k.cyl((x, -.4, 0), (x, .4, .76), .025, 'steel', n=5), k.cyl((x, .4, 0), (x, -.4, .76), .025, 'steel', n=5)
    k.box((-.25, -.05, .815), (1.1, .7, .008), 'paper', 'goods', R=rot(4)), k.box((-.4, .02, .822), (.35, .25, .006), '#BFA56B', 'goods', R=rot(12)), k.tube([(-.6, -.2, .825), (-.3, -.05, .825), (0, -.12, .825), (.15, .1, .825)], .006, RED, 4, 'goods')
    k.box((.65, .18, .98), (.46, .34, .34), GREEN, 'metal'), k.box((.65, .0, 1.0), (.36, .02, .2), 'charcoal'), k.lathe([(.05, 0), (.05, .02)], 'lamp', (.56, -.02, 1.03), 8, (0, -1, 0)), k.lathe([(.035, 0), (.03, .03)], OCHRE, (.74, -.02, .97), 8, (0, -1, 0), 'metal'), k.cyl((.82, .3, 1.1), (.85, .35, 1.9), .008, 'steel', n=4)
    k.lathe([(.05, 0), (.05, .10)], 'cream', (.32, -.3, .81), 9), k.lathe([(.12, 0), (.03, .02), (.02, .3), (.13, .32), (.09, .46)], 'bronze', (-.82, .3, .81), 9)
    k.box((.1, -.95, .44), (.42, .42, .05), GREEN, 'goods')
    for x in (-.1, .3):
        for y in (-1.13, -.77):
            k.cyl((x, y, 0), (x, y, .42), .018, 'steel', n=4)
    k.block((0, 0, .4), (1.9, .95, .8))


@prop(far=300)
def post_light(k, v):
    """a floodlight on three legs"""
    for i in range(3):
        a = TAU * i / 3
        k.cyl((math.cos(a) * .85, math.sin(a) * .85, -.05), (0, 0, 1.5), .03, 'steel', n=5)
    k.cyl((0, 0, 1.3), (0, 0, 3.5), .04, 'steel', n=6), k.drum((0, 0), .2, -.1, 3.4, 6)
    for s in (-1, 1):
        k.lathe([(.12, -.16), (.30, 0), (.34, .12), (.30, .12)], GREEN, (s * .38, -.05, 3.5), 12, (s * .25, -1, -.35), 'metal'), k.lathe([(.29, .10), (.02, .12)], 'lamp', (s * .38, -.05, 3.5), 12, (s * .25, -1, -.35), cap=False)
    k.cyl((-.45, 0, 3.5), (.45, 0, 3.5), .03, 'steel', n=5), k.box((.8, .5, .28), (.7, .45, .5), OCHRE, 'metal'), k.tube([(.8, .4, .5), (.4, .2, .1), (0, 0, .3), (0, .05, 3.4)], .018, 'charcoal', 4)


# ---------------------------------------------------------------------------------------------- the gangs
@prop(2, 240)
def gang_mark(k, v):
    """the heron's wing: hung between two houses' corners on a pole, or painted on a screen across the pavement"""
    if v == 0:
        k.lathe([(.26, -.3), (.24, .16), (.07, .22), (.05, 4.6)], 'charcoal', n=8), k.drum((0, 0), .14, -.3, 3, 6), k.cyl((-.1, 0, 4.4), (1.15, 0, 4.4), .03, 'bronze', n=5)
        k.sheet([(.08, 0, 4.36), (1.08, 0, 4.36)], [(.08, .05, 1.75), (1.08, .08, 1.95)], '#2C2A3A', 6, 0, 'goods', wave=.03)
        for a in (0, 180):
            with k.push((0, .02, 0), a):
                heron(k, .58 if a == 0 else -.58, 3.35, .42, y=-.07, both=False)
        k.pod((-.1, -.25, 3.9), .15)
    else:
        for i in range(3):
            with k.push((-1.05 + 1.05 * i, .18 * (i % 2), 0), (22, -22, 22)[i]):
                k.box((0, 0, .95), (1.08, .05, 1.8), '#2C2A3A', 'paint')
                for z in (.05, 1.86):
                    k.box((0, 0, z), (1.12, .08, .07), 'red')
                for x in (-.54, .54):
                    k.box((x, 0, .95), (.06, .08, 1.9), 'red')
                if i == 1:
                    heron(k, 0, 1.05, .40, y=-.035, both=False)
                k.block((0, 0, .95), (1.1, .12, 1.9))


@prop(far=160)
def gang_den(k, v):
    """where they sit: a brazier, a low table with cards and cups, cushions, a case of something not theirs"""
    k.lathe([(.05, .3), (.42, .42), (.46, .6), (.40, .6), (.3, .46)], 'bronze', (1.7, .6, 0), 12), k.lathe([(.36, .5), (.02, .56)], 'lamp', (1.7, .6, 0), 10, cap=False)
    for i in range(3):
        a = TAU * i / 3
        k.cyl((1.7 + math.cos(a) * .4, .6 + math.sin(a) * .4, 0), (1.7 + math.cos(a) * .2, .6 + math.sin(a) * .2, .42), .025, 'bronze', n=5)
    k.drum((1.7, .6), .46, -.1, .6, 8)
    k.box((0, 0, .02), (3.0, 2.4, .03), '#5C2F3A', 'goods'), k.box((0, 0, .03), (2.6, 2.0, .03), '#C99A45', 'goods'), k.box((0, 0, .04), (2.45, 1.85, .03), '#2C2A3A', 'goods')
    k.box((0, 0, .36), (1.1, .75, .06), 'wood'), k.block((0, 0, .2), (1.1, .75, .4))
    for x in (-.45, .45):
        k.box((x, 0, .18), (.06, .65, .34), 'wood')
    for i in range(6):
        k.box((-.3 + .11 * i, .06 * (-1) ** i, .395), (.07, .1, .006), 'paper', 'goods', R=rot(25 * i))
    for x, y in ((-.42, .25), (.40, -.24), (.42, .22)):
        k.lathe([(.035, .39), (.045, .46)], 'teal', (x, y, 0), 8)
    for x, y, c in ((-1.05, .1, 'red'), (0, -.9, 'ochre'), (.1, .95, 'indigo'), (1.0, -.35, 'plum')):
        k.lathe([(.26, 0), (.33, .08), (.26, .17)], c, (x, y, .05), 10, kind='goods')
    k.box((-1.5, 1.15, .28), (1.0, .6, .5), 'green', 'metal', solid=True), k.box((-1.5, 1.15, .55), (1.04, .64, .06), 'charcoal'), k.box((-1.5, .84, .3), (.3, .02, .2), 'paper', 'goods')
    k.lights.append([1.7, .6, .8, 5, 3.0])
