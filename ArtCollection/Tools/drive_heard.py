"""Hears a drive without the game: the same sums as DHDriveSound.cpp (drive_sound.json) over a drawn speed, mixed into one wav. For balancing before a build and
for the listening page. Writes Saved/Team/agent9/heard/<name>.wav and says how loud each voice is in each part.      run.ps1 drive_heard.py"""
import json
import os
import sys
import wave
import numpy as np

R = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'Saved', 'Team', 'agent9', 'heard')
BOOK = json.load(open(os.path.join(ROOT, 'Content/DragonsHeaven/Data/drive_sound.json'), encoding='utf-8'))
O = BOOK['once']
FPS = 60


def rd(n):
    w = wave.open(os.path.join(ROOT, 'ArtCollection/FX/Sounds/SW_DH_%s.wav' % n))
    return np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768.


def takes(n):
    i, q = 1, []
    while os.path.exists(os.path.join(ROOT, 'ArtCollection/FX/Sounds/SW_DH_%s%s.wav' % (n, '_%d' % i if i > 1 else ''))):
        q.append(rd(n + ('_%d' % i if i > 1 else '')))
        i += 1
    return q


def follow(want, up, down):
    y, out = 0., []
    for w in want:
        y += (w - y) * min(1, (up if w > y else down) / FPS)
        out.append(y)
    return np.array(out)


def step(x, a, b):
    t = np.clip((x - min(a, b)) / max(abs(b - a), 1e-6), 0, 1)
    t = t * t * (3 - 2 * t)
    return t if a <= b else 1 - t


def loops(kind, m, tone, secs, tell):
    n = int(secs * R)
    y = np.zeros(n)
    at = np.arange(n) / R * FPS
    full = lambda q: np.interp(at, np.arange(len(q)), q)
    for v in BOOK[kind]:
        su = lambda d, base, lo, hi: np.clip(sum((d[k] * m[k] for k in d if k in m), np.full(len(m['speed']), d.get('base', base))), d.get('least', lo), d.get('most', hi))
        loud = su(v.get('loud', {}), 0, 0, 2)
        for g, (a, b) in v.get('gate', {}).items():
            loud = loud * step(m[g], a, b)
        loud = follow(loud, v.get('up', 4), v.get('down', 2))
        pitch = su(v.get('pitch', {}), 1, .35, 2.2) * tone
        pitch = pitch[0] + follow(pitch - pitch[0], v.get('bend', 5), v.get('bend', 5))
        s = rd(v['sound'])
        i = np.cumsum(full(pitch)) % (len(s) - 1)
        y0 = np.interp(i, np.arange(len(s)), s) * full(loud)
        y += y0
        tell.append((v['sound'], y0))
    return y


def wind(v, open_, secs, tell):
    n = int(secs * R)
    at = np.arange(n) / R * FPS
    f = v / O['wind_full']
    y = np.zeros(n)
    for name, want in (('LoopRush', open_ * np.minimum(f, 1.25) ** 2), ('LoopRushHigh', open_ * O['wind_high'] * step(f, .55, 1.15))):
        s = rd(name)
        i = np.cumsum(np.interp(at, np.arange(len(f)), np.clip(.78 + .38 * f, .6, 1.5))) % (len(s) - 1)
        y0 = np.interp(i, np.arange(len(s)), s) * np.interp(at, np.arange(len(f)), follow(want, 5, 6))
        y += y0
        tell.append((name, y0))
    return y


def put(y, name, t, g, p=1., tell=None):
    q = takes(name)
    s = q[len(tell) % len(q)]
    s = np.interp(np.arange(0, len(s) - 1, p), np.arange(len(s)), s) * g
    a = int(t * R)
    k = min(len(s), len(y) - a)
    y[a:a + k] += s[:k]
    z = np.zeros(len(y))
    z[a:a + k] = s[:k]
    tell.append((name, z))


