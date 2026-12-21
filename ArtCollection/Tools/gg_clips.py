"""Gallowglass animation clips.

It stands on three supports: two hooved legs and the great fist. The fist carries the right side, so every move begins by
taking weight off a support before it lifts, and nothing snaps: the great arm is slow to start and slow to stop."""
import numpy as np
from mkanim import Clip
import rigkit as rk
from rigkit import step_cycle, bump, sstep, Steps
from gg_rig import F0, P0
CLIPS, END = {}, {}
REST = {'Lf': F0[1], 'Rf': F0[-1], 'gf': P0}
STAND = dict(gf_y=-.75, gf_x=.12, w_pitch=4., w_roll=-1.5, cl_b=-9., pz=-.06, n_pitch=-3., c_el=8.)


def clip(fn):
    CLIPS[fn.__name__.replace('_loop', '-loop')] = fn
    return fn


def stand(c, skip=()):
    """the standing pose every clip starts from and returns to"""
    for k, v in STAND.items():
        if k not in skip:
            c[k] = c[k] + v
    return c


def engine(c, load=1., seed=0):
    """what never stops while it runs: the stack cap chatters on the exhaust, more under load"""
    r = np.random.default_rng(seed)
    f = c.f / c.fps
    k = 1 if c.loop else 0
    c['cap'] = c['cap'] + load * (4. + 2.2 * np.sin(2 * np.pi * (3. if not k else round(3. * c.n / c.fps) / (c.n / c.fps)) * f + r.uniform(0, 6))
                                  + 1.2 * np.sin(2 * np.pi * (7. if not k else round(7. * c.n / c.fps) / (c.n / c.fps)) * f))


def hump(c, ch, f0, f1, amp, pre=6, post=7):
    """amp while f0..f1, eased in before and out after"""
    c.key(ch, (f0 - pre, 0), (f0 + 1, amp), (max(f1 - 1, f0 + 2), amp), (f1 + post, 0))


def arc(c, ch, f0, f1, amp):
    """amp at the middle of f0..f1 and nothing outside it: for what may only happen while a support is in the air"""
    t = np.clip((c.f - f0) / max(f1 - f0, 1e-9), 0, 1)
    for q in ([ch] if isinstance(ch, str) else ch):
        c[q] = c[q] + amp * np.sin(np.pi * t) ** .7 * ((c.f > f0) & (c.f < f1))


def head_steady(c, k=.8):
    """the head holds its line while the body works under it"""
    c['n_yaw'] = c['n_yaw'] - k * (c['w_yaw'] + c['pyaw'])
    c['n_pitch'] = c['n_pitch'] - .6 * k * (c['w_pitch'] - STAND['w_pitch'] + c['ppitch'])


def fist_air(c, air, sw, out=.25, open_=16.):
    """what the fist does whenever it is off the ground: swings wide of the leg, claws hang open"""
    c['gf_x'] = c['gf_x'] - out * air
    for k in ('cl_in', 'cl_out'):
        c[k] = c[k] + open_ * air
    c['th_a'] = c['th_a'] + 1.3 * open_ * air
    c['gf_pitch'] = c['gf_pitch'] + 12 * bump(sw, 0, .55) - 7 * bump(sw, .5, 1.)


def foot_air(c, k, st, sw, hl=26., toe=18.):
    c[k + '_hl'] = c[k + '_hl'] + np.where(st >= 0, hl * sstep(st, .58, 1.), hl * (1 - sstep(sw, 0, .6)))
    c[k + '_toe'] = c[k + '_toe'] + toe * bump(sw, 0, .75)
    c[k + '_pitch'] = c[k + '_pitch'] + 9 * bump(sw, 0, .5) - 5 * bump(sw, .55, 1.)
    c[k[0] + 'k_out'] = c[k[0] + 'k_out'] + .12 * bump(sw, 0, 1)


@clip
def idle_loop():
    c = stand(Clip('idle-loop', 180, True))
    engine(c)
    c.sin('pz', .018, 2)
    c.sin('px', .035, 1, .1)
    c.sin('w_roll', .8, 1, .15)
    c.sin('w_pitch', .5, 2, .3)
    c.key('n_yaw', (0, 0), (24, 22), (60, 22), (84, -14), (130, -14), (156, 0))
    c.key('h_pitch', (0, 0), (24, -3), (60, -3), (84, 4), (130, 4), (156, 0))
    c.key('a_pan', (0, 0), (30, 14), (64, 14), (92, -10), (136, -10), (162, 0))
    c.key('a_tilt', (0, 0), (30, 3), (92, -2), (162, 0))
    c.key('c_el', (0, 0), (50, 10), (100, 0))
    c.key('c_open', (0, 0), (60, 0), (70, 14), (80, 2), (88, 12), (100, 0))
    c.key('th_a', (0, 0), (100, 0), (112, 16), (122, 0), (130, 9), (140, 0))
    c.key('cl_b', (0, 0), (90, 3), (180, 0))
    return c


