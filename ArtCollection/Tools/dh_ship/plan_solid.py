# Everything one bumps into, as plain boxes: floors, walls with their openings, passages, stairs, shafts, furniture; and the station. Run by plan.py.
# The game takes the collision of ship and station from these, and draws them in grey wherever there is no mesh yet.
# A box: [x, y, z, length, width, height, pitch, yaw, kind], its middle, metres and degrees; pitch lifts the end that is ahead.
KIND = ['floor', 'wall', 'ceiling', 'stair', 'glass', 'shaft', 'thing', 'soft', 'machine', 'mark', 'rail']     # glass stops people and shots, not eyes; a rail stops people only
T = 0.25


class Boxes(list):
    """The boxes of one body, and which room, passage, stair house or vent each of them belongs to."""
    of = 'Station'

    def __init__(self):
        super().__init__()
        self.who = []

    def append(self, b):
        super().append(b)
        self.who.append(Boxes.of)

    def runs(self):
        out = []
        for w in self.who:
            if out and out[-1][0] == w:
                out[-1][1] += 1
            else:
                out.append([w, 1])
        return out


class Solid(dict):
    def __missing__(self, k):
        self[k] = Boxes()
        return self[k]

    def setdefault(self, k, _=None):
        return self[k]


solid = Solid()


def box(g, x0, y0, z0, x1, y1, z1, kind):
    if x1 - x0 < 0.02 or y1 - y0 < 0.02 or z1 - z0 < 0.02:
        return
    solid.setdefault(g, []).append([round(v, 3) for v in ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)] + [0, 0, KIND.index(kind)])


def cut(x0, y0, x1, y1, holes):
    """A rectangle without its holes, as few rectangles."""
    hs = [(max(a, x0), max(b, y0), min(c, x1), min(d, y1)) for a, b, c, d in holes]
    hs = [h for h in hs if h[2] - h[0] > .01 and h[3] - h[1] > .01]
    xs = sorted({x0, x1, *(v for h in hs for v in (h[0], h[2]))})
    ys = sorted({y0, y1, *(v for h in hs for v in (h[1], h[3]))})
    rows, out = {}, []
    for a, b in zip(ys, ys[1:]):
        run = None
        for c, d in zip(xs, xs[1:]):
            full = not any(h[0] < (c + d) / 2 < h[2] and h[1] < (a + b) / 2 < h[3] for h in hs)
            if full:
                run = (run[0], d) if run else (c, d)
            if run and (not full or d == x1):
                k = run
                if k in rows and rows[k][1] == a:
                    rows[k][1] = b
                else:
                    if k in rows:
                        out.append((k[0], rows[k][0], k[1], rows[k][1]))
                    rows[k] = [a, b]
                run = None
    return out + [(k[0], v[0], k[1], v[1]) for k, v in rows.items()]


def wall(g, along, at, out, u0, u1, z0, z1, holes, kind='wall'):
    """A wall along x or y whose inner face is at `at`; out: +1 or -1, the side it is thick to. holes: (u0, z0, u1, z1)."""
    a, b = sorted((at, at + out * T))
    for c, d, e, f in cut(u0, z0, u1, z1, holes):
        if along == 'x':
            box(g, c, a, d, e, b, f, kind)
        else:
            box(g, a, c, d, b, e, f, kind)


def ladder_rail(g, l, z):
    """round the hole of a ladder, as inside.py draws it: open on the side where one steps off, ahead, or behind at the heights in l['back']"""
    a = math.radians(l['yaw'] + (180 if any(abs(z - q) < .05 for q in l['back']) else 0))
    c, s = round(math.cos(a)), round(math.sin(a))
    for u0, v0, u1, v1 in ((-.62, -.62, -.62, .62), (-.62, .62, .62, .62), (-.62, -.62, .62, -.62)):
        X, Y = [l['at'][0] + c * u - s * v for u, v in ((u0, v0), (u1, v1))], [l['at'][1] + s * u + c * v for u, v in ((u0, v0), (u1, v1))]
        box(g, min(X) - .03, min(Y) - .03, z, max(X) + .03, max(Y) + .03, z + 1.0, 'rail')


def group(z):
    return 'Deck%d' % (DECKS.index(z) + 1)


