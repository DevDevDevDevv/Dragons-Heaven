"""What a shot looks like, by the kind of weapon and by what it meets: flashes, impacts and the marks that stay.

build() makes everything (editor, no play running). C++: FDHImpact::Shot, Landed, LandedOn (DHImpact.cpp)."""
import unreal
from dhkit import *
import dh_fx
import dh_blast
from dh_fx import Sys, SAND, PALE, FADE, FADE_FAST, _burst
from dh_fire import one, burst_cone, W1, HOT, SMOKE
from dh_materials import MEL, MP

F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
STONE, STONE_LIGHT = dh_fx._lin('#CDBFA2'), dh_fx._lin('#F1E6CC')
WOOD, WOOD_LIGHT = dh_fx._lin('#8A5A34'), dh_fx._lin('#DDB27C')
CLOTH = dh_fx._lin('#D8C7A8')
SPARK = (3.4, 1.9, 0.62, 1.0)

# a small hole with a chipped edge: never round, never the same twice (it is turned at random)
MARK = r'''
float2 p = UV * 2 - 1;
float r = length(p), t = atan2(p.y, p.x) / 6.2831853;
#define TRI(x) (abs(frac(x) * 2 - 1))
float chip = 0.40 + 0.24 * TRI(t * 5 + 0.13) + 0.16 * TRI(t * 11 + 0.41) + 0.10 * TRI(t * 23 + 0.77);
float bore = 0.19 + 0.07 * TRI(t * 3 + 0.2) + 0.05 * TRI(t * 8 + 0.55);
float hole = 1 - smoothstep(bore - 0.02, bore + 0.02, r);
float inner = 1 - smoothstep(bore + 0.06, bore + 0.16, r + 0.08 * TRI(t * 9));
float rim = 1 - smoothstep(chip * Reach - 0.03, chip * Reach, r);
'''


# ---------------------------------------------------------------- flashes. NS_DH_MuzzleLight is left to the vehicles
def flash_ball():
    """a pistol or a carbine: a small star, a lick of fire, a few thin puffs"""
    s = Sys('NS_DH_FlashBall', True)
    one(s, 'Star', 1, (0.03, 0.05), (48, 72), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 5, (0.04, 0.09), W1, (9, 21), (350, 1500), 7, 5.0, (0.7, 1.1, 0.9), 'M_DH_FireCel', fade=HOT, radius=0.8)
    burst_cone(s, 'Smoke', 3, (0.25, 0.5), SMOKE + (0.18,), (5, 11), (220, 850), 9, 3.4, (0.6, 1.5, 2.1), 'M_DH_DustCel', radius=0.8)
    return s.finish()


def flash_heavy():
    """a large round: a short wide tongue and a breath of smoke"""
    s = Sys('NS_DH_FlashHeavy', True)
    one(s, 'Star', 1, (0.04, 0.06), (72, 104), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 7, (0.05, 0.11), W1, (16, 40), (400, 1700), 10, 5.0, (0.7, 1.2, 1.0), 'M_DH_FireCel', fade=HOT, radius=1.5)
    burst_cone(s, 'Smoke', 5, (0.3, 0.6), SMOKE + (0.2,), (8, 17), (220, 900), 11, 3.4, (0.6, 1.5, 2.1), 'M_DH_DustCel', radius=1.5)
    return s.finish()


def flash_scrap():
    """a handful of scrap: a broad cone, many sparks, more smoke than fire"""
    s = Sys('NS_DH_FlashScrap', True)
    one(s, 'Star', 1, (0.04, 0.06), (74, 106), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 9, (0.04, 0.10), W1, (14, 36), (300, 1300), 24, 5.5, (0.7, 1.2, 1.0), 'M_DH_FireCel', fade=HOT, radius=2.0)
    burst_cone(s, 'Sparks', 12, (0.10, 0.26), SPARK, (2, 8, 4, 26), (700, 2100), 20, 2.4, (1, 1, .3), None, gravity=(0, 0, -400), streak=True, radius=1.5)
    burst_cone(s, 'Smoke', 7, (0.3, 0.7), SMOKE + (0.2,), (8, 19), (220, 900), 20, 3.4, (0.6, 1.5, 2.2), 'M_DH_DustCel', radius=2.0)
    return s.finish()


