"""Theodolite (Mech 06): crewed long-range reconnaissance and support machine. Joint layout, cylinders, shared surfaces.

A surveyor's instrument gone to war. Three stilt legs, each a pair of spars with a sliding staff below the knee, carry a three-lobed base
with levelling screws. On it turns the instrument itself: two unlike standards holding the axis of a very long truss-stayed gun, a wide
range-finder bar across the top with a head at either end, a parasol of nine leaves on a stalk behind, and one long arm that holds a banded
ranging staff. The cockpit is the plumb bob: a round-nosed gondola on a swing frame under the base, which swings out between the front legs
and down to the ground, always level, while its counterweight comes up.
1 unit = 1 m, Z up, faces -Y, the machine's left is +X.
"""
from kit import *
from mechkit import Surf

# ------------------------------------------------------------------ joints
J = dict(
    hull=(0, .35, 6.55), yaw=(0, .35, 7.42),
    hip=(1.02, -.42, 6.52), kne=(2.80, -1.78, 4.42), ank=(3.44, -2.27, .82),
    hip_b=(0, 1.72, 6.52), kne_b=(0, 4.06, 4.42), ank_b=(0, 5.20, .82),
    gun=(-.25, .35, 9.30), finder=(.60, .45, 10.86),
    sho=(1.42, -.30, 8.12), elb=(2.52, .52, 7.18), wri=(3.34, -.72, 7.30), staff=(3.44, -.98, 7.30),
    dish_mast=(.98, 1.30, 7.62), dish=(1.42, 1.98, 11.55),
    swing=(0, -1.27, 3.95), pod=(0, -1.27, 6.98), gyro=(-.15, 1.88, 8.20),
    wing=(.1, -2.5, 7.9), step=(.6, -2.5, 6.35), step_2=(.9, -2.5, 6.8),
)
J = {k: v3(*v) for k, v in J.items()}
C0 = J['hull'] * [1, 1, 0]                                        # the axis everything turns about


class Leg:
    """points and directions of one leg. k = 'f' the left front one (mirrored for the right), 'b' the one behind"""

    def __init__(self, k):
        t = '' if k == 'f' else '_b'
        self.k = k
        self.hip, self.kne, self.ank = J['hip' + t], J['kne' + t], J['ank' + t]
        self.TH, self.SH = unit(self.kne - self.hip), unit(self.ank - self.kne)
        self.LT, self.LS = float(np.linalg.norm(self.kne - self.hip)), float(np.linalg.norm(self.ank - self.kne))
        self.h = unit((self.kne - self.hip) * [1, 1, 0])         # outward, level
        self.w = v3(-self.h[1], self.h[0], 0)                    # level, across it
        ax = unit(np.cross(self.TH, self.SH))
        self.KAX = ax if np.dot(ax, self.w) > 0 else -ax
        self.TF = unit(np.cross(self.TH, self.KAX))
        self.TF = self.TF if self.TF[2] > 0 else -self.TF        # upper side of the thigh
        self.SF = unit(np.cross(self.SH, self.KAX))
        self.SF = self.SF if np.dot(self.SF, self.h) > 0 else -self.SF       # outer side of the shin

    def th(self, a, f=0., o=0.):
        return self.hip + self.TH * a + self.TF * f + self.KAX * o

    def sh(self, a, f=0., o=0.):
        return self.kne + self.SH * a + self.SF * f + self.KAX * o

    def g(self, a, z, o=0.):
        """level coordinates from the hip: out, height, across"""
        return self.hip + self.h * a + self.w * o + v3(0, 0, z)


LEGS = dict(f=Leg('f'), b=Leg('b'))

# ------------------------------------------------------------------ the gun: Z along the bore
GUN0 = J['gun']
GA = unit(v3(0, -1, .055))
GU = unit(np.cross(X, GA))
GU = GU if GU[2] > 0 else -GU
gp = lambda z, y=0., x=0.: GUN0 + GA * z + GU * y + X * x          # along the bore, up, to the machine's left
gf = lambda z, y=0., x=0.: fr(gp(z, y, x), GU, GA)                 # frame: Z along the bore, Y up
MUZ = 8.55

