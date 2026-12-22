#include <metal_stdlib>
using namespace metal;

// The night outside, out of focus, behind whoever sits for the sandbox.
struct BackU { float4 right, up, fwd, what; float4 low, high; };          // what: 1/scale x, 1/scale y, seconds, how much of the town
struct BackOut { float4 at [[position]]; float2 p; };
vertex BackOut backVertex(uint i [[vertex_id]]) {
    float2 p = float2((i << 1) & 2, i & 2) * 2 - 1;
    return { float4(p, 0, 1), p };
}
static float roll(float n) { return fract(sin(n * 91.345) * 47453.5453); }
fragment float4 backFragment(BackOut v [[stage_in]], constant BackU &u [[buffer(0)]]) {
    float3 d = normalize(u.fwd.xyz + u.right.xyz * v.p.x * u.what.x + u.up.xyz * v.p.y * u.what.y);
    float3 c = mix(u.low.rgb, u.high.rgb, smoothstep(-0.5, 0.6, d.z));
    float az = atan2(d.x, d.y);
    if (u.what.w > 0) for (int i = 0; i < 150; i++) {
        float n = i + 1, a = (roll(n) * 2 - 1) * M_PI_F, z = -0.13 + 0.34 * pow(roll(n + 60), 2.2), r = 0.006 + 0.017 * roll(n + 120);
        float t = az - a; t -= 2 * M_PI_F * round(t / (2 * M_PI_F));
        float q = length(float2(t, d.z - z)), e = smoothstep(r, r * 0.90, q) * (0.75 + 0.35 * smoothstep(r * 0.55, r, q));
        float k = roll(n + 200);
        float3 lamp = k < 0.52 ? float3(1, 0.50, 0.17) : k < 0.70 ? float3(0.25, 0.62, 1) : k < 0.82 ? float3(1, 0.10, 0.07) : k < 0.92 ? float3(1, 0.86, 0.66) : float3(0.15, 0.9, 0.55);
        c += lamp * e * u.what.w * (0.10 + 0.55 * roll(n + 300)) * (0.9 + 0.1 * sin(u.what.z * (0.6 + k) + n));
    }
    return float4(c, 1);
}
