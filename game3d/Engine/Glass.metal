#include "Room.h"

// Water on glass. Two pictures for each sheet: `fine` stays from one frame to the next and holds what is too small to be a drop of its own;
// `look` is made new each frame, fine first, then the drops, then the heap in front of each blade.
// fine: slope xy, how much of the texel is a bead, film left by the rubber. look: slope xy (times cover), film, cover.
// Everything is in millimetres from the sheet's lower left corner, y up.
struct GlassStep { float4 size; float4 info; };                              // millimetres, texels; film lost since last time, first time, seconds, drops
struct GlassFine { half4 s [[color(0)]]; };
struct GlassLook { half4 s [[color(1)]]; };
struct GlassQuad { float4 position [[position]]; float2 st; float4 a [[flat]]; float4 b [[flat]]; };

static float glassNoise(float x) { float i = floor(x), k = x - i; k = k * k * (3 - 2 * k); return mix(hash1(uint(int(i) + 70000)), hash1(uint(int(i) + 70001)), k); }
static float4 glassAt(float2 mm, constant GlassStep &g) { return float4(mm / g.size.xy * 2 - 1, 0, 1); }

// the film thins, and breaks into beads wherever it is thin enough
fragment GlassFine glassFineFragment(Full in [[stage_in]], half4 s [[color(0)]], constant GlassStep &g [[buffer(0)]], texture2d<half> beads [[texture(0)]]) {
    uint2 at = uint2(in.position.xy);
    half4 p = beads.read(at & 511);
    p.g = -p.g;
    GlassFine o;
    if (g.info.y > 0.5) { o.s = half4(p.rgb, 0); return o; }
    float jitter = hash1(at.x * 7919u + at.y * 104729u + uint(g.info.z * 60) * 31u);
    half was = s.a, now = max(0.0h, was - half(g.info.x * (0.6 + 0.8 * jitter)));
    if (was > p.a && now <= p.a && p.b > 0) s.rgb = mix(s.rgb, p.rgb, p.b);
    o.s = half4(s.rgb, now);
    return o;
}

// a fine drop is left, or a run has gone by and taken what was there
struct GlassSplat { float2 at; float2 to; float r; float kind; float seed; float spare; };
vertex GlassQuad glassSplatVertex(uint i [[vertex_id]], uint k [[instance_id]], constant GlassStep &g [[buffer(0)]], const device GlassSplat *b [[buffer(1)]]) {
    GlassSplat q = b[k];
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0), way = q.to - q.at;
    float l = length(way), texel = g.size.x / g.size.z, r = q.r + texel;
    way = l > 1e-3 ? way / l : float2(0, 1);
    float2 mm = (s.y > 0 ? q.to : q.at) + way * s.y * r + float2(way.y, -way.x) * s.x * r;
    GlassQuad o;
    o.position = glassAt(mm, g);
    o.st = mm;
    o.a = float4(q.at, q.to); o.b = float4(q.r, q.kind, texel, q.seed);
    return o;
}
fragment GlassFine glassSplatFragment(GlassQuad in [[stage_in]], half4 s [[color(0)]]) {
    float2 a = in.a.xy, ab = in.a.zw - a, p = in.st - a;
    float2 d = p - ab * saturate(dot(p, ab) / max(dot(ab, ab), 1e-6));
    float r = in.b.x, l = length(d), cover = saturate((r - l) / in.b.z + 0.5);
    GlassFine o;
    if (in.b.y < 0.5) { d /= r; o.s = half4(mix(s.rgb, half3(half2(clamp(d * 0.8, -1.0, 1.0)), 1), half(cover * mix(0.55, 0.95, smoothstep(0.5, 1.0, r)))), s.a); }
    else o.s = half4(s.rgb * half(1 - cover), max(s.a, half(0.34 * cover)));
    return o;
}

// the ground the rubber has gone over since the last picture
struct GlassWipe { float2 a0, b0, a1, b1; float4 worn; float4 more; };        // more: length, which blade, speed, which way
vertex GlassQuad glassWipeVertex(uint i [[vertex_id]], constant GlassStep &g [[buffer(0)]], constant GlassWipe &w [[buffer(1)]]) {
    float2 mm = i == 0 ? w.a0 : i == 1 ? w.b0 : i == 2 ? w.a1 : w.b1;
    GlassQuad o;
    o.position = glassAt(mm, g);
    o.st = mm; o.a = 0; o.b = 0;
    return o;
}
fragment GlassFine glassWipeFragment(GlassQuad in [[stage_in]], half4 s [[color(0)]], constant GlassWipe &w [[buffer(1)]]) {
    float r = length(in.st - w.a1) - 3, k = w.more.y * 57 + (w.more.w > 0 ? 0.0 : 13.0);
    // faint arcs: the rubber is not equally true all along
    float film = 0.50 + 0.26 * glassNoise(r * 0.11 + k) + 0.22 * pow(glassNoise(r * 0.9 + k * 3), 3.0);
    float bad = max(smoothstep(w.worn.y, w.worn.y * 0.4, abs(r - w.worn.x)), smoothstep(w.worn.w, w.worn.w * 0.4, abs(r - w.worn.z)));
    GlassFine o;
    o.s = half4(s.rgb * half(0.75 * bad), half(mix(film, 1.0, bad)));
    return o;
}

