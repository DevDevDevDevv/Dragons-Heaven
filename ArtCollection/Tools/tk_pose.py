"""Tollkeeper: from motion channels (degrees and metres in machine axes) to bone keys."""
import math
import bpy
import numpy as np
from mathutils import Matrix
from mkanim import *
from tk_common import J, v3, unit
from tk_arms import SHO, ELB, WRI, KNU, UA, FA
from tk_gun import GP, GA, MAST, MAST_MID, HOOK
from tk_lower import TAIL, HIP, KNE, ANK
from tk_rig import bone_table, control_table, cylinders, TOES, CX

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
REST = {b[0]: b for b in bone_table() + control_table()}
HEAD = {k: b[1] for k, b in REST.items()}
WAIST = (('spine_1', .26), ('spine_2', .30), ('spine_3', .28), ('chest', .16))
CLAV = HEAD['clavicle_L']
SOCKETS = [b for b in REST if b.startswith(('muzzle', 'eject', 'ram_tip', 'lantern_light', 'exhaust', 'step_'))]
TAIL_K = (.15, .28, .30, .27)     # how the tail shares a common bend: little at the root, where it would touch the spine
FOLLOW = .8                      # share of the thigh's swing that the hip shells take


def delta(Dp, h, Rw, d=None):
    """rest-space transform of a child: rotate by Rw about joint h (rest, parent-aligned axes), shift by d"""
    Rp, tp = Dp
    h = np.asarray(h, float)
    q = h - np.einsum('nij,j->ni', Rw, h)
    if d is not None:
        q = q + d
    return np.einsum('nij,njk->nik', Rp, Rw), np.einsum('nij,nj->ni', Rp, q) + tp


def put(D, p):
    p = np.asarray(p, float)
    if p.ndim == 1:
        return np.einsum('nij,j->ni', D[0], p) + D[1]
    return np.einsum('nij,nj->ni', D[0], p) + D[1]


def inv(D, p):
    return np.einsum('nji,nj->ni', D[0], p - D[1])


def arm_rot(S, sw, ab, el, tw, wr):
    """parent-aligned rotations of clavicle, upper arm, forearm, hand"""
    s = 1 if S == 'L' else -1
    fa = FA * v3(s, 1, 1)
    return rx(-sw), ry(-s * ab), rx(-el), raxis(fa, s * tw) @ rx(-wr)


def arm_chain(D, S, sw, ab, el, tw, wr):
    m = v3(1 if S == 'L' else -1, 1, 1)
    a, b, c, d = arm_rot(S, sw, ab, el, tw, wr)
    D1 = delta(D, CLAV * m, a)
    D2 = delta(D1, SHO * m, b)
    D3 = delta(D2, ELB * m, c)
    return D1, D2, D3, delta(D3, WRI * m, d)


def solve_arm(D, S, target, point=None, aim=None, w_aim=.55, start=(0, 0, 0, 0, 0), keep=.02):
    """mechanical arm IK: five real joints (swing, open, elbow, twist, wrist) bring `point` to target (n,3) in world
    and turn the hand axis toward `aim` (n,3)"""
    m = v3(1 if S == 'L' else -1, 1, 1)
    point = (KNU * m) if point is None else np.asarray(point, float)
    n = len(target)
    out = np.zeros((n, 5))
    q = np.array(start, float)
    hx = unit((KNU - WRI) * m)
    lim = np.array([(-70, 150), (-12, 110), (-34, 105), (-80, 80), (-60, 75)], float)
    for i in range(n):
        Di = (D[0][i:i + 1], D[1][i:i + 1])
        q0 = q.copy()

        def res(q):
            Q = q[:, None]
            Dk = arm_chain((np.repeat(Di[0], 1, 0), Di[1]), S, Q[0], Q[1], Q[2], Q[3], Q[4])[3]
            r = [(put(Dk, point)[0] - target[i])]
            if aim is not None:
                r.append((Dk[0][0] @ hx - aim[i]) * w_aim)
            r.append((q - q0) * np.array([.2, .2, .2, 1, 1]) * keep * .05)
            return np.concatenate(r)
        lam = 1e-4
        for it in range(40 if i == 0 else 14):
            r = res(q)
            Jm = np.stack([(res(q + np.eye(5)[k] * .25) - r) / .25 for k in range(5)], 1)
            dq = np.linalg.solve(Jm.T @ Jm + lam * np.eye(5), -Jm.T @ r)
            dq = np.clip(dq, -18, 18)
            q = np.clip(q + dq, lim[:, 0], lim[:, 1])
            if np.abs(dq).max() < 1e-3:
                break
        out[i] = q
    return out


