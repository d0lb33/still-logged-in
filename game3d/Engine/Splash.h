// Water that a shoe throws up: a sheet that leaves the sole all round, runs out in fingers, tears and falls back as drops. Included at the end of Rain.metal.
struct Fall { float4 at, way, go; };                                       // xyz, when; the shoe's direction, how hard, seed; how the shoe moves, half its length, half its width

/// How deep the water is where a shoe came down, as the road draws it. Below 0 there is none.
kernel void splashFeel(uint i [[thread_position_in_grid]], constant RainU &q [[buffer(0)]], constant Fall *falls [[buffer(1)]], device float *deep [[buffer(2)]], constant uint &fresh [[buffer(3)]],
                       texture2d<float> hill [[texture(0)]], texture2d<float> edge [[texture(1)]], texture2d<uint> under_ [[texture(4)]], texture2d<half> water [[texture(5)]]) {
    if (!(fresh >> i & 1)) return;
    Fall w = falls[i];
    float d = 0;
    for (int k = -1; k <= 1; k++) d += poolAt(w.at.xy + w.way.xy * w.go.z * 0.7 * float(k), q, hill, edge, under_, water) / 3.0;
    deep[i] = d;
}

static float finger(float a, float seed) { float w = 0.5 + 0.28 * sin(a + seed * 40) + 0.22 * sin(3 * a + seed * 77); return w * (0.55 + 0.22 * sin(9 * a + seed * 91 + 1.3 * sin(4 * a)) + 0.18 * sin(23 * a + seed * 17 + sin(7 * a)) + 0.14 * sin(41 * a + seed * 55)) * 1.5; }
/// How the water leaves the sole at an angle a round it.
static float3 thrown(float a, float deep, constant Fall &w) {
    float f = finger(a, w.way.w), pool = smoothstep(0.1, 1.5, deep);
    float2 fore = w.way.xy, side = float2(fore.y, -fore.x), out = normalize(side * cos(a) + fore * sin(a) * 0.75);
    float fast = (0.55 + 0.75 * pool) * sqrt(w.way.z) * (0.60 + 0.80 * f), lift = mix(0.62, 1.10, f) * (0.7 + 0.3 * pool);
    return float3(out * fast * cos(lift) + w.go.xy * 0.18, fast * sin(lift));
}
static float3 sole(float a, constant Fall &w) {
    float2 fore = w.way.xy, side = float2(fore.y, -fore.x);
    return float3(w.at.xy + side * cos(a) * w.go.w + fore * sin(a) * w.go.z, w.at.z + 0.002);
}
/// A place on the sheet: s = 0 is its edge, which left first; what follows is slower.
static float3 sheetAt(float a, float s, float t, float deep, constant Fall &w) {
    float T = max(t - s * 0.075, 0.0);
    float3 v = thrown(a, deep, w) * (1 - 0.62 * s), p = sole(a, w) + v * T;
    p.z -= 4.905 * T * T;
    p.z = max(p.z, w.at.z - 0.004);
    return p;
}
struct SheetOut { float4 position [[position]]; float3 world; float3 normal; float3 light; float3 sky; float3 at; float2 thin [[flat]]; };       // round, along, age
vertex SheetOut crownVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant Fall *falls [[buffer(2)]], const device float *deep_ [[buffer(3)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]],
                             texture2d_array<half> air [[texture(14)]]) {
    const uint A = 144, S = 6;
    constant Fall &w = falls[k];
    float deep = deep_[k], t = q.eye.w - w.at.w;
    SheetOut o; o.position = float4(2, 2, 2, 1); o.world = 0; o.normal = float3(0, 0, 1); o.light = 0; o.sky = 0; o.at = 0; o.thin = 0;
    if (deep < 0.12 || t < 0 || t > 0.42) return o;
    uint cell = i / 6, c = i % 6, x = cell % A + (c == 1 || c == 2 || c == 4 ? 1 : 0), y = cell / A + (c == 2 || c == 4 || c == 5 ? 1 : 0);
    float a = 6.2831853 * float(x) / float(A), s = float(y) / float(S);
    float3 p = sheetAt(a, s, t, deep, w), pa = sheetAt(a + 0.03, s, t, deep, w) - sheetAt(a - 0.03, s, t, deep, w), ps = sheetAt(a, s - 0.05, t, deep, w) - sheetAt(a, s + 0.05, t, deep, w);
    float3 n = cross(pa, ps); n = dot(n, n) > 1e-14 ? normalize(n) : float3(0, 0, 1);
    float3 v = normalize(q.eye.xyz - p); if (dot(n, v) < 0) n = -n;
    o.position = f.viewProj * float4(p, 1); o.world = p; o.normal = n; o.at = float3(a, s, t);
    o.light = rainLight(p, v, u, f, air); o.sky = airGlow(p, reflect(-v, n), u, air);
    o.thin = float2(smoothstep(0.12, 0.8, deep), w.way.w);
    return o;
}
fragment half4 crownFragment(SheetOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant RainU &q [[buffer(10)]], texture2d<half> mirror [[texture(10)]], texture2d<half> noise [[texture(24)]]) {
    float a = in.at.x, s = in.at.y, t = in.at.z;
    float k = 0.9549297;                                                    // the picture repeats six times round
    float3 r1 = float3(noise.sample(around_, float2(a * k + in.thin.y * 7, s * 0.22 - t * 0.8)).rgb), r2 = float3(noise.sample(around_, float2(a * k * 4 + in.thin.y * 3, s * 0.35 + t * 0.7)).rgb), r3 = float3(noise.sample(around_, float2(a * k * 2 + 0.3, s * 1.6 - t)).rgb); float2 n = r1.xy, n2 = r2.xy;
    float tear = 0.40 * r1.z + 0.42 * r2.z + 0.30 * r3.z, gone = smoothstep(-0.03, 0.24, t) * (1.02 - 0.42 * s);               // it tears from the edge inward, into threads that run outward
    float whole = smoothstep(gone - 0.01, gone + 0.05, tear);
    if (whole < 0.02) discard_fragment();
    float hem = smoothstep(gone + 0.055, gone + 0.01, tear) * smoothstep(0.02, 0.06, t) + 0.45 * smoothstep(0.06, 0.0, s);        // where a sheet ends the water gathers in a thick thread
    float3 m = normalize(in.normal + 0.55 * float3(n2 + n, 0)); float glint = pow(saturate(r2.z * 0.8 + r3.z * 0.55), 12.0);
    // clear water bends the street that lies behind and before it: the live mirror, pushed aside by every wave of the sheet
    float3 v = normalize(q.eye.xyz - in.world); float edge_ = pow(1 - abs(dot(m, v)), 3.0);
    float2 at = in.position.xy / f.size.xy + (m.xy * float2(0.16, 0.10) + n2 * 0.05);
    float3 street = min(float3(mirror.sample(smooth, at, level(1.5)).rgb), 4.0);
    float3 c = in.light * (0.010 + 0.65 * hem + 1.6 * glint) + in.sky * (0.012 + 0.10 * hem) + street * (0.03 + 0.40 * edge_ + 0.10 * hem);
    float hide = (0.03 + 0.12 * hem + 0.10 * edge_) * whole * in.thin.x * smoothstep(0.42, 0.30, t);
    return half4(half3(c * whole * smoothstep(1.0, 0.55, s) * in.thin.x * smoothstep(0.42, 0.30, t)), half(hide));
}
/// The drops the sheet lets go, each its own size and moment.
vertex SparkOut crownBead(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant Fall *falls [[buffer(2)]], const device float *deep_ [[buffer(3)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]], constant uint &each [[buffer(4)]],
                           texture2d_array<half> air [[texture(14)]]) {
    uint who = k / each, j = k % each;
    constant Fall &w = falls[who];
    float deep = deep_[who], t = q.eye.w - w.at.w;
    if (deep < 0.12 || t < 0 || t > 0.75) return nothing();
    float3 h = hash3(j * 71 + uint(w.way.w * 65535.0)), h2 = hash3(j * 71 + uint(w.way.w * 65535.0) + 9001);
    if (h2.z > 0.35 + 0.65 * smoothstep(0.12, 1.2, deep)) return nothing();
    float a = 6.2831853 * h.x, late = 0.05 * h.y * h.y, T = t - late;
    if (T < 0) return nothing();
    float3 v0 = thrown(a, deep, w) * (0.85 + 0.75 * h.z * h.z); v0.z *= 0.9 + 0.6 * h2.x;
    float3 p = sole(a, w) + v0 * T; p.z -= 4.905 * T * T;
    if (p.z < w.at.z) return nothing();
    float3 go = v0 - float3(0, 0, 9.81 * T), v = normalize(q.eye.xyz - p);
    float big = 0.0008 + 0.0022 * h2.y * h2.y * h2.y;
    float3 light = rainLight(p, v, u, f, air);
    SparkOut o = stroke(i, p, go, big, 1.0 / 160.0, f, q, 1.0);
    float seen = o.color.r;
    o.color = half3(light * (2.6 + 4.0 * h2.x) * seen); o.more = float2(3, seen);
    return o;
}
