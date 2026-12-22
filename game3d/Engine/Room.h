#pragma once
#include "Common.h"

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
    float d = distance(p, f.eye.xyz);
    float k = 1 - exp(-d * r.air.w);
    return mix(c, r.air.rgb * dot(r.level.xyz, float3(0.25, 1, 0.3)), k);
}

