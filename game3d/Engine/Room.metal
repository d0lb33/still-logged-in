#include "Common.h"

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

vertex Out roomVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], constant Node &node [[buffer(3)]]) {
    Out o;
    float3 p = v[i].p;
    o.home = p;
    o.world = (node.m * float4(p, 1)).xyz;
    o.n = (node.m * float4(float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0, 0)).xyz;
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    o.t = float2(v[i].t);
    o.t.y = 1 - o.t.y;
    o.l = float2(v[i].l) / 65535.0;
    o.l.y = 1 - o.l.y;
    o.probe = uint(max(char(0), v[i].n[3]));
    o.clip[0] = mirror ? o.world.z - f.fwd.w - 0.004 : 1.0;
    return o;
}
vertex float4 shadowVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant Node &node [[buffer(3)]]) {
    return f.torchProj * (node.m * float4(float3(v[i].p), 1));
}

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

constant bool CUT [[function_constant(0)]];
constant bool FAR [[function_constant(1)]];                      // the mirror's own picture: fewer steps

fragment half4 roomFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Node &node [[buffer(3)]], constant Mat &m [[buffer(4)]],
                            array<texture2d<half>, 3> light [[texture(0)]], array<texture2d<half>, 3> way [[texture(3)]],
                            texture2d<half> vary [[texture(6)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]],
                            texturecube_array<half> probes [[texture(9)]], texture2d<half> mirror [[texture(10)]], depth2d<float> shadow [[texture(11)]]) {
    half4 tex = color.sample(tiled, in.t);
    if (CUT && tex.a < 0.5h) discard_fragment();
    half4 s = shape.sample(tiled, in.t);
    float2 age = float2(vary.sample(sheet, in.l).rg);
    float3 base = float3(tex.rgb) * m.color.rgb * age.r * 2;
    float metal = m.rough.z * (m.more.w > 0 ? float(s.a) : 1.0);
    float rough = clamp(mix(m.rough.x, m.rough.y, float(s.b)) + (age.g - 0.5), 0.03, 1.0);
    float3 v = normalize(f.eye.xyz - in.world);
    float3 ng = normalize(in.n);
    if (dot(ng, v) < -0.02) ng = -ng;
    float2 xy = (float2(s.rg) * 2 - 1) * m.rough.w;
    float3 n = bend(ng, xy, in.world, in.t);
    // Bumps too small to see blur the shine instead of sparkling.
    float3 dn = fwidth(n);
    rough = sqrt(min(1.0, rough * rough + min(0.18, 0.4 * dot(dn, dn))));
    float nv = saturate(abs(dot(n, v))) + 1e-4;

    bool held = node.held.x > 0.5;
    Lit lit;
    if (held) {   // in the hand: soft light from the room all round it
        lit.e = reflection(in.world, n, in.probe, 1.0, r, probes) * 1.3 + 0.02;
        lit.way = 0;
    } else {
        lit = gather(in, ng, n, r, light, way);
        lit.e += node.held.yzw * (0.8 + 0.2 * n.z);
    }
    float3 f0 = mix(float3(0.04), base, metal);
    float3 c = base * (1 - metal) * lit.e;
    float glowLayer = m.emit.w;
    if (glowLayer >= 0) c += base * m.emit.rgb * r.level[int(glowLayer)];

    float e = dot(lit.e, float3(0.3, 0.59, 0.11));
    float3 d = reflect(-v, n);
    float3 around = reflection(in.world, held ? n : ng, in.probe, 1.0, r, probes);
    // A corner that gets little light must not reflect a bright room.
    float seen = held ? 1.0 : saturate(e / max(dot(around, float3(0.3, 0.59, 0.11)), 1e-4) * 1.25);
    seen = mix(1.0, seen, 0.35 + 0.65 * rough);
    float3 image = reflection(in.world, d, in.probe, rough, r, probes);
    if (!FAR && m.more.z > 0 && abs(in.world.z - f.fwd.w) < 0.05 && ng.z > 0.9) {
        // A polished or wet floor shows the room itself, live.
        float2 uv = in.position.xy * f.size.zw;
        float dist = distance(in.world, f.eye.xyz);
        float2 push = float2(dot(n.xy, f.right.xy) * f.right.w, dot(n.xy, f.ahead.xy) * f.ahead.w) * 0.35;
        float lod = clamp(rough * 5.5 + log2(1 + dist * rough * 0.6), 0.0, 5.0);
        float j = fract(52.9829189 * fract(dot(in.position.xy, float2(0.06711056, 0.00583715)))) - 0.5;
        float3 live = 0;
        for (int k = 0; k < 3; k++) live += float3(mirror.sample(smooth, uv + push + float2(0, (float(k) - 1 + j) * rough * 0.05), level(lod)).rgb);
        image = mix(image, live / 3, m.more.z);
        seen = mix(seen, 1.0, m.more.z);
    }
    float3 env = envelope(f0, rough, nv);
    c += image * env * seen;
    // The strongest direction of the baked light still catches on bumps and edges.
    float lean = length(lit.way);
    if (!held && lean > 0.05) {
        float3 l = lit.way / lean, h = normalize(l + v);
        float wide = clamp(rough + 0.25 * (1 - lean), 0.12, 1.0);
        c += lit.e * lean * ggx(saturate(dot(n, h)), nv, saturate(dot(n, l)) + 1e-3, wide) * saturate(dot(n, l)) * f0 * (metal > 0.5 ? 1.4 : 2.4);
    }
    if (m.more.x > 0) {   // varnish
        float cv = saturate(abs(dot(ng, v))) + 1e-4;
        float fr = (0.04 + 0.96 * pow(1 - cv, 5.0)) * m.more.x;
        float3 top = m.more.z > 0 && !FAR ? image : reflection(in.world, reflect(-v, normalize(mix(ng, n, 0.3))), in.probe, 0.09, r, probes);
        c = c * (1 - fr) + top * fr * mix(seen, 1.0, 0.3);
    }
    if (m.more.y > 0) c += (base * 0.5 + 0.02) * pow(1 - nv, 3.0) * m.more.y * lit.e;

    if (!FAR || f.torchAt.w > 0) {
        float3 l = 0;
        float t = torchLight(in.world + ng * 0.01, f, shadow, l);
        if (t > 0) {
            float nl = saturate(dot(n, l));
            float3 h = normalize(l + v);
            float fr = pow(1 - saturate(dot(h, v)), 5.0);
            float3 spec = (f0 + (1 - f0) * fr) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.08)) * M_PI_F;
            float coat = m.more.x * 0.05 * ggx(saturate(dot(ng, h)), nv, nl + 1e-3, 0.14) * M_PI_F;
            c += TORCH * t * nl * (base * (1 - metal) + spec + coat);
        }
        if (f.bounce.w > 0) {   // what the torch throws back into the room
            float3 b = f.bounce.xyz - in.world;
            float b2 = dot(b, b);
            c += (base * (1 - metal) + f0 * 0.3) * TORCH * f.bounce.w * saturate(dot(n, b / sqrt(b2 + 1e-4)) * 0.6 + 0.4) / (b2 + 0.8);
        }
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- things that shine
fragment half4 glowFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], texture2d<half> picture [[texture(7)]]) {
    float3 v = normalize(f.eye.xyz - in.world);
    float level = r.level[int(m.emit.w)];
    float3 c = m.color.rgb * level;
    if (m.more.w > 0) c = float3(picture.sample(smooth, in.t).rgb) * m.more.x;
    else c *= mix(0.55, 1.0, sqrt(saturate(abs(dot(normalize(in.n), v)))));
    c += m.color.rgb / max(max3(m.color.r, m.color.g, m.color.b), 0.01) * 0.012;   // unlit glass still shows
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- glass
fragment half4 glassFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]],
                             array<texture2d<half>, 3> light [[texture(0)]], array<texture2d<half>, 3> way [[texture(3)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]]) {
    float3 v = normalize(f.eye.xyz - in.world), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float2 q = abs(n.x) > abs(n.y) ? in.home.yz : abs(n.z) > 0.7 ? in.home.xy : in.home.xz;
    float smear = 0, wet = 0;
    float2 tilt = 0;
    if (m.more.y > 0) {   // rain on the far side of the pane
        for (int l = 0; l < 2; l++) {
            float s = l == 0 ? 26.0 : 64.0;
            float2 g = q * float2(s, s * 0.7), cell = floor(g), h = hash22(cell + l * 91.0);
            if (h.x > (l == 0 ? 0.28 : 0.5)) continue;
            float2 d = (g - cell - 0.5 - 0.3 * (hash22(cell + 7.0) - 0.5)) / (0.2 + 0.22 * h.y);
            float r2 = dot(d, d);
            if (r2 < 1) { tilt = d * 0.6; wet = 1 - r2 * 0.4; }
        }
        float col = floor(q.x * 11.0);
        float hh = hash1(uint(int(col) + 5000));
        float run = fract(q.y * 0.35 + f.eye.w * (0.05 + 0.09 * hh) + hh * 7);
        float x = (fract(q.x * 11.0) - 0.5 - 0.22 * sin(q.y * 9 + hh * 20)) * 9;
        if (hh > 0.45) { float k = exp(-x * x) * smoothstep(0.0, 0.05, run) * smoothstep(0.5, 0.05, run); tilt.x += x * 0.5 * k; wet = max(wet, k * 0.8); }
    }
    float grime = m.more.x * (0.35 + 0.65 * smoothstep(0.35, 0.8, hash22(floor(q * 260)).x * 0.25 + 0.5 + 0.35 * sin(q.x * 5.1 + 2 * sin(q.y * 3.3)) * sin(q.y * 4.7 + sin(q.x * 2.1))));
    float nv = saturate(dot(n, v));
    float fr = 0.04 + 0.96 * pow(1 - nv, 5.0);
    float3 bent = normalize(reflect(-v, n) + n.yzx * tilt.x * 0.3 + float3(0, 0, tilt.y * 0.3));
    float3 c = reflection(in.world, bent, in.probe, m.rough.x, r, probes) * fr * 1.6;
    if (wet > 0) c += reflection(in.world, normalize(-v + n.yzx * tilt.x + float3(0, 0, -tilt.y)), in.probe, 0.2, r, probes) * wet * 0.10;
    float3 e = 0;
    for (int k = 0; k < int(r.info.z); k++) e += float3(light[k].sample(sheet, in.l).rgb) * r.level[k];
    smear = grime * 0.22;
    c += e * 0.3 * smear;
    float3 l = 0;
    float t = torchLight(in.world, f, shadow, l);
    if (t > 0) {
        c += TORCH * t * (smear * 0.35 + 0.02 * wet);
        c += TORCH * t * 0.04 * pow(saturate(dot(n, normalize(l + v))), 900.0) * 60;
    }
    float veil = saturate(smear + fr * 0.5 + (1 - m.color.g) * 0.8);
    return half4(half3(c), half(veil));
}

