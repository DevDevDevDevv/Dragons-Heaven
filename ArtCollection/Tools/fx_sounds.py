"""The sounds of the war machines and of Dragon's Fire, made from noise and sines: nothing recorded, nothing bought.
Run: run.ps1 fx_sounds.py [names]   writes ArtCollection/FX/Sounds/SW_DH_*.wav (mono, 44.1 kHz, 16 bit)"""
import os, sys, wave
import numpy as np

R = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'FX', 'Sounds')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1988)


def T(s):
    return np.arange(int(s * R)) / R


def noise(s):
    return rng.standard_normal(int(s * R))


def band(x, lo=0, hi=20000, soft=.35):
    """keeps lo..hi Hz with soft shoulders (in octaves)"""
    f = np.fft.rfftfreq(len(x), 1 / R)
    lf = np.log2(np.maximum(f, 1e-3))
    g = np.ones_like(f)
    if lo > 0:
        g *= 1 / (1 + np.exp(-(lf - np.log2(lo)) / soft * 2.2))
    g *= 1 / (1 + np.exp((lf - np.log2(hi)) / soft * 2.2))
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def sweep_low(x, f0, f1, tau):
    """a low pass that closes from f0 to f1: done by cross-fading a stack of filtered copies"""
    n = 9
    fs = np.geomspace(f0, f1, n)
    t = np.arange(len(x)) / R
    cur = f1 + (f0 - f1) * np.exp(-t / tau)
    pos = np.clip(np.log(cur / f0) / np.log(f1 / f0) * (n - 1), 0, n - 1)
    out = np.zeros_like(x)
    for i, f in enumerate(fs):
        out += band(x, 0, f) * np.clip(1 - np.abs(pos - i), 0, 1)
    return out


def decay(s, tau, attack=.002):
    t = T(s)
    return np.minimum(t / max(attack, 1e-5), 1) * np.exp(-t / tau)


def tone(s, f, ph=0):
    """f: number or an array of frequencies over time"""
    f = np.broadcast_to(np.asarray(f, float), (int(s * R),))
    return np.sin(2 * np.pi * np.cumsum(f) / R + ph)


def drop(s, f0, f1, tau):
    return f1 + (f0 - f1) * np.exp(-T(s) / tau)


def put(dst, x, at=0., g=1.):
    i = int(at * R)
    n = min(len(x), len(dst) - i)
    if n > 0:
        dst[i:i + n] += x[:n] * g
    return dst


def room(x, s=1.2, wet=.3, hi=3500, pre=.02):
    """the desert gives little back: a soft wash and no clear echo"""
    n = band(noise(s), 90, hi) * np.exp(-T(s) / (s * .24))
    n /= np.sqrt(np.sum(n ** 2))
    L = len(x) + len(n)
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(n, L), L)
    y = np.concatenate([np.zeros(int(pre * R)), y])
    out = np.zeros(len(y))
    out[:len(x)] += x
    return out + y * wet


def drive(x, k):
    return np.tanh(x * k) / np.tanh(k)


def rough(s, rate, depth=.5):
    n = band(noise(s), 0, rate, .5)
    n /= np.max(np.abs(n)) + 1e-9
    return 1 + depth * n


def metal(s, partials, tau, seed=0):
    r = np.random.default_rng(seed)
    y = np.zeros(int(s * R))
    for i, f in enumerate(partials):
        y += tone(s, f * r.uniform(.995, 1.005), r.uniform(0, 6)) * np.exp(-T(s) / (tau / (1 + i * .35))) / (1 + i * .5)
    return y


def boom(s, body, crack, tail, f0=95, f1=26, k=3.0):
    """an explosion: a snap, a chest-deep drop, a torn roar that closes, falling grit"""
    x = np.zeros(int(s * R))
    put(x, band(noise(.09), 700, 15000) * decay(.09, .014, .0005), 0, crack)
    put(x, tone(s, drop(s, f0, f1, .16)) * decay(s, body * .55, .003), 0, 1.5)
    roar = sweep_low(noise(s), 7000, 160, body * .30) * decay(s, body, .004) * rough(s, 28, .7)
    put(x, roar / (np.std(roar) * 4 + 1e-9), 0, 1.6)
    rum = band(noise(s), 22, 130) * np.minimum(T(s) / .08, 1) * np.exp(-T(s) / tail) * rough(s, 6, .8)
    put(x, rum / (np.std(rum[:R]) * 4 + 1e-9), 0, .9)
    grit = band(noise(s), 1800, 9000) * (rng.random(int(s * R)) < .004) * np.exp(-((T(s) - tail * .5) / (tail * .45)) ** 2)
    grit = np.convolve(grit, np.exp(-np.arange(300) / 60), 'same')
    put(x, grit, 0, .10)
    return drive(x * .7, k)


def servo(s, f0, f1, g=1.):
    t = T(s)
    f = f0 + (f1 - f0) * np.sin(np.pi * t / s) ** .7
    y = tone(s, f) * .5 + tone(s, f * 2.01) * .25 + tone(s, f * 3.02) * .12
    y += band(noise(s), 900, 4200) * .06
    return y * np.sin(np.pi * np.clip(t / s, 0, 1)) ** .4 * g


def clank(s=.5, base=310, tau=.13, seed=1, thud=1.):
    x = metal(s, [base * r for r in (1, 1.51, 2.27, 2.93, 4.11, 5.43)], tau, seed) * .35
    put(x, band(noise(.05), 300, 9000) * decay(.05, .008, .0005), 0, .6)
    put(x, tone(s, drop(s, 130, 55, .03)) * decay(s, .07), 0, thud)
    return x


S = {}


def snd(f):
    S[f.__name__] = f
    return f


# ---------------------------------------------------------------- guns
@snd
def GunAuto():
    x = np.zeros(int(.42 * R))
    put(x, tone(.3, drop(.3, 210, 58, .025)) * decay(.3, .055, .0008), 0, 1.4)
    put(x, sweep_low(noise(.4), 9000, 500, .03) * decay(.4, .045, .0005), 0, .55)
    put(x, metal(.2, [1240, 1980, 3120], .035, 3), .018, .16)
    return room(drive(x, 3), .5, .22)


@snd
def GunShell():
    x = boom(1.9, .30, 1.0, .55, 150, 38, 3.4)
    put(x, clank(.5, 260, .11, 4), .34, .20)
    return room(x, 1.4, .30)


@snd
def GunSiege():
    x = boom(3.6, .55, 1.3, 1.3, 125, 26, 4.2)
    put(x, clank(.8, 150, .22, 5, 1.6), .62, .30)
    put(x, band(noise(1.1), 500, 5000) * np.sin(np.pi * T(1.1) / 1.1) ** 2, .8, .05)
    return room(x, 2.4, .36, 2600)


@snd
def GunMortar():
    x = np.zeros(int(1.3 * R))
    put(x, tone(1.0, drop(1.0, 175, 62, .06)) * decay(1.0, .16, .002), 0, 1.6)
    put(x, band(tone(.7, 118) + noise(.7) * .5, 80, 900) * decay(.7, .11), .004, .7)
    put(x, clank(.4, 420, .07, 6, .3), 0, .25)
    return room(drive(x, 2.4), .9, .28)


@snd
def MissileOut():
    x = np.zeros(int(1.0 * R))
    put(x, tone(.4, drop(.4, 160, 70, .04)) * decay(.4, .08), 0, 1.0)
    put(x, band(noise(.9), 500, 7500) * decay(.9, .20, .006) * rough(.9, 60, .4), 0, .5)
    return room(drive(x, 2), .6, .2)


@snd
def MissileLight():
    n = band(noise(1.6), 180, 6000) * np.minimum(T(1.6) / .05, 1) * np.exp(-T(1.6) / .55) * rough(1.6, 70, .6)
    return drive(n * .5 + tone(1.6, drop(1.6, 160, 90, .5)) * decay(1.6, .5, .05) * .3, 2)


@snd
def Beam():
    s = 1.7
    t = T(s)
    e = np.minimum(t / .02, 1) * np.where(t < 1.15, 1, np.exp(-(t - 1.15) / .14))
    f = 96 + 5 * np.sin(2 * np.pi * 31 * t)
    y = sum(np.sign(tone(s, f * k)) / k for k in (1, 2.01, 3.99)) * .22
    y = band(y, 60, 3600) + tone(s, 1460 + 160 * np.sin(2 * np.pi * 47 * t)) * .16 + band(noise(s), 1500, 11000) * .16 * rough(s, 90, .8)
    x = y * e
    put(x, band(noise(.12), 500, 15000) * decay(.12, .02, .0005), 0, .8)
    return room(drive(x, 2.2), .9, .2)


# ---------------------------------------------------------------- blasts
@snd
def BlastSmall():
    return room(boom(.9, .13, .8, .25, 170, 55, 2.6), .6, .2)


