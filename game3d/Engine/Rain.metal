// Rain: drops that land on what is really there, water that answers, water that runs, and wet air.
// Part of City.metal, which includes it. Compiled by itself it is empty, so no build script has to know about it.
#ifdef IN_CITY

struct RainU {
    float4 eye;              // xyz, seconds
    float4 step;             // seconds since the last picture, 1 = calm, 1 = inside a car, how much rain
    float4 ahead;            // the way the lens looks, level; z = up or down; w = how fine the drops are drawn
    float4 go;               // how the lens moves, w = the size of the lid's picture
    float4 lid;              // the lid seen from above: corner, 1 / its size, metres a cell
    float4 height;           // its lowest and how far to its highest
    float4 pond;             // the live water: its middle in cells, metres a cell, 1 / its size
    float4 was;              // its middle last time, below 0 = start again, half its cells
    float4 near;             // the fine picture of rings: corner, 1 / its size, its size
    float4 far;              // the wide one
    float4 map;              // where the city's maps start, 1 / their size
    float4 gust;             // how far the wind has carried the rain, how fast it does now
    uint4 count;             // drops, picture number, pokes, places for rims
    uint4 more;              // thrown water: first new one, how many new, how many in all, who throws
    float4 burst[2];         // where water comes out of the ground: x y, for how many seconds, how hard
    float4 wave[6];          // waves against a wall: x y, when it broke, how hard (0: none)
    float4 wall[6];          // the way out to the water, half its length, how high the wall is
    float4 brew;             // x: 1 = Weather.brews, how many waves
};
struct Drop { packed_float3 at; float when; packed_float2 lean; float big; uint kind; };      // where and when it lands; kind: 0 damp stone, 1 standing water, 2 a thing, 3 sea, 7 out of sight; seed above
struct Poke { float4 a, b; };                                              // from x y, radius, how hard; to x y, froth, 1 foot 2 wheel
struct Rim { packed_float3 at; float floor; packed_float2 out; float rate; uint seed; };      // an edge that water falls off
struct Thrower { float4 at, go; };                                         // xyz, radius; velocity, 1 foot 2 wheel
struct Bead { packed_float3 at; float born; packed_float3 go; float big; };
struct Cloud { float4 at, go, how; };                                      // xyz, age 0..1; stretch, strength; size, ground, seed, kind: 0 spray, 1 steam, 2 spatter, 3 breath

constexpr sampler nearest(filter::nearest, address::clamp_to_edge);
constexpr sampler around_(filter::linear, address::repeat);

// ---------------------------------------------------------------- where things are
static float heightAt(float2 p, float4 map, texture2d<float> hill, texture2d<float> edge) {
    float2 uv = (p - map.xy) * map.zw;
    return hill.sample(smooth, uv, level(0)).r + (edge.sample(smooth, uv, level(0)).r > 0.504 ? 0.16 : 0.0);
}
static bool canopy(float2 p) {                                              // the Marlow's, which is not part of any block
    if (abs(p.x) > 5.05 || p.y < -3.76 || p.y > 0.8) return false;
    float2 c = float2(abs(p.x) - 3.80, -2.51 - p.y);
    return c.x < 0 || c.y < 0 || length(c) < 1.25;
}
/// The highest thing over a place: what the rain meets first.
static float lidAt(float2 p, constant RainU &q, depth2d<float> lid, texture2d<float> roof) {
    float2 uv = (p - q.lid.xy) * q.lid.z;
    float z = -100;
    if (all(uv > 0.002) && all(uv < 0.998)) {
        float d = lid.read(uint2(uv * q.go.w));
        if (d > 0) z = q.height.x + d * q.height.y;
        if (abs(p.x) < 9.5 && p.y > -4 && p.y < 45) z = max(z, canopy(p) ? 5.7 : p.y > -0.8 ? roof.sample(nearest, (p - q.map.xy) * q.map.zw, level(0)).r : -100.0);
    } else z = roof.sample(nearest, (p - q.map.xy) * q.map.zw, level(0)).r;
    return z;
}
/// Where to read the puddles' picture. It was painted for the street before the theatre, with one long rut down it. Repeated as it is, the rut runs dead
/// straight for the whole front. Away from the theatre it wanders and breaks up, and at the picture's edges, which do not match, it turns back.
struct Puddles { float2 a, b; float mix_; };
static Puddles puddles(float2 p) {
    float2 region = (p - float2(-20, -24)) / 44.0;
    region.y = -region.y;
    float2 off = max(abs(p - float2(2, -8)) - float2(16, 12), 0.0);
    float away_ = smoothstep(0.0, 22.0, off.x + off.y);
    region.y += away_ * (0.055 * sin(p.x * 0.093 + 0.8) + 0.040 * sin(p.x * 0.231 + p.y * 0.05) + 0.022 * sin(p.x * 0.61 + 2.0));
    region.x += away_ * 0.045 * sin(p.y * 0.17 + 1.3);
    float2 fold = abs(fract(region * 0.5) * 2 - 1);
    Puddles o;
    o.a = float2(1 - fold.x, fold.y);
    o.b = 1 - abs(fract((float2(region.y, region.x) * 0.37 + 0.31) * 0.5) * 2 - 1);
    o.mix_ = mix(0.45, 0.62, away_);
    return o;
}
/// How deep the water stands, in the road shader's own measure: above 0 it closes over the stones, 1 is about 2 cm.
static float poolLevel(float low, float grain, bool slab, bool setts, float slope) {
    return (slab ? 5.865 : setts ? 6.6 : 7.55) - low * 10.0 - grain * (slab ? 1.6 : setts ? 2.6 : 4.2) - slope * 3.0;
}
static float edgeAt(float2 p, float4 map, texture2d<float> edge) { return (edge.sample(smooth, (p - map.xy) * map.zw, level(0)).r * 255.0 - 128.0) * 0.02; }
/// 1 where something hangs over the ground: an awning, a porch, a bridge. z: the ground.
static float shelterAt(float2 p, float z, float4 map, texture2d<float> roof) {
    float2 many = float2(roof.get_width(), roof.get_height()), at = (p - map.xy) * map.zw * many - 0.5, t = fract(at);
    float4 o = step(z + 1.6, roof.gather(smooth, (floor(at) + 1.0) / many));      // each corner asked, then blended: never a height between a roof and the street
    return mix(mix(o.w, o.z, t.x), mix(o.x, o.y, t.x), t.y);
}
/// Water runs along the foot of the kerb.
static float gutterAt(float e) { float g = smoothstep(-0.52, -0.06, e) * step(e, 0.03); return g * g * 2.3; }
static float poolAt(float2 p, constant RainU &q, texture2d<float> hill, texture2d<float> edge, texture2d<uint> under_, texture2d<half> water) {
    float2 uv = (p - q.map.xy) * q.map.zw;
    uint s = under_.read(uint2(clamp(uv, 0.0, 0.9999) * float2(under_.get_width(), under_.get_height()))).r;
    if (s >= 4) return -2;
    float kerb = edgeAt(p, q.map, edge);
    if (kerb > 0.0 && kerb < 0.36) return -2;                               // the kerbstone stands proud and drains
    Puddles d = puddles(p);
    float w = mix(float(water.sample(tiled, d.a, level(0)).r), float(water.sample(tiled, d.b, level(0)).r), d.mix_);
    float2 g = float2(hill.sample(smooth, uv + float2(0.7 * q.map.z, 0), level(0)).r - hill.sample(smooth, uv - float2(0.7 * q.map.z, 0), level(0)).r,
                      hill.sample(smooth, uv + float2(0, 0.7 * q.map.w), level(0)).r - hill.sample(smooth, uv - float2(0, 0.7 * q.map.w), level(0)).r) / 1.4;
    float slope = saturate(dot(g, g) * 20.0);
    return poolLevel(w, 0.42, s == 3, s == 2, slope) + (s < 2 ? gutterAt(kerb) : 0.0);
}

