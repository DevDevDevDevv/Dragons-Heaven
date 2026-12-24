"""The sandstorm as the painter sees it. DHSky.cpp moves it over the country (dh.Storm 1, or dh.Storm 1 900 to have it start 900 metres off) and
tells it here through MPC_DH_Graphics; dh_world_mat.fast_pp_code() runs the paint pass through paint().

March    xy: which way it goes, z: where its front stands along that way (metres), w: where its back stands
Wall     how much of it there is; it gathers and falls apart in half a minute
Middle   where its middle is, across the way it goes: toward the ends the wall gets lower
Loom     how near it is while it still stands before the player: the light turns, the wind gets up
Roof     1 when the player is under one: the sheets close by stay away
Settled  sand that a storm has left lying on roofs, streets and machines; goes away in some twenty minutes
Dust     the setting Sand and dust: how many sheets of dust are painted

    import dh_storm; dh_storm.texture()        T_DH_StormWall, made by ArtCollection/Tools/make_stormwall.py"""
import os
from dhkit import *
import dh_materials as dm

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())

# before anything is painted, for the sky too: what hangs between the eye and this place. wallC, curC carry their cover already
WALL = r'''
float isSky = step(SkyDist, length(WP - CamPos));
float3 wallC = 0, curC = 0, spillC = 0;
float wallA = 0, curA = 0, underWall = 0, spillA = 0;
[branch] if (isSky > 0.5 && Wall < 0.004 && Storm < 0.02) return scene;
float3 V6 = normalize(WP - CamPos), C6 = CamPos * 0.01, S6 = normalize(SunDir.xyz);
float d6 = length(WP - CamPos) * 0.01;
float3 dustLit = DustA.rgb * FxTint.rgb, dustMid = DustB.rgb * FxTint.rgb, dustLow = DustC.rgb * FxTint.rgb, dustDeep = DustD.rgb * FxTint.rgb;
[branch] if (Wall > 0.004) {
  float2 wd6 = March.xy, wq6 = float2(-wd6.y, wd6.x);
  float ca6 = dot(C6.xy, wd6), cq6 = dot(C6.xy, wq6), along6 = dot(V6.xy, wd6), across6 = dot(V6.xy, wq6);
  float front6 = March.z, back6 = March.w;
  // its shadow runs ahead of it over the land
  [branch] if (isSky < 0.5) {
    float2 at6 = WP.xy * 0.01;
    float pa = dot(at6, wd6), sr = dot(S6.xy, wd6);
    float gap = sr < 0 ? (front6 - pa) / min(sr, -0.02) : (back6 - pa) / max(sr, 0.02);
    float hh = WP.z * 0.01 + S6.z * gap;
    float rag = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(dot(at6, wq6) / 900.0, 0.4), 0).a * 220.0;
    // its foremost part, that has just closed over a place, still keeps the sun from it, until the light of the storm itself takes over
    float within6 = smoothstep(0.0, 300.0, pa - back6) * (sr < 0 ? step(pa, front6) : smoothstep(0.0, 250.0, front6 - pa));
    underWall = max(gap > 0 ? 1 - smoothstep(440.0, 600.0, hh + rag - 60.0) : 0, within6) * Wall * smoothstep(0.02, 0.12, S6.z) * (1 - smoothstep(0.10, 0.85, Storm));
    // and before its foot low dust spills over the ground
    float spill = pa - front6;
    [branch] if (spill > -400.0 && spill < 420.0) {
      float2 qs = float2(spill - WindTime * 9.0, dot(at6, wq6));
      float4 sp1 = Texture2DSampleLevel(StreakTex, StreakTexSampler, qs / float2(210.0, 95.0), 0), sp2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, qs / float2(70.0, 38.0) + 0.3, 0);
      float th = sp1.a * 0.6 + sp2.b * 0.4;
      spillA = smoothstep(0.0, 0.14, th - lerp(0.16, 0.74, saturate(spill / 420.0))) * Wall * 0.92 * smoothstep(6.0, 40.0, d6) * smoothstep(-400.0, -60.0, spill) * (1 - smoothstep(0.15, 0.7, Storm));
      spillC = lerp(dustLow, lerp(dustMid, dustLit, 0.35), smoothstep(0.44, 0.52, sp2.r * 0.5 + sp1.b * 0.5));
    }
  }
  // sheets of billows one behind the other; the first ones pass over the eye while the rest still stand before it
  int sheets = Dust > 1.5 ? 5 : 4;
  float clear6 = 1;
  float turn6 = along6 < 0 ? 1.0 : -1.0;                               // looking against its way one sees the front, with it the back
  float3 sunC = lerp(float3(1, 1, 1), LitTint.rgb, 0.45);
  [loop] for (int k = 0; k < sheets; k++) {
    float deep6 = k * (70.0 + 38.0 * k);
    float face6 = turn6 > 0 ? front6 - deep6 : back6 + deep6;
    float t6 = (face6 - ca6) / (abs(along6) < 0.012 ? -0.012 * turn6 : along6);
    [branch] if (t6 > 4.0 && t6 < 16000.0) {
      // it is no straight wall: it bulges and hangs back
      float l6 = cq6 + across6 * t6;
      float bul = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(l6 / 3900.0 + k * 0.31, 0.17 + k * 0.23), 2).a - 0.5;
      t6 = max((face6 + turn6 * bul * 420.0 - ca6) / (abs(along6) < 0.012 ? -0.012 * turn6 : along6), 0.0);
      l6 = cq6 + across6 * t6;
      float ends = 1 - smoothstep(3600.0, 7800.0, abs(l6 - Middle));
      float tall = (Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(l6 / 5200.0 + 0.13 * k, 0.61 + k * 0.17), 1).a * 460.0 + 400.0 + k * 46.0) * lerp(0.25, 1.0, ends) * lerp(0.35, 1.0, Wall);
      float h6 = C6.z + V6.z * t6 - 2.0;
      float up6 = h6 / tall;
      [branch] if (up6 < 1.0 && t6 > 2.0) {
        // it seethes: the picture is dragged about slowly, more so high up
        float2 pq = float2(l6 / 610.0, h6 / 400.0);
        float2 boil = Texture2DSampleLevel(PaintTex, PaintTexSampler, pq + float2(0, -WindTime * 0.010) + k * 0.37, 1).rg - Texture2DSampleLevel(PaintTex, PaintTexSampler, pq * 0.8 + float2(WindTime * 0.007, 0.5) + k * 0.21, 1).gr;
        float2 wv = float2(l6 / 2400.0 * lerp(1.0, 1.35, frac(k * 0.61)) * (k % 2 ? -1 : 1) + k * 0.371 + WindTime * 0.00025 * (k % 2 ? 1 : -1), 1 - clamp(up6, 0.004, 0.996)) + boil * float2(0.012, 0.030) * lerp(0.4, 1.2, saturate(up6));
        wv.y = clamp(wv.y, 0.004, 0.996);
        float lod6 = max(0.0, log2(max(t6 * 0.00065 / 0.586, 0.001)) - 0.3);
        float4 b6 = Texture2DSampleLevel(StormTex, StormTexSampler, wv, lod6);
        float4 b7 = Texture2DSampleLevel(StormTex, StormTexSampler, wv, lod6 + 2.2);                      // the same, seen with half closed eyes
        float4 b9 = Texture2DSampleLevel(StormTex, StormTexSampler, wv, lod6 + 4.0);
        float2 nx6 = (b6.rg * 0.22 + b7.rg * 0.38 + b9.rg * 0.40) * 2 - 1;
        nx6 *= 1.25;
        float open6 = b6.b * 0.14 + b7.b * 0.46 + b9.b * 0.40;
        // close by, smaller billows ride on the large ones
        [branch] if (t6 < 1900.0) {
          float row6 = frac(wv.y * 1.6 + 0.2 * k);
          float2 wv2 = float2(wv.x * 4.0 + 0.23 * k - WindTime * 0.0007, 0.35 + 0.6 * row6) + boil * 0.05;
          float4 b8 = Texture2DSampleLevel(StormTex, StormTexSampler, wv2, max(lod6 + 2.0, 1.2));
          float fine6 = (1 - smoothstep(700.0, 1900.0, t6)) * smoothstep(0.02, 0.10, row6) * (1 - smoothstep(0.90, 0.98, row6));
          nx6 += (b8.rg * 2 - 1) * 0.40 * fine6;
          open6 = lerp(open6, open6 * 0.6 + b8.b * 0.4, fine6 * 0.8);
        }
        nx6 = clamp(nx6, -0.70, 0.70);
        nx6.x *= (k % 2 ? -1 : 1);
        float3 N6 = nx6.x * float3(wq6, 0) + nx6.y * float3(0, 0, 1) + sqrt(saturate(1 - dot(nx6, nx6))) * float3(wd6 * turn6, 0);
        float4 s6 = Texture2DSampleLevel(BrushTex, BrushTexSampler, float2(l6, h6) / lerp(60.0, 240.0, smoothstep(300.0, 2400.0, t6)), 0);
        float sun6 = smoothstep(0.03, 0.14, S6.z);
        // the light of the sky from above first: the billows are round on the shaded side too
        float sky6 = N6.z * 0.42 + open6 * 0.80 + (s6.r - 0.5) * 0.14 + up6 * 0.26 - 0.18;
        float3 tone6 = lerp(dustDeep, dustLow, smoothstep(0.06, 0.26, sky6));
        tone6 = lerp(tone6, lerp(dustLow, dustMid, 0.55), smoothstep(0.40, 0.55, sky6));
        tone6 = lerp(tone6, dustMid, smoothstep(0.68, 0.84, sky6) * 0.8);
        // then the sun
        float nl = dot(N6, S6) + (s6.r - 0.5) * 0.20 + (open6 - 0.55) * 0.45;
        tone6 = lerp(tone6, dustMid * sunC, smoothstep(0.08, 0.24, nl) * sun6 * 0.85);
        tone6 = lerp(tone6, dustLit * sunC, smoothstep(0.38, 0.52, nl) * sun6 * 0.9);
        tone6 = lerp(tone6, dustLit * sunC * 1.10, smoothstep(0.72, 0.84, nl) * smoothstep(0.2, 0.6, up6) * sun6);
        // the billows stand in the upper half; below them sand hangs down in long veils that lean with the wind
        float2 vq = float2((l6 + h6 * 0.35 * (k % 2 ? 1 : -1)) / 330.0 + WindTime * 0.012 * (k % 2 ? 1 : -1), h6 / 1500.0 + k * 0.3);
        float hang = Texture2DSampleLevel(StreakTex, StreakTexSampler, vq, 1).b * 0.6 + Texture2DSampleLevel(StreakTex, StreakTexSampler, vq * float2(3.1, 1.7) + 0.4, 1).a * 0.4;
        float3 veil6 = lerp(lerp(dustLow, dustMid, 0.36), dustMid * lerp(float3(1, 1, 1), sunC, sun6), smoothstep(0.38, 0.62, hang));
        tone6 = lerp(tone6, veil6, (1 - smoothstep(0.05, 0.72, up6 + (hang - 0.5) * 0.5)) * 0.82);
        // great patches of it are paler or redder than others
        float patch6 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(l6 / 2900.0 + k * 0.2, h6 / 1400.0 + 0.2), 2).a;
        tone6 *= lerp(float3(0.90, 0.84, 0.84), float3(1.09, 1.08, 1.04), smoothstep(0.36, 0.64, patch6));
        // where the crest is thin the sun behind it shines through
        tone6 *= lerp(0.90, 1.0, smoothstep(0.0, 0.40, up6 + (s6.g - 0.5) * 0.12));
        float soft6 = smoothstep(0.22, 0.86, b6.a * 0.15 + b7.a * 0.40 + b9.a * 0.45 + (s6.b - 0.5) * 0.24);
        float crest = 1 - smoothstep(0.56, 1.0, up6 + (s6.b - 0.5) * 0.14 + boil.x * 0.14);
        float aw = lerp(1.0, soft6, smoothstep(0.12, 0.34, up6)) * crest;
        float behind = pow(saturate(dot(V6, S6)), 7.0);
        tone6 += SunGlow.rgb * behind * (0.10 + 0.95 * (1 - smoothstep(0.35, 0.98, aw))) * smoothstep(0.2, 0.7, up6);
        tone6 *= lerp(1.05, 0.88, k / 4.0);
        // toward the horizon it sinks into the haze, but less than the land does: it stands high above it
        float far6 = 1 - exp(-t6 * 0.00021);
        far6 = saturate(far6 + (1 - smoothstep(0.0, 0.45, up6)) * 0.22);
        tone6 = lerp(tone6, lerp(HazeColor.rgb, HazeSunColor.rgb, behind * 0.8), far6 * 0.86);
        aw *= smoothstep(4.0, 70.0, t6) * (1 - smoothstep(9000.0, 15000.0, t6)) * smoothstep(0.0, 26.0 + 14.0 * k, d6 - t6) * saturate(Wall * 1.6 - 0.12 * k);
        wallC += clear6 * aw * tone6;
        clear6 *= 1 - aw;
        if (clear6 < 0.03) break;
      }
    }
  }
  wallA = 1 - clear6;
  // from inside there is only the dust
  float in6 = 1 - smoothstep(0.35, 0.95, Storm);
  wallA *= in6;
  wallC *= in6;
}
// inside it: sheets of dust at several distances drive past, light ones and dark ones, thicker in the gusts
[branch] if (Storm > 0.02) {
  float2 w7 = normalize(WindDir.xy + 0.0001), x7 = float2(-w7.y, w7.x);
  int many = Dust > 2.5 ? 6 : Dust > 1.5 ? 5 : 3;
  float open7 = 1;
  float cross7 = abs(dot(normalize(V6.xy + 0.0001), x7));                    // 1: the wind blows across the view
  [loop] for (int j = 0; j < many; j++) {
    float r7 = 9.0 * pow(many > 3 ? 1.95 : 2.9, j);
    [branch] if (d6 > r7) {
      float3 q7 = C6 + V6 * r7;
      float w8 = dot(q7.xy, w7) - WindTime * (13.0 + 2.0 * j);
      // seen from the side it streams past in long level veils; seen along the wind it comes on in billows
      float2 uv7 = float2(w8 / (34.0 + r7 * 1.9), (q7.z + sin(w8 / (14.0 + r7 * 0.4)) * (0.6 + r7 * 0.03)) / (5.0 + r7 * 0.42) + j * 0.37);
      float2 uv8 = float2(dot(q7.xy, x7) / (90.0 + r7 * 3.6) + 0.21 * j, q7.z / (9.0 + r7 * 0.6) - WindTime * 0.05 + 0.4 * j);
      float4 g7 = lerp(Texture2DSampleLevel(StreakTex, StreakTexSampler, uv8, 1), Texture2DSampleLevel(StreakTex, StreakTexSampler, uv7, 0), smoothstep(0.25, 0.75, cross7));
      float gust7 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2((w8 + q7.z * 3.4) / 260.0, (dot(q7.xy, x7) + q7.z * 1.3) / 230.0 + j * 0.2), 1).a;
      float a7 = smoothstep(0.34, 0.74, g7.r * 0.55 + g7.a * 0.45 + (gust7 - 0.5) * 0.7) * (0.20 + 0.05 * j) * lerp(1.25, 0.55, saturate(V6.z * 1.6 + 0.1));
      a7 *= smoothstep(r7, r7 * 1.45, d6) * smoothstep(0.05, 0.55, Storm) * (1 - Roof * (1 - smoothstep(20.0, 60.0, r7)));
      float3 c7 = lerp(StormSkyA.rgb * float3(0.80, 0.72, 0.68), lerp(HazeColor.rgb, HazeSunColor.rgb, 0.6) * 1.10, smoothstep(0.40, 0.58, g7.b + (j & 1 ? 0.07 : -0.05) + (gust7 - 0.5) * 0.4));
      c7 *= lerp(0.84, 1.14, saturate(dot(V6, S6) * 0.5 + 0.5));
      curC += open7 * a7 * c7;
      open7 *= 1 - a7;
    }
  }
  curA = 1 - open7;
}
[branch] if (isSky > 0.5) {
  // the sun, pale and flat, when the dust thins
  float su7 = dot(V6, S6);
  float pale = smoothstep(0.99925, 0.99955, su7) * 0.62 + smoothstep(0.9945, 0.9962, su7) * 0.16 + smoothstep(0.975, 0.982, su7) * 0.09;
  float3 sk7 = lerp(scene, lerp(HazeSunColor.rgb, float3(1.0, 0.95, 0.80) * LitTint.rgb, 0.7), pale * Storm * (1 - Night) * (1 - curA * 0.6));
  sk7 = sk7 * (1 - wallA) + wallC;
  sk7 = sk7 * (1 - curA) + curC;
  return lerp(sk7, dot(sk7, float3(0.30, 0.59, 0.11)) * float3(1.10, 1.0, 0.82), 0.24 * Storm);
}
'''

