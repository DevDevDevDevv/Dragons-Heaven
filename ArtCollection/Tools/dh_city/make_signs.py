"""make_signs.py -- paints T_DH_CitySigns (8 x 8 cells, invented lettering) and T_DH_Paving (tiles every 12 m: R joints of the big slabs, G slab tone, B joints of the cobbles, A cobble tone)"""
import os, math, sys
import numpy as np
W = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(W, 'plan_map.py')).read())
TX = os.path.abspath(os.path.join(W, '..', '..', 'Environment', 'City', 'Textures'))
os.makedirs(TX, exist_ok=True)
C = 256
r = np.random.default_rng(1988)
S = np.zeros((8 * C, 8 * C, 3), np.float32) + col('#EADFC0')


def cell(a, b, w, h):
    return S[b * C:(b + h) * C, a * C:(a + w) * C]


def seg(X, Y, p, q):
    d = np.subtract(q, p)
    t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1]) / (d @ d + 1e-9), 0, 1)
    return np.hypot(X - p[0] - t * d[0], Y - p[1] - t * d[1])


def arc(X, Y, c, R, a0, a1):
    a = np.linspace(a0, a1, 9)
    D = 1e9
    for u, v in zip(a[:-1], a[1:]):
        D = np.minimum(D, seg(X, Y, (c[0] + R * math.cos(u), c[1] + R * math.sin(u)), (c[0] + R * math.cos(v), c[1] + R * math.sin(v))))
    return D


# an alphabet of twenty letters: a stem or a bow, a crossing, and a mark; drawn on a unit square
def letter(X, Y, n):
    q = np.random.default_rng(500 + n)
    D = 1e9
    k = n % 5
    if k == 0:
        D = np.minimum(seg(X, Y, (.25, .12), (.25, .88)), arc(X, Y, (.42, .36), .24, -1.6, 1.9))
    elif k == 1:
        D = np.minimum(arc(X, Y, (.5, .5), .34, .5, 5.4), seg(X, Y, (.5, .5), (.86, .5)))
    elif k == 2:
        D = np.minimum(seg(X, Y, (.12, .2), (.88, .2)), np.minimum(seg(X, Y, (.5, .2), (.5, .62)), arc(X, Y, (.36, .66), .18, -.3, 2.9)))
    elif k == 3:
        D = np.minimum(seg(X, Y, (.2, .85), (.5, .14)), np.minimum(seg(X, Y, (.5, .14), (.8, .85)), arc(X, Y, (.5, .9), .28, 3.5, 5.9)))
    else:
        D = np.minimum(arc(X, Y, (.32, .4), .2, 1.4, 6.3), np.minimum(seg(X, Y, (.52, .4), (.52, .88)), arc(X, Y, (.72, .5), .2, 3.1, 7.2)))
    m = n // 5
    if m == 1:
        D = np.minimum(D, np.hypot(X - .8, Y - .16) - .035)
    elif m == 2:
        D = np.minimum(D, seg(X, Y, (.15, .5), (.42, .5)))
    elif m == 3:
        D = np.minimum(D, seg(X, Y, (.3, .96), (.75, .96)))
    return D


def write(A, x, y, h, word, c, w=.085, down=False, gap=.95):
    """a word: letters h pixels high from x, y; down writes from top to bottom"""
    H, L = A.shape[:2]
    for i, n in enumerate(word):
        ox, oy = (x, y + i * h * gap * 1.08) if down else (x + i * h * gap, y)
        i0, i1, j0, j1 = int(max(0, ox)), int(min(L, ox + h)), int(max(0, oy)), int(min(H, oy + h))
        if i1 <= i0 or j1 <= j0:
            continue
        X, Y = np.meshgrid((np.arange(i0, i1) + .5 - ox) / h, (np.arange(j0, j1) + .5 - oy) / h)
        a = np.clip((w - letter(X, Y, n)) * h + .5, 0, 1)[..., None]
        A[j0:j1, i0:i1] = A[j0:j1, i0:i1] * (1 - a) + c * a


def disc(A, x, y, R, c, ring=0):
    Y, X = np.mgrid[0:A.shape[0], 0:A.shape[1]] + .5
    d = np.hypot(X - x, Y - y) - R
    d = np.abs(d + ring / 2) - ring / 2 if ring else d
    a = np.clip(.5 - d, 0, 1)[..., None]
    A[:] = A * (1 - a) + c * a


