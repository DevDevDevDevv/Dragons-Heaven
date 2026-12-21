"""kit.py : the engineering modules every machine of the collection is built from (first written for the Tollkeeper)"""
from mechkit import *
import math
from math import degrees, radians, sin, cos, pi, atan2, sqrt, hypot
from tk_common import bolt_ring, bearing, bottle, finbox, junction, pump, valve, gearcase, servo, clamp, rail, scute, inner_frame, rung, filler, metric, around, lerp, mir, sd, sx

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)


def fr(o, y, z):
    """frame from Y and Z axes"""
    z = unit(z)
    y = unit(np.asarray(y, float) - z * np.dot(y, z))
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, o
    return M


def beam(a, b, ra, rb=None, x=X, n=3.2, mat='frame', mid=None, nu=6, nv=14, cap=.03):
    """cast limb beam between two joints: superellipse section (rx, ry) at each end, optional middle section"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = rb or ra
    if mid:
        return solid(Loft([a, (a + b) / 2, b], [ra, mid, rb], n, x=x), nu, nv, cap, mat)
    return solid(Loft([a, b], [ra, rb], n, x=x), nu, nv, cap, mat)


def clevis(p, axis, toward, r, gap, t=.05, reach=None, mat='frame'):
    """pair of cheek plates around a pin at p (pin along axis), reaching back along `toward` to the part that carries them"""
    g = Geo()
    reach = reach or r * 2.2
    for q in (-1, 1):
        g.add(prism(link2d((0, 0), r, (0, reach), r * .8, .95, 7), t, t * .2, fr(np.asarray(p, float) + unit(axis) * (q * (gap / 2 + t / 2)) - unit(axis) * t / 2, toward, axis), mat))
    return g


def vertebra(p, d, s=1., wings=True, fwd=(0, -1, 0)):
    """one segment of an exposed spine: steel centrum, bronze disc, eyelet wings. d = up the column"""
    F = fr(p, unit(np.cross(d, X)), d)
    if np.dot(F[:3, 1], fwd) > 0:
        F = F @ R('Z', 180)
    g = lathe([(0, -.085 * s), (.165 * s, -.085 * s), (.200 * s, -.065 * s), (.172 * s, -.035 * s), (.150 * s, 0), (.172 * s, .035 * s), (.200 * s, .065 * s), (.165 * s, .085 * s), (0, .085 * s)], 20, F, 'steel')
    g.add(cyl(.180 * s, .085 * s, .145 * s, .016 * s, 20, F, 'bronze'))
    if wings:
        for e in (-1, 1):
            M = F @ T(e * .13 * s, 0, 0) @ (np.eye(4) if e > 0 else R('Z', 180)) @ R('X', 90)
            g.add(prism([(0, -.05 * s), (.17 * s, -.075 * s), (.25 * s, -.03 * s), (.25 * s, .045 * s), (.17 * s, .065 * s), (0, .06 * s)], .075 * s, .012, M, 'frame', mid=True))
            g.add(ring(.026 * s, .052 * s, -.045 * s, .045 * s, .006, 10, F @ T(e * .325 * s, 0, 0), 'bronze'))
    g.add(box(.09 * s, .20 * s, .09 * s, .015, F @ T(0, .22 * s, -.01), 'frame', taper=(.8, .9)))
    return g, F


def cyl_def(C, name, pa, a, pb, b, r, stroke=(.75, 1.25), pin=(1, 0, 0), port=None, pair=False, **k):
    """register a hydraulic cylinder: barrel eye a rides on bone pa, rod eye b on bone pb. pair=True makes _L and _R,
    mirrored in X; write {S} in a bone name where it takes the side"""
    for s, S in (((1, 'L'), (-1, 'R')) if pair else ((1, ''),)):
        m = v3(s, 1, 1)
        C[name + ('_' + S if pair else '')] = dict(pa=pa.format(S=S), a=v3(*a) * m, pb=pb.format(S=S), b=v3(*b) * m, r=r, stroke=stroke, pin=v3(*pin) * m,
                                                  port=None if port is None else v3(*port) * m, **k)


def ram(m, C, name, obj_a, obj_b=None):
    """a registered cylinder as two skinned halves on the bones hyd_<name>_a / _b"""
    q = C[name]
    B, RD = hydraulic(q['a'], q['b'], q['r'], q['pin'], q.get('barrel', .56), 'frame', port=q['port'], ribs=q.get('ribs', 3), stroke=q['stroke'])
    m.put(obj_a, B, f'hyd_{name}_a')
    m.put(obj_b or obj_a, RD, f'hyd_{name}_b')


def ball(c, r, axis=(0, 0, 1), mat='bronze', n=9, segs=22, cut=0.):
    """ball of a ball joint; cut > 0 flattens the far pole into a neck seat"""
    th = np.linspace(0, pi - cut, n)
    return lathe([(max(r * sin(t), 0) if 0 < t < pi else 0., -r * cos(t)) for t in th] + ([(0, -r * cos(pi - cut))] if cut else []), segs, frame(c, axis), mat)


def lantern(M, s=1.):
    """the line's signal lamp: cage, amber glass, cap and bail. Hangs along -Z from the origin"""
    g = lathe([(0, 0), (.05 * s, 0), (.05 * s, -.05 * s), (.16 * s, -.10 * s), (.17 * s, -.14 * s), (.13 * s, -.16 * s), (0, -.16 * s)], 12, M, 'bronze')
    g.add(lathe([(.115 * s, -.17 * s), (.125 * s, -.26 * s), (.115 * s, -.40 * s), (0, -.40 * s)], 10, M, 'amber', dens=1.2))
    g.add(lathe([(0, -.40 * s), (.15 * s, -.40 * s), (.16 * s, -.43 * s), (.10 * s, -.47 * s), (.04 * s, -.50 * s), (0, -.50 * s)], 12, M, 'bronze'))
    for k in range(4):
        a = pi / 4 + k * pi / 2
        g.add(tube(xf(M, [(.145 * s * cos(a), .145 * s * sin(a), -.15 * s), (.145 * s * cos(a), .145 * s * sin(a), -.41 * s)]), .010 * s, 5, 'bronze', smooth=False))
    return g


