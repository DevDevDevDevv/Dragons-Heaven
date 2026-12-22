"""Theodolite skeleton. Bones: (name, head, tail, parent). Every moving part turns about an axis through its head"""
from td_common import *
from td_common import CYL


def bones():
    B = []
    b = lambda n, h, p, t=None: B.append((n, np.asarray(h, float), np.asarray(h, float) + (v3(0, .35, 0) if t is None else np.asarray(t, float) - np.asarray(h, float)), p))
    b('root', (0, 0, 0), None)
    b('hull', J['hull'], 'root')
    b('yaw', J['yaw'], 'hull')
    b('gun', J['gun'], 'yaw', gp(1.))
    b('gun_recoil', gp(1.5), 'gun', gp(2.5))
    b('muzzle', gp(MUZ), 'gun_recoil', gp(MUZ + .4))
    b('cylinder', gp(-.95, -.02), 'gun', gp(-.5, -.02))
    b('finder', FIN, 'yaw')
    b('eye_L', EYE_L, 'finder')
    b('eye_R', EYE_R, 'finder')
    b('dish_mast', J['dish_mast'], 'yaw', J['dish_mast'] + v3(0, 0, .8))
    b('dish', DISH, 'dish_mast', DISH + DN * .4)
    for i in range(PETALS):
        a = 2 * pi * i / PETALS
        b(f'petal_{i + 1}', xf(DF, (.30 * cos(a), .30 * sin(a), .0)), 'dish', xf(DF, (cos(a), sin(a), .0)))
    b('upperarm', J['sho'], 'yaw', J['elb'])
    b('forearm', J['elb'], 'upperarm', J['wri'])
    b('staff', ST, 'forearm', ST + v3(0, 0, .5))
    b('staff_low', ST - v3(0, 0, .8), 'staff', ST - v3(0, 0, 1.3))
    b('gyro_ring', J['gyro'], 'yaw')
    b('gyro_wheel', J['gyro'], 'gyro_ring')
    b('swing', SW, 'hull', PV)
    b('pod', PV, 'swing')
    b('wing', J['wing'], 'pod')
    b('step', J['step'], 'pod')
    b('step_2', J['step_2'], 'step')
    b('seat', (0, SEAT[1], FLOOR), 'pod')
    for s, S_ in ((1, 'L'), (-1, 'R'), (1, 'B')):
        w = lambda p: np.asarray(p, float) * v3(s, 1, 1)
        L = LEGS['b' if S_ == 'B' else 'f']
        b(f'thigh_{S_}', w(L.hip), 'hull', w(L.kne))
        b(f'shin_{S_}', w(L.kne), f'thigh_{S_}', w(L.ank))
        b(f'foot_{S_}', w(L.ank), f'shin_{S_}', w(L.ank * [1, 1, 0] + L.h * .9))
        b(f'ik_foot_{S_}', w(L.ank), 'root', w(L.ank * [1, 1, 0] + L.h * .9))
    for n, q in CYL.items():
        b(f'hyd_{n}_a', q['a'], q['pa'], q['b'])
        b(f'hyd_{n}_b', q['b'], q['pb'], q['a'])
    return B


def R3(ax, deg):
    ax, t = unit(np.asarray(ax, float)), radians(deg)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + sin(t) * K + (1 - cos(t)) * K @ K


def eul(M):
    """(x, y, z) degrees with M = Rz Ry Rx"""
    return tuple(degrees(q) for q in (atan2(M[2, 1], M[2, 2]), -np.arcsin(np.clip(M[2, 0], -1, 1)), atan2(M[1, 0], M[0, 0])))


SWUNG = dict(swing=(180, 0, 0), pod=(-180, 0, 0))
OPEN = dict(wing=(0, -92, 0), step=(0, 86, 0), step_2=eul(R3(DCH, 90)), seat=(0, 0, 90))
FOLDED = {f'petal_{i + 1}': (0, 0, 0) for i in range(PETALS)}
POSES = dict(
    rest={}, board=dict(SWUNG, **OPEN),
)
IK = [(f'thigh_{S_}', f'shin_{S_}', LEGS['b' if S_ == 'B' else 'f'].ank * v3(s, 1, 1), f'ik_foot_{S_}', ((f'foot_{S_}', f'ik_foot_{S_}'),)) for s, S_ in ((1, 'L'), (-1, 'R'), (1, 'B'))]
SOCKETS = ['muzzle']
ACCESS_BONES = ('swing', 'pod', 'wing', 'step', 'step_2', 'seat')
CAMERA = (-40, 6, 0, -1.0, 6.5, 14.6)

def petals(deg):
    """the parasol: every leaf turns this far towards the way it looks; about 74 shuts it like a bud"""
    out = {}
    for i in range(PETALS):
        a = 2 * pi * i / PETALS
        out[f'petal_{i + 1}'] = eul(R3(DF[:3, :3] @ v3(sin(a), -cos(a), 0), deg))
    return out


