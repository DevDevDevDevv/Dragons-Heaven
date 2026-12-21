"""Whimbrel: open radial engine and the ducted propeller behind it"""
from sp_common import *

DUCT = Loft([(0, 2.40, 1.24), (0, 2.56, 1.24), (0, 2.84, 1.24), (0, 3.12, 1.24)], [.800, .865, .872, .815], 2.0, x=X, phase=.25)


def engine(m):
    g = Geo()
    F = frame(ENG, Y, X)                     # Z = aft along the shaft
    g.add(lathe([(0, -.22), (.07, -.22), (.10, -.19), (.10, -.12), (.17, -.09), (.20, -.04), (.20, .06), (.23, .075), (.23, .11), (.17, .13), (.15, .22), (.115, .26), (.115, .34), (.135, .35, 'bronze'), (.135, .39), (.10, .40, 'frame'), (.085, .62), (.085, .78)], 30, F, 'frame'))
    g.add(bolt_ring(F @ T(0, 0, .11), .212, 14, .011))
    g.add(lathe([(.045, -.22), (.045, -.30), (.030, -.32), (0, -.32)], 14, F, 'bronze'))
    n = 7
    for k in range(n):
        C = F @ R('Z', 360 / n * k + 90) @ R('Y', 90)            # local Z = radial
        fins = sum([[(.062, .20 + .022 * i), (.078, .203 + .022 * i), (.078, .210 + .022 * i), (.062, .213 + .022 * i)] for i in range(8)], [])
        g.add(lathe([(.070, .17), (.085, .175), (.085, .195), (.062, .198)] + fins + [(.072, .385, 'bronze'), (.076, .40), (.076, .425), (.060, .440), (0, .445)], 18, C, 'steel'))
        for e in (-.034, .034):                                    # pushrods and rocker boxes
            g.add(tube(xf(C, [(.10, e * .6, .13), (.092, e, .28), (.070, e * 1.1, .415)]), .0085, 6, 'chrome', n=6))
        g.add(box(.085, .085, .035, .010, C @ T(.028, 0, .440), 'red' if k in (0, 3) else 'frame'))
        g.add(tube(xf(C, [(-.06, 0, .395), (-.115, 0, .40), (-.150, 0, .37)]), .021, 10, 'bronze', n=6))
        g.add(tube(xf(C, [(.0, .062, .42), (-.03, .10, .34), (-.09, .10, .23)]), .0055, 5, 'hosered', n=8))
    a = np.linspace(0, 2 * pi, 49)                                  # collector ring and two long tail pipes
    g.add(tube(xf(F @ T(0, 0, .155), np.stack([.365 * np.cos(a), .365 * np.sin(a), np.zeros(49)], 1)), .034, 12, 'bronze', smooth=False, caps=False))
    for s in (1, -1):
        P = [(s * .24, 1.80, .90), (s * .31, 1.98, .72), (s * .42, 2.30, .56), (s * .50, 2.80, .46), (s * .53, 3.30, .46)]
        g.add(tube(P, .040, 14, 'bronze', n=26, collars=[.30, .62]))
        g.add(lathe([(.040, -.02), (.056, 0), (.060, .16), (.052, .17), (.046, .02, 'dark'), (0, .0)], 16, frame(P[-1], v3(*P[-1]) - v3(*P[-2])), 'steel'))
        # oil cooler and magneto
        g.add(finbox(frame((s * .335, 1.50, .86), (s, 0, -.1), Y), .20, .16, .045, 6, 'bronze'))
        g.add(servo(frame((s * .060, 1.535, 1.215), (s * .62, -.50, .60)), .040, .12, 'green' if s > 0 else 'frame', 'bronze'))
        # engine bearers and the two booms to the duct
        g.add(rail([(s * .34, .95, 1.00), (s * .30, 1.36, 1.02), (s * .17, 1.52, 1.12)], .035, .060, 'frame', 8))
        g.add(rail([(s * .24, 1.30, .78), (s * .34, 1.90, .66), (s * .42, 2.50, .545)], .032, .060, 'frame', 10))
    g.add(rail([(0, 1.9, .90), (0, 2.2, .66), (0, 2.52, .44)], .05, .07, 'frame', 8, side=X))
    # tail skid
    g.add(rail([(0, 2.52, .40), (0, 2.90, .30), (0, 3.25, .31), (0, 3.45, .40)], .016, .085, 'steel', 12, side=X))
    g.add(box(.10, .22, .07, .015, T(0, 2.56, .40), 'frame'))
    m.put('Tail', g, 'body')


