"""The Imperial airship in play: the look, the whole flight with both changes from real to simulated and back, the landing, and the leaving.

    import dh_ship_test as s
    s.outside()       # at the station: pictures from the ground and from afar
    s.out()           # takeoff, over the mountains, into the clouds, over the sea; seen from the roof, from a window and from outside
    s.home()          # turned round, back through the clouds, down to the dock
    s.away()          # for good
    s.ride()          # walking, jumping and shooting on the roof in both ways of flying: how far she drifts against the deck
    s.see()           # what the last one wrote down
Pictures go to Saved/Pics/ship_*.png. dh.Ship prints what the ship does into the log."""
import math
import unreal
import dh_play as p

E = {}


def ship():
    return unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHAirship)


def v(x, y, z):
    return unreal.Vector(x * 100, y * 100, z * 100)


def there(x, y, z):
    """metres in the ship, in the world"""
    return unreal.MathLibrary.transform_location(ship().get_actor_transform(), v(x, y, z))


def aboard():
    """where she is in the ship, metres"""
    q = unreal.MathLibrary.inverse_transform_location(ship().get_actor_transform(), p.me().get_actor_location())
    return q.x / 100, q.y / 100, q.z / 100


def put(x, y, z, yaw=0., pitch=-4.):
    """sets her down in the ship and turns the view"""
    def f():
        y0 = ship().get_actor_rotation().yaw
        p.me().set_actor_location_and_rotation(there(x, y, z + 1.0), unreal.Rotator(roll=0, pitch=0, yaw=y0 + yaw), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=y0 + yaw))
    return f


