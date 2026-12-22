#pragma once
#include "Room.h"

// How light gets into the player's car: whatever shines outside has to come in by a window, through the water that runs down it.
// Car space everywhere here: metres, z up, nose toward -y, the driver at +x.
struct CabinU {
    float4x4 inv;            // world -> car
    float4 bounce[4];        // lamplight standing in each opening: windscreen, driver's side, passenger's side, back
    float4 glow;             // roof lamp, instruments, seconds, how wet the panes are
    float4 open;             // driver's window, passenger's window (0 shut .. 1 down), driver's door, passenger's door (radians)
    float4 seat;             // xyz: middle of the head of whoever sits beside the driver, w = 1 when somebody does
    float4 more;             // 1 = the panes have water of their own (Glass.swift), how far the eye has got used to the dark
    float4 beam[4];          // other cars' lamps, in the world: xyz, w = strength
};
constant float3 DOME = float3(1.0, 0.62, 0.30) * 10.0, DIALS = float3(1.0, 0.66, 0.34);

static float cabinNoise(float2 p) {
    float2 i = floor(p), f = p - i; f = f * f * (3 - 2 * f);
    return mix(mix(hash22(i).x, hash22(i + float2(1, 0)).x, f.x), mix(hash22(i + float2(0, 1)).x, hash22(i + 1).x, f.x), f.y);
}
/// What water on a pane does to light that has come through it, about 1. g: metres along and up the pane.
static float cabinWater(float2 g, float t, float far) {
    float w = 0.010 * sin(g.y * 31.0 + 5.0 * sin(g.x * 7.0));
    float a = cabinNoise(float2((g.x + w) * 30.0, g.y * 2.6 + t * 0.55)), b = cabinNoise(float2((g.x - w) * 62.0 + 9.0, g.y * 5.0 + t * 1.05));
    float c = cabinNoise(g * float2(26.0, 21.0) + float2(0, t * 0.05));
    float soft = saturate(1.25 - far * 0.45);                                 // the further it falls the more it runs together
    return max(0.12, 1 + soft * (1.9 * (a * a * a - 0.25) + 0.8 * (b * b - 0.33) + 0.9 * (c - 0.5)));
}
struct CabinSheet { float4 o, u, v, n; };
struct CabinGlass {                                                          // the front of GlassU in City.metal
    CabinSheet sheet[6];
    float4 blade[2], moved, info;
};
/// What the water really on that pane does to a lamp's light by the time it lands: dark where drops stand, a bright rim under each, the blade's own shadow.
static float cabinDrops(float3 h, float far, constant CabinGlass &g, array<texture2d<half>, 7> water) {
    for (int k = 0; k < int(g.info.x); k++) {
        float3 d = h - g.sheet[k].o.xyz;
        float2 e = float2(dot(d, g.sheet[k].u.xyz) * g.sheet[k].u.w, dot(d, g.sheet[k].v.xyz) * g.sheet[k].v.w);
        if (abs(dot(d, g.sheet[k].n.xyz)) > 0.07 || any(e < -0.02) || any(e > 1.02)) continue;
        float per = float(water[k].get_width()) * g.sheet[k].u.w * 0.001, soft = 3.0 + 26.0 * far;           // millimetres: a street lamp is not a point
        float2 t = float2(e.x, 1 - e.y), down = float2(0, soft * 0.55 * 0.001 * g.sheet[k].v.w);
        float l = max(0.0, log2(soft * per));
        float a = saturate(float(water[k].sample(smooth, t - down, level(l)).a)), b = saturate(float(water[k].sample(smooth, t + down, level(l)).a));
        float c = max(0.10, 1 - 1.75 * a + 1.25 * b);
        if (k == 0) {
            float2 mm = e * 1000 / float2(g.sheet[0].u.w, g.sheet[0].v.w);
            for (int i = 0; i < 2; i++) {
                float2 to = mm - g.blade[i].xy, ab = g.blade[i].zw - g.blade[i].xy;
                float n = dot(ab, ab);
                if (n > 1) c *= mix(1.0, smoothstep(0.0, 9.0 + soft, length(to - ab * saturate(dot(to, ab) / n)) + 2.0), 9.0 / (9.0 + soft * 0.35));
            }
        }
        return c;
    }
    return 1;
}
struct Way { float open; int by; float3 at; float far; };                    // how much gets through, by which opening, where, how far off that is

