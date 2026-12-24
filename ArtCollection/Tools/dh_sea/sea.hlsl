// sea.hlsl -- the sea of Dragons Heaven, one text for two places: the game (Content/Python/dh_sea.py puts the parts into materials) and the study page
// (study.py turns them into GLSL by a handful of words). So: numbers with a point, no functions, no struct, nothing one of the two does not know.
// All lengths in metres. x is the way the wind blows, y across it, z up.

//# FIELD
// One band of waves, drawn into a square of Side metres. One picture holds how far the water is moved (x, y, z), the other the slope and the foam.
float3 D = float3(0.0, 0.0, 0.0);
float2 S = float2(0.0, 0.0);
float3 J = float3(0.0, 0.0, 0.0);
float peak = 7.593 / max(Wind * Wind, 0.5);
for (int i = 0; i < NUM; i++) {
  float4 w = WAVES[i];
  float2 k = w.xy * (6.2831853 / Side);
  float kk = length(k);
  float a = i < WINDWAVES ? w.w * exp(-0.625 * peak * peak / (kk * kk)) : w.w * Swell;
  a *= High;
  float p = 6.2831853 * dot(w.xy, UV) - sqrt(9.81 * kk) * Now + w.z;
  float c = cos(p), s = sin(p);
  float2 d = k / kk;
  D += float3(-d * s * Chop, c) * a;
  S -= k * (a * s);
  J += float3(d.x * d.x, d.y * d.y, d.x * d.y) * (kk * a * c * Chop);
}
float fold = (1.0 - J.x) * (1.0 - J.y) - J.z * J.z;
// the slope of the water where it has been moved to
S = S / max(float2(1.0 - J.x, 1.0 - J.y), float2(0.35, 0.35));
float white = max(Before * Stay, smoothstep(Breaks, Breaks - 0.28, fold));

//# RING
// Where a corner of the net lies on the water. The net hangs under the eye and grows with its height, so it is as fine on the screen from a boat as from a ship in the air.
float t = length(Net);
float2 way = Net / max(t, 0.00001);
float high = max(Eye.z, 1.5);
float r = t < 0.8 ? high * 0.35 * (exp(3.39 * t / 0.8) - 1.0) : high * 10.03 * pow(max(300.0, 60000.0 / high) / 10.03, (t - 0.8) / 0.2);
float2 at = Eye.xy + way * r;
float wide = max(r * 0.01636, (r + 0.35 * high) * 0.01413) * (t < 0.8 ? 1.0 : 4.0) * Coarse;

//# HEAVE
// How far the water is moved there. X is the place in the water, not in the world: it has the wind and the flight taken off it.
float patchy = Texture2DSampleLevel(Noise, NoiseSampler, X / 7300.0, 3.0).g;
float turn = smoothstep(0.44, 0.56, patchy);
float3 a0 = Texture2DSampleLevel(A0, A0Sampler, X / L0, max(log2(wide / (L0 / 256.0)), 0.0)).xyz;
float3 a9 = Texture2DSampleLevel(A0, A0Sampler, X / (L0 * 1.37) + 0.37, max(log2(wide / (L0 * 1.37 / 256.0)), 0.0)).xyz;
float3 a1 = Texture2DSampleLevel(A1, A1Sampler, X / L1, max(log2(wide / (L1 / 256.0)), 0.0)).xyz;
float3 a2 = Texture2DSampleLevel(A2, A2Sampler, X / L2, max(log2(wide / (L2 / 256.0)), 0.0)).xyz;
float3 heave = lerp(a0, a9, turn) + a1 + a2;

//# LIGHT
// The colours of the hour come from the sky (it knows of the storm already); the water has its own, and takes the light of the clouds.
float3 Deep = lerp(DeepCalm, DeepStorm, Gloom) * Day;
float3 Mid = lerp(MidCalm, MidStorm, Gloom) * Day;
float3 Pale = lerp(PaleCalm, PaleStorm, Gloom) * Day;
float3 White = lerp(WhiteCalm, WhiteStorm, Gloom) * Day;
float Shine = 1.0 - 0.92 * Gloom;

