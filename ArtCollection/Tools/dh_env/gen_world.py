"""Dragon's Heaven open world: height field and surface masks (plain Python + numpy, no Blender scene needed).

Run with Blender's bundled Python:
  "C:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" gen_world.py preview
  ... gen_world.py full        (4065 x 4065 heightmap and layer masks, 2 m per sample)
  ... gen_world.py sample x,y x,y ...

World metres, Unreal axes: X east (toward the city), Y south, Z up. The landscape covers -4064..4064 on both axes.
The original DH_Desert arena keeps its place and its exact dunes around (0, 0).
"""
import math
import os
import struct
import sys
import time
import types
import zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Environment', 'World')


def _load_arena():
    """Reuse the arena's noise and dune functions from gen_terrain.py without starting Blender."""
    src = open(os.path.join(HERE, 'gen_terrain.py'), encoding='utf-8').read()
    src = src.replace('import bpy, math, os, json, time', 'import math, os, json, time')
    src = src[:src.rindex('\nrun()')]
    m = types.ModuleType('arena')
    exec(compile(src, 'gen_terrain.py', 'exec'), m.__dict__)
    return m


AR = _load_arena()
fbm, sstep, dune_profile, WIND, WPERP = AR.fbm, AR.sstep, AR.dune_profile, AR.WIND, AR.WPERP

HALF = 4064.0
STEP = 2.0
N = 4065
CITY = (1400.0, 30.0)
LAYERS = ('Slip', 'Crest', 'Windward', 'Rock', 'Gravel', 'Wadi', 'Path')

# roads: (x, y, z or None). Points with a z cut a graded ramp through the canyon walls.
ROAD_MAIN = [(-2700, -640, None), (-2300, -600, None), (-2080, -520, 'g'), (-1900, -430, 72), (-1720, -330, 22), (-1570, -230, -28),
             (-1450, -130, -62), (-1340, -40, -62), (-1200, 50, -36), (-1020, 120, 0), (-850, 150, 24), (-690, 130, 'g'),
             (-420, 60, None), (-150, 20, None), (250, 12, None), (560, 34, None), (880, 30, None)]
ROAD_SOUTH = [(-690, 130, None), (-640, 520, None), (-560, 1050, None), (-520, 1600, None), (-470, 2150, None), (-480, 2900, None)]
ROAD_EAST = [(1960, 60, None), (2350, 300, None), (2700, 820, None), (2950, 1250, None)]
TRIBS = [  # canyon branches: (points, half width at mouth)
    ([(-1480, -1150), (-1800, -1330), (-2150, -1290)], 70), ([(-1330, 760), (-1640, 900), (-1980, 1180), (-2200, 1200)], 85),
    ([(-1560, -700), (-1300, -860), (-1060, -820)], 55), ([(-1180, 1350), (-900, 1250), (-700, 1330)], 60)]
BUTTES = [(-1405, 420, 46, 0.86), (-1500, -560, 34, 0.72), (-1275, 1120, 58, 0.95), (-1130, 1900, 70, 1.0), (-1360, 2350, 40, 0.8)]


def ridge(x, y, seed, octaves=5):
    """Ridged noise 0..1 with sharp crests."""
    out, amp, f, tot, prev = 0.0, 1.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        n = 1.0 - np.abs(AR.perlin(x * f, y * f, seed + 17 * o)) * 2.0
        n = np.clip(n, 0, 1) ** 2
        out = out + amp * n * prev
        tot += amp
        prev = np.clip(n * 1.4, 0, 1)
        amp *= 0.5
        f *= 2.03
    return out / tot


TX = np.array([0.0, 0.16, 0.23, 0.40, 0.47, 0.64, 0.71, 0.86, 0.92, 1.0])
TY = np.array([0.0, 0.10, 0.31, 0.37, 0.58, 0.64, 0.84, 0.885, 0.985, 1.0])


def terrace(t):
    """Cliff and ledge profile for canyon walls and mesa sides (0..1 to 0..1)."""
    return np.interp(np.clip(t, 0, 1), TX, TY)


def benches(z, step, k):
    """Pull a smooth height toward flat benches with short risers, the way layered rock weathers."""
    q = z / step
    f = q - np.floor(q)
    return (1 - k) * z + k * step * (np.floor(q) + sstep(0.55, 0.95, f))