# ------------------------------------------------------------------ the range-finder bar: u from the machine's right to its left
FIN = J['finder']
BAR = [(-3.42, .20, 10.80), (-2.60, .33, 10.88), (-1.20, .42, 10.92), (.60, .45, 10.92), (1.45, .40, 10.88), (2.02, .30, 10.80)]
EYE_R, EYE_L = v3(-3.42, .20, 10.80), v3(2.02, .30, 10.80)

# ------------------------------------------------------------------ the parasol
DISH = J['dish']
DN = unit(v3(.16, -.80, .58))                                     # the way it looks
DF = frame(DISH, DN, X)
DISH_R = 1.62
PETALS = 9

# ------------------------------------------------------------------ the staff: straight up and down through the hand
ST = J['staff']
ST_UP, ST_DN = 5.05, 4.35                                         # how far it reaches above and below the grip
ST_SLIDE = 2.55                                                   # travel of the inner tube when it is planted

# ------------------------------------------------------------------ the gondola on its swing frame
SW, PV = J['swing'], J['pod']
SWR = PV[2] - SW[2]                                               # radius of the swing
pd = lambda x, y, z: PV + v3(x, y, z)                             # a point of the docked gondola from its axle
POD_L = 2.92
POD = Loft([pd(0, -.10, .02), pd(0, -.36, .04), pd(0, -.95, .07), pd(0, -1.60, .08), pd(0, -2.20, .05), pd(0, -2.62, -.02), pd(0, -POD_L, -.10)],
           [(.50, .50, .62, .70), (.68, .68, .78, .86), (.80, .80, .86, .94), (.81, .81, .87, .94), (.70, .70, .76, .80), (.48, .48, .52, .53), (.20, .20, .22, .22)],
           [3.0, 2.8, 2.5, 2.3, 2.15, 2.05, 2.0], x=X, phase=.25)
FLOOR = pd(0, 0, -.63)[2]                                         # top of the gondola's floor
SEAT = pd(0, -1.12, -.17)                                         # the pilot's hip point
DOOR_Y = (-.60, -2.02)                                            # the way in, on the left: from here to here along the gondola
DOOR_VT, DOOR_VM, DOOR_VB = .530, .748, .880                      # v of the roof hinge, of the split, and of the sill


def ur(S_, y):
    """u where a loft lying along -Y passes y"""
    a, b = 0., 1.
    for _ in range(40):
        c_ = (a + b) / 2
        if S_.path(np.interp(np.array([c_]), *S_.arcs))[0][1] > y:
            a = c_
        else:
            b = c_
    return (a + b) / 2


uq = lambda y: ur(POD, PV[1] + y)                                 # the same in gondola coordinates

# the gondola's loft runs towards -Y, so its v = 0 may be the crown: turn it until 0 is the keel and .75 the machine's left
_v = {k: min((0., .25, .5, .75), key=lambda v: -float(np.dot(POD.at(.5, v) - POD.path(np.interp(np.array([.5]), *POD.arcs))[0], d))) for k, d in (('dn', -Z), ('lf', X))}


class Turn(Surf):
    """a closed loft with its v re-counted: 0 keel, .25 right, .5 crown, .75 left"""

    def __init__(self, b, v0, sg):
        self.b, self.v0, self.sg = b, v0, sg
        self.sgn = b.sgn * sg

    def P(self, u, v):
        return self.b.P(u, self.v0 + self.sg * np.asarray(v, float))

    def N(self, u, v):
        return self.b.N(u, (self.v0 + self.sg * np.asarray(v, float)) % 1.)


HULL = Turn(POD, _v['dn'], 1 if abs((_v['dn'] + .75) % 1. - _v['lf']) < 1e-6 else -1)

