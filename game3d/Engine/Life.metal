#include "Room.h"

// The animals of the city: a skin on bones, a coat of hair in layers over it, feathers with their barbs. Light as in Jules.metal. Points come from life/pack.py.
struct LifeCity { float4 air, wind, info, map; float4 lamp[16]; };             // mirrors CityU
struct LifeU {                                                                 // one animal, now. Mirrors Life.Now in Life.swift
    float4 at;                                                                 // where, w: height of the ground under it
    float4 lamp[4];
    float4 info;                                                               // seconds, how wet, how much of the sky it sees (0 under a car), which reflection
    float4 tint;                                                               // its own colour, w: how young (a gull in brown)
    float4 eye;                                                                // pupil 0 slit ... 1 round, lids 0 open ... 1 shut, seed, light inside a car or a room
    float4 fur;                                                                // metres across its sheet, layers now, one pixel at a metre, how long the hair (1)
    float4 pose;                                                               // how much it sits, how much it lies: the skin laid on again there (life/cat.py settle)
};
struct LifePart { uint mirror, layers, pad0, pad1; };
struct LifePoint { packed_short3 p; packed_short2 n; packed_char2 l; packed_uchar4 c; packed_ushort2 uv; packed_uchar4 b; packed_uchar4 w; uchar open, mat; ushort pad; };
struct LifeFix { packed_short3 d; packed_short2 n; uchar open, pad; };
struct LifeOut { float4 position [[position]]; float3 world; float3 n; float3 lie; float3 rest; float2 uv; float4 c; float open; float h; float thin; uint mat [[flat]]; uint layer [[flat]]; half3 lit; half3 sheen; float clip [[clip_distance]] [1]; };
struct LifeIn { float4 position [[position]]; float3 world [[centroid_perspective]]; float3 n [[centroid_perspective]]; float3 lie [[centroid_perspective]]; float3 rest [[centroid_perspective]]; float2 uv [[centroid_perspective]]; float4 c [[centroid_perspective]]; float open [[centroid_perspective]]; float h; float thin; uint mat [[flat]]; uint layer [[flat]]; half3 lit [[centroid_perspective]]; half3 sheen [[centroid_perspective]]; };
constant uint L_SKIN = 0, L_EYE = 1, L_HAIR = 2, L_FEATHER = 3, L_FOLDED = 4, L_HORN = 5, L_LOCK = 6;

