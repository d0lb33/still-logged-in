#include "Room.h"
#include "../people_export/Skin.h"

// A person near enough to talk to. The small mesh is bent by the shapes, the drawn one is made from it with fixed weights,
// light is gathered on the skin's own picture and spread there the way blood and fat spread it, and every pass reads the same bent points.
// All of it happens in the person's own space: metres, z up, the face looking along -y, the middle between the eyes at the origin.
struct FaceU {
    float4x4 mvp;
    float4x4 lampM[2];       // to each shadow picture
    float4 eye;              // where we look from, w = seconds
    float4 lampAt[4];        // xyz, w = how big the lamp is
    float4 lampColor[4];     // what a white wall facing it at one metre would send back, w = its shadow picture, or -1
    float4 depth[2];         // near, far of each shadow picture, how wide a metre at one metre is in it
    float4 back[3];          // from here to the head at rest: rows
    float4 out[3];           // from here to the world: rows, w = place
    float4 ball[2];          // the eyes' middles as they are now, w = radius
    float4 gaze[6];          // eye's own space to here: three columns for each
    float4 iris;             // ball, iris, pupil in the picture, pupil now
    float4 fold;             // brow, frown, eye, mouth
    float4 info;             // wet, spread (0 none, 1 by curvature, 2 on the skin's picture), lamps, -
    float4 lens[2];          // middles of the glasses, w = reach
    float4 lensUp;           // which way they face, w = strength in dioptres
    float4 probe;            // which reflection of the first block, of the second, how much of the second, 1 when there are any
    float4 inside;           // light on the car's lining, w = 1 when a car is round us
    float4 sheer;            // where the picture of gathered light is cut: the face's part of its height, how much of the picture is in use
};
struct Stencil { ushort i; packed_half3 w; };
struct Delta { packed_short3 d; ushort s; };
struct Grab { float4 at; float4 out; float4 pull; };                        // where a finger holds the skin, w = how far round it moves; which way out is; how far it is pulled
struct Rig { float4 turn; float4 pivot; float4 shift; float4 ball[2]; float4 ahead[2]; Grab grab[2]; };                    // a quaternion, where the neck bends, where the head has gone
struct Posed { float4 p; float4 n; float4 t; };                             // w: how much the skin is stretched; light inside the mouth; -
struct Fixed { packed_float2 uv; half sh[9]; packed_uchar4 more; packed_char2 hand; };
static float3 spin(float4 q, float3 v) { return v + 2 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
static float3 rows(constant float4 *m, float3 d) { return float3(dot(m[0].xyz, d), dot(m[1].xyz, d), dot(m[2].xyz, d)); }

// ---------------------------------------------------------------- shapes, neck, fine mesh
// How far a point lies outside the eye: the ball, and the bulge of the clear skin on its front (people/eye.py, shapes).
static float eyeGap(float3 d, float3 ahead, float R, thread float3 &up) {
    float3 e = d - ahead * (sqrt(R * R - 3.6e-5) - 0.004984); float a = length(d), b = length(e);
    if (b - 0.0078 < a - R) { up = e / max(b, 1e-6); return b - 0.0078; }
    up = d / max(a, 1e-6); return a - R;
}
kernel void faceBend(uint i [[thread_position_in_grid]], const device float4 *rest [[buffer(0)]], const device uint *first [[buffer(1)]], const device Delta *d [[buffer(2)]],
                     constant float *w [[buffer(3)]], constant Rig &r [[buffer(4)]], device float4 *out [[buffer(5)]]) {
    float3 p = rest[i].xyz;
    for (uint k = first[i]; k < first[i + 1]; k++) { float a = w[d[k].s]; if (a != 0) p += a * (0.05 / 32767.0) * float3(short3(d[k].d)); }
    // skin under a finger goes with it, and less and less of what is round it; what lies behind it, teeth and bone, stays
    for (int k = 0; k < 2; k++) if (r.grab[k].at.w > 0) {
        float3 d = rest[i].xyz - r.grab[k].at.xyz; float in = min(dot(d, r.grab[k].out.xyz), 0.0);
        float f = saturate(1 - (dot(d, d) + in * in * 3) / (r.grab[k].at.w * r.grab[k].at.w));
        p += r.grab[k].pull.xyz * f * f * saturate(rest[i].w * 1.5);
    }
    // a lid runs over the eye, not through it: no deeper than it lies on the open eye, wherever the eye looks
    for (int k = 0; k < 2; k++) if (r.ball[k].w > 0 && distance(rest[i].xyz, r.ball[k].xyz) < 0.028) {
        float3 up; float open = eyeGap(rest[i].xyz - r.ball[k].xyz, normalize(float3(k == 0 ? 0.035 : -0.035, -1, 0)), r.ball[k].w, up), now = eyeGap(p - r.ball[k].xyz, r.ahead[k].xyz, r.ball[k].w, up);
        p += up * max(min(open, 0.0005) - now, 0.0);
    }
    float h = rest[i].w;
    float4 q = normalize(mix(float4(0, 0, 0, 1), r.turn, h));
    out[i] = float4(r.pivot.xyz + spin(q, p - r.pivot.xyz) + r.shift.xyz * h, 1);
}
kernel void faceFine(uint i [[thread_position_in_grid]], const device uint *first [[buffer(0)]], const device Stencil *s [[buffer(1)]], const device float4 *c [[buffer(2)]], device Posed *out [[buffer(3)]]) {
    uint a = first[i], b = first[i + 1];
    float3 o = c[s[a].i].xyz, p = 0, u = 0, v = 0;                          // counted from a neighbour, so that short numbers are enough
    for (uint k = a; k < b; k++) { float3 q = c[s[k].i].xyz - o, w = float3(half3(s[k].w)); p += q * w.x; u += q * w.y; v += q * w.z; }
    float3 n = -cross(u, v) * 1e6;                                          // weights are per millimetre
    float area = length(n);
    float3 up = n / max(area, 1e-6);
    out[i].p = float4(p + o, clamp(area, 0.25, 4.0));
    out[i].n = float4(up, 1);
    out[i].t = float4(normalize(u - up * dot(u, up) + 1e-9), 0);
}
// How much of the world the inside of the mouth sees: the ring of the lips as a window (Lambert's sum along its edge).
kernel void faceMouth(uint i [[thread_position_in_grid]], device Posed *v [[buffer(0)]], constant uint &from [[buffer(1)]], const device uint *lips [[buffer(2)]]) {
    float3 p = v[from + i].p.xyz, n = v[from + i].n.xyz, r[8], f = 0, mid = 0;
    for (int k = 0; k < 8; k++) { r[k] = v[lips[k]].p.xyz; mid += r[k] / 8; }
    float3 toward = normalize(mid - p + float3(0, -0.002, 0));
    for (int k = 0; k < 8; k++) r[k] = normalize(r[k] - p);
    for (int k = 0; k < 8; k++) { float3 a = r[k], b = r[(k + 1) % 8], x = cross(a, b); f += x / max(length(x), 1e-5) * acos(clamp(dot(a, b), -1.0, 1.0)); }
    f /= 2 * M_PI_F;
    if (dot(f, toward) < 0) f = -f;
    v[from + i].n.w = saturate(max(dot(f, n), 0.0) + length(f) * 0.12);
}
// How far each point of the eye is from the upper lid and from the lower one.
kernel void faceLids(uint i [[thread_position_in_grid]], const device float4 *ball [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device Posed *v [[buffer(2)]], const device uint *lids [[buffer(3)]], constant uint &half_ [[buffer(4)]], device packed_float2 *out [[buffer(5)]]) {
    uint k = i / half_;
    float3 l = ball[i].xyz, p = f.ball[k].xyz + f.gaze[k * 3].xyz * l.x + f.gaze[k * 3 + 1].xyz * l.y + f.gaze[k * 3 + 2].xyz * l.z;
    float2 d = 1;
    for (int s = 0; s < 2; s++) for (int j = 0; j < 47; j++) {
        float3 a = v[lids[(k * 2 + s) * 48 + j]].p.xyz, b = v[lids[(k * 2 + s) * 48 + j + 1]].p.xyz, e = b - a, g = p - a;
        d[s] = min(d[s], length(g - e * saturate(dot(g, e) / max(dot(e, e), 1e-10))));
    }
    out[i] = d;
}

// ---------------------------------------------------------------- light from all round, as nine numbers a colour
struct Lobe { float4 way; float4 color; };                                  // w = how broad; w = 1 when it has to come in through the glass
struct AirU { Lobe lobe[8]; float4 flat_; float4 count; float4 grid; float4 at; };     // even light; lobes, -, city or not, how strong; where the grid starts; the head in the world, w = ground
static void basis9(float3 d, thread float *y) {
    y[0] = 0.282095; y[1] = 0.488603 * d.y; y[2] = 0.488603 * d.z; y[3] = 0.488603 * d.x;
    y[4] = 1.092548 * d.x * d.y; y[5] = 1.092548 * d.y * d.z; y[6] = 0.315392 * (3 * d.z * d.z - 1); y[7] = 1.092548 * d.x * d.z; y[8] = 0.546274 * (d.x * d.x - d.y * d.y);
}
static float3 cityAir(float3 p, float3 n, constant AirU &u, texture2d_array<half> air) {      // City.metal's airAt
    float2 uv = (p.xy - u.grid.xy) * u.grid.zw;
    float up = saturate((p.z - u.at.w - 0.7) / 1.9);
    float3 k = n * n, c = 0;
    int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    for (int i = 0; i < 3; i++) c += k[i] * mix(float3(air.sample(smooth, uv, side[i], level(0)).rgb), float3(air.sample(smooth, uv, 6 + side[i], level(0)).rgb), up);
    return c;
}
kernel void faceAir(uint id [[thread_position_in_grid]], constant AirU &u [[buffer(0)]], constant FaceU &f [[buffer(28)]], device float4 *sh [[buffer(2)]], texture2d_array<half> air [[texture(0)]], texturecube<half> cabin [[texture(1)]]) {
    float3 c[9]; float y[9];
    for (int k = 0; k < 9; k++) c[k] = 0;
    const int N = 96;
    for (int i = 0; i < N; i++) {
        float z = 1 - 2 * (i + 0.5) / N, r = sqrt(1 - z * z), a = i * 2.399963;
        float3 d = float3(cos(a) * r, sin(a) * r, z), L = u.flat_.rgb;
        if (u.count.z > 0.5) L += cityAir(u.at.xyz, rows(f.out, d), u, air) * u.count.w;
        if (f.inside.w > 0.5) { float4 o = float4(cabin.sample(smooth, d, level(2))); L = L * o.a + o.rgb * f.inside.rgb; }
        basis9(rows(f.back, d), y);
        for (int k = 0; k < 9; k++) c[k] += L * y[k] * (4 * M_PI_F / N);
    }
    for (int j = 0; j < int(u.count.x); j++) {
        basis9(rows(f.back, u.lobe[j].way.xyz), y);
        float b = u.lobe[j].way.w; float3 L = u.lobe[j].color.rgb;
        if (f.inside.w > 0.5 && u.lobe[j].color.w > 0.5) L *= float(cabin.sample(smooth, u.lobe[j].way.xyz, level(2.5)).a) * 0.85;
        for (int k = 0; k < 9; k++) c[k] += L * M_PI_F * y[k] * (k == 0 ? 1.0 : k < 4 ? mix(1.0, 0.8, b) : mix(1.0, 0.45, b));
    }
    for (int k = 0; k < 9; k++) sh[k] = float4(c[k], 0);
}
static float3 shine(const device float4 *sh, float3 d) {                     // the light coming from one way, very soft
    float y[9]; basis9(d, y);
    float3 c = 0;
    for (int k = 0; k < 9; k++) c += sh[k].rgb * y[k] * (k == 0 ? 1.0 : k < 4 ? 0.85 : 0.55);
    return max(c, 0.0);
}

// ---------------------------------------------------------------- shadows
struct Dark { float4 position [[position]]; };
vertex Dark faceDark(uint i [[vertex_id]], const device Posed *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]]) { return { m * float4(v[i].p.xyz, 1) }; }
struct Stiff { packed_float3 p; char4 n; half2 t; };
struct Place { float4x4 m; };
vertex Dark faceDarkStiff(uint i [[vertex_id]], const device Stiff *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant Place &s [[buffer(2)]]) { return { m * (s.m * float4(float3(v[i].p), 1)) }; }
vertex Dark faceDarkCar(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant Node &node [[buffer(3)]]) { return { m * (node.m * float4(float3(v[i].p), 1)) }; }

