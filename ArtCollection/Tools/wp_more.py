"""The gunsmith's shelf: eight weapons of one workshop, each a function here and a two-line module beside it (wp_courier.py ...) that the
assembly line (wp_build.py) calls by name. All of them are held like the signal pistol (wp_pistol.py): the same fist on the same raked grip, the
bore along +x of the gun's axes, breech face at x = 0. The long ones have a stock behind that grip and are held in front as well, at LEFT.

A gun is a frame and pieces that move by themselves. Each of those has a place (its origin, in the gun's axes) and a way to go, which the game
is told in SM_<name>.json: cm and degrees, y to the right. By: Fire (thrown back by the shot), Pump (worked by hand after it), Open (while it is
loaded), Step (a drum, one chamber on). 'shell' is what the left hand brings: a shell, a magazine, a clip of rounds."""
from wp_pistol import *
from wp_pistol import _side, _part, _a
import wp_pistol as WG

LAY = v3(0, .34, 0)                                                        # where the loose thing lies beside the gun while it is painted
X = lambda x=0., y=0., z=0.: frame((x, y, z), (1, 0, 0), (0, 1, 0))
SIDE = lambda x, s, y, z: frame((x, s * y, z), (0, s, 0), (1, 0, 0))
GUN = RT.T.copy()


class Kit:
    """what a module hands to the assembly line"""
    def __init__(k, muzzle=None, mag=None, long=False, left=None, moves=(), on=-1):
        k.P, k.moves, k.long, k.on = [], list(moves), long, on
        k.muzzle = None if muzzle is None else hand(muzzle)
        k.mag, k.left = mag, left
        k.pieces = dict(frame=(v3(0, 0, 0), np.eye(3)))
        for m in moves:
            k.pieces[m['name']] = (hand(m['at']), GUN)

    def add(k, name, g, mat, atlas='A', piece='frame', dens=2.4):
        k.P.append(_part(name, g, mat, atlas, piece, dens))

    def loft(k, name, c, prof, mat, atlas='B', piece='frame', e=2.6, x=None, y=(0, 1, 0), nu=12, nv=16, cap=(.004, .004), dens=2.2):
        p = Part(name, 'Gear', mat, atlas, dens)
        surface(p, Loft(c, prof, e, x=RT[:, 0] if x is None else x, y=y), nu, nv, cap0=cap[0], cap1=cap[1])
        p.piece = piece
        k.P.append(p)

    def done(k, shell=None, name='shell', mat='steel', atlas='B', dens=2.6):
        for p in k.P:
            p.done()
            p.V = hand(p.V)
        if shell is not None:
            p = _part(name, shell, mat, atlas, 'shell', dens)
            p.done()
            p.V = p.V + LAY
            k.P.append(p)
        for p in k.P:
            p.W = {'root': np.ones(len(p.V))}
            p.P0 = p.V.copy()
        return k.P


def grip(k, fat=1., mat='walnut', e=2.6, long=0., name='grip'):
    """two cheeks round the tang, in her hand's size; long: how much the butt swells"""
    c = [BUTT + _a * s + RT[:, 0] * f for s, f in ((-.002, .006 + long), (.012, .004 + long * .6), (.040, .000), (.072, -.001), (.092, .000), (.106, .001))]
    w = lambda *a: tuple(v * fat for v in a)
    k.loft(name, c, [w(.0206, .0204, .0146, .0146), w(.0222, .0212, .0154, .0154), w(.0200, .0192, .0144, .0144), w(.0186, .0180, .0136, .0136), w(.0176, .0168, .0130, .0130), w(.0166, .0156, .0124, .0124)], mat, e=e)


def guard(g, r=.0032, mat='steel', x=0., deep=0.):
    g.add(tube([(.0070 + x, 0, -.0360), (.0070 + x, 0, -.0520), (-.0010 + x, 0, -.0690 - deep), (-.0180, 0, -.0755 - deep), (-.0340, 0, -.0720 - deep * .5), (-.0420, 0, -.0600), (-.0420, 0, -.0460)], [r] * 7, 8, mat, n=14))
    g.add(tube([(-.0130, 0, -.0350), (-.0118, 0, -.0500), (-.0156, 0, -.0630)], [.0032, .0028, .0019], 6, 'steel', n=6))


def barrel(g, prof, segs=18, x=0., y=0., z=0., mat='steel'):
    """a turned barrel with a dark well at its end; prof: (radius, x)"""
    r, end = prof[-1]
    b = r * .62
    g.add(lathe(prof[:-1] + [(r - .0008, end), (b, end, 'bore'), (b * .95, end - .012)], segs, X(x, y, z), mat))
    g.add(cyl(b, end - .0130, end - .0120, .0002, 12, X(x, y, z), 'bore'))


def screws(g, at, y, mat='steel'):
    for x, z, r in at:
        for s in (1, -1):
            g.add(rivet(SIDE(x, s, y, z), r, mat))


def stock(k, c, prof, mat='walnut', plate=True, e=2.6):
    """a shoulder stock: c from the receiver backwards"""
    k.loft('stock', [v3(*p) for p in c], prof, mat, e=e, x=(0, 1, 0), y=(0, 0, 1), nu=14, nv=18)
    if plate:
        g = Geo()
        x, _, z = c[-1]
        w, h = prof[-1][0], prof[-1][1]
        g.add(prism([(-h * 1.02, -w * .7), (-h * .8, -w), (h * .8, -w), (h * 1.02, -w * .7), (h * 1.02, w * .7), (h * .8, w), (-h * .8, w), (-h * 1.02, w * .7)], .0070, .0016, frame((x + .0010, 0, z), (-1, 0, 0), (0, 0, 1)), 'steel'))
        k.add('plate', g, 'steel')


