"""Courser skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from cs_common import *
import cs_legs, cs_body, cs_cockpit, cs_arms, cs_back               # they register their own cylinders
from cs_common import CYL


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float) - np.asarray(h, float)), p))
    b('root', (0, 0, 0), None)
    b('pelvis', J['pelvis'], 'root')
    b('chest', J['chest'], 'pelvis')
    b('neck', J['neck'], 'chest', J['head'])
    b('head', J['head'], 'neck', J['head_end'])
    b('tail', J['tail'], 'chest', J['tail_end'])
    b('sail', J['sail'], 'chest')
    b('pod_R', J['nac_r'], 'chest')
    b('pod_L', J['nac_l'], 'chest')
    b('canopy', CAN_HINGE, 'chest')
    b('door_L', cs_cockpit.DOOR_H['L'], 'chest')
    b('door_R', cs_cockpit.DOOR_H['R'], 'chest')
    b('mast_1', (0, MAST_Y, 6.36), 'chest')
    b('mast_2', (0, MAST_Y, 6.26), 'mast_1')
    b('lift', (0, MAST_Y, 5.10), 'mast_2')
    for s, S_ in ((1, 'l'), (-1, 'r')):
        U = S_.upper()
        b('upperarm_' + U, J['sho_' + S_], 'chest', J['elb_' + S_])
        b('forearm_' + U, J['elb_' + S_], 'upperarm_' + U, J['wri_' + S_])
    b('hand_L', J['wri_l'], 'forearm_L', J['knu_l'])
    for k in range(3):
        b(f'claw_{k + 1}', cs_arms.CLAW[k][0], 'hand_L', cs_arms.CLAW[k][1])
    b('gun', GUN0, 'forearm_R', gp(1.0))
    b('gun_recoil', gp(1.5), 'gun', gp(2.5))
    b('muzzle', gp(MUZ), 'gun_recoil', gp(MUZ + .4))
    for s, S_ in ((1, 'L'), (-1, 'R')):
        w = lambda p: np.asarray(p, float) * v3(s, 1, 1)
        b('thigh_' + S_, w(HIP), 'pelvis', w(KNE))
        b('shin_' + S_, w(KNE), 'thigh_' + S_, w(HOK))
        b('meta_' + S_, w(HOK), 'shin_' + S_, w(TOE))
        b('foot_' + S_, w(TOE), 'meta_' + S_, w(J['toe_end']))
        b('ik_foot_' + S_, w(TOE), 'root', w(J['toe_end']))
        b('ik_roll_' + S_, w(TOE), 'ik_foot_' + S_)
        b('ik_hock_' + S_, w(HOK), 'ik_roll_' + S_, w(TOE))
    for n, q in CYL.items():
        b(f'hyd_{n}_a', q['a'], q['pa'], q['b'])
        b(f'hyd_{n}_b', q['b'], q['pb'], q['a'])
    return B


CROUCHED = dict(pelvis=(0, 0, 0, 0, .10, -CROUCH), ik_roll_L=(-24, 0, 0), ik_roll_R=(-24, 0, 0))
DOORS = dict(door_L=(0, -91, 0), door_R=(0, 91, 0))
LIFT = dict(mast_1=(0, 0, 0, 0, 0, -MAST_S), mast_2=(0, 0, 0, 0, 0, -MAST_S), lift=(0, 0, 0, 0, 0, -MAST_S))
BOARD = dict(CROUCHED, canopy=(0, -78, 0), **DOORS, **LIFT)
POSES = dict(
    rest={}, crouch=CROUCHED, board=BOARD,
    run=dict(pelvis=(9, 0, 0, 0, -.20, -.62), ik_foot_L=(-12, 0, 0, -.35, -2.35, .28), ik_foot_R=(58, 0, 0, .30, 2.10, 1.05), pod_R=(14, 0, 0), pod_L=(14, 0, 0), neck=(-12, 0, 0), sail=(-10, 0, 0), tail=(12, 0, 0)),
)
IK = [(f'thigh_{S_}', f'shin_{S_}', HOK * v3(s, 1, 1), f'ik_hock_{S_}', ((f'meta_{S_}', f'ik_hock_{S_}'), (f'foot_{S_}', f'ik_foot_{S_}'))) for s, S_ in ((1, 'L'), (-1, 'R'))]
SOCKETS = ['muzzle', 'lift']
ACCESS_BONES = ('canopy', 'door_L', 'door_R', 'mast_1', 'mast_2', 'lift')
CAMERA = (-38, 5, 0, -.1, 4.75, 11.4)
START, AWAY = (1.9, -6.6), (2.6, -6.4)
CARRIERS = ('pelvis', 'mast_1', 'mast_2', 'lift')


def entry(S, at):
    """the machine kneels, its belly opens and the seat comes down; the pilot sits down on it and is carried up"""
    S.carriers = CARRIERS
    S.wait(.5)
    S.mark('1 Canopy opens')
    for b, q in CROUCHED.items():
        S.move(b, q, 3.0)
    S.body(look=(-12, -10), dur=.8)
    S.move('canopy', BOARD['canopy'], 2.2, at=S.t + 1.0)
    S.wait(2.6)
    S.mark('2 Boarding gear deploys')
    for b, q in DOORS.items():
        S.move(b, q, 1.3)
    for i, b in enumerate(('mast_1', 'mast_2', 'lift')):
        S.move(b, LIFT[b], 3.2, at=S.t + 1.1 + .25 * i)
    S.body(look=(0, 0), dur=1.0, at=S.t + 1.0)
    S.wait(3.4)
    # everything on the lift is given where it is in the machine; ride=True lets it travel with the seat
    y0 = TRAY_Y[0]
    S.mark('3 Pilot enters')
    S.walk((.25, y0 - 1.5), stand=False)
    S.walk((0, y0 - .42))
    S.turn(180)
    S.t = max(S.t, 10.4)
    S.body(yaw=180, dur=.1)
    S.foot_of_ladder = S.t
    S.turn(360)
    S.wait(.15)
    # a step back up onto the tray, between the pedals, then down into the seat with a hand on each hoop
    c = lambda x, y, z: SEAT + v3(x, y, z)
    low = S.base(1e9)
    S.foot('l', v3(.075, y0 + .15, TRAY_Z), 360, 0, .6, arc=(0, 0, .14), ride=True)
    S.body(hip=v3(.03, y0 - .24, TRAY_Z + .84) + low, bend=12, dur=.6)
    S.wait(.62)
    S.foot('r', v3(-.075, y0 + .17, TRAY_Z), 360, 0, .6, arc=(0, 0, .14), ride=True)
    S.body(hip=v3(0, y0 + .20, TRAY_Z + .885) + low, bend=14, dur=.6, at=S.t + .2)
    S.wait(.85)
    S.body(hip=v3(0, SEAT[1] - .40, SEAT[2] + .26) + low, bend=38, look=(0, -8), dur=1.0)
    S.hand('l', c(.365, .01, .115), (0, -1, -.4), (-.3, 0, -1), .75, at=S.t + .80, ride=True)
    S.hand('r', c(-.365, .01, .115), (0, -1, -.4), (.3, 0, -1), .75, at=S.t + .90, ride=True)
    S.wait(1.0)
    S.body(hip=SEAT + v3(0, -.01, .075) + low, bend=10, look=(0, 0), dur=.9, seat=1)
    S.wait(1.0)
    S.aboard()
    for q, s in (('l', 1), ('r', -1)):
        S.foot(q, c(.19 * s, -.745, -.27), 360, -46, .55, .06, ride=True)
        S.wait(.28)
    S.wait(.3)
    for q, s in (('l', 1), ('r', -1)):
        S.hand(q, c(.305 * s, -.372, .345), (-.06 * s, .16, 1), (-s, -.25, 0), .55, ride=True)
    S.wait(.6)
    S.mark('4 Boarding gear retracts')
    for i, b in enumerate(('lift', 'mast_2', 'mast_1')):
        S.move(b, (0,) * 6, 3.4, at=S.t + .25 * i)
    for b in DOORS:
        S.move(b, (0,) * 6, 1.3, at=S.t + 4.0)
    S.wait(4.6)
    S.mark('5 Canopy closes')
    S.move('canopy', (0,) * 6, 2.2)
    for b in CROUCHED:
        S.move(b, (0,) * 6, 3.0, at=S.t + 1.0)
    S.wait(4.4)