// ---------------------------------------------------------------- reflections, sorted from sharp to soft when a room loads
static float3 cubeDir(uint face, float2 uv) {
    float2 p = uv * 2 - 1;
    switch (face) {
        case 0: return float3(1, -p.y, -p.x);
        case 1: return float3(-1, -p.y, p.x);
        case 2: return float3(p.x, 1, p.y);
        case 3: return float3(p.x, -1, -p.y);
        case 4: return float3(p.x, -p.y, 1);
        default: return float3(-p.x, -p.y, -1);
    }
}
kernel void unroll(texture2d<half> pan [[texture(0)]], texture2d_array<half, access::write> out [[texture(1)]], uint3 id [[thread_position_in_grid]]) {
    float2 size = float2(out.get_width());
    float3 c = 0;
    for (int k = 0; k < 4; k++) {
        float3 d = normalize(cubeDir(id.z, (float2(id.xy) + float2(k & 1, k >> 1) * 0.5 + 0.25) / size));
        float3 w = float3(d.x, -d.z, d.y);                         // back to Z up
        float2 uv = float2(0.5 + atan2(w.x, w.y) / (2 * M_PI_F), 0.5 - asin(clamp(w.z, -1.0, 1.0)) / M_PI_F);
        c += float3(pan.sample(wrapped, uv, level(0)).rgb);
    }
    out.write(half4(half3(c / 4), 1), id.xy, id.z);
}
struct Soft { uint base; uint mip; uint mips; float size; };
kernel void soften(texturecube<half> src [[texture(0)]], texture2d_array<half, access::write> out [[texture(1)]], constant Soft &s [[buffer(0)]], uint3 id [[thread_position_in_grid]]) {
    float3 n = normalize(cubeDir(id.z, (float2(id.xy) + 0.5) / float(out.get_width())));
    float k = float(s.mip) / float(s.mips - 1), rough = k * k;     // lod = sqrt(rough)
    if (s.mip == 0) { out.write(src.sample(smooth, n, level(0)), id.xy, s.base + id.z); return; }
    float a = max(rough * rough, 0.0005);
    float3 up = abs(n.y) < 0.9 ? float3(0, 1, 0) : float3(1, 0, 0), t = normalize(cross(up, n)), b = cross(n, t);
    float3 c = 0; float w = 0;
    const uint N = 96;
    for (uint i = 0; i < N; i++) {
        float2 e = float2((i + 0.5) / N, fract(i * 0.6180339887));
        float phi = 2 * M_PI_F * e.y, ct = sqrt((1 - e.x) / (1 + (a * a - 1) * e.x)), st = sqrt(1 - ct * ct);
        float3 h = t * (st * cos(phi)) + b * (st * sin(phi)) + n * ct;
        float3 l = 2 * dot(n, h) * h - n;
        float nl = dot(n, l);
        if (nl <= 0) continue;
        float d = ct * ct * (a * a - 1) + 1, pdf = a * a / (M_PI_F * d * d) * 0.25;
        float lod = max(0.0, 0.5 * log2(6 * s.size * s.size / (4 * M_PI_F * N * pdf)) + 0.5);
        c += min(float3(src.sample(smooth, l, level(lod)).rgb), 40.0) * nl;
        w += nl;
    }
    out.write(half4(half3(c / max(w, 1e-4)), 1), id.xy, s.base + id.z);
}

