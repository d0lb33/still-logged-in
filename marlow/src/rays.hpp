#pragma once
#include "sokol_gfx.h"

namespace rays {
// The panorama array is shared with the cars. Bind on every pipeline that
// includes local_rays.glsl, including when the runtime quality gate is off.
void load();
void bind(sg_bindings& bindings, sg_view panoramas);
void release();
}
