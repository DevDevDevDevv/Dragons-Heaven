"""assembles Curfew and its rack"""
from cf_common import *
from mechkit import Model
from tk_model import LODS, quality
NAME, SHORT = 'Weapon04_Curfew', 'Curfew'
FOLDER = 'Weapons'


def put(m, name, g, bone='sword'):
    m.put(name, g.xf(HANG), bone)


def blade(m):
    s = np.unique(np.concatenate([np.linspace(ROOT - .10, TIP_ - .02, 74), [1.30, 1.44, 4.55, 4.75], *[(c - w, c, c + w) for c, w in ((2.13, .05), (2.92, .035), (3.02, .03), (3.88, .07), (4.63, .04), (5.21, .03))]]))
    if m.lod != 'MASTER' and m.lod != 'LOD0':
        s = s[::2] if m.lod == 'LOD1' else np.unique(np.r_[s[::5], s[-1]])
    q = np.maximum(s, ROOT)
    a, b, t = spine(q), edge(q), thick(q) / 2
    c = edge(q, True)                                             # the edge as the years have left it
    w = a - b
    bev = np.interp(q, [ROOT, 1.30, 1.50, 4.5, TIP_], [.10, .10, .36, .40, .42])                # share of the width that is ground to the edge
    gr = np.interp(q, [1.40, 1.56, 4.18, 4.40], [0, 1, 1, 0]) * .030                            # the groove the elements lie in
    zs = [a, a - .035, a - w * .17, a - w * .17 - .022, a - w * .42, a - w * .42 - .022, b + w * bev, c + .014, c]
    xs = [t - .022, t, t, t - gr, t - gr, t, t, .012 + 0 * t, .002 + 0 * t]
    row = [np.stack([x, -s, z], 1) for x, z in zip(xs, zs)]
    back = [r * [-1, 1, 1] for r in row[::-1]]
    g = Geo()
    y = lambda R_: np.concatenate([[0], np.cumsum([float(np.linalg.norm(R_[i + 1] - R_[i], axis=1).mean()) for i in range(len(R_) - 1)])])
    for R_, mt in ((row[:7], 'steel'), (row[6:], 'chrome'), (back[:3], 'chrome'), (back[2:], 'steel'), ([back[-1], row[0]], 'steel')):
        P = np.stack(R_, 1)
        g.grid(P, s, y(R_), mt, dens=1.0)
    e = [r[-1] for r in row + back]
    g.face([g.verts([p]) for p in e], [(p[0], p[2]) for p in e], g.chart(.5), 'steel')
    # outwards is outwards whichever way the strips were wound
    P = g.pos()
    F = g.F[0]
    n = np.cross(P[F[1]] - P[F[0]], P[F[2]] - P[F[0]])
    if n[0] * P[F[0]][0] < 0:
        g.F = [f[::-1] for f in g.F]
        g.UV = [u[::-1] for u in g.UV]
    g.F[-1] = g.F[-1] if np.cross(P[g.F[-1][1]] - P[g.F[-1][0]], P[g.F[-1][3]] - P[g.F[-1][0]])[1] < 0 else g.F[-1][::-1]
    put(m, 'Blade.Blade', g)
    # the elements, and the bridges that keep them in
    g, h = Geo(), Geo()
    for e in (-1, 1):
        for k in range(8):
            c = 1.62 + .345 * k + .14
            t, w, a = float(thick(c)) / 2, float(spine(c) - edge(c)), float(spine(c))
            h.add(box(.020, .270, .050, .006, T(e * (t - .020), -c, a - w * .295 - .011), 'amber'))
            g.add(box(.030, .034, w * .25 + .05, .006, T(e * (t - .008), -(c - .172), a - w * .295 - .011), 'steel'))
            for z in (.17, .42):
                g.add(bolt(frame((e * (t + .004), -(c - .172), a - w * z - .011 + (.018 if z < .2 else -.018)), X * e, Z), .011))
    put(m, 'Blade.Bridges', g)
    put(m, 'Blade.Heat', h)


