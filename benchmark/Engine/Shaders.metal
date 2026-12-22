#include <metal_stdlib>
using namespace metal;

// Everything here is in Blender's world: metres, Z up, the theatre facing -Y.
struct Frame {
    float4x4 viewProj;
    float4x4 mirrorProj;     // the same view, seen from under the road
    float4 eye;              // xyz, w = time
    float4 right;            // xyz, w = projection scale x
    float4 ahead;            // xyz (level), w = projection scale y
    float4 light;            // night, neon, house, name-tube level
    float4 size;             // width, height, 1/width, 1/height of the main pass
    float4 look;             // rain amount, bloom, grain, tan(pitch)
    float4 touches[8];       // x, y, start time, strength
};

struct Vtx {
    packed_float3 p;
    packed_char4 n;
    packed_ushort2 uv;
};

constant float3 WARM = float3(1.0, 0.402, 0.105);
constant float3 RED = float3(1.0, 0.012, 0.006);

static float hash1(uint n) {
    n = (n << 13U) ^ n;
    n = n * (n * n * 15731U + 789221U) + 1376312589U;
    return float(n & 0x7fffffffU) / float(0x7fffffff);
}
static float3 hash3(uint n) { return float3(hash1(n), hash1(n + 57131U), hash1(n + 91711U)); }
static float2 hash22(float2 p) {
    float3 q = fract(float3(p.xyx) * float3(.1031, .1030, .0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
}

constexpr sampler sheet(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(4));
constexpr sampler tiled(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));
constexpr sampler smooth(filter::linear, mip_filter::linear, address::clamp_to_edge);
constexpr sampler wrapped(filter::linear, mip_filter::linear, s_address::repeat, t_address::clamp_to_edge);

static float3 haze(float3 c, float3 p, constant Frame &f) {
    float d = distance(p, f.eye.xyz);
    float k = 1.0 - exp(-d * 0.0045);
    float glow = exp(-length((p - float3(0, -3, 5)) * float3(0.10, 0.10, 0.16)));
    float3 air = float3(0.010, 0.017, 0.024) * f.light.x + glow * (WARM * 0.05 * f.light.z + RED * 0.045 * f.light.y);
    return mix(c, air, k);
}

// ---------------------------------------------------------------- baked building and street
struct SolidOut {
    float4 position [[position]];
    float3 world;
    float2 uv;
    float clip [[clip_distance]] [1];
};
struct SolidIn {
    float4 position [[position]];
    float3 world;
    float2 uv;
};

vertex SolidOut solidVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]]) {
    SolidOut o;
    o.world = v[i].p;
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    o.uv = float2(v[i].uv) / 65535.0;
    o.uv.y = 1 - o.uv.y;
    o.clip[0] = mirror ? o.world.z - 0.01 : 1.0;
    return o;
}

fragment half4 solidFragment(SolidIn in [[stage_in]], constant Frame &f [[buffer(1)]],
                             texture2d<half> night [[texture(0)]], texture2d<half> neon [[texture(1)]], texture2d<half> house [[texture(2)]]) {
    half3 c = night.sample(sheet, in.uv).rgb * half(f.light.x) + neon.sample(sheet, in.uv).rgb * half(f.light.y) + house.sample(sheet, in.uv).rgb * half(f.light.z);
    return half4(half3(haze(float3(c), in.world, f)), 1);
}

// ---------------------------------------------------------------- neon tube: hottest through the middle
struct TubeOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    float clip [[clip_distance]] [1];
};
struct TubeIn {
    float4 position [[position]];
    float3 world;
    float3 normal;
};
vertex TubeOut tubeVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]]) {
    TubeOut o;
    o.world = v[i].p;
    o.normal = float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0;
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    o.clip[0] = mirror ? o.world.z - 0.01 : 1.0;
    return o;
}
fragment half4 tubeFragment(TubeIn in [[stage_in]], constant Frame &f [[buffer(1)]], constant float &power [[buffer(3)]]) {
    float3 v = normalize(f.eye.xyz - in.world);
    float facing = abs(dot(normalize(in.normal), v));
    float level = power > 7 ? f.light.w : f.light.y;
    float3 c = RED * power * mix(0.35, 1.0, smoothstep(0.0, 0.9, facing)) * level;
    float3 off = float3(0.05, 0.035, 0.035) * (0.3 + 0.7 * pow(1 - facing, 3.0));   // unlit glass still shows
    return half4(half3(c + off), 1);
}

