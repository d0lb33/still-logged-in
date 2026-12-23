#pragma once
#include <algorithm>

// Where a phone before the eyes belongs in the picture, and what the lens keeps
// clear. The hands reach for this place, the words stand beside it.
namespace handset {
constexpr float pageW=172,pageH=373.4f; // the glass in points: held up on a phone's side they land at about their own size
struct Glass {
    float x=0,y=0,w=0,h=0; // centre and span, from top left, in viewport units
    bool wide=false;
};
struct Seat { float x,y,longs; };
// The picture in points, and what its edges (top, right, bottom, left) keep for
// themselves. From the shape alone, never from the kind of device.
inline Seat seat(const float* box,const float* edge,bool corner,bool wide){
    const float w=box[0],h=box[1],k=.487f;
    const bool tall=w<h;
    if(wide)return {w/2,h*.56f,std::min(.80f*w,.66f*h/k)}; // room for the words above it
    if(corner){
        float longs=h*(tall?.36f:.60f);
        return {w-std::max(8.f,edge[1]*.6f)-longs*k/2,h*(tall?.655f:.42f)+longs/2,longs};
    }
    if(tall){ // the words stand below it, and the pause button beside or above it
        float top=edge[0]+14,longs=std::min(h-top-edge[2]-92,.68f*w/k);
        if((w+longs*k)/2>w-edge[1]-72){top=edge[0]+66;longs=std::min(h-top-edge[2]-92,.68f*w/k);}
        return {w/2,top+longs/2,longs};
    }
    float longs=h*.91f;
    return {std::min(w-std::max(8.f,edge[1])-70-longs*k/2,w*.67f),h*.505f,longs};
}
}
