# Looks whether the plan can be walked, bakes the ground people may walk on, finds the way of every round, writes the file. Run by plan.py.
import heapq

CELL, FAT = 0.5, 0.42
X0, Y0, NX, NY = -108.0, -92.0, 440, 368
FLOORS = DECKS + sorted({k['z'] for r in rooms.values() for k in r.get('levels', ())} - set(DECKS))      # the decks first, then the galleries between them
LOW = 0.32          # what is lower one walks over
grid = {z: bytearray(NX * NY) for z in FLOORS}
SX0, SY0, SNX, SNY = -200.0, -260.0, 800, 1040
sgrid = bytearray(SNX * SNY)


def fill(g, x0, y0, nx, ny, box, v, grow=0.0):
    a, b = math.ceil((box[0] - grow - x0) / CELL - 0.5), math.floor((box[2] + grow - x0) / CELL - 0.5)
    c, d = math.ceil((box[1] - grow - y0) / CELL - 0.5), math.floor((box[3] + grow - y0) / CELL - 0.5)
    for j in range(max(c, 0), min(d, ny - 1) + 1):
        for i in range(max(a, 0), min(b, nx - 1) + 1):
            g[j * nx + i] = v


def turned(g, x0, y0, nx, ny, x, y, yaw, l, w, v, grow):
    if yaw % 90 == 0:
        if yaw % 180:
            l, w = w, l
        return fill(g, x0, y0, nx, ny, (x - l / 2, y - w / 2, x + l / 2, y + w / 2), v, grow)
    a, r = math.radians(yaw), math.hypot(l, w) / 2 + grow
    ca, sa = math.cos(a), math.sin(a)
    for j in range(max(int((y - r - y0) / CELL), 0), min(int((y + r - y0) / CELL) + 1, ny - 1) + 1):
        for i in range(max(int((x - r - x0) / CELL), 0), min(int((x + r - x0) / CELL) + 1, nx - 1) + 1):
            dx, dy = x0 + (i + .5) * CELL - x, y0 + (j + .5) * CELL - y
            if abs(dx * ca + dy * sa) < l / 2 + grow and abs(-dx * sa + dy * ca) < w / 2 + grow:
                g[j * nx + i] = v


def volumes(r):
    """The room as boxes with floor and ceiling: itself, and where it goes higher."""
    return [(r['box'], r['z'], r['z'] + r['h'])] + [(u[:4], r['z'] + r['h'], u[4]) for u in r.get('up', ())]


def ceiling(r, x, y):
    t = r['z'] + r['h']
    for u in r.get('up', ()):
        if u[0] <= x <= u[2] and u[1] <= y <= u[3]:
            t = u[4]
    for w in wells:
        b = w['box']
        if w['low'] == r['id'] and b[0] - .01 <= x <= b[2] + .01 and b[1] - .01 <= y <= b[3] + .01:
            t = rooms[w['high']]['z'] + rooms[w['high']]['h']
    return t


# rooms that overlap
R = list(rooms.values())
for i, a in enumerate(R):
    A = a['box']
    if not (A[0] < A[2] and A[1] < A[3]):
        bad('%s has no size' % a['id'])
    for b in R[i + 1:]:
        for A, za, ta in volumes(a):
            for B, zb, tb in volumes(b):
                if A[0] < B[2] + 1 and B[0] < A[2] + 1 and A[1] < B[3] + 1 and B[1] < A[3] + 1 and za < tb + 0.6 and zb < ta + 0.6:
                    bad('%s and %s are in each other' % (a['id'], b['id']))
for s in stairs:
    B = s['box']
    ends = {d['room'] for d in s['doors']}
    for a, A, za, ta in ((a, *v) for a in R for v in volumes(a)):
        if a['id'] not in ends and a['id'] not in s['among'] and A[0] < B[2] + .5 and B[0] < A[2] + .5 and A[1] < B[3] + .5 and B[1] < A[3] + .5 and za < s['top'] + 0.4 and s['floors'][0] < ta:
            bad('stair %s runs through %s' % (s['id'], a['id']))
    if len(s['doors']) != len(s['floors']):
        bad('stair %s: doors and floors differ' % s['id'])

# the floors
def spread(g, loop, holes, room_=None, v=1):
    """Fills what lies inside a loop, a body's width away from its line and from the holes in it."""
    x0, x1, y0, y1 = min(p[0] for p in loop), max(p[0] for p in loop), min(p[1] for p in loop), max(p[1] for p in loop)
    for j in range(int((y0 - Y0) / CELL), int((y1 - Y0) / CELL) + 1):
        for i in range(int((x0 - X0) / CELL), int((x1 - X0) / CELL) + 1):
            x, y = X0 + (i + .5) * CELL, Y0 + (j + .5) * CELL
            if in_loop(loop, x, y) and off(loop, x, y) >= FAT and (not room_ or off(room_, x, y) >= FAT and in_loop(room_, x, y)) and not any(in_loop(h, x, y) or off(h, x, y) < FAT for h in holes):
                g[j * NX + i] = v


