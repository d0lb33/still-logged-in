#pragma once
#include "drive.hpp"
#include "vehicles.hpp"
#include "loose.hpp"
#include "places.hpp"
#include "pileup.hpp"
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

struct MapPoint { float x=0, y=0; };
struct Road { int road; float width; std::vector<MapPoint> points; };
struct Lamp { float x,y,z,tall; };
struct Signal { float x,y,z,fx,fy,step; int node,branch; }; // branch: the road it speaks to

// The streets of the open city and whatever moves in them. Traffic, loose
// things and the guide are ports of the native game's; this ties them to the
// car and the walker, and hands the pictures and the sounds what they need.
class Roads {
public:
    void load();
    void update(Drive& drive, float dt, float time);
    void after(const Drive& drive); // once the car has moved too: where a crash took the others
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
    int trafficCount() const { return city?int(city->autos.size()):0; }

    // What there was to hear since the last look. Emptied by whoever plays it.
    struct Horn { float x,y,z; bool big; };
    std::vector<Horn> horns;
    std::vector<loose::Knock> knocks;

    // The way there. route, target and metres say the same as guide.
    places::Guide guide;
    std::string street;
    std::vector<MapPoint> route;
    MapPoint target{};
    bool navigating=false;
    float metres=0;
    // via: places to pass on the way there.
    void destination(MapPoint point, MapPoint at, const std::vector<MapPoint>& via={}, float yaw=0);
    void head(int place, MapPoint at);
    void cancel();
    void navigate(MapPoint at);

    // The seventeen places. They are found by going there, outside the story.
    const std::vector<Plan::Place>& spots() const;
    places::Way wayTo(int place,MapPoint from,float yaw) const;
    bool exploring=false;
    std::vector<bool> visited;
    int found=-1;                        // just reached for the first time
    float foundLeft=0;                   // seconds its name still stands there
    int places() const;                  // how many have been found
    bool unsaved=false;                  // found one: worth writing down at once

    // Arriving, leaving, saving. The first evening starts at the lookout.
    void begin(Drive&);
    bool resume(Drive&,const std::string& saved);
    std::string remember(const Drive&) const;
    // The car at the kerb beside a place, pointing the way the traffic goes, or
    // the way it was going (a yaw) when that is asked for.
    void park(Drive&,MapPoint near,bool seated,const float* facing=nullptr);
    void travel(Drive&,MapPoint to,const float* facing=nullptr);
    // To a free place at the kerb close by, on its wheels, where both can get in.
    void right(Drive&);
    // There is a reason to stand still: a crossing with lights, or somebody in front.
    bool queuing(const Drive&) const;
    void recover(Drive& d) {d.mend();travel(d,{d.car.x,d.car.y});} // whole again, at the kerb
    int rescues=0;       // how often a story had to be helped on: see stranded()
    float dark=0;        // 1 when that happened, for whoever draws the picture; he sets it back
    // For test runs of crashes.
    void clear(MapPoint round,float within) {if(city)city->clear({round.x,round.y},within);}
    int put(const std::string& model,MapPoint at,float yaw,float speed=0); // its number, or -1
    const Pileup* others() const {return pileup.get();}
    const traffic::City* streetLife() const {return city.get();}
private:
    struct Figure {float pace,mouth,ahead;};
    // How whoever sits in a car is thrown about, and where they look.
    struct Sitting {
        space::V3 at,speed,before,push;
        space::V2 lean,going,look[2],turning[2];
        float yaw=0,bend=0,hit=-100,time=0,seen=0;
        bool known=false;
    };
    std::shared_ptr<Plan> plan;
    std::shared_ptr<places::Streets> known;
    std::shared_ptr<traffic::City> city;
    std::shared_ptr<Pileup> pileup;      // after the traffic, whose cars it bends
    std::shared_ptr<loose::Things> things;
    std::vector<Figure> figures;
    std::unordered_map<int,Sitting> seats;
    std::unordered_map<int,float> still,honked;
    std::vector<int> cars,small;
    std::vector<motor::Mover> sent;
    bool fresh=true;
    float wait=5;
    space::V2 last;
    struct {space::V2 at;float t=0;} stuck,penned;
    void stranded(Drive&,float dt);
    static void place(vehicles::Car&,const traffic::Auto&);
    void react(Drive&);
    void surround(Drive&);
    void show(const Drive&,float dt,float time);
    void ride(vehicles::Car&,const traffic::Auto&,float dt,float time);
    void discover(space::V2 at,float dt);
    void follow();
};
