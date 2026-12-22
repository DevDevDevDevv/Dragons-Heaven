"""Thresher (Mech 05): crewed heavy close-combat machine. Joint layout, cylinders, shared surfaces.

A quarry animal in plate. A wide humped hull of overlapping lames stands on four short, enormously thick legs, each under its own domed
pauldron and ending in a cross of stamping pads. Out of the right of its back grows a two-part crane arm with a counterweight at its elbow,
and at the end of that hangs the weapon: a six-metre toothed sickle with a saw chain running round its rim. A short clamp arm under the
prow holds what the sickle is to cut; a flywheel on the left flank stores the energy for the chain; a hail mortar on the left shoulder
clears the approach. The crew way is at the tail: the rear shell lifts, stairs fold out of the tail door, and the pilot's chair comes back
on rails and turns round to be sat in.
1 unit = 1 m, Z up, faces -Y, the machine's left is +X.
"""
from kit import *
from mechkit import Surf


class Ruled(Surf):
    """straight lines between two curves A(u) and B(u), each given as knots"""

    def __init__(self, A, B, out=(0, 0, 1)):
        self.A, self.B = np.asarray(A, float), np.asarray(B, float)
        self.sgn = 1.0
        a = np.array([.5])
        if np.dot(Surf.N(self, a, a)[0], np.asarray(out, float)) < 0:
            self.sgn = -1.0

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        k = np.linspace(0, 1, len(self.A))
        a, b = (np.stack([np.interp(u, k, Q_[:, i]) for i in range(3)], -1) for Q_ in (self.A, self.B))
        return a + (b - a) * v[..., None]


# ------------------------------------------------------------------ joints
J = dict(
    hull=(0, 0, 4.15), neck=(-.80, -2.92, 3.62), head=(-.92, -3.62, 3.34), head_end=(-.92, -4.5, 3.26),
    hip_f=(1.62, -1.60, 3.70), kne_f=(3.10, -2.12, 3.50), ank_f=(3.16, -2.12, .74),
    hip_h=(1.62, 1.58, 3.60), kne_h=(2.92, 2.08, 3.37), ank_h=(2.98, 2.08, .70),
    sho=(1.02, -2.66, 3.33), elb=(1.50, -3.95, 3.02), wri=(.98, -5.12, 3.03), jaw=(.90, -5.42, 3.11),
    b0=(-1.20, -.30, 6.57), b1=(-1.20, 1.55, 8.95), b2=(-1.20, -2.35, 10.00),
    tur=(1.02, -.86, 6.19), mor=(1.02, -.98, 6.69),
)
J = {k: v3(*v) for k, v in J.items()}


class Leg:
    """points and directions of one left leg. k = 'f' ahead, 'h' behind; q scales its armour"""

    def __init__(self, k, q):
        self.k, self.q = k, q
        self.hip, self.kne, self.ank = J['hip_' + k], J['kne_' + k], J['ank_' + k]
        self.TH, self.SH = unit(self.kne - self.hip), unit(self.ank - self.kne)
        self.LT, self.LS = float(np.linalg.norm(self.kne - self.hip)), float(np.linalg.norm(self.ank - self.kne))
        self.h = unit((self.kne - self.hip) * [1, 1, 0])         # outward, level: the way this leg faces
        self.w = v3(-self.h[1], self.h[0], 0)                    # level, across it (towards the tail on the left)
        ax = unit(np.cross(self.TH, self.SH))
        self.KAX = ax if np.dot(ax, self.w) > 0 else -ax         # knee axis, towards the tail
        self.TF = unit(np.cross(self.TH, self.KAX))              # top of the thigh
        if self.TF[2] < 0:
            self.TF = -self.TF
        self.SF = unit(np.cross(self.SH, self.KAX))              # outer face of the shin
        if np.dot(self.SF, self.h) < 0:
            self.SF = -self.SF

    def th(self, a, f=0., o=0.):
        return self.hip + self.TH * a + self.TF * f + self.KAX * o

    def sh(self, a, f=0., o=0.):
        return self.kne + self.SH * a + self.SF * f + self.KAX * o

    def g(self, a, z, o=0.):
        """level coordinates from the hip: out, height, across"""
        return self.hip + self.h * a + self.w * o + v3(0, 0, z)


