"""The grain of sand that hangs in the air and rushes by (UDHSpeedSense draws it, drawn out by the real speed). import dh_speed; dh_speed.grain()"""
import unreal
import dh_night
from dh_blast import M, FXD, new_material, lin, F1, BM, SM, MP, MU, MEL


def grain():
    m = new_material('M_DH_AirGrain', folder=FXD, blend=BM.BLEND_TRANSLUCENT, shading=SM.MSM_UNLIT, two_sided=False)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    MEL.set_material_usage(m, MU.MATUSAGE_INSTANCED_STATIC_MESHES)
    g = M(m)
    see = g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=0, const_default_value=0.0)
    lp = g.node(unreal.MaterialExpressionLocalPosition)
    # light sand, pale in the middle; at night only what the sky gives it
    g.out(g.custom('return Sand.rgb * lerp(FxTint, FxTint * 0.35, Night);', [('Sand', g.vp('Sand', lin('#F6E7B8'))), ('FxTint', dh_night.ask(g, 'FxTint')), ('Night', g.sp('Night', 0.0))], desc='sand in the light'), MP.MP_EMISSIVE_COLOR)
    # both ends run out to nothing
    g.out(g.custom('float x = saturate(abs(P.x) / 50.0); return saturate((1 - x * x) * (1 - x * x)) * See * Most * DF;',
                   [('P', lp), ('See', see), ('Most', g.sp('Most', 0.42)), ('DF', g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=40.0))], out_type=F1, desc='runs out at its ends'), MP.MP_OPACITY)
    g.done()
    print('AIRGRAIN ok', m.get_name())


def wake():
    """What a speeder throws up behind it: small painted clouds low over the sand, and grit. Rate and GritRate come from the real speed (ADHHoverVehicle)."""
    from dh_blast import Sys, _drift, grow, SAND, PALE, FADE_FAST
    s = Sys('NS_DH_SpeedWake').user(WindVelocity=(250, 930, 0), Rate=0.0, GritRate=0.0)
    e = _drift(s, 'Billows', 'User.Rate', (0.55, 1.15), SAND + (0.70,), (90, 210), (80, 80, 12), 'M_DH_Billow', gravity=(0, 0, 150), drag=1.1, fade=FADE_FAST)
    grow(e, (0.35, 1.1, 1.9))
    _drift(s, 'Plume', 'User.GritRate', (0.35, 0.8), PALE + (0.62,), (8, 60, 24, 210), (70, 70, 12), None, streak=True, gravity=(0, 0, -160), drag=0.5)
    r = s.finish()
    print('SPEEDWAKE ok')
    return r
