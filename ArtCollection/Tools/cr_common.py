"""Carillon (Mech 03): crewed heavy assault and artillery machine. Joint layout, cylinders, shared surfaces.

A squat gun carriage that walks. Two bell-shaped hooves under heavy leg mantles carry a slewing ring; on the ring stands a hunched
trunk with the siege gun running right through it on the right-hand side: muzzle far out in front, breech and shell drum behind.
The pilot sits in an egg-shaped pod hung on the left front as the gun's counterweight. The right arm is not a hand but the gun's
forward steady; the left arm is a long three-clawed grab that lays shells into the drum. Three tall bell-tower petals rise from the
back: they are the propellant silos, standing clear of the crew so that a hit vents upwards.
1 unit = 1 m, Z up, faces -Y, the machine's left is +X.
"""
from kit import *

# ------------------------------------------------------------------ joints
YAW = 17.                                                        # the feet turn out
FOOT = v3(2.12, .10, 0)                                          # centre of the left hoof on the ground
LEG = T(*FOOT) @ R('Z', YAW)                                     # the left leg is built in this frame: x outboard, -y ahead
LEGI = np.linalg.inv(LEG)
J = dict(
    pelvis=(0, .30, 3.05), slew=(0, .30, 3.52), chest=(0, .30, 3.70), chest_end=(0, .30, 6.40),
    head=(-.50, -.42, 6.52), head_end=(-.50, -1.30, 6.70),
    trun=(-.92, -.40, 4.62), sho_l=(2.02, .42, 5.52), elb_l=(3.42, .66, 4.24), wri_l=(4.02, -.52, 2.84), knu_l=(4.10, -.80, 2.26),
    sho_r=(-2.16, .42, 5.52), elb_r=(-3.02, -.62, 4.52), wri_r=(-1.86, -2.62, 4.80),
)
J = {k: v3(*v) for k, v in J.items()}
HIPW = v3(1.02, .30, 3.02)                                       # left hip in the world ...
HIP = xf(LEGI, HIPW)                                             # ... and in the leg's own frame
KNE, ANK = v3(-.06, -.62, 2.06), v3(0, .16, .92)
TH, SH = unit(KNE - HIP), unit(ANK - KNE)
KAX = unit(np.cross(TH, SH))
if KAX[0] < 0:
    KAX = -KAX
TF, SF = unit(np.cross(TH, KAX)), unit(np.cross(SH, KAX))        # fronts of thigh and shin
th = lambda a, f=0., o=0.: HIP + TH * a + TF * f + KAX * o
sh = lambda a, f=0., o=0.: KNE + SH * a + SF * f + KAX * o
LTH, LSH = float(np.linalg.norm(KNE - HIP)), float(np.linalg.norm(ANK - KNE))

# ------------------------------------------------------------------ the gun: local Z is the bore, Y the gun's top, X towards the pod
TRUN = J['trun']
ELEV = 5.
GA = unit(v3(0, -cos(radians(ELEV)), sin(radians(ELEV))))
GM = fr(TRUN, v3(0, 0, 1), GA)
if GM[0, 0] < 0:                                                 # keep local X towards the machine's left
    GM = GM @ np.diag([-1., 1, 1, 1])
gp = lambda z, y=0., x=0.: TRUN + GA * z + GM[:3, 1] * y + X * x  # a point on the gun: along the bore, up, towards the pod
MUZ = 6.02                                                       # muzzle face, along the bore

# ------------------------------------------------------------------ the pilot's pod, an egg on its side. u: nose to tail, v: 0 keel, .25 right, .5 crown, .75 left
PC = v3(.98, 0, 0)
POD = Loft([(PC[0] + .02, -2.62, 4.60), (PC[0] + .02, -2.44, 4.70), (PC[0] + .01, -2.02, 4.90), (PC[0], -1.40, 5.02), (PC[0], -.70, 5.08), (PC[0] - .02, .10, 5.08)],
           [(.32, .32, .24, .20), (.58, .56, .50, .46), (.84, .80, .86, .80), (.96, .90, 1.00, .98), (.98, .92, 1.02, 1.02), (.88, .84, .92, .92)],
           [2.2, 2.25, 2.3, 2.35, 2.4, 2.4], x=X, phase=.25)
