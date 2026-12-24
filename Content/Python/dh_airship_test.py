"""Plays the mission aboard the Imperial airship, piece by piece. Never with the person's saved game: dh_play begins with dh.Save 0, and write()/read()
use a file of their own.

    import dh_airship_test as t
    t.board()        # the paper on the guild's board: taken, on the map, the station stands there, she comes near
    t.states()       # every state set up by itself, with a picture and the words on the screen
    t.stow()         # into the hold, the ship casts off by itself, over the mountains
    t.theft()        # lock, plans, she goes into the shaft, the two officers, black, back in the shaft, the ship has turned
    t.dawdle()       # the same, but she stays standing: she must not be stuck
    t.escape()       # two minutes: calls, search, landing at the old place, her machine comes to the roof
    t.last()         # in the machine, the machines of the station beaten, the ship flies away, the mission is over and paid
    t.seen()         # seen at the ramp: alarm, more men, doors locked, and still not lost
    t.fall()         # she dies aboard: back to the last checkpoint
    t.robbed()       # she falls right after the theft: the plans are back in the safe, and she can take them again, once
    t.write('Climb'), then t.read('Climb')      # saved and taken up again; for each state that keeps
    t.cost()         # how long a frame takes in the station, in the hold, in the hall of the machines, on the roof
Pictures: Saved/Screenshots/WindowsEditor/am_*.png"""
import json
import unreal
import dh_play as p
import dh_interact_test as i
from dh_watch_test import say, go
from dh_interact_test import check

PLAN = json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Content/DragonsHeaven/Data/airship.json', encoding='utf-8'))
PLACE = {q['id']: q for q in PLAN['places']}
V = unreal.Vector
N = {}


def tale():
    return p.sub(unreal.DHStorySubsystem)


def am():
    return p.sub(unreal.DHAirshipMission)


def jobs():
    return p.sub(unreal.DHMissionSubsystem)


def locks():
    return p.sub(unreal.DHLockSubsystem)


def vents():
    return p.sub(unreal.DHVentSubsystem)


def fight():
    return p.sub(unreal.DHMechBattle)


def hush():
    return p.sub(unreal.DHStealthSubsystem)


def ship():
    return unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHAirship)


def station():
    return unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHStation)


def now():
    return str(tale().state())


def told(what=''):
    say('%s | %s | %s' % (what, tale().report(), am().report()))


def st(*want):
    return lambda: check(now() in want, 'state %s, wanted %s: %s | %s' % (now(), '/'.join(want), tale().report(), am().report()))


def has(*facts):
    return lambda: check(all(tale().has(f) for f in facts), 'said: %s' % ', '.join('%s %s' % (f, tale().has(f)) for f in facts))


def at(state):
    return lambda: check(am().test_at(state), 'set up at ' + state)


def put(name):
    """to a place of the ship, by its name in the plan"""
    q = PLACE[name]
    return lambda: am().test_put(V(*q['at'][:3]), q.get('yaw', 0), False)


def to(x, y, z, yaw=0, there=False):
    return lambda: am().test_put(V(x, y, z), yaw, there)


def line():
    return str(am().second()) if hasattr(am(), 'second') else '(not to be read before the fifteenth build)'


def words():
    say('on the screen: %s' % line())


def safe(on=True):
    """nobody hurts her, and nobody sees her where that is not what is tried"""
    def f():
        v = p.me().get_component_by_class(unreal.DHVitalsComponent)
        if v:
            v.set_editor_property('max_health', 1.0e6 if on else 100.0)
            v.set_editor_property('health', 1.0e6 if on else 100.0)
    return f


def skip(secs):
    return lambda: p.cmd('dh.Ship skip %s' % secs)


# ------------------------------------------------------------------ the first part
def board():
    def take():
        check(jobs().take('DragonFire'), 'taken: ' + jobs().report())

    def where():
        a = jobs().where_now()
        s = station()
        check(s is not None and ship() is not None, 'ship and station stand there')
        if s:
            b = s.get_actor_location()
            check(abs(a.x - b.x) + abs(a.y - b.y) < 9000, 'the mark is at the station: %.0f %.0f, %.0f %.0f' % (a.x / 100, a.y / 100, b.x / 100, b.y / 100))
    go([(2.4, take), (3.4, st('Travel')), (3.6, where), (3.8, has('StationReady', 'ShipDocked')), (4.2, p.shot('am_board')), (4.6, to(0, 268, 0, -90, True)), (9.0, st('Infiltrate')), (9.2, words), (9.4, p.shot('am_station')),
        (10.0, jobs_give_up), (13.0, lambda: check(str(tale().story()) == 'None', 'given up: ' + tale().report())), (13.4, lambda: check(jobs().take('DragonFire'), 'taken again')), (15.0, st('Travel', 'Infiltrate'))])


