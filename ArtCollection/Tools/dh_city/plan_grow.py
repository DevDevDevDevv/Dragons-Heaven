"""what the city was given when it grew (citynew.py). Run after plan_tram.py: chooses the ground. The city that was there stays where it is: the
old houses are untouched, and plan_life.py lays the streets' furniture as before and only then clears what a new house stands on."""
RG = np.random.default_rng(2031)
NEWB = []
#        what, x, y, the way it looks (degrees, 0 = up the map), name on the map, kind
GROW = [('guild', -407, 67, 90, 'Hunters\' Guild', 'civic'), ('research', 337, 157, 180, 'House of Design', 'work'), ('lookout', 372, 58, 270, 'The Lookout', 'square'),
        ('stack_a', 229, 100, -145, None, None), ('stack_b', -113, 358, -161, None, None), ('stack_c', -164, -362, -127, None, None),
        ('spire_a', -320, -44, -78, None, None), ('spire_a', 142, 400, 173, None, None), ('spire_a', 259, -224, 139, None, None), ('spire_a', 220, 7, -95, None, None),
        ('spire_b', -332, 76, -106, None, None), ('spire_b', -161, 340, 115, None, None), ('spire_b', 424, 73, -167, None, None), ('spire_b', -269, -290, 121, None, None), ('spire_b', 79, 328, 166, None, None), ('spire_b', 295, 61, -167, None, None),
        ('twins', -59, 127, 33, None, None), ('twins', 271, -335, 62, None, None), ('twins', -269, 55, 82, None, None), ('twins', 439, -38, 75, None, None), ('twins', -194, -377, -37, None, None)]
_obst = (IN < 22) | (np.abs(terrace_sd(gx, gy)) < 1.7)
for x, y, r, c in TOWERS:
    _obst |= np.hypot(gx - x, gy - y) < r + 1.2
for b in B:
    I, J = rect(b['x'], b['y'], math.radians(b['yaw']), CAT[b['m']]['w'] + .3, CAT[b['m']]['d'] + .3)
    _obst[J, I] = True
_yard = np.zeros((N, N), bool)
for k in (6, 7, 8):
    _yard |= np.hypot(gx - SQ[k]['p'][0], gy - SQ[k]['p'][1]) < SQ[k]['r']
_road = (SD < .5) & ~_yard
for d in np.arange(0, Lt[-1], 1.5):
    p = track(d)[0]
    i, j = int(p[0] - O), int(p[1] - O)
    _obst[j - 5:j + 6, i - 5:i + 6] = True


def _free(n, x, y, yaw):
    c = CAT[n]
    I, J = rect(x, y, yaw, c['w'] - .4, c['d'] - .4)
    return int((_obst | _road)[J, I].sum()) if TER[J, I].max() - TER[J, I].min() < 1 else 999


ROOMS = ('guild', 'research', 'clothier', 'joiner', 'gunsmith')                                  # houses one walks into from the street
for n, x, y, a, name, kind in GROW:
    best = None
    for r in range(0, 13):                                                  # the nearest place where it stands free
        for t in range(max(1, r * 6)):
            for da in (0, 7, -7, 15, -15):
                X, Y = x + r * math.cos(TAU * t / max(1, r * 6)), y + r * math.sin(TAU * t / max(1, r * 6))
                f = _free(n, X, Y, math.radians(a + da))
                if best is None or f < best[0]:
                    best = (f, X, Y, a + da)
                if f == 0:
                    break
            if best[0] == 0:
                break
        if best[0] == 0:
            break
    f, X, Y, a = best
    if f > 0:
        print('NO GROUND for', n, x, y, 'best', best)
        continue
    I, J = rect(X, Y, math.radians(a), CAT[n]['w'], CAT[n]['d'])
    _obst[J, I] = True
    q = quarter(X, Y)
    b = dict(m=n, x=round(X, 2), y=round(Y, 2), z=round(float(np.median(WALKZ[J, I])) + .02, 3), yaw=round(a % 360, 2), q=q, tint='#F3E7D0' if name else str(RG.choice(TINT[q])), seed=round(float(RG.random()), 3), w=CAT[n]['w'], d=CAT[n]['d'], new=1)
    print('new', n, b['x'], b['y'], b['yaw'], q, 'ground', round(float(WALKZ[J, I].min()), 2), 'to', round(float(WALKZ[J, I].max()), 2))
    NEWB.append(b)
    if name:
        f = math.radians(a)
        POI.append(dict(n=name, x=round(X + math.sin(f) * (b['d'] / 2 + 3), 1), y=round(Y - math.cos(f) * (b['d'] / 2 + 3), 1), k=kind, bx=b['x'], by=b['y']))
