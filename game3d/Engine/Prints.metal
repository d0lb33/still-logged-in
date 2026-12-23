#include "Room.h"

// What wet soles leave on a floor indoors: a film of water where the sole touched, that dries from its edges inward. Engine/Prints.swift
struct Print { float4 at, way, how, more; };                                   // xyz, when; the shoe's direction, left -1 right 1, seed; how much water, soft floor 0..1, seconds until it is dry, which reflection
struct PrintOut { float4 position [[position]]; float2 st; float3 world; uint k [[flat]]; };
vertex PrintOut printVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant Print *prints [[buffer(4)]]) {
    constant Print &w = prints[k]; float2 c = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0) * float2(0.085, 0.175), fore = w.way.xy, side = float2(fore.y, -fore.x);
    PrintOut o; o.st = c; o.k = k; o.world = float3(w.at.xy + side * c.x + fore * c.y, w.at.z); o.position = f.viewProj * float4(o.world, 1); o.position.z += 0.00006; return o;
}
static float printBlot(float2 p) { float2 i = floor(p), f = fract(p); f = f * f * (3 - 2 * f); return mix(mix(hash22(i).x, hash22(i + float2(1, 0)).x, f.x), mix(hash22(i + float2(0, 1)).x, hash22(i + 1).x, f.x), f.y); }
/// How far a place lies outside the sole of a boot, metres: heel, a narrow waist, the ball. x: toward the outside of the foot.
static float printSole(float2 p) {
    float b = (length((p - float2(0.002, 0.062)) / float2(0.0475, 0.083)) - 1) * 0.050, h = (length((p - float2(0.000, -0.104)) / float2(0.0345, 0.043)) - 1) * 0.036;
    float2 q = abs(p - float2(0.010, -0.040)) - float2(0.016, 0.045); float w = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.004;
    float k = 0.016, a = saturate(0.5 + 0.5 * (b - w) / k); float r = mix(b, w, a) - k * a * (1 - a); a = saturate(0.5 + 0.5 * (r - h) / 0.006); return mix(r, h, a) - 0.006 * a * (1 - a);
}
fragment half4 printFragment(PrintOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Print *prints [[buffer(4)]], constant float &plane [[buffer(5)]], texturecube_array<half> probes [[texture(9)]], texture2d<half> mirror [[texture(10)]]) {
    constant Print &w = prints[in.k]; float2 p = in.st; p.x *= w.way.z; float seed = w.way.w * 71.0, wet = w.how.x, soft = w.how.y, age = saturate((f.eye.w - w.at.w) / w.how.z);
    float n = printBlot(p * 55 + seed), n2 = printBlot(p * 190 + seed * 3), d = printSole(p + (float2(n, printBlot(p * 55 + seed + 9)) - 0.5) * 0.004);
    // the rubber: a rim all round, bars across the ball and the heel; between them only a full shoe leaves water. The waist hardly touches.
    float y = p.y + 0.30 * abs(p.x), bar = smoothstep(0.24, 0.36, abs(fract(y / 0.0135) - 0.5) + 0.05 * (n2 - 0.5)), rim = smoothstep(-0.0075, -0.0060, d), waist = smoothstep(-0.075, -0.055, p.y) * smoothstep(0.010, -0.018, p.y);
    float tread = max(rim, bar) * (1 - 0.75 * waist), touch = mix(tread, 1.0, saturate(wet * 1.5 - 0.65)); touch = mix(touch, 0.85 - 0.5 * waist, soft);
    float px = max(length(fwidth(in.st)), 0.0004), in_ = smoothstep(px * 0.7, -px * 0.7 - 0.012 * soft, d);
    // drops that fell off beside it
    float2 g = (p + seed) / 0.021, c = floor(g), h = hash22(c); float drop = smoothstep(px, -px, length((g - c - 0.25 - 0.5 * h) * 0.021) - 0.0028 * h.y) * step(0.90, hash22(c + 5).x) * smoothstep(0.55, 0.9, wet) * (1 - soft) * smoothstep(0.07, 0.03, max(d, 0.0)) * step(0.0, d);
    float water = max(in_ * touch * smoothstep(0.02, 0.40, wet + 0.55 * (n * 0.6 + n2 * 0.4) - 0.30), drop);
    float dry = smoothstep(age * 1.25 - 0.10, age * 1.25 + 0.12, 0.20 + 0.55 * n + 0.25 * n2 + saturate(-d / 0.03) * 0.25); water *= mix(1.0, dry, smoothstep(0.0, 0.15, age)) * smoothstep(1.0, 0.85, age);
    water *= w.more.x;                                                       // on its way out, when there are too many or the phone is hot
    if (water < 0.01) discard_fragment();
    float3 v = f.eye.xyz - in.world; float dist = length(v); v /= dist; float seen = water * smoothstep(9.0, 6.0, dist);
    float dark = mix(0.50, 0.70, soft); float3 shine = 0;
    if (soft < 0.6) {                                                       // a skin of water: smoother than the floor, and a little domed at its edge
        float2 slope = float2(dfdx(water), dfdy(water)) / max(px, 0.0008) * 0.0009; float3 m = normalize(float3(0, 0, 1) + float3((n2 - 0.5) * 0.03 + slope.x, (n - 0.5) * 0.03 + slope.y, 0));
        float3 t = reflect(-v, m); t.z = abs(t.z); float fr = 0.02 + 0.98 * pow(1 - saturate(dot(m, v)), 5.0);
        float3 c1 = abs(plane - in.world.z) < 0.05 ? min(float3(mirror.sample(smooth, in.position.xy * f.size.zw + m.xy * 0.06, level(0.7)).rgb), 6.0) : reflection(in.world, t, uint(w.how.w), 0.02, r, probes);
        shine = c1 * (fr * 1.1 + 0.015) * (1 - soft); float3 l = f.torchAt.xyz - in.world; if (f.torchAt.w > 0) { float l2 = dot(l, l); l *= rsqrt(l2); shine += float3(1.0, 0.92, 0.80) * f.torchAt.w * pow(saturate(dot(t, l)), 420.0) * 0.02 / (l2 + 0.2); }
    }
    return half4(half3(shine * seen), half(dark * seen));
}
