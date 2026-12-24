# More furniture for every room: rows along the walls and islands in the middle, put only where nothing else stands and where people can still walk. Run by plan.py
# after everything that has a fixed place; only prop() is used, so collision, the ways of the crew and the meshes follow by themselves.
# What stands beside something else either touches it or leaves a way of 1.45 m.
import random
WAY = 1.45


def m_rect(x, y, yaw, l, w, grow=0.0):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    p, q = l / 2 + grow, w / 2 + grow
    return [(x + c * u - s * v, y + s * u + c * v) for u, v in ((-p, -q), (p, -q), (p, q), (-p, q))]


def m_meet(A, B):
    """whether two convex plans touch"""
    for P in (A, B):
        for (a, b), (c, d) in zip(P, P[1:] + P[:1]):
            n = (d - b, a - c)
            u, v = [p[0] * n[0] + p[1] * n[1] for p in A], [p[0] * n[0] + p[1] * n[1] for p in B]
            if max(u) <= min(v) + 1e-6 or max(v) <= min(u) + 1e-6:
                return False
    return True


def m_box(x0, y0, x1, y1, g=0.0):
    return [(x0 - g, y0 - g), (x1 + g, y0 - g), (x1 + g, y1 + g), (x0 - g, y1 + g)]


m_block = {}                                                                  # room: [(plan, only for what is higher than this)]


def m_blocks(r):
    if r in m_block:
        return m_block[r]
    q, out = rooms[r], []
    z = q['z']
    mid = ((q['box'][0] + q['box'][2]) / 2, (q['box'][1] + q['box'][3]) / 2)

    def front(x, y, w, deep):
        """the ground before an opening in a wall"""
        for e in m_edges(r):
            t = (x - e['a'][0]) * e['d'][0] + (y - e['a'][1]) * e['d'][1]
            s = (x - e['a'][0]) * e['n'][0] + (y - e['a'][1]) * e['n'][1]
            if abs(s) < .5 and -.5 < t < e['L'] + .5:
                out.append((m_rect(x - e['n'][0] * deep / 2, y - e['n'][1] * deep / 2, math.degrees(math.atan2(e['n'][1], e['n'][0])), deep, w), 0))
                return
        out.append((m_rect(x, y, 0, deep * 2, deep * 2), 0))
    for d in doors:
        for me, p in ((d['a'], d['from']), (d['b'], d['to'])):
            if me == r and abs(p[2] - z) < .5:
                front(p[0], p[1], d['w'] + .7, 2.3 if d['w'] < 3 else 5.0)
    for s in stairs:
        B = s['box']
        if s['floors'][0] < z + q['h'] and s['top'] > z and B[0] < q['box'][2] + .1 and q['box'][0] < B[2] + .1 and B[1] < q['box'][3] + .1 and q['box'][1] < B[3] + .1:
            out.append((m_box(*B, WAY), 0))
        for d in s['doors']:
            if d['room'] == r and abs(d['from'][2] - z) < .5:
                out.append((m_box(d['to'][0], d['to'][1], d['to'][0], d['to'][1], 1.9), 0))
    for v in vents:
        for o in v['openings']:
            if o['room'] == r:
                out.append((m_box(o['wall'][0], o['wall'][1], o['wall'][0], o['wall'][1], 1.5), 0))
    for l in ladders:
        if r in (l['a'], l['b']):
            out.append((m_box(*l['at'], *l['at'], 1.9), 0))
    for l in lifts:
        if r in l['rooms']:
            x, y = l['at']
            out.append((m_box(x - l['l'] / 2, y - l['w'] / 2 - 1.2, x + l['l'] / 2, y + l['w'] / 2, WAY), 0))
    for f in flights:
        if f['room'] == r:
            p, e = f['from'], f['to']
            al = p[1] == e[1]
            b = (min(p[0], e[0]), p[1] - f['w'] / 2, max(p[0], e[0]), p[1] + f['w'] / 2) if al else (p[0] - f['w'] / 2, min(p[1], e[1]), p[0] + f['w'] / 2, max(p[1], e[1]))
            if p[2] < z + 2.5:
                out.append((m_box(*b, WAY), 0))
                n_ = math.hypot(e[0] - p[0], e[1] - p[1])                      # where one steps onto them
                u, v = p[0] - (e[0] - p[0]) / n_ * .9, p[1] - (e[1] - p[1]) / n_ * .9
                out.append((m_box(u, v, u, v, 1.7), 0))
    for w in q.get('wells', ()):
        out.append((m_box(*w, WAY), 0))
    for w in WAYS:
        if w['room'] == r:
            if w['kind'] == 'ladder':
                out.append((m_box(*w['at'][:2], *w['at'][:2], 2.0), 0))
            else:
                front(w['at'][0], w['at'][1], w['w'] + 1, 9 if w['w'] > 6 else 3.5)
    for w in q['windows']:
        x, y = w['at'][:2]
        if w['face'] == 'z-':
            out.append((m_box(x - w['w'] / 2, y - w['h'] / 2, x + w['w'] / 2, y + w['h'] / 2, .3), 0))
        else:
            al = w['face'][0] == 'y'
            out.append((m_box(x - (w['w'] / 2 if al else 1), y - (1 if al else w['w'] / 2), x + (w['w'] / 2 if al else 1), y + (1 if al else w['w'] / 2)), w['at'][2] - w['h'] / 2 - z - .1))
    if r in ('gangworks', 'laboratory'):                                     # the panes between them
        out.append((m_box(25.5, 1.5, 39.5, 6.5), .95))
    if r == 'enginecontrol':
        out.append((m_box(-61, -7, -58.5, 7), .95))
    for p in places.values():
        if p['room'] == r and abs(p['at'][2] - z) < .5 and p['duty'] not in ('Eat', 'Sleep', 'Sit', 'Write'):
            out.append((m_box(*p['at'][:2], *p['at'][:2], .75), 0))
    for c in chests:
        if c['room'] == r and abs(c['at'][2] - z) < .5:
            out.append((m_box(*c['at'][:2], *c['at'][:2], .85), 0))
    for k, rr, x, y, zz, yaw, l, w, h in props:
        if rr == r and zz < z + 2.3 and h > .06:
            out.append((m_rect(x, y, yaw, l, w, WAY), 0))
    m_block[r] = out
    return out


