"""Painterly textures for the Dragon's Heaven desert environment (numpy only).
Usage: python gen_textures.py <out_dir>
"""
import sys, os, zlib, struct
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1988)


def save_png(name, arr):
    """arr: HxWxC float 0..1 (C = 1, 3 or 4)."""
    a = np.clip(arr, 0, 1)
    a = (a * 255.0 + 0.5).astype(np.uint8)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    ctype = {1: 0, 3: 2, 4: 6}[c]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, w * c)], axis=1).tobytes()

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    with open(os.path.join(OUT, name), 'wb') as f:
        f.write(png)
    print('wrote', name, a.shape)


def norm01(a):
    a = a - a.min()
    return a / (a.max() + 1e-9)


def fnoise(h, w, scale, aniso=(1.0, 1.0), power=1.0, seed=None):
    """Tileable filtered noise. scale = feature size in pixels; aniso stretches (x, y)."""
    r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30))
    n = r.standard_normal((h, w))
    fy = np.fft.fftfreq(h)[:, None] * aniso[1]
    fx = np.fft.fftfreq(w)[None, :] * aniso[0]
    f = np.sqrt(fx * fx + fy * fy)
    filt = np.exp(-(f * scale) ** 2 * 2.0)
    out = np.real(np.fft.ifft2(np.fft.fft2(n) * filt))
    out = norm01(out)
    return out ** power


def fbm(h, w, scale, octaves=4, aniso=(1.0, 1.0), seed=0):
    out = np.zeros((h, w))
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        out += amp * fnoise(h, w, scale / (2 ** o), aniso, seed=seed + o * 17)
        tot += amp
        amp *= 0.5
    return norm01(out / tot)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def posterize(a, levels, soft=0.15):
    """Flat steps with slightly soft edges: the gouache look."""
    x = a * levels
    f = np.floor(x)
    t = sstep(0.5 - soft, 0.5 + soft, x - f)
    return (f + t) / levels


S = 1024
yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)

# ---------------------------------------------------------------- paint noise
blot = posterize(fbm(S, S, 180, 3, seed=1), 5, 0.25)
stroke = fbm(S, S, 60, 3, aniso=(0.25, 1.0), seed=2)
stroke = 0.5 * stroke + 0.5 * np.roll(fbm(S, S, 50, 3, aniso=(1.0, 0.3), seed=3), 97, 0)
grain = fnoise(S, S, 2.2, seed=4)
dots = fnoise(S, S, 3.5, seed=5)
dots = sstep(0.78, 0.86, dots) * sstep(0.45, 0.6, fbm(S, S, 140, 2, seed=6))
save_png('T_DH_PaintNoise.png', np.dstack([blot, norm01(stroke), grain, dots]))

# ---------------------------------------------------------------- hatching


def hatch(kx, ky, width, gap_scale, seed, wob=0.35):
    wobble = fbm(S, S, 90, 3, seed=seed) - 0.5
    ph = (xx * kx + yy * ky) / S + wobble * wob
    d = np.abs((ph % 1.0) - 0.5)                       # 0.5 at the line centre
    pressure = 0.6 + 0.8 * fbm(S, S, 40, 2, aniso=(ky / max(kx, 1e-3) if kx else 1, 1), seed=seed + 5)
    line = 1.0 - sstep(0.5 - width * pressure, 0.5 - width * pressure * 0.35, 0.5 - d + 0.0) if False else sstep(0.5 - width * pressure, 0.5 - width * pressure * 0.4, d)
    gaps = sstep(0.38, 0.52, fbm(S, S, gap_scale, 3, seed=seed + 9))
    return line * gaps


h1 = hatch(36, 36, 0.11, 130, 11)
h2 = hatch(-30, 42, 0.10, 100, 12)
# short contour ticks: dashed lines
tick = hatch(4, 44, 0.10, 60, 13, wob=0.8) * sstep(0.5, 0.62, fnoise(S, S, 14, aniso=(0.2, 1.0), seed=14))
ink = fnoise(S, S, 5, seed=15)
save_png('T_DH_Hatch.png', np.dstack([h1, h2, tick, ink]))

