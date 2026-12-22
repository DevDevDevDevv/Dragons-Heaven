"""What the main menu is made of: the painted title, paper and brush stroke, and its three sounds. The menu itself is DHTitleSubsystem and SDHTitleMenu.

    import dh_title; dh_title.build()          # after ArtCollection/Tools/dh_env/gen_title.py and fx_sounds.py have written their files"""
import os
import unreal
from dhkit import *

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'ArtCollection')


def build():
    for n in ('Name', 'Paper', 'Swash'):
        import_texture(os.path.join(ART, 'Presentation', 'Title', 'T_DH_Title%s.png' % n), name='T_DH_Title' + n)
        t = load(ROOT + '/Textures/T_DH_Title' + n)
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI,
                         mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SHARPEN2 if n == 'Name' else unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
                         address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP, never_stream=True, power_of_two_mode=unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO).items():
            t.set_editor_property(k, v)
        eal.save_loaded_asset(t)
    for n in ('PaperOpen', 'PaperClose', 'PenTick'):
        import_file(os.path.join(ART, 'FX', 'Sounds', 'SW_DH_%s.wav' % n), ROOT + '/Audio', 'SW_DH_' + n)
    print('TITLE built')