def hold(y):
    """the hand on the whole: 3 dB more, a limiter at -4 dB, let go in 120 ms"""
    y = y * 1.41
    b = 48
    e = np.abs(y[:len(y) // b * b]).reshape(-1, b).max(1)
    th, g, now = .63, np.zeros(len(e)), 1.
    for i, q in enumerate(e):
        w = min(1, th / q) if q > 0 else 1
        now = w if w < now else now + (w - now) * b / R / .12
        g[i] = now
    return y * np.interp(np.arange(len(y)), np.arange(len(e)) * b, g), 20 * np.log10(g.min())


def save(name, y, tell, parts):
    os.makedirs(OUT, exist_ok=True)
    x, most = hold(y)
    w = wave.open(os.path.join(OUT, name + '.wav'), 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    w.close()
    print('%s: raw peak %.2f, held back by at most %.1f dB, over %d' % (name, np.abs(y).max(), -most, (np.abs(x) > .995).sum()))
    db = lambda q: 20 * np.log10(np.sqrt(np.mean(q * q)) + 1e-6)
    for p, a, b in parts:
        k = slice(int(a * R), int(b * R))
        S, f = np.abs(np.fft.rfft(y[k])) ** 2, np.fft.rfftfreq(len(y[k]), 1 / R)
        sp = '/'.join('%.0f' % (100 * S[(f >= u) & (f < v)].sum() / S.sum()) for u, v in ((20, 150), (150, 600), (600, 2500), (2500, 20000)))
        best = sorted(((db(z[k]), n) for n, z in tell), reverse=True)
        print('  %-8s %4.0f dB  %-12s' % (p, db(y[k]), sp), ' '.join('%s %.0f' % (n, d) for d, n in best if d > db(y[k]) - 26)[:210])


def curve(keys, secs):
    t = np.arange(int(secs * FPS)) / FPS
    return np.interp(t, [k[0] for k in keys], [k[1] for k in keys])


def measures(v, top, slow, push, lose, z=None, turn=None):
    a = np.gradient(v) * FPS
    z = np.zeros(len(v)) if z is None else z
    m = {'speed': v / top, 'march': np.minimum(v / slow, 1), 'push': follow(np.clip(a / push, 0, 1.6), 16, 5), 'brake': follow(np.clip(-a / lose, 0, 1.6) * np.clip(v / (slow * .4), 0, 1), 12, 7),
         'turn': np.zeros(len(v)) if turn is None else turn, 'slip': np.zeros(len(v)), 'climb': np.clip(z / 1800, -1.2, 1.2), 'aloft': (np.abs(z) > 1).astype(float), 'manned': np.ones(len(v))}
    return m


def mech():
    secs, top, slow, heft = 22., 4100., 1150., 1.15
    tone = 1 / heft ** .35
    v = curve([(0, 0), (1, 0), (1.7, 1150), (4, 1150), (4.6, 0), (6, 0), (6.09, 700), (6.6, 3000), (7.3, 4100), (10, 4100), (11.3, 1500), (12, 0), (14, 0), (22, 0)], secs)
    z = np.zeros(len(v))
    f = lambda a, b: slice(int(a * FPS), int(b * FPS))
    z[f(14, 16)] = np.linspace(1900, 900, 2 * FPS); z[f(16, 18)] = np.linspace(900, -3400, 2 * FPS)
    m = measures(v, top, slow, O['mech_push'], O['mech_brake'], z)
    lit = np.zeros(len(v)); lit[f(6, 10)] = 1; lit[f(14.3, 16.2)] = 1
    m['thrust'] = follow(lit * (O['thrust_base'] + O['thrust_speed'] * m['speed'] + O['thrust_push'] * m['push'] + m['aloft'] * (O['thrust_hover'] + .2 * np.maximum(m['climb'], 0))), 11, 4.5)
    m['load'] = np.clip(m['push'] + .35 * m['brake'], 0, 1.5)
    tell = []
    y = loops('mech', m, tone, secs, tell) + wind(np.hypot(v, z), O['wind_mech'], secs, tell)
    big = lambda w, s: w * heft ** .6 * (.72 + .4 * s)
    for i in range(7):
        b = big(.9, 1)
        put(y, 'MechFootHeavy' if b > O['step_heavy'] else 'MechFoot', 1.25 + .47 * i, O['step'] * min(.35 + .6 * b, 1.3), tone, tell)
    put(y, 'MechHalt', 4.6, O['mech_halt'], tone, tell)
    put(y, 'ThrustStart', 6.03, O['thrust_start'], tone, tell)
    put(y, 'ThrustEnd', 10., O['thrust_end'], tone, tell)
    put(y, 'MechBrake', 10.15, O['mech_brake_loud'], tone, tell)
    put(y, 'MechHalt', 12., O['mech_halt'] * 1.2, tone, tell)
    put(y, 'Jump', 14., 1.5 * .8, 1., tell)
    put(y, 'ThrustStart', 14.3, O['thrust_start'] * .7, tone, tell)
    put(y, 'ThrustEnd', 16.2, O['thrust_end'], tone, tell)
    hard = 3400 / 1900 * heft ** .6
    put(y, 'LandCrash', 18., O['land'] * min(.55 + .4 * hard, 1.25), tone, tell)
    save('mech', y, tell, [('stands', .2, 1), ('walks', 2, 4), ('burst', 6, 7), ('full', 8, 10), ('slides', 10, 12), ('hovers', 14.6, 16), ('lands', 18, 19)])


def speeder():
    secs, top = 20., 4300.
    v = curve([(0, 0), (1, 0), (2, 1500), (3.5, 3300), (5, 4200), (5.6, 5400), (7, 6000), (10, 6000), (11, 2600), (11.8, 300), (13, 0), (15, 0), (17, 2800), (20, 4000)], secs)
    m = measures(v, top, top * .3, O['car_push'], O['car_brake'])
    hit = lambda t, k: k * np.exp(-np.maximum(np.arange(len(v)) / FPS - t, 0) * 7) * (np.arange(len(v)) / FPS >= t)
    m['load'] = 1 + hit(8.2, 1.2)
    m['thrust'] = follow(np.where(np.gradient(v) > .5, 1., np.where(v > 5000, 1.4, 0.)), 9, 4)
    tell = []
    y = loops('speeder', m, 1., secs, tell) + wind(v, O['wind_car'], secs, tell)
    put(y, 'SkimBurst', 5.05, O['burst'] * 1.7, 1., tell)
    for i in range(9):
        put(y, 'RushPast', 6.2 + .42 * i - .17, O['rush'] * (.35 + .65 * (.9, .5, .7)[i % 3]), 1.1, tell)
    put(y, 'SkimDip', 8.2, O['dip'], 1., tell)
    put(y, 'SkimBrake', 10.1, O['car_brake_loud'] * 1.1, 1., tell)
    save('speeder', y, tell, [('idles', .2, 1), ('sets off', 1, 3), ('fast', 4, 5), ('burst', 5, 6), ('full', 7, 10), ('brakes', 10, 11.8)])


def clash():
    """as Agent 2 has timed it since build 68: a lock with its pushes; then the hand takes hold, wrenches, the blade goes in, is leant on, torn out, and it goes up"""
    y, tell = np.zeros(int(10.5 * R)), []
    for i in range(16):
        put(y, 'ClashTick', .3 + .11 * i + .03 * (i % 3), .9, 1 + .04 * (i % 3 - 1), tell)
    a = 2.9
    for name, t, g in (('ThrustStart', .1, .8), ('ExeShove', .55, .7), ('ExeTwist', 1.55, .8), ('ExeBlade', 2.55, .95), ('ExeSag', 3.05, .5), ('ExePlate', 3.2, .5), ('ExeYank', 3.55, .75), ('ExePlate', 4.0, .6), ('ExeBlow', 5.05, .8)):
        put(y, name, a + t, g, 1., tell)
    save('execution', y, tell, [('lock', .3, 2.3), ('takes', 3.4, 4.3), ('twists', 4.45, 5.4), ('blade', 5.45, 5.9), ('leans', 5.95, 6.4), ('yanks', 6.45, 7.1), ('blows', 7.95, 9)])

for f in (mech, speeder, clash):
    f()
