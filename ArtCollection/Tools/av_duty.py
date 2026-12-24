"""Avocet: what the crew of the Imperial airship does at its places (UDHShipCrew::Clip asks for A_Avocet_Duty_<name>). Drawn like av_rest.py, in
the same frame: whoever it is faces -Y, the root is where he stands, metres, z up. All of them go round for ever.
  Guard_A, Guard_B   hands behind the back; thumbs in the belt
  Work_A, Work_B     at a console: levers and keys; one hand on its edge, the other at a dial, bent over to read it
  Steer              both hands on the spokes of the great wheel
  Tally              standing, a list on the left arm, counting
  Write, Eat         seated like Rest_Sit_A, the table before him TABLE high
  Order              hand on the hip, pointing, sweeping over what is to be done
  Talk_A, Talk_B     telling something with both hands; listening, a hand at the chin
  Crank              a wheel of WHEEL radius turned with both hands
  Carry              down to a crate, up with it, a turn, down again
  Drill              attention, salute, at ease
  Spar               on guard with the fists, two straight ones and a hook"""
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, Pose, wave, idle, TAU
from av_rest import hand, leg, side, cloth, trunk, hips, bump, crossed, ARMS, SEAT_BACK
from ck import v3, unit, sm

PEL = J['pelvis']
DESK, TOP = .60, .925            # the edge of a console ahead of him and how high his hands are over it
TABLE = .78
WHEEL, HUB = .19, 1.02


def keys(t, *K):
    """value over a round of keyframes (time, value), soft at each; the last leads back to the first"""
    K = [(k[0], np.asarray(k[1], float)) for k in K]
    K = K + [(K[0][0] + 1., K[0][1])]
    t = t if t >= K[0][0] else t + 1.
    for (t0, a), (t1, b) in zip(K, K[1:]):
        if t0 <= t <= t1:
            return a + (b - a) * sm(0., 1., (t - t0) / (t1 - t0))
    return K[0][1]


