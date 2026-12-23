#pragma once
#include "story_ui.hpp"
#include "roads.hpp"

namespace episode {
void load(sg_pixel_format, bool mobile, bool smoke);
void save();
void release();
bool modal();
bool paused();
bool covered();
void cancelTouch();
bool storyMode();
bool canLeave();
bool canEnter();
bool canMap();
bool capture();
void state(MarlowState&);
MarlowDialogue dialogue();
void choose(MarlowStoryAction,Drive&,Roads&);
void draw(MarlowState,int width,int height,float dt);
void tick(Drive&,Roads&,float dt,const Controls&);
bool contact(uintptr_t id,int phase,float x,float y,Drive&,Roads&);
bool key(int key,Drive&,Roads&);
bool use();
void horn(bool down);
bool retry(Drive&,Roads&);
}
