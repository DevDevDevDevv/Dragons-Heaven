# executed by av_tex.py when the kit is one of im_build's: the people of the Imperial airship. The painter's hand (cloth, leather, enamel, metal,
# stamps) is Avocet's and the trooper's; here are their colours, their faces and the marks of their rank
exec(compile(open(os.path.join(W, 'tp_paint.py'), encoding='utf8').read(), 'tp_paint.py', 'exec'))
import im_body
WHO = im_body.KIND
KIND = WHO.split('_')[0]
TAU = 2 * math.pi
trooper = paint
# GREEN is the coat, INDIGO its facings, OCHRE the plates, DEEP what is painted on them, CREAM the piping
COAT = dict(officer=('#C9BE9C', '#2F4A3A', '#B8923E', '#2A3D33', '#B08A3A'), captain=('#3B5244', '#7C2B2A', '#C29A42', '#2A3D33', '#D8CBA6'), colonel=('#2B3458', '#8C2F2B', '#B8923E', '#2A3D33', '#D0A548'),
            medic=('#E2DAC4', '#3F6A54', '#B8923E', '#2A3D33', '#8FA58E'), guard=('#2F3A60', '#8C2F2B', '#D6C79E', '#7C2B2A', '#D0A548'), gunner=('#4B463C', '#8C2F2B', '#74301F', '#34363A', '#C9A24C')).get(KIND)
if COAT:
    GREEN, INDIGO, OCHRE, DEEP, CREAM = COAT
TROUSER = dict(officer='#33473B', captain='#2F3A30', colonel='#C4B896', engineer='#5B6A5C', steward='#34353E', medic='#4C5A50', guard='#C4B896', gunner='#33343A')[KIND]
STRIPE = dict(officer='#B8923E', captain='#A8432F', colonel='#8C2F2B', guard='#8C2F2B', gunner='#8C2F2B').get(KIND)
CLOTH = dict(main=dict(engineer='#5F7060', steward='#E4DCC6').get(KIND, '#C9BB98'), vest='#3A2E3C', cape=dict(captain='#8C2F2B', colonel='#2B3458').get(KIND, '#8C2F2B'), wrap='#A03830', sash='#A03830', tabard='#8C2F2B', hood='#2A2C30',
             acc=dict(medic='#3F6A54', steward='#EDE6D2').get(KIND, '#8E8460'), second='#D8CEB4', trim='#4A3A34')
LINING = dict(captain='#4A1E1C', colonel='#A8803A').get(KIND, '#3A2C26')
GLOVE = dict(officer='#EDE6D2', colonel='#EDE6D2', captain='#3A2A20', guard='#EDE6D2').get(KIND, '#34261E')
BOOT = dict(engineer='#4A3626').get(KIND, '#241C1A')
SKIN = dict(officer='#C98F68', captain='#A86C48', colonel='#C4886A', engineer='#8A5638', steward='#D09A74', medic='#B57A56', officer_b='#9A6242', officer_c='#D8A680', engineer_b='#CC9670', engineer_c='#A9714E', steward_b='#7A4C34').get(WHO, '#B98A66')
HAIR = dict(officer='#33241E', captain='#1F1A1E', colonel='#A9A49A', engineer='#1E1A1C', steward='#6A4428', medic='#6E6660', officer_b='#17151A', officer_c='#7A4A26', engineer_b='#5A3A24', engineer_c='#2A1C18', steward_b='#1A1618').get(WHO, '#2A2420')
IRIS = dict(officer='#5E7A4A', captain='#7A5A34', colonel='#5E7486', engineer='#5A4030', steward='#6A7E8A', medic='#5E6E50', officer_b='#4A3426', officer_c='#4E7486', engineer_b='#5E7A4A', engineer_c='#6A4A2A', steward_b='#3E2C22').get(WHO, '#5A4A3A')
CAPTOP = dict(officer='#E6DDC4', captain='#3B5244', colonel='#E6DDC4').get(KIND, '#E6DDC4')
FACES_ = dict(white='#F4EFE2', ink='#231C1E', mouth='#6E2F2C', brow='#%02X%02X%02X' % tuple(int(int(HAIR[i:i + 2], 16) * .55) for i in (1, 3, 5)))


