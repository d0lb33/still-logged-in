#pragma once
#include "sokol_gfx.h"
#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

class Drive;

namespace vehicles {
struct Car {
    std::string model = "halden";
    float x=0, y=0, z=0, yaw=0, pitch=0, roll=0;
    float steer=0, spin=0, speed=0, brake=0, lights=0, blink=0, wiper=0; // blink: -1 left, 1 right, 2 both, as they shine now
    float paint[3]={-1,-1,-1};
    int view=0; // 0 outside, 1 cabin, 2 bonnet
    float rpm=0, wipePhase=-1, door=0;
    float window=0, dome=0, farDoor=0; // the passenger's
    float inner=.002f;        // light of its own inside, as it falls on what is near
    int gear=0;
    int driverId=0;
    float lean=0,sway=0,glance=0;
    float look[2][2]{};  // driver and passenger: how far to their left, how far down
    float dive=0,tip=0;  // the part of pitch and roll that is the body on its springs
    bool individual=false;
    struct Tire { float steer=0, spin=0, travel=0; } tires[4];
    bool wrecked=false;       // it does not go any more: its motor is silent
    float contact[4][3]{};    // where the player's wheels stand on the road
};
// Something loose in the street, by its number in loose::makes. Roads says
// what is near; draw() finds it here.
struct Prop {
    int kind;
    float axes[3][3],at[3];
    float under[3],halfWidth,halfLength,yaw; // its shadow on the ground
    bool grounded;
};
inline std::vector<Prop> props;
// What he wears, in the car's own space: characters::draw puts it here for the
// draw() that follows, which has the light of the windows.
struct Rider {
    sg_buffer vertices{},indices{};         // 48 bytes a point: place, normal, picture, two of no use here, folds
    struct Piece {int first=0,count=0;sg_view color{},shape{};bool metal=false;} pieces[4];
    sg_view folds{};
    float posture[4]{};
    bool there=false;
};
inline Rider rider;
inline bool company=false; // somebody sits beside Jules: written by characters::set
Car player(const Drive& drive, float time);
// Native controls animate the handbrake, radio knobs and tuner.
void cockpit(float handbrake,int station);
// What the player's three mirrors show: a slice each for the one inside, the
// left and the right, 960 by 224. Its left 640 are the picture, and beside
// that lie its copies of 320, 160 ... 20 wide.
void rearView(sg_view sheet);
// Where one of them is in the world: its middle, half its width, half its
// height, and out of the glass. The outer two ride on the doors.
struct Looking {float center[3],right[3],up[3],out[3];};
Looking looking(const Car& player,int glass);
sg_view panoramas();
void wheelContacts(const Car& car,float (&xy)[4][2]);
// Front or rear lamp centres, with a signed halo type in the last channel.
void halos(const Car& car, float viewerX, float viewerY, float (&out)[2][4]);
// Every lamp of a car that shines toward a viewer, as the points of light
// they are in wet air: heads, tails, brakes and indicators.
struct Glow {float at[3],size,color[3],halo;};
void flares(const Car& car,float x,float y,float z,std::vector<Glow>& out);
// Everything that burns in this picture, of cars and of the city: the renderer says.
inline std::vector<Glow> burning;
// The player's headlamps: from between them, which way, and what is left of
// each. Behind a folded nose their light starts further back.
struct Beams {float at[3],way[3],left=1,right=1;};
Beams beams(const Car& player);
// What the headlamps see, for what stands in their way: headlamps.glsl.
// Or what the rain sees from straight above, with half its width in the last place.
struct Lamplight {float at[4],way[4];};     // w: 1, or -1 where a picture's first row is its lowest; _
inline bool inLamplight(const Lamplight& l,float x,float y,float z,float radius,float reach){
    const float dx=x-l.at[0],dy=y-l.at[1],dz=z-l.at[2],wide=std::max(.2f,std::hypot(l.way[0],l.way[1]));
    if(l.way[3]>0)return std::max(std::abs(dx),std::abs(dy))<l.way[3]+radius;
    const float along=dx*l.way[0]+dy*l.way[1]+dz*l.way[2];
    // Forty-four degrees to each side, up and down.
    const float across=std::abs(dx*l.way[1]-dy*l.way[0])/wide,over=std::abs(dz-along*l.way[2])/wide;
    return along>-radius && along<reach+radius && std::max(across,over)<std::max(0.f,along)*.965689f+radius*1.40f;
}
// The metal of all other cars and what can be knocked over, into that picture.
void cast(const Lamplight& light,const std::vector<Car>& others);
// Once a frame, outside any pass and before the first one that draws cars:
// writes the shape of every car in crash::scene whose metal has moved.
void fold();
void load(sg_pixel_format hdr, int samples);
void release();
// Call after opaque scenery. In the pictures for the mirrors (rearPass) the mirrors themselves stay dark.
void draw(const float* eyeTime, const float* camRight, const float* camFront, const float* camUp,
          const Car& player, const std::vector<Car>& others, float mirrorZ=0, sg_view previousScene={}, bool rearPass=false, bool ultra=false,
          sg_view previousBroad={}); // the last picture, and a very soft one of it
}
