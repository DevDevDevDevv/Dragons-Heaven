"""backs_pieces.py: like backs.py for single meshes: doors, stairs, lifts, vents of the ship and all pieces of the station. Rays come from outside, from 26 sides;
stairs and passages are also looked at from places inside.   run.ps1 'dh_ship\\backs_pieces.py' "Station" or "Inside stair pass" """
import bpy, collections, glob, math, mathutils, os, random, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
a = ' '.join(sys.argv[sys.argv.index('--') + 1:]).split()
V = mathutils.Vector
for f in sorted(glob.glob(ROOT + '/ArtCollection/Environment/Ship/%s/*.fbx' % a[0])):
    n = os.path.basename(f)[:-4]
    if len(a) > 1 and not any(q in n for q in a[1:]):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f)
    o = bpy.data.objects[0]
    W = o.matrix_world
    inv = W.inverted()
    R3, S = inv.to_3x3(), W.median_scale
    col = o.data.color_attributes[0].data
    B = [W @ V(c) for c in o.bound_box]
    lo, hi = V([min(b[i] for b in B) for i in range(3)]), V([max(b[i] for b in B) for i in range(3)])
    mid, rad = (lo + hi) / 2, (hi - lo).length / 2 + .01
    C, tot = collections.defaultdict(list), 0

    def ray(p, d, out):
        E, D = inv @ p, (R3 @ d).normalized()
        ok, at, nor, i = o.ray_cast(E, D)
        if not ok:
            return 0
        if nor.dot(D) > .02:
            q = at - D * 1e-4 / S
            for _ in range(4):                                                # the other side of a leaf or cloth right there
                ok2, at2, nor2, i2 = o.ray_cast(q, D, distance=.14 / S)
                if not ok2:
                    break
                if nor2.dot(D) < 0:
                    return 1
                q = at2 + D * 1e-5 / S
            w = W @ at
            out.append(('#%02X%02X%02X' % tuple(int(round(v * 255)) for v in col[o.data.polygons[i].loop_start].color_srgb[:3]), tuple(round(v, 2) for v in (w.x, -w.y, w.z)), (w - p).length))
        return 1
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            for sz in (-1, 0, 1):
                if (sx, sy, sz) == (0, 0, 0) or (sz < 0 and 'mast' not in n and 'lamp' not in n):
                    continue
                d = -V((sx + .13, sy + .07, sz + .05)).normalized()
                u = d.orthogonal().normalized(); v = d.cross(u)
                m, got = 16, []
                for i in range(-m, m + 1):
                    for j in range(-m, m + 1):
                        tot += ray(mid - d * rad * 1.5 + u * rad * i / m + v * rad * j / m, d, got)
                for c, w, _ in got:
                    C[c].append(w)
    if any(q in n for q in ('stair', 'pass_', 'lift', 'house', 'shaft', 'tower', 'hut')):
        random.seed(4)
        g = (1 + 5 ** .5) / 2
        for t in range(14):
            p = V([lo[i] + (hi[i] - lo[i]) * random.uniform(.15, .85) for i in range(3)])
            got = []
            k = 0
            for i in range(700):
                z = 1 - 2 * (i + .5) / 700
                q = 2 * math.pi * i / g
                k += ray(p, V((math.cos(q) * math.sqrt(1 - z * z), math.sin(q) * math.sqrt(1 - z * z), z)), got)
            if sum(q[2] < 2 for q in got) > 80:                                # inside something solid
                continue
            tot += k
            for c, w, _ in got:
                C[c].append(w)
    bad = sum(map(len, C.values()))
    if bad > max(3, .002 * tot):
        print('PIECE %-34s %5d of %6d  %s' % (n, bad, tot, ' '.join('%s x%d at %s' % (c, len(w), w[0]) for c, w in sorted(C.items(), key=lambda q: -len(q[1]))[:4])))
print('PIECES done')