def flash_long():
    """a long barrel: a thin straight tongue"""
    s = Sys('NS_DH_FlashLong', True)
    one(s, 'Star', 1, (0.03, 0.05), (55, 85), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 7, (0.04, 0.09), W1, (10, 22), (700, 2600), 4, 5.0, (0.7, 1.1, 0.9), 'M_DH_FireCel', fade=HOT, radius=0.8)
    burst_cone(s, 'Smoke', 4, (0.3, 0.55), SMOKE + (0.2,), (6, 13), (260, 1100), 6, 3.4, (0.6, 1.5, 2.1), 'M_DH_DustCel', radius=0.8)
    return s.finish()


def flash_flare():
    """the signal pistol: slow red fire and embers that fall"""
    s = Sys('NS_DH_FlashFlare', True)
    one(s, 'Star', 1, (0.06, 0.09), (80, 120), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 6, (0.08, 0.18), (1.2, 0.72, 0.62, 1.0), (16, 38), (200, 900), 14, 4.5, (0.7, 1.2, 1.1), 'M_DH_FireCel', fade=HOT, radius=1.5)
    burst_cone(s, 'Embers', 9, (0.25, 0.6), (3.2, 0.9, 0.4, 1.0), (2, 7, 3, 16), (200, 800), 26, 1.6, (1, 1, .3), None, gravity=(0, 0, -520), streak=True, radius=1.5)
    burst_cone(s, 'Smoke', 5, (0.4, 0.8), SMOKE + (0.24,), (9, 18), (200, 760), 16, 3.2, (0.6, 1.5, 2.2), 'M_DH_DustCel', radius=1.5)
    return s.finish()


# ---------------------------------------------------------------- impacts, all sprayed along +X
def hit_sand():
    """a plume that stands for a moment and falls back"""
    s = Sys('NS_DH_HitSand', True)
    burst_cone(s, 'Plume', 6, (0.35, 0.75), SAND + (0.62,), (16, 40), (120, 620), 15, 3.2, (0.5, 1.3, 1.8), 'M_DH_DustCel', gravity=(-160, 0, 0), radius=4.0)
    burst_cone(s, 'Grains', 12, (0.25, 0.6), PALE + (0.95,), (2, 10, 5, 30), (260, 880), 26, 0.8, (1, 1, .5), None, gravity=(-980, 0, 0), streak=True, radius=4.0)
    return s.finish()


def hit_stone():
    """a pale puff out of the plaster and a few chips; one spark at most"""
    s = Sys('NS_DH_HitStone', True)
    burst_cone(s, 'Puff', 4, (0.25, 0.55), STONE + (0.6,), (14, 32), (70, 340), 34, 3.4, (0.5, 1.3, 1.8), 'M_DH_DustCel', radius=3.0)
    burst_cone(s, 'Chips', 9, (0.25, 0.55), STONE_LIGHT + (0.95,), (3, 10, 4, 16), (200, 680), 48, 0.9, (1, 1, .6), None, gravity=(-820, 0, 0), streak=True, radius=2.0)
    burst_cone(s, 'Sparks', 2, (0.08, 0.16), SPARK, (2, 6, 5, 20), (300, 800), 50, 1.8, (1, 1, .3), None, streak=True, radius=1.0)
    return s.finish()


