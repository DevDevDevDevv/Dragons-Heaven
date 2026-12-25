"""Brings the Avocet from ArtCollection/Characters into Unreal: textures, materials, skeletal mesh with detail levels and face
shapes, animation clips, Animation Blueprint, character Blueprint."""
import unreal
import dh_vehicle as dv
from dhkit import *

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Characters/'
DIR = ROOT + '/Characters/Avocet'
CLIPS = ['Idle', 'Idle_Instruments', 'Walk', 'Run', 'Sprint', 'Jump', 'Fall', 'Land', 'Sit', 'Sit_Left', 'Sit_Right']
# sitting on benches, leaning on walls and railings, standing about: drawn in ArtCollection/Tools/av_rest.py
REST = ['Sit_In', 'Sit_A', 'Sit_B', 'Sit_C', 'Sit_D', 'Wall_In', 'Wall_A', 'Wall_B', 'Rail_In', 'Rail_A', 'Rail_B', 'Stand_A', 'Stand_B',
        'Sit_LieInL', 'Sit_LieInR', 'Sit_LieL', 'Sit_LieR']
# behind a wall: drawn in ArtCollection/Tools/av_cover.py
COVER = [n + '_' + s for n in ('Low', 'LowGo', 'LowPeek', 'High', 'HighGo', 'HighPeek') for s in 'LR'] + ['Gun']
# low, behind somebody, at a lock, in a shaft, on a ladder: drawn in ArtCollection/Tools/av_sneak.py
SNEAK = ['Idle', 'Go', 'Crawl', 'CrawlIdle', 'In', 'Lock', 'Climb', 'Take', 'Taken', 'Haul', 'HaulGo', 'Lift', 'Hauled', 'Lain', 'Open', 'Search', 'PullUp', 'Vault', 'Scurry', 'TakeHold', 'TakenHold', 'TakeKick', 'TakenKick', 'TakeThrow', 'TakenThrow'] + [k + w for w in ('Side', 'SideR', 'Wall', 'Low', 'Shaft') for k in ('Take', 'Taken')]


def model(grade=(1.6, 0.98)):
    tx = dv.textures('Character01_Avocet', DIR, src=SRC, small=(), grade=grade)
    # the face is painted like a cel: skin and eyes carry their own light (M_DH_Face) and keep one clean tone
    mats = [dv.instance('MI_DH_Avocet_' + s, DIR, tx, 'A' if s in ('Skin', 'Hair', 'Eyes') else 'B', 'M_DH_Face' if s in ('Skin', 'Eyes') else 'M_DH_Mech')
            for s in ('Skin', 'Hair', 'Eyes', 'Cloth', 'Gear')]
    face_tone(mats[0])
    m = dv.skeletal('Avocet', DIR, src=SRC, morphs=True)
    dv.finish(m, mats, (1.0, 0.42, 0.16))
    dv.skirt(mats, m, 0.35)
    print('face shapes', [str(x) for x in m.get_all_morph_target_names()] if hasattr(m, 'get_all_morph_target_names') else '')
    return m


def face_tone(mi, sat=0.66, gain=1.10):
    """skin as a cel painter mixes it: a light peach, less saturated than the graded textures of clothes and gear"""
    dv.MEL.set_material_instance_scalar_parameter_value(mi, 'Sat', sat)
    dv.MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(gain, gain, gain, 1.0))
    dv.MEL.update_material_instance(mi)
    dv.eal.save_loaded_asset(mi, False)


def animations(clips=None):
    sk = unreal.load_asset(DIR + '/SK_Avocet').get_editor_property('skeleton')
    for c in clips or CLIPS + ['Rest_' + n for n in REST]:
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=False, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=True, create_physics_asset=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, automated_import_should_detect_type=False, skeleton=sk).items():
            ui.set_editor_property(k, v)
        a = dv.task('%sExports/A_Avocet_%s.fbx' % (SRC, c), DIR + '/Animations', 'A_Avocet_' + c, ui)
        print(c, a and round(a.get_play_length(), 3))


def rest():
    """tells her Blueprint which clips she sits and leans with"""
    bp = unreal.load_asset(DIR + '/BP_DH_Avocet')
    c = unreal.get_default_object(bp.generated_class())
    c.get_editor_property('rest').set_editor_property('clips', {n: clip('Rest_' + n) for n in REST})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    print('rest clips', len(unreal.get_default_object(bp.generated_class()).get_editor_property('rest').get_editor_property('clips')))


def cover():
    """the clips she takes cover with: brought in, and told to her Blueprint"""
    animations(['Cover_' + n for n in COVER])
    bp = unreal.load_asset(DIR + '/BP_DH_Avocet')
    c = unreal.get_default_object(bp.generated_class())
    c.get_editor_property('cover').set_editor_property('clips', {n: clip('Cover_' + n) for n in COVER})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    print('cover clips', len(unreal.get_default_object(bp.generated_class()).get_editor_property('cover').get_editor_property('clips')))


def sneak():
    """the clips she goes unnoticed with: brought in, and told to her Blueprint"""
    animations(['Sneak_' + n for n in SNEAK])
    bp = unreal.load_asset(DIR + '/BP_DH_Avocet')
    c = unreal.get_default_object(bp.generated_class())
    c.get_editor_property('sneak').set_editor_property('clips', {n: clip('Sneak_' + n) for n in SNEAK})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    print('sneak clips', len(unreal.get_default_object(bp.generated_class()).get_editor_property('sneak').get_editor_property('clips')))


def clip(n):
    return unreal.load_asset('%s/Animations/A_Avocet_%s' % (DIR, n))


def blueprints():
    sk = unreal.load_asset(DIR + '/SK_Avocet').get_editor_property('skeleton')
    p = DIR + '/ABP_DH_Avocet'
    if eal.does_asset_exist(p):
        ab = unreal.load_asset(p)
    else:
        f = unreal.AnimBlueprintFactory()
        f.set_editor_property('target_skeleton', sk)
        f.set_editor_property('parent_class', unreal.DHAvocetAnimInstance)
        ab = dv.tools.create_asset('ABP_DH_Avocet', DIR, unreal.AnimBlueprint, f)
    unreal.BlueprintEditorLibrary.compile_blueprint(ab)
    c = unreal.get_default_object(ab.generated_class())
    for k, n in dict(idle='Idle', idle_instruments='Idle_Instruments', walk='Walk', run='Run', sprint='Sprint', jump='Jump', fall='Fall', land='Land', sit='Sit', sit_left='Sit_Left', sit_right='Sit_Right').items():
        c.set_editor_property(k, clip(n))
    unreal.BlueprintEditorLibrary.compile_blueprint(ab)
    eal.save_loaded_asset(ab, False)
    bp = dv.blueprint('BP_DH_Avocet', DIR, unreal.DHAvocet)
    c = unreal.get_default_object(bp.generated_class())
    m = c.get_editor_property('mesh')
    m.set_editor_property('skeletal_mesh_asset', unreal.load_asset(DIR + '/SK_Avocet'))
    m.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_BLUEPRINT)
    m.set_editor_property('anim_class', ab.generated_class())
    # the dark patch under her feet: the code only moves it, its flat mesh and its paint are set here
    g = c.get_editor_property('ground_shadow')
    if isinstance(g, unreal.StaticMeshComponent):
        g.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane'))
        g.set_editor_property('override_materials', [unreal.load_asset('/Game/DragonsHeaven/Materials/M_DH_GroundShadow')])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    return ab, bp