def seg_dist(X, Y, pts, zs=None):
    """Distance to a polyline; also the fraction along it (0..1) and an interpolated value."""
    best = np.full(X.shape, 1e9)
    frac = np.zeros(X.shape)
    val = np.zeros(X.shape)
    P = np.array([(p[0], p[1]) for p in pts], float)
    L = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        d = b - a
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1)
        dist = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1])
        m = dist < best
        best = np.where(m, dist, best)
        frac = np.where(m, (L[i] + t * (L[i + 1] - L[i])) / L[-1], frac)
        if zs is not None:
            val = np.where(m, zs[i] + t * (zs[i + 1] - zs[i]), val)
    return best, frac, val


def rift_x(Y):
    return -1420.0 + 235.0 * np.sin(Y / 1080.0) + 95.0 * np.sin(Y / 395.0 + 0.35) * sstep(150.0, 700.0, np.abs(Y + 130.0)) + 150.0 * fbm(Y / 520.0, Y * 0 + 3.3, 151, 2) * sstep(200.0, 900.0, np.abs(Y + 130.0))


def uplands(X, Y):
    """Large-scale elevation before the canyon is cut: plateau, plains, valley, mesas and mountain ranges."""
    wx = X + 150.0 * fbm(X / 900.0, Y / 900.0, 101, 3)
    wy = Y + 150.0 * fbm(X / 900.0, Y / 900.0, 102, 3)
    west = 1 - sstep(-1650.0, -1200.0, X)
    south = sstep(1500.0, 3000.0, wy)
    plateau = 42.0 + 66.0 * sstep(-3700.0, -1850.0, wx)
    plateau = plateau * (1 - 0.95 * south)
    east = 40.0 * (1 - sstep(-1080.0, -560.0, wx)) * (1 - 0.9 * south)
    z = east + (plateau - east) * west
    z = z + 9.0 * fbm(X / 1300.0, Y / 1300.0, 103, 3) + 2.2 * fbm(X / 300.0, Y / 300.0, 104, 3)
    # rocky plain rising toward the far east
    z = z + 46.0 * sstep(2300.0, 4600.0, wx)
    ribs = sstep(2250.0, 2900.0, wx) * (1 - sstep(1500.0, 2100.0, wy)) * sstep(-1100.0, -600.0, wy)
    z = z + ribs * benches(34.0 * np.clip(ridge(wx / 620.0, wy / 900.0, 171, 4) - 0.34, 0, 1) * 2.0, 6.0, 0.6)
    # dry valley sweeping from the canyon mouth to the south-east
    yv = 2650.0 + 270.0 * np.sin(X / 880.0)
    dv = np.abs(Y - yv) + 230.0 * fbm(X / 520.0, Y / 520.0, 105, 4)
    vx = sstep(-1700.0, -1000.0, X)
    valley = (1 - sstep(430.0, 800.0, dv)) * vx
    z = z + (46.0 + 26.0 * fbm(X / 700.0, Y / 700.0, 107, 2)) * np.exp(-((dv - 960.0) / 230.0) ** 2) * vx
    zv = -44.0 - 0.0035 * (X + 1400.0) + 2.5 * fbm(X / 380.0, Y / 380.0, 106, 2)
    tv = np.clip((dv - 430.0) / 370.0, 0, 1)
    z = np.where(dv < 800.0, z + (zv - z) * vx * (1 - terrace(tv) * 0.55 - 0.45 * sstep(0, 1, tv)), z)
    # mesa country, north-east
    mm = sstep(1350.0, 1850.0, wx) * sstep(720.0, 1050.0, -wy) * (1 - sstep(4300.0, 5200.0, wx))
    n = fbm(wx / 640.0 + 2.2, wy / 640.0, 131, 4) + 0.05 * fbm(X / 70.0, Y / 70.0, 132, 2)
    mesa = 74.0 * terrace((n - 0.02) / 0.15) + 58.0 * terrace((n - 0.34) / 0.13)
    z = z + mm * mesa
    # mountain ranges: north (inside the map), the others stand beyond its edge
    rg = ridge(wx / 1750.0, wy / 1450.0, 141, 5)
    rf = ridge(wx / 3100.0 + 4.0, wy / 3100.0, 142, 5)
    mn = sstep(2150.0, 4300.0, -wy)
    north = mn * (30.0 + 560.0 * np.clip(rg - 0.10, 0, 1)) + sstep(4600.0, 7600.0, -wy) * 520.0 * rf
    r = np.hypot(X, Y)
    ring = sstep(4900.0, 8200.0, r + 300 * fbm(X / 2000.0, Y / 2000.0, 144, 2))
    side = 0.55 + 0.45 * np.clip(X / 6000.0, -1, 1)
    others = ring * (1 - mn) * (60.0 + (190.0 + 330.0 * side) * np.clip(rf * 0.8 + rg * 0.5 - 0.15, 0, 1))
    mt = north + others
    mt = benches(mt, 34.0, 0.42 * sstep(20.0, 90.0, mt))
    z = z + mt
    return dict(z=z, west=west, valley=valley, dv=dv, vx=vx, mesa=mm, n=n, mt=mt, mn=mn, ribs=ribs, wx=wx, wy=wy, yv=yv)


