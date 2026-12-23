#pragma once
#include "Common.h"

// Wet air: a coarse grid in front of the lens holds the light that comes to the eye on the way to each place, and how much of what lies there still gets through.
// Air.metal fills it once a picture; everything that calls fog() reads it here. Its slices are thin near the eye and thick far away.

/// xyz: light picked up on the way, w: what is left of the light from there.
static float4 airTo(float4 clip, constant Frame &f) {
    float2 uv = clip.xy / clip.w * float2(0.5, -0.5) + 0.5;
    float k = log(max(clip.w, f.wet.y) / f.wet.y) * f.wet.z;
    float3 edge = float3(f.cells.w, f.cells.w * 16.0 / 9.0, f.wet.w) * 0.5;
    float4 a = f.air.sample(smooth, clamp(float3(uv, k) - float3(0, 0, edge.z), edge, 1 - edge) * f.cells.xyz, level(0));
    return mix(float4(0, 0, 0, 1), a, saturate(k / f.wet.w));
}
static float gustNoise(float2 p) {
    float2 i = floor(p), t = p - i;
    t = t * t * (3 - 2 * t);
    uint2 k = uint2(int2(i) + 32768);
    uint n = k.x * 7349U + k.y * 9151U;
    return mix(mix(hash1(n), hash1(n + 7349U), t.x), mix(hash1(n + 9151U), hash1(n + 7349U + 9151U), t.x), t.y);
}
/// Rain that is on its way: a grey wall between here and there, from the ground to the clouds. Only what falls more than round the lens: that is in the grid already.
/// What it leaves of the light from there.
static float rainLeft(float3 from, float3 to, constant Frame &f) {
    float more = f.rains.x - f.rains.y;
    if (f.front.w < 0.5 || more <= 0.02) return 1;
    float a = f.front.z - dot(from.xy, f.front.xy), b = f.front.z - dot(to.xy, f.front.xy);          // how long it has been raining at either end
    if (max(a, b) <= -14) return 1;                                         // and looking back out of it, what lies between here and its edge
    float in_ = saturate((max(b, a) + 14) / max(abs(b - a), 1e-4)), l = distance(from, to) * in_;
    float side = dot(to.xy, float2(-f.front.y, f.front.x)) / max(length(f.front.xy), 1e-5) / max(distance(from.xy, to.xy), 1.0);     // shafts of it, side by side
    float veil = 0.55 + 0.9 * gustNoise(float2(side * 9.0, f.front.z * 0.02)) * (0.6 + 0.8 * gustNoise(float2(side * 41.0 + 3.0, 0.5)));
    float across = (b - a) / max(length(f.front.xy) * distance(from.xy, to.xy), 1e-4);                // looking along it there is no edge to see
    return exp(-l * 0.0085 * more * veil * mix(smoothstep(0.0, 0.62, across), 1.0, smoothstep(-14.0, 0.0, a)));
}
static float3 behindRain(float3 c, float3 from, float3 to, float cover, constant Frame &f) {
    float k = rainLeft(from, to, f);
    if (k >= 1) return c;
    float low = exp(-max(to.z - from.z, 0.0) / max(distance(from.xy, to.xy), 1.0) * 5.0);          // the city lights it from below
    return c * k + (f.haze.rgb * (0.55 + 1.1 * low) + float3(0.60, 0.74, 1.0) * f.sky.z * (0.003 + 0.017 * low) + float3(0.68, 0.79, 1.0) * f.bolt.w * 0.05) * (1 - k) * cover;
}
/// How wet the ground is at a place: the street darkens where the rain has got to.
static float wetAt(float2 p, constant Frame &f) {
    return f.front.w < 0.5 ? f.sky.x : max(f.sky.x, saturate((f.front.z - dot(p, f.front.xy)) / 22.0) * step(0.02, f.rains.x));
}
/// cover: 1 for something solid, less for a pane that only covers so much of what is behind it.
static float3 throughAir(float3 c, float cover, float3 p, constant Frame &f) {
    float far = f.wet.y * exp(1 / f.wet.z);
    bool wet = f.wet.x > 1.5;                                               // the picture in the wet road: below the ground the grid holds the air of the mirrored street
    float4 h = (wet ? f.mirrorProj : f.viewProj) * float4(p, 1);
    if (!wet) c = behindRain(c, f.eye.xyz, p, cover, f);
    if (h.w > far) { float k = exp(-(h.w - far) * f.haze.w); c = c * k + f.haze.rgb * (1 - k) * cover; }
    float4 a = airTo(h, f);
    if (wet) {                                                              // only from the ground on: the road adds the rest of the way itself
        float3 q = float3(p.xy, 2 * f.fwd.w - p.z);
        float s = (f.eye.z - f.fwd.w) / max(f.eye.z - q.z, 0.01);
        float4 g = airTo(f.viewProj * float4(mix(f.eye.xyz, q, saturate(s)), 1), f);
        a = float4(max(a.rgb - g.rgb, 0.0), a.a) / max(g.a, 0.02);
        a.a = min(a.a, 1.0);
    }
    return c * a.a + a.rgb * cover;
}
/// 1: all of the wet air, 0: only the plain haze. Between them while a warm phone gives it up.
static float airShare(constant Frame &f) { return 1 - fract(f.wet.x) / 0.4; }
/// What the air leaves of a light at p. For sparks and halos, which only add.
static float airLeft(float3 p, float d, constant Frame &f) {
    if (f.wet.x < 0.5) return exp(-d * 0.0045);
    float4 h = (f.wet.x > 1.5 ? f.mirrorProj : f.viewProj) * float4(p, 1);
    if (h.w <= f.wet.y) return 1;
    float far = f.wet.y * exp(1 / f.wet.z);
    return mix(exp(-d * 0.0045), rainLeft(f.eye.xyz, p, f) * airTo(h, f).a * (h.w > far ? exp(-(h.w - far) * f.haze.w) : 1.0), airShare(f));
}

