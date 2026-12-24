# What makes a room more than a box: corners cut off, bays, further floors inside, open stairs, parts that go up through several decks, wells one looks down.
# Run by plan.py right after its helpers; finish_form() is called when all rooms stand.
flights, wells, cutaway, corners, keys, route_defs = [], [], {}, {}, [], []
story, landmark, optional, checkpoints, hall_of = {}, {}, {}, [], {}


def goes_up(r, x0, y0, x1, y1, top):
    """This part of the room has no ceiling at its usual height but goes on up to `top` (height over the keel)."""
    rooms[r].setdefault('up', []).append([x0, y0, x1, y1, top])


def level(r, z, *boxes):
    """A further floor inside a room: a gallery, catwalks, a platform. Railings come by themselves where nothing else is."""
    for b in boxes:
        a = rooms[r]['box']
        if b[0] < a[0] - .01 or b[1] < a[1] - .01 or b[2] > a[2] + .01 or b[3] > a[3] + .01:
            bad('level %.1f of %s goes out of the room' % (z, r))
    rooms[r].setdefault('levels', []).append(dict(z=z, boxes=[list(map(float, b)) for b in boxes]))


def flight(r, p, q, w=1.8, id=None):
    """Open stairs in a room, straight along X or Y, from p up to q. q lies on the edge of the level it leads to."""
    p, q = list(map(float, p)), list(map(float, q))
    run, rise = math.dist(p[:2], q[:2]), q[2] - p[2]
    if abs(p[0] - q[0]) > .01 and abs(p[1] - q[1]) > .01:
        bad('stairs in %s run askew' % r)
    if rise <= 0 or rise / run > .82:
        bad('stairs in %s are too steep: %.1f m up on %.1f m' % (r, rise, run))
    flights.append({'id': id or 'steps.%s.%d' % (r, sum(f['room'] == r for f in flights) + 1), 'room': r, 'from': r2(p), 'to': r2(q), 'w': w})


def well(low, high, x0, y0, x1, y1):
    """An opening in the floor of `high` through which one looks down into `low`."""
    wells.append(dict(low=low, high=high, box=[x0, y0, x1, y1]))


def cut_out(r, *boxes):
    """Parts of the box that do not belong to the room: gives rooms of L or T, bays and niches."""
    cutaway.setdefault(r, []).extend(list(map(float, b)) for b in boxes)


def chamfer(r, d, which='all'):
    """Corners cut off at 45 degrees, d metres from each side. which: 'all' or some of ap, as, fp, fs (aft or fore, port or starboard) of the outer box."""
    corners[r] = (d, which)


def remember(r, what, x=None, y=None, l=0, w=0, h=0, z=0.0, yaw=0):
    """The one thing by which one knows the room again. With a place it stands there and is in the way."""
    landmark[r] = dict(what=what)
    if x is not None:
        landmark[r].update(at=r2((x, y, rooms[r]['z'] + z)), size=[l, w, h], yaw=yaw)
        prop('landmark:' + r, r, x, y, yaw, l, w, h, z)


def bolt(room_, id):
    """A door that is bolted from one side: whoever comes from `room_` opens it, and from then on it stays open."""
    return dict(id='ship.bolt.' + id, bolt=room_)


def trace(cells, xs, ys):
    """The loops round a set of cells of a grid of lines: lists of corners, the outer one first, x ahead and y to starboard, turning with the clock as seen on the plan."""
    edge = {}
    for i, j in cells:
        for (dx, dy), (a, b) in zip(((0, -1), (1, 0), (0, 1), (-1, 0)), (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0)))):
            if (i + dx, j + dy) not in cells:
                edge.setdefault((i + a[0], j + a[1]), []).append((i + b[0], j + b[1]))
    loops = []
    while edge:
        s = min(edge)
        loop, c, last = [s], edge[s].pop(), None
        if not edge[s]:
            del edge[s]
        p = s
        while c != s:
            loop.append(c)
            n = edge[c]
            k = 0
            if len(n) > 1:                       # two loops touch in this corner: keep to the right
                d = (c[0] - p[0], c[1] - p[1])
                k = max(range(len(n)), key=lambda i: d[0] * (n[i][1] - c[1]) - d[1] * (n[i][0] - c[0]))
            p, c = c, n.pop(k)
            if not n:
                del edge[p]
        out = []
        for i, q in enumerate(loop):
            a, b = loop[i - 1], loop[(i + 1) % len(loop)]
            if (q[0] - a[0]) * (b[1] - q[1]) != (q[1] - a[1]) * (b[0] - q[0]):
                out.append([xs[q[0]], ys[q[1]]])
        loops.append(out)
    area = lambda l: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(l, l[1:] + l[:1])))
    return sorted(loops, key=area, reverse=True)


