"""Tollkeeper: finishing pass and checks for every clip, plus film strips.

finish()  overlapping parts -> armour that yields to the limbs -> final pose
verify()  leg reach, cylinder strokes, ground contact, foot slip, clipping beyond the rest pose
strip()   workbench film strip over a ground grid
"""
import sys, os, math
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
import numpy as np
from mkanim import *
import tk_pose as tp, tk_motion as mo, tk_yield as ty
from tk_pose import put, HEAD, delta
from tk_common import v3, STROKE
from tk_lower import HIP, KNE, ANK

LEG = float(np.linalg.norm(KNE - HIP) + np.linalg.norm(ANK - KNE))
P_MAX = dict(L=32., R=27.)
GRID = (0, 4, 8, 12, 16, 20, 24, 28, 32)
FEET = {S: [f'foot_{S}', f'heel_{S}', f'toe_1_{S}', f'toe_2_{S}', f'toe_3_{S}'] for S in 'LR'}


def at(D, i):
    return D[0][i], D[1][i]


def every(n, step):
    f = list(range(0, n, step))
    if f[-1] != n - 1:
        f.append(n - 1)
    return f


def fill(x, fr, n):
    return np.interp(np.arange(n), fr, np.asarray(x)[fr])


def armour(c, Y, p, step=2, talk=True):
    """opens shoulder shields and hip shells just enough, ahead of the limb"""
    n = c.n + 1
    fr = every(n, step)
    rep = {}
    for S in 'LR':
        s = 1 if S == 'L' else -1
        sh = Y.sub(f'pauldron_{S}')
        obs = [(b, Y.sub(b)) for b in (f'forearm_{S}', f'hand_{S}', f'upperarm_{S}', 'ram_L' if S == 'L' else 'autogun_R')]
        h = HEAD[f'pauldron_{S}']
        pitch = c[f'paul{S}_p']

        def pose_of(i, a):
            R = (ry(-s * np.array([a])) @ rx(pitch[i:i + 1]))
            D = delta((p.D['chest'][0][i:i + 1], p.D['chest'][1][i:i + 1]), h, R)
            return D[0][0], D[1][0]
        grid = [g for g in GRID if g <= P_MAX[S]]
        x, left = Y.need(sh, pose_of, obs, p.D, n, grid, frames=fr)
        env = ty.smooth_max(fill(x, fr, n), loop=c.loop)
        c[f'paul{S}'] = np.minimum(c[f'paul{S}'] + env + c[f'dynP{S}'], P_MAX[S] + 2)
        rep[f'paul{S}'] = (x[fr].max(), int(left[fr].max()), int(np.argmax(left)))
        # hip shells
        sh = Y.sub(f'skirt_{S}', (f'skirt{S}',))
        obs = [(b, Y.sub(b)) for b in (f'shin_{S}', f'thigh_{S}', f'kneecap_{S}')]
        h = HEAD[f'skirt_{S}']
        fol = p.hipx[S] * tp.FOLLOW

        def pose_of(i, a):
            D = delta((p.D['pelvis'][0][i:i + 1], p.D['pelvis'][1][i:i + 1]), h, rx(fol[i:i + 1]) @ ry(-s * np.array([a])))
            return D[0][0], D[1][0]
        x, left = Y.need(sh, pose_of, obs, p.D, n, (0, 3, 6, 9, 12, 16, 20, 25, 30), frames=fr)
        c.meta[f'need_sk{S}'] = [round(float(v)) for v in x[fr]]
        env = ty.smooth_max(fill(x, fr, n), loop=c.loop)
        c[f'sk{S}'] = c[f'sk{S}'] + env + c[f'dynS{S}']
        rep[f'sk{S}'] = (x[fr].max(), int(left[fr].max()), int(np.argmax(left)))
    if talk:
        print('   armour opens: ' + ', '.join(f'{k} {a:.0f}deg' + (f' (still touching {l} at f{i})' if l else '') for k, (a, l, i) in rep.items()))
    return c


def lantern(c, Y, step=2, talk=True):
    """leans the mast back just enough for the lantern to clear cowl and shield"""
    n = c.n + 1
    fr = every(n, step)
    base = c['m_x'].copy()
    grid = (0, 3, 6, 10, 15, 21, 28)
    T = {}

    def at_(a):
        a = float(a)
        if a not in T:
            c['m_x'] = base - a
            T[a] = tp.Pose(c).D['lantern']
        return T[a]
    at_(0.)
    c['m_x'] = base
    p = tp.Pose(c)
    x, left = Y.need(Y.sub('lantern'), lambda i, a: (at_(a)[0][i], at_(a)[1][i]), [(b, Y.sub(b)) for b in ('chest', 'pauldron_L')], p.D, n, grid, frames=fr)
    c['m_x'] = base - ty.smooth_max(fill(x, fr, n), loop=c.loop)
    if talk and x[fr].max() > 0:
        print(f'   mast leans back {x[fr].max():.0f}deg for the lantern' + (f' (still touching {left[fr].max()} at f{int(np.argmax(left))})' if left[fr].max() else ''))