// ---------------------------------------------------------------- light on water in the air
static float3 airGlow(float3 p, float3 n, constant CityU &u, texture2d_array<half> air) {
    float2 uv = (p.xy - u.air.xy) * u.air.zw;
    float up = saturate((p.z - u.info.w - 0.7) / 1.9);
    float3 k = n * n, c = 0;
    int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    for (int i = 0; i < 3; i++) c += k[i] * mix(float3(air.sample(smooth, uv, side[i], level(0)).rgb), float3(air.sample(smooth, uv, 6 + side[i], level(0)).rgb), up);
    return c;
}
/// A drop is a small lens: it shows what is behind it, so lamps beyond it make it burn and lamps behind you hardly do.
static float3 rainLight(float3 p, float3 v, constant CityU &u, constant Frame &f, texture2d_array<half> air) {
    float3 c = float3(0.004, 0.007, 0.011) + float3(0.68, 0.79, 1.0) * f.bolt.w * 0.09 + 0.10 * airGlow(p, -v, u, air) + 0.015 * airGlow(p, float3(0, 0, 1), u, air);
    int n = int(u.info.x);
    for (int i = 0; i < n; i++) {
        float3 d = u.lamp[i].xyz - p;
        float r2 = dot(d, d);
        if (r2 > 600) continue;
        float3 l = d * rsqrt(r2);
        float ahead = saturate(dot(-v, l)), k = 0.45 + 3.2 * ahead * ahead * ahead * ahead * ahead;
        c += k * (u.lamp[i].w > 0.5 ? SODIUM * 2.1 * smoothstep(0.05, 0.55, l.z) : LANTERN * 1.0) / (0.4 + r2);
    }
    if (dot(p.xy, p.xy) < 2500) {                                           // the marquee's bulbs, and the red of its sign
        float2 out = max(abs(p.xy - float2(0, -1.9)) - float2(4.6, 1.8), 0.0);
        float3 s = max(abs(p - float3(0, -3.5, 6.0)) - float3(4.4, 0.1, 1.2), 0.0);
        float seen = 0.35 + 1.6 * pow(saturate(dot(-v, normalize(float3(clamp(p.x, -4.0, 4.0), -2.0, 4.6) - p))), 3.0);
        c += seen * (float3(1.0, 0.402, 0.105) * 0.85 * f.light.z * (p.z < 3.7 ? 1.0 : 0.12) / (1.0 + 0.8 * dot(out, out)) + float3(1.0, 0.03, 0.018) * 0.60 * f.light.y / (1.0 + 0.9 * dot(s, s)));
    }
    if (f.drive.x > 0.5) {                                                  // the headlamps' own weather
        float3 e = p - f.torchAt.xyz;
        float r = length(e), a = dot(e / r, f.torchDir.xyz);
        c += TORCH * f.torchAt.w * (f.torchDir.w + f.drive.x - 1.0) * 0.015 * smoothstep(0.80, 0.99, a) / (r * r + 6.0);
    }
    return c;
}

/// Low over the road a drop shows about what the water under it shows: the live mirror, softened.
static float3 mirrorGlow(float3 p, constant Frame &f, texture2d<half> mirror) {
    float k = f.fwd.w < -50 ? 0.0 : saturate(1.4 - abs(p.z - f.fwd.w) * 3.0);
    if (k <= 0) return 0;
    float4 c = f.viewProj * float4(p, 1);
    if (c.w < 0.2) return 0;
    return k * min(float3(mirror.sample(smooth, c.xy / c.w * float2(0.5, -0.5) + 0.5, level(3.5)).rgb), 3.0);
}

// ---------------------------------------------------------------- noise for running water and mist: slope x, slope y, height
static float lattice(float2 p, float n) {
    float2 i = floor(p), t = p - i;
    t = t * t * t * (t * (t * 6 - 15) + 10);
    float2 a = fmod(i + n, n), b = fmod(i + 1 + n, n);
    return mix(mix(hash22(a + 3.1).x, hash22(float2(b.x, a.y) + 3.1).x, t.x), mix(hash22(float2(a.x, b.y) + 3.1).x, hash22(b + 3.1).x, t.x), t.y);
}
static float clouds(float2 uv) {
    float v = 0, a = 0.5;
    for (float n = 5; n < 90; n *= 2) { v += a * lattice(uv * n, n); a *= 0.55; }
    return v / 1.05;
}
kernel void rainNoise(uint2 i [[thread_position_in_grid]], texture2d<half, access::write> out [[texture(0)]]) {
    float s = 1.0 / float(out.get_width());
    float2 uv = (float2(i) + 0.5) * s;
    float h = clouds(uv);
    float2 g = float2(clouds(fract(uv + float2(s, 0))) - clouds(fract(uv - float2(s, 0))), clouds(fract(uv + float2(0, s))) - clouds(fract(uv - float2(0, s)))) / (2 * s);
    out.write(half4(half2(g * 0.05), half(h), 1), i);
}

// ---------------------------------------------------------------- the lid: the city from straight above, highest wins
vertex float4 lidVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant Node &node [[buffer(3)]]) {
    return m * (node.m * float4(float3(v[i].p), 1));
}

