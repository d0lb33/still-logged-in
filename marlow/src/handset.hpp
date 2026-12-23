#pragma once
#include <algorithm>
#include <vector>

// Where a phone before the eyes belongs in the picture, and what the lens keeps
// clear. The hands reach for this place, the words stand beside it.
namespace handset {
constexpr float pageW=172,pageH=373.4f; // the glass in points: held up on a phone's side they land at about their own size
struct Glass {
    float x=0,y=0,w=0,h=0; // centre and span, from top left, in viewport units
    bool wide=false;
};
struct Seat { float x,y,longs; };
struct Kept { float x0,y0,x1,y1; }; // something else lies here
// At the wheel: the largest place that is clear of the thumbs and of the map. On
// the move the road is kept free as well.
inline Seat free(const float* box,const float* edge,bool moving,float part,const std::vector<Kept>& kept){
    struct Found { std::vector<float> key; Seat seat; };
    static std::vector<Found> found; // it is asked for more than once a picture
    std::vector<float> key{box[0],box[1],edge[0],edge[1],edge[2],edge[3],float(moving)};
    for(auto& q:kept)key.insert(key.end(),{q.x0,q.y0,q.x1,q.y1});
    for(auto& f:found)if(f.key==key){return {f.seat.x,f.seat.y,f.seat.longs*part};}
    const float w=box[0],h=box[1],k=.487f;
    const bool tall=w<h;
    const float lo=w*(moving?tall?.46f:.56f:.30f),top=std::max(8.f,edge[0]),hi=w-std::max(8.f,edge[1]),end=h-std::max(8.f,edge[2]);
    Seat best{w*.75f,h*.32f,h*.5f};
    bool done=false;
    for(float l=std::min({end-top,h*.92f,tall?w*.52f/k:9999.f});l>120 && !done;l-=5)
        for(float x=hi-l*k/2;x-l*k/2>=lo && !done;x-=5)
            for(float y=top+l/2;y+l/2<=end+.5f && !done;y+=6){
                bool clear=true;
                for(auto& q:kept)clear&=q.x1+7<=x-l*k/2 || q.x0-7>=x+l*k/2 || q.y1+7<=y-l/2 || q.y0-7>=y+l/2;
                if(clear){best={x,y,l};done=true;}
            }
    if(found.size()>7)found.erase(found.begin());
    found.push_back({key,best});
    return {best.x,best.y,best.longs*part};
}
// The picture in points, and what its edges (top, right, bottom, left) keep for
// themselves. From the shape alone, never from the kind of device.
inline Seat seat(const float* box,const float* edge,bool corner,bool wide,bool wheel=false,bool rolling=false,const std::vector<Kept>& kept={}){
    if(wheel)return corner?free(box,edge,true,.62f,kept):free(box,edge,rolling,1,kept);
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
