#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

struct Walk {
    // Metres, Z up. Yaw turns clockwise from +Y, positive pitch looks up.
    float x, y, z, yaw, pitch;
    float fov = 52, roll = 0; // Short-side FOV in degrees, roll in radians.
    float rightAxis() const { return stickRight; }
    float forwardAxis() const { return stickForward; }
    bool lookHeld() const { return looking; } // a finger lies on the part one looks round with
    // Shared world-space momentum at the seam between pavement and foyer.
    float paceX = 0, paceY = 0;
    bool fast = false;
    bool stickActive = false;
    float stickX = 0, stickY = 0, knobX = 0, knobY = 0;

    Walk() { reset(); }
    bool load(const unsigned char* bytes, std::size_t length);
    void reset();
    void tick(float seconds, float right, float forward, bool sprint);
    void look(float dx, float dy);
    // Phase 0/1/2 begins, moves or ends a contact. Origin is top left.
    void touch(std::uintptr_t id, int phase, float nx, float ny, float aspect);
    void clearInput();

private:
    std::vector<unsigned char> nav;
    float vx = 0, vy = 0;
    std::uintptr_t stickId = 0, lookId = 0;
    float stickRight = 0, stickForward = 0;
    bool looking = false;
    float lookX = 0, lookY = 0;

    void turn(float horizontal, float vertical);
    bool move(float dx, float dy);
};