//# PAINT
// What it looks like. V is the way from the eye to the water, Dist how far, Up how high the water stands there, X the place in the water before the waves moved it.
float4 n0 = Texture2DSample(Noise, NoiseSampler, X / 7300.0);
float4 n1 = Texture2DSample(Noise, NoiseSampler, X / float2(610.0, 940.0) + 0.21);
float4 n2 = Texture2DSample(Noise, NoiseSampler, X / float2(83.0, 151.0) + 0.57);
float turn = smoothstep(0.44, 0.56, n0.g);
float4 b0 = lerp(Texture2DSample(B0, B0Sampler, X / L0), Texture2DSample(B0, B0Sampler, X / (L0 * 1.37) + 0.37) * float4(0.73, 0.73, 1.0, 1.0), turn);
float turn1 = smoothstep(0.42, 0.58, Texture2DSample(Noise, NoiseSampler, X / 2300.0 + 0.63).b);
float4 b1 = lerp(Texture2DSample(B1, B1Sampler, X / L1), Texture2DSample(B1, B1Sampler, X / (L1 * 1.29) + 0.41) * float4(0.78, 0.78, 1.0, 1.0), turn1);
// the small waves twice, the second time larger and turned by a third of a right angle: together they never weave a pattern
float2 X2 = float2(0.848 * X.x + 0.530 * X.y, 0.848 * X.y - 0.530 * X.x);
float4 b2 = Texture2DSample(B2, B2Sampler, X / L2);
float4 b3 = Texture2DSample(B2, B2Sampler, X2 / (L2 * 1.73) + 0.19);
b2 = float4(b2.xy * 0.72 + float2(0.848 * b3.x - 0.530 * b3.y, 0.848 * b3.y + 0.530 * b3.x) * 0.62, max(b2.z, b3.z * 0.8), 1.0);
// gusts: in one place the wind presses on the water, in another it lets go
float gust = saturate(0.5 + (n0.r - 0.5) * 2.2 + (n1.b - 0.5) * 0.7);
float2 s = b0.xy + b1.xy * (0.75 + 0.5 * gust) + b2.xy * (0.45 + 0.9 * gust);
// what is too small to be seen from here is lost to the slope, but not to the light: Loss says how much slope each band has, and it is spread evenly over the lengths
float foot = 3.0 * max(sqrt(length(ddx(X)) * length(ddy(X))), 0.01);
float3 gone = saturate(float3(log(foot / 74.0) / 2.329, log(foot / 13.0) / 1.739, log(foot / 2.4) / 1.690));
float lost = dot(Loss, gone) + 0.0016 + 0.00032 * Wind * (0.5 + gust);
float3 N = normalize(float3(-s, 1.0));
float3 Sun = normalize(SunDir);
float facing = max(dot(N, -V), 0.0);
// how much of the sky it mirrors; where the waves are too small to be seen it is what they do together (after Bruneton)
float rough = sqrt(lost);
float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0 * exp(-2.69 * rough)) / (1.0 + 22.7 * pow(rough, 1.5));
float closeby = 1.0 - smoothstep(1400.0, 8000.0, Dist);
float brush = (n2.r - 0.5) * 0.55 + (n1.g - 0.5) * 0.45;
// the light in the water itself: the slopes of the long waves count for more than they are, or from high up nobody would see them roll
float2 sunway = Sun.xy / max(length(Sun.xy), 0.001);
float2 big = b0.xy * 3.0 + b1.xy * (0.9 + 0.6 * gust) + b2.xy * (0.35 + 0.55 * gust);
float steep = 0.050 + 0.0066 * Wind;
float lean = (dot(big, sunway) * 0.55 - dot(big, normalize(V.xy + 0.0001)) * 0.45) / steep;
float tall = clamp(Up / max(Heavy, 0.4), -1.6, 1.8);
float body = 0.44 + 0.30 * lean + 0.12 * tall + brush * 0.08;
float step1 = 5.0;
float bodyq = (floor(body * step1) + smoothstep(0.34, 0.66, frac(body * step1))) / step1;
body = saturate(lerp(body, bodyq, 0.95 * closeby) + (n0.b - 0.5) * 0.30 + (n1.r - 0.5) * 0.14);
float3 c = lerp(Deep, Mid, smoothstep(0.05, 0.50, body));
c = lerp(c, Pale, smoothstep(0.50, 1.05, body) * 0.80);
// a thin crest against the sun glows green
float through = pow(saturate(dot(normalize(V.xy + 0.0001), sunway)), 3.0) * saturate(tall - 0.25) * saturate(0.5 - 1.4 * dot(s, V.xy));
c += Pale * through * 0.45;
// the sky on it
float3 R = reflect(V, N);
float el = abs(R.z);
float3 sky = lerp(Horizon, SkyMid, smoothstep(0.02, 0.30, el));
sky = lerp(sky, Zenith, smoothstep(0.25, 0.80, el));
sky += Glow * pow(saturate(dot(R, Sun)), 6.0) * 0.30 * Shine;
float m = saturate(mirror * 1.25 + (0.07 * lean + brush * 0.04) * closeby);
float step2 = 7.0;
float mq = (floor(m * step2) + smoothstep(0.30, 0.70, frac(m * step2))) / step2;
m = saturate(lerp(m, mq, 0.9 * closeby));
c = lerp(c, sky, m * 0.90);
// the back of a wave, drawn in with a dark brush
float back = smoothstep(0.55, 1.75, -lean) * closeby;
c *= 1.0 - 0.30 * back;
// the sun, broken into strokes
float3 h = normalize(Sun - V);
float2 want = -h.xy / max(h.z, 0.05) - s;
float spread = lost * 0.55 + 0.0010;
float every = lost + dot(s, s) * 0.5 + 0.004;
float2 mean = -h.xy / max(h.z, 0.05);
float glint = exp(-dot(want, want) / (2.0 * spread)) * (0.35 + 0.65 * exp(-dot(mean, mean) / (5.0 * every))) * Shine;
// close by they are thin flecks, further out they run together into the road of light
float4 n6 = Texture2DSample(Noise, NoiseSampler, X / float2(19.0, 41.0) + 0.29);
float strokes = smoothstep(0.47, 0.55, glint * (0.18 + 0.62 * n2.g + 0.80 * lerp(0.42, n6.r, closeby)));
// by night the same lamp is the moon, and its road is silver
float3 road = SunColour + float3(0.34, 0.46, 0.70) * (1.0 - smoothstep(0.22, 0.34, dot(Day, float3(0.333, 0.333, 0.333)))) * (1.0 - Gloom);
c = lerp(c, road, strokes * 0.88 * saturate(1.2 - Dist / 30000.0));
// foam: on the crests, thinner where it is older, torn along the wind
float4 n3 = Texture2DSample(Noise, NoiseSampler, X / float2(260.0, 34.0) + 0.11);
float4 n4 = Texture2DSample(Noise, NoiseSampler, X / float2(47.0, 29.0) + 0.73);
float crest = saturate(0.45 + 0.55 * tall);
float f = b1.z * (0.35 + 0.80 * crest) * (0.45 + 1.1 * gust) + b0.z * 0.9 + b2.z * 0.20 * crest;
float torn = (n2.b - 0.5) * 0.7 + (n3.r - 0.5) * 0.6 + (n4.g - 0.5) * 0.9;
float edge = lerp(0.05, 0.25, 1.0 - closeby);
float4 n5 = Texture2DSample(Noise, NoiseSampler, X / float2(420.0, 21.0) + 0.43);
float foam = smoothstep(0.46 - edge, 0.46 + edge, f + torn * 0.55 * saturate(f * 4.0));
// a broken crest is no sheet of ice: the water shows through it in strands
float strands = smoothstep(0.44, 0.52, n5.g * 0.50 + n4.r * 0.30 + n2.b * 0.20 + (f - 0.75) * 0.30);
foam *= lerp(1.0, 0.18 + 0.82 * strands, 0.4 + 0.6 * closeby);
float lace = smoothstep(0.16, 0.26, f + torn * 0.45 * saturate(f * 8.0)) * (1.0 - foam) * lerp(1.0, 0.25 + 0.75 * strands, saturate(f * 2.0));
float streak = smoothstep(0.56, 0.66, n5.g * 0.60 + n3.b * 0.25 + n4.r * 0.15 + (gust - 0.5) * 0.16 + 0.012 * (Wind - 20.0)) * saturate((Wind - 11.0) / 9.0);
float3 white = White * (0.74 + 0.26 * saturate(0.55 + lean * 0.45));
c = lerp(c, lerp(c, white, 0.42), saturate(lace + 0.70 * streak * (1.0 - foam)));
c = lerp(c, white, foam * 0.95);
// the shadow of the ship: where the way to the sun goes through it. Its edge is torn by the waves
float2 q = X + D.xy + Flow + Sun.xy / max(Sun.z, 0.12) * ShipHigh - Ship.xy + s * 60.0;
q = float2(dot(q, Ship.zw), dot(q, float2(-Ship.w, Ship.z)));
float hull = length(q / float2(155.0, 62.0)) + brush * 0.10;
float shade = (1.0 - smoothstep(0.94, 1.04, hull)) * smoothstep(0.05, 0.20, Sun.z) * Shine;
c = lerp(c, lerp(Deep * 0.72, c * 0.62, 0.45), shade * 0.80);
// far water sinks into the light above the horizon, in washes, as the land does
float f1 = (1.0 - exp(-max(Dist - 700.0, 0.0) / Clear)) * 0.97;
float fq = f1 * 7.0;
f1 = lerp(f1, (floor(fq) + smoothstep(0.30, 0.70, frac(fq))) / 7.0, 0.5);
float sunA = pow(saturate(dot(V, Sun)), 5.0);
c = lerp(c, lerp(Haze, HazeSun, sunA * 0.8 * Shine), f1);