def stand(t, lean=0., wide=.0, look=0., nod=0., x=0., y=0., low=0., looks=1.):
    """on both feet, arms not set yet; lean: forward from the hips, look and nod: the head"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = v3(x + .005 * sway, y + .0022 * lean, -.012 - low + .002 * br)
    p.turn('pelvis', X(.45 * lean) @ Y(1.0 * sway + 60 * x))
    p.turn('spine_01', X(.25 * lean) @ Y(-.5 * sway - 30 * x)), p.turn('spine_02', X(.20 * lean - 1.0 + .5 * br) @ Y(-.5 * sway - 30 * x)), p.turn('spine_03', X(.10 * lean - 1.6 + .9 * br))
    p.turn('neck_01', X(2 - .25 * lean - .5 * br + .4 * nod) @ Z(.35 * look)), p.turn('head', X(1 - .25 * lean - .4 * br + .6 * nod) @ Z(.65 * look))
    p.foot('l', -.030, yaw=10, x=.035 + wide), p.foot('r', .010, yaw=10, x=.020 + wide)
    return p


# ---------------------------------------------------------------- on guard
def guard_a(t):
    """hands behind the back, now and then a look to either side"""
    look = 24 * bump(t, .16, .26, .40, .50) - 26 * bump(t, .60, .70, .84, .94)
    p = stand(t, -2, .045, look)
    br = wave(t, 2)
    G, o = p.world('spine_01')
    at = lambda x, y, z: o + G @ (v3(x, y, z) - J['spine_01'])
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(7) @ Z(5 * s))
    hand(p, 'l', at(.050, .205, .985 + .001 * br), G @ v3(-.86, .05, -.42), G @ v3(.10, 1, -.05), G @ v3(.85, .75, -.10), 26, 14)
    hand(p, 'r', at(-.045, .240, 1.000 + .001 * br), G @ v3(.86, .02, -.36), G @ v3(-.10, 1, -.05), G @ v3(-.85, .75, -.10), 44, 26)
    return p


def guard_b(t):
    """thumbs in the belt, the weight goes from one leg to the other"""
    k = keys(t, (0., -.026), (.42, -.026), (.52, .024), (.92, .024))
    look = 16 * bump(t, .10, .20, .34, .44) - 20 * bump(t, .62, .72, .82, .92)
    p = stand(t, 0, .030, look, x=float(k))
    br = wave(t, 2)
    G, o = p.world('pelvis')
    at = lambda x, y, z: o + G @ (v3(x, y, z) - PEL)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-2))
        hand(p, S, at(.178 * s, -.085, 1.055 + .001 * br), G @ v3(-.52 * s, -.40, -.62), G @ v3(-.50 * s, .72, -.10), G @ v3(1.0 * s, .30, -.10), 46, 6)
    return p


# ---------------------------------------------------------------- at work, standing
def _over(p, S, x, y, z, press=0., curl=20.):
    """a hand on the slope of a console, its fingers ahead and a little down"""
    s, m = side(S)
    hand(p, S, v3(x, y, z), (-.10 * s, -.96, -.22 - press), (0, .10, -1), (.75 * s, .45, -.55), curl, 12)


def work_a(t):
    """the left hand on a lever that goes there and back, the right one from key to key"""
    r = keys(t, (.02, (-.17, 0)), (.16, (-.06, 0)), (.30, (-.27, 1)), (.44, (-.20, 0)), (.60, (-.05, 1)), (.76, (-.30, 0)), (.90, (-.17, 1)))
    lev = float(keys(t, (.05, 0.), (.22, 0.), (.34, 1.), (.62, 1.), (.74, 0.)))
    look = -5 + 9 * lev - 14 * bump(t, .44, .54, .62, .72)
    p = stand(t, 13, .01, look, 17 - 13 * bump(t, .44, .54, .62, .72), low=.004)
    tap = .030 * np.abs(np.sin(TAU * 5.5 * t)) ** 3 * (1 - bump(t, .44, .5, .66, .74))
    for S in 'lr':
        p.turn('clavicle_' + S, X(-6))
    s = 1
    hand(p, 'l', v3(.205, -DESK + .085 - .085 * lev, TOP + .115 - .035 * lev), (-.12, -.80, -.55), (-.85, .10, -.40), (.80, .50, -.50), 52, 34)
    _over(p, 'r', r[0], -DESK + .040 - .070 * r[1], TOP + .040 + .016 * r[1] + tap, .10 * (1 - tap / .03), 24)
    return p


def work_b(t):
    """one hand on the edge, bent over a dial which the other hand sets; then up and a look at what has come of it"""
    up = bump(t, .56, .68, .82, .95)
    p = stand(t, 22 - 13 * up, .02, -7 + 15 * up, 14 - 20 * up, x=.020, low=.006)
    tw = 26 * np.sin(TAU * 4 * t) * (1 - up)
    for S in 'lr':
        p.turn('clavicle_' + S, X(-6))
    hand(p, 'l', v3(.265, -DESK + .115, TOP - .055), (-.30, -.90, -.16), (0, -.10, -1), (.80, .50, -.30), np.array([[20, 34, 22]] * 4), 16)
    a = v3(-.120, -DESK + .005, TOP + .055)
    b = v3(-.225, -DESK + .180, TOP + .010)
    at = a + (b - a) * up
    w = np.radians(tw)
    hand(p, 'r', at, (.10, -.93, -.30), (.55 * np.cos(w) + .8 * np.sin(w), .15, -.85 * np.cos(w) + .5 * np.sin(w)), (-.75, .45, -.55), 34 - 8 * up, 30 - 14 * up)
    return p


def steer(t):
    """the great wheel: a little to one side, back, a little to the other; the look goes far ahead"""
    a = .20 * np.sin(TAU * t) + .07 * np.sin(TAU * 2 * t + 1)
    p = stand(t, 11, .06, 7 * np.sin(TAU * t + .8), -3, y=-.045, low=.010)
    p.turn('spine_03', Y(-7 * a) @ Z(10 * a))
    c, R = v3(0, -.690, 1.330), .47
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-9))
        q = a + (np.radians(-34) if s > 0 else np.radians(180 + 34))         # where on the wheel he holds it, seen from behind
        e = v3(np.cos(q), 0, np.sin(q))
        at = c + e * R * .86 + v3(0, .075, 0)
        hand(p, S, at, unit(v3(-.10 * s, -.78, .35)), unit(v3(-.35 * s, -.40, -.75)), (.85 * s, .40, -.65), 58, 40)
    return p


def tally(t):
    """a list on the left arm: three things looked at and written down one after the other"""
    look = float(keys(t, (.0, 0.), (.06, 26.), (.17, 26.), (.24, 0.), (.38, 0.), (.45, -30.), (.55, -30.), (.62, 0.), (.90, 0.)))
    up = abs(look) / 30.
    p = stand(t, 3, .015, look, 24 * (1 - up) - 3)
    G, o = p.world('spine_03')
    at = lambda x, y, z: o + G @ (v3(x, y, z) - J['spine_03'])
    w = (1 - up)
    wr = v3(.012 * np.sin(TAU * 13 * t), .006 * np.sin(TAU * 9 * t), 0) * w
    p.turn('clavicle_l', X(-4)), p.turn('clavicle_r', X(-3))
    hand(p, 'l', at(.085, -.330, 1.105), G @ v3(-.62, -.74, .10), G @ v3(.10, .10, 1), G @ v3(.70, .30, -.75), 16, 20)
    hand(p, 'r', at(-.075, -.300, 1.195 + .02 * up) + G @ wr, G @ v3(.62, -.62, -.40), G @ v3(.45, .35, -.70), G @ v3(-.80, .25, -.55), 44, 34)
    return p


# ---------------------------------------------------------------- at a table
def _seat(t, lean, look=0., nod=0.):
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    hips(p, .003 * sway)
    trunk(p, -8 + .35 * lean, 4 + .25 * lean, 4 + .22 * lean + .4 * br, 3 + .18 * lean + .7 * br, -1 + .4 * nod, 1 + .6 * nod, 1.2 * sway)
    p.turn('neck_01', Z(.35 * look)), p.turn('head', Z(.65 * look))
    p.foot('l', .150, yaw=9, x=.030), p.foot('r', .235, 0, 14, yaw=5, x=.026)
    for S in 'lr':
        p.turn('clavicle_' + S, X(-5))
    cloth(p)
    return p


def write(t):
    """line after line; twice he looks up and thinks"""
    up = bump(t, .40, .47, .56, .63)
    line = (t * 6) % 1.
    p = _seat(t, 24 - 9 * up, 10 * up, 22 - 24 * up)
    x = -.150 + .115 * sm(0, .86, line) * (1 - sm(.90, 1., line))
    w = 1 - up
    hand(p, 'l', v3(.150, .020, TABLE + .040), (-.72, -.62, -.06), (0, .02, -1), (.85, .45, -.30), 12, 14)
    at = v3(x, .035 + .010 * np.sin(TAU * 17 * t) * w, TABLE + .062 + .004 * np.sin(TAU * 26 * t) * w)
    at = at + (v3(-.055, .235, 1.085) - at) * up * .55
    hand(p, 'r', at, (.52, -.72, -.36 + .3 * up), (.50, .20, -.78), (-.85, .45, -.35), 44, 34)
    return p


def eat(t):
    """spoon and bowl: three times down and up, then he chews and looks about"""
    rest = bump(t, .70, .78, .93, .99)
    q = (t / .72 * 3) % 1. if t < .72 else 0.
    up = bump(q, .30, .56, .66, .92)
    p = _seat(t, 20 - 6 * rest, 22 * rest, 12 + 5 * up - 12 * rest)
    p.turn('head', X(1.4 * np.sin(TAU * 14 * t) * rest))
    hand(p, 'l', v3(.165, .030, TABLE + .050), (-.55, -.80, .0), (-.70, .10, -.60), (.85, .45, -.35), 30, 24)
    H, h = p.world('head')
    mouth = h + H @ v3(0, -.115, .040)
    bowl = v3(-.105, .055, TABLE + .125)
    at = bowl + (mouth + v3(-.125, .020, -.075) - bowl) * up + v3(0, 0, .02 * np.sin(np.pi * q))
    hand(p, 'r', at, unit(v3(.62 + .25 * up, -.60 + .35 * up, -.40 + .52 * up)), unit(v3(.30, .55, -.45)), (-.90, .20, -.45), 48, 36)
    return p


# ---------------------------------------------------------------- with others
def order(t):
    """a hand on the hip; the other points at something, sweeps on to the next and comes back"""
    a = bump(t, .06, .16, .52, .64)
    b = bump(t, .26, .36, .52, .62)
    n = bump(t, .70, .74, .78, .82) + bump(t, .80, .84, .88, .92)
    p = stand(t, 3 * a, .015, -26 * a + 44 * b * a, 7 * n + 3 * a, x=.018)
    br = wave(t, 2)
    G, o = p.world('pelvis')
    p.turn('clavicle_l', X(3))
    hand(p, 'l', o + G @ (v3(.205, .045, 1.030 + .001 * br) - PEL), G @ v3(-.62, -.62, -.42), G @ v3(-.80, .30, -.20), G @ v3(1, .45, .10), 26, 34)
    T, u = p.world('spine_03')
    away = np.radians(-30 + 58 * b)                                          # where he points, seen from above
    d = v3(np.sin(away), -np.cos(away), .02 + .05 * np.sin(TAU * 6 * t) * (1 - b))
    low, high = v3(-.225, -.060, .830), u + T @ (v3(-.170, -.02, 1.385) - J['spine_03']) + d * .485
    p.turn('clavicle_r', X(-3 - 8 * a) @ Z(-6 * a))
    mid = v3(-.300, -.290, 1.080) * 4 * a * (1 - a) + (low * (1 - a) + high * a) * (1 - 4 * a * (1 - a))
    curl = np.array([[22 - 20 * a, 24 - 22 * a, 16 - 14 * a]] + [[24 + 36 * a, 26 + 44 * a, 18 + 30 * a]] * 3)
    hand(p, 'r', mid, unit(v3(.05, -.15, -1) * (1 - a) + d * a), unit(v3(.9, .1, 0) * (1 - a) + v3(.75, .15, -.65) * a), unit(v3(-.55, .85, -.25) * (1 - a) + v3(-.75, .25, -.75) * a), curl, 14 + 16 * a)
    return p


def talk_a(t):
    """he tells it with both hands: so big, and then away with it"""
    a = bump(t, .05, .14, .40, .50)
    b = bump(t, .55, .63, .76, .88)
    p = stand(t, 3 + 2 * a, .010, 9 * np.sin(TAU * t) + 8 * b, 3 + 4 * np.sin(TAU * 3 * t) * a, x=-.020)
    beat = .022 * np.sin(TAU * 7 * t) * a
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-3 * a - 3 * b))
        low = v3(.215 * s, -.070, .850)
        big = v3((.170 + .06 * np.sin(TAU * 1.5 * t)) * s, -.330, 1.090 + beat)
        off = v3((.330 if s < 0 else .200) * s, -.290, 1.150 if s < 0 else 1.000)
        k = b if s < 0 else b * .45
        at = low + (big - low) * a + (off - low) * k
        d = unit(v3(.02 * s, -.20, -1) * (1 - a - k) + v3(-.05 * s, -.95, .20) * a + v3(.45 * s, -.80, .35) * k)
        q = unit(v3(-.95 * s, .10, 0) * (1 - a - k) + v3(-.85 * s, .10, .40) * a + v3(-.25 * s, .20, .95) * k)
        hand(p, S, at, d, q, unit(v3(.60 * s, .80, -.25)), 24 - 10 * a - 10 * k, 14)
    return p


def talk_b(t):
    """he listens: one arm across, the chin on the other hand, and nods"""
    n = bump(t, .22, .26, .29, .33) + bump(t, .32, .36, .39, .43) + .7 * bump(t, .74, .78, .81, .86)
    p = stand(t, 1, .010, 7 * np.sin(TAU * t + 1), 5 + 8 * n, x=.022)
    br = wave(t, 2)
    G, o = p.world('spine_03')
    at = lambda x, y, z: o + G @ (v3(x, y, z) - J['spine_03'])
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-5) @ Z(-4 * s))
    hand(p, 'l', at(-.085, -.195, 1.115 + .003 * br), G @ v3(-.94, .16, .05), G @ v3(.10, .95, -.20), G @ v3(.80, -.10, -.75), 30, 16)
    H, h = p.world('head')
    hand(p, 'r', h + H @ v3(-.045, -.165, -.085), H @ v3(.42, .10, .82), H @ v3(.15, .95, -.10), G @ v3(-.35, -.40, -1), np.array([[34, 60, 40]] * 4), 10)
    return p


# ---------------------------------------------------------------- hard work
def crank(t):
    """the wheel goes round twice in one turn of the clip, and his whole body with it"""
    q = TAU * 2 * t
    u = v3(0, np.cos(q), np.sin(q))
    p = stand(t, 13 - 5 * np.cos(q), .070, 0, 8, y=.030 * np.cos(q) - .010, low=.030 - .014 * np.sin(q))
    p.foot('l', -.120, yaw=8, x=.060), p.foot('r', .150, 0, 12, yaw=14, x=.060)
    c = v3(0, -.430, HUB)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-5 + 4 * np.cos(q)))
        hand(p, S, c + u * WHEEL + v3(.125 * s, .085, .0), (-.10 * s, -.85, -.30), (-.10 * s, -.10, -1), (.85 * s, .40, -.50), 62, 40)
    return p


def carry(t):
    """a crate from the left to the right: down, up, over, down; then he straightens his back, and brings the next one over to the left.
    DHShipCrew.cpp has the crate in his hands from .18 to .60 of either half, and knows where it stands between"""
    way = 1. if t < .5 else -1.
    t = 2. * t % 1.
    side_ = way * float(keys(t, (.0, 1.), (.30, 1.), (.52, -1.), (.98, -1.))) if t < .98 else -way
    down = bump(t, .02, .16, .22, .36) + bump(t, .44, .58, .64, .78)
    has = bump(t, .14, .18, .60, .64)
    a = 30 * side_ * (1. - .55 * (1 - sm(0., .14, t) + sm(.66, .80, t)))
    p = stand(t, 6 + 40 * down, .085, 0, 4 + 10 * down, y=.05 * down, low=.16 * down)
    p.foot('l', -.060, yaw=16, x=.085), p.foot('r', .060, yaw=16, x=.085)
    p.turn('spine_01', Z(a * .35)), p.turn('spine_02', Z(a * .35)), p.turn('spine_03', Z(a * .30))
    G, o = p.world('spine_03')
    f = G @ v3(0, -1, 0)
    f = unit(v3(f[0], f[1], 0))
    r = v3(f[1], -f[0], 0)                                    # his right
    sh = o + G @ (v3(0, 0, 1.36) - J['spine_03'])
    z = 1.00 * (1 - down) + .50 * down
    lazy = max(0., 1 - has - down)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-6 * (1 - lazy)))
        hold = v3(sh[0], sh[1], 0) + f * (.34 + .02 * down) + r * (-.21 * s) + v3(0, 0, z)
        off = v3(.235 * s, -.050, .850)
        at = hold * (1 - lazy) + off * lazy
        hand(p, S, at, unit((f * .75 + v3(0, 0, -.55)) * (1 - lazy) + v3(.03 * s, -.2, -1) * lazy), unit((r * s) * (1 - lazy) + v3(-.95 * s, .1, 0) * lazy), (.80 * s, .55, -.35), 26, 12)
    return p


def drill(t):
    """attention, a salute that is held, down again, at ease"""
    ease = bump(t, .60, .66, .94, 1.0) if t > .5 else 0.
    sal = bump(t, .12, .19, .40, .47)
    p = stand(t, -3, .055 * ease - .015, 0, -1)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(4 + 4 * ease))
    G, o = p.world('spine_01')
    g = lambda x, y, z: o + G @ (v3(x, y, z) - J['spine_01'])
    H, h = p.world('head')
    for S in 'lr':
        s, m = side(S)
        low = v3(.205 * s, .012, .835)
        back = g(.048 * s, .205 + (.035 if s < 0 else 0), .985)
        at = low * (1 - ease) + back * ease + v3(.10 * s, .05, 0) * 4 * ease * (1 - ease)
        d = unit(v3(-.02 * s, .0, -1) * (1 - ease) + v3(-.86 * s, .05, -.40) * ease)
        q = unit(v3(-1 * s, .0, 0) * (1 - ease) + v3(-.10 * s, 1, -.05) * ease)
        pole = unit(v3(.55 * s, .90, -.10))
        if S == 'r' and sal > 0:
            up = h + H @ v3(-.120, -.075, .105)
            at = low * (1 - sal) + up * sal + v3(-.17, -.10, 0) * 4 * sal * (1 - sal)
            d = unit(d * (1 - sal) + v3(.62, -.18, .72) * sal)
            q = unit(q * (1 - sal) + v3(.35, -.45, -.62) * sal)
            pole = unit(pole * (1 - sal) + v3(-1, .10, -.35) * sal)
        hand(p, S, at, d, q, pole, 6 if S == 'r' and sal > .2 else 14, 10)
    return p


def spar(t):
    """on the balls of the feet; left, left, right, and back behind the fists"""
    j1, j2 = bump(t, .10, .135, .15, .20), bump(t, .24, .275, .29, .34)
    r = bump(t, .345, .39, .41, .48)
    hk = bump(t, .66, .71, .73, .80)
    bob = np.sin(TAU * 4 * t)
    p = Pose()
    sw = -14 * (j1 + j2) + 34 * r - 30 * hk
    p.off['pelvis'] = v3(.012 * np.sin(TAU * 2 * t), -.030 * (j1 + j2) - .055 * r, -.070 + .010 * bob - .02 * hk)
    p.turn('pelvis', X(7) @ Z(-24 + .55 * sw))
    p.turn('spine_01', X(5) @ Z(-3 + .2 * sw)), p.turn('spine_02', X(6) @ Z(-3 + .25 * sw)), p.turn('spine_03', X(5) @ Z(-3 + .25 * sw))
    p.turn('neck_01', X(-5) @ Z(12 - .5 * sw)), p.turn('head', X(1) @ Z(18 - .6 * sw))
    p.foot('l', -.240, .010 * max(bob, 0), 8, yaw=6, x=.030), p.foot('r', .230, 0, 26 + 10 * r, yaw=26 - 22 * r, x=.075)
    G, o = p.world('spine_03')
    for S in 'lr':
        s, m = side(S)
        go = (j1 + j2) if s > 0 else r
        p.turn('clavicle_' + S, X(-7 - 6 * go) @ Z(-7 * s * go))
        gd = v3(.075, -.375, 1.375) if s > 0 else v3(-.085, -.215, 1.360)
        gd = gd + v3(0, 0, .010 * np.sin(TAU * 4 * t + 1))
        out = v3(.010, -.640, 1.440) if s > 0 else v3(-.020, -.610, 1.430)
        at = gd * (1 - go) + out * go
        d = unit(v3(-.25 * s, -.45, .85) * (1 - go) + v3(0, -1, .04) * go)
        q = unit(v3(-.75 * s, .55, .10) * (1 - go) + v3(0, .05, -1) * go)
        pole = unit(v3(.45 * s, .15, -1) * (1 - go) + v3(.75 * s, .2, -.65) * go)
        if s > 0 and hk > 0:
            at = at * (1 - hk) + v3(-.075, -.440, 1.400) * hk + v3(.20, 0, 0) * 4 * hk * (1 - hk)
            d, q = unit(d * (1 - hk) + v3(-1, -.25, 0) * hk), unit(q * (1 - hk) + v3(0, .1, -1) * hk)
            pole = unit(pole * (1 - hk) + v3(1, .1, .05) * hk)
        hand(p, S, at, d, q, pole, 82, 52)
    return p


DUTY = dict(Duty_Guard_A=(guard_a, 13., 1), Duty_Guard_B=(guard_b, 12., 1), Duty_Work_A=(work_a, 9., 1), Duty_Work_B=(work_b, 9., 1), Duty_Steer=(steer, 8., 1), Duty_Tally=(tally, 12., 1),
            Duty_Write=(write, 14., 1), Duty_Eat=(eat, 11., 1), Duty_Order=(order, 8., 1), Duty_Talk_A=(talk_a, 7., 1), Duty_Talk_B=(talk_b, 8., 1), Duty_Crank=(crank, 3.4, 1),
            Duty_Carry=(carry, 16., 1), Duty_Drill=(drill, 9., 1), Duty_Spar=(spar, 4.2, 1))
A.CLIPS.update(DUTY)


def stage(clip):
    """what he works at, for pictures"""
    import bpy
    def box(c, s, turn=None):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        bpy.context.object.scale = s
        if turn:
            bpy.context.object.rotation_euler = turn
    box((0, 0, -.01), (1.7, 2.2, .02))
    if 'Work' in clip:
        box((0, -DESK - .24, .40), (2.0, .44, .80)), box((0, -DESK - .23, .925), (2.0, .47, .03), (-.34, 0, 0))
    elif clip in ('Duty_Write', 'Duty_Eat'):
        box((0, SEAT_BACK, .42), (.5, .5, .08)), box((0, SEAT_BACK + .26, .72), (.5, .05, .44)), box((0, -.15, TABLE - .03), (1.6, .8, .06))
    elif clip == 'Duty_Steer':
        import math
        bpy.ops.mesh.primitive_torus_add(location=(0, -.690, 1.33), rotation=(math.pi / 2, 0, 0), major_radius=.66, minor_radius=.035)
        for i in range(8):
            a = TAU * i / 8 + .2
            box((.44 * math.cos(a), -.690, 1.33 + .44 * math.sin(a)), (.86, .04, .04), (0, -a, 0))
    elif clip == 'Duty_Crank':
        box((0, -.43, HUB), (.10, .05, .05)), box((0, -.75, .55), (.5, .5, 1.1))
