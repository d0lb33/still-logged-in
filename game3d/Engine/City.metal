#include "Room.h"

// The open city: wet roads, rooms behind windows, cars, far blocks, sea, rain and lamps.
struct CityU {
    float4 air;              // where the grid of air light starts, 1 / its size
    float4 wind;             // how the lens moves, w = how much of the sky's rain reaches it
    float4 info;             // lamps, seconds, inside a car, road height under the lens
    float4 map;              // where the height map starts, 1 / its size
    float4 lamp[16];         // xyz of the nearest street lamps, w: 1 = tall sodium, 0 = old lantern
};
struct ThingU {
    float4 paint;            // body colour, w = 1 when it has one
    float4 level;            // lamps, brake lamps, indicators, rain on it
    float4 probe;            // which reflection of the first block, of the second, how much of the second, light inside
    uint4 lamp;              // its nearest lamps
};
constant float3 SODIUM = float3(1.0, 0.50, 0.17), LANTERN = float3(1.0, 0.32, 0.03);

static float3 lampColor(float kind) { return kind > 0.5 ? SODIUM * 95.0 : LANTERN * 40.0; }

constant bool BENT [[function_constant(5)]];                                 // a car that has been in a crash
#include "Bent.h"
#include "Dark.h"
struct DarkOut { float4 position [[position]]; float clip [[clip_distance]] [1]; };
vertex DarkOut darkVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant Node &node [[buffer(3)]], constant float &top [[buffer(4)]]) { DarkOut o; float4 p = node.m * float4(float3(v[i].p), 1); o.position = m * p; o.clip[0] = top - p.z; return o; }
struct ThingIn {                                                            // In, and which way the skin faced when the car was new
    float3 made [[function_constant(BENT)]];
    float4 position [[position]];
    float3 world;
    float3 n;
    float3 home;
    float2 t;
    float2 l;
    uint probe [[flat]];
};

#define IN_CITY
#include "Rain.metal"

// ---------------------------------------------------------------- the road
fragment half4 roadFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]],
                            texture2d<half> light [[texture(0)]], texture2d<half> way [[texture(3)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]],
                            texturecube_array<half> probes [[texture(9)]], texture2d<half> mirror [[texture(10)]], depth2d<float> shadow [[texture(11)]],
                            texture2d<half> water [[texture(12)]], constant RainU &rain [[buffer(10)]],
                            texture2d<half> pond [[texture(20)]], texture2d<half> near [[texture(21)]], texture2d<half> far [[texture(22)]], texture2d<float> kerb [[texture(23)]], texture2d<half> noise [[texture(24)]], texture2d<float> roof [[texture(25)]],
                            constant DarkU &dark [[buffer(13), function_constant(DARK)]], depthcube_array<float> unlit [[texture(46), function_constant(DARK)]], constant float4 *street [[buffer(6), function_constant(DARK)]], texture2d_array<half> breath [[texture(14), function_constant(DARK)]]) {
    float2 p = in.world.xy;
    float3 v = f.eye.xyz - in.world;
    float dist = length(v);
    v /= dist;
    float3 ng = normalize(in.n);
    int style = int(m.more.x);                                  // tar, white, yellow, setts, slab
    bool slab = style == 4, setts = style == 3, paint = style == 1 || style == 2;
    Puddles lie = puddles(p);
    float3 w = float3(water.sample(tiled, lie.a).rgb);
    w.r = mix(w.r, float(water.sample(tiled, lie.b).r), lie.mix_);

    float size = slab ? 2.7 : setts ? 5.0 : 3.0;
    float2 a = p / size, b = float2x2(cos(2.2), sin(2.2), -sin(2.2), cos(2.2)) * p * 0.91 / size + float2(0.37, 0.61);
    a.y = -a.y; b.y = -b.y;
    float3 col = float3(color.sample(tiled, a).rgb);
    float4 s = float4(shape.sample(tiled, a));
    if (!slab && !setts) {
        float pick = smoothstep(0.44, 0.56, w.g);
        col = mix(col, float3(color.sample(tiled, b).rgb), pick);
        s = mix(s, float4(shape.sample(tiled, b)), pick);
    }
    if (setts) s.b = saturate(dot(col, float3(1.6)));
    float2 stone = s.rg * 2 - 1;
    float slope = saturate((1 - ng.z) * 40.0);                  // water runs off a hill
    Water live = waterAt(p, ng, dist, !slab, rain, pond, near, far, kerb, noise, f.more.x);
    float wetness = wetAt(p, f);
    float covered = wetness < 0.995 || f.more.x < 0.98 ? shelterAt(p, in.world.z, rain.map, roof) : 0.0;       // under an awning it dries first and gets wet last
    wetness = mix(wetness, saturate((wetness - 0.55) / 0.45), covered);
    float depth = poolLevel(w.r, s.b, slab, setts, slope) + live.gutter + live.lift * 55.0 + live.eaves * 2.2 - (1 - f.more.x) * 3.4 - covered * (1 - saturate(f.more.x)) * 3.0;        // the streets dry from the high stones down, and the last of it stands in the ruts
    float pool = max(smoothstep(-0.7, 0.5, depth), saturate(live.stir * 14.0) * smoothstep(-2.6, -0.6, depth)), damp = smoothstep(-2.6, -0.2, depth);      // it thins out over the stones, and they are dark with water round it
    float3 dry = col * (slab ? float3(0.5, 0.48, 0.46) : setts ? float3(0.42, 0.41, 0.41) : float3(0.12, 0.125, 0.135));
    if (paint) {                                                // worn where the wheels go
        float worn = smoothstep(0.30, 0.62, s.b + (w.g - 0.5) * 0.7);
        dry = mix(style == 1 ? float3(0.42, 0.41, 0.38) : float3(0.46, 0.24, 0.025), dry, worn * 0.75);
    }
    float3 c = mix(dry, dry * float3(0.22, 0.22, 0.25), max(mix(0.45, 0.93, damp) * smoothstep(0.0, 0.6, wetness), damp * 0.9) * (paint ? 0.5 : 1.0));
    if (!slab && !setts && !paint) c = mix(c, float3(0.004), w.b * 0.6);
    float3 glow = float3(light.sample(sheet, in.l).rgb);
    if (DARK) glow = without(glow, in.world, ng, dark, unlit, street, breath);
    float3 lean = float3(way.sample(sheet, in.l).rgb) * 2 - 1;
    c *= glow * max(0.15, 1.0 + 1.6 * dot(stone, lean.xy) * (1 - pool));
    float graze = pow(1 - saturate(dot(v, ng)), 3.0);
    c += glow * (slab ? 0.022 : 0.075) * (0.25 + graze) * mix(0.35, 1.0, w.g) * (1 - pool) * mix(1.0, 0.45, damp) * (0.55 + 0.9 * s.b);

    float2 wave = live.slope / (1.0 + dist * 0.03) * max(smoothstep(-0.8, 0.5, depth), pool);          // no waves where it is only a skin
    float beaten = saturate(dist * 0.045 - 0.12) * 0.030;                    // rings too far off to draw still break a reflection into upright streaks
    float2 skin = mix(stone * 0.30, wave, pool);
    float3 n = normalize(ng + float3(skin, 0));
    float nv = saturate(dot(n, v)), flat_ = saturate(dot(v, ng));
    float fresnel = 0.02 + 0.98 * pow(1 - mix(flat_, nv, 0.5), 5.0);
    float film = mix(mix(0.16, 0.55, w.g) * (0.4 + 0.6 * damp) * smoothstep(0.05, 0.75, wetness), 1.0, pool);

    float level_ = saturate(1.5 - abs(in.world.z - f.fwd.w) * 5.0);          // the live mirror lies at one height only
    float3 image = 0;
    if (level_ > 0) {
        float2 uv = in.position.xy * f.size.zw;
        float2 push = float2(dot(float3(skin, 0), f.right.xyz) * f.right.w, dot(float3(skin, 0), f.ahead.xyz) * f.ahead.w) * 0.7;
        push.y = clamp(push.y, -0.22, 0.22);
        float2 many = float2(mirror.get_width(), mirror.get_height()), bx = dfdx(uv + push) * many, by = dfdy(uv + push) * many;
        float soft = clamp(0.5 * log2(max(max(dot(bx, bx), dot(by, by)), 1.0)) + min(length(wave) * 14.0, 1.6), 0.0, 5.0);     // small waves crowd many lamps into one pixel: take their mean, or it crawls
        if (pool > 0.98 && beaten < 0.002) image = float3(mirror.sample(smooth, uv + push, level(soft)).rgb);
        else {
            float jitter = fract(52.9829189 * fract(dot(in.position.xy, float2(0.06711056, 0.00583715))));
            float smear = mix(0.11, beaten, pool), lod = max(mix(2.6, soft, pool), log2(max(1.0, smear * 0.25 * float(mirror.get_height()))) - 0.7);      // as wide as the gap between looks, or it shows as dots
            for (int i = 0; i < 8; i++) {
                float k = (float(i) + jitter) / 8.0 * 2 - 1;
                image += float3(mirror.sample(smooth, uv + push * float2(0.35, 0.55 + 0.45 * pool) + float2(0, k * smear), level(lod)).rgb);
            }
            image *= 0.125;
        }
    }
    if (level_ < 1) image = mix(reflection(in.world, normalize(reflect(-v, n) + float3(0, 0, 0.02)), in.probe, mix(0.35, 0.05, pool), r, probes), image, level_);
    c = c * (1 - fresnel * film) + image * fresnel * film;
    if (live.froth > 0.01) c += (glow * 0.10 + image * 0.10) * live.froth * smoothstep(0.35, 0.75, w.g * 0.4 + s.b * 0.8) * (0.3 + 0.7 * pool);    // air beaten into it
    float3 l = 0;
    c += boltLight(in.world, n, f) * dry;
    float torch = torchLight(in.world, f, shadow, l);
    if (torch > 0) {
        float3 h = normalize(l + v);
        float back = paint ? 2.6 : 1.5;                                       // paint has glass beads in it: it throws headlamps back
        c += TORCH * torch * (dry * back + pow(saturate(dot(n, h)), mix(24.0, 400.0, pool)) * mix(0.10, 0.9, pool));
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- rooms behind windows: one picture each, walked into by the eye's ray
static float3 roomAt(float2 q, float3 d, float cell, texture2d<half> atlas) {
    // the box: x 0..1, y 0..0.75 up, z 0..1 deep; d points in
    float3 o = float3(q.x, q.y * 0.75, 0);
    d.z = max(d.z, 1e-3);
    float3 far = (select(float3(0, 0, 0), float3(1, 0.75, 1), d > 0) - o) / (d + select(float3(-1e-5), float3(1e-5), d > 0));
    float t = min(far.x, min(far.y, far.z));
    float3 h = o + d * t;
    // back to the picture, taken from one room's depth in front of the opening
    float k = 1.0 / (1.0 + h.z);
    float2 u = float2((h.x - 0.5) * k + 0.5, ((h.y - 0.375) * k + 0.375) / 0.75);
    u = clamp(u, 0.004, 0.996);
    float2 at = float2(fmod(cell, 8.0) + u.x, fmod(floor(cell / 8.0), 8.0) + 1 - u.y) / 8.0;
    return float3(atlas.sample(smooth, at, level(0.0)).rgb);
}
#include "Windows.h"
fragment half4 roomsFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Stander *who [[buffer(5)]], texture2d<half> atlas [[texture(7)]]) {
    float2 t = float2(in.t.x, 1 - in.t.y);                                   // cell + across, level + up
    float cell = floor(t.x), lit = floor(t.y);
    float2 q = t - float2(cell, lit);
    float3 n = normalize(in.n), v = normalize(in.world - f.eye.xyz);
    float3 x = normalize(cross(float3(0, 0, 1), n));                          // to the right as you look in
    float3 d = float3(dot(v, x), dot(v, float3(0, 0, 1)), -dot(v, n));
    // the picture shrinks with distance: blur it by hand, for its cells must not run into each other
    float px = length(fwidth(q)) * 512.0;
    float3 c = 0;
    if (px < 1.5) c = roomAt(q, d, cell, atlas);
    else for (int i = 0; i < 4; i++) c += 0.25 * roomAt(saturate(q + (float2(i & 1, i >> 1) - 0.5) * min(px / 512.0, 0.3)), d, cell, atlas);
    if (cell > 63.5) c = standing(c, q, d, cell, who[min(int(cell / 64.0) - 1, 1)], atlas);
    c = c * c * 1.0 + c * 0.35;                                              // lamps stand out of the picture
    c *= lit * 0.30 + (lit < 0.5 ? 0.012 : 0.0);
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- a block from far away
struct FarV { packed_float3 p; packed_ushort2 l; };
struct FarOut { float4 position [[position]]; float3 world; float2 l; float clip [[clip_distance]] [1]; };
struct FarIn { float4 position [[position]]; float3 world; float2 l; };
vertex FarOut farVertex(uint i [[vertex_id]], const device FarV *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]]) {
    FarOut o;
    o.world = v[i].p;
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    o.l = float2(v[i].l) / 65535.0; o.l.y = 1 - o.l.y;
    o.clip[0] = mirror ? o.world.z - f.fwd.w - 0.004 : 1.0;
    return o;
}
fragment half4 farFragment(FarIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], texture2d<half> picture [[texture(0)]]) {
    return half4(half3(fog(float3(picture.sample(sheet, in.l).rgb), in.world, r, f)), 1);
}