def jobs_give_up():
    jobs().give_up()


ALL = ['Infiltrate', 'Stowed', 'Climb', 'Lock', 'Plans', 'Escape', 'Roof']


def states(which=ALL):
    s, t = [], 2.4
    for n in which:
        s += [(t, at(n)), (t + .4, safe()), (t + 5.0, lambda n=n: told(n)), (t + 5.1, words), (t + 5.2, p.shot('am_' + n.lower())), (t + 6.0, lambda n=n: check(now() == n or n in ('Lock', 'Plans', 'Roof'), 'still %s after six seconds: %s' % (n, now())))]
        t += 7.0
    go(s)


def stow():
    def cast():
        check(ship().is_flying(), 'casts off by herself: ' + am().report())
    go([(2.4, at('Infiltrate')), (2.8, safe()), (5.0, st('Infiltrate')), (5.4, put('hold.start')), (7.0, st('Stowed')), (7.2, has('Aboard')), (7.4, p.shot('am_hold')), (15.0, words), (19.0, cast), (24.0, p.shot('am_casts')), (44.0, lambda: told('up')),
        (45.0, p.shot('am_up')), (60.0, st('Climb')), (60.2, has('Airborne')), (60.4, p.shot('am_climb')), (62.0, lambda: check(p.me() and ship().holds(i.feet()), 'she is aboard, not left behind'))])
stow.long = 260


def idle():
    """seconds since somebody really touched a key or the mouse of this machine"""
    import ctypes
    class I(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint), ('time', ctypes.c_uint)]
    i_ = I(8, 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(i_))
    return ((ctypes.windll.kernel32.GetTickCount() - i_.time) & 0xffffffff) / 1000.0


def still():
    """nobody touches a key: does the floor carry her, or does she run by herself while the ship climbs?"""
    def where():
        a, m = p.me(), p.me().get_component_by_class(unreal.CharacterMovementComponent)
        q, v, k = ship().get_actor_transform().inverse_transform_location(i.feet()), a.get_velocity(), m.get_current_acceleration()
        b = unreal.Pawn.get_movement_base_actor(a)
        say('in the ship %.2f %.2f %.2f m, speed %.0f %.0f %.0f, wants %.0f %.0f, stands on %s, %s, last real key %.0f s ago' % (q.x / 100, q.y / 100, q.z / 100, v.x, v.y, v.z, k.x, k.y, b.get_name() if b else '?', str(m.movement_mode), idle()))
        N.setdefault('q', q)
        N['now'] = q
        def k_(n):
            q_ = unreal.Key()
            q_.import_text(n)
            return q_
        w = a.get_last_movement_input_vector()
        say('   input %.2f %.2f, down [%s], sticks %s' % (w.x, w.y, ' '.join(n for n in ('W', 'A', 'S', 'D', 'Up', 'Down', 'Left', 'Right', 'SpaceBar', 'LeftShift', 'C') if p.pc().is_input_key_down(k_(n))),
            ' '.join('%.2f' % p.pc().get_input_analog_key_state(k_(n)) for n in ('Gamepad_LeftX', 'Gamepad_LeftY', 'Gamepad_RightX', 'Gamepad_RightY'))))
    def held_still():
        d = (N['now'] - N.pop('q')).length()
        check(d < 60, 'carried along by the floor: %.0f cm off after half a minute' % d)
    go([(2.4, at('Stowed')), (2.8, safe())] + [(6.0 + k * 1.5, where) for k in range(24)] + [(42.2, held_still), (42.6, p.shot('am_still'))])


# ------------------------------------------------------------------ the theft
def plans(tag='', hide=True):
    def hand():
        locks().test_hand(1.0)

    def opened():
        check(locks().is_open('ship.archive'), 'the lock is open: ' + locks().report())

    def took():
        check(tale().has('PlansTaken'), 'the plans are hers: ' + am().report())
    s = [(2.4, at('Lock')), (2.6, to(-19.3, 0, 38, 180)), (2.8, safe()), (3.2, hand), (5.0, st('Lock')), (5.4, p.shot('am_lock' + tag)), (6.0, i.press('F')), (9.0, p.shot('am_pins' + tag)), (24.0, opened), (24.4, put('archive.plans')), (26.0, p.shot('am_archive' + tag)), (26.4, st('Plans')),
         (26.8, i.press('F')), (29.0, took), (29.4, st('Discovery')), (30.0, p.shot('am_steps' + tag)), (30.2, lambda: told('steps'))]
    if hide:
        s += [(32.0, lambda: check(vents().put_in('v.archive', 1), 'into the shaft')), (35.0, lambda: check(vents().is_inside(), 'in the shaft: ' + vents().report()))]
    return s