def eye(x, y, z, yaw, pitch=0., fov=75., fixed=True):
    """a camera at a place of the ship; fixed: it flies along"""
    def f():
        c = E.get('cam')
        if not c or E.get('world') != p.world():
            c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
            c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            E['cam'], E['world'] = c, p.world()
        c.detach_from_actor(unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD, unreal.DetachmentRule.KEEP_WORLD)
        c.set_actor_location_and_rotation(there(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=ship().get_actor_rotation().yaw + yaw), False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        if fixed:
            k = unreal.AttachmentRule.KEEP_WORLD
            c.attach_to_actor(ship(), '', k, k, k, False)
        p.pc().set_view_target_with_blend(c)
    return f


def mine():
    p.pc().set_view_target_with_blend(p.me())


def cmd(c):
    return lambda: p.cmd(c)


def say():
    p.cmd('dh.Ship')


def begin():
    p.throttle(False)
    p.begin()


# eyes: a window of the officers' side, the stern gallery, the dome, over the shoulder on the roof, outside
WINDOW = eye(24, 84, 40.4, 90, -3)
BRIDGE = eye(105, 0, 48.6, 0, -4)
BACK = eye(-190, 130, 105, -34, -12, 60)
AHEAD = eye(300, 170, 40, -150, 2, 60)


def outside():
    cmd('dh.Ship come')()
    base = 6
    views = [('station', (230, -210, 6, 137, 6, 60)), ('ramp', (190, -46, 4, 160, 5, 60)), ('side', (20, -330, 60, 90, -4, 60)), ('far', (900, -1100, 30, 129, 2, 40)), ('from_city', (-1900, 300, 25, -9, 2, 30)), ('above', (-120, 150, 190, -45, -38, 60))]
    st = [(1, put(-55, -4, 72))]
    for i, (n, a) in enumerate(views):
        st += [(base + i * 5, eye(*a)), (base + i * 5 + 3.5, p.pic('ship_' + n))]
    p.run(st + [(base + len(views) * 5, say)])


def out():
    """a hundred and thirty seconds: the course is known, so each picture has its moment"""
    st = [(0, cmd('dh.Ship come')), (2, put(-55, -4, 72, 40)), (6, say), (7, cmd('dh.Ship off'))]
    see = [(5, 'lift', AHEAD), (14, 'up', BACK), (24, 'leave_station', BACK), (32, 'plain', WINDOW), (44, 'rising', BRIDGE), (54, 'range', WINDOW), (62, 'range_out', BACK), (70, 'over_range', BRIDGE), (76, 'cloud1', WINDOW),
           (82, 'cloud2', WINDOW), (86, 'cloud3', BRIDGE), (90, 'white', WINDOW), (94, 'sea1', WINDOW), (100, 'sea2', BRIDGE), (108, 'sea3', BACK), (116, 'sea4', WINDOW)]
    for t, n, e in see:
        st += [(7 + t - 1.5, e), (7 + t, p.pic('ship_o_' + n)), (7 + t + .3, say)]
    p.run(st, watch=where, every=1.0)


def short():
    """what the paints look like, in a minute: the back of the ship, the sea on all sides, the white in the cloud"""
    st = [(0, cmd('dh.Ship come')), (2, put(-55, -4, 72, 40)), (3, eye(-120, 150, 190, -45, -38, 60)), (8, p.pic('ship_s_above')), (8.5, cmd('dh.Ship off')), (9, cmd('dh.Ship skip 80'))]
    see = [(2, 'in1', BRIDGE), (4, 'in2', BRIDGE), (6, 'in3', WINDOW), (9, 'out1', BRIDGE), (11, 'out2', BRIDGE), (17, 'sea_window', WINDOW), (20, 'sea_bridge', BRIDGE), (23, 'sea_back', BACK), (26, 'sea_down', eye(40, 100, 60, 60, -50, 70))]
    for t, n, e in see:
        st += [(10 + t - 1.5, e), (10 + t, p.pic('ship_s_' + n)), (10 + t + .2, say)]
    p.run(st, watch=where, every=1.0)


def home(secs=122):
    st = [(0, cmd('dh.Ship back %d' % secs)), (.5, say)]
    see = [(4, 'sea', WINDOW), (12, 'sea_ahead', BRIDGE), (24, 'cloud1', WINDOW), (secs - 90, 'white', WINDOW), (secs - 84, 'cloud2', BRIDGE), (secs - 76, 'range', WINDOW), (secs - 60, 'range2', BRIDGE), (secs - 45, 'desert', WINDOW),
           (secs - 30, 'station_far', BRIDGE), (secs - 16, 'coming', AHEAD), (secs - 7, 'down', AHEAD), (secs + 3, 'landed', AHEAD), (secs + 7, 'landed_window', WINDOW)]
    for t, n, e in sorted(see):
        st += [(max(t - 1.5, .6), e), (t, p.pic('ship_h_' + n)), (t + .3, say)]
    p.run(st, watch=where, every=1.0)


def away():
    p.run([(0, cmd('dh.Ship leave')), (.5, eye(-150, -210, 8, 50, 12, 65, False)), (6, p.pic('ship_a_1')), (14, p.pic('ship_a_2')), (24, p.pic('ship_a_3')), (40, p.pic('ship_a_4')), (60, p.pic('ship_a_5')), (62, say)], watch=where, every=1.0)


def where():
    s = ship()
    if not s:
        return 'no ship'
    a = s.get_actor_location()
    return '%s %s %.0f %.0f %.0f pace %.0f cover %.2f landing %.1f she %.2f %.2f %.2f' % (str(s.get_stage()).split('.')[-1].split(':')[0], 'sky' if s.is_parked() else 'ship', a.x / 100, a.y / 100, a.z / 100, s.get_pace() / 100, s.get_cover(), s.seconds_to_landing(), *aboard())


def ride():
    """the same steps while the ship really moves and while the sky does; her place in the ship must come out alike"""
    def legs(t, tag):
        return [(t, mine), (t, put(-68, 0, 72)), (t + 1, lambda: p.LOG.append(tag + ' stands %.2f %.2f %.2f' % aboard())), (t + 1, p.key('W', 2)), (t + 2, p.pic('ship_r_%s_walk' % tag)), (t + 4, lambda: p.LOG.append(tag + ' walked %.2f %.2f %.2f' % aboard())),
                (t + 4, p.key('SpaceBar')), (t + 5.5, lambda: p.LOG.append(tag + ' jumped %.2f %.2f %.2f' % aboard())), (t + 6, p.key('W+LeftShift', 2)), (t + 9, lambda: p.LOG.append(tag + ' ran %.2f %.2f %.2f' % aboard())), (t + 9, p.pic('ship_r_%s_end' % tag))]
    p.run([(0, cmd('dh.Ship come')), (2, put(-68, 0, 72)), (3, cmd('dh.Ship off')), (4, cmd('dh.Ship skip 66'))] + legs(6, 'real') + [(17, cmd('dh.Ship skip 40'))] + legs(19, 'sky'), watch=where, every=1.0)


def see():
    p.report()
