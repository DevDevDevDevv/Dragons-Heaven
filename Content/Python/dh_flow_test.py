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
        st += [(t, f.place(gap)), (t + .1, f.eye(x=gap / 2, y=-250, z=25, tx=gap / 2, tz=12, fov=44)),
               (t + .5, (lambda k: lambda: p.LOG.append('%s: %s' % (k, 'begun' if f.fighter().attack(k, f.foes()[0]) else 'NOT BEGUN')))(m)),
               (t + .5 + hit + .03, p.pic('fl_' + m, 900, 900)), (t + .5 + hit + .32, p.pic('fl_%s_b' % m, 900, 900))]
        t += 2.6
    _end(st, t)


contact.long = 110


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


flow.long = 60
