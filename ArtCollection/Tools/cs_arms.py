"""Courser's fore limbs. Right: a boom that carries the carbine in a fork. Left: a light folding grapple with a spur blade"""
from cs_common import *

SL, EL, WL, KL = J['sho_l'], J['elb_l'], J['wri_l'], J['knu_l']
SR_, ER, WR = J['sho_r'], J['elb_r'], J['wri_r']


class Seg:
    """a limb segment's own axes: d along it, k the joint axis it shares with its neighbour, f square to both"""

    def __init__(self, a, b, k, ref):
        self.a, self.L = np.asarray(a, float), float(np.linalg.norm(np.asarray(b) - a))
        self.d = unit(np.asarray(b, float) - a)
        self.k = unit(k - self.d * np.dot(k, self.d))
        self.f = np.cross(self.k, self.d)
        if np.dot(self.f, ref) < 0:
            self.f = -self.f

    def __call__(self, a, f=0., o=0.):
        return self.a + self.d * a + self.f * f + self.k * o


KL_ = unit(np.cross(EL - SL, WL - EL))
KL_ = KL_ if KL_[0] > 0 else -KL_
KR_ = unit(np.cross(ER - SR_, WR - ER))
KR_ = KR_ if KR_[0] < 0 else -KR_
uL, fL = Seg(SL, EL, KL_, (0, 1, 1)), Seg(EL, WL, KL_, (0, 0, 1))
uR, fR = Seg(SR_, ER, KR_, (0, 1, 1)), Seg(ER, WR, KR_, (0, 0, 1))
HA = unit(KL - WL)
HF = frame(KL, HA, (1, 0, 0))
CLAW = []
for _a in (62, 118, 270):
    _r = HF[:3, 0] * cos(radians(_a)) + HF[:3, 1] * sin(radians(_a))
    CLAW.append((KL + _r * .12, KL + _r * .24 + HA * .28, KL + _r * .07 + HA * .62, _r))
cyl_def(CYL, 'elb_L', 'upperarm_L', uL(.38, .17), 'forearm_L', fL(-.16, .10), .046, (.80, 1.24), pin=KL_, port=tuple(KL_), ribs=2)
cyl_def(CYL, 'elb_R', 'upperarm_R', uR(.42, .22), 'forearm_R', fR(-.22, .14), .066, (.80, 1.24), pin=KR_, port=tuple(KR_), ribs=2)
cyl_def(CYL, 'gunt', 'forearm_R', fR(.44, .21), 'gun', gp(-.62, .24), .046, (.80, 1.24), pin=(1, 0, 0), port=(-1, 0, 0), ribs=1)


def limb(u, f, E, K, r):
    """upper arm and elbow, scaled by r"""
    g = ball(u.a, .21 * r, u.d, 'bronze', 8, 22)
    g.add(lathe([(.15 * r, .14 * r), (.20 * r, .19 * r), (.20 * r, .28 * r), (.16 * r, .32 * r)], 20, frame(u.a, u.d, u.k), 'steel'))
    g.add(beam(u(.24 * r), u(u.L - .16 * r), (.12 * r, .15 * r), (.10 * r, .12 * r), x=u.k, nu=6, nv=16, mid=(.095 * r, .125 * r)))
    for o in (-1, 1):
        g.add(solid(Loft([u(.30 * r, -.14 * r, o * .10 * r), u(u.L * .55, -.17 * r, o * .13 * r), u(u.L - .14 * r, -.10 * r, o * .12 * r)], [(.022 * r, .028 * r)] * 3, 3.2, x=u.k), 7, 8, .006, 'steel'))
    g.add(clevis(E, K, -u.d, .165 * r, .20 * r, .050 * r, (.36 if r < 1.1 else .22) * r))
    g.add(bearing(frame(E, K, u.d), .135 * r, .38 * r, 'bronze', 'frame', 6))
    g.add(tube([u(.16, -.06, .17 * r), u(u.L * .5, -.12, .20 * r), u(u.L - .02, -.16 * r, .18 * r), f(.18 * r, -.14 * r, .17 * r)], .020 * r, 8, 'hose', rib=.026, collars=[0]))
    return g


