#include "Cabin.h"

// The inside of the player's car by night. City.metal draws its outside; this draws what carries the mark "mirror" in the pack:
// 1 anything inside, 2 a looking-glass, 3 the lens of the roof lamp.
struct CityU { float4 air, wind, info, map; float4 lamp[16]; };
struct ThingU { float4 paint, level, probe; uint4 lamp; };
constant bool SEATED [[function_constant(4)]];                               // a figure in one of the seats: it has no painted light of its own

static float3 lampColor(float kind) { return kind > 0.5 ? float3(1.0, 0.50, 0.17) * 95.0 : float3(1.0, 0.32, 0.03) * 40.0; }
static float3 around(float3 p, float3 d, float rough, constant ThingU &q, constant RoomU &ra, constant RoomU &rb, texturecube_array<half> a, texturecube_array<half> b) {
    float3 c = reflection(p, d, uint(q.probe.x), rough, ra, a);
    if (q.probe.z > 0.01) c = mix(c, reflection(p, d, uint(q.probe.y), rough, rb, b), q.probe.z);
    return c;
}
static float3 airAt(float3 p, float3 n, constant CityU &u, texture2d_array<half> air) {
    float2 uv = (p.xy - u.air.xy) * u.air.zw;
    float3 k = n * n, c = 0;
    int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    float up = saturate((p.z - u.info.w - 0.7) / 1.9);
    for (int i = 0; i < 3; i++) c += k[i] * mix(float3(air.sample(smooth, uv, side[i], level(0)).rgb), float3(air.sample(smooth, uv, 6 + side[i], level(0)).rgb), up);
    return c;
}

/// Whoever sits at the wheel keeps room for their head: what was close to the eye when the car was new hardly moves, for this eye only. e: the eye, in the car's own space.
static float3 roomy(float3 home, float3 gone, float3 e) {
    float sits = smoothstep(0.85, 0.62, abs(e.x)) * smoothstep(-0.9, -0.6, e.y) * smoothstep(1.3, 1.0, e.y) * smoothstep(0.85, 1.0, e.z) * smoothstep(1.46, 1.33, e.z);
    gone *= mix(1.0, smoothstep(0.55, 1.45, distance(home, e)), sits);
    // Doors and sills press in by a hand's breadth at most and do not climb: a door folded through the cabin would hide the road and the phone.
    float side = home.x < 0 ? -1.0 : 1.0, in = -gone.x * side, flank = sits * smoothstep(0.45, 0.60, abs(home.x)) * smoothstep(-1.0, -0.72, home.y) * smoothstep(1.5, 1.2, home.y);
    if (in > 0) gone.x = -side * mix(in, 0.13 * (1 - exp(-in / 0.13)), flank);
    if (gone.z > 0) gone.z = mix(gone.z, 0.04 * (1 - exp(-gone.z / 0.04)), flank);
    return gone;
}
struct CabinIn {
    float4 position [[position]];
    float3 world, n, car, cn;
    float2 t, l; float lift;
    float3 sky0 [[flat]], sky1 [[flat]], sky2 [[flat]], sky3 [[flat]];
};
/// Somebody who sits here breathes, sways with the car and shivers: s = breath 0..1, shoulders to his left and backward in metres, shiver. The same sum is Sit.moved in Cabin.swift, for his head. The belt's upper end stays in its guide.
static float3 sitting(float3 p, float4 s) {
    float up = smoothstep(0.58, 1.04, p.z) * smoothstep(0.02, 0.24, distance(p, float3(-0.654, 0.285, 1.207))); float3 c = (p - float3(-0.36, 0.33, 0.88)) / float3(0.20, 0.20, 0.17);
    float chest = exp(-dot(c, c)) * smoothstep(0.43, 0.27, p.y);
    return p + float3(s.y * up + s.w * up, s.z * up - 0.0055 * s.x * chest, 0.0020 * s.x * up + 0.0022 * s.x * chest);
}
/// He turns to whom he talks to, and leans: t = trunk to his left, forward, sideways, radians. From the hips up, more and more; the seat and his legs stay. The same sum is Sit.turned in Cabin.swift.
static float trunk(float3 p) { return smoothstep(0.64, 1.02, p.z) * smoothstep(0.02, 0.30, distance(p, float3(-0.654, 0.285, 1.207))); }
static float3 leaning(float3 v, float3 a) {
    float2 c = float2(cos(a.y), sin(a.y)); v.yz = float2(c.x * v.y - c.y * v.z, c.y * v.y + c.x * v.z);
    c = float2(cos(a.z), sin(a.z)); v.xz = float2(c.x * v.x + c.y * v.z, -c.y * v.x + c.x * v.z);
    c = float2(cos(a.x), sin(a.x)); v.xy = float2(c.x * v.x - c.y * v.y, c.y * v.x + c.x * v.y); return v;
}
constant bool CREASED [[function_constant(5)]];                              // after a crash: see Bent.swift
vertex CabinIn cabinVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant Node &node [[buffer(3)]], constant CityU &u [[buffer(6)]], constant CabinU &k [[buffer(14)]], constant float4 *sits [[buffer(15)]], const device packed_half3 *gone [[buffer(8), function_constant(CREASED)]],
                             texture2d_array<half> air [[texture(14)]]) {
    CabinIn o;
    float3 p = v[i].p;
    if (CREASED) p += roomy(p, float3(half3(gone[i])), (k.inv * float4(f.eye.xyz, 1)).xyz);
    float3 n = float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0;
    if (any(sits[0] != 0)) {
        float3 hip = float3(-0.36, 0.33, 0.66), a = sits[1].xyz * trunk(p);
        p = sitting(p, sits[0]); if (any(sits[1] != 0)) { p = leaning(p - hip, a) + hip; n = leaning(n, a); }
    }
    o.world = (node.m * float4(p, 1)).xyz;
    o.n = (node.m * float4(n, 0)).xyz;
    o.position = f.viewProj * float4(o.world, 1);
    o.car = (k.inv * float4(o.world, 1)).xyz; o.cn = (k.inv * float4(o.n, 0)).xyz;
    o.t = float2(v[i].t); o.t.y = 1 - o.t.y; o.lift = SEATED ? saturate(float(v[i].n[3]) / 127.0) : 0;
    o.l = float2(v[i].l) / 65535.0; o.l.y = 1 - o.l.y;
    float3x3 back = transpose(float3x3(k.inv[0].xyz, k.inv[1].xyz, k.inv[2].xyz));                  // car -> world
    float3 at = -(back * k.inv[3].xyz) + float3(0, 0, 1.2);
    o.sky0 = airAt(at, back * float3(0, -0.82, 0.57), u, air) + k.bounce[0].rgb;
    o.sky1 = airAt(at, back * float3(0.95, 0, 0.31), u, air) + k.bounce[1].rgb;
    o.sky2 = airAt(at, back * float3(-0.95, 0, 0.31), u, air) + k.bounce[2].rgb;
    o.sky3 = airAt(at, back * float3(0, 0.82, 0.57), u, air) + k.bounce[3].rgb;
    return o;
}

