#pragma once
#include <algorithm>
#include <cmath>

// Both the close-up camera and the full-resolution type pass use this glass.
// The model's front plane is 64.3 by 139.6 mm, normal toward the eye.
namespace handset {
struct Glass {
    float x=0,y=0,w=0,h=0; // centre and span, from top left, in viewport units
    bool wide=false;
};
inline Glass place(float aspect,bool landscapePage,bool jules,float lift){
    constexpr float ratio=.0643f/.1396f;
    bool wide=landscapePage && aspect>1.44f;
    float shape=wide?1/ratio:ratio;
    float height=std::min(wide?.81f:aspect>1?.87f:.80f,(wide?.82f:.84f)*aspect/shape);
    float x=jules && aspect>1.22f?.69f:.5f;
    return {x,.5f+(1-lift)*.95f,height*shape/aspect,height,wide};
}
}
