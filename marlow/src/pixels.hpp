#pragma once
#include "sokol_gfx.h"
#include <cstddef>
#include <cstdint>

// The browser gives a phone its pictures as 4x4 ASTC blocks, a quarter of the
// memory (tools/squeeze_web.py). Bit 30 of the count of sizes says so.
namespace pixels {
inline bool squeezed(uint32_t& levels){
    const bool yes=(levels&0x40000000u)!=0;
    levels&=~0x40000000u;
    return yes;
}
inline size_t bytes(uint32_t w,uint32_t h,bool squeezed){
    return squeezed?size_t(16)*((w+3)/4)*((h+3)/4):size_t(4)*w*h;
}
inline sg_pixel_format format(bool squeezed){return squeezed?SG_PIXELFORMAT_ASTC_4x4_RGBA:SG_PIXELFORMAT_RGBA8;}
}
