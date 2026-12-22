#pragma once
#include "sokol_gfx.h"
#include "drive.hpp"
#include <vector>
#include <cstdint>

namespace blocks {
struct Surface {
    uint32_t first,count,color,shape;
    float tint[4],rough[4],info[4],lo[3],hi[3];
    int kind() const {return int(tint[3]);}
};
struct Tile {
    sg_buffer verts{},indices{};
    sg_image image{};
    sg_view light{};
    std::vector<Surface> parts;
    float distance=0;
    bool detailed=false;
};
void load(bool mobile);
void stream(const Drive& drive, bool wait);
const std::vector<const Tile*>& visible();
sg_view material(unsigned id);
void release();
int resident();
}
