#pragma once
#include "roads.hpp"
#include "edges.hpp"
#include "MarlowBridge.h"
namespace hud {
void load(sg_pixel_format outputFormat,bool mobile,bool native);
void release();
// dots: pixels in a point, 0 when nobody knows. safe: what the host says its edges take.
void size(int w,int h,float dots=0,const Edges* safe=nullptr);
void resetMap();
void scroll(float delta,float x,float y);
void mapContact(uintptr_t id,int phase,float nx,float ny);
// Once a frame, also while the map is up. real: seconds. black: how dark it is
// while the city changes round the player, 0 to 1. calm: nothing glides.
void tick(float real,float black,bool calm);
void draw(const Drive& d,const Roads& roads,MarlowState state,float time);
bool overMinimap(float nx,float ny);
inline bool heldAction(MarlowAction a){return a==MarlowHorn || a==MarlowRun || a==MarlowHandbrake;}
bool overControl(float nx,float ny,MarlowAction action);
bool pointer(float nx,float ny,bool down,bool open, MarlowAction* pressed=nullptr);
// The buttons with a finger on them light up until it lets go: a bit for each action.
void press(unsigned actions);
void toast(const std::string& text, float time);
}