@snd
def BlastMissile():
    return room(boom(2.4, .34, .9, .8, 120, 36, 3.2), 1.6, .32)


@snd
def BlastShell():
    return room(boom(3.4, .52, 1.0, 1.2, 105, 30, 3.8), 2.2, .36)


@snd
def BlastSiege():
    x = boom(6.2, .95, 1.2, 2.2, 88, 22, 4.6)
    put(x, boom(4.5, .7, .3, 1.8, 62, 20, 3), .19, .5)
    return room(x, 3.6, .40, 2200)


@snd
def Slam():
    x = np.zeros(int(2.2 * R))
    put(x, tone(1.4, drop(1.4, 98, 27, .09)) * decay(1.4, .30, .002), 0, 1.7)
    put(x, sweep_low(noise(2.2), 3200, 160, .12) * decay(2.2, .30, .004) * rough(2.2, 30, .6), 0, .7)
    put(x, band(noise(2.0), 1500, 7000) * np.minimum(T(2.0) / .12, 1) * np.exp(-T(2.0) / .5), .05, .10)
    put(x, clank(.7, 170, .16, 7, .8), .01, .35)
    return room(drive(x, 3), 1.2, .28)


# ---------------------------------------------------------------- blades
@snd
def Swing():
    s = .95
    t = T(s)
    e = np.exp(-((t - .42) / .17) ** 2)
    x = band(noise(s), 160, 1500) * e * .7 + band(noise(s), 1200, 5200) * np.exp(-((t - .46) / .09) ** 2) * .4
    put(x, servo(.6, 190, 420, .16), 0)
    return drive(x, 2)


@snd
def Clash():
    x = clank(1.6, 205, .42, 8, 1.8) + clank(1.6, 333, .30, 9, .5) * .6
    put(x, band(noise(.5), 1500, 14000) * decay(.5, .07, .0005), 0, .7)
    put(x, tone(.9, drop(.9, 110, 38, .06)) * decay(.9, .2), 0, 1.0)
    return room(drive(x, 3), 1.2, .28)


@snd
def SwordDraw():
    """two latches fall open, the slab slides off its hooks and rings"""
    s = 1.9
    x = np.zeros(int(s * R))
    put(x, clank(.4, 430, .06, 21, .5), .02, .6)
    put(x, clank(.4, 390, .06, 22, .5), .11, .6)
    d = .55
    e = np.sin(np.pi * np.clip(T(d) / d, 0, 1)) ** .6
    scrape = (band(noise(d), 1400, 7000) * .5 + band(noise(d), 300, 1100) * .4) * e * rough(d, 55, .6)
    put(x, scrape, .24, .55)
    put(x, tone(d, 620 + 420 * T(d) / d) * e * .12, .24)
    put(x, metal(1.2, [288, 471, 803, 1290, 1922], .55, 23) * .30, .62)
    put(x, servo(.7, 120, 260, .22), .10)
    return room(drive(x, 1.8), 1.0, .22)


@snd
def SwordHome():
    """back down the hooks; it drops home and the latches bite"""
    s = 1.7
    x = np.zeros(int(s * R))
    d = .60
    e = np.sin(np.pi * np.clip(T(d) / d, 0, 1)) ** .7
    put(x, (band(noise(d), 900, 4800) * .5 + band(noise(d), 200, 900) * .5) * e * rough(d, 45, .6), .18, .5)
    put(x, servo(.8, 230, 120, .20), .05)
    put(x, clank(.8, 150, .16, 24, 1.6), .74, 1.0)
    put(x, clank(.4, 410, .06, 25, .4), .90, .55)
    put(x, clank(.4, 440, .06, 26, .4), .98, .55)
    return room(drive(x, 2.0), 1.0, .24)


@snd
def SwordHeat():
    """the elements in the blade take the current: a hum that climbs, crackling dust"""
    s = 1.7
    t = T(s)
    up = np.clip(t / 1.2, 0, 1)
    x = drive(tone(s, 58 + 34 * up) + .5 * tone(s, 117 + 66 * up) + .25 * tone(s, 233 + 140 * up), 2.4) * up ** .7 * .5
    x += band(noise(s), 2200, 9500) * up ** 2 * .16 * rough(s, 18, .8)
    x += np.convolve((rng.random(len(t)) < .0016 * up) * rng.uniform(-1, 1, len(t)), np.exp(-np.arange(160) / 22), 'same') * .6
    put(x, servo(.8, 90, 210, .25), 0)
    return drive(x * np.exp(-np.maximum(t - 1.3, 0) / .12), 1.6)


@snd
def SwordSwing():
    """seven metres of steel through the air: a deep push, a tearing edge behind it"""
    s = 1.0
    t = T(s)
    g = lambda c, w: np.exp(-((t - c) / w) ** 2)
    x = band(noise(s), 60, 420) * g(.30, .13) * 1.1 + band(noise(s), 420, 1900) * g(.33, .09) * .55 + band(noise(s), 2200, 7000) * g(.36, .055) * .28
    x += tone(s, drop(s, 170, 70, .25)) * g(.31, .11) * .5
    put(x, metal(.8, [288, 471, 803], .25, 23) * .06, .34)
    put(x, servo(.5, 160, 340, .12), 0)
    return drive(x, 2.2)


# ---------------------------------------------------------------- the machine itself
@snd
def Step():
    x = np.zeros(int(1.0 * R))
    put(x, tone(.7, drop(.7, 92, 34, .05)) * decay(.7, .13, .003), 0, 1.5)
    put(x, sweep_low(noise(.8), 2400, 180, .06) * decay(.8, .12, .003), 0, .55)
    put(x, band(noise(.6), 1800, 7500) * np.minimum(T(.6) / .03, 1) * np.exp(-T(.6) / .13), .03, .10)
    put(x, clank(.35, 240, .06, 10, .2), .012, .22)
    put(x, servo(.36, 130, 230, .10), .30)
    return room(drive(x, 2.4), .5, .16)


@snd
def LandHeavy():
    x = boom(2.3, .30, .25, .8, 84, 25, 3.2)
    put(x, clank(.9, 140, .22, 11, 1.2), .015, .5)
    put(x, clank(.6, 260, .12, 12, .3), .11, .25)
    put(x, band(noise(.9), 700, 6000) * np.sin(np.pi * np.clip(T(.9) / .9, 0, 1)) ** .6, .28, .09)
    return room(x, 1.4, .28)


@snd
def Jump():
    x = np.zeros(int(1.7 * R))
    put(x, servo(.32, 110, 330, .30), 0)
    put(x, clank(.4, 220, .08, 13, 1.0), .10, .5)
    put(x, band(noise(1.5), 120, 4200) * np.minimum(T(1.5) / .05, 1) * np.exp(-T(1.5) / .42) * rough(1.5, 50, .6), .14, .7)
    put(x, tone(1.2, drop(1.2, 105, 48, .2)) * decay(1.2, .35, .03), .14, .8)
    return room(drive(x, 2.3), .9, .2)


@snd
def BoostStart():
    x = np.zeros(int(1.5 * R))
    put(x, band(noise(1.5), 140, 6500) * np.minimum(T(1.5) / .025, 1) * np.exp(-T(1.5) / .38) * rough(1.5, 65, .6), 0, .8)
    put(x, tone(1.0, drop(1.0, 150, 60, .12)) * decay(1.0, .28, .01), 0, 1.0)
    put(x, band(noise(.05), 800, 9000) * decay(.05, .01), 0, .6)
    return room(drive(x, 2.6), .8, .18)


@snd
def Dodge():
    x = np.zeros(int(.95 * R))
    put(x, band(noise(.9), 220, 8000) * np.minimum(T(.9) / .008, 1) * np.exp(-T(.9) / .15) * rough(.9, 80, .5), 0, 1.0)
    put(x, tone(.6, drop(.6, 210, 66, .05)) * decay(.6, .13, .003), 0, 1.1)
    put(x, servo(.3, 260, 520, .10), .12)
    return room(drive(x, 2.8), .6, .18)


@snd
def Brace():
    x = np.zeros(int(1.2 * R))
    put(x, servo(.5, 150, 290, .30), 0)
    put(x, clank(.5, 190, .10, 14, 1.2), .46, .7)
    put(x, clank(.4, 280, .07, 15, .6), .60, .4)
    return room(drive(x, 1.8), .5, .16)


@snd
def Breech():
    x = np.zeros(int(1.5 * R))
    put(x, clank(.4, 330, .07, 16, .7), 0, .6)
    put(x, servo(.4, 210, 340, .18), .12)
    put(x, clank(.4, 250, .09, 17, 1.0), .56, .6)
    put(x, clank(.5, 180, .12, 18, 1.5), .82, .8)
    put(x, band(noise(.5), 1500, 7000) * decay(.5, .12, .02), .84, .12)
    return room(drive(x, 1.9), .5, .16)


