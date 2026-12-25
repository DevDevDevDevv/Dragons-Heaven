"""The sounds of blows and of the city, from ArtCollection/Tools/fx_sounds.py.      import dh_sounds; dh_sounds.build()
The new ones: dh_sounds.second()"""
import os
import unreal
from dhkit import *

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'ArtCollection', 'FX', 'Sounds')
BLOWS = 'HitLight1 HitLight2 HitLight3 HitHeavy1 HitHeavy2 HitGuard HitHook SwingLight SwingHeavy BodyFall'.split()
DEEDS = 'Parry TramBell TramDoor TramChime DoorOpen DoorShut FootPistol FootGun FootRepeater'.split()
LOOPS = 'LoopCrowd LoopMarket LoopWorks LoopWater LoopTram LoopWind LoopStorm LoopLift LoopSkim LoopShip LoopShipIn LoopRain VoiceOld VoiceYoung'.split()
ROOMS = 'LoopEngine LoopLab LoopWires LoopClock LoopMess LoopSteam LoopGramophone'.split()         # what is heard in the rooms of the airship (ship_sounds.json)
LOOPS += ROOMS
SHIP = 'LoopShip LoopShipIn VoiceOld VoiceYoung ShipLift ShipLand ShipHorn Radio Siren Thunder'.split()


# the second generation (fx_sounds2.py, 24 December): every file it writes, with all its takes
def second():
    import re
    src = open(os.path.join(ART, '..', '..', 'Tools', 'fx_sounds2.py'), encoding='utf-8').read()
    got = []
    for deco, n in re.findall(r'^@(snd\([^\n]*\)|loop)\ndef (\w+)', src, re.M):
        takes = int(re.match(r'snd\((\d+)', deco).group(1)) if deco != 'loop' else 1
        got += [n + ('_%d' % (i + 1) if i else '') for i in range(takes)]
        if deco == 'loop' and n not in LOOPS:
            LOOPS.append(n)
    build(got)
    return len(got)


def build(names=None):
    for n in names or BLOWS + DEEDS + LOOPS + SHIP[4:]:
        import_file(os.path.join(ART, 'SW_DH_%s.wav' % n), ROOT + '/Audio', 'SW_DH_' + n)
        s = load(ROOT + '/Audio/SW_DH_' + n)
        if n in LOOPS:
            s.set_editor_property('looping', True)
            s.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        eal.save_loaded_asset(s)
        print(n, round(s.get_editor_property('duration'), 2))
