"""plan.py -- lays the city out inside the old walls and writes everything that is built from the plan:
   city_plan.json   buildings, props, tram, walking graph, places to stay, points of interest
   city_ground.npz  ground mesh grids (height, paving) and the 1 m walking height grid
   city_map_*.npy   rasters for the map picture
Local metres: x east, y south, origin the middle of the city (world 1400, 30). The towers that were here first are fixed; streets bend round them."""
import json, math, os, sys
import numpy as np

W = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.abspath(os.path.join(W, '..', '..', 'Environment'))
OUT = os.path.join(ENV, 'City')
CX, CY, RW = 1400., 30., 520.
TAU = 2 * math.pi
rnd = np.random.default_rng(1988)
CAT = json.load(open(os.path.join(OUT, 'catalog.json')))

# ---------------------------------------------------------------- what is already there
OLD = [('E', 1440, 40, .74), ('O', 1210, -185, .42), ('O', 1625, 245, .34), ('C', 1634, -28, .43), ('A', 1650, -170, .33), ('A', 1198, 376, .30), ('A', 1467, -375, .30), ('A', 1722, 307, .34),
       ('A', 1309, -303, .29), ('A', 1127, 370, .32), ('A', 1192, 273, .31), ('A', 1475, -206, .44), ('F', 1452, -141, .36), ('F', 1134, 172, .30), ('F', 1395, -50, .44), ('F', 987, -90, .31),
       ('F', 1636, 409, .25), ('F', 1508, -340, .45), ('F', 1162, -98, .30), ('F', 1243, 217, .34), ('D', 1559, 32, .54), ('D', 1781, -68, .29), ('D', 1518, 290, .48), ('D', 1399, -117, .53), ('B', 1751, -136, .44)]
HS = dict(A=(260, 11), B=(410, 12), C=(330, 13), D=(190, 14), E=(520, 15), F=(150, 16))


def foot_r(c, s):
    if c == 'O':
        return 163 * s
    H, seed = HS[c]
    return H * (.075 + .03 * np.random.default_rng(seed).random()) * 1.6 * s


TOWERS = [(x - CX, y - CY, foot_r(c, s), c) for c, x, y, s in OLD]
hg = 10.2
SEG = (360 - 2 * hg) / 6
CORNER = [(RW * math.cos(math.radians(180 + hg + SEG * k)), RW * math.sin(math.radians(180 + hg + SEG * k))) for k in range(7)]
WALLS = [(np.array(CORNER[k]), np.array(CORNER[k + 1])) for k in range(6)]


def inside(x, y):
    """metres to the middle line of the wall, positive inside"""
    d = np.full(np.shape(x), 1e9)
    for a, b in WALLS + [(np.array(CORNER[6]), np.array(CORNER[0]))]:
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([-t[1], t[0]])
        if n @ -a < 0:
            n = -n
        d = np.minimum(d, (x - a[0]) * n[0] + (y - a[1]) * n[1])
    return d


# ---------------------------------------------------------------- squares: middle, radius, what stands in the middle and how much room it takes
SQ = [dict(n='Tower Plaza', p=(40, 10), r=92, core=61, mon=None, d='plaza'),
      dict(n='Wheel Square', p=(-262, -52), r=33, core=9.5, mon='sunwheel', yaw=150, d='gate'),
      dict(n='Lantern Bazaar', p=(-142, 92), r=44, core=0, mon=None, d='bazaar'),
      dict(n='Assembly Square', p=(-104, -128), r=27, core=9, mon='fountain_a', d='old'),
      dict(n='Cistern Square', p=(28, 238), r=31, core=9, mon='fountain_a', d='south'),
      dict(n='Terrace Square', p=(292, -118), r=27, core=9, mon='fountain_a', d='terrace'),
      dict(n='Parade Ground', p=(352, 62), r=36, core=0, mon=None, d='mil'),
      dict(n='Works Yard', p=(352, 172), r=28, core=0, mon=None, d='works'),
      dict(n='Caravan Yard', p=(-392, 66), r=36, core=0, mon=None, d='gate'),
      dict(n='Old Well', p=(-318, -236), r=20, core=4, mon='fountain_b', d='old'),
      dict(n='Palm Garden', p=(-52, 356), r=29, core=6, mon='bench_b', d='south'),
      dict(n='North Stairs', p=(4, -318), r=22, core=4, mon='bench_b', d='old')]