def m_edges(r):
    o = rooms[r]['outline']
    out = []
    for a, b in zip(o, o[1:] + o[:1]):
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (-d[1], d[0])
        m = ((a[0] + b[0]) / 2 + n[0] * .1, (a[1] + b[1]) / 2 + n[1] * .1)
        if in_loop(o, *m):
            n = (-n[0], -n[1])
        out.append(dict(a=a, d=d, n=n, L=L))
    return out


def m_free(r, x, y, yaw, l, w, h, wall=False):
    P = m_rect(x, y, yaw, l, w)
    o = rooms[r]['outline']
    if not all(in_loop(o, *(p[0] * .999 + x * .001, p[1] * .999 + y * .001)) for p in P):
        return False
    if not wall and any(off(o, *p) < WAY for p in P):
        return False
    if any(m_meet(P, B) for B, lo in m_blocks(r) if h > lo):
        return False
    return not any(k['z'] - .35 < rooms[r]['z'] + h and any(m_meet(P, m_box(*b)) for b in k['boxes']) for k in rooms[r].get('levels', ()))


def m_put(r, parts, x, y, yaw, L, W, h):
    for kind, dx, dy, a, l, w, hh, *z in parts:
        px, py = ahead(x, y, yaw, dx, dy)
        prop(kind, r, px, py, yaw + a, l, w, hh, z[0] if z else 0.0)
    m_blocks(r).append((m_rect(x, y, yaw, L, W, WAY), 0))


# a piece against the wall: kind: (l, w, h, which side is its back: y: its long side lies along the wall; x: it looks at the wall, whoever works stands before it; -x: it looks into the room)
BACK = dict(shelf=(3.2, .7, 2.3, 'y'), cabinet=(2.8, .6, 2.0, 'y'), files=(3.4, .9, 2.6, 'y'), counter=(3.0, .8, 1.05, 'y'), workbench=(3.2, .9, .95, 'y'), locker_row=(3.5, .6, 2.0, 'y'), weapon_rack=(3.2, .7, 2.0, 'y'),
            shell_rack=(3.8, .9, 2.0, 'y'), plan_chest=(2.4, 1.1, 1.0, 'y'), sofa=(2.4, 1.0, .46, 'y'), bench=(2.4, .4, .46, 'y'), clothes_line=(6, .5, 2.1, 'y'), console=(.8, 2.4, 1.25, 'x'), armchair=(.9, .9, .46, '-x'),
            case=(2.4, 1.0, 1.1, 'y'), planter=(3.2, .9, .8, 'y'), drum=(1.8, 1.8, 1.4, 'y'), pump_block=(3.4, 2.4, 1.8, 'y'), palm=(1.1, 1.1, 3.2, 'y'), stove=(1.6, 1.6, 2.2, 'y'), bed=(2.0, 1.0, .55, 'y'),
            bookcase=(2.6, .5, 2.7, 'y'), sacks=(2.0, 1.1, 1.0, 'y'), barrels=(2.2, 1.2, 1.2, 'y'), bust=(.6, .6, 1.9, '-x'), armour=(.9, .9, 2.4, '-x'), gas_bottles=(1.6, .5, 1.7, 'y'), generator=(3.0, 1.8, 2.2, 'y'),
            rope_coils=(1.8, 1.1, .8, 'y'), drawers=(1.5, .6, 1.1, 'y'), piano=(1.7, .8, 1.35, 'y'), trolley=(1.4, .7, .95, 'y'), crates=(3.3, 1.5, 1.4, 'y'), helmets=(2.4, .5, 1.8, 'y'), washtubs=(3.0, 1.0, .9, 'y'),
            gun_rack_table=(2.4, .9, .9, 'y'), lamp_stand=(.5, .5, 1.9, 'y'), water_tank=(3.0, 3.0, 3.4, 'y'), cable_drum=(2.0, 1.6, 2.0, 'y'), switchboard=(3.0, .5, 2.4, 'y'), stretcher=(2.1, .7, .9, 'y'))
SPLIT = dict(crates=[('crate', -.86, 0, 0, 1.5, 1.5, 1.4), ('crate', .82, .05, 0, 1.4, 1.4, 1.1)], gun_rack_table=[('table', 0, 0, 0, 2.4, .9, .9)])


def at_(r, *what):
    """pieces with a place of their own; left out where something stands in the way"""
    n = 0
    for kind, x, y, yaw, l, w, h in what:
        if m_free(r, x, y, yaw, l, w, h):
            m_put(r, [(kind, 0, 0, 0, l, w, h)], x, y, yaw, l, w, h)
            n += 1
        else:
            print('no room for', kind, r, x, y)
    return n