// ---------------------------------------------------------------- bulbs under the canopy
struct Bulb { packed_float3 p; float on; };
struct BulbOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    float on;
    float down;
};
vertex BulbOut bulbVertex(uint i [[vertex_id]], uint k [[instance_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], const device Bulb *b [[buffer(4)]]) {
    BulbOut o;
    float3 q = v[i].p;
    o.world = q + float3(b[k].p);
    o.normal = float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0;
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    // one tired bulb in twenty flutters
    float flutter = hash1(k * 77 + 5) < 0.05 ? 0.75 + 0.25 * sin(f.eye.w * (17 + 9 * hash1(k))) * step(0.3, fract(f.eye.w * 0.37 + hash1(k + 3))) : 1.0;
    o.on = b[k].on * flutter;
    o.down = saturate(-q.z / 0.1);
    return o;
}
fragment half4 bulbFragment(BulbOut in [[stage_in]], constant Frame &f [[buffer(1)]]) {
    float facing = abs(dot(normalize(in.normal), normalize(f.eye.xyz - in.world)));
    float hot = in.on * f.light.z;
    float3 c = WARM * (3.0 + 14.0 * pow(facing, 5.0)) * hot * mix(0.25, 1.0, smoothstep(0.15, 0.45, in.down));
    c += float3(0.05, 0.035, 0.02) * (1 - facing) * (0.4 + f.light.z);
    return half4(half3(c), 1);
}

// ---------------------------------------------------------------- sky
struct Full { float4 position [[position]]; float2 uv; };
vertex Full fullVertex(uint i [[vertex_id]]) {
    float2 p = float2((i << 1) & 2, i & 2);
    return { float4(p * 2 - 1, 0, 1), float2(p.x, 1 - p.y) };
}
struct SkyOut { float4 position [[position]]; float3 ray; };
static float3 rayAt(float2 ndc, constant Frame &f, float up) {
    // Level camera: looking up is a lens shift, so walls stay upright.
    float3 r = f.ahead.xyz + f.right.xyz * (ndc.x / f.right.w);
    r.z = up * (ndc.y / f.ahead.w + f.look.w);
    return r;
}
vertex SkyOut skyVertex(uint i [[vertex_id]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]]) {
    float2 p = float2((i << 1) & 2, i & 2) * 2 - 1;
    SkyOut o;
    o.position = float4(p, 0, 1);   // reverse depth: the far end is 0
    o.ray = rayAt(p, f, mirror ? -1.0 : 1.0);
    return o;
}
static float3 skyAt(float3 d, texture2d<half> sky) {
    d = normalize(d);
    float2 uv = float2(0.5 + atan2(d.x, d.y) / (2 * M_PI_F), 0.5 - asin(clamp(d.z, -1.0, 1.0)) / M_PI_F);
    float3 c = float3(sky.sample(wrapped, uv, level(0)).rgb);
    return c / (1.0 + 7.0 * dot(c, float3(0.3, 0.5, 0.2)));   // the moonlit quarter must not outshine the sign
}
fragment half4 skyFragment(SkyOut in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<half> sky [[texture(0)]]) {
    float3 d = normalize(in.ray);
    d.z = max(d.z, 0.004);
    float3 c = skyAt(d, sky) * f.light.x;
    // light from the sign caught in the falling rain
    float2 a = float2(atan2(d.x, d.y), d.z) - float2(atan2(-f.eye.x, -3.0 - f.eye.y), 0.33);
    c += (WARM * 0.0035 * f.light.z + RED * 0.0045 * f.light.y) * exp(-dot(a * float2(2.2, 2.6), a * float2(2.2, 2.6)));
    return half4(half3(c), 1);
}

