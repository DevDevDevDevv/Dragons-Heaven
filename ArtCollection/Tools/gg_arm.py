"""Gallowglass great arm: shoulder boom and ball, upper arm, forearm with its pavise and bombard, the three-claw fist and pile ram"""
from gg_common import *

LU, LF, LH = np.linalg.norm(GE - GS), np.linalg.norm(GW - GE), np.linalg.norm(GK - GW)


def shoulder(m):
    """boom from the trunk's ring out to the socket of the ball; rides the chest"""
    ax = unit(GS - J['gclav'])
    F = frame(GS, ax, Z)
    L = np.linalg.norm(GS - J['gclav'])
    g = lathe([(.70, -L + .28), (.66, -L + .44), (.50, -.70), (.50, -.58), (.585, -.52), (.61, -.30), (.61, -.03), (.56, .04), (.505, .02), (.48, -.10)], 30, F, 'frame')
    g.add(ring(.575, .635, -.20, -.07, .012, 30, F, 'bronze'))
    g.add(bolt_ring(F @ T(0, 0, .012), .585, 16, .018))
    for k in range(8):
        g.add(prism([(-L + .46, .56), (-L + .46, .80), (-L + .74, .76), (-.66, .60), (-.60, .46)], .05, .01, axial(F, 22.5 + k * 45) @ T(0, 0, -.025), 'frame'))
    m.put('Trunk', g, 'chest')
    # the yoke: a ring that turns on the boom's end and swings the arm; the ram that lifts the arm hangs from its ear
    g = ring(.618, .70, YZ - .13, YZ + .13, .02, 30, F, 'steel')
    g.add(ring(.70, .716, YZ - .045, YZ + .045, .006, 30, F, 'bronze'))
    g.add(bolt_ring(F @ T(0, 0, YZ + .13), .66, 18, .014))
    q = CYL['gsa']
    g.add(lug(q['a'], q['pin'], -YD, q['r'] * 1.25, q['r'] * 2.1, .055, .24))
    g.add(cyl(.045, -(q['r'] * 1.05 + .07), q['r'] * 1.05 + .07, .008, 10, frame(q['a'], q['pin']), 'steel'))
    m.put('ShoulderYoke', g, 'g_yoke')


