"""The hunters' hall and the tall grass, as dev's screenshots show them, and what the hall costs.

    import dh_hall_test as t;  t.hall('before')      t.grass('before')        pictures: Saved/Pics/hall_<tag>_<view>_<hour>.png"""
import unreal
import dh_play as p
import dh_house_test as h
from dh_watch_test import say, go

#        name: her place in the hall, which way she looks, the camera, what it looks at (metres in the hall's own measure, the front is at -y), lens
VIEWS = dict(out=((.3, -4.9), (-.5, 0), (-.9, .9, 1.75), (1.0, -9.0, 1.2), 82), hall=((-.7, -6.4), (0, 6), (-.2, -10.9, 2.3), (.6, 4.0, 1.5), 82),
             left=((1.4, -3.2), (6, -5), (.6, -1.2, 2.0), (7.4, -6.2, .6), 80), corner=((3.0, -2.6), (8, -6), (3.4, -3.4, 2.0), (8.0, -7.0, .7), 78), crates=((2.0, -4.6), (4, -8), (2.2, -4.4, 1.8), (4.4, -7.9, .6), 70), rug=((0, 1.8), (0, -6), (1.6, -6.2, 2.4), (-.4, .6, .2), 75))


def stand(view):
    her, way, eye, to, fov = VIEWS[view]
    b = h.houses('guild')[0]

    def f():
        h.eye(b, eye, to, fov)()
        m = p.me()
        a, t = h.at(b, her + (1.25,)), h.at(b, way + (1.25,))
        m.set_actor_location_and_rotation(a, unreal.Rotator(0, 0, unreal.MathLibrary.find_look_at_rotation(a, t).yaw), False, True)
        m.set_actor_hidden_in_game(False)
    return f


def hall(tag, views=('out', 'hall', 'left', 'rug'), hours=(17.8, 22, 12)):
    """each view at each hour, and how many pictures a second the game makes there"""
    s, at, S = [(.4, lambda: p.cmd('dh.DaySpeed 0')), (.5, lambda: p.cmd('t.MaxFPS 0')), (.6, lambda: p.cmd('dh.Hour %s' % hours[0])), (1, stand(views[0]))], 6., {}
    for q in hours:
        s.append((at, (lambda q: lambda: p.cmd('dh.Hour %s' % q))(q)))
        at += 1.5
        for v in views:
            s += [(at, stand(v)), (at + 1.2, lambda: S.update(t=p.R['t'], n=p.R['frames'])),
                  (at + 3.2, (lambda v, q: lambda: say('%s %s %s: %.1f fps' % (tag, v, q, (p.R['frames'] - S['n']) / (p.R['t'] - S['t']))))(v, q)),
                  (at + 3.3, p.pic('hall_%s_%s_%g' % (tag, v, q), 1600, 760))]
            at += 4.3
    go(s + [(at + .3, lambda: p.cmd('dh.DaySpeed 1')), (at + .4, over)])


def over():
    for l in p.LOG:
        unreal.log('HALL ' + str(l))
    unreal.log('HALL OVER')


def bring(what=('meshes', 'paint', 'calm'), amount=0.2):
    """the hall and the tall grass from their files, then the paint; never while playing"""
    import os
    import dh_city, dh_wild, dh_night
    from dhkit import load, import_file, eal
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        return unreal.log('HALL IN PLAY, left alone')
    if 'meshes' in what:
        unreal.log('HALL %s' % dh_city.meshes(only=['SM_DH_C_guild']))
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
        import_file(os.path.join(dh_city.SRC, 'Exports', 'SM_DH_C_wild_grass_b.fbx'), dh_wild.DIR, 'SM_DH_Wild_grass_b', dh_city._options(False))
        unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
        sm = load(dh_wild.DIR + '/SM_DH_Wild_grass_b')
        sm.set_material(0, load('/Game/DragonsHeaven/Materials/M_DH_Wild'))
        ns = sm.get_editor_property('nanite_settings')
        ns.set_editor_property('enabled', False)
        sm.set_editor_property('nanite_settings', ns)
        eal.save_loaded_asset(sm)
        unreal.log('HALL grass %d triangles' % sm.get_num_triangles(0))
    if 'lamp' in what:                                                       # the one lamp that is new, until the city is set down again
        dh_city.lamp_new('guild')
    if 'paint' in what:
        unreal.log('HALL paint %s' % (dh_night.rebuild(('paint',)),))
    if 'calm' in what:
        unreal.log('HALL calm %s' % (dh_night.calm(amount),))
    unreal.log('HALL BROUGHT')


def grass(tag, at=(600, -1800), clump=(-.35, 9.2), hours=(9.5, 17.8)):
    """a clump of the tall grass in the desert, from two metres and from five; clump: where it stands, in metres from her place"""
    import dh_sky_test as sky
    at = (at[0] * 100, at[1] * 100)

    def eye(dist, high):
        def f():
            p.view(dist=100, fov=70)()
            p.R['follow'] = None
            x, y, z = at[0] + clump[0] * 100, at[1] + clump[1] * 100, p.me().get_actor_location().z - 90
            a = unreal.Vector(x + dist * .5, y - dist * .87, z + high)
            p.R['eye'].set_actor_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, unreal.Vector(x, y, z + (95 if dist < 300 else 65))), False, True)
        return f
    s, t = [(.4, lambda: p.cmd('dh.DaySpeed 0')), (1, sky.stand(at)), (3.5, sky.stand(at))], 6.
    for q in hours:
        s.append((t, (lambda q: lambda: p.cmd('dh.Hour %s' % q))(q)))
        for n, d, u in (('near', 240, 175), ('far', 480, 180)):
            s += [(t + .2, eye(d, u)), (t + 2.4, p.pic('grass_%s_%s_%g' % (tag, n, q), 1600, 760))]
            t += 2.8
    go(s + [(t + .3, lambda: p.cmd('dh.DaySpeed 1')), (t + .4, over)])


def cost(tag, views=('out', 'hall', 'left', 'corner'), hour=17.8, turns=2):
    """milliseconds for each view with nobody drawn, so that two states of the hall can be compared"""
    S, s, t = {}, [(.4, lambda: p.cmd('dh.DaySpeed 0')), (.5, lambda: p.cmd('t.MaxFPS 0')), (.6, lambda: p.cmd('dh.Hour %s' % hour)), (.7, lambda: p.cmd('ShowFlag.SkeletalMeshes 0')), (1, stand(views[0]))], 7.
    for _ in range(turns):
        for v in views:
            s += [(t, stand(v)), (t + 1.0, lambda: S.update(t=p.R['t'], n=p.R['frames'])),
                  (t + 4.0, (lambda v: lambda: say('cost %s %s: %.2f ms' % (tag, v, 1000 * (p.R['t'] - S['t']) / (p.R['frames'] - S['n']))))(v))]
            t += 4.1
    go(s + [(t + .1, lambda: p.cmd('ShowFlag.SkeletalMeshes 2')), (t + .2, lambda: p.cmd('dh.DaySpeed 1')), (t + .3, over)])


def swap(old):
    """for cost(): the hall as it was (its file from git, in Saved/HallOld) without the softer paint, or as it is now"""
    import os
    import dh_city
    import dh_scene as ds
    keep = dh_city.SRC
    if old:
        dh_city.SRC = os.path.join(dh_city.PROJ, 'Saved', 'HallOld')
    try:
        dh_city.meshes(only=['SM_DH_C_guild'])
    finally:
        dh_city.SRC = keep
    ds.find('City_Paint_guild_0').set_editor_property('blend_weight', 0.0 if old else 1.0)
    unreal.log('HALL SWAPPED old=%s' % old)