for s in SQ[1:]:                                                             # step off the old towers and the wall
    p = np.array(s['p'], float)
    for _ in range(200):
        for x, y, r, c in TOWERS:
            v = p - (x, y)
            d = np.linalg.norm(v)
            if d < r + s['r'] + 3:
                p += v / d * (r + s['r'] + 3 - d) * .5
        q = inside(p[0], p[1])
        if q < s['r'] + 50:
            p *= 1 - .02
    s['p'] = tuple(p)


# ---------------------------------------------------------------- streets
def resample(P, step):
    P = np.asarray(P, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(round(L[-1] / step)) + 1)
    t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, P[:, i]) for i in (0, 1)], 1)


def relax(P, hw, closed=False, it=160, keep=14.):
    """bends a street round what stands in its way and keeps it smooth"""
    P = resample(P, 6)
    ob = [(x, y, r + hw + 2.5) for x, y, r, c in TOWERS] + [(s['p'][0], s['p'][1], s['core'] + hw * .7 + 1) for s in SQ[1:] if s['core']]
    for _ in range(it):
        Q = P.copy()
        for x, y, r in ob:
            v = P - (x, y)
            d = np.linalg.norm(v, axis=1) + 1e-6
            m = d < r
            Q[m] += v[m] / d[m, None] * (r - d[m, None])
        q = inside(Q[:, 0], Q[:, 1])
        bad = q < 26 + hw
        if bad.any():
            c = np.linalg.norm(Q[bad], axis=1, keepdims=True)
            g = np.r_[P[0][0] < -480 and True]
            sel = np.where(bad)[0]
            for i in sel:
                if not (Q[i][0] < -440 and abs(Q[i][1]) < 30):
                    Q[i] *= 1 - min(.05, (26 + hw - q[i]) / 500)
        S = Q.copy()
        S[1:-1] = Q[1:-1] * .5 + (Q[:-2] + Q[2:]) * .25
        if closed:
            S[0] = S[-1] = Q[0] * .5 + (Q[1] + Q[-2]) * .25
        P = S
    return resample(P, 4)


ST = []


def street(name, P, hw, cls, closed=False, smooth=True):
    ST.append(dict(n=name, P=relax(P, hw, closed) if smooth else resample(P, 4), hw=hw, c=cls, closed=closed))


def polar(r, a):
    return (40 * max(0, 1 - r / 420) + r * math.cos(math.radians(a)), 10 * max(0, 1 - r / 420) + r * math.sin(math.radians(a)))


def ring(r, a0, a1, wob=0., seed=0):
    n = max(4, int(abs(a1 - a0) / 5))
    ph = seed * 1.7
    return [polar(r + wob * math.sin(3 * math.radians(a) + ph) + wob * .5 * math.sin(7 * math.radians(a) + 2 * ph), a) for a in np.linspace(a0, a1, n)]


street('Gate Avenue', [(-505, 0), (-300, 0), (-54, 2)], 15, 'avenue', smooth=False)
RAD = [('Assembly Street', [(-30, -52), (-70, -88), (-108, -112), (-215, -172), (-290, -214), (-350, -262)], 7), ('North Stair Street', [(22, -80), (22, -150), (24, -236), (6, -318), (-6, -400)], 6),
       ('Terrace Street', [(104, -62), (168, -128), (292, -118), (330, -210), (322, -300)], 7), ('Garrison Street', [(132, 8), (200, 34), (300, 34), (400, 10)], 8),
       ('Foundry Street', [(112, 72), (168, 116), (262, 150), (352, 172), (376, 236)], 7), ('Cistern Street', [(46, 102), (40, 170), (28, 238), (0, 306), (-14, 400)], 7),
       ('Bazaar Street', [(-34, 58), (-90, 78), (-142, 92), (-200, 170), (-262, 240), (-318, 292)], 7)]
for n, P, hw in RAD:
    street(n, P, hw, 'main')
street('Ring Street', ring(268, 187, 530, 5, 1) + [(-236, 34), (-240, 12)], 7, 'ring')                                  # carries the tram; open at the avenue
street('Wall Road', [(-470, -10), (-470, -24)] + [((a := math.radians(t)) and 0 or 470 * math.cos(a), 470 * math.sin(a)) for t in np.linspace(189, 531, 90)] + [(-470, 24), (-470, 10)], 4.5, 'lane')
LANES = []
for i, (a0, a1) in enumerate(((190, 226), (226, 268), (268, 314), (314, 364), (4, 38), (38, 88), (88, 138), (138, 170))):
    for k, r in enumerate((136, 180, 224, 314, 360, 402)):
        j = r + ((i * 37 + k * 13) % 17) - 8
        LANES.append((ring(j, a0 - 3, a1 + 3, 6, i + k), 3.2 if (i + k) % 3 else 4.2))
