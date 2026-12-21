"""Tollkeeper (Mech 01): joint layout and reusable engineering modules."""
from mechkit import *

# ------------------------------------------------------------------ joints (left side, +X)
J = dict(
    root=(0, 0, 0), pelvis=(0, .12, 4.42),
    spine_1=(0, .30, 4.70), spine_2=(0, .47, 5.08), spine_3=(0, .61, 5.50), chest=(0, .72, 5.92), chest_end=(0, .20, 7.6),
    neck_1=(0, -.42, 7.20), neck_2=(0, -.92, 7.32), head=(0, -1.38, 7.24), head_end=(0, -2.3, 6.4), jaw=(0, -1.74, 6.97),
    clav=(.62, .16, 7.24), sho=(2.04, .12, 7.18), elb=(2.46, .42, 5.42), wri=(2.66, -.34, 3.72), knu=(2.72, -.62, 3.04),
    hip=(.94, .10, 4.22), kne=(1.24, -.50, 2.66), ank=(1.38, .28, .92), ball=(1.40, -.50, .30),
)
J = {k: v3(*v) for k, v in J.items()}


# working range of every cylinder as a fraction of its rest length (checked against the whole animation set)
STROKE = dict(neck=(.80, 1.24), paul=(.96, 1.16), bic=(.72, 1.09), tri=(.86, 1.40), gun=(.585, 1.01), wf=(.73, 1.215), wr=(.86, 1.16), quad=(.72, 1.10), ham=(.64, 1.07), ach=(.74, 1.16))


def jp(name, s=1):
    p = J[name].copy()
    p[0] *= s
    return p


def sd(s):
    return 'L' if s > 0 else 'R'


