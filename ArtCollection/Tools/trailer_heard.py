"""what the game itself played during a take, put back under the picture (used by trailer_sound.py)

dh_trailer.py writes for each picture of a take a mark into the log, and the engine writes every sound it starts between those marks, with its place.
    python trailer_heard.py <take> [take ...]     takes the sounds of a take out of the log: Saved/Films/roll/<take>.sounds.json   (plain Python will do)
In trailer_sound.py: under(film, first, secs) gives the noises of that piece of film in stereo, some of them ringing on behind its end.
    where    each sound from its side and its distance, seen from the camera; far ones duller
    order    never the same recording twice running: the takes of a sound are shuffled like cards, and each comes a little higher or lower, louder or softer
    steps    on her feet, from the ground she is on (sand, stone, wood) and as hard as she runs"""
import json, math, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROLL = os.path.join(ROOT, 'Saved', 'Films', 'roll')
MARK = re.compile(r'TAKEMARK (\S+) (-?\d+)')
NEW = re.compile(r'New ActiveSound (\S+) Comp: (.*?) Loc: X=(-?[\d.]+) Y=(-?[\d.]+) Z=(-?[\d.]+)')


def pick(takes):
    with open(os.path.join(ROOT, 'Saved', 'Logs', 'MyProject.log'), encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    for k in takes:
        out, n, on, was = [], None, False, None
        for l in lines:
            m = MARK.search(l)
            if m:
                on = m.group(1) == k
                n = int(m.group(2))
                if on and was is not None and n < was:             # taken again: only the last time counts
                    out = []
                was = n if on else was
                continue
            if on:
                m = NEW.search(l)
                if m:
                    out.append([n, m.group(1), round(float(m.group(3))), round(float(m.group(4))), round(float(m.group(5))), m.group(2)])
        with open(os.path.join(ROLL, k + '.sounds.json'), 'w') as f:
            json.dump(out, f)
        names = {}
        for q in out:
            names[q[1]] = names.get(q[1], 0) + 1
        print('HEARD', k, len(out), names)


if __name__ == '__main__' and '--' not in sys.argv:
    pick(sys.argv[1:])
    sys.exit()

import wave
import numpy as np
import snd_kit as K
from snd_kit import N, R, T, band, dec, noise, put, sub, unit

# what: how near it must be to be heard in full (metres), how loud beside the others, how long it may ring
KINDS = [('Step', 7, .5), ('MechFootHeavy', 60, 1.), ('MechFoot', 45, .85), ('Blast', 160, 1.1), ('Gun', 110, .95), ('Foot', 40, .8), ('Missile', 90, .8), ('Mech', 50, .9), ('Clash', 60, .9), ('Exe', 60, .95), ('GuardBreak', 60, 1.),
         ('Land', 45, .9), ('Thrust', 60, .7), ('Boost', 60, .7), ('Skim', 45, .7), ('MachinePast', 45, .9), ('RushPast', 30, .8), ('Ship', 300, .8), ('Thunder', 900, .8), ('Loop', 40, .6), ('Boot', 7, .5), ('Blow', 9, .85), ('On', 9, .6), ('Move', 7, .3), ('Take', 8, .8), ('', 15, .6)]
THIN = (('GunAuto', .13), ('Shot', .3), ('SkimDip', .6), ('SkimBrake', .8))   # many machines at once: the same kind of noise again no sooner than this, or it becomes a wall
SPEECH = ('Voice', 'Paper', 'PenTick', 'Radio', 'Siren')          # not under music
KNOWN, DECK = {}, {}
Dice = np.random.default_rng(1988)


def kind(name):
    return next(q for q in KINDS if name.startswith(q[0]))


def load(name):
    if name not in KNOWN:
        p = os.path.join(ROOT, 'ArtCollection', 'FX', 'Sounds', 'SW_DH_%s.wav' % name)
        if not os.path.exists(p):
            KNOWN[name] = None
        else:
            with wave.open(p) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
                x = x.reshape(-1, w.getnchannels()).mean(1)
                if w.getframerate() != R:
                    x = np.interp(np.arange(0, len(x), w.getframerate() / R), np.arange(len(x)), x)
            KNOWN[name] = x
    return KNOWN[name]


def bent(x, q):
    return np.interp(np.arange(0, len(x) - 1, q), np.arange(len(x)), x)


def draw(name):
    """the next card of the shuffled deck of this sound; never the last one of the old deck first"""
    base = re.sub(r'_\d+$', '', name)
    D = DECK.setdefault(base, dict(all=None, left=[], last=None))
    if D['all'] is None:
        D['all'] = [q for q in [load(base)] + [load('%s_%d' % (base, i)) for i in range(2, 13)] if q is not None]
        if 0 < len(D['all']) < 4:                              # too few to shuffle: others of its kind from the same ones, bent and closed differently
            for i in range(4 - len(D['all'])):
                x = bent(D['all'][i % len(D['all'])], (.93, 1.06, .97)[i])
                D['all'].append(K.band(x, 0, (6500, 14000, 9000)[i])[:len(x)])
    if not D['all']:
        return None
    if not D['left']:
        D['left'] = list(Dice.permutation(len(D['all'])))
        if D['left'][0] == D['last'] and len(D['left']) > 1:
            D['left'].append(D['left'].pop(0))
    D['last'] = D['left'].pop(0)
    return bent(D['all'][D['last']], 2 ** (Dice.uniform(-.9, .9) / 12)) * 10 ** (Dice.uniform(-2., 1.) / 20)


def ground_at(x, y):
    """metres. In the city it is stone, outside it sand"""
    return 'BootStone' if 900 < x < 1900 and -620 < y < 620 else 'BootSand'


def contacts(rows, rate=30.):
    """[(picture, foot, x, y, speed)]: the pictures in which a foot of hers comes to stand. The game drops steps further off than 13 m from the camera, a film must not"""
    ns, out = sorted(rows), []
    for i in (0, 3):
        down, since = True, 99
        for a, b in zip(ns, ns[1:]):
            p, q = rows[a].get('feet'), rows[b].get('feet')
            if not p or not q or b != a + 1:
                continue
            v = math.hypot(q[i] - p[i], q[i + 1] - p[i + 1]) * rate
            own = max(rows[b].get('speed', 0), 60.)
            stands = v < own * .42 and q[i + 2] < 9.
            since += 1
            if stands and not down and since > 5 and rows[b].get('speed', 0) > 60:
                out.append((b, i // 3, q[i], q[i + 1], rows[b]['speed']))
                since = 0
            down = stands if stands or v > own * .8 else down
    return sorted(out)


# ---------------------------------------------------------------- a piece of film
def under(film, first, secs, rate=30., tail=1.6, skip=(), gains=None, only=None):
    """stereo, secs + tail long. gains: {start of a name: louder or softer}"""
    out = np.zeros((2, N(secs + tail)))
    pf, ps = (os.path.join(ROLL, film + e) for e in ('.heard.json', '.sounds.json'))
    if not (os.path.exists(pf) and os.path.exists(ps)):
        print('SILENT', film)
        return out
    rows = {r['n']: r for r in json.load(open(pf))}
    lo, last = min(rows), max(rows)
    row = lambda n: rows.get(max(lo, min(n, last))) or rows[last]
    told = []

    def loud(name):
        return next((v for k, v in (gains or {}).items() if name.startswith(k)), 1.)

    def seat(cam, x, y, z):
        dx, dy, dz = (x - cam[0]) / 100, (y - cam[1]) / 100, (z - cam[2]) / 100
        a = math.atan2(dy, dx) - math.radians(cam[3])
        flat = math.hypot(dx, dy)
        return math.sqrt(flat * flat + dz * dz), math.sin(a) * min(1., flat / 4.) * .75

    def lay(x, at, g, pan, far):
        if far > 25:
            x = band(x, 0, max(900., 15000. * math.exp(-far / 260.)))[:len(x)]
        if at < 0:                                             # began before the cut: what still rings of it, eased in
            x = x[N(-at):].copy()
            m = min(len(x), N(.12))
            x[:m] *= np.linspace(0, 1, m)
            at = 0.
        if not len(x):
            return
        for c, w in enumerate((math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4))):
            put(out[c], x, at, g * w * 1.25)

    sounds = [q for q in json.load(open(ps)) if not q[1].startswith(('SW_DH_Step', 'SW_DH_Boot'))]
    for n, foot, x, y, v in contacts(rows, rate):
        sounds.append([n, 'SW_DH_' + ground_at(x / 100, y / 100), x, y, row(n)['cam'][2] - 120, 'her %d' % foot])
    since = {}
    for n, full, x, y, z, comp in sorted(sounds):
        name = full.replace('SW_DH_', '')
        t = n / rate - first
        if t < -1.2 or t >= secs or not full.startswith('SW_DH_') or name.startswith('Loop') or name.startswith(SPEECH) or name.startswith(tuple(skip) or ('~',)) or (only and not name.startswith(tuple(only))):
            continue
        near, g = kind(name)[1:]
        far, pan = seat(row(n)['cam'], x, y, z)
        g = g * loud(name) * min(1., near / max(far, .1)) ** 1.15
        if g < .004:
            continue
        rest = next((v for k, v in THIN if name.startswith(k)), 0.)
        if n >= last or (rest and t - since.get(rest, (-9., 0.))[0] < rest and g < since[rest][1] * 1.8):
            continue                                           # what is written behind the last mark came after the take
        since[rest] = (t, g)
        r = row(n)
        s = draw(name)
        if s is None:
            continue
        if comp.startswith('her '):
            hard = min(1.2, .3 + r.get('speed', 300) / 650.)
            s = band(s, 0, 4000 + 9000 * hard)[:len(s)] * hard
        lay(s, t, g, pan, far)
        told.append((round(t, 2), name, round(g, 2)))
    # what runs on: each machine's own voices, as loud and as high as the game had them in each picture
    f0, m = int(round(first * rate)), int(math.ceil(secs * rate)) + int(tail * rate) + 1
    names = set()
    for i in range(m):
        names |= set(row(f0 + i)['loops'])
    ts = np.arange(m) / rate
    for who in sorted(names):
        name = who.split('/')[1].replace('SW_DH_', '')
        x = load(name)
        if x is None or name.startswith(tuple(skip) or ('~',)) or (only and not name.startswith(tuple(only))):
            continue
        near, k = kind(name)[1:]
        G, P, S = [], [], []
        for i in range(m):
            r = row(f0 + i)
            v = r['loops'].get(who)
            if not v:
                G.append(0.), P.append(P[-1] if P else 1.), S.append(S[-1] if S else 0.)
                continue
            far, pan = seat(r['cam'], *v[2:])
            G.append(v[0] * min(1., near / max(far, .1)) ** 1.1), P.append(v[1]), S.append(pan)
        if max(G) < .004:
            continue
        tt = T(secs + tail)
        env = np.interp(tt, ts, G) * np.clip((secs + .55 - tt) / .5, 0, 1) * np.clip(tt / .12, 0, 1)
        ph = np.cumsum(np.interp(tt, ts, P)) + Dice.integers(len(x))
        y = np.interp(ph % (len(x) - 1), np.arange(len(x)), x)
        pan = np.interp(tt, ts, S)
        out[0] += y * env * k * loud(name) * np.cos((pan + 1) * np.pi / 4) * 1.25
        out[1] += y * env * k * loud(name) * np.sin((pan + 1) * np.pi / 4) * 1.25
        told.append(('runs', name, round(max(G), 2)))
    print('UNDER', film, first, secs, told[:40])
    return out
