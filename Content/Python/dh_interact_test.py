"""Play tests of the use key, of furniture and of the seats of the tram. Nothing here needs a home: pieces out of furniture.json are put
down in the open, and she walks up to them by the key.

    import dh_interact_test as t
    t.pieces()          # sits down on every kind of seat, gets up again
    t.uses()            # a desk opens the watch, a bed its sheet; muted nothing answers
    t.tram()            # sits in the carriage from one stop to the next
    t.bed()             # chooses the hours, sleeps, gets up
    t.homes_write(), then t.homes_read()    # what is written down about a home, in a file of its own"""
import json
import math
import os
import unreal
import dh_play as p
from dh_watch_test import say, press, go

V = unreal.Vector
BOOK = {}


def rows():
    if not BOOK:
        with open(unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/furniture.json', encoding='utf-8') as f:
            BOOK.update({r['id']: r for r in json.load(f)['pieces']})
    return BOOK


def things():
    return p.sub(unreal.DHInteractSubsystem)


def rest():
    return p.me().rest


def check(ok, what):
    say('%s %s' % ('ok' if ok else 'WRONG', what))


def feet():
    a = p.me()
    return a.get_actor_location() - V(0, 0, a.capsule_component.get_scaled_capsule_half_height())


def ground(x, y, z):
    """the ground under a point, or None"""
    h = unreal.SystemLibrary.line_trace_single(p.world(), V(x, y, z + 250), V(x, y, z - 400), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p.me()], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4] if h else None


def turn(yaw, pitch=-12):
    p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
    p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))


# where she tries the furniture: level ground with nothing on it, found once in each play from where she begins
SPOT = {}


def clear():
    """the most level piece of open ground near where she begins"""
    SPOT.pop('piece', None)                                       # it went with the last play
    o, best = feet(), 1e9
    for r in (0, 600, 1200, 1800, 2600, 3600, 5000):
        for k in range(1 if r == 0 else 12):
            x, y = o.x + r * math.cos(k * math.pi / 6), o.y + r * math.sin(k * math.pi / 6)
            g = [ground(x + dx, y + dy, o.z) for dx in (-160, 0, 160) for dy in (-160, 0, 160)]
            rough = max(q.z for q in g) - min(q.z for q in g) if all(g) else 1e9
            if rough < best:
                best, SPOT['at'] = rough, g[4]
        if best < 5:
            break
    if best > 25:
        SPOT.setdefault('at', o)
    say('%s ground level to %.0f cm' % ('WRONG' if best > 25 else 'ok', best))


def lay(name, yaw=0.0):
    """the piece alone on the spot, and she before it"""
    def f():
        rest().rise(True)
        if SPOT.get('piece'):
            SPOT['piece'].destroy_actor()
        SPOT['piece'] = things().test_piece(name, SPOT['at'], yaw)
        r = rows()[name]
        s = (r.get('seats') or [{'at': {'x': 0, 'y': 0}, 'yaw': 90.0}])[0]
        bed = s.get('kind') == 'Lie'
        front = 0.0 if bed else s['yaw']                          # a bed is come to from its side
        a = math.radians(front)
        away = r['size']['x'] / 2 + 70 if bed else 110
        x, y = s['at']['x'] + math.cos(a) * away, s['at']['y'] + math.sin(a) * away
        if r.get('use') == 'Desk':                                # the seat looks at the desk: she comes from behind it
            x, y = s['at']['x'] - math.cos(a) * 95, s['at']['y'] - math.sin(a) * 95
        c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        at = SPOT['at'] + V(x * c - y * q, x * q + y * c, 0)
        p.me().set_actor_location(at + V(0, 0, 96), False, True)
        turn(math.degrees(math.atan2(SPOT['at'].y - at.y, SPOT['at'].x - at.x)) if bed or not r.get('use') == 'Desk' else front + yaw)
    return f


def pieces(names=None, pics=True):
    R = rows()
    names = names or [n for n, r in R.items() if r.get('seats') and r['seats'][0].get('kind') != 'Lie' and r.get('use') in (None, 'None')]
    s, t = [(2.4, clear)], 2.8
    for i, n in enumerate(names):
        def seated(n=n):
            r = rest().report()
            check(rest().is_settled() and 'seat' in r, '%s: %s' % (n, r))

        def up(n=n):
            check(not rest().is_resting(), '%s: up again' % n)
        s += [(t, lay(n, 40.0 * i)), (t + .6, press('F')), (t + 3.9, seated)]
        s += [(t + 4.0, p.shot('seat_' + n))] if pics else []
        s += [(t + 4.3, press('F')), (t + 6.2, up)]
        t += 6.5
    go(s)


def busy():
    """a sheet, the watch or a talk has the keys"""
    return 'keys elsewhere' in things().report()


