"""Breakwater: the main gun. Local frame: Z along the bore, Y up, origin on the trunnion"""
from ht_common import *

GM = fr(GP, Z, -Y)
JACKET = Loft([(0, 0, 1.18), (0, 0, 1.50), (0, 0, 2.60), (0, 0, 3.46)], [.30, .292, .262, .238], 2.15, x=X, phase=.25)
MANT = Loft([(0, -.01, .34), (0, 0, .70), (0, .01, 1.02), (0, .01, 1.22)], [(.50, .345), (.475, .36), (.41, .33), (.345, .30)], 3.0, x=X, phase=.25)


def build(m):
    # ---- cradle, breech and mantlet: everything that elevates
    g = Geo()
    g.add(solid(Loft([(0, 0, -.60), (0, 0, -.20), (0, 0, .50), (0, 0, .95)], [(.30, .26), (.34, .30), (.34, .30), (.28, .26)], 3.6, x=X), 8, 20, .02, 'frame'))
    g.add(cyl(.11, -.49, .49, .016, 22, R('Y', 90), 'steel'))
    for z in (-.44, .24):
        g.add(box(.76, .68, .09, .02, T(0, 0, z), 'frame'))
        for a in (-1, 1):
            for b in (-.22, 0, .22):
                g.add(bolt(T(a * .38, b, z) @ R('Y', 90 * a), .021, washer=False))
    # sliding breech: ring, block, crank, loading tray
    g.add(box(.60, .56, .46, .05, T(0, 0, -.86), 'frame'))
    g.add(box(.22, .66, .28, .02, T(0, .03, -.90), 'steel'))
    g.add(lathe([(0, 0), (.17, 0), (.17, .05), (.13, .08), (.085, .08), (.07, .04, 'dark'), (0, .04)], 20, T(0, 0, -1.09) @ R('X', 180), 'steel'))
    g.add(tube([(.30, .06, -.88), (.40, .06, -.88), (.44, .06, -1.02), (.44, .06, -1.22)], .022, 8, 'steel'))
    g.add(lathe([(0, 0), (.034, .01), (.040, .07), (.030, .13), (0, .14)], 10, T(.44, .06, -1.20) @ R('X', 180), 'red'))
    # mantlet
    s = shell(MANT, .060, .12, 0, su=[(.80, .028, .024)], feats=[feat('hatch', .42, .25, .30, .34, .07), feat('hatch', .42, .75, .30, .34, .07)], bead=.048, mat='ivory', closed=True, label='mantlet')
    s.add(bolts_on(MANT, [(.90, v) for v in (.06, .19, .31, .44, .56, .69, .81, .94)], .020))
    g.add(s)
    g.add(lathe([(.17, 1.04), (.30, 1.05), (.325, 1.08), (.325, 1.17), (.30, 1.20), (.17, 1.20)], 30, None, 'bronze'))
    # recoil gear: two big recuperators on top, buffer below
    for x in (-.17, .17):
        F = T(x, .425, -.52)
        g.add(lathe([(0, 0), (.075, 0), (.088, .02), (.088, .14), (.078, .16), (.078, 1.02), (.092, 1.04), (.092, 1.16), (.078, 1.18), (.078, 2.10), (.096, 2.13), (.096, 2.30), (.076, 2.33), (.052, 2.33), (0, 2.33)], 18, F, 'frame'))
        g.add(bolt_ring(F @ T(0, 0, 2.33), .068, 6, .010))
        g.add(tube(xf(F, [(0, .08, .20), (0, .118, .26), (0, .118, 1.92), (0, .08, 1.98)]), .016, 6, 'bronze', smooth=False))
    for z in (-.40, .30, .92, 1.62):
        g.add(box(.46, .13, .07, .016, T(0, .42, z), 'steel'))
    g.add(prism([(-.12, .29), (.12, .29), (.17, .42), (-.17, .42)], .10, .012, T(0, 0, .25), 'frame'))
    # ranging tube on the right of the jacket
    g.add(lathe([(0, .62), (.050, .62), (.056, .64), (.056, 1.60), (.044, 1.62), (.044, 2.22), (.056, 2.24), (.056, 2.34), (.040, 2.35), (.034, 2.28, 'dark'), (0, 2.28)], 14, T(-.40, .18, 0), 'steel'))
    for z in (.80, 1.46):
        g.add(box(.18, .09, .06, .012, T(-.33, .17, z), 'frame'))
    # ---- slotted cooling jacket over the barrel
    fs = []
    for i, u in enumerate((.20, .40, .60, .80)):
        for j in range(6):
            fs.append(feat('hole', u, (j + .5) / 6, .30, .092, .044, lip=.0))
    g.add(shell(JACKET, .030, .16, 0, su=[(.065, .022, .016), (.935, .022, .016)], feats=fs, bead=.026, mat='cream', closed=True, label='jacket', mat_in='dark'))
    for z in (1.24, 2.31, 3.43):
        r = np.interp(z, [1.18, 1.5, 2.6, 3.46], [.30, .292, .262, .238])
        g.add(ring(r - .02, r + .030, z - .038, z + .038, .010, 30, None, 'bronze'))
    # pipes slung under the jacket
    for x, r, mt in ((-.07, .026, 'bronze'), (.0, .020, 'hosered'), (.07, .026, 'steel')):
        g.add(tube([(x, -.30, .70), (x, -.36, 1.24), (x, -.335, 2.2), (x, -.305, 3.2), (x, -.22, 3.36)], r, 8, mt, n=18, collars=[0, 1]))
    for z, y in ((1.50, -.345), (2.31, -.325), (3.04, -.305)):
        g.add(box(.25, .06, .05, .010, T(0, y, z), 'frame'))
    # elevation lugs
    for s_ in (1, -1):
        q = CYL['elev_' + sd(s_)]['b']
        p = np.linalg.inv(GM) @ np.append(q, 1)
        g.add(lug(p[:3], X, (0, 1, 0), .050, .070, .020, .10))
        g.add(box(.16, .07, .16, .014, T(s_ * .36, p[1] + .12, p[2]), 'frame'))
    m.put('Gun', g.xf(GM), 'gun')
    for S in 'LR':
        put_cyl(m, 'elev_' + S, 'Turret', 'Gun')

    # ---- recoiling barrel
    P = [(0, -.55), (.13, -.55), (.13, 1.0), (.165, 1.02), (.165, 3.44), (.185, 3.47), (.185, 3.62), (.150, 3.66), (.150, 3.80, 'frame'), (.175, 3.84), (.205, 3.92), (.215, 4.10), (.215, 4.38), (.205, 4.50), (.175, 4.60), (.150, 4.64), (.146, 4.70, 'steel')]
    z, r = 4.70, .146
    for b in ('ivory', 'red', 'ivory', 'red', 'ivory'):
        P += [(r, z + .004, b), (r - .003, z + .24, b)]
        z += .24
        r -= .0045
    P += [(r, z + .01, 'steel'), (r - .004, 6.10), (.168, 6.14, 'frame'), (.215, 6.17), (.232, 6.22), (.232, 6.34), (.215, 6.37), (.150, 6.40), (.150, 6.52), (.215, 6.55), (.232, 6.58), (.232, 6.66), (.215, 6.69), (.150, 6.72), (.150, 6.82),
          (.210, 6.85), (.224, 6.88), (.224, 7.04), (.200, 7.09), (.112, 7.09), (.104, 7.06), (.098, 6.70, 'dark'), (0, 6.70)]
    g = lathe(P, 30, None, 'steel')
    for zz in (6.46, 6.77):
        for k in range(4):
            g.add(box(.085, .055, .16, .010, R('Z', 45 + 90 * k) @ T(.178, 0, zz), 'frame'))
    g.add(bolt_ring(T(0, 0, 7.09), .160, 8, .016))
    g.add(bolt_ring(T(0, 0, 4.24) @ R('Z', 0), .0, 0) if False else Geo())
    for k in range(6):
        g.add(bolt(R('Z', 60 * k + 30) @ T(.213, 0, 4.24) @ R('Y', 90), .020))
    # yoke that ties the barrel to the recuperator rods
    g.add(ring(.15, .215, 3.50, 3.60, .014, 26, None, 'bronze'))
    g.add(box(.48, .24, .10, .022, T(0, .34, 3.55), 'frame', taper=(1, 1)))
    for x in (-.17, .17):
        g.add(cyl(.040, 1.0, 3.52, .008, 14, T(x, .425, 0), 'chrome'))
        g.add(bolt(T(x, .425, 3.60), .036))
    m.put('Gun', g.xf(GM), 'barrel')
