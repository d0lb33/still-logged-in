#pragma once
#include "Room.h"

// Metal that has been in a crash. The frame of joints is Crush.swift's; Bent.swift sends it here. The same sums bend the mesh and say, for every point of the skin, what became of its paint.
struct HarmU {
    float4 row[16];          // of each row: y, and half the width low, middle and top; its w: top
    float4 tall[16];         // of each row: height low, middle, top, roof
    float4 wide[16];         // x: half the width of the roof there
    int4 info;               // rows, columns, first and last row with a roof
    float4 lamp[3];          // what is left of each: head left, head right, front indicators left, right; tail left, right, brake left, right; rear indicators left, right, spare, spare
    float4 crack[4];         // where a pane was hit, and how badly: windscreen, left, right, back
    float4x4 car;            // the car in the world
    float4 lock[2], hinge[2];   // the bonnet: how far its lock and its hinges went, in the middle, and how much more for each metre to the left; lock[0].w: seed
    float4 box;              // the skin laid flat: how long, how wide, where its sides begin, how high they are
    float4 look;             // how high front and back are; 1 = the player's own car, whose bonnet is a sheet by itself; from which y on something faces front or back; the height where up begins
    float4 arch;             // the front axle: y, z; half the width of the body
    float4 pane;             // glass: lowest, the windscreen's last y, half its width
};
struct Joint { float4 off; float4 worn; };      // where it went, how much it was worked; how much shorter the metal round it got along the car and across, how much it was rubbed, spare

