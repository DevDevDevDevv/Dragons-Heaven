"""Second texture set for the Dragon's Heaven desert revision (numpy only).
T_DH_Ground: R = stipple fleck dashes, G = pebbles, B = sparse long cracks, A = broad brush wash.
T_DH_Brush:  R = brush strokes (fine), G = dry-brush streaks, B = blotchy wash, A = paper tooth.
Usage: python gen_textures2.py <out_dir>
"""
import sys, os, zlib, struct
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
rng = np.random.default_rng(88)


def save_png(name, arr):
    a = (np.clip(arr, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    h, w, c = a.shape
    ctype = {1: 0, 3: 2, 4: 6}[c]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, w * c)], axis=1).tobytes()
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(os.path.join(OUT, name), 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0))
                                               + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))
    print('wrote', name, a.shape)


def norm01(a):
    a = a - a.min()
    return a / (a.max() + 1e-9)


def fnoise(h, w, scale, aniso=(1.0, 1.0), seed=0):
    r = np.random.default_rng(seed)
    n = r.standard_normal((h, w))
    fy = np.fft.fftfreq(h)[:, None] * aniso[1]
    fx = np.fft.fftfreq(w)[None, :] * aniso[0]
    filt = np.exp(-((fx * fx + fy * fy) * scale * scale) * 2.0)
    return norm01(np.real(np.fft.ifft2(np.fft.fft2(n) * filt)))


def fbm(h, w, scale, octaves=4, aniso=(1.0, 1.0), seed=0):
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * fnoise(h, w, scale / (2 ** o), aniso, seed + o * 17)
        tot += amp
        amp *= 0.5
    return norm01(out / tot)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def splat(img, segs):
    """Draw anti-aliased capsules (x0, y0, x1, y1, width, value) with wrap-around, keeping the maximum."""
    h, w = img.shape
    for (x0, y0, x1, y1, wd, val) in segs:
        m = wd + 2
        xs = np.arange(int(np.floor(min(x0, x1) - m)), int(np.ceil(max(x0, x1) + m)) + 1)
        ys = np.arange(int(np.floor(min(y0, y1) - m)), int(np.ceil(max(y0, y1) + m)) + 1)
        XX, YY = np.meshgrid(xs, ys)
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        d = np.hypot(XX - (x0 + t * dx), YY - (y0 + t * dy))
        a = np.clip(1.0 - (d - wd * 0.5), 0, 1) * val
        np.maximum.at(img, (YY % h, XX % w), a)
    return img


N = 1024
# ---- R: stipple flecks, the little clusters of pen dashes the OVA backgrounds scatter over sand
dens = fbm(N, N, 150, 3, seed=5)
segs = []
for _ in range(430):
    cx, cy = rng.random(2) * N
    if dens[int(cy) % N, int(cx) % N] < 0.34 and rng.random() < 0.7:
        continue
    ang0 = rng.normal(0.0, 0.45)
    for k in range(int(rng.integers(2, 9))):
        px, py = cx + rng.normal(0, 17), cy + rng.normal(0, 9)
        L = rng.uniform(5, 17)
        a = ang0 + rng.normal(0, 0.25)
        segs.append((px, py, px + np.cos(a) * L, py + np.sin(a) * L, rng.uniform(1.6, 2.9), rng.uniform(0.6, 1.0)))
for _ in range(900):                                   # lone specks
    px, py = rng.random(2) * N
    L = rng.uniform(1, 5)
    a = rng.normal(0, 0.6)
    segs.append((px, py, px + np.cos(a) * L, py + np.sin(a) * L, rng.uniform(1.4, 2.6), rng.uniform(0.4, 0.9)))
R = splat(np.zeros((N, N)), segs)

# ---- G: pebbles, irregular little stones (value = shade of each stone)
dens2 = fbm(N, N, 110, 3, seed=9)
segs = []
for _ in range(2300):
    px, py = rng.random(2) * N
    if dens2[int(py), int(px)] < rng.uniform(0.25, 0.6):
        continue
    rad = 2.2 + 8.0 * rng.random() ** 2.6
    a = rng.random() * 6.283
    L = rad * rng.uniform(0.2, 1.0)
    segs.append((px, py, px + np.cos(a) * L, py + np.sin(a) * L, rad * 2, rng.uniform(0.45, 1.0)))
G = splat(np.zeros((N, N)), segs)

# ---- B: sparse long cracks that wander and fork (no tessellated polygons)
segs = []


def walk(x, y, ang, steps, wd, depth=0):
    for i in range(steps):
        ang += rng.normal(0, 0.33)
        nx, ny = x + np.cos(ang) * 11, y + np.sin(ang) * 11
        segs.append((x, y, nx, ny, wd * rng.uniform(0.75, 1.2), 1.0))
        x, y = nx, ny
        if depth < 2 and rng.random() < 0.045:
            walk(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.3), int(steps * 0.35), wd * 0.75, depth + 1)


for _ in range(11):
    walk(rng.random() * N, rng.random() * N, rng.random() * 6.283, int(rng.integers(35, 95)), 2.3)
B = splat(np.zeros((N, N)), segs)

# ---- A: broad brush wash, a few soft flat steps like gouache laid in with a wide brush
wash = fbm(N, N, 240, 4, aniso=(0.55, 1.6), seed=21) * 0.7 + fbm(N, N, 70, 3, aniso=(0.4, 2.2), seed=22) * 0.3
wash = norm01(wash)
lv = 5
q = wash * lv
A = (np.floor(q) + sstep(0.35, 0.65, q - np.floor(q))) / lv
A = norm01(A)
save_png('T_DH_Ground.png', np.stack([R, G, B, A], -1))

# ---- brush texture for the paint pass
strokes = fbm(N, N, 30, 3, aniso=(0.16, 3.0), seed=31)
strokes = norm01(strokes + 0.35 * fbm(N, N, 9, 2, aniso=(0.2, 2.0), seed=32))
dry = fnoise(N, N, 2.2, aniso=(0.05, 3.0), seed=33)
dry = sstep(0.55, 0.8, dry) * sstep(0.4, 0.7, fbm(N, N, 90, 2, seed=34))
blot = fbm(N, N, 190, 4, seed=35)
bl = blot * 4
blot = norm01((np.floor(bl) + sstep(0.25, 0.75, bl - np.floor(bl))) / 4)
tooth = norm01(fnoise(N, N, 1.3, seed=36) * 0.6 + fnoise(N, N, 3.5, seed=37) * 0.4)
save_png('T_DH_Brush.png', np.stack([strokes, dry, blot, tooth], -1))
