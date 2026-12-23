#pragma once
#include "sokol_gfx.h"

class Drive;
namespace vehicles { struct Car; }

// The player car's rain simulation. Call update once per frame, before any
// world or mirror pass. Its atlas is shared by the glass and interior shaders.
namespace glass {
void load(bool mobile);
void update(const Drive& drive, const vehicles::Car& car, float seconds, float rain, float windX, float windY);
void release();
sg_view waterSheet();
sg_view grime();                // hands and dust on the inside of the glass
sg_view waterSmaller();         // the same in a half, a quarter ... a sixteenth of the size
void blade(int k, float* endpoints);
}
