"""Tollkeeper motion layer: footsteps, weight, overlapping parts and automatic checks shared by every clip."""
import math
import numpy as np
from mkanim import *
import tk_pose as tp
from tk_pose import put, HEAD, X, Y, Z
from tk_common import v3, unit
from tk_gun import MAST, MAST_MID, HOOK

HEEL = .58                       # ankle to heel hinge, fore and aft


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (t * 6 - 15) + 10)


def herm(s, p0, v0, p1, v1):
    """quintic path with given end velocities and no end acceleration"""
    s = np.asarray(s, float)
    a = p1 - p0 - v0
    b = v1 - v0
    return p0 + v0 * s + a * (10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5) + b * (-4 * s ** 3 + 7 * s ** 4 - 3 * s ** 5)


# ------------------------------------------------------------------------------------------ cyclic gaits
def gait(c, S, start, duty, speed, lift=.42, strike=11., push=30., inward=.15, bias=0., toe_in=0., flick=10., reach=1., roll_in=.22, clear=.20):
    """one foot of a steady gait, ground-locked while it stands.  start: frame of ground contact.  speed m/s forward"""
    n = c.n
    T = n / c.fps
    t = ((c.f - start) / n) % 1.0
    D = speed * T                                    # ground covered in one cycle
    y0 = -D * duty / 2 + bias
    s = np.clip((t - duty) / (1 - duty), 0, 1)
    st = t < duty
    y_st = y0 + D * t
    y_sw = herm(s, y0 + D * duty, D * (1 - duty), y0, D * (1 - duty))
    c[f'{S}f_y'] = np.where(st, y_st, y_sw)
    side = 1 if S == 'L' else -1
    c[f'{S}f_x'] = -side * (inward + np.where(st, 0, .05 * np.sin(pi * s)) - 0 * t)
    c[f'{S}f_yaw'] = -side * toe_in + np.where(st, 0, side * 4 * np.sin(pi * s) ** 2)
    # strike: heel spur first, flexing on its hinge, then the sole comes down
    k = np.where(st, strike * (1 - ease(t / (.085 / duty * duty))), 0.)
    q = np.interp(s, [0, .28, .55, .86, 1], [0, flick, 0, -strike * 1.15, -strike])
    q = pchip([0, .28, .55, .86, 1], [0, flick, 0, -strike * 1.15, -strike], s)
    c[f'{S}f_pitch'] = np.where(st, -k, q)
    z = pchip([0, .10, .34, .62, .88, 1], [0, .16 * lift, lift, .66 * lift, .16 * lift + HEEL * math.sin(math.radians(strike)) * .9, HEEL * math.sin(math.radians(strike))], s)
    c[f'{S}f_z'] = np.where(st, HEEL * np.sin(np.radians(k)), z)
    h = np.where(st, push * np.clip((t - (duty - roll_in)) / roll_in, 0, 1) ** 1.9, pchip([0, .12, .55, 1], [push, push * 1.06, 0, 0], s))
    c[f'{S}f_hl'] = h
    # toes: slap down one after another, splay under load, hang in the air
    for j, (toe, lag) in enumerate((('toe_2', 0.), ('toe_1', .018), ('toe_3', .030))):
        tt = ((c.f - start) / n - lag) % 1.0
        ss = np.clip((tt - duty) / (1 - duty), 0, 1)
        on = tt < duty
        kk = strike * (1 - ease(tt / .115))
        c[f'{S}f_{toe}'] = np.where(on, kk * -.35 * np.sin(pi * np.clip(tt / .115, 0, 1)), pchip([0, .10, .38, .74, 1], [0, 7, 21, -5, 0], ss))
    c[f'{S}f_hd'] = np.where(st, k, pchip([0, .2, .6, 1], [0, -13, -8, strike], s))
    c[f'{S}f_cl'] = np.where(st, 0, clear * np.sin(pi * s) ** .8 * (1 - .35 * s))       # how high the lowest claw flies
    c.meta.setdefault('grounded', True)
    return dict(contact=start % n, off=(start + duty * n) % n)