LEGS = dict(f=Leg('f', 1.0), h=Leg('h', .88))

# ------------------------------------------------------------------ the hull: u nose to tail, v: 0 keel, .25 right, .5 crown, .75 left
HULL = Loft([(0, -3.45, 4.10), (0, -3.05, 4.17), (0, -2.2, 4.27), (0, -1.1, 4.35), (0, .1, 4.35), (0, 1.2, 4.25), (0, 2.2, 4.07), (0, 3.0, 3.91)],
            [(.72, .72, .42, .40), (1.25, 1.25, .80, .85), (1.80, 1.80, 1.12, 1.42), (2.10, 2.10, 1.28, 1.80), (2.18, 2.18, 1.30, 1.85), (2.00, 2.00, 1.24, 1.62), (1.58, 1.58, 1.08, 1.24), (1.14, 1.14, .92, .90)],
            [2.2, 2.2, 2.3, 2.4, 2.5, 2.7, 3.0, 3.2], x=X, phase=.25)


def uy(y, S_=HULL):
    """u where a loft lying along Y passes y"""
    a, b = 0., 1.
    for _ in range(40):
        c_ = (a + b) / 2
        if S_.path(np.interp(np.array([c_]), *S_.arcs))[0][1] < y:
            a = c_
        else:
            b = c_
    return (a + b) / 2


def top(x, y, h=0.):
    """point of the hull's upper side at x, y"""
    a, b, u = .25, .5, uy(y)
    for _ in range(30):
        c_ = (a + b) / 2
        a, b = (a, c_) if -HULL.at(u, c_)[0] < abs(x) else (c_, b)
    v = (a + b) / 2
    return HULL.at(u, v if x < 0 else 1 - v, h)


# ------------------------------------------------------------------ cockpit: a steel cabin in the after hull
FLOOR = 3.19                                                      # top of the treads
CAB = Loft([(0, -.86, 4.17), (0, .3, 4.21), (0, 1.35, 4.17), (0, 2.96, 4.05)], [(.98, .98, 1.045, 1.05), (1.00, 1.00, 1.085, 1.12), (.98, .98, 1.045, 1.08), (.84, .84, .925, .74)], 3.4, x=X, phase=.25)
SEAT = v3(0, .30, 3.69)                                           # the pilot's hip point, driving
SLIDE = .98                                                       # the chair's run towards the tail
LID_Y, LID_V = (1.34, 2.98), (.315, .685)
LID_HINGE = HULL.at(uy(1.30), .5, .10)
CROUCH = 1.15

# ------------------------------------------------------------------ stairs folded into the tail door
SILL = v3(0, 3.02, 3.15)                                          # the door's hinge
LEAN = 9.                                                         # closed, it leans towards the cabin by this
SLOPE = 46.                                                       # and open it goes down at this
RUN = LEAN + 90 + SLOPE
DUP = unit(v3(0, -sin(radians(LEAN)), cos(radians(LEAN))))        # along the closed door, from the hinge
DIN = unit(np.cross(DUP, X))                                      # its inner face, towards the cabin
if DIN[1] > 0:
    DIN = -DIN
dp = lambda s, n=0., x=0.: SILL + DUP * s + DIN * n + X * x        # a point of the closed door: along it, inwards, across
ST_L, ST_S = 1.70, 1.10                                           # length of a flight, and how far the lower one runs out
TREADS = [(1, .24), (1, .585), (1, .93), (1, 1.275), (2, .52), (2, .865), (2, 1.21)]       # flight, place along it