@clip
def walk_loop():
    """three beats: fist, right hoof, left hoof. The fist reaches and plants, the body is hauled over it, and it rocks
    hard onto the arm to free the left leg"""
    n, v = 84, 1.0
    c = stand(Clip('walk-loop', n, True, speed=v))
    engine(c, 1.4)
    L = v * n / 30
    c['gf_y'] = c['gf_y'] + .25
    for k, ph, duty, lift, late in (('gf', 0., .66, .50, 1.25), ('Rf', .32, .72, .36, 1.), ('Lf', .64, .72, .36, 1.)):
        y, air, st, sw = step_cycle(c, ph, duty, late)
        c[k + '_y'] = c[k + '_y'] + L * y
        c[k + '_z'] = c[k + '_z'] + lift * air
        if k == 'gf':
            c['cl_b'] = c['cl_b'] + np.where(st >= 0, -4 + 32 * st, 28 - 32 * sstep(sw, 0, 1))        # the hand rocks over its pads
            fist_air(c, air, sw)
        else:
            foot_air(c, k, st, sw)
    u = lambda x: x * n
    c.key('px', (0, .10), (u(.18), -.12), (u(.36), -.38), (u(.50), -.50), (u(.64), -.30), (u(.82), .18), (n, .10))
    c.key('proll', (0, 1.), (u(.18), -1.), (u(.36), -3.), (u(.50), -4.), (u(.64), -2.), (u(.82), 2.5), (n, 1.))
    c.key('w_roll', (0, 0), (u(.2), -2.), (u(.55), -2.), (u(.83), 4.), (n, 0))
    c.key('pz', (0, -.07), (u(.25), 0), (u(.5), -.03), (u(.8), .03), (n, -.07))
    for ph, amp in ((0., .050), (.32, .030), (.64, .045)):
        c.settle('pz', u(ph) + 1, -amp, 1.5, 4.2)
    c.key('py', (0, -.08), (u(.33), .04), (u(.66), .03), (u(.86), -.06), (n, -.08))
    c.key('w_pitch', (0, 3.5), (u(.25), 0), (u(.5), -2.), (u(.66), -1.), (u(.86), 3.5), (n, 3.5))
    c.key('w_yaw', (0, 7), (u(.33), 1), (u(.66), -6), (u(.80), -2), (n, 7))
    c.key('pyaw', (0, -1), (u(.32), 3), (u(.64), -3), (n, -1))
    head_steady(c)
    c.sin('a_sh', 1.2, 3, .1)
    c.sin('c_sw', 2.5, 1, .2)
    c.sin('c_el', 3., 2, .05)
    c.settle('tasR', u(.32) + 1, 5, 2.2, 5.)
    c.settle('tasL', u(.64) + 1, 5, 2.2, 5.)
    return c


@clip
def run_loop():
    """a crutch gallop: the fist is thrown ahead and planted, the whole machine vaults over the arm with both legs swinging
    through, lands on its hooves, and throws the arm again"""
    n, v = 40, 3.3
    c = stand(Clip('run-loop', n, True, speed=v))
    engine(c, 2.2)
    L = v * n / 30
    c['gf_y'] = c['gf_y'] + .50
    for k in ('Lf', 'Rf'):
        c[k + '_y'] = c[k + '_y'] + .25
    for k, ph, duty, lift, late in (('gf', 0., .46, .95, 1.15), ('Rf', .50, .44, .62, 1.), ('Lf', .56, .44, .62, 1.)):
        y, air, st, sw = step_cycle(c, ph, duty, late)
        c[k + '_y'] = c[k + '_y'] + L * y
        c[k + '_z'] = c[k + '_z'] + lift * air
        if k == 'gf':
            c['cl_b'] = c['cl_b'] + np.where(st >= 0, -8 + 38 * st, 30 - 38 * sstep(sw, 0, 1))
            fist_air(c, air, sw, .35, 24.)
        else:
            foot_air(c, k, st, sw, 32., 24.)
            c[k + '_pitch'] = c[k + '_pitch'] + 14 * bump(sw, .1, .7)
    u = lambda x: x * n
    c.key('pz', (0, -.15), (u(.23), .22), (u(.46), .06), (u(.56), -.20), (u(.72), -.36), (u(.92), -.14), (n, -.15))
    c.key('ppitch', (0, 3), (u(.23), 8), (u(.46), 4), (u(.60), -2), (u(.76), 0), (n, 3))
    c.key('w_pitch', (0, 7), (u(.23), 2), (u(.46), -3), (u(.70), 2), (u(.90), 8), (n, 7))
    c.key('w_yaw', (0, 9), (u(.46), -8), (u(.75), 0), (n, 9))
    c.key('px', (0, -.10), (u(.23), -.28), (u(.46), -.12), (u(.72), .12), (n, -.10))
    c.key('proll', (0, -1), (u(.23), -3.5), (u(.46), -1), (u(.72), 1.5), (n, -1))
    c.key('w_roll', (0, -2), (u(.3), -3), (u(.6), 4), (u(.85), 3), (n, -2))
    c.key('py', (0, -.10), (u(.3), .05), (u(.6), .10), (u(.85), -.05), (n, -.10))
    head_steady(c)
    c.key('a_sh', (0, 3), (u(.3), -4), (u(.62), 5), (u(.8), -2), (n, 3))
    c.key('c_sw', (0, 6), (u(.5), -6), (n, 6))
    c.key('c_el', (0, 0), (u(.3), 14), (u(.7), 4), (n, 0))
    c.settle('tasR', u(.50) + 1, 9, 2.4, 5.)
    c.settle('tasL', u(.56) + 1, 9, 2.4, 5.)
    c.key(('tasL', 'tasR'), (0, 0), (u(.25), 8), (u(.5), 0), (n, 0))
    return c