# ------------------------------------------------------------------------------------------ footsteps in the world
class Steps:
    """plans footprints on the ground for clips that are not loops. Root may move or turn underneath"""

    def __init__(self, c, L=(0, 0, 0), R=(0, 0, 0)):
        """start offsets from the rest footprints: (x outwards, y back, yaw outwards)"""
        self.c = c
        self.P = {}
        for S, q in (('L', L), ('R', R)):
            s = 1 if S == 'L' else -1
            h = HEAD[f'ik_foot_{S}']
            self.P[S] = dict(x=np.full(c.n + 1, h[0] + s * q[0]), y=np.full(c.n + 1, h[1] + q[1]), yaw=np.full(c.n + 1, float(s * q[2])), z=np.zeros(c.n + 1))
        self.contacts = {'L': [], 'R': []}
        self.air = {'L': np.zeros(c.n + 1, bool), 'R': np.zeros(c.n + 1, bool)}

    def step(self, S, t0, t1, x=None, y=None, yaw=None, lift=.45, strike=8., push=22., pre=9, slide=False, flick=8., clear=.20):
        """lift off at t0, land at t1 on world footprint (x, y, yaw). None keeps the value"""
        c, P = self.c, self.P[S]
        f = c.f
        s = np.clip((f - t0) / (t1 - t0), 0, 1)
        e = ease(s)
        s_ = 1 if S == 'L' else -1
        for k, v in (('x', x), ('y', y), ('yaw', yaw)):
            if v is not None:
                a = P[k][int(round(t0))]
                P[k] = np.where(f <= t0, P[k], np.where(f >= t1, v, a + (v - a) * e))
        a = P['z'][int(round(t0))]
        ze = HEEL * math.sin(math.radians(strike))
        on = (f > t0) & (f < t1)
        self.air[S] |= on
        P['z'] = P['z'] + np.where(on, pchip([0, .10, .40, .70, .90, 1], [0, .16 * lift, lift, .62 * lift, .15 * lift + ze, ze], s), 0)
        d = np.clip((f - t1) / 7., 0, 1)
        k = np.where(f >= t1, strike * (1 - ease(d)), 0.)
        c[f'{S}f_pitch'] = c[f'{S}f_pitch'] + np.where(on, pchip([0, .28, .55, .86, 1], [0, flick, 0, -strike * 1.1, -strike], s), -k)
        P['z'] = P['z'] + np.where(f >= t1, HEEL * np.sin(np.radians(k)), 0)
        g = np.clip((f - (t0 - pre)) / pre, 0, 1)
        c[f'{S}f_hl'] = c[f'{S}f_hl'] + np.where(f <= t0, push * g ** 1.8, np.where(on, pchip([0, .12, .55, 1], [push, push * 1.05, 0, 0], s), 0))
        for toe, lag in (('toe_2', 0.), ('toe_1', 1.), ('toe_3', 2.)):
            ss = np.clip((f - lag - t0) / (t1 - t0), 0, 1)
            c[f'{S}f_{toe}'] = c[f'{S}f_{toe}'] + np.where((f > t0 + lag) & (f < t1 + lag), pchip([0, .10, .38, .74, 1], [0, 7, 20, -6, 0], ss), 0)
        c[f'{S}f_hd'] = c[f'{S}f_hd'] + np.where(on, pchip([0, .2, .6, 1], [0, -12, -8, strike], s), k)
        c[f'{S}f_cl'] = c[f'{S}f_cl'] + np.where(on, clear * np.sin(pi * s) ** .8 * (1 - .35 * s), 0)
        c.meta.setdefault('grounded', True)
        self.contacts[S].append(t1)

    def write(self):
        """world footprints into the rig's root space"""
        c = self.c
        ry_, rx_, yw = c['root_y'], c['root_x'], np.radians(c['root_yaw'])
        for S, P in self.P.items():
            h = HEAD[f'ik_foot_{S}']
            dx, dy = P['x'] - rx_, P['y'] - ry_
            lx, ly = np.cos(yw) * dx + np.sin(yw) * dy, -np.sin(yw) * dx + np.cos(yw) * dy
            c[f'{S}f_x'] = c[f'{S}f_x'] + lx - h[0]
            c[f'{S}f_y'] = c[f'{S}f_y'] + ly - h[1]
            c[f'{S}f_z'] = c[f'{S}f_z'] + P['z']
            c[f'{S}f_yaw'] = c[f'{S}f_yaw'] + P['yaw'] - c['root_yaw']


