"""The second generation of sounds: guns, blasts, where shots land, takeoff, the speeder, takedowns. Built with snd_kit.py, nothing recorded.
Rule, measured on what dev named as the ideal (Fire Force): quiet before the hit; the hit itself mostly under 150 Hz; the crackle comes a fifth of a second AFTER it and goes on.
On top of it what was measured on Dragon's Heaven itself: every hit has ONE clear metallic note between 400 and 2500 Hz, struck, dry, gone in a fifth of a second (voice()); tape, and rooms that are cut off.
Run: run.ps1 fx_sounds2.py "[names]"   writes ArtCollection/FX/Sounds/SW_DH_*.wav (mono, 48 kHz, 16 bit). Several takes of one sound: X, X_2, X_3 ...; X_Far is what is left of it a long way off."""
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from snd_kit import *

OUT = os.path.join(os.path.dirname(HERE), 'FX', 'Sounds')
S, LOOPS = {}, set()


def snd(takes=1, k=1.5, **fin):
    def deco(f):
        for i in range(takes):
            S[f.__name__ + ('_%d' % (i + 1) if i else '')] = (f, i, k, fin)
        return f
    return deco


def loop(f):
    LOOPS.add(f.__name__)
    S[f.__name__] = (f, 0, 0, {})
    return f


def rnd(a, b):
    return Dice.g.uniform(a, b)


# =============================================================================== guns in the hand
@snd(3, 1.9)
def FootPistol(i):
    """the signal pistol: one fat cartridge. A slap in the chest, the flare hissing away"""
    s = 1.5
    x = np.zeros(N(s))
    put(x, blast(1.15), 0, 2.3)
    put(x, sub(.5, 205 + 12 * i, 52, .028, .085), 0, 1.25)
    put(x, voice(.5, 1500, 690 + 25 * i, .03, .085), .001, .75)
    put(x, torn(.6, 9500, 330, .035, .055), .0005, 1.0)
    put(x, struck(.35, 1130 + 60 * i, .05, 8 + i), .004, .12)
    put(x, band(noise(.9), 1500, 8500) * dec(.9, .20, .05) * smooth(N(.9), 70), .05, .16)
    put(x, shocks(.9, 260 * np.exp(-T(.9) / .25), 1., .04, .3), .10, .16)
    x = gate(press(x, .32, 4), .55, .17)
    put(x, clack(.25, 1500, .03, 60 + i, .25), .20, .10)
    return open_air(x, .20)


@snd(3, 2.1)
def FootGun(i):
    """the dust gun: scrap iron from a wide barrel. The widest, dirtiest hand gun there is"""
    s = 1.7
    x = np.zeros(N(s))
    put(x, blast(2.0), 0, 2.3)
    put(x, blast(1.3), .0021, 1.1)
    put(x, sub(.7, 160 + 9 * i, 40, .036, .13, 2.2), 0, 1.6)
    put(x, voice(.5, 980, 410 + 14 * i, .035, .10, 2.4), .001, .85)
    put(x, torn(.9, 7000, 210, .055, .095), .001, 1.3)
    put(x, shocks(.5, 2600 * np.exp(-T(.5) / .05), 1., .04, .4), .004, .32)
    put(x, struck(.4, 610 + 40 * i, .06, 18 + i), .003, .14)
    put(x, shocks(1.1, 420 * np.exp(-((T(1.1) - .16) / .18) ** 2), 1.1, .05, .6), .06, .24)
    x = gate(press(x, .30, 4.5), .62, .21, 5200)
    return open_air(x, .24)


@snd(5, 1.8)
def FootRepeater(i):
    """fourteen of these in a second and a half: short, hard, each one a little different, and the bolt is heard"""
    s = .75
    x = np.zeros(N(s))
    put(x, crack(.16), 0, .8)
    put(x, blast(.72 * rnd(.93, 1.08)), .0008, 2.2)
    put(x, sub(.28, 235 * rnd(.95, 1.05), 66, .017, .05, 1.9), 0, 1.35)
    put(x, voice(.22, 2100, 1040 * rnd(.97, 1.03), .012, .034), .0006, .70)
    put(x, torn(.35, 12000, 420, .020, .032), .0006, .95)
    put(x, clack(.16, 1750 * rnd(.94, 1.06), .020, 30 + i, .5), .034, .26)
    put(x, clack(.12, 2350 * rnd(.94, 1.06), .014, 40 + i, .3), .068, .15)
    x = gate(press(x, .32, 4), .42, .095, 7500)
    return open_air(x, .13, long=1.2, tau=.25)


@snd(2, 1.2, top=2600)
def FootFar(i):
    """a hand gun three streets away: the crack is lost, a flat clap and its answers are left"""
    x = np.zeros(N(.7))
    put(x, band(blast(1.8), 60, 1700), 0, 2.)
    put(x, band(torn(.5, 1800, 200, .05, .06), 90, 1600), .003, .7)
    put(x, sub(.4, 120, 55, .03, .07), .002, .7)
    return open_air(x, .75, ((.17 + .03 * i, .7), (.36, .5), (.66, .32), (.98, .2)), 2.6, 1500, .55)


# =============================================================================== the arsenal of the gunsmith (weapons.json): each has its own note, so one knows it blind
@snd(4, 1.6)
def FootCourier(i):
    """the light pistol: a snap, dry and small, the slide right behind it"""
    s = .6
    x = np.zeros(N(s))
    put(x, crack(.13), 0, .7)
    put(x, blast(.52 * rnd(.94, 1.06)), .0006, 2.0)
    put(x, sub(.2, 265 * rnd(.96, 1.04), 84, .013, .036, 1.7), 0, 1.0)
    put(x, voice(.2, 2700, 1480 * rnd(.97, 1.03), .010, .030), .0005, .62)
    put(x, torn(.25, 13000, 620, .014, .024), .0005, .8)
    put(x, clack(.12, 2600 * rnd(.95, 1.05), .012, 70 + i, .3), .040, .30)
    x = gate(press(x, .32, 3.5), .36, .08, 8000)
    return open_air(x, .11, long=1., tau=.2)


@snd(3, 2.1)
def FootMarshal(i):
    """the revolver: hard and round, a bell in it, and long enough to be respected"""
    s = 1.4
    x = np.zeros(N(s))
    put(x, crack(.2), 0, .9)
    put(x, blast(1.25), .0007, 2.4)
    put(x, sub(.55, 190 + 8 * i, 47, .030, .10, 2.), 0, 1.45)
    put(x, voice(.6, 1750, 820 + 20 * i, .022, .11, 2.1), .0008, .90)
    put(x, torn(.6, 10500, 300, .034, .06), .0006, 1.05)
    put(x, struck(.55, 820 + 20 * i, .10, 82 + i), .003, .16)
    x = gate(press(x, .31, 4.5), .55, .19, 6500)
    return open_air(x, .22)


@snd(3, 2.4)
def FootDromedary(i):
    """four chambers, each as thick as a thumb: a door slammed by a giant. The air comes back after it"""
    s = 2.1
    x = np.zeros(N(s))
    put(x, crack(.26), 0, .9)
    put(x, blast(2.3), .0007, 2.5)
    put(x, blast(1.5), .0034, 1.2)
    put(x, sub(.95, 150 + 6 * i, 34, .042, .20, 2.6), 0, 1.9)
    put(x, voice(.7, 1150, 520 + 12 * i, .034, .14, 2.6), .001, .95)
    put(x, torn(1.0, 8200, 180, .060, .11), .0008, 1.35)
    put(x, struck(.6, 520 + 12 * i, .12, 92 + i), .004, .15)
    put(x, shocks(1.2, 480 * np.exp(-((T(1.2) - .2) / .18) ** 2), 1.1, .05, .6), .05, .22)
    x = gate(press(x, .29, 5), .66, .24, 5200)
    return open_air(x, .30)


@snd(3, 2.2)
def FootSweeper(i):
    """the pump gun: wide and flat, the shot tears the air open. The pump is a sound of its own (GunPump)"""
    s = 1.5
    x = np.zeros(N(s))
    put(x, blast(1.7), 0, 2.4)
    put(x, sub(.65, 172 + 8 * i, 43, .032, .12, 2.2), 0, 1.6)
    put(x, voice(.45, 1250, 600 + 16 * i, .026, .075, 2.3), .001, .72)
    put(x, torn(.8, 11500, 260, .048, .085), .0006, 1.4)
    put(x, shocks(.4, 3400 * np.exp(-T(.4) / .04), .9, .03, .3), .003, .30)
    x = gate(press(x, .30, 4.5), .60, .20, 6200)
    return open_air(x, .23)


@snd(3, 1.9)
def FootLongreach(i):
    """the long rifle: the whip first, the boom under it, and then the valley gives it back"""
    s = 1.8
    x = np.zeros(N(s))
    put(x, crack(.17), 0, 1.5)
    put(x, blast(.95), .0011, 2.2)
    put(x, sub(.5, 215 + 8 * i, 50, .024, .09, 2.), .0005, 1.3)
    put(x, voice(.5, 3100, 1240 + 30 * i, .016, .085, 2.), .0006, .82)
    put(x, torn(.6, 15000, 380, .026, .05), .0004, 1.15)
    x = gate(press(x, .31, 4), .46, .15, 8000)
    return open_air(x, .42, ((.19, .55), (.41 + .02 * i, .42), (.78, .26), (1.15, .15)), 2.4, 3200, .5)


