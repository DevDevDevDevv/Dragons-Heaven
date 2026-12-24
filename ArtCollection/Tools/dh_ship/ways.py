"""The ways through the station and the ship on paper: can somebody who crouches and waits for the right moment get through unseen?
The rounds of the crew, the cameras, the light cones and the rule of sight are those of the game (DHStealth.cpp, DHStationWatch.cpp).
For each way the best timing is looked for; then, for that walk, who got how sure of her (0.22 he looks up, 0.6 he comes to see, 1 the alarm) and where.
Run: python ways.py [way ...]            ways of the station (cargo pipe gap gate front) by day and by night, ways of the ship (main engineers starboard above ...)
Nothing here knows takedowns, noise or hiding places: a way that comes out at 1 may still be open to whoever uses them."""
import functools, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
load = lambda n: json.load(open(os.path.join(DATA, n), encoding='utf-8'))
PLAN, SOLID = load('airship.json'), load('airship_solid.json')
DT, STEP, CELL = .5, 1., 4.
# how much somebody busy sees of what goes on around him (UDHShipCrew::Mind), and how far one sees at the station and aboard (UDHShipCrew::Wake), metres
MIND = dict(Sleep=.1, Write=.45, Eat=.55, Sit=.6, Work=.55, Crank=.55, Tally=.55, Carry=.55, Drill=.5, Spar=.5, Talk=.75)
FAR = dict(station=42., ship=30.)
KIND = {k: i for i, k in enumerate(SOLID['kinds'])}


