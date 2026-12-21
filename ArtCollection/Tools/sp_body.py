"""Whimbrel: the long split bill, cockpit, gun and baggage"""
from sp_common import *

BILL = Arch([(0, -4.02, .66), (0, -3.60, .83), (0, -2.85, 1.03), (0, -2.05, 1.19), (0, -1.35, 1.34), (0, -.80, 1.44)], X,
            [.045, .115, .215, .325, .425, .470], [.035, .085, .155, .235, .320, .360], [2.0, 2.0, 2.2, 2.4, 2.6, 2.7], out=Z)
JAW = Arch([(0, -3.40, .545), (0, -2.80, .475), (0, -1.90, .450), (0, -.80, .480), (0, .30, .540), (0, 1.05, .620)], X,
           [.050, .130, .225, .310, .330, .260], [.030, .070, .120, .160, .170, .140], 2.5, out=-Z)
WS = Arch([(0, -1.00, 1.42), (0, -.90, 1.60), (0, -.72, 1.76), (0, -.52, 1.85)], X, [.30, .335, .355, .350], [.14, .20, .235, .225], 2.3, out=(0, -1, 1))


def side_surf(s):
    return Arch([(s * .455, .25, 1.235), (s * .535, .25, 1.15), (s * .560, .25, .93), (s * .470, .25, .68)], Y, [(.98, .72), (1.06, .86), (1.04, .98), (.94, .90)], [.02, .035, .045, .03], 3.2, out=(s, 0, .1))


def keelson(m):
    g = Geo()
    g.add(solid(Loft([(0, -3.45, .66), (0, -2.6, .72), (0, -1.6, .78), (0, -.4, .78), (0, 1.0, .82), (0, 2.1, .88)], [(.030, .040), (.060, .070), (.115, .110), (.165, .130), (.170, .140), (.120, .110)], 4.0, x=X), 18, 18, .03, 'frame'))
    for s in (1, -1):
        g.add(rail([(s * .06, -3.2, .74), (s * .17, -2.2, .86), (s * .30, -1.2, .96), (s * .40, .2, .98), (s * .36, 1.4, 1.00)], .030, .055, 'steel', 16))
        g.add(rail([(s * .10, -2.7, .60), (s * .22, -1.6, .62), (s * .28, .0, .64), (s * .24, 1.5, .72)], .028, .050, 'frame', 14))
        # plumbing running the length of the open mouth
        for k, (r, mt) in enumerate(((.020, 'bronze'), (.015, 'hosered'), (.018, 'steel'))):
            o = .045 * k
            g.add(tube([(s * (.05 + o * .4), -3.30, .70), (s * (.14 + o * .6), -2.55, .735 + o * .5), (s * (.23 + o * .5), -1.75, .74 + o), (s * (.30 + o * .3), -.95, .74 + o * 1.1)], r, 8, mt, n=20, collars=[.18, .5, .82] if k != 1 else None))
        for y, w in ((-2.45, .20), (-1.95, .26), (-1.10, .34)):                   # frames between the bills
            g.add(box(.030, .050, .30 + (y + 2.45) * .07, .008, T(s * w * .80, y, .77 + (y + 2.45) * .05), 'frame'))
            g.add(bolt(frame((s * (w * .80 + .016), y, .80), (s, 0, 0)), .014))
        # hip castings for the skate arms
        for k in ('F', 'R'):
            h = HIP[k + ('L' if s > 0 else 'R')]
            g.add(solid(Loft([(s * .10, h[1], h[2] - .06), (h[0] - s * .03, h[1], h[2])], [(.115, .105), (.085, .070)], 3.4, x=Y), 4, 18, .02, 'frame'))
            g.add(cyl(.030, -.135, .135, .006, 14, frame(h, Y), 'steel'))
            a = CYL['damp_' + k + ('L' if s > 0 else 'R')]['a']
            g.add(lug(a, Y, (-s, 0, .1), .036, .050, .016, .12))
    # throat radiator and sensor block deep in the mouth
    g.add(finbox(frame((0, -2.20, .80), (0, -1, .10), X), .30, .17, .07, 7, 'bronze'))
    g.add(pump(T(0, -1.55, .86), .060, .22, 'green'))
    for s in (1, -1):
        g.add(bottle(T(s * .15, -1.42, .86), .050, .20, 'red' if s > 0 else 'cream'))
        g.add(junction(frame((s * .29, -1.28, .86), (s, -.2, 0), Y), .16, .14, .05, 'frame', 'green', 2))
        g.add(servo(frame((s * .17, -1.80, .80), (0, 1, 0)), .046, .20, 'steel', 'bronze'))
    m.put('Body', g, 'body')