// ---------------------------------------------------------------- cars and other things that move: light out of the air, lamps that slide along the paint
static float3 airAt(float3 p, float3 n, constant CityU &u, texture2d_array<half> air, float ground) {
    float2 uv = (p.xy - u.air.xy) * u.air.zw;
    float up = saturate((p.z - ground - 0.7) / 1.9);
    float3 k = n * n, c = 0;
    int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    for (int i = 0; i < 3; i++) c += k[i] * mix(float3(air.sample(smooth, uv, side[i]).rgb), float3(air.sample(smooth, uv, 6 + side[i]).rgb), up);
    return c;
}
/// Water on lacquer. Drops of 1 to 4 mm stand still; the heavy ones let go, run down a door and leave a thin track, or creep back along the roof when the wind of driving pushes them.
/// q: metres on the panel, y against the way they run; px: a pixel in metres; go: how readily they run, 0...1
static float beads(float2 q, float t, float px, float go, thread float2 &tilt) {
    float wet = 0;
    for (int l = 0; l < 2; l++) {
        float s = l == 0 ? 62.0 : 145.0, seen = smoothstep(0.75, 0.35, px * s);      // too small to draw one by one: leave them out rather than let them glitter
        if (seen <= 0) continue;
        float2 g = q * s, cell = floor(g), h = hash22(cell + l * 91.0), h2 = hash22(cell + 7.0 + l * 13.0);
        if (h.x > (l == 0 ? 0.55 : 0.70)) continue;
        float rad = l == 0 ? 0.10 + 0.20 * h.y * h.y : 0.12 + 0.16 * h.y, soft_ = max(px * s / rad, 0.08);
        float2 d = (g - cell - 0.5 - 0.44 * (h2 - 0.5)) / rad;
        d.x *= 1 + 0.25 * (h2.y - 0.5);
        float r = length(d), k = smoothstep(1 + soft_ * 0.5, 1 - soft_ * 0.5, r) * seen;
        tilt = mix(tilt, d * (0.30 + 0.45 * r * r), k);
        wet = max(wet, k);
    }
    if (go > 0) {                                                             // one lane every 4 cm
        float lane = floor(q.x / 0.04);
        float2 h = hash22(float2(lane, 17.0)), h2 = hash22(float2(lane, 43.0));
        float pace = (0.05 + 0.22 * h.x) * go, long_ = 1.3 + h2.x, trip = t * pace / long_ + h.y, n = floor(trip);
        float2 h3 = hash22(float2(lane, fmod(n, 512.0) + 3.0));
        float f = trip - n, y = (1 - f - 0.02 * sin(f * 40.0 + h3.y * 6.0)) * long_ + (h2.y - 0.5) - 0.3;      // it goes in little rushes
        float mid = (lane + 0.3 + 0.4 * h3.x) * 0.04 + 0.0025 * sin(q.y * 31.0 + h3.y * 6.28) + 0.0012 * sin(q.y * 83.0 + h3.x * 6.28), up = q.y - y;
        float seen = smoothstep(0.009, 0.003, px) * step(h3.y, 0.7);
        float2 d = float2(q.x - mid, up < 0 ? up : up * 0.45) / (0.0022 + 0.0014 * h2.x);
        float r = length(d), k = smoothstep(1.15, 0.85, r) * seen;
        float w = (q.x - mid) / 0.0014, track = up > 0 ? smoothstep(1.4, 0.6, abs(w)) * exp(-up * 7.0) * seen : 0.0;
        tilt = mix(tilt, float2(w * 0.25, 0), track * 0.8);
        tilt = mix(tilt, d * (0.30 + 0.45 * r * r), k);
        wet = max(wet, max(k, track * 0.7));
    }
    return wet;
}
static float lampLevel(int k, float3 home, constant ThingU &q, float t) {       // lamps, brake, blink (1 left, 2 right, 3 both, +4 the bar on a police car's roof)
    if (k == 0) return 1;
    if (k != 3) return q.level[k - 1];
    int b = int(q.level.z);
    if (home.z > 1.42) return b & 4 ? step(0.5, fract(t * 1.6 + (home.x > 0 ? 0.0 : 0.5))) * step(0.35, fract(t * 6.4)) : 0.0;
    return (home.x > 0 ? b & 1 : b & 2) ? 1.0 : 0.0;
}
/// What the crash left of a lamp.
static float lampLeft(int k, float3 home, constant HarmU &h) {
    int s = home.x > 0 ? 0 : 1; bool front = home.y < 0;
    return k == 1 ? (front ? h.lamp[0][s] : h.lamp[1][s]) : k == 2 ? h.lamp[1][2 + s] : k == 3 ? (front ? h.lamp[0][2 + s] : h.lamp[2][s]) : 1.0;
}
/// The glass over a front lamp that was hit: only splinters are left in its frame.
static bool lensGone(float3 home, constant HarmU &h) {
    if (h.look.y < 0.5) return false;
    if (home.y > -2.02 || home.z < 0.56 || home.z > 0.80) return false;
    int s = home.x > 0 ? 0 : 1; float x = abs(home.x);
    if (h.lamp[2].w < 0.5 || (x < 0.62 ? h.lamp[0][s] : h.lamp[0][2 + s]) > 0.001) return false;      // from far off the old lamp is still in the mesh
    float2 c = float2(x - (x < 0.62 ? 0.479 : 0.738), home.z - 0.678);
    return length(c) < (0.60 + 0.55 * bentNoise(float2(atan2(c.y, c.x) * 2.4 + s * 9.0, s * 3.0))) * 0.085;
}
/// Broken paint: how much of it is down to the primer, and to bare steel. scuff: grain, hair scratches, cloud.
static float2 paintGone(float3 p, int leaf, float4 hurt, texture2d<float> scuff) {
    float2 q = leaf < 2 ? p.yx : leaf < 4 ? p.yz : p.xz;                                       // dragged along: the scratches run the long way
    float3 near = scuff.sample(tiled, q * float2(0.9, 2.6)).rgb, wide = scuff.sample(tiled, q * 0.37 + 0.3).rgb;
    float flakes = hurt.x * smoothstep(0.35, 0.62, wide.b);                                      // it does not flake all along a crease
    float chips = smoothstep(0.60, 0.72, flakes * 0.80 + (near.r - 0.5) * 0.6);
    float rubbed = smoothstep(0.25, 1.0, hurt.z) * smoothstep(0.30, 0.70, wide.b), scratch = smoothstep(1.0 - rubbed * 0.55, 1.06 - rubbed * 0.40, near.g) * smoothstep(0.02, 0.2, rubbed);
    return float2(max(chips, scratch * 0.55), max(smoothstep(0.78, 0.90, flakes * 0.80 + (near.r - 0.5) * 0.6), scratch * 0.35 * step(0.6, near.r)));
}
struct ThingArgs {
    texture2d_array<half> air; texturecube_array<half> a, b;
};
static float3 around(float3 p, float3 d, float rough, constant ThingU &q, constant RoomU &ra, constant RoomU &rb, texturecube_array<half> a, texturecube_array<half> b) {
    float3 c = reflection(p, d, uint(q.probe.x), rough, ra, a);
    if (q.probe.z > 0.01) c = mix(c, reflection(p, d, uint(q.probe.y), rough, rb, b), q.probe.z);
    return c;
}
fragment half4 thingFragment(ThingIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], constant ThingU &q [[buffer(5)]], constant CityU &u [[buffer(6)]], constant RoomU &rb [[buffer(7)]], constant RainU &rain [[buffer(10)]],
                             texture2d<half> open_ [[texture(0)]], texture2d<half> vary [[texture(6)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]],
                             texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]], texturecube_array<half> probes2 [[texture(15)]],
                             constant HarmU &harm [[buffer(12), function_constant(BENT)]], texture2d<float> scuff [[texture(42), function_constant(BENT)]], texture2d_array<float> skin [[texture(43), function_constant(BENT)]], texture2d_array<float> hurt_ [[texture(44), function_constant(BENT)]]) {
    half4 tex = color.sample(tiled, in.t), s = shape.sample(tiled, in.t);
    if (!WHOLE && tex.a < 0.5h) discard_fragment();
    float2 age = float2(vary.sample(sheet, in.l).rg);
    bool painted = m.emit.w < -1.5;
    float3 base = (painted && q.paint.w > 0 ? q.paint.rgb : float3(tex.rgb) * m.color.rgb) * age.r * 2;
    float metal = m.rough.z * (m.more.w > 0 ? float(s.a) : 1.0);
    float rough = clamp(mix(m.rough.x, m.rough.y, float(s.b)) + (age.g - 0.5), 0.04, 1.0);
    float3 v = normalize(f.eye.xyz - in.world), ng = normalize(in.n);
    if (BENT) ng = bentNormal(in.home, in.made, ng, harm, skin);
    if (dot(ng, v) < -0.02) ng = -ng;
    float3 n = bend(ng, (float2(s.rg) * 2 - 1) * m.rough.w, in.world, in.t);
    if (q.level.w < 0) {                                                      // somebody who has stood in the rain: wet cloth is darker and has a shine, most on the shoulders
        float soak = mix(0.35, 1.0, smoothstep(-0.2, 0.7, ng.z)); base *= 1 - 0.40 * soak; rough = mix(rough, 0.40, 0.65 * soak);
    }
    float3 dn = fwidth(n);
    rough = sqrt(min(1.0, rough * rough + min(0.18, 0.4 * dot(dn, dn))));
    float nv = saturate(abs(dot(n, v))) + 1e-4;
    float open = saturate(float(open_.sample(sheet, in.l).g));
    float ground = u.info.w, coat = m.more.x;
    if (BENT) {
        if (m.more.x > 0.9 && !painted && lensGone(in.home, harm)) discard_fragment();
        // Any other car's lamp is one piece of plastic: what is left of it stands in splinters round the edge of a dark hole.
        if (harm.look.y < 0.5 && m.emit.w >= 0 && lampLeft(int(m.emit.w), in.home, harm) < 0.001) {
            float2 c = in.home.xz * 38.0; float k = bentNoise(c * 0.35 + 3.0) * 0.6 + bentNoise(c.yx * float2(1.0, 0.45) + 11.0) * 0.4;
            if (k > 0.44) discard_fragment();
            base *= 0.16;
        }
        if (dot(in.made, in.made) > 0.2) {
            int leaf = leafOf(in.home, in.made, harm);
            float4 hurt = hurt_.sample(leafed, leafAt(leaf, in.home, harm), leaf);
            open *= 1 - 0.58 * hurt.w;                                      // the bottom of a fold sees little of the street
            if (painted) {
                float2 gone = paintGone(in.home, leaf, hurt, scuff);
                base = mix(base, float3(0.105, 0.088, 0.078), gone.x);
                base = mix(base, float3(0.30, 0.295, 0.29), gone.y);
                metal = mix(metal, 0.85, gone.y);
                rough = mix(rough, 0.62, max(gone.x, gone.y * 0.5));
                coat *= 1 - gone.x;
            } else rough = min(1.0, rough + 0.25 * saturate(hurt.z + hurt.y * 0.4));
        }
    }
    float3 e = airAt(in.world, n, u, air, ground) * open;
    e += q.probe.w * open * float3(1.0, 0.75, 0.45);                          // lamps inside: a bus, a dashboard
    float3 f0 = mix(float3(0.04), base, metal);
    float3 c = base * (1 - metal) * e;
    float shut = saturate(open * 1.6);                                        // deep places reflect nothing
    c += around(in.world, reflect(-v, n), rough, q, r, rb, probes, probes2) * envelope(f0, rough, nv) * shut;

    int glowing = int(m.emit.w);                                              // a lens is coloured plastic until its lamp burns
    if (glowing >= 0) c += base * m.emit.rgb * lampLevel(glowing, in.home, q, f.eye.w) * (BENT ? lampLeft(glowing, in.home, harm) : 1.0);
    float3 nc = ng;
    float wet = 0;
    if (coat > 0) {
        float2 tilt = 0;
        float close = saturate(1.6 - distance(in.world, f.eye.xyz) * 0.16) * max(0.0, q.level.w);
        if (close > 0) {                                                      // rain standing on the lacquer
            float3 flat = normalize(cross(dfdx(in.home), dfdy(in.home)));
            float2 g = abs(flat.z) > 0.6 ? in.home.xy : abs(flat.x) > abs(flat.y) ? in.home.yz : in.home.xz;
            bool top = abs(flat.z) > 0.6;
            float back = top ? -1.0 : 1.0, px = length(fwidth(in.home)) * 0.55;
            wet = beads(float2(g.x, g.y * back), f.eye.w, px, top ? smoothstep(12.0, 26.0, length(rain.go.xyz)) : 1.0, tilt) * close;
            tilt.y *= back;
            nc = normalize(ng + (abs(ng.z) > 0.6 ? float3(tilt, 0) : abs(ng.x) > abs(ng.y) ? float3(0, tilt) : float3(tilt.x, 0, tilt.y)) * wet);
        }
        float cv = saturate(abs(dot(nc, v))) + 1e-4;
        float fr = (0.045 + 0.955 * pow(1 - cv, 5.0)) * coat;
        c = c * (1 - fr) + around(in.world, reflect(-v, nc), 0.03, q, r, rb, probes, probes2) * fr * shut;
    }
    for (int i = 0; i < 4; i++) {                                             // each street lamp, as a light of its own
        float4 L = u.lamp[q.lamp[i]];
        float3 l = L.xyz - in.world;
        float r2 = dot(l, l);
        if (r2 > 900) continue;
        l /= sqrt(r2);
        float3 h = normalize(l + v), E = lampColor(L.w) * smoothstep(900.0, 500.0, r2) / (r2 + 1.0) * shut;
        float nl = saturate(dot(n, l)), cl = saturate(dot(nc, l));
        float fr = pow(1 - saturate(dot(h, v)), 5.0);
        c += E * nl * (f0 + (1 - f0) * fr) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.12)) * M_PI_F * 0.5;
        if (coat > 0) c += E * cl * coat * (0.04 + 0.96 * fr) * min(ggx(saturate(dot(nc, h)), nv, cl + 1e-3, 0.09), 60.0) * M_PI_F * 0.5;
    }
    float3 l = 0;
    c += boltLight(in.world, n, f) * (base * (1 - metal) + f0 * 0.5 + coat * 0.03);
    float t = torchLight(in.world + ng * 0.02, f, shadow, l);
    if (t > 0) {
        float3 h = normalize(l + v);
        float nl = saturate(dot(n, l));
        c += TORCH * t * nl * (base * (1 - metal) + (f0 + coat * 0.05) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.1)) * M_PI_F);
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}
// ---------------------------------------------------------------- people: every point of every frame is stored; two frames of the walk and two of the wait are blended
struct FolkPoint { packed_short3 p; packed_char2 n; };
struct FolkLook { uchar4 c; uchar4 g; };
struct FolkU { float4 at; float4 frame; uint4 lamp; };                       // where, yaw; walk frame, wait frame, how much they stand, points
struct FolkOut { float4 position [[position]]; float3 world; float3 n; float3 c; float3 g; uint k [[flat]]; float clip [[clip_distance]] [1]; };
struct FolkIn { float4 position [[position]]; float3 world; float3 n; float3 c; float3 g; uint k [[flat]]; };
static float3 unfold(float2 e) {
    float3 n = float3(e, 1 - abs(e.x) - abs(e.y));
    if (n.z < 0) n.xy = (1 - abs(n.yx)) * select(float2(-1), float2(1), n.xy >= 0);
    return n;
}
static void folkAt(uint i, constant FolkU &q, const device FolkPoint *v, thread float3 &p, thread float3 &n) {
    uint count = uint(q.frame.w);
    float w = q.frame.x, s = q.frame.y, still = q.frame.z;
    uint f[4] = {uint(w) % 24, (uint(w) + 1) % 24, 24 + uint(s) % 24, 24 + (uint(s) + 1) % 24};
    float k[4] = {(1 - fract(w)) * (1 - still), fract(w) * (1 - still), (1 - fract(s)) * still, fract(s) * still};
    p = 0; n = 0;
    for (int a = 0; a < 4; a++) {
        if (k[a] <= 0.001) continue;
        FolkPoint x = v[f[a] * count + i];
        p += k[a] * float3(short3(x.p)) * 0.0005;
        n += k[a] * unfold(max(float2(char2(x.n)) / 127.0, -1.0));
    }
    float c = cos(q.at.w), d = sin(q.at.w);
    p = float3(c * p.x - d * p.y, d * p.x + c * p.y, p.z) + q.at.xyz;
    n = float3(c * n.x - d * n.y, d * n.x + c * n.y, n.z);
}
vertex FolkOut folkVertex(uint i [[vertex_id]], uint k [[instance_id]], const device FolkPoint *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], const device FolkLook *look [[buffer(3)]], constant FolkU *q [[buffer(4)]]) {
    FolkOut o;
    folkAt(i, q[k], v, o.world, o.n);
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    o.clip[0] = mirror ? o.world.z - f.fwd.w : 1;
    float3 c = float3(look[i].c.rgb) / 255.0;
    o.c = c * c;
    o.g = float3(look[i].c.a, look[i].g.x, look[i].g.y) / 255.0;
    o.k = k;
    return o;
}
vertex float4 folkShadowVertex(uint i [[vertex_id]], uint k [[instance_id]], const device FolkPoint *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant FolkU *q [[buffer(4)]]) {
    float3 p, n;
    folkAt(i, q[k], v, p, n);
    return f.torchProj * float4(p, 1);
}
fragment half4 folkFragment(FolkIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant FolkU *all [[buffer(5)]], constant CityU &u [[buffer(6)]],
                            depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]]) {
    constant FolkU &q = all[in.k];
    float3 n = normalize(in.n), v = normalize(f.eye.xyz - in.world);
    float open = in.g.x, rough = clamp(in.g.y, 0.12, 1.0), sheen = in.g.z;
    float nv = saturate(dot(n, v)) + 1e-4, rim = pow(1 - nv, 3.0);
    float3 e = airAt(in.world, n, u, air, q.at.z) * open;
    float3 c = in.c * e;
    float3 back = airAt(in.world, reflect(-v, n), u, air, q.at.z) * open;      // the wet cloth takes a soft picture of the street's light
    c += back * (0.04 + 0.5 * pow(1 - nv, 5.0)) * (1 - rough) * 1.4 + e * rim * sheen * 0.10;
    for (int i = 0; i < 4; i++) {
        float4 L = u.lamp[q.lamp[i]];
        float3 l = L.xyz - in.world;
        float r2 = dot(l, l);
        if (r2 > 900) continue;
        l /= sqrt(r2);
        float3 h = normalize(l + v), E = lampColor(L.w) * smoothstep(900.0, 500.0, r2) / (r2 + 1.0) * saturate(open * 1.6);
        float nl = saturate(dot(n, l)), fr = pow(1 - saturate(dot(h, v)), 5.0);
        c += E * nl * ((0.04 + 0.96 * fr) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F * 0.5 + sheen * rim * 0.12);
    }
    float3 l = 0;
    c += boltLight(in.world, n, f) * in.c;
    float t = torchLight(in.world + n * 0.03, f, shadow, l);
    if (t > 0) {
        float3 h = normalize(l + v);
        float nl = saturate(dot(n, l));
        c += TORCH * t * (nl * (in.c + 0.04 * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F) + sheen * rim * 0.05);
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}
fragment half4 thingGlowFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], constant ThingU &q [[buffer(5)]],
                                 constant HarmU &harm [[buffer(12), function_constant(BENT)]]) {
    int k = int(m.emit.w);                                                   // white, lamps, brake, blink
    float level = lampLevel(k, in.home, q, f.eye.w);
    if (BENT) level *= lampLeft(k, in.home, harm);
    float3 v = normalize(f.eye.xyz - in.world);
    float3 c = m.color.rgb * level * mix(0.55, 1.0, sqrt(saturate(abs(dot(normalize(in.n), v)))));
    c += m.color.rgb / max(max3(m.color.r, m.color.g, m.color.b), 0.01) * 0.014;
    return half4(half3(fog(c, in.world, r, f)), 1);
}
struct GlassSheet { float4 o; float4 u; float4 v; float4 n; };               // lower left corner; ways along and up, w = 1 / metres; out
struct GlassU {                                                              // mirrors Glass.GlassU
    GlassSheet sheet[6];
    float4 blade[2];                                                         // on the windscreen: heel and tip in millimetres
    float4 moved;                                                            // how far each has turned since the last picture, radians
    float4 info;                                                             // sheets (less than none: no water at all), is there a picture of the scene, mist, 1 = the lighter step
    float4 lamp[10]; float4 glow[10];                                        // the brightest things about, as flares
};
// What the eye finds this way: the picture itself where it shows it, the nearest reflection where it does not.
static float3 glassSeen(float3 p, float3 d, float lod, constant Frame &f, constant GlassU &g, constant ThingU &q, constant RoomU &r, constant RoomU &rb, texturecube_array<half> a, texturecube_array<half> b, texture2d<half> scene) {
    float4 c = f.viewProj * float4(d, 0);
    float2 uv = float2(c.x, -c.y) / max(c.w, 1e-3) * 0.5 + 0.5, e = smoothstep(0.0, 0.08, uv) * smoothstep(1.0, 0.92, uv);
    float k = c.w > 0.05 && g.info.y > 0.5 ? e.x * e.y : 0.0;
    float3 o = 0;
    if (k < 1) o = around(p, d, 0.05, q, r, rb, a, b) * 0.8;
    if (k > 0) o = mix(o, float3(scene.sample(smooth, uv, level(lod)).rgb), k);
    return o;
}
fragment half4 thingGlassFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Node &node [[buffer(3)]], constant Mat &m [[buffer(4)]], constant ThingU &q [[buffer(5)]], constant CityU &u [[buffer(6)]], constant RoomU &rb [[buffer(7)]], constant GlassU &g [[buffer(9)]],
                                  texture2d<half> open_ [[texture(0)]], texturecube_array<half> probes [[texture(9)]], texture2d_array<half> air [[texture(14)]], texturecube_array<half> probes2 [[texture(15)]],
                                  array<texture2d<half>, 7> water [[texture(32)]], texture2d<half> scene [[texture(39)]], texture2d<half> grime [[texture(40)]],
                                  constant HarmU &harm [[buffer(12), function_constant(BENT)]], texture2d<half> cracks [[texture(41), function_constant(BENT)]], texture2d<half> crumbs [[texture(45), function_constant(BENT)]]) {
    if (BENT && lensGone(in.home, harm)) discard_fragment();
    float3 v = normalize(f.eye.xyz - in.world), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float nv = saturate(dot(n, v)), fr = 0.04 + 0.96 * pow(1 - nv, 5.0);
    float shut = saturate(float(open_.sample(sheet, in.l).g) * 1.8), dist = distance(in.world, f.eye.xyz);
    float3 flat = normalize(cross(dfdx(in.home), dfdy(in.home)));            // the pane's own way of facing, whichever way the car is turned
    float2 px = float2(length(dfdx(in.home)), length(dfdy(in.home))) * 1000;  // millimetres to a pixel

    // the water here: which sheet this is, and where on it
    float4 w = 0;
    float3 x = 0, y = 0;
    float2 mm = 0;
    int which = -1;
    if (m.more.y > 0 && dist < 30 && g.info.x >= 0) {
        for (int k = 0; k < int(g.info.x); k++) {
            float3 d = in.home - g.sheet[k].o.xyz;
            float2 e = float2(dot(d, g.sheet[k].u.xyz) * g.sheet[k].u.w, dot(d, g.sheet[k].v.xyz) * g.sheet[k].v.w);
            if (abs(dot(d, g.sheet[k].n.xyz)) < 0.09 && all(e > -0.03) && all(e < 1.03) && abs(dot(flat, g.sheet[k].n.xyz)) > 0.7) {
                which = k; x = g.sheet[k].u.xyz; y = g.sheet[k].v.xyz;
                mm = e * 1000 / float2(g.sheet[k].u.w, g.sheet[k].v.w);
                float per = float(water[k].get_width()) * g.sheet[k].u.w * 0.001;
                w = float4(water[k].sample(smooth, float2(e.x, 1 - e.y), level(max(0.0, log2(max(px.x, px.y) * per) + 0.85))));      // the eye looks at the road: a little soft
                break;
            }
        }
        if (which < 0) {                                    // somebody else's car
            float3 up = abs(flat.z) > 0.8 ? float3(0, 1, 0) : float3(0, 0, 1);
            y = normalize(up - flat * dot(up, flat)); x = cross(y, flat);
            mm = float2(dot(in.home, x), dot(in.home, y)) * 1000;
            w = float4(water[6].sample(tiled, float2(mm.x, -mm.y) / 600.0));
        }
        x = normalize((node.m * float4(x, 0)).xyz + 1e-6); y = normalize((node.m * float4(y, 0)).xyz + 1e-6);
    }
    // Our own car from the street, with somebody in it: the panes give back less, and one sees who sits there.
    float seen = which >= 0 && dist > 1.8 ? smoothstep(0.06, 0.12, q.probe.w) : 0.0;
    float cover = saturate(w.a) * (1 - 0.45 * seen), film = saturate(w.b) * (1 - cover);
    float2 s = w.xy / max(saturate(w.a), 0.06);
    float3 c = around(in.world, reflect(-v, n), 0.03, q, r, rb, probes, probes2) * fr * shut * 1.4 * (1 - cover * 0.7) * (1 - 0.6 * seen);
    float veil = fr * 0.6 + (1 - m.color.g) * 0.9;

    if (cover > 0.01) {                                                      // a lens: the street upside down in it, and every lamp a point
        float3 d = normalize(-v - (x * s.x + y * s.y) * 0.85);
        float bent = max(length(dfdx(d)), length(dfdy(d)));
        float lod = clamp(log2(bent * f.ahead.w * 0.25 * f.size.y), 1.0, 5.5);
        float3 b = glassSeen(in.world, d, lod, f, g, q, r, rb, probes, probes2, scene);
        float fine = max(0.028, bent * 0.8);
        for (int k = 0; k < (g.info.w > 0.5 ? 5 : 10); k++) {
            float3 l = g.lamp[k].xyz - in.world;
            float far = length(l), a = length(cross(l / far, d));
            if (g.glow[k].w > 0 && dot(l, d) > 0 && a < fine * 2) b += g.glow[k].rgb * 7.0 * exp(-far * 0.012) * exp(-a * a / (fine * fine) * 2.0) * min(1.0, 0.045 / fine);
        }
        c += b * cover * (0.80 - 0.35 * dot(s, s));                          // dark where it is steepest
        veil = mix(veil, 1.0, cover * 0.93);
        float3 out = which >= 0 ? normalize((node.m * float4(g.sheet[which].n.xyz, 0)).xyz) : dist > 1.8 ? n : -n;
        if (dot(out, v) > 0) {                                               // from the street: its round face throws back the sky and the lamps
            float3 h = normalize(out + (x * s.x + y * s.y) * 1.1), t = reflect(-v, h);
            float shine = 0.03 + 0.97 * pow(1 - saturate(dot(h, v)), 5.0), wide = max(0.05, 2 * max(length(dfdx(h)), length(dfdy(h))));
            float3 back = around(in.world, t, 0.08, q, r, rb, probes, probes2) * 1.5;
            for (int k = 0; k < (g.info.w > 0.5 ? 5 : 10); k++) {
                float3 l = g.lamp[k].xyz - in.world;
                float far = length(l), a = length(cross(l / far, t));
                if (g.glow[k].w > 0 && dot(l, t) > 0) back += g.glow[k].rgb * 26.0 * exp(-far * 0.012) * exp(-a * a / (wide * wide) * 2.0) * min(1.0, 0.09 / wide);
            }
            c += back * shine * cover;
        }
    }
    if (dist < 1.8) {                                                        // from the seat
        if (film > 0.02 && which == 0 && g.info.w < 0.5) {                                     // the film the rubber leaves is grooved: lamps smear along the blade
            float2 arm = mm - g.blade[0].xy;
            float held = 1;
            for (int k = 0; k < 2; k++) {
                float2 to = mm - g.blade[k].xy, ab = g.blade[k].zw - g.blade[k].xy;
                if (dot(to, to) < dot(ab, ab) * 1.01) arm = to;
                float at = saturate(dot(to, ab) / dot(ab, ab));              // the last picture still shows the blade where it was
                held *= smoothstep(12.0, 26.0, length(to - ab * at) - at * length(ab) * g.moved[k]);
            }
            float3 way = x * normalize(arm).x + y * normalize(arm).y;
            float3 sum = 0;
            float all_ = 0;
            for (int k = -3; k <= 3; k++) {
                float a = float(k) * 0.024, e = exp(-a * a * 330.0);
                float4 h = f.viewProj * float4(normalize(-v + way * a), 0);
                sum += e * float3(scene.sample(smooth, float2(h.x, -h.y) / max(h.w, 1e-3) * 0.5 + 0.5, level(k == 0 ? 1.5 : 2.5)).rgb);
                all_ += e;
            }
            float k = film * held * 0.62 * g.info.y;                                 // for as long as it holds together the world swims in it
            c = c * (1 - k) + sum / all_ * k * 1.06;
            veil = mix(veil, 1.0, k);
        }
        float2 uv = in.position.xy * f.size.zw;
        float3 haze = g.info.y > 0.5 ? float3(scene.sample(smooth, uv, level(6.0)).rgb) : airAt(in.world, -v, u, air, u.info.w) * 0.3;
        float2 dirt = float2(grime.sample(tiled, mm / float2(1000, -500)).rg);
        c += haze * (dirt.r * 0.05 + dirt.g * 0.07) * m.more.y;
        if (which >= 0) {                                                    // breath on the inside, where the heater does not reach
            float2 all_ = 1000 / float2(g.sheet[which].u.w, g.sheet[which].v.w), e = min(mm, all_ - mm);
            float edge = min(e.x * (which == 0 ? 0.55 : 1.0), which == 0 ? all_.y - mm.y : e.y) + 26 * sin(mm.x * 0.021 + 1.3 * sin(mm.y * 0.017)) * sin(mm.y * 0.026 + 0.7);
            float reach = 105.0 * (1 + (which == 0 ? 0.9 : 2.6) * (g.info.z - 0.45));             // 0.45 is an ordinary wet night; the colder, the further in, and the sides before the windscreen
            float mist = g.info.z * smoothstep(max(reach, 30.0), 0.0, edge);
            float thick = max(0.0, g.info.z - 0.45);
            c = mix(c, c * 0.6 + haze * (0.75 + 2.2 * thick) + float3(0.0012, 0.0014, 0.0017) * (1 + 5 * thick), mist * (0.55 + 0.8 * thick));
            veil += mist * (0.42 + 1.4 * thick) * (1 - veil);
        }
    } else c += airAt(in.world, -v, u, air, u.info.w) * (0.004 + 0.02 * film);
    if (BENT) {
        float4 k = 0; float share = 1; bool own = harm.look.y > 0.5;
        if (harm.crack[0].w > 0 && in.home.z > harm.pane.x && in.home.y < harm.pane.y && abs(in.home.x) < harm.pane.z && abs(flat.y) > 0.4) {       // the windscreen: it cracks and stays
            float3 d = in.home - harm.crack[0].xyz;
            float2 at = float2(d.x, -sign(d.z) * length(d.yz)) / float2(1.6, 0.8);
            k = all(abs(at) < 0.5) ? float4(cracks.sample(smooth, at + 0.5, bias(-0.8))) : float4(0, 0, 0.5, 0);
            if (!own) { share = 0.45; k.g *= 0.35; k.b = 0.5; }                 // somebody sits behind it, and is to be seen
        } else if (!own && abs(flat.x) > 0.6 && in.home.z > harm.pane.x) {
            int side = in.home.x > 0 ? 1 : 2;
            if (harm.crack[side].w > 0 && abs(harm.crack[side].y - in.home.y) < 0.75) {      // out of its frame but for a few crumbs along the edge
                if (in.home.z > harm.pane.x + 0.075 + 0.05 * bentNoise(in.home.yz * 23.0)) discard_fragment();
                k = float4(1, 0, 0.5, 1); share = 0.5;
            }
        } else if (own && abs(flat.x) > 0.6 && in.home.z > 0.90) {                                                                    // a door's window: it goes to crumbs, and most of them fall
            int side = in.home.x > 0 ? 1 : 2; bool front = in.home.y < 0.275;
            if (harm.crack[side].w > 0 && abs(harm.crack[side].y - (front ? -0.16 : 0.69)) < 0.62) {
                k = float4(crumbs.sample(smooth, float2((in.home.y - (front ? -0.60 : 0.275)) / (front ? 0.875 : 0.83), 1 - (in.home.z - 0.925) / 0.44)));
                if (k.g < 0.5) discard_fragment();
                k.g = 0; share = 0.55;
            }
        }
        if (k.w > 0) {
            // Every splinter has moved a little: what is behind it stands beside where it was, and it catches another lamp.
            float lean = (k.b - 0.5) * 2;
            float2 uv = in.position.xy * f.size.zw;
            bool seen = g.info.y > 0.5;
            // the picture is the last one, with these cracks in it: whatever is taken from it must come back weaker, or it would feed on itself
            float3 street = airAt(in.world, -v, u, air, u.info.w), glow = seen ? min(float3(scene.sample(smooth, float2(uv.x + lean * 0.12, uv.y * 0.55), level(6.0)).rgb), 0.35) * 0.45 + street * 0.12 : street * 0.3;
            if (seen && abs(lean) > 0.04) {
                float3 moved = float3(scene.sample(smooth, uv + float2(lean, lean * 0.5) * 0.022, level(0.0)).rgb);
                c = mix(c, moved * 0.94 + glow * abs(lean) * 0.10, 0.36); veil = mix(veil, 1.0, 0.36);          // less than half, or picture after picture it smears
            }
            float turn = 0.45 + 1.2 * bentNoise(in.home.xz * 23.0);                 // each length of a crack catches something else
            c = mix(c, glow * 1.25 * turn + 0.012, k.r * share); veil = mix(veil, 0.97, k.r * share);
            c = mix(c, glow * 1.3 + 0.010, k.g * 0.9); veil = mix(veil, 1.0, k.g * 0.9);
        }
    }
    return half4(half3(f.wet.x > 0.5 ? mix(c, throughAir(c, saturate(veil), in.world, f), airShare(f)) : fog(c, in.world, r, f)), half(saturate(veil)));
}

