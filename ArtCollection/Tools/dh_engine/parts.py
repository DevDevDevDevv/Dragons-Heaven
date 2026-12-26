"""parts.py -- [names]: the insides of the engines, one mesh for each kind of nozzle. run.ps1 dh_engine/parts.py  writes FX/Exports/SM_DH_Engine_*.fbx

Built round the axis the engine blows along (kit Z), the origin in the mouth of the nozzle, metres; written with X ahead = the way it blows.
Vertex colour: rgb paint, alpha what it is (tenths): 10 paint, 8 metal, 7 dark, 3 conduit, 2 small lamp, 1 core. UV0: x turns round the axis, y how hot it gets."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); sys.path[:0] = [W, HERE]
import bpy, bmesh, numpy as np
from kit import *
OUT = os.path.join(os.path.dirname(W), 'FX', 'Exports')
KIND = dict(ivory=('#D8CCB0', 10), cream=('#CDBB93', 10), green=('#6F7F62', 10), red=('#9B4833', 10), blue=('#6C93A9', 10), ochre=('#C29441', 10), hosered=('#8A4234', 10),
            steel=('#8B8680', 8), bronze=('#A9813F', 8), frame=('#5C554D', 8), chrome=('#B9B4A8', 8), dark=('#241F1C', 7), hose=('#33302D', 7), inner=('#3A332E', 7),
            flow=('#FFFFFF', 3), lamp=('#FFFFFF', 2), core=('#FFFFFF', 1))
lin = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
A = lambda n, o=0.: [360. * i / n + o for i in range(n)]


class Part:
    def __init__(self):
        self.g = []

    def add(self, g, spin=0., heat=0.):
        self.g.append((g, spin, heat))


def pol(r, a, z):
    return (r * cos(radians(a)), r * sin(radians(a)), z)


def ribs(p, n, path, r, mat, o=0., twist=0., segs=6, heat=0., spin=0., k=9):
    """n tubes round the axis along (radius, z) points, each turned on by twist degrees from its first point to its last"""
    for a in A(n, o):
        q = [pol(rr, a + twist * i / (len(path) - 1), z) for i, (rr, z) in enumerate(path)]
        p.add(tube(q, r, segs, mat, n=k), spin, heat)


def blades(p, n, r0, r1, z, chord, pitch, mat, thick=.006, heat=.6, spin=1., sweep=0.):
    for a in A(n):
        M = R('Z', a) @ T((r0 + r1) / 2, 0, z) @ R('Z', sweep) @ R('X', pitch)
        p.add(prism([(-(r1 - r0) / 2, -chord * .5), ((r1 - r0) / 2, -chord * .40), ((r1 - r0) / 2, chord * .40), (-(r1 - r0) / 2, chord * .5)], thick, .001, M, mat), spin, heat)


def leaf(path, w, t, side, mat, n=2.6, nu=6, nv=10):
    """a thick curved scale along a path; w, t: half width and half thickness at every point"""
    return solid(Loft([v3(*q) for q in path], [(a, b) for a, b in zip(w, t)], n, x=v3(*side)), nu, nv, .004, mat)


def gland(p, d, r, mat='bronze', lit=True):
    """a swelling where a conduit goes in, with a lit slit round it"""
    F = frame(np.asarray(p, float), np.asarray(d, float))
    g = lathe([(0, -r * 1.25), (r * .62, -r * 1.05), (r, -r * .45), (r * 1.02, -r * .12), (r * .80, -r * .06)], 14, F, mat)
    g.add(lathe([(r * .80, -r * .08), (r * .80, r * .12)], 14, F, 'lamp' if lit else 'dark'))
    g.add(lathe([(r * .80, r * .10), (r * 1.0, r * .16), (r * .90, r * .62), (r * .5, r * 1.05), (0, r * 1.15)], 14, F, mat))
    return g


def lid(a, half, prof, t, mat, open_=.45, nu=14, nv=10):
    """an eyelid: a thick piece of a turned shell round the axis, from a - half to a + half. It reaches the end of its profile only in the middle
    and stops sooner towards its corners. Gives the shell and the points of its free edge"""
    C = Crv([v3(r, z, 0) for r, z in prof])
    nu, nv = max(5, Q.s(nu)), max(4, Q.s(nv))
    us = np.linspace(-1, 1, nu + 1)
    P, edge = [], []
    for u in us:
        end = 1. - (1. - open_) * abs(u) ** 2.2
        q = np.array([C(float(v)) for v in np.linspace(0, end, nv)])[:, :2]
        d = np.gradient(q, axis=0)
        n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        w = t * (1. - .55 * abs(u) ** 4)
        ro = np.concatenate([q + n * w / 2, (q - n * w / 2)[::-1]])
        b = radians(a + u * half)
        P.append(np.stack([ro[:, 0] * cos(b), ro[:, 0] * sin(b), ro[:, 1]], 1))
        edge.append((q[-1, 0] * cos(b), q[-1, 0] * sin(b), q[-1, 1]))
    P = np.array(P)
    m = P.shape[1]
    g = Geo()
    b0 = g.grid(P, us, np.arange(m + 1) * .05, mat, wrapv=True)
    c = g.chart(1.)
    for e, i in ((0, 0), (1, nu)):                                       # close both corners
        for j in range(nv - 1):
            f = [b0 + i * m + j, b0 + i * m + j + 1, b0 + i * m + m - 2 - j, b0 + i * m + m - 1 - j]
            g.face(f if e == 0 else f[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)], c, mat)
    return g, edge


def bell():
    """Castellan: a bulb of fire in a cage of five ribs, a slow wheel of crescents round it, a heavy lip, and nine heat scales that close
    over the mouth like the bracts of a bud. Outside three fat feeds end in glands, and one red bottle in which the charge is seen"""
    p = Part()
    p.add(lathe([(.045, -.43), (.074, -.36), (.112, -.28), (.122, -.21), (.100, -.125), (.052, -.055), (.018, -.015), (0, -.005)], 24, None, 'core'))
    ribs(p, 5, [(.085, -.42), (.132, -.31), (.146, -.21), (.122, -.105), (.066, -.015), (.026, .030)], .0165, 'bronze', heat=.6, segs=7, twist=36, k=14)
    p.add(lathe([(.030, .012), (.050, .020), (.046, .050), (.024, .078), (.010, .100), (0, .112)], 14, None, 'steel'), 0, .9)
    ribs(p, 7, [(.152, -.40), (.192, -.30), (.236, -.19), (.272, -.075)], .0190, 'flow', twist=22, segs=8, k=11)      # conduits let into the wall
    for z, r in ((-.315, .184), (-.095, .268)):
        p.add(ring(r - .012, r + .016, z - .017, z + .017, .005, 36, None, 'frame'), 0, .5)
    for a in A(7):                                                      # the wheel
        q = [pol(.150, a, -.185), pol(.186, a + 13, -.170), pol(.222, a + 21, -.150), pol(.240, a + 23, -.140)]
        p.add(leaf(q, [.026, .046, .036, .010], [.006, .007, .006, .004], (.25, 0, 1), 'steel', nu=6, nv=8), 1, .6)
    p.add(ring(.140, .162, -.205, -.160, .006, 30, None, 'bronze'), 1, .5)
    p.add(lathe([(.300, -.075), (.330, -.085), (.368, -.060), (.378, -.020), (.362, .015), (.332, .028), (.306, .010), (.300, -.075)], 44, None, 'frame'), 0, .35)
    for i, a in enumerate(A(9)):                                        # bracts
        q = [pol(.372, a, -.075), pol(.386, a, .015), pol(.376, a, .100), pol(.338, a, .180), pol(.318, a, .212)]
        p.add(leaf(q, [.082, .112, .098, .050, .012], [.012, .016, .013, .009, .005], pol(1, a + 90, 0), 'ochre' if i % 3 == 0 else 'steel', nu=8), 0, 1.)
        p.add(tube([pol(.396, a, -.055), pol(.410, a, .020), pol(.396, a, .095)], .0125, 6, 'bronze', n=6), 0, .7)
        p.add(cyl(.020, -.004, .010, .003, 8, R('Z', a + 20) @ T(.350, 0, .024), 'lamp'))
    for a, m in ((25, 'hosered'), (95, 'hose'), (165, 'hosered')):      # feeds that come out from under the cowl
        p.add(tube([pol(.300, a - 14, -.40), pol(.392, a - 9, -.315), pol(.408, a - 3, -.215), pol(.400, a, -.130)], .030, 10, m, rib=.040, collars=[0, 1]))
        p.add(gland(pol(.398, a, -.090), pol(.10, a, 1), .054))
    B = R('Z', 262) @ T(.425, 0, -.30)                                   # the bottle: two cups, between them a window
    p.add(lathe([(0, -.050), (.040, -.044), (.070, -.012), (.074, .050), (.060, .058)], 18, B, 'red'))
    p.add(lathe([(.054, .050), (.057, .165)], 18, B, 'flow'))
    p.add(lathe([(.060, .157), (.074, .165), (.070, .235), (.040, .275), (.020, .290), (0, .292)], 18, B, 'red'))
    for a in A(5):
        p.add(cyl(.0085, .040, .175, .002, 6, B @ R('Z', a) @ T(.064, 0, 0), 'bronze'))
    p.add(tube([xf(B, (0, 0, .28)), pol(.415, 264, .015), pol(.392, 268, .040), pol(.360, 270, .010)], .020, 8, 'bronze', n=10), 0, .3)
    for z in (-.255, -.110):
        p.add(beam(pol(.27, 262, z), pol(.39, 262, z), (.022, .030), x=Z, nu=2, nv=8, cap=.006, mat='frame'), 0, .2)
    return p


def pod():
    """Courser: a spindle of cold fire wound with bronze, flutes like the throat of a shell, a thin fast wheel. Seven long feathers stand out past the
    rim, every other one painted, and two feeds lie along the outside"""
    p = Part()
    p.add(lathe([(.132, -.50), (.134, -.34), (.122, -.20), (.088, -.06), (.040, .055), (0, .105)], 24, None, 'core'))
    ribs(p, 4, [(.142, -.50), (.146, -.38), (.142, -.26), (.124, -.12), (.082, .0), (.030, .095)], .0125, 'bronze', twist=250, heat=.5, k=26)
    p.add(lathe([(.030, .085), (.044, .100), (.036, .130), (.014, .165), (0, .172)], 12, None, 'steel'), 0, 1.)
    ribs(p, 7, [(.330, -.48), (.318, -.34), (.290, -.18), (.262, -.05)], .022, 'flow', twist=26, segs=7, k=10)
    for a in A(7, 26):
        q = [pol(.352, a, -.49), pol(.335, a + 9, -.34), pol(.306, a + 18, -.18), pol(.280, a + 26, -.02)]
        p.add(solid(Loft(q, [(.050, .010), (.056, .010), (.046, .009), (.018, .006)], 2.4, x=pol(1, a, 0)), 8, 8, .002, 'steel'), 0, .7)
    p.add(ring(.178, .194, -.315, -.275, .004, 30, None, 'chrome'), 1, .3)
    blades(p, 11, .192, .262, -.295, .062, 48, 'steel', sweep=24, heat=.35)
    for i, a in enumerate(A(7, 12)):                                     # feathers
        q = [pol(.352, a, -.200), pol(.362, a + 2, -.050), pol(.345, a + 7, .105), pol(.282, a + 14, .220)]
        p.add(leaf(q, [.070, .104, .078, .014], [.014, .017, .013, .006], pol(1, a + 94, 0), 'blue' if i % 2 == 0 else 'steel', nu=8), 0, .9)
        p.add(tube([pol(.371, a, -.170), pol(.381, a + 2, -.040), pol(.363, a + 7, .105)], .0105, 6, 'bronze', n=7), 0, .7)
    for a, m in ((52, 'hosered'), (128, 'hose')):
        p.add(tube([pol(.395, a - 12, -.46), pol(.440, a - 8, -.34), pol(.438, a - 3, -.20), pol(.412, a, -.110)], .026, 8, m, rib=.036, collars=[0, 1]))
        p.add(gland(pol(.408, a, -.080), pol(-.05, a, 1), .042))
    return p


def twin():
    """Courser's calves: two little bronze pots joined by a bridge pipe"""
    p = Part()
    for o in (-.105, .105):
        M = T(o, 0, -.02)
        p.add(lathe([(.040, -.25), (.046, -.17), (.032, -.07), (0, -.01)], 14, M, 'core'))
        for a in A(5):
            p.add(tube(xf(M, [pol(.052, a, -.22), pol(.068, a + 14, -.12), pol(.084, a + 26, -.015)]), .0065, 5, 'flow', n=6))
        p.add(ring(.098, .117, -.050, -.012, .004, 20, M, 'bronze'), 0, .3)
        for a in A(8):
            p.add(box(.014, .040, .050, .004, M @ R('Z', a) @ T(.107, 0, .012) @ R('Y', -9), 'steel', taper=(.8, .7)), 0, .9)
    p.add(tube([(-.105, .10, -.16), (-.05, .145, -.17), (.05, .145, -.17), (.105, .10, -.16)], .017, 8, 'hosered', rib=.022))
    p.add(ball(np.array((0, .145, -.17)), .026, (0, 1, 0), 'bronze', 6, 12))
    return p


