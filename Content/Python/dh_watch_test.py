"""Play tests of the watch, the controls menu and the calling of machines. Pictures go to Saved/Screenshots/WindowsEditor, words to dh_play.LOG.

    import dh_watch_test as t;  t.pages()    t.call('Castellan')    t.keys()"""
import json
import unreal
import re
import dh_play as p
from dh_city_test import ui


def say(what):
    p.LOG.append('%.1f %s' % (p.R['t'], what))


def focus():
    """the keys go to the game's own picture, which then fills the whole window"""
    h = next((l for l in ui('Snapshot', Ref='', MaxDepth=80).splitlines() if 'viewport' in l), '')
    m = re.search(r'ref=([^\]\s]+)', h)
    say('focus %s' % (ui('Focus', Ref=m.group(1)) if m else 'nothing to focus'))


def press(k):
    """a key the way the keyboard sends it: the menus hear it, and so does the game"""
    return lambda: say('%s %s' % (k, str(ui('PressKey', Key=k))[:120]))


def go(steps, foot=1.6):
    p.throttle(False)
    p.begin()
    H = {}

    def start(dt):                                           # play begins a moment after it is asked for
        if p.world() and unreal.GameplayStatics.get_player_controller(p.world(), 0) and p.me():
            unreal.unregister_slate_post_tick_callback(H['h'])
            p.run([(foot, p.note('start')), (foot + .2, focus), (foot + .6, press('F11'))] + steps + [(steps[-1][0] + .6, lambda: say('done')), (steps[-1][0] + .8, finish)])
    H['h'] = unreal.register_slate_post_tick_callback(start)


def finish():
    ui('PressKey', Key='F11')
    p.throttle(True)
    for l in p.LOG:
        print(l)
    print('TEST OVER')
    p.LOG.clear()
    p.end()


def live():
    return [(a.get_name()[:22], '%.0f m away, %.0f m up' % ((a.get_actor_location() - p.me().get_actor_location()).length() / 100, (a.get_actor_location().z - p.me().get_actor_location().z) / 100))
            for c in (unreal.DHMech, unreal.DHHoverVehicle) for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), c)]


def pages():
    """every page of the watch, by its keys"""
    s = [(3.0, lambda: say(live())), (3.2, p.shot('w_start')), (4.0, press('I')), (4.45, p.shot('w_rise')), (5.6, p.shot('w_0'))]
    t = 6.4
    for i in range(1, 6):
        s += [(t, press('E')), (t + 1.3, p.shot('w_%d' % i))]
        t += 2.0
    s += [(t, press('I')), (t + 1.2, p.shot('w_end')), (t + 1.8, press('K')), (t + 3.0, p.shot('w_keys')), (t + 3.6, press('K')), (t + 4.6, p.note('end'))]
    go(s)


def eye(views, page=0):
    """the watch held up, seen from several places: (ahead, right, up, how wide, how far left)"""
    def put(v):
        def f():
            a = p.me()
            a.set_editor_property('watch_eye', unreal.Vector(*v[:3]))
            a.set_editor_property('watch_fov', v[3])
            a.set_editor_property('watch_aside', v[4])
        return f
    s, t = [(2.6, put(views[0])), (2.8, press('I')), (3.05, p.shot('e_in'))], 4.6
    for i, v in enumerate(views):
        s += [(t, put(v)), (t + .7, p.shot('e_%d' % i))]
        t += 1.3
    go(s)


def call(kind='Castellan', start=None, wait=26, key='F'):
    """sends for a machine with the watch, waits for it, walks up and climbs in"""
    word = {}

    def ask():
        w = p.sub(unreal.DHDeliverySubsystem).call(kind)
        say('asked: %s' % (w,))

    def there():
        c = unreal.DHMech if kind in ('Castellan', 'Tollkeeper') else unreal.DHHoverVehicle
        m = [a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), c)]
        if not m:
            return say('it is not here')
        a, me = m[0], p.me()
        o, e = a.get_actor_bounds(True)
        d = (me.get_actor_location() - a.get_actor_location())
        d.z = 0
        d = d.normal() if d.length() > 1 else unreal.Vector(1, 0, 0)
        at = a.get_actor_location() + d * (max(e.x, e.y) + 140)
        at.z = me.get_actor_location().z + 300
        me.set_actor_location(at, False, True)
        word['m'] = a

    def seen():
        if word.get('m'):
            p.look_at(lambda: word['m'])()
    s = []
    if start is not None:
        def town():
            n = unreal.load_asset('/Game/DragonsHeaven/City/DA_DH_City').get_editor_property('nodes') if isinstance(start, int) else None
            at = n[start] + unreal.Vector(0, 0, 120) if n else unreal.Vector(*[v * 100 for v in start])
            p.me().set_actor_location(at, False, True)
        s.append((2.6, town))
    s += [(4.0, ask), (4.4, lambda: say(live()))]
    s += [(5.0 + i * 2.5, lambda: say(live())) for i in range(int((wait - 5) / 2.5))]
    s += [(4.5 + i * .5, lambda: p.look_at(lambda: ([a for c in (unreal.DHMech, unreal.DHHoverVehicle) for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), c)] + [None])[0])()) for i in range(int((wait - 5) * 2))]
    s += [(t, p.shot('c_%s_%d' % (kind, i))) for i, t in enumerate((6.0, 8.5, 11.0, 14.0, 18.0))]
    s += [(wait, there), (wait + 1.5, seen), (wait + 2.0, p.shot('c_%s_near' % kind)), (wait + 2.4, p.key(key)), (wait + 6.0, p.note('in')), (wait + 6.2, p.shot('c_%s_in' % kind)),
          (wait + 7, p.key('W', 2.0)), (wait + 9.4, p.note('moved')), (wait + 9.6, p.shot('c_%s_go' % kind)), (wait + 10, lambda: say(live()))]
    go(s)


