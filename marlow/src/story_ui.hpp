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
    std::string prompt,metrics,notice,caption; // what a thing touched on a visit looks like
    float captionTime=0;
    bool torch=false;
    bool settings=false,credits=false;
    int picker=-1;
    float scale=0;         // pixels in a point; 0 when nobody knows
    // The phone in the world (characters::held), and what the host made of it.
    bool held=false;       // before Jules's eyes, whatever the story asks
    bool side=false;       // turned on its side in both hands
    bool up=false,corner=false,parked=false,rolling=false;
    bool parkedSeen=false; // the one on the dash is in view, so it needs no key
    bool seen=false,winder=false;
    float quad[4][2]{},winderAt[2]{};
    MarlowDot dots[32]{};
    int dotCount=0;
};
enum class Cmd { none, play, resume, pause, home, explore, restart, confirm, cancel, use, action,
                 pad, tab, coarse, fine, scroll, settings, back, picker, option, log, credits, map, reset, menuScroll, dismiss,
                 callMaya, lift, hangCradle, wind }; // lift: the phone on the dash, while it is calling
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
// The page on the glass, painted before the picture begins (characters::Page).
void watch(const story::Story*);
sg_view page(bool maya,bool far,float scale,float* mean);
// The picture in points and what its edges keep: top, right, bottom, left.
void measure(float* box,float* edge);
bool finger(float* at);    // on the glass, 0...1 from its upper left
// For tests: where a place on the page, or the thing that does this, is seen.
bool landing(float pageX,float pageY,float* out);
bool find(Input,float* out);
}