@snd
def Overheat():
    s = 1.9
    x = band(noise(s), 1100, 9000) * np.minimum(T(s) / .03, 1) * np.exp(-T(s) / .55) * .7
    for i in range(3):
        put(x, band(np.sign(tone(.14, 620)), 300, 3000) * decay(.14, .2, .004), .05 + i * .22, .28)
    return drive(x, 1.8)


@snd
def Stagger():
    x = clank(1.3, 150, .34, 19, 1.8)
    put(x, clank(.7, 270, .14, 20, .6), .13, .7)
    put(x, servo(.8, 330, 95, .30), .1)
    return room(drive(x, 2.6), .8, .22)


@snd
def PowerUp():
    s = 2.3
    t = T(s)
    f = 42 + 150 * (t / s) ** 1.5
    x = (tone(s, f) * .5 + tone(s, f * 2.005) * .3 + tone(s, f * 5.01) * .12 + band(noise(s), 300, 2600) * .10) * np.minimum(t / .3, 1) * np.minimum((s - t) / .5, 1)
    put(x, clank(.5, 200, .1, 21, 1.4), .05, .6)
    for i, f in enumerate((660, 880)):
        put(x, tone(.16, f) * decay(.16, .07, .004), 1.35 + i * .15, .22)
    return drive(x, 1.6)


@snd
def Lock():
    x = np.zeros(int(.34 * R))
    for i in range(2):
        put(x, (tone(.09, 1380) + .3 * tone(.09, 2760)) * decay(.09, .05, .002), i * .11, .4)
    return x


@snd
def Sweep():
    s = 1.5
    t = T(s)
    x = tone(s, 520 + 900 * (t / s) ** 2) * np.sin(np.pi * t / s) ** 1.5 * .4
    for i in range(4):
        put(x, tone(.2, 1760) * decay(.2, .05, .002), .2 + i * .28, .18 * (1 - i * .18))
    return room(x, 1.0, .35, 6000)


@snd
def Gather():
    s = 1.3
    t = T(s)
    f = 120 * 2 ** (2.3 * t / s)
    return drive((tone(s, f) * .4 + band(np.sign(tone(s, f * 1.5)), 200, 5000) * .15 + band(noise(s), 1800, 9000) * .2 * (t / s)) * (t / s) ** .8 * np.minimum((s - t) / .03, 1), 1.8)


@snd
def Spark():
    s = .5
    n = (rng.random(int(s * R)) < .012 * np.exp(-T(s) / .1)) * rng.standard_normal(int(s * R))
    x = band(np.convolve(n, np.exp(-np.arange(200) / 25), 'same'), 700, 14000) + band(noise(s), 2500, 14000) * decay(s, .03, .0005) * .5
    return drive(x, 2.4)


# ---------------------------------------------------------------- Dragon's Fire
@snd
def DragonCharge():
    """4.2 seconds, to the moment of the shot: the gate, the barrel, the hood, then a voice that climbs out of the ground"""
    s = 4.2
    t = T(s)
    x = np.zeros(int(s * R))
    put(x, servo(.5, 120, 230, .35), .05)
    put(x, clank(.6, 170, .12, 31, 1.6), .52, .8)
    put(x, servo(.6, 150, 320, .35), .70)
    put(x, clank(.8, 125, .20, 32, 2.0), 1.26, 1.0)
    put(x, clank(.5, 260, .10, 33, .8), 1.55, .5)
    for i in range(3):
        put(x, clank(.3, 380 + 40 * i, .06, 34 + i, .4), 1.95 + .35 * i, .35)
    q = np.clip((t - 1.2) / 3.0, 0, 1)
    f = 34 * 2 ** (3.1 * q ** 1.4)
    voice = tone(s, f) * .5 + tone(s, f * 1.498) * .28 + tone(s, f * 2.01) * .3 + tone(s, f * 4.03) * .16 + tone(s, f * 7.9) * .07
    voice *= 1 + .5 * q * np.sin(2 * np.pi * np.cumsum(5 + 24 * q) / R)
    put(x, voice * q ** 1.1, 0, 1.0)
    put(x, band(noise(s), 900, 9000) * q ** 3, 0, .35)
    n = (rng.random(len(t)) < .0011 * q) * rng.standard_normal(len(t))
    put(x, band(np.convolve(n, np.exp(-np.arange(500) / 70), 'same'), 700, 13000), 0, 1.1)
    # everything holds its breath just before
    return drive(x, 2.0) * np.where(t > 4.08, np.exp(-(t - 4.08) / .03), 1)


@snd
def DragonFire():
    x = boom(6.0, .9, 1.6, 2.2, 140, 24, 5.0)
    s = 2.2
    scream = sum(tone(s, drop(s, f, f * .28, .5)) / (i + 1) for i, f in enumerate((1900, 1270, 2850, 3790)))
    put(x, scream * decay(s, .5, .004) * rough(s, 80, .6), .0, .35)
    put(x, band(noise(3.0), 300, 7000) * decay(3.0, .7, .02) * rough(3.0, 40, .8), .02, .30)
    put(x, clank(1.4, 110, .4, 37, 2.0), .9, .25)
    return room(drive(x, 2.2), 4.0, .42, 2400)


@snd
def DragonCrack():
    s = 2.6
    x = np.zeros(int(s * R))
    put(x, band(noise(.3), 400, 16000) * decay(.3, .035, .0004), 0, 1.6)
    for i in range(26):
        put(x, band(noise(.12), 900, 15000) * decay(.12, .02, .0004), .03 + rng.exponential(.38), rng.uniform(.1, .6))
    put(x, tone(1.0, drop(1.0, 220, 40, .06)) * decay(1.0, .2, .001), 0, 1.3)
    return room(drive(x, 3), 3.0, .4, 5000)


@snd
def DragonBlast():
    """17 seconds: the blow, a second one as the air comes back, and a roar that walks away over the desert"""
    s = 17.
    t = T(s)
    x = boom(s, 1.9, .5, 5.5, 60, 17, 4.5)
    put(x, boom(12., 1.7, .1, 4.5, 44, 16, 3.5), .55, .8)
    put(x, tone(s, 27 + 3 * np.sin(2 * np.pi * .4 * t)) * np.minimum(t / .5, 1) * np.exp(-t / 4.2), 0, .7)
    wind = band(noise(s), 140, 1900) * np.exp(-((t - 3.2) / 2.0) ** 2) * rough(s, 5, .7)
    put(x, wind / (np.std(wind) * 5), 0, .34)
    back = band(noise(s), 200, 1200) * np.exp(-((t - 7.5) / 2.4) ** 2) * rough(s, 4, .7)
    put(x, back / (np.std(back) * 6), 0, .2)
    return room(drive(x, 1.8), 5.0, .4, 1500)


# ---------------------------------------------------------------- the main menu
def sheet(s, up):
    """a big sheet of paper drawn across a table: a soft rush with small crackles in it"""
    t = T(s)
    k = t / s
    body = band(noise(s), 500, 5200) * np.sin(np.pi * k ** (.6 if up else 1.5)) ** 1.6 * rough(s, 14, .5)
    x = body / np.std(body) * .2
    r = np.random.default_rng(8 + up)
    for at in np.sort(r.uniform(.12, .8, 16)) * s:
        put(x, band(noise(.03), 1400, 7000) * decay(.03, .006), at, r.uniform(.05, .22))
    return room(x, .5, .16, 3200)


@snd
def PaperOpen():
    return sheet(1.5, True)


@snd
def PaperClose():
    return sheet(1.1, False)


@snd
def PenTick():
    """the nib set down on paper"""
    x = np.zeros(int(.16 * R))
    put(x, band(noise(.05), 900, 5200) * decay(.05, .009), 0, .8)
    put(x, tone(.06, drop(.06, 420, 240, .02)) * decay(.06, .014), 0, .5)
    put(x, band(noise(.09), 2200, 7000) * decay(.09, .03, .01), .03, .16)
    return x


# ---------------------------------------------------------------- blows by hand
def thump(s, f0, f1, tau, skin, cloth, seed):
    """a fist or a foot on a dressed body: a slap of skin, cloth giving way, and the dull weight behind it"""
    global rng
    rng = np.random.default_rng(seed)
    x = np.zeros(int(s * R))
    put(x, band(noise(.035), 900, 6500) * decay(.035, .007, .0004), 0, skin * 3.2)
    put(x, band(noise(.12), 260, 2400) * decay(.12, .024, .001), .001, cloth * 3.0)
    put(x, tone(s, drop(s, f0, f1, .035)) * decay(s, tau, .0015), 0, 1.25)
    put(x, band(noise(s), 60, 420) * decay(s, tau * .8, .002), 0, .9)
    return room(drive(x * .9, 1.8), .35, .10, 2600, .008)