struct Spot3 { int j, k, i; float3 f; };
static float3 mixed(float3 a, float3 b, float t) { return a + (b - a) * t; }
static Spot3 spotOf(float3 p, constant HarmU &h) {
    Spot3 s;
    int rows = h.info.x, nx = h.info.y;
    s.j = 0;
    while (s.j < rows - 2 && p.y > h.row[s.j + 1].x) s.j++;
    s.f.y = saturate((p.y - h.row[s.j].x) / max(h.row[s.j + 1].x - h.row[s.j].x, 1e-4));
    float4 z = mix(h.tall[s.j], h.tall[s.j + 1], s.f.y), w = float4(mix(h.row[s.j].yzw, h.row[s.j + 1].yzw, s.f.y), mix(h.wide[s.j].x, h.wide[s.j + 1].x, s.f.y));
    bool roof = s.j >= h.info.z - 1 && s.j <= h.info.w;
    s.k = p.z < z.y ? 0 : p.z < z.z || !roof ? 1 : 2;
    s.f.z = saturate((p.z - z[s.k]) / max(z[s.k + 1] - z[s.k], 1e-3));
    float half_ = mix(w[s.k], w[s.k + 1], s.f.z), u = clamp(p.x / max(half_, 0.05), -1.0, 1.0) * 0.5 + 0.5;
    float x = u * (nx - 1);
    s.i = min(int(x), nx - 2);
    s.f.x = x - s.i;
    // Nose and tail of any other car go as one: bumper, plate and lamps stay in front of the panel they are screwed to, however short the last stretch became.
    bool end = h.look.y < 0.5 && (s.j == 0 || s.j == rows - 2);
    if (end) s.f.y = s.j == 0 ? saturate((s.f.y - 0.62) / 0.38) : saturate(s.f.y / 0.38);
    s.f = mix(s.f, s.f * s.f * (3 - 2 * s.f), float3(0.85, h.look.y < 0.5 && (s.j < 2 || s.j > rows - 4) ? 0.0 : 0.85, 0.85));                        // sheet metal does not kink where the frame has its joints: the creases are foldAt's
    return s;
}
static int jointOf(int i, int j, int k, constant HarmU &h) {
    if (k < 3) return (j * 3 + k) * h.info.y + i;
    if (j < h.info.z || j > h.info.w) return (j * 3 + 2) * h.info.y + i;
    return h.info.x * 3 * h.info.y + (j - h.info.z) * h.info.y + i;
}
static Joint bentAt(float3 p, constant HarmU &h, const device Joint *q) {
    Spot3 s = spotOf(p, h);
    Joint o = {0, 0};
    for (int c = 0; c < 8; c++) {
        int a = c & 1, b = c >> 1 & 1, d = c >> 2;
        float w = (a ? s.f.x : 1 - s.f.x) * (b ? s.f.y : 1 - s.f.y) * (d ? s.f.z : 1 - s.f.z);
        const device Joint &n = q[jointOf(s.i + a, s.j + b, s.k + d, h)];
        o.off += n.off * w; o.worn += n.worn * w;
    }
    return o;
}
/// Has one of the joints round this place moved since it was last written? bit 1: the points, bit 2: the sheets.
static bool stirred(float3 p, constant HarmU &h, const device Joint *q, int bit) {
    Spot3 s = spotOf(p, h);
    int all = 0;
    for (int c = 0; c < 8; c++) all |= int(q[jointOf(s.i + (c & 1), s.j + (c >> 1 & 1), s.k + (c >> 2), h)].worn.w + 0.5);
    return (all & bit) != 0;
}
static float bentHash(float2 p) { float3 q = fract(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
static float bentNoise(float2 p) {
    float2 i = floor(p), f = fract(p); f = f * f * (3 - 2 * f);
    return mix(mix(bentHash(i), bentHash(i + float2(1, 0)), f.x), mix(bentHash(i + float2(0, 1)), bentHash(i + 1), f.x), f.y);
}
/// A sheet that gets shorter has to go somewhere: it stands up in folds. -1...1, steep and nearly straight between crests that are bent, not broken: no painted steel folds to a knife's edge.
static float pleat(float x) { return asin(0.975 * sin(x * 2 * M_PI_F)) / 1.3467; }
static float over(float x, float s) { return 0.5 * (x + sqrt(x * x + s * s)) - 0.5 * s * exp(-x * x / (s * s)); }      // what is above nothing, without a corner
/// Which way the skin can give at a place: up on top, sideways on the flanks. Depends on nothing but the place, so that two panels that meet stay together.
static float3 outward(float3 p, constant HarmU &h) {
    float x = p.x / h.arch.z, z = (p.z - 0.50) / (h.look.w - 0.50);
    return normalize(float3(x * (0.15 + abs(x * x * x)), 0, 0.12 + max(z, 0.0) * max(z, 0.0)));
}
/// How high the middle of the bonnet lies there.
static float topAt(float y) { return 0.848 + 0.086 * (y + 2.0); }
/// How high the folds stand here, in metres along outward(). One or two large ones that run askew and die away, small creases only where it was pressed hardest. edge: how near a crest is.
static float foldAt(float3 p, float4 worn, constant HarmU &u, thread float &edge) {
    float c = saturate(worn.x), d = saturate(worn.y), along = p.y, across = abs(p.x) + (p.z - 0.5) * 0.8;       // round the section
    float bend = bentNoise(float2(p.x * 1.9 + 7, p.z * 2.7 + along * 1.3)) - 0.5, h = 0;
    edge = 0;
    if (c > 0.004) {
        float s = 1 - c, deep = sqrt(max(0.0, 1 - s * s));                       // the height that keeps its length
        float there = smoothstep(0.22, 0.62, bentNoise(float2(along * 2.4 + 9, across * 2.1 + p.x * 1.7))), big = pleat(along / 0.41 + across * 0.62 + bend * 1.3);
        h += big * 0.41 * 0.25 * deep * 0.58 * (0.22 + 0.78 * there);
        float hard = smoothstep(0.20, 0.50, c) * smoothstep(0.45, 0.72, bentNoise(float2(along * 4.1 + 3, across * 3.3 + p.x))), fine = pleat(along / 0.145 - across * 1.9 + bend * 2.6);
        h += fine * 0.145 * 0.25 * deep * 0.36 * hard;
        edge = max(smoothstep(0.80, 1.0, abs(big)) * there, smoothstep(0.82, 1.0, abs(fine)) * hard * 0.7);
    }
    if (d > 0.004) { float s = 1 - d, w = across / 0.31 + along * 0.8 + bend; h += sin(w * 2 * M_PI_F) * 0.024 * sqrt(max(0.0, 1 - s * s)); }
    h *= 1 - 0.75 * smoothstep(0.50, 0.36, length(float2(p.y - u.arch.x, p.z - u.arch.y))) * step(u.arch.z * 0.52, abs(p.x));      // a wheel arch is a stiff edge, turned in twice
    if (u.look.y < 0.5) {      // the bumper's end pushes the wing back: long before it crumples it kinks over the wheel, where it is narrowest
        float push = p.x > 0 ? u.hinge[1].x : u.hinge[1].y, g = smoothstep(0.05, 0.20, push) * (1 - 0.7 * smoothstep(0.10, 0.35, c)) * smoothstep(0.72, 0.92, abs(p.x) / u.arch.z) * smoothstep(u.arch.y + 0.24, u.arch.y + 0.36, p.z);
        if (g > 0.001) {
            float t = along - u.arch.x - 0.03 - (p.z - 0.72) * 0.55 - bend * 0.10, a = t / 0.055, b = (t - 0.13) / 0.085, e = (t + 0.13) / 0.085;
            h += g * (0.036 * exp(-a * a) - 0.034 * exp(-b * b) - 0.022 * exp(-e * e)); edge = max(edge, g * smoothstep(0.75, 1.0, exp(-a * a)) * 0.6);
        }
    }
    if (u.look.y < 0.5) h *= 1 - 0.8 * smoothstep(u.pane.x, u.pane.x + 0.12, p.z) * step(u.arch.w, p.y);      // pillars and window frames are box sections: they lean, they do not pleat
    h += (bentNoise(float2(along, across) * 7.0) - 0.5) * 0.016 * saturate(saturate(worn.w) * 1.6);      // dents of no particular kind
    return h;
}

/// The bonnet is one stiff sheet, held in front by its lock and at the back by its hinges. Pushed together it keeps its length: it breaks along a ridge into flat pieces, its edges come out of the wings, and what is too long for that crumples behind the lock.
/// `crease` comes back as how near a sharp fold is.
constant float LOCK = -2.10, HINGE = -0.70;
struct Fold { float2 a, top, b; float less, spare, zone, ridge, l1, full; };        // the sheet at one place across: lock, ridge, hinges, seen from the side
static Fold foldOf(float side, constant HarmU &h) {
    Fold o;
    float x = side * 0.75, hit = h.lock[1].y > 0 ? 1.0 : -1.0;
    float2 a0 = float2(LOCK, topAt(LOCK)), b0 = float2(HINGE, topAt(HINGE));
    o.a = a0 + (h.lock[0].xyz + h.lock[1].xyz * x).yz; o.b = b0 + (h.hinge[0].xyz + h.hinge[1].xyz * x).yz;
    o.full = length(b0 - a0);
    float now = min(distance(o.a, o.b), o.full), cap = 0.23 + 0.04 * side * hit;
    o.less = o.full - now;
    float q = min(1.0, sqrt(now * now + 4 * cap * cap) / o.full);
    o.spare = (1 - q) * o.full; o.zone = max(0.66, o.spare * 1.9);
    o.ridge = (0.57 + (bentHash(float2(side * 3.7 + 1, h.lock[0].w * 17)) - 0.5) * 0.13) * o.full;
    o.l1 = max(o.ridge - o.spare, 0.08);
    float l2 = o.full - o.ridge, d = max(now, abs(o.l1 - l2) + 0.01), c = clamp((o.l1 * o.l1 + d * d - l2 * l2) / (2 * o.l1 * d), -1.0, 1.0), s = sqrt(1 - c * c) * smoothstep(0.0, 0.05, o.less);
    float2 e = (o.b - o.a) / max(length(o.b - o.a), 1e-3);
    o.top = o.a + (e * c + float2(-e.y, e.x) * s) * o.l1;
    return o;
}
static float3 plateAt(float3 p, constant HarmU &h, thread float &crease) {
    // Worked out at a few places across; between them the sheet turns gently from one to the next.
    const float at_[5] = {-1.08, -0.44, 0.10, 0.52, 1.08};
    float x = p.x, side = clamp(x / 0.75, -1.07, 1.07), seed = h.lock[0].w, t = (p.y - LOCK) / (HINGE - LOCK);
    int i = side < at_[1] ? 0 : side < at_[2] ? 1 : side < at_[3] ? 2 : 3;
    float m = (side - at_[i]) / (at_[i + 1] - at_[i]);
    m = mix(m, m * m * (3 - 2 * m), 0.75);
    Fold u = foldOf(at_[i], h), v = foldOf(at_[i + 1], h);
    float full = u.full, w = t * full, less = mix(u.less, v.less, m), spare = mix(u.spare, v.spare, m), zone = mix(u.zone, v.zone, m), l1 = mix(u.l1, v.l1, m), ridge = mix(u.ridge, v.ridge, m);
    float2 a = mix(u.a, v.a, m), top = mix(u.top, v.top, m), b = mix(u.b, v.b, m);
    float up0 = p.z - mix(topAt(LOCK), topAt(HINGE), t), k = smoothstep(0.012, 0.05, less);
    float hurt = saturate(abs(h.lock[1].y) * 3.0), hit = h.lock[1].y > 0 ? 1.0 : -1.0;
    float wide = w - spare * clamp(w / zone, 0.0, 1.0);
    // The ridge is a bend with a radius, not an edge: a short arc from one flat to the other.
    const float R = 0.028;
    float2 da = (top - a) / l1, db = (b - top) / max(full - ridge, 1e-3), dir = da, at = a + da * wide;
    float past = wide - l1;
    if (past > R) { dir = db; at = top + db * past; }
    else if (past > -R) { float q = (past + R) / (2 * R); at = mix(mix(top - da * R, top, q), mix(top, top + db * R, q), q); dir = mix(da, db, q); }
    crease = k * smoothstep(0.022, 0.0, abs(past)) * 0.8;
    float lift = 0, f = past / full;
    for (int j = 0; j < 2; j++) {                                              // two shallow dents on the ridge, where it could not make up its mind
        float r = bentHash(float2(j * 7.1 + 2, seed * 13)), c = -0.40 + j * 0.80 + (r - 0.5) * 0.30, g = saturate(1 - length(float2((f - 0.03) / (0.09 + 0.05 * r), (side - c) / (0.24 + 0.16 * r))));
        lift -= g * g * (3 - 2 * g) * (0.020 + 0.020 * r);
    }
    float slant = hit * side - 0.10 - (w / ridge - 0.30) * 0.9;                // the corner that was struck is folded down along a slant
    lift -= over(slant, 0.10) * 0.075 * hurt * smoothstep(ridge, ridge * 0.7, w);
    float press = abs(x) - (0.325 + (p.y + 2.2) * 0.085);                      // the stamped line is the weakest: outside it the sheet hangs a little
    lift -= over(press, 0.03) * 0.11 * saturate(1 - abs(f) * 1.6);
    lift += over(t - 0.84, 0.03) * full * 0.30 * (1 - min(abs(side), 1.0)) * saturate(less * 5);      // the back edge bows up between its hinges
    if (spare > 0.004) {
        // What is too long stands up in two buckles: the first at the corner that was struck, the second further back and mostly on the other side. They run askew and die away.
        float s = side * hit, wave = bentNoise(float2(side * 1.6 + 5, w * 2.0 + seed * 9)) - 0.5, ends = smoothstep(0.0, 0.10, w);
        float2 c = float2(0.20 + 0.10 * s + wave * 0.12, 0.50 - 0.15 * s - wave * 0.16), r = float2(0.17 + 0.03 * s, 0.19), part = float2(0.42 + 0.58 * smoothstep(-0.9, 0.5, s), 1 - 0.85 * smoothstep(-0.5, 0.8, s));
        for (int j = 0; j < 2; j++) {
            float e = spare * (j ? 0.30 : 0.50) * part[j] * 0.5, high = sqrt((r[j] + e) * (r[j] + e) - r[j] * r[j]), g = (w - c[j]) / r[j];
            high = 0.115 * (1 - exp(-high / 0.115));
            g = saturate(1 - (sqrt(g * g + 0.012) - 0.11) / 0.93);
            lift += mix(g, g * g * (3 - 2 * g), 0.5) * high * ends;
            crease = max(crease, smoothstep(0.86, 1.0, g) * saturate(high * 14) * ends * (j ? 0.6 : 1.0));
        }
        float2 q = float2((side - 0.72 * hit) * 0.75, w - 0.10);                // and small creases only where it was struck
        float near = exp(-dot(q, q) / 0.075) * hurt, z = w / 0.12 - side * hit * 1.7 + wave * 2.2, g = pleat(z);
        lift += g * 0.0085 * near * ends; crease = max(crease, smoothstep(0.80, 1.0, abs(g)) * near * 0.8);
    }
    lift += (bentNoise(p.xy * 5.0 + seed) - 0.5) * 0.005 * k;                  // no sheet stays quite flat
    lift = lift * k + up0;
    if (less < 0.004) dir = b - a;
    dir /= max(length(dir), 1e-4);
    float2 z = at + float2(-dir.y, dir.x) * lift;
    return float3(x + mix((h.lock[0].xyz + h.lock[1].xyz * x).x, (h.hinge[0].xyz + h.hinge[1].xyz * x).x, t), z);
}
/// Whatever stands in the cabin stays inside: behind the pressed-in tail and between the pressed-in sides.
static float3 within(float3 to, float3 p, constant HarmU &h, const device Joint *q) {
    if (h.look.y > 0.5) return to;
    int last = h.info.x - 1; float end = h.row[last].x;
    if (p.y > 0) to.y = min(to.y, end + bentAt(float3(p.x, end, p.z), h, q).off.y - 0.17);
    int j = 0; while (j < last - 1 && p.y > h.row[j + 1].x) j++;
    float wide = mix(h.row[j].w, h.row[j + 1].w, saturate((p.y - h.row[j].x) / max(h.row[j + 1].x - h.row[j].x, 1e-4))), side = p.x < 0 ? -1.0 : 1.0, most = wide + bentAt(float3(side * wide, p.y, p.z), h, q).off.x * side - 0.09;
    if (abs(p.x) < wide - 0.09) to.x = side * min(to.x * side, max(most, 0.1));
    return to;
}
static float3 bentTo(float3 p, uint soft, constant HarmU &h, const device Joint *q) {
    if (soft == 8) {                                                       // the shelf and the backs of the seats: when the shell twists and sinks they sink with it, or they come out through the wing
        float down = min(bentAt(p, h, q).off.z, bentAt(float3(p.x < 0 ? -h.arch.z : h.arch.z, p.y, p.z), h, q).off.z);
        return within(p + float3(0, 0, (min(down, 0.0) - 0.030 * smoothstep(0.0, -0.02, down)) * smoothstep(0.45, 0.80, p.z)), p, h, q);
    }
    if (soft == 5) {                                                       // a bumper goes where the wall behind it goes, and stays in front of it
        float3 c = float3(clamp(p.x, -0.812, 0.812), clamp(p.y, -2.208, 2.208), p.z), d = p - c, s;
        const float e = 0.05;
        float no, end = c.y < 0 ? -1.0 : 1.0;
        Joint b = bentAt(c, h, q);
        d.xy *= mix(1.0, 0.45, smoothstep(0.05, 0.45, max(b.worn.x, b.worn.y)));      // pressed flat against it
        float3 to = c + b.off.xyz + outward(c, h) * foldAt(c, float4(b.worn.xyz, b.off.w), h, no);
        if (abs(d.y) > 0.001 || abs(d.x) < 0.001) {
            s = float3(2 * e, 0, 0) + bentAt(c + float3(e, 0, 0), h, q).off.xyz - bentAt(c - float3(e, 0, 0), h, q).off.xyz;
            s = normalize(float3(max(s.x, 0.01), s.y, 0));
            to += s * d.x + float3(-s.y, s.x, 0) * (d.y + end * 0.012);
        } else {
            s = float3(0, 2 * e, 0) + bentAt(c + float3(0, e, 0), h, q).off.xyz - bentAt(c - float3(0, e, 0), h, q).off.xyz;
            s = normalize(float3(s.x, max(s.y, 0.01), 0));
            to += float3(s.y, -s.x, 0) * (d.x + sign(p.x) * 0.012);
        }
        return to + float3(0, 0, d.z);
    }
    if (soft == 2) { float no; return plateAt(p, h, no); }
    float3 at = p;
    if (soft == 7 || (soft == 4 && h.look.y < 0.5)) at.y = p.y < 0 ? max(p.y - 0.14, h.row[0].x) : min(p.y + 0.14, h.row[h.info.x - 1].x);     // what lies behind the skin goes in at least as far
    Joint b = bentAt(at, h, q);
    b.worn.w = b.off.w;
    float no;
    float high = foldAt(p, b.worn, h, no);
    if (soft == 4) {                                                       // what stood behind the skin stays behind it, however flat the corner was pressed
        float c = saturate(max(b.worn.x, b.worn.y));
        return within(p + b.off.xyz + outward(p, h) * (h.look.y < 0.5 ? min(high, high * 0.4) - 0.022 * smoothstep(0.004, 0.03, length(b.off.xyz)) : high * 0.4) + normalize(float3(-p.x, p.y < 0 ? 0.55 : -0.55, 0)) * smoothstep(0.02, 0.5, c) * 0.15, p, h, q);
    }
    // 6: screwed on from outside, so it stays outside. 7: the dark lining behind the gaps, which must not come through.
    if (soft > 5) p.y += (p.y < 0 ? -1.0 : 1.0) * (soft == 6 ? 0.014 : -0.030) * saturate(max(b.worn.x, b.worn.y) * 6 + length(b.off.xy) * 8);
    return p + b.off.xyz + outward(p, h) * high;
}
static float2 packWay(float3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); return n.z >= 0 ? n.xy : (1 - abs(n.yx)) * select(float2(-1), float2(1), n.xy >= 0); }
static float3 openWay(float2 e) { float3 n = float3(e, 1 - abs(e.x) - abs(e.y)); if (n.z < 0) n.xy = (1 - abs(n.yx)) * select(float2(-1), float2(1), n.xy >= 0); return normalize(n); }
// The skin of the car laid flat, in six sheets: from above, the bonnet by itself, left, right, front, back. bendSkin writes there which way each spot faces now and how it was hurt; a pixel only looks it up.
constant float3 FACING[6] = {float3(0, 0, 1), float3(0, 0, 1), float3(1, 0, 0), float3(-1, 0, 0), float3(0, -1, 0), float3(0, 1, 0)};
static int leafOf(float3 home, float3 made, constant HarmU &h) {
    if (dot(made, made) > 2.25) return 1;
    float3 a = abs(made);
    if (a.y > a.x && a.y > a.z && abs(home.y) > h.look.z) return made.y < 0 ? 4 : 5;
    return a.x > a.z ? (home.x > 0 ? 2 : 3) : 0;
}
static float2 leafAt(int leaf, float3 p, constant HarmU &h) {
    return leaf == 0 ? float2(p.y / h.box.x + 0.5, p.x / h.box.y + 0.5) : leaf == 1 ? float2((p.y + 2.20) / 1.60, p.x / 1.60 + 0.5) : leaf < 4 ? float2(p.y / h.box.x + 0.5, (p.z - h.box.z) / h.box.w) : float2(p.x / h.box.y + 0.5, (p.z - h.box.z) / h.look.x);
}
static float3 leafPoint(int leaf, float2 u, constant HarmU &h) {
    if (h.look.y < 0.5) {                                                   // any other car: its frame says where its skin is
        float3 p = float3((u.y - 0.5) * h.box.y, (u.x - 0.5) * h.box.x, h.box.z + u.y * h.box.w);
        if (leaf > 3) return float3((u.x - 0.5) * h.box.y, (leaf == 4 ? -0.5 : 0.5) * h.box.x + (leaf == 4 ? 0.05 : -0.05), h.box.z + u.y * h.look.x);
        int j = 0;
        while (j < h.info.x - 2 && p.y > h.row[j + 1].x) j++;
        float t = saturate((p.y - h.row[j].x) / max(h.row[j + 1].x - h.row[j].x, 1e-4)), wide = mix(h.row[j].w, h.row[j + 1].w, t), over_ = mix(h.wide[j].x, h.wide[j + 1].x, t), top = mix(h.tall[j].z, h.tall[j + 1].z, t), roof = mix(h.tall[j].w, h.tall[j + 1].w, t);
        if (leaf < 2) return float3(p.x, p.y, mix(top, roof, saturate((wide - abs(p.x)) / max(wide - over_, 0.03))));
        return float3((leaf == 2 ? 1.0 : -1.0) * mix(wide, over_, saturate((p.z - top) / max(roof - top, 0.05))), p.y, p.z);
    }
    if (leaf == 0) { float x = (u.y - 0.5) * 1.76, y = (u.x - 0.5) * 4.84; return float3(x, y, y < -0.62 ? topAt(y) : y > 1.5 ? 0.93 : mix(0.93, 1.40, smoothstep(0.80, 0.60, abs(x)))); }
    if (leaf == 1) { float y = u.x * 1.60 - 2.20; return float3((u.y - 0.5) * 1.60, y, topAt(y)); }
    if (leaf < 4) { float z = 0.15 + u.y * 1.30; return float3((leaf == 2 ? 1.0 : -1.0) * (z < 0.92 ? 0.85 : mix(0.80, 0.62, saturate((z - 0.92) / 0.45))), (u.x - 0.5) * 4.84, z); }
    return float3((u.x - 0.5) * 1.76, leaf == 4 ? -2.26 : 2.26, 0.15 + u.y * 0.90);
}
constexpr sampler leafed(filter::linear, address::clamp_to_edge);
/// Which way the bent skin faces: the way it faced, turned as the sheet there has turned.
static float3 bentNormal(float3 home, float3 made, float3 n, constant HarmU &h, texture2d_array<float> skin) {
    if (dot(made, made) < 0.2) return n;                                    // a wheel, a mirror: stiff
    int leaf = leafOf(home, made, h);
    float3 c = FACING[leaf], to = openWay(skin.sample(leafed, leafAt(leaf, home, h), leaf).rg), m = normalize(made), v = cross(c, to);
    float k = dot(c, to);
    m = m * k + cross(v, m) + v * dot(v, m) / max(1 + k, 0.05);
    return normalize((h.car * float4(m, 0)).xyz);
}
