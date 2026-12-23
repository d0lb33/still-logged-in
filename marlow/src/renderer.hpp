#pragma once
#include "sokol_gfx.h"
#include "roads.hpp"
namespace street {
void configure(sg_desc& desc);
// Everything at once, or in four parts (0 to 3) for a browser that cannot hold all the files together.
void load(sg_pixel_format outputFormat, bool mobile, int part=-1);
void draw(const Drive& drive, const Roads& roads, int width, int height, float time,
          sg_pass output, bool wait=false, void (*overlay)()=nullptr,bool paused=false);
void setUltra(bool enabled);
bool isUltra();
int renderWidth();
void release();
}
