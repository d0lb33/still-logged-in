#include "Room.h"

// People drawn in full: every point of the cloth is stored for every picture of the walk and of standing; head, hands and boots hang on bones; hair is drawn hair by hair.
struct JulesCity { float4 air, wind, info, map; float4 lamp[16]; };            // mirrors CityU
struct JulesU {                                                                // one person, now. Mirrors Walker in Jules.swift
    float4 at;                                                                 // where, yaw
    uint4 frame[3]; float4 share[3];                                           // four pictures of the walk, four of standing and four of something else (a run, hands in the pockets), and how much of each
    float4 lamp[4];                                                            // the nearest lamps: where, 1 tall sodium or 0 old lantern
    float4x4 dark;                                                             // into the picture the strongest lamp has of this person
    float4 info;                                                               // seconds, rain 0...1, how much they stand, is there such a picture
    float4 skull;                                                              // where the head's joint is at rest; how much wider a hair is drawn, for having fewer
    float4 pixel;                                                              // one pixel at a metre; samples; do they sit in a car; how much light of its dials they get
    float4 near;                                                               // which reflection of the first block, of the second, how much of the second; the light inside a bus
    float4 going;                                                              // metres a second, over the ground
    float4 leg[2][2];                                                          // left, right: how far that boot stands from where the picture has it, and its turn; where it turns about, how far the knee comes forward
    float4 spine, pivot;                                                       // how the upper body bends, a quaternion, about this place; pivot.w: at all
    float4 lean;                                                               // metres to the side a metre up; how far the left and the right hand are closed
    float4 limb[4][6];                                                         // left arm, right arm, left leg, right leg: shoulder (w: is it moved), elbow, where they go, how the upper and the lower half turn
    float4 hood[2];                                                            // a hood that is up: how the head's turn takes it along, a quaternion, about this place; hood[1].w: at all. Below 0: an umbrella instead, in the world, and how wide it is
    float4 roof, bulbs;                                                        // a lit ceiling overhead, as the Marlow's: x from, x to, y from, y to; colour, height. bulbs.g 0: none near
    float4 bone[9][3];
};
struct JulesPart { uint points, material, mirror, first; float4 size, hair, dye; };       // metres across its picture; root and tip radius, share of light hairs, how alike they are; what its colour is multiplied by (hair: the colour itself)
struct JulesPoint { packed_short3 p; packed_short2 n; };
struct JulesStiff { packed_short3 p; packed_short2 n; packed_uchar4 b; packed_uchar4 w; ushort z; };
struct JulesLook { packed_ushort2 uv; packed_uchar4 c; packed_uchar4 g; };
struct JulesStrand { packed_short3 a; packed_short3 b; packed_char4 sh; };
struct JulesOut { float4 position [[position]]; float3 world; float3 n; float2 uv; float4 c; float open; float clip [[clip_distance]] [1]; };
struct JulesIn { float4 position [[position]]; float3 world [[centroid_perspective]]; float3 n [[centroid_perspective]]; float2 uv [[centroid_perspective]]; float4 c [[centroid_perspective]]; float open [[centroid_perspective]]; };        // at an edge, taken where the cloth is, not beside it: or the edge glitters
constant float JULES_STEP = 1.0 / 16000.0;
constexpr sampler julesCloth(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(6));
constexpr sampler julesDark(filter::linear, address::clamp_to_edge, compare_func::less_equal);

