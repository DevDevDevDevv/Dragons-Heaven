"""Gallowglass (Mech 02): asymmetrical heavy assault machine. Joint layout, cylinders, sockets.

A wide, low knuckle-walker. The right arm is the great arm: it reaches the ground and works as a third leg, carries a
pavise on its fore face that drops and plants as a wall, a bombard slung on its outer flank and a pile ram in the fist.
Two slender arms on the left: a gun on a balance arm and a clamp. A mortar organ and a tall stack on the back.
1 unit = 1 m, Z up, faces -Y, the machine's left is +X.
"""
from kit import *

J = dict(
    pelvis=(0, .35, 3.45), spine_1=(0, .42, 3.85), spine_2=(-.06, .38, 4.45), chest=(-.14, .28, 5.05), chest_end=(-.30, -.05, 6.30),
    neck=(.62, -.78, 5.72), head=(.70, -1.22, 5.66), head_end=(.74, -1.95, 5.40),
    gclav=(-1.05, .10, 5.75), gsho=(-2.55, .05, 5.95), gelb=(-3.45, .62, 3.80), gwri=(-3.38, -.85, 1.62), gknu=(-3.36, -1.42, .62),
    asho=(1.50, -.05, 5.50), aelb=(2.02, .28, 4.52), awri=(2.10, -.50, 3.92),
    csho=(1.22, -.42, 4.72), celb=(1.68, -.84, 4.02), cwri=(1.58, -1.46, 3.56),
    hip=(1.22, .35, 3.36), kne=(1.48, -.78, 2.06), ank=(1.54, .30, 1.00), ball=(1.58, -.52, .30),
)
J = {k: v3(*v) for k, v in J.items()}
GS, GE, GW, GK = J['gsho'], J['gelb'], J['gwri'], J['gknu']
UA, FA, HA = unit(GE - GS), unit(GW - GE), unit(GK - GW)        # along the great arm's upper arm, forearm, hand
EAX = unit(np.cross(UA, FA))                                    # elbow pin, pointing outboard
TOPF = unit(np.cross(FA, X))                                    # fore face of the forearm: forwards and up. The pavise rides here
OUTF = np.cross(FA, TOPF)                                       # outer flank of the forearm: the bombard hangs here
FRU = unit(np.cross(UA, X))                                     # front of the upper arm
OUTU = np.cross(UA, FRU)
BAX = unit(GS - J['gclav'])                                     # the boom's axis: the great shoulder swings about it
YD = unit(UA - BAX * (UA @ BAX))                                # where the arm hangs from that axis, seen along it
YT = np.cross(BAX, YD)                                          # and square to that: forwards
YZ = -.34                                                       # the yoke ring's station along the boom
# its one ear hangs under the boom, a little behind the arm: the only place that stays clear of the carapace's lip through the whole swing
YEAR = GS + BAX * -.40 + (YD * cos(radians(-13)) + YT * sin(radians(-13))) * .78
TOPH = unit(np.cross(HA, X))                                    # back of the hand (faces forwards and up)
OUTH = np.cross(HA, TOPH)
HIP, KNE, ANK, BALL = J['hip'], J['kne'], J['ank'], J['ball']
TH, SH, FT = unit(KNE - HIP), unit(ANK - KNE), unit(BALL - ANK)
TF, SF = unit(np.cross(TH, X)), unit(np.cross(SH, X))            # front of thigh, front of shin
ga = lambda s, f=0., o=0., t=0.: GS + UA * s + FRU * f + OUTU * o          # a point on the upper arm: along, front, out
KAX = unit(np.cross(TH, SH))                                            # the knee's pin: square to the plane the leg folds in (not quite X)
th = lambda a, f=0., o=0.: HIP + TH * a + TF * f + X * o                 # a point on the left thigh: along, front, outboard
sh = lambda a, f=0., o=0.: KNE + SH * a + SF * f + X * o                 # on the left shin
NF = unit(np.cross(X, FT))                                              # square to the foot in the leg's plane: back and down
HORN = ANK - FT * .70 * cos(radians(30)) + NF * .70 * sin(radians(30))    # tip of the hock lever the Achilles ram works
KLAT = .40                                                              # the knee ram stands this far outboard of the leg's centre plane
gf = lambda s, t=0., o=0.: GE + FA * s + TOPF * t + OUTF * o             # a point on the forearm: along, fore, out
OLEC = GE - FA * .56 * cos(radians(40)) - TOPF * .56 * sin(radians(40))    # tip of the elbow spur the great ram pushes
gh = lambda s, t=0., o=0.: GW + HA * s + TOPH * t + OUTH * o             # a point on the hand
# claws of the fist: two runners it walks on, and a thumb between them
KN = {'in': GK + X * .46, 'out': GK - X * .46}
PIP = {k: p + v3(0, -.38, -.40) for k, p in KN.items()}
TIP = {k: p + v3(0, .85, -.05) for k, p in PIP.items()}
TH0 = GK + TOPH * .42
TH1 = TH0 + v3(0, -.24, -.45)
TH2 = TH1 + v3(0, .28, -.26)
RAM0, RAM1 = gh(.18), GK + HA * .30
# pavise
PAV0, PAV1 = gf(.42, .60), gf(3.20, .60)
PAV_DROP = .95                                                   # how far it slides down the forearm to plant
# bombard
BOM0, BOM1 = gf(.95, -.02, .70), gf(2.80, -.02, .70)
# gun arm (a balance arm: two parallel links keep the elbow block level)
ASH, AEL, AWR = J['asho'], J['aelb'], J['awri']
AH = unit(v3(AEL[0] - ASH[0], AEL[1] - ASH[1], 0))               # the arm's plane, horizontally
AN = np.cross(AH, Z)                                             # its hinge axis
AD = AH * -.20 + Z * .16                                         # offset of the second link
GUNF = v3(0, -1, 0)
GUNO = AWR + v3(0, -.20, -.29)                                 # the gun's own datum: it hangs under a ball head at the end of the arm
# clamp arm
CSH, CEL, CWR = J['csho'], J['celb'], J['cwri']
CU, CF = unit(CEL - CSH), unit(CWR - CEL)
CAX = unit(np.cross(CU, CF))
# organ and stack
STACK0, STACK1 = v3(1.12, 1.12, 5.55), v3(1.20, 1.42, 9.25)
ORG = v3(.20, 1.98, 5.70)
OD = unit(v3(0, -.5, .866))
HOOK = v3(1.58, .92, 8.42)