// ---------------------------------------------------------------- rings of landing rain, one tile four metres across
fragment half4 rippleFragment(Full in [[stage_in]], constant Frame &f [[buffer(1)]]) {
    float2 g = 0;
    float t = f.eye.w;
    const float scales[2] = {10, 16};   // drops across a two-metre tile
    const float amounts[2] = {0.6, 0.45};
    for (int l = 0; l < 2; l++) {
        float2 q = in.uv * scales[l];
        float2 cell = floor(q), local = q - cell;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
            float2 id = cell + float2(x, y);
            float2 w = fmod(id + scales[l], scales[l]) + l * 131.0;
            float2 h = hash22(w);
            float beat = t * (1.1 + h.y) + h.x;
            float2 h2 = hash22(w + floor(beat) * 17.0);
            float2 d = local - (float2(x, y) + 0.2 + 0.6 * h2);
            float r = length(d) + 1e-4, R = fract(beat) * 0.62;
            float b = r - R;
            float env = exp(-b * b * 420.0) * max(0.0, 0.62 - R);
            float slope = (62.0 * cos(b * 62.0) - 840.0 * b * sin(b * 62.0)) * env;
            g += d / r * slope * amounts[l] * scales[l] * 0.5 * step(h2.x, f.look.x);
        }
    }
    return half4(half2(g * 0.00038), 0, 0);
}

// ---------------------------------------------------------------- the road: scanned stone, standing water, a live mirror
struct GroundOut { float4 position [[position]]; float3 world; };
struct GroundV { packed_float3 p; };
vertex GroundOut groundVertex(uint i [[vertex_id]], const device GroundV *v [[buffer(0)]], constant Frame &f [[buffer(1)]]) {
    GroundOut o;
    o.world = v[i].p;
    o.position = f.viewProj * float4(o.world, 1);
    return o;
}
static float3 mirrorTap(texture2d<half> mirror, float2 uv, float lod) { return float3(mirror.sample(smooth, uv, level(lod)).rgb); }