for a in R:
    b = a['box']
    if len(a['outline']) == 4:
        fill(grid[a['z']], X0, Y0, NX, NY, b, 1, -FAT)
    else:
        spread(grid[a['z']], a['outline'], [])
    for w in a.get('wells', ()):
        fill(grid[a['z']], X0, Y0, NX, NY, w, 0, FAT)
    for k in a.get('levels', ()):
        spread(grid[k['z']], k['outline'], k['holes'], a['outline'])
        for q in k['boxes']:
            t = ceiling(a, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
            if k['z'] + 2.3 > t:
                bad('level %.1f of %s: only %.1f m under the ceiling' % (k['z'], a['id'], t - k['z']))
low_kinds = {'mat'}
sits = {'chair', 'bench', 'bed', 'bunk', 'sofa', 'deck_chair'}
for k, r, x, y, z, yaw, l, w, h in props:
    q = rooms[r]
    # the floor it stands on, or hangs over
    zs = max([q['z']] + [j['z'] for j in q.get('levels', ()) if j['z'] < z + .1 and any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in j['boxes'])])
    if h > LOW and z - zs < 1.9:
        turned(grid[zs], X0, Y0, NX, NY, x, y, yaw, l, w, 0, FAT - 0.06)
    if not within(r, x, y, 0.05):
        bad('%s at %.1f, %.1f stands outside the form of %s' % (k, x, y, r))
    a_ = math.radians(yaw)
    lx, ly = abs(math.cos(a_)) * l / 2 + abs(math.sin(a_)) * w / 2, abs(math.sin(a_)) * l / 2 + abs(math.cos(a_)) * w / 2
    over = lambda b, m=0.0: b[0] + m < x + lx and x - lx < b[2] - m and b[1] + m < y + ly and y - ly < b[3] - m
    for s in stairs:
        if over(s['box'], .05) and s['floors'][0] - .3 < z + h and z < s['top']:
            bad('%s at %.1f, %.1f in %s stands in the stair %s' % (k, x, y, r, s['id']))
    for j in q.get('levels', ()):
        if z < j['z'] - .3 < z + h and any(over(b, .1) for b in j['boxes']):
            bad('%s at %.1f, %.1f in %s goes through the level at %.1f' % (k, x, y, r, j['z']))
    for b in q.get('wells', ()):
        if over(b) and z < q['z'] + .1:
            bad('%s at %.1f, %.1f in %s stands over the well' % (k, x, y, r))
    for f in flights:
        if f['room'] == r and k not in ('mat',):
            p, e = f['from'], f['to']
            al = p[1] == e[1]
            b = (min(p[0], e[0]), p[1] - f['w'] / 2, max(p[0], e[0]), p[1] + f['w'] / 2) if al else (p[0] - f['w'] / 2, min(p[1], e[1]), p[0] + f['w'] / 2, max(p[1], e[1]))
            if over(b, .05):
                t = ((x if al else y) - (p[0] if al else p[1])) / ((e[0] - p[0]) if al else (e[1] - p[1]))
                m = p[2] + (e[2] - p[2]) * max(0, min(1, t))
                if z < m + 2.1 and z + h > m - .1 or (z < m < z + h):
                    bad('%s at %.1f, %.1f stands in the steps %s' % (k, x, y, f['id']))
    if z + h > ceiling(q, x, y) + .02 and q['use'] != 'open':
        bad('%s at %.1f, %.1f in %s goes through the ceiling (%.1f over %.1f)' % (k, x, y, r, z + h, ceiling(q, x, y)))
for f in flights:
    p, e, r = f['from'], f['to'], rooms[f['room']]
    al, n = p[1] == e[1], 24
    for i in range(n + 1):
        x, y, z = (p[c] + (e[c] - p[c]) * i / n for c in range(3))
        for s_ in (-1, 0, 1):
            u, v = (x, y + s_ * f['w'] / 2) if al else (x + s_ * f['w'] / 2, y)
            if not within(r['id'], u, v, -.05):
                bad('steps %s leave the room' % f['id'])
                break
            if 0 < i < n and z + 2.2 > ceiling(r, u, v):
                bad('steps %s: one hits the ceiling at %.1f, %.1f' % (f['id'], u, v))
                break
            if any(k['z'] > z + .05 and k['z'] - .25 - z < 2.05 and any(b[0] + .06 < u < b[2] - .06 and b[1] + .06 < v < b[3] - .06 for b in k['boxes']) for k in r.get('levels', ())) and i < n:
                bad('steps %s: one hits a level at %.1f, %.1f' % (f['id'], u, v))
                break
        # nobody walks where the steps are lower than a person, seen from the floor below
        if z - p[2] < 2.3 and i:
            q = [p[c] + (e[c] - p[c]) * (i - 1) / n for c in range(3)]
            w_ = f['w'] / 2
            b = (min(x, q[0]), y - w_, max(x, q[0]), y + w_) if al else (x - w_, min(y, q[1]), x + w_, max(y, q[1]))
            fill(grid[p[2]], X0, Y0, NX, NY, b, 0, FAT - .1)
    d = [(e[c] - p[c]) / math.dist(p[:2], e[:2]) for c in range(2)]
    f['in'] = [r2((p[0] - d[0] * .9, p[1] - d[1] * .9, p[2])), r2((e[0] + d[0] * .9, e[1] + d[1] * .9, e[2]))]
    # one steps over the edge there
    for (x, y, z), s_ in zip(f['in'], (1, -1)):
        q = (x + d[0] * .9 * s_, y + d[1] * .9 * s_)
        w_ = f['w'] / 2 - .3
        b = (min(x, q[0]) - .3, y - w_, max(x, q[0]) + .1, y + w_) if al else (x - w_, min(y, q[1]) - .3, x + w_, max(y, q[1]) + .1)
        fill(grid[z], X0, Y0, NX, NY, b, 1)
