"""The pictures of furniture and homes for the Joiner's House and the watch.

    import dh_furnish_shop as f;  f.pictures()        # those not in the project yet, or f.pictures(True) for all of them again
They are made by ArtCollection/Tools/make_home_art.py. The shop's building comes with the city: dh_city."""
import glob
import json
import os
import unreal
import dh_vehicle as dv
from dh_watch import ART, PICS


def pictures(again=False, only=None):
    n = 0
    for f in sorted(glob.glob(ART + 'UI/Watch/T_DH_Item_Fur*.png') + glob.glob(ART + 'UI/Watch/T_DH_Item_Home*.png')):
        name = os.path.basename(f)[:-4]
        if (only and name[10:] not in only) or (not again and not only and dv.eal.does_asset_exist(PICS + '/' + name)):
            continue
        t = dv.task(f.replace('\\', '/'), PICS, name)
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI,
                         mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE).items():
            t.set_editor_property(k, v)
        dv.eal.save_loaded_asset(t, False)
        n += 1
    print('pictures of furniture and homes brought in:', n)
    missing()


def more(*names):
    """pictures by their names, whatever they show: more("T_DH_Part_DragonCowl", ...)"""
    for name in names:
        t = dv.task((ART + "UI/Watch/%s.png" % name).replace("\\", "/"), PICS, name)
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI,
                         mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE).items():
            t.set_editor_property(k, v)
        dv.eal.save_loaded_asset(t, False)
        print("brought in", name)


def missing():
    """what the shop would show without a picture or without a mesh"""
    D = unreal.Paths.project_content_dir() + 'DragonsHeaven/Data/'
    P = json.load(open(D + 'furniture.json', encoding='utf8'))['pieces']
    H = json.load(open(D + 'homes.json', encoding='utf8'))['homes']
    print('without a picture:', [q['id'] for q in P + H if not dv.eal.does_asset_exist(PICS + '/T_DH_Item_' + q['id'])])
    print('without a mesh:', [q['id'] for q in P if not dv.eal.does_asset_exist(q['mesh'].split('.')[0])])