//# RAIN
// Strokes of rain drawn on the picture as a hand draws them: straight, and all of them parallel. V is the line of sight, Rt, Up and Fw the axes of the eye, Aft the way the
// air passes the ship: the strokes lean with it when one looks across it, and a little always. When the eye turns they stay behind as far things do.
float2 p = float2(dot(V, Rt), dot(V, Up)) / max(dot(V, Fw), 0.05);
float2 seen = float2(atan2(Fw.y, Fw.x), asin(clamp(Fw.z, -0.999, 0.999)));
float across = dot(Rt.xy, Aft);
float lean = 0.42 + 0.16 * across;
float drawn = 0.0;
float bright = 0.0;
for (int i = 0; i < 4; i++) {
  float n = float(i);
  float count = Near > 0.5 ? 90.0 + 55.0 * n : 380.0 + 210.0 * n;
  float tall = Near > 0.5 ? 0.62 - 0.07 * n : 0.34 - 0.04 * n;
  float fall = Near > 0.5 ? 2.5 - 0.25 * n : 1.15 - 0.12 * n;
  float2 g = float2((p.x + seen.x - p.y * lean) * count / 6.2831853, (p.y + seen.y + Falls * fall) / tall);
  float col = floor(g.x);
  float whole = col - count * floor(col / count);
  float r1 = frac(sin(whole * 12.9898 + n * 37.7) * 43758.5453);
  g.y += r1 * 17.0;
  float row = floor(g.y);
  row -= 512.0 * floor(row / 512.0);
  float r2 = frac(sin(dot(float2(whole, row), float2(41.31, 17.77)) + n * 5.1) * 24634.6345);
  float r3 = frac(r2 * 57.31);
  float2 f = float2(frac(g.x) - 0.2 - 0.6 * r3, abs(frac(g.y) - 0.5));
  float wide = (Near > 0.5 ? 0.026 : 0.105) * (0.7 + 0.6 * r2 / 0.6);
  float long1 = 0.13 + 0.22 * r3;
  float stroke = (1.0 - smoothstep(wide * 0.5, wide * 1.5, abs(f.x))) * (1.0 - smoothstep(long1 * 0.55, long1, f.y));
  stroke *= step(r2, Wet * (Near > 0.5 ? 0.38 : 0.36));
  drawn = max(drawn, stroke * (0.34 + 0.36 * r3) * (1.0 - 0.13 * n));
  bright = max(bright, stroke * r3);
}
float3 c = lerp(Haze, Day, 0.45 + 0.30 * bright);

