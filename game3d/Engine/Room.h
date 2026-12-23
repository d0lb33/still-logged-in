#pragma once
#include "Common.h"
#include "Air.h"

// How a baked room is stored and lit. Shared by Room.metal and City.metal.
struct Vtx {
    packed_float3 p;
    packed_char4 n;          // w = which reflection
    packed_float2 t;         // the scan, in repeats
    packed_ushort2 l;        // place on the light sheet
};
struct Mat {
    float4 color;            // w = cut-out threshold
    float4 rough;            // lo, hi, metal, bumps
    float4 more;             // coat, sheen, mirror, metal comes from the picture
    float4 emit;             // rgb, w = layer
};
struct RoomU {
    float4 level;            // three light layers, w = how wet
    float4 air;              // rgb, thickness
    float4 info;             // reflections, their last mip, layers
    float4 at[6], lo[6], hi[6];
    // The street outside, shining in by the doors. The front stands across y.
    float4 door;             // y of the doors, what glass lets by, lamps, and how much the floor throws back; 0 when nothing comes in
    float4 roof, bulbs;      // the lit ceiling out there: x from, x to, y from, y to; colour, height
    float4 ground, wet;      // the pavement it lights, the same way
    float4 from[3], to[3];   // x of the glass: six panes in the doors, three over them
    float4 band, gap;        // how high both sorts stand: z from, z to, twice; and what is open between two leaves: x from, x to, z from, z to
    float4 lamp[4], sodium;  // street lamps: place, strength; their colour
};
struct Node { float4x4 m; float4 held; };   // held.x = lifted into the hand; yzw = light from the room it swings into

struct Out {
    float4 position [[position]];
    float3 world;
    float3 n;
    float3 home;             // where the light sheet thinks this is
    float2 t;
    float2 l;
    uint probe [[flat]];
    float clip [[clip_distance]] [1];
};
struct In {
    float4 position [[position]];
    float3 world;
    float3 n;
    float3 home;
    float2 t;
    float2 l;
    uint probe [[flat]];
};

// ---------------------------------------------------------------- light
struct Lit { float3 e; float3 way; };       // what arrives, and the way it leans