def basket():
    """Thresher: a stove pipe with a spark basket on it, in which the charge burns"""
    p = Part()
    p.add(lathe([(.074, -.035), (.070, -.020), (0, -.018)], 18, None, 'core'))
    p.add(lathe([(.050, -.015), (.066, .035), (.060, .085), (.030, .130), (0, .150)], 16, None, 'core'))
    for i in range(-2, 3):
        p.add(box(.010, 2 * sqrt(max(.074 ** 2 - (.028 * i) ** 2, 0)), .014, .002, T(.028 * i, 0, -.006), 'frame'), 0, 1.)
    ribs(p, 7, [(.098, -.03), (.118, .035), (.112, .095), (.070, .150), (.050, .175)], .0085, 'frame', heat=1., k=10)
    for z, r in ((-.018, .100), (.052, .120)):
        p.add(ring(r - .006, r + .010, z - .009, z + .009, .003, 22, None, 'bronze' if z < 0 else 'steel'), 0, .7)
    p.add(lathe([(.066, .160), (.086, .168), (.078, .186), (.040, .212), (.014, .222), (.014, .246), (0, .256)], 16, None, 'red'), 0, .15)
    return p


def reed():
    """Tollkeeper: an organ pipe with a tongue of hot metal in its mouth, a hooded lip, three conduits let into its side"""
    p = Part()
    p.add(lathe([(.088, -.22), (.070, -.20), (.045, -.17), (0, -.16)], 18, None, 'core'))
    p.add(prism([(-.030, -.15), (.030, -.15), (.040, .0), (.018, .075), (-.018, .075), (-.040, .0)], .007, .002, T(0, .012, -.03) @ R('X', 82), 'steel'), 0, 1.)
    p.add(prism([(-.014, -.12), (.014, -.12), (.017, .0), (-.017, .0)], .004, .001, T(0, .004, -.03) @ R('X', 82), 'flow'))
    for a in (60, 90, 120):
        q = [pol(.106, a, -.38), pol(.112, a, -.28), pol(.112, a, -.12), pol(.120, a, -.03)]
        p.add(tube(q, .010, 6, 'flow', n=8))
        p.add(tube([pol(.108, a + 15, -.40), pol(.116, a + 15, -.26), pol(.122, a + 15, -.03)], .009, 6, 'bronze', n=8), 0, .4)
    for z in (-.34, -.14):
        p.add(ring(.100, .132, z - .012, z + .012, .004, 24, None, 'frame'), 0, .3)
    p.add(lathe([(.100, -.030), (.140, -.022), (.150, .012), (.138, .040), (.116, .044), (.106, .010, 'dark'), (.100, -.03)], 24, None, 'bronze'), 0, .5)
    A_ = Arch([(0, .135, .03), (0, .120, .09), (0, .070, .140)], X, [.110, .100, .070], [.050, .050, .035], 2.3, out=(0, 1, .4))
    p.add(shell(A_, .010, .05, .03, bead=.010, mat='cream', mat_in='dark'), 0, .35)
    return p


