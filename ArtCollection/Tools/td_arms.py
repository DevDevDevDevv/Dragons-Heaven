"""Theodolite's one arm, long and jointed like a draughtsman's lamp, holds the ranging staff: a banded pole ten metres long with the target
marker at its head and a sliding spike at its foot, which is driven into the ground as a fourth leg before the gun fires"""
from td_common import *


def shoulder(m):
    c = J['sho'] * [1, 1, 0]
    g = lathe([(0, 7.73), (.34, 7.73), (.36, 7.76), (.36, 7.82), (.27, 7.86), (.25, 7.92), (.10, 7.94)], 30, T(*c), 'frame')
    g.add(bolt_ring(T(c[0], c[1], 7.82), .315, 12, .018))
    g.add(cyl(.085, 7.80, 8.44, .010, 18, T(*c), 'chrome'))
    g.add(prism(link2d((0, 0), .20, (-.52, .26), .16, .9, 9), .07, .012, T(c[0], c[1], 8.36), 'frame'))
    g.add(beam((.92, .04, 7.74), (.94, .02, 8.40), (.07, .10), (.06, .08), x=X, nu=4, nv=10, cap=.012))
    p = CYL['sho']['a']
    g.add(trunnion(p, (p[0], p[1], 7.74), .07))
    m.put('Arms.Shoulder_Bracket', g, 'yaw')


def upper(m):
    F = frame(J['sho'], Z, UAD)
    g = lathe([(.09, -.16), (.17, -.16), (.19, -.14), (.19, .14), (.17, .16), (.09, .16)], 26, F, 'steel')
    for o in (-.095, .095):
        g.add(beam(ua(.06, 0, o), ua(LUA - .02, 0, o), (.034, .085), (.030, .060), x=tuple(AX), nu=8, nv=10, cap=.010, n=4, mid=(.030, .070)))
    for i in range(5):
        a = .30 + .26 * i
        g.add(cyl(.018, -.095, .095, .003, 8, frame(ua(a, .03), AX, UAD), 'steel'))
        if i < 4:
            a_, b_ = ua(a, .03, -.09 if i % 2 else .09), ua(a + .26, .03, .09 if i % 2 else -.09)
            g.add(cyl(.013, 0, float(np.linalg.norm(b_ - a_)), .003, 8, frame(a_, b_ - a_), 'steel'))
    g.add(cyl(.052, -.20, .20, .008, 16, frame(J['elb'], AX, UAD), 'chrome'))
    for e in (-1, 1):
        g.add(lathe([(.105, .13), (.105, .165), (.075, .18), (.03, .18), (.026, .20), (0, .20)], 20, frame(J['elb'], AX * e, UAD), 'bronze'))
    g.add(beam(CYL['sho']['b'], ua(.78, .0, -.08), (.05, .05), x=tuple(UAD), nu=2, nv=8, cap=.01))
    q = CYL['elb']['a']
    g.add(beam(ua(.48, 0, -.09), q, (.045, .05), x=tuple(UAD), nu=2, nv=8, cap=.01))
    g.add(beam(ua(.48, 0, .09), q, (.045, .05), x=tuple(UAD), nu=2, nv=8, cap=.01))
    g.add(tube([ua(.02, .12, .20), ua(.45, .11, .16), ua(1.0, .10, .15), ua(LUA - .05, .14, .20), fa(.10, .15, .20), fa(.40, .11, .14)], .022, 8, 'hosered', rib=.030, collars=[.1, .45, .8]))
    m.put('Arms.Upper_Frame', g, 'upperarm')
    A = Arch([ua(.10, .17), ua(.40, .23), ua(.90, .23), ua(1.36, .16)], AX, [.18, .27, .25, .14], [.08, .20, .19, .07], n=2.2, out=UN, amax=[72, 86, 86, 74])
    g = shell(A, .036, .11, .12, bead=.030, mat='cream', label='armupper', feats=[feat('hatch', .44, .5, .36, .24, .07)] + slots(.82, .5, 3, .07, .10, .026, 'v'))
    for u, v in ((.12, .22), (.12, .78), (.68, .06), (.68, .94), (.92, .5)):
        g.add(bolt(A.frame(u, v, .002), .018))
    m.put('Arms.Upper_Armor', g, 'upperarm')