def refine_arm(D, S, target, aim, q, w_aim=.55, its=10):
    """the same arm, all frames at once, starting from a known solution (n,5)"""
    m = v3(1 if S == 'L' else -1, 1, 1)
    hx = unit((KNU - WRI) * m)
    lim = np.array([(-70, 150), (-12, 110), (-34, 105), (-80, 80), (-60, 75)], float)
    q = q.copy()
    q0 = q.copy()

    def res(q):
        Dk = arm_chain(D, S, *q.T)[3]
        return np.concatenate([put(Dk, KNU * m) - target, (Dk[0] @ hx - aim) * w_aim, (q - q0) * np.array([.2, .2, .2, 1, 1]) * .001], 1)
    for it in range(its):
        r = res(q)
        Jm = np.stack([(res(q + np.eye(5)[k] * .25) - r) / .25 for k in range(5)], 2)
        H = np.einsum('nki,nkj->nij', Jm, Jm) + 1e-4 * np.eye(5)
        dq = np.clip(np.linalg.solve(H, -np.einsum('nki,nk->ni', Jm, r)[..., None])[..., 0], -18, 18)
        q = np.clip(q + dq, lim[:, 0], lim[:, 1])
        if np.abs(dq).max() < 2e-3:
            break
    return q


class Pose:
    """evaluates a clip: every bone gets a parent-aligned rotation and a shift"""

    def __init__(self, c):
        self.c, n = c, c.n + 1
        self.R, self.d, self.D = {}, {}, {}
        I = np.repeat(np.eye(3)[None], n, 0)
        O = np.zeros((n, 3))
        self.I, self.O = I, O
        g = c.__getitem__
        # root and trunk
        self.set('root', None, rz(g('root_yaw')), np.stack([g('root_x'), g('root_y'), g('root_z')], 1))
        self.set('pelvis', 'root', rz(g('pyaw')) @ rx(g('ppitch')) @ ry(g('proll')), np.stack([g('px'), g('py'), g('pz')], 1))
        p = 'pelvis'
        for b, k in WAIST:
            self.set(b, p, rz(g('w_yaw') * k) @ rx(g('w_pitch') * k) @ ry(g('w_roll') * k))
            p = b
        self.set('neck_1', 'chest', rz(g('n_yaw') * .35) @ rx(g('n_pitch') * .35 + g('n_ext')))
        self.set('neck_2', 'neck_1', rz(g('n_yaw') * .65) @ rx(g('n_pitch') * .65 - g('n_ext') * 1.6))
        self.set('head', 'neck_2', rz(g('h_yaw')) @ rx(g('h_pitch') + g('n_ext') * .6) @ ry(g('h_roll')))
        self.set('jaw', 'head', rx(g('jaw')))
        self.set('optic_L', 'head', rz(g('opt_yaw')) @ rx(g('opt_pitch')))
        # arms: either joint angles or a hand target
        for S in 'LR':
            q = [g(f'{S}a_{k}') for k in ('sw', 'ab', 'el', 'tw', 'wr')]
            w = c.c.get(f'{S}h_w')
            if w is not None and w.max() > 0:
                T = np.stack([g(f'{S}h_x'), g(f'{S}h_y'), g(f'{S}h_z')], 1)
                A = np.stack([g(f'{S}h_ax'), g(f'{S}h_ay'), g(f'{S}h_az')], 1)
                A = A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-6)
                act = np.nonzero(w > 0)[0]
                a0, a1 = act[0], act[-1] + 1
                Dk = (self.D['chest'][0][a0:a1], self.D['chest'][1][a0:a1])
                mem = c.meta.setdefault('_arm', {})
                old = mem.get(S)
                if old is not None and old[0] == (a0, a1):
                    s = refine_arm(Dk, S, T[a0:a1], A[a0:a1], old[1])
                else:
                    s = solve_arm(Dk, S, T[a0:a1], aim=A[a0:a1], start=[x[a0] for x in q])
                mem[S] = ((a0, a1), s)
                for k in range(5):
                    q[k] = q[k].copy()
                    q[k][a0:a1] = q[k][a0:a1] * (1 - w[a0:a1]) + s[:, k] * w[a0:a1]
            self.q = getattr(self, 'q', {})
            self.q[S] = q
            a, b, e, h = arm_rot(S, *q)
            self.set(f'clavicle_{S}', 'chest', a)
            self.set(f'upperarm_{S}', f'clavicle_{S}', b)
            self.set(f'forearm_{S}', f'upperarm_{S}', e)
            self.set(f'hand_{S}', f'forearm_{S}', h)
            gr, sp = g(f'{S}a_gr'), g(f'{S}a_sp')
            for f in ('finger1', 'finger2', 'finger3', 'thumb'):
                ax = REST[f'{f}_1_{S}'][4]
                k = {'finger1': -1, 'finger2': 0, 'finger3': 1, 'thumb': 0}[f]
                par = f'hand_{S}'
                for i, full in enumerate((62, 74, 52) if f != 'thumb' else (28, 46, 40)):
                    r = raxis(ax, gr * full * self.curl(S, f))
                    if i == 0:
                        r = raxis(HEAD[f'hand_{S}'] * 0 + Y, sp * k * (1 if S == 'L' else -1)) @ r
                    self.set(f'{f}_{i + 1}_{S}', par, r)
                    par = f'{f}_{i + 1}_{S}'
            self.pauldron(S, g(f'paul{S}'), g(f'paul{S}_p'))
        self.set('ram_L', 'forearm_L', I, FA[None] * g('ram')[:, None])
        fr = FA * v3(-1, 1, 1)
        self.set('autogun_R', 'forearm_R', I, -fr[None] * g('agun')[:, None])
        # cannon
        self.set('gun_base', 'chest', I)
        self.set('gun_pitch', 'gun_base', rx(g('gun')))
        self.set('gun_recoil', 'gun_pitch', I, -GA[None] * g('recoil')[:, None])
        # mast, lantern, beard, tasset, skirts, tail
        self.set('mast_1', 'chest', rx(g('m_x')) @ ry(g('m_y')))
        self.set('mast_2', 'mast_1', rx(g('m2_x')) @ ry(g('m2_y')))
        # the lantern and the slack cables hang: their rest is the world's vertical, not the parent's
        self.hang('lantern', 'mast_2', rx(g('lan_x')) @ ry(g('lan_y')), 1., 78.)
        self.hang('beard', 'neck_2', rx(g('brd_x')) @ ry(g('brd_y')), .6, 32.)
        self.set('tasset', 'pelvis', rx(g('tas')))
        p = 'pelvis'
        for i in range(4):
            self.set(f'tail_{i + 1}', p, rz(g('t_yaw') * .25) @ rx(g(f't{i + 1}') + g('t_pitch') * TAIL_K[i]))
            p = f'tail_{i + 1}'
        self.set('spade', p, rx(g('sp')) @ rz(g('t_yaw') * .15))
        for S in 'LR':
            s = 1 if S == 'L' else -1
            self.set(f'skirt_{S}', 'pelvis', ry(-s * g(f'sk{S}')))
            self.set(f'heel_{S}', None, rx(g(f'{S}f_hd')))
            # footprint, heel lift, toes
            m = v3(s, 1, 1)
            self.set(f'ik_foot_{S}', 'root', rz(g(f'{S}f_yaw')) @ rx(g(f'{S}f_pitch')) @ ry(g(f'{S}f_roll')), np.stack([g(f'{S}f_x'), g(f'{S}f_y'), g(f'{S}f_z')], 1))
            self.set(f'foot_roll_{S}', f'ik_foot_{S}', rx(g(f'{S}f_hl')))
            for t in TOES:
                ax = REST[f'{t}_{S}'][4]
                k = {'toe_1': 1.12, 'toe_2': 1., 'toe_3': .9}[t]
                self.set(f'plant_{t}_{S}', f'ik_foot_{S}', raxis(ax, g(f'{S}f_tc') * k + g(f'{S}f_{t}')))
            # knee pole travels half with the hip, half with the foot
            A = put(self.D[f'foot_roll_{S}'], ANK * m)
            H = put(self.D['pelvis'], HIP * m)
            yaw = g('root_yaw') + .5 * (g('pyaw') + g(f'{S}f_yaw'))
            mid0 = (HIP + ANK) * m / 2
            P0 = HEAD[f'pole_knee_{S}']
            want = (A + H) / 2 + np.einsum('nij,nj->ni', rz(yaw), (P0 - mid0) + np.stack([s * g(f'{S}k_out'), O[:, 0], g(f'{S}k_z')], 1))
            wl = inv(self.D['root'], want)
            self.R[f'pole_knee_{S}'], self.d[f'pole_knee_{S}'] = I, wl - P0
            self.reach = getattr(self, 'reach', {})
            self.reach[S] = np.linalg.norm(A - H, axis=1)
            self.leg(S, H, A, want)

    def hang(self, b, parent, swing, share, lim):
        """rotation that brings a hanging part back to the vertical (share 0..1), plus its swing, limited to lim degrees"""
        M = np.einsum('nji,njk->nik', self.D[parent][0], swing)
        c = np.clip((M[:, 0, 0] + M[:, 1, 1] + M[:, 2, 2] - 1) / 2, -1, 1)
        a = np.degrees(np.arccos(c))
        ax = np.stack([M[:, 2, 1] - M[:, 1, 2], M[:, 0, 2] - M[:, 2, 0], M[:, 1, 0] - M[:, 0, 1]], 1)
        ax = ax / np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-9)
        k = np.radians(lim * np.tanh(a * share / lim))
        K = np.zeros((len(a), 3, 3))
        K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
        self.set(b, parent, np.eye(3) + np.sin(k)[:, None, None] * K + (1 - np.cos(k))[:, None, None] * np.einsum('nij,njk->nik', K, K))

    def leg(self, S, H, A, P):
        """two-bone leg: hip H, ankle A, knee pole P (world). Adds thigh, shin, foot, toes, heel, kneecap, skirt"""
        D, g = self.D, self.c.__getitem__
        s = 1 if S == 'L' else -1
        m = v3(s, 1, 1)
        h0, k0, a0, p0 = HIP * m, KNE * m, ANK * m, HEAD[f'pole_knee_{S}']
        L1, L2 = np.linalg.norm(k0 - h0), np.linalg.norm(a0 - k0)

        def basis(h, a, p):
            e1 = unit(a - h)
            e2 = unit((p - h) - e1 * np.sum((p - h) * e1, -1, keepdims=True))
            return e1, e2, np.cross(e1, e2)
        E1, E2, E3 = basis(h0[None], a0[None], p0[None])
        kd = k0 - h0
        dl = math.atan2(float(kd @ E3[0]), float(kd @ E2[0]))      # fixed twist between pole plane and knee plane
        e1, e2, e3 = basis(H, A, P)
        f2 = e2 * math.cos(dl) + e3 * math.sin(dl)
        F2 = E2 * math.cos(dl) + E3 * math.sin(dl)
        d = np.minimum(np.linalg.norm(A - H, axis=1), (L1 + L2) * .99995)
        x = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
        y = np.sqrt(np.maximum(L1 * L1 - x * x, 0))
        K = H + e1 * x[:, None] + f2 * y[:, None]
        A2 = H + e1 * d[:, None]
        self.knee = getattr(self, 'knee', {})
        self.knee[S] = K

        def turn(a, b, a0_, b0_, n, n0):
            t, t0 = unit(b - a), unit(b0_ - a0_)
            n = unit(n - t * np.sum(n * t, -1, keepdims=True))
            n0 = unit(n0 - t0 * np.dot(n0, t0))
            M = np.stack([t, n, np.cross(t, n)], -1)
            M0 = np.stack([t0, n0, np.cross(t0, n0)], -1)
            return M @ M0.T
        N, N0 = np.cross(e1, f2), np.cross(E1, F2)[0]
        Rt, Rs = turn(H, K, h0, k0, N, N0), turn(K, A2, k0, a0, N, N0)
        D[f'thigh_{S}'] = (Rt, H - Rt @ h0)
        D[f'shin_{S}'] = (Rs, K - Rs @ k0)
        Rp = D['pelvis'][0]
        # knee cap: half the bend of the knee; hip shell: most of the swing of the thigh, plus its own opening
        lk = np.einsum('nji,njk->nik', Rt, Rs)
        ka = np.degrees(np.arctan2(lk[:, 2, 1], lk[:, 2, 2]))
        Rk = np.einsum('nij,njk->nik', Rt, rx(ka * .5))
        D[f'kneecap_{S}'] = (Rk, K - Rk @ k0)
        lt = np.einsum('nji,njk->nik', Rp, Rt)
        self.hipx = getattr(self, 'hipx', {})
        self.hipx[S] = np.degrees(np.arctan2(lt[:, 2, 1], lt[:, 2, 2]))
        self.kneex = getattr(self, 'kneex', {})
        self.kneex[S] = ka
        self.skirt(S, g(f'sk{S}'))
        fr = D[f'foot_roll_{S}']
        D[f'foot_{S}'] = fr
        D[f'heel_{S}'] = delta(fr, HEAD[f'heel_{S}'], rx(g(f'{S}f_hd')))
        for t in TOES:
            h = HEAD[f'{t}_{S}']
            Rw = D[f'plant_{t}_{S}'][0]
            D[f'{t}_{S}'] = (Rw, put(fr, h) - Rw @ h)

    def skirt(self, S, opening):
        s = 1 if S == 'L' else -1
        self.D[f'skirt_{S}'] = delta(self.D['pelvis'], HEAD[f'skirt_{S}'], rx(self.hipx[S] * FOLLOW) @ ry(-s * np.asarray(opening, float)))

    def pauldron(self, S, lift, pitch=0.):
        s = 1 if S == 'L' else -1
        n = self.c.n + 1
        self.set(f'pauldron_{S}', 'chest', ry(-s * np.broadcast_to(lift, (n,))) @ rx(np.broadcast_to(pitch, (n,))))

    def rams(self):
        """aim every cylinder at its partner; returns the working length of each over its rest length"""
        out = {}
        for b in SOCKETS:
            self.D[b] = self.D[REST[b][3]]
        for k, q in cylinders().items():
            Da, Db = self.D[q['pa']], self.D[q['pb']]
            a, b = put(Da, q['a']), put(Db, q['b'])
            d0 = unit(q['b'] - q['a'])
            d = unit(b - a)
            for bone, Dp, o, e, w in ((q['barrel'], Da, q['a'], d0, d), (q['rod'], Db, q['b'], -d0, -d)):
                f = np.einsum('nij,j->ni', Dp[0], e)
                ax = np.cross(f, w)
                c = np.sum(f * w, 1)
                K = np.zeros((len(c), 3, 3))
                K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
                Rm = np.eye(3) + K + np.einsum('nij,njk->nik', K, K) / (1 + c)[:, None, None]
                R_ = np.einsum('nij,njk->nik', Rm, Dp[0])
                self.D[bone] = (R_, (a if bone == q['barrel'] else b) - R_ @ np.asarray(o))
            out[k] = np.linalg.norm(b - a, axis=1) / np.linalg.norm(q['b'] - q['a'])
        return out

    def curl(self, S, f):
        """the thumb closes last and stops on the first finger instead of driving through it"""
        return (.46 if S == 'L' else .62) if f == 'thumb' else 1.

    def set(self, b, parent, R, d=None):
        self.R[b] = R if R.shape[0] == self.c.n + 1 else np.repeat(R, self.c.n + 1, 0)
        self.d[b] = d
        if parent is not None or b == 'root':
            P = self.D[parent] if parent else (self.I, self.O)
            self.D[b] = delta(P, HEAD[b], self.R[b], d)