def hit_wood():
    """splinters, long and thin, and a little brown dust"""
    s = Sys('NS_DH_HitWood', True)
    burst_cone(s, 'Splinters', 9, (0.3, 0.65), WOOD_LIGHT + (1.0,), (2, 5, 10, 34), (180, 620), 44, 0.9, (1, 1, .7), None, gravity=(-760, 0, 0), streak=True, radius=2.0)
    burst_cone(s, 'Dust', 2, (0.2, 0.42), WOOD + (0.5,), (12, 24), (60, 240), 30, 3.2, (0.5, 1.2, 1.7), 'M_DH_DustCel', radius=2.0)
    return s.finish()


def hit_cloth():
    """dust beaten out of it, a few threads"""
    s = Sys('NS_DH_HitCloth', True)
    burst_cone(s, 'Dust', 3, (0.22, 0.45), CLOTH + (0.5,), (12, 26), (50, 220), 36, 3.2, (0.5, 1.3, 1.8), 'M_DH_DustCel', radius=2.0)
    burst_cone(s, 'Threads', 5, (0.3, 0.6), CLOTH + (0.95,), (1, 3, 4, 14), (100, 340), 48, 1.6, (1, 1, .7), None, gravity=(-420, 0, 0), streak=True, radius=2.0)
    return s.finish()


def hit_plate():
    """a breastplate or a helmet: sparks to all sides, small, so that whoever wears it stays visible"""
    s = Sys('NS_DH_HitPlate', True)
    one(s, 'Star', 1, (0.035, 0.055), (28, 46), 'M_DH_Flash')
    burst_cone(s, 'Sparks', 11, (0.10, 0.26), SPARK, (2, 8, 5, 30), (260, 900), 70, 2.0, (1, 1, .3), None, gravity=(-500, 0, 0), streak=True, radius=1.5)
    return s.finish()


# ---------------------------------------------------------------- marks
def marks():
    from dh_materials import new_material, M
    m = new_material('M_DH_Mark', folder=ROOT + '/FX', blend=unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_DEFERRED_DECAL)
    g = M(m)
    ins = [('UV', g.uv(0)), ('Reach', g.sp('Reach', 1.2))]
    g.out(g.custom(MARK + 'return lerp(Edge.rgb * (1 - 0.5 * inner), Hole.rgb, hole);', ins + [('Edge', g.vp('Edge', STONE_LIGHT + (1.,))), ('Hole', g.vp('Hole', (.05, .035, .03, 1.)))], desc='mark'), MP.MP_BASE_COLOR)
    g.out(g.custom(MARK + 'return max(hole, rim * Rim) * Fade;', ins + [('Rim', g.sp('Rim', .85)), ('Fade', g.node(unreal.MaterialExpressionDecalLifetimeOpacity))], out_type=F1, desc='where'), MP.MP_OPACITY)
    g.done()
    out = []
    eal = unreal.EditorAssetLibrary
    for n, edge, reach, rim in (('Stone', dh_fx._lin('#DDD0B4'), 1.2, .7), ('Steel', dh_fx._lin('#AEB4B8'), .75, .6), ('Wood', WOOD_LIGHT, .85, .75)):
        path = ROOT + '/FX/MI_DH_Mark' + n
        mi = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset('MI_DH_Mark' + n, ROOT + '/FX', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        MEL.set_material_instance_vector_parameter_value(mi, 'Edge', unreal.LinearColor(*edge, 1.))
        MEL.set_material_instance_scalar_parameter_value(mi, 'Reach', reach)
        MEL.set_material_instance_scalar_parameter_value(mi, 'Rim', rim)
        eal.save_loaded_asset(mi)
        out.append(mi.get_name())
    return out


def flashes():
    for f in (flash_ball, flash_heavy, flash_scrap, flash_long, flash_flare):
        f()
    print('FLASHES')


def look_of_marks():
    print('MARKS', marks())


def build():
    out = [(f.__name__, str(f())[:200]) for f in (flash_ball, flash_heavy, flash_scrap, flash_long, flash_flare, hit_sand, hit_stone, hit_wood, hit_cloth, hit_plate)]
    out.append(marks())
    print('SHOTS', out)
    return out
