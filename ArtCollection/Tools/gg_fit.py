"""ram design against the real motion of all clips: gg_fit.py knee | ach | tri | strokes"""
import numpy as np, sys, pickle, os
import gg_rig as RG, rigkit as rk, gg_clips as CL
from gg_common import *
CLD = rk.cloud_cache('gg')[0]
F = 'gg_legmotion.pkl'
if not os.path.exists(F) or os.path.getmtime(F) < os.path.getmtime('gg_clips.py'):
    D = {}
    for nm, fn in CL.CLIPS.items():
        p = RG.finish(fn(), CLD)
        for b in p.D:
            if not b.startswith('hyd_'):
                D.setdefault(b, [[], []])
                D[b][0].append(p.D[b][0].astype(np.float32)); D[b][1].append(p.D[b][1].astype(np.float32))
    D = {b: (np.concatenate(v[0]), np.concatenate(v[1])) for b, v in D.items()}
    pickle.dump(D, open(F, 'wb'))
D = pickle.load(open(F, 'rb'))
D = {b: (v[0].astype(float), v[1].astype(float)) for b, v in D.items()}
MIR = v3(-1, 1, 1)
put = lambda b, x: np.einsum('nij,j->ni', D[b][0], x) + D[b][1]
th = lambda a, f=0., o=0.: HIP + TH * a + TF * f + X * o
sh = lambda a, f=0., o=0.: KNE + SH * a + SF * f + X * o
NF = unit(np.cross(X, FT))                       # in the leg's plane, square to the foot, pointing back and down
ft = lambda a, f=0., o=0.: ANK + FT * a + NF * f + X * o


def seg_dist(P, A, B, r_skip=0.):
    """distance from points P[n] to segments A[n]-B[n], ignoring the first and last r_skip metres"""
    d = B - A
    L = np.linalg.norm(d, axis=1)
    u = d / L[:, None]
    s = np.clip(np.einsum('ni,ni->n', P - A, u), r_skip, L - r_skip)
    return np.linalg.norm(P - A - u * s[:, None], axis=1)


def ev(ba, a, bb, b, r):
    """both legs: (rest length, shortest/rest, longest/rest, slack for one stage), and world mounts"""
    out, W_ = [], []
    for S, m in (('L', v3(1, 1, 1)), ('R', MIR)):
        A, B = put(ba + S, a * m), put(bb + S, b * m)
        d = np.linalg.norm(B - A, axis=1)
        out.append((d.min(), d.max())); W_.append((A, B))
    L = np.linalg.norm(b - a)
    k0, k1 = min(o[0] for o in out) / L - .015, max(o[1] for o in out) / L + .015
    return L, k0, k1, (2 * k0 - k1) * L - 2.99 * r, W_


def axis_clear(ba, joint, W_, r):
    """least distance from the joint's pin (taken at the cylinder's own lateral station) to the cylinder between its eyes"""
    best = 9.
    for (S, m), (A, B) in zip((('L', v3(1, 1, 1)), ('R', MIR)), W_):
        J = put(ba + S, joint * m)
        ax = np.einsum('nij,j->ni', D[ba + S][0], (KAX if joint is KNE else X) * m)   # the pin's own direction
        mid = (A + B) / 2
        Jl = J + ax * np.einsum('ni,ni->n', mid - J, ax)[:, None]
        best = min(best, float(seg_dist(Jl, A, B, 2.4 * r).min()))
    return best


