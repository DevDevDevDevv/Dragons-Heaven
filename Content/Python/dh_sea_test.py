"""The ocean in play: seen from the airship and from her windows, in every state, at every hour, at every quality, and what it costs.

    import dh_ship_test as s, dh_sea_test as o
    s.begin()         # in a call of its own; then wait until the play has started
    o.first()         # the quickest look: every state from the bridge, a window, the outside and straight down (about a minute)
    o.hours()         # a moderate sea from dawn to night
    o.seam()          # the last seconds of the real flight, the cloud, the first of the simulated one; and the water flows from calm to storm before the window
    o.views()         # out of every room that has windows, from the middle of the room and close to the pane
    o.quality()       # Water at Simple, Full and Fine with the frame rate of each; the person's own choice is put back
    o.presets()       # the four presets of the graphics menu with the frame rate of each, over a rough sea
    s.see()           # what the last one wrote down
Pictures: Saved/Pics/sea_*.png. dh.Sea prints what the sea does into the log."""
import unreal
import dh_play as p
import dh_ship_test as s

WINDOW, BRIDGE, BACK = s.WINDOW, s.BRIDGE, s.BACK
DOWN = s.eye(40, 100, 60, 60, -50, 70)
ROOF = s.eye(-55, -4, 73.7, 78, -9, 75)
LOW = s.eye(150, -260, -250, 160, 3, 65)
K = {}