@snd(5, 1.9)
def FootLevy(i):
    """the garrison's automatic: deeper than the repeater and square, one beats time with it"""
    s = .8
    x = np.zeros(N(s))
    put(x, crack(.17), 0, .85)
    put(x, blast(.9 * rnd(.94, 1.07)), .0008, 2.3)
    put(x, sub(.32, 205 * rnd(.96, 1.04), 56, .020, .060, 2.), 0, 1.5)
    put(x, voice(.24, 1650, 760 * rnd(.97, 1.03), .014, .040, 2.), .0006, .74)
    put(x, torn(.4, 10500, 340, .024, .036), .0006, 1.0)
    put(x, clack(.16, 1180 * rnd(.95, 1.05), .022, 100 + i, .6), .038, .28)
    x = gate(press(x, .31, 4.2), .45, .10, 6800)
    return open_air(x, .14, long=1.2, tau=.25)


# ------------------------------------------------------------------------------- the hands at the gun. Played by the marks of the clips: snd_GunPump, snd_RoundIn, ...
def works(s, *what):
    """steel parts one after the other: (when, note, how long it rings, which, weight, loudness)"""
    x = np.zeros(N(s))
    for at, f, tau, sd, thud, g in what:
        put(x, clack(min(s - at, .3), f, tau, sd, thud), at, g)
    return x


def slid(s, lo, hi, g=.3):
    """steel on oiled steel"""
    t = T(s) / s
    return moving(band(noise(s), 500, 12000), lo + (hi - lo) * t) * np.sin(np.pi * np.clip(t, 0, 1)) ** .7 * (.6 + .4 * smooth(N(s), 160)) * g


@snd(1, 1.5)
def BarrelOpen(i):
    x = works(.45, (0, 1350, .018, 501, .5, .8), (.10, 700, .035, 502, .9, .7))
    put(x, slid(.09, 1400, 2600), .015)
    return x


@snd(1, 1.7)
def BarrelShut(i):
    x = works(.45, (.05, 820, .040, 503, 1.1, 1.), (.062, 1720, .020, 504, .3, .5))
    put(x, slid(.05, 2400, 1500), 0)
    return x


@snd(3, 1.2)
def ShellOut(i):
    """an empty case: it leaves, and is heard on the ground"""
    x = np.zeros(N(.9))
    put(x, struck(.2, 2500 + 160 * i, .035, 510 + i), 0, .5)
    for k, (at, g) in enumerate(((.34, 1.), (.45 + .01 * i, .5), (.52 + .012 * i, .28), (.565 + .012 * i, .15))):
        put(x, struck(.28, 3300 + 210 * i + 40 * k, .055, 520 + i), at, .55 * g)
    return x


@snd(3, 1.5)
def RoundIn(i):
    """one cartridge pushed home with the thumb"""
    x = works(.32, (.045, 1500 + 70 * i, .012, 530 + i, .8, .9), (.085, 2300 + 90 * i, .010, 534 + i, .2, .35))
    put(x, slid(.05, 1700, 3000, .35), 0)
    return x


@snd(1, 1.5)
def MagOut(i):
    x = works(.4, (0, 2050, .012, 540, .3, .6), (.075, 930, .024, 541, .7, .7))
    put(x, slid(.09, 2700, 1300, .4), .010)
    return x


@snd(1, 1.7)
def MagIn(i):
    x = works(.4, (.055, 760, .026, 542, 1.2, 1.), (.070, 1850, .014, 543, .2, .55))
    put(x, slid(.055, 1300, 2600, .4), 0)
    return x


@snd(1, 1.7)
def GunBolt(i):
    """drawn back, let go"""
    x = works(.5, (0, 1250, .016, 550, .5, .7), (.165, 1020, .030, 551, 1., 1.), (.178, 2100, .016, 552, .2, .5))
    put(x, slid(.11, 1500, 3200, .4), .012)
    put(x, slid(.035, 3600, 1700, .4), .130)
    return x


@snd(2, 1.9)
def GunPump(i):
    """back and forth: the sound that clears a room without a shot"""
    x = works(.62, (.0, 900, .018, 560, .7, .5), (.105, 620 + 20 * i, .034, 561, 1.2, 1.), (.265, 760 + 20 * i, .036, 562, 1.2, 1.), (.278, 1650, .018, 563, .3, .5))
    put(x, slid(.10, 900, 2300, .55), .008)
    put(x, slid(.09, 2300, 1000, .55), .180)
    return x


@snd(1, 1.4)
def DrumOut(i):
    x = works(.4, (0, 1700, .014, 570, .4, .7), (.07, 1150, .050, 571, .6, .7))
    return x


@snd(1, 1.6)
def DrumShut(i):
    return works(.4, (0, 980, .040, 572, .9, 1.), (.013, 2250, .020, 573, .2, .5))


@snd(2, 1.2)
def DrumTurn(i):
    """spun with the thumb, it runs out"""
    x = np.zeros(N(.75))
    at = 0.
    for k in range(13):
        put(x, clack(.05, 2700 + 60 * (k % 3) + 80 * i, .006, 580 + k % 3, .15), at, .55 * (1 - k / 16))
        at += .022 * 1.105 ** k
    return x


@snd(1, 1.6)
def ClipIn(i):
    """eight at once, pressed down against the spring"""
    x = np.zeros(N(.5))
    for k in range(6):
        put(x, clack(.06, 1900 + 70 * k, .008, 590 + k, .4), .018 * k, .35)
    put(x, clack(.25, 880, .030, 597, 1.1), .125, 1.)
    put(x, clack(.2, 2400, .016, 598, .2), .205, .4)
    return x


@snd(1, 1.3)
def GunCock(i):
    return works(.25, (0, 1950, .008, 600, .3, .5), (.045, 1380, .014, 601, .5, .9))


@snd(1, 1.2)
def GunEmpty(i):
    """the hammer falls on nothing"""
    return works(.2, (0, 1620, .010, 602, .5, 1.))


@snd(2, 1.2)
def GunRaise(i):
    """a long gun comes up: strap, wood, one loose ring"""
    x = np.zeros(N(.45))
    put(x, band(noise(.3), 500, 4200) * np.sin(np.pi * T(.3) / .3) ** 1.4 * (.4 + .6 * smooth(N(.3), 38)), 0, .5)
    put(x, clack(.2, 1500 + 120 * i, .014, 610 + i, .4), .16, .35)
    put(x, sub(.12, 210, 110, .015, .03), .17, .25)
    return x


# ------------------------------------------------------------------------------- what is thrown
@snd(1, 1.4)
def BombPin(i):
    """the ring comes out, the lever flies"""
    x = works(.6, (0, 2850, .020, 620, .15, .6), (.21, 1980, .060, 621, .4, .9))
    put(x, slid(.07, 3000, 5200, .4), .02)
    return x


@snd(3, 1.5)
def BombBounce(i):
    x = works(.35, (0, 640 + 70 * i, .050, 630 + i, 1.1, 1.))
    put(x, band(noise(.12), 700, 5000) * dec(.12, .025), .002, .3)
    return x


@snd(1, 1.7)
def BombStick(i):
    """claws into plate, and the charge begins to tick"""
    x = works(1.1, (0, 720, .060, 640, 1.2, 1.), (.03, 1900, .020, 641, .3, .6))
    for k in range(4):
        put(x, tone(.05, 1760) * dec(.05, .016), .30 + .20 * k, .22)
    return x


# ------------------------------------------------------------------------------- the watch opens on the hangar (DHHangar.cpp)
@snd(1, 1.2)
def BayOpen(i):
    """a spring lid, small wheels, and behind them the air of a big hall"""
    s = 1.7
    x = np.zeros(N(s))
    put(x, clack(.2, 2350, .020, 650, .3), 0, .7)
    for k in range(9):
        put(x, clack(.04, 3300 + 90 * (k % 2), .005, 651 + k % 2, .1), .05 + .055 * k, .16)
    t = T(1.5) / 1.5
    put(x, moving(band(noise(1.5), 60, 9000), 180 + 1500 * np.sin(np.pi * t) ** 2) * np.sin(np.pi * t) ** 1.5, .05, .55)
    put(x, sub(.9, 74, 52, .2, .32), .62, .35)
    put(x, struck(.9, 392, .28, 655), .66, .10)
    return x


@snd(1, 1.2)
def BayShut(i):
    s = .9
    x = np.zeros(N(s))
    t = T(.6) / .6
    put(x, moving(band(noise(.6), 60, 9000), 1500 - 1250 * t) * np.sin(np.pi * t) ** 1.3, 0, .5)
    put(x, clack(.25, 2050, .024, 660, .5), .55, .9)
    return x


# =============================================================================== guns of the machines
@snd(4, 2.2)
def GunAuto(i):
    """thirty millimetres, belt fed: every round pushes the machine back"""
    s = .9
    x = np.zeros(N(s))
    put(x, crack(.26), 0, .7)
    put(x, blast(1.9 * rnd(.94, 1.07)), .001, 2.3)
    put(x, sub(.42, 150 * rnd(.95, 1.05), 43, .024, .085, 2.4), 0, 1.6)
    put(x, voice(.35, 1350, 560 * rnd(.97, 1.03), .022, .060, 2.4), .001, .85)
    put(x, torn(.5, 8800, 260, .032, .055), .001, 1.05)
    put(x, clack(.3, 640 * rnd(.95, 1.05), .045, 50 + i, .9), .042, .30)
    put(x, struck(.3, 2100 * rnd(.9, 1.1), .05, 56 + i), .085, .07)
    x = gate(press(x, .30, 4.5), .45, .12, 5600)
    return open_air(x, .16, long=1.6, tau=.35)