static float2 disc(int i, int n, float turn) { float r = sqrt((i + 0.5) / n), a = i * 2.399963 + turn; return float2(cos(a), sin(a)) * r; }
constexpr sampler plainly(filter::nearest, address::clamp_to_edge);
/// What stands well away from the head, as the back seat or the frame of a window does, in the light of another car's lamps: the edge of its shadow is as wide as a hand, far more than the search below reaches.
/// It is worked out once for each picture, small, as it falls on the middle of the head; a dot of the skin looks into it once. depth.w: 1 such a lamp, 2 such a lamp without this.
constant float apart = 0.2;
static float middle(constant FaceU &f, int k) { return f.depth[k].y - 0.35; }          // from the lamp to the middle of the head: FaceModel.beam
kernel void faceAway(uint3 id [[thread_position_in_grid]], constant FaceU &f [[buffer(28)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half, access::write> away [[texture(0)]]) {
    int k = id.z; if (f.depth[k].w != 1) return;
    float2 uv = (float2(id.xy) + 0.5) / away.get_width(); float near = f.depth[k].x, far = f.depth[k].y, w = middle(f, k), size = f.lampAt[k].w, wide = f.depth[k].z / w;
    float reach = min(0.3, 0.5 * size * 1.5 / max(w - 1.5, 0.5) * wide), sum = 0, hits = 0, lit = 1;
    for (int i = 0; i < 16; i++) {
        float z = dark.sample(plainly, uv + disc(i, 16, 0) * reach, k, level(0)), b = near * far / (far - z * (far - near));
        if (b < w - apart) { sum += b; hits += 1; }
    }
    if (hits > 0) {
        float b = sum / hits, soft = clamp(0.5 * size * (w - b) / b * wide, 0.02 * wide, 0.3), z = (far - near * far / max(w - apart, near)) / (far - near); lit = 0;
        for (int i = 0; i < 40; i++) lit += dark.sample_compare(shade, uv + disc(i, 40, 0) * soft, k, z, level(0)) / 40;
    }
    away.write(half4(half(lit)), id.xy, id.z);
}
/// How much of a lamp's light comes through the hair to the skin: the flatter it falls, the more hair it has to cross. all: sheer.w, else as if from above.
static float hairOver(float under, float nl, constant FaceU &f) { float t = 1 - 0.8 * under; return f.sheer.w > 0.5 ? pow(t, 1 / clamp(nl, 0.12, 1.0)) : t; }
struct Shade { float lit; float deep; };                                    // how much arrives, and how much flesh it had to cross, in metres
static Shade lampShade(int k, float3 p, float3 n, float3 l, constant FaceU &f, depth2d_array<float> dark, texture2d_array<half> away, float turn, int taps, float lift) {
    float4 q = f.lampM[k] * float4(p + n * lift, 1);
    float2 uv = q.xy / q.w * float2(0.5, -0.5) + 0.5;
    float near = f.depth[k].x, far = f.depth[k].y, w = q.w, size = f.lampAt[k].w;
    float texel = 1.0 / dark.get_width(), wide = f.depth[k].z / w;           // a metre across, in the picture
    bool beam = f.depth[k].w == 1; float open = beam ? float(away.sample(smooth, uv, k, level(0)).r) : 1, off = middle(f, k) - apart;
    if (any(uv < 0.002) || any(uv > 0.998)) return { open, 0 };          // beside the picture its rim goes on
    // who stands in the way, and how far off
    float reach = clamp(size * 0.03 / w * wide, 2.0 * texel, 14 * texel), sum = 0, hits = 0;
    int look = max(4, taps / 2);
    for (int i = 0; i < look; i++) {
        float z = dark.sample(plainly, uv + disc(i, look, turn) * reach, k), b = near * far / (far - z * (far - near));
        if (b < w - 0.0006 && !(beam && b < off)) { sum += b; hits += 1; }
    }
    Shade o = { 1, 0 };
    if (hits > 0 && open > 0.004) {
        float b = sum / hits, soft = clamp(0.5 * size * (w - b) / b * wide, 0.9 * texel, 26 * texel), lit = 0;
        float bias = 0.0005 + 0.15 * soft / wide * (1 - saturate(dot(n, l)));
        float z = (far - near * far / max(w - bias, near)) / (far - near);
        turn *= saturate(soft / texel / 3 - 0.5);                             // a narrow edge needs no scattering, and shows it
        for (int i = 0; i < taps; i++) lit += dark.sample_compare(shade, uv + disc(i, taps, turn) * soft, k, z);
        if (open < 0.99) { z = (far - near * far / max(off, near)) / (far - near); for (int i = 0; i < taps; i++) lit += 1 - dark.sample_compare(shade, uv + disc(i, taps, turn) * soft, k, z); }       // what stands far off is counted below
        o.lit = lit / taps;
    }
    o.lit *= open;
    float4 g = f.lampM[k] * float4(p - n * 0.0004, 1);
    float z = dark.sample(plainly, g.xy / g.w * float2(0.5, -0.5) + 0.5, k);
    o.deep = max(0.0, g.w - near * far / (far - z * (far - near)));
    return o;
}
static float noiseAt(float2 p) { return fract(52.9829189 * fract(dot(p, float2(0.06711056, 0.00583715)))) * 6.2832; }
struct Ray { float3 l; float3 c; float size; int m; };                      // toward the lamp, what arrives, how big it looks, its shadow picture
static Ray lampAt(int k, float3 p, constant FaceU &f) { float3 l = f.lampAt[k].xyz - p; float r2 = dot(l, l), r = sqrt(r2); return { l / r, f.lampColor[k].rgb / r2, f.lampAt[k].w / r, int(f.lampColor[k].w) }; }

// ---------------------------------------------------------------- what stands round the head, seen sharply
struct Around { constant FaceU &f; constant RoomU &ra; constant RoomU &rb; texturecube_array<half> a, b; texturecube<half> cabin; const device float4 *sh; };
static float3 surround(float3 p, float3 d, float rough, Around s) {
    constant FaceU &f = s.f;
    float3 low = shine(s.sh, rows(f.back, d)), c = low;
    if (f.probe.w > 0.5) {
        float3 w = rows(f.out, p) + float3(f.out[0].w, f.out[1].w, f.out[2].w), g = rows(f.out, d);
        c = reflection(w, g, uint(f.probe.x), rough, s.ra, s.a);
        if (f.probe.z > 0.01) c = mix(c, reflection(w, g, uint(f.probe.y), rough, s.rb, s.b), f.probe.z);
    }
    if (f.inside.w > 0.5) { float4 o = float4(s.cabin.sample(smooth, d, level(0.5 + rough * 4))); c = c * o.a * float3(0.8, 0.87, 0.84) + o.rgb * f.inside.rgb + low * 0.15 * (1 - o.a); }
    return c;
}
// Looking through a weak lens moves what is behind it a little, most near the rim.
static float4 through(float3 p, constant FaceU &f) {
    if (f.lensUp.w != 0) for (int k = 0; k < 2; k++) {
        float3 c = f.lens[k].xyz, n = f.lensUp.xyz, d = p - f.eye.xyz;
        float s = dot(d, n), t = dot(c - f.eye.xyz, n) / (abs(s) < 1e-6 ? 1e-6 : s);
        if (t <= 0 || t >= 1) continue;
        float3 h = f.eye.xyz + d * t - c;
        p += h * f.lensUp.w * (1 - t) * length(d) * smoothstep(f.lens[k].w, f.lens[k].w - 0.003, length(h));
    }
    return f.mvp * float4(p, 1);
}

// ---------------------------------------------------------------- skin
struct SkinOut { float4 position [[position]]; float3 p; float3 n; float3 t; float2 uv; float3 soft; float4 more; float pull; float under; };       // thin, wet, hidden, open; how much hair lies right over it
static SkinOut skinPoint(uint i, const device Posed *v, const device Fixed *x, const device float4 *sh) {
    SkinOut o;
    o.p = v[i].p.xyz; o.n = v[i].n.xyz; o.t = v[i].t.xyz; o.pull = v[i].p.w;
    o.uv = x[i].uv; o.under = float(x[i].hand[0]) / 127.0;
    o.more = float4(uchar4(x[i].more)) / 255.0;
    float3 e = 0;
    for (int k = 0; k < 9; k++) e += sh[k].rgb * float(x[i].sh[k]);
    o.soft = max(e, 0.0);
    return o;
}
vertex SkinOut faceSkinVertex(uint i [[vertex_id]], const device Posed *v [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device Fixed *x [[buffer(2)]], const device float4 *sh [[buffer(3)]]) {
    SkinOut o = skinPoint(i, v, x, sh);
    o.position = through(o.p, f);
    return o;
}
// The same skin laid flat, face above and neck below, to gather light on.
vertex SkinOut faceSkinFlat(uint i [[vertex_id]], const device Posed *v [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device Fixed *x [[buffer(2)]], const device float4 *sh [[buffer(3)]]) {
    SkinOut o = skinPoint(i, v, x, sh);
    float2 s = o.uv; float cut = f.sheer.x;
    s.y = x[i].hand[1] ? cut + s.y * (1 - cut) : s.y * cut;
    o.position = float4(s.x * 2 - 1, 1 - s.y * 2, 0.5, 1);                  // the viewport makes it smaller
    return o;
}
fragment half4 faceSkinGather(SkinOut in [[stage_in]], constant FaceU &f [[buffer(28)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]]) {
    float3 n = normalize(in.n), e = in.soft;
    float turn = noiseAt(in.position.xy);
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); float nl = dot(n, q.l);
        Shade a = { in.more.w, 0.03 };
        if (q.m >= 0 && (nl > -0.02 || in.more.x > 0.02)) a = lampShade(q.m, in.p, n, q.l, f, dark, away, turn, 6, 0.0006);
        a.lit *= hairOver(in.under, nl, f);
        e += q.c * (saturate(nl) * a.lit + in.more.x * saturate(0.35 - nl) * skinThrough(a.deep) * 0.8);
    }
    return half4(half3(e), 1);
}
fragment half4 faceSkinMetric(SkinOut in [[stage_in]]) { return half4(half(length(dfdx(in.p)) * 1000), half(length(dfdy(in.p)) * 1000), 0, 1); }    // millimetres in a texel
// Spread along one direction, each colour as far as it travels: red 2 mm and more, green half, blue hardly.
fragment half4 faceSkinSpread(Full in [[stage_in]], texture2d<half> src [[texture(0)]], texture2d<half> metric [[texture(1)]], constant float4 &way [[buffer(0)]]) {        // way: direction, -, how much of the picture is in use
    float2 px = 1.0 / float2(src.get_width(), src.get_height()), here = in.uv * way.w;
    half4 mid = src.sample(smooth, here);
    if (mid.a < 0.004h) return half4(0);
    float2 m = float2(metric.sample(smooth, in.uv).rg);
    float mm = max(way.x > 0.5 ? m.x : m.y, 0.05) / way.w;
    float3 k0 = float3(1.42, 1.20, 1.10) * 0.24, sum = k0 * float3(mid.rgb), all = k0 * float(mid.a);       // colours are already weighed by a
    for (int i = 1; i <= 7; i++) {
        float r = (i - 0.35) * 0.657 * (0.45 + 0.55 * i / 7.0);
        float3 k = (exp(-r * r / (2 * float3(0.36, 0.055, 0.020))) + exp(-r * r / (2 * float3(3.6, 0.55, 0.16))) * float3(0.42, 0.20, 0.10)) * 0.657 * (0.45 + 1.1 * i / 7.0);
        float2 o = way.xy * px * r / mm;
        half4 a = src.sample(smooth, min(here + o, way.w - 0.5 * px)), b = src.sample(smooth, here - o);
        sum += k * (float3(a.rgb) + float3(b.rgb)); all += k * (float(a.a) + float(b.a));
    }
    return half4(half3(sum / max(all, 1e-4) * float(mid.a)), mid.a);
}
static float3 bent(float3 n, float3 t, float2 s) { return normalize(n - t * s.x - cross(t, n) * s.y); }          // s: how steep, along the skin's two directions
static float2 steep(float2 xy) { xy = xy * 2 - 1; return xy / sqrt(max(1 - dot(xy, xy), 0.08)); }
fragment half4 faceSkinFragment(SkinOut in [[stage_in]], constant FaceU &f [[buffer(28)]], const device float4 *sh [[buffer(3)]], constant uint &neck [[buffer(4)]],
                            texture2d<half> color [[texture(0)]], texture2d<half> shape [[texture(1)]], texture2d<half> gathered [[texture(2)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]], texture2d<half> folds0 [[texture(4)]], texture2d<half> folds1 [[texture(5)]]) {
    float3 v = normalize(f.eye.xyz - in.p), ng = normalize(in.n), t = normalize(in.t - ng * dot(ng, in.t));
    half4 s = shape.sample(tiled, in.uv);
    float3 base = float3(color.sample(tiled, in.uv).rgb);
    float2 g = steep(float2(s.rg)) * 1.25 * clamp(1 - 0.55 * (in.pull - 1), 0.35, 1.9);     // pulled skin goes smooth, pushed skin gathers
    if (!neck && any(f.fold > 0.003)) {
        float4 a = (float4(folds0.sample(tiled, in.uv)) - 0.5) * 2.5, b = (float4(folds1.sample(tiled, in.uv)) - 0.5) * 2.5;
        g += a.xy * f.fold.x + a.zw * f.fold.y + b.xy * f.fold.z + b.zw * f.fold.w;
    }
    float3 n = bent(ng, t, g);
    if (dot(ng, v) < 0) { ng = -ng; n = -n; }                               // the back of a lid
    float wet = in.more.y, damp = f.info.x, rough = mix(clamp(float(s.b), 0.10, 1.0), 0.14, wet * 0.8), film = 0.12 + damp + 0.5 * wet, turn = noiseAt(in.position.xy);
    float3 nc = n; float nv = saturate(dot(n, v)) + 0.02, cv = saturate(dot(nc, v)) + 0.02;
    float3 crisp = in.soft, flat_ = in.soft, gloss = 0, glow = 0, blood = 0;
    float3 lean = float3(sh[3].g, sh[1].g, sh[2].g) * 0.977 / max(sh[0].g * 0.282095, 1e-5);
    crisp *= clamp(1 + dot(rows(f.back, n - ng), lean) * 0.7, 0.3, 1.8);
    float scalp = saturate(in.under * 2.5); rough = mix(rough, 0.62, scalp * 0.8); film *= 1 - 0.9 * scalp;       // no shine down there
    float curve = length(fwidth(ng)) / max(length(fwidth(in.p)), 1e-6) * 0.001;
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); float nl = dot(n, q.l), gl = dot(ng, q.l);
        Shade a = { in.more.w, 0.03 };
        if (q.m >= 0 && (gl > -0.12 || nl > 0 || in.more.x > 0.02)) a = lampShade(q.m, in.p, ng, q.l, f, dark, away, turn, 10, 0.0005);
        a.lit *= hairOver(in.under, gl, f);
        crisp += q.c * saturate(nl) * a.lit; flat_ += q.c * saturate(gl) * a.lit;
        glow += q.c * in.more.x * saturate(0.35 - gl) * skinThrough(a.deep) * 0.8;
        if (f.info.y < 1.5) blood += q.c * skinRound(gl, nl, curve, a.lit);
        float3 hot = q.c * a.lit * (1 - 0.85 * scalp) * skinShine(n, nc, v, q.l, rough, film, q.size);
        if (q.m >= 0 && f.depth[q.m].w > 0.5) hot /= 1 + max3(hot.r, hot.g, hot.b) / 0.3;          // the lamps of a car behind him: an edge of light, not a white line
        gloss += hot;
    }
    float3 e = crisp + glow;
    if (f.info.y > 1.5) {                                                   // from the skin's own picture, with the small bumps laid back on
        float2 q = in.uv; float cut = f.sheer.x; q.y = neck ? cut + q.y * (1 - cut) : min(q.y * cut, cut - 0.0008);
        half4 a = gathered.sample(smooth, min(q, 0.999) * f.sheer.y);
        e = max(mix(float3(a.rgb) / max(float(a.a), 0.02), flat_ + glow, float3(0.0, 0.30, 0.55)) + (crisp - flat_) * float3(0.30, 0.62, 0.80), 0.0);
    } else if (f.info.y > 0.5) e = in.soft + blood + glow;
    float open = in.more.w, seen = saturate(pow(saturate(dot(n, v)) + open, exp2(-16 * rough - 1)) - 1 + open);
    gloss += shine(sh, rows(f.back, reflect(-v, n))) * seen * (envelope(float3(0.028), rough, nv) + film * envelope(float3(0.022), 0.24, cv));
    float3 more = 1 / (1 - base * (1 - open) * 0.8);                        // light that bounced off more skin on its way
    base *= mix(1.0, 0.72, damp * 0.5);
    return half4(half3((base * e * more + gloss) * (1 - 0.9 * in.more.z * in.more.z)), 1);
}

