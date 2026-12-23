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
    // To how far off it is drawn, 0: always. Grass has it below zero: it ends sooner on a warm phone.
    float reach() const {return info[3]<0?-info[3]:info[3];}
    bool thins() const {return info[3]<0;}
};
struct Tile {
    sg_buffer verts{},indices{};
    sg_image image{},lean{},worn{};
    sg_view light{},way{},age{}; // baked light, the direction it comes from, and what years have done: .r shade, .g shine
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
// deep: far inside a house, where none of the street can be seen.
void stream(const Drive& drive, bool wait, bool deep=false);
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
// How much of a block's file this phone reads. A few end with how much is
// enough for a small one: grass that is only there to be thick stands last.
struct Extent {uint32_t vertices,indices,parts;size_t points,list;}; // of the file: where the points and the corners begin
Extent extent(const std::vector<unsigned char>& geo,bool small);
}
