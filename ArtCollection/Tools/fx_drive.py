"""Machines in motion (dev, 25 December): engine, thrust, feet, brakes, landings, the speeder at speed, what goes by; and the finishing blows of the mechs.
Built with snd_kit.py like fx_sounds2.py, nothing recorded. The game bends the loops by the measured speed (DHDriveSound.cpp, drive_sound.json), so every loop is made at the
middle of its range: it must still be itself at 0.6 and at 1.7 times its pitch.
Run: run.ps1 fx_drive.py "[names]"      import: dh_sounds.drive()"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx_sounds2 as two
from snd_kit import *

two.S.clear()
two.LOOPS.clear()
snd, loop, rnd, rotor, oil, ton = two.snd, two.loop, two.rnd, two.rotor, two.oil, two.ton


def spit(s, rate, big=1.2, lo=.06, hi=1.):
    """crackle for a loop: what rings on past the end is laid over the beginning"""
    n = N(s)
    q = shocks(s + .1, rate if np.isscalar(rate) else np.concatenate([rate, rate[:N(s + .1) - n]]), big, lo, hi)
    y = q[:n].copy()
    y[:N(.1)] += q[n:n + N(.1)]
    return y


def wob(k, *parts):
    """a slow uneven movement that closes on itself: (times per loop, how much, phase)"""
    return 1 + sum(a * np.sin(2 * np.pi * m * k + p) for m, a, p in parts)


def ringing(k, s, *parts, drive=0.):
    """tones that fit into the loop a whole number of times: (Hz, loudness)"""
    x = np.zeros(len(k))
    for j, (f, g) in enumerate(parts):
        y = np.sin(2 * np.pi * round(f * s) * k + 1.7 * j)
        x += g * (np.tanh(drive * y) if drive else y)
    return x


# =============================================================================== the mech: loops
@loop
def LoopMechEngine():
    """the heart of the machine: a slow heavy engine and the pump that hangs on it. One hears it standing beside it, and climbing when it walks"""
    s = 8.
    k = np.arange(N(s)) / N(s)
    x = rotor(s, 33., 4, 21, 4.2)
    x = np.tanh(x / np.std(x) * .8) * .75
    x += ringing(k, s, (33, .5), (33.5, .42), (66, .34), (99.25, .22), drive=2.2)
    x += ringing(k, s, (264, .30), (265.5, .24), (529, .15), (1058, .05)) * wob(k, (4, .3, 0), (11, .2, 1))        # the pump
    x += band(noise(s), 180, 1900, ring=True) * .34 * wob(k, (33 * 8, .6, 0))
    return x


@loop
def LoopMechLoad():
    """the same engine with the weight of the whole machine on it: it digs in, gears bite, the turbine climbs out of it"""
    s = 6.
    k = np.arange(N(s)) / N(s)
    x = rotor(s, 66., 4, 22, 2.8) + rotor(s, 67.5, 4, 23, 2.6) * .7
    x = np.tanh(x / np.std(x) * 1.5)
    x += ringing(k, s, (398, .20), (401, .16), (797, .10), (1204, .06), drive=1.8) * wob(k, (5, .25, 0), (17, .2, 2))
    x += band(noise(s), 300, 3200, ring=True) * .26 * wob(k, (66 * 6, .6, 0))
    return x + spit(s, 120, 1.2, .1, 1.2) * .3


@loop
def LoopThrustHigh():
    """the jets at full speed: the roar has torn open, it crackles, and one hard note stands in it"""
    s = 7.
    k = np.arange(N(s)) / N(s)
    a = wob(k, (9, .10, 0), (41, .12, 1), (97, .08, 2))
    x = band(noise(s), 60, 600, ring=True) * 1.1 + band(noise(s), 600, 4200, ring=True) * .85 + band(noise(s), 4200, 12000, ring=True) * .24
    x *= a
    x += ringing(k, s, (58, .5), (58.7, .45), (117, .3), drive=2.4)
    x += ringing(k, s, (690, .16), (694, .13), (1383, .07)) * wob(k, (6, .3, 0), (23, .2, 1))
    return x * .7 + spit(s, 1500 * a, 1.35, .06, 1.2) * .62


@loop
def LoopMechSkid():
    """tons of steel on two soles over sand and stone: it grinds, catches, and grinds again"""
    s = 7.
    n = N(s)
    k = np.arange(n) / n
    j = np.interp(k * 90 % 90, np.arange(91), np.append(p := Dice.g.uniform(0, 1, 90), p[0]))        # how hard it catches, closing on itself
    x = band(noise(s), 45, 260, ring=True) * 1.5 * (.6 + .6 * j)
    x += band(noise(s), 260, 2400, ring=True) * .95 * (.35 + .95 * j ** 2)
    x += band(noise(s), 2400, 9000, ring=True) * .26 * (.4 + .8 * j)
    x += band(spit(s, 700 * (.3 + j), 1.3, .06, .8), 300, 9000) * .8
    for i in range(16):                                                              # a stone under the plate
        y = struck(.5, rnd(340, 1150), .06, 900 + i, 7, .5)
        turn(x, y, rnd(0, s), rnd(.12, .4))
    return x


@loop
def LoopMechJoint():
    """the hips turn: a hydraulic motor under load, oil past the valve"""
    s = 5.
    k = np.arange(N(s)) / N(s)
    x = ringing(k, s, (142, .6), (142.8, .5), (285, .42), (427, .20), (712, .14), drive=2.)
    x *= wob(k, (155, .22, 0), (3, .10, 1), (8, .08, 2))
    x += band(noise(s), 800, 5200, ring=True) * .15 * wob(k, (13, .4, 0), (29, .3, 1))
    return x


# =============================================================================== the mech: once
def jets(s, open_, tau, short=.06):
    """fire from a nozzle: bright, and closing while it settles"""
    t = T(s)
    env = np.minimum(t / .0015, 1) * (np.exp(-t / tau) + .5 * np.exp(-t / short))
    x = moving(band(noise(s), 55, 17000), 500 + open_ * np.exp(-t / (tau * .6))) * env
    return x / (np.std(x[:N(.25)]) * 3), env


@snd(3, 2.1)
def ThrustStart(i):
    """valves open, the air is drawn in, then nozzle after nozzle catches, and the turbine runs up after them. The longest breath is before the bang"""
    s = 2.7
    x = np.zeros(N(s))
    d = .13
    put(x, clack(.12, 1250 + 90 * i, .014, 910 + i, .5), 0, .42)
    put(x, band(noise(d), 260, 6200) * (T(d) / d) ** 2.6, .01, .62)
    for j, (at, g) in enumerate(((.150, 1.), (.188 + .006 * i, .66), (.231, .45))):
        put(x, blast(5.6 - .9 * j), at, 2.4 * g)
        put(x, sub(1.3, 138 + 9 * i + 8 * j, 36, .055, .24, 2.7), at, 1.6 * g)
        put(x, voice(.7, 1580 + 110 * j, 500 + 24 * i, .06, .13, 2.4), at, .62 * g)
    fire, env = jets(s - .15, 9200, .48)
    put(x, fire, .15, 1.2)
    put(x, shocks(s - .15, 2100 * np.clip((T(s - .15) - .06) / .12, 0, 1) * env, 1.25, .06, 1.1), .15, .46)
    d = 1.5                                                                       # the turbine takes the load
    f = 210 + 640 * (1 - np.exp(-T(d) / .42))
    put(x, moving(np.tanh(2.2 * tone(d, f)) + .6 * np.tanh(2.2 * tone(d, f * 1.009, 1)), 500 + 3400 * np.exp(-T(d) / .7)) * np.minimum(T(d) / .18, 1) * np.exp(-T(d) / .55), .20, .24)
    return open_air(gate(press(x, .28, 4.5), .32, .18, 5000), .2)


@snd(2, 1.6)
def ThrustEnd(i):
    """cut off: a knock in the pipe, the turbine falls, the valves close one after the other, heat ticks in the metal"""
    s = 1.7
    x = np.zeros(N(s))
    put(x, blast(3.4), 0, .9)
    put(x, sub(.5, 104, 40, .04, .10), 0, .7)
    fire, _ = jets(.5, 3200, .10, .03)
    put(x, fire, 0, .7)
    d = 1.2
    f = fall(d, 980 + 50 * i, 130, .34)
    put(x, moving(np.tanh(2 * tone(d, f)) + .5 * tone(d, f * 1.51), 2600 * np.exp(-T(d) / .5) + 240) * np.minimum(T(d) / .02, 1) * np.exp(-T(d) / .36), .01, .30)
    put(x, band(noise(.7), 1400, 8000) * dec(.7, .16, .03), .10, .20)
    for j, at in enumerate((.17, .235, .31 + .02 * i)):
        put(x, clack(.2, 760 + 170 * j, .022, 920 + 3 * i + j, .7), at, .44 - .08 * j)
    for j in range(4):
        put(x, struck(.09, rnd(2400, 4400), .012, 930 + j, 5), .6 + .22 * j + rnd(0, .08), .05)
    return gate(x, .3, .14, 5200)


def foot(i, big, note):
    """heel, plate, toe, and then the leg lets its breath go. big: 1 is an ordinary step of an ordinary machine"""
    s = 1.0 + .5 * big
    x = np.zeros(N(s))
    put(x, blast(4.6 + 3.2 * big, 1.1), 0, 1.6 + .6 * big)
    put(x, sub(.5 + .5 * big, (112 - 16 * big) * (1 - .03 * i), 32 - 3 * big, .045 + .02 * big, .10 + .11 * big, 2.8), 0, 1.3 + .5 * big)
    put(x, voice(.4, note * 3.4, note * 1.5 * (1 + .05 * i), .025, .05 + .03 * big, 2.4), .001, 1.05)
    put(x, clack(.5, note * .62 * (1 + .06 * i), .06 + .05 * big, 940 + i, .9), .008, .95)
    put(x, torn(.6, 2900, 190, .05, .06 + .05 * big), .002, .85)                        # the sand gives way
    put(x, clack(.22, note * 1.45, .028, 946 + i, .6), .075 + .02 * big + .006 * i, .36)  # the toe
    put(x, grit(s * .8, .13 + .06 * big, .08 + .05 * big, 1500, 9000, 700 + 500 * big), .02, .26)
    d = .34 + .1 * big
    put(x, band(noise(d), 900, 5200) * np.sin(np.pi * T(d) / d) ** 2, .17 + .03 * i, .085)    # the damper
    put(x, oil(d, 190, 96, .16), .15)
    return x


@snd(4, 2.1)
def MechFoot(i):
    """an ordinary step"""
    return open_air(gate(press(foot(i, .45, 320), .30, 4), .36, .15, 4200, 90), .14, long=1.2, tau=.28)


@snd(4, 2.4)
def MechFootHeavy(i):
    """the step of the heavy ones, and of the others at a run: the ground is heard answering"""
    return open_air(gate(press(foot(i, 1.15, 232), .28, 4.5), .42, .2, 3700, 80), .24, long=1.8, tau=.42)


@snd(2, 2.0)
def MechBrake(i):
    """the heels go in: a thud, then the long grinding pull, the frame groaning against its own weight"""
    s = 1.9
    x = np.zeros(N(s))
    put(x, blast(6.4, 1.1), 0, 1.7)
    put(x, sub(.9, 100, 31, .06, .17, 2.6), 0, 1.3)
    put(x, clack(.5, 186 + 16 * i, .09, 960 + i, 1.2), .01, .6)
    d = 1.25
    t = T(d)
    q = smooth(N(d), 24)
    e = np.minimum(t / .03, 1) * np.exp(-t / .46)
    put(x, moving(band(noise(d), 60, 9000), 480 + 3200 * np.exp(-t / .38)) * e * (.35 + .9 * q ** 2), .015, 1.5)
    put(x, sat(tone(d, fall(d, 214 + 12 * i, 92, .42) * (1 + .05 * q)) + .5 * tone(d, fall(d, 640, 262, .42) * (1 + .04 * q)), 1.8) * e * (.3 + .7 * q), .03, .42)
    put(x, shocks(d, 900 * e, 1.2, .06, .8), .02, .34)
    put(x, oil(.8, 330, 120, .45), .04)
    return open_air(gate(press(x, .3, 4), .34, .16, 4600), .16)


@snd(2, 1.8)
def MechHalt(i):
    """it stands: the weight comes forward once more and is caught, pressure let off, something swings and is still"""
    s = 1.5
    x = np.zeros(N(s))
    put(x, sub(.5, 88, 36, .05, .11, 2.4), 0, .6)
    put(x, clack(.5, 262 + 20 * i, .07, 970 + i, .7), 0, 1.3)
    put(x, clack(.25, 610 + 40 * i, .03, 974 + i, .6), .11, .8)
    put(x, oil(.55, 260, 74, .5), .03)
    put(x, band(noise(.8), 1300, 9000) * dec(.8, .17, .02), .16, .30)
    for j in range(3):
        put(x, struck(.14, rnd(1200, 2600), .022, 980 + 4 * i + j, 6), .22 + .13 * j + rnd(0, .03), .10 - .025 * j)
    return gate(x, .3, .14, 5000)


def land(i, big):
    """both legs, a tenth of a second apart, then the body goes down into them. big: 0 a hop, 1 out of the sky"""
    s = 1.5 + 1.7 * big
    x = np.zeros(N(s))
    for at, g in ((0., 1.), (.052 - .03 * big + .01 * i, .7)):
        put(x, blast(6. + 6.5 * big, 1.1), at, (1.8 + .9 * big) * g)
        put(x, sub(.9 + 1.4 * big, 106 - 18 * big, 32 - 9 * big, .06 + .04 * big, .15 + .26 * big, 2.9), at, (1.5 + .7 * big) * g)
        put(x, clack(.7 + .6 * big, (190 - 74 * big) * (1 + .07 * i), .10 + .18 * big, 990 + i, 1.4), at + .006, .7 * g)
    put(x, voice(.9, 820, 300 - 60 * big + 9 * i, .035, .10 + .10 * big, 2.5), .001, .72)
    put(x, torn(.7 + 1.1 * big, 3400, 170, .08 + .05 * big, .10 + .13 * big), .002, 1.2)
    put(x, oil(.6 + .3 * big, 420, 84, .5 + .3 * big), .03)                             # the knees take it
    put(x, clack(.5, 300, .08, 996 + i, .8), .17 + .09 * big, .30 + .2 * big)            # and reach the end of their travel
    put(x, band(noise(.7), 1300, 8500) * dec(.7, .16, .03), .30 + .16 * big, .13 + .1 * big)
    put(x, grit(s * .85, .24 + .26 * big, .16 + .2 * big, 1500, 9500, 800 + 700 * big), .04, .24 + .12 * big)
    for j in range(3 + int(5 * big)):
        put(x, struck(.16, rnd(900, 3000), .03, 1000 + 7 * i + j, 6), .10 + .55 * rnd(0, 1), rnd(.04, .11))
    return open_air(gate(press(x, .28, 4.8), .4, .16 + .1 * big, 3900, 80), .16 + .16 * big, long=1.4 + 1.6 * big, tau=.3 + .4 * big)


@snd(2, 2.1)
def LandSoft(i):
    return land(i, .05)


@snd(3, 2.4)
def LandFull(i):
    return land(i, .5)


@snd(2, 2.7)
def LandCrash(i):
    return land(i, 1.)


# =============================================================================== the speeder at speed
@loop
def LoopSkimTop():
    """beyond what it was built for: both radials howl on one high note and the blowers sing over them"""
    s = 6.
    k = np.arange(N(s)) / N(s)
    x = rotor(s, 172., 5, 31, 1.0) + rotor(s, 174.5, 5, 32, .95) * .9
    x = np.tanh(x / np.std(x) * 1.7)
    x += ringing(k, s, (1548, .17), (1556, .14), (2322, .08), (3101, .05)) * wob(k, (4, .25, 0), (31, .2, 1))
    x += band(noise(s), 1100, 9000, ring=True) * .26 * wob(k, (172, .35, 0))
    return x + spit(s, 420, 1.3, .06, .7) * .42


@loop
def LoopCushion():
    """what it rides on: air pressed under four skates, fluttering at the edge, sand running along the ground"""
    s = 6.
    k = np.arange(N(s)) / N(s)
    a = wob(k, (17 * 6, .34, 0), (23 * 6, .22, 1), (5, .12, 2))
    x = ringing(k, s, (47, .5), (47.8, .42), (94.5, .30), (141, .16), drive=1.8)
    x += band(noise(s), 70, 620, ring=True) * 1.1 * a + band(noise(s), 620, 3600, ring=True) * .34 * a ** 2
    return x + band(spit(s, 1500 * a, 1., .03, .14), 2600, 13000) * .32


@loop
def LoopAirBrake():
    """flaps out into the wind: it tears at them, and they shake"""
    s = 6.
    k = np.arange(N(s)) / N(s)
    a = np.clip(wob(k, (29 * 6, .55, 0), (37 * 6, .3, 1), (7, .2, 2)), 0, None)
    x = band(noise(s), 110, 900, ring=True) * 1.2 * a + band(noise(s), 900, 6000, ring=True) * .6 * a ** 1.5
    x += ringing(k, s, (236, .22), (239, .18), (471, .10), drive=2.) * a
    for i in range(30):                                                              # the hinges
        turn(x, struck(.1, 1500 + 90 * (i % 4), .012, 1020 + i % 4, 6), (i + .5 * (i % 3)) * s / 31, .16)
    return x


@loop
def LoopRushHigh():
    """the air when it no longer lets one through: a tearing over the shield, higher and closer than the wind"""
    s = 8.
    k = np.arange(N(s)) / N(s)
    a = np.clip(wob(k, (6, .18, 0), (19, .16, 1), (61, .18, 2), (173, .14, 3)), 0, None)
    x = band(noise(s), 380, 2600, ring=True) * .9 * a + band(noise(s), 2600, 10000, ring=True) * .42 * a ** 2 + band(noise(s), 40, 160, ring=True) * .8 * a
    return x + band(spit(s, 900 * a, 1., .03, .12), 2600, 14000) * .45


@snd(2, 1.7)
def SkimBrake(i):
    """flaps out, blades turned against the wind: two knocks and a wall of air"""
    s = 1.3
    x = np.zeros(N(s))
    put(x, clack(.2, 840 + 60 * i, .022, 1030 + i, .8), 0, .7)
    put(x, clack(.2, 690 + 60 * i, .026, 1033 + i, .9), .045, .7)
    d = 1.1
    t = T(d)
    e = np.minimum(t / .05, 1) * np.exp(-t / .30)
    put(x, moving(band(noise(d), 90, 11000), 500 + 5200 * np.exp(-t / .22)) * e * (1 + .4 * np.sin(2 * np.pi * np.cumsum(fall(d, 46, 17, .4)) / R)), .04, 1.6)
    f = fall(d, 360 + 20 * i, 118, .28)
    put(x, moving(np.tanh(2.6 * tone(d, f)) + .7 * np.tanh(2.6 * tone(d, f * 1.013, 1)), 500 + 2600 * np.exp(-t / .3)) * e, .05, .55)
    put(x, sub(.5, 118, 48, .05, .12), .05, .6)
    return gate(press(x, .3, 4), .3, .13, 5600)


@snd(3, 1.9)
def SkimDip(i):
    """a crest and down into the trough: the cushion is pressed flat, the dampers strike, sand goes up on both sides"""
    s = 1.2
    x = np.zeros(N(s))
    put(x, blast(7., 1.1), 0, 1.1)
    put(x, sub(.7, 96 - 5 * i, 40, .06, .13, 2.4), 0, 1.3)
    put(x, band(noise(.4), 90, 1300) * dec(.4, .07, .006), 0, 1.4)
    put(x, clack(.3, 430 + 45 * i, .035, 1040 + i, .8), .018, .5)
    put(x, clack(.25, 620 + 45 * i, .03, 1044 + i, .5), .07, .26)
    put(x, grit(1.1, .16, .12, 1800, 11000, 1700), .01, .34)
    return gate(press(x, .3, 4), .3, .13, 4600)


@snd(4, 1.5)
def RushPast(i):
    """a rock, a wall, a post, gone: the air is pressed together and let go. Half of it is already behind when it is loudest"""
    s = .62
    t = T(s)
    c = .17 + .008 * i
    a = np.where(t < c, np.exp(-((t - c) / .070) ** 2), np.exp(-(t - c) / .095))
    hz = 5600 - 4500 / (1 + np.exp(-(t - c) / .028))
    x = moving(band(noise(s), 130, 13000), hz) * a * 1.4
    x += band(noise(s), 40, 230) * np.exp(-((t - c - .02) / .07) ** 2) * 1.6
    x += moving(np.tanh(2 * tone(s, 190 - 80 / (1 + np.exp(-(t - c) / .03)) + 12 * i)), 900) * a * .22
    return x


@snd(3, 1.8)
def MachinePast(i):
    """another machine, close by, at speed: it comes with all its engines and drags the air along behind it"""
    s = 1.7
    t = T(s)
    c = .55 + .03 * i
    a = np.where(t < c, np.exp(-((t - c) / .22) ** 2), np.exp(-(t - c) / .30))
    bend = 1.22 - .42 / (1 + np.exp(-(t - c) / .07))
    y = sum(g * np.tanh(2.6 * tone(s, (92 + 6 * i) * q * bend, q)) for q, g in ((1, .5), (1.013, .45), (2.01, .32), (3.02, .2), (6.05, .10)))
    x = moving(y, 500 + 4200 * a) * a * .8
    x += moving(band(noise(s), 60, 13000), 6200 * bend ** 3 * a + 300) * a * 3.2
    x += band(noise(s), 32, 150) * np.exp(-((t - c - .06) / .16) ** 2) * 1.5
    return gate(press(x, .32, 3), .25, .14, 5200)


# =============================================================================== the end of a mech (DHMechExecution), and each push of a clash
@snd(2, 2.4)
def ExeShove(i):
    """first beat: the whole machine behind one shoulder. Broad, dark, and something in the other one tears"""
    s = 1.5
    x = ton(s, 126 * (1, 1.1)[i], .12, 1050 + 3 * i, 1.6)
    put(x, voice(.6, 560, 214 + 12 * i, .04, .12, 2.6), .001, .8)
    d = .32
    put(x, band(noise(d), 240, 3000) * (.3 + .7 * smooth(N(d), 70) ** 2) * dec(d, .12, .008), .03, .95)
    for j in range(4):
        put(x, clack(.14, rnd(900, 2100), .018, 1056 + 5 * i + j, .4), .05 + .05 * j + rnd(0, .02), rnd(.2, .42))
    put(x, oil(.5, 380, 110, .5), .10)
    return open_air(gate(press(x, .29, 4.8), .45, .17, 4600), .16)


def through(s, i, note):
    """a breath of nothing, then into the hull and out behind: the blow, the plate giving, the long tear, what lies inside"""
    x = ton(s, note, .22, 1070 + 3 * i, 1.7)
    put(x, sub(1.4, 78, 25, .10, .34, 2.6), .004, .9)
    d = .46
    t = T(d)
    put(x, band(noise(d), 380, 6800) * (.25 + .75 * smooth(N(d), 90) ** 2) * dec(d, .19, .012), .028, 1.05)
    put(x, sat(tone(d, fall(d, 910, 250, .15) * (1 + .05 * tone(d, 31))), 2.4) * dec(d, .16, .02), .035, .40)
    put(x, shocks(1.0, 1500 * np.exp(-T(1.0) / .26), 1.15, .04, .45), .04, .34)          # current that finds a new way
    return x


@snd(2, 2.5)
def ExeBlade(i):
    """second beat with a sword: the ring is choked at once, because the blade is held by what it went into"""
    s = 2.4
    x = through(s, i, 154 * (1, 1.08)[i])
    put(x, crack(.3), 0, .9)
    put(x, struck(s, 1240 * (1, 1.09)[i], .11, 1080 + i, 12, .7), 0, .75)
    put(x, struck(s, 415 * (1, 1.09)[i], .30, 1083 + i, 10, .55), .05, .30)
    return open_air(gate(press(x, .28, 5), .55, .22, 6200), .28)


@snd(2, 2.6)
def ExeFist(i):
    """second beat with a hand, a claw, a ram: no ring at all, all weight, plates bending inwards"""
    s = 2.3
    x = through(s, i, 104 * (1, 1.1)[i])
    put(x, voice(.8, 480, 176 + 12 * i, .05, .16, 2.8), .001, .95)
    put(x, clack(.8, 148, .16, 1090 + i, 1.6), .06, .6)
    return open_air(gate(press(x, .28, 5), .55, .22, 4400), .28)


@snd(2, 2.3)
def ExeRam(i):
    """the Tollkeeper's piston: valve, a short stroke, and the end of the cylinder. The hull rings like a drum with a hole in it"""
    s = 2.1
    x = np.zeros(N(s))
    d = .07
    put(x, oil(d + .05, 420, 900, .9), 0)
    put(x, clack(.2, 880 + 60 * i, .02, 1140 + i, .8), 0, .5)
    put(x, through(s - d, i + 4, 132 * (1, 1.09)[i]), d)
    put(x, clack(.7, 236, .10, 1143 + i, 1.5), d + .004, .9)
    put(x, band(noise(.6), 1100, 8000) * dec(.6, .12, .015), d + .10, .26)                 # the cylinder empties
    return open_air(gate(press(x, .28, 5), .5, .18, 5200), .24)


