#pragma once
#include "ours.hpp"
#include "traffic.hpp"

// The metal of everybody else's cars. A car of the traffic is a stiff box
// until it is about to be hit hard; then it gets bones, folds like the
// player's, and keeps its shape. A port of city/Pileup.swift.
class Pileup:public crash::Others {
public:
    struct Guest {
        int id;
        traffic::Auto* car;                         // good until the traffic moves on
        crash::Crush metal;
        crash::Wreck wreck;
        bool bent=false;                            // it is drawn as it is
        bool up=false;
        space::V3 from;
        bool hurt() const {return !wreck.untouched();}
        Guest(traffic::Auto& a,const crash::Bones& b):id(a.id),car(&a),metal(b),wreck(metal,crash::lampsOf(traffic::kindNames[a.kind]),false) {}
    };
    std::vector<std::unique_ptr<Guest>> guests;
    Pileup(traffic::City&,std::shared_ptr<crash::Ours>,const space::Floor&);
    ~Pileup() override;
    Guest* find(int id) const;
    // Before the cars move: who could be hit hard within the next moments?
    void before(space::V2 p,space::V2 v);
    void after(float dt) override;
    void update(float dt) override;
    void hulls(space::V2 near,std::vector<crash::Posts::Pusher>&) override;
    void tell(crash::Scene&,crash::Sounds&) override;
    void felt(int id,float blow) override;
private:
    traffic::City& city;
    std::shared_ptr<crash::Ours> ours;
    const space::Floor& ground;
    struct Close {Guest* g;float far;};
    std::vector<Close> list;
    std::vector<traffic::Auto*> wild;
    float soon[traffic::kinds];
    int shown() const {int n=0;for(auto& g:guests)n+=g->bent;return n;}
    Guest* guest(traffic::Auto&);
    void tend(int most);
    void tick(float dt);
    void tyres(crash::Crush&,float dt) const;
};