def left(m):
    g = limb(uL, fL, EL, KL_, 1.0)
    g.add(lug(CYL['elb_L']['a'], KL_, -uL.f, .060, .100, .026, .12))
    m.put('Arms.Upper_Frame_L', g, 'upperarm_L')
    C = Loft([uL(.10, .02), uL(.34, .03), uL(.76, .03), uL(1.04, .02)], [(.20, .21), (.265, .27), (.235, .24), (.165, .17)], 2.3, x=uL.k, y=uL.f, phase=.25)
    k = Sub(C, ([.02, 0, .02], [.98, 1, .98]), (.45, 1.05))
    g = shell(k, .034, .10, .22, bead=.030, mat='ivory', label='cuffL', feats=[feat('groove', .45, .5, .34, .24, .08)])
    for u_, v in ((.14, .10), (.14, .90), (.84, .12), (.84, .88)):
        g.add(bolt(k.frame(u_, v, .002), .016))
    for a in (.42, .82):
        g.add(beam(uL(a, 0, .06), uL(a, .04, .22), (.03, .04), x=uL.d, nu=2, nv=8, cap=.006, mat='steel'))
    m.put('Arms.Upper_Armor_L', g, 'upperarm_L')
    g = ring(.075, .135, -.085, .085, .010, 22, frame(EL, KL_, fL.d), 'steel')
    g.add(beam(fL(.02), fL(-.16, .07), (.05, .07), (.04, .05), x=KL_, nu=3, nv=10, cap=.008))
    g.add(lug(CYL['elb_L']['b'], KL_, fL.d - fL.f * .4, .052, .092, .022, .10))
    g.add(beam(fL(.10), fL(fL.L - .10), (.085, .105), (.065, .075), x=KL_, nu=6, nv=14))
    for o in (-.10, .10):
        g.add(tube([fL(.10, -.08, o), fL(.7, -.10, o * 1.2), fL(fL.L - .08, -.06, o)], .016, 7, 'hosered', rib=.020, collars=[0, 1]))
    m.put('Arms.Forearm_Frame_L', g, 'forearm_L')
    G = Arch([fL(.02, .16), fL(.26, .21), fL(.80, .20), fL(1.26, .13)], KL_, [.10, .20, .19, .09], [.05, .18, .17, .05], n=2.2, out=fL.f)
    g = shell(G, .032, .095, .12, bead=.028, mat='blue', label='gauntL', feats=[feat('hatch', .5, .5, .40, .18, .06)])
    for u_, v in ((.18, .16), (.18, .84), (.82, .16), (.82, .84)):
        g.add(bolt(G.frame(u_, v, .002), .015))
    for a in (.30, .92):
        g.add(beam(fL(a, .04), fL(a, .19), (.08, .03), x=KL_, nu=2, nv=8, cap=.005, mat='steel'))
    m.put('Arms.Forearm_Armor_L', g, 'forearm_L')
    # spur blade: folded back under the forearm, its edge outward
    B = [fL(1.22, -.13), fL(.92, -.21), fL(.40, -.27), fL(-.16, -.24), fL(-.52, -.12)]
    g = solid(Loft(B, [(.022, .055), (.026, .085), (.022, .080), (.014, .052), (.004, .006)], 2.0, x=KL_), 18, 14, .004, 'steel')
    g.add(cyl(.050, -.075, .075, .008, 16, frame(B[0], KL_, fL.d), 'bronze'))
    g.add(prism(link2d((0, 0), .055, (0, .16), .045, .95, 7), .10, .010, fr(B[0] - KL_ * .05, fL.f, KL_), 'frame'))
    g.add(box(.09, .05, .05, .008, frame(fL(.30, -.18), fL.f, KL_), 'frame'))
    m.put('Weapons.Spur_Blade_L', g, 'forearm_L')
    H = frame(WL, HA, X)
    LH = float(np.linalg.norm(KL - WL))
    g = lathe([(0, -.10), (.09, -.10), (.105, -.07), (.105, .02), (.085, .05), (.085, .08), (.11, .10), (.12, .14), (.12, .20), (.09, .24, 'bronze'), (.08, LH - .10), (.115, LH - .07), (.12, LH + .02), (.09, LH + .06), (.045, LH + .06, 'lens'), (0, LH + .075, 'lens')], 22, H, 'frame')
    g.add(bolt_ring(H @ T(0, 0, .20), .100, 8, .009))
    for k in range(3):
        a, b_, t, r = CLAW[k]
        g.add(lug(a, unit(np.cross(HA, r)), -r - HA * .3, .045, .070, .022, .08))
    m.put('Arms.Hand_Frame_L', g, 'hand_L')
    for k in range(3):
        a, b_, t, r = CLAW[k]
        ax = unit(np.cross(HA, r))
        d = unit(b_ - a)
        g = prism(link2d((0, 0), .042, (0, float(np.linalg.norm(b_ - a))), .046, 1.0, 7), .058, .010, fr(a - ax * .029, d, ax), 'frame')
        g.add(cyl(.052, -.048, .048, .008, 16, frame(b_, ax, d), 'bronze'))
        e = t - b_
        n = unit(r - unit(e) * np.dot(r, unit(e)))
        q = lambda s_, h: b_ + e * s_ + n * h
        g.add(solid(Loft([q(.0, .0), q(.22, .035), q(.55, .040), q(.85, .012), q(1.0, -.015)], [(.052, .045), (.062, .052), (.054, .042), (.030, .024), (.006, .006)], 2.6, x=ax), 12, 14, .006, 'cream'))
        for s_ in (.34, .54):
            g.add(box(.075 - .03 * s_, .028, .020, .004, frame(q(s_, -.012 + .01 * s_), -n, ax), 'rubber'))
        m.put(f'Arms.Claw_{k + 1}_L', g, f'claw_{k + 1}')
    ram(m, CYL, 'elb_L', 'Arms.Ram_elb_L_barrel', 'Arms.Ram_elb_L_rod')


