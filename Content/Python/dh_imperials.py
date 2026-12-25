"""Brings the people of the Imperial airship from ArtCollection/Characters into Unreal: officers, captain, colonel, engineers, stewards, surgeon, guard of
the archive (drawn by ArtCollection/Tools/im_build.py). They are built on the Avocet's skeleton and play her clips; their skin is painted like hers
(M_DH_Face), and their faces keep the shapes that blink and speak.
    import dh_imperials as d; d.all(); d.bodies()"""
import json
import unreal
import dh_vehicle as dv
import dh_character as dc
import dh_ruffians as rf
from dhkit import *

WHO = dict(ImpOfficer='Character07_Officer', ImpCaptain='Character08_Captain', ImpColonel='Character09_Colonel', ImpEngineer='Character10_Engineer', ImpSteward='Character11_Steward', ImpMedic='Character12_Medic',
           ImpGuard='Character13_Guard', ImpGunner='Character14_Gunner', ImpOfficerB='Character07_OfficerB', ImpOfficerC='Character07_OfficerC', ImpEngineerB='Character10_EngineerB', ImpEngineerC='Character10_EngineerC', ImpStewardB='Character11_StewardB')
# who of factions.json wears which of them: with commas between them they are several faces of one kind
UNITS = dict(Guard='ImpGuard', Gunner='ImpGunner', Officer='ImpOfficer,ImpOfficerB,ImpOfficerC', Technician='ImpEngineer,ImpEngineerB,ImpEngineerC', Steward='ImpSteward,ImpStewardB', Medic='ImpMedic', Captain='ImpCaptain', Colonel='ImpColonel')


def model(short, grade=(1.6, 0.98)):
    folder = '%s/Characters/%s' % (ROOT, short)
    tx = dv.textures(WHO[short], folder, src=dc.SRC, small=(), grade=grade)
    face = short not in ('ImpGuard', 'ImpGunner')
    mats = [dv.instance('MI_DH_%s_%s' % (short, s), folder, tx, k, p) for s, k, p in (('Cloth', 'B', 'M_DH_Mech'), ('Gear', 'A', 'M_DH_Mech'), ('Skin', 'A', 'M_DH_Face'))[:3 if face else 2]]
    if face:
        dc.face_tone(mats[2], .70, 1.05)
    m = rf.skeletal(short, folder, morphs=face)
    dv.finish(m, mats, (1.0, 0.36, 0.14))
    dv.skirt(mats[:2], m, 0.12)          # they live on swept decks: hardly any sand on their hems
    print('IMPERIAL', short, [(str(s.material_slot_name), s.material_interface.get_name()) for s in m.materials], m.get_editor_property('skeleton').get_name(), m.get_bounds().box_extent)
    return m


def all(names=None):
    for s in names or WHO:
        model(s)


def bodies():
    """tells factions.json who wears them, once they are all there"""
    lost = [s for s in WHO if not unreal.EditorAssetLibrary.does_asset_exist('%s/Characters/%s/SK_%s' % (ROOT, s, s))]
    if lost:
        print('MISSING', lost)
        return
    import re
    p = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Content/DragonsHeaven/Data/factions.json'
    t = open(p, encoding='utf-8').read()
    for u, b in UNITS.items():
        t, n = re.subn(r'("id": "%s", "faction": "Empire", "name": "[^"]*", "body": ")[^"]*"' % u, lambda m: m.group(1) + b + '"', t)
        print(u, n, b)
    json.loads(t)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