def passage(g, d):
    (x, y, z), (u, v, _) = d['from'], d['to']
    w = d['w'] / 2
    if d['along'] == 'x':
        a, b = sorted((x, u))
        if b - a < .5:
            return
        box(g, a, y - w, z - .3, b, y + w, z, 'floor')
        box(g, a, y - w - T, z + d['h'], b, y + w + T, z + d['h'] + T, 'ceiling')
        for s in (-1, 1):
            wall(g, 'x', y + s * w, s, a, b, z - .3, z + d['h'], [])
    else:
        a, b = sorted((y, v))
        if b - a < .5:
            return
        box(g, x - w, a, z - .3, x + w, b, z, 'floor')
        box(g, x - w - T, a, z + d['h'], x + w + T, b, z + d['h'] + T, 'ceiling')
        for s in (-1, 1):
            wall(g, 'y', x + s * w, s, a, b, z - .3, z + d['h'], [])


def edges(r):
    """The walls of a room: (along, at, side it is thick to, from, to, convex at both ends), and the ones cut across a corner."""
    l, out, askew = r['outline'], [], []
    n = len(l)
    for i, (a, b) in enumerate(zip(l, l[1:] + l[:1])):
        d = (b[0] - a[0], b[1] - a[1])
        if d[0] and d[1]:
            askew.append((a, b))
            continue
        p, q = l[i - 1], l[(i + 2) % n]
        turn = lambda u, v, w: (v[0] - u[0]) * (w[1] - v[1]) - (v[1] - u[1]) * (w[0] - v[0]) > 0
        al = 'x' if d[0] else 'y'
        o = (1 if d[1] > 0 else -1) if al == 'y' else (-1 if d[0] > 0 else 1)
        e = [turn(p, a, b), turn(a, b, q)]
        lo, hi = (a, b) if (b[0] if al == 'x' else b[1]) > (a[0] if al == 'x' else a[1]) else (b, a)
        if lo is b:
            e.reverse()
        out.append(dict(al=al, at=a[1] if al == 'x' else a[0], out=o, u0=lo[0] if al == 'x' else lo[1], u1=hi[0] if al == 'x' else hi[1], cv=e, holes=[]))
    return out, askew


