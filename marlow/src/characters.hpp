#pragma once
#include "sokol_gfx.h"
#include <string>
#include "handset.hpp"

class Drive;
class Roads;
namespace vehicles {struct Lamplight;struct Beams;}

namespace characters {
enum class Sam { absent, street, passenger };
// Where the phone is. Jules's hands show when they hold it, or on the wheel.
enum class Phone { away, hand, corner, cradle };
// Draws what is on one of the two screens before the picture begins: as it is
// before the eyes, as large type to be read from the seat, or as it lies on a desk.
// mean: the colour it throws on a hand.
enum PageOf { nearPage, farPage, deskPage };
using Page=sg_view (*)(bool maya,int how,float scale,float* mean);
struct Pose {
    Sam sam=Sam::absent;
    Phone phone=Phone::away;
    std::string line;       // Line ID as recorded in Slice/lips.json
    float lineSeconds=0, lamp=0;
    float lineCut=-1;       // where the line was broken off, if it was
    float lineFrom=0;       // where it was taken up again
    // What he heard on the recording: how much of it is in his face, whether it
    // still plays, how long ago it last did, whether he speaks, and the time.
    float grief=0,since=0,clock=0;
    bool hears=false,saying=false;
    bool listening=false;   // Jules is talking
    bool calling=false;     // the phone in the clamp is on a call
    bool maya=false,wide=false; // whose phone; turned on its side in both hands
    bool ringing=false,cabin=false,clamp=false,still=false; // cabin: seen from the driver's seat
    int rings=0;
    float box[2]={852,393},edge[4]{}; // the picture in points; top, right, bottom, left
    bool touching=false;
    float touch[2]{};       // on the glass, 0...1 from the upper left
    bool wheel=false,rolling=false; // Jules drives, and has to look at the road
    bool desk=false;        // Maya's phone lies in the booth, where it was left
    float dots=3;           // of the picture, to one of its points
    handset::Seat seat{};   // where the phone belongs, as storyui::seat found it
    Page page=nullptr;
};
// Where the phone came to be seen, for fingers and for the words beside it.
struct Held {
    float quad[4][2]{};     // the glass in the picture, 0...1 from the upper left, clockwise
    bool seen=false,up=false,parked=false,hers=false; // hers: Maya's, in the hand or on its way there or back
    float focus=0;          // how much everything behind it is out of focus
};
const Held& held();
// One hand leaves the wheel for a moment. The place on the phone in metres.
bool tapCradle(float x,float y);
bool windWindow(bool up);
bool winderAt(float* at);    // the window's handle in the picture, when it is in view
float reaching();           // how far that movement has got; below 0 when it is over
void set(const Pose&);
handset::Glass glass(float aspect);
// No longer needed: the page is on the phone itself, and her picture in the page.
void drawGripMask(bool wide);
inline void setPortrait(sg_view){}
// The studio and isolated tests have no city textures. In a live level the
// caller supplies the same reflection bindings as vehicles and wet pavement.
using ReflectionBinder=void (*)(sg_bindings&);
void load(sg_pixel_format hdr,int samples,bool mobile,ReflectionBinder reflections=nullptr);
// Set after the render target has been resized, before update().
void quality(bool ultra,int sceneHeight);
// The native harness has no hands on the wheel: tests/parity.mm turns ours off for the comparison.
inline bool wheelHands=true;
// Once a frame, before the first render pass.
struct SceneView {
    const float *right=nullptr,*front=nullptr,*up=nullptr;
    float mirrorZ=0,dome=0,door=0;
    bool indoors=false;
    const vehicles::Beams* beams=nullptr; // the player's headlamps
    float lights=0;                       // how much of them burns
    struct Eye {const float *at,*right,*front,*up;};
    Eye mirrors[3]{};                     // the car's glasses drawn for this picture
    int glasses=0;
};
void update(const Drive&,const Roads&,float time,SceneView view={});
// Standalone performance studio. Head origin at the eyes, Z up, looks down -Y.
// weights use the 60 face.json shapes, then headYaw, headPitch, headRoll in
// degrees, meet and breath. Set scripted for externally sampled performances.
struct Studio {
    float weights[65]{}, extra[60]{};
    int light=0; // 0 seat, 1 driving, 2 dash, 3 studio, 4 day, 5 marquee
    float bright=0, warm=.8f, azimuth=-21, elevation=26, wet=.22f;
    float lips=1, head=1, height=1080;
    bool jules=false;
    bool glasses=true, old=false, lookAtMe=true, idle=true, scripted=false;
};
// The studio loads its own high-resolution HDR capture of the Marlow entrance.
sg_view loadStudioSky();
void studio(const Studio&,const float* eyeTime,float dt);
// Everybody on foot or in other cars, into the picture that the player's
// headlamps have of what is in their way: headlamps.glsl.
void cast(const vehicles::Lamplight& light);
// behind: for a mirror of the car, which shows no hands.
void draw(const float* eyeTime,const float* camRight,const float* camFront,const float* camUp,float mirrorZ=0,bool behind=false);
void release();
}
