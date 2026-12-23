"""second half of the plan: what stands in the streets, where people walk, and where they stay"""
exec(open(os.path.join(W, 'plan_map.py')).read())
rnd = np.random.default_rng(77)
STREETS = {s['n']: s for s in ST if s['n']}

# ---------------------------------------------------------------- what is in the way, half metre raster
M2 = N * 2
BLK = np.zeros((M2, M2), bool)


def cells(x, y, r):
    i0, i1, j0, j1 = [int(np.clip(q, 0, M2)) for q in ((x - r - O) * 2, (x + r - O) * 2 + 1, (y - r - O) * 2, (y + r - O) * 2 + 1)]
    X, Y = np.meshgrid((np.arange(i0, i1) + .5) / 2 + O, (np.arange(j0, j1) + .5) / 2 + O)
    return slice(j0, j1), slice(i0, i1), X, Y


def block(x, y, r):
    J, I, X, Y = cells(x, y, r)
    BLK[J, I] |= np.hypot(X - x, Y - y) < r


def block_rect(x, y, yaw, w, d):
    J, I, X, Y = cells(x, y, math.hypot(w, d) / 2)
    c, s = math.cos(yaw), math.sin(yaw)
    BLK[J, I] |= (np.abs((X - x) * c + (Y - y) * s) < w / 2) & (np.abs(-(X - x) * s + (Y - y) * c) < d / 2)


def clear(x, y, r=.35):
    J, I, X, Y = cells(x, y, r)
    return not (BLK[J, I] & (np.hypot(X - x, Y - y) < r + .25)).any()


def clear_line(a, b, r=.3):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / .5))
    return all(clear(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r) for t in np.linspace(0, 1, n))


def loc(o, x, y):
    """kit coordinates of a house or prop to the ground. The game keeps them as they are: the front is -y there too, so a placement takes the plan's yaw"""
    a = math.radians(o['yaw'])
    return o['x'] + x * math.cos(a) - y * math.sin(a), o['y'] + x * math.sin(a) + y * math.cos(a)


for x, y, r, c in TOWERS:
    block(x, y, r + .3)
for b in B:
    if b['m'] == 'market_hall':
        for x in np.linspace(-20.4, 20.4, 7):
            for s_ in (-1, 1):
                block(*loc(b, x, s_ * 10.6), 1.0)
        for x in (-15, -8.5, 8.5, 15):
            for s_ in (-1, 1):
                block_rect(*loc(b, x, s_ * 4.6), math.radians(b['yaw']), 4.4, 3.)
    else:
        block_rect(b['x'], b['y'], math.radians(b['yaw']), b['w'] - .3, b['d'] - .3)
#            how much room a thing takes: radius, or (w, d, offset x, offset y)
ROOM = dict(lamp=.35, lamp_twin=.5, bench_a=(2.4, .7, 0, 0), bench_b=1.65, planter_a=.95, planter_b=(3.5, 1.1, 0, 0), planter_c=.75, palms_a=1.25, palms_b=1.25, crate_a=1.6, crate_b=1.9, jars=1.1, tables=2.3, sign_a=(3.4, .4, 0, 0),
            sign_b=.3, sign_c=.9, billboard=(9.4, 3, 0, 1), banner=.45, fountain_a=7.5, fountain_b=1.1, notice=(2.6, .5, 0, 0), rack=(5, .5, 0, 0), arch=0, station=(5.0, 28, 9.5, 0), tram_arch=0, tram_leg=1.45, tram_beam=0, bridge=0, hauler_a=(3.8, 8.8, 0, 0),
            hauler_b=(3.8, 8.8, 0, 0), skiff_a=(2.7, 4.5, 0, 0), skiff_b=(2.7, 4.5, 0, 0), cart=(1.8, 3.6, 0, -.6), pole=.3, wire=0, barrier=(3.8, 1.1, 0, 0), bollard=.3, pipes_a=(10, 1.7, 0, .3), pipes_b=1.4, rug=(5.6, 3.4, 0, 0), sunwheel=7.6, canopy_a=0, canopy_b=0)
ROOM.update({'stall_' + c: (4.7, 3.2, 0, 0) for c in 'abcd'})


def occupy(p):
    r = ROOM[p['m']]
    a = math.radians(p['yaw'])
    if isinstance(r, tuple):
        block_rect(*loc(p, r[2], r[3]), a, r[0], r[1])
    elif r:
        block(p['x'], p['y'], r)
    if p['m'] == 'bridge':
        for s_ in (-1, 1):
            block_rect(*loc(p, s_ * 8.9, 0), a, 1.9, 4.2), block_rect(*loc(p, s_ * 6.7, 6.4), a, 3.5, 9.8)
    if p['m'] == 'station':
        for y in (-10, 0, 10):
            block(*loc(p, 6.55, y), .95)
    if p['m'] == 'tram_arch':
        for y in (-19, 19):
            for x in (-3.7, 3.7):
                block(*loc(p, x, y), 1.7)
    if p['m'] == 'arch':
        for s_ in (-1, 1):
            block(*loc(p, s_ * 7.4 * p['s'][0], 0), 1.6)


for p in PROPS:
    occupy(p)


def fits(n, x, y, yaw, pad=.25):
    r = ROOM[n]
    if isinstance(r, tuple):
        w, d = r[0] + pad * 2, r[1] + pad * 2
        c, s = math.cos(yaw), math.sin(yaw)
        cx, cy = x + r[2] * c - r[3] * s, y + r[2] * s + r[3] * c
        u, v = np.meshgrid(np.linspace(-w / 2, w / 2, int(w * 2) + 2), np.linspace(-d / 2, d / 2, int(d * 2) + 2))
        X, Y = cx + u * c - v * s, cy + u * s + v * c
        return not BLK[np.clip(((Y - O) * 2).astype(int), 0, M2 - 1), np.clip(((X - O) * 2).astype(int), 0, M2 - 1)].any()
    return clear(x, y, r + pad)


