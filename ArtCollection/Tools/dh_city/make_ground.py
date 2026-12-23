"""make_ground.py -- paved streets, squares and the raised quarter as tiles on the landscape's own 2 m grid, and the retaining wall
   reads city_ground.npz, writes SM_DH_CG_<i>_<j>.fbx and SM_DH_C_terrace_wall.fbx; ground.json lists the tiles"""
import os, sys, json, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, bpy
from citykit import *
import ast
_t = ast.parse(open(os.path.join(W, 'plan.py')).read())
_k = [n for n in _t.body if isinstance(n, ast.FunctionDef) and n.name in ('inside', 'terrace_sd', 'foot_r')] + []
CX, CY, RW = 1400., 30., 520.
hg = 10.2
SEG = (360 - 2 * hg) / 6
CORNER = [(RW * math.cos(math.radians(180 + hg + SEG * k)), RW * math.sin(math.radians(180 + hg + SEG * k))) for k in range(7)]
WALLS = [(np.array(CORNER[k]), np.array(CORNER[k + 1])) for k in range(6)]
exec(compile(ast.Module(_k, []), 'plan', 'exec'))
G = np.load(os.path.join(os.path.dirname(EXP), 'city_ground.npz'))
SD, MAIN, TER, GR = G['SD'], G['MAIN'], G['TER'], G['GROUND']
N, O = 1120, -560.
# the road runs on through the gate and out to the desert, where the sand takes it back
_x, _y = np.meshgrid(np.arange(N) + O + .5, np.arange(N) + O + .5)
_half = np.interp(_x, [-560, -545, -532, -502, -494], [7., 10., 17., 17., 9.])
_road = np.maximum(np.abs(_y) - _half, np.maximum(-551 - _x, _x + 492))
_paved = lambda s: np.clip(.5 - s / 3., 0, 1)
_raw = np.where(_x < -488, np.minimum(G['WALKZ'], GR + .35 - .48 * _paved(SD)), 0)          # the bare landscape there
_new = np.minimum(SD, _road)
_at = (_road < 8) & (_x < -488)
GR = np.where(_at, _raw - .35 + .48 * _paved(_new), GR)
SD = np.where(_at, _new, SD)
MAIN = np.where(_at, np.minimum(MAIN, _road + 1.), MAIN)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def smp(R, x, y):
    u, v = np.clip(x - O - .5, 0, N - 1.001), np.clip(y - O - .5, 0, N - 1.001)
    i, j = u.astype(int), v.astype(int)
    fu, fv = u - i, v - j
    return (R[j, i] * (1 - fu) + R[j, i + 1] * fu) * (1 - fv) + (R[j + 1, i] * (1 - fu) + R[j + 1, i + 1] * fu) * fv