// ---------------------------------------------------------------- drops that land
constant float FALL = 0.16, WET = 0.95, DRY = 0.24;
constant uint SPARKS = 65536, RINGS = 24576;
static bool inView(float3 p, constant Frame &f, float more) {
    float4 c = f.viewProj * float4(p, 1);
    return c.w > 0.25 && abs(c.x) < c.w * more + 0.12 && abs(c.y) < c.w * more + 0.12;
}
static void land(thread Drop &d, constant RainU &q, depth2d<float> lid, texture2d<float> hill, texture2d<float> edge, texture2d<float> roof, texture2d<uint> under_, texture2d<half> water, uint seed) {
    float2 p = float2(d.at[0], d.at[1]);
    float g = heightAt(p, q.map, hill, edge), z = lidAt(p, q, lid, roof);
    uint kind;
    float2 lean = 0;
    if (z < -50) z = g;
    if (z > q.eye.z + 0.3) kind = 7;
    else if (z < -1.0 && g < 0.5) { kind = 3; z = -1.7; }
    else if (abs(z - g) < 0.07) kind = poolAt(p, q, hill, edge, under_, water) > 0.0 ? 1 : 0;
    else {
        kind = 2;
        float c = q.lid.w * 1.5;
        lean = clamp(float2(lidAt(p - float2(c, 0), q, lid, roof) - lidAt(p + float2(c, 0), q, lid, roof), lidAt(p - float2(0, c), q, lid, roof) - lidAt(p + float2(0, c), q, lid, roof)) / (2 * c), -1.6, 1.6);
    }
    d.at[2] = z;
    d.lean = lean;
    d.kind = kind | (seed << 3);
}
kernel void rainLand(uint k [[thread_position_in_grid]], device Drop *drops [[buffer(0)]], constant Frame &f [[buffer(1)]], constant RainU &q [[buffer(2)]],
                     device atomic_uint *tally [[buffer(3)]], device uint *sparks [[buffer(4)]], device uint *rings [[buffer(5)]], const device Rim *rims [[buffer(6)]], const device uint *rimTally [[buffer(7)]],
                     texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d<float> roof [[texture(2)]], depth2d<float> lid [[texture(3)]], texture2d<uint> under_ [[texture(4)]], texture2d<half> water [[texture(5)]]) {
    Drop d = drops[k];
    float now = q.eye.w, age = now - d.when;
    if (k < q.count.x) {
        uint kind = d.kind & 7;
        bool lost = !inView(d.at, f, 1.3), over = age > (kind == 1 ? WET : DRY) || age < -0.5;
        if (lost || over) {
            uint seed = k * 1664525U + q.count.y * 22695477U;
            bool level_ = q.ahead.z > -0.55;
            for (int i = 0; i < 5; i++) {
                float3 h = hash3(seed + uint(i) * 7919U);
                float r = level_ ? 0.4 + 16.0 * h.x : 6.0 * h.x, a = (h.y * 2 - 1) * (level_ ? 1.15 : M_PI_F);
                float2 u = float2(cos(a), sin(a));
                float2 p = q.eye.xy + r * (q.ahead.xy * u.x + float2(q.ahead.y, -q.ahead.x) * u.y) + q.go.xy * 0.12;
                d.at = float3(p, heightAt(p, q.map, hill, edge));
                if (inView(d.at, f, 1.25)) break;
            }
            float3 h = hash3(seed + 104729U);
            d.big = 0.55 + 0.95 * h.x * h.x * h.x;
            land(d, q, lid, hill, edge, roof, under_, water, seed >> 3);
            // One that was thrown away because the lens turned comes back in the middle of its life, or the ground would fall quiet.
            d.when = now + FALL - (lost || q.step.x > 0.1 ? h.y * (FALL + ((d.kind & 7) == 1 ? WET : DRY)) : 0.03 * h.y);
            drops[k] = d;
        }
    } else {                                                                // the last drop to fall off this edge
        uint r = k - q.count.x;
        if (r >= min(rimTally[1] / 5, q.count.w)) return;
        Rim e = rims[r];
        float H = e.at[2] - e.floor, fall = sqrt(max(H, 0.05) / 4.905);
        float j = floor((now - fall) * e.rate + hash1(e.seed));
        float when = (j - hash1(e.seed)) / e.rate + fall;
        if (when != d.when) {
            float2 s = hash22(float2(fmod(j, 997.0), float(e.seed & 1023))) - 0.5;
            float2 p = float2(e.at[0], e.at[1]) + float2(e.out) * 0.05 + s * 0.03 + q.gust.zw * fall * 0.12;
            d.at = float3(p, 0); d.big = 1.5 + 0.5 * s.x;
            land(d, q, lid, hill, edge, roof, under_, water, (e.seed + uint(j) * 31U) & 0xFFFFFF);
            float kerb = edgeAt(p, q.map, edge);
            if ((d.kind & 7) == 0 && !(kerb > 0.0 && kerb < 0.36)) d.kind |= 1;      // it has worn itself a puddle
            d.when = when;
            drops[k] = d;
        }
    }
    age = now - d.when;
    uint kind = d.kind & 7;
    float3 at = d.at;
    if (kind == 7 || !inView(at, f, 1.12)) return;
    float far = distance(at, q.eye.xyz);
    uint list[12]; int n = 0;
    if (age < 0) { if (age > -FALL) list[n++] = 0; }
    else {
        if (age < 0.10 && far < 8 && d.big > (kind == 1 ? 0.62 : 0.85)) list[n++] = 1;
        // a big drop throws a few beads you can follow; most hits are too small to throw anything you would see
        int few = q.step.y > 0.5 ? 0 : int((far < 5 ? 5.0 : 3.0) * q.ahead.w * smoothstep(0.55, 1.0, d.big) + hash1(d.kind >> 3) * 0.9);
        if (age < (kind == 1 ? 0.34 : 0.22)) for (int i = 0; i < few; i++) list[n++] = 3 + i;
        if ((kind == 1 || kind == 3) && age > 0.045 && age < 0.24 && far < 9 && d.big > 1.05) list[n++] = 2;
        if (kind == 1 && age < WET && d.big > 0.66) { uint to = atomic_fetch_add_explicit(tally + 5, 1, memory_order_relaxed); if (to < RINGS) rings[to] = k; }
    }
    if (n > 0 && k < q.count.x && kind < 3 && far < 12) {                   // something has driven over it, or away from under it
        float top = lidAt(at.xy, q, lid, roof);
        if (top > at.z + 0.22 || (top < at.z - 0.22 && top > -50)) n = 0;
    }
    if (n > 0) {
        uint to = atomic_fetch_add_explicit(tally + 1, n, memory_order_relaxed);
        for (int i = 0; i < n; i++) if (to + i < SPARKS) sparks[to + i] = k << 4 | list[i];
    }
}

