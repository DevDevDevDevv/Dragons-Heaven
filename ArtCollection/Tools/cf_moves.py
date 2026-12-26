"""How the Castellan fights with Curfew. Every movement is a few key poses on a clock from 0 to 1; the same table drives the pictures here and,
written out as DHSwordMoves.inl by 'cf_moves.py export', the game. Poses are given in the Castellan's own coordinates at rest and are carried by
his chest: where the right fist is, which way the blade points, which way its edge looks.

channels: fist 3, blade as a quaternion 4, two hands, lies in the rack, hand on the grip, rack swung out, chest yaw pitch roll, hips ahead up yaw
pitch, how far the left arm obeys, its wrist 3, the way its elbow points 3"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cf_common import *
from ca_rig import hd, HD, HXa, HYa
import ca_rig, mechpose as mp

N = 25
CH = dict(P=0, Q=3, two=7, rack=8, hand=9, swing=10, chest=11, hip=14, left=18, L=19, pole=22)
M_ = v3(-1, 1, 1)
GP = hd(.60, -.205, 0)                                            # middle of the grip in the left hand
SHR, ELR, WRR = SHO * M_, ELB * M_, WRI * M_


def rot(B, E):
    """sword frame: blade along -Y, edge along -Z"""
    B = unit(np.asarray(B, float))
    E = np.asarray(E, float)
    E = unit(E - B * np.dot(E, B))
    M = np.eye(3)
    M[:, 1], M[:, 2] = -B, -E
    M[:, 0] = np.cross(M[:, 1], M[:, 2])
    return M


def toq(M):
    w = np.sqrt(max(1 + M[0, 0] + M[1, 1] + M[2, 2], 0)) / 2
    x = np.sqrt(max(1 + M[0, 0] - M[1, 1] - M[2, 2], 0)) / 2
    y = np.sqrt(max(1 - M[0, 0] + M[1, 1] - M[2, 2], 0)) / 2
    z = np.sqrt(max(1 - M[0, 0] - M[1, 1] + M[2, 2], 0)) / 2
    return np.array([np.copysign(x, M[2, 1] - M[1, 2]), np.copysign(y, M[0, 2] - M[2, 0]), np.copysign(z, M[1, 0] - M[0, 1]), w])


def tom(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


OUT, PUL = (3.12, .50, 5.80), (.7, .5, -.5)                       # the shield arm thrown back to balance a cut; its elbow
COVER = (2.05, -1.25, 6.75)


def K(t, P, B, E, two=0, chest=(0, 0, 0), hip=(0, 0, 0, 0), L=OUT, pole=PUL, left=1, rack=0, hand=1, swing=0):
    return t, np.concatenate([P, toq(rot(B, E)), [two, rack, hand, swing], chest, hip, [left], L, unit(v3(*pole))])


READY = ((-1.95, -1.45, 6.30), (.34, -.84, -.42), (.15, -.35, -.92))
HILT = (tuple(G0 + v3(-.9, .05, .35)), tuple(BD), tuple(-BU))
MOVES = dict(
    ready=(1.0, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                 K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    draw=(1.0, [K(0, *HILT, rack=1, hand=0, left=0),
                K(.20, *HILT, rack=1, hand=.45, swing=8, chest=(24, 6, 0), hip=(0, -.10, 6, 2)),
                K(.42, *HILT, rack=1, hand=1, swing=24, chest=(40, 9, 3), hip=(0, -.20, 10, 3)),
                K(.60, (-.35, -2.30, 7.20), (.62, .10, -.42), (.30, -.55, -.75), swing=24, chest=(24, 4, 0), hip=(.1, -.16, 4, 2)),
                K(.78, (-1.75, -2.10, 7.70), (.35, -.72, .50), (.1, -.6, -.8), swing=12, chest=(-10, 0, 0), hip=(.1, -.12, -4, 0)),
                K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    cut1=(.95, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                K(.32, (-2.15, -.70, 9.45), (-.34, .42, .84), (.30, -.86, .42), chest=(-34, -5, -3), hip=(-.15, -.05, -10, -4), L=(2.3, -1.3, 6.4)),
                K(.44, (-1.35, -2.70, 8.60), (-.12, -.62, .77), (.42, -.72, -.55), chest=(-8, 6, 0), hip=(.25, -.25, -2, 3), L=(2.8, -.3, 6.0)),
                K(.53, (-.25, -2.75, 7.10), (.52, -.82, -.20), (.45, .06, -.90), chest=(20, 11, 3), hip=(.40, -.42, 8, 6)),
                K(.66, (.20, -2.00, 6.40), (.88, -.22, -.42), (.10, .70, -.72), chest=(36, 12, 5), hip=(.42, -.46, 14, 7)),
                K(1, (.10, -2.00, 6.70), (.90, -.38, -.20), (-.10, -.55, -.80), chest=(34, 8, 3), hip=(.20, -.34, 12, 4))]),
    cut2=(.90, [K(0, (.10, -2.00, 6.70), (.90, -.38, -.20), (-.10, -.55, -.80), chest=(34, 8, 3), hip=(.20, -.34, 12, 4)),
                K(.26, (.20, -2.10, 7.20), (.90, -.30, .28), (-.30, -.95, 0), chest=(42, 5, 2), hip=(0, -.30, 15, 2)),
                K(.42, (-.80, -2.95, 7.55), (.58, -.81, .10), (-.80, -.58, -.05), chest=(16, 6, -2), hip=(.30, -.38, 4, 4)),
                K(.52, (-2.05, -2.75, 7.75), (-.08, -.99, .12), (-.95, .06, .30), chest=(-14, 5, -4), hip=(.40, -.40, -8, 4)),
                K(.66, (-2.75, -1.70, 8.05), (-.72, -.62, .30), (-.25, -.05, .96), chest=(-36, 2, -5), hip=(.34, -.32, -14, 1)),
                K(1, (-2.35, -1.35, 8.20), (-.62, .30, .72), (-.10, -.85, .40), chest=(-30, 0, -2), hip=(.10, -.24, -10, 0))]),
    cut3=(1.20, [K(0, (-2.35, -1.35, 8.20), (-.62, .30, .72), (-.10, -.85, .40), chest=(-30, 0, -2), hip=(.10, -.24, -10, 0)),
                 K(.32, (-1.55, -1.45, 9.15), (-.36, .52, .78), (.0, -.83, .55), two=1, chest=(-20, -11, 0), hip=(-.25, .02, -6, -7)),
                 K(.45, (-.95, -2.75, 8.70), (-.06, -.62, .78), (.02, -.78, -.62), two=1, chest=(-6, 4, 0), hip=(.25, -.25, -2, 5)),
                 K(.53, (-.52, -2.70, 7.10), (.02, -.96, -.26), (0, .26, -.96), two=1, chest=(2, 18, 0), hip=(.55, -.62, 0, 13)),
                 K(.60, (-.42, -2.30, 6.25), (.03, -.80, -.60), (0, .60, -.80), two=1, chest=(4, 24, 0), hip=(.62, -.66, 0, 16)),
                 K(.80, (-.42, -2.30, 6.30), (.03, -.81, -.58), (0, .58, -.81), two=1, chest=(4, 22, 0), hip=(.55, -.62, 0, 15)),
                 K(1, (-1.10, -2.00, 6.40), (.20, -.86, -.46), (.05, .30, -.90), two=.3, chest=(-2, 10, 0), hip=(.2, -.45, 0, 6))]),
    raise_=(1.0, [K(0, (-1.55, -1.45, 9.15), (-.36, .52, .78), (.0, -.83, .55), two=1, chest=(-22, -10, 0), hip=(-.22, -.10, -6, -6)),
                  K(.5, (-1.58, -1.38, 9.35), (-.34, .66, .67), (.0, -.75, .66), two=1, chest=(-28, -15, 0), hip=(-.40, .02, -8, -10)),
                  K(1, (-1.58, -1.38, 9.35), (-.34, .66, .67), (.0, -.75, .66), two=1, chest=(-28, -15, 0), hip=(-.40, .02, -8, -10))]),
    slam=(1.45, [K(0, (-1.58, -1.38, 9.35), (-.34, .66, .67), (.0, -.75, .66), two=1, chest=(-28, -15, 0), hip=(-.40, .02, -8, -10)),
                 K(.16, (-1.15, -2.35, 9.35), (-.12, -.20, .97), (.02, -.96, -.20), two=1, chest=(-10, -2, 0), hip=(.10, -.10, -3, 0)),
                 K(.24, (-.70, -2.90, 8.00), (0, -.93, .36), (0, -.36, -.93), two=1, chest=(0, 14, 0), hip=(.55, -.50, 0, 11)),
                 K(.31, (-.42, -2.25, 6.15), (.03, -.76, -.65), (0, .65, -.76), two=1, chest=(5, 27, 0), hip=(.75, -.80, 0, 19)),
                 K(.62, (-.42, -2.25, 6.20), (.03, -.77, -.64), (0, .64, -.77), two=1, chest=(5, 25, 0), hip=(.70, -.76, 0, 18)),
                 K(1, (-1.30, -1.90, 6.40), (.24, -.86, -.44), (.08, .10, -.92), two=.2, chest=(-4, 8, 0), hip=(.15, -.40, 0, 5))]),
    thrust=(.85, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                  K(.24, (-2.25, -.75, 7.55), (.58, -.81, .06), (.22, .12, -.96), chest=(-38, 2, 0), hip=(-.25, -.36, -12, 3), L=(2.0, -1.7, 6.9), pole=(1, .1, -.5)),
                  K(.42, (-1.93, -2.80, 7.85), (-.59, -.80, -.04), (.33, -.30, -.89), chest=(26, 13, 0), hip=(.70, -.60, 12, 11), L=(2.7, 1.1, 6.1)),
                  K(.62, (-1.90, -2.76, 7.80), (-.57, -.82, -.04), (.34, -.28, -.89), chest=(24, 12, 0), hip=(.65, -.56, 11, 10), L=(2.7, 1.0, 6.1)),
                  K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    # the finishing blow: from over the head back beside the hip, in through the middle of the other one, leant upon, drawn out again
    finish=(1.8, [K(0, (-1.58, -1.38, 9.35), (-.34, .66, .67), (.0, -.75, .66), two=1, chest=(-28, -15, 0), hip=(-.40, .02, -8, -10)),
                  K(.20, (-2.25, -.75, 7.55), (.58, -.81, .06), (.22, .12, -.96), chest=(-38, 2, 0), hip=(-.40, -.44, -12, 3), L=(2.0, -1.7, 6.9), pole=(1, .1, -.5)),
                  K(.31, (-1.93, -2.80, 7.85), (-.59, -.80, -.04), (.33, -.30, -.89), chest=(26, 13, 0), hip=(.78, -.66, 12, 12), L=(2.7, 1.1, 6.1)),
                  K(.52, (-1.96, -2.84, 7.70), (-.63, -.77, -.04), (.31, -.32, -.89), chest=(30, 17, 0), hip=(.92, -.78, 12, 15), L=(2.7, 1.1, 6.1)),
                  K(.68, (-2.25, -.75, 7.55), (.50, -.86, .06), (.23, .10, -.96), chest=(-34, 2, 0), hip=(-.30, -.42, -11, 3), L=(2.0, -1.7, 6.9), pole=(1, .1, -.5)),
                  K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    # the last blow, in two beats: the open left hand against the other one's shoulder, which winds the sword back by itself, and the blade through its middle. .20 and .40 stand in DHMechSword.cpp too
    execute=(2.1, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                   K(.10, (-1.75, -1.90, 7.05), (.30, -.72, .30), (.16, -.40, -.90), chest=(24, 6, 2), hip=(-.30, -.55, 8, 6), L=(2.55, -.95, 7.15), pole=(1, .5, -.4)),
                   K(.20, (-2.25, -.85, 7.45), (.56, -.82, .06), (.22, .12, -.96), chest=(-34, 9, 0), hip=(.62, -.50, -12, 11), L=(1.55, -3.55, 8.35), pole=(1, .2, -.5)),
                   K(.29, (-2.25, -.75, 7.55), (.58, -.81, .06), (.22, .12, -.96), chest=(-38, 4, 0), hip=(.30, -.56, -13, 6), L=(2.0, -2.5, 7.75), pole=(1, .1, -.5)),
                   K(.40, (-1.93, -2.80, 7.85), (-.59, -.80, -.04), (.33, -.30, -.89), chest=(26, 13, 0), hip=(.86, -.68, 12, 13), L=(2.7, 1.1, 6.1)),
                   K(.57, (-1.96, -2.84, 7.70), (-.63, -.77, -.04), (.31, -.32, -.89), chest=(30, 17, 0), hip=(.94, -.78, 12, 15), L=(2.7, 1.1, 6.1)),
                   K(.70, (-2.25, -.75, 7.55), (.50, -.86, .06), (.23, .10, -.96), chest=(-34, 2, 0), hip=(-.10, -.42, -11, 3), L=(2.0, -1.7, 6.9), pole=(1, .1, -.5)),
                   K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    guard=(1.0, [K(0, (-1.55, -2.10, 6.85), (.52, -.30, .80), (-.25, -.95, -.18), chest=(-4, 5, 0), hip=(-.05, -.42, 0, 3), L=(1.20, -2.10, 7.35), pole=(1, -.35, -.18)),
                 K(1, (-1.55, -2.10, 6.85), (.52, -.30, .80), (-.25, -.95, -.18), chest=(-4, 5, 0), hip=(-.05, -.42, 0, 3), L=(1.20, -2.10, 7.35), pole=(1, -.35, -.18))]),
    sheathe=(1.25, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                    K(.24, (-1.55, -2.10, 7.70), (.35, -.72, .50), (.1, -.6, -.8), swing=20, chest=(-4, 0, 0), hip=(0, -.12, 0, 0)),
                    K(.46, (-.35, -2.30, 7.35), (.62, .10, -.42), (.30, -.55, -.75), swing=24, chest=(24, 4, 0), hip=(0, -.16, 6, 2)),
                    K(.66, *HILT, rack=1, hand=1, swing=24, chest=(40, 9, 3), hip=(0, -.20, 10, 3)),
                    K(.74, *HILT, rack=1, hand=1, swing=22, chest=(38, 9, 3), hip=(0, -.20, 9, 3)),
                    K(.88, *HILT, rack=1, hand=.35, swing=4, chest=(16, 4, 1), hip=(0, -.08, 4, 1)),
                    K(1, *HILT, rack=1, hand=0, left=0)]),
    # ---- the duel. An upward cut from low on the right, drawn while it gives ground
    rise=(.95, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                K(.30, (-2.35, -.75, 6.05), (-.30, .52, -.62), (.25, -.80, -.55), chest=(-32, 12, 4), hip=(-.10, -.55, -10, 6), L=(2.2, -1.5, 6.6)),
                K(.43, (-1.40, -2.65, 6.20), (.10, -.86, -.50), (.20, -.48, .85), chest=(-6, 10, 2), hip=(.25, -.50, -2, 5), L=(2.7, -.4, 6.1)),
                K(.53, (-.45, -2.80, 7.70), (.42, -.70, .58), (-.10, .60, .79), chest=(18, 0, -2), hip=(.40, -.20, 8, -1)),
                K(.66, (.05, -2.10, 8.90), (.55, .02, .83), (-.35, .92, .20), chest=(32, -8, -4), hip=(.32, .02, 13, -6)),
                K(1, (-.60, -1.80, 8.10), (.35, -.45, .82), (-.10, -.88, -.45), chest=(12, -2, -1), hip=(.10, -.18, 5, -1))]),
    # beats the other one's weapon aside with the flat and stands ready to answer
    parry=(.45, [K(0, (-1.55, -2.10, 6.85), (.52, -.30, .80), (-.25, -.95, -.18), chest=(-4, 5, 0), hip=(-.05, -.42, 0, 3), L=(1.20, -2.10, 7.35), pole=(1, -.35, -.18)),
                 K(.22, (-.75, -2.75, 7.55), (.74, -.42, .52), (-.35, -.90, -.20), chest=(20, 4, 3), hip=(.22, -.36, 8, 4), L=(1.9, -1.5, 6.9), pole=(1, -.1, -.4)),
                 K(.50, (-.35, -2.55, 7.85), (.93, -.10, .35), (-.15, -.98, .10), chest=(30, 2, 4), hip=(.28, -.32, 12, 3), L=(2.5, -.6, 6.4)),
                 K(1, (-1.10, -2.05, 7.60), (.42, -.42, .80), (-.10, -.90, -.42), chest=(14, 2, 1), hip=(.10, -.28, 6, 2), L=(2.4, -.8, 6.4))]),
    missed=(.45, [K(0, (-1.55, -2.10, 6.85), (.52, -.30, .80), (-.25, -.95, -.18), chest=(-4, 5, 0), hip=(-.05, -.42, 0, 3), L=(1.20, -2.10, 7.35), pole=(1, -.35, -.18)),
                  K(.35, (-.30, -2.35, 7.10), (.90, -.20, .20), (-.10, -.95, -.20), chest=(30, 10, 3), hip=(.20, -.40, 12, 7), L=(2.7, -.2, 6.0)),
                  K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    # its blade has been turned aside: the arm flies up and back and takes the shoulder along
    deflected=(1.1, [K(0, (-1.30, -2.55, 7.70), (.10, -.80, .58), (.20, -.60, -.75), chest=(-4, 0, 0), hip=(.10, -.25, 0, 0)),
                     K(.14, (-2.55, -1.10, 8.55), (-.72, .22, .66), (-.30, -.95, .02), chest=(-34, -10, -7), hip=(-.45, -.20, -13, -9), L=(2.9, -.9, 6.2)),
                     K(.34, (-2.75, -.60, 7.90), (-.80, .45, .40), (-.45, -.88, .10), chest=(-40, -8, -8), hip=(-.62, -.42, -15, -8), L=(3.0, -.4, 6.0)),
                     K(.66, (-2.45, -1.05, 6.70), (-.25, -.55, -.60), (.10, -.72, .60), chest=(-24, 8, -3), hip=(-.35, -.50, -8, 4), L=(2.5, -1.0, 6.2)),
                     K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    flinch=(.85, [K(0, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55),
                  K(.13, (-2.35, -1.55, 7.35), (-.35, -.62, .60), (.10, -.72, -.65), chest=(-10, -15, 5), hip=(-.45, -.30, -4, -11), L=(2.7, -1.2, 6.9)),
                  K(.36, (-2.20, -1.30, 6.60), (-.10, -.78, .05), (.10, -.10, -.98), chest=(4, 6, 6), hip=(-.40, -.62, 2, 3), L=(2.4, -1.3, 6.3)),
                  K(.62, (-2.05, -1.40, 6.35), (.15, -.85, -.30), (.12, -.30, -.94), chest=(-4, 12, 2), hip=(-.20, -.55, 0, 6), L=(2.2, -1.3, 6.4)),
                  K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    # the guard beaten open: both arms thrown wide, then he hangs over his knees, the point in the sand, and has to gather himself up
    broken=(2.6, [K(0, (-1.55, -2.10, 6.85), (.52, -.30, .80), (-.25, -.95, -.18), chest=(-4, 5, 0), hip=(-.05, -.42, 0, 3), L=(1.20, -2.10, 7.35), pole=(1, -.35, -.18)),
                  K(.05, (-2.55, -1.55, 8.10), (-.62, -.25, .74), (-.20, -.92, -.30), chest=(-14, -14, -5), hip=(-.50, -.18, -6, -13), L=(3.05, -1.05, 7.7), pole=(1, .3, -.3)),
                  K(.13, (-2.90, -.70, 7.20), (-.85, .10, .30), (-.25, -.90, -.35), chest=(-22, -10, -7), hip=(-.75, -.50, -9, -11), L=(3.20, -.15, 6.7), pole=(.9, .5, -.4)),
                  K(.30, (-2.30, -1.45, 5.85), (-.10, -.72, -.68), (.10, -.65, .74), chest=(-6, 22, 3), hip=(-.45, -.95, -2, 12), L=(2.45, -1.15, 5.55)),
                  K(.48, (-2.25, -1.50, 5.70), (-.06, -.70, -.70), (.10, -.68, .72), chest=(4, 26, 5), hip=(-.40, -1.02, 2, 14), L=(2.30, -1.35, 5.45)),
                  K(.66, (-2.30, -1.45, 5.80), (-.08, -.71, -.69), (.10, -.67, .73), chest=(-6, 24, -2), hip=(-.38, -.96, -2, 13), L=(2.40, -1.20, 5.55)),
                  K(.86, (-2.10, -1.45, 6.15), (.20, -.80, -.50), (.14, -.42, -.88), chest=(-10, 12, 0), hip=(-.15, -.52, -1, 6), L=(2.20, -1.25, 6.35), left=.8),
                  K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    # locked with another machine. Not a clock but the balance: 0 bent back under it, .5 even, 1 leaning over the other
    bind=(1.0, [K(0, (-.80, -1.62, 7.25), (.62, -.22, .75), (-.12, -.96, -.18), two=1, chest=(-12, -11, -4), hip=(-.45, -.70, -5, -9)),
                K(.5, (-.72, -2.12, 7.25), (.55, -.32, .77), (-.12, -.94, -.30), two=1, chest=(-3, 7, 0), hip=(.10, -.52, -1, 6)),
                K(1, (-.80, -2.65, 7.55), (.50, -.52, .69), (-.12, -.84, -.53), two=1, chest=(8, 17, 3), hip=(.55, -.60, 4, 15))]),
    # throws the other off and lets the blade run out
    won=(.8, [K(0, (-.80, -2.65, 7.55), (.50, -.52, .69), (-.12, -.84, -.53), two=1, chest=(8, 17, 3), hip=(.55, -.60, 4, 15)),
              K(.28, (-.55, -3.05, 7.75), (.72, -.62, .30), (-.10, -.55, -.83), two=1, chest=(16, 22, 3), hip=(.85, -.62, 6, 17)),
              K(.55, (-.70, -2.60, 7.10), (.80, -.52, .05), (.05, -.05, -.99), two=.5, chest=(20, 14, 2), hip=(.60, -.50, 8, 10)),
              K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    lost=(1.7, [K(0, (-.80, -1.62, 7.25), (.62, -.22, .75), (-.12, -.96, -.18), two=1, chest=(-12, -11, -4), hip=(-.45, -.70, -5, -9)),
                K(.09, (-2.10, -1.30, 8.45), (-.45, .15, .88), (-.20, -.97, .05), chest=(-26, -18, -8), hip=(-.80, -.25, -10, -17), L=(2.95, -1.35, 7.9), pole=(1, .2, -.3)),
                K(.24, (-2.80, -.65, 7.30), (-.80, .20, .15), (-.25, -.90, -.35), chest=(-30, -10, -9), hip=(-.95, -.62, -12, -11), L=(3.15, -.40, 6.8), pole=(.9, .5, -.4)),
                K(.46, (-2.35, -1.35, 5.95), (-.10, -.74, -.64), (.10, -.64, .76), chest=(-8, 18, 2), hip=(-.55, -.92, -4, 9), L=(2.45, -1.10, 5.70)),
                K(.72, (-2.25, -1.45, 5.95), (.02, -.76, -.62), (.12, -.60, .76), chest=(-4, 18, 1), hip=(-.30, -.80, 0, 10), L=(2.30, -1.20, 5.95)),
                K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
    parted=(.7, [K(0, (-.72, -2.12, 7.25), (.55, -.32, .77), (-.12, -.94, -.30), two=1, chest=(-3, 7, 0), hip=(.10, -.52, -1, 6)),
                 K(.25, (-1.85, -1.75, 7.85), (.10, -.45, .88), (-.05, -.90, -.44), chest=(-18, -8, -3), hip=(-.50, -.35, -8, -7), L=(2.5, -1.4, 7.0)),
                 K(1, *READY, chest=(-8, 3, 0), hip=(0, -.22, 0, 1), L=COVER, pole=(1, .2, -.6), left=.55)]),
)
for _d, _k in MOVES.values():                                     # neighbouring quaternions on the same side
    for (t0, a), (t1, b) in zip(_k, _k[1:]):
        if np.dot(a[3:7], b[3:7]) < 0:
            b[3:7] *= -1


def slopes(T_, V):
    """tangents that never overshoot (Fritsch and Carlson)"""
    h, d = np.diff(T_), np.diff(V, axis=0) / np.diff(T_)[:, None]
    m = np.zeros_like(V)
    for i in range(1, len(T_) - 1):
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        ok = a * b > 0
        with np.errstate(divide='ignore', invalid='ignore'):
            m[i] = np.where(ok, (w1 + w2) / (w1 / a + w2 / b), 0)
    return m


def sample(name, t):
    ks = MOVES[name][1]
    T_, V = np.array([k[0] for k in ks]), np.array([k[1] for k in ks])
    m = slopes(T_, V)
    i = int(np.clip(np.searchsorted(T_, t) - 1, 0, len(T_) - 2))
    h = T_[i + 1] - T_[i]
    s = np.clip((t - T_[i]) / h, 0, 1)
    return V[i] * (1 + 2 * s) * (1 - s) ** 2 + m[i] * h * s * (1 - s) ** 2 + V[i + 1] * s * s * (3 - 2 * s) + m[i + 1] * h * s * s * (s - 1)


def about(M3, h, off=(0, 0, 0)):
    M = np.eye(4)
    M[:3, :3] = M3
    M[:3, 3] = np.asarray(h) + np.asarray(off, float) - M3 @ np.asarray(h)
    return M


def arm(P, S0, E0, W0, goal, pole, say=''):
    """two bones from S0 over E0 to W0, turned so that the wrist is at goal and the elbow looks towards pole. All in the frame of the chest"""
    a, b = np.linalg.norm(E0 - S0), np.linalg.norm(W0 - E0)
    d = goal - S0
    D = np.linalg.norm(d)
    if say and D > a + b:
        print(f'   {say}: {D - a - b:.2f} m out of reach')
    D = min(D, (a + b) * .998)
    d = unit(d)
    pole = unit(pole - d * np.dot(pole, d))
    k = (a * a + D * D - b * b) / (2 * D)
    e = S0 + d * k + pole * np.sqrt(max(a * a - k * k, 0))
    w0 = unit(W0 - S0)
    b0 = unit((E0 - S0) - w0 * np.dot(E0 - S0, w0))
    bas = lambda x, y: np.stack([unit(x), unit(y - unit(x) * np.dot(y, unit(x))), np.cross(unit(x), unit(y - unit(x) * np.dot(y, unit(x))))], 1)
    up = bas(e - S0, pole) @ bas(E0 - S0, b0).T
    lo = bas(S0 + d * D - e, pole) @ bas(W0 - E0, b0).T
    U = np.eye(4)
    U[:3, :3], U[:3, 3] = up, S0 - up @ S0
    L = np.eye(4)
    L[:3, :3], L[:3, 3] = lo, e - lo @ E0
    return P @ U, P @ L, S0 + d * D


CURL = dict(finger1=(-11, -23.5, -13), finger2=(-13.5, -26.5, -18.5), finger3=(-12, -24.5, -15), finger4=(-6.5, -17.5, -2.5), thumb=(0, -9.5, 34))    # each joint just reaches the wrapping


def pose(name, t, say=False):
    """world matrices of every bone of the Castellan with the sword's own bones added"""
    c = sample(name, t)
    B = ca_rig.bones() + [('rack', PIV, None, 'pelvis')] + [(f'latch_{i + 1}', hs(.215, s, .075), None, 'rack') for i, s in enumerate(HOOKS)]
    kids = {}
    for n, h, _, p in B:
        kids.setdefault(p, []).append(n)
    H = {n: np.asarray(h, float) for n, h, _, p in B}
    pel = (c[17], 0, c[16], 0, -c[14], c[15])
    up = 0 if name in ('ready', 'guard', 'draw', 'sheathe', 'thrust', 'finish', 'execute', 'parry', 'missed', 'deflected', 'flinch', 'broken', 'bind', 'won', 'lost', 'parted') else -14 * min(t / .15, 1, max((1 - t) / .15, 0) if name != 'raise_' else 1)
    q = dict(pelvis=pel, chest=(c[12], c[13], c[11]), rack=(0, 0, -c[10]), gun_L=(up, 0, 0), gun_R=(up, 0, 0))
    W = mp.world(B, q)
    feet = dict(ik_foot_L=(0, 0, 0, .15, -.55 - .4 * max(c[14], 0), 0), ik_foot_R=(0, 0, 0, -.15, .45, 0))
    W.update({k: v for k, v in mp.world(B, dict(q, **feet)).items() if k.startswith('ik_foot')})
    W = mp.solve(W, B, ca_rig.IK)

    def hang(n, M, rel=None):
        """puts a bone somewhere and takes what hangs on it along"""
        step = M @ np.linalg.inv(W[n])
        todo = [n]
        while todo:
            k = todo.pop()
            W[k] = step @ W[k]
            todo += kids.get(k, [])
    C = W['chest']
    held = np.eye(4)                                              # the sword, from its place in the rack to where it is, in the chest's frame
    held[:3, :3] = tom(c[3:7]) @ HANG[:3, :3].T
    held[:3, 3] = c[:3] - held[:3, :3] @ G0
    inrack = np.linalg.inv(C) @ W['rack']
    k = np.clip(c[8], 0, 1)
    a, b = toq(held[:3, :3]), toq(inrack[:3, :3])
    b = -b if np.dot(a, b) < 0 else b
    sw = np.eye(4)
    sw[:3, :3] = tom(a * (1 - k) + b * k)
    sw[:3, 3] = xf(held, G0) * (1 - k) + xf(inrack, G0) * k - sw[:3, :3] @ G0
    S_ = sw[:3, :3] @ HANG[:3, :3]
    fist = xf(sw, G0)
    blade_, edge_ = -S_[:, 1], -S_[:, 2]
    for s, w, at in ((-1, c[9], 0.), (1, c[7], LEFT)):
        n = 'L' if s > 0 else 'R'
        m = v3(s, 1, 1)
        S0, E0, W0 = SHO * m, ELB * m, WRI * m
        y, d = HYa * m, HD * m
        R0 = np.stack([y, d, np.cross(y, d)], 1)
        grip_ = np.stack([blade_, edge_, np.cross(blade_, edge_)], 1) @ R0.T
        goal = fist + blade_ * at - grip_ @ (GP * m - W0)
        idle, pole = (W0, unit(v3(s * .25, 1, -.1))) if s < 0 else (W0 * (1 - c[18]) + c[19:22] * c[18], c[22:25] * c[18] + unit(v3(.25, 1, -.1)) * (1 - c[18]))
        hold = unit(v3(s * .8, .35, -.75))
        w = np.clip(w, 0, 1)
        U, L, g = arm(C, S0, E0, W0, idle * (1 - w) + goal * w, pole * (1 - w) + hold * w, f'{name} {t:.2f} arm {n}' if say and w > .9 else '')
        hang(f'upperarm_{n}', U)
        hang(f'forearm_{n}', L)
        la = (np.linalg.inv(C) @ L)[:3, :3]
        qa, qb = toq(la), toq(grip_)
        qb = -qb if np.dot(qa, qb) < 0 else qb
        hr = tom(qa * (1 - w) + qb * w)
        if say and w > .9:
            f = la @ unit(W0 - E0)
            bend = degrees(np.arccos(np.clip(np.dot(f, hr @ d), -1, 1)))
            up = (np.linalg.inv(C) @ U)[:3, :3] @ unit(E0 - S0)
            el = 180 - degrees(np.arccos(np.clip(np.dot(f, up), -1, 1)))
            if bend > 88 or el < 60:
                print(f'   {name} {t:.2f} {n}: wrist {bend:.0f} elbow {el:.0f}')
        hang(f'hand_{n}', C @ about(hr, W0, g - W0))
        ax = HYa * m * s
        for f_, cu in CURL.items():
            for i, a_ in enumerate(cu):
                b_ = f'{f_}_{i + 1}_{n}'
                K_ = about(rotm(ax, radians(a_ * w)), H[b_])
                M = W[f'hand_{n}' if i == 0 else f'{f_}_{i}_{n}'] @ K_
                hang(b_, M)
    # both cannons are thrown up out of the way of the blade
    W['sword'] = C @ sw
    return W, c


