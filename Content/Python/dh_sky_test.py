"""Play tests of the hours of the day, the lamps, the people's hours and the storm.
    import dh_sky_test as t; t.day('square')   t.day('desert')   t.people()   t.storm()"""
import unreal
import dh_play as p
import dh_watch_test as w

say = w.say
V = unreal.Vector
sky = lambda: p.sub(unreal.DHSkySubsystem)
crowd = lambda: p.sub(unreal.DHCrowdSubsystem)
# where she stands and which way she looks (yaw, pitch); up is over the ground
SPOTS = dict(
    square=((129600, -9800), (30, 2), 400),
    street=((104000, 6500), (-25, 2), 400),
    bazaar=((123800, 14800), (0, 0), 400),
    roofs=((104000, 3000), (0, -7), 4500),
    desert=((60000, 3000), (0, 3), 400),
)
CITY = unreal.load_asset("/Game/DragonsHeaven/City/DA_DH_City")
NODES = ("square", "street", "bazaar")
HOURS = (0.5, 5.3, 6.4, 7.5, 12, 17.0, 17.8, 18.5, 20.5)


def stand(name):
    def f():
        (x, y), (yaw, pitch), up = SPOTS[name] if isinstance(name, str) else (name, (0, 0), 400)
        if name in NODES:                                           # on a street or a square of the city: the walking net knows how high it is
            n = min(CITY.nodes, key=lambda q: (q.x - x) ** 2 + (q.y - y) ** 2)
            p.me().set_actor_location(V(n.x, n.y, n.z + 100), False, True)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
            return p.pc().set_view_target_with_blend(p.me())
        hit = unreal.SystemLibrary.line_trace_single(p.world(), V(x, y, 30000), V(x, y, -30000), unreal.TraceTypeQuery.ECC_VISIBILITY, True, [p.me()], unreal.DrawDebugTrace.NONE, True)
        z = hit.to_tuple()[4].z if hit else 0
        p.me().set_actor_location(V(x, y, z + (120 if up < 1000 else 100)), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
        if up > 1000:
            c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
            c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_actor_location_and_rotation(V(x, y, z + up), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False, True)
            c.camera_component.set_editor_property('constrain_aspect_ratio', False)
            c.camera_component.set_editor_property('field_of_view', 70)
            p.pc().set_view_target_with_blend(c)
        else:
            p.pc().set_view_target_with_blend(p.me())
    return f


def rep():
    say(sky().report())
    say(crowd().report()[:230])


def day(spot='square', hours=HOURS, each=3.2, turn=None):
    """the same place at every hour"""
    steps, t = [(0.5, lambda: p.cmd('dh.DaySpeed 0')), (1, stand(spot)), (4, stand(spot))], 5.0
    if turn is not None:
        steps += [(4.2, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=turn[1], yaw=turn[0])))]
    for h in hours:
        steps += [(t, (lambda h: lambda: p.cmd('dh.Hour %s' % h))(h)), (t + each - 0.6, rep), (t + each - 0.3, p.pic('sky_%s_%02d%02d' % (spot, int(h), int(h * 60) % 60)))]
        t += each + 0.6
    steps += [(t, lambda: p.cmd('dh.DaySpeed 1')), (t + 0.5, lambda: say('over'))]
    w.go(steps)


def fps(spot='square', hours=(12, 21), secs=6.0):
    """what the night costs: frames per second by day and by night, nothing else going on"""
    steps, t = [(0.5, lambda: p.cmd('dh.DaySpeed 0')), (1, stand(spot)), (4, stand(spot))], 5.0
    S = {}

    def begin(h):
        return lambda: S.update(t=p.R['t'], n=p.R['frames'], h=h)

    def end():
        say('%s at %.1f: %.1f fps' % (spot, S['h'], (p.R['frames'] - S['n']) / max(p.R['t'] - S['t'], .01)))
    for h in hours:
        steps += [(t, (lambda h: lambda: p.cmd('dh.Hour %s' % h))(h)), (t + 3, begin(h)), (t + 3 + secs, end)]
        t += 3.5 + secs
    w.go(steps + [(t + 0.5, lambda: p.cmd('dh.DaySpeed 1'))])


def storm(spot='desert', hour=11):
    """a storm comes, stands and goes"""
    w.go([(0.5, lambda: p.cmd('dh.DaySpeed 0')), (0.6, lambda: p.cmd('dh.Hour %s' % hour)), (1, stand(spot)), (3, stand(spot)), (4, p.pic('storm_0')), (5, lambda: p.cmd('dh.Storm 1')), (8, rep),
          (20, p.pic('storm_1')), (20.4, rep), (35, p.pic('storm_2')), (47, rep), (48, p.pic('storm_3')), (49, lambda: say(p.sub(unreal.DHCityAmbience).report())),
          (50, lambda: p.cmd('dh.Storm 0')), (62, p.pic('storm_4')), (63, rep)])


def people():
    """who is about at every hour; then an hour goes by for real, seven times as fast"""
    steps, t = [(0.5, lambda: p.cmd('dh.DaySpeed 0')), (1, stand('square')), (4, stand('square'))], 5.0
    for h in (4, 7, 9, 13, 18, 20, 23, 2):
        steps += [(t, (lambda h: lambda: p.cmd('dh.Hour %s' % h))(h)), (t + 2.5, rep)]
        t += 3.2
    steps += [(t, lambda: p.cmd('dh.Hour 18.6')), (t + 1, rep), (t + 1.2, lambda: p.cmd('dh.DaySpeed 8')), (t + 15, rep), (t + 30, rep), (t + 45, rep), (t + 45.5, lambda: p.cmd('dh.DaySpeed 1'))]
    w.go(steps)


def looks(spot, hour, views, name='look'):
    """one hour, several directions: (yaw, pitch)"""
    steps, t = [(0.5, lambda: p.cmd('dh.DaySpeed 0')), (0.6, lambda: p.cmd('dh.Hour %s' % hour)), (1, stand(spot)), (3.5, stand(spot))], 5.0
    for i, (yaw, pitch) in enumerate(views):
        steps += [(t, (lambda a, b: lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=b, yaw=a)))(yaw, pitch)), (t + 1.6, p.pic('%s_%d' % (name, i)))]
        t += 2.2
    w.go(steps + [(t, rep), (t + 0.2, lambda: p.cmd('dh.DaySpeed 1'))])


def beam(kind='mech', hour=22):
    """the light a machine carries by night"""
    import dh_stage3_test as m
    if kind != 'mech':
        return m.drive(kind, hour)
    s = [(3, m.there()), (3.4, p.board(4))]
    s += [(0.5, lambda: p.cmd('dh.DaySpeed 0')), (0.6, lambda: p.cmd('dh.Hour %s' % hour)), (8.5, p.pic('beam_%s_0' % kind)), (9, p.key('W', 3.0)), (11, p.pic('beam_%s_1' % kind)), (12, p.shot('beam_%s' % kind)), (12.5, lambda: say(p.state(p.me()))), (13, lambda: p.cmd('dh.DaySpeed 1'))]
    w.go(sorted(s, key=lambda x: x[0]))
