"""run.ps1 trailer_sound.py "<name>"   the sound of a trailer after ArtCollection/Tools/trailer/<name>.json: Saved/Films/roll/<name>.wav
Music: played by this script alone (snd_kit), nothing recorded or bought. Noises: the game's own, from ArtCollection/FX/Sounds.
In a shot: "loops": [["LoopSkimHigh", .4, pitch]], "hits": [["BlastShell", seconds into the shot, loudness, pitch]].
"heard": true (or {"from": .., "skip": [..], "loud": {"MechFoot": 1.4}}): what the game itself played in that take, on the picture it belongs to (trailer_heard.py);
          "pre"/"post": seconds its running sounds begin before and go on after the cut.
"music": {"bar": 2.5, "parts": [["wind", 0, 2], ["pulse", 2, 4], ...]} names what plays from which bar to which."""
import json, os, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import snd_kit as K
from snd_kit import N, R, T, band, dec, noise, put, sat, sub, struck, unit, fall, conv, hall, gate, moving
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
name = sys.argv[sys.argv.index('--') + 1]
J = json.load(open(os.path.join(root, 'ArtCollection', 'Tools', 'trailer', name + '.json'), encoding='utf-8'))
LONG = sum(q.get('secs', q.get('black', 0)) for q in J['shots']) + .5
BAR = J['music']['bar']
BEAT = BAR / 4
note = lambda n: 440. * 2 ** ((n - 69) / 12)


def saw(s, f, wide=.006, voices=5, seed=1):
    r = np.random.default_rng(seed)
    out = np.zeros((2, N(s)))
    t = T(s)
    for i in range(voices):
        d = 1 + wide * (i / max(voices - 1, 1) - .5) * 2
        ph = (t * f * d + r.uniform()) % 1.
        x = 2 * ph - 1
        pan = .5 + .42 * (i / max(voices - 1, 1) - .5) * 2
        out[0] += x * np.cos(pan * np.pi / 2)
        out[1] += x * np.sin(pan * np.pi / 2)
    return out / voices


def shape(s, a, r, hold=1.):
    t = T(s)
    return np.clip(t / a, 0, 1) * np.clip((s - t) / r, 0, 1) * hold


def two(f, x):
    return np.stack([f(x[0]), f(x[1])])


def place(dst, x, at, g=1., pan=0.):
    if x.ndim == 1:
        x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)]) * 1.2
    for c in (0, 1):
        put(dst[c], x[c], at, g)


# ---------------------------------------------------------------- the music
# D minor, a bar a chord: D, B flat, G minor, A; the tune is of fourths and fifths, a horn over the dunes
CH = [(38, (50, 57, 62, 65)), (34, (50, 58, 62, 65)), (31, (50, 55, 58, 67)), (33, (52, 57, 61, 64))]
TUNE = [(0, 62, 1.5), (1.5, 69, .5), (2, 67, 1), (3, 65, 1), (4, 70, 2.5), (6.5, 69, .5), (7, 65, 1), (8, 67, 1.5), (9.5, 70, .5), (10, 74, 1.5), (11.5, 72, .5), (12, 69, 3), (15, 64, 1)]
M = np.zeros((2, N(LONG + 6)))
DR = np.zeros((2, N(LONG + 6)))
WET = np.zeros((2, N(LONG + 6)))


def chord(bar):
    return CH[int(bar) % 4]


def drone(b0, b1):
    s = (b1 - b0) * BAR + 1.5
    x = saw(s, note(38), .004, 3, 3) * .5 + saw(s, note(45), .005, 3, 4) * .3 + saw(s, note(26), .002, 3, 5) * .5
    K.seed(8)
    x = two(lambda q: moving(q, 180 + 500 * K.smooth(len(q), .5)), x)
    place(M, x * shape(s, 1.8, 1.4), b0 * BAR, .55)


def wind(b0, b1):
    s = (b1 - b0) * BAR + 1.
    K.seed(21)
    x = np.stack([moving(noise(s), 300 + 900 * K.smooth(N(s), .7)) for _ in 'lr'])
    place(M, x * shape(s, 1., 1.), b0 * BAR, .16)


def pad(b0, b1, g=.34):
    for b in np.arange(b0, b1):
        s = min(1, b1 - b) * BAR + .5
        root_, ns = chord(b)
        x = sum(saw(s, note(n), .008, 5, n) for n in ns)
        x = two(lambda q: moving(q, 500 + 1700 * np.clip(T(s) / s, 0, 1) ** 1.5), x)
        place(M, x * shape(s, .3, .5), b * BAR, g)
        place(WET, x * shape(s, .5, .6), b * BAR, g * .5)