# ------------------------------------------------------------------------------------------ machine life
def scan(c, seed=1, yaw=26, pitch=14, hold=(14, 34), base=(0., 0.)):
    """the optic turret looks about in quick darts with still moments between, like a chameleon"""
    r = np.random.default_rng(seed)
    t, ky, kp = 0., [(0, base[0])], [(0, base[1])]
    y, p = base
    while t < c.n - hold[0] - 6:
        t += r.uniform(*hold)
        if t > c.n - 8:
            break
        ky.append((t, y)); kp.append((t, p))
        y, p = base[0] + r.uniform(-yaw, yaw), base[1] + r.uniform(-pitch, pitch)
        d = r.uniform(2.2, 4.)
        ky.append((t + d, y)); kp.append((t + d, p))
        t += d
    if c.loop:
        ky.append((c.n - 5, y)); kp.append((c.n - 5, p))
    c.key('opt_yaw', *ky)
    c.key('opt_pitch', *kp)


def fidget(c, amp=1., seed=2):
    """fingers never quite still"""
    r = np.random.default_rng(seed)
    for S in 'LR':
        c.sin(f'{S}a_gr', .035 * amp, 2 if c.n > 100 else 1, r.random())
        c.sin(f'{S}a_wr', .8 * amp, 1, r.random())


def bounce(acc, fps, hz, damp, gain, loop, lim):
    """like a pendulum that rests on a stop: opens, falls back, rattles"""
    w = 2 * pi * hz
    dt = 1 / fps / 4
    n = len(acc) - 1
    x = v = 0.
    out = np.zeros(n + 1)
    for rep in range(5 if loop else 1):
        for i in range(n):
            out[i] = x
            for k in range(4):
                u = acc[i] + (acc[i + 1] - acc[i]) * k / 4
                v += (-w * w * x - 2 * damp * w * v - gain * u) * dt
                x += v * dt
                if x < 0:
                    x, v = 0., -.30 * v
                if x > lim:
                    x, v = lim, -.2 * v
        out[n] = x
    if loop:
        out[n] = out[0]
    return out