// ---------------------------------------------------------------- the inside of the mouth, the corners of the eyes
struct WetOut { float4 position [[position]]; float3 p; float3 n; float3 tint; float in_; uint kind [[flat]]; };
vertex WetOut faceWetVertex(uint i [[vertex_id]], const device Posed *v [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device Fixed *x [[buffer(2)]], constant uint &kind [[buffer(4)]]) {
    float3 c = float3(uchar3(x[i].more.xyz)) / 255.0;                               // the teeth's own colours, as roots
    return { through(v[i].p.xyz, f), v[i].p.xyz, v[i].n.xyz, c * c, v[i].n.w, kind };
}
fragment half4 faceWetFragment(WetOut in [[stage_in]], constant FaceU &f [[buffer(28)]], const device float4 *sh [[buffer(3)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]]) {
    const float3 tint[6] = {float3(0), float3(0.16, 0.035, 0.03), float3(0.20, 0.07, 0.055), float3(0.24, 0.085, 0.07), float3(0.42, 0.145, 0.125), float3(0.66, 0.54, 0.39)};       // -, lining, socket, gum, tongue, teeth
    const float gloss_[6] = {0.3, 0.30, 0.25, 0.22, 0.34, 0.20};
    float3 v = normalize(f.eye.xyz - in.p), n = normalize(in.n), c = in.kind == 5 ? in.tint : tint[min(in.kind, 5u)];
    if (dot(n, v) < 0) n = -n;
    if (in.kind == 4) { float3 q = in.p * 1900; n = normalize(n + 0.10 * (float3(hash22(floor(q.xy)), hash22(floor(q.yz)).x) - 0.5)); }
    float rough = gloss_[min(in.kind, 5u)], nv = saturate(dot(n, v)) + 0.02, open = in.kind == 2 ? 0.35 : in.in_, turn = noiseAt(in.position.xy);
    float3 out = shine(sh, float3(0, -1, 0)) * open, e = out, gloss = out * envelope(float3(0.03), rough, nv);
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); if (q.m < 0) continue;
        float nl = dot(n, q.l), lit = lampShade(q.m, in.p, n, q.l, f, dark, away, turn, 10, 0.0005).lit;
        e += q.c * (in.kind == 5 ? 0.62 * lit * saturate((nl + 0.35) / 1.35) + 0.42 * in.in_ * saturate(0.3 - q.l.y) : lit * saturate((nl + 0.25) / 1.25) + 0.25 * open * saturate(0.3 - q.l.y));      // teeth are cloudy, and light that came in between the lips goes from side to side
        if (nl > 0) { float3 h = normalize(q.l + v); gloss += q.c * lit * nl * skinGloss(saturate(dot(n, h)), nv, nl, saturate(dot(v, h)), rough, q.size, 0.035); }
    }
    return half4(half3(c * e * (1 + 0.6 * c) + gloss), 1);                  // wet flesh all round throws some of it on
}
// The strip of tears: only what it mirrors.
fragment half4 faceTearFragment(WetOut in [[stage_in]], constant FaceU &f [[buffer(28)]], const device float4 *sh [[buffer(3)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]]) {
    float3 v = normalize(f.eye.xyz - in.p), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float nv = saturate(dot(n, v)) + 0.02; float3 c = shine(sh, rows(f.back, reflect(-v, n))) * (0.02 + 0.5 * pow(1 - nv, 5.0));
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); float nl = dot(n, q.l); if (q.m < 0 || nl <= 0) continue;
        float3 h = normalize(q.l + v);
        c += q.c * nl * lampShade(q.m, in.p, n, q.l, f, dark, away, 0, 4, 0.0008).lit * min(skinGloss(saturate(dot(n, h)), nv, nl, saturate(dot(v, h)), 0.20, q.size, 0.02), 8.0);
    }
    return half4(half3(c * (in.kind == 6 ? 0.22 : 1.0)), 0);                 // where a drop ran the film is thinner than its edges say
}