def duct(m):
    f = [feat('hatch', .46, .25, .26, .40, .07), feat('hatch', .46, .75, .26, .40, .07), feat('plate', .47, .415, .18, .26, .04, h=.016), feat('groove', .47, .585, .24, .30, .06)]
    f += slots(.50, .11, 5, .075, .26, .030, 'v') + slots(.50, .89, 5, .075, .26, .030, 'v')
    g = shell(DUCT, .030, .12, 0, su=[(.16, .020, .016), (.80, .020, .016)], feats=f, bead=.034, mat='ivory', closed=True, label='duct')
    for k in range(12):
        g.add(bolt(DUCT.frame(.08, (k + .5) / 12, 0), .013, washer=False))
    M = frame((0, 0, 1.24), Y, X)
    # lining with a bright lip
    g.add(lathe([(.800, 2.405), (.770, 2.43), (.752, 2.50), (.748, 2.62), (.752, 2.95), (.775, 3.11), (.80, 3.118)], 56, M, 'inner'))
    for z in (2.56, 2.98):
        g.add(ring(.728, .756, z - .016, z + .016, .005, 56, M, 'bronze'))
    # struts: five ahead of the blades, hub gearbox, four behind
    g.add(lathe([(.085, 2.40), (.13, 2.42), (.150, 2.46), (.150, 2.56), (.12, 2.59), (.06, 2.60)], 26, M, 'frame'))
    g.add(bolt_ring(M @ T(0, 0, 2.46) @ R('X', 180), .14, 8, .010))

    def spoke(deg, y0, y1, y2, c, t):
        p = [xf(M, v3(r * cos(radians(deg)), r * sin(radians(deg)), y)) for r, y in ((.11, y0), (.45, y1), (.78, y2))]
        return solid(Loft(p, [(c, t), (c * .85, t * .75), (c, t)], 2.4, x=Y), 8, 12, .004, 'steel')
    for k in range(5):
        g.add(spoke(90 + 72 * k, 2.52, 2.50, 2.49, .052, .016))
    g.add(lathe([(.055, 2.985), (.115, 2.99), (.120, 3.06), (.095, 3.14), (.050, 3.24), (0, 3.28)], 26, M, 'red'))
    for k in range(4):
        g.add(spoke(45 + 90 * k, 3.03, 3.04, 3.05, .050, .014))
    # dorsal fin with the tail lamp
    A = Arch([(0, 2.72, 2.09), (0, 2.92, 2.255), (0, 3.12, 2.42)], Y, [(.30, .22), (.205, .16), (.11, .10)], [.008, .010, .006], 2.2, out=X)
    g.add(shell(A, .026, .04, .07, bead=.020, mat='red', mat_in='red', label='dorsal'))
    g.add(box(.07, .40, .05, .012, T(0, 2.74, 2.105), 'frame'))
    g.add(lathe([(.024, -.05), (.034, -.03), (.034, .02), (.028, .025, 'amber'), (.022, .055), (0, .068)], 14, frame((0, 3.235, 2.36), Y), 'frame'))
    m.put('Tail', g, 'body')

    for b, y, n, sg in (('prop_a', 2.685, 7, 1), ('prop_b', 2.880, 6, -1)):
        g = lathe([(.045, y - .05), (.115, y - .05), (.125, y - .03), (.125, y + .04), (.10, y + .05), (.045, y + .05)], 22, M, 'bronze')
        for k in range(n):
            B = M @ T(0, 0, y) @ R('Z', 360 / n * k)
            g.add(blade(B, .11, .728, .13, .165, sg * 58, sg * 24, .015, 'steel'))
            g.add(cyl(.022, .10, .16, .004, 10, B @ R('Y', 90), 'frame'))
        m.put('Tail', g, b)

    # ---- rudders in the wash, and the trim plane between them
    for s, S in ((1, 'L'), (-1, 'R')):
        p = RUD[s]
        A = Arch([(p[0], p[1], .60), (p[0], p[1] + .02, .95), (p[0], p[1] + .02, 1.24), (p[0], p[1] + .02, 1.53), (p[0], p[1], 1.88)], Y, [(.05, .20), (.07, .30), (.075, .32), (.07, .30), (.05, .20)], [.012, .016, .018, .016, .012], 2.0, out=(s, 0, 0))
        g = shell(A, .030, .05, .07, bead=.022, mat='blue' if s > 0 else 'ivory', mat_in='blue' if s > 0 else 'ivory', label='rudder_' + S, su=[(.5, .018, .015)], feats=[feat('groove', .26, .58, .22, .14, .04), feat('hatch', .74, .58, .22, .14, .04)])
        g.add(cyl(.016, -.72, .72, .005, 12, T(*p), 'steel'))
        m.put('Tail', g, 'rudder_' + S)
        g = Geo()
        for z in (.585, 1.895):
            g.add(bearing(T(p[0], p[1], z), .034, .045, 'bronze', 'frame', 5, False))
            dz = .10 if z < 1 else -.10
            g.add(rail([(p[0], p[1], z), (p[0] * 1.06, p[1] - .07, z), (p[0] * 1.12, 3.03, z + dz * .25)], .025, .045, 'frame', 6, side=X))
        m.put('Tail', g, 'body')
    A = Arch([(-.25, 3.22, 1.24), (0, 3.22, 1.24), (.25, 3.22, 1.24)], Y, [(.04, .20), (.05, .22), (.04, .20)], [.010, .012, .010], 2.0, out=Z)
    g = shell(A, .024, .045, .04, bead=.018, mat='ivory', mat_in='ivory', label='trim')
    g.add(cyl(.013, -.29, .29, .004, 10, frame((0, 3.215, 1.228), X), 'steel'))
    m.put('Tail', g, 'trim')


def build(m):
    engine(m)
    duct(m)
