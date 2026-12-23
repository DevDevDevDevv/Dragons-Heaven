"""Garrison repeater: the Empire's sidearm, made by the thousand on good machines. A tube for a receiver, a pierced jacket round the barrel, a
magazine that stands up out of the top and is changed with the left hand, panels in the ochre and dark green of its armies with the sun of eight
rays on them. It is held like the signal pistol (wp_pistol.py). What is called its shell here is the magazine: it lies along +x, the lips
foremost, and stands in the well with +x down."""
from wp_pistol import *
from wp_pistol import _side, _part, _a

LEN = .236
SHELL = (.104, .013)
SHELL_AT = v3(0, .30, 0)
MUZZLE = hand((LEN, 0, 0))
WELL = v3(.0340, 0, .0330)              # the middle of the well's mouth, in the gun's axes
PIECES = dict(frame=(v3(0, 0, 0), np.eye(3)), shell=(SHELL_AT, np.eye(3)))
# where the magazine's middle is, and its axes, once it is in: down into the well
MAG = hand(WELL + (0, 0, SHELL[0] / 2 - .016)), np.stack([gun((0, 0, -1)), gun((0, 1, 0)), gun((1, 0, 0))], 1)


def build():
    P = []
    X = lambda x=0., z=0.: frame((x, 0, z), (1, 0, 0), (0, 1, 0))
    g = Geo()
    # ---- the receiver: a tube with a knurled cap behind and a collar where the jacket screws in
    g.add(lathe([(0, -.1120), (.0100, -.1120), (.0150, -.1085), (.0176, -.1060), (.0176, -.0960), (.0160, -.0945), (.0160, .0800), (.0178, .0815), (.0178, .0900), (.0150, .0915)], 20, X(), 'steel'))
    for i in range(12):
        t = 2 * np.pi * i / 12
        g.add(box(.0080, .0030, .0020, .0006, T(-.1010, .0178 * np.cos(t), .0178 * np.sin(t)) @ R('X', np.degrees(t) - 90), 'steel'))
    # the jacket, pierced: rings and four ribs, the barrel dark inside
    for x in (.0950, .1230, .1510, .1790, .2070):
        g.add(ring(.0118, .0148, x - .0045, x + .0045, .0008, 18, X(), 'steel'))
    for t in (45, 135, 225, 315):
        c, s = np.cos(np.radians(t)), np.sin(np.radians(t))
        g.add(box(.1200, .0052, .0026, .0008, T(.1500, .0134 * c, .0134 * s) @ R('X', t - 90), 'steel'))
    g.add(lathe([(.0070, .0900), (.0072, .2100), (.0110, .2130), (.0126, .2160), (.0126, .2330), (.0112, LEN), (.0060, LEN, 'bore'), (.0056, .2200)], 14, X(), 'steel'))
    g.add(cyl(.0060, .2190, .2200, .0002, 10, X(), 'bore'))
    # sights: a hooded post and a notch, set off to the left of the magazine
    g.add(ring(.0040, .0056, -.0030, .0030, .0006, 12, frame((.2070, 0, .0205), (1, 0, 0), (0, 1, 0)), 'steel'))
    g.add(box(.0050, .0014, .0060, .0004, T(.2070, 0, .0180), 'steel'))
    g.add(box(.0060, .0150, .0080, .0010, T(-.0620, 0, .0190), 'steel'))
    # the slot and the handle that draws the bolt
    g.add(box(.0900, .0010, .0060, .0004, T(-.0250, .0160, .0040), 'bore'))
    g.add(cyl(.0034, .0150, .0330, .0010, 8, frame((.0060, 0, .0040), (0, 1, 0), (1, 0, 0)), 'steel'))
    g.add(lathe([(0, 0), (.0052, .0008), (.0060, .0050), (.0040, .0088), (0, .0095)], 10, frame((.0060, .0320, .0040), (0, 1, 0), (1, 0, 0)), 'brass'))
    P.append(_part('receiver', g, 'steel', 'A', 'frame'))
    # ---- the magazine well
    g = Geo()
    g.add(box(.0440, .0280, .0260, .0030, T(WELL[0], 0, .0210), 'steel'))
    g.add(box(.0480, .0320, .0050, .0014, T(WELL[0], 0, WELL[2]), 'steel'))
    g.add(box(.0060, .0120, .0200, .0014, T(WELL[0] - .0250, 0, .0300) @ R('Y', -10), 'brass'))
    P.append(_part('well', g, 'steel', 'A', 'frame'))
    # ---- the enamelled body under the tube: trigger group in green, the fore-hand in ochre
    g = Geo()
    g.add(_side([(.0240, -.0100), (-.0760, -.0100), (-.0800, -.0240), (-.0660, -.0460), (-.0460, -.0510), (-.0200, -.0440), (.0140, -.0320), (.0240, -.0220)], .0290, .0036, 'green'))
    P.append(_part('lower', g, 'green', 'A', 'frame', 2.6))
    g = Geo()
    g.add(_side([(.0760, -.0120), (.0250, -.0120), (.0250, -.0260), (.0320, -.0310), (.0700, -.0290), (.0780, -.0220)], .0250, .0034, 'ochre'))
    for s in (1, -1):
        g.add(_side([(.0060, .0085), (-.0600, .0085), (-.0600, -.0070), (.0060, -.0070)], .0024, .0006, 'ochre', y0=s * .0166 + .0012))
        for x in (.0020, -.0560):
            g.add(rivet(frame((x, s * .0176, -.0040), (0, s, 0), (1, 0, 0)), .0016, 'brass'))
    P.append(_part('panels', g, 'ochre', 'A', 'frame', 2.8))
    g = Geo()
    g.add(tube([(.0050, 0, -.0330), (.0050, 0, -.0520), (-.0020, 0, -.0700), (-.0180, 0, -.0760), (-.0340, 0, -.0720), (-.0420, 0, -.0600), (-.0420, 0, -.0480)], [.0034] * 7, 8, 'steel', n=14))
    g.add(tube([(-.0130, 0, -.0370), (-.0118, 0, -.0500), (-.0150, 0, -.0630)], [.0032, .0028, .0019], 6, 'steel', n=6))
    P.append(_part('guard', g, 'steel', 'A', 'frame'))
    # ---- the grip: ribbed black rubber cheeks over a steel tang
    c = [BUTT + _a * s + RT[:, 0] * f for s, f in ((.000, .005), (.010, .004), (.040, .000), (.072, -.001), (.092, .000), (.106, .001))]
    p = Part('grip', 'Gear', 'walnut', 'B', 2.2)
    surface(p, Loft(c, [(.0200, .0196, .0140, .0140), (.0214, .0204, .0148, .0148), (.0196, .0190, .0142, .0142), (.0184, .0180, .0136, .0136), (.0176, .0168, .0130, .0130), (.0168, .0158, .0126, .0126)],
                    3.2, x=RT[:, 0], y=(0, 1, 0)), 12, 16, cap0=.004, cap1=.004)
    p.piece = 'frame'
    P.append(p)
    g = Geo()
    b = BUTT + RT[:, 0] * .005 - _a * .004
    g.add(lathe([(0, -.0030), (.0150, -.0030), (.0182, -.0008), (.0182, .0022), (.0150, .0040), (0, .0040)], 14, frame(b, _a, RT[:, 0]) @ S(1.12, .88, 1), 'steel'))
    g.add(ring(.0062, .0084, -.0012, .0012, .0006, 12, frame(b - _a * .0110, (0, 1, 0), (1, 0, 0)), 'steel'))
    P.append(_part('butt', g, 'steel', 'A', 'frame'))
    # ---- a skeleton stock, folded forward along the left side out of the way
    g = Geo()
    g.add(cyl(.0060, -.0120, .0120, .0014, 10, frame((-.0980, -.0170, -.0140), (0, 0, 1), (1, 0, 0)), 'steel'))
    for z in (-.0060, -.0220):
        g.add(tube([(-.0980, -.0215, z), (-.0400, -.0225, z), (.0600, -.0225, z)], [.0024] * 3, 6, 'steel', n=6))
    g.add(tube([(.0600, -.0225, -.0040), (.0660, -.0225, -.0140), (.0600, -.0225, -.0240)], [.0036] * 3, 6, 'steel', n=6))
    P.append(_part('stock', g, 'steel', 'A', 'frame'))
    for p in P:
        p.done()
        p.V = hand(p.V)
    # ---- the magazine
    L, r = SHELL
    g = Geo()
    g.add(box(L, .0170, .0290, .0030, None, 'steel'))
    for x in (-.030, -.012, .006):
        g.add(box(.0050, .0182, .0230, .0010, T(x, 0, 0), 'steel'))
    g.add(box(.0070, .0210, .0330, .0020, T(-L / 2 + .0030, 0, 0), 'ochre'))
    g.add(cyl(.0042, -.0080, .0110, .0014, 8, frame((L / 2, 0, .0040), (0, 0, 1), (0, 1, 0)), 'brass'))
    p = _part('magazine', g, 'steel', 'B', 'shell', 2.4)
    p.done()
    p.V = p.V + SHELL_AT
    P.append(p)
    for p in P:
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
