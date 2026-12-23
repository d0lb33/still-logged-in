#pragma once
#include "drive.hpp"
#include "vehicles.hpp"
#include <array>
#include <string>
#include <vector>

struct MapPoint { float x=0, y=0; };
struct Road { int road; float width; std::vector<MapPoint> points; };
struct Lamp { float x,y,z,tall; };
struct Signal { float x,y,z,fx,fy,step; int node,branch; };
class Roads {
public:
    void load();
    void update(Drive& drive, float dt, float time);
    static int light(int node, int branch, float time);
    std::vector<vehicles::Car> visible;
    std::vector<Road> streets;
    std::vector<Lamp> lamps;
    std::vector<Signal> signals;
    std::string street;
    // Navigation follows the real road centre lines, including the curved hill.
    std::vector<MapPoint> route;
    MapPoint target{};
    bool navigating=false;
    float metres=0;
    void destination(MapPoint point, MapPoint at);
    void cancel() { navigating=false; route.clear(); metres=0; }
    void navigate(MapPoint at);
    int trafficCount() const { return int(actors.size()); }
private:
    struct Knot {
        float x,y,limit;
        int node,branch;
        float stop;
        int crossing=-1;
        bool left=false;
    };
    struct Driver { vehicles::Car car; int lane, index; float along; };
    std::vector<Driver> actors;
    std::vector<std::vector<Knot>> lanes;
    std::vector<Obstacle> obstacles;
    std::vector<std::string> names;
    struct Node { MapPoint p; int road; std::vector<int> links; };
    std::vector<Node> graph;
    int nearest(MapPoint p) const;
    int lastNode=-1;
};