# the House of Cloth and the Joiner's House came later: the first stands where the bazaar's south side was open, the other two doors on, and neither draws anything from RG, so that all else stays as it was
for n, x, y, a, name, kind in (('clothier', -118.6, 45.2, 180, 'House of Cloth', 'shop'), ('joiner', -75., 54., 160, "The Joiner's House", 'shop'),
                                 ('gunsmith', -250., 128., 138, "The Gunsmith's", 'shop')):                             # on the market street, west of the bazaar
    I, J = rect(x, y, math.radians(a), CAT[n]['w'] - .4, CAT[n]['d'] - .4)
    if _obst[J, I].any():
        raise SystemExit('the ground of the ' + name + ' is taken')
    _obst[J, I] = True
    b = dict(m=n, x=x, y=y, z=round(float(np.median(WALKZ[J, I])) + .02, 3), yaw=a, q=quarter(x, y), tint='#F3E7D0', seed=.42, w=CAT[n]['w'], d=CAT[n]['d'], new=1)
    print('new', n, b['x'], b['y'], b['yaw'], b['q'], 'ground', round(float(WALKZ[J, I].min()), 2), 'to', round(float(WALKZ[J, I].max()), 2))
    NEWB.append(b)
    f = math.radians(a)
    POI.append(dict(n=name, x=round(x + math.sin(f) * (b['d'] / 2 + 3), 1), y=round(y - math.cos(f) * (b['d'] / 2 + 3), 1), k=kind, bx=b['x'], by=b['y']))
WAYIN = []                                                                  # filled by grow_in: the edges that lead into a house


def grow_clear():
    """after the streets are furnished: the new houses take their ground, and what stood there goes"""
    global PROPS
    n0 = len(PROPS)
    BN = np.zeros((M2, M2), bool)
    X, Y = (np.meshgrid((np.arange(M2) + .5) / 2 + O, (np.arange(M2) + .5) / 2 + O))
    for b in NEWB:
        if b['m'] == 'highwalk':
            continue
        c, s = math.cos(math.radians(b['yaw'])), math.sin(math.radians(b['yaw']))
        u, v = (X - b['x']) * c + (Y - b['y']) * s, -(X - b['x']) * s + (Y - b['y']) * c
        BN |= (np.abs(u) < b['w'] / 2 + .2) & (np.abs(v) < b['d'] / 2 + .2)
        if b['m'] in ROOMS:
            BN |= (np.abs(u) < 4.6) & (v < 0) & (v > -b['d'] / 2 - 4)       # the way to the door
    def hit(p):
        r = ROOM.get(p['m'], 0) if p['m'][:4] not in ('tram', 'stat') else 0
        a = math.radians(p['yaw'])
        if isinstance(r, tuple):
            w, d = r[0], r[1]
            cx, cy = loc(p, r[2], r[3])
        else:
            w = d = max(r * 1.6, .5)
            cx, cy = p['x'], p['y']
            if p['m'] in ('wire', 'canopy_a', 'canopy_b'):
                w, d = (.4, p['s'][1]) if p['m'] == 'wire' else (8, 9)
        u, v = np.meshgrid(np.linspace(-w / 2, w / 2, int(w) + 2), np.linspace(-d / 2, d / 2, int(d) + 2))
        c, s = math.cos(a), math.sin(a)
        i, j = np.clip(((cx + u * c - v * s - O) * 2).astype(int), 0, M2 - 1), np.clip(((cy + u * s + v * c - O) * 2).astype(int), 0, M2 - 1)
        return BN[j, i].any()
    gone = [p for p in PROPS if hit(p)]
    ids = {id(p) for p in gone}
    PROPS = [p for p in PROPS if id(p) not in ids]
    for p in gone:                                                          # their places are free again
        r = ROOM.get(p['m'], 0)
        R = math.hypot(r[0], r[1]) / 2 + 1 if isinstance(r, tuple) else r + .5
        J_, I_, x_, y_ = cells(p['x'], p['y'], R)
        BLK[J_, I_] &= ~(np.hypot(x_ - p['x'], y_ - p['y']) < R)
    for p in PROPS:
        occupy(p)
    BLK[:] |= BN
    for b in NEWB:
        if b['m'] in ROOMS:                                 # but one may walk up to the door
            block_free(b, 4.4, -b['d'] / 2 - 4, -b['d'] / 2 + .6)
    from collections import Counter
    print('cleared for the new houses', n0 - len(PROPS), dict(Counter(p['m'] for p in gone)))


