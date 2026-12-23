// Somebody in a room behind a window. Included by City.metal, after roomAt. The rest is in Windows.swift
struct Stander { float4 at, how; };                                        // across, deep, turned aside -1..1, arm; seed, there, steps, tall
static float limb(float2 p, float2 a, float2 b, float ra, float rb) { float2 q = p - a, l = b - a; float h = saturate(dot(q, l) / dot(l, l)); return length(q - l * h) - mix(ra, rb, h); }
static float join(float a, float b, float k) { float h = saturate(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1 - h); }
/// How wide the clothes stand off the middle at a height: four places, straight between them.
static float cut(float y, float4 ys, float4 ws) { return y > ys.y ? mix(ws.y, ws.x, saturate((y - ys.y) / (ys.x - ys.y))) : y > ys.z ? mix(ws.z, ws.y, (y - ys.z) / (ys.y - ys.z)) : mix(ws.w, ws.z, saturate((y - ys.w) / (ys.z - ys.w))); }
struct Dressed { float out, skin, hair, lower, collar, sleeve; };          // how far outside; how much of each is there
/// p: metres, x across from the middle of the body, y up from the floor. Three people: 0 a jumper over a shirt, 1 a cardigan and a skirt, long hair, 2 heavy, an open jacket, little hair.
static Dressed dressed(float2 p, constant Stander &w) {
    int who = int(w.how.x * 2.999); float s = w.how.w / 1.72, aside = abs(w.at.z), front = 1 - aside, face = w.at.z < 0 ? -1.0 : 1.0, walk = sin(w.how.z * 4.5) * aside;
    p /= s; p.y -= 0.018 * abs(cos(w.how.z * 4.5)) * aside; p.x *= face; p.x += 0.006 * sin(w.how.z + w.how.x * 40) * p.y;
    float2 q = p; q.x += 0.0045 * sin(p.y * 41 + w.how.x * 50) + 0.003 * sin(p.y * 97 + p.x * 30);                                  // cloth does not hang straight
    float hem = who == 0 ? 0.985 : who == 1 ? 1.03 : 0.90; float4 ys = float4(1.36, 1.24, 1.08, hem);
    float4 ws = who == 0 ? float4(0.188, 0.186, 0.172, 0.182) : who == 1 ? float4(0.152, 0.158, 0.134, 0.168) : float4(0.205, 0.212, 0.226, 0.232); ws = mix(ws, ws * float4(0.52, 0.62, who == 2 ? 0.80 : 0.68, 0.70), aside);
    float rag = hem + 0.010 * sin(q.x * 38 + w.how.x * 20) - (who == 2 ? 0.05 * smoothstep(0.02, 0.10, abs(q.x)) * front : 0.0);
    float body = max((abs(q.x) - cut(q.y, ys, ws)) * 0.96, max(q.y - 1.40, rag - q.y)), sh = ws.x * 0.74 * mix(1.0, 0.35, aside), slope = 1.392 - 0.10 * abs(q.x);
    float top = length(float2(max(abs(q.x) - sh, 0.0), q.y - slope)) - 0.058; body = join(body, top, 0.035); body = join(body, limb(q, float2(0.01 * aside, 1.41), float2(0.018 * aside, 1.47), 0.068, 0.058), 0.03);
    // below the hem
    float low; if (who == 1) low = max((abs(q.x + 0.012 * sin(q.y * 9)) - mix(mix(0.205, 0.235, saturate((0.80 - q.y) / 0.35)), 0.138, saturate((q.y - 0.80) / 0.26)) * mix(1.0, 0.74, aside)) * 0.95, max(q.y - 1.06, 0.46 - q.y));
    else { float a = (who == 2 ? 0.112 : 0.094), h = 0.080 * front; low = min(limb(q, float2(-h, 0.96), float2(-h * 1.1 + 0.20 * walk, 0.07), a, 0.066), limb(q, float2(h, 0.96), float2(h * 1.1 - 0.20 * walk, 0.07), a, 0.066)); }
    // arms in their sleeves; a hand comes out of the cuff
    float r = who == 2 ? 0.064 : who == 1 ? 0.047 : 0.055, up = w.at.w, wide = ws.x + 0.010; float2 a0 = float2(wide * 0.86 * front, 1.345), e0 = mix(float2((wide + 0.052) * front - 0.012 + 0.08 * walk, 1.085), float2(wide + 0.120, 1.190), up), h0 = mix(float2((wide + 0.040) * front + 0.045 * aside + 0.17 * walk, 0.835 + 0.02 * walk), float2(wide + 0.085, 1.435), up);
    float2 a1 = float2(-a0.x, 1.345), e1 = float2(-(wide + 0.052) * front - 0.012 - 0.08 * walk, 1.085), h1 = float2(-(wide + 0.034) * front + 0.045 * aside - 0.17 * walk, 0.835);
    float cuff = who == 1 ? 0.45 : 0.90; float2 c0 = mix(e0, h0, cuff), c1 = mix(e1, h1, cuff); float sleeves = min(min(limb(q, a0, e0, r, r * 0.86), limb(q, e0, c0, r * 0.86, r * 0.80)), min(limb(q, a1, e1, r, r * 0.86), limb(q, e1, c1, r * 0.86, r * 0.80)));
    float bare = min(min(limb(p, c0, h0, 0.029, 0.026), limb(p, c1, h1, 0.029, 0.026)), min(limb(p, h0, h0 + (h0 - e0) * 0.20, 0.036, 0.026), limb(p, h1, h1 + (h1 - e1) * 0.20, 0.036, 0.026)));
    // the head
    float2 h = p - float2(0.032 * aside, 1.612); float head = (length(h / float2(mix(0.074, 0.088, aside), 0.110)) - 1) * 0.085; head = join(head, length(h - float2(0.018 * aside, -0.072)) - 0.048, 0.03); if (aside > 0.4) head = min(head, limb(h, float2(0.075, -0.004), float2(0.098, -0.024), 0.012, 0.009));
    head = min(head, limb(p, float2(0.004 * aside, 1.42), float2(0.016 * aside, 1.53), 0.056, 0.050));
    float tuft = 0.0022 * sin(atan2(h.x, h.y) * 7 + w.how.x * 9) + 0.0010 * sin(h.x * 130 + h.y * 60), hair = (length((h - float2(-0.020 * aside, who == 2 ? 0.012 : 0.028)) / float2(mix(who == 2 ? 0.080 : 0.087, 0.102, aside), who == 2 ? 0.098 : 0.106)) - 1) * 0.09 + tuft;
    if (who == 1) hair = min(hair, limb(h, float2(-0.045 * aside, -0.005), float2(-0.060 * aside, -0.185), 0.088, 0.074) + tuft * 1.5);
    float open = aside > 0.5 ? smoothstep(0.010, 0.032, h.x + 0.25 * h.y) : smoothstep(0.060, 0.046, length((h + float2(0, 0.022)) * float2(1, 0.75)));
    if (who == 2) open = max(open, smoothstep(0.035, 0.060, h.y));
    float cloth = min(min(body, sleeves), low); Dressed o; o.out = min(min(cloth, bare), min(head, hair)) * s;
    o.hair = smoothstep(0.012, -0.012, hair) * (1 - smoothstep(0.012, -0.006, head) * open); o.skin = max(smoothstep(0.007, -0.007, bare) * smoothstep(-0.006, 0.006, min(body, sleeves)), smoothstep(0.010, -0.010, head) * smoothstep(-0.010, 0.006, body));
    o.lower = smoothstep(-0.004, 0.006, min(body, sleeves)) * smoothstep(0.006, -0.004, low); o.collar = who == 1 ? 0.0 : smoothstep(0.012, 0.0, abs(abs(h.x) - 0.034 - 0.25 * (h.y + 0.20)) - 0.010) * step(-0.225, h.y) * step(h.y, -0.165) * front;
    o.sleeve = smoothstep(0.012, 0.0, abs(sleeves)) * smoothstep(0.0, -0.03, body); return o;
}
static float3 standing(float3 behind, float2 q, float3 d, float cell, constant Stander &w, texture2d<half> atlas) {
    if (w.how.y <= 0) return behind;
    float3 h = float3(q.x, q.y * 0.75, 0) + d * (w.at.y / max(d.z, 1e-3)); float2 p = float2(h.x - w.at.x, h.y) * 3.6; float px = max(length(fwidth(p)) * 0.7, 0.009);          // never sharper than old glass lets through
    if (abs(p.x) > 0.55 || p.y > 2.0) return behind;
    Dressed b = dressed(p, w); float cover = smoothstep(px, -px, b.out); if (cover <= 0) return behind;
    // the lamp is behind them: what one sees is a dark shape, a little of the room's light round its edge, and what the dirt on the pane spreads over it
    float3 round = 0; for (int i = 0; i < 4; i++) round += 0.25 * roomAt(float2(0.22 + 0.56 * float(i & 1), 0.42 + 0.40 * float(i >> 1)), float3(0, 0, 1), cell, atlas);
    round = mix(round, float3(dot(round, float3(0.3, 0.6, 0.1))), 0.65);
    int who = int(w.how.x * 2.999); float3 cloth = who == 0 ? float3(0.10, 0.13, 0.19) : who == 1 ? float3(0.20, 0.09, 0.09) : float3(0.13, 0.12, 0.10), below = who == 1 ? float3(0.07, 0.07, 0.09) : float3(0.06, 0.06, 0.075);
    float3 own = mix(cloth, below, b.lower); own = mix(own, float3(0.42, 0.40, 0.36), b.collar * 0.7); own *= 1 - 0.45 * b.sleeve; own = mix(own, who == 1 ? float3(0.27, 0.17, 0.12) : float3(0.36, 0.25, 0.19), b.skin); own = mix(own, who == 2 ? float3(0.16, 0.15, 0.14) : float3(0.055, 0.042, 0.035), b.hair);
    float deep = saturate(-b.out / 0.040), rim = (1 - deep) * (1 - deep), up = saturate((p.y - 1.0) / 0.6), fold = 0.90 + 0.10 * sin(p.x * 60 + 5 * sin(p.y * 11 + w.how.x * 9));
    float3 c = own * round * (0.55 + 0.9 * rim * (0.4 + 0.6 * up)) * mix(fold, 1.0, max(b.skin, b.hair)) + behind * 0.16 * rim + round * 0.035;
    return mix(behind, c, cover);
}