mode = sys.argv[1] if len(sys.argv) > 1 else 'knee'
if mode == 'knee':
    r = .09
    lat = KLAT
    res = []
    for sa in np.arange(.40, .76, .05):
        for ta in (-.10, -.05, 0, .05):
            for sb in np.arange(.35, .86, .05):
                for tb in (-.10, -.05, 0, .05):
                    a, b = th(sa, ta) + KAX * lat, sh(sb, tb) + KAX * lat
                    L, k0, k1, sl, W_ = ev('thigh_', a, 'shin_', b, r)
                    if sl < .05:
                        continue
                    # the shin's eye against the thigh's cheek band when the knee folds
                    eye = 9.
                    for (S, m), (A, B) in zip((('L', v3(1, 1, 1)), ('R', MIR)), W_):
                        eye = min(eye, float(seg_dist(B, put('thigh_' + S, (KNE + KAX * lat) * m), put('thigh_' + S, (HIP + KAX * lat) * m)).min()))
                    res.append((axis_clear('shin_', KNE, W_, r), sl, sa, ta, sb, tb, L, k0, k1, eye))
    res.sort(key=lambda t: -t[0])
    print(f'knee side ram at {lat} along the pin: {len(res)} mounts one stage can serve; best clearance from the knee pin first')
    for t in res[:10]:
        print(f'   clear {t[0]:.3f} slack {t[1]:+.3f} eye-thigh {t[9]:.2f}  thigh ({t[2]:.2f},{t[3]:+.2f}) shin ({t[4]:.2f},{t[5]:+.2f})  L {t[6]:.2f} range {t[7]:.3f}-{t[8]:.3f}')
    print('   mounts on the centre lines:')
    for t in [t for t in res if t[3] == 0 and t[5] == 0][:6]:
        print(f'   clear {t[0]:.3f} slack {t[1]:+.3f} eye-thigh {t[9]:.2f}  thigh ({t[2]:.2f},{t[3]:+.2f}) shin ({t[4]:.2f},{t[5]:+.2f})  L {t[6]:.2f} range {t[7]:.3f}-{t[8]:.3f}')
if mode == 'ach':
    r = .08
    res = []
    for sa in np.arange(.50, 1.01, .05):
        for ta in (-.34, -.38, -.42):                  # the eye stands clear of the shin's rear face
            for rb in (.50, .54, .58, .62, .66, .70):
                for kap in np.arange(-30, 31, 5.):
                    k = np.radians(kap)
                    a, b = sh(sa, ta), ANK - FT * rb * np.cos(k) + NF * rb * np.sin(k)
                    L, k0, k1, sl, W_ = ev('shin_', a, 'foot_', b, r)
                    if sl < .04:
                        continue
                    cl = axis_clear('foot_', ANK, W_, r)
                    # the upper eye against the thigh when the knee folds, and the horn tip above the ground
                    eye, low = 9., 9.
                    for (S, m), (A, B) in zip((('L', v3(1, 1, 1)), ('R', MIR)), W_):
                        H, K = put('thigh_' + S, HIP * m), put('thigh_' + S, KNE * m)
                        eye = min(eye, float(seg_dist(A, H, K).min()))
                        low = min(low, float(B[:, 2].min()))
                    res.append((cl, sl, eye, low, sa, ta, rb, kap, L, k0, k1))
    ok = [t for t in res if t[2] > .24 + .092 + .02 and t[3] > .20]
    print('   best eye-thigh distance of any mount: %.3f' % max(t[2] for t in res))
    for t in sorted([t for t in res if t[0] > .385 and t[3] > .20], key=lambda t: -t[2])[:14]:
        print(f'   eye-thigh {t[2]:.3f} clear {t[0]:.3f} slack {t[1]:+.3f} horn low {t[3]:.2f}  shin ({t[4]:.2f},{t[5]:+.2f}) horn {t[6]:.2f} at {t[7]:+.0f} deg  L {t[8]:.2f} range {t[9]:.3f}-{t[10]:.3f}')
    print(f'achilles ram: {len(res)} mounts one stage can serve, {len(ok)} of them clear the folded thigh and the ground')
    ok.sort(key=lambda t: -t[0])
    for t in ok[:10]:
        print(f'   clear {t[0]:.3f} slack {t[1]:+.3f} eye-thigh {t[2]:.3f} horn low {t[3]:.2f}  shin ({t[4]:.2f},{t[5]:+.2f}) horn {t[6]:.2f} at {t[7]:+.0f} deg  L {t[8]:.2f} range {t[9]:.3f}-{t[10]:.3f}')


