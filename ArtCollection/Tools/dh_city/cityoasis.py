"""Five places far out in the desert where water stands. The land is not changed: each pool fills a hollow that is there already, and everything
round it is set at the height the land has at that spot. Two meshes an oasis: oasis_a holds water, palms, stones and one thing people left there
(the city's material); oasis_a_green holds reeds, grass and aloes, which bend in the wind (M_DH_Wild: seen from both sides, uv = own number, height).
Middle of the mesh: the middle of the pool, at the height of the water. (gen_oasis.py finds the hollows.)"""
from citykit import *
from cityhouses import palm
from cityflora import blade, stone, STONE

N = 4065
RAW = os.path.join(ROOT, 'ArtCollection', 'Environment', 'World', 'DH_World_Height.r16')
#              id, name on the map,        x      y    water level   palms, what stands there
SITES = dict(
    a=dict(name='Whale Pool', at=(-3265, -622), level=49.86, palms=34, left='wellhouse'),
    b=dict(name='Five Fingers Water', at=(3117, -257), level=15.22, palms=54, left='rest'),
    c=dict(name='Gorge Spring', at=(1898, -2176), level=26.62, palms=22, left='windpump'),
    d=dict(name='The Low Garden', at=(-690, 2949), level=-41.50, palms=26, left='shrine'),
    e=dict(name="Traveller's Eye", at=(3215, 3647), level=47.90, palms=25, left='wheel'))
REED = ('#7F9150', '#8FA35A', '#A3A860', '#6F8A4C')


def aloe(k, o, r=.7, n=12):
    """thick leaves in a spiral; still in the wind"""
    c = np.asarray(o, float)
    for i in range(n):
        a, e = TAU * i * .382, math.radians(24 + 52 * i / n)
        d = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        s, w = V(-math.sin(a), math.cos(a), 0), r * .085
        P = [c - s * w * .8, c + s * w * .8, c + d * r * .5 + s * w, c + d * r * .5 - s * w, c + d * r, c + d * r * .45 - V(0, 0, w * 1.5)]
        for f, q in (((3, 2, 1, 0), ('#7FA08A', '#8CA67C')[i % 2]), ((4, 2, 3), '#B9A05E'), ((1, 2, 5), '#547566'), ((0, 5, 3), '#547566'), ((2, 4, 5), '#547566'), ((3, 5, 4), '#547566')):
            k.add([P[j] for j in f], [tuple(range(len(f)))], q, 'leaf', [[(.5, 0.)] * len(f)])


def tall(k, *a, **q):
    """a stalk that is higher than desert grass bends no further than that does"""
    n = len(k.uv)
    blade(k, *a, **q)
    k.uv[n:] = [[(u, v * .55) for u, v in f] for f in k.uv[n:]]


def cattail(k, h):
    n = len(k.uv)
    k.cyl((0, 0, 0), (.05, 0, h * 1.12), .012, '#8C8A55', n=3, kind='leaf'), k.cyl((.045, 0, h * .92), (.05, 0, h * 1.06), .035, '#6E4B2E', n=6, kind='leaf')
    own = float(k.r.random())
    m = 0
    while m < len(k.v) and sum(len(q) for q in k.v[len(k.v) - m:]) < k.n - min(min(f) for f in k.f[n:]):
        m += 1
    flat = np.concatenate(k.v[len(k.v) - m:])
    first = k.n - len(flat)
    z0 = k.xf[-1][1][2]
    k.uv[n:] = [[(own, max(float(flat[q - first][2]) - z0, 0) * .55) for q in f] for f in k.f[n:]]


