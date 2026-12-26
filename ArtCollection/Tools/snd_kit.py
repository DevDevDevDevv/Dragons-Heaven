"""What the new sounds are made of: pressure waves, sub drops, crackling fire, struck metal, 80s rooms. Everything is calculated, nothing is recorded or bought.
An impact here always has the same five parts: the wave itself (1), a drop one feels (2), a torn body (3), what goes on burning or rattling (4), the place answering (5)."""
import numpy as np

R = 48000


class Dice:
    g = np.random.default_rng(1)


def seed(n):
    Dice.g = np.random.default_rng(n)


def N(s):
    return int(round(s * R))


def T(s):
    return np.arange(N(s)) / R


def noise(s):
    return Dice.g.standard_normal(N(s))


def band(x, lo=0, hi=22000, soft=.35, ring=False):
    """keeps lo..hi Hz with soft shoulders (octaves). ring: the end runs on into the beginning, for loops"""
    n = len(x) if ring else 1 << int(np.ceil(np.log2(len(x) + N(.05))))
    lf = np.log2(np.maximum(np.fft.rfftfreq(n, 1 / R), 1e-3))
    g = np.ones_like(lf)
    if lo > 0:
        g /= 1 + np.exp(np.clip(-(lf - np.log2(lo)) / soft * 2.2, -60, 60))
    g /= 1 + np.exp(np.clip((lf - np.log2(hi)) / soft * 2.2, -60, 60))
    return np.fft.irfft(np.fft.rfft(x, n) * g, n)[:len(x)]


def moving(x, hz, ring=False, n=10, lo=60, hi=16000):
    """a low pass whose corner follows the curve hz, by cross-fading a stack of filtered copies"""
    fs = np.geomspace(lo, hi, n)
    pos = np.clip(np.log(np.clip(hz, lo, hi) / lo) / np.log(hi / lo) * (n - 1), 0, n - 1)
    out = np.zeros(len(x))
    for i, f in enumerate(fs):
        w = np.clip(1 - np.abs(pos - i), 0, 1)
        if w.any():
            out += band(x, 0, f, ring=ring) * w
    return out


def dec(s, tau, att=.0005):
    t = T(s)
    return np.minimum(t / att, 1) * np.exp(-t / tau)


def fall(s, a, b, tau):
    return b + (a - b) * np.exp(-T(s) / tau)


def tone(s, f, ph=0.):
    f = np.broadcast_to(np.asarray(f, float), (N(s),))
    return np.sin(2 * np.pi * np.cumsum(f) / R + ph)


def put(dst, x, at=0., g=1.):
    i = N(at)
    n = min(len(x), len(dst) - i)
    if n > 0:
        dst[i:i + n] += x[:n] * g
    return dst


def turn(dst, x, at, g=1.):
    np.add.at(dst, (N(at) + np.arange(len(x))) % len(dst), x * g)
    return dst


def unit(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def sat(x, k):
    """tape: the wave leans to one side a little, so that even harmonics come too"""
    y = np.tanh(x * k + .12 * k * x * x)
    return y / np.tanh(k)


def conv(x, h):
    n = 1 << int(np.ceil(np.log2(len(x) + len(h))))
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n)[:len(x) + len(h) - 1]


def smooth(n, hz):
    """a slow random curve, 0..1"""
    k = max(int(n / R * hz) + 4, 4)
    p = Dice.g.uniform(0, 1, k)
    return np.interp(np.linspace(0, k - 1.001, n), np.arange(k), p)


# ------------------------------------------------------------------------------- 1: the wave
def blast(ms, b=1.4):
    """Friedlander's wave: the pressure is there at once, falls, and sucks back. ms: how long it presses. This is what makes a shot a shot"""
    t = np.arange(N(ms * .009)) / (ms * .001 * R)
    p = (1 - t) * np.exp(-b * t)
    p[:3] *= (.35, .75, 1.)[:len(p[:3])]
    return p


def crack(ms=.22):
    """the N wave of something faster than sound"""
    n = max(N(ms * .001), 5)
    return np.concatenate([np.linspace(0, 1, 3), np.linspace(1, -1, n), np.linspace(-1, 0, 3)])


# ------------------------------------------------------------------------------- 2: the drop
def sub(s, f0, f1, tau, amp, k=1.6):
    """a drum as big as the gun. Driven, so that small loudspeakers still tell of it"""
    x = np.sin(2 * np.pi * np.cumsum(fall(s, f0, f1, tau)) / R) * dec(s, amp, .0015)
    return sat(x, k)


# ------------------------------------------------------------------------------- 3: the body
def torn(s, f0, f1, tau, amp, lo=70):
    """noise that closes from f0 to f1 while it dies: gas tearing the air"""
    x = moving(band(noise(s), lo, 20000), fall(s, f0, f1, tau)) * dec(s, amp, .0008)
    return x / (np.std(x[:N(min(s, amp * 1.5))]) * 3 + 1e-9)


def voice(s, f0, f1, tau, amp, bite=1.8, ring=1.414):
    """what makes it a sound of Dragon's Heaven: one clear crooked note in the middle, struck and gone. Every gun has its own, so one knows it without looking"""
    f = fall(s, f0, f1, tau)
    x = np.sin(2 * np.pi * np.cumsum(f) / R)
    y = sat(x, bite) * (.72 + .28 * np.sin(2 * np.pi * np.cumsum(f * (ring - 1)) / R))
    y += .35 * np.sin(2 * np.pi * np.cumsum(f * 2.76) / R) * np.exp(-T(s) / (amp * .4))
    return y * dec(s, amp, .0006)


