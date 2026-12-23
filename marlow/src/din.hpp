#pragma once
#include "crash.hpp"

// The noise of a crash, made from what the metal does: every bite of energy that goes into folding is a crunch,
// as loud as it was big. Nothing is timed by hand. It also tells the rest of the game what happened, once and in
// plain words. A port of city/Din.swift. ambience.cpp calls it, on the game thread, after the simulation has
// filled crash::sounds and crash::scene.
namespace din {
void reports();                             // lamps and panes that broke, posts that were struck: crash::sounds
/// lid: what the closed cabin lets through of the street.
void update(float dt,space::V3 eye,bool inside,float lid);
float rub(int id);                          // our own car's rubbing, 0 to about 7 m/s, for the car's voice
void rest();                                // the game stands still; what goes on after it is started again by the next update
void close();                               // out of the city
/// Everything that happened since the last time.
std::vector<crash::News> takeNews();
float takeHit();                            // the hardest blow our own car took since the last time, m/s
}
