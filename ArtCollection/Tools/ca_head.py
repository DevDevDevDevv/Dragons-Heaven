"""Castellan head: a long flat-sided steel cap with a folded brow and a flared tail, over a dark sight drum; unequal lenses that travel in the
slit between brow and chin guard; swept blade aerials of unequal length, a rangefinder tube on the right ear"""
from ca_common import *

C0 = J['head'] * [1, 1, 0]                                        # the head's axis
h_ = lambda x, y, z: C0 + v3(x, y, z)                             # aft +, height absolute


def helmet(m):
    # a long steel cap, flat-sided, drawn out behind
    S_ = Loft([h_(0, .06, 10.06), h_(0, .06, 10.22), h_(0, .08, 10.42), h_(0, .11, 10.58), h_(0, .14, 10.66)], [(.50, .50, .62, .58), (.51, .51, .64, .58), (.45, .45, .57, .50), (.29, .29, .38, .32), (.13, .13, .18, .15)], [2.7, 2.7, 2.6, 2.4, 2.2], x=X, y=Y, phase=.25)
    g = shell_(S_, .045, .11, 0, closed=True, su=[(.30, .024, .020)], bead=.0, mat='ivory', label='skull',
               feats=[feat('hatch', .58, .34, .22, .24, .05), feat('hatch', .58, .66, .22, .24, .05), feat('groove', .58, .14, .20, .26, .05), feat('groove', .58, .86, .20, .26, .05)] + slots(.17, .30, 4, .05, .10, .024, 'v') + slots(.17, .70, 4, .05, .10, .024, 'v'))
    g.add(lathe([(.165, 10.635), (.175, 10.655), (.14, 10.69), (0, 10.70)], 24, T(*h_(0, .14, 0)), 'ivory'))
    for k in range(20):
        g.add(rivet(S_.frame(.35, (k + .5) / 20, .001), .013))
    m.put('Head.Helmet_Armor', g, 'head')
    # brow: a folded visor with a keel, its corners swept back past the ears
    rows = [[h_(0, -.590, 10.300), h_(.33, -.540, 10.300), h_(.565, -.12, 10.285), h_(.585, .34, 10.270)], [h_(0, -.72, 10.17), h_(.33, -.58, 10.17), h_(.60, -.10, 10.17), h_(.62, .42, 10.19)], [h_(0, -.80, 10.035), h_(.36, -.63, 10.045), h_(.645, -.10, 10.07), h_(.66, .48, 10.13)]]
    g, B = plate(sym(rows), v3(0, -1, .6), t=.045, mat='green', label='brow', res=.10, feats=slots(.55, .10, 4, .055, .13, .024, 'v') + slots(.55, .90, 4, .055, .13, .024, 'v'),
                 bolts=[(.14, .05), (.14, .95), (.12, .30), (.12, .70), (.80, .22), (.80, .78)], br=.015)
    g.add(tube([B.at(.40, .43, -.01), B.at(.40, .43, .06), B.at(.40, .57, .06), B.at(.40, .57, -.01)], .012, 8, 'red', smooth=False))
    m.put('Head.Brow_Armor', g, 'head')
    # tail: guards the neck, flaring out behind
    rows = [[h_(0, .775, 10.20), h_(.38, .700, 10.20), h_(.580, .32, 10.18)], [h_(0, .83, 9.96), h_(.42, .74, 9.96), h_(.62, .36, 9.97)], [h_(0, 1.00, 9.74), h_(.45, .84, 9.75), h_(.68, .46, 9.80)]]
    g, B = plate(sym(rows), v3(0, 1, .4), t=.042, mat='ivory', label='tailguard', res=.10, feats=slots(.60, .5, 6, .07, .15, .026, 'v') + [feat('groove', .55, .20, .18, .24, .04), feat('groove', .55, .80, .18, .24, .04)], bolts=[(.12, .08), (.12, .92), (.90, .06), (.90, .94), (.90, .35), (.90, .65)], br=.015)
    for s in (-1, 1):
        g.add(stayto(B, h_(s * .22, .30, 9.98), h_(s * .25, .8, 9.92), .06, .035))
    m.put('Head.Tail_Guard_Armor', g, 'head')
    # comb: a low ridge from brow to nape, with a lamp at its nose
    K = lambda y: float(np.interp(y, (-.50, -.40, -.18, .10, .40, .62, .72), (10.37, 10.44, 10.62, 10.70, 10.64, 10.45, 10.28)))
    pts = [(-.50, .02), (-.36, .02), (-.12, .02), (.14, .02), (.42, .02), (.66, .02)]
    rows = [[h_(-.045, y, K(y) - .02), h_(-.030, y, K(y) + .075), h_(.030, y, K(y) + .075), h_(.045, y, K(y) - .02)] for y, _ in pts]
    g, K_ = plate(rows, Z, t=.024, mat='red', label='comb', kinds='sl', res=.09, bead=.010, bolts=[(.2, .5), (.5, .5), (.8, .5)], br=.012)
    g.add(lens(frame(h_(0, -.535, 10.40), (0, -1, .15), X), .038, .07, 'amber', 'steel'))
    m.put('Head.Comb_Armor', g, 'head')