@snd
def HitLight1():
    return thump(.30, 190, 82, .050, .60, .75, 11)


@snd
def HitLight2():
    return thump(.30, 170, 74, .055, .45, .95, 12)


@snd
def HitLight3():
    return thump(.32, 205, 78, .060, .75, .70, 13)


@snd
def HitHeavy1():
    return thump(.55, 150, 46, .105, .70, 1.10, 14)


@snd
def HitHeavy2():
    return thump(.55, 135, 42, .115, .55, 1.25, 15)


@snd
def HitGuard():
    """forearms take it: harder, shorter, no depth"""
    global rng
    rng = np.random.default_rng(16)
    x = np.zeros(int(.25 * R))
    put(x, band(noise(.03), 1400, 7500) * decay(.03, .005, .0004), 0, .8)
    put(x, band(noise(.10), 420, 2600) * decay(.10, .016, .0008), 0, 1.)
    put(x, tone(.2, drop(.2, 260, 150, .02)) * decay(.2, .028), 0, .6)
    return room(x, .3, .10, 2800, .006)


@snd
def HitHook():
    """the salvage hook: the same weight with iron in it"""
    x = thump(.6, 165, 52, .10, .7, 1., 17)
    y = metal(.6, (1240, 1890, 2710, 3960), .05, 5) * .16
    return put(x, y, .002)


def whoosh(s, lo, hi, peak, seed):
    global rng
    rng = np.random.default_rng(seed)
    t = T(s) / s
    env = np.where(t < peak, (t / peak) ** 2.4, np.maximum(1 - (t - peak) / (1 - peak), 0) ** 1.8)
    x = np.zeros(int(s * R))
    for i, f in enumerate(np.geomspace(lo, hi, 6)):
        w = np.exp(-((env - (i + .5) / 6) / .28) ** 2)
        x += band(noise(s), f * .7, f * 1.5) * w * env / (1 + i * .3)
    return x


@snd
def SwingLight():
    return whoosh(.20, 420, 2400, .55, 21)


@snd
def SwingHeavy():
    return whoosh(.36, 220, 1700, .60, 22)


@snd
def BodyFall():
    """a body on packed sand: hips, shoulder, a hand after them"""
    x = np.zeros(int(.9 * R))
    put(x, thump(.5, 120, 40, .10, .1, 1.2, 23), 0, 1.)
    put(x, thump(.4, 140, 55, .07, .15, 1., 24), .10, .55)
    put(x, thump(.25, 190, 90, .04, .3, .6, 25), .24, .22)
    put(x, band(noise(.5), 1500, 7000) * decay(.5, .12, .02), .02, .10)
    return x


# ---------------------------------------------------------------- the city: loops without a seam
LOOPS = set()


def loop(f):
    LOOPS.add(f.__name__)
    return snd(f)


def turn(dst, x, at, g=1.):
    """adds x at a moment of a loop; what runs past its end goes on at its beginning"""
    i = (int(at * R) + np.arange(len(x))) % len(dst)
    np.add.at(dst, i, x * g)
    return dst


def soft_room(x, s, wet, hi):
    """a room for a loop: the wash too comes round again"""
    n = band(noise(s), 90, hi) * np.exp(-T(s) / (s * .24))
    n /= np.sqrt(np.sum(n ** 2))
    k = np.zeros(len(x))
    k[:len(n)] = n
    return x + wet * np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(k), len(x))


VOWELS = ((700, 1150, 2500), (420, 1950, 2600), (300, 2200, 2900), (480, 880, 2450), (330, 760, 2300), (560, 1500, 2500))


def babble(s, voices, seed, near=.0):
    """people talking a street away: no words, only the tune of many voices"""
    r = np.random.default_rng(seed)
    x = np.zeros(int(s * R))
    for v in range(voices):
        f0 = r.uniform(95, 140) if v % 2 else r.uniform(175, 235)
        gain = r.uniform(.25, 1.) ** 1.5
        at = r.uniform(0, s)
        end = at + s
        while at < end:
            n = int(r.integers(3, 11))                                      # a phrase, then a breath
            for q in range(n):
                d = r.uniform(.09, .24)
                p = f0 * (1.12 - .25 * q / n + r.uniform(-.07, .07))
                src = np.zeros(int(d * R))
                for h in range(1, 16):
                    src += tone(d, np.linspace(p, p * r.uniform(.9, 1.05), len(src)), r.uniform(0, 6)) / h
                y = np.zeros(len(src))
                for j, F in enumerate(VOWELS[r.integers(len(VOWELS))]):
                    y += band(src, F * .84, F * 1.19, .22) * (1., .55, .2)[j]
                y *= np.sin(np.pi * np.arange(len(y)) / len(y)) ** .6
                turn(x, y, at % s, gain)
                if r.random() < .35:
                    turn(x, band(r.standard_normal(int(.05 * R)), 2500, 6500) * decay(.05, .02, .01), at % s, gain * .10)
                at += d * r.uniform(.8, 1.25)
            at += r.uniform(.4, 2.6)
    return x


@loop
def LoopCrowd():
    global rng
    rng = np.random.default_rng(31)
    s = 14.
    x = soft_room(babble(s, 13, 31), 1.6, .85, 2600)
    r = np.random.default_rng(32)
    for i in range(70):                                                     # steps
        turn(x, band(r.standard_normal(int(.05 * R)), 200, 1700) * decay(.05, .012), r.uniform(0, s), r.uniform(.05, .22))
    return x


@loop
def LoopMarket():
    """the same with pots, knives and a pan in it"""
    global rng
    rng = np.random.default_rng(33)
    s = 13.
    x = babble(s, 17, 34)
    r = np.random.default_rng(35)
    for i in range(26):
        turn(x, metal(.35, r.uniform(1100, 2600) * np.array((1, 1.63, 2.4)), r.uniform(.02, .08), int(r.integers(99))), r.uniform(0, s), r.uniform(.04, .16))
    for b in range(5):                                                      # a knife on a board
        t0 = r.uniform(0, s)
        for i in range(int(r.integers(4, 9))):
            turn(x, thump(.12, 420, 260, .015, .3, .4, 40 + i), t0 + i * .17, .22)
    siz = band(np.random.default_rng(36).standard_normal(int(s * R)), 3500, 9000)
    siz *= .5 + .5 * np.sin(2 * np.pi * np.arange(len(siz)) / len(siz) * 3) ** 2
    x += siz * .012
    return soft_room(x, 1.1, .5, 3000)


@loop
def LoopWorks():
    """the foundry quarter: a blower, a slow press, hammers far off, a hiss of steam"""
    global rng
    rng = np.random.default_rng(37)
    s = 12.
    n = int(s * R)
    t = np.arange(n) / R
    x = sum(np.sin(2 * np.pi * round(f * s) / s * t + i) / (1 + i) for i, f in enumerate((49, 98, 147, 221, 294))) * .16
    x += band(noise(s), 60, 420) * .30
    for i in range(6):
        turn(x, thump(.9, 90, 34, .22, .2, 1.2, 60 + i), i * 2., .75)
        turn(x, band(noise(.7), 2200, 9000) * decay(.7, .16, .03), i * 2. + .35, .10)
    r = np.random.default_rng(38)
    for b in range(4):
        t0 = r.uniform(0, s)
        for i in range(5):
            turn(x, metal(.6, r.uniform(.97, 1.03) * np.array((740, 1180, 1960, 2840)), .10, 7), t0 + i * .52, .13)
    return soft_room(x, 2.0, .5, 2400)


@loop
def LoopWater():
    """a fountain: a rush and many small drops"""
    global rng
    rng = np.random.default_rng(39)
    s = 8.
    x = band(noise(s), 500, 6500) * .30 + band(noise(s), 150, 900) * .22
    r = np.random.default_rng(40)
    for i in range(700):
        f = r.uniform(500, 2300)
        turn(x, tone(.05, drop(.05, f * .7, f, .02)) * decay(.05, .010, .002), r.uniform(0, s), r.uniform(.02, .16))
    return x


@loop
def LoopTram():
    """the tram on its rail: a hum that carries, wheels, wind on the roof"""
    global rng
    rng = np.random.default_rng(41)
    s = 6.
    n = int(s * R)
    t = np.arange(n) / R
    x = sum(np.sin(2 * np.pi * round(f * s) / s * t + i * 1.7) / (1 + .8 * i) for i, f in enumerate((86, 172, 259, 344, 517, 689))) * .22
    x *= 1 + .12 * np.sin(2 * np.pi * 9 / s * t)
    x += band(noise(s), 200, 1400) * .24
    for i in range(12):
        turn(x, thump(.2, 180, 90, .03, .3, .5, 70 + i % 3), i * .5, .22)
        turn(x, thump(.2, 180, 90, .03, .3, .5, 80 + i % 3), i * .5 + .11, .16)
    return x


