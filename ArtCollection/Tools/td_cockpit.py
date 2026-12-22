"""Theodolite cockpit: the plumb bob. A gondola with a many-paned nose hangs under the base on a swing frame, always level because a chain ties
its axle to a sprocket that never turns. To let the pilot in, the frame swings out between the front legs and down to the ground while its
brass-tipped weight comes up behind; the left side then opens in two leaves, the upper one a wing, the lower one a gangway with a hoop to
hold on to, and the chair turns to the door. Sized for a pilot of 1.70 m."""
from td_common import *

c = lambda x, y, z: SEAT + v3(x, y, z)                            # points about the pilot's hip
A0, A1 = DOOR_Y
V0, VM, VB = DOOR_VT, DOOR_VM, DOOR_VB
hp_ = lambda y, v, h=0.: HULL.at(uq(y), v % 1., h)
FX = .40                                                          # the fork's arms stand here


def skin(m):
    """the gondola's own plates: a ring behind the door, the side and belly opposite it, the nose with its eight panes"""
    A = Sub(HULL, (0, uq(A0 + .006)), (0, 1))
    g = shell(A, .046, .13, 0, closed=True, bead=.036, mat='cream', label='podaft',
              feats=[feat('hatch', .55, .74, .24, .44, .07), feat('groove', .55, .52, .26, .50, .07), feat('groove', .55, .02, .24, .40, .07)] + slots(.55, .26, 5, .085, .16, .032, 'v'))
    for v in np.arange(0, 1, 1 / 12):
        g.add(bolt(A.frame(.90, v, .002), .020))
        g.add(bolt(A.frame(.10, v, .002), .018))
    m.put('Cockpit.Pod_Aft_Armor', g, 'pod')
    B_ = Sub(HULL, (uq(A0 - .006), uq(A1 + .006)), (VB - 1 + .003, V0 - .003))
    q = lambda v: (v - (VB - 1 + .003)) / (V0 - VB + 1 - .006)
    f = [feat('hole', .44, q(.300), .62, .36, .12, lip=.034), feat('hatch', .82, q(.275), .24, .40, .08), feat('groove', .40, q(.150), .56, .34, .10), feat('groove', .40, q(-.010), .60, .40, .10),
         feat('groove', .5, q(.460), .80, .26, .09)] + slots(.82, q(.140), 5, .072, .15, .030, 'v')
    g = shell(B_, .046, .13, .05, bead=.036, mat='green', label='podside', su=[(.665, .022, .018)], feats=f)
    for u in (.04, .30, .60, .96):
        for v in (q(-.09), q(.07), q(.21), q(.40), q(.505)):
            g.add(bolt(B_.frame(u, v, .002), .020))
    m.put('Cockpit.Pod_Side_Armor', g, 'pod')
    m.put('Cockpit.Pod_Side_Glass', shell(Offset(Sub(HULL, (uq(-.885), uq(-1.565)), (.262, .338)), -.018), .010, .05, .08, mat='visor', mat_in='visor', label=''), 'pod')
    N_ = Sub(HULL, (uq(A1 - .006), uq(-2.86)), (0, 1))
    f = [feat('hole', .44, k / 8, .46, .285 if k not in (0, 4) else .30, .085, lip=.026) for k in range(8)]
    g = shell(N_, .040, .075, 0, closed=True, bead=.034, mat='cream', label='podnose', feats=f)
    for k in range(8):
        for u in (.06, .84):
            g.add(bolt(N_.frame(u, (k + .5) / 8, .002), .017))
    m.put('Cockpit.Pod_Nose_Armor', g, 'pod')
    m.put('Cockpit.Pod_Nose_Glass', shell(Offset(Sub(HULL, (uq(-2.10), uq(-2.74)), (0, 1)), -.016), .010, .06, 0, closed=True, bead=0, mat='visor', mat_in='visor', label=''), 'pod')
    # the eye at the tip
    F = frame(pd(0, -2.845, -.078), (0, -1, -.16), X)
    g = lathe([(.24, -.04), (.29, -.03), (.315, .0), (.315, .05), (.285, .085), (.215, .085), (.205, .045, 'dark'), (.19, .025, 'lens'), (.11, .066), (0, .082)], 40, F, 'bronze')
    g.add(bolt_ring(F @ T(0, 0, .083), .250, 12, .013))
    for a in (60, 180, 300):
        g.add(box(.05, .05, .05, .010, F @ R('Z', a) @ T(.330, 0, .02), 'steel'))
    m.put('Cockpit.Pod_Nose_Eye', g, 'pod')


