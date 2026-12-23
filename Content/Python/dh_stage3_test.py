"""Play tests of what hangs on the Castellan, of taking machines into service, and of the hover machines as hers and as enemies.
    import dh_stage3_test as t; t.parts()   t.tank()   t.speeder()   t.foe('tank')   t.foe('mech')"""
import unreal
import dh_play as p
import dh_watch_test as w
from dh_mech_test import there

say = w.say
P = lambda n: p.pic(n)
all_of = lambda c: list(unreal.GameplayStatics.get_all_actors_of_class(p.world(), c))
FIT = [('ArmourComposite', 'Armour'), ('LegsLong', 'Legs'), ('JetsRam', 'Thrusters'), ('ReactorDeep', 'Reactor'), ('CannonsLong', 'Cannons'), ('ForearmDrum', 'Forearms'), ('RocketsSeeker', 'Rockets'), ('SensorsLong', 'Sensors')]


def rich():
    """everything found out and built"""
    a, m, wd, s = w.books()
    wd.grant_research()
    for k in ('Notes', 'Plate', 'Alloy', 'Gear', 'Lens'):
        a.give(k, 400)
    a.earn(200000, 0)
    for _ in range(3):
        for r in ('Composite', 'Strider', 'RamJets', 'Rifling', 'DrumFeed', 'Seekers', 'Targeting', 'DeepCell', 'SpecialMount'):
            if wd.study(r):
                s.pass_time(5000)
    for part, _ in FIT:
        ok = m.build(part)
        s.pass_time(5000)
        if not m.has_part(part):
            say('%s not built: %s %s' % (part, ok, m.why_not_build(part)))


def mech():
    return next((a for a in all_of(unreal.DHMech) if 'Castellan' in a.get_name()), None)


def hung():
    m = mech()
    c = [x for x in m.get_components_by_class(unreal.StaticMeshComponent) if x.component_has_tag('Fitted')]
    say('hung: %d %s' % (len(c), sorted(x.static_mesh.get_name().replace('SM_DH_Fit_', '') for x in c)))


def parts():
    v = lambda yaw, d=3600, h=300, u=250: p.view(around=mech, yaw=yaw, dist=d, high=h, fov=40, up=u)

    def buy():
        a, m, _, _ = w.books()
        say('Breakwater: %s / %s' % (m.acquire('Breakwater'), m.why_not_acquire('Breakwater')))
        say('Tollkeeper early: %s / %s' % (m.acquire('Tollkeeper'), m.why_not_acquire('Tollkeeper')))
        a.note('BeatTollkeeper', 1)
        say('Tollkeeper after: %s, owned %s' % (m.acquire('Tollkeeper'), m.owns('Tollkeeper')))

    def fit(which, on=True):
        def f():
            m = w.books()[1]
            for q, s in which:
                if not m.fit('Castellan', q if on else ''):
                    say('%s: %s' % (q, m.why_not_fit('Castellan', q)))
            hung()
        return f
    s = [(3, there()), (3.2, rich), (3.4, buy), (4.5, lambda: say(p.sub(unreal.DHDeliverySubsystem).call('Castellan'))), (26, v(150)), (27, P('ft_bare_f')), (27.6, v(-35)), (28.4, P('ft_bare_b')), (29, fit(FIT)),
         (29.4, v(-35)), (30.4, P('ft_all_b')), (31, v(150)), (32, P('ft_all_f')), (32.6, v(90)), (33.6, P('ft_all_s')), (34, v(200, 2000, 100, 700)), (35, P('ft_all_top')),
         (35.4, lambda: mech().board(p.pc())), (37, p.key('W', 3)), (37.1, v(60)), (38, P('ft_walk1')), (38.6, P('ft_walk2')), (40.6, v(120)), (41, p.key('RightMouseButton', 4)), (43, P('ft_can1')), (44, P('ft_can2')),
         (45.6, p.key('LeftMouseButton', 2)), (46.4, P('ft_gun')), (48, p.view_off), (48.8, P('ft_own')), (49.2, p.note('end'))]
    w.go(s)


def car(kind):
    c = unreal.DHHoverTank if kind == 'tank' else unreal.DHSpeeder if hasattr(unreal, 'DHSpeeder') else unreal.DHHoverVehicle
    return next((a for a in all_of(c)), None)