for i, a in enumerate((200, 213, 239, 254, 281, 297, 329, 346, 14, 27, 54, 71, 99, 112, 126, 149, 161)):
    LANES.append(([polar(r, a + 3 * math.sin(r / 50. + i)) for r in np.arange(138 if i % 2 else 224, 452, 12)], 3.2 if i % 3 else 4.2))

# ---------------------------------------------------------------- rasters, 1 m
N = 1120
O = -560.
gx, gy = np.meshgrid(np.arange(N) + O + .5, np.arange(N) + O + .5)
IN = inside(gx, gy)
SD = np.full((N, N), 99., np.float32)                                      # metres to the edge of the nearest street, negative on it


def near_poly(D, P, hw, reach=26):
    for a, b in zip(P[:-1], P[1:]):
        x0, x1 = min(a[0], b[0]) - hw - reach, max(a[0], b[0]) + hw + reach
        y0, y1 = min(a[1], b[1]) - hw - reach, max(a[1], b[1]) + hw + reach
        i0, i1, j0, j1 = [int(np.clip(q - O, 0, N)) for q in (x0, x1, y0, y1)]
        X, Y = gx[j0:j1, i0:i1], gy[j0:j1, i0:i1]
        d = b - a
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d + 1e-9), 0, 1)
        e = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]) - hw
        D[j0:j1, i0:i1] = np.minimum(D[j0:j1, i0:i1], e)


MAIN = np.full((N, N), 99., np.float32)
for s in ST:
    if s['c'] != 'lane':
        near_poly(MAIN, s['P'], s['hw'], 60)
for s in SQ:
    MAIN = np.minimum(MAIN, np.hypot(gx - s['p'][0], gy - s['p'][1]) - s['r'])


def at(R, x, y):
    return R[int(np.clip(y - O, 0, N - 1)), int(np.clip(x - O, 0, N - 1))]


SD = MAIN.copy()
near_poly(SD, [s for s in ST if s['n'] == 'Wall Road'][0]['P'], 4.5)

# ---------------------------------------------------------------- the upper terrace
TH = 4.5
ang = np.degrees(np.arctan2(gy, gx))


def terrace_sd(x, y):
    """metres inside the raised quarter"""
    a, r = np.degrees(np.arctan2(y, x)), np.hypot(x, y)
    da = np.minimum(a + 74, -9 - a)
    return np.minimum(np.minimum(np.radians(da) * r, r - 206), inside(x, y) - 50)


def terrace(x, y, street_d):
    e = terrace_sd(x, y)
    steep = np.clip(e / 1.6 + .5, 0, 1)
    ramp = np.clip((e + 21) / 42., 0, 1)
    w = np.clip((street_d - 1.5) / 3., 0, 1)
    return TH * (steep * w + ramp * (1 - w))


# ---------------------------------------------------------------- ground
RAW = np.memmap(os.path.join(ENV, 'World', 'DH_World_Height.r16'), '<u2', 'r', shape=(4065, 4065))


def gz(x, y):
    u, v = (np.asarray(x) + CX + 4064) / 2, (np.asarray(y) + CY + 4064) / 2
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i, v - j
    g = lambda a, b: (RAW[b, a].astype(float) - 32768) / 64
    return (g(i, j) * (1 - fu) + g(i + 1, j) * fu) * (1 - fv) + (g(i, j + 1) * (1 - fu) + g(i + 1, j + 1) * fu) * fv


PAVE = .13


def grounds():
    global TER, GROUND, WALKZ, OCC
    TER = terrace(gx, gy, SD)
    paved = np.clip(.5 - SD / 3., 0, 1)
    GROUND = gz(gx, gy) + TER + np.maximum(-.35 + (.35 + PAVE) * paved, np.where(TER > .02, .06, -9))
    WALKZ = np.maximum(GROUND, gz(gx, gy))
    OCC = (SD < .9) | (IN < 20)
    for x, y, r, c in TOWERS:
        OCC |= np.hypot(gx - x, gy - y) < r + 1.2
    OCC |= (np.abs(terrace_sd(gx, gy)) < 1.7)
    for b in B:
        I, J = rect(b['x'], b['y'], math.radians(b['yaw']), b['w'] + .5, b['d'] + .5)
        OCC[J, I] = True