def add(n, x, y, yaw, pad=.25, force=False, **k):
    if not force and not fits(n, x, y, yaw, pad):
        return None
    if inside(x, y) < 18:
        return None
    prop(n, x, y, yaw, **k)
    occupy(PROPS[-1])
    return PROPS[-1]


# ---------------------------------------------------------------- walking band of every street: from .. to metres right and left of its middle
for s in ST:
    s['lo'], s['hi'] = .4, s['hw'] - 2.3
    if s['c'] == 'lane':
        s['lo'], s['hi'] = .3, s['hw'] - 1.7
    if s['n'] == 'Ring Street':
        s['lo'] = 2.3
    if s['n'] == 'Bazaar Street':
        s['hi'] = 2.6
    if s['n'] == 'Gate Avenue':
        s['lo'], s['hi'] = 7.5, 11.6                                         # the middle belongs to machines and wagons
    if s['n'] == 'Wall Road':
        s['hi'] = 2.4


def tangents(P):
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    return T, np.stack([-T[:, 1], T[:, 0]], 1)


def own(s, p, m=2.5):
    """is this point beside street s only, and not in the mouth of another one or on a square"""
    for q in ST:
        if q is not s and np.min(np.hypot(q['P'][:, 0] - p[0], q['P'][:, 1] - p[1])) < q['hw'] + m:
            return False
    return all(math.hypot(p[0] - q['p'][0], p[1] - q['p'][1]) > q['r'] + 1 for q in SQ)


# monuments first
for s in SQ:
    if s['mon']:
        add(s['mon'], s['p'][0], s['p'][1], math.radians(s.get('yaw', 0)), force=True)
        POI.append(dict(n=s['n'], x=round(s['p'][0], 1), y=round(s['p'][1], 1), k='square'))
    elif s['n'] not in ('Tower Plaza', 'Lantern Bazaar'):
        POI.append(dict(n=s['n'], x=round(s['p'][0], 1), y=round(s['p'][1], 1), k='square'))
POI.append(dict(n='Great Tower', x=40, y=10, k='civic')), POI.append(dict(n='Assembly Dome', x=-190, y=-215, k='civic')), POI.append(dict(n='South Dome', x=225, y=215, k='civic')), POI.append(dict(n='City Gate', x=-520, y=0, k='gate'))
s = SQ[2]
POI.append(dict(n='Lantern Bazaar', x=round(s['p'][0] - 20, 1), y=round(s['p'][1] + 26, 1), k='square'))

# stalls along the bazaar street and round its square
nst = 0
s = STREETS['Bazaar Street']
P = resample(s['P'], 1.)
T, Nn = tangents(P)
for side in (1, -1):
    i = 8
    while i < len(P) - 6:
        p = P[i] + Nn[i] * side * 5.7
        if own(s, p, 3.5) and add('stall_' + 'abcd'[nst % 4], p[0], p[1], face(*(-Nn[i] * side)), .3):
            nst += 1
            i += int(rnd.integers(6, 9))
        else:
            i += 1
s = SQ[2]
for k in range(80):
    a = TAU * k / 80
    p = np.array(s['p']) + 38.6 * np.array([math.cos(a), math.sin(a)])
    if min(np.min(np.hypot(q['P'][:, 0] - p[0], q['P'][:, 1] - p[1])) - q['hw'] for q in ST) > 3.4 and add('stall_' + 'bcad'[nst % 4], p[0], p[1], face(-math.cos(a), -math.sin(a)), .9):
        nst += 1
for sq, a0 in ((8, 200), (4, 150), (10, 250), (1, 30)):
    for k in range(5):
        a = math.radians(a0 + 17 * k * (24. / SQ[sq]['r'] + .5))
        p = np.array(SQ[sq]['p']) + (SQ[sq]['r'] - 5) * np.array([math.cos(a), math.sin(a)])
        if min(np.min(np.hypot(q['P'][:, 0] - p[0], q['P'][:, 1] - p[1])) - q['hw'] for q in ST) > 2.5 and add('stall_' + 'abcd'[nst % 4], p[0], p[1], face(-math.cos(a), -math.sin(a)), .6):
            nst += 1
print('stalls', nst)