struct SparkOut { float4 position [[position]]; half3 color [[flat]]; float2 st; float2 more [[flat]]; };
static SparkOut nothing() { SparkOut o; o.position = float4(2, 2, 2, 1); o.color = 0; o.st = 0; o.more = 0; return o; }
/// A drop as one exposure sees it: a short stroke along the way it moves.
static SparkOut stroke(uint i, float3 p, float3 go, float wide, float open, constant Frame &f, constant RainU &q, float3 light) {
    float4 a = f.viewProj * float4(p, 1), b = f.viewProj * float4(p - (go - q.go.xyz) * open, 1);
    if (min(a.w, b.w) < 0.22) return nothing();
    float2 px = f.size.xy * 0.5, sa = a.xy / a.w * px, sb = b.xy / b.w * px, d = sb - sa;
    float l = length(d), w = wide * f.right.w / a.w * px.x, drawn = max(w, 0.62);
    float2 u = l > 0.01 ? d / l : float2(0, 1), s = float2(-u.y, u.x);
    float2 c = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float2 at = (c.y > 0 ? sb + u * drawn : sa - u * drawn) + s * c.x * drawn;
    SparkOut o;
    float4 e = c.y > 0 ? b : a;
    o.position = float4(at / px * e.w, e.zw);
    o.st = c;
    o.more = float2(0, 0);
    float cover = min(1.0, w / drawn);
    o.color = half3(light * cover * mix(1.0, 2.0 * drawn / (l + 2.0 * drawn), 0.72));
    return o;
}
vertex SparkOut sparkVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device Drop *drops [[buffer(2)]], const device uint *sparks [[buffer(3)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]],
                            texture2d<half> mirror [[texture(10)]], texture2d_array<half> air [[texture(14)]], texture2d<float> roof [[texture(2)]], depth2d<float> lid [[texture(3)]]) {
    if (k >= SPARKS) return nothing();
    uint id = sparks[k], shape = id & 15;
    Drop d = drops[id >> 4];
    float age = q.eye.w - d.when, big = d.big;
    uint kind = d.kind & 7, seed = d.kind >> 3;
    float3 at = d.at, v = normalize(q.eye.xyz - at), n = normalize(float3(float2(d.lean), 1));
    float dist = distance(q.eye.xyz, at), fade = exp(-dist * 0.03);
    bool mine = q.step.z > 0.5 && dist < 6;                                 // the car you sit in drives on into drops that were aimed at the road: what is under its roof now is not drawn
    if (mine && at.z < lidAt(at.xy, q, lid, roof) - 0.06) return nothing();
    if (shape == 0) {                                                       // still falling
        float3 go = float3(q.gust.zw, -8.6);
        if (mine) for (int j = 0; j < 4; j++) { float3 a = at + go * age - (go - q.go.xyz) * (float(j) / 3.0 / 55.0); if (a.z < lidAt(a.xy, q, lid, roof) - 0.03) return nothing(); }
        return stroke(i, at + go * age, go, 0.0008 * big, 1.0 / 55.0, f, q, rainLight(at, v, u, f, air) * 4.0 * fade);
    }
    if (shape >= 3) {                                                       // thrown up again
        float s = float(shape - 3);
        float3 h = hash3(seed * 16 + shape), h2 = hash3(seed * 16 + shape + 40009U);
        float a = 6.283 * ((s + 0.8 * h.x) / 5.0 + hash1(seed));
        bool pool = kind == 1 || kind == 3;
        float up = pool ? 0.75 + 1.15 * h.y : kind == 2 ? 0.45 + 1.25 * h.y * h.y : 0.30 + 0.95 * h.y * h.y, out = pool ? 0.18 + 0.55 * h.z : 0.35 + 1.15 * h.z;
        float3 x = normalize(cross(n, float3(0.3, 1, 0.1))), y = cross(n, x);
        float3 go = (n * up + (x * cos(a) + y * sin(a)) * out) * sqrt(big);
        float t = age - (kind == 1 ? 0.012 : 0.0);
        float3 p = at + go * t + float3(0, 0, -4.905 * t * t);
        if (t < 0 || dot(p - at, n) < -0.002) return nothing();
        go.z -= 9.81 * t;
        // A bead shows the whole street behind it, small and upside down: about its mean, so it is dark before a bright reflection and bright before a dark one.
        SparkOut o = stroke(i, p, go, 0.0007 + 0.0011 * h2.x * h2.x * big, 1.0 / 240.0, f, q, 1.0);
        float seen = o.color.r * smoothstep(0.24, 0.16, age);
        o.color = half3((1.5 * rainLight(p, v, u, f, air) + 0.30 * mirrorGlow(p, f, mirror)) * (0.5 + 1.6 * h2.y) * seen * fade);
        o.more = float2(3, seen);
        return o;
    }
    float3 side = normalize(cross(n, v)), up = n;
    if (shape == 1 && kind != 1 && kind != 3) {                             // on stone there is no wall of water: it bursts flat, a ragged star that is gone in a blink
        float t = age / 0.06;
        if (t >= 1) return nothing();
        float2 c = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
        float wide = (0.004 + 0.016 * sqrt(t)) * min(big, 1.25);
        float4 o4 = f.viewProj * float4(at + (side * c.x + normalize(cross(n, side)) * c.y) * wide + n * 0.004, 1);
        if (o4.w < 0.22) return nothing();
        SparkOut o;
        o.position = o4; o.st = c; o.more = float2(4 + 0.9 * t, float(seed & 255));
        float px = wide * f.right.w / o4.w * f.size.x * 0.5;
        o.color = half3((rainLight(at + n * 0.02, v, u, f, air) + 0.2 * mirrorGlow(at, f, mirror)) * 2.0 * (0.3 + 0.9 * hash1(seed + 9)) * (1 - t) * fade * smoothstep(0.8, 2.5, px));
        return o;
    }
    // the crown and the jet stand on the surface and face the eye
    float t = shape == 1 ? age / 0.10 : (age - 0.045) / 0.195;
    float wide, tall;
    float high = saturate(dot(v, n));                                       // how much from above it is seen: the lip opens into an oval
    if (shape == 1) { wide = (kind == 1 ? 0.005 + 0.011 * sqrt(t) : 0.005 + 0.013 * sqrt(t)) * min(big * big, kind == 1 ? 1.9 : 1.1); tall = (kind == 1 ? 0.014 : 0.004) * big * sin(M_PI_F * min(1.0, 0.18 + 0.82 * t)); }
    else { wide = 0.0022 * big; tall = 0.026 * big * sin(M_PI_F * t) * (0.35 + 0.85 * hash1(seed + 5)); }
    float2 c = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : 0.0);
    float3 over = normalize(cross(v, side));
    float lift = shape == 1 ? (c.y > 0 ? tall * sqrt(max(0.0, 1 - high * high)) + wide * high : -wide * high) : c.y * tall;
    float4 o4 = f.viewProj * float4(at + side * c.x * wide + (shape == 1 ? over : up) * lift + n * 0.002 + v * (shape == 1 ? wide : 0.0), 1);
    if (o4.w < 0.22) return nothing();
    SparkOut o;
    float px = wide * f.right.w / o4.w * f.size.x * 0.5;
    if (px < 0.7) o4.xy += (f.viewProj * float4(side * c.x * wide, 0)).xy * (0.7 / px - 1);
    o.position = o4;
    o.st = c;
    float rise = tall * sqrt(max(0.0, 1 - high * high)), whole = rise + 2 * wide * high;
    o.more = float2(shape + (shape == 1 ? 0.9 * clamp(wide * high / max(whole, 1e-5), 0.0, 0.5) : 0.0), float(seed & 255));       // the oval's half height, as a part of all of it
    o.color = half3((rainLight(at + n * 0.02, v, u, f, air) + 0.35 * mirrorGlow(at, f, mirror)) * (shape == 1 ? (kind == 1 ? 3.0 : 1.0) * (0.3 + 1.5 * hash1(seed + 9) * hash1(seed + 11)) * (1 - t) * (1 - t) : 1.3) * fade * min(1.0, px / 0.7));
    return o;
}
fragment half4 sparkFragment(SparkOut in [[stage_in]]) {
    float k;
    if (in.more.x > 3.5) {                                                  // the flat burst on stone: spokes of unequal length that part from the middle
        float t = (in.more.x - 4) / 0.9, r = length(in.st), a = atan2(in.st.y, in.st.x), s = in.more.y;
        float spoke = 0.5 + 0.5 * sin(a * 7.0 + s + 1.3 * sin(a * 2.0 + s * 1.7)), reach = 0.45 + 0.5 * (0.5 + 0.5 * sin(a * 3.0 + s * 2.3));
        k = pow(spoke, 3.0) * smoothstep(reach, reach * 0.6, r) * smoothstep(0.75 * t - 0.15, 0.75 * t + 0.1, r) * 0.9;
        return half4(in.color * half(k), 0);
    }
    if (in.more.x > 2.5) {                                                  // a round bead: it hides what is behind it, and the lamp above makes one point on it
        float r2 = dot(in.st, in.st), body = smoothstep(1.0, 0.55, r2);
        float2 g = in.st - float2(0.25, 0.35);
        return half4(in.color * half(body * (0.7 + 0.6 * r2) + 2.6 * exp(-dot(g, g) * 9.0) * body), half(0.72 * body * in.more.y));
    }
    if (in.more.x < 0.5) k = (1 - in.st.x * in.st.x) * smoothstep(1.0, 0.55, abs(in.st.y));
    else if (in.more.x < 1.95) {                                            // a thin wall of water round a hole: its lip is a bright, broken oval, its sides hardly there
        float oval = max((in.more.x - 1.0) / 0.9, 0.04), x = in.st.x, y = in.st.y;
        float2 top = float2(x, (y - (1 - oval)) / oval);                    // the lip
        float a = atan2(top.y, x), torn = 0.55 + 0.45 * sin(a * 3 + in.more.y) * sin(a * 5 + in.more.y * 1.9);
        float r = length(top), line = (r - 0.86) / max(0.10, fwidth(r));
        float lit = pow(saturate(0.5 + 0.5 * cos(a - 1.2 - 0.02 * in.more.y)), 3.0);    // a lamp is on one side of it, so one side shines
        k = exp(-line * line) * (0.10 + 1.6 * torn * torn * torn * (0.25 + lit));
        float side = (1 - abs(x) / (0.62 + 0.3 * y));                       // the wall in front, seen through
        float foot = oval * (1 - sqrt(max(0.0, 1 - x * x)));
        if (side > 0 && y < 1 - oval) k += (0.10 + 0.22 * exp(-side * side * 90.0)) * smoothstep(foot, foot + 0.2, y);
    } else {                                                                // the jet, thinner toward its tip, where a bead is about to leave
        float y = in.st.y, w = mix(1.0, 0.30, smoothstep(0.0, 0.7, y)) + 0.12 * sin(y * 14.0 + in.more.y);      // it necks before it breaks
        float b = length(float2(in.st.x * 1.5, (y - 0.93) * 18.0)), e = in.st.x / w;
        k = max(saturate(1 - e * e) * smoothstep(0.95, 0.5, y) * 0.5, 0.8 * saturate(1.1 - b * b));
    }
    return half4(in.color * half(max(k, 0.0)), 0);
}