def cannon(s, ms, f0, f1, amp, body, dark, fire, sd, note=430):
    """a big gun. Two waves (the gas behind the shell comes a moment later), a drop, a torn body; then what burns"""
    x = np.zeros(N(s))
    put(x, crack(.3 + ms * .02), 0, .7)
    put(x, blast(ms), .0015, 2.4)
    put(x, blast(ms * 1.7, 1.2), .0015 + ms * .0021, 1.3)
    put(x, sub(s * .8, f0, f1, .05 + ms * .006, amp, 2.8), 0, 1.9)
    put(x, voice(min(s, 1.6), note * 2.3, note, .05, .06 + amp * .55, 2.6), .002, .95)
    put(x, torn(s * .9, 9000, dark, body * .55, body), .002, 1.5)
    t = T(s * .9)
    put(x, shocks(s * .9, fire * np.exp(-((t - .24) / (.12 + body)) ** 2) + fire * .25 * np.exp(-t / (body * 2.2)), 1.25, .06, 1.4), .05, .34)
    rum = band(noise(s), 26, 105) * np.minimum(T(s) / .09, 1) * np.exp(-T(s) / (body * 2.4)) * (.5 + smooth(N(s), 9))
    put(x, rum / (np.std(rum[:N(.6)]) * 4), .02, .85)
    return x


@snd(3, 2.4)
def GunShell(i):
    x = cannon(2.6, 4.4 + .3 * i, 128, 33, .22, .24, 170, 620, i, 440 + 12 * i)
    x = gate(press(x, .28, 5), .5, .24, 4200, 100)
    put(x, clack(.6, 260 + 20 * i, .10, 60 + i, 1.2), .36, .13)
    put(x, struck(.9, 840, .22, 66 + i), .52, .045)
    return open_air(x, .30, ((.21, .5), (.44, .36), (.8, .22)), 3.2, 2000, .7)


@snd(2, 2.7)
def GunSiege(i):
    """the siege gun: a door of the world is slammed"""
    x = cannon(4.6, 9.5, 104, 24, .46, .46, 130, 760, i, 290 + 8 * i)
    put(x, sub(2.2, 58, 21, .3, .7, 2.), .06, .9)
    x = gate(press(x, .25, 6), .5, .36, 3200, 70)
    put(x, clack(1., 130, .2, 70 + i, 2.), .78, .15)
    put(x, band(noise(1.3), 700, 5200) * np.sin(np.pi * T(1.3) / 1.3) ** 2, .95, .035)
    return open_air(x, .38, ((.33, .55), (.71, .42), (1.25, .28), (1.9, .16)), 5., 1500, 1.15)


@snd(2, 1.9)
def GunMortar(i):
    """a mortar does not crack, it coughs: a pipe closed below"""
    s = 1.6
    x = np.zeros(N(s))
    put(x, blast(5., 1.), 0, 1.5)
    put(x, sub(1., 176 + 8 * i, 57, .05, .16, 2.6), 0, 1.6)
    pipe = sum(tone(.8, f * (1 + .05 * np.exp(-T(.8) / .03)), j) * dec(.8, .15 / (1 + j), .002) / (1 + j) for j, f in enumerate((112, 336, 561, 783)))
    put(x, pipe, .002, .55)
    put(x, torn(.6, 2600, 260, .04, .07), .002, .7)
    put(x, clack(.4, 480, .06, 74 + i, .5), 0, .22)
    x = gate(press(x, .3, 4), .4, .2, 3000)
    return open_air(x, .26)


@snd(3, 2.0)
def MissileOut(i):
    """thrown out of its tube, a breath without a sound, then it lights"""
    s = 2.2
    x = np.zeros(N(s))
    put(x, blast(2.6, 1.1), 0, 1.6)
    put(x, sub(.4, 150, 58, .03, .07), 0, 1.1)
    put(x, voice(.4, 700, 480, .03, .07), .001, .5)
    put(x, torn(.3, 3600, 420, .03, .04), .001, .6)
    d = 1.9
    t = T(d)
    env = np.exp(-t / .42) * np.minimum(t / .003, 1)
    fire = moving(band(noise(d), 90, 16000), 900 + 9000 * np.exp(-t / .30)) * env
    a = .115 + .01 * i
    put(x, blast(3.), a, 1.7)
    put(x, sub(.8, 118, 46, .06, .2, 2.2), a, 1.2)
    put(x, voice(.9, 1500 + 60 * i, 520, .10, .16, 2.2), a, .55)
    put(x, fire / (np.std(fire[:N(.3)]) * 3), a, .9)
    put(x, shocks(d, 1300 * env, 1.15, .06, .7), a, .32)
    return open_air(gate(press(x, .3, 4), .3, .16), .22)


@snd(2, 1.8)
def MissileLight(i):
    s = 2.4
    t = T(s)
    env = np.exp(-t / .6) * np.minimum(t / .002, 1)
    x = moving(band(noise(s), 80, 16000), 700 + 8000 * np.exp(-t / .45)) * env
    x = x / (np.std(x[:N(.3)]) * 3) * .9
    put(x, blast(3.2), 0, 1.8)
    put(x, sub(1.2, 122, 44, .07, .3, 2.2), 0, 1.3)
    put(x, voice(1., 1500, 480, .14, .22, 2.2), 0, .5)
    put(x, shocks(s, 1500 * env, 1.2, .06, .9), 0, .36)
    return open_air(press(x, .3, 4), .2)


@snd(2, 1.7)
def Beam(i):
    """the lance: the air is sucked in, then a chord of current that tears; it is cut off and what it hit still spits"""
    s = 2.3
    t = T(s)
    on = np.minimum(t / .004, 1) * np.where(t < 1.12, 1, np.exp(-(t - 1.12) / .05))
    f = 52 * (1 + .012 * np.sin(2 * np.pi * 5.3 * t)) + 26 * np.exp(-t / .05)
    y = np.zeros(len(t))
    for q, g in ((1, .9), (1.006, .7), (2.0, .5), (2.99, .42), (4.02, .22), (7.03, .16)):
        y += g * np.tanh(2.6 * tone(s, f * q, q))
    y = moving(y, 900 + 5200 * np.exp(-((t - .16) / .22) ** 2) + 1500 * smooth(len(t), 11))
    y += band(noise(s), 1800, 12000) * (.10 + .28 * smooth(len(t), 38) ** 2)
    y += tone(s, 1320 + 210 * np.sin(2 * np.pi * 43 * t)) * .34
    x = y * on * .5
    put(x, blast(3.4), 0, 2.4)
    put(x, sub(1.1, 140, 38, .06, .3, 2.6), 0, 1.6)
    put(x, voice(1.2, 3100, 660, .09, .30, 2.4), 0, .7)
    put(x, shocks(s, 1500 * on + 700 * np.exp(-np.maximum(t - 1.12, 0) / .3) * (t > 1.12), 1.2, .05, .7), 0, .42)
    return open_air(gate(press(x, .3, 4), .35, .2), .26)


@snd(2, 1.3, top=1500)
def GunFar(i):
    """heavy guns beyond the dunes"""
    x = np.zeros(N(2.4))
    put(x, band(blast(7.), 24, 700), 0, 1.8)
    put(x, sub(1.6, 82, 30, .08, .32), 0, 1.3)
    put(x, band(torn(1.6, 900, 120, .2, .3), 40, 900), .006, 1.0)
    return open_air(x, .8, ((.38 + .05 * i, .65), (.83, .5), (1.4, .34), (2.1, .22)), 4.5, 800, 1.2)


# =============================================================================== blasts
def burst(s, ms, f0, f1, amp, body, dark, fire, wet, slaps, long, tau, k_room=.3):
    x = cannon(s, ms, f0, f1, amp, body, dark, fire, 0, 3 * f0)
    t = T(s * .9)
    put(x, grit(s * .9, body * 2.3, body * 1.2, 1500, 9000, 420), .1, .20)
    x = gate(press(x, .26, 5), k_room, min(.16 + body * .4, .4), 3800, 80)
    return open_air(x, wet, slaps, long, 1900, tau)


@snd(3, 2.0)
def BlastSmall(i):
    return burst(1.3, 1.7 + .2 * i, 170, 56, .09, .09, 300, 900, .2, ((.14, .4), (.3, .25)), 1.4, .3)


@snd(3, 2.4)
def BlastMissile(i):
    return burst(3.2, 4.6 + .4 * i, 118, 34, .26, .30, 170, 900, .32, ((.2, .5), (.46, .36), (.84, .22)), 3., .7)


@snd(3, 2.6)
def BlastShell(i):
    return burst(4.2, 6.5 + .6 * i, 104, 28, .38, .42, 140, 980, .36, ((.24, .5), (.55, .38), (1.0, .24)), 3.8, .9)


@snd(2, 2.9)
def BlastSiege(i):
    x = burst(7., 13., 84, 21, .75, .85, 105, 1150, .4, ((.4, .55), (.9, .42), (1.6, .3), (2.5, .18)), 6., 1.5)
    put(x, sub(3., 46, 19, .5, 1.1, 2.), .16, .75)
    return x


# =============================================================================== where a shot lands
@snd(4, 1.6)
def ShotSteel(i):
    s = .9
    x = np.zeros(N(s))
    put(x, crack(.14), 0, 1.)
    put(x, struck(s, 760 * (1, 1.27, .82, 1.5)[i], .13, 100 + i, 16, .62), 0, .75)
    put(x, sub(.16, 330, 120, .012, .03), 0, .9)
    put(x, shocks(.5, 900 * np.exp(-T(.5) / .06), 1., .03, .15), .004, .4)
    if i % 2:                                                                     # it goes on, turning over
        d = .6
        y = tone(d, 2900 * (.8 + .2 * i) * np.exp(-T(d) * 1.25) + 160 * np.sin(2 * np.pi * (34 - 18 * T(d)) * T(d))) * np.exp(-((T(d) - .10) / .14) ** 2)
        put(x, y, .015, .22)
    return gate(x, .3, .11, 9000, 300)


@snd(4, 1.5)
def ShotSand(i):
    s = .7
    x = np.zeros(N(s))
    put(x, sub(.2, 190 + 15 * i, 72, .016, .04), 0, 1.2)
    put(x, torn(.3, 4600, 520, .03, .035), 0, 1.4)
    put(x, grit(.65, .13, .10, 2200, 12000, 2600), 0, .5)
    return x


