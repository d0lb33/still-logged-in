#pragma once
#include "sokol_gfx.h"

namespace rays {
// The panorama array is shared with the cars. Bind on every pipeline that
// includes local_rays.glsl, including when the runtime quality gate is off.
void load();
float first(int block); // the number of a block's first capture
// The two captures nearest to a place, and how much of the second.
void nearest(float x,float y,float z,float (&out)[3]);
void bind(sg_bindings& bindings, sg_view panoramas);
// What stands in the way of the player's headlamps, as headlamps.glsl asks for
// it. An empty view while they are off.
void headlamps(sg_view depth);
// A pipeline for that picture: only how far, pushed back a little. exact: not pushed. The
// rain lands on what such a picture shows, and has to land on top of it (cover()).
inline void caster(sg_pipeline_desc& p,bool exact=false){
    p.sample_count=1;
    p.colors[0].pixel_format=SG_PIXELFORMAT_NONE;
    p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
    p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
    if(!exact){p.depth.bias=1.5f;p.depth.bias_slope_scale=2;p.depth.bias_clamp=.01f;}
}
void release();
}