def low(p, Y, bones):
    """lowest point of some bones in every frame"""
    z = np.full(p.c.n + 1, 99.)
    for b in bones:
        V = Y.G.V[b]
        z = np.minimum(z, np.einsum('nj,kj->nk', p.D[b][0][:, 2], V).min(1) + p.D[b][1][:, 2])
    return z


def ground_feet(c, Y):
    """sets every foot exactly on the ground while it carries, and at the wanted clearance while it flies"""
    if not c.meta.get('grounded'):
        return
    for k in range(2):
        p = tp.Pose(c)
        for S in 'LR':
            d = c[f'{S}f_cl'] - low(p, Y, FEET[S])
            if f'{S}f_free' in c.c:
                d = d * (1 - c[f'{S}f_free'])
            c[f'{S}f_z'] = c[f'{S}f_z'] + d


def ankles(c, hi=20., lo=-26.):
    """the greave can lean 20 degrees over the foot; past that the machine rolls onto the ball, or lets a flying foot follow"""
    hi, lo = c.meta.get('ankle', (hi, lo))
    for k in range(3):
        p = tp.Pose(c)
        for S in 'LR':
            M = np.einsum('nji,njk->nik', p.D[f'foot_{S}'][0], p.D[f'shin_{S}'][0])
            rel = np.degrees(np.arctan2(M[:, 2, 1], M[:, 2, 2]))
            e = np.maximum(rel - hi, 0) + np.minimum(rel - lo, 0)
            e = ty.soft(e, c.loop)
            air = c[f'{S}f_cl'] > 1e-4
            c[f'{S}f_pitch'] = c[f'{S}f_pitch'] + np.where(air, e, np.minimum(e, 0) * 0)
            c[f'{S}f_hl'] = np.maximum(c[f'{S}f_hl'] + np.where(air, 0, np.maximum(e, 0)), 0)
    return {S: rel for S in 'LR'}


KNEES = {S: (f'kneecap_{S}', f'shin_{S}') for S in 'LR'}
TAILS = ('tail_1', 'tail_2', 'tail_3', 'tail_4', 'spade')


def guard(c, Y):
    """nothing may sink into the ground: knees push pelvis and trailing foot up, knuckles push the wrist up, the tail is lifted"""
    for it in range(5):
        p = tp.Pose(c)
        up = np.zeros(c.n + 1)
        for S in 'LR':
            d = np.maximum(-.03 - low(p, Y, KNEES[S]), 0)
            up = np.maximum(up, d)
            trail = np.clip((c[f'{S}f_pitch'] - 55) / 25, 0, 1)
            c[f'{S}f_z'] = c[f'{S}f_z'] + d * trail
        up = np.maximum(up, np.maximum(-.03 - low(p, Y, mo.SEAT), 0))
        c['pz'] = c['pz'] + up
        c['tas'] = c['tas'] - np.degrees(np.minimum(np.maximum(.01 - low(p, Y, ('tasset',)), 0) / 1.4, .25))
        for S in 'LR':
            if f'{S}h_w' in c.c:
                h = low(p, Y, [f'{b}_{S}' for b in mo.FISTS])
                c[f'{S}h_z'] = c[f'{S}h_z'] + np.maximum(-.02 - h, 0) * (c[f'{S}h_w'] > 0)
    for it in range(6):                      # free hands bend away from the ground at the elbow
        p = tp.Pose(c)
        worst = 0.
        for S in 'LR':
            h = np.maximum(.02 - low(p, Y, [f'{b}_{S}' for b in mo.FISTS]), 0) * (1 - c[f'{S}h_w'])
            worst = max(worst, h.max())
            if h.max() > .01:
                c[f'{S}a_el'] = np.minimum(c[f'{S}a_el'] + ty.smooth_max(np.degrees(np.minimum(h, .5) / 1.5), loop=c.loop), 98)
        if worst < .02:
            break
    w = 1 - c.meta.get('planted', np.zeros(c.n + 1))
    for it in range(8):
        p = tp.Pose(c)
        z = low(p, Y, TAILS)
        arm = np.maximum(p.D['spade'][0] @ tp.HEAD['spade'] + p.D['spade'][1] - (p.D['pelvis'][0] @ tp.HEAD['tail_1'] + p.D['pelvis'][1]), 0)
        reach = np.maximum(np.linalg.norm(arm[:, :2], axis=1), 1.2)
        d = np.degrees(np.maximum(-z, 0) / reach)
        if (d * w).max() < .05:
            break
        c['t_pitch'] = c['t_pitch'] + np.minimum(d, 9) * 1.15 * w