static float3 julesUnfold(short2 q) {
    float2 e = float2(q) / 32767.0;
    float3 n = float3(e, 1 - abs(e.x) - abs(e.y));
    if (n.z < 0) n.xy = (1 - abs(n.yx)) * select(float2(-1), float2(1), n.xy >= 0);
    return n;
}
static float3 julesTurn(float3 p, float yaw) { float c = cos(yaw), s = sin(yaw); return float3(c * p.x - s * p.y, s * p.x + c * p.y, p.z); }
// The leg of the jeans, and a little of the coat's skirt, go with a boot that keeps its place on the ground. on: how much of the left and of the right leg a point is.
static void julesLeg(thread float3 &p, thread float3 &n, float2 on, constant JulesU &q) {
    for (int k = 0; k < 2; k++) {
        float w = on[k]; if (w <= 0) continue;
        float4 o = q.leg[k][0], a = q.leg[k][1]; float t = o.w * w * w, c = cos(t), s = sin(t); float2 r = p.xy - a.xy, f = float2(sin(o.w * 0.5), -cos(o.w * 0.5));
        p.xy += float2(c * r.x - s * r.y, s * r.x + c * r.y) - r + f * a.z * 4 * w * (1 - w); p += o.xyz * w; n.xy = float2(c * n.x - s * n.y, s * n.x + c * n.y);
    }
}
static float3 julesSpin(float4 q, float3 v) { return v + 2 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
static float4 julesPart_(float4 q, float w) { return normalize(mix(float4(0, 0, 0, 1), q.w < 0 ? -q : q, w)); }
// An arm or a leg that goes somewhere else than in the picture. up: how much a point goes with the upper half, down: with the lower. The cloth bends round the joint, so it stays as thick as it was.
static void julesLimb(thread float3 &p, thread float3 &n, float up, float down, constant float4 *l) {
    float4 q; float3 to;
    if (down <= 0) { q = julesPart_(l[4], up); to = mix(l[0].xyz, l[2].xyz, up) + julesSpin(q, p - l[0].xyz); }
    else { float4 b = dot(l[4], l[5]) < 0 ? -l[5] : l[5]; q = normalize(mix(l[4], b, down)); to = l[3].xyz + julesSpin(q, p - l[1].xyz); }
    p = to; n = julesSpin(q, n);
}
static void julesBody(thread float3 &p, thread float3 &n, uchar4 g, constant JulesU &q) {
    float2 leg = float2(g[1], g[2]) / 255.0; bool right = g[3] > 127; float arm = g[3] == 0 ? 0 : float(right ? g[3] - 129 : g[3] - 1) / 63.0;
    if (q.pivot.w > 0) { float w = max(smoothstep(-0.10, 0.24, p.z - q.pivot.z), smoothstep(0.0, 0.3, arm)); float4 t = julesPart_(q.spine, w); p = q.pivot.xyz + julesSpin(t, p - q.pivot.xyz); n = julesSpin(t, n); }
    if (q.hood[1].w > 0 && arm == 0) { float w = smoothstep(-0.03, 0.13, p.z - q.hood[1].z); if (w > 0) { float4 t = julesPart_(q.hood[0], w); p = q.hood[1].xyz + julesSpin(t, p - q.hood[1].xyz); n = julesSpin(t, n); } }
    if (arm > 0 && q.limb[right][0].w > 0) julesLimb(p, n, smoothstep(0.02, 0.42, arm), smoothstep(0.84, 1.16, arm), q.limb[right]);
    float low = leg.x + leg.y;
    if (low > 0 && q.limb[2][0].w > 0) {
        float3 a = p, b = p, m = n, k = n; float up = smoothstep(0.0, 0.26, low), down = smoothstep(0.36, 0.54, low), s = leg.x / low; julesLimb(a, m, up, down, q.limb[2]); julesLimb(b, k, up, down, q.limb[3]);
        p = mix(b, a, s); n = mix(k, m, s);
    }
}
static void julesClothAt(uint i, uint count, constant JulesU &q, const device JulesPoint *v, const device JulesLook *look, thread float3 &p, thread float3 &n) {
    p = 0; n = 0;
    for (int k = 0; k < 12; k++) {
        float w = q.share[k >> 2][k & 3];
        if (abs(w) < 0.0005) continue;
        JulesPoint x = v[q.frame[k >> 2][k & 3] * count + i];
        p += w * float3(short3(x.p)); n += w * julesUnfold(short2(x.n));
    }
    p *= JULES_STEP; JulesLook l = look[i]; if (l.g[1] + l.g[2] > 0) julesLeg(p, n, float2(l.g[1], l.g[2]) / 255.0, q);
    julesBody(p, n, uchar4(l.g), q); p.xy += q.lean.xy * p.z;
    p = julesTurn(p, q.at.w) + q.at.xyz; n = normalize(julesTurn(n, q.at.w));
}
static float3 julesBone(uint b, float4 p, constant JulesU &q) { return float3(dot(q.bone[b][0], p), dot(q.bone[b][1], p), dot(q.bone[b][2], p)); }
static void julesStiffAt(uint i, constant JulesU &q, const device JulesStiff *v, const device JulesStiff *shut, float hold, thread float3 &p, thread float3 &n) {
    JulesStiff x = v[i]; float3 a = float3(short3(x.p)) * JULES_STEP, b = julesUnfold(short2(x.n)); p = 0; n = 0;
    if (hold > 0) { JulesStiff y = shut[i]; a = mix(a, float3(short3(y.p)) * JULES_STEP, hold); b = normalize(mix(b, julesUnfold(short2(y.n)), hold)); }          // the fingers round something
    for (int k = 0; k < 4; k++) { float w = float(x.w[k]) / 255.0; if (w <= 0) continue; p += w * julesBone(x.b[k], float4(a, 1), q); n += w * julesBone(x.b[k], float4(b, 0), q); }
    p = julesTurn(p, q.at.w) + q.at.xyz; n = normalize(julesTurn(n, q.at.w));
}
static JulesOut julesOut(float3 p, float3 n, JulesLook l, constant Frame &f, constant JulesPart &part) {
    JulesOut o; o.world = p; o.n = n; o.uv = float2(ushort2(l.uv)) / 65535.0; o.c = float4(uchar4(l.c)) / 255.0; o.c.rgb *= o.c.rgb; o.open = float(l.g[0]) / 255.0;
    o.position = (part.mirror ? f.mirrorProj : f.viewProj) * float4(p, 1); o.clip[0] = part.mirror ? p.z - f.fwd.w : 1;
    return o;
}
vertex JulesOut julesClothVertex(uint i [[vertex_id]], const device JulesPoint *v [[buffer(0)]], constant Frame &f [[buffer(1)]], const device JulesLook *look [[buffer(3)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]]) {
    float3 p, n; julesClothAt(i, part.points, q, v, look, p, n); return julesOut(p, n, look[i], f, part);
}
vertex JulesOut julesStiffVertex(uint i [[vertex_id]], const device JulesStiff *v [[buffer(0)]], constant Frame &f [[buffer(1)]], const device JulesLook *look [[buffer(3)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]], const device JulesStiff *shut [[buffer(8)]]) {
    float3 p, n; julesStiffAt(i, q, v, shut, part.size.z, p, n); return julesOut(p, n, look[i], f, part);
}
vertex float4 julesClothDark(uint i [[vertex_id]], const device JulesPoint *v [[buffer(0)]], constant float4x4 &m [[buffer(2)]], const device JulesLook *look [[buffer(3)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]]) { float3 p, n; julesClothAt(i, part.points, q, v, look, p, n); return m * float4(p, 1); }
vertex float4 julesStiffDark(uint i [[vertex_id]], const device JulesStiff *v [[buffer(0)]], constant float4x4 &m [[buffer(2)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]], const device JulesStiff *shut [[buffer(8)]]) { float3 p, n; julesStiffAt(i, q, v, shut, part.size.z, p, n); return m * float4(p, 1); }

// ---------------------------------------------------------------- light
/// In a car light comes through the windows only: not from above, and little of it below them.
static float julesCabin(float3 p, float3 n, constant JulesU &q) { return smoothstep(0.55, 1.05, p.z - q.at.z) * 1.0 * (0.62 - 0.38 * n.z) + 0.05; }
static float julesRoof(float3 l) { return smoothstep(0.90, 0.62, l.z) * 0.75; }
static float3 julesLamp(float kind) { return kind > 0.5 ? float3(1.0, 0.50, 0.17) * 95.0 : float3(1.0, 0.32, 0.03) * 40.0; }        // as lampColor in City.metal
static float3 julesAir(float3 p, float3 n, constant JulesCity &u, texture2d_array<half> air, float ground) {                       // as airAt there
    float2 uv = (p.xy - u.air.xy) * u.air.zw;
    float up = saturate((p.z - ground - 0.7) / 1.9);
    float3 k = n * n, c = 0;
    int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    for (int i = 0; i < 3; i++) c += k[i] * mix(float3(air.sample(smooth, uv, side[i]).rgb), float3(air.sample(smooth, uv, 6 + side[i]).rgb), up);
    return c;
}
static float julesShade(float3 p, float3 n, constant JulesU &q, depth2d<float> dark) {
    if (q.info.w < 0.5) return 1;
    float4 h = q.dark * float4(p + n * 0.006, 1); float3 a = h.xyz / h.w; float2 uv = a.xy * float2(0.5, -0.5) + 0.5;
    if (any(uv < 0.003) || any(uv > 0.997)) return 1;
    const float2 at[5] = {float2(0), float2(-0.7, -1.2), float2(1.2, -0.7), float2(0.7, 1.2), float2(-1.2, 0.7)};
    float s = 0; for (int i = 0; i < 5; i++) s += dark.sample_compare(julesDark, uv + at[i] * 1.5 / dark.get_width(), a.z - 0.0012, level(0));
    return s / 5;
}
static float3 julesAround(float3 p, float3 d, float rough, constant JulesU &q, constant RoomU &ra, constant RoomU &rb, texturecube_array<half> a, texturecube_array<half> b) {
    float3 c = reflection(p, d, uint(q.near.x), rough, ra, a);
    return q.near.z > 0.01 ? mix(c, reflection(p, d, uint(q.near.y), rough, rb, b), q.near.z) : c;
}
/// Water on the wax: beads that stand, and drops that let go, run down the cloth and leave a thread behind them. q: metres on the cloth, y down it. -> how much water; tilt: which way its surface leans
static float julesBeads(float2 q, float t, float px, float wet, float rain, thread float2 &tilt) {
    float on = 0; tilt = 0;
    for (int l = 0; l < 2; l++) {
        float s = l == 0 ? 105.0 : 230.0, seen = smoothstep(0.95, 0.40, px * s);
        if (seen <= 0) continue;
        float2 g = q * s, cell = floor(g), h = hash22(cell + l * 91.0), h2 = hash22(cell + 7.0 + l * 13.0);
        if (h.x > wet * (l == 0 ? 0.42 : 0.62)) continue;
        float2 d = fract(g) - 0.5 - (h2 - 0.5) * 0.44; float r = 0.13 + 0.17 * h.y, x = length(d) / r;
        if (x < 1) { float k = sqrt(max(0.0, 1 - x * x)); tilt += d / r * 0.9 * seen; on = max(on, smoothstep(0.0, 0.25, k) * seen); }
    }
    if (rain > 0.02) {                                                          // those that run
        float w = 58.0, col = floor(q.x * w), h = hash1(uint(col + 4096)), seen = smoothstep(1.1, 0.45, px * w);
        if (h < 0.55 * rain * smoothstep(0.35, 0.9, wet) && seen > 0) {
            float speed = 0.05 + 0.13 * hash1(uint(col + 9000)), run = q.y * 1.6 + hash1(uint(col + 5000)) * 9.0 - t * speed * 1.6, k = fract(run), id = floor(run);        // along the cloth
            float slip = 0.10 * sin(q.y * 70.0 + col) + 0.16 * (hash1(uint(int(id) + int(col) * 37 + 70000)) - 0.5), x = (fract(q.x * w) - 0.5 - slip), y = (1 - k) / 1.6;     // metres behind the drop
            float r = 0.17, e = length(float2(x, min(y * w, (1.0 / 1.6 - y) * w)) / float2(r, r * 1.5));
            if (e < 1) { tilt = float2(x / r, 0.3) * seen; on = max(on, seen); }
            else if (y < 0.16) { float b = abs(x) / (r * 0.45); if (b < 1) { tilt += float2(x / (r * 0.45) * 0.6, 0) * seen * (1 - y / 0.16); on = max(on, 0.55 * seen * (1 - y / 0.16)); } }
        }
    }
    return on;
}
/// How much an umbrella takes of what comes from there: 0 all of it arrives.
static float julesUnder(float3 p, float3 l, constant JulesU &q) {
    float4 c = q.hood[1]; if (c.w >= 0 || l.z < 0.05) return 0;
    float t = (c.z - p.z) / l.z; return t < 0.10 ? 0 : smoothstep(1.04, 0.90, length(p.xy + l.xy * t - c.xy) / -c.w);
}
/// The bulbs under the theatre's roof, and the pavement they light. The light in the air knows nothing of them: it is kept every six metres, and the roof is three deep. As streetLight in Room.h lights the doors.
/// way: where most of it comes from. The umbrella takes only what comes through it.
static float3 julesBulbs(float3 p, float3 n, float soft, bool fine, constant JulesU &q, thread float3 &way) {      // fine: eight points of it, for skin; four do for cloth and hair
    way = float3(0, 0, 1); if (q.bulbs.g <= 0) return 0;
    float3 e = 0, w = 0; int all = fine ? 8 : 4; float part = (q.roof.y - q.roof.x) * (q.roof.w - q.roof.z) / all;
    for (int k = 0; k < all; k++) {
        float3 d = float3(mix(q.roof.x, q.roof.y, (k % 4 + 0.5) / 4), mix(q.roof.z, q.roof.w, fine ? (k / 4 + 0.5) / 2 : k % 2 == 0 ? 0.3 : 0.7), q.bulbs.w) - p; float r2 = dot(d, d) + 0.3; float3 l = d / sqrt(r2);
        float a = saturate((dot(n, l) + soft) / (1 + soft)) * saturate(l.z) / r2 * part * (1 - 0.93 * julesUnder(p, l, q)); e += q.bulbs.rgb * a; w += l * a;
    }
    // and back up from the wet stone under it
    float2 mid = float2(q.roof.x + q.roof.y, q.roof.z + q.roof.w) * 0.5; float3 g = float3(clamp(p.xy, q.roof.xz, q.roof.yw), q.at.z) - p; g.xy = mix(g.xy, mid - p.xy, 0.25); float r2 = dot(g, g) + 1.5;
    e += q.bulbs.rgb * 0.05 * saturate(0.5 + 0.5 * dot(n, g / sqrt(r2))) * min(2.2, 8.0 / r2);
    way = normalize(w + float3(0, 0, 1e-4)); return e;
}
fragment half4 julesFragment(JulesIn in [[stage_in]], bool front [[front_facing]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]], constant JulesCity &u [[buffer(6)]], constant RoomU &rb [[buffer(7)]],
                             texture2d<half> color [[texture(0)]], texture2d<half> shape [[texture(1)]], depth2d<float> dark [[texture(2)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]], texturecube_array<half> probes2 [[texture(15)]]) {
    float3 v = f.eye.xyz - in.world; float dist = length(v); v /= dist;
    float3 ng = normalize(in.n); bool inside = front == (part.mirror != 0) && part.material < 2 ? false : part.material < 2;
    float3 base = in.c.rgb, n = ng; float rough = in.c.a, coat = 0, sheen = 0, open = in.open;
    uint m = part.material;                                                     // 0 waxed cotton, 1 denim, 2 skin, 3 its own colour, 4 an eye
    float2 tilt = 0; float2 q2 = in.uv * part.size.x, wide = fwidth(q2);
    if (m < 3) {
        base = float3(color.sample(julesCloth, in.uv).rgb) * part.dye.rgb; float3 s = float3(shape.sample(julesCloth, in.uv).rgb); rough = s.b;
        if (m == 2) { base *= in.c.rgb * (part.size.y > 0.5 ? 0.72 : 1.0); if (part.size.y < 0.5) rough = clamp(0.47 + (rough - 0.49) * 2.0, 0.27, 0.72); }          // cold wet hands. A face shines on the nose, the brow and the chin and hardly on the cheeks
        n = bend(ng, (s.rg * 2 - 1) * (m == 2 ? 1.15 : part.size.w > 0.5 ? 1.7 : 1.15), in.world, in.uv);
    } else if (m == 3 && any(in.uv > 0.001)) {                                    // tweed: a herringbone of two yarns, some threads of another colour
        float2 g = in.uv * 0.4 / 0.0011; float seen = smoothstep(1.4, 0.5, max(fwidth(g.x), fwidth(g.y))), zig = abs(fract(g.x / 10.0) - 0.5) * 10.0, k = fract((g.y + zig) / 4.0), y = smoothstep(0.15, 0.35, k) * smoothstep(0.85, 0.65, k);
        float2 c = floor(float2(g.x, g.y + zig)); float h = hash1(uint(int(c.x) * 73 + int(c.y) * 9277 + 400000)); base *= mix(1.0, (0.70 + 0.46 * y) * (0.78 + 0.44 * h) + (h > 0.97 ? 0.6 : 0.0), seen); n = normalize(n + seen * (y - 0.5) * 0.16 * normalize(cross(n, float3(0.3, 0.2, 0.9)))); rough = 0.92;
    } else if (m == 4) { base = float3(color.sample(julesCloth, (in.uv - 0.5) * part.size.x + 0.5).rgb); rough = 0.05; coat = 1; }
    if (m == 2) { float k = dot(n, v), g = dot(ng, v); if (k < 0.03) n = normalize(n + v * (0.03 - k)); if (g < 0.03) ng = normalize(ng + v * (0.03 - g)); }          // under the jaw the rounded direction points a little away from the eye: tipped to the edge of what is seen, never turned round into the lamp
    else if (dot(ng, v) < 0 && m != 4) { n = -n; ng = -ng; }
    float nv = max(saturate(dot(n, v)), 0.06), wet = 0, soak = 0.35 + 0.65 * q.info.y;
    if (m == 0) {
        wet = max(smoothstep(0.66, 0.40, rough), 0.45) * soak * (inside ? 0 : 1);                                       // nothing on it stays dry in this rain; the runs are wetter still
        float w = julesBeads(q2, q.info.x, max(wide.x, wide.y), wet, q.info.y, tilt);
        base *= mix(1.0, 0.62, wet) * mix(1.0, 0.86, w); rough = mix(rough, 0.50, wet * 0.5); coat = max(w, wet * smoothstep(0.60, 0.34, float(shape.sample(julesCloth, in.uv).b)) * 0.40); sheen = 0.12 * (1 - wet);
        if (part.size.w > 0.5) {          // a jacket of cloth: the shoulders dark with rain, single drops on it, no wax to shine
            base /= mix(1.0, 0.62, wet) * mix(1.0, 0.86, w); wet = smoothstep(0.60, 0.30, rough) * soak; rough = mix(max(rough, 0.66), 0.56, wet); w *= 0.8; base *= mix(1.0, 0.60, wet) * mix(1.0, 0.88, w); coat = w; sheen = 0.22 * (1 - wet);
        }
        if (inside) { base = float3(0.022, 0.021, 0.013); open *= 0.6; coat = 0; rough = 0.85; n = ng; }
    } else if (m == 1) { wet = smoothstep(0.68, 0.42, rough) * soak; base *= mix(1.0, 0.8, wet); rough = max(rough, 0.62); sheen = 0.35; if (inside) base *= 0.5; }
    else if (m == 3) { wet = 0.5 * soak; base *= 1 - 0.35 * wet; coat = any(in.uv > 0.001) ? 0.0 : 0.25 * wet; }
    float3 dn = fwidth(n), dg = fwidth(ng); float blur = min(0.18, 0.5 * dot(dn, dn) + 0.5 * dot(dg, dg)); rough = sqrt(sqrt(min(1.0, rough * rough * rough * rough + blur * 0.6)));     // what turns within one dot cannot glitter
    float slick = sqrt(sqrt((m == 0 || m == 1 ? mix(0.0200, 0.0010, saturate(any(tilt != 0) ? 1.0 : 0.0)) : 0.0010) + blur * 0.6));
    // broad light
    float3 soft = m == 2 ? normalize(mix(n, ng, 0.45)) : n, e = julesAir(in.world, n, u, air, q.at.z);
    if (m == 2) { float3 g = julesAir(in.world, soft, u, air, q.at.z); e = float3(g.r, mix(g.g, e.g, 0.5), mix(g.b, e.b, 0.8)); }
    float under = 0; if (q.hood[1].w < 0) { under = julesUnder(in.world, float3(0, 0, 1), q); e *= 1 - under * (0.30 + 0.35 * n.z); }          // what the umbrella keeps from the sky
    if (m == 2) { float d = smoothstep(0.1, 0.7, -ng.z) * (1 - open); e = mix(e, dot(e, float3(0.3, 0.6, 0.1)) * float3(1.05, 0.92, 0.80), d); }          // and what does come up there has been on cloth and skin before
    e *= open; if (m == 2) e *= 0.56 * mix(0.62, 1.0, open);        // the lamps are added to it below: light from one side is what gives a face its shape, and pale skin would go to white in the even light alone
    bool car = q.pixel.z > 0.5; float in_ = car ? julesCabin(in.world, n, q) : 1; e *= in_;
    if (m == 4) e *= 0.55;                                                      // an eye lies in the shade of its lids
    // the lamps are in that light already; here is what they lose behind an arm or the hood, and their glint
    float lit = julesShade(in.world, ng, q, dark); float3 less = 0, glint = 0, side = 0;
    float3 nc = coat > 0 && any(tilt != 0) ? bend(ng, clamp(-tilt * float2(1, -1), -0.92, 0.92) * -0.8, in.world, in.uv) : n; float ncv = max(saturate(dot(nc, v)), 0.06);
    for (int i = 0; i < 4; i++) {
        float4 L = q.lamp[i]; float3 l = L.xyz - in.world; float r2 = dot(l, l);
        if (r2 > 900) continue;
        l /= sqrt(r2);
        float3 h = normalize(l + v), E = julesLamp(L.w) * smoothstep(900.0, 500.0, r2) / (r2 + 1.0); float see = saturate(open * 1.7) * (i == 0 ? lit : 1.0); E *= 1 - 0.93 * julesUnder(in.world, l, q); if (car) E *= julesRoof(l) * min(1.0, in_ * 2.2);
        float nl = saturate(dot(n, l)), fr = pow(1 - saturate(dot(h, v)), 5.0), rim = pow(1 - nv, 3.0);
        if (m == 2) { float x = dot(soft, l); float3 w = saturate((float3(x) + float3(0.30, 0.13, 0.08)) / float3(1.30, 1.13, 1.08)); side += E * w * w * 0.32 * (i == 0 ? mix(0.12, 1.0, lit) : saturate(open * 1.5)); }          // red light goes round the edge of the shadow, as it does in skin
        else if (i == 0) less = E * saturate(dot(ng, l)) * 0.32 * (1 - lit);
        glint += E * see * nl * ((0.04 + 0.96 * fr) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F * 0.5 + sheen * rim * base * 1.6);
        if (coat > 0) { float cl = saturate(dot(nc, l)); glint += E * see * cl * coat * (0.022 + 0.978 * fr) * min(ggx(saturate(dot(nc, h)), ncv, cl + 1e-3, slick), 40.0) * M_PI_F * 0.5; }
    }
    float3 from; float3 bulbs = julesBulbs(in.world, m == 2 ? soft : n, m == 2 ? 0.05 : 0.0, m == 2, q, from) * open * (m == 4 ? 0.55 : 1.0);
    if (bulbs.r > 0.001) { float3 h = normalize(from + v); glint += bulbs * (0.04 + 0.96 * pow(1 - saturate(dot(h, v)), 5.0)) * ggx(saturate(dot(n, h)), nv, saturate(dot(n, from)) + 1e-3, max(rough, 0.42)) * M_PI_F * 0.35; }          // a wide light: a wide shine
    float3 c = base * (max(e - less, e * 0.28) + side * 0.56 + bulbs) + glint;
    if (m == 2) { float b = dot(c, float3(0.2126, 0.7152, 0.0722)); float o = max(b - 0.10, 0.0), d = 0.10 + o / (1 + o * 4.0); if (o > 0) { float3 own = pow(base, float3(1.8)) * float3(1.15, 0.96, 0.44); own /= max(dot(own, float3(0.2126, 0.7152, 0.0722)), 1e-3); c = d * mix(c / b, own, 0.55 * smoothstep(0.0, 0.22, o)); } }          // the brightest skin keeps its own colour: the eye gets used to a lamp, and film takes the colour out of whatever is bright
    if ((m == 2 || m == 4) && !car) { float b = dot(c, float3(0.2126, 0.7152, 0.0722)); c *= 1 + 2.4 * exp(-b / 0.014); }          // an eye that has got used to the night sees a face, a dark one too: what is nearly lost comes up, what is lit stays
    // the street itself, in the wet cloth: the sign, the windows, the sky
    float shut = saturate(open * 1.5) * (car ? 0.35 : 1.0); if (m == 2) shut *= open * (1 - 0.9 * smoothstep(0.0, 0.6, -ng.z)); /* under the chin their own chest is in front of the wet street */ c += julesAround(in.world, reflect(-v, n), rough, q, r, rb, probes, probes2) * envelope(float3(m == 2 ? 0.028 : 0.04), rough, nv) * shut * (m == 2 ? 0.7 : 1.0);
    if (coat > 0) { float fr = (0.022 + 0.978 * pow(1 - ncv, 5.0)) * coat; c = c * (1 - fr) + julesAround(in.world, reflect(-v, nc), slick, q, r, rb, probes, probes2) * fr * shut; }
    if (car) c += float3(1.0, 0.80, 0.58) * smoothstep(0.06, 0.12, q.near.w) * pow(1 - nv, 3.0) * 0.11 * open;          // looked at from outside with the light on in there: their edge stands out from the dark street
    if (car) c += base * float3(1.0, 0.93, 0.80) * q.near.w * open * (0.65 + 0.35 * n.z) + base * float3(1.0, 0.72, 0.48) * 0.035 * q.pixel.w * open * saturate(dot(n, normalize(julesTurn(float3(0, -0.8, -0.6), q.at.w))));          // the lit dials
    c += boltLight(in.world, n, f) * base;
    float3 l = 0; float t = torchLight(in.world + ng * 0.03, f, shadow, l);
    if (f.drive.x > 0.5) t /= 1 + 0.12 * t;           // in the beam of the headlamps the folds stay
    if (t > 0) { float3 h = normalize(l + v); float nl = saturate(dot(n, l)); c += TORCH * t * nl * (base + 0.04 * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F); }
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- hair
struct JulesHair { float4 position [[position]]; float3 p; float3 t; float across; float root; float open; float rnd; float faint; half3 glow; float clip [[clip_distance]] [1]; };
struct JulesHairIn { float4 position [[position]]; float3 p; float3 t; float across; float root; float open; float rnd; float faint; half3 glow; };
static float3 julesHairAt(JulesStrand s, float t, float rnd, constant JulesU &q) {
    float3 p = mix(float3(short3(s.a)), float3(short3(s.b)), q.info.z) / 60000.0;
    p.xy += (1 - q.info.z) * 0.0035 * t * t * float2(sin(q.info.x * 5.9 + rnd), sin(q.info.x * 11.8 + rnd * 1.7) * 0.7);          // the ends swing a little with each step
    return julesTurn(julesBone(0, float4(p + q.skull.xyz, 1), q), q.at.w) + q.at.xyz;
}
static float julesBell(float x, float b) { return exp(-x * x / (2 * b * b)) / (b * 2.5066); }
static float3 julesHairLight(float3 t, float3 l, float3 v, float3 tint, float rough) {      // after Marschner and Karis, as in Face.metal: off the surface, through, and back out
    float sl = clamp(dot(t, l), -1.0, 1.0), sv = clamp(dot(t, v), -1.0, 1.0), cd = cos(0.5 * abs(asin(sv) - asin(sl)));
    float3 lp = l - sl * t, vp = v - sv * t; float cp = dot(lp, vp) * rsqrt(dot(lp, lp) * dot(vp, vp) + 1e-5), ch = sqrt(saturate(0.5 + 0.5 * cp)), b = rough * rough;
    float fr = 0.0465 + 0.9535 * pow(1 - sqrt(saturate(0.5 + 0.5 * dot(l, v))), 5.0);
    float3 c = 0.38 * ch * fr * julesBell(sl + sv + 0.07, 0.62 * rough + 0.10);
    c += pow(tint, float3(0.5 / max(cd, 0.3))) * (1 - fr) * (1 - fr) * exp(-3.65 * cp - 3.98) * julesBell(sl + sv - 0.035, max(b * 0.5, 0.06)) * 0.5;
    c += pow(tint, float3(0.8 / max(cd, 0.3))) * fr * exp(17 * cp - 16.78) * julesBell(sl + sv - 0.14, max(b * 2, 0.1));
    return c * M_PI_F;
}
// what colour one hair is. Dark hair: each keeps its own share of it. hair.z: this share of the hairs is light and the others are dark, below 0 not asked for; hair.w: how alike they all are
static float3 julesHairColour(constant JulesPart &part, float rnd) {
    float own = 0.16 + 0.75 * rnd * rnd * rnd, even = part.hair.z < 0 ? 0.75 + 0.25 * rnd : 0.30 + 0.70 * fract(rnd * 31.7); float3 dye = part.dye.rgb * min(1.0, 0.72 / max(part.dye.r, 0.01));          // white hair gives back seven tenths of the light, not more than it gets
    if (part.hair.z < 0) return dye * mix(own, even, part.hair.w);
    return mix(float3(0.02, 0.012, 0.008) * own, dye * even, saturate((part.hair.z - fract(rnd * 57.31)) * 5.0 + 0.5));
}
static float julesHairOpen(constant JulesPart &part, float open) { return mix(open, sqrt(open), saturate(max(part.hair.z * 0.55, part.hair.w * 0.6))); }          // light finds its way between pale hairs
vertex JulesHair julesHairVertex(uint vid [[vertex_id]], uint iid [[instance_id]], constant Frame &f [[buffer(1)]], const device JulesStrand *s [[buffer(0)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]], depth2d<float> dark [[texture(2)]]) {
    JulesHair o; uint k = part.points, n = vid / (2 * k), j = (vid / 2) % k, a = iid * 16 + n, i = part.first + a * k + j; o.across = (vid & 1) ? 1 : -1; float along = float(j) / float(k - 1);
    float rnd = hash1(a + 17), fly = rnd * 6.283; o.rnd = rnd;
    float3 p = julesHairAt(s[i], along, fly, q), up = julesHairAt(s[j + 1 < k ? i + 1 : i], min(1.0, along + 1.0 / float(k - 1)), fly, q), dn = julesHairAt(s[j > 0 ? i - 1 : i], max(0.0, along - 1.0 / float(k - 1)), fly, q);
    float3 t = normalize(up - dn + 1e-9); o.t = t; float4 sh = max(float4(char4(s[i].sh)) / 127.0, -1.0); o.open = julesHairOpen(part, saturate(sh.x)); o.root = mix(part.material == 9 ? 0.35 : 0.55, 1.0, smoothstep(0.0, 0.4, along));
    float3 w = f.eye.xyz - p; float far = length(w), r = mix(part.hair.x, part.hair.y, along) * q.skull.w * (0.75 + 0.5 * rnd), least = 0.5 * q.pixel.x * far * (part.mirror ? 2.2 : 1.0); o.faint = min(1.0, r / least);
    float lit = julesShade(p, w / far * 0.5, q, dark); p += normalize(cross(t, w)) * o.across * max(r, least); o.p = p;
    // the lamps, once for each point and side of a hair and not for each dot of it
    float3 v = normalize(f.eye.xyz - p), e = normalize(cross(t, v)), nn = normalize(cross(e, t) + e * o.across * 0.8), c = 0; if (dot(nn, v) < 0) nn = -nn;
    float3 tint = julesHairColour(part, rnd);
    for (int m = 0; m < 4; m++) {
        float4 L = q.lamp[m]; float3 l = L.xyz - p; float r2 = dot(l, l), E_ = 1; if (r2 > 900) continue;
        l /= sqrt(r2); float3 h = julesTurn(l, -q.at.w); h = q.bone[0][0].xyz * h.x + q.bone[0][1].xyz * h.y + q.bone[0][2].xyz * h.z;       // the light in the head's own frame
        if (q.pixel.z > 0.5) E_ = julesRoof(l);
        float see = saturate(sh.x + dot(sh.yzw, h)) * (m == 0 ? mix(0.2, 1.0, lit) : 1.0); float3 E = julesLamp(L.w) * smoothstep(900.0, 500.0, r2) / (r2 + 1.0);
        c += E * E_ * see * o.root * (julesHairLight(t, l, v, tint, 0.22) * 0.60 + tint * 0.10 * saturate(0.45 + 0.55 * dot(nn, l)));
    }
    float3 from; float3 bulbs = julesBulbs(p, nn, 0.4, false, q, from); if (bulbs.r > 0.001) c += bulbs * o.open * o.root * (tint * 0.8 + 0.003 + julesHairLight(t, from, v, tint, 0.45) * 0.12);
    o.glow = half3(min(c, 60.0));
    o.position = (part.mirror ? f.mirrorProj : f.viewProj) * float4(p, 1); o.clip[0] = part.mirror ? p.z - f.fwd.w : 1;
    return o;
}
vertex float4 julesHairDark(uint vid [[vertex_id]], uint iid [[instance_id]], constant float4x4 &m [[buffer(2)]], const device JulesStrand *s [[buffer(0)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]]) {
    uint k = part.points, n = vid / (2 * k), j = (vid / 2) % k, a = iid * 16 + n; float3 p = julesHairAt(s[part.first + a * k + j], float(j) / float(k - 1), hash1(a + 17) * 6.283, q); p += float3((vid & 1) ? 0.0006 : -0.0006, (vid & 1) ? 0.0004 : -0.0004, 0); return m * float4(p, 1);
}
struct JulesHairPixel { half4 c [[color(0)]]; uint mask [[sample_mask]]; };
fragment JulesHairPixel julesHairFragment(JulesHairIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]], constant JulesCity &u [[buffer(6)]], depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]]) {
    float3 v = normalize(f.eye.xyz - in.p), t = normalize(in.t), a = normalize(cross(t, v)), n = normalize(cross(a, t) + a * in.across * 0.8); if (dot(n, v) < 0) n = -n;
    float3 tint = julesHairColour(part, in.rnd), c = julesAir(in.p, n, u, air, q.at.z) * (q.pixel.z > 0.5 ? julesCabin(in.p, n, q) : 1.0) * in.open * (tint * 0.9 + 0.003) * in.root + float3(in.glow);
    if (q.pixel.z > 0.5 && q.near.w > 0.06) {          // the same edge as on the skin: round the outline of the whole head, more on top
        float3 mid = julesTurn(julesBone(0, float4(q.skull.xyz, 1), q), q.at.w) + q.at.xyz, out_ = normalize(in.p - mid); float edge = 1 - abs(dot(out_, v));
        c += (tint * 1.6 + 0.05) * float3(1.0, 0.76, 0.52) * smoothstep(0.06, 0.12, q.near.w) * 0.95 * edge * edge * (0.35 + 0.65 * in.open) * saturate(0.55 + 0.45 * out_.z);
    }
    float3 l = 0; float to = torchLight(in.p, f, shadow, l); if (to > 0) c += TORCH * to * (tint + julesHairLight(t, l, v, tint, 0.30) * 0.5) * in.root;
    JulesHairPixel o; o.c = half4(half3(fog(c, in.p, r, f)), 1);
    int all = part.mirror ? 2 : int(q.pixel.y); uint k = uint(clamp(in.faint * float(all) + fract(in.rnd * 7.31) - 0.001, 0.0, float(all))), s = uint(in.rnd * 97) % uint(all), m = (1u << k) - 1, full = (1u << all) - 1;
    o.mask = k >= uint(all) ? full : ((m << s) | (m >> (uint(all) - s))) & full;
    return o;
}

