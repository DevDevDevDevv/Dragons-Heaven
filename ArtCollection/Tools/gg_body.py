"""Gallowglass body: pelvis, exposed spine, trunk frame with the great shoulder socket, carapace, breastwork, helm, stack, organ"""
from gg_common import *

SPINE = Crv([(0, .40, 3.70), (0, .43, 4.05), (-.05, .40, 4.45), (-.11, .33, 4.85), (-.16, .26, 5.20)])
CARA = Arch([(-.45, -1.18, 5.98), (-.52, -.95, 6.50), (-.62, -.25, 7.00), (-.60, .60, 6.95), (-.50, 1.35, 6.35), (-.40, 1.62, 5.55)], (-1, 0, 0),
            [(1.05, 1.25), (1.35, 1.75), (1.55, 2.05), (1.50, 2.00), (1.25, 1.60), (.95, 1.15)], [(.30, .40), (.55, .85), (.75, 1.15), (.70, 1.05), (.50, .70), (.30, .35)], n=2.5, out=(0, 0, 1), soft=.12)

def pelvis(m):
    g = Geo()
    g.add(solid(Loft([(-.80, .35, 3.34), (-.40, .36, 3.44), (0, .37, 3.48), (.40, .36, 3.44), (.80, .35, 3.34)], [(.30, .30), (.33, .34), (.38, .40), (.33, .34), (.30, .30)], 3.0, x=(0, 1, 0)), 12, 20, .05, 'frame'))
    for s in (-1, 1):
        F = frame((s * .74, .35, 3.36), (s, 0, 0), Z)
        g.add(lathe([(0, 0), (.40, 0), (.44, .03), (.44, .14), (.36, .18), (.34, .22), (0, .22)], 28, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, .14), .40, 12, .024))
        for (x, y, z) in ((.44, -.06, 3.80),):            # waist ram lugs
            for q in (-.09, .09):
                g.add(prism([(-.09, -.18), (.09, -.18), (.07, .05), (0, .09), (-.07, .05)], .04, .008, fr(v3(s * x + q - .02, y, z), Z, X), 'steel'))
        g.add(box(.20, .22, .20, .03, T(s * .66, -.12, 3.50), 'frame'))                   # quad ram anchor
    F = frame((0, .41, 3.60), (0, .08, 1))
    g.add(lathe([(0, 0), (.34, 0), (.38, .03), (.38, .10), (.30, .14), (.28, .20), (0, .20)], 26, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, .10), .335, 12, .020))
    g.add(lathe([(0, -.26), (.22, -.26), (.26, -.22), (.26, -.10), (.235, -.08), (.235, .08), (.26, .10), (.26, .22), (.22, .26), (0, .26)], 26, frame((0, .20, 3.02), X, Z), 'bronze'))
    g.add(finbox(fr(v3(0, .80, 3.36), Z, Y), .56, .34, .18, 7))
    g.add(junction(fr(v3(-.34, -.02, 3.40), Z, -Y), .30, .24, .12, cover='green'))
    for s in (-1, 1):                                   # skid rails under the belly: it sits on these when it kneels
        g.add(rail([(s * .34, -.30, 3.10), (s * .36, .10, 2.90), (s * .34, .60, 3.02)], .06, .10, 'steel', side=(0, 0, 1)))
    m.put('Pelvis', g, 'pelvis')