// ---------------------------------------------------------------- rings, drawn into a picture of the ground from above; where they cross they simply add
struct RingOut { float4 position [[position]]; float2 d; float2 more [[flat]]; };
vertex RingOut ringVertex(uint i [[vertex_id]], uint k [[instance_id]], const device Drop *drops [[buffer(2)]], const device uint *rings [[buffer(3)]], constant float4 &window [[buffer(4)]], constant RainU &q [[buffer(10)]]) {
    RingOut o;
    o.position = float4(2, 2, 2, 1); o.d = 0; o.more = 0;
    if (k >= RINGS) return o;
    Drop d = drops[rings[k]];
    float age = max(q.eye.w - d.when, 0.004), r = 0.022 + 0.40 * age * (0.8 + 0.2 * d.big);
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float2 uv = (float2(d.at[0], d.at[1]) + s * r - window.xy) * window.z;
    o.position = float4(uv.x * 2 - 1, 1 - uv.y * 2, 0, 1);
    o.d = s * r;
    o.more = float2(age, d.big);
    return o;
}
fragment half4 ringFragment(RingOut in [[stage_in]]) {
    // Long waves are slow and short ones quick, so a ring is a train of waves: fine at its front, wider behind, still water in the middle.
    float t = in.more.x, r = length(in.d) + 1e-5, c = r / t;
    float train = smoothstep(0.13, 0.20, c) * exp(-max(c - 0.22, 0.0) * max(c - 0.22, 0.0) * 160.0);
    float ph = 520.0 * c * c * r, wave = 1560.0 * c * c;                    // the short waves at the front tire first
    float s = cos(ph) * exp(-wave * wave * t * 4e-5) * train * 0.30 / (1.0 + r * 11.0) * exp(-t * 2.4) * smoothstep(0.0, 0.05, t);
    float dent = r / 0.012;                                                 // the hole it makes
    s += 0.9 * dent * exp(-dent * dent * 0.7) * exp(-t * 26.0);
    float hard = in.more.y * in.more.y;                                     // the few big drops make the rings you see, the rest only roughen the water
    s *= 0.30 * hard * hard * smoothstep(WET, WET * 0.7, t);
    return half4(half2(in.d / r * s), 0, 0);
}

// ---------------------------------------------------------------- live water: a sheet of small waves that follows you, stays where it is in the world, and stops at the shore of each puddle
kernel void rainPond(uint2 i [[thread_position_in_grid]], constant RainU &q [[buffer(0)]], const device half4 *a [[buffer(1)]], device half4 *b [[buffer(2)]], constant Poke *pokes [[buffer(3)]],
                     texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d<uint> under_ [[texture(4)]], texture2d<half> water [[texture(5)]],
                     texture2d<half, access::write> out [[texture(6)]]) {
    int N = int(q.was.w) * 2;
    int2 mid = int2(q.pond.xy), low = mid - N / 2, cell = low + ((int2(i) - low) % N + N) % N;      // which bit of the world this place holds now
    float2 p = (float2(cell) + 0.5) * q.pond.z;
    uint at = i.y * N + i.x;
    half4 w = a[at];                                                        // height, speed, froth, depth when still; metres
    int2 off = abs(cell * 2 + 1 - int2(q.was.xy) * 2);
    if (max(off.x, off.y) > N || q.was.z < 0) { float d = poolAt(p, q, hill, edge, under_, water); w = half4(0, 0, 0, half(d > -0.15 ? clamp(0.003 + d * 0.016, 0.002, 0.034) : 0.0)); }
    float h = w.x, v = w.y, froth = w.z, bed = w.w;
    uint l = i.y * N + (i.x + N - 1) % N, r = i.y * N + (i.x + 1) % N, d = ((i.y + N - 1) % N) * N + i.x, u = ((i.y + 1) % N) * N + i.x;
    half4 L = a[l], R = a[r], D = a[d], U = a[u];
    float hl = L.w > 0 ? float(L.x) : h, hr = R.w > 0 ? float(R.x) : h, hd = D.w > 0 ? float(D.x) : h, hu = U.w > 0 ? float(U.x) : h;     // the shore throws a wave back
    float dt = q.step.x > 0.1 ? 1.0 / 60 : min(q.step.x, 1.0 / 30), k = 1 / q.pond.z;      // a longer step than 1/19 s and the waves grow instead of dying away
    if (bed > 0 && q.was.z >= 0) {
        float speed = 9.81 * (bed + 0.004);
        v += dt * (speed * (hl + hr + hd + hu - 4 * h) * k * k - 1.1 * v - 0.6 * h);
        h += dt * v;
        for (uint j = 0; j < q.count.z; j++) {
            Poke e = pokes[j];
            float2 ab = e.b.xy - e.a.xy, ap = p - e.a.xy;
            float ll = dot(ab, ab), s = ll > 1e-8 ? saturate(dot(ap, ab) / ll) : 1.0;
            float2 to = ap - ab * s;
            float x2 = dot(to, to) / (e.a.z * e.a.z);
            if (x2 > 9) continue;
            if (e.b.w > 1.5) {                                              // a tyre leaves its track nearly dry and heaps the water beside it
                float track = exp(-x2 * x2 * 1.5);
                h = mix(h, -bed * 0.9, track * min(1.0, e.a.w));
                h += e.a.w * 0.006 * exp(-(x2 - 2.2) * (x2 - 2.2)) * min(1.0, bed * 90.0);
                v *= 1 - 0.8 * track;
            } else h -= e.a.w * 0.011 * (1 - x2) * exp(-x2) * min(1.0, bed * 90.0);
            froth = min(1.0, froth + e.b.z * exp(-x2 * 0.7));
        }
        h = clamp(h, -bed, 0.05);
    } else { h = 0; v = 0; }
    froth *= exp(-dt * 1.7);
    b[at] = half4(half(h), half(v), half(froth), half(bed));
    out.write(half4(half2(float2(hr - hl, hu - hd) * k * 0.5), half(h), half(froth)), i);
}

