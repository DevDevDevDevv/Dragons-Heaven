"""Whether a fight looks like bodies with weight: the 23 moves of av_fist.py on somebody who stands there, a picture at the moment each lands;
and, measured in every frame, how far feet slide while they stand and how suddenly the hands change their way when one move gives way to the next.

    import dh_flow_test as t
    t.contact()      # 23 pictures: Saved/Pics/fl_<move>.png, and how near the striking point comes to him
    t.flow()         # the same row of blows twice: with planted feet and momentum, and without (dh.FootLock, dh.Inertia)
"""
import json
import unreal
import dh_play as p
import dh_fight_test as f

META = json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Characters/Exports/A_Avocet_Fight.json', encoding='utf-8'))
META = META.get('clips', META)
FIST = 'Jab_R Straight_L Round_R Elbow_L Elbow_R Knee Palm Shoulder Heavy_Round Heavy_Body Shove'.split()
GUN = 'Pistol_Butt Pistol_Muzzle Pistol_Shove Pistol_Kick'.split()
STEPS = 'Lean_B Lean_L Lean_R Side_L Side_R Parry_R'.split()
F = []


def _set(**kw):
    def g():
        for k, v in kw.items():
            unreal.SystemLibrary.execute_console_command(p.world(), 'dh.%s %s' % (k, v))
    return g


def _begin():
    b = p.bench()
    b.remove_all()
    b.set_ai(False)
    b.spawn(0, 1)
    b.set_enemy_health(100000.)
    b.set_invulnerable(True)
    f.put(p.me(), 0, 0, 0)


def _end(st, t):
    f._go(st + [(t, lambda: p.bench().set_invulnerable(False)), (t + .1, lambda: p.bench().remove_all()), (t + .3, _set(Inertia=1, FootLock=1)), (t + .5, p.view_off), (t + 1, lambda: None)], game=True)


def contact(moves=FIST + GUN):
    st, t = [(1, p.on_foot), (3, _begin), (3.5, _set(DaySpeed=0, Hour=11))], 5.
    for m in moves:
        e = META[m]
        near, far = e.get('near') or .5, e.get('far') or 1.2
        gap = (near + far) * 50 + 0.
        hit = (e.get('marks') or {}).get('hit0', .2)
        st += [(t, f.place(gap)), (t + .1, f.eye(x=gap / 2, y=-330, z=30, tx=gap / 2, tz=14, fov=46)),
               (t + .5, (lambda k: lambda: p.LOG.append('%s: %s' % (k, 'begun' if f.fighter().attack(k, f.foes()[0]) else 'NOT BEGUN')))(m)),
               (t + .5 + hit + .03, p.pic('fl_' + m, 900, 900)), (t + .5 + hit + .32, p.pic('fl_%s_b' % m, 900, 900))]
        t += 2.6
    _end(st, t)


contact.long = 330


def _look(tag):
    def g():
        c = p.me()
        m = c.get_editor_property('mesh')
        z = c.get_actor_location().z - 92
        F.append((tag[0], unreal.GameplayStatics.get_time_seconds(p.world()), z, {n: m.get_socket_location(n) for n in ('ball_l', 'ball_r', 'hand_l', 'hand_r', 'head')}))
    return g


def _sum():
    for tag in ('without', 'with'):
        S = [x for x in F if x[0] == tag]
        slid, stood, jolts = 0., 0., []
        for a, b, c in zip(S, S[1:], S[2:]):
            d1, d2 = b[1] - a[1], c[1] - b[1]
            if not (.002 < d1 < .06 and .002 < d2 < .06):
                continue
            for n in ('ball_l', 'ball_r'):
                if b[3][n].z - b[2] < 6.5 and c[3][n].z - c[2] < 6.5:
                    slid += ((c[3][n].x - b[3][n].x) ** 2 + (c[3][n].y - b[3][n].y) ** 2) ** .5
                    stood += d2
            for n in ('hand_l', 'hand_r', 'head'):
                v = (c[3][n] - b[3][n]) * (1 / d2) - (b[3][n] - a[3][n]) * (1 / d1)
                jolts.append(v.length())
        jolts.sort()
        if S and jolts:
            p.LOG.append('%-8s %4d frames | feet slide %.1f cm for each second they stand (%.1f s) | change of speed from one frame to the next: 1 in 20 above %.0f, 1 in 100 above %.0f, most %.0f cm/s' % (
                tag, len(S), slid / max(stood, .01), stood, jolts[int(len(jolts) * .95)], jolts[int(len(jolts) * .99)], jolts[-1]))


