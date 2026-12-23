#include "Room.h"
#include "Dark.h"

vertex Out roomVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], constant Node &node [[buffer(3)]],
                      constant float &sways [[buffer(5)]], constant float4 &map [[buffer(7)]], texture2d<float> hill [[texture(5)]]) {
    Out o;
    float3 p = v[i].p;
    o.home = p;
    o.world = (node.m * float4(p, 1)).xyz;
    if (p.y < -27.6 && p.y > -63.0 && p.z < 7.5 && f.gust.z > 1.2) {         // the boats at the quay (city/blocks/quay.py) roll and pull on their lines when it blows; what hangs between them and the wall gives way
        const float4 boat[3] = {float4(8.4, -29.80, 3.1626, 0), float4(-3.0, -47.0, 2.6529, 2.1), float4(21.0, -56.0, 2.7925, 4.4)};
        for (int i = 0; i < 3; i++) {
            float2 d = p.xy - boat[i].xy, ax = float2(cos(boat[i].z), sin(boat[i].z)), si = float2(-ax.y, ax.x);
            float a = dot(d, ax), b = dot(d, si), k = smoothstep(6.6, 5.4, abs(a)) * smoothstep(2.3, 1.75, abs(b));
            if (k <= 0) continue;
            float t = f.eye.w, hard = smoothstep(1.2, 10.0, length(windAt(boat[i].xy, f).xy)) * (i == 0 ? 1.0 : 0.65), z = p.z + 1.5;
            float roll = 0.075 * hard * (sin(t * 1.55 + boat[i].w) + 0.45 * sin(t * 2.6 + boat[i].w * 2)), pitch = 0.026 * hard * sin(t * 1.15 + 1 + boat[i].w);
            o.world += k * float3(si * -z * roll + ax * (-z * pitch + 0.10 * hard * sin(t * 0.62)), b * roll + a * pitch + (f.more.w > 0 ? 0.0 : 0.13 * hard * sin(t * 1.3 + boat[i].w)));
            if (f.more.w > 0) {                                              // a real sea: it lifts them, and tips them along its slope
                float3 s = swellAt(boat[i].xy, t, f.more.w, 0.4);
                o.world += k * float3(-z * 0.5 * s.xy, 0.85 * s.z + 0.5 * dot(d, s.xy));
            }
            break;
        }
    }
    if (sways > 0.5) {                                                      // grass bows from its foot; leaves go with their branch, and each shivers by itself
        float up = max(o.world.z - hill.sample(smooth, (p.xy - map.xy) * map.zw, level(0)).r, 0.0), t = f.eye.w;
        float3 w = windAt(p.xy, f);
        float hard = length(w.xy);
        if (sways < 1.5) {
            float k = min(up, 0.6), wave = sin(t * (2.2 + hard * 0.35) + dot(p.xy, float2(1.7, 1.1))) * 0.4 + sin(t * 5.3 + dot(p.xy, float2(-3.1, 4.3))) * 0.25;
            float bow = min(hard * 0.075 * (1 + wave), 0.85) * k;
            o.world.xy += w.xy / max(hard, 0.01) * bow; o.world.z -= bow * bow * 0.6 / max(k, 0.05);
        } else if (sways > 3.5) {                                             // a bulb on its short flex: it swings, its top stays
            float a = dot(floor(p.xy / 0.6), float2(2.7, 4.1)), swing = 0.35 + 0.65 * sin(t * 6.5 + a);
            float3 out_ = float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0;
            o.world.xy += w.xy * min(0.0045, 0.05 / max(hard, 0.1)) * swing * saturate(0.6 - 0.4 * out_.z);
        } else if (sways > 2.5) {                                             // a cover lashed down at its edges: the wind gets under it, and it drums
            float3 out_ = float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0;
            float drum = sin(t * (6.0 + hard * 0.5) + dot(p, float3(5.1, 4.3, 3.7))) * 0.6 + sin(t * 13.0 + dot(p, float3(-7.9, 9.7, 6.1))) * 0.4;
            o.world += out_ * min(hard * hard * 0.00045, 0.032) * (0.35 + 0.65 * drum) * smoothstep(0.05, 0.4, up);
        } else {
            float k = smoothstep(0.1, 7.0, up), a = dot(floor(p.xy / 1.4), float2(2.7, 4.1));                     // a branch is about so wide
            float swing = (0.55 + 0.45 * sin(t * 1.25 + a)) * 0.030 + sin(t * 2.9 + a * 1.7) * 0.009;
            o.world.xy += w.xy * swing * k;
            float3 q = p * 9.0;
            o.world += float3(sin(t * 11.0 + q.y + q.z), sin(t * 9.3 + q.x), sin(t * 12.1 + q.x + q.y)) * min(hard * 0.0028, 0.022) * (0.05 + 0.95 * k);
        }
    }
    o.n = (node.m * float4(float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0, 0)).xyz;
    o.position = (mirror ? f.mirrorProj : f.viewProj) * float4(o.world, 1);
    o.t = float2(v[i].t);
    o.t.y = 1 - o.t.y;
    o.l = float2(v[i].l) / 65535.0;
    o.l.y = 1 - o.l.y;
    o.probe = uint(max(char(0), v[i].n[3]));
    o.clip[0] = mirror ? o.world.z - f.fwd.w - 0.004 : 1.0;
    return o;
}
vertex float4 shadowVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant Node &node [[buffer(3)]]) {
    return f.torchProj * (node.m * float4(float3(v[i].p), 1));
}

