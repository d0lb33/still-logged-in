#pragma once
#include "sokol_gfx.h"
// A picture drawn smaller than the screen, made as large as the screen with its edges kept
// sharp: MetalFX, as in the native game. Elsewhere, on chips without it and in the iOS
// Simulator the picture is only stretched.
namespace enlarge {
#if defined(SOKOL_METAL)
extern bool wanted; // off to compare
// Where the large picture goes, or none. Again for every new size.
sg_image make(int w,int h,int wide,int high,sg_pixel_format format);
void draw(sg_image from,sg_image to); // between passes, every frame: without a picture it only lets go of old ones
#else
inline sg_image make(int,int,int,int,sg_pixel_format){return {};}
inline void draw(sg_image,sg_image){}
#endif
}