def cartridge(g, M, L, r, slug='brass', case='brass'):
    """a round standing on its base along +z of M"""
    g.add(lathe([(0, 0), (r * 1.12, 0), (r * 1.12, L * .04), (r, L * .07), (r, L * .66), (r * .86, L * .70, slug), (r * .80, L * .84), (r * .42, L * .96), (0, L)], 10, M, case))


# ------------------------------------------------------------------ pistols
def courier():
    """Courier: flat, light, nothing on it to catch in a coat. A slide over a short barrel, walnut cheeks, a brass post horn's coil on the side."""
    k = Kit(muzzle=(.114, 0, .0020), mag=(hand(BUTT + _a * .050), np.stack([v3(0, 0, 1), v3(0, 1, 0), v3(-1, 0, 0)], 1)),
            moves=[dict(name='slide', at=(0, 0, 0), by='Fire', move=(-3.4, 0, 0), takes=.11)])
    g = Geo()
    g.add(_side([(.0900, -.0100), (.0900, -.0180), (.0840, -.0270), (.0100, -.0330), (-.0560, -.0400), (-.0680, -.0300), (-.0700, -.0170), (-.0660, -.0100)], .0200, .0024, 'steel'))
    g.add(_side([(-.0600, -.0160), (-.0660, -.0070), (-.0800, -.0080), (-.0860, -.0150), (-.0700, -.0260)], .0170, .0030, 'steel'))         # the beaver's tail over her thumb
    screws(g, ((.0560, -.0190, .0022), (-.0060, -.0250, .0026)), .0100)
    g.add(box(.0190, .0040, .0050, .0010, T(-.0400, .0112, -.0170), 'steel'))
    barrel(g, [(.0062, .0400), (.0062, .1050), (.0066, .1080), (.0066, .1140)], 14, z=.0020)
    k.add('frame', g, 'steel')
    g = Geo()
    guard(g, .0028)
    k.add('guard', g, 'steel')
    grip(k, .90, e=3.2)
    g = Geo()
    a = np.linspace(0, 4.4 * np.pi, 40)                                    # the post riders' horn, brass, let into both cheeks
    for s in (1, -1):
        m = BUTT + _a * .058 + v3(0, s * .0128, 0)
        g.add(tube([m + RT[:, 0] * (.0022 + .00032 * t) * np.cos(t) + _a * (.0022 + .00032 * t) * np.sin(t) for t in a], [.0008] * 40, 5, 'brass', n=40))
    b = BUTT + RT[:, 0] * .005 - _a * .0050
    g.add(box(.0400, .0250, .0050, .0016, frame(b, _a, RT[:, 0]), 'steel'))
    k.add('butt', g, 'brass')
    g = Geo()
    g.add(_side([(.1050, -.0090), (.1080, -.0050), (.1080, .0080), (.1010, .0125), (-.0560, .0145), (-.0680, .0110), (-.0700, -.0020), (-.0680, -.0090)], .0220, .0036, 'steel'))
    for x in np.linspace(-.0610, -.0410, 6):                               # where thumb and finger draw it back
        for s in (1, -1):
            g.add(box(.0016, .0014, .0150, .0004, T(x, s * .0112, .0010) @ R('Y', 8), 'steel'))
    g.add(box(.0260, .0010, .0085, .0004, T(-.0080, -.0110, .0055), 'bore'))
    g.add(box(.0050, .0026, .0044, .0008, T(.0950, 0, .0145), 'brass'))
    g.add(box(.0060, .0140, .0050, .0010, T(-.0560, 0, .0155), 'steel'))
    k.add('slide', g, 'steel', piece='slide')
    g = Geo()                                                              # the magazine: along +x, lips foremost
    g.add(box(.0860, .0150, .0230, .0022, None, 'steel'))
    g.add(box(.0050, .0200, .0320, .0016, T(-.0440, 0, 0), 'steel'))
    g.add(cyl(.0040, -.0090, .0100, .0014, 8, frame((.0440, 0, 0), (0, 0, -1), (0, 1, 0)), 'brass'))
    return k, g


# ------------------------------------------------------------------ revolvers
def _drum(k, g, at, r, L, n, off, flute=True):
    """a drum round the x axis at `at`: n chambers, brass heads showing behind"""
    x, y, z = at
    g.add(lathe([(0, -L / 2), (r - .0012, -L / 2), (r, -L / 2 + .0012), (r, L / 2 - .0060), (r - .0022, L / 2), (.0040, L / 2), (0, L / 2)], 30, X(x, y, z), 'steel'))
    for i in range(n):
        t = 2 * np.pi * i / n
        c, s = np.cos(t), np.sin(t)
        M = X(x, y + off * s, z + off * c)
        g.add(cyl(off * np.sin(np.pi / n) * .84, -L / 2 - .0016, -L / 2 + .0010, .0005, 12, M, 'brass'))
        g.add(cyl(off * np.sin(np.pi / n) * .24, -L / 2 - .0020, -L / 2 - .0010, .0002, 8, M, 'steel'))
        g.add(cyl(off * np.sin(np.pi / n) * .70, L / 2 - .0010, L / 2 + .0006, .0002, 12, M, 'bore'))
        if flute:
            u = t + np.pi / n
            g.add(box(L * .56, .0052, .0020, .0009, T(x + L * .13, y + (r - .0004) * np.sin(u), z + (r - .0004) * np.cos(u)) @ R('X', -np.degrees(u)), 'bore'))


