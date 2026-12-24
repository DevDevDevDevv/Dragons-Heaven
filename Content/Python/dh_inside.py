"""dh_inside.py -- brings the rooms of the Imperial airship and her station into the game. Never while the game plays.

    import dh_inside; dh_inside.queue('ship')        rooms, passages, leaves, stairs, ladders, lifts, vents
                      dh_inside.queue('station')     ground, wall, gates, houses, what stands in the yard
                      dh_inside.left()               how many still wait; dh_inside.DONE says what came of each

One mesh per tick of the editor, so that it answers in between. Only what is newer on the disk than in the game is brought in, unless all=True.
Drawn by ArtCollection/Tools/dh_ship/inside.py and station.py; which piece goes where stands in ship_inside.json and ship_station.json."""
import glob
import json
import os
import unreal
from dhkit import *
import dh_city

BASE = os.path.join(dh_city.PROJ, 'ArtCollection', 'Environment', 'Ship')
SETS = dict(ship=(os.path.join(BASE, 'Inside'), ROOT + '/Ship/Inside', ROOT + '/Ship/Materials/M_DH_Ship'),
            station=(os.path.join(BASE, 'Station'), ROOT + '/Ship/Station', ROOT + '/City/Materials/M_DH_City'))
NOTE = os.path.join(dh_city.PROJ, 'Saved', 'Team', 'inside_imported.json')
STOP = os.path.join(dh_city.PROJ, 'Saved', 'Team', 'inside_stop')              # make this file and the queue ends after the piece it is at
TODO, DONE, CB, BUSY = [], [], [None], [False]


def one(what, n):
    src, dst, paint = SETS[what]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    path = dst + '/' + n
    old = load(path) if eal.does_asset_exist(path) else None
    d = old and old.get_editor_property('asset_import_data')
    if isinstance(d, unreal.FbxStaticMeshImportData):
        d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
    t = unreal.AssetImportTask()                                               # not saved here: each saving waits for the distance field, and it is built anew when the paint changes
    for k, v in dict(filename=os.path.join(src, n + '.fbx'), destination_path=dst, destination_name=n, replace_existing=True, automated=True, save=False, options=dh_city._options(False)).items():
        t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    sm = load(path)
    if not sm:
        return n, 'MISSING'
    if sm.get_material(0) != load(paint):
        unreal.log('dh_inside: %s gets its paint' % n)
        sm.set_material(0, load(paint))
    q = sm.get_editor_property('nanite_settings')
    if not q.get_editor_property('enabled'):
        q.set_editor_property('enabled', True)
        sm.set_editor_property('nanite_settings', q)
    # nobody walks on these: the plan gives the collision, the drawn piece only answers a complex trace
    b = sm.get_editor_property('body_setup')                                   # every value set here builds the distance field anew (5 s), so only what is wrong is set
    if b.get_editor_property('collision_trace_flag') != unreal.CollisionTraceFlag.CTF_USE_DEFAULT:
        b.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    eal.save_loaded_asset(sm)
    return n, len(sm.static_materials)


def _note():
    return json.load(open(NOTE)) if os.path.exists(NOTE) else {}


def queue(what, only=None, all=False):
    src, had = SETS[what][0], _note()
    used = None
    if what == 'station' and not only:                                        # pieces of an earlier plan that nothing stands for any more stay outside
        q = json.load(open(os.path.join(dh_city.PROJ, 'Content', 'DragonsHeaven', 'Data', 'ship_station.json'), encoding='utf-8'))
        used = {e['mesh'] for e in q['pieces']}
    for f in sorted(glob.glob(os.path.join(src, '*.fbx'))):
        n = os.path.splitext(os.path.basename(f))[0]
        if (only and n not in only) or (what, n) in TODO or (used is not None and n not in used and not n.startswith(('SM_DH_T_leaf', 'SM_DH_T_roller'))):
            continue
        if all or only or had.get(what + '/' + n, 0) < os.path.getmtime(f):
            TODO.append((what, n))
    if CB[0] is None and TODO:
        CB[0] = unreal.register_slate_post_tick_callback(_step)
    return len(TODO)


def _step(dt):
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():      # whoever plays is not disturbed: the rest waits until the play is over
        return
    if BUSY[0]:                                                               # an import lets the windows tick while it waits: without this the whole queue would run inside its first piece and the editor would answer nobody
        return
    BUSY[0] = True
    try:
        _next()
    finally:
        BUSY[0] = False


def _next():
    if os.path.exists(STOP):                                                  # a hand on the brake from outside: the editor hardly listens between two pieces
        os.remove(STOP)
        TODO.clear()
    if not TODO:
        unreal.unregister_slate_post_tick_callback(CB[0])
        CB[0] = None
        unreal.log('dh_inside: %d brought in, faults: %s' % (len(DONE), [d for d in DONE if d[1] != 1]))
        return
    if len(DONE) % 12 == 11:
        unreal.SystemLibrary.collect_garbage()                                # raw geometry of what is saved already
    what, n = TODO.pop(0)
    t = os.path.getmtime(os.path.join(SETS[what][0], n + '.fbx'))
    try:
        DONE.append(one(what, n))
        if DONE[-1][1] == 1:
            h = _note()
            h[what + '/' + n] = t
            json.dump(h, open(NOTE, 'w'), indent=0)
    except Exception as ex:
        DONE.append((n, 'FAILED ' + str(ex)))


def left():
    return len(TODO)
