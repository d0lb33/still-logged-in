#include "Room.h"
#include "../people_export/Skin.h"

// The player's own hands, and Sam's: bones, pressed flesh, skin, sleeves, and what they hold.
struct HandPoint { packed_float3 p; float sky; uchar4 bone; uchar4 weight; uint ring[6]; uchar4 feel; };        // feel: light through, curve, nearest joint, how near
struct HandFix { uchar id[8]; packed_half3 d[8][2]; };
struct HandLive { packed_float3 p; float sky; packed_float3 n; float bend; };                                     // from the eye, metres
struct HandDrawn { uint base; ushort2 uv; half4 way; };                                                          // way: the picture's two directions, in the edges to the first two neighbours
struct HandU {
    float4x4 bone[19];               // rest, in metres, to the world less `from`
    float4 half_[27];                // how much of each joint's two shapes, its bend 0..1, _
    uint4 grip;                      // which pressed shapes, 255 none
    float4 much;                     // how much of each
    float4 info;                     // points, -1 for the left hand, _, _
};
struct HandLamp { float4 at; float4 color; };                                                                     // w: its size; w: 1 throws a shadow
struct HandLight {
    float4x4 viewProj;               // from `from`
    float4x4 shade;                  // the first lamp's own picture
    float4 from;                     // xyz, w: 1 when held close to the eye
    float4 even;                     // light from all round, w: which reflection
    float4 grid;                     // the city's light: corner, 1 / size
    float4 info;                     // lamps, the city's light 0..1, height of the ground, how wet
    float4 glow;                     // the lit screen's middle, w: half its height
    float4 glowUp;                   // its way up, w: half its width
    float4 glowOut;                  // its way out, w: how much of the room's reflections
    float4 glowColor;                // rgb, w: whether there is a picture on it
    float4 skin;                     // shape map strength, _, _, shadow texel
    HandLamp lamp[6];
};
struct Stuff { packed_float3 p; char n[3]; char kind; packed_float2 uv; uchar4 more; };
struct HandThing { float4x4 m; float4x4 upper; float4 metal; };                                                  // upper: for what follows the upper arm
static float3 stuffAt(Stuff s, constant HandThing &t) { float4 p = float4(float3(s.p), 1); return mix((t.m * p).xyz, (t.upper * p).xyz, s.more.y / 255.0); }

// ---------------------------------------------------------------- bones and flesh
kernel void handMove(uint i [[thread_position_in_grid]], const device HandPoint *v [[buffer(0)]], const device HandFix *fix [[buffer(1)]], const device packed_half4 *left [[buffer(2)]], constant HandU &u [[buffer(3)]], device HandLive *o [[buffer(4)]]) {
    HandPoint a = v[i]; HandFix f = fix[i]; float3 d = 0;
    for (int k = 0; k < 8; k++) { float4 h = u.half_[f.id[k]]; if (h.x + h.y != 0) d += float3(half3(f.d[k][0])) * h.x + float3(half3(f.d[k][1])) * h.y; }
    float sky = a.sky; uint n = uint(u.info.x);
    for (int k = 0; k < 4; k++) if (u.much[k] > 0) { float4 g = float4(half4(left[u.grip[k] * n + i])); d += g.xyz * u.much[k]; sky += (g.w - a.sky) * u.much[k]; }
    float4 p = float4(float3(a.p) + d * 0.001, 1); float3 q = 0; float bend = 0;
    for (int k = 0; k < 4; k++) if (a.weight[k] > 0) { float w = a.weight[k] / 255.0; q += w * (u.bone[a.bone[k]] * p).xyz; bend += w * u.half_[a.bone[k]].z; }
    float near = a.feel.w / 255.0; bend = mix(bend, u.half_[a.feel.z].z, near);
    o[i].p = q; o[i].sky = saturate(sky); o[i].bend = bend;
}
kernel void handFace(uint i [[thread_position_in_grid]], const device HandPoint *v [[buffer(0)]], constant HandU &u [[buffer(3)]], device HandLive *o [[buffer(4)]]) {
    float3 p = o[i].p, n = 0, a = float3(o[v[i].ring[0]].p) - p, first = a;
    for (int k = 1; k <= 6; k++) { float3 b = k == 6 ? first : float3(o[v[i].ring[k]].p) - p; n += cross(a, b); a = b; }
    float l = length(n); o[i].n = l > 0 ? n / l * u.info.y : float3(0, 0, 1);
}