def turn(sign):
    """quarter turn on the spot: the arm is planted ahead of the turn and the body is levered round it, the hooves shuffling
    after in turn; three swings of the arm"""
    n = 116
    c = stand(Clip('turn_left_90' if sign > 0 else 'turn_right_90', n))
    engine(c, 1.3)
    c.key('root_yaw', (0, 0), (8, 0), (20, 8 * sign), (92, 82 * sign), (104, 90 * sign), (n, 90 * sign))
    st = Steps(c, REST)
    st.start('gf', dx=STAND['gf_x'], dy=STAND['gf_y'])
    a, b = ('Lf', 'Rf') if sign > 0 else ('Rf', 'Lf')
    plan = {'gf': [(6, 22), (40, 56), (74, 90)], a: [(22, 31), (56, 65), (90, 99)], b: [(31, 40), (65, 74), (99, 108)]}
    for k, P in plan.items():
        off = dict(dx=STAND['gf_x'], dy=STAND['gf_y']) if k == 'gf' else {}
        for i, (f0, f1) in enumerate(P):
            ref = n if i == len(P) - 1 else (f1 + P[i + 1][0]) / 2
            st.step(k, f0, f1, lift=.42 if k == 'gf' else .30, ref=ref, early=.3, **off)
            if k == 'gf':
                hump(c, 'px', f0, f1, .16)
                hump(c, 'w_roll', f0, f1, 3.5)
                arc(c, ('cl_in', 'cl_out'), f0, f1, 14)
                arc(c, 'th_a', f0, f1, 18)
                arc(c, 'gf_pitch', f0, f1, 6)
                c.settle('pz', f1 + 1, -.045, 1.5, 4.5)
            else:
                heavy = k == 'Lf'                      # the left leg can only lift once the weight is on the arm
                hump(c, 'px', f0, f1, -.40 if heavy else .04, 9, 8)
                hump(c, 'proll', f0, f1, -3.5 if heavy else 1., 9, 8)
                hump(c, k + '_hl', f0, f1, 12, 4, 3)
                arc(c, k + '_toe', f0, f1, 14)
                c.settle('pz', f1 + 1, -.03, 1.6, 4.5)
                c.settle('tas' + k[0], f1 + 1, 5, 2.2, 5.)
    st.write()
    c.key('n_yaw', (0, 0), (10, 16 * sign), (60, 12 * sign), (100, 0))
    c.key('w_yaw', (0, 0), (14, 5 * sign), (80, 4 * sign), (106, 0))
    c.key('a_pan', (0, 0), (16, 10 * sign), (90, 6 * sign), (110, 0))
    c.key('w_pitch', (0, 0), (20, 1.5), (96, 1.5), (n, 0))
    return c


@clip
def turn_left_90():
    return turn(1)


@clip
def turn_right_90():
    return turn(-1)


# ---------------------------------------------------------------- poses, as changes from the stand
SIEGE = dict(gf_x=1.0, gf_y=-.2, pz=.15, pyaw=12, w_yaw=5, w_roll=3, cl_b=-18, pav=.621, Rf_y=.7, Rf_x=.2, Rf_yaw=-7, organ=15, n_yaw=-14, a_el=-10, a_sh=-4)
AIM = dict(g_sw=54.6, g_ab=.3, g_tw=2.8, g_el=1.5, g_wp=-40, g_wy=30)
AIMBODY = dict(w_pitch=-5, px=.30, py=.18, w_roll=3, pz=-.10)
DOWN = dict(pz=-.90, py=.40, Lf_hl=16, Rf_hl=16, Lk_out=.4, Rk_out=.4, w_pitch=-14, ppitch=-7, gf_y=1.5, gf_x=-.5, w_roll=7, cl_b=-10, n_pitch=12, a_sh=-8, tasL=14, tasR=14)
DEAD = dict(pz=-.70, px=.25, py=.15, Lf_hl=8, Rf_hl=14, Lk_out=.5, Rk_out=.3, w_pitch=10, proll=7, w_roll=7, pyaw=-6, cl_b=-12, pav=.95, n_pitch=28, n_yaw=-14, h_roll=8, a_sh=-16, a_tilt=-40, a_pan=18,
            c_sw=-22, c_el=-18, c_open=18, organ=24, tasL=10, tasR=6, th_a=20)


def add(c, P, k=1.):
    for q, v in P.items():
        c[q] = c[q] + k * v
    return c


def move(c, f0, f1, P, keys=None, k=1., a=2., b=2.):
    """eases these channels of a pose in (k=1) or out (k=-1) between two frames"""
    for q in (keys or P):
        c.ramp(q, f0, f1, k * P[q], a, b)


def carry(c, f0, f1, f2, f3, lift=1.2):
    """the fist leaves the ground at f0 and hangs from the shoulder by f1; it is let down from f2 and stands again at f3"""
    c.key('gf_z', (f0, 0), (f1, lift), (f2, lift), (f3, 0))
    c.key('g_fk', (f0 + 3, 0), (f1, 1), (f2, 1), (f3 - 6, 0))
    hump(c, 'px', f0 - 4, f3, .22, 8, 9)            # the weight goes onto the legs first
    hump(c, 'w_roll', f0 - 2, f3, 3., 8, 9)


