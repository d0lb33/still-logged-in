#include "../src/walk.hpp"

#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>

static void check(bool passed, const char* what) {
    if (!passed) {
        std::cerr << "Failed " << what << '\n';
        std::exit(1);
    }
}

int main(int argc, char** argv) {
    check(argc == 2, "to get path to street/nav.bin");
    std::ifstream file(argv[1], std::ios::binary);
    check(file.good(), "to open street/nav.bin");
    const std::vector<unsigned char> data(std::istreambuf_iterator<char>{file}, {});
    Walk w;
    check(!w.load(nullptr, data.size()), "missing nav guard");
    check(!w.load(data.data(), data.size() - 1), "truncated nav guard");
    check(w.load(data.data(), data.size()), "street load");
    check(w.x == -6.4f && w.y == -18.6f && w.z == 1.60f && w.yaw > 0 && w.pitch > 0,
          "arrival view");

    auto run = [&](int frames, float right, float forward, bool sprint = false) {
        for (int i = 0; i < frames; ++i) w.tick(1.0f / 60, right, forward, sprint);
    };
    run(420, 0, 1, true);
    check(w.y > 0.3f && w.y <= 0.345f && std::abs(w.z - 1.76f) < 0.001f,
          "marquee approach, kerb and closed lobby");
    w.clearInput();
    w.yaw = 0;
    run(30, -1, 1);
    check(w.x < 1 && w.y <= 0.345f, "sliding along front doors");
    run(600, 0, -1, true);
    check(w.y < -23.45f && w.y >= -23.5f && std::abs(w.z - 1.60f) < 0.001f,
          "stepping down and reaching far road edge");

    w.reset();
    w.yaw = 0;
    run(600, 1, 0, true);
    check(w.x > 12.95f && w.x < 13 && w.fast, "east road edge");
    run(600, -1, 0, true);
    check(w.x >= -13 && w.x < -12.95f, "west road edge");
    w.clearInput();
    w.x = -10;
    w.y = -3.5f;
    run(60, 0, 1);
    check(w.y < -2.65f && w.y > -2.7f, "alley cutout");
    w.clearInput();
    w.x = 0;
    w.y = -4.5f;
    run(90, 1, 0, true);
    check(w.x > 4.25f && w.x < 4.5f, "pavement obstacle");

    w.reset();
    w.yaw = 0;
    run(60, 1, 1);
    check(std::abs(std::hypot(w.x + 6.4f, w.y + 18.6f) - 1.65f) < 0.02f,
          "normalized diagonal movement");
    w.look(100, 2000);
    check(w.yaw > 0 && w.pitch == -1.35f, "mouse direction and pitch clamp");

    w.reset();
    w.yaw = w.pitch = 0;
    w.touch(0, 0, 0.2f, 0.7f, 2);
    w.touch(1, 0, 0.8f, 0.7f, 2);
    w.touch(0, 1, 0.2f, 0.695f, 2);
    run(15, 0, 0);
    check(w.y == -18.6f, "stick dead zone");
    w.touch(0, 1, 0.2f, 0.4f, 2);
    run(30, 0, 0);
    check(w.stickActive && w.y > -18 && std::abs(w.stickY - w.knobY - 58.f/390) < 0.001f,
          "floating stick movement");
    w.touch(1, 1, 0.9f, 0.6f, 2);
    w.touch(1, 2, 0.9f, 0.6f, 2);
    check(w.yaw > 0 && w.pitch > 0 && w.stickActive, "independent look finger");
    w.clearInput();
    const float lastY = w.y;
    run(30, 0, 0);
    check(!w.stickActive && w.y == lastY, "stopped on focus loss");
    std::cout << "Street walking tests passed\n";
}