// ---------------------------------------------------------------- dust in a beam: the projector's, and the torch's
struct BeamU { float4 at; float4 corner[4]; float4 color; };       // apex, four far corners, colour (w = where it starts)
struct BeamOut { float4 position [[position]]; float3 world; float2 st; float thick [[flat]]; };
vertex BeamOut beamVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant BeamU &b [[buffer(2)]]) {
    // Slices through the cone, facing the eye.
    // Closer together near the lens, where the cone is narrow and passes right overhead.
    float u = (float(k) + 0.5) / 40.0;
    float t = mix(b.color.w, 1.0, pow(u, 1.8));
    float3 c[4];
    for (int j = 0; j < 4; j++) c[j] = mix(b.at.xyz, b.corner[j].xyz, t);
    BeamOut o;
    o.world = c[i];
    o.position = f.viewProj * float4(o.world, 1);
    o.st = float2(i & 1, i >> 1) * 2 - 1;
    o.thick = 1.8 * pow(u, 0.8);
    return o;
}
fragment half4 beamFragment(BeamOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant BeamU &b [[buffer(2)]]) {
    float3 p = in.world;
    float d = distance(p, b.at.xyz);
    float t = f.eye.w;
    float smoke = 0.62 + 0.24 * sin(p.x * 2.1 + t * 0.21 + 1.7 * sin(p.y * 0.9 - t * 0.13)) + 0.18 * sin(p.z * 4.3 - t * 0.17 + 2.0 * sin(p.x * 1.3 + t * 0.1));
    float2 rim = smoothstep(1.0, 0.45, abs(in.st));
    float edge = rim.x * rim.y * 1.35;
    float3 v = normalize(p - f.eye.xyz), l = normalize(p - b.at.xyz);
    float toward = 0.35 + 1.6 * pow(saturate(dot(v, -l)), 6.0) + 0.5 * pow(saturate(dot(v, l)), 4.0);
    float near = smoothstep(0.3, 4.5, distance(p, f.eye.xyz)) * in.thick;
    return half4(half3(b.color.rgb * smoke * edge * toward * near / (1 + d * 0.35) / 40.0), 1);
}
struct MoteOut { float4 position [[position]]; half3 c; float2 st; };
vertex MoteOut moteVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant BeamU &b [[buffer(3)]], depth2d<float> shadow [[texture(11)]]) {
    MoteOut o;
    float3 h = hash3(k * 7 + 3), g = hash3(k * 7 + 9001);
    float3 span = float3(7, 7, 3.4), t = f.eye.w * (0.02 + 0.03 * g);
    float3 home = f.eye.xyz + float3(f.ahead.xy * 2.6, 0);
    float3 p = home + (fract((h * span + float3(t.x, sin(t.y * 9 + h.x * 20) * 0.3, t.z * -0.6) - home) / span) - 0.5) * span;
    float3 l = 0;
    float light = torchLight(p, f, shadow, l) * 0.9;
    float3 c = TORCH * light;
    if (b.color.w >= 0) {   // inside the projector's pyramid?
        float3 q = p - b.at.xyz, m = (b.corner[0].xyz + b.corner[1].xyz + b.corner[2].xyz + b.corner[3].xyz) / 4 - b.at.xyz;
        float s = dot(q, m) / dot(m, m);
        float3 off = q - m * s, x = (b.corner[1].xyz - b.corner[0].xyz) * 0.5 * s, z = (b.corner[2].xyz - b.corner[0].xyz) * 0.5 * s;
        if (s > 0.02 && s < 1 && abs(dot(off, x)) < dot(x, x) && abs(dot(off, z)) < dot(z, z)) c += b.color.rgb * 2.2;
    }
    c += r.air.rgb * dot(r.level.xyz, float3(0.3, 1, 0.4)) * 0.5;
    float4 a = f.viewProj * float4(p, 1);
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    if (a.w < 0.25 || dot(c, float3(1)) < 0.002) { o.position = float4(2, 2, 2, 1); o.c = 0; o.st = 0; return o; }
    float px = (0.0009 + 0.0012 * g.x) * f.ahead.w / a.w * f.size.y * 0.5, drawn = max(px, 0.9);
    a.xy += s * drawn * f.size.zw * 2 * a.w;
    o.position = a;
    o.st = s;
    o.c = half3(c * min(1.0, px * px / (drawn * drawn)) * 0.55 * (0.4 + 0.6 * sin(f.eye.w * (0.7 + g.y) + h.z * 30)) * smoothstep(0.25, 0.8, a.w));
    return o;
}
fragment half4 moteFragment(MoteOut in [[stage_in]]) {
    float r = dot(in.st, in.st);
    return half4(max(half3(0), in.c) * half(saturate(1 - r)), 1);
}