# on what stands in it: sand that runs over the ground, sand that has come to lie
GROUNDS = r'''
[branch] if (Storm + Loom > 0.02 && distM < 260.0 && lb > 0.004 && isMech < 0.5) {
  float lay9 = smoothstep(lerp(0.55, 0.90, isCity), lerp(0.88, 0.97, isCity), Nn.z);
  [branch] if (lay9 > 0.01) {
    float2 w9 = normalize(WindDir.xy + 0.0001), p9 = WP.xy * 0.01;
    float al9 = dot(p9, w9), ac9 = dot(p9, float2(-w9.y, w9.x));
    float sn9 = 1.3 * sin(al9 / 9.0 - WindTime * 1.1 + ac9 * 0.23) + 0.5 * sin(al9 / 3.1 - WindTime * 1.9 + ac9 * 0.6);
    float s9 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(al9 / 40.0 - WindTime * 0.30, (ac9 + sn9) / 6.5), 0).r * 0.75 + Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(al9 / 17.0 - WindTime * 0.55, (ac9 + sn9 * 0.6) / 3.1 + 0.4), 0).g * 0.45;
    float g9 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(al9 / 150.0 - WindTime * 0.13, ac9 / 110.0), 0).a;
    col = lerp(col, lerp(DustColor.rgb, hc, 0.4) * lerp(0.95, 1.12, lit), smoothstep(0.44, 0.66, s9 + (g9 - 0.5) * 0.7) * lay9 * saturate(Storm * 0.75 + Loom * 0.42) * (1 - smoothstep(120.0, 260.0, distM)));
  }
}
// the shade under the wall, over everything alike, with a little of the storm's red in it
col *= lerp(float3(1, 1, 1), float3(0.76, 0.67, 0.68), underWall * (1 - glow));
'''

