"""dh_crew_import.py -- everything the crew of the airship needs, in one go: twelve figures, the movements of their duties, sounds, what they hold.
Never while the game plays.
    import dh_crew_import as c; c.go()      c.left() says how many steps still wait, c.DONE what came of each
One step per tick of the editor, so that it answers in between."""
import glob
import os
import time
import traceback
import unreal
import dh_character
import dh_imperials
import dh_inside
import dh_sounds

TODO, DONE, CB, BUSY = [], [], [None], [False]


def go(what=('figures', 'moves', 'sounds', 'hands')):
    if 'figures' in what:
        TODO.extend((s, lambda s=s: dh_imperials.model(s) and 1) for s in dh_imperials.WHO)
    if 'moves' in what:
        for f in sorted(glob.glob(os.path.join(dh_character.SRC, 'Exports', 'A_Avocet_Duty_*.fbx'))):
            n = os.path.basename(f)[9:-4]
            TODO.append((n, lambda n=n: _move(n)))
    if 'sounds' in what:
        TODO.append(('sounds', lambda: dh_sounds.build(['Radio', 'Siren'] + dh_sounds.ROOMS) or 1))
    if 'hands' in what:
        for n in ('hand_crate', 'hand_stack', 'hand_board'):
            TODO.append((n, lambda n=n: dh_inside.one('station', 'SM_DH_T_' + n)))
    if CB[0] is None:
        CB[0] = unreal.register_slate_post_tick_callback(_step)
    return len(TODO)


def _move(n):
    dh_character.animations([n])
    a = unreal.load_asset(dh_character.DIR + '/Animations/A_Avocet_' + n)
    if a:
        unreal.EditorAssetLibrary.save_loaded_asset(a, False)
    return a and round(a.get_play_length(), 2)


def _step(dt):
    if BUSY[0]:
        return
    BUSY[0] = True
    try:
        if not TODO:
            unreal.unregister_slate_post_tick_callback(CB[0])
            CB[0] = None
            unreal.log('dh_crew_import: %d steps, faults: %s' % (len(DONE), [d[0] for d in DONE if not d[1] or str(d[1]).startswith('FAILED')]))
            return
        n, f = TODO.pop(0)
        t = time.time()
        try:
            r = f()
        except Exception:
            r = 'FAILED ' + traceback.format_exc()[-400:]
        DONE.append((n, r, round(time.time() - t, 1)))
        if len(DONE) % 6 == 0:
            unreal.SystemLibrary.collect_garbage()
    finally:
        BUSY[0] = False


def left():
    return len(TODO)