// ---------------------------------------------------------------- edges that water falls off: awnings, canopies, sills, lamp heads. Found from above, once for each new picture of the lid.
kernel void rainRims(uint2 i [[thread_position_in_grid]], constant RainU &q [[buffer(0)]], device Rim *rims [[buffer(1)]], device atomic_uint *tally [[buffer(2)]],
                     texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d<float> roof [[texture(2)]], depth2d<float> lid [[texture(3)]]) {
    const float step_ = 0.085;
    int2 cell = int2(floor(q.lid.xy / step_)) + int2(i);                    // the same places of the world every time, so a drip never jumps
    float2 h = hash22(float2(cell) + 0.5), p = (float2(cell) + 0.15 + 0.7 * h) * step_;
    if (any((p - q.lid.xy) * q.lid.z > 0.98) || any((p - q.lid.xy) * q.lid.z < 0.02)) return;
    float g = heightAt(p, q.map, hill, edge), z = lidAt(p, q, lid, roof);
    if (z < g + 1.9 || z > g + 9.5) return;
    float low = 1e3; float2 out = 0;
    for (int k = 0; k < 8; k++) {
        float a = float(k) * M_PI_F / 4;
        float2 d = float2(cos(a), sin(a));
        float s = lidAt(p + d * 0.09, q, lid, roof);
        if (s < -50) s = g;
        if (s < low) { low = s; out = d; }
    }
    if (z - low < 1.4) return;
    float in_ = lidAt(p - out * 0.45, q, lid, roof), fall = in_ > z - 3 && in_ < z + 3 ? clamp((in_ - z) / 0.45, -0.5, 1.5) : -0.6;
    bool marquee = canopy(p);
    // Water leans toward the low side, then gathers at the same few places along it.
    float busy = marquee ? 0.75 : fall > 0.08 ? 0.62 : fall > -0.05 ? 0.22 : 0.07;
    float pick = hash22(float2(cell) + 77.7).x;
    if (pick > busy) return;
    uint n = atomic_fetch_add_explicit(tally + 1, 5, memory_order_relaxed) / 5;
    if (n >= q.count.w) return;
    Rim e;
    e.at = float3(p, marquee ? 3.69 : z);
    e.floor = low;
    e.out = out;
    float s = hash22(float2(cell) + 191.3).y;
    e.rate = (marquee ? 1.5 + 17.0 * s * s * s : fall > 0.08 ? 1.2 + 11.0 * s * s * s : 0.35 + 1.6 * s) * mix(1.0, 0.5, q.step.y);
    e.seed = uint(cell.x * 7349 + cell.y * 9151) & 0xFFFFF;
    rims[n] = e;
}
vertex SparkOut dripVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device Rim *rims [[buffer(2)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]], texture2d_array<half> air [[texture(14)]]) {
    if (k / 5 >= q.count.w) return nothing();
    Rim e = rims[k / 5];
    uint m = k % 5;
    float3 at = float3(e.at) + float3(float2(e.out) * 0.012, 0);
    float dist = distance(q.eye.xyz, at);
    if (dist > 24) return nothing();
    float3 v = normalize(q.eye.xyz - at);
    float now = q.eye.w, ph = now * e.rate + hash1(e.seed), fade = exp(-dist * 0.03);
    if (m == 4) {                                                           // what hangs from the lip and swells until it lets go
        float s = fract(ph), rope = e.rate > 5 ? 0.012 * e.rate * (1.0 + 0.3 * sin(now * 31 + float(e.seed))) : 0.006 + 0.012 * s * s;     // a steady run hangs a thread, which breaks into drops
        return stroke(i, at - float3(0, 0, rope), float3(0, 0, -rope * 60) + q.go.xyz, e.rate > 5 ? 0.0016 : 0.0014 + 0.0008 * s, 1.0 / 60.0, f, q, rainLight(at, v, u, f, air) * 5.0 * fade);
    }
    float j = floor(ph) - float(m), t = now - (j - hash1(e.seed)) / e.rate;
    float2 s = hash22(float2(fmod(j, 997.0), float(e.seed & 1023))) - 0.5;
    float3 go = float3(float2(e.out) * 0.05 + q.gust.zw * 0.12, -9.81 * t);
    float3 p = at + float3(s * 0.03 * min(1.0, t * 3), 0) + float3(go.xy * t, -4.905 * t * t);
    if (p.z < e.floor) return nothing();
    return stroke(i, p, go, 0.0021 + 0.0010 * s.x, 1.0 / 60.0, f, q, rainLight(p, v, u, f, air) * 9.0 * fade);
}

// ---------------------------------------------------------------- water thrown by tyres and shoes
kernel void rainThrow(uint i [[thread_position_in_grid]], constant RainU &q [[buffer(0)]], device Bead *beads_ [[buffer(1)]], constant Thrower *who [[buffer(2)]],
                      texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d<uint> under_ [[texture(4)]], texture2d<half> water [[texture(5)]]) {
    uint slot = (q.more.x + i) % q.more.z;
    uint seed = q.count.y * 7919U + i * 31U;
    float3 h = hash3(seed), h2 = hash3(seed + 50021U);
    Thrower w = who[i];
    Bead b;
    b.born = -100; b.at = float3(0); b.go = float3(0); b.big = 0;
    float2 dir = normalize(w.go.xy + 1e-5), side = float2(dir.y, -dir.x);
    float s = length(w.go.xy), deep = poolAt(w.at.xy, q, hill, edge, under_, water), pool = smoothstep(-0.3, 0.6, deep);
    float back = h2.z * q.step.x;
    float3 at = w.at.xyz - float3(w.go.xy * back, 0);
    float a = 6.283 * h.y;
    if (w.go.w < 1.5) {                                                     // a shoe comes down
        if (h.z < 0.35 + 0.65 * pool) {
            b.go = float3(float2(cos(a), sin(a)) * (0.35 + 0.9 * h2.x) + w.go.xy * 0.35, (0.45 + 1.15 * h2.y * h2.y) * (0.6 + 0.7 * pool));
            b.at = at + float3(float2(cos(a), sin(a)) * 0.06, 0.004);
            b.big = 0.9 + 1.3 * h2.z * h2.z; b.born = q.eye.w - back;
        }
    } else if (h.z < 0.18 + 0.82 * pool) {
        float sgn = h.y < 0.5 ? -1.0 : 1.0, fast = min(s, 22.0);
        if (pool > 0.5 && h2.x < 0.72) {                                    // deep water leaves sideways in a sheet
            float fan = h2.y;
            b.go = float3(side * sgn * fast * (0.16 + 0.34 * fan) + dir * fast * (0.10 + 0.25 * h.z), fast * (0.07 + 0.17 * fan * (0.4 + 0.6 * h2.z)) + 0.3);
            b.at = at + float3(side * sgn * 0.10, 0.02);
            b.big = 1.0 + 1.5 * h2.z * h2.z;
        } else {                                                            // and the tread lifts the rest up behind
            float th = 0.25 + 1.0 * h2.y;
            b.go = float3(dir * fast * 0.45 * (1 - cos(th)) - dir * 0.4 + side * (h2.x - 0.5) * (0.8 + 0.05 * fast), fast * 0.33 * sin(th));
            b.at = at + float3(-dir * w.at.w * sin(th), w.at.w * (1 - cos(th)) + 0.01);
            b.big = 0.6 + 0.6 * h2.z;
        }
        b.born = q.eye.w - back;
    }
    beads_[slot] = b;
}
vertex SparkOut thrownVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device Bead *beads_ [[buffer(2)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]], texture2d<float> roof [[texture(2)]], depth2d<float> lid [[texture(3)]], texture2d_array<half> air [[texture(14)]]) {
    Bead b = beads_[k];
    float t = q.eye.w - b.born;
    if (t < 0 || t > 1.3) return nothing();
    const float drag = 1.4;
    float e = exp(-drag * t);
    float3 v0 = b.go, p = float3(b.at) + v0 * (1 - e) / drag + float3(0, 0, -4.905 * t * t * (1 - 0.3 * t));
    if (p.z < b.at[2] - 0.03 - (b.big < 0.65 ? 0.1 : 0.0)) return nothing();
    float3 go = v0 * e + float3(0, 0, -9.81 * t), v = normalize(q.eye.xyz - p);
    float dist = distance(q.eye.xyz, p);
    if (dist > 30) return nothing();
    float wide = (0.0007 + 0.0011 * hash1(k * 13 + 7)) * b.big, fade = exp(-dist * 0.03) * smoothstep(1.3, 0.7, t);
    if (q.step.z > 0.5 && dist < 3.5 && p.z < lidAt(p.xy, q, lid, roof) - 0.1) return nothing();      // not through the floor of the car you sit in
    float3 light = rainLight(p, v, u, f, air) * fade;
    if (dot(b.go, b.go) > 9) return stroke(i, p, go, wide, 1.0 / 110.0, f, q, light * 1.4 * (3.0 + 6.0 * hash1(k * 17 + 3)));
    SparkOut o = stroke(i, p, go, wide * 1.3, 1.0 / 160.0, f, q, 1.0);      // off a shoe it comes slowly enough to see the beads
    float seen = o.color.r;
    o.color = half3(light * (1.5 + 2.5 * hash1(k * 17 + 3)) * seen);
    o.more = float2(3, seen * fade);
    return o;
}