ZE = 9.885                                                        # middle of the slit


def sights(m):
    g = lathe([(0, 9.60), (.34, 9.60), (.385, 9.64), (.385, 9.70, 'dark'), (.375, 9.72, 'dark'), (.375, 10.02, 'dark'), (.40, 10.04), (.44, 10.08), (.44, 10.14), (0, 10.14)], 36, T(*h_(0, -.02, 0)), 'frame')
    a = np.linspace(-62, 62, 15)
    for z, r in ((9.752, .395), (10.015, .400)):                  # guide rails the carriage runs on
        g.add(tube([h_(r * sin(radians(t)), -.02 - r * cos(radians(t)), z) for t in a], .012, 7, 'steel', n=28))
    m.put('Head.Sight_Drum', g, 'head')
    g = Geo()
    P = [h_(.415 * sin(radians(t)), -.02 - .415 * cos(radians(t)), ZE) for t in np.linspace(-46, 46, 9)]
    g.add(solid(Loft(P, [(.112, .022)] * 9, 4, x=Z), 16, 10, .010, 'frame'))
    for t, z, r, hd_, mt in ((-13, ZE, .092, .05, 'lens'), (18, ZE + .022, .058, .035, 'lens'), (35, ZE - .020, .036, .02, 'amber'), (-37, ZE + .03, .028, .02, 'amber'), (-37, ZE - .045, .020, .01, 'lens')):
        d = v3(sin(radians(t)), -cos(radians(t)), 0)
        g.add(lens(frame(h_(0, -.02, z) + d * .500, d, X), r, .08, mt, 'bronze' if r > .07 else 'steel', hd_))
    m.put('Head.Eyes_Lens_Carriage', g, 'eyes')


def chin(m):
    rows = [[h_(0, -.60, 9.735), h_(.27, -.53, 9.735), h_(.47, -.22, 9.745), h_(.47, .16, 9.76)], [h_(0, -.70, 9.56), h_(.28, -.60, 9.56), h_(.485, -.24, 9.57), h_(.47, .15, 9.60)], [h_(0, -.56, 9.34), h_(.21, -.49, 9.35), h_(.37, -.20, 9.38), h_(.38, .10, 9.44)]]
    g, S_ = plate(sym(rows), -Y, t=.045, mat='cream', label='chin', res=.10, feats=slots(.58, .605, 5, .050, .20, .026, 'v') + [feat('hatch', .60, .37, .24, .15, .035), feat('hatch', .5, .17, .22, .22, .04), feat('hatch', .5, .83, .22, .22, .04)],
                  bolts=[(.10, .04), (.10, .96), (.12, .27), (.12, .73), (.88, .05), (.88, .95)], br=.014)
    for s in (-1, 1):
        for y in (-.20, .06):
            g.add(stayto(S_, h_(s * .26, y, 9.62), h_(s * .5, y, 9.62), .05, .03, x=Y))
    m.put('Head.Chin_Guard_Armor', g, 'head')
    # throat: two hoses that vanish under the guard, a loudhailer behind the slats
    g = solid(Loft([h_(0, -.30, 9.52), h_(0, .02, 9.55), h_(0, .28, 9.62)], [(.26, .10), (.32, .13), (.26, .12)], 3.2, x=X), 8, 18, .02, 'frame')
    for s in (-1, 1):
        g.add(lathe([(.03, -.05), (.035, 0), (.056, .10), (.060, .11), (.054, .105), (.024, .01, 'dark'), (0, .01, 'dark')], 18, frame(h_(s * .19, -.47, 9.555), (s * .3, -1, .1), X), 'bronze'))
    m.put('Head.Jaw_Frame', g, 'head')
    # nape: one lame between the tail guard and the collar
    A = Arch([h_(0, .50, 9.86), h_(0, .54, 9.70), h_(0, .60, 9.52)], X, [.42, .44, .46], [.26, .28, .30], n=2.5, out=Y)
    g = shell_(A, .032, .10, .08, bead=.026, mat='blue', label='nape', feats=slots(.6, .5, 5, .06, .13, .024, 'v'))
    g.add(stayto(A, h_(0, .20, 9.70), h_(0, .55, 9.70), .06, .04))
    m.put('Head.Nape_Armor', g, 'head')


