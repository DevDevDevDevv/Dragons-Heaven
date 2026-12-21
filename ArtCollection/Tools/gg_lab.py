"""pose lab for Gallowglass: solve single poses without Blender and measure them"""
import numpy as np, sys
from mkanim import Clip
import gg_rig as RG, rigkit as rk
from gg_common import *
import gg_rig as RG
from gg_clips import STAND
CL = np.load('gg_clouds.npy', allow_pickle=True).item()


def pose(**ch):
    c = Clip('lab', 1)
    for k, v in STAND.items():
        c[k] = c[k] + v
    for k, v in ch.items():
        c[k] = c[k] + v
    return c, RG.solve(c)


def low(p, bones):
    return min(float((CL[b] @ p.D[b][0][0].T + p.D[b][1][0])[:, 2].min()) for b in bones)


def box(p, b):
    Q = CL[b] @ p.D[b][0][0].T + p.D[b][1][0]
    return Q.min(0).round(2), Q.max(0).round(2)


def vec(p, b, d):
    return p.D[b][0][0] @ np.asarray(d, float)


def pt(p, b, x):
    return rk.put(p.D[b], np.asarray(x, float))[0]


def solve1(f, x0, lo, hi, n=40):
    """bisection for f(x) = 0 on lo..hi (f must change sign)"""
    a, b = lo, hi
    fa = f(a)
    for i in range(n):
        m = (a + b) / 2
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def fit(f, x, step, it=60):
    """coordinate descent that minimises f over the list x"""
    x = list(x)
    best = f(x)
    st = list(step)
    for k in range(it):
        for i in range(len(x)):
            for s in (st[i], -st[i]):
                y = list(x); y[i] += s
                v = f(y)
                if v < best:
                    best, x = v, y
                    break
            else:
                st[i] *= .6
    return x, best


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'siege':
        for gy in (.0, .3, .6, .9):
            for pz in (0., -.4, -.8):
                c, p = pose(gf_y=gy, pz=pz, pav=.95)
                fa = vec(p, 'g_fore', FA)
                print(f'gf_y {gy:+.1f} pz {pz:+.1f}: pavise low {low(p, ["pavise"]):+.2f}  forearm tilt {np.degrees(np.arccos(-fa[2])):5.1f} deg  reach {p.reach["G"][0]:.3f}  fist y {pt(p, "claw_in_b", RG.P0)[1]:+.2f}  elbow {pt(p, "g_fore", GE).round(2)}')
    if what == 'bom':
        def err(x):
            c, p = pose(g_fk=1, g_sw=x[0], g_ab=x[1], g_tw=x[2], g_el=x[3], **BODY)
            fa, top = vec(p, 'g_fore', FA), vec(p, 'g_fore', TOPF)
            return np.sum((fa - AIM) ** 2) + .3 * (top[0]) ** 2 + .0004 * (x[1] ** 2 + x[2] ** 2) * .02
        for nm, BODY, AIM in (('level', dict(), unit(v3(0, -1, .03))), ('up12', dict(), unit(v3(0, -1, .21))), ('leanback', dict(w_pitch=-6, px=.3, py=.2), unit(v3(0, -1, .03)))):
            x, e = fit(err, [50, 0, 0, 10], [8, 4, 4, 8])
            c, p = pose(g_fk=1, g_sw=x[0], g_ab=x[1], g_tw=x[2], g_el=x[3], **BODY)
            print(nm, 'sw ab tw el', np.round(x, 1), 'err', round(e, 5), 'FA', vec(p, 'g_fore', FA).round(3), 'TOP', vec(p, 'g_fore', TOPF).round(3), 'muzzle', pt(p, 'bombard', BOM1).round(2), 'wrist', pt(p, 'g_fore', GW).round(2), 'elbow', pt(p, 'g_fore', GE).round(2))
    if what == 'siege2':
        for gx in (0., .6, 1.2):
            for gy in (-.2, .4, 1.0):
                for pz, wr, wy in ((0, 0, 0), (.25, 4, 0), (.25, 4, 10), (0, 0, 10)):
                    for clb in (0, 25):
                        c, p = pose(gf_y=gy, gf_x=gx, pz=pz, w_roll=wr, w_yaw=wy, pav=.95, cl_b=clb)
                        fa = vec(p, 'g_fore', FA)
                        lo, hi = box(p, 'pavise')
                        print(f'gx {gx:+.1f} gy {gy:+.1f} pz {pz:+.2f} roll {wr} yaw {wy:2d} clb {clb:2d}: pav low {lo[2]:+.2f} top {hi[2]:.2f} x {lo[0]:+.2f}..{hi[0]:+.2f} y {lo[1]:+.2f}..{hi[1]:+.2f}  tilt {np.degrees(np.arccos(-fa[2])):4.1f}  reach {p.reach["G"][0]:.3f}')
    if what == 'keys':
        # siege: how far must the machine rise on its arm for the shield to bite
        base = dict(gf_x=.9, gf_y=.5, pyaw=10, w_yaw=6, w_roll=4, cl_b=-14, pav=.95, w_pitch=-2)
        pz = solve1(lambda z: low(pose(pz=z, **base)[1], ['pavise']) + .05, 0, -.3, .6)
        c, p = pose(pz=pz, **base)
        print('SIEGE pz', round(pz, 3), 'pav box', box(p, 'pavise'), 'reach', p.reach['G'][0].round(3), {k: p.reach[k][0].round(3) for k in 'LR'}, 'tilt', np.degrees(np.arccos(-vec(p, 'g_fore', FA)[2])).round(1))
        print('   strokes', {k: round(float(v[0]), 3) for k, v in p.stroke.items() if abs(v[0] - 1) > .12})
        # bombard: forearm level and pointing ahead while the body leans away from the weight
        BODY = dict(w_pitch=-5, px=.30, py=.18, w_roll=3, pz=-.10)
        def err(x):
            c, p = pose(g_fk=1, g_sw=x[0], g_ab=x[1], g_tw=x[2], g_el=x[3], **BODY)
            fa, top = vec(p, 'g_fore', FA), vec(p, 'g_fore', TOPF)
            return np.sum((fa - unit(v3(0, -1, .035))) ** 2) + .3 * top[0] ** 2
        x, e = fit(err, [54, 3, 0, 4], [8, 4, 4, 8])
        c, p = pose(g_fk=1, g_sw=x[0], g_ab=x[1], g_tw=x[2], g_el=x[3], g_wp=-75, **BODY)
        print('AIM sw ab tw el', np.round(x, 1), 'muzzle', pt(p, 'bombard', BOM1).round(2), 'hand box', box(p, 'g_hand'), 'low', round(low(p, ['g_hand', 'claw_in_b', 'claw_out_b', 'thumb_b', 'pavise']), 2))
        print('   strokes', {k: round(float(v[0]), 3) for k, v in p.stroke.items() if abs(v[0] - 1) > .12})
        for nm, q in (('WINDUP', dict(g_sw=100, g_el=15, g_ab=6, w_pitch=-9, px=.3, py=.2)), ('STRIKE', dict(g_sw=42, g_el=-22, g_ab=2, w_pitch=12, px=.2, py=-.25, pz=-.25)), ('GROUND', dict(g_sw=30, g_el=-36, g_ab=2, w_pitch=14, px=.2, py=-.25, pz=-.3))):
            c, p = pose(g_fk=1, **q)
            print(nm, 'knuckle', pt(p, 'g_hand', GK).round(2), 'ram tip', pt(p, 'g_ram', RAM1).round(2), 'hand low', round(low(p, ['g_hand', 'claw_in_b', 'claw_out_b', 'thumb_b', 'pavise', 'bombard']), 2), 'pav box', box(p, 'pavise'))
            print('   strokes', {k: round(float(v[0]), 3) for k, v in p.stroke.items() if abs(v[0] - 1) > .12})
        # down: belly on the ground
        for nm, q in (('DOWN', dict(Lk_out=.5, Rk_out=.5, w_pitch=6)), ('DOWN wide', dict(Lf_x=.35, Rf_x=-.35, Lk_out=.9, Rk_out=.9, w_pitch=6, Lf_yaw=14, Rf_yaw=-14))):
            pz = solve1(lambda z: low(pose(pz=z, **q)[1], ['pelvis']) - .03, 0, -3.2, 0)
            c, p = pose(pz=pz, **q)
            print(nm, 'pz', round(pz, 3), 'reach', {k: p.reach[k][0].round(3) for k in 'LRG'}, 'knee L', pt(p, 'shin_L', KNE).round(2), 'low tassets', round(low(p, ['tasset_L', 'tasset_R']), 2), 'thigh', round(low(p, ['thigh_L']), 2), 'shin', round(low(p, ['shin_L']), 2), 'organ', round(low(p, ['organ']), 2))
            print('   strokes', {k: round(float(v[0]), 3) for k, v in p.stroke.items() if abs(v[0] - 1) > .12})
    def world(p, b):
        return CL[b] @ p.D[b][0][0].T + p.D[b][1][0]

    def ray_clear(p, bones, o, d, r0=0.):
        """smallest distance from the ray o + t d (t > 0) to the clouds of these bones"""
        best = 9
        for b in bones:
            Q = world(p, b) - o
            t = Q @ d
            m = t > r0
            if m.any():
                best = min(best, float(np.linalg.norm(Q[m] - np.outer(t[m], d), axis=1).min()))
        return best

    HAND = ['g_hand', 'claw_in_a', 'claw_in_b', 'claw_out_a', 'claw_out_b', 'thumb_a', 'thumb_b', 'g_ram']
    if what == 'keys2':
        for gy in (.3, .6, .9):
            for pz in (-.1, 0., .1, .2):
                c, p = pose(gf_x=.9, gf_y=gy, pyaw=8, w_yaw=5, w_roll=3, cl_b=-18, pav=.95, pz=pz)
                lo, hi = box(p, 'pavise')
                print(f'SIEGE gy {gy} pz {pz:+.1f}: pav low {lo[2]:+.2f} x {lo[0]:.2f}..{hi[0]:.2f} y {lo[1]:.2f}..{hi[1]:.2f} hand low {low(p, HAND):+.2f} reach {p.reach["G"][0]:.3f} tilt {np.degrees(np.arccos(-vec(p, "g_fore", FA)[2])):.1f}', {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
        BODY = dict(w_pitch=-5, px=.30, py=.18, w_roll=3, pz=-.10)
        for wp, wy in ((0, 0), (-30, 0), (-50, 0), (-75, 0), (0, 30), (0, 45), (0, -30), (30, 0), (50, 0), (-35, 25)):
            c, p = pose(g_fk=1, g_sw=54.6, g_ab=.3, g_tw=2.8, g_el=1.5, g_wp=wp, g_wy=wy, **BODY)
            o, d = pt(p, 'bombard', BOM1), vec(p, 'bombard', FA)
            print(f'AIM wp {wp} wy {wy}: muzzle ray clears hand by {ray_clear(p, HAND, o, d):.2f}, pavise by {ray_clear(p, ["pavise"], o, d):.2f}; hand box', box(p, 'g_hand'), 'gwri', round(float(p.stroke['gwri'][0]), 3))
        for nm, q in (('WINDUP', dict(g_sw=86, g_el=18, g_ab=6, w_pitch=-9, px=.3, py=.2)), ('STRIKE a', dict(g_sw=50, g_el=-14, g_ab=2, w_pitch=9, px=.2, py=-.2, pz=-.2)), ('STRIKE b', dict(g_sw=56, g_el=-22, g_ab=2, w_pitch=9, px=.2, py=-.2, pz=-.2)),
                      ('STRIKE c', dict(g_sw=46, g_el=-6, g_ab=2, w_pitch=9, px=.2, py=-.2, pz=-.2))):
            c, p = pose(g_fk=1, **q)
            print(nm, 'knuckle', pt(p, 'g_hand', GK).round(2), 'ram tip', pt(p, 'g_ram', RAM1).round(2), 'dir', vec(p, 'g_hand', HA).round(2), 'hand low', round(low(p, HAND + ['pavise', 'bombard']), 2), {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
        for nm, q in (('DOWN', dict(pz=-1.5, py=.6, Lf_hl=25, Rf_hl=25, Lk_out=.4, Rk_out=.4, w_pitch=-12, ppitch=-8, gf_y=.9, gf_x=-.5, w_roll=8)),
                      ('DEAD', dict(pz=-1.25, py=.15, px=.35, Lf_hl=10, Rf_hl=18, Lk_out=.6, Rk_out=.3, w_pitch=10, proll=7, w_roll=7, pyaw=-6, gf_y=.5, pav=.95, n_pitch=26, cl_b=-16))):
            c, p = pose(**q)
            print(nm, 'reach', {k: p.reach[k][0].round(3) for k in 'LRG'}, 'low', {b: round(low(p, [b]), 2) for b in ('pelvis', 'tasset_L', 'tasset_R', 'organ', 'pavise', 'heel_L', 'thigh_L', 'chest', 'head')}, {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
    if what == 'keys3':
        base = dict(gf_x=.78, gf_y=1.05, pyaw=8, w_yaw=5, w_roll=3, cl_b=-18)
        pv = solve1(lambda v: low(pose(pav=v, **base)[1], ['pavise']) + .05, 0, 0., .95)
        c, p = pose(pav=pv, **base)
        print('SIEGE pav', round(pv, 3), 'low', round(low(p, ['pavise']), 3), 'box', box(p, 'pavise'), 'hand low', round(low(p, HAND), 2))
        dead = dict(pz=-.95, px=.25, py=.15, Lf_hl=10, Rf_hl=16, Lk_out=.5, Rk_out=.3, w_pitch=10, proll=7, w_roll=7, pyaw=-6, cl_b=-12)
        pv = solve1(lambda v: low(pose(pav=v, **dead)[1], ['pavise']) + .05, 0, 0., .95)
        c, p = pose(pav=pv, **dead)
        print('DEAD pav', round(pv, 3), 'low', round(low(p, ['pavise']), 3), 'reach', {k: p.reach[k][0].round(3) for k in 'LRG'}, 'low', {b: round(low(p, [b]), 2) for b in ('pelvis', 'tasset_L', 'tasset_R', 'organ', 'heel_L', 'heel_R', 'thigh_L', 'chest', 'head')}, {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
        down = dict(pz=-1.15, py=.45, Lf_hl=18, Rf_hl=18, Lk_out=.4, Rk_out=.4, w_pitch=-14, ppitch=-7, gf_y=1.5, gf_x=-.5, w_roll=7, cl_b=-10)
        c, p = pose(**down)
        print('DOWN reach', {k: p.reach[k][0].round(3) for k in 'LRG'}, 'low', {b: round(low(p, [b]), 2) for b in ('pelvis', 'tasset_L', 'organ', 'heel_L', 'thigh_L', 'chest', 'pavise')}, {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
        BODY = dict(w_pitch=-5, px=.30, py=.18, w_roll=3, pz=-.10)
        c, p = pose(g_fk=1, g_sw=54.6, g_ab=.3, g_tw=2.8, g_el=1.5, g_wp=-40, g_wy=30, **BODY)
        o, d = pt(p, 'bombard', BOM1), vec(p, 'bombard', FA)
        print(f'AIM: muzzle ray clears hand by {ray_clear(p, HAND, o, d):.2f}, gwri', round(float(p.stroke['gwri'][0]), 3), 'muzzle', o.round(2), 'dir', d.round(3))
        c, p = pose(g_fk=1, g_sw=80, g_el=18, g_ab=6, w_pitch=-9, px=.3, py=.2, w_yaw=-6)
        print('WINDUP knuckle', pt(p, 'g_hand', GK).round(2), {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
        c, p = pose(g_fk=1, g_sw=52, g_el=-6, g_ab=2, w_pitch=9, px=.2, py=-.2, pz=-.2, w_yaw=6)
        print('STRIKE knuckle', pt(p, 'g_hand', GK).round(2), 'ram tip', pt(p, 'g_ram', RAM1).round(2), {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
        for nm, q in (('a_sh+15', dict(a_sh=15)), ('a_sh-15', dict(a_sh=-15)), ('a_el-25', dict(a_el=-25)), ('a_el+25', dict(a_el=25))):
            c, p = pose(**q)
            print(nm, 'gun pivot', pt(p, 'a_gun', AWR).round(2), 'elbow', pt(p, 'a_elbow', AEL).round(2))
        c, p = pose()
        print('rest gun pivot', pt(p, 'a_gun', AWR).round(2), 'elbow', pt(p, 'a_elbow', AEL).round(2), 'clamp jaw', pt(p, 'c_hand', CWR).round(2))
        for nm, q in (('c_sw20', dict(c_sw=20)), ('c_ab20', dict(c_ab=20)), ('c_el30', dict(c_el=30)), ('c_wp30', dict(c_wp=30))):
            c, p = pose(**q)
            print(nm, 'clamp wrist', pt(p, 'c_hand', CWR).round(2), 'jaw', pt(p, 'c_hand', JAW if 'JAW' in globals() else CWR).round(2))
    def gap(p, A, B, n=900):
        """smallest distance between two groups of bones (clouds thinned to n points each)"""
        r = np.random.default_rng(1)
        PA = np.concatenate([world(p, b) for b in A]); PB = np.concatenate([world(p, b) for b in B])
        PA = PA[r.choice(len(PA), min(n, len(PA)), False)]; PB = PB[r.choice(len(PB), min(n, len(PB)), False)]
        d = np.linalg.norm(PA[:, None] - PB[None], axis=2)
        return float(d.min())

    RLEG = ['thigh_R', 'shin_R', 'foot_R', 'hoof_in_R', 'hoof_out_R', 'tasset_R']
    if what == 'siege3':
        for gx, gy, pz, yaw in ((.6, -.1, .15, 8), (.8, -.1, .15, 8), (.8, .1, .15, 8), (.8, .1, .10, 12), (1.0, 0., .15, 10), (.8, -.3, .2, 8), (.6, .2, .1, 8)):
            base = dict(gf_x=gx, gf_y=gy, pyaw=yaw, w_yaw=5, w_roll=3, cl_b=-18, pz=pz)
            if low(pose(pav=.95, **base)[1], ['pavise']) > -.05:
                print(gx, gy, pz, yaw, 'cannot reach the ground: low', round(low(pose(pav=.95, **base)[1], ['pavise']), 2)); continue
            pv = solve1(lambda v: low(pose(pav=v, **base)[1], ['pavise']) + .05, 0, 0., .95)
            c, p = pose(pav=pv, **base)
            print(f'gx {gx} gy {gy} pz {pz} yaw {yaw}: pav {pv:.3f} box', box(p, 'pavise'), 'gap to right leg', round(gap(p, ['pavise'], RLEG), 2), 'fist-leg', round(gap(p, HAND, RLEG), 2), 'reach', p.reach['G'][0].round(3), 'tilt', np.degrees(np.arccos(-vec(p, 'g_fore', FA)[2])).round(1),
                  {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
    if what == 'siege4':
        for gx, gy, pz, yaw, rfy, rfx in ((.8, -.1, .15, 8, .5, 0), (.8, -.1, .15, 8, .7, 0), (.8, -.3, .15, 12, .6, 0), (.5, -.1, .15, 8, .6, 0), (.8, -.1, .15, 8, .6, .25), (1.0, -.2, .15, 12, .7, .2), (.3, 0, .12, 6, 0, 0), (.3, 0, .12, 6, .4, 0)):
            base = dict(gf_x=gx, gf_y=gy, pyaw=yaw, w_yaw=5, w_roll=3, cl_b=-18, pz=pz, Rf_y=rfy, Rf_x=rfx, Rf_yaw=-yaw * .6)
            if low(pose(pav=.95, **base)[1], ['pavise']) > -.05:
                print(gx, gy, pz, yaw, rfy, 'cannot reach the ground: low', round(low(pose(pav=.95, **base)[1], ['pavise']), 2)); continue
            pv = solve1(lambda v: low(pose(pav=v, **base)[1], ['pavise']) + .05, 0, 0., .95)
            c, p = pose(pav=pv, **base)
            print(f'gx {gx} gy {gy} pz {pz} yaw {yaw} Rf_y {rfy} Rf_x {rfx}: pav {pv:.3f} box', box(p, 'pavise'), 'gap to right leg', round(gap(p, ['pavise'], RLEG, 2500), 2), 'fist-leg', round(gap(p, HAND, RLEG), 2), 'reach', {k: p.reach[k][0].round(3) for k in 'LRG'},
                  {k: round(float(v[0]), 2) for k, v in p.stroke.items() if abs(v[0] - 1) > .2})
