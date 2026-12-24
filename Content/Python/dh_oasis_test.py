"""dh_oasis_test.py -- the five oases and the scrub of the desert, seen in the game (dh_oasis.py, dh_wild.py)

walk(ids)      stands at each shore, looks over the water, walks into it, looks from above
scrub(spots)   the open desert at a few places, near and far"""
import json
import math
import os
import unreal
import dh_play as p
from dh_watch_test import go, press, say

V = unreal.Vector
BOOK = os.path.join(unreal.SystemLibrary.get_project_content_directory(), 'DragonsHeaven', 'Data', 'oases.json')
WILD = {'far_dune': (-150000, 120000, 40), 'south_flat': (160000, 160000, -60), 'ridge': (60000, -190000, 200), 'near_city': (60000, 60000, 180)}


def check(ok, what):
    say(('ok ' if ok else 'WRONG ') + what)


def ground(x, y):
    h = unreal.SystemLibrary.line_trace_single(p.world(), V(x, y, 30000), V(x, y, -15000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p.me()], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h else None


def to(x, y, yaw, pitch=-4, up=0.):
    def f():
        a = p.me()
        m = a.get_component_by_class(unreal.CharacterMovementComponent)
        m.set_movement_mode(unreal.MovementMode.MOVE_FLYING)                 # the ground out there has to come up first
        m.stop_movement_immediately()
        z = ground(x, y)
        a.set_actor_location(V(x, y, (z if z is not None else 9000) + 98 + up), False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    return f


def land():
    p.me().get_component_by_class(unreal.CharacterMovementComponent).set_movement_mode(unreal.MovementMode.MOVE_WALKING)


def place():
    a = p.me().get_actor_location()
    return '(%.0f, %.0f, %.0f)' % (a.x, a.y, a.z)


def walk(ids=None, high=True):
    s, t = [], 3.0
    for o in json.load(open(BOOK, encoding='utf-8'))['oases']:
        if ids and o['id'] not in ids:
            continue
        x, y, z, n = o['at']['x'], o['at']['y'], o['at']['z'], o['id']
        sx, sy = o['stand']['x'], o['stand']['y']
        r = math.hypot(sx, sy)
        yaw = math.degrees(math.atan2(-sy, -sx))
        f = max(r + 500, o['radius'] * .8) / r
        s += [(t, to(x + sx * f, y + sy * f, yaw, 0, 400)), (t + 6.0, to(x + sx * f, y + sy * f, yaw)), (t + 6.3, land), (t + 8.0, p.shot('oasis_%s_far' % n)),
              (t + 8.4, to(x + sx, y + sy, yaw)), (t + 8.7, land), (t + 10.4, p.shot('oasis_%s_shore' % n)), (t + 10.8, p.look(by=70)), (t + 11.8, p.shot('oasis_%s_left' % n)), (t + 12.2, p.look(by=-140)), (t + 13.2, p.shot('oasis_%s_right' % n)),
              (t + 13.6, p.look(yaw=yaw)), (t + 13.8, p.key('W', 4.0)), (t + 17.2, lambda n=n, z=z: say('%s: walking in, she is at %s, the water at %.0f' % (n, place(), z))), (t + 17.3, p.shot('oasis_%s_in' % n))]
        t += 18.2
        if high:
            s += [(t, to(x + sx * 1.5, y + sy * 1.5, yaw, -32, 2600)), (t + 1.6, p.shot('oasis_%s_high' % n))]
            t += 2.2
    go(s)


def scrub(names=None):
    s, t = [], 3.0
    for n in (names or WILD):
        x, y, yaw = WILD[n]
        s += [(t, to(x, y, yaw, 0, 400)), (t + 6.0, to(x, y, yaw)), (t + 6.3, land), (t + 8.0, p.shot('wild_%s' % n)), (t + 8.4, p.look(by=120)), (t + 9.4, p.shot('wild_%s_b' % n)), (t + 9.8, to(x, y, yaw, -14, 1500)), (t + 11.2, p.shot('wild_%s_high' % n))]
        t += 11.8
    go(s)


def on_map():
    """the big map with the five waters named: whole land, then moved to each side"""
    s = [(3.0, press('N')), (5.0, p.shot('map_open'))] + [(5.2 + i * .25, press('E')) for i in range(8)] + [(8.0, p.shot('map_wide')), (8.4, press('Q')), (8.7, press('Q')), (9.0, press('A')), (9.3, press('A')), (10.0, p.shot('map_west')),
         (10.4, press('D')), (10.7, press('D')), (11.0, press('D')), (11.3, press('D')), (12.0, p.shot('map_east')), (12.4, press('Escape'))]
    go(s)


def speed(name='whale'):
    """how fast it runs at a water and in the open scrub"""
    C = {}
    o = next((q for q in json.load(open(BOOK, encoding='utf-8'))['oases'] if name in q['id'].lower() or name in q['name'].lower()), None) or json.load(open(BOOK, encoding='utf-8'))['oases'][0]
    x, y, sx, sy = o['at']['x'], o['at']['y'], o['stand']['x'], o['stand']['y']
    yaw = math.degrees(math.atan2(-sy, -sx))
    begin = lambda n: (lambda: C.update({n: (p.R['t'], unreal.SystemLibrary.get_frame_count())}))
    end = lambda n: (lambda: say('%s: %.1f frames a second' % (n, (unreal.SystemLibrary.get_frame_count() - C[n][1]) / max(p.R['t'] - C[n][0], .01))))
    wx, wy, wyaw = WILD['far_dune']
    go([(3.0, to(x + sx * 1.6, y + sy * 1.6, yaw, 0, 400)), (9.0, to(x + sx * 1.6, y + sy * 1.6, yaw)), (9.3, land), (12.0, begin('at the water')), (16.0, end('at the water')), (16.2, p.shot('oasis_speed')),
        (16.4, to(wx, wy, wyaw, 0, 400)), (22.4, to(wx, wy, wyaw)), (22.7, land), (25.0, begin('in the scrub')), (29.0, end('in the scrub'))])