/// What the looking-glasses show: see Cabin.swift. t: where on the sheet of three.
static float3 looking(float2 t, float3 v, float3 n, constant CabinU &k, texture2d_array<half> back) {
    float2 a = float2(t.x, 1 - t.y); int s = 0;
    if (a.y < 0.5) a.y *= 2; else { s = a.x < 0.5 ? 1 : 2; a = float2(fract(a.x * 2), a.y * 2 - 1); }
    float edge = min(min(a.x, 1 - a.x) * (s == 0 ? 3.9 : 1.75), min(a.y, 1 - a.y)), veil = 0;
    float2 push = 0;
    if (s > 0) for (int l = 0; l < 2; l++) {                                  // the ones outside have rain on them
        float2 z = a * float2(1.75, 1) * (l ? 34.0 : 17.0), cell = floor(z), h = hash22(cell + l * 31.0 + s * 7.0);
        if (h.x > (l ? 0.40 : 0.22) * k.glow.w) continue;
        float2 d = (z - cell - 0.5 - 0.3 * (hash22(cell + 5.0) - 0.5)) / (0.18 + 0.26 * h.y); float r2 = dot(d, d);
        if (r2 < 1) { push = -d * 0.22; veil = 0.35 * r2; }
    }
    float smear = cabinNoise(a * float2(9, 5) + s * 5.0) * 0.6 + 0.4 * cabinNoise(a * float2(31, 17));
    float3 c = float3(back.sample(smooth, saturate(a + push), s).rgb) * 0.80, dull = float3(back.sample(smooth, float2(0.5), s, level(5)).rgb);
    c = mix(c, dull, 0.05 + 0.10 * smear) * (1 - veil);
    return c * mix(0.25, 1.0, smoothstep(0.0, 0.035, edge));
}