def bill(m):
    f = [feat('hole', .620, .205, .34, .13, .05, lip=.028), feat('hole', .620, .795, .34, .13, .05, lip=.028),
         feat('hatch', .80, .50, .34, .44, .08, w=.026, d=.022), feat('hatch', .445, .50, .34, .18, .06)]
    f += slots(.300, .50, 5, .075, .030, .13, 'u') + slots(.905, .20, 4, .060, .026, .15, 'u') + slots(.905, .80, 4, .060, .026, .15, 'u')
    g = shell(BILL, .040, .10, .035, su=[(.135, .022, .018), (.515, .024, .020), (.715, .024, .020)], feats=f, bead=.034, mat='red', label='bill')
    g.add(bolts_on(BILL, [(u, v) for u in (.17, .48, .55, .75) for v in (.12, .88)] + [(.96, v) for v in (.10, .36, .64, .90)], .013))
    # one big lamp set off-centre to the left, two small ones to the right
    F = BILL.frame(.735, .245, 0)
    L = fr(F[:3, 3] + v3(.02, -.02, .045), Z, (.16, -1, .06))
    g.add(lathe([(.070, -.20), (.118, -.13), (.126, -.02), (.126, .045), (.112, .055), (.106, .02, 'dark'), (.102, -.02)], 24, L, 'frame'))
    g.add(lens(L @ T(0, 0, .015), .088, .06, 'lens', 'bronze'))
    g.add(solid(Loft([F[:3, 3] + v3(-.01, .02, -.03), F[:3, 3] + v3(.01, .05, .05)], [(.085, .07), (.06, .05)], 3.0, x=X), 3, 14, .01, 'frame'))
    for d in (0, .10):
        F2 = BILL.frame(.735 - d * .25, .735 + d * .55, 0)
        L2 = fr(F2[:3, 3] + v3(0, -.01, .025), Z, (-.14, -1, .06))
        g.add(lens(L2, .038, .07, 'lens', 'steel', hood=.03))
    # pitot lance at the tip
    g.add(lathe([(.030, -.16), (.036, -.10), (.036, .0), (.024, .03), (.012, .05, 'steel'), (.011, .22, 'cream'), (.011, .30, 'red'), (.010, .38, 'cream'), (.010, .46, 'steel'), (.007, .58), (0, .60)], 12, frame((0, -4.0, .672), (0, -1, -.10)), 'bronze'))
    for s in (1, -1):                                        # canards low on the snout
        A = Arch([(s * .11, -3.02, .84), (s * .26, -2.95, .86), (s * .43, -2.82, .84)], Y, [(.17, .13), (.14, .10), (.06, .05)], [.008, .010, .006], 2.2, out=Z)
        g.add(shell(A, .022, .04, .05, bead=.018, mat='ivory', mat_in='ivory', label='canard_' + ('L' if s > 0 else 'R')))
        g.add(cyl(.022, -.06, .05, .006, 12, frame((s * .12, -3.0, .84), (s, 0, 0)), 'bronze'))
    m.put('Body', g, 'body')
    f = [feat('hatch', .44, .50, .40, .24, .07), feat('hole', .72, .50, .30, .30, .08, lip=.03)] + slots(.24, .50, 5, .07, .026, .10, 'u') + slots(.90, .50, 3, .07, .028, .20, 'u')
    g = shell(JAW, .035, .11, .04, su=[(.33, .022, .018), (.585, .022, .018)], feats=f, bead=.030, mat='ivory', label='jaw')
    g.add(bolts_on(JAW, [(u, v) for u in (.30, .36, .62, .95) for v in (.12, .88)], .013))
    g.add(pump(T(0, -.18, .62) @ R('X', 180), .065, .13, 'frame'))
    m.put('Body', g, 'body')