def bones_(m):
    """ribs, keel, door frame, skids: what the plates are bolted to"""
    g = Geo()
    for y in (-.30, A0 + .02, A1 - .03):
        vs = np.linspace(0, 1, 41)
        g.add(solid(Loft([hp_(y, v % 1., -.070) for v in vs], [(.030, .026)] * 41, 3.6, x=tuple(Y)), 46, 8, .006, 'frame'))
    for k in range(8):                                           # bars between the panes
        P = [hp_(y, (k + .5) / 8, -.060) for y in np.linspace(-2.06, -2.80, 7)]
        g.add(solid(Loft(P, [(.022, .024)] * 7, 3.6, x=X if k in (0, 3, 4, 7) else Z), 10, 8, .006, 'frame'))
    for v in (.10, .20, .39):                                    # stringers on the closed side
        g.add(solid(Loft([hp_(y, v, -.068) for y in np.linspace(-.28, -2.02, 9)], [(.024, .024)] * 9, 3.6, x=Z), 14, 8, .006, 'frame'))
    m.put('Cockpit.Pod_Ribs', g, 'pod')
    # the frame of the doorway, with its seal, and a grab bar at either side
    g = Geo()
    for v in (V0 - .012, VB + .012):
        P = [hp_(y, v, -.060) for y in np.linspace(A0, A1, 9)]
        g.add(solid(Loft(P, [(.030, .036)] * 9, 3.6, x=X if v < .6 else Z), 14, 8, .008, 'steel'))
        g.add(tube([p + (v3(.020, 0, -.030) if v < .6 else v3(.030, 0, .024)) for p in P], .014, 7, 'rubber', n=20))
    for y in (A0 + .012, A1 - .012):
        vs = np.linspace(V0, VB, 13)
        g.add(solid(Loft([hp_(y, v, -.050) for v in vs], [(.030, .036)] * 13, 3.6, x=tuple(Y)), 20, 8, .008, 'steel'))
        g.add(tube([hp_(y + (-.036 if y > -1 else .036), v, -.030) for v in vs], .013, 7, 'rubber', n=26))
    for y, e in ((A0, 1), (A1, -1)):
        P = [hp_(y - e * .02, .655, -.09), hp_(y - e * .02, .660, -.17), hp_(y - e * .02, .740, -.17), hp_(y - e * .02, .745, -.09)]
        g.add(tube(P, .014, 9, 'red', smooth=False))
    m.put('Cockpit.Door_Frame_Handrail', g, 'pod')
    # skids under the belly, and a towing eye
    g = Geo()
    for s in (-1, 1):
        P = [pd(s * .27, y, z) for y, z in ((-.46, -.800), (-.62, -.880), (-1.2, -.905), (-1.8, -.890), (-2.08, -.800))]
        g.add(solid(Loft(P, [(.034, .016)] * 5, 3.4, x=X), 18, 8, .006, 'steel'))
        for y in (-.70, -1.25, -1.78):
            g.add(beam(pd(s * .27, y, -.89), hp_(y, .055 if s < 0 else .945, -.02), (.018, .040), x=X, nu=2, nv=8, cap=.004))
    m.put('Cockpit.Pod_Skids', g, 'pod')


def pivot(m):
    """the axle the gondola hangs from, its casting on the after bulkhead, and the sprocket of the levelling chain"""
    O_ = [HULL.at(.012, v) - PV for v in np.arange(0, 1, 1 / 40)]
    g = prism([(p[0] * .97, p[2] * .97) for p in O_], .045, .010, pl(pd(0, -.115, 0), X, Z), 'frame', mid=True)
    g.add(solid(Loft([pd(0, -.09, .02), pd(0, -.05, .01), pd(0, .02, 0)], [(.33, .36), (.28, .26), (.22, .135)], 3.0, x=X), 6, 24, .02, 'frame'))
    for x in (-.30, -.12, .12, .30):
        g.add(prism([(-.34, 0), (.34, 0), (.10, .10), (-.10, .10)], .030, .006, pl(pd(x, -.09, .0), Z, Y), 'frame', mid=True))
    g.add(cyl(.070, -.70, .70, .010, 22, frame(PV, X, Z), 'chrome'))
    for s in (-1, 1):
        g.add(cyl(.115, .22, .33, .010, 24, frame(PV, X * s, Z), 'bronze'))
        g.add(lathe([(.0, .70), (.055, .70), (.105, .69), (.105, .735), (.06, .75), (0, .75)], 20, frame(PV, X * s, Z), 'steel'))
    for x, z in ((-.40, .30), (.40, .30), (-.38, -.38), (.38, -.38), (0, .52), (0, -.55)):
        g.add(bolt(frame(pd(x, -.090, z), Y, Z), .024))
    g.add(junction(pl(pd(-.26, -.088, -.42), X, Z) @ R('X', 0), .24, .18, .08, 'frame', 'red'))
    m.put('Cockpit.Pod_Axle', g, 'pod')
    m.put('Cockpit.Access_Sprocket_Pod', sprocket(PV), 'pod')


CHX, CHR = .535, .185                                             # the chain: how far out, and the radius it runs at


def sprocket(o):
    F = frame(o + X * CHX, X, Z)
    g = lathe([(.072, -.030), (.10, -.030), (.11, -.014), (.150, -.012), (.160, -.014), (.160, .014), (.150, .012), (.11, .014), (.10, .030), (.072, .030)], 30, F, 'steel')
    for i in range(18):
        g.add(prism([(-.018, 0), (.018, 0), (.008, .030), (-.008, .030)], .018, .003, F @ R('Z', 20 * i) @ T(0, .152, 0), 'steel', mid=True))
    for i in range(5):
        g.add(lathe([(.017, .010), (.021, .015), (.013, .016), (.012, -.01, 'dark'), (0, -.01)], 10, F @ R('Z', 72 * i) @ T(.128, 0, 0), 'bronze'))
    return g


