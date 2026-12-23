#include "Room.h"

// Moves the points of somebody who sits: arms, hands and every finger by their bones, and the sleeves by what real cloth did in the positions it was tried in. See Limbs.swift, things/_sam_moves.py.
struct LimbPoint { uint i; uchar b[4]; uchar w[4]; float side; };
struct LimbFold { packed_half3 p; char n[4]; };
struct LimbU { uint points, folds, hand, pad; float4 share[8]; float4 lift; };          // share[k]: how much of position k the right and the left arm are in
struct LimbBone { float4 q, d; };                                                      // a turn and a way, as one (dual quaternion, x y z w)

static float3 spun(float4 q, float3 v) { return v + 2 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }

kernel void limbs(uint at [[thread_position_in_grid]], const device Vtx *from [[buffer(0)]], device Vtx *to [[buffer(1)]], const device LimbPoint *points [[buffer(2)]], const device LimbFold *folds [[buffer(3)]], const device LimbBone *bones [[buffer(4)]], constant LimbU &u [[buffer(5)]]) {
    LimbPoint a = points[at];
    Vtx v = from[a.i];
    float3 p = v.p, n = float3(char3(v.n[0], v.n[1], v.n[2])) / 127.0;
    float4 q = 0, d = 0, one = bones[a.b[0]].q;
    float hand = 0;
    for (int k = 0; k < 4; k++) {
        float w = float(a.w[k]) / 255.0; if (w <= 0) continue;
        LimbBone b = bones[a.b[k]]; float s = dot(b.q, one) < 0 ? -w : w;
        q += b.q * s; d += b.d * s;
        if (a.b[k] >= u.hand || a.b[k] == 5 || a.b[k] == 10) hand += w;
    }
    float l = 1 / length(q); q *= l; d *= l;
    if (a.side >= 0) for (uint k = 0; k < u.folds; k++) {
        float s = mix(u.share[k].x, u.share[k].y, a.side); if (s < 0.002) continue;
        LimbFold f = folds[k * u.points + at];
        p += float3(half3(f.p)) * s; n += float3(char3(f.n[0], f.n[1], f.n[2])) / 63.5 * s;
    }
    v.p = spun(q, p) + 2 * (q.w * d.xyz - d.w * q.xyz + cross(q.xyz, d.xyz));
    n = normalize(spun(q, n));
    v.n[0] = char(round(n.x * 127)); v.n[1] = char(round(n.y * 127)); v.n[2] = char(round(n.z * 127));
    v.n[3] = char(127 * saturate(hand * (a.b[0] >= u.hand + 17 || (a.b[0] >= 6 && a.b[0] <= 10) ? u.lift.y : u.lift.x)));      // out of the lap, a hand is no longer in the shade it was painted with
    to[a.i] = v;
}
