#pragma once

#include "sokol_gfx.h"

struct Walk;
struct Controls;
struct MarlowDot;

// Both sides of the theatre entrance use the same world coordinates.
namespace rooms {
enum class Spawn { approach, entrance, stairs, landing, booth };
enum class Event {
    none, doorStuck, frontLift, frontOpen, exit, stairOpen, boothOpen,
    seats, fire, paper, jamb, phone, examine
};

bool load(sg_pixel_format hdr, int samples, bool mobile);
void release();
// Update the flashlight depth image outside any active render pass.
void prepare(const Walk& eye, float time, float aspect);
// Render the lobby into the scene's reflection pass. The resolved texture
// is optional when drawing the main pass, e.g. with the low-cost preset.
void mirror(const Walk& eye, float time, float aspect, float plane);
// Another eye than the walker's: a mirror of the car. As the street's cameras are.
struct Sight {const float *eye,*right,*front,*up;};
void draw(const Walk& eye, float time, float aspect, sg_view reflection={}, const Sight* other=nullptr);

// 'approach' retains the street pose. All others place the player inside.
// Forward look/touch to Walk as usual. Call end() to return to street.
void begin(Walk& eye, Spawn where);
void end();
void leave();
void settleDoors(float dt);
float frontOpening(); // how far the front doors stand open, 0...1
float zoom();
bool active();
bool inside();    // Past the front doors
bool upstairs();  // Includes stairwell
float height();   // Feet above sea level

// Consumes Controls, including left stick if present in right/forward.
// Returns frontOpen on entry, exit when back out on the pavement.
Event tick(Walk& eye, float dt, const Controls& input, bool torch,
           bool dark, bool picked, float glow=0, float swing=0, float power=1);
// Normalized screen coordinates from the top left, same lens as draw().
int dots(const Walk&,float aspect,MarlowDot*,int capacity);
Event tap(const Walk&,float aspect,float x,float y);
bool grab(const Walk&,float aspect,float x,float y);
Event pull(const Walk&,float aspect,float dx,float dy);
void letGo();
void pinch(float factor);
bool holding();
float takeBump(); // How hard the phone should be shaken, 0...1, since the last call
// The film of the room the eye is in, as three rows to apply before the
// city's: exposure and white balance. The identity in the street.
const float* response();
// What the arms and the phone are to apply themselves: nothing, since the lens
// grades the whole picture.
const float* film();
void calling(bool on); // The phone goes to the ear, and its lamp to the floor
void house(bool on); // Mains power: off until the story is over
bool reading();    // Held before the marks on the door frame
void spin(const Walk&,float dx,float dy);
Event focus();
const char* prompt(); // Empty if no action is available
Event use();
const char* examined();
}