for r in R:
    Boxes.of = r['id']
    b, z, g = r['box'], r['z'], group(r['z'])
    top = z + r['h']
    down, up = [list(q) for q in cutaway.get(r['id'], ())] + [list(q) for q in r.get('wells', ())], [list(q) for q in cutaway.get(r['id'], ())] + [u[:4] for u in r.get('up', ())]
    up += [w['box'] for w in wells if w['low'] == r['id']]
    for s in stairs:
        B = s['box']
        if s['floors'][0] < z - .1 and s['top'] > z:
            down.append(tuple(B))
        if s['top'] > top - .5 and s['floors'][0] < top:
            up.append(tuple(B))
    for l in ladders:
        h = (l['at'][0] - .55, l['at'][1] - .55, l['at'][0] + .55, l['at'][1] + .55)
        if l['b'] == r['id'] and l['a'] != l['b']:
            down.append(h)
            ladder_rail(g, l, l['z'][1])
        if l['a'] == r['id'] and l['a'] != l['b']:
            up.append(h)
    for l in lifts:
        h = (l['at'][0] - l['l'] / 2, l['at'][1] - l['w'] / 2, l['at'][0] + l['l'] / 2, l['at'][1] + l['w'] / 2)
        if r['id'] in l['rooms'][1:]:
            down.append(h)
        if r['id'] in l['rooms'][:-1]:
            up.append(h)
    if r['id'] == 'hold':
        down.append((86 - .7, 18 - .7, 86 + .7, 18 + .7))
    panes = [w for w in r['windows'] if w['face'] == 'z-']
    for w in panes:
        x, y, _ = w['at']
        down.append((x - w['w'] / 2, y - w['h'] / 2, x + w['w'] / 2, y + w['h'] / 2))
        box(g, x - w['w'] / 2, y - w['h'] / 2, z - .3, x + w['w'] / 2, y + w['h'] / 2, z - .02, 'glass')
    for a, c, d, e in cut(b[0] - T, b[1] - T, b[2] + T, b[3] + T, down):
        box(g, a, c, z - .3, d, e, z, 'floor')
    if r['use'] == 'open':
        continue
    for a, c, d, e in cut(b[0] - T, b[1] - T, b[2] + T, b[3] + T, up):
        box(g, a, c, top, d, e, top + T, 'glass' if r.get('roof') == 'glass' else 'ceiling')
    E, askew = edges(r)

    def put(x, y, lo, hi, w_, ends=None):
        """An opening in the wall on which (x, y) lies."""
        for e in E:
            u, v = (x, y) if e['al'] == 'x' else (y, x)
            if abs(v - e['at']) < .06 and e['u0'] - .01 <= u <= e['u1'] + .01:
                e['holes'].append((u - w_ / 2, lo, u + w_ / 2, hi))
                return e, u
        return None, None
    tall = []
    for d in doors:
        for e, o in ((d['from'], d['a']), (d['to'], d['b'])):
            if o == r['id'] and not put(e[0], e[1], e[2], e[2] + d['h'], d['w'])[0] or (o == r['id'] and e[2] > top - 1):
                tall.append((e[0], e[1], e[2], e[2] + d['h'], d['w']))
    for s in stairs:
        for d in s['doors']:
            if d['room'] == r['id']:
                put(d['to'][0], d['to'][1], d['to'][2], d['to'][2] + d['h'], d['w'])
    for v in vents:
        for o in v['openings']:
            if o['room'] == r['id']:
                put(o['wall'][0], o['wall'][1], z + .2, z + 1.1, 1.0)
    for w in WAYS:
        if w['room'] == r['id'] and w['kind'] != 'ladder':
            put(w['at'][0], w['at'][1], z, z + w['h'], w['w'])
    for w in r['windows']:
        x, y, c = w['at']
        if w['face'] == 'z-':
            continue
        e, u = put(x, y, c - w['h'] / 2, c + w['h'] / 2, w['w'])
        if e:
            a, q = sorted((e['at'], e['at'] + e['out'] * .12))
            k = (u - w['w'] / 2, u + w['w'] / 2)
            if e['al'] == 'y':
                box(g, a, k[0], c - w['h'] / 2, q, k[1], c + w['h'] / 2, 'glass')
            else:
                box(g, k[0], a, c - w['h'] / 2, k[1], q, c + w['h'] / 2, 'glass')
    # a stair house that pokes through a wall takes the wall away where it stands
    for s in stairs:
        B = s['box']
        if s['floors'][0] - .1 < top and s['top'] > z:
            for e in E:
                lo, hi, u0, u1 = (B[1], B[3], B[0], B[2]) if e['al'] == 'x' else (B[0], B[2], B[1], B[3])
                if lo < e['at'] < hi:
                    e['holes'].append((u0, z, u1, min(top, s['top'] + T)))      # over its roof the wall goes on
    for e in E:
        m = [T if (c and e['al'] == 'y') else 0 for c in e['cv']]
        wall(g, e['al'], e['at'], e['out'], e['u0'] - m[0], e['u1'] + m[1], z, top, e['holes'])
    for a, c in askew:
        n = math.dist(a, c)
        dx, dy = (c[0] - a[0]) / n, (c[1] - a[1]) / n
        solid[g].append([round((a[0] + c[0]) / 2 + dy * T / 2, 3), round((a[1] + c[1]) / 2 - dx * T / 2, 3), round((z + top) / 2, 3), round(n + .2, 3), T, round(top - z, 3), 0, round(math.degrees(math.atan2(dy, dx)), 2), KIND.index('wall')])
    # where it goes higher: four walls more, and a ceiling
    for x0, y0, x1, y1, t in r.get('up', ()):
        box(g, x0 - T, y0 - T, t, x1 + T, y1 + T, t + T, 'ceiling')
        for al, at, o, u0, u1 in (('y', x0, -1, y0 - T, y1 + T), ('y', x1, 1, y0 - T, y1 + T), ('x', y0, -1, x0, x1), ('x', y1, 1, x0, x1)):
            hs = [((y if al == 'y' else x) - w_ / 2, lo, (y if al == 'y' else x) + w_ / 2, hi) for x, y, lo, hi, w_ in tall if abs((x if al == 'y' else y) - at) < .06]
            for s in stairs:                                                 # a stair house that stands against this wall brings a wall of its own
                B = s['box']
                if min(abs(B[k] - at) for k in ((0, 2) if al == 'y' else (1, 3))) < .06 and s['floors'][0] < t and s['top'] > top:
                    a_, b_ = (B[1], B[3]) if al == 'y' else (B[0], B[2])
                    if a_ < u1 and b_ > u0:
                        hs.append((a_, max(top, s['floors'][0]), b_, min(t, s['top'])))
            wall(g, al, at, o, u0, u1, top, t, hs)
    # the shaft of a well between the ceiling below and the floor here, and its railing
    for q in r.get('wells', ()):
        low = next(w['low'] for w in wells if w['box'] == q)
        t = rooms[low]['z'] + rooms[low]['h']
        wall(g, 'y', q[0], -1, q[1], q[3], t, z, [])
        wall(g, 'y', q[2], 1, q[1], q[3], t, z, [])
        wall(g, 'x', q[1], -1, q[0], q[2], t, z, [])
        wall(g, 'x', q[3], 1, q[0], q[2], t, z, [])
        gaps = {k: [] for k in ('x0', 'x1', 'y0', 'y1')}
        for f in flights:
            if f['room'] == low and abs(f['to'][2] - z) < .05:
                x, y, _ = f['to']
                for k, at, u in (('x0', q[0], y), ('x1', q[2], y), ('y0', q[1], x), ('y1', q[3], x)):
                    if abs((x if k[0] == 'x' else y) - at) < .06:
                        gaps[k].append((u - f['w'] / 2, z - 1, u + f['w'] / 2, z + 3))
        rl = []
        for k, al, at, u0, u1 in (('x0', 'y', q[0], q[1], q[3]), ('x1', 'y', q[2], q[1], q[3]), ('y0', 'x', q[1], q[0], q[2]), ('y1', 'x', q[3], q[0], q[2])):
            for c, _, d, _ in cut(u0, z, u1, z + 1, gaps[k]):
                rl.append([c, at, d, at] if al == 'x' else [at, c, at, d])
        r['well_rails'] = [r2(k) for k in rl]
        for x0, y0, x1, y1 in rl:
            box(g, x0 - .03, y0 - .03, z, x1 + .03, y1 + .03, z + 1.05, 'rail')
    for k in r.get('levels', ()):
        hs = [(l['at'][0] - .55, l['at'][1] - .55, l['at'][0] + .55, l['at'][1] + .55) for l in ladders if (l['b'] == r['id'] and abs(l['z'][1] - k['z']) < .05) or (r['id'] in (l['a'], l['b']) and l['z'][0] < k['z'] - .1 and k['z'] < l['z'][1] - .1)]
        done = []
        for q in k['boxes']:
            for a, c, d, e in cut(*q, hs + done):
                box(g, a, c, k['z'] - .25, d, e, k['z'], 'floor')
            done.append(tuple(q))
        for l in ladders:
            if (l['at'][0] - .55, l['at'][1] - .55, l['at'][0] + .55, l['at'][1] + .55) in hs:
                ladder_rail(g, l, k['z'])
        for x0, y0, x1, y1 in k['rails']:
            box(g, x0 - .03, y0 - .03, k['z'], x1 + .03, y1 + .03, k['z'] + 1.05, 'rail')