def heaters(m):
    """three finned blocks on the spine; each wears a folded saddle, and a hose runs from one to the next"""
    g = Geo()
    for i, (s0, L, h, mt) in enumerate(((1.02, .56, .175, 'red'), (1.94, .56, .150, 'ivory'), (2.80, .50, .125, 'green'))):
        z = float(spine(s0 + L / 2))
        t = float(thick(s0)) / 2
        g.add(box(t * 2 + .075, L, .11, .014, T(0, -(s0 + L / 2), z - .005), 'frame'))
        for k in range(7):
            g.add(box(t * 2 + .010, .018, h + .030, .004, T(0, -(s0 + .05 + (L - .10) * k / 6), z + h / 2 + .02), 'steel'))
        q = lambda x, s, zz: v3(x, -s, z + zz)
        A, B_ = t + .052, t * .62
        rows = [[q(-A, s, -.10), q(-A, s, h * .55), q(-B_, s, h + .045 - k_), q(B_, s, h + .045 - k_), q(A, s, h * .55), q(A, s, -.10)] for s, k_ in ((s0 + .10, .0), (s0 + L * .5, 0.), (s0 + L - .06, .035))]
        p, S_ = plate(rows, Z, t=.024, mat=mt, label=f'heater{i + 1}', res=.09, bead=.012, feats=slots(.5, .5, 5, .062, .024, .10, 'u'), bolts=[(.14, .09), (.86, .09), (.14, .91), (.86, .91)], br=.012)
        g.add(p)
    for x, mt in ((.055, 'hosered'), (-.055, 'hose')):
        a = lambda s, zz: (x, -s, float(spine(s)) + zz)
        g.add(tube([a(.62, .10), a(.80, .13), a(.96, .06), a(1.06, .05)], .022, 8, mt, rib=.026, collars=[0, 1]))
        g.add(tube([a(1.54, .05), a(1.66, .075), a(1.80, .075), a(1.98, .05)], .018, 8, mt, rib=.022, collars=[0, 1]))
        g.add(tube([a(2.46, .05), a(2.56, .065), a(2.70, .065), a(2.84, .045)], .016, 8, mt, rib=.020, collars=[0, 1]))
    put(m, 'Blade.Heaters', g)
    # cheeks: painted plates bolted over the root of the blade
    for e, n in ((-1, 'O'), (1, 'I')):
        r = lambda s: float(thick(s)) / 2 + .016
        q = lambda s, z: v3(e * r(s), -s, z)
        rows = [[q(.76, .15), q(.76, -.20)], [q(1.30, .165), q(1.30, -.20)], [q(1.52, .12), q(1.62, -.02)]]
        p, S_ = plate(rows, X * e, t=.022, mat='cream' if e < 0 else 'ivory', label='cheek' + n, res=.09, bead=.010, feats=[feat('groove', .40, .5, .30, .16, .03)], bolts=[(.09, .12), (.09, .88), (.55, .10), (.60, .90), (.92, .3)], br=.014)
        put(m, 'Blade.Cheek_' + n, p)


def hilt(m):
    g = Geo()
    # guard: a deep block, hooked forward on the edge side to catch a blade, short on the spine side
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2] = -Y, Z, -X                      # outline drawn as (along the blade, towards the spine)
    O_ = [(.44, .30), (.44, -.34), (.48, -.52), (.62, -.66), (.86, -.70), (.92, -.63), (.80, -.555), (.735, -.44), (.735, .27), (.70, .36), (.60, .43), (.50, .42)]
    g.add(prism(O_, .250, .026, F, 'frame', mid=True))
    g.add(prism([(.50, .24), (.50, -.30), (.56, -.45), (.67, -.45), (.67, .24), (.60, .31)], .330, .020, F, 'steel', mid=True))
    for e in (-1, 1):
        for s, z in ((.545, .20), (.625, .20), (.545, -.26), (.625, -.26), (.60, -.39)):
            g.add(bolt(frame((e * .166, -s, z), X * e, Z), .019))
        g.add(lathe([(.080, 0), (.092, .008), (.092, .030), (.066, .046), (.052, .030, 'dark'), (0, .030, 'dark')], 22, frame((e * .163, -.585, -.03), X * e, Z), 'bronze'))
    g.add(ring(.10, .165, .385, .45, .012, 26, frame((0, 0, 0), -Y, Z), 'bronze'))
    put(m, 'Hilt.Guard', g)
    rows = [[v3(x, -.47, z), v3(x, -.62, z + .02), v3(x, -.76, z)] for x, z in ((-.17, .385), (0, .475), (.17, .385))]
    p, S_ = plate(rows, Z, t=.026, mat='red', label='brow', res=.09, bolts=[(.12, .5), (.88, .5)], br=.014)
    put(m, 'Hilt.Brow', p)
    # grip: two wrapped lengths, a collar between the fists
    A = frame((0, 0, 0), -Y, Z)
    g = cyl(.074, POMMEL + .06, .44, .006, 22, A, 'steel')
    for a, b in ((-.355, .375), (-1.150, -.445)):
        n = int((b - a) / .058)
        for k in range(n):
            z = a + (b - a) * (k + .5) / n
            g.add(lathe([(.074, z - .030), (.094, z - .026), (.101, z - .006), (.099, z + .012), (.086, z + .028), (.074, z + .030)], 20, A, 'rubber'))
    g.add(lathe([(.074, -.440), (.112, -.435), (.120, -.420), (.120, -.380), (.112, -.365), (.074, -.360)], 26, A, 'bronze'))
    put(m, 'Hilt.Grip', g)
    g = lathe([(.074, -1.155), (.125, -1.165), (.160, -1.200), (.172, -1.260), (.166, -1.330), (.120, -1.385), (.05, -1.400), (0, -1.400)], 30, A, 'steel')
    g.add(ring(.165, .182, -1.285, -1.245, .006, 30, A, 'bronze'))
    g.add(bolt_ring(A @ T(0, 0, -1.352) @ R('X', 180), .115, 6, .014))
    g.add(prism(link2d((0, 0), .070, (.12, 0), .055, 1., 8), .040, .008, fr((0, 1.39, 0), Z, X) @ R('Z', 90), 'steel', mid=True))
    put(m, 'Hilt.Pommel', g)


