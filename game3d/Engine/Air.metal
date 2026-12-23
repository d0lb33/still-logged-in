#include "Air.h"

// Fills the grid of wet air. First what each cell holds and how it is lit, mixed with the last pictures; then the sum along each ray.
struct AirLamp { float4 at, way; uint4 more; };                             // xyz, strength; where a tall one points, 1 = tall; which look round, which boxes
struct AirBox { float4 x, y, z; float4 half_; };                            // rows of the way into its own space; half its size
struct AirBeam { float4 at, way; };                                         // somebody else's headlamps: xyz, strength; the way they shine
struct AirU {
    float4x4 was;                                                           // the lens of the last picture
    float4 grid;                                                            // cells across, up, deep; how much of the last pictures is kept
    float4 jitter;                                                          // where in a cell to look this time; seconds
    float4 thick;                                                           // haze per metre, how high it reaches, ground mist per metre, how high that stands
    float4 how;                                                             // how strongly beams show, light from everywhere, dust indoors, clouds in it
    float4 ambient, room;                                                   // colour of the haze out here and indoors; w: thickness indoors
    float4 roomLo, roomHi;                                                  // the rooms; w of lo: 1 = there is one, of hi: 1 = there is a city
    float4 map, air;                                                        // where the ground's map and the street's light start, 1 / their size
    float4 cabin[3], cabinHalf;                                             // our own car; w: 1 = there is one
    float4 drift;                                                           // how far the wind has carried the clouds of it
    float4 sign;                                                            // the marquee: bulbs, red letters; ground under the lens
    uint4 count;                                                            // lamps, boxes, beams, picture number
    AirLamp lamp[12];
    AirBox box[16];
    AirBeam beam[6];
};
constexpr sampler tile3(filter::linear, address::repeat);

static float phase(float c) { return 0.62 + 1.5 * pow(saturate(c), 5.0) + 0.35 * saturate(-c); }     // drops throw most of the light on, some back
static bool blocked(float3 p, float3 to, constant AirBox &b) {              // does the box stand between p and p + to?
    float3 o = float3(dot(b.x, float4(p, 1)), dot(b.y, float4(p, 1)), dot(b.z, float4(p, 1))), d = float3(dot(b.x.xyz, to), dot(b.y.xyz, to), dot(b.z.xyz, to));
    float3 i = 1 / (d + select(float3(-1e-5), float3(1e-5), d > 0)), a = (-b.half_.xyz - o) * i, e = (b.half_.xyz - o) * i, lo = min(a, e), hi = max(a, e);
    float in_ = max(max3(lo.x, lo.y, lo.z), 0.0), out = min(min3(hi.x, hi.y, hi.z), 1.0);
    return in_ < out;
}
static float lampSeen(float3 l, uint slot, depthcube_array<float> seen) {    // the same measure as Dark.h: 7 cm to 26 m
    constexpr sampler near(filter::linear, compare_func::less_equal);
    float r = length(l), big = max3(abs(l.x), abs(l.y), abs(l.z)) - 0.06 - max(0.010, 1.3 / float(seen.get_width())) * r;
    return seen.sample_compare(near, -l, slot, 26.0 * (big - 0.07) / (big * 25.93), level(0));
}

