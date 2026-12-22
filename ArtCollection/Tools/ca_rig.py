"""Castellan skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from ca_common import *
from ca_common import CYL


_m = HIP + (ANK - HIP) * (np.dot(KNE - HIP, ANK - HIP) / np.dot(ANK - HIP, ANK - HIP))
KNEE_EYE = _m + unit(KNE - _m) * 3.2                               # what the knee looks at: straight ahead of it


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float) - np.asarray(h, float)), p))
    b('root', (0, 0, 0), None)
    b('pelvis', J['pelvis'], 'root')
    b('waist', J['waist'], 'pelvis', J['chest'])
    b('chest', J['chest'], 'waist', J['chest_end'])
    b('neck', J['neck'], 'chest', J['head'])
    b('head', J['head'], 'neck', J['head_end'])
    b('eyes', J['head'] * [1, 1, 0] + v3(0, -.02, 9.88), 'head')
    b('seat', SEAT, 'chest')
    b('hatch_up', HU, 'chest', TIP)
    b('hatch_lo', HL, 'chest', TIP)
    b('reel', REEL, 'hatch_up')
    for k in range(N_CAB):
        b(f'cable_{k + 1}', REEL + STD * .01, 'reel' if k == 0 else f'cable_{k}')
    b('stirrup', REEL + STD * .02, f'cable_{N_CAB}')
    b('backpack', (0, 1.10, 8.2), 'chest')
    for s, S_ in ((1, 'L'), (-1, 'R')):
        w = lambda p: np.asarray(p, float) * v3(s, 1, 1)
        b('skirt_f_' + S_, w((.58, -.58, 5.60)), 'pelvis', w((.60, -.80, 4.6)))
        b('skirt_s_' + S_, w((.84, .16, 5.72)), 'pelvis', w((1.2, .16, 4.8)))
        b('skirt_r_' + S_, w((.44, .74, 5.58)), 'pelvis', w((.5, .9, 4.7)))
        b('pauldron_' + S_, w((1.62, .14, 9.10)), 'chest')
        b('upperarm_' + S_, w(SHO), 'chest', w(ELB))
        b('forearm_' + S_, w(ELB), 'upperarm_' + S_, w(WRI))
        b('hand_' + S_, w(WRI), 'forearm_' + S_, w(KNU))
        for n, (p0, p1, p2, p3) in FINGERS.items():
            b(f'{n}_1_{S_}', w(p0), 'hand_' + S_, w(p1))
            b(f'{n}_2_{S_}', w(p1), f'{n}_1_{S_}', w(p2))
            b(f'{n}_3_{S_}', w(p2), f'{n}_2_{S_}', w(p3))
        b('thigh_' + S_, w(HIP), 'pelvis', w(KNE))
        b('shin_' + S_, w(KNE), 'thigh_' + S_, w(ANK))
        b('foot_' + S_, w(ANK), 'shin_' + S_, w(TOE))
        b('toe_' + S_, w(ANK * [1, 1, 0] + RY @ v3(0, -.86 * FOOT, 0) + v3(0, 0, .27)), 'foot_' + S_, w(J['toe_end']))
        b('ik_foot_' + S_, w(ANK), 'root', w(TOE))
        b('ik_knee_' + S_, w(KNEE_EYE), 'pelvis')
        b('gun_yaw_' + S_, w(RING), 'backpack')
        b('gun_' + S_, w(TRUN), 'gun_yaw_' + S_, w(gp(1.)))
        b('gun_recoil_' + S_, w(gp(1.2)), 'gun_' + S_, w(gp(2.2)))
        b('muzzle_' + S_, w(gp(MUZ)), 'gun_recoil_' + S_, w(gp(MUZ + .4)))
        b('drum_' + S_, w(gp(-.55, .10, .34)), 'gun_' + S_, w(gp(-.1, .10, .34)))
        b('nozzle_' + S_, w(NOZ), 'backpack', w(NOZ + NOZD * .5))
        b('vane_' + S_, w(VANE), 'backpack', w(VANE + v3(.3, .9, -1.2)))
    b('arm_gun', v3(-1, 1, 1) * FA(.42, .40, .0), 'forearm_R', v3(-1, 1, 1) * FA(1.0, .40, .0))
    b('shield', FA(.90, .36, 0), 'forearm_L')
    b('pod', POD, 'backpack')
    for n, q in CYL.items():
        b(f'hyd_{n}_a', q['a'], q['pa'], q['b'])
        b(f'hyd_{n}_b', q['b'], q['pb'], q['a'])
    return B


# the hands: (knuckle, first joint, second joint, tip) of every finger of the left hand, hanging half closed
HD = unit(KNU - WRI)
HXa = X - HD * HD[0]
HXa = unit(HXa)                                                   # out of the back of the hand
HYa = np.cross(HXa, HD)
if HYa[1] > 0:
    HYa = -HYa                                                    # towards the thumb: ahead
hd = lambda a, x=0., y=0.: WRI + HD * a + HXa * x + HYa * y
FINGERS = {}
for _i, _y in enumerate((.225, .075, -.075, -.225)):
    _l = (.94, 1., .96, .82)[_i]
    FINGERS[f'finger{_i + 1}'] = (hd(.56, .03, _y), hd(.56 + .22 * _l, -.05, _y * 1.02), hd(.56 + .34 * _l, -.20 * _l, _y * .98), hd(.56 + .32 * _l, -.38 * _l, _y * .92))
FINGERS['thumb'] = (hd(.20, -.10, .30), hd(.36, -.21, .40), hd(.52, -.32, .38), hd(.64, -.40, .30))

NOZ, NOZD = v3(.40, 1.62, 7.40), unit(v3(.10, .62, -1.))
VANE = v3(.86, 1.62, 8.05)
POD = v3(0, 1.75, 9.32)

from mechpose import local as _local                              # noqa: E402
TIP_OPEN = xf(_local((OPEN_U, 0, 0), HU), REEL)                   # where the cable hangs from when the awning is up
HANG = float(TIP_OPEN[2])
REACH = (HANG - BAR - .30) / N_CAB                                # each length runs out by this much when the stirrup is at the ground
CAB_OUT = {f'cable_{k + 1}': (0, 0, 0, *(STD * REACH)) for k in range(N_CAB)}
HANGING = -90. - degrees(atan2(STD[2], STD[1])) - OPEN_U          # turns the stowed stirrup to hang plumb under the open awning
BOARD = dict(hatch_up=(OPEN_U, 0, 0), hatch_lo=(OPEN_L, 0, 0), reel=(HANGING, 0, 0), **CAB_OUT)
_both = lambda n, v, w=None: {n + '_L': v, n + '_R': w or (v[0], -v[1], -v[2], *((-v[3], v[4], v[5]) if len(v) > 3 else ()))}
POSES = dict(
    rest={}, board=BOARD,
    fire=dict(gun_L=(ELEV - 4, 0, 0), gun_R=(ELEV - 4, 0, 0), pelvis=(0, 0, 0, 0, .10, -.42), ik_foot_L=(0, 0, 6, .30, -.55, 0), ik_foot_R=(0, 0, -6, -.30, .75, 0), chest=(3, 0, 0), upperarm_L=(-18, -14, 0), upperarm_R=(-18, 14, 0), forearm_L=(-34, 0, 0), forearm_R=(-34, 0, 0),
              skirt_f_L=(-16, 0, 0), skirt_f_R=(-6, 0, 0), skirt_s_L=(0, -6, 0), skirt_s_R=(0, 6, 0)),
    split=dict(gun_yaw_L=(0, 0, 14), gun_yaw_R=(0, 0, -6), gun_L=(-13, 0, 0), gun_R=(ELEV - 4, 0, 0), chest=(0, 0, 10), head=(0, 0, -14)),
    walk=dict(ik_foot_L=(0, 0, 0, 0, -.85, 0), ik_foot_R=(17, 0, 0, 0, .80, .17), toe_R=(-15, 0, 0), pelvis=(2, 0, -5, 0, 0, -.22), chest=(2, 0, 10), upperarm_L=(20, -4, 0), upperarm_R=(-22, 4, 0), forearm_L=(-12, 0, 0), forearm_R=(-30, 0, 0), skirt_f_L=(-20, 0, 0), skirt_r_R=(16, 0, 0)),
)
IK = [('thigh_' + S_, 'shin_' + S_, ANK * v3(s, 1, 1), 'ik_foot_' + S_, (('foot_' + S_, 'ik_foot_' + S_),), 'ik_knee_' + S_) for s, S_ in ((1, 'L'), (-1, 'R'))]
ACCESS_BONES = ('hatch_up', 'hatch_lo', 'reel', 'stirrup', 'seat') + tuple(f'cable_{k + 1}' for k in range(N_CAB))
CAMERA = (-32, 4, 0, -.4, 5.95, 13.4)
SOCKETS = ['muzzle_L', 'muzzle_R', 'seat']
START, START_YAW, AWAY = (2.5, -6.4), 195., (2.9, -6.6)           # where the pilot waits, and where she goes when she leaves
CARRIERS = ('hatch_up', 'reel') + tuple(f'cable_{k + 1}' for k in range(N_CAB))
LAND = 7.10                                                       # top of the landing, level with the cabin floor
UP_OUT = (HANG - BAR - LAND) / N_CAB                              # each cable length runs out by this much with the stirrup level with it


def entry(S, at):
    """the chest opens in two, the winch lets the stirrup down; the pilot rides it up, steps over on to the landing and backs into the seat"""
    B = bones()
    S.carriers, S.heads = CARRIERS, {n: h for n, h, t, p in B}
    st = lambda a, x=0., y=0.: at('stirrup', REEL + STD * a + X * x) + v3(0, y, 0)
    S.wait(.5)
    S.mark('1 Hatch opens')
    S.body(look=(-6, 18), dur=.8)
    S.move('hatch_up', BOARD['hatch_up'], 2.8)
    S.move('hatch_lo', BOARD['hatch_lo'], 2.4, at=S.t + 1.3)
    S.wait(2.9)
    S.mark('2 Winch lets the stirrup down')
    S.move('reel', BOARD['reel'], 2.0)
    for b, q in CAB_OUT.items():
        S.move(b, q, 5.6, at=S.t + 1.5)
    t = S.t
    S.body(look=(0, -4), dur=4.5, at=t + 2.2)
    S.wait(2.6)
    S.mark('3 Pilot enters')
    y0 = float(st(BAR)[1])
    S.walk((.45, y0 - 1.6), stand=False)
    S.walk((0, y0 - .40))
    S.turn(180)
    S.t = max(S.t, t + 7.3)
    S.body(yaw=180, dur=.1)
    S.wait(.1)
    S.foot_of_ladder = S.t
    # facing the machine her left is -X. What she holds of the stirrup is given in the world and carried back to where it is stowed
    M = S.carry(1e9)[0]
    Mi = np.linalg.inv(M)

    def foot(q, p, yaw, dur, arc):
        S.foot(q, xf(Mi, p), yaw, 0, dur, arc=arc, ride=True)
        S.F[q][-1]['R'] = Mi[:3, :3] @ S.F[q][-1]['R']

    def hand(q, p, axis, palm, dur, **k):
        S.hand(q, xf(Mi, p), axis, palm, dur, ride=True, **k)
        S.H[q][-1]['R'] = Mi[:3, :3] @ S.H[q][-1]['R']
    side = dict(l=-1, r=1)
    zb = float(st(BAR)[2]) + .018
    grip_ = lambda q: st(.40, .16 * side[q])
    for q in 'lr':
        hand(q, grip_(q), (0, 0, 1), (-side[q], .25, 0), .6)
        S.wait(.18)
    S.body(bend=6, look=(0, 4), dur=.6)
    S.wait(.5)
    foot('l', st(BAR, -.095, -.035) * [1, 1, 0] + v3(0, 0, zb), 180, .6, (0, -.05, .12))
    S.body(hip=(-.05, y0 - .27, .90), dur=.6)
    S.wait(.62)
    foot('r', st(BAR, .095, -.035) * [1, 1, 0] + v3(0, 0, zb), 180, .65, (0, -.06, .10))
    S.body(hip=(0, y0 - .17, zb + .90), bend=2, dur=.75)
    S.wait(1.1)
    # up: cable, hands, feet and hips all on the same clock
    rise = 9.0
    for b in CAB_OUT:
        S.move(b, (0, 0, 0, *(STD * UP_OUT)), rise)
    dz = N_CAB * (REACH - UP_OUT)
    S.body(hip=(0, y0 - .17, zb + .90 + dz), look=(0, 0), dur=rise)
    S.body(look=(-38, -10), dur=2.0, at=S.t + 1.0)
    S.body(look=(0, 6), dur=2.0, at=S.t + 5.6)
    S.wait(rise + .4)
    # round the pole and across on to the landing
    L_ = LAND + .012
    yl = float(at('hatch_lo', lo_(LEND, -.12))[1])
    S.hand('r', None, dur=.6, at=S.t + .1)
    S.body(hip=(.12, y0 - .10, zb + .885 + dz), bend=12, look=(0, -16), dur=.7)
    S.wait(.55)
    S.foot('r', (.24, yl + .16, L_), 180, 0, .8, arc=(.02, 0, .13))
    S.body(hip=(.20, yl - .10, L_ + .86), bend=16, dur=.85)
    S.wait(.85)
    S.body(hip=(.17, yl + .16, L_ + .87), bend=20, dur=.75)
    S.hand('l', None, dur=.6, at=S.t + .25)
    S.wait(.30)
    S.foot('l', (.02, yl + .34, L_), 180, 0, .75, arc=(.06, 0, .14))
    S.wait(.60)
    # three steps in under the awning, then about, clear of the pedals
    for q, x, y in (('r', .09, yl + .66), ('l', -.08, yl + .98), ('r', .09, yl + 1.02)):
        S.foot(q, (x, y, L_), 180, 0, .55, .06)
        S.body(hip=(.03, y - .10, L_ + .885), bend=12, look=(0, -8), dur=.6)
        S.wait(.58)
    yt = yl + 1.00
    S.body(hip=(0, yt, L_ + .885), bend=10, dur=.35)
    S.wait(.35)
    S.turn(360, z=LAND, dur=.6, spread=.075)
    # back between the pedals and down
    c = lambda x, y, z: SEAT + v3(x, y, z)
    zf = FLOOR - SEAT[2]
    S.body(bend=12, look=(0, -14), dur=.5)
    S.foot('r', c(-.075, -.72, zf), 360, 0, .5, .06)
    S.body(hip=c(0, -.80, zf + .885), dur=.55)
    S.wait(.52)
    S.foot('l', c(.075, -.53, zf), 360, 0, .5, .06)
    S.body(hip=c(0, -.60, zf + .87), bend=18, dur=.55)
    S.wait(.52)
    S.foot('r', c(-.075, -.51, zf), 360, 0, .45, .05)
    S.wait(.40)
    S.body(hip=c(0, -.29, .25), bend=36, look=(0, -8), dur=.95)
    S.hand('l', c(.425, -.050, .195), (0, -1, 0), (-.2, 0, -1), .7, at=S.t + .45)
    S.hand('r', c(-.425, -.050, .195), (0, -1, 0), (.2, 0, -1), .7, at=S.t + .55)
    S.wait(1.0)
    S.body(hip=c(0, -.015, .070), bend=8, look=(0, 0), dur=.9, seat=1)
    S.wait(1.1)
    for q, s in (('l', 1), ('r', -1)):
        S.foot(q, c(.185 * s, -.618, -.300), 360, -50, .6, .07)
        S.wait(.30)
    S.wait(.25)
    for q, s in (('l', 1), ('r', -1)):
        S.hand(q, c(.397 * s, -.250, .315), (-.04 * s, .10, 1), (-s, -.25, 0), .55)
    S.wait(.7)
    S.mark('4 Stirrup is wound in and stowed')
    t = S.t
    for b in CAB_OUT:
        S.move(b, (0,) * 6, 1.4)
    S.move('reel', (0,) * 6, 2.2, at=t + 1.2)
    S.wait(2.2)
    S.mark('5 Hatch closes')
    S.move('hatch_lo', (0,) * 6, 2.4)
    S.move('hatch_up', (0,) * 6, 2.8, at=t + 3.6)
    S.wait(4.6)
