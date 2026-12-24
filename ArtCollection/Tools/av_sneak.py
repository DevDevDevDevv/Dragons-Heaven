"""Avocet: going unnoticed. Drawn like av_cover.py, in the same frame: she faces -Y, metres, z up.
  Sneak_Idle, Sneak_Go         down low on both feet, still and on the move
  Sneak_Crawl, Sneak_CrawlIdle on hands and knees in a shaft 0.9 m high; Sneak_In from the one to the other (played backwards to get out)
  Sneak_Lock                   on one knee at a door, both hands at a lock LOCK metres high
  Sneak_Climb                  on a ladder RUNG metres from rung to rung, two of them in one turn; backwards she climbs down
  Sneak_Take, Sneak_Taken      an arm round his neck from behind until he goes limp, and what happens to him. He stands at the middle of his
                               own clip; she stands BEHIND metres behind him. He ends lying on his face and stays like that.
  Sneak_Haul, Sneak_HaulGo     with somebody over her right shoulder, standing and walking; Sneak_Hauled is he, hung over it at his hips
  Sneak_Lift                   from her knees up with him; backwards she lays him down
  Sneak_Lain                   somebody lying where he has been laid"""
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, Pose, wave, rot, TAU, _gait
from av_rest import hand, leg, side
from ck import v3, unit, sm

PEL = J['pelvis']
GO = (1.55, .80)                # low: metres per second, seconds per cycle
CRAWL = (.80, 1.15)
LOCK, AWAY = 1.02, .52          # how high the lock is and how far ahead of her
BEHIND = .34
RUNG, SIDE = .34, .43           # a ladder: from rung to rung, and how far ahead of her middle it stands


def tails(p, a, b=0., front=-40.):
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(a)), p.turn('tail_' + S + '_02', X(b))
    p.turn('tabard_01', X(front))


# ---------------------------------------------------------------- low, on her feet
def idle(t):
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = v3(.012 * sway, .150, .470 + .003 * br) - PEL
    p.turn('pelvis', X(34) @ Z(-8))
    p.turn('spine_01', X(11)), p.turn('spine_02', X(12 + .5 * br) @ Z(3)), p.turn('spine_03', X(6 + .9 * br) @ Z(4))
    p.turn('neck_01', X(-20 - .4 * br)), p.turn('head', X(-28 - .4 * br) @ Z(7 * sway))
    p.foot('l', -.190, yaw=12, x=.030)
    p.foot('r', .220, 0, 46, yaw=10, x=.020)
    hand(p, 'l', v3(.185, -.365, .520 + .002 * br), (-.20, -.90, -.35), (-.70, .10, -.70), (.85, .45, -.40), 26, 14)
    hand(p, 'r', v3(-.200, -.255, .470 + .003 * br), (.15, -.85, -.50), (.75, .10, -.60), (-.85, .55, -.35), 30, 16)
    tails(p, -16, 0, -46)
    return p