fragment half4 cabinFragment(CabinIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], constant ThingU &q [[buffer(5)]], constant CityU &u [[buffer(6)]], constant RoomU &rb [[buffer(7)]], constant CabinU &k [[buffer(14)]],
                             texture2d<half> folds [[texture(0)]], texture2d<half> vary [[texture(6)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]], texturecube_array<half> probes [[texture(9)]], texturecube_array<half> probes2 [[texture(15)]],
                             texture2d<half> ways [[texture(16)]], texture2d<half> own [[texture(17)]], texture2d_array<half> back [[texture(18)]],
                             constant CabinGlass &glass [[buffer(9)]], array<texture2d<half>, 7> water [[texture(32)]]) {
    half4 tex = color.sample(tiled, in.t), s = shape.sample(tiled, in.t);
    if (!WHOLE && tex.a < 0.5h) discard_fragment();
    float3 v = normalize(f.eye.xyz - in.world), ng = normalize(in.n), cg = normalize(in.cn);
    if (dot(ng, v) < -0.02) { ng = -ng; cg = -cg; }
    int kind = SEATED ? 1 : int(m.more.z + 0.5);
    if (kind == 2) return half4(half3(looking(in.t, v, ng, k, back)), 1);
    float2 age = float2(vary.sample(sheet, in.l).rg);
    float3 base = float3(tex.rgb) * m.color.rgb * age.r * 2;
    float metal = m.rough.z * (m.more.w > 0 ? float(s.a) : 1.0);
    float rough = clamp(mix(m.rough.x, m.rough.y, float(s.b)) + (age.g - 0.5), 0.05, 1.0);
    float3 n = bend(ng, (float2(s.rg) * 2 - 1) * m.rough.w, in.world, in.t);
    float3 dn = fwidth(n);
    rough = sqrt(min(1.0, rough * rough + min(0.18, 0.4 * dot(dn, dn))));
    float3 cn = normalize((k.inv * float4(n, 0)).xyz), cv = normalize((k.inv * float4(v, 0)).xyz);
    float nv = saturate(abs(dot(n, v))) + 1e-4;

    // ---- soft light: what each opening and each lamp of its own sends to this spot, bounces and all
    float4 sees; float3 e;
    float deep = 1;                                                           // how far down in a fold of their clothes
    if (SEATED) { deep = saturate(float(folds.sample(sheet, in.l).g) * 1.15); deep = mix(deep, 0.50 + 0.35 * deep, in.lift); sees = cabinSees(in.car, cn) * deep; e = cabinOwn(in.car, cn, k) * deep; }
    else {
        float3 a = float3(ways.sample(sheet, in.l).rgb), b = float3(own.sample(sheet, in.l).rgb);
        sees = float4(a, b.r);
        e = DOME * k.glow.x * b.g + DIALS * k.glow.y * b.b * 7.0;
        e *= 1 + 0.5 * (dot(cn, float3(0, 0, 1)) - dot(cg, float3(0, 0, 1)));
    }
    if (SEATED) {                                                             // the glow of the dash on the front of him: broad, so it gives him his shape between the street lamps
        float3 to = float3(-0.02, -0.44, 0.86) - in.car; float r2 = dot(to, to);
        e += DIALS * k.glow.y * 0.22 * saturate(dot(cn, to) / sqrt(r2) * 0.65 + 0.35) / (r2 + 0.10) * deep;
    }
    float turn = SEATED ? 0.0 : 1.0;                                          // the grain catches it as it leans
    float3 way = float3(sees.y - sees.z, sees.w - sees.x, 0.35 * dot(sees, float4(1))) / max(dot(sees, float4(1)), 1e-4);
    float3 soft = in.sky0 * sees.x + in.sky1 * sees.y + in.sky2 * sees.z + in.sky3 * sees.w;
    soft = mix(float3(dot(soft, float3(0.30, 0.59, 0.11))), soft, 0.72) * k.more.y;          // in the dark the eye loses some of the colour
    soft *= 1 + 0.4 * smoothstep(0.98, 0.72, in.car.z) * max(smoothstep(0.58, 0.68, abs(in.car.x)), smoothstep(-0.05, -0.25, in.car.y));                     // below the windows: door cards and footwells get back what the rest of the car throws down
    e += soft * max(0.25, 1 + turn * 0.9 * dot(cn - cg, way));

    float3 f0 = mix(float3(0.04), base, metal), c = 0;
    // ---- lamps in the street, each through its own window
    float3 spec = 0;
    for (int i = 0; i < 8; i++) {
        float3 at, E0;
        if (i < 4) { float4 L = u.lamp[q.lamp[i]]; at = L.xyz; E0 = lampColor(L.w); }
        else { if (k.beam[i - 4].w <= 0) continue; at = k.beam[i - 4].xyz; E0 = float3(1.0, 0.86, 0.66) * k.beam[i - 4].w; }
        float3 l = at - in.world; float r2 = dot(l, l);
        if (r2 > 900) continue;
        l /= sqrt(r2);
        float nl = dot(n, l);
        if (nl < 0.01) continue;
        float through = cabinBeam(in.car, normalize((k.inv * float4(l, 0)).xyz), k, SEATED, glass, water);
        if (through < 0.003) continue;
        float3 E = E0 * smoothstep(900.0, 500.0, r2) / (r2 + 1.0) * through * nl, h = normalize(l + v);
        e += E * 0.55;
        float fr = pow(1 - saturate(dot(h, v)), 5.0);
        spec += E * (f0 + (1 - f0) * fr) * ggx(saturate(dot(n, h)), nv, nl, max(rough, 0.12));
    }
    if (f.bolt.w > 0) {                                                       // lightning: in through whichever windows face it, and the lit sky through all of them
        float3 l = f.bolt.xyz, lc = normalize((k.inv * float4(l, 0)).xyz);
        e += BOLT * f.bolt.w * 0.10 * dot(sees, 0.3 + max(float4(-lc.y, lc.x, -lc.x, lc.y), 0.0));
        float nl = dot(n, l);
        if (nl > 0.01) {
            float through = cabinBeam(in.car, lc, k, SEATED, glass, water);
            if (through > 0.003) {
                float3 E = boltLight(in.world + l * 3.5, l, f) * through * nl, h = normalize(l + v);      // asked outside the car: its own roof is in the shadow picture
                e += E * 0.7;
                spec += E * (f0 + (1 - f0) * pow(1 - saturate(dot(h, v)), 5.0)) * ggx(saturate(dot(n, h)), nv, nl, max(rough, 0.12));
            }
        }
    }
    c = base * (1 - metal) * e + spec;

    // ---- what the surface mirrors: the street where a window lies that way, the dark of the car where none does
    float3 dim = e * 0.10 + (DOME * k.glow.x * 0.006);
    float3 d = reflect(-v, n), cd = reflect(-cv, cn);
    Way w = cabinWay(in.car, cd, 0.02 + rough * 0.30, k);
    float3 seen = dim;
    if (w.open > 0.01) seen = mix(dim, around(in.world, d, max(rough, 0.18), q, r, rb, probes, probes2), w.open * (0.85 - 0.35 * rough));
    c += seen * envelope(f0, rough, nv) * (SEATED ? 0.8 * saturate(deep * 1.6) : saturate(dot(sees, float4(3.0)) + 0.25 + k.glow.x));
    if (m.more.x > 0.05 && !SEATED) {                                          // lacquer, and the glass over a dial
        float3 g = reflect(-v, ng), cgd = reflect(-cv, cg);
        float fr = (0.045 + 0.955 * pow(1 - saturate(dot(ng, v)), 5.0)) * m.more.x;
        Way z = cabinWay(in.car, cgd, 0.02, k);
        float3 o = z.open > 0.01 ? mix(dim, around(in.world, g, 0.05, q, r, rb, probes, probes2), z.open * 0.85) : dim;
        c = c * (1 - fr) + o * fr;
    }
    // ---- what shines of itself
    if (kind == 3) c += DOME * k.glow.x * (0.42 + 0.40 * pow(saturate(1 - length((in.car.xy - float2(-0.012, 0.22)) * float2(16, 30))), 2.0)) * age.r * 2;
    int glowing = int(m.emit.w);
    if (glowing == 1) c += float3(tex.rgb) * m.color.rgb * m.emit.rgb * float3(0.50, 0.41, 0.29) * k.glow.y;
    else if (glowing == 3) c += float3(tex.rgb) * m.color.rgb * m.emit.rgb * (int(q.level.z) & 3 ? 1.0 : 0.0);
    return half4(half3(c), 1);
}
