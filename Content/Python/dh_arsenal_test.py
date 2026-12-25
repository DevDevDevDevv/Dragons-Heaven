"""The weapons from data (UDHArsenal, weapons.json), what she has of them, and the Weapons page of the F6 menu.

    import dh_arsenal_test as t
    t.page()      # F6 by key: a weapon given, given twice, rounds for it; fired; bought and refused; what the record says afterwards
    t.guns()      # every new gun drawn, aimed, fired and loaded; from the side while it is loaded, from behind when it is put away
    t.bombs()     # both things to throw, thrown among three who stand still
    t.melee()     # staff by the F6 menu, staff and cleaver used on a man
    t.shop(), then t.kept()    # the counter in the city by key, in a saved game of its own; and what a second start still has of it"""
import os
import unreal
import dh_play as p
from dh_watch_test import say, go, press
from dh_interact_test import check
from dh_wheel_test import of_game

ar = lambda: of_game(unreal.DHArsenal)
me = lambda: of_game(unreal.DHPlayerProgress)
S = {}
IDS = ('SignalPistol', 'Courier', 'Repeater', 'Marshal', 'Dromedary', 'DustGun', 'Sweeper', 'Longreach', 'Levy', 'HandBomb', 'RamCharge', 'SalvageHook', 'WardStaff', 'Reaver')


def keys(at, names, gap=.3):
    return [(at + gap * i, press(n)) for i, n in enumerate(names)]


def slot(n):
    c = p.me().arms.carried
    return next((i for i, w in enumerate(c) if w and w.get_name() == 'DA_' + n), -1)


def draw(n):
    return lambda: (p.me().arms.draw(slot(n)), say('draws %s, slot %d' % (n, slot(n))))


def count(what):
    def g():
        a = ar()
        say('%s: %s | marks %d' % (what, ', '.join('%s %d' % (n, a.rounds(n)) for n in IDS if a.owns(n)), me().get_marks()))
    return g


def keep(k, f):
    return lambda: S.update({k: f()})


def page():
    def bought():
        a = ar()
        had = me().get_marks()
        cost = a.find('DustGun').get_editor_property('price')
        check(a.buy('DustGun') and me().get_marks() == had - cost, 'the Dust Gun bought for %d of %d marks' % (cost, had))
        check(not a.buy('DustGun') and me().get_marks() == had - cost, 'not bought twice: "%s"' % a.why_not_buy('DustGun'))
        check(not a.grant('DustGun') and sum(w.get_name() == 'DA_DustGun' for w in p.me().arms.carried if w) == 1, 'nor given twice')
        n, had = a.rounds('DustGun'), me().get_marks()
        check(a.buy_rounds('DustGun') and a.rounds('DustGun') == n + 8 and me().get_marks() < had, 'a pack of rounds: %d, then %d, %d marks' % (n, a.rounds('DustGun'), had - me().get_marks()))
        check(a.why_not_buy('Nothing') != '' and not a.grant('Nothing'), 'what is no weapon is refused')
        me().pay(me().get_marks())
        check(not a.buy('Reaver') and not a.owns('Reaver'), 'without marks: "%s"' % a.why_not_buy('Reaver'))
    go([(.6, count('at first')), (.7, lambda: say('of the list there are: %s' % [n for n in IDS if ar().find(n)]))]
       + keys(2.4, ['F6', 'E', 'E']) + [(3.6, p.shot('ar_f6_weapons'))] + keys(4.0, ['S', 'S', 'Enter'])
       + [(5.2, lambda: check(ar().owns('Courier') and slot('Courier') >= 0, 'given by the menu: Courier')), (5.3, keep('n', lambda: ar().rounds('Courier'))), (5.35, p.shot('ar_f6_given'))]
       + keys(5.7, ['Enter']) + [(6.3, lambda: check(ar().rounds('Courier') > S['n'], 'rounds by the menu: %d, then %d' % (S['n'], ar().rounds('Courier')))), (6.4, p.shot('ar_f6_rounds'))]
       + keys(6.8, ['F6']) + [(7.2, lambda: ar().grant('Levy')), (7.4, draw('Levy')), (7.5, keep('n', lambda: ar().rounds('Levy'))), (8.6, p.key('LeftMouseButton', 1.4)), (9.4, p.shot('ar_levy_long')),
       (10.6, lambda: check(ar().rounds('Levy') <= S['n'] - 6, 'held down it goes on firing, and every shot is counted: %d, then %d' % (S['n'], ar().rounds('Levy')))),
       (11.0, lambda: me().earn(1000, 0)), (11.2, bought), (11.6, count('at the end')), (11.7, lambda: [ar().grant(n) for n in IDS]), (12.0, p.key('MouseScrollDown')), (12.5, p.shot('ar_wheel')), (13.4, lambda: None)])


