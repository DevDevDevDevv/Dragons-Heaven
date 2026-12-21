"""Tollkeeper: the motion set. Each function returns a Clip with channels in machine axes (degrees, metres).

The machine is heavy, old and patient: it moves by shifting weight first, lets hydraulics take the load with a short
ring, keeps its head steady while the body works underneath, and lets tail, lantern and loose plates answer late.
"""
import os, json
import numpy as np
from mkanim import *
from tk_motion import *
from tk_pose import HEAD

ARMS = dict(La_ab=9., Ra_ab=10., La_el=6., Ra_el=8., La_sw=2., Ra_sw=1., La_gr=.22, Ra_gr=.18, La_wr=4., Ra_wr=3.)
STAND = dict(pz=-.06, ppitch=1.2, w_pitch=1.5, n_pitch=1., h_pitch=-1.)


def stand(c, k=1.):
    """offsets shared by every standing clip, so they blend into each other"""
    for q, v in {**ARMS, **STAND}.items():
        c[q] = c[q] + v * k


def idle():
    c = Clip('idle-loop', 180, loop=True)
    stand(c)
    # weight rolls slowly over to the left leg and back
    c.key('px', (0, -.03), (34, -.04), (78, .13), (128, .12), (166, -.03))
    c.key('proll', (0, -.2), (40, -.4), (82, 1.6), (128, 1.5), (168, -.3))
    c.key('w_roll', (0, .2), (46, .3), (88, -1.9), (132, -1.7), (172, .2))
    c.key('pyaw', (0, 0), (40, -.5), (84, 2.4), (130, 2.1), (168, 0))
    c.key('w_yaw', (0, 0), (44, 1.4), (90, -2.6), (134, -2.2), (170, 0))
    # compressors: the trunk fills and sinks twice in the loop
    c.sin('pz', .018, 2, .05)
    c.sin('w_pitch', .8, 2, .20)
    c.sin(['paulL'], .6, 2, .30, .6)
    c.key('pz', (70, 0), (80, -.030), (88, -.012), (96, -.018), (150, 0))
    # the head surveys: slow sweep, stop, tiny correction
    c.key('n_yaw', (0, 2), (30, 3), (52, -9), (96, -10), (120, 8), (160, 7))
    c.key('h_yaw', (0, 1), (26, 2), (44, -12), (60, -9), (94, -10), (112, 13), (126, 9), (158, 8))
    c.key('h_pitch', (0, 0), (30, 0), (50, 3), (96, 2), (118, -4), (160, -3))
    c.key('h_roll', (0, 0), (40, 0), (56, 2.5), (100, 2), (122, -2), (164, 0))
    c.key('n_ext', (0, 0), (50, 2.5), (100, 1.5), (128, -2), (170, 0))
    c.key('jaw', (0, 0), (126, 0), (131, 5), (137, 2), (143, 4.5), (152, 0), (170, 0))
    scan(c, seed=5)
    # left hand works its fingers once, the gun arm only answers the sway
    c.key('La_gr', (0, 0), (20, 0), (30, .34), (40, .30), (54, -.10), (70, 0))
    c.key('La_tw', (0, 0), (20, 0), (34, 14), (44, 12), (62, 0))
    c.key('La_el', (0, 0), (22, 0), (36, 5), (46, 4), (66, 0))
    c.sin(['La_sw', 'Ra_sw'], 1.1, 2, .30)
    c.sin('Ra_el', 1.1, 2, .42)
    c.sin('Ra_tw', 2., 1, .1)
    fidget(c, .6)
    c.sin('t_yaw', 7., 1, .62)
    c.sin(['t1', 't2'], 1.1, 2, .45)
    c.sin(['t3', 't4'], 1.5, 2, .60)
    return c


def walk():
    n = 70
    c = Clip('walk-loop', n, loop=True, speed=1.9)
    stand(c)
    w = 2 * pi * c.f / n
    gait(c, 'L', 0, .62, 1.9, lift=.50, strike=12, push=31, inward=.16, toe_in=-3, bias=-.10)
    gait(c, 'R', 35, .62, 1.9, lift=.46, strike=12, push=31, inward=.14, toe_in=-4, bias=-.10)
    # weight over the standing foot, drop at each landing, slow climb over the leg
    c['px'] = .24 * np.sin(w + .05) - .02
    for t0, a in ((1, 1.), (36, 1.12)):
        c.settle('pz', t0, -.085 * a, 1.5, 3.4)
        c.settle('ppitch', t0, 1.5 * a, 1.35, 3.2)
        c.settle('w_pitch', t0 + 2, 2.4 * a, 1.35, 3.0)
        c.settle('n_pitch', t0 + 3, -2.6 * a, 1.5, 3.0)
        c.settle('h_pitch', t0 + 4, 2.0 * a, 1.7, 3.2)
    c['pz'] = c['pz'] - .15 - .035 * np.cos(2 * w - .5)
    c['ppitch'] = c['ppitch'] + 3.2
    c['pyaw'] = -8.5 * np.cos(w - .10)
    c['proll'] = -2.6 * np.sin(w - .15)
    c['w_yaw'] = 12.5 * np.cos(w - .42)
    c['w_roll'] = 3.6 * np.sin(w - .35)
    c['w_pitch'] = c['w_pitch'] + 1.
    # head stays with the horizon; it lets the body pass and then catches up
    c['n_yaw'] = -3.2 * np.cos(w - .42)
    c['h_yaw'] = -1.6 * np.cos(w - .55)
    c['h_roll'] = -1.2 * np.sin(w - .3)
    c['n_ext'] = 5.2 * np.sin(2 * w - .9)
    c['n_pitch'] = c['n_pitch'] - 3.
    c['h_pitch'] = c['h_pitch'] - 1.5 + 1.4 * np.sin(2 * w + .5)
    # arms: heavy pendulums, the gun arm held closer
    c['La_sw'] = c['La_sw'] - 15 * np.cos(w - .30) + 1
    c['Ra_sw'] = c['Ra_sw'] + 10 * np.cos(w - .34) + 2
    c['La_el'] = c['La_el'] + 7 - 7 * np.cos(w - .95)
    c['Ra_el'] = c['Ra_el'] + 8 + 5 * np.cos(w - 1.0)
    c['La_ab'] = c['La_ab'] + 1.5 + 1.5 * np.cos(2 * w - .4)
    c['Ra_ab'] = c['Ra_ab'] + 1. + 1.2 * np.cos(2 * w - .6)
    c['La_wr'] = c['La_wr'] + 5 * np.cos(w - 2.0)
    c['Ra_wr'] = c['Ra_wr'] - 3 * np.cos(w - 2.0)
    c.sin('La_gr', .05, 1, .3)
    scan(c, seed=11, yaw=18, pitch=9, hold=(12, 24))
    c['t_yaw'] = 12 * np.cos(w - 1.25)
    c['t_pitch'] = 4.
    return c


def run():
    """a heavy lope: long low bounds, trunk laid forward, tail out behind as a counterweight"""
    n = 44
    v = 4.7
    c = Clip('run-loop', n, loop=True, speed=v, ankle=(27., -26.))
    stand(c, .6)
    w = 2 * pi * c.f / n
    kw = dict(lift=.75, strike=9, push=34, inward=.22, bias=-.06, flick=9, roll_in=.20, clear=.27)
    gait(c, 'L', 0, .43, v, toe_in=-2, **kw)
    gait(c, 'R', 22, .43, v, toe_in=-3, **kw)
    c['px'] = .13 * np.sin(w - .1)
    # falls into each landing, is thrown up by the push
    c['pz'] = c['pz'] - .36 - .115 * np.cos(2 * w - 1.15)
    c['py'] = .05 * np.sin(2 * w - .4)
    c['ppitch'] = 11 + 2.2 * np.cos(2 * w - 1.6)
    c['pyaw'] = -11 * np.cos(w - .15)
    c['proll'] = -3.2 * np.sin(w - .25)
    c['w_pitch'] = 6 + 3.4 * np.cos(2 * w - 2.1)
    c['w_yaw'] = 17 * np.cos(w - .45)
    c['w_roll'] = 4.0 * np.sin(w - .45)
    c['n_pitch'] = -7 - 2.4 * np.cos(2 * w - 2.6)
    c['h_pitch'] = -5 - 2.0 * np.cos(2 * w - 3.0)
    c['n_yaw'] = -4.5 * np.cos(w - .45)
    c['h_yaw'] = -2. * np.cos(w - .6)
    c['h_roll'] = -1.5 * np.sin(w - .4)
    c['n_ext'] = 4.5 * np.sin(2 * w - 1.0) + 2
    c['La_sw'] = 4 - 24 * np.cos(w - .35)
    c['Ra_sw'] = 6 + 17 * np.cos(w - .40)
    c['La_el'] = 34 - 13 * np.cos(w - 1.0)
    c['Ra_el'] = 30 + 8 * np.cos(w - 1.05)
    c['La_ab'] = 15 + 2.5 * np.cos(2 * w - .6)
    c['Ra_ab'] = 15 + 2. * np.cos(2 * w - .8)
    c['La_tw'] = 8.
    c['La_gr'] = .55
    c['Ra_gr'] = .5
    c['La_wr'] = 8 + 6 * np.cos(w - 2.0)
    c['Ra_wr'] = 6 - 4 * np.cos(w - 2.0)
    c['t_yaw'] = 15 * np.cos(w - 1.2)
    c['t_pitch'] = 34.
    c['sp'] = -10.
    c.key('opt_yaw', (0, 0), (12, 3), (30, -4))
    return c