def rotm(ax, a):
    x, y, z = unit(np.asarray(ax, float))
    K_ = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * K_ + (1 - np.cos(a)) * K_ @ K_


# where the point has to be at some of the keys: on the sand for the blows that end there, level for the thrust. The blade is tipped until it is
POINT = {('cut3', 4): .45, ('cut3', 5): .45, ('slam', 3): -.30, ('slam', 4): -.25, ('thrust', 1): 7.3, ('thrust', 2): 6.7, ('thrust', 3): 6.6, ('finish', 1): 7.3, ('finish', 2): 6.7, ('finish', 3): 6.3, ('finish', 4): 7.0,
         ('execute', 2): 7.3, ('execute', 3): 7.3, ('execute', 4): 6.7, ('execute', 5): 6.3, ('execute', 6): 7.0, ('broken', 3): .15, ('broken', 4): .05, ('broken', 5): .10, ('lost', 3): .25, ('lost', 4): .35, ('deflected', 3): .9}
for (_n, _i), _z in POINT.items():
    _t, _v = MOVES[_n][1][_i]
    _q0, _a = tom(_v[3:7]), (-80., 80.)
    for _ in range(18):
        _m = sum(_a) / 2
        _v[3:7] = toq(rotm(X, radians(_m)) @ _q0)
        _W, _c = pose(_n, _t)
        _a = (_m, _a[1]) if xf(_W['sword'], hs(0, TIP_, -.24))[2] > _z else (_a[0], _m)     # positive tips it down
    if np.dot(_v[3:7], MOVES[_n][1][_i - 1][1][3:7]) < 0:
        _v[3:7] *= -1


