"""What each graphics preset looks like and costs, at places that ask different things of it. The person's own choices are put back at the end.
    import dh_gfx_test as g; g.gallery('before')          Saved/Pics/g_<name>_<place>_<preset>.png and frames per second in the log
    g.gallery('x', places=['night'], which=[1, 3])        g.tries('x', 'square', [('plain', []), ('deep', ['r.Something 1'])])"""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_sky_test as t

say = w.say
V = unreal.Vector
NAMES = ('Fast', 'Painted', 'High', 'Maximum')
# place: spot of dh_sky_test or a point (x, y), hour, (yaw, pitch), what else
PLACES = dict(
    square=dict(at='square', hour=11, look=(30, 2)),
    low=dict(at='street', hour=16.9, look=(-25, 2)),
    night=dict(at='street', hour=21, look=(-25, 2)),
    desert=dict(at='desert', hour=9.5, look=(150, -4)),
    bazaar=dict(at='bazaar', hour=10, look=(0, 2)),
    dunes=dict(at='desert', hour=16.6, look=(205, -2)),
    storm=dict(at='desert', hour=11, look=(150, 0), storm=1),
    mech=dict(at='desert', hour=9.5, look=(150, -6), mech=4),
)


def gfx():
    gi = unreal.GameplayStatics.get_game_instance(p.world())
    return next(o for o in unreal.ObjectIterator(unreal.DHGraphicsSubsystem) if o.get_outer() == gi)


def turn(a):
    return lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=a[1], yaw=a[0]))


def storm(on):
    """the middle of a storm that stands still, or none: it is gone within a second or two. dh.StormSpeed stays at 25 until the next one: calm() at the end of a test"""
    def f():
        p.cmd('dh.StormSpeed %d' % (0 if on else 25))
        p.cmd('dh.Storm 1 -1500 6000' if on else 'dh.Storm 0')
    return f


def calm():
    p.cmd('dh.StormSpeed 1')


def gallery(name='now', places=None, which=(1, 2, 3), each=4.2, extra=None, shots=False):
    kept, S = {}, {}

    def keep():
        for o in gfx().describe_options():
            k, _, v, _ = str(o).split('|')
            kept[k] = int(v)

    def back():
        for k, v in kept.items():
            gfx().set_option(k, v)
        say('put back: %s' % all(gfx().get_option(k) == v for k, v in kept.items()))

    def told(place, i):
        def f():
            say('%s %s %s: %.1f fps' % (name, place, NAMES[i], (p.R['frames'] - S['n']) / max(p.R['t'] - S['t'], .01)))
        return f
    s, at = [(0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.5, keep)], 1.0
    for k in places or PLACES:
        P = PLACES[k]
        s += [(at, (lambda h: lambda: p.cmd('dh.Hour %s' % h))(P['hour'])), (at + 0.1, t.stand(P['at'])), (at + 1.5, t.stand(P['at'])), (at + 1.6, turn(P['look'])), (at + 0.3, storm(P.get('storm', 0)))]
        at += 4.0
        if P.get('mech'):
            s += [(at, p.board(P['mech'])), (at + 2.5, turn(P['look']))]
            at += 4.5
        for i in which:
            s += [(at, (lambda i: lambda: gfx().apply_preset(i))(i))]
            if extra:
                s += [(at + 0.2, extra)]
            s += [(at + each - 1.9, lambda: S.update(t=p.R['t'], n=p.R['frames'])), (at + each - 0.4, told(k, i)), (at + each - 0.3, p.pic('g_%s_%s_%d' % (name, k, i)))]
            if shots:
                s += [(at + each - 0.1, p.shot('g_%s_%s_%d' % (name, k, i)))]
            at += each + 0.3
        if P.get('mech'):
            s += [(at, p.on_foot)]
            at += 1.0
    w.go(sorted(s, key=lambda q: q[0]) + [(at, back), (at + 0.3, storm(0)), (at + 0.5, lambda: p.cmd('dh.DaySpeed 1')), (at + 0.9, calm), (at + 1, lambda: say('GALLERY OVER'))])


