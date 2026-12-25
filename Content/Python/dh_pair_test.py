"""The throws and holds of pairs.json, one after another on the level avenue: whether each begins, its marks, how it ends, four pictures of each, and
how far his neck, wrists and chest are from her nearest hand while she holds him.

    import dh_pair_test as t
    t.pairs()               # all; or t.pairs(['Toss'])
Pictures: Saved/Pics/pa_<pair>_<n>.png"""
import json
import unreal
import dh_play as p
import dh_fight_test as f

ALL = {d['Name']: d for d in json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + 'DragonsHeaven/Data/pairs.json', encoding='utf-8'))}
HOLD = {}


def sub():
    return p.sub(unreal.DHPairSubsystem)


def _state(a):
    return str(a.get_component_by_class(unreal.DHCombatComponent).get_state()).split('.')[-1].split(':')[0]


def pairs(names=None):
    names = names or list(ALL)

    def begin():
        b = p.bench()
        b.set_ai(False)
        b.set_enemy_health(100000.)
        b.set_invulnerable(True)

    def look():
        fs = f.foes()
        if not fs or not HOLD.get('on'):
            return
        A, B = p.me().get_editor_property('mesh'), fs[0].get_editor_property('mesh')
        hands = [A.get_socket_location(n) for n in ('hand_l', 'hand_r')]
        parts = [B.get_socket_location(n) for n in ('neck_01', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'spine_03')]
        HOLD['d'].append(min((h - q).length() for h in hands for q in parts))

    def each(first=True):
        if first:
            p.R['follow'] = each
        look()
    st, t = [(1, p.on_foot), (3, begin), (3.4, lambda: p.cmd('dh.DaySpeed 0')), (3.5, lambda: p.cmd('dh.Hour 11')), (3.6, lambda: each(True))], 5.

    def one(n):
        def lay():
            b = p.bench()
            b.remove_all()
            b.spawn(0, 1)
            f.put(p.me(), 0, 0, 0)

        def go():
            HOLD.update(on=False, d=[])
            why = str(sub().play(p.me(), f.foes()[0], n, 0., True))
            HOLD['on'] = not why
            p.LOG.append('%-7s %s' % (n, 'begun' if not why else 'NOT BEGUN: ' + why))

        def tell():
            fs = f.foes()
            d = sorted(HOLD['d'])
            p.LOG.append('        %s | he: %s, she: %s | hand to him: mostly %.0f cm, at the nearest %.0f' % (sub().says(), _state(fs[0]) if fs else 'gone', _state(p.me()), d[len(d) // 2] if d else -1, d[0] if d else -1))
        return lay, go, tell
    for n in names:
        lay, go, tell = one(n)
        L = ALL[n]['Length']
        k = sorted(set(ALL[n]['Marks'].values()))
        when = (k + [L * .5, L * .75, L])[:4] if len(k) < 4 else k[:4]
        st += [(t, lay), (t + .4, f.place(ALL[n]['Track'][0][0])), (t + 1.0, f.eye(x=60, y=-430, z=40, tx=60, tz=-15, fov=52)), (t + 1.6, go)]
        st += [(t + 1.6 + .15 + w, p.pic('pa_%s_%d' % (n, i), 900, 760)) for i, w in enumerate(sorted(when))]
        st += [(t + 1.6 + L + .1, lambda: HOLD.update(on=False)), (t + 1.6 + L + .6, tell), (t + 1.6 + L + .7, p.pic('pa_%s_9' % n, 900, 760))]
        t += L + 4.6
    f._go(st + [(t, lambda: p.bench().set_invulnerable(False)), (t + .1, lambda: p.bench().remove_all()), (t + .5, p.view_off), (t + 1, lambda: None)], game=True)


pairs.long = 270