def upper(m):
    g = ball(GS, .47, UA, 'bronze', 11, 26)
    F = frame(GS, UA, FRU)
    g.add(lathe([(.30, .34), (.39, .43), (.39, .56), (.34, .64)], 22, F, 'steel'))
    g.add(beam(ga(.50), ga(LU - .46), (.30, .34), (.27, .30), x=FRU, mid=(.25, .30), nu=8, nv=18))
    g.add(ring(.30, .385, .90, 1.00, .015, 26, F, 'frame'))    # a clamp band: the ram that lifts the arm passes close by here
    q = CYL['gsa']
    g.add(lug(q['b'], q['pin'], ga(1.85) - q['b'], q['r'] * 1.1, q['r'] * 1.9, .045, .34))
    # elbow fork with its bearing
    g.add(clevis(GE, EAX, -UA, .47, .60, .12, .98))
    g.add(bearing(frame(GE, EAX, UA), .30, .88, 'bronze', 'frame', 10))    # slim enough for the great ram's rod to pass behind it
    q = CYL['gtri']                                        # the great ram hangs from the collar ring, behind the arm
    g.add(lug(q['a'], q['pin'], ga(.95) - q['a'], q['r'] * 1.15, q['r'] * 1.9, .05, .42))
    # rerebrace: the one plate the upper arm wears, on its outer face
    rb = Arch([ga(.62, 0, .50), ga(1.20, 0, .58), ga(1.86, 0, .52)], FRU, [.50, .60, .46], [.28, .40, .30], n=2.4, out=OUTU)
    g.add(shell(rb, .05, .14, .50, su=[(.56, .028, .022)], bead=.040, mat='cream', label='rerebrace', feats=[feat('hatch', .30, .5, .24, .36, .06)] + slots(.80, .5, 3, .09, .036, .30, 'u')))
    for u, v in ((.08, .2), (.08, .8), (.92, .2), (.92, .8)):
        g.add(bolt(rb.frame(u, v, .002), .026))
    for s in (.78, 1.62):
        g.add(beam(ga(s, 0, .28), rb.at((s - .62) / 1.24, .5, -.05), (.06, .09), x=UA, nu=2, nv=8, cap=.01, mat='steel'))
    g.add(bottle(frame(ga(1.80, .325, -.325), -UA, unit(FRU - OUTU)), .11, .78, 'blue'))
    g.add(junction(frame(ga(1.42, .36, .02), FRU, UA), .30, .26, .10, cover='green'))
    g.add(valve(frame(ga(1.06, .30, .08), FRU), .07))
    m.put('UpperArm_G', g, 'g_upper')
    # hoses from the trunk over the shoulder and down to the forearm
    for dy, r_, mt in ((.0, .060, 'hose'), (.14, .046, 'hosered')):
        pts = [v3(-1.55, .70 + dy, 5.72), v3(-2.25, .86 + dy, 5.92), ga(.55, -.44 - dy * .5, .22), ga(1.30, -.40, .26), ga(1.95, -.40, .20), gf(.10, -.44, .12), gf(.70, -.40, .10)]
        m.hose('UpperArm_G', tube(pts, r_, 10, mt, rib=r_ * 1.05, collars=[0, 1]), [(0, 'chest'), (.30, 'g_upper'), (.72, 'g_upper'), (1, 'g_fore')])
    ram(m, CYL, 'gsa', 'ShoulderYoke', 'UpperArm_G')
    ram(m, CYL, 'gtri', 'UpperArm_G', 'ForeArm_G')


def fore(m):
    F = frame(GE, EAX, FA)
    g = ring(.20, .28, -.27, .27, .03, 28, F, 'steel')          # a slim eye between the fork's cheeks: the ram passes behind it
    g.add(beam(gf(.28), gf(LF - .40), (.30, .34), (.26, .30), x=TOPF, mid=(.27, .32), nu=8, nv=18))
    g.add(horn(GE, OLEC, .30, .15, .30, .07, .05, EAX))     # elbow spur: the lever the great ram straightens the arm by
    # wrist socket
    Fw = frame(GW, FA, TOPF)
    g.add(lathe([(.27, -.50), (.37, -.42), (.405, -.20), (.405, -.03), (.36, .03), (.325, .0), (.31, -.08)], 24, Fw, 'frame'))
    g.add(ring(.385, .43, -.16, -.06, .01, 24, Fw, 'bronze'))
    # rails the pavise rides on, standing off the fore face
    for e in (-1, 1):
        g.add(rail([gf(.40, .43, e * .34), gf(2.48, .43, e * .34)], .07, .10, 'steel', side=TOPF, n=4))
        for s in (.56, 1.42, 2.30):
            g.add(beam(gf(s, .26, e * .34), gf(s, .41, e * .34), (.08, .07), x=FA, nu=2, nv=8, cap=.01))
    for s in (1.42, 2.30):
        g.add(beam(gf(s, .29, -.34), gf(s, .29, .34), (.05, .022), x=FA, nu=2, nv=8, cap=.008, mat='steel'))    # ties flat on the face: the shield's ram runs over them
    q = CYL['pav']
    g.add(lug(q['a'], q['pin'], gf(.35, .22) - q['a'], .09, .15, .04, .20))
    # bombard cradle on the outer flank: two saddles, two buffer tubes
    for s in (1.32, 2.22):
        Fs = frame(gf(s, -.02, .70), FA, TOPF)
        g.add(ring(.335, .41, -.08, .08, .012, 26, Fs, 'frame'))
        g.add(bolt_ring(Fs @ T(0, 0, .08), .375, 10, .016))
        g.add(beam(gf(s, -.02, .26), gf(s, -.02, .40), (.20, .10), x=TOPF, nu=2, nv=10, cap=.01))
    for t_ in (-.40, .36):
        g.add(cyl(.060, 0, .86, .012, 12, frame(gf(1.28, t_, .70), FA), 'steel'))
        g.add(cyl(.072, .78, .86, .008, 12, frame(gf(1.28, t_, .70), FA), 'bronze'))
    # ready rounds on the inner flank
    g.add(box(.05, .74, 1.42, .012, fr(gf(1.84, -.06, -.37), TOPF, FA), 'frame'))
    for s in (1.20, 1.88):
        for t_ in (-.26, .12):
            g.add(shell_round(gf(s, t_, -.57), FA, .165, .60))
        for z in (.16, .46):
            g.add(box(.045, .80, .05, .01, fr(gf(s + z, -.07, -.755), TOPF, FA), 'steel'))
            for t_ in (-.46, .32):
                g.add(box(.36, .035, .05, .008, fr(gf(s + z, t_, -.565), TOPF, FA), 'steel'))
    # service gear on the rear face
    g.add(junction(frame(gf(1.10, -.34, .04), -TOPF, FA), .32, .30, .10, cover='blue'))
    g.add(tube([gf(.34, -.38, -.14), gf(1.0, -.42, -.20), gf(1.6, -.40, -.20), gf(2.1, -.36, -.14)], .042, 9, 'hose', rib=.045, collars=[0, 1]))
    m.put('ForeArm_G', g, 'g_fore')
    ram(m, CYL, 'pav', 'ForeArm_G', 'Pavise')