def keys(ob, pose, act=None):
    """write a pose to an action, one key per frame on every driven bone"""
    c = pose.c
    act = act or bpy.data.actions.new(c.name)
    slot = act.slots.new(id_type='OBJECT', name=ob.name) if not len(act.slots) else act.slots[0]
    lay = act.layers.new('Layer') if not len(act.layers) else act.layers[0]
    st = lay.strips.new(type='KEYFRAME') if not len(lay.strips) else lay.strips[0]
    bag = st.channelbag(slot, ensure=True)
    n = c.n + 1
    fr = np.arange(n, dtype=np.float32)
    inter = np.full(n, 1, np.int32)          # LINEAR: every frame is a key

    def curve(path, idx, v, group, scalar=False):
        fc = bag.fcurves.find(path, index=idx) or (bag.fcurves.new(path) if scalar else bag.fcurves.new(path, index=idx, group_name=group))
        fc.keyframe_points.clear()
        fc.keyframe_points.add(n)
        co = np.empty(n * 2, np.float32)
        co[0::2], co[1::2] = fr, v
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', inter)
        fc.update()
    for S in 'LR':                       # these two follow the leg by constraint in the rig; clips key them outright
        for b, p in ((f'kneecap_{S}', f'thigh_{S}'), (f'skirt_{S}', 'pelvis')):
            pose.R[b] = np.einsum('nji,njk->nik', pose.D[p][0], pose.D[b][0])
            pose.d[b] = None
            con = ob.pose.bones[b].constraints[0].name
            curve(f'pose.bones["{b}"].constraints["{con}"].influence', 0, np.zeros(n), b, True)
    for b, R in pose.R.items():
        pb = ob.pose.bones.get(b)
        if pb is None:
            continue
        Rb = np.array(pb.bone.matrix_local.to_3x3())
        q = quat(np.einsum('ji,njk,kl->nil', Rb, R, Rb))
        for k in range(4):
            curve(f'pose.bones["{b}"].rotation_quaternion', k, q[:, k], b)
        d = pose.d.get(b)
        if d is not None:
            l = np.broadcast_to(d, (n, 3)) @ Rb
            for k in range(3):
                curve(f'pose.bones["{b}"].location', k, l[:, k], b)
    act.use_fake_user = True
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, c.n
    act.use_cyclic = bool(c.loop)
    return act