def overlap(c, k=1.):
    """passive parts follow the body: mast, lantern, beard, tail, aprons, shields, upright cannon"""
    p = tp.Pose(c)
    D, fps, L = p.D, c.fps, c.loop
    loc = lambda b, a: np.einsum('nji,nj->ni', D[b][0], a)
    pen = lambda a, hz, dm, g, lim=None: pendulum(a, fps, hz, dm, g * k, L, lim)
    # mast, as a sprung rod on the cowl
    A = loc('chest', accel(put(D['chest'], MAST_MID), fps, L))
    c['m_x'] = c['m_x'] + pen(-A[:, 1], 1.5, .13, 26, 7)
    c['m_y'] = c['m_y'] + pen(A[:, 0], 1.35, .13, 24, 7)
    c['m2_x'] = c['m2_x'] + pen(-A[:, 1] + .5 * A[:, 2], 2.1, .10, 34, 8)
    c['m2_y'] = c['m2_y'] + pen(A[:, 0], 1.9, .10, 34, 8)
    # lantern: a true pendulum, about 0.75 m long
    p2 = tp.Pose(c)
    B = accel(put(p2.D['mast_2'], HOOK), fps, L)
    c['lan_x'] = c['lan_x'] + pen(B[:, 1], .58, .10, 60, 52)
    c['lan_y'] = c['lan_y'] + pen(-B[:, 0], .58, .10, 60, 52)
    H = accel(put(D['neck_2'], HEAD['beard']), fps, L)
    c['brd_x'] = c['brd_x'] + pen(H[:, 1], .95, .18, 52, 24)
    c['brd_y'] = c['brd_y'] + pen(-H[:, 0], .95, .18, 52, 24)
    # tail: each link slower to answer than the one before
    T = loc('pelvis', accel(put(D['pelvis'], HEAD['tail_1']), fps, L))
    yaw = np.degrees(np.unwrap(np.arctan2(-D['pelvis'][0][:, 0, 1], D['pelvis'][0][:, 1, 1])))
    ya = accel(np.stack([yaw, yaw * 0, yaw * 0], 1), fps, L)[:, 0] if not L or abs(yaw[-1] - yaw[0]) < 1e-3 else yaw * 0
    for i, (hz, g) in enumerate(((.95, 26), (1.1, 34), (1.3, 42), (1.55, 50))):
        c[f't{i + 1}'] = c[f't{i + 1}'] + pen(T[:, 2] * .7 + T[:, 1] * .6, hz, .16, g, 11)
    c['sp'] = c['sp'] + pen(T[:, 2] * .7 + T[:, 1] * .5, 1.9, .14, 60, 12)
    c['t_yaw'] = c['t_yaw'] + pen(-T[:, 0] * 14 + ya * .85, .80, .16, 1.0, 42)
    # front apron hangs from its hinge and may only swing outwards
    pit = np.degrees(np.arctan2(D['pelvis'][0][:, 2, 1], D['pelvis'][0][:, 2, 2]))
    F = accel(put(D['pelvis'], HEAD['tasset'] + v3(0, -.2, -.8)), fps, L)
    c['tas'] = c['tas'] + np.clip(-np.clip(pit, 0, 60) * .85 + pen(F[:, 1], 1.05, .17, 30, 16), -62, 2.5)
    # shields and hip shells rattle on their stops
    for S in 'LR':
        s = 1 if S == 'L' else -1
        Q = loc('chest', accel(put(D['chest'], HEAD[f'pauldron_{S}'] + v3(s * 1.2, 0, 0)), fps, L))
        c[f'dynP{S}'] = bounce(Q[:, 2] + s * Q[:, 0] * .4, fps, 1.7 if S == 'L' else 2.1, .22, 30 * k, L, 6)
        Q = loc('pelvis', accel(put(D['pelvis'], HEAD[f'skirt_{S}']), fps, L))
        c[f'dynS{S}'] = bounce(s * Q[:, 0] + .35 * Q[:, 2], fps, 1.5, .22, 24 * k, L, 5)
    G = loc('chest', accel(put(D['chest'], HEAD['gun_pitch']), fps, L))
    up = np.clip(1 - np.abs(c['gun']) / 30, 0, 1)
    c['gun'] = c['gun'] + up * np.clip(pen(-G[:, 1], 2.3, .15, 18, 2.4), -1.2, 2.4)
    return c


# ------------------------------------------------------------------------------------------ the machine on its knees
KNEEL_PARTS = ('kneecap', 'shin')
FISTS = ('hand',) + tuple(f'{f}_{k}' for f in ('finger1', 'finger2', 'finger3', 'thumb') for k in (1, 2, 3))


def _low(p, Y, bones, i=0):
    z = 99.
    for b in bones:
        z = min(z, float((Y.G.V[b] @ p.D[b][0][i][2] + p.D[b][1][i][2]).min()))
    return z


