"""Reaver: a raider's pole arm. A length of hydraulic pipe, a compressor blade from some machine's heart bolted into its end and ground on a stone,
a counterweight cut from a gear, rag and wire where it is held. As long as the salvage hook and held in the same two places, so it takes the hook's moves."""
from ck import *
from mechkit import lathe, box, cyl, rivet, tube, prism, ring, resample, T, R
from wp_hook import LEN, GRIP, SPAN, BEAK, _rod, _hard


def build():
    P = []
    P.append(_rod('shaft_1', 'pipe', [.090, .200, .300, .408], [.0165] * 4, 3))
    P.append(_rod('shaft_2', 'pipe', [.652, .760, .880, 1.008], [.0165] * 4, 3))
    P.append(_rod('shaft_3', 'pipe', [1.252, 1.360, 1.450, 1.560], [.0162] * 4, 3))
    P.append(_rod('cord', 'cord', [.398, .405, .530, .655, .662], [.0166, .0190, .0192, .0190, .0166], 5, dens=1.2))
    P.append(_rod('wrap', 'leather', [.998, 1.006, 1.130, 1.254, 1.262], [.0166, .0188, .0194, .0188, .0166], 5, dens=1.2))
    g = Geo()
    # ---- the gear at the foot
    g.add(ring(.0150, .0440, .062, .082, .0020, 20, None, 'iron'))
    for i in range(10):
        t = 36 * i
        g.add(box(.0140, .0130, .0180, .0020, R('Z', t) @ T(.0480, 0, .072), 'iron'))
    g.add(lathe([(0, 0), (.0060, .002), (.0140, .030), (.0190, .055), (.0220, .060), (.0220, .092), (.0180, .098), (.0165, .098)], 12, None, 'steel'))
    P.append(_hard('foot', g, 'iron', 'A'))
    # ---- couplings where the pipe was joined
    g = Geo()
    for z in (.700, 1.300):
        g.add(prism([(.0235 * np.cos(np.pi / 3 * k), .0235 * np.sin(np.pi / 3 * k)) for k in range(6)], .026, .0022, T(0, 0, z), 'steel'))
        g.add(ring(.0160, .0200, z - .020, z - .013, .0010, 14, None, 'brass'))
    P.append(_hard('couplings', g, 'steel', 'A'))
    # ---- the socket: two cheeks of plate, three bolts
    g = Geo()
    g.add(lathe([(.0160, 1.520), (.0230, 1.522), (.0240, 1.560), (.0210, 1.566), (.0205, 1.600), (0, 1.604)], 12, None, 'steel'))
    for s in (1, -1):
        g.add(prism([(-.0300, 1.545), (.0340, 1.545), (.0420, 1.700), (.0300, 1.730), (-.0260, 1.730), (-.0340, 1.690)], .0050, .0012, frame((0, s * .0098 + .0025, 0), (0, -1, 0), (1, 0, 0)), 'iron'))
        for x, z in ((.0060, 1.590), (.0180, 1.650), (-.0120, 1.680)):
            g.add(rivet(frame((x, s * .0126, z), (0, s, 0), (1, 0, 0)), .0062, 'brass'))
    P.append(_hard('socket', g, 'iron', 'A'))
    # ---- the blade: broad, bellied, swept to a point, hollow ground; a notch behind it that catches
    out = [(-.0300, 1.560), (.0420, 1.560), (.0760, 1.640), (.1180, 1.740), (.1300, 1.810), (.1080, 1.880), (.0600, 1.935), (.0100, LEN)]
    back = [(-.0200, 1.900), (-.0320, 1.830), (-.0300, 1.760), (-.0360, 1.680)]
    p = Part('blade', 'Gear', 'forged', 'A', 1.6)
    n = 26
    s = np.linspace(0, 1, n)
    f = resample(np.array([(x, 0, z) for x, z in out], float), n)
    b = resample(np.array([(x, 0, z) for x, z in [(-.0300, 1.560)] + back[::-1] + [(.0060, LEN)]], float), n)
    prof = [(0., .0004), (.10, .0026), (.34, .0052), (.62, .0060), (.88, .0056), (1., .0046)]
    rows = []
    for sgn in (1, -1):
        for u, h in (prof if sgn > 0 else prof[::-1]):
            k = np.clip(np.minimum(1., (1 - s) * 9), .08, 1)
            q = f + (b - f) * u
            rows.append(q + np.array((0, 1, 0)) * (sgn * h * k)[:, None])
    p.grid(np.stack(rows, 1), s, np.linspace(0, 1, len(rows) + 1), closed=True)
    P.append(p)
    g = Geo()
    g.add(prism([(-.0300, 1.700), (-.0320, 1.740), (-.0760, 1.775), (-.0980, 1.770), (-.0640, 1.735), (-.0480, 1.705)], .0090, .0030, frame((0, .0045, 0), (0, -1, 0), (1, 0, 0)), 'iron'))
    P.append(_hard('fang', g, 'iron', 'A'))
    # ---- a red rag and two tags on a wire
    g = Geo()
    g.add(tube([(.0, -.0240, 1.505), (.010, -.034, 1.470), (.004, -.030, 1.420), (.016, -.036, 1.352)], [.0060, .0085, .0076, .0040], 6, 'canvas', n=8))
    g.add(tube([(-.004, -.0240, 1.505), (-.016, -.032, 1.474), (-.014, -.028, 1.420)], [.0060, .0076, .0050], 6, 'canvas', n=6))
    g.add(tube([(.0170 * np.cos(t), .0170 * np.sin(t), 1.505 + .003 * np.sin(3 * t)) for t in np.linspace(0, 2 * np.pi, 13)], [.0060] * 13, 6, 'canvas', n=18))
    P.append(_hard('rag', g, 'canvas', 'B', 1.2))
    for p in P:
        p.done()
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
