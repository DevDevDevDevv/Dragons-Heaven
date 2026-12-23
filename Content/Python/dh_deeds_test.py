"""Play tests of the fight as the player sees it: parry(), rest(), shoulder().     import dh_deeds_test as d; d.parry()"""
import unreal
import dh_play as p
import dh_fight_test as f

V, F = unreal.DHVitalsComponent, unreal.DHFightComponent


CAM = {}                     # fight_arm_length, fight_offset: to try the view with


def _view():
    p.pc().set_view_target_with_blend(p.me())
    for k, v in CAM.items():
        p.me().set_editor_property(k, v)


def note(s):
    a = f.foes()
    p.LOG.append('%.2f %s  health %.0f  foe %s move %s' % (p.R['t'], s, p.me().get_component_by_class(V).get_editor_property('health'),
                 round(a[0].get_component_by_class(V).get_editor_property('health')) if a else '-', a[0].get_component_by_class(F).get_move() if a and hasattr(a[0].get_component_by_class(F), 'get_move') else ''))


def parry(waits=(.02, .10, .18, .26), move='Light_1', shots=True, slow=None):
    """an enemy strikes; the guard goes up so many seconds after the blow began"""
    s, t = f.ready(1, 150) + [(8.4, _view)], 9.5
    for i, w in enumerate(waits):
        s += [(t, f.place(150)), (t + .3, lambda w=w: note('--- guard after %.2f' % w)), (t + .4, lambda: f.foes()[0].get_component_by_class(F).attack(move, p.me())), (t + .4 + w, p.key('RightMouseButton', .9))]
        if slow:
            s += [(t + .32, lambda: unreal.GameplayStatics.set_global_time_dilation(p.world(), slow)), (t + 1.05, lambda: unreal.GameplayStatics.set_global_time_dilation(p.world(), 1.))]
        if shots:
            s += [(t + .4 + w + (.035 if slow else .12) * q, p.shot('parry%d_%02d' % (i, q))) for q in range(1, 14 if slow else 6)]
        s += [(t + 1.1, lambda: note('struck, parried %s' % f.fighter().get_parries())), (t + 1.15, lambda: f.fighter().press(f.IN.LIGHT)), (t + 1.45, p.shot('parry%d_90' % i)), (t + 1.9, lambda: note('after the answer'))]
        t += 3.2
    f._go(s + [(t, lambda: p.throttle(True))])
    return t


def rest(harm=60.):
    """hurt, then left alone: the health climbs back"""
    s = f.ready(1, 900) + [(8.4, _view), (8.8, lambda: f.foes()[0].get_component_by_class(F).attack('Light_1', p.me()))]
    s += [(8.9, lambda: p.me().get_component_by_class(V).set_editor_property('health', 100. - harm)), (9.0, lambda: unreal.GameplayStatics.apply_damage(p.me(), 5., None, None, None))]
    s += [(9.2 + i, lambda: note('')) for i in range(0, 14, 2)] + [(12, p.shot('rest_0')), (16, p.shot('rest_1'))]
    f._go(s + [(23.4, lambda: p.throttle(True))])
    return 24


def _watch(eye, to, fov=70):
    def g():
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a, b = unreal.Vector(*[q * 100 for q in eye]), unreal.Vector(*[q * 100 for q in to])
        c.set_actor_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, b), False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        p.pc().set_view_target_with_blend(c)
    return g


def _blast(tier, frm, to):
    """what a shell flying from one place to another strikes first"""
    def g():
        a, b = unreal.Vector(*[q * 100 for q in frm]), unreal.Vector(*[q * 100 for q in to])
        h = unreal.SystemLibrary.line_trace_single(p.world(), a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [p.me()], unreal.DrawDebugTrace.NONE, True)
        if not h:
            p.LOG.append('nothing struck')
            return
        t = h.to_tuple()
        p.LOG.append('struck %s at %s normal %s' % (t[9].get_name() if t[9] else None, t[5], t[7]))
        import dh_city_test as c
        c.sub(unreal.DHBlastSubsystem).burst(tier, t[5], t[7], None)
    return g