static float3 lifeUnfold(float2 e) { float3 n = float3(e, 1 - abs(e.x) - abs(e.y)); if (n.z < 0) n.xy = (1 - abs(n.yx)) * select(float2(-1), float2(1), n.xy >= 0); return n; }
static float lifeAt(LifePoint x, uint i, constant LifeU &q, const device LifeFix *sits, const device LifeFix *lies, const device float4 *bone, thread float3 &p, thread float3 &n, thread float3 &l) {
    float4 a = float4(float3(short3(x.p)) / 16000.0, 1); float3 b = lifeUnfold(float2(short2(x.n)) / 32767.0), d = lifeUnfold(float2(char2(x.l)) / 127.0); float open = float(x.open) / 255.0; p = 0; n = 0; l = 0;
    if (q.pose.x + q.pose.y > 0.002) {
        LifeFix s = sits[i], t = lies[i]; float2 w = q.pose.xy; a.xyz += (w.x * float3(short3(s.d)) + w.y * float3(short3(t.d))) / 16000.0;
        b = normalize(b * max(0.0, 1 - w.x - w.y) + w.x * lifeUnfold(float2(short2(s.n)) / 32767.0) + w.y * lifeUnfold(float2(short2(t.n)) / 32767.0) + 1e-5); open = mix(open, (w.x * float(s.open) + w.y * float(t.open)) / (255.0 * (w.x + w.y)), min(1.0, w.x + w.y));
    }
    for (int k = 0; k < 4; k++) {
        float w = float(x.w[k]) / 255.0; if (w <= 0) continue;
        const device float4 *m = bone + uint(x.b[k]) * 3; p += w * float3(dot(m[0], a), dot(m[1], a), dot(m[2], a)); n += w * float3(dot(m[0].xyz, b), dot(m[1].xyz, b), dot(m[2].xyz, b)); l += w * float3(dot(m[0].xyz, d), dot(m[1].xyz, d), dot(m[2].xyz, d));
    }
    n = normalize(n); l -= n * dot(l, n) * (x.mat == 6 ? 0.0 : 1.0); l = normalize(l + 1e-5); return open;
}
static LifeOut lifeOut(LifePoint x, float open, float3 p, float3 n, float3 l, constant Frame &f, constant LifePart &part) {
    LifeOut o; o.world = p; o.n = n; o.lie = l; o.rest = float3(short3(x.p)) / 16000.0; o.uv = float2(ushort2(x.uv)) / 65535.0; o.c = float4(uchar4(x.c)) / 255.0; o.c.rgb *= o.c.rgb; o.open = open; o.lit = 0; o.sheen = 0; o.h = 0; o.thin = 1; o.mat = x.mat; o.layer = 0;
    o.position = (part.mirror ? f.mirrorProj : f.viewProj) * float4(p, 1); o.clip[0] = part.mirror ? p.z - f.fwd.w : 1; return o;
}
static float3 lifeLamp(float kind) { return kind > 0.5 ? float3(1.0, 0.50, 0.17) * 95.0 : float3(1.0, 0.32, 0.03) * 40.0; }
static float3 lifeAir(float3 p, float3 n, constant LifeCity &u, texture2d_array<half> air, float ground) {
    float2 uv = (p.xy - u.air.xy) * u.air.zw; float up = saturate((p.z - ground - 0.7) / 1.9); float3 k = n * n, c = 0; int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    for (int i = 0; i < 3; i++) c += k[i] * mix(float3(air.sample(smooth, uv, side[i]).rgb), float3(air.sample(smooth, uv, 6 + side[i]).rgb), up);
    return c;
}
static uint lifeMask(float a, float2 at, uint k) {                              // so many of the four samples, never the same ones twice running
    float r = fract(52.9829189 * fract(dot(at + float(k) * 5.588, float2(0.06711056, 0.00583715)))); int n = clamp(int(a * 4 + r), 0, 4); uint m = (1u << n) - 1, s = (uint(at.x) + uint(at.y) * 2 + k) & 3; return ((m << s) | (m >> (4 - s))) & 15u;
}
/// hair: how much it is lit like hair, along l, and not like a skin
static float3 lifeLight(float3 p, float3 n, float3 ng, float3 v, float3 l, float3 base, float rough, float hair, float coat, float open, constant LifeU &q, constant Frame &f, constant RoomU &r, constant LifeCity &u, texturecube_array<half> probes, depth2d<float> shadow, texture2d_array<half> air) {
    float sky = q.info.z, see = open * mix(0.10, 1.0, sky), nv = max(saturate(dot(n, v)), 0.06); float3 c = base * (lifeAir(p, n, u, air, q.at.w) * see + q.eye.w * open), glint = 0;
    for (int i = 0; i < 4; i++) {
        float4 L = q.lamp[i]; float3 d = L.xyz - p; float r2 = dot(d, d); if (r2 > 900) continue;
        d /= sqrt(r2); float3 h = normalize(d + v), E = lifeLamp(L.w) * smoothstep(900.0, 500.0, r2) / (r2 + (L.w > 0.5 ? 9.0 : 1.0)) * saturate(open * 1.5) * sky * (L.w > 0.5 ? smoothstep(-0.15, 0.6, L.z - p.z) : 1.0); float nl = saturate(dot(n, d)), fr = pow(1 - saturate(dot(h, v)), 5.0);
        if (hair > 0) {                                                         // a bright band where the light runs along the hairs, and light that comes through them from behind
            float s = dot(l, h), k = sqrt(max(0.0, 1 - s * s)), wrap = saturate((dot(n, d) + 0.35) / 1.35), back = pow(saturate(dot(-v, d)), 3.0) * pow(1 - nv, 1.5);
            glint += E * hair * (wrap * (pow(k, 90.0) * 0.050 + pow(k, 14.0) * 0.055 * base * 4) + back * 0.35 * (base + 0.03));
        }
        glint += E * nl * (1 - hair) * (0.04 + 0.96 * fr) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F * 0.5;
    }
    c += glint;
    float fr = coat * (0.025 + 0.975 * pow(1 - nv, 5.0)); if (coat > 0) c = c * (1 - fr) + reflection(p, reflect(-v, n), uint(q.info.w), 0.12, r, probes) * fr * see;
    else c += reflection(p, reflect(-v, n), uint(q.info.w), rough, r, probes) * envelope(float3(0.04), rough, nv) * see * (1 - 0.8 * hair);
    float3 t = 0; float T = torchLight(p + ng * 0.02, f, shadow, t); if (f.drive.x > 0.5) T /= 1 + 0.12 * T;
    if (T > 0) { float3 h = normalize(t + v); float nl = saturate(dot(n, t)), s = dot(l, h), k = sqrt(max(0.0, 1 - s * s)); c += TORCH * T * (base * (hair > 0 ? saturate((dot(n, t) + 0.3) / 1.3) * open : nl) + hair * nl * pow(k, 60.0) * 0.05 + (1 - hair) * nl * 0.04 * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F); }
    return c;
}

