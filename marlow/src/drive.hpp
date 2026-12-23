#pragma once

#include "walk.hpp"
#include "drive_pad.hpp"
#include "motor.hpp"
#include "seating.hpp"
#include "companion.hpp"

#include <array>
#include <memory>
#include <utility>
#include <vector>

// World metres, +Y north, Z up, clockwise yaw in radians.
struct Obstacle {
    float x = 0, y = 0, yaw = 0;
    float halfWidth = .9f, halfLength = 2.4f;
    float vx = 0, vy = 0;
};

struct Controls {
    float right = 0, forward = 0;
    float steer = 0, throttle = 0, brake = 0, handbrake = 0;
    bool sprint = false;
    bool analogWalk = false; // Full stick runs. A keyboard uses the sprint modifier.
};

struct Wheel {
    float steer = 0, turned = 0, travel = 0, spray = 0;
    float load = 0, slip = 0, speed = 0;
    float x = 0, y = 0, z = 0; // World-space contact patch.
};

struct Car {
    // Ground under the centre, positive pitch lifts the nose, positive roll lowers the right.
    float x = 0, y = 0, z = 0, yaw = 0, pitch = 0, roll = 0;
    float vx = 0, vy = 0, vz = 0, speed = 0, yawRate = 0;
    float rpm = 0, load = 0, steer = 0, spin = 0;
    float ahead = 0, aside = 0, slide = 0;
    // How hard, in this step: a blow, a wheel over a kerb, coming down.
    float impact = 0, kerb = 0, landing = 0;
    float scrape = 0, rough = 0;
    int gear = 1;
    bool braking = false;
    std::array<Wheel, 4> wheels{}; // Front left, front right, rear left, rear right.
};

class CityGround:public space::Floor {
public:
    bool load();
    // What the car, the traffic and loose things ask, as in CityGround.swift.
    float height(space::V2 p) const override { return height(p.x,p.y); }
    space::V3 normal(space::V2) const override;
    int surface(space::V2 p) const override { return surface(p.x,p.y); }
    space::Clear clear(space::V2) const override;
    space::Clear wall(space::V2) const override;
    float leaves(space::V2) const override;
    // Something that stood here stands no more: at, how thick.
    void forget(space::V2 at,float r);
    void recall(); // and all of it stands again
    float height(float x, float y) const;
    float rise(float x, float y) const; // Terrain without the kerb step.
    float clearance(float x, float y) const;
    float edge(float x, float y) const;
    int surface(float x, float y) const;
private:
    float read(float x, float y, int channel) const;
    float depth(int i,int j) const;
    std::vector<unsigned char> cells,plants;
    std::vector<std::pair<int,unsigned char>> lost; // as those were at first
    std::vector<float> hill;
    float left = 0, bottom = 0, kerb = 0, cellScale = 1, hillScale = 1, cellSize=1;
    int w = 0, h = 0, hw = 0, hh = 0;
};

namespace crash { class Ours; }

class Drive {
public:
    Drive();
    ~Drive();
    DrivePad pad;
    int veil=0;         // the pad steps aside, see DrivePad::sample. The story says so
    bool hushed=false;  // the large phone lies over the words beside the map
    Walk camera; // Physical eye and interaction origin.
    Walk shoulder;
    int onFoot=1; // Through Jules's eyes, or over their shoulder.
    // A story is seen through Jules's own eyes: never over the shoulder, and
    // at the wheel too, unless the player asks to see the car from outside.
    bool own=false;
    void ownEyes(bool only);
    float facing=0,walked=0,rest=1,arm=0;
    bool orbit=false;
    const Walk& lens() const { return orbit && onFoot ? shoulder : camera; }
    void cycleFoot();
    Car car;
    CityGround ground;
    bool driving = false;
    int view = 0; // Chase, cabin, bonnet.
    // Story controls persist across spawns. A cold car can still be occupied.
    float window = 0, lamp = 0;
    bool cold = false;
    bool wipersReady() const;
    float doorSwing() const; // 0...1 while somebody gets in or out
    float farDoor = 0;       // the passenger's, 0...1. Left open it stays open until the car pulls away under it
    bool settled() const;    // not between seat and street
    // What the hand holding the phone should feel, 0...1: the hardest since the
    // last time somebody asked. Asking takes it.
    float takeBump() { const float b=bump; bump=0; return b; }
    // The hardest blow the car took since somebody asked, m/s. Heard by the din, so it needs the sound.
    float takeHit() { const float b=blow; blow=0; return b; }
    mutable float blow = 0;