def at_sea():
    """out over the water without the long flight"""
    return [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour 10')), (.2, s.cmd('dh.Ship come')), (2, s.put(-55, -4, 72, 40)), (8, s.cmd('dh.Ship off')), (8.5, s.cmd('dh.Ship skip 100'))]


def say():
    p.cmd('dh.Sea')
    p.cmd('dh.Ship')


def _look(t, name, views, gap=2.6):
    st = []
    for n, e in views:
        st += [(t, e), (t + gap - .3, p.pic('sea_%s_%s' % (name, n)))]
        t += gap
    return st, t


ALL = [('window', WINDOW), ('bridge', BRIDGE), ('back', BACK), ('down', DOWN)]


def first(states=('calm', 'moderate', 'rough', 'storm'), views=ALL):
    st, t = at_sea(), 16.
    for k in states:
        st += [(t, s.cmd('dh.Sea %s 0' % k)), (t, WINDOW)]
        a, t = _look(t + (9. if k == 'storm' else 4.), k, views)
        st += a + [(t, say)]
    p.run(st, watch=s.where, every=2.0)


def hours(state='moderate', at=(6.2, 8, 12, 17.6, 18.6, 23)):
    st, t = at_sea() + [(9, s.cmd('dh.Sea %s 0' % state))], 14.
    for h in at:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        a, t = _look(t + 2., 'h%s' % str(h).replace('.', '_'), [('window', WINDOW), ('back', BACK)])
        st += a
    p.run(st + [(t, say)], watch=s.where, every=2.0)


def seam():
    st = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour 10')), (.2, s.cmd('dh.Ship come')), (2, s.put(-55, -4, 72, 40)), (8, s.cmd('dh.Ship off')), (8.5, s.cmd('dh.Ship skip 74')), (9, WINDOW)]
    st += [(10 + i * 1.5, p.pic('sea_seam_%02d' % i)) for i in range(18)]
    st += [(38, s.cmd('dh.Sea storm 20')), (38, BACK)] + [(40 + i * 3, p.pic('sea_flow_%d' % i)) for i in range(8)]
    p.run(st + [(64, say)], watch=s.where, every=.5)


def views(state='moderate', only=None):
    """she stands in every room that has windows, and looks out: from the middle of the room, and close to the pane. The rooms hang in the ship only where she is"""
    import json, os
    plan = json.load(open(os.path.join(unreal.Paths.project_content_dir(), 'DragonsHeaven', 'Data', 'airship.json'), encoding='utf-8'))
    st, t = at_sea() + [(9, s.cmd('dh.Sea %s 0' % state))], 14.
    for r in plan['rooms']:
        W = r.get('windows')
        if not W or (only and r['id'] not in only):
            continue
        w = W[len(W) // 2]
        x, y, z = w['at']
        dx, dy = {'x+': (1, 0), 'x-': (-1, 0), 'y+': (0, 1), 'y-': (0, -1)}.get(w['face'], (0, 0))
        yaw = {'x+': 0, 'x-': 180, 'y+': 90, 'y-': -90}.get(w['face'], 0)
        flat = dx or dy
        a = (x - dx * 5, y - dy * 5, r['z']) if flat else (x - 4, y, r['z'])
        st += [(t, s.put(*a, yaw, -4))]
        st += [(t + 4., s.eye(x - dx * 5.2, y - dy * 5.2, r['z'] + 1.8, yaw, -2, 75) if flat else s.eye(x - 3, y, z + 3, 0, -55, 75)), (t + 5.6, p.pic('sea_v_%s_room' % r['id']))]
        st += [(t + 5.8, s.eye(x - dx * .9, y - dy * .9, max(z + w['h'] / 2, r['z'] + 1.6), yaw, -9, 80) if flat else s.eye(x, y, z + 1.6, 0, -88, 80)), (t + 7.2, p.pic('sea_v_%s_pane' % r['id']))]
        t += 7.6
    p.run(st + [(t, say)], watch=s.where, every=2.0)


def _gfx():
    return unreal.GameplayStatics.get_game_instance(p.world()).get_subsystem(unreal.DHGraphicsSubsystem) if hasattr(unreal.GameplayStatics.get_game_instance(p.world()), 'get_subsystem') else next(o for o in unreal.ObjectIterator(unreal.DHGraphicsSubsystem) if o.get_outer() == unreal.GameplayStatics.get_game_instance(p.world()))


def _pace(name, secs=5.):
    """frames of so many seconds"""
    def a():
        K['n'], K['f'] = name, p.R['frames']
        K['t'] = unreal.SystemLibrary.get_platform_time_seconds() if hasattr(unreal.SystemLibrary, 'get_platform_time_seconds') else unreal.GameplayStatics.get_real_time_seconds(p.world())

    def b():
        n = unreal.SystemLibrary.get_platform_time_seconds() if hasattr(unreal.SystemLibrary, 'get_platform_time_seconds') else unreal.GameplayStatics.get_real_time_seconds(p.world())
        p.LOG.append('PACE %-22s %.1f fps' % (name, (p.R['frames'] - K['f']) / max(n - K['t'], .01)))
    return a, b, secs


def _paced(t, name, view):
    a, b, secs = _pace(name)
    return [(t, view), (t + 2, a), (t + 2 + secs, b), (t + 2.2 + secs, p.pic('sea_' + name))], t + 3.4 + secs


def quality():
    import dh_gfx_test as g
    keep = {}
    st, t = at_sea() + [(9, s.cmd('dh.Sea rough 0')), (9.1, lambda: keep.update(Water=g.gfx().get_option('Water')))], 16.
    st += [(t, s.cmd('dh.Sea down'))]
    a, t = _paced(t + .5, 'q_none', BACK)
    st += a + [(t, s.cmd('dh.Sea up'))]
    for i, n in enumerate(('simple', 'full', 'fine')):
        st += [(t, (lambda i: lambda: g.gfx().set_option('Water', i))(i))]
        for v, e in (('back', BACK), ('window', WINDOW)):
            a, t = _paced(t + .8, 'q_%s_%s' % (n, v), e)
            st += a
    p.run(st + [(t, lambda: g.gfx().set_option('Water', keep['Water'])), (t + .2, say)], watch=s.where, every=5.0)


def presets():
    import dh_gfx_test as g
    st, t = at_sea() + [(9, s.cmd('dh.Sea rough 0')), (9.1, g._keep)], 16.
    for i in range(4):
        st += [(t, (lambda i: lambda: g.gfx().apply_preset(i))(i))]
        for v, e in (('back', BACK), ('window', WINDOW)):
            a, t = _paced(t + 3., 'p%d_%s' % (i, v), e)
            st += a
    p.run(st + [(t, g._back), (t + .5, say)], watch=s.where, every=5.0)


def storm():
    """the storm as it is on the way home: the lid of cloud, foam, islands, rain on the panes, and lightning if one falls into the pictures"""
    st = at_sea() + [(16, s.cmd('dh.Sea storm 0'))]
    t = 27.
    for i, e in enumerate((BACK, s.eye(-190, 130, 105, 40, -4, 80), LOW, WINDOW, BRIDGE, s.eye(105, 0, 48.6, 0, 6, 90))):
        st += [(t, e), (t + 2.4, p.pic('sea_storm2_%d' % i)), (t + 4, p.pic('sea_storm2_%d_b' % i))]
        t += 4.6
    p.run(st + [(t, say)], watch=s.where, every=2.0)


def moon(hours=(23, 4.2)):
    """the road of the moon on the water. The ship flies towards yaw -90, and at 23 the moon stands at -85, 41 degrees up: it is looked for ahead, never to the sides"""
    st, t = at_sea() + [(9, s.cmd('dh.Sea moderate 0'))], 14.
    ahead = [('bridge', BRIDGE), ('ahead', s.eye(170, 0, 60, 0, -18, 70)), ('side', s.eye(170, 60, 60, 60, -14, 70))]
    for h in hours:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        a, t = _look(t + 2., 'moon%d' % h, ahead)
        st += a
    p.run(st + [(t, say)], watch=s.where, every=2.0)


def line(moments=4):
    """the thin line across the white: the game stands still inside the cloud, and one thing after the other is taken away for one picture each"""
    G = unreal.GameplayStatics
    smc, prim = unreal.StaticMeshComponent, unreal.PrimitiveComponent

    def meshes(*names):
        return [c for a in G.get_all_actors_of_class(p.world(), unreal.Actor) for c in a.get_components_by_class(smc) if c.static_mesh and c.static_mesh.get_name().startswith(names)]

    def unseen(what):
        """hides what is seen of it, and gives back what puts it right again"""
        def f():
            K['undo'] = [c for c in what() if c.is_visible()]
            [c.set_visibility(False) for c in K['undo']]
            print('LINE hidden', len(K['undo']), sorted({c.static_mesh.get_name() for c in K['undo'] if isinstance(c, smc) and c.static_mesh})[:6])
        return f, lambda: [c.set_visibility(True) for c in K.pop('undo', [])]

    def unmarked(what):
        def f():
            K['undo'] = [c for c in what() if c.get_editor_property('render_custom_depth')]
            [c.set_render_custom_depth(False) for c in K['undo']]
            print('LINE unmarked', len(K['undo']))
        return f, lambda: [c.set_render_custom_depth(True) for c in K.pop('undo', [])]

    shell = lambda: [c for c in meshes('SM_DH_S_white') if c.is_visible()]
    ship = lambda: list(s.ship().get_components_by_class(prim))
    rest = lambda: [c for a in G.get_all_actors_of_class(p.world(), unreal.Actor) if a != s.ship() for c in a.get_components_by_class(prim) if c not in shell()]
    nothing = (lambda: None, lambda: None)
    tries = [('as_it_is', nothing), ('shell_unmarked', unmarked(shell)), ('ship_unmarked', unmarked(ship)), ('rest_unmarked', unmarked(rest)), ('no_sea', unseen(lambda: meshes('SM_DH_Sea'))),
             ('no_clouds', unseen(lambda: meshes('SM_DH_S_cloud', 'SM_DH_S_isle'))), ('no_ship', unseen(ship)), ('no_shell', unseen(shell)), ('no_pen', (s.cmd('ShowFlag.PostProcessMaterial 0'), s.cmd('ShowFlag.PostProcessMaterial 1')))]
    st = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour 10')), (.2, s.cmd('dh.Ship come')), (2, s.put(-55, -4, 72, 40)), (8, s.cmd('dh.Ship off')), (8.5, s.cmd('dh.Ship skip 74')), (9, WINDOW)]
    t = 19.7
    for k in range(moments):
        st += [(t, lambda: G.set_game_paused(p.world(), True))]
        for n, (off, on) in tries:
            st += [(t + .1, off), (t + .55, p.pic('line_%d_%s' % (k, n))), (t + 1., on)]
            t += 1.1
        st += [(t, lambda: G.set_game_paused(p.world(), False))]
        t += 1.
    p.run(st + [(t, say)], watch=s.where, every=2.0)


def back(secs=122):
    """the whole way home at its real speed: storm, cloud, real flight, down on the same spot"""
    st, t = at_sea(), 16.
    st += [(t, lambda: p.LOG.append('started from her place %.2f %.2f %.2f' % s.aboard())), (t + .1, s.cmd('dh.Ship back %d' % secs))]
    for i in range(1, secs // 6):
        e = (BACK, WINDOW, BRIDGE)[i % 3]
        st += [(t + i * 6 - 2, e), (t + i * 6, p.pic('sea_home_%02d' % i))]
    st += [(t + secs + 3, s.mine), (t + secs + 5, p.pic('sea_home_landed')), (t + secs + 5, lambda: p.LOG.append('landed, her place %.2f %.2f %.2f' % s.aboard())), (t + secs + 5.2, say)]
    p.run(st, watch=s.where, every=1.0)


def scene():
    """the scene in the archive with the two nearest men"""
    st = [(0, s.cmd('dh.Ship come')), (.4, s.cmd('dh.Aboard ship')), (2, s.put(-35, 13, 38, -90)), (10, s.mine), (11, s.cmd('dh.ShipScene'))]
    p.run(st + [(12.5 + i * 3, p.pic('sea_scene_%02d' % i)) for i in range(14)], watch=s.where, every=5.0)


def station():
    """what a frame costs at the station and on the roof while the ship stands there"""
    st, t = [(0, s.cmd('dh.DaySpeed 0')), (.1, s.cmd('dh.Hour 10')), (.2, s.cmd('dh.Ship come'))], 9.
    for n, e in (('station', s.eye(230, -210, 6, 137, 6, 60)), ('ramp', s.eye(190, -46, 4, 160, 5, 60)), ('far', s.eye(900, -1100, 30, 129, 2, 40))):
        a, t = _paced(t, 'st_' + n, e)
        st += a
    p.run(st, watch=s.where, every=5.0)


def tests():
    """for the combined run, only what the mission needs (dev, 24 December): each in a play of its own; storm(), station() and presets() are for by hand"""
    import dh_chain
    out = []
    for f, secs in ((seam, 200), (lambda: views('storm', ('hold', 'promenade', 'command')), 200), (back, 300), (scene, 200)):
        t = dh_chain.inside(f)
        t.long = secs
        out.append(t)
    return out
