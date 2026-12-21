"""Gallowglass skeleton and pose solver.

Channels a clip may write (all default to 0; angles in degrees, lengths in metres):
  root_x root_y root_z root_yaw | px py pz ppitch proll pyaw | w_pitch w_roll w_yaw | n_yaw n_pitch h_yaw h_pitch h_roll
  feet  Lf_x Lf_y Lf_z Lf_yaw Lf_pitch Lf_roll Lf_hl (heel lift) Lf_toe Lf_splay Lk_out   (same with R)
  fist  gf_x gf_y gf_z gf_yaw gf_pitch gf_roll (the pads' frame) cl_a cl_b (claws: + opens; planted, they rock the hand over the pads)
        cl_in cl_out (one runner's extra opening) th_a th_b (front claw) ram pav bom gp_x gp_y gp_z (elbow pole)
  free arm  g_fk (0 planted .. 1 carried) g_sw g_ab g_tw g_el g_wp g_wy g_wr
  gun arm   a_yaw a_sh a_el a_pan a_tilt a_rec | clamp  c_sw c_ab c_tw c_el c_wp c_wr c_open
  cap organ tasL tasR settle
"""
from gg_common import *
from gg_legs import HOOF, HTIP, SPUR0, SPUR1
from gg_left import A1, A2, E1, E2, JAW, CN
import rigkit as rk
from rigkit import rx, ry, rz, raxis, delta, put, col, compose, inverse, rot_about

TAS = {1: v3(1.02, .12, 3.90), -1: v3(-1.02, .12, 3.90)}
CAPH = STACK1 + v3(0, .26, .02)
EH = AEL + v3(0, 0, -.16)
F0 = {1: v3(BALL[0], -.80, 0), -1: v3(-BALL[0], -.80, 0)}          # where a foot's frame sits: under the hooves
P0 = v3(GK[0], -1.38, 0)                                            # where the fist's frame sits: between the runner pads
PIPC = GK + v3(0, -.38, -.40)
SIDES = ((1, 'L'), (-1, 'R'))


def bone_list():
    B = []

    def b(n, h, t, p, x=X, d=True):
        B.append((n, v3(*h), v3(*t), p, v3(*x), d))
    b('root', (0, 0, 0), (0, .8, 0), None)
    b('pelvis', J['pelvis'], J['pelvis'] + v3(0, 0, .4), 'root')
    b('spine_1', J['spine_1'], J['spine_2'], 'pelvis')
    b('spine_2', J['spine_2'], J['chest'], 'spine_1')
    b('chest', J['chest'], J['chest_end'], 'spine_2')
    b('neck', J['neck'], J['head'], 'chest')
    b('head', J['head'], J['head_end'], 'neck')
    b('stack_cap', CAPH, CAPH + v3(0, -.3, 0), 'chest')
    b('lantern', HOOK, HOOK - Z * .5, 'chest')
    b('organ', ORG, ORG + OD * .8, 'chest')
    for s, S in SIDES:
        m = v3(s, 1, 1)
        b('tasset_' + S, TAS[s], TAS[s] + v3(s * .3, -.3, -.8), 'pelvis')
        b('thigh_' + S, HIP * m, KNE * m, 'pelvis')
        b('shin_' + S, KNE * m, ANK * m, 'thigh_' + S)
        b('foot_' + S, ANK * m, BALL * m, 'shin_' + S)
        for k in ('in', 'out'):
            b(f'hoof_{k}_{S}', HOOF[k] * m, HTIP[k] * m, 'foot_' + S)
        b('heel_' + S, SPUR0 * m, SPUR1 * m, 'foot_' + S)
    b('g_yoke', GS + BAX * YZ, GS + BAX * (YZ + .3), 'chest', YT)
    b('g_upper', GS, GE, 'chest', EAX)
    b('g_fore', GE, GW, 'g_upper', EAX)
    b('g_hand', GW, GK, 'g_fore')
    for k in ('in', 'out'):
        b(f'claw_{k}_a', KN[k], PIP[k], 'g_hand')
        b(f'claw_{k}_b', PIP[k], TIP[k], f'claw_{k}_a')
    b('thumb_a', TH0, TH1, 'g_hand')
    b('thumb_b', TH1, TH2, 'thumb_a')
    b('g_ram', RAM1 - HA * .6, RAM1, 'g_hand')
    b('pavise', PAV0, PAV0 + FA * .6, 'g_fore')
    b('bombard', BOM0, BOM0 + FA * .6, 'g_fore')
    b('a_base', ASH + Z * .19, ASH + Z * .45, 'chest')
    b('a_upper', A1, E1, 'a_base', AN)
    b('a_upper2', A2, E2, 'a_base', AN)
    b('a_elbow', AEL, AEL + AD, 'a_upper', AN)
    b('a_fore', EH, AWR, 'a_elbow')
    b('a_gun', AWR, AWR + GUNF * .5, 'a_fore')
    b('a_barrel', GUNO + GUNF * .7, GUNO + GUNF * 1.3, 'a_gun')
    b('c_upper', CSH, CEL, 'chest', CAX)
    b('c_fore', CEL, CWR, 'c_upper', CAX)
    b('c_hand', CWR, JAW, 'c_fore', CAX)
    b('jaw_a', JAW, JAW + CF * .6 + CN * .1, 'c_hand', CAX)
    b('jaw_b', JAW, JAW + CF * .6 - CN * .1, 'c_hand', CAX)
    for k, q in CYL.items():
        d = q['b'] - q['a']
        b(f'hyd_{k}_a', q['a'], q['a'] + d * .45, q['pa'], q['pin'])
        b(f'hyd_{k}_b', q['b'], q['b'] - d * .45, q['pb'], q['pin'])
    for k, (par, pos, d) in SOCK.items():
        b(k, pos, np.asarray(pos) + unit(d) * .3, par, d=False)
    return B