// ---------------------------------------------------------------- water leaving the hem
struct JulesDrip { float4 position [[position]]; float3 p; float2 st; float on [[flat]]; };
vertex JulesDrip julesDripVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device JulesPoint *v [[buffer(0)]], constant Frame &f [[buffer(1)]], const device uint *which [[buffer(3)]], const device JulesLook *look [[buffer(7)]], constant JulesU &q [[buffer(4)]], constant JulesPart &part [[buffer(5)]]) {
    JulesDrip o; uint at = iid / 3, again = iid % 3; float every = mix(0.9, 3.4, hash1(iid * 31 + 5)), t = q.info.x / every + hash1(iid * 17 + 3), k = fract(t) * every, r0 = hash1(uint(int(t)) * 57 + iid); again = 0;
    float3 p, n; julesClothAt(which[at], part.points, q, v, look, p, n);
    float hang = 0.45, fall = k - hang;                                         // it gathers, hangs, and goes
    float s = fall < 0 ? smoothstep(0.0, hang, k) : 1.0, down = fall > 0 ? 4.9 * fall * fall : 0; p.z -= 0.004 * s + down; if (fall > 0) p.xy -= q.going.xy * fall * 0.7;
    p.xy += (float2(hash1(iid * 7 + 1), hash1(iid * 7 + 2)) - 0.5) * 0.02;
    o.on = p.z > q.at.z + 0.004 && r0 < 0.75 * q.info.y ? 1 : 0;
    float3 w = f.eye.xyz - p; float far = length(w), wide = max(0.0016 * s, 0.6 * q.pixel.x * far), tall = max(0.0022 * s + (fall > 0 ? 9.8 * fall * 0.006 : 0), wide); float2 c = float2((vid & 1) ? 1.0 : -1.0, (vid & 2) ? 1.0 : -1.0);
    float3 x = normalize(cross(float3(0, 0, 1), w)); p += x * c.x * wide + float3(0, 0, c.y * tall); o.p = p; o.st = c; o.on *= min(1.0, 0.0016 * s / wide + 0.25);
    o.position = f.viewProj * float4(p, 1); if (o.on <= 0) o.position = float4(2, 2, 2, 1);
    return o;
}
fragment half4 julesDripFragment(JulesDrip in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant JulesU &q [[buffer(4)]], constant JulesCity &u [[buffer(6)]], constant RoomU &rb [[buffer(7)]], texturecube_array<half> probes [[texture(9)]], texturecube_array<half> probes2 [[texture(15)]]) {
    float d = dot(in.st, in.st); if (d > 1) discard_fragment();
    float3 v = normalize(f.eye.xyz - in.p), x = normalize(cross(float3(0, 0, 1), v)), n = normalize(x * in.st.x + float3(0, 0, in.st.y) + v * sqrt(1 - d));
    float3 c = julesAround(in.p, refract(-v, n, 0.75), 0.05, q, r, rb, probes, probes2) * 0.8 + julesAround(in.p, reflect(-v, n), 0.05, q, r, rb, probes, probes2) * (0.03 + 0.97 * pow(1 - saturate(dot(n, v)), 5.0));
    for (int i = 0; i < 2; i++) { float4 L = q.lamp[i]; float3 l = L.xyz - in.p; float r2 = dot(l, l); l /= sqrt(r2); c += julesLamp(L.w) / (r2 + 1.0) * pow(saturate(dot(n, normalize(l + v))), 90.0) * 1.5; }
    float a = in.on * 0.8; return half4(half3(fog(c, in.p, r, f)) * half(a), half(a));
}
