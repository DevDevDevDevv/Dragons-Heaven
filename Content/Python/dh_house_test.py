"""Play tests of the houses the city was given when it grew: pictures from places given in each house's own measure, and walks into them on the keys.

    import dh_house_test as t;  t.look(t.VIEWS)      t.enter('guild')"""
import json
import math
import os
import unreal
import dh_play as p
from dh_watch_test import say, press, go

CX, CY = 1400.0, 30.0
#        name, house, which one, eye, aim (metres, the front is at -y), lens
VIEWS = [('h_guild', 'guild', 0, (12, -38, 2.4), (0, -8, 9), 70), ('h_guild_in', 'guild', 0, (-3, -11, 2.1), (5, 6, 2.2), 78), ('h_guild_board', 'guild', 0, (3, -1, 2.0), (17, 1, 2.0), 70), ('h_guild_up', 'guild', 0, (-15, -7, 7.4), (3, 6, 3), 78),
         ('h_research', 'research', 0, (14, -36, 2.4), (0, -6, 7), 70), ('h_research_in', 'research', 0, (-2, -9, 2.1), (6, 4, 1.8), 78), ('h_research_bay', 'research', 0, (4, 6, 2.2), (15, -4, 2.2), 78), ('h_research_lab', 'research', 0, (-5, -4, 2.1), (-14, 4, 2.0), 78),
         ('h_lookout', 'lookout', 0, (24, -26, 3), (0, 0, 5), 70), ('h_lookout_up', 'lookout', 0, (8, -8, 10.4), (-40, 40, 4), 80),
         ('h_stack_a', 'stack_a', 0, (30, -46, 2.2), (0, 0, 18), 80), ('h_stack_b', 'stack_b', 0, (26, -40, 2.2), (0, 0, 18), 80), ('h_stack_c', 'stack_c', 0, (30, -40, 2.2), (0, 0, 18), 80),
         ('h_spire_a', 'spire_a', 0, (22, -34, 2.2), (0, 0, 20), 80), ('h_spire_b', 'spire_b', 0, (22, -34, 2.2), (0, 0, 18), 80), ('h_twins', 'twins', 0, (24, -32, 2.2), (0, 0, 16), 80),
         ('h_walk_0', 'highwalk', 0, (30, -14, 2.4), (0, 0, 5), 75), ('h_walk_1', 'highwalk', 1, (30, -14, 2.4), (0, 0, 5), 75), ('h_walk_2', 'highwalk', 2, (30, -9, 2.4), (0, 0, 5), 75), ('h_sky', 'guild', 0, (0, -60, 70), (0, -400, 10), 75)]


def houses(m):
    f = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'ArtCollection/Environment/City/city_plan.json')
    return [b for b in json.load(open(f))['buildings'] if b['m'] == m]


def at(b, q):
    a = math.radians(b['yaw'])
    c, s = math.cos(a), math.sin(a)
    return unreal.Vector((CX + b['x'] + q[0] * c - q[1] * s) * 100, (CY + b['y'] + q[0] * s + q[1] * c) * 100, (b['z'] + q[2]) * 100)


def eye(b, frm, to, fov):
    """the free camera at a place of a house; she stands right there too, so that the people about are drawn in full"""
    def f():
        p.view(dist=100, fov=fov)()
        p.R['follow'] = None
        a, t = at(b, frm), at(b, to)
        c = p.R['eye']
        c.set_actor_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, t), False, True)
        m = p.me()
        m.set_actor_location(a + (a - t).normal() * 60 + unreal.Vector(0, 0, 30), False, True)
        m.character_movement.disable_movement()
        m.set_actor_hidden_in_game(True)
    return f


def look(views, gap=2.6):
    s, t = [], 2.8
    for n, m, k, frm, to, fov in views:
        s += [(t, eye(houses(m)[k], frm, to, fov)), (t + gap - .3, p.shot(n))]
        t += gap
    go(s)


ROUTES = [('guild', 0, (0, -26, 1.2), [(0, -17.2), (0, -7.4), (-5, -8.2), (-10.9, -8.4), (-10.95, -1), (-10.9, 9), (0, 9.6), (10.8, 9), (10.8, 0)]),
          ('research', 0, (-5.3, -24, 1.2), [(-5.3, -17), (-5.3, -6), (-5.3, -1.4), (-.7, -4.2), (3.5, -4.4), (-5.3, -5), (-11, -1)]),
          ('lookout', 0, (-16, -6.6, 1.2), [(-12, -6.6), (-3, -6.6), (-1, -4), (-6.6, -1.6), (-6.6, 8), (-3, 8), (6, 4)]),
          ('highwalk', 0, (-29, 0, 1.2), [(-24, 0), (-14, 0), (-4, 1.6), (4, 1.6), (14, 0), (26, 0)])]


def walk(routes=ROUTES, speed=4.2, name='in', every=2.0):
    """she walks through houses on her own feet: each route is (house, which, start, points) in the house's own measure; tells where she got stuck"""
    H = {'i': 0, 'since': 0.0, 'r': 0, 'n': 0}
    J = [(houses(m)[k], m, start, way) for m, k, start, way in routes]

    def begin():
        b, m, start, way = J[H['r']]
        a, q = at(b, start), at(b, way[0] + (0,))
        p.me().set_actor_location_and_rotation(a, unreal.Rotator(0, 0, unreal.MathLibrary.find_look_at_rotation(a, q).yaw), False, True)
        H.update(i=0, since=p.R['t'] + .5)

    def step(dt):
        if not p.world() or H['r'] >= len(J):
            return unreal.unregister_slate_post_tick_callback(H['h'])
        b, m, start, way = J[H['r']]
        if p.R['t'] < H['since']:
            return
        w, l = at(b, way[H['i']] + (0,)), p.me().get_actor_location()
        d = unreal.Vector(w.x - l.x, w.y - l.y, 0)
        there, late = d.length() < 55, p.R['t'] - H['since'] > 7
        if there or late:
            say('%s point %d %s %s, feet %.2f m up' % (m, H['i'], way[H['i']], 'reached' if there else 'NOT REACHED, %.1f m off' % (d.length() / 100), l.z / 100 - .9 - b['z']))
            p.shot('%s_%s_%d' % (name, m, H['i']))()
            if late:
                p.me().set_actor_location(at(b, way[H['i']] + (l.z / 100 - b['z'] + .3,)), False, True)
            H['i'] += 1
            H['since'] = p.R['t']
            if H['i'] >= len(way):
                H['r'] += 1
                if H['r'] < len(J):
                    begin()
                return
        p.pc().set_control_rotation(unreal.Rotator(0, -8, unreal.MathLibrary.find_look_at_rotation(l, w).yaw))
        p.me().add_movement_input(d.normal(), 1.0, True)
    total = 6 + sum(sum(math.dist(x, y) for x, y in zip([s[:2]] + list(w), w)) / speed + 1.5 for _, _, s, w in routes)

    def tick():
        H['h'] = unreal.register_slate_post_tick_callback(step)
    go([(2.6, begin), (2.8, tick), (total + 14, lambda: say('%d of %d routes' % (H['r'], len(J))))])
