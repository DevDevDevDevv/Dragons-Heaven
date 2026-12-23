"""the tram's line: a closed ring. The ring street is open where Gate Avenue crosses it, so the track goes on there by itself, on an arch high enough
for the walkers. Read by plan.py's tail and by plan_quick.py, after the stations have been given their places: they stay where they are, and the track
is drawn straight along every platform.   track(d), rail_z(d) go round and round; STOPS, PROPS and POI are brought up to date"""
RISE = 5.0                                                                  # how much higher the rail lies over the avenue
AVENUE = [s for s in ST if s['n'] == 'Gate Avenue'][0]


def _close():
    global TR, Lt, STOPS, PROPS, RZ, ARCH
    st = [p for p in PROPS if p['m'] == 'station']
    P = np.asarray(TR, float)
    if math.hypot(*(P[0] - P[-1])) > 3:                                      # the piece that was missing: a smooth bend from one end to the other
        a, b = P[-1], P[0]
        ta, tb = P[-1] - P[-8], P[7] - P[0]
        ta, tb = ta / np.linalg.norm(ta), tb / np.linalg.norm(tb)
        L = np.linalg.norm(b - a)
        t = np.linspace(0, 1, int(L) + 1)[1:-1, None]
        P = np.concatenate([P, (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * L * ta + (-2 * t ** 3 + 3 * t ** 2) * b + (t ** 3 - t ** 2) * L * tb])
    n = int(round(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum()))
    for _ in range(3):                                                      # one point a metre, evenly
        Q = np.vstack([P, P[:1]])
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        u = np.linspace(0, l[-1], n, endpoint=False)
        P = np.stack([np.interp(u, l, Q[:, 0]), np.interp(u, l, Q[:, 1])], 1)
    # smooth all round, near where it was, but dead straight through the stations: least squares
    I = np.eye(n)
    D3 = np.roll(I, -2, 1) - 3 * np.roll(I, -1, 1) + 3 * I - np.roll(I, 1, 1)
    w, G = np.full(n, .08), P.copy()
    for s in st:
        c = np.array([s['x'], s['y']])
        i = int(np.argmin(np.hypot(*(P - c).T)))
        yaw = math.radians(s['yaw'])
        e = np.array([-math.sin(yaw), math.cos(yaw)])                       # along the platform
        if e @ (P[(i + 3) % n] - P[i - 3]) < 0:
            e = -e
        for k in range(-20, 21):
            G[(i + k) % n], w[(i + k) % n] = c + e * k, 1e5
    A = 400 * D3.T @ D3 + np.diag(w)
    P = np.stack([np.linalg.solve(A, w * G[:, q]) for q in (0, 1)], 1)
    dd = np.min(np.hypot(P[:, None, 0] - G[None, :, 0], P[:, None, 1] - G[None, :, 1]), 1)
    print('track moved by at most %.2f m, at' % dd.max(), P[int(dd.argmax())].round())
    TR = np.vstack([P, P[:1]])
    Lt = np.r_[0, np.cumsum(np.linalg.norm(np.diff(TR, axis=0), axis=1))]
    # how high: along the ground, smoothed all round; level at the platforms; up and over the avenue
    m = int(Lt[-1])
    H = np.array([float(z(*track(d)[0])) for d in np.linspace(0, Lt[-1], m, endpoint=False)])
    k = np.hanning(75)
    H = np.convolve(np.concatenate([H[-60:], H, H[:60]]), k / k.sum(), 'same')[60:-60]
    S = np.linspace(0, Lt[-1], m, endpoint=False)
    gap = lambda a, b: (a - b + Lt[-1] / 2) % Lt[-1] - Lt[-1] / 2
    where = lambda x, y: float(Lt[np.argmin(np.hypot(TR[:, 0] - x, TR[:, 1] - y))])
    AP = AVENUE['P']
    ARCH = float(min(Lt[:-1], key=lambda d: np.min(np.hypot(*(AP - track(d)[0]).T))))
    STOPS = []
    for s in st:
        d = where(s['x'], s['y'])
        s['z'] = round(float(np.interp(d, S, H, period=Lt[-1])), 3)
        a = math.radians(s['yaw'])
        STOPS.append((s['stop'], d, [s['x'] + 9.4 * math.cos(a), s['y'] + 9.4 * math.sin(a)]))
        q = np.abs(gap(S, d))
        f = np.clip((34 - q) / 14, 0, 1)
        H = H + (s['z'] - H) * f * f * (3 - 2 * f)
    # the climb begins behind the last platform on each side and is as long as there is room
    lo = min((ARCH - d) % Lt[-1] for _, d, _ in STOPS) - 21
    hi = min((d - ARCH) % Lt[-1] for _, d, _ in STOPS) - 21
    g = gap(S, ARCH)
    f = np.where(g < 0, np.clip((lo + g) / (lo - 13), 0, 1), np.clip((hi - g) / (hi - 13), 0, 1))
    q = .22                                                                 # an even climb with eased ends
    e = np.where(f < q, f * f / (2 * q), np.where(f > 1 - q, (1 - q) - (1 - f) ** 2 / (2 * q), f - q / 2)) / (1 - q)
    H = H + RISE * e
    RZ = H
    print('ring of %.0f m, arch at %.0f m, room %.0f and %.0f m, steepest %.1f %%' % (Lt[-1], ARCH, lo, hi, 100 * np.abs(np.gradient(H)).max()))


def track(d):
    d = d % Lt[-1]
    p = np.array([np.interp(d, Lt, TR[:, 0]), np.interp(d, Lt, TR[:, 1])])
    a, b = (d - 1) % Lt[-1], (d + 1) % Lt[-1]
    t = np.array([np.interp(b, Lt, TR[:, 0]) - np.interp(a, Lt, TR[:, 0]), np.interp(b, Lt, TR[:, 1]) - np.interp(a, Lt, TR[:, 1])])
    return p, t / (np.linalg.norm(t) + 1e-9)


def rail_z(d):
    n = len(RZ)
    return float(np.interp((d % Lt[-1]) / Lt[-1] * n, np.arange(n + 1), np.r_[RZ, RZ[0]]))


def _lay():
    """beams, piers and the arch"""
    global PROPS
    PROPS = [p for p in PROPS if not p['m'].startswith('tram')]
    L = Lt[-1]
    nb = int(round(L / 10 / 2)) * 2
    st = [d for _, d, _ in STOPS]
    others = [s for s in ST if s['n'] != 'Ring Street']
    av = AVENUE['hw'] + 5.6                                                 # the arch stands on its own feet beside the road
    for i in range(nb):
        d0, d1 = i * L / nb, (i + 1) * L / nb
        a, b = track(d0)[0], track(d1)[0]
        za, zb = rail_z(d0), rail_z(d1)
        c, l = (a + b) / 2, math.hypot(*(b - a))
        prop('tram_beam', c[0], c[1], math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2, (za + zb) / 2, (1, math.hypot(l, zb - za) / 10, 1), roll=round(-math.degrees(math.atan2(zb - za, l)), 3))
        if i % 2 == 0:
            p, t = track(d0)
            g = float(z(*p))
            cross = [s for s in others if np.min(np.hypot(s['P'][:, 0] - p[0], s['P'][:, 1] - p[1])) < s['hw'] + (6.5 if s is AVENUE else 2.5)]
            if not cross:
                h = rail_z(d0) - g                                           # a pier reaches from the paving to the beam, however high that is
                prop('tram_leg', p[0], p[1], math.atan2(t[1], t[0]) - math.pi / 2, g, (1, 1, (9.17 + h) / 9.17))
    p, t = track(ARCH)
    prop('tram_arch', p[0], p[1], math.atan2(t[1], t[0]) - math.pi / 2, rail_z(ARCH))
    q = track(ARCH - 19)[0], track(ARCH + 19)[0]
    print(nb, 'beams,', sum(p['m'] == 'tram_leg' for p in PROPS), 'piers; the arch stands at', q[0].round(1).tolist(), q[1].round(1).tolist(), 'ground', [round(float(z(*w)), 2) for w in q], 'rail', round(rail_z(ARCH), 2),
          'bend under it %.2f m' % np.linalg.norm((q[0] + q[1]) / 2 - p))


_close()
_lay()