def step(c, k, f0, f1, dx=0., dy=0., yaw=0., lift=.32):
    """one support picked up and set down somewhere else"""
    for q, v in ((k + '_x', dx), (k + '_y', dy), (k + '_yaw', yaw)):
        if v:
            c.ramp(q, f0, f1, v, 1.6, 1.6)
    arc(c, k + '_z', f0, f1, lift)
    if k == 'gf':
        arc(c, ('cl_in', 'cl_out'), f0, f1, 14)
        arc(c, 'th_a', f0, f1, 18)
        hump(c, 'px', f0, f1, .20, 7, 8)
        hump(c, 'w_roll', f0, f1, 3.5, 6, 8)
        c.settle('pz', f1 + 1, -.04, 1.5, 4.5)
    else:
        heavy = k == 'Lf'
        hump(c, 'px', f0, f1, -.36 if heavy else .06, 8, 8)
        hump(c, 'proll', f0, f1, -3. if heavy else .8, 8, 8)
        arc(c, k + '_toe', f0, f1, 14)
        hump(c, k + '_hl', f0, f1, 10, 3, 3)
        c.settle('pz', f1 + 1, -.03, 1.6, 4.5)
        c.settle('tas' + k[0], f1 + 1, 5, 2.2, 5.)


def siege(c):
    return add(stand(c), SIEGE)


@clip
def siege_deploy():
    """braces a hoof back, sets the fist down ahead of it, straightens the arm and lets the pavise run down its rails into the
    ground; then the organ comes down to its firing angle"""
    c = stand(Clip('siege_deploy', 120))
    engine(c, 1.3)
    S = SIEGE
    step(c, 'Rf', 6, 20, S['Rf_x'], S['Rf_y'], S['Rf_yaw'])
    step(c, 'gf', 26, 46, S['gf_x'], S['gf_y'], lift=.45)
    move(c, 44, 68, S, ('pyaw', 'w_yaw', 'w_roll', 'pz', 'n_yaw'))
    c.ramp('cl_b', 48, 66, S['cl_b'])
    c.ramp('pav', 64, 80, S['pav'], 2.2, 0)
    c.settle('pz', 80, -.03, 2.2, 6.)
    c.settle('w_pitch', 80, .8, 2.2, 6.)
    c.settle(('tasL', 'tasR'), 80, 4, 2.4, 5)
    c.ramp('organ', 78, 106, S['organ'], 2, 2.5)
    move(c, 84, 104, S, ('a_el', 'a_sh'))
    c.settle('organ', 106, .8, 2., 6.)
    return c


@clip
def siege_loop():
    c = siege(Clip('siege-loop', 120, True))
    engine(c)
    c.key('n_yaw', (0, 0), (20, 14), (50, 14), (70, -10), (100, -10), (120, 0))
    c.key('h_pitch', (0, 0), (20, -3), (70, 3), (120, 0))
    c.key('a_pan', (0, 0), (24, 12), (54, 12), (76, -8), (104, -8), (120, 0))
    c.sin('organ', .8, 1, .2)
    c.key('c_el', (0, 0), (40, 8), (80, 0))
    c.key('c_open', (0, 0), (44, 0), (52, 12), (62, 0))
    c.key('th_a', (0, 0), (70, 0), (80, 14), (92, 0))
    return c


@clip
def organ_fire():
    """six mortars, one after another, from behind the planted shield"""
    c = siege(Clip('organ_fire', 96))
    engine(c, 1.5)
    c.key('h_pitch', (0, 0), (7, 8), (58, 8), (80, 0))
    c.key('n_yaw', (0, 0), (8, 6), (60, 6), (84, 0))
    for i in range(6):
        f = 10 + i * 8
        c.jolt('organ', f, -2.6, 1.2, 5.)
        c.jolt('w_pitch', f, -.9, 1.5, 6.)
        c.jolt('cap', f, 16, 1., 4.)
        c.jolt('w_roll', f, .5 * (-1) ** i, 1.5, 6.)
        c.jolt(('tasL', 'tasR'), f, 2.5, 1.5, 5.)
        c.jolt('a_sh', f, -1.2, 1.5, 5.)
    c.settle('organ', 58, 1.2, 1.8, 4.)
    return c


@clip
def siege_stow():
    c = siege(Clip('siege_stow', 110))
    engine(c, 1.3)
    S = SIEGE
    c.ramp('organ', 0, 26, -S['organ'])
    move(c, 4, 24, S, ('a_el', 'a_sh'), -1)
    c.ramp('pav', 8, 34, -S['pav'])
    c.ramp('cl_b', 30, 46, -S['cl_b'])
    move(c, 34, 58, S, ('pyaw', 'w_yaw', 'w_roll', 'pz', 'n_yaw'), -1)
    step(c, 'gf', 54, 74, -S['gf_x'], -S['gf_y'], lift=.45)
    step(c, 'Rf', 80, 94, -S['Rf_x'], -S['Rf_y'], -S['Rf_yaw'])
    return c