def spine(m):
    a, t = SPINE.arc()
    for i, s in enumerate(np.linspace(.06, .94, 5)):
        q = np.array([np.interp(s, a, t)])
        p, d = SPINE(q)[0], unit(SPINE.d(q)[0])
        g, F = vertebra(p, d, 1.22 - .03 * i)
        c = lambda y, z: xf(F, (0, y, z))
        w = .30 + .012 * i
        sc, _ = scute([c(-.32, .16), c(-.45, .03), c(-.48, -.13), c(-.42, -.25)], [w * .78, w, w * .98, w * .62], [.10, .16, .16, .08], ('ivory', 'cream', 'ivory', 'red', 'ivory')[i], out=-F[:3, 1], label='scute',
                      feats=[feat('hatch', .52, .5, .11, .18, .03, w=.018, d=.014)] if i % 2 == 0 else slots(.55, .5, 2, .06, .022, .17, 'u', d=.016))
        g.add(sc)
        m.put('Waist', g, ('spine_1', 'spine_1', 'spine_2', 'spine_2', 'chest')[i])
    for e in (-1, 1):                                    # tendon cables through the eyelets
        pts = []
        for s in np.linspace(-.02, 1.0, 9):
            q = np.array([np.clip(np.interp(max(s, 0), a, t), 0, 1)])
            p = SPINE(q)[0]
            pts.append(p + X * e * (.40 - .03 * s) + (v3(0, 0, -.06) if s < 0 else 0))
        m.hose('Waist', tube(pts, .023, 8, 'steel', n=22), [(0, 'pelvis'), (.3, 'spine_1'), (.65, 'spine_2'), (1, 'chest')])
    for x0, x1, y0, bow, r, mt in ((.24, .30, .10, .10, .066, 'hose'), (-.24, -.36, .10, .08, .066, 'hose'), (.07, .10, .02, -.09, .048, 'hosered'), (-.10, -.16, 0, -.12, .042, 'hose')):
        pts = [(x0, y0, 3.78), (x0 * 1.2, y0 - .04, 4.10), ((x0 + x1) / 2 * 1.25, y0 - .10 + (bow if abs(x0) < .2 else 0), 4.50), (x1, -.05, 4.90), (x1, .05, 5.18)]
        m.hose('Waist', tube(pts, r, 11, mt, rib=r * 1.05, collars=[0]), [(0, 'pelvis'), (.3, 'spine_1'), (.65, 'spine_2'), (1, 'chest')])
    for nm in ('wl', 'wr'):
        ram(m, CYL, nm, 'Waist')


