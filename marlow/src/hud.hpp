#pragma once
#include "roads.hpp"
#include "MarlowBridge.h"
namespace hud {
void load(sg_pixel_format outputFormat,bool mobile,bool native);
void release();
void size(int w,int h);
void resetMap();
void scroll(float delta,float x,float y);
void mapContact(uintptr_t id,int phase,float nx,float ny);
void draw(const Drive& d,const Roads& roads,MarlowState state,float time);
bool overMinimap(float nx,float ny);
inline bool heldAction(MarlowAction a){return a==MarlowHorn || a==MarlowRun || a==MarlowHandbrake;}
bool overControl(float nx,float ny,MarlowAction action);
bool pointer(float nx,float ny,bool down,bool open, MarlowAction* pressed=nullptr);
void toast(const std::string& text, float time);
}