def z(x, y):
    u, v = np.clip(np.asarray(x) - O - .5, 0, N - 1.001), np.clip(np.asarray(y) - O - .5, 0, N - 1.001)
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i, v - j
    return (WALKZ[j, i] * (1 - fu) + WALKZ[j, i + 1] * fu) * (1 - fv) + (WALKZ[j + 1, i] * (1 - fu) + WALKZ[j + 1, i + 1] * fu) * fv


# ---------------------------------------------------------------- quarters
def quarter(x, y):
    a, r = math.degrees(math.atan2(y, x)), math.hypot(x, y)
    if r < 150 and abs(a) < 178 and x > -90:
        return 'core'
    if terrace_sd(x, y) > -14:
        return 'terrace'
    if abs(a) > 156:
        return 'gate'
    if a > 102:
        return 'bazaar'
    if a > 66:
        return 'south'
    if a > 24:
        return 'works'
    if a > -16:
        return 'mil'
    return 'old'


MIX = dict(core='flat_terrace_a:5.1 flat_terrace_b:5.1 shop_tall:5 shop_corner:3 flat_hive:2 inn:1.5 shop_row_b:3',
           terrace='flat_terrace_a:5.1 home_court:5 home_trio:2 flat_hive:1 home_drum_a:2 home_drum_b:2 shop_corner:1',
           gate='inn:3 shop_row_a:3 shop_row_c:3 home_vaults:3 home_court:2 workshop:2 shop_corner:2 home_drum_b:2 shop_tall:1',
           bazaar='shop_row_a:5 shop_row_b:4 shop_row_c:4 shop_corner:4 shop_tall:4 inn:1.5 home_drum_b:2 flat_terrace_b:1.7',
           south='flat_terrace_a:6.8 flat_terrace_b:5.1 home_trio:3 home_drum_a:3 home_drum_b:3 flat_hive:2 shop_corner:1.5 shop_row_a:1.5 home_vaults:2',
           works='works:4 tanks:2.2 workshop:4 cooler:.9 pump:1 home_vaults:3 shop_row_c:1',
           mil='barracks:4 watch:1 workshop:1.2 home_vaults:2 flat_terrace_a:.8',
           old='home_drum_a:4 home_drum_b:4 home_trio:4 home_vaults:4 home_court:3 shop_corner:1.5 flat_hive:1 pump:.35 shop_row_c:1')
MIX = {k: [(q.split(':')[0], float(q.split(':')[1])) for q in v.split()] for k, v in MIX.items()}
TINT = dict(core=['#F6EBD6', '#EBD3B4', '#E3C3A6', '#D9DCCB', '#F0DCC0'], terrace=['#F5EEDC', '#EDE3CC', '#D8DED6', '#F1DECB', '#DCD3C4'], gate=['#EAD0A8', '#E2BE97', '#F0E0C0', '#D9B491', '#E6D2B8'],
            bazaar=['#E9C79C', '#DDAA86', '#EBD8B4', '#E0B79E', '#C9CDB4', '#F0DDB8'], south=['#EFE2C4', '#D5DACB', '#E8CDB2', '#C8D3CE', '#EAD9A8'], works=['#C9BFA9', '#BDB3A2', '#D2BE9E', '#B9B9A8'],
            mil=['#C6C2A8', '#B8B79C', '#CFC6AC', '#BDB6A0'], old=['#EBCBAE', '#E3BBA0', '#F1DFC2', '#DDC7A4', '#E9D3B4', '#D3B9A6'])
CAP = dict(shop_corner=44, shop_tall=38, home_drum_a=64, home_drum_b=70, cooler=4, pump=7, tanks=6, watch=5, flat_hive=16, inn=12, works=9)

B, count = [], {}


def rect(x, y, yaw, w, d, step=.8):
    c, s = math.cos(yaw), math.sin(yaw)
    u, v = np.meshgrid(np.linspace(-w / 2, w / 2, int(w / step) + 2), np.linspace(-d / 2, d / 2, int(d / step) + 2))
    X, Y = x + u * c - v * s, y + u * s + v * c
    return np.clip((X - O).astype(int), 0, N - 1), np.clip((Y - O).astype(int), 0, N - 1)


def face(dx, dy):
    """yaw that turns a front (-y) toward this direction"""
    return math.atan2(dx, -dy)