def tries(name, place, rows, preset=3, each=3.6):
    """one place, one preset, several ways: rows of (name, [console commands] or a function)"""
    kept, S = {}, {}
    P = PLACES[place]

    def keep():
        for o in gfx().describe_options():
            k, _, v, _ = str(o).split('|')
            kept[k] = int(v)

    def do(c):
        def f():
            if callable(c):
                return c()
            for x in c:
                p.cmd(x)
        return f
    s = [(0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.5, keep), (1, lambda: p.cmd('dh.Hour %s' % P['hour'])), (1.1, t.stand(P['at'])), (3, t.stand(P['at'])), (3.1, turn(P['look'])), (1.3, storm(P.get('storm', 0))), (3.5, lambda: gfx().apply_preset(preset))]
    at = 6.0
    if P.get('mech'):
        s += [(at, p.board(P['mech'])), (at + 2.5, turn(P['look']))]
        at += 4.5
    for n, c in rows:
        s += [(at, do(c)), (at + each - 1.9, lambda: S.update(t=p.R['t'], n=p.R['frames'])),
              (at + each - 0.4, (lambda n: lambda: say('%s %s: %.1f fps' % (place, n, (p.R['frames'] - S['n']) / max(p.R['t'] - S['t'], .01))))(n)), (at + each - 0.3, p.pic('t_%s_%s' % (name, n)))]
        at += each + 0.3
    w.go(sorted(s, key=lambda q: q[0]) + [(at, lambda: [gfx().set_option(k, v) for k, v in kept.items()]), (at + 0.3, storm(0)), (at + 0.5, lambda: p.cmd('dh.DaySpeed 1')), (at + 0.9, calm), (at + 1, lambda: say('TRIES OVER'))])


def dial(**kw):
    """the amounts the paint pass reads, set by hand"""
    def f():
        c = unreal.load_asset('/Game/DragonsHeaven/Materials/MPC_DH_Graphics')
        for k, v in kw.items():
            unreal.MaterialLibrary.set_scalar_parameter_value(p.world(), c, k, float(v))
    return f


ALL = dict(Rich=1, CloudShade=1, Beams=1, Grade=1, Bounce=1, Crease=3, Shine=1, Detail=1)


def growth(spots=((100, -600), (300, 900), (-600, 200), (-1500, -900), (-2600, 1400), (600, -1800), (2300, 1500), (-3000, -2400))):
    """how much grows round some spots of the desert (metres), and what it looks like at the richest"""
    found = {}

    def count(q):
        def f():
            n = {}
            for c in unreal.ObjectIterator(unreal.GrassInstancedStaticMeshComponent):
                if c.get_world() == p.world() and c.static_mesh:
                    k = c.static_mesh.get_name().replace('SM_DH_Wild_', '')
                    n[k] = n.get(k, 0) + c.get_instance_count()
            found[q] = sum(n.values())
            say('grows at %s: %s' % (q, n))
        return f
    s, at = [(0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.5, lambda: p.cmd('dh.Hour 9.5'))], 1.0
    for q in spots:
        a = (q[0] * 100, q[1] * 100)
        s += [(at, t.stand(a)), (at + 1.5, t.stand(a)), (at + 1.6, turn((150, -8))), (at + 5.0, count(q)), (at + 5.1, p.pic('w_%d_%d' % q))]
        at += 5.6
    w.go(sorted(s, key=lambda q: q[0]) + [(at, lambda: p.cmd('dh.DaySpeed 1')), (at + 0.5, lambda: say('GROWTH OVER'))])


def traced_sand(rows, name='ts', spot='desert', hour=9.5, look=(150, -6), mech=0):
    """what ray tracing makes of the dunes: rows are (letter, function or command); a picture after each"""
    s = [(0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.5, _keep), (0.7, lambda: p.cmd('dh.Hour %s' % hour)), (1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, turn(look)), (2.8, lambda: gfx().apply_preset(3))]
    at = 5.5
    for letter, what in rows:
        s += [(at, (lambda q: (lambda: [p.cmd(c) for c in q.split('|')]) if isinstance(q, str) else q)(what)), (at + 1.0, lambda: _mark.update(t=p.R['t'], n=p.R['frames'])),
              (at + 2.3, (lambda k: lambda: say('%s %s: %.1f fps' % (name, k, (p.R['frames'] - _mark['n']) / max(p.R['t'] - _mark['t'], .01))))(letter)), (at + 2.4, p.shot('%s_%s' % (name, letter)))]
        at += 3.0
    s += [(at, _back), (at + .5, lambda: p.cmd('dh.DaySpeed 1')), (at + 1, lambda: say('SAND OVER'))]
    w.go(s)


_kept, _mark = {}, {}


def _keep():
    for o in gfx().describe_options():
        k, _, v, _ = str(o).split('|')
        _kept[k] = int(v)


def _back():
    for k, v in _kept.items():
        gfx().set_option(k, v)
    say('options put back: %s' % all(gfx().get_option(k) == v for k, v in _kept.items()))