@clip
def bombard_fire():
    """takes the weight on its legs, raises the great arm until the forearm lies level, folds the fist out of the line of
    fire, and shoots; the whole machine is shoved round by the recoil"""
    c = stand(Clip('bombard_fire', 140))
    engine(c, 1.5)
    move(c, 0, 16, AIMBODY)
    carry(c, 8, 28, 100, 126, 1.3)
    move(c, 10, 48, AIM, ('g_sw', 'g_ab', 'g_tw', 'g_el'), 1, 2.2, 2.6)
    move(c, 30, 50, AIM, ('g_wp', 'g_wy'))
    c.settle('g_sw', 48, 1.6, 1.4, 4.)
    c.key('n_yaw', (0, 0), (20, -10), (100, -10), (128, 0))
    c.key('a_sh', (0, 0), (20, 6), (100, 6), (128, 0))
    F = 62
    c.jolt('bom', F, .55, 1., 10.)
    c.jolt('g_sw', F, -6., 2., 11.)
    c.jolt('g_el', F, 5., 2., 9.)
    c.jolt('w_pitch', F, -5., 2.5, 13.)
    c.jolt('w_yaw', F, -7., 2.5, 13.)
    c.jolt('ppitch', F, -2.2, 2.5, 12.)
    c.jolt('py', F, .10, 2.5, 12.)
    c.settle('pz', F, -.05, 1.5, 3.5)
    c.jolt('cap', F, 45, 1., 6.)
    c.settle(('tasL', 'tasR'), F, 7, 2.2, 4.5)
    c.jolt('n_pitch', F, -5, 2, 8)
    c.jolt('a_sh', F, -5, 2, 9)
    c.jolt('c_sw', F, 6, 2, 9)
    c.jolt(('Lf_hl', 'Rf_hl'), F, 3., 2, 10)
    move(c, 94, 120, AIM, ('g_sw', 'g_ab', 'g_tw', 'g_el'), -1, 2.2, 2.2)
    move(c, 90, 108, AIM, ('g_wp', 'g_wy'), -1)
    move(c, 118, 138, AIMBODY, None, -1)
    c.settle('pz', 127, -.045, 1.5, 4.5)
    return c


@clip
def autogun_burst():
    """the gun is pushed out on its balance arm and fires six rounds"""
    c = stand(Clip('autogun_burst', 84))
    engine(c, 1.2)
    c.key('a_el', (0, 0), (16, -24), (56, -24), (78, 0))
    c.key('a_sh', (0, 0), (16, -7), (56, -7), (78, 0))
    c.key('a_yaw', (0, 0), (14, 6), (58, 6), (78, 0))
    c.key('n_yaw', (0, 0), (12, 9), (58, 9), (80, 0))
    c.key('w_yaw', (0, 0), (16, 2.5), (58, 2.5), (80, 0))
    c.key('c_el', (0, 0), (16, 12), (58, 12), (80, 0))
    for i in range(6):
        f = 24 + i * 4
        c.jolt('a_rec', f, .11, .7, 1.6)
        c.jolt('a_el', f, 1.6, 1., 2.5)
        c.jolt('a_tilt', f, .8, 1., 2.5)
        c.jolt('a_yaw', f, -.7, 1., 2.5)
        c.jolt('w_yaw', f, .35, 1.2, 3.)
    c.settle('a_sh', 48, 1.5, 2.2, 5.)
    return c


@clip
def melee_slam():
    """the great arm goes up, claws spread, and comes down like a hammer; the pile ram fires as it lands"""
    c = stand(Clip('melee_slam', 108))
    engine(c, 1.8)
    carry(c, 6, 26, 74, 100, 1.2)
    c.key('py', (0, 0), (14, .2), (44, .2), (52, -.2), (70, -.1), (96, 0))
    c.key('g_sw', (8, 0), (42, 80), (46, 82), (52, 52), (60, 52), (72, 40), (96, 0))
    c.key('g_el', (8, 0), (40, 18), (46, 18), (52, -6), (62, -6), (96, 0))
    c.key('g_ab', (8, 0), (40, 6), (52, 2), (96, 0))
    c.key('w_pitch', (0, 0), (40, -9), (46, -10), (52, 9), (64, 6), (98, 0))
    c.key('w_yaw', (0, 0), (40, -6), (46, -6), (52, 6), (70, 3), (98, 0))
    c.key('pz', (0, 0), (40, .05), (46, .05), (52, -.2), (70, -.1), (98, 0))
    c.key(('cl_in', 'cl_out'), (22, 0), (40, 42), (48, 42), (52, 0), (108, 0))
    c.key('th_a', (22, 0), (40, 48), (48, 48), (52, 0), (108, 0))
    c.key('th_b', (22, 0), (40, 22), (48, 22), (52, 0), (108, 0))
    c.key('ram', (0, 0), (51, 0), (53, .75), (68, .75), (84, 0), (108, 0))
    c.settle('w_pitch', 52, 2.5, 2.2, 5.)
    c.settle('pz', 52, -.05, 2., 5.)
    c.jolt('g_sw', 53, 5., 1.5, 5.)
    c.jolt('cap', 52, 40, 1., 6.)
    c.settle(('tasL', 'tasR'), 52, 8, 2.2, 4.5)
    c.key('n_pitch', (0, 0), (40, -8), (52, 8), (90, 0))
    c.key('a_sh', (0, 0), (40, 8), (52, -6), (90, 0))
    c.key(('Lf_hl', 'Rf_hl'), (0, 0), (46, 0), (52, 9), (70, 4), (96, 0))
    c.settle('pz', 101, -.045, 1.5, 4.5)
    return c