CAN_HINGE = v3(PC[0], -.86, 6.10)                                # the canopy's hinge line, across the crown
TRAY_HINGE = v3(PC[0], -2.10, 3.84)                              # the boarding tray turns forward about this line, half a turn, from under the pod
TRAY_L = 1.14                                                    # its length
LAD_HINGE = v3(PC[0], TRAY_HINGE[1] + TRAY_L - .05, 3.86)         # the ladder pack hangs on the tray's far edge
LAD_L = 1.42                                                     # one ladder stage
LAD_S = 1.18                                                     # and how far each slides out of the last
SEAT = v3(PC[0], -1.02, 4.62)                                    # the pilot's hip point

# ------------------------------------------------------------------ carapace: a wide low hood over the trunk
CARA = Arch([(-.05, 2.16, 4.86), (-.05, 2.34, 5.40), (-.05, 2.06, 6.06), (-.05, 1.34, 6.50), (-.05, .46, 6.62), (-.05, -.26, 6.46), (-.05, -.70, 6.20)], X,
            [(1.02, 1.00), (1.50, 1.46), (1.78, 1.74), (1.88, 1.86), (1.88, 1.84), (1.74, 1.70), (1.46, 1.44)],
            [(.30, .30), (.62, .62), (1.02, 1.02), (1.42, 1.42), (1.52, 1.50), (1.16, 1.10), (.62, .56)],
            n=[2.2, 2.3, 2.35, 2.4, 2.35, 2.3, 2.2], out=(0, .3, 1), amax=[86, 84, 80, 76, 74, 78, 84],
            bumps=[(.52, .17, .16, .10, .07), (.52, .84, .16, .10, .06), (.30, .5, .14, .10, .05)])

# ------------------------------------------------------------------ the three silo petals: root, tip side, sweep
PETALS = {
    'a': dict(c=[(-1.02, 1.50, 5.86), (-1.12, 1.86, 6.70), (-1.34, 2.36, 7.80), (-1.62, 2.86, 8.98), (-1.84, 3.10, 10.02), (-1.92, 3.12, 10.62)],
              r=[(.42, .30), (.72, .40), (.92, .42), (.84, .36), (.54, .25), (.16, .10)], tw=-24, mat='ivory'),
    'b': dict(c=[(.86, 1.56, 5.82), (1.02, 1.96, 6.56), (1.34, 2.44, 7.46), (1.70, 2.84, 8.40), (1.96, 3.00, 9.16), (2.06, 3.00, 9.58)],
              r=[(.40, .28), (.66, .37), (.82, .38), (.72, .32), (.45, .22), (.14, .09)], tw=26, mat='cream'),
    'c': dict(c=[(-.08, 1.92, 5.62), (-.06, 2.56, 6.06), (-.02, 3.22, 6.72), (.04, 3.74, 7.56), (.08, 3.96, 8.22)],
              r=[(.34, .24), (.52, .30), (.56, .29), (.40, .22), (.12, .08)], tw=0, mat='blue'),
}


def petal(k):
    q = PETALS[k]
    t = radians(q['tw'])
    return Loft(q['c'], q['r'], [2.3, 2.5, 2.6, 2.5, 2.3, 2.1][:len(q['c'])], x=(cos(t), sin(t), 0), y=(-sin(t), cos(t), 0), phase=.25)


# ------------------------------------------------------------------ the left hand: three claws round the palm. (root, knuckle, tip) each
HA = unit(J['knu_l'] - J['wri_l'])                               # the way the hand points
HF = frame(J['knu_l'], HA, (1, 0, 0))
CLAW = []
for _a in (90, 215, 325):
    _r = HF[:3, 0] * cos(radians(_a)) + HF[:3, 1] * sin(radians(_a))
    CLAW.append((J['knu_l'] + _r * .27 + HA * .02, J['knu_l'] + _r * .56 + HA * .44, J['knu_l'] + _r * .20 + HA * 1.10, _r))