@loop
def LoopWind():
    """wind between houses, sand ticking on shutters"""
    global rng
    rng = np.random.default_rng(42)
    s = 15.
    n = int(s * R)
    k = np.arange(n) / n
    a = .55 + .3 * np.sin(2 * np.pi * k) + .15 * np.sin(2 * np.pi * 3 * k + 1)
    x = band(noise(s), 120, 700) * a + band(noise(s), 380, 520, .12) * a ** 3 * 1.1
    x += band(noise(s), 3500, 9000) * a ** 2 * .07
    return x


@loop
def LoopStorm():
    """a sandstorm: a deep roar that swells and sinks, a whistle round every corner, and sand against the ear without end"""
    global rng
    rng = np.random.default_rng(45)
    s = 17.
    n = int(s * R)
    k = np.arange(n) / n
    a = .62 + .24 * np.sin(2 * np.pi * 2 * k + .4) + .14 * np.sin(2 * np.pi * 5 * k + 2)
    b = .5 + .5 * np.sin(2 * np.pi * 3 * k + 1.1)
    x = band(noise(s), 28, 190) * a * 1.5 + band(noise(s), 150, 900) * a * .75
    x += band(noise(s), 610, 700, .1) * b ** 3 * .55 + band(noise(s), 890, 985, .1) * (1 - b) ** 3 * .32
    x += band(noise(s), 2600, 11000) * a ** 2 * .24
    grit = (rng.random(n) < .006 * a) * rng.standard_normal(n)
    x += band(grit, 3000, 14000) * .9
    return x


@loop
def LoopLift():
    """four great fans under a hover tank, not quite in step, and the turbine that drives them"""
    global rng
    rng = np.random.default_rng(43)
    s = 6.
    t = np.arange(int(s * R)) / R
    lock = lambda f: round(f * s) / s                                 # a whole number of turns in the loop
    x = np.zeros(len(t))
    for i, f in enumerate((46.0, 46.5, 47.17, 48.0)):
        beat = np.sin(2 * np.pi * lock(f) * t + i * 1.9)
        x += (np.tanh(beat * 2.2) * .5 + .30 * np.sin(2 * np.pi * lock(f * 3) * t + i) + .16 * np.sin(2 * np.pi * lock(f * 7) * t + i * .6)) * .20
    air = band(noise(s), 160, 1500)
    x += air * (.26 + .10 * np.sin(2 * np.pi * lock(23.3) * t) + .05 * np.sin(2 * np.pi * lock(.5) * t))
    x += .035 * np.sin(2 * np.pi * lock(1240) * t + 1.5 * np.sin(2 * np.pi * lock(.67) * t)) + .02 * np.sin(2 * np.pi * lock(1866) * t)
    return x


@loop
def LoopSkim():
    """a speeder: two propellers against each other, light and hoarse"""
    global rng
    rng = np.random.default_rng(44)
    s = 5.
    t = np.arange(int(s * R)) / R
    lock = lambda f: round(f * s) / s
    x = np.zeros(len(t))
    for i, f in enumerate((92.0, 94.4)):
        for k, g in ((1, .30), (2, .24), (3, .15), (5, .09), (8, .05)):
            x += g * np.sin(2 * np.pi * lock(f * k) * t + i * 1.3 + k)
    x = np.tanh(x * 1.5) * .5 + band(noise(s), 500, 3200) * (.16 + .06 * np.sin(2 * np.pi * lock(46) * t))
    return x


