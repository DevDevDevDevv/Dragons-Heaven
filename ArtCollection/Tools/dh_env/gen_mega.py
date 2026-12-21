"""Dragon's Heaven desert: colossal structures for the middle distance (run inside Blender).
Reuses the mesh kit from gen_structures.py. Material slots are the same paint names."""
import os, math
import numpy as np

_here = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Tools\dh_env'
_src = open(os.path.join(_here, 'gen_structures.py'), encoding='utf-8').read()
_src = _src[:_src.rindex('\nrun()')]
_ns = {'__name__': 'dh_kit'}
exec(compile(_src, 'gen_structures.py', 'exec'), _ns)
Kit, basis, V, PI, log = _ns['Kit'], _ns['basis'], _ns['V'], _ns['PI'], _ns['log']


def slab(k, z0, z1, w0, d0, w1, d1, mat, off=(0, 0)):
    """A tapering rectangular block between two heights."""
    P = []
    for (z, w, d) in ((z0, w0, d0), (z1, w1, d1)):
        for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            P.append((off[0] + sx * w / 2, off[1] + sy * d / 2, z))
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    k.add(P, F, mat)


def hatch(k, c, r, axis, ring='DH_Bronze', door='DH_Teal'):
    """A great circular hatch with a rim, a door disc and bolts."""
    c = np.asarray(c, np.float64)
    a = np.asarray(axis, np.float64)
    a = a / np.linalg.norm(a)
    k.torus(c, r, r * 0.11, ring, axis=a, sR=24, sr=6)
    k.cyl(c - a * r * 0.05, c + a * r * 0.10, r * 0.9, door, segs=20)
    k.cyl(c, c + a * r * 0.22, r * 0.28, ring, segs=10)
    u, v, _ = _ns['frame'](a)
    for i in range(8):
        t = 2 * PI * i / 8
        k.sphere(c + (u * math.cos(t) + v * math.sin(t)) * r * 0.72 + a * r * 0.1, r * 0.07, 'DH_Charcoal', 6, 4)
    k.box(c + a * r * 0.12, (r * 0.12, r * 1.5, r * 0.12), ring, np.stack([a, u, v], 1))