def lerp(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def mir(g, s):
    """mirror a left-side geo to the right when s<0"""
    return g if s > 0 else g.copy().xf(MIRX)


def sx(s, *p):
    return v3(s * p[0], p[1], p[2])


# ------------------------------------------------------------------ small engineering modules
def bolt_ring(M, R_, n, r=.025, mat='steel', phase=0.):
    g = Geo()
    for i in range(n):
        a = 2 * pi * (i + phase) / n
        g.add(bolt(M @ T(R_ * cos(a), R_ * sin(a), 0), r, mat=mat, washer=False))
    return g


def bearing(M, r, w, mat='bronze', cap='frame', n=8, both=True):
    """trunnion bearing: bronze race, bolted caps. Z = axis, centred"""
    g = lathe([(r * .92, -w / 2), (r, -w / 2 + .02), (r, -w * .16), (r * .93, -w * .12), (r * .93, w * .12), (r, w * .16), (r, w / 2 - .02), (r * .92, w / 2)], 28, M, mat)
    for s in ((1, -1) if both else (1,)):
        F = M @ (np.eye(4) if s > 0 else R('X', 180)) @ T(0, 0, w / 2)
        g.add(lathe([(r * .92, 0), (r * .92, .022), (r * .80, .035), (r * .78, .012), (r * .52, .012), (r * .48, .045), (r * .24, .055), (r * .20, .03), (0, .03)], 28, F, cap))
        g.add(bolt_ring(F @ T(0, 0, .012), r * .65, n, r * .065))
    return g


def bottle(M, r, h, mat='cream', strap='steel'):
    """accumulator bottle, Z up, base on z=0"""
    g = lathe([(0, 0), (r * .55, 0), (r * .92, r * .22), (r, r * .55), (r, h - r * .75), (r * .86, h - r * .30), (r * .45, h - r * .05), (r * .30, h, 'steel'),
               (r * .30, h + r * .22), (r * .42, h + r * .24), (r * .42, h + r * .50), (r * .2, h + r * .56), (0, h + r * .56)], 16, M, mat)
    for z in (.28, .68):
        g.add(ring(r * .98, r * 1.09, h * z - r * .10, h * z + r * .10, .006, 16, M, strap))
        g.add(box(r * .30, r * .30, r * .26, .008, M @ T(0, r * 1.14, h * z), strap))
    return g


def finbox(M, w, h, d, n=7, mat='steel', body='dark'):
    """finned heat exchanger, outward +Z, centred in XY"""
    g = box(w, h, d * .6, .015, M @ T(0, 0, d * .3), body)
    for i in range(n):
        y = (i - (n - 1) / 2) * h * .86 / (n - 1)
        g.add(box(w * .9, h * .030, d * .45, .004, M @ T(0, y, d * .78), mat))
    for s in (-1, 1):
        g.add(box(w * .06, h * .98, d * .62, .008, M @ T(s * w * .47, 0, d * .72), mat))
    return g


def junction(M, w, h, d, mat='frame', cover='blue', glands=3):
    """junction box with bolted cover and cable glands at the lower edge (-Y)"""
    g = box(w, h, d, .02, M @ T(0, 0, d / 2), mat)
    g.add(box(w * .80, h * .78, .025, .008, M @ T(0, h * .02, d + .010), cover))
    for a in (-1, 1):
        for b in (-1, 1):
            g.add(bolt(M @ T(a * w * .34, b * h * .32 + h * .02, d + .022), .012, washer=False))
    for i in range(glands):
        x = (i - (glands - 1) / 2) * w * .28
        g.add(cyl(w * .085, 0, w * .16, .005, 8, M @ T(x, -h / 2, d * .5) @ R('X', 90), 'bronze'))
    return g


def pump(M, r, h, mat='frame', cap='bronze'):
    """vertical pump: motor can on a flanged volute"""
    g = lathe([(0, 0), (r * 1.15, 0), (r * 1.25, r * .12), (r * 1.25, r * .42), (r * 1.1, r * .5), (r * .9, r * .55), (r * .9, r * .75, cap), (r * 1.12, r * .78), (r * 1.12, r * .95),
               (r * .86, r * 1.0, mat)] + [(r * (.86 if i % 2 else .78), r * 1.02 + (h - r * 1.5) * i / 8) for i in range(9)] +
              [(r * .7, h - r * .25), (r * .62, h), (r * .25, h), (r * .2, h + r * .2), (0, h + r * .2)], 18, M, mat)
    g.add(bolt_ring(M @ T(0, 0, r * .95), r * 1.0, 6, r * .07))
    g.add(tube(xf(M, [(0, r * .9, r * .25), (0, r * 1.7, r * .25), (0, r * 1.9, r * .7), (0, r * 1.9, r * 1.4)]), r * .28, 10, mat, n=8, collars=[1]))
    return g


def valve(M, r, mat='bronze', wheel='red'):
    """hand valve, spindle along +Z"""
    g = lathe([(0, -r * .5), (r * .42, -r * .5), (r * .5, -r * .2), (r * .42, r * .2), (r * .2, r * .3), (r * .12, r * .4), (r * .12, r * .95), (0, r * .95)], 12, M, mat)
    a = np.linspace(0, 2 * pi, 19)
    g.add(tube(xf(M, np.stack([r * np.cos(a), r * np.sin(a), np.full(19, r * .9)], 1)), r * .12, 6, wheel, smooth=False, caps=False))
    for k in range(3):
        b = k * pi * 2 / 3
        g.add(tube(xf(M, [(0, 0, r * .9), (r * cos(b), r * sin(b), r * .9)]), r * .08, 5, wheel, smooth=False))
    return g


def gearcase(M, a, ra, b, rb, d, mat='frame', cap='bronze'):
    """two-centre gear housing in local XY, outward +Z"""
    g = prism(link2d(a, ra, b, rb, 1.0, 9), d, .02, M, mat)
    for c, r in ((a, ra), (b, rb)):
        F = M @ T(c[0], c[1], d)
        g.add(lathe([(r * .62, -.01), (r * .62, .02), (r * .5, .032), (r * .2, .032), (r * .16, .05), (0, .05)], 18, F, cap))
        g.add(bolt_ring(F, r * .80, 7, r * .075))
    return g


def servo(M, r, h, mat='steel', cap='frame'):
    """drum servo along +Z"""
    P = [(0, 0), (r * .9, 0), (r, r * .1), (r, r * .35), (r * .88, r * .4, mat)]
    k = 5
    for i in range(k):
        z = r * .45 + (h - r * .95) * i / k
        s = (h - r * .95) / k
        P += [(r * .88, z), (r * .96, z + s * .2), (r * .96, z + s * .65), (r * .88, z + s * .85)]
    P += [(r * .88, h - r * .45, cap), (r * 1.06, h - r * .42), (r * 1.06, h - r * .15), (r * .8, h), (0, h)]
    g = lathe(P, 18, M, cap)
    g.add(bolt_ring(M @ T(0, 0, h - r * .02), r * .62, 6, r * .07))
    return g


def clamp(M, r, n=1, mat='steel'):
    """hose clamp block: hose along Z"""
    g = box(r * 2.9 * n + r * .4, r * 2.8, r * .9, r * .2, M, mat)
    g.add(bolt(M @ T(0, r * 1.4, 0) @ R('X', -90), r * .28, washer=False))
    return g


def rail(path, w=.05, h=.09, mat='frame', n=10, nexp=4.5, side=(0, 0, 1), ends=True):
    """flat-bar structural rib swept along a path. side = direction of the wide axis"""
    P = resample(path, n + 1)
    lf = Loft(P, [(h / 2, w / 2)] * (n + 1), nexp, x=side)
    return solid(lf, n, 8, min(w, h) * .18, mat)


def scute(path, w, d, mat='ivory', t=.03, bead=.026, side=(1, 0, 0), out=(0, 1, 0), corner=.55, feats=(), res=.13, n=2.2, **k):
    """small overlapping armour scale"""
    a = Arch(path, side, w, d, n=n, out=out)
    return shell(a, t, res, corner, bead=bead, mat=mat, feats=feats, **k), a


def inner_frame(surf, us, vs, h=-.10, w=.050, d=.036, mat='frame', vr=(.07, .93), ur=(.14, .90), bolts=True):
    """stiffening frame inside a big shell: hoop ribs across, longerons along, gussets where they cross"""
    g = Geo()
    for u in us:
        P = surf.line([(u, vr[0]), (u, .5 * (vr[0] + vr[1])), (u, vr[1])], 11, h)
        N = np.array([surf.frame(u, v)[:3, 2] for v in np.linspace(vr[0], vr[1], len(P))])
        T_ = unit(np.gradient(P, axis=0))
        side = unit(np.cross(N[len(N) // 2], T_[len(T_) // 2]))
        g.add(solid(Loft(list(P), [(w, d)] * len(P), 3.4, x=side), 16, 8, .012, mat))
    for v in vs:
        P = surf.line([(ur[0], v), (.5 * (ur[0] + ur[1]), v), (ur[1], v)], 11, h - d * .4)
        T_ = unit(np.gradient(P, axis=0))
        N = surf.frame(.5, v)[:3, 2]
        side = unit(np.cross(N, T_[len(T_) // 2]))
        g.add(solid(Loft(list(P), [(w * .62, d * .8)] * len(P), 3.4, x=side), 16, 8, .012, mat))
        for u in us:
            F = surf.frame(u, v, h - d * 1.1)
            g.add(box(w * 3.0, w * 3.0, .022, .008, F, 'steel'))
            if bolts:
                for a in (-1, 1):
                    for b in (-1, 1):
                        g.add(bolt(F @ R('X', 180) @ T(a * w * 1.0, b * w * 1.0, .010), .011, washer=False))
    return g


def rung(F, w=.30, h=.085, r=.017, mat='steel'):
    """maintenance step: bent bar on two bolted feet. local X = climbing direction"""
    g = tube(xf(F, [(0, -w / 2, -.01), (0, -w / 2, h * .72), (0, -w / 2 + h * .28, h), (0, w / 2 - h * .28, h), (0, w / 2, h * .72), (0, w / 2, -.01)]), r, 8, mat, smooth=False)
    for e in (-1, 1):
        g.add(box(.085, .050, .016, .005, F @ T(0, e * w / 2, .006), 'frame'))
        g.add(bolt(F @ T(.028, e * w / 2, .014), .008, washer=False))
        g.add(bolt(F @ T(-.028, e * w / 2, .014), .008, washer=False))
    return g


def filler(F, r=.10, mat='bronze'):
    """screw-down filler cap with a T bar and a short retaining chain plate"""
    g = lathe([(r * 1.35, -.02), (r * 1.35, .015), (r * 1.2, .028), (r * 1.02, .028), (r, .045), (r, .075), (r * .85, .09), (r * .3, .09), (0, .09)], 22, F, mat)
    g.add(box(r * 1.5, .028, .036, .008, F @ T(0, 0, .105), 'steel'))
    g.add(bolt_ring(F @ T(0, 0, .018), r * 1.26, 8, .009))
    return g


def metric(surf, u, v):
    """local metres per unit of u and v"""
    e = 4e-3
    a = np.linalg.norm(surf.at(min(u + e, 1), v) - surf.at(max(u - e, 0), v)) / (min(u + e, 1) - max(u - e, 0))
    b = np.linalg.norm(surf.at(u, min(v + e, 1)) - surf.at(u, max(v - e, 0))) / (min(v + e, 1) - max(v - e, 0))
    return a, b


def around(surf, u, v, su, sv, nu=2, nv=2):
    """(u,v) points along the border of a su x sv metre rectangle centred on (u,v)"""
    a, b = metric(surf, u, v)
    out = []
    for i in range(nu + 1):
        for j in range(nv + 1):
            if i in (0, nu) or j in (0, nv):
                out.append((u + (i / nu - .5) * su / a, v + (j / nv - .5) * sv / b))
    return out