def cockpit(m):
    g = Geo()
    # tub: floor, firewall, side boxes with switches, pedals
    g.add(box(.88, 1.60, .05, .015, T(0, -.05, .80), 'frame'))
    for s in (1, -1):                                          # padded liner up to the coaming, stringers on it
        g.add(box(.022, 1.62, .47, .008, T(s * .452, -.02, 1.03) @ R('Y', s * 2), 'inner'))
        for z in (.90, 1.18):
            g.add(box(.020, 1.50, .022, .005, T(s * .437, -.02, z), 'frame'))
    g.add(box(.88, .03, .46, .01, T(0, .80, 1.03), 'frame'))
    g.add(box(.74, .05, .50, .02, T(0, -.86, 1.05), 'dark'))
    for i in range(6):
        g.add(box(.56, .035, .012, .004, T(0, -.70 + .10 * i, .830), 'steel'))
    for s in (1, -1):
        g.add(box(.085, .95, .16, .02, T(s * .405, -.10, 1.02), 'inner'))
        g.add(box(.075, .50, .03, .008, T(s * .402, -.22, 1.115), 'frame'))
        for i in range(4):
            g.add(cyl(.010, 0, .035, .003, 8, T(s * .402, -.40 + .07 * i, 1.13) @ R('X', 18 * (-1) ** i), 'chrome' if i % 2 else 'red'))
        g.add(cyl(.026, -.004, .016, .004, 14, T(s * .402, -.08, 1.13), 'bronze'))
        g.add(tube([(s * .16, -.62, .86), (s * .16, -.70, .92), (s * .16, -.73, 1.00)], .012, 8, 'steel', n=6))
        g.add(box(.12, .028, .10, .010, T(s * .16, -.735, 1.02) @ R('X', 25), 'rubber'))
    # dash
    D = fr((0, -.80, 1.345), (0, -.35, 1), (0, 1, .35))
    g.add(prism([(-.30, -.10), (.30, -.10), (.33, .02), (.22, .095), (-.22, .095), (-.33, .02)], .09, .012, D @ T(0, 0, -.07), 'frame'))
    for x, r in ((-.165, .052), (0, .068), (.165, .052)):
        g.add(lathe([(r * 1.18, .0), (r * 1.18, .030), (r * 1.0, .036), (r * .94, .016, 'ivory'), (0, .016)], 22, D @ T(x, .0, .015), 'bronze'))
        g.add(box(.006, r * .80, .004, .001, D @ T(x, 0, .034) @ R('Z', -40 + x * 300) @ T(0, r * .30, 0), 'red'))
        g.add(cyl(r * .13, .010, .030, .002, 10, D @ T(x, 0, .012), 'dark'))
    for i in range(5):
        g.add(cyl(.011, .012, .030, .003, 8, D @ T(-.12 + .06 * i, -.083, .012), ('red', 'amber', 'chrome', 'amber', 'chrome')[i]))
    # seat: rolled leather channels over a steel bucket
    P = Crv([(0, -.10, .955), (0, .10, .905), (0, .32, .900), (0, .50, .985), (0, .60, 1.18), (0, .665, 1.40), (0, .70, 1.56)])
    a, t = P.arc()
    for i in range(13):
        c = P(np.array([np.interp((i + .5) / 13, a, t)]))[0]
        w = .205 + .030 * sin(pi * min(i / 11, 1)) - (.05 if i > 10 else 0)
        g.add(solid(Loft([c + v3(-w, 0, .022), c + v3(-w * .55, 0, 0), c + v3(w * .55, 0, 0), c + v3(w, 0, .022)], [(.046, .042), (.054, .050), (.054, .050), (.046, .042)], 2.3, x=Y), 8, 14, .025, 'leather'))
    B = Arch([(0, .30, .835), (0, .56, .90), (0, .665, 1.15), (0, .728, 1.42), (0, .760, 1.63)], X, [.27, .29, .28, .26, .20], [-.04, -.05, -.05, -.05, -.04], 2.6, out=(0, 1, -.3), soft=.12)
    g.add(shell(B, .022, .10, .15, bead=.022, mat='green', label='bucket', feats=[feat('hole', .60, .50, .13, .26, .05, lip=0), feat('hole', .80, .50, .10, .20, .04, lip=0)]))
    g.add(solid(Loft([(-.13, .685, 1.685), (0, .675, 1.70), (.13, .685, 1.685)], [(.055, .075)] * 3, 2.4, x=Y), 4, 14, .03, 'leather'))
    for s in (1, -1):                                          # harness straps lying on the cushions, headrest posts
        g.add(rail([(s * .10, .735, 1.625), (s * .10, .655, 1.60), (s * .105, .605, 1.42), (s * .115, .545, 1.21), (s * .135, .455, 1.045), (s * .16, .33, .962), (s * .22, .30, .930)], .010, .045, 'canvas', 14, side=X))
        g.add(box(.058, .022, .05, .005, T(s * .112, .560, 1.27) @ R('X', 16), 'steel'))
        g.add(box(.050, .05, .018, .005, T(s * .145, .40, 1.010) @ R('X', 35), 'bronze'))
        g.add(cyl(.012, -.10, .06, .003, 8, T(s * .07, .715, 1.64), 'chrome'))
    # padded coaming round the opening
    for s in (1, -1):
        g.add(tube([(s * .30, -.835, 1.415), (s * .435, -.72, 1.335), (s * .475, -.30, 1.265), (s * .470, .40, 1.255), (s * .42, .80, 1.270), (s * .25, .90, 1.30)], .030, 10, 'leather', n=22))
    m.put('Body', g, 'body')

    # windscreen in a riveted frame
    g = shell(WS, .012, .10, 0, mat='visor', mat_in='visor', label='screen')
    for pts in ([(.01, .01), (.01, .5), (.01, .99)], [(.99, .01), (.99, .5), (.99, .99)], [(.01, .01), (.5, .01), (.99, .01)], [(.01, .99), (.5, .99), (.99, .99)], [(.01, .5), (.5, .5), (.99, .5)]):
        g.add(tube(list(WS.line(pts, 16)), .0135, 8, 'steel', smooth=False))
    m.put('Body', g, 'body')

    # control yoke
    g = tube([YOKE, YOKE + v3(0, .20, .13), YOKE + v3(0, .44, .20)], .022, 10, 'frame', n=8)
    c = YOKE + v3(0, .45, .205)
    g.add(cyl(.034, -.05, .05, .008, 14, frame(c, X), 'bronze'))
    g.add(tube([c + v3(-.27, .09, .05), c + v3(-.20, .02, .035), c + v3(-.06, 0, 0), c + v3(.06, 0, 0), c + v3(.20, .02, .035), c + v3(.27, .09, .05)], .014, 10, 'steel', n=18))
    for s in (1, -1):
        g.add(tube([c + v3(s * .225, .045, .043), c + v3(s * .29, .115, .055)], .021, 10, 'rubber', n=4))
        g.add(tube([c + v3(s * .16, -.02, .03), c + v3(s * .24, .01, .02), c + v3(s * .30, .07, .03)], .006, 6, 'chrome', n=8))
        g.add(tube([c + v3(s * .10, -.01, .0), c + v3(s * .17, -.10, -.03), c + v3(s * .12, -.22, -.06)], .008, 6, 'hose', n=10))
    g.add(box(.09, .035, .06, .010, frame(c + v3(0, .02, .05), (0, 1, .5)), 'frame'))
    m.put('Body', g, 'yoke')

    # flank panels
    for s, S in ((1, 'L'), (-1, 'R')):
        A = side_surf(s)
        f = [feat('hatch', .44, .60, .26, .44, .07), feat('hole', .42, .86, .24, .30, .07, lip=.03), feat('groove', .46, .33, .22, .30, .06)]
        f += slots(.46, .145, 4, .060, .26, .024, 'v')
        g = shell(A, .034, .10, .18, sv=[(.235, .022, .018), (.745, .022, .018)], feats=f, bead=.030, mat='red' if s > 0 else 'ivory', label='side_' + S)
        g.add(bolts_on(A, [(u, v) for u in (.16, .84) for v in (.20, .27, .71, .78)], .012))
        g.add(rung(A.frame(.30, .46, 0) @ R('Z', 90), .20, .05, .011))
        # footstep below
        g.add(tube([(s * .47, -.10, .66), (s * .60, -.10, .56), (s * .60, .16, .56), (s * .47, .16, .66)], .014, 8, 'steel', smooth=False))
        g.add(solid(Loft([(s * .60, -.08, .562), (s * .60, .14, .562)], [(.024, .020)] * 2, 3., x=X), 2, 10, .006, 'rubber'))
        m.put('Body', g, 'body')