def wall_(r, kinds, n, run=1, seed=0, ends=.5, tall=None):
    """n runs of furniture along the walls; kinds are taken in turn; run: how many of a kind side by side"""
    g = random.Random(sum(map(ord, r)) * 31 + seed)
    kinds = kinds.split()
    q, done = rooms[r], 0
    E = m_edges(r)
    spots = [(i, u * .5) for i, e in enumerate(E) for u in range(int(e['L'] / .5) + 1)]
    g.shuffle(spots)
    for i, u in spots:
        if done >= n:
            break
        kind = kinds[done % len(kinds)]
        l, w, h, back = BACK[kind]
        h = min(h, q['h'] - 1.6) if h > 2 else h
        e = E[i]
        m = run if back == 'y' and l > 1.2 else 1
        along, deep = (l * m + .04 * (m - 1), w) if back == 'y' else (w, l)
        if u < along / 2 + ends or u > e['L'] - along / 2 - ends:
            continue
        o = deep / 2 + (.16 if h < 2.1 else .24)
        x, y = e['a'][0] + e['d'][0] * u - e['n'][0] * o, e['a'][1] + e['d'][1] * u - e['n'][1] * o
        out = math.degrees(math.atan2(e['n'][1], e['n'][0]))
        yaw = round({'y': out - 90, 'x': out, '-x': out + 180}[back]) % 360
        L, W = (along, deep) if back == 'y' else (deep, along)
        if not m_free(r, x, y, yaw, L, W, h, True):
            continue
        parts = [(p[0], (j - (m - 1) / 2) * (l + .04) + p[1], *p[2:]) for j in range(m) for p in SPLIT.get(kind, [(kind, 0, 0, 0, l, w, h)])]
        if kind == 'console':
            parts = [(kind, 0, 0, 0, l, w, h)]
        m_put(r, parts, x, y, yaw, L, W, h)
        done += 1
    return done


def m_table(l, seats=True):
    return [('table', 0, 0, 0, l, .9, .78)] + [('bench', 0, s * .85, 0, l, .36, .46) for s in (-1, 1)], l, 2.1, .8


def m_crates(seed):
    g = random.Random(seed)
    P = [('crate_big', -.95, 0, 0, 2.6, 2.4, 2.2), ('crate', 1.25, -.5, 0, 1.5, 1.4, 1.2)]
    if g.random() < .6:
        P.append(('crate', 1.25, .85, 0, 1.2, 1.1, .9))
    if g.random() < .5:
        P.append(('crate', -1.2, .2, 10, 1.4, 1.4, 1.1, 2.2))
    return P, 4.1, 2.8, 2.2


# islands in the middle of a room: name: pieces, length, width, height of the whole
ISLES = dict(
    eat=lambda i: m_table(4.6), eat_short=lambda i: m_table(2.8), crates=lambda i: m_crates(i),
    cards=lambda i: ([('round_table', 0, 0, 0, 1.4, 1.4, .76)] + [('chair', 1.05 * math.cos(a), 1.05 * math.sin(a), math.degrees(a) + 180, .5, .5, .46) for a in (.4, 2.0, 3.7, 5.2)[:3 + i % 2]], 2.7, 2.7, .8),
    desk=lambda i: ([('desk', .55, 0, 0, .8, 1.7, .78), ('chair', -.45, 0, 0, .5, .5, .46)], 2.0, 1.8, .8),
    desks=lambda i: ([('desk', .43, 0, 0, .8, 1.7, .78), ('chair', -.55, 0, 0, .5, .5, .46), ('desk', 1.27, 0, 180, .8, 1.7, .78), ('chair', 2.25, 0, 180, .5, .5, .46)], 5.1, 1.8, .8),
    bench_lab=lambda i: ([('workbench', 0, 0, 0, 3.6, 1.1, .95), ('stool', -.8, -.95, 0, .4, .4, .5), ('stool', .7, .95, 0, .4, .4, .5)], 3.6, 2.4, .95),
    lab=lambda i: ([('lab_table', 0, 0, 0, 4.2, 1.2, .95), ('stool', -1.1, -.95, 0, .4, .4, .5), ('stool', 1.0, -.95, 0, .4, .4, .5)], 4.2, 2.4, .95),
    shelves=lambda i: ([('shelf', -1.85, 0, 0, 3.6, .7, 2.4), ('shelf', 1.85, 0, 0, 3.6, .7, 2.4)], 7.3, .7, 2.4), shelf=lambda i: ([('shelf', 0, 0, 0, 3.6, .7, 2.4)], 3.6, .7, 2.4),
    books=lambda i: ([('bookcase', -1.35, .27, 180, 2.6, .5, 2.7), ('bookcase', 1.35, .27, 180, 2.6, .5, 2.7), ('bookcase', -1.35, -.27, 0, 2.6, .5, 2.7), ('bookcase', 1.35, -.27, 0, 2.6, .5, 2.7)], 5.3, 1.04, 2.7),
    lounge=lambda i: ([('sofa', 0, 1.35, 0, 2.6, 1.0, .46), ('low_table', 0, 0, 0, 1.4, .7, .42), ('sofa', 0, -1.35, 180, 2.6, 1.0, .46)], 2.6, 3.7, .5),
    chairs=lambda i: ([('armchair', -1.1, .3, 0, .9, .9, .46), ('low_table', 0, 0, 90, .8, .8, .5), ('armchair', 1.1, -.2, 180, .9, .9, .46)], 3.1, 1.6, .5),
    benches=lambda i: ([('bench', -.6 * 0, 0, 90, 3.4, .4, .46)], .4, 3.4, .46), rack=lambda i: ([('weapon_rack', 0, 0, 0, 4.6, .9, 2.0)], 4.6, .9, 2.0), shells=lambda i: ([('shell_rack', 0, 0, 0, 3.8, .9, 2.0)], 3.8, .9, 2.0),
    lockers=lambda i: ([('locker_row', 0, 0, 0, 4.4, .9, 2.0)], 4.4, .9, 2.0), locker_bench=lambda i: ([('locker_row', 0, .65, 0, 4.4, .6, 2.0), ('bench', 0, -.55, 0, 4.0, .4, .46)], 4.4, 2.0, 2.0),
    bed=lambda i: ([('bed', 0, 0, 0, 2.0, 1.0, .55), ('drawers', -.75, .85, 90, .5, .5, .6)], 2.0, 2.3, .6),
    lines=lambda i: ([('clothes_line', 0, 0, 0, 8, .5, 2.1)], 8, .5, 2.1), drum=lambda i: ([('drum', 0, 0, 0, 2.0, 2.0, 1.7)], 2, 2, 1.7), cable=lambda i: ([('cable_drum', 0, 0, 0, 2.6, 2.0, 2.6)], 2.6, 2.0, 2.6),
    pump=lambda i: ([('pump_block', 0, 0, 0, 3.4, 2.4, 1.9)], 3.4, 2.4, 1.9), generator=lambda i: ([('generator', 0, 0, 0, 3.4, 2.0, 2.3)], 3.4, 2.0, 2.3),
    column=lambda i: ([('column', 0, 0, 0, .8, .8, 5)], .8, .8, 5), case=lambda i: ([('case', 0, 0, 0, 2.4, 1.0, 1.1)], 2.4, 1.0, 1.1), map=lambda i: ([('map_table', 0, 0, 0, 3.4, 2.0, .95)], 3.4, 2.0, .95),
    speeder=lambda i: ([('speeder_cradle', 0, 0, 0, 5.2, 2.6, 1.9)], 5.2, 2.6, 1.9), palm=lambda i: ([('palm', 0, 0, 0, 1.2, 1.2, 3.2)], 1.2, 1.2, 3.2), planter=lambda i: ([('planter', 0, 0, 0, 3.6, 1.1, .8)], 3.6, 1.1, .8),
    deck=lambda i: ([('deck_chair', 0, -.6, 0, 1.8, .7, .5), ('deck_chair', 0, .6, 0, 1.8, .7, .5)], 1.8, 1.9, .5), sandbags=lambda i: ([('sandbags', 0, 0, 0, 4, 1.2, 1.1)], 4, 1.2, 1.1), dummy=lambda i: ([('dummy', 0, 0, 0, .8, .8, 1.9)], .8, .8, 1.9),
    trolley=lambda i: ([('trolley', 0, 0, 20, 1.4, .7, .95)], 1.5, 1.2, .95), files=lambda i: ([('files', 0, 0, 0, 6, .9, 2.6)], 6, .9, 2.6), lamp=lambda i: ([('lamp_stand', 0, 0, 0, .5, .5, 1.9)], .5, .5, 1.9),
    orange=lambda i: ([('orange_tree', 0, 0, 0, 1.3, 1.3, 3.3)], 1.3, 1.3, 3.3), statue=lambda i: ([('armour', 0, 0, 0, .9, .9, 2.4)], .9, .9, 2.4))