# ---------------------------------------------------------------- wind streaks (stretched along U)
W2, H2 = 1024, 512
st1 = fbm(H2, W2, 70, 4, aniso=(0.07, 1.0), seed=21)
st1 = sstep(0.52, 0.80, st1)
st2 = fbm(H2, W2, 30, 4, aniso=(0.10, 1.0), seed=22)
st2 = sstep(0.50, 0.85, st2)
puff = fbm(H2, W2, 120, 5, aniso=(0.5, 1.0), seed=23)
gust = fbm(H2, W2, 300, 2, aniso=(0.4, 1.0), seed=24)
save_png('T_DH_WindStreak.png', np.dstack([st1, st2, puff, gust]))

# ---------------------------------------------------------------- sand ripples: contour lines + normal
warp = (fbm(S, S, 160, 3, seed=31) - 0.5) * 2.2 + (fbm(S, S, 40, 2, seed=32) - 0.5) * 0.5
phr = yy * 26.0 / S + warp
rip_h = 0.5 + 0.5 * np.sin(phr * 2 * np.pi)
rip_h = rip_h ** 0.7
dline = np.abs((phr % 1.0) - 0.5)
rip_line = sstep(0.445, 0.49, dline) * sstep(0.40, 0.58, fbm(S, S, 110, 3, seed=33))
gy, gx = np.gradient(np.concatenate([rip_h[-2:], rip_h, rip_h[:2]], 0), axis=(0, 1))
gy = gy[2:-2]
gx = np.gradient(np.concatenate([rip_h[:, -2:], rip_h, rip_h[:, :2]], 1), axis=1)[:, 2:-2]
nx = np.clip(0.5 - gx * 6.0, 0, 1)
ny = np.clip(0.5 - gy * 6.0, 0, 1)
save_png('T_DH_Ripple.png', np.dstack([rip_line, nx, ny, rip_h]))

# ---------------------------------------------------------------- hardpan cracks (tileable voronoi)
npts = 170
pts = rng.random((npts, 2)) * S
d1 = np.full((S, S), 1e9)
d2 = np.full((S, S), 1e9)
idc = np.zeros((S, S), np.int32)
for i, (px, py) in enumerate(pts):
    dx = np.abs(xx - px)
    dx = np.minimum(dx, S - dx)
    dy = np.abs(yy - py)
    dy = np.minimum(dy, S - dy)
    d = np.sqrt(dx * dx + dy * dy)
    closer = d < d1
    d2 = np.where(closer, d1, np.minimum(d2, d))
    idc = np.where(closer, i, idc)
    d1 = np.where(closer, d, d1)
edge = d2 - d1
crack = 1.0 - sstep(0.8, 3.2, edge + (fnoise(S, S, 8, seed=41) - 0.5) * 2.0)
crack *= sstep(0.3, 0.5, fbm(S, S, 200, 2, seed=42)) * 0.6 + 0.4
cellshade = (rng.random(npts))[idc]
lip = sstep(3.0, 14.0, edge)          # plate interior (for a curled-edge highlight)
save_png('T_DH_Crack.png', np.dstack([crack, cellshade, lip, fnoise(S, S, 6, seed=43)]))

# ---------------------------------------------------------------- industrial grunge
streak = fbm(S, S, 50, 4, aniso=(1.0, 0.06), seed=51)          # vertical rust runs
streak = sstep(0.55, 0.85, streak)
chips = fbm(S, S, 24, 4, seed=52)
chips = sstep(0.62, 0.70, chips)
panel = np.zeros((S, S))
for k in range(8):
    panel = np.maximum(panel, (np.abs(xx - k * 128) < 1.6).astype(float))
for k in range(4):
    off = 256 * k
    panel = np.maximum(panel, (np.abs(yy - off) < 1.6).astype(float))
rivet = np.zeros((S, S))
for ky in range(4):
    for kx in range(32):
        cx, cy = kx * 32 + 16, ky * 256 + 14
        rivet = np.maximum(rivet, sstep(4.5, 2.5, np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)))
blotch = posterize(fbm(S, S, 110, 3, seed=53), 4, 0.2)
save_png('T_DH_Grunge.png', np.dstack([streak, chips, np.maximum(panel, rivet * 0.8), blotch]))

# ---------------------------------------------------------------- rock strata
band = np.zeros((S, S))
y0 = 0
r2 = np.random.default_rng(7)
while y0 < S:
    th = int(r2.integers(10, 70))
    band[y0:y0 + th, :] = r2.random()
    y0 += th