/// The light on hair, once for each point of the skin and not for each dot of each layer: what multiplies its colour, and what is added to it. Sixteen layers then cost little more than their holes.
static void lifeHair(float3 p, float3 n, float3 l, float3 v, float open, constant LifeU &q, constant Frame &f, constant LifeCity &u, depth2d<float> shadow, texture2d_array<half> air, thread float3 &lit, thread float3 &sheen) {
    float sky = q.info.z, nv = max(saturate(dot(n, v)), 0.06), wet = q.info.y; lit = lifeAir(p, n, u, air, q.at.w) * open * mix(0.10, 1.0, sky) + q.eye.w * open; sheen = 0;
    for (int i = 0; i < 4; i++) {
        float4 L = q.lamp[i]; float3 d = L.xyz - p; float r2 = dot(d, d); if (r2 > 900) continue;
        d /= sqrt(r2); float3 h = normalize(d + v), E = lifeLamp(L.w) * smoothstep(900.0, 500.0, r2) / (r2 + (L.w > 0.5 ? 9.0 : 1.0)) * saturate(open * 1.5) * sky * (L.w > 0.5 ? smoothstep(-0.15, 0.6, L.z - p.z) : 1.0);
        float s = dot(l, h), k = sqrt(max(0.0, 1 - s * s)), wrap = saturate((dot(n, d) + 0.35) / 1.35), back = pow(saturate(dot(-v, d)), 3.0) * pow(1 - nv, 1.5);
        lit += E * (wrap * (0.16 + 0.22 * pow(k, 14.0)) + back * 0.35); sheen += E * (wrap * pow(k, mix(90.0, 220.0, wet)) * mix(0.050, 0.16, wet) + back * 0.0105);
    }
    float3 t = 0; float T = torchLight(p + n * 0.02, f, shadow, t); if (f.drive.x > 0.5) T /= 1 + 0.12 * T;
    if (T > 0) { float3 h = normalize(t + v); float s = dot(l, h), k = sqrt(max(0.0, 1 - s * s)); lit += TORCH * T * saturate((dot(n, t) + 0.3) / 1.3) * open; sheen += TORCH * T * saturate(dot(n, t)) * pow(k, mix(60.0, 160.0, wet)) * mix(0.05, 0.14, wet); }
}
vertex LifeOut lifeVertex(uint i [[vertex_id]], const device LifePoint *v [[buffer(0)]], constant Frame &f [[buffer(1)]], const device float4 *bone [[buffer(3)]], constant LifeU &q [[buffer(4)]], constant LifePart &part [[buffer(5)]], constant LifeCity &u [[buffer(6)]], const device LifeFix *sits [[buffer(20)]], const device LifeFix *lies [[buffer(21)]],
                          depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]]) {
    float3 p, n, l; LifePoint x = v[i]; float open = lifeAt(x, i, q, sits, lies, bone, p, n, l);
    LifeOut o = lifeOut(x, open, p, n, l, f, part);
    if (x.mat == L_HAIR) {                                                      // one hair: as wide as it is, or as a pixel, and then so much fainter
        float3 e = f.eye.xyz - p; float d = length(e), r = o.c.a * 0.02 * (1 - 0.75 * o.uv.y), px = q.fur.z * d * 0.5, w = max(r, px); float3 s = normalize(cross(n, e)); p += s * w * (o.uv.x * 2 - 1);
        o.world = p; o.thin = r / w; o.n = e / d; o.position = (part.mirror ? f.mirrorProj : f.viewProj) * float4(p, 1);
    } else if (x.mat == L_LOCK) {                                               // a lock of the coat, tapering; the rain gathers the hairs, draws them out and lets them hang
        float side = float(x.pad & 1) * 2 - 1, t = float((x.pad >> 1) & 127) / 124.0, len = float(x.pad >> 8) / 255.0 * 0.03, wet = q.info.y; float3 e = f.eye.xyz - p; float d = length(e), r = float(x.c[3]) / 255.0 * 0.001 * mix(1.15, 1.7, wet) * (1 - q.eye.z) * pow(1 - t, 0.75) + 0.00003, px = q.fur.z * d * 0.5, w = max(r, px);
        p -= n * wet * 0.42 * len * t; p.z -= wet * 0.40 * len * t * t; float3 s = normalize(cross(l, e) + 1e-6); p += s * w * side; o.h = t; o.thin = r / w; o.world = p; o.position = (part.mirror ? f.mirrorProj : f.viewProj) * float4(p, 1);
        float3 a, b; lifeHair(p, normalize(n + 0.25 * s * side), l, e / d, open * (0.55 + 0.45 * t), q, f, u, shadow, air, a, b); o.lit = half3(a); o.sheen = half3(b);
    } else if (x.mat == L_SKIN && part.layers > 0) { float3 a, b; lifeHair(p, n, l, normalize(f.eye.xyz - p), open, q, f, u, shadow, air, a, b); o.lit = half3(a); o.sheen = half3(b); }
    return o;
}
/// The hair, layer over layer: each stands a little farther out than the one below and lies a little farther back. The outermost is drawn first, so what lies under it is often not worked out at all.
vertex LifeOut lifeFurVertex(uint i [[vertex_id]], uint k_ [[instance_id]], const device LifePoint *v [[buffer(0)]], constant Frame &f [[buffer(1)]], const device float4 *bone [[buffer(3)]], constant LifeU &q [[buffer(4)]], constant LifePart &part [[buffer(5)]], constant LifeCity &u [[buffer(6)]], const device LifeFix *sits [[buffer(20)]], const device LifeFix *lies [[buffer(21)]],
                             depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]]) {
    float3 p, n, l; LifePoint x = v[i]; uint k = part.layers - 1 - k_; float open = lifeAt(x, i, q, sits, lies, bone, p, n, l);
    float h = float(k + 1) / float(part.layers), wet = q.info.y, len = float(x.c[3]) / 255.0 * 0.02 * q.fur.w * (1 - 0.18 * wet);
    float3 a = p + (n * h * (0.52 - 0.12 * h) * (1 - 0.30 * wet) + l * h * (0.25 + 0.75 * h)) * len, m = normalize(n + l * 0.35 * h);
    LifeOut o = lifeOut(x, open, a, m, l, f, part); o.h = h; o.layer = k; o.thin = len; float3 c, d; lifeHair(a, m, normalize(l + m * (0.55 - 0.45 * h)), normalize(f.eye.xyz - a), open, q, f, u, shadow, air, c, d); o.lit = half3(c); o.sheen = half3(d); return o;
}
vertex float4 lifeDark(uint i [[vertex_id]], const device LifePoint *v [[buffer(0)]], constant float4x4 &m [[buffer(2)]], const device float4 *bone [[buffer(3)]], constant LifeU &q [[buffer(4)]], const device LifeFix *sits [[buffer(20)]], const device LifeFix *lies [[buffer(21)]]) { float3 p, n, l; LifePoint x = v[i]; lifeAt(x, i, q, sits, lies, bone, p, n, l); return x.mat == L_HAIR || x.mat == L_LOCK ? float4(0, 0, 2, 1) : m * float4(p, 1); }

