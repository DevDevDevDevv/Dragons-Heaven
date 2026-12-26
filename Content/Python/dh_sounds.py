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
def second(tool='fx_sounds2.py'):
    import re
    src = open(os.path.join(ART, '..', '..', 'Tools', tool), encoding='utf-8').read()
    got = []
    for deco, n in re.findall(r'^@(snd\([^\n]*\)|loop)\ndef (\w+)', src, re.M):
        takes = int(re.match(r'snd\((\d+)', deco).group(1)) if deco != 'loop' else 1
        got += [n + ('_%d' % (i + 1) if i else '') for i in range(takes)]
        if deco == 'loop' and n not in LOOPS:
            LOOPS.append(n)
    build(got)
    return len(got)


# machines in motion and the finishing blows of the mechs (fx_drive.py, 25 December)
def drive():
    return second('fx_drive.py')


def due(names):
    """what is really new. A sound that has been played since the editor began is held for good by the game (FDHStock), and importing over it ends
    Unreal at once ("!IsRooted"): such a one is left out and named, to be imported after the next start"""
    out, held = [], []
    for n in names:
        wav = os.path.join(ART, 'SW_DH_%s.wav' % n)
        new = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), 'DragonsHeaven/Audio/SW_DH_%s.uasset' % n)
        if os.path.exists(new) and os.path.getmtime(new) >= os.path.getmtime(wav):
            continue
        (held if unreal.find_object(None, '/Game/DragonsHeaven/Audio/SW_DH_%s.SW_DH_%s' % (n, n)) else out).append(n)
    if held:
        unreal.log_warning('IN USE, not imported, start Unreal anew first: %s' % ' '.join(held))
    return out


def build(names=None):
    for n in due(names or BLOWS + DEEDS + LOOPS + SHIP[4:]):
        import_file(os.path.join(ART, 'SW_DH_%s.wav' % n), ROOT + '/Audio', 'SW_DH_' + n)
        s = load(ROOT + '/Audio/SW_DH_' + n)
        if n in LOOPS:
            s.set_editor_property('looping', True)
            s.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        eal.save_loaded_asset(s)
        print(n, round(s.get_editor_property('duration'), 2))


# how loud a recording is played, on top of what the game asks for: measured in play (dh_sound_test, snd_heard.py). Needs no import and no build.
LOUDER = (('ClashStrain', 0.6), ('ClashHit', 1.25), ('ClashWon', 1.2), ('FistHit', 1.35), ('GuardBreak', 1.2), ('MechParry', 1.2), ('FootPistol', 1.9), ('FootRepeater', 1.6), ('FootGun', 1.8), ('ShotPast', 1.3), ('Shot', 1.25), ('SkimStart', 2.6), ('SkimBurst', 1.7), ('BoostStart', 1.6), ('Jump', 1.5),
    ('FootCourier', 1.7), ('FootMarshal', 1.6), ('FootDromedary', 1.6), ('FootSweeper', 1.7), ('FootLongreach', 1.7), ('FootLevy', 1.5), ('GunAuto', 1.4), ('GunShell', 1.5), ('GunMortar', 1.5), ('GunSiege', 1.5), ('Missile', 1.3), ('Blast', 1.4), ('BlowHeavy', 1.2), ('Blow', 1.6), ('On', 2.4), ('Swing', 0.8), ('MoveAir', 0.8), ('Take', 1.4))


def loud():
    n = 0
    folder = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), 'DragonsHeaven/Audio')
    for f in sorted(os.listdir(folder)):
        name = f[6:-7]
        v = next((v for k, v in LOUDER if f.startswith('SW_DH_') and name.startswith(k)), None)
        s = load(ROOT + '/Audio/' + f[:-7]) if v and name != 'On' else None
        if s and abs(s.get_editor_property('volume') - v) > 0.01:
            s.set_editor_property('volume', v)
            eal.save_loaded_asset(s)
            n += 1
    return n