def finish(c, Y, overlap=1., step=2):
    for k in range(4 if c.meta.get('grounded') else 1):
        if c.meta.get('grounded'):
            ankles(c)
        ground_feet(c, Y)
    if c.meta.get('guard'):
        guard(c, Y)
    if overlap:
        mo.overlap(c, overlap)
    else:
        for S in 'LR':
            c[f'dynP{S}'] = 0
            c[f'dynS{S}'] = 0
    if c.meta.get('after'):
        c.meta['after'](c)
    if c.meta.get('guard'):
        guard(c, Y)
    if overlap:
        lantern(c, Y, step)
    p = tp.Pose(c)
    armour(c, Y, p, step)
    p = tp.Pose(c)
    p.stroke = p.rams()
    return p


def world(p, Y, b, i):
    R, t = at(p.D[b], i)
    return Y.G.V[b] @ R.T + t


_base = {}


_par = {b: q[3] for b, q in tp.REST.items()}


def near(a, b):
    """neighbours on one hinge: their bearings always touch, so only armour counts there"""
    if _par.get(a) == b or _par.get(b) == a:
        return True
    k = {a.rsplit('_', 1)[0], b.rsplit('_', 1)[0]}
    return k in ({'toe_1', 'toe_2'}, {'toe_2', 'toe_3'}, {'kneecap', 'shin'}, {'skirt', 'thigh'}) or (a.startswith('hyd') or b.startswith('hyd')) and (tp.HEAD[a] is not None)


def shellmask(Y, b):
    if not hasattr(Y, 'sm'):
        Y.sm = {}
        from palette import MATS
        Y.mats = set(MATS)
    if b not in Y.sm:
        Y.sm[b] = np.array([l not in Y.mats for l in Y.lab[b]])
    return Y.sm[b]


def overlaps(p, Y, i, only=None):
    from mathutils.bvhtree import BVHTree
    T = {}
    for b, V in Y.G.V.items():
        Q = world(p, Y, b, i)
        T[b] = [None, Q.min(0), Q.max(0), Q]
    ks = list(T)
    H = {}

    def tree(b):
        if T[b][0] is None:
            T[b][0] = BVHTree.FromPolygons(T[b][3].tolist(), Y.G.F[b])
        return T[b][0]
    for x, a in enumerate(ks):
        for b in ks[x + 1:]:
            A, B = T[a], T[b]
            if (A[1] > B[2]).any() or (B[1] > A[2]).any():
                continue
            ov = tree(a).overlap(tree(b))
            if ov and near(a, b):
                sa, sb = shellmask(Y, a), shellmask(Y, b)
                ov = [1 for x_, y_ in ov if sa[x_] or sb[y_]]
            if ov:
                H[(a, b)] = len(ov)
    return H


def rest_hits(Y):
    if 'h' not in _base:
        _base['h'] = overlaps(tp_rest(), Y, 0)
    return _base['h']


def tp_rest():
    c = Clip('rest', 1)
    p = tp.Pose(c)
    p.rams()
    return p


HINGE = ('hyd_',)


