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
    # close in, and round the guard (av_fist.py)
    Jab_R=(6., K.LIGHT, 0.5, 90., 0.045, 0.40, 'Light_1'),
    Straight_L=(12., K.LIGHT, 1.0, 260., 0.085, 0.80, 'Light_2'),
    Round_R=(12., K.LIGHT, 1.05, 200., 0.085, 0.85, 'Light_1'),
    Elbow_L=(11., K.LIGHT, 1.0, 140., 0.080, 0.80, 'Elbow_R'),
    Elbow_R=(15., K.HEAVY, 1.4, 180., 0.105, 1.00, 'Knee'),
    Knee=(16., K.HEAVY, 1.5, 220., 0.110, 1.05, ''),
    Palm=(13., K.LIGHT, 1.3, 240., 0.090, 0.90, 'Elbow_L'),
    Shoulder=(10., K.HEAVY, 1.9, 560., 0.110, 1.20, ''),
    Heavy_Round=(26., K.HEAVY, 1.8, 460., 0.135, 1.40, ''),
    Heavy_Body=(22., K.HEAVY, 1.5, 260., 0.120, 1.20, 'Heavy_Up'),
    Shove=(2., K.LIGHT, 1.2, 620., 0.050, 0.60, ''),
    # with a gun in the hands, somebody too near for it
    Pistol_Butt=(13., K.HEAVY, 1.2, 220., 0.095, 0.95, ''),
    Pistol_Muzzle=(6., K.LIGHT, 0.8, 160., 0.050, 0.50, 'Butt'),
    Pistol_Shove=(2., K.LIGHT, 1.2, 620., 0.050, 0.60, ''),
    Pistol_Kick=(16., K.HEAVY, 1.7, 520., 0.120, 1.20, ''),
    # the long gun: its stock, its muzzle, the whole of it held across
    Long_Butt=(18., K.HEAVY, 1.6, 320., 0.110, 1.05, ''),
    Long_Muzzle=(8., K.LIGHT, 1.0, 220., 0.060, 0.60, 'Butt'),
    Long_Shove=(3., K.LIGHT, 1.4, 680., 0.055, 0.70, ''),
    Long_Kick=(16., K.HEAVY, 1.7, 520., 0.120, 1.20, ''),
    Finish=(0., K.HEAVY, 0., 0., 0.12, 1.2, ''),
    # down on one knee over somebody who lies there: once for each time he falls
    Ground_Fist=(14., K.LIGHT, 0.1, 30., 0.090, 0.90, ''),
    Ground_Hammer=(24., K.HEAVY, 0.1, 30., 0.120, 1.30, ''),
    # the ward staff used as a spear: the point far off, the butt end and the shaft near
    Spear_Light_1=(15., K.LIGHT, 0.9, 140., 0.070, 0.60, 'Light_2'),
    Spear_Light_2=(9., K.LIGHT, 0.6, 80., 0.050, 0.45, 'Light_3'),
    Spear_Light_3=(15., K.HEAVY, 1.4, 240., 0.090, 0.85, ''),
    Spear_Butt=(10., K.LIGHT, 1.1, 220., 0.070, 0.65, 'Light_1'),
    Spear_Shove=(3., K.LIGHT, 1.2, 620., 0.050, 0.60, ''),
    Spear_Heavy=(24., K.HEAVY, 1.9, 420., 0.120, 1.10, ''),
    Spear_Heavy_Fwd=(30., K.HEAVY, 1.7, 300., 0.130, 1.20, ''),
    Spear_Sweep=(12., K.HEAVY, 2.3, 120., 0.110, 1.00, ''),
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

# from how far off the older bare-handed blows land well, metres between the two middles (av_fist.py writes its own)
GAPS = dict(Light_1=(.78, 1.26), Light_2=(.80, 1.26), Light_3=(.58, 1.00), Light_4=(.92, 1.40), Heavy=(.85, 1.42), Heavy_Up=(.52, .92), Heavy_Fwd=(.95, 1.60))


def clips(names=None):
    sk = unreal.load_asset(dc.DIR + '/SK_Avocet').get_editor_property('skeleton')
    for n in names or book():
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=False, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=True, create_physics_asset=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, automated_import_should_detect_type=False, skeleton=sk).items():
            ui.set_editor_property(k, v)
        a = dv.task('%sA_Avocet_Fight_%s.fbx' % (SRC, n), DIR, 'A_Avocet_Fight_' + n, ui)
        print(n, a and round(a.get_play_length(), 3))


def pairs(names):
    """clips for two (av_pair.py, pair_bake.py): both halves of each, where DHPair looks for them. Their rows are in Data/pairs.json"""
    sk = unreal.load_asset(dc.DIR + '/SK_Avocet').get_editor_property('skeleton')
    for n in [k + '_' + x for x in names for k in ('Pair', 'Paired')]:
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=False, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=True, create_physics_asset=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, automated_import_should_detect_type=False, skeleton=sk).items():
            ui.set_editor_property(k, v)
        a = dv.task('%sA_Avocet_%s.fbx' % (SRC, n), DIR, 'A_Avocet_' + n, ui)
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
    # the spear stands, guards, steps, gives way and falls as the hook does: the same clips under its own names
    all_ = dict(book())
    all_.update({'Spear_' + n[5:]: dict(b, clip_=n) for n, b in list(all_.items()) if n.startswith('Hook_') and 'Spear_' + n[5:] not in all_ and 'Spear_Light_1' in all_})
    # with something to throw in her hand she stands and falls as with the pistol
    all_.update({'Bomb_' + n[7:]: dict(b, clip_=n) for n, b in list(all_.items()) if n.startswith('Pistol_') and 'Bomb_' + n[7:] not in all_ and 'Bomb_Throw' in all_})
    for n, b in all_.items():
        m = unreal.DHMove()
        mk = b['marks']
        vals = dict(name=n, clip=unreal.load_asset('%s/A_Avocet_Fight_%s' % (DIR, b.get('clip_', n))), length=b['length'], loop=b['loop'], travel_rate=b['fps'],
                    travel=[unreal.Vector2D(x, y) for x, y in b['travel']], speed=b.get('speed', 0.) * 100.,
                    hit_start=mk.get('hit0', 0.), hit_end=mk.get('hit1', 0.), chain=mk.get('chain', 0.), free=mk.get('free', b['length']),
                    safe_start=mk.get('safe0', 0.), safe_end=mk.get('safe1', 0.),
                    limb=b.get('limb', 'None'), reach=b.get('reach', 0.) * 100., height=b.get('height', 0.) * 100.,
                    path=[unreal.Vector(*q) for q in b.get('path', [])], path2=[unreal.Vector(*q) for q in b.get('path2', [])],
                    radius=b.get('radius', 0.) * 100., react=b.get('react', 'None'), tool=b.get('tool_', 'None') or 'None', near=b.get('near', GAPS.get(n, (0., 0.))[0]) * 100., far=b.get('far', GAPS.get(n, (0., 0.))[1]) * 100., kill=mk.get('kill', 0.), branch=b.get('branch', 'None'), marks={k: float(v) for k, v in mk.items()})
        if n in BLOWS or b.get('clip_') in BLOWS:
            d, kind, st, push, stop, shake, nxt = BLOWS.get(n) or BLOWS[b['clip_']]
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