fragment GlassLook glassCopyFragment(Full in [[stage_in]], half4 s [[color(0)]]) {
    GlassLook o;
    o.s = half4(s.rg, s.a, s.b);
    return o;
}

struct GlassBead { float2 at; float2 go; float r; float seed; float age; float tail; };
vertex GlassQuad glassBeadVertex(uint i [[vertex_id]], uint k [[instance_id]], constant GlassStep &g [[buffer(0)]], const device GlassBead *b [[buffer(1)]]) {
    GlassBead q = b[k];
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    float v = length(q.go), texel = g.size.x / g.size.z;
    float2 way = v > 1 ? q.go / v : float2(sin(q.seed * 1.3 - 0.65), -cos(q.seed * 1.3 - 0.65));     // standing drops hang a little
    float r = q.r * (1 + 0.5 * exp(-q.age * 24) * cos(q.age * 55));                                    // it lands flat and pulls itself together
    float back = 1.12 + q.tail, pad = 1.2 + texel / r;
    float2 st = float2(s.x * pad, s.y > 0 ? pad : -(back + pad - 1));
    GlassQuad o;
    o.position = glassAt(q.at + (way * st.y + float2(way.y, -way.x) * st.x) * r, g);
    o.st = st;
    o.a = float4(way, r, texel); o.b = float4(q.seed, back, q.tail, q.r);
    return o;
}
fragment GlassLook glassBeadFragment(GlassQuad in [[stage_in]]) {
    float2 q = in.st;                                                        // y the way it goes, x across, in radii
    float back = in.b.y, seed = in.b.x * 40;
    if (q.y < 0) { q.y /= back; q.x /= 1 - 0.42 * saturate(in.b.z) * smoothstep(0.0, 1.0, -q.y); }     // round in front, drawn out behind
    float a = atan2(q.y, q.x), big = smoothstep(1.2, 3.5, in.b.w);
    float rim = 1 + big * (0.10 * sin(2 * a + seed) + 0.07 * sin(3 * a + seed * 2.3) + 0.04 * sin(5 * a + seed * 1.7));
    float l = length(q) / rim, cover = saturate((1 - l) * in.a.z / in.a.w + 0.5);
    float2 n = q / rim * (0.55 + 0.45 * l);                                  // flatter on top the bigger it is
    n = mix(n, n * l, 0.5 * big);
    float2 way = in.a.xy, slope = (way * n.y + float2(way.y, -way.x) * n.x) * 0.92;
    GlassLook o;
    o.s = half4(half2(clamp(slope, -1.0, 1.0) * cover), 0, half(cover));
    return o;
}

// the heap of water in front of the rubber
vertex GlassQuad glassHeapVertex(uint i [[vertex_id]], constant GlassStep &g [[buffer(0)]], constant float4 *line [[buffer(1)]]) {
    float2 s = float2((i & 1) ? 1.0 : 0.0, (i & 2) ? 1.0 : 0.0), along = normalize(line[0].zw - line[0].xy), front = float2(-along.y, along.x) * line[1].x;
    float2 sd = float2(-8 + s.x * (line[1].y + 18), -1.5 + s.y * 62);
    GlassQuad o;
    o.position = glassAt(line[0].xy + along * sd.x + front * sd.y, g);
    o.st = sd;
    o.a = float4(along, front); o.b = float4(g.size.x / g.size.z);
    return o;
}
static float glassHeap(float s, float long_, float t, float fast, constant float *wide) {
    float x = clamp(s / long_ * 40 - 0.5, 0.0, 39.0), i = floor(x), k = x - i;
    float w = mix(wide[int(i)], wide[min(int(i) + 1, 39)], k * k * (3 - 2 * k));
    float roll = t * (1.5 + 2 * min(fast, 4.0));                            // it tumbles as it is pushed
    w *= 0.70 + 0.44 * glassNoise(s * 0.026 + roll * 0.25) + 0.16 * glassNoise(s * 0.085 - roll * 0.6);
    return w * smoothstep(-6.0, 5.0, s) * smoothstep(long_ + 8, long_ - 3, s);
}
fragment GlassLook glassHeapFragment(GlassQuad in [[stage_in]], constant float4 *line [[buffer(1)]], constant float *wide [[buffer(2)]]) {
    float s = in.st.x, d = in.st.y, long_ = line[1].y, t = line[1].z, fast = line[1].w;
    float w = glassHeap(s, long_, t, fast, wide), e = glassHeap(s + 4, long_, t, fast, wide) - glassHeap(s - 4, long_, t, fast, wide);
    if (w < 0.5) discard_fragment();
    float p = saturate(d / w), cover = saturate((w - d) / in.b.x + 0.5);
    // up from the rubber, a long smooth back, a round steep front
    float2 n = float2(-e / 8 * p * 1.2, mix(-0.22, 0.30, smoothstep(0.0, 0.7, p)) + 0.72 * pow(p, 5.0));
    n += 0.07 * float2(sin(s * 0.11 + t * 13 + d * 0.16), 1.3 * sin(d * 0.30 - t * 19 + s * 0.05)) * saturate(fast * 0.5) * (1 - p * p);
    float2 slope = in.a.xy * n.x + in.a.zw * n.y;
    GlassLook o;
    o.s = half4(half2(clamp(slope, -1.0, 1.0) * cover), 0, half(cover));
    return o;
}

