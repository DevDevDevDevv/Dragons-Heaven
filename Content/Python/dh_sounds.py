"""The sounds of blows and of the city, from ArtCollection/Tools/fx_sounds.py.      import dh_sounds; dh_sounds.build()"""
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


def build(names=None):
    for n in names or BLOWS + DEEDS + LOOPS + SHIP[4:]:
        import_file(os.path.join(ART, 'SW_DH_%s.wav' % n), ROOT + '/Audio', 'SW_DH_' + n)
        s = load(ROOT + '/Audio/SW_DH_' + n)
        if n in LOOPS:
            s.set_editor_property('looping', True)
            s.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        eal.save_loaded_asset(s)
        print(n, round(s.get_editor_property('duration'), 2))