for f in flights:
    Boxes.of = f['room']
    g = group(rooms[f['room']]['z'])
    p, e = f['from'], f['to']
    al = p[1] == e[1]
    run, rise = math.dist(p[:2], e[:2]), e[2] - p[2]
    tilt, ln = math.degrees(math.atan2(rise, run)), math.hypot(run, rise)
    yaw = math.degrees(math.atan2(e[1] - p[1], e[0] - p[0]))
    n = .12 / math.cos(math.radians(tilt))
    m = [(p[c] + e[c]) / 2 for c in range(3)]
    solid[g].append([round(m[0], 3), round(m[1], 3), round(m[2] - n, 3), round(ln + .1, 3), f['w'], .24, round(tilt, 2), round(yaw, 2), KIND.index('stair')])
    for s_ in (-1, 1):
        o = s_ * (f['w'] / 2 + .03)
        solid[g].append([round(m[0] - (0 if al else o), 3), round(m[1] + (o if al else 0), 3), round(m[2] + .5, 3), round(ln, 3), .06, 1.0, round(tilt, 2), round(yaw, 2), KIND.index('rail')])
for d in doors:
    Boxes.of = 'pass.' + d['id']
    passage(group(rooms[d['a']]['z']), d)

# ---- stairs
for s in stairs:
    Boxes.of = 'stair.' + s['id']
    g = 'Stairs'
    x0, y0, x1, y1 = s['box']
    e, f = (x1, x0) if s['flip'] else (x0, x1)      # the end with the doors, and the other
    o = -1 if s['flip'] else 1                      # from the doors inwards
    z0, z1, m, land = s['floors'][0], s['top'], (y0 + y1) / 2, 1.75
    holes = {'x': [], 'y-': [], 'y+': []}
    for d in s['doors']:
        passage(g, d)
        x, y, z = d['from']
        if d['along'] == 'x':
            holes['x'].append((y - d['w'] / 2, z, y + d['w'] / 2, z + d['h']))
        else:
            holes['y-' if y < m else 'y+'].append((x - d['w'] / 2, z, x + d['w'] / 2, z + d['h']))
    wall(g, 'y', e + o * T, -o, y0, y1, z0 - .3, z1, holes['x'])
    wall(g, 'y', f - o * T, o, y0, y1, z0 - .3, z1, [])
    wall(g, 'x', y0 + T, -1, x0, x1, z0 - .3, z1, holes['y-'])
    wall(g, 'x', y1 - T, 1, x0, x1, z0 - .3, z1, holes['y+'])
    box(g, x0, y0, z1, x1, y1, z1 + T, 'ceiling')
    ends = lambda p, w: sorted((p, p + w))
    a, b = ends(e, o * land)
    c, d = ends(f, -o * land)
    box(g, x0, y0, z0 - .3, x1, y1, z0, 'floor')
    for i, (lo, hi) in enumerate(s['flights']):
        out_ = i % 2 == 0
        if out_ and i:
            box(g, a, y0, lo - .25, b, y1, lo, 'stair')
        if out_:
            box(g, c, y0, hi - .25, d, y1, hi, 'stair')
        run = x1 - x0 - 2 * land
        tilt = math.degrees(math.atan2(hi - lo, run))
        ln = math.hypot(run, hi - lo)
        ya, yb = (y0 + T, m - .06) if out_ else (m + .06, y1 - T)
        up_ = o if out_ else -o                     # the way it climbs along x
        n = .12 / math.cos(math.radians(tilt))
        solid[g].append([round((x0 + x1) / 2, 3), round((ya + yb) / 2, 3), round((lo + hi) / 2 - n, 3), round(ln + .1, 3), round(yb - ya, 3), .24, round(tilt * up_, 2), 0, KIND.index('stair')])
        # its hand rail towards the other flight, as it is drawn
        solid[g].append([round((x0 + x1) / 2, 3), round(m + (-.09 if out_ else .09), 3), round((lo + hi) / 2 + .5, 3), round(ln, 3), .06, 1.0, round(tilt * up_, 2), 0, KIND.index('rail')])
    box(g, a, y0, s['floors'][-1] - .25, b, y1, s['floors'][-1], 'stair')
    if len(s['flights']) % 2 == 0:                  # and the last landing is railed towards the shaft
        q_ = e + o * land
        box(g, q_ - .03, y0 + T, s['floors'][-1], q_ + .03, m - .06, s['floors'][-1] + 1.05, 'rail')
    # the wall between the two flights is a rail only, up to the knee, so that one can see and shoot across
    q_ = sorted((a, b, c, d))[1:3]                  # between the landings, whichever end the doors are at
    box(g, q_[0], m - .04, z0, q_[1], m + .04, z0 + .6, 'stair')