def tusk():
    """Carillon: the horn opens like a flower; five filaments with lit tips stand round a bulb"""
    p = Part()
    p.add(lathe([(.080, -.035), (.092, .01), (.104, .07), (.150, .135), (.196, .165), (.190, .176), (.140, .150, 'dark'), (.092, .08), (.076, .0), (0, -.02)], 26, None, 'cream'), 0, .75)
    p.add(lathe([(.020, -.01), (.040, .03), (.046, .075), (.030, .115), (0, .132)], 16, None, 'core'))
    for i, a in enumerate(A(5)):
        q = [pol(.036, a, .0), pol(.066, a + 6, .07), pol(.076, a + 12, .14), pol(.112, a + 16, .205)]
        p.add(tube(q, .0065, 6, 'flow', n=9))
        p.add(ball(np.array(q[-1]), .015, unit(np.array(q[-1]) - np.array(q[-2])), 'lamp', 5, 9))
        p.add(ring(.0085, .0125, -.004, .004, .001, 8, frame(q[2], unit(np.array(q[3]) - np.array(q[1]))), 'bronze'))
    for a in A(10):
        p.add(tube([pol(.090, a, -.03), pol(.100, a, .055), pol(.148, a, .128), pol(.188, a, .160)], .0055, 5, 'bronze', n=8), 0, .5)
    p.add(ring(.078, .108, -.045, -.015, .005, 24, None, 'bronze'))
    return p