# ---------------------------------------------------------------- cylinders
CYL = {}
_c = lambda *a, **k: cyl_def(CYL, *a, **k)
_c('wl', 'pelvis', (.44, -.06, 3.80), 'chest', (.62, -.34, 4.98), .090, (.80, 1.20), port=(0, -1, 0))
_c('wr', 'pelvis', (-.44, -.06, 3.80), 'chest', (-.78, -.34, 5.04), .090, (.80, 1.20), port=(0, -1, 0))
_c('org', 'chest', (ORG[0] + .50, 1.86, 5.27), 'organ', ORG + OD * .40 + X * .50, .045, (.70, 1.30), pin=X, ribs=2, port=(0, 1, 0))
# great arm: three struts about the shoulder ball, one on the elbow lever, one behind the wrist, one that drops the pavise
_c('gsa', 'g_yoke', YEAR, 'g_upper', ga(1.85, -.20, -.66), .10, (.70, 1.35), pin=YT, port=(1, 0, 0))
_c('gtri', 'g_upper', ga(.95, -.64), 'g_fore', OLEC, .11, (.72, 1.30), pin=EAX, port=-FRU)
_c('pav', 'g_fore', gf(.35, .40), 'pavise', gf(1.63, .51), .07, (.95, 1.95), pin=X, ribs=2, barrel=.62)
# small arms
_c('ael', 'a_base', ASH + AH * -.02 + Z * -.32 + AN * .21, 'a_upper', ASH + (AEL - ASH) * .85 + AN * .21, .040, (.70, 1.35), pin=AN, ribs=2)
_c('afo', 'a_elbow', AEL + AD + AN * .19, 'a_fore', AEL + v3(0, 0, -.16) + (AWR - AEL - v3(0, 0, -.16)) * .60 - X * .13, .040, (.70, 1.35), pin=X, ribs=2)
_c('cel', 'c_upper', CSH + CU * .46 - np.cross(CAX, CU) * .02 - CAX * .29, 'c_fore', CEL + CF * .30 - np.cross(CAX, CF) * .02 - CAX * .29, .045, (.70, 1.35), pin=CAX, ribs=2)
# legs
_c('kne', 'thigh_{S}', th(.40, -.10) + KAX * KLAT, 'shin_{S}', sh(.45, -.10) + KAX * KLAT, .09, (.70, 1.30), pin=KAX, pair=True, port=(0, 1, 0))
_c('ach', 'shin_{S}', sh(.85, -.38), 'foot_{S}', HORN, .08, (.72, 1.30), pair=True, port=(0, 1, 0))
# working ranges measured over every clip (gg_fit.py strokes), as shortest and longest over rest length
STROKE = {
    'wl': (0.77, 1.14),   # slack +0.245 m
    'wr': (0.83, 1.22),   # slack +0.339 m
    'org': (0.85, 1.02),   # slack +0.407 m
    'gsa': (0.91, 1.13),   # slack +0.560 m
    'gtri': (0.81, 1.29),   # slack +0.168 m
    'pav': (0.98, 1.76),   # slack +0.070 m
    'ael': (0.89, 1.07),   # slack +0.424 m
    'afo': (0.72, 1.02),   # slack +0.150 m
    'cel': (0.90, 1.04),   # slack +0.443 m
    'kne_L': (0.71, 1.10),   # slack +0.188 m
    'kne_R': (0.71, 1.10),   # slack +0.188 m
    'ach_L': (0.72, 1.17),   # slack +0.076 m
    'ach_R': (0.72, 1.17),   # slack +0.076 m
}
for _k, _v in STROKE.items():
    if _k in CYL:
        CYL[_k]['stroke'] = _v