/// A beam far off: the thicker the air the more of it shows, until the air between swallows it.
static float lightThroughAir(float3 p, constant Frame &f) { return f.wet.x < 0.5 ? 1.0 : mix(1.0, min(f.haze.w / 0.0045, 4.0) * min(1.0, airLeft(p, 0, f) * 1.9), airShare(f)); }
constant float3 BOLT = float3(0.68, 0.79, 1.0);
/// The edge of a strong front as it stands over the sea: a wall of rolled cloud with a torn lip, black underneath, the town on its belly and lightning inside it.
/// It is one standing surface along the front's line, sixteen seconds ahead of the rain, so it grows by itself as it comes and closes overhead.
/// plain: the sky without it. part: 1 what lies under its lip, before the rain is drawn over it; 2 its face, which stands before the rain; 3 both.
static float3 frontWall(float3 c, float3 plain, float3 d, int part, constant Frame &f) {
    float strong = smoothstep(0.25, 0.7, f.rains.x - f.rains.y);
    if (f.front.w < 1.5 || strong <= 0) return c;                             // 2: the wall is on (Weather.brews)
    float flat_ = max(length(d.xy), 1e-4), steep = max(d.z, 0.0) / flat_;
    float2 h = d.xy / flat_, line = float2(-f.front.y, f.front.x) / max(length(f.front.xy), 1e-5);
    float A = f.front.z - dot(f.eye.xy, f.front.xy) + 16.0, to = -dot(h, f.front.xy);                 // seconds until it is overhead, below 0; and how fast one meets it that way
    if (A < 0) A *= 1 - A / 18.0;                                             // seen from far: it stands low over the sea for a long while, and comes over at the same second as before
    // Along the front's own line one would look at its edge from the side and see a cut: it is torn there, and gives way over a third of the view.
    float cosb = to / max(length(f.front.xy), 1e-5) + 0.22 * (gustNoise(float2(atan2(d.y, d.x) * 5.0, steep * 4.0 + 3.0)) - 0.5) + 0.12 * (gustNoise(float2(atan2(d.y, d.x) * 17.0, steep * 13.0)) - 0.5);
    float grow = max(A, 0.0) * steep / (max(length(f.front.xy), 1e-5) * 300.0), side = smoothstep(-0.04 - grow, 0.34 - grow, cosb);
    if (side <= 0) return c;
    if (A >= 0) return part & 1 ? mix(c, plain * 0.34 + f.haze.rgb * 0.30, strong * side) : c;
    if (to <= 1e-5) return c;
    float S = -A / to;
    if (S > 16000) return c;
    float fine = exp(-S / 1600.0), H = steep * S, u = dot(f.eye.xy + h * S, line);                   // metres up its face, metres along it
    float lip = 230 + 120 * (gustNoise(float2(u / 330.0, 1.5)) - 0.5) + 46 * fine * (gustNoise(float2(u / 74.0, 4.5)) - 0.5);
    float top = 980 + 620 * (gustNoise(float2(u / 860.0, 7.5)) - 0.5) + 190 * fine * (gustNoise(float2(u / 210.0, H / 260.0)) - 0.5);
    if (H > top + 40) return c;
    float roll = gustNoise(float2(u / 270.0 + H / 420.0, H / 62.0 + f.front.z * 0.012)) * 0.6 + gustNoise(float2(u / 88.0 - H / 160.0, H / 23.0)) * 0.4;       // shelves, one above the other
    float glow, above = max(H - lip, 0.0), body = smoothstep(top + 40, top - 150, H), face = smoothstep(lip - 12, lip + 16, H);
    glow = exp(-above / 110.0) * (0.35 + 0.9 * roll);
    float3 wall = plain * (0.10 + 0.34 * roll * roll) + (f.haze.rgb * 0.5 + float3(0.0125, 0.0074, 0.0040)) * glow + float3(0.60, 0.74, 1.0) * f.sky.z * 0.020 * roll * smoothstep(top - 420, top, H);
    float3 under = plain * 0.10 + f.haze.rgb * 0.10;
    if (f.bolt.w > 0) { float a = saturate(dot(d, f.bolt.xyz)); wall += BOLT * f.bolt.w * (0.02 + 0.55 * pow(a, 14.0)) * roll * roll * 1.6; under += BOLT * f.bolt.w * 0.03 * pow(a, 8.0); }
    float k = strong * side * body * exp(-S / 9000.0);
    if (part & 1) c = mix(c, under, k * (1 - face));
    return part & 2 ? mix(c, wall, k * face) : c;
}
/// The sky behind all of it. ray: as long as it needs to be to go one metre deep.
static float3 skyThroughAir(float3 c, float3 ray, constant Frame &f) {
    if (f.wet.x < 0.5) return c;
    float3 before = c;
    float far = f.wet.y * exp(1 / f.wet.z) * 0.999;
    float3 from = f.eye.xyz;
    if (f.wet.x > 1.5) from.z = 2 * f.fwd.w - from.z;
    float3 p = from + ray * far, d = normalize(ray);
    float3 plain = c;
    c = frontWall(c, plain, d, 1, f);
    if (f.front.w > 0.5) c = behindRain(c, from, from + d * min(6000.0, (250.0 + 190.0 * gustNoise(float2(atan2(d.y, d.x) * 5.0, f.front.z * 0.03))) / max(d.z, 1e-3)), 1, f);
    c = frontWall(c, plain, d, 2, f);
    float high = max(p.z, 0.0), more = (f.haze.w - 0.0045) * exp(-high / 38.0) * min(38.0 / max(d.z, 0.002), 900.0);      // the haze of today was never drawn before the sky, and its sky is as it should be
    float k = exp(-max(more, 0.0));
    c = c * k + f.haze.rgb * (1 - k);
    // likewise nearer by: only light goes on top of today's sky, and only thicker air takes from it
    float4 a = airTo((f.wet.x > 1.5 ? f.mirrorProj : f.viewProj) * float4(p, 1), f);
    float some = saturate((f.haze.w - 0.0045) / 0.006);
    return mix(before, c * mix(1.0, a.a, some) + a.rgb, airShare(f));
}

