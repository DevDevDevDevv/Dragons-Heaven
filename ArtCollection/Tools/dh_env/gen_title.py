"""The painted parts of the main menu, made from strokes and noise (numpy only): the title in brush lettering, the sheet of paper, the dry stroke
behind the chosen line.
Run: run.ps1 dh_env/gen_title.py    writes ArtCollection/Presentation/Title/T_DH_Title*.png

A stroke is a line with a width along it. Every pixel near it knows how far along (u) and how far across (v) it lies, and the hairs of the brush are
noise stretched along u: where the brush runs dry only some of them still leave ink."""
import os, struct, sys, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Presentation', 'Title')
os.makedirs(OUT, exist_ok=True)
INK, RED, CREAM = (0x24, 0x1B, 0x17), (0xA8, 0x46, 0x2E), (0xEA, 0xDF, 0xC4)


def png(name, a):
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    h, w, _ = a.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, w * 4)], 1).tobytes()

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(os.path.join(OUT, name + '.png'), 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
    print('wrote', name, a.shape)


def n01(a):
    a = a - a.min()
    return a / a.max()


def fnoise(h, w, size, ax=1., ay=1., seed=0):
    n = np.random.default_rng(seed).standard_normal((h, w))
    f = np.hypot(np.fft.fftfreq(h)[:, None] * ay, np.fft.rfftfreq(w)[None] * ax)
    return n01(np.fft.irfft2(np.fft.rfft2(n) * np.exp(-(f * size) ** 2 * 2), (h, w)))


def fbm(h, w, size, octaves=4, ax=1., ay=1., seed=0):
    return n01(sum(fnoise(h, w, size / 2 ** o, ax, ay, seed + 17 * o) * .5 ** o for o in range(octaves)))


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(p, n=90):
    """Catmull-Rom through the points"""
    p = np.asarray(p, float)
    if len(p) == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    m = max(8, n // (len(p) - 1))
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1:]])


HAIR = fbm(1024, 1024, 60, 4, ax=2.2, ay=.055, seed=5)      # long along x: the hairs of the brush
ROUGH = fbm(1024, 1024, 34, 4, seed=9)