def trunk(m):
    g = Geo()
    C = J['chest']
    # keel and the great cross yoke: low on the left, rising to the socket of the great arm
    g.add(beam(C + v3(0, 0, -.12), v3(-.34, .22, 6.02), (.24, .22), (.20, .18), x=X))
    g.add(solid(Loft([(1.30, -.02, 5.38), (.62, .10, 5.50), (-.20, .20, 5.72), (-.95, .12, 5.80)], [(.22, .24), (.26, .28), (.34, .34), (.44, .46)], 3.0, x=(0, 1, 0)), 12, 18, .05, 'frame'))
    # socket of the great arm: a slew ring as big as a cartwheel
    ax = unit(J['gsho'] - J['gclav'])
    F = frame(J['gclav'] + ax * .02, ax, Z)
    g.add(lathe([(0, -.30), (.58, -.30), (.74, -.16), (.80, 0), (.80, .16), (.72, .22), (.70, .30), (0, .30)], 34, F, 'frame'))
    g.add(ring(.62, .76, .30, .40, .02, 34, F, 'bronze'))
    g.add(bolt_ring(F @ T(0, 0, .22), .745, 18, .026))
    for k in range(6):                                   # gussets from socket to yoke
        a = radians(40 + k * 56)
        p = xf(F, (.60 * cos(a), .60 * sin(a), -.26))
        g.add(beam(p, p + (v3(-.55, .12, 5.72) - p) * .55 + ax * -.30, (.05, .09), (.05, .12), x=ax, nu=2, nv=8, cap=.01, mat='steel'))
    # sternum, ribs that carry the breastwork, lower girdle
    g.add(beam(v3(-.30, -.62, 5.62), v3(-.24, -.60, 4.62), (.13, .10), (.10, .08), x=X, mat='frame'))
    for z, r_ in ((5.52, 1.0), (5.10, .92), (4.70, .74)):
        for s in (-1, 1):
            xo = -.28 + s * (.86 if s > 0 else 1.06) * r_
            g.add(rail([(-.28 + s * .10, -.62, z), (-.28 + s * .55 * r_, -.60, z + .02), (xo, -.28, z + .04), (xo * 1.02 + .0, .22, z + .10)], .055, .10, 'frame', side=(0, 0, 1)))
    # engine block on the back, cooler, bottles, pump
    g.add(box(.98, .62, .92, .05, T(-.26, 1.02, 5.34), 'dark'))
    g.add(finbox(fr(v3(-.26, 1.33, 5.36), Z, Y), .80, .70, .20, 9))
    for i, mt in enumerate(('cream', 'blue', 'cream')):
        g.add(bottle(fr(v3(.38 + i * .215, .92, 4.86), X, Z), .095, .66, mt))
    g.add(pump(fr(v3(-.92, .98, 4.90), X, Z), .13, .50))
    g.add(valve(frame((-.80, .66, 5.20), (-.3, -1, .1)), .075))
    g.add(tube([(-.60, 1.02, 5.82), (-.10, 1.16, 6.02), (.60, 1.18, 5.80), (1.02, 1.14, 5.60)], .12, 12, 'steel', rib=.16, collars=[0, 1], n=10))     # exhaust manifold to the stack
    g.add(box(.36, .40, .30, .04, T(1.10, 1.12, 5.46), 'frame'))
    # shelf for the organ
    g.add(beam(v3(-.05, 1.30, 5.20), ORG + v3(-.25, -.10, -.30), (.10, .14), (.08, .10), x=X))
    g.add(beam(v3(.45, 1.30, 5.20), ORG + v3(.25, -.10, -.30), (.10, .14), (.08, .10), x=X))
    g.add(box(.86, .30, .16, .03, T(ORG[0], ORG[1], ORG[2] - .40), 'frame'))
    q = CYL['org']                                         # the ram that tips the organ stands beside it, on a pin in the base
    g.add(trunnion(q['a'], v3(ORG[0] + .42, q['a'][1], q['a'][2]), q['r']))
    for e in (-1, 1):
        g.add(prism(link2d((0, 0), .16, (0, -.40), .13, .95, 7), .06, .012, fr(ORG + X * e * .40 - X * .03, Z, X), 'frame'))
    # bracket for the two left arms, neck boom
    g.add(box(.44, .66, 1.10, .06, T(1.18, -.20, 5.12), 'frame', taper=(.8, .9)))
    g.add(beam(v3(.22, -.30, 5.60), J['neck'] + v3(-.04, .10, -.04), (.13, .12), (.10, .10), x=X))
    g.add(tube([(.10, -.45, 5.42), (.36, -.70, 5.50), J['neck'] + v3(-.10, .02, -.16)], .05, 9, 'hose', rib=.055, collars=[0, 1]))
    m.put('Trunk', g, 'chest')
    # carapace
    g = shell(CARA, .075, .24, .30, su=[(.30, .034, .028), (.66, .034, .028)], sv=[(.52, .030, .024)], bead=.055, mat='ivory', label='carapace',
              feats=[feat('hatch', .47, .28, .52, .46, .10), feat('hatch', .47, .78, .46, .60, .10), feat('groove', .18, .72, .40, .70, .12), feat('hatch', .82, .30, .34, .40, .08)]
              + slots(.82, .68, 5, .12, .050, .44, 'u') + slots(.14, .30, 3, .11, .045, .34, 'u'))
    g.add(inner_frame(CARA, (.24, .50, .76), (.22, .50, .80), h=-.11, w=.06, d=.045))
    for u, v in ((.06, .12), (.06, .88), (.95, .14), (.95, .86), (.50, .04), (.50, .96)):
        g.add(bolt(CARA.frame(u, v, .002), .034))
    for u in (.36, .44, .52):
        g.add(rung(CARA.frame(u, .955, 0), .30, .09, .018))
    m.put('Carapace', g, 'chest')
    # replacement plate bolted over the left shoulder of the shell, and a patch
    ov = Offset(Sub(CARA, (.26, .62), (.05, .30)), .07)
    g = shell(ov, .05, .17, .5, bead=.040, mat='red', label='caraplate', feats=[feat('hatch', .5, .55, .30, .30, .07)] + slots(.84, .5, 3, .10, .040, .26, 'u'))
    for a, b in ((.08, .12), (.08, .88), (.92, .12), (.92, .88), (.5, .06), (.5, .94)):
        g.add(bolt(ov.frame(a, b, .002), .028))
    pv = Offset(Sub(CARA, (.70, .86), (.80, .94)), .06)
    g.add(shell(pv, .04, .13, .4, bead=.030, mat='green', label='carapatch'))
    for a, b in ((.12, .15), (.12, .85), (.88, .15), (.88, .85)):
        g.add(bolt(pv.frame(a, b, .002), .022))
    m.put('Carapace', g, 'chest')
    # breastwork hung under the lip
    bw = Arch([(-.46, -1.00, 5.78), (-.48, -1.14, 5.30), (-.46, -1.04, 4.82), (-.40, -.80, 4.46)], X, [(.90, .72), (1.02, .84), (.88, .74), (.60, .50)], [.16, .30, .30, .16], n=2.5, out=(0, -1, 0))
    g = shell(bw, .06, .16, .40, su=[(.50, .030, .024)], bead=.044, mat='blue', label='breast', feats=[feat('hatch', .26, .34, .30, .44, .08), feat('groove', .26, .74, .26, .34, .07)] + slots(.74, .5, 4, .11, .044, .50, 'u'))
    for u, v in ((.08, .10), (.08, .90), (.92, .16), (.92, .84)):
        g.add(bolt(bw.frame(u, v, .002), .028))
    for v in (.25, .75):
        p = bw.at(.10, v, -.05)
        g.add(tube([p, p + v3(0, .22, .16)], .028, 8, 'steel', smooth=False))
    m.put('Trunk', g, 'chest')


