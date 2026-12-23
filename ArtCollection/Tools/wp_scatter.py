"""Dust gun: what the desert's raiders make of an old fowling piece. Two short barrels side by side, sawn off square, an iron breech gone brown,
a grip bound in rag, wire where the wood split. It is held, opened and fed like the signal pistol (wp_pistol.py) and shares its hand, its hinge
and its shell, so every move drawn for the one serves the other. Same axes: the bore along +x from the breech face, handed on in the hand's."""
from wp_pistol import *
from wp_pistol import _side, _part, _a
import wp_pistol as WG

LEN = .232
APART = .0132                           # each barrel's middle, from the middle of the gun
MUZZLE = hand((LEN, 0, 0))
CHAMBER = v3(SHELL[0] / 2, APART, 0) - HINGE


def build():
    P = []
    # ---- the breech: a slab of iron as wide as both barrels
    g = Geo()
    g.add(_side([(.000, .0180), (.000, -.0390), (-.0220, -.0470), (-.0460, -.0520), (-.0640, -.0440), (-.0680, -.0300), (-.0600, -.0120), (-.0460, .0060), (-.0300, .0180)], .0430, .0050, 'iron'))
    g.add(_side([(.000, -.0170), (.0500, -.0170), (.0575, -.0200), (.0600, -.0270), (.0570, -.0340), (.0500, -.0380), (.0060, -.0390), (.000, -.0390)], .0300, .0030, 'iron'))
    for s in (1, -1):                                                       # two hammers, one of them from another gun
        y = s * .0125
        g.add(prism([(-.0300, .0060), (-.0290, .0230), (-.0350, .0310), (-.0420, .0280), (-.0440, .0060)], .0080, .0014, frame((0, y + .0040, 0), (0, -1, 0), (1, 0, 0)), 'steel'))
        g.add(prism([(-.0330, .0260), (-.0360, .0330), (-.0500, .0400 if s > 0 else .0360), (-.0530, .0380 if s > 0 else .0335), (-.0420, .0265)], .0070, .0014, frame((0, y + .0035, 0), (0, -1, 0), (1, 0, 0)), 'steel' if s > 0 else 'brass'))
        for x, z, r in ((-.0180, -.0240, .0036), (-.0420, -.0220, .0030)):
            g.add(rivet(frame((x, s * .0215, z), (0, s, 0), (1, 0, 0)), r, 'steel'))
    g.add(box(.0240, .0110, .0040, .0012, T(-.0120, 0, .0195), 'steel'))
    P.append(_part('breech', g, 'iron', 'A', 'frame'))
    g = Geo()
    g.add(tube([(.0050, 0, -.0370), (.0050, 0, -.0520), (-.0020, 0, -.0720), (-.0180, 0, -.0790), (-.0340, 0, -.0740), (-.0420, 0, -.0600), (-.0420, 0, -.0500)], [.0038] * 7, 8, 'iron', n=14))
    for x in (-.0090, -.0220):
        g.add(tube([(x, 0, -.0370), (x + .0012, 0, -.0500), (x - .0020, 0, -.0630)], [.0030, .0026, .0017], 6, 'steel', n=6))
    P.append(_part('triggers', g, 'iron', 'A', 'frame'))
    # ---- the grip: the stump of a shoulder stock, bound with rag, and the wire that holds the split
    c = [BUTT + _a * s + RT[:, 0] * f for s, f in ((-.004, .006), (.012, .004), (.040, .000), (.072, -.001), (.092, .000), (.104, .001))]
    p = Part('grip', 'Gear', 'walnut', 'B', 2.2)
    surface(p, Loft(c, [(.0230, .0225, .0170, .0170), (.0240, .0226, .0172, .0172), (.0206, .0200, .0156, .0156), (.0190, .0186, .0150, .0150), (.0184, .0176, .0150, .0150),
                     (.0180, .0170, .0160, .0160)], 2.5, x=RT[:, 0], y=(0, 1, 0)), 12, 16, cap0=.004, cap1=.004)
    p.piece = 'frame'
    P.append(p)
    c = [BUTT + _a * s + RT[:, 0] * f for s, f in ((.020, .003), (.024, .003), (.048, .000), (.074, -.001), (.078, -.001))]
    p = Part('rag', 'Gear', 'canvas', 'B', 2.2)
    surface(p, Loft(c, [(.0236, .0222, .0170, .0170), (.0254, .0240, .0192, .0192), (.0226, .0220, .0178, .0178), (.0212, .0206, .0172, .0172), (.0190, .0186, .0150, .0150)], 2.4, x=RT[:, 0], y=(0, 1, 0),
                    bumps=((.35, .20, .30, .10, .0020), (.62, .62, .25, .12, .0018))), 12, 16)
    p.piece = 'frame'
    P.append(p)
    g = Geo()
    e = BUTT + _a * .024 + RT[:, 0] * -.018
    g.add(tube([e, e + v3(-.012, .006, -.018), e + v3(-.014, .002, -.044), e + v3(-.020, .006, -.066)], [.0046, .0044, .0040, .0028], 6, 'canvas', n=7))
    P.append(_part('rag_tail', g, 'canvas', 'B', 'frame'))
    # ---- the barrels, sawn off by hand
    g = Geo()
    for s in (1, -1):
        X = frame((0, s * APART, 0), (1, 0, 0), (0, 1, 0))
        g.add(lathe([(.0102, .0020), (.0128, .0004), (.0142, .0030), (.0142, .0480), (.0130, .0540), (.0120, .1000), (.0117, LEN - .0020), (.0112, LEN), (.0100, LEN, 'bore'), (.0098, LEN - .010), (.0098, LEN - .03)], 16, X, 'steel'))
        g.add(cyl(.0100, LEN - .031, LEN - .030, .0002, 12, X, 'bore'))
    g.add(box(LEN - .026, .0080, .0050, .0014, T((LEN - .02) / 2 + .006, 0, .0080), 'steel'))
    g.add(_side([(.0020, -.0150), (.0020, -.0090), (.0440, -.0090), (.0440, -.0150)], .0200, .0010, 'steel'))
    for s in (1, -1):
        g.add(_side([(.0330, -.0110), (.0350, -.0270), (.0390, -.0345), (.0460, -.0375), (.0530, -.0345), (.0580, -.0270), (.0640, -.0110)], .0036, .0010, 'steel', y0=s * .0170 + .0018))
        g.add(rivet(frame((HINGE[0], s * .0188, HINGE[2]), (0, s, 0), (1, 0, 0)), .0048, 'brass'))
    P.append(_part('barrels', g, 'steel', 'A', 'barrel'))
    p = Part('forend', 'Gear', 'walnut', 'B', 2.2)
    surface(p, Loft([(.0650, 0, -.0165), (.0720, 0, -.0190), (.1050, 0, -.0185), (.1400, 0, -.0165), (.1480, 0, -.0140)],
                    [(.0220, .0105), (.0246, .0124), (.0244, .0116), (.0226, .0094), (.0180, .0050)], 2.8, x=(0, 1, 0), y=(0, 0, 1)), 8, 16, cap0=.003, cap1=.004)
    p.piece = 'barrel'
    P.append(p)
    g = Geo()
    for x, w in ((.0860, .0262), (.0890, .0262), (.0920, .0262), (.1260, .0252), (.1290, .0252)):              # wire, wound tight
        a = np.linspace(0, 2 * np.pi, 17)
        g.add(tube([(x + .0010 * np.sin(t), w * np.cos(t), -.0080 + (.0245 if np.sin(t) < 0 else .0215) * np.sin(t)) for t in a], [.0012] * 17, 5, 'brass', n=24))
    P.append(_part('wire', g, 'brass', 'A', 'barrel'))
    for p in P:
        p.done()
        p.V = hand(p.V)
    s = [p for p in WG.build() if p.name == 'shell'][0]                      # the same shell
    P.append(s)
    for p in P:
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
