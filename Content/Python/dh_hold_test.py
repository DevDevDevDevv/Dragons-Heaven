"""What fists and hands do to somebody (DHGrapple, the stagger and balance of DHVitals, the choice of blows in DHFight), on the level avenue.

    import dh_hold_test as t
    t.sway()      # light blows: he flinches, then loses his balance, stands open, and has it back; a heavy one takes longer; blows vary
    t.holds()     # the key for taking hold, again and again: which one it takes, never the same twice running; a gunman loses his gun; a man thrown into others
Pictures: Saved/Pics/ho_<what>.png"""
import collections
import math
import unreal
import dh_play as p
import dh_fight_test as f
from dh_watch_test import say, go
from dh_interact_test import check

IN = unreal.DHFightInput
H = {'men': []}
part = lambda a, c: a.get_component_by_class(c)
state = lambda a: str(part(a, unreal.DHCombatComponent).get_state()).split('.')[-1].split(':')[0]


def rep():
    return str(unreal.DHGrappleSubsystem.report(p.world()))


def last():
    return rep().split('last ')[1].split(',')[0]


def count(word):
    return int(rep().split(word + ' ')[1].split(',')[0])


def gone():
    for m in H['men']:
        try:
            m.destroy_actor()
        except Exception:
            pass
    H['men'] = []


def men(*those):
    """(unit, cm ahead, cm to her right), all still, facing her"""
    def g():
        gone()
        f.put(p.me(), 0, 0, 0)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=0))
        at = p.me().get_actor_location()
        for i, (unit, x, y) in enumerate(those):
            m = p.sub(unreal.DHForceSubsystem).spawn(unit, unreal.Vector(at.x + x, at.y + y, at.z), 180, i)
            if not m:
                check(False, unit + ' could not be put there')
                continue
            m.vitals.set_editor_property('team', 7)
            m.vitals.set_max_health(4000, True)
            m.set_editor_property('ai_enabled', False)
            f.put(m, x, y, 180)
            H['men'].append(m)
        f.fighter().set_target(H['men'][0] if H['men'] else None)
    return g


def press(k):
    return lambda: f.fighter().press(k)