@snd(3, 1.6)
def ShotStone(i):
    s = .8
    x = np.zeros(N(s))
    put(x, crack(.2), 0, 1.)
    put(x, sub(.18, 260, 95, .014, .035), 0, 1.)
    put(x, torn(.25, 9000, 900, .02, .025, 300), 0, 1.)
    for j in range(7):                                                            # chips on the ground
        put(x, struck(.06, rnd(1900, 4200), .010, 130 + 9 * i + j, 5), .06 + .38 * rnd(0, 1) ** 1.4, rnd(.05, .2))
    return gate(x, .25, .09, 8000, 300)


@snd(3, 1.5)
def ShotWood(i):
    """a crate or a counter: a hollow knock with the board in it, and splinters that come down after"""
    s = .7
    x = np.zeros(N(s))
    put(x, crack(.12), 0, .55)
    put(x, sub(.2, 235 + 18 * i, 105, .014, .045), 0, 1.15)
    put(x, struck(.3, 410 * (1, 1.17, .86)[i], .034, 160 + i, 6, .4), 0, .8)
    put(x, torn(.2, 5200, 620, .02, .028, 220), 0, 1.0)
    put(x, shocks(.3, 700 * np.exp(-T(.3) / .05), 1., .03, .4), .006, .22)       # the fibres giving way
    for j in range(5):
        put(x, struck(.05, rnd(900, 2100), .009, 170 + 9 * i + j, 4), .08 + .34 * rnd(0, 1) ** 1.4, rnd(.05, .15))
    return gate(x, .24, .09, 7000, 180)


@snd(3, 1.3)
def ShotCloth(i):
    """a sail or a cushion: one dull flap, the hole, nothing that rings"""
    s = .5
    x = np.zeros(N(s))
    put(x, sub(.2, 150 + 12 * i, 62, .018, .05), 0, .45)
    put(x, band(noise(.18), 260, 2100) * dec(.18, .03, .002), 0, 1.5)
    put(x, torn(.16, 6500, 1400, .012, .03, 700), .002, .5)
    put(x, band(noise(.4), 180, 1300) * np.exp(-((T(.4) - .11) / .05) ** 2), .02, .35)     # it swings back
    return x


@snd(4, 1.7)
def ShotBody(i):
    """a hit one feels: a thick slap and the cloth, no more"""
    x = np.zeros(N(.45))
    put(x, blast(2.2, 1.2), 0, .9)
    put(x, sub(.25, 172 + 10 * i, 58, .018, .050, 2.4), 0, .95)
    put(x, band(noise(.12), 350, 2600) * dec(.12, .020, .001), .001, 1.5)
    put(x, voice(.2, 900, 380 + 20 * i, .012, .030, 2.2), .001, .9)
    put(x, band(noise(.2), 2500, 9000) * dec(.2, .035, .006), .008, .10)
    return x


@snd(4, 1.4)
def ShotPast(i):
    """one that missed her head: the crack first, then the air closing behind it"""
    s = .42
    t = T(s)
    x = np.zeros(N(s))
    put(x, crack(.2 + .03 * i), .012, 1.2)
    f = 2600 - 1900 / (1 + np.exp(-(t - .05) / .022))
    w = band(noise(s), 500, 9000) * np.exp(-((t - .035) / .05) ** 2) * .35 + tone(s, f * (1 + .1 * i)) * np.exp(-((t - .05) / .045) ** 2) * .22
    return gate(x + w, .25, .07, 9000, 500)


# =============================================================================== takeoff
def lift(inside):
    """the airship lets go. One short horn, and under it forty engines catch, faster and faster; 1.6 s after the order the wash strikes the ground and she rises; the roar, crackling, that goes over into the loop"""
    s = 17.
    t = T(s)
    x, hull = np.zeros(len(t)), np.zeros(len(t))
    long = .95
    h = sum(np.tanh(3. * tone(long, f * (1 - .02 * np.exp(-T(long) / .09)), j)) / (1 + .4 * j) for j, f in enumerate((55., 73.4, 82.5, 110.2, 146.6, 440.)))
    put(x, moving(h, 380 + 2600 * np.minimum(T(long) / .2, 1)) * np.minimum(T(long) / .04, 1) * np.minimum((long - T(long)) / .10, 1), 0, .19)
    for j in range(8):
        at = .18 + 1.18 * (j / 7.) ** .74
        put(x, blast(6. - .3 * j), at, .7 + .06 * j)
        put(x, sub(.6, 96, 38, .04, .10, 2.4), at, .8 + .05 * j)
        put(x, voice(.3, 720, 330 + 14 * j, .03, .05, 2.4), at, .5)
        put(x, torn(.6, 2600, 240, .06, .09), at, .55)
    go = 1.62
    put(x, blast(16., 1.1), go, 2.6)
    put(x, sub(5., 74, 23, .32, 1.5, 2.6), go, 2.0)
    put(x, voice(3., 640, 220, .3, .8, 2.8), go, .75)
    put(x, torn(4., 5200, 150, .5, .9, 40), go, 1.7)
    up = np.clip((t - .5) / 1.4, 0, 1) ** 2
    away = np.where(t < 7., 1., np.exp(-(t - 7.) / 3.4)) * np.clip((s - t) / 1.5, 0, 1)
    f = 23 + 20 * np.clip((t - .5) / 6.5, 0, 1) ** 1.2 + .5 * np.sin(2 * np.pi * .31 * t)
    eng = sum(g * np.tanh(3. * tone(s, f * q * (1 + .004 * np.sin(2 * np.pi * (.2 + .13 * q) * t)), q)) for q, g in ((1, .5), (1.013, .42), (1.507, .36), (2.01, .30), (3.03, .18), (8.02, .14), (12.05, .10)))
    x += moving(eng, 260 + 2200 * up * away) * up * away * .62
    x += moving(band(noise(s), 32, 14000), 220 + 3800 * up * away) * up * away * (.72 + .5 * smooth(len(t), 14)) * .62
    x += shocks(s, 750 * np.clip((t - go - .2) / .5, 0, 1) * away, 1.35, .1, 2.2) * .34
    x += grit(s, go + 1.3, 1.3, 1500, 8000, 700) * .26
    for j, at in enumerate((2.3, 3.5, 5.0, 7.1, 9.4)):                           # the hull takes its own weight
        d = 1.7
        q = np.array((61, 97, 146, 233, 411, 640)) * (1 + .07 * j)
        put(hull, sum(tone(d, e * (1 + .10 * np.sin(2 * np.pi * (.4 + .2 * j) * T(d))), e) for e in q) * np.sin(np.pi * T(d) / d) ** 2 * (.4 + smooth(N(d), 30)), at, .12)
        put(hull, clack(1., 120 + 24 * j, .3, 80 + j, 1.4), at + .35, .34)
    if inside:                                                                    # through steel: the weight comes through, the fire does not; everything loose in the room answers
        x = moving(x, 260 + 260 * np.exp(-t / 2.))
        shake = np.exp(-((t - 3.2) / 2.4) ** 2)
        for j in range(120):
            at = go + 11. * Dice.g.beta(1.3, 3.)
            put(x, struck(.12, rnd(900, 3800), .02, 300 + j % 17, 6), at, .16 * rnd(.3, 1.) * np.exp(-max(at - 5, 0) / 3.))
        x += band(noise(s), 70, 900) * shake * (.4 + .6 * smooth(len(t), 21)) * .35 + hull * 1.7
        return conv(press(x, .34, 3.2, .012, .22), mix(np.array([1.]), hall(.9, .22, 90, 2600, .012) * .5))
    return open_air(press(x + hull, .34, 3.2, .012, .22), .30, ((.42, .5), (.95, .34), (1.7, .2)), 4.5, 1500, 1.2)


@snd(1, 1.7, tail=.0008)
def ShipLift(i):
    return lift(False)


@snd(1, 1.5, tail=.0008)
def ShipLiftIn(i):
    return lift(True)


@loop
def LoopShip():
    """what the roar goes over into: the airship from outside, forty engines that do not agree"""
    s = 14.
    k = np.arange(N(s)) / N(s)
    x = np.zeros(len(k))
    for j, (f, g) in enumerate(((27.5, .5), (27.86, .42), (41.2, .3), (55.1, .26), (82.5, .16), (220.3, .13), (331., .10), (441.2, .06))):
        x += g * np.tanh(2.8 * np.sin(2 * np.pi * round(f * s) * k + j + .5 * np.sin(2 * np.pi * (2 + j) * k)))
    a = 1 + .22 * np.sin(2 * np.pi * 5 * k) + .12 * np.sin(2 * np.pi * 191 * k)
    x += (band(noise(s), 45, 800, ring=True) * .55 + band(noise(s), 800, 4200, ring=True) * .11) * a
    q = shocks(s + .1, 160, 1.4, .1, 2.)
    y = q[:N(s)].copy()
    y[:N(.1)] += q[N(s):N(s) + N(.1)]
    return x + y * .35


@snd(1, 1.9)
def ShipLand(i):
    """eight feet, one after another; then everything that was in the air settles"""
    s = 11.
    t = T(s)
    x = np.zeros(len(t))
    for j, at in enumerate((.0, .19, .33, .60, .78, .87, 1.22, 1.36)):
        g = 1. - .07 * j
        put(x, blast(11. - .6 * j, 1.1), at, 1.9 * g)
        put(x, sub(2., 78 + 4 * (j % 3), 25, .09, .42, 2.6), at, 1.6 * g)
        put(x, voice(1.2, 620, 208 + 17 * (j % 4), .05, .22, 2.6), at, .7 * g)
        put(x, torn(1.4, 3200, 160, .12, .20), at + .003, .9 * g)
        put(x, clack(1.3, 88 + 14 * (j % 4), .35, 90 + j, 1.2), at + .02, .5 * g)
    d = np.exp(-t / 3.2)
    f = 20 + 24 * np.exp(-t / 3.)
    x += moving(sum(np.tanh(3 * tone(s, f * q, q)) * g for q, g in ((1, .5), (1.013, .4), (2.02, .25))), 130 + 900 * d) * d * .5
    x += moving(band(noise(s), 40, 9000), 200 + 2600 * d) * d * .4
    x += grit(s, .9, .9, 1500, 9000, 800) * .22
    for j, at in enumerate((1.9, 2.9, 4.7)):
        put(x, band(noise(1.6), 1300, 9000) * dec(1.6, .38, .012), at, .20 - .04 * j)
        put(x, blast(1.4), at, .35)
    return open_air(press(x, .3, 4, .008, .18), .32, ((.42, .5), (.95, .34), (1.7, .2)), 4., 1300, 1.1)


