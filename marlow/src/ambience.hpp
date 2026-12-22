#pragma once

namespace ambience {
void start();
void update(float dt, float x, float y, bool running);
void suspend(bool paused);
void stop();
} // namespace ambience