@snd(2, 2.4)
def ExeScythe(i):
    """the Thresher's long blade bites in and is drawn through: thinner than the sword, and longer on its way"""
    s = 2.4
    x = through(s, i + 7, 182 * (1, 1.08)[i])
    d = .60
    t = T(d)
    put(x, band(noise(d), 1700, 10500) * (.35 + .65 * smooth(N(d), 120) ** 2) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .8 * (.6 + .4 * tone(d, 64 + 80 * t)), .02, .80)
    put(x, struck(s, 1720 * (1, 1.07)[i], .16, 1150 + i, 11, .66), 0, .60)
    put(x, sat(tone(d, 1180 - 520 * t / d + 90 * smooth(N(d), 34)), 2.) * dec(d, .26, .03), .03, .20)
    return open_air(gate(press(x, .28, 5), .5, .2, 7000), .26)


@snd(2, 1.7)
def ExeSag(i):
    """from the blow on: the engine falls through all its notes, relays drop, knees give, and 1.1 seconds later it goes. It has to be over by then"""
    s = 1.3
    x = np.zeros(N(s))
    d = 1.08
    t = T(d)
    f = fall(d, 215, 24, .34)
    low = np.tanh(2.6 * tone(d, f)) + .8 * np.tanh(2.6 * tone(d, f * 1.017, 1)) + .4 * np.tanh(2.6 * tone(d, f * 3.02, 2))
    put(x, moving(low, 240 + 2600 * np.exp(-t / .3)) * np.minimum(t / .06, 1) * np.minimum((d - t) / .15, 1) * (.55 + .45 * smooth(N(d), 17)), 0, .62)
    put(x, tone(d, fall(d, 1900, 160, .28)) * dec(d, .30, .05), 0, .14)
    for j, at in enumerate((.16, .30, .39, .56, .70)):                               # relays, one circuit after another
        put(x, clack(.12, 1350 - 130 * j + 60 * i, .014, 1100 + j, .5), at, .34)
        put(x, shocks(.09, 2600 * np.exp(-T(.09) / .02), 1., .03, .3), at + .004, .30)
    put(x, oil(.72, 250, 46, .7), .16)
    put(x, sat(tone(.65, 118 + 30 * smooth(N(.65), 9)) + .6 * tone(.65, 263 + 50 * smooth(N(.65), 9)), 1.8) * np.sin(np.pi * T(.65) / .65) ** 1.5 * (.3 + .7 * smooth(N(.65), 30)), .22, .34)
    put(x, sub(.4, 84, 33, .06, .12, 2.6), .86, .8)                                   # it is on its knees
    put(x, clack(.4, 170, .08, 1108 + i, 1.2), .87, .6)
    return press(x, .32, 3.5)

