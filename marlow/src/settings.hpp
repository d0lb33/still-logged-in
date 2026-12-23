#pragma once
#include "preferences.h"
#include "governor.hpp"
#include <algorithm>
#include <atomic>
#include <array>
#include <cmath>

// Only the game thread edits these. The audio callback takes a separate snapshot.
namespace prefs {
inline constexpr std::array<float,PrefCount> defaults={1,0,0,0,0,0,1,1,1,1,1,1,0,0,0};
inline auto values=defaults;
inline bool tilt=false,hot=false;
inline std::atomic<bool> audible{true};
inline float get(MarlowOption key){return values[key];}
inline bool on(MarlowOption key){return get(key)>.5f;}
inline float low(MarlowOption k){
    return k==PrefBrightness?.6f:k==PrefFeel?.5f:k==PrefLook?.4f:0;
}
inline float high(MarlowOption k){
    switch(k){
        case PrefLook:return 2;
        case PrefFeel:return 1.8f;
        case PrefBrightness:return 2.2f;
        case PrefPicture:return 3;
        case PrefSteering:return tilt?2:1;
        default:return 1;
    }
}
// Reduce Motion, as the phone or the browser has it.
bool calm();
inline bool slider(MarlowOption k){return k==PrefLook || k==PrefFeel || k==PrefBrightness;}
inline float normalized(MarlowOption k,float value){
    if(!std::isfinite(value))return defaults[k];
    return std::clamp(slider(k)?value:std::round(value),low(k),high(k));
}
}