GUNS, BOMBS = ('Courier', 'Marshal', 'Dromedary', 'Sweeper', 'Longreach', 'Levy'), ('HandBomb', 'RamCharge')
gun = lambda: p.me().get_component_by_class(unreal.DHGunComponent)
hand = lambda: gun().get_gun()


def side(yaw=125.0, dist=300.0, up=35.0):
    return p.view(yaw=yaw, dist=dist, high=30.0, fov=40.0, up=up)


def guns(names=GUNS):
    s, t = [], .4
    for n in names:
        W = lambda n=n: ar().find(n)
        load = {'Courier': 1.5, 'Marshal': 2.6, 'Dromedary': 3.1, 'Sweeper': .62, 'Longreach': 2.2, 'Levy': 2.4}[n]
        s += [(t, lambda n=n: check(ar().grant(n) and slot(n) >= 0, 'given: %s, %d rounds' % (n, ar().rounds(n)))), (t + .15, draw(n)), (t + .45, p.shot('ar_%s_draw' % n)),
              (t + 1.4, lambda n=n: check(hand() and hand().get_name() == 'DA_' + n, 'in hand: %s, %d loaded, %d spare' % (hand() and hand().get_name(), gun().get_loaded(), gun().get_spare()))),
              (t + 1.5, p.key('RightMouseButton', 2.6)), (t + 2.3, p.shot('ar_%s_aim' % n)), (t + 2.5, keep('l', lambda: gun().get_loaded())), (t + 2.6, p.key('LeftMouseButton', .1)), (t + 2.68, p.shot('ar_%s_fire' % n)),
              (t + 3.6, lambda n=n: check(gun().get_loaded() < S['l'], '%s fired: %d, then %d' % (n, S['l'], gun().get_loaded()))),
              (t + 4.4, side()), (t + 4.6, keep('l', lambda: gun().get_loaded())), (t + 4.7, p.key('R')), (t + 4.9 + load * .3, p.shot('ar_%s_load1' % n)), (t + 4.9 + load * .6, p.shot('ar_%s_load2' % n)),
              (t + 6.0 + load, lambda n=n: check(gun().get_loaded() > S['l'], '%s loaded: %d, then %d, %d spare' % (n, S['l'], gun().get_loaded(), gun().get_spare()))),
              (t + 6.1 + load, p.view_off)]
        t += 6.4 + load
    s += [(t, lambda: p.me().arms.draw(-1)), (t + 1.2, side(20.0, 320.0)), (t + 1.6, p.shot('ar_put_away')), (t + 1.8, side(200.0, 320.0)), (t + 2.2, p.shot('ar_put_away_front'))]
    go(s)


def bombs(names=BOMBS):
    flying = lambda: len(unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHGrenade))
    men = lambda: sorted(unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter), key=lambda a: a.get_distance_to(p.me()))

    def health():
        return ', '.join('%.0f%% at %.1f m' % (100 * m.get_component_by_class(unreal.DHVitalsComponent).get_fraction(), m.get_distance_to(p.me()) / 100) for m in men())

    def watch():
        g = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHGrenade)
        if g:
            say('bomb %s, nearest man %.1f m' % (g[0].get_actor_location(), min([m.get_distance_to(g[0]) for m in men()] or [0]) / 100))
    s, t = [(.4, lambda: (p.bench().set_ai(False), p.bench().spawn(0, 3))), (1.2, lambda: say('men: ' + health()))], 1.4
    for n in names:
        s += [(t, lambda n=n: check(ar().grant(n) and ar().rounds(n) > 0, 'given: %s, %d of them' % (n, ar().rounds(n)))), (t + .2, draw(n)), (t + 1.6, p.key('RightMouseButton', 1.6)), (t + 1.7, p.look_at(lambda: men()[0], -80.)), (t + 2.2, p.look_at(lambda: men()[0], -80.)), (t + 2.5, p.shot('ar_%s_aim' % n)),
              (t + 2.6, keep('n', lambda n=n: (ar().rounds(n), p.bench().count_alive()))), (t + 2.7, p.key('LeftMouseButton', .1)), (t + 3.0, p.shot('ar_%s_throw' % n)),
              (t + 3.4, lambda n=n: check(flying() == 1 and ar().rounds(n) == S['n'][0] - 1, '%s is on its way: %d in the air, %d left of %d' % (n, flying(), ar().rounds(n), S['n'][0])))]
        s += [(t + 3.8 + .4 * i, p.shot('ar_%s_%d' % (n, i))) for i in range(8)] + [(t + 3.5 + .5 * i, watch) for i in range(7)]
        s += [(t + 8.0, lambda n=n: check(flying() == 0, '%s went off; %d stood before, %d now' % (n, S['n'][1], p.bench().count_alive()))), (t + 8.1, lambda: say('men: ' + health()))]
        t += 8.6
    go(s + [(t, lambda: p.bench().set_ai(True))])