def block_free(b, half, v0, v1):
    J_, I_, x_, y_ = cells(b['x'], b['y'], math.hypot(b['w'], b['d']) / 2 + 6)
    c, s = math.cos(math.radians(b['yaw'])), math.sin(math.radians(b['yaw']))
    u, v = (x_ - b['x']) * c + (y_ - b['y']) * s, -(x_ - b['x']) * s + (y_ - b['y']) * c
    BLK[J_, I_] &= ~((np.abs(u) < half) & (v > v0) & (v < v1))


# ---------------------------------------------------------------- the walks above the street: where nothing is in their way, high or low
def grow_walks(want=3):
    L, W = 23.9, 1.9
    feet = [(sx * x, sy * 1.05, .9, .9) for sx in (-1, 1) for sy in (-1, 1) for x in (7.6, 14.0)] + [(0, 0, 2.1, 2.1)]
    pts = np.array([(x, y) for x in np.r_[np.arange(-L, -14.2, .5), np.arange(14.4, L + .1, .5)] for y in np.arange(-W, W + .1, .5)] + [(fx + u, fy + v) for fx, fy, w, d in feet for u in np.arange(-w / 2, w / 2 + .1, .4) for v in np.arange(-d / 2, d / 2 + .1, .4)])
    deck = np.array([(x, y) for x in np.arange(-L, L + .1, 1.) for y in ((-4.8, -2.4, 0, 2.4, 4.8) if True else ())])
    tall = np.zeros((N, N), bool)                                           # whatever is higher than a man can stand under
    for b in B + NEWB:
        I, J = rect(b['x'], b['y'], math.radians(b['yaw']), CAT[b['m']]['w'] + 1.5, CAT[b['m']]['d'] + 1.5)
        tall[J, I] = True
    for x, y, r, c in TOWERS:
        tall |= np.hypot(gx - x, gy - y) < r + 2
    for d in np.arange(0, Lt[-1], 1.5):
        i, j = int(track(d)[0][0] - O), int(track(d)[0][1] - O)
        tall[j - 9:j + 10, i - 9:i + 10] = True
    for p in PROPS:
        c = CAT[p['m']]
        if c['hi'][2] * p['s'][2] + (0 if p['m'] not in ('wire',) else 9) > 4.4 or p['m'].startswith(('canopy', 'wire', 'station', 'bridge')):
            I, J = rect(p['x'], p['y'], math.radians(p['yaw']), (c['hi'][0] - c['lo'][0]) * p['s'][0] + .6, (c['hi'][1] - c['lo'][1]) * p['s'][1] + .6)
            tall[J, I] = True
    got = []
    xs = np.arange(-430, 431, 3.)
    X, Y = np.meshgrid(xs, xs)
    _no = np.zeros((N, N), bool)
    for k in range(1, 12):
        _no |= np.hypot(gx - SQ[k]["p"][0], gy - SQ[k]["p"][1]) < SQ[k]["r"] + 8
    ok = ((SD < 1) & (IN > 40) & (np.abs(gy) > 24) & ~_no)[(Y - O).astype(int), (X - O).astype(int)]
    X, Y = X[ok], Y[ok]
    for a in range(0, 180, 10):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bad = np.zeros(len(X))
        for u, v in deck:
            bad += tall[np.clip((Y + u * s + v * c - O).astype(int), 0, N - 1), np.clip((X + u * c - v * s - O).astype(int), 0, N - 1)]
        for i in np.nonzero(bad == 0)[0]:
            x_, y_ = X[i] + pts[:, 0] * c - pts[:, 1] * s, Y[i] + pts[:, 0] * s + pts[:, 1] * c
            hits = int(BLK[((y_ - O) * 2).astype(int), ((x_ - O) * 2).astype(int)].sum())
            zz = z(X[i] + np.linspace(-L, L, 9) * c, Y[i] + np.linspace(-L, L, 9) * s)
            if hits == 0 and zz.max() - zz.min() < .7:
                busy = float(SD[int(Y[i] - O), int(X[i] - O)])
                got.append((busy + float(RG.uniform(0, 3)), float(X[i]), float(Y[i]), a))
    got.sort()
    print('places for a high walk', len(got))
    # the three that were chosen before the House of Cloth was built stay, as long as the ground under them is still free
    old = [(83., -46., 40, .372), (317., 26., 170, .941), (-265., 239., 130, .251)]
    at = {(x, y, a) for _, x, y, a in got}
    got = [(0, *o[:3]) for o in old if o[:3] in at] + got
    n = 0
    for _, x, y, a in got:
        if n >= want:
            break
        if all(math.hypot(x - b['x'], y - b['y']) > 150 for b in NEWB if b['m'] == 'highwalk'):
            zz = float(np.median(z(x + np.linspace(-L, L, 9) * math.cos(math.radians(a)), y + np.linspace(-L, L, 9) * math.sin(math.radians(a)))))
            NEWB.append(dict(m='highwalk', x=round(x, 2), y=round(y, 2), z=round(zz, 3), yaw=a, q=quarter(x, y), tint='#F0E2C6', seed={o[:3]: o[3] for o in old}.get((x, y, a), .5), w=48, d=8, new=1))
            b = NEWB[-1]
            for sx in (-1, 1):
                block_rect(*loc(b, sx * 19.1, 0), math.radians(a), 9.6, 3.7)
            for fx, fy, w, d in feet:
                block(*loc(b, fx, fy), w / 2 + .1)
            print('high walk', b['x'], b['y'], a, b['q'])
            n += 1