DOOR_YM = (DOOR_Y[0] + DOOR_Y[1]) / 2
J['wing'] = HULL.at(uq(DOOR_YM), DOOR_VT, .034)                   # hinge of the upper leaf, just left of the crown
SILL = HULL.at(uq(DOOR_YM), DOOR_VB, .018)                        # hinge of the lower leaf
J['step'] = SILL
DCH = unit((HULL.at(uq(DOOR_YM), DOOR_VM) - HULL.at(uq(DOOR_YM), DOOR_VB)) * [1, 0, 1])      # up the lower leaf
DTN = unit(np.cross(DCH, Y))                                      # and square to its tread, into the cabin
DTN = DTN if DTN[0] < 0 else -DTN
DLEN = float(np.dot(HULL.at(uq(DOOR_YM), DOOR_VM) - SILL, DCH))
dq = lambda a, y, n=0.: v3(SILL[0], PV[1] + y, SILL[2]) + DCH * a + DTN * n        # a point of the tread: up from the hinge, along the gondola, inwards
HANDLE = SEAT + v3(.405, -.352, .311)                            # grip on the left wheel, mirrored for the right
RAIL_Y, RAIL_N = -1.83, .110                                                    # the hoop to hold on to turns about a line up the tread here
J['step_2'] = dq(.16, RAIL_Y, RAIL_N)


def pl(o, x, y):
    """frame from its X axis and roughly its Y axis"""
    x = unit(np.asarray(x, float))
    y = unit(np.asarray(y, float) - x * np.dot(x, y))
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, np.cross(x, y), o
    return M


# ------------------------------------------------------------------ hydraulic cylinders
CYL = {}
_c = lambda *a, **k: cyl_def(CYL, *a, **k)
for _k in 'fb':
    _l = LEGS[_k]
    _t, _p = ('_{S}', dict(pair=True)) if _k == 'f' else ('_B', {})
    for _i, _o in (('a', -.17), ('b', .17)):
        _c(f'lift{_i}_{_k}', 'hull', tuple(_l.g(-.06, -.86, _o)), 'thigh' + _t, tuple(_l.th(1.42, -.20, _o)), .078, (.90, 1.36), pin=tuple(_l.w), port=(0, 0, -1), ribs=2, **_p)
    _c(f'kne_{_k}', 'thigh' + _t, tuple(_l.th(_l.LT - 1.72, .0)), 'shin' + _t, tuple(_l.sh(.50, -.30)), .088, (.74, 1.24), pin=tuple(_l.KAX), port=tuple(_l.w), ribs=3, **_p)
_c('elev', 'yaw', (-.25, -.62, 7.74), 'gun', tuple(gp(1.02, -.30)), .090, (.86, 1.38), port=(1, 0, 0), ribs=2)
_UA, _FA = unit(J['elb'] - J['sho']), unit(J['wri'] - J['elb'])
AX = unit(np.cross(_UA, _FA))                                     # elbow axis of the staff arm
AX = AX if AX[2] > 0 else -AX
UN, FN = unit(np.cross(AX, _UA)), unit(np.cross(AX, _FA))          # sideways in the plane of the arm: away from the crook of the elbow
_out = J['elb'] - (J['sho'] + J['wri']) / 2
UN, FN = (UN if np.dot(UN, _out) > 0 else -UN), (FN if np.dot(FN, _out) > 0 else -FN)
LUA, LFA = float(np.linalg.norm(J['elb'] - J['sho'])), float(np.linalg.norm(J['wri'] - J['elb']))
ua = lambda a, n=0., o=0.: J['sho'] + _UA * a + UN * n + AX * o
fa = lambda a, n=0., o=0.: J['elb'] + _FA * a + FN * n + AX * o
UAD, FAD = _UA, _FA
_c('sho', 'yaw', (1.02, .52, 7.92), 'upperarm', tuple(ua(.78, .10, -.20)), .062, (.80, 1.26), pin=(0, 0, 1), port=(0, 1, 0), ribs=2)
_c('elb', 'upperarm', tuple(ua(.48, -.17, .14)), 'forearm', tuple(fa(.40, -.17, .14)), .058, (.80, 1.26), pin=tuple(AX), port=(0, 0, 1), ribs=2)
_c('dish', 'dish_mast', (1.33, 1.78, 10.62), 'dish', tuple(xf(DF, (0, -.42, -.26))), .045, (.90, 1.28), ribs=1, port=(1, 0, 0))

