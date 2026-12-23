#pragma once
#include <string>

class Drive;
class Roads;

// What the city, the car and the rooms sound like, and the audio device.
namespace ambience {
void start();
void update(float dt, const Drive& drive, bool horn, Roads* traffic=nullptr, float wipePhase=-1, bool indoors=false);
int cycleRadio(); // 0 off, 1 Slack Water, 2 After Hours
const char* radioRecord();      // what is spinning, or empty
const char* radioWords();       // what is being said on it now, or empty
std::string takeCaption();      // of a sound that has just begun, or empty
void play(const char* name,float x,float y,float z,float volume=1,float rate=1); // one sound from the catalogue
void doors(float open);         // how far the theatre's front doors stand open, 0 to 1
void pedals(float throttle,float brake);
void speakers(bool);            // the phone's own two, rather than headphones
void hold(bool paused);         // behind a menu or the map: the street 24 dB down, everybody stops talking
void suspend(bool paused);      // the app is away: silence
void stop();
}