def far_meshes(on):
    """the merged far meshes of the land (HLOD), seen by ray tracing or not"""
    def f():
        n, names = 0, {}
        for c in unreal.ObjectIterator(unreal.StaticMeshComponent):
            if c.get_world() != p.world() or not c.static_mesh:
                continue
            o = c.get_owner()
            if o and 'HLOD' in o.get_class().get_name():
                n += 1
                k = (c.is_visible(), o.get_editor_property('hidden') if False else '')
                names[k] = names.get(k, 0) + 1
                c.set_visible_in_ray_tracing(on)
        say('far meshes: %d %s traced %s' % (n, names, on))
    return f


def traced_trip(name, first=(), secs=9.):
    """Maximum in the city first, then out into the dunes, the way somebody travels: this is what showed the false shadows"""
    s = [(0.3 + .02 * i, (lambda q: lambda: p.cmd(q))(q)) for i, q in enumerate(first)]
    s += [(0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.5, _keep), (0.7, lambda: p.cmd('dh.Hour 9.5')), (1, t.stand('street')), (2.5, t.stand('street')), (2.6, lambda: gfx().apply_preset(3)), (5.5, t.stand('desert')),
          (7, t.stand('desert')), (7.1, turn((150, -6))), (secs, p.shot('tr_%s_a' % name)), (secs + 3, p.shot('tr_%s_b' % name)), (secs + 3.6, _back), (secs + 4, lambda: p.cmd('dh.DaySpeed 1')), (secs + 4.5, lambda: say('TRIP %s OVER' % name))]
    w.go(s)


def by_lamp(n=0, side=(0, 0), back=330.0):
    """stand by the n-th nearest burning lamp, looking past it"""
    def f():
        a = p.me()
        at = a.get_actor_location()
        ls = []
        for c in unreal.ObjectIterator(unreal.PointLightComponent):
            if c.get_world() == p.world() and c.is_visible() and c.intensity > 1:
                q = c.get_world_location()
                ls.append(((q - at).length(), q))
        ls.sort(key=lambda k: k[0])
        if len(ls) <= n:
            say('no lamp %d of %d' % (n, len(ls)))
            return
        q = ls[n][1]
        d = (at - q)
        d.z = 0
        d = d.normal()
        s = q + d * back + unreal.Vector(side[0], side[1], 0)
        s.z = q.z - 250
        a.set_actor_location(s, False, True)
        r = (q - s)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=unreal.MathLibrary.make_rot_from_x(r).yaw + 14))
        say('lamp %d of %d at %s, %.0f candela, reach %.0f' % (n, len(ls), q, 0, 0))
    return f


def pairs(rows, name='pr', first=()):
    """ray tracing on and off at the same spot; rows are (letter, hour, place, look, more)"""
    s = [(0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.5, _keep), (0.6, lambda: gfx().apply_preset(3))] + [(0.7, (lambda q: lambda: p.cmd(q))(q)) for q in first]
    at = 1.0
    for letter, hour, place, look, more in rows:
        s += [(at, (lambda h: lambda: p.cmd('dh.Hour %s' % h))(hour)), (at + .1, t.stand(place)), (at + 1.5, t.stand(place)), (at + 1.6, turn(look))]
        at += 2.2
        if more:
            s += [(at, more)]
            at += 0.4
        s += [(at, lambda: gfx().set_option('RayTracing', 1)), (at + 2.6, p.shot('%s_%s_on' % (name, letter))), (at + 2.9, lambda: gfx().set_option('RayTracing', 0)), (at + 5.0, p.shot('%s_%s_off' % (name, letter)))]
        at += 5.4
    s += [(at, _back), (at + .5, lambda: p.cmd('dh.DaySpeed 1')), (at + 1, lambda: say('PAIRS OVER'))]
    w.go(s)


def sun_disc(angle):
    def f():
        for c in unreal.ObjectIterator(unreal.DirectionalLightComponent):
            if c.get_world() == p.world():
                c.set_light_source_angle(angle)
    return f