def _rounds(n, off, L, r, slug='brass'):
    """a drum's worth of rounds on a star of spring steel, along +x"""
    g = Geo()
    for i in range(n):
        t = 2 * np.pi * i / n
        cartridge(g, X(-L / 2, off * np.sin(t), off * np.cos(t)), L, r, slug)
    g.add(cyl(off * .95, -L / 2 + .0010, -L / 2 + .0024, .0004, 18, X(), 'steel'))
    g.add(cyl(.0044, -L / 2 - .0100, -L / 2 + .0010, .0012, 10, X(), 'steel'))
    return g


def marshal():
    """Marshal: a long six-shot revolver, plated once. The drum swings out to the left on a crane; brass guard, a grip that curls into the palm."""
    AX, r, L = -.0125, .0205, .0420
    dx = -.0060
    k = Kit(muzzle=(.206, 0, 0), mag=((dx, 0, AX), np.eye(3)), on=1,
            moves=[dict(name='crane', at=(.0230, .0075, -.0370), by='Open', turn=(0, 0, -82)), dict(name='drum', at=(dx, 0, AX), by='Step', turn=(0, 0, 60), on=0)])
    g = Geo()
    g.add(_side([(.0350, .0098), (.0350, .0150), (.0280, .0172), (-.0350, .0172), (-.0420, .0150), (-.0420, .0098)], .0170, .0020, 'nickel'))
    g.add(_side([(-.0300, .0120), (-.0300, -.0390), (-.0400, -.0480), (-.0560, -.0480), (-.0660, -.0340), (-.0640, -.0180), (-.0480, .0050), (-.0420, .0120)], .0260, .0036, 'nickel'))
    g.add(_side([(.0350, .0120), (.0350, -.0360), (.0300, -.0420), (.0180, -.0420), (.0180, .0120)], .0220, .0026, 'nickel'))
    g.add(_side([(.0320, -.0350), (.0320, -.0420), (.0060, -.0470), (-.0440, -.0490), (-.0440, -.0350)], .0240, .0028, 'nickel'))
    screws(g, ((-.0420, -.0220, .0030), (-.0500, -.0390, .0026), (.0120, -.0415, .0024)), .0128, 'steel')
    g.add(_side([(-.0420, .0010), (-.0400, .0190), (-.0450, .0290), (-.0520, .0250), (-.0560, .0000)], .0080, .0014, 'steel'))
    g.add(_side([(-.0420, .0230), (-.0440, .0310), (-.0590, .0370), (-.0620, .0345), (-.0500, .0240)], .0084, .0014, 'steel'))
    k.add('frame', g, 'nickel')
    g = Geo()
    barrel(g, [(.0120, .0330), (.0120, .0380), (.0104, .0420), (.0092, .1920), (.0098, .1950), (.0098, .2060)], 18, mat='nickel')
    g.add(_side([(.0350, -.0050), (.1420, -.0060), (.1480, -.0100), (.1420, -.0170), (.0350, -.0200)], .0130, .0030, 'nickel'))      # the rod's housing
    g.add(box(.1560, .0056, .0040, .0010, T(.1140, 0, .0112), 'nickel'))
    g.add(_side([(.1980, .0110), (.1960, .0200), (.1900, .0205), (.1760, .0110)], .0030, .0008, 'steel'))
    k.add('barrel', g, 'nickel')
    g = Geo()
    guard(g, .0034, 'brass')
    k.add('guard', g, 'brass')
    grip(k, 1.04, long=.010)
    g = Geo()
    for s in (1, -1):
        g.add(cyl(.0066, 0, .0012, .0005, 14, frame(BUTT + _a * .078 + v3(0, s * .0136, 0), (0, s, 0), (1, 0, 0)), 'brass'))
        g.add(rivet(frame(BUTT + _a * .078 + v3(0, s * .0148, 0), (0, s, 0), (1, 0, 0)), .0022, 'steel'))
    b = BUTT + RT[:, 0] * .014 - _a * .0060
    g.add(ring(.0060, .0082, -.0013, .0013, .0006, 12, frame(b - _a * .0060, (0, 1, 0), (1, 0, 0)), 'brass'))
    g.add(cyl(.0060, -.0030, .0030, .0012, 10, frame(b, _a, RT[:, 0]), 'brass'))
    k.add('butt', g, 'brass')
    g = Geo()                                                              # the crane: an arm from the pin to the drum's axle, and the rod under the barrel
    g.add(_side([(.0168, -.0070), (.0168, -.0400), (.0228, -.0400), (.0228, -.0070)], .0100, .0016, 'steel', y0=.0070))
    g.add(cyl(.0038, .0160, .0330, .0008, 10, X(0, 0, AX), 'steel'))
    k.add('crane', g, 'steel', piece='crane')
    g = Geo()
    _drum(k, g, (dx, 0, AX), r, L, 6, .0125)
    k.add('drum', g, 'nickel', piece='drum')
    return k, _rounds(6, .0125, .0370, .0050)


