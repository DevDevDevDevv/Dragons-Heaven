"""make_icons.py -- [check.png]   the marks on both maps: 16 pictures of 128 px in a 4 x 4 sheet, T_DH_MapIcons.png
0 square 1 civic 2 shop 3 inn 4 work 5 garrison 6 tram 7 homes 8 gate 9 the player 10 walker 11 speeder 12 chosen place 13 enemy 14 tram car 15 somebody to talk to"""
import os, sys, math
import numpy as np
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from plan_map import png, col
OUT = os.path.join(os.path.dirname(os.path.dirname(W)), 'Environment', 'City', 'Textures', 'T_DH_MapIcons.png')
S, Q = 128, 4                                                                # pixels of a cell, samples a side
c = (np.arange(S * Q) + .5) / Q - S / 2
X, Y = np.meshgrid(c, c)
INK, PAPER, RED = '#2B211B', '#F1E6C8', '#9A3F2C'


def poly(*p):
    """inside of a polygon, any shape"""
    m = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        if y0 != y1:
            m ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
    return m


def disc(r, x=0, y=0): return np.hypot(X - x, Y - y) < r
def rect(x0, y0, x1, y1): return (X > x0) & (X < x1) & (Y > y0) & (Y < y1)


def grow(p, r):
    """a polygon with a border of r round it: the same corners pushed out from the middle, kept simple by drawing the edges as thick lines"""
    m = poly(*p)
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        m |= np.hypot(X - x0 - t * dx, Y - y0 - t * dy) < r
    return m


class Pic:
    def __init__(s): s.rgb, s.a = np.zeros((*X.shape, 3)), np.zeros(X.shape)
    def put(s, m, h): s.rgb[m] = col(h); s.a[m] = 255; return s
    def done(s):
        a = s.a.reshape(S, Q, S, Q).mean((1, 3))
        w = (s.rgb * s.a[..., None]).reshape(S, Q, S, Q, 3).mean((1, 3)) / np.maximum(a, 1e-3)[..., None]
        w[a < 1] = col(INK)
        return np.dstack([w, a])


def badge(h, *glyph):
    p = Pic().put(disc(58), INK).put(disc(52), PAPER).put(disc(46), h)
    for g in glyph:
        p.put(g[0], g[1]) if isinstance(g, tuple) else p.put(g, PAPER)
    return p


def gear():
    r, a = np.hypot(X, Y), np.arctan2(Y, X)
    return ((r < 23) | ((r < 32) & (np.cos(a * 8) > 0))) & (r > 10)


