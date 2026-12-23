"""Her watch: a caravan master's instrument worn over the glove's gauntlet on the left wrist. A brass case as wide as three fingers, a
cream dial with her hours in ink and a red hand that points at what she is reading, a folding sight over the glass, a small radio in a
capsule beside it with a lamp and a grille, and a strap of oiled leather with a buckle under the wrist.

Everything she keeps is read here: the game opens the watch sheet from it (SDHWatch). It is drawn in its own axes, in metres: the wrist
runs along x towards the hand, y towards twelve o'clock (the little finger's side), z out of the dial, the middle of the wrist at the
origin. SEAT says where that is on her: wp_build writes it beside the mesh for the game."""
from ck import *
from mechkit import lathe, box, cyl, ring, rivet, tube, frame, T, R

FACE = .0452                            # height of the dial over the middle of the wrist
RAD = .0205                             # and its radius
ALONG = .1995                           # how far from the elbow it sits, in metres along the forearm
WEAR = (.0368, .0338)                   # the gauntlet it is strapped over: half its width across, half its depth


def _part(name, g, mat, atlas, dens=2.2):
    p = Part(name, 'Gear', mat, atlas, dens)
    p.geo(g)
    return p


def _band(name, a, b, x0, x1, t, v0=0., v1=1., nv=40, mat='leather', lift=0.):
    """a strap round the wrist between x0 and x1"""
    L = Loft([(-.030, 0, 0), (-.010, 0, 0), (.010, 0, 0), (.030, 0, 0)], [(a + lift, b + lift)] * 4, 2.15, x=(0, 1, 0), y=(0, 0, 1))
    p = Part(name, 'Gear', mat, 'B', 2.0)
    ring_band(p, L, (x0 + .030) / .060, (x1 + .030) / .060, 2, nv, t, mat, v0, v1)
    return p


def seat():
    """(axes, place) on her at rest, in the space her parts are built in, and the bone that carries it"""
    import av_rig as RG
    a, b = np.array(RG.J['lowerarm'], float), np.array(RG.J['hand'], float)
    x = unit(b - a)
    z = -RG.PALM
    z = unit(z - x * np.dot(z, x))
    return np.stack([x, np.cross(z, x), z], 1), a + x * ALONG + z * .0010 - np.cross(z, x) * .0012, 'lowerarm_l'


