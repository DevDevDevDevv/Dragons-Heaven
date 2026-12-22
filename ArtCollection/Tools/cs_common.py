"""Courser (Mech 04): crewed high-mobility assault machine. Joint layout, cylinders, shared surfaces.

A running animal rather than a man: one long spindle of a hull, pitched like a greyhound's back, slung between two very long three-part
legs that fold in a Z. Two engine pods of different size lie along its flanks behind the hips and swing to push or to brake; a tall
sickle sail stands over the left shoulder as shield and rudder, balanced by a long carbine under the right one. The sensor mask hangs low
ahead of the hull on a jointed neck, so the pilot looks over it. There is no ladder: the machine crouches, the belly opens and the pilot's
own seat comes down on a telescopic mast to fetch the pilot.
1 unit = 1 m, Z up, faces -Y, the machine's left is +X.
"""
from kit import *

# ------------------------------------------------------------------ joints
J = dict(
    pelvis=(0, .35, 5.20), chest=(0, .35, 5.55), chest_end=(0, -1.6, 5.75),
    neck=(0, -2.92, 5.22), head=(0, -3.62, 5.02), head_end=(0, -4.9, 4.86),
    tail=(0, 2.40, 6.16), tail_end=(0, 4.70, 6.92),
    hip=(1.04, .35, 5.20), kne=(1.34, -1.28, 4.02), hok=(1.50, 1.08, 2.22), toe=(1.54, -.12, .44), toe_end=(1.56, -1.10, .20),
    sho_l=(1.16, -.30, 6.10), elb_l=(1.86, .62, 5.22), wri_l=(1.80, -.78, 4.84), knu_l=(1.76, -1.20, 4.66),
    sho_r=(-1.18, -.20, 6.02), elb_r=(-2.16, .72, 5.02), wri_r=(-2.02, -.62, 4.46),
    nac_r=(-1.10, 1.18, 6.52), nac_l=(1.10, 1.30, 6.40), sail=(1.12, .46, 6.66),
)
J = {k: v3(*v) for k, v in J.items()}
HIP, KNE, HOK, TOE = J['hip'], J['kne'], J['hok'], J['toe']
THD, SHD, MTD = unit(KNE - HIP), unit(HOK - KNE), unit(TOE - HOK)
LTH, LSH, LMT = (float(np.linalg.norm(q)) for q in (KNE - HIP, HOK - KNE, TOE - HOK))
KAX = unit(np.cross(SHD, THD))                                    # knee axis, outboard
if KAX[0] < 0:
    KAX = -KAX


def out_of(d, ref):
    """unit vector square to d and to the knee axis, on the side of ref"""
    n = unit(np.cross(d, KAX))
    return n if np.dot(n, ref) > 0 else -n


THF, SHF, MTF = out_of(THD, (0, -.2, 1)), out_of(SHD, (0, -1, -1)), out_of(MTD, (0, -1, 1))     # top of the thigh, shin side, instep side
th = lambda a, f=0., o=0.: HIP + THD * a + THF * f + KAX * o
sh = lambda a, f=0., o=0.: KNE + SHD * a + SHF * f + KAX * o
mt = lambda a, f=0., o=0.: HOK + MTD * a + MTF * f + KAX * o

# ------------------------------------------------------------------ the hull: u nose to tail, v: 0 keel, .25 right, .5 crown, .75 left
HULL = Loft([(0, -3.36, 5.52), (0, -3.02, 5.58), (0, -2.30, 5.74), (0, -1.40, 5.87), (0, -.40, 5.97), (0, .60, 6.02), (0, 1.60, 6.08), (0, 2.42, 6.17)],
            [(.17, .17, .12, .13), (.42, .42, .32, .44), (.74, .74, .74, 1.00), (.91, .91, .88, 1.22), (.95, .95, .94, 1.10), (.88, .88, .90, .86), (.64, .64, .66, .60), (.34, .34, .36, .32)],
            [2.1, 2.15, 2.2, 2.25, 2.3, 2.3, 2.2, 2.1], x=X, phase=.25)


def uy(y, S_=HULL):
    """u where a loft lying along Y passes y"""
    a, b = 0., 1.
    for _ in range(40):
        c = (a + b) / 2
        if S_.path(np.interp(np.array([c]), *S_.arcs))[0][1] < y:
            a = c
        else:
            b = c
    return (a + b) / 2


# ------------------------------------------------------------------ cockpit and the seat lift
CAN_U = (uy(-2.86), uy(-.62))                                     # the canopy's patch of the hull
CAN_V = (.300, .700)
CAN_HINGE = (HULL.at(uy(-2.30), .300, .05) + HULL.at(uy(-.95), .300, .05)) / 2       # it swings open to the machine's right
DOOR_Y = (-2.52, -.64)                                            # belly doors, lapped over the edges of the opening
DOOR_X = .47
HOLE_Y, HOLE_X = (-2.46, -.70), .43
TRAY_Z = 5.21                                                     # tread of the lift's tray at rest
TRAY_Y = (-2.26, -.96)
SEAT = v3(0, -1.34, 5.60)                                         # the pilot's hip point
MAST_Y = -.80                                                     # the mast stands behind the seat
MAST_L = 1.68                                                     # length of a stage
MAST_S = 1.232                                                    # and how far each one runs
CROUCH = 1.40                                                     # how far the hull sinks for boarding



