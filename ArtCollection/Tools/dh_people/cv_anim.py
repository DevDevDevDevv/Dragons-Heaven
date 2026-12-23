"""Civilians: how they stand, walk, talk, trade, work and sit. Poses are written with Avocet's pose tools on a shorter skeleton
(one bone for four fingers). Every clip loops, so the crowd can play any of them on the graphics card."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import numpy as np
import av_anim as A, av_rig as RG
from av_anim import Pose, X, Y, Z, rot, wave, frame, arms, _gait, sm, unit, v3, J, HX, PALM, TAU, pi

SKEL = ['root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'] + [f'{b}_{s}' for s in 'lr' for b in
        ('clavicle', 'upperarm', 'lowerarm', 'hand', 'middle_01', 'middle_02', 'thumb_01', 'thumb_02', 'thigh', 'calf', 'foot', 'ball')]


def bones():
    return [b for b in RG.bones() if b[0] in SKEL]


def to(bone):
    """the bone of the short skeleton that takes over a weight"""
    n, _, s = bone.rpartition('_')
    for f in ('index', 'ring', 'pinky', 'middle', 'thumb'):
        if bone.startswith(f):
            return f"{'thumb' if f == 'thumb' else 'middle'}_0{min(int(n[-1]), 2)}_{s}"
    while bone not in SKEL:
        bone = A.PAR[bone]
    return bone


def bump(a, b, t):
    """0..1..0 between a and b, softly"""
    m = (b - a) * .28
    return sm(a, a + m, t) - sm(b - m, b, t)


def hand(p, S, at, d=(0, -1, 0), palm=(0, 0, -1), pole=(.5, .35, -.8), curl=22., thumb=None):
    """wrist to `at` (x away from the middle), fingers along d, palm facing `palm`; for the right side everything is mirrored"""
    s = 1 if S == 'l' else -1
    m = v3(s, 1, 1)
    F = frame(v3(*d) * m, v3(*palm) * m) @ frame(HX * m, PALM * m).T
    p.Q['clavicle_' + S] = Y(s * 3)
    p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, v3(*at) * m, v3(*pole) * m, F)
    p.fingers(S, curl, curl * .6 if thumb is None else thumb)


def base(t, m=0., old=0., sway=1., look=0., nod=0., side=1):
    """standing: m 0 as the women stand, 1 as the men; old: bent by years"""
    p = Pose()
    br, sw = wave(t, 2), np.sin(TAU * t) * sway
    p.off['pelvis'] = (-side * (.022 - .010 * m) + .005 * sw, .004 + .02 * old, -.012 - .022 * old + .002 * br)
    p.turn('pelvis', Z(4 * side) @ Y(side * (2.4 - 1.4 * m)) @ X(1. + 5 * old))
    p.turn('spine_01', Y(-side * 1.4 - .5 * sw) @ X(-1.5 + 9 * old))
    p.turn('spine_02', Y(-side * 1.2) @ X(-1. + .5 * br + 10 * old) @ Z(-2 * side))
    p.turn('spine_03', X(-1.6 + .9 * br + 7 * old) @ Z(-2 * side))
    p.turn('neck_01', X(2.5 - .5 * br - 6 * old) @ Z(look * .3))
    p.turn('head', Z(look * .7) @ X(1.5 - .4 * br + nod - 12 * old) @ Y(-1.5 * side))
    a, b = ('r', 'l') if side > 0 else ('l', 'r')
    p.foot(a, -.004, yaw=-8 - 6 * m, x=-.004 + .018 * m)
    p.foot(b, -.050, yaw=-15 - 6 * m, x=.034 + .012 * m)
    arms(p, 24 - 4 * m + .5 * br, out=(2 + 3 * m, 3 + 3 * m), swing=(-3 + .6 * br - 8 * old, 3 + .6 * br - 8 * old), bend=(20 + 10 * old, 24 + 10 * old), curl=22)
    return p


looks = lambda t: 22 * bump(.10, .42, t) - 18 * bump(.55, .90, t)


def idle_a(t):
    return base(t, 0, look=looks(t))


def idle_b(t):
    p = base(t, 1, look=-looks((t + .3) % 1), side=-1)
    hand(p, 'l', (.215, .020, .985 + .003 * wave(t, 2)), (-.45, -.55, -.70), (-.75, .1, .55), (1., .45, .1), 30)          # one hand on the hip
    return p


def idle_c(t):
    """arms crossed, waiting; the weight goes from foot to foot"""
    p = base(t, .7, sway=2.4, look=looks((t + .15) % 1) * 1.2)
    b = .004 * wave(t, 2)
    hand(p, 'l', (-.085, -.205, 1.175 + b), (-.90, .10, .30), (.0, .95, .1), (.9, -.1, -.6), 34)
    hand(p, 'r', (-.110, -.235, 1.215 + b), (-.92, .20, -.10), (.0, .95, -.1), (.9, -.1, -.6), 26)
    return p


def idle_old(t):
    p = base(t, .5, 1., look=looks(t) * .8)
    for S, x in (('l', -.01), ('r', .02)):                                                             # hands folded on the small of the back
        hand(p, S, (x, .150, 1.000 + (.02 if S == 'r' else 0)), (-.95, .05, -.2), (0, 1, .1), (.9, .5, 0), 30)
    return p


def talk_a(t):
    """explains something: the right hand draws it in the air, the left comes in at the end"""
    n = 5 * np.sin(TAU * 3 * t) * bump(0, 1, t)
    p = base(t, .3, look=6 * np.sin(TAU * t), nod=n * .6)
    k = bump(.02, .72, t)
    c = 1 - bump(.0, 1., t)
    x, z = .06 * np.sin(TAU * 2 * t), .05 * np.sin(TAU * 4 * t + .6)
    a = base(t, .3, look=6 * np.sin(TAU * t), nod=n * .6)
    hand(a, 'r', (.205 + x, -.255 - .03 * np.cos(TAU * 2 * t), 1.165 + z), (-.10 + 2 * x, -.95, .25 + 2 * z), (-.45, -.1, .88), curl=20 + 10 * np.sin(TAU * 2 * t))
    p = p.mix(a, k)
    b = base(t, .3)
    b.Q.update({n_: q for n_, q in p.Q.items() if not n_.endswith('_l')})
    b.Q.update({n_: q for n_, q in base(t, .3).Q.items() if n_.endswith('_l') and n_[:3] in ('thi', 'cal', 'foo', 'bal')})
    hand(b, 'l', (.215, -.230, 1.125 + .04 * np.sin(TAU * 3 * t)), (.10, -.95, .15), (-.35, -.1, .93), curl=18)
    return p.mix(b, bump(.50, .97, t))


def talk_b(t):
    """both hands open, a shrug, a laugh"""
    sh = bump(.30, .60, t)
    p = base(t, .8, look=-8 * np.sin(TAU * t), nod=-7 * bump(.55, .92, t) + 2 * np.sin(TAU * 4 * t))
    p.turn('spine_03', X(-4 * bump(.55, .95, t)))
    a = Pose()
    a.Q, a.off = dict(p.Q), dict(p.off)
    b = .03 * np.sin(TAU * 2 * t)
    for S, q in (('l', 0), ('r', .4)):
        hand(a, S, (.235 + .06 * sh, -.225, 1.120 + .06 * sh + b * np.cos(q * TAU)), (.45 + .3 * sh, -.85, .10), (-.15 + .3 * sh, -.15, .95), curl=16)
        a.turn('clavicle_' + S, Y((-1 if S == 'l' else 1) * 9 * sh))
    return p.mix(a, bump(.04, .96, t))


def listen(t):
    """a hand at the chin, nodding now and then"""
    p = base(t, .5, look=5 * np.sin(TAU * t), nod=6 * bump(.2, .34, t) + 6 * bump(.30, .44, t) + 5 * bump(.7, .84, t), side=-1)
    hand(p, 'l', (-.055, -.200, 1.130), (-.95, -.05, .1), (0, .5, .86), (.9, .0, -.6), 30)
    hand(p, 'r', (.060, -.190, 1.395 + .003 * wave(t, 2)), (-.35, .15, .92), (-.55, .75, -.1), (.55, -.2, -1.), 46)
    return p


SEAT_H = .46


def sit(t, look=0., nod=0., lean=0.):
    """on a bench or a stool: the ground is at 0, the seat at .46 (the game lifts the figure when a seat is higher)"""
    p = Pose()
    br = wave(t, 2)
    p.off['pelvis'] = v3(0, .030, SEAT_H + .105) - J['pelvis']
    p.turn('pelvis', X(-8 + lean * .5))
    p.turn('spine_01', X(5 + lean * .3))
    p.turn('spine_02', X(6 + .5 * br + lean * .2))
    p.turn('spine_03', X(3 + .8 * br))
    p.turn('neck_01', X(-3 - .5 * br) @ Z(look * .3))
    p.turn('head', X(-3 + nod - lean * .5) @ Z(look * .7))
    for S, x, y in (('l', .030, -.400), ('r', .012, -.345)):
        p.foot(S, y, yaw=-9, x=x)
    return p


def lap(p, t):
    for S, x, y in (('l', .095, -.300), ('r', .090, -.280)):
        hand(p, S, (x, y, .665 + .002 * wave(t, 2)), (-.25, -.95, -.12), (-.1, -.1, -1.), (1., .5, .0), 20)
    return p


def sit_a(t):
    return lap(sit(t, looks(t) * 1.3), t)


def sit_talk(t):
    p = lap(sit(t, 9 + 7 * np.sin(TAU * t), 4 * np.sin(TAU * 3 * t)), t)
    a = lap(sit(t, 9 + 7 * np.sin(TAU * t), 4 * np.sin(TAU * 3 * t)), t)
    hand(a, 'r', (.200 + .05 * np.sin(TAU * 2 * t), -.300, .945 + .05 * np.sin(TAU * 3 * t)), (-.05, -.95, .3), (-.4, -.1, .9), curl=20)
    return p.mix(a, bump(.08, .80, t))


def sit_eat(t):
    """at a counter: a spoon goes to the mouth twice, a look around"""
    p = sit(t, 20 * bump(.62, .95, t), 0, 14)
    hand(p, 'l', (.120, -.330, .865), (-.75, -.65, .0), (0, 0, -1.), (.9, .4, -.5), 24)
    k = bump(.06, .30, t) + bump(.34, .58, t)
    lo, hi = v3(.105, -.340, .885), v3(.075, -.215, 1.060)
    at = lo + (hi - lo) * k + v3(0, -.05, .02) * np.sin(pi * k)
    hand(p, 'r', at, (-.55, -.75 + .75 * k, .15 + .55 * k), (-.35, .3, -.85 + .9 * k), (.9, .2, -.6), 52, 40)
    return p


def sell(t):
    """behind the counter: shows the goods, weighs them in the hand, calls out"""
    p = base(t, .6, look=16 * np.sin(TAU * t), nod=3)
    p.turn('pelvis', X(4)), p.turn('spine_01', X(4))
    k = bump(.05, .45, t)
    x = .10 * np.sin(TAU * t)
    a = Pose()
    a.Q, a.off = dict(p.Q), dict(p.off)
    hand(p, 'l', (.200, -.290, 1.020), (-.2, -.95, -.15), (0, -.1, -1.), (.8, .5, -.5), 14)
    hand(p, 'r', (.200, -.290, 1.020), (-.2, -.95, -.15), (0, -.1, -1.), (.8, .5, -.5), 14)
    hand(a, 'l', (.200, -.290, 1.020), (-.2, -.95, -.15), (0, -.1, -1.), (.8, .5, -.5), 14)
    hand(a, 'r', (.150 + x, -.340, 1.150 + .03 * np.sin(TAU * 3 * t)), (-.1, -.95, .2), (-.1, 0, 1.), (.7, .4, -.8), 30)
    p = p.mix(a, k)
    c = Pose()
    c.Q, c.off = dict(p.Q), dict(p.off)
    hand(c, 'l', (.330, -.260, 1.200 + .02 * np.sin(TAU * 4 * t)), (.55, -.75, .3), (-.3, -.2, .9), (.8, .4, -.6), 12)
    return p.mix(c, bump(.55, .92, t))


def buy(t):
    """in front of a stall: bends over the goods, picks one up, turns it, thinks"""
    le = .6 + .4 * np.sin(TAU * t - 1)
    p = base(t, .3, look=14 * np.sin(TAU * t + 1), nod=9)
    p.turn('pelvis', X(5 * le)), p.turn('spine_01', X(6 * le)), p.turn('spine_02', X(4 * le))
    k = bump(.10, .60, t)
    a = Pose()
    a.Q, a.off = dict(p.Q), dict(p.off)
    hand(a, 'r', (.120, -.330 + .06 * np.cos(TAU * t), 1.060 + .10 * bump(.22, .56, t)), (-.35, -.85, .2 + .3 * np.sin(TAU * 2 * t)), (-.4, .1, .85 * np.sin(TAU * t) + .3), (.8, .3, -.7), 40)
    p = p.mix(a, k)
    c = Pose()
    c.Q, c.off = dict(p.Q), dict(p.off)
    hand(c, 'l', (.060, -.215, 1.375), (-.35, .15, .92), (-.55, .75, -.1), (.55, -.2, -1.), 46)
    return p.mix(c, bump(.60, .96, t))


def bench(t):
    """hammering at a bench: three blows and a look at the work"""
    b = 0.
    for i in range(3):
        u = (t - .04 - i * .20) / .20
        if 0 <= u <= 1:
            b = max(b, sm(0, .55, u) - sm(.62, .80, u) ** .7)
    p = base(t, 1., look=-6, nod=14)
    p.turn('pelvis', X(9)), p.turn('spine_01', X(8 - 3 * b)), p.turn('spine_02', X(5 - 4 * b) @ Z(-7 * b))
    hand(p, 'l', (.130, -.370, .985), (-.55, -.80, -.1), (0, 0, -1.), (.9, .4, -.5), 30)
    hand(p, 'r', v3(.150, -.350, 1.010) + v3(.10, .16, .33) * b, (-.35 + .2 * b, -.90 + .5 * b, .05 + .8 * b), (-.85, .3, -.1), (.8, .4, -.5), 74, 50)
    return p


def crank(t):
    """leaning into a big spanner, there and back"""
    a = np.sin(TAU * 2 * t)
    p = base(t, 1., look=0, nod=8)
    p.turn('pelvis', X(10 + 4 * a)), p.turn('spine_01', X(8 + 3 * a) @ Z(5 * a)), p.turn('spine_02', X(5 + 3 * a) @ Z(5 * a))
    p.foot('l', -.160, yaw=-6, x=.02), p.foot('r', .130, yaw=-24, x=.03)
    for S, x, z in (('l', .06, .10), ('r', .02, -.04)):
        s = 1 if S == 'l' else -1
        hand(p, S, (x + s * .07 * a, -.390 + .03 * a, 1.060 + z + .05 * a), (-.65, -.72, .15), (-.1, -.3, -1.), (.9, .3, -.4), 80, 60)
    return p


def _walk(t, m=0., old=0., V=1.35, T=1.02):
    p = Pose()
    duty = .60 + .04 * old
    run_ = V * T * duty
    c = lambda s: wave(t, 1, s)
    k = 1 - .45 * m
    p.off['pelvis'] = ((.020 - .004 * m) * c(.31), -.012 + .02 * old, -.036 - .03 * old + .013 * (1 - .5 * old) * wave(t, 2, .60))
    p.turn('pelvis', Z(-6.5 * k * c(.02)) @ Y(-3.2 * k * c(.28)) @ X(3. + 6 * old))
    p.turn('spine_01', Z(3 * c(.02)) @ Y(1.8 * k * c(.28)) @ X(9 * old))
    p.turn('spine_02', Z(4.5 * c(.03)) @ Y(1.8 * k * c(.28)) @ X(.8 + 9 * old))
    p.turn('spine_03', Z((5 + 2 * m) * c(.04)) @ X(.5 + .8 * wave(t, 2, .2) + 6 * old))
    p.turn('neck_01', Z(-3 * c(.04)) @ X(-1.5 - 6 * old))
    p.turn('head', Z(-3 * c(.04)) @ X(-1.6 - .9 * wave(t, 2, .25) - 12 * old))
    front = -.27 * run_ / (.60 * 1.35 * 1.02) - .105 + .03 * old
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, front, front + run_, 22 - 12 * old, 34 - 16 * old, .085 - .05 * old, 50 - 24 * old)
        p.foot(S, y, z, a, yaw=-5 - 5 * m, x=-.030 + .024 * m + .01 * old)
    sw = (22 - 8 * old) * c(.05)
    arms(p, 25 - 5 * m, out=(3 + 4 * m, 4 + 4 * m), swing=(sw - 3 - 8 * old, -sw - 3 - 8 * old), bend=(25 + 12 * old - 12 * c(.10), 25 + 12 * old + 12 * c(.10)), curl=24 + 8 * m)
    return p


SPEED = dict(Walk_F=(1.32, 1.02), Walk_M=(1.42, 1.06), Walk_Old=(.78, 1.16), Carry=(1.12, 1.04), Flee=(3.60, .66))
walk_f = lambda t: _walk(t, 0., 0., *SPEED['Walk_F'])
walk_m = lambda t: _walk(t, 1., 0., *SPEED['Walk_M'])


def walk_old(t):
    return _walk(t, .5, 1., *SPEED['Walk_Old'])


def carry(t):
    """a crate held against the chest"""
    p = _walk(t, .8, 0., *SPEED['Carry'])
    p.turn('spine_01', X(-6)), p.turn('spine_02', X(-3))
    G, o = p.world('spine_03')
    R = J['spine_03']
    for S in 'lr':
        s = 1 if S == 'l' else -1
        at = o + G @ (v3(.205 * s, -.300, 1.075) - R)
        hand(p, S, at * v3(s, 1, 1), (-.45, -.88, .05), (-.75, .1, .65), (.9, .5, -.6), 40)
    return p


def flee(t):
    """running away, bent low, a look over the shoulder"""
    V, T = SPEED['Flee']
    p = A.run(t)
    p.turn('head', Z(16 * bump(.0, 1., t)))
    duty = .30
    st = V * T * duty
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, -.30, -.30 + st, 10, 44, .270, 80)
        p.foot(S, y, z, a, yaw=-3, x=-.040)
    return p


def guard(t):
    """at ease: feet apart, hands behind the back, eyes along the street"""
    p = base(t, 1., look=26 * bump(.08, .45, t) - 26 * bump(.55, .94, t), sway=.4)
    p.off['pelvis'] = (0, .004, -.020 + .002 * wave(t, 2))
    p.Q['pelvis'] = X(0)
    for S in 'lr':
        p.foot(S, -.01, yaw=-16, x=.055)
    p.turn('spine_03', X(-3))
    for S, x in (('l', -.02), ('r', .02)):
        hand(p, S, (x, .155, 1.010 + (.03 if S == 'r' else 0)), (-.95, .05, -.2), (0, 1, .1), (.9, .5, 0), 34)
    return p


def wave_(t):
    """a greeting: the right arm goes up and waves"""
    p = base(t, .4, nod=-3)
    a = Pose()
    a.Q, a.off = dict(p.Q), dict(p.off)
    x = .07 * np.sin(TAU * 4 * t)
    hand(a, 'r', (.300 + x, -.130, 1.545), (.25 + 3.2 * x, -.10, .95), (0, -1, 0), (.9, .1, -.7), 8)
    a.turn('clavicle_r', Y(-9))
    return p.mix(a, bump(.04, .94, t))


def look(t):
    """looks up at the towers, a hand against the sun"""
    p = base(t, .3, look=20 * np.sin(TAU * t), nod=-15)
    p.turn('spine_03', X(-6))
    a = Pose()
    a.Q, a.off = dict(p.Q), dict(p.off)
    hand(a, 'l', (.115, -.150, 1.605), (-.85, -.30, .25), (0, -.55, -.8), (.8, -.2, -.7), 8)
    return p.mix(a, bump(.10, .75, t))


def startle(t):
    """flinches and cowers; held while the danger lasts"""
    sh = .5 * np.sin(TAU * 6 * t)
    p = base(t, .4, nod=12)
    p.off['pelvis'] = (0, .05, -.155 + .002 * sh)
    p.turn('pelvis', X(14)), p.turn('spine_01', X(10)), p.turn('spine_02', X(9)), p.turn('spine_03', X(5))
    p.foot('l', -.10, yaw=-12, x=.04), p.foot('r', .08, 0, 14, yaw=-14, x=.04)
    G, o = p.world('head')
    for S in 'lr':
        s = 1 if S == 'l' else -1
        at = o + G @ v3(.115 * s, -.040, .125 + .004 * sh)
        hand(p, S, at * v3(s, 1, 1), (-.55, .25, .80), (-.80, .4, -.3), (.9, -.45, -.3), 24)
    return p


CLIPS = dict(Idle_A=(idle_a, 6.4), Idle_B=(idle_b, 7.0), Idle_C=(idle_c, 7.6), Idle_Old=(idle_old, 7.2), Talk_A=(talk_a, 5.2), Talk_B=(talk_b, 4.8), Listen=(listen, 5.6),
             Sit_A=(sit_a, 7.4), Sit_Talk=(sit_talk, 5.0), Sit_Eat=(sit_eat, 6.0), Sell=(sell, 6.4), Buy=(buy, 6.8), Bench=(bench, 3.4), Crank=(crank, 4.0), Guard=(guard, 9.0),
             Wave=(wave_, 2.6), Look=(look, 6.0), Startle=(startle, 1.6), Walk_F=(walk_f, SPEED['Walk_F'][1]), Walk_M=(walk_m, SPEED['Walk_M'][1]), Walk_Old=(walk_old, SPEED['Walk_Old'][1]),
             Carry=(carry, SPEED['Carry'][1]), Flee=(flee, SPEED['Flee'][1]))


def short(p):
    """the four fingers' curl on one bone"""
    for S in 'lr':
        if f'middle_02_{S}' in p.Q:
            p.Q[f'middle_02_{S}'] = p.Q[f'middle_02_{S}'] @ A.slerp(np.eye(3), p.Q.get(f'middle_03_{S}', np.eye(3)), .6)
            p.Q[f'thumb_02_{S}'] = p.Q[f'thumb_02_{S}'] @ A.slerp(np.eye(3), p.Q.get(f'thumb_03_{S}', np.eye(3)), .5)
    return p