def books():
    """the player's, the machines' and the world's progress, and the file they are kept in"""
    g = unreal.GameplayStatics.get_game_instance(p.world())
    return [next(o for o in unreal.ObjectIterator(c) if o.get_outer() == g) for c in (unreal.DHPlayerProgress, unreal.DHMechProgress, unreal.DHWorldProgress, unreal.DHSaveSubsystem)]


def tally(word):
    a, m, w, _ = books()
    say('%s: level %d, %d marks, %s; armour %s, hull %.0f; knows Composite %s; felled %d people, %d mechs' % (
        word, a.get_level(), a.get_marks(), {k: a.count(k) for k in ('Bandage', 'Plate', 'Alloy', 'Gear', 'Lens', 'Notes')}, m.fitted('Castellan', 'Armour'), m.stat('Castellan', 'Health.MaxHealth'),
        w.knows('Composite'), a.deeds('People'), a.deeds('Mechs')))


def gain():
    """research, building, fitting, raising, and what a machine called in afterwards is like"""
    def works():
        a, m, w, s = books()
        tally('first')
        say('study without access: %s / %s' % (w.study('Composite'), w.why_not_study('Composite')))
        w.grant_research()
        say('study without notes: %s / %s' % (w.study('Composite'), w.why_not_study('Composite')))
        a.earn(900, 260)
        a.give('Notes', 6), a.give('Plate', 12), a.give('Alloy', 8), a.give('Gear', 5)
        say('build before research: %s / %s' % (m.build('ArmourComposite'), m.why_not_build('ArmourComposite')))
        say('study: %s' % w.study('Composite'))
        s.pass_time(60)
        say('after a minute known: %s' % w.knows('Composite'))
        s.pass_time(61)
        say('after two known: %s' % w.knows('Composite'))
        say('fit what is not there: %s / %s' % (m.fit('Castellan', 'ArmourComposite'), m.why_not_fit('Castellan', 'ArmourComposite')))
        say('build: %s' % m.build('ArmourComposite'))
        say('build twice: %s / %s' % (m.build('ArmourComposite'), m.why_not_build('ArmourComposite')))
        s.pass_time(91)
        say('built %s, fit %s, raise %s, level %d' % (m.has_part('ArmourComposite'), m.fit('Castellan', 'ArmourComposite'), m.raise_('ArmourComposite') if hasattr(m, 'raise_') else m.call_method('Raise', ('ArmourComposite',)), m.level_of('ArmourComposite')))
        tally('after the works')
        say('call: %s' % (p.sub(unreal.DHDeliverySubsystem).call('Castellan'),))

    def mech():
        for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHMech):
            h = a.get_component_by_class(unreal.DHHealthComponent)
            say('%s hull %.0f of %.0f, armour %.0f' % (a.get_name(), h.get_editor_property('health'), h.get_editor_property('max_health'), h.get_editor_property('armour')))

    def hurt():
        v = p.me().get_component_by_class(unreal.DHVitalsComponent)
        before = v.get_editor_property('health')
        unreal.GameplayStatics.apply_damage(p.me(), 50, None, None, None)
        now = v.get_editor_property('health')
        why = books()[0].use('Bandage')
        say('health %.0f, hurt %.0f, dressed %.0f of %.0f  %s' % (before, now, v.get_editor_property('health'), v.get_editor_property('max_health'), why))
        say('again: %s / %s' % (books()[0].use('Water'), v.get_editor_property('health')))
        say('once more: %s' % books()[0].use('Water'))
    w = lambda n: (lambda: p.sub(unreal.DHWatchSubsystem).open_watch(n))
    shut = lambda: p.sub(unreal.DHWatchSubsystem).close_watch()
    go([(3.0, works), (4.0, p.shot('g_notice')), (6.0, hurt), (10.0, mech), (10.2, w(1)), (11.6, p.shot('g_mech')), (11.8, shut), (13.0, w(2)), (14.4, p.shot('g_works')), (14.6, shut), (15.6, w(3)), (17.0, p.shot('g_stats')),
        (17.2, shut), (18.2, w(0)), (19.6, p.shot('g_things')), (19.8, shut), (21, w(5)), (22.4, p.shot('g_call')), (22.6, shut)])


