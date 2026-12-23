"""Brings the fighting clips into Unreal: one animation for each clip of ArtCollection/Tools/av_fight.py, and the move set that tells
the game what each is for. Timing and travel come from the list the clip tool writes beside the clips; what a blow does when it lands
is set here, in BLOWS.

    import dh_fight; dh_fight.all()
"""
import json
import unreal
import dh_vehicle as dv
import dh_character as dc
from dhkit import *

SRC = dc.SRC + 'Exports/'
DIR = dc.DIR + '/Fight'
SET = 'DA_DH_Avocet_Moves'
K = unreal.DHHitKind
# name: damage, kind, stagger (1 throws off balance, 2 knocks down), push in cm/s, seconds both hang still, camera jolt, the blow that follows
BLOWS = dict(
    Light_1=(7., K.LIGHT, 0.6, 120., 0.050, 0.45, 'Light_2'),
    Light_2=(9., K.LIGHT, 0.75, 160., 0.065, 0.60, 'Light_3'),
    Light_3=(13., K.LIGHT, 1.1, 260., 0.090, 0.90, 'Light_4'),
    Light_4=(17., K.HEAVY, 1.5, 380., 0.115, 1.15, ''),
    # held in view, she slips to a side or gives ground with her first blow, and goes on from the hip that has just come round
    Light_L=(10., K.LIGHT, 1.0, 150., 0.075, 0.70, 'Light_2'),
    Light_R=(11., K.LIGHT, 1.0, 200., 0.075, 0.75, 'Light_3'),
    Light_B=(6., K.LIGHT, 0.6, 170., 0.045, 0.40, 'Light_2'),
    Heavy=(24., K.HEAVY, 1.6, 420., 0.130, 1.40, 'Light_3'),
    Heavy_Up=(21., K.HEAVY, 1.7, 330., 0.125, 1.30, ''),
    Heavy_Fwd=(18., K.HEAVY, 2.1, 520., 0.140, 1.45, 'Light_1'),
    # the salvage hook: slower and longer than a fist, and every blow of it throws off balance. What follows is named as with bare hands
    Hook_Light_1=(12., K.LIGHT, 0.8, 100., 0.070, 0.55, 'Light_2'),
    Hook_Light_2=(14., K.LIGHT, 1.0, 170., 0.080, 0.65, 'Light_3'),
    Hook_Light_3=(20., K.HEAVY, 1.4, 340., 0.100, 0.85, ''),
    Hook_Heavy=(34., K.HEAVY, 2.2, 420., 0.140, 1.25, ''),
    Hook_Heavy_Fwd=(22., K.HEAVY, 2.3, 200., 0.130, 1.10, ''),
    Hook_Finish=(0., K.HEAVY, 0., 0., 0.200, 1.50, ''),
)


def book():
    return json.load(open(SRC + 'A_Avocet_Fight.json'))


def clips(names=None):
    sk = unreal.load_asset(dc.DIR + '/SK_Avocet').get_editor_property('skeleton')
    for n in names or book():
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=False, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=True, create_physics_asset=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, automated_import_should_detect_type=False, skeleton=sk).items():
            ui.set_editor_property(k, v)
        a = dv.task('%sA_Avocet_Fight_%s.fbx' % (SRC, n), DIR, 'A_Avocet_Fight_' + n, ui)
        print(n, a and round(a.get_play_length(), 3))


def moves():
    p = '%s/%s' % (DIR, SET)
    if dv.eal.does_asset_exist(p):
        ms = unreal.load_asset(p)
    else:
        f = unreal.DataAssetFactory()
        f.set_editor_property('data_asset_class', unreal.DHMoveSet)
        ms = dv.tools.create_asset(SET, DIR, unreal.DHMoveSet, f)
    out = []
    for n, b in book().items():
        m = unreal.DHMove()
        mk = b['marks']
        vals = dict(name=n, clip=unreal.load_asset('%s/A_Avocet_Fight_%s' % (DIR, n)), length=b['length'], loop=b['loop'], travel_rate=b['fps'],
                    travel=[unreal.Vector2D(x, y) for x, y in b['travel']], speed=b.get('speed', 0.) * 100.,
                    hit_start=mk.get('hit0', 0.), hit_end=mk.get('hit1', 0.), chain=mk.get('chain', 0.), free=mk.get('free', b['length']),
                    safe_start=mk.get('safe0', 0.), safe_end=mk.get('safe1', 0.),
                    limb=b.get('limb', 'None'), reach=b.get('reach', 0.) * 100., height=b.get('height', 0.) * 100.,
                    path=[unreal.Vector(*q) for q in b.get('path', [])], path2=[unreal.Vector(*q) for q in b.get('path2', [])],
                    radius=b.get('radius', 0.) * 100., react=b.get('react', 'None'), kill=mk.get('kill', 0.), branch=b.get('branch', 'None'), marks={k: float(v) for k, v in mk.items()})
        if n in BLOWS:
            d, kind, st, push, stop, shake, nxt = BLOWS[n]
            vals.update(damage=d, kind=kind, stagger=st, push=push, hit_stop=stop, shake=shake, next=nxt or 'None')
        for k, v in vals.items():
            m.set_editor_property(k, v)
        out.append(m)
    ms.set_editor_property('moves', out)
    dv.eal.save_loaded_asset(ms, False)
    print(SET, len(out), 'moves')
    return ms


def wire():
    """the Avocet's animation names the set; everyone on her skeleton shares it"""
    ab = unreal.load_asset(dc.DIR + '/ABP_DH_Avocet')
    c = unreal.get_default_object(ab.generated_class())
    c.set_editor_property('moves', unreal.load_asset('%s/%s' % (DIR, SET)))
    unreal.BlueprintEditorLibrary.compile_blueprint(ab)
    dv.eal.save_loaded_asset(ab, False)
    print('moves on', ab.get_name(), unreal.get_default_object(ab.generated_class()).get_editor_property('moves'))


def all():
    clips()
    moves()
    wire()