def mantle():
    """Theodolite: a gas mantle under a little perforated chimney"""
    p = Part()
    p.add(lathe([(.030, -.05), (.046, -.01), (.048, .035), (.032, .080), (0, .098)], 16, None, 'core'))
    ribs(p, 4, [(.066, -.03), (.078, .02), (.074, .08), (.058, .125)], .0055, 'bronze', heat=.4, k=8)
    for z, r in ((-.02, .072), (.125, .062), (.165, .058)):
        p.add(ring(r - .008, r + .006, z - .006, z + .006, .002, 20, None, 'bronze'), 0, .3)
    for a in A(8):
        p.add(box(.004, .030, .040, .001, R('Z', a) @ T(.060, 0, .145), 'steel'), 0, .8)
    p.add(tube([pol(.075, 20, -.12), pol(.094, 20, -.04), pol(.088, 20, .04), pol(.070, 20, .11)], .007, 6, 'flow', n=8))
    return p


def hearth():
    """under the feet of Carillon and Tollkeeper: a flat burner like the underside of an urchin. Eight kettles in a ring lean outward between the toes, each
    with a slit of fire in its side that is seen from behind when the machine stands; in the middle a coal under five claws. Only .16 deep"""
    p = Part()
    p.add(lathe([(.165, -.110), (.150, -.070), (.100, -.040), (0, -.026)], 24, None, 'core'))
    for a in A(5):
        p.add(leaf([pol(.205, a, -.120), pol(.180, a + 10, -.030), pol(.105, a + 24, .006), pol(.030, a + 40, .004)], [.026, .030, .022, .008], [.010, .012, .010, .006], pol(1, a + 100, 0), 'steel', nu=7, nv=8), 0, 1.)
    p.add(lathe([(.150, -.160), (.300, -.160), (.318, -.135), (.300, -.105), (.215, -.092), (.190, -.110)], 32, None, 'frame'), 0, .3)
    for i, q in enumerate(A(8, 22.5)):
        M = R('Z', q) @ T(.262, 0, -.095) @ R('Y', 24)
        p.add(lathe([(.030, -.030), (.062, -.008), (.074, .035), (.060, .080), (.047, .092), (.036, .088, 'dark'), (.040, .050), (0, .040)], 14, M, 'red' if i in (1, 5) else 'bronze'), 0, .6)
        p.add(cyl(.036, .050, .060, .003, 12, M, 'core'))
        for z in (0, 180):                                               # the slits, outward and inward
            p.add(leaf(xf(M @ R('Z', z), [(.066, 0, .000), (.079, 0, .032), (.067, 0, .066)]), [.010, .024, .010], [.006, .007, .006], xf(M, [(0, 1, 0)])[0] - xf(M, [(0, 0, 0)])[0], 'flow', nu=4, nv=6))
        p.add(tube([pol(.200, q + 14, -.085), pol(.250, q + 22.5, -.055), pol(.300, q + 30, -.095)], .014, 7, 'flow' if i % 2 else 'hose', n=7))
    return p