// ---------------------------------------------------------------- marks on the ground: a car's shadow, the pool of its lamps, the red of its brakes
struct Mark { float4x4 m; float4 color; };                                  // a flat square -1..1, w: 0 shadow, 1 headlamps, 2 soft glow
struct MarkOut { float4 position [[position]]; float2 st; float4 color [[flat]]; float3 world; };
vertex MarkOut markVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device Mark *b [[buffer(4)]]) {
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    MarkOut o;
    float4 w = b[k].m * float4(s, 0, 1);
    o.world = w.xyz;
    o.position = f.viewProj * w;
    o.position.z += 0.00006;                                                // reverse depth: a hair nearer than the road
    o.st = s; o.color = b[k].color;
    return o;
}
fragment half4 shadeFragment(MarkOut in [[stage_in]]) {
    float2 d = max(abs(in.st) - float2(0.62, 0.80), 0.0) / float2(0.38, 0.20);
    float k = smoothstep(1.0, 0.0, length(d));
    return half4(half3(0), half(k * min(in.color.r * 1.15, 0.94)));
}
// ---------------------------------------------------------------- what a crash leaves on the road. color: how much, a number of its own, half its size in metres, 10 crumbs of glass or 11 coolant
fragment half4 spillFragment(MarkOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant CityU &u [[buffer(6)]], texture2d_array<half> air [[texture(14)]], depth2d<float> shadow [[texture(11)]], texture2d<half> crumbs [[texture(47)]], texture2d<half> coolant [[texture(48)]], texture2d<half> paving [[texture(49)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(4));
    float edge = length(in.st);
    float3 v = normalize(f.eye.xyz - in.world), lit = airAt(in.world, float3(0, 0, 1), u, air, in.world.z), l = 0;
    float t = torchLight(in.world + float3(0, 0, 0.02), f, shadow, l);
    lit += TORCH * t * (0.15 + 0.5 * saturate(l.z));
    if (in.color.w < 10.5) {
        float2 q = in.st * 0.5;
        float4 k = float4(crumbs.sample(s, q + 0.5)), c = float4(crumbs.sample(s, float2(-q.y, q.x) * 1.35 + 0.5));      // the same heap once more, turned and smaller
        if (c.r > k.r) k = c;
        float a = k.r * smoothstep(1.0, 0.9, edge) * step(k.b, in.color.x);           // fewer of them, not fainter ones
        if (a < 0.02) discard_fragment();
        // Every crumb is a small mirror that lies its own way: a few of them answer from where you stand.
        float2 turn = v.xy * 9.0 + v.z * 5.0;
        float hit = pow(saturate(cos((k.b * 40.0 + turn.x) * 1.7) * cos(k.b * 91.0 + turn.y * 1.3)), 60.0);
        float3 c1 = lit * (0.07 + 0.25 * k.g) + lit * hit * 5.0 * k.g + float3(0.0010, 0.0016, 0.0020) * k.g;
        return half4(half3(c1 * a), half(a * (0.25 + 0.5 * k.g)));
    }
    if (in.color.w > 11.5) {                                                            // the slab broke where a post stood: cracks, earth, and no edge of its own
        float4 k = float4(paving.sample(s, in.st * 0.5 + 0.5));
        float a = max(k.r * 0.85, k.g * 0.92) * smoothstep(1.0, 0.86, edge), lean = (k.b - 0.5) * 0.5;
        float3 earth = float3(0.055, 0.042, 0.030) * lit * k.g * (1 - k.r) * 0.5;
        float shade = max(-lean, 0.0) * (1 - a) * smoothstep(1.0, 0.86, edge);
        return half4(half3(earth * a + lit * 0.05 * max(lean, 0.0) * (1 - a)), half(a + shade));
    }
    float4 k = float4(coolant.sample(s, in.st * 0.5 + 0.5));
    float a = saturate(k.r * in.color.x * smoothstep(1.0, 0.8, edge));
    if (a < 0.01) discard_fragment();
    float shine = 0.02 + 0.98 * pow(1 - saturate(v.z), 5.0);
    float3 green = float3(0.10, 0.42, 0.16) * lit * 0.20 * k.g + lit * k.b * 0.05;
    return half4(half3((green + float3(0.004, 0.007, 0.012) * shine * 2.0) * a), half(a * 0.42));
}
fragment half4 poolFragment(MarkOut in [[stage_in]], constant Frame &f [[buffer(1)]]) {
    float k;
    if (in.color.w < 1.5) {                                                 // st.y -1 at the bumper, 1 at the far end
        float u = in.st.y * 0.5 + 0.5, x = in.st.x / (0.22 + 0.78 * u);
        k = exp(-x * x * 3.0) * smoothstep(0.02, 0.16, u) * pow(1 - u, 1.6);
    } else if (in.color.w > 2.5) {                                          // the lighthouse: a beam seen from the side, in rain
        float u = in.st.y * 0.5 + 0.5, x = in.st.x / (0.05 + 0.95 * u);
        return half4(half3(in.color.rgb * exp(-x * x * 3.5) * smoothstep(1.0, 0.75, abs(x)) * pow(1 - u, 1.4) * smoothstep(0.0, 0.01, u) / (0.12 + u) * lightThroughAir(in.world, f)), 1);
    } else k = pow(saturate(1 - dot(in.st, in.st)), 2.0);
    float g = 0.88 + 0.12 * sin(in.world.x * 9.1 + 2 * sin(in.world.y * 5.3)) * sin(in.world.y * 7.7);
    return half4(half3(in.color.rgb * k * g * exp(-distance(in.world, f.eye.xyz) * 0.006)), 1);
}

// ---------------------------------------------------------------- lamps: a hot middle and a halo in wet air
struct Flare { float4 at; float4 color; };                                  // w = size of the hot spot, w = size of the halo
struct FlareOut { float4 position [[position]]; float2 st; float3 color [[flat]]; float2 k [[flat]]; };
vertex FlareOut flareVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], const device Flare *b [[buffer(4)]]) {
    FlareOut o;
    float3 p = b[k].at.xyz;
    if (dot(b[k].color.rgb, float3(1)) < 1e-4) { o.position = float4(2, 2, 2, 1); return o; }
    float d = distance(p, f.eye.xyz);
    float4 c = (mirror ? f.mirrorProj : f.viewProj) * float4(p + normalize(f.eye.xyz - p) * clamp(d * 0.03, 0.05, 0.25), 1);   // in front of its glass, but not of a bonnet between
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float size = max(b[k].color.w, c.w * 2.4 / (f.ahead.w * f.size.y));    // never smaller than a couple of pixels, or it would sparkle
    c.xy += s * size * float2(f.right.w, f.ahead.w);
    o.position = c;
    o.st = s;
    o.color = b[k].color.rgb * airLeft(p, d, f);
    o.k = float2(b[k].at.w / size, (b[k].color.w / size) * (b[k].color.w / size));
    return o;
}
fragment half4 flareFragment(FlareOut in [[stage_in]]) {
    float r = length(in.st), hot = max(in.k.x, 0.02);
    float k = 0.05 * exp(-r * 4.2) * saturate(1 - r) + 14.0 * exp(-r * r / (hot * hot)) * saturate(1 - r);
    return half4(half3(in.color * k * in.k.y), 1);
}

