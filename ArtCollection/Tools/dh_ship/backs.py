"""backs.py: finds faces of the finished rooms that look the wrong way. The game leaves out the backs of faces, the trial pictures do not, so a sheet drawn the
wrong way round is a hole nobody sees before the game. From the places where one comes in and from the middle of the room rays go out in all directions; what they
meet first has to show them its front.    run.ps1 'dh_ship\\backs.py' "" (all rooms) or "mess hold"     -> Saved/Team/ship_backs.json"""
import bpy, collections, json, math, mathutils, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
P = json.load(open(ROOT + '/Content/DragonsHeaven/Data/airship.json', encoding='utf-8'))
L = json.load(open(ROOT + '/Saved/Team/ship_looks.json'))['ship']
a = [x for x in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if x]
only = ' '.join(a).split()
G = (1 + 5 ** .5) / 2
N = 2600
DIRS = [mathutils.Vector((math.cos(TA) * math.sqrt(1 - z * z), math.sin(TA) * math.sqrt(1 - z * z), z)) for TA, z in ((2 * math.pi * i / G, 1 - 2 * (i + .5) / N) for i in range(N))]


def inside(o, x, y):
    k = False
    for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            k = not k
    return k


out = {}
for r in P['rooms']:
    if only and r['id'] not in only:
        continue
    f = ROOT + '/ArtCollection/Environment/Ship/Inside/SM_DH_S_%s.fbx' % r['id']
    if not os.path.exists(f):
        print('BACKS no mesh', r['id']); continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    o = bpy.data.objects[0]
    inv = o.matrix_world.inverted()
    col = o.data.color_attributes[0].data
    b = r['box']
    eyes = [tuple(q[0]) for q in L.get(r['id'], ())] + [(b[0] + (b[2] - b[0]) * u, b[1] + (b[3] - b[1]) * v, r['z'] + h) for u, v, h in ((.5, .5, 1.7), (.2, .3, 1.5), (.8, .7, 1.9), (.5, .15, r['h'] * .7))]
    eyes = [e for e in eyes if inside(r['outline'], e[0], e[1])]
    bad, n, C = 0, 0, collections.defaultdict(list)
    mine = [q for q in P['props'] if q[1] == r['id']]

    def whose(x, y, z):
        """the piece of furniture this belongs to, or the shell"""
        best = None
        for q in mine:
            t = math.radians(q[5])
            u, v = (x - q[2]) * math.cos(t) + (y - q[3]) * math.sin(t), -(x - q[2]) * math.sin(t) + (y - q[3]) * math.cos(t)
            g = max(abs(u) - q[6] / 2, abs(v) - q[7] / 2, z - q[4] - q[8] - .3)
            if g < .25 and (best is None or g < best[0]):
                best = g, q[0]
        return best[1] if best else 'shell'
    for e in eyes:
        E = inv @ mathutils.Vector((e[0], -e[1], e[2]))
        got, hits = [], 0
        for d in DIRS:
            D = (inv.to_3x3() @ d).normalized()
            ok, at, nor, i = o.ray_cast(E, D)
            if not ok:
                continue
            hits += 1
            if nor.dot(D) > .02:
                ok2, at2, nor2, i2 = o.ray_cast(at + D * 1e-5 / o.matrix_world.median_scale, D, distance=.14 / o.matrix_world.median_scale)
                if ok2 and nor2.dot(D) < 0:                                    # the other side of the same leaf or cloth is right behind it
                    continue
                w = o.matrix_world @ at
                k = '#%02X%02X%02X' % tuple(int(round(v * 255)) for v in col[o.data.polygons[i].loop_start].color_srgb[:3])
                got.append((whose(w.x, -w.y, w.z), k, (round(w.x, 1), round(-w.y, 1), round(w.z, 1)), (at - E).length * o.matrix_world.median_scale))
        if sum(q[3] < 2.5 for q in got) > .12 * len(DIRS):                      # the eye stands inside a piece of furniture
            continue
        n += hits
        bad += len(got)
        for q in got:
            C[q[0], q[1]].append(q[2])
    B = sorted(C.items(), key=lambda q: -len(q[1]))
    out[r['id']] = dict(bad=bad, of=n, what=[[*k, len(v), v[:4]] for k, v in B[:12]])
    print('BACKS %-14s %5d of %5d  %s' % (r['id'], bad, n, ' '.join('%s %s x%d at %s' % (*k, len(v), v[0]) for k, v in B[:5])))
json.dump(out, open(ROOT + '/Saved/Team/ship_backs.json', 'w'), indent=1)
T = collections.Counter()
R_ = collections.defaultdict(set)
for i, q in out.items():
    for k, c, m, at in q['what']:
        T[k, c] += m
        R_[k, c].add(i)
for (k, c), m in T.most_common(40):
    print('BACKSUM %-14s %s %5d in %d rooms %s' % (k, c, m, len(R_[k, c]), sorted(R_[k, c])[:4]))