wv = (fbm(S, S, 200, 2, seed=61) - 0.5) * 60
ys = (yy + wv) % S
band_w = band[ys.astype(int) % S, xx.astype(int)]
lines = np.abs(np.gradient(band_w, axis=0)) > 0.01
lines = lines.astype(float)
lines = np.maximum(lines, np.roll(lines, 1, 0))
vcr = sstep(0.60, 0.66, fbm(S, S, 30, 3, aniso=(1.0, 0.12), seed=62)) * sstep(0.4, 0.6, fbm(S, S, 120, 2, seed=63))
save_png('T_DH_Strata.png', np.dstack([band_w, lines, vcr, fbm(S, S, 80, 3, seed=64)]))

# ---------------------------------------------------------------- particle sprites
P = 512
py_, px_ = np.mgrid[0:P, 0:P].astype(np.float64)
u = (px_ / P - 0.5) * 2
v = (py_ / P - 0.5) * 2
rr = np.sqrt(u * u + v * v)
ang = np.arctan2(v, u)
r3 = np.random.default_rng(3)
lobes = np.zeros_like(rr)
for k in range(2, 9):
    lobes += r3.random() * np.cos(ang * k + r3.random() * 6.28) / k
edge_r = 0.66 + 0.11 * lobes
body = sstep(0.02, -0.10, rr - edge_r)
inner = posterize(norm01(fnoise(P, P, 60, seed=71) * 0.6 + (1 - rr)), 4, 0.3)
alpha = body * (0.55 + 0.45 * inner)
shade = posterize(norm01((-v) * 0.6 + fnoise(P, P, 70, seed=72) * 0.6), 3, 0.25)   # lighter on top
save_png('T_DH_Puff.png', np.dstack([shade, shade, shade, alpha]))

sx = sstep(1.0, 0.2, np.abs(u)) * sstep(0.0, 0.25, 1 - np.abs(u))
core = np.exp(-(v * (5.0 + 6.0 * (u * 0.5 + 0.5))) ** 2)
wisp = fbm(P, P, 40, 3, aniso=(0.12, 1.0), seed=73)
streak_a = norm01(core * sx * (0.35 + wisp))
save_png('T_DH_StreakSprite.png', np.dstack([np.ones_like(u), np.ones_like(u), np.ones_like(u), streak_a]))

# ---------------------------------------------------------------- footprint (height in R, alpha mask in A)
sole = sstep(1.0, 0.82, np.maximum(np.abs(u) / 0.55, np.abs(v) / 0.80) ** 1.0 * 0.0 + np.sqrt((u / 0.58) ** 2 + (v / 0.82) ** 2))
toes = np.zeros_like(u)
for (tx, ty, tr) in [(-0.34, -0.78, 0.17), (0.0, -0.86, 0.19), (0.34, -0.78, 0.17), (0.0, 0.80, 0.20)]:
    toes = np.maximum(toes, sstep(tr, tr * 0.6, np.sqrt((u - tx) ** 2 + (v - ty) ** 2)))
press = np.maximum(sole, toes)
tread = 0.5 + 0.5 * np.sin(v * 22.0)
depth = press * (0.75 + 0.25 * sstep(0.3, 0.7, tread))
rim = sstep(0.0, 0.5, press) * (1 - press)
rim_out = np.clip(sstep(1.25, 0.95, np.sqrt((u / 0.60) ** 2 + (v / 0.86) ** 2)) - press, 0, 1)
hmap = 0.5 - 0.5 * depth + 0.35 * rim_out
gyf, gxf = np.gradient(hmap)
fnx = np.clip(0.5 - gxf * 28.0, 0, 1)
fny = np.clip(0.5 - gyf * 28.0, 0, 1)
fa = np.clip(press + rim_out * 0.9, 0, 1) * sstep(1.0, 0.9, np.maximum(np.abs(u), np.abs(v)))
save_png('T_DH_Footprint.png', np.dstack([fnx, fny, depth, fa]))

# ---------------------------------------------------------------- painted cumulus panorama
CW, CH = 4096, 1024
SSF = 1
cx_, cy_ = np.meshgrid(np.arange(CW, dtype=np.float32), np.arange(CH, dtype=np.float32))
cov = np.zeros((CH, CW), np.float32)        # coverage
hgt = np.zeros((CH, CW), np.float32)        # normalised height inside its cloud (0 base .. 1 top)
rc = np.random.default_rng(88)


