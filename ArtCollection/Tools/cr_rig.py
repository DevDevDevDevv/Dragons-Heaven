"""Carillon skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from cr_common import *
import cr_legs, cr_cockpit, cr_arms                                       # they register their own cylinders
from cr_common import CYL
FLOOR_Z = cr_cockpit.FLOOR + .018                                  # top of the treads in the footwell
NOSE_HOLD, HOOP = cr_cockpit.NOSE_HOLD, cr_cockpit.HOOP


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float) - np.asarray(h, float)), p))
    b('root', (0, 0, 0), None)
    b('pelvis', J['pelvis'], 'root')
    b('apron', (0, -.56, 3.40), 'pelvis')
    b('chest', J['slew'], 'pelvis', J['chest_end'])
    b('head', J['head'], 'chest')
    b('gun_pitch', TRUN, 'chest', TRUN + GA * 1.0)
    b('gun_recoil', gp(2.0), 'gun_pitch', gp(3.0))
    b('muzzle', gp(MUZ), 'gun_recoil', gp(MUZ + .4))
    b('drum', (-2.02, 1.42, 4.60), 'chest')
    b('canopy', CAN_HINGE, 'chest')
    b('platform', TRAY_HINGE, 'chest')
    b('handrail', (PC[0] + .50, TRAY_HINGE[1] + .3, TRAY_HINGE[2] - .06), 'platform')
    b('ladder_1', LAD_HINGE, 'platform')
    b('ladder_2', LAD_HINGE - Y * .2, 'ladder_1')
    b('ladder_3', LAD_HINGE - Y * .4, 'ladder_2')
    b('seat', SEAT, 'chest')
    b('upperarm_L', J['sho_l'], 'chest', J['elb_l'])
    b('forearm_L', J['elb_l'], 'upperarm_L', J['wri_l'])
    b('hand_L', J['wri_l'], 'forearm_L', J['knu_l'])
    for k in range(3):
        b(f'claw_{k + 1}', CLAW[k][0], 'hand_L', CLAW[k][1])
        b(f'talon_{k + 1}', CLAW[k][1], f'claw_{k + 1}', CLAW[k][2])
    b('upperarm_R', J['sho_r'], 'chest', J['elb_r'])
    b('forearm_R', J['elb_r'], 'upperarm_R', J['wri_r'])
    b('grip_R', J['wri_r'], 'gun_pitch')
    for s, S_ in ((1, 'L'), (-1, 'R')):
        w = lambda p: xf(LEG, p) * v3(s, 1, 1)
        b('thigh_' + S_, w(HIP), 'pelvis', w(KNE))
        b('mantle_' + S_, w((-.62, .30, 3.36)), 'pelvis')
        b('shin_' + S_, w(KNE), 'thigh_' + S_, w(ANK))
        b('foot_' + S_, w(ANK), 'shin_' + S_, w((0, -.8, .3)))
        b('spade_' + S_, w((0, 1.08, .50)), 'foot_' + S_, w((0, 2.02, .16)))
        b('ik_foot_' + S_, w(ANK), 'root', w((0, -.8, .3)))
    for n, q in CYL.items():
        b(f'hyd_{n}_a', q['a'], q['pa'], q['b'])
        b(f'hyd_{n}_b', q['b'], q['pb'], q['a'])
    return B


BOARD = dict(canopy=(-64, 0, 0), platform=(-180, 0, 0), handrail=(0, -90, 0), ladder_1=(-90, 0, 0), ladder_2=(0, 0, 0, 0, -LAD_S, 0), ladder_3=(0, 0, 0, 0, -LAD_S, 0))
POSES = dict(
    rest={}, board=BOARD,
    half=dict(canopy=(-30, 0, 0), platform=(-95, 0, 0), ladder_1=(0, 0, 0)),
    fire=dict(gun_pitch=(-14, 0, 0), spade_L=(-10, 0, 0), spade_R=(-10, 0, 0)),
)
# two-bone chains: (upper, lower, joint at the end, the bone that end rides on)
IK = [('upperarm_R', 'forearm_R', J['wri_r'], 'grip_R')] + [('thigh_' + S_, 'shin_' + S_, xf(LEG, ANK) * v3(s, 1, 1), 'ik_foot_' + S_, (('foot_' + S_, 'ik_foot_' + S_),)) for s, S_ in ((1, 'L'), (-1, 'R'))]
ACCESS_BONES = ('canopy', 'platform', 'handrail', 'ladder_1', 'ladder_2', 'ladder_3', 'seat')
CAMERA = (-34, 6, 0, -.9, 4.9, 12.4)
START, AWAY = (3.1, -7.2), (3.4, -7.0)                           # where the pilot waits, and where she goes when she leaves


def entry(S, at):
    """the way in, on one clock. at(bone, point) = where that point is once the boarding gear is out"""
    x0 = PC[0]
    S.wait(.6)
    S.mark('1 Canopy opens')
    S.move('canopy', BOARD['canopy'], 2.6)
    S.body(look=(0, -12), dur=.8)
    S.wait(2.0)
    S.mark('2 Boarding gear deploys')
    S.move('platform', (-95, 0, 0), 1.6)
    S.move('platform', BOARD['platform'], 1.7, at=S.t + 1.6)
    S.move('ladder_1', BOARD['ladder_1'], 1.5, at=S.t + 3.0)
    S.move('handrail', BOARD['handrail'], 1.2, at=S.t + 3.2)
    S.move('ladder_2', BOARD['ladder_2'], 1.2, at=S.t + 4.3)
    S.move('ladder_3', BOARD['ladder_3'], 1.2, at=S.t + 5.2)
    # rungs of the three stages, bottom to top
    a = LAD_HINGE[1] + .02
    R_ = []
    for k in (2, 1, 0):
        for i in range(4, -1, -1):
            q = at(f'ladder_{k + 1}', v3(x0, a - .12 - .295 * i + .004 * k, LAD_HINGE[2] + .075 + (k - 1) * .013))
            if not R_ or q[2] > R_[-1][2] + .15:
                R_.append(q)
    ly = R_[0][1]
    S.wait(3.4)
    S.mark('3 Pilot enters')
    S.walk((x0 + .05, ly - 1.0), stand=False)
    S.walk((x0, ly - .46))
    S.turn(180)
    S.t = max(S.t, 9.2)
    S.body(yaw=180, dur=.1)
    S.foot_of_ladder = S.t
    # the handrail stands on her right, the deck is ahead of her
    hx, y1, zr = x0 + .50, TRAY_HINGE[1] + TRAY_L, TRAY_HINGE[2] - .085
    post = lambda t: at('handrail', v3(hx - t, y1 - .10, zr))
    deck = float(at('platform', v3(x0, y1 - .2, TRAY_HINGE[2] - .040))[2])
    UP, FW, DN = v3(0, 0, 1), v3(0, 1, 0), (0, .25, -1)
    ex = dict(r=[(v3(x0 + .20, ly + .14, deck + .035), -X, DN), (post(.46), UP, FW)], l=[(v3(x0 - .20, ly + .14, deck + .035), X, DN)])
    n = S.climb(R_, 0, 3.45, w=.095, extra=ex, first='l', out=.33, reach=1.02)
    S.body(bend=30, at=S.t - 1.9, dur=1.5)
    S.body(hip=(x0, ly - .24, 3.96), at=S.t - .62, dur=.62)
    f = 'l' if n % 2 == 0 else 'r'
    o = 'r' if f == 'l' else 'l'
    sx = dict(l=-1, r=1)                                         # she faces the machine: her left is -X
    horn = lambda s: v3(x0 + s * NOSE_HOLD[0], NOSE_HOLD[1] + .05, NOSE_HOLD[2])
    hoop = lambda s: v3(x0 + s * HOOP[0], HOOP[1], HOOP[2])
    S.foot(f, (x0 + .11 * sx[f], -3.00, deck), 180, 0, .7, arc=(0, -.14, .16))
    S.body(hip=(x0, ly - .06, deck + .60), bend=36, look=(0, 0), dur=.8)
    S.wait(.55)
    S.hand('l', horn(-1), (0, 1, 0), (.3, .2, -1), .6, at=S.t - .25)
    S.wait(.2)
    S.foot(o, (x0 + .11 * sx[o], -2.96, deck), 180, 0, .65, arc=(0, -.10, .16))
    S.body(hip=(x0, -3.05, deck + .87), bend=14, dur=.75)
    S.hand('r', horn(1), (0, 1, 0), (-.3, .2, -1), .55, at=S.t - .05)
    S.wait(1.0)
    # up onto the step, over the nose, down into the footwell
    S.foot('r', (x0 + .07, -2.84, 4.33), 180, 0, .6, .12)
    S.body(hip=(x0 + .02, -3.00, deck + .88), bend=24, dur=.6)
    S.wait(.6)
    S.foot('l', (x0 - .05, -1.86, FLOOR_Z), 180, 0, 1.5, arc=(0, -.16, .98), at=S.t + .15)
    S.body(hip=(x0 + .02, -2.80, 5.20), bend=36, look=(0, 12), dur=.75)
    S.body(hip=(x0, -2.34, 5.00), bend=30, dur=.95, at=S.t + .75)
    S.hand('r', hoop(1), -X, DN, .6, at=S.t + .90)
    S.hand('l', hoop(-1), X, DN, .6, at=S.t + 1.25)
    S.wait(1.75)
    S.foot('r', (x0 + .10, -1.68, FLOOR_Z), 180, 0, 1.15, arc=(.05, -.10, .78))
    S.body(hip=(x0 - .02, -1.98, FLOOR_Z + .90), bend=20, dur=.7)
    S.body(hip=(x0, -1.70, FLOOR_Z + .905), bend=6, look=(0, 0), dur=.7, at=S.t + .7)
    S.hand('l', None, dur=.6, at=S.t + .75)
    S.hand('r', None, dur=.6, at=S.t + .45)
    S.wait(1.5)
    # turn about, hands free, then down between the two consoles, a hand on each armrest
    S.turn(360, FLOOR_Z, .62, .085)
    S.body(hip=(x0, -1.44, FLOOR_Z + .74), bend=30, dur=.7)
    S.wait(.25)
    rest = lambda s, y=-.20: SEAT + v3(.33 * s, y, .235)
    S.hand('l', rest(1), (0, -1, 0), (-.1, 0, -1), .55)
    S.hand('r', rest(-1), (0, -1, 0), (.1, 0, -1), .55)
    S.wait(.45)
    S.body(hip=SEAT + v3(0, -.01, .075), bend=9, dur=1.1, seat=1)
    S.wait(.7)
    for q, s in (('l', 1), ('r', -1)):
        S.foot(q, SEAT + v3(.19 * s, -.80, -.27), 360, -48, .6, .06)
        S.wait(.25)
    S.wait(.35)
    for q, s in (('l', 1), ('r', -1)):
        S.hand(q, SEAT + v3(.262 * s, -.43, .285), (-.06 * s, .22, 1), (-s, -.25, 0), .55)
    S.wait(.6)
    S.mark('4 Boarding gear retracts')
    S.move('ladder_3', (0,) * 6, 1.1)
    S.move('ladder_2', (0,) * 6, 1.1, at=S.t + .8)
    S.move('handrail', (0,) * 6, 1.1, at=S.t + 1.0)
    S.move('ladder_1', (0,) * 6, 1.4, at=S.t + 1.8)
    S.move('platform', (-95, 0, 0), 1.6, at=S.t + 3.0)
    S.move('platform', (0,) * 6, 1.7, at=S.t + 4.6)
    S.wait(5.2)
    S.mark('5 Canopy closes')
    S.move('canopy', (0,) * 6, 2.6)
    S.wait(3.2)
SOCKETS = ['muzzle', 'seat']