# ---------------------------------------------------------------- inside: how people get in, and where they stay
def grow_ways():
    """nodes along the ways in, before the net is joined up"""
    for b in NEWB:
        c = CAT[b['m']]
        b['net'] = []
        for w in c.get('ways', []):
            wide, P = w[-1], w[:-1]
            ids = []
            for p in P:
                q = loc(b, *p)
                old = [i for i in b['net'] if math.hypot(ND[i][0] - q[0], ND[i][1] - q[1]) < .4]
                ids.append(old[0] if old else node(*q))
                if not old:
                    b['net'].append(ids[-1])
            for i, j in zip(ids[:-1], ids[1:]):
                ED.append((i, j, 0., wide)), WAYIN.append((i, j))
        if b['net']:
            f = ND[b['net'][0]]
            near = sorted((i for i in range(len(ND)) if i not in b['net']), key=lambda i: math.hypot(ND[i][0] - f[0], ND[i][1] - f[1]))[:14]
            k = 0
            for i in near:
                if k < 4 and math.hypot(ND[i][0] - f[0], ND[i][1] - f[1]) < 34 and edge(b['net'][0], i, .1, 1.):
                    k += 1
            print(b['m'], 'joined to the street by', k, 'ways')


def grow_yards():
    """a yard with a house in it: one walks round the edge of what is left"""
    for k, m in ((8, 'guild'), (7, 'research'), (6, 'lookout')):
        s = SQ[k]
        c0 = np.array(s['p'])
        n = 26
        ids = []
        for i in range(n):
            p = c0 + (s['r'] - 3.2) * np.array([math.cos(TAU * i / n), math.sin(TAU * i / n)])
            ids.append(node(*p) if clear(*p, .5) else None)
        for i in range(n):
            a, b = ids[i], ids[(i + 1) % n]
            a is not None and b is not None and edge(a, b, .1, 1.2)
        for i in ids:
            if i is None:
                continue
            for j in sorted((j for j in range(len(ND)) if j not in ids), key=lambda j: math.hypot(ND[j][0] - ND[i][0], ND[j][1] - ND[i][1]))[:2]:
                if math.hypot(ND[j][0] - ND[i][0], ND[j][1] - ND[i][1]) < 13:
                    edge(i, j, .1, 1.)