// ---------------------------------------------------------------- lens and film
vertex Full fullVertex(uint i [[vertex_id]]) {
    float2 p = float2((i << 1) & 2, i & 2);
    return { float4(p * 2 - 1, 0, 1), float2(p.x, 1 - p.y) };
}
fragment half4 downFragment(Full in [[stage_in]], texture2d<half> src [[texture(0)]], constant uint &first [[buffer(0)]]) {
    float2 d = 1.0 / float2(src.get_width(), src.get_height());
    half3 a = src.sample(smooth, in.uv + d * float2(-1, -1)).rgb, b = src.sample(smooth, in.uv + d * float2(1, -1)).rgb;
    half3 c = src.sample(smooth, in.uv + d * float2(-1, 1)).rgb, e = src.sample(smooth, in.uv + d * float2(1, 1)).rgb;
    half3 m = src.sample(smooth, in.uv).rgb;
    if (first) { a = min(a, 40.0h); b = min(b, 40.0h); c = min(c, 40.0h); e = min(e, 40.0h); m = min(m, 40.0h); }
    return half4((a + b + c + e) * 0.1875h + m * 0.25h, 1);
}
fragment half4 upFragment(Full in [[stage_in]], texture2d<half> src [[texture(0)]], constant float &weight [[buffer(0)]]) {
    float2 d = 1.0 / float2(src.get_width(), src.get_height());
    half3 c = src.sample(smooth, in.uv).rgb * 4.0h;
    c += (src.sample(smooth, in.uv + d * float2(-1, 0)).rgb + src.sample(smooth, in.uv + d * float2(1, 0)).rgb + src.sample(smooth, in.uv + d * float2(0, -1)).rgb + src.sample(smooth, in.uv + d * float2(0, 1)).rgb) * 2.0h;
    c += src.sample(smooth, in.uv + d * float2(-1, -1)).rgb + src.sample(smooth, in.uv + d * float2(1, -1)).rgb + src.sample(smooth, in.uv + d * float2(-1, 1)).rgb + src.sample(smooth, in.uv + d * float2(1, 1)).rgb;
    return half4(c / 16.0h * half(weight), 1);
}
fragment half4 filmFragment(Full in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<half> scene [[texture(0)]], texture2d<half> bloom [[texture(1)]], texture3d<half> film [[texture(2)]], texture3d<half> next [[texture(3)]]) {
    float2 q = in.uv - 0.5;
    float dread = f.mood.x;
    float3 c = float3(scene.sample(smooth, in.uv).rgb);
    if (dread > 0.01) {   // the edges of sight pull apart a little
        float2 o = q * dot(q, q) * 0.012 * dread;
        c.r = float(scene.sample(smooth, in.uv + o).r);
        c.b = float(scene.sample(smooth, in.uv - o).b);
    }
    c = c * (1 - f.look.y) + float3(bloom.sample(smooth, in.uv).rgb) * f.look.y;
    c *= 1 - (0.5 + 0.9 * dread) * dot(q, q);
    float g = dot(c, float3(0.3, 0.59, 0.11));
    c = mix(c, float3(g), f.mood.z);
    uint2 px = uint2(in.position.xy);
    float k = hash1(px.x + px.y * 4099U + uint(f.eye.w * 24.0) * 7919U) + hash1(px.x * 3U + px.y * 8191U + uint(f.eye.w * 24.0) * 104729U) - 1.0;
    c *= 1 + k * f.look.z * (1 + dread);
    c *= f.mood.w;
    c += k * 0.0006;                                              // grain in the blacks too, as film has
    float3 e = saturate((log2(max(c, 1e-6)) + 11.0) / 17.0) * (47.0 / 48.0) + 0.5 / 48.0;
    float3 o = float3(film.sample(smooth, e).rgb);
    if (f.look.w > 0) o = mix(o, float3(next.sample(smooth, e).rgb), f.look.w);
    o *= 1 - f.mood.y;
    o += (hash1(px.x * 7U + px.y * 5003U) - 0.5) / 255.0;
    return half4(half3(o), 1);
}