// ---------------------------------------------------------------- rain in the air
vertex SparkOut fallVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]],
                           texture2d<float> roof [[texture(2)]], depth2d<float> lid [[texture(3)]], texture2d_array<half> air [[texture(14)]], texture2d<half> noise [[texture(24)]]) {
    float3 h = hash3(k * 3 + 11), h2 = hash3(k * 3 + 5003);
    uint layer = k % 16;                                                    // 1 close by, 9 in the street, 6 down the road, each of those many drops at once
    float span = layer == 0 ? 5.0 : layer < 10 ? 22.0 : 70.0, tall = layer == 0 ? 5.0 : layer < 10 ? 14.0 : 24.0;
    float speed = 7.4 + 2.4 * h2.x;
    float2 home = q.eye.xy + q.ahead.xy * span * 0.43, xy = home + (fract((h.xy * span + q.gust.xy - home) / span) - 0.5) * span;
    float mid = q.eye.z + tall * 0.10, z = mid + (fract((h.z * tall - q.eye.w * speed - mid) / tall) - 0.5) * tall;
    float3 p = float3(xy, z), to = q.eye.xyz - p;
    // it comes in sheets that the wind drags down the street
    float sheet_ = float(noise.sample(around_, (xy - q.gust.xy * 1.7) * 0.019, level(0)).z);
    float thick = mix(smoothstep(0.30, 0.66, sheet_ + 0.10 * (h2.z - 0.5)), 0.6, q.step.y * 0.7);
    float3 blows = windAt(xy, f); float gale = smoothstep(3.0, 9.0, f.gust.z) * (1 - q.step.y);
    float veil = smoothstep(0.38, 0.70, gustNoise((xy - f.gust.xy) / float2(7.0, 19.0)));                                 // in a strong wind it comes in veils, one behind the other, with thin air between
    float some = mix(0.30 + 0.70 * thick, mix(0.10, 0.42, q.brew.x) + mix(0.90, 0.58, q.brew.x) * veil * (0.45 + 0.55 * blows.z), gale);
    if (h2.y > some * q.step.w) return nothing();
    float dist = length(to);
    if (dist < (q.step.z > 0.5 ? 1.0 : 0.45)) return nothing();
    if (p.z < lidAt(p.xy, q, lid, roof)) return nothing();
    float3 v = to / dist, go = float3(blows.xy * (0.8 + 0.4 * h2.x), -speed);
    if (q.step.z > 0.5 && dist < 4.0) {                                     // none of its stroke may cross into the car you sit in
        float3 tail = p - (go - q.go.xyz) / 42.0;
        for (int k = 1; k < 4; k++) { float3 a = mix(p, tail, float(k) / 3.0); if (a.z < lidAt(a.xy, q, lid, roof) + 0.04) return nothing(); }
        for (int k = 0; k < 4; k++) { float2 o = float2((k & 1) ? 0.16 : -0.16, (k & 2) ? 0.16 : -0.16); if (p.z < lidAt(p.xy + o, q, lid, roof) - 0.02) return nothing(); }
    }
    float many = layer == 0 ? 0.55 : layer < 10 ? 1.0 : 2.6;
    float fade = (layer == 0 ? smoothstep(0.45, 1.6, dist) : layer < 10 ? smoothstep(1.2, 4.0, dist) : smoothstep(7.0, 16.0, dist)) * exp(-dist * 0.022);
    float hard = max(f.more.y - 1, 0.0);                                     // a downpour: thicker strokes, and more light in them
    float3 c = rainLight(p, v, u, f, air) * many * fade * 4.4 * (1 + 1.3 * hard);
    return stroke(i, p, go, (0.0006 + 0.0006 * h2.x * h2.x) * (1 + 0.9 * hard) * (layer < 10 ? 1.0 : 1.9), layer == 0 ? 1.0 / 70.0 : 1.0 / 42.0, f, q, c * mix(1.0, 0.6, q.step.y));
}

// ---------------------------------------------------------------- spray, steam, spatter off the ground, breath
struct CloudOut { float4 position [[position]]; half3 color [[flat]]; float2 st; float3 world; float4 more [[flat]]; };
vertex CloudOut cloudVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], const device Cloud *b [[buffer(4)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]],
                            texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d_array<half> air [[texture(14)]]) {
    CloudOut o;
    Cloud c = b[k];
    int kind = int(c.how.w);
    float3 p = c.at.xyz;
    float ground = c.how.y;
    if (kind == 2) { ground = heightAt(p.xy, q.map, hill, edge); p.z += ground; }
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float3 v = q.eye.xyz - p;
    float dist = length(v);
    v /= dist;
    float a = kind == 2 ? 0.0 : c.how.z * 6.28 + c.at.w * 0.8;
    float2 r = float2(s.x * cos(a) - s.y * sin(a), s.x * sin(a) + s.y * cos(a));
    float3 w = p + (f.right.xyz * r.x * (kind == 2 ? 3.2 : 1.0) + (kind == 2 ? float3(0, 0, 1) : f.up.xyz) * r.y) * c.how.x;
    if (kind == 4) {                                                        // water thrown: drawn out along the way it flies
        float fast = length(c.go.xyz);
        float3 along = c.go.xyz / max(fast, 0.01), side = normalize(cross(along, v) + 1e-4);
        w = p + side * s.x * c.how.x + along * s.y * c.how.x * (1.0 + fast * 0.20);
    }
    o.position = f.viewProj * float4(w, 1);
    float near = kind == 4 ? smoothstep(2.0, 4.5, dist) : smoothstep(0.35, kind == 3 ? 0.7 : 2.2, dist);          // thrown water is long: close by, one end of it would be behind the lens
    if (o.position.w < 0.2 || near <= 0) o.position = float4(2, 2, 2, 1);
    o.st = s; o.world = w;
    o.more = float4(c.how.z, c.at.w, ground, float(kind));
    float3 light = rainLight(p, v, u, f, air) + 0.35 * airGlow(p, float3(0, 0, 1), u, air) + (kind == 0 ? 0.25 : 0.12) * airGlow(p, v, u, air);
    o.color = half3(light * c.go.w * near * exp(-dist * 0.018));
    return o;
}
fragment half4 cloudFragment(CloudOut in [[stage_in]], constant RainU &q [[buffer(10)]], texture2d<half> noise [[texture(24)]]) {
    float r2 = dot(in.st, in.st);
    if (r2 > 1) discard_fragment();
    bool low = in.more.w > 1.5 && in.more.w < 2.5;
    float2 uv = in.st * (low ? float2(0.42, 0.13) : in.more.w < 0.5 ? float2(0.27, 0.34) : float2(0.17)) + in.more.x * float2(7.3, 3.9);
    float t = q.eye.w;
    if (in.more.w > 3.5 && in.more.w < 4.5) {                               // ropes and drops, sharp where a cloud is soft
        float2 q2 = in.st * float2(0.30, 0.13) + in.more.x * float2(5.1, 8.7);
        float a = float(noise.sample(around_, q2).z), b = float(noise.sample(around_, q2 * float2(4.3, 3.9) + 0.3).z), d = float(noise.sample(around_, q2 * float2(13.0, 11.0) + 0.7).z);
        float edge = 1 - abs(in.st.x), rag = in.more.y;                     // the older, the more torn
        float sheet = smoothstep(0.46 + 0.16 * rag, 0.58 + 0.16 * rag, a * 0.36 + b * 0.36 + d * 0.28 + 0.14 * edge);
        float drops2 = smoothstep(0.58, 0.68, d * 0.75 + b * 0.25) * rag;
        float k = (sheet * (1 - 0.75 * rag) + drops2 * 1.9) * smoothstep(0.0, 0.45, edge) * smoothstep(1.0, 0.45, abs(in.st.y)) * smoothstep(0.0, 0.10, in.world.z - in.more.z);
        return half4(in.color * half(k), 0);
    }
    float n = float(noise.sample(around_, uv + float2(0.02 * t, -0.05 * t * (low ? 1.0 : 1.6))).z), m = float(noise.sample(around_, uv * 2.3 + float2(-0.03 * t, -0.07 * t) + n * 0.12).z);
    float body = (1 - r2) * (1 - r2);
    float k = body * smoothstep(0.30, 0.74, n * 0.62 + m * 0.38 + 0.22 * body);
    k *= smoothstep(0.0, low ? 0.34 : 0.22, in.world.z - in.more.z);        // fades out before it meets the ground, or it ends in a line
    if (low) k *= 1.6 * exp(-(in.world.z - in.more.z) * 3.5);
    return half4(in.color * half(k), 0);
}