def put(n, x, y, yaw, force=False, q=None, gap=.5):
    c = CAT[n]
    w, d = c['w'], c['d']
    I, J = rect(x, y, yaw, w + gap, d + gap)
    if not force and OCC[J, I].any():
        return False
    e = terrace_sd(x, y)
    if TER[J, I].max() - TER[J, I].min() > 1.0 and not force:
        return False
    OCC[J, I] = True
    zz = WALKZ[J, I]
    q = q or quarter(x, y)
    B.append(dict(m=n, x=round(x, 2), y=round(y, 2), z=round(float(np.median(zz)) + .02, 3), yaw=round(math.degrees(yaw), 2), q=q, tint=str(rnd.choice(TINT[q])), seed=round(float(rnd.random()), 3), w=w, d=d))
    count[n] = count.get(n, 0) + 1
    return True


def front(n, x, y, dx, dy, back=0.):
    """a house whose front line passes through x, y and looks along dx, dy"""
    l = math.hypot(dx, dy)
    dx, dy = dx / l, dy / l
    d = CAT[n]['d'] / 2 + back
    return x - dx * d, y - dy * d, face(dx, dy)


grounds()
# ---------------------------------------------------------------- the houses everybody knows: they go first, on the squares
POI = []


def civic(n, sq, a0, name, kind, q=None):
    s = SQ[sq]
    for k in range(72):
        a = math.radians(a0 + (k // 2) * 5 * (-1) ** k)
        for back in (.8, 3, 6):
            p = np.array(s['p']) + (s['r'] + back) * np.array([math.cos(a), math.sin(a)])
            x, y, yaw = front(n, p[0], p[1], -math.cos(a), -math.sin(a))
            if put(n, x, y, yaw, q=q):
                POI.append(dict(n=name, x=round(p[0], 1), y=round(p[1], 1), k=kind, bx=round(x, 1), by=round(y, 1)))
                return True
    print('NO ROOM', n, name)
    return False


# the market hall stands in the bazaar itself
s = SQ[2]
put('market_hall', s['p'][0], s['p'][1], math.radians(28), True, 'bazaar')
POI.append(dict(n='Market Hall', x=round(s['p'][0], 1), y=round(s['p'][1], 1), k='shop', bx=round(s['p'][0], 1), by=round(s['p'][1], 1)))
s['core'] = 25
civic('exchange', 0, 205, "Water Guild House", 'civic', 'core')
civic('bathhouse', 4, 20, 'Cistern Baths', 'civic', 'south')
civic('hangar', 6, -20, 'Machine Hangar', 'mil', 'mil')
civic('command', 6, 60, 'Garrison Command', 'mil', 'mil')
civic('barracks', 6, 110, 'Garrison Barracks', 'mil', 'mil')
civic('works', 7, 45, 'Foundry', 'work', 'works')
civic('cooler', 7, 120, 'The Still', 'work', 'works')
civic('tanks', 7, -40, 'Oil and Water Tanks', 'work', 'works')
civic('inn', 8, 60, "Caravan Inn", 'inn', 'gate')
civic('workshop', 8, 130, 'Wagon Repair', 'work', 'gate')
civic('inn', 1, 250, 'Wheel Inn', 'inn', 'gate')
civic('shop_tall', 1, 330, 'Wheel Stores', 'shop', 'gate')
civic('shop_tall', 2, 150, 'Dyer and Weaver', 'shop', 'bazaar')
civic('shop_corner', 2, 250, 'Lamp Seller', 'shop', 'bazaar')
civic('inn', 2, 20, 'Bazaar Kitchen', 'inn', 'bazaar')
civic('pump', 9, 90, 'Old Well House', 'civic', 'old')
civic('home_court', 5, 300, "Governor's Court", 'civic', 'terrace')
civic('flat_hive', 5, 200, 'Terrace Hive', 'home', 'terrace')
civic('flat_terrace_a', 10, 80, 'Garden Homes', 'home', 'south')
civic('watch', 6, 200, 'East Watch', 'mil', 'mil')

# the lanes come last and go round the public buildings
CIV = [(b['x'], b['y'], math.hypot(b['w'], b['d']) / 2 * .86) for b in B]
OLDT = list(TOWERS)
TOWERS = OLDT + [(x, y, r, 'b') for x, y, r in CIV]
for i, (P, hw) in enumerate(LANES):
    street('', P, hw, 'lane')
# lanes that run alongside a bigger street, or one another, are cut back so that whole houses fit between
KEEP = []
for s in ST:
    if s['c'] != 'lane' or s['n']:
        KEEP.append(s)
for s in ST:
    if s['c'] == 'lane' and not s['n']:
        P = s['P']
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        ok = []
        for p, t in zip(P, T):
            d = at(SD, *p)
            if d > 60:
                ok.append(True)
                continue
            e = 3.
            g = np.array([at(SD, p[0] + e, p[1]) - at(SD, p[0] - e, p[1]), at(SD, p[0], p[1] + e) - at(SD, p[0], p[1] - e)])
            g = g / (np.linalg.norm(g) + 1e-9)
            along = abs(g @ t) < .55                                         # runs beside it
            tw = min(math.hypot(p[0] - x, p[1] - y) - r for x, y, r, c in TOWERS)
            ok.append(not (along and d < 21 + s['hw']) and inside(*p) > 34 and tw > s['hw'])
        i = 0
        while i < len(P):
            if ok[i]:
                j = i
                while j + 1 < len(P) and ok[j + 1]:
                    j += 1
                if j - i >= 7:
                    Q = P[max(0, i - 1):j + 2]
                    ends = []
                    for e in (0, -1):                                        # each end walks on until it meets a street
                        q = Q[e].copy()
                        d = Q[e] - Q[1 if e == 0 else -2]
                        d /= np.linalg.norm(d) + 1e-9
                        add = []
                        for _ in range(16):
                            if at(SD, *q) < -1 or inside(*q) < 34 or any(math.hypot(q[0] - x, q[1] - y) < r + s['hw'] + 1 for x, y, r, c in TOWERS):
                                break
                            e_ = 2.
                            g = np.array([at(SD, q[0] + e_, q[1]) - at(SD, q[0] - e_, q[1]), at(SD, q[0], q[1] + e_) - at(SD, q[0], q[1] - e_)])
                            d = d * .4 - g / (np.linalg.norm(g) + 1e-9) * .6
                            d /= np.linalg.norm(d)
                            q = q + d * 3
                            add.append(q.copy())
                        ends.append(add)
                    Q = np.array(ends[0][::-1] + list(Q) + ends[1])
                    KEEP.append(dict(s, P=resample(Q, 4)))
                    near_poly(SD, Q, s['hw'])
                i = j + 1
            else:
                i += 1
ST = KEEP
print('streets', len(ST), 'metres', round(sum(np.linalg.norm(np.diff(s['P'], axis=0), axis=1).sum() for s in ST)))

TOWERS = OLDT
grounds()

# ---------------------------------------------------------------- the tram, on the ring street, open at the avenue
TR = [s for s in ST if s['n'] == 'Ring Street'][0]['P'][4:-4]
TR = resample(TR, 1.)
for _ in range(60):
    TR[1:-1] = TR[1:-1] * .5 + (TR[:-2] + TR[2:]) * .25
Lt = np.r_[0, np.cumsum(np.linalg.norm(np.diff(TR, axis=0), axis=1))]


def track(d):
    p = np.array([np.interp(d, Lt, TR[:, 0]), np.interp(d, Lt, TR[:, 1])])
    q = np.array([np.interp(d + 1, Lt, TR[:, 0]), np.interp(d + 1, Lt, TR[:, 1])]) if d + 1 < Lt[-1] else p
    q0 = np.array([np.interp(d - 1, Lt, TR[:, 0]), np.interp(d - 1, Lt, TR[:, 1])]) if d >= 1 else p
    t = q - q0
    return p, t / (np.linalg.norm(t) + 1e-9)


SMOOTHZ = [float(z(*track(d)[0])) for d in np.arange(0, Lt[-1], 5)]
k = np.ones(25) / 25
RZ = np.convolve(np.pad(SMOOTHZ, 12, 'edge'), k, 'valid')


def rail_z(d):
    return float(np.interp(d, np.arange(len(RZ)) * 5., RZ))


STOPS, PROPS = [], []


def prop(n, x, y, yaw, zz=None, s=(1, 1, 1), tint=None, **k):
    PROPS.append(dict(m=n, x=round(float(x), 2), y=round(float(y), 2), z=round(float(z(x, y) if zz is None else zz), 3), yaw=round(math.degrees(yaw), 2), s=[round(float(q), 3) for q in s],
                      tint=tint or str(rnd.choice(['#C96F55', '#5FA59B', '#D9B25F', '#7F8FB0', '#E8DCC0', '#B98AA0', '#8FA36A'])), seed=round(float(rnd.random()), 3), **k))


names = ['Gate North', 'Assembly', 'North Stairs', 'Terrace', 'Garrison', 'Foundry', 'Cistern', 'Bazaar']
want = [14] + [None] * 7
tgt = [None, SQ[3]['p'], SQ[11]['p'], SQ[5]['p'], SQ[6]['p'], SQ[7]['p'], SQ[4]['p'], SQ[2]['p']]
for nm, w0, t in zip(names, want, tgt):
    d0 = w0 if w0 is not None else Lt[np.argmin(np.hypot(TR[:, 0] - t[0], TR[:, 1] - t[1]))]
    for k in range(60):
        d = d0 + (k // 2) * 4 * (-1) ** k
        if d < 14 or d > Lt[-1] - 14 or any(abs(d - q[1]) < 90 for q in STOPS):
            continue
        p, t2 = track(d)
        done = False
        for side in (1, -1):
            # the platform lies along +x of a mesh whose track runs along y
            yaw = math.atan2(t2[1], t2[0]) - math.pi / 2 + (0 if side > 0 else math.pi)
            ex = np.array([math.cos(yaw), math.sin(yaw)])
            c = p + ex * 9.4
            I, J = rect(c[0], c[1], yaw, 3.6, 27)
            crowd = any(math.hypot(b['x'] - c[0], b['y'] - c[1]) < 18 for b in B)
            cross = min(at(MAIN, *(c + ex * 6 + t2 * e)) for e in (-12, 0, 12))
            flat = np.ptp(TER[J, I]) < .8 and abs(rail_z(d) - float(z(*p))) < .7
            tw = min(math.hypot(c[0] - a, c[1] - b) - r for a, b, r, _ in TOWERS)
            if not crowd and tw > 9 and cross > 3.0 and flat:
                OCC[J, I] = True
                prop('station', p[0], p[1], yaw, rail_z(d), stop=nm)
                STOPS.append((nm, float(d), (p + ex * 9.4).tolist()))
                POI.append(dict(n=nm + ' Tram Stop', x=round(p[0] + ex[0] * 9.4, 1), y=round(p[1] + ex[1] * 9.4, 1), k='tram'))
                done = True
                break
        if done:
            break
    else:
        print('no stop for', nm)
nb = int(Lt[-1] / 10)
for i in range(nb):
    d = (i + .5) * Lt[-1] / nb
    p, t = track(d)
    prop('tram_beam', p[0], p[1], math.atan2(t[1], t[0]) - math.pi / 2, rail_z(d), (1, Lt[-1] / nb / 10, 1))
    if i % 2 == 0:
        d = i * Lt[-1] / nb
        p, t = track(d)
        # no pier in the middle of a crossing
        cr = [s2 for s2 in ST if s2['n'] not in ('Ring Street',) and np.min(np.hypot(s2['P'][:, 0] - p[0], s2['P'][:, 1] - p[1])) < s2['hw'] + 2.5]
        if not cr:
            prop('tram_leg', p[0], p[1], math.atan2(t[1], t[0]) - math.pi / 2, rail_z(d))

# two footbridges and the gates between the quarters
for nm, fr in (('Assembly Street', .62), ('Bazaar Street', .46), ('Foundry Street', .30)):
    P = [s for s in ST if s['n'] == nm][0]['P']
    for off in range(0, 40, 2):
        i = min(len(P) - 2, max(1, int(len(P) * fr) + (off // 2) * (-1) ** off))
        p, t = P[i], P[i + 1] - P[i - 1]
        yaw = math.atan2(t[1], t[0]) - math.pi / 2
        ex = np.array([math.cos(yaw), math.sin(yaw)])
        if min(at(SD, *(p + ex * e)) for e in (-11.5, 11.5)) > 2.4 and np.ptp([float(at(TER, *(p + t * e))) for e in (-1, 0, 1)]) < .2 and min(np.hypot(TR[:, 0] - p[0], TR[:, 1] - p[1])) > 22:
            prop('bridge', p[0], p[1], yaw)
            for s_ in (-1, 1):
                c = p + ex * s_ * 9.2
                I, J = rect(c[0], c[1], yaw, 3.2, 6)
                OCC[J, I] = True
            break
    else:
        print('no bridge on', nm)
for nm, fr in (('Bazaar Street', .10), ('Assembly Street', .10), ('Terrace Street', .12), ('Garrison Street', .16), ('Foundry Street', .12), ('Cistern Street', .10)):
    q = [s for s in ST if s['n'] == nm][0]
    P = q['P']
    i = max(1, int(len(P) * fr))
    p, t = P[i], P[i + 1] - P[i - 1]
    prop('arch', p[0], p[1], math.atan2(t[1], t[0]) - math.pi / 2, s=((q['hw'] + 1.6) / 7.4, 1, 1))
    for s_ in (-1, 1):
        v = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        c = p + v * s_ * (q['hw'] + 1.6)
        I, J = rect(c[0], c[1], 0, 3.2, 3.2)
        OCC[J, I] = True

# ---------------------------------------------------------------- houses along every street, front to the street, side by side
ORDER = dict(avenue=0, main=1, ring=2, lane=3)


def pick(q, wide):
    M = [(n, w) for n, w in MIX[q] if count.get(n, 0) < CAP.get(n, 999) and (not wide or CAT[n]['w'] <= wide)]
    if not M:
        return None
    w = np.array([m[1] for m in M])
    last = B[-1]['m'] if B else ''
    w = np.array([a * (.25 if m[0] == last else 1) for m, a in zip(M, w)])
    return str(rnd.choice([m[0] for m in M], p=w / w.sum()))


def along(P, side, hw, edge):
    P = resample(P, 1.)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    Nn = np.stack([-T[:, 1], T[:, 0]], 1) * side
    i = 2
    while i < len(P) - 3:
        p = P[i]
        ok = False
        q = quarter(*(p + Nn[i] * (hw + 8)))
        for t in range(6):
            n = pick(q, (None, None, None, 26, 18, 15)[t])
            if not n:
                continue
            w = CAT[n]['w']
            j = min(len(P) - 1, i + int(w / 2) + 1)
            c = P[j] + Nn[j] * (hw + edge + rnd.uniform(0, .8))
            x, y, yaw = front(n, c[0], c[1], -Nn[j][0], -Nn[j][1])
            if put(n, x, y, yaw):
                i = j + int(w / 2) + 1 + (int(rnd.integers(1, 5)) if rnd.random() < .22 else 0)
                ok = True
                break
        if not ok:
            i += 3


def square_houses(s):
    n = int(TAU * s['r'] / 1.0)
    P = np.array([(s['p'][0] + s['r'] * math.cos(TAU * i / n), s['p'][1] + s['r'] * math.sin(TAU * i / n)) for i in range(n + 1)])
    along(P, -1, 0, 1.2)


for s in SQ:
    if s['n'] not in ('Palm Garden',):
        square_houses(s)
for s in sorted(ST, key=lambda s: ORDER[s['c']]):
    for side in (1, -1):
        along(s['P'], side, s['hw'], 1.7 if s['c'] != 'lane' else 1.1)
print('houses along the streets', len(B))
# second row: what still finds room behind, small houses reached through the yards
for _ in range(9000):
    x, y = rnd.uniform(-440, 440, 2)
    if inside(x, y) < 32 or OCC[int(y - O), int(x - O)]:
        continue
    d = at(SD, x, y)
    if 8 < d < 34:
        q = quarter(x, y)
        n = str(rnd.choice(dict(works=['pump', 'workshop', 'home_vaults'], mil=['home_vaults', 'workshop', 'barracks']).get(q, ['home_drum_a', 'home_drum_b', 'home_vaults', 'shop_corner'])))
        if n == 'shop_corner':
            n = 'home_drum_a'
        e = 2.
        g = np.array([at(SD, x + e, y) - at(SD, x - e, y), at(SD, x, y + e) - at(SD, x, y - e)])
        if np.linalg.norm(g) > .1 and count.get(n, 0) < CAP.get(n, 999):
            put(n, x, y, face(-g[0], -g[1]), gap=2.2)
for b in B:
    I, J = rect(b['x'], b['y'], math.radians(b['yaw']), b['w'], b['d'])
    b['z'] = round(float(np.median(WALKZ[J, I])) + .02, 3)
print('houses', len(B), count)
import pickle
TMP = os.path.join(os.environ.get('TEMP', '.'), 'dh_city_plan.pkl')
pickle.dump({k: globals()[k] for k in 'B PROPS ST SQ POI STOPS SD MAIN TER WALKZ GROUND OCC IN TOWERS TR Lt RZ count CORNER'.split()}, open(TMP, 'wb'))
exec(open(os.path.join(W, 'plan_tram.py')).read())
exec(open(os.path.join(W, 'plan_grow.py')).read())
exec(open(os.path.join(W, 'plan_life.py')).read())