def swing(m):
    a, b = SW, PV
    D = unit(b - a)
    g = Geo()
    for s in (-1, 1):
        p = X * s * FX
        g.add(beam(a + p, b + p, (.045, .150), (.040, .100), x=X, nu=14, nv=12, cap=.012, n=4, mid=(.042, .120)))
        for q, r in ((a, .185), (b, .135)):
            g.add(lathe([(.072, -.062), (r - .02, -.062), (r, -.045), (r, .045), (r - .02, .062), (.072, .062)], 30, frame(q + p, X, Z), 'steel'))
        for t in np.arange(.42, SWR - .3, .34):                  # lightening holes with pressed rims
            r = float(np.interp(t, (0, SWR), (.082, .052)))
            for e in (-1, 1):
                g.add(lathe([(r * 1.32, -.006), (r * 1.32, .010), (r * 1.05, .016), (r * .95, -.02, 'dark'), (0, -.02)], 18, frame(a + D * t + p + X * e * .043, X * e, Z), 'steel'))
        g.add(tube([a + p + v3(s * .02, .12, .16), a + p + v3(s * .055, .13, .6), a + p + v3(s * .055, .115, 1.8), b + p + v3(s * .05, .11, -.34), b + p + v3(-s * .06, .10, -.16)], .020, 8, 'hosered' if s < 0 else 'hose', rib=.027, collars=[.05, .28, .55, .82]))
    for t, r in ((.62, .040), (1.52, .036), (2.42, .034)):
        g.add(cyl(r, -FX, FX, .006, 14, frame(a + D * t, X, Z), 'steel'))
        for s in (-1, 1):
            g.add(cyl(r * 1.6, FX - .085, FX - .04, .006, 14, frame(a + D * t, X * s, Z), 'frame'))
    for t0, t1 in ((.62, 1.52), (1.52, 2.42)):
        for s in (-1, 1):
            p0, p1 = a + D * (t0 + .06) + X * s * (FX - .07), a + D * (t1 - .06) - X * s * (FX - .07)
            g.add(cyl(.012, 0, float(np.linalg.norm(p1 - p0)), .003, 8, frame(p0 + Y * s * .012, p1 - p0), 'steel'))
    g.add(cyl(.105, -.34, .34, .010, 24, frame(a, X, Z), 'frame'))
    m.put('Cockpit.Access_Swing_Fork', g, 'swing')
    # painted fairings down the front of both arms
    for s, S_, mt in ((-1, 'R', 'red'), (1, 'L', 'green')):
        A = Arch([a + D * t + X * s * FX + Y * -(.135 - .012 * t) for t in (.42, .90, 1.7, 2.35, 2.74)], X, [.055, .095, .090, .080, .045], [.02, .10, .10, .09, .02], n=2.3, out=(0, -1, 0), amax=[70, 84, 84, 84, 70])
        k = shell(A, .028, .11, .10, bead=.024, mat=mt, label='fork' + S_, su=[(.55, .018, .014)], feats=[feat('groove', .30, .5, .46, .10, .035), feat('groove', .78, .5, .34, .09, .035)])
        for u in (.08, .50, .60, .93):
            k.add(bolt(A.frame(u, .5, .002), .016))
        m.put(f'Cockpit.Access_Swing_Fairing_{S_}_Armor', k, 'swing')
    # the weight: a surveyor's plumb bob of red lead and brass
    g = Geo()
    for s in (-1, 1):
        g.add(beam(a + X * s * .20, a + v3(s * .10, 0, -.86), (.050, .100), (.045, .060), x=X, nu=5, nv=10, cap=.012))
    F = frame(a, -Z, X)
    g.add(lathe([(0, .78), (.15, .78), (.17, .80), (.17, .88), (.12, .92), (.105, .96)], 34, F, 'steel'))
    g.add(lathe([(.105, .94), (.23, .96), (.31, 1.01), (.345, 1.08), (.350, 1.16, 'cream'), (.340, 1.25, 'cream'), (.318, 1.34, 'red'), (.270, 1.47, 'red'), (.205, 1.60, 'red')], 44, F, 'red'))
    g.add(lathe([(.200, 1.585), (.222, 1.60), (.222, 1.63), (.185, 1.65), (.135, 1.74), (.075, 1.84), (.022, 1.93), (0, 1.945)], 36, F, 'bronze'))
    for z in (1.08, 1.34):
        r = float(np.interp(z, (1.08, 1.34), (.347, .320)))
        g.add(ring(r - .02, r + .012, z - .014, z + .014, .004, 44, F, 'steel'))
    g.add(bolt_ring(F @ T(0, 0, .885) @ R('Y', 0), .145, 8, .013))
    m.put('Cockpit.Access_Swing_Weight', g, 'swing')
    # the chain, round both sprockets
    g = Geo()
    n = 104
    L1, L2 = SWR, pi * CHR
    for i in range(n):
        s = (i + .5) / n * 2 * (L1 + L2)
        if s < L1:
            p, d = a + D * s + Y * CHR, D
        elif s < L1 + L2:
            t = (s - L1) / CHR
            p, d = b + Y * CHR * cos(t) + D * CHR * sin(t), -Y * sin(t) + D * cos(t)
        elif s < 2 * L1 + L2:
            p, d = b - D * (s - L1 - L2) - Y * CHR, -D
        else:
            t = (s - 2 * L1 - L2) / CHR
            p, d = a - Y * CHR * cos(t) - D * CHR * sin(t), Y * sin(t) - D * cos(t)
        F = frame(p + X * CHX, X, d)
        if i % 2:
            for e in (-1, 1):
                g.add(prism(link2d((-.026, 0), .017, (.026, 0), .017, .72, 5), .007, .001, F @ T(0, 0, e * .020 - .0035), 'steel'))
        else:
            g.add(prism(link2d((-.026, 0), .016, (.026, 0), .016, .72, 5), .022, .002, F @ T(0, 0, -.011), 'frame'))
    m.put('Cockpit.Access_Swing_Chain', g, 'swing')