// ---------------------------------------------------------------- drawing
struct HandOut { float4 position [[position]]; float3 at; float3 n; float2 uv; float4 feel; float3 T; float3 B; };  // at: from `from`; feel: through, curve, sky, bend
struct StuffOut { float4 position [[position]]; float3 at; float3 n; float3 home; float2 uv; float sky; float kind [[flat]]; };

// Held close to the eye it lies in front of every wall, however near one stands.
static float4 handClip(float3 p, constant HandLight &l) { float4 q = l.viewProj * float4(p, 1); if (l.from.w > 0.5) q.z = 0.9 * q.w + 0.1 * q.z; return q; }

vertex HandOut handVertex(uint i [[vertex_id]], const device HandDrawn *d [[buffer(0)]], const device HandLive *v [[buffer(1)]], constant HandLight &l [[buffer(2)]], const device HandPoint *rest [[buffer(3)]]) {
    HandOut o; HandDrawn k = d[i]; HandLive q = v[k.base]; o.at = q.p; o.n = q.n; o.uv = float2(k.uv) / 65535.0; uchar4 f = rest[k.base].feel; o.feel = float4(f.x / 255.0, f.y / 425.0, q.sky, q.bend); float3 a = float3(v[rest[k.base].ring[0]].p) - q.p, b = float3(v[rest[k.base].ring[1]].p) - q.p; float4 w = float4(k.way) * 1000; o.T = a * w.x + b * w.y; o.B = a * w.z + b * w.w; o.position = handClip(o.at, l); return o;
}
vertex float4 handShadeVertex(uint i [[vertex_id]], const device HandDrawn *d [[buffer(0)]], const device HandLive *v [[buffer(1)]], constant HandLight &l [[buffer(2)]]) { return l.shade * float4(float3(v[d[i].base].p), 1); }
vertex StuffOut stuffVertex(uint i [[vertex_id]], const device Stuff *v [[buffer(0)]], constant HandThing &t [[buffer(1)]], constant HandLight &l [[buffer(2)]]) {
    StuffOut o; Stuff s = v[i]; o.at = stuffAt(s, t); float4 n = float4(float3(s.n[0], s.n[1], s.n[2]) / 127.0, 0); o.n = mix((t.m * n).xyz, (t.upper * n).xyz, s.more.y / 255.0); o.home = float3(s.p) * 1000; o.uv = s.uv; o.sky = s.more.x / 255.0; o.kind = s.kind; o.position = handClip(o.at, l); return o;
}
vertex float4 stuffShadeVertex(uint i [[vertex_id]], const device Stuff *v [[buffer(0)]], constant HandThing &t [[buffer(1)]], constant HandLight &l [[buffer(2)]]) { return l.shade * float4(stuffAt(v[i], t), 1); }