@clip
def hit_front():
    c = stand(Clip('hit_front', 44))
    engine(c, 1.2)
    c.jolt('w_pitch', 1, -7., 2., 8.)
    c.jolt('ppitch', 1, -2., 2., 8.)
    c.jolt('py', 1, .09, 2., 9.)
    c.jolt('w_yaw', 1, 3., 2., 8.)
    c.jolt('n_pitch', 2, -9., 2., 6.)
    c.jolt('h_roll', 2, 5., 2., 6.)
    c.jolt('pav', 1, .07, 1., 4.)
    c.jolt('a_sh', 2, -6., 2., 6.)
    c.jolt('c_sw', 2, 8., 2., 7.)
    c.jolt('cl_b', 1, -5., 2., 8.)
    c.jolt('cap', 1, 30, 1., 5.)
    c.settle(('tasL', 'tasR'), 2, 7, 2.4, 5.)
    c.settle('pz', 2, -.03, 1.8, 5.)
    return c


@clip
def stagger_back():
    """thrown back off its arm: the fist comes up, both hooves give ground, the fist comes down behind where it stood,
    and then it works its way forward again"""
    c = stand(Clip('stagger_back', 116))
    engine(c, 1.5)
    c.key('w_pitch', (0, 0), (7, -15), (22, -10), (40, -2), (60, 3), (100, 0))
    c.key('ppitch', (0, 0), (8, -5), (30, -2), (56, 0))
    c.key('py', (0, 0), (10, .30), (30, .46), (56, .40), (70, .20), (96, 0))
    c.key('pz', (0, 0), (10, .04), (24, -.14), (40, -.05), (100, 0))
    c.key('n_pitch', (0, 0), (5, -12), (20, 4), (50, 0))
    c.key('h_roll', (0, 0), (5, 6), (24, -2), (50, 0))
    c.key('a_sh', (0, 0), (8, -9), (26, 4), (60, 0))
    c.key('c_sw', (0, 0), (8, 14), (30, -4), (60, 0))
    c.jolt('cap', 1, 40, 1., 6.)
    c.jolt('pav', 1, .09, 1., 5.)
    # the fist is torn off the ground and comes down behind
    c.key('gf_z', (0, 0), (3, 0), (14, .85), (24, .5), (34, 0), (116, 0))
    c.key('gf_y', (3, 0), (34, .75), (58, .75), (76, 0))
    arc(c, 'gf_z', 58, 76, .45)
    c.key(('cl_in', 'cl_out'), (3, 0), (14, 26), (33, 0), (58, 0), (67, 14), (76, 0), (116, 0))
    c.key('th_a', (3, 0), (14, 34), (33, 0), (116, 0))
    c.key('gf_pitch', (3, 0), (14, -12), (33, 0), (116, 0))
    c.settle('pz', 35, -.06, 1.5, 4.)
    c.settle('pz', 77, -.04, 1.5, 4.5)
    # hooves back, then forward
    for k, a, b, d in (('Lf', 9, 21, .55), ('Rf', 19, 31, .45)):
        c.ramp(k + '_y', a, b, d, 1.5, 1.5)
        arc(c, k + '_z', a, b, .28)
        arc(c, k + '_toe', a, b, 14)
        c.settle('tas' + k[0], b + 1, 6, 2.2, 5.)
    for k, a, b, d in (('Lf', 78, 90, -.55), ('Rf', 92, 104, -.45)):
        c.ramp(k + '_y', a, b, d, 1.5, 1.5)
        arc(c, k + '_z', a, b, .28)
        arc(c, k + '_toe', a, b, 14)
        hump(c, 'px', a, b, -.34 if k == 'Lf' else .05, 8, 8)
        hump(c, 'proll', a, b, -3. if k == 'Lf' else .8, 8, 8)
        c.settle('pz', b + 1, -.03, 1.6, 4.5)
    return c