# ---- between two decks: whoever climbs a ladder or rides a lift past the ceiling below must not step into the hollow over it
for l in ladders:
    if l['a'] != l['b']:
        Boxes.of = 'ladder.' + l['id']
        a_ = rooms[l['a']]
        t = max([a_['z'] + a_['h']] + [u[4] for u in a_.get('up', ()) if u[0] < l['at'][0] < u[2] and u[1] < l['at'][1] < u[3]])
        if l['z'][1] - t > .3:
            (x, y), q = l['at'], .55
            for al, at, o, u in (('y', x - q, -1, y), ('y', x + q, 1, y), ('x', y - q, -1, x), ('x', y + q, 1, x)):
                wall('Stairs', al, at, o, u - q - T, u + q + T, t, l['z'][1] - .02, [])
for l in lifts:
    Boxes.of = 'lift.' + l['id']
    (x, y), a, b = l['at'], l['l'] / 2, l['w'] / 2
    for lo, hi in zip(l['rooms'], l['rooms'][1:]):
        t, z = rooms[lo]['z'] + rooms[lo]['h'], rooms[hi]['z']
        if z - t > .3:
            for al, at, o, u, q in (('y', x - a, -1, y, b), ('y', x + a, 1, y, b), ('x', y - b, -1, x, a), ('x', y + b, 1, x, a)):
                wall('Stairs', al, at, o, u - q - T, u + q + T, t, z - .02, [])