def scene(t, tag=''):
    """the officers: pictures every four seconds, until it is dark and light again"""
    s = [(t + 4.0 * k, p.shot('am_scene%s%d' % (tag, k))) for k in range(8)]

    def after():
        check(now() == 'Escape', 'after the scene: %s | %s' % (tale().report(), am().report()))
        check(vents().is_inside() and str(vents().where()) == 'v.archive', 'she is still in the shaft: ' + vents().report())
        check(p.me() is not None and p.pc().get_view_target() == p.me(), 'the picture is hers again')
        x = ship().seconds_to_landing()
        check(70 < x < 122, '%.0f seconds to the landing' % x)
    return s + [(t + 36.0, after), (t + 36.2, p.shot('am_shaft' + tag)), (t + 36.4, words), (t + 37.0, i.press('F')), (t + 42.0, lambda: told('out of the shaft')), (t + 42.2, p.shot('am_out' + tag))]


def theft():
    go(plans() + scene(36.0))


def dawdle():
    """she does not hide: after a while it grows dark and she is in the shaft all the same"""
    go(plans('_d', False) + scene(44.0, '_d'))


# ------------------------------------------------------------------ the way out and the end
def escape():
    def clock(least, most):
        return lambda: check(least < ship().seconds_to_landing() < most, '%.1f seconds to the landing: %s' % (ship().seconds_to_landing(), line()))

    def home():
        d = (ship().get_actor_location() - N['at']).length() if 'at' in N else -1
        check(not ship().is_flying() and d < 100, 'lands where she stood: %.0f cm off, %s' % (d, am().report()))

    def stood():
        N['at'] = ship().get_actor_location()
    go([(2.4, at('Infiltrate')), (4.0, stood), (4.4, at('Escape')), (4.8, safe()), (8.0, st('Escape')), (8.2, clock(80, 122)), (8.6, i.press('F')), (13.0, p.shot('am_escape')), (20.0, lambda: told('they search')), (20.4, skip(40)), (23.0, clock(25, 80)), (23.4, p.shot('am_escape_low')),
        (24.0, to(-44, 6, 72, 180)), (27.0, has('OnRoof')), (27.4, skip(30)), (30.0, p.shot('am_landing')), (75.0, has('Landed')), (75.4, home), (76.0, p.shot('am_landed')), (77.0, st('Roof', 'Board')), (100.0, has('MechThere')), (100.4, p.shot('am_machine')), (101.0, st('Board')), (101.2, words)])
escape.long = 300


def last():
    def seat():
        m = fight().get_extraction()
        check(m is not None and fight().is_extraction_there(), 'her machine stands on the roof: ' + fight().report())
        if m:
            p.me().set_actor_location(m.get_actor_location() + V(260, 0, 40), False, True)

    def climb():
        if not isinstance(p.me(), unreal.DHMech):
            say('F did not do it, so she is set in: %s' % p.sub(unreal.DHMechSubsystem).climb_in())

    def strike(k):
        def f():
            for m in list(fight().get_machines()):
                if m and m.health.health > 0:
                    unreal.GameplayStatics.apply_damage(m, m.health.max_health * k, p.pc(), p.me(), unreal.DamageType)
            say('struck: ' + fight().report())
        return f

    def paid():
        check(str(tale().story()) == 'None', 'the story is over: ' + tale().report())
        say('the guild: ' + jobs().report())
        gi = unreal.GameplayStatics.get_game_instance(p.world())
        b = next((o for o in unreal.ObjectIterator(unreal.DHPlayerProgress) if o.get_outer() == gi), None)
        check(b is not None and b.count('DragonPlans') == 1, 'the plans are among her things')
    def off():
        """down from the ship in her machine, onto the yard: before that it does not cast off"""
        say('she waits for her: %s' % am().report()[:300])
        me = p.me()
        me.set_actor_location(unreal.MathLibrary.transform_location(station().get_actor_transform(), V(0, 26000, 1500)), False, True)
    go([(2.4, at('Roof')), (2.8, safe()), (6.0, lambda: told('roof')), (30.0, seat), (31.0, p.shot('am_board_machine')), (31.4, i.press('F')), (36.0, climb), (40.0, st('LastFight')), (40.4, p.shot('am_last')), (41.0, words), (52.0, p.shot('am_last2')), (54.0, strike(.6)), (58.0, strike(2.)),
        (60.0, strike(2.)), (66.0, strike(2.)), (72.0, strike(2.)), (78.0, strike(2.)), (84.0, has('BattleWon')), (86.0, p.shot('am_away')), (100.0, off), (108.0, lambda: told('she is off')), (116.0, p.shot('am_away2')), (130.0, lambda: told('away')), (150.0, p.shot('am_away3')), (190.0, paid), (190.4, p.shot('am_over'))])