// ---------------------------------------------------------------- eyes: a clear dome over a sunken iris
struct EyeOut { float4 position [[position]]; float3 p; float3 q; float2 lid; uint k [[flat]]; };
vertex EyeOut faceEyeVertex(uint i [[vertex_id]], const device float4 *ball [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device packed_float2 *lid [[buffer(2)]], constant uint &half_ [[buffer(4)]]) {
    EyeOut o; uint k = i / half_; o.k = k; o.q = ball[i].xyz; o.lid = lid[i];
    o.p = f.ball[k].xyz + f.gaze[k * 3].xyz * o.q.x + f.gaze[k * 3 + 1].xyz * o.q.y + f.gaze[k * 3 + 2].xyz * o.q.z;
    o.position = through(o.p, f);
    return o;
}
fragment half4 faceEyeFragment(EyeOut in [[stage_in]], constant FaceU &f [[buffer(28)]], constant RoomU &ra [[buffer(2)]], const device float4 *sh [[buffer(3)]], constant RoomU &rb [[buffer(7)]],
                           texture2d<half> picture [[texture(0)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]], texturecube<half> cabin [[texture(6)]], texturecube_array<half> pa [[texture(9)]], texturecube_array<half> pb [[texture(15)]]) {
    float3 ax = f.gaze[in.k * 3].xyz, ay = f.gaze[in.k * 3 + 1].xyz, az = f.gaze[in.k * 3 + 2].xyz, v = normalize(f.eye.xyz - in.p);
    float3 q = in.q * 1000, w = float3(dot(v, ax), dot(v, ay), dot(v, az));   // eye's own space, millimetres; forward is -y
    float R = f.iris.x * 1000, edge = sqrt(R * R - 36.0), c0 = edge - sqrt(7.8 * 7.8 - 36.0), rr = length(q.xz);
    float3 n = normalize(mix(normalize(q), normalize(q + float3(0, c0, 0)), smoothstep(6.5, 5.3, rr)));
    // the ray goes in, bends, and lands on the iris
    float3 d = refract(-w, n, 1 / 1.376);
    float2 at = q.xz;
    if (rr < 6.6 && d.y > 0.02) {
        float2 hit = q.xz;
        for (int i = 0; i < 3; i++) { float y = -(edge - 0.75 - 0.55 * (1 - saturate(dot(hit, hit) / 33.6))); hit = q.xz + d.xz * max(0.0, (y - q.y) / d.y); }
        at = mix(q.xz, hit, smoothstep(6.6, 5.7, rr));
    }
    float ri = length(at), pup = f.iris.z * 1000, now = f.iris.w * 1000, iris = f.iris.y * 1000;
    float rs = ri < now ? ri * pup / now : ri < iris ? pup + (ri - now) * (iris - pup) / (iris - now) : ri;
    float2 uv = at * (ri > 1e-4 ? rs / ri : 1.0) / 26.0 + 0.5; uv.y = 1 - uv.y;
    float3 base = float3(picture.sample(sheet, uv).rgb);
    float inside = smoothstep(iris + 0.4, iris - 0.5, ri), turn = noiseAt(in.position.xy);
    float2 lid = in.lid * 1000;
    float up = smoothstep(-0.6, 3.6, lid.x), down = smoothstep(-0.5, 2.0, lid.y), shut = 0.12 + 0.88 * up * down, side = smoothstep(12.0, 7.5, rr);   // the corners lie deep
    float3 ng = ax * n.x + ay * n.y + az * n.z, bowl = normalize(float3(at.x * 0.045, -1, at.y * 0.045)), nd = mix(ng, ax * bowl.x + ay * bowl.y + az * bowl.z, inside);
    float3 e = shine(sh, rows(f.back, nd)) * shut * side * 0.85, gloss = 0;
    float nv = saturate(dot(ng, v)) + 0.02;
    // a rim of water where the ball meets the lower lid: it leans up, and catches lamps the eye itself does not
    float brim = exp(-pow((lid.y - 0.22) / 0.20, 2.0)) * step(0.0, lid.y);
    float3 nw = normalize(ng + (az * 1.0 + ay * -0.3) * brim * 1.1);
    for (int k = 0; k < int(f.info.z); k++) {
        Ray g = lampAt(k, in.p, f);
        float3 c = g.c * (g.m >= 0 ? lampShade(g.m, in.p, ng, g.l, f, dark, away, turn, 10, 0.0010).lit : shut * side);
        float3 li = -refract(-float3(dot(g.l, ax), dot(g.l, ay), dot(g.l, az)), n, 1 / 1.376), soft = float3(0.24, 0.17, 0.14), wrap = saturate((dot(ng, g.l) + soft) / (1 + soft));
        float deep = saturate(dot(bowl, li)) * (0.75 + 0.9 * saturate(-dot(normalize(at + 1e-4), li.xz)) * saturate(ri / iris));      // light gathers across from where it came in
        e += c * mix(wrap * mix(0.55, 1.0, up), float3(deep), inside);
        gloss += c * 0.4 * saturate(dot(nd, g.l)) * skinGloss(saturate(dot(nd, normalize(g.l + v))), saturate(dot(nd, v)) + 0.02, saturate(dot(nd, g.l)), 0.9, 0.45, g.size, 0.03);     // the ball itself is a little shiny under its water
        float3 h = normalize(g.l + v); float nl = saturate(dot(ng, g.l)), wl = saturate(dot(nw, g.l)), vh = saturate(dot(v, h));
        gloss += c * nl * min(skinGloss(saturate(dot(ng, h)), nv, nl, vh, 0.045, g.size * 0.8, 0.025), 300.0);
        gloss += c * brim * wl * min(skinGloss(saturate(dot(nw, h)), nv, wl, vh, 0.16, g.size, 0.02), 40.0);
    }
    Around s = {f, ra, rb, pa, pb, cabin, sh};
    float3 rd = reflect(-v, normalize(mix(ng, nw, brim))); float lash = mix(1.0, smoothstep(0.3, 4.5, lid.x), saturate(rd.z * 1.6 + 0.35));
    gloss += surround(in.p, rd, 0.03, s) * (0.025 + 0.975 * pow(1 - nv, 5.0)) * lash * mix(0.4, 1.0, side);
    float3 pink = mix(float3(1), float3(1.03, 0.86, 0.82), saturate((1 - down) * 0.5 + (1 - side) * 0.35));
    return half4(half3(base * mix(pink, float3(1), inside) * e + gloss), 1);
}

// ---------------------------------------------------------------- hair
struct Strand { packed_short3 p; ushort t; char4 sh; };
struct Root { uint v; uint rnd; };
struct HairU { uint first, points, count, k; float4 thick; float4 what; float4 dye; };  // root and tip radius, how much wider, least width in pixels; kind, a pixel at one metre, 1 or 2: every other point, how far the longest hair reaches; its colour, how rough
struct HairOut { float4 position [[position]]; float3 p; float3 t; float across; float along; float4 sh; float rnd; float faint; float2 lit; };
static float3 strandAt(const device Strand &s, const device Posed &r, float reach) {
    float3 q = float3(short3(s.p)) * (reach / 32767.0);
    return r.p.xyz + r.t.xyz * q.x + cross(r.t.xyz, r.n.xyz) * q.y + r.n.xyz * q.z;
}
struct Point { float3 p, t; uint i; Root root; float side; bool gone; };
static Point strandPoint(uint vid, uint iid, constant HairU &h, const device Strand *s, const device Root *roots, const device Posed *v) {
    Point o; uint step = uint(h.what.z), m = (h.k - 2) / step + 2, n = vid / (2 * m), j = min((vid / 2) % m * step, h.k - 1); o.side = (vid & 1) ? 1.0 : -1.0;
    uint a = iid * 16 + n; o.gone = a >= h.count; a = min(a, h.count - 1);
    o.root = roots[h.first + a]; o.i = h.points + a * h.k + j;
    const device Posed &r = v[o.root.v];
    o.p = strandAt(s[o.i], r, h.what.w); o.t = normalize(strandAt(s[j + 1 < h.k ? o.i + 1 : o.i], r, h.what.w) - strandAt(s[j > 0 ? o.i - 1 : o.i], r, h.what.w) + 1e-9);
    return o;
}
// Shadow on a hair, found where its points are: steady from picture to picture, and far less work than at every dot.
static float hairShade(int k, float3 p, constant FaceU &f, depth2d_array<float> dark, texture2d_array<half> away) {
    float4 q = f.lampM[k] * float4(p, 1); float2 uv = q.xy / q.w * float2(0.5, -0.5) + 0.5;
    if (any(uv < 0.004) || any(uv > 0.996)) return 1;
    float near = f.depth[k].x, far = f.depth[k].y, z = (far - near * far / max(q.w - 0.0006, near)) / (far - near), s = 0, t = 1.3 / dark.get_width();
    const float2 at[4] = {float2(-0.6, -1), float2(1, -0.6), float2(0.6, 1), float2(-1, 0.6)};
    for (int i = 0; i < 4; i++) s += dark.sample_compare(shade, uv + at[i] * t, k, z, level(0));
    if (f.depth[k].w == 1) {
        float open = away.sample(smooth, uv, k, level(0)).r; z = (far - near * far / max(middle(f, k) - apart, near)) / (far - near);
        if (open < 0.99) for (int i = 0; i < 4; i++) s += 1 - dark.sample_compare(shade, uv + at[i] * t, k, z, level(0));
        s *= open;
    }
    return s / 4;
}
vertex HairOut faceHairVertex(uint vid [[vertex_id]], uint iid [[instance_id]], constant FaceU &f [[buffer(28)]], constant HairU &h [[buffer(2)]], const device Strand *s [[buffer(3)]], const device Root *roots [[buffer(4)]], const device Posed *v [[buffer(5)]], depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]]) {
    HairOut o; Point q = strandPoint(vid, iid, h, s, roots, v);
    o.p = q.p; o.t = q.t; o.across = q.side; o.along = float(s[q.i].t) / 65535.0; o.sh = float4(s[q.i].sh) / 127.0; o.rnd = float(q.root.rnd & 0xffff) / 65535.0; o.faint = 1; o.lit = 1;
    if (q.gone) { o.position = float4(2, 2, 2, 1); return o; }
    float3 w = f.eye.xyz - q.p;
    float r = mix(h.thick.x, h.thick.y, o.along) * h.thick.z * (0.75 + 0.5 * o.rnd), least = 0.5 * h.thick.w * h.what.y * length(w);
    o.faint = min(1.0, r / least);
    for (int k = 0; k < min(2, int(f.info.z)); k++) if (f.lampColor[k].w >= 0) { float3 l = normalize(f.lampAt[k].xyz - q.p); o.lit[k] = hairShade(k, q.p + l * 0.0022, f, dark, away); }
    o.p += normalize(cross(q.t, w)) * q.side * max(r, least);
    o.position = through(o.p, f);
    return o;
}
vertex Dark faceHairDark(uint vid [[vertex_id]], uint iid [[instance_id]], constant float4x4 &m [[buffer(1)]], constant HairU &h [[buffer(2)]], const device Strand *s [[buffer(3)]], const device Root *roots [[buffer(4)]], const device Posed *v [[buffer(5)]], constant float4 &lamp [[buffer(6)]]) {
    Point q = strandPoint(vid, iid, h, s, roots, v);
    if (q.gone) return { float4(2, 2, 2, 1) };
    return { m * float4(q.p + normalize(cross(q.t, lamp.xyz - q.p)) * q.side * mix(h.thick.x, h.thick.y, float(s[q.i].t) / 65535.0) * h.thick.z, 1) };
}
static float bell(float x, float b) { return exp(-x * x / (2 * b * b)) / (b * 2.5066); }
static float3 hairLight(float3 t, float3 l, float3 v, float3 tint, float rough) {     // after Marschner and Karis: off the surface, through, and back out again
    float sl = clamp(dot(t, l), -1.0, 1.0), sv = clamp(dot(t, v), -1.0, 1.0), cd = cos(0.5 * abs(asin(sv) - asin(sl)));
    float3 lp = l - sl * t, vp = v - sv * t; float cp = dot(lp, vp) * rsqrt(dot(lp, lp) * dot(vp, vp) + 1e-5), ch = sqrt(saturate(0.5 + 0.5 * cp)), b = rough * rough;
    float fr = 0.0465 + 0.9535 * pow(1 - sqrt(saturate(0.5 + 0.5 * dot(l, v))), 5.0);
    float3 c = 0.38 * ch * fr * bell(sl + sv + 0.07, 0.62 * rough + 0.16);
    c += pow(tint, float3(0.5 / max(cd, 0.3))) * (1 - fr) * (1 - fr) * exp(-3.65 * cp - 3.98) * bell(sl + sv - 0.035, max(b * 0.5, 0.06)) * 0.5;
    c += pow(tint, float3(0.8 / max(cd, 0.3))) * fr * exp(17 * cp - 16.78) * bell(sl + sv - 0.14, max(b * 2, 0.1));
    return c * M_PI_F;
}
static float3 hairColor(HairOut in, constant FaceU &f, constant HairU &h, const device float4 *sh) {
    float3 v = normalize(f.eye.xyz - in.p), t = normalize(in.t), a = normalize(cross(t, v)), n = normalize(cross(a, t) + a * in.across * 0.8);
    if (dot(n, v) < 0) n = -n;
    float3 tint = h.dye.rgb * (0.10 + in.rnd * in.rnd * in.rnd) * (h.what.x > 0.5 && h.what.x < 2.5 ? 1.6 : 1.0);
    float3 c = shine(sh, rows(f.back, n)) * saturate(in.sh.x) * (tint + 0.03);
    float root = h.what.x < 1.5 ? mix(0.30, 1.0, smoothstep(0.0, 0.55, in.along)) : 1.0;           // deep in the coat little arrives
    float soak = smoothstep(0.24, 0.42, f.info.x); tint *= 1 - 0.55 * soak; c *= root * (1 - 0.35 * soak);          // wet hair is darker
    if (f.inside.w > 0.5 && f.inside.r > 0.08) {          // the light is on in the car, so he is looked at from outside: a thin edge round the outline of his head
        float3 out_ = normalize(in.p - float3(0, 0.0, 0.03)); float edge = 1 - abs(dot(out_, v));
        c += (h.dye.rgb * 1.6 + 0.05) * float3(1.0, 0.76, 0.52) * smoothstep(0.08, 0.13, f.inside.r) * 2.0 * edge * edge * (0.45 + 0.55 * saturate(in.sh.x)) * saturate(0.6 + 0.4 * out_.z);
    }
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f);
        float see = saturate((in.sh.x + dot(in.sh.wyz, rows(f.back, q.l))) * 1.05 - 0.05);     // what the rest of the hair lets by
        if (q.m >= 0) see *= mix(0.25, 1.0, in.lit[k]);
        c += q.c * see * root * (hairLight(t, q.l, v, tint, h.dye.w) * (h.what.x > 0.5 && h.what.x < 3.5 ? 0.72 : 1.0) + tint * 0.5 * saturate(0.45 + 0.55 * dot(n, q.l)));
    }
    return c;
}
struct HairPixel { half4 c [[color(0)]]; uint mask [[sample_mask]]; };
fragment HairPixel faceHairFine(HairOut in [[stage_in]], constant FaceU &f [[buffer(28)]], constant HairU &h [[buffer(2)]], const device float4 *sh [[buffer(3)]]) {
    HairPixel o; o.c = half4(half3(hairColor(in, f, h, sh)), 1);
    // thinner than a pixel: that share of the pixel's four samples, and other ones for the next hair
    uint c = uint(clamp(in.faint * 4 + fract(in.rnd * 7.31) - 0.001, 0.0, 4.0)), s = uint(in.rnd * 97) & 3, m = (1u << c) - 1;
    o.mask = c >= 4 ? 15 : ((m << s) | (m >> (4 - s))) & 15;
    return o;
}

