#include "Air.h"
// The bolt: each bit a strip that faces the lens, never thinner than a pixel. Lightning.swift
struct BoltBit { float4 a, b; };
struct BoltOut { float4 position [[position]]; half3 color; float x; };
vertex BoltOut boltVertex(uint i [[vertex_id]], uint k [[instance_id]], const device BoltBit *q [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], constant float4 &now [[buffer(3)]]) {
    float4x4 m = mirror ? f.mirrorProj : f.viewProj;
    float4 a = m * float4(q[k].a.xyz, 1), b = m * float4(q[k].b.xyz, 1), p = i < 2 ? a : b;
    BoltOut o;
    if (a.w < 1 || b.w < 1) { o.position = float4(2, 2, 2, 1); o.color = 0; o.x = 0; return o; }
    float2 half_ = f.size.xy * 0.5 * (mirror ? 0.5 : 1.0), along = (b.xy / b.w - a.xy / a.w) * half_;
    along = length(along) > 1e-3 ? normalize(along) : float2(0, 1);
    float px = q[k].a.w * f.ahead.w * half_.y / p.w, wide = max(px, 0.9) * 2.5;       // core and its glow
    float side = i & 1 ? 1.0 : -1.0;
    p.xy += (float2(-along.y, along.x) * side + along * (i < 2 ? -0.3 : 0.3)) * wide / half_ * p.w;
    o.position = p; o.x = side;
    float d = distance(q[k].a.xyz, f.eye.xyz);
    o.color = half3(float3(0.72, 0.80, 1.0) * now.x * q[k].b.w * min(px / 0.9, 1.0) * 46.0 * exp(-d * 0.00016 - d * max(f.haze.w - 0.0045, 0.0) * 0.12));
    return o;
}
fragment half4 boltFragment(BoltOut in [[stage_in]]) {
    float x = in.x * in.x;
    return half4(in.color * half(exp(-x * 14.0) + 0.05 * (1 - x)), 1);
}