static float3 handAir(float3 w, float3 n, constant HandLight &l, constant RoomU &r, texturecube_array<half> probes, texture2d_array<half> air) {
    float3 e = l.even.rgb;
    if (l.glowOut.w > 0) e += (reflection(w, n, uint(l.even.w), 1.0, r, probes) * 0.55 + reflection(w, n, uint(l.even.w), 0.62, r, probes) * 0.75 + 0.004) * l.glowOut.w;   // the sharper one keeps the lamps' side and the dark side apart
    if (l.info.y > 0) {
        float2 uv = (w.xy - l.grid.xy) * l.grid.zw; float up = saturate((w.z - l.info.z - 0.7) / 1.9); float3 k = n * n; int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
        for (int i = 0; i < 3; i++) e += l.info.y * k[i] * mix(float3(air.sample(smooth, uv, side[i]).rgb), float3(air.sample(smooth, uv, 6 + side[i]).rgb), up);
    }
    return e;
}
static float handShade(float3 p, float3 n, constant HandLight &l, float2 at, depth2d<float> shade_) {
    float3 q = (l.shade * float4(p + n * 0.0011, 1)).xyz; float2 uv = float2(q.x * 0.5 + 0.5, 0.5 - q.y * 0.5); float s = 0;
    if (any(uv < 0.01) || any(uv > 0.99) || q.z < 0 || q.z > 1) return 1;
    float a = fract(52.9829189 * fract(dot(at, float2(0.06711056, 0.00583715)))) * 6.2831853, wide = l.skin.w, hold = 0, some = 0;
    constexpr sampler raw(filter::nearest, address::clamp_to_edge);
    for (int k = 0; k < 6; k++) { float t = a + k * 2.4, r = sqrt((k + 0.5) / 6.0) * 9 * wide; float z = shade_.sample(raw, uv + r * float2(cos(t), sin(t))); if (z < q.z - 0.0015) { hold += q.z - z; some += 1; } }
    if (some < 0.5) return 1;
    float r = clamp(hold / some * l.lamp[0].at.w * 1.1, 1.2 * wide, 14 * wide);                                  // further from what throws it, softer
    for (int k = 0; k < 14; k++) { float t = a + k * 2.39996, q_ = sqrt((k + 0.5) / 14.0) * r; s += shade_.sample_compare(shade, uv + q_ * float2(cos(t), sin(t)), q.z - 0.0015); }
    return s / 14;
}
// The lit screen: near it, a sheet of light and not a point. Returns what a white wall at p facing n sends back.
static float3 handGlow(float3 p, float3 n, constant HandLight &l, thread float3 &way) {
    way = l.glowOut.xyz; if (l.glowColor.x + l.glowColor.y + l.glowColor.z <= 0) return 0;
    float3 d = p - l.glow.xyz; float high = dot(d, l.glowOut.xyz); if (high <= 0.0002) return 0;
    float3 side = cross(l.glowUp.xyz, l.glowOut.xyz); float2 at = float2(dot(d, side), dot(d, l.glowUp.xyz)), size = float2(l.glowUp.w, l.glow.w), near = clamp(at, -size, size); float e = 0; float3 w = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x += 2) {
        float2 c = mix(float2(x * 0.5, y * 0.667) * size, near, high < 0.03 ? 0.6 : 0.2); float3 q = l.glow.xyz + side * c.x + l.glowUp.xyz * c.y - p; float r2 = dot(q, q); float3 u = q / sqrt(r2);
        float a = 4 * size.x * size.y / 6, k = saturate(dot(u, n) * 0.92 + 0.08) * saturate(-dot(u, l.glowOut.xyz)) * a / (M_PI_F * r2 + a); e += k; w += u * k;
    }
    way = normalize(w + l.glowOut.xyz * -1e-4); return l.glowColor.rgb * e;
}

