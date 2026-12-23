// Street lamps that are out. Their light is baked into the blocks with everybody else's; here their share of it is taken away again, shadows and all.
constant bool DARK [[function_constant(6)]];
struct DarkU { float4 at[6]; float4 way[6]; int4 n; };       // at.w: how much of it is gone. way: where a tall one points, w: 1 = tall
static float3 lost(float3 p, float3 n, constant DarkU &d, depthcube_array<float> seen) {
    constexpr sampler near(filter::linear, compare_func::less_equal);
    float3 sum = 0;
    for (int i = 0; i < d.n.x; i++) {
        float3 l = d.at[i].xyz - p;
        float r2 = dot(l, l);
        if (r2 > 900 || d.at[i].w <= 0) continue;
        float r = sqrt(r2), nl = dot(n, l) / r;
        if (nl <= -0.05) continue;
        bool tall = d.way[i].w > 0.5;
        float E = (saturate(nl) + 0.02) / (r2 + 0.01);
        if (tall) { float k = saturate((dot(-l / r, d.way[i].xyz) - 0.2588) / (0.7412 * 0.8)); E *= k * k * (3 - 2 * k); }
        float big = max3(abs(l.x), abs(l.y), abs(l.z)) - 0.05 - 0.008 * r, z = 26.0 * (big - 0.07) / (big * 25.93);
        float3 u = normalize(cross(l, abs(l.z) > 0.9 * r ? float3(1, 0, 0) : float3(0, 0, 1))), v = cross(u, l / r);
        float w = 0.010 * r, open = 0;
        for (int k = 0; k < 4; k++) open += seen.sample_compare(near, -l + (u * (k & 1 ? 1.0 : -1.0) + v * (k & 2 ? 1.0 : -1.0)) * w, uint(i), z, level(0)) * 0.25;
        // and a little of what its light threw back from the walls and the road
        sum += (tall ? float3(590, 285, 92) : float3(80, 25.5, 1.8)) * (E * open + 0.035 / (r2 + 9.0)) * d.at[i].w * smoothstep(900.0, 600.0, r2);
    }
    return sum;
}
/// What is left of the light e. Baked light is grainy, and a small rest of two large numbers is all grain: so it is brought down in proportion to what the street without that lamp would give here
/// (the coarse light of the air, which has forgotten the lamp already), unless clearly more than that is left over. street: the first two rows of the city's numbers.
static float3 without(float3 e, float3 p, float3 n, constant DarkU &d, depthcube_array<float> seen, constant float4 *street, texture2d_array<half> air) {
    float3 l = lost(p, n, d, seen);
    if (l.r <= 0) return e;
    float2 uv = (p.xy - street[0].xy) * street[0].zw;
    float up = saturate((p.z - street[2].w - 0.7) / 1.9);
    float3 k = n * n, a = 1e-6;
    int side[3] = {n.x > 0 ? 0 : 1, n.y > 0 ? 2 : 3, n.z > 0 ? 4 : 5};
    for (int i = 0; i < 3; i++) a += k[i] * mix(float3(air.sample(smooth, uv, side[i], level(0)).rgb), float3(air.sample(smooth, uv, 6 + side[i], level(0)).rgb), up);
    float3 rest = max(e * a / (a + l), e - l * 1.18), k3 = float3(0.3, 0.5, 0.2);
    // Of two large numbers' small rest neither the colour nor the last bit of brightness can be believed: both come from the street round about, as far as the lamp was what lit this place.
    float share = dot(l, k3) / dot(a + l, k3), low = dot(a, k3), y = dot(rest, k3);
    y = max(y, min(low * 0.8, dot(e, k3)) * share);
    return mix(rest, a * (y / max(low, 1e-6)), share);
}