def kept(first=True):
    """twice: a new game that is written down, and a second start that goes on with it. Leaves no file behind the second time."""
    import os
    path = unreal.Paths.project_saved_dir() + 'SaveGames'
    if first and os.path.isfile(path + '/DragonsHeaven.sav'):
        return print('KEPT refused: there is a saved game of the person; put it aside first')
    p.begin(menu=True, save=True)
    H, T = {}, {'t': 0}

    def step(dt):
        if not p.world() or not unreal.GameplayStatics.get_player_controller(p.world(), 0):
            return
        T['t'] += dt
        if T['t'] > 3 and 'a' not in H:
            H['a'] = 1
            a, m, w, s = books()
            print('KEPT there is a game: %s; level %d, %d marks, %d notes' % (s.has_game(), a.get_level(), a.get_marks(), a.count('Notes')))
            if first:
                s.new_game()
                a.earn(77, 130)
                a.give('Notes', 4)
                print('KEPT now level %d, %d marks, %d notes' % (a.get_level(), a.get_marks(), a.count('Notes')))
        if T['t'] > 6 and 'c' not in H:
            H['c'] = 1
            print('KEPT enter %s' % ui('PressKey', Key='Enter'))
        if T['t'] > 8 and 'b' not in H:
            H['b'] = 1
            unreal.SystemLibrary.execute_console_command(p.world(), 'shot showui filename=k_title%d' % first)
        if T['t'] > 9.5:
            unreal.unregister_slate_post_tick_callback(H['h'])
            p.end()
            print('KEPT files %s' % (os.listdir(path) if os.path.isdir(path) else None))
            print('TEST OVER')
    H['h'] = unreal.register_slate_post_tick_callback(step)


def keys():
    """changes the key for the watch in the menu, finds the clash, opens the watch with the new key, puts everything back"""
    def lines(word):
        return lambda: say('%s: %s' % (word, [l.strip()[:150] for l in ui('Snapshot', Ref='', MaxDepth=90).splitlines() if word in l][:3]))
    s, t = [(3.0, press('K'))], 4.2
    s += [(t + i * .3, press('E')) for i in range(8)]          # the last heading: menus
    t += 2.8
    s += [(t, p.shot('q_menu')), (t + .3, press('Enter')), (t + .8, press('F')), (t + 1.4, p.shot('q_set')), (t + 1.6, press('Enter')), (t + 2.0, press('O')), (t + 2.6, p.shot('q_o')),
          (t + 3.0, press('Escape')), (t + 4.0, press('O')), (t + 5.4, p.shot('q_byO')), (t + 5.6, press('O')), (t + 6.6, press('K')), (t + 7.2, press('Delete')), (t + 7.8, p.shot('q_gone')), (t + 8.0, press('Escape')), (t + 8.4, lambda: p.cmd('dh.Keys.Restore'))]
    go(s)


def fells():
    """an enemy on foot and an enemy mech fall by her hand; what does she find on them?"""
    def men():
        tally("before")
        p.bench().set_ai(False)
        p.bench().spawn(0, 2)

    def mech():
        p.bench().spawn_mech(1, 1)

    def hit():
        for c in (unreal.DHFighter, unreal.DHMech):
            for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), c):
                if a != p.me():
                    say("%s takes %s" % (a.get_name(), unreal.GameplayStatics.apply_damage(a, 60000, p.pc(), p.me(), None)))
    go([(3.0, men), (4.5, hit), (5.0, p.shot("f_men")), (5.5, lambda: tally("after the men")), (6.0, mech), (9.0, hit), (9.6, p.shot("f_mech")), (10.0, lambda: tally("after the mech")), (12.0, p.note("end"))])


def sheets():
    """the settings sheet, page by page"""
    s = [(3.0, press('M')), (4.2, p.shot('u_set_0'))]
    t = 4.8
    for i in range(1, 5):
        s += [(t, press('E')), (t + 1.0, p.shot('u_set_%d' % i))]
        t += 1.6
    go(s + [(t, press('M')), (t + 1.0, press('N')), (t + 2.6, p.shot('u_map')), (t + 3.2, press('N')), (t + 4.0, p.note('end'))])