def rows_(r, what, n, yaw=0, gx=1.6, gy=1.6, box=None):
    """islands in straight rows: the grid is moved about until as many as possible find room; at most n of them"""
    b = box or rooms[r]['box']
    P, L, W, H = ISLES[what](0)
    if H > rooms[r]['h']:
        return 0
    l, w = (L, W) if yaw % 180 == 0 else (W, L)
    best = []
    dx, dy = l + gx, w + gy
    for i in range(6):
        for j in range(6):
            S = []
            y = b[1] + w / 2 + WAY + dy * j / 6
            while y < b[3] - w / 2:
                x = b[0] + l / 2 + WAY + dx * i / 6
                while x < b[2] - l / 2:
                    if m_free(r, x, y, yaw, L, W, H):
                        S.append((x, y))
                    x += dx
                y += dy
            if len(S) > len(best):
                best = S
    if len(best) > n:                                                         # spread over the room
        best = [best[int(i * len(best) / n)] for i in range(n)]
    done = 0
    for i, (x, y) in enumerate(best):
        if m_free(r, x, y, yaw, L, W, H):
            P, *_ = ISLES[what](i + len(r))
            m_put(r, P, x, y, yaw, L, W, H)
            done += 1
    return done


def nodes_(r, step=4.2):
    """columns where the arches of a wide room come down in the middle"""
    q = rooms[r]
    x0, y0, x1, y1 = q['box']
    lx, ly = x1 - x0, y1 - y0
    al = lx >= ly or bool(q.get('up'))
    span = ly if al else lx
    if span <= 30:
        return 0
    step = 6.0 if q['h'] > 7.5 else step
    n, done = max(1, int(math.floor((lx if al else ly) / step + .5))), 0
    for i in range(1, n):
        for j in (1, 2):
            t, v = (x0 + lx * i / n if al else y0 + ly * i / n), (y0 if al else x0) + .12 + (span - .24) * j / 3
            x, y = (t, v) if al else (v, t)
            s = .8 if q['h'] < 7 else 1.2
            if m_free(r, x, y, 0, s, s, q['h']):
                m_put(r, [('column', 0, 0, 0, s, s, q['h'] - .05)], x, y, 0, s, s, q['h'])
                done += 1
    return done


