#pragma once
#include "crash.hpp"
#include <vector>

class CityGround;
// Street lamps that are out. Their light is baked into the blocks and the air
// with everybody else's; here is which are gone, and what the air has left.
// Engine/Dark.swift and City.lamp() of the native game, without the pictures.
namespace dark {
struct Lamp {
    int post=-1;                    // number in city.json's posts; -1: nobody
    space::V3 at,way;
    bool tall=false,fresh=false;    // fresh: its look round is still to be taken
    float gone=0;                   // 0 burns, 1 is dark
};
constexpr int most=6;
// crash::scene.deadLamps, once a frame before anything is drawn.
void update(const CityGround& ground,space::V3 eye);
// The six whose light is taken off the walls again, each in its place.
Lamp* lamps();
bool any();
// Only what such a lamp reaches pays for it.
bool reaches(float x0,float y0,float x1,float y1);
// The burner that stands here is out.
bool off(float x,float y,float z);
// The light in the air as v-air.bin has it, without them. Null while all burn.
const float* air();
int version();                      // counts up with every change of the air
void release();
}