fragment half4 glassSceneFragment(Full in [[stage_in]], texture2d<half> scene [[texture(0)]]) { return half4(min(scene.sample(smooth, in.uv).rgb, 60.0h), 1); }

// ---------------------------------------------------------------- a rained-on window in a room, seen from inside or out: the same water as the car's
// Takes the place of glassFragment for a pane whose material says rain; Glass.room(encoder) sets the endless sheet (38), the last picture (39) and whether there is one (buffer 9).
fragment half4 glassWetFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]],
                                array<texture2d<half>, 3> light [[texture(0)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]], texture2d<half> sheet_ [[texture(38)]],
                                constant float4 &look [[buffer(9)]], texture2d<half> scene [[texture(39)]]) {
    float3 v = normalize(f.eye.xyz - in.world), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float3 up = abs(n.z) > 0.8 ? float3(0, 1, 0) : float3(0, 0, 1), y = normalize(up - n * dot(up, n)), x = cross(y, n);
    float2 g = float2(dot(in.home, abs(n.x) > abs(n.y) ? float3(0, 1, 0) : float3(1, 0, 0)), abs(n.z) > 0.8 ? in.home.y : in.home.z);
    float side = dot(x, abs(n.x) > abs(n.y) ? float3(0, 1, 0) : float3(1, 0, 0)) < 0 ? -1.0 : 1.0;
    float4 w = m.more.y > 0 ? float4(sheet_.sample(tiled, float2(g.x, -g.y) / 0.6)) : float4(0);
    float cover = w.a;
    float2 s = w.xy / max(cover, 0.05) * float2(side, 1);
    float nv = saturate(dot(n, v)), fr = 0.04 + 0.96 * pow(1 - nv, 5.0);
    float3 c = reflection(in.world, reflect(-v, n), in.probe, m.rough.x, r, probes) * fr * 1.6 * (1 - 0.6 * cover);
    if (cover > 0.01) {                                                      // the street upside down in each drop
        float3 d = normalize(-v - (x * s.x + y * s.y) * 0.85);
        float4 h = f.viewProj * float4(d, 0);
        float2 uv = float2(h.x, -h.y) / max(h.w, 1e-3) * 0.5 + 0.5, e = smoothstep(0.0, 0.08, uv) * smoothstep(1.0, 0.92, uv);
        float k = h.w > 0.05 && look.x > 0.5 ? e.x * e.y : 0.0, bent = max(length(dfdx(d)), length(dfdy(d)));
        float3 b = 0;
        if (k < 1) b = reflection(in.world, d, in.probe, 0.03, r, probes) * (1 - k);
        if (k > 0) b += float3(scene.sample(smooth, uv, level(clamp(log2(bent * f.ahead.w * 0.25 * f.size.y), 1.0, 5.5))).rgb) * k;
        c += b * cover * (0.95 - 0.35 * dot(s, s));
    }
    float3 e = 0;
    for (int k = 0; k < int(r.info.z); k++) e += float3(light[k].sample(sheet, in.l).rgb) * r.level[k];
    float smear = m.more.x * 0.12 + w.b * 0.05;
    c += e * 0.3 * smear;
    float3 l = 0;
    float t = torchLight(in.world, f, shadow, l);
    if (t > 0) c += TORCH * t * (smear * 0.35 + 0.04 * cover * pow(saturate(dot(normalize(n + x * s.x + y * s.y), normalize(l + v))), 60.0) * 30 + 0.04 * pow(saturate(dot(n, normalize(l + v))), 900.0) * 60);
    return half4(half3(c), half(saturate(smear + fr * 0.5 + (1 - m.color.g) * 0.8 + cover * 0.85)));
}