SKEL = rk.Skel(bone_list(), {k: dict(a=q['a'], pa=q['pa'], b=q['b'], pb=q['pb'], barrel=f'hyd_{k}_a', rod=f'hyd_{k}_b') for k, q in CYL.items()}, list(SOCK))
CONTACT = {'L': ('hoof_in_L', F0[1], 'Lf'), 'R': ('hoof_in_R', F0[-1], 'Rf'), 'G': ('claw_in_b', P0, 'gf')}     # support: (bone that stands on the ground, a point under it, its channels)


def planted(c, S):
    return 1. - np.clip(c['g_fk'], 0, 1) if S == 'G' else np.ones(c.n + 1)


def _spur(p, s, S):
    """the heel spur is sprung: it keeps its pad on the ground as far as its stops allow (it follows the foot up after 12 degrees)"""
    m = v3(s, 1, 1)
    D = p.D['foot_' + S]
    h, v0 = SPUR0 * m, (SPUR1 - SPUR0) * m
    Rz = D[0][:, 2, :]
    hz = put(D, h)[:, 2]
    A = Rz[:, 1] * v0[1] + Rz[:, 2] * v0[2]
    B = -Rz[:, 1] * v0[2] + Rz[:, 2] * v0[1]
    r = np.maximum(np.hypot(A, B), 1e-9)
    ph = np.arctan2(B, A)
    wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
    want = np.full(len(hz), SPUR1[2])
    for it in range(3):
        q = np.clip((want - hz - Rz[:, 0] * v0[0]) / r, -1, 1)
        t1, t2 = wrap(ph + np.arccos(q)), wrap(ph - np.arccos(q))
        th = np.clip(np.where(np.abs(t1) < np.abs(t2), t1, t2), np.radians(-12), np.radians(30))
        Rh = D[0] @ rx(np.degrees(th))
        cz = np.clip(Rh[:, 2, 2], -1, 1)
        want = .07 * cz + .205 * np.sqrt(1 - cz * cz) + .004            # the pad is a disc: tilted, its rim is what touches
    p.D['heel_' + S] = delta(D, h, rx(np.degrees(th)))