# ------------------------------------------------------------------------------- 4: fire, metal, grit
def shocks(s, rate, big=1., lo=.05, hi=.9):
    """crackle: many small torn waves, some of them big. rate: a number or a curve, per second. Rockets and burning houses both do this"""
    n = N(s)
    rate = np.broadcast_to(np.asarray(rate, float), (n,))
    at = np.nonzero(Dice.g.random(n) < rate / R)[0]
    x = np.zeros(n + N(.02))
    size = Dice.g.lognormal(0, .75 * big, len(at))
    kinds = Dice.g.integers(0, 6, len(at))
    for k, ms in enumerate(np.geomspace(lo, hi, 6)):
        imp = np.zeros(n)
        q = kinds == k
        np.add.at(imp, at[q], size[q] * Dice.g.choice((1., 1., -.6), q.sum()))
        y = conv(imp, blast(ms, 1.1))
        x[:min(len(y), len(x))] += y[:len(x)]
    return x[:n]


def struck(s, f, tau, seed_=0, many=14, bright=.55, spread=2.76):
    """a piece of steel that is hit: many crooked partials, the high ones die first"""
    r = np.random.default_rng(seed_)
    t, x = T(s), np.zeros(N(s))
    for i in range(many):
        q = f * (1 + i * r.uniform(.55, 1.) * spread * .5)
        if q > 17000:
            break
        two = 1 + r.uniform(-.0035, .0035)
        x += (np.sin(2 * np.pi * q * t + r.uniform(0, 6)) + .6 * np.sin(2 * np.pi * q * two * t)) * np.exp(-t / (tau / (1 + i * .42))) * bright ** (i * .5) * r.uniform(.5, 1.)
    return unit(x) * np.minimum(t / .0004, 1)


def clack(s, f, tau, sd, thud=.6):
    """a bolt, a latch: steel on steel with somebody's weight in it"""
    x = struck(s, f, tau, sd) * .5
    put(x, band(noise(.02), 900, 14000) * dec(.02, .003), 0, .5)
    put(x, sub(min(s, .12), f * .55, f * .22, .012, .022), 0, thud)
    return x


def grit(s, at, wide, lo=1800, hi=11000, dense=900):
    """what was thrown up comes down again"""
    t = T(s)
    return band(shocks(s, dense * np.exp(-((t - at) / wide) ** 2), 1.2, .03, .2), lo, hi)


# ------------------------------------------------------------------------------- 5: the place
def hall(s, tau, lo, hi, pre=.008, late=None):
    h = band(noise(s), lo, hi) * np.exp(-T(s) / tau)
    if late:
        h = moving(h, fall(s, hi, late, tau))
    h /= np.sqrt(np.sum(h ** 2)) + 1e-9
    return np.concatenate([np.zeros(N(pre)), h])


def gate(x, wet, long=.22, hi=6500, lo=140):
    """the room of 1988: dense, loud, and gone at one stroke"""
    n = N(long)
    h = band(noise(long), lo, hi) * np.linspace(1., .72, n) * np.minimum(np.arange(n)[::-1] / N(.018), 1)
    h /= np.sqrt(np.sum(h ** 2))
    return mix(x, conv(x, h) * wet)


def mix(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[:len(x)] += x
    return out


def open_air(x, wet, slaps=((.13, .5), (.29, .33), (.52, .2)), long=2.2, hi=2600, tau=.5):
    """dunes and walls far off: a few answers, each duller than the last, over a long dull wash"""
    y = np.zeros(len(x) + N(long + slaps[-1][0] + .1))
    put(y, x)
    put(y, conv(x, hall(long, tau, 60, hi, .03, 260)), 0, wet)
    for i, (at, g) in enumerate(slaps):
        put(y, conv(band(x, 60, 3200 / (1 + i * .8)), hall(.09, .03, 60, 5000, 0)), at, g * wet)
    return y


# ------------------------------------------------------------------------------- the last stage
def press(x, thr=.35, ratio=3.5, att=.004, rel=.09, make=True):
    """a compressor that lets the first milliseconds through: that is the punch"""
    n = 48
    m = len(x) // n + 1
    e = np.max(np.abs(np.pad(x, (0, m * n - len(x)))).reshape(m, n), 1)
    a, r = np.exp(-n / R / att), np.exp(-n / R / rel)
    g, cur = np.zeros(m), 0.
    for i, v in enumerate(e):
        cur = v + (cur - v) * (a if v > cur else r)
        g[i] = 1. if cur <= thr else (thr + (cur - thr) / ratio) / cur
    y = x * np.interp(np.arange(len(x)), np.arange(m) * n, g)
    return unit(y) if make else y


def finish(x, k=1.5, top=15500, low=24, peak=.97, tail=.0012):
    x = band(x, low, top, .3)
    x = unit(sat(unit(x), k)) * peak
    loud = np.nonzero(np.abs(x) > tail)[0]
    x = x[:min(loud[-1] + 600, len(x))]
    n = min(N(.03), len(x))
    x[-n:] *= np.linspace(1, 0, n) ** 2
    return x