def rack(m):
    """a turning bracket on his belt, a rail along the inside of the blade, two padded hooks with a latch over each"""
    g = cyl(.085, -.13, .13, .012, 22, frame(PIV - v3(.05, 0, 0), Z, X), 'steel')
    g.add(solid(Loft([(.60, .34, 5.93), (.86, .34, 6.03), (1.22, .35, 6.05), (1.47, .36, 5.98)], [(.17, .07), (.13, .055), (.10, .055), (.085, .075)], 3.6, x=Y), 12, 14, .014, 'frame'))
    g.add(box(.08, .42, .24, .018, T(.60, .34, 5.92), 'steel'))
    for y in (.19, .49):
        for z in (5.84, 6.00):
            g.add(bolt(frame((.642, y, z), X, Z), .018))
    m.put('Rack.Bracket', g, 'root')
    g = ring(.075, .125, -.075, .075, .010, 26, frame(PIV - v3(.05, 0, 0), Z, X), 'bronze')
    xr = .215                                                    # the rail, on the side of his body
    kp = xf(np.linalg.inv(HANG), PIV)
    g.add(beam(PIV - v3(.02, 0, 0), hs(xr, -kp[1], .02), (.060, .060), x=BD, nu=2, nv=12, cap=.01))
    rail = beam((xr, -HOOKS[0] + .22, -.04), (xr, -HOOKS[1] - .22, -.04), (.026, .085), x=X, nu=6, nv=12, cap=.010)
    g.add(rail.xf(HANG))
    for i, s in enumerate(HOOKS):
        F = HANG @ fr((0, -s, 0), Z, -Y)
        sx = float(np.sign(np.dot(F[:3, 0], HANG[:3, 0])))
        b = float(edge(s)) - .035
        U = [(.245, .06), (.245, b - .02), (.17, b - .10), (-.10, b - .10), (-.175, b - .02), (-.175, -.06), (-.135, -.06), (-.135, b + .02), (-.10, b - .02), (.13, b - .02), (.175, b + .03), (.175, .06)]
        g.add(prism([(x * sx, z) for x, z in U], .110, .012, F, 'frame', mid=True))
        g.add(prism([(x * sx, z) for x, z in ((.10, b + .035), (.10, b - .022), (-.09, b - .022), (-.09, b + .035), (-.055, b + .005), (.065, b + .005))], .086, .008, F, 'rubber', mid=True))
        for z in (-.10, .0):
            g.add(bolt(HANG @ frame((.248, -s, z), X, Z), .015))
        h = cyl(.022, -.075, .075, .004, 14, HANG @ frame((.215, -s, .075), Y, Z), 'steel')
        w = float(spine(s)) + .045
        L = [(.245, .055), (.245, w), (.20, w + .050), (-.13, w + .050), (-.17, w + .015), (-.17, w - .05), (-.135, w - .05), (-.12, w + .005), (.165, w + .005), (.190, w - .025), (.190, .055)]
        h.add(prism([(x * sx, z) for x, z in L], .060, .008, F, 'steel', mid=True))
        m.put(f'Rack.Latch_{i + 1}', h, f'latch_{i + 1}')
    m.put('Rack.Rail', g, 'rack')


def make(lod='MASTER'):
    quality(lod)
    m = Model(SHORT)
    m.lod = lod
    m.density = {'Blade.Blade': 1.0, 'Rack.Bracket': .7, 'Rack.Rail': .7}
    for f in (blade, heaters, hilt, rack):
        f(m)
    quality('MASTER')
    return m
