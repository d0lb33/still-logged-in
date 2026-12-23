#pragma once

class Drive;
class Roads;

namespace ambience {
void start();
void update(float dt, const Drive& drive, bool horn, const Roads* traffic=nullptr, float wipePhase=-1, bool indoors=false);
int cycleRadio(); // 0 off, 1 Slack Water, 2 After Hours
void suspend(bool paused);
void stop();
}