MORE = dict(
    hold=[(wall_, 'crates gas_bottles workbench rope_coils barrels switchboard', 14, 1), (rows_, 'crates', 4, 90), (rows_, 'trolley', 2)],
    cargo=[(nodes_,), (rows_, 'crates', 14), (wall_, 'crates sacks barrels rope_coils', 16, 2)],
    supply=[(rows_, 'shelf', 6), (wall_, 'shelf sacks barrels crates', 9, 1)],
    ammo=[(rows_, 'shells', 5), (wall_, 'shell_rack crates', 8, 1)],
    vehicles=[(rows_, 'speeder', 3), (wall_, 'workbench shelf gas_bottles barrels locker_row switchboard rope_coils', 14, 1), (rows_, 'crates', 3), (rows_, 'trolley', 3)],
    engine=[(wall_, 'generator pump_block switchboard gas_bottles workbench barrels', 20, 1), (rows_, 'generator', 4), (rows_, 'trolley', 3)],
    checkpoint=[(wall_, 'bench locker_row files weapon_rack drawers', 6, 1), (rows_, 'desk', 1), (rows_, 'sandbags', 2, 90)],
    gangway=[(wall_, 'crates gas_bottles bench rope_coils barrels', 8, 1)],
    workshop=[(rows_, 'bench_lab', 5), (wall_, 'workbench shelf switchboard gas_bottles barrels generator', 12, 1), (rows_, 'trolley', 3), (rows_, 'pump', 2)],
    armoury=[(rows_, 'rack', 4), (wall_, 'weapon_rack locker_row crates helmets', 9, 1)],
    laundry=[(wall_, 'washtubs shelf sacks stove', 9, 1), (rows_, 'drum', 2), (rows_, 'lines', 2), (rows_, 'trolley', 4)],
    mess=[(nodes_,), (rows_, 'eat', 14), (wall_, 'counter bench barrels sacks helmets', 10, 1), (rows_, 'eat_short', 4)],
    galley=[(wall_, 'counter shelf stove sacks barrels washtubs', 11, 1), (rows_, 'bench_lab', 4), (rows_, 'trolley', 2)],
    cold=[(wall_, 'sacks shelf barrels crates', 8, 1)],
    enginecontrol=[(nodes_,), (wall_, 'switchboard console cabinet switchboard', 10, 1), (rows_, 'desk', 6), (rows_, 'map', 1)],
    kit=[(rows_, 'locker_bench', 5), (wall_, 'helmets locker_row bench', 9, 1)],
    crewhall=[(nodes_,), (rows_, 'cards', 8), (rows_, 'lounge', 4), (wall_, 'bench shelf piano drawers bookcase barrels', 10, 1), (rows_, 'eat_short', 5)],
    drying=[(wall_, 'gas_bottles pump_block barrels shelf switchboard washtubs', 11, 1), (rows_, 'lines', 5), (rows_, 'drum', 4), (rows_, 'trolley', 2)],
    washS=[(wall_, 'washtubs shelf bench cabinet', 12, 1), (rows_, 'drum', 4), (rows_, 'benches', 6)],
    barracksS=[(wall_, 'locker_row bench drawers', 7, 1), (rows_, 'cards', 4), (rows_, 'eat_short', 3), (rows_, 'benches', 4)],
    barracksP=[(wall_, 'locker_row drawers bench', 7, 1), (rows_, 'eat_short', 4), (rows_, 'cards', 3), (rows_, 'benches', 4)],
    drillP=[(wall_, 'weapon_rack bench locker_row helmets', 9, 1), (rows_, 'dummy', 5), (rows_, 'sandbags', 2)],
    gangcrew=[(wall_, 'bench crates helmets drawers barrels', 9, 1)],
    surgery=[(at_, ('surgery_table', 37.4, 10.4, 0, 2.2, .9, .95), ('curtain', 34.6, 11.6, 90, 3.4, .3, 2.0), ('curtain', 37.4, 13.4, 0, 4.0, .3, 2.0), ('lab_table', 32, 20.6, 0, 3.2, .9, .95), ('gas_bottles', 34.6, 17.6, 90, 1.6, .5, 1.7), ('lamp_stand', 29.4, 19.0, 0, .5, .5, 1.9),
                   ('bed', 24.8, 18.0, 0, 2.0, 1.0, .55), ('curtain', 25.2, 16.6, 0, 3.0, .3, 2.0), ('desk', 38.6, 21.4, 180, .8, 1.7, .78), ('chair', 37.6, 21.4, 0, .5, .5, .46)), (wall_, 'cabinet washtubs drawers stretcher', 8, 1), (rows_, 'trolley', 4), (rows_, 'bed', 2)],
    sickbay=[(wall_, 'cabinet stretcher drawers washtubs bench', 10, 1), (rows_, 'bed', 6), (rows_, 'trolley', 4)],
    quarter=[(rows_, 'shelf', 4), (wall_, 'shelf sacks crates helmets', 8, 1)],
    training=[(rows_, 'benches', 10), (wall_, 'case bookcase bench weapon_rack', 9, 1), (rows_, 'case', 3)],
    gangworks=[(wall_, 'bench drawers planter files', 9, 1)],
    post4=[(wall_, 'weapon_rack locker_row bench', 4, 1)],
    comms=[(rows_, 'desks', 6), (wall_, 'switchboard console files switchboard', 13, 1), (rows_, 'map', 1)],
    records=[(rows_, 'files', 7), (wall_, 'files bookcase drawers', 9, 1), (rows_, 'desk', 5)],
    laboratory=[(rows_, 'lab', 5), (wall_, 'cabinet workbench switchboard gas_bottles', 9, 1), (rows_, 'trolley', 3)],
    testroom=[(wall_, 'cabinet switchboard console gas_bottles', 6, 1), (rows_, 'trolley', 1)],
    drawing=[(wall_, 'plan_chest bookcase cabinet', 8, 1), (rows_, 'desk', 3)],
    machines=[(wall_, 'switchboard gas_bottles workbench barrels', 7, 1), (rows_, 'generator', 1), (rows_, 'pump', 1)],
    pump=[(nodes_,), (wall_, 'pump_block switchboard gas_bottles barrels workbench', 12, 1), (rows_, 'pump', 6), (rows_, 'generator', 2)],
    spares=[(rows_, 'shelf', 6), (wall_, 'shelf crates rope_coils workbench', 10, 1), (rows_, 'crates', 4)],
    inner=[(wall_, 'armour bench bust palm', 8, 1), (rows_, 'statue', 2), (rows_, 'desk', 1)],
    gangofficers=[(wall_, 'bust drawers palm sofa', 9, 1)],
    wardroom=[(rows_, 'cards', 6), (rows_, 'lounge', 3), (wall_, 'cabinet piano sofa drawers bust palm', 11, 1), (rows_, 'chairs', 3)],
    intel=[(rows_, 'desks', 4), (wall_, 'files bookcase plan_chest cabinet', 11, 1), (rows_, 'map', 2), (rows_, 'desk', 3)],
    cabins=[(wall_, 'drawers bookcase armchair', 10, 1), (rows_, 'chairs', 4), (rows_, 'lamp', 4)],
    promenade=[(nodes_,), (rows_, 'deck', 10), (rows_, 'planter', 6, 90), (wall_, 'palm sofa palm planter', 14, 1), (rows_, 'cards', 5), (rows_, 'palm', 6)],
    research=[(rows_, 'lab', 6), (wall_, 'cabinet switchboard workbench files gas_bottles', 14, 1), (rows_, 'desks', 3), (rows_, 'trolley', 4), (rows_, 'generator', 1)],
    anteroom=[],
    archive=[(wall_, 'files plan_chest', 4, 1)],
    bindery=[(wall_, 'shelf plan_chest workbench', 5, 1), (rows_, 'bench_lab', 1)],
    pantry=[(wall_, 'cabinet drawers counter barrels', 8, 1), (rows_, 'bench_lab', 2), (rows_, 'trolley', 2)],
    command=[(at_, ('helm', 101.2, -5.2, 0, 1.0, 2.2, 2.3), ('helm', 101.2, 5.2, 0, 1.0, 2.2, 2.3), ('console', 93.6, -5.6, 0, .8, 3.6, 1.25), ('console', 93.6, 5.6, 0, .8, 3.6, 1.25), ('console', 99.0, -11.6, 0, .8, 3.6, 1.25), ('console', 99.0, 11.6, 0, .8, 3.6, 1.25)), (wall_, 'switchboard console armour plan_chest', 14, 1), (rows_, 'desk', 6), (rows_, 'map', 1)],
    chart=[(wall_, 'plan_chest bookcase cabinet bust', 8, 1), (rows_, 'map', 2), (rows_, 'desk', 3), (rows_, 'lamp', 2)],
    gangcommand=[(wall_, 'armour drawers bust', 5, 1)],
    cabin=[(wall_, 'bookcase drawers armchair cabinet', 6, 1), (rows_, 'chairs', 1), (rows_, 'lounge', 1), (rows_, 'lamp', 2)],
    cipher=[(rows_, 'desk', 5), (wall_, 'files console switchboard cabinet', 8, 1)],
    gallery=[(wall_, 'armour case bust bench', 12, 1), (rows_, 'case', 3), (rows_, 'statue', 3)],
    towerfoot=[(wall_, 'rope_coils crates locker_row barrels bench', 9, 1), (rows_, 'crates', 2)],
    dome=[(rows_, 'chairs', 3), (rows_, 'palm', 2)],
    smithy=[(wall_, 'workbench barrels gas_bottles crates shelf', 12, 1), (rows_, 'bench_lab', 3), (rows_, 'pump', 1), (rows_, 'crates', 3)],
    cable=[(rows_, 'cable', 7), (wall_, 'rope_coils cable_drum barrels', 9, 1)],
    chapel=[(rows_, 'benches', 8, 0, 1.0, 1.6), (wall_, 'armour bust bench', 8, 1), (rows_, 'lamp', 4)],
    trophy=[(wall_, 'armour bust case', 14, 1), (rows_, 'statue', 6), (rows_, 'case', 5), (rows_, 'cards', 2)],
    listening=[(rows_, 'desks', 5), (wall_, 'switchboard files console bookcase', 13, 1), (rows_, 'chairs', 2)],
    library=[(wall_, 'bookcase', 12, 2), (rows_, 'books', 4), (rows_, 'chairs', 3), (rows_, 'lamp', 2)],
    smoking=[(rows_, 'cards', 4), (rows_, 'chairs', 4), (wall_, 'sofa bookcase palm drawers', 9, 1), (rows_, 'lamp', 3)],
    portraits=[(wall_, 'bust bench', 4, 1)],
    guests=[(wall_, 'drawers bookcase armchair cabinet', 14, 1), (rows_, 'chairs', 5), (rows_, 'lamp', 5), (rows_, 'palm', 3)],
    adjutant=[(rows_, 'desk', 7), (wall_, 'files cabinet plan_chest bookcase', 9, 1)],
    garden=[(rows_, 'orange', 7), (rows_, 'planter', 7), (wall_, 'bench planter', 10, 1), (rows_, 'chairs', 3)],
    tanks=[(wall_, 'pump_block switchboard barrels gas_bottles', 10, 1), (rows_, 'pump', 2)],
    ribwalk=[(wall_, 'crates rope_coils barrels', 12, 1), (rows_, 'crates', 3)],
    roof=[],
)
# A second round for the rooms whose middle was still bare floor. It runs after the first, so nothing that stood already moves.
ISLES.update(
    ring=lambda i: ([('boxing_ring', 0, 0, 0, 5.4, 5.4, .95), ('stool', -2.95, 2.0, 0, .4, .4, .5)], 6.4, 5.4, .95),
    horse=lambda i: ([('vault_horse', 0, 0, 0, 1.8, .6, 1.3)], 2.6, .8, 1.3),
    anvil=lambda i: ([('anvil', 0, 0, 0, 1.0, .7, .95), ('barrels', .1, 1.05, 0, .9, .7, .95)], 1.4, 2.2, .95),
    draw=lambda i: ([('drawing_table', 0, 0, 0, 1.0, 2.0, 1.2), ('stool', -.85, 0, 0, .4, .4, .5)], 1.9, 2.0, 1.2),
    ward=lambda i: ([('bed', 0, 0, 0, 2.0, 1.0, .55), ('drawers', -.75, .85, 90, .5, .5, .6), ('curtain', 0, -.95, 0, 2.6, .1, 2.0)], 2.6, 2.6, 2.0),
    office=lambda i: ([('files', 0, 1.55, 180, 4.4, .7, 2.2), ('desk', -1.0, 0, 90, .8, 1.7, .78), ('chair', -1.0, -1.0, 90, .5, .5, .46), ('desk', 1.1, 0, 90, .8, 1.7, .78), ('chair', 1.1, -1.0, 90, .5, .5, .46)], 4.4, 3.8, 2.2),
    radio=lambda i: ([('console', .5, 0, 0, .8, 3.0, 1.25), ('stool', -.6, -.7, 0, .4, .4, .5), ('stool', -.6, .7, 0, .4, .4, .5)], 2.1, 3.0, 1.25),
    globe=lambda i: ([('globe', 0, 0, 0, 1.4, 1.4, 1.6)], 1.4, 1.4, 1.6), winch=lambda i: ([('winch', 0, 0, 0, 3.0, 2.4, 1.3)], 3.0, 2.4, 1.3))