kernel void airFill(uint3 i [[thread_position_in_grid]], constant AirU &a [[buffer(0)]], constant Frame &f [[buffer(1)]],
                    texture3d<float, access::write> out [[texture(0)]], texture3d<float> past [[texture(1)]], texture3d<float> noise [[texture(2)]], depth2d<float> shadow [[texture(3)]],
                    depthcube_array<float> seen [[texture(4)]], texture2d<float> hill [[texture(5)]], texture2d_array<float> air [[texture(6)]]) {
    float3 cell = float3(i);
    float4 old = -1;                                                         // what the last pictures held where this cell is now
    if (a.grid.w > 0) {
        float3 m = (cell + 0.5) / a.grid.xyz;
        float2 md = float2(m.x * 2 - 1, 1 - m.y * 2);
        float3 w = f.eye.xyz + (f.fwd.xyz + f.right.xyz * (md.x / f.right.w) + f.up.xyz * (md.y / f.ahead.w)) * (f.wet.y * exp(m.z / f.wet.z));
        float4 h = a.was * float4(w, 1);
        float3 o = float3(h.xy / max(h.w, 1e-3) * float2(0.5, -0.5) + 0.5, log(max(h.w, f.wet.y) / f.wet.y) * f.wet.z);
        if (h.w > f.wet.y && all(o > 0) && all(o < 1)) old = past.sample(smooth, clamp(o, 0.5 / a.grid.xyz, 1 - 0.5 / a.grid.xyz) * f.cells.xyz, level(0));
        if (old.a >= 0 && a.sign.w > 0.5 && ((i.z + a.count.w) & 1)) { out.write(old, i); return; }      // every second layer rests; the next picture is its turn
    }
    float dither = fract(52.9829189 * fract(dot(float2(i.xy), float2(0.06711056, 0.00583715))) + a.jitter.z);
    float3 k = (cell + float3(a.jitter.xy, dither)) / a.grid.xyz;
    float ln = 1 / f.wet.z, deep = f.wet.y * exp(k.z * ln);
    float2 ndc = float2(k.x * 2 - 1, 1 - k.y * 2);
    float3 ray = f.fwd.xyz + f.right.xyz * (ndc.x / f.right.w) + f.up.xyz * (ndc.y / f.ahead.w), p = f.eye.xyz + ray * deep, v = normalize(ray);
    bool city = a.roomHi.w > 0.5;
    if (f.fwd.w > -50 && p.z < f.fwd.w) { p.z = 2 * f.fwd.w - p.z; v.z = -v.z; }      // under the wet road lies the street once more, upside down

    // how much of it is here
    float ground = 0, thick, inside = 0;
    float3 base = a.ambient.rgb;
    if (a.roomLo.w > 0.5) { float3 e = min(p - a.roomLo.xyz, a.roomHi.xyz - p); inside = city ? step(0.0, min3(e.x, e.y, e.z)) : 1.0; }
    float3 q = p - a.drift.xyz;
    float n = noise.sample(tile3, q / float3(31, 31, 13), level(0)).r, n2 = noise.sample(tile3, q / float3(9.3, 9.3, 4.1) + 0.37, level(0)).r;
    float lump = mix(1.0, smoothstep(0.18, 0.82, n * 0.65 + n2 * 0.35) * 2.0, a.how.w);
    if (city) ground = hill.sample(smooth, (p.xy - a.map.xy) * a.map.zw, level(0)).r;
    float up = max(p.z - ground, 0.0);
    thick = a.thick.x * exp(-up / a.thick.y) * lump + a.thick.z * exp(-up * up / (a.thick.w * a.thick.w)) * smoothstep(0.35, 0.75, n * 0.55 + n2 * 0.45);
    thick = mix(thick, a.room.w * (0.7 + 0.6 * n2), inside);
    base = mix(base, a.room.rgb, inside);
    if (a.cabinHalf.w > 0.5) {                                              // dry inside our own car
        float3 o = float3(dot(a.cabin[0], float4(p, 1)), dot(a.cabin[1], float4(p, 1)), dot(a.cabin[2], float4(p, 1)));
        if (all(abs(o) < a.cabinHalf.xyz)) thick = 0;
    }

    // what falls on it. A light's number is what a white wall would show of it, as in the baked sheets; the air of a metre shows a quarter of that for each of its share
    float3 lit = 0;
    if (inside < 0.5 && city) {
        for (uint j = 0; j < a.count.x; j++) {
            constant AirLamp &L = a.lamp[j];
            float3 l = L.at.xyz - p;
            float r2 = dot(l, l);
            if (r2 > 676 || L.at.w <= 0) continue;
            float3 u = l * rsqrt(r2);
            float e = L.at.w * smoothstep(676.0, 300.0, r2) / (r2 + 0.12) * exp(-sqrt(r2) * (L.way.w > 0.5 ? 0.06 : 0.16));       // the air between lamp and cell takes its share; more than real, so that a halo stays round its lamp
            if (L.way.w > 0.5) { float c = saturate((dot(-u, L.way.xyz) - 0.2588) / (0.7412 * 0.8)); e *= c * c * (3 - 2 * c); }
            if (e < 1e-5) continue;
            e *= lampSeen(l, L.more.x, seen);
            for (uint m = L.more.y; m && e > 0; m &= m - 1) if (blocked(p, l, a.box[ctz(m)])) e = 0;
            lit += (L.way.w > 0.5 ? float3(590, 285, 92) : float3(80, 25.5, 1.8)) * e * phase(dot(v, u));
        }
        for (uint j = 0; j < a.count.z; j++) {                              // other people's headlamps: wide, low, cut off above
            float3 d = p - a.beam[j].at.xyz;
            float s = dot(d, a.beam[j].way.xyz);
            if (s < 0.05 || s > 45) continue;
            float3 off = (d - a.beam[j].way.xyz * s) / s;
            float x2 = dot(off.xy, off.xy);
            lit += TORCH * a.beam[j].at.w * exp(-x2 * 14.0) * smoothstep(0.050, -0.015, off.z) * exp(-off.z * off.z * 60.0) / (s * s + 2.5) * phase(dot(v, -a.beam[j].way.xyz));
        }
        if (dot(p.xy, p.xy) < 1600) {                                       // the marquee's bulbs, and the red of its sign
            float2 o = max(abs(p.xy - float2(0, -1.9)) - float2(4.6, 1.8), 0.0);
            float3 s = max(abs(p - float3(0, -3.5, 6.0)) - float3(4.4, 0.1, 1.2), 0.0);
            lit += float3(1.0, 0.402, 0.105) * 16.0 * a.sign.x * (p.z < 3.7 ? 1.0 : 0.05) / (1.0 + 1.1 * dot(o, o)) + float3(1.0, 0.03, 0.018) * 26.0 * a.sign.y / (1.0 + 1.6 * dot(s, s)) * smoothstep(-0.2, -3.0, p.y);
        }
        float2 uv = (p.xy - a.air.xy) * a.air.zw;                           // and what the whole street throws about
        float h = saturate((up - 0.7) / 1.9), high = exp(-max(up - 4.0, 0.0) * 0.16);
        float3 all_ = 0;
        for (int s = 0; s < 6; s++) all_ += mix(air.sample(smooth, uv, s, level(0)).rgb, air.sample(smooth, uv, 6 + s, level(0)).rgb, h);
        lit += all_ / 6 * a.how.y * high * float3(1.0, 0.84, 0.68);
    }
    float3 l = 0;
    float torch = torchLight(p, f, shadow, l);
    if (torch > 0) lit += TORCH * torch * phase(dot(v, l)) * (inside > 0.5 ? a.how.z : 1.0);
    float3 c = base * thick + lit * thick * 0.25 * a.how.x;
    float4 now = float4(c, thick);

    if (old.a >= 0) now = mix(now, old, a.grid.w);
    out.write(now, i);
}

