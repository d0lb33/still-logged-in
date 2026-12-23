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
    struct Person {
        int id=0, model=0;
        float x=0,y=0,z=0,yaw=0,walked=0,speed=0,rest=0,mouth=0,ahead=0;
    };
    std::vector<Person> people;
    int crowdLayers=0;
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
    struct Walkway { std::vector<MapPoint> path; };
    struct Stroller { Person who; int path; float along,pace,wait; int direction; };
    struct Figure {float pace,mouth,ahead;};
    std::vector<Figure> figures;
    std::vector<Walkway> pavements;
    std::vector<Stroller> residents;
    void makePavements(const CityGround&);
    void stroll(const Drive&,float);
    int nearest(MapPoint p) const;
    int lastNode=-1;
};