def kneel(Y, base, knees='LR', ky=-.45, lean=5., pitch=130., fists=(), press=.03, talk=None, grip=.92, aim=(0, -.10, -1)):
    """solve a kneeling pose: knees rest on the ground at y=ky, thighs lean forward by `lean`, feet trail on their claws.
    fists: {'L': (x, y), ...} knuckles planted on the ground. Returns the complete channel dictionary"""
    from tk_lower import HIP, KNE, ANK
    c = Clip('kneel', 1)
    for k, v in base.items():
        c[k] = v
    L1, L2 = np.linalg.norm(KNE - HIP), np.linalg.norm(ANK - KNE)
    kz = {S: .62 for S in knees}
    c['pz'] = c['pz'] - 1.9
    for S in fists:
        x, y = fists[S]
        c[f'{S}h_w'], c[f'{S}h_x'], c[f'{S}h_y'], c[f'{S}h_z'] = 1, x, y, .45
        c[f'{S}h_ax'], c[f'{S}h_ay'], c[f'{S}h_az'] = aim
        c[f'{S}a_gr'] = grip
    a = np.radians(pitch)
    for S in knees:
        c[f'{S}k_z'] = -6.
        c[f'{S}f_pitch'] = pitch
        c[f'{S}f_y'], c[f'{S}f_z'] = 1.2 - .28 + .92 * np.sin(a), 1.6 - .92 * np.cos(a)
    if not hasattr(Y, 'footlow'):
        Y.footlow = {}
    for it in range(14):
        p = tp.Pose(c)
        # pelvis: hip sits on a thigh that leans forward from the knee
        dy, dz = [], []
        for S in knees:
            m = v3(1 if S == 'L' else -1, 1, 1)
            H, A, K = put(p.D['pelvis'], HIP * m)[0], put(p.D[f'foot_{S}'], ANK * m)[0], p.knee[S][0]
            lx = H[0] - K[0]
            r1 = math.sqrt(max(L1 * L1 - lx * lx, .5))
            dy.append(ky - r1 * math.sin(math.radians(lean)) - H[1])
            dz.append(kz[S] + r1 * math.cos(math.radians(lean)) - H[2])
            # foot: claws on the ground, ankle one shin length behind the knee
            zl = _low(p, Y, [f'foot_{S}', f'heel_{S}', f'toe_1_{S}', f'toe_2_{S}', f'toe_3_{S}'])
            az = A[2] - zl
            l2 = math.sqrt(max(L2 * L2 - (A[0] - K[0]) ** 2, .5))
            ay = ky + math.sqrt(max(l2 * l2 - (az - kz[S]) ** 2, .05))
            c[f'{S}f_y'] = c[f'{S}f_y'] + (ay - A[1])
            c[f'{S}f_z'] = c[f'{S}f_z'] - zl
            kz[S] += .8 * (K[2] - _low(p, Y, [f'kneecap_{S}', f'shin_{S}']) - press - kz[S])      # height of the joint over its lowest plate
        c['py'] = c['py'] + np.mean(dy)
        c['pz'] = c['pz'] + np.mean(dz)
        for S in fists:
            c[f'{S}h_z'] = c[f'{S}h_z'] - _low(p, Y, [f'{b}_{S}' for b in FISTS]) - .02
    out = {k: float(v[0]) for k, v in c.c.items()}
    if talk:
        p = tp.Pose(c)
        print(f'   {talk}: knees z', {S: round(_low(p, Y, [f"kneecap_{S}", f"shin_{S}"]), 3) for S in knees}, 'pelvis', round(out['py'], 2), round(out['pz'], 2), 'shin', {S: round(_low(p, Y, [f"foot_{S}", f"toe_1_{S}", f"toe_2_{S}", f"toe_3_{S}"]), 3) for S in 'LR'},
              'knee bend', {S: round(float(p.kneex[S][0])) for S in 'LR'}, 'fists', {S: round(_low(p, Y, [f"{b}_{S}" for b in FISTS]), 3) for S in fists}, {S: np.round([float(q[0]) for q in p.q[S]], 0).tolist() for S in fists})
    return out


# ------------------------------------------------------------------------------------------ spade, gun arm, pose to pose
TAIL_AX = unit(tp.HEAD['spade'] * 0 + np.asarray(tp.REST['spade'][2], float) - np.asarray(tp.REST['spade'][1], float))
TAIL_TIP = np.asarray(tp.REST['spade'][2], float)


def tail_fk(Dp, yaw, pitch, t, sp):
    D = Dp
    for i in range(4):
        D = tp.delta(D, HEAD[f'tail_{i + 1}'], rz(yaw * .25) @ rx(t[i] + pitch * tp.TAIL_K[i]))
    D = tp.delta(D, HEAD['spade'], rx(sp) @ rz(yaw * .15))
    return put(D, TAIL_TIP), np.einsum('nij,j->ni', D[0], TAIL_AX)