def axial(F, deg=0.):
    """frame for a radial plate on a turned part: X along F's axis, Y radial at the given angle, Z across the plate"""
    A = np.eye(4)
    A[:3, 0], A[:3, 1], A[:3, 2] = (0, 0, 1), (1, 0, 0), (0, 1, 0)
    return F @ R('Z', deg) @ A


def lug(p, pin, toward, r=.12, gap=.20, t=.05, reach=None, mat='frame'):
    """clevis lug for a cylinder eye at p, grown out of the part that lies along `toward`"""
    p = np.asarray(p, float)
    toward = unit(np.asarray(toward, float) - unit(pin) * np.dot(toward, unit(pin)))
    return clevis(p, pin, toward, r, gap, t, reach or r * 2.4, mat)


def shell_round(p, d, r, L, body='cream', nose='red', base='bronze'):
    """a heavy shell: banded base, parallel body, ogive nose. p = centre of the base, d = towards the nose"""
    return lathe([(0, 0), (r * .86, 0), (r, r * .10), (r, r * .34), (r * .93, r * .38, body), (r * .93, L * .52), (r, L * .54, base), (r, L * .59), (r * .93, L * .61, nose),
                  (r * .80, L * .78), (r * .52, L * .92), (r * .22, L * .99), (0, L)], 16, frame(p, d), base)


def trunnion(p, root, r, mat='frame'):
    """a stout pin standing out of a part's side for a cylinder eye at p; root is where its boss leaves the part"""
    p, root = np.asarray(p, float), np.asarray(root, float)
    L = float(np.linalg.norm(p - root))
    return lathe([(r * 1.45, 0), (r * 1.45, L - r * .82), (r * 1.15, L - r * .64), (r * .46, L - r * .64), (r * .46, L + r * .64), (r * .86, L + r * .64, 'bronze'), (r * .86, L + r * .84),
                  (r * .56, L + r * .94), (0, L + r * .94)], 14, frame(root, p - root), mat)


def horn(pivot, tip, r0, r1, gap, t=.045, pin=.036, axis=(1, 0, 0), mat='frame'):
    """a lever of two cheek plates from a pivot out to a pin at the tip, for a ram to push"""
    pivot, tip, axis = np.asarray(pivot, float), np.asarray(tip, float), unit(axis)
    d = tip - pivot
    g = Geo()
    for e in (-1, 1):
        g.add(prism(link2d((0, 0), r0, (0, float(np.linalg.norm(d))), r1, .9, 7), t, t * .2, fr(pivot + axis * (e * (gap / 2 + t / 2) - t / 2), d, axis), mat))
    w = gap / 2 + t + .012
    g.add(cyl(pin, -w, w, .008, 10, frame(tip, axis), 'steel'))
    for e in (-1, 1):
        g.add(cyl(pin * 1.7, e * w - .012, e * w + .012, .005, 10, frame(tip, axis), 'bronze'))
    return g
