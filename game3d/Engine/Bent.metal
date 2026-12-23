#include "Bent.h"

struct BentOut { float4 position [[position]]; float3 made; float3 world; float3 n; float3 home; float2 t; float2 l; uint probe [[flat]]; float clip [[clip_distance]] [1]; };
/// Writes the bent copy of a car's mesh. Only while its shape changes.
kernel void bendMesh(uint at [[thread_position_in_grid]], constant uint &first [[buffer(5)]], const device Vtx *v [[buffer(0)]], device packed_half3 *to [[buffer(1)]], const device uchar *soft [[buffer(2)]], constant HarmU &h [[buffer(3)]], const device Joint *q [[buffer(4)]]) {
    uint i = at + first;
    Vtx x = v[i];
    uint k = soft[i];
    if (!k || (k == 2 ? h.lock[1].w < 0.5 : k != 8 && !(k == 4 && h.look.y < 0.5) && !stirred(x.p, h, q, 1))) return;      // nothing it hangs on has moved
    to[i] = packed_half3(half3(float3(bentTo(x.p, k, h, q)) - float3(x.p)));      // only how far it has gone; which way it faces now is in the sheets that bendSkin writes: a pixel looks it up there
}
/// Writes one sheet of the skin's map: which way it faces, and what a pixel needs to know of its hurt (crease, worked, rubbed, how deep in a fold).
kernel void bendSkin(uint2 i [[thread_position_in_grid]], texture2d_array<float, access::write> way [[texture(0)]], texture2d_array<float, access::write> hurt [[texture(1)]], constant HarmU &h [[buffer(3)]], const device Joint *q [[buffer(4)]], constant int &leaf [[buffer(5)]]) {
    float2 size = float2(way.get_width(), way.get_height());
    float3 p = leafPoint(leaf, (float2(i) + 0.5) / size, h), c = FACING[leaf], a = leaf < 4 ? float3(0, 1, 0) : float3(1, 0, 0), b = cross(c, a);
    if (leaf == 1 ? h.hinge[0].w < 0.5 : !stirred(p, h, q, 2)) return;
    const float e = leaf == 1 ? 0.0022 : 0.0035;
    float3 to; float4 mark;
    Joint o = bentAt(p, h, q); o.worn.w = o.off.w;
    if (leaf == 1) {
        float edge, no;
        plateAt(p, h, edge);
        to = cross(plateAt(p + a * e, h, no) - plateAt(p - a * e, h, no), plateAt(p + b * e, h, no) - plateAt(p - b * e, h, no));
        mark = float4(edge, saturate(edge * 0.8), o.worn.z, 0);
    } else {
        // the frame's own bend, taken a little wider than the folds, which are sharp
        float3 out = outward(p, h), u = bentAt(p + a * 0.02, h, q).off.xyz - bentAt(p - a * 0.02, h, q).off.xyz, v = bentAt(p + b * 0.02, h, q).off.xyz - bentAt(p - b * 0.02, h, q).off.xyz;
        float no, ha = foldAt(p + a * e, o.worn, h, no) - foldAt(p - a * e, o.worn, h, no), hb = foldAt(p + b * e, o.worn, h, no) - foldAt(p - b * e, o.worn, h, no);
        to = cross(a + u / 0.04 + out * ha / (2 * e), b + v / 0.04 + out * hb / (2 * e));
        float edge, high = foldAt(p, o.worn, h, edge);
        mark = float4(edge * saturate(o.worn.x * 1.9 - 0.25), saturate(o.worn.x), o.worn.z, smoothstep(0.004, -0.03, high) * saturate(o.worn.x * 2.5));
    }
    float l = length(to);
    to = l > 1e-12 ? to / l : c;
    if (dot(to, c) < -0.9) to = c;
    way.write(float4(packWay(to), 0, 0), i, uint(leaf));
    hurt.write(saturate(mark), i, uint(leaf));
}
/// For the torch's shadow and for the rain, which only want to know where it is.
vertex float4 bentShadowVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant Node &node [[buffer(3)]], const device packed_half3 *gone [[buffer(8)]]) {
    return f.torchProj * (node.m * float4(float3(v[i].p) + float3(half3(gone[i])), 1));
}
vertex float4 bentLidVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant Node &node [[buffer(3)]], const device packed_half3 *gone [[buffer(8)]]) {
    return m * (node.m * float4(float3(v[i].p) + float3(half3(gone[i])), 1));
}
/// Whoever sits at the wheel keeps room for their head: what was close to the eye when the car was new hardly moves, for this eye only. e: the eye, in the car's own space.
static float3 roomy(float3 home, float3 gone, float3 e) {
    float sits = smoothstep(0.85, 0.62, abs(e.x)) * smoothstep(-0.9, -0.6, e.y) * smoothstep(1.3, 1.0, e.y) * smoothstep(0.85, 1.0, e.z) * smoothstep(1.46, 1.33, e.z);
    gone *= mix(1.0, smoothstep(0.55, 1.45, distance(home, e)), sits);
    // Doors and sills press in by a hand's breadth at most and do not climb: a door folded through the cabin would hide the road and the phone.
    float side = home.x < 0 ? -1.0 : 1.0, in = -gone.x * side, flank = sits * smoothstep(0.45, 0.60, abs(home.x)) * smoothstep(-1.0, -0.72, home.y) * smoothstep(1.5, 1.2, home.y);
    if (in > 0) gone.x = -side * mix(in, 0.13 * (1 - exp(-in / 0.13)), flank);
    if (gone.z > 0) gone.z = mix(gone.z, 0.04 * (1 - exp(-gone.z / 0.04)), flank);
    return gone;
}
/// The same as roomVertex, but remembers where each point was when the car was new: its lamps, its rain and its scratches are kept there.
vertex BentOut bentVertex(uint i [[vertex_id]], const device Vtx *v [[buffer(0)]], constant Frame &f [[buffer(1)]], constant uint &mirror [[buffer(2)]], constant Node &node [[buffer(3)]], const device packed_half3 *gone [[buffer(8)]], const device uchar *soft [[buffer(9)]]) {
    BentOut o;
    o.made = soft[i] ? float3(char3(v[i].n[0], v[i].n[1], v[i].n[2])) / 127.0 * (soft[i] == 2 ? 2.0 : 1.0) : float3(0);
    o.home = v[i].p;
    float3 e = transpose(float3x3(node.m[0].xyz, node.m[1].xyz, node.m[2].xyz)) * (f.eye.xyz - node.m[3].xyz), p = o.home + roomy(o.home, float3(half3(gone[i])), e);
    // From the seat a folded bonnet may be seen, but never hides the road: what stands up higher than that is pressed down, for this eye only.
    if (p.y < -0.62 && abs(e.x) < 0.7 && e.y > -0.80 && e.y < 1.2 && e.z > 0.95 && e.z < 1.36) {
        float most = e.z - 0.045 - 0.135 * (e.y - p.y) - 0.035 * smoothstep(0.0, 0.5, e.y - p.y);
        if (p.z > most) p.z = most + (p.z - most) * 0.10;
    }
    o.world = (node.m * float4(p, 1)).xyz;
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