@snd(2, 2.1)
def Jump(i):
    """a machine leaves the ground: the legs load, nothing for a blink, then the jets hit the sand"""
    s = 3.2
    x = np.zeros(N(s))
    d = .17
    put(x, moving(np.tanh(2.4 * tone(d, 70 + 210 * (T(d) / d) ** 2)), 400 + 2400 * T(d) / d) * np.minimum((d - T(d)) / .012, 1) * T(d) / d, 0, .42)
    put(x, clack(.3, 210 + 14 * i, .05, 120 + i, 1.), .03, .4)
    a = .205
    t = T(s - a)
    env = np.minimum(t / .002, 1) * (np.exp(-t / .55) * .85 + np.exp(-t / .09) * .5)
    put(x, blast(7.5), a, 2.6)
    put(x, sub(2.2, 118, 31, .085, .42, 2.8), a, 1.9)
    put(x, voice(1.2, 1150, 345 + 12 * i, .09, .24, 2.6), a, .7)
    jet = moving(band(noise(s - a), 45, 16000), 420 + 7600 * np.exp(-t / .32)) * env * (.75 + .5 * smooth(len(t), 26))
    put(x, jet / (np.std(jet[:N(.3)]) * 3), a, 1.35)
    put(x, shocks(s - a, 1700 * np.clip((t - .08) / .15, 0, 1) * np.exp(-t / .6), 1.3, .07, 1.5), a, .46)
    put(x, grit(s - a, .6, .4, 1600, 9500, 900), a, .20)
    return open_air(gate(press(x, .28, 4.5, .004, .12), .35, .22, 4200), .26)


@snd(2, 2.0)
def BoostStart(i):
    """the afterburner: a gulp of air, a bang, and it burns"""
    s = 2.6
    x = np.zeros(N(s))
    d = .10
    put(x, band(noise(d), 300, 5200) * (T(d) / d) ** 3, 0, .5)
    a = d + .012
    t = T(s - a)
    env = np.minimum(t / .0015, 1) * (np.exp(-t / .42) + .5 * np.exp(-t / .06))
    put(x, blast(5.2), a, 2.5)
    put(x, sub(1.6, 142 + 8 * i, 38, .06, .30, 2.7), a, 1.8)
    put(x, voice(1., 1700, 520 + 20 * i, .07, .18, 2.4), a, .75)
    jet = moving(band(noise(s - a), 60, 17000), 600 + 9500 * np.exp(-t / .24)) * env
    put(x, jet / (np.std(jet[:N(.25)]) * 3), a, 1.25)
    put(x, moving(np.tanh(2.6 * tone(s - a, 92 + 70 * np.exp(-t / .25))), 300 + 2200 * np.exp(-t / .2)) * env, a, .30)
    put(x, shocks(s - a, 2000 * np.clip((t - .05) / .12, 0, 1) * np.exp(-t / .45), 1.25, .06, 1.1), a, .44)
    return open_air(gate(press(x, .28, 4.5), .32, .18, 5000), .2)


@snd(2, 1.9)
def Dodge(i):
    s = 1.1
    x = np.zeros(N(s))
    t = T(s)
    env = np.minimum(t / .001, 1) * np.exp(-t / .11)
    put(x, blast(3.4), 0, 2.2)
    put(x, sub(.7, 170 + 10 * i, 50, .035, .11, 2.4), 0, 1.6)
    put(x, voice(.5, 1900, 640 + 25 * i, .035, .08, 2.2), 0, .7)
    jet = moving(band(noise(s), 110, 17000), 700 + 10000 * np.exp(-t / .09)) * env
    put(x, jet / (np.std(jet[:N(.1)]) * 3), 0, 1.2)
    put(x, shocks(s, 1500 * np.exp(-((t - .13) / .12) ** 2), 1.1, .05, .7), 0, .36)
    return open_air(gate(press(x, .3, 4), .3, .13), .16, long=1.2, tau=.3)


@snd(2, 2.5)
def LandHeavy(i):
    """eighty tons come down"""
    s = 2.8
    x = np.zeros(N(s))
    put(x, blast(10., 1.1), 0, 2.6)
    put(x, sub(2., 92, 26, .09, .36, 3.), 0, 2.1)
    put(x, voice(1., 760, 262 + 9 * i, .04, .18, 2.6), .002, .8)
    put(x, torn(1.6, 3400, 150, .12, .2), .002, 1.3)
    put(x, clack(1.2, 118 + 9 * i, .26, 140 + i, 1.6), .012, .75)
    put(x, clack(.7, 245, .12, 144 + i, .5), .13, .35)
    put(x, grit(2.4, .42, .32, 1500, 9500, 1200), .05, .34)
    put(x, band(noise(1.1), 90, 700) * np.sin(np.pi * T(1.1) / 1.1), .12, .12)
    return open_air(gate(press(x, .27, 5), .4, .24, 3600, 80), .28)


@loop
def LoopThrust():
    """the jets of a machine while they burn"""
    s = 6.
    n = N(s)
    k = np.arange(n) / n
    t = k * s
    x = band(noise(s), 45, 420, ring=True) * 1.5 + band(noise(s), 420, 3000, ring=True) * .55 + band(noise(s), 3000, 11000, ring=True) * .18
    x *= .8 + .12 * np.sin(2 * np.pi * 7 * k) + .1 * np.sin(2 * np.pi * 31 * k + 1)
    for f, g in ((42, .7), (42.5, .6), (84.5, .3)):
        x += g * np.tanh(2. * np.sin(2 * np.pi * round(f * s) / s * t))
    q = shocks(s + .1, 900, 1.3, .06, 1.4)
    y = q[:n].copy()
    y[:N(.1)] += q[n:n + N(.1)]
    return x * .6 + y * .5


# =============================================================================== the speeder
def rotor(s, f, blades, seed_, rasp):
    """an engine that fires: a row of real pulses, no two alike, through a pipe"""
    g = np.random.default_rng(seed_)
    n = N(s)
    count = int(round(f * s))
    size = 1 + g.normal(0, .13, count) + .28 * (np.arange(count) % blades == 0)
    late = g.normal(0, .035, count)
    x = np.zeros(n)
    for j in range(count):
        at = ((j + late[j]) / count % 1.) * n
        i = int(at)
        x[i] += size[j] * (1 - at + i)
        x[(i + 1) % n] += size[j] * (at - i)
    p = blast(rasp, 1.0)
    h = np.zeros(n)
    h[:len(p)] = p
    x = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h), n)
    for hz, q, a in ((f * 1.9, .22, .8), (430, .13, 1.7), (890, .12, 1.2), (2150, .16, .45)):    # what the pipe and the cowling sing
        x += band(x, hz * (1 - q), hz * (1 + q), .12, ring=True) * a * 2.2
    return x


@loop
def LoopSkim():
    """the speeder: two radials that do not quite agree. It growls; it does not hum"""
    s = 6.
    x = rotor(s, 58., 5, 1, 2.6) + rotor(s, 59.5, 5, 2, 2.4) * .85
    x = np.tanh(x / np.std(x) * .9)
    k = np.arange(N(s)) / N(s)
    for f, g in ((29, .26), (29.5, .22), (58.5, .18)):
        x += g * np.sin(2 * np.pi * round(f * s) * k)
    x += band(noise(s), 180, 1500, ring=True) * .15 * (1 + .5 * np.sin(2 * np.pi * round(29 * s) * k))
    return x


@loop
def LoopSkimHigh():
    """the same under full load: the pipes glow, the blowers scream, it spits fire"""
    s = 6.
    x = rotor(s, 116., 5, 3, 1.5) + rotor(s, 118.5, 5, 4, 1.4) * .9
    x = np.tanh(x / np.std(x) * 1.6)
    k = np.arange(N(s)) / N(s)
    for f, g in ((1180, .10), (1187, .08), (2371, .05)):
        x += g * np.sin(2 * np.pi * round(f * s) * k + 1.1 * np.sin(2 * np.pi * 3 * k))
    q = shocks(s + .1, 260, 1.3, .1, 1.)
    y = q[:N(s)].copy()
    y[:N(.1)] += q[N(s):N(s) + N(.1)]
    return x + y * .5 + band(noise(s), 700, 7000, ring=True) * .20


@loop
def LoopRush():
    """the air at two hundred: a buffet in the ears, sand on the shield"""
    s = 9.
    n = N(s)
    k = np.arange(n) / n
    a = .62 + .2 * np.sin(2 * np.pi * 5 * k) + .14 * np.sin(2 * np.pi * 13 * k + 1) + .1 * np.sin(2 * np.pi * 47 * k + 2)
    x = band(noise(s), 30, 210, ring=True) * a ** 2 * 1.9 + band(noise(s), 210, 1500, ring=True) * a * .5
    x += band(noise(s), 1500, 9000, ring=True) * a ** 2 * .16
    q = band(shocks(s, 500 * a, 1., .03, .1), 2500, 14000)
    return x + q * .4