// ---------------------------------------------------------------- glasses, shirt
struct StiffOut { float4 position [[position]]; float3 p; float3 n; float2 t; float3 q; uint kind [[flat]]; };
vertex StiffOut faceStiffVertex(uint i [[vertex_id]], const device Stiff *v [[buffer(0)]], constant FaceU &f [[buffer(28)]], constant Place &s [[buffer(2)]]) {
    StiffOut o; o.q = v[i].p; o.p = (s.m * float4(o.q, 1)).xyz; o.n = (s.m * float4(float3(char3(v[i].n.xyz)) / 127.0, 0)).xyz; o.t = float2(v[i].t); o.kind = uint(v[i].n.w); o.position = f.mvp * float4(o.p, 1); return o;
}
fragment half4 faceStiffFragment(StiffOut in [[stage_in]], constant FaceU &f [[buffer(28)]], constant RoomU &ra [[buffer(2)]], const device float4 *sh [[buffer(3)]], constant RoomU &rb [[buffer(7)]],
                             depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]], texturecube<half> cabin [[texture(6)]], texturecube_array<half> pa [[texture(9)]], texturecube_array<half> pb [[texture(15)]]) {
    float3 v = normalize(f.eye.xyz - in.p), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float3 base = 0, f0 = 0.04; float rough = 0.25;
    switch (in.kind) {
        case 0: f0 = float3(0.62, 0.55, 0.42); rough = 0.20; break;         // wire
        case 1: base = float3(0.02, 0.014, 0.010); break;                   // tips
        case 2: base = float3(0.36, 0.25, 0.20); rough = 0.12; break;      // pads, clear: the skin's colour comes through
        default: base = float3(0.50, 0.50, 0.48); rough = 0.8;              // shirt
    }
    if (in.kind == 4) {                                                     // jersey: rows of small loops
        float2 q = float2(atan2(in.q.x, -in.q.y + 0.09) * 62, in.q.z * 1000) * 1.7; float a = 0.5 / max(length(fwidth(q)), 0.5);
        n = normalize(n + 0.35 * saturate(a) * float3(cos(q.x * 6.283), 0, sin(q.y * 6.283 + 2 * abs(fract(q.x) - 0.5))));
    }
    float3 turnN = fwidth(n); rough = sqrt(min(rough * rough + 0.35 * dot(turnN, turnN), 0.5));
    float nv = saturate(dot(n, v)) + 0.02, turn = noiseAt(in.position.xy);
    Around s = {f, ra, rb, pa, pb, cabin, sh};
    float3 soft = shine(sh, rows(f.back, n)), c = base * soft * (in.kind == 4 ? 0.6 : 0.8) + (in.kind == 4 ? soft * 0.02 : surround(in.p, reflect(-v, n), rough, s) * envelope(f0, rough, nv) * 0.8);
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); float nl = dot(n, q.l); if (nl <= 0) continue;
        float lit = q.m >= 0 ? lampShade(q.m, in.p, n, q.l, f, dark, away, turn, 8, 0.0008).lit : 0.7;
        c += q.c * nl * lit * (base + f0 / 0.04 * skinGloss(saturate(dot(n, normalize(q.l + v))), nv, nl, 1, rough, q.size, 0.04));
    }
    return half4(half3(c), 1);
}
// Lenses: a coat that mirrors a little blue-green, rain on the front.
fragment half4 faceLensFragment(StiffOut in [[stage_in]], constant FaceU &f [[buffer(28)]], constant RoomU &ra [[buffer(2)]], const device float4 *sh [[buffer(3)]], constant RoomU &rb [[buffer(7)]],
                            depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]], texturecube<half> cabin [[texture(6)]], texturecube_array<half> pa [[texture(9)]], texturecube_array<half> pb [[texture(15)]]) {
    float3 v = normalize(f.eye.xyz - in.p), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float wet = 0, rim = 0, wide = length(fwidth(in.t)); float2 tilt = 0;
    if (f.info.x > 0.02) for (int l = 0; l < 3; l++) {                      // standing drops, half a millimetre to three across
        float cell = l == 0 ? 7.0 : l == 1 ? 3.4 : 1.6; float2 g = in.t / cell + 17.3 * (l + 1) + sign(in.q.x) * 5, id = floor(g), h = hash22(id + l * 31.0);
        if (h.x > (l == 0 ? 0.05 : l == 1 ? 0.06 : 0.0) * saturate(f.info.x * 4)) continue;
        float2 o = g - id - 0.5 - 0.42 * (hash22(id + 9.0) - 0.5); o.y *= 0.86; float r = 0.07 + 0.13 * h.y, e = length(o) / r, px = wide / cell / r, k = smoothstep(1 + px * 0.5, 1 - px * 0.5, e);
        if (k > wet) { wet = k; tilt = o / r; rim = e; }
    }
    float3 side = normalize(cross(float3(0, 0, 1), n)), up = cross(n, side), out = side * tilt.x + up * tilt.y; Around s = {f, ra, rb, pa, pb, cabin, sh};
    float3 nd = normalize(n + out * 1.1 * wet);
    float nv = saturate(dot(nd, v)) + 0.02, fr = pow(1 - nv, 5.0);
    float3 coat = mix(float3(0.010, 0.020, 0.030), float3(0.030), wet) + 0.97 * fr, c = surround(in.p, reflect(-v, nd), 0.02, s) * coat * (wet > 0.5 ? 1.0 : 2.0);
    float veil = saturate(fr * 0.8 + 0.03);
    if (wet > 0) {                                                          // a drop turns the world over: its foot sees the sky, its rim nothing
        float edge = smoothstep(0.55, 1.0, rim);
        c += surround(in.p, normalize(-v - out * 0.75), 0.1, s) * wet * 0.35 * (1 - edge); veil = max(veil, wet * (0.12 + 0.55 * edge));
    }
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); float nl = dot(nd, q.l); if (nl <= 0) continue;
        float3 b = q.c * nl * (q.m >= 0 ? lampShade(q.m, in.p, n, q.l, f, dark, away, 0, 4, 0.0012).lit : 0.7);
        c += b * coat / 0.03 * min(skinGloss(saturate(dot(nd, normalize(q.l + v))), nv, nl, 1, wet > 0.5 ? 0.16 : 0.09, q.size, 0.03), 120.0);
        if (wet > 0) c += b * wet * 0.35 * pow(saturate(dot(normalize(out + 1e-5), -normalize(q.l - n * dot(q.l, n) + 1e-5))), 6.0) * smoothstep(0.35, 0.8, rim) * smoothstep(1.0, 0.85, rim);
    }
    return half4(half3(c), half(veil));
}

