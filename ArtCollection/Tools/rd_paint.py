# executed by av_tex.py when the kit is one of rd_build's: raiders in sun-bleached cloth and plates cut from dead machines, the gangs in town
# clothes and lacquer. The painter's hand (cloth, leather, enamel, metal, stamps) is Avocet's and the trooper's
exec(compile(open(os.path.join(W, 'tp_paint.py'), encoding='utf8').read(), 'tp_paint.py', 'exec'))
import rd_body
TAU = 2 * math.pi
KIND = rd_body.KIND
#            cloth: main      wrap       head       strip      legs       sleeve     long       vest       lining
PAL = dict(raider=dict(main='#B39A6A', wrap='#8E3A2A', head='#D2C4A0', strip='#A08E6A', legs='#4E4B42', sleeve='#A58B5E', long='#4A3A34', vest='#5C4032', lining='#4C2019'),
           chief=dict(main='#9A7C4A', wrap='#6E2A26', head='#D2C4A0', strip='#8E7E5E', legs='#38352F', sleeve='#8E7146', long='#3A2C30', vest='#5C4032', lining='#3A1814'),
           tough=dict(main='#C9BB98', wrap='#2F6470', head='#D2C4A0', strip='#A08E6A', legs='#3C4250', sleeve='#C9BB98', long='#4A3A34', vest='#6A4030', lining='#1E3A42'),
           mask=dict(main='#2C2A3A', wrap='#B0382C', head='#D2C4A0', strip='#A08E6A', legs='#23222A', sleeve='#7C6A8A', long='#33304A', vest='#6A4030', lining='#1B1926'))[KIND]
TEAL, RUST, MUST, BONE, WINE = '#4E7C78', '#8E4A2A', '#B8923E', '#DCD2B8', '#7A2622'
PLATES = dict(scrap=TEAL if KIND == 'raider' else '#5C6A72', scrap2=RUST, scrap3=MUST, lacquer='#E9E1CE', lacquer2=WINE)
DUSTY = KIND in ('raider', 'chief')


def patchy(q, c, seed, amount=.35):
    """bleached by the sun in cloudy patches, darkened towards the ground"""
    k = sst(-.15, .45, fbm(q.P, 9., 3, seed)) * amount
    return mix(c, c * 1.5 + .05, k) * (1 - .18 * sst(.75, .25, q.P[:, 2]))[:, None]


def ragged(q, c, col):
    """a torn hem: frayed pale threads, dirt above them"""
    e, out, v = edge(q)
    L = np.ptp(q.part.C[..., 0])
    d = (1 - q.u) * L
    c = mix(c, c * .60, sst(.09, .0, d) * (.45 + .4 * fbm(q.P, 40., 3, 5)))
    return mix(c, flat(q, col), sst(.0060, .0010, d) * .55), out


def mask_face(q, c):
    """the drawn face of the lacquered mask"""
    p = q.part
    v = np.where(q.v < .5, q.v * 2, (1 - q.v) * 2)
    out = q.v < .5
    a = 2 * v - 1
    x, y = np.abs(a) * .122, (q.u - .70) * .188
    ink = lambda k, col='#1B1518': mix(c, flat(q, col), np.clip(k, 0, 1) * out)
    lid = y + .10 * (x - .034) - .0022 * np.cos((x - .036) / .020 * 1.4)
    c = ink(sst(.0062, .0050, np.abs(lid)) * sst(.0135, .0160, x) * sst(.0610, .0585, x) * 1.)
    c = ink(sst(.0022, .0012, np.abs(lid - .0078)) * sst(.012, .02, x) * sst(.070, .062, x))
    c = mix(c, flat(q, '#F0A030'), (sst(.0040, .0026, np.hypot(x - .034, (y + .0004) * 1.0)) * out))
    br = np.abs(y - .0235 - .16 * (x - .012) + 5.0 * np.clip(x - .046, 0, 1) ** 2 * 1.2)
    c = ink(sst(.0052, .0034, br + .10 * np.clip(x - .04, 0, 1)) * sst(.010, .014, x) * sst(.078, .070, x), WINE)
    c = ink(sst(.0024, .0014, np.abs(y + .0570 + .9 * x ** 2 * 6)) * sst(.0165, .0150, x), '#8E2A22')
    # two strokes down from the eyes, as on a heron's cheek, and a disc between the brows
    c = ink(sst(.0040, .0026, np.abs(x - .040 + .30 * (y + .010))) * sst(-.010, -.014, y) * sst(-.050, -.040, y), WINE)
    c = ink(sst(.0078, .0066, np.hypot(x, y - .040)), WINE)
    return c