def one(ba, a, bb, b, r):
    A, B = put(ba, a), put(bb, b)
    d = np.linalg.norm(B - A, axis=1)
    L = np.linalg.norm(b - a)
    k0, k1 = d.min() / L - .015, d.max() / L + .015
    return L, k0, k1, (2 * k0 - k1) * L - 2.99 * r, A, B


def pin_clear(bone, J, ax, A, B, r):
    Jw = put(bone, J)
    axw = np.einsum('nij,j->ni', D[bone][0], ax)
    mid = (A + B) / 2
    Jl = Jw + axw * np.einsum('ni,ni->n', mid - Jw, axw)[:, None]
    return float(seg_dist(Jl, A, B, 2.4 * r).min())


if mode == 'tri':
    r = .13
    res = []
    for sa in np.arange(.95, 1.26, .05):
        for ta in (.46, .52, .58, .64):
            for rb in (.50, .56, .62, .68, .74):
                for psi in np.arange(-10, 51, 5.):
                    k = np.radians(psi)
                    a, b = ga(sa, -ta), GE - FA * rb * np.cos(k) - TOPF * rb * np.sin(k)
                    L, k0, k1, sl, A, B = one('g_upper', a, 'g_fore', b, r)
                    if sl < .05:
                        continue
                    cl = pin_clear('g_fore', GE, EAX, A, B, r)
                    # the horn tip against the upper arm's own axis, and its height over the ground
                    tip = float(seg_dist(B, put('g_upper', GS), put('g_upper', GE)).min())
                    res.append((cl, sl, tip, float(B[:, 2].min()), sa, ta, rb, psi, L, k0, k1))
    print(f'triceps ram: {len(res)} mounts one stage can serve; best clearance from the elbow pin first')
    res = [t for t in res if t[2] > .42]
    print('   with the horn tip at least .42 from the upper arm:', len(res))
    res.sort(key=lambda t: -t[0])
    seen = set()
    for t in res:
        if (t[4], t[5], t[6]) in seen:
            continue
        seen.add((t[4], t[5], t[6]))
        if len(seen) > 14:
            break
        print(f'   clear {t[0]:.3f} slack {t[1]:+.3f} tip-arm {t[2]:.2f} tip low {t[3]:.2f}  arm ({t[4]:.2f},-{t[5]:.2f}) horn {t[6]:.2f} at {t[7]:.0f} deg  L {t[8]:.2f} range {t[9]:.3f}-{t[10]:.3f}')


if mode == 'strokes':
    print('STROKE = {')
    done = {}
    for nm, q in CYL.items():
        L, k0, k1, sl, A, B = one(q['pa'], q['a'], q['pb'], q['b'], q['r'])
        base = nm[:-2] if nm[-2:] in ('_L', '_R') else nm
        done.setdefault(base, []).append((k0, k1, sl, nm))
    for base, v in done.items():
        k0, k1 = min(t[0] for t in v), max(t[1] for t in v)
        q = CYL[v[0][3]]
        L = np.linalg.norm(q['b'] - q['a'])
        sl = (2 * k0 - k1) * L - 2.99 * q['r']
        for t in v:
            print(f"    '{t[3]}': ({np.floor(k0 * 100) / 100:.2f}, {np.ceil(k1 * 100) / 100:.2f}),   # slack {sl:+.3f} m" + ('  <-- one stage cannot' if sl < 0 else ''))
    print('}')


def yoke_motion():
    """the shoulder yoke turns about the boom's axis to follow the arm: its transforms over all frames, with the swing angle"""
    ax = unit(GS - J['gclav'])
    d0 = unit(UA - ax * (UA @ ax))
    Rc, tc = D['chest']
    Ru = D['g_upper'][0]
    u = np.einsum('nji,nj->ni', Rc, np.einsum('nij,j->ni', Ru, UA))          # the arm's direction in the chest's own space
    pr = u - np.outer(u @ ax, ax)
    phi = np.arctan2(np.einsum('ni,i->n', np.cross(np.broadcast_to(d0, pr.shape), pr), ax), pr @ d0)
    c, s_ = np.cos(phi)[:, None, None], np.sin(phi)[:, None, None]
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Rl = np.eye(3)[None] * c + s_ * K[None] + (1 - c) * np.outer(ax, ax)[None]
    Ry = np.einsum('nij,njk->nik', Rc, Rl)
    ty = np.einsum('nij,j->ni', Rc, GS) + tc - np.einsum('nij,j->ni', Ry, GS)
    return ax, d0, phi, (Ry, ty), u