# ---------------------------------------------------------------------------------------------------------------- balance
def sway():
    def begin(who):
        def g():
            H.update(who=who, blows=0, names=[], broke=None, back=None, seen=collections.Counter(), low=1.0)
            part(p.me(), unreal.DHVitalsComponent).set_max_health(4000, True)
        return g

    def look():
        if not H['men']:
            return
        v = H['men'][0].vitals
        b = v.get_balance()
        H['low'] = min(H['low'], b)
        H['seen'][state(H['men'][0])] += 1
        if v.is_broken() and H['broke'] is None:
            H['broke'] = H['blows']
            p.pic('ho_open_' + H['who'], 900, 900)()

    def hit():
        if H['broke'] is None:
            H['blows'] += 1
            f.fighter().press(IN.LIGHT)

    def tell():
        say('%s: balance gone after %s blows, lowest %.2f, he was %s' % (H['who'], H['broke'], H['low'], dict(H['seen'])))
        if H['who'] == 'Bruiser':
            check(H['seen']['HIT'] >= 20, 'an ordinary man gives way to her blows: %d of 95 looks' % H['seen']['HIT'])       # he has no balance to lose
        else:
            check(H['broke'] is None or H['broke'] >= 5, 'a heavy one stands longer: %s' % H['broke'])

    def rested():
        check(not H['men'][0].vitals.is_broken() and H['men'][0].vitals.get_balance() > .9, '%s has caught himself again, %.2f' % (H['who'], H['men'][0].vitals.get_balance()))
    s, t = [(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11'))], 4.0
    for who in ('Bruiser', 'RaiderChief'):
        s += [(t, men((who, 112, 0))), (t + .3, begin(who)), (t + .4, f.eye(x=60, y=-300, z=30, tx=60, tz=5, fov=46))]
        s += [(t + 1 + .42 * k, hit) for k in range(11)] + [(t + 1 + .06 * k, look) for k in range(95)]
        s += [(t + 7.0, tell), (t + 13.5, rested)]
        t += 14.2
    go(sorted(s + [(t, gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


sway.long = 75


# ---------------------------------------------------------------------------------------------------------------- holds
def holds():
    got, was = [], {}

    def ask(note):
        def g():
            was.update(begun=count('begun'), refused=count('refused'), h=H['men'][0].vitals.get_fraction() if H['men'] else 0)
            f.fighter().press(IN.GRAB)
        return g

    def tell(note):
        def g():
            new = count('begun') > was['begun']
            got.append(last() if new else 'refused' if count('refused') > was['refused'] else 'none')
            m = H['men'][0]
            say('%s: %s, he lost %.0f, he is %s, she is %s' % (note, got[-1], (was['h'] - m.vitals.get_fraction()) * 4000, state(m), state(p.me())))
        return g
    s, t = [(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11'))], 4.0
    for k in range(6):
        s += [(t, men(('Loafer', 100, 0))), (t + .2, f.eye(x=30, y=-330, z=40, tx=30, tz=-5, fov=50)), (t + .8, ask('alone')), (t + 1.7, p.pic('ho_%d' % k, 900, 760)), (t + 3.2, tell('alone %d' % k))]
        t += 3.6

    def varied():
        only = [g for g in got if g not in ('refused', 'none')]
        check(len(only) >= 4, 'an ordinary man can be held: ' + ', '.join(got))
        check(all(a != b for a, b in zip(only, only[1:])), 'never the same twice running')
        check(len(set(only)) >= 3, '%d different ones' % len(set(only)))
        got.clear()
    s += [(t, varied)]
    t += .2

    # a gunman
    def robbed():
        m = H['men'][0]
        arms = part(m, unreal.DHArmsComponent)
        check(got[-1] in ('Disarm', 'refused'), 'a gunman: ' + got[-1])
        if got[-1] == 'Disarm':
            check(arms.get_weapon() is None, 'his hands are empty')
            m.set_editor_property('ai_enabled', True)
            H['told'] = True
        got.clear()

    def fights():
        m = H['men'][0]
        check(m.vitals.is_alive() and 'shooting' not in str(m.brain.report()), 'without his gun he goes on by other means: %s' % str(m.brain.report())[:60])
    s += [(t, men(('Trooper', 100, 0))), (t + 1.4, ask('gunman')), (t + 1.95, p.pic('ho_gun_0', 900, 760)), (t + 2.3, p.pic('ho_gun_1', 900, 760)), (t + 4.2, tell('gunman')), (t + 4.3, p.pic('ho_gun_2', 900, 760)), (t + 4.4, robbed), (t + 8.4, fights)]
    t += 8.8

    # one of three: thrown among the others
    def thrown():
        check(unreal.DHGrappleSubsystem.do(p.me(), H['men'][0], 'Fling'), 'swung round and let go')

    def struck():
        check(count('struck by a thrown man') >= 1, 'he struck another: ' + rep())
        say('the others: ' + ', '.join(state(m) for m in H['men'][1:]))
    s += [(t, men(('Loafer', 100, 0), ('Loafer', -190, -40), ('Loafer', -190, 60))), (t + .2, f.eye(x=-60, y=-420, z=60, tx=-60, tz=-5, fov=56)), (t + 1.2, thrown)]
    s += [(t + 1.7 + .25 * k, p.pic('ho_fling_%d' % k, 900, 760)) for k in range(4)] + [(t + 3.4, struck)]
    t += 4.0

    # a heavy one does not let himself be taken so easily
    def heavy():
        m = H['men'][0]
        r = unreal.DHGrappleSubsystem.resists(m)
        check(r > .8, 'a heavy one resists, %.2f' % r)
    s += [(t, men(('RaiderChief', 100, 0))), (t + .6, heavy)]
    t += 1.0
    go(sorted(s + [(t, gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


holds.long = 85


# ---------------------------------------------------------------------------------------------------------------- the struggle for a gun
def tussle():
    """both hands on his gun: left alone he wins it, a press at the pull turns it"""
    told = lambda: tuple(int(q) for q in rep().split('struggles won ')[1].split(' lost '))
    was = {}

    def begin():
        was.update(t=told(), h=part(p.me(), unreal.DHVitalsComponent).get_fraction(), him=H['men'][0].vitals.get_fraction())
        w = part(H['men'][0], unreal.DHArmsComponent).get_weapon()
        check(w and w.get_editor_property('gun'), 'his gun is in his hand: %s' % (w and w.get_name()))
        check(unreal.DHGrappleSubsystem.do(p.me(), H['men'][0], 'TussleLost'), 'both have hold of it')

    def end(won):
        def g():
            a, b = was['t'], told()
            check(b == ((a[0] + 1, a[1]) if won else (a[0], a[1] + 1)), '%s: won and lost %s, before %s; she %.2f from %.2f, he %.3f from %.3f; he is %s, she is %s' % (
                'pressed' if won else 'left alone', b, a, part(p.me(), unreal.DHVitalsComponent).get_fraction(), was['h'], H['men'][0].vitals.get_fraction(), was['him'], state(H['men'][0]), state(p.me())))
        return g
    s, t = [(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11'))], 4.0
    for won in (False, True):
        s += [(t, men(('Trooper', 100, 0))), (t + .1, lambda: part(H['men'][0], unreal.DHArmsComponent).draw(0)), (t + .2, f.eye(x=40, y=-340, z=40, tx=40, tz=-5, fov=52)), (t + 1.4, begin)] + ([(t + 2.12, press(IN.LIGHT))] if won else [])
        s += [(t + 1.8 + .3 * k, p.pic('hu_%s_%d' % ('won' if won else 'lost', k), 900, 760)) for k in range(5)] + [(t + 4.0, end(won))]
        t += 4.4
    go(sorted(s + [(t, gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


tussle.long = 60


# ---------------------------------------------------------------------------------------------------------------- the staff as a spear
def lever():
    """with the staff in hand R takes hold too: the shaft across his chest, over her leg, the butt end"""
    import dh_take_test as tk

    def end():
        r = str(unreal.DHGrappleSubsystem.report(p.world()))
        say('lever: ' + r)
        check('Lever' in r, 'the staff has its own hold')
        check(not part(H['men'][0], unreal.DHArmsComponent).get_weapon(), 'his gun is out of his hand')
        check(str(H['men'][0].combat.get_state()).upper().find('DOWN') >= 0 or not H['men'][0].vitals.is_alive(), 'he lies there')
    s = [(1, p.on_foot), (1.6, tk.staff(True)), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11')), (5, men(('Trooper', 95, 0),)), (5.05, lambda: part(H['men'][0], unreal.DHArmsComponent).draw(0)), (5.1, lambda: f.fighter().set_target(H['men'][0])),
         (5.2, f.eye(x=60, y=-400, z=30, tx=60, tz=-20, fov=50)), (6., press(IN.GRAB))]
    s += [(6.1 + .2 * k, p.pic('hl_%d' % k, 900, 700)) for k in range(12)]
    go(s + [(7.6, end), (9., tk.staff(False)), (9.3, gone), (9.4, p.view_off), (9.7, p.note('end'))])


lever.long = 40


def ground():
    """somebody on his back who is not beaten: light and heavy each go down to him, once, and he gets up again"""
    was = {}

    def fell():
        was['b'] = p.me().get_actor_location()
        check(unreal.DHGrappleSubsystem.do(p.me(), H['men'][0], 'Toss'), 'he is thrown')

    def hit(k):
        def g():
            was[k] = H['men'][0].vitals.get_fraction()
            f.fighter().press(IN.HEAVY if k == 'Hammer' else IN.LIGHT)
        return g

    def end(k):
        def g():
            n = str(f.fighter().get_blow())
            got.append(n)
        return g

    def told(k):
        def g():
            lost = (was[k] - H['men'][0].vitals.get_fraction()) * 4000
            check('Ground_' + k in got and lost > 8, '%s: %s, he lost %.0f, he is %s' % (k, [n for n in dict.fromkeys(got) if n != 'None'], lost, state(H['men'][0])))
            got.clear()
        return g
    got, s, t = [], [(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11'))], 4.
    for k in ('Fist', 'Hammer'):
        s += [(t, men(('Raider', 95, 0))), (t + .1, f.eye(x=90, y=-330, z=20, tx=90, tz=-55, fov=60)), (t + .8, fell), (t + 2.4, hit(k)), (t + 3.9, hit('again' + k))]
        s += [(t + 2.45 + .08 * j, end(k)) for j in range(12)] + [(t + 2.45 + .12 * j, p.pic('hg_%s_%d' % (k, j), 900, 700)) for j in range(6)]
        s += [(t + 3.55, told(k)), (t + 6.5, lambda: say('then he is ' + state(H['men'][0])))]
        t += 7.
    go(sorted(s + [(t, gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


ground.long = 60


def spear():
    """near and far, light and heavy, one man and several: which moves come, and that they are the spear's own"""
    got = {}

    def seen(k):
        def g():
            n = str(f.fighter().get_blow())
            if n != 'None':
                got.setdefault(k, []).append(n)
        return g

    def tell():
        for k, v in got.items():
            say('%s: %s' % (k, ', '.join(dict.fromkeys(v))))
        every = {n for v in got.values() for n in v}
        check(every and all(n.startswith('Spear_') for n in every), 'all of them the spear\'s: %d different' % len(every))
        check(len(set(got.get('light far', []))) >= 2 and len(set(got.get('light near', []))) >= 2, 'varied near and far')

    def aim(k):
        return lambda: f.fighter().set_target(H['men'][0])
    import dh_take_test as tk
    s, t = [(1, p.on_foot), (1.6, tk.staff(True)), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11'))], 5.0
    for k, x, key, n in (('light far', 210, IN.LIGHT, 6), ('light near', 105, IN.LIGHT, 6), ('heavy far', 260, IN.HEAVY, 3), ('heavy near', 130, IN.HEAVY, 4)):
        s += [(t, men(('Loafer', x, 0), ('Loafer', x * .7, 110))), (t + .1, aim(k)), (t + .2, f.eye(x=80, y=-420, z=40, tx=80, tz=-5, fov=54))]
        s += [(t + .8 + .75 * j, press(key)) for j in range(n)] + [(t + .85 + .1 * j, seen(k)) for j in range(int(n * 7.5) + 4)]
        s += [(t + 1.05 + .75 * j, p.pic('hs_%s_%d' % (k.replace(' ', '_'), j), 900, 700)) for j in range(min(n, 4))]
        t += 1.6 + .75 * n
    s += [(t, tell), (t + .1, tk.staff(False))]
    go(sorted(s + [(t + .3, gone), (t + .4, p.view_off), (t + .7, p.note('end'))], key=lambda a: a[0]))


spear.long = 90
