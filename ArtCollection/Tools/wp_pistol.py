"""Signal pistol: the one the Avocet has always worn on her right thigh. A single barrel as wide as a thumb, hinged under the breech so it
drops open for one shell at a time; a brass frame gone dull, a steel barrel with her red band at the muzzle, a walnut grip with a ring for
a lanyard. It was made to send a light up over the dunes. Loaded with shot it is the last word in an argument at arm's length.

It is drawn here in the gun's own axes (the bore along +x from the breech face, +z up, in metres) and handed on in the hand's: the
middle of the fist on the grip at the origin, the grip along +z, the bore RAKE degrees above +x. Three pieces go to the game: the frame
with the grip, the barrel, which turns about HINGE to open, and a shell."""
from ck import *
from mechkit import lathe, box, cyl, rivet, tube, prism, ring, frame, T, R, solid, Xf

RAKE = 20.
LEN = .150                              # the bore, from the breech face to the muzzle
HINGE = v3(.046, 0, -.027)
BUTT = v3(-.084, 0, -.132)
_a = v3(np.sin(np.radians(RAKE)), 0, np.cos(np.radians(RAKE)))           # up the grip
GRIP = BUTT + _a * .052                 # the middle of her fist
RT = np.stack([v3(_a[2], 0, -_a[0]), v3(0, 1, 0), _a], 1)                # the hand's axes, drawn in the gun's
OPEN = 54.                              # degrees the barrel drops
SHELL = (.064, .0098)                   # length and radius of a shell
SHELL_AT = v3(0, .30, 0)                # where the loose shell lies beside the gun while it is painted (hand's axes)


def hand(p):
    """a point of the gun, in the hand's axes"""
    return (np.asarray(p, float) - GRIP) @ RT


def gun(d):
    """a direction of the gun, in the hand's axes"""
    return np.asarray(d, float) @ RT


BORE = gun((1, 0, 0))
MUZZLE = hand((LEN, 0, 0))
# what the game is told: the barrel's own axes are the gun's, its origin the hinge; the shell lies along +x round its own middle
PIECES = dict(frame=(v3(0, 0, 0), np.eye(3)), barrel=(hand(HINGE), RT.T.copy()), shell=(SHELL_AT, np.eye(3)))
CHAMBER = v3(SHELL[0] / 2, 0, 0) - HINGE                                 # the middle of a shell in the breech, from the hinge, in the gun's axes


def _side(pts, w, ch, mat, y0=None):
    """an outline drawn from the side (x, z), cut w wide across the gun"""
    return prism([(x, z) for x, z in pts], w, ch, frame((0, w / 2 if y0 is None else y0, 0), (0, -1, 0), (1, 0, 0)), mat)


def _part(name, g, mat, atlas, piece, dens=2.2):
    p = Part(name, 'Gear', mat, atlas, dens)
    p.geo(g)
    p.piece = piece
    return p