def poly(A, P, c):
    Y, X = np.mgrid[0:A.shape[0], 0:A.shape[1]] + .5
    ins = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        ins ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0 + 1e-9) + x0)
    A[ins] = c


def border(A, c, w=9, g=10):
    A[g:g + w, g:-g] = c
    A[-g - w:-g, g:-g] = c
    A[g:-g, g:g + w] = c
    A[g:-g, -g - w:-g] = c


INK, RED, TEAL, CREAM, OCH, IND, ROSE, GRN = [col(h) for h in ('#33291F', '#A9452F', '#3F827B', '#F1E6C8', '#D59B3A', '#3F4A70', '#C98A78', '#66753F')]
word = lambda n: [int(q) for q in r.integers(0, 20, n)]
for a, b, bg, fg, em in ((0, 0, RED, CREAM, 'sun'), (4, 0, TEAL, CREAM, 'drop'), (0, 1, CREAM, RED, 'sun'), (4, 1, IND, OCH, 'ring'), (0, 2, OCH, INK, 'gear'), (4, 2, GRN, CREAM, 'gear'), (0, 5, col('#5E6A44'), CREAM, 'wing'), (4, 5, col('#4D4741'), OCH, 'wing')):
    A = cell(a, b, 4, 1)
    A[:] = bg
    border(A, fg, 6, 12)
    x, y = 128, 128
    if em == 'sun':
        disc(A, x, y, 48, fg)
        for i in range(12):
            t = TAU * i / 12
            poly(A, [(x + 58 * math.cos(t - .09), y + 58 * math.sin(t - .09)), (x + 58 * math.cos(t + .09), y + 58 * math.sin(t + .09)), (x + 82 * math.cos(t), y + 82 * math.sin(t))], fg)
    elif em == 'drop':
        disc(A, x, y + 18, 46, fg), poly(A, [(x - 41, y), (x + 41, y), (x, y - 78)], fg), disc(A, x, y + 18, 26, bg)
    elif em == 'ring':
        disc(A, x, y, 72, fg, 12), disc(A, x, y, 40, fg, 12), disc(A, x, y, 12, fg)
    elif em == 'gear':
        for i in range(8):
            t = TAU * i / 8
            poly(A, [(x + q * math.cos(t + s), y + q * math.sin(t + s)) for q, s in ((40, -.24), (76, -.16), (76, .16), (40, .24))], fg)
        disc(A, x, y, 54, fg), disc(A, x, y, 24, bg)
    else:
        for i in range(3):
            poly(A, [(x - 84, y - 44 + 30 * i), (x + 78 - 26 * i, y - 40 + 30 * i), (x + 60 - 26 * i, y - 22 + 30 * i), (x - 52, y - 22 + 30 * i)], fg)
    write(A, 250, 66, 122, word(6), fg)
for i, (bg, fg) in enumerate(((RED, CREAM), (CREAM, INK), (TEAL, CREAM), (OCH, RED), (IND, CREAM), (CREAM, TEAL), (ROSE, INK), (GRN, CREAM))):
    A = cell(i, 3, 1, 3)[:2 * C] if False else cell(i, 3, 1, 3)
    if i in (0, 1, 2, 3, 4, 5, 6, 7):
        H = 2 * C                                                            # rows 3 and 4; row 5 belongs to the garrison boards
        A[:H] = bg
        border(A[:H], fg, 6, 10)
        write(A[:H], 58, 40, 138, word(3), fg, down=True)
# posters
A = cell(0, 6, 4, 2)                                                         # come and ride the tram: a sun over the dunes
A[:] = col('#E9C987')
disc(A, 700, 230, 170, RED), disc(A, 700, 230, 200, RED, 8), disc(A, 700, 230, 228, RED, 4)
Y, X = np.mgrid[0:512, 0:1024] + .5
for y0, am, ph, c in ((330, 40, .3, col('#D9A45C')), (390, 30, 2.1, col('#C98A4A')), (450, 24, 4., TEAL)):
    A[Y > y0 + am * np.sin(X / 170 + ph)] = c
for i in range(3):
    x = 500 + i * 150
    poly(A, [(x, 330), (x + 12, 296), (x + 128, 296), (x + 140, 330), (x + 140, 372), (x, 372)], CREAM)
    for j in range(4):
        poly(A, [(x + 16 + j * 30, 308), (x + 36 + j * 30, 308), (x + 36 + j * 30, 338), (x + 16 + j * 30, 338)], IND)