def vx(y, x):
    """v on the machine's right lower side where the hull is x wide at y"""
    a, b, u = 0., .25, uy(y)
    for _ in range(30):
        c = (a + b) / 2
        a, b = (c, b) if -HULL.at(u, c)[0] < x else (a, c)
    return (a + b) / 2


def belly(y, x, h=0.):
    """point of the hull's underside at y and x"""
    v = vx(y, abs(x))
    return HULL.at(uy(y), v if x < 0 else 1 - v, h)


# ------------------------------------------------------------------ the carbine: Z is the bore
GUN0 = J['wri_r']                                                 # it rides in a gimbal at the wrist
GA = unit(v3(.0, -1, -.012))
GM = fr(GUN0, v3(0, 0, 1), GA)
if GM[0, 0] < 0:
    GM = GM @ np.diag([-1., 1, 1, 1])
gp = lambda z, y=0., x=0.: GUN0 + GA * z + GM[:3, 1] * y + X * x   # along the bore, up, towards the hull
MUZ = 4.42

# ------------------------------------------------------------------ engine pods: axis, radius, length ahead of and behind the pivot
NR = dict(c=(-1.86, 1.25, 6.66), d=unit(v3(-.05, 1, -.16)), r=.56, f=1.45, b=1.95)
NL = [dict(c=(1.72, 1.42, 6.62), d=unit(v3(.05, 1, -.10)), r=.36, f=1.15, b=1.70), dict(c=(1.80, 1.52, 5.86), d=unit(v3(.06, 1, -.12)), r=.32, f=1.00, b=1.45)]

# ------------------------------------------------------------------ hydraulic cylinders
CYL = {}
_c = lambda *a, **k: cyl_def(CYL, *a, **k)
_c('hip', 'pelvis', (.86, 1.16, 5.34), 'thigh_{S}', tuple(th(.66, -.27, -.02)), .080, (.80, 1.26), pin=tuple(KAX), pair=True, port=(1, 0, 0))
_c('kne', 'thigh_{S}', tuple(th(.52, .30, .0)), 'shin_{S}', tuple(sh(-.30, .20, .0)), .085, (.80, 1.22), pin=tuple(KAX), pair=True, port=(1, 0, 0))
_c('hok', 'shin_{S}', tuple(sh(1.20, -.30, .0)), 'meta_{S}', tuple(mt(-.34, .13, .0)), .078, (.80, 1.24), pin=tuple(KAX), pair=True, port=(1, 0, 0))
_c('toe', 'meta_{S}', tuple(mt(.92, .22, .0)), 'foot_{S}', (1.56, -.56, .66), .058, (.78, 1.26), pin=tuple(KAX), pair=True, port=(1, 0, 0), ribs=2)

VIEWS = {
    'all': dict(views=[(0, 4), (38, 12), (90, 4), (180, 6), (215, 15), (-38, 12), (-90, 4), (20, 55)], size=(700, 700), target=(0, -.1, 4.9), scale=12.0, cols=4),
    'big': dict(views=[(-38, 7), (142, 12)], size=(1300, 1300), target=(0, -.1, 4.8), scale=11.6, cols=2),
    'side': dict(views=[(90, 3), (-90, 3)], size=(1200, 1100), target=(0, -.1, 4.8), scale=11.2, cols=2),
    'sil': dict(views=[(0, 3), (-38, 8), (90, 3), (142, 8)], size=(600, 600), target=(0, -.1, 4.9), scale=12.0, cols=4),
    'legs': dict(views=[(0, 4), (40, 10), (90, 4), (180, 4), (-90, 4), (210, 15)], size=(860, 860), target=(0, -.1, 2.7), scale=6.6, cols=3),
    'leg': dict(views=[(90, 4), (30, 10), (180, 8), (130, 20)], size=(860, 860), target=(1.4, -.1, 2.7), scale=6.0, cols=2),
    'body': dict(views=[(0, 4), (45, 14), (90, 4), (180, 10), (-50, 14), (20, 70)], size=(860, 760), target=(0, -.6, 6.0), scale=7.6, cols=3),
    'cock': dict(views=[(40, 30), (90, 6), (-10, 30), (30, -30)], size=(900, 820), target=(0, -1.6, 5.7), scale=3.6, cols=2),
    'gun': dict(views=[(-90, 2), (-50, 14), (-130, 14), (0, 4)], size=(1000, 700), target=(-2.0, -1.6, 4.8), scale=7.2, cols=2),
    'armL': dict(views=[(10, 4), (70, 8), (130, 8), (200, 10)], size=(700, 800), target=(1.6, -.2, 5.4), scale=3.8, cols=4),
    'back': dict(views=[(180, 8), (140, 20), (215, 20), (90, 8)], size=(860, 800), target=(0, 1.4, 6.8), scale=7.6, cols=2),
    'head': dict(views=[(0, 4), (45, 14), (-90, 4), (30, -20)], size=(860, 700), target=(0, -3.7, 5.1), scale=2.8, cols=2),
}