def monolith():
    """A leaning slab tower the size of a cliff: stepped, buttressed, with an open wound showing its machinery."""
    k = Kit()
    k.push(basis(0, 3.0, -2.0))
    H = 150.0
    tiers = [(-25, 0.0, 46, 30), (0.0, 34, 43, 28), (34, 37, 46, 31), (37, 82, 38, 25), (82, 86, 41, 28), (86, 122, 31, 21), (122, 125, 34, 24), (125, H, 24, 17)]
    for i, (z0, z1, w, d) in enumerate(tiers):
        band = (z1 - z0) < 6
        slab(k, z0, z1, w, d, w * (1.0 if band else 0.93), d * (1.0 if band else 0.93), 'DH_Ivory' if band else 'DH_Stone')
    # buttress fins rising up both long faces
    for s in (-1, 1):
        for x in (-17, -6, 6, 17):
            P = [(x - 1.6, s * 14, -25), (x + 1.6, s * 14, -25), (x + 1.6, s * 27, -25), (x - 1.6, s * 27, -25),
                 (x - 1.2, s * 12.5, 74), (x + 1.2, s * 12.5, 74), (x + 1.2, s * 13.5, 74), (x - 1.2, s * 13.5, 74)]
            F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            k.add(P, F, 'DH_Stone')
    # panel seams and oxidised plates on the broad face (the face toward -Y)
    for z in (8, 16, 24, 46, 55, 64, 73, 94, 103, 112):
        w = 43 if z < 34 else (38 if z < 82 else 31)
        d = 14.2 if z < 34 else (12.7 if z < 82 else 10.7)
        k.box((0, -d, z), (w * 0.96, 0.5, 0.45), 'DH_Charcoal')
        k.box((0, d, z), (w * 0.96, 0.5, 0.45), 'DH_Charcoal')
    for (x, z, w, h, m) in ((-12, 50, 9, 8, 'DH_Teal'), (9, 68, 12, 8, 'DH_Teal'), (-4, 98, 8, 8, 'DH_Teal'), (13, 20, 10, 7, 'DH_Green'),
                            (-15, 12, 8, 7, 'DH_Red'), (2, 108, 7, 3.5, 'DH_Red')):
        d = 14.3 if z < 34 else (12.8 if z < 82 else 10.8)
        k.box((x, -d, z), (w, 0.7, h), m)
    hatch(k, (-3, -13.4, 60), 7.5, (0, -1, 0))
    hatch(k, (10, -11.2, 103), 4.0, (0, -1, 0), door='DH_Red')
    hatch(k, (-13, -14.9, 26), 4.6, (0, -1, 0), door='DH_Ivory')
    # the wound: plating gone, ribs, tanks and a truss showing inside
    k.box((11, -12.6, 48), (14, 1.6, 20), 'DH_Charcoal')
    for i in range(5):
        k.box((5.5 + i * 2.8, -13.4, 48), (0.7, 1.2, 20), 'DH_Gray')
    k.sphere((9, -14.2, 44), 3.4, 'DH_Ivory', 12, 8)
    k.sphere((14.5, -14.0, 53), 2.6, 'DH_Red', 12, 8)
    k.truss((4.5, -14.6, 38.5), (17.5, -14.6, 57.5), 1.6, 'DH_Charcoal', bays=6, r=0.16)
    k.tube([(9, -15.5, 41), (9, -17, 36), (3, -17, 30), (3, -15.4, 2)], 0.8, 'DH_Bronze', segs=8)
    # pipe stacks climbing the corner and the narrow face
    k.tube([(22.5, -8, -5), (22.0, -8, 33), (20.5, -7, 38), (19.5, -6.5, 80), (17, -5.5, 87), (16, -5, 121)], 1.3, 'DH_Bronze', segs=10)
    k.tube([(22.8, -3, -5), (22.2, -3, 33), (20.8, -3, 38), (20, -3, 70)], 0.8, 'DH_Green', segs=8)
    k.tube([(22.8, 4, -5), (22.3, 4, 30), (26, 4, 34), (26, 4, 52)], 1.0, 'DH_Charcoal', segs=8)
    k.lathe([(1.6, 0), (2.2, 2), (2.2, 5), (1.2, 6)], 'DH_Charcoal', o=(26, 4, 52), segs=10)
    for z in (20, 50, 70, 100):
        k.torus((19.6 if z > 38 else 22.2, -6.6 if z > 38 else -8, z), 1.7, 0.3, 'DH_Charcoal', sR=10, sr=5)
    # cantilevered gallery with struts, and a crane arm
    k.box((0, -17.5, 84), (30, 9, 1.4), 'DH_Ivory')
    for x in (-13, -4.5, 4.5, 13):
        k.beam((x, -21.5, 83.5), (x, -12.7, 72), 0.7, 'DH_Charcoal')
        k.cyl((x, -21.6, 84.5), (x, -21.6, 87.5), 0.18, 'DH_Charcoal', segs=5)
    k.cyl((-15, -21.6, 87.5), (15, -21.6, 87.5), 0.16, 'DH_Charcoal', segs=5)
    k.truss((-14, 0, 124), (-44, -4, 137), 2.6, 'DH_Charcoal', bays=9, r=0.2)
    k.cyl((-42, -3.8, 136), (-42, -3.8, 112), 0.12, 'DH_Charcoal', segs=4)
    k.lathe([(0.4, 0), (2.0, 0.6), (2.0, 2.6), (0.6, 3.2)], 'DH_Red', o=(-42, -3.8, 109), segs=10)
    # broken crown: ribs, a tilted cap, masts
    for i in range(7):
        x = -10.5 + i * 3.5
        k.box((x, 0, H + 4 + (i * 5) % 7), (0.9, 15, 8 + 2 * ((i * 5) % 7)), 'DH_Gray')
    k.push(basis(0, 14, 8), (4, 1, H + 13))
    slab(k, 0, 5, 17, 12, 9, 6, 'DH_Teal')
    k.pop()
    k.cyl((-9, 3, H), (-11, 4, H + 44), 0.35, 'DH_Charcoal', segs=5)
    k.cyl((8, -4, H), (9, -5, H + 27), 0.25, 'DH_Charcoal', segs=5)
    k.torus((-10.3, 3.6, H + 30), 3.0, 0.2, 'DH_Bronze', sR=14, sr=5)
    k.pop()
    # fallen plating and a toppled drum at the foot
    k.box((-34, -26, 1.0), (16, 11, 1.2), 'DH_Stone', basis(25, 9, 14))
    k.box((30, -30, 0.5), (11, 8, 1.0), 'DH_Teal', basis(-40, -12, 7))
    k.cyl((-20, -34, 2.0), (-6, -40, 4.2), 3.6, 'DH_Ivory', segs=14)
    k.torus((-20, -34, 2.0), 3.7, 0.5, 'DH_Bronze', axis=(14, -6, 2.2), sR=14, sr=6)
    k.build('SM_DH_Mega_Monolith')


