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
int keys(MarlowDot* out,int capacity); // MarlowKeys
void pressKey(int key,Drive&,Roads&);
void voiceOver(bool);                                  // MarlowVoiceOver and what follows it
int spokenList(MarlowSpoken* out,int capacity);
void pressSpoken(int key,const char* label,Drive&,Roads&);
int takeNotice();  // MarlowTakeNotice
MarlowDialogue dialogue();
void choose(MarlowStoryAction,Drive&,Roads&);
void draw(MarlowState,int width,int height,float dt);
void night(float dark);  // how dark the picture is, 0...1: nobody speaks into it
void stepAside(Drive&,Roads&); // the player looks elsewhere: everything waits behind the pause menu
void tick(Drive&,Roads&,float dt,const Controls&);
bool contact(uintptr_t id,int phase,float x,float y,Drive&,Roads&);
bool key(int key,Drive&,Roads&);
bool use(const Walk& eye);
bool tap(const Walk&,float aspect,float nx,float ny);
void pull(const Walk&,float aspect,float dx,float dy);
const char* objective();
void horn(bool down);
bool retry(Drive&,Roads&);
}
