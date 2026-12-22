"""Thresher skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from ts_common import *
from ts_common import CYL
import ts_cockpit                                                 # its rams


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float) - np.asarray(h, float)), p))
    b('root', (0, 0, 0), None)
    b('hull', J['hull'], 'root')
    b('neck', J['neck'], 'hull', J['head'])
    b('head', J['head'], 'neck', J['head_end'])
    b('boom_yaw', (BX, B0[1], 6.15), 'hull')
    b('boom_1', B0, 'boom_yaw', B1)
    b('boom_2', B1, 'boom_1', B2)
    b('sickle', B2, 'boom_2', B2 + v3(0, -1, -.2))
    b('flywheel', FLY, 'hull')
    b('turret', J['tur'], 'hull')
    b('mortar', J['mor'], 'turret')
    b('mortar_recoil', J['mor'] + v3(0, -.4, 0), 'mortar')
    b('muzzle', J['mor'] + v3(0, -1.6, .10), 'mortar_recoil', J['mor'] + v3(0, -2.0, .10))
    b('upperarm', J['sho'], 'hull', J['elb'])
    b('forearm', J['elb'], 'upperarm', J['wri'])
    b('hand', J['wri'], 'forearm', J['jaw'])
    b('jaw_upper', JAW_U, 'hand', JAW_U + HD_)
    b('jaw_lower', JAW_L, 'hand', JAW_L + HD_)
    b('lid', LID_HINGE, 'hull')
    b('ramp_1', SILL, 'hull', dp(ST_L))
    b('ramp_2', dp(.05, -.09), 'ramp_1', dp(ST_L, -.09))
    for i, (f, s) in enumerate(TREADS):
        b(f'tread_{i + 1}', dp(s, .02 if f == 1 else -.09), f'ramp_{f}')
    b('rail_a', RAIL_A, 'ramp_1', RAIL_A + DUP * RAIL_P)
    b('rail_bar', RAIL_A + DUP * RAIL_P, 'rail_a')
    b('rail_b', RAIL_B, 'ramp_1', RAIL_B + DUP * RAIL_P)
    b('rail_ext', RAIL_A + DUP * RAIL_P, 'rail_bar', RAIL_A + DUP * (RAIL_P + .7))
    b('sled', (0, SEAT[1], FLOOR), 'hull')
    b('seat', (0, SEAT[1], FLOOR + .10), 'sled')
    for s, S_ in ((1, 'L'), (-1, 'R')):
        w = lambda p: np.asarray(p, float) * v3(s, 1, 1)
        for k, L in LEGS.items():
            b(f'thigh_{k}_{S_}', w(L.hip), 'hull', w(L.kne))
            b(f'pauldron_{k}_{S_}', w(L.g(-.04, 1.02 * L.q)), 'hull')
            b(f'shin_{k}_{S_}', w(L.kne), f'thigh_{k}_{S_}', w(L.ank))
            b(f'foot_{k}_{S_}', w(L.ank), f'shin_{k}_{S_}', w(L.ank * [1, 1, 0] + L.h * .9))
            b(f'ik_foot_{k}_{S_}', w(L.ank), 'root', w(L.ank * [1, 1, 0] + L.h * .9))
    for n, q in CYL.items():
        b(f'hyd_{n}_a', q['a'], q['pa'], q['b'])
        b(f'hyd_{n}_b', q['b'], q['pb'], q['a'])
    return B


def lift_pauldrons(a, b):
    """raise the outer edge of every pauldron: a ahead, b behind, in degrees about the hinge lines"""
    out = {}
    for k, q in (('f', a), ('h', b)):
        L = LEGS[k]
        for s, S_ in ((1, 'L'), (-1, 'R')):
            # a turn about the hinge line w = (wx, wy, 0) written as X, Y, Z turns
            M = R3(L.w * [s, 1, 1], -q * s)
            out[f'pauldron_{k}_{S_}'] = eul(M)
    return out


def R3(ax, deg):
    ax, t = unit(np.asarray(ax, float)), radians(deg)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + sin(t) * K + (1 - cos(t)) * K @ K


def eul(M):
    """(x, y, z) degrees with M = Rz Ry Rx"""
    return tuple(degrees(q) for q in (atan2(M[2, 1], M[2, 2]), -np.arcsin(np.clip(M[2, 0], -1, 1)), atan2(M[1, 0], M[0, 0])))


CROUCHED = dict(hull=(0, 0, 0, 0, 0, -CROUCH), **lift_pauldrons(26, 26))
STAIRS = dict(ramp_1=(-RUN, 0, 0), ramp_2=(0, 0, 0, *(DUP * ST_S)), rail_a=(90 + SLOPE, 0, 0), rail_b=(90 + SLOPE, 0, 0), rail_bar=(-90 - SLOPE, 0, 0), rail_ext=(0, 0, 0, *(DUP * .80)), **{f'tread_{i + 1}': (SLOPE, 0, 0) for i in range(len(TREADS))})
CHAIR = dict(sled=(0, 0, 0, 0, SLIDE, 0), seat=(0, 0, 180))
BOARD = dict(CROUCHED, lid=(66, 0, 0), **STAIRS, **CHAIR)
POSES = dict(
    rest={}, crouch=CROUCHED, board=BOARD,
    strike=dict(boom_1=(38, 0, 0), boom_2=(6, 0, 0), sickle=(-29, 0, 0), flywheel=(40, 0, 0), hull=(3, 0, 0, 0, -.15, -.15), upperarm=(-6, 0, 0), forearm=(-8, 0, 0), jaw_upper=(16, 0, 0), jaw_lower=(-16, 0, 0)),
)
IK = [(f'thigh_{k}_{S_}', f'shin_{k}_{S_}', L.ank * v3(s, 1, 1), f'ik_foot_{k}_{S_}', ((f'foot_{k}_{S_}', f'ik_foot_{k}_{S_}'),)) for s, S_ in ((1, 'L'), (-1, 'R')) for k, L in LEGS.items()]
SOCKETS = ['muzzle']
ACCESS_BONES = ('lid', 'ramp_1', 'ramp_2', 'rail_a', 'rail_b', 'rail_bar', 'rail_ext', 'sled', 'seat') + tuple(f'tread_{i + 1}' for i in range(len(TREADS)))
CAMERA = (-40, 7, 0, -1.4, 5.2, 13.2)
START, START_YAW, AWAY = (1.5, 7.9), 20., (2.6, 8.3)
CARRIERS = ('hull', 'sled', 'seat')


def entry(S, at):
    """the machine crouches, its rear shell lifts, the tail door becomes a stair and the chair comes back to meet the pilot"""
    from mechpose import world
    B = bones()
    S.carriers, S.heads = CARRIERS, {n: h for n, h, t, p in B}
    W = world(B, BOARD)
    w = lambda bone, p: xf(W[bone], np.asarray(p, float))
    S.wait(.5)
    S.mark('1 Rear shell opens')
    for b, q in CROUCHED.items():
        S.move(b, q, 3.0)
    S.move('lid', BOARD['lid'], 2.4, at=S.t + 1.2)
    S.body(look=(8, 8), dur=.8)
    S.wait(2.8)
    S.mark('2 Stairs unfold, chair runs out')
    t = S.t
    S.move('ramp_1', STAIRS['ramp_1'], 2.6)
    S.move('ramp_2', STAIRS['ramp_2'], 1.5, at=t + 2.3)
    for i in range(len(TREADS)):
        b = f'tread_{i + 1}'
        S.move(b, STAIRS[b], .9, at=t + (1.9 + .10 * (3 - i) if i < 4 else 3.6 + .10 * (i - 4)))
    for b in ('rail_a', 'rail_b', 'rail_bar'):
        S.move(b, STAIRS[b], 1.3, at=t + 2.6)
    S.move('rail_ext', STAIRS['rail_ext'], .9, at=t + 3.7)
    S.move('sled', CHAIR['sled'], 1.7, at=t + 1.2)
    S.move('seat', CHAIR['seat'], 1.8, at=t + 2.5)
    S.body(look=(0, 4), dur=.8, at=t + 1.0)
    S.wait(2.6)
    S.mark('3 Pilot enters')
    foot = float(w('ramp_2', dp(1.58, -.10))[1])                 # where the stair meets the ground
    S.walk((.20, foot + 1.5), stand=False)
    S.walk((0, foot + .24))
    S.turn(0)
    S.t = max(S.t, t + 5.0)
    S.body(yaw=0, dur=.1)
    S.wait(.1)
    S.foot_of_ladder = S.t
    order = [i for i in range(len(TREADS)) if TREADS[i][0] == 2][::-1] + [i for i in range(len(TREADS)) if TREADS[i][0] == 1][::-1]
    P = [w(f'tread_{i + 1}', dp(TREADS[i][1], .02 if TREADS[i][0] == 1 else -.09)) + v3(0, .01, .014) for i in order]
    zf = FLOOR - CROUCH
    P += [v3(0, 2.86, zf + .01), v3(0, 2.62, zf), v3(0, 2.42, zf)]
    o = RAIL_A + DUP * RAIL_P
    rail = {q: (w('rail_bar', o + DUP * 1.50 + X * s * .507), w('rail_bar', o - DUP * .22 + X * s * .507)) for q, s in (('l', 1), ('r', -1))}
    S.stairs(P, 0., .68, rail=rail)
    for q in 'lr':
        S.hand(q, None, dur=.5)
    S.turn(180, z=zf)
    S.wait(.1)
    # back between the pedals; from here on everything is given as it is when she drives, and the chair's own travel does the rest
    c = lambda x, y, z: SEAT + v3(x, y, z)
    M = S.carry(1e9)[0]
    S.body(bend=10, look=(0, -14), dur=.5)
    S.foot('r', c(-.080, -.70, FLOOR - SEAT[2]), 0, 0, .5, arc=(0, 0, .07), ride=True)
    S.body(hip=xf(M, c(0, -.86, FLOOR - SEAT[2] + .90)), dur=.6)
    S.wait(.55)
    S.foot('l', c(.080, -.50, FLOOR - SEAT[2]), 0, 0, .5, arc=(0, 0, .07), ride=True)
    S.body(hip=xf(M, c(0, -.62, FLOOR - SEAT[2] + .88)), bend=16, dur=.55)
    S.wait(.55)
    S.foot('r', c(-.080, -.48, FLOOR - SEAT[2]), 0, 0, .45, arc=(0, 0, .05), ride=True)
    S.wait(.35)
    S.body(hip=xf(M, c(0, -.30, .25)), bend=36, look=(0, -8), dur=.9)
    S.hand('l', c(.405, -.060, .205), (0, -1, -.15), (-.25, 0, -1), .7, at=S.t + .45, ride=True)
    S.hand('r', c(-.405, -.060, .205), (0, -1, -.15), (.25, 0, -1), .7, at=S.t + .55, ride=True)
    S.wait(.95)
    S.body(hip=xf(M, c(0, -.015, .070)), bend=8, look=(0, 0), dur=.9, seat=1)
    S.wait(1.0)
    S.aboard()
    for q, s in (('l', 1), ('r', -1)):
        S.foot(q, c(.185 * s, -.612, -.293), 0, -46, .55, .06, ride=True)
        S.wait(.28)
    S.wait(.2)
    for q, s in (('l', 1), ('r', -1)):
        S.hand(q, c(.387 * s, -.247, .330), (-.04 * s, .10, 1), (-s, -.25, 0), .55, ride=True)
    S.wait(.5)
    S.mark('4 Chair runs in, stairs fold')
    t = S.t
    S.move('seat', (0,) * 6, 1.8)
    S.move('sled', (0,) * 6, 1.7, at=t + 1.3)
    S.move('rail_ext', (0,) * 6, .8, at=t + .4)
    for i in range(len(TREADS)):
        S.move(f'tread_{i + 1}', (0,) * 6, .8, at=t + (.5 + .08 * (i - 4) if i >= 4 else 2.7 + .08 * i))
    for b in ('rail_a', 'rail_b', 'rail_bar'):
        S.move(b, (0,) * 6, 1.2, at=t + 1.2)
    S.move('ramp_2', (0,) * 6, 1.4, at=t + 1.3)
    S.move('ramp_1', (0,) * 6, 2.6, at=t + 2.6)
    S.wait(4.4)
    S.mark('5 Rear shell closes')
    S.move('lid', (0,) * 6, 2.4)
    for b in CROUCHED:
        S.move(b, (0,) * 6, 3.0, at=S.t + 1.3)
    S.wait(4.6)