def hull():
    """A landship the size of a ridge, bow buried, stern in the air: ribs bare where the plating has gone."""
    k = Kit()
    k.push(basis(0, -11, 7))
    L = 190.0
    n = 15
    xs = [(-L / 2 + L * i / (n - 1)) for i in range(n)]

    def sect(x):
        t = (x + L / 2) / L
        return 21 * math.sin(PI * (0.10 + 0.86 * t)) ** 0.6 + 2, 27 * math.sin(PI * (0.08 + 0.88 * t)) ** 0.55 + 2

    # keel and spine
    k.tube([(x, 0, sect(x)[1] * 0.96 + 3) for x in xs[::2]], 1.6, 'DH_Charcoal', segs=8)
    for s in (-1, 1):
        k.tube([(x, s * sect(x)[0] * 0.98, 5) for x in xs[::2]], 1.1, 'DH_Bronze', segs=8)
    # rib hoops
    for x in xs:
        w, h = sect(x)
        pts = [(x, math.cos(-0.2 + (PI + 0.4) * j / 12) * w, 3 + math.sin(-0.2 + (PI + 0.4) * j / 12) * h) for j in range(13)]
        for j in range(12):
            k.cyl(pts[j], pts[j + 1], 0.8, 'DH_Gray', segs=6)
    # hull plates: big overlapping patches with gaps that show the ribs
    plates = [(0, 3, (0.0, 1.15), 'DH_Ivory'), (0, 4, (1.45, 3.14), 'DH_Ivory'), (3, 6, (0.25, 1.9), 'DH_Stone'), (4, 7, (2.2, 3.14), 'DH_Ivory'),
              (6, 9, (0.0, 0.95), 'DH_Teal'), (7, 10, (1.25, 2.5), 'DH_Ivory'), (9, 12, (0.1, 1.5), 'DH_Ivory'), (10, 13, (1.9, 3.14), 'DH_Red'),
              (12, 14, (0.4, 2.7), 'DH_Stone')]
    for (i0, i1, (a0, a1), m) in plates:
        P, F = [], []
        na = 8
        for i in range(i0, i1 + 1):
            w, h = sect(xs[i])
            for j in range(na + 1):
                a = a0 + (a1 - a0) * j / na
                P.append((xs[i], math.cos(a) * w * 1.035, 3 + math.sin(a) * h * 1.035))
        cols = i1 - i0
        for i in range(cols):
            for j in range(na):
                a = i * (na + 1) + j
                F.append((a, a + na + 1, a + na + 2, a + 1))
                F.append((a + 1, a + na + 2, a + na + 1, a))
        k.add(P, F, m)
    # stern: engine bells and a rudder fin high in the air
    xe = L / 2 - 6
    for (y, z, r) in ((-8, 17, 6.5), (8, 17, 6.5), (0, 29, 5.0)):
        k.lathe([(r * 0.5, 0), (r * 0.62, 3), (r, 13), (r * 1.06, 15)], 'DH_Charcoal', o=(xe, y, z), segs=14, axis=(1, 0, 0.05))
        k.torus((xe + 14.5, y, z + 0.7), r * 1.05, 0.5, 'DH_Bronze', axis=(1, 0, 0.05), sR=16, sr=5)
    P = [(xe - 34, -0.9, 30), (xe - 34, 0.9, 30), (xe + 6, 0.9, 30), (xe + 6, -0.9, 30), (xe - 8, -0.5, 66), (xe - 8, 0.5, 66), (xe + 12, 0.5, 62), (xe + 12, -0.5, 62)]
    k.add(P, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'DH_Stone')
    k.box((xe - 8, 0, 48), (16, 1.4, 5), 'DH_Teal')
    # deck works: bridge tower, turret ring, masts
    xb = 22.0
    wb, hb = sect(xb)
    slab(k, hb - 2, hb + 20, 22, 16, 16, 12, 'DH_Ivory', off=(xb, 0))
    slab(k, hb + 20, hb + 23, 19, 14, 19, 14, 'DH_Teal', off=(xb, 0))
    slab(k, hb + 23, hb + 33, 11, 9, 8, 7, 'DH_Ivory', off=(xb + 2, 0))
    for i in range(5):
        k.box((xb - 11.2, -5 + i * 2.5, hb + 14), (0.5, 1.6, 3.0), 'DH_Charcoal')
    k.cyl((xb + 2, 2, hb + 33), (xb + 5, 3, hb + 58), 0.35, 'DH_Charcoal', segs=5)
    k.torus((-22, 0, sect(-22)[1] + 4), 10, 1.2, 'DH_Bronze', axis=(0.05, 0, 1), sR=22, sr=6)
    k.lathe([(9.5, 0), (8.6, 3.5), (5, 6)], 'DH_Ivory', o=(-22, 0, sect(-22)[1] + 4), segs=16)
    k.cyl((-18, -3, sect(-22)[1] + 8), (8, -9, sect(-22)[1] + 15), 1.2, 'DH_Charcoal', r1=0.9, segs=8)
    for x in (-52, -40, 52, 64):
        hatch(k, (x, -sect(x)[0] * 0.93, 3 + sect(x)[1] * 0.42), 3.6, (0, -1, 0.35))
    k.pop()
    # a great leg thrown out sideways, half drowned
    _ns['machine_leg'](k, (-10, -24, 14), (-22, -52, 34), (-30, -76, 2), 3.2, toe_dir=(-0.3, -0.95, 0))
    k.build('SM_DH_Mega_Hull')