def by_mesh(word, back=500.0, up=0.0, n=0, pitch=-6):
    """stand before the n-th nearest thing whose mesh carries this word"""
    def f():
        a = p.me()
        at = a.get_actor_location()
        ls = []
        for c in unreal.ObjectIterator(unreal.StaticMeshComponent):
            if c.get_world() != p.world() or not c.static_mesh or word not in c.static_mesh.get_name():
                continue
            if isinstance(c, unreal.InstancedStaticMeshComponent):
                ls += [(c.get_instance_transform(i, True).translation, c.static_mesh.get_name()) for i in range(c.get_instance_count())]
            else:
                ls.append((c.get_world_location(), c.static_mesh.get_name()))
        ls.sort(key=lambda q: (q[0] - at).length())
        if len(ls) <= n:
            say('no %s' % word)
            return
        q = ls[n][0]
        d = at - q
        d.z = 0
        d = d.normal()
        s = q + d * back
        s.z = max(q.z, at.z - 100) + 120 + up
        a.set_actor_location(s, False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=unreal.MathLibrary.make_rot_from_x(q - s).yaw))
        say('before %s of %d at %s' % (ls[n][1], len(ls), q.to_tuple()))
    return f


def growth_one(q=(-1500, -900), secs=30, first=()):
    """one spot, longer, told every few seconds"""
    def told():
        n = {}
        for c in unreal.ObjectIterator(unreal.GrassInstancedStaticMeshComponent):
            if c.get_world() == p.world() and c.static_mesh:
                k = c.static_mesh.get_name()[11:]
                o, e, r = unreal.SystemLibrary.get_component_bounds(c)
                n.setdefault(k, []).append((int(o.x / 100), int(o.y / 100), int(e.x / 100), int(e.y / 100), c.is_visible(), c.get_editor_property('instance_end_cull_distance')))
        say('grown: %s' % n)
    s = [(0.4, lambda: p.cmd('dh.Hour 9.5')), (0.5, lambda: p.cmd('grass.densityScale 1'))] + [(0.6, (lambda k: lambda: p.cmd(k))(k)) for k in first]
    s += [(1, t.stand((q[0] * 100, q[1] * 100))), (2.5, t.stand((q[0] * 100, q[1] * 100))), (2.6, turn((150, -14)))] + [(k, told) for k in range(6, secs, 6)]
    w.go(s + [(secs, p.shot('w_one')), (secs + 1, lambda: say('ONE OVER'))])


def growth_near(q=(600, -1800), way=(132.6, -7.6), fov=22, name='w_near', rows=(('a', ''), ('raw', 'ShowFlag.PostProcessMaterial 0'), ('base', 'ShowFlag.PostProcessMaterial 1|ShowFlag.VisualizeBuffer 1|r.BufferVisualizationTarget BaseColor'), ('normal', 'r.BufferVisualizationTarget WorldNormal'), ('end', 'ShowFlag.VisualizeBuffer 0')), preset=None, hour=9.5):
    """one plant or stone, looked at through a long lens"""
    at = (q[0] * 100, q[1] * 100)
    s = [(0.3, _keep), (0.4, lambda: p.cmd('dh.Hour %s' % hour))] + ([(0.45, lambda: g_preset(preset))] if preset is not None else []) + [(0.5, lambda: p.cmd('grass.densityScale 1')), (1, t.stand(at)), (2.5, t.stand(at)), (2.6, turn(way)), (2.7, lambda: p.cmd('fov %s' % fov))]
    k = 7.0
    for nm, c in rows:
        s += [(k, (lambda c: lambda: [p.cmd(x) for x in c.split('|') if x])(c)), (k + 1.0, p.shot('%s_%s' % (name, nm)))]
        k += 1.6
    w.go(s + [(k, _back), (k + .5, lambda: say('NEAR OVER'))])


def g_preset(n):
    gfx().apply_preset(n)


def growth_tour(name='w_tour', preset=3, spots=((600, -1800, 150), (-1500, -900, 40), (2600, 900, 200), (300, 1500, -60), (-600, 300, 90), (1500, -2600, 100)), hour=9.5, gap=7.0, pitch=-9):
    """how the desert looks with everything growing, in several places; fps at each"""
    s = [(0.3, _keep), (0.4, lambda: p.cmd('dh.Hour %s' % hour)), (0.5, lambda: g_preset(preset))]
    k = 1.0
    for i, (x, y, yaw) in enumerate(spots):
        at = (x * 100, y * 100)
        s += [(k, t.stand(at)), (k + 1.5, t.stand(at)), (k + 1.6, turn((yaw, pitch))), (k + gap - .6, p.shot('%s_%d' % (name, i))), (k + gap - .7, (lambda i: lambda: say('tour %d: %.1f fps' % (i, 1.0 / max(1e-4, unreal.GameplayStatics.get_world_delta_seconds(p.world())))))(i))]
        k += gap
    w.go(s + [(k, _back), (k + .5, lambda: say('TOUR OVER'))])