def lift():
    """Theodolite: a gourd on a stem that hangs under the hub, one on either side of the hind leg. Six lobes held by cream ribs, gills between
    them through which the fire is seen, a mouth of slats round a hot spindle, and a yoke with two hoses that bears it"""
    p = Part()
    p.add(lathe([(.045, -.62), (.12, -.585), (.215, -.49), (.285, -.36), (.305, -.23), (.290, -.10), (.262, -.035), (.250, .0), (.226, .004), (.222, -.05, 'dark'), (.236, -.16), (.20, -.30), (0, -.34)], 26, None, 'green'), 0, .1)
    for i, a in enumerate(A(6)):
        q = [pol(.060, a, -.63), pol(.175, a, -.560), pol(.290, a, -.40), pol(.326, a, -.235), pol(.306, a, -.085), pol(.276, a, .015)]
        p.add(leaf(q, [.018, .030, .040, .040, .034, .022], [.012, .016, .018, .018, .016, .012], pol(1, a + 90, 0), 'cream' if i % 2 == 0 else 'frame', nu=9, nv=8), 0, .15)
        for o, r, z0, z1 in ((22, .012, -.40, -.17), (38, .012, -.38, -.15)):        # gills
            q = [pol(.272, a + o, z0), pol(.304, a + o, (z0 + z1) / 2 - .02), pol(.303, a + o, z1)]
            p.add(leaf(q, [.010, .021, .010], [.011, .013, .011], pol(1, a + o + 90, 0), 'flow', nu=5, nv=6))
    p.add(ring(.258, .292, -.030, .012, .008, 30, None, 'bronze'), 0, .6)
    c = np.linspace(0, 2 * pi, 31)
    p.add(tube(np.stack([.150 * np.cos(c), .150 * np.sin(c), np.full(31, -.215)], 1), .050, 9, 'core', smooth=False, caps=False))
    p.add(lathe([(.090, -.34), (.095, -.22), (.075, -.10), (.040, -.02), (.018, .035), (0, .045)], 16, None, 'steel'), 0, 1.)
    for a in A(9):                                                       # slats that turn slowly over the fire
        q = [pol(.090, a, -.125), pol(.150, a + 12, -.105), pol(.212, a + 22, -.075)]
        p.add(leaf(q, [.020, .036, .026], [.005, .006, .005], (.35, 0, 1), 'steel', nu=4, nv=8), 1, 1.)
    p.add(cyl(.050, -.86, -.60, .010, 14, None, 'steel'))                # the stem, ribbed like a throat
    for z in (-.80, -.745, -.69, -.635):
        p.add(ring(.045, .076, z - .016, z + .016, .008, 16, None, 'frame'))
    for s in (-1, 1):
        p.add(beam((s * .275, 0, -.33), (s * .150, 0, -.84), (.026, .050), (.030, .060), x=X, nu=4, nv=10, cap=.008, mat='frame'))
        p.add(cyl(.040, -.030, .030, .006, 12, frame((s * .292, 0, -.33), X), 'bronze'))
        p.add(tube([pol(.16, 90 * s + 24, -.575), pol(.27, 90 * s + 30, -.64), pol(.25, 90 * s + 34, -.76), pol(.12, 90 * s + 30, -.86)], .026, 9, 'hosered' if s > 0 else 'hose', rib=.036, collars=[0, 1]))
    return p


def rudder():
    """the airship's three rudder engines: shallow bowls, one unit = the radius of the tube behind. A coal under a cage of seven ribs, crescents that
    turn over it, veins of fire out to the wall, bracts that lean in over the lip"""
    p = Part()
    p.add(lathe([(.56, -.70), (.53, -.60), (.40, -.47), (.20, -.385), (0, -.36)], 30, None, 'core'))
    ribs(p, 7, [(.62, -.70), (.585, -.57), (.44, -.42), (.22, -.325), (.08, -.30)], .036, 'frame', twist=38, heat=.9, segs=7, k=12)
    p.add(lathe([(.13, -.34), (.16, -.29), (.12, -.20), (.05, -.12), (0, -.09)], 16, None, 'bronze'), 0, .7)
    p.add(ring(.600, .690, -.700, -.610, .020, 40, None, 'bronze'), 0, .3)
    ribs(p, 14, [(.680, -.66), (.80, -.60), (.945, -.44), (1.04, -.20)], .032, 'flow', twist=12, segs=7, k=9)
    for a in A(8):
        q = [pol(.60, a, -.475), pol(.72, a + 9, -.44), pol(.85, a + 16, -.38), pol(.93, a + 19, -.33)]
        p.add(leaf(q, [.06, .125, .10, .03], [.014, .018, .016, .010], (.3, 0, 1), 'steel', nu=6, nv=8), 1, .6)
    p.add(ring(.570, .625, -.520, -.440, .014, 40, None, 'steel'), 1, .6)
    for i, a in enumerate(A(13)):
        q = [pol(1.13, a, -.30), pol(1.16, a, -.06), pol(1.08, a, .14), pol(.955, a, .27)]
        p.add(leaf(q, [.13, .19, .15, .03], [.028, .034, .026, .012], pol(1, a + 90, 0), ('steel', 'ochre', 'steel', 'red')[i % 4], nu=7), 0, .9)
    for q in A(3, 90):                                                   # three painted arms carry the cap
        p.add(beam(pol(.12, q, -.24), pol(1.08, q + 6, -.13), (.045, .075), (.060, .10), x=pol(1, q + 94, 0), nu=6, nv=10, cap=.015, mat='blue'), 0, .25)
    return p