def add_cloud(cx, base, width, height, n):
    global cov, hgt
    x0 = int(cx - width) - 4
    x1 = int(cx + width) + 4
    y0 = max(int(base - height * 1.5) - 4, 0)
    y1 = min(int(base) + 6, CH)
    xs = np.arange(x0, x1)
    sub_x, sub_y = np.meshgrid(xs.astype(np.float32), np.arange(y0, y1, dtype=np.float32))
    m = np.zeros(sub_x.shape, np.float32)
    for i in range(n):
        t = rc.random() * 2 - 1
        env = (1 - t * t) ** 0.8
        bx = cx + t * width * 0.85
        rad = (0.16 + 0.26 * rc.random()) * height * (0.45 + 0.75 * env) + 3
        by = base - rad * 0.55 - rc.random() * env * height * 0.75
        d = np.sqrt((sub_x - bx) ** 2 + ((sub_y - by) * 1.08) ** 2)
        m = np.maximum(m, np.clip((rad - d) / 1.5, 0, 1))
    flat = np.clip((base - sub_y) / 1.5, 0, 1)                      # flat bottom
    sag = np.clip((base - 2 - 5 * np.sin((sub_x - cx) / width * 3.0) - sub_y) / 1.5, 0, 1)
    m = m * np.minimum(flat, sag)
    hn = np.clip((base - sub_y) / (height * 1.15), 0, 1)
    xi = xs % CW
    cur = cov[y0:y1][:, xi]
    newer = m > cur
    hh = hgt[y0:y1][:, xi]
    hh = np.where(newer, hn, hh)
    cur = np.maximum(cur, m)
    cov[y0:y1, xi] = cur
    hgt[y0:y1, xi] = hh


# rows: far small clouds near the horizon (bottom of texture), big ones higher
for row, (base, hs, ws, cnt) in enumerate([(1000, 34, 90, 26), (965, 60, 150, 15), (905, 105, 240, 9), (800, 170, 360, 5)]):
    xs_ = np.sort(rc.random(cnt) * CW)
    for cx in xs_:
        if rc.random() < 0.18:
            continue
        s = 0.6 + 0.8 * rc.random()
        add_cloud(cx, base - rc.random() * 18, ws * s, hs * s, int(16 + 26 * s))
# thin streaky strata near the horizon
strat = fbm(CH, CW, 120, 3, aniso=(0.05, 1.0), seed=91).astype(np.float32)
strat = sstep(0.66, 0.72, strat) * sstep(930, 990, cy_) * sstep(1024, 1004, cy_)
light = np.array([0.990, 0.975, 0.930], np.float32)
mid = np.array([0.800, 0.870, 0.905], np.float32)
dark = np.array([0.585, 0.715, 0.830], np.float32)
ink = np.array([0.235, 0.400, 0.585], np.float32)
bumps = fbm(CH, CW, 46, 3, seed=92).astype(np.float32)
sh = hgt + (bumps - 0.5) * 0.55
t_mid = sstep(0.50, 0.44, sh)
t_dark = sstep(0.22, 0.17, sh)
col = light[None, None, :] * (1 - t_mid[..., None]) + mid[None, None, :] * t_mid[..., None]
col = col * (1 - t_dark[..., None]) + dark[None, None, :] * t_dark[..., None]
# ink outline from the coverage gradient + inner puff lines
gyc, gxc = np.gradient(cov)
out_line = np.clip(np.sqrt(gxc ** 2 + gyc ** 2) * 2.2, 0, 1) * sstep(0.02, 0.5, cov)
gys, gxs = np.gradient(t_mid)
in_line = np.clip(np.sqrt(gxs ** 2 + gys ** 2) * 3.0, 0, 1) * cov * 0.55
line = np.clip(out_line * 0.9 + in_line, 0, 1)[..., None]
col = col * (1 - line) + ink[None, None, :] * line
alpha = np.clip(cov + strat * 0.55, 0, 1)
col = np.where((cov < 0.05)[..., None], mid[None, None, :] * 0.6 + light[None, None, :] * 0.4, col)
save_png('T_DH_Clouds.png', np.dstack([col, alpha]))
print('done')