def mirror(c, name):
    """the same move to the other side"""
    out = Clip(name, c.n, c.loop, c.fps, **c.meta)
    neg = {'root_x', 'root_yaw', 'px', 'pyaw', 'proll', 'w_yaw', 'w_roll', 'n_yaw', 'h_yaw', 'h_roll', 'opt_yaw', 't_yaw', 'lan_y', 'brd_y', 'm_y', 'm2_y'}
    for k, v in c.c.items():
        if k[0] in 'LR' and k[1] in 'afhk' and '_' in k:
            S, rest = k[0], k[1:]
            q = ('R' if S == 'L' else 'L') + rest
            out[q] = -v if rest in ('f_x', 'f_yaw', 'f_roll', 'h_x', 'h_ax') else v
        else:
            out[k] = -v if k in neg else v
    return out


def turn(name='turn_left_90', right=False):
    """quarter turn on the spot: eyes first, then the trunk winds up, feet follow one by one, tail swings round last"""
    n = 84
    c = Clip(name, n, turn=90)
    stand(c)
    a = 90.
    c.key('root_yaw', (0, 0), (14, 0), (36, 34), (58, 72), (74, 90), (84, 90))
    th = np.radians
    P = Steps(c)

    def spot(S, ang, out=0., fwd=0.):
        h = HEAD[f'ik_foot_{S}']
        s = 1 if S == 'L' else -1
        x, y = h[0] + s * out, h[1] + fwd
        return dict(x=x * np.cos(th(ang)) - y * np.sin(th(ang)), y=x * np.sin(th(ang)) + y * np.cos(th(ang)), yaw=ang)
    P.step('L', 14, 32, **spot('L', 46, .06), lift=.42, clear=.20)
    P.step('R', 33, 54, **spot('R', 78, .04), lift=.50, clear=.24)
    P.step('L', 57, 72, **spot('L', 90), lift=.26, clear=.13)
    P.step('R', 70, 79, **spot('R', 90), lift=.14, clear=.07)
    P.write()
    # weight always over the foot that stands
    c.key('px', (0, 0), (11, -.27), (27, -.22), (37, .22), (50, .20), (59, -.18), (69, -.12), (78, .02), (84, 0))
    c.key('py', (0, 0), (20, -.03), (44, .05), (66, -.02), (84, 0))
    c.key('pz', (0, 0), (10, -.07), (22, -.02), (33, -.13), (44, -.04), (55, -.12), (64, -.04), (73, -.08), (84, 0))
    c.settle('pz', 33, -.05, 1.5, 3.6)
    c.settle('pz', 55, -.055, 1.5, 3.6)
    c.key('proll', (0, 0), (14, 2.0), (28, 1.6), (38, -2.2), (52, -1.8), (62, 1.4), (84, 0))
    c.key('w_roll', (0, 0), (16, -2.4), (30, -1.8), (40, 2.4), (54, 2.0), (64, -1.2), (84, 0))
    c.key('pyaw', (0, 0), (10, -5), (24, 7), (40, -2), (56, 4), (72, -1), (84, 0))
    # the head is there long before the feet
    c.key('h_yaw', (0, 0), (9, 17), (40, 15), (62, 8), (76, -3), (84, 0))
    c.key('n_yaw', (0, 0), (4, 0), (15, 9), (40, 9), (62, 5), (77, -2), (84, 0))
    c.key('h_roll', (0, 0), (12, 4), (44, 3), (70, -1), (84, 0))
    c.key('w_yaw', (0, 0), (6, -2), (22, 18), (44, 15), (62, 7), (77, -2.5), (84, 0))
    c.key('w_pitch', (0, 0), (20, 2.5), (60, 2.), (84, 0))
    c.key('La_sw', (0, 0), (20, -12), (44, -7), (66, 5), (84, 0))
    c.key('Ra_sw', (0, 0), (22, 13), (46, 12), (68, -4), (84, 0))
    c.key(['La_ab', 'Ra_ab'], (0, 0), (20, 5), (50, 6), (84, 0))
    c.key('La_el', (0, 0), (26, 8), (54, 6), (84, 0))
    c.key('Ra_el', (0, 0), (30, 8), (56, 6), (84, 0))
    c.key('t_yaw', (0, 0), (12, 8), (32, -20), (54, -17), (74, 9), (84, 0))
    c.key('opt_yaw', (0, 0), (3, 24), (30, 14), (60, 0), (84, 0))
    return mirror(c, name) if right else c


# ------------------------------------------------------------------------------------------ the cannon: deploy, aim, fire, stow
LEVEL = 93.                                            # gun angle plus trunk lean when the barrel is raised 4 degrees
BR_L, BR_R = (.42, -.80, 10), (.50, .78, 24)          # footprints of the firing stance
BRACE = dict(pz=-1.02, py=.10, px=-.10, ppitch=-5, pyaw=-4, w_pitch=9, w_yaw=3, w_roll=1.5, n_pitch=-5, n_yaw=5, h_yaw=3, h_pitch=-2, h_roll=5, n_ext=3,
             La_sw=14, La_ab=13, La_el=26, La_gr=.35, Ra_sw=4, Ra_ab=9, Ra_el=30, Ra_gr=.4)
SPADE = (-.02, 2.95, .05, 60.)                         # where the recoil spade goes in, and how steeply


def brace(c, k=1.):
    """adds the firing stance on top of stand()"""
    for q, v in BRACE.items():
        c[q] = c[q] + v * k


def trunk(c):
    return c['ppitch'] + c['w_pitch']


def braced(c):
    P = Steps(c, BR_L, BR_R)
    c.meta['grounded'] = True
    P.write()
    stand(c)
    brace(c)
    c['gun'] = LEVEL - trunk(c)


def deploy():
    """the toll bar comes down: two wide steps, sink, spade into the ground, then the barrel swings level"""
    n = 116
    c = Clip('cannon_deploy', n)
    stand(c)
    P = Steps(c)
    hL, hR = HEAD['ik_foot_L'], HEAD['ik_foot_R']
    P.step('L', 9, 27, x=hL[0] + BR_L[0], y=hL[1] + BR_L[1], yaw=BR_L[2], lift=.40, clear=.18)
    P.step('R', 29, 49, x=hR[0] - BR_R[0], y=hR[1] + BR_R[1], yaw=-BR_R[2], lift=.42, clear=.20)
    P.write()
    W = {}
    for q, v in BRACE.items():
        g = group_of(q)
        a, b = dict(drop=(30, 78), body=(24, 72), trunk=(26, 78), head=(44, 92), armL=(20, 70), armR=(30, 80)).get(g, (24, 76))
        c.ramp(q, a, b, v, 2.2, 1.8)
    # weight goes over the standing leg before each step
    c.key('px', (0, 0), (9, -.24), (24, -.16), (32, .26), (46, .22), (62, 0), (n, 0))
    c.key('proll', (0, 0), (10, 1.8), (24, 1.2), (33, -2.0), (46, -1.4), (62, 0), (n, 0))
    c.key('w_roll', (0, 0), (12, -2.), (26, -1.4), (36, 2.2), (48, 1.4), (64, 0), (n, 0))
    c.key('pz', (0, 0), (10, -.06), (20, -.03), (30, -.15), (40, -.08), (50, -.05), (64, 0), (n, 0))
    c.settle('pz', 28, -.06, 1.5, 3.4)
    c.settle('pz', 50, -.07, 1.4, 3.2)
    c.settle('pz', 78, -.055, 1.3, 3.0)
    c.key('w_yaw', (0, 0), (14, 6), (30, 3), (42, -6), (60, 0), (n, 0))
    # barrel: latch opens with a jerk, falls slowly on its jack, lands in the cradle lock
    tr = trunk(c)
    b = np.zeros(n + 1)
    c['gun'] = 0
    c.ramp('gun', 54, 100, 1., 1.9, 1.5)
    k = c['gun'].copy()
    c['gun'] = k * (LEVEL - tr)
    c.key('gun', (0, 0), (46, 0), (49, -1.6), (54, 0), (n, 0))
    c.settle('gun', 99, 1.5, 2.1, 4.2)
    c.settle('w_pitch', 100, 1.3, 1.7, 4.0)
    c.settle('w_roll', 100, -.9, 1.7, 4.0)
    c.key('h_yaw', (0, 0), (10, -7), (40, -4), (58, -10), (84, 2), (n, 0))
    c.key('opt_yaw', (0, 0), (12, -14), (30, 8), (52, -16), (70, -4), (n, 0))
    c.key('opt_pitch', (0, 0), (50, -10), (72, 4), (n, 0))
    c.key('La_sw', (0, 0), (18, -9), (40, 6), (66, 0), (n, 0))
    c.key('Ra_sw', (0, 0), (18, 7), (40, -9), (66, 0), (n, 0))
    c.key('t_pitch', (0, 0), (36, 0), (60, 26), (78, 0), (n, 0))
    c.meta['after'] = lambda c: plant_spade(c, SPADE[:3], SPADE[3], pchip([0, 60, 79, n], [0, 0, 1, 1], c.f), start=(0, 30, 0, 0))
    c.meta['views'] = [(-40, 10), (90, 3), (205, 12)]
    c.meta['target'], c.meta['scale'] = (0, -.6, 4.9), 13.5
    return c