def right(m):
    g = limb(uR, fR, ER, KR_, 1.35)
    g.add(lug(CYL['elb_R']['a'], KR_, -uR.f, .085, .145, .036, .18))
    m.put('Arms.Upper_Frame_R', g, 'upperarm_R')
    C = Loft([uR(-.14, .03), uR(.12, .04), uR(.62, .05), uR(1.12, .04), uR(1.34, .02)], [(.20, .20), (.34, .34), (.37, .37), (.31, .32), (.25, .26)], 2.3, x=uR.k, y=uR.f, phase=.25)
    k = Sub(C, ([.02, 0, .02], [.98, 1, .98]), (.42, 1.06))
    g = shell(k, .042, .12, .16, su=[(.56, .028, .022)], bead=.036, mat='blue', label='pauldronR', feats=[feat('hatch', .32, .5, .36, .36, .09)] + slots(.78, .5, 4, .075, .032, .22, 'u'))
    for u_, v in ((.12, .08), (.12, .92), (.50, .05), (.50, .95), (.88, .10), (.88, .90)):
        g.add(bolt(k.frame(u_, v, .002), .020))
    for a in (.36, 1.02):
        g.add(beam(uR(a, 0, .10), uR(a, .05, .32), (.04, .05), x=uR.d, nu=2, nv=8, cap=.008, mat='steel'))
    m.put('Arms.Upper_Armor_R', g, 'upperarm_R')
    # forearm: lattice boom ending in the fork that holds the carbine's trunnions
    g = ring(.10, .185, -.12, .12, .013, 24, frame(ER, KR_, fR.d), 'steel')
    g.add(beam(fR(.02), fR(-.22, .10), (.07, .10), (.06, .07), x=KR_, nu=3, nv=12, cap=.012))
    g.add(lug(CYL['elb_R']['b'], KR_, fR.d - fR.f * .4, .076, .135, .032, .14))
    L = fR.L
    g.add(beam(fR(.14), fR(L - .52, .02), (.115, .145), (.10, .115), x=KR_, nu=6, nv=16, mid=(.09, .12)))
    top = WR + v3(0, .10, .36)
    g.add(solid(Loft([fR(L - .56, .02), top + v3(0, .06, .01), top + v3(0, -.10, -.02)], [(.11, .11), (.15, .10), (.12, .08)], 3., x=X), 7, 16, .02, 'frame'))
    for e in (-1, 1):
        x_ = X * (e * .285)
        g.add(solid(Loft([top + X * (e * .06), top + x_ * .86 + v3(0, 0, -.03), WR + x_ + v3(0, 0, .16), WR + x_ + v3(0, 0, -.06)], [(.085, .045), (.095, .050), (.085, .036), (.080, .034)], 3.2, x=Y), 10, 12, .012, 'frame'))
        g.add(lathe([(.10, -.045), (.105, -.03), (.105, .03), (.085, .045), (.05, .045), (.045, .06, 'steel'), (0, .06)], 20, frame(WR + x_, X * e, Z), 'bronze'))
    g.add(lug(CYL['gunt']['a'], X, -fR.f, .058, .100, .026, .14))
    for o, mt_ in ((-.14, 'hose'), (.14, 'hosered')):
        g.add(tube([fR(.10, -.12, o), fR(.6, -.15, o * 1.1), fR(L - .45, -.10, o), top + v3(o * .8, .16, -.12)], .022, 8, mt_, rib=.028, collars=[0, 1]))
    m.put('Arms.Forearm_Frame_R', g, 'forearm_R')
    G = Arch([fR(-.04, .20), fR(.18, .27), fR(.60, .25), fR(.96, .19)], KR_, [.13, .24, .23, .12], [.06, .20, .19, .06], n=2.2, out=fR.f)
    g = shell(G, .036, .10, .14, bead=.032, mat='ivory', label='gauntR', feats=[feat('groove', .48, .5, .40, .24, .08)])
    for u_, v in ((.18, .16), (.18, .84), (.82, .16), (.82, .84)):
        g.add(bolt(G.frame(u_, v, .002), .018))
    for a in (.18, .70):
        g.add(beam(fR(a, .06), fR(a, .23), (.10, .035), x=KR_, nu=2, nv=8, cap=.006, mat='steel'))
    m.put('Arms.Forearm_Armor_R', g, 'forearm_R')
    g = lug(CYL['gunt']['b'], X, -GM[:3, 1], .052, .096, .024, .14)
    m.put('Weapons.Carbine_Tilt_Lug', g, 'gun')
    for n in ('elb_R', 'gunt'):
        ram(m, CYL, n, f'Arms.Ram_{n}_barrel', f'Arms.Ram_{n}_rod')


def build(m):
    left(m)
    right(m)