@clip
def fall():
    """knocked off its arm and down onto its haunches"""
    c = stand(Clip('fall', 96))
    engine(c, 1.5)
    D = DOWN
    c.key('w_pitch', (0, 0), (8, -22), (22, -26), (33, -10), (40, -17), (56, D['w_pitch']))
    c.key('ppitch', (0, 0), (10, -4), (30, -10), (44, D['ppitch']))
    c.key('py', (0, 0), (12, .22), (30, D['py'] + .08), (48, D['py']))
    c.key('pz', (0, 0), (8, .06), (16, -.20), (30, D['pz'] - .07), (40, D['pz'] + .07), (54, D['pz']))
    c.key('w_roll', (0, 0), (10, 5), (30, 9), (50, D['w_roll']))
    move(c, 12, 30, D, ('Lf_hl', 'Rf_hl', 'Lk_out', 'Rk_out'))
    c.key(('tasL', 'tasR'), (0, 0), (10, 22), (30, 8), (36, 24), (60, D['tasL']))
    c.key('n_pitch', (0, 0), (6, -14), (24, -4), (34, 18), (56, D['n_pitch']))
    c.key('a_sh', (0, 0), (10, -12), (28, 6), (36, -14), (60, D['a_sh']))
    c.key('c_sw', (0, 0), (10, 16), (30, -8), (60, 0))
    c.key('h_roll', (0, 0), (6, 7), (30, -3), (56, 0))
    c.jolt('cap', 1, 45, 1., 6.)
    c.jolt('cap', 31, 50, 1., 7.)
    c.jolt('pav', 31, .12, 1., 6.)
    # the fist flies up and comes down beside it
    c.key('gf_z', (0, 0), (3, 0), (16, 1.5), (26, 1.0), (37, 0), (96, 0))
    c.key('gf_y', (3, 0), (37, D['gf_y']), (96, D['gf_y']))
    c.key('gf_x', (3, 0), (16, -.2), (37, D['gf_x']), (96, D['gf_x']))
    c.key(('cl_in', 'cl_out'), (3, 0), (16, 30), (36, 0), (96, 0))
    c.key('th_a', (3, 0), (16, 40), (36, 0), (96, 0))
    c.key('gf_pitch', (3, 0), (16, -16), (36, 0), (96, 0))
    c.key('cl_b', (30, 0), (52, D['cl_b']))
    c.settle('pz', 38, -.03, 1.6, 4.)
    return c


@clip
def rise():
    """rocks forward off its haunches, walks the fist out in front and pushes itself up"""
    c = add(stand(Clip('rise', 150)), DOWN)
    engine(c, 2.)
    D = DOWN
    c.key('n_pitch', (0, 0), (14, -16), (40, -8), (100, -D['n_pitch']))
    c.key('w_pitch', (0, 0), (20, 4), (46, 20), (84, 16), (126, -D['w_pitch']))
    c.key('ppitch', (0, 0), (40, 5), (90, 9), (128, -D['ppitch']))
    c.key('py', (0, 0), (44, -.20), (84, -.34), (120, -D['py']))
    c.key('w_roll', (0, 0), (30, -4), (60, -6), (110, -D['w_roll']))
    step(c, 'gf', 30, 52, -D['gf_x'], -D['gf_y'], lift=.5)
    c.ramp('cl_b', 26, 50, -D['cl_b'])
    c.key('pz', (0, 0), (52, .05), (72, .30), (110, .92), (128, -D['pz'] + .03), (142, -D['pz']))
    move(c, 62, 116, D, ('Lf_hl', 'Rf_hl', 'Lk_out', 'Rk_out'), -1)
    move(c, 60, 120, D, ('tasL', 'tasR', 'a_sh'), -1)
    c.sin('px', .03, 3)
    c.settle('pz', 128, -.03, 1.5, 4.)
    c.key('cap', (0, 0), (50, 8), (110, 10), (140, 0))
    return c


@clip
def death():
    """it does not fall. The legs give out under it and it is left hanging on its locked arm; the shield runs down its rails
    for the last time, the head sinks, the gun swings down on its mount, and the stack coughs once"""
    c = stand(Clip('death', 172))
    c['cap'] = c['cap'] + (4. + 2.2 * np.sin(2 * np.pi * 3. * c.f / 30) + 1.2 * np.sin(2 * np.pi * 7. * c.f / 30)) * (1 - sstep(c.f, 20, 92))
    D = DEAD
    c.jolt('w_pitch', 1, -9., 2., 9.)
    c.jolt('n_pitch', 2, -12., 2., 7.)
    c.jolt('cap', 1, 50, 1., 6.)
    c.jolt('pav', 1, .08, 1., 5.)
    c.key('pz', (0, 0), (10, -.04), (22, -.30), (30, -.24), (46, -.52), (54, -.47), (80, D['pz'] - .04), (90, D['pz'] + .03), (104, D['pz']))
    c.key('px', (0, 0), (24, .06), (50, .18), (82, D['px']))
    c.key('py', (0, 0), (30, .06), (82, D['py']))
    c.key('proll', (0, 0), (22, 3), (30, 2), (46, 6), (82, D['proll'] + 1.5), (100, D['proll']))
    c.key('w_roll', (0, 0), (30, 2), (60, 5), (84, D['w_roll'] + 2), (108, D['w_roll']))
    c.key('pyaw', (0, 0), (46, -2), (84, D['pyaw']))
    c.key('w_pitch', (0, 0), (24, 3), (50, 5), (84, D['w_pitch'] + 4), (96, D['w_pitch'] - 1), (112, D['w_pitch']))
    move(c, 18, 84, D, ('Lf_hl', 'Rf_hl', 'Lk_out', 'Rk_out'))
    c.key('cl_b', (0, 0), (60, -4), (90, D['cl_b']))
    c.ramp('pav', 92, 106, D['pav'], 2.4, 0)
    c.settle('w_pitch', 106, 1.2, 2.2, 5.)
    c.settle('pz', 106, -.02, 2.2, 6.)
    c.settle('pz', 84, -.02, 1.6, 4.)
    c.key('n_pitch', (0, 0), (40, 4), (70, 12), (100, D['n_pitch'] + 6), (116, D['n_pitch']))
    c.key('n_yaw', (0, 0), (50, -4), (104, D['n_yaw']))
    c.key('h_roll', (0, 0), (60, 2), (106, D['h_roll']))
    c.key('a_sh', (0, 0), (34, -4), (70, D['a_sh'] - 4), (84, D['a_sh'] + 2), (100, D['a_sh']))
    c.key('a_tilt', (0, 0), (40, 0), (62, D['a_tilt'] - 12), (74, D['a_tilt'] + 8), (86, D['a_tilt'] - 4), (100, D['a_tilt']))
    c.key('a_pan', (0, 0), (40, 0), (80, D['a_pan']))
    c.key('c_sw', (0, 0), (30, 0), (58, D['c_sw'] - 6), (72, D['c_sw'] + 4), (90, D['c_sw']))
    c.key('c_el', (0, 0), (30, 0), (62, D['c_el']))
    c.key('c_open', (0, 0), (40, 0), (70, D['c_open']))
    c.key('organ', (0, 0), (84, 0), (100, D['organ'] + 4), (110, D['organ'] - 2), (122, D['organ']))
    c.key('tasL', (0, 0), (24, 12), (46, 4), (84, 18), (110, D['tasL']))
    c.key('tasR', (0, 0), (24, 8), (46, 3), (84, 12), (110, D['tasR']))
    c.key('th_a', (0, 0), (70, 0), (110, D['th_a']))
    c.key('cap', (0, 0), (108, 0), (112, 80), (122, 60), (136, 6), (140, 12), (146, 0), (172, 0))
    return c