_RAMP = {}


def ramp_heights():
    """Fill in the 'g' (ground) entries of the main road from the uplands."""
    if not _RAMP:
        pts = [p for p in ROAD_MAIN if p[2] is not None]
        zs = [float(uplands(np.array([float(p[0])]), np.array([float(p[1])]))['z'][0]) if p[2] == 'g' else float(p[2]) for p in pts]
        _RAMP['pts'], _RAMP['zs'] = pts, zs
    return _RAMP['pts'], _RAMP['zs']


def world(X, Y):
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    u = uplands(X, Y)
    z = u['z']
    # ------------------------------------------------------------ the Rift
    xc = rift_x(Y)
    half = 165.0 + 45.0 * np.sin(Y / 610.0 + 1.0) + 230.0 * sstep(1500.0, 2900.0, Y)
    half = half * sstep(-3050.0, -2350.0, Y) - 170.0 * (1 - sstep(-3150.0, -2600.0, Y))
    S = np.abs(X - xc) - half
    S = S + 620.0 * sstep(2750.0, 3700.0, Y)                # the rift opens out and dies in the southern flats
    for pts, w in TRIBS:
        d, f, _ = seg_dist(X, Y, pts)
        S = np.minimum(S, d - w * (1 - 1.25 * f) + 26.0 * f)
    rough = 85.0 * fbm(X / 240.0, Y / 240.0, 152, 4) + 12.0 * fbm(X / 42.0, Y / 42.0, 153, 2)
    S = S + rough * (1 - 0.6 * sstep(250.0, 500.0, S))
    W = 118.0
    t = np.clip(S / W, 0, 1)
    for bx, by, br, bh in BUTTES:
        sb = br + 14.0 * fbm(X / 40.0, Y / 40.0, 154, 2) - np.hypot((X - bx) * 1.15, Y - by)
        t = np.maximum(t, bh * np.clip((sb + 40.0) / 62.0, 0, 1))
    floor = -64.0 + 2.0 * fbm(X / 120.0, Y / 120.0, 155, 3) + 5.0 * sstep(-90.0, 0.0, S) - 0.0
    inrift = S < W
    cut = np.where(z > floor, floor + (z - floor) * terrace(t), z)
    z = np.where(inrift, cut, z)
    canyon = 1 - sstep(0.0, 1.0, t)
    rim = np.exp(-np.maximum(S - W, 0) / 90.0) * (S > W * 0.9) * sstep(20.0, 70.0, z - floor)
    # ------------------------------------------------------------ roads and the graded ramps
    rp, rz = ramp_heights()
    dr, fr, vr = seg_dist(X, Y, rp, rz)
    wob = 6.0 * fbm(X / 60.0, Y / 60.0, 156, 2)
    side_wall = vr + 150.0 * terrace(np.clip((dr + wob - 26.0) / 105.0, 0, 1))      # cut: a side canyon follows the ramp
    bank = vr - np.maximum(dr - 17.0, 0) * 0.62                                       # fill: an embankment where the floor drops away
    core = (fr > 0.0005) & (fr < 0.9995) & (dr + wob < 131.0)
    z1 = np.minimum(z, side_wall)
    z1 = np.maximum(z1, bank)
    z1 = np.where(dr < 17.0, vr, z1)
    z1 = np.where((dr >= 17.0) & (dr < 30.0), z1 + (vr - z1) * (1 - sstep(17.0, 30.0, dr)), z1)
    z = np.where(core | (dr < 17.0), z1, z)
    ramp = (1 - sstep(16.0, 40.0, dr))
    bx2, by2 = X + 95.0 * fbm(X / 420.0, Y / 420.0, 158, 2), Y + 95.0 * fbm(X / 420.0, Y / 420.0, 159, 2)
    dm = np.minimum(seg_dist(X, Y, ROAD_MAIN)[0], np.minimum(seg_dist(bx2, by2, ROAD_SOUTH)[0], seg_dist(bx2, by2, ROAD_EAST)[0]))
    dm = dm + 3.0 * fbm(X / 45.0, Y / 45.0, 157, 2)
    road = 1 - sstep(8.0, 34.0, dm)
    path = 1 - sstep(5.0, 9.5, dm)
    zrock = z.copy()                       # solid ground, before sand is laid on it (slopes here mean rock)
    # ------------------------------------------------------------ sand: where it lies and how high it piles
    a = X * WIND[0] + Y * WIND[1]
    b = X * WPERP[0] + Y * WPERP[1]
    bend = 300.0 * fbm(X / 1900.0, Y / 1900.0, 166, 2)
    a, b = a + bend, b + 0.6 * bend
    blown = sstep(-0.35, 0.35, fbm(X / 1100.0, Y / 1100.0, 161, 3))
    fields = sstep(-0.30, 0.25, fbm(X / 780.0, Y / 780.0, 167, 3))
    sea = (1 - sstep(-2150.0, -1750.0, X + 160 * fbm(X / 500.0, Y / 500.0, 162, 2))) * (1 - sstep(-2500.0, -1900.0, -u['wy']) * 0 - sstep(2100.0, 2700.0, -u['wy']))
    sea = np.clip(sea, 0, 1)
    keep = (1 - canyon) * (1 - road) * (1 - sstep(60.0, 130.0, u['mt'])) * (1 - np.clip(rim * 1.4, 0, 1))
    open_e = (1 - u['west']) * (1 - u['valley']) * (1 - u['mesa']) * (1 - u['ribs'])
    # giant dunes: the western sea, and one isolated field south of the city
    south_field = np.exp(-((X - 1500.0) / 900.0) ** 2 - ((Y - 1350.0) / 420.0) ** 2)
    lam0 = 470.0
    ph0 = (a + 210.0 * fbm(b / 820.0, a / 1100.0, 7, 3) + 34.0 * fbm(b / 170.0, a / 320.0, 8, 2)) / lam0 + 0.62
    c0 = np.floor(ph0)
    h0, s0, k0 = dune_profile(ph0 - c0, 0.78)
    A0 = sstep(-0.35, 0.40, fbm(X / 650.0 + c0 * 1.7, Y / 650.0, 9, 3)) * (0.65 + 0.35 * np.sin(c0 * 7.31 + 1.0) ** 2)
    A0 = A0 * np.clip(sea * sstep(-0.5, 0.25, fbm(X / 1700.0, Y / 1700.0, 163, 2) + 0.15) + 0.9 * south_field * open_e, 0, 1) * keep
    H0 = 44.0
    # transverse dunes
    ph1 = (a + 62.0 * fbm(b / 280.0, a / 420.0, 11, 3) + 13.0 * fbm(b / 75.0, a / 140.0, 12, 2)) / 118.0 + 0.27
    c1 = np.floor(ph1)
    h1, s1, k1 = dune_profile(ph1 - c1)
    A1 = (0.45 + 0.55 * sstep(-0.5, 0.5, fbm(X / 420.0, Y / 420.0, 21, 3))) * (0.62 + 0.38 * np.sin(c1 * 12.9898 + 4.1) ** 2)
    A1 = A1 * (0.50 + 0.50 * sstep(-0.35, 0.25, fbm(b / 190.0 + c1 * 3.7, c1 * 9.1, 23, 2)))
    A1 = A1 * np.clip(0.95 * sea * (0.12 + 0.88 * fields) + 0.75 * open_e * blown * fields + 0.22 * u['valley'] * blown + 0.30 * u['mesa'] * blown, 0, 1) * keep * (1 - 0.45 * s0 * A0)
    H1 = 13.0
    # small dunes and barchans that march across everything flat
    ph2 = (a + 7.0 * fbm(b / 60.0, a / 90.0, 31, 3)) / 33.0
    c2 = np.floor(ph2)
    h2, s2, k2 = dune_profile(ph2 - c2, 0.70)
    A2 = sstep(-0.25, 0.45, fbm(X / 150.0, Y / 150.0, 33, 3)) * (0.35 + 0.65 * sstep(-0.3, 0.3, fbm(b / 55.0 + c2 * 2.3, c2 * 5.7, 34, 2)))
    A2 = A2 * (1 - 0.85 * s1 * sstep(0.1, 0.4, A1)) * np.clip(keep + 0.25 * canyon * (1 - road), 0, 1) * (1 - 0.6 * u['ribs'])
    H2 = 1.9
    sand = H0 * A0 * h0 + H1 * A1 * h1 + H2 * A2 * h2 + 0.5 * fbm(X / 26.0, Y / 26.0, 72, 2) * (1 - road)
    z = z + sand
    slip = np.clip(s1 * sstep(0.12, 0.45, A1) + 0.6 * s2 * sstep(0.2, 0.6, A2) + s0 * sstep(0.1, 0.4, A0), 0, 1)
    crest = np.clip(k1 * sstep(0.12, 0.4, A1) + 0.5 * k2 * sstep(0.25, 0.6, A2) + k0 * sstep(0.1, 0.4, A0), 0, 1)
    windward = np.clip((1 - slip) * np.maximum(sstep(0.15, 0.6, A1), sstep(0.1, 0.5, A0)), 0, 1)
    # ------------------------------------------------------------ washes: one down the canyon, one along the dry valley
    dw1 = np.abs(X - xc - 70.0 * np.sin(Y / 140.0)) + 5.0 * fbm(X / 22.0, Y / 22.0, 73, 2)
    dw2 = np.abs(Y - u['yv'] - 170.0 * np.sin(X / 310.0) - 60.0 * np.sin(X / 121.0)) + 7.0 * fbm(X / 26.0, Y / 26.0, 74, 2)
    w1 = (1 - sstep(11.0, 24.0, dw1)) * (1 - sstep(0.0, 0.10, t)) * (1 - sstep(2300.0, 2700.0, Y))
    w2 = (1 - sstep(26.0, 52.0, dw2)) * u['valley']
    wadi = np.clip(w1 + w2, 0, 1) * (1 - road)
    z = z - 1.6 * w1 - 2.6 * w2
    # ------------------------------------------------------------ the city stands on a low swept table
    rc = np.hypot(X - CITY[0], Y - CITY[1])
    cp = 1 - sstep(500.0, 720.0, rc + 70.0 * fbm(X / 160.0, Y / 160.0, 168, 2))
    z = z + (5.0 + 0.6 * fbm(X / 90.0, Y / 90.0, 165, 2) - z) * cp
    zrock = zrock + (5.0 - zrock) * cp
    for arr in (slip, crest, windward, wadi):
        arr *= 1 - cp
    # ------------------------------------------------------------ the original arena, unchanged in its middle
    ea = np.hypot((X - 290.0) / 640.0, (Y - 0.0) / 400.0)
    wa = (1 - sstep(0.62, 1.0, ea)) * (1 - cp)
    if np.any(wa > 0):
        d = AR.height(X, Y)
        z = z + (d['z'] - z) * wa
        zrock = zrock + (0.0 - zrock) * wa
        slip = slip + (d['slip'] - slip) * wa
        crest = crest + (d['crest'] - crest) * wa
        windward = windward + (d['windward'] - windward) * wa
    gravel = np.clip(u['ribs'] * sstep(-0.1, 0.35, fbm(X / 130.0, Y / 130.0, 91, 3)) + 0.9 * sstep(15.0, 70.0, u['mt']) * sstep(-0.2, 0.3, fbm(X / 150.0, Y / 150.0, 92, 3))
                     + 0.8 * canyon * sstep(0.05, 0.4, fbm(X / 70.0, Y / 70.0, 93, 3) + 0.25) * (1 - sstep(0.2, 0.5, t))
                     + 0.7 * np.clip(rim, 0, 1) * sstep(-0.2, 0.3, fbm(X / 60.0, Y / 60.0, 94, 2))
                     + 0.55 * u['mesa'] * sstep(0.0, 0.4, fbm(X / 140.0, Y / 140.0, 95, 3)), 0, 1)
    gravel = gravel * (1 - sstep(0.1, 0.5, A1 + A0)) * (1 - wa) * (1 - cp)
    path = path * (1 - 0.5 * wa)
    return dict(z=z, zrock=zrock, slip=slip, crest=crest, windward=windward, gravel=gravel, wadi=wadi, path=path, canyon=canyon, sea=sea)