def aim():
    c = Clip('cannon_aim-loop', 120, loop=True)
    braced(c)
    c.sin('pz', .012, 2, .1)
    c.sin('w_pitch', .5, 2, .25)
    c.key('w_yaw', (0, 0), (22, 1.6), (54, 1.5), (74, -1.4), (104, -1.2))
    c['gun'] = LEVEL - trunk(c)
    c.key('gun', (0, 0), (18, -1.6), (50, -1.4), (72, 1.0), (102, .9))
    c.key('n_yaw', (0, 0), (20, 1.), (56, 1), (76, -1), (106, -1))
    c.key('h_pitch', (0, 0), (20, -1.4), (56, -1.2), (76, 1.2), (106, 1))
    scan(c, seed=21, yaw=7, pitch=5, hold=(16, 30))
    c.sin(['La_sw', 'Ra_sw'], .8, 2, .3)
    c.meta['after'] = lambda c: plant_spade(c, SPADE[:3], SPADE[3], 1., start=(0, 30, 0, 0))
    c.meta['views'] = [(-40, 10), (90, 3)]
    c.meta['target'], c.meta['scale'] = (0, -.6, 4.9), 13.5
    return c


def fire():
    """one round: the barrel slams back, the jack gives, spade and knees take the rest, then everything crawls forward again"""
    n = 72
    c = Clip('cannon_fire', n)
    braced(c)
    t = 4
    c.key('pz', (0, 0), (4, -.03), (n, 0))
    f = c.f
    back = np.where(f <= t, 0, np.where(f <= t + 2, .54 * (1 - (1 - np.clip((f - t) / 2, 0, 1)) ** 2), 0))
    ret = np.where(f > t + 2, .54 * (1 - ease(np.clip((f - t - 4) / 30, 0, 1))), 0)
    c['recoil'] = back + ret
    c.meta['fire'] = t
    c.settle('recoil', t + 34, .012, 2.4, 6)
    c.jolt('py', t, .25, 1.8, 11)
    c.jolt('pz', t, -.17, 2.4, 11)
    c.jolt('ppitch', t, -4.2, 1.8, 10)
    c.jolt('w_pitch', t, -9., 1.5, 9)
    c.jolt('w_yaw', t, -4.5, 1.6, 9)                  # the gun sits on the right shoulder, so that side is knocked back
    c.settle('w_pitch', t + 12, 1.6, 1.4, 3.0)
    c.settle('pz', t + 12, .03, 1.4, 3.0)
    k = np.zeros(n + 1)
    c['gun'] = LEVEL - BRACE['ppitch'] - BRACE['w_pitch'] - STAND['ppitch'] - STAND['w_pitch']
    c.jolt('gun', t, -4.2, 1.4, 12)                   # muzzle climbs, the jack brings it back
    c.settle('gun', t + 16, .9, 1.6, 3.4)
    c.jolt('n_pitch', t + 1, 5.5, 1.6, 8)
    c.jolt('h_pitch', t + 1, 5., 1.6, 8)
    c.settle('h_pitch', t + 8, -2.4, 1.9, 3.6)
    c.jolt('La_sw', t + 1, 13, 2.2, 11)
    c.jolt('Ra_sw', t + 1, 15, 2.0, 11)
    c.jolt('La_el', t + 2, 10, 2.2, 12)
    c.jolt('Ra_el', t + 2, 11, 2.2, 12)
    c.jolt(['La_ab', 'Ra_ab'], t + 2, 4, 2.2, 12)
    c.jolt('opt_pitch', t, -9, 1.5, 7)
    c.meta['after'] = lambda c: plant_spade(c, SPADE[:3], SPADE[3], 1., start=(0, 30, 0, 0))
    c.meta['views'] = [(-40, 10), (90, 3)]
    c.meta['frames'] = (0, 5, 6, 8, 12, 20, 36, 72)
    c.meta['target'], c.meta['scale'] = (0, -.6, 4.9), 13.5
    return c


def stow():
    """bar up first, then the spade is pulled out of the ground and the feet come home"""
    n = 112
    c = Clip('cannon_stow', n)
    stand(c)
    P = Steps(c, BR_L, BR_R)
    hL, hR = HEAD['ik_foot_L'], HEAD['ik_foot_R']
    P.step('R', 52, 72, x=hR[0], y=hR[1], yaw=0, lift=.42, clear=.20)
    P.step('L', 76, 95, x=hL[0], y=hL[1], yaw=0, lift=.40, clear=.18)
    P.write()
    brace(c)
    for q, v in BRACE.items():
        g = group_of(q)
        a, b = dict(drop=(28, 88), body=(34, 92), trunk=(22, 88), head=(4, 60), armL=(30, 92), armR=(26, 88)).get(g, (30, 90))
        c.ramp(q, a, b, -v, 2.0, 2.2)
    tr = trunk(c)
    c['gun'] = 1.
    c.ramp('gun', 6, 54, -1., 2.3, 1.7)
    c['gun'] = c['gun'] * (LEVEL - tr)
    c.settle('gun', 54, 1.1, 2.2, 4.5)
    c.settle('w_pitch', 55, -1.0, 1.7, 4.)
    c.key('pz', (0, 0), (24, 0), (34, -.09), (46, 0), (n, 0))                    # a dip before it pulls the spade
    c.key('px', (0, 0), (40, 0), (50, .28), (68, .20), (78, -.26), (92, -.18), (104, 0), (n, 0))
    c.key('proll', (0, 0), (42, 0), (52, -1.9), (68, -1.2), (78, 1.9), (92, 1.0), (104, 0), (n, 0))
    c.key('w_roll', (0, 0), (44, 0), (54, 2.2), (70, 1.2), (80, -2.1), (94, -.8), (106, 0), (n, 0))
    c.settle('pz', 72, -.05, 1.5, 3.6)
    c.settle('pz', 95, -.045, 1.5, 4.2)
    c.key('h_yaw', (0, 0), (20, -8), (46, -5), (70, 6), (n, 0))
    c.key('La_sw', (0, 0), (46, 0), (62, 8), (84, -8), (n, 0))
    c.key('Ra_sw', (0, 0), (46, 0), (62, -7), (84, 7), (n, 0))
    c.key('opt_yaw', (0, 0), (16, -16), (44, -10), (64, 12), (n, 0))
    c.meta['after'] = lambda c: plant_spade(c, SPADE[:3], SPADE[3], pchip([0, 34, 48, n], [1, 1, 0, 0], c.f), start=(0, 30, 0, 0))
    c.meta['views'] = [(-40, 10), (90, 3)]
    c.meta['target'], c.meta['scale'] = (0, -.6, 4.9), 13.5
    return c