@clip
def land():
    """dropped from a carrier: hooves first, then the fist, and a long way down on the legs before it comes up again"""
    c = stand(Clip('land', 96, air=True))
    engine(c, 1.6)
    T = 10
    c['root_z'] = 3.2 * np.clip(1 - (c.f / T) ** 2, 0, 1)
    c.key('pz', (0, .30), (T, .22), (T + 9, -.86), (T + 22, -.25), (T + 34, -.42), (T + 52, 0), (96, 0))
    c.key('w_pitch', (0, 5), (T, 2), (T + 9, 15), (T + 24, 3), (T + 40, 5), (T + 60, 0), (96, 0))
    c.key('ppitch', (0, 0), (T, 0), (T + 9, 6), (T + 30, 0), (96, 0))
    c.key(('Lf_pitch', 'Rf_pitch'), (0, 14), (T - 1, 6), (T, 0), (96, 0))
    c.key(('Lf_toe', 'Rf_toe'), (0, 16), (T - 1, 8), (T, 0), (96, 0))
    c.key(('Lk_out', 'Rk_out'), (0, 0), (T, 0), (T + 9, .45), (T + 40, 0), (96, 0))
    c.key(('Lf_hl', 'Rf_hl'), (0, 0), (T, 0), (T + 9, 14), (T + 30, 3), (T + 50, 0), (96, 0))
    # the fist hangs a little above its place and comes down a moment after the hooves
    c.key('gf_z', (0, .65), (T, .55), (T + 3, 0), (96, 0))
    c.key(('cl_in', 'cl_out'), (0, 24), (T, 20), (T + 3, 0), (96, 0))
    c.key('th_a', (0, 30), (T, 26), (T + 3, 0), (96, 0))
    c.key('cl_b', (0, 0), (T + 3, 0), (T + 10, 16), (T + 26, 2), (T + 50, 0), (96, 0))
    c.key(('tasL', 'tasR'), (0, 26), (T, 30), (T + 6, 4), (T + 14, 16), (T + 30, 0), (96, 0))
    c.key('n_pitch', (0, 6), (T, 4), (T + 8, 20), (T + 26, -4), (T + 50, 0), (96, 0))
    c.key('a_sh', (0, 8), (T, 8), (T + 8, -12), (T + 22, 5), (T + 40, 0), (96, 0))
    c.key('c_sw', (0, 10), (T, 10), (T + 8, -12), (T + 26, 4), (T + 44, 0), (96, 0))
    c.key('c_el', (0, 14), (T, 14), (T + 10, -6), (T + 40, 0), (96, 0))
    c.jolt('cap', T, 60, 1., 7.)
    c.jolt('pav', T + 3, .14, 1., 6.)
    c.jolt('organ', T + 2, 4., 1.5, 7.)
    return c


# frames worth looking at when a clip is pictured, and how deep the planted shield may stand in the ground
FRAMES = {'siege_deploy': [0, 14, 36, 60, 80, 120], 'organ_fire': [0, 11, 28, 52], 'siege_stow': [0, 30, 50, 64, 88, 110], 'bombard_fire': [0, 20, 40, 60, 64, 110], 'autogun_burst': [0, 16, 25, 60],
          'melee_slam': [0, 26, 44, 50, 53, 80], 'hit_front': [0, 3, 8, 20], 'stagger_back': [0, 8, 16, 34, 66, 96], 'fall': [0, 8, 18, 30, 40, 96], 'rise': [0, 30, 52, 80, 110, 150],
          'death': [0, 24, 50, 84, 106, 172], 'land': [0, 8, 12, 19, 32, 96]}
DIG = {'siege_deploy': .07, 'siege-loop': .07, 'organ_fire': .08, 'siege_stow': .07}