if mode == 'sho':
    ax, d0, phi, Dy, u = yoke_motion()
    t0 = np.cross(ax, d0)
    D['g_yoke'] = Dy
    tilt = np.degrees(np.arccos(np.clip(u @ ax, -1, 1)))
    # twist: the arm's front, carried by the tilt alone, against where it really points (in the yoke's space)
    Ryu = np.einsum('nji,njk->nik', Dy[0], D['g_upper'][0])                   # arm relative to yoke
    uy = np.einsum('nij,j->ni', Ryu, UA)
    fy = np.einsum('nij,j->ni', Ryu, FRU)
    th0 = np.arccos(np.clip(UA @ ax, -1, 1)); th = np.radians(tilt)
    a = th - th0                                                             # tilt away from the boom axis, about t0
    c, s_ = np.cos(a), np.sin(a)
    K = np.array([[0, -t0[2], t0[1]], [t0[2], 0, -t0[0]], [-t0[1], t0[0], 0]])
    Rt = np.eye(3)[None] * c[:, None, None] + s_[:, None, None] * K[None] + (1 - c)[:, None, None] * np.outer(t0, t0)[None]
    f_ref = np.einsum('nij,j->ni', Rt, FRU)
    tw = np.degrees(np.arctan2(np.einsum('ni,ni->n', np.cross(f_ref, fy), uy), np.einsum('ni,ni->n', f_ref, fy)))
    print('yoke swing %.1f .. %.1f deg; arm against the boom axis %.1f .. %.1f (rest %.1f); twist in the yoke %.1f .. %.1f' % (np.degrees(phi).min(), np.degrees(phi).max(), tilt.min(), tilt.max(), np.degrees(th0), tw.min(), tw.max()))
    r = .11
    res = []
    for zy in (-.40, -.30, -.20):
        for Ry_ in (.72, .80):
            for beta in (25, 35, 45, 55):
                b_ = np.radians(beta)
                for s in np.arange(1.1, 1.75, .1):
                    for f in (.20, .28, .36):
                        for o in (-.36, -.28, -.20):
                            out = []
                            for e in (1, -1):
                                A_ = GS + ax * zy + (d0 * np.cos(b_) + e * t0 * np.sin(b_)) * Ry_
                                B_ = ga(s, e * f, o)
                                L, k0, k1, sl, Aw, Bw = one('g_yoke', A_, 'g_upper', B_, r)
                                # least distance of the ram from the ball's centre, and from the arm's axis below the collar
                                G = put('g_upper', GS)
                                clb = float(seg_dist(G, Aw, Bw).min())
                                out.append((L, k0, k1, sl, clb))
                            res.append((min(o_[3] for o_ in out), zy, Ry_, beta, s, f, o, out))
    res = [t for t in res if t[0] > .03 and min(o_[4] for o_ in t[7]) > .47 + r + .03]
    res.sort(key=lambda t: -t[0])
    print(f'{len(res)} V-strut layouts one stage can serve and that clear the ball')
    for t in res[:16]:
        print(f'   slack {t[0]:+.3f}  ring z {t[1]:+.2f} r {t[2]:.2f} at +-{t[3]} deg  arm ga({t[4]:.1f}, +-{t[5]:.2f}, {t[6]:+.2f})  ' + '  '.join(f'L {o_[0]:.2f} {o_[1]:.3f}-{o_[2]:.3f} ball {o_[4]:.2f}' for o_ in t[7]))