fragment half4 handFragment(HandOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant HandLight &l [[buffer(3)]],
                            texture2d<half> color [[texture(0)]], texture2d<half> shape [[texture(1)]], texture2d<half> more [[texture(2)]], depth2d<float> shade_ [[texture(3)]], texture2d_array<half> air [[texture(4)]],
                            texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(4));
    float3 world = in.at + l.from.xyz, v = normalize(f.eye.xyz - world), ng = normalize(in.n); float bend_ = saturate(in.feel.w), sky = in.feel.z;
    half4 h = shape.sample(s, in.uv), m = more.sample(s, in.uv); float3 base = float3(color.sample(s, in.uv).rgb);
    float2 xy = (mix(float2(h.rg), float2(h.ba), bend_) - 0.5) * 3.2 * l.skin.x;
    float3 T = normalize(in.T - ng * dot(in.T, ng)), B = normalize(in.B - ng * dot(in.B, ng));
    float3 n = normalize(ng + T * xy.x + B * xy.y);
    float3 dn = fwidth(n); float rough = clamp(float(m.r), 0.12, 1.0); rough = sqrt(min(1.0, rough * rough + min(0.20, 0.35 * dot(dn, dn))));
    float nail = float(m.a), tight = float(m.b) * bend_; base *= mix(float3(1), float3(1.06, 1.12, 1.12), tight * 0.8);
    SkinIn k; k.base = base; k.n = n; k.nSoft = normalize(mix(n, ng, 0.72 * (1 - nail))); k.v = v; k.rough = mix(rough, 0.30, nail * 0.6); k.curve = in.feel.y * (1 - nail * 0.7); k.thin = in.feel.x * 0.09; k.cavity = float(m.g) * mix(0.35, 1.0, sky); k.wet = l.info.w;
    // corners of flesh are filled with red light, not with black
    float3 dark = pow(float3(max(sky, 0.02)), float3(0.72, 1.0, 1.08));
    float3 eN = handAir(world, n, l, r, probes, air), eS = handAir(world, k.nSoft, l, r, probes, air), d = reflect(-v, n);
    float3 image = l.glowOut.w > 0 ? reflection(world, d, uint(l.even.w), k.rough, r, probes) * l.glowOut.w + l.even.rgb : handAir(world, d, l, r, probes, air);
    float3 c = skinAmbient(k, eN * dark, eS * dark, image * saturate(sky * 1.5));
    for (int i = 0; i < int(l.info.x); i++) {
        float3 q = l.lamp[i].at.xyz - in.at; float r2 = dot(q, q), far = sqrt(r2); q /= far;
        float lit = i == 0 && l.lamp[i].color.w > 0 ? handShade(in.at, ng, l, in.position.xy, shade_) : saturate(sky * 1.7 - 0.1);
        c += skinLight(k, q, l.lamp[i].color.rgb / max(r2, 0.01), lit, l.lamp[i].at.w / far);
    }
    float3 way, g = handGlow(in.at, k.nSoft, l, way); if (g.x + g.y + g.z > 0) c += base * g * mix(0.5, 1.0, sky) + g * k.cavity * 0.9 * skinShine(n, k.nSoft, v, way, max(k.rough, 0.4), 0.12, 0.5);
    float3 t; float torch = torchLight(world + ng * 0.004, f, shadow, t); if (torch > 0) c += skinLight(k, t, TORCH * torch, 1.0, 0.02);
    if (f.bounce.w > 0) { float3 q = f.bounce.xyz - world; float b2 = dot(q, q); c += base * dark * TORCH * f.bounce.w * saturate(dot(n, q / sqrt(b2 + 1e-4)) * 0.6 + 0.4) / (b2 + 0.8); }
    return half4(half3(fog(c, world, r, f)), 1);
}

