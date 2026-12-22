#pragma once
// Skin, for faces and hands alike. Include Common.h (or Room.h) first.
// Light is counted the way the rest of the engine does it: `light` is what a white wall facing the lamp would send back.
struct SkinIn {
    float3 base;
    float3 n;                // with pores, for shine
    float3 nSoft;            // without them, for the light that wanders under the skin
    float3 v;
    float rough;
    float curve;             // 1 / mm
    float thin;              // 0..1, how much light comes through
    float cavity;            // 1 open, 0 deep in a crease
    float wet;               // 0..1
};
// A shiny skin lit by a lamp that has a size (its width over its distance).
static float skinGloss(float nh, float nv, float nl, float vh, float rough, float size, float f0) {
    float a = clamp(max(rough * rough, 0.003) + size * 0.3, 0.003, 1.0), k = rough * rough * 0.5, d = nh * nh * (a * a - 1) + 1;
    return (f0 + (1 - f0) * pow(1 - vh, 5.0)) * a * a / (d * d) * 0.25 / ((nv * (1 - k) + k) * (nl * (1 - k) + k));
}
// Two lobes and, when it rains, a film of water over them. nc: a smoother way of facing, for the film.
static float skinShine(float3 n, float3 nc, float3 v, float3 l, float rough, float film, float size) {
    float3 h = normalize(l + v); float vh = saturate(dot(v, h)), nl = dot(n, l), cl = dot(nc, l), nv = saturate(dot(n, v)) + 0.02, cv = saturate(dot(nc, v)) + 0.02, o = 0;
    if (nl > 0) { float nh = saturate(dot(n, h)); o = nl * (0.85 * skinGloss(nh, nv, nl, vh, rough * 0.92, size, 0.028) + 0.15 * skinGloss(nh, nv, nl, vh, min(rough * 1.4, 1.0), size, 0.028)); }
    if (cl > 0) o += cl * film * skinGloss(saturate(dot(nc, h)), cv, cl, vh, 0.24, size, 0.022);
    return o;
}
// The edge of the light on something round: red runs furthest round it. gl: soft facing, nl: with pores.
static float3 skinRound(float gl, float nl, float curve, float shadow) {
    float3 w = float3(0.42, 0.14, 0.07) * (0.25 + saturate(curve * 2.5)), x = float3(mix(gl, nl, 0.25), mix(gl, nl, 0.6), mix(gl, nl, 0.8)), q = saturate((x + w) / (1 + w));
    return q * q * (1 + 0.5 * w) * pow(float3(shadow), float3(0.62, 0.9, 1.0));
}
// What gets through `deep` metres of flesh.
static float3 skinThrough(float deep) { float3 q = deep * 1000 / float3(3.2, 1.05, 0.52); return exp(-q * q) * float3(1, 0.62, 0.45); }

// One lamp, for callers that do not gather light on the skin's own picture.
static float3 skinLight(SkinIn s, float3 l, float3 light, float shadow, float size = 0.05) {
    float gl = dot(s.nSoft, l), nl = dot(s.n, l);
    float3 c = s.base * (skinRound(gl, nl, s.curve, shadow) + s.thin * saturate(0.35 - gl) * skinThrough(0.002) * 0.8);
    return light * (c + shadow * s.cavity * skinShine(s.n, normalize(mix(s.nSoft, s.n, 0.62)), s.v, l, s.rough, 0.12 + 0.22 * s.wet, size));
}
// Light from all round. eN, eSoft: what arrives for n and for nSoft; image: the reflection, already fetched.
static float3 skinAmbient(SkinIn s, float3 eN, float3 eSoft, float3 image) {
    float nv = saturate(dot(s.n, s.v)) + 0.02; float4 r = s.rough * float4(-1, -0.0275, -0.572, 0.022) + float4(1, 0.0425, 1.04, -0.04);
    float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; float2 ab = float2(-1.04, 1.04) * a + r.zw;
    return s.base * mix(eN, eSoft, float3(0.7, 0.38, 0.2)) + image * s.cavity * ((0.028 * ab.x + ab.y) + (0.12 + 0.22 * s.wet) * (0.022 + 0.6 * pow(1 - nv, 5.0)));
}