def rock_mask(zrock, step):
    """Bare rock shows where the solid ground is steep."""
    gy, gx = np.gradient(zrock, step)
    return sstep(0.42, 0.80, np.hypot(gx, gy))


def grid(half, step):
    n = int(round(2 * half / step)) + 1
    ax = -half + np.arange(n) * step
    return ax, n


def _rows(args):
    i0, i1, half, step = args
    ax, n = grid(half, step)
    X, Y = np.meshgrid(ax, ax[i0:i1])
    d = world(X, Y)
    return i0, i1, {k: v.astype(np.float32) for k, v in d.items()}


def compute(half, step, workers=6):
    import multiprocessing as mp
    ax, n = grid(half, step)
    rows = 96 if n > 1500 else 48
    jobs = [(i, min(i + rows, n), half, step) for i in range(0, n, rows)]
    out = {}
    with mp.Pool(workers) as pool:
        for i0, i1, d in pool.imap_unordered(_rows, jobs):
            for k, v in d.items():
                if k not in out:
                    out[k] = np.zeros((n, n), np.float32)
                out[k][i0:i1] = v
    out['rock'] = rock_mask(out['zrock'], step).astype(np.float32) * (1 - np.clip(out['slip'], 0, 1) * 0)
    return ax, out


def write_png(path, a):
    """8-bit grey or RGB, or 16-bit grey PNG."""
    a = np.asarray(a)
    h, w = a.shape[:2]
    depth = 16 if a.dtype == np.uint16 else 8
    ct = 2 if a.ndim == 3 and a.shape[2] == 3 else (6 if a.ndim == 3 else 0)
    raw = (a.astype('>u2') if depth == 16 else a.astype(np.uint8)).reshape(h, -1)
    raw = raw.view(np.uint8).reshape(h, -1)
    raw = np.concatenate([np.zeros((h, 1), np.uint8), raw], 1).tobytes()

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, depth, ct, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 4)) + ch(b'IEND', b''))


