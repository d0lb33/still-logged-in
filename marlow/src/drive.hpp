#pragma once

#include "walk.hpp"

#include <array>
#include <memory>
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
    float impact = 0, scrape = 0, rough = 0;
    int gear = 1;
    bool braking = false;
    std::array<Wheel, 4> wheels{}; // Front left, front right, rear left, rear right.
};

class CityGround {
public:
    bool load();
    float height(float x, float y) const;
    float rise(float x, float y) const; // Terrain without the kerb step.
    float clearance(float x, float y) const;
    float edge(float x, float y) const;
    int surface(float x, float y) const;
    void normalAway(float x, float y, float& nx, float& ny) const;
private:
    float read(float x, float y, int channel) const;
    std::vector<unsigned char> cells;
    std::vector<float> hill;
    float left = 0, bottom = 0, kerb = 0, cellScale = 1, hillScale = 1;
    int w = 0, h = 0, hw = 0, hh = 0;
};

class Drive {
public:
    Drive();
    ~Drive();
    Walk camera;
    Car car;
    CityGround ground;
    bool driving = false;
    int view = 0; // Chase, cabin, bonnet.

    bool load();
    void reset();
    void spawn(float x, float y, float yaw, bool inside = true);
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
    std::unique_ptr<State> s;
    void rig(float dt, bool cut);
    void walk(float dt, const Controls& controls);
    bool exitPoint(float& x, float& y) const;
};