//# PANE
// Rain on the windows as one sees it from inside: drops that sit, and drops that run down in jerks and are pushed aft by the wind. Q is the place in the ship in metres.
float side = abs(N.x) > abs(N.y) ? Q.y : Q.x;
float drawn = 0.0;
float bright = 0.0;
for (int i = 0; i < 2; i++) {
  float n = float(i);
  float2 g = float2(side - Q.z * (0.35 + 0.25 * n) * (abs(N.x) > abs(N.y) ? 0.0 : 1.0), Q.z) * (n < 0.5 ? float2(9.0, 1.7) : float2(17.0, 3.1));
  float col = floor(g.x);
  float r1 = frac(sin(col * 12.9898 + n * 37.7) * 43758.5453);
  float hurry = Falls * (0.5 + 1.3 * r1);
  g.y += hurry + 0.35 * sin(hurry * 2.3 + r1 * 40.0) + r1 * 19.0;
  float row = floor(g.y);
  row -= 512.0 * floor(row / 512.0);
  float r2 = frac(sin(dot(float2(col, row), float2(41.31, 17.77)) + n * 5.1) * 24634.6345);
  float2 f = float2(frac(g.x), frac(g.y));
  float bend = 0.5 + 0.10 * sin(Q.z * 17.0 + r1 * 60.0) + 0.24 * (r2 - 0.5);
  float wide = (0.045 + 0.20 * r2) * saturate(1.25 - f.y * 1.35);
  float stroke = step(abs(f.x - bend), wide) * step(0.06, f.y) * step(r2, Wet * 0.34);
  drawn = max(drawn, stroke);
  bright = max(bright, stroke * step(f.x, bend - wide * 0.1));
}
float2 b = float2(side + 0.031 * sin(floor(Q.z * 9.0) * 2.7), Q.z) * 9.0;
float2 cell = floor(b);
float r4 = frac(sin(dot(cell, float2(27.17, 91.7))) * 15731.743);
float r5 = frac(r4 * 91.3);
float slow = floor(Falls * 0.4 + r5 * 7.0);
float r6 = frac(sin(slow * 3.7 + r4 * 100.0) * 9137.13);
float2 q = frac(b) - float2(0.14 + 0.72 * r5, 0.14 + 0.72 * r6);
float bead = step(length(q * float2(1.0, 0.8)), 0.035 + 0.09 * frac(r6 * 7.7)) * step(r4, Wet * 0.55);
drawn = max(drawn, bead);
bright = max(bright, bead * step(q.x + q.y, 0.0));
float3 c = lerp(Haze * 0.62, lerp(Haze, Day, 0.5), bright);