@snd(1, 1.9)
def SkimStart(i):
    """a magneto, two coughs, and it is there"""
    s = 2.5
    x = np.zeros(N(s))
    d = .42
    put(x, moving(np.tanh(3 * tone(d, 60 + 240 * (T(d) / d) ** 1.5)), 700 + 1900 * T(d) / d) * np.minimum(T(d) / .03, 1) * np.minimum((d - T(d)) / .02, 1), .02, .20)
    put(x, clack(.3, 900, .04, 150, .5), 0, .35)
    for at, g, ms in ((.46, .9, 3.4), (.61, 1.1, 3.8), (.72, 1.7, 5.2)):
        put(x, blast(ms), at, 1.7 * g)
        put(x, sub(.7, 128, 44, .04, .12, 2.5), at, 1.2 * g)
        put(x, voice(.5, 1300, 470, .03, .07, 2.4), at, .6 * g)
        put(x, torn(.5, 5200, 320, .05, .08), at, .7 * g)
    run = rotor(1.7, 58., 5, 5, 2.6)
    run = np.tanh(run / np.std(run)) * np.minimum(T(1.7) / .05, 1) * np.exp(-T(1.7) / .5)
    put(x, run, .74, .62)
    put(x, shocks(1.7, 900 * np.exp(-T(1.7) / .3), 1.2, .07, 1.), .74, .4)
    return open_air(gate(press(x, .3, 4), .3, .15), .18)


@snd(2, 1.8)
def SkimBurst(i):
    """it is thrown forward"""
    s = 2.4
    x = BoostStart(i)[:N(s)]
    x = unit(x)
    d = 1.5
    f = 150 + 210 * (1 - np.exp(-T(d) / .22))
    y = moving(np.tanh(2.6 * tone(d, f)) + .7 * np.tanh(2.6 * tone(d, f * 1.012, 1)), 700 + 3600 * np.exp(-T(d) / .5)) * np.minimum(T(d) / .06, 1) * np.exp(-T(d) / .5)
    return put(x, y, .11, .26)


# =============================================================================== takedowns
@snd(3, 1.3)
def TakeReach(i):
    """a sleeve, a boot that sets itself"""
    x = np.zeros(N(.5))
    d = .26
    put(x, band(noise(d), 500, 6500) * np.sin(np.pi * T(d) / d) ** 2 * (.5 + smooth(N(d), 60)), .02, .5)
    put(x, sub(.12, 120, 62, .015, .025), .16, .5)
    put(x, band(noise(.1), 900, 5000) * dec(.1, .018, .003), .165, .25)
    return x


@snd(3, 1.8)
def TakeGrab(i):
    """she has him: a palm on leather, buckles, the breath knocked out of it"""
    x = np.zeros(N(.6))
    put(x, blast(2.4, 1.2), 0, 1.2)
    put(x, sub(.3, 165 + 9 * i, 66, .018, .05, 2.2), 0, .95)
    put(x, band(noise(.14), 400, 4200) * dec(.14, .024, .001), 0, 1.7)
    put(x, voice(.2, 820, 430 + 18 * i, .012, .030, 2.), .001, .7)
    put(x, band(noise(.35), 900, 7000) * np.exp(-((T(.35) - .10) / .07) ** 2) * (.4 + smooth(N(.35), 55)), .02, .32)
    for j in range(3):
        put(x, struck(.12, rnd(2300, 4300), .02, 160 + 5 * i + j, 6), .03 + .06 * j + rnd(0, .03), .09)
    return gate(x, .22, .08, 6000)


@snd(4, 2.4)
def TakeBlow(i):
    """the hit of a film: far too big for a fist. A blink of nothing before it comes from the picture, not from here"""
    x = np.zeros(N(1.3))
    put(x, crack(.3), 0, .7)
    put(x, blast(4.6 + .4 * i, 1.1), 0, 2.5)
    put(x, sub(.9, 150 - 7 * i, 41, .032, .15, 3.), 0, 2.1)
    put(x, voice(.6, 1250, 395 + 14 * i, .022, .10, 2.8), .001, 1.25)
    put(x, band(noise(.2), 300, 3600) * dec(.2, .030, .0008), 0, 2.)
    put(x, torn(.5, 5200, 240, .04, .06), .001, .7)
    put(x, band(noise(.3), 2200, 10000) * dec(.3, .05, .004), .012, .14)
    return open_air(gate(press(x, .27, 5), .75, .17, 4600, 110), .10, long=.8, tau=.16)


@snd(3, 1.7)
def TakeBone(i):
    """a joint gives: dry, short, three cracks in one"""
    x = np.zeros(N(.45))
    for j, at in enumerate((0., .013 + .003 * i, .034)):
        put(x, crack(.35 - .06 * j), at, 1. - .2 * j)
        put(x, struck(.08, 940 + 330 * j + 60 * i, .009, 180 + 7 * i + j, 7, .7), at, .5)
    put(x, sub(.2, 210, 84, .014, .035, 2.), .001, 1.)
    put(x, band(noise(.12), 250, 1800) * dec(.12, .02, .002), .004, .4)
    return gate(x, .3, .10, 6500)


@snd(2, 1.4)
def TakeChoke(i):
    """leather that is wrung, boots that look for the floor. No voice"""
    s = 1.5
    t = T(s)
    x = np.zeros(N(s))
    for j in range(9):
        at = .05 + j * .13 + rnd(-.03, .03)
        d = rnd(.07, .15)
        f = rnd(210, 420)
        cr = np.zeros(N(d))
        for p in np.cumsum(Dice.g.uniform(.0035, .010, 40)):
            if p < d - .005:
                put(cr, blast(.45, 1.), p, rnd(.5, 1.))
        put(x, band(cr, f, 3800) * np.sin(np.pi * T(d) / d), at, .8)
    x += band(noise(s), 350, 3500) * smooth(len(t), 14) ** 2 * np.sin(np.pi * t / s) * .30
    for at in (.28, .55, .72, 1.02):
        put(x, sub(.12, 130, 62, .015, .025), at + rnd(-.03, .03), .7)
        put(x, band(noise(.16), 700, 4500) * dec(.16, .04, .01), at, .22)
    return x


@snd(3, 2.1)
def TakeDrop(i):
    """he is down: knees, the weight, an arm after it, and what he carried"""
    x = np.zeros(N(1.4))
    for at, g, f in ((0., .55, 150), (.13, 1., 118), (.30, .35, 170)):
        put(x, blast(4. * g + 1.5, 1.1), at, 1.4 * g)
        put(x, sub(.6, f, 42, .03, .10, 2.6), at, 1.25 * g)
        put(x, band(noise(.25), 260, 3200) * dec(.25, .04, .002), at, 2.2 * g)
        put(x, voice(.3, f * 5., f * 2.4, .02, .05, 2.2), at, .75 * g)
    put(x, band(noise(.5), 1300, 8000) * dec(.5, .10, .02), .15, .12)
    for j in range(4):
        put(x, struck(.2, rnd(1300, 3000), .035, 200 + 6 * i + j, 8), .20 + .07 * j + rnd(0, .03), .09)
    return gate(press(x, .3, 4), .35, .13, 4500)


# =============================================================================== out
# =============================================================================== blows (DHImpact.cpp): what strikes, and under it what is struck
def blow(i, ms, f0, f1, deep, note, slap, long=.34):
    """one body meeting another. ms: how long it presses; f0 to f1: its drop; deep: its weight; note: where its voice sits; slap: how much skin"""
    x = np.zeros(N(long))
    put(x, blast(ms * (1 + .06 * i), 1.2), 0, .42)
    put(x, sub(long * .8, f0 * (1 - .035 * i), f1, .018 + .004 * deep, .035 + .035 * deep, 2.4), 0, .24 + .34 * deep)
    put(x, voice(.2, note * (1 + .05 * i), note * .42, .014, .032, 2.4), .0008, 1.1)
    put(x, band(noise(.10), 500, 5200) * dec(.10, .010 + .003 * i, .0006), 0, 2.1 * slap)
    return x


@snd(4, 1.9)
def BlowFist(i):
    """knuckles: short, hard, dry"""
    return blow(i, 2.0, 190, 62, .55, 1050, 1.3)


@snd(3, 1.7)
def BlowPalm(i):
    """the open hand: broad and loud, little behind it"""
    x = blow(i, 1.4, 150, 70, .25, 760, 2.1)
    put(x, band(noise(.05), 1200, 8000) * dec(.05, .006, .0004), .002, .9)
    return x


@snd(3, 2.0)
def BlowElbow(i):
    """bone, and close by"""
    x = blow(i, 1.8, 215, 70, .6, 1420, .8)
    put(x, struck(.07, 1050 + 70 * i, .007, 300 + i, 6, .6), 0, .5)
    return x


@snd(3, 2.1)
def BlowKnee(i):
    """into the belly: hardly any treble, all weight, and the breath that goes"""
    x = blow(i, 3.6, 128, 44, 1.2, 520, .5, .46)
    put(x, band(noise(.22), 500, 2200) * dec(.22, .06, .03), .035, .20)
    return x


@snd(3, 2.1)
def BlowFoot(i):
    """a boot with the hip behind it"""
    x = blow(i, 3.0, 145, 48, 1., 640, .9, .42)
    put(x, band(noise(.06), 1500, 6000) * dec(.06, .012, .001), .004, .35)
    return x


@snd(2, 2.0)
def BlowShoulder(i):
    """the whole of somebody"""
    return blow(i, 5.0, 104, 40, 1.4, 380, .45, .5)


@snd(3, 1.8)
def BlowShaft(i):
    """the staff across ribs: a knock with a ring that is held at once"""
    x = blow(i, 1.7, 180, 66, .6, 900, .7)
    put(x, struck(.22, 610 + 45 * i, .034, 320 + i, 9, .55), 0, .75)
    return x