constant bool CUT [[function_constant(0)]];
constant bool FAR [[function_constant(1)]];                      // the mirror's own picture: fewer steps

fragment half4 roomFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Node &node [[buffer(3)]], constant Mat &m [[buffer(4)]],
                            array<texture2d<half>, 3> light [[texture(0)]], array<texture2d<half>, 3> way [[texture(3)]],
                            texture2d<half> vary [[texture(6)]], texture2d<half> color [[texture(7)]], texture2d<half> shape [[texture(8)]],
                            texturecube_array<half> probes [[texture(9)]], texture2d<half> mirror [[texture(10)]], depth2d<float> shadow [[texture(11)]],
                            constant DarkU &dark [[buffer(13), function_constant(DARK)]], depthcube_array<float> unlit [[texture(46), function_constant(DARK)]], constant float4 *street [[buffer(6), function_constant(DARK)]], texture2d_array<half> breath [[texture(14), function_constant(DARK)]]) {
    half4 tex = color.sample(tiled, in.t);
    if (CUT && tex.a < 0.5h) discard_fragment();
    half4 s = shape.sample(tiled, in.t);
    float2 age = float2(vary.sample(sheet, in.l).rg);
    float3 base = float3(tex.rgb) * m.color.rgb * age.r * 2;
    float metal = m.rough.z * (m.more.w > 0 ? float(s.a) : 1.0);
    float rough = clamp(mix(m.rough.x, m.rough.y, float(s.b)) + (age.g - 0.5), 0.03, 1.0);
    float3 v = normalize(f.eye.xyz - in.world);
    float3 ng = normalize(in.n);
    if (dot(ng, v) < -0.02) ng = -ng;
    float2 xy = (float2(s.rg) * 2 - 1) * m.rough.w;
    float3 n = bend(ng, xy, in.world, in.t);
    // Bumps too small to see blur the shine instead of sparkling.
    float3 dn = fwidth(n);
    rough = sqrt(min(1.0, rough * rough + min(0.18, 0.4 * dot(dn, dn))));
    float nv = saturate(abs(dot(n, v))) + 1e-4;

    bool held = node.held.x > 0.5;
    Lit lit;
    if (held) {   // in the hand: soft light from the room all round it
        lit.e = reflection(in.world, n, in.probe, 1.0, r, probes) * 1.3 + 0.02;
        lit.way = 0;
    } else {
        lit = gather(in, ng, n, r, light, way);
        if (DARK) lit.e = without(lit.e, in.world, n, dark, unlit, street, breath);
        lit.e += node.held.yzw * (0.8 + 0.2 * n.z);
        if (r.door.w > 0) {
            float3 lean = 0, e = streetLight(in.world, n, r, FAR, lean);
            float a = dot(lit.e, float3(0.3, 0.59, 0.11)), b = dot(e, float3(0.3, 0.59, 0.11));
            lit.way = (lit.way * a + lean) / max(a + b, 1e-5);
            // What has bounced about in here falls where the room's own lamps would have put it, less and less towards the back.
            e += r.bulbs.rgb * r.door.w * dot(float3(light[1].sample(sheet, in.l).rgb), float3(0.3, 0.59, 0.11)) * exp(-0.26 * max(0.0, in.world.y - r.door.x));
            lit.e += e;
        }
    }
    float3 f0 = mix(float3(0.04), base, metal);
    float3 c = base * (1 - metal) * lit.e;
    float glowLayer = m.emit.w;
    if (glowLayer >= 0) c += base * m.emit.rgb * r.level[int(glowLayer)];

    float e = dot(lit.e, float3(0.3, 0.59, 0.11));
    float3 d = reflect(-v, n);
    float3 around = reflection(in.world, held ? n : ng, in.probe, 1.0, r, probes);
    // A corner that gets little light must not reflect a bright room.
    float seen = held ? 1.0 : saturate(e / max(dot(around, float3(0.3, 0.59, 0.11)), 1e-4) * 1.25);
    seen = mix(1.0, seen, 0.35 + 0.65 * rough);
    float3 image = reflection(in.world, d, in.probe, rough, r, probes);
    if (!FAR && m.more.z > 0 && abs(in.world.z - f.fwd.w) < 0.05 && ng.z > 0.9) {
        // A polished or wet floor shows the room itself, live.
        float2 uv = in.position.xy * f.size.zw;
        float dist = distance(in.world, f.eye.xyz);
        float2 push = float2(dot(n.xy, f.right.xy) * f.right.w, dot(n.xy, f.ahead.xy) * f.ahead.w) * 0.35;
        float lod = clamp(rough * 5.5 + log2(1 + dist * rough * 0.6), 0.0, 5.0);
        float j = fract(52.9829189 * fract(dot(in.position.xy, float2(0.06711056, 0.00583715)))) - 0.5;
        float3 live = 0;
        for (int k = 0; k < 3; k++) live += float3(mirror.sample(smooth, uv + push + float2(0, (float(k) - 1 + j) * rough * 0.05), level(lod)).rgb);
        image = mix(image, live / 3, m.more.z);
        seen = mix(seen, 1.0, m.more.z);
    }
    float3 env = envelope(f0, rough, nv);
    c += image * env * seen;
    // The strongest direction of the baked light still catches on bumps and edges.
    float lean = length(lit.way);
    if (!held && lean > 0.05) {
        float3 l = lit.way / lean, h = normalize(l + v);
        float wide = clamp(rough + 0.25 * (1 - lean), 0.12, 1.0);
        c += lit.e * lean * ggx(saturate(dot(n, h)), nv, saturate(dot(n, l)) + 1e-3, wide) * saturate(dot(n, l)) * f0 * (metal > 0.5 ? 1.4 : 2.4);
    }
    if (m.more.x > 0) {   // varnish
        float cv = saturate(abs(dot(ng, v))) + 1e-4;
        float fr = (0.04 + 0.96 * pow(1 - cv, 5.0)) * m.more.x;
        float3 top = m.more.z > 0 && !FAR ? image : reflection(in.world, reflect(-v, normalize(mix(ng, n, 0.3))), in.probe, 0.09, r, probes);
        c = c * (1 - fr) + top * fr * mix(seen, 1.0, 0.3);
    }
    if (m.more.y > 0) c += (base * 0.5 + 0.02) * pow(1 - nv, 3.0) * m.more.y * lit.e;

    c += boltLight(in.world, n, f) * (base * (1 - metal) + f0 * 0.5);
    if (!FAR || f.torchAt.w > 0) {
        float3 l = 0;
        float t = torchLight(in.world + ng * 0.01, f, shadow, l);
        if (t > 0) {
            float nl = saturate(dot(n, l));
            float3 h = normalize(l + v);
            float fr = pow(1 - saturate(dot(h, v)), 5.0);
            float3 spec = (f0 + (1 - f0) * fr) * ggx(saturate(dot(n, h)), nv, nl + 1e-3, max(rough, 0.08)) * M_PI_F;
            float coat = m.more.x * 0.05 * ggx(saturate(dot(ng, h)), nv, nl + 1e-3, 0.14) * M_PI_F;
            c += TORCH * t * nl * (base * (1 - metal) + spec + coat);
        }
        if (f.bounce.w > 0) {   // what the torch throws back into the room
            float3 b = f.bounce.xyz - in.world;
            float b2 = dot(b, b);
            c += (base * (1 - metal) + f0 * 0.3) * TORCH * f.bounce.w * saturate(dot(n, b / sqrt(b2 + 1e-4)) * 0.6 + 0.4) / (b2 + 0.8);
        }
    }
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- things that shine
fragment half4 glowFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]], texture2d<half> picture [[texture(7)]]) {
    float3 v = normalize(f.eye.xyz - in.world);
    float level = r.level[int(m.emit.w)];
    float3 c = m.color.rgb * level;
    if (m.more.w > 0) c = float3(picture.sample(smooth, in.t).rgb) * m.more.x;
    else c *= mix(0.55, 1.0, sqrt(saturate(abs(dot(normalize(in.n), v)))));
    c += m.color.rgb / max(max3(m.color.r, m.color.g, m.color.b), 0.01) * 0.012;   // unlit glass still shows
    return half4(half3(fog(c, in.world, r, f)), 1);
}

