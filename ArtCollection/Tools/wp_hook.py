"""Salvage hook: the long pole a wreck picker works with, and fights with when she has to. An ash shaft shod with iron, a forged
head with a spike to thrust, a hooked beak to catch and pull and a claw behind it to pry plates apart; a cord grip for the rear hand,
a leather one for the leading hand, a band in her own red between them and a rag tied under the head.
It stands upright here: the shoe on the ground at z = 0, the beak towards +X. GRIP is where the right hand holds it, SPAN how much
further up the left one does; the game hangs it in the hand by that point (wp_build.py)."""
from ck import *
from mechkit import lathe, box, cyl, rivet, tube

LEN, GRIP, SPAN = 1.955, .52, .62
BEAK = (.125, 1.795)                    # the middle of the hook's bow, (out from the shaft, up it): what lands in a swing


def _rod(name, mat, zs, rs, nu, nv=12, dens=1.):
    """a length of the shaft, or something wound round it"""
    p = Part(name, 'Gear', mat, 'B', dens)
    surface(p, Loft([(0, 0, z) for z in zs], rs, 2., x=(1, 0, 0), y=(0, 1, 0)), nu, nv)
    return p


def _bar(name, pts, rad, n, nu, nv=8, cap1=.002, dens=1.5):
    """a forged bar bent in the plane of the head: pts (x, z), rad (half its width in that plane, half its thickness)"""
    c = np.array([(x, 0, z) for x, z in pts], float)
    t = unit(np.gradient(c, axis=0))
    side = np.stack([-t[:, 2], np.zeros(len(c)), t[:, 0]], 1)
    p = Part(name, 'Gear', 'steel', 'A', dens)
    surface(p, Loft(c, rad, n, x=side, y=(0, 1, 0)), nu, nv, cap1=cap1)
    return p


def _hard(name, g, mat, atlas, dens=1.4):
    p = Part(name, 'Gear', mat, atlas, dens)
    p.geo(g)
    return p


def build():
    P = []
    # ---- the shaft, in the three lengths that show between the grips
    P.append(_rod('shaft_1', 'wood', [.100, .200, .300, .408], [.0160, .0164, .0166, .0166], 3))
    P.append(_rod('shaft_2', 'wood', [.652, .760, .880, 1.008], [.0166, .0166, .0165, .0163], 3))
    P.append(_rod('shaft_3', 'wood', [1.252, 1.400, 1.560, 1.740], [.0160, .0156, .0151, .0146], 3))
    # ---- the grips: tarred cord for the rear hand, a leather strap wound for the leading one
    P.append(_rod('cord', 'cord', [.398, .405, .530, .655, .662], [.0164, .0187, .0189, .0187, .0164], 5, dens=1.2))
    P.append(_rod('wrap', 'leather', [.998, 1.006, 1.130, 1.254, 1.262], [.0162, .0183, .0189, .0181, .0159], 5, dens=1.2))
    # ---- the rag under the head: what she wipes the grease off with, and how she finds her own hook among twenty
    rag = Part('rag', 'Gear', 'canvas', 'B', 1.2)
    surface(rag, Loft([(0, 0, z) for z in (1.300, 1.306, 1.340, 1.378, 1.386)], [.0158, .0186, .0204, .0190, .0156], 2., x=(1, 0, 0), y=(0, 1, 0),
                      bumps=((.35, .20, .30, .10, .0024), (.62, .62, .25, .12, .0020), (.50, .90, .30, .08, .0016))), 5, 12)
    P.append(rag)
    g = Geo()
    g.add(lathe([(0, -.009), (.0060, -.0075), (.0092, -.002), (.0098, .003), (.0080, .0080), (0, .0100)], 8, frame((0, -.0245, 1.346), (0, -1, .15), (1, 0, 0)), 'canvas'))
    g.add(tube([(.004, -.026, 1.342), (.010, -.030, 1.312), (.008, -.026, 1.276), (.012, -.027, 1.246)], [.0050, .0046, .0042, .0034], 6, 'canvas', n=5))
    g.add(tube([(-.004, -.026, 1.342), (-.012, -.029, 1.318), (-.014, -.025, 1.290)], [.0050, .0044, .0034], 6, 'canvas', n=4))
    P.append(_hard('rag_knot', g, 'canvas', 'B', 1.2))
    # ---- the shoe: iron drawn to a blunt point, so the butt bites into sand and into whoever stands behind her
    g = Geo()
    g.add(lathe([(0, 0), (.0042, .0015), (.0072, .0120), (.0130, .0600), (.0192, .0900), (.0208, .0940), (.0208, .1040), (.0222, .1060, 'bronze'), (.0222, .1180), (.0208, .1200, 'steel'),
                 (.0196, .1300), (.0176, .1340), (.0160, .1340)], 12, None, 'steel'))
    g.add(cyl(.0040, -.0240, .0240, .0012, 8, frame((0, 0, .086), (0, 1, 0), (1, 0, 0)), 'bronze'))
    P.append(_hard('shoe', g, 'steel', 'A'))
    # ---- the head: a socket with two straps down the shaft, and the forging that carries spike, beak and claw
    zs, rs = [1.582, 1.588, 1.610, 1.618, 1.700, 1.707, 1.722, 1.732, 1.750], [.0150, .0232, .0236, .0208, .0214, .0242, .0242, .0204, .0190]
    p = Part('socket', 'Gear', 'steel', 'A', 1.4)
    surface(p, Loft([(0, 0, z) for z in zs], rs, 2., x=(1, 0, 0), y=(0, 1, 0)), 8, 12, us=[(z - zs[0]) / (zs[-1] - zs[0]) for z in zs])
    P.append(p)
    p = Part('boss', 'Gear', 'steel', 'A', 1.5)
    surface(p, Loft([(0, 0, z) for z in (1.742, 1.752, 1.796, 1.806)], [(.0190, .0135), (.0225, .0160), (.0225, .0160), (.0180, .0130)], 6., x=(1, 0, 0), y=(0, 1, 0)), 3, 12, cap0=-1, cap1=-1)
    P.append(p)
    g = Geo()
    for s in (1, -1):
        g.add(box(.0115, .0036, .186, .0012, T(0, s * .0170, 1.502), 'steel'))
        for z in (1.430, 1.502, 1.566):
            g.add(rivet(frame((0, s * .0186, z), (0, s, 0), (1, 0, 0)), .0042, 'bronze'))
    g.add(cyl(.0046, -.0275, .0275, .0014, 8, frame((0, 0, 1.662), (0, 1, 0), (1, 0, 0)), 'bronze'))
    P.append(_hard('straps', g, 'steel', 'A'))
    P.append(_bar('spike', [(0, 1.790), (0, 1.835), (0, 1.890), (0, 1.935), (0, LEN)], [(.0135, .0105), (.0115, .0092), (.0085, .0072), (.0046, .0042), (.0012, .0012)], 1.3, 6))
    P.append(_bar('hook', [(.006, 1.770), (.042, 1.808), (.080, 1.836), (.112, 1.842), (.136, 1.824), (.148, 1.792), (.146, 1.760), (.136, 1.738)],
                  [(.0150, .0090), (.0146, .0088), (.0140, .0085), (.0132, .0082), (.0120, .0076), (.0100, .0066), (.0068, .0048), (.0016, .0014)], 2.6, 14))
    P.append(_bar('claw', [(-.006, 1.772), (-.038, 1.786), (-.066, 1.790), (-.086, 1.783)], [(.0135, .0090), (.0120, .0095), (.0085, .0115), (.0030, .0130)], 3.5, 6, cap1=.001))
    for p in P:
        p.done()
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