fragment half4 groundFragment(GroundOut in [[stage_in]], constant Frame &f [[buffer(1)]],
                              texture2d<half> night [[texture(0)]], texture2d<half> neon [[texture(1)]], texture2d<half> house [[texture(2)]],
                              texture2d<half> water [[texture(3)]], texture2d<half> tarColor [[texture(4)]], texture2d<half> tarShape [[texture(5)]],
                              texture2d<half> slabColor [[texture(6)]], texture2d<half> slabShape [[texture(7)]],
                              texture2d<half> ripple [[texture(8)]], texture2d<half> mirror [[texture(9)]]) {
    float2 p = in.world.xy;
    float3 v = f.eye.xyz - in.world;
    float dist = length(v);
    v /= dist;
    float2 region = (p - float2(-20, -24)) / 44.0;
    region.y = 1 - region.y;
    float3 w = float3(water.sample(tiled, region).rgb);
    bool slab = in.world.z > 0.08;

    float2 a = p / (slab ? 2.7 : 3.0);
    float2 b = float2x2(cos(2.2), sin(2.2), -sin(2.2), cos(2.2)) * p * 0.91 / (slab ? 2.7 : 3.0) + float2(0.37, 0.61);
    float pick = smoothstep(0.44, 0.56, w.g);
    a.y = -a.y; b.y = -b.y;
    float3 col; float4 shape;
    if (slab) {
        col = float3(slabColor.sample(tiled, a).rgb);
        shape = float4(slabShape.sample(tiled, a));
    } else {
        col = mix(float3(tarColor.sample(tiled, a).rgb), float3(tarColor.sample(tiled, b).rgb), pick);
        float4 s1 = float4(tarShape.sample(tiled, a)), s2 = float4(tarShape.sample(tiled, b));
        shape = mix(s1, s2, pick);
    }
    float2 stone = shape.rg * 2 - 1;
    float low = w.r * 10.0 + shape.b * (slab ? 1.6 : 4.2);
    float depth = (slab ? 5.865 : 7.85) - low;
    float pool = smoothstep(-0.1, 0.3, depth);
    float damp = smoothstep(-2.4, 0.2, depth);

    // matte part, lit by the bake
    float3 dry = col * (slab ? float3(0.5, 0.48, 0.46) : float3(0.12, 0.125, 0.135));
    float3 c = mix(dry, dry * float3(0.22, 0.22, 0.25), mix(0.45, 0.8, damp));
    if (!slab) c = mix(c, float3(0.004), w.b * 0.6);
    float3 glow = float3(night.sample(sheet, region).rgb) * f.light.x + float3(neon.sample(sheet, region).rgb) * f.light.y + float3(house.sample(sheet, region).rgb) * f.light.z;
    float2 toSign = normalize(float2(0, -2) - p + 1e-3);
    c *= glow * max(0.15, 1.0 + 1.6 * dot(stone, toSign) * (1 - pool));

    // Wet grain between the pools scatters the canopy's light toward the eye in one broad sheen.
    float graze = pow(1 - saturate(v.z), 3.0);
    float3 sheen = float3(night.sample(sheet, region).rgb) * f.light.x * 0.25 + float3(neon.sample(sheet, region).rgb) * f.light.y * 0.5 + float3(house.sample(sheet, region).rgb) * f.light.z * 5.0;
    c += sheen * (slab ? 0.022 : 0.10) * (0.25 + graze) * mix(0.35, 1.0, w.g) * (1 - pool) * (0.4 + 0.6 * damp) * (0.55 + 0.9 * shape.b);

    // the skin of water
    float2 slope = 0;
    float near = 1.0 / (1.0 + dist * 0.05) * smoothstep(0.5, 6.0, dist + 1.5);
    slope += float2(ripple.sample(tiled, p / 2.0).rg) + 0.6 * float2(ripple.sample(tiled, p / 1.43 + 0.37).rg);
    float t = f.eye.w;
    slope += 0.0035 * float2(sin(p.x * 5.1 + t * 1.3 + 2 * sin(p.y * 2.3 + t * 0.7)), cos(p.y * 4.3 - t * 1.1 + 2 * sin(p.x * 1.9 - t * 0.5)));
    for (int i = 0; i < 8; i++) {
        float4 h = f.touches[i];
        float age = t - h.z;
        if (h.w <= 0 || age > 3.0 || age < 0) continue;
        float2 d = p - h.xy;
        float r = length(d) + 1e-4, front = r - age * 0.85;
        slope += d / r * cos(front * 38.0) * exp(-front * front * 26.0) * exp(-age * 1.5) * 0.12 * h.w;
    }
    slope *= near;
    float2 skin = mix(stone * 0.30, slope, pool);
    float3 n = normalize(float3(skin, 1));
    float nv = saturate(dot(n, v));
    float flatNv = saturate(v.z);
    float fresnel = 0.02 + 0.98 * pow(1 - mix(flatNv, nv, 0.5), 5.0);
    float film = mix(mix(0.16, 0.55, w.g) * (0.4 + 0.6 * damp), 1.0, pool);

    // where the mirrored picture lies on screen, nudged by the slope of the water
    float2 uv = in.position.xy * f.size.zw;
    float reach = 0.7;
    float2 push = float2(dot(float3(skin, 0), f.right.xyz) * f.right.w, dot(float3(skin, 0), f.ahead.xyz) * f.ahead.w) * reach;
    push.y = clamp(push.y, -0.22, 0.22);
    // Where rings bend the picture sharply, read a softer copy of it so it never breaks into specks.
    float2 bend = fwidth(push) * float2(mirror.get_width(), mirror.get_height());
    float soft = clamp(log2(max(max(bend.x, bend.y), 1.0)) * 0.75, 0.0, 2.5);
    float3 image;
    if (pool > 0.98) {
        image = mirrorTap(mirror, uv + push, soft);
    } else {
        // Stones smear a reflection up and down the picture far more than across it.
        float jitter = fract(52.9829189 * fract(dot(in.position.xy, float2(0.06711056, 0.00583715))));
        float smear = mix(0.11, 0.0, pool);
        float lod = mix(2.6, soft, pool);
        image = 0;
        for (int i = 0; i < 4; i++) {
            float k = (float(i) + jitter) / 4.0 * 2 - 1;
            image += mirrorTap(mirror, uv + push * float2(0.35, 0.55 + 0.45 * pool) + float2(0, k * smear), lod);
        }
        image *= 0.25;
    }
    c = c * (1 - fresnel * film) + image * fresnel * film;
    return half4(half3(haze(c, in.world, f)), 1);
}

