"""Play tests of sitting and leaning. Pictures go to Saved/Screenshots/WindowsEditor, words to the log.

    import dh_rest_test as t;  t.survey()     # tries every seat of the city and many walls and railings, in place
    t.visit([('sit', 12), ('stool', 40)])     # walks up to seats by the key and takes pictures"""
import math
import random
import unreal
import dh_play as p
from dh_watch_test import say, focus, press, go

K = unreal.DHSpot


def city():
    return unreal.load_asset('/Game/DragonsHeaven/City/DA_DH_City')


def spots():
    return [(i, s) for i, s in enumerate(city().get_editor_property('spots')) if s.kind in (K.SIT, K.STOOL)]


def put(at, yaw, away=130.0, turn=180.0):
    """her on her feet that far before a place, looking at it"""
    f = unreal.Rotator(0, 0, yaw).get_forward_vector()
    p.me().set_actor_location_and_rotation(at + f * away + unreal.Vector(0, 0, 95), unreal.Rotator(0, 0, yaw + turn), False, True)
    p.pc().set_control_rotation(unreal.Rotator(0, -12, yaw + turn))


def rest():
    return p.me().rest


def survey(walls=60):
    S = sorted(spots(), key=lambda s: s[1].kind != K.STOOL)           # the harder ones first
    R = {'n': 0, 'taken': 0, 'bad': [], 'ok': 0, 'kinds': {}, 'swivel': 0}
    rnd = random.Random(4)
    N = [s for s in city().get_editor_property('spots') if s.kind in (K.STAND, K.TALK)]
    W = [rnd.choice(N) for _ in range(walls)]

    def step():
        # the body settles one tick after it is put there
        i = R['n']
        if i >= len(S) + len(W):
            return finish_now()
        r = rest()
        if R.get('put') == i:
            got = r.settle(False)
            rep = r.report()
            r.rise(True)
            if i < len(S):
                good = got and 'seat' in rep
                R['ok'] += good
                if not good and p.sub(unreal.DHCrowdSubsystem).is_spot_taken(S[i][0]):
                    R['taken'] += 1
                elif not good:
                    R['bad'].append((S[i][0], round(S[i][1].seat)))
            else:
                k = rep.split(' on ')[1].split(',')[0] if got else 'nothing'
                R['kinds'][k] = R['kinds'].get(k, 0) + 1
            R['n'] += 1
            i += 1
        if i < len(S):
            stool = S[i][1].kind == K.STOOL                 # a stool looks at its table: one comes to it from behind
            put(S[i][1].at, S[i][1].yaw + (180 if stool else 0), 115 if stool else 130)
        elif i < len(S) + len(W):
            s = W[i - len(S)]
            put(s.at, s.yaw, 0.0, 0.0)
        R['put'] = i

    def finish_now():
        unreal.unregister_slate_post_tick_callback(R['h'])

    def begin():
        R['h'] = unreal.register_slate_post_tick_callback(lambda dt: step() if p.world() else finish_now())
    go([(2.6, begin), (2.6 + (len(S) + walls) / 22.0 + 4, lambda: say('%d tried: %d seats right, %d had somebody on them, off: %s; standing places: %s' % (R['n'], R['ok'], R['taken'], R['bad'][:40], R['kinds'])))])


def visit(what, name='rest', side=75.0, poses=1):
    """what: indices of spots, or (x, y, z, yaw) to stand at"""
    s, t = [], 2.8
    C = city().get_editor_property('spots')
    for n, w in enumerate(what):
        def place(w=w):
            w = w() if callable(w) else w
            rest().rise(True)
            if isinstance(w, tuple):
                put(unreal.Vector(*w[:3]), w[3], 0.0, 0.0)
            else:
                stool = C[w].kind == K.STOOL
                put(C[w].at, C[w].yaw + (180 if stool else 0), 115 if stool else 130)
        s += [(t, place), (t + .5, press('F'))]
        s += [(t + .7 + .33 * i, p.shot('%s_%d_%d' % (name, n, i))) for i in range(9)]
        s += [(t + 3.4 + .4 * i, lambda: say(rest().report())) for i in range(2)]
        t += 4.6
        for q in range(poses):
            s += [(t, press('D')), (t + 1.5, p.shot('%s_%d_p%d' % (name, n, q)))]
            t += 1.8
        s += [(t, press('F')), (t + .35, p.shot('%s_%d_u' % (name, n))), (t + 1.5, lambda: say(rest().report() + ' | ' + p.state()))]
        t += 1.8
    go(s)


