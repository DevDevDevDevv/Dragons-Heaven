"""The airship mission in one go, as somebody would play it: nothing is jumped over but the long ride to the station and the picking of pins.

    import dh_whole_test as w
    w.first()       # the paper taken, over the bridge aboard, she casts off by herself, half of the main way on foot; written down
    w.second()      # taken up again from there: the rest of the way, lock, plans, the scene, up to the roof while the clock runs, landing, her machine,
                    # the last fight, off the ship, the mission is over
Every step waits for what has to happen and names what did not. Uses the tests' own file for the saved game, never the person's.
Pictures: Saved/Screenshots/WindowsEditor/wh_*.png"""
import math
import os
import unreal
import dh_play as p
import dh_interact_test as i
import dh_airship_test as t
import dh_life as life
from dh_watch_test import say
from dh_interact_test import check

V = unreal.Vector
S = {}
ROUTE = {r['id']: r for r in t.PLAN['routes'] + t.PLAN['station']['routes']}


def way_of(name):
    return ROUTE[name].get('walk') or ROUTE[name]['points']


def drive(play, saved, longest):
    """runs a generator: it yields nothing for one frame, a number for so many seconds, or (what, test, seconds) to wait for something"""
    S.clear()
    S.update(wait=0.0, until=None, g=None, ok=True)

    def frame(dt):
        if not p.world() or not p.me():
            return
        try:
            if S['until']:
                what, test, left = S['until']
                if test():
                    say('ok %s, after %.0f s' % (what, S['took'])), S.update(until=None)
                else:
                    S['took'] += dt
                    S['until'] = (what, test, left - dt)
                    if left < dt:
                        check(False, '%s: not within %.0f s | %s | %s' % (what, S['took'], t.tale().report(), t.am().report()))
                        S['until'] = None
                        say('stopped there: what follows would only be wrong because of it')
                        over()
                return
            if S['wait'] > 0:
                S['wait'] -= dt
                return
            n = next(S['g'])
            if isinstance(n, tuple):
                S.update(until=n, took=0.0)
            elif n:
                S['wait'] = n
        except StopIteration:
            over()
        except Exception as e:
            check(False, 'broke off: %s' % str(e)[:300])
            over()

    def over():
        if S.get('h'):
            unreal.unregister_slate_post_tick_callback(S.pop('h'))
        p.cmd('slomo 1')
        p.R['steps'] = [q for q in p.R['steps'][p.R['i']:] if q[0] > longest]          # nothing left to wait for
        p.R['i'], p.R['steps'] = 0, [(0, f) for _, f in p.R['steps']]

    def begin():
        S['g'] = play()
        S['h'] = unreal.register_slate_post_tick_callback(frame)

    def late():
        if S.get('h'):
            unreal.unregister_slate_post_tick_callback(S.pop('h'))
            check(False, 'the whole took longer than %d s: %s' % (longest, t.tale().report()))
    saved([(2.4, begin), (longest, late), (longest + .1, lambda: None)])


def local(on):
    q = unreal.MathLibrary.inverse_transform_location(on.get_actor_transform(), p.me().get_actor_location())
    return q.x / 100, q.y / 100, q.z / 100 - .96


def far(on, *q):
    """to a place given in the ship's or the station's metres"""
    return unreal.MathLibrary.transform_location(on.get_actor_transform(), V(q[0] * 100, q[1] * 100, (q[2] if len(q) > 2 else 0) * 100))