// ---------------------------------------------------------------- wind: gusts are fronts that travel over the city. The same sum as Weather.wind(at:) in Swift
/// The swell: slope x y and height, metres. high: f.more.w, 0 = the flat sea. fine: how much of the short waves to give. The same sum as Weather.sea(at:) in Swift.
static float3 swellAt(float2 p, float t, float high, float fine = 1) {
    if (high <= 0) return 0;
    const float4 wave[4] = {float4(-0.500, 0.866, 26.0, 1.00), float4(-0.820, 0.572, 17.0, 0.62), float4(-0.150, 0.989, 11.0, 0.42), float4(-0.951, 0.309, 6.5, 0.20)};
    float3 s = 0;
    for (int i = 0; i < 4; i++) {
        float2 d = wave[i].xy; float k = 6.2832 / wave[i].z, x = dot(p, d) * k - t * sqrt(9.8 * k);
        float a = high * wave[i].w * (0.62 + 0.38 * sin(dot(p, float2(d.y, -d.x)) * k * 0.23 + t * 0.13 + float(i) * 1.7)) * (i < 2 ? 1.0 : fine);      // they come in groups, and no crest is endless
        s += float3(-d * k * a * (sin(x) + 0.44 * sin(2 * x)), a * (cos(x) + 0.22 * cos(2 * x)));      // steeper tops, longer hollows
    }
    return s;
}
/// xy: metres a second, z: 0 lull ... 1 the middle of a gust.
static float3 windAt(float2 p, constant Frame &f) {
    const float2 way = float2(-0.9517, -0.3070);
    float2 q = p - f.gust.xy, a = float2(dot(q, way) / 34.0, dot(q, float2(-way.y, way.x)) / 75.0);
    float g = smoothstep(0.42, 0.80, gustNoise(a) * 0.72 + gustNoise(a * 2.7 + 9.0) * 0.28);
    float2 turn = float2(cos(f.more.z), sin(f.more.z));
    return float3(float2(way.x * turn.x - way.y * turn.y, way.x * turn.y + way.y * turn.x) * f.gust.z * (1 + f.gust.w * (g * 1.6 - 0.45)), g);
}