# rows of furniture along the streets
for s in ST:
    P = resample(s['P'], 1.)
    T, Nn = tangents(P)
    c = s['c']
    if len(P) < 14:
        continue
    q0 = quarter(*P[len(P) // 2])
    if c == 'avenue':
        for i in range(12, len(P) - 4, 14):
            for side in (1, -1):
                p = P[i] + Nn[i] * side * 13.4
                f = face(*(-Nn[i] * side))
                if not own(s, P[i] + Nn[i] * side * 16.5, 1):
                    continue
                m = (i // 14) % 4
                add(('lamp_twin', 'palms_a', 'lamp_twin', 'bench_a')[m], p[0], p[1], f + (math.pi / 2 if m in (0, 2) else 0))
                p2 = P[min(i + 7, len(P) - 1)] + Nn[i] * side * 13.6
                add(('planter_b', 'banner', 'planter_a', 'planter_b')[m], p2[0], p2[1], f)
        continue
    step = 25 if c != 'lane' else 30
    side, k = 1, int(rnd.integers(0, 4))
    for i in range(7, len(P) - 5, step):
        p = P[i] + Nn[i] * side * (s['hw'] - .75)
        f = face(*(-Nn[i] * side))
        if own(s, p, .8) and at(TER, *p) % TH < .1:
            add('lamp', p[0], p[1], f, .1)
        if c != 'lane':
            for e, sd in ((7, side), (13, -side), (19, side)):
                j = min(i + e, len(P) - 1)
                p = P[j] + Nn[j] * sd * (s['hw'] - .95)
                f = face(*(-Nn[j] * sd))
                if own(s, p, 2) and (rnd.random() < .8):
                    k += 1
                    n = ('bench_a', 'planter_a', 'sign_c', 'bench_a', 'planter_c', 'planter_b', 'bollard', 'notice')[k % 8]
                    add(n, p[0], p[1], f)
        elif s['n'] != 'Wall Road':
            j = min(i + 11, len(P) - 1)
            p = P[j] + Nn[j] * -side * (s['hw'] - .45)
            if own(s, p, 1) and rnd.random() < .5:
                k += 1
                add(('jars', 'planter_a', 'planter_c', 'bollard')[k % 4], p[0], p[1], face(*(Nn[j] * side)), .05)
        side = -side
# wires on poles along every third lane
nw = 0
for i, s in enumerate([s for s in ST if s['c'] == 'lane' and not s['n']]):
    if i % 3 or len(s['P']) < 16:
        continue
    P = resample(s['P'], 1.)
    T, Nn = tangents(P)
    last = None
    for j in range(4, len(P) - 3, 25):
        for side in (1, -1):
            p = P[j] + Nn[j] * side * (s['hw'] + .35)
            if fits('pole', p[0], p[1], 0, .05) and own(s, p, .5):
                a = math.atan2(T[j][1], T[j][0]) - math.pi / 2
                add('pole', p[0], p[1], a, .05)
                e = PROPS[-1]
                if last and math.hypot(last['x'] - e['x'], last['y'] - e['y']) < 34:
                    L = math.hypot(last['x'] - e['x'], last['y'] - e['y'])
                    dz = e['z'] - last['z']
                    prop('wire', (last['x'] + e['x']) / 2, (last['y'] + e['y']) / 2, math.atan2(e['y'] - last['y'], e['x'] - last['x']) - math.pi / 2, (last['z'] + e['z']) / 2, (1, L, 1), roll=round(math.degrees(math.atan2(dz, L)), 2))
                    nw += 1
                last = e
                break
        else:
            last = None
# cloth over the bazaar's lanes
nc = 0
for s in ST:
    if s['c'] != 'lane' or s['n']:
        continue
    P = resample(s['P'], 1.)
    T, Nn = tangents(P)
    n, hw = ('canopy_a', 4.9) if s['hw'] < 4 else ('canopy_b', 6.)
    i = 6
    while i < len(P) - 6:
        p = P[i]
        ok = quarter(*p) in ('bazaar', 'gate', 'old') and rnd.random() < (.75 if quarter(*p) == 'bazaar' else .12)
        if ok and all(not clear(*(p + Nn[i] * sd * (hw + .9) + T[i] * e), .5) for sd in (1, -1) for e in (-2.5, 2.5)):
            prop(n, p[0], p[1], math.atan2(T[i][1], T[i][0]) - math.pi / 2)
            nc += 1
            i += 13
        else:
            i += 4
print('wires', nw, 'canopies', nc)

# the squares
for k, s in enumerate(SQ):
    c0, r = np.array(s['p']), s['r']
    n = max(6, int(TAU * r / 24))
    for i in range(n):
        a = TAU * (i + .5) / n
        d = np.array([math.cos(a), math.sin(a)])
        p = c0 + d * (r - 1.6)
        if min(np.min(np.hypot(q['P'][:, 0] - p[0], q['P'][:, 1] - p[1])) - q['hw'] for q in ST) > 1.2:
            add('lamp_twin' if r > 30 else 'lamp', p[0], p[1], face(*-d) + (math.pi / 2 if r > 30 else 0))
    things = {0: ['bench_a', 'planter_b', 'palms_a', 'bench_a', 'planter_a', 'sign_c', 'palms_b', 'bench_a', 'tables'] * 3, 1: ['bench_a', 'tables', 'palms_a', 'bench_a', 'sign_a', 'bench_a', 'planter_b', 'tables', 'skiff_a'],
              3: ['bench_a', 'planter_b', 'palms_b', 'bench_a', 'notice', 'bench_a', 'planter_a', 'tables'], 4: ['bench_a', 'palms_a', 'tables', 'bench_a', 'planter_b', 'jars', 'tables', 'bench_a'],
              5: ['bench_a', 'planter_b', 'palms_a', 'bench_a', 'planter_b', 'palms_b', 'bench_a', 'planter_a', 'bench_a'], 6: ['banner', 'barrier', 'banner', 'hauler_a', 'barrier', 'banner', 'crate_b', 'banner', 'barrier'],
              7: ['hauler_b', 'crate_b', 'pipes_b', 'hauler_a', 'crate_a', 'crate_b', 'pipes_b', 'skiff_b'], 8: ['hauler_a', 'skiff_a', 'hauler_b', 'skiff_b', 'hauler_a', 'crate_a', 'hauler_b', 'cart', 'skiff_a', 'crate_b', 'notice'],
              9: ['jars', 'palms_b', 'bench_a', 'cart', 'bench_a'], 10: ['palms_a', 'bench_a', 'palms_b', 'planter_a', 'palms_a', 'bench_a', 'planter_c', 'palms_b', 'bench_a', 'rug'], 11: ['bench_a', 'planter_a', 'bench_a', 'sign_c', 'tables'],
              2: ['rug', 'jars', 'tables', 'rug', 'crate_a', 'tables', 'cart']}[k]
    for i, n in enumerate(things):
        for t in range(30):
            a = TAU * (i + .15 + rnd.uniform(-.2, .2) + t * .13) / len(things)
            d = np.array([math.cos(a), math.sin(a)])
            rr = r - {'hauler_a': 6, 'hauler_b': 6, 'skiff_a': 4.5, 'skiff_b': 4.5, 'tables': 4.4, 'rug': 4.5}.get(n, 2.6)
            if k == 2:
                rr = 31.5
            p = c0 + d * rr
            if min(np.min(np.hypot(q['P'][:, 0] - p[0], q['P'][:, 1] - p[1])) - q['hw'] for q in ST) > 1.6 and add(n, p[0], p[1], face(*-d) + (0 if n[:4] not in ('haul',) else .35), .5):
                break
# ---- islands: what makes a square a place to be and not only to cross. Small groups of things that belong together, set between the ways across
RI = np.random.default_rng(4711)
ISLE = dict(
    green=[('planter_b', 0, 0, 0), ('bench_a', 0, -1.45, 0), ('bench_a', 0, 1.45, 180)],
    palm=[('palms_a', 0, 0, 0), ('bench_a', -2.9, 0, 0), ('bench_a', 2.9, 0, 0), ('planter_c', 0, -2.3, 0)],
    garden=[('palms_b', 0, .6, 40), ('bench_b', 3.4, 0, 0), ('planter_a', 1.2, -1.9, 0), ('palms_a', -3.2, .4, 90), ('planter_c', -1.4, -1.5, 0)],
    cafe=[('tables', 0, 0, 0), ('tables', 5.2, .6, 70), ('sign_c', -2.9, -1.4, 15), ('planter_a', 2.6, -2.2, 0)],
    stall=[('stall_a', 0, 0, 0), ('jars', 3.8, .3, 0), ('crate_a', -4.2, .7, 20)],
    stalls=[('stall_b', 0, -1.95, 0), ('stall_c', 0, 1.95, 180), ('jars', 3.8, 0, 0)],
    row=[('stall_d', -2.7, 0, 0), ('stall_c', 2.7, 0, 0), ('crate_a', 6.8, .6, 0), ('planter_a', -6.2, -.4, 0)],
    cart=[('cart', 0, 0, 25), ('jars', 2.8, .5, 0), ('planter_a', -2.4, 0, 0)],
    read=[('notice', 0, 0, 0), ('bench_a', 3.2, 0, 0), ('planter_a', -2.4, 0, 0)],
    rugs=[('rug', 0, 0, 0), ('jars', 4.2, 0, 0), ('crate_a', -4.6, .4, 0)],
    load=[('crate_b', 0, 0, 10), ('crate_a', 3.9, .3, 70), ('cart', 7., 0, 10)],
    ride=[('skiff_a', 0, 0, 30), ('skiff_b', 3.9, .4, 25), ('crate_a', -3.6, .4, 0)],
    haul=[('hauler_a', 0, 0, 90), ('crate_b', 0, -3.9, 30), ('crate_a', 3.6, -3.7, 0)],
    pipes=[('pipes_a', 0, 0, 0), ('pipes_b', 6.8, 0, 0), ('crate_b', -7.4, 0, 0)],
    flags=[('banner', -2.6, 0, 0), ('barrier', 0, 0, 0), ('banner', 2.6, 0, 0)],
    light=[('lamp_twin', 0, 0, 90), ('planter_a', -1.7, 0, 0), ('planter_a', 1.7, 0, 0)])
WHAT = {0: 'green cafe palm stall light garden read stalls green cart cafe palm row light', 1: 'row green cafe stalls palm cart light', 2: 'row stalls rugs cafe cart stall palm', 3: 'cafe green stall read palm light garden', 4: 'garden cafe stalls green rugs light',
        5: 'garden green cafe light palm stall read', 6: 'flags ride load light haul flags', 7: 'pipes load haul cart ride light', 8: 'rugs ride stalls load cafe haul palm cart', 9: 'cart garden rugs stall green', 10: 'garden palm rugs garden cafe green', 11: 'green cafe palm stall read'}
nis = 0
for k, s in enumerate(SQ):
    c0, r, core = np.array(s['p']), s['r'], max(s['core'], 7.5 if s['mon'] == 'sunwheel' else 0)
    rr = 76. if k == 0 else 30. if k == 2 else core + max(2.2, (r - core) * .42)
    half = 6.6 if k == 0 else 2.2
    # the ways in: straight from the last step of a street to the ring people walk round on
    ways = []
    for q in ST:
        P = resample(q['P'], 3.)
        d = np.hypot(P[:, 0] - c0[0], P[:, 1] - c0[1])
        for i in np.nonzero(np.abs(np.diff((d < r).astype(int))))[0]:
            ways.append(P[i] - c0)
        if r <= d.min() < r + 9:
            ways.append(P[int(np.argmin(d))] - c0)
    names, j = WHAT[k].split(), 0
    bands = [rr + half + 2.6]
    if core or k == 0:
        bands.append(rr - half - 2.6)
    for R in bands:
        if not (core + 3.6 < R < r - 2.2):
            continue
        if R > rr:
            R = max(R, (R + r - 3.2) / 2)
        a = float(RI.uniform(0, 1))
        end = a + TAU - 6. / R
        while a < end:
            d = np.array([math.cos(a), math.sin(a)])
            p = c0 + d * R
            # not across a way in
            free = all(not (w @ d > 0 and abs(w[0] * d[1] - w[1] * d[0]) * R / (np.linalg.norm(w) + 1e-6) < 5.6) for w in ways)
            if free:
                n = names[j % len(names)]
                yaw = math.degrees(face(*-d)) + float(RI.uniform(-9, 9))
                o = dict(x=p[0], y=p[1], yaw=yaw)
                got = [add(m, *loc(o, lx, ly), math.radians(yaw + tt), .3) for m, lx, ly, tt in ISLE[n]]
                if sum(g is not None for g in got):
                    j, nis = j + 1, nis + 1
                    a += float(RI.uniform(10.5, 13.5)) / R
                    continue
            a += 1.6 / R
print('islands', nis)
# wagons at the edge of the works' and the gate's streets, crates by the shops
for nm, m in (('Foundry Street', 5), ('Garrison Street', 3), ('Ring Street', 7), ('Assembly Street', 2)):
    s = STREETS[nm]
    P = resample(s['P'], 1.)
    T, Nn = tangents(P)
    for t in range(m * 8):
        i = int(rnd.integers(10, len(P) - 10))
        sd = (1, -1)[t % 2]
        p = P[i] + Nn[i] * sd * (s['hw'] - 1.75)
        if own(s, p, 6) and m > 0 and add(('hauler_a', 'hauler_b', 'skiff_a', 'cart')[t % 4], p[0], p[1], face(*(T[i] * -sd)), .5):
            m -= 1
# yards: what people keep behind their houses, not everywhere
YARD = dict(core=['planter_c', 'crate_a', 'palms_b'], terrace=['palms_a', 'planter_a', 'palms_b', 'bench_b', 'planter_c'], gate=['crate_b', 'skiff_a', 'rack', 'jars', 'cart', 'palms_b'], bazaar=['crate_a', 'rack', 'jars', 'crate_b', 'rack', 'palms_b'],
            south=['rack', 'palms_a', 'jars', 'planter_c', 'palms_b', 'rug'], works=['crate_b', 'pipes_a', 'pipes_b', 'crate_a', 'pipes_a', 'hauler_b'], mil=['crate_b', 'barrier', 'pipes_b', 'skiff_b'], old=['rack', 'jars', 'palms_a', 'palms_b', 'planter_c', 'rack', 'bench_b'])
ny = 0
seen = []
for t in range(14000):
    x, y = rnd.uniform(-445, 445, 2)
    if inside(x, y) < 24 or at(SD, x, y) < 2.2 or any(abs(x - a) < 9 and abs(y - b) < 9 for a, b in seen):
        continue
    q = quarter(x, y)
    e = 2.
    g = np.array([at(SD, x + e, y) - at(SD, x - e, y), at(SD, x, y + e) - at(SD, x, y - e)])
    n = str(rnd.choice(YARD[q]))
    if abs(float(terrace_sd(x, y))) > 6 and add(n, x, y, face(-g[0], -g[1]) if np.linalg.norm(g) > .1 else rnd.uniform(0, 6), .7):
        seen.append((x, y))
        ny += 1
# billboards look down the big streets
nbb = 0
for t in range(6000):
    x, y = rnd.uniform(-440, 440, 2)
    if nbb < 7 and 2.5 < at(MAIN, x, y) < 9 and inside(x, y) > 40 and all(math.hypot(x - p['x'], y - p['y']) > 150 for p in PROPS if p['m'] == 'billboard'):
        e = 2.
        g = np.array([at(MAIN, x + e, y) - at(MAIN, x - e, y), at(MAIN, x, y + e) - at(MAIN, x, y - e)])
        if add('billboard', x, y, face(-g[0], -g[1]), .3):
            nbb += 1
print('yards', ny, 'billboards', nbb, 'props', len(PROPS))
grow_clear()
grow_walks()
grow_floors()

# ---------------------------------------------------------------- the walking graph
ND, ED = [], []                                                              # nodes [x, y], edges [a, b, lo, hi]


def node(x, y):
    ND.append((float(x), float(y)))
    return len(ND) - 1


def edge(a, b, lo, hi):
    """keeps the widest free band on both sides; gives up when even the middle is blocked"""
    A, C = np.array(ND[a]), np.array(ND[b])
    d = C - A
    L = np.linalg.norm(d)
    if L < .2:
        return False
    n = np.array([-d[1], d[0]]) / L
    pts = [A + d * t for t in np.linspace(0, 1, max(2, int(L / .6)))]

    def free(o):
        return all(clear(*(p + n * o * s_), .3) for p in pts for s_ in (1, -1))
    while hi > lo + .2 and not free(hi):
        hi -= .4
    if hi < lo:
        hi = lo
    if not free(lo):
        o = 0.
        while o < 6 and not free(o):
            o += .4
        if o >= 6:
            return False
        lo, hi = o, max(o, min(hi, o + .6)) if free(max(o, min(hi, o + .6))) else o
    ED.append((a, b, round(lo, 2), round(hi, 2)))
    return True


RN = []
for k, s in enumerate(SQ):
    c0 = np.array(s['p'])
    core = max(s['core'], 7.5 if s['mon'] == 'sunwheel' else 0)
    rr = 76. if k == 0 else 30. if k == 2 else core + max(2.2, (s['r'] - core) * .42)
    n = max(8, int(TAU * rr / 9))
    ids = [node(*(c0 + rr * np.array([math.cos(TAU * i / n), math.sin(TAU * i / n)]))) for i in range(n)]
    for i in range(n):
        edge(ids[i], ids[(i + 1) % n], .2, 6 if k == 0 else 1.6)
    if not s['core'] and k not in (0,):
        m = node(*c0)
        for i in range(0, n, 2):
            edge(ids[i], m, .2, 1.5)
        ids.append(m)
    RN.append(ids)
SN = []
for s in ST:
    P = resample(s['P'], 7.5)
    prev = None
    ids = []
    for p in P:
        sq = [k for k, q in enumerate(SQ) if math.hypot(p[0] - q['p'][0], p[1] - q['p'][1]) < q['r'] - 1]
        if sq:
            if prev is not None:
                near = sorted(RN[sq[0]], key=lambda i: math.hypot(ND[i][0] - ND[prev][0], ND[i][1] - ND[prev][1]))[:3]
                for i in near:
                    edge(prev, i, .2, 1.5)
            prev = None
            last_sq = sq[0]
            pend = sq[0]
            ids.append(None)
            continue
        i = node(*p)
        if prev is not None:
            edge(prev, i, s['lo'], s['hi'])
        elif ids and ids[-1] is None:
            near = sorted(RN[pend], key=lambda j: math.hypot(ND[j][0] - p[0], ND[j][1] - p[1]))[:3]
            for j in near:
                edge(i, j, .2, 1.5)
        prev = i
        ids.append(i)
    SN.append([i for i in ids if i is not None])
for a, s in enumerate(ST):                                                   # where streets meet
    for e, i in enumerate(SN[a]):
        for b, q in enumerate(ST):
            if a == b or not SN[b]:
                continue
            end = e in (0, len(SN[a]) - 1)
            d = [math.hypot(ND[j][0] - ND[i][0], ND[j][1] - ND[i][1]) for j in SN[b]]
            j = int(np.argmin(d))
            if d[j] < (q['hw'] + 7 if end else 6.5):
                edge(i, SN[b][j], .2, 1.2)
grow_yards()
grow_ways()
par = list(range(len(ND)))


def root(i):
    while par[i] != i:
        par[i] = par[par[i]]
        i = par[i]
    return i


ED = list({(min(a, b), max(a, b)): (a, b, l, h) for a, b, l, h in ED}.values())
for a, b, l, h in ED:
    par[root(a)] = root(b)
cnt = {}
for i in range(len(ND)):
    cnt[root(i)] = cnt.get(root(i), 0) + 1
big = max(cnt, key=cnt.get)
keep = [i for i in range(len(ND)) if root(i) == big]
idx = {i: k for k, i in enumerate(keep)}
print('walking graph', len(ND), 'nodes', len(ED), 'edges; joined', len(keep), 'others', sorted(cnt.values())[:-1][-6:])
ND = [ND[i] for i in keep]
ED = [(idx[a], idx[b], l, h) for a, b, l, h in ED if a in idx and b in idx]
NA = np.array(ND)

# ---------------------------------------------------------------- places to stay
WALKR = np.zeros((M2, M2), bool)                                            # where walkers pass
for a, b, l, h in ED:
    A, C = np.array(ND[a]), np.array(ND[b])
    d = C - A
    L = np.linalg.norm(d)
    n = np.array([-d[1], d[0]]) / L
    for t in np.linspace(0, 1, max(2, int(L / .5))):
        for o in np.r_[np.arange(l, h, .5), h]:
            for s_ in (1, -1):
                q = A + d * t + n * o * s_
                WALKR[int((q[1] - O) * 2), int((q[0] - O) * 2)] = True


def off_path(x, y, r):
    J, I, X, Y = cells(x, y, r)
    return not (WALKR[J, I] & (np.hypot(X - x, Y - y) < r)).any()


SPOT = []
GID = [0]


def spot(k, x, y, yaw, zz=None, g=-1, h=0., link=True, role='', name=''):
    """yaw in degrees: the way the person looks"""
    n = -1
    d = np.hypot(NA[:, 0] - x, NA[:, 1] - y)
    if link:
        for i in np.argsort(d)[:7]:
            if d[i] < 32 and clear_line((x + (ND[i][0] - x) * min(.9, 1.6 / max(d[i], .1)), y + (ND[i][1] - y) * min(.9, 1.6 / max(d[i], .1))), ND[i], .25):
                n = int(i)
                break
        if n < 0:
            return False
    SPOT.append(dict(k=k, x=round(x, 2), y=round(y, 2), z=round(float(z(x, y) if zz is None else zz), 3), yaw=round(yaw % 360, 1), g=g, h=round(h, 2), n=n, q=quarter(x, y), r=role, s=name))
    return True


def group():
    GID[0] += 1
    return GID[0]


def ofs(o, k, lx, ly, look, lz=0., **kw):
    """a spot given in the frame of a building or prop; look: degrees, 0 = its front"""
    x, y = loc(o, lx, ly)
    f = math.radians(o["yaw"] + look)
    return spot(k, x, y, math.degrees(math.atan2(-math.cos(f), math.sin(f))), o['z'] + lz, **kw)


def stall_spots(o, lx, ly, turn, lz, g3):
    """merchant and customers of a market stall"""
    s_ = -1 if turn else 1
    g = group()
    ofs(o, 'sell', lx + .7 * s_, ly + 1.08 * s_, turn, lz, g=g, link=False, role='merchant', name=('fruit', 'cloth', 'food', 'parts')[g3])
    for q in ((-1.2, 0, 1.2) if g3 == 2 else (-.8, .75)):
        ofs(o, 'stool' if g3 == 2 else 'buy', lx + q * s_, ly + (-1.27 if g3 == 2 else -1.65) * s_, 180 + turn, lz, g=g, h=.52 if g3 == 2 else 0, role='customer')


def shop_spots(o, lx, ly, w, lz, kind):
    g = group()
    ofs(o, 'sell', lx - w * .16, ly + 1.55, 0, lz + .12, g=g, link=False, role='merchant', name=kind)
    for q in (-.75, .7):
        ofs(o, 'buy', lx - w * .16 + q, ly - .75, 180, lz, g=g, role='customer')


KINDS = ('jars', 'cloth', 'food', 'parts')
for b in B:
    m = b['m']
    if m.startswith('shop_row'):
        v = 'abc'.index(m[-1])
        for i in range(3):
            shop_spots(b, -7.85 + 7.85 * i, -3.95, 6.5, .3, KINDS[(v + i) % 4])
    elif m == 'shop_tall':
        shop_spots(b, -3.7, -4.9, 6.3, .3, 'cloth'), shop_spots(b, 3.7, -4.9, 6.3, .3, 'parts')
    elif m == 'shop_corner':
        g = group()
        for a, k in ((-90, 'sell'), (-112, 'buy'), (-72, 'buy')):
            r, a = (4.35 if k == 'sell' else 6.5), math.radians(a)
            ofs(b, k, r * math.cos(a), r * math.sin(a), 0 if k == 'sell' else 180 + math.degrees(a) + 90, .3, g=g, link=k != 'sell', role='merchant' if k == 'sell' else 'customer', name='jars')
    elif m == 'inn':
        ofs(b, 'sell', 1.9, -7.2, 0, .72, link=False, role='merchant', name='food', g=group())
        for sx in (-8.4, 8.4):
            for j in range(2):
                g = group()
                x, y = sx + (1.2 if j else -.6), -6.6 - 1.6 * j
                for i in range(3):
                    a = TAU * i / 3 + .4
                    ofs(b, 'stool', x + math.cos(a) * .95, y + math.sin(a) * .95, math.degrees(a) + 90 + 180, .7, g=g, h=.5)
    elif m == 'market_hall':
        for i, x in enumerate((-15, -8.5, 8.5, 15)):
            for s_ in (-1, 1):
                stall_spots(b, x, s_ * 4.4, 0 if s_ < 0 else 180, .35, (i + (s_ > 0) * 2) % 4)
    elif m == 'workshop':
        ofs(b, 'work', -8, 2.95, 180, .2, role='worker'), ofs(b, 'work', 5, 2.95, 180, .2, role='worker'), ofs(b, 'work', -1.2, -3.1, 180, .2, role='worker')
    elif m == 'works':
        ofs(b, 'work', -8.0, -11.4, 180, .25, role='worker'), ofs(b, 'carry', 0, -11.8, 0, .25, role='worker'), ofs(b, 'work', 15.6, -11.4, 180, .25, role='worker')
    elif m == 'tanks':
        ofs(b, 'work', 3, -4.75, 180, .3, role='worker'), ofs(b, 'work', -3.6, -10.6, 0, .3, role='worker')
    elif m in ('cooler', 'pump'):
        ofs(b, 'work', 3.4, -b['d'] / 2 - .4, 180, 0, role='worker'), ofs(b, 'carry', -3, -b['d'] / 2 - .8, 0, 0, role='worker')
    elif m == 'hangar':
        ofs(b, 'guard', -12, -16.6, 0, .15, role='guard'), ofs(b, 'guard', 12, -16.6, 0, .15, role='guard'), ofs(b, 'work', -4, 11.4, 180, .15, role='worker'), ofs(b, 'work', 6, 11.2, 180, .15, role='worker')
    elif m == 'barracks':
        ofs(b, 'guard', -3.4, -8.1, 0, .4, role='guard'), ofs(b, 'guard', 3.4, -8.1, 0, .4, role='guard')
    elif m == 'command':
        ofs(b, 'guard', -4.3, -13.0, 0, .6, role='guard'), ofs(b, 'guard', 4.3, -13.0, 0, .6, role='guard')
    elif m == 'watch':
        ofs(b, 'guard', 1.8, -6.0, 0, .4, role='guard')
    elif m == 'exchange':
        for x in (-3.4, 3.6):
            ofs(b, 'stand', x, -11.4, 0, 1.4)
        ofs(b, 'guard', -2.2, -7.6, 0, 1.4, role='guard'), ofs(b, 'guard', 2.2, -7.6, 0, 1.4, role='guard')
    elif rnd.random() < .4:
        ofs(b, 'stand', float(rnd.choice([-2.3, 2.3])), -b['d'] / 2 - .55, 0)
for p in list(PROPS):
    m = p['m']
    if m == 'bench_a':
        g = group()
        for x in (-.55, .55):
            ofs(p, 'sit', x, -.05, 0, g=g, h=.48)
    elif m == 'bench_b':
        for a in (20, 110, 200, 290):
            a = math.radians(a)
            ofs(p, 'sit', math.cos(a) * 1.3, math.sin(a) * 1.3, math.degrees(a) + 90, h=.5)
    elif m == 'tables':
        for x, y in ((-1., 0), (1.1, .5)):
            g = group()
            for i in range(3):
                a = TAU * i / 3 + .4
                ofs(p, 'stool', x + math.cos(a) * .95, y + math.sin(a) * .95, math.degrees(a) + 90 + 180, g=g, h=.5)
    elif m.startswith('stall_'):
        stall_spots(p, 0, 0, 0, 0, 'abcd'.index(m[-1]))
    elif m in ('notice', 'sign_c', 'sign_a'):
        ofs(p, 'look', .3, -1.35, 180), rnd.random() < .5 and ofs(p, 'look', -.7, -1.5, 180)
    elif m == 'fountain_a':
        for a in range(8):
            a = TAU * (a + rnd.random() * .6) / 8
            ofs(p, 'look', math.cos(a) * 8.1, math.sin(a) * 8.1, math.degrees(a) + 90 + 180)
    elif m == 'fountain_b':
        ofs(p, 'work', .1, -1.6, 180, role='worker')
    elif m == 'sunwheel':
        for a in range(9):
            a = TAU * (a + .3) / 9
            ofs(p, 'sit', math.cos(a) * 5.75, math.sin(a) * 5.75, math.degrees(a) + 90, .37, h=.44)
    elif m == 'station':                                                      # the foot of its stairs: whoever wants to ride comes here
        any(ofs(p, 'board', x, y, 180, g=-1, role='rider', name=p['stop']) for y in (14.6, 14.0, 15.4, 16.2) for x in (9.5, 8.9, 10.2, 8.2)) or print('no way to the stop', p['stop'], [clear(*loc(p, x, 14.6), .3) for x in (6, 7, 8, 9, 10, 11, 12)])
    elif m == 'rug':
        ofs(p, 'sell', .2, .9, 0, .05, role='merchant', name='cloth', g=group(), link=False)
    elif m == 'cart':
        off_path(*loc(p, 1.5, .1), .6) and ofs(p, 'sell', 1.5, .1, 90, role='merchant', name='fruit', g=group(), link=False)
    elif m in ('crate_b', 'pipes_b'):
        off_path(*loc(p, .3, -2.3), .5) and ofs(p, 'work', .3, -2.3, 180, role='worker')
    elif m[:6] == 'hauler':
        off_path(*loc(p, 2.5, 1.6), .5) and ofs(p, 'work', 2.5, 1.6, 90 + 180, role='worker')


# groups that stand and talk: at the edges of streets and on the squares, off the walking band
ng = 0
for t in range(14000):
    if ng >= 270:
        break
    if t % 3:
        s = SQ[int(rnd.integers(0, len(SQ)))]
        a, r = rnd.uniform(0, TAU), s['r'] * math.sqrt(rnd.uniform(.35, .95))
        x, y = s['p'][0] + r * math.cos(a), s['p'][1] + r * math.sin(a)
    else:
        s = ST[int(rnd.integers(0, len(ST)))]
        if s['c'] == 'lane' and s['hw'] < 4:
            continue
        P = s['P']
        i = int(rnd.integers(1, len(P) - 1))
        t2 = P[i + 1] - P[i - 1]
        n = np.array([-t2[1], t2[0]]) / (np.linalg.norm(t2) + 1e-9)
        x, y = P[i] + n * float(rnd.choice([-1, 1])) * (s['hw'] - 1.1)
    if not clear(x, y, 1.6) or inside(x, y) < 24 or any(q['k'] == 'talk' and math.hypot(q['x'] - x, q['y'] - y) < 9 for q in SPOT):
        continue
    if not off_path(x, y, 1.7):
        continue
    n, g, a0 = int(rnd.choice([2, 2, 3, 3, 4])), group(), rnd.uniform(0, 360)
    for i in range(n):
        a = math.radians(a0 + 360 * i / n + rnd.uniform(-9, 9))
        r = (.55, .72, .85)[n - 2]
        spot('talk', x + r * math.cos(a), y + r * math.sin(a), math.degrees(a) + 180, g=g)
    block(x, y, 1.2)
    ng += 1
# the watch drills on the parade ground
c0 = SQ[6]['p']
for a0 in (36, 108, 252):
    a = math.radians(a0)
    ox, oy = c0[0] + 9.2 * math.cos(a), c0[1] + 9.2 * math.sin(a)
    for i in range(4):
        for j in range(2):
            x, y = ox - 2.4 + 1.6 * i, oy - .8 + 1.6 * j
            if clear(x, y, .4) and off_path(x, y, .5):
                spot('guard', x, y, 90, role='guard')
# sentries at the gate and on the gate avenue
for y in (-19, 19):
    spot('guard', -500, y, 0, role='guard')
grow_spots()
from collections import Counter
print('places', len(SPOT), dict(Counter(q['k'] for q in SPOT)), dict(Counter(q['q'] for q in SPOT)))
print('roles', dict(Counter(q['r'] for q in SPOT)))

# ---------------------------------------------------------------- check: does anybody walk through something?
bad = 0
_in = {(idx[a], idx[b]) for a, b in WAYIN if a in idx and b in idx}
for a, b, l, h in ED:
    if (a, b) in _in or (b, a) in _in:
        continue
    A, C = np.array(ND[a]), np.array(ND[b])
    d = C - A
    L = np.linalg.norm(d)
    n = np.array([-d[1], d[0]]) / L
    for t in np.linspace(0, 1, max(2, int(L / .7))):
        for o in (l, h, -l, -h):
            q = A + d * t + n * o
            bad += bool(BLK[int((q[1] - O) * 2), int((q[0] - O) * 2)])
print('steps inside an obstacle', bad)

# ---------------------------------------------------------------- write
B = B + NEWB
for b in B:
    b.pop('w', 0), b.pop('d', 0), b.pop('net', 0)
plan = dict(center=[CX, CY], stops=[dict(n=n, d=round(d, 3), x=round(p[0], 1), y=round(p[1], 1), **[dict(px=round(q['x'], 3), py=round(q['y'], 3), pz=q['z'], yaw=q['yaw']) for q in PROPS if q['m'] == 'station' and q['stop'] == n][0]) for n, d, p in STOPS], buildings=B, props=PROPS, poi=POI, marks=grow_marks(),
            nodes=[[round(x, 2), round(y, 2)] for x, y in ND], edges=[[a, b, l, h] for a, b, l, h in ED], spots=SPOT, squares=[dict(n=s['n'], x=round(s['p'][0], 1), y=round(s['p'][1], 1), r=s['r'], q=s['d']) for s in SQ],
            tram=[[round(float(track(d)[0][0]), 3), round(float(track(d)[0][1]), 3), round(rail_z(d) + 9.92, 4)] for d in np.linspace(0, Lt[-1], int(round(Lt[-1] / 4)), endpoint=False)], ring=round(float(Lt[-1]), 3),
            streets=[dict(n=s['n'], hw=s['hw'], c=s['c'], P=[[round(float(x), 1), round(float(y), 1)] for x, y in resample(s['P'], 12)]) for s in ST])
json.dump(plan, open(os.path.join(OUT, 'city_plan.json'), 'w'), separators=(',', ':'))
np.savez_compressed(os.path.join(OUT, 'city_ground.npz'), GROUND=GROUND.astype(np.float32), WALKZ=WALKZ.astype(np.float32), SD=SD.astype(np.float32), MAIN=MAIN.astype(np.float32), TER=TER.astype(np.float32))
(np.round((WALKZ + 64) * 256)).astype('<u2').tofile(os.path.join(OUT, 'city_walk.r16'))     # metres = v / 256 - 64, 1 m grid from -560
print('plan', os.path.getsize(os.path.join(OUT, 'city_plan.json')) // 1024, 'KB', len(B), 'houses', len(PROPS), 'props', dict(Counter(p['m'] for p in PROPS)))
if len(sys.argv[-1]) > 4 and sys.argv[-1].endswith('.png'):
    catw = {n: (c.get('w'), c.get('d')) for n, c in CAT.items()}
    for b in B:
        b['w'], b['d'] = catw[b['m']]
    PTS = [(q['x'], q['y']) for q in SPOT] + [tuple(np.array(ND[a]) * (1 - t) + np.array(ND[b]) * t) for a, b, l, h in ED for t in (0, .33, .66)]
    check_picture(sys.argv[-1])
    if '--maps' in sys.argv:
        T_ = os.path.join(ENV, 'City', 'Textures')
        os.makedirs(T_, exist_ok=True)
        game_map(os.path.join(T_, 'T_DH_MapCity.png'))
        world_map(os.path.join(T_, 'T_DH_MapWorld.png'))