# the mouth of the ship: the deck goes on under the great door to the hinge of the ramp, between the linings of the hull
Boxes.of = 'hold'
box('Deck1', 108 + T, -6.75, D1 - .3, 112.3, 6.75, D1, 'floor')
for s in (-1, 1):
    wall('Deck1', 'x', s * 6.6, s, 108 + T, 112.3, D1, D1 + 7.6, [])
box('Deck1', 108 + T, -6.85, D1 + 7.6, 109.7, 6.85, D1 + 7.85, 'ceiling')

# ---- shafts
for v in vents:
    Boxes.of = 'vent.' + v['id'].replace('.', '_')
    g = 'Vents'
    P = v['points']
    for k, (i, j) in enumerate(v['lines']):
        p, q = P[i], P[j]
        x0, x1 = sorted((p[0], q[0]))
        y0, y1 = sorted((p[1], q[1]))
        lo, hi = p[2] - .45, p[2] + .45
        box(g, x0 - .55, y0 - .55, lo - .05, x1 + .55, y1 + .55, lo, 'shaft')
        box(g, x0 - .55, y0 - .55, hi, x1 + .55, y1 + .55, hi + .05, 'shaft')
        ax = 'x' if x1 - x0 > y1 - y0 else 'y'
        others = [n for l in range(len(v['lines'])) if l != k for n in v['lines'][l]]
        for s in (-1, 1):
            hs = []
            for o in v['openings']:
                c = P[o['point']]
                if o['point'] in (i, j) and (o['out'][1] if ax == 'x' else o['out'][0]) == s:
                    u = c[0] if ax == 'x' else c[1]
                    hs.append((u - .45, lo, u + .45, hi))
                    # the collar from the shaft through the wall into the room
                    w = o['wall']
                    if ax == 'x':
                        t0, t1 = sorted((c[1] + s * .5, w[1]))
                        for m_ in (-1, 1):
                            wall(g, 'y', u + m_ * .45, m_, t0, t1, lo, hi, [], 'shaft')
                        box(g, u - .45, t0, lo - .05, u + .45, t1, lo, 'shaft')
                        box(g, u - .45, t0, hi, u + .45, t1, hi + .05, 'shaft')
            for n in (i, j):
                if n in others:                      # a bend: open to the next piece
                    nxt = [q2 for l in v['lines'] if n in l and l != v['lines'][k] for q2 in l if q2 != n]
                    for q2 in nxt:
                        dv = (P[q2][1] - P[n][1]) if ax == 'x' else (P[q2][0] - P[n][0])
                        if dv * s > .1:
                            u = P[n][0] if ax == 'x' else P[n][1]
                            hs.append((u - .5, lo, u + .5, hi))
            if ax == 'x':
                wall(g, 'x', p[1] + s * .5, s, x0 - .5, x1 + .5, lo, hi, hs, 'shaft')
            else:
                wall(g, 'y', p[0] + s * .5, s, y0 - .5, y1 + .5, lo, hi, hs, 'shaft')

