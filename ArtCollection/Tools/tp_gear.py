"""Empire trooper: armour and kit over the coat. A brimmed helmet swept down over the neck, a breathing mask with round glasses
and a filter drum, breast and back plates, shoulder, forearm, knee and shin plates, a belt with cartridge boxes and an air pack with
its bedroll and aerial. Plates are patches lifted off the cloth beneath them, so they follow the body"""
from ck import *
import av_body as B
import av_gear as G
import tp_body as TB
from av_rig import J
from mechkit import lathe, box, cyl, tube, ring, rivet, bolts_on

Wrap, weld, on = G.Wrap, G.weld, G.on
PLATE, DARK = 'plate', 'plate2'                 # ochre enamel, and the dark green of the Empire's machines


def plate(name, S_, nu, nv, t, mat, hem=.0018, dens=1.3):
    p = Part(name, 'Gear', mat, 'A', dens)
    panel(p, S_, nu, nv, t=t, hem=hem)
    return p


def hard(name, g, W, mat='steel', dens=1.2):
    """a rigid assembly of turned and boxed pieces"""
    p = Part(name, 'Gear', mat, 'A', dens)
    p.geo(g)
    return weld(p, W)


# ------------------------------------------------------------------ helmet
H_Z = [1.585, 1.597, 1.615, 1.660, 1.710, 1.745, 1.768]
H_R = [(.150, .150, .152, .176), (.127, .127, .128, .150), (.112, .112, .122, .130), (.110, .110, .124, .128), (.100, .100, .114, .116), (.078, .078, .090, .092), (.044, .044, .052, .054)]
HELM = Loft([(0, .006, z) for z in H_Z], H_R, [2.2, 2.2, 2.15, 2.1, 2.1, 2.05, 2.0], x=(1, 0, 0), y=(0, -1, 0))