def dromedary():
    """Dromedary: four chambers as wide as a thumb, a barrel like a drain. It breaks at the hinge under the barrel and throws all four out at once."""
    AX, r, L = -.0168, .0300, .0500
    dx = -.0020
    H = (.0480, 0, -.0430)
    k = Kit(muzzle=(.176, 0, 0), mag=((dx, 0, AX), np.eye(3)), on=1,
            moves=[dict(name='barrel', at=H, by='Open', turn=(-52, 0, 0)), dict(name='drum', at=(dx, 0, AX), by='Step', turn=(0, 0, 90), on=0)])
    g = Geo()
    g.add(_side([(-.0300, .0170), (-.0300, -.0440), (-.0400, -.0540), (-.0580, -.0540), (-.0720, -.0380), (-.0690, -.0160), (-.0540, .0080), (-.0440, .0170)], .0360, .0050, 'iron'))
    g.add(_side([(.0560, -.0370), (.0560, -.0500), (.0440, -.0560), (-.0440, -.0580), (-.0440, -.0480), (.0300, -.0480)], .0300, .0036, 'iron'))
    screws(g, ((-.0420, -.0180, .0040), (-.0560, -.0420, .0034), (.0100, -.0530, .0030)), .0165, 'brass')
    g.add(rivet(SIDE(H[0], 1, .0160, H[2]), .0068, 'brass'))
    g.add(rivet(SIDE(H[0], -1, .0160, H[2]), .0068, 'brass'))
    g.add(_side([(-.0480, .0040), (-.0470, .0250), (-.0520, .0360), (-.0600, .0330), (-.0640, .0020)], .0110, .0020, 'steel'))
    g.add(_side([(-.0490, .0280), (-.0520, .0380), (-.0700, .0460), (-.0740, .0425), (-.0580, .0290)], .0120, .0020, 'steel'))
    k.add('frame', g, 'iron')
    g = Geo()
    guard(g, .0042, 'iron', deep=.004)
    k.add('guard', g, 'iron')
    grip(k, 1.10, long=.006, e=2.8)
    p = [BUTT + _a * s + RT[:, 0] * f for s, f in ((.030, .001), (.034, .001), (.052, -.001), (.074, -.001), (.078, -.001))]
    k.loft('wrap', p, [(.0216, .0206, .0154, .0154), (.0236, .0226, .0174, .0174), (.0226, .0218, .0168, .0168), (.0218, .0210, .0164, .0164), (.0200, .0190, .0146, .0146)], 'canvas', e=2.5)
    g = Geo()
    b = BUTT + RT[:, 0] * .012 - _a * .0070
    g.add(lathe([(0, -.0040), (.0170, -.0040), (.0214, -.0010), (.0214, .0030), (.0170, .0054), (0, .0054)], 14, frame(b, _a, RT[:, 0]) @ S(1.14, .92, 1), 'iron'))
    k.add('butt', g, 'iron')
    g = Geo()                                                              # the barrel, eight-sided behind, with the strap over the drum and the latch
    g.add(prism([(.0210 * np.cos(np.radians(22.5 + 45 * i)), .0210 * np.sin(np.radians(22.5 + 45 * i))) for i in range(8)], .0660, .0020, X(.0260), 'steel'))
    barrel(g, [(.0192, .0900), (.0176, .0940), (.0172, .1500), (.0204, .1530), (.0204, .1740), (.0190, .1760)], 20)
    g.add(_side([(.0400, .0140), (.0400, .0220), (.0300, .0236), (-.0400, .0236), (-.0480, .0200), (-.0460, .0150)], .0200, .0024, 'steel'))
    g.add(cyl(.0052, -.0150, .0150, .0012, 10, frame((-.0400, 0, .0200), (0, 1, 0), (1, 0, 0)), 'brass'))
    g.add(_side([(.0260, -.0120), (.0360, -.0480), (.0440, -.0530), (.0540, -.0510), (.0580, -.0420), (.0880, -.0140)], .0200, .0030, 'steel'))
    g.add(cyl(.0046, -.0290, .0270, .0010, 10, X(0, 0, AX), 'steel'))
    g.add(box(.0070, .0044, .0084, .0012, T(.1640, 0, .0230), 'brass'))
    k.add('barrel', g, 'steel', piece='barrel')
    g = Geo()
    for x in (.1010, .1110, .1210):
        g.add(ring(.0165, .0196, x - .0022, x + .0022, .0007, 20, X(), 'brass'))
    k.add('bands', g, 'brass', piece='barrel')
    g = Geo()
    _drum(k, g, (dx, 0, AX), r, L, 4, .0168, False)
    g.add(ring(r - .0010, r + .0012, .0100, .0150, .0008, 30, X(dx, 0, AX), 'brass'))
    k.add('drum', g, 'steel', piece='drum')
    return k, _rounds(4, .0168, .0450, .0094, 'steel')