def stroke(A, pts, w, wide=(.75, 1., .85), dry=(0., .1, .75), seed=0, bow=0.):
    """adds ink to the coverage A.  pts in pixels, w half width in pixels; wide and dry at the beginning, the middle and the end"""
    H, W = A.shape
    c = curve(pts)
    seg = np.hypot(*(c[1:] - c[:-1]).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    pad = w * 1.5 + 6
    x0, y0 = np.maximum((c.min(0) - pad).astype(int), 0)
    x1, y1 = np.minimum((c.max(0) + pad).astype(int), (W, H))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    best = np.full(xx.shape, 1e9, np.float32)
    U, V = np.zeros_like(best), np.zeros_like(best)
    for i in range(len(seg)):
        d = (c[i + 1] - c[i]) / max(seg[i], 1e-6)
        rx, ry = xx - c[i, 0], yy - c[i, 1]
        a = rx * d[0] + ry * d[1]
        lo, hi = (-pad if i == 0 else 0), (seg[i] + pad if i == len(seg) - 1 else seg[i])
        t = np.clip(a, lo, hi)
        v = rx * -d[1] + ry * d[0]
        dist = np.hypot(rx - t * d[0], ry - t * d[1])
        m = dist < best
        best[m] = dist[m]
        U[m] = (s[i] + t)[m]
        V[m] = v[m]
    k = np.clip(U / L, 0, 1)
    prof = np.interp(k, (0, .12, .5, .88, 1), (wide[0], (wide[0] + wide[1]) * .5, wide[1], (wide[1] + wide[2]) * .5, wide[2])) * w
    r = np.random.default_rng(seed + 100)
    ox, oy = r.integers(0, 1024, 2)
    look = lambda T, a, b: T[(b + oy).astype(int) % 1024, (a + ox).astype(int) % 1024]
    edge = (look(ROUGH, xx * 1.3, yy * 1.3) - .5) * w * .20 + (look(ROUGH, U * .5, V * 0 + np.sign(V) * 200) - .5) * w * .16
    # a slanted chisel start and a frayed end
    head = U + V * .45 + w * .30 + (look(HAIR, U * 0 + 40, V * 6) - .5) * w * .5
    tail = (L - U) + V * .25 + w * .35 + (look(HAIR, U * 0 + 300, V * 7) - .5) * w * (.5 + 2.4 * dry[2])
    cover = ss(-1.2, 1.2, prof + edge - np.abs(V - bow * w * np.sin(k * np.pi))) * ss(-1.2, 1.2, head) * ss(-1.2, 1.2, tail)
    dr = np.interp(k, (0, .45, 1), dry) + .22 * ss(.55, 1., np.abs(V) / np.maximum(prof, 1)) * (dry[1] + dry[2])
    hair = look(HAIR, U * .9, V * (620. / (w * 2))) * .8 + look(ROUGH, xx * 3, yy * 3) * .2
    lo, hi = np.percentile(HAIR, 3), np.percentile(HAIR, 97)
    hair = np.clip((hair - lo) / (hi - lo), 0, 1)
    cover = cover * ss(dr - .10, dr + .06, hair + .08 * (dr < .02))
    A[y0:y1, x0:x1] = np.maximum(A[y0:y1, x0:x1], cover)


# each letter in a box one high: strokes of (points, half width, dryness at the end)
L = {
    'D': (.86, [([(.16, .0), (.13, .5), (.15, 1.02)], 1, .2), ([(-.02, .05), (.42, .01), (.80, .27), (.76, .68), (.40, .97), (.02, 1.0)], .92, .45)]),
    'R': (.84, [([(.16, .0), (.13, .5), (.10, 1.04)], 1, .35), ([(-.02, .06), (.46, .0), (.74, .20), (.55, .46), (.18, .55)], .86, .2), ([(.34, .52), (.56, .76), (.92, 1.06)], .95, .6)]),
    'A': (.90, [([(.50, -.04), (.34, .46), (-.02, 1.04)], .86, .5), ([(.46, -.02), (.62, .48), (.90, 1.02)], 1.1, .25), ([(.16, .70), (.76, .63)], .62, .55)]),
    'G': (.86, [([(.80, .17), (.52, -.01), (.16, .24), (.08, .66), (.38, 1.0), (.76, .88)], 1, .2), ([(.80, .56), (.77, .78), (.78, 1.04)], .9, .3), ([(.48, .60), (.92, .55)], .68, .4)]),
    'O': (.90, [([(.50, .0), (.14, .20), (.08, .64), (.40, 1.0), (.78, .78), (.82, .30), (.52, .01), (.44, .02)], .98, .35)]),
    'N': (.90, [([(.13, .02), (.11, .5), (.07, 1.04)], .9, .4), ([(.08, .02), (.44, .48), (.82, .98)], 1.05, .15), ([(.82, -.06), (.81, .4), (.82, 1.0)], .84, .1)]),
    "'": (.24, [([(.15, -.04), (.13, .10), (.02, .28)], .8, .5)]),
    'S': (.70, [([(.66, .14), (.40, -.01), (.12, .18), (.30, .43), (.58, .62), (.56, .92), (.26, 1.02), (.0, .86)], .95, .55)]),
    'H': (.92, [([(.15, -.02), (.13, .5), (.08, 1.08)], 1, .45), ([(.82, -.06), (.80, .5), (.82, 1.04)], 1, .3), ([(.0, .55), (.45, .50), (.96, .46)], .72, .5)]),
    'E': (.74, [([(.15, .0), (.12, .5), (.13, 1.0)], 1, .1), ([(-.02, .06), (.70, -.01)], .74, .55), ([(.12, .50), (.60, .45)], .66, .5), ([(.0, .98), (.36, .98), (.78, .92)], .86, .7)]),
    'V': (.88, [([(.0, -.02), (.22, .5), (.44, 1.02)], 1.1, .1), ([(.90, -.08), (.66, .42), (.42, 1.0)], .80, .15)]),
}


def word(A, text, x, y, h, w, gap, seed, last=None, first=None):
    for i, ch in enumerate(text):
        adv, st = L[ch]
        r = np.random.default_rng(seed + i * 7)
        dy, sc = r.uniform(-.02, .02) * h, h * r.uniform(.98, 1.03)
        for j, (p, k, d) in enumerate(st):
            p = np.asarray(p, float).copy()
            if last and i == len(text) - 1 and j in last:
                p = np.asarray(last[j], float)
            if first and i == 0 and j in first:
                p = np.asarray(first[j], float)
            stroke(A, np.column_stack([x + p[:, 0] * sc * .92, y + dy + p[:, 1] * sc]), w * k, dry=(.0, .06 + .12 * d, d), seed=seed + i * 31 + j,
                   wide=(.92, .96, 1.02))
        x += adv * sc * .92 + gap
    return x


def width(text, h, gap):
    return sum(L[c][0] * h * .92 + gap for c in text) - gap


def title():
    W, H = 2048, 1152
    red, ink = np.zeros((H, W)), np.zeros((H, W))
    # the low sun behind the words: one turn of a wide dry brush, then filled with level strokes
    cx, cy, R = 1024, 500, 400
    a = np.linspace(-2.15, 4.75, 46)
    stroke(red, np.column_stack([cx + np.cos(a) * (R - 62), cy + np.sin(a) * (R - 62)]), 66, dry=(.02, .12, .40), wide=(1, 1, .9), seed=3)
    for i, yy in enumerate(np.arange(cy - R + 120, cy + R - 60, 74)):
        half = np.sqrt(max((R - 60) ** 2 - (yy - cy) ** 2, 0))
        s = 1 if i % 2 else -1
        stroke(red, [(cx - s * half, yy + 6), (cx, yy - 4), (cx + s * half, yy + 5)], 46, dry=(.02, .14 + .02 * i, .34 + .05 * i), seed=20 + i)
    g = 26
    w1 = width("DRAGON'S", 200, g)
    word(ink, "DRAGON'S", 1024 - w1 / 2 - 10, 300, 200, 19, g, 40)
    g = 34
    w2 = width('HEAVEN', 352, g)
    word(ink, 'HEAVEN', 1024 - w2 / 2 - 6, 580, 352, 43, g, 200,
         first={0: [(.17, -.10), (.13, .45), (-.10, 1.20)]}, last={2: [(.82, -.12), (.80, .5), (.74, 1.06), (1.02, 1.24)]})
    grain = fbm(H, W, 5, 2, seed=70)
    red *= .90 + .10 * grain
    ink *= .94 + .06 * grain
    # a thin line of bare paper round the ink keeps it clear of the sun
    k = np.fft.irfft2(np.fft.rfft2(ink) * np.exp(-(np.hypot(np.fft.fftfreq(H)[:, None], np.fft.rfftfreq(W)[None]) * 9) ** 2 * 2), (H, W))
    red *= 1 - ss(.10, .30, k)
    al = 1 - (1 - red) * (1 - ink)
    tone = fbm(H, W, 90, 3, seed=71)[..., None]
    rc = np.array(RED) / 255. * (.90 + .20 * tone)
    c = rc * (1 - ink[..., None]) + np.array(INK) / 255. * ink[..., None]
    png('T_DH_TitleName', np.dstack([c, al]))


def paper():
    """washes of cream; the left side bleeds away the way wet colour does"""
    W, H = 1280, 1080
    blot, fine, fib = fbm(H, W, 420, 4, seed=1), fbm(H, W, 90, 4, seed=2), fbm(H, W, 7, 3, ax=.6, seed=3)
    c = np.array(CREAM) / 255. * np.ones((H, W, 1))
    c = c * (1 - .06 * ss(.30, .85, blot)[..., None] * np.array([.7, .95, 1.35]))
    c = c * (1 - .035 * ss(.30, .80, fine)[..., None] * np.array([.8, 1., 1.3]))
    c = c * (1 + (fib - .5)[..., None] * .075)
    speck = fnoise(H, W, 3.2, seed=4)
    c = c * (1 - .16 * ss(.80, .88, speck)[..., None])
    x = np.linspace(0, 1, W)[None] * np.ones((H, 1))
    e = x + (fbm(H, W, 300, 5, seed=6) - .5) * .16 + (fbm(H, W, 60, 4, seed=7) - .5) * .05
    a = ss(.02, .30, e) * .55 + ss(.12, .36, e) * .45
    # where a wash dried its rim is a little darker
    rim = np.exp(-((e - .335) / .010) ** 2) * ss(.35, .6, fbm(H, W, 200, 3, seed=8))
    c = c * (1 - .07 * rim[..., None] * np.array([.8, 1., 1.3]))
    png('T_DH_TitlePaper', np.dstack([c, a]))


def swash():
    W, H = 1024, 160
    A = np.zeros((H, W))
    stroke(A, [(44, 84), (380, 76), (700, 82), (985, 74)], 52, dry=(.02, .10, .80), wide=(.86, 1, .92), seed=77)
    png('T_DH_TitleSwash', np.dstack([np.ones((H, W, 3)), A]))


def proof(to):
    """the three laid over a sky and sand of plain colour, at half size, to look at"""
    import bpy
    def load(n):
        i = bpy.data.images.load(os.path.join(OUT, n + '.png'))
        i.colorspace_settings.name = 'Non-Color'
        i.alpha_mode = 'CHANNEL_PACKED'
        return np.array(i.pixels[:]).reshape(i.size[1], i.size[0], 4)[::-1]
    S = np.ones((1080, 1920, 4))
    S[:700, :, :3], S[700:, :, :3] = (.45, .70, .80), (.85, .62, .36)
    def over(a, x, y):
        h, w = a.shape[:2]
        q = S[y:y + h, x:x + w, :3]
        q[:] = q * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
    over(load('T_DH_TitlePaper'), 640, 0)
    n = load('T_DH_TitleName')
    n = n.reshape(576, 2, 1024, 2, 4).mean((1, 3))
    over(n[:, 60:964], 990, 60)
    w = load('T_DH_TitleSwash').reshape(80, 2, 512, 2, 4).mean((1, 3))
    w[..., :3] = np.array(RED) / 255.
    over(w, 1200, 700)
    a = (np.clip(S, 0, 1) * 255).astype(np.uint8)
    raw = np.concatenate([np.zeros((1080, 1), np.uint8), a.reshape(1080, -1)], 1).tobytes()
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(to, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', 1920, 1080, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 4)) + ch(b'IEND', b''))


want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for f in (title, paper, swash):
    if not [w for w in want if not w.endswith('.png')] or f.__name__ in want:
        f()
for w in want:
    if w.endswith('.png'):
        proof(w)