// ---------------------------------------------------------------- glass
fragment half4 glassFragment(In in [[stage_in]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant Mat &m [[buffer(4)]],
                             array<texture2d<half>, 3> light [[texture(0)]], array<texture2d<half>, 3> way [[texture(3)]], texturecube_array<half> probes [[texture(9)]], depth2d<float> shadow [[texture(11)]]) {
    float3 v = normalize(f.eye.xyz - in.world), n = normalize(in.n);
    if (dot(n, v) < 0) n = -n;
    float2 q = abs(n.x) > abs(n.y) ? in.home.yz : abs(n.z) > 0.7 ? in.home.xy : in.home.xz;
    float smear = 0, wet = 0;
    float2 tilt = 0;
    if (m.more.y > 0) {   // rain on the far side of the pane
        for (int l = 0; l < 2; l++) {
            float s = l == 0 ? 26.0 : 64.0;
            float2 g = q * float2(s, s * 0.7), cell = floor(g), h = hash22(cell + l * 91.0);
            if (h.x > (l == 0 ? 0.28 : 0.5)) continue;
            float2 d = (g - cell - 0.5 - 0.3 * (hash22(cell + 7.0) - 0.5)) / (0.2 + 0.22 * h.y);
            float r2 = dot(d, d);
            if (r2 < 1) { tilt = d * 0.6; wet = 1 - r2 * 0.4; }
        }
        float col = floor(q.x * 11.0);
        float hh = hash1(uint(int(col) + 5000));
        float run = fract(q.y * 0.35 + f.eye.w * (0.05 + 0.09 * hh) + hh * 7);
        float x = (fract(q.x * 11.0) - 0.5 - 0.22 * sin(q.y * 9 + hh * 20)) * 9;
        if (hh > 0.45) { float k = exp(-x * x) * smoothstep(0.0, 0.05, run) * smoothstep(0.5, 0.05, run); tilt.x += x * 0.5 * k; wet = max(wet, k * 0.8); }
    }
    float grime = m.more.x * (0.35 + 0.65 * smoothstep(0.35, 0.8, hash22(floor(q * 260)).x * 0.25 + 0.5 + 0.35 * sin(q.x * 5.1 + 2 * sin(q.y * 3.3)) * sin(q.y * 4.7 + sin(q.x * 2.1))));
    float nv = saturate(dot(n, v));
    float fr = 0.04 + 0.96 * pow(1 - nv, 5.0);
    float3 bent = normalize(reflect(-v, n) + n.yzx * tilt.x * 0.3 + float3(0, 0, tilt.y * 0.3));
    // A leaf that has swung away from where the pictures were taken would drag them out into streaks.
    float swung = r.door.w > 0 ? smoothstep(0.02, 0.3, distance(in.world, in.home)) : 0;
    float3 c = reflection(in.world, bent, in.probe, mix(m.rough.x, 0.5, swung), r, probes) * fr * mix(1.6, 0.7, swung);
    if (r.door.w > 0 && n.y < -0.5 && in.world.y - r.door.x > -0.1 && in.world.y - r.door.x < 0.6) {   // from the street it is the street that shows in it
        float3 inner = c; c = float3(0.004, 0.007, 0.012);
        if (bent.z > 0.02) {
            float3 q = in.world + bent * (r.bulbs.w - in.world.z) / bent.z;
            float2 edge = smoothstep(0.0, 0.1, q.xy - r.roof.xz) * smoothstep(0.0, 0.1, r.roof.yw - q.xy), row = fract(float2((q.x - r.roof.x) / 0.36, (q.y - r.roof.z) / 0.26)) - 0.5;
            c += r.bulbs.rgb * edge.x * edge.y * (0.35 + 6.0 * exp(-dot(row, row) * 60));
        } else {
            float2 q = in.world.xy + bent.xy * (r.wet.w - in.world.z) / min(bent.z, -0.01), edge = smoothstep(0.0, 1.2, q - r.ground.xz) * smoothstep(0.0, 1.2, r.ground.yw - q);
            c += r.wet.rgb * edge.x * edge.y;
        }
        c = mix(c * fr, inner, smoothstep(0.08, 0.6, in.world.y - r.door.x));
    }
    if (wet > 0) c += reflection(in.world, normalize(-v + n.yzx * tilt.x + float3(0, 0, -tilt.y)), in.probe, 0.2, r, probes) * wet * 0.10;
    float3 e = 0;
    for (int k = 0; k < int(r.info.z); k++) e += float3(light[k].sample(sheet, in.l).rgb) * r.level[k];
    smear = grime * 0.22;
    c += e * 0.3 * smear;
    float3 l = 0;
    float t = torchLight(in.world, f, shadow, l);
    if (t > 0) {
        c += TORCH * t * (smear * 0.35 + 0.02 * wet);
        c += TORCH * t * 0.04 * pow(saturate(dot(n, normalize(l + v))), 900.0) * 60;
    }
    float veil = saturate(smear + fr * 0.5 + (1 - m.color.g) * 0.8);
    return half4(half3(c), half(veil));
}

// ---------------------------------------------------------------- reflections, sorted from sharp to soft when a room loads
static float3 cubeDir(uint face, float2 uv) {
    float2 p = uv * 2 - 1;
    switch (face) {
        case 0: return float3(1, -p.y, -p.x);
        case 1: return float3(-1, -p.y, p.x);
        case 2: return float3(p.x, 1, p.y);
        case 3: return float3(p.x, -1, -p.y);
        case 4: return float3(p.x, -p.y, 1);
        default: return float3(-p.x, -p.y, -1);
    }
}
kernel void unroll(texture2d<half> pan [[texture(0)]], texture2d_array<half, access::write> out [[texture(1)]], uint3 id [[thread_position_in_grid]]) {
    float2 size = float2(out.get_width());
    float3 c = 0;
    for (int k = 0; k < 4; k++) {
        float3 d = normalize(cubeDir(id.z, (float2(id.xy) + float2(k & 1, k >> 1) * 0.5 + 0.25) / size));
        float3 w = float3(d.x, -d.z, d.y);                         // back to Z up
        float2 uv = float2(0.5 + atan2(w.x, w.y) / (2 * M_PI_F), 0.5 - asin(clamp(w.z, -1.0, 1.0)) / M_PI_F);
        c += float3(pan.sample(wrapped, uv, level(0)).rgb);
    }
    out.write(half4(half3(c / 4), 1), id.xy, id.z);
}
struct Soft { uint base; uint mip; uint mips; float size; };
kernel void soften(texturecube<half> src [[texture(0)]], texture2d_array<half, access::write> out [[texture(1)]], constant Soft &s [[buffer(0)]], uint3 id [[thread_position_in_grid]]) {
    float3 n = normalize(cubeDir(id.z, (float2(id.xy) + 0.5) / float(out.get_width())));
    float k = float(s.mip) / float(s.mips - 1), rough = k * k;     // lod = sqrt(rough)
    if (s.mip == 0) { out.write(src.sample(smooth, n, level(0)), id.xy, s.base + id.z); return; }
    float a = max(rough * rough, 0.0005);
    float3 up = abs(n.y) < 0.9 ? float3(0, 1, 0) : float3(1, 0, 0), t = normalize(cross(up, n)), b = cross(n, t);
    float3 c = 0; float w = 0;
    const uint N = 96;
    for (uint i = 0; i < N; i++) {
        float2 e = float2((i + 0.5) / N, fract(i * 0.6180339887));
        float phi = 2 * M_PI_F * e.y, ct = sqrt((1 - e.x) / (1 + (a * a - 1) * e.x)), st = sqrt(1 - ct * ct);
        float3 h = t * (st * cos(phi)) + b * (st * sin(phi)) + n * ct;
        float3 l = 2 * dot(n, h) * h - n;
        float nl = dot(n, l);
        if (nl <= 0) continue;
        float d = ct * ct * (a * a - 1) + 1, pdf = a * a / (M_PI_F * d * d) * 0.25;
        float lod = max(0.0, 0.5 * log2(6 * s.size * s.size / (4 * M_PI_F * N * pdf)) + 0.5);
        c += min(float3(src.sample(smooth, l, level(lod)).rgb), 40.0) * nl;
        w += nl;
    }
    out.write(half4(half3(c / max(w, 1e-4)), 1), id.xy, s.base + id.z);
}

// ---------------------------------------------------------------- dust in a beam: the projector's, and the torch's
struct BeamU { float4 at; float4 corner[4]; float4 color; };       // apex, four far corners, colour (w = where it starts)
struct BeamOut { float4 position [[position]]; float3 world; float2 st; float thick [[flat]]; };
vertex BeamOut beamVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant BeamU &b [[buffer(2)]]) {
    // Slices through the cone, facing the eye.
    // Closer together near the lens, where the cone is narrow and passes right overhead.
    float u = (float(k) + 0.5) / 40.0;
    float t = mix(b.color.w, 1.0, pow(u, 1.8));
    float3 c[4];
    for (int j = 0; j < 4; j++) c[j] = mix(b.at.xyz, b.corner[j].xyz, t);
    BeamOut o;
    o.world = c[i];
    o.position = f.viewProj * float4(o.world, 1);
    o.st = float2(i & 1, i >> 1) * 2 - 1;
    o.thick = 1.8 * pow(u, 0.8);
    return o;
}
fragment half4 beamFragment(BeamOut in [[stage_in]], constant Frame &f [[buffer(1)]], constant BeamU &b [[buffer(2)]]) {
    float3 p = in.world;
    float d = distance(p, b.at.xyz);
    float t = f.eye.w;
    float smoke = 0.62 + 0.24 * sin(p.x * 2.1 + t * 0.21 + 1.7 * sin(p.y * 0.9 - t * 0.13)) + 0.18 * sin(p.z * 4.3 - t * 0.17 + 2.0 * sin(p.x * 1.3 + t * 0.1));
    float2 rim = smoothstep(1.0, 0.45, abs(in.st));
    float edge = rim.x * rim.y * 1.35;
    float3 v = normalize(p - f.eye.xyz), l = normalize(p - b.at.xyz);
    float toward = 0.35 + 1.6 * pow(saturate(dot(v, -l)), 6.0) + 0.5 * pow(saturate(dot(v, l)), 4.0);
    float near = smoothstep(0.3, 4.5, distance(p, f.eye.xyz)) * in.thick;
    return half4(half3(b.color.rgb * smoke * edge * toward * near / (1 + d * 0.35) / 40.0), 1);
}
struct MoteOut { float4 position [[position]]; half3 c; float2 st; };
vertex MoteOut moteVertex(uint i [[vertex_id]], uint k [[instance_id]], constant Frame &f [[buffer(1)]], constant RoomU &r [[buffer(2)]], constant BeamU &b [[buffer(3)]], depth2d<float> shadow [[texture(11)]]) {
    MoteOut o;
    float3 h = hash3(k * 7 + 3), g = hash3(k * 7 + 9001);
    float3 span = float3(7, 7, 3.4), t = f.eye.w * (0.02 + 0.03 * g);
    float3 home = f.eye.xyz + float3(f.ahead.xy * 2.6, 0);
    float3 p = home + (fract((h * span + float3(t.x, sin(t.y * 9 + h.x * 20) * 0.3, t.z * -0.6) - home) / span) - 0.5) * span;
    float3 l = 0;
    float light = torchLight(p, f, shadow, l) * 0.9;
    float3 c = TORCH * light;
    if (b.color.w >= 0) {   // inside the projector's pyramid?
        float3 q = p - b.at.xyz, m = (b.corner[0].xyz + b.corner[1].xyz + b.corner[2].xyz + b.corner[3].xyz) / 4 - b.at.xyz;
        float s = dot(q, m) / dot(m, m);
        float3 off = q - m * s, x = (b.corner[1].xyz - b.corner[0].xyz) * 0.5 * s, z = (b.corner[2].xyz - b.corner[0].xyz) * 0.5 * s;
        if (s > 0.02 && s < 1 && abs(dot(off, x)) < dot(x, x) && abs(dot(off, z)) < dot(z, z)) c += b.color.rgb * 2.2;
    }
    c += r.air.rgb * dot(r.level.xyz, float3(0.3, 1, 0.4)) * 0.5;
    float4 a = f.viewProj * float4(p, 1);
    float2 s = float2((i & 1) ? 1.0 : -1.0, (i & 2) ? 1.0 : -1.0);
    if (a.w < 0.25 || dot(c, float3(1)) < 0.002) { o.position = float4(2, 2, 2, 1); o.c = 0; o.st = 0; return o; }
    float px = (0.0009 + 0.0012 * g.x) * f.ahead.w / a.w * f.size.y * 0.5, drawn = max(px, 0.9);
    a.xy += s * drawn * f.size.zw * 2 * a.w;
    o.position = a;
    o.st = s;
    o.c = half3(c * min(1.0, px * px / (drawn * drawn)) * 0.55 * (0.4 + 0.6 * sin(f.eye.w * (0.7 + g.y) + h.z * 30)) * smoothstep(0.25, 0.8, a.w));
    return o;
}
fragment half4 moteFragment(MoteOut in [[stage_in]]) {
    float r = dot(in.st, in.st);
    return half4(max(half3(0), in.c) * half(saturate(1 - r)), 1);
}