# ------------------------------------------------------------------ held with both hands
def sweeper():
    """Sweeper: a pump gun for doorways. A square receiver in chipped ochre, the tube under the barrel, a ribbed hand of walnut that slides on it,
    and five shells in a canvas loop on the side."""
    TB = -.0290
    k = Kit(muzzle=(.452, 0, 0), mag=(hand((-.0120, 0, -.0330)), gun((1, 0, 0))[:, None] * (1, 0, 0) + gun((0, 1, 0))[:, None] * (0, 1, 0) + gun((0, 0, 1))[:, None] * (0, 0, 1)), long=True, left=(.205, 0, -.0400),
            moves=[dict(name='pump', at=(.205, 0, TB), by='Pump', move=(-7.5, 0, 0), after=.24, takes=.46)])
    g = Geo()
    g.add(_side([(.0620, .0200), (.0620, -.0400), (.0540, -.0440), (-.0560, -.0440), (-.0980, -.0330), (-.1080, -.0130), (-.0980, .0080), (-.0740, .0200)], .0350, .0050, 'ochre'))
    k.add('receiver', g, 'ochre', dens=2.6)
    g = Geo()
    for s in (1, -1):
        g.add(box(.0620, .0014, .0250, .0006, T(.0060, s * .0176, -.0060), 'steel'))
    g.add(box(.0560, .0010, .0180, .0004, T(.0060, -.0186, -.0040), 'bore'))
    g.add(box(.0700, .0200, .0014, .0004, T(-.0040, 0, -.0444), 'bore'))
    screws(g, ((-.0420, -.0060, .0032), (-.0700, -.0240, .0032), (.0480, -.0320, .0028), (.0500, .0100, .0028)), .0174)
    g.add(cyl(.0044, -.0220, .0220, .0010, 10, frame((-.0540, 0, -.0420), (0, 1, 0), (1, 0, 0)), 'steel'))
    g.add(ring(.0118, .0170, .0600, .0700, .0014, 20, X(), 'steel'))
    guard(g, .0036, deep=.004)
    k.add('iron', g, 'steel')
    g = Geo()
    barrel(g, [(.0140, .0600), (.0130, .0720), (.0118, .4380), (.0132, .4400), (.0132, .4520)], 18)
    g.add(lathe([(.0112, .0600), (.0112, .3700), (.0128, .3716), (.0128, .3880), (.0100, .3930), (0, .3930)], 18, X(0, 0, TB), 'steel'))
    g.add(_side([(.3560, .0140), (.3660, .0140), (.3660, -.0420), (.3560, -.0420)], .0120, .0024, 'steel'))                          # the band that ties the two
    g.add(lathe([(0, 0), (.0030, .0004), (.0036, .0030), (.0020, .0060), (0, .0066)], 8, frame((.4440, 0, .0124), (0, 0, 1), (1, 0, 0)), 'brass'))
    g.add(box(.3500, .0050, .0030, .0010, T(.2500, 0, .0128), 'steel'))
    k.add('barrel', g, 'steel')
    k.loft('fore', [v3(x, 0, TB) for x in (.1380, .1430, .1700, .2050, .2400, .2660, .2720)], [(.0150, .0150), (.0186, .0180), (.0204, .0196), (.0196, .0188), (.0204, .0196), (.0186, .0180), (.0150, .0150)], 'walnut', piece='pump', e=2.4, x=(0, 1, 0), y=(0, 0, 1), nu=18, nv=16)
    g = Geo()
    for x in np.linspace(.1580, .2520, 9):
        g.add(ring(.0170, .0212, x - .0022, x + .0022, .0008, 18, X(0, 0, TB) @ S(1, .97, 1), 'steel' if x in (.1580, .2520) else 'walnut'))
    for s in (1, -1):
        g.add(box(.1100, .0030, .0070, .0008, T(.0900, s * .0140, -.0220), 'steel'))
    k.add('ribs', g, 'walnut', 'B', 'pump')
    grip(k, 1.02)
    stock(k, [(-.0900, 0, -.0120), (-.1050, 0, -.0130), (-.1700, 0, -.0230), (-.2700, 0, -.0400), (-.3500, 0, -.0520), (-.3640, 0, -.0535)],
          [(.0150, .0190), (.0166, .0220), (.0170, .0240), (.0190, .0380), (.0206, .0520), (.0200, .0510)])
    g = Geo()                                                              # the loops: canvas, with five of the same red shells
    g.add(box(.0960, .0030, .0400, .0010, T(-.0250, .0196, -.0110), 'canvas'))
    for i in range(5):
        x = -.0600 + i * .0175
        M = frame((x, .0300, -.0420), (0, 0, 1), (1, 0, 0))
        g.add(lathe([(0, 0), (.0104, 0), (.0104, .0026), (.0092, .0034), (.0092, .0170, 'red'), (.0090, .0560), (.0070, .0580), (0, .0580)], 10, M, 'brass'))
        g.add(ring(.0092, .0110, .0230, .0390, .0010, 10, M, 'canvas'))
    k.add('loops', g, 'canvas', 'B')
    shell = Geo()
    L, r = SHELL
    shell.add(lathe([(0, -L / 2), (r + .0016, -L / 2), (r + .0018, -L / 2 + .0022), (r, -L / 2 + .0030), (r, -L / 2 + .0170, 'red'), (r - .0002, L / 2 - .0030), (r - .0018, L / 2 - .0004), (r - .0040, L / 2, 'canvas'), (0, L / 2 - .0006)], 14, X(), 'brass'))
    return k, shell