/// From p, inside the car, along d: is there a window there? blur: how soft its edge falls, metres.
static Way cabinWay(float3 p, float3 d, float blur, constant CabinU &k) {
    Way w = {0, 0, p, 0};
    float m = d.x < 0 ? -1.0 : 1.0;                                            // both sides are alike
    float3 a = float3(p.x * m, p.yz), b = float3(d.x * m, d.yz);
    const float3 nf = float3(0, -0.6972, 0.7169), ns = float3(0.936, 0, 0.352), nb = float3(0, 0.7695, 0.6386);
    float tf = dot(b, nf) > 1e-3 ? (dot(float3(0, -0.475, 1.1431) - a, nf)) / dot(b, nf) : 1e3;
    float ts = dot(b, ns) > 1e-3 ? (dot(float3(0.7200, 0.2, 1.1230) - a, ns)) / dot(b, ns) : 1e3;
    float tb = dot(b, nb) > 1e-3 ? (dot(float3(0, 1.3647, 1.1502) - a, nb)) / dot(b, nb) : 1e3;
    float t = min(tf, min(ts, tb));
    if (t > 50) return w;
    t = max(t, 0.0);
    float3 h = a + b * t;
    w.at = float3(h.x * m, h.yz); w.far = t;
    float e = max(0.004, blur), in;
    if (t == tf || t == tb) {                                                 // the screens: a shape that narrows toward the roof, its corners round
        bool f = t == tf;
        float top = f ? 1.336 : 1.336, foot = f ? 0.944 : 0.968, z = (h.z - foot) / (top - foot);
        float half_ = mix(f ? 0.715 : 0.690, f ? 0.590 : 0.600, saturate(z));
        float2 q = float2(h.x - (half_ - 0.05), abs(h.z - (top + foot) * 0.5) - ((top - foot) * 0.5 - 0.05));
        in = 0.05 - length(max(q, 0.0)) - min(0.0, max(q.x, q.y));
        w.by = f ? 0 : 3;
    } else {
        float z = h.z, y = h.y;
        float front = min(min(y - mix(-0.475, -0.165, saturate((z - 0.945) / 0.36)), 0.228 - y), min(z - 0.942, 1.306 - z));
        float rear = min(min(y - 0.315, mix(1.015, 0.86, saturate((z - 0.95) / 0.36)) - y), min(z - 0.950, 1.306 - z));
        rear = min(rear, abs(y - 0.80) - 0.012);
        float door = m > 0 ? k.open.z : k.open.w;
        if (door > 0.25) front = max(front, min(min(y + 0.55, 0.26 - y), min(z - 0.34, 1.33 - z)));
        in = max(front, rear);
        w.by = m > 0 ? 1 : 2;
    }
    w.open = smoothstep(-e, e, in);
    return w;
}
static float cabinBox(float3 p, float3 d, float3 c, float3 h) {              // 1 when the way is clear of a box, softly
    float3 q = p - c;
    if (all(abs(q) < h + 0.05)) return 1;
    float t = max(0.0, dot(-q, d) / max(dot(d, d), 1e-5));
    float3 e = abs(q + d * t) - h;
    return smoothstep(-0.03, 0.05, max(e.x, max(e.y, e.z)));
}
/// What stands between p and an opening: the seats and whoever is in them.
static float cabinShade(float3 p, float3 d, constant CabinU &k, bool seated) {
    float s = cabinBox(p, d, float3(0.37, 0.50, 0.70), float3(0.20, 0.07, 0.27)) * cabinBox(p, d, float3(-0.37, 0.50, 0.70), float3(0.20, 0.07, 0.27));
    s *= cabinBox(p, d, float3(0.37, 0.585, 1.085), float3(0.11, 0.04, 0.07)) * cabinBox(p, d, float3(-0.37, 0.585, 1.085), float3(0.11, 0.04, 0.07));
    if (k.seat.w > 0 && !seated) s *= cabinBox(p, d, k.seat.xyz, float3(0.07, 0.08, 0.11)) * cabinBox(p, d, k.seat.xyz + float3(0, 0.05, -0.42), float3(0.19, 0.09, 0.24));
    return s;
}
/// One lamp outside, as it arrives at p: how much of it, after glass and water.
static float cabinBeam(float3 p, float3 l, constant CabinU &k, bool seated, constant CabinGlass &glass, array<texture2d<half>, 7> water) {
    Way w = cabinWay(p, l, 0.012, k);
    if (w.open < 0.002) return 0;
    float s = w.open * cabinShade(p, l, k, seated), down = w.by == 1 ? k.open.x : w.by == 2 ? k.open.y : 0.0;
    if (s < 0.002) return 0;
    if (k.more.x > 0.5) return s * mix(cabinDrops(w.at, w.far, glass, water), 1.0, down);
    float wet = k.glow.w * (1 - down);
    float2 g = w.by == 0 || w.by == 3 ? float2(w.at.x, w.at.z * 1.4) : w.at.yz;
    return wet > 0.01 ? s * mix(1.0, cabinWater(g + float(w.by) * 3.1, k.glow.z, w.far), wet) : s;
}
/// Lamps of its own, for somebody sitting in it (the car itself has them painted on). n: which way the skin faces, car space.
static float3 cabinOwn(float3 p, float3 n, constant CabinU &k) {
    float3 a = float3(0, 0.22, 1.355) - p, b = float3(0.33, -0.43, 0.90) - p, c = float3(-0.02, -0.44, 0.83) - p;
    float ra = dot(a, a), rb = dot(b, b), rc = dot(c, c);
    a /= sqrt(ra); b /= sqrt(rb); c /= sqrt(rc);
    float3 e = DOME * k.glow.x * (0.115 * saturate(dot(n, a) * 0.85 + 0.15) * saturate(a.z) / (ra + 0.05) + 0.055 * (0.6 - 0.4 * n.z));
    e += DIALS * k.glow.y * (0.0042 * saturate(dot(n, b) * 0.8 + 0.2) * saturate(-b.y) / (rb + 0.03) + 0.0014 * saturate(dot(n, c) * 0.8 + 0.2) * saturate(-c.y) / (rc + 0.03));
    return e;
}
/// Soft light from the four openings, for somebody sitting in it: how much of each a spot sees.
static float4 cabinSees(float3 p, float3 n) {
    const float3 c[4] = {float3(0, -0.45, 1.14), float3(0.71, 0.05, 1.13), float3(-0.71, 0.05, 1.13), float3(0, 1.36, 1.15)};
    const float s[4] = {0.62, 0.36, 0.36, 0.42};
    float4 o;
    for (int i = 0; i < 4; i++) { float3 d = c[i] - p; float r2 = dot(d, d); o[i] = s[i] * saturate(dot(n, d) / sqrt(r2) * 0.7 + 0.3) / (3.14 * (r2 + 0.22)); }
    return o;
}
