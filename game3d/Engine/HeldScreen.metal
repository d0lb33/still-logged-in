#include "Room.h"

// Phones, and the cradle one of them sits in.
struct HeldV { float3 p; float3 n; float2 uv; float kind; float sky; };
struct HeldU { float4x4 m; float4 info; float4 wet; float4 glow; };                     // info: held close, whose, how bright, _ ; wet: drops, clock
struct HeldL { float4 eye; float4 info; float4 even; float4 grid; float4 at[4]; float4 color[4]; };
struct HeldO { float4 position [[position]]; float3 at; float3 n; float3 x; float3 y; float2 uv; float2 home; float home_z; float kind [[flat]]; float sky; };

vertex HeldO heldVertex(uint i [[vertex_id]], const device HeldV *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant HeldU &u [[buffer(2)]]) {
    HeldO o; HeldV q = v[i]; o.at = (u.m * float4(q.p, 1)).xyz; o.n = (u.m * float4(q.n, 0)).xyz; o.x = u.m[0].xyz; o.y = u.m[1].xyz; o.uv = q.uv; o.home = q.p.xy * 1000; o.home_z = q.p.z * 1000; o.kind = q.kind; o.sky = q.sky;
    o.position = f.viewProj * float4(o.at, 1); if (u.info.x > 0.5) o.position.z = 0.9 * o.position.w + 0.1 * o.position.z;       // as the hands: in front of every wall
    return o;
}
static float3 heldAir(float3 w, float3 n, float rough, constant HeldL &l, constant RoomU &r, texturecube_array<half> probes, texture2d_array<half> air) {
    float3 e = l.even.rgb;
    if (l.info.w > 0) e += reflection(w, n, uint(l.even.w), rough, r, probes) * l.info.w;
    if (l.info.y > 0) {
        float2 uv = (w.xy - l.grid.xy) * l.grid.zw; float up = saturate((w.z - l.info.z - 0.7) / 1.9); float3 k = n * n; int s[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
        for (int i = 0; i < 3; i++) e += l.info.y * k[i] * mix(float3(air.sample(smooth, uv, s[i]).rgb), float3(air.sample(smooth, uv, 6 + s[i]).rgb), up);
    }
    return e;
}
static float held1(float2 p) { return fract(sin(dot(p, float2(41.3, 289.1))) * 43758.5); }
static float heldN(float2 p) { float2 i = floor(p), f = fract(p); f = f * f * (3 - 2 * f); return mix(mix(held1(i), held1(i + float2(1, 0)), f.x), mix(held1(i + float2(0, 1)), held1(i + 1), f.x), f.y); }

fragment half4 heldFragment(HeldO in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant HeldL &l [[buffer(3)]], constant HeldU &u [[buffer(4)]],
                            texture2d<half> screen [[texture(0)]], texture2d<half> crack [[texture(1)]], texture2d_array<half> air [[texture(4)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(4));
    int kind = int(in.kind + 0.5), whose = int(u.info.y + 0.5); float3 v = normalize(f.eye.xyz - in.at), n = normalize(in.n); float2 mm = in.home;
    float3 base = 0.02, f0 = 0.04, own = 0; float rough = 0.5; bool metal = false; float4 mark = 0;
    float worn = in.uv.x, grip = in.uv.y, fine = heldN(mm * 6), wide_ = heldN(mm * 0.35 + 7), z = in.home_z;       // worn: how far an edge stands out; grip: where a hand holds it
    if (kind == 0) {                                                                       // dark metal, and bright where its colour has gone
        metal = true; f0 = float3(0.105, 0.112, 0.125); rough = 0.30 + 0.10 * heldN(float2(mm.x + mm.y, z) * float2(0.5, 5)) + 0.10 * grip * wide_;
        float gone = smoothstep(0.55, 0.95, worn * (0.55 + 0.75 * wide_) + 0.12 * fine); f0 = mix(f0, float3(0.46, 0.46, 0.45), gone * 0.55); rough += gone * 0.10;
        float nick = smoothstep(0.90, 0.95, heldN(float2(mm.x + mm.y, z) * float2(1.1, 2.4) + 31)) * smoothstep(0.2, 0.6, worn); f0 = mix(f0, float3(0.6), nick * 0.7);
    }
    else if (kind == 1 || kind == 2) { base = 0.003; f0 = 0.045; rough = 0.05; }
    else if (kind == 3) {                                                                  // soft and rubbed: greasy where the palm lies, paler where the edge has been polished by a pocket
        float dirt = heldN(mm * 0.22) * 0.6 + heldN(mm * 0.9) * 0.4; base = mix(float3(0.37, 0.165, 0.034), float3(0.19, 0.095, 0.034), saturate(smoothstep(0.42, 0.9, dirt) * 0.55 + grip * 0.35));
        base = mix(base, float3(0.46, 0.27, 0.10), smoothstep(0.5, 1.0, worn) * wide_ * 0.6); rough = 0.60 + 0.08 * fine - 0.22 * grip - 0.12 * smoothstep(0.5, 1.0, worn);
        float line = smoothstep(0.80, 0.86, heldN(float2(dot(mm, float2(0.94, 0.34)) * 0.16, dot(mm, float2(-0.34, 0.94)) * 4) + 3)); base *= 1 - 0.25 * line;
    }
    else if (kind == 4) { base = 0.015 + 0.012 * smoothstep(0.6, 1.0, worn) * wide_; rough = 0.40 + 0.18 * heldN(mm * 1.5) + 0.05 * fine; base += 0.010 * smoothstep(0.5, 0.9, heldN(mm * 0.5 + 11)) * saturate(in.n.z); }        // and dust on what looks up
    else if (kind == 5 || kind == 11) { base = 0.011 + 0.010 * wide_ * saturate(in.n.z); rough = 0.82; }
    else if (kind == 6) { base = float3(0.002, 0.002, 0.005); f0 = float3(0.06, 0.04, 0.09); rough = 0.04; }
    else if (kind == 8) { base = float3(0.010, 0.014, 0.018); f0 = 0.05; rough = 0.24 + 0.25 * smoothstep(0.25, 0.7, heldN(mm * float2(0.11, 0.07)) * heldN(mm * float2(0.4, 0.2))); }
    else if (kind == 9) { base = 0.001; f0 = 0.01; rough = 0.95; }
    else if (kind == 10) { base = float3(0.5, 0.46, 0.34); rough = 0.3; }
    else { metal = true; f0 = float3(0.5, 0.49, 0.47); rough = 0.3 + 0.2 * wide_; }
    if (kind == 1 || kind == 2) {
        float2 uv = kind == 2 ? in.uv : float2(mm.x / 64.3 + 0.5, 0.5 - mm.y / 139.6), off = 0; float drop = 0;
        // grease from thumbs: only what the glass mirrors shows it
        float smear = heldN(float2(mm.x * 0.09 + mm.y * 0.02, mm.y * 0.05) + 3) * heldN(mm * float2(0.5, 0.16)); rough += 0.22 * smoothstep(0.22, 0.6, smear);
        if (u.wet.x > 0) for (int k = 0; k < 2; k++) {                                     // rain on it: each drop a little lens
            float cell = k ? 4.2 : 9.0; float2 g = mm / cell + k * 5.3, id = floor(g), c = float2(held1(id + 1.7), held1(id + 9.1)) * 0.6 + 0.2, d = (fract(g) - c) * cell; float R = cell * (0.06 + 0.10 * held1(id + 4.4)) * (kind == 2 ? 0.8 : 1.2) * step(held1(id + 6.6), u.wet.x * (k ? 0.30 : 0.26)), q = length(d * float2(1, 0.88));
            if (q < R) { float z = sqrt(1 - q * q / (R * R)); drop = 1; off = -d / float2(64.3, -139.6) * (0.55 + 0.6 * z); n = normalize(n + (in.x * d.x + in.y * d.y) / R * 0.75); rough = 0.05; }
        }
        if (whose == 0) {
            mark = float4(crack.sample(s, uv)); float2 lean = (mark.gb - 128.0 / 255.0); n = normalize(n + (in.x * lean.x + in.y * lean.y) * 0.05); off += lean * 0.004;
            rough = max(rough, mark.r * 0.5); f0 = mix(f0, float3(0.35), mark.r);
        }
        if (kind == 2 && u.info.z > 0) {
            float3 c = float3(screen.sample(s, uv + off).rgb); own = c * (whose == 1 ? float3(1.12, 1.0, 0.84) : float3(1)) * u.info.z * (1 - 0.25 * drop);
            if (whose == 0) { float3 round_ = float3(screen.sample(s, uv, level(5)).rgb); own = own * (1 - 0.65 * mark.r) + mark.r * (round_ * 1.1 + 0.012) * u.info.z; }
            own *= 0.80 + 0.20 * saturate(dot(n, v));
        }
    }
    if (dot(n, v) < 0) n = -n;
    float nv = saturate(dot(n, v)) + 1e-3, sky = in.sky; float3 d = reflect(-v, n), dif = metal ? float3(0) : base;
    bool glass = kind == 1 || kind == 2; float edge = pow(1 - saturate(nv), 2.0);
    float3 seen = heldAir(in.at, d, glass ? max(rough, 0.42) : rough, l, r, probes, air) * envelope(f0, rough, nv) * sky;
    float3 c = own + dif * heldAir(in.at, n, 1, l, r, probes, air) * sky;
    for (int i = 0; i < int(l.info.x); i++) {
        float3 q = l.at[i].xyz - in.at; float r2 = dot(q, q), far = sqrt(r2); q /= far; float nl = saturate(dot(n, q)); if (nl <= 0) continue;
        float3 h = normalize(q + v); float wide = clamp(rough + l.at[i].w / far * 0.3, 0.07, 1.0); if (glass) wide = max(wide, 0.3);
        seen += l.color[i].rgb / max(r2, 0.01) * nl * sky * (dif + (f0 + (1 - f0) * pow(1 - saturate(dot(h, v)), 5.0)) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, wide) * M_PI_F);
    }
    if (kind == 2) { seen *= 0.30 + 0.7 * edge; float most = 0.010 + 0.25 * edge + 0.5 * mark.r, y = dot(seen, float3(0.3, 0.6, 0.1)); seen *= most / (most + y); }      // the words win, whatever stands behind the reader
    c += seen;
    // the light of its own picture along the edge that stands round it
    if (u.info.z > 0 && kind != 2) { float3 all = float3(screen.sample(s, float2(0.5), level(8)).rgb); c += all * u.info.z * (dif * 0.6 + f0 * 0.25) * smoothstep(6.0, 0.0, max(abs(mm.x) - 32.0, abs(mm.y) - 70.0)) * saturate(0.35 + dot(n, normalize(in.at * 0 + cross(in.x, in.y)))); }
    float3 q; float torch = torchLight(in.at + n * 0.004, f, shadow, q); if (torch > 0 && kind != 2) c += TORCH * torch * saturate(dot(n, q)) * (dif + f0 * 0.3);
    return half4(half3(c), 1);
}
