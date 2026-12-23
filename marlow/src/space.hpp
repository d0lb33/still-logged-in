#pragma once
#include <algorithm>
#include <cmath>

// Small vectors for the parts of the open city that have to move exactly as
// they do in the native game: the car, the traffic and what it knocks over.
namespace space {
constexpr float pi=3.14159265358979f;
struct V2 {
    float x=0,y=0;
    V2 operator+(V2 b) const {return {x+b.x,y+b.y};}
    V2 operator-(V2 b) const {return {x-b.x,y-b.y};}
    V2 operator-() const {return {-x,-y};}
    V2 operator*(float n) const {return {x*n,y*n};}
    V2 operator/(float n) const {return {x/n,y/n};}
    V2& operator+=(V2 b) {x+=b.x;y+=b.y;return *this;}
    V2& operator-=(V2 b) {x-=b.x;y-=b.y;return *this;}
    V2& operator*=(float n) {x*=n;y*=n;return *this;}
    bool operator==(V2 b) const {return x==b.x && y==b.y;}
};
struct V3 {
    float x=0,y=0,z=0;
    V3()=default;
    V3(float a,float b,float c):x(a),y(b),z(c) {}
    V3(V2 p,float c):x(p.x),y(p.y),z(c) {}
    V3 operator+(V3 b) const {return {x+b.x,y+b.y,z+b.z};}
    V3 operator-(V3 b) const {return {x-b.x,y-b.y,z-b.z};}
    V3 operator-() const {return {-x,-y,-z};}
    V3 operator*(float n) const {return {x*n,y*n,z*n};}
    V3 operator/(float n) const {return {x/n,y/n,z/n};}
    V3& operator+=(V3 b) {return *this=*this+b;}
    V3& operator-=(V3 b) {return *this=*this-b;}
    V3& operator*=(float n) {return *this=*this*n;}
    V2 plan() const {return {x,y};}
};
inline float dot(V2 a,V2 b) {return a.x*b.x+a.y*b.y;}
inline float dot(V3 a,V3 b) {return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V3 cross(V3 a,V3 b) {return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class V> float len2(V a) {return dot(a,a);}
template<class V> float len(V a) {return std::sqrt(dot(a,a));}
template<class V> float gap(V a,V b) {return len(a-b);}
template<class V> V unit(V a) {return a/len(a);}
inline float mix(float a,float b,float t) {return a+(b-a)*t;}
template<class V> V mix(V a,V b,float t) {return a+(b-a)*t;}
inline float clamp(float x,float a,float b) {return std::min(std::max(x,a),b);}
inline float smooth(float a,float b,float x) {const float t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t);}
// The same angle between minus and plus half a turn.
inline float turnOf(float a) {return a-std::round(a/(2*pi))*2*pi;}

struct Quat {
    float x=0,y=0,z=0,w=1;
    static Quat about(float angle,V3 n) {
        const float s=std::sin(angle/2);
        return {n.x*s,n.y*s,n.z*s,std::cos(angle/2)};
    }
    Quat operator*(Quat b) const {
        return {w*b.x+x*b.w+y*b.z-z*b.y,w*b.y-x*b.z+y*b.w+z*b.x,
                w*b.z+x*b.y-y*b.x+z*b.w,w*b.w-x*b.x-y*b.y-z*b.z};
    }
    Quat back() const {return {-x,-y,-z,w};}
    Quat unit() const {
        const float n=1/std::sqrt(x*x+y*y+z*z+w*w);
        return {x*n,y*n,z*n,w*n};
    }
    V3 act(V3 v) const {
        const V3 u{x,y,z},t=cross(u,v)*2;
        return v+t*w+cross(u,t);
    }
};
// Shortest turn that takes the unit vector a to b.
inline Quat between(V3 a,V3 b) {
    const V3 n=cross(a,b);
    return Quat{n.x,n.y,n.z,1+dot(a,b)}.unit();
}
// Two poses of one car are never more than a degree apart, so a straight
// blend is the same as an arc.
inline Quat blend(Quat a,Quat b,float t) {
    const float s=a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w<0?-t:t,k=1-t;
    return Quat{a.x*k+b.x*s,a.y*k+b.y*s,a.z*k+b.z*s,a.w*k+b.w*s}.unit();
}

// The solid city as cars, traffic and loose things feel it.
struct Clear {float distance;V2 away;};
struct Floor {
    virtual ~Floor()=default;
    virtual float height(V2) const=0;
    virtual V3 normal(V2) const=0;
    virtual int surface(V2) const=0;
    virtual Clear clear(V2) const=0;
};
}