//# CEIL
// The lid of cloud over a storm, seen from below: long rolls one behind the other, each with a round, lobed edge, laid over the next like shingles. V is the way from the
// eye, High how far the lid hangs above it, At the place of the eye in the air that comes along, all in metres; x is the way the wind blows.
// Cover: 0 open sky, 1 closed. Flash: lightning inside it, over the place FlashAt (metres from the eye).
float Dist = High / max(V.z, 0.0005);
float2 X = At + V.xy * Dist;
float farther = 1.0 - exp(-Dist / 5200.0);
float4 d0 = Texture2DSample(Noise, NoiseSampler, X / float2(640.0, 900.0));
float4 d1 = Texture2DSample(Noise, NoiseSampler, X / float2(150.0, 260.0) + 0.4);
float brush = ((d0.g - 0.5) * 0.6 + (d1.r - 0.5) * 0.4) * (1.0 - 0.8 * farther);
float t = X.x / 1500.0 + 0.55 * sin(X.y / 2900.0 + 1.3) + 0.28 * sin(X.y / 1310.0 + X.x / 4700.0 + 4.0) + brush * 0.10;
float row = floor(t) + 1.0;
float f = -1.0;
float h = 0.0;
for (int i = 0; i < 3; i++) {
  if (f < 0.0) {
    row -= i > 0 ? 1.0 : 0.0;
    h = frac(sin(row * 12.9898 + 3.1) * 43758.5453);
    float u = X.y / lerp(760.0, 1350.0, h) + h * 17.0 + 0.30 * sin(X.y / 830.0 + h * 40.0);
    float lobe = pow(abs(sin(3.14159 * u)), 0.58) * 0.32 + pow(abs(sin(3.14159 * u * 2.63 + h * 9.0)), 0.7) * 0.12;
    f = t - row - 0.12 + lobe - 0.25 * h;
  }
}
// the edge catches what light is left; behind it the roll is dark, and it grows paler until the next one throws its shade on it
float body = 0.42 + 0.26 * sin(X.y / 1700.0 + h * 30.0) * sin(X.x / 2300.0 + h * 11.0) + 0.20 * (h - 0.5) + brush * 0.45;
float rise = smoothstep(0.10, 0.75, f + brush * 0.25);
float tone = lerp(0.10, body + 0.18, rise);
tone += 0.62 * (1.0 - smoothstep(0.015, 0.045, f + brush * 0.10)) + 0.26 * (1.0 - smoothstep(0.075, 0.115, f + brush * 0.16));
tone += 0.12 * farther;
float steps = tone * 5.0;
tone = lerp(tone, (floor(steps) + smoothstep(0.36, 0.64, frac(steps))) / 5.0, 0.80);
float3 c = lerp(CeilDark, CeilMid, smoothstep(0.0, 0.50, tone));
c = lerp(c, CeilPale, smoothstep(0.50, 1.0, tone)) * Day;
// lightning lights it from within, and the edges most
float2 bolt = V.xy * Dist - FlashAt;
float lit = Flash * (exp(-dot(bolt, bolt) / 2600000.0) + 0.22 * exp(-dot(bolt, bolt) / 16000000.0)) * smoothstep(0.05, 0.75, tone + 0.25);
c = lerp(c, float3(0.72, 0.82, 0.92), lit * 0.9);
// it ends far out, in round billows: under it a strip of the open sky is left
float turnAt = atan2(V.y, V.x);
float round1 = pow(abs(sin(turnAt * 9.0 + 1.7 * sin(turnAt * 5.0))), 0.6), round2 = pow(abs(sin(turnAt * 25.0 + 2.0 * sin(turnAt * 8.0 + 1.0))), 0.7);
float rim = V.z - High / (10500.0 + 2500.0 * sin(turnAt * 3.0 + 0.7)) + 0.016 * round1 + 0.007 * round2 - 0.012;
c = lerp(c, CeilPale * Day, (1.0 - smoothstep(0.002, 0.007, rim + brush * 0.02)) * 0.7);
float shut = smoothstep(0.10, 0.90, Cover);
float drawn = step(0.0, f) * step(f, (shut * (1.0 + 0.6 * h) - 0.25 * (1.0 - shut) * (0.6 - h)) * 1.4) * step(0.0, rim);
c = lerp(c, lerp(Haze, HazeSun, 0.15), (1.0 - exp(-max(Dist - 900.0, 0.0) / 8200.0)) * 0.72);