FULLER = dict(
    towerfoot=[(rows_, 'winch', 2), (rows_, 'cable', 2), (rows_, 'generator', 2), (rows_, 'bench_lab', 2), (rows_, 'crates', 3)],
    drillP=[(rows_, 'ring', 1), (rows_, 'horse', 4), (rows_, 'dummy', 4), (rows_, 'benches', 5), (rows_, 'rack', 1)],
    command=[(rows_, 'radio', 6, 0, 1.6, 1.6, (62, -20, 84, 20)), (rows_, 'desks', 3, 0, 1.6, 1.6, (62, -20, 84, 20)), (rows_, 'map', 1, 90, 1.6, 1.6, (62, -20, 84, 20))],
    inner=[(rows_, 'case', 2, 90), (rows_, 'statue', 4)],
    anteroom=[(wall_, 'armour bench', 4, 1), (rows_, 'desk', 1), (rows_, 'lamp', 2)],
    hold=[(rows_, 'winch', 1), (rows_, 'crates', 4), (rows_, 'sandbags', 3), (rows_, 'speeder', 1)],
    testroom=[(rows_, 'radio', 2), (rows_, 'trolley', 2)],
    listening=[(rows_, 'radio', 6), (rows_, 'office', 3), (rows_, 'map', 1), (rows_, 'chairs', 2), (rows_, 'lamp', 4)],
    engine=[(rows_, 'pump', 6), (rows_, 'bench_lab', 5), (rows_, 'crates', 4), (rows_, 'drum', 4), (rows_, 'trolley', 4)],
    research=[(rows_, 'lab', 5), (rows_, 'office', 3), (rows_, 'bench_lab', 3), (rows_, 'pump', 1)],
    sickbay=[(rows_, 'ward', 8), (rows_, 'desk', 2), (rows_, 'eat_short', 1), (rows_, 'trolley', 3)],
    gallery=[(rows_, 'case', 5), (rows_, 'statue', 4), (rows_, 'palm', 4), (rows_, 'benches', 4)],
    enginecontrol=[(rows_, 'radio', 5), (rows_, 'office', 2), (rows_, 'map', 1)],
    comms=[(rows_, 'radio', 4), (rows_, 'office', 3), (rows_, 'lamp', 3)],
    guests=[(rows_, 'lounge', 3), (rows_, 'cards', 2), (rows_, 'planter', 3)],
    drawing=[(rows_, 'draw', 8), (rows_, 'map', 1), (rows_, 'office', 1)],
    chart=[(rows_, 'globe', 2), (rows_, 'draw', 3), (rows_, 'office', 1), (rows_, 'chairs', 2)],
    smithy=[(rows_, 'anvil', 5), (rows_, 'bench_lab', 2), (rows_, 'drum', 1), (rows_, 'trolley', 2)],
    trophy=[(rows_, 'case', 5), (rows_, 'chairs', 3), (rows_, 'palm', 4)],
    machines=[(rows_, 'bench_lab', 2), (rows_, 'trolley', 2)],
    intel=[(rows_, 'office', 3), (rows_, 'lamp', 3)],
    crewhall=[(rows_, 'lounge', 3), (rows_, 'cards', 3), (rows_, 'benches', 4)],
    cabins=[(rows_, 'lounge', 3), (rows_, 'desk', 3), (rows_, 'palm', 2)],
    laboratory=[(rows_, 'lab', 3), (rows_, 'office', 1), (rows_, 'trolley', 2)],
    workshop=[(rows_, 'bench_lab', 3), (rows_, 'crates', 2)],
    spares=[(rows_, 'shelf', 5), (rows_, 'trolley', 3)],
    barracksS=[(rows_, 'cards', 3), (rows_, 'benches', 5)],
    dome=[(rows_, 'palm', 3), (rows_, 'globe', 1)],
    pantry=[(rows_, 'eat_short', 1), (rows_, 'trolley', 1)],
)
# A third round: pieces of their own for the rooms that were still bare or too like each other (inside_third.py)
BACK.update(tube_rack=(2.4, .6, 2.0, 'y'), shower_row=(4.5, 1.2, 2.4, 'y'), towel_rack=(1.8, .5, 1.5, 'y'), kit_pile=(2.4, 1.0, 1.0, 'y'), valve_tree=(2.6, 1.0, 2.4, 'y'), wall_bars=(3.0, 1.2, 2.8, 'y'), ice_stack=(2.4, 1.3, 1.2, 'y'),
            easel=(.9, 1.0, 1.9, '-x'), gun_frame=(2.2, 1.6, 1.2, 'y'))