@snd(3, 1.8)
def BlowPoint(i):
    """the point goes in: small, sharp, and then it drags"""
    x = blow(i, 1.0, 230, 82, .35, 2100, .5)
    put(x, band(noise(.14), 900, 6500) * dec(.14, .035, .012), .008, .5)
    put(x, struck(.16, 1720 + 120 * i, .020, 340 + i, 8, .6), 0, .35)
    return x


@snd(2, 1.9)
def BlowButt(i):
    """the stock of a gun: wood, bolts, and whatever is loose in it"""
    x = blow(i, 2.0, 170, 58, .7, 820, .7)
    put(x, clack(.16, 880 + 90 * i, .012, 350 + i, .8), .002, .7)
    return x


@snd(3, 2.6)
def BlowHeavy(i):
    """laid under every heavy blow: the drum, a wall of air, the room cut off"""
    x = np.zeros(N(.8))
    put(x, blast(5.2 + .5 * i, 1.1), 0, 1.8)
    put(x, sub(.7, 128 - 6 * i, 37, .036, .12, 3.), 0, 1.9)
    put(x, torn(.35, 3400, 200, .04, .05), .001, .55)
    return gate(press(x, .3, 4), .45, .15, 3800, 90)


@snd(3, 1.2)
def OnSkin(i):
    x = np.zeros(N(.12))
    put(x, band(noise(.05), 900, 7000) * dec(.05, .007 + .002 * i, .0005), 0, 1.)
    put(x, band(noise(.09), 200, 900) * dec(.09, .018, .001), 0, .6)
    return x


@snd(3, 1.2)
def OnCloth(i):
    """dust and a flap"""
    x = np.zeros(N(.32))
    put(x, band(noise(.12), 250, 2400) * dec(.12, .022, .002), 0, 1.)
    put(x, band(noise(.22), 1800, 8000) * dec(.22, .045, .012) * (1 + .7 * np.sin(2 * np.pi * (41 + 6 * i) * T(.22))), .012, .22)
    return x


@snd(3, 1.3)
def OnLeather(i):
    """a slap that creaks"""
    x = np.zeros(N(.26))
    put(x, band(noise(.05), 500, 4200) * dec(.05, .010, .0006), 0, 1.)
    put(x, voice(.12, 430 + 40 * i, 190, .02, .024, 2.), 0, .8)
    put(x, band(shocks(.2, 420, .8, .1, .5), 500, 3800) * dec(.2, .05, .02), .02, .35)
    return x


@snd(4, 1.5)
def OnPlate(i):
    """a breastplate with somebody in it: it rings, and is held at once by the padding"""
    x = np.zeros(N(.55))
    f = (520, 575, 490, 610)[i]
    put(x, struck(.5, f, .060, 400 + i, 16, .62), 0, 1.)
    put(x, struck(.2, f * 3.7, .014, 410 + i, 8, .7), 0, .6)
    put(x, clack(.1, 1500 + 130 * i, .006, 420 + i, .3), .021 + .004 * i, .35)
    return x


@snd(3, 1.4)
def OnHelmet(i):
    """higher and hollow, with the head inside: a pot"""
    x = np.zeros(N(.5))
    f = 930 + 75 * i
    put(x, struck(.45, f, .075, 440 + i, 10, .5, 2.2), 0, 1.)
    put(x, voice(.2, f * .52, f * .47, .05, .05, 1.6), 0, .5)
    put(x, band(noise(.01), 2000, 12000) * dec(.01, .002), 0, .8)
    return x


@snd(3, 2.1)
def OnWall(i):
    """a back against a wall: the wall answers, something trickles"""
    x = np.zeros(N(.9))
    put(x, blast(6. + i, 1.1), 0, .5)
    put(x, sub(.5, 96, 38, .03, .09, 2.6), 0, .42)
    put(x, band(noise(.2), 160, 1400) * dec(.2, .035, .001), 0, 2.6)
    put(x, clack(.2, 430 + 60 * i, .02, 460 + i, .5), .012, .8)
    put(x, grit(.8, .12, .2, 1500, 8000, 380), .05, .5)
    return x


@snd(2, 1.1)
def Whistle(i):
    """an officer's whistle: two hard blasts, the pea chopping the note, breath in it, and the street answering"""
    x = np.zeros(N(1.1))
    for at, long, g in ((0., .15, .9), (.21 + .02 * i, .36, 1.)):
        t = T(long)
        rate = 38 + 5 * i + 9 * np.minimum(t / .12, 1) + 1.5 * smooth(len(t), 14)
        pea = np.cumsum(rate) / R
        chop = .5 + .5 * np.cos(2 * np.pi * pea)
        lift = 1 - .10 * np.exp(-t / .012) - .05 * np.clip((t - long + .035) / .035, 0, 1)      # it jumps up to its note and sags at the end
        hz = (2870 + 60 * i) * lift * (1 + .022 * chop)
        ph = 2 * np.pi * np.cumsum(hz) / R
        y = np.sin(ph) + .55 * np.sin(ph * 1.064 + 1.) + .16 * np.sin(2 * ph) + .06 * np.sin(3 * ph)
        y += .35 * band(noise(long), 2200, 6500)
        y *= (.30 + .70 * chop ** 1.4) * np.minimum(t / .006, 1) * np.minimum((long - t) / .022, 1)
        put(x, y, at, .5 * g)
    for d, g, hi in ((.071, .16, 4200), (.128, .10, 3600), (.213, .06, 3000)):
        put(x, band(x[:N(1.1 - d)], 900, hi), d, g)
    return x


# ------------------------------------------------------------------------------- hands, cloth and air
@snd(3, 1.2)
def MoveGrip(i):
    """a wrist is caught: skin, then the sleeve taken up"""
    x = np.zeros(N(.30))
    put(x, band(noise(.04), 400, 3800) * dec(.04, .008, .0008), 0, 1.)
    put(x, sub(.12, 160, 80, .015, .025), 0, .16)
    put(x, band(noise(.22), 900, 5200) * dec(.22, .05, .03) * (.6 + .4 * smooth(N(.22), 60)), .03, .4)
    return x


@snd(3, 1.1)
def MoveCloth(i):
    """a jacket that is turned with somebody in it"""
    s = .34
    a = np.sin(np.pi * np.clip(T(s) / s, 0, 1)) ** 1.5
    return band(noise(s), 350, 4600) * a * (.35 + .65 * smooth(N(s), 34 + 8 * i))


@snd(2, 1.5)
def MoveShove(i):
    """both hands and all her weight"""
    x = blow(i, 4.2, 112, 48, .9, 420, .5, .40)
    put(x, band(noise(.25), 500, 3600) * dec(.25, .06, .03), .02, .35)
    return x


@snd(2, 1.6)
def MoveDisarm(i):
    """a weapon wrenched out of a hand: a twist, a click, it is hers"""
    x = np.zeros(N(.5))
    put(x, band(noise(.12), 900, 5000) * dec(.12, .03, .02), 0, .5)
    put(x, clack(.2, 1120 + 90 * i, .016, 480 + i, .5), .085, 1.)
    put(x, clack(.2, 1640 + 90 * i, .010, 490 + i, .3), .150, .5)
    return x


def air(s, lo, hi, peak):
    """an arm through the air: it closes and opens with its speed"""
    t = T(s) / s
    a = np.exp(-((t - peak) / .17) ** 2)
    return moving(band(noise(s), lo * .5, 14000), lo + (hi - lo) * a) * a


@snd(4, 1.1)
def MoveAir(i):
    return air(.22 + .015 * i, 300, 2500 + 260 * i, .55)


@snd(3, 1.4)
def MoveAirHeavy(i):
    x = air(.36 + .02 * i, 130, 1500 + 130 * i, .6)
    return mix(x, band(noise(len(x) / R), 50, 190)[:len(x)] * np.exp(-((T(len(x) / R) * R / len(x) - .6) / .15) ** 2) * .8)


# =============================================================================== under fire (DHImpact.cpp)
@loop
def LoopAim():
    """somebody aims with care: a wet finger on the rim of a steel cup. The game lets it rise, and cuts it off before the shot"""
    s = 4.
    k = np.arange(N(s)) / N(s)
    x = np.zeros(len(k))
    for f, g, w in ((1480, 1., 3), (1486.5, .7, 5), (2092.5, .34, 4), (3922, .16, 7), (740, .22, 2)):
        x += g * np.sin(2 * np.pi * round(f * s) * k + .8 * np.sin(2 * np.pi * w * k + w))
    return x * (1 + .16 * np.sin(2 * np.pi * 26 * k)) + band(noise(s), 3000, 9000, ring=True) * .05


@loop
def LoopPulse():
    """being shot at: the blood in the ears, and the breath held behind it"""
    s = 4.8
    n = N(s)
    k = np.arange(n) / n
    x = band(noise(s), 90, 420, ring=True) * .10 * (1 + .6 * np.sin(2 * np.pi * 2 * k))
    beat = np.zeros(n + N(.6))
    for i in range(8):
        for at, g in ((0., 1.), (.17, .62)):
            b = sub(.4, 74, 44, .07, g)
            j = N(i * .6 + at + .02)
            beat[j:j + len(b)] += b
    beat[:N(.6)] += beat[n:]
    return x + beat[:n]


# =============================================================================== machines hand to hand (DHMechDuel, DHMechClash)
def oil(s, f0, f1, amp=1.):
    """hydraulics: a pump that whines from f0 to f1 under load, and the oil hissing past the valve"""
    t = T(s) / s
    f = f0 + (f1 - f0) * t ** 1.4
    e = np.minimum(T(s) / .04, 1) * np.minimum((s - T(s)) / .05, 1)
    x = sat(tone(s, f) + .5 * tone(s, f * 2.01) + .22 * tone(s, f * 4.97), 1.6) * (.8 + .2 * tone(s, 31))
    return (x * .5 + band(noise(s), 900, 5200) * .10 * (.4 + t)) * e * amp