def gantry(m):
    """what stays with the base: the frame that holds the swing's shaft, the motor that turns it, and two hooks that keep the gondola up"""
    g = Geo()
    for s in (-1, 1):
        h = v3(s * .70, SW[1], SW[2])
        g.add(beam((s * .52, -.16, 6.00), h, (.060, .120), (.050, .090), x=X, nu=8, nv=12, cap=.014, n=4))
        g.add(beam((s * .50, .62, 5.92), h, (.050, .090), (.045, .075), x=X, nu=8, nv=12, cap=.014, n=4))
        p, q = v3(s * .60, -.70, 5.02), v3(s * .58, -.36, 4.84)
        g.add(cyl(.024, 0, float(np.linalg.norm(q - p)), .004, 10, frame(p, q - p), 'steel'))
        g.add(lathe([(.075, -.055), (.19, -.055), (.21, -.035), (.21, .035), (.19, .055), (.075, .055)], 30, frame(h, X, Z), 'frame'))
        g.add(bolt_ring(frame(h + X * s * .055, X * s, Z), .155, 8, .016))
        for y, z in ((-.16, 6.02), (.62, 5.94)):
            g.add(box(.22, .24, .06, .014, T(s * .51, y, z), 'steel'))
    g.add(cyl(.072, -.78, .80, .010, 22, frame(SW, X, Z), 'chrome'))
    g.add(cyl(.028, -.60, .60, .004, 10, T(0, .02, 5.62) @ R('Y', 90) @ T(0, 0, 0), 'steel'))
    m.put('Torso.Swing_Gantry', g, 'hull')
    m.put('Cockpit.Access_Sprocket_Base', sprocket(SW), 'hull')
    g = gearcase(frame(SW - X * .77, -X, Z), (0, 0), .24, (-.36, -.16), .15, .20)
    g.add(servo(frame(SW + v3(-.92, -.16, -.36), (0, .3, -1), X), .12, .46))
    g.add(tube([SW + v3(-.92, .02, -.30), SW + v3(-.98, .32, .0), SW + v3(-.84, .62, .72), (-.66, .10, 5.40), (-.56, .30, 5.86)], .024, 8, 'hosered', rib=.032, collars=[.04, .5, .96]))
    m.put('Internals.Swing_Motor', g, 'hull')
    g = Geo()
    for s in (-1, 1):                                            # receivers: a jaw open to the front, a hook that drops behind the axle's end
        x = s * .625
        g.add(beam((x, -.74, 7.03), (x, -1.10, 6.99), (.050, .070), x=X, nu=3, nv=10, cap=.010, n=4))
        P = [(-.075, .19), (.10, .15), (.10, .085), (-.0, .085), (-.055, .045), (-.055, -.045), (.0, -.085), (.10, -.085), (.10, -.15), (-.075, -.19), (-.17, -.10), (-.17, .10)]
        g.add(prism(P, .070, .010, pl((x, PV[1], PV[2]), -Y, Z), 'frame', mid=True))
        for z in (-.115, .115):
            g.add(box(.080, .16, .024, .006, T(x, PV[1] - .02, PV[2] + z * .93), 'bronze'))
        g.add(prism(link2d((-.10, .24), .045, (.115, .125), .030, .8, 6), .034, .006, pl((x + s * .060, PV[1], PV[2]), -Y, Z), 'red', mid=True))
        g.add(cyl(.026, -.05, .05, .006, 12, frame((x + s * .05, PV[1] + .10, PV[2] + .24), X, Z), 'bronze'))
        g.add(beam((x, -1.10, 7.05), (x, PV[1] + .10, PV[2] + .25), (.030, .035), x=X, nu=2, nv=8, cap=.008))
    m.put('Torso.Swing_Receivers', g, 'hull')