def pipe():
    """Whimbrel: a pear of bronze on the tail pipe with gills of fire, then a small trumpet with an open mouth, and three long painted feathers that stream back from it"""
    p = Part()
    p.add(lathe([(.042, -.415), (.060, -.395), (.090, -.335), (.101, -.275), (.090, -.215), (.070, -.175), (.064, -.150)], 20, None, 'bronze'), 0, .3)
    for i, a in enumerate(A(6, 15)):
        q = [pol(.078, a, -.350), pol(.103, a + 8, -.285), pol(.090, a + 16, -.215)]
        p.add(leaf(q, [.004, .0085, .004], [.006, .007, .006], pol(1, a + 94, 0), 'flow', nu=6, nv=6))
        q = [pol(.060, a + 30, -.385), pol(.104, a + 38, -.285), pol(.074, a + 46, -.180)]
        p.add(tube(q, .008, 6, 'frame', n=8), 0, .4)
    for z, r in ((-.150, .064), (-.095, .064)):
        p.add(ring(r - .006, r + .016, z - .012, z + .012, .004, 20, None, 'frame'), 0, .5)
    p.add(cyl(.0655, -.140, -.105, .002, 18, None, 'flow'))
    p.add(lathe([(.044, -.110), (.056, -.060), (.058, -.010), (.046, .040), (.022, .072), (0, .080)], 16, None, 'core'))
    p.add(lathe([(.062, -.130), (.070, -.070), (.092, -.010), (.122, .030), (.134, .034), (.132, .046), (.112, .042), (.084, .004), (.066, -.050, 'dark'), (.056, -.110)], 24, None, 'steel'), 0, .9)
    ribs(p, 3, [(.066, -.040), (.074, .030), (.050, .090), (.012, .108)], .0075, 'bronze', o=30, heat=1., segs=6, k=9)
    for a, m in ((90, 'red'), (210, 'cream'), (330, 'blue')):            # feathers in the colours of the machine
        q = [pol(.082, a, -.165), pol(.128, a, -.070), pol(.158, a, .060), pol(.172, a, .165), pol(.176, a, .235)]
        p.add(leaf(q, [.020, .040, .044, .026, .005], [.007, .010, .009, .006, .003], pol(1, a + 90, 0), m, nu=8, nv=8), 0, .7)
        p.add(tube([pol(.098, a, -.150), pol(.142, a, -.060), pol(.170, a, .060)], .0065, 6, 'bronze', n=6), 0, .6)
    p.add(tube([pol(.090, 140, -.32), pol(.135, 144, -.26), pol(.128, 148, -.15), pol(.080, 150, -.085)], .013, 8, 'hosered', rib=.018, collars=[0, 1]))
    return p