@snd(4, 1.6)
def ExePlate(i):
    """a plate as large as a door falls into the sand, rocks, and lies"""
    s = 1.1
    x = np.zeros(N(s))
    f = 300 * (1, 1.22, .86, 1.45)[i]
    for at, g in ((0., 1.), (.17 + .03 * i, .42), (.27 + .04 * i, .22), (.335 + .045 * i, .12)):
        put(x, struck(.7, f, .085, 1110 + i, 13, .6), at, .8 * g)
        put(x, sub(.25, 168, 70, .02, .05, 2.), at, .8 * g)
        put(x, torn(.25, 3200, 420, .03, .035), at, .6 * g)
    return gate(x, .25, .11, 5200)


@snd(2, 2.5)
def ExeBlow(i):
    """what is left in it goes up: low and short, inside the hull more than outside, and scrap coming down"""
    x = two.burst(1.9, 5.2 + .5 * i, 96, 29, .24, .20, 170, 620, .24, ((.2, .42), (.46, .26)), 2.2, .5, .4)
    for j in range(7):
        put(x, struck(.22, rnd(420, 1900), .04, 1120 + 8 * i + j, 7, .55), .30 + 1.1 * rnd(0, 1) ** 1.2, rnd(.05, .13))
    return x


@snd(2, 2.1)
def ExeTwist(i):
    """a hull wrenched round in a steel grip: it holds, slips, holds again, each time further, until something in it breaks"""
    s = 1.05
    x = np.zeros(N(s))
    d = .82
    t = T(d)
    q = np.zeros(N(d))                                                                # how it holds and slips: slow teeth that come quicker
    for j, at in enumerate((0., .17, .32, .45, .56, .65, .73)):
        k = N(at)
        e = np.exp(-T(d - at) / .055)
        q[k:k + len(e)] = np.maximum(q[k:k + len(e)], e[:len(q) - k] * (.55 + .075 * j))
        put(x, clack(.3, (212 + 15 * j) * (1, 1.08)[i], .045, 1160 + 9 * i + j, 1.1), at, .55 + .07 * j)
        put(x, sub(.3, 96 + 3 * j, 41, .03, .06, 2.4), at, .16 + .04 * j)
    low = sat(tone(d, 74 + 26 * t / d + 9 * q) + .7 * tone(d, 149 + 55 * t / d + 20 * q, 1) + .35 * tone(d, 402 + 170 * t / d + 60 * q, 2), 2.2)
    put(x, low * (.22 + .78 * q) * np.minimum(t / .03, 1) * np.minimum((d - t) / .05, 1), 0, .34)       # the hull groans
    put(x, band(noise(d), 170, 2600) * (.12 + .88 * q ** 1.5) * np.minimum((d - t) / .05, 1), 0, 2.3)    # plate on plate
    put(x, band(noise(d), 2600, 8000) * q ** 3, 0, .7)
    put(x, blast(4.2), .80, 1.1)                                                       # and gives
    put(x, clack(.25, 330 * (1, 1.08)[i], .05, 1178 + i, 1.2), .80, .8)
    put(x, sub(.25, 112, 38, .04, .08, 2.6), .80, .9)
    return gate(press(x, .30, 4), .3, .1, 5200)