def ton(s, f, tau, sd, deep=1.):
    """tons of steel that are struck: the plate, the hollow machine behind it, the ground"""
    x = np.zeros(N(s))
    put(x, blast(3.2 * deep), 0, 1.6)
    put(x, sub(min(s, .9), 128 / deep ** .3, 31, .05, .17 * deep, 2.5), 0, 1.5)
    put(x, struck(s, f, tau, sd, 16, .6), 0, .55)
    put(x, struck(s, f * .47, tau * 1.3, sd + 1, 9, .45), .002, .5)
    put(x, torn(.5, 5200, 210, .04, .07), .001, .9)
    return x


@snd(3, 1.7)
def FistSwing(i):
    """an arm as long as a tram goes past: the joint first, then the air it pushes"""
    s = 1.0
    x = np.zeros(N(s))
    t = T(s)
    put(x, clack(.2, 640 + 60 * i, .03, 700 + i, .8), 0, .4)
    put(x, oil(.42, 105, 260 + 30 * i, .55), .01)
    w = moving(band(noise(s), 45, 6000), 130 + 1700 * np.exp(-((t - .40) / .09) ** 2)) * np.exp(-((t - .40) / .12) ** 2)
    put(x, w, 0, 1.1)
    put(x, sub(.5, 66, 38, .1, .13), .32, .5)
    return x


@snd(4, 2.3)
def FistHit(i):
    """no blade: a steel fist into steel plate. Dent, not ring"""
    s = 1.5
    x = ton(s, 172 * (1, 1.14, .9, 1.25)[i], .13, 710 + 3 * i, 1.15)
    put(x, voice(.5, 640, 262 + 14 * i, .03, .09, 2.4), .001, .8)
    for j in range(6):                                                            # rivets and what was loose
        put(x, struck(.12, rnd(1300, 3600), .02, 720 + 9 * i + j, 5), .10 + .5 * rnd(0, 1) ** 1.3, rnd(.04, .13))
    return open_air(gate(press(x, .3, 4.5), .5, .19, 5200), .2)


@snd(1, 1.8)
def MechCharge(i):
    """two seconds: the pumps climb, plates rattle ever faster, and it locks with a knock at the top"""
    s = 2.3
    t = T(2.0)
    x = np.zeros(N(s))
    put(x, clack(.3, 420, .05, 740, 1.), 0, .6)
    put(x, oil(2.0, 62, 415) * (.25 + .75 * t / 2.), .02, 1.0)
    put(x, tone(2.0, 41 + 30 * (t / 2) ** 2) * (t / 2) * np.minimum((2. - t) / .05, 1), .02, .8)
    at, gap = .25, .23
    k = 0
    while at < 1.95:
        put(x, struck(.09, 1500 + 60 * k, .012, 742 + k % 5, 6), at, .05 + .16 * at / 2)
        at += gap
        gap = max(gap * .86, .035)
        k += 1
    put(x, clack(.3, 560, .05, 749, 1.2), 1.98, 1.1)
    return x


@snd(3, 2.1)
def MechBlock(i):
    """the guard holds: short, shut, heavy. Nothing sings"""
    s = 1.1
    x = ton(s, 214 * (1, 1.12, .91)[i], .075, 750 + 3 * i, .9)
    put(x, clack(.25, 930 + 70 * i, .03, 760 + i, .8), .055, .35)
    put(x, oil(.35, 230, 120, .4), .07)
    return gate(press(x, .3, 5), .45, .13, 4600)


@snd(2, 1.9)
def MechParry(i):
    """the brightest of them: the blow is turned aside, and the whole arm rings for a long time"""
    s = 2.6
    x = np.zeros(N(s))
    put(x, crack(.3), 0, 1.)
    put(x, blast(2.2), .001, .6)
    put(x, sub(.5, 150, 48, .03, .09, 2.), 0, .35)
    put(x, struck(s, 930 * (1, 1.12)[i], .62, 770 + i, 12, .72), 0, 1.0)
    put(x, struck(s, 1396 * (1, 1.12)[i], .48, 774 + i, 8, .66), .004, .55)
    d = .34                                                                       # edge along edge
    put(x, band(noise(d), 2200, 11000) * np.sin(np.pi * T(d) / d) ** 2 * (.6 + .4 * tone(d, 74 + 90 * T(d))), .02, .35)
    return open_air(gate(x, .3, .14, 9000, 400), .22)


@snd(2, 2.4)
def GuardBreak(i):
    """the guard gives way: the blow, a tearing, bolts that go, and the machine sagging down"""
    s = 2.4
    x = ton(s, 138 * (1, 1.1)[i], .2, 780 + 3 * i, 1.4)
    d = .5
    put(x, band(noise(d), 240, 3400) * (.35 + .65 * smooth(N(d), 60) ** 2) * dec(d, .2, .01), .05, 1.0)
    put(x, tone(d, fall(d, 720, 205, .16) * (1 + .03 * tone(d, 23))) * dec(d, .2, .02), .06, .35)
    for j in range(5):
        put(x, clack(.15, rnd(1100, 2300), .018, 790 + 7 * i + j, .4), .09 + .07 * j + rnd(0, .03), rnd(.25, .5))
    put(x, oil(1.1, 330, 48, .7), .35)
    put(x, sub(.6, 80, 34, .06, .15), 1.32, .55)
    return open_air(gate(press(x, .3, 4), .45, .2, 5000), .24)


@snd(2, 2.5)
def ClashHit(i):
    """both blows meet: the loudest thing two machines can do. A beat of nothing, then it rolls away over the sand"""
    s = 2.8
    x = ton(s, 118 * (1, 1.09)[i], .34, 800 + 3 * i, 1.8)
    put(x, struck(s, 505 * (1, 1.09)[i], .42, 806 + i, 14, .62), 0, .55)
    put(x, blast(2.4), .006, 1.1)
    put(x, voice(.7, 880, 330, .04, .13, 2.6), .001, .8)
    put(x, shocks(.9, 1300 * np.exp(-T(.9) / .22), 1., .04, .4), .01, .30)          # a rain of sparks
    return open_air(gate(press(x, .28, 5), .6, .24, 6000), .34)


@snd(4, 1.6)
def ClashStrain(i):
    """steel under load, neither gives: it groans, slips a finger's breadth, and holds again. Called again before it is over, so it begins and ends softly"""
    s = 1.15
    t = T(s)
    e = np.sin(np.pi * np.clip(t / s, 0, 1)) ** .8
    f = (92, 104, 84, 112)[i] * (1 + .10 * smooth(N(s), 5) + .02 * smooth(N(s), 40))
    saw = sum(tone(s, f * k, k * .7) / k ** .8 for k in (1, 2, 3, 4, 6, 7, 9, 11))   # stick and slip
    x = sat(saw * (.45 + .55 * smooth(N(s), 34)), 1.5) * e * .6
    x = x + band(noise(s), 700, 4200) * smooth(N(s), 26) ** 2 * e * .55
    put(x, oil(1.05, 150 + 20 * i, 235 + 20 * i, .35), .05)
    for j in range(2):
        put(x, clack(.2, 520 * rnd(.9, 1.3), .05, 820 + 4 * i + j, .9), rnd(.2, .85), rnd(.25, .5))
    return x


@snd(1, 2.2)
def ClashWon(i):
    """she has him: his weapon is thrown wide, a long bright sweep of steel, and the ground takes the step after it"""
    s = 2.6
    x = np.zeros(N(s))
    d = .42
    put(x, band(noise(d), 1500, 9500) * (T(d) / d) ** 1.5 * (.55 + .45 * tone(d, 60 + 160 * T(d))), 0, .6)
    put(x, ton(2.0, 150, .24, 840, 1.4), .40, 1.)
    put(x, struck(2.0, 742, .55, 846, 12, .64), .40, .55)
    put(x, oil(.7, 120, 340, .5), .45)
    put(x, sub(.7, 92, 32, .06, .2), 1.05, .8)
    return open_air(gate(press(x, .3, 4), .45, .2, 6500), .28)


def write(name, x):
    with wave.open(os.path.join(OUT, 'SW_DH_%s.wav' % name), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def tell(name, x):
    e, f = np.abs(np.fft.rfft(x[:N(.12)] if name not in LOOPS else x)) ** 2, np.fft.rfftfreq(min(N(.12), len(x)) if name not in LOOPS else len(x), 1 / R)
    w = N(.05)
    rms = [np.sqrt(np.mean(x[i:i + w] ** 2)) for i in range(0, max(len(x) - w, 1), w // 2)]
    top = max(rms)
    low = next((j * .025 for j in range(rms.index(top), len(rms)) if rms[j] < top * .25), 9.)
    print('%-15s %5.2f s  loudest 50 ms %.2f  quarter of it after %.2f s  under 150 Hz %3.0f%%, 150-1000 %3.0f%%, above %3.0f%%' %
          ((name, len(x) / R, top, low) + tuple(100 * e[(f >= a) & (f < b)].sum() / e.sum() for a, b in ((0, 150), (150, 1000), (1000, 30000)))))


def make(names=None):
    for k, (f, i, drive_, fin) in S.items():
        if names and k.split('_')[0] not in names and k not in names:
            continue
        seed(sum(ord(c) * 31 ** (j % 5) for j, c in enumerate(k)) % 2 ** 31)
        if k in LOOPS:
            x = f()
            x = band(x - np.mean(x), 22, 14500, .3, ring=True)
            x = np.tanh(x / (np.std(x) * 3.4)) * .85
        else:
            x = finish(np.nan_to_num(f(i)), drive_, **fin)
        write(k, x)
        tell(k, x)


if __name__ == '__main__':
    make(set(sys.argv[sys.argv.index('--') + 1:]) if '--' in sys.argv else None)
