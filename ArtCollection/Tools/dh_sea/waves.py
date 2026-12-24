"""waves.py -- which waves the sea of Dragons Heaven is made of. Used by study.py (a page that shows the sea without the game) and by Content/Python/dh_sea.py.

The sea is a wind spectrum (Pierson and Moskowitz, the same one the FFT oceans use) cut into three bands. Each band is a square of water that fits onto
itself on all sides and is drawn anew every frame as the sum of its waves; every wave runs at the speed deep water gives it. x is the way the wind blows.
Nothing is chosen by hand but the lengths of the squares, which have no common measure, so what one band repeats the others do not."""
import math
import random

TAU = 2 * math.pi
# side of the square (m), shortest and longest wave (m), how many, how narrowly they follow the wind (power of the cosine)
BANDS = [(1531., 74., 760., 72, 5.0), (331., 13., 74., 88, 3.0), (59., 2.4, 13., 88, 2.0)]
SWELLS = 8                                                                    # long waves from a storm far away, in the first band, slanting across the wind


def _way(d, power):
    while True:
        a = d.uniform(-math.pi / 2, math.pi / 2)
        if d.random() < math.cos(a) ** power:
            return a


def table(band):
    """rows of (nx, ny, phase, height at full wind); the last SWELLS rows of band 0 hold the swell, whose height is a share of the whole"""
    side, short, long, many, power = BANDS[band]
    d = random.Random(907 + band)
    B = math.log(long / short)
    rows, seen = [], set()
    for i in range(many):
        for _ in range(200):
            k = TAU / long * math.exp(B * (i + d.random()) / many)
            a = _way(d, power)
            n = (round(k * math.cos(a) * side / TAU), round(k * math.sin(a) * side / TAU))
            if n != (0, 0) and n not in seen:
                break
        seen.add(n)
        k = TAU * math.hypot(*n) / side
        # half of 0.0081 / k^3 is what the spectrum holds at k; the wind takes its share of it in the shader
        rows.append((n[0], n[1], d.uniform(0, TAU), math.sqrt(2 * 0.5 * 0.0081 / k ** 3 * k * B / many)))
    if band == 0:
        got = set()
        while len(got) < SWELLS:
            k, a = TAU / d.uniform(170, 330), math.radians(34) + d.gauss(0, 0.16)
            n = (round(k * math.cos(a) * side / TAU), round(k * math.sin(a) * side / TAU))
            if n not in got:
                got.add(n)
                rows.append((n[0], n[1], d.uniform(0, TAU), 0.25 * math.sqrt(2. / SWELLS)))
    return rows


def text(band, glsl=False):
    """the same as an array for the shader"""
    R = table(band)
    f = lambda r: '(%d.0, %d.0, %.4f, %.6f)' % r
    if glsl:
        return 'const vec4 WAVES[%d] = vec4[%d](%s);' % (len(R), len(R), ', '.join('vec4' + f(r) for r in R))
    return 'static const float4 WAVES[%d] = {%s};' % (len(R), ', '.join('float4' + f(r) for r in R))


def book():
    """Data/sea.json: what the game has to know besides the shader. The states and the weather of the flight stand in states.json, there they are changed."""
    import json, os
    here = os.path.dirname(os.path.abspath(__file__))
    d = json.load(open(os.path.join(here, 'states.json'), encoding='utf-8'))
    out = dict(note='written by ArtCollection/Tools/dh_sea/waves.py json from states.json', windTo=d['flight']['windTo'], under=d['flight']['under'], out=d['flight']['out'], back=d['flight']['back'])
    out['states'] = [dict(id=k, **d[k]) for k in ('calm', 'moderate', 'rough', 'storm')]
    out['bands'] = [dict(side=b[0], number=[round(TAU * math.hypot(r[0], r[1]) / b[0], 6) for r in table(i)[:b[3]]], height=[round(r[3], 6) for r in table(i)[:b[3]]]) for i, b in enumerate(BANDS)]
    p = os.path.normpath(os.path.join(here, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data', 'sea.json'))
    open(p, 'w', encoding='utf-8', newline='\n').write(json.dumps(out, indent=1))
    print('BOOK', p)


if __name__ == '__main__':
    import sys
    if 'json' in sys.argv:
        book(); sys.exit()
    for b in range(3):
        R = table(b)
        print(b, len(R), 'waves, lengths', sorted(round(BANDS[b][0] / math.hypot(r[0], r[1])) for r in R)[::12])
    for U in (4, 7, 11, 16, 23):
        v = [0, 0]
        for b in range(3):
            for r in table(b)[:BANDS[b][3]]:
                k = TAU * math.hypot(r[0], r[1]) / BANDS[b][0]
                a = r[3] * math.exp(-0.625 * (0.774 * 9.81 / U ** 2 / k) ** 2)
                v[0] += a * a / 2; v[1] += (a * k) ** 2 / 2
        print('wind %2d m/s: waves %.1f m high, slope %.3f' % (U, 4 * math.sqrt(v[0]), math.sqrt(v[1])))