static Lit gather(In in, float3 ng, float3 n, constant RoomU &r, array<texture2d<half>, 3> light, array<texture2d<half>, 3> way) {
    Lit o = {0, 0};
    float sum = 1e-5;
    for (int k = 0; k < int(r.info.z); k++) {
        if (r.level[k] <= 0.001) continue;
        float3 e = float3(light[k].sample(sheet, in.l).rgb) * r.level[k];
        float3 w = float3(way[k].sample(sheet, in.l).rgb) * 2 - 1;
        float a = dot(e, float3(0.3, 0.59, 0.11));
        o.e += e * max(0.0, 1 + dot(n - ng, w));
        o.way += w * a;
        sum += a;
    }
    o.way /= sum;
    return o;
}
// How much of a bright level sheet shows through the doors, from p. Its rows are summed; along a row the answer is exact, so the frames throw soft shadows.
static float sheetLight(float3 p, float3 n, float4 s, float h, int rows, constant RoomU &r, thread float3 &way) {
    float d = p.y - r.door.x, dy = (s.w - s.z) / rows, rise = h - p.z, e = 0;
    for (int k = 0; k < rows; k++) {
        float y = s.z + (k + 0.5) * dy, near = d / (p.y - y - 0.5 * dy), far = d / (p.y - y + 0.5 * dy), t = d / (p.y - y);
        float z = p.z + t * rise, wide = abs((near - far) * rise) * 0.5 + 0.006;
        float3 up = saturate((min(float3(r.band.yw, r.gap.w), z + wide) - max(float3(r.band.xz, r.gap.z), z - wide)) / (2 * wide)) * float3(r.door.yy, 1);
        if (up.x + up.y + up.z <= 0) continue;
        float a = mix(p.x, s.x, t), b = mix(p.x, s.y, t);
        float3 l0 = max(a, r.from[0].xyz), h0 = min(b, r.to[0].xyz), o0 = max(0.0, h0 - l0) * up.x, l1 = max(a, r.from[1].xyz), h1 = min(b, r.to[1].xyz), o1 = max(0.0, h1 - l1) * up.x;
        float3 l2 = max(a, r.from[2].xyz), h2 = min(b, r.to[2].xyz), o2 = max(0.0, h2 - l2) * up.y;
        float l3 = max(a, r.gap.x), h3 = min(b, r.gap.y), o3 = max(0.0, h3 - l3) * up.z;
        float all = dot(o0 + o1 + o2, float3(1)) + o3;
        if (all <= 0) continue;
        float mid = 0.5 * (dot(o0, l0 + h0) + dot(o1, l1 + h1) + dot(o2, l2 + h2) + o3 * (l3 + h3)) / all;
        float3 q = float3((mid - p.x) / t, y - p.y, rise);
        float q2 = dot(q, q), inv = rsqrt(q2), g = all / t * dy * abs(rise) * inv * saturate(dot(n, q) * inv) / q2;
        e += g; way += q * inv * g;
    }
    return e;
}
static float3 streetLight(float3 p, float3 n, constant RoomU &r, bool rough, thread float3 &way) {      // rough: only for a reflection
    float d = p.y - r.door.x;
    if (r.door.w <= 0) return 0;
    float out = d < 0.03 ? 1.0 : n.y > -0.2 ? 0.0 : 1 - smoothstep(0.03, 0.75, d);          // the outer side of a door stands right under the bulbs, and leaves them bit by bit as it swings in
    float3 under = 0;
    if (out > 0) {
        if (n.y > -0.2) return 0;
        float3 e = 0, o = 0;
        for (int k = 0; k < 9; k++) {
            float2 s = float2(k % 3 + 0.5, k / 3 + 0.5) / 3;
            float3 q = float3(mix(r.roof.x, r.roof.y, s.x), mix(r.roof.z, r.roof.w, s.y), r.bulbs.w) - p, g = float3(mix(r.ground.x, r.ground.y, s.x), mix(r.ground.z, r.ground.w, s.y), r.wet.w) - p;
            float q2 = dot(q, q) + 0.3, g2 = dot(g, g) + 0.3, a = saturate(dot(n, q)) * abs(q.z) / (q2 * q2), b = saturate(dot(n, g)) * abs(g.z) / (g2 * g2);
            e += r.bulbs.rgb * a * (r.roof.y - r.roof.x) * (r.roof.w - r.roof.z) / 9 + r.wet.rgb * b * (r.ground.y - r.ground.x) * (r.ground.w - r.ground.z) / 9;
            o += normalize(q) * a * r.bulbs.g * 3;
        }
        way += o * out; under = e * out;
        if (out >= 1) return e;
    }
    float3 w = 0, e = r.bulbs.rgb * sheetLight(p, n, r.roof, r.bulbs.w, rough ? 2 : 4, r, w);
    way += w * r.bulbs.g * (1 - out); w = 0;
    e += r.wet.rgb * sheetLight(p, n, r.ground, r.wet.w, 1, r, w);
    way += w * r.wet.g * (1 - out);
    if (rough) return under + e * (1 - out);
    for (int k = 0; k < int(r.door.z); k++) {
        float3 q = r.lamp[k].xyz - p;
        float t = d / -q.y, x = p.x + t * q.x, z = p.z + t * q.z, soft = 0.004 + 0.11 * t, k1 = 1 / soft;
        float3 up = saturate((z - float3(r.band.xz, r.gap.z)) * k1 + 0.5) * saturate((float3(r.band.yw, r.gap.w) - z) * k1 + 0.5) * float3(r.door.yy, 1);
        if (up.x + up.y + up.z <= 0) continue;
        float3 a = saturate((x - r.from[0].xyz) * k1 + 0.5) * saturate((r.to[0].xyz - x) * k1 + 0.5) + saturate((x - r.from[1].xyz) * k1 + 0.5) * saturate((r.to[1].xyz - x) * k1 + 0.5), b = saturate((x - r.from[2].xyz) * k1 + 0.5) * saturate((r.to[2].xyz - x) * k1 + 0.5);
        float by = dot(a, float3(1)) * up.x + dot(b, float3(1)) * up.y + saturate((x - r.gap.x) * k1 + 0.5) * saturate((r.gap.y - x) * k1 + 0.5) * up.z;
        float q2 = dot(q, q), inv = rsqrt(q2), g = min(by, 1.0) * r.lamp[k].w * saturate(dot(n, q) * inv) / q2;
        e += r.sodium.rgb * g; way += q * inv * g * r.sodium.g * (1 - out);
    }
    return under + e * (1 - out);
}
static float3 reflection(float3 p, float3 d, uint k, float rough, constant RoomU &r, texturecube_array<half> probes) {
    // Send the ray to the walls of its box, so the picture sits still as you walk.
    float3 inv = 1 / (d + sign(d) * 1e-5 + 1e-6);
    float3 a = (r.hi[k].xyz + 0.05 - p) * inv, b = (r.lo[k].xyz - 0.05 - p) * inv;
    float3 m = max(a, b);
    float t = max(0.05, min(m.x, min(m.y, m.z)));
    float3 q = p + d * t - r.at[k].xyz;
    float3 c = 0;
    float lod = sqrt(saturate(rough)) * r.info.y;
    for (int l = 0; l < int(r.info.z); l++)
        if (r.level[l] > 0.001) c += float3(probes.sample(smooth, float3(q.x, q.z, -q.y), k * uint(r.info.z) + l, level(lod)).rgb) * r.level[l];
    return c;
}
static float3 envelope(float3 f0, float rough, float nv) {     // Karis's fit of the split-sum table
    float4 r = rough * float4(-1, -0.0275, -0.572, 0.022) + float4(1, 0.0425, 1.04, -0.04);
    float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    float2 ab = float2(-1.04, 1.04) * a + r.zw;
    return f0 * ab.x + ab.y;
}
static float ggx(float nh, float nv, float nl, float rough) {
    float a = max(rough * rough, 0.004), a2 = a * a;
    float d = nh * nh * (a2 - 1) + 1;
    float k = a * 0.5;
    return a2 / (M_PI_F * d * d) * 0.25 / ((nv * (1 - k) + k) * (nl * (1 - k) + k));
}
static float3 bend(float3 n, float2 xy, float3 p, float2 uv) {  // normal map without stored tangents
    float3 dp1 = dfdx(p), dp2 = dfdy(p);
    float2 d1 = dfdx(uv), d2 = dfdy(uv);
    float3 a = cross(dp2, n), b = cross(n, dp1);
    float3 t = a * d1.x + b * d2.x, s = a * d1.y + b * d2.y;
    float k = rsqrt(max(max(dot(t, t), dot(s, s)), 1e-20));
    return normalize(t * k * xy.x - s * k * xy.y + n * sqrt(max(0.05, 1 - dot(xy, xy))));
}
static float3 fog(float3 c, float3 p, constant RoomU &r, constant Frame &f) {
    float3 wet = 0; float share = f.wet.x > 0.5 ? airShare(f) : 0.0;
    if (share > 0) { wet = throughAir(c, 1, p, f); if (share > 0.99) return wet; }
    float d = distance(p, f.eye.xyz);
    float k = 1 - exp(-d * r.air.w);
    return mix(mix(c, r.air.rgb * dot(r.level.xyz, float3(0.25, 1, 0.3)), k), wet, share);
}

