#pragma once
#include <metal_stdlib>
using namespace metal;

// Blender's world everywhere: metres, Z up, the theatre facing -Y.
// A solid thing has no holes. Its shader may then not have the word discard in it at all, or the chip shades everything that lies hidden behind it as well.
constant bool WHOLE_SET [[function_constant(7)]];
constant bool WHOLE = is_function_constant_defined(WHOLE_SET) && WHOLE_SET;
struct Frame {
    float4x4 viewProj;
    float4x4 mirrorProj;     // the same view, seen from under the floor
    float4x4 torchProj;
    float4 eye;              // xyz, w = time
    float4 right;            // xyz, w = projection scale x
    float4 ahead;            // level, w = projection scale y
    float4 fwd;              // where the lens points, w = height of the mirror
    float4 up;
    float4 size;             // width, height, 1/width, 1/height
    float4 look;             // rain, bloom, grain, film mix
    float4 light;            // the street: night, neon, house, name
    float4 torchAt;          // xyz, w = power
    float4 torchDir;         // xyz, w = cosine of the edge
    float4 bounce;           // where the torch lands, w = strength
    float4 mood;             // dread, black, colour drained, breath
    float4 touches[8];       // x, y, start, strength
    float4 drive;            // x = 1 when the spotlight is a car's two headlamps, yzw = which way is right for that car
    // the weather: Air.h, Air.swift, Weather.swift
    float4x4 boltProj;       // the city as the lightning sees it
    float4 bolt;             // towards the flash, w = how bright it is now
    float4 wet;              // x: 1 = the air is a grid, 2 = the same seen in the wet road, 0 = plain haze; near end, 1 / log(far / near), 1 / slices
    float4 gust;             // how far the gusts have travelled x y, mean wind m/s, how gusty
    float4 cells;            // how much of the grid is in use, across, up, deep; 1 / cells across in use
    float4 sky;              // how wet the streets are, how much rain, moon, cloud
    float4 front;            // other air on its way: age of it at a place, s = z - dot(place, xy), below 0 not there yet; w: 1 = there is one
    float4 rains;            // rain behind the front and round the lens; the ground ahead of it and behind it, how wet
    float4 more;             // puddles, size of the drops, how far the wind has turned, degrees
    float4 haze;             // plain haze for where the grid does not reach: colour, thickness
    texture3d<float> air;    // light on the way to a place, and what is left of what lies behind it
    depth2d<float> boltSeen;
};

struct Full { float4 position [[position]]; float2 uv; };

static inline float hash1(uint n) {
    n = (n << 13U) ^ n;
    n = n * (n * n * 15731U + 789221U) + 1376312589U;
    return float(n & 0x7fffffffU) / float(0x7fffffff);
}
static inline float3 hash3(uint n) { return float3(hash1(n), hash1(n + 57131U), hash1(n + 91711U)); }
static inline float2 hash22(float2 p) {
    float3 q = fract(float3(p.xyx) * float3(.1031, .1030, .0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
}

constexpr sampler sheet(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(4));
constexpr sampler tiled(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));
constexpr sampler smooth(filter::linear, mip_filter::linear, address::clamp_to_edge);
constexpr sampler wrapped(filter::linear, mip_filter::linear, s_address::repeat, t_address::clamp_to_edge);
constexpr sampler shade(filter::linear, address::clamp_to_edge, compare_func::less_equal);

// The torch: a phone's LED with a hot middle and a soft rim. Returns light arriving at p, before the surface.
static inline float torchLight(float3 p, constant Frame &f, depth2d<float> shadow, thread float3 &l) {
    if (f.torchAt.w <= 0) return 0;
    float3 d = f.torchAt.xyz - p;
    float r2 = dot(d, d);
    l = d / sqrt(r2);
    float c = -dot(l, f.torchDir.xyz);
    if (f.drive.x > 0.5) {   // dipped beams: wide and low, cut off above, with a kick toward the kerb
        if (c < 0.55) return 0;
        float4 s = f.torchProj * float4(p, 1);
        float3 q = s.xyz / s.w;
        if (max(abs(q.x), abs(q.y)) > 0.99) return 0;
        float z = q.z - 0.0004 - 0.0012 / s.w;
        float2 uv = float2(q.x * 0.5 + 0.5, 0.5 - q.y * 0.5);
        float lit = 0;
        for (int i = 0; i < 4; i++) lit += shadow.sample_compare(shade, uv + (float2(i & 1, i >> 1) - 0.5) * 1.6 / 1024.0, z);
        float power = 0;
        for (int k = -1; k <= 1; k += 2) {
            float3 e = p - (f.torchAt.xyz + f.drive.yzw * 0.56 * float(k));
            float r = length(e);
            float3 up = cross(f.drive.yzw, f.torchDir.xyz);
            float ahead = max(dot(e, f.torchDir.xyz), 0.05), x = dot(e, f.drive.yzw) / ahead, y = dot(e, up) / ahead;
            float cut = 0.012 + 0.10 * saturate(x * 1.2);
            float beam = exp(-x * x * 3.6) * (0.16 + 0.84 * exp(-x * x * 26.0)) * smoothstep(cut + 0.045, cut - 0.03, y) * (0.12 + 0.88 * exp(-(y + 0.02) * (y + 0.02) * 95.0));
            beam += 0.010 * exp(-(x * x + y * y) * 5.0);          // what leaks over the top
            power += beam / (r * r + 2.5) * (k < 0 ? f.torchDir.w : f.drive.x - 1.0);      // each lamp for itself: one can be broken
        }
        float rim = smoothstep(0.99, 0.55, -q.y) * smoothstep(0.99, 0.84, abs(q.x));      // it dies away in front of the bumper and at the sides, where the shadow map ends
        return f.torchAt.w * power * lit * rim * 0.25;
    }
    float cone = smoothstep(f.torchDir.w, mix(f.torchDir.w, 1.0, 0.45), c);
    cone = cone * 0.26 + 0.74 * smoothstep(0.915, 0.992, c) * cone;
    if (cone <= 0) return 0;
    float4 s = f.torchProj * float4(p, 1);
    float3 q = s.xyz / s.w;
    float2 uv = float2(q.x * 0.5 + 0.5, 0.5 - q.y * 0.5);
    float lit = 0, z = q.z - 0.0006 - 0.0012 / s.w;
    const float2 taps[5] = {{0, 0}, {1.3, 0.5}, {-0.5, 1.3}, {-1.3, -0.5}, {0.5, -1.3}};
    for (int i = 0; i < 5; i++) lit += shadow.sample_compare(shade, uv + taps[i] / 1024.0, z);
    float t = f.torchAt.w * cone * lit * 0.2 / (r2 + 1.6);
    return t / (1 + 1.3 * t);            // close to a wall or a sheet of paper it eases off, as an eye would, so that white things keep their drawing; from two metres on it is as it was
}
constant float3 TORCH = float3(1.02, 0.92, 0.74);