def blasts(tier=None, only=None):
    """a shell against a house, one on the paving of the avenue, one on a dune: at once, and when the smoke has gone"""
    import dh_city_test as c
    T = tier or unreal.DHBlastTier.SHELL
    g = lambda x, y: c.ground(x, y)
    spots = [('wall', (1036, 27, g(1036, 27) + 3.2), (1046, 68, g(1046, 68) + 5.5), None), ('paving', (1040, 30, g(1040, 30) + 30), (1062, 32, g(1062, 32) - 2), None), ('sand', (640, 60, g(640, 60) + 40), (660, 60, g(660, 60) - 3), None)]
    s, t = [(3.0, p.on_foot)], 6.5
    for n, frm, to, _ in spots:
        if only and n not in only:
            continue
        if n == 'wall':
            eye, at = (1041, 27, g(1041, 27) + 3.2), (1046, 68, g(1046, 68) + 4.5)
        else:
            eye, at = (to[0] - 17, to[1] - 7, g(to[0] - 17, to[1] - 7) + 4.5), (to[0], to[1], g(to[0], to[1]))
        s += [(t, _watch(eye, at)), (t + 2.6, _blast(T, frm, to)), (t + 2.8, p.shot(n + '_0')), (t + 3.5, p.shot(n + '_1')), (t + 8.5, p.shot(n + '_2'))]
        t += 9.2
    f._go(s + [(t, lambda: p.throttle(True))])
    return t


def kinds():
    """in play: what can be asked of whom. One person of every trade with the questions they are offered"""
    import dh_city_test as c
    C, seen = c.crowd(), {}
    for i in range(700):
        o = [str(q) for q in C.offers_of(i)]
        if o:
            trade = o[0].split(', ')[-1]
            seen.setdefault(trade, []).append(o)
    for t, L in sorted(seen.items()):
        sets = {tuple(o[1:]) for o in L}
        print('%-16s %3d people, %2d sets  e.g. %s: %s' % (t, len(L), len(sets), L[0][0].split(',')[0], ' / '.join(L[0][1:])))


def solid(names=('shop_row_a', 'shop_row_b', 'shop_tall', 'shop_corner', 'workshop', 'home_trio', 'inn', 'market_hall', 'bathhouse', 'hangar'), step=.5):
    """in play: a person's body is pushed at the drawn model from many sides at chest height, and what the solid blocks stop is compared with what is drawn"""
    import dh_city_test as c
    W, out = p.world(), []
    K = unreal.SystemLibrary
    for a in unreal.GameplayStatics.get_all_actors_of_class(W, unreal.DHCityCell):
        for q in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            n = q.static_mesh.get_name().replace('SM_DH_C_', '') if q.static_mesh else ''
            if n in names:
                names = tuple(x for x in names if x != n)
                f, b = q.get_instance_transform(0, True), q.static_mesh.get_bounding_box()
                miss = hits = 0
                spots = []
                for z in (60., 110., 160.):
                    y = b.min.y + 25
                    while y < b.max.y:
                        for x0, x1 in ((b.min.x - 200, b.max.x + 200), (b.max.x + 200, b.min.x - 200)):
                            s, e = f.transform_location(unreal.Vector(x0, y, z)), f.transform_location(unreal.Vector(x1, y, z))
                            drawn = K.line_trace_single(W, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
                            body = K.sphere_trace_single(W, s, e, 12., unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
                            if drawn:
                                hits += 1
                                dd = drawn.to_tuple()[3]
                                db = body.to_tuple()[3] if body else 1e9
                                if db > dd + 35:
                                    miss += 1
                                    spots.append((round(x0 + (1 if x1 > x0 else -1) * dd), round(y), int(z), round(min(db - dd, 9999))))
                        y += step * 100
                out.append((n, hits, miss, spots[:5]))
    for o in out:
        print('%-12s lines that met something %4d, drawn but not solid %3d  %s' % o)


def _in(m='shop_row_a', which=0):
    import json, os
    b = [q for q in json.load(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'ArtCollection/Environment/City/city_plan.json')))['buildings'] if q['m'] == m][which]
    return unreal.Transform(unreal.Vector((1400 + b['x']) * 100, (30 + b['y']) * 100, b['z'] * 100), unreal.Rotator(roll=0, pitch=0, yaw=b['yaw'])), b['yaw']


