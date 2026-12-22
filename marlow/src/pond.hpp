#pragma once
#include "sokol_gfx.h"

class Drive;
class Roads;

namespace pond {
// A 24 m square moving window over a stationary water field. Call once per
// frame outside the world passes, before reading view() in the road shader.
void load(bool mobile);
void update(const Drive&, const Roads&, float time, sg_view water, sg_view terrain,
            float stepX, float stepY, float stepTime);
// RG: water gradient, B: vertical displacement (metres), A: foam fraction.
// Sample with a wrapping sampler at world.xy / 24, fade the window edges.
sg_view view();
void release();
}