def plant_spade(c, tip, steep, w, start=None):
    """drives the recoil spade into the ground at `tip` (x, y, z or arrays) wherever w > 0"""
    p = tp.Pose(c)
    n = c.n + 1
    w = np.broadcast_to(np.asarray(w, float), (n,))
    T = np.stack([np.broadcast_to(np.asarray(q, float), (n,)) for q in tip], 1)
    Dp = p.D['pelvis']
    b = math.radians(steep)
    q = np.stack([c['t_yaw'], c['t_pitch'] + 1., c['t1'] * 0, c['sp']], 1)
    if start is not None:
        q[:] = start
    t0 = np.stack([c[f't{i + 1}'] for i in range(4)])
    ry_ = np.radians(c['root_yaw'])

    def res(q):
        cu = q[:, 2]
        t = t0 * 0 + np.stack([1.5 * cu, .5 * cu, -.5 * cu, -1.5 * cu])
        P, A = tail_fk(Dp, q[:, 0], q[:, 1], t, q[:, 3])
        fw = -np.sin(ry_) * A[:, 0] + np.cos(ry_) * A[:, 1]
        e = np.arctan2(-A[:, 2], fw) - b
        return np.concatenate([P - T, .5 * e[:, None], .0015 * q[:, 2:3]], 1)
    for it in range(40):
        r = res(q)
        J_ = np.stack([(res(q + np.eye(4)[k] * .2) - r) / .2 for k in range(4)], 2)
        H = np.einsum('nki,nkj->nij', J_, J_) + 1e-6 * np.eye(4)
        g = np.einsum('nki,nk->ni', J_, r)
        q = q - np.clip(np.linalg.solve(H, g[..., None])[..., 0], -12, 12)
    err = np.linalg.norm(res(q)[:, :3], axis=1)[w > .5]
    for k, ch in enumerate(('t_yaw', 't_pitch')):
        c[ch] = c[ch] * (1 - w) + q[:, k] * w
    c['sp'] = c['sp'] * (1 - w) + q[:, 3] * w
    for i, m in enumerate((1.5, .5, -.5, -1.5)):
        c[f't{i + 1}'] = c[f't{i + 1}'] * (1 - w) + m * q[:, 2] * w
    c.meta['planted'] = w.copy()
    if len(err) and err.max() > .03:
        print(f'   SPADE misses by {err.max():.2f} m')
    return q


def aim_gun_arm(c, w, yaw=0., pitch=0., sw=16.):
    """right forearm level and pointing where the autocannon should shoot (degrees off straight ahead)"""
    p = tp.Pose(c)
    n = c.n + 1
    w = np.broadcast_to(np.asarray(w, float), (n,))
    ax = unit(tp.FA * v3(-1, 1, 1))
    yaw, pitch = np.broadcast_to(np.asarray(yaw, float), (n,)), np.broadcast_to(np.asarray(pitch, float), (n,))
    a = np.radians(c['root_yaw'] + yaw)
    e = np.radians(pitch)
    T = np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], 1)
    q = np.stack([np.full(n, 8.), np.full(n, 55.)], 1)          # opening, elbow
    sw = np.broadcast_to(np.asarray(sw, float), (n,))

    def res(q):
        D = tp.arm_chain(p.D['chest'], 'R', sw, q[:, 0], q[:, 1], 0 * sw, 0 * sw)[2]
        return np.einsum('nij,j->ni', D[0], ax) - T
    for it in range(25):
        r = res(q)
        J_ = np.stack([(res(q + np.eye(2)[k] * .2) - r) / .2 for k in range(2)], 2)
        H = np.einsum('nki,nkj->nij', J_, J_) + 1e-7 * np.eye(2)
        q = q - np.clip(np.linalg.solve(H, np.einsum('nki,nk->ni', J_, r)[..., None])[..., 0], -10, 10)
    q[:, 0] = np.clip(q[:, 0], -8, 60)
    for k, ch, v in ((0, 'Ra_ab', q[:, 0]), (1, 'Ra_el', q[:, 1]), (2, 'Ra_sw', sw)):
        c[ch] = c[ch] * (1 - w) + v * w
    return q


GROUPS = dict(drop=('pz',), body=('px', 'py', 'ppitch', 'proll', 'pyaw'), trunk=('w_yaw', 'w_pitch', 'w_roll'), head=('n_yaw', 'n_pitch', 'n_ext', 'h_yaw', 'h_pitch', 'h_roll', 'jaw'),
              tail=('t_yaw', 't_pitch', 't1', 't2', 't3', 't4', 'sp'), gun=('gun',))


def group_of(k):
    for g, L in GROUPS.items():
        if k in L:
            return g
    if k[0] in 'LR' and k[1] in 'fk':
        return 'foot' + k[0]
    if k[0] in 'LR' and k[1] == 'a':
        return 'arm' + k[0]
    if k[0] in 'LR' and k[1] == 'h':
        return 'hand' + k[0]
    return 'other'