def visit(m='shop_row_a', which=0, x=-5.55, y=-8.0, secs=3.2, name='visit', keys=('1', '2')):
    """walks into a shop past the counter, says where that ended, then talks to whoever keeps it"""
    import dh_city_test as c
    f_, yaw = _in(m, which)

    def put():
        a = p.me()
        a.set_actor_hidden_in_game(False)
        q = f_.transform_location(unreal.Vector(x * 100, y * 100, 130))
        a.set_actor_location(q, False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw + 90), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw + 90))
        p.pc().set_view_target_with_blend(a)

    def where(s):
        q = f_.inverse_transform_location(p.me().get_actor_location())
        p.LOG.append('%s: in the house at %.0f %.0f %.0f' % (s, q.x, q.y, q.z))
    say = lambda s: p.LOG.append('%.1f %s' % (p.R['t'], s))
    words = dict(zip('12345', ('One', 'Two', 'Three', 'Four', 'Five')))
    s = [(3.0, p.on_foot), (6.0, put), (8.0, lambda: where('street')), (8.2, p.key('W', secs)), (8.4 + secs, lambda: where('walked in')), (8.6 + secs, p.shot(name + '_0'))]
    t = 9.2 + secs
    s += [(t, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw + 180))), (t + .8, p.shot(name + '_1')), (t + 1.0, lambda: say(c.crowd().talk_to_nearest())), (t + 2.4, p.shot(name + '_2')), (t + 5, lambda: say(list(map(str, c.crowd().offers()))))]
    t += 5.2
    for k in keys:
        s += [(t, lambda k=k: say('key %s: %s' % (k, c.ui('PressKey', Key=words[k])))), (t + 1.0, p.shot('%s_k%s' % (name, k))), (t + 1.3, p.shot('%s_l%s' % (name, k))), (t + 5.4, lambda: say(list(map(str, c.crowd().offers()))))]
        t += 5.6
    f._go(s + [(t, lambda: say(c.crowd().ask(unreal.DHTalkTopic.FAREWELL))), (t + 2, lambda: p.throttle(True))])
    return t + 2


def lips(m='shop_row_a', which=0, x=-5.55, y=-3.0, n=12, dt=.3, name='lip'):
    """a face while it talks, every few hundredths of a second"""
    import dh_city_test as c
    f_, yaw = _in(m, which)

    def put():
        a = p.me()
        a.set_actor_hidden_in_game(False)
        a.set_actor_location(f_.transform_location(unreal.Vector(x * 100, y * 100, 135)), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw + 150))
        p.pc().set_view_target_with_blend(a)
    s = [(3.0, p.on_foot), (6.0, put), (8.5, lambda: p.LOG.append(str(c.crowd().talk_to_nearest()))), (12.5, lambda: c.ui('PressKey', Key='One'))]
    s += [(13.0 + i * dt, p.shot('%s_%02d' % (name, i))) for i in range(n)]
    t = 13.2 + n * dt + .6
    f._go(s + [(t, lambda: p.LOG.append(str(c.crowd().ask(unreal.DHTalkTopic.FAREWELL)))), (t + 1, lambda: p.throttle(True))])
    return t + 1


def climb(m='hangar', which=0, x=14.72, y=-7.5, secs=6.0, name='climb'):
    """walks straight ahead inside a building and tells how high that led"""
    f_, yaw = _in(m, which)

    def put():
        a = p.me()
        a.set_actor_hidden_in_game(False)
        a.set_actor_location(f_.transform_location(unreal.Vector(x * 100, y * 100, 130)), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw + 90))
        p.pc().set_view_target_with_blend(a)

    def where():
        q = f_.inverse_transform_location(p.me().get_actor_location())
        p.LOG.append('%.1f in the house at %.0f %.0f %.0f' % (p.R['t'], q.x, q.y, q.z))
    f._go([(3.0, p.on_foot), (6.0, put), (7.4, where), (7.5, p.key('W', secs))] + [(7.6 + i, where) for i in range(int(secs) + 2)] + [(8.2 + secs, p.shot(name + '_0')), (8.6 + secs, p.look(by=180)), (9.6 + secs, p.shot(name + '_1')), (10.2 + secs, lambda: p.throttle(True))])