def doors(m):
    W_ = Offset(Sub(HULL, (uq(A0 - .012), uq(A1 + .012)), (V0 + .004, VM - .005)), .004)
    g = shell(W_, .044, .11, .07, bead=.036, mat='green', label='podwing', feats=[feat('hole', .60, .60, .74, .42, .13, lip=.036), feat('hatch', .16, .56, .22, .40, .07), feat('groove', .40, .16, .70, .13, .05)])
    for u in (.05, .30, .62, .95):
        for v in (.05, .95):
            g.add(bolt(W_.frame(u, v, .002), .019))
    m.put('Cockpit.Wing_Door_Armor', g, 'wing')
    m.put('Cockpit.Wing_Door_Glass', shell(Offset(Sub(HULL, (uq(-1.045), uq(-1.86)), (.620, .705)), -.016), .010, .05, .10, mat='visor', mat_in='visor', label=''), 'wing')
    g = Geo()
    jw = J['wing']
    for y in (-.80, -1.36, -1.86):                               # hinges
        o = v3(jw[0], PV[1] + y, jw[2])
        g.add(solid(Loft([o, hp_(y, .556, .030), hp_(y, .585, .024), hp_(y, .620, .014)], [(.036, .030), (.036, .024), (.032, .020), (.022, .014)], 3.4, x=tuple(Y)), 8, 10, .008, 'steel'))
        g.add(cyl(.036, -.036, .036, .006, 16, frame(o, Y, Z), 'steel'))
        for v in (.572, .600):
            g.add(bolt(frame(hp_(y, v, .044), hp_(y, v, 1.) - hp_(y, v), Y), .014))
    P = [hp_(-1.05, .728, -.055), hp_(-1.05, .726, -.12), hp_(-1.35, .726, -.12), hp_(-1.35, .728, -.055)]
    g.add(tube(P, .013, 8, 'red', smooth=False))
    for y in (-.72, -1.95):                                      # inner stiffeners
        g.add(solid(Loft([hp_(y, v, -.056) for v in np.linspace(.555, .735, 9)], [(.020, .018)] * 9, 3.6, x=tuple(Y)), 12, 8, .004, 'frame'))
    q = CYL['wing']['b']
    g.add(lug(q, Y, (.15, 0, 1), .034, .050, .014, .075))
    m.put('Cockpit.Wing_Door_Frame', g, 'wing')
    g = Geo()
    for y in (-.80, -1.36, -1.86):
        o = v3(jw[0], PV[1] + y, jw[2])
        for e in (-1, 1):
            f_ = o + Y * e * .066
            g.add(solid(Loft([f_, hp_(y + e * .066, .512, .020), hp_(y + e * .066, .488, .008)], [(.024, .026), (.024, .018), (.020, .008)], 3.4, x=tuple(Y)), 6, 10, .006, 'frame'))
            g.add(cyl(.038, -.026, .026, .006, 16, frame(f_, Y, Z), 'frame'))
        g.add(cyl(.016, -.10, .10, .003, 10, frame(o, Y, Z), 'chrome'))
    q = CYL['wing']['a']
    g.add(lug(q, Y, (1, 0, -.35), .034, .050, .014, .085))
    m.put('Cockpit.Wing_Door_Hinge', g, 'pod')
    ram(m, CYL, 'wing', 'Cockpit.Access_Ram_Wing_barrel', 'Cockpit.Access_Ram_Wing_rod')
    # lower leaf: armour outside, a gangway inside
    L_ = Offset(Sub(HULL, (uq(A0 - .012), uq(A1 + .012)), (VM + .005, VB - .006)), .004)
    g = shell(L_, .044, .11, .07, bead=.036, mat='red', label='podstep', feats=[feat('hatch', .26, .5, .44, .36, .09), feat('groove', .70, .5, .30, .36, .08)] + slots(.90, .5, 4, .075, .11, .028, 'v'))
    for u in (.05, .48, .95):
        for v in (.10, .90):
            g.add(bolt(L_.frame(u, v, .002), .019))
    m.put('Cockpit.Gangway_Armor', g, 'step')
    ym, e_ = DOOR_YM, DLEN - .045
    OUT = [(.045, -.665), (e_, -.665), (e_, -1.76), (e_ - .10, -1.93), (.13, -1.93), (.045, -1.80)]
    F0 = pl(dq(0, 0, 0), DCH, Y)
    g = prism(OUT, .018, .005, F0 @ T(0, 0, .056), 'frame')
    for i in range(8):
        a = .075 + (DLEN - .15) * i / 7
        y1 = -.70 - (1.02 if .12 < a < e_ - .10 else .96) * 1.
        y1 = -1.90 if .13 < a < e_ - .11 else -1.74
        g.add(box(.020, -.70 - y1, .014, .003, pl(dq(a, (y1 - .70) / 2, .080), DCH, Y), 'steel', base=False))
    for p, q in zip(OUT, OUT[1:] + OUT[:1]):
        A_, B_ = dq(p[0], p[1], .062), dq(q[0], q[1], .062)
        g.add(beam(A_, B_, (.007, .026), x=DTN * 0 + np.cross(B_ - A_, DTN), nu=2, nv=8, cap=.003, mat='steel'))
    for a in (.18, .54):
        for y in (-.76, -1.30, -1.84):
            g.add(beam(dq(a, y, .058), dq(a, y, -.055 if y > -1.8 else -.015), (.030, .020), x=DCH, nu=2, nv=8, cap=.004))
    g.add(box(.028, 1.08, .030, .006, pl(dq(e_ - .012, -1.21, .070), DCH, Y), 'red'))
    for y in (-.74, -1.31, -1.86):
        g.add(cyl(.026, -.060, .060, .005, 14, frame(dq(0, y), Y, Z), 'steel'))
        g.add(beam(dq(.0, y, 0), dq(.10, y, .050), (.012, .050), x=DTN, nu=2, nv=8, cap=.004, mat='steel'))
    for a in (.16, .54):                                         # sockets of the hoop
        g.add(ring(.016, .034, -.022, .022, .004, 14, frame(dq(a + (-.040 if a < .3 else .040), RAIL_Y, RAIL_N), DCH, Y), 'bronze'))
        g.add(box(.040, .05, .040, .006, pl(dq(a + (-.040 if a < .3 else .040), RAIL_Y - .01, RAIL_N - .025), DCH, Y), 'frame'))
    m.put('Cockpit.Gangway_Step', g, 'step')
    g = Geo()
    for y in (-.85, -1.18, -1.44, -1.77):
        g.add(cyl(.028, -.062, .062, .005, 14, frame(dq(0, y), Y, Z), 'frame'))
        g.add(beam(dq(0, y), dq(0, y) + v3(-.10, 0, -.035), (.014, .050), x=Z, nu=2, nv=8, cap=.004))
    g.add(cyl(.013, PV[1] - 2.00, PV[1] - .62, .003, 10, frame((SILL[0], 0, SILL[2]), Y, Z), 'chrome'))
    g.add(lathe([(0, 0), (.052, 0), (.058, .01), (.058, .17), (.045, .19), (0, .19)], 20, frame(dq(0, -.62) + v3(-.012, 0, 0), Y, Z), 'frame'))
    m.put('Cockpit.Gangway_Hinge_Step', g, 'pod')
    # the hoop
    y0, H_ = RAIL_Y, .84
    n_ = RAIL_N
    P = [dq(.16, y0, n_), dq(.16, y0 + H_ - .07, n_), dq(.20, y0 + H_, n_), dq(.50, y0 + H_, n_), dq(.54, y0 + H_ - .07, n_), dq(.54, y0, n_)]
    g = tube(P, .016, 10, 'red', n=50)
    g.add(cyl(.011, .16, .54, .002, 8, frame(dq(0, y0 + .42, n_), DCH, Y), 'steel'))
    g.add(cyl(.014, .10, .60, .002, 8, frame(dq(0, y0, n_), DCH, Y), 'steel'))
    g.add(tube([dq(a, y0 + H_, n_) for a in (.23, .35, .47)], .021, 10, 'rubber', rib=.024))
    m.put('Cockpit.Gangway_Hoop_Handrail', g, 'step_2')


def dial(F, r, rot, face='cream', needle='red'):
    g = lathe([(r * 1.18, 0), (r * 1.18, .014), (r * 1.02, .020), (r * .97, .009, face), (r * .3, .009), (0, .011, 'dark')], 22, F, 'steel')
    for k in range(9):
        g.add(box(r * .16, r * .05, .003, .0005, F @ R('Z', -30 + 30 * k) @ T(r * .84, 0, .0105), 'dark', base=False))
    g.add(box(r * .80, r * .09, .004, .001, F @ T(0, 0, .015) @ R('Z', rot) @ T(r * .34, 0, 0), needle))
    return g