def go(t):
    p = Pose()
    V, T = GO
    duty = .62
    st = V * T * duty
    c, d = (lambda s: wave(t, 1, s)), (lambda s: wave(t, 2, s * 2))
    p.off['pelvis'] = v3(.022 * c(.30), .165, .560 + .012 * d(.315)) - PEL
    p.turn('pelvis', X(38 + 1.0 * d(.05)) @ Z(-7 * c(.02)) @ Y(-3.5 * c(.24)))
    p.turn('spine_01', X(10) @ Z(4 * c(.035)) @ Y(2 * c(.25))), p.turn('spine_02', X(11 + 1. * d(.10)) @ Z(4 * c(.055)) @ Y(1.5 * c(.27)))
    p.turn('spine_03', X(5 + 1.2 * d(.14)) @ Z(4 * c(.075)))
    p.turn('neck_01', X(-20 - .8 * d(.18)) @ Z(-2.5 * c(.06))), p.turn('head', X(-28 - 1.0 * d(.22)) @ Z(-2.5 * c(.07)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, -.400, -.400 + st, 10, 34, .095, 50)     # she sets the whole foot down, and softly
        p.foot(S, y, z, a, yaw=3, x=-.015)
    for S, h in (('l', 0.), ('r', .5)):
        s, m = side(S)
        k = wave(t, 1, .05 + h)
        hand(p, S, v3(.215 * s, -.330 - .085 * k, .610 + .030 * k), (-.10 * s, -.90, -.25), (-.90 * s, .05, -.40), (.80 * s, .70, -.35), 32, 18)
    tails(p, -24, 0, -40)
    return p


# ---------------------------------------------------------------- on hands and knees
def _knee(p, S, y, lift, x):
    """the shin lies on the ground, the knee at y, the toes behind"""
    s, m = side(S)
    leg(p, S, v3(x * s, y + .415, .075 + lift * .55), v3(.05 * s, -1., -.55), 62)
    return p


def crawl(t, move=1.):
    p = Pose()
    V, T = CRAWL
    st = V * T * .62 * move
    c, d = (lambda s: wave(t, 1, s) * move), (lambda s: wave(t, 2, s * 2) * move)
    br = wave(t, 2)
    p.off['pelvis'] = v3(.020 * c(.25), .235, .455 + .006 * d(.3) + (1 - move) * .002 * br) - PEL
    p.turn('pelvis', X(82) @ Y(6 * c(.02)) @ Z(4.5 * c(.24)))
    p.turn('spine_01', X(3) @ Y(-3 * c(.04)) @ Z(-2.5 * c(.25))), p.turn('spine_02', X(6 + (1 - move) * .6 * br) @ Y(-3 * c(.06)) @ Z(-2 * c(.27)))
    p.turn('spine_03', X(4) @ Y(-3 * c(.08)))
    p.turn('neck_01', X(-34 - .6 * d(.2))), p.turn('head', X(-42 - .8 * d(.24)) @ Z(-3 * c(.05) + (1 - move) * 9 * np.sin(TAU * t)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        # the knee, and the hand of the other side with it
        y, z, a = _gait(q, T, .62, .235 - st * .5, .235 + st * .5, 0, 0, .030, 0)
        _knee(p, S, y, z, .125)
        O = 'r' if S == 'l' else 'l'
        s, m = side(O)
        y, z, a = _gait((q + .04) % 1, T, .62, -.330 - st * .5, -.330 + st * .5, 0, 0, .055, 0)
        hand(p, O, v3(.175 * s, y, .062 + z), (-.10 * s, -.96, -.10 - 2.2 * z), (0, 0, -1), (.80 * s, .60, .10), 8 + 90 * z, 10)
    tails(p, 8, 4, -78)
    return p


def crawl_idle(t):
    return crawl(t, 0.)


def into(t):
    """down from her feet onto her hands, one after the other, then the knees"""
    k = sm(.05, .62, t)
    p = idle(0).mix(crawl(0., 0.), k)
    if t < .999:
        k = sm(.0, .45, t)
        up = np.sin(np.pi * sm(.0, .95, t))
        p.off['pelvis'] = np.asarray(p.off['pelvis'], float) + v3(0, 0, .030 * up)
        for S, late in (('l', .0), ('r', .16)):
            s, m = side(S)
            q = sm(.02 + late, .46 + late, t)
            at = v3((.185 if s > 0 else -.200), -.310, .500) * (1 - q) + v3(.175 * s, -.330, .062) * q
            hand(p, S, at + v3(0, -.10 * np.sin(np.pi * q), 0), (-.10 * s, -.93, -.35 * (1 - q) - .08), (0, .10, -1), (.80 * s, .60, .05), 26 - 18 * q, 12)
    return p


# ---------------------------------------------------------------- at a lock
def lock(t):
    p = Pose()
    br, a, b = wave(t, 2), wave(t, 3, .1), wave(t, 5, .3)
    p.off['pelvis'] = v3(-.010, .150, .505 + .002 * br) - PEL
    p.turn('pelvis', X(8) @ Z(-6))
    p.turn('spine_01', X(5)), p.turn('spine_02', X(6 + .5 * br) @ Z(3)), p.turn('spine_03', X(4 + .8 * br) @ Z(3))
    # she looks at it past her hands, the head on one side to hear it
    p.turn('neck_01', X(-5) @ Y(6)), p.turn('head', X(-3 + .8 * a) @ Y(10 + 1.2 * a) @ Z(-10))
    p.foot('l', -.235, yaw=10, x=.030)
    p.foot('r', .330, 0, 60, yaw=4, x=-.010)
    hand(p, 'l', v3(.066, -AWAY + .120, LOCK - .036 + .001 * a), (-.36, -.86, .30), (-.85, .25, .35), (.70, .35, -.75), (26, 40, 58, 62) and 40, 34)
    hand(p, 'r', v3(-.074 + .004 * b, -AWAY + .135 + .006 * a, LOCK - .004 + .003 * b), (.40, -.88, .05 + .05 * b), (.70, .30, -.55), (-.80, .35, -.60), 46, 40)
    tails(p, -30, 0, -40)
    return p


# ---------------------------------------------------------------- on a ladder
def climb(t):
    """the hand of one side goes with the foot of the other. She rises by two rungs in one turn and the game moves her, so what holds on sinks
    evenly in her own measures and comes up again quickly"""
    p = Pose()
    c, d = (lambda s: wave(t, 1, s)), (lambda s: wave(t, 2, s * 2))
    p.off['pelvis'] = v3(.030 * c(.05), -.010, .885 + .012 * d(.10)) - PEL
    p.turn('pelvis', X(9) @ Y(-6 * c(.05)) @ Z(4 * c(.05)))
    p.turn('spine_01', X(4) @ Y(2.5 * c(.07))), p.turn('spine_02', X(3) @ Y(3 * c(.09)) @ Z(-3 * c(.08))), p.turn('spine_03', X(1) @ Y(2.5 * c(.10)) @ Z(-3 * c(.10)))
    p.turn('neck_01', X(-11) @ Y(-1.5 * c(.10))), p.turn('head', X(-15 - 1.2 * d(.15)) @ Y(-1.5 * c(.12)))
    hold = .68

    def rung(q, low, high):
        """height of something that holds on for a share of the turn and then reaches past to the rung after the next"""
        q %= 1
        if q < hold:
            return high - (high - low) * q / hold, 0.
        k = (q - hold) / (1 - hold)
        return low + (high - low) * sm(0, 1, k), np.sin(np.pi * k)
    way = 2 * RUNG * hold
    for S, h in (('l', 0.), ('r', .5)):
        s, m = side(S)
        z, free = rung(t + h, .085, .085 + way)
        leg(p, S, v3(.105 * s, -SIDE + .150 + .075 * free, z + .085), v3(.42 * s, -1, .15), 10 + 14 * free, 8)
        z, free = rung(t + h + .5 + .04, 1.180, 1.180 + way)
        hand(p, S, v3(.165 * s, -SIDE + .095 + .050 * free, z - .020), (-.05 * s, -.80, .60), (.05 * s, -.60, -.80), (.80 * s, .15, -.70), 62 - 34 * free, 34 - 14 * free)
    tails(p, -6, 0, -18)
    return p


# ---------------------------------------------------------------- the arm round his neck
def _grip(neck, chin, br=0.):
    """she stands behind; neck is where his is, in her own measures"""
    def f(p):
        # her right arm goes round it, the hand of it held by the left at his other side; the left one over his mouth at first
        hand(p, 'r', neck + v3(.085, -.055, -.020), (.86, -.42, .10), (-.35, .85, -.20), (-.55, -.55, -.85), 30, 16)
        hand(p, 'l', chin, (-.88, -.40, .15), (.20, .95, 0), (.85, .10, -.65), 24, 16)
    return f


def take(t):
    p = Pose()
    reach, sink = sm(.02, .16, t), sm(.46, .74, t)
    shut, off = np.sin(TAU * 4 * t) * sm(.2, .3, t) * (1 - sm(.44, .52, t)), sm(.82, .97, t)
    p.off['pelvis'] = v3(.0, .070 * (1 - reach) + .055 * sm(.16, .30, t) + .020 * sink, .800 + .070 * reach - .385 * sink + .003 * shut) - PEL
    lean = 26 * (1 - reach) + 6 * reach - 9 * sm(.16, .30, t) * (1 - sink) + 24 * sink
    p.turn('pelvis', X(lean * .5) @ Z(6))
    p.turn('spine_01', X(lean * .2)), p.turn('spine_02', X(lean * .3 + 2) @ Y(1.5 * shut)), p.turn('spine_03', X(lean * .3 + 3) @ Z(5))
    p.turn('neck_01', X(-lean * .30) @ Y(-5)), p.turn('head', X(-lean * .35 + 3) @ Y(-9) @ Z(9))
    p.foot('l', -.150 + .03 * sink, yaw=12, x=.030)
    p.foot('r', .255 + .07 * sink, 0, 14 + 44 * sink, yaw=14, x=.020)
    # his neck: upright, then drawn back a little, then going down before her, and at last let go of on the ground
    n = v3(0, -BEHIND + .030, 1.395) + v3(0, .055, -.035) * sm(.14, .28, t) + v3(.0, -.085, -.560) * sink + v3(0, -.045, -.210) * sm(.72, .90, t)
    start_r, start_l = v3(-.250, -.180, .980), v3(.240, -.200, .990)
    q = Pose()
    q.Q, q.off = dict(p.Q), dict(p.off)
    _grip(n, n + v3(.050, -.085, .085) * (1 - sm(.24, .34, t)) + v3(.120, -.010, -.010) * sm(.24, .34, t))(q)
    hand(p, 'r', start_r, (.2, -.9, .2), (.8, .1, -.5), (-.8, .5, -.4), 26, 14)
    hand(p, 'l', start_l, (-.2, -.9, .2), (-.8, .1, -.5), (.8, .5, -.4), 26, 14)
    p = p.mix(q, reach * (1 - off))
    if off > 0:
        low = Pose()
        low.Q, low.off = dict(q.Q), dict(q.off)
        hand(low, 'r', v3(-.190, -.360, .420), (.2, -.85, -.45), (.75, .1, -.6), (-.85, .5, -.35), 30, 16)
        hand(low, 'l', v3(.190, -.400, .480), (-.2, -.88, -.4), (-.7, .1, -.7), (.85, .45, -.4), 26, 14)
        p = q.mix(low, off)
        p = p.mix(idle(0), sm(.90, 1., t))
    tails(p, -8 - 12 * sink, 0, -14 - 28 * sink)
    return p


def _stand():
    p = Pose()
    p.off['pelvis'] = v3(0, .005, -.020)
    p.foot('l', -.050, yaw=10, x=.010), p.foot('r', .070, yaw=12, x=.010)
    for S in 'lr':
        s, m = side(S)
        hand(p, S, v3(.275 * s, -.060, .860), (0, -.25, -.95), (-.95 * s, 0, -.1), (.4 * s, .9, 0), 24, 14)
    return p


def _held(t):
    """drawn back against her, both hands at her arm, then the knees go"""
    p = Pose()
    fight, limp = sm(.10, .20, t), sm(.42, .56, t)
    kick = np.sin(TAU * 4 * t) * fight * (1 - limp)
    sink = sm(.46, .74, t)
    p.off['pelvis'] = v3(.010 * kick, -.050 * fight + .010 * sink, .880 - .040 * fight - .420 * sink) - PEL
    p.turn('pelvis', X(-12 * fight * (1 - sink) + 4 * sink) @ Y(2 * kick))
    p.turn('spine_01', X(-3 * fight)), p.turn('spine_02', X(-5 * fight + 9 * limp) @ Y(2.5 * kick)), p.turn('spine_03', X(-5 * fight + 9 * limp))
    p.turn('neck_01', X(-10 * fight + 22 * limp)), p.turn('head', X(-14 * fight + 30 * limp) @ Y(6 * kick + 9 * limp) @ Z(5 * kick))
    for S, y, x in (('l', -.110, .030), ('r', .060, .030)):
        s, m = side(S)
        if sink < .02:
            p.foot(S, y, .02 * max(kick * s, 0), 14 * max(kick * s, 0), yaw=12, x=x)
        else:
            # down onto the knees, the feet slip back
            kn = y + .02
            leg(p, S, v3((.115 + x) * s, y + .070 + .400 * sink, .085 + .02 * np.sin(np.pi * sink)), v3(.12 * s, -1, .1 - .5 * sink), 62 * sink, 10)
    for S in 'lr':
        s, m = side(S)
        q = Pose()
        q.Q, q.off = dict(p.Q), dict(p.off)
        hand(q, S, v3(.095 * s, -.150, 1.330 - .420 * sink), (-.45 * s, -.10, .88), (.1 * s, .95, .1), (.75 * s, -.45, -.65), 58, 34)
        hand(p, S, v3(.260 * s, -.075 - .03 * sink, .850 - .400 * sink), (.05 * s, -.20, -.97), (-.9 * s, .3, 0), (.5 * s, .85, 0), 22, 12)
        k = fight * (1 - limp)
        for n in ('upperarm_', 'lowerarm_', 'hand_'):
            p.Q[n + S] = A.slerp(p.Q[n + S], q.Q[n + S], k)
        for n, r in q.Q.items():
            if n.endswith('_' + S) and any(f in n for f in ('index', 'middle', 'ring', 'pinky', 'thumb')):
                p.Q[n] = A.slerp(p.Q.get(n, np.eye(3)), r, k)
    return p


def prone(t=0.):
    """on his face, one arm under him, one leg drawn up a little; this is what lies there afterwards"""
    p = Pose()
    p.off['pelvis'] = v3(.0, .060, .130) - PEL
    p.turn('pelvis', X(86) @ Y(5))
    p.turn('spine_01', X(1)), p.turn('spine_02', X(-2) @ Z(3)), p.turn('spine_03', X(-3) @ Z(4))
    p.turn('neck_01', X(-4) @ Y(0) @ Z(24)), p.turn('head', X(-6) @ Z(46))
    leg(p, 'l', v3(.150, .930, .075), v3(.35, 0, -1), 64, 16)
    leg(p, 'r', v3(-.330, .760, .080), v3(-1, -.30, -.10), 64, 24)
    hand(p, 'l', v3(.330, -.690, .045), (.10, -.95, -.10), (0, 0, -1), (.9, .5, .15), 24, 14)
    hand(p, 'r', v3(-.330, -.130, .050), (-.25, .95, -.05), (0, .1, 1), (-.95, 0, .25), 34, 18)
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(4))
    return p


def taken(t):
    k = sm(.70, .92, t)
    p = _stand().mix(_held(t), sm(.06, .15, t))
    if k > 0:
        p = p.mix(prone(), k)
        # he goes down in an arc over his knees and not straight through the floor
        p.off['pelvis'] = np.asarray(p.off['pelvis'], float) + v3(0, -.050, .050) * np.sin(np.pi * k)
    return p


# ---------------------------------------------------------------- over her shoulder
def _load(p):
    """the right arm holds his legs before her, the left hand steadies his arm"""
    hand(p, 'r', v3(-.115, -.300, 1.205), (.80, -.50, .30), (.25, .85, -.45), (-.75, -.15, -.80), 40, 24)


def haul(t):
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = v3(.030 + .004 * sway, .020, .885 + .003 * br) - PEL
    p.turn('pelvis', X(6) @ Y(-3))
    p.turn('spine_01', X(5) @ Y(3)), p.turn('spine_02', X(6 + .7 * br) @ Y(5)), p.turn('spine_03', X(4 + 1.1 * br) @ Y(5))
    p.turn('neck_01', X(-6) @ Y(3)), p.turn('head', X(-9) @ Y(1) @ Z(6 + 4 * sway))
    p.foot('l', -.100, yaw=12, x=.035), p.foot('r', .110, yaw=14, x=.030)
    _load(p)
    hand(p, 'l', v3(.300, -.120, .900 + .003 * br), (0, -.40, -.90), (-.95, 0, -.1), (.5, .85, 0), 26, 14)
    tails(p, -4, 0, -8)
    return p


def haul_go(t):
    p = Pose()
    V, T = 1.30, .96
    duty = .62
    st = V * T * duty
    c, d = (lambda s: wave(t, 1, s)), (lambda s: wave(t, 2, s * 2))
    p.off['pelvis'] = v3(.022 + .034 * c(.30), .040, .865 + .020 * d(.315)) - PEL
    p.turn('pelvis', X(9 + 1.2 * d(.05)) @ Z(-6 * c(.02)) @ Y(-3 - 4 * c(.24)))
    p.turn('spine_01', X(5) @ Z(3 * c(.035)) @ Y(3 + 2 * c(.25))), p.turn('spine_02', X(6 + 1.2 * d(.10)) @ Z(4 * c(.055)) @ Y(5 + 2 * c(.27)))
    p.turn('spine_03', X(4 + 1.5 * d(.14)) @ Z(4 * c(.075)) @ Y(5))
    p.turn('neck_01', X(-8 - 1.0 * d(.18)) @ Y(3) @ Z(-3 * c(.06))), p.turn('head', X(-11 - 1.4 * d(.22)) @ Z(-3 * c(.07)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, -.360, -.360 + st, 16, 34, .080, 50)
        p.foot(S, y, z, a, yaw=6, x=.005)
    _load(p)
    k = wave(t, 1, .05)
    hand(p, 'l', v3(.310, -.080 - .110 * k, .910 + .030 * k), (0, -.45, -.88), (-.95, 0, -.1), (.55, .82, 0), 28, 14)
    tails(p, -4, 0, -10)
    return p


def lift(t):
    """from low beside him, up with him over her shoulder"""
    k = sm(.38, .96, t)
    a = idle(0)
    hand(a, 'r', v3(-.200, -.255, .470), (.15, -.85, -.50), (.75, .10, -.60), (-.85, .55, -.35), 30, 16)
    down = Pose()
    down.off['pelvis'] = v3(.0, .190, .400) - PEL
    down.turn('pelvis', X(44)), down.turn('spine_01', X(12)), down.turn('spine_02', X(14)), down.turn('spine_03', X(10))
    down.turn('neck_01', X(-12)), down.turn('head', X(-16))
    down.foot('l', -.190, yaw=12, x=.040), down.foot('r', .220, 0, 46, yaw=10, x=.030)
    hand(down, 'l', v3(.110, -.500, .200), (-.55, -.70, -.45), (-.5, .2, .8), (.85, .3, -.3), 34, 20)
    hand(down, 'r', v3(-.130, -.480, .210), (.55, -.70, -.45), (.5, .2, .8), (-.85, .3, -.3), 34, 20)
    tails(down, -20, 0, -50)
    p = a.mix(down, sm(0, .30, t))
    return p.mix(haul(0), k)


def hauled(t):
    """he hangs over her shoulder, bent at the hips: his middle is the shoulder, his head is behind her, his legs before her"""
    p = Pose()
    sway = np.sin(TAU * t)
    p.turn('pelvis', X(38))
    p.turn('spine_01', X(26)), p.turn('spine_02', X(26 + 1.0 * sway)), p.turn('spine_03', X(18 + 1.5 * sway))
    p.turn('neck_01', X(12 + 1.5 * sway)), p.turn('head', X(16 + 2 * sway) @ Z(8))
    c = PEL + np.asarray(p.off.get('pelvis', (0, 0, 0)), float)
    leg(p, 'l', c + v3(.100, .150, -.800), v3(.1, -1, .1), 30, 6)
    leg(p, 'r', c + v3(-.095, .185 + .01 * sway, -.785), v3(-.1, -1, .1), 34, 6)
    for S in 'lr':
        s, m = side(S)
        hand(p, S, c + v3(.190 * s, -.620 - .02 * sway, -.560), (0, -.15, -.98), (-.9 * s, .3, 0), (.6 * s, .8, .2), 22, 12)
    return p


A.CLIPS.update(Sneak_Idle=(idle, 4.2, 1), Sneak_Go=(go, GO[1], 1), Sneak_Crawl=(crawl, CRAWL[1], 1), Sneak_CrawlIdle=(crawl_idle, 4.4, 1), Sneak_In=(into, 1.1, 0), Sneak_Lock=(lock, 3.4, 1), Sneak_Climb=(climb, 1., 1), Sneak_Lain=(prone, .5, 1),
               Sneak_Take=(take, 2.7, 0), Sneak_Taken=(taken, 2.7, 0), Sneak_Haul=(haul, 4., 1), Sneak_HaulGo=(haul_go, .96, 1), Sneak_Lift=(lift, 1.5, 0), Sneak_Hauled=(hauled, 3., 1))


def stage(clip):
    """the ground, and what there is about her, for pictures"""
    import bpy
    def box(c, s):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        bpy.context.object.scale = s
    box((0, 0, -.01), (1.7, 2.8, .02))
    if clip == 'Sneak_Lock':
        box((0, -AWAY - .03, 1.), (1.2, .06, 2.)), box((0, -AWAY + .01, LOCK), (.06, .03, .12))
    elif clip == 'Sneak_Climb':
        for k in range(7):
            box((0, -SIDE, .085 + RUNG * k), (.44, .03, .03))
        for s in (-1, 1):
            box((.22 * s, -SIDE, 1.1), (.03, .05, 2.2))
    elif 'Crawl' in clip:
        box((0, 0, .91), (.1, 2.8, .02))