def preview_image(ax, d, step):
    z = d['z']
    gy, gx = np.gradient(z, step)
    n = np.stack([-gx, -gy, np.ones_like(z)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    s = np.array([-0.35, -0.85, 0.55])
    s /= np.linalg.norm(s)
    L = np.clip(n @ s, 0, 1)[..., None]
    c = np.ones(z.shape + (3,)) * np.array([232, 204, 120.0])
    for k, col, amt in (('slip', (205, 160, 75), 0.8), ('gravel', (201, 156, 92), 0.7), ('wadi', (240, 229, 192), 0.9), ('rock', (176, 105, 58), 0.9), ('path', (120, 80, 50), 0.9)):
        m = np.clip(d[k], 0, 1)[..., None] * amt
        c = c * (1 - m) + np.array(col, float) * m
    c = c * (0.35 + 0.9 * L)
    return np.clip(c, 0, 255).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    t0 = time.time()
    if mode == 'sample':
        for a in sys.argv[2:]:
            x, y = [float(v) for v in a.split(',')]
            d = world(np.array([x]), np.array([y]))
            print(a, {k: round(float(v[0]), 2) for k, v in d.items()})
        return
    if mode == 'preview':
        half, step = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (HALF, 8.0)
        ax, d = compute(half, step)
        name = 'preview_%d' % half
        write_png(os.path.join(OUT, name + '.png'), preview_image(ax, d, step))
        z = d['z']
        print('z', z.min(), z.max(), 'sec', time.time() - t0)
        return
    if mode == 'full':
        ax, d = compute(HALF, STEP)
        z = d['z']
        np.save(os.path.join(OUT, 'world_z.npy'), z)
        h = np.clip(np.round(z / 512.0 * 32768.0 + 32768.0), 0, 65535).astype('<u2')      # +-512 m range
        h.tofile(os.path.join(OUT, 'DH_World_Height.r16'))
        for k in LAYERS:
            (np.clip(d[k.lower()], 0, 1) * 255 + 0.5).astype(np.uint8).tofile(os.path.join(OUT, 'DH_World_%s.r8' % k))
        write_png(os.path.join(OUT, 'preview_full.png'), preview_image(ax, d, STEP)[::4, ::4])
        # one packed low-resolution mask map for the distant stand-ins: R rock, G slip, B wash or gravel, A unused
        s = slice(0, 4064, 4)
        m = np.stack([d['rock'][s, s], d['slip'][s, s], np.clip(d['wadi'][s, s], 0, 1)], -1)
        write_png(os.path.join(OUT, 'T_DH_WorldMask.png'), (np.clip(m, 0, 1) * 255).astype(np.uint8))
        print('z', z.min(), z.max(), 'sec', time.time() - t0)


if __name__ == '__main__':
    main()