def flow():
    del F[:]
    tag = ['none']
    row = 'Jab_R Straight_L Round_R Lean_B Elbow_L Elbow_R Knee Heavy_Round Jab_R Palm Heavy_Body Light_1 Light_2 Light_3 Light_4 Heavy_Up'.split()
    st, t = [(1, p.on_foot), (3, _begin), (3.5, _set(DaySpeed=0, Hour=11))], 5.

    def name(x):
        return lambda: tag.__setitem__(0, x)

    def each(first=True):
        if first:
            p.R['follow'] = each
        if tag[0] != 'none':
            _look(tag)()
    st.append((4.5, lambda: each(True)))
    for on, what in ((0, 'without'), (1, 'with')):
        st += [(t, _set(Inertia=on, FootLock=on)), (t + .1, f.place(110)), (t + .4, name(what))]
        for i, m in enumerate(row):
            st.append((t + .5 + i * .52, (lambda k: lambda: f.fighter().attack(k, f.foes()[0]))(m)))
        t += .5 + len(row) * .52 + 1.2
        st.append((t - .1, name('none')))
    st.append((t, _sum))
    _end(st, t + .2)


flow.long = 180


def land(moves='Jab_R Straight_L Round_R Palm Heavy_Round Heavy_Body Light_1 Light_2 Light_3 Light_4 Heavy_Up'.split()):
    """how far the knuckles are from his body when they are nearest, each blow from three distances, without and with dh.Land"""
    st, t = [(1, p.on_foot), (3, _begin), (3.5, _set(DaySpeed=0, Hour=11))], 5.
    N, all_ = {'on': None}, {0: [], 1: []}
    BODY = (('head', 7., 12.5), ('spine_03', 4., 16.), ('spine_02', 2., 15.), ('spine_01', 0., 15.))

    def each(first=True):
        if first:
            p.R['follow'] = each
        fs = f.foes()
        if not N['on'] or not fs:
            return
        A, B = p.me().get_editor_property('mesh'), fs[0].get_editor_property('mesh')
        h = A.get_socket_location(N['hand'])
        e = A.get_socket_location(N['hand'].replace('hand', 'lowerarm'))
        k = h + (h - e) * (9. / max((h - e).length(), 1.))
        N['d'].append(min((k - (B.get_socket_location(b) + B.get_socket_transform(b).transform_direction(unreal.Vector(1, 0, 0)) * up)).length() - r for b, up, r in BODY))
    st.append((4.5, lambda: each(True)))
    for on in (0, 1):
        for m in moves:
            e = META[m]
            hit = e.get('marks') or {}
            for q in (0., .5, 1.):
                gap = ((e.get('near') or .62) * (1 - q) + (e.get('far') or 1.05) * q) * 100

                def go(m=m, e=e):
                    N.update(on=f.fighter().attack(m, f.foes()[0]), d=[], hand=str(e.get('limb') or 'hand_r'))

                def tell(m=m, on=on, q=q):
                    if N['on'] and N['d'] and 'hand' in N['hand']:
                        all_[on].append((m, q, min(N['d'])))
                    N['on'] = None
                st += [(t, _set(Land=on)), (t, f.place(gap)), (t + .35, go), (t + .35 + hit.get('hit1', .3) + .12, tell)]
                t += 1.5

    def say():
        for on in (0, 1):
            d = sorted(x[2] for x in all_[on])
            if d:
                p.LOG.append('%s: %d blows | knuckles to his surface: in the middle %.1f cm, 1 in 4 above %.1f, farthest %.1f, deepest %.1f' % ('with   ' if on else 'without', len(d), d[len(d) // 2], d[len(d) * 3 // 4], d[-1], d[0]))
                p.LOG.append('    ' + ', '.join('%s %.1f' % (a + ('n', 'm', 'f')[int(b * 2)], c) for a, b, c in all_[on]))
    st += [(t, say), (t + .1, _set(Land=1))]
    _end(st, t + .2)


land.long = 420


def down(after=(1.3, 1.7, 2.2), fall='Heavy_Fwd', top=False, tag='dn'):
    """somebody knocked down with health left: the light and the heavy key over him, a picture at the contact, how near the fist comes, and that a second press in the same fall does not do it again"""
    IN = unreal.DHFightInput
    st, t = [(1, p.on_foot), (3, _begin), (3.3, lambda: p.bench().set_invulnerable(False)), (3.5, _set(DaySpeed=0, Hour=11))], 5.      # nobody follows down one who cannot be hurt
    N = {'d': [], 'row': [], 'was': ('', 9.)}
    foe = lambda: f.foes()[0]
    lies = lambda: foe().get_editor_property('mesh').get_socket_location('spine_03')

    def each(first=True):
        if first:
            p.R['follow'] = each
        if not f.foes():
            return
        b = str(f.fighter().get_blow())
        T = unreal.GameplayStatics.get_time_seconds(p.world())
        if b != N['was'][0]:
            if b != 'None':
                N['row'].append('%s %.2f' % (b, T))
            N['was'] = (b, T)
        A, B = p.me().get_editor_property('mesh'), foe().get_editor_property('mesh')
        for h in ('hand_l', 'hand_r'):
            k = A.get_socket_location(h)
            N['d'].append(min((k - B.get_socket_location(b)).length() for b in ('head', 'spine_03', 'spine_02', 'spine_01')) - 23.)
    st.append((4.5, lambda: each(True)))

    def near():
        """beside him, facing his chest"""
        c, m = lies(), p.me().get_actor_location()
        w = (m - c) * unreal.Vector(1, 1, 0)
        w = w * (1. / max(w.length(), 1.))
        a = c + w * 62.
        p.me().set_actor_location(unreal.Vector(a.x, a.y, m.z), False, True)
        p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=unreal.MathLibrary.find_look_at_rotation(a, unreal.Vector(c.x, c.y, a.z)).yaw), True)
        f.fighter().set_intent(unreal.Vector(-w.x, -w.y, 0))

    def look(top=top):
        c, m = lies(), p.me().get_actor_location()
        w = (c - m) * unreal.Vector(1, 1, 0)
        w = w * (1. / max(w.length(), 1.))
        q = (c + m) * .5
        cam = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        at = unreal.Vector(q.x - w.y * 300 - w.x * 60, q.y + w.x * 300 - w.y * 60, m.z + 70)
        if top:                                                  # from above and behind her: whether her legs are beside his or in them
            at = unreal.Vector(q.x - w.y * 90 - w.x * 40, q.y + w.x * 90 - w.y * 40, m.z + 230)
        cam.set_actor_location(at, False, True)
        cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(at, unreal.Vector(q.x, q.y, m.z - 40)), True)
    for key, want in ((IN.LIGHT, 'Ground_Fist'), (IN.HEAVY, 'Ground_Hammer')):
        hit = (META[want].get('marks') or {}).get('hit0', .35)
        for i, late in enumerate(after):
            n = tag + '_%s_%d' % (want[7:].lower(), i)

            def press(key=key):
                N['d'] = []
                f.fighter().press(key)

            def begun(n=n, want=want, late=late):
                b = str(f.fighter().get_blow())
                p.LOG.append('%s, %.1f s after the throw: %s %s, %.0f cm from his chest' % (n, late, 'ok' if b == want else 'WRONG', b, ((lies() - p.me().get_actor_location()) * unreal.Vector(1, 1, 0)).length()))

            def told(n=n):
                p.LOG.append('%s nearest a hand came to his surface: %.1f cm' % (n, min(N['d'] or [999])))

            def once(n=n, want=want):
                c = sum(want in x for x in N['row'])
                p.LOG.append('%s pressed again in the same fall: %s, %d times the follow-up | %s' % (n, 'ok' if c < 2 else 'WRONG', c, ', '.join(N['row'])))
                N['row'] = []
            st += [(t, f.place(110)), (t + .1, f.eye()), (t + .4, (lambda k=fall: f.fighter().attack(k, foe())))]
            a = t + .4 + late
            st += [(a - .15, near), (a - .05, look), (a, press), (a + .12, begun), (a + hit - .12, p.pic(n + '_a', 900, 900)), (a + hit + .05, p.pic(n + '_b', 900, 900)), (a + hit + .3, p.pic(n + '_c', 900, 900)),
                   (a + hit + .32, told), (a + hit + .75, press), (a + hit + 1.6, once)]
            t = a + 5.
    _end(st, t)


down.long = 160


def down_top():
    down(after=(1.5,), top=True, tag='dt')


down_top.long = 90