SLOT = 'DHTestArms'
FILE = lambda: unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'SaveGames/' + SLOT + '.sav'


def _saved(steps):
    """play with a saved game in a file of its own, never hers (see dh_interact_test._saved)"""
    unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot ' + SLOT)
    was = p.begin
    p.begin = lambda: was(save=True)
    try:
        go([(1.0, lambda: unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot DragonsHeaven'))] + steps)
    finally:
        p.begin = was


def shop():
    import dh_house_test as h
    os.path.isfile(FILE()) and os.remove(FILE())
    sm = lambda: p.sub(unreal.DHGunsmithSubsystem)

    def there():
        b = h.houses('gunsmith')[0]
        a, q = h.at(b, (0, 3.4, 1.2)), h.at(b, (0, 8.4, 1.2))
        yaw = unreal.MathLibrary.find_look_at_rotation(a, q).yaw
        p.me().set_actor_location_and_rotation(a, unreal.Rotator(0, 0, yaw), False, True)
        p.pc().set_control_rotation(unreal.Rotator(0, -8, yaw))

    def tell(what):
        return lambda: say('%s: %s | marks %d | has %s' % (what, sm().report(), me().get_marks(), ['%s %d' % (n, ar().rounds(n)) for n in IDS if ar().owns(n)]))
    s = [(1.6, lambda: (p.cmd('dh.DaySpeed 0'), p.cmd('dh.Hour 11'), me().earn(3000, 0))), (2.0, there), (7.0, p.shot('sh_desk')), (7.2, press('F')), (7.5, p.shot('sh_going')),
         (8.6, lambda: check(sm().is_open(), 'the counter is open: ' + sm().report())), (8.8, p.shot('sh_open')), (9.0, keep('m', lambda: (me().get_marks(), len([n for n in IDS if ar().owns(n)]))))]
    t = 9.4
    for i in range(7):                                                       # every kind of goods, the first of each bought; of close combat the second, the hook is hers
        s += [(t, tell('kind %d' % i)), (t + .02, press('D') if i == 6 else lambda: None), (t + .1 + .3 * (i == 6), press('Enter')), (t + .9, tell('after Enter')), (t + 1.0, p.shot('sh_kind%d' % i)), (t + 1.3, press('E') if i < 6 else lambda: check(ar().owns('WardStaff'), 'the Ward Staff bought at the counter'))]
        t += 2.0
    s += [(t, lambda: check(me().get_marks() < S['m'][0] and len([n for n in IDS if ar().owns(n)]) > S['m'][1], 'bought: marks %d, then %d; weapons %d, then %d' % (S['m'][0], me().get_marks(), S['m'][1], len([n for n in IDS if ar().owns(n)])))),
          (t + .2, lambda: me().pay(me().get_marks())), (t + .4, press('D')), (t + .8, press('Enter')), (t + 1.2, lambda: check(not ar().owns('Reaver'), 'the Reaver refused without marks')), (t + 1.3, p.shot('sh_no_marks')), (t + 1.4, tell('without marks')),
          (t + 1.8, press('Escape')), (t + 2.8, lambda: check(not sm().is_open(), 'left the counter')), (t + 3.0, p.shot('sh_left')),
          (t + 3.2, lambda: S.update(kept={n: ar().rounds(n) for n in IDS if ar().owns(n)})), (t + 9.0, lambda: check(os.path.isfile(FILE()), 'written down: %s' % S['kept']))]
    _saved(s)


def kept():
    def read():
        now = {n: ar().rounds(n) for n in IDS if ar().owns(n)}
        check(now == S.get('kept'), 'after a new start she still has: %s, %d marks' % (now, me().get_marks()))
    _saved([(4.0, read), (4.4, lambda: os.path.isfile(FILE()) and os.remove(FILE()))])


def melee():
    '''a staff given by the F6 menu, twice asked for; staff and cleaver in hand, and one heavy blow of each at a man who stands still'''
    men = lambda: [m for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if m.get_component_by_class(unreal.DHVitalsComponent).get_fraction() > 0]
    life = lambda: men() and men()[0].get_component_by_class(unreal.DHVitalsComponent).get_fraction() or 0.

    def near():
        a, m = p.me(), men()[0]
        d = (a.get_actor_location() - m.get_actor_location())
        d.z = 0.
        d = d.normal()
        q = m.get_actor_location() + d * 125.
        yaw = unreal.MathLibrary.find_look_at_rotation(q, m.get_actor_location()).yaw
        a.set_actor_location_and_rotation(q, unreal.Rotator(0, 0, yaw), False, True)
        p.pc().set_control_rotation(unreal.Rotator(0, -8, yaw))
    n = lambda k: sum(w.get_name() == 'DA_' + k for w in p.me().arms.carried if w)
    s = [(.4, lambda: (p.bench().set_ai(False), p.bench().spawn(0, 1)))] + keys(2.0, ['F6', 'E', 'E']) + keys(3.2, ['S'] * (IDS.index('WardStaff') + 1) + ['Enter'], .14)
    s += [(5.8, lambda: check(n('WardStaff') == 1, 'given by the menu: Ward Staff')), (5.9, p.shot('ar_f6_staff')), (6.0, press('Enter')), (6.5, lambda: check(n('WardStaff') == 1, 'asked for twice, still one: %d' % n('WardStaff'))), (6.6, press('F6')), (7.0, lambda: ar().grant('Reaver'))]
    t = 7.2
    for k in ('WardStaff', 'Reaver'):                                        # the second waits until the first is put away and it is drawn
        u = t + (0. if k == 'WardStaff' else 2.)
        s += [(t, draw(k)), (u + 1.4, near), (u + 1.6, keep('h', life)), (u + 1.62, lambda k=k: check(p.me().arms.get_weapon() and p.me().arms.get_weapon().get_name() == 'DA_' + k, 'in hand: ' + k)), (u + 1.65, p.shot('ar_%s_hand' % k)), (u + 1.7, p.key('LeftMouseButton', .08))]
        s += [(u + 1.8 + .12 * i, p.shot('ar_%s_blow%d' % (k, i))) for i in range(4)] + [(u + 3.0, lambda k=k: check(life() < S['h'], '%s strikes: %.0f%%, then %.0f%% of his life' % (k, 100 * S['h'], 100 * life())))]
        t = u + 3.6
    go(s + [(t, lambda: p.bench().set_ai(True))])


def clicks():
    '''ten blows of the staff at a man who stands still, every second one just after a picture is taken: is a click ever lost?'''
    men = lambda: [m for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if m.get_component_by_class(unreal.DHVitalsComponent).get_fraction() > 0]
    s, t, got = [(.4, lambda: (p.bench().set_ai(False), p.bench().spawn(0, 1), ar().grant('WardStaff'))), (.6, draw('WardStaff'))], 3., []
    state = lambda: str(p.me().get_component_by_class(unreal.DHCombatComponent).get_state())

    def near():
        a, m = p.me(), men()[0]
        m.get_component_by_class(unreal.DHVitalsComponent).heal(1000.)
        d = a.get_actor_location() - m.get_actor_location()
        d.z = 0.
        q = m.get_actor_location() + d.normal() * 125.
        yaw = unreal.MathLibrary.find_look_at_rotation(q, m.get_actor_location()).yaw
        a.set_actor_location_and_rotation(q, unreal.Rotator(0, 0, yaw), False, True)
    for i in range(10):
        seen = []
        s += [(t, near), (t + .3, lambda: S.update(st=state()))] + ([(t + .35, p.shot('ar_click'))] if i % 2 else []) + [(t + .4, p.key('LeftMouseButton', .08))]
        s += [(t + .42 + .04 * k, lambda q=seen: q.append(state())) for k in range(14)]
        s += [(t + 1.2, lambda i=i, q=seen: check(any('ATTACK' in x for x in q), 'click %d%s: %s before, then %s' % (i, ' after a picture' if i % 2 else '', S['st'], sorted(set(q)))))]
        t += 1.8
    go(s + [(t, lambda: p.bench().set_ai(True))])


guns.long, bombs.long, shop.long, melee.long, clicks.long = 150, 90, 110, 60, 50