def longreach():
    """Longreach: a surveyor's rifle, all length and patience. Walnut to the second band, a brass telescope set off to the left so that a clip of
    eight can be pressed in from above, a sling of canvas."""
    k = Kit(muzzle=(.700, 0, 0), mag=(hand((-.0100, 0, -.0020)), np.stack([gun((0, 0, -1)), gun((0, 1, 0)), gun((1, 0, 0))], 1)), long=True, left=(.235, 0, -.0300),
            moves=[dict(name='bolt', at=(0, 0, 0), by='Fire', move=(-5.2, 0, 0), takes=.13)])
    g = Geo()
    g.add(_side([(.0660, .0080), (.0660, -.0260), (.0400, -.0380), (-.0500, -.0400), (-.0920, -.0300), (-.1000, -.0100), (-.0900, .0070), (-.0740, .0130)], .0280, .0040, 'steel'))
    for s in (1, -1):
        g.add(_side([(.0660, .0050), (.0660, .0150), (.0400, .0170), (.0340, .0050)], .0060, .0014, 'steel', y0=s * .0110 + .0030))
    g.add(box(.0760, .0150, .0010, .0004, T(-.0110, 0, .0096), 'bore'))
    screws(g, ((-.0600, -.0180, .0030), (.0520, -.0160, .0028)), .0140)
    guard(g, .0034)
    k.add('receiver', g, 'steel')
    g = Geo()
    barrel(g, [(.0136, .0620), (.0128, .0800), (.0098, .3000), (.0082, .6600), (.0112, .6630), (.0112, .6980), (.0100, .7000)], 16)
    for x in (.6720, .6810, .6900):
        g.add(ring(.0100, .0118, x - .0014, x + .0014, .0004, 14, X(), 'bore'))
    g.add(_side([(.6480, .0070), (.6440, .0230), (.6390, .0230), (.6280, .0070)], .0030, .0006, 'steel'))
    g.add(ring(.0050, .0068, -.0040, .0040, .0008, 14, X(.6420, 0, .0220), 'steel'))
    k.add('barrel', g, 'steel')
    k.loft('fore', [v3(*p) for p in ((.0560, 0, -.0130), (.0640, 0, -.0140), (.1500, 0, -.0130), (.2300, 0, -.0120), (.3400, 0, -.0090), (.4180, 0, -.0070), (.4260, 0, -.0060))],
           [(.0150, .0180), (.0174, .0214), (.0180, .0210), (.0174, .0196), (.0150, .0164), (.0136, .0142), (.0110, .0116)], 'walnut', e=2.4, x=(0, 1, 0), y=(0, 0, 1), nu=18, nv=16)
    g = Geo()
    for x, w, h, z in ((.1900, .0186, .0214, -.0122), (.3960, .0148, .0160, -.0078)):
        g.add(ring(.90, 1.02, -.0060, .0060, .0010, 24, X(x, 0, z) @ S(h, w, 1), 'brass'))
    g.add(ring(.0060, .0084, -.0014, .0014, .0006, 12, frame((.3960, 0, -.0310), (0, 1, 0), (1, 0, 0)), 'brass'))
    k.add('bands', g, 'brass')
    # the telescope: brass, on two rings
    g = Geo()
    ys, zs = .0190, .0420
    g.add(lathe([(.0100, -.1300, 'bore'), (.0100, -.1340, 'brass'), (.0150, -.1340), (.0156, -.1320), (.0156, -.1000), (.0110, -.0860), (.0110, .0700), (.0150, .0860), (.0176, .0920), (.0176, .1240), (.0164, .1260), (.0130, .1260, 'bore'), (.0126, .1160)], 20, X(0, ys, zs), 'brass'))
    for x in (-.1310, .1170):
        g.add(cyl(.0128 if x > 0 else .0100, x - .0010, x, .0002, 16, X(0, ys, zs), 'glass'))
    for x in (-.0560, .0460):
        g.add(ring(.0106, .0136, x - .0070, x + .0070, .0012, 18, X(0, ys, zs), 'steel'))
        g.add(box(.0140, .0080, .0330, .0016, T(x, .0168, .0220), 'steel'))
        g.add(rivet(frame((x, ys, zs + .0132), (0, 0, 1), (1, 0, 0)), .0034, 'steel'))
    g.add(cyl(.0074, 0, .0110, .0014, 14, frame((-.0050, ys, zs + .0080), (0, 0, 1), (1, 0, 0)), 'brass'))
    k.add('glass', g, 'brass')
    grip(k, .98)
    stock(k, [(-.0860, 0, -.0110), (-.1000, 0, -.0120), (-.1700, 0, -.0230), (-.2300, 0, -.0290), (-.3300, 0, -.0430), (-.3760, 0, -.0490)],
          [(.0130, .0170), (.0146, .0200), (.0152, .0220), (.0186, .0370), (.0186, .0460), (.0176, .0500)])
    g = Geo()
    g.add(tube([(.3960, 0, -.0380), (.3000, .0040, -.0900), (.1000, .0060, -.1480), (-.1000, .0060, -.1720), (-.2500, .0040, -.1400), (-.3180, 0, -.0880)], [.0044] * 6, 6, 'canvas', n=30))
    k.add('sling', g, 'canvas', 'B')
    g = Geo()                                                              # the bolt, and its handle to the right
    g.add(lathe([(0, -.0560), (.0082, -.0560), (.0092, -.0540), (.0092, .0330), (.0080, .0350), (0, .0350)], 14, X(0, 0, .0040), 'steel'))
    g.add(tube([(.0160, -.0080, .0060), (.0160, -.0220, .0070), (.0130, -.0360, .0010)], [.0040, .0036, .0034], 8, 'steel', n=8))
    g.add(lathe([(0, -.0070), (.0060, -.0040), (.0074, 0), (.0060, .0040), (0, .0070)], 12, frame((.0120, -.0400, -.0010), (0, 1, 0), (1, 0, 0)), 'steel'))
    k.add('bolt', g, 'steel', piece='bolt')
    g = Geo()                                                              # the clip: +x goes down into the gun, two rows of four, their points along +z
    for i in range(4):
        for s in (1, -1):
            cartridge(g, T(-.0150 + i * .0100 + (.0050 if s > 0 else 0), s * .0048, -.0310), .0660, .0046)
    g.add(box(.0440, .0220, .0140, .0014, T(.0020, 0, -.0270), 'steel'))
    return k, g


