"""Thresher's clamp arm: short, square and very strong. It hangs under the left of the prow and holds what the sickle is to cut"""
from ts_common import *
from ts_legs import _plane
SHO, ELB, WRI = J['sho'], J['elb'], J['wri']


def upper(m):
    F = frame(SHO, (0, .12, 1), X)
    g = lathe([(.52, .46), (.54, .20), (.48, .10), (.40, .04), (.36, -.02), (.33, -.02), (.33, .10), (0, .10)], 30, F, 'frame')
    g.add(bolt_ring(F @ T(0, 0, .08) @ R('X', 180), .455, 12, .022))
    q = CYL['sho']['a']
    g.add(lug(q, EAX, (0, 0, 1), .105, .17, .045, .30))
    m.put('Arms.Shoulder_Socket', g, 'hull')
    g = ball(SHO, .33, -UA, 'bronze', 9, 26)
    g.add(lathe([(.22, .20), (.32, .25), (.32, .34), (.27, .40)], 22, frame(SHO, UA, UN), 'steel'))
    g.add(beam(ua(.28), ua(LUA - .22), (.23, .25), (.21, .23), x=EAX, nu=5, nv=20, mid=(.20, .23), cap=.03))
    g.add(clevis(ELB, EAX, -UA, .29, .36, .085, .56))
    g.add(bearing(frame(ELB, EAX, UA), .235, .60, 'bronze', 'frame', 10))
    for e in (-1, 1):
        g.add(lathe([(.26, 0), (.285, .02), (.285, .06), (.25, .08), (.20, .08), (.185, .05, 'dark'), (.10, .05), (.085, .09, 'steel'), (0, .095)], 26, frame(ELB + EAX * e * .30, EAX * e, UA), 'red' if e > 0 else 'ivory'))
    g.add(lug(CYL['sho']['b'], EAX, UN, .095, .16, .04, .16))
    g.add(lug(CYL['elb']['a'], EAX, -UN, .095, .155, .04, .16))
    for o, mt in ((-.27, 'hose'), (.27, 'hosered')):
        g.add(tube([ua(.10, .26, o * .8), ua(.50, .16, o * 1.05), ua(1.0, .12, o * 1.12), fa(.02, .32, o * 1.25), fa(.44, .20, o * 1.05)], .034, 8, mt, rib=.040, collars=[0, 1]))
    m.put('Arms.Upper_Arm', g, 'upperarm')
    A = Arch([ua(-.18, .40), ua(.18, .56), ua(.62, .52), ua(1.04, .38)], EAX, [.30, .46, .46, .30], [.24, .42, .42, .22], n=2.3, out=UN, amax=[76, 88, 88, 78])
    g = shell(A, .050, .14, .14, bead=.042, mat='red', label='clampshoulder', feats=[feat('hatch', .46, .5, .34, .34, .09), feat('groove', .46, .14, .34, .20, .07), feat('groove', .46, .86, .34, .20, .07)] + slots(.82, .5, 4, .08, .10, .030, 'v'))
    for u, v in ((.14, .22), (.14, .78), (.80, .14), (.80, .86), (.48, .04), (.48, .96)):
        g.add(bolt(A.frame(u, v, .002), .024))
    for v in (.20, .80):
        g.add(beam(ua(.50, .10, (v - .5) * .3), A.at(.5, v, -.06), (.05, .05), x=UA, nu=2, nv=8, cap=.01))
    m.put('Arms.Upper_Arm_Armor', g, 'upperarm')
    ram(m, CYL, 'sho', 'Arms.Ram_shoulder_barrel', 'Arms.Ram_shoulder_rod')


def fore(m):
    g = ring(.12, .27, -.16, .16, .02, 26, frame(ELB, EAX, FA), 'steel')
    g.add(beam(fa(.20), fa(LFA - .16), (.24, .26), (.20, .21), x=EAX, nu=5, nv=20, mid=(.21, .23), cap=.03))
    g.add(lug(CYL['elb']['b'], EAX, -FN, .095, .155, .04, .16))
    F = frame(WRI, HD_, HN_)
    P = []
    for i in range(4):
        z = -.20 + .055 * i
        P += [(.205, z, 'rubber'), (.245, z + .015, 'rubber'), (.245, z + .032, 'rubber'), (.205, z + .047, 'rubber')]
    g.add(lathe([(.19, -.24)] + P + [(.20, .03), (0, .03)], 24, F, 'frame'))
    m.put('Arms.Forearm', g, 'forearm')
    # a cuff open towards the machine, thick at the leading edge
    C = Loft([fa(.12), fa(.44), fa(.86), fa(LFA - .10)], [(.32, .34), (.42, .44), (.40, .40), (.31, .30)], 2.4, x=tuple(EAX), phase=.25)
    k = min(np.arange(8) / 8, key=lambda v: -float(np.dot(C.at(.5, v) - fa(.6), FN * .3 - v3(0, 0, .0) + EAX * .4)))
    S_ = Sub(C, (0, 1), (k - .30, k + .30))
    g = shell(S_, .050, .14, .10, bead=.042, mat='ivory', label='clampcuff', feats=[feat('hatch', .44, .34, .36, .40, .09), feat('groove', .44, .74, .40, .34, .09)] + slots(.84, .5, 5, .09, .12, .034, 'v'))
    for u in (.10, .90):
        for v in (.08, .5, .92):
            g.add(bolt(S_.frame(u, v, .002), .024))
    for v in (.2, .8):
        g.add(beam(fa(.60, .05), S_.at(.52, v, -.06), (.05, .05), x=FA, nu=2, nv=8, cap=.01))
    m.put('Arms.Forearm_Armor', g, 'forearm')
    ram(m, CYL, 'elb', 'Arms.Ram_elbow_barrel', 'Arms.Ram_elbow_rod')