arc = disc(17, 0, -6) & (Y < -6) | rect(-17, -6.1, 17, 26)
P = [
    badge('#4F8F94', poly((0, -32), (12, -10), (19, 6), (-19, 6), (-12, -10)) | disc(19.5, 0, 8), (disc(10, -4, 9) & ~disc(10, 1, 5), '#4F8F94')),
    badge('#5C7F78', poly((-31, -10), (0, -30), (31, -10)), rect(-30, 20, 30, 28), *[rect(x - 4, -7, x + 4, 18) for x in (-22, -7.5, 7.5, 22)]),
    badge('#B7663F', rect(-26, -4, 26, 26), poly((-24, -28), (24, -28), (33, -6), (-33, -6)), *[(disc(6.6, x, -6) & (Y > -6.1), PAPER) for x in (-26.4, -13.2, 0, 13.2, 26.4)], (rect(-18, 6, -2, 26) | rect(5, 6, 20, 17), '#B7663F'),
          *[(poly((x * .73 - 4.6, -28), (x * .73 + 4.6, -28), (x + 6.4, -6), (x - 6.4, -6)) | disc(6.2, x, -6) & (Y > -6.1), '#7E3A26') for x in (-13.2, 13.2)]),
    badge('#8C4A3A', rect(-24, -14, 14, 22) | rect(-28, 24, 18, 29), (disc(14, 15, 2), PAPER), (disc(7.5, 15, 2) & (X > 14), '#8C4A3A'), (rect(-24, -14, 14, 22), PAPER), *[(np.abs(X - x - 3 * np.sin(Y * .35)) < 2.4) & (Y > -33) & (Y < -19) for x in (-16, -5, 6)]),
    badge('#7B7466', gear()),
    badge('#5E6A44', poly((-25, -27), (0, -33), (25, -27), (25, 0), (16, 20), (0, 33), (-16, 20), (-25, 0)), (poly((0, -20), (5, -6), (18, -6), (8, 3), (12, 17), (0, 8), (-12, 17), (-8, 3), (-18, -6), (-5, -6)), '#5E6A44')),
    badge(RED, rect(-20, -26, 20, 20) | disc(12, -8, -22) | disc(12, 8, -22), (rect(-14, -20, 14, 0), RED), (disc(4, -11, 10) | disc(4, 11, 10), RED), poly((-14, 20), (-7, 20), (-15, 33), (-22, 33)), poly((14, 20), (7, 20), (15, 33), (22, 33))),
    badge('#A8874F', poly((-32, 0), (0, -30), (32, 0)), rect(-22, -2, 22, 26), (rect(-6, 8, 6, 26), '#A8874F')),
    badge('#6A5743', rect(-30, -26, 30, 26), (arc, '#6A5743')),
]
a = [(0, -56), (40, 44), (0, 24), (-40, 44)]
P.append(Pic().put(grow(a, 8), INK).put(grow(a, 3), PAPER).put(poly(*a), RED))
b = [(-34, 10), (-24, -26), (-8, -38), (8, -38), (24, -26), (34, 10), (18, 40), (-18, 40)]
P.append(Pic().put(grow(b, 12), INK).put(grow(b, 6), PAPER).put(poly(*b), '#5E7F6A').put(rect(-22, -12, 22, 0), INK).put(disc(5.5, 0, -6), '#E9A33A').put(rect(-3, 10, 3, 36) | rect(-14, 10, -9, 30) | rect(9, 10, 14, 30), INK))
b = [(0, -50), (13, -18), (15, 30), (0, 44), (-15, 30), (-13, -18)]
P.append(Pic().put(grow(b, 12) | grow([(-36, -4), (-24, -4), (-24, 34), (-36, 34)], 10) | grow([(24, -4), (36, -4), (36, 34), (24, 34)], 10), INK)
         .put(grow(b, 6) | grow([(-36, -4), (-24, -4), (-24, 34), (-36, 34)], 5) | grow([(24, -4), (36, -4), (36, 34), (24, 34)], 5), PAPER).put(poly(*b) | rect(-36, -4, -24, 34) | rect(24, -4, 36, 34), '#B7573F').put(disc(8, 0, 2), INK))
pin = lambda r, y1: disc(r, 0, -20) | poly((-r * .93, -8), (r * .93, -8), (0, y1))
P.append(Pic().put(pin(40, 62), INK).put(pin(34, 52), PAPER).put(pin(29, 45), RED).put(disc(12, 0, -20), PAPER))
b = [(0, -36), (30, 0), (0, 36), (-30, 0)]
P.append(Pic().put(grow(b, 10), INK).put(grow(b, 4), PAPER).put(poly(*b), RED))
b = [(-16, -44), (16, -44), (16, 44), (-16, 44)]
P.append(Pic().put(grow(b, 12), INK).put(grow(b, 6), PAPER).put(poly(*b), RED).put(rect(-9, -36, 9, -22) | rect(-9, 22, 9, 36), INK))
P.append(Pic().put(grow([(-40, -34), (40, -34), (40, 14), (-40, 14)], 12) | grow([(-22, 20), (4, 20), (-24, 48)], 8), INK).put(grow([(-40, -34), (40, -34), (40, 14), (-40, 14)], 6) | grow([(-20, 16), (0, 16), (-22, 44)], 3), PAPER).put(disc(6.5, -24, -10) | disc(6.5, 0, -10) | disc(6.5, 24, -10), INK))
sheet = np.vstack([np.hstack([P[r * 4 + i].done() for i in range(4)]) for r in range(4)])
png(OUT, sheet)
if '--' in sys.argv and sys.argv[sys.argv.index('--') + 1:]:
    k = sheet[..., 3:] / 255
    png(sys.argv[sys.argv.index('--') + 1], sheet[..., :3] * k + col('#DCC79A') * (1 - k))
print('ICONS', sheet.shape)