def levy():
    """Levy: the conscript's automatic, stamped out by the thousand. Dark green sheet steel, a pierced jacket, a curved magazine, a stock bent
    from one strip."""
    k = Kit(muzzle=(.470, 0, 0), mag=(hand((.0400, 0, -.0900)), np.stack([gun((0, 0, 1)), gun((0, 1, 0)), gun((-1, 0, 0))], 1)), long=True, left=(.190, 0, -.0290),
            moves=[dict(name='bolt', at=(0, 0, 0), by='Fire', move=(-5.0, 0, 0), takes=.09)])
    g = Geo()
    g.add(_side([(.1080, .0180), (.1080, -.0290), (.1000, -.0350), (-.0500, -.0380), (-.1080, -.0300), (-.1180, -.0140), (-.1160, .0120), (-.1060, .0200)], .0310, .0050, 'green'))
    for s in (1, -1):                                                      # pressed ribs, for stiffness
        g.add(box(.1200, .0020, .0050, .0009, T(-.0250, s * .0156, -.0140), 'green'))
        g.add(box(.0500, .0020, .0050, .0009, T(-.0640, s * .0156, -.0240), 'green'))
    k.add('receiver', g, 'green', dens=2.6)
    g = Geo()
    g.add(box(.1100, .0010, .0074, .0003, T(.0080, -.0156, .0060), 'bore'))
    g.add(box(.0480, .0340, .0200, .0030, T(.0400, 0, -.0400), 'steel'))                                                              # the well
    g.add(box(.0070, .0120, .0200, .0014, T(.0100, 0, -.0500) @ R('Y', 12), 'steel'))
    screws(g, ((-.0900, -.0050, .0030), (-.0300, .0060, .0026), (.0900, -.0220, .0028)), .0154)
    guard(g, .0032)
    # sights: a hood in front, a leaf behind
    g.add(box(.0240, .0140, .0060, .0014, T(-.0700, 0, .0210), 'steel'))
    g.add(ring(.0036, .0062, -.0016, .0016, .0005, 12, X(-.0760, 0, .0290), 'steel'))
    g.add(ring(.0056, .0074, -.0060, .0060, .0008, 14, X(.3960, 0, .0280), 'steel'))
    g.add(_side([(.4080, .0080), (.4020, .0230), (.3900, .0230), (.3840, .0080)], .0060, .0014, 'steel'))
    g.add(ring(.0110, .0150, .3820, .4100, .0016, 16, X(), 'steel'))
    k.add('iron', g, 'steel')
    g = Geo()
    barrel(g, [(.0086, .1000), (.0084, .4150), (.0116, .4180), (.0116, .4680), (.0104, .4700)], 14)
    for x in (.4300, .4430, .4560):
        for s in (1, -1):
            g.add(box(.0060, .0010, .0090, .0004, T(x, s * .0114, .0010), 'bore'))
    for x in np.linspace(.1100, .3500, 9):                                 # the jacket
        g.add(ring(.0140, .0168, x - .0055, x + .0055, .0008, 16, X(), 'steel'))
    for t in (0, 60, 120, 180, 240, 300):
        c, s = np.cos(np.radians(t)), np.sin(np.radians(t))
        g.add(box(.2460, .0060, .0024, .0008, T(.2300, .0153 * s, .0153 * c) @ R('X', -t), 'steel'))
    k.add('jacket', g, 'steel')
    k.loft('fore', [v3(x, 0, z) for x, z in ((.1120, -.0180), (.1180, -.0190), (.1900, -.0190), (.2600, -.0180), (.2660, -.0170))], [(.0150, .0090), (.0176, .0116), (.0182, .0124), (.0172, .0110), (.0144, .0080)],
           'walnut', e=2.8, x=(0, 1, 0), y=(0, 0, 1), nu=12, nv=16)
    grip(k, .98, e=3.2, name='rubber')
    g = Geo()                                                              # one strip, bent
    p = [(-.1080, 0, -.0020), (-.2400, 0, -.0060), (-.3500, 0, .0000), (-.3640, 0, -.0080), (-.3660, 0, -.0600), (-.3560, 0, -.0720), (-.3300, 0, -.0680), (-.2000, 0, -.0400), (-.1100, 0, -.0230)]
    for s in (1, -1):
        g.add(tube([(x, s * .0085, z) for x, _, z in p], [.0042] * len(p), 7, 'steel', n=44))
    for x, z in ((-.2400, -.0060), (-.3650, -.0350), (-.2300, -.0465)):
        g.add(cyl(.0040, -.0085, .0085, .0008, 8, frame((x, 0, z), (0, 1, 0), (1, 0, 0)), 'steel'))
    g.add(box(.0080, .0340, .0820, .0030, T(-.3690, 0, -.0350), 'steel'))
    k.add('stock', g, 'steel')
    p = [(-.2000, 0, -.0020), (-.2060, 0, -.0025), (-.2700, 0, -.0045), (-.3200, 0, -.0020), (-.3260, 0, -.0015)]                           # a rag wound on it, where the cheek lies
    k.loft('rag', [v3(*q) for q in p], [(.0135, .0060), (.0155, .0085), (.0160, .0090), (.0155, .0085), (.0135, .0060)], 'canvas', e=2.4, x=(0, 1, 0), y=(0, 0, 1), nu=12, nv=14)
    g = Geo()
    g.add(box(.0500, .0030, .0060, .0010, T(.0180, -.0150, .0060), 'steel'))
    g.add(cyl(.0042, .0150, .0340, .0010, 8, frame((.0360, 0, .0060), (0, -1, 0), (1, 0, 0)), 'steel'))
    g.add(lathe([(0, 0), (.0058, .0008), (.0066, .0060), (.0040, .0100), (0, .0106)], 10, frame((.0360, -.0330, .0060), (0, -1, 0), (1, 0, 0)), 'steel'))
    k.add('bolt', g, 'steel', piece='bolt')
    g = Geo()                                                              # the magazine: +x up into the well, bent forward (-z) at its foot
    N = 7
    for i in range(N):
        t = i / (N - 1)
        x = .0560 - .1180 * t
        z = -.0330 * t * t
        g.add(box(.0225, .0210, .0370, .0024, T(x, 0, z) @ R('Y', -28 * t), 'steel'))
    for i in range(1, N - 1):
        t = (i + .5) / (N - 1)
        for s in (1, -1):
            g.add(box(.0040, .0012, .0240, .0005, T(.0560 - .1180 * t, s * .0108, -.0330 * t * t) @ R('Y', -28 * t), 'steel'))
    g.add(box(.0060, .0260, .0430, .0018, T(-.0700, 0, -.0400) @ R('Y', -30), 'steel'))
    g.add(cyl(.0042, -.0140, .0120, .0012, 8, frame((.0700, 0, 0), (0, 0, -1), (0, 1, 0)), 'brass'))
    return k, g