def hand(m):
    F = frame(WRI, HD_, HN_)
    g = solid(Loft([hd(-.02), hd(.12), hd(.34), hd(.46)], [(.20, .20), (.27, .27), (.27, .30), (.20, .22)], 3.6, x=EAX), 7, 24, .03, 'frame')
    g.add(lathe([(.24, -.02), (.28, .0), (.28, .07), (.24, .09)], 26, F, 'steel'))
    g.add(bolt_ring(F @ T(0, 0, .07), .26, 12, .015))
    for p in (JAW_U, JAW_L):
        g.add(bearing(frame(p, EAX, HD_), .115, .66, 'bronze', 'frame', 8))
        for e in (-1, 1):
            g.add(beam(p + EAX * e * .24, hd(.10, 0, e * .16), (.05, .10), x=EAX, nu=2, nv=10, cap=.015))
    for n, t in (('jawu', -1), ('jawl', 1)):
        q = CYL[n]['a']
        g.add(lug(q, EAX, HN_ * t, .070, .115, .032, .16))
    m.put('Weapons.Clamp_Palm', g, 'hand')
    # jaws: one broad beak above, two tines below that pass either side of it
    for nm, p, s, xs, w in (('Upper', JAW_U, 1, (0,), .17), ('Lower', JAW_L, -1, (-.21, .21), .075)):
        q = lambda a, n, o=0.: p + HD_ * a + HN_ * (n * s) + EAX * o
        g = Geo()
        for o in xs:
            L_ = Loft([q(-.06, .02, o), q(.20, .20, o), q(.56, .30, o), (q(.94, .20, o)), q(1.24, -.04, o), q(1.36, -.24, o)], [(w, .12), (w, .15), (w * .95, .15), (w * .85, .13), (w * .62, .085), (w * .22, .025)], 3.0, x=EAX)
            g.add(solid(L_, 18, 16, .02, 'steel'))
            # serrations on the gripping face
            for i, u in enumerate(np.linspace(.26, .88, 7)):
                vv = min((0, .25, .5, .75), key=lambda v: float(np.dot(L_.at(u, v) - L_.path(np.array([2.5 * 1.]))[0] * 0, HN_ * s)))
                fr_ = L_.frame(u, vv, -.01)
                h = .085 if i % 2 == 0 else .060
                g.add(prism([(-.050, 0), (.050, 0), (.030, h * .55), (.012, h), (-.012, h)], w * 1.7, .008, fr(fr_[:3, 3], fr_[:3, 2], EAX), 'chrome', mid=True))
            g.add(cyl(.130, -w * 1.15, w * 1.15, .015, 20, frame(p + EAX * o, EAX, HD_), 'frame'))
        if len(xs) > 1:
            g.add(beam(q(.60, .30, xs[0]), q(.60, .30, xs[1]), (.07, .07), x=HD_, nu=3, nv=10, cap=.01))
            g.add(beam(q(.12, .16, xs[0]), q(.12, .16, xs[1]), (.06, .08), x=HD_, nu=3, nv=10, cap=.01))
        c = CYL['jawu' if s > 0 else 'jawl']['b']
        g.add(lug(c, EAX, HN_ * -s + HD_ * .15, .070, .115, .032, .18))
        m.put(f'Weapons.Clamp_{nm}_Jaw', g, 'jaw_upper' if s > 0 else 'jaw_lower')
        A = Arch([q(.30, .47), q(.58, .52), q(.90, .42), q(1.16, .20)], EAX, [w + .06 if s > 0 else .28, w + .10 if s > 0 else .32, w + .08 if s > 0 else .30, w + .01 if s > 0 else .20], [.10, .16, .14, .07], n=2.4, out=HN_ * s, amax=[74, 84, 84, 74])
        g = shell(A, .036, .11, .14, bead=.032, mat='ivory' if s > 0 else 'red', label='jaw' + nm, feats=[feat('groove', .46, .5, .34, .22, .06)] + slots(.80, .5, 3, .07, .10, .026, 'v'))
        for u, v in ((.14, .16), (.14, .84), (.80, .14), (.80, .86)):
            g.add(bolt(A.frame(u, v, .002), .018))
        m.put(f'Weapons.Clamp_{nm}_Jaw_Armor', g, 'jaw_upper' if s > 0 else 'jaw_lower')
    for n in ('jawu', 'jawl'):
        ram(m, CYL, n, f'Weapons.Ram_{n}_barrel', f'Weapons.Ram_{n}_rod')


def build(m):
    upper(m)
    fore(m)
    hand(m)