def use(ob, act):
    ob.animation_data_create()
    ob.animation_data.action = act
    if act is not None:
        ob.animation_data.action_slot = act.slots[0]


def game_keys(ob, pose, name=None, loc=None):
    """bake a solved pose onto the game skeleton: plain rotation and location keys on every bone, nothing left to evaluate"""
    c = pose.c
    n = c.n + 1
    act = bpy.data.actions.new(name or c.name)
    slot = act.slots.new(id_type='OBJECT', name=ob.name)
    bag = act.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
    fr = np.arange(n, dtype=np.float32)
    inter = np.full(n, 1, np.int32)

    def curve(path, idx, v, group):
        fc = bag.fcurves.new(path, index=idx, group_name=group)
        fc.keyframe_points.add(n)
        co = np.empty(n * 2, np.float32)
        co[0::2], co[1::2] = fr, v
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', inter)
        fc.update()
    I = (np.repeat(np.eye(3)[None], n, 0), np.zeros((n, 3)))
    for pb in ob.pose.bones:
        b = pb.name
        par = REST[b][3]
        Db, Dp = pose.D[b], (pose.D[par] if par else I)
        Rw = np.einsum('nji,njk->nik', Dp[0], Db[0])
        h = HEAD[b]
        d = np.einsum('nji,nj->ni', Dp[0], Db[0] @ h + Db[1] - Dp[1]) - h
        Rb = np.array(pb.bone.matrix_local.to_3x3())
        q = quat(np.einsum('ji,njk,kl->nil', Rb, Rw, Rb))
        for k in range(4):
            curve(f'pose.bones["{b}"].rotation_quaternion', k, q[:, k], b)
        if (b in loc) if loc is not None else (np.abs(d).max() > 2e-5):
            l = d @ Rb
            for k in range(3):
                curve(f'pose.bones["{b}"].location', k, l[:, k], b)
    act.use_fake_user = True
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, c.n
    act.use_cyclic = bool(c.loop)
    return act


def moved_bones(pose, tol=2e-5):
    """bones a pose slides along as well as turns: every clip of a set must key these, or one clip leaves them where the last one put them"""
    out = set()
    n = pose.c.n + 1
    I = (np.repeat(np.eye(3)[None], n, 0), np.zeros((n, 3)))
    for b in pose.D:
        if b not in REST:
            continue
        par = REST[b][3]
        Db, Dp = pose.D[b], (pose.D[par] if par else I)
        h = HEAD[b]
        d = np.einsum('nji,nj->ni', Dp[0], Db[0] @ h + Db[1] - Dp[1]) - h
        if np.abs(d).max() > tol:
            out.add(b)
    return out