@snd(2, 2.1)
def ExeYank(i):
    """torn back out: a hard scrape that runs up and is suddenly free, then what it loosened falls about inside"""
    s = .95
    x = np.zeros(N(s))
    d = .27
    t = T(d)
    put(x, clack(.2, 380 * (1, 1.1)[i], .03, 1185 + i, 1.1), 0, .6)
    rasp = .45 + .55 * np.abs(tone(d, 58 + 130 * t / d))                                # the edge jumps along the hole
    put(x, moving(band(noise(d), 260, 11000), 1600 + 6200 * t / d) * rasp * np.minimum(t / .012, 1), .004, 1.25)
    put(x, sat(tone(d, 520 + 820 * (t / d) ** 1.6 + 70 * smooth(N(d), 40)) + .6 * tone(d, 1210 + 1500 * (t / d) ** 1.6), 2.2) * rasp * np.minimum(t / .02, 1), .004, .42)
    put(x, blast(4.6), d, 1.1)                                                         # free
    put(x, sub(.4, 118, 40, .04, .09, 2.6), d, 1.0)
    put(x, struck(.6, 930 * (1, 1.09)[i], .07, 1190 + i, 11, .6), d, .55)
    for j in range(6):
        put(x, clack(.16, rnd(420, 1700), .022, 1194 + 8 * i + j, .5), d + .06 + .06 * j + rnd(0, .03), rnd(.16, .36) * (1 - .1 * j))
    return gate(press(x, .30, 4), .28, .09, 6200)


@snd(5, 1.5, tail=.004)
def ClashTick(i):
    """one push in the lock: edge jumps on edge by a hand's breadth. Up to ten in a second, so it is dry, small and over at once"""
    s = .16
    x = np.zeros(N(s))
    f = 640 * (1, 1.10, .92, 1.19, 1.05)[i]
    put(x, crack(.2), 0, .5)
    put(x, struck(s, f, .022, 1130 + i, 12, .62), 0, .9)
    put(x, sub(.12, 170, 74, .012, .024, 2.), 0, .75)
    d = .06
    put(x, band(noise(d), 1500, 8000) * np.sin(np.pi * T(d) / d) * (.5 + .5 * tone(d, 150 + 14 * i)), .008, .40)
    return x

if __name__ == '__main__':
    two.make(set(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else None)