last.long = 330


# ------------------------------------------------------------------ what may go wrong for her
def seen():
    """in front of the guards at the ramp, in the light"""
    def loud():
        say('zones: %s' % hush().report())

    def sent():
        c = station().get_component_by_class(unreal.DHShipCrew)
        check('AtStation' and tale().has('AtStation') and now() == 'Infiltrate', 'seen, and still not lost: %s | %s | %s' % (now(), c.report(), am().report()))
    go([(2.4, at('Infiltrate')), (2.8, safe()), (3.6, to(0, 210, 0, -90, True)), (6.0, loud), (6.2, p.shot('am_seen')), (12.0, loud), (12.2, p.shot('am_alarm')), (22.0, loud), (22.2, sent), (22.6, p.shot('am_more')), (23.0, words), (24.0, to(60, 60, 0, 0, True)), (60.0, loud), (60.2, lambda: told('a minute later'))])


def fall():
    def die():
        safe(False)()
        unreal.GameplayStatics.apply_damage(p.me(), 9999, None, None, unreal.DamageType)

    def back():
        check(p.me().get_component_by_class(unreal.DHVitalsComponent).is_alive() and ship().holds(i.feet()), 'alive and aboard: %s' % tale().report())
    go([(2.4, at('Climb')), (6.0, st('Climb')), (6.4, put('anteroom.lock')), (9.0, die), (11.0, p.shot('am_fallen')), (16.0, back), (16.2, st('Climb', 'Lock')), (16.4, p.shot('am_again')), (17.0, lambda: told('again'))])


def held():
    gi = unreal.GameplayStatics.get_game_instance(p.world())
    b = next((o for o in unreal.ObjectIterator(unreal.DHPlayerProgress) if o.get_outer() == gi), None)
    return b.count('DragonPlans') if b else -1


def robbed():
    def die():
        safe(False)()
        unreal.GameplayStatics.apply_damage(p.me(), 9999, None, None, unreal.DamageType)
    s = [q for q in plans('_r', False)] + [(29.6, lambda: check(held() == 1, 'plans with her: %d' % held())), (30.6, die), (40.0, lambda: told('after the fall')), (40.2, st('Lock', 'Climb')),
         (40.4, lambda: check(held() == 0, 'back in the safe: %d' % held())), (41.0, safe()), (41.4, lambda: locks().test_hand(1.0)), (42.0, put('anteroom.lock')), (44.0, i.press('F')), (62.0, put('archive.plans')), (64.0, i.press('F')),
         (67.0, lambda: check(held() == 1, 'taken again, once: %d' % held())), (67.4, st('Discovery', 'Escape')), (67.6, lambda: told('again'))]
    go(s)


def write(state='Climb', place=None):
    def note():
        tale().note()
        N['at'] = ship().to_ship(i.feet()) if hasattr(ship(), 'to_ship') else i.feet()
        N['left'] = ship().seconds_to_landing()
        told('written')
    s = [(3.0, at(state)), (3.4, safe())]
    if place:
        s += [(6.0, put(place))]
    i._saved(s + [(9.0, st(state)), (9.4, note), (9.6, p.shot('am_write_' + state.lower())), (14.0, lambda: told(state))])


def read(state='Climb'):
    def again():
        check(ship() is not None and station() is not None, 'ship and station are there again')
        if state not in ('Travel', 'Infiltrate'):
            check(ship().holds(i.feet()) or isinstance(p.me(), unreal.DHMech), 'she is aboard: %s' % am().report())
        if state == 'Escape':
            x = ship().seconds_to_landing()
            check(5 < x < 122, '%.0f seconds to the landing, %.0f when it was written' % (x, N.get('left', -1)))
    i._saved([(6.0, st(state)), (6.4, again), (6.6, p.shot('am_read_' + state.lower())), (7.0, words), (12.0, lambda: told(state)), (12.4, st(state, 'Stowed', 'Climb'))])


