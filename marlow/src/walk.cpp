#include "walk.hpp"

#include <algorithm>
#include <cmath>

namespace {
constexpr float eye = 1.62f;
constexpr float radius = 0.21f;
constexpr float walkSpeed = 1.75f;
constexpr float cell = 0.05f;
constexpr float reach = 0.64f;

// The two flat sheets in rooms/street/place.json, in nav.bin order.
struct Patch {
    float x, y, z;
    int width, height, offset;
};
constexpr Patch road{-13, -23.5f, 0, 520, 375, 0};
constexpr Patch pavement{-13, -5.05f, 0.16f, 432, 116, road.width * road.height};
constexpr std::size_t navSize = pavement.offset + pavement.width * pavement.height;

float clearance(const unsigned char* nav, const Patch& patch, float x, float y) {
    const float u = (x - patch.x) / cell, v = (y - patch.y) / cell;
    if (!(u >= 0 && u < float(patch.width) && v >= 0 && v < float(patch.height))) return -1;
    const auto* data = nav + patch.offset;
    const float here = data[int(v) * patch.width + int(u)];
    if (here == 0) return -1; // A hole in this sheet.

    // Distances are stored at cell centres. Extend the nearest valid sample at edges.
    auto read = [&](int i, int j) {
        if (i < 0 || i >= patch.width || j < 0 || j >= patch.height) return here;
        const float d = data[j * patch.width + i];
        return d > 0 ? d : here;
    };
    const int i = int(std::floor(u - 0.5f)), j = int(std::floor(v - 0.5f));
    const float fx = u - 0.5f - float(i), fy = v - 0.5f - float(j);
    const float a = read(i, j) * (1 - fx) + read(i + 1, j) * fx;
    const float b = read(i, j + 1) * (1 - fx) + read(i + 1, j + 1) * fx;
    return (a + (b - a) * fy - 1) * (reach / 254);
}

const Patch& surface(float x, float y) {
    // Take the upper sheet in the kerb overlap.
    return y >= pavement.y && x < pavement.x + pavement.width * cell ? pavement : road;
}
} // namespace

bool Walk::load(const unsigned char* bytes, std::size_t length) {
    if (!bytes || length != navSize || clearance(bytes, road, -6.4f, -18.6f) < radius)
        return false;
    nav.assign(bytes, bytes + length);
    reset();
    return true;
}

void Walk::reset() {
    clearInput();
    fov = 52;
    roll = 0;
    x = -6.4f;
    y = -18.6f;
    z = eye;
    yaw = std::atan2(-x, -y);
    pitch = std::atan2(4.2f - z, std::hypot(x, y));
}

void Walk::clearInput() {
    paceX = paceY = vx = vy = stickRight = stickForward = 0;
    fast = stickActive = looking = false;
}

bool Walk::move(float dx, float dy) {
    float px = x + dx, py = y + dy;
    // The street bake excludes the lobby mesh. Its doors project out to y = 0.555.
    constexpr float doorLimit = 0.555f - radius;
    if (py > doorLimit) return false;
    const auto& patch = surface(px, py);
    const float gap = clearance(nav.data(), patch, px, py);
    if (gap < 0) return false;
    if (gap < radius) {
        // Push out along the distance gradient, retaining travel along the wall.
        auto sample = [&](float u, float v) { return clearance(nav.data(), patch, u, v); };
        const float gx = sample(px + cell, py) - sample(px - cell, py);
        const float gy = sample(px, py + cell) - sample(px, py - cell);
        const float length = std::hypot(gx, gy);
        if (length < 0.0001f) return false;
        const float correction = (radius - gap + 0.001f) / length;
        px += gx * correction;
        py += gy * correction;
        if (py > doorLimit || clearance(nav.data(), surface(px, py), px, py) < radius)
            return false;
    }
    x = px;
    y = py;
    return true;
}

void Walk::tick(float seconds, float right, float forward, bool sprint) {
    if (nav.empty() || !(seconds > 0)) return;
    right += stickRight;
    forward += stickForward;
    const float magnitude = std::hypot(right, forward);
    fast = sprint && magnitude > 0;
    const float speed = walkSpeed * (fast ? 2 : 1) / std::max(1.0f, magnitude);
    const float c = std::cos(yaw), s = std::sin(yaw);
    const float targetX = speed * (right * c + forward * s);
    const float targetY = speed * (forward * c - right * s);

    // Cap catch-up after a pause and keep even sprint steps shorter than one cell.
    seconds = std::min(seconds, 0.1f);
    const int steps = int(std::ceil(seconds * 120));
    const float dt = seconds / float(steps);
    const float ease = 1 - std::exp(-16 * dt);
    for (int i = 0; i < steps; ++i) {
        vx += (targetX - vx) * ease;
        vy += (targetY - vy) * ease;
        const float dx = vx * dt, dy = vy * dt;
        if (!move(dx, dy) && dx != 0 && dy != 0 && !move(dx, 0)) move(0, dy);
        z += (eye + surface(x, y).z - z) * ease;
    }
}

void Walk::turn(float horizontal, float vertical) {
    yaw = std::remainder(yaw + horizontal, 6.283185307f);
    pitch = std::clamp(pitch - vertical, -1.35f, 1.35f);
}

void Walk::look(float dx, float dy) {
    turn(dx * 0.0025f, dy * 0.0025f);
}

void Walk::touch(std::uintptr_t id, int phase, float nx, float ny, float aspect) {
    if (phase == 2) {
        if (stickActive && id == stickId) {
            stickActive = false;
            stickRight = stickForward = 0;
        }
        if (looking && id == lookId) looking = false;
        return;
    }
    if (phase == 0) {
        if (nx < 0.5f && !stickActive) {
            stickActive = true;
            stickId = id;
            stickX = knobX = nx;
            stickY = knobY = ny;
        } else if (nx >= 0.5f && !looking) {
            looking = true;
            lookId = id;
            lookX = nx;
            lookY = ny;
        }
        return;
    }
    if (phase != 1 || !(aspect > 0)) return;
    // Use the short screen dimension for equal sensitivity on both axes.
    const float sx = std::max(1.0f, aspect), sy = std::max(1.0f, 1 / aspect);
    if (stickActive && id == stickId) {
        constexpr float travel = 0.14f, deadZone = 0.015f;
        knobX = nx;
        knobY = ny;
        const float dx = (nx - stickX) * sx, dy = (ny - stickY) * sy;
        const float distance = std::hypot(dx, dy);
        if (distance > travel) { // Follow a thumb that moves past full deflection.
            stickX = nx - dx * travel / (distance * sx);
            stickY = ny - dy * travel / (distance * sy);
        }
        const float amount = std::clamp((distance - deadZone) / (travel - deadZone), 0.0f, 1.0f);
        stickRight = amount * dx / std::max(deadZone, distance);
        stickForward = -amount * dy / std::max(deadZone, distance);
    } else if (looking && id == lookId) {
        turn((nx - lookX) * sx * 2.2f, (ny - lookY) * sy * 2.2f);
        lookX = nx;
        lookY = ny;
    }
}