def pavise(m):
    """the wall it carries: rides rails on the fore face, drops and plants its teeth in the ground"""
    A = Arch([gf(.42, .60), gf(1.00, .68), gf(1.90, .69), gf(2.72, .64), gf(3.22, .56)], -OUTF, [.60, 1.00, .98, .80, .46], [.16, .28, .30, .22, .10], n=2.3, out=TOPF,
             bumps=[(.33, .5, .085, .15, .10)])
    g = shell(A, .075, .20, .62, su=[(.19, .032, .026), (.66, .032, .026)], sv=[(.5, .030, .024)], bead=.052, mat='ivory', label='pavise',
              feats=[feat('slot', .085, .5, .055, .62, d=.03), feat('hatch', .44, .22, .34, .30, .07), feat('groove', .44, .80, .30, .22, .06), feat('hatch', .82, .5, .20, .34, .06)]
              + slots(.58, .22, 3, .09, .038, .26, 'u') + slots(.75, .78, 4, .09, .038, .22, 'u'))
    g.add(inner_frame(A, (.24, .50, .76), (.26, .74), h=-.105, w=.06, d=.045))
    for u, v in ((.045, .25), (.045, .75), (.30, .045), (.30, .955), (.62, .05), (.62, .95), (.93, .22), (.93, .78)):
        g.add(bolt(A.frame(u, v, .002), .032))
    # boss with a bronze cap
    g.add(lathe([(.17, -.02), (.17, .015), (.13, .04), (.05, .055), (0, .058)], 18, A.frame(.33, .5, .0), 'bronze'))
    # old damage plated over
    pt = Offset(Sub(A, (.70, .88), (.10, .40)), .065)
    g.add(shell(pt, .04, .13, .4, bead=.030, mat='green', label='pavpatch'))
    for a, b in ((.12, .15), (.12, .85), (.88, .15), (.88, .85)):
        g.add(bolt(pt.frame(a, b, .002), .022))
    # teeth
    for o, L_ in ((-.30, .30), (0, .38), (.30, .30)):
        g.add(prism([(-.10, 0), (.10, 0), (.035, L_), (-.035, L_)], .07, .012, fr(gf(3.17, .50, o) - TOPF * .035, FA, TOPF), 'steel'))
    # carriages on the rails, and the eye of the cylinder that drops it
    for e in (-1, 1):
        for s in (.86, 2.04):
            g.add(box(.20, .34, .16, .02, fr(gf(s, .47, e * .34), FA, TOPF), 'frame'))
            g.add(beam(gf(s, .50, e * .34), A.at((s - .42) / 2.8, .5 - e * .17, -.07), (.07, .09), x=FA, nu=2, nv=8, cap=.01))
    q = CYL['pav']
    g.add(lug(q['b'], q['pin'], TOPF, .08, .13, .04, .16))
    for i in range(3):
        g.add(rung(A.frame(.30 + i * .11, .955, 0), .30, .09, .018))
    m.put('Pavise', g, 'pavise')


