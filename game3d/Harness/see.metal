#include <metal_stdlib>
using namespace metal;
struct Out { float4 position [[position, invariant]]; };
vertex Out at(uint i [[vertex_id]], const device char *v [[buffer(0)]], constant float4x4 &m [[buffer(1)]], constant uint &step [[buffer(2)]]) {
    return { m * float4(float3(*(const device packed_float3 *)(v + i * step)), 1) };
}
[[early_fragment_tests]] fragment void mark(uint t [[primitive_id]], const device uint *part [[buffer(0)]], device uchar *seen [[buffer(1)]]) { seen[part[t]] = 1; }
