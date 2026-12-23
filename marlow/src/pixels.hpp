#pragma once
#include "sokol_gfx.h"
#include <cstddef>
#include <cstdint>

// Pictures as ASTC blocks, a quarter of the memory or less, for whatever chip reads them.
// The high bits of the count of sizes say what lies in the file: 30, 29 and 28 blocks of
// 4x4, 5x5 and 6x6 dots, 27 colours in sRGB, which the chip gives back linear as the plain
// pictures are, and 26 the native game's own blocks, already laid at the size this device
// shall have (tools/originals.py). Bit 30 alone is a plain picture squeezed by
// tools/squeeze_phone.py or tools/squeeze_web.py. Bit 23 beside 30 or 28: light of any strength.
// Plain pictures have four bytes a dot. Bit 25: light, as three nine-bit numbers and their
// exponent. Bit 24: two numbers of a byte each.
namespace pixels {
struct Form {
    uint32_t side=1;        // of a block, in dots
    bool srgb=false,original=false,bright=false,light=false,pair=false;
};
inline Form squeezed(uint32_t& levels){
    const Form f{levels&0x40000000u?4u:levels&0x20000000u?5u:levels&0x10000000u?6u:1u,(levels&0x08000000u)!=0,(levels&0x04000000u)!=0,
                 (levels&0x00800000u)!=0,(levels&0x02000000u)!=0,(levels&0x01000000u)!=0};
    levels&=~0x7f800000u;
    return f;
}
inline size_t bytes(uint32_t w,uint32_t h,Form f){
    return f.side>1?size_t(16)*((w+f.side-1)/f.side)*((h+f.side-1)/f.side):size_t(f.pair?2:4)*w*h;
}
inline sg_pixel_format format(Form f){
    switch(f.side){
        case 4:return f.bright?SG_PIXELFORMAT_ASTC_4x4_HDR:f.srgb?SG_PIXELFORMAT_ASTC_4x4_SRGBA:SG_PIXELFORMAT_ASTC_4x4_RGBA;
        case 5:return f.srgb?SG_PIXELFORMAT_ASTC_5x5_SRGBA:SG_PIXELFORMAT_ASTC_5x5_RGBA;
        case 6:return f.bright?SG_PIXELFORMAT_ASTC_6x6_HDR:f.srgb?SG_PIXELFORMAT_ASTC_6x6_SRGBA:SG_PIXELFORMAT_ASTC_6x6_RGBA;
        default:return f.light?SG_PIXELFORMAT_RGB9E5:f.pair?SG_PIXELFORMAT_RG8:SG_PIXELFORMAT_RGBA8;
    }
}
}