def tank():
    """Breakwater: an eye. Two heavy lids close from above and below over a bowl of fire, hinged at the corners; in it a pupil of dark iron in a cage of
    six bent ribs, a slow wheel of crescents, veins that run out to the wall. Two hoses work the upper lid"""
    p = Part()
    p.add(lathe([(.318, -.400), (.300, -.480), (.225, -.545), (.110, -.575), (0, -.580)], 32, None, 'core'))
    p.add(lathe([(.070, -.56), (.120, -.47), (.134, -.37), (.112, -.265), (.062, -.195), (.022, -.165), (0, -.160)], 20, None, 'frame'), 0, .9)
    p.add(ring(.110, .128, -.300, -.272, .004, 22, None, 'flow'))
    ribs(p, 6, [(.128, -.52), (.190, -.42), (.196, -.30), (.140, -.185), (.052, -.130)], .0165, 'bronze', twist=44, heat=.8, segs=7, k=12)
    p.add(ball(np.array((0, 0, -.125)), .052, (0, 0, 1), 'steel', 7, 14), 0, .8)
    ribs(p, 9, [(.250, -.49), (.300, -.42), (.330, -.30), (.352, -.15)], .0190, 'flow', o=8, twist=18, segs=7, k=9)
    for a in A(6):
        q = [pol(.205, a, -.345), pol(.245, a + 12, -.320), pol(.290, a + 21, -.285), pol(.312, a + 24, -.265)]
        p.add(leaf(q, [.024, .050, .040, .012], [.007, .009, .008, .005], (.25, 0, 1), 'steel', nu=6, nv=8), 1, .7)
    p.add(ring(.190, .212, -.365, -.325, .006, 30, None, 'bronze'), 1, .6)
    for a, h, m, m2 in ((90, 82, 'ivory', 'steel'), (270, 78, 'red', 'frame')):          # each lid is two plates: a painted one outside, and a hot one that slides out from under it
        w, _ = lid(a, h, [(.468, -.400), (.505, -.270), (.518, -.120), (.500, .010), (.462, .095)], .040, m, .60, 18, 9)
        i, e = lid(a, h - 3, [(.455, -.300), (.478, -.140), (.468, .010), (.425, .130), (.362, .205)] if a == 90 else [(.455, -.300), (.476, -.140), (.468, -.010), (.432, .090), (.395, .140)], .022, m2, .46, 18, 9)
        p.add(w, 0, .2); p.add(i, 0, 1.)
        p.add(tube(e, .018, 7, 'bronze', n=18), 0, 1.)
        for b in (-60, -36, -12, 12, 36, 60):
            p.add(cyl(.017, -.012, .014, .005, 6, frame(pol(.522, a + b, -.205), pol(1, a + b, .1)), 'dark'))
    for a in (62, 90, 118):                                              # three lit gills over the upper lid, a rib between them
        q = [pol(.522, a, -.170), pol(.540, a, -.085), pol(.522, a, .000)]
        p.add(leaf(q, [.008, .024, .008], [.010, .013, .010], pol(1, a + 90, 0), 'flow', nu=5, nv=8))
    for a in (48, 76, 104, 132):
        p.add(tube([pol(.505, a, -.33), pol(.548, a, -.14), pol(.520, a, .030), pol(.468, a, .105)], .015, 7, 'frame', n=9), 0, .3)
    for a in (250, 270, 290):                                            # the lower lid only has cooling ribs
        p.add(leaf([pol(.510, a, -.30), pol(.552, a, -.14), pol(.505, a, .030)], [.012, .012, .010], [.022, .036, .018], pol(1, a + 90, 0), 'steel', nu=6, nv=8), 0, .4)
    for s in (0, 180):                                                   # hinges in the corners
        M = R('Z', s) @ T(.495, 0, -.130) @ R('Y', 90)
        p.add(cyl(.098, -.050, .040, .014, 18, M, 'frame'), 0, .2)
        p.add(cyl(.062, .036, .066, .010, 14, M, 'bronze'), 0, .2)
        p.add(cyl(.020, .064, .074, .003, 8, M, 'lamp'))
    for a, m in ((24, 'hosered'), (156, 'hose')):
        p.add(tube([pol(.440, a, -.62), pol(.560, a + 2, -.52), pol(.600, a + 4, -.36), pol(.555, a + 6, -.22)], .032, 9, m, rib=.044, collars=[0, 1]))
        p.add(gland(pol(.540, a + 6, -.185), pol(.12, a + 6, 1), .050))
    return p


def ship():
    """one of the airship's great pipes, one unit = the pipe's radius: a furnace in a cage, a gear that turns, windows in the bulkhead, conduits up the wall"""
    p = Part()
    p.add(lathe([(.18, -1.08), (.27, -.96), (.31, -.80), (.27, -.60), (.15, -.42), (.05, -.33), (0, -.31)], 30, None, 'core'))
    ribs(p, 9, [(.24, -1.08), (.345, -.88), (.340, -.70), (.23, -.47), (.07, -.27)], .024, 'frame', twist=30, heat=.9, k=14)
    p.add(lathe([(.075, -.31), (.110, -.28), (.095, -.20), (.045, -.14), (.045, -.07), (0, -.02)], 18, None, 'bronze'), 0, .5)
    p.add(lathe([(.765, -1.04), (.74, -.985), (.40, -.985), (.38, -1.03)], 40, None, 'frame'), 0, .3)
    for i, q in enumerate(A(12)):
        p.add(ring(.052, .076, -.985, -.955, .006, 14, R('Z', q) @ T(.57, 0, 0), 'bronze'), 0, .3)
        p.add(cyl(.052, -.985, -.968, .004, 12, R('Z', q) @ T(.57, 0, 0), 'lamp'))
    ribs(p, 9, [(.700, -.97), (.712, -.60), (.735, -.25), (.790, -.02), (.828, .10)], .038, 'flow', o=15, twist=24, segs=7, k=12)      # veins, over the rings
    ribs(p, 9, [(.735, -.98), (.752, -.50), (.785, -.20), (.86, .06)], .030, 'steel', o=33, twist=20, heat=.7, segs=6, k=9)
    for z, r in ((-.74, .775), (-.28, .800)):
        p.add(ring(r - .045, r + .035, z - .026, z + .026, .008, 48, None, 'bronze'), 0, .2)
    p.add(ring(.605, .650, -.665, -.575, .010, 48, None, 'steel'), 1, .4)
    for q in A(24):
        p.add(box(.045, .055, .070, .008, R('Z', q) @ T(.665, 0, -.62), 'steel'), 1, .4)
    for a in A(7):                                                       # crescents
        q = [pol(.385, a, -.66), pol(.470, a + 14, -.62), pol(.570, a + 25, -.58), pol(.620, a + 29, -.56)]
        p.add(leaf(q, [.050, .125, .110, .040], [.012, .018, .016, .010], (.3, 0, 1), 'steel', nu=6, nv=8), 1, .5)
    p.add(ring(.372, .400, -.700, -.540, .008, 40, None, 'bronze'), 1, .4)
    for q in A(3, 50):
        p.add(beam(pol(.080, q, -.24), pol(.80, q + 8, -.10), (.030, .070), (.045, .10), x=pol(1, q + 94, 0), nu=5, nv=10, cap=.01, mat='blue'), 0, .25)
    for i, a in enumerate(A(13)):                                        # scales that stand in the flare of the mouth, clear of its wall (bore.py: .91 at 0, .97 to 1.02 at .3, 1.04 to 1.13 at .5), each over the next
        q = [pol(.795, a, -.060), pol(.865, a + 3, .170), pol(.930, a + 6, .380), pol(.945, a + 8, .520)]
        p.add(leaf(q, [.140, .212, .195, .050], [.022, .030, .024, .012], pol(1, a + 100, -.10), ('steel', 'ochre', 'steel', 'red')[i % 4], nu=8), 0, .8)
        p.add(tube([pol(.770, a, -.040), pol(.838, a + 3, .170), pol(.898, a + 6, .350)], .020, 6, 'bronze', n=6), 0, .7)
    return p