# ---- what stands about
SOFT = {'crate', 'crate_big', 'crates', 'sandbags', 'sofa', 'bed', 'bunk', 'bench', 'chair', 'table', 'desk', 'palm', 'curtain', 'clothes_line', 'locker', 'shelf', 'container'}
MACHINE = {'tank_cradle', 'speeder_cradle', 'truck', 'engine_block', 'pump_block', 'boiler', 'crane', 'console', 'radio_mast', 'barrel', 'old_machine', 'machine_model', 'fuel_tank'}
THIN = {'curtain', 'clothes_line', 'mat', 'chair'}     # one walks through these


# the shape each piece is drawn in, as a few boxes: written by solids.py (run it after pieces were added or moved in the list; without an entry it is one box)
SHAPES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'solids.json')
SHAPES = json.load(open(SHAPES, encoding='utf-8')) if os.path.exists(SHAPES) else {}
shaped = [0, 0]


def thing(g, k, x, y, z, yaw, l, w, h, key=None):
    kind = 'machine' if k in MACHINE else 'soft' if k in SOFT else 'thing'
    q = SHAPES.get(key)
    shaped[0 if q else 1] += 1
    if q and k not in THIN:
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for a, b, m, e, f, t in q:
            solid[g].append([round(x + c * a - s_ * b, 3), round(y + s_ * a + c * b, 3), round(z + m, 3), e, f, t, 0, yaw, KIND.index(kind)])
        return
    solid.setdefault(g, []).append([round(x, 3), round(y, 3), round(z + h / 2, 3), l, w, h, 0, yaw, KIND.index(kind)] + ([1] if k in THIN else []))


for i_, (k, r, x, y, z, yaw, l, w, h) in enumerate(props):
    Boxes.of = r
    thing(group(rooms[r]['z']), k, x, y, z, yaw, l, w, h, '%s|%s|%s|%s|%d' % (k, l, w, h, i_))
print('furniture: %d pieces in the shape they are drawn in, %d as one box' % tuple(shaped))

for r, x, y, yaw, l, w, h in POSTS:
    Boxes.of = r
    solid[group(rooms[r]['z'])].append([x, y, round(rooms[r]['z'] + h / 2, 3), l, w, h, 0, yaw, KIND.index('wall')])

# ---- the station. A plate of concrete, level, for the desert there falls and rises by nearly three metres; sloping edges
g = Boxes.of = 'Station'
E_ = 17.0
box(g, -hx - 4, -hy - 4, -4, hx + 4, hy + 4, 0, 'floor')
for x, y, l, yaw in ((0, -hy - 4, 2 * hx + 8, -90), (0, hy + 4, 2 * hx + 8, 90), (-hx - 4, 0, 2 * hy + 8, 180), (hx + 4, 0, 2 * hy + 8, 0)):
    a = math.radians(yaw)
    fall = 4.2
    t = math.degrees(math.atan2(fall, E_))
    solid[g].append([round(x + math.cos(a) * E_ / 2 - .5 * math.sin(math.radians(t)) * math.cos(a), 3), round(y + math.sin(a) * E_ / 2 - .5 * math.sin(math.radians(t)) * math.sin(a), 3), round(-fall / 2 - .5 * math.cos(math.radians(t)), 3), round(math.hypot(E_, fall), 3), l, 1.0, round(-t, 2), yaw, 0])
for along, at, half in (('x', -hy, hx), ('x', hy, hx), ('y', -hx, hy), ('y', hx, hy)):
    hs = []
    for q in S['gates']:
        u, v_ = (q['at'][0], q['at'][1]) if along == 'x' else (q['at'][1], q['at'][0])
        if abs(v_ - at) < .1:
            hs.append((u - q['w'] / 2, 0, u + q['w'] / 2, q.get('h', 20)))
    for a, c, d, e in cut(-half - .4, 0, half + .4, S['wall'], hs):
        box(g, *((a, at - .4, c, d, at + .4, e) if along == 'x' else (at - .4, a, c, at + .4, d, e)), 'wall')