class Land:
    """the land round one pool, in metres from its middle and from the height of its water"""
    def __init__(self, s, R=72):
        z = np.memmap(RAW, '<u2', 'r', shape=(N, N))
        self.R = R
        i0, j0 = int(round((s['at'][1] + 4064) / 2)) - R // 2, int(round((s['at'][0] + 4064) / 2)) - R // 2
        self.o = (j0 * 2 - 4064 - s['at'][0], i0 * 2 - 4064 - s['at'][1])
        self.z = (np.asarray(z[i0:i0 + R + 1, j0:j0 + R + 1], float) - 32768) / 64 - s['level']
        # the water that hangs together with the lowest point
        self.wet = np.zeros(self.z.shape, bool)
        mid = self.z[R // 2 - 10:R // 2 + 11, R // 2 - 10:R // 2 + 11]
        q = np.unravel_index(mid.argmin(), mid.shape)
        todo = [(q[0] + R // 2 - 10, q[1] + R // 2 - 10)]
        while todo:
            i, j = todo.pop()
            if 0 <= i <= R and 0 <= j <= R and self.z[i, j] < 0 and not self.wet[i, j]:
                self.wet[i, j] = True
                todo += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
        w = np.argwhere(self.wet)
        self.shore = np.full(self.z.shape, 99.)                              # metres to the water
        for i in range(R + 1):
            for j in range(R + 1):
                self.shore[i, j] = math.sqrt(((w - (i, j)) ** 2).sum(1).min()) * 2
        for i, j in w:                                                       # inside the water: how far to dry land, below nought
            dry = np.argwhere(~self.wet[max(i - 9, 0):i + 10, max(j - 9, 0):j + 10]) + (max(i - 9, 0), max(j - 9, 0))
            self.shore[i, j] = -(math.sqrt(((dry - (i, j)) ** 2).sum(1).min()) * 2 if len(dry) else 18)

    def _at(self, A, x, y):
        u, v = min(max((x - self.o[0]) / 2, 0), self.R - .001), min(max((y - self.o[1]) / 2, 0), self.R - .001)
        j, i = int(u), int(v)
        u, v = u - j, v - i
        return float(A[i, j] * (1 - u) * (1 - v) + A[i, j + 1] * u * (1 - v) + A[i + 1, j] * (1 - u) * v + A[i + 1, j + 1] * u * v)

    def h(self, x, y):
        return self._at(self.z, x, y)

    def far(self, x, y):
        return self._at(self.shore, x, y)

    def water(self, k):
        """a flat sheet over every square of the land that has a wet corner: the land itself cuts the shore out of it"""
        c = self.wet[:-1, :-1] | self.wet[1:, :-1] | self.wet[:-1, 1:] | self.wet[1:, 1:]
        done = np.zeros(c.shape, bool)
        for i in range(self.R):
            j = 0
            while j < self.R:
                if not c[i, j] or done[i, j]:
                    j += 1
                    continue
                w = 1
                while j + w < self.R and c[i, j + w] and not done[i, j + w]:
                    w += 1
                h = 1
                while i + h < self.R and c[i + h, j:j + w].all() and not done[i + h, j:j + w].any():
                    h += 1
                done[i:i + h, j:j + w] = True
                x0, y0 = self.o[0] + 2 * j, self.o[1] + 2 * i
                k.add([(x0, y0, 0), (x0 + 2 * w, y0, 0), (x0 + 2 * w, y0 + 2 * h, 0), (x0, y0 + 2 * h, 0)], [(0, 1, 2, 3)], 'water', 'water')
                j += w
        return int(c.sum()) * 4

    def flat(self, r, near, wide, r0=0., angle=None):
        """the levellest round spot of the radius, between so many metres from the water"""
        best = None
        for i in range(0, self.R, 1):
            for j in range(0, self.R, 1):
                x, y = self.o[0] + 2 * j, self.o[1] + 2 * i
                f = self.shore[i, j]
                if not near <= f <= wide:
                    continue
                q = [self.h(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, TAU, 8, endpoint=False)] + [self.z[i, j]]
                e = max(q) - min(q) + (.4 if min(q) < .15 else 0) + .02 * f
                if best is None or e < best[0]:
                    best = (e, x, y, min(q), max(q))
        return best[1:]


# ---------------------------------------------------------------------------------------------- what people left there
def wellhouse(k):
    """a small whitewashed dome over a well, open to four sides"""
    k.lathe([(3.3, -1.6), (3.25, .22), (3.15, .28), (.1, .28)], 'wall3', n=20), k.drum((0, 0), 3.25, -1.6, .28, 12)
    for i in range(4):
        with k.push(yaw=45 + 90 * i):
            k.rbox((2.35, 0), (.8, 1.5), .16, .2, 2.5, 'wall')
    k.lathe([(2.9, 2.45), (2.95, 2.8), (2.75, 2.95), (2.6, 3.5), (2.1, 4.3), (1.2, 4.95), (.3, 5.2), (.18, 5.5), (.02, 5.9)], 'wall', n=24, cap=False)
    k.lathe([(2.96, 2.6), (2.99, 2.68), (2.96, 2.76)], 'teal', n=24, cap=False)
    k.lathe([(2.2, 3.4), (2.6, 2.45), (2.9, 2.45)], 'wall2', n=24, cap=False)
    P = [(2.55 * math.cos(t), 2.55 * math.sin(t), 2.62) for t in np.linspace(0, TAU, 20, endpoint=False)]
    k.add(P, [tuple(range(20))[::-1]], 'wall2')
    k.drum((0, 0), 2.9, 2.5, 3.6, 10), k.drum((0, 0), 2.2, 3.6, 5.0, 8)
    k.lathe([(.95, .28), (.95, 1.0), (1.02, 1.05), (1.02, 1.14), (.74, 1.14), (.74, .5)], 'stone', n=16, cap=False), k.lathe([(.74, .62), (.02, .62)], 'water', n=16, cap=False), k.drum((0, 0), 1.0, .2, 1.14, 10)
    k.cyl((-.9, 0, 2.2), (.9, 0, 2.2), .07, 'wood', n=7), k.cyl((0, 0, 2.2), (0, 0, 1.3), .015, 'charcoal', n=4), k.lathe([(.11, 0), (.15, .26), (.14, .26), (.10, .02)], 'bronze', (0, 0, 1.05), 9)
    for x, y, s, c in ((1.5, -.9, .6, 'clay'), (1.75, -.35, .45, 'teal')):
        k.lathe([(.22 * s, 0), (.42 * s, .45 * s), (.36 * s, .85 * s), (.17 * s, 1.02 * s), (.2 * s, 1.12 * s), (.1 * s, 1.05 * s)], c, (x, y, .28), 11)


def rest(k):
    """where the caravans stop: two sails on poles, benches of clay, a trough for thirsty engines"""
    for x, y, yaw, c, d in ((0, 0, 0, 'cream', 'rose'), (6.6, 1.2, 24, 'indigo', 'cream')):
        with k.push((x, y, 0), yaw):
            for sx in (-1, 1):
                for sy, h in ((-1, 2.7), (1, 3.5)):
                    k.cyl((sx * 2.5, sy * 1.9, -1.4), (sx * 2.62, sy * 2.0, h), .07, 'wood', .055, 7), k.drum((sx * 2.55, sy * 1.95), .08, -1.4, h, 6)
            for j in range(4):
                a, b = -2.62 + 1.31 * j, -2.62 + 1.31 * (j + 1)
                k.sheet(((a, -2.0, 2.7), (b, -2.0, 2.7)), ((a, 2.0, 3.5), (b, 2.0, 3.5)), (c, d)[j % 2], 6, .22, 'cloth', .03)
    for x, y, w, yaw in ((-1.2, 1.0, 2.2, 0), (1.3, 1.0, 2.2, 0), (6.3, 2.2, 2.6, 24)):
        with k.push((x, y, 0), yaw):
            k.rbox((0, 0), (w, .62), .12, -1.0, .44, 'wall3', .05), k.box((0, -.02, .48), (w * .9, .52, .08), ('red', 'teal', 'ochre')[int(abs(x)) % 3], 'cloth'), k.seat((-w * .25, -.05, .52), 0), k.seat((w * .25, -.05, .52), 0)
    k.lathe([(.62, -.8), (.62, .34), (.60, .38), (.05, .38)], 'stone', (.1, -.55, 0), 14)
    k.lathe([(.10, 0), (.17, .10), (.15, .19), (.05, .22)], 'bronze', (-.1, -.5, .38), 10), k.lathe([(.05, 0), (.06, .09), (.05, .09)], 'cream', (.32, -.7, .38), 8)
    with k.push((-5.2, -.4, 0), 78):
        k.rbox((0, 0), (3.4, 1.1), .14, -1.0, .72, 'wall2', .05, top='wall3'), k.box((0, 0, .735), (3.0, .74, .02), 'water', 'water')
        k.tube([(1.45, .75, -1), (1.45, .75, 1.35), (1.1, .1, 1.35), (1.1, .1, 1.1)], .05, 'bronze', 7)


def windpump(k):
    """an iron windmill that has lifted water for eighty years and squeaks"""
    H = 8.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl((sx * 1.5, sy * 1.5, -1.6), (sx * .28, sy * .28, H), .075, 'gray', .06, 6), k.hull([(sx * 1.5 + a, sy * 1.5 + b, -1.6) for a in (-.1, .1) for b in (-.1, .1)] + [(sx * 1.05 + a, sy * 1.05 + b, 2.6) for a in (-.1, .1) for b in (-.1, .1)])
    at = lambda z: 1.5 - 1.22 * (z + 1.6) / (H + 1.6)
    for i, z in enumerate((1.1, 3.0, 4.8, 6.4)):
        r = at(z)
        c = [(r, r, z), (-r, r, z), (-r, -r, z), (r, -r, z)]
        for j in range(4):
            k.cyl(c[j], c[(j + 1) % 4], .035, 'rust' if (i + j) % 3 == 0 else 'gray', n=5)
            if i < 3:
                r2, z2 = at((3.0, 4.8, 6.4)[i]), (3.0, 4.8, 6.4)[i]
                e = [(r2, r2, z2), (-r2, r2, z2), (-r2, -r2, z2), (r2, -r2, z2)]
                k.cyl(c[j], e[(j + 1) % 4], .02, 'charcoal', n=4)
    k.box((0, 0, H + .1), (.7, .7, .1), 'wood'), k.box((0, .1, H + .45), (.36, .9, .5), 'red')
    k.cyl((0, -.3, H + .5), (0, -.95, H + .5), .06, 'charcoal', n=7)
    o = V(0, -.95, H + .5)
    for i in range(18):
        t = TAU * i / 18
        d, s = V(math.cos(t), 0, math.sin(t)), V(-math.sin(t), 0, math.cos(t))
        P = [o + d * .55 - s * .10 + (0, .10, 0), o + d * .55 + s * .10 - (0, .06, 0), o + d * 1.95 + s * .26 - (0, .14, 0), o + d * 1.95 - s * .26 + (0, .14, 0)]
        k.add(P + [p + V(0, .02, 0) for p in P], [(3, 2, 1, 0), (4, 5, 6, 7)], ('ivory', 'ivory', 'rust')[i % 3] if i % 7 else 'red', 'metal')
    k.ring(o, 1.45, .03, 'charcoal', (0, 1, 0), 24, 5), k.ring(o, .60, .03, 'charcoal', (0, 1, 0), 16, 5), k.lathe([(.16, -.1), (.16, .1)], 'charcoal', o, 10, (0, 1, 0))
    P = [(0, .55, H + .42), (0, 1.9, H + .2), (0, 2.9, H + .05), (0, 2.6, H + .6), (0, 2.9, H + 1.15), (0, 1.9, H + .9), (0, .55, H + .58)]
    k.add([(.02, y, z) for _, y, z in P] + [(-.02, y, z) for _, y, z in P], [tuple(range(7)), tuple(range(13, 6, -1))], 'red', 'metal')
    k.cyl((0, 0, -1.6), (0, 0, H), .05, 'steel', n=6), k.lathe([(.22, -1.6), (.22, .75), (.16, .85), (.05, .9)], 'green', n=10), k.drum((0, 0), .24, -1.6, .9, 8)
    k.tube([(0, -.2, .55), (0, -2.2, .55), (0, -2.35, .40)], .06, 'bronze', 7)
    k.lathe([(1.25, -1.6), (1.25, .30), (1.3, .34), (1.3, .42), (1.12, .42), (1.12, .1)], 'wall3', (0, -3.1, 0), 20, cap=False), k.lathe([(1.12, .24), (.02, .24)], 'water', (0, -3.1, 0), 20, cap=False), k.drum((0, -3.1), 1.28, -1.6, .38, 10)


def shrine(k):
    """three steps, an arch, a bell and a lamp somebody still fills"""
    for i, (w, d, z) in enumerate(((5.2, 3.6, .16), (4.5, 3.0, .34), (3.9, 2.4, .52))):
        k.rbox((0, 0), (w, d), .2, -1.6 if i == 0 else z - .22, z, ('wall3', 'wall2', 'wall3')[i], .03)
    for s in (-1, 1):
        k.rbox((s * 1.35, .35), (.8, .9), .1, .5, 3.1, 'wall', .02), k.box((s * 1.35, .35, 3.0), (.92, 1.02, .16), 'trim'), k.box((s * 1.35, -.11, 1.4), (.5, .04, 1.3), 'teal')
    th = np.linspace(0, PI, 13)
    for r0, r1, y0, y1, c in ((.95, 1.75, -.1, .8, 'wall'), (1.72, 1.86, -.16, .86, 'red')):
        P = [(r * math.cos(t), y, 3.05 + r * math.sin(t)) for y in (y0, y1) for r in (r0, r1) for t in th]
        q, F_ = 13, []
        for i in range(12):
            F_ += [(i, i + 1, q + i + 1, q + i)[::-1], (2 * q + i, 2 * q + i + 1, 3 * q + i + 1, 3 * q + i), (q + i, q + i + 1, 3 * q + i + 1, 3 * q + i)[::-1], (i, i + 1, 2 * q + i + 1, 2 * q + i)]
        k.add(P, F_, c, 'wall' if c == 'wall' else 'paint')
    k.hull([(x, y, z) for y in (-.1, .8) for x, z in ((-1.75, 3.05), (1.75, 3.05), (-1.2, 4.3), (1.2, 4.3), (-.95, 3.1), (.95, 3.1), (0, 4.8))])
    k.cyl((0, .35, 4.02), (0, .35, 3.55), .02, 'charcoal', n=5), k.lathe([(.05, .56), (.16, .5), (.22, .3), (.27, .08), (.34, 0), (.30, 0), (.02, .3)], 'bronze', (0, .35, 3.02), 14), k.ball((0, .35, 3.0), .06, 'charcoal', 7, 5)
    k.lathe([(.42, .5), (.40, 1.15), (.46, 1.22), (.46, 1.30), (.02, 1.30)], 'stone', (0, .35, 0), 12), k.drum((0, .35), .44, .5, 1.3, 8)
    k.lathe([(.12, 0), (.20, .08), (.17, .12), (.02, .10)], 'bronze', (0, .35, 1.30), 10), k.ball((0, .35, 1.50), .07, 'lamp', 8, 6, 'lamp', 1.6)
    for i, c in enumerate(('red', 'ochre', 'teal', 'cream', 'rose', 'indigo', 'red')):                                                                 # little flags of the people who passed
        a, b = V(-1.75, .35, 3.2), V(-4.6, 1.2, 1.7)
        p, q = a + (b - a) * (i + .2) / 7, a + (b - a) * (i + .8) / 7
        p[2] -= .5 * math.sin(PI * (i + .2) / 7) * .7
        q[2] -= .5 * math.sin(PI * (i + .8) / 7) * .7
        k.add([p, q, (p + q) / 2 - V(0, 0, .34), p + V(0, .01, 0), q + V(0, .01, 0), (p + q) / 2 - V(0, -.01, .34)], [(0, 1, 2), (3, 5, 4)], c, 'cloth')
        k.cyl(p, q, .008, 'charcoal', n=3)
    k.cyl((-4.6, 1.2, -1.4), (-4.6, 1.2, 1.8), .05, 'wood', n=6), k.drum((-4.6, 1.2), .06, -1.4, 1.8, 6)
    for x, y, s, c in ((-1.5, -.9, .5, 'clay'), (1.6, -.8, .4, 'cream'), (1.25, -1.0, .3, 'red')):
        k.lathe([(.22 * s, 0), (.42 * s, .45 * s), (.36 * s, .85 * s), (.17 * s, 1.02 * s), (.2 * s, 1.12 * s), (.1 * s, 1.05 * s)], c, (x, y, .34), 11)


def wheel(k):
    """the wheel of something enormous, sunk to its axle; its broken pipe still runs"""
    with k.push((0, 0, 1.0), 0, 0, 12):
        R = 3.4
        k.ring((0, 0, 0), R, .52, 'rust', (0, 1, 0), 30, 8, 'metal'), k.ring((0, 0, 0), R - .62, .16, 'steel', (0, 1, 0), 30, 6)
        for i in range(15):
            t = TAU * i / 15
            with k.push((R * math.cos(t), 0, R * math.sin(t)), R=np.array([[math.cos(t), 0, -math.sin(t)], [0, 1, 0], [math.sin(t), 0, math.cos(t)]])):
                k.box((.50, 0, 0), (.22, 1.14, .34), 'charcoal')
        k.lathe([(.85, -.5), (.95, -.4), (.95, .4), (.85, .5), (.4, .62), (.05, .62)], 'bronze', n=16, axis=(0, 1, 0)), k.lathe([(.4, 0), (.05, .1)], 'red', (0, -.5, 0), 12, (0, -1, 0))
        for i in range(6):
            t = TAU * i / 6 + .2
            d = V(math.cos(t), 0, math.sin(t))
            k.cyl(d * .85, d * (R - .5), .17, 'steel' if i % 2 else 'rust', .12, 8)
        for i in range(10):                                                  # only what stands out of the sand can be walked into
            t = TAU * i / 10
            k.hull([(r * math.cos(u), y, r * math.sin(u)) for r in (R - .55, R + .6) for u in (t - .33, t + .33) for y in (-.5, .5)])
        k.block((0, 0, 0), (6.0, .5, .4)), k.block((0, 0, 0), (1.9, 1.1, 1.9)), k.block((0, 0, .9), (.4, .4, 4.4))
    k.tube([(4.4, 2.6, -1.4), (4.4, 1.6, .9), (4.4, -.6, 1.25), (4.4, -1.5, 1.15)], .30, 'green', 12), k.flange((4.4, .4, 1.08), (0, -2.2, .35), .42, 'charcoal', 12), k.flange((4.4, -1.4, 1.16), (0, -.9, -.1), .40, 'rust', 12)
    k.hull([(4.4 + a, y, z + b) for y, z in ((1.6, .9), (-1.5, 1.15)) for a in (-.3, .3) for b in (-.3, .3)]), k.hull([(4.4 + a, y + b, z) for y, z in ((2.6, -1.4), (1.6, 1.1)) for a in (-.3, .3) for b in (-.3, .3)])
    k.tube([(4.4, -1.5, 1.05), (4.4, -1.85, .75), (4.4, -2.0, .1), (4.4, -2.02, -.5)], .16, 'water', 8, 'water', False)
    k.lathe([(1.0, -1.2), (1.05, .12), (.98, .18), (.85, .14), (.80, -.2)], 'stone', (4.4, -2.1, 0), 12, cap=False), k.lathe([(.86, .02), (.02, .02)], 'water', (4.4, -2.1, 0), 14, cap=False)


LEFT = dict(wellhouse=(wellhouse, 3.4, 4, 16), rest=(rest, 7.5, 5, 22), windpump=(windpump, 2.6, 3, 14), shrine=(shrine, 3.2, 4, 18), wheel=(wheel, 4.2, 3, 16))


def oasis(k, n, green=None):
    """green: the kit that takes what bends in the wind"""
    g = green or k
    s = SITES[n]
    k.zones, k.quiet = (), 1
    L, r = Land(s), k.r
    k.land = L
    area = L.water(k)
    fn, R, near, wide = LEFT[s['left']]
    x, y, lo, hi = L.flat(R, near + R * .5, wide + R * .5)
    yaw = math.degrees(math.atan2(y, x)) - 90                                # it looks at the water
    i, j = np.unravel_index(np.where(L.wet, (np.arange(L.R + 1)[None] * 2 + L.o[0] - x) ** 2 + (np.arange(L.R + 1)[:, None] * 2 + L.o[1] - y) ** 2, 1e9).argmin(), L.wet.shape)
    wx, wy = L.o[0] + 2 * j, L.o[1] + 2 * i
    yaw = math.degrees(math.atan2(wy - y, wx - x)) + 90
    with k.push((x, y, lo * .35 + hi * .65), yaw):
        fn(k)
    k.stands = (x, y, yaw, R, hi - lo)
    taken = [(x, y, R + 1.2)] + [(x + (wx - x) * t, y + (wy - y) * t, 2.2) for t in (.5, .75, 1.)]          # and the way from it to the water stays open
    free = lambda px, py, q: all(math.hypot(px - a, py - b) > c + q for a, b, c in taken)
    ring = [(L.o[0] + 2 * j, L.o[1] + 2 * i, L.shore[i, j]) for i in range(L.R + 1) for j in range(L.R + 1)]
    # groves: a few middles near the water, the palms stand about them, tall ones inside
    near_ = [(a, b) for a, b, f in ring if 2.5 <= f <= 7]
    mids = []
    for _ in range(400):
        a, b = near_[r.integers(len(near_))]
        if free(a, b, 1.5) and all(math.hypot(a - c, b - d) > 13 for c, d in mids):
            mids.append((a, b))
        if len(mids) >= max(4, s['palms'] // 5):
            break
    put = 0
    for t in range(4000):
        if put >= s['palms']:
            break
        a, b = mids[int(min(r.integers(len(mids)), r.integers(len(mids))))]
        q, e = abs(r.normal()) * 4.2, r.uniform(0, TAU)
        px, py = a + q * math.cos(e), b + q * math.sin(e)
        h = L.h(px, py)
        if not (1.2 < L.far(px, py) < 16 and h > .05 and free(px, py, .8)):
            continue
        high = max(r.uniform(5.2, 9.4) - q * .35, 3.6)
        with k.push((px, py, h - .35), math.degrees(math.atan2(wy - py, wx - px)) + r.uniform(-90, 90)):
            palm(k, (0, 0, 0), high, r.uniform(.3, 1.9), int(r.integers(10, 14)))
        k.drum((px, py), .27, h - .4, h + 3.2, 6)
        taken.append((px, py, .75))
        put += 1
        if r.random() < .45:                                                 # shoots at its foot
            for _ in range(int(r.integers(1, 4))):
                e = r.uniform(0, TAU)
                aloe(g, (px + math.cos(e) * .8, py + math.sin(e) * .8, L.h(px + math.cos(e) * .8, py + math.sin(e) * .8) - .05), r.uniform(.45, .85), 10)
    # reeds stand in the shallows in thick beds with gaps between them
    edge = [(a, b, f) for a, b, f in ring if -3.0 <= f <= 2.1]
    beds = 0
    for _ in range(600):
        a, b, f = edge[r.integers(len(edge))]
        if beds >= 8 + s['palms'] // 3 or not free(a, b, 1.2):
            continue
        beds += 1
        high = r.uniform(1.3, 2.3)
        for _ in range(int(r.integers(34, 60))):
            px, py = a + r.normal() * 1.0, b + r.normal() * 1.0
            h = L.h(px, py)
            if not -.75 < h < .35 or not free(px, py, .1):
                continue
            with g.push((px, py, h - .05)):
                hh = high * r.uniform(.6, 1.1)
                e = r.uniform(0, TAU)
                tall(g, (0, 0), e, hh, hh * r.uniform(.08, .32), r.uniform(.045, .075), '#5E6A3C', REED[int(r.integers(4))], 3, .3)
                if r.random() < .16:
                    cattail(g, hh)
    # low green things along the shore, thinning out into the sand
    low = [(a, b, f) for a, b, f in ring if .5 <= f <= 13]
    for _ in range(420 + s['palms'] * 10):
        a, b, f = low[r.integers(len(low))]
        if r.random() < (f / 13) ** .8:
            continue
        px, py = a + r.uniform(-1, 1), b + r.uniform(-1, 1)
        h = L.h(px, py)
        if h < .03 or not free(px, py, .2):
            continue
        q = r.random()
        if q < .16:
            aloe(g, (px, py, h - .05), r.uniform(.45, 1.0), 13)
        else:
            big = r.uniform(.35, .85) * (1.15 - f / 22)
            for i in range(int(r.integers(9, 15))):
                e = r.uniform(0, TAU)
                with g.push((px, py, h - .03)):
                    blade(g, (math.cos(e) * big * .14, math.sin(e) * big * .14), e, big * r.uniform(.7, 1.05), big * r.uniform(.25, .75), .045, '#6A7440', REED[int(r.integers(4))] if f < 7 else ('#B9AE66', '#CDB572')[i % 2], 2, .35)
    for _ in range(14 + s['palms'] // 3):                                    # stones along the edge
        a, b, f = edge[r.integers(len(edge))]
        px, py = a + r.uniform(-1, 1), b + r.uniform(-1, 1)
        big = r.uniform(.12, .5) if r.random() < .8 else r.uniform(.6, 1.0)
        if not free(px, py, big):
            continue
        h = L.h(px, py)
        stone(k, (px, py, h - big * .18), big, STONE[int(r.integers(4))], r.uniform(.5, .75))
        if big > .45:
            k.drum((px, py), big * .85, h - .3, h + big * .6, 7)
            taken.append((px, py, big))
    k.report = dict(area=area, put=put, beds=beds, groves=len(mids), stands=[round(float(q), 2) for q in (x, y, yaw, hi - lo)])