def solve(c):
    p = rk.Pose(SKEL, c)
    g = c.__getitem__
    I, O = p.I, p.O
    p.set('root', rz(g('root_yaw')), col(g('root_x'), g('root_y'), g('root_z')))
    p.set('pelvis', rz(g('pyaw')) @ rx(g('ppitch')) @ ry(g('proll')), col(g('px'), g('py'), g('pz')))
    for b, k in (('spine_1', .30), ('spine_2', .35), ('chest', .35)):
        p.set(b, rz(g('w_yaw') * k) @ rx(g('w_pitch') * k) @ ry(g('w_roll') * k))
    p.set('neck', rz(g('n_yaw') * .4) @ rx(g('n_pitch') * .5))
    p.set('head', rz(g('n_yaw') * .6 + g('h_yaw')) @ rx(g('n_pitch') * .5 + g('h_pitch')) @ ry(g('h_roll')))
    p.set('stack_cap', rx(-g('cap')))
    p.set('organ', rx(g('organ')))
    # the lantern hangs and swings
    A = rk.accel(put(p.D['chest'], HOOK), c.fps, c.loop)
    p.hang('lantern', rx(rk.pendulum(A[:, 1], c.fps, .62, .10, 60., c.loop, 34.)) @ ry(-rk.pendulum(A[:, 0], c.fps, .62, .10, 60., c.loop, 34.)), .92, 55.)
    Dr, Dp, Dc = p.D['root'], p.D['pelvis'], p.D['chest']
    p.reach = {}
    # ---- legs
    for s, S in SIDES:
        m = v3(s, 1, 1)
        DF = delta(Dr, F0[s], rz(g(S + 'f_yaw')) @ rx(g(S + 'f_pitch')) @ ry(g(S + 'f_roll')), col(g(S + 'f_x'), g(S + 'f_y'), g(S + 'f_z')))
        Dft = delta(DF, BALL * m, rx(g(S + 'f_hl')))
        for k, e in (('in', -1), ('out', 1)):
            p.D[f'hoof_{k}_{S}'] = delta(DF, HOOF[k] * m, rx(g(S + 'f_toe')) @ rz(s * e * g(S + 'f_splay')))
        Aw, Hw = put(Dft, ANK * m), put(Dp, HIP * m)
        yaw = g('root_yaw') + .5 * (g('pyaw') + g(S + 'f_yaw'))
        want = (Aw + Hw) / 2 + np.einsum('nij,nj->ni', rz(yaw), (KNE * m - (HIP + ANK) * m / 2) * 3 + col(s * g(S + 'k_out'), O[:, 0], O[:, 0]))
        K, r = p.leg('thigh_' + S, 'shin_' + S, Aw, want)
        p.reach[S] = r
        Rf = Dft[0]
        p.D['foot_' + S] = (Rf, put(p.D['shin_' + S], ANK * m) - Rf @ (ANK * m))
        _spur(p, s, S)
        hipx = p.local_angle('pelvis', 'thigh_' + S, 0)
        p.set('tasset_' + S, rx(hipx * .55) @ ry(-s * g('tas' + S)))
    # ---- great arm: planted on its pads, or carried
    DF = delta(Dr, P0, rz(g('gf_yaw')) @ rx(g('gf_pitch')) @ ry(g('gf_roll')), col(g('gf_x'), g('gf_y'), g('gf_z')))
    a, b = g('cl_a'), g('cl_b')
    Dh_p = compose(DF, inverse(compose(rot_about(GK, rx(-b)), rot_about(PIPC, rx(-a)))))
    Du_f = delta(Dc, GS, rx(-g('g_sw')) @ ry(g('g_ab')) @ raxis(UA, g('g_tw')))
    Df_f = delta(Du_f, GE, raxis(EAX, g('g_el')))
    Dh_f = delta(Df_f, GW, rx(-g('g_wp')) @ rz(g('g_wy')) @ raxis(HA, g('g_wr')))
    k = np.clip(g('g_fk'), 0, 1)[:, None]
    W = put(Dh_p, GW) * (1 - k) + put(Dh_f, GW) * k
    Pp = put(Dc, GE + v3(-.6, .9, 0)) + col(-g('gp_x'), g('gp_y'), g('gp_z'))
    Pw = Pp * (1 - k) + put(Du_f, GE) * k
    Rh = rk.blend_rot(Dh_p[0], Dh_f[0], k[:, 0])
    K, r = p.leg('g_upper', 'g_fore', W, Pw)
    p.reach['G'] = r
    # the yoke ring on the boom's end turns to follow the arm: the swing is its work, the two stay rams ride it
    u = np.einsum('nji,nj->ni', Dc[0], np.einsum('nij,j->ni', p.D['g_upper'][0], UA))
    pr = u - np.outer(u @ BAX, BAX)
    p.D['g_yoke'] = delta(Dc, GS, raxis(BAX, np.degrees(np.arctan2(np.cross(np.broadcast_to(YD, pr.shape), pr) @ BAX, pr @ YD))))
    Dh = (Rh, put(p.D['g_fore'], GW) - Rh @ GW)
    p.D['g_hand'] = Dh
    for kk in ('in', 'out'):
        Da = compose(Dh, rot_about(KN[kk], rx(-(b + g('cl_' + kk)))))
        p.D[f'claw_{kk}_a'] = Da
        p.D[f'claw_{kk}_b'] = compose(Da, rot_about(PIP[kk], rx(-(a + g('cl_' + kk)))))
    Dt = compose(Dh, rot_about(TH0, rx(-g('th_a'))))
    p.D['thumb_a'] = Dt
    p.D['thumb_b'] = compose(Dt, rot_about(TH1, rx(-g('th_b'))))
    p.D['g_ram'] = delta(Dh, RAM1, I, HA[None] * g('ram')[:, None])
    p.D['pavise'] = delta(p.D['g_fore'], PAV0, I, FA[None] * g('pav')[:, None])
    p.D['bombard'] = delta(p.D['g_fore'], BOM0, I, -FA[None] * g('bom')[:, None])
    # ---- gun on its balance arm; the gun itself is stabilised and holds its aim in the root's frame
    p.set('a_base', rz(g('a_yaw')))
    Rl = raxis(AN, g('a_sh'))
    p.set('a_upper', Rl)
    p.D['a_upper2'] = delta(p.D['a_base'], A2, Rl)
    Rb = p.D['a_base'][0]
    p.D['a_elbow'] = (Rb, put(p.D['a_upper'], E1) - Rb @ E1)
    p.D['a_fore'] = delta(p.D['a_elbow'], EH, rx(g('a_el')))
    Rg = Dr[0] @ rz(g('a_pan')) @ rx(-g('a_tilt'))
    p.D['a_gun'] = (Rg, put(p.D['a_fore'], AWR) - Rg @ AWR)
    p.D['a_barrel'] = delta(p.D['a_gun'], GUNO, I, -GUNF[None] * g('a_rec')[:, None])
    # ---- clamp arm
    p.set('c_upper', rx(-g('c_sw')) @ ry(-g('c_ab')) @ raxis(CU, g('c_tw')))
    p.set('c_fore', raxis(CAX, g('c_el')))
    p.set('c_hand', raxis(CAX, g('c_wp')) @ raxis(CF, g('c_wr')))
    p.set('jaw_a', raxis(CAX, g('c_open')))
    p.set('jaw_b', raxis(CAX, -g('c_open')))
    return p.finish()


def finish(c, clouds=None):
    """solve; where a clip asks to be settled, sink or lift the whole machine so that its lowest point meets the ground"""
    p = solve(c)
    if clouds is not None and np.abs(c['settle']).max() > 0:
        for it in range(2):
            z, who = rk.lowest(p, clouds)
            c['root_z'] = c['root_z'] - z * c['settle']
            p = solve(c)
    return p
