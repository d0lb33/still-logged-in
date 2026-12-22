#pragma once
#include "sokol_gfx.h"
#include "walk.hpp"

namespace street {
void load(sg_pixel_format outputFormat, bool mobile);
void draw(const Walk& camera, int width, int height, float time, sg_pass output);
void release();
}
