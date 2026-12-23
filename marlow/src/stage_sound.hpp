#pragma once
#include <string>
#include <vector>

// Everything you hear, in the place you hear it from: a port of Engine/Sound.swift with city/CarVoice.swift
// and city/Radio.swift. ambience.cpp owns the device and includes stage_sound.inl.
//
// Metres, Z up, yaw 0 facing +Y and turning toward +X. Call everything from the game thread. mix() runs on
// the audio thread: it takes the newest snapshot of what is wanted and never waits, allocates or reads files.
namespace stagesound {
struct At {float x=0,y=0,z=0;};

bool load();                            // sounds.bank and sounds.dat. False when they are missing or damaged
void release();                         // only after the device has stopped
void speakers(bool);                    // two small speakers a hand apart, or a head between two headphones
bool known(const std::string& name);

void enter(const std::string& zone,float fade=2.2f);
void listener(At,float yaw);
void play(const std::string& name,const At* where=nullptr,float volume=1,float rate=1);
void emit(const std::string& id,const std::string& sound,At where,float volume=1); // looping, named
void stop(const std::string& id,float fade=.25f);
void muffle(const std::string& id,float amount);                // "bed" is the place itself
void step(const std::string& surface,bool wet=false,float volume=1);
void music(const std::string& name,float fade=3);               // empty stops
void silence(bool);                                             // the end of the story: nothing of the world until the next music
void setOn(bool);                                               // the master switch, a fifth of a second. Safe from any thread
void rest(bool);                                                // the app is away: fall silent and stand still
void quietCars();                                               // the game stands still: no engine hangs in the air. The next updates bring it all back
void hush(float amount);                                        // the whole world back. Safe from any thread
std::string takeCaption();                                      // empty when nothing new was heard
void update(float dt);
void mix(float* stereo,int frames,int rate);                    // replaces
int busy();                                                     // voices in use

// Up to four loops of one length in exact time with one another.
namespace stems {
void play(const std::vector<std::string>& names);
void blend(const std::vector<float>& levels,float seconds);     // in the order they were given to play()
void stop(float fade=4);
void talk(float);
}

namespace car {
struct Now {
    float rpm=820,throttle=0,load=0,speed=0,slip=0,brake=0,scrape=0;
    int surface=0;                      // CityGround::surface
    bool inside=false,horn=false;
    float rain=1,heater=0,level=1,distance=4,bearing=0;
};
void start();                           // the starter, then the engine
void stop();
void running(bool);                     // without a sound
void hit(const std::string& name,float volume=1,float rate=1);
void update(float dt,const Now&);
}

namespace traffic {
struct Car {int id=0;At at;float speed=0;bool bus=false;};
void update(float dt,const std::vector<Car>&,float level=1,bool inside=false);
}

namespace radio {
int stations();
void tune(int station);                 // -1 is off
// near: how well the dashboard is heard. lid: how much bodywork is between.
void update(float dt,float near,float lid,float x,float y,bool covered,float talk=0);
const char* station();
const char* record();
const char* words();                    // what is being said now, or empty
const char* speaker();
}

struct Emitter {std::string room,sound;At at;float volume;};
const std::vector<Emitter>& emitters();
const std::string& district(float x,float y);                   // the zone of the nearest block
}
