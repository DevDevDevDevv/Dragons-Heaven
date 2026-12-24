"""The rooms of the airship and her station in play, seen from the places where one comes in.

    import dh_inside_test as i, dh_chain
    dh_chain.go(i.TESTS)                                                   all seventy rooms in three parts, then the station: about eleven minutes
    dh_chain.go([dh_chain.inside(lambda: i.rooms(['hold', 'mess']))])      two pictures of each room, how long a frame takes there, how many lights
    dh_chain.go([dh_chain.inside(lambda: i.yard())])                       the station, laid out by hand as long as the game does not read ship_station.json
Pictures: Saved/Pics/in_<room>_<n>.png and st_<view>.png. Places: Saved/Team/ship_looks.json, written by ArtCollection/Tools/dh_ship/looks.py."""
import json
import math
import os
import unreal
import dh_chain
import dh_play as p
import dh_ship_test as s

BASE = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LOOKS = os.path.join(BASE, 'Saved', 'Team', 'ship_looks.json')
F = {}


def turn(a, b):
    d = [b[i] - a[i] for i in range(3)]
    return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))


def note(n):
    def f():
        F[n] = (p.R['t'], p.R['frames'])
    return f


def cost(n):
    def f():
        t, k = F[n]
        w = s.ship()
        lit = [c for c in w.get_components_by_class(unreal.PointLightComponent) if c.is_visible() and c.intensity > .01]
        p.LOG.append('%-14s %5.1f ms a frame, %d lights' % (n, 1000 * (p.R['t'] - t) / max(p.R['frames'] - k, 1), len(lit)))
    return f


def there(n):
    """does the drawn room hang there, or is it still the grey one"""
    def f():
        c = [q for q in s.ship().get_components_by_class(unreal.StaticMeshComponent) if q.static_mesh and q.static_mesh.get_name() == 'SM_DH_S_' + n]
        p.LOG.append(('ok ' if c and c[0].is_visible() else 'WRONG ') + n + ('' if c else ' is grey') + ('' if not c or c[0].is_visible() else ' is not seen'))
    return f


def rooms(ids, first=9.0):
    L = json.load(open(LOOKS))['ship']
    st, t = [(0, s.cmd('dh.Ship come')), (.4, s.cmd('dh.Aboard ship'))], first
    for n in ids:
        for j, (a, b) in enumerate(L[n]):
            yaw, pitch = turn(a, b)
            st += [(t, s.eye(a[0], a[1], a[2], yaw, pitch, 88)), (t + (3.4 if j == 0 else 1.6), p.pic('in_%s_%d' % (n, j), 1600, 900))]
            if j == 0:
                st += [(t + 1.6, note(n)), (t + 3.3, cost(n)), (t + 3.3, there(n))]
            t += 4.6 if j == 0 else 2.8
    p.run(st + [(t, s.mine)])


def lay():
    """the pieces of the station, as the game will do it"""
    b = json.load(open(os.path.join(BASE, 'Content', 'DragonsHeaven', 'Data', 'ship_station.json')))
    a = unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHStation)
    T = a.get_actor_transform()
    have = [c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.static_mesh and '/Ship/Station/' in c.static_mesh.get_path_name()]
    if have:
        p.LOG.append('ok the game hangs the station by itself: %d components' % len(have))
        return
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        c.set_visibility(False)
    n = 0
    for q in b['pieces']:
        m = unreal.load_asset(b['folder'] + q['mesh'])
        if not m:
            p.LOG.append('missing ' + q['mesh'])
            continue
        for x, y, z, yaw, k in q['at']:
            X = unreal.MathLibrary.compose_transforms(unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw), unreal.Vector(k, 1, 1)), T)
            o = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(p.world(), unreal.StaticMeshActor, X)
            c = o.static_mesh_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_static_mesh(m)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            unreal.GameplayStatics.finish_spawning_actor(o, X)
            n += 1
    p.LOG.append('laid out %d pieces of the station at %s' % (n, T.translation))


def yard(views=None):
    V = json.load(open(LOOKS))['station']

    def eye(a, b):
        def f():
            T = unreal.GameplayStatics.get_actor_of_class(p.world(), unreal.DHStation).get_actor_transform()
            A, B = (unreal.MathLibrary.transform_location(T, s.v(*q)) for q in (a, b))
            s.eye(0, 0, 0, 0, 0, 80, False)()
            s.E['cam'].set_actor_location_and_rotation(A, unreal.MathLibrary.find_look_at_rotation(A, B), False, True)
        return f
    st, t = [(0, s.cmd('dh.Ship come')), (.4, s.cmd('dh.Aboard all')), (3, lay)], 9.0
    for n in views or V:
        st += [(t, eye(*V[n])), (t + 3.0, p.pic('st_' + n, 1600, 900))]
        t += 4.2
    p.run(st + [(t, s.mine)])


def part(k, of=3):
    f = dh_chain.inside(lambda: rooms(list(json.load(open(LOOKS))['ship'])[k::of]))
    f.long = 330
    return f


TESTS = [part(0), part(1), part(2), dh_chain.inside(yard)]
