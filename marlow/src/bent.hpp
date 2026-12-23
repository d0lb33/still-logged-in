#pragma once
#include "sokol_gfx.h"
#include "crash.hpp"
#include <cstddef>

// The meshes of cars that have been in a crash: Engine/Bent.swift. A whole car
// knows nothing of this and is drawn by vehicles.cpp as ever. Once one is in
// crash::scene its kind's finer mesh comes from the disk, and whenever its
// metal moves two small passes write where each point went and which way the
// skin faces now.
namespace bent {
constexpr int bolted=10;                    // stiff things that are screwed to the body: joints 23 and up
constexpr int blocks=4;                     // of the engine, stiff too: joints 1 to 4 of the bay
struct Look {
    const crash::Hurt* hurt=nullptr;        // of this frame
    sg_buffer vertices{},indices{};
    sg_view places{},way{},hurts{};
    int across=1;                           // how wide the texture of places is
    float box[4]{},look[4]{},pane[4]{};
    // What lies under the bonnet: of the player's car only.
    sg_buffer bayVertices{},bayIndices{};
    sg_view bayPlaces{};
    const space::V3 *pivots=nullptr,*bayPivots=nullptr; // of what is bolted, and of the blocks
};
struct Art {sg_view crack,crumbs,scuffs,color,shape;};
struct Run {int first,count;};

void load();
void release();
void fold();                                // once a frame, outside any pass
const Look* of(int id);                     // null: draw it whole
const Art& art();
// What is to be drawn of it now. fine: the finer skin where it is bent.
const std::vector<Run>& runs(int id,bool bay,bool glass,bool fine);
std::size_t bytes();                        // on the GPU
int written();                              // how many cars the last fold() wrote
extern bool busy;                           // for the measurements: writes them all, every time
}