def fore(m):
    g = lathe([(.055, -.090), (.125, -.090), (.135, -.075), (.135, .075), (.125, .090), (.055, .090)], 26, frame(J['elb'], AX, FAD), 'steel')
    g.add(solid(Loft([fa(.02), fa(.30), fa(.80), fa(LFA - .10), fa(LFA)], [(.065, .075), (.085, .095), (.066, .076), (.056, .060), (.070, .070)], 3., x=tuple(AX)), 14, 18, .016, 'frame'))
    q = CYL['elb']['b']
    g.add(beam(fa(.40), q, (.045, .055), x=tuple(FAD), nu=2, nv=8, cap=.01))
    # the fist: a split collar in a gimbal, two screws, a drive roller for the staff
    w = J['wri']
    d = unit((ST - w) * [1, 1, 0])
    n = v3(-d[1], d[0], 0)
    g.add(ball(w, .098, Z, 'bronze', 9, 22))
    g.add(beam(w, ST - d * .10, (.07, .12), (.06, .15), x=tuple(n), nu=3, nv=12, cap=.012))
    F = T(*ST)
    g.add(lathe([(.094, -.24), (.135, -.24), (.150, -.22), (.150, -.14), (.128, -.12), (.128, .12), (.150, .14), (.150, .22), (.135, .24), (.094, .24)], 30, F, 'frame'))
    for z in (-.18, .18):
        g.add(box(.09, .11, .070, .012, fr(ST + d * .165 + v3(0, 0, z), Z, d) @ R('X', 90), 'steel'))
        g.add(cyl(.016, -.10, .10, .003, 8, frame(ST + d * .175 + v3(0, 0, z), n, Z), 'bronze'))
    g.add(cyl(.085, -.05, .05, .010, 20, frame(ST + n * .165, d, Z), 'rubber'))
    g.add(servo(frame(ST + n * .165 + d * .06, d, Z), .065, .20))
    g.add(beam(ST + n * .10, ST + n * .20, (.05, .10), x=tuple(d), nu=2, nv=8, cap=.01))
    m.put('Arms.Fore_Frame', g, 'forearm')
    A = Arch([fa(.05, .19), fa(.30, .22), fa(.75, .19), fa(1.10, .13)], AX, [.15, .21, .19, .10], [.08, .16, .14, .05], n=2.2, out=FN, amax=[72, 86, 86, 72])
    g = shell(A, .034, .10, .12, bead=.028, mat='green', label='armfore', feats=[feat('groove', .46, .5, .44, .18, .06)])
    for u, v in ((.12, .22), (.12, .78), (.70, .07), (.70, .93)):
        g.add(bolt(A.frame(u, v, .002), .016))
    m.put('Arms.Fore_Armor', g, 'forearm')


def staff(m):
    P = [(0, -ST_DN + .30, 'steel'), (.080, -ST_DN + .30, 'steel'), (.088, -ST_DN + .34, 'steel'), (.088, -ST_DN + .46, 'steel')]
    z, i = -ST_DN + .46, 0
    while z < ST_UP - .75:
        c = 'red' if i % 2 == 0 else 'cream'
        z1 = min(z + .40, ST_UP - .70)
        P += [(.074, z + .003, c), (.074, z1, c)]
        z, i = z1, i + 1
    P += [(.090, z + .01, 'steel'), (.090, z + .09, 'steel'), (.050, z + .12, 'steel'), (.045, z + .40, 'steel'), (0, z + .40, 'steel')]
    F = T(*ST)
    g = lathe(P, 24, F, 'red')
    for k in range(12):                                          # small steel division collars
        zz = -ST_DN + .46 + .80 * k
        if zz < ST_UP - .8 and abs(zz) > .30:
            g.add(ring(.070, .083, zz - .012, zz + .012, .003, 22, F, 'steel'))
    # the marker head: a boxed pair of lenses, a lamp in a cage, two reflecting triangles, a pennant
    t = ST_UP - .30
    g.add(box(.26, .30, .22, .03, F @ T(0, 0, t), 'cream'))
    g.add(lens(frame(ST + v3(-.055, -.15, t + .02), -Y, Z), .060, mat='lens', rimmat='bronze', hood=.05))
    g.add(lens(frame(ST + v3(.065, -.15, t - .01), -Y, Z), .038, mat='lens', rimmat='bronze', hood=.04))
    g.add(finbox(frame(ST + v3(0, .15, t), Y, X), .20, .16, .06, 5))
    g.add(cyl(.030, t + .10, t + .20, .005, 12, F, 'steel'))
    g.add(lantern(F @ T(0, 0, t + .19), .62))
    for s in (-1, 1):
        G = F @ T(s * .30, 0, t - .42)
        g.add(prism([(0, .15), (-.13, -.08), (.13, -.08)], .022, .005, G @ R('X', 90) @ T(0, 0, -.011), 'red' if s > 0 else 'cream'))
        g.add(cyl(.014, .05, .24, .003, 8, frame(ST + v3(0, 0, t - .42), X * s, Z), 'steel'))
    A = Arch([ST + v3(.075, .02, t - .80), ST + v3(.32, .08, t - .86), ST + v3(.62, .02, t - .92), ST + v3(.98, .12, t - 1.02)], Z, [.21, .17, .12, .02], [.002, .012, .008, .001], n=2.0, out=(0, -1, 0), amax=70)
    g.add(shell(A, .008, .08, .02, bead=0, mat='canvas', mat_in='canvas', label=''))
    for z in (t - .64, t - .97):
        g.add(ring(.072, .092, z - .014, z + .014, .003, 18, F, 'steel'))
    m.put('Weapons.Ranging_Staff', g, 'staff')
    # inner tube with the spike
    g = lathe([(0, -ST_DN + 2.4), (.056, -ST_DN + 2.4), (.056, -ST_DN + .05), (.070, -ST_DN + .04, 'bronze'), (.070, -ST_DN - .04, 'bronze'), (.040, -ST_DN - .06, 'steel'), (.034, -ST_DN - .20, 'steel'), (0, -ST_DN - .42, 'steel')], 20, F, 'chrome')
    g.add(lathe([(.05, -ST_DN + .10), (.17, -ST_DN + .12), (.18, -ST_DN + .14), (.18, -ST_DN + .165), (.05, -ST_DN + .20)], 24, F, 'frame'))
    m.put('Weapons.Ranging_Staff_Spike', g, 'staff_low')


def build(m):
    shoulder(m)
    upper(m)
    fore(m)
    staff(m)
    ram(m, CYL, 'sho', 'Arms.Ram_Shoulder_barrel', 'Arms.Ram_Shoulder_rod')
    ram(m, CYL, 'elb', 'Arms.Ram_Elbow_barrel', 'Arms.Ram_Elbow_rod')