// ---------------------------------------------------------------- the sky over a town: the storm above, sodium caught under it
struct CitySky { float4 position [[position]]; float3 ray; };
vertex CitySky citySkyVertex(uint i [[vertex_id]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]]) {
    float2 p = float2((i << 1) & 2, i & 2) * 2 - 1;
    CitySky o;
    o.position = float4(p, 0, 1);
    o.ray = f.fwd.xyz + f.right.xyz * (p.x / f.right.w) + f.up.xyz * (p.y / f.ahead.w);
    o.ray.z *= mirror ? -1.0 : 1.0;
    return o;
}
static float3 cityGlow(float3 d, float3 eye) {
    // brightest over the middle of the town, gone out at sea
    float2 to = float2(0, 90) - eye.xy;
    float far = length(to), side = dot(normalize(d.xy + 1e-4), to / max(far, 1.0));
    float over = mix(0.55 + 0.45 * side, 1.0, saturate(1 - far / 260.0));
    float low = exp(-max(d.z, 0.0) * 4.2);
    return (float3(0.030, 0.0165, 0.0085) * low + float3(0.0042, 0.0036, 0.0036)) * over;
}
fragment half4 citySkyFragment(CitySky in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<half> sky [[texture(0)]]) {
    float3 d = normalize(in.ray);
    d.z = max(d.z, 0.004);
    float2 uv = float2(0.5 + atan2(d.x, d.y) / (2 * M_PI_F), 0.5 - asin(clamp(d.z, -1.0, 1.0)) / M_PI_F);
    float3 c = float3(sky.sample(wrapped, uv, level(0)).rgb);
    float cloud = dot(c, float3(0.3, 0.5, 0.2));
    c /= 1.0 + 7.0 * cloud;
    c = clearSky(c, d, cloud, f);
    c += boltSky(d, cloud, f);
    c += cityGlow(d, f.eye.xyz) * (0.7 + 0.6 * smoothstep(0.004, 0.05, cloud));
    c = skyThroughAir(c, in.ray, f);
    return half4(half3(c), 1);
}