def head(m):
    N, H, E = J['neck'], J['head'], J['head_end']
    g = Geo()
    g.add(bearing(frame(N, X, Z), .15, .34, 'bronze', 'frame', 6))
    g.add(beam(N, H, (.11, .12), (.10, .11), x=X))
    g.add(tube([N + v3(.14, .05, -.10), (N + H) / 2 + v3(.17, 0, -.14), H + v3(.14, -.05, -.10)], .034, 8, 'hose', rib=.04, collars=[0, 1]))
    m.put('Head', g, 'neck')
    g = Geo()
    top = Arch([H + v3(-.04, .40, .34), H + v3(0, -.02, .40), H + v3(.03, -.48, .26), H + v3(.05, -.80, .02)], X, [.30, .42, .42, .30], [.24, .36, .36, .22], n=2.6, out=(0, 0, 1))
    g.add(shell(top, .05, .12, .45, su=[(.52, .026, .022)], bead=.036, mat='ivory', label='helm', feats=[feat('hatch', .26, .5, .22, .30, .06)] + slots(.74, .5, 3, .08, .030, .22, 'u')))
    jaw = Arch([H + v3(-.02, .30, -.32), H + v3(.01, -.16, -.38), H + v3(.04, -.62, -.30), H + v3(.05, -.84, -.16)], X, [.26, .36, .34, .22], [.14, .22, .20, .10], n=2.6, out=(0, 0, -1))
    g.add(shell(jaw, .045, .12, .45, bead=.032, mat='cream', label='bevor', feats=[feat('groove', .5, .5, .26, .30, .06)]))
    g.add(box(.56, .86, .30, .05, T(H[0] + .02, H[1] - .22, H[2] - .02), 'dark'))                       # sensor core behind the slit
    for i, (dx, r_) in enumerate(((-.20, .058), (-.03, .070), (.14, .058))):                              # three unequal lenses in the slit
        g.add(lens(frame(H + v3(dx + .03, -.67, -.02 - .02 * abs(i - 1)), (0, -1, -.06)), r_, .16, hood=.0))
    g.add(lens(frame(H + v3(.30, -.44, -.06), (.9, -.45, 0)), .05, .12))
    for e in (-1, 1):                                    # cheek pivots
        g.add(cyl(.085, 0, .06, .012, 14, frame(H + v3(e * .29, .16, -.03), (e, 0, 0)), 'bronze'))
        g.add(bolt(frame(H + v3(e * .35, .16, -.03), (e, 0, 0)), .022))
    g.add(tube([H + v3(-.30, .30, .16), H + v3(-.34, .40, .90), H + v3(-.30, .56, 1.75)], [.016, .012, .006], 6, 'steel'))   # whip
    g.add(cyl(.035, 0, .10, .008, 8, frame(H + v3(-.30, .30, .14), Z), 'bronze'))
    m.put('Head', g, 'head')