def build():
    P = []
    X = lambda x, z=0.: frame((x, 0, z), (1, 0, 0), (0, 1, 0))           # looking down the bore
    # ---- the frame: a standing breech, the bar the barrel lies on, and the tang the grip is bolted to
    g = Geo()
    # (an outline has to bulge everywhere, so the frame is two of them: the breech with the hump the grip runs up into, and the bar)
    g.add(_side([(.000, .0175), (.000, -.0390), (-.0220, -.0470), (-.0460, -.0520), (-.0640, -.0440), (-.0680, -.0300), (-.0600, -.0120), (-.0460, .0040), (-.0360, .0140),
                 (-.0290, .0175)], .0280, .0030, 'brass'))
    g.add(_side([(.000, -.0160), (.0500, -.0160), (.0575, -.0200), (.0600, -.0270), (.0570, -.0340), (.0500, -.0380), (.0060, -.0390), (.000, -.0390)], .0280, .0030, 'brass'))
    # the fences: two swellings of the breech either side of the barrel's end
    for s in (1, -1):
        g.add(lathe([(0, -.0100), (.0068, -.0086), (.0090, -.0030), (.0090, .0010), (.0060, .0040), (0, .0046)], 10, frame((-.0100, s * .0118, .0050), (0, s, 0), (1, 0, 0)), 'brass'))
    # the latch on top: a thumb piece that lets the barrel go
    g.add(box(.0190, .0090, .0034, .0012, T(-.0125, 0, .0190) @ R('Y', -6), 'steel'))
    g.add(cyl(.0046, 0, .0038, .0010, 10, frame((-.0220, 0, .0180), (0, 0, 1), (1, 0, 0)), 'steel'))
    # the hammer, down on the pin
    g.add(_side([(-.0300, .0040), (-.0290, .0190), (-.0330, .0260), (-.0400, .0240), (-.0430, .0010), (-.0380, -.0040)], .0085, .0016, 'steel'))
    g.add(_side([(-.0310, .0220), (-.0330, .0270), (-.0440, .0335), (-.0490, .0320), (-.0400, .0230)], .0085, .0016, 'steel'))
    g.add(cyl(.0034, -.0153, .0153, .0010, 8, frame((-.0375, 0, .0030), (0, 1, 0), (1, 0, 0)), 'steel'))
    # screws in the side plate
    for x, z, r in ((-.0180, -.0240, .0030), (.0240, -.0275, .0026), (-.0380, -.0180, .0026)):
        for s in (1, -1):
            g.add(rivet(frame((x, s * .0140, z), (0, s, 0), (1, 0, 0)), r, 'steel'))
    P.append(_part('frame', g, 'brass', 'A', 'frame'))
    # ---- trigger and its guard
    g = Geo()
    g.add(tube([(.0050, 0, -.0370), (.0050, 0, -.0520), (-.0020, 0, -.0700), (-.0180, 0, -.0760), (-.0340, 0, -.0720), (-.0420, 0, -.0600), (-.0420, 0, -.0500)],
               [.0036, .0033, .0030, .0030, .0030, .0033, .0036], 8, 'brass', n=14))
    g.add(tube([(-.0130, 0, -.0370), (-.0118, 0, -.0500), (-.0150, 0, -.0630)], [.0030, .0026, .0017], 6, 'steel', n=6))
    P.append(_part('guard', g, 'brass', 'A', 'frame'))
    # ---- the grip: two cheeks of walnut round the tang, swelling to the butt, with a cap and a ring under it
    c = [BUTT + _a * s + RT[:, 0] * f for s, f in ((.000, .007), (.012, .004), (.040, .000), (.072, -.001), (.092, .000), (.104, .001))]
    p = Part('grip', 'Gear', 'walnut', 'B', 2.2)
    surface(p, Loft(c, [(.0220, .0210, .0150, .0150), (.0236, .0216, .0158, .0158), (.0204, .0194, .0146, .0146), (.0186, .0180, .0136, .0136), (.0176, .0166, .0128, .0128),
                     (.0164, .0154, .0120, .0120)], 2.5, x=RT[:, 0], y=(0, 1, 0)), 12, 16, cap0=.006, cap1=.004)
    p.piece = 'frame'
    P.append(p)
    g = Geo()
    b = BUTT + RT[:, 0] * .007 - _a * .0045
    g.add(lathe([(0, -.0030), (.0150, -.0030), (.0186, -.0008), (.0186, .0022), (.0150, .0040), (0, .0040)], 14, frame(b, _a, RT[:, 0]) @ S(1.18, .96, 1), 'steel'))
    g.add(cyl(.0034, -.0080, .0010, .0008, 8, frame(b - _a * .001, _a, RT[:, 0]), 'steel'))
    g.add(ring(.0062, .0086, -.0013, .0013, .0006, 12, frame(b - _a * .0150, (0, 1, 0), (1, 0, 0)), 'brass'))
    for s in (1, -1):
        g.add(rivet(frame(BUTT + _a * .050 + v3(0, s * .0160, 0), (0, s, 0), (1, 0, 0)), .0034, 'brass'))
    P.append(_part('butt', g, 'steel', 'A', 'frame'))
    # ---- the barrel: thick over the shell, a step, then drawn out to a ring at the muzzle; the bore is a dark well
    g = Geo()
    g.add(lathe([(.0102, .0020), (.0142, .0004), (.0156, .0030), (.0156, .0500), (.0148, .0530), (.0136, .0560), (.0128, .1000), (.0126, .1330), (.0148, .1345), (.0150, .1480),
                 (.0138, .1500), (.0106, .1500, 'bore'), (.0100, .1440), (.0100, .1200)], 20, X(0), 'steel'))
    g.add(cyl(.0100, .1190, .1200, .0002, 12, X(0), 'bore'))
    # the rib along the top and the bead it ends in
    g.add(box(.0900, .0050, .0026, .0010, T(.0880, 0, .0138), 'steel'))
    g.add(lathe([(0, 0), (.0024, .0004), (.0030, .0026), (.0018, .0048), (0, .0054)], 8, frame((.1410, 0, .0146), (0, 0, 1), (1, 0, 0)), 'brass'))
    # the lump under the breech end that the latch bites, and the two ears that carry it on the hinge pin
    g.add(_side([(.0020, -.0150), (.0020, -.0100), (.0440, -.0100), (.0440, -.0150)], .0120, .0010, 'steel'))
    for s in (1, -1):
        g.add(_side([(.0330, -.0110), (.0350, -.0270), (.0390, -.0345), (.0460, -.0375), (.0530, -.0345), (.0580, -.0270), (.0640, -.0110)], .0034, .0010, 'steel', y0=s * .0158 + .0017))
        g.add(rivet(frame((HINGE[0], s * .0175, HINGE[2]), (0, s, 0), (1, 0, 0)), .0044, 'brass'))
    P.append(_part('barrel', g, 'steel', 'A', 'barrel'))
    # the fore-end: a hand's width of walnut under the barrel, with an iron tip
    p = Part('forend', 'Gear', 'walnut', 'B', 2.2)
    surface(p, Loft([(.0650, 0, -.0185), (.0720, 0, -.0200), (.0950, 0, -.0185), (.1120, 0, -.0165), (.1180, 0, -.0150)],
                    [(.0128, .0105), (.0150, .0118), (.0146, .0100), (.0130, .0078), (.0100, .0050)], 2.6, x=(0, 1, 0), y=(0, 0, 1)), 8, 14, cap0=.003, cap1=.004)
    p.piece = 'barrel'
    P.append(p)
    g = Geo()
    g.add(box(.0050, .0270, .0110, .0014, T(.0655, 0, -.0165), 'steel'))
    for x in (.0800, .1040):
        g.add(rivet(frame((x, 0, -.0290 if x < .09 else -.0260), (0, 0, -1), (1, 0, 0)), .0028, 'brass'))
    P.append(_part('forend_iron', g, 'steel', 'A', 'barrel'))
    for p in P:
        p.done()
        p.V = hand(p.V)
    # ---- a shell: a brass head with a rim, and a card tube closed with a wad
    L, r = SHELL
    g = Geo()
    g.add(lathe([(0, -L / 2), (r + .0016, -L / 2), (r + .0018, -L / 2 + .0008), (r + .0018, -L / 2 + .0022), (r, -L / 2 + .0030), (r, -L / 2 + .0170, 'card'), (r - .0002, -L / 2 + .0176),
                 (r - .0002, L / 2 - .0030), (r - .0018, L / 2 - .0004), (r - .0040, L / 2, 'wad'), (0, L / 2 - .0006)], 14, frame((0, 0, 0), (1, 0, 0), (0, 1, 0)), 'brass'))
    g.add(cyl(.0030, -.0004, .0004, .0002, 8, frame((-L / 2, 0, 0), (-1, 0, 0), (0, 1, 0)), 'steel'))
    p = _part('shell', g, 'brass', 'B', 'shell', 3.)
    p.done()
    p.V = p.V + SHELL_AT
    P.append(p)
    for p in P:
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
