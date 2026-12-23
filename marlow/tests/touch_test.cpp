// Exercise the browser/Android touch dispatcher against the real floating stick
// and driving pad. The room tests cover ray casts, doors and mesh rotation.
#include "touch.hpp"
#include <cassert>
#include <cstdio>
namespace {
int taps=0,pulls=0,spins=0;
float pinch=0,look=0;
bool dragging=false,lifted=false;
}
namespace rooms {
bool holding(){return lifted;}
void spin(const Walk&,float,float){spins++;}
}
int MarlowGrab(float x,float){return dragging=x>.92f;}
void MarlowPull(float,float){assert(dragging);pulls++;}
void MarlowReleaseDoor(){dragging=false;}
int MarlowTap(float,float){taps++;return 1;}
void MarlowPinch(float f){pinch=f;}
void MarlowLook(float x,float){look+=x;}

int main(){
    TouchSurface surface;
    Drive d;
    auto touch=[&](int id,int phase,float x,float y){
        surface.input(d,id,phase,x,y,2,phase*.05f,!d.driving);
    };
    touch(1,0,.2f,.7f);touch(1,2,.2f,.7f);
    assert(taps==1 && !d.camera.stickActive);
    touch(1,0,.2f,.7f);touch(2,0,.6f,.4f);
    touch(1,1,.2f,.5f);touch(2,1,.72f,.4f);
    assert(d.camera.forwardAxis()>.99f && look>0);
    touch(2,2,.72f,.4f);touch(1,2,.2f,.5f);
    assert(taps==1 && !d.camera.stickActive);
    touch(1,0,.6f,.4f);touch(2,0,.7f,.4f);
    touch(2,1,.8f,.4f);
    assert(std::abs(pinch-2)<.001f);
    touch(2,2,.8f,.4f);touch(1,2,.6f,.4f);
    assert(taps==1 && pinch==0);
    touch(2,0,.95f,.4f);touch(2,1,.95f,.2f);touch(2,3,.95f,.2f);
    assert(!dragging && pulls==1 && taps==1);
    lifted=true;
    touch(1,0,.12f,.6f);touch(1,1,.36f,.7f);touch(1,2,.36f,.7f);
    assert(spins==1 && taps==1 && !d.camera.stickActive);
    lifted=false;
    d.driving=true;
    touch(1,0,.2f,.8f);touch(2,0,.9f,.82f);
    touch(1,1,.3f,.8f);touch(2,1,.9f,.7f);
    d.pad.sample(.2f);
    assert(d.pad.steer==1 && d.pad.gas==1);
    touch(2,1,.79f,.76f);touch(1,3,.3f,.8f);
    d.pad.sample(.2f);
    assert(d.pad.steer==0 && !d.pad.gas && std::abs(d.pad.brake-.58f)<.001f);
    touch(2,3,.79f,.76f);
    d.pad.sample(.2f);
    assert(!d.pad.brake && taps==1);
    prefs::values[PrefSteering]=1;
    PadLayout layout{832,416};
    touch(1,0,layout.buttonX(-1)/832,layout.buttonY()/416);
    d.pad.sample(.2f);
    assert(d.pad.steer<-.5f && d.pad.steer>-.6f);
    touch(1,2,.2f,.8f);
    d.pad.sample(.2f);
    assert(!d.pad.steer);
    std::puts("Touch steering, pressure, cancellation, walk, look, taps, doors, spin and pinch passed");
}
