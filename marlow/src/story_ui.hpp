#pragma once
#include "story.hpp"
#include "handset.hpp"
#include "MarlowBridge.h"
#include "sokol_gfx.h"

namespace storyui {
enum class Mode { title, story, explore };
struct State {
    Mode mode=Mode::title;
    bool saved=false, paused=false, failed=false, touch=false;
    std::string prompt,metrics,notice;
    bool settings=false,credits=false;
    int picker=-1;
    float raised=1;
    sg_view mask{};
    MarlowDot dots[32]{};
    int dotCount=0;
};
enum class Cmd { none, play, resume, pause, home, explore, restart, confirm, cancel, use, action,
                 pad, tab, coarse, fine, scroll, settings, back, picker, option, log, credits, map, reset, menuScroll, dismiss };
struct Input {
    Cmd cmd=Cmd::none;
    story::Action action=story::Action::phone;
    double value=0;
    float position=-1;
    Input()=default;
    Input(Cmd c,int n=0):cmd(c),value(n){}
    Input(story::Action a,double v=0):cmd(Cmd::action),action(a),value(v){}
};
void load(sg_pixel_format);
void release();
sg_view portrait();
void reset();
void draw(const State&,const story::Story&,const MarlowState&,int w,int h,float dt);
bool hit(float nx,float ny);
bool contact(uintptr_t id,int phase,float nx,float ny,Input&);
void scroll(float amount);
bool keypad();
bool idle();
bool opaque(const story::Story&);
void cancelTouch();
handset::Motion advanceHands(float dt,bool reading,bool wide);
}
