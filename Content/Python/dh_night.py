"""What changes after dark in the materials of the open world. The clock, the lamps and the colours of the hour are DHSky.cpp and Data/sky.json;
what is here only listens to them, through the parameters Night, Late, CloudTint, BandTint and FxTint of MPC_DH_Graphics.

    import dh_night; dh_night.rebuild()        never while the game plays

Paint       light of lamps is told from light of the moon by its colour, and painted as two flat warm steps; what shines by itself keeps its colour.
Sky         stars, a pale band of them, a large moon; clouds, wisps and the cool band take the colours of the hour. (dh_materials.SKY_CODE)
City        windows light up, some signs too; late at night many go dark again. (dh_city.CITY_CODE)
Dust        and smoke are as dark as the hour.
"""
from dhkit import *
import dh_materials as dm

SCALARS = [('Crease', 0.), ('Bounce', 0.), ('Shine', 0.), ('Retro', 0.), ('Night', 0.), ('Late', 0.), ('Rich', 0.), ('CloudShade', 0.), ('Beams', 0.), ('Grade', 0.), ('Detail', 0.), ('Front', 0.), ('Soft', 0.),
           ('Wall', 0.), ('Middle', 0.), ('Loom', 0.), ('Settled', 0.), ('Dust', 1.), ('Roof', 0.)]
VECTORS = [('Anchor', (0, 0, 0, 0)), ('Turn', (1, 0, 0, 0)), ('CloudTint', (1, 1, 1, 1)), ('BandTint', None), ('FxTint', (1, 1, 1, 1)), ('March', (0.26, 0.9656, 0, 0)), ('Ride', (0, 0, 0, 0))]