# ------------------------------------------------------------------------------------------ close quarters
def autogun():
    """the right forearm comes up level and chatters off a burst of eleven, walking slightly to the left"""
    n = 84
    c = Clip('autogun_burst', n)
    stand(c)
    c.meta['grounded'] = True
    w = pchip([0, 5, 19, 58, 76, n], [0, 0, 1, 1, 0, 0], c.f)
    c.key('w_yaw', (0, 0), (4, -3), (18, 11), (26, 11), (56, 14), (74, 0), (n, 0))
    c.key('pyaw', (0, 0), (18, 4), (58, 5), (76, 0), (n, 0))
    c.key('pz', (0, 0), (18, -.16), (58, -.18), (78, 0), (n, 0))
    c.key('py', (0, 0), (18, -.05), (58, .02), (78, 0), (n, 0))
    c.key('px', (0, 0), (18, -.10), (58, -.10), (78, 0), (n, 0))
    c.key('w_pitch', (0, 0), (18, 3.5), (58, 2.), (76, 0), (n, 0))
    c.key('n_yaw', (0, 0), (14, -7), (58, -8), (74, 0), (n, 0))
    c.key('h_yaw', (0, 0), (10, -8), (58, -6), (72, 0), (n, 0))
    c.key('h_pitch', (0, 0), (14, -3), (58, -3), (74, 0), (n, 0))
    c.key('h_roll', (0, 0), (16, -4), (58, -4), (74, 0), (n, 0))
    c.key('La_sw', (0, 0), (18, -9), (58, -11), (78, 0), (n, 0))
    c.key('La_el', (0, 0), (20, 16), (58, 18), (80, 0), (n, 0))
    c.key('La_ab', (0, 0), (20, 6), (58, 7), (80, 0), (n, 0))
    c.key('Ra_gr', (0, 0), (14, .6), (60, .6), (76, 0), (n, 0))
    shots = [25 + 3 * k for k in range(11)]
    kick = np.zeros(n + 1)
    for q in shots:
        c.jolt('agun', q, .085, .35, 1.1)
        c.jolt('w_yaw', q, -.75, .7, 3.)
        c.jolt('w_pitch', q, -.55, .7, 3.)
        c.jolt('py', q, .010, .8, 4.)
        c.jolt('h_pitch', q, .5, .6, 2.5)
        kick = kick + np.where(c.f > q, np.exp(-(c.f - q) / 2.2) * (1 - np.exp(-(c.f - q) / .5)), 0)
    yaw = pchip([0, 25, 58, n], [-4, -4, 5, 5], c.f)
    aim_gun_arm(c, w, yaw=yaw, pitch=-2 + 2.0 * kick, sw=14 - 1.6 * kick)
    c['agun'] = np.clip(c['agun'], 0, .11)
    c.meta['shots'] = shots
    c.meta['frames'] = (0, 10, 20, 26, 40, 57, 68, 84)
    return c


def ram():
    """the left arm is a pile driver: wind up behind the shield, step in, plant the fist, then the charge throws the ram"""
    n = 92
    c = Clip('melee_ram', n)
    stand(c)
    P = Steps(c)
    h = HEAD['ik_foot_L']
    P.step('L', 18, 31, x=h[0] - .05, y=h[1] - 1.35, yaw=-4, lift=.40, clear=.20, strike=10)
    P.step('L', 64, 81, x=h[0], y=h[1], yaw=0, lift=.40, clear=.18, strike=3)
    P.write()
    c.key('py', (0, 0), (16, .28), (22, .10), (34, -.80), (46, -.76), (70, -.16), (84, 0), (n, 0))
    c.key('pz', (0, 0), (15, -.34), (24, -.18), (33, -.50), (38, -.58), (52, -.42), (66, -.22), (84, 0), (n, 0))
    c.key('px', (0, 0), (14, -.26), (26, -.12), (34, .12), (56, -.04), (66, -.22), (84, 0), (n, 0))
    c.key('pyaw', (0, 0), (15, 11), (33, -13), (44, -12), (68, -2), (84, 0), (n, 0))
    c.key('ppitch', (0, 0), (15, -2), (33, 8), (46, 7), (70, 1), (84, 0), (n, 0))
    c.key('w_yaw', (0, 0), (16, 23), (21, 23), (33, -21), (45, -19), (72, 1), (86, 0), (n, 0))
    c.key('w_pitch', (0, 0), (15, -2), (33, 9), (46, 8), (70, 2), (86, 0), (n, 0))
    c.key('w_roll', (0, 0), (16, -3), (33, 4), (46, 3), (72, 0), (n, 0))
    # eyes stay on the target while the trunk winds past them
    c.key('n_yaw', (0, 0), (15, -13), (21, -13), (33, 12), (46, 11), (72, 0), (n, 0))
    c.key('h_yaw', (0, 0), (14, -17), (21, -17), (33, 16), (46, 14), (72, 0), (n, 0))
    c.key('n_pitch', (0, 0), (33, -5), (46, -4), (72, 0), (n, 0))
    c.key('h_pitch', (0, 0), (14, 3), (33, -7), (46, -6), (72, 0), (n, 0))
    c.key('La_sw', (0, 0), (16, -33), (22, -32), (34, 55), (46, 54), (66, 12), (82, -2), (n, 0))
    c.key('La_el', (0, 0), (16, 56), (23, 60), (34, 6), (46, 10), (64, 34), (82, 2), (n, 0))
    c.key('La_ab', (0, 0), (15, 11), (24, 9), (34, -3), (46, 0), (68, 8), (84, 0), (n, 0))
    c.key('La_gr', (0, 0), (12, .72), (50, .72), (74, 0), (n, 0))
    c.key('La_wr', (0, 0), (16, -8), (34, -4), (50, -4), (74, 0), (n, 0))
    c.key('Ra_sw', (0, 0), (16, 24), (22, 24), (34, -20), (46, -17), (72, 3), (n, 0))
    c.key('Ra_el', (0, 0), (16, 26), (34, 30), (48, 26), (78, 0), (n, 0))
    c.key('Ra_ab', (0, 0), (16, 7), (34, 12), (48, 10), (78, 0), (n, 0))
    # charge: ram out in two frames, held, then drawn back by its own hydraulics
    t = 35
    c['ram'] = np.where(c.f <= t, 0, np.where(c.f < t + 2, .62 * np.sqrt(np.clip((c.f - t) / 2, 0, 1)), .62 * (1 - ease((c.f - t - 9) / 24))))
    c.jolt('py', t + 1, .13, 1.2, 6)
    c.jolt('w_yaw', t + 1, 7, 1.1, 6)
    c.jolt('w_pitch', t + 1, -4, 1.2, 6)
    c.jolt('La_el', t + 1, 13, 1.0, 6)
    c.jolt('La_sw', t + 1, -7, 1.0, 6)
    c.jolt('h_pitch', t + 2, 6, 1.4, 6)
    c.jolt('n_pitch', t + 2, 3, 1.4, 7)
    c.settle('w_yaw', t + 9, -1.8, 1.5, 3.4)
    c.key('t_yaw', (0, 0), (16, -16), (34, 18), (52, 10), (78, 0), (n, 0))
    c.key('t_pitch', (0, 0), (16, 4), (34, 24), (54, 12), (80, 0), (n, 0))
    c.meta['frames'] = (0, 10, 18, 26, 34, 37, 52, 72)
    c.meta['hit'] = t + 1
    return c


def hit():
    """a shell on the breastplate: the trunk is punched back, the legs soak it up, the head shakes it off"""
    n = 44
    c = Clip('hit_front', n)
    stand(c)
    c.meta['grounded'] = True
    t = 1
    c.jolt('py', t, .17, 1.5, 9)
    c.jolt('pz', t, -.17, 2.6, 10)
    c.jolt('ppitch', t, -3.5, 1.5, 8)
    c.jolt('w_pitch', t, -11, 1.3, 7)
    c.jolt('w_yaw', t, 8, 1.3, 8)
    c.jolt('w_roll', t, 3.5, 1.4, 8)
    c.jolt('n_pitch', t + 1, 9, 1.4, 6)
    c.jolt('h_pitch', t + 1, 9, 1.6, 7)
    c.jolt('h_yaw', t + 1, -12, 1.5, 8)
    c.settle('h_yaw', t + 13, 5, 2.0, 3.6)
    c.settle('h_roll', t + 5, 5, 2.1, 3.2)
    c.settle('w_pitch', t + 11, 2.6, 1.5, 3.2)
    c.settle('pz', t + 12, .04, 1.4, 3.0)
    c.jolt('La_sw', t + 1, 22, 2.2, 8)
    c.jolt('Ra_sw', t + 1, 26, 2.0, 8)
    c.jolt('La_el', t + 2, 16, 2.4, 9)
    c.jolt('Ra_el', t + 2, 18, 2.4, 9)
    c.jolt(['La_ab', 'Ra_ab'], t + 2, 9, 2.4, 10)
    c.jolt(['La_gr', 'Ra_gr'], t, .4, 1.5, 12)
    c.jolt('jaw', t + 1, 5, 1.2, 8)
    c.jolt('opt_yaw', t, 20, 1.2, 8)
    c.jolt('t_pitch', t + 1, -9, 2.5, 8)
    c.meta['frames'] = (0, 2, 4, 7, 11, 18, 28, 44)
    return c