// Cloth, wool, a phone, a key.
fragment half4 stuffFragment(StuffOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant HandLight &l [[buffer(3)]], constant HandThing &t [[buffer(4)]],
                             texture2d<half> screen [[texture(0)]], depth2d<float> shade_ [[texture(3)]], texture2d_array<half> air [[texture(4)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]]) {
    int kind = int(in.kind + 0.5); float3 world = in.at + l.from.xyz, v = normalize(f.eye.xyz - world), n = normalize(in.n); float sky = in.sky;
    float3 base = 0.03, f0 = 0.04; float rough = 0.5, sheen = 0, metal = 0;
    if (kind == 0 || kind == 1 || kind == 2) {
        float w = fwidth(in.uv.x) + fwidth(in.uv.y);
        if (kind == 0) {                                      // waxed cotton: a fine twill, worn paler where it folds, darker and shinier where rain has soaked it
            float fine = saturate(1 - w * 1.5), tw = in.uv.x * 6.2831853 / 0.62 + in.uv.y * 6.2831853 / 0.95, blot = 0.5 + 0.5 * sin(in.uv.x * 0.071 + 2.1 * sin(in.uv.y * 0.043)) * sin(in.uv.y * 0.093 + 1.7 * sin(in.uv.x * 0.031)); float soak = smoothstep(0.35, 0.75, blot) * saturate(l.info.w * 2);
            float3 px = dfdx(in.at), py = dfdy(in.at); float2 g = float2(dfdx(tw), dfdy(tw)); float3 a = cross(py, n), b = cross(n, px); float det = dot(px, a); float3 grad = (a * g.x + b * g.y) / (abs(det) < 1e-12 ? 1e-12 : det);
            n = normalize(n - grad * cos(tw) * 0.000022 * fine); base = mix(float3(0.034, 0.038, 0.029), float3(0.017, 0.019, 0.0145), soak) * (1 + 0.14 * sin(tw) * fine); rough = mix(0.62, 0.26, soak); sheen = 0.10; f0 = 0.035;
        } else if (kind == 1) {                               // ribbed wool: every rib a row of small Vs
            float x = fract(in.uv.x * 0.22) - 0.5, ph = 6.2831853 * (in.uv.y / 1.75 - abs(x) * 1.25), fine = saturate(1.1 - w * 0.9), row = cos(ph) * fine, gap = smoothstep(0.30, 0.5, abs(x));
            base = float3(0.020, 0.021, 0.026) * (1 + 0.55 * row) * (1 - 0.65 * gap); rough = 0.95; sheen = 0.5; f0 = 0.015; sky *= 1 - 0.55 * gap;
            float3 up = normalize(cross(n, normalize(cross(float3(0, 0, 1), n) + 1e-4))); n = normalize(n + up * sin(ph) * 0.35 * fine);
        }
        else { base = float3(0.055, 0.057, 0.050); rough = 0.8; }
    }
    else if (kind == 3) { metal = 1; f0 = float3(0.42, 0.38, 0.31); rough = 0.34; }
    else if (kind == 4) { metal = 1; f0 = t.metal.rgb; rough = 0.34; }
    else if (kind == 5) { base = 0.004; rough = 0.06; f0 = 0.045; }
    else if (kind == 6) { base = 0.002; rough = 0.06; f0 = 0.045; }
    else if (kind == 7) { base = float3(0.002, 0.002, 0.004); rough = 0.05; f0 = float3(0.05, 0.04, 0.07); }
    else if (kind == 8) { base = float3(0.55, 0.48, 0.30); rough = 0.3; }
    else if (kind == 9) { metal = 1; f0 = float3(0.60, 0.44, 0.22); rough = 0.30 + 0.1 * sin(in.home.x * 1.7) * sin(in.home.y * 1.1); }
    else if (kind == 10) { base = float3(0.018, 0.012, 0.009); rough = 0.22; }
    else if (kind == 12) { base = float3(0.055, 0.057, 0.062); rough = 0.9; sheen = 0.2; }
    else if (kind == 13) { base = 0.002; rough = 0.9; }
    if (dot(n, v) < 0) n = -n;
    float nv = saturate(dot(n, v)) + 1e-3; float3 dif = metal > 0 ? float3(0) : base, d = reflect(-v, n);
    float3 e = handAir(world, n, l, r, probes, air), image = l.glowOut.w > 0 ? reflection(world, d, uint(l.even.w), rough, r, probes) * l.glowOut.w + l.even.rgb : handAir(world, d, l, r, probes, air);
    float3 c = dif * e * sky + image * envelope(f0, rough, nv) * saturate(sky * 1.6) + (dif * 0.5 + 0.012) * sheen * pow(1 - nv, 3.0) * e * sky * 4;
    for (int i = 0; i < int(l.info.x); i++) {
        float3 q = l.lamp[i].at.xyz - in.at; float r2 = dot(q, q), far = sqrt(r2); q /= far; float nl = saturate(dot(n, q)); if (nl <= 0) continue;
        float lit = i == 0 && l.lamp[i].color.w > 0 ? handShade(in.at, n, l, in.position.xy, shade_) : saturate(sky * 1.7 - 0.1); float3 h = normalize(q + v), E = l.lamp[i].color.rgb / max(r2, 0.01) * nl * lit;
        c += E * (dif + envelope(f0, rough, nv) * 0 + (f0 + (1 - f0) * pow(1 - saturate(dot(h, v)), 5.0)) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, clamp(rough + l.lamp[i].at.w / far * 0.3, 0.08, 1.0)) * M_PI_F + sheen * dif * pow(1 - nv, 2.0));
    }
    float3 way, g = handGlow(in.at, n, l, way); if (kind != 6) c += g * (dif * mix(0.5, 1.0, sky) + f0 * metal * 0.4);
    float3 q; float torch = torchLight(world + n * 0.004, f, shadow, q); if (torch > 0 && kind != 6) { float nl = saturate(dot(n, q)); float3 h = normalize(q + v); c += TORCH * torch * nl * (dif + f0 * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.1)) * M_PI_F); }
    if (kind == 6) c += l.glowColor.w > 0 ? float3(screen.sample(smooth, in.uv).rgb) * l.glowColor.w : l.glowColor.rgb;
    return half4(half3(fog(c, world, r, f)), 1);
}
