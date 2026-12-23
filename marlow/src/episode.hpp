#pragma once
#include "story_ui.hpp"
#include "roads.hpp"

namespace episode {
void load(sg_pixel_format, bool mobile, bool smoke);
void save();
void frame(float dt,int width);
void picture(int mode);
void release();
bool modal();
bool paused();
bool idleScreen();
bool covered();
void cancelTouch();
bool storyMode();
bool canLeave();
bool canEnter();
bool canMap();
bool capture();
void state(MarlowState&);
float takeBump();  // from the rooms: doors, things, steps, the torch
int takeNotice();  // MarlowTakeNotice
MarlowDialogue dialogue();
void choose(MarlowStoryAction,Drive&,Roads&);
void draw(MarlowState,int width,int height,float dt);
void tick(Drive&,Roads&,float dt,const Controls&);
bool contact(uintptr_t id,int phase,float x,float y,Drive&,Roads&);
bool key(int key,Drive&,Roads&);
bool use();
bool tap(const Walk&,float aspect,float nx,float ny);
void pull(const Walk&,float aspect,float dx,float dy);
const char* objective();
void horn(bool down);
bool retry(Drive&,Roads&);
}