def sweep(p):
    """the brim drops at the back to guard the neck and lifts a little over the eyes; a comb runs fore and aft over the bowl"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    low = sm(1.640, 1.585, z)
    flat = sm(1.785, 1.700, z)                                      # over the crown the comb stands straight up
    r = unit(np.stack([x * flat, (y - .006) * flat, (z - 1.600) * .6 + .02], -1))
    out = r * (.013 * np.exp(-(x / .011) ** 2) * sm(1.625, 1.665, z))[..., None]
    out[..., 2] += (-.062 * sm(.00, .17, y) + .014 * sm(-.06, -.15, y)) * low
    return out


def helmet():
    P = []
    S_ = B.Add(HELM, sweep)
    p = Part('helmet', 'Gear', PLATE, 'A', 1.3)
    us = [0, .035, .075, .12, .17, .23, .30, .38, .47, .56, .65, .74, .82, .89, .95, 1.]
    surface(p, S_, 0, 40, us=us, cap1=.010)
    # the inside, so that the brim is not hollow when seen from below
    ui, vs = refine([0, .035, .075, .12, .17, .23, .30, .38, .47, .56, .65, .74]), np.linspace(0, 1, n_(40, 4) + 1)
    g = S_.P(*np.meshgrid(ui, vs[:-1], indexing='ij'))
    c = np.stack([np.zeros(g.shape[:2]), np.full(g.shape[:2], .006), g[..., 2] - .02], -1)
    g = g - unit(g - c) * (.0055 * sm(0, .05, ui))[:, None, None]
    k = len(ui) // 2
    n = np.cross(g[k + 1] - g[k - 1], np.roll(g[k], -1, 0) - np.roll(g[k], 1, 0))
    p.grid(g, ui, vs, True, 'liner', flip=float(np.sum((g[k] - g[k].mean(0)) * n)) > 0)
    weld(p, {'head': 1.})
    P.append(p)
    # a band round the foot of the bowl, and the bosses the chin strap hangs from
    b = Part('helmet_band', 'Gear', DARK, 'A', 1.3)
    ring_band(b, S_, .150, .215, 2, 40, .0022, DARK)
    weld(b, {'head': 1.})
    P.append(b)
    g = Geo()
    for s in (1, -1):
        F = S_.frame(.185, 0. if s > 0 else .5, .001)
        g.add(lathe([(.0150, -.002), (.0165, 0), (.0165, .0030), (.0130, .0055), (.0070, .0055, 'steel'), (.0060, .0080), (0, .0085)], 14, F, 'bronze'))
    F = S_.frame(.20, .25, .001)                                   # the Empire's sun over the brow
    g.add(lathe([(.0200, -.002), (.0220, 0), (.0220, .0030), (.0185, .0050), (.0120, .0050, DARK), (.0100, .0075, 'bronze'), (0, .0085)], 16, F, 'bronze'))
    P.append(hard('helmet_set', g, {'head': 1.}, 'bronze'))
    return P


# ------------------------------------------------------------------ mask
def mask():
    P = []
    W = Wrap(TB.HOOD, (.268, .690), (.080, .420), .0070, .0030, ea=lambda a: .30 * np.abs(a) ** 2.2, eb=lambda a: .07 * np.abs(a) ** 2, cor=.05)
    p = plate('mask', W, 10, 16, .0050, DARK, hem=.0020)
    weld(p, {'head': 1.})
    P.append(p)
    g = Geo()
    for s in (1, -1):                                                # the glasses: wide, round and set a little apart
        F = W.frame(.730, .5 + s * .205, .0015)
        F = frame(F[:3, 3], unit(F[:3, 2] + v3(0, -.55, 0)), (1, 0, 0))
        g.add(lathe([(.0300, -.0100), (.0320, -.0040), (.0320, .0050, 'bronze'), (.0300, .0090), (.0265, .0100), (.0250, .0070, 'lens'), (.0140, .0100), (0, .0110)], 26, F, 'dark'))
        for k in range(6):
            a = TAU * (k + .5) / 6
            g.add(cyl(.0016, .0080, .0105, .0004, 6, F @ T(.0285 * cos(a), .0285 * sin(a), 0), 'steel'))
    # the filter drum at the mouth
    o = W.frame(.30, .5, 0.)[:3, 3]
    F = frame(o + v3(0, .012, 0), unit(v3(0, -1, -.34)), (1, 0, 0))
    g.add(lathe([(.0210, -.004), (.0270, .004), (.0270, .016), (.0400, .020, DARK), (.0420, .024), (.0420, .030), (.0400, .032), (.0400, .036), (.0420, .038), (.0420, .044), (.0400, .046),
                 (.0400, .050), (.0420, .052), (.0420, .058), (.0390, .064), (.0300, .066, 'steel'), (.0300, .060, 'dark'), (0, .060)], 24, F, 'dark'))
    for k in range(8):                                               # the holes it breathes through
        a = TAU * k / 8
        g.add(cyl(.0042, .0590, .0615, .0006, 8, F @ T(.0180 * cos(a), .0180 * sin(a), 0), 'steel'))
    g.add(cyl(.0060, .0590, .0630, .0010, 10, F, 'bronze'))
    # a valve on each cheek
    for s in (1, -1):
        Fc = W.frame(.36, .5 + s * .30, .001)
        g.add(lathe([(.0120, -.003), (.0140, 0), (.0140, .0050), (.0110, .0075), (.0060, .0075, 'steel'), (0, .0090)], 12, Fc, 'bronze'))
    P.append(hard('mask_set', g, {'head': 1.}, 'dark'))
    # the air hose: from the drum over the left shoulder to the pack
    h = Part('hose', 'Gear', 'hose', 'A', 1.1)
    a0 = xf(F, v3(.030, -.004, .010))
    h.geo(tube([a0, a0 + v3(.020, -.010, -.016), (.066, -.126, 1.462), (.096, -.094, 1.436), (.108, -.030, 1.434), (.104, .060, 1.438), (.090, .150, 1.428), (.074, .222, 1.398), (.068, .240, 1.368)],
               .0125, 10, 'hose', rib=.0105, ribh=.16))
    h.done()
    k = sm(1.448, 1.492, h.V[:, 2]) * (h.V[:, 1] < -.02)
    h.W = {'head': k, 'spine_03': 1 - k}
    P.append(h)
    return P


# ------------------------------------------------------------------ body armour
def cuirass():
    P = []
    Wf = Wrap(TB.TORSO, (.150, .865), (.070, .430), .0160, .0085, ea=lambda a: .30 * np.abs(a) ** 1.4, eb=lambda a: .07 * np.exp(-(a / .28) ** 2) + .46 * np.abs(a) ** 2.2, ridge=.0045, cor=.04)
    p = plate('breast', Wf, 18, 20, .0050, PLATE, hem=.0022)
    weld(p, {'spine_03': .65, 'spine_02': .35})
    P.append(p)
    Wb = Wrap(TB.TORSO, (.290, .880), (.582, .918), .0160, .0060, ea=lambda a: .10 * np.abs(a) ** 1.5, eb=lambda a: .42 * np.abs(a) ** 2.2, cor=.04)
    p = plate('back', Wb, 12, 18, .0050, PLATE, hem=.0022)
    weld(p, {'spine_03': .65, 'spine_02': .35})
    P.append(p)
    q = Part('cuirass_rivets', 'Gear', 'bronze', 'A', 1.)
    g = bolts_on(Wf, [(.30, .10), (.30, .90), (.50, .05), (.50, .95), (.92, .30), (.92, .70), (.06, .5)], .0036, .0034, 'bronze', rivet)
    g.add(bolts_on(Wb, [(.10, .12), (.10, .88), (.36, .05), (.36, .95), (.90, .28), (.90, .72)], .0036, .0034, 'bronze', rivet))
    q.geo(g)
    weld(q, {'spine_03': .65, 'spine_02': .35})
    P.append(q)
    D = Disp(TB.TORSO, lambda u, v: np.full(np.shape(u), .0125))
    for u in (.375, .505):                                           # the straps that buckle front to back under the arms
        for v0, v1 in ((.405, .600), (.900, 1.095)):
            b = Part('cuirass_strap', 'Gear', 'strap', 'A', 1.2)
            ring_band(b, D, u - .020, u + .020, 2, 10, .0030, 'strap', v0=v0, v1=v1)
            weld(b, {'spine_03': .55, 'spine_02': .45})
            P.append(b)
    SURF['breast'], SURF['back'] = Wf, Wb
    return P


SURF = {}


def pauldron():
    """two lames over each shoulder"""
    P = []
    ax = unit(J['lowerarm'] - J['upperarm'])
    o = J['upperarm'] + v3(.010, 0, .008)
    out = unit(v3(0, 0, 1) - ax * ax[2])
    L = Loft([o - ax * .060, o - ax * .025, o + ax * .030, o + ax * .095, o + ax * .160, o + ax * .215],
             [(.076, .080, .058, .086), (.094, .098, .086, .088), (.104, .108, .102, .092), (.102, .106, .100, .088), (.097, .101, .094, .080), (.093, .097, .089, .076)], 2.2, x=(0, -1, 0), y=out)
    for k, (u0, u1, off, v0, v1) in enumerate(((.02, .64, .0125, -.035, .535), (.54, .97, .0050, .000, .500))):
        W = Wrap(L, (u0, u1), (v0, v1), off, .005, eb=lambda a, k=k: (.20 if k == 0 else .34) * np.abs(a) ** 1.6, ea=(lambda a: .30 * np.abs(a) ** 2.2) if k == 0 else None, ridge=.0040 if k == 0 else .0020, cor=.06)
        p = plate('pauldron_%d' % (k + 1), W, 10 if k == 0 else 6, 18, .0046, PLATE if k == 0 else DARK, hem=.0022)
        weld(p, {0: {'clavicle_l': .42, 'upperarm_l': .58}, 1: {'upperarm_l': 1.}}[k])
        P.append(p)
        q = Part('pauldron_r%d' % (k + 1), 'Gear', 'bronze', 'A', 1.)
        q.geo(bolts_on(W, [(.82 if k == 0 else .74, .10), (.82 if k == 0 else .74, .90), (.24 if k == 0 else .30, .14), (.24 if k == 0 else .30, .86)], .0034, .0032, 'bronze', rivet))
        q.W = {b: np.full(len(q.done().V), w[0]) for b, w in p.W.items()}
        P.append(q)
    return P + [mirror(p, p.name + '_r') for p in P]


def vambrace():
    P = []
    S_ = B.SURF['sleeve']
    W = Wrap(S_.b, (.615, .940), (.015, .485), .0180, .003, ea=lambda a: .16 * np.abs(a) ** 2, eb=lambda a: .10 * np.abs(a) ** 2, ridge=.0030, cor=.05)
    p = plate('vambrace', W, 8, 14, .0044, PLATE, hem=.0020)
    weld(p, {'lowerarm_l': 1.})
    P.append(p)
    q = Part('vambrace_rivets', 'Gear', 'bronze', 'A', 1.)
    q.geo(bolts_on(W, [(.12, .12), (.12, .88), (.86, .14), (.86, .86)], .0030, .0030, 'bronze', rivet))
    weld(q, {'lowerarm_l': 1.})
    P.append(q)
    for u in (.675, .885):
        b = Part('vambrace_strap', 'Gear', 'strap', 'A', 1.2)
        ring_band(b, Disp(S_.b, lambda a, c: np.full(np.shape(a), .0125)), u - .018, u + .018, 2, 18, .0026, 'strap')
        weld(b, {'lowerarm_l': 1.})
        P.append(b)
    return P + [mirror(p, p.name + '_r') for p in P]


def legs():
    P = []
    S_ = B.SURF['leg']
    W = Wrap(S_.b, (.520, .750), (.070, .430), .0170, .012, ea=lambda a: .34 * np.abs(a) ** 1.3, eb=lambda a: .26 * np.abs(a) ** 1.6, ridge=.0045, cor=.04)
    p = plate('knee', W, 9, 12, .0046, PLATE, hem=.0022)
    weld(p, {'thigh_l': .45, 'calf_l': .55})
    P.append(p)
    for u in (.590, .695):
        b = Part('knee_strap', 'Gear', 'strap', 'A', 1.2)
        ring_band(b, Disp(S_.b, lambda a, c: np.full(np.shape(a), .0125)), u - .011, u + .011, 2, 20, .0026, 'strap')
        c = sm(.565, .415, b.done().V[:, 2])
        b.W = dict(thigh_l=1 - c, calf_l=c)
        P.append(b)
    q = Part('knee_rivets', 'Gear', 'bronze', 'A', 1.)
    q.geo(bolts_on(W, [(.50, .07), (.50, .93), (.88, .5)], .0034, .0034, 'bronze', rivet))
    weld(q, {'thigh_l': .45, 'calf_l': .55})
    P.append(q)
    # a shin plate with a ridge down the middle, and a cap on the toe
    W = Wrap(B.SURF['boot'], (.030, .600), (.040, .460), .0070, .005, ea=lambda a: .10 * np.abs(a) ** 2, eb=lambda a: .36 * np.abs(a) ** 1.4, ridge=.0055, cor=.03)
    p = plate('greave', W, 12, 12, .0044, PLATE, hem=.0020)
    weld(p, {'calf_l': 1.})
    P.append(p)
    q = Part('greave_rivets', 'Gear', 'bronze', 'A', 1.)
    q.geo(bolts_on(W, [(.12, .10), (.12, .90), (.54, .08), (.54, .92)], .0032, .0032, 'bronze', rivet))
    weld(q, {'calf_l': 1.})
    P.append(q)
    for u in (.150, .370):
        b = Part('greave_strap', 'Gear', 'strap', 'A', 1.2)
        ring_band(b, B.SURF['boot'], u - .020, u + .020, 2, 20, .0040, 'strap')
        weld(b, {'calf_l': 1.})
        P.append(b)
    p = Part('toecap', 'Gear', 'steel', 'A', 1.2)
    surface(p, Disp(B.SURF['foot'], lambda a, c: .0030 + .0020 * np.exp(-((a - .765) / .012) ** 4)), 0, 18, us=[.745, .755, .775, .79, .82, .86, .90, .93, .955, .975, .99, 1.], cap1=-1)
    weld(p, {'ball_l': 1.})
    P.append(p)
    return P + [mirror(p, p.name + '_r') for p in P]


# ------------------------------------------------------------------ belt and pack
def belt():
    P = []
    D = Disp(TB.TORSO, lambda u, v: np.full(np.shape(u), .0090))
    a = Part('belt', 'Gear', 'belt', 'A', 1.2)
    ring_band(a, D, .000, .112, 3, 44, .0050, 'belt')
    weld(a, {'pelvis': .6, 'spine_01': .4})
    P.append(a)
    g = Geo()
    F = D.frame(.056, .25, .0060)
    F = frame(F[:3, 3], F[:3, 2], (1, 0, 0))
    g.add(box(.078, .060, .009, .003, F, 'bronze'))
    g.add(box(.062, .044, .005, .002, F @ T(0, 0, .0055), DARK))
    g.add(lathe([(.0150, 0), (.0150, .0030), (.0110, .0048), (0, .0052)], 18, F @ T(0, 0, .0075), 'bronze'))
    for x in (-.033, .033):
        for y in (-.024, .024):
            g.add(rivet(F @ T(x, y, .0045), .0024, 'steel'))
    # cartridge boxes on either side of the buckle, a third at the back on the right
    for v, w in ((.25 - .105, .078), (.25 + .105, .078), (.665, .092)):
        f = D.frame(.056, v, .0050)
        n = f[:3, 2]
        M = frame(f[:3, 3], n, np.cross(v3(0, 0, 1), n))
        g.add(box(w, .084, .036, .006, M @ T(0, -.020, .018), 'leather'))
        g.add(box(w + .005, .040, .040, .007, M @ T(0, .012, .019), 'strap'))
        g.add(lathe([(.0060, -.001), (.0060, .0018), (.0038, .0032), (0, .0034)], 10, M @ T(0, -.012, .039), 'bronze'))
    P.append(hard('belt_set', g, {'pelvis': .6, 'spine_01': .4}, 'bronze'))
    return P


def pack():
    """the air pack bolted to the back plate: two flasks, the valve block the hose runs to, a bedroll on top and the aerial"""
    M = frame(v3(0, .180, 1.222), (0, 1, 0), (-1, 0, 0))               # local x to his right, y up, z out behind him
    up, along = R('X', -90), R('Y', 90)
    g = box(.215, .275, .022, .007, M, 'frame')
    for x in (-.053, .053):
        g.add(lathe([(0, -.124), (.030, -.121), (.0420, -.104), (.0420, .094), (.0365, .110), (.0190, .120), (.0125, .122, 'bronze'), (.0125, .136), (0, .136)], 18, M @ T(x, -.008, .056) @ up, DARK))
        for z in (-.062, .052):
            g.add(ring(.0415, .0450, z - .006, z + .006, .0015, 18, M @ T(x, -.008, .056) @ up, 'steel'))
    g.add(box(.150, .026, .034, .006, M @ T(0, .126, .056), 'steel'))
    g.add(cyl(.0100, 0, .016, .002, 10, M @ T(0, .126, .073), 'bronze'))
    g.add(lathe([(.0140, 0), (.0170, .003), (.0170, .012), (.0140, .016), (0, .016)], 12, M @ T(-.068, .139, .056) @ up, 'bronze'))      # where the hose screws on
    g.add(cyl(.0470, -.150, .150, .016, 18, M @ T(0, .190, .046) @ along, 'canvas'))
    for x in (-.085, .085):
        g.add(ring(.0465, .0500, -.012, .012, .0020, 18, M @ T(x, .190, .046) @ along, 'strap'))
        g.add(box(.018, .014, .008, .002, M @ T(x, .190, .097), 'bronze'))
    A = M @ T(.090, .112, .050) @ R('X', -98)
    g.add(lathe([(.0090, 0), (.0090, .020), (.0060, .026), (.0060, .050, 'dark'), (.0030, .056, 'steel'), (.0024, .260), (.0018, .470), (0, .472)], 8, A, 'bronze'))
    return [hard('pack', g, {'spine_03': .7, 'spine_02': .3}, 'frame', 1.1)]


def build():
    if not B.SURF:
        TB.build()
    P = helmet() + mask() + cuirass() + pauldron() + vambrace() + legs() + belt() + pack()
    names = {}
    for p in P:
        p.done()
        k = names[p.name] = names.get(p.name, 0) + 1
        if k > 1:
            p.name += '_%d' % k
        p.P0 = p.V.copy()
    return P