def stagger():
    """a heavy blow drives it back two steps; the tail props, the trunk folds and is hauled upright again"""
    n = 104
    c = Clip('stagger_back', n, travel=1.15)
    stand(c)
    back = 1.15
    c.key('root_y', (0, 0), (3, 0), (16, .62), (34, 1.05), (54, back), (n, back))
    P = Steps(c)
    hL, hR = HEAD['ik_foot_L'], HEAD['ik_foot_R']
    P.step('R', 4, 15, x=hR[0] - .16, y=hR[1] + 1.30, yaw=-12, lift=.42, clear=.16, strike=-6, flick=14)
    P.step('L', 22, 36, x=hL[0] + .14, y=hL[1] + 1.45, yaw=9, lift=.40, clear=.16, strike=-5, flick=14)
    P.step('R', 54, 68, x=hR[0], y=hR[1] + back, yaw=0, lift=.34, clear=.15, strike=3)
    P.step('L', 74, 87, x=hL[0], y=hL[1] + back, yaw=0, lift=.30, clear=.13, strike=3)
    P.write()
    t = 1
    c.key('py', (0, 0), (2, 0), (10, .34), (20, .22), (36, .10), (60, -.04), (n, 0))
    c.key('pz', (0, 0), (2, 0), (12, -.20), (20, -.56), (30, -.34), (42, -.62), (58, -.30), (76, -.12), (94, 0), (n, 0))
    c.key('px', (0, 0), (8, .16), (20, -.22), (30, -.16), (44, .12), (54, .20), (64, .18), (74, -.16), (88, -.06), (n, 0))
    c.key('ppitch', (0, 0), (2, 0), (9, -9), (22, 3), (34, -2), (44, 9), (70, 3), (90, 0), (n, 0))
    c.key('proll', (0, 0), (10, -3.5), (24, 3), (40, -2.5), (60, 1.5), (n, 0))
    c.key('w_pitch', (0, 0), (2, 0), (8, -12), (24, 9), (32, 3), (46, 16), (70, 6), (92, 0), (n, 0))
    c.key('w_yaw', (0, 0), (2, 0), (10, 15), (26, -9), (44, 6), (66, -2), (n, 0))
    c.key('w_roll', (0, 0), (10, 7), (26, -6), (46, 4), (70, -1), (n, 0))
    c.key('n_pitch', (0, 0), (2, 0), (9, 11), (22, -5), (44, 8), (64, -3), (n, 0))
    c.key('h_pitch', (0, 0), (3, 0), (10, 12), (24, -6), (46, 10), (66, -5), (84, 0), (n, 0))
    c.key('h_yaw', (0, 0), (11, -16), (28, 10), (46, -7), (60, 12), (70, -9), (80, 3), (n, 0))       # shakes its head clear
    c.key('h_roll', (0, 0), (12, 8), (30, -7), (58, 6), (68, -6), (80, 0), (n, 0))
    c.key('La_sw', (0, 0), (2, 0), (12, 40), (28, -8), (46, 22), (72, 2), (n, 0))
    c.key('Ra_sw', (0, 0), (2, 0), (11, 46), (27, -14), (46, 18), (72, -3), (n, 0))
    c.key('La_el', (0, 0), (13, 24), (30, 10), (48, 22), (80, 0), (n, 0))
    c.key('Ra_el', (0, 0), (13, 30), (30, 10), (48, 22), (80, 0), (n, 0))
    c.key(['La_ab', 'Ra_ab'], (0, 0), (12, 18), (28, 12), (46, 14), (80, 0), (n, 0))
    c.key(['La_gr', 'Ra_gr'], (0, 0), (10, -.12), (30, .3), (60, .1), (n, 0))
    c.key('jaw', (0, 0), (5, 6), (24, 2), (46, 5), (70, 0), (n, 0))
    c.key('opt_yaw', (0, 0), (5, 24), (14, -22), (24, 18), (36, -12), (60, 8), (n, 0))
    c.settle('gun', 5, 2.6, 2.0, 2.6)
    c.key('t_pitch', (0, 0), (10, -16), (24, 14), (42, -6), (64, 8), (n, 0))
    c.key('t_yaw', (0, 0), (12, -18), (30, 16), (50, -8), (76, 0), (n, 0))
    c.meta['guard'] = True
    c.meta['follow'] = True
    c.meta['frames'] = (0, 6, 12, 20, 30, 44, 60, 80)
    return c


# ------------------------------------------------------------------------------------------ down and up again
SEATS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tk_seat.json')))
UP = {**ARMS, **STAND}
HX = {'x': 0., 'y': 0., 'z': 0., 'ax': 0., 'ay': 0., 'az': -1.}


def pose(c, A):
    for k, v in A.items():
        if not k[1:].startswith('h_'):
            c[k] = c[k] + v


def hands(c, S, *keys):
    """hand path in the clip's world: (frame, weight, pose or (x, y, z)[, lift])"""
    P = []
    for q in keys:
        g = q[2]
        g = [g[f'{S}h_{k}'] for k in HX] if isinstance(g, dict) else list(g) + [0, -.1, -1]
        P.append((q[0], q[1], g))
    f = [q[0] for q in P]
    for j, k in enumerate(HX):
        c[f'{S}h_{k}'] = pchip(f, [q[2][j] for q in P], np.clip(c.f, f[0], f[-1]))
    c[f'{S}h_w'] = pchip(f, [q[1] for q in P], np.clip(c.f, f[0], f[-1]))


def ride(c):
    """pelvis, feet and hands were keyed in the clip's world; take the root's own travel out of them"""
    for k in ('py', 'Lf_y', 'Rf_y', 'Lh_y', 'Rh_y'):
        if k in c.c:
            c[k] = c[k] - c['root_y']


FALL = 3.25                                            # how far the fall carries it