def walk(on, points, name, stop=lambda: False, speed=620):
    """on foot along the points; at a ladder or lift she is set to its other end, and where she sticks past the place, which is told"""
    at, stuck, last, sticks, gone, secs = 1, 0.0, None, [], 0.0, 0.0
    life.begin()
    lifts = t.PLAN.get('lifts', ())
    n = p.R['t']
    while at < len(points) and not stop():
        x, y, z = local(on())
        b = (list(points[at]) + [z])[:3]
        if math.dist((x, y), b[:2]) < .55 and (len(points[at]) < 3 or abs(z - b[2]) < 1.2):
            at += 1
            continue
        a = (list(points[at - 1]) + [z])[:3]
        dt, n = p.R['t'] - n, p.R['t']
        secs += dt
        me = p.me()
        if math.dist(a[:2], b[:2]) < .3 and abs(a[2] - b[2]) > 1:
            if any(math.dist(b[:2], q['at']) < 1 for q in lifts) and at + 1 < len(points):
                at += 1
                b = (list(points[at]) + [b[2]])[:3]
            me.set_actor_location(far(on(), b[0], b[1], b[2] + 1.0), False, True)
            at, last = at + 1, None
            yield 1.2                                    # what a ladder takes at the least
            n = p.R['t']
            continue
        d = far(on(), *b) - me.get_actor_location()
        k = math.hypot(d.x, d.y) or 1
        me.add_movement_input(V(d.x / k, d.y / k, 0), 1.0, True)
        me.get_movement_component().set_editor_property('max_walk_speed', speed, unreal.PropertyAccessChangeNotifyMode.NEVER)
        r = p.pc().get_control_rotation()
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=r.yaw + max(-6, min(6, (math.degrees(math.atan2(d.y, d.x)) - r.yaw + 180) % 360 - 180))))
        if last:
            m = math.dist((x, y, z), last)
            gone += m
            stuck = stuck + dt if m < .012 else max(0.0, stuck - dt)
        last = (x, y, z)
        if stuck > 1.5:
            sticks.append('%.1f %.1f %.1f' % (x, y, z))
            try:
                q, w = me.get_actor_location(), V(d.x / k * 90, d.y / k * 90, 0)
                h = unreal.SystemLibrary.capsule_trace_single(p.world(), q, q + w, 30, 60, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [me], unreal.DrawDebugTrace.NONE, True)
                near = sorted(((m.get_actor_location() - q).length() / 100, str(m.unit), m.vitals.is_alive()) for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if m)[:3]
                x9 = h.to_tuple() if h else None
                say('   in her way: %s; nearest %s' % ([str(o.get_name()) for o in x9 if isinstance(o, unreal.Object)] if x9 else 'nothing the eye channel sees', near))
            except Exception as e:
                say('   in her way: not known, %s' % e)
            check(False, '%s: held up at %.1f %.1f %.1f, set past it (somebody in her way, or the way is shut?)' % (name, x, y, z))
            me.set_actor_location(far(on(), b[0], b[1], b[2] + 1.0), False, True)
            at, stuck, last = at + 1, 0.0, None
        yield
    life.tell(name + ', on foot without a shot back')
    life.end()
    say('way %s: %d of %d points, %.0f m in %.0f s%s' % (name, at, len(points), gone, secs, ', stuck at ' + ' / '.join(sticks) if sticks else ''))


def pic(name):
    p.shot('wh_' + name)()


def state(*want):
    return lambda: t.now() in want