def inside(m):
    zf = FLOOR
    # deck, pedals
    g = Geo()
    P = [(-.25, -.17), (.25, -.17), (.43, -.36), (.485, -.60), (.555, -.66), (.555, -1.70), (.42, -1.98), (.30, -2.12), (.12, -2.20), (-.12, -2.20), (-.30, -2.12), (-.40, -1.98), (-.505, -1.40), (-.515, -1.0), (-.485, -.60), (-.43, -.36)]
    g.add(prism([(x, y) for x, y in P], .030, .006, T(PV[0], PV[1], zf - .030), 'frame'))
    for i in range(14):
        for j in range(6):
            y = -.28 - .145 * i
            x = -.425 + .170 * j
            if abs(x) > np.interp(-y, (.17, .36, .60, 1.5, 1.98, 2.2), (.25, .42, .48, .50, .40, .10)) - .05 or np.hypot(x, y + 1.12) < .27:
                continue
            g.add(box(.080, .016, .008, .003, T(x, PV[1] + y, zf + .003) @ R('Z', 38 if (i + j) % 2 else -38), 'steel', base=False))
    m.put('Cockpit.Floor', g, 'pod')
    g = Geo()
    for s in (-1, 1):
        x = s * .115
        g.add(beam(c(x, -.84, -.44), c(x, -.70, -.30), (.020, .026), x=X, nu=3, nv=8, cap=.006, mat='steel'))
        p = c(x, -.665, -.335)
        g.add(box(.110, .024, .220, .008, T(*p) @ R('X', 34), 'steel'))
        for k in range(4):
            g.add(box(.096, .012, .016, .003, T(*p) @ R('X', 34) @ T(0, .015, -.076 + .050 * k), 'rubber'))
        g.add(spring(c(x, -.86, -.30), c(x, -.735, -.32), .022, .004, 6, 10, 'steel'))
        g.add(box(.09, .10, .06, .010, T(*c(x, -.86, -.43)), 'frame'))
    m.put('Cockpit.Pedal_Controls', g, 'pod')
    # gauges in two horns, either side of the panes
    g = Geo()
    E = c(0, -.05, .78)
    sets = {0: ((0, .015, .080),), 1: ((-.055, .035, .046), (.058, .035, .046), (0, -.055, .034)), 2: ((0, .0, .085),), 3: ((-.050, .04, .040), (.050, .04, .040), (-.050, -.052, .040), (.050, -.052, .040))}
    for s in (-1, 1):
        for i, v in enumerate((.665, .715, .770, .825)):
            v = v if s > 0 else 1 - v
            p = hp_(-2.07, v, -.150)
            n = unit(E - p)
            F = fr(p, Z, n)
            g.add(box(.250, .215, .060, .016, F, 'frame'))
            g.add(box(.222, .190, .012, .004, F @ T(0, 0, .032), 'dark'))
            for k, (x, y, r) in enumerate(sets[(i + (0 if s > 0 else 1)) % 4]):
                g.add(dial(F @ T(x, y, .036), r, 40 + 67 * k + 50 * i, 'amber' if (i + k) % 5 == 2 else 'cream'))
            for x in (-.104, .104):
                for y in (-.088, .088):
                    g.add(bolt(F @ T(x, y, .036), .007))
            g.add(beam(xf(F, (0, 0, -.03)), hp_(-2.03, v, -.06), (.022, .030), x=X if abs(v - .5) < .2 else Z, nu=2, nv=8, cap=.005))
        P = [hp_(-2.07, v if s > 0 else 1 - v, -.10) for v in (.62, .69, .76, .83, .89)]
        g.add(tube(P, .018, 8, 'hose' if s > 0 else 'hosered', rib=.023, collars=[0, .35, .65, 1]))
    m.put('Cockpit.Instrument_Horns', g, 'pod')
    # the plotting board: a paper chart on two rollers, held over the knees' end
    g = Geo()
    F = pl(c(0, -.95, .035), X, (0, -1, .62))
    if F[2, 2] < 0:
        F = F @ R('X', 180)
    g.add(box(.46, .30, .020, .006, F, 'steel'))
    g.add(box(.36, .27, .006, .001, F @ T(0, 0, .013), 'cream'))
    for e in (-1, 1):
        g.add(cyl(.024, -.21, .21, .004, 14, F @ T(0, e * .150, .010) @ R('Y', 90), 'cream'))
        g.add(cyl(.013, -.25, .25, .003, 10, F @ T(0, e * .150, .010) @ R('Y', 90), 'bronze'))
        g.add(lathe([(0, .245), (.026, .245), (.030, .252), (.030, .272), (0, .275)], 12, F @ T(0, e * .150, .010) @ R('Y', 90), 'red'))
    for k in range(5):                                           # contour lines and a pencilled ray
        P = [xf(F, (.15 * cos(a) * (1 - .16 * k) + .012 * sin(3 * a + k) + .02 * k, .105 * sin(a) * (1 - .17 * k) + .010 * cos(2 * a + k), .0175)) for a in np.linspace(0, 2 * pi, 19)]
        g.add(tube(P, .0016, 4, 'bronze' if k % 2 else 'dark', n=36, caps=False))
    g.add(box(.34, .004, .002, .0003, F @ T(0, 0, .0175) @ R('Z', 27), 'red', base=False))
    g.add(ring(.030, .036, .016, .022, .001, 20, F @ T(.05, .03, 0), 'steel'))
    g.add(beam(xf(F, (0, 0, -.01)), c(0, -1.06, -.45), (.026, .040), x=X, nu=4, nv=10, cap=.006, mat='steel'))
    m.put('Cockpit.Instrument_Chart_Table', g, 'pod')
    # the eyepiece of the range finder comes down from the crown
    g = Geo()
    q = c(0, -.40, .80)
    top = hp_(q[1] - PV[1], .5, -.05)
    F = T(q[0], q[1], 0)
    g.add(lathe([(0, q[2] - .02), (.050, q[2] - .02), (.058, q[2]), (.058, q[2] + .07), (.042, q[2] + .09), (.042, top[2] - .05), (.080, top[2] - .03), (.085, top[2]), (0, top[2])], 20, F, 'steel'))
    g.add(box(.21, .13, .105, .018, T(q[0], q[1] + .01, q[2] + .02), 'green'))
    for x in (-.034, .034):
        G = frame((x, q[1] + .070, q[2] + .012), (0, 1, .10), X)
        g.add(lathe([(.020, 0), (.027, .008), (.027, .045), (.034, .068, 'rubber'), (.025, .074), (.019, .045, 'lens'), (0, .045, 'lens')], 14, G, 'bronze'))
    for s in (-1, 1):
        g.add(tube([(s * .10, q[1], q[2]), (s * .165, q[1] + .01, q[2] - .01), (s * .175, q[1] + .02, q[2] - .10)], .012, 8, 'steel'))
        g.add(cyl(.017, 0, .085, .005, 10, frame((s * .174, q[1] + .018, q[2] - .05), (0, .1, -1), X), 'rubber'))
        g.add(dial(frame((s * .108, q[1] + .01, q[2] + .025), X * s, Z), .030, 70 * s))
    m.put('Cockpit.Periscope', g, 'pod')