def export(path):
    """the table for the game: X ahead, Y to the right, Z up, in cm. A turn R becomes the same turn seen in those axes"""
    A = np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1.]])
    u = lambda p: A @ np.asarray(p, float) * 100
    n_ = lambda x: (lambda w: (w if '.' in w or 'e' in w else w + '.') + 'f')(f'{float(x) + 0.:.4g}'.replace('-0', '0') if abs(x) < 1e-6 else f'{float(x):.4g}')
    f = lambda q: ', '.join(n_(x) for x in q)
    L = ['// Written by ArtCollection/Tools/cf_moves.py export. Change the movements there, look at them with cf_look.py, and write this again.', '']
    for n, (sec, ks) in MOVES.items():
        n = n.strip('_').capitalize()
        L.append(f'static const FDHSwordKey DHSword{n}[] = {{')
        for t, c in ks:
            held = tom(c[3:7]) @ HANG[:3, :3].T                   # from how it lies in the rack
            q = toq(A @ held @ A.T)
            pole = A @ c[22:25]
            L.append('\t{' + n_(t) + ', {' + ', '.join([f(u(c[:3])), f(q), f(c[7:10]), f([c[10]]), f([-c[11], -c[12], -c[13]]), f([c[14] * 100, c[15] * 100, -c[16], -c[17]]), f([c[18]]), f(u(c[19:22])), f(pole)]) + '}},')
        L += ['};', '']
    open(path + 'DHSwordMoves.inl', 'w', newline='\n').write('\n'.join(L))
    L = ['// Written by ArtCollection/Tools/cf_moves.py export: how the Castellan holds things, left hand and right hand, in the mesh at rest.', '']
    V_ = lambda p: 'FVector(' + f(p) + ')'
    two = lambda n, l, r: L.append(f'static const FVector {n}[2] = {{{V_(l)}, {V_(r)}}};')
    L.append('// the sword as it lies in the rack: middle of the right fist, the way the blade points, the way its edge looks')
    L.append(f'static const FVector DHSwordFist = {V_(u(G0))}, DHSwordWay = {V_(A @ BD)}, DHSwordEdge = {V_(A @ -BU)};')
    L.append(f'static const float DHSwordLeft = {n_(LEFT * 100)};')
    L.append('// the hands at rest, left and right: along the fist towards the thumb, from wrist to knuckles, the middle of the grip, what fingers and thumb turn about, how far each of their joints closes')
    two('DHHandAlong', A @ HYa, A @ (HYa * M_))
    two('DHHandDown', A @ HD, A @ (HD * M_))
    two('DHHandGrip', u(GP), u(GP * M_))
    two('DHHandCurl', -A @ HYa, -A @ (HYa * M_ * -1))
    L.append('static const float DHFingerCurl[5][3] = {' + ', '.join('{' + f(q) + '}' for q in CURL.values()) + '};')
    # the winch: how the stirrup hangs from the open hatch
    L.append(f'static const float DHReelTurn = {n_(-ca_rig.HANGING)};')
    L.append(f'static const FVector DHCableRun = {V_(u(ca_rig.STD * ca_rig.REACH))};')
    q_ = v3(-1, 1, 1)
    L.append(f'static const FVector DHArmGunWay = {V_(A @ (ca_rig.FD * q_))};')
    L.append('')
    open(path + 'DHSwordHands.inl', 'w', newline='\n').write('\n'.join(L))
    print('wrote', path)


if __name__ == '__main__' and 'export' in sys.argv:
    export(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Source', 'MyProject', ''))