# ------------------------------------------------------------------ crane arm and sickle, all in the plane x = BX
B0, B1, B2 = J['b0'], J['b1'], J['b2']
BX = B0[0]
bd1, bd2 = unit(B1 - B0), unit(B2 - B1)
bn1, bn2 = unit(np.cross(X, bd1)), unit(np.cross(bd2, X))
bn1, bn2 = (bn1 if bn1[1] < 0 else -bn1), (bn2 if bn2[2] > 0 else -bn2)       # bn1: the forward face of the mast; bn2: the top of the jib
bm = lambda a, n=0., x=0.: B0 + bd1 * a + bn1 * n + X * x
bj = lambda a, n=0., x=0.: B1 + bd2 * a + bn2 * n + X * x
LB1, LB2 = float(np.linalg.norm(B1 - B0)), float(np.linalg.norm(B2 - B1))
SICKLE = Loft([(BX, -3.10, 9.85), (BX, -4.15, 9.73), (BX, -5.30, 9.17), (BX, -6.25, 8.13), (BX, -6.78, 6.77), (BX, -6.86, 5.45), (BX, -6.72, 4.65)],
              [(.46, .075), (.52, .080), (.55, .080), (.52, .078), (.44, .070), (.28, .056), (.08, .040)], 7., phase=.25,
              x=[unit(v3(0, *q)) for q in ((.10, 1), (-.32, 1), (-.62, .78), (-.90, .44), (-1, .16), (-1, -.03), (-1, -.14))])

# ------------------------------------------------------------------ hydraulic cylinders
CYL = {}
_c = lambda *a, **k: cyl_def(CYL, *a, **k)
for _k in 'fh':
    _l = LEGS[_k]
    _q = _l.q
    for _i, _o in (('a', -.36 * _q), ('b', .36 * _q)):
        _c(f'lift{_i}_{_k}', 'hull', tuple(_l.g(-.42, -.62, _o)), 'thigh_' + _k + '_{S}', tuple(_l.th(_l.LT * .62, -.40 * _q, _o)), .115 * _q, (.92, 1.34), pin=tuple(_l.w), pair=True, port=(0, 0, -1), ribs=2)
        _c(f'kne{_i}_{_k}', 'thigh_' + _k + '_{S}', tuple(_l.th(_l.LT - 1.06 * _q, .05, _o * 1.78)), 'shin_' + _k + '_{S}', tuple(_l.sh(1.06 * _q, .05, _o * 1.78)), .092 * _q, (.62, 1.03), pin=tuple(_l.KAX), pair=True, port=tuple(_l.w * (1 if _i == 'b' else -1)), ribs=2)
for _i, _x in (('l', .34), ('r', -.34)):
    _c('mast_' + _i, 'boom_yaw', (BX + _x, -1.10, 6.41), 'boom_1', tuple(bm(1.52, .30, _x)), .125, (.78, 1.12), port=(_x, 0, 0), ribs=3)
    _c('jib_' + _i, 'boom_1', tuple(bm(1.30, -.36, _x * .82)), 'boom_2', tuple(bj(-.86, -.20, _x * .82)), .100, (.88, 1.22), port=(_x, 0, 0), ribs=3)
# the clamp arm: shoulder, elbow and the jaws
UA, FA = unit(J['elb'] - J['sho']), unit(J['wri'] - J['elb'])
EAX = unit(np.cross(FA, UA))                                      # elbow axis, across the arm
EAX = EAX if EAX[0] > 0 else -EAX
UN, FN = unit(np.cross(EAX, UA)), unit(np.cross(EAX, FA))
UN, FN = (UN if UN[2] > 0 else -UN), (FN if FN[2] > 0 else -FN)    # upper faces of upper arm and forearm
LUA, LFA = float(np.linalg.norm(J['elb'] - J['sho'])), float(np.linalg.norm(J['wri'] - J['elb']))
ua = lambda a, n=0., o=0.: J['sho'] + UA * a + UN * n + EAX * o
fa = lambda a, n=0., o=0.: J['elb'] + FA * a + FN * n + EAX * o
HD_ = unit(J['jaw'] - J['wri'])                                   # the way the hand points
HA_ = EAX                                                         # the jaws' axis
HN_ = unit(np.cross(HA_, HD_))
HN_ = HN_ if HN_[2] > 0 else -HN_
hd = lambda a, n=0., o=0.: J['wri'] + HD_ * a + HN_ * n + HA_ * o
JAW_U, JAW_L = hd(.34, .20), hd(.34, -.20)                        # their two hinges
_c('sho', 'hull', tuple(J['sho'] + v3(.0, .52, .02)), 'upperarm', tuple(ua(.62, -.27)), .085, (.80, 1.25), pin=tuple(EAX), port=(1, 0, 0), ribs=2)
_c('elb', 'upperarm', tuple(ua(.36, .30)), 'forearm', tuple(fa(.26, .30)), .080, (.84, 1.12), pin=tuple(EAX), port=(1, 0, 0), ribs=2)
_c('jawu', 'hand', tuple(hd(-.22, .30)), 'jaw_upper', tuple(hd(.52, .46)), .055, (.84, 1.16), pin=tuple(HA_), port=(1, 0, 0), ribs=1)
_c('jawl', 'hand', tuple(hd(-.22, -.30)), 'jaw_lower', tuple(hd(.52, -.46)), .055, (.84, 1.16), pin=tuple(HA_), port=(1, 0, 0), ribs=1)
_c('wrist', 'boom_2', tuple(bj(2.05, .42)), 'sickle', tuple(B2 + v3(0, -.20, .56)), .085, (.82, 1.15), port=(1, 0, 0), ribs=2)

