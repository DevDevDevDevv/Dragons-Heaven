"""draws the plan: raster helpers, a check picture, and the paper map the game shows"""
import struct, zlib, math
import numpy as np
TAU = 2 * math.pi


def png(path, A):
    A = np.clip(A, 0, 255).astype(np.uint8)
    h, w, c = A.shape
    raw = b''.join(b'\0' + A[i].tobytes() for i in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2 if c == 3 else 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 7)) + ch(b'IEND', b''))


def col(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def box_mask(X, Y, b):
    c, s = math.cos(math.radians(b['yaw'])), math.sin(math.radians(b['yaw']))
    u, v = (X - b['x']) * c + (Y - b['y']) * s, -(X - b['x']) * s + (Y - b['y']) * c
    return (np.abs(u) < b['w'] / 2) & (np.abs(v) < b['d'] / 2)


def check_picture(path):
    A = np.empty((N, N, 3))
    A[:] = col('#E6CF93')
    A[SD < 0] = col('#F6EDD5')
    A[TER > 2] = A[TER > 2] * .8 + np.array([90, 150, 150]) * .2
    A[IN < 16] = col('#B9A988')
    for x, y, r, c in TOWERS:
        A[np.hypot(gx - x, gy - y) < r] = col('#4A5378')
    C = dict(core='#D9813A', terrace='#5FA59B', gate='#C98A78', bazaar='#B7573F', south='#8FA04A', works='#7F7568', mil='#5E6A44', old='#C9963F')
    for b in B:
        i0, i1, j0, j1 = [int(np.clip(q - O, 0, N)) for q in (b['x'] - 24, b['x'] + 24, b['y'] - 24, b['y'] + 24)]
        m = box_mask(gx[j0:j1, i0:i1], gy[j0:j1, i0:i1], b)
        A[j0:j1, i0:i1][m] = col(C[b['q']])
    for p in PROPS:
        i, j = int(p['x'] - O), int(p['y'] - O)
        A[j - 1:j + 1, i - 1:i + 1] = 0 if p['m'].startswith('tram') else (200, 30, 160)
    for p in globals().get('PTS', []):
        i, j = int(p[0] - O), int(p[1] - O)
        A[j, i] = (20, 60, 220)
    png(path, A)


def up(R, n, x0, x1, y0, y1):
    """bilinear sample of a 1 m raster on an n x n picture"""
    X, Y = np.meshgrid(np.linspace(x0, x1, n, False) + (x1 - x0) / n / 2, np.linspace(y0, y1, n, False) + (y1 - y0) / n / 2)
    u, v = np.clip(X - O - .5, 0, N - 1.001), np.clip(Y - O - .5, 0, N - 1.001)
    i, j = u.astype(int), v.astype(int)
    fu, fv = (u - i).astype(np.float32), (v - j).astype(np.float32)
    return (R[j, i] * (1 - fu) + R[j, i + 1] * fu) * (1 - fv) + (R[j + 1, i] * (1 - fu) + R[j + 1, i + 1] * fu) * fv, X, Y


def grain(n, k, seed):
    g = np.random.default_rng(seed).random((k + 1, k + 1))
    t = np.linspace(0, k - 1e-6, n)
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f)[None] + g[i][:, i + 1] * f[None]
    b = g[i + 1][:, i] * (1 - f)[None] + g[i + 1][:, i + 1] * f[None]
    return a * (1 - f)[:, None] + b * f[:, None]


ROUND = dict(home_drum_a=[(0, 0, 6.6)], home_drum_b=[(0, 0, 6.8)], home_trio=[(-4.6, 1.2, 5), (3.6, 1.8, 5.5), (.2, -3.2, 3.9)], flat_hive=[(0, 0, 8)], shop_corner=[(0, 0, 6.6)], inn=[(0, 1, 10.4)], cooler=[(0, 0, 10.6)], pump=[(0, 0, 6.4)],
             bathhouse=[(0, 2, 9.2), (-8.6, -5.6, 4.2), (8.6, -5.6, 4.2), (-9, 8.2, 3.6), (9, 8.2, 3.6)], tanks=[(-8, 3.4, 5.4), (4, 4.6, 4.6), (11, -4.4, 2.8)], watch=[(0, 0, 5.6)], exchange=[(0, 2.4, 9.4)])
USE = {'home': '#D9B98C', 'shop': '#C98A5E', 'inn': '#C9764F', 'civic': '#7FA39A', 'work': '#A89C88', 'mil': '#8C9270'}


def use_of(m):
    return 'shop' if m[:4] == 'shop' or m == 'market_hall' else 'inn' if m == 'inn' else 'civic' if m in ('exchange', 'bathhouse', 'guild', 'research', 'lookout') else 'work' if m in ('works', 'tanks', 'cooler', 'workshop', 'pump') else 'mil' if m in ('barracks', 'command', 'hangar', 'watch') else 'home'


