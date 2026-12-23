#pragma once
#include "sokol_gfx.h"
#include "crash.hpp"
#include <cstdint>
#include <vector>

class CityGround;
// What a crash leaves in the street, ready to be drawn: posts that lean or lie,
// their broken ends, the holes they stood in, bits of cars, crumbs and coolant.
// Engine/Felled.swift and the drawing halves of city/Posts.swift and
// city/Shards.swift. Until something breaks nothing of this is in memory.
namespace felled {
struct Paint {int32_t color,shape;float tint[4],rough[4],more[4];}; // more: glow, metal in the picture, coat, dirt
struct Piece {uint32_t paint,first,count;};
struct Thing {
    sg_buffer verts{},indices{};
    const Paint* paints=nullptr;
    const Piece* pieces=nullptr;
    size_t count=0;
    float pose[3][4]={};            // rows; the last column is the place
    space::V3 home,middle;          // where its light is taken; the middle and size of what is seen
    float radius=0,lamp=0;
};
struct Mark {float at[3],kind,x[3],much,y[3],seed;}; // 10 crumbs, 11 coolant, 12 torn paving
// Once a frame, outside a pass. eye: whose picture it is.
void update(const CityGround& ground,space::V3 eye);
const std::vector<Thing>& things();
const std::vector<Mark>& marks();
sg_view texture(int32_t id);        // 0: none
sg_view spill();                    // crumbs, coolant, paving
void release();

struct Run {uint32_t tile,part,first,count;};
extern std::vector<Run> gone;       // out of the blocks now, in order
std::vector<Run> post(int lamp);    // where the post of a street lamp is in its block, by number in city.json
// Draws a part of a block without the posts that are out of it.
template<class Draw> void spans(const std::vector<Run>& out,int tile,size_t part,uint32_t first,uint32_t count,Draw draw){
    if(!out.empty())for(const auto& r:out)if(r.tile==uint32_t(tile) && r.part==part){
        if(r.first>first)draw(first,r.first-first);
        count-=r.first+r.count-first;first=r.first+r.count;
    }
    if(count)draw(first,count);
}
}