# ------------------------------------------------------------------ hydraulic cylinders: rest eyes, and the bones they ride on
CYL = {}
_c = lambda *a, **k: cyl_def(CYL, *a, **k)
lw = lambda p: tuple(xf(LEG, p))
_kax = LEG[:3, :3] @ KAX
_c('kne', 'thigh_{S}', lw(th(.52, .34, .20)), 'shin_{S}', lw(sh(.36, .30, .20)), .100, (.80, 1.20), pin=_kax, pair=True, port=(1, 0, 0))
_c('ham', 'thigh_{S}', lw(th(.40, -.36, .0)), 'shin_{S}', lw(sh(.52, -.40, .0)), .100, (.80, 1.20), pin=_kax, pair=True, port=(0, 1, 0))
_c('ach', 'shin_{S}', lw(sh(.42, -.46, -.24)), 'foot_{S}', lw((-.22, 1.02, .62)), .085, (.80, 1.20), pin=LEG[:3, 0], pair=True, port=(0, 1, 0))
_c('ach2', 'shin_{S}', lw(sh(.42, -.46, .24)), 'foot_{S}', lw((.24, 1.02, .62)), .085, (.80, 1.20), pin=LEG[:3, 0], pair=True, port=(0, 1, 0))
_c('el_o', 'chest', (TRUN[0] - .46, -.92, 3.76), 'gun_pitch', tuple(gp(2.36, -.74, -.40)), .125, (.75, 1.25), port=(-1, 0, 0), ribs=2)
_c('el_i', 'chest', (TRUN[0] + .46, -.92, 3.76), 'gun_pitch', tuple(gp(2.36, -.74, .40)), .125, (.75, 1.25), port=(1, 0, 0), ribs=2)

VIEWS = {
    'all': dict(views=[(0, 4), (38, 12), (90, 4), (180, 4), (215, 15), (-38, 12), (-90, 4), (20, 55)], size=(700, 720), target=(0, -.7, 5.0), scale=13.2, cols=4),
    'big': dict(views=[(-34, 8), (146, 12)], size=(1300, 1400), target=(0, -.7, 5.0), scale=12.6, cols=2),
    'hero': dict(views=[(-34, 6)], size=(1500, 1600), target=(0, -.9, 4.9), scale=12.4, cols=1),
    'sil': dict(views=[(0, 3), (-35, 8), (90, 3), (145, 8)], size=(600, 640), target=(0, -.7, 5.0), scale=13.2, cols=4),
    'legs': dict(views=[(0, 4), (40, 10), (90, 4), (180, 4), (-40, 10), (210, 15)], size=(860, 640), target=(0, .1, 1.9), scale=7.6, cols=3),
    'leg': dict(views=[(20, 8), (100, 8), (190, 12), (-30, 10)], size=(860, 860), target=(2.1, .2, 1.8), scale=4.6, cols=2),
    'body': dict(views=[(0, 4), (40, 12), (180, 8), (215, 20), (-50, 12), (20, 60)], size=(860, 760), target=(0, -.4, 5.4), scale=7.2, cols=3),
    'gun': dict(views=[(-60, 8), (-90, 2), (-140, 15), (-20, 25)], size=(1000, 700), target=(-.9, -2.0, 4.7), scale=9.4, cols=2),
    'pod': dict(views=[(10, 6), (60, 14), (100, 4), (30, -20)], size=(860, 860), target=(.98, -1.3, 5.0), scale=4.0, cols=2),
    'cock': dict(views=[(28, 34), (75, 28)], size=(1000, 900), target=(.98, -1.3, 5.0), scale=3.0, cols=2),
    'armL': dict(views=[(10, 4), (70, 8), (130, 8), (200, 8)], size=(700, 900), target=(3.0, .1, 3.9), scale=5.6, cols=4),
    'armR': dict(views=[(-10, 6), (-60, 12), (-110, 8), (30, -10)], size=(860, 760), target=(-2.3, -.9, 5.0), scale=4.6, cols=2),
    'back': dict(views=[(180, 8), (140, 20), (215, 20), (180, 60)], size=(860, 900), target=(0, 1.8, 6.8), scale=8.4, cols=2),
    'head': dict(views=[(0, 4), (45, 14), (-50, 10), (160, 20)], size=(860, 700), target=(-.5, -.6, 6.8), scale=3.2, cols=2),
}