def params():
    """MPC_DH_Graphics; what is missing is added behind what is there, so that no material loses its place."""
    path = ROOT + '/Materials/MPC_DH_Graphics'
    c = load(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        'MPC_DH_Graphics', ROOT + '/Materials', unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    changed = False
    for prop, kind, want in (('scalar_parameters', unreal.CollectionScalarParameter, SCALARS), ('vector_parameters', unreal.CollectionVectorParameter, VECTORS)):
        have = list(c.get_editor_property(prop))
        names = [str(q.get_editor_property('parameter_name')) for q in have]
        for k, v in want:
            if k in names:
                continue
            q = kind()
            q.set_editor_property('parameter_name', k)
            q.set_editor_property('default_value', v if prop[0] == 's' else unreal.LinearColor(*dm.lin('#BCE3DF')) if v is None else unreal.LinearColor(*v))
            have.append(q)
            changed = True
        if changed:
            c.set_editor_property(prop, have)
    if changed:
        unreal.EditorAssetLibrary.save_asset(path, False)
    return c


def ask(g, name):
    """a node that reads one of them"""
    return g.node(unreal.MaterialExpressionCollectionParameter, collection=params(), parameter_name=name)


def _after(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('paint code changed, expected once: ' + a[:70])
    return s.replace(a, a + b)


def _swap(s, a, b):
    return _after(s, a, '\0').replace(a + '\0', b)


def paint(s):
    s = _after(s, 'float L = ls / (max(lb, 0.02) * SunRef);', r'''
// ---- after dark: lamps are warm and the moon is not, so their hue says how much light comes from lamps
float lampP = 0, glow = 0;
[branch] if (Night > 0.01) {
  float3 E3 = scene / (max(BaseColor.rgb, 0.012) * SunRef);
  glow = smoothstep(1.3, 2.7, min(E3.r, E3.g)) * step(0.004, lb);
  // light thrown back by sand is warm too, but less red than a lamp: with what is white taken away first, it comes to nothing here
  float2 Ew = max(E3.rg - E3.b, 0);
  lampP = lerp(max(E3.r - E3.g * 1.25, 0) * 3.2, max(Ew.x - Ew.y * 1.5, 0) * 3.8, smoothstep(0.012, 0.035, BaseColor.b));
  lampP *= (1 - glow) * smoothstep(0.012, 0.035, min(BaseColor.r, BaseColor.g));
  lampP = max(lampP - 0.28 * saturate(isTerr + isRock) * saturate(Bounce), 0);       // what dunes throw at each other again and again is as red as a lamp, but weak
  L = max(L - lampP * 0.64 * Night, 0);
}''')
    s = _after(s, 'float Lw = L + wob - crease * 0.50;', r'''
lampP *= 1 + wob * 2.5 - crease * 0.6;
lampP = Night * (0.42 * smoothstep(0.12, 0.15, lampP) + 0.58 * smoothstep(0.42, 0.48, lampP) + min(Rich, 1.0) * (0.13 * smoothstep(0.022, 0.050, lampP) * (1 - smoothstep(0.12, 0.15, lampP)) + 0.16 * smoothstep(0.24, 0.28, lampP) * (1 - smoothstep(0.42, 0.48, lampP)) + 0.14 * smoothstep(0.80, 0.90, lampP)));     // with depth of light: two steps more, and a faint first one that reaches far over the paving''')
    s = _swap(s, 'float3 col = BaseColor.rgb * tone;', '''tone = lerp(tone, LampTint.rgb * (0.28 + 0.72 * lampP), saturate(lampP * 2.1));
lit = max(lit, saturate(lampP * 1.7));
tone = lerp(tone, lerp(dot(tone, float3(0.30, 0.59, 0.11)), tone, 1 - Calm) * (1 - 0.35 * Calm), max(lit, saturate(lampP * 2.0)));      // in a room (the hall of the guild has a volume of its own): lamps glow, they do not burn
float3 col = BaseColor.rgb * tone;''')
    i = s.rindex('if (lb < 0.004) col = scene;') + len('if (lb < 0.004) col = scene;')
    s = s[:i] + '\ncol = lerp(col, BaseColor.rgb * 1.15, glow);' + s[i:]
    s = _swap(s, 'ShadeDeep.rgb, 0.45), isTerr * (1 - Storm))', 'ShadeDeep.rgb * lerp(1.0, 0.22, Night), 0.45), isTerr * (1 - Storm))')
    s = _swap(s, 'RimColour.rgb * (0.80', 'RimColour.rgb * lerp(float3(1, 1, 1), LitTint.rgb * 1.6, Night) * (0.80')
    s = _swap(s, 'float3(1.0, 0.95, 0.84), chip', 'float3(1.0, 0.95, 0.84) * lerp(float3(1, 1, 1), LitTint.rgb, Night), chip')
    s = _after(s, 'float3 inkC = lerp(inkLocal, inkBase, inkSil * 0.55);', '\ninkC *= lerp(float3(1, 1, 1), lerp(float3(0.20, 0.24, 0.40), float3(0.80, 0.68, 0.55), lampP), Night);')
    s = _swap(s, 'lerp(InkFar.rgb, hc * 0.7, Storm)', 'lerp(InkFar.rgb, hc * 0.7, max(Storm, Night))')
    s = _swap(s, 'col = lerp(col, hc, fog);', 'col = lerp(col, hc, fog * (1 - 0.45 * glow * Night));')
    return s


def inputs(g):
    return [('Ride', ask(g, 'Ride')), ('Night', ask(g, 'Night')), ('Calm', g.sp('Calm', 0.0)), ('LampTint', g.vp('LampTint', (1.12, 0.70, 0.34, 1.0)))]


def calm(amount=0.2, name='guild'):
    """lamplight inside a hall loses this share of its orange (and a third as much of its strength): the same paint with another number, in a volume that fills the
    house, so that streets and all else stay as they are. Run again after the map was built anew."""
    import json, os, dh_city, dh_scene as ds
    path = ROOT + '/Materials/MI_DH_Paint_Hall'
    lib, mel_ = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
    mi = load(path) if lib.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset('MI_DH_Paint_Hall', ROOT + '/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel_.set_material_instance_parent(mi, load(ROOT + '/Materials/PP_DH_PaintWorld'))
    mel_.set_material_instance_scalar_parameter_value(mi, 'Calm', amount)
    lib.save_asset(path, False)
    act, out = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), []
    for i, b in enumerate(q for q in dh_city.plan()['buildings'] if q['m'] == name):
        label = 'City_Paint_%s_%d' % (name, i)
        a = ds.find(label) or act.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector())
        x0, x1, y0, y1, z0, z1 = -12.0, 12.0, -10.2, 11.0, -.5, 15.0                # the hall from its threshold to the back wall
        f = unreal.Transform(unreal.Vector((dh_city.CX + b['x']) * 100, (dh_city.CY + b['y']) * 100, b['z'] * 100), unreal.Rotator(roll=0, pitch=0, yaw=b['yaw']))
        a.set_actor_label(label)
        a.set_folder_path('DragonsHeaven/City')
        a.set_editor_property('is_spatially_loaded', False)
        a.set_actor_location_and_rotation(f.transform_location(unreal.Vector((x0 + x1) * 50, (y0 + y1) * 50, (z0 + z1) * 50)), unreal.Rotator(roll=0, pitch=0, yaw=b['yaw']), False, True)
        a.set_actor_scale3d(unreal.Vector((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
        for k, v in dict(unbound=False, priority=10.0, blend_radius=250.0, blend_weight=1.0).items():
            a.set_editor_property(k, v)
        s = a.get_editor_property('settings')
        w = unreal.WeightedBlendables()
        w.set_editor_property('array', [unreal.WeightedBlendable(1.0, mi)])
        s.set_editor_property('weighted_blendables', w)
        a.set_editor_property('settings', s)
        o, e = a.get_actor_bounds(False)
        out.append((label, str(o), str(e)))
    return out


def rebuild(what=('sky', 'dust', 'smoke', 'city', 'paint', 'display')):
    import dh_world_mat as wm, dh_city, dh_blast
    params()
    dm.MPC = dm.MPC or load(ROOT + '/Materials/MPC_DH_Weather')
    out = []
    if 'sky' in what:
        out.append(('sky', dm.make_sky()))
    if 'dust' in what:
        out.append(('dust', dm.make_fx_materials(dust_only=True)))
    if 'smoke' in what:
        out.append(('smoke', dh_blast.materials(['M_DH_Billow'])))
    if 'city' in what:
        out.append(('city', dh_city.materials()))
    if 'paint' in what:
        out.append(('paint', wm.make_pp_world()))
    if 'display' in what:
        out.append(('display', wm.make_display_world()))
    return out
