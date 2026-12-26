"""What the player SEES of the speed: his own camera on a straight run, a brake and bends, with pictures and the numbers of the view.

    import dh_motion_look as t
    t.mech(2)        # 0 Carillon, 1 Courser, 2 Thresher, 3 Theodolite, 4 Castellan, 5 Tollkeeper
    t.speeder()
    t.city()         # the speeder down the long street of the city, where walls and people go by
    t.foot()         # Avocet: time to full pace, to a stand, and round by 180 degrees
Pictures Saved/Pics/mo_*.png. In the log for every part of the course: field of view, how far the camera is behind, its roll, and how often the roll changed sides."""
import unreal
import dh_play as p
from dh_interact_test import check
from dh_watch_test import say, go

AT = (0, -40000, 700)
DUST = None                 # another effect for the sand behind the speeder, to try one out
S = {'h': None, 'rows': [], 'name': ''}
RUN = [('rest', None, 0, 1.), ('march', 'W', 1., 3.), ('boost', 'W+LeftShift', 3., 7.), ('coast', 'W', 7., 9.5), ('boost2', 'W+LeftShift', 9.5, 12.), ('brake', None, 12., 14.5),
       ('boost3', 'W+LeftShift', 14.5, 16.5), ('bend', 'W+D+LeftShift', 16.5, 18.5), ('bendback', 'W+A+LeftShift', 18.5, 20.5), ('end', None, 20.5, 22.5)]


def _take(dt):
    a = p.me() if p.world() else None
    if not a:
        return
    c = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0)
    v, at, cl, cr = a.get_velocity(), a.get_actor_location(), c.get_camera_location(), c.get_camera_rotation()
    f = unreal.MathLibrary.normal(v) if v.length() > 100 else a.get_actor_forward_vector()
    S['rows'].append((unreal.GameplayStatics.get_time_seconds(p.world()) - S['from'], (v.x ** 2 + v.y ** 2) ** .5, c.get_fov_angle(), (cl - at).length(), (at - cl).dot(f), cr.roll, cl.z - at.z, dt, a.get_actor_rotation().yaw, at.y))


def take(name):
    def f():
        halt()
        S.update(rows=[], name=name, **{'from': unreal.GameplayStatics.get_time_seconds(p.world())})
        S['h'] = unreal.register_slate_post_tick_callback(_take)
    return f


def halt():
    if S['h']:
        unreal.unregister_slate_post_tick_callback(S['h'])
        S['h'] = None


def tell(course):
    def f():
        halt()
        for n, _, a, b in course:
            q = [r for r in S['rows'] if a <= r[0] < b]
            if not q:
                continue
            flips = sum(1 for i, j in zip(q, q[1:]) if i[5] * j[5] < 0 and max(abs(i[5]), abs(j[5])) > .05)
            jump = max([abs(j[2] - i[2]) / max(j[7], 1e-3) for i, j in zip(q, q[1:])] or [0])
            p.LOG.append('%s %-8s speed %4.0f to %4.0f m/s*100 | fov %.1f..%.1f (fastest %.0f a second) | behind %4.0f..%4.0f | above %4.0f..%4.0f | roll %.1f..%.1f, %d times over | %.0f fps | yaw %.1f to %.1f, y %.0f to %.0f' % (
                S['name'], n, q[0][1], q[-1][1], min(r[2] for r in q), max(r[2] for r in q), jump, min(r[4] for r in q), max(r[4] for r in q),
                min(r[6] for r in q), max(r[6] for r in q), min(r[5] for r in q), max(r[5] for r in q), flips, len(q) / max(sum(r[7] for r in q), .01), q[0][8], q[-1][8], q[0][9], q[-1][9]))
    return f


def sense():
    for n in p.me().get_components_by_class(unreal.NiagaraComponent):
        p.LOG.append('SENSE fx %s rate %s active %s at %s' % (n.get_asset().get_name() if n.get_asset() else None, n.get_variable_float('Rate'), n.is_active(), [round(q) for q in (n.get_world_location() - p.me().get_actor_location()).to_tuple()]))
    try:
        p.LOG.append('SENSE ' + str(p.sub(unreal.DHSpeedSense).report()))
    except Exception as e:
        p.LOG.append('SENSE none: ' + str(e)[:120])