def verify(c, p, Y, frames=None, top=9, least=10, ground=0.):
    n = c.n + 1
    ok = True
    print(f'== {c.name}: {c.n} frames, {c.n / c.fps:.2f} s' + (' loop' if c.loop else ''))
    r = {S: p.reach[S] / LEG for S in 'LR'}
    bad = {S: np.nonzero(r[S] > .992)[0] for S in 'LR'}
    print('   leg reach max ' + ' '.join(f'{S} {r[S].max():.3f}' + (f' OVER at f{bad[S].min()}-{bad[S].max()}' if len(bad[S]) else '') for S in 'LR'))
    over = []
    for k, v in p.stroke.items():
        lo, hi = STROKE[k.split('|')[0]]
        if v.min() < lo - .004 or v.max() > hi + .004:
            over.append(f'{k} {v.min():.2f}-{v.max():.2f} (has {lo}-{hi}) f{int(np.argmin(v))}/{int(np.argmax(v))}')
    print('   cylinders ' + ('; '.join(over) if over else 'all within stroke'))
    # ground
    low = np.full(n, 9.)
    who = [''] * n
    slip = []
    v = c.meta.get('speed', 0.) / c.fps
    for S in 'LR':
        prev = None
        for i in range(n):
            Q = np.concatenate([world(p, Y, b, i) for b in FEET[S]])
            z = Q[:, 2].min()
            if z < low[i]:
                low[i], who[i] = z, 'foot_' + S
            if prev is not None:
                m = (Q[:, 2] < .014 + ground) & (prev[:, 2] < .014 + ground)
                if m.any():
                    d = Q[m, :2] - prev[m, :2] - np.array([0, v])
                    slip.append((float(np.linalg.norm(d, axis=1).max()), S, i))
            prev = Q
    others = [b for b in Y.G.V if not b.startswith(('foot_', 'toe_', 'heel_'))]
    ext = {}
    for b in others:
        V = Y.G.V[b]
        z = np.einsum('nj,kj->nk', p.D[b][0][:, 2], V).min(1) + p.D[b][1][:, 2]
        if z.min() < -.01:
            ext[b] = (round(float(z.min()), 2), int(np.argmin(z)))
    for S in 'LR':
        M = np.einsum('nji,njk->nik', p.D[f'foot_{S}'][0], p.D[f'shin_{S}'][0])
        rel = np.degrees(np.arctan2(M[:, 2, 1], M[:, 2, 2]))
        print(f'   ankle {S} {rel.min():.0f} (f{int(np.argmin(rel))}) to {rel.max():.0f} (f{int(np.argmax(rel))}), knee bend {p.kneex[S].min():.0f} to {p.kneex[S].max():.0f}, hip {p.hipx[S].min():.0f} to {p.hipx[S].max():.0f}')
    print(f'   feet lowest {low.min():+.3f} m at f{int(np.argmin(low))}, highest low point {low.max():+.3f} at f{int(np.argmax(low))}' + (f'; BELOW GROUND: {ext}' if ext else ''))
    if slip:
        slip.sort(reverse=True)
        print(f'   foot slip worst {slip[0][0] * 1000:.0f} mm/frame ({slip[0][1]} f{slip[0][2]}), median {np.median([s[0] for s in slip]) * 1000:.1f} mm')
    base = rest_hits(Y)
    own = {frozenset((q['barrel'], q['rod'])) for q in tp.cylinders().values()}
    worst = {}
    for i in (frames if frames is not None else every(n, max(1, n // 10))):
        for k, h in overlaps(p, Y, i).items():
            if frozenset(k) in own:
                continue
            d = h - base.get(k, 0)
            if d >= least and d > worst.get(k, (0, 0))[0]:
                worst[k] = (d, i)
    L = sorted(((d, i, k) for k, (d, i) in worst.items()), reverse=True)
    print('   contacts ' + (', '.join(f'{a.replace("hyd_", "~")}x{b.replace("hyd_", "~")}:{d}@{i}' for d, i, (a, b) in L[:top]) if L else 'none'))
    return L


# ------------------------------------------------------------------------------------------ pictures
def grid_floor(speed=0.):
    import bpy
    me = bpy.data.meshes.new('floor')
    V, F = [], []

    def bar(x0, y0, x1, y1):
        k = len(V)
        V.extend([(x0, y0, -.012), (x1, y0, -.012), (x1, y1, -.012), (x0, y1, -.012)])
        F.append((k, k + 1, k + 2, k + 3))
    for i in range(-14, 15):
        w = .035 if i % 5 else .07
        bar(i - w, -14, i + w, 14)
        bar(-14, i - w, 14, i + w)
    me.from_pydata(V, [], F)
    ob = bpy.data.objects.new('floor', me)
    bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new('floor')
    m.diffuse_color = (.10, .10, .11, 1)
    me.materials.append(m)
    return ob


def strip(path, c, frames, views, size=(300, 360), target=(0, -.2, 4.6), scale=12.5, floor=None, follow=None):
    """one row per view, one column per frame"""
    import bpy, mkblend as mb
    sc = bpy.context.scene
    rows = []
    for v in views:
        ims = []
        for f in frames:
            sc.frame_set(int(f))
            if floor:
                d = c.meta.get('speed', 0.) * f / c.fps
                floor.location = (0, d % 1.0 if c.meta.get('speed') else 0, 0)
            t = np.array(target, float)
            if follow is not None:
                t = t + follow(f)
            bpy.context.view_layer.update()
            tmp = path + f'.{len(ims)}.png'
            mb.sheet(tmp, [v], size=size, target=tuple(t), scale=scale, cols=1)
            ims.append(mb.read_img(tmp))
            os.remove(tmp)
        rows.append(np.concatenate(ims, 1))
    mb.write_img(path, np.concatenate(rows[::-1], 0))
    print('STRIP', path)