def stores(m):
    """the closed side: wireless, leg levers, lamp, oxygen, rolled charts, tripod"""
    g = Geo()
    F = pl(hp_(-1.02, .205, -.125), Y, Z)
    if F[0, 2] < 0:
        F = F @ R('Y', 180)
    g.add(box(.44, .25, .14, .018, F, 'green'))
    g.add(box(.40, .21, .012, .004, F @ T(0, 0, .072), 'dark'))
    for x, r in ((-.125, .055), (.0, .038), (.105, .055)):
        g.add(dial(F @ T(x, .035, .077), r, 80 + 300 * x))
    for i in range(5):
        g.add(cyl(.014, 0, .024, .003, 10, F @ T(-.15 + .075 * i, -.062, .076), ('red', 'steel', 'amber', 'steel', 'steel')[i]))
    g.add(tube([xf(F, (.18, -.10, .05)), xf(F, (.25, -.20, .10)), xf(F, (.12, -.30, .09)), xf(F, (.02, -.24, .06))], .009, 7, 'hose', rib=.012))
    g.add(ring(.024, .046, -.012, .014, .004, 16, F @ T(0, -.235, .06), 'rubber'))
    # three levers, one to a leg
    for k, mt in enumerate(('red', 'cream', 'green')):
        o = hp_(-1.46 - .09 * k, .185, -.115)
        g.add(box(.09, .070, .11, .010, T(*o), 'frame'))
        g.add(cyl(.009, 0, .22, .002, 8, frame(o + v3(.02, 0, .05), (.35, .12 * (k - 1), 1), Y), 'steel'))
        g.add(ball(o + v3(.02, 0, .05) + unit(v3(.35, .12 * (k - 1), 1)) * .235, .026, Z, mt, 7, 14))
    m.put('Cockpit.Equipment_Wireless_and_Levers', g, 'pod')
    g = Geo()
    for x, mt in ((-.42, 'cream'), (-.29, 'red')):                # bottles against the bulkhead
        g.add(bottle(T(PV[0] + x, PV[1] - .255, FLOOR + .06), .056, .50, mt))
    g.add(box(.30, .08, .022, .005, T(PV[0] - .355, PV[1] - .215, FLOOR + .24), 'steel'))
    for k, (x, z, h) in enumerate(((.06, .02, .46), (.135, .035, .40), (.205, .01, .50), (.10, .10, .43))):      # charts in a canvas bin
        g.add(cyl(.030, 0, h, .004, 12, T(PV[0] + x, PV[1] - .215 - .055 * (k == 3), FLOOR + .30), ('cream', 'ivory', 'cream', 'ivory')[k]))
        g.add(ring(.012, .031, h - .002, h + .003, .001, 12, T(PV[0] + x, PV[1] - .215 - .055 * (k == 3), FLOOR + .30), 'dark'))
    g.add(solid(Loft([pd(.13, -.225, FLOOR - PV[2] + z) for z in (.05, .14, .30, .46)], [(.13, .062), (.155, .080), (.160, .084), (.150, .078)], 3.2, x=X), 8, 18, .02, 'canvas'))
    g.add(tube([pd(-.02, -.25, FLOOR - PV[2] + .47), pd(.13, -.31, FLOOR - PV[2] + .47), pd(.285, -.25, FLOOR - PV[2] + .47)], .008, 6, 'leather'))
    # folded tripod strapped to the wall
    for k in range(3):
        a = hp_(-.46, .27 + .012 * k, -.115)
        g.add(cyl(.016, -.42, .42, .003, 8, frame(a + v3(0, .0, .05), (0, .02 * (k - 1), 1), Y), 'bronze' if k == 1 else 'cream'))
    m.put('Cockpit.Equipment_Stores', g, 'pod')
    L_ = T(*(hp_(-.86, .47, -.075)))
    g = lantern(L_, .30)
    m.put('Cockpit.Equipment_Lantern', g, 'pod')
    # quilted pads on the closed side
    g = Geo()
    for y0, y1 in ((-.70, -.92),):
        for k in range(3):
            P = [hp_(y, .330 + .022 * k, -.075) for y in np.linspace(-.66, -1.96, 7)]
            g.add(solid(Loft(P, [(.022, .058)] * 7, 2.4, x=tuple(HULL.frame(uq(-1.3), .330 + .022 * k)[:3, 2])), 14, 12, .020, 'leather'))
    m.put('Cockpit.Wall_Pads_Interior', g, 'pod')