def there(at=AT, yaw=0, pitch=-6):
    def f():
        p.me().set_actor_location(unreal.Vector(*at), False, True)
        p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    return f


def lay(course, name, t):
    s = [(t, take(name))] + [(t + a, p.key(k, b - a - .04)) for _, k, a, b in course if k] + [(t + course[-1][3], tell(course))]
    return s


def pics(name, t, at):
    return [(t + a, p.pic('mo_%s_%s' % (name, n))) for n, a in at]


SHOTS = [('0rest', .5), ('1kick', 3.2), ('2top', 6.6), ('3coast', 7.6), ('4brake', 12.25), ('5bend', 17.2)]


def mech(kind=2):
    n = 'mech%d' % kind
    go([(2., p.on_foot), (2.5, there()), (3.5, p.board(kind)), (7., there())] + lay(RUN, n, 9.) + pics(n, 9., SHOTS) + [(15.7, sense), (32., lambda: say('over'))])
mech.long = 60


def _car(where, yaw, n, course, shots):
    H = {}

    def bring():
        p.bench().set_ai(False)
        H['v'] = p.bench().spawn_vehicle(1)
        check(H['v'] is not None, 'a speeder has come')
        H['v'].board(p.pc())
        for n in H['v'].get_components_by_class(unreal.NiagaraComponent) if DUST else ():
            if n.get_asset().get_name() == 'NS_DH_Wake':
                n.set_asset(unreal.load_asset('/Game/DragonsHeaven/FX/' + DUST), False)
                n.activate(True)

    def start():
        H['v'].set_actor_location(unreal.Vector(*where), False, True)
        H['v'].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=yaw))
    go([(2., there(where, yaw)), (3.5, bring), (6., start)] + lay(course, n, 8.) + pics(n, 8., shots) + [(14.7, sense), (8.5 + course[-1][3], lambda: say('over'))])


def speeder():
    _car(AT, 0, 'car', RUN, SHOTS)
speeder.long = 55


def city(at=None, yaw=None):

    at, yaw = at or (79500, 2900, 480), 0 if yaw is None else yaw            # before the west gate, Gate Avenue goes straight on
    _car(at, yaw, 'city', [('rest', None, 0, 1.), ('drive', 'W', 1., 6.), ('boost', 'W+LeftShift', 6., 10.), ('brake', 'SpaceBar', 10., 12.), ('end', None, 12., 13.)], [('1drive', 5.5), ('2boost', 8.), ('3boost', 9.5)])
city.long = 40


def foot():
    """how soon she answers"""
    c = [('rest', None, 0, .5), ('run', 'W', .5, 2.5), ('stand', None, 2.5, 4.), ('sprint', 'W+LeftShift', 4., 6.5), ('stand2', None, 6.5, 8.), ('go', 'W', 8., 9.5), ('back', 'S', 9.5, 11.), ('end', None, 11., 12.)]

    def sums():
        R = S['rows']
        for n, _, a, b in c:
            q = [r for r in R if a <= r[0] < b]
            if not q or n in ('rest', 'end'):
                continue
            if n.startswith('stand'):
                z = next((r[0] - a for r in q if r[1] < 8), None)
                p.LOG.append('FOOT %s: from %.0f cm/s to a stand in %s s' % (n, q[0][1], '%.2f' % z if z is not None else 'never'))
            else:
                top = max(r[1] for r in q)
                p.LOG.append('FOOT %s: %.0f cm/s, nine tenths of it after %.2f s, least %.0f' % (n, top, next(r[0] for r in q if r[1] >= .9 * top) - a, min(r[1] for r in q)))
    go([(2., p.on_foot), (2.5, there())] + lay(c, 'foot', 5.) + [(17.2, sums), (17.6, lambda: say('over'))])
foot.long = 40
