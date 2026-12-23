// A wave against a wall: one standing sheet of water that goes up unevenly, tears, and falls in drops of every size.
// Part of City.metal, after Rain.metal. Compiled by itself it is empty.
#ifdef IN_CITY

/// What was thrown up at one place of the wall, `u` metres along it from the middle of the wave.
struct Jet { float3 at, out, side; float v0, delay, lasts, hard, wide, age, seed; };
static Jet jetAt(uint k, float u, constant RainU &q) {
    Jet j;
    float4 a = q.wave[k], b = q.wall[k];
    j.out = float3(b.xy, 0); j.side = float3(b.y, -b.x, 0); j.hard = a.w; j.wide = b.z; j.age = q.eye.w - a.z; j.seed = fract(a.z * 7.31) * 97.0;
    j.at = float3(a.xy, b.w) + j.side * u;
    float env = smoothstep(1.0, 0.25, abs(u) / b.z);
    float lobes = gustNoise(float2(u * 0.42 + j.seed, 3.5)), fine = gustNoise(float2(u * 1.9 - j.seed, 9.5)), tips = gustNoise(float2(u * 3.1 + j.seed, 17.5));
    j.v0 = (1.9 + 6.9 * a.w) * pow(env, 0.35) * sqrt(0.30 + 0.62 * lobes + 0.30 * fine + 0.16 * tips);
    j.delay = abs(u + 0.8 * (lobes - 0.5)) * 0.075 + 0.10 * fine;             // it breaks in the middle first and runs along the wall
    j.lasts = 0.26 + 0.42 * a.w * lobes;
    return j;
}
/// Speed of the water that left the wall `e` seconds after the first of it: the first is the fastest.
static float jetSpeed(Jet j, float e) { return j.v0 * (1 - 0.72 * saturate(e / j.lasts)); }
static float3 foamLight(float3 p, float3 v, constant CityU &u, constant Frame &f, texture2d_array<half> air) {
    return rainLight(p, v, u, f, air) * 0.55 + 0.30 * airGlow(p, v, u, air) + 0.30 * airGlow(p, float3(0, 0, 1), u, air) + float3(0.60, 0.74, 1.0) * f.sky.z * 0.02 + BOLT * f.bolt.w * 0.20;
}

struct SurfOut { float4 position [[position]]; float3 light; float2 at; float2 flown; float edge; float up; };
constant uint SURF_U = 128, SURF_V = 20;
vertex SurfOut surfVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]], texture2d_array<half> air [[texture(14)]]) {
    SurfOut o; o.position = float4(2, 2, 2, 1); o.light = 0; o.at = 0; o.flown = 0; o.edge = 0; o.up = 0;
    uint cell = i / 6, c = i % 6;
    float x = float(cell % SURF_U + uint(c == 1 || c == 2 || c == 4)) / float(SURF_U), y = float(cell / SURF_U + uint(c == 2 || c == 4 || c == 5)) / float(SURF_V);
    float along = (x * 2 - 1) * q.wall[k].z;
    Jet j = jetAt(k, along, q);
    float s = j.age - j.delay;
    if (j.age > 2.4 || j.hard <= 0) return o;
    s = max(s, 0.0);
    float e = y * min(s, j.lasts), t = s - e, v0 = jetSpeed(j, e);
    float bulge = gustNoise(float2(along * 0.8 + j.seed, v0 * e * 0.7 + 2.0)) - 0.5;
    float3 blow = float3(q.gust.zw, 0);
    float z = v0 * t - 4.9 * t * t;
    float3 p = j.at + float3(0, 0, -0.75 + z) + j.out * (0.16 + 0.45 * bulge * min(t * 2.0, 1.0) - 0.55 * t) + j.side * 0.80 * (gustNoise(float2(along * 1.3, e * 9.0 + j.seed)) - 0.5) * t + blow * t * t * 0.13;
    o.position = f.viewProj * float4(p, 1);
    o.light = foamLight(p, normalize(q.eye.xyz - p), u, f, air);
    o.at = float2(along + 0.5 * bulge, v0 * e * 1.6 + j.seed * 1.7);           // the water carries its pattern with it
    o.flown = float2(t, y);
    o.edge = smoothstep(1.0, 0.72, abs(x * 2 - 1)) * smoothstep(0.0, 0.05, s) * smoothstep(1.3, 3.0, distance(p, q.eye.xyz));
    o.up = z - 0.75;
    return o;
}
fragment half4 surfFragment(SurfOut in [[stage_in]], texture2d<half> noise [[texture(24)]]) {
    float t = in.flown.x;
    float2 p = in.at; p.x += 0.22 * (float(noise.sample(around_, p * float2(0.11, 0.07)).z) - 0.5);
    // ropes one behind the other, each finer than the last; upright, because the water is drawn out as it climbs
    float3 a = float3(noise.sample(around_, p * float2(0.17, 0.085)).rgb), b = float3(noise.sample(around_, p * float2(0.47, 0.26) + 0.31).rgb), c = float3(noise.sample(around_, p * float2(1.35, 0.86) + 0.67).rgb);
    float d = float(noise.sample(around_, p * float2(4.1, 2.9) + 0.13).z);
    float thick = a.z * 0.34 + b.z * 0.28 + c.z * 0.22 + d * 0.16;
    float torn = mix(0.30, 0.62, smoothstep(0.10, 1.05, t)) + 0.09 * smoothstep(0.35, 0.0, in.flown.y);      // it opens from the top, and the longer it flies the less holds together
    float k = smoothstep(torn, torn + 0.045, thick) * in.edge * smoothstep(-0.75, -0.35, in.up);
    if (k < 0.004) discard_fragment();
    float relief = saturate(0.30 + 2.6 * (thick - torn) + 0.9 * (d - 0.45) + 0.5 * (b.x + c.x * 0.8));          // thick white in the ropes, thin and dark where it parts
    float cover = k * mix(0.40, 0.92, saturate((thick - torn) * 6));
    return half4(half3(in.light * cover * relief), half(cover * 0.80));
}