def chair(m):
    """a slung seat in a hoop of tube, with two brass gun-layer's wheels; it turns on its pillar to meet the pilot at the door"""
    y, zf = SEAT[1], FLOOR
    g = lathe([(0, zf), (.225, zf), (.245, zf + .012), (.245, zf + .035), (.205, zf + .048), (0, zf + .048)], 34, T(0, y, 0), 'frame')
    for k in range(24):
        g.add(box(.018, .026, .024, .003, T(0, y, zf + .024) @ R('Z', 15 * k) @ T(.250, 0, 0), 'steel'))
    g.add(servo(frame((-.33, y + .16, zf + .035), Z, X), .045, .12))
    m.put('Cockpit.Seat_Turntable', g, 'pod')
    g = lathe([(0, zf + .050), (.180, zf + .050), (.190, zf + .060), (.180, zf + .078), (.090, zf + .098), (.062, zf + .13), (.055, zf + .27), (.075, zf + .30), (.120, zf + .318), (0, zf + .318)], 30, T(0, y, 0), 'steel')
    g.add(bolt_ring(T(0, y, zf + .072), .160, 8, .010))
    for k in range(4):                                           # four springs carry the pan
        x_, y_ = (.12 if k % 2 else -.12), (.10 if k > 1 else -.14)
        g.add(spring((x_, y + y_, zf + .31), (x_, y + y_, zf + .375), .022, .005, 4, 10, 'steel'))
    g.add(prism([(-.17, -.20), (.17, -.20), (.17, .15), (-.17, .15)], .016, .004, T(0, y, zf + .300), 'frame'))
    # hoop of the frame: up one side, over behind the head, down the other, and under the pan
    P = [c(.235, -.40, -.055), c(.275, -.20, -.095), c(.270, .06, -.070), c(.265, .18, .16), c(.255, .26, .44), c(.200, .325, .70), c(.105, .345, .84), c(0, .350, .875)]
    P += [p * [-1, 1, 1] for p in P[-2::-1]]
    g.add(tube(P, .017, 10, 'red', n=90))
    g.add(tube([c(.235, -.40, -.055), c(.12, -.435, -.050), c(-.12, -.435, -.050), c(-.235, -.40, -.055)], .017, 10, 'red'))
    for q0, q1 in ((c(.262, .06, -.075), c(-.262, .06, -.075)), (c(.262, .19, .20), c(-.262, .19, .20)), (c(.25, .27, .47), c(-.25, .27, .47)), (c(.265, -.20, -.10), c(-.265, -.20, -.10))):
        g.add(tube([q0, (q0 + q1) / 2 + v3(0, .02, 0), q1], .012, 8, 'steel'))
    m.put('Cockpit.Seat_Frame', g, 'seat')
    # slung leather: two broad straps cross-stitched, with canvas edges laced to the hoop
    g = Geo()
    mid = [c(0, -.40, -.030), c(0, -.22, -.075), c(0, -.02, -.085), c(0, .10, -.020), c(0, .165, .16), c(0, .225, .38), c(0, .275, .58)]
    for x in (-.110, .110):
        g.add(solid(Loft([p + X * x for p in mid], [(.098, .030), (.106, .036), (.106, .036), (.104, .034), (.106, .036), (.102, .036), (.086, .026)], 2.6, x=X), 24, 16, .018, 'leather'))
    for t in np.linspace(.08, .94, 9):
        i = t * (len(mid) - 1)
        p = lerp(mid[int(i)], mid[min(int(i) + 1, len(mid) - 1)], i - int(i))
        for s in (-1, 1):
            q = np.array([np.interp(p[2], [w[2] for w in P[2:8]], [w[k] for w in P[2:8]]) for k in range(3)]) if t > .5 else c(.262, p[1] - SEAT[1], np.interp(p[1] - SEAT[1], (-.40, -.20, .06), (-.055, -.095, -.070)))
            q = q * [s, 1, 1]
            g.add(tube([p + X * s * .195, q], .0065, 6, 'canvas', smooth=False))
    g.add(solid(Loft([c(0, .285, .68), c(0, .300, .765), c(0, .305, .85)], [(.115, .030), (.135, .040), (.105, .030)], 2.8, x=X), 7, 16, .022, 'leather'))
    m.put('Cockpit.Seat_Leather', g, 'seat')
    g = Geo()
    for s in (-1, 1):
        g.add(solid(Loft([c(s * .100, .262, .60), c(s * .105, .175, .56), c(s * .105, .085, .38), c(s * .095, .005, .17), c(s * .060, -.055, .055)], [(.025, .005)] * 5, 5, x=X), 16, 8, .001, 'canvas'))
        g.add(solid(Loft([c(s * .235, .02, -.02), c(s * .190, -.055, .040), c(s * .080, -.095, .055)], [(.024, .005)] * 3, 5, x=Y), 8, 8, .001, 'canvas'))
        g.add(box(.060, .014, .048, .004, frame(c(s * .105, .125, .45), (0, -1, .42), X), 'steel'))
    g.add(lathe([(0, 0), (.042, 0), (.048, .010), (.048, .022), (.034, .030), (0, .030)], 8, frame(c(0, -.075, .06), (0, -.3, 1), X), 'bronze'))
    m.put('Cockpit.Seat_Harness', g, 'seat')
    # wheels: left traverses, right elevates
    g = Geo()
    for s in (-1, 1):
        o = c(s * .470, -.300, .170)
        F = frame(o, X * s, Z)
        g.add(tube([c(s * .270, .06, -.075), c(s * .400, .02, -.03), c(s * .445, -.12, .09), o - X * s * .0], .017, 10, 'steel'))
        g.add(solid(Loft([c(s * .345, .11, .125), c(s * .360, -.02, .130), c(s * .365, -.13, .125)], [(.040, .020), (.046, .024), (.036, .018)], 2.6, x=X), 8, 12, .014, 'leather'))
        g.add(beam(c(s * .300, .15, .08), c(s * .355, .02, .112), (.016, .022), x=Y, nu=3, nv=8, cap=.004, mat='steel'))
        a = np.linspace(0, 2 * pi, 37)
        g.add(tube([xf(F, (.150 * cos(t), .150 * sin(t), -.012)) for t in a], .012, 8, 'bronze', n=48, caps=False))
        for k in range(5):
            t = 2 * pi * k / 5 + .3
            g.add(beam(xf(F, (.030 * cos(t), .030 * sin(t), 0)), xf(F, (.146 * cos(t), .146 * sin(t), -.012)), (.007, .012), x=F[:3, 2], nu=2, nv=8, cap=.002, mat='bronze'))
        g.add(lathe([(0, -.035), (.026, -.035), (.036, -.022), (.036, .020), (.052, .026), (.056, .034), (.056, .080), (.040, .092), (0, .092)], 20, F, 'steel'))
        h = HANDLE * [s, 1, 1]
        g.add(cyl(.007, 0, .13, .001, 8, frame((o[0] + s * .01, h[1], h[2]), X * -s, Z), 'steel'))
        g.add(lathe([(0, .012), (.014, .012), (.019, .03), (.017, .07), (.020, .115), (.013, .135), (0, .135)], 14, frame((o[0] + s * .01, h[1], h[2]), X * -s, Z), 'rubber'))
    g.add(dial(frame(c(-.470, -.300, .170) + v3(-.093, 0, 0), -X, Z), .040, 20))
    m.put('Cockpit.Seat_Control_Wheels', g, 'seat')


def build(m):
    skin(m)
    bones_(m)
    pivot(m)
    swing(m)
    gantry(m)
    doors(m)
    inside(m)
    stores(m)
    chair(m)