def go(c, A, B, when, default):
    """moves every channel from pose A to pose B, each group of parts in its own time: (start, end[, ease in, ease out])"""
    for k in sorted(set(A) | set(B)):
        a, b = A.get(k, 0.), B.get(k, 0.)
        g = group_of(k)
        if abs(a - b) < 1e-9 or g.startswith('hand') or k.startswith('dyn'):
            continue
        t = when.get(k) or when.get(g) or default
        c.ramp(k, t[0], t[1], b - a, *(t[2:4] if len(t) > 2 else (2., 2.)))


def fist(c, S, pose, keys):
    """hand planted at the spot solved in `pose`, with weight keys (frame, 0..1)"""
    for k in ('x', 'y', 'z', 'ax', 'ay', 'az'):
        c[f'{S}h_{k}'] = pose[f'{S}h_{k}']
    c[f'{S}h_w'] = pchip([k[0] for k in keys], [k[1] for k in keys], np.clip(c.f, keys[0][0], keys[-1][0]))


# ------------------------------------------------------------------------------------------ sitting on the ground
SEAT = ('pelvis', 'skirt_L', 'skirt_R', 'thigh_L', 'thigh_R')


def seat(Y, base, feet=(-3.0, -42.), out=.22, toe=10., fists=(), grip=.92, aim=(0, .15, -1), start=None, talk=None, rest=True, kz=6.):
    """the feet are too long to fold under the body, so the machine falls on its seat: pelvis on the ground, heels out in front.
    feet: (fore-aft offset from the rest footprint, pitch), or a dictionary per side. Returns the complete channel dictionary"""
    c = Clip('seat', 1)
    for k, v in base.items():
        c[k] = v
    if rest:
        c['pz'] = c['pz'] - 3.2
    F = feet if isinstance(feet, dict) else dict(L=feet, R=feet)
    for S in 'LR':
        s = 1 if S == 'L' else -1
        c[f'{S}k_z'] = kz
        c[f'{S}f_y'], c[f'{S}f_pitch'] = F[S]
        c[f'{S}f_x'] = c[f'{S}f_x'] + s * out
        c[f'{S}f_yaw'] = c[f'{S}f_yaw'] + s * toe
    for S in fists:
        x, y = fists[S]
        c[f'{S}h_w'], c[f'{S}h_x'], c[f'{S}h_y'], c[f'{S}h_z'] = 1, x, y, .45
        c[f'{S}h_ax'], c[f'{S}h_ay'], c[f'{S}h_az'] = aim
        c[f'{S}a_gr'] = grip
        if start:
            c[f'{S}a_sw'], c[f'{S}a_ab'], c[f'{S}a_el'] = start
    for it in range(16):
        p = tp.Pose(c)
        z = {b: _low(p, Y, [b]) for b in SEAT}
        if rest:
            c['pz'] = c['pz'] - min(z.values()) - .03
        for S in 'LR':
            c[f'{S}f_z'] = c[f'{S}f_z'] - _low(p, Y, [f'foot_{S}', f'heel_{S}', f'toe_1_{S}', f'toe_2_{S}', f'toe_3_{S}'])
        t = _low(p, Y, ['tasset'])
        if t < .02:
            c['tas'] = np.maximum(c['tas'] - np.degrees(min((.03 - t) / 1.4, .25)), -105)
        for S in fists:
            c[f'{S}h_z'] = c[f'{S}h_z'] - _low(p, Y, [f'{b}_{S}' for b in FISTS]) - .02
    out_ = {k: float(v[0]) for k, v in c.c.items()}
    if talk:
        p = tp.Pose(c)
        print(f'   {talk}: seat', {b: round(_low(p, Y, [b]), 2) for b in SEAT}, 'pelvis', round(out_.get('py', 0), 2), round(out_['pz'], 2), 'tasset', round(out_.get('tas', 0)), 'knee bend', {S: round(float(p.kneex[S][0])) for S in 'LR'},
              'hip', {S: round(float(p.hipx[S][0])) for S in 'LR'}, 'reach', {S: round(float(p.reach[S][0]) / 3.61, 2) for S in 'LR'}, 'fists', {S: np.round([float(q[0]) for q in p.q[S]], 0).tolist() for S in fists})
    return out_