/// The drops that come out of it. Large ones fly on in an arc, small ones have the wind's speed at once.
vertex SparkOut dropletVertex(uint i [[vertex_id]], uint n [[instance_id]], constant Frame &f [[buffer(1)]], constant uint &each [[buffer(2)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]], texture2d_array<half> air [[texture(14)]]) {
    uint k = n / each, id = n % each;
    float4 w = q.wave[k];
    float age = q.eye.w - w.z;
    if (w.w <= 0 || age < 0.05 || age > 3.2 || float(id) > float(each) * (0.25 + 0.75 * w.w)) return nothing();
    uint seed = id * 13U + uint(fract(w.z * 0.137) * 8191.0) * 4099U;
    float3 h = hash3(seed + 7U), h2 = hash3(seed + 40009U), h3 = hash3(seed + 80021U);
    float along = (h.x + h2.x - 1) * q.wall[k].z * 0.95;
    Jet j = jetAt(k, along, q);
    float e = h.y * j.lasts, leaves = 0.03 + 0.62 * h3.x * h3.x;            // when it parts from the sheet
    float t = age - j.delay - e - leaves;
    if (t < 0) return nothing();
    float r = min(0.0012 * pow(max(h2.y, 0.004), -0.40), 0.0075);                  // many small, few large
    float v0 = jetSpeed(j, e) * (0.86 + 0.34 * h.z);
    float3 blow = windAt(j.at.xy, f), calm_ = float3(blow.xy, 0);
    float3 from = j.at + float3(0, 0, -0.75 + v0 * leaves - 4.9 * leaves * leaves) + j.out * (0.16 - 0.55 * leaves) + calm_ * leaves * leaves * 0.13;
    float3 go = float3(0, 0, v0 - 9.8 * leaves) + j.side * (h2.z - 0.5) * (1.0 + 0.26 * v0) - j.out * (0.55 + 1.9 * (h3.y - 0.35)) + calm_ * leaves * 0.26 + float3(0, 0, (h3.z - 0.5) * 1.6);
    float c = clamp(1.05 * sqrt(0.0030 / r), 0.45, 2.6), ease = (1 - exp(-c * t)) / c;      // how soon the air has it
    float3 end = calm_ - float3(0, 0, 9.8 / c), p = from + end * t + (go - end) * ease, v = end + (go - end) * exp(-c * t);
    float land = dot(p.xy - j.at.xy, j.out.xy) < 0 ? j.at.z + 0.01 : -1.62;
    if (p.z < land) return nothing();
    float3 see = q.eye.xyz - p; float dist = length(see);
    if (dist < 0.7) return nothing();
    float3 light = foamLight(p, see / dist, u, f, air) * 3.2 + rainLight(p, see / dist, u, f, air) * 3.5;
    return stroke(i, p, v, r, 1.0 / 75.0, f, q, light * smoothstep(1.4, 3.2, dist) * exp(-dist * 0.016));
}
/// Whatever has an edge under the wave runs with water for a while after it: roof, rail, gunwale.
vertex SparkOut runoffVertex(uint i [[vertex_id]], uint n [[instance_id]], constant Frame &f [[buffer(1)]], const device Rim *rims [[buffer(2)]], constant CityU &u [[buffer(6)]], constant RainU &q [[buffer(10)]], texture2d_array<half> air [[texture(14)]]) {
    if (n / 5 >= q.count.w) return nothing();
    Rim e = rims[n / 5];
    float3 at = float3(e.at);
    float wet = 0, since = 0;
    for (uint k = 0; k < 6; k++) if (q.wave[k].w > 0) {
        float2 d = at.xy - q.wave[k].xy; float age = q.eye.w - q.wave[k].z - 0.55 - 0.3 * hash1(e.seed);
        float x = q.wave[k].w * smoothstep(q.wall[k].z * 1.05, q.wall[k].z * 0.6, abs(dot(d, float2(q.wall[k].y, -q.wall[k].x)))) * smoothstep(4.2, 2.6, abs(dot(d, q.wall[k].xy))) * step(0.0, age) * exp(-max(age, 0.0) * 1.15) * step(at.z, 1.0 + 4.0 * q.wave[k].w);
        if (x > wet) { wet = x; since = age; }
    }
    if (wet < 0.05) return nothing();
    float rate = 9.0 + 5.0 * hash1(e.seed + 3), ph = since * rate, d = floor(ph) - float(n % 5), t = (ph - d) / rate - 0.02;
    if (d < 0 || t < 0 || hash1(e.seed + uint(d) * 31U) > wet * 1.5) return nothing();
    float2 s = hash22(float2(d, float(e.seed & 1023))) - 0.5;
    float3 go = float3(float2(e.out) * 0.25 + q.gust.zw * 0.10, -9.81 * t), p = at + float3(float2(e.out) * 0.02 + s * 0.10, 0) + float3(go.xy * t, -4.905 * t * t);
    if (p.z < e.floor) return nothing();
    float3 see = normalize(q.eye.xyz - p);
    return stroke(i, p, go, 0.0030 + 0.0030 * hash1(e.seed + uint(d)), 1.0 / 60.0, f, q, foamLight(p, see, u, f, air) * 1.1 + rainLight(p, see, u, f, air) * 3.0);
}
/// And the stones behind the wall are washed: water runs over them and back.
static void washed(thread Water &w, float2 p, float t, constant RainU &q, texture2d<half> noise) {
    for (uint k = 0; k < 6; k++) if (q.wave[k].w > 0.3) {
        float2 d = p - q.wave[k].xy; float in_ = -dot(d, q.wall[k].xy), u = abs(dot(d, float2(q.wall[k].y, -q.wall[k].x))), age = t - q.wave[k].z - 0.9;
        if (in_ < 0 || in_ > 5 || u > q.wall[k].z || age < 0) continue;
        float3 n = running(p, q.wall[k].xy * 0.5, t, 0.8, noise);
        float reach = 3.6 * q.wave[k].w * min(age * 2.2, 1.0) * (0.6 + 0.8 * n.z);
        float x = smoothstep(reach, reach - 0.9, in_) * smoothstep(q.wall[k].z, q.wall[k].z * 0.6, u) * smoothstep(0.0, 0.15, age) * exp(-age * 0.75) * q.wave[k].w;
        w.slope += x * n.xy * 0.22; w.lift += x * (0.016 + 0.012 * (n.z - 0.5)); w.froth += x * 0.75 * smoothstep(0.46, 0.68, n.z);
    }
}
#endif