def game_map(path, n=2048, half=560.):
    """the city as a cartographer of the city would ink it: north up, one picture for minimap and big map"""
    k = n / (half * 2)
    sd, X, Y = up(SD, n, -half, half, -half, half)
    pv, _, _ = up(TER, n, -half, half, -half, half)
    ins = inside(X, Y)
    g = grain(n, 300, 1) * .5 + grain(n, 90, 2) * .3 + grain(n, 14, 3) * .2 - .5
    A = np.empty((n, n, 3), np.float32)
    A[:] = col('#DCC79A')
    A += (g * 26)[..., None]
    A[pv > 2.2] += (6, 8, 4)
    hatch = (((X + Y) % 5.) < .9) & (ins < -14)                              # desert outside the wall is hatched
    A[ins < -14] = A[ins < -14] * .94
    A[hatch] = A[hatch] * .86 + col('#6A5743') * .14
    ink = col('#2B211B')
    st = sd + g * .8
    m = np.clip(.5 - st * k, 0, 1)[..., None]
    A = A * (1 - m) + (col('#F4EAD0') + (g * 14)[..., None]) * m
    e = np.clip(1.1 - np.abs(st) * k * .9, 0, 1)[..., None] * .55
    A = A * (1 - e) + col('#6A5743') * e
    tsd = terrace_sd(X, Y)                                                   # the raised quarter's wall, with teeth on its low side
    e = np.clip(1.6 - np.abs(tsd) * k * .8, 0, 1) * (sd > 2.5)
    teeth = (tsd > -3.4) & (tsd < 0) & (((np.arctan2(Y, X) * np.hypot(X, Y) + np.hypot(X, Y)) % 4.2) < .9) & (sd > 2.5)
    e = np.maximum(e, teeth * .8)[..., None]
    A = A * (1 - e) + ink * e

    def shape(sdf, box, fill, w=1.25, sh=2.4):
        J, I = box
        d = sdf * k
        a = A[J, I]
        c = np.clip(.5 - d, 0, 1)[..., None]
        a = a * (1 - c) + (fill + (g[J, I] * 22)[..., None]) * c
        l = np.clip(w - np.abs(d + .4), 0, 1)[..., None]
        A[J, I] = a * (1 - l) + ink * l

    def bx(x, y, r):
        q = [int(np.clip((v + half) * k, 0, n)) for v in (x - r, x + r, y - r, y + r)]
        return slice(q[2], q[3]), slice(q[0], q[1])

    def rects(o, w, d, r=.0):
        b = bx(o['x'], o['y'], math.hypot(w, d) / 2 + 3)
        c, s = math.cos(math.radians(o['yaw'])), math.sin(math.radians(o['yaw']))
        u, v = (X[b] - o['x']) * c + (Y[b] - o['y']) * s, -(X[b] - o['x']) * s + (Y[b] - o['y']) * c
        return np.maximum(np.abs(u) - w / 2, np.abs(v) - d / 2), b

    # shadows first, all to the same side
    for b in B:
        r = math.hypot(b['w'], b['d']) / 2
        J, I = bx(b['x'] + 2.2, b['y'] + 2.2, r + 3)
        s_, _b = rects(dict(b, x=b['x'] + 2.0, y=b['y'] + 2.0), b['w'] - 1, b['d'] - 1)
        c = np.clip(.5 - s_ * k, 0, 1)[..., None] * .42
        A[_b] = A[_b] * (1 - c) + col('#6A5743') * c
    for b in B:
        f = col(USE[use_of(b['m'])])
        if b['m'] in ROUND:
            for lx, ly, r in ROUND[b['m']]:
                x, y = loc(b, lx, ly)
                q = bx(x, y, r + 3)
                shape(np.hypot(X[q] - x, Y[q] - y) - r, q, f)
                q = bx(x, y, r)
                shape(np.hypot(X[q] - x, Y[q] - y) - r * .45, q, f * 1.06, .8)
        else:
            s_, q = rects(b, b['w'] - .8, b['d'] - .8)
            shape(s_, q, f)
            if b['m'][:4] in ('home', 'work', 'hang', 'mark'):               # ridge
                s_, q = rects(b, b['w'] * .86, .5)
                shape(s_, q, f * .8, 0)
    for p in PROPS:
        if p['m'] in ('fountain_a', 'sunwheel'):
            q = bx(p['x'], p['y'], 11)
            shape(np.hypot(X[q] - p['x'], Y[q] - p['y']) - 7.2, q, col('#6F9FA6') if p['m'][0] == 'f' else col('#9A3F2C'))
        elif p['m'].startswith('palms'):
            q = bx(p['x'], p['y'], 4)
            shape(np.hypot(X[q] - p['x'], Y[q] - p['y']) - 1.9 - .5 * np.sin(6 * np.arctan2(Y[q] - p['y'], X[q] - p['x'])), q, col('#87955A'), .8)
        elif p['m'].startswith('stall'):
            s_, q = rects(p, 4.4, 3)
            shape(s_, q, col(p['tint']), .9)
        elif p['m'] == 'station':
            s_, q = rects(dict(p, x=loc(p, 4.2, 0)[0], y=loc(p, 4.2, 0)[1]), 5, 25)
            shape(s_, q, col('#5FA59B'))
    for x, y, r, c in TOWERS:
        J, I = bx(x + 4, y + 4, r + 3)
        d = np.clip(.5 - (np.hypot(X[J, I] - x - 4, Y[J, I] - y - 4) - r) * k, 0, 1)[..., None] * .4
        A[J, I] = A[J, I] * (1 - d) + col('#6A5743') * d
        for f, h in ((1., '#B9A988'), (.72, '#CDBD98'), (.42, '#E4D6B4')):
            q = bx(x, y, r + 3)
            shape(np.hypot(X[q] - x, Y[q] - y) - r * f, q, col(h), 1.7 if f == 1 else 1.)
    pts = np.array([track(d)[0] for d in np.arange(0, Lt[-1], .5)])          # the tram: a red line with sleepers
    for i, (x, y) in enumerate(pts):
        q = bx(x, y, 2.2)
        d = np.hypot(X[q] - x, Y[q] - y)
        c = np.clip(.5 - (d - (1.5 if (i // 2) % 5 == 0 else .75)) * k, 0, 1)[..., None]
        A[q] = A[q] * (1 - c) + col('#9A3F2C') * c
    wall = np.abs(ins) - 11.
    gate = (X < -480) & (np.abs(Y) < 26)
    w = np.where(gate, 9, wall) * k
    c = np.clip(.5 - w, 0, 1)[..., None]
    A = A * (1 - c) + (col('#A8987A') + (g * 20)[..., None]) * c
    l = np.clip(2.0 - np.abs(w), 0, 1)[..., None]
    A = A * (1 - l) + ink * l
    q = bx(-520, 0, 44)
    for s_ in (-1, 1):
        shape(np.maximum(np.abs(X[q] + 516) - 22, np.abs(Y[q] - s_ * 50) - 26), q, col('#B9A988'), 1.8)
    for cx_, cy_ in CORNER[1:6]:
        q = bx(cx_, cy_, 22)
        shape(np.hypot(X[q] - cx_, Y[q] - cy_) - 16, q, col('#CDBD98'), 1.8)
    png(path, np.dstack([A, faded(ins)]))


def faded(ins):
    """outside the walls the city's sheet thins out into the sheet of the desert"""
    t = np.clip((ins + 62.) / 40., 0, 1)
    return 255 * t * t * (3 - 2 * t)


def world_map(path, n=1536):
    """the whole country, 8 km across, for the time spent outside the walls"""
    s = 4064. / n * 2 / 2
    i = np.clip((np.arange(n) + .5) * 4064 / n, 0, 4063).astype(int)
    h = (np.asarray(RAW)[np.ix_(i, i)].astype(np.float32) - 32768) / 64
    A = np.empty((n, n, 3), np.float32)
    g = grain(n, 260, 5) * .6 + grain(n, 40, 6) * .4 - .5
    A[:] = col('#DCC79A')
    A += (g * 24)[..., None]
    A += np.clip((h - np.median(h)) * .10, -14, 14)[..., None]
    gy_, gx_ = np.gradient(h, 8128. / n)
    lit = np.clip((gx_ * .7 + gy_ * .9) * 1.5, -1, 1)
    sl = np.hypot(gx_, gy_)
    J, I = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
    ink = col('#4D3B2C')
    for th, per in ((.10, 7), (.26, 5), (.5, 3)):                             # pen strokes on the side turned from the light
        m = (lit > th) & (((I + J + (g * 9).astype(int)) % per) == 0)
        A[m] = A[m] * .45 + ink * .55
    rock = np.asarray(np.memmap(os.path.join(ENV, 'World', 'DH_World_Rock.r8'), 'u1', 'r', shape=(4065, 4065)))[np.ix_(i, i)] / 255.
    A = A * (1 - .22 * rock[..., None]) + col('#A5764E') * .22 * rock[..., None]
    path_ = np.asarray(np.memmap(os.path.join(ENV, 'World', 'DH_World_Path.r8'), 'u1', 'r', shape=(4065, 4065)))[np.ix_(i, i)] / 255.
    A = A * (1 - .8 * path_[..., None]) + col('#F4EAD0') * .8 * path_[..., None]
    X, Y = (I + .5) * 8128 / n - 4064 - CX, (J + .5) * 8128 / n - 4064 - CY
    ins = inside(X, Y)
    k = n / 8128.
    c = np.clip(.5 - (-ins) * k, 0, 1)[..., None]
    A = A * (1 - c) + col('#E4D6B4') * c
    l = np.clip(1.8 - np.abs(ins) * k, 0, 1)[..., None]
    A = A * (1 - l) + col('#2B211B') * l
    png(path, A)