ISLES.update(
    read=lambda i: ([('reading_desk', .4, 0, 0, .9, 2.0, .78), ('chair', -.5, 0, 0, .5, .5, .46)], 1.9, 2.0, .8),
    tubes=lambda i: ([('tube_rack', 0, -.31, 0, 2.4, .6, 2.0), ('tube_rack', 0, .31, 180, 2.4, .6, 2.0)], 2.4, 1.24, 2.0),
    easel=lambda i: ([('easel', 0, 0, 0, .9, 1.0, 1.9)], .9, 1.0, 1.9),
    ice=lambda i: ([('ice_stack', 0, 0, 0, 2.4, 1.4, (1.3, .9)[i % 2])], 2.4, 1.4, 1.3),
    tunnel=lambda i: ([('wind_tunnel', 0, 0, 0, 7.0, 3.0, 3.3)], 7.0, 3.0, 3.3),
    towels=lambda i: ([('towel_rack', 0, 0, 0, 1.8, .5, 1.5)], 1.8, .5, 1.5),
    kit=lambda i: ([('kit_pile', 0, -.52, 0, 2.4, 1.0, 1.0), ('kit_pile', 0, .52, 180, 2.4, 1.0, 1.0)], 2.4, 2.08, 1.0),
    valves=lambda i: ([('valve_tree', 0, 0, 0, 3.2, 1.0, 2.4)], 3.2, 1.0, 2.4),
    frame=lambda i: ([('gun_frame', 0, 0, 0, 2.2, 1.6, 1.2)], 2.2, 1.6, 1.2),
    showers=lambda i: ([('shower_row', 0, -.62, 0, 5.5, 1.2, 2.4), ('shower_row', 0, .62, 180, 5.5, 1.2, 2.4)], 5.5, 2.48, 2.4))