// ---------------------------------------------------------------- window glass: adds only what it reflects
struct GlassOut { float4 position [[position]]; float3 world; float3 normal; };
vertex GlassOut glassVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]]) {
    GlassOut o;
    o.world = v[i].p;
    o.normal = float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0;
    o.position = f.viewProj * float4(o.world, 1);
    return o;
}
fragment half4 paneFragment(GlassOut in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<half> sky [[texture(0)]]) {
    float3 v = normalize(in.world - f.eye.xyz), n = normalize(in.normal);
    n = normalize(n + 0.012 * float3(sin(in.world.yzx * 7.0)));
    float3 r = reflect(v, n);
    float k = 0.05 + 0.95 * pow(1 - saturate(abs(dot(v, n))), 5.0);
    float3 c = skyAt(float3(r.xy, abs(r.z) + 0.05), sky) * f.light.x * 1.6;
    // the marquee, as the windows opposite would see it
    float3 to = normalize(float3(0, -3.6, 5.2) - in.world);
    float s = saturate(dot(r, to));
    c += (WARM * 1.4 * f.light.z + RED * 1.2 * f.light.y) * pow(s, 60.0);
    return half4(half3(c * k), 1);
}
constant float3 CHANDELIERS[5] = {float3(-2.0, 4.2, 2.8), float3(0.5, 5.2, 2.8), float3(2.2, 3.7, 2.8), float3(-0.4, 8.6, 2.8), float3(-3.2, 7.6, 2.8)};
fragment half4 doorFragment(GlassOut in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<half> sky [[texture(0)]]) {
    float3 v = normalize(in.world - f.eye.xyz);
    float3 c = float3(0.012, 0.018, 0.024) * f.light.x * (0.04 + pow(1 - abs(v.y), 5.0));
    float2 p = in.world.xz;
    // drops: each a little lens that shows the lamps inside
    for (int l = 0; l < 2; l++) {
        float s = l == 0 ? 24.0 : 60.0;
        float2 q = p * float2(s, s * 0.7), cell = floor(q);
        float2 h = hash22(cell + l * 91.0);
        float clump = 0.5 + 0.5 * sin(p.x * 5.3 + 1.7 * sin(p.y * 3.1)) * sin(p.y * 4.1 + 2.0 * sin(p.x * 2.7));
        if (h.x > (l == 0 ? 0.24 : 0.62) * clump * clump) continue;
        float2 d = (q - cell - 0.5 - 0.3 * (hash22(cell + 7.0) - 0.5)) / (0.2 + 0.22 * h.y);
        float r2 = dot(d, d);
        if (r2 > 1) continue;
        float3 bent = normalize(v + float3(-d.x, 0, -d.y) * 0.62);
        float lit = 0;
        for (int k = 0; k < 5; k++) {
            float3 to = CHANDELIERS[k] - in.world;
            float along = to.y / max(bent.y, 0.05);
            float3 miss = bent * along - to;
            lit += exp(-dot(miss, miss) * 1.7);
        }
        c += float3(1.0, 0.62, 0.3) * (lit * 1.3 + 0.004) * (1 - r2 * 0.6) * f.light.z;
    }
    return half4(half3(c), 1);
}