# ------------------------------------------------------------------ thrown
def handbomb():
    """Hand bomb: a fired clay pot full of powder and nails, netted with tarred cord so that it does not slip, a brass cap with its pull ring."""
    k = Kit()
    k.pieces = dict(frame=(v3(0, 0, 0), np.eye(3)))
    U = frame((0, 0, 0), (0, 0, 1), (1, 0, 0))
    rad = lambda z: .0400 * np.sqrt(max(1 - ((z + .004) / .0470) ** 2, 0.))
    g = Geo()
    zs = np.linspace(-.0440, .0330, 15)
    g.add(lathe([(0, -.0450)] + [(max(rad(z), .012), z) for z in zs] + [(.0190, .0370), (.0190, .0420), (.0160, .0440), (0, .0440)], 26, U, 'clay'))
    k.add('pot', g, 'clay', 'A')
    g = Geo()
    for i in range(7):                                                     # the net: cords crossing round the belly
        for s in (1, -1):
            t = np.linspace(-.0380, .0330, 14)
            a = 2 * np.pi * i / 7 + s * (t + .004) / .0470 * .85
            g.add(tube([((rad(z) + .0010) * np.cos(b), (rad(z) + .0010) * np.sin(b), z) for z, b in zip(t, a)], [.0017] * 14, 5, 'canvas', n=14))
    for z in (-.0370, .0330):
        g.add(ring(rad(z) - .0010, rad(z) + .0034, z - .0022, z + .0022, .0010, 24, U, 'canvas'))
    k.add('net', g, 'canvas', 'B')
    g = Geo()
    g.add(lathe([(.0120, .0400), (.0174, .0410), (.0174, .0480), (.0150, .0500), (.0100, .0510), (.0100, .0600), (.0080, .0620), (0, .0620)], 18, U, 'brass'))
    g.add(ring(.0088, .0112, -.0012, .0012, .0006, 16, frame((.0180, 0, .0590), (0, 1, 0), (1, 0, 0)), 'steel'))
    g.add(cyl(.0014, -.0130, .0100, .0004, 6, frame((0, 0, .0560), (1, 0, 0), (0, 1, 0)), 'steel'))
    g.add(prism([(-.0050, -.0200), (.0050, -.0200), (.0060, .0220), (-.0060, .0220)], .0024, .0008, frame((-.0190, 0, .0420) , (-1, 0, .25), (0, 1, 0)), 'brass'))
    k.add('cap', g, 'brass', 'A')
    return k, None


def ramcharge():
    """Ram charge: a flat iron drum on a stick, four hooks and a ring of pitch on its face. What it touches, it keeps."""
    k = Kit()
    k.pieces = dict(frame=(v3(0, 0, 0), np.eye(3)))
    U = frame((0, 0, 0), (0, 0, 1), (1, 0, 0))
    g = Geo()
    g.add(lathe([(0, .0560), (.0360, .0560), (.0500, .0600), (.0530, .0640), (.0530, .0980), (.0500, .1010), (.0360, .1010), (0, .1010)], 26, U, 'iron'))
    for i in range(10):
        t = 2 * np.pi * i / 10
        g.add(rivet(frame((.0530 * np.cos(t), .0530 * np.sin(t), .0700), (np.cos(t), np.sin(t), 0), (0, 0, 1)), .0034, 'steel'))
    k.add('can', g, 'iron')
    g = Geo()
    g.add(ring(.0526, .0546, .0790, .0920, .0006, 28, U, 'red'))
    k.add('band', g, 'red')
    g = Geo()
    g.add(lathe([(.0200, .1000), (.0440, .1000), (.0460, .1040), (.0420, .1100), (.0240, .1110), (.0200, .1060)], 22, U, 'pitch'))
    for i in range(4):
        t = np.pi / 4 + np.pi / 2 * i
        c, s = np.cos(t), np.sin(t)
        q = lambda r, z: (r * c, r * s, z)
        g.add(tube([q(.0490, .0900), q(.0600, .1000), q(.0640, .1140), q(.0570, .1260), q(.0470, .1270)], [.0036, .0036, .0032, .0024, .0010], 7, 'steel', n=12))
    k.add('hooks', g, 'steel')
    k.loft('handle', [v3(0, 0, z) for z in (-.0600, -.0540, -.0200, .0200, .0520, .0580)], [(.0130, .0130), (.0160, .0160), (.0140, .0140), (.0148, .0148), (.0150, .0150), (.0140, .0140)], 'walnut', e=2.1, x=(1, 0, 0))
    g = Geo()
    g.add(lathe([(0, -.0700), (.0110, -.0700), (.0170, -.0660), (.0170, -.0560), (.0150, -.0540), (0, -.0540)], 16, U, 'brass'))
    g.add(ring(.0070, .0092, -.0012, .0012, .0006, 14, frame((0, 0, -.0780), (0, 1, 0), (1, 0, 0)), 'steel'))
    k.add('cap', g, 'brass')
    return k, None


def module(name, make):
    """fills a kit's module: what the assembly line and the game ask of it"""
    k, _ = make()

    def build():
        q, shell = make()
        P = q.P
        if name in ('HandBomb', 'RamCharge'):                              # drawn in the hand's own axes: nothing to turn
            for p in P:
                p.done()
                p.W = {'root': np.ones(len(p.V))}
                p.P0 = p.V.copy()
            return P
        return q.done(shell)
    d = dict(build=build, KIT=k, PIECES=dict(k.pieces))
    if k.muzzle is not None:
        d.update(MUZZLE=k.muzzle, RT=RT)
        d['PIECES']['shell'] = (LAY, np.eye(3))
        d['MAG'] = k.mag
    return d