OVER = r'''
col = lerp(col, spillC, spillA * lerp(1.0, smoothstep(0.90, 0.97, Nn.z), isCity) * (1 - 0.6 * isMech));
col = col * (1 - wallA) + wallC;
col = col * (1 - curA) + curC;
col = lerp(col, dot(col, float3(0.30, 0.59, 0.11)) * float3(1.10, 1.0, 0.82), 0.24 * Storm);
'''


def paint(s):
    from dh_rich import _once
    s = _once(s, 'if (length(WP - CamPos) > SkyDist) return scene;', WALL)
    s = _once(s, 'float veil = 0;', 'float veil = underWall;')
    s = _once(s, 'veil = smoothstep(0.535, 0.560, kk) * 0.72 + smoothstep(0.575, 0.60, kk) * 0.28;\n  veil *= ', 'float cl4 = smoothstep(0.535, 0.560, kk) * 0.72 + smoothstep(0.575, 0.60, kk) * 0.28;\n  cl4 *= ')
    s = _once(s, 'smoothstep(0.08, 0.2, s4.z);\n}', 'smoothstep(0.08, 0.2, s4.z);\n  veil = max(cl4, underWall);\n}')
    # where the wall stands before the sun nothing throws a shadow of its own any more: everything becomes one tone, and GROUNDS darkens it. lit is set to 1,
    # not 0: the painted bounce light lifts whatever is out of the sun by half again, and made the shade brighter than the day
    s = _once(s, 'veil * lit * (1 - glow) * lerp(1.0, 0.80, isTerr));', 'max(veil * lit, underWall * 0.92) * (1 - glow) * lerp(1.0, 0.80, isTerr));\nlit = lerp(lit, 1.0, underWall);')
    s = _once(s, 'float lumc = dot(col, float3(0.30, 0.59, 0.11));', GROUNDS + 'float lumc = dot(col, float3(0.30, 0.59, 0.11));')
    i = s.rindex('if (DebugMode > 0.5)')
    return s[:i] + OVER + s[i:]


def inputs(g):
    import dh_night
    return [(k, dh_night.ask(g, k)) for k in ('Wall', 'Middle', 'Loom', 'Dust', 'Roof', 'March')] + [(k, g.mpc(k)) for k in ('StormSkyA', 'SunGlow')] + [('FxTint', dh_night.ask(g, 'FxTint'))] + \
        [(k, g.vp(k, dm.lin(h), 'Storm')) for k, h in (('DustA', '#F6DEB4'), ('DustB', '#DDBC8E'), ('DustC', '#BB9676'), ('DustD', '#957664'))] + [('StormTex', g.tobj('T_DH_StormWall'))]


def texture():
    t = import_texture(os.path.join(PROJ, 'ArtCollection', 'Environment', 'Textures', 'T_DH_StormWall.png'), name='T_DH_StormWall', srgb=False, compression=unreal.TextureCompressionSettings.TC_DEFAULT)
    t.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    eal.save_loaded_asset(t)
    return t
