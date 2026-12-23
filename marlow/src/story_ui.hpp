#pragma once
#include "story.hpp"
#include "shell.hpp"
#include "edges.hpp"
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
    const Edges* safe=nullptr; // what the host says its edges take; without it they are guessed
    // The phone in the world (characters::held), and what the host made of it.
    bool held=false;       // before Jules's eyes, whatever the story asks
    bool side=false;       // turned on its side in both hands
    bool up=false,corner=false,parked=false,rolling=false;
    bool wheel=false;      // Jules is behind the wheel, wherever the eye is
    bool her=false;        // it is Maya's
    bool spoken=false;     // somebody reads the screen aloud (VoiceOver)
    bool seen=false,winder=false;
    float quad[4][2]{},winderAt[2]{};
    MarlowDot dots[32]{};
    int dotCount=0;
};
enum class Cmd { none, play, resume, pause, home, explore, restart, confirm, cancel, use, action,
                 pad, tab, coarse, fine, scroll, settings, back, picker, option, log, credits, map, reset, menuScroll, dismiss,
                 callMaya, hangCradle, wind,
                 lower,      // the phone goes back on the dash, or into the pocket
                 click,      // felt and heard: 1 a key, 0 something slid, 2 there is nothing there
                 offer };    // one of the plain letters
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
bool next(Input&);         // what else the glass asks for, one after another
void scroll(float amount);
bool keypad();
bool idle();
bool opaque(const story::Story&);
void cancelTouch();
// The page on the glass, painted before the picture begins (characters::Page).
// Once a frame, when the story has moved: the phones hear what it has done.
void follow(const story::Story*,const State&,float dt);
sg_view page(bool maya,int how,float scale,float* mean); // how: characters::PageOf
bool wideTape();           // her recording is open, and may lie on its side
handset::Seat seat(const State&); // where the phone belongs in the picture
bool hushes();             // it lies over the words beside the map
void repaint();            // both pages are laid out afresh when they are asked for next
int minute(const story::Story&,bool maya); // the hour on that phone, in minutes; it never jumps
struct Cost { unsigned painted,sent; };
Cost cost();               // how often a page was laid out, and how often it was drawn
// The picture in points and what its edges keep: top, right, bottom, left.
void measure(float* box,float* edge);
bool finger(float* at);    // on the glass, 0...1 from its upper left
// For tests: where a place on the page, or the thing that does this, is seen.
bool landing(float pageX,float pageY,float* out);
bool find(Input,float* out,handset::Kept* box=nullptr);
std::vector<handset::Kept> kept(); // at the wheel: what the phone may not cover, in points
bool find(const char* id,float* out); // a thing on the glass, by its name there
handset::Shell& shell(bool maya);
// For a reader of the screen (MarlowSpokenList): what stands there, which it is at, and a press.
int spoken(MarlowSpoken* out,int capacity);
void listen(int key);
bool speak(int key,const char* name,Input& result);
}