// ---------------------------------------------------------------- lens and film
vertex Full fullVertex(uint i [[vertex_id]]) {
    float2 p = float2((i << 1) & 2, i & 2);
    return { float4(p * 2 - 1, 0, 1), float2(p.x, 1 - p.y) };
}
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
struct NearBy { float4 a; float4 b; float4 much; };                                             // four corners, 0..1; how much, the picture's shape
static float beside(float2 p, constant NearBy &s) {                                               // how far outside the held thing, in heights of the picture
    float2 q[4] = {s.a.xy, s.a.zw, s.b.xy, s.b.zw}, k = float2(s.much.y, 1); float d = 9; bool in_ = true;
    for (int i = 0; i < 4; i++) { float2 a = q[i] * k, e = q[(i + 1) & 3] * k - a, w = p * k - a; d = min(d, length(w - e * saturate(dot(w, e) / dot(e, e)))); in_ = in_ && e.x * w.y - e.y * w.x > 0; }
    return in_ ? 0 : d;
}
fragment half4 filmFragment(Full in [[stage_in]], constant NearBy &soft [[buffer(5)]], constant Frame &f [[buffer(1)]], texture2d<half> scene [[texture(0)]], texture2d<half> bloom [[texture(1)]], texture3d<half> film [[texture(2)]], texture3d<half> next [[texture(3)]]) {
    float2 q = in.uv - 0.5;
    float dread = f.mood.x;
    float3 c = float3(scene.sample(smooth, in.uv).rgb);
    if (soft.much.x > 0.01) {
        float r = soft.much.x * smoothstep(0.13, 0.42, beside(in.uv, soft));
        if (r > 0.02) {
            float3 all = c; float turn = 6.2832 * hash1(uint(in.position.x) + uint(in.position.y) * 4099U);
            for (int i = 0; i < 14; i++) { float a = turn + i * 2.39996, q_ = sqrt((i + 0.5) / 14.0) * 0.0105 * r; all += min(float3(scene.sample(smooth, in.uv + q_ * float2(cos(a) / soft.much.y, sin(a))).rgb), 6.0); }
            c = all / 15;
        }
    }
    if (dread > 0.01) {   // the edges of sight pull apart a little
        float2 o = q * dot(q, q) * 0.012 * dread;
        c.r = float(scene.sample(smooth, in.uv + o).r);
        c.b = float(scene.sample(smooth, in.uv - o).b);
    }
    c = c * (1 - f.look.y) + float3(bloom.sample(smooth, in.uv).rgb) * f.look.y;
    c *= 1 - (0.5 + 0.9 * dread) * dot(q, q);
    float g = dot(c, float3(0.3, 0.59, 0.11));
    c = mix(c, float3(g), f.mood.z);
    uint2 px = uint2(in.position.xy);
    float k = hash1(px.x + px.y * 4099U + uint(f.eye.w * 24.0) * 7919U) + hash1(px.x * 3U + px.y * 8191U + uint(f.eye.w * 24.0) * 104729U) - 1.0;
    c *= 1 + k * f.look.z * (1 + dread);
    c *= f.mood.w;
    c += k * 0.0006;                                              // grain in the blacks too, as film has
    float3 e = saturate((log2(max(c, 1e-6)) + 11.0) / 17.0) * (47.0 / 48.0) + 0.5 / 48.0;
    float3 o = float3(film.sample(smooth, e).rgb);
    if (f.look.w > 0) o = mix(o, float3(next.sample(smooth, e).rgb), f.look.w);
    o *= 1 - f.mood.y;
    o += (hash1(px.x * 7U + px.y * 5003U) - 0.5) / 255.0;
    return half4(half3(o), 1);
}