# ------------------------------------------------------------------ the missions page of the F6 menu
def bench():
    """by key: F6, E for the page, S to a line, D to change it, Enter; then over a running mission, out of a mech, off a bench, over a guild job"""
    from dh_watch_test import press

    def keys(t, names, gap=.35):
        return [(t + gap * n, press(k)) for n, k in enumerate(names)]

    def shut(on=False):
        return lambda: check(p.bench().is_menu_open() == on, 'menu open: %s' % p.bench().is_menu_open())

    def on(job='DragonFire'):
        return lambda: check(job in jobs().report() if job else str(tale().story()) == 'None', 'job: ' + jobs().report()[:160])

    def start(state, job='DragonFire'):
        return lambda: check(jobs().start_at(job, state), 'started at ' + state)

    def aboard(want=True):
        return lambda: check(ship() is not None and ship().holds(i.feet()) == want, 'aboard: %s' % am().report()[:200])
    go(keys(2.4, ['F6']) + [(3.0, p.shot('am_f6_combat')), (3.2, shut(True))] + keys(3.6, ['E']) + [(4.4, p.shot('am_f6_missions'))] + keys(5.0, ['S', 'S', 'Enter'])
        + [(7.6, shut()), (7.8, on()), (8.0, st('Travel')), (8.4, p.shot('am_f6_begun'))]
        # at the station, over the one that is running
        + keys(9.0, ['F6', 'E', 'S', 'D', 'S', 'Enter']) + [(15.0, shut()), (15.2, st('Infiltrate')), (15.4, on()), (15.6, safe()), (15.65, lambda: check(p.me().get_component_by_class(unreal.DHVitalsComponent).is_alive(), 'unharmed: %s | %s' % (hush().report()[:200], i.feet()))), (16.0, p.shot('am_f6_station'))]
        # out of a mech, into the air
        + [(17.0, p.board(1)), (20.0, lambda: check(isinstance(p.me(), unreal.DHMech), 'she sits in the machine')), (20.4, start('Climb')), (24.0, st('Climb')), (24.2, aboard()), (24.4, lambda: check(isinstance(p.me(), unreal.DHAvocet), 'on foot again')), (24.6, p.shot('am_f6_air'))]
        # aboard already: the same again, and the escape
        + [(25.0, start('Escape')), (29.0, lambda: told('escape')), (29.2, st('Escape')), (29.4, aboard()), (30.0, p.shot('am_f6_escape'))]
        # the end of it by key, then over a job of the guild
        + keys(33.0, ['F6', 'E', 'S', 'S', 'S', 'Enter', 'F6']) + [(37.0, on(None)), (37.2, lambda: check(held() == 0, 'no plans left with her: %d' % held())), (37.4, shut()), (38.0, lambda: check(jobs().take('Loiterers'), 'a job of the guild')),
           (38.4, start('Lock')), (39.4, st('Lock')),
           (40.0, start('Stowed')), (44.0, st('Stowed')), (44.2, on()), (44.4, aboard()), (45.0, p.shot('am_f6_hold')), (46.0, start('Roof')), (50.0, st('Roof', 'Board')), (50.2, lambda: check(ship().to_ship(i.feet()).z > 7000 if hasattr(ship(), 'to_ship') else not vents().is_inside(), 'on the roof: %s' % vents().report())), (52.0, p.shot('am_f6_roof'))])


# ------------------------------------------------------------------ what it costs
SPOTS = [('station', (0, 190, 0, -90, True)), ('yard', (40, 60, 0, 90, True)), ('hold', (66, -6, 5, 0)), ('engine', (-40, -22, 5, 160)), ('mess', (-26, -24, 20, 40)), ('research', (-8, 0, 38, 90)), ('roof', (-70, 0, 72, 0))]


def cost():
    def begin(n):
        def f():
            N[n] = (p.R['t'], p.R['frames'])
        return f

    def end(n):
        def f():
            a, b = N[n]
            say('cost %s: %.1f ms a frame, %s' % (n, 1000 * (p.R['t'] - a) / max(p.R['frames'] - b, 1), am().report()))
        return f
    s, t = [(2.4, at('Infiltrate')), (2.8, safe())], 5.0
    for n, q in SPOTS:
        s += [(t, to(*q)), (t + 4.0, begin(n)), (t + 9.0, end(n)), (t + 9.1, p.shot('am_cost_' + n))]
        t += 10.0
    go(s)