def bombard(m):
    F = frame(BOM0, FA, TOPF)
    L = np.linalg.norm(BOM1 - BOM0)
    g = lathe([(0, -.12), (.22, -.12), (.31, -.07), (.335, 0), (.335, .30), (.365, .32, 'bronze'), (.365, .44), (.335, .46, 'steel'), (.31, .70), (.29, 1.00), (.305, 1.02, 'bronze'), (.305, 1.10),
               (.28, 1.12, 'steel'), (.265, L - .36), (.30, L - .30), (.365, L - .20), (.375, L - .05), (.345, L), (.25, L), (.215, L - .10, 'dark'), (.21, .40), (0, .40)], 30, F, 'steel')
    # breech screw and its lever
    g.add(lathe([(0, -.30), (.15, -.30), (.19, -.26), (.19, -.12)], 18, F, 'bronze'))
    g.add(tube(xf(F, [(0, 0, -.30), (0, .05, -.38), (.10, .26, -.38), (.14, .40, -.34)]), .024, 7, 'steel'))
    g.add(cyl(.045, -.05, .05, .01, 10, F @ T(.14, .40, -.34), 'red'))
    # sight bracket and the lugs that take the buffer rods
    g.add(box(.10, .16, .22, .02, F @ T(.0, .37, .58), 'frame'))
    g.add(lens(F @ T(0, .43, .60) @ R('X', 0), .045, .16))
    for t_ in (-.40, .36):
        g.add(cyl(.030, .30, 1.30, .006, 10, frame(gf(1.28, t_, .70), FA), 'chrome'))
        g.add(box(.12, .14, .08, .015, fr(gf(2.54, t_ * .93, .70), TOPF, FA), 'frame'))
    m.put('Bombard', g, 'bombard')


def claw(a, b, ra, rb, n=3.0, mat='frame', pad=True):
    g = beam(a, b, ra, rb, x=X, n=n, nu=5, nv=14, mat=mat)
    return g