kernel void airSum(uint2 i [[thread_position_in_grid]], constant AirU &a [[buffer(0)]], constant Frame &f [[buffer(1)]], texture3d<float> in [[texture(0)]], texture3d<float, access::write> out [[texture(1)]]) {
    float2 ndc = float2((i.x + 0.5) / a.grid.x * 2 - 1, 1 - (i.y + 0.5) / a.grid.y * 2);
    float3 ray = f.fwd.xyz + f.right.xyz * (ndc.x / f.right.w) + f.up.xyz * (ndc.y / f.ahead.w);
    float slant = length(ray);
    float ln = 1 / f.wet.z, near = 0, left = 1;
    float3 sum = 0;
    int n = int(a.grid.z);
    for (int k = 0; k < n; k++) {
        float far = f.wet.y * exp(float(k + 1) / a.grid.z * ln), long_ = (far - near) * slant;
        float4 s = in.read(uint3(i, k));
        if (f.bolt.w > 0) {                                                 // lightning comes in only here: in the store itself it would hang in the air after it is over
            float mid = 0.5 * (near + far), inside = 0;
            if (a.roomLo.w > 0.5) { float3 p = f.eye.xyz + ray * mid, e = min(p - a.roomLo.xyz, a.roomHi.xyz - p); inside = a.roomHi.w > 0.5 ? step(0.0, min3(e.x, e.y, e.z)) : 1.0; }
            s.rgb += BOLT * f.bolt.w * s.a * 0.035 * smoothstep(2.0, 40.0, mid) * (1 - inside);
        }
        float keep = exp(-s.a * long_);
        sum += left * s.rgb * (s.a > 1e-6 ? (1 - keep) / s.a : long_);
        left *= keep;
        near = far;
        out.write(float4(sum, left), uint3(i, k));
    }
}