ax = np.arange(-680, 545, 2.)                                            # one tile more on the side of the gate; it is called w
X, Y = np.meshgrid(ax, ax)
sd, mn, tr, z = [smp(R, X, Y) for R in (SD, MAIN, TER, GR)]
raised = tr > .02
use = ((sd < 3.4) | raised) & (X > -559)
z = np.where(sd > 3.3, np.where(raised, z, z), z)
cell = use[:-1, :-1] & use[1:, :-1] & use[:-1, 1:] & use[1:, 1:]
T = 136
tiles = []
n = len(ax)
for tj in range(0, n - 1, T // 2):
    for ti in range(0, n - 1, T // 2):
        jj, ii = np.nonzero(cell[tj:tj + T // 2, ti:ti + T // 2])
        if not len(jj):
            continue
        jj, ii = jj + tj, ii + ti
        q = np.stack([jj * n + ii, jj * n + ii + 1, (jj + 1) * n + ii + 1, (jj + 1) * n + ii], 1)
        ids, inv = np.unique(q, return_inverse=True)
        inv = inv.reshape(-1, 4)
        x, y, zz = X.ravel()[ids], Y.ravel()[ids], z.ravel()[ids]
        ox, oy = ax[ti] + T / 2, ax[tj] + T / 2
        me = bpy.data.meshes.new('g')
        # blender is right handed: y is mirrored on the way out, like the houses, so the winding turns too
        me.from_pydata(np.stack([x - ox, -(y - oy), zz], 1).tolist(), [], inv[:, ::-1].tolist())
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
        c = np.ones((len(ids), 4), np.float32)
        c[:, 0] = np.clip(.5 - sd.ravel()[ids] / 8., 0, 1)                   # how far inside the paving
        c[:, 1] = np.clip(.5 - mn.ravel()[ids] / 8., 0, 1)                   # the same for main streets and squares
        c[:, 2] = np.clip(tr.ravel()[ids] / 4.5, 0, 1)
        ca.data.foreach_set('color_srgb', c.ravel())
        uv = me.uv_layers.new(name='UVMap')
        lx = inv[:, ::-1].ravel()
        uv.data.foreach_set('uv', np.stack([x[lx] / 8., y[lx] / 8.], 1).ravel().astype(np.float32))
        me.validate()
        for p in me.polygons:
            p.use_smooth = True
        m = bpy.data.materials.get('M_DH_CityGround') or bpy.data.materials.new('M_DH_CityGround')
        me.materials.append(m)
        nm = 'SM_DH_CG_%s_%d' % (ti // (T // 2) - 1 if ti else 'w', tj // (T // 2) - 1)
        ob = bpy.data.objects.new(nm, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        up = np.mean([p.normal.z for p in me.polygons])
        bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, nm + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', bake_space_transform=True, add_leaf_bones=False, bake_anim=False, use_tspace=False, colors_type='SRGB')
        tiles.append(dict(n=nm, x=ox, y=oy, faces=len(jj)))
        bpy.data.objects.remove(ob)
print('tiles', len(tiles), 'triangles', 2 * sum(t['faces'] for t in tiles), 'normals', round(float(up), 2))

# ---- the wall that holds the raised quarter: everywhere along its edge except where a street climbs
k = Kit(5)
P = []
st = 1.5
for r in np.arange(206, 440, st):
    P.append((r * math.cos(math.radians(-74)), r * math.sin(math.radians(-74)), 'a'))
for a in np.arange(-74, -9, math.degrees(st / 206)):
    P.append((206 * math.cos(math.radians(a)), 206 * math.sin(math.radians(a)), 'b'))
for r in np.arange(206, 460, st):
    P.append((r * math.cos(math.radians(-9)), r * math.sin(math.radians(-9)), 'c'))
for (a, b) in WALLS:
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    nn = np.array([-t[1], t[0]])
    nn = nn if nn @ -a > 0 else -nn
    for s in np.arange(0, L, st):
        q = a + t * s + nn * 50
        P.append((q[0], q[1], 'w%d' % id(a)))
runs, cur = [], []
for x, y, tag in P:
    ok = abs(float(terrace_sd(np.array(x), np.array(y)))) < .9 and float(smp(SD, np.array(x), np.array(y))) > 4.2
    if ok and (not cur or (cur[-1][2] == tag and math.hypot(x - cur[-1][0], y - cur[-1][1]) < 3.2)):
        cur.append((x, y, tag))
    else:
        if len(cur) > 3:
            runs.append(cur)
        cur = [(x, y, tag)] if ok else []
if len(cur) > 3:
    runs.append(cur)
tot = 0
walls = []
for run in runs:
    Q = np.array([(x, y) for x, y, _ in run])
    for i in range(0, len(Q) - 1, 4):
        a, b = Q[i], Q[min(i + 4, len(Q) - 1)]
        m, d = (a + b) / 2, b - a
        L = np.linalg.norm(d)
        if L < .5:
            continue
        tot += L
        e = d / L
        nn = np.array([-e[1], e[0]])
        hi = max(float(smp(GR, *(np.array(v) for v in (m + nn * s * 2.6)))) for s in (-1, 1))
        lo = min(float(smp(GR, *(np.array(v) for v in (m + nn * s * 2.6)))) for s in (-1, 1))
        lo = min(lo, hi - 4.5)
        R = rot(math.degrees(math.atan2(d[1], d[0])))
        k.box((m[0], m[1], (hi + lo) / 2 - .5), (L + .9, 1.5, hi - lo + 1.0), 'wall3', R=R, solid=True)
        k.box((m[0], m[1], hi + .5), (L + .5, .55, 1.0), 'wall2', R=R, solid=True)
        k.box((m[0], m[1], hi + 1.04), (L + .7, .8, .16), 'trim', R=R)
        s = 1 if float(smp(GR, *(np.array(v) for v in (m + nn * 2.6)))) < float(smp(GR, *(np.array(v) for v in (m - nn * 2.6)))) else -1
        q = a + nn * s * .8                                                  # a rib on the low side
        k.box((q[0], q[1], (hi + lo) / 2 - .4), (.9, .9, hi - lo + .6), 'wall2', R=R)
ob, info = k.build('SM_DH_C_terrace_wall', True)
print('wall', len(runs), 'runs', round(tot), 'm', info['tris'], info['col'])
json.dump(tiles, open(os.path.join(os.path.dirname(EXP), 'ground.json'), 'w'))
