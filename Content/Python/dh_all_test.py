"""Everything together, in one sitting: import dh_all_test as a; a.go()
City by day, a gang by night, a mission, a storm over a camp, a big fight on foot and one in the Castellan, and back to the city.
For every part: frames per second, the worst frame, how much there is in the world. What is made must also go away again."""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_stage4_test as f
import dh_sky_test as t

V = unreal.Vector
S = {'h': None, 'd': [], 'name': None}
OPEN = V(52000, 9000, 1500)


def _tick(dt):
    if not p.world() or p.done():
        return off()
    if S['name']:
        S['d'].append(dt * 1000)


def off():
    if S['h']:
        unreal.unregister_slate_post_tick_callback(S['h'])
        S['h'] = None


def part(name):
    """ends the part before and begins this one"""
    def g():
        d = sorted(S['d'])
        if S['name'] and d:
            n = len(d)
            w.say('PART %-22s %5.1f fps  half under %4.0f ms  1 in 100 over %4.0f ms  worst %4.0f ms  over 100 ms: %d' % (S['name'], 1000. * n / sum(d), d[n // 2], d[int(n * .99)], d[-1], sum(x > 100 for x in d)))
        if not S['h']:
            S['h'] = unreal.register_slate_post_tick_callback(_tick)
        S.update(name=name, d=[])
    return g


def count(name):
    def g():
        k = lambda c: len(f.all_of(c))
        w.say('COUNT %-20s things %d, fighters %d, mechs %d, hover machines %d, memory %.0f MB' % (name, k(unreal.Actor), k(unreal.DHFighter), k(unreal.DHMech), k(unreal.DHHoverVehicle), mem()))
    return g


def mem():
    try:
        import ctypes
        from ctypes import wintypes as T

        class M(ctypes.Structure):
            _fields_ = [('cb', T.DWORD), ('pf', T.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak', 'ws', 'a', 'b', 'c', 'd', 'page', 'ppage')]
        m = M()
        m.cb = ctypes.sizeof(M)
        ctypes.windll.kernel32.GetCurrentProcess.restype = T.HANDLE
        ctypes.windll.psapi.GetProcessMemoryInfo(T.HANDLE(ctypes.windll.kernel32.GetCurrentProcess()), ctypes.byref(m), m.cb)
        return m.page / 1048576.
    except Exception:
        return -1.


def go():
    C, P = p.cmd, p.pic
    tests = lambda *g: lambda: [w.say(f.force().test(x, a, True)) for x, a in g]
    here = lambda: f.work().where_now()
    s = [(.5, lambda: C('dh.DaySpeed 0')), (.6, lambda: C('dh.Hour 12')), (1, t.stand('square')), (3, count('at the start')), (7, part('city, noon')), (15, part(None)), (15.1, P('a_noon')),
         # night in the city, a gang
         (15.5, lambda: C('dh.Hour 20.7')), (15.7, f.go_to(lambda: f.wild().where_is('KitchenRow'), 24., 500.)), (17.8, f.go_to(lambda: f.wild().where_is('KitchenRow'), 7., 300.)), (16.2, f.tough()), (18.5, part('gang at night')), (28, part(None)), (28.1, P('a_gang')), (28.2, f.her), (28.4, f.fell()), (29.5, count('gang struck down')),
         # a mission, in a storm
         (30, lambda: w.say('take: %s' % f.work().take('BurnTheCamp'))), (30.2, lambda: C('dh.Hour 14')), (30.4, lambda: C('dh.Storm 1')), (31, f.go_to(here, 300., 3000.)), (35, f.go_to(here, 30., 900.)), (36, f.tough(20000.)), (37.5, part('camp in a storm')), (50, part(None)), (50.1, P('a_storm')), (50.2, lambda: w.say(f.work().report())), (50.4, f.her),
         (50.6, f.fell()), (52, f.fell()), (54, f.fell()), (56, lambda: w.say(f.work().report())), (56.4, count('camp cleared')),
         # a big fight on foot at dusk: raiders and the army
         (57, lambda: C('dh.Storm 0')), (57.2, lambda: C('dh.Hour 17.8')), (57.4, f.go_to(OPEN, 0.)), (59.5, f.tough(20000.)), (60, tests(('RaiderHost', 40.), ('RaiderRiders', 70.), ('Garrison', 55.))), (62, part('big fight on foot')), (76, part(None)), (76.1, P('a_big')), (76.2, f.her), (76.3, count('in the big fight')), (76.6, f.fell()),
         # the Castellan by night against walkers, a tank and speeders
         (79, lambda: C('dh.Hour 22')), (79.2, p.board(4)), (82, tests(('WalkerPair', 120.), ('Armour', 140.), ('Scouts', 90.))), (84, part('machines at night')), (90, w.press('Q')), (98, part(None)), (98.1, P('a_mechs')), (98.2, p.note('mech')), (98.3, count('machines')), (98.6, f.fell()), (101, p.on_foot),
         # and home
         (104, lambda: C('dh.Hour 12')), (104.5, t.stand('square')), (106, t.stand('square')), (110, part('city, noon again')), (118, part(None)), (118.1, P('a_home')), (125, count('at the end')), (125.2, lambda: w.say('marks %s' % w.books()[0].get_marks())), (125.4, lambda: C('dh.DaySpeed 1')), (125.6, off)]
    w.go(s)


def wrecks():
    """machines struck down before her, then she looks the other way: what is left after a minute"""
    s = [(1.8, f.go_to(OPEN, 0.)), (3.8, f.tough(20000.)), (4.2, lambda: w.say(f.force().test('RaiderRiders', 60., False))), (4.4, lambda: w.say(f.force().test('Armour', 90., False))), (8, count('alive')), (8.5, f.fell()), (10, count('struck down'))]
    s += [(20 + i * 10, count('looking on, %d s' % (12 + i * 10))) for i in range(5)] + [(62, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=p.pc().get_control_rotation().yaw + 180))), (75, count('turned away'))]
    w.go(s)
