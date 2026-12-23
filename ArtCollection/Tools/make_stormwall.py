"""make_stormwall.py -- paints T_DH_StormWall: the face of a sandstorm, 2400 m long (it repeats) and 600 m high, seen from the front.

Thousands of round billows are piled up, small ones growing on large ones, and only their shape is kept, so that the game can light them from
wherever the sun stands:  R, G the way the surface turns (sideways, up)   B how open it lies (0 in the clefts between billows, where the ink goes)
A where there is dust at all: the ragged upper edge.          run.ps1 make_stormwall.py"""
import bpy, os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'Environment', 'Textures', 'T_DH_StormWall.png')
W, H, LONG, HIGH = 4096, 1024, 2400., 600.
S = W / LONG                                    # pixels a metre
rng = np.random.default_rng(23)
depth = np.full((H, W), -1e9, np.float32)
nx = np.zeros((H, W), np.float32)
nz = np.zeros((H, W), np.float32)


def ball(x, y, z, r, squash=1.):
    """x along the wall, y toward the eye, z up (metres)"""
    x0, x1 = int(math.floor((x - r) * S)), int(math.ceil((x + r) * S))
    z0, z1 = max(int((z - r * squash) * S), 0), min(int((z + r * squash) * S) + 1, H)
    if z1 <= z0:
        return
    X = (np.arange(x0, x1 + 1) / S - x) / r
    Z = (np.arange(z0, z1) / S - z) / (r * squash)
    q = 1 - X[None, :] ** 2 - Z[:, None] ** 2
    k = q > 0
    d = np.where(k, y + r * np.sqrt(np.maximum(q, 0)), -1e9).astype(np.float32)
    col = np.arange(x0, x1 + 1) % W
    g = np.ix_(np.arange(z0, z1), col)
    old = depth[g]
    m = d > old
    depth[g] = np.where(m, d, old)
    nx[g] = np.where(m, np.broadcast_to(X[None, :], d.shape), nx[g])
    nz[g] = np.where(m, np.broadcast_to(Z[:, None], d.shape), nz[g])


def wave(x, seed, n=7):
    """smooth and periodic along the wall, -1 to 1"""
    r = np.random.default_rng(seed)
    v = 0
    for k in range(1, n):
        v = v + math.sin(2 * math.pi * k * x / LONG + r.uniform(0, 6.283)) / k ** .8
    return v / 2.2


top = lambda x: 395 + 95 * wave(x, 5) + 38 * wave(x, 9, 19)
lean = lambda z: 90 * math.exp(-((z - 85) / 85.) ** 2) - z * .52                # it bulges low down, like a breaking wave, and leans back above
# the large ones, then smaller ones on their upper and outer sides
for r0, r1, n, out in ((74, 128, 150, 0.), (36, 66, 300, .72), (17, 32, 520, .86), (8, 15, 520, .94)):
    for i in range(n):
        x = rng.uniform(0, LONG)
        t = top(x)
        z = t * rng.uniform(0, 1) ** .95 if r0 < 50 else rng.uniform(-10, max(t - r0 * .7, 20))
        r = rng.uniform(r0, r1) * (1.12 - .45 * max(z, 0) / t)
        if out:
            px, pz = int(x * S) % W, int(np.clip(z * S, 0, H - 1))
            d = depth[pz, px]
            if d < -1e8:
                continue
            y = d - r * (1 - out) * 1.6 - r * rng.uniform(.25, .6)
            z += nz[pz, px] * r * .5
            x += nx[pz, px] * r * .4
        else:
            y = lean(z) + rng.uniform(-26, 26) + 30 * wave(x + z * .6, 31)
        ball(x, y, z, r, rng.uniform(.78, .98))
a = depth > -1e8


def blur(q, r):
    """a box three times over, round the edge along the wall"""
    for _ in range(3):
        c = np.cumsum(np.concatenate([q[:, -r - 1:], q, q[:, :r]], 1, dtype=np.float64), 1)
        q = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
        p = np.concatenate([np.repeat(q[:1], r + 1, 0), q, np.repeat(q[-1:], r, 0)], 0)
        c = np.cumsum(p, 0)
        q = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    return q


D = np.where(a, depth, np.nan)
low = np.nanpercentile(D, 1)
D = np.where(a, depth, low - 60).astype(np.float32)
open_ = np.zeros_like(D)
for r, k, w in ((5, 7., .34), (16, 20., .36), (48, 52., .30)):                    # lies it in front of what is around it, or behind
    open_ += w * np.clip((D - blur(D, r)) / k * .5 + .62, 0, 1).astype(np.float32)
# a cleft: just beside something that stands far in front of it
near = D.copy()
for dx in range(-3, 4):
    for dz in range(-3, 4):
        if dx * dx + dz * dz <= 10:
            near = np.maximum(near, np.roll(np.roll(D, dx, 1), dz, 0))
cleft = np.clip((near - D - 9) / 16, 0, 1)
open_ = open_ * (1 - .85 * cleft)
soft = np.clip(blur(a.astype(np.float32), 1), 0, 1)
# the small ones take part in the turning of the large mass they sit on
for q in (nx, nz):
    q *= a
    w1, w2 = [blur(q, r) / np.maximum(blur(a.astype(np.float32), r), .05) for r in (13, 46)]
    q[:] = np.clip(.42 * q + .62 * w1 + .55 * w2, -.98, .98)
img = np.stack([nx * .5 + .5, nz * .5 + .5, open_, soft], -1).astype(np.float32)
im = bpy.data.images.new('w', W, H, alpha=True, float_buffer=False)
im.colorspace_settings.name = 'Non-Color'
im.alpha_mode = 'CHANNEL_PACKED'
im.pixels.foreach_set(img.ravel())
im.filepath_raw = OUT
im.file_format = 'PNG'
im.save()
# what it looks like with the sun up on the left
L = np.array([-.55, .62, .55])
ny = np.sqrt(np.maximum(1 - nx ** 2 - nz ** 2, 0))
l = nx * L[0] + nz * L[1] + ny * L[2]
c = np.where((l > .62)[..., None], (.93, .76, .50), np.where((l > .22)[..., None], (.80, .57, .35), (.52, .36, .33)))
c = c * (0.35 + .65 * np.clip((open_ - .15) * 2.6, 0, 1))[..., None] * soft[..., None] + (1 - soft[..., None]) * np.array((.45, .66, .82))
pv = bpy.data.images.new('p', W // 2, H // 2)
pv.pixels.foreach_set(np.concatenate([c[::2, ::2], np.ones((H // 2, W // 2, 1))], -1).astype(np.float32).ravel())
pv.filepath_raw = sys.argv[-1] if sys.argv[-1].endswith(".png") else OUT[:-4] + "_look.png"
pv.file_format = 'PNG'
pv.save()
print('wall', OUT, 'covered %.2f' % a.mean(), 'look', pv.filepath_raw)