def first():
    def play():
        check(t.jobs().take('DragonFire'), 'the paper is taken: ' + t.jobs().report()[:160])
        t.safe()()
        yield ('ship and station stand there', lambda: t.ship() and t.station() and t.now() == 'Travel', 10)
        w = ROUTE['cargo']['walk']
        t.to(w[0][0], w[0][1], 0, -90, True)()           # the ride through the desert is left out
        yield ('at the station', state('Infiltrate'), 12)
        pic('station')
        for n in walk(t.station, w, 'cargo'):
            yield n
        pic('bridge')
        q = next(k for k in t.PLAN['ways'] if k['id'] == 'bridge')
        for n in walk(t.ship, [q['out'], q['at'], [q['at'][0], -20, 5]], 'bridge', state('Stowed')):
            yield n
        yield ('aboard', lambda: t.tale().has('Aboard'), 4)
        t.put('hold.start')()
        pic('hold')
        yield ('the ship casts off by herself', lambda: t.ship().is_flying(), 60)
        yield ('in the air', state('Climb'), 90)
        pic('air')
        way = way_of('main')
        for n in walk(t.ship, way[:len(way) // 2], 'main, first half'):
            yield n
        check(t.ship().holds(i.feet()) and t.now() == 'Climb', 'half way up: %s' % t.am().report()[:200])
        pic('half')
        x = local(t.ship())
        t.N['half'] = x
        check(t.tale().note(), 'written down at %.0f %.0f %.0f' % x)
        yield 3.0
    os.path.isfile(i._file()) and os.remove(i._file())            # the tests' own file: she begins with nothing
    drive(play, i._saved, 420)
first.long = 480


def second():
    def play():
        yield ('taken up again', lambda: t.ship() and t.station() and t.now() == 'Climb', 12)
        yield 3.0
        x = local(t.ship())
        say('she stands at %.0f %.0f %.0f, written at %s' % (x + (str(t.N.get('half')),)))
        check(t.ship().holds(i.feet()), 'aboard after loading')
        if t.N.get('half'):
            check(math.dist(x, t.N['half']) < 3, 'she stands %.1f m from where it was written' % math.dist(x, t.N['half']))
        t.safe()()
        way = way_of('main')
        k = min(range(len(way)), key=lambda n: math.dist(x, way[n]))
        check(math.dist(x, way[k]) < 40, 'the way goes on %.0f m from where she stands' % math.dist(x, way[k]))
        t.to(*way[k])()
        yield .5
        for n in walk(t.ship, way[k:], 'main, the rest', state('Lock')):
            yield n
        yield ('before the archive', state('Lock'), 8)
        t.put('anteroom.lock')()
        yield 1.0
        t.locks().test_hand(1.0)
        # a hit makes her let go of the lock, as it would anybody: she kneels down again when it has passed
        tries, since = 0, 0.0
        while t.now() == 'Lock' and since < 80:
            if 'LOCK' not in str(p.me().get_component_by_class(unreal.DHSneakComponent).get_mode()).upper():
                i.press('F')()
                tries += 1
                say('before F: ' + str(p.me().get_component_by_class(unreal.DHSneakComponent).report())); say('kneels at the lock, health %.0f, %s' % (p.me().get_component_by_class(unreal.DHVitalsComponent).get_editor_property('health'), str(p.sub(unreal.DHCombatDirector).report(p.me()))))
            yield 2.0
            since += 2.0
        say('at the lock for %.0f s, knelt %d times' % (since, tries))
        yield ('the archive is open', state('Plans'), 5)
        pic('open')
        yield 1.5
        t.put('archive.plans')()
        yield 1.0
        # as long as somebody within 22 m hunts her she is told 'Not while they are after you.': whoever plays shakes them off, she waits and asks again
        asked, waits = 0, 0.0
        while t.now() == 'Plans' and waits < 150:
            i.press('F')()
            asked += 1
            yield 4.0
            waits += 4.0
        say('asked %d times for the plans, for %.0f s' % (asked, waits))
        yield ('the plans are hers', state('Discovery', 'Escape'), 8)
        yield ('the officers have gone and the ship turns', state('Escape'), 90)
        yield ('the picture is hers again', lambda: t.vents().is_inside(), 15)
        s = t.ship().seconds_to_landing()
        check(100 < s < 122, '%.0f s to the landing' % s)
        pic('shaft')
        # the grille before her is the locked archive's: nobody may get out there, and she looks along the shaft to the pantry
        x = local(t.ship())
        check(t.vents().is_barred('v.archive', 1), 'the grille of the archive is barred')
        i.press('F')()
        yield 1.5
        check(t.vents().is_inside(), 'F at the grille lets nobody into the locked archive')
        long = 0
        while local(t.ship())[0] > -42.4 and long < 30:
            p.key('W', .5)()
            long += 1
            yield .5
        y = local(t.ship())
        check(y[0] < -42.4, 'with W alone along the shaft in %.0f s, from %.1f to %.1f' % (long * .5, x[0], y[0]))
        i.press('F')()
        yield ('out of the shaft in the pantry', lambda: not t.vents().is_inside(), 10)
        way = way_of('escape')
        x = local(t.ship())
        k = min(range(len(way)), key=lambda n: math.dist(x, way[n]))
        for n in walk(t.ship, [list(x)] + way[k:], 'escape', lambda: t.tale().has('Landed'), 700):
            yield n
        check(t.tale().has('OnRoof'), 'on the roof with %.0f s left' % t.ship().seconds_to_landing())
        pic('roof')
        yield ('landed', lambda: t.tale().has('Landed'), 130)
        yield ('her machine stands there', state('Board'), 40)
        m = t.fight().get_extraction()
        check(m is not None, 'the machine: ' + t.fight().report()[:160])
        yield 2.0
        p.me().set_actor_location(m.get_actor_location() + V(260, 0, 40), False, True)
        yield .6
        i.press('F')()
        yield ('she sits in it, the fight begins', state('LastFight'), 12)
        yield 12.0
        pic('fight')
        S['down'] = 0
        while t.now() == 'LastFight' and S['down'] < 12:
            for q in list(t.fight().get_machines()):
                if q and q.health.health > 0:
                    unreal.GameplayStatics.apply_damage(q, q.health.max_health * 2, p.pc(), p.me(), unreal.DamageType)
            S['down'] += 1
            yield 5.0
        yield ('the fight is won', state('Away'), 5)
        yield 8.0
        pic('won')
        p.me().set_actor_location(far(t.station(), 0, 260, 15), False, True)
        yield ('the ship casts off', lambda: t.ship() is None or t.ship().is_flying(), 20)
        yield 6.0
        pic('leaves')
        yield ('the mission is over', lambda: str(t.tale().story()) == 'None', 80)
        say('the guild: ' + t.jobs().report()[:300])
        gi = unreal.GameplayStatics.get_game_instance(p.world())
        b = next((o for o in unreal.ObjectIterator(unreal.DHPlayerProgress) if o.get_outer() == gi), None)
        check(b is not None and b.count('DragonPlans') == 1, 'the plans are among her things, once')
        yield 4.0
        check(p.me() is not None and not t.vents().is_inside(), 'she can go on playing: %s' % p.state())
        pic('after')
        yield 1.0
    drive(play, i._saved, 640)
second.long = 720

def thresholds():
    """over the sill of every door that leads through the skin of a hull, there and back, and up the loading bridge"""
    def play():
        t.safe()()
        for q in t.PLAN['doors']:
            a, b = q['from'], q['to']
            ys = sorted((abs(a[1]), abs(b[1])))
            if not ys[0] < 34.5 < ys[1] or q.get('lock'):
                continue
            k = math.dist(a, b)
            u = [(b[n] - a[n]) / k for n in range(2)]
            A, B = [[c[0] + g * u[0] * 1.6, c[1] + g * u[1] * 1.6, c[2]] for c, g in ((a, -1), (b, 1))]
            for name, A, B in ((q['id'], A, B), (q['id'] + ' back', B, A)):
                t.to(A[0], A[1], A[2], math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])))()
                yield 1.2
                for n in walk(t.ship, [A, B], name, speed=420):
                    yield n
    drive(play, lambda s: t.go([(2.4, t.at('Climb'))] + [(q[0] + 2, q[1]) for q in s]), 200)
thresholds.long = 260


def bridge():
    """up the loading bridge into the ship, nobody helps her over the edge"""
    def play():
        t.safe()()
        q = next(k for k in t.PLAN['ways'] if k['id'] == 'bridge')
        t.to(q['at'][0], q['out'][1] + 40, 3.2, 90)()
        yield 1.0
        for n in walk(t.ship, [[q['at'][0], q['out'][1] + 40], [q['at'][0], q['at'][1] + 3, 5]], 'bridge', state('Stowed')):
            yield n
        yield ('aboard', lambda: t.tale().has('Aboard'), 4)
    drive(play, lambda s: t.go([(2.4, t.at('Infiltrate'))] + [(q[0] + 2, q[1]) for q in s]), 60)
bridge.long = 90


def loaded():
    """after first: taken up again in mid flight she stands where it was written"""
    def play():
        yield ('taken up again', lambda: t.ship() and t.station() and t.now() == 'Climb', 12)
        t.safe()()
        yield 3.0
        x = local(t.ship())
        check(math.dist(x, t.N['half']) < 3, 'she stands %.1f m from where it was written' % math.dist(x, t.N['half']))
        yield 1.0
    drive(play, i._saved, 30)
loaded.long = 60


TESTS = [first, second]