for q in S['gates']:
    if q['kind'] == 'pipe':
        y, a, b = q['at'][1], q['to'][0], q['out'][0]
        w, h = q['w'] / 2, q['h']
        box(g, a, y - w - .2, 0, b, y - w, h, 'shaft')
        box(g, a, y + w, 0, b, y + w + .2, h, 'shaft')
        box(g, a, y - w - .2, h, b, y + w + .2, h + .2, 'shaft')
        box(g, hx, y - w - .2, -4, b, y + w + .2, 0, 'shaft')
        # the way up to its mouth from the sand
        solid[g].append([round(b + 7, 3), y, -1.95, 14.45, q['w'] + 1.2, .5, -14.0, 0, KIND.index('floor')])
for b in S['buildings']:
    x0, y0, x1, y1 = b['box']
    hs = [[], [], [], []]
    for d in S['doors']:
        if d['building'] == b['id']:
            x, y = d['at']
            i = 0 if abs(x - x0) < .01 and d['along'] == 'x' else 1 if d['along'] == 'x' else 2 if abs(y - y0) < .01 else 3
            u = y if i < 2 else x
            hs[i].append((u - d['w'] / 2, 0, u + d['w'] / 2, d['h']))
    for q in S['gates']:
        if q['kind'] == 'pipe' and abs(q['to'][0] - x1) < 3 and y0 < q['at'][1] < y1:
            hs[1].append((q['at'][1] - q['w'] / 2, 0, q['at'][1] + q['w'] / 2, q['h']))
    wall(g, 'y', x0 + T, -1, y0, y1, 0, b['h'], hs[0])
    wall(g, 'y', x1 - T, 1, y0, y1, 0, b['h'], hs[1])
    wall(g, 'x', y0 + T, -1, x0, x1, 0, b['h'], hs[2])
    wall(g, 'x', y1 - T, 1, x0, x1, 0, b['h'], hs[3])
    box(g, x0 - .4, y0 - .4, b['h'], x1 + .4, y1 + .4, b['h'] + .4, 'ceiling')
nth = {}
for k, r, x, y, z, yaw, l, w, h in S['props']:
    n_ = nth[k, l, w, h] = nth.get((k, l, w, h), -1) + 1
    n_ %= dict(container=4, crates=3, crate=3, crate_big=3).get(k, 2 if k in ('shelf', 'bookcase', 'bunk', 'table') else 1)     # as in station.py
    if k == 'gantry':
        continue
    if k == 'watch_tower':
        box(g, x - 1.6, y - 1.6, 0, x + 1.6, y + 1.6, h - .3, 'wall')
        box(g, x - 2.5, y - 2.5, h - .3, x + 2.5, y + 2.5, h, 'floor')
        for a, c, d, e in ((-2.5, -2.5, 2.5, -2.3), (-2.5, 2.3, 2.5, 2.5), (-2.5, -2.3, -2.3, 2.3), (2.3, -2.3, 2.5, 2.3)):
            box(g, x + a, y + c, h, x + d, y + e, h + 1, 'wall')
        box(g, x - 2.7, y - 2.7, h + 2.7, x + 2.7, y + 2.7, h + 2.9, 'ceiling')
        continue
    thing(g, k, x, y, z, yaw, l, w, h, 'S|%s|%s|%s|%s|%d' % (k, l, w, h, n_))
# the gangways, taken away before she flies
Boxes.of = 'Gangways'
for w in WAYS:
    if w['kind'] in ('bridge', 'gantry'):
        a, b = in_station(*w['at'][:2]), in_station(*w['out'][:2])
        n = math.dist(a, b)
        a = tuple(p + (q - p) * w.get('lip', 0) / n for p, q in zip(a, b))
        n = math.dist(a, b)
        yaw = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
        t = math.degrees(math.atan2(D1, n))
        W2 = w['w'] / 2
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        solid.setdefault('Gangways', []).append([round(mx, 3), round(my, 3), round(D1 / 2 - .15, 3), round(math.hypot(n, D1), 3), w['w'], .3, round(t, 2), round(yaw, 2), KIND.index('stair')])
        for s in (-1, 1):
            r_ = math.radians(yaw)
            solid['Gangways'].append([round(mx - math.sin(r_) * s * W2, 3), round(my + math.cos(r_) * s * W2, 3), round(D1 / 2 + .55, 3), round(math.hypot(n, D1), 3), .08, 1.1, round(t, 2), round(yaw, 2), KIND.index('thing')])