def arch_wall():
    """A run of fortress wall: tapering buttresses carrying great pointed arches, pipes strung across."""
    k = Kit()
    Lw, Hw = 260.0, 84.0
    nb = 5
    for i in range(nb):
        x = -Lw / 2 + Lw * i / (nb - 1)
        slab(k, -25, Hw * 0.62, 22, 34, 13, 20, 'DH_Stone', off=(x, 0))
        slab(k, Hw * 0.62, Hw * 0.66, 16, 23, 16, 23, 'DH_Ivory', off=(x, 0))
        slab(k, Hw * 0.66, Hw + 8 + (i * 7) % 12, 12, 18, 8, 12, 'DH_Stone', off=(x, 0))
        k.lathe([(4, 0), (4.6, 2), (3, 7), (0.8, 13), (0.2, 22)], 'DH_Teal' if i % 2 else 'DH_Ivory', o=(x, 0, Hw + 8 + (i * 7) % 12), segs=8)
        hatch(k, (x, -15.5, Hw * 0.36), 4.2, (0, -1, 0.2))
        k.box((x, -17.4, 8), (9, 1.0, 13), 'DH_Charcoal')
    # arches between the buttresses
    for i in range(nb - 1):
        x0 = -Lw / 2 + Lw * i / (nb - 1) + 7
        x1 = -Lw / 2 + Lw * (i + 1) / (nb - 1) - 7
        xm, hw = (x0 + x1) / 2, (x1 - x0) / 2
        if i == 2:                                           # one bay has fallen
            k.box((xm - 14, -4, 3), (20, 14, 9), 'DH_Stone', basis(12, 18, 6))
            k.box((xm + 12, 6, 1), (14, 10, 6), 'DH_Stone', basis(-25, -10, 12))
            continue
        segs = 12
        P, F = [], []
        for j in range(segs + 1):
            t = j / segs
            x = x0 + (x1 - x0) * t
            zi = Hw * 0.30 + (Hw * 0.36) * (1 - abs(2 * t - 1) ** 1.7)
            for (y, z) in ((-8, zi), (8, zi), (8, Hw * 0.80), (-8, Hw * 0.80)):
                P.append((x, y, z))
        for j in range(segs):
            a = j * 4
            for q in range(4):
                F.append((a + q, a + (q + 1) % 4, a + 4 + (q + 1) % 4, a + 4 + q))
        k.add(P, F, 'DH_Stone')
        k.box((xm, -8.4, Hw * 0.74), (hw * 2, 1.0, 2.4), 'DH_Ivory')
        k.box((xm, 0, Hw * 0.82), (hw * 2 + 6, 20, 3.0), 'DH_Ivory')
        for j in range(6):
            k.box((x0 + (j + 0.5) * (x1 - x0) / 6, -8.6, Hw * 0.775), (3.0, 0.8, 3.2), 'DH_Teal' if j % 2 else 'DH_Charcoal')
    k.tube([(-Lw / 2, -18.5, 30), (-40, -19.5, 30), (-36, -19.5, 26), (40, -19.5, 26), (44, -19.5, 31), (Lw / 2, -18.5, 31)], 1.8, 'DH_Bronze', segs=8)
    k.build('SM_DH_Mega_ArchWall')


