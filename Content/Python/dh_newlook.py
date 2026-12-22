"""Builds everything the look of the open world hangs on: sky, paint pass, ground. Not while a play session runs.

    import dh_newlook; dh_newlook.build()          # or build('sky'), build('pp'), build('land')"""
import importlib
import unreal
import dh_materials as dm
import dh_ink
import dh_world_mat as wm


def build(*what):
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('stop playing first')
    for m in (dm, dh_ink, wm):
        importlib.reload(m)
    dm.MPC = dm.load(dm.MAT + '/MPC_DH_Weather')
    what = what or ('sky', 'pp', 'land')
    if 'sky' in what:
        dm.make_sky()
    if 'pp' in what:
        wm.make_pp_world()
        wm.make_display_world()
    if 'land' in what:
        wm.build()
        wm.instances()
    print('NEWLOOK built', what)


def show(name='after', *what):
    """ends play, builds, and takes the comparison pictures"""
    import dh_play as p
    import dh_looks as l
    r = {'n': 0}

    def go(dt):
        r['n'] += 1
        if r['n'] == 20:
            unreal.unregister_slate_post_tick_callback(r['h'])
            build(*what)
            l.take(name, first=6.0)
    p.end()
    r['h'] = unreal.register_slate_post_tick_callback(go)
