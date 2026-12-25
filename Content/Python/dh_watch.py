"""Avocet's watch: the thing on her wrist, the pictures on its pages, and the start of the game on foot.

    import dh_watch; dh_watch.all()          # mesh, pictures, her Blueprint, the game mode
The model comes from ArtCollection/Tools/wp_watch.py, the pictures from make_watch_art.py (another machine or another thing to carry
only needs its picture there and pictures() here: the pages look for T_DH_Cut_<machine> and T_DH_Item_<item> by name)."""
import glob
import json
import os
import unreal
import dh_vehicle as dv
import dh_character as dc
import dh_weapon as dw
from dhkit import *

ART = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/'
PICS = ROOT + '/Textures/Watch'
AVOCET = dc.DIR + '/BP_DH_Avocet'


def pictures(like='*'):
    for f in sorted(glob.glob(ART + 'UI/Watch/%s.png' % like)):
        n = os.path.basename(f)[:-4]
        t = dv.task(f.replace('\\', '/'), PICS, n)
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI,
                         mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE).items():
            t.set_editor_property(k, v)
        dv.eal.save_loaded_asset(t, False)
        print(n, t.blueprint_get_size_x(), t.blueprint_get_size_y())


def mesh():
    dw.WEAPONS['Watch'] = ('Gear01_Watch', 'Watch', dict(Metal='A', Strap='B'))
    return dw.mesh('Watch')


def wear():
    bp = unreal.load_asset(AVOCET)
    d = unreal.get_default_object(bp.generated_class())
    s = json.load(open(ART + 'Weapons/Exports/SM_Watch.json'))
    d.set_editor_property('watch_bone', s['bone'])
    d.set_editor_property('watch_seat', dw.seat(s))
    d.get_editor_property('watch').set_editor_property('static_mesh', unreal.load_asset(dw.DIR + '/Watch/SM_Watch'))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    dv.eal.save_loaded_asset(bp, False)
    d = unreal.get_default_object(bp.generated_class())
    print('wears', d.get_editor_property('watch').get_editor_property('static_mesh'), d.get_editor_property('watch_seat'))


def on_foot():
    """a new game begins with her alone: the machines are called from the watch"""
    p = ROOT + '/Blueprints/BP_DH_WorldGameMode'
    bp = unreal.load_asset(p)
    unreal.get_default_object(bp.generated_class()).set_editor_property('default_pawn_class', unreal.load_asset(AVOCET).generated_class())
    dv.eal.save_loaded_asset(bp, False)
    print('starts as', unreal.get_default_object(bp.generated_class()).get_editor_property('default_pawn_class'))


def all():
    pictures()
    mesh()
    wear()
    on_foot()