def fall():
    """thrown off its feet by a blow from the front: heels dig in, it drops on its seat, fists slap down behind"""
    n = 92
    c = Clip('fall_back', n, travel=FALL, guard=True, grounded=True, ankle=(24., -47.))
    B = SEATS['back']
    pose(c, UP)
    c.key('root_y', (0, 0), (2, 0), (14, .80), (33, FALL), (n, FALL))
    # pelvis: pushed back over the heels, then straight down
    c.key('py', (0, 0), (2, 0), (12, .78), (33, FALL + .10), (42, FALL), (n, FALL))
    c.key('pz', (0, 0), (3, .02), (11, -.30), (17, -.95), (23, -1.95), (29, -3.0), (32, -3.43), (n, -3.43))
    c.settle('pz', 32, .13, 1.9, 4.4)
    c.key('ppitch', (0, 0), (2, 0), (9, -11), (22, -20), (32, -15), (39, -19), (50, -12.6), (60, -13.2), (n, -13.2))
    c.key('w_pitch', (0, 0), (2, 0), (7, -15), (20, 2), (31, 8), (38, -11), (50, -2), (60, -4.5), (n, -4.5))
    c.key('w_yaw', (0, 0), (2, 0), (8, 10), (24, -5), (36, 4), (52, 0), (n, 0))
    c.key('proll', (0, 0), (10, -3), (24, 2.5), (33, 3), (42, -1.5), (54, 0), (n, 0))
    c.key('n_pitch', (0, 0), (2, 0), (9, 11), (24, 12), (33, -2), (39, 15), (52, 3), (62, 5), (n, 5))
    c.key('h_pitch', (0, 0), (3, 0), (11, 12), (26, 8), (34, -8), (41, 15), (54, 0), (66, 4), (n, 4))
    c.key('h_yaw', (0, 0), (10, -14), (30, 6), (44, -5), (56, 13), (64, -12), (71, 8), (78, 0), (n, 0))
    c.key('h_roll', (0, 0), (12, 7), (36, -5), (56, 5), (66, -5), (78, 0), (n, 0))
    c.key('jaw', (0, 0), (4, 7), (20, 2), (33, 9), (46, 0), (n, 0))
    c.key('opt_yaw', (0, 0), (5, 25), (12, -24), (24, 22), (38, -20), (54, 14), (74, 0), (n, 0))
    # legs fly out in front, heels plough, then drop
    for S, t, k in (('L', 0, 1.), ('R', 3, 1.)):
        y1 = B[f'{S}f_y'] + FALL
        c.key(f'{S}f_y', (0, 0), (9 + t, .12), (20 + t, y1 * .75), (32 + t, y1 - .10), (46 + t, y1), (n, y1))
        c.key(f'{S}f_pitch', (0, 0), (6 + t, -4), (16 + t, -34), (27 + t, -60), (37, -70), (47 + t, B[f'{S}f_pitch']), (n, B[f'{S}f_pitch']))
        c.key(f'{S}f_cl', (0, 0), (8 + t, .02), (18 + t, .30), (30 + t, .12), (34, .10), (40 + t / 2, .46 * k), (49 + t, 0), (n, 0))
        for q in ('f_x', 'f_yaw', 'k_z'):
            c.key(f'{S}{q}', (0, 0), (6, 0), (30, B[f'{S}{q}']), (n, B[f'{S}{q}']))
        c.key([f'{S}f_toe_1', f'{S}f_toe_2', f'{S}f_toe_3'], (0, 0), (14, -9), (34, 10), (42, -14), (54, 0), (n, 0))
    # arms are flung forward, then thrown back to break the fall
    for S, sw, ab, el, t in (('L', -66, 16, 30, 0), ('R', -66, 15, 28, 2)):
        a0 = UP
        c.key(f'{S}a_sw', (0, 0), (2, 0), (9 + t, 42), (22 + t, -18), (34 + t, sw - a0[f'{S}a_sw']), (n, sw - a0[f'{S}a_sw']))
        c.key(f'{S}a_ab', (0, 0), (2, 0), (10 + t, 24), (24 + t, 22), (36 + t, ab - a0[f'{S}a_ab']), (n, ab - a0[f'{S}a_ab']))
        c.key(f'{S}a_el', (0, 0), (3, 0), (11 + t, 26), (24 + t, 4), (36 + t, el - a0[f'{S}a_el']), (n, el - a0[f'{S}a_el']))
        c.key(f'{S}a_gr', (0, 0), (10, -.2), (26, -.1), (34 + t, B[f'{S}a_gr'] - a0[f'{S}a_gr']), (n, B[f'{S}a_gr'] - a0[f'{S}a_gr']))
        P = dict(B)
        P[f'{S}h_y'] += FALL
        P0 = dict(P)
        P0[f'{S}h_z'] += .8
        hands(c, S, (0, 0, P0), (27 + t, 0, P0), (36 + t, 1, P), (n, 1, P))
    # the tail folds flat under it
    c.key('t_pitch', (0, 0), (4, -8), (16, 26), (30, 66), (36, 80), (48, 70), (n, B['t_pitch']))
    c.key('t_yaw', (0, 0), (14, -12), (34, 10), (52, 0), (n, 0))
    c.key('tas', (0, 0), (16, -8), (32, B['tas']), (n, B['tas']))
    c.settle('gun', 3, 2.8, 2.0, 2.6)
    c.settle('gun', 33, -3.2, 2.1, 2.8)
    ride(c)
    c.meta['frames'] = (0, 6, 13, 20, 27, 33, 41, 92)
    c.meta['target'], c.meta['scale'], c.meta['size'] = (0, 1.6, 4.3), 13.5, (235, 235)
    return c


def rise():
    """no knees to kneel on: it draws its heels in, hoists itself on both fists and the recoil tail, steps under its own
    weight one foot at a time and lets the hydraulics lift the rest"""
    n = 168
    c = Clip('rise', n, travel=-3.0, guard=True, grounded=True, ankle=(22., -47.))
    B, G, Q = SEATS['back'], SEATS['gather'], SEATS['push']
    f = c.f

    def k(ch, *keys):
        """like key(), but values are absolute"""
        c[ch] = 0
        c.key(ch, *keys)
    k('root_y', (0, 0), (74, 0), (132, -3.0), (n, -3.0))
    k('py', (0, 0), (30, .06), (40, .10), (62, -.35), (80, -.95), (90, -1.20), (112, -2.45), (134, -3.0), (n, -3.0))
    k('pz', (0, B['pz']), (34, B['pz']), (40, B['pz']), (53, -2.95), (64, -2.52), (80, -2.2), (90, -2.12), (110, -1.55), (138, -.14), (150, -.05), (n, -.06))
    k('ppitch', (0, B['ppitch']), (12, -10), (30, -5), (40, -10), (64, -9), (82, 14), (96, 26), (110, 21), (136, 3), (152, .8), (n, 1.2))
    k('w_pitch', (0, B['w_pitch']), (14, 2), (30, 5), (40, -2), (64, -1), (82, 11), (96, 16), (112, 13), (138, 3), (n, 1.5))
    k('w_yaw', (0, 0), (12, 6), (26, -6), (40, 0), (54, -5), (68, 6), (84, 0), (n, 0))
    k('proll', (0, 0), (12, -1.5), (26, 1.5), (40, 0), (54, -2.2), (68, 2.4), (84, 0), (n, 0))
    k('w_roll', (0, 0), (54, 2), (68, -2), (86, 0), (n, 0))
    k('px', (0, 0), (40, 0), (54, -.16), (68, .18), (86, 0), (n, 0))
    k('n_pitch', (0, B['n_pitch']), (10, -2), (30, -5), (40, 4), (62, -3), (84, -8), (94, -8), (118, -4), (142, 2), (n, 1))
    k('h_pitch', (0, B['h_pitch']), (9, -8), (30, -6), (40, 4), (64, -5), (86, -5), (110, -3), (140, 2), (n, -1))
    k('h_yaw', (0, 0), (8, 10), (18, 12), (28, -10), (40, -6), (60, 0), (130, 0), (142, 9), (152, 7), (n, 0))
    k('h_roll', (0, 0), (12, -4), (28, 4), (44, 0), (n, 0))
    k('jaw', (0, 0), (44, 0), (50, 6), (64, 3), (80, 0), (n, 0))
    c.key('opt_yaw', (0, 0), (5, 22), (12, -18), (24, 14), (40, 0), (136, 0), (140, 20), (150, -14), (160, 0), (n, 0))
    # feet: heels drawn in, then one step in under the body each
    for S, t, u in (('L', 10, 54), ('R', 20, 68)):
        y = Q[f'{S}f_y']
        k(f'{S}f_y', (0, B[f'{S}f_y']), (t, B[f'{S}f_y']), (t + 15, G[f'{S}f_y']), (u, G[f'{S}f_y']), (u + 15, y), (n, y))
        k(f'{S}f_pitch', (0, B[f'{S}f_pitch']), (t, B[f'{S}f_pitch']), (t + 15, G[f'{S}f_pitch']), (u, -58), (u + 10, -14), (u + 16, -7), (u + 22, 0), (n, 0))
        k(f'{S}f_cl', (0, 0), (t, 0), (t + 5, .05), (t + 10, .05), (t + 15, 0), (u, 0), (u + 6, .26), (u + 11, .16), (u + 15, 0), (n, 0))
        for q in ('f_x', 'f_yaw'):
            k(f'{S}{q}', (0, B[f'{S}{q}']), (u, B[f'{S}{q}']), (u + 15, 0), (n, 0))
        c.key(f'{S}k_out', (0, 0), (44, 0), (u, .5), (u + 16, .4), (106, 0), (n, 0))
        k(f'{S}k_z', (0, 6), (u - 10, 6), (u + 20, 1.5), (u + 50, 0), (n, 0))
        c.key([f'{S}f_toe_1', f'{S}f_toe_2', f'{S}f_toe_3'], (0, 0), (u, 0), (u + 7, 10), (u + 13, -9), (u + 19, 0), (n, 0))
        c.key(f'{S}f_hd', (0, 0), (u + 2, 0), (u + 8, -9), (u + 15, 7), (u + 22, 0), (n, 0))
    # fists: from behind to beside the hips, then forward as the weight goes over the feet
    for S, t in (('L', 6), ('R', 17)):
        W = {}
        for nme, P in (('B', B), ('G', G), ('Q', Q)):
            W[nme] = [P[f'{S}h_{j}'] for j in HX]
        mid = lambda a, b, z: [(p + q) / 2 + (z if j == 2 else 0) for j, (p, q) in enumerate(zip(W[a], W[b]))]
        x = lambda a, dx=0, dy=0, dz=0: [W[a][0] + dx, W[a][1] + dy, W[a][2] + dz] + W[a][3:]
        u = 70 if S == 'L' else 78
        seq = [(0, 1, W['B']), (t, 1, W['B']), (t + 6, 1, mid('B', 'G', .55)), (t + 13, 1, W['G']), (u, 1, W['G']), (u + 6, 1, mid('G', 'Q', .35)), (u + 12, 1, W['Q']), (96, 1, W['Q']), (112, 0, x('Q', 0, -.3, .9)), (n, 0, x('Q', 0, -.3, .9))]
        ff = [q[0] for q in seq]
        for j, kk in enumerate(HX):
            c[f'{S}h_{kk}'] = pchip(ff, [q[2][j] for q in seq], c.f)
        c[f'{S}h_w'] = pchip(ff, [q[1] for q in seq], c.f)
        s0 = dict(L=(-66, 12, 36), R=(-69, 10, 35))[S]
        k(f'{S}a_sw', (0, s0[0]), (t, s0[0]), (t + 13, -32), (u, -32), (u + 12, 26), (96, 26), (114, 14), (134, -6), (150, UP[f'{S}a_sw'] + 2), (n, UP[f'{S}a_sw']))
        k(f'{S}a_ab', (0, s0[1]), (60, 10), (96, 10), (114, 19), (140, UP[f'{S}a_ab'] + 2), (n, UP[f'{S}a_ab']))
        k(f'{S}a_el', (0, s0[2]), (t + 13, 47), (u, 47), (u + 12, -20), (96, -20), (112, 12), (132, 20), (n, UP[f'{S}a_el']))
        k(f'{S}a_gr', (0, .92), (98, .92), (116, .45), (138, .1), (n, UP[f'{S}a_gr']))
        k(f'{S}a_wr', (0, 0), (100, 0), (n, UP[f'{S}a_wr']))
    k('tas', (0, B['tas']), (30, G['tas']), (44, -44), (66, -20), (84, 0), (n, 0))
    k('t_pitch', (0, B['t_pitch']), (26, 72), (40, 60), (66, 34), (104, 4), (128, 16), (150, -2), (n, 0))
    c.key('sp', (0, 0), (30, 0), (40, 10), (104, 6), (128, -8), (n, 0))
    c.settle('pz', 46, -.035, 2.4, 3.0)
    c.settle('pz', 84, -.05, 1.8, 3.2)
    c.settle('ppitch', 86, 1.6, 1.5, 3.0)
    c.settle('w_pitch', 139, 1.5, 1.4, 3.2)
    # the recoil spade digs in behind and does half the lifting
    c.meta['after'] = lambda c: plant_spade(c, (0, 3.95, .06), 36., pchip([0, 26, 40, 54, 68, n], [0, 0, 1, 1, 0, 0], c.f), start=(0, 45, 6, 0))
    ride(c)
    c.meta['frames'] = (0, 24, 42, 57, 70, 90, 112, 168)
    c.meta['target'], c.meta['scale'], c.meta['size'] = (0, -1.6, 4.3), 13.5, (235, 235)
    return c