def save_loop(name, x):
    x = x - np.mean(x)
    x = np.tanh(x / (np.std(x) * 4.2)) * .80
    with wave.open(os.path.join(OUT, "SW_DH_%s.wav" % name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print("%-13s %5.2f s, seam %.4f, level %.3f" % (name, len(x) / R, abs(x[0] - x[-1]), np.std(x)))


@snd
def Parry():
    """a blow beaten aside: one bright ring over a short hard knock"""
    global rng
    rng = np.random.default_rng(51)
    s = 1.3
    x = metal(s, [743, 1217, 1894, 2760, 3910], .34, 51) * .55 + metal(s, [371, 902], .16, 52) * .5
    put(x, band(noise(.09), 1800, 15000) * decay(.09, .012, .0003), 0, 1.1)
    put(x, tone(.22, drop(.22, 210, 84, .03)) * decay(.22, .05, .001), 0, .9)
    n = int(.5 * R)
    put(x, band((rng.random(n) < .010 * np.exp(-np.arange(n) / R / .12)) * rng.standard_normal(n), 2500, 15000), .02, 1.0)
    return room(drive(x, 1.8), .9, .22, 6000)


@snd
def TramBell():
    """two strokes on the bell under the driver's window"""
    s = 2.0
    x = np.zeros(int(s * R))
    for i, g in ((0, 1.), (1, .85)):
        put(x, metal(1.5, [1046, 2093, 2817, 4180, 5490], .42, 61 + i) * .6 + metal(1.5, [523], .5, 63) * .25, .02 + i * .26, g)
        put(x, band(noise(.03), 2500, 12000) * decay(.03, .005, .0003), .02 + i * .26, .4)
    return room(x, 1.0, .25, 6000)


def hinge(d, seed, high=1.):
    """dry wood on an iron pin: small slips, close together, that ring in the leaf"""
    r = np.random.default_rng(seed)
    x, t = np.zeros(int(d * R)), .03
    while t < d - .05:
        u = t / d
        f = high * (420 + 260 * np.sin(np.pi * u)) * r.uniform(.97, 1.03)
        n = T(.03)
        put(x, (np.sin(2 * np.pi * f * n) + .5 * np.sin(2 * np.pi * f * 2.31 * n)) * np.exp(-n / .006) * (.35 + .65 * np.sin(np.pi * u)), t, r.uniform(.5, 1.))
        t += 1 / (34 + 46 * np.sin(np.pi * u)) * r.uniform(.8, 1.25)
    return band(x, 250, 3600)


@snd
def DoorOpen():
    """the latch is lifted, and a heavy wooden leaf swings in"""
    global rng
    rng = np.random.default_rng(71)
    x = np.zeros(int(1.0 * R))
    put(x, clank(.12, 900, .02, 72, .6), .0, .30), put(x, thump(.12, 210, 120, .03, .4, .6, 73), .05, .35)
    put(x, hinge(.62, 74), .12, .26), put(x, band(noise(.6), 120, 700) * np.sin(np.pi * T(.6) / .6) ** 2, .12, .10)
    return x


@snd
def DoorShut():
    """it swings back, meets the frame, and the latch falls"""
    global rng
    rng = np.random.default_rng(75)
    x = np.zeros(int(1.1 * R))
    put(x, hinge(.42, 76, .9), .0, .20), put(x, band(noise(.5), 120, 700) * np.sin(np.pi * T(.5) / .5) ** 2, .0, .10)
    put(x, thump(.35, 130, 62, .06, .5, .7, 77), .50, .95), put(x, band(noise(.08), 300, 2400) * decay(.08, .02, .001), .50, .4)
    put(x, clank(.12, 1050, .02, 78, .6), .60, .28)
    return x


@snd
def TramDoor():
    """a breath of air, the leaves run in their groove, and meet"""
    global rng
    rng = np.random.default_rng(64)
    s = 1.7
    x = np.zeros(int(s * R))
    put(x, band(noise(.55), 1600, 9000) * decay(.55, .13, .02), .0, .55)
    d = 1.0
    e = np.sin(np.pi * np.clip(T(d) / d, 0, 1)) ** .5
    put(x, band(noise(d), 160, 900) * e * rough(d, 31, .5), .10, .55)
    put(x, servo(d, 95, 130, .16), .10)
    put(x, thump(.25, 150, 70, .04, .4, .6, 65), 1.10, .9)
    put(x, clank(.3, 300, .05, 66, .6), 1.11, .25)
    put(x, band(noise(.3), 2200, 9000) * decay(.3, .06, .01), 1.18, .25)
    return room(x, .8, .18)


@snd
def TramChime():
    """three soft notes before a stop, like wood and glass"""
    s = 2.6
    x = np.zeros(int(s * R))
    for i, f in enumerate((587.3, 740.0, 880.0)):
        n = 1.7
        y = sum(np.sin(2 * np.pi * f * m * T(n)) * np.exp(-T(n) * (2.2 + 2.4 * j)) * a for j, (m, a) in enumerate(((1, 1.), (2.01, .32), (3.9, .14))))
        put(x, y * np.minimum(T(n) / .004, 1), .02 + i * .27, .8)
    return room(x, 1.4, .30, 5000)



# ---------------------------------------------------------------- guns that people carry
def shot(s, low, snap, body, tail, bright=9000):
    """a gun in the hand, out of doors: the snap, a short push of air, and what the walls give back"""
    x = np.zeros(int(s * R))
    put(x, band(noise(.05), 900, bright + 4000) * decay(.05, .007, .0004), 0, snap)
    put(x, tone(.3, drop(.3, low, low * .34, .022)) * decay(.3, .05, .0008), 0, 1.3)
    put(x, sweep_low(noise(s), bright, 380, body) * decay(s, body * 1.3, .0006), 0, .75)
    put(x, band(noise(s), 160, 2400) * decay(s, tail, .02) * rough(s, 17, .4), .03, .10)
    return x


@snd
def FootPistol():
    x = shot(1.1, 190, 1.0, .06, .24)
    put(x, metal(.25, [980, 1660, 2710], .04, 8), .09, .08)
    return room(drive(x, 2.4), 1.0, .22)


@snd
def FootGun():
    x = shot(1.3, 135, .8, .10, .34, 7000)
    put(x, sweep_low(noise(.4), 5200, 240, .09) * decay(.4, .12, .001), .012, .6)
    return room(drive(x, 2.8), 1.1, .25)


@snd
def FootRepeater():
    x = shot(.5, 240, .9, .035, .10, 10500)
    put(x, metal(.16, [1510, 2240, 3380], .025, 5), .03, .16)
    return room(drive(x, 2.4), .5, .16)


@loop
def LoopShip():
    """the airship from outside: forty old engines that do not agree, deep enough to be felt before it is heard"""
    global rng
    rng = np.random.default_rng(61)
    s = 12.
    t = np.arange(int(s * R)) / R
    lock = lambda f: round(f * s) / s
    x = np.zeros(len(t))
    for i, f in enumerate((27.5, 27.75, 28.1, 36.7, 41.2, 41.6, 55.1)):
        w = np.sin(2 * np.pi * lock(f) * t + i * 1.7 + .5 * np.sin(2 * np.pi * lock(.17 + .08 * i) * t))
        x += np.tanh(w * 2.6) * .16 + .07 * np.sin(2 * np.pi * lock(f * 4) * t + i)
    air = band(noise(s), 70, 700)
    x += air * (.30 + .10 * np.sin(2 * np.pi * lock(.25) * t) + .06 * np.sin(2 * np.pi * lock(13.7) * t))
    x += band(noise(s), 700, 3200) * (.035 + .02 * np.sin(2 * np.pi * lock(.42) * t + 1))
    for i in range(24):                                                       # one cylinder that misses, now and then
        if i % 7 in (2, 5):
            turn(x, thump(.4, 90, 45, .06, .3, .4, 90 + i % 4), i * .5 + .08, .35)
    return x


@loop
def LoopShipIn():
    """the same inside: the walls hum, plates tick, somewhere a pump; quiet enough to talk over"""
    global rng
    rng = np.random.default_rng(62)
    s = 14.
    t = np.arange(int(s * R)) / R
    lock = lambda f: round(f * s) / s
    x = np.zeros(len(t))
    for i, (f, g) in enumerate(((55, .30), (55.5, .22), (82.4, .15), (110.3, .10), (164.9, .05), (220.6, .028))):
        x += g * np.sin(2 * np.pi * lock(f) * t + i * 1.3) * (1 + .22 * np.sin(2 * np.pi * lock(.21 + .07 * i) * t + i))
    x += band(noise(s), 90, 420) * .16 * (1 + .25 * np.sin(2 * np.pi * lock(.14) * t))
    x += band(noise(s), 900, 2600) * .012
    r = np.random.default_rng(63)
    for i in range(9):                                                        # rivets and pipes that work
        turn(x, metal(.6, [420 * q * r.uniform(.8, 1.3) for q in (1, 1.6, 2.4)], .10, i) * .5 + 0, r.uniform(0, s), r.uniform(.02, .055))
    for i in range(14):                                                       # the pump
        turn(x, band(noise(.32), 160, 900) * decay(.32, .07, .03), i * 1.0 + .3, .055)
    return x


@snd
def ShipLift():
    """it lets go of the ground: the horn twice, the engines run up, the hull groans, sand is torn away"""
    global rng
    rng = np.random.default_rng(64)
    s = 15.
    t = T(s)
    x = np.zeros(len(t))
    for at in (0., 2.2):
        h = sum(np.tanh(2. * tone(1.7, f, i)) / (1 + .5 * i) for i, f in enumerate((73.4, 92.5, 110.2, 147.1))) * .30
        put(x, h * np.minimum(T(1.7) / .12, 1) * np.minimum((1.7 - T(1.7)) / .35, 1), at)
    up = np.clip(t / 7., 0, 1) ** 1.5 * np.clip((s - t) / 5., 0, 1)
    f = 24 + 26 * np.clip(t / 9., 0, 1) ** 1.4
    x += (np.tanh(2.6 * tone(s, f)) * .40 + np.tanh(2. * tone(s, f * 1.507, 1)) * .22 + tone(s, f * 4.02) * .10) * up
    x += band(noise(s), 40, 900) * up * .75 * rough(s, 9, .4)
    x += band(noise(s), 1200, 6000) * np.exp(-((t - 6.5) / 2.6) ** 2) * .22
    for i, at in enumerate((3.6, 4.5, 5.9, 7.4)):
        put(x, sum(tone(1.4, drop(1.4, q * 1.25, q, .5), i) for q in (96 + 11 * i, 143 + 9 * i)) * decay(1.4, .5, .12), at, .17)
        put(x, clank(.8, 130 + 26 * i, .25, 20 + i, .8), at + .3, .30)
    return room(drive(x * .8, 1.7), 2.6, .32, 2500)


@snd
def ShipLand():
    """eight feet take the weight one after the other, valves blow off, the engines run down"""
    global rng
    rng = np.random.default_rng(65)
    s = 11.
    t = T(s)
    x = np.zeros(len(t))
    for i, at in enumerate((.0, .16, .30, .55, .72, .81, 1.12, 1.25)):
        put(x, tone(1.6, drop(1.6, 82, 27, .10)) * decay(1.6, .34, .004), at, .75 * (1 - .05 * i))
        put(x, clank(1.1, 92 + 13 * (i % 4), .3, 40 + i, 1.), at + .02, .36)
    f = 21 + 27 * np.exp(-t / 3.6)
    down = np.exp(-t / 3.8) * np.minimum(t / .05, 1)
    x += (np.tanh(2.2 * tone(s, f)) * .34 + tone(s, f * 3.01) * .10 + band(noise(s), 50, 700) * .35) * down
    for i, at in enumerate((1.7, 2.6, 4.3)):
        put(x, band(noise(1.5), 1500, 7500) * decay(1.5, .4, .05), at, .16 - .03 * i)
    for i, at in enumerate((2.2, 3.4, 5.6)):
        put(x, tone(1.6, drop(1.6, 150 + 20 * i, 118 + 12 * i, .6)) * decay(1.6, .5, .15), at, .10)
    return room(drive(x * .8, 1.8), 2.6, .32, 2500)


@snd
def ShipHorn():
    """last crates aboard"""
    x = sum(np.tanh(2.2 * tone(3.2, f * (1 - .012 * np.exp(-T(3.2) / .15)), i)) / (1 + .45 * i) for i, f in enumerate((73.4, 92.5, 110.2, 147.1, 220.6))) * .3
    x *= np.minimum(T(3.2) / .15, 1) * np.minimum((3.2 - T(3.2)) / .5, 1)
    return room(drive(x, 1.5), 3.0, .5, 2200)


@snd
def Radio():
    """a loudspeaker wakes: the click of the switch, its hum, two notes of a gong, then a voice in a tin horn, no word to be made out"""
    global rng
    rng = np.random.default_rng(66)
    s = 5.4
    t = T(s)
    x = np.zeros(len(t))
    put(x, band(noise(.05), 800, 9000) * decay(.05, .007, .0004), .0, .7)
    x += (tone(s, 100.) * .5 + np.tanh(3 * tone(s, 200.)) * .16 + band(noise(s), 500, 3600) * .05) * np.minimum(t / .05, 1) * np.minimum((s - t) / .12, 1) * .12
    for at, q in ((.12, 587.3), (.52, 440.)):
        put(x, metal(1.4, [q, q * 2.0, q * 3.01, q * 4.2], .42, 70) * .55, at)
    v = _murmur(77, 118, 1.0, s=4.6, rate=5.4)
    v = band(np.tanh(v / (np.max(np.abs(v)) + 1e-9) * 3.2), 480, 2900, .2)
    put(x, v[:int(3.7 * R)] * np.minimum(np.arange(int(3.7 * R)) / (.05 * R), 1), 1.35, .85)
    put(x, band(noise(.04), 700, 7000) * decay(.04, .006, .0004), s - .1, .5)
    return room(band(x, 220, 4200, .3), 1.1, .30, 2600, .05)


@snd
def Siren():
    """a hand siren is cranked up, howls, sinks and is cranked up again: three times over the whole yard"""
    global rng
    rng = np.random.default_rng(67)
    s = 13.
    t = T(s)
    turn_ = np.zeros(len(t))                                                 # how fast the drum goes
    for at, top in ((.0, 1.), (3.9, .96), (7.8, .9)):
        k = np.clip((t - at) / 1.5, 0, 1)
        fall = np.exp(-np.clip(t - at - 2.4, 0, None) / 1.9)
        turn_ = np.maximum(turn_, top * (1 - (1 - k) ** 2.2) * fall)
    f = 95 + 385 * turn_
    x = np.tanh(2.4 * tone(s, f)) * .5 + np.tanh(2. * tone(s, f * 1.2, 1)) * .34 + tone(s, f * 2.41) * .12
    x += band(noise(s), 300, 2600) * .10 * turn_
    x *= turn_ ** 1.3 * (1 + .05 * np.sin(2 * np.pi * 11 * t)) * np.minimum((s - t) / 1.2, 1)
    return room(band(x, 90, 5200), 2.4, .42, 2600, .06)


def _murmur(seed, pitch, tract, s=9., rate=4.6):
    """the melody of somebody speaking, and none of the words: a buzzing throat behind vowels that slide into each other"""
    r = np.random.default_rng(seed)
    n = int(s * R)
    x = np.zeros(n)
    vowels = np.array([(730, 1090, 2440), (530, 1840, 2480), (390, 1990, 2550), (570, 840, 2410), (440, 1020, 2240), (640, 1190, 2390)]) * tract
    at = .05
    while at < s - .55:
        words = r.integers(3, 9)                                              # a breath's worth of syllables, falling at its end
        for i in range(words):
            d = r.uniform(.75, 1.45) / rate * (1.5 if i == words - 1 else 1)
            m = int(d * R)
            t = np.arange(m) / R
            p = pitch * (1.16 - .30 * i / words + r.uniform(-.07, .10)) * (1 + .05 * np.sin(np.pi * t / d + r.uniform(0, 2))) * (1 + .012 * np.sin(2 * np.pi * 5.3 * t))
            ph = np.cumsum(p) / R
            buzz = 2 * (ph % 1) - 1
            buzz = buzz - np.convolve(buzz, np.ones(9) / 9, 'same') * .3 + r.standard_normal(m) * .05
            a, b = vowels[r.integers(6)], vowels[r.integers(6)]
            y = np.zeros(m)
            w = np.linspace(0, 1, m)
            for v, g in ((a, 1 - w), (b, w)):
                for q, (f, k) in enumerate(zip(v, (1., .55, .22))):
                    y += band(buzz, f / 1.12, f * 1.12, .12) * g * k
            env = np.minimum(t / .035, 1) * np.minimum((d - t) / .07, 1)
            k0 = int(at * R)
            m = min(m, n - k0)
            x[k0:k0 + m] += (y * env)[:m] * r.uniform(.7, 1.1)
            if r.random() < .45:                                              # a consonant hisses
                h = band(r.standard_normal(int(.07 * R)), 2500, 6500) * np.hanning(int(.07 * R)) * .10
                put(x, h, max(at - .04, 0))
            at += d * .93
            if at > s - .4:
                break
        at += r.uniform(.16, .42)
    x = band(x, 90, 3000)                                                     # heard through a wall of shelves
    return x + np.roll(x, int(.031 * R)) * .22 + np.roll(x, int(.067 * R)) * .12


@loop
def VoiceOld():
    return _murmur(71, 92, .94, rate=3.9)


@loop
def VoiceYoung():
    return _murmur(75, 138, 1.05, rate=5.3)


@loop
def LoopRain():
    """a storm over the open sea: rain in sheets on steel plates, single fat drops, wind that leans against the hull, water far below"""
    global rng
    rng = np.random.default_rng(71)
    s = 16.
    n = int(s * R)
    k = np.arange(n) / n
    a = .66 + .22 * np.sin(2 * np.pi * 2 * k + 1.) + .12 * np.sin(2 * np.pi * 5 * k + .3)
    b = .5 + .5 * np.sin(2 * np.pi * 3 * k + 2.2)
    x = band(noise(s), 1400, 7800) * a * .34 + band(noise(s), 420, 1500) * a * .30          # the sheets
    drops = (rng.random(n) < .0035 * a) * rng.standard_normal(n)
    x += band(drops, 900, 5200) * 1.5                                                       # what falls close by
    x += band((rng.random(n) < .0005) * rng.standard_normal(n), 240, 800) * 3.2             # and on hollow plates
    x += band(noise(s), 34, 170) * a * .95 + band(noise(s), 330, 392, .1) * b ** 3 * .30    # the wind
    x += band(noise(s), 60, 420) * (.5 + .5 * np.sin(2 * np.pi * 2 * k - .8)) ** 2 * .55    # the swell
    return x


@snd
def Thunder():
    """far off over the water: no crack, a door that rolls shut behind the clouds"""
    global rng
    rng = np.random.default_rng(72)
    s = 9.
    t = T(s)
    x = band(noise(s), 26, 120) * np.minimum(t / .25, 1) * np.exp(-t / 2.6) * 1.2
    r = np.random.default_rng(73)
    for i in range(9):
        d = r.uniform(.9, 2.2)
        put(x, band(noise(d), 34, 210 + 90 * r.random()) * decay(d, d * .3, .06), r.uniform(.1, 4.6), r.uniform(.5, 1.1) * (1 - .06 * i))
    return room(drive(x, 1.5), 3., .45, 900)


# ---------------------------------------------------------------- rooms of the airship: each has something that is only heard there
@loop
def LoopEngine():
    """three engines as large as houses: a slow heavy beat, the wind of the great wheel, steam let out at every turn"""
    global rng
    rng = np.random.default_rng(81)
    s = 12.
    t = np.arange(int(s * R)) / R
    lock = lambda f: round(f * s) / s
    x = np.zeros(len(t))
    for i, (f, g) in enumerate(((41., .40), (41.6, .30), (61.7, .20), (82.3, .16), (123.4, .07), (185.2, .035))):
        x += g * np.sin(2 * np.pi * lock(f) * t + i) * (1 + .35 * np.sin(2 * np.pi * lock(1. / .75) * t + i * .5))
    x += band(noise(s), 70, 520) * .22 * (1 + .55 * np.sin(2 * np.pi * lock(.5) * t))              # the wheel goes by
    for i in range(16):
        turn(x, thump(.7, 78, 32, .20, .25, .9, 90 + i % 3), i * .75, .80 if i % 4 == 0 else .52)
        turn(x, band(noise(.5), 1500, 7000) * decay(.5, .11, .04), i * .75 + .40, .085 if i % 2 else .05)
        turn(x, metal(.4, (310, 505, 890), .07, i % 4), i * .75 + .19, .07)
    return soft_room(x, 2.6, .55, 1800)


@loop
def LoopLab():
    """glass that boils over a flame, a coil that sings very low, a drop now and then"""
    global rng
    rng = np.random.default_rng(82)
    s, r = 11., np.random.default_rng(83)
    t = np.arange(int(s * R)) / R
    x = band(noise(s), 500, 3200) * .030
    for f, g in ((100, .05), (200, .03), (400, .018), (800, .006)):
        x += g * np.sin(2 * np.pi * round(f * s) / s * t) * (1 + .4 * np.sin(2 * np.pi * round(.27 * s) / s * t))
    for i in range(210):                                                      # bubbles: each a little higher towards its end
        d, f = r.uniform(.018, .055), r.uniform(330, 1150)
        turn(x, tone(d, np.linspace(f, f * r.uniform(1.25, 1.7), int(d * R))) * np.sin(np.pi * np.arange(int(d * R)) / int(d * R)), r.uniform(0, s), r.uniform(.02, .11))
    for i in range(5):
        d = .16
        turn(x, tone(d, np.linspace(1250, 1900, int(d * R))) * decay(d, .035, .002), 1.1 + i * 2.13 + r.uniform(-.3, .3), .16)
    return soft_room(x, 1.0, .35, 4200)


def _key(seed, g=1.):
    r = np.random.default_rng(seed)
    return (metal(.10, (1450 * r.uniform(.93, 1.07), 2600, 4200), .012, seed) * .5 + band(r.standard_normal(int(.10 * R)), 900, 6500) * decay(.10, .010, .001)) * g


@loop
def LoopWires():
    """the listeners: a sounder that clicks its letters, one thin tone far off, somebody at a typewriter, the bell at the end of the line"""
    global rng
    rng = np.random.default_rng(84)
    s, r = 15., np.random.default_rng(85)
    t = np.arange(int(s * R)) / R
    x = band(noise(s), 1500, 5200) * .012
    x += .02 * np.sin(2 * np.pi * round(120 * s) / s * t)
    at = .3
    while at < s - 1.2:                                                       # the sounder
        for q in range(int(r.integers(2, 5))):
            d = .20 if r.random() < .4 else .075
            turn(x, metal(.05, (950, 1720, 3050), .010, 3), at, .34)
            turn(x, metal(.05, (780, 1500, 2700), .012, 4), at + d, .24)
            if at < 7.5:
                w = tone(d, 690) * np.minimum(1, np.minimum(np.arange(int(d * R)), int(d * R) - np.arange(int(d * R))) / (.006 * R))
                turn(x, w, at + 6.6, .035)
            at += d + .085
        at += r.uniform(.16, .75)
    for a0, n in ((.6, 22), (5.4, 27), (10.9, 19)):                            # the typewriter
        q = a0
        for i in range(n):
            turn(x, _key(200 + i % 9), q, r.uniform(.13, .24))
            q += r.uniform(.085, .19) if r.random() > .14 else .33
        turn(x, metal(1.0, (2350, 4700, 6900), .28, 5), q + .05, .07)
        turn(x, band(noise(.32), 500, 4200) * np.linspace(.4, 1, int(.32 * R)) ** 2, q + .45, .10)
        turn(x, _key(230), q + .78, .34)
    return soft_room(x, .8, .28, 4200)


@loop
def LoopClock():
    """a tall clock, wood that settles, a fire or a lamp that is hardly heard, a page"""
    global rng
    rng = np.random.default_rng(86)
    s, r = 16., np.random.default_rng(87)
    x = band(noise(s), 120, 700) * .012
    for i in range(16):
        k = metal(.16, (620, 1180, 2100, 3300), .018, 1) + thump(.16, 210, 120, .03, .2, .6, 5)[:int(.16 * R)] * .5
        turn(x, k * (1. if i % 2 == 0 else .72), i * 1. + (.0 if i % 2 == 0 else .015), .34)
    for a0, g in ((3.4, .10), (9.7, .13), (13.2, .08)):
        turn(x, band(noise(.35), 180, 900) * decay(.35, .06, .05) * rough(.35, 34, .9), a0, g)
    turn(x, sheet(.6, True), 6.3, .06)
    turn(x, sheet(.5, False), 12.1, .05)
    return soft_room(x, 1.2, .4, 2600)


@loop
def LoopMess():
    """forty people at their tin plates"""
    global rng
    rng = np.random.default_rng(88)
    s, r = 14., np.random.default_rng(89)
    x = babble(s, 7, 90) * .30
    for i in range(46):
        f = r.uniform(1500, 3400)
        turn(x, metal(.25, (f, f * 1.52, f * 2.31), r.uniform(.02, .07), i % 6), r.uniform(0, s), r.uniform(.03, .13))
    for i in range(7):
        turn(x, thump(.3, 180, 90, .05, .3, .8, i), r.uniform(0, s), r.uniform(.10, .2))
    for i in range(4):
        turn(x, band(noise(.5), 700, 2600) * rough(.5, 18, .8) * decay(.5, .2, .1), r.uniform(0, s), .06)      # a bench is pushed back
    return soft_room(x, 1.5, .5, 3000)


@loop
def LoopSteam():
    """coppers on the boil: a lid that rattles, steam that finds its way out, water that slops"""
    global rng
    rng = np.random.default_rng(91)
    s, r = 12., np.random.default_rng(92)
    t = np.arange(int(s * R)) / R
    slow = lambda f, p: .5 + .5 * np.sin(2 * np.pi * round(f * s) / s * t + p)
    x = band(noise(s), 2200, 8500) * .045 * (.5 + slow(.25, 0)) + band(noise(s), 120, 620) * .15 * (.6 + .6 * slow(.42, 1))
    for i in range(150):
        d, f = r.uniform(.03, .09), r.uniform(120, 420)
        turn(x, tone(d, np.linspace(f, f * 1.5, int(d * R))) * np.sin(np.pi * np.arange(int(d * R)) / int(d * R)), r.uniform(0, s), r.uniform(.04, .15))
    for a0 in (1.2, 5.6, 8.9):
        for q in range(int(r.integers(6, 13))):
            turn(x, metal(.09, (820, 1430, 2650), .018, 8), a0 + q * r.uniform(.055, .075), .06)
    turn(x, band(noise(1.6), 2500, 10000) * np.sin(np.pi * np.arange(int(1.6 * R)) / int(1.6 * R)) ** .5, 3.6, .10)
    return soft_room(x, 1.1, .4, 3600)


@loop
def LoopGramophone():
    """a small waltz of nobody's in particular, from a horn, with the needle in the groove"""
    global rng
    rng = np.random.default_rng(93)
    beat = .46
    bars = 24
    s = bars * 3 * beat
    t = np.arange(int(s * R)) / R
    x = np.zeros(len(t))
    note = lambda n: 440. * 2. ** ((n - 69) / 12.)

    def play(n, at, d, g, bright):
        k = int((d + .5) * R)
        q = np.arange(k) / R
        y = sum(np.sin(2 * np.pi * note(n) * h * q * (1 + .0004 * h * h)) * np.exp(-q * (1.6 + h * .9)) / h ** bright for h in range(1, 8))
        y *= np.minimum(1, np.arange(k) / (.004 * R)) * np.where(q > d, np.exp(-(q - d) * 14), 1)
        turn(x, y, at, g)
    chords = [(45, 57, 60, 64), (45, 57, 60, 64), (50, 57, 62, 65), (50, 57, 62, 65), (52, 56, 59, 64), (52, 56, 62, 64), (45, 57, 60, 64), (45, 55, 60, 64)]
    lines = [[(76, 2), (74, 1)], [(72, 3)], [(74, 1), (77, 1), (81, 1)], [(79, 2), (77, 1)], [(76, 2), (71, 1)], [(74, 1), (72, 1), (71, 1)], [(69, 3)], [(None, 3)],
             [(72, 1), (76, 1), (81, 1)], [(84, 2), (81, 1)], [(77, 2), (74, 1)], [(81, 3)], [(80, 1), (76, 1), (71, 1)], [(74, 2), (76, 1)], [(72, 2), (69, 1)], [(69, 3)],
             [(76, 2), (74, 1)], [(72, 2), (69, 1)], [(65, 1), (69, 1), (74, 1)], [(77, 3)], [(76, 1), (74, 1), (71, 1)], [(68, 2), (71, 1)], [(69, 3)], [(None, 3)]]
    for b in range(bars):
        c = chords[b % 8]
        play(c[0], b * 3 * beat, beat * .9, .30, 1.5)
        for k in (1, 2):
            for n in c[1:]:
                play(n, (b * 3 + k) * beat + .008 * (n % 3), beat * .4, .085, 1.7)
        q = 0
        for n, d in lines[b]:
            if n:
                play(n, (b * 3 + q) * beat + .012, d * beat * .95, .30, 1.15)
            q += d
    x *= 1 + .015 * np.sin(2 * np.pi * round(1.3 * s) / s * t)
    x = band(x, 320, 3300, .3)
    x = np.tanh(x / np.std(x) * .8) * .5
    r = np.random.default_rng(94)
    x += band(noise(s), 1200, 5200) * .020
    for i in range(int(s * 5)):
        turn(x, band(r.standard_normal(int(.006 * R)), 1500, 8000) * decay(.006, .002, .0005), r.uniform(0, s), r.uniform(.03, .16))
    for i in range(int(s / 1.28)):
        turn(x, band(noise(.05), 700, 3000) * decay(.05, .012, .002), i * s / int(s / 1.28), .035)
    return x


def save(name, x):
    x = x - np.mean(x)
    n = min(len(x), int(.02 * R))
    x[-n:] *= np.linspace(1, 0, n)
    # silence at the end is cut
    loud = np.nonzero(np.abs(x) > np.max(np.abs(x)) * .002)[0]
    x = x[:min(loud[-1] + 400, len(x))]
    x = x / np.max(np.abs(x))
    x = drive(x, 1.9 if name.startswith(("Blast", "Gun", "Dragon", "Slam", "Land")) else 1.2) * .93
    with wave.open(os.path.join(OUT, 'SW_DH_%s.wav' % name), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    w0 = int(.25 * R)
    top = max(np.sqrt(np.mean(x[i:i + w0] ** 2)) for i in range(0, max(len(x) - w0, 1), 2000))
    e, fr = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / R)
    print("%-13s %5.2f s  loudest quarter second %.2f  energy under 60 Hz %.2f, 200 Hz %.2f, 2 kHz %.2f" % ((name, len(x) / R, top) + tuple(e[fr < q].sum() / e.sum() for q in (60, 200, 2000))))


want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for k, f in S.items():
    if not want or k in want:
        (save_loop if k in LOOPS else save)(k, np.nan_to_num(f()))