def baggage(m):
    g = Geo()
    # bedroll lashed across behind the seat, jerrycan, water bottles
    g.add(solid(Loft([(-.44, 1.02, 1.37), (-.30, 1.02, 1.365), (0, 1.02, 1.375), (.30, 1.02, 1.365), (.44, 1.02, 1.37)], [(.105, .100), (.122, .115), (.116, .110), (.122, .115), (.105, .100)], 2.1, x=Y), 18, 22, .03, 'canvas'))
    g.add(lathe([(.10, 0), (.085, .012, 'leather'), (.075, .004, 'canvas'), (.055, .012), (.045, .004), (.025, .012), (0, .006)], 18, frame((.462, 1.02, 1.37), X), 'canvas'))
    for x in (-.28, .28):
        a = np.linspace(0, 2 * pi, 25)
        g.add(tube(np.stack([np.full(25, x), 1.02 + .127 * np.cos(a), 1.366 + .121 * np.sin(a)], 1), .012, 6, 'leather', smooth=False, caps=False))
        g.add(box(.045, .020, .05, .004, T(x, .897, 1.39), 'bronze'))
    g.add(box(.62, .30, .03, .01, T(0, 1.02, 1.235), 'frame'))
    for s in (1, -1):
        g.add(rail([(s * .30, .90, 1.235), (s * .34, 1.02, 1.05), (s * .32, 1.15, .98)], .03, .05, 'frame', 6))
    g.add(box(.13, .30, .36, .035, T(-.50, 1.15, 1.06) @ R('Y', -4), 'green'))
    g.add(box(.012, .22, .25, .006, T(-.572, 1.15, 1.06) @ R('Y', -4), 'green'))
    g.add(cyl(.030, 0, .05, .006, 14, T(-.49, 1.06, 1.24), 'bronze'))
    g.add(tube([(-.49, 1.13, 1.23), (-.49, 1.14, 1.28), (-.49, 1.24, 1.28), (-.49, 1.25, 1.23)], .011, 8, 'steel', smooth=False))
    for y in (1.02, 1.18):
        g.add(bottle(T(.49, y, .90), .068, .30, 'cream' if y < 1.1 else 'blue', 'leather'))
    # crook with the line's signal lantern
    g.add(tube([(.31, .92, 1.25), (.33, .95, 1.70), (.34, 1.02, 1.98), (.35, 1.14, 2.05), (.36, 1.24, 1.99)], .014, 8, 'bronze', n=20, collars=[.08]))
    g.add(lantern(T(.36, 1.24, 1.985), .50))
    # whip aerial with the unit's pennant
    base = v3(-.33, .94, 1.25)
    g.add(lathe([(.030, 0), (.034, .02), (.034, .07), (.020, .09), (.016, .16), (0, .165)], 12, T(*base), 'frame'))
    q = [base + v3(0, 0, .12), base + v3(-.01, .12, .75), base + v3(-.03, .40, 1.45)]
    g.add(tube(q, .006, 6, 'steel', n=14))
    c = Crv(q)
    top, low = c(np.array([c.t[-1] * .97]))[0], c(np.array([c.t[-1] * .85]))[0]
    s = np.linspace(0, 1, 12)
    wave = np.stack([.035 * np.sin(s * 7) * s, .62 * s, -.10 * s * s], 1)
    A = Loft(list((top + low) / 2 + wave), [((1 - .92 * x) * .085 + .004, .0035) for x in s], 4.0, x=Z)
    g.add(solid(A, 24, 8, .002, 'red'))
    m.put('Body', g, 'body')