// ---------------------------------------------------------------- weather
struct RainOut { float4 position [[position]]; half3 color; float2 across; };

static float3 airLight(float3 p, constant Frame &f, const device packed_float3 *lamps) {
    float3 c = float3(0.030, 0.055, 0.085) * f.light.x;
    float2 out = max(abs(p.xy - float2(0, -1.9)) - float2(4.6, 1.8), 0.0);
    float below = p.z < 3.7 ? 1.0 : 0.12;
    c += WARM * 0.85 * f.light.z * below / (1.0 + 1.1 * dot(out, out) + 0.12 * (p.z - 3.7) * (p.z - 3.7));
    float3 s = max(abs(p - float3(0, -3.5, 6.0)) - float3(4.4, 0.1, 1.2), 0.0);
    c += RED * 0.75 * f.light.y / (1.0 + 1.6 * dot(s, s));
    for (int i = 0; i < 6; i++) {
        float3 d = p - float3(lamps[i]);
        c += float3(1.0, 0.36, 0.085) * 0.55 * f.light.x / (0.12 + dot(d, d));
    }
    return c;
}

vertex RainOut rainVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device packed_float3 *lamps [[buffer(5)]]) {
    RainOut o;
    float3 h = hash3(k * 3 + 11), h2 = hash3(k * 3 + 5003);
    const float2 span = float2(24, 24);
    // drops live in a box that travels with the camera but stay put in the world
    float2 home = f.eye.xy + f.ahead.xy * 10.5;
    float2 xy = home + (fract((h.xy * span - home) / span) - 0.5) * span;
    float speed = 8.0 + 1.5 * h2.x, tall = 15.0;
    float z = fract(h.z - f.eye.w * speed / tall) * tall;
    float length_ = 0.17 + 0.17 * h2.y;
    float3 lean = float3(0.09, 0.02, 1.0);
    float3 p = float3(xy, 0) + lean * z;
    float3 q = p + lean * length_;
    float4 a = f.viewProj * float4(p, 1), b = f.viewProj * float4(q, 1);
    bool roofed = (p.y > -3.85 && abs(p.x) < 5.15 && p.z < 5.7) || (p.y > -0.9 && abs(p.x) < 8.2);
    float away = a.w;
    if (roofed || away < 0.7 || b.w < 0.7) { o.position = float4(2, 2, 2, 1); o.color = 0; o.across = 0; return o; }
    float2 sa = a.xy / a.w, sb = b.xy / b.w;
    float2 dir = normalize((sb - sa) * f.size.xy + 1e-5);
    float wide = (0.0007 + 0.0006 * h2.z) * 2.0 * f.right.w / away * f.size.x * 0.5;   // true width in pixels
    float drawn = max(wide, 0.7);
    float2 side = float2(-dir.y, dir.x) * drawn * f.size.zw * 2.0;
    float s = (i & 1) ? 1.0 : -1.0;
    float4 c = (i & 2) ? b : a;
    c.xy += side * s * c.w;
    o.position = c;
    o.across = float2(s, (i & 2) ? 1 : -1);
    float fade = smoothstep(1.5, 5.0, away) * exp(-away * 0.03);
    o.color = half3(airLight(p, f, lamps) * min(1.0, wide / drawn) * fade * 1.6);
    return o;
}
fragment half4 rainFragment(RainOut in [[stage_in]]) {
    float k = (1 - in.across.x * in.across.x) * (1 - in.across.y * in.across.y);
    return half4(in.color * half(k), 1);
}