def uses():
    R = rows()
    desk = next(n for n, r in R.items() if r.get('use') == 'Desk' and r.get('seats'))
    bench = next(n for n, r in R.items() if r.get('use') == 'Desk' and not r.get('seats'))
    store = next(n for n, r in R.items() if r.get('use') == 'Storage')

    def opened(n, want):
        return lambda: check(busy() == want, '%s: %s' % (n, 'something is open' if busy() else 'nothing is open'))
    s, t = [(2.4, clear)], 2.8
    for n, wait in ((desk, 4.2), (bench, 1.2), (store, 1.2)):
        s += [(t, lay(n)), (t + .4, lambda: say(things().report())), (t + .6, press('F')), (t + .6 + wait, opened(n, True)), (t + .7 + wait, p.shot('use_' + n)),
              (t + 1.2 + wait, press('Escape')), (t + 2.2 + wait, opened(n, False)), (t + 2.4 + wait, lambda: rest().rise(True))]
        t += 3.2 + wait
    go(s)


def tram(secs=30):
    """sits down on the way, stays in the seat through a stop, and gets up in the carriage"""
    import dh_tram_test as tt
    N = {}

    def local():
        return unreal.MathLibrary.inverse_transform_location(tt.car(N['t'], N['car']), p.me().get_actor_location())

    def aboard():
        N['t'] = tt.trains()[0]
        f = tt.car(N['t'])
        p.on_foot()
        p.me().set_actor_location(unreal.MathLibrary.transform_location(f, V(0, -50, 170)), False, True)
        N['car'] = 0
        base = f.rotation.rotator().yaw
        turn(base - 60)
        # people sit all about: she looks round until it is a free seat she faces
        N['try'] = [base - 60 + 30 * i for i in range(12)]

    def seek():
        if N['try'] and 'seat -1' in things().report():
            turn(N['try'].pop(0))

    def sat():
        r = rest().report()
        N['at'] = local()
        check(rest().is_settled() and 'tram -1' not in r, 'in the tram: ' + r)

    def still():
        d = (local() - N['at']).length()
        N['off'] = max(N.get('off', 0), d)
        # the first moment something is not as it was, with everything that could have got her up
        now = rest().is_settled()
        if (now != N.get('sat', True) or d > 6) and N.get('told', 0) < 6:
            N['told'] = N.get('told', 0) + 1
            q = local()
            say('moved: off %.0f at %.0f %.0f %.0f, tram %.0f cm/s, health %.2f; %s; %s' % (d, q.x, q.y, q.z, N['t'].get_pace(), p.me().get_component_by_class(unreal.DHVitalsComponent).get_fraction(), rest().report(), things().report()))
        N['sat'] = now
        N['pace'] = max(N.get('pace', 0), abs(N['t'].get_pace()))
    s = [(4.0, aboard)] + [(4.4 + .08 * i, seek) for i in range(12)] + [(5.45, lambda: say(things().report())), (5.6, press('F')), (6.2, p.shot('tram_a')), (9.6, sat), (9.8, p.shot('tram_b'))]
    s += [(10 + i * .5, still) for i in range(secs * 2)]
    e = 10.5 + secs
    s += [(14, p.look(by=70)), (15, p.shot('tram_c')), (e, lambda: check(N['off'] < 6 and N['pace'] > 100 and rest().is_settled(), 'she kept her seat: off by %.1f cm at most, fastest %.0f cm a second' % (N['off'], N['pace']))),
          (e + .2, press('SpaceBar')), (e + 2.6, lambda: check(not rest().is_resting() and local().z > 100, 'she stands in the carriage at %s' % local())), (e + 2.8, p.shot('tram_d'))]
    go(s)


def bed(name='FurBedLow', side=0):
    """sits down on the bed, chooses the hours, sleeps, and gets up: the clock, her health, and what is said when somebody is after her"""
    N = {}
    sleep = lambda: p.sub(unreal.DHSleepSubsystem)
    sky = lambda: p.sub(unreal.DHSkySubsystem)
    vit = lambda: p.me().get_component_by_class(unreal.DHVitalsComponent)

    def hurt():
        unreal.GameplayStatics.apply_damage(p.me(), vit().get_editor_property('max_health') * .5, None, None, None)
        sky().set_hour(21.5)

    def before():
        N['h'], N['v'] = sky().get_hour(), vit().get_fraction()
        check(busy(), 'the sheet with the hours is open at %.2f, health %.2f' % (N['h'], N['v']))

    def lying():
        check(rest().is_lying(), 'lying: ' + rest().report())

    def after():
        d = (sky().get_hour() - N['h']) % 24
        check(-.02 < sky().get_hour() - 6.75 < .3 and vit().get_fraction() > .99, 'slept %.2f hours until %.2f, health %.2f; %s; %s' % (d, sky().get_hour(), vit().get_fraction(), sleep().report(), sky().report()))

    def up():
        check(not rest().is_resting(), 'on her feet again: ' + rest().report())

    def foes():
        p.bench().set_ai(True)
        p.bench().spawn(0, 2)
    s = [(2.4, clear), (2.6, hurt), (12.6, lay(name)), (13.2, press('F')), (14.4, p.shot('bed_go')), (17.2, before), (17.4, p.shot('bed_sheet')), (18.0, press('Enter'))]
    s += [(18.6 + i * .5, p.shot('bed_down%d' % i)) for i in range(5)]
    s += [(21.2, lying), (28.6, p.shot('bed_city')), (39.6, after), (39.8, p.shot('bed_up')), (42.6, lambda: say(rest().report())), (42.8, press('F')), (45.0, up), (45.2, p.shot('bed_morning')),
          (45.4, foes), (49.0, lambda: check(str(sleep().why_not()) != '', 'with foes about: "%s"' % sleep().why_not()))]
    go(s)