def build():
    P = []
    Z = lambda x=0., y=0., z=0.: T(x, y, z)
    F, r = FACE, RAD
    # ---- the case: a drum with a waist, a bezel with a milled edge, and the back plate it is strapped by
    g = Geo()
    g.add(lathe([(0, F - .0140), (r - .0010, F - .0140), (r + .0022, F - .0122), (r + .0030, F - .0095), (r + .0020, F - .0072), (r + .0020, F - .0052), (r + .0036, F - .0040),
                 (r + .0040, F - .0010), (r + .0034, F + .0022), (r + .0016, F + .0034), (r + .0002, F + .0030), (r - .0004, F + .0006), (r - .0004, F - .0010)], 48, None, 'brass'))
    for k in range(40):
        a = 2 * pi * k / 40
        g.add(box(.0011, .0016, .0046, .0004, Z() @ R('Z', np.degrees(a)) @ T(r + .0042, 0, F - .0012), 'brass'))
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):                     # lugs, bent down to the strap
        g.add(box(.0046, .0130, .0044, .0012, T(x * .0112, y * (r + .0028), F - .0122) @ R('X', -y * 40), 'brass'))
        g.add(rivet(frame((x * .0136, y * (r + .0056), F - .0148), (x, 0, 0), (0, 1, 0)), .0016, 'steel'))
    P.append(_part('case', g, 'brass', 'A'))
    # ---- the dial, sunk under the rim, and the second small one at the bottom of it
    g = Geo()
    g.add(lathe([(0, F - .0002), (r * .5, F - .0002), (r - .0002, F - .0002)], 48, None, 'dial'))
    P.append(_part('dial', g, 'dial', 'A', 3.4))
    g = Geo()
    g.add(ring(.0050, .0056, F - .0003, F + .0004, .0002, 24, Z(0, -.0092), 'brass'))
    # ---- hands: hours and minutes in blued steel at ten past ten, the red one at the sheet that is open
    for ang, ln, w in ((-55, .0105, .0021), (60, .0158, .0015)):
        g.add(box(w, ln, .0005, .0002, Z(0, 0, F + .0009 + ln * .02) @ R('Z', -ang) @ T(0, ln / 2 - .0015, 0), 'steel', taper=(.7, 1)))
    g.add(box(.0008, .0215, .0004, .00015, Z(0, 0, F + .0019) @ R('Z', 142) @ T(0, .0060, 0), 'red'))
    g.add(cyl(.0014, F - .0002, F + .0026, .0004, 12, None, 'brass'))
    g.add(box(.0005, .0040, .0003, .0001, Z(0, -.0092, F + .0004) @ R('Z', 40) @ T(0, .0012, 0), 'steel'))
    P.append(_part('hands', g, 'steel', 'A', 3.0))
    # ---- crown at three o'clock with a guard, and a pusher either side of it
    g = Geo()
    X = lambda y=0., z=F - .0045: frame((0, y, z), (1, 0, 0), (0, 1, 0))
    g.add(cyl(.0018, r, r + .0070, .0003, 10, X(), 'steel'))
    g.add(cyl(.0040, r + .0052, r + .0098, .0008, 18, X(), 'brass'))
    for k in range(12):
        g.add(box(.0008, .0010, .0036, .0003, X() @ R('Z', k * 30) @ T(.0040, 0, r + .0075), 'brass'))
    for s in (1, -1):
        D = frame((0, 0, F - .0045), (cos(.62 * s), sin(.62 * s), 0), (0, 0, 1))
        g.add(cyl(.0015, r, r + .0062, .0003, 10, D, 'steel'))
        g.add(cyl(.0026, r + .0056, r + .0082, .0006, 14, D, 'red' if s > 0 else 'brass'))
    # ---- the sight over the glass: two wire bows on hinges, the sort that keeps a dial from a knock
    for y in (.0078, -.0078):
        h = sqrt((r + .0024) ** 2 - y * y)
        g.add(tube([(-h, y, F + .0010), (-h * .93, y, F + .0052), (-h * .5, y, F + .0072), (h * .5, y, F + .0072), (h * .93, y, F + .0052), (h, y, F + .0010)], .00075, 8, 'steel', n=20))
    P.append(_part('crown', g, 'steel', 'A'))
    # ---- the radio: a capsule across the strap on the twelve o'clock side, a grille, a lamp, and a stub of aerial
    M = T(0, r + .0118, F - .0196) @ R('X', -46)
    g = Geo()
    g.add(box(.0250, .0118, .0086, .0022, M, 'green'))
    g.add(box(.0262, .0036, .0060, .0010, M @ T(0, 0, -.0006), 'brass'))
    for k in range(4):
        g.add(box(.0010, .0070, .0008, .0002, M @ T(-.0088 + k * .0025, 0, .0045), 'bore'))
    g.add(lathe([(.0030, 0), (.0034, .0004), (.0034, .0014), (.0025, .0018), (.0022, .0014, 'red'), (.0014, .0024), (0, .0027)], 14, M @ T(.0062, 0, .0042), 'brass'))
    g.add(cyl(.0011, .0125, .0170, .0003, 8, M @ frame((0, .0030, .0010), (1, 0, 0), (0, 1, 0)), 'steel'))
    g.add(cyl(.0018, .0160, .0186, .0005, 10, M @ frame((0, .0030, .0010), (1, 0, 0), (0, 1, 0)), 'red'))
    P.append(_part('radio', g, 'green', 'A', 2.4))
    # ---- the strap goes right round under the case, a second layer where it doubles, two keepers and a buckle under the wrist
    a, b = WEAR
    P.append(_band('strap', a, b, -.0098, .0098, .0022))
    P.append(_band('strap_end', a, b, -.0082, .0082, .0018, .54, .74, 12, lift=.0022))
    for i, v in enumerate((.595, .665)):
        P.append(_band('keeper%d' % i, a, b, -.0108, .0108, .0014, v, v + .022, 3, lift=.0040))
    g = Geo()
    # the buckle where the end goes under: a frame and its tongue
    L = Loft([(-.030, 0, 0), (-.010, 0, 0), (.010, 0, 0), (.030, 0, 0)], [(a + .0046, b + .0046)] * 4, 2.15, x=(0, 1, 0), y=(0, 0, 1))
    q = lambda v, x: L.P(np.array([(x + .030) / .060]), np.array([v]))[0]
    pts = [q(.720, -.0118), q(.720, .0118), q(.775, .0118), q(.775, -.0118)]
    for i in range(4):
        g.add(tube([pts[i], (pts[i] + pts[(i + 1) % 4]) / 2, pts[(i + 1) % 4]], .0012, 8, 'brass', n=5))
    g.add(tube([q(.775, 0), q(.747, 0) * 1.012, q(.716, 0)], .0009, 6, 'steel', n=6))
    P.append(_part('buckle', g, 'brass', 'A'))
    for p in P:
        p.done()
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