def grow_floors():
    """what people walk on inside: the floor, and the steps up to it"""
    for b in NEWB:
        if b['m'] not in ROOMS:
            continue
        J_, I_ = np.nonzero(np.hypot(gx - b['x'], gy - b['y']) < 30)
        c, s = math.cos(math.radians(b['yaw'])), math.sin(math.radians(b['yaw']))
        u, v = (gx[J_, I_] - b['x']) * c + (gy[J_, I_] - b['y']) * s, -(gx[J_, I_] - b['x']) * s + (gy[J_, I_] - b['y']) * c
        t = np.clip((b['d'] / 2 + .2 - np.abs(v)) / .9, 0, 1) * np.clip((b['w'] / 2 + .2 - np.abs(u)) / .9, 0, 1)
        WALKZ[J_, I_] = WALKZ[J_, I_] * (1 - t) + (b['z'] + .30) * t


def grow_spots():
    from collections import Counter
    n0 = len(SPOT)
    for b in NEWB:
        c = CAT[b['m']]
        near = [(idx[i], ND[idx[i]]) for i in b.get('net', []) if i in idx]
        segs = [(near_, None) for near_ in near]
        gs = {}

        def lay(k, p, look, lz, h=0., g=-1, link=False, role='', name='', stay=0):
            x, y = loc(b, p[0], p[1])
            f = math.radians(b['yaw'] + look)
            n = -1
            if link and near:
                d = [math.hypot(q[0] - x, q[1] - y) for _, q in near]
                i = int(np.argmin(d))
                n = near[i][0] if d[i] < 6.5 else -1
            SPOT.append(dict(k=k, x=round(x, 2), y=round(y, 2), z=round(b['z'] + lz, 3), yaw=round(math.degrees(math.atan2(-math.cos(f), math.sin(f))) % 360, 1), g=g, h=round(h, 2), n=n, q=b['q'], r=role, s=name))
            if stay and n < 0:
                SPOT[-1]['st'] = 1
        for e in c.get('posts', []):
            g = -1
            if e['g']:
                if e['g'] not in gs:
                    gs[e['g']] = group()
                g = gs[e['g']]
            lay(e['k'], e['p'], e['a'], e['p'][2], .66 if e['k'] == 'stool' else 0., g, e['l'], e['r'], e['s'], 1 if e['k'] != 'buy' else 0)
        busy = [e['p'] for e in c.get('posts', []) if e['k'] in ('stool', 'sit')]
        for x, y, z_, a, h, st in c.get('seats', []):
            if any(math.hypot(x - q[0], y - q[1]) < .3 and abs(z_ - q[2]) < .5 for q in busy):
                continue
            inroom = b['m'] in ROOMS and z_ < 1
            lay('stool' if st else 'sit', (x, y), a, z_, h, -1, inroom and float(RG.random()) < .7, '', '', 1 if RG.random() < (.42 if z_ > 1 else .3) else 0)
    print('places in the new houses', len(SPOT) - n0, dict(Counter(q['k'] for q in SPOT[n0:])), 'reached on foot', sum(q['n'] >= 0 for q in SPOT[n0:]), 'staying', sum(q.get('st', 0) for q in SPOT[n0:]))


def grow_marks():
    out = []
    for b in NEWB:
        for m in CAT[b['m']].get('marks', []):
            x, y = loc(b, m['p'][0], m['p'][1])
            f = math.radians(b['yaw'] + m['a'])
            out.append(dict(n=m['n'], x=round(x, 2), y=round(y, 2), z=round(b['z'] + m['p'][2], 3), yaw=round(math.degrees(math.atan2(-math.cos(f), math.sin(f))) % 360, 1)))
    return out
