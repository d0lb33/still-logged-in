#pragma once
#include <algorithm>

// What the camera, the corners and the bar at the bottom of a phone take away
// from its picture, in points.
struct Edges {float top=0,right=0,bottom=0,left=0;};

// The picture in points, once a frame (hud::size): everything a finger meets is
// laid out from this, the engine's own controls as well as the phone beside them.
struct Glass {
    float width=0,height=0;
    Edges edge;
};
inline Glass glassPoints;

// For a host that cannot say. A long phone has a camera in its short side; a
// phone that folds and one with straight edges keep nothing there.
inline Edges likelyEdges(float width,float height){
    const float shape=std::max(width,height)/std::max(1.f,std::min(width,height));
    if(shape>1.9f)return width>height?Edges{0,59,21,59}:Edges{59,0,34,0};
    return {0,0,shape<1.67f?34.f:0.f,0};
}