def flesh(q):
    """the skin: flat like a painted cel, a little redder on cheeks, nose and ears, darker under chin and brow"""
    c = flat(q, SKIN)
    x, y, z = np.abs(q.P[:, 0]), q.P[:, 1], q.P[:, 2]
    warm = np.exp(-((x - .042) / .020) ** 2 - ((z - 1.556) / .020) ** 2) * (y < -.05) + .8 * np.exp(-(x / .010) ** 2 - ((z - 1.566) / .012) ** 2) * (y < -.09) + .7 * (x > .088)
    c = mix(c, c * lin('#F0A890') / lin('#E8C8B0'), np.clip(warm, 0, 1) * .55)
    under = sst(-.25, -.80, q.N[:, 2]) * sst(1.560, 1.520, z)
    return mix(c, c * lin('#C08070') / lin('#E0B8A0'), np.clip(under + sst(1.470, 1.440, z) * .6, 0, 1) * .7), np.full(len(q.u), .72, np.float32), 0., None


def tone(hx, k):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(int(hx[i:i + 2], 16) * k))) for i in (1, 3, 5))


def paint(q):
    p = q.part
    n, m0 = p.name, p.mat
    sd = sum(map(ord, n)) % 97
    root = n.split('_')[0]
    mats = set(np.unique(q.mat))
    N_ = len(q.u)
    if p.group == 'Head':
        if m0 == 'skin':
            return flesh(q)
        if m0 == 'iris':
            c = mix(flat(q, tone(IRIS, .45)), flat(q, tone(IRIS, 1.35)), sst(.012, -.012, q.P[:, 2] - q.P[:, 2].mean()))
            r = np.hypot(q.P[:, 0] - q.P[:, 0].mean(), q.P[:, 2] - q.P[:, 2].mean())
            return mix(c, flat(q, '#1A1416'), sst(.0066, .0056, r)), np.full(N_, .5, np.float32), 0., None
        if m0 == 'lip':
            return flat(q, tone(SKIN, .78)), np.full(N_, .7, np.float32), 0., None
        if m0 == 'line':
            return flat(q, tone(SKIN, .62)), np.full(N_, .8, np.float32), 0., None
        return flat(q, FACES_.get(m0, SKIN)), np.full(N_, .7, np.float32), 0., None
    if m0 == 'hair':
        t = np.sin(q.v * 160 + 2.2 * np.sin(q.u * 7 + sd)) * np.sin(q.v * 67 + sd)
        c = flat(q, HAIR) * (1 + .22 * t)[:, None]
        return mix(c, flat(q, tone(HAIR, 1.7)), sst(.45, .60, q.N[:, 2]) * sst(.95, .75, q.N[:, 2]) * .35), np.full(N_, .55, np.float32), 0., None
    # ---- what only these people wear
    if m0 == 'cap':
        c, r, m, b = cloth(q, CAPTOP, sd, .0016, .5)
        return c, r, m, b
    if m0 == 'capband':
        c, r, m, b = cloth(q, dict(captain='#7C2B2A', colonel='#8C2F2B').get(KIND, '#2F4A3A'), sd, .0014, .4)
        return c, r, m, b
    if m0 == 'board':
        c, r, m, b = cloth(q, dict(colonel='#B08A3A', captain='#7C2B2A').get(KIND, '#2F4A3A'), sd, .0014, .4)
        e = np.abs(((q.v * 2) % 1) - .5) * 2
        k = sst(.78, .84, e) + sst(.05, .03, np.abs(q.u - .82)) + (sst(.05, .03, np.abs(q.u - .66)) if KIND != 'officer' else 0)
        return mix(c, flat(q, '#D0A548'), np.clip(k, 0, 1) * .9), r, m, b
    if m0 == 'cape':
        c, out, e = hem(q, cloth(q, CLOTH['cape'], sd, .0034, .8)[0], '#D0A548', .010)
        d = (1 - q.u) * np.ptp(p.C[..., 0])
        if KIND == 'colonel':
            c = mix(c, flat(q, '#D0A548'), (sst(.0030, .0018, np.abs(d - .030)) + sst(.0060, .0044, np.abs(d - .046))) * out * .85)
        else:
            c = mix(c, flat(q, '#D8CBA6'), sst(.0060, .0044, np.abs(d - .034)) * out * .85)
        return np.where(out[:, None], c, cloth(q, LINING, sd, .0034, .8)[0]), np.full(N_, .92, np.float32), 0., None
    if m0 == 'tabard':
        c, r, m, b = cloth(q, CLOTH['tabard'], sd, .0030, .9)
        c, out, e = hem(q, c, '#D0A548', .010)
        L, Wd = np.ptp(p.C[..., 0]), np.ptp(p.C[..., 1]) / 2
        v = np.where(q.v < .5, q.v * 2, (1 - q.v) * 2)
        X, Y = (v - .5) * Wd, -(q.u - .5) * L
        c2 = stamp(q, c, sun(.058), X, Y + .030, '#D0A548', .92, 1)
        d = (1 - q.u) * L
        c2 = mix(c2, flat(q, '#D0A548'), sst(.0060, .0044, np.abs(d - .034)) * .85)
        return np.where(out[:, None], c2, c * .6), r, m, b
    if m0 == 'plume':
        t = .5 + .5 * np.sin(q.u * 260 + 3 * np.sin(q.v * 20))
        return flat(q, '#A02E28') * (.72 + .45 * t)[:, None], np.full(N_, .9, np.float32), 0., None
    if m0 == 'cord':
        t = .5 + .5 * np.sin((q.v * 90 + q.u * 2) * TAU)
        return flat(q, '#C9A24C') * (.7 + .4 * t)[:, None], np.full(N_, .6, np.float32), .2, None
    if m0 == 'lacquer' and mats == {'lacquer'}:
        c = flat(q, '#1C1A1E')
        return mix(c, flat(q, '#5A5A68'), sst(.55, .75, q.N[:, 2]) * sst(.95, .80, q.N[:, 2]) * .35), np.full(N_, .25, np.float32), 0., None
    if p.atlas == 'B' and m0 == 'glove' or (p.atlas == 'B' and root == 'gauntlet'):
        c, r, m, b = leather(q, GLOVE, sd, tone(GLOVE, .8 if GLOVE == '#EDE6D2' else 1.7), .6)
        return c, r, m, b
    if m0 == 'skin':
        c = flat(q, SKIN)
        return mix(c, c * lin('#C08070') / lin('#E0B8A0'), sst(-.1, -.9, q.N[:, 2]) * .5), np.full(N_, .72, np.float32), 0., None
    if m0 == 'trouser':
        c, r, m, b = cloth(q, TROUSER, sd, .0026, 1.0)
        if root == 'leg':
            vo = np.where(q.v > .5, q.v - 1, q.v) * .50
            c = mix(c, c * .66, np.exp(-(vo / .0011) ** 2) * .85)
            if STRIPE:
                c = mix(c, flat(q, STRIPE), sst(.0170, .0158, np.abs(vo)) * .88)
            if KIND == 'engineer':                                                                # patches on the knees
                x, k = q.v - .25, sst(.10, .09, np.abs(q.v - .25)) * sst(.40, .41, q.u) * sst(.61, .60, q.u)
                c = mix(c, c * .72, k * .8)
        return c, r, m, b
    if m0 in ('main', 'vest', 'wrap', 'acc', 'second', 'trim') and len(mats) == 1:
        c, r, m, b = cloth(q, CLOTH[m0], sd, .0030, dict(engineer=1.6).get(KIND, .6))
        if root == 'tunic':
            x = (q.v - .25) * .95                                                                 # the front, its stitches and its buttons
            c = mix(c, c * .62, np.exp(-((np.abs(x) - .0145) / .0010) ** 2) * .8)
            if KIND == 'engineer':
                c = mix(c, flat(q, '#C8BE9E'), (stitch(q, np.abs(x) - .0110, q.x) + stitch(q, np.abs(x) - .0180, q.x)) * .6)
                k = sst(.035, .034, np.abs(q.v - .135)) * sst(.56, .565, q.u) * sst(.70, .695, q.u)          # breast pockets, the engine room's number over one
                k2 = sst(.035, .034, np.abs(q.v - .365)) * sst(.56, .565, q.u) * sst(.70, .695, q.u)
                c = mix(c, c * .78, np.clip(k + k2, 0, 1) * .7)
                c = stamp(q, c, mp.number('07', .030), -(q.v - .365) * .95, (q.u - .735) * .46, '#E6DDC4', .9, 5)
                oil = sst(.30, .62, fbm(q.P, 11., 4, 13))
                c = mix(c, c * .45, oil * .6)
            else:
                g = np.abs(((q.u * 11) % 1) - .5) / 11 * .46
                c = mix(c, flat(q, '#8E8470'), sst(.0048, .0040, np.hypot(x, g)) * sst(.1, .15, q.u) * .9)
        if root in ('vest', 'apron') and KIND == 'steward':
            c, out, e = hem(q, c, tone(CLOTH[m0], .7 if m0 == 'acc' else 1.6), .008)
            c = np.where(out[:, None], c, c * .7)
        if root == 'sleeve':
            d = (1 - q.u) * .48
            c = mix(c, c * .68, np.exp(-((d - .060) / .0016) ** 2) * .8)
            if KIND == 'engineer':
                c = mix(c, c * .45, sst(.25, .60, fbm(q.P, 13., 4, 17)) * sst(.4, .9, q.u) * .6)
        return c, r, m, b
    if p.atlas == 'B' and m0 == 'leather' and root in ('boot', 'foot', 'shaft', 'toe', 'heel'):
        c, r, m, b = leather(q, BOOT, sd, tone(BOOT, 2.0), .5 if KIND in ('officer', 'colonel', 'captain', 'guard') else 1.)
        return c, r, m, b
    own = dict(gold=('#C9A24C', .35, .8), metal=('#8C877C', .45, .8), chrome=('#B0ADA4', .3, .9))
    odd = dict(glass='#8FB6B8', ribbon='#8C2F2B', ribbon2='#2F4A3A', visor='#20242A', lacquer='#1C1A1E', gold='#C9A24C', cord='#C9A24C', dark='#2B2C29', paper='#EFE4C4', wood='#8A6440', frame='#4F5049', acc=CLOTH['acc'], second=CLOTH['second'], main=CLOTH['main'])
    new = mats & (set(own) | set(odd))
    if new or root in ('goggles', 'wire'):
        c, r, me_ = np.zeros((N_, 3), np.float32), np.zeros(N_, np.float32), np.zeros(N_, np.float32)
        for m in mats:
            k = q.mat == m
            s = part_of(q, k)
            if m in own:
                o = metal(s, *own[m], sd)
            elif m in ('steel', 'bronze'):
                o = metal(s, *dict(steel=('#8C877C', .45, .85), bronze=('#9A7A42', .42, .80))[m], sd)
            elif m in ('leather', 'strap', 'belt', 'liner'):
                o = leather(s, dict(leather='#4E3424', strap='#3A2618', belt='#4A2F20', liner='#3F3328')[m], sd, '#8A6A48', .9)
            elif m == 'plate2':
                o = armour(s, DEEP if KIND != 'guard' else '#7C2B2A', sd, False)
            elif m in ('acc', 'second', 'main'):
                o = cloth(s, odd[m], sd, .0030, .8)
            else:
                o = (flat(s, odd.get(m, '#8E8460')), np.full(k.sum(), .3 if m in ('glass', 'lacquer') else .6, np.float32), 0., None)
            c[k], r[k], me_[k] = o[0], o[1], o[2]
        return c, r, me_, None
    return trooper(q)