// ---------------------------------------------------------------- drops standing on the skin
struct DropAt { uint v; packed_float3 p; packed_float3 r; packed_float3 up; };       // in the frame of the skin under it
struct BeadOut { float4 position [[position]]; float3 p; float3 n; float3 up; float2 uv; float h; };
vertex BeadOut faceBeadVertex(uint i [[vertex_id]], uint k [[instance_id]], const device Posed *v [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device Fixed *x [[buffer(2)]], const device DropAt *d [[buffer(4)]]) {
    const uint corner[6] = {0, 1, 2, 2, 1, 3};
    uint q = i / 6, c = corner[i % 6], seg = q % 10 + (c & 1), ring = q / 10 + (c >> 1);
    const device Posed &q0 = v[d[k].v]; float3 T = q0.t.xyz, N = q0.n.xyz, B = cross(T, N);
    float th = float(seg) * 0.62832, ph = float(ring) / 4.0 * 1.62, r = max(d[k].r.x, d[k].r.y);
    float3 o = float3(cos(th) * sin(ph), sin(th) * sin(ph), cos(ph)), e = float3(d[k].r) * 0.72, c0 = float3(d[k].p), g = c0 + o * e, m = normalize(o / max(e / r, 0.2));
    BeadOut z; z.p = q0.p.xyz + T * g.x + B * g.y + N * g.z; z.n = T * m.x + B * m.y + N * m.z; z.up = N;
    z.uv = float2(x[d[k].v].uv); z.h = float(ring) / 4.0;
    z.position = through(z.p, f);
    return z;
}
fragment half4 faceBeadFragment(BeadOut in [[stage_in]], constant FaceU &f [[buffer(28)]], constant RoomU &ra [[buffer(2)]], const device float4 *sh [[buffer(3)]], constant RoomU &rb [[buffer(7)]], texture2d<half> color [[texture(0)]], texture2d<half> gathered [[texture(2)]],
                            depth2d_array<float> dark [[texture(3)]], texture2d_array<half> away [[texture(8)]], texturecube<half> cabin [[texture(6)]], texturecube_array<half> pa [[texture(9)]], texturecube_array<half> pb [[texture(15)]]) {
    float3 v = normalize(f.eye.xyz - in.p), n = normalize(in.n), up = normalize(in.up); float nv = saturate(dot(n, v)) + 0.02;
    half4 g = gathered.sample(smooth, float2(in.uv.x, in.uv.y * f.sheer.x) * f.sheer.y); float3 e = float3(g.rgb) / max(float(g.a), 0.05), skin = float3(color.sample(tiled, in.uv).rgb);
    Around s = {f, ra, rb, pa, pb, cabin, sh};
    float3 c = skin * e * mix(0.98, 0.74, smoothstep(0.55, 1.0, in.h)) + surround(in.p, reflect(-v, n), 0.03, s) * (0.02 + 0.98 * pow(1 - nv, 5.0)) * 0.7;
    for (int k = 0; k < int(f.info.z); k++) {
        Ray q = lampAt(k, in.p, f); float nl = saturate(dot(n, q.l)); float3 b = q.c * (q.m >= 0 ? lampShade(q.m, in.p, up, q.l, f, dark, away, 0, 5, 0.0010).lit : 0.6), h = normalize(q.l + v);
        c += b * nl * min(skinGloss(saturate(dot(n, h)), nv, nl, saturate(dot(v, h)), 0.13, q.size, 0.02), 60.0) * 1.6;
        float3 away = -normalize(q.l - up * dot(q.l, up) + 1e-4);           // the light it gathers falls on its far foot
        c += skin * b * saturate(dot(up, q.l) + 0.15) * 1.5 * pow(saturate(dot(normalize(n - up * dot(n, up) + 1e-4), away)), 3.0) * smoothstep(0.30, 0.85, in.h);
    }
    return half4(half3(c), 1);
}

// Where drops ran down: a film that only mirrors.
struct RunAt { uint v; packed_float3 p; packed_float3 n; };
vertex WetOut faceRunVertex(uint i [[vertex_id]], const device Posed *v [[buffer(0)]], constant FaceU &f [[buffer(28)]], const device RunAt *r [[buffer(4)]]) {
    const device Posed &q = v[r[i].v]; float3 T = q.t.xyz, N = q.n.xyz, B = cross(T, N), a = float3(r[i].p), n = float3(r[i].n);
    WetOut o; o.p = q.p.xyz + T * a.x + B * a.y + N * a.z; o.n = T * n.x + B * n.y + N * n.z; o.tint = 0; o.in_ = 1; o.kind = 6; o.position = through(o.p, f); return o;
}

// ---------------------------------------------------------------- the car as the head sees it: once, when the person sits down. Alpha is where there is only glass.
struct CabinOut { float4 position [[position]]; float2 t; float2 l; };
vertex CabinOut faceCabinVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant Node &node [[buffer(3)]]) {
    CabinOut o; o.position = m * (node.m * float4(float3(v[i].p), 1)); o.t = float2(v[i].t); o.t.y = 1 - o.t.y; o.l = float2(v[i].l) / 65535.0; o.l.y = 1 - o.l.y; return o;
}
fragment half4 faceCabinFragment(CabinOut in [[stage_in]], constant Mat &m [[buffer(4)]], texture2d<half> open_ [[texture(0)]], texture2d<half> color [[texture(7)]]) {
    return half4(color.sample(tiled, in.t).rgb * half3(m.color.rgb) * saturate(open_.sample(sheet, in.l).g * 1.5h), 0);
}