struct LifeShade { half4 c [[color(0)]]; uint mask [[sample_mask]]; };
fragment LifeShade lifeFragment(LifeIn in [[stage_in]], bool front [[front_facing]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant LifeU &q [[buffer(4)]], constant LifePart &part [[buffer(5)]], constant LifeCity &u [[buffer(6)]],
                               texture2d<float> sheet_ [[texture(0)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]]) {
    LifeShade o; o.mask = 15; float3 v = f.eye.xyz - in.world; float dist = length(v), px = q.fur.z * dist; v /= dist;
    float3 ng = normalize(in.n), n = ng, base = in.c.rgb, l = normalize(in.lie); float rough = 0.62, hair = 0, coat = 0, open = in.open, wet = q.info.y; uint m = in.mat;
    if (dot(ng, v) < 0 && m != L_EYE) { n = -n; ng = -ng; }
    if (m == L_SKIN && q.fur.x > 0) {
        float4 s = sheet_.sample(sheet, in.uv); base = s.rgb * s.rgb * q.tint.rgb; float len = s.a * 0.02;
        hair = smoothstep(0.0008, 0.003, len); if (part.layers > 0) open *= mix(1.0, 0.50, hair);                  // the roots lie in the dark of the coat
        else { float2 g = in.uv * q.fur.x / 0.0022; float k = hash22(floor(g)).x; base *= 1 + (k - 0.5) * 0.35 * hair * smoothstep(1.2, 0.4, px / 0.0022); }
        if (part.layers > 0 && hair > 0.98) { base *= 1 - 0.45 * wet; float3 c = base * float3(in.lit) * 0.42 + float3(in.sheen) * 0.2; o.c = half4(half3(fog(c, in.world, r, f)), 1); return o; }
        if (len < 0.0006 && in.rest.y < -0.238 && s.r > s.g * 1.35) coat = 0.6 * smoothstep(0.02, 0.10, s.r - s.g);                       // the wet nose
    } else if (m == L_EYE && q.fur.x > 0) {                                     // the cat's: a slit in green gold, a clear dome over it, and the mirror behind it
        float2 e = (in.uv * 2 - 1); float R = length(e), lid = q.eye.y, bow = 1 - 0.55 * e.x * e.x, open_ = 0.74 * saturate(1 - lid * 1.05) * bow, shut = abs(e.y + 0.10 * lid + 0.16 * lid * e.x * e.x) - open_;          // they meet a little below the middle, in a curve
        float wide = mix(0.09, 0.60, q.eye.x), tall = mix(0.74, 0.64, q.eye.x); float2 w = e / float2(wide, tall); float hole = smoothstep(1.06, 0.94, length(w)), a = atan2(e.y, e.x);
        float ray = 0.75 + 0.25 * sin(a * 41 + sin(a * 17) * 2) * smoothstep(0.2, 0.5, R); base = mix(float3(0.34, 0.33, 0.055), float3(0.42, 0.24, 0.05), smoothstep(0.75, 0.35, R)) * ray * smoothstep(1.00, 0.74, R) * 0.62; base *= 1 - hole;
        coat = smoothstep(0.92, 0.76, R); rough = mix(0.5, 0.06, coat); n = normalize(ng); open *= 0.75; hair = 0; base *= mix(0.22, 1.0, smoothstep(0.42, -0.02, e.y)) * mix(0.55, 1.0, smoothstep(0.98, 0.62, R));
        float3 t = 0; float T = torchLight(in.world, f, shadow, t); float same = pow(saturate(dot(t, v)), 220.0); float3 shine = float3(0.35, 1.0, 0.42) * hole * same * min(T, 6.0) * 1.6 * (1 - lid);
        if (shut > 0.02 * (1 - lid) && lid > 0.12) { base = mix(float3(0.090, 0.060, 0.040), float3(0.27, 0.155, 0.080), lid * lid) * q.tint.rgb * mix(0.10, 1.0, smoothstep(0.02, 0.12, shut)) * (0.8 + 0.4 * hash22(floor(e * float2(38, 9))).x); coat = 0; rough = 0.8; shine = 0; hair = 0.6; }
        // the wet light: every lamp stands small and sharp in the dome, and the brightest side of the sky as a soft patch above
        if (coat > 0) {
            float3 m = reflect(-v, n); for (int i = 0; i < 4; i++) { float3 d = q.lamp[i].xyz - in.world; float r2 = dot(d, d); if (r2 > 1600) continue; shine += lifeLamp(q.lamp[i].w) / (r2 + 9) * q.info.z * (pow(saturate(dot(m, d / sqrt(r2))), 260.0) * 2.2 + pow(saturate(dot(m, d / sqrt(r2))), 30.0) * 0.05); }
            shine *= smoothstep(0.80, 0.45, abs(e.y));
        }
        float3 c = lifeLight(in.world, n, ng, v, l, base, rough, hair, coat, open, q, f, r, u, probes, shadow, air) + shine; o.c = half4(half3(fog(c, in.world, r, f)), 1); return o;
    } else if (m == L_EYE) { coat = 1; rough = 0.05; open = 0.8; }
    else if (m == L_LOCK) {
        o.mask = lifeMask(saturate(in.thin) * (1 - 0.35 * in.h), in.position.xy, uint(in.rest.x * 9000) & 7); if (o.mask == 0) discard_fragment();
        float4 s = sheet_.sample(sheet, in.uv); base = s.rgb * s.rgb * q.tint.rgb * mix(0.70, 1.22, in.h) * (0.86 + 0.28 * hash22(floor(in.uv * 700)).x) * (1 - 0.45 * wet); float3 c = base * float3(in.lit) + float3(in.sheen); o.c = half4(half3(fog(c, in.world, r, f)), 1); return o;
    }
    else if (m == L_HAIR) { o.mask = lifeMask(in.thin * 0.9, in.position.xy, uint(in.uv.y * 31)); if (o.mask == 0) discard_fragment(); hair = 1; n = normalize(f.eye.xyz - in.world); base = in.c.rgb * 0.8; }
    else {                                                                      // a bird
        float3 p = in.rest; float grey = smoothstep(0.55, 0.30, max(base.r, base.g)) * smoothstep(0.06, 0.14, base.r);
        if (m == L_FEATHER) {                                                   // barbs off the rib, and here and there a gap where they have come apart
            float2 b = float2((in.uv.x - 0.5) / 4, in.uv.y / 2); float s = b.y * 900 - abs(b.x) * 900, seen = smoothstep(0.9, 0.35, px * 900 * 0.5), rib = smoothstep(0.0012, 0.0004, abs(b.x)); base *= 1 + (0.14 * sin(s * 6.283) * seen); base = mix(base, base * 1.35 + 0.02, rib); base *= 0.86 + 0.14 * smoothstep(-0.018, 0.004, b.x);
            hair = 0.35; l = normalize(l);
            float back = pow(saturate(dot(-v, n)), 2.0); (void)back;
        } else if (m == L_FOLDED || (m == L_SKIN && grey > 0.3)) {              // the coverts: rows of small feathers, each with a paler edge and a shadow under it
            float2 g = float2(p.y + abs(p.x) * 0.25, (p.z - 0.21) * 1.0 + abs(p.x) * 0.9) / float2(0.026, 0.021); g.y += 0.5 * floor(g.x); float2 k = float2(fract(g.x), fract(g.y) - 0.5); float edge = k.x + k.y * k.y * 1.9 - 0.42, far = smoothstep(1.0, 0.3, px / 0.004);
            float in_ = step(edge, 0.0), d = in_ > 0 ? -edge : edge; float3 b0 = base; base *= 1 + far * (0.10 * smoothstep(0.10, 0.0, d) * in_ - 0.20 * smoothstep(0.16, 0.0, d) * (1 - in_)) + 0.07 * (hash22(floor(g) + in_ * 7.0).x - 0.5) * far; if (m == L_FOLDED && p.y > 0.16) base = b0; hair = 0.35;
        } else if (m == L_HORN) { rough = 0.30; coat = 0.35; base *= 0.9 + 0.2 * hash22(floor(p.xz * 900)).x; }
        else { hair = 0.55; float2 g = float2(p.y * 0.35 + p.z * 0.6, p.x + p.z * 0.4) / 0.0035; base *= 1 + 0.10 * (hash22(floor(g)).x - 0.5) * smoothstep(1.0, 0.3, px / 0.0035);
            // the body's own feathers: soft overlapping tufts, a little shade under each
            if (m == L_SKIN) { float2 t = float2(p.y + 0.4 * p.z, atan2(p.x, p.z - 0.20) * 0.055) / float2(0.017, 0.012); t.y += 0.5 * floor(t.x); float2 h = hash22(floor(t)), k = fract(t) - 0.5; k.x += (h.x - 0.5) * 0.4; float tuft = smoothstep(0.15, 0.5, k.x + k.y * k.y * 1.4); base *= 1 - 0.16 * tuft * smoothstep(1.0, 0.25, px / 0.010) * (0.5 + h.y); n = normalize(n + 0.16 * (h.x - 0.5) * float3(0, 1, 0.5)); } }
        float y = q.tint.w; if (y > 0) {                                        // its first winter: brown and barred, the bill still dark
            float3 brown = float3(0.20, 0.145, 0.095); float2 g = float2(p.y, p.z + abs(p.x)) / 0.013; float bar = smoothstep(0.35, 0.75, hash22(floor(g + 0.6 * sin(g.yx * 1.7))).x); float lum = dot(base, float3(0.3, 0.6, 0.1));
            if (m == L_HORN) base = mix(base, p.z > 0.3 ? float3(0.05, 0.04, 0.035) : base * float3(0.8, 0.7, 0.7), y); else base = mix(base, lum < 0.03 ? float3(0.03, 0.022, 0.016) : mix(brown * (0.55 + 0.5 * bar), float3(0.42, 0.37, 0.30), saturate(lum * 1.1 - 0.15) * (0.35 + 0.65 * bar)), y);
        }
        base *= q.tint.rgb;
    }
    base *= 1 - 0.30 * wet * (coat > 0.5 ? 0 : 1);
    float3 c = lifeLight(in.world, n, ng, v, l, base, rough, hair, coat, open, q, f, r, u, probes, shadow, air);
    o.c = half4(half3(fog(c, in.world, r, f)), 1); return o;
}

fragment LifeShade lifeFurFragment(LifeIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant LifeU &q [[buffer(4)]], texture2d<float> sheet_ [[texture(0)]]) {
    if (in.thin < 0.0009) discard_fragment();
    float3 v = f.eye.xyz - in.world; float dist = length(v), px = q.fur.z * dist; v /= dist; float4 s = sheet_.sample(sheet, in.uv); float h = in.h; if (s.a * 0.02 < 0.0009) discard_fragment();
    // the hairs: one to a cell, thinner toward its end, some longer than others; where a hair is less than a pixel, only how many there are
    float2 at = in.uv * q.fur.x; const float C = 0.00062; float2 g = at / C, c0 = floor(g), k = hash22(c0), k2 = hash22(c0 + 31.0); float2 tuft = hash22(floor(at / 0.0042 + 0.35 * sin(at.yx * 900))); float part_ = 0, wet_ = q.info.y;
    if (wet_ > 0.05 && s.a * 0.02 > 0.0035) {
        float3 P_ = dfdx(in.world), Q_ = dfdy(in.world), l_ = normalize(in.lie); float pp = dot(P_, P_), qq = dot(Q_, Q_), pq = dot(P_, Q_), det = max(pp * qq - pq * pq, 1e-20), lp = dot(l_, P_), lq = dot(l_, Q_);
        float2 along = dfdx(in.uv) * ((lp * qq - lq * pq) / det) + dfdy(in.uv) * ((lq * pp - lp * pq) / det); along /= max(length(along), 1e-6);          // which way the hair lies on the sheet: the points are longer that way
        float2 g_ = at / 0.0088 + 0.55 * sin(at.yx * 210.0 + float2(0, 1.7)) + 0.22 * sin(at.yx * 710.0), i_ = floor(g_), f_ = g_ - i_; float a1 = 9, a2 = 9; float2 who = 0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float2 c_ = float2(x, y), k_ = hash22(i_ + c_ + 7.0), e_ = c_ + 0.5 + (k_ - 0.5) * 0.95 - f_; e_ -= along * dot(e_, along) * 0.58; float d_ = length(e_) * (0.65 + 0.7 * k_.x); if (d_ < a1) { a2 = a1; a1 = d_; who = k_; } else a2 = min(a2, d_); }
        float some_ = wet_ * smoothstep(0.0035, 0.009, s.a * 0.02); part_ = some_ * smoothstep(0.42, 0.03, a2 - a1) * smoothstep(0.05, 0.60, who.y); h += some_ * (0.8 * a1 * a1 + 0.55 * part_ + 0.22 * (who.y - 0.5)); tuft = mix(tuft, who, wet_);
    }
    float tall = 0.42 + 0.34 * k.x + 0.42 * (tuft.x - 0.4), R = 0.62 * (1 - 0.75 * h / max(tall, 0.05)); float d = length(fract(g) - 0.5 - (k2 - 0.5) * 0.3), blur = px / C;
    float one = h < tall ? smoothstep(R + 0.12, R - 0.12, d) : 0.0, many = saturate((0.96 - h) * 1.05) * (0.30 + 1.0 * tuft.x) * 0.72; float a = mix(one, many, smoothstep(0.35, 1.3, blur));
    LifeShade o; o.mask = lifeMask(a, in.position.xy, in.layer); if (o.mask == 0) discard_fragment();
    float mix_ = smoothstep(0.0075, 0.0150, s.a * 0.02); if (blur < 1.6 && mix_ > 0) s.rgb = sheet_.sample(sheet, in.uv + (k2 - 0.5) * 0.0085 * mix_ / q.fur.x).rgb;                    // a hair has the colour of the skin near by: where two colours meet they mix, hair by hair
    float3 base = s.rgb * s.rgb * q.tint.rgb; float wet = q.info.y;
    base *= (1 + 0.38 * (k2.y - 0.5) * smoothstep(1.6, 0.5, blur) + 0.34 * (tuft.y - 0.5)) * mix(0.62, 1.16, min(h, 1.0)) * (1 - 0.40 * wet) * (1 - 0.62 * part_);
    float3 c = (base * float3(in.lit) + float3(in.sheen) * (0.45 + 1.1 * k.y)) * (0.50 + 0.50 * h); o.c = half4(half3(fog(c, in.world, r, f)), 1); return o;
}
