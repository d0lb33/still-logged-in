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

// ---------------------------------------------------------------- the road
static float2 rings(float2 p, float t, float dist, texture2d<half> ripple, constant Frame &f) {
    float near = 1.0 / (1.0 + dist * 0.05) * smoothstep(0.5, 6.0, dist + 1.5);
    float2 s = float2(ripple.sample(tiled, p / 2.0).rg) + 0.6 * float2(ripple.sample(tiled, p / 1.43 + 0.37).rg);
    s += 0.0035 * float2(sin(p.x * 5.1 + t * 1.3 + 2 * sin(p.y * 2.3 + t * 0.7)), cos(p.y * 4.3 - t * 1.1 + 2 * sin(p.x * 1.9 - t * 0.5)));
    for (int i = 0; i < 8; i++) {
        float4 h = f.touches[i];
        float age = t - h.z;
        if (h.w <= 0 || age > 3.0 || age < 0) continue;
        float2 d = p - h.xy;
        float r = length(d) + 1e-4, front = r - age * 0.85;
        s += d / r * cos(front * 38.0) * exp(-front * front * 26.0) * exp(-age * 1.5) * 0.12 * h.w;
    }
    return s * near;
}
fragment half4 roadFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]],
                            texture2d<half> light [[texture(0)]], texture2d<half> way [[texture(3)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]],
                            texturecube_array<half> probes [[texture(9)]], texture2d<half> mirror [[texture(10)]], depth2d<float> shadow [[texture(11)]],
                            texture2d<half> water [[texture(12)]], texture2d<half> ripple [[texture(13)]]) {
    float2 p = in.world.xy;
    float3 v = f.eye.xyz - in.world;
    float dist = length(v);
    v /= dist;
    float3 ng = normalize(in.n);
    int style = int(m.more.x);                                  // tar, white, yellow, setts, slab
    bool slab = style == 4, setts = style == 3, paint = style == 1 || style == 2;
    float2 region = (p - float2(-20, -24)) / 44.0;
    region.y = -region.y;
    float3 w = float3(water.sample(tiled, region).rgb);
    float3 w2 = float3(water.sample(tiled, float2(region.y, region.x) * 0.37 + 0.31).rgb);    // so the puddles never repeat
    w.r = mix(w.r, w2.r, 0.45);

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
    float low = w.r * 10.0 + s.b * (slab ? 1.6 : setts ? 2.6 : 4.2);
    float depth = (slab ? 5.865 : setts ? 6.6 : 7.55) - low - slope * 3.0;
    float pool = smoothstep(-0.1, 0.3, depth), damp = smoothstep(-2.4, 0.2, depth);
    float3 dry = col * (slab ? float3(0.5, 0.48, 0.46) : setts ? float3(0.42, 0.41, 0.41) : float3(0.12, 0.125, 0.135));
    if (paint) {                                                // worn where the wheels go
        float worn = smoothstep(0.30, 0.62, s.b + (w.g - 0.5) * 0.7);
        dry = mix(style == 1 ? float3(0.42, 0.41, 0.38) : float3(0.46, 0.24, 0.025), dry, worn * 0.75);
    }
    float3 c = mix(dry, dry * float3(0.22, 0.22, 0.25), mix(0.45, 0.8, damp) * (paint ? 0.5 : 1.0));
    if (!slab && !setts && !paint) c = mix(c, float3(0.004), w.b * 0.6);
    float3 glow = float3(light.sample(sheet, in.l).rgb);
    float3 lean = float3(way.sample(sheet, in.l).rgb) * 2 - 1;
    c *= glow * max(0.15, 1.0 + 1.6 * dot(stone, lean.xy) * (1 - pool));
    float graze = pow(1 - saturate(dot(v, ng)), 3.0);
    c += glow * (slab ? 0.022 : 0.075) * (0.25 + graze) * mix(0.35, 1.0, w.g) * (1 - pool) * (0.4 + 0.6 * damp) * (0.55 + 0.9 * s.b);

    float t = f.eye.w;
    float2 wave = rings(p, t, dist, ripple, f);
    if (slope > 0.05) wave += 0.012 * slope * float2(sin(p.x * 9.0 + 3.0 * sin(p.y * 2.1 + t * 2.0)), cos(p.y * 11.0 + t * 7.0));
    float2 skin = mix(stone * 0.30, wave, pool);
    float3 n = normalize(ng + float3(skin, 0));
    float nv = saturate(dot(n, v)), flat_ = saturate(dot(v, ng));
    float fresnel = 0.02 + 0.98 * pow(1 - mix(flat_, nv, 0.5), 5.0);
    float film = mix(mix(0.16, 0.55, w.g) * (0.4 + 0.6 * damp), 1.0, pool);

    float level_ = saturate(1.5 - abs(in.world.z - f.fwd.w) * 5.0);          // the live mirror lies at one height only
    float3 image = 0;
    if (level_ > 0) {
        float2 uv = in.position.xy * f.size.zw;
        float2 push = float2(dot(float3(skin, 0), f.right.xyz) * f.right.w, dot(float3(skin, 0), f.ahead.xyz) * f.ahead.w) * 0.7;
        push.y = clamp(push.y, -0.22, 0.22);
        float2 bent = fwidth(push) * float2(mirror.get_width(), mirror.get_height());
        float soft = clamp(log2(max(max(bent.x, bent.y), 1.0)) * 0.75, 0.0, 2.5);
        if (pool > 0.98) image = float3(mirror.sample(smooth, uv + push, level(soft)).rgb);
        else {
            float jitter = fract(52.9829189 * fract(dot(in.position.xy, float2(0.06711056, 0.00583715))));
            float smear = mix(0.11, 0.0, pool), lod = mix(2.6, soft, pool);
            for (int i = 0; i < 4; i++) {
                float k = (float(i) + jitter) / 4.0 * 2 - 1;
                image += float3(mirror.sample(smooth, uv + push * float2(0.35, 0.55 + 0.45 * pool) + float2(0, k * smear), level(lod)).rgb);
            }
            image *= 0.25;
        }
    }
    if (level_ < 1) image = mix(reflection(in.world, normalize(reflect(-v, n) + float3(0, 0, 0.02)), in.probe, mix(0.35, 0.05, pool), r, probes), image, level_);
    c = c * (1 - fresnel * film) + image * fresnel * film;
    float3 l = 0;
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
    float2 at = float2(fmod(cell, 8.0) + u.x, floor(cell / 8.0) + 1 - u.y) / 8.0;
    return float3(atlas.sample(smooth, at, level(0.0)).rgb);
}
fragment half4 roomsFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], texture2d<half> atlas [[texture(7)]]) {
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
static float beads(float2 q, float t, thread float2 &tilt) {                  // standing drops, and a few that run
    float wet = 0;
    for (int l = 0; l < 2; l++) {
        float s = l == 0 ? 55.0 : 130.0;
        float2 g = q * s, cell = floor(g), h = hash22(cell + l * 91.0);
        if (h.x > 0.42) continue;
        float2 d = (g - cell - 0.5 - 0.3 * (hash22(cell + 7.0) - 0.5)) / (0.16 + 0.26 * h.y);
        float r2 = dot(d, d);
        if (r2 < 1) { tilt = d * 0.55; wet = 1; }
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
struct ThingArgs {
    texture2d_array<half> air; texturecube_array<half> a, b;
};
static float3 around(float3 p, float3 d, float rough, constant ThingU &q, constant RoomU &ra, constant RoomU &rb, texturecube_array<half> a, texturecube_array<half> b) {
    float3 c = reflection(p, d, uint(q.probe.x), rough, ra, a);
    if (q.probe.z > 0.01) c = mix(c, reflection(p, d, uint(q.probe.y), rough, rb, b), q.probe.z);
    return c;
}
fragment half4 thingFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], constant ThingU &q [[buffer(5)]], constant CityU &u [[buffer(6)]], constant RoomU &rb [[buffer(7)]],
                             texture2d<half> open_ [[texture(0)]], texture2d<half> vary [[texture(6)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]],
                             texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]], texture2d_array<half> air [[texture(14)]], texturecube_array<half> probes2 [[texture(15)]]) {
    half4 tex = color.sample(tiled, in.t), s = shape.sample(tiled, in.t);
    if (tex.a < 0.5h) discard_fragment();
    float2 age = float2(vary.sample(sheet, in.l).rg);
    bool painted = m.emit.w < -1.5;
    float3 base = (painted && q.paint.w > 0 ? q.paint.rgb : float3(tex.rgb) * m.color.rgb) * age.r * 2;
    float metal = m.rough.z * (m.more.w > 0 ? float(s.a) : 1.0);
    float rough = clamp(mix(m.rough.x, m.rough.y, float(s.b)) + (age.g - 0.5), 0.04, 1.0);
    float3 v = normalize(f.eye.xyz - in.world), ng = normalize(in.n);
    if (dot(ng, v) < -0.02) ng = -ng;
    float3 n = bend(ng, (float2(s.rg) * 2 - 1) * m.rough.w, in.world, in.t);
    float3 dn = fwidth(n);
    rough = sqrt(min(1.0, rough * rough + min(0.18, 0.4 * dot(dn, dn))));
    float nv = saturate(abs(dot(n, v))) + 1e-4;
    float open = saturate(float(open_.sample(sheet, in.l).g));
    float ground = u.info.w;
    float3 e = airAt(in.world, n, u, air, ground) * open;
    e += q.probe.w * open * float3(1.0, 0.75, 0.45);                          // lamps inside: a bus, a dashboard
    float3 f0 = mix(float3(0.04), base, metal);
    float3 c = base * (1 - metal) * e;
    float shut = saturate(open * 1.6);                                        // deep places reflect nothing
    c += around(in.world, reflect(-v, n), rough, q, r, rb, probes, probes2) * envelope(f0, rough, nv) * shut;

    int glowing = int(m.emit.w);                                              // a lens is coloured plastic until its lamp burns
    if (glowing >= 0) c += base * m.emit.rgb * lampLevel(glowing, in.home, q, f.eye.w);
    float coat = m.more.x;
    float3 nc = ng;
    float wet = 0;
    if (coat > 0) {
        float2 tilt = 0;
        float close = saturate(1.6 - distance(in.world, f.eye.xyz) * 0.16) * q.level.w;
        if (close > 0) {                                                      // rain standing on the lacquer
            float3 flat = normalize(cross(dfdx(in.home), dfdy(in.home)));
            float2 g = abs(flat.z) > 0.6 ? in.home.xy : abs(flat.x) > abs(flat.y) ? in.home.yz : in.home.xz;
            wet = beads(g, f.eye.w, tilt) * close;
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
    float t = torchLight(in.world + n * 0.03, f, shadow, l);
    if (t > 0) {
        float3 h = normalize(l + v);
        float nl = saturate(dot(n, l));
        c += TORCH * t * (nl * (in.c + 0.04 * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.16)) * M_PI_F) + sheen * rim * 0.05);
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}
fragment half4 thingGlowFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], constant ThingU &q [[buffer(5)]]) {
    int k = int(m.emit.w);                                                   // white, lamps, brake, blink
    float level = lampLevel(k, in.home, q, f.eye.w);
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
                                  array<texture2d<half>, 7> water [[texture(32)]], texture2d<half> scene [[texture(39)]], texture2d<half> grime [[texture(40)]]) {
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
    float cover = saturate(w.a), film = saturate(w.b) * (1 - cover);
    float2 s = w.xy / max(cover, 0.06);
    float3 c = around(in.world, reflect(-v, n), 0.03, q, r, rb, probes, probes2) * fr * shut * 1.4 * (1 - cover * 0.7);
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
            float mist = g.info.z * smoothstep(105.0, 0.0, edge);
            c = mix(c, c * 0.6 + haze * 0.75 + float3(0.0012, 0.0014, 0.0017), mist * 0.55);
            veil += mist * 0.42 * (1 - veil);
        }
    } else c += airAt(in.world, -v, u, air, u.info.w) * (0.004 + 0.02 * film);
    return half4(half3(fog(c, in.world, r, f)), half(saturate(veil)));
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
    return half4(half3(0), half(k * in.color.r));
}
fragment half4 poolFragment(MarkOut in [[stage_in]], constant Frame &f [[buffer(1)]]) {
    float k;
    if (in.color.w < 1.5) {                                                 // st.y -1 at the bumper, 1 at the far end
        float u = in.st.y * 0.5 + 0.5, x = in.st.x / (0.22 + 0.78 * u);
        k = exp(-x * x * 3.0) * smoothstep(0.02, 0.16, u) * pow(1 - u, 1.6);
    } else if (in.color.w > 2.5) {                                          // the lighthouse: a beam seen from the side, in rain
        float u = in.st.y * 0.5 + 0.5, x = in.st.x / (0.05 + 0.95 * u);
        return half4(half3(in.color.rgb * exp(-x * x * 3.5) * smoothstep(1.0, 0.75, abs(x)) * pow(1 - u, 1.4) * smoothstep(0.0, 0.01, u) / (0.12 + u)), 1);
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
    float4 c = (mirror ? f.mirrorProj : f.viewProj) * float4(p + normalize(f.eye.xyz - p) * 0.25, 1);
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float size = max(b[k].color.w, c.w * 2.4 / (f.ahead.w * f.size.y));    // never smaller than a couple of pixels, or it would sparkle
    c.xy += s * size * float2(f.right.w, f.ahead.w);
    o.position = c;
    o.st = s;
    o.color = b[k].color.rgb * exp(-d * 0.0045);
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
    c += cityGlow(d, f.eye.xyz) * (0.7 + 0.6 * smoothstep(0.004, 0.05, cloud));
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
static float3 nightSky(float3 d, texture2d<half> sky) {
    d = normalize(float3(d.xy, max(d.z, 0.01)));
    float2 uv = float2(0.5 + atan2(d.x, d.y) / (2 * M_PI_F), 0.5 - asin(clamp(d.z, -1.0, 1.0)) / M_PI_F);
    float3 c = float3(sky.sample(wrapped, uv, level(2)).rgb);
    return c / (1.0 + 7.0 * dot(c, float3(0.3, 0.5, 0.2)));
}
fragment half4 seaFragment(SeaOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant CityU &u [[buffer(6)]], texture2d<half> sky [[texture(0)]], texture2d<half> mirror [[texture(10)]], texture2d<half> ripple [[texture(13)]]) {
    float2 p = in.world.xy;
    float3 v = f.eye.xyz - in.world;
    float dist = length(v), t = f.eye.w;
    v /= dist;
    float2 g = 0;
    float2 q = p; float amp = 0.055, k = 0.9;
    for (int i = 0; i < 6; i++) {                                           // crossing chop
        float a = 1.3 + float(i) * 1.9;
        float2 d = float2(cos(a), sin(a));
        float ph = dot(q, d) * k + t * sqrt(9.8 * k) * 0.55 + sin(dot(q, d.yx) * k * 0.6);
        g += d * cos(ph) * amp;
        amp *= 0.86; k *= 1.72; q += g * 0.3;
    }
    g *= 1.0 / (1.0 + dist * 0.012);
    if (dist < 40) g += 0.7 * float2(ripple.sample(tiled, p / 2.0).rg);
    float3 n = normalize(float3(g, 1));
    float fresnel = 0.02 + 0.98 * pow(1 - saturate(dot(n, v)), 5.0);
    float3 d = reflect(-v, n);
    float3 image = nightSky(d, sky) * 0.9 + cityGlow(normalize(float3(d.xy, abs(d.z))), f.eye.xyz) * 0.8;
    if (f.fwd.w > -50) {
        float2 uv = in.position.xy * f.size.zw + float2(dot(n.xy, f.right.xy) * f.right.w, dot(n.xy, f.ahead.xy) * f.ahead.w) * 0.55;
        uv.y = clamp(uv.y, 0.0, 1.0);
        float edge = smoothstep(0.0, 0.05, uv.x) * smoothstep(1.0, 0.95, uv.x);
        image = mix(image, float3(mirror.sample(smooth, uv, level(1.5)).rgb), edge);
    }
    float3 c = float3(0.0012, 0.0024, 0.0030) + image * fresnel;
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- rain
struct DropOut { float4 position [[position]]; half3 color; float2 across; };
static float3 lampAir(float3 p, constant CityU &u, constant Frame &f) {
    float3 c = float3(0.030, 0.055, 0.085);
    int n = int(u.info.x);
    for (int i = 0; i < n; i++) {
        float3 d = p - u.lamp[i].xyz;
        float r2 = dot(d, d);
        c += (u.lamp[i].w > 0.5 ? SODIUM * 1.6 * smoothstep(0.35, -0.6, d.z) : LANTERN * 1.0) / (0.4 + r2);
    }
    if (f.drive.x > 0.5) {                                                  // the headlamps' own weather
        float3 e = p - f.torchAt.xyz;
        float r = length(e), a = dot(e / r, f.torchDir.xyz);
        c += TORCH * f.torchAt.w * 0.03 * smoothstep(0.80, 0.99, a) / (r * r + 6.0);
    }
    return c;
}
static float heightAt(float2 p, constant CityU &u, texture2d<float> hill, texture2d<float> edge) {
    float2 uv = (p - u.map.xy) * u.map.zw;
    return hill.sample(smooth, uv, level(0)).r + (edge.sample(smooth, uv, level(0)).r > 0.504 ? 0.16 : 0.0);
}
static bool under(float3 p, constant CityU &u, texture2d<float> roof) {      // a roof, an awning or a canopy keeps the rain off
    constexpr sampler near(filter::nearest, address::clamp_to_edge);
    return p.z < roof.sample(near, (p.xy - u.map.xy) * u.map.zw, level(0)).r;
}
vertex DropOut dropVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant CityU &u [[buffer(6)]], texture2d<float> roof [[texture(2)]]) {
    DropOut o;
    float3 h = hash3(k * 3 + 11), h2 = hash3(k * 3 + 5003);
    const float2 span = float2(24, 24);
    float2 home = f.eye.xy + f.ahead.xy * 10.5;
    float2 xy = home + (fract((h.xy * span - home) / span) - 0.5) * span;
    float speed = 8.0 + 1.5 * h2.x, tall = 15.0;
    float base = floor(f.eye.z / tall) * tall;
    float z = base + fract(h.z - f.eye.w * speed / tall) * tall;
    if (z > f.eye.z + 11) z -= tall;
    // the streak is what one frame's exposure sees from a moving lens
    float3 fall = float3(-0.09 * speed, -0.02 * speed, -speed) - u.wind.xyz;
    float length_ = 0.17 + 0.17 * h2.y;
    float3 p = float3(xy, z), q = p - fall * (length_ / speed);
    float4 a = f.viewProj * float4(p, 1), b = f.viewProj * float4(q, 1);
    float away = min(a.w, b.w);
    float clear = u.info.z > 0.5 ? 2.2 : 0.7;                               // none inside the car
    if (away < clear || float(k % 100) >= u.wind.w * 100 || under(p, u, roof)) { o.position = float4(2, 2, 2, 1); o.color = 0; o.across = 0; return o; }
    float2 sa = a.xy / a.w, sb = b.xy / b.w;
    float2 dir = normalize((sb - sa) * f.size.xy + 1e-5);
    float wide = (0.0007 + 0.0006 * h2.z) * 2.0 * f.right.w / away * f.size.x * 0.5;
    float drawn = max(wide, 0.7);
    float2 side = float2(-dir.y, dir.x) * drawn * f.size.zw * 2.0;
    float s = (i & 1) ? 1.0 : -1.0;
    float4 c = (i & 2) ? b : a;
    c.xy += side * s * c.w;
    o.position = c;
    o.across = float2(s, (i & 2) ? 1 : -1);
    float longer = 1.0 / max(1.0, length(fall) / speed);                    // a longer streak is a fainter one
    o.color = half3(lampAir(p, u, f) * min(1.0, wide / drawn) * smoothstep(1.5, 5.0, away) * exp(-away * 0.03) * 1.6 * longer);
    return o;
}
vertex DropOut crownVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant CityU &u [[buffer(6)]], texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d<float> roof [[texture(2)]]) {
    DropOut o;
    float3 h = hash3(k * 5 + 21);
    float beat = f.eye.w * (3.6 + 2 * h.x) + h.y, v = fract(beat);
    float3 g = hash3(k * 5 + uint(floor(beat)) * 7919U + 3);
    float reach = 1.2 + 15.0 * g.y * g.y;
    float2 xy = f.eye.xy + f.ahead.xy * reach + f.right.xy * (g.x - 0.5) * reach * 1.4;
    float a = 6.283 * g.z;
    float3 p = float3(xy + float2(cos(a), sin(a)) * 0.045 * v, heightAt(xy, u, hill, edge) + 0.004 + 0.055 * sin(M_PI_F * v) * (0.4 + g.x));
    float4 c = f.viewProj * float4(p, 1);
    if (c.w < 0.6 || g.z > u.wind.w || under(p, u, roof)) { o.position = float4(2, 2, 2, 1); o.color = 0; o.across = 0; return o; }
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float2 px = (0.0026 + 0.0022 * g.z) * float2(f.right.w, f.ahead.w) / c.w * f.size.xy * 0.5, drawn = max(px, 0.6);
    c.xy += s * drawn * f.size.zw * 2.0 * c.w;
    o.position = c;
    o.across = s;
    o.color = half3(max(lampAir(p, u, f) - float3(0.006, 0.011, 0.017), 0.0) * min(1.0, px.x / drawn.x) * min(1.0, px.y / drawn.y) * 1.1);
    return o;
}
fragment half4 dropFragment(DropOut in [[stage_in]]) {
    float k = (1 - in.across.x * in.across.x) * (1 - in.across.y * in.across.y);
    return half4(in.color * half(k), 1);
}

// Water off the wheels: soft puffs that rise, drift and fall back.
struct Puff { float4 at; float4 go; };                                      // w = born, w = strength
vertex FlareOut puffVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant CityU &u [[buffer(6)]], const device Puff *b [[buffer(4)]]) {
    FlareOut o;
    float age = f.eye.w - b[k].at.w;
    if (b[k].go.w <= 0 || age < 0 || age > 0.9) { o.position = float4(2, 2, 2, 1); return o; }
    float3 p = b[k].at.xyz + b[k].go.xyz * age * (1 - 0.45 * age) + float3(0, 0, -2.4) * age * age;
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float size = 0.10 + 0.75 * age;
    float4 c = f.viewProj * float4(p, 1);
    c.xy += s * size * float2(f.right.w, f.ahead.w);
    o.position = c.w < 0.8 ? float4(2, 2, 2, 1) : c;
    o.st = s;
    o.color = lampAir(p, u, f) * b[k].go.w * (1 - age / 0.9) * smoothstep(0.0, 0.05, age) * 0.32;
    o.k = float2(hash1(k) * 6.28, 0);
    return o;
}
fragment half4 puffFragment(FlareOut in [[stage_in]]) {
    float r = length(in.st), a = atan2(in.st.y, in.st.x) + in.k.x;
    float k = saturate(1 - r - 0.22 * (0.5 + 0.5 * sin(a * 5 + 3 * sin(a * 2 + in.k.x))));
    return half4(half3(in.color * k * k), 1);
}