for s in stairs:
    for z in FLOORS:
        if s['floors'][0] - .1 < z < s['top']:
            fill(grid[z], X0, Y0, NX, NY, s['box'], 0, FAT)
for l in ladders:
    # a ladder comes up through the floor: the hole is railed, one steps off beside it
    for z in [l['z'][1]] + l['stops']:
        fill(grid[z], X0, Y0, NX, NY, (l['at'][0] - .5, l['at'][1] - .5, l['at'][0] + .5, l['at'][1] + .5), 0, FAT - 0.1)
for l in lifts:
    x, y = l['at']
    for z in l['floors'][1:] if l['id'] == 'cargo' else l['floors']:
        fill(grid[z], X0, Y0, NX, NY, (x - l['l'] / 2, y - l['w'] / 2, x + l['l'] / 2, y + l['w'] / 2), 0, FAT)
for d in doors:
    (x, y, z), (u, v, _) = d['from'], d['to']
    hw = d['w'] / 2 - 0.36
    box = (min(x, u) - .7, y - hw, max(x, u) + .7, y + hw) if d['along'] == 'x' else (x - hw, min(y, v) - .7, x + hw, max(y, v) + .7)
    fill(grid[z], X0, Y0, NX, NY, box, 1)
for s in stairs:
    for d in s['doors']:
        (x, y, z), (u, v, _) = d['from'], d['to']
        # from just inside the house to just before its door in the room
        dx, dy = (0, 0)
        if d['along'] == 'x':
            o = 1 if s['flip'] else -1
            lo, hi = sorted((x - o * 0.9, u + o * 0.9))
            box = (lo, y - .5, hi, y + .5)
        else:
            o = -1 if y < s['box'][1] + .1 else 1
            lo, hi = sorted((y - o * 0.9, v + o * 0.9))
            box = (x - .5, lo, x + .5, hi)
        fill(grid[z], X0, Y0, NX, NY, box, 1)
        d['in'] = r2((x - o * 0.75, y, z) if d['along'] == 'x' else (x, y - o * 0.75, z))


def cell(p, x0=X0, y0=Y0, nx=NX):
    return int((p[0] - x0) / CELL), int((p[1] - y0) / CELL)


def nearest(g, p, x0, y0, nx, ny, r=3):
    i, j = cell(p, x0, y0)
    best = None
    for b in range(-r, r + 1):
        for a in range(-r, r + 1):
            if 0 <= i + a < nx and 0 <= j + b < ny and g[(j + b) * nx + i + a]:
                q = (x0 + (i + a + .5) * CELL, y0 + (j + b + .5) * CELL)
                d = math.dist(q, p[:2])
                if best is None or d < best[0]:
                    best = (d, (i + a, j + b))
    return best[1] if best else None


STEP = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]