class Walls:
    def __init__(self, groups, doors=()):
        self.g, self.wide = {}, []
        for n in groups:
            for b in SOLID['groups'][n]:
                x, y, z, l, w, h, pitch, yaw, kind = b[:9]
                if kind in (KIND['glass'], KIND['mark'], KIND['rail']) or (len(b) > 9 and b[9]) or abs(pitch) > 1 or kind == KIND['shaft']:
                    continue
                self.add((x, y, z, l / 2, w / 2, h / 2, math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), None))
        for d in doors:
            a, b = d['from'], d['to']
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2])
            l, w = (.08, d['w'] / 2) if d['along'] == 'x' else (d['w'] / 2, .08)
            self.add((m[0], m[1], m[2] + d['h'] / 2, l, w, d['h'] / 2, 1., 0., m))

    def add(self, b):
        r = math.hypot(b[3], b[4])
        if r > 30:
            self.wide.append(b)
            return
        for i in range(int((b[0] - r) // CELL), int((b[0] + r) // CELL) + 1):
            for j in range(int((b[1] - r) // CELL), int((b[1] + r) // CELL) + 1):
                self.g.setdefault((i, j), []).append(b)

    def shut(self, a, b, her):
        """something stands between a and b; a door does not while she or the other one is at it"""
        d = [b[i] - a[i] for i in range(3)]
        n = int(math.hypot(d[0], d[1]) // (CELL / 2)) + 1
        seen, cells = set(), []
        for q in range(n + 1):
            c = (int((a[0] + d[0] * q / n) // CELL), int((a[1] + d[1] * q / n) // CELL))
            if c not in cells:
                cells.append(c)
        for box in [b_ for c in cells for b_ in self.g.get(c, ())] + self.wide:
            if id(box) in seen:
                continue
            seen.add(id(box))
            x, y, z, l, w, h, c, s, door = box
            if door and (math.dist(door[:2], her[:2]) < 2.4 and abs(door[2] - her[2]) < 2 or math.dist(door[:2], a[:2]) < 2 and abs(door[2] - a[2]) < 2):
                continue
            ox, oy = a[0] - x, a[1] - y
            t0, t1 = 0., 1.
            for q, e, k in ((ox * c + oy * s, d[0] * c + d[1] * s, l), (-ox * s + oy * c, -d[0] * s + d[1] * c, w), (a[2] - z, d[2], h)):
                if abs(e) < 1e-9:
                    if abs(q) > k:
                        break
                    continue
                u0, u1 = (-k - q) / e, (k - q) / e
                if u0 > u1:
                    u0, u1 = u1, u0
                t0, t1 = max(t0, u0), min(t1, u1)
                if t0 > t1:
                    break
            else:
                return True
        return False


def cut(pts, step):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(round(math.dist(a, b) / step), 1)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        out += [(*(a[k] + (b[k] - a[k]) * i / n for k in range(3)), yaw) for i in range(n)]
    return out + [(*pts[-1], out[-1][3] if out else 0)]


def walk(m, places, secs, r):
    """where one of the crew is, twice a second"""
    tour, out, i = m['tour'], [], r.randrange(len(m['tour']))
    while len(out) < secs / DT:
        a = tour[i]
        p = places[a['place']]
        out += [(*p['at'], round(p['yaw'] / 5) * 5, MIND.get(a['duty'], 1.))] * max(int(r.uniform(*a['secs']) / DT), 1)
        if len(tour) > 1:
            n = tour[(i + 1) % len(tour)]
            way = [w if len(w) > 2 else [*w, p['at'][2]] for w in n.get('way', [])]
            out += [(round(x * 2) / 2, round(y * 2) / 2, round(z, 1), round(a_ / 10) * 10, 1.) for x, y, z, a_ in cut([p['at'], *way, places[n['place']]['at']], 1.4 * DT)]
        i = (i + 1) % len(tour)
    return out


def best(points, places, crew, walls, light, seed, cameras=(), lamps=(), low=.5, longest=360., sees=FAR['ship']):
    """light: a function of her place. Returns seconds and the three who came nearest to being sure"""
    r = random.Random(seed)
    her = cut([p if len(p) > 2 else [*p, 0.] for p in points], STEP)
    N, T = len(her), int(longest / DT)
    bright = [light(p) for p in her]
    G = []
    for m in crew:
        if m.get('with'):                                   # who goes with another sees what he sees
            continue
        sight = sees * (.45 + .55 * low)
        way = walk(m, places, longest + 5, r)
        spots = {w[:3] for w in way}

        @functools.lru_cache(None)
        def f(gx, gy, gz, yaw, mind, i, sight=sight):
            hx, hy, hz, _ = her[i]
            far, dx, dy = sight * mind * (.22 + .78 * bright[i]), hx - gx, hy - gy
            D = math.sqrt(dx * dx + dy * dy + (hz - gz) ** 2)
            if D >= far:
                return 0.
            ang = abs((math.degrees(math.atan2(dy, dx)) - yaw + 180) % 360 - 180)
            if ang >= 78:
                return 0.
            before = 1. if ang < 38 else 1 - .78 * (ang - 38) / 40
            share = sum(not walls.shut((gx, gy, gz + 1.6), (hx, hy, hz + q), (hx, hy, hz)) for q in (1.05, .63, .3)) / 3.
            if not share:
                return 0.
            close = (1 - min(max((D - 1.5) / max(far - 1.5, .01), 0), 1)) ** 2
            return (.16 + 3.24 * close) * before * (.35 + .65 * share) * (.5 + .5 * bright[i])
        near = [i for i in range(1, N - 1) if any(abs(s[2] - her[i][2]) < 14 and math.dist(s, her[i][:3]) < sight * (.22 + .78 * bright[i]) for s in spots)]
        if near:
            G.append((m['id'], f, way, near))
    for c in cameras:
        ph = r.uniform(0, 9)
        way = [(round((c['yaw'] + max(-1, min(1, 1.25 * math.sin((t * DT + ph) * 2 * math.pi / c['secs']))) * c['arc'] / 2) / 4) * 4,) for t in range(T)]
        share = functools.lru_cache(None)(lambda i, c=c: sum(not walls.shut(tuple(c['at']), (*her[i][:2], z), her[i]) for z in (1.05, .63, .3)) / 3.)

        def f(yaw, i, c=c, share=share):
            dx, dy = her[i][0] - c['at'][0], her[i][1] - c['at'][1]
            D = math.hypot(dx, dy)
            if D > c['range'] or abs((math.degrees(math.atan2(dy, dx)) - yaw + 180) % 360 - 180) > 27:
                return 0.
            return share(i) / 1.5 * (1 - .65 * D / c['range']) * min(max(bright[i] * 1.4, .35), 1) * low if share(i) > .3 else 0.
        G.append((c['id'], f, way, [i for i in range(1, N - 1) if math.dist(her[i][:2], c['at'][:2]) < c['range']]))
    for c in lamps:
        ps = [tuple(p) for p in c['path']]
        ls = [math.dist(a, b) for a, b in zip(ps, ps[1:] + ps[:1])]
        way, ph = [], r.uniform(0, sum(ls))
        for t in range(T):
            q, k = (ph + t * DT * sum(ls) / c['secs']) % sum(ls), 0
            while q > ls[k]:
                q, k = q - ls[k], k + 1
            a, b = ps[k], ps[(k + 1) % len(ps)]
            way.append((a[0] + (b[0] - a[0]) * q / ls[k], a[1] + (b[1] - a[1]) * q / ls[k]))
        G.append((c['id'], lambda x, y, i, c=c: .65 / .55 if math.hypot(her[i][0] - x, her[i][1] - y) < c['r'] else 0., way, [i for i in range(1, N - 1) if any(math.dist(her[i][:2], p) < 90 for p in ps)]))
    INF = 1e9
    cost, back = [0.] + [INF] * (N - 1), []
    for t in range(T):
        see = [0.] * N
        for _, f, way, near in G:
            for i in near:
                see[i] += f(*way[t], i)
        new, b = [INF] * N, [0] * N
        for i in range(N):                                   # waiting costs a very little, being seen while still less than in motion
            s = see[i] * DT
            for j, c in ((i, cost[i] + s * .7), (i - 1, cost[i - 1] + s if i else INF), (i + 1, cost[i + 1] + s if i < N - 1 else INF)):
                if c + 1e-4 < new[i]:
                    new[i], b[i] = c + 1e-4, j
        cost = new
        back.append(b)
        if t % 20 == 0 and cost[-1] < .02 + t * 1e-4:
            break
    if cost[-1] >= INF:
        return None
    path, i = [], N - 1
    for t in range(len(back) - 1, -1, -1):
        path.append(i)
        i = back[t][i]
    path.reverse()
    who = {}
    for n, f, way, near in G:
        near, meter, unseen = set(near), 0., 9.
        for t, i in enumerate(path):
            q = f(*way[t], i) * (.7 if t and path[t - 1] == i else 1.) if i in near else 0.
            if q:
                meter, unseen = min(meter + q * DT, 1.), 0.
            else:
                unseen += DT
                meter = max(meter - .09 * DT, 0) if unseen > 1.5 else meter
            if meter > who.get(n, (0,))[0]:
                who[n] = (meter, tuple(round(v) for v in her[i][:3]))
    arrive = next((t for t, i in enumerate(path) if i == N - 1), len(path)) * DT
    return arrive, sorted(((v[0], k, v[1]) for k, v in who.items()), reverse=True)[:5]


def aboard():
    """all that is needed for the ship: places, walls, how bright it is"""
    R = PLAN['rooms']

    def bright(p):
        q = [r['light'] for r in R if r['box'][0] - .6 < p[0] < r['box'][2] + .6 and r['box'][1] - .6 < p[1] < r['box'][3] + .6 and r['z'] - .5 < p[2] < r['z'] + r['h']]
        return min(q) if q else .5
    return {p['id']: p for p in PLAN['places']}, Walls([g for g in SOLID['groups'] if g not in ('Station', 'Gangways', 'Vents')], PLAN['doors']), bright


def part(way, a, b, seeds=3, longest=300.):
    """only from one place of a way to another, for trying things out: part('main', 'drawing.round', 'portraits.mid')"""
    P, w, bright = aboard()
    q = next(r for r in PLAN['routes'] if r['id'] == way)['points']
    i, j = (min(range(len(q)), key=lambda k: math.dist(q[k], P[n]['at'])) for n in (a, b))
    for seed in range(seeds):
        print('%s, %s to %s: %s' % (way, a, b, told(best(q[i:j + 1], P, PLAN['crew'], w, bright, seed, longest=longest))), flush=True)


def told(b):
    return b and '%3.0f s  %s' % (b[0], '  '.join('%.2f %s %s' % q for q in b[1] if q[0] > .1))


if __name__ == '__main__':
    want, seeds = sys.argv[1:], 3
    S = PLAN['station']
    P, w = {p['id']: p for p in S['places']}, Walls(['Station', 'Gangways'])
    for r in S['routes']:
        for name, light in (('day', 1.), ('night', .25)) if not want or r['id'] in want else ():
            for seed in range(seeds):
                print('%-9s %-6s %s' % (r['id'], name, told(best(r['walk'], P, S['crew'], w, lambda p: light, seed, S['cameras'], S['searchlights'] if light < .5 else (), sees=FAR['station']))), flush=True)
    if not want or any(r['id'] in want for r in PLAN['routes']):
        P, w, bright = aboard()
        for r in PLAN['routes']:
            if r['kind'] == 'infiltrate' and not want or r['id'] in want:
                for seed in range(seeds):
                    print('%-9s aboard %s' % (r['id'], told(best(r['points'], P, PLAN['crew'], w, bright, seed, longest=900.))), flush=True)