A[384:392, 470:] = INK
write(A, 40, 60, 118, word(3), INK), write(A, 40, 200, 74, word(5), RED), write(A, 40, 300, 46, word(7), INK)
border(A, INK, 7, 8)
A = cell(4, 6, 4, 2)                                                         # cool water from the guild
A[:] = TEAL
for i in range(24):
    t0, t1 = TAU * i / 24, TAU * (i + .5) / 24
    poly(A, [(300, 256), (300 + 900 * math.cos(t0), 256 + 900 * math.sin(t0)), (300 + 900 * math.cos(t1), 256 + 900 * math.sin(t1))], TEAL * 1.18)
disc(A, 300, 256, 190, CREAM)
poly(A, [(220, 170), (380, 170), (400, 210), (410, 330), (360, 420), (240, 420), (190, 330), (200, 210)], RED), poly(A, [(250, 110), (350, 110), (336, 172), (264, 172)], RED)
disc(A, 432, 268, 58, RED, 18), poly(A, [(206, 260), (396, 260), (404, 310), (198, 310)], CREAM)
for i in range(5):
    disc(A, 225 + i * 38, 285, 11, IND)
write(A, 560, 70, 150, word(3), CREAM), write(A, 560, 250, 84, word(5), OCH), write(A, 560, 368, 60, word(7), CREAM)
border(A, CREAM, 7, 8)
for y0, y1, w in ((0, 3, 4), (3, 5, 1), (5, 8, 4)):                              # the panels of the kit run from right to left: every picture is laid in mirrored
    for x0 in range(0, 8, w):
        Q = cell(x0, y0, w, y1 - y0)
        Q[:] = Q[:, ::-1].copy()
g = grain(8 * C, 700, 3) * .5 + grain(8 * C, 60, 4) * .5 - .5                 # sun-bleached and a little scuffed
S = S * (1 + g[..., None] * .16) + 10 * g[..., None]
scuff = np.clip((grain(8 * C, 260, 9) - .86) * 9, 0, 1)[..., None]
S = S * (1 - scuff * .6) + col('#CDBD98') * scuff * .6
png(os.path.join(TX, 'T_DH_CitySigns.png'), S)

n = 1024                                                                     # ---- paving, 12 m across
X, Y = np.meshgrid((np.arange(n) + .5) / n * 12, (np.arange(n) + .5) / n * 12)
wob = lambda k, s: (np.tile(0, 1) + np.sin(TAU * X / 12 * k + s) * .5 + np.sin(TAU * Y / 12 * (k + 1) + 2 * s) * .5)
x, y = X + wob(3, 1.) * .05, Y + wob(4, 2.) * .05
row = np.floor(y / 1.5)
hsh = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7) * 43758.5453))[0]
off = (row % 2) * 1.0 + (row % 4 > 1) * .5
u = (x + off) % 12
c = np.floor(u / 2.)
dx, dy = np.minimum(u % 2., 2. - u % 2.), np.minimum(y % 1.5, 1.5 - y % 1.5)
j1 = 1 - np.clip((np.minimum(dx, dy) - .022) / .03, 0, 1)
t1 = hsh(c % 6, row % 8)
K = 13                                                                       # cobbles: cells round scattered points
pts = np.array([((i + .5 + (r.random() - .5) * .62) * 12 / K, (j + .5 + (r.random() - .5) * .62) * 12 / K) for j in range(K) for i in range(K)])
d1, d2, id_ = np.full((n, n), 9.), np.full((n, n), 9.), np.zeros((n, n))
for q, (a, b) in enumerate(pts):
    ex, ey = np.abs(x - a), np.abs(y - b)
    d = np.hypot(np.minimum(ex, 12 - ex), np.minimum(ey, 12 - ey))
    m = d < d1
    d2 = np.where(m, d1, np.minimum(d2, d))
    id_ = np.where(m, q, id_)
    d1 = np.where(m, d, d1)
j2 = 1 - np.clip((d2 - d1 - .03) / .05, 0, 1)
t2 = hsh(id_, id_ * 0 + 3)
png(os.path.join(TX, 'T_DH_Paving.png'), np.stack([j1, t1, j2, t2], 2) * 255)
print('signs and paving painted')