// Crowns thrown up where drops land, and water running off the canopy's edge.
vertex RainOut splashVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant float4 *edge [[buffer(4)]], const device packed_float3 *lamps [[buffer(5)]]) {
    RainOut o;
    float3 h = hash3(k * 5 + 21);
    float3 p; float2 size;
    if (k < 1100) {
        float beat = f.eye.w * (3.6 + 2 * h.x) + h.y;
        float u = fract(beat);
        float3 g = hash3(k * 5 + uint(floor(beat)) * 7919U + 3);
        float reach = 1.2 + 13.0 * g.y * g.y;
        float2 xy = f.eye.xy + f.ahead.xy * reach + f.right.xy * (g.x - 0.5) * reach * 1.25;
        bool dry = (xy.y > -3.85 && abs(xy.x) < 5.15) || xy.y > -0.6 || g.z > f.look.x;
        float base = xy.y > -4.9 && (xy.x < 9.3 || xy.x > 14.0) ? 0.16 : 0.0;
        float a = 6.283 * g.z;
        p = float3(xy + float2(cos(a), sin(a)) * 0.045 * u, base + 0.004 + 0.055 * sin(M_PI_F * u) * (0.4 + g.x));
        size = float2(0.0026 + 0.0022 * g.z);
        if (dry) { o.position = float4(2, 2, 2, 1); o.color = 0; o.across = 0; return o; }
    } else {
        uint n = k - 1100;
        float4 e = edge[n % 64];
        float u = fract(h.x + f.eye.w * (0.7 + 0.5 * h.y));
        float fall = 3.45 * pow(u, 2.2);
        p = float3(mix(e.xy, e.zw, h.z), 3.69 - fall);
        size = float2(0.0034, 0.005 + 0.09 * u * u);
    }
    float4 c = f.viewProj * float4(p, 1);
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float2 px = size * float2(f.right.w, f.ahead.w) / c.w * f.size.xy * 0.5;
    float2 drawn = max(px, 0.6);
    float cover = min(1.0, px.x / drawn.x) * min(1.0, px.y / drawn.y);
    c.xy += s * drawn * f.size.zw * 2.0 * c.w;
    o.position = c;
    o.across = s;
    o.color = half3(max(airLight(p, f, lamps) - float3(0.03, 0.055, 0.085) * f.light.x * 0.8, 0.0) * cover * 1.1);
    return o;
}

// Halo of a street lantern in wet air.
vertex RainOut haloVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device packed_float3 *lamps [[buffer(5)]]) {
    RainOut o;
    float4 c = f.viewProj * float4(float3(lamps[k]), 1);
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    c.xy += s * 1.15 * float2(f.right.w, f.ahead.w);
    o.position = c;
    o.across = s;
    o.color = half3(float3(1.0, 0.36, 0.085) * f.light.x);
    return o;
}
fragment half4 haloFragment(RainOut in [[stage_in]]) {
    float r = length(in.across);
    float k = 0.05 * exp(-r * 4.2) * saturate(1 - r) + 14.0 * exp(-r * r * 2600.0);
    return half4(in.color * half(k), 1);
}

// ---------------------------------------------------------------- lens and film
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
fragment half4 filmFragment(Full in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<half> scene [[texture(0)]], texture2d<half> bloom [[texture(1)]], texture3d<half> film [[texture(2)]]) {
    float3 c = float3(scene.sample(smooth, in.uv).rgb);
    c = c * (1 - f.look.y) + float3(bloom.sample(smooth, in.uv).rgb) * f.look.y;
    float2 q = in.uv - 0.5;
    c *= 1 - 0.5 * dot(q, q);
    uint2 px = uint2(in.position.xy);
    float g = hash1(px.x + px.y * 4099U + uint(f.eye.w * 24.0) * 7919U) + hash1(px.x * 3U + px.y * 8191U + uint(f.eye.w * 24.0) * 104729U) - 1.0;
    c *= 1 + g * f.look.z;
    float3 e = (log2(max(c, 1e-6)) + 11.0) / 17.0;
    e = saturate(e) * (47.0 / 48.0) + 0.5 / 48.0;
    float3 o = float3(film.sample(smooth, e).rgb);
    o += (hash1(px.x * 7U + px.y * 5003U) - 0.5) / 255.0;
    return half4(half3(o), 1);
}
