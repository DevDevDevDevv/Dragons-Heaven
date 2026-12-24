"""tanks.py : the way of the hover tanks: out of the mouth, once round the ship, and to their places on the apron. Plain Python.
Reads airship.json (the station) and ship.json (the legs), writes ship_tanks.json in metres of the ship. python tanks.py"""
import heapq, json, math, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')) + '/Content/DragonsHeaven/Data/'
st = json.load(open(ROOT + 'airship.json', encoding='utf-8'))['station']
sh = json.load(open(ROOT + 'ship.json', encoding='utf-8'))
W = []
for p in st['props']:
    if p[1] or p[4] > 3.5 or p[8] < .3: continue
    a = math.radians(p[5]); w, d = p[6], p[7]
    W.append((p[2], p[3], (abs(w * math.cos(a)) + abs(d * math.sin(a))) / 2, (abs(w * math.sin(a)) + abs(d * math.cos(a))) / 2))
for b in st['buildings']:
    x0, y0, x1, y1 = b['box']; W.append(((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2))
W += [(l[1], -l[0], 4.5, 6.3) for l in sh['legs']]
HX, HY = st['half']


def clear(x, y):
    return min([math.hypot(max(abs(x - a) - e, 0), max(abs(y - b) - f, 0)) for a, b, e, f in W] + [HX - abs(x), HY - abs(y)])


S = 2.0
C = {}


def room(i, j):
    if (i, j) not in C: C[i, j] = clear(i * S, j * S)
    return C[i, j]


def way(a, b, need=5.2):
    a, b = [min(((i, j) for i in range(round(q[0] / S) - 9, round(q[0] / S) + 10) for j in range(round(q[1] / S) - 9, round(q[1] / S) + 10) if room(i, j) >= need), key=lambda n: math.dist(n, (q[0] / S, q[1] / S))) for q in (a, b)]
    H = [(0, a, None, None)]; seen = {}
    while H:
        f, n, prev, dr = heapq.heappop(H)
        if n in seen: continue
        seen[n] = prev
        if n == b: break
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                m = (n[0] + dx, n[1] + dy)
                if (dx, dy) == (0, 0) or m in seen or room(*m) < need: continue
                g = f - math.dist(n, b) * S + math.hypot(dx, dy) * S * (1 + 5 / max(room(*m), 1) ** 1.2) + (0 if dr in (None, (dx, dy)) else 3)
                heapq.heappush(H, (g + math.dist(m, b) * S, m, n, (dx, dy)))
    assert b in seen, ('no way', a, b)
    P = [b]
    while seen[P[-1]]: P.append(seen[P[-1]])
    P = [(q[0] * S, q[1] * S) for q in P[::-1]]
    out, i = [P[0]], 0                                                       # straight wherever nothing stands between
    while i < len(P) - 1:
        j = len(P) - 1
        while j > i + 1 and not all(clear(P[i][0] + (P[j][0] - P[i][0]) * k / 40, P[i][1] + (P[j][1] - P[i][1]) * k / 40) >= need for k in range(41)): j -= 1
        out.append(P[j]); i = j
    return out


def chain(*pts):
    r = [pts[0]]
    for a, b in zip(pts, pts[1:]): r += way(a, b)[1:]
    return r


if __name__ == '__main__':
    loop = chain((0, -142), (0, -160), (56, -136), (64, -20), (52, 96), (0, 100), (-52, 96), (-56, -20), (-56, -134), (0, -160))
    places = [(-22, -204), (0, -204), (18, -204), (36, -204)]
    print('loop', loop, sum(math.dist(a, b) for a, b in zip(loop, loop[1:])), 'least room', min(clear(a[0] + (b[0] - a[0]) * k / 20, a[1] + (b[1] - a[1]) * k / 20) for a, b in zip(loop, loop[1:]) for k in range(21)))
    parks = []
    for q in places:
        try: parks.append(chain((0, -160), q))
        except AssertionError as e: print(e, clear(*q))
    print(parks)
    ship = lambda q: [round(-q[1], 1), round(q[0], 1)]                       # the ship stands nose north on the middle of the field
    json.dump({'note': 'The hover tanks at the station, metres in the ship: cradles in the hold, the way out and once round, and a place on the apron for each. Made by ArtCollection/Tools/dh_ship/tanks.py',
               'cradles': [[72.5, -19, 0], [91, -19, 0], [79.3, 19, 0], [91.4, 19, 0]], 'loop': [ship(q) for q in loop], 'parks': [[ship(q) for q in p] for p in parks]}, open(ROOT + 'ship_tanks.json', 'w', newline='\n'), indent=1)