def death():
    """a hit it does not answer: it stands, shudders, loses pressure step by step, sits down into its own legs and folds"""
    n = 172
    c = Clip('death', n, travel=2.9, guard=True, grounded=True, ankle=(22., -47.))
    B = SEATS['dead']
    go_ = 2.9
    f = c.f
    pose(c, UP)
    H = lambda q: B[q] - UP.get(q, 0.)
    c.key('root_y', (0, 0), (44, 0), (60, .9), (78, 2.55), (84, go_), (n, go_))
    c.key('py', (0, 0), (2, 0), (7, .18), (20, .06), (44, .12), (60, .95), (79, go_ + .10), (90, go_), (n, go_))
    # pressure goes in steps, then all at once
    c.key('pz', (0, 0), (2, 0), (9, -.16), (18, -.05), (25, -.07), (29, -.26), (36, -.28), (40, -.52), (47, -.60), (54, -.98), (62, -1.62), (70, -2.55), (77, -3.40), (n, -3.42))
    c.settle('pz', 29, -.04, 2.2, 3.6)
    c.settle('pz', 40, -.05, 2.2, 3.6)
    c.settle('pz', 77, .10, 1.9, 4.6)
    c.key('ppitch', (0, 0), (2, 0), (7, -4), (20, 1), (44, 3), (60, -4), (77, -9), (84, -10), (98, -6), (116, H('ppitch')), (n, H('ppitch')))
    c.key('w_pitch', (0, 0), (2, 0), (7, -12), (18, 4), (30, 3), (44, 9), (60, 12), (74, 5), (84, -4), (96, 1), (110, 12), (119, H('w_pitch') + 1.5), (126, H('w_pitch')), (n, H('w_pitch')))
    c.key('w_yaw', (0, 0), (7, 9), (20, -2), (42, 3), (62, -6), (80, 2), (100, 0), (120, H('w_yaw')), (n, H('w_yaw')))
    c.key('w_roll', (0, 0), (8, 4), (22, 0), (40, 5), (60, -3), (80, 2), (104, 1), (122, H('w_roll')), (n, H('w_roll')))
    c.key('proll', (0, 0), (28, 0), (33, 2.6), (40, 2.), (48, -1.5), (64, 2), (78, 0), (n, 0))
    c.key('px', (0, 0), (24, 0), (36, .10), (60, -.06), (78, 0), (n, 0))
    # the head fights it longest
    c.key('n_pitch', (0, 0), (3, 0), (8, 9), (20, 2), (30, 9), (34, 2), (46, 12), (62, 5), (76, -4), (86, 8), (96, 1), (122, H('n_pitch')), (n, H('n_pitch')))
    c.key('h_pitch', (0, 0), (3, 0), (9, 10), (19, 0), (29, 11), (32, -5), (46, 10), (64, 2), (78, -8), (87, 12), (95, 2), (104, -7), (108, -6), (126, H('h_pitch') - 2), (138, H('h_pitch') - 2), (146, H('h_pitch')), (n, H('h_pitch')))
    c.key('h_yaw', (0, 0), (9, -13), (17, 8), (24, -3), (28, 9), (31, -7), (35, 4), (48, 0), (90, 0), (98, 8), (106, 9), (124, 0), (n, 0))
    c.key('h_roll', (0, 0), (10, 8), (22, -3), (30, 6), (34, -4), (60, 4), (90, 0), (126, H('h_roll')), (n, H('h_roll')))
    c.key('jaw', (0, 0), (4, 7), (20, 1), (29, 6), (36, 1), (77, 2), (84, 7), (100, 2), (132, H('jaw')), (n, H('jaw')))
    c.key('opt_yaw', (0, 0), (5, 25), (10, -24), (14, 20), (18, -16), (28, 26), (31, -26), (34, 18), (38, 0), (92, 0), (99, 14), (112, 12), (130, -6), (n, -6))
    c.key('opt_pitch', (0, 0), (30, 0), (34, 14), (40, 0), (96, 0), (101, -12), (116, -10), (136, 16), (n, 16))
    # legs: heels start to plough only when the weight comes off them
    for S, t in (('L', 0), ('R', 4)):
        y1 = B[f'{S}f_y'] + go_
        c.key(f'{S}f_y', (0, 0), (52 + t, 0), (68 + t, y1 * .66), (80 + t, y1), (n, y1))
        c.key(f'{S}f_pitch', (0, 0), (46 + t, 0), (58 + t, -22), (70 + t, -50), (80, B[f'{S}f_pitch'] - 3), (90 + t, B[f'{S}f_pitch']), (n, B[f'{S}f_pitch']))
        c.key(f'{S}f_cl', (0, 0), (74, 0), (81 + t / 2, .20), (88 + t, 0), (n, 0))
        for q in ('f_x', 'f_yaw', 'k_z'):
            c.key(f'{S}{q}', (0, 0), (48, 0), (78, B[f'{S}{q}']), (n, B[f'{S}{q}']))
        c.key([f'{S}f_toe_1', f'{S}f_toe_2', f'{S}f_toe_3'], (0, 0), (60, -6), (78, 8), (86, -12), (98, 3), (n, 3))
    # left arm dies first, the gun arm gropes for support
    c.key('La_sw', (0, 0), (2, 0), (8, 24), (22, 4), (28, 6), (34, -3), (46, 8), (62, 16), (78, -6), (88, 2), (104, 4), (n, 4))
    c.key('La_ab', (0, 0), (9, 12), (24, 2), (60, 8), (80, 12), (100, 5), (n, 5))
    c.key('La_el', (0, 0), (9, 18), (22, 2), (27, 4), (33, -12), (60, -8), (80, 14), (104, 20), (n, 20))
    c.key('La_gr', (0, 0), (8, .4), (22, .1), (32, -.1), (100, 0), (124, H('La_gr')), (n, H('La_gr')))
    c.key('Ra_sw', (0, 0), (2, 0), (8, 28), (22, 4), (44, 12), (60, -22), (76, -30), (92, -6), (106, 2), (n, 2))
    c.key('Ra_ab', (0, 0), (9, 14), (24, 3), (46, 12), (62, 22), (78, 14), (100, 6), (n, 6))
    c.key('Ra_el', (0, 0), (9, 22), (24, 6), (46, 18), (62, 2), (80, 18), (104, 12), (n, 12))
    c.key('Ra_gr', (0, 0), (9, .4), (30, .2), (50, -.1), (80, .2), (122, H('Ra_gr')), (n, H('Ra_gr')))
    for S, t in (('L', 0), ('R', 7)):
        P = dict(B)
        P[f'{S}h_y'] += go_
        P0 = dict(P)
        P0[f'{S}h_z'] += .7
        hands(c, S, (0, 0, P0), (96 + t, 0, P0), (115 + t, 1, P), (n, 1, P))
    c.key('tas', (0, 0), (56, -4), (78, B['tas']), (n, B['tas']))
    c.key('t_pitch', (0, 0), (30, -4), (56, 22), (74, 64), (80, 80), (92, 71), (n, B['t_pitch']))
    c.key('t_yaw', (0, 0), (30, 4), (60, -9), (84, 5), (110, 8), (n, 8))
    # the toll bar sinks in jerks and drops into its last rest
    c.key('gun', (0, 0), (28, 0), (31, 7), (52, 8), (56, 14), (77, 15), (80, 24), (112, 25), (121, B['gun'] + 2), (n, B['gun'] + 2))
    c.settle('gun', 31, 1.3, 2.2, 3.5)
    c.settle('gun', 80, 2.4, 2.0, 3.0)
    c.settle('gun', 121, 1.8, 2.1, 3.4)
    c.settle('w_pitch', 126, 1.2, 1.1, 2.6)
    ride(c)
    c.meta['frames'] = (0, 8, 32, 58, 70, 80, 106, 172)
    c.meta['target'], c.meta['scale'], c.meta['size'] = (0, 1.4, 4.3), 13.5, (235, 235)
    return c