def around(boxes, less=()):
    """The loops round some boxes without others."""
    xs = sorted({v for b in list(boxes) + list(less) for v in (b[0], b[2])})
    ys = sorted({v for b in list(boxes) + list(less) for v in (b[1], b[3])})
    mid = lambda v, i: (v[i] + v[i + 1]) / 2
    hit = lambda b, x, y: b[0] < x < b[2] and b[1] < y < b[3]
    cells = {(i, j) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
             if any(hit(b, mid(xs, i), mid(ys, j)) for b in boxes) and not any(hit(b, mid(xs, i), mid(ys, j)) for b in less)}
    return trace(cells, xs, ys)


def in_loop(l, x, y):
    c = False
    for (a, b), (d, e) in zip(l, l[1:] + l[:1]):
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a:
            c = not c
    return c


def off(l, x, y):
    """How far a point is from the line of a loop."""
    best = 1e9
    for (a, b), (d, e) in zip(l, l[1:] + l[:1]):
        n = (d - a) ** 2 + (e - b) ** 2
        t = max(0, min(1, ((x - a) * (d - a) + (y - b) * (e - b)) / n))
        best = min(best, math.hypot(x - a - t * (d - a), y - b - t * (e - b)))
    return best


def within(r, x, y, slack=0.0):
    """Whether a point is on the floor of a room, by its true form."""
    l = rooms[r]['outline']
    return (in_loop(l, x, y) and (slack <= 0 or off(l, x, y) >= slack)) or (slack < 0 and off(l, x, y) <= -slack)


def finish_form():
    for r in rooms.values():
        b = r['box']
        l = around([b], cutaway.get(r['id'], ()))
        if len(l) != 1:
            bad('%s is not of one piece' % r['id'])
        o = l[0]

        def cut_corners(o):
            if r['id'] not in corners:
                return o
            d, which = corners[r['id']]
            out = []
            for i, q in enumerate(o):
                a, c = o[i - 1], o[(i + 1) % len(o)]
                if off(l[0], *q) > .01 or not any(math.dist(q, e) < .01 for e in l[0]):
                    out.append(q)               # a corner of a gallery that is none of the room
                    continue
                name = ('a' if q[0] == b[0] else 'f' if q[0] == b[2] else '-') + ('p' if q[1] == b[1] else 's' if q[1] == b[3] else '-')
                if (which == 'all' and '-' not in name) or name in str(which).split():
                    for e in (a, c):
                        n = math.dist(q, e)
                        out.append([round(q[0] + (e[0] - q[0]) * d / n, 3), round(q[1] + (e[1] - q[1]) * d / n, 3)])
                else:
                    out.append(q)
            return out
        o = r['outline'] = cut_corners(o)
        for k in r.get('levels', ()):
            loops = around(k['boxes'])
            k['outline'] = cut_corners(loops[0])
            k['holes'] = loops[1:]
            rails = []
            for q in loops:
                for (a, c), (d, e) in zip(q, q[1:] + q[:1]):
                    al = 'x' if c == e else 'y'
                    lo, hi, at = (min(a, d), max(a, d), c) if al == 'x' else (min(c, e), max(c, e), a)
                    # none along a wall
                    if off(o, (a + d) / 2, (c + e) / 2) < .05:
                        continue
                    gaps = [(lo, lo), (hi, hi)]
                    for f in flights:
                        if f['room'] != r['id']:
                            continue
                        for x, y, z in (f['from'], f['to']):
                            v, u = (y, x) if al == 'x' else (x, y)
                            fl = 'x' if f['from'][1] == f['to'][1] else 'y'
                            if abs(z - k['z']) < .05 and abs(v - at) < .06 and fl != al and lo - .1 < u < hi + .1:
                                gaps.append((u - f['w'] / 2, u + f['w'] / 2))
                    for s in stairs:
                        B = s['box']
                        # the wall of a stair house is rail enough
                        if s['floors'][0] <= k['z'] < s['top'] and (abs(at - (B[1] if al == 'x' else B[0])) < .5 or abs(at - (B[3] if al == 'x' else B[2])) < .5):
                            gaps.append((max(lo, B[0] if al == 'x' else B[1]), min(hi, B[2] if al == 'x' else B[3])))
                    for h in doors:                 # none across a door either
                        for x, y, z in (h['from'], h['to']):
                            v, u = (y, x) if al == 'x' else (x, y)
                            if h['along'] != al and abs(z - k['z']) < .05 and abs(v - at) < .06 and lo < u < hi:
                                gaps.append((max(lo, u - h['w'] / 2 - .1), min(hi, u + h['w'] / 2 + .1)))
                    gaps = sorted(g for g in gaps if g[0] <= g[1])
                    at_ = lo
                    for g in gaps:
                        if g[0] - at_ > .25:
                            rails.append([at_, at, g[0], at] if al == 'x' else [at, at_, at, g[0]])
                        at_ = max(at_, g[1])
            k['rails'] = [r2(q) for q in rails]
    for w in wells:
        up_ = rooms[w['high']]
        up_.setdefault('wells', []).append(w['box'])