def isle_(r, what, *at):
    """islands where I want them"""
    n = 0
    for x, y, yaw in at:
        P, L, W, H = ISLES[what](n)
        if m_free(r, x, y, yaw, L, W, H):
            m_put(r, P, x, y, yaw, L, W, H)
            n += 1
        else:
            print('no room for', what, r, x, y)
    return n


THIRD = dict(
    archive=[(at_, ('dragon_mock', -32.0, 5.0, 0, 5.0, 1.6, 1.9)), (isle_, 'read', (-34.0, -5.2, 90), (-30.0, -5.2, 90)), (isle_, 'tubes', (-37.7, 2.0, 90), (-37.7, -2.0, 90)), (isle_, 'easel', (-27.4, 4.6, 150), (-27.4, -3.6, 210), (-27.2, 3.4, 150), (-27.2, -2.6, 210)), (rows_, 'easel', 1), (wall_, 'tube_rack', 3), (rows_, 'lamp', 4)],
    anteroom=[(wall_, 'easel tube_rack', 2)],
    testroom=[(rows_, 'tunnel', 1), (rows_, 'easel', 2)],
    cold=[(rows_, 'ice', 5), (rows_, 'eat_short', 1), (rows_, 'trolley', 2)],
    armoury=[(rows_, 'frame', 4), (rows_, 'shells', 3), (rows_, 'bench_lab', 2), (rows_, 'trolley', 2)],
    washS=[(rows_, 'showers', 3), (wall_, 'shower_row', 2), (rows_, 'towels', 5)],
    laundry=[(wall_, 'towel_rack', 2)],
    kit=[(rows_, 'kit', 4), (wall_, 'kit_pile', 2)],
    training=[(rows_, 'ring', 1), (rows_, 'horse', 3), (rows_, 'dummy', 4), (wall_, 'wall_bars', 5), (rows_, 'easel', 2)],
    drillP=[(wall_, 'wall_bars', 4)],
    records=[(rows_, 'read', 5), (rows_, 'tubes', 3), (rows_, 'trolley', 2), (rows_, 'lamp', 3)],
    drawing=[(wall_, 'tube_rack', 3), (rows_, 'easel', 4)],
    chart=[(wall_, 'tube_rack', 2), (rows_, 'read', 1)],
    bindery=[(rows_, 'read', 1)],
    cipher=[(rows_, 'read', 2), (wall_, 'tube_rack', 1)],
    pump=[(wall_, 'valve_tree', 5), (rows_, 'valves', 6), (rows_, 'bench_lab', 2), (rows_, 'crates', 2)],
    tanks=[(wall_, 'valve_tree', 3), (rows_, 'valves', 3), (rows_, 'trolley', 2)],
    engine=[(wall_, 'valve_tree', 4), (rows_, 'valves', 5)],
    gangworks=[(wall_, 'valve_tree easel tube_rack trolley', 5)],
    gangcrew=[(wall_, 'towel_rack kit_pile bench', 4)],
    gangofficers=[(wall_, 'bust palm', 3)],
    portraits=[(wall_, 'palm lamp_stand', 3)],
    post4=[(wall_, 'valve_tree easel', 2)],
    cable=[(rows_, 'winch', 2), (rows_, 'bench_lab', 1), (rows_, 'trolley', 2)],
    drying=[(wall_, 'towel_rack', 3), (rows_, 'towels', 3), (rows_, 'lines', 3)],
    vehicles=[(rows_, 'bench_lab', 3), (rows_, 'frame', 2), (rows_, 'generator', 1)],
    spares=[(rows_, 'crates', 2), (rows_, 'bench_lab', 2)],
    laboratory=[(rows_, 'easel', 3)],
    research=[(rows_, 'easel', 3), (rows_, 'tubes', 2)],
    intel=[(rows_, 'easel', 2)],
    quarter=[(wall_, 'kit_pile', 2)],
)
m_said = {}
for m_room, m_todo in MORE.items():
    m_said[m_room] = [f(m_room, *a) for f, *a in m_todo]
for m_room, m_todo in FULLER.items():
    m_said[m_room] = m_said.get(m_room, []) + ['+'] + [f(m_room, *a) for f, *a in m_todo]
for m_room, m_todo in THIRD.items():
    m_said[m_room] = m_said.get(m_room, []) + ['++'] + [f(m_room, *a) for f, *a in m_todo]
print('more furniture: %d pieces; %s' % (len(props), ' '.join('%s %s' % (k, '/'.join(map(str, v))) for k, v in m_said.items() if v)))