def land():
    """dropped from a carrier: legs reach for the ground, everything telescopes down on its rams, fists steady it, then it
    stands up out of the crouch and sets its feet"""
    n = 96
    c = Clip('land', n, guard=True)
    stand(c)
    t0 = 8                                                # first claw touches
    h0 = 2.75
    f = c.f
    P = Steps(c, (.34, -.34, 8), (.36, .36, 14))
    hL, hR = HEAD['ik_foot_L'], HEAD['ik_foot_R']
    P.step('L', 52, 65, x=hL[0], y=hL[1], yaw=0, lift=.32, clear=.15, strike=4)
    P.step('R', 68, 81, x=hR[0], y=hR[1], yaw=0, lift=.32, clear=.15, strike=4)
    P.write()
    fall_ = lambda t, d: np.where(f < t, h0 * (1 - (.62 * np.clip(f / t, 0, 1) + .38 * np.clip(f / t, 0, 1) ** 2)), 0) * d
    c['Lf_cl'] = c['Lf_cl'] + fall_(t0, 1.)
    c['Rf_cl'] = c['Rf_cl'] + fall_(t0 + 1.2, 1.)
    c['Lf_pitch'] = c['Lf_pitch'] + pchip([0, 5, t0, t0 + 3, n], [17, 13, 5, 0, 0], f)
    c['Rf_pitch'] = c['Rf_pitch'] + pchip([0, 5, t0 + 1, t0 + 4, n], [20, 15, 6, 0, 0], f)
    for S, k in (('L', 0), ('R', 1)):
        c.key([f'{S}f_toe_1', f'{S}f_toe_2', f'{S}f_toe_3'], (0, 14), (5, 10), (t0 + k, -12), (t0 + 4 + k, 5), (20, 0), (n, 0))
        c.key(f'{S}f_hd', (0, -12), (t0 + k, -9), (t0 + 3 + k, 5), (18, 0), (n, 0))
    # pelvis: carried by the fall, then braked by the legs over nine frames
    pz = np.where(f <= t0, h0 * (1 - (.62 * np.clip(f / t0, 0, 1) + .38 * np.clip(f / t0, 0, 1) ** 2)), 0)
    v0 = h0 * 1.38 / t0
    T = 11.
    u = np.clip((f - t0) / T, 0, 1)
    deep = -1.46
    sink = herm(u, 0., -v0 * T, deep, 0.)
    sink = np.where(u < 1, np.maximum(sink, deep * 1.04), deep)
    up = deep * (1 - 0 * f)
    c['pz'] = c['pz'] + pz + np.where(f > t0, np.where(u < 1, sink, pchip([t0 + T, 25, 34, 58, 78, n], [deep, -1.20, -1.26, -.26, -.05, 0], f)), 0)
    c.key('py', (0, -.05), (t0, 0), (17, .16), (34, .12), (62, 0), (n, 0))
    c.key('ppitch', (0, -3), (t0, 1), (18, 19), (34, 15), (62, 2), (n, 0))
    c.key('w_pitch', (0, -6), (t0, -2), (19, 16), (26, 12), (36, 14), (64, 3), (n, 0))
    c.key('w_yaw', (0, 4), (t0, 3), (20, -5), (44, -3), (66, 3), (84, 0), (n, 0))
    c.key('px', (0, 0), (44, 0), (52, -.22), (64, -.14), (69, .20), (80, .10), (n, 0))
    c.key('proll', (0, 1), (12, -1.5), (24, 0), (44, 0), (54, 1.6), (64, 1), (70, -1.7), (80, -.8), (n, 0))
    c.key('w_roll', (0, 0), (46, 0), (55, -1.8), (71, 1.8), (84, 0), (n, 0))
    c.key('n_pitch', (0, 6), (t0, 3), (19, 3), (27, -8), (38, -10), (66, -2), (n, 0))
    c.key('h_pitch', (0, 5), (t0, 2), (20, 6), (29, -9), (40, -7), (66, -2), (n, 0))
    c.key('h_yaw', (0, 0), (40, 0), (48, 10), (58, 8), (66, -10), (76, -7), (86, 0), (n, 0))
    c.key('opt_yaw', (0, 0), (34, 0), (38, 22), (50, 14), (54, -20), (70, -10), (84, 0), (n, 0))
    c.key('jaw', (0, 0), (t0 + 2, 0), (17, 7), (28, 0), (n, 0))
    for S, k in (('L', 1), ('R', 0)):
        c.key(f'{S}a_sw', (0, 16), (t0, 8), (19 + k, 24), (27, 10), (38, 14), (66, 2), (n, 0))
        c.key(f'{S}a_ab', (0, 22), (5, 25), (t0 + 3, 22), (20 + k, 8), (28, 14), (40, 10), (68, 3), (n, 0))
        c.key(f'{S}a_el', (0, 30), (t0, 34), (20 + k, -16), (29, 12), (42, 10), (70, 4), (n, 0))
        c.key(f'{S}a_gr', (0, -.05), (t0, .0), (18, .6), (40, .5), (66, .1), (n, 0))
    c.settle('gun', t0 + 4, 3.4, 2.1, 2.8)
    c.key('t_pitch', (0, -26), (t0, -18), (16, 34), (26, 18), (40, 26), (66, 6), (n, 0))
    c.key('sp', (0, -14), (t0, -6), (18, 12), (30, 0), (n, 0))
    c.settle('pz', 65, -.045, 1.6, 4.0)
    c.settle('pz', 81, -.04, 1.6, 4.6)
    c.meta['frames'] = (0, 6, 9, 13, 19, 34, 58, 96)
    c.meta['target'], c.meta['scale'] = (0, -.2, 5.4), 13.5
    return c


CLIPS = dict(idle=idle, walk=walk, run=run, turn_left=turn, turn_right=lambda: turn('turn_right_90', True), deploy=deploy, aim=aim, fire=fire, stow=stow,
             autogun=autogun, ram=ram, hit=hit, stagger=stagger, fall=fall, rise=rise, death=death, land=land)