def mesh(name, part):
    """one Blender mesh of a part. UV0: turns or not, heat. UV1: how far along the flow 0..1, a number of its own for every piece"""
    bm = bmesh.new()
    ck, uk, u2 = bm.loops.layers.float_color.new('Col'), bm.loops.layers.uv.new('UV0'), bm.loops.layers.uv.new('UV1')
    ends = np.concatenate([g.pos()[:, 2] for g, _, _ in part.g])
    z0, z1 = float(ends.min()), float(ends.max())
    for no, (g, spin, heat) in enumerate(part.g):
        own = (no * .618034) % 1.
        P = g.pos()
        vs = [bm.verts.new((float(q[2]), float(q[0]), float(q[1]))) for q in P]
        for f, m in zip(g.F, g.M):
            ids = [i for k, i in enumerate(f) if i != f[k - 1]]
            if len(set(ids)) < 3:
                continue
            try:
                b = bm.faces.new([vs[i] for i in ids])
            except ValueError:
                continue
            c, k = KIND[m]
            for l in b.loops:
                l[ck] = lin(c) + (k / 10,)
                l[uk].uv = (spin, heat)
                l[u2].uv = ((l.vert.co.x - z0) / max(z1 - z0, 1e-6), own)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) < 2 or e.calc_face_angle(0) < radians(38)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(name, me)
    me.materials.append(bpy.data.materials.get('Engine') or bpy.data.materials.new('Engine'))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def write(name, make):
    """the full part, and _LOD1 of about a third of its triangles from the kit's own switch: the same shape with fewer sides, small things left out"""
    out = []
    for lod, (seg, tol, small) in enumerate(((.8, .0034 if name.split('_')[-1] in ('Bell', 'Lift', 'Tank', 'Hearth') else .0016, 0.), (.55, .0075, .055))):
        k = 10. if 'Rudder' in name else 6. if 'Ship' in name else 1.   # these two are drawn in radii of their pipe
        Q.seg, Q.tol, Q.small, Q.lo, Q.ribs = seg, tol * min(k, 4), small * min(k, 4), 6 if lod == 0 else 4, False
        out.append(save(name + ('_LOD1' if lod else ''), make()))
    Q.seg, Q.tol, Q.small, Q.lo, Q.ribs = 1., 0., 0., 5, True
    return out


def table():
    """FX/Exports/parts.json: which part hangs where, for engines.json. offset and way in Unreal's centimetres and axes, offset from the bone; roll in degrees"""
    import json, place
    rows = {}
    for who in place.MACHINES:
        rows[who] = []
        for n in place.nozzles(who):
            at, way = n['at'], n['way']
            rows[who].append(dict(bone=n['bone'], kind=n['kind'], scale=n['scale'], roll=n['roll'], offset=[round(v * 100 * s, 2) for v, s in zip(n['beside'], (1, -1, 1))],
                                  at=[round(v * 100 * s, 2) for v, s in zip(at, (1, -1, 1))], way=[round(v * s, 4) for v, s in zip(way, (1, -1, 1))]))
    with open(os.path.join(OUT, 'parts.json'), 'w', encoding='utf8') as f:
        json.dump(rows, f, indent=1)


def save(name, part):
    ob = mesh(name, part)
    me = ob.data
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='EDGE', colors_type='LINEAR', add_leaf_bones=False, bake_anim=False)
    print(name, len(me.polygons), 'tris', [round(x, 3) for x in ob.dimensions])
    return ob


ALL = dict(Bell=bell, Pod=pod, Twin=twin, Basket=basket, Reed=reed, Tusk=tusk, Mantle=mantle, Hearth=hearth, Lift=lift, Tank=tank, Pipe=pipe, Ship=ship, Rudder=rudder)
if __name__ == '__main__':
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    want = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if a in ALL] or list(ALL)
    for n in want:
        write('SM_DH_Engine_' + n, ALL[n])
    table()