def needle():
    """A thin leaning spire with ring platforms, a counterweight arm and hanging cables: a silhouette nothing else has."""
    k = Kit()
    k.push(basis(0, 5.5, 3.0))
    H = 118.0
    k.lathe([(6.5, -20), (6.0, 0), (3.6, 9), (3.0, 40), (4.6, 42), (4.6, 45), (2.5, 47), (2.0, 82), (3.4, 84), (3.4, 86), (1.5, 88), (0.9, H - 8), (0.2, H)], 'DH_Stone', segs=10)
    k.lathe([(3.1, 22), (3.1, 26)], 'DH_Teal', segs=10)
    k.lathe([(2.1, 62), (2.1, 64.5)], 'DH_Red', segs=10)
    for (z, R) in ((43.5, 12.0), (85, 8.0)):
        k.torus((0, 0, z), R, 0.55, 'DH_Bronze', sR=22, sr=6)
        k.torus((0, 0, z + 1.6), R, 0.18, 'DH_Charcoal', sR=22, sr=4)
        for i in range(6):
            t = 2 * PI * i / 6 + 0.3
            d = V(math.cos(t), math.sin(t), 0)
            k.cyl(d * 3 + V(0, 0, z - 6), d * R + V(0, 0, z), 0.3, 'DH_Charcoal', segs=5)
            k.box(d * R * 0.62 + V(0, 0, z + 0.1), (R * 0.7, 1.8, 0.3), 'DH_Ivory', basis(math.degrees(t), 0, 0))
    # counterweight arm with a hanging pod
    k.truss((0, 0, 70), (26, 6, 78), 1.8, 'DH_Charcoal', bays=7, r=0.16)
    k.truss((0, 0, 70), (-13, -3, 73), 1.8, 'DH_Charcoal', bays=4, r=0.16)
    k.sphere((-14, -3.2, 73), 3.6, 'DH_Gray', 10, 8)
    k.cyl((26, 6, 78), (26, 6, 52), 0.14, 'DH_Charcoal', segs=4)
    k.lathe([(0.4, 0), (3.0, 1.5), (3.4, 5), (2.4, 8.5), (0.5, 10)], 'DH_Ivory', o=(26, 6, 42), segs=12)
    k.torus((26, 6, 46.5), 3.5, 0.25, 'DH_Red', sR=14, sr=5)
    for i in range(4):
        t = 2 * PI * i / 4 + 0.6
        k.cyl((math.cos(t) * 2.2, math.sin(t) * 2.2, 80), (math.cos(t) * 19, math.sin(t) * 19, -2), 0.1, 'DH_Charcoal', segs=4)
    k.tube([(3.4, 0.5, -4), (3.2, 0.5, 38), (4.9, 0.8, 42)], 0.5, 'DH_Green', segs=6)
    k.pop()
    k.build('SM_DH_Mega_Needle')


def run_mega():
    import bpy, time, traceback
    try:
        t0 = time.time()
        monolith(); hull(); arch_wall(); needle()
        log('MEGA DONE', time.time() - t0)
    except Exception:
        log('ERROR', traceback.format_exc())


run_mega()
