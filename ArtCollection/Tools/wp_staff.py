"""Ward staff: what the harbour gangs carry through a crowd. Black lacquered wood as long as the salvage hook, an iron ferrule at either end, a
short broad blade under a red cord at the top, gold bands. Held where the hook is held, so it takes the hook's moves."""
from ck import *
from mechkit import lathe, box, cyl, rivet, tube, prism, ring, resample, T
from wp_hook import LEN, GRIP, SPAN, BEAK, _rod, _hard


def build():
    P = []
    P.append(_rod('shaft_1', 'lacquer', [.110, .200, .300, .408], [.0156, .0160, .0162, .0162], 3))
    P.append(_rod('shaft_2', 'lacquer', [.652, .760, .880, 1.008], [.0162] * 4, 3))
    P.append(_rod('shaft_3', 'lacquer', [1.252, 1.360, 1.480, 1.600], [.0160, .0160, .0158, .0158], 3))
    P.append(_rod('cord', 'cord', [.398, .405, .530, .655, .662], [.0164, .0186, .0188, .0186, .0164], 5, dens=1.2))
    P.append(_rod('wrap', 'leather', [.998, 1.006, 1.130, 1.254, 1.262], [.0162, .0183, .0189, .0183, .0162], 5, dens=1.2))
    g = Geo()
    g.add(lathe([(0, 0), (.0100, .001), (.0170, .008), (.0200, .030), (.0190, .090), (.0215, .096), (.0215, .108), (.0190, .114), (.0165, .116)], 14, None, 'steel'))
    for z in (.040, .060, .080):
        g.add(ring(.0170, .0212, z - .003, z + .003, .0010, 14, None, 'brass'))
    P.append(_hard('foot', g, 'steel', 'A'))
    g = Geo()
    g.add(lathe([(.0160, 1.560), (.0210, 1.563), (.0216, 1.580), (.0190, 1.588), (.0190, 1.660), (.0230, 1.668), (.0230, 1.684), (.0170, 1.694), (0, 1.696)], 14, None, 'steel'))
    for z in (1.605, 1.640):
        g.add(ring(.0180, .0214, z - .003, z + .003, .0010, 14, None, 'brass'))
    g.add(prism([(-.0330, 1.690), (.0420, 1.690), (.0460, 1.700), (.0420, 1.710), (-.0330, 1.710), (-.0370, 1.700)], .0240, .0030, frame((0, .0120, 0), (0, -1, 0), (1, 0, 0)), 'brass'))
    P.append(_hard('collar', g, 'steel', 'A'))
    # ---- the blade: straight back, one long curve for an edge
    n = 20
    s = np.linspace(0, 1, n)
    f = resample(np.array([(.0220, 0, 1.706), (.0330, 0, 1.760), (.0370, 0, 1.820), (.0300, 0, 1.880), (.0120, 0, 1.930), (-.0110, 0, LEN)], float), n)
    b = resample(np.array([(-.0130, 0, 1.706), (-.0150, 0, 1.800), (-.0150, 0, 1.890), (-.0110, 0, LEN + .001)], float), n)
    prof = [(0., .0003), (.12, .0020), (.36, .0040), (.66, .0050), (.90, .0046), (1., .0034)]
    rows = [f + (b - f) * u + np.array((0, 1, 0)) * (sg * h * np.clip((1 - s) * 7, .10, 1))[:, None] for sg in (1, -1) for u, h in (prof if sg > 0 else prof[::-1])]
    p = Part('blade', 'Gear', 'forged', 'A', 1.6)
    p.grid(np.stack(rows, 1), s, np.linspace(0, 1, len(rows) + 1), closed=True)
    P.append(p)
    # ---- the cord and its tassel
    g = Geo()
    g.add(tube([(.0225 * np.cos(t), .0225 * np.sin(t), 1.548) for t in np.linspace(0, 2 * np.pi, 13)], [.0046] * 13, 6, 'canvas', n=18))
    g.add(tube([(.0, -.0240, 1.548), (.004, -.031, 1.520), (.002, -.029, 1.486)], [.0032] * 3, 6, 'canvas', n=5))
    g.add(lathe([(0, 1.392), (.0110, 1.394), (.0090, 1.440), (.0066, 1.474), (.0086, 1.480), (.0070, 1.490), (0, 1.492)], 10, T(.002, -.029, 0), 'canvas'))
    P.append(_hard('tassel', g, 'canvas', 'B', 1.4))
    for p in P:
        p.done()
        p.W = {'root': np.ones(len(p.V))}
        p.P0 = p.V.copy()
    return P
