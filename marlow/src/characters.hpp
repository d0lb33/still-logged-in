#pragma once
#include "sokol_gfx.h"
#include <string>
#include "handset.hpp"

class Drive;
class Roads;

namespace characters {
enum class Sam { absent, street, passenger };
enum class Hand { none, phone, torch, call, key, wheel };
struct Pose {
    Sam sam=Sam::absent;
    Hand hand=Hand::none;
    std::string line;       // Line ID as recorded in Slice/lips.json
    float lineSeconds=0, lamp=0;
    bool listening=false;   // Jules is talking
    bool calling=false,reading=false,widePage=false,maya=false,docked=false;
    float raised=1;
    handset::Motion motion;
};
void set(const Pose&);
handset::Glass glass(float aspect);
void drawGripMask(bool wide);
// Optional borrowed view of the story UI portrait atlas.
void setPortrait(sg_view);
// The studio and isolated tests have no city textures. In a live level the
// caller supplies the same reflection bindings as vehicles and wet pavement.
using ReflectionBinder=void (*)(sg_bindings&);
void load(sg_pixel_format hdr,int samples,bool mobile,ReflectionBinder reflections=nullptr);
// Set after the render target has been resized, before update().
void quality(bool ultra,int sceneHeight);
// Once a frame, before the first render pass.
struct SceneView {
    const float *right=nullptr,*front=nullptr,*up=nullptr;
    float mirrorZ=0,dome=0,door=0;
    bool indoors=false;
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
void draw(const float* eyeTime,const float* camRight,const float* camFront,const float* camUp,float mirrorZ=0);
void release();
}