def search(g, x0, y0, nx, ny, a, b):
    """A* on one floor; the way as a few points, or None."""
    s, t = nearest(g, a, x0, y0, nx, ny), nearest(g, b, x0, y0, nx, ny)
    if not s or not t:
        return None
    todo, came, cost = [(0, s)], {s: None}, {s: 0}
    while todo:
        _, c = heapq.heappop(todo)
        if c == t:
            break
        for dx, dy, w in STEP:
            n = (c[0] + dx, c[1] + dy)
            if not (0 <= n[0] < nx and 0 <= n[1] < ny) or not g[n[1] * nx + n[0]]:
                continue
            if dx and dy and not (g[c[1] * nx + n[0]] and g[n[1] * nx + c[0]]):
                continue
            k = cost[c] + w
            if k < cost.get(n, 1e9):
                cost[n], came[n] = k, c
                heapq.heappush(todo, (k + math.hypot(n[0] - t[0], n[1] - t[1]), n))
    if t not in came:
        return None
    way, c = [], t
    while c:
        way.append(c)
        c = came[c]
    way.reverse()

    def free(p, q):
        n = max(abs(p[0] - q[0]), abs(p[1] - q[1])) * 3
        for k in range(n + 1):
            f = k / max(n, 1)
            i, j = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
            if not g[int(j + .5) * nx + int(i + .5)]:
                return False
        return True
    out, i = [way[0]], 0
    while i < len(way) - 1:
        j = len(way) - 1
        while j > i + 1 and not free(way[i], way[j]):
            j -= 1 if j - i < 12 else max(1, (j - i) // 12)
        out.append(way[j])
        i = j
    return [(x0 + (p[0] + .5) * CELL, y0 + (p[1] + .5) * CELL) for p in out]


def flood(g, nx, ny, s):
    seen, todo = {s}, [s]
    while todo:
        c = todo.pop()
        for dx, dy, _ in STEP[:4]:
            n = (c[0] + dx, c[1] + dy)
            if 0 <= n[0] < nx and 0 <= n[1] < ny and n not in seen and g[n[1] * nx + n[0]]:
                seen.add(n)
                todo.append(n)
    return seen


# the islands of every floor, and what joins them: stairs for everybody; ladders, lifts and vents for her
label = {z: [0] * (NX * NY) for z in FLOORS}
count = {}
for z in FLOORS:
    n = 0
    for k in range(NX * NY):
        if grid[z][k] and not label[z][k]:
            n += 1
            for c in flood(grid[z], NX, NY, (k % NX, k // NX)):
                label[z][c[1] * NX + c[0]] = n
    count[z] = n


def isle(p, r=3):
    c = nearest(grid[p[2]], p, X0, Y0, NX, NY, r)
    return (p[2], label[p[2]][c[1] * NX + c[0]]) if c else None


links = []
for s in stairs:
    for a, b in zip(s['doors'], s['doors'][1:]):
        links.append((isle(a['in']), isle(b['in']), 'stair ' + s['id']))
walked = list(links)
for f in flights:
    links.append((isle(f['in'][0]), isle(f['in'][1]), f['id']))
    walked.append(links[-1])
    if None in links[-1]:
        bad('steps %s: no floor before one end (%s)' % (f['id'], links[-1][:2]))
for l in ladders:
    zs = [l['z'][0]] + l['stops'] + [l['z'][1]]
    for a, b in zip(zs, zs[1:]):
        links.append((isle((*l['at'], a), 4), isle((*l['at'], b), 5), 'ladder ' + l['id']))
for l in lifts:
    for a, b in zip(l['floors'], l['floors'][1:]):
        links.append((isle((*l['at'], a), 9), isle((*l['at'], b), 9), 'lift ' + l['id']))


def reach(start, links_):
    seen, todo = {start}, [start]
    while todo:
        c = todo.pop()
        for a, b, _ in links_:
            for p, q in ((a, b), (b, a)):
                if p == c and q and q not in seen:
                    seen.add(q)
                    todo.append(q)
    return seen


start = isle(places['hold.start']['at'])
people, her = reach(start, walked), reach(start, links)
for r in R:
    b = r['box']
    # the room counts as reached when most of its floor is
    cells = [c for c in ((i, j) for j in range(int((b[1] - Y0) / CELL) + 1, int((b[3] - Y0) / CELL)) for i in range(int((b[0] - X0) / CELL) + 1, int((b[2] - X0) / CELL))) if grid[r['z']][c[1] * NX + c[0]]]
    ok = sum((r['z'], label[r['z']][c[1] * NX + c[0]]) in her for c in cells)
    if not cells or ok < 0.9 * len(cells):
        bad('%s: only %d of %d fields can be reached' % (r['id'], ok, len(cells)))
    if not any((r['z'], label[r['z']][c[1] * NX + c[0]]) in people for c in cells):
        bad('%s: nobody can walk there without a ladder' % r['id'])
    for k in r.get('levels', ()):
        for q in k['boxes']:
            c = nearest(grid[k['z']], ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), X0, Y0, NX, NY, 4)
            if not c or (k['z'], label[k['z']][c[1] * NX + c[0]]) not in her:
                bad('%s: the level at %.1f, box %s cannot be reached' % (r['id'], k['z'], q))
# what lies in a wall lies on a straight piece of it, away from the corners
def on_edge(r, x, y, half, what):
    l = rooms[r]['outline']
    for (a, b), (c, d) in zip(l, l[1:] + l[:1]):
        if (abs(a - c) < .01 and abs(x - a) < .06 and min(b, d) - .01 <= y <= max(b, d) + .01) or (abs(b - d) < .01 and abs(y - b) < .06 and min(a, c) - .01 <= x <= max(a, c) + .01):
            if min(math.dist((x, y), (a, b)), math.dist((x, y), (c, d))) < max(.7, half + .1) - .001:
                bad('%s is too near to a corner of %s' % (what, r))
            return
    bad('%s does not lie in a wall of %s' % (what, r))


for d in doors:
    for p, r in ((d['from'], d['a']), (d['to'], d['b'])):
        q = rooms[r]
        if p[2] < q['z'] + q['h'] and any(u[0] - .01 <= p[0] <= u[2] + .01 and u[1] - .01 <= p[1] <= u[3] + .01 and p[2] >= q['z'] + q['h'] - 1 for u in q.get('up', ())) or p[2] >= q['z'] + q['h']:
            if not any((min(abs(p[0] - u[0]), abs(p[0] - u[2])) < .06 and u[1] < p[1] < u[3]) or (min(abs(p[1] - u[1]), abs(p[1] - u[3])) < .06 and u[0] < p[0] < u[2]) for u in q['up']):
                bad('door %s does not lie in the upper wall of %s' % (d['id'], r))
            continue
        on_edge(r, p[0], p[1], d['w'] / 2, 'door ' + d['id'])
    # the passage between the two must be free
    (x, y, z), (u, v, _) = d['from'], d['to']
    w_ = d['w'] / 2 + .25
    b = (min(x, u) + .02, y - w_, max(x, u) - .02, y + w_) if d['along'] == 'x' else (x - w_, min(y, v) + .02, x + w_, max(y, v) - .02)
    d['b_'] = b
    for r in R:
        for q, za, ta in volumes(r):
            if q[0] < b[2] and b[0] < q[2] and q[1] < b[3] and b[1] < q[3] and za < z + d['h'] + .25 and z - .3 < ta:
                bad('the passage of %s runs through %s' % (d['id'], r['id']))
    for s in stairs:
        q = s['box']
        if q[0] < b[2] and b[0] < q[2] and q[1] < b[3] and b[1] < q[3] and s['floors'][0] < z + d['h'] and z < s['top']:
            bad('the passage of %s runs through the stair %s' % (d['id'], s['id']))
    for q in vents:
        for i, j in q['lines']:
            f, e = q['points'][i], q['points'][j]
            if min(f[0], e[0]) - .55 < b[2] and b[0] < max(f[0], e[0]) + .55 and min(f[1], e[1]) - .55 < b[3] and b[1] < max(f[1], e[1]) + .55 and z - .3 < f[2] + .5 and f[2] - .5 < z + d['h'] + .25:
                bad('the passage of %s runs through the vent %s' % (d['id'], q['id']))
for i, d in enumerate(doors):
    for e in doors[i + 1:]:
        a, b = d['b_'], e['b_']
        if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] and abs(d['from'][2] - e['from'][2]) < 3:
            bad('the passages of %s and %s cross' % (d['id'], e['id']))
for d in doors:
    del d['b_']
for v in vents:
    for o in v['openings']:
        on_edge(o['room'], o['wall'][0], o['wall'][1], .5, 'the opening of ' + v['id'])
for r in R:
    for w in r['windows']:
        if w['face'] != 'z-':
            on_edge(r['id'], w['at'][0], w['at'][1], 0, 'a window')
SITS = {'Sleep', 'Sit', 'Eat', 'Write'}
for p in places.values():
    n = 6 if p['duty'] in SITS else 2
    if not nearest(grid[p['at'][2]], p['at'], X0, Y0, NX, NY, n):
        bad('place %s stands in something' % p['id'])
for c in chests:
    if not nearest(grid[c['at'][2]], c['at'], X0, Y0, NX, NY, 2):
        bad('chest %s cannot be got at' % c['id'])
for v in vents:
    for o in v['openings']:
        if not nearest(grid[o['floor'][2]], o['floor'], X0, Y0, NX, NY, 2):
            bad('vent %s: something stands before its opening to %s' % (v['id'], o['room']))
        for k, rr, px, py, pz, yaw, l, w, h in props:                        # she stands up there: nothing may be within a hand's breadth
            b = math.radians(yaw)
            dx, dy = o['floor'][0] - px, o['floor'][1] - py
            if rr == o['room'] and h > .06 and pz < o['floor'][2] + 1.7 and abs(dx * math.cos(b) + dy * math.sin(b)) < l / 2 + .38 and abs(-dx * math.sin(b) + dy * math.cos(b)) < w / 2 + .38:
                bad('vent %s ends in the %s of %s' % (v['id'], k, rr))
    # the shaft must not run through a room
    for a, b in v['lines']:
        p, q = v['points'][a], v['points'][b]
        for k in range(41):
            x, y, z = (p[i] + (q[i] - p[i]) * k / 40 for i in range(3))
            for r, b_, za, ta in ((r, *q) for r in R for q in volumes(r)):
                if b_[0] - .5 < x < b_[2] + .5 and b_[1] - .5 < y < b_[3] + .5 and za - 1 < z < ta:
                    bad('vent %s runs through %s' % (v['id'], r['id']))
                    break
            else:
                for s in stairs:
                    b_ = s['box']
                    if b_[0] - .5 < x < b_[2] + .5 and b_[1] - .5 < y < b_[3] + .5 and s['floors'][0] - 1 < z < s['top']:
                        bad('vent %s runs through stair %s' % (v['id'], s['id']))
                continue
            break


# the places where one changes from floor to floor: (two points, the isles they lie on, the points between them, how, for her alone)
HOPS = []


def snap(p, r):
    c = nearest(grid[p[2]], p, X0, Y0, NX, NY, r)
    return (X0 + (c[0] + .5) * CELL, Y0 + (c[1] + .5) * CELL, p[2]) if c else tuple(p)


for s in stairs:
    for i, d in enumerate(s['doors']):
        for e in s['doors'][i + 1:]:
            HOPS.append((d['in'], e['in'], isle(d['in']), isle(e['in']), ('stair', s, d, e), False))
for f in flights:
    HOPS.append((f['in'][0], f['in'][1], isle(f['in'][0]), isle(f['in'][1]), ('steps', f), False))
for l in ladders:
    zs = [l['z'][0]] + l['stops'] + [l['z'][1]]
    for i, a in enumerate(zs):
        for b in zs[i + 1:]:
            HOPS.append((snap((*l['at'], a), 5), snap((*l['at'], b), 5), isle((*l['at'], a), 5), isle((*l['at'], b), 5), ('ladder', l), True))
for l in lifts:
    for i, a in enumerate(l['floors']):
        for b in l['floors'][i + 1:]:
            HOPS.append((snap((*l['at'], a), 9), snap((*l['at'], b), 9), isle((*l['at'], a), 9), isle((*l['at'], b), 9), ('lift', l), True))
AT = {}
for i, h in enumerate(HOPS):
    for k in (0, 1):
        AT.setdefault(h[2 + k], []).append((i, k))


def between(p, q, her_=False, not_=()):
    """The way from place p to place q: points in ship space, by stairs if need be; for her also by ladders and lifts."""
    a, b = isle(p, 6), isle(q, 6)
    if not a or not b:
        return None
    far = lambda u, v: math.dist(u[:2], v[:2]) * 1.2
    todo, best, came = [(0, 0, p, a, None)], {}, {}
    n, end = 0, None
    while todo:
        c, _, at, il, frm = heapq.heappop(todo)
        if (at[0], at[1], at[2]) in best:
            continue
        best[at[0], at[1], at[2]] = c
        came[at[0], at[1], at[2]] = frm
        if frm and frm[1] == 'end':
            end = (at[0], at[1], at[2])
            break
        if il == b:
            n += 1
            heapq.heappush(todo, (c + far(at, q), n, (q[0], q[1], q[2] + 1e-6), None, (tuple(at), 'end')))
        for i, k in AT.get(il, ()):
            h = HOPS[i]
            if (h[5] and not her_) or h[4][1]['id'] in not_:
                continue
            u, v = h[k], h[1 - k]
            n += 1
            heapq.heappush(todo, (c + far(at, u) + abs(u[2] - v[2]) * (1.6 if not h[5] else 3) + 2, n, tuple(v), h[3 - k], (tuple(at), i, k)))
    if not end:
        return None
    legs, c = [], came[end][0]
    while came[c]:
        legs.append((c, *came[c]))
        c = came[c][0]
    legs.reverse()
    out, at = [], p
    for _, _, i, k in legs:
        h = HOPS[i]
        u, v, how = h[k], h[1 - k], h[4]
        w = search(grid[at[2]], X0, Y0, NX, NY, at, u)
        if not w:
            return None
        out += [(x, y, at[2]) for x, y in w]
        if how[0] == 'stair':
            out += flight(how[1], *(how[2:] if k == 0 else how[:1:-1]))
        elif how[0] == 'steps':
            out += [how[1]['from'], how[1]['to']][::1 if k == 0 else -1]
        else:
            out += [(*how[1]['at'], u[2]), (*how[1]['at'], v[2])]
        at = tuple(v)
    w = search(grid[at[2]], X0, Y0, NX, NY, at, q)
    return out + [(x, y, at[2]) for x, y in w] if w else None


def flight(s, d, e):
    """Points down or up the flights between two doors of a stair house."""
    x0, y0, x1, y1 = s['box']
    near, far = (x1 - 0.9, x0 + 0.9) if s['flip'] else (x0 + 0.9, x1 - 0.9)
    left, right = y0 + 1.6, y1 - 1.6
    up = d['in'][2] < e['in'][2]
    lo, hi = min(d['in'][2], e['in'][2]), max(d['in'][2], e['in'][2])
    pts, k = [], 0
    fl = [f for f in s['flights'] if f[0] > lo - .1 and f[1] < hi + .1]
    for i, (a, b) in enumerate(fl):
        y = left if i % 2 == 0 else right
        pts += [(near if i % 2 == 0 else far, y, a), (far if i % 2 == 0 else near, y, b)]
    return pts if up else pts[::-1]


def tour(m, pl, way):
    t = m['tour']
    if len(t) < 2:
        return
    for i, a in enumerate(t):
        b = t[(i + 1) % len(t)]
        w = way(pl[a['place']]['at'], pl[b['place']]['at'])
        if w is None:
            bad('%s cannot walk from %s to %s' % (m['id'], a['place'], b['place']))
        else:
            a['way'] = [r2(p) for p in w[1:-1]]


for m in crew:
    tour(m, places, between)
# the ways through the ship, as they are drawn and as the pointer leads her
ROUTES = []
for id, name, kind, stops in route_defs:
    way = []
    for a, b in zip(stops, stops[1:]):
        w = between(places[a]['at'], places[b]['at'], id != 'main', ('colonel',) if id != 'above' else ())
        if not w:
            bad('the way %s breaks between %s and %s' % (id, a, b))
            continue
        way += w
    n = sum(math.dist(a, b) for a, b in zip(way, way[1:]))
    ROUTES.append(dict(id=id, name=name, kind=kind, stops=stops, length=round(n), points=[r2(p) for p in way]))

# ---------------------------------------------------------------------------------------------- the station
fill(sgrid, SX0, SY0, SNX, SNY, (-199, -259, 199, 259), 1)
hx, hy = S['half']
G4 = lambda box, v, grow=FAT: fill(sgrid, SX0, SY0, SNX, SNY, box, v, grow)
for box in ((-hx - .5, -hy - .5, hx + .5, -hy + .5), (-hx - .5, hy - .5, hx + .5, hy + .5), (-hx - .5, -hy, -hx + .5, hy), (hx - .5, -hy, hx + .5, hy)):
    G4(box, 0)
for b in S['buildings']:
    G4(b['box'], 0)
    G4(b['box'], 1, -FAT - .3)
for k, r, x, y, z, yaw, l, w, h in S['props']:
    if k == 'gantry':
        continue
    turned(sgrid, SX0, SY0, SNX, SNY, x, y, yaw, l, w, 0, FAT)
for g in S['gates']:
    x, y = g['at']
    if g['kind'] == 'pipe':
        continue
    G4((x - 1.4, y - g['w'] / 2, x + 1.4, y + g['w'] / 2) if abs(x) > abs(hx) - 1 else (x - g['w'] / 2, y - 1.4, x + g['w'] / 2, y + 1.4), 1, -.3)
plain = bytes(sgrid)
for d in S['doors']:
    x, y = d['at']
    G4((x - 1.3, y - d['w'] / 2, x + 1.3, y + d['w'] / 2) if d['along'] == 'x' else (x - d['w'] / 2, y - 1.3, x + d['w'] / 2, y + 1.3), 1, -.36 if d['w'] < 3 else -.5)
piped = bytearray(sgrid)
for g in S['gates']:
    if g['kind'] == 'pipe':
        fill(piped, SX0, SY0, SNX, SNY, (g['to'][0] - 1.5, g['at'][1] - .5, g['out'][0], g['at'][1] + .5), 1)
for p in S['places'].values():
    if p['at'][2] < 1 and not nearest(sgrid, p['at'], SX0, SY0, SNX, SNY, 2):
        bad('station: %s stands in something' % p['id'])


for c in S['chests']:
    if not nearest(sgrid, c['at'], SX0, SY0, SNX, SNY, 2):
        bad('station: %s cannot be got at' % c['id'])
for x in S['switches']:
    q = nearest(sgrid, x['at'], SX0, SY0, SNX, SNY, 2)
    if not q or not search(sgrid, SX0, SY0, SNX, SNY, x['at'], S['places']['post.map']['at']):
        bad('station: nobody gets to the switch ' + x['id'])
for x, y, r in S['hides']:
    if not nearest(sgrid, (x, y, 0), SX0, SY0, SNX, SNY, 2):
        bad('station: the corner at %g, %g is no corner but a thing' % (x, y))


def sbetween(p, q):
    w = search(sgrid, SX0, SY0, SNX, SNY, p, q)
    return [(x, y, 0) for x, y in w] if w else None


for m in S['crew']:
    tour(m, S['places'], sbetween)
for r in S['routes']:
    way, far = [], 0
    for p, q in zip(r['points'], r['points'][1:]):
        w = search(piped, SX0, SY0, SNX, SNY, p, q)
        if not w:
            bad('station: the way %s breaks between %s and %s' % (r['id'], p, q))
            continue
        way += w if not way else w[1:]
    r['walk'] = [r2(p) for p in way]
    r['length'] = round(sum(math.dist(a, b) for a, b in zip(way, way[1:])))
for x, y, _ in S['yards']:
    for k, r, px, py, z, yaw, l, w, h in S['props']:
        if math.hypot(px - x, py - y) < 9 + min(l, w) / 2:
            bad('station: the yard at %d, %d is blocked by a %s' % (x, y, k))
    for b in S['buildings']:
        B = b['box']
        if B[0] - 7 < x < B[2] + 7 and B[1] - 7 < y < B[3] + 7:
            bad('station: the yard at %d, %d is too near to %s' % (x, y, b['id']))

# ---------------------------------------------------------------------------------------------- what the officers say, and the voices about
TALK = json.load(open(os.path.join(HERE, 'talk.json'), encoding='utf-8'))

exec(open(os.path.join(HERE, 'plan_solid.py'), encoding='utf-8').read())

# ---------------------------------------------------------------------------------------------- write
if wrong:
    print('%d things are wrong:' % len(wrong))
    for w in wrong:
        print('  ' + w)


def pack(g):
    out = bytearray((len(g) + 7) // 8)
    for k, v in enumerate(g):
        if v:
            out[k >> 3] |= 1 << (k & 7)
    return bytes(out)


def loops():
    e = [(d['a'], d['b']) for d in doors] + [('S' + s['id'], d['room']) for s in stairs for d in s['doors']] + [('L' + l['id'], r) for l in lifts for r in l['rooms']] + [(l['a'], l['b']) for l in ladders if l['a'] != l['b']] + [(w['low'], w['high']) for w in wells]
    n = {v for k in e for v in k}
    by = {}
    for a, b in e:
        by.setdefault(a, set()).add(b), by.setdefault(b, set()).add(a)
    print('dead ends: ' + ', '.join(sorted(k for k, v in by.items() if len(v) == 1)) + ';  hubs: ' + ', '.join('%s %d' % (k, len(v)) for k, v in sorted(by.items(), key=lambda q: -len(q[1]))[:9]))
    return len(e) - len(n) + 1


def main():
    draw = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == 'draw' else None
    if draw:
        exec(open(os.path.join(HERE, 'plan_draw.py'), encoding='utf-8').read(), globals())
        picture(draw)
    if wrong and '--anyway' not in sys.argv:
        print('nothing written')
        return
    walk = b''.join(pack(grid[z]) for z in FLOORS) + pack(sgrid)
    with open(os.path.join(os.path.dirname(OUT), 'airship_walk.bin'), 'wb') as f:
        f.write(walk)
    with open(os.path.join(os.path.dirname(OUT), 'airship_solid.json'), 'w', newline='\n') as f:
        f.write('{\n "note": "Written by ArtCollection/Tools/dh_ship/plan.py (plan_solid.py): boxes [x, y, z, length, width, height, pitch, yaw, kind, 1 = one walks through]",\n "kinds": %s,\n "groups": {\n%s\n },\n "runs": {\n%s\n }\n}\n' % (json.dumps(KIND), ',\n'.join('  "%s": %s' % (k, json.dumps(v, separators=(',', ':'))) for k, v in solid.items()), ',\n'.join('  "%s": %s' % (k, json.dumps(v.runs(), separators=(',', ':'))) for k, v in solid.items())))
    print('boxes: ' + ', '.join('%s %d' % (k, len(v)) for k, v in solid.items()))
    names = ['Bay and engines', 'Service deck', 'Crew deck', 'Works deck', 'Officers\' deck', 'Command deck', 'Observation deck', 'Roof platform']
    data = dict(
        decks=[dict(z=z, name=n) for z, n in zip(DECKS, names)],
        note='Written by ArtCollection/Tools/dh_ship/plan.py. Do not change this file by hand: change the plan and run it again. Metres; ship: X ahead, Y starboard, Z up.',
        loops=loops(), walk=dict(cell=CELL, ship=[X0, Y0, NX, NY], floors=FLOORS, station=[SX0, SY0, SNX, SNY]),
        zones=[dict(id=a, name=b, beside=c) for a, b, c in ZONES], rooms=R, doors=doors, stairs=stairs, flights=flights, lifts=lifts, ladders=ladders, keys=keys, checkpoints=checkpoints, routes=ROUTES, vents=vents, ways=WAYS, chests=chests,
        props=props, places=list(places.values()), crew=crew, lamps=lamps,
        station=dict(S, places=list(S['places'].values()), zones=[dict(id=a, name=b, beside=c) for a, b, c in S['zones']]), talk=TALK)
    rows = []
    for k, v in data.items():
        if isinstance(v, list) and v:
            rows.append(' %s: [\n  %s\n ]' % (json.dumps(k), ',\n  '.join(json.dumps(i, ensure_ascii=False) for i in v)))
        else:
            rows.append(' %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False)))
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join(rows) + '\n}\n')
    print('%d rooms, %d doors, %d stairs, %d ladders, %d lifts, %d vents, %d props, %d places, %d chests, %d of the crew; station: %d places, %d people; %.0f KB' % (
        len(rooms), len(doors), len(stairs), len(ladders), len(lifts), len(vents), len(props), len(places), len(chests), len(crew), len(S['places']), len(S['crew']), os.path.getsize(OUT) / 1024))
    print('%d steps, %d levels, %d locks and bolts; loops: %d' % (len(flights), sum(len(r.get('levels', ())) for r in R), sum(bool(d['lock']) for d in doors) + sum(bool(d['lock']) for s in stairs for d in s['doors']) + sum(bool(l['lock']) for l in ladders), loops()))
    for r in ROUTES:
        print('  %-13s %4d m, %3d s at a run  %s' % (r['id'], r['length'], r['length'] / 5.2, r['name']))
    for r in S['routes']:
        print('  way in: %-7s %4d m  %s' % (r['id'], r['length'], r['name']))


main()