# ---------------------------------------------------------------- sockets: where a game attaches effects
SOCK = {
    'muzzle_bombard': ('bombard', BOM1 + FA * .06, FA), 'muzzle_gun': ('a_barrel', GUNO + GUNF * 2.44, GUNF), 'eject_gun': ('a_gun', GUNO + v3(-.26, -.20, -.06), -X),
    'muzzle_organ': ('organ', ORG + OD * 1.62, OD), 'ram_tip': ('g_ram', RAM1 + HA * .06, HA), 'lantern_light': ('lantern', HOOK + v3(0, 0, -.36), -Z),
    'exhaust': ('chest', STACK1 + v3(0, 0, .10), Z), 'step_L': ('foot_L', v3(1.60, -.80, 0), -Z), 'step_R': ('foot_R', v3(-1.60, -.80, 0), -Z), 'step_fist': ('g_hand', v3(GK[0], -1.30, 0), -Z),
}

VIEWS = {
    'all': dict(views=[(0, 4), (38, 12), (90, 4), (180, 4), (215, 15), (-38, 12), (-90, 4), (20, 55)], size=(700, 700), target=(-.6, -.1, 4.5), scale=11.5, cols=4),
    'big': dict(views=[(-32, 9), (148, 12)], size=(1300, 1300), target=(-.6, -.1, 4.5), scale=11.0, cols=2),
    'sil': dict(views=[(0, 3), (-35, 8), (90, 3), (145, 8)], size=(600, 640), target=(-.6, -.1, 4.5), scale=11.5, cols=4),
    'body': dict(views=[(0, 4), (40, 12), (180, 6), (215, 20), (-50, 12), (20, 60)], size=(800, 800), target=(-.3, .2, 5.6), scale=6.8, cols=3),
    'head': dict(views=[(0, 0), (45, 8), (90, 0), (-45, 8)], size=(800, 700), target=(.7, -1.4, 5.6), scale=2.6, cols=2),
    'arm': dict(views=[(0, 2), (-60, 8), (-120, 8), (180, 4), (60, 6), (-90, 50)], size=(700, 900), target=(-3.2, -.2, 3.4), scale=7.6, cols=3),
    'fist': dict(views=[(0, 5), (-60, 15), (180, 10), (-90, -30), (90, 5), (0, 80)], size=(800, 800), target=(-3.36, -1.2, 1.0), scale=3.8, cols=3),
    'left': dict(views=[(0, 2), (60, 8), (120, 8), (-40, 5)], size=(800, 800), target=(1.8, -.9, 4.5), scale=4.6, cols=2),
    'legs': dict(views=[(0, 4), (40, 10), (90, 4), (180, 4), (-40, 10), (210, 15)], size=(760, 760), target=(0, 0, 2.0), scale=5.4, cols=3),
    'foot': dict(views=[(0, 10), (45, 25), (90, 5), (200, 15)], size=(800, 600), target=(1.56, -.2, .6), scale=3.0, cols=2),
    'back': dict(views=[(180, 8), (140, 20), (215, 20), (180, 60)], size=(800, 800), target=(.2, 1.2, 6.2), scale=6.5, cols=2),
}
CLIPVIEW = dict(views=[(-38, 10), (-90, 3)], size=(430, 380), target=(-.5, -.6, 4.2), scale=13.0)