def load(rooms=('mess', 'research')):
    """what a full room costs: every line leaves one thing out, and what it saves is what that thing costs"""
    men = lambda: [m for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if m]

    def think(on, parts):
        def f():
            for m in men():
                m.set_actor_tick_enabled(on)
                for c in m.get_components_by_class(unreal.ActorComponent) if parts else ():
                    c.set_component_tick_enabled(on)
        return f
    flag = lambda k, v: lambda: p.cmd('%s %s' % (k, v))
    half = unreal.SystemLibrary.get_console_variable_float_value('r.ScreenPercentage')
    rows = [('all', None, None), ('people not drawn', flag('ShowFlag.SkeletalMeshes', 0), flag('ShowFlag.SkeletalMeshes', 2)), ('people without thoughts', think(False, False), think(True, False)),
            ('people wholly still', think(False, True), think(True, True)), ('no shadows', flag('ShowFlag.DynamicShadows', 0), flag('ShowFlag.DynamicShadows', 2)),
            ('half the pixels each way', flag('r.ScreenPercentage', 50), flag('r.ScreenPercentage', half)), ('all again', None, None)]
    got = {}

    def begin():
        got['a'] = (p.R['t'], p.R['frames'])

    def end(room, name, off):
        def f():
            a, b = got['a']
            say('load %s: %5.1f ms  %s, %d people' % (room, 1000 * (p.R['t'] - a) / max(p.R['frames'] - b, 1), name, len(men())))
            off and off()
        return f
    s, t = [(2.4, at('Climb')), (2.8, safe())], 4.0
    for r in rooms:
        s += [(t, to(*dict(SPOTS)[r]))]
        t += 8.0
        for name, on, off in rows:
            s += ([(t, on)] if on else []) + [(t + 1.2, begin), (t + 3.7, end(r, name, off))]
            t += 4.0
    go(s)
load.long = 130


def parts(room='research'):
    """which part of the people costs the time: one kind of component after the other stands still; in between everything runs, against drift"""
    men = lambda: [m for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter) if m]
    S = {'all': []}

    def kinds():
        K = {}
        for m in men():
            for c in m.get_components_by_class(unreal.ActorComponent):
                if c.is_component_tick_enabled():
                    K.setdefault(c.get_class().get_name(), []).append(c)
        S['k'] = sorted(K.items(), key=lambda q: -len(q[1]))
        say('ticking: ' + ', '.join('%s %d' % (n, len(c)) for n, c in S['k']))

    def step(i):
        def f():
            t, n = p.R['t'], p.R['frames']
            if i:
                say_ = 1000 * (t - S['t']) / max(n - S['n'], 1)
                if i % 2:
                    S['all'].append(say_)
                elif i // 2 - 1 < len(S['k']):
                    S.setdefault('out', []).append((S['k'][i // 2 - 1][0], len(S['k'][i // 2 - 1][1]), say_, S['all'][-1]))
                    for c in S['k'][i // 2 - 1][1]:
                        if unreal.SystemLibrary.is_valid(c):
                            c.set_component_tick_enabled(True)
            if i % 2 and i // 2 < len(S['k']):
                for c in S['k'][i // 2][1]:
                    if unreal.SystemLibrary.is_valid(c):
                        c.set_component_tick_enabled(False)
        return f

    def mark():
        S['t'], S['n'] = p.R['t'], p.R['frames']

    def out():
        for n, k, ms, al in sorted(S.get('out', ()), key=lambda q: q[2] - q[3]):
            say('part %-34s %2d of them: %5.1f ms without, %5.1f with, saves %5.1f' % (n, k, ms, al, al - ms))
        say('the crew: ' + str(ship().get_component_by_class(unreal.DHShipCrew).report()))
    s = [(2.4, at('Climb')), (2.8, safe()), (4.0, to(*dict(SPOTS)[room])), (14.0, kinds), (14.2, step(0))]
    t = 14.2
    for i in range(1, 27):
        s += [(t + .5, mark), (t + 2.2, step(i))]
        t += 2.2
    go(s + [(t + .5, out)])
parts.long = 100


KEEPS = ['Infiltrate', 'Climb', 'Escape']
TESTS = [board, states, stow, theft, dawdle, escape, last, seen, fall, robbed] + [f for k in KEEPS for f in ((lambda k=k: write(k)), (lambda k=k: read(k)))] + [cost]