def ears(m):
    g = Geo()
    for s in (-1, 1):
        F = frame(h_(s * .47, .16, 9.90), (s, 0, 0), Z)
        g.add(lathe([(.17, -.04), (.175, .03), (.165, .055), (.120, .062), (.112, .045, 'dark'), (.070, .045, 'bronze'), (.060, .075), (0, .08)], 28, F, 'cream' if s > 0 else 'red'))
        g.add(bolt_ring(F @ T(0, 0, .058), .142, 8, .010))
    # right: a stereoscopic rangefinder tube lying along the helmet
    y0, y1 = -.62, .52
    F = frame(h_(-.70, .10, 10.02), -Y, Z)
    g.add(lathe([(0, -.52), (.055, -.52), (.070, -.50), (.070, -.36), (.055, -.33, 'steel'), (.055, .22, 'steel'), (.075, .25), (.082, .30), (.082, .56), (.074, .60), (.060, .60), (.056, .54, 'dark'), (0, .54, 'lens')], 22, F, 'green'))
    for z in (-.12, .16):
        g.add(ring(.054, .068, z - .02, z + .02, .004, 18, F, 'bronze'))
        g.add(beam(xf(F, (0, 0, z)), h_(-.50, .10 - z, 9.98), (.03, .025), x=Y, nu=2, nv=8, cap=.006))
    g.add(cyl(.026, 0, .07, .005, 12, frame(xf(F, (.06, 0, .40)), Z, X), 'steel'))
    # left: a whip mast on a sprung foot
    o = h_(.60, .30, 9.98)
    d = unit(v3(.12, .34, 1))
    g.add(box(.08, .12, .12, .015, T(*o), 'frame'))
    g.add(spring(o + d * .06, o + d * .20, .028, .008, 6, 6, 'steel'))
    g.add(tube([o + d * .18, o + d * .60, o + d * .98], [.013, .010, .006], 7, 'steel', smooth=False))
    g.add(ball(o + d * .99, .015, Z, 'red', 5, 8))
    m.put('Head.Ears_and_Rangefinder', g, 'head')


def blades(m):
    """swept blade aerials at the ears: a long one on the left, a stub on the right to clear the rangefinder"""
    for s, k, mt in ((1, 1.0, 'cream'), (-1, .56, 'red')):
        o = h_(.56, .16, 9.92)
        q = lambda a, b: o + v3(.035 + .13 * a * k, .06 + .62 * a * k + .16 * b * (1 - .55 * a), .02 + .98 * a * k - .26 * b * (1 - .55 * a))
        rows = [[q(a, -.52), q(a, .48)] for a in (-.02, .30, .66)] + [[q(1.0, -.50), q(.90, .40)]]
        g, S_ = plate(rows, X, t=.034, mat=mt, label='blade' + sd(s), res=.09, bead=.012, feats=slots(.40, .5, 3, .10, .07, .022, 'u') if k == 1 else (), bolts=[(.07, .3), (.07, .7)], br=.012)
        g.add(cyl(.060, -.05, .055, .010, 18, frame(o, X, Z), 'steel'))
        m.put('Head.Blade_Aerial_' + sd(s), mir(g, s), 'head')


def build(m):
    helmet(m)
    sights(m)
    chin(m)
    ears(m)
    blades(m)