VIEWS = {
    'all': dict(views=[(0, 4), (38, 12), (90, 4), (180, 6), (215, 15), (-38, 12), (-90, 4), (20, 55)], size=(760, 760), target=(0, -1.6, 5.2), scale=13.6, cols=4),
    'big': dict(views=[(-40, 8), (138, 14)], size=(1300, 1300), target=(0, -1.4, 5.2), scale=13.4, cols=2),
    'side': dict(views=[(90, 3), (-90, 3)], size=(1200, 1200), target=(0, -1.8, 5.3), scale=12.4, cols=2),
    'sil': dict(views=[(0, 3), (-38, 8), (90, 3), (142, 8)], size=(600, 600), target=(0, -1.6, 5.2), scale=13.6, cols=4),
    'legs': dict(views=[(0, 4), (40, 14), (90, 4), (180, 4), (-40, 14), (215, 15)], size=(900, 700), target=(0, 0, 2.9), scale=9.2, cols=3),
    'leg': dict(views=[(60, 6), (0, 6), (150, 10), (-60, 12)], size=(900, 860), target=(2.7, -1.9, 2.6), scale=6.0, cols=2),
    'body': dict(views=[(0, 4), (45, 16), (90, 4), (180, 12), (-50, 16), (20, 70)], size=(860, 760), target=(0, -.2, 5.0), scale=8.8, cols=3),
    'tail': dict(views=[(180, 10), (150, 24), (90, 4), (215, 16)], size=(900, 860), target=(0, 2.9, 2.8), scale=6.2, cols=2),
    'door': dict(views=[(180, 6), (150, 20)], size=(1100, 1000), target=(0, 2.4, 4.1), scale=4.6, cols=2),
    'cock': dict(views=[(180, 34), (165, 50), (205, 34), (178, 14)], size=(900, 820), target=(0, 1.0, 2.7), scale=2.9, cols=2),
    'boom': dict(views=[(-90, 3), (-50, 14), (90, 3), (180, 14)], size=(1000, 860), target=(-1.2, -2.3, 8.4), scale=9.6, cols=2),
    'arm': dict(views=[(0, 4), (60, 12), (100, 4), (-50, 20)], size=(860, 760), target=(.4, -4.2, 3.7), scale=4.6, cols=2),
    'head': dict(views=[(0, 4), (-45, 14), (-90, 4), (30, -20)], size=(860, 700), target=(-.4, -3.4, 4.2), scale=3.4, cols=2),
    'wing': dict(views=[(90, 4), (40, 24), (140, 24), (0, 10)], size=(860, 760), target=(1.3, -.1, 5.9), scale=5.0, cols=2),
}

# ------------------------------------------------------------------ small things several modules share
FLY = v3(2.50, .04, 4.72)                                         # hub of the flywheel on the left flank
RAIL_P = .86                                                      # length of the stair rail's posts
RAIL_A, RAIL_B = dp(.10, .10), dp(.80, .10)