def _saved(steps):
    """play with a saved game, but in a file of its own. The slot is settled when play begins, so the name goes back at once."""
    unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot DHTestHomes')
    was = p.begin
    p.begin = lambda: was(save=True)
    try:
        go([(1.0, lambda: unreal.SystemLibrary.execute_console_command(None, 'dh.SaveSlot DragonsHeaven'))] + steps)
    finally:
        p.begin = was


def _keep():
    gi = unreal.GameplayStatics.get_game_instance(p.world())
    return next(o for o in unreal.ObjectIterator(unreal.DHHomeKeep) if o.get_outer() == gi)


def _file():
    return unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'SaveGames/DHTestHomes.sav'


def homes_write():
    os.path.isfile(_file()) and os.remove(_file())

    def write():
        k = _keep()
        k.test_put('TestHomeA', 'FurChair', V(100, 50, 0), 90.0)
        k.test_put('TestHomeB', 'FurDesk', V(-20, 10, 0), 15.0)
        TOLD['homes'] = k.report()
        say(TOLD['homes'])
    _saved([(3.0, write), (9.0, lambda: check(os.path.isfile(_file()), 'the homes are in a file'))])


def homes_read():
    """in a second play"""
    def read():
        r = _keep().report()
        check(r == TOLD.get('homes'), 'the homes after a new start: ' + r)
    _saved([(4.0, read), (4.4, lambda: os.path.isfile(_file()) and os.remove(_file()))])


TOLD = {}


def night():
    """the city while she sleeps: a night, an afternoon, and one that a blow ends early. What is shown races, the clock is set on once, and
    afterwards the world is as fast as before and the view is hers. Pictures night_a.., night_b..; needs no furniture"""
    sleep = lambda: p.sub(unreal.DHSleepSubsystem)
    sky = lambda: p.sub(unreal.DHSkySubsystem)
    fast = lambda: unreal.GameplayStatics.get_global_time_dilation(p.world())
    N = {}

    def go_to_bed(hour, hours):
        def f():
            sky().set_hour(hour)
            N['to'] = (hour + hours) % 24
            check(sleep().sleep(hours), 'asleep at %.2f for %.2f hours' % (hour, hours))
        return f

    def told():
        v = p.pc().get_view_target()
        say('%s | the sky shows %.2f, night %.2f, %.0f times as fast, seen from %s, %.0f ms' % (sleep().report(), sky().get_hour(), sky().get_night(), fast(), v.get_class().get_name() if v else None, 1000 * unreal.GameplayStatics.get_world_delta_seconds(p.world()) / max(fast(), .01)))

    def awake(ends=True):
        def f():
            d = (sky().get_hour() - N['to'] + 12) % 24 - 12
            check(not sleep().is_asleep() and abs(fast() - 1) < .01 and p.pc().get_view_target() == p.me() and -.02 < d < .13, 'awake, %.2f hours from what was asked: %s, %.0f times as fast' % (d, sleep().report(), fast()))
        return f

    def shown(tag, at, secs):
        return [(at + k, f) for k in range(secs) for f in (told, p.shot('night_%s%02d' % (tag, k)))]
    s = [(2.6, go_to_bed(21.5, 9.25))] + shown('a', 4.4, 13) + [(21.5, p.shot('night_a_up')), (22.0, awake())]
    s += [(23.0, go_to_bed(14.0, 6.0))] + shown('b', 24.8, 11) + [(40.5, awake())]
    s += [(41.5, go_to_bed(22.0, 8.0)), (46.0, told), (46.2, lambda: unreal.GameplayStatics.apply_damage(p.me(), 5., None, None, None)), (47.4, awake()), (47.6, p.shot('night_c'))]
    go(s)