BOARD = dict(SWUNG, **OPEN)
POSES.update(
    board=BOARD, down=dict(SWUNG),
    aim=dict(hull=(0, 0, 0, 0, 0, -.62), yaw=(0, 0, 12), gun=(-13, 0, 0), finder=(0, 0, -5), eye_L=(-10, 0, -2), eye_R=(-10, 0, 2), dish=(-12, 0, 20), staff_low=(0, 0, 0, 0, 0, -1.90)),
    march=dict(hull=(-3, 0, 0, .10, -.55, -.12), yaw=(0, 0, -6), gun=(3, 0, 0), dish=(24, 0, 0), ik_foot_L=(-16, 0, 0, -.10, -1.30, .95), ik_foot_B=(-8, 0, 0, 0, -.30, .10), **petals(66)),
)
BAR_V = .665                                                      # how high the hand takes the bar beside the door
START, START_YAW, AWAY = (3.3, -6.6), 200., (2.3, -7.4)
CARRIERS = ('swing', 'pod', 'seat')


def entry(S, at):
    """the gondola swings down between the front legs, its side opens in two leaves and the chair turns to the door"""
    from mechpose import world
    B = bones()
    S.carriers, S.heads = CARRIERS, {n: h for n, h, t, p in B}
    W = world(B, BOARD)
    w = lambda bone, p: xf(W[bone], np.asarray(p, float))
    S.wait(.5)
    S.mark('1 Gondola swings down')
    for b in ('swing', 'pod'):
        S.move(b, SWUNG[b], 5.4)
    S.body(look=(0, 16), dur=.8)
    S.body(look=(0, -4), dur=2.6, at=S.t + 2.4)
    S.wait(5.2)
    S.mark('2 Side opens, gangway folds out')
    t = S.t
    S.move('wing', OPEN['wing'], 2.0, at=t + .2)
    S.move('step', OPEN['step'], 1.9, at=t + .8)
    S.move('step_2', OPEN['step_2'], 1.0, at=t + 2.4)
    S.move('seat', OPEN['seat'], 1.7, at=t + 1.7)
    S.wait(.9)
    S.mark('3 Pilot enters')
    ys = float(SEAT[1])
    S.walk((2.05, -4.5), stand=False)
    S.walk((1.58, ys))
    S.turn(270)
    S.t = max(S.t, t + 3.4)
    S.body(yaw=270, dur=.1)
    S.wait(.1)
    S.foot_of_ladder = S.t
    tr = lambda a: w('step', dq(a, ys - PV[1], .088))
    S.stairs([tr(.50), tr(.20)], 270., .72)
    zt = float(tr(.20)[2])
    # round on the gangway, one hand on the bar beside the door, and backwards up on to the floor
    S.turn(450, z=zt)
    bar = w('pod', HULL.at(uq(DOOR_Y[0] - .02), BAR_V, -.170))
    S.hand('l', bar, (0, 0, 1), (-1, .25, 0), .5)
    S.body(bend=12, look=(10, -14), dur=.5)
    S.wait(.4)
    f = lambda x, s: w('pod', v3(x, ys + .095 * s, FLOOR))
    zf = float(f(0, 0)[2])
    S.foot('r', f(.40, -1), 90 + 360, 0, .6, .16)
    S.body(hip=(.60, ys, zf + .84), dur=.75)
    S.wait(.62)
    S.foot('l', f(.40, 1), 90 + 360, 0, .6, .16)
    S.body(hip=(.44, ys, zf + .86), bend=20, dur=.6)
    S.wait(.62)
    rest = lambda s: c_(.362 * s, -.05, .165)
    S.hand('r', w('seat', rest(-1)), w('seat', rest(-1) - Y * .1) - w('seat', rest(-1)), (-.0, .1, -1), .7)
    S.body(hip=w('seat', c_(0, -.24, .24)), bend=38, look=(0, -6), dur=.9)
    S.wait(.55)
    S.hand('l', w('seat', rest(1)), w('seat', rest(1) - Y * .1) - w('seat', rest(1)), (0, -.1, -1), .6)
    S.wait(.35)
    S.body(hip=w('seat', c_(0, -.015, .070)), bend=8, look=(0, 0), dur=.9, seat=1)
    S.wait(1.0)
    S.aboard()
    S.hand('r', rest(-1), (0, -1, 0), (.1, 0, -1), .05, (0, 0, 0), ride=True)
    S.hand('l', rest(1), (0, -1, 0), (-.1, 0, -1), .05, (0, 0, 0), ride=True)
    for q, s in (('l', 1), ('r', -1)):                           # feet up, and round with the chair
        S.foot(q, c_(.095 * s, -.47, -.385), 0, 8, .45, .03, ride=True)
        S.wait(.12)
    S.wait(.25)
    t = S.t
    S.move('seat', (0,) * 6, 1.7)
    S.mark('4 Gangway folds away')
    S.move('step_2', (0,) * 6, .9, at=t + .5)
    S.move('step', (0,) * 6, 1.9, at=t + 1.5)
    S.wait(1.75)
    for q, s in (('l', 1), ('r', -1)):
        S.foot(q, c_(.115 * s, -.622, -.313), 0, -46, .55, .05, ride=True)
        S.wait(.28)
    S.wait(.2)
    for q, s in (('l', 1), ('r', -1)):
        S.hand(q, HANDLE * [s, 1, 1], (-s, 0, 0), (0, -.35, -1), .55, ride=True)
        S.wait(.12)
    S.wait(.5)
    S.mark('5 Side closes, gondola goes up')
    S.move('wing', (0,) * 6, 1.9)
    S.wait(1.9)
    for b in ('swing', 'pod'):
        S.move(b, (0,) * 6, 5.6)
    S.wait(6.0)


c_ = lambda x, y, z: SEAT + v3(x, y, z)