def fist(m):
    g = ball(GW, .305, HA, 'bronze', 9, 22)
    F = frame(GW, HA, TOPH)
    g.add(lathe([(.20, .22), (.28, .30), (.28, .40), (.24, .46)], 18, F, 'steel'))
    g.add(solid(Loft([gh(.34), gh(.60), gh(.92), gh(1.12)], [(.34, .28), (.60, .33), (.76, .31), (.78, .27)], 3.4, x=X), 10, 22, .04, 'frame'))
    # gauntlet: the plate over the back of the hand, hanging past the knuckles
    ga_ = Arch([gh(.30, .40), gh(.74, .47), gh(1.22, .46), gh(1.50, .34)], X, [.42, .76, .88, .72], [.14, .24, .26, .16], n=2.5, out=TOPH)
    g.add(shell(ga_, .055, .15, .50, su=[(.52, .028, .022)], bead=.042, mat='ivory', label='gauntlet', feats=[feat('hatch', .27, .5, .22, .40, .06)] + slots(.76, .5, 4, .10, .040, .36, 'u')))
    for u, v in ((.08, .22), (.08, .78), (.92, .15), (.92, .85)):
        g.add(bolt(ga_.frame(u, v, .002), .028))
    for s in (.62, 1.05):
        for e in (-1, 1):
            g.add(beam(gh(s, .30, e * .36), ga_.at((s - .30) / 1.2, .5 + e * .22, -.05), (.05, .07), x=HA, nu=2, nv=8, cap=.01, mat='steel'))
    # ram guide in the end face, claw lugs around it
    Fe = frame(GK, HA, X)
    g.add(lathe([(.30, -.06), (.30, .03), (.265, .06), (.235, .06), (.225, .0)], 22, Fe, 'bronze'))
    g.add(bolt_ring(Fe @ T(0, 0, .03), .28, 8, .016))
    for k in ('in', 'out'):
        g.add(clevis(KN[k], X, -HA, .17, .30, .055, .30))
    g.add(clevis(TH0, X, -HA, .15, .26, .05, .28))
    m.put('Fist', g, 'g_hand')
    # pile ram
    Fr = frame(RAM1, HA, X)
    g = lathe([(0, -1.02), (.20, -1.02), (.20, -.22), (.215, -.20), (.215, -.02, 'bronze'), (.19, .03), (.10, .06), (0, .06)], 22, Fr, 'chrome')
    for a in range(4):
        g.add(box(.035, .40, .03, .006, Fr @ R('Z', a * 45) @ T(0, 0, .050), 'steel'))
    m.put('Fist', g, 'g_ram')
    # the two runners it walks on
    for k in ('in', 'out'):
        K, P, E = KN[k], PIP[k], TIP[k]
        g = cyl(.165, -.125, .125, .02, 16, frame(K, X, HA), 'bronze')
        g.add(beam(K, P, (.12, .19), (.12, .17), x=X, n=3.0, nu=4, nv=14))
        g.add(box(.26, .30, .05, .015, fr(lerp(K, P, .5) + TOPH * .175, P - K, TOPH), 'cream'))
        m.put('Fist', g, f'claw_{k}_a')
        g = cyl(.150, -.17, .17, .02, 16, frame(P, X, HA), 'bronze')
        g.add(solid(Loft([P, lerp(P, E, .5), lerp(P, E, .86), E + v3(0, .10, -.07)], [(.16, .16, .13, .17), (.15, .15, .12, .15), (.12, .12, .09, .10), (.04, .04, .03, .03)], 2.8, x=X), 8, 14, .02, 'frame'))
        g.add(box(.30, .56, .06, .015, T(P[0], P[1] + .40, .03), 'dark'))                    # knuckle pad: what touches the ground
        for y in (.22, .40, .58):
            g.add(box(.32, .035, .075, .006, T(P[0], P[1] + y, .0375), 'steel'))
        m.put('Fist', g, f'claw_{k}_b')
    # the third claw closes the front
    g = cyl(.15, -.105, .105, .02, 16, frame(TH0, X, HA), 'bronze')
    g.add(beam(TH0, TH1, (.10, .16), (.10, .15), x=X, n=3.0, nu=4, nv=14))
    g.add(box(.22, .28, .045, .012, fr(lerp(TH0, TH1, .5) + unit(np.cross(TH1 - TH0, X)) * -.15, TH1 - TH0, -np.cross(unit(TH1 - TH0), X)), 'red'))
    m.put('Fist', g, 'thumb_a')
    g = cyl(.13, -.15, .15, .02, 16, frame(TH1, X, HA), 'bronze')
    g.add(solid(Loft([TH1, lerp(TH1, TH2, .55), TH2, TH2 + v3(0, .09, -.05)], [(.14, .13), (.12, .11), (.09, .07), (.03, .025)], 2.8, x=X), 8, 14, .02, 'frame'))
    m.put('Fist', g, 'thumb_b')


def build(m):
    shoulder(m)
    upper(m)
    fore(m)
    pavise(m)
    bombard(m)
    fist(m)