def drive(kind, hour=None):
    """hers: sent for, boarded with the key, driven, fired, braked, left"""
    n = 'Breakwater' if kind == 'tank' else 'Whimbrel'
    mine = lambda: car(kind)
    v = lambda yaw, d=2200, h=250: p.view(around=mine, yaw=yaw, dist=d, high=h, fov=40, up=80)

    def ask():
        m = w.books()[1]
        if not m.owns(n):
            m.acquire(n)
        say(p.sub(unreal.DHDeliverySubsystem).call(n))

    def near():
        a = mine()
        o, e = a.get_actor_bounds(True)
        p.me().set_actor_location(a.get_actor_location() + a.get_actor_right_vector() * (e.y + 120) + unreal.Vector(0, 0, 150), False, True)
    st = lambda: say('%s  %s' % (p.state(mine()), 'pitch %.1f roll %.1f yaw %.0f' % tuple(getattr(mine().get_actor_rotation(), k) for k in ('pitch', 'roll', 'yaw'))) if mine() else 'none')
    s = [(3, there()), (3.2, rich), (3.6, ask), (22, near), (23, p.look_at(mine)), (23.4, P(kind + '_near')), (23.8, p.key('F')), (26, p.note('in')), (26.2, P(kind + '_own')),
         (27, p.key('W', 5)), (27.1, v(60)), (28, P(kind + '_go1')), (30, P(kind + '_go2')), (32.2, p.key('S', 1.5)), (32.7, P(kind + '_brake')), (34, p.key('W+D', 3)), (35.2, v(-30)), (35.6, P(kind + '_turn')),
         (37.4, p.key('W+LeftShift', 2.5)), (38.4, P(kind + '_boost')), (41, v(120)), (41.4, p.key('LeftMouseButton', 3)), (41.7, P(kind + '_fire1')), (42.1, P(kind + '_fire2')), (43.4, P(kind + '_fire3')),
         (45, p.key('RightMouseButton', 2)), (45.6, P(kind + '_second')), (47.4, p.view_off), (48, P(kind + '_own2')), (48.6, p.key('F')), (51, p.note('out')), (51.4, P(kind + '_out')), (52, p.note('end'))]
    if hour is not None:
        s = [(0.5, lambda: p.cmd("dh.DaySpeed 0")), (0.6, lambda: p.cmd("dh.Hour %s" % hour)), (26.4, p.shot(kind + "_night"))] + [x for x in s if x[0] < 32] + [(33, p.note("end"))]
    w.go([(24 + i * 1.0, st) for i in range(25)] + s if hour is None else s)


tank = lambda: drive('tank')
speeder = lambda: drive('speeder')


def foe(kind, secs=40):
    """she sits in the Castellan and holds her ground while one of them comes"""
    got = {}

    def come():
        b = p.bench()
        b.set_ai(True)
        got['a'] = b.spawn_mech(5, 1) if kind == 'mech' else b.spawn_vehicle(0 if kind == 'tank' else 1)

    def st():
        a = got.get('a')
        if not a or not unreal.SystemLibrary.is_valid(a):
            return say('gone')
        h = a.get_component_by_class(unreal.DHHealthComponent).get_editor_property('health')
        mine = p.me().get_component_by_class(unreal.DHHealthComponent)
        say('%s hp %.0f, %.0f m off; hers %.0f' % (p.state(a), h, (a.get_actor_location() - p.me().get_actor_location()).length() / 100, mine.get_editor_property('health') if mine else -1))
    v = lambda yaw: p.view(around=lambda: got['a'], yaw=yaw, dist=3200, high=350, fov=40, up=150)
    n = 'foe_' + kind
    s = [(3, there()), (3.4, p.board(4)), (5, come), (6, lambda: p.look_at(lambda: got['a'])()), (6.4, P(n + '_own0'))]
    s += [(7 + i, st) for i in range(secs)]
    s += [(t, f) for t, f in ((10, v(120)), (11, P(n + '1')), (14, P(n + '2')), (17, v(40)), (18, P(n + '3')), (21, P(n + '4')), (24, p.view_off), (24.4, lambda: p.look_at(lambda: got['a'])()), (25, P(n + '_own1')))]
    # then she shoots back
    s += [(26 + i, lambda: p.look_at(lambda: got['a'], 0)()) for i in range(secs - 20)]
    s += [(26.2 + i * 3, p.key('LeftMouseButton', 2.4)) for i in range((secs - 20) // 3)]
    s += [(34, P(n + '_own2')), (secs + 7.5, p.note('end'))]
    w.go(s)