_wa = HULL.at(uq(-.655), .728, -.10)
_c('wing', 'pod', tuple(_wa), 'wing', tuple(J['wing'] * [1, 0, 1] + v3(.150, _wa[1], -.120)), .026, (.96, 1.36), pin=(0, 1, 0), ribs=1)

VIEWS = {
    'all': dict(views=[(0, 4), (38, 12), (90, 4), (180, 6), (215, 15), (-38, 12), (-90, 4), (20, 55)], size=(760, 760), target=(0, -.9, 6.4), scale=15.0, cols=4),
    'big': dict(views=[(-40, 6), (140, 12)], size=(1300, 1300), target=(0, -1.0, 6.5), scale=14.6, cols=2),
    'side': dict(views=[(90, 3), (-90, 3)], size=(1200, 1200), target=(0, -1.6, 6.5), scale=14.4, cols=2),
    'sil': dict(views=[(0, 3), (-38, 8), (90, 3), (142, 8)], size=(600, 600), target=(0, -.9, 6.4), scale=15.0, cols=4),
    'legs': dict(views=[(0, 4), (40, 14), (90, 4), (180, 4), (-40, 14), (215, 15)], size=(860, 800), target=(0, .8, 3.7), scale=9.6, cols=3),
    'leg': dict(views=[(52, 6), (0, 6), (150, 10), (-60, 12)], size=(860, 960), target=(2.4, -1.5, 3.6), scale=7.4, cols=2),
    'body': dict(views=[(0, 6), (45, 14), (90, 6), (180, 8), (-50, 14), (20, 62)], size=(860, 860), target=(0, .4, 8.6), scale=7.0, cols=3),
    'base': dict(views=[(30, 8), (180, 10), (90, 4), (-40, -18)], size=(900, 760), target=(0, .4, 6.7), scale=4.4, cols=2),
    'gun': dict(views=[(-90, 2), (-40, 16), (90, 4), (150, 20)], size=(1100, 700), target=(-.25, -2.8, 9.4), scale=12.4, cols=2),
    'breech': dict(views=[(-90, 6), (-130, 24), (130, 24), (180, 10)], size=(900, 760), target=(-.25, .8, 9.2), scale=4.4, cols=2),
    'head': dict(views=[(0, 4), (-40, 14), (40, 14), (180, 10)], size=(1100, 620), target=(-.7, .3, 10.8), scale=6.6, cols=2),
    'dish': dict(views=[(0, 0), (60, 10), (180, 0), (-120, 20)], size=(860, 860), target=(1.4, 1.9, 10.6), scale=5.6, cols=2),
    'arm': dict(views=[(0, 4), (60, 14), (120, 14), (90, 60)], size=(860, 860), target=(2.4, -.2, 7.6), scale=4.2, cols=2),
    'pod': dict(views=[(50, 10), (90, 2), (0, 4), (150, 14)], size=(960, 820), target=(0, -2.4, 6.6), scale=4.2, cols=2),
    'down': dict(views=[(50, 14), (90, 3), (20, 30), (160, 12)], size=(960, 860), target=(.4, -2.4, 1.5), scale=5.0, cols=2),
    'cock': dict(views=[(70, 24), (100, 10), (40, 40), (90, 50)], size=(900, 820), target=(0, -2.4, 1.0), scale=2.7, cols=2),
}