def paint(q):
    p = q.part
    n, m0 = p.name, p.mat
    mats = set(np.unique(q.mat))
    sd = sum(map(ord, n)) % 97
    root = n.split('_')[0]
    if p.group == 'Cloth':
        if m0 in ('leather', 'rubber', 'glove'):
            if m0 == 'glove':
                return leather(q, '#3B2A20' if KIND != 'mask' else '#1E1A1C', sd, '#7A5A3E', .9)
            if m0 == 'leather':
                c, r, m, b = leather(q, '#4A3424' if DUSTY else '#2C211C', sd, '#86643F', .9)
                if DUSTY:
                    c = mix(c, flat(q, '#A48A60'), sst(.16, .0, q.P[:, 2]) * (.40 + .4 * fbm(q.P, 30., 3, 8)))
                return c, r, m, b
            c = flat(q, '#2A2725') * (1 + .15 * fbm(q.P, 40., 3, 2))[:, None]
            return mix(c, flat(q, '#8E7350'), sst(.030, .004, q.P[:, 2]) * (.55 if DUSTY else .2) + .1), .9, 0., None
        if m0 == 'skin':
            c = flat(q, dict(tough='#B9835C', mask='#8E5E40').get(KIND, '#A87450'))
            c = c * (1 + .06 * fbm(q.P, 30., 3, 4))[:, None]
            c = mix(c, c * .62, sst(-.1, -.9, q.N[:, 2]) * .6)
            return c, np.full(len(q.u), .62, np.float32), 0., None
        if m0 == 'hair':
            t = noise(np.stack([q.P[:, 0] * 900 + q.P[:, 1] * 500, q.P[:, 2] * 30, 0 * q.u], 1), 1., 3) if False else np.sin(q.v * 620 + 3 * np.sin(q.u * 9))
            c = flat(q, '#221C1E') * (1 + .35 * t * sst(.2, .9, np.abs(t)))[:, None]
            return mix(c, flat(q, '#5A4A54'), sst(.45, .65, q.u) * sst(.9, .7, q.u) * .35), np.full(len(q.u), .5, np.float32), 0., None
        if m0 == 'straw':
            c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.full(len(q.u), .55, np.float32), 0.
            base = flat(q, '#3A2C2A')                                                               # lacquered nearly black over the weave, worn to straw at the rim and the peak
            weave = .5 + .5 * np.sin(q.u * TAU * 60) * np.sin(q.v * TAU * 150)
            c = base * (.80 + .35 * weave)[:, None]
            worn = sst(.93, .99, q.u) + sst(.06, .0, q.u) + sst(.25, .60, fbm(q.P, 14., 4, 9)) * .6
            c = mix(c, flat(q, '#B0904E') * (.75 + .4 * weave)[:, None], np.clip(worn, 0, 1) * .8)
            for a_, w_ in ((.62, .012), (.66, .004)):
                c = mix(c, flat(q, WINE), sst(w_, w_ * .8, np.abs(q.u - a_)) * .9)
            k = q.mat == 'under'
            c = np.where(k[:, None], flat(q, '#7A5E36') * (.65 + .5 * weave)[:, None], c)
            c = np.where((q.mat == 'trim')[:, None], flat(q, WINE), c)
            return c, r, me_, None
        col = PAL.get({'scarf': 'wrap', 'jacket': 'sleeve', 'trouser': 'legs', 'coat': 'main', 'hood': 'wrap'}.get(m0, m0), '#808080')
        c, r, m, b = cloth(q, col, sd, .0030, 1.25 if DUSTY else .7)
        if DUSTY:
            c = patchy(q, c, sd)
        elif m0 not in ('strip',):
            c = patchy(q, c, sd, .12)
        if root == 'tunic' and DUSTY:
            t = np.abs(np.sin(math.pi * (q.v * 26 + .25 * np.sin(q.u * 9))))
            c = mix(c, c * .55, sst(.22, .02, t) * .75)
            c = mix(c, flat(q, '#D8C8A0'), stitch(q, (t - .10) * .012, q.x) * .5)
        if root == 'tunic' and not DUSTY:
            x = (q.v - .25) * .95
            c = mix(c, c * .60, np.exp(-((np.abs(x) - .0142) / .0010) ** 2) * .8)
            for u0 in np.arange(.16, .95, .115):
                c = mix(c, flat(q, '#4A3A2A'), sst(.0050, .0042, np.hypot((q.u - u0) * .46, x)))
            c = mix(c, c * .80, sst(.0010, .0004, np.abs(((q.v * 48) % 1) - .5) / 48 * .95) * .5)            # a fine stripe
        if root in ('rag', 'apron', 'cowl'):
            c, out = ragged(q, c, '#E4D8B4')
            if root == 'cowl':
                L = np.ptp(p.C[..., 0]) / 2
                z = q.P[:, 2]
                k = sst(.0040, .0028, np.abs(z - 1.318 - .010 * np.sin(q.v * TAU * 4))) + sst(.0110, .0095, np.abs(z - 1.300 - .010 * np.sin(q.v * TAU * 4)))
                c = mix(c, flat(q, '#D9B45A'), np.clip(k, 0, 1) * .55 * sst(-.35, .1, fbm(q.P, 45., 3, 6)))        # what is left of a woven border
                c = np.where((q.mat == 'lining')[:, None], c * .5, c)
            else:
                c = np.where(out[:, None], c, c * .55)
        if root in ('shinwrap', 'armwrap'):
            c = mix(c, c * .5, sst(.30, .02, (q.u * (9.5 if root == 'shinwrap' else 16) + q.v) % 1) * .5)
        if root == 'turban' and n != 'turban_end':
            c = mix(c, flat(q, PAL['wrap']), sst(.020, .012, np.abs(((q.v + .06 * np.sin(q.u * 20)) % 1) - .28)) * .8)     # one red thread runs through it
        if n == 'turban_end':
            d = (1 - q.u) * np.ptp(p.C[..., 0])
            c = mix(c, flat(q, PAL['wrap']), (sst(.012, .010, np.abs(d - .030)) + sst(.003, .002, np.abs(d - .050))) * .85)
        if root == 'scarf' and 'tail' in n:
            d = (1 - q.u) * np.ptp(p.C[..., 0])
            for d0, w_ in ((.04, .010), (.07, .003), (.11, .010), (.14, .003)):
                c = mix(c, flat(q, '#D9B45A'), sst(w_, w_ * .8, np.abs(d - d0)) * .7)
        if root == 'kerchief':
            c, out, e = hem(q, c, '#E4D8B4', .008)
            g = np.stack([((q.x + q.y) / .030) % 1 - .5, ((q.x - q.y) / .030) % 1 - .5], 1)                                # small white rings
            d = np.hypot(g[:, 0], g[:, 1])
            c = mix(c, flat(q, '#E4D8B4'), (sst(.17, .13, d) - sst(.09, .05, d)) * .85 * sst(-.5, 0, fbm(q.P, 40., 3, 3)) * out)
        if root in ('vest', 'cap'):
            g = sst(.10, .05, np.abs((q.x / .034) % 1 - .5)) * .5 + sst(.10, .05, np.abs((q.y / .034) % 1 - .5)) * .5     # a checked wool
            c = mix(c, c * .62, g * .8)
            c = mix(c, flat(q, '#C99A4A'), (sst(.035, .015, np.abs((q.x / .068 + .25) % 1 - .5)) + sst(.035, .015, np.abs((q.y / .068 + .25) % 1 - .5))) * .35)
            if root == 'vest':
                c, out, e = hem(q, c, '#D8C49A', .008)
                c = np.where(out[:, None], c, flat(q, '#3E3440'))
        if m0 == 'long' and root in ('coat', 'skirt', 'collar'):
            if root == 'skirt':
                c, out, e = hem(q, c, '#B8923E', .010)
                d = (1 - q.u) * np.ptp(p.C[..., 0])
                w_ = .012 * np.abs(((q.v * 28) % 1) - .5) * 2
                c = mix(c, flat(q, PAL['wrap']), sst(.0050, .0036, np.abs(d - .046 - w_)) * .9 * out)               # a border of waves
                c = mix(c, flat(q, '#D9B45A'), (sst(.0020, .0012, np.abs(d - .030)) + sst(.0020, .0012, np.abs(d - .074))) * .8 * out)
                c = np.where(out[:, None], c, flat(q, WINE) * .7)
            if root == 'collar':
                c, out, e = hem(q, c, '#D9B45A', .006)
            if root == 'coat':
                x = (q.v - tp_body.CLOSE) * .95
                c = mix(c, flat(q, '#D9B45A'), sst(.0024, .0014, np.abs(x + .006)) * .8)
                # the gang's mark, a heron's wing, across the back
                X, Y = -(q.v - .75) * .95, (q.u - .58) * .46
                wing = mp.union(*[mp.rect(.150 - .020 * i, .012).at(.010 * i - .012, -.022 * i + .030, 24 - 7 * i) for i in range(5)])
                c = stamp(q, c, wing | mp.disc(.020).at(-.085, .052), X, Y, '#D9B45A', .85, 3)
        if m0 == 'long' and root not in ('coat', 'skirt', 'collar'):
            c, out = ragged(q, c, '#B9A888')
        if root == 'sash':
            d = (1 - q.u) * np.ptp(p.C[..., 0])
            if 'end' in n:
                c = mix(c, flat(q, '#E9C870'), (sst(.007, .0055, np.abs(d - .035)) + sst(.0024, .0014, np.abs(d - .052))) * .85)
        if root == 'cap' and 'trim' in mats:
            c = np.where((q.mat == 'trim')[:, None], flat(q, '#33241C'), c)
        return c, r, m, b
    # ---- plates of one material
    if len(mats) == 1 and m0 in PLATES and root not in ('facemask', 'pot'):
        c, r, m, b = armour(q, PLATES[m0], sd)
        e, out, v = edge(q)
        L, Wd = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1]) / 2
        X, Y = (v - .5) * Wd * (-1 if n.endswith('_r') else 1), -(q.u - .5) * L
        c0 = c
        if KIND in ('raider', 'chief'):
            if n.startswith('pauldron_1'):                                      # what is left of some machine's number, and the raiders' own mark over it
                c = stamp(q, c, mp.number('27', .070), X + .030, Y + .012, BONE, .75, 5)
                c = stamp(q, c, mp.rect(.30, .016), X, Y + .066, BONE, .80, 6)
                eye = (mp.disc(.036) - mp.disc(.027)) | mp.disc(.011) | mp.rect(.100, .007).at(0, .052, 6) | mp.rect(.100, .007).at(0, -.052, -4)
                c = stamp(q, c, eye, X - .028, Y - .004, '#9E2E20', .92, 7)
            if root == 'breast':
                c = stamp(q, c, mp.stripes(.30, .030, .030, 45), X, Y + .060, BONE, .65, 8)
            if root == 'back':
                eye = (mp.disc(.060) - mp.disc(.047)) | mp.disc(.018) | mp.rect(.170, .011).at(0, .088, 5) | mp.rect(.170, .011).at(0, -.088, -4)
                c = stamp(q, c, eye, X, Y, '#9E2E20', .92, 7)
            if root in ('knee', 'greave'):
                c = stamp(q, c, mp.stripes(.10, .022, .020, 45), X, Y + .01, '#2E2B26', .7, 9)
            rust = sst(.05, .50, fbm(q.P, 22., 4, sd) + .30 * sst(.012, .0, e * min(L, Wd)))
            c = mix(c, flat(q, '#6A3A22') * (.7 + .6 * (fbm(q.P, 90., 3, 2) + .5))[:, None], rust * .55)
            r = np.maximum(r, .55 * rust)
        else:
            if n.startswith('pauldron_1'):
                wing = mp.union(*[mp.rect(.075 - .010 * i, .0065).at(.005 * i, -.012 * i + .016, 24 - 7 * i) for i in range(5)])
                c = stamp(q, c, wing | mp.disc(.011).at(-.042, .026), X, Y, '#D9B45A', .92, 3)
                c = stamp(q, c, mp.rect(.30, .0050), X, Y + .058, '#D9B45A', .88, 4)
            if root == 'vambrace':
                c = stamp(q, c, mp.rect(.30, .0040), X, Y + .055, '#D9B45A', .88, 4)
                c = stamp(q, c, mp.rect(.30, .0040), X, Y - .055, '#D9B45A', .88, 4)
            r = r * .45
        return np.where(out[:, None], c, c0 * .7), r, m, b
    if root == 'facemask' and n == 'facemask':
        c, r, m, b = armour(q, PLATES['lacquer'], sd, False)
        c = mask_face(q, c * 1.02)
        crack = np.abs(fbm(q.P, 26., 4, 11))
        c = mix(c, c * .55, sst(.010, .003, crack) * .5)
        return c, np.full(len(q.u), .22, np.float32), 0., b
    # ---- everything else by the material of each face
    c, r, me_ = np.zeros((len(q.u), 3), np.float32), np.zeros(len(q.u), np.float32), np.zeros(len(q.u), np.float32)
    MET = {'steel': ('#857F74', .50, .85), 'frame': ('#4F5049', .58, .55), 'bronze': ('#9A7A42', .42, .80), 'dark': ('#2B2C29', .70, .30)}
    LEA = {'leather': '#5A3C28', 'strap': '#3E2A1C', 'belt': '#4E3222', 'liner': '#3F3328'}
    for m in mats:
        k = q.mat == m
        s = part_of(q, k)
        if m in MET:
            o = metal(s, *MET[m], sd)
        elif m in LEA:
            o = leather(s, LEA[m], sd, '#8A6A48', 1.)
            L = np.ptp(p.C[..., 0])
            if np.ptp(s.u) > .5 and L > .012 and p.nc == 1:
                e = np.minimum(np.clip(s.u, 0, 1), 1 - np.clip(s.u, 0, 1)) * L
                o = (mix(o[0], flat(s, '#B8935E'), stitch(s, e - .0034, s.y, .0046, .0006) * .75), o[1], o[2], None)
        elif m == 'canvas':
            o = cloth(s, '#8E8460', sd, .0028)
        elif m == 'cord':
            o = cloth(s, '#A8322A', sd, .0012)
        elif m == 'lens':
            o = glass(s)
        elif m == 'shade':
            cc = mix(flat(s, '#15181C'), flat(s, '#56707A'), sst(.15, .75, s.N[:, 2] + .3 * s.N[:, 0]))
            o = (cc, np.full(len(s.u), .12, np.float32), 0., None)
        elif m in ('hose', 'rubber'):
            o = (shade(s, flat(s, '#2B2927') * (1 + .12 * fbm(s.P, 60., 3, 5))[:, None]), .80, 0., None)
        else:
            o = armour(s, PLATES.get(m, '#888888'), sd, False)
        c[k], r[k], me_[k] = o[0], o[1], o[2]
    if n == 'pot':
        k = (q.mat == 'scrap')
        Cc = np.ptp(p.C[..., 1])
        z = q.P[:, 2]
        eye = (mp.disc(.030) - mp.disc(.0225)) | mp.disc(.009) | mp.rect(.085, .006).at(0, .043, 6) | mp.rect(.085, .006).at(0, -.043, -4)
        c = np.where(k[:, None], stamp(q, c, eye, -(q.v - .25) * .72, z - 1.672, '#9E2E20', .92, 7), c)
        st = mp.stripes(.80, .022, .030, 45)
        c = np.where(k[:, None], stamp(q, c, st, (((q.v + .25) % 1) - .5) * .72, z - 1.492, MUST, .8, 8), c)
        rust = sst(.05, .5, fbm(q.P, 22., 4, 3) + .25 * sst(1.53, 1.47, z)) * k
        c = mix(c, flat(q, '#6A3A22'), rust * .5)
    return c, r, me_, None