def stack(m):
    ax = unit(STACK1 - STACK0)
    L = np.linalg.norm(STACK1 - STACK0)
    F = frame(STACK0, ax, X)
    g = lathe([(0, 0), (.30, 0), (.32, .04), (.32, .22), (.27, .28), (.25, .34), (.25, L * .40), (.27, L * .40 + .03, 'bronze'), (.27, L * .40 + .12), (.25, L * .40 + .15, 'steel'),
               (.21, L * .44), (.20, L * .78), (.22, L * .78 + .03, 'bronze'), (.22, L * .78 + .10), (.20, L * .78 + .13, 'steel'), (.20, L - .30), (.25, L - .06), (.26, L), (.22, L), (.19, L - .25, 'dark'), (0, L - .25)], 22, F, 'steel')
    # perforated heat sleeve on the lower half, held off on standoffs
    g.add(ring(.31, .335, .50, L * .36, .01, 22, F, 'frame'))
    for k in range(10):
        a = k * 2 * pi / 10
        for z in np.linspace(.66, L * .36 - .16, 5):
            g.add(box(.05, .012, .11, .004, F @ R('Z', degrees(a)) @ T(0, .336, z) , 'dark'))
    for z in (L * .40 + .07, L * .78 + .06):               # stay lugs
        for a in (20, 140, 260):
            g.add(box(.05, .08, .06, .01, F @ R('Z', a) @ T(0, .27 if z < L * .6 else .22, z), 'steel'))
    m.put('Stack', g, 'chest')
    for a, to in ((140, v3(.55, 1.30, 6.20)), (260, v3(.80, .55, 6.30))):                             # stays down to the shell frame
        p = xf(F @ R('Z', a), (0, .28, L * .40 + .07))
        m.put('Stack', tube([p, to], .018, 6, 'steel', smooth=False), 'chest')
    # rain cap on its hinge
    top = xf(F, (0, 0, L))
    hinge = top + v3(0, .26, .02)
    g = lathe([(0, .0), (.27, .0), (.29, .02), (.27, .05), (.10, .09), (0, .10)], 20, frame(top + v3(0, 0, .03), ax, X), 'steel')
    g.add(box(.10, .14, .03, .006, T(*(hinge + v3(0, -.03, .02))), 'frame'))
    g.add(box(.05, .30, .05, .01, T(*(hinge + v3(0, .12, -.02))), 'bronze'))                      # counterweight
    m.put('Stack', g, 'stack_cap')
    g = cyl(.03, -.09, .09, .008, 8, frame(hinge, X), 'steel')
    # lantern bracket high on the stack
    b0 = xf(F, (.0, .0, L * .86)) + v3(.20, 0, 0)
    g.add(tube([b0, b0 + v3(.16, -.10, .16), HOOK + v3(-.06, .04, .08), HOOK], .022, 7, 'bronze'))
    g.add(ring(.20, .225, L * .86 - .05, L * .86 + .05, .008, 20, F, 'bronze'))
    m.put('Stack', g, 'chest')
    m.put('Stack', lantern(frame(HOOK, Z, X), 1.25), 'lantern')


def organ(m):
    """six-tube mortar organ on a trunnion at the back; tips forwards to fire over the hump"""
    side = X
    up = unit(np.cross(side, OD))
    F = fr(ORG, OD, up) if False else frame(ORG, OD, X)          # local Z along the tubes
    g = Geo()
    g.add(cyl(.11, -.42, .42, .02, 16, frame(ORG, X), 'steel'))
    g.add(box(.72, .52, .40, .04, F @ T(0, 0, .10), 'frame'))
    for i in range(3):
        for j in range(2):
            x, y = (i - 1) * .245, (j - .5) * .25
            g.add(lathe([(.105, -.22), (.118, -.20), (.118, .30), (.128, .32, 'bronze'), (.128, .40), (.118, .42, 'steel'), (.110, 1.50), (.124, 1.52), (.124, 1.60), (.098, 1.60), (.094, .10, 'dark'), (0, .10)], 16, F @ T(x, y, 0), 'steel'))
    for z in (.62, 1.24):                                  # clamp bars tying the tubes
        g.add(box(.80, .56, .05, .012, F @ T(0, 0, z), 'frame'))
    g.add(box(.50, .16, .34, .03, F @ T(0, -.36, .30), 'green'))        # sight box
    g.add(lens(F @ T(.12, -.38, .50) @ R('X', 0), .045, .10))
    q = CYL['org']
    g.add(box(.14, .12, .14, .012, F @ T(.40, 0, .40), 'frame'))
    g.add(trunnion(q['b'], q['b'] - X * .10, q['r']))
    m.put('Organ', g, 'organ')
    ram(m, CYL, 'org', 'Trunk', 'Organ')


def tassets(m):
    for s, S_ in ((1, 'L'), (-1, 'R')):
        tp = Arch([(1.34, -.02, 3.98), (1.60, -.34, 3.62), (1.70, -.60, 3.14), (1.66, -.72, 2.72)], (-.75, -.66, 0), [(.40, .46), (.52, .60), (.50, .58), (.34, .40)], [.10, .22, .24, .12], n=2.4, out=(.62, -.70, .25))
        g = shell(tp, .05, .14, .50, su=[(.56, .028, .022)], bead=.040, mat='ivory' if s > 0 else 'cream', label='tasset' + S_, feats=[feat('hatch', .28, .5, .26, .40, .07)] + slots(.78, .5, 3, .09, .036, .30, 'u'))
        g.add(bolt(tp.frame(.07, .25, .002), .026))
        g.add(bolt(tp.frame(.07, .75, .002), .026))
        g.add(beam(tp.at(.05, .5, -.05), v3(1.02, .12, 3.90), (.05, .07), (.06, .08), x=Y, mat='steel', nu=2, nv=8, cap=.01))
        m.put('Tasset_' + S_, mir(g, s), 'tasset_' + S_)


def build(m):
    pelvis(m)
    spine(m)
    trunk(m)
    head(m)
    stack(m)
    organ(m)
    tassets(m)