// ---------------------------------------------------------------- the sea
struct SeaOut { float4 position [[position]]; float3 world; };
vertex SeaOut seaVertex(uint i [[vertex_id]], constant Frame &f [[buffer(1)]], constant float4 *q [[buffer(4)]]) {
    SeaOut o;
    o.world = q[i].xyz;
    o.position = f.viewProj * float4(o.world, 1);
    return o;
}
/// The same with a real swell: a fan of points before the lens, close together near by. q[0]: eye x y, the middle and half the width of the fan; q[1]: height, last row, nearest, how the rows grow
vertex SeaOut swellVertex(uint i [[vertex_id]], constant Frame &f [[buffer(1)]], constant float4 *q [[buffer(4)]]) {
    SeaOut o;
    float row = float(i / 97), a = q[0].z + (float(i % 97) / 48.0 - 1) * q[0].w, far = row < 0.5 ? 0.0 : q[1].z * pow(q[1].w, row);
    float2 p = q[0].xy + float2(sin(a), cos(a)) * far; p.y = min(p.y, 460.0);
    float up = swellAt(p, f.eye.w, f.more.w, smoothstep(60.0, 25.0, far)).z;
    const float4 boat[3] = {float4(8.4, -29.80, 3.1626, 0), float4(-3.0, -47.0, 2.6529, 0), float4(21.0, -56.0, 2.7925, 0)};      // against a hull the water goes with it (roomVertex), or a trough would show where the hull ends
    for (int i = 0; i < 3; i++) {
        float2 d = p - boat[i].xy, ax = float2(cos(boat[i].z), sin(boat[i].z)); float a = abs(dot(d, ax)), b = abs(dot(d, float2(-ax.y, ax.x)));
        float k = smoothstep(9.0, 6.4, a) * smoothstep(5.0, 2.6, b);
        if (k > 0) { float3 s = swellAt(boat[i].xy, f.eye.w, f.more.w, 0.4); up = mix(up, 0.85 * s.z + 0.5 * dot(d, s.xy) + 0.06, k); }
    }
    o.world = float3(p, q[1].x + up * smoothstep(420.0, 160.0, far));
    o.position = f.viewProj * float4(o.world, 1);
    return o;
}
static float3 nightSky(float3 d, texture2d<half> sky) {
    d = normalize(float3(d.xy, max(d.z, 0.01)));
    float2 uv = float2(0.5 + atan2(d.x, d.y) / (2 * M_PI_F), 0.5 - asin(clamp(d.z, -1.0, 1.0)) / M_PI_F);
    return float3(sky.sample(wrapped, uv, level(2)).rgb);
}
fragment half4 seaFragment(SeaOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant CityU &u [[buffer(6)]], texture2d<half> sky [[texture(0)]], texture2d<half> mirror [[texture(10)]], texture2d<half> ripple [[texture(13)]]) {
    float2 p = in.world.xy;
    float3 v = f.eye.xyz - in.world;
    float dist = length(v), t = f.eye.w;
    v /= dist;
    float2 g = 0;
    float blows = length(windAt(p, f).xy), rough = saturate((blows - 2.0) / 9.0);      // the harder it blows the steeper the sea
    float2 q = p; float amp = 0.055 * (1.0 + 1.1 * rough) * mix(0.3, 1.0, smoothstep(0.05, 0.6, blows)), k = 0.9;      // and smooth when it holds its breath
    for (int i = 0; i < 6; i++) {                                           // crossing chop
        float a = 1.3 + float(i) * 1.9;
        float2 d = float2(cos(a), sin(a));
        float ph = dot(q, d) * k + t * sqrt(9.8 * k) * 0.55 + sin(dot(q, d.yx) * k * 0.6);
        g += d * cos(ph) * amp;
        amp *= 0.86; k *= 1.72; q += g * 0.3;
    }
    g *= 1.0 / (1.0 + dist * 0.012);
    float3 swell = swellAt(p, t, f.more.w);
    g += swell.xy * (1.0 / (1.0 + dist * 0.006));
    if (dist < 40) g += 0.7 * float2(ripple.sample(tiled, p / 2.0).rg);
    float3 n = normalize(float3(g, 1));
    float fresnel = 0.02 + 0.98 * pow(1 - saturate(dot(n, v)), 5.0);
    float3 d = reflect(-v, n);
    float3 sky_ = nightSky(d, sky); float cloud = dot(sky_, float3(0.3, 0.5, 0.2));
    float3 image = clearSky(sky_ / (1.0 + 7.0 * cloud), normalize(float3(d.xy, max(d.z, 0.01))), cloud, f) * 0.9 + boltSky(d, cloud, f) + cityGlow(normalize(float3(d.xy, abs(d.z))), f.eye.xyz) * 0.8;
    image = frontWall(image, image, normalize(float3(d.xy, max(d.z, 0.01))), 3, f);
    if (f.fwd.w > -50) {
        float2 uv = in.position.xy * f.size.zw + float2(dot(n.xy, f.right.xy) * f.right.w, dot(n.xy, f.ahead.xy) * f.ahead.w) * 0.55;
        float within = f.more.w > 0 ? smoothstep(0.0, 0.12, uv.y) * smoothstep(1.0, 0.88, uv.y) : 1.0;      // a steep sea looks past the picture: there the sky's own
        uv.y = clamp(uv.y, 0.0, 1.0);
        float edge = smoothstep(0.0, 0.05, uv.x) * smoothstep(1.0, 0.95, uv.x) * within;
        image = mix(image, float3(mirror.sample(smooth, uv, level(1.5)).rgb), edge);
    }
    float3 c = float3(0.0012, 0.0024, 0.0030) + image * fresnel;
    if (rough > 0.15 && dist < 260 && f.more.w <= 0.02) {                                       // and where it is steepest it breaks: short white streaks across the wind, that come and go
        float2 w = f.front.w > 0.5 ? normalize(f.front.xy) : float2(-0.9517, -0.3070);
        float2 e = float2(dot(p, w) - t * 2.4, dot(p, float2(-w.y, w.x)));
        float cap = smoothstep(0.70 - 0.10 * rough, 0.80, gustNoise(e / float2(2.6, 9.0)) * 0.6 + gustNoise(e / float2(0.9, 2.3) + 4.0) * 0.4) * smoothstep(0.35, 0.7, gustNoise(e / 31.0 + t * 0.05));
        c += cap * rough * (f.haze.rgb * 1.3 + float3(0.010, 0.015, 0.022) + float3(0.60, 0.74, 1.0) * f.bolt.w * 0.10) * smoothstep(260.0, 120.0, dist);
    }
    if (f.more.w > 0.02 && dist < 320) {                                     // a sea that runs: light in its crests, foam that breaks there and trails down its back, white water along the wall
        float3 white = f.haze.rgb * 1.5 + float3(0.012, 0.017, 0.024) + float3(0.60, 0.74, 1.0) * (f.sky.z * 0.02 + f.bolt.w * 0.12) + 0.35 * cityGlow(float3(0, 0, 1), f.eye.xyz);
        float top = swell.z / f.more.w, fading = smoothstep(320.0, 140.0, dist), fine = float(ripple.sample(tiled, p / 3.7 + t * 0.02).r);
        c += white * 0.20 * smoothstep(0.2, 1.7, top) * fading;
        float lace = gustNoise(p / float2(0.75, 0.55) + 1.7 * gustNoise(p / 2.3 + t * 0.11)) * 0.55 + gustNoise(p / 0.26 + t * 0.25) * 0.45 + 0.6 * fine;
        float back = dot(swell.xy, float2(-0.5, 0.866));                    // below 0 on the side it moves to
        float crest = smoothstep(1.05, 1.75, top + 0.5 * (gustNoise(p / 5.0 + 3.0) - 0.5) - back * 1.2), trail = smoothstep(0.1, 1.3, top) * smoothstep(0.58, 0.80, gustNoise(p / float2(7.0, 2.6) + float2(t * 0.05, 0)));
        float wall = p.x > -62 && p.x < 62 ? smoothstep(-31.5 - 1.2 * swell.z, -27.6, p.y) * step(p.y, -27.0) : 0.0;
        float foam = saturate(crest * smoothstep(0.30, 0.62, lace) + 0.55 * trail * smoothstep(0.50, 0.72, lace) + wall * smoothstep(0.62 - 0.32 * wall, 0.80 - 0.25 * wall, lace));
        c = mix(c, white * 1.35, foam * fading * saturate(f.more.w * 5.0));
    }
    if (f.front.w > 0.5 && f.rains.x > f.rains.y + 0.02) {                   // the squall's line on the water: beaten flat and pale where the rain has got to, a dark cat's-paw of wind before it
        float torn = 14.0 * (gustNoise(p / 60.0) - 0.5) + 5.0 * (gustNoise(p / 17.0) - 0.5), age = f.front.z - dot(p, f.front.xy) + torn;
        float hit = smoothstep(-2.0, 5.0, age) * saturate((f.rains.x - f.rains.y) * 1.5), paw = smoothstep(-22.0, -5.0, age) * (1 - hit);
        c *= 1 - 0.45 * paw;
        c = mix(c, c * 0.5 + (f.haze.rgb * 0.9 + float3(0.60, 0.74, 1.0) * (f.sky.z * 0.016 + f.bolt.w * 0.06)) * (0.7 + 0.6 * gustNoise(p / float2(9.0, 2.6) + t * 1.7)), hit * 0.85);
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- rain
vertex float4 folkLidVertex(uint i [[vertex_id]], uint k [[instance_id]], const device FolkPoint *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant FolkU *q [[buffer(4)]]) {
    float3 p, n;                                                            // people as the rain sees them, from above; the rest is in Rain.metal
    folkAt(i, q[k], v, p, n);
    return m * float4(p, 1);
}

#include "Surf.metal"