    // Getting in and out: the hands on the door, the body into the seat.
    Seating seating;
    float blend() const;     // 0...1 from the one way of being to the other
    bool inCabin() const;    // the eye is inside the car
    // Behind the wheel, with the door shut. The eye may be somewhere else.
    bool seated() const { return driving && blend()>=.98f && !cold; }
    bool outside() const { return driving && view==0; } // the car is looked at from behind
    bool atWheel() const { return outside() && (blend()>=1 || (!seating.on && blend()>.4f)); } // Jules is seen there, from outside
    bool byHand() const { return seating.on && blend()<1; } // Jules's own hands are still at the door
    bool engine() const { return driving && !cold && shut; } // it runs once the door is shut

    // Sam. While he is on his own feet he is not in the seat.
    bool samAboard = false;  // the story has him along
    Companion& sam();        // he is somewhere: from now on he is looked after once a picture
    bool samSits() const;
    std::optional<space::V3> samAt() const; // on the ground, when he is not in the seat
    bool samUnseen() const;  // where the player does not look, not even with the corner of the eye
    bool farDoorFree() const; // room for his door, and for him beside it
    void farDoorShut();      // nobody is left to shut it
    // Both of them can get in: it stands on its wheels, his door opens, and Jules can come close enough on some side.
    bool boardable() const;
    // Which way the passenger's seat is from where the eye looks, radians to the right.
    float seatBearing() const;
    bool held = false;       // the car stands, whatever the feet do: somebody is getting in or out
    // Somewhere worth looking at from the wheel, radians right of the car and up. A finger always wins.
    std::optional<space::V2> toward;
    bool holding = false;    // a finger lies on the part one looks round with
    // The street goes on while the player stands in a room off it.
    void linger(float seconds);

    // What is to be heard of all this, emptied by whoever plays it. Steps are "step:" and what is trodden on.
    struct Noise { const char* name; space::V3 at; float volume; };
    mutable std::vector<Noise> noises;

    // What stands close by. Roads fills these before each update and reads
    // back what a blow did. Things to walk round carry the number of the
    // loose thing they are, or -1.
    std::vector<motor::Mover> movers;
    struct Bulk { motor::Mover box; int thing=-1; };
    std::vector<Bulk> around;
    struct Kick { int thing; space::V2 pace; };
    std::vector<Kick> kicks;
    motor::Mover solid() const; // The car as others see it.
    space::Frame frame() const; // and where its own axes are

    // Its metal, the posts, and what lies about after a crash. There from
    // load() on; Roads adds the metal of everybody else.
    std::shared_ptr<crash::Ours> metal;
    void mend();  // A whole car again: metal, glass, lamps.
    void renew(); // The city as it was before anybody drove in it.
    // For a story, which nothing may end: is somebody at the wheel of a car
    // that is ready to go, and do they want to?
    bool ready() const;
    // The car on its way, clockwise yaw and m/s, for test runs.
    void launch(float x,float y,float yaw,float speed);
    int damage() const; // counts up while the metal changes; 0 is a whole car
    bool wants() const;

    bool load();
    void reset();
    void spawn(float x, float y, float yaw, bool inside = true);
    void stand(float x, float y, float yaw); // On foot, the car left where it is.
    void follow(); // Back in the street from a room: ease out of its lens.
    void update(float seconds, const Controls& controls);
    void setTraffic(const std::vector<Obstacle>&);
    void setAspect(float widthOverHeight);
    bool canEnter() const;
    bool canLeave() const;
    bool toggleCar();
    void cycleView();
    void look(float dx, float dy);
    void touch(std::uintptr_t id, int phase, float nx, float ny, float aspect);
    void clearInput();

private:
    struct State;
    float bump = 0;
    bool shut = true;        // the driver's door, for the starter
    Companion companion;
    bool met = false;
    void noise(const char* name,space::V3 at,float volume) const { if (noises.size()<32) noises.push_back({name,at,volume}); }
    void near(float dt);
    void run(float dt,const Controls&);
    void heardSam(const char* what,space::V3 at);
    void tendSam(float dt);
    space::Clear room(space::V2) const;
    bool room(space::V2,float thick) const;
    float beside(space::V2 at,space::V2 way,space::V2 aside,float thick) const;
    void brush(float gone,space::V2 at,float z,space::V2 pace,float leaves,float loud);
    void appear();
    std::unique_ptr<State> s;
    void publish();
    void aim(float dt);
    void pose(space::V2 feet);
    void walk(float dt, const Controls& controls);
    bool exitPoint(float& x, float& y) const;
    space::V2 feet() const;
};
