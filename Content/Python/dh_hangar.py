"""The hangar behind the pages Mech and Upgrades: the bay, what is seen through its gate, and the pictures of the parts.

    import dh_hangar; dh_hangar.all()
The meshes come from ArtCollection/Tools/dh_city/cityhangar.py (make_city.py "meshes hangarbay,hangarview"), the pictures from make_part_art.py.
Light and views stand in Content/DragonsHeaven/Data/hangar.json and are read each time the pages open."""
import glob
import os
import unreal
import dh_city as c
import dh_materials as dm
import dh_vehicle as dv
from dhkit import *

MEL = unreal.MaterialEditingLibrary


def view_material():
    """a painted background: the colours as they are, whatever the light"""
    m = new_material('M_DH_HangarView', c.CITY + '/Materials', shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    g = dm.M(m)
    e = g.custom('return pow(max(VC.rgb, 0.0), 2.2);', [('VC', g.node(unreal.MaterialExpressionVertexColor))], desc='DH Hangar View')
    g.out(e, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    g.done()
    return m


def meshes():
    m = view_material()
    print(c.meshes(only=['SM_DH_C_hangarbay', 'SM_DH_C_hangarview']))
    sm = unreal.load_asset(c.CITY + '/Meshes/SM_DH_C_hangarview')
    sm.set_material(0, m)
    n = sm.get_editor_property('nanite_settings')
    n.set_editor_property('enabled', False)                                 # flat sheets a hand's breadth apart: nothing to gain, and they must not be simplified
    sm.set_editor_property('nanite_settings', n)
    dv.eal.save_loaded_asset(sm)


def pictures():
    import dh_watch as w
    for f in sorted(glob.glob(w.ART + 'UI/Watch/T_DH_Part_*.png')):
        n = os.path.basename(f)[:-4]
        t = dv.task(f.replace('\\', '/'), w.PICS, n)
        for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_EDITOR_ICON, lod_group=unreal.TextureGroup.TEXTUREGROUP_UI,
                         mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE).items():
            t.set_editor_property(k, v)
        dv.eal.save_loaded_asset(t, False)
        print(n, t.blueprint_get_size_x())


def all():
    meshes()
    pictures()
