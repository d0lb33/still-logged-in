#pragma once
#include "sokol_gfx.h"
#include "roads.hpp"
namespace street {
void configure(sg_desc& desc);
void load(sg_pixel_format outputFormat, bool mobile);
void draw(const Drive& drive, const Roads& roads, int width, int height, float time,
          sg_pass output, bool wait=false, void (*overlay)()=nullptr,bool paused=false);
void setUltra(bool enabled);
bool isUltra();
int renderWidth();
sg_view fingerMask();
void release();
}