// ---------------------------------------------------------------- lightning: Lightning.swift
constant float3 MOON = float3(-0.42, 0.60, 0.68);
/// Light of the flash on a surface, as the baked light is measured: multiply by the colour of the thing. Nothing when there is none.
static float3 boltLight(float3 p, float3 n, constant Frame &f) {
    if (f.bolt.w <= 0 && f.sky.z <= 0) return 0;
    if (all(p > float3(-9.1, 0.8, -2)) && all(p < float3(9.2, 39.9, 11.5))) return 0;       // the rooms of the theatre have no windows
    constexpr sampler near(filter::linear, compare_func::less_equal);
    float seen = 1;
    if (dot(f.bolt.xyz, f.bolt.xyz) > 0.5 && f.boltProj[3][3] > 0.5) {                                                // there is a picture of who stands in whose light: the flash's, or the moon's
        float4 h = f.boltProj * float4(p + n * 0.08, 1);
        float2 uv = h.xy * float2(0.5, -0.5) + 0.5, e = abs(h.xy);
        if (max(e.x, e.y) < 0.99) {
            seen = 0;
            for (int i = 0; i < 4; i++) seen += 0.25 * f.boltSeen.sample_compare(near, uv + (float2(i & 1, i >> 1) - 0.5) * 1.2 / 2048.0, h.z - 0.0006, level(0));
            seen = mix(seen, 1.0, smoothstep(0.85, 0.99, max(e.x, e.y)));
        }
    }
    float3 moon = float3(0.60, 0.74, 1.0) * f.sky.z * (0.036 * saturate(dot(n, normalize(MOON))) * (f.bolt.w > 0 ? 0.6 : mix(1.0, seen, saturate(length(f.bolt.xyz) * 4 - 3))) + 0.006);
    if (f.bolt.w <= 0) return moon;
    return BOLT * f.bolt.w * (saturate(dot(n, f.bolt.xyz)) * seen * 2.6 + 0.022 + 0.016 * n.z) + moon;
}
/// The sky when it clears: the clouds tear, stars and the moon stand in the gaps, and the edges of the clouds shine near it. c: the closed sky there.
static float3 clearSky(float3 c, float3 d, float cloud, constant Frame &f) {
    float open = 1 - f.sky.w, bank = 0;
    if (f.front.w > 0.5) {                                                  // the clouds of the front come over from the sea, their edge torn, dark underneath
        float2 p = f.eye.xy + d.xy * min(620.0 / max(d.z, 0.02), 9000.0);
        bank = smoothstep(-52.0, 10.0, f.front.z - dot(p, f.front.xy) + 44.0 * (gustNoise(p / 240.0) - 0.5) + 9.0 * (gustNoise(p / 70.0) - 0.5)) * step(f.rains.y, f.rains.x + 0.02);
        c *= 1 - (0.62 - 0.5 * gustNoise(p / 150.0)) * bank * open; c += float3(0.60, 0.74, 1.0) * f.sky.z * 0.016 * bank * (1 - bank) * 4.0 * smoothstep(0.03, 0.15, d.z); open *= 1 - bank;
    }
    if (open <= 0.01 && f.sky.z <= 0.01) return c;
    float2 q = d.xy / (max(d.z, 0.0) + 0.22) * 1.6 + f.gust.xy * 0.0009;
    float n = gustNoise(q) * 0.55 + gustNoise(q * 2.3 + 5.0) * 0.28 + gustNoise(q * 5.1 + 11.0) * 0.12 + gustNoise(q * 11.0) * 0.05;
    float hole = smoothstep(0.62 - open * 0.38, 0.80 - open * 0.30, n + 0.06 * smoothstep(0.02, 0.0, cloud)) * smoothstep(0.02, 0.2, d.z);
    float m = dot(d, normalize(MOON)), off = acos(clamp(m, -1.0, 1.0));
    float edge = hole * (1 - hole) * 4.0;
    float3 night = float3(0.0016, 0.0026, 0.0052) + float3(0.0010, 0.0014, 0.0024) * (1 - d.z);
    float2 s = floor(d.xy / (d.z + 1.0) * 420.0); uint k = uint2(int2(s) + 4096).x * 7349U + uint2(int2(s) + 4096).y * 9151U;
    night += step(0.9975, hash1(k)) * hash1(k + 5) * 0.05 * smoothstep(0.1, 0.4, d.z);
    float disc = smoothstep(0.0125, 0.0112, off) * (0.75 + 0.25 * gustNoise(d.xy * 260.0));
    float3 light = float3(0.86, 0.93, 1.0) * f.sky.z;
    night += light * (disc * 3.0 + 0.030 * exp(-off * 14.0));
    float3 thick = c * mix(1.0, 0.65, open) + light * (0.055 * exp(-off * 5.0) + 0.16 * edge * exp(-off * 4.0) + 0.0035);
    return mix(thick, night, hole);
}
/// The clouds lit from within. cloud: how bright they are there on an ordinary night.
static float3 boltSky(float3 d, float cloud, constant Frame &f) {
    if (f.bolt.w <= 0) return 0;
    float a = saturate(dot(normalize(float3(d.xy, max(d.z, 0.0)) + 1e-4), f.bolt.xyz));
    float thick = smoothstep(0.0, 0.05, cloud);
    return BOLT * f.bolt.w * (0.012 + 0.05 * thick + (0.10 + 0.75 * thick * thick) * pow(a, 6.0));
}

