"""Is every doorway of the ship free in the collision? python doorways.py : walks a body through every door, stair door, vent mouth and gangway of the plan (needs no engine and no Blender)"""
import json, math, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Content', 'DragonsHeaven', 'Data')
A, B = (json.load(open(os.path.join(D, f), encoding='utf-8')) for f in ('airship.json', 'airship_solid.json'))
boxes = [(g, b) for g, L in B['groups'].items() if g not in ('Station', 'Gangways') for b in L if not (len(b) > 9 and b[9])]


def hits(p, r, z0, z1):
    """what a body of this radius, from z0 to z1 above the floor, stands in"""
    for g, b in boxes:
        if abs(p[0] - b[0]) > (b[3] + b[4]) / 2 + 1 or abs(p[1] - b[1]) > (b[3] + b[4]) / 2 + 1 or b[6] or not (b[2] - b[5] / 2 < p[2] + z1 and b[2] + b[5] / 2 > p[2] + z0):
            continue
        c, s = math.cos(math.radians(b[7])), math.sin(math.radians(b[7]))
        u, v = (p[0] - b[0]) * c + (p[1] - b[1]) * s, -(p[0] - b[0]) * s + (p[1] - b[1]) * c
        if math.hypot(max(abs(u) - b[3] / 2, 0), max(abs(v) - b[4] / 2, 0)) < r:
            yield g, B['kinds'][b[8]], b


bad = 0
for q in [dict(d, a=d['from'], b=d['to']) for d in A['doors']] + [dict(d, a=d['in'], b=d['to'], stair=s['id']) for s in A['stairs'] for d in s['doors']]:
    a, b = q['a'], q['b']
    n = max(2, int(math.dist(a[:2], b[:2]) / .1))
    seen = {}
    for i in range(n + 1):
        p = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
        for g, k, bx in hits(p, .34, .5, 1.75):
            seen.setdefault((g, k, tuple(bx[:6])), round(i / n, 2))
    if seen:
        bad += 1
        print('SHUT', q['id'], q.get('stair', ''), [round(v, 1) for v in a], '->', [round(v, 1) for v in b])
        for k, t in list(seen.items())[:4]:
            print('     ', t, k)
print(bad, 'doorways are shut, of', len(A['doors']) + sum(len(s['doors']) for s in A['stairs']))