// ---------------------------------------------------------------- what the road shows of all this
struct Water { float eaves; float stir; float2 slope; float lift; float froth; float gutter; };
/// Noise carried along by the current: two copies, one fading in while the other starts again.
static float3 running(float2 p, float2 go, float t, float size, texture2d<half> noise) {
    float a = fract(t * 0.9), b = fract(t * 0.9 + 0.5), k = abs(1 - 2 * a);
    float3 x = float3(noise.sample(tiled, (p - go * (a - 0.5) / 0.9) / size).rgb), y = float3(noise.sample(tiled, (p - go * (b - 0.5) / 0.9) / size + 0.37).rgb);
    return mix(x, y, k);
}
static void washed(thread Water &w, float2 p, float t, constant RainU &q, texture2d<half> noise);                 // Surf.metal
static Water waterAt(float2 p, float3 ng, float dist, bool road, constant RainU &q, texture2d<half> pond, texture2d<half> near, texture2d<half> far, texture2d<float> edge, texture2d<half> noise, float flow = 1) {      // flow: how much water there is on the streets, 1 the story's rain
    Water w = {};
    float swollen = max(flow - 1, 0.0);
    float t = q.eye.w;
    // rings of single drops: a fine picture close by, a wide one further off, and beyond that the wide one again, turned
    float2 a = (p - q.near.xy) * q.near.z, b = (p - q.far.xy) * q.far.z;
    float ka = smoothstep(0.5, 0.44, max(abs(a.x - 0.5), abs(a.y - 0.5))), kb = smoothstep(0.5, 0.45, max(abs(b.x - 0.5), abs(b.y - 0.5)));
    float2 c = float2(b.y, -b.x) * 1.31 + 0.2;
    float2 r1 = float2(near.sample(tiled, a).rg), r2 = float2(far.sample(tiled, b).rg), r3 = float2(far.sample(tiled, c).rg);
    w.slope = mix(mix(float2(-r3.y, r3.x), r2, max(kb, 0.35)), r1, ka);
    w.eaves = 0;
    if (abs(p.x) < 6 && p.y < 0 && p.y > -5) {                              // the line the marquee's own drips have worn along the pavement
        float2 c = float2(max(abs(p.x) - 3.80, 0.0), max(-2.51 - p.y, 0.0));
        float off = length(c) - 1.33 + 0.05 * sin(p.x * 3.1) + 0.03 * sin(p.x * 7.7 + 1);
        w.eaves = exp(-off * off * 55.0);
    }
    // the live sheet
    float2 m = (q.pond.xy * q.pond.z - p) * q.pond.w;
    float live = smoothstep(0.5, 0.44, max(abs(m.x), abs(m.y)));
    if (live > 0) {
        float4 s = float4(pond.sample(around_, p * q.pond.w, level(0)));
        w.stir = length(s.xy) * live; w.slope += s.xy * live * 3.4; w.lift = s.z * live; w.froth = s.w * live;
    }
    // a breath of wind over all of it
    float3 breeze = float3(q.gust.zw, 0);
    w.slope += float2(noise.sample(tiled, p / 3.1 - q.gust.xy * 0.05).rg) * (0.006 + 0.0045 * length(breeze.xy));
    if (length(breeze.xy) > 2.5) w.slope += float2(noise.sample(tiled, p / 0.9 - q.gust.xy * 0.16).rg) * min(0.0035 * (length(breeze.xy) - 2.5), 0.03);
    float steep = length(ng.xy);
    if (steep > 0.02) {                                                     // a hill: the whole road runs
        float2 down = ng.xy / steep;
        float3 n = running(p, down * (0.5 + 4.0 * steep), t, 0.62, noise), n2 = running(p, down * (0.8 + 6.0 * steep), t * 1.13 + 0.3, 2.3, noise);
        float k = smoothstep(0.02, 0.07, steep) * smoothstep(0.35, 0.95, flow) * (1 + 1.2 * swollen), front = smoothstep(0.50, 0.62, n2.z);
        w.slope += k * (n.xy * 0.16 + n2.xy * 0.10 - down * front * 0.05);
        w.lift += k * (0.010 * (n2.z - 0.45) + 0.006 * (n.z - 0.45));
    }
    if (road && dist < 45) {
        float kerbside = edgeAt(p, q.map, edge), g = gutterAt(kerbside) * smoothstep(0.2, 0.9, flow), river = 0, side = 0;
        if (swollen > 0.02) g = max(g, saturate(swollen * 2.2) * 1.7 * smoothstep(-0.7 - 2.4 * swollen, -0.2, kerbside) * step(kerbside, 0.03));      // a downpour: the drains cannot take it, and it comes out into the road
        for (int j = 0; j < 2; j++) if (q.burst[j].w > 0) {
            float r = distance(p, q.burst[j].xy);                            // it runs off along the kerb, and its front is seen going
            if (r < 26) { river = max(river, q.burst[j].w * smoothstep(1.0, 0.0, (r - min(q.burst[j].z * 1.6, 17.0)) / 3.0 + 0.5)); side = j; }
        }
        if (g > 0.01) {
            float2 dx = float2(edgeAt(p + float2(0.3, 0), q.map, edge) - edgeAt(p - float2(0.3, 0), q.map, edge), edgeAt(p + float2(0, 0.3), q.map, edge) - edgeAt(p - float2(0, 0.3), q.map, edge));
            float2 along = normalize(float2(dx.y, -dx.x) + 1e-5);
            float way = clamp(dot(along, ng.xy) * 60.0 + 0.9, -1.6, 1.6);   // downhill; on the flat, toward the next drain
            if (river > 0) { float s = dot(along, p - q.burst[int(side)].xy) * sign(way); river *= smoothstep(-2.6, -1.0, s); way *= 1.0 + 2.2 * river; }
            float3 n = running(p, along * way * (0.42 + 0.5 * swollen), t, 0.42, noise), n2 = running(p, along * way * 0.55, t * 1.21, 1.2, noise);
            float k = saturate(g);
            w.slope += k * (n.xy * 0.15 + n2.xy * 0.09) * (1.0 + 1.3 * river + 0.9 * swollen);
            w.froth += k * swollen * 0.35 * smoothstep(0.60, 0.80, n2.z);
            w.lift += k * (0.010 * (n2.z - 0.5) + 0.016 * river);
            w.froth += k * river * 0.7 * smoothstep(0.52, 0.72, n2.z);
            w.gutter = g;
        }
    }
    for (int j = 0; j < 2; j++) if (q.burst[j].w > 0 && dist < 45) {        // round the hole it stands and boils, and spreads
        float2 d = p - q.burst[j].xy; float r = length(d), wide = min(1.0 + q.burst[j].z * 0.5, 3.4);
        if (r > wide + 1.2) continue;
        float3 n = running(p, d / max(r, 0.05) * 0.9, t * 1.3, 0.55, noise);
        float k = q.burst[j].w * smoothstep(1.2, -0.6, r - wide + (n.z - 0.5) * 1.4);
        w.slope += k * n.xy * 0.45 * exp(-r * 0.35); w.lift += k * (0.030 + 0.012 * (n.z - 0.5)); w.froth += k * 0.8 * exp(-r * 1.1) * smoothstep(0.35, 0.7, n.z);
    }
    if (q.brew.y > 0 && dist < 45) washed(w, p, t, q, noise);
    return w;
}
#include "Splash.h"
#endif