def pulse(b0, b1, g=.62):
    for i in range(int((b1 - b0) * 8)):
        b = b0 + i / 8
        f = note(chord(b)[0] + (12 if i % 8 in (3, 6) else 0))
        s = BEAT / 2 * .92
        x = saw(s, f, .003, 3, i % 3) + .6 * np.stack([np.sin(2 * np.pi * f * T(s))] * 2)
        x = two(lambda q: moving(q, fall(s, 1500 if i % 2 == 0 else 900, 160, .07)), x)
        place(M, x * shape(s, .004, .03), b * BAR, g * (1. if i % 2 == 0 else .7))


def horn(b0, b1, up=0, g=.5):
    k = int(b0 // 4)                                         # the tune goes with the chords, wherever it comes in
    while k * 4 < b1:
        for at, n, long in TUNE:
            t = k * 4 * BAR + at * BEAT
            if t >= b1 * BAR - .01 or t < b0 * BAR - .01:
                continue
            s = long * BEAT + .25
            v = 1 + .004 * np.sin(2 * np.pi * 5.2 * T(s)) * np.clip(T(s) / .5 - .4, 0, 1)
            x = np.zeros((2, N(s)))
            for d in (-.004, .0, .004):
                ph = np.cumsum(note(n + up) * (1 + d) * v) / R
                q = 2 * (ph % 1.) - 1
                x += np.stack([q * (1 + d * 90), q * (1 - d * 90)]) / 3
            x = two(lambda q: moving(q, 350 + 2600 * np.minimum(T(s) / .09, 1) * np.exp(-T(s) / 1.6)), x)
            x *= shape(s, .05, .22)
            place(M, x, t, g)
            place(WET, x, t, g * .9)
        k += 1


K.seed(5)
BIG = np.pad(sub(1.5, 95, 38, .06, .42, 2.2), (0, N(.5)))
BIG = BIG + np.pad(K.torn(.3, 2500, 200, .05, .07) * .5, (0, len(BIG) - N(.3)))
BIG = unit(gate(BIG, .5, .26))
TOM = [unit(gate(np.pad(sub(.6, f * 1.7, f, .05, .2, 2.) + K.torn(.6, 1800, 300, .04, .04) * .3, (0, N(.3))), .45, .2)) for f in (112, 88, 70)]
SN = unit(gate(np.pad(band(noise(.25), 700, 9000) * dec(.25, .07) + sub(.25, 260, 170, .03, .07) * .9, (0, N(.4))), .9, .24, 8000))
HAT = band(noise(.09), 6500, 15000) * dec(.09, .018)
ANVIL = struck(1.6, 410, .5, 7, 12)


def drums(b0, b1, full=True):
    for i in range(int(round((b1 - b0) * 16))):
        k = int(round(b0 * 16)) + i                                 # counted from the first bar of the piece: whoever comes in late, comes in where the others are
        t, q, bar = k * BEAT / 4, k % 16, k // 16
        if q in (0, 10) or (full and q == 7):
            place(DR, BIG, t, .95 if q == 0 else .7)
        if full and q in (4, 12):
            place(DR, SN, t, .55, .05)
        if full and q % 2 == 0:
            place(DR, HAT, t, .10 if q % 4 else .16, .3)
        if bar % 2 == 1 and q in (12, 13, 14, 15):
            place(DR, TOM[min(q - 12, 2)], t, .5, .5 - .3 * (q - 12))


def slow(b0, b1):
    """a drum a bar, and steel far away"""
    for b in np.arange(b0, b1):
        place(DR, BIG, b * BAR, .9)
        place(DR, TOM[2], (b + .75) * BAR, .4, -.3)
        place(WET, ANVIL, (b + .5) * BAR, .16, .4)


def roll(b0, b1):
    n = int(round((b1 - b0) * 16))
    for i in range(n):
        place(DR, TOM[2 - (i * 3 // n)], b0 * BAR + i * BEAT / 4, .15 + .5 * (i / n) ** 1.5, .5 * np.sin(i))
    s = (b1 - b0) * BAR
    K.seed(31)
    x = moving(noise(s), 200 * 40 ** (T(s) / s)) * (T(s) / s) ** 2
    place(M, x, b0 * BAR, .32)


def hit(b0, _):
    place(DR, BIG, b0 * BAR, 1.25)
    place(DR, unit(sub(3., 70, 27, .3, 1.1, 1.8)), b0 * BAR, .8)
    place(WET, ANVIL, b0 * BAR, .3)


def reed(b0, b1, g=.55):
    """one voice alone over the sand: a reed that slides into its notes. (beat, note, beats) from b0 on"""
    call = [(0., 69, 2.2), (2.2, 70, .5), (2.7, 69, .8), (3.5, 65, 1.), (4.5, 64, .7), (5.2, 62, 2.6)]
    call = [q for q in call if q[0] < (b1 - b0) * 4 - .01]
    s = (call[-1][0] + call[-1][2]) * BEAT + .5
    t = T(s)
    hz, loud = np.zeros(len(t)), np.zeros(len(t))
    for i, (at, n, long) in enumerate(call):
        a, b = N(at * BEAT), min(N((at + long) * BEAT) + N(.02), len(t))
        hz[a:] = note(n)
        k = np.arange(b - a) / R
        loud[a:b] = np.maximum(loud[a:b], np.minimum(k / .16, 1) * (.72 + .28 * np.sin(np.pi * np.clip(k / (long * BEAT), 0, 1))))
    soft = np.exp(-np.arange(N(.35)) / N(.055))
    hz = np.convolve(np.pad(hz, (len(soft), 0), 'edge'), soft / soft.sum(), 'full')[len(soft):len(soft) + len(t)]
    w = np.exp(-np.arange(N(.3)) / N(.05))
    loud = np.convolve(loud, w / w.sum(), 'full')[:len(t)] * np.clip((s - t) / .5, 0, 1)
    late = np.clip((np.convolve(loud, np.ones(N(.7)) / N(.7), 'full')[:len(t)] - .45) * 3, 0, 1)
    K.seed(14)
    hz = hz * (1 + .0075 * late * np.sin(2 * np.pi * 5.1 * t + .6 * np.sin(2 * np.pi * .7 * t)) + .002 * (K.smooth(len(t), 6) - .5))
    ph = 2 * np.pi * np.cumsum(hz) / R
    x = sum(a * np.sin(k * ph) for k, a in ((1, 1.), (2, .34), (3, .62), (4, .12), (5, .27), (6, .06), (7, .11), (9, .05)))
    x = K.moving(x, 700 + 2200 * loud ** 1.5) + .10 * band(noise(s), 900, 5200)
    x = x * loud / 1.6
    place(M, x, b0 * BAR, g * .55, -.12)
    place(WET, x, b0 * BAR, g * 1.1, .1)


parts = dict(reed=reed, drone=drone, wind=wind, pad=pad, pulse=pulse, horn=horn, hornup=lambda a, b: horn(a, b, 12, .3), drums=drums, slow=slow, roll=roll, hit=hit)
for what, a, b in J['music']['parts']:
    parts[what](a, b)
K.seed(77)
room = [hall(3.2, .9, 180, 5200, .03, 900) for _ in 'lr']
wet = np.stack([conv(WET[c], room[c])[:M.shape[1]] for c in (0, 1)])
# the big drum pushes the rest aside for a moment
e = np.abs(DR).max(0)
k = N(.01)
e = np.repeat(np.array([q.max() for q in np.array_split(e, len(e) // k)]), k)
e = np.pad(e, (0, max(0, M.shape[1] - len(e))))[:M.shape[1]]
e = np.convolve(e, np.exp(-np.arange(N(.12)) / N(.05)) / N(.05), 'full')[:M.shape[1]]
music = (M + wet * .55) * (1 - .45 * np.clip(e, 0, 1)) + DR

# ---------------------------------------------------------------- the noises
FX = np.zeros_like(M)
SEEN = {}


def load(n):
    if n not in SEEN:
        with wave.open(os.path.join(root, 'ArtCollection', 'FX', 'Sounds', 'SW_DH_%s.wav' % n)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
            x = x.reshape(-1, w.getnchannels()).mean(1)
            if w.getframerate() != R:
                x = np.interp(np.arange(0, len(x), w.getframerate() / R), np.arange(len(x)), x)
        SEEN[n] = x
    return SEEN[n]


def bent(x, q):
    return x if q == 1 else np.interp(np.arange(0, len(x) - 1, q), np.arange(len(x)), x)


def bed(x, a, s, pre, post):
    """what the game played, over the cut on both sides"""
    e = np.clip((T(x.shape[1] / R)[:x.shape[1]]) / max(pre, .06), 0, 1)
    place(FX, x * e, max(a - pre, 0.))


# the air of each place ("air": [["LoopWind", .1], ...]): goes on over the cuts within one place, and from one place into the next without an edge
runs, at = {}, 0.
for q in J['shots']:
    s = q.get('secs', q.get('black', 0))
    for n_, g_ in q.get('air', []):
        L = runs.setdefault(n_, [])
        if L and abs(L[-1][1] - at) < .01 and L[-1][2] == g_:
            L[-1][1] = at + s
        else:
            L.append([at, at + s, g_])
    at += s
for n_, L in runs.items():
    x = load(n_)
    for a_, b_, g_ in L:
        a1, soft = max(a_ - .5, 0.), .9
        s = min(b_ + .5, LONG) - a1
        k1 = np.tile(x, int(np.ceil(N(s) / len(x))) + 1)
        two_ = np.stack([k1[:N(s)], np.roll(k1, len(x) // 3)[:N(s)]])          # each ear hears another moment of it: wide, not a point
        place(FX, two_ * np.clip(T(s) / soft, 0, 1) * np.clip((s - T(s)) / soft, 0, 1), a1, g_)
at = 0.
for q in J['shots']:
    if q.get('heard'):
        import trailer_heard as TH
        o = q['heard'] if isinstance(q['heard'], dict) else {}
        pre = min(o.get('pre', .25), at, o.get('from', q['from']))
        s_ = q['secs'] / 1. + pre
        bed(TH.under(q['film'], o.get('from', q['from']) - pre, s_, tail=o.get('post', 1.4), skip=o.get('skip', ()), gains=o.get('loud'), only=o.get('only')) * o.get('all', 1.), at, q['secs'], pre, o.get('post', 1.4))
    at += q.get('secs', q.get('black', 0))
at = 0.
for q in J['shots']:
    s = q.get('secs', q.get('black', 0))
    for l in q.get('loops', []):
        x = bent(load(l[0]), l[2] if len(l) > 2 else 1)
        x = np.tile(x, int(np.ceil(N(s + .3) / len(x))))[:N(s + .3)]
        way = l[3] if len(l) > 3 else None                   # comes near and goes: the second when it is nearest
        env = np.minimum(np.minimum(T(s + .3) / .12, 1), np.clip((s + .3 - T(s + .3)) / .4, 0, 1))
        if way is not None:
            env = env / (1 + ((T(s + .3) - way) / .55) ** 2)
        place(FX, x * env, at, l[1])
    for h in q.get('hits', []):
        x = bent(load(h[0]), h[3] if len(h) > 3 else 1)
        place(FX, x, at + h[1], h[2], h[4] if len(h) > 4 else 0.)
    at += s
n = N(LONG)
FXN = FX[:, :n] * J.get('noises', 1.)
if J.get('tone'):                                            # "tone": [lows under 120 Hz, highs over 2400 Hz], times: machines fill the lows so much that nothing is left of a blow on a phone
    FXN = np.stack([band(q, 28) + (J['tone'][0] - 1) * band(q, 28, 120) + (J['tone'][1] - 1) * band(q, 2400) for q in FXN])
e = np.repeat(np.array([np.sqrt(np.mean(q ** 2)) for q in np.array_split(np.abs(FXN).max(0), n // N(.02))]), N(.02) + 2)[:n]
e = np.pad(e, (0, n - len(e)))
e = np.convolve(np.pad(e, (0, N(.4))), np.exp(-np.arange(N(.5)) / N(.18)) / N(.18), 'full')[N(.03):n + N(.03)]
music = music[:, :n] * J['music'].get('loud', .5) / np.percentile(np.abs(music[:, :n]), 99.5) * (1 - J['music'].get('gives', .45) * np.clip(e / .16, 0, 1))
out = music + FXN
out = np.stack([sat(q / 1.25, 1.35) for q in out])
fade = np.clip((LONG - T(LONG)) / 1.2, 0, 1)
out = out / np.abs(out).max() * .94 * fade[:out.shape[1]]
path = os.path.join(root, 'Saved', 'Films', 'roll', name + '.wav')


def write(path, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((np.clip(x, -1, 1).T * 32767).astype('<i2').tobytes())


write(path, out)
write(path[:-4] + '_noises.wav', FXN / max(np.abs(FXN).max(), 1e-6) * .9)
write(path[:-4] + '_music.wav', music / max(np.abs(music).max(), 1e-6) * .9)
rms = [round(20 * np.log10(np.sqrt(np.mean(out[:, i:i + R * 5] ** 2)) + 1e-6), 1) for i in range(0, n, R * 5)]
print('SOUND', path, round(LONG, 1), 's, loudness each five seconds:', rms)