def gun(m):
    g = Geo()
    g.add(solid(Loft([(-.36, GUN[1] + .02, 1.16), (GUN[0] + .07, GUN[1], GUN[2] - .01)], [(.10, .075), (.060, .055)], 3.2, x=Y), 4, 16, .012, 'frame'))
    g.add(bearing(frame(GUN + v3(.055, 0, 0), -X), .058, .05, 'bronze', 'frame', 6, False))
    m.put('Body', g, 'body')
    F = frame(GUN + v3(-.045, 0, .015), (0, -1, 0), X)
    cool = sum([[(.030, .42 + .07 * i), (.030, .455 + .07 * i), (.024, .460 + .07 * i), (.024, .485 + .07 * i)] for i in range(6)], [])
    g = lathe([(0, -.46), (.030, -.46), (.044, -.43), (.044, -.30), (.052, -.28), (.052, .06), (.046, .08), (.046, .30), (.036, .34), (.036, .40, 'steel')] + cool +
              [(.018, .86), (.017, 1.42), (.026, 1.43, 'dark'), (.030, 1.47), (.030, 1.62), (.024, 1.64), (.014, 1.64), (.012, 1.50, 'dark'), (0, 1.50)], 18, F, 'frame')
    g.add(box(.05, .10, .28, .010, F @ T(0, .045, -.12), 'frame'))
    g.add(lathe([(0, -.045), (.095, -.045), (.105, -.035), (.105, .035), (.095, .045), (.04, .045), (.035, .055), (0, .055)], 24, frame(GUN + v3(-.045, .10, .135), X), 'green'))     # drum
    g.add(tube(xf(F, [(.034, -.03, .30), (.046, -.04, .60), (.036, -.03, .95)]), .010, 8, 'bronze', n=8, collars=[0, 1]))
    g.add(box(.012, .03, .05, .003, F @ T(0, .065, .34), 'steel'))
    g.add(ring(.018, .024, -.004, .004, .001, 14, F @ T(0, .095, .06), 'steel'))
    g.add(tube(xf(F, [(0, -.03, -.44), (.0, -.10, -.50), (0, -.16, -.47)]), .014, 8, 'rubber', n=6))
    m.put('Body', g, 'gun')


def build(m):
    for f in (keelson, bill, cockpit, baggage, gun):
        f(m)
