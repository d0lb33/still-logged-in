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
    sg_image image{},lean{};
    sg_view light{},way{}; // baked light, and the direction it comes from
    std::vector<Surface> parts;
    float distance=0;
    bool detailed=false;
    int index=0;           // place in the city's list of blocks
    std::vector<uint8_t> sight;        // s_NAME.bin: which parts are seen from each 4 m of ground
    const uint8_t* seen[2]={};         // the sets for the two places look() was given; null: draw it all
    bool inSight(size_t part) const {
        return !seen[0] || !seen[1] || ((seen[0][part>>3]|seen[1][part>>3])>>(part&7)&1);
    }
};
void load(bool mobile);
void stream(const Drive& drive, bool wait);
// Before each picture: leave out what can be seen from neither place.
void look(float ax,float ay,float bx,float by);
const std::vector<const Tile*>& visible();
std::vector<const Tile*> close(); // every block that is here in full, seen or not
sg_view material(unsigned id);
void need(unsigned id);          // reads a material no block near by has brought
const char* name(int index);     // of a block, by Tile::index
struct Box {float x0,y0,x1,y1;};
Box box(int index);
void release();
int resident();
}