def plan():
    import json
    import os
    d = json.load(open(os.path.join(unreal.Paths.project_dir(), 'ArtCollection/Environment/City/city_plan.json')))
    d['c'] = d['center']
    return d


def feel(names=('bridge', 'station', 'fountain_a', 'planter_a', 'flat_terrace_a', 'inn', 'home_court', 'exchange'), per=2, grid=1.6, r=11.0):
    """stands her on and about things and writes down what she finds to rest on there: FOUND = {kind: [(x, y, z, yaw, report)]}"""
    d = plan()
    P = []
    for n in names:
        for b in [q for q in d['buildings'] + d['props'] if q['m'] == n][:per]:
            m = int(r / grid)
            for i in range(-m, m + 1):
                for j in range(-m, m + 1):
                    P.append((n, (d['c'][0] + b['x'] + i * grid) * 100, (d['c'][1] + b['y'] + j * grid) * 100, b['z'] * 100))
    random.Random(2).shuffle(P)
    P = P[:900]
    FOUND.clear()
    N = {'i': 0, 'put': None}

    def step(dt):
        if not p.world() or N['i'] >= len(P):
            return unreal.unregister_slate_post_tick_callback(N['h'])
        n, x, y, z = P[N['i']]
        if N['put'] == N['i']:
            if p.me().character_movement.is_moving_on_ground():
                a = p.me().get_actor_location()
                yaw = p.me().get_actor_rotation().yaw
                if rest().settle(False):
                    rep = rest().report()
                    FOUND.setdefault(rep.split(' on ')[1].split(',')[0], []).append((n, round(a.x), round(a.y), round(a.z - 90), round(yaw), rep.split('hips')[1]))
                    rest().rise(True)
            N['i'] += 1
            return
        h = unreal.SystemLibrary.line_trace_single(p.world(), unreal.Vector(x, y, z + 420), unreal.Vector(x, y, z - 150), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p.me()], unreal.DrawDebugTrace.NONE, True)
        if not h or h.to_tuple()[1]:
            N['i'] += 1
            return
        N['put'] = N['i']
        p.me().set_actor_location_and_rotation(h.to_tuple()[5] + unreal.Vector(0, 0, 90), unreal.Rotator(0, 0, (N['i'] * 77) % 360), False, True)

    def begin():
        N['h'] = unreal.register_slate_post_tick_callback(step)

    def tell():
        for k, v in FOUND.items():
            by = {}
            for q in v:
                by[q[0]] = by.get(q[0], 0) + 1
            say('%s %d %s %s' % (k, len(v), by, v[:4]))
    go([(2.6, begin), (45, tell)])


FOUND = {}


def free_stool(n, seat=50):
    """the n-th stool nobody sits on, for visit()"""
    def f():
        c = p.sub(unreal.DHCrowdSubsystem)
        return [i for i, s in spots() if s.kind == K.STOOL and round(s.seat) == seat and not c.is_spot_taken(i)][n]
    return f



def check_stools(which=(5, 30, 60, 90), seat=52, name='ck'):
    """how far her hips are from the middle of a stool before and after she turned to the counter, seen from the side"""
    C, S, s, t = city().get_editor_property('spots'), {}, [], 2.8

    def start(n):
        S['i'] = i = free_stool(n, seat)()
        put(C[i].at, C[i].yaw + 180, 115)

    def tell():
        c = C[S['i']]
        m = p.me().mesh
        h, a = m.get_socket_location('pelvis'), p.me().get_actor_location()
        say('spot %d taken %s yaw %.0f: hips off by %.0f %.0f, %.0f above the seat; body off by %.0f %.0f, yaw %.0f | %s' % (S['i'], p.sub(unreal.DHCrowdSubsystem).is_spot_taken(S['i']), c.yaw, h.x - c.at.x, h.y - c.at.y, h.z - c.at.z - c.seat, a.x - c.at.x, a.y - c.at.y, p.me().get_actor_rotation().yaw, rest().report()))
    for k, n in enumerate(which):
        s += [(t, lambda: rest().rise(True)), (t + .1, lambda n=n: start(n)), (t + .7, lambda: say('settles %s' % rest().settle(False)))]
        for j, d in enumerate((3.6, 6.4)):
            s += [(t + d, tell), (t + d + .02, p.view(yaw=90, dist=330, high=60, fov=60)), (t + d + .2, p.shot('%s_%d_%d' % (name, k, j))), (t + d + .3, p.view_off)]
        t += 7.
    go(s)
