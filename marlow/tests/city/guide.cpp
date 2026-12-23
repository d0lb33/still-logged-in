// See tests/city/guide/main.swift.
#include "plan.hpp"
#include "places.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
using namespace space;
int main() {
    Plan plan;
    plan.load();
    places::Streets streets;
    streets.make(plan);
    places::Guide guide;
    guide.streets=&streets;
    const float turned[]={0,.4f,3.5f};
    for(auto& a:plan.places)for(auto& b:plan.places)if(a.id!=b.id)for(int k=0;k<3;k++) {
        const auto r=streets.route(a.at,k?&turned[k]:nullptr,b.at);
        if(r.empty()){std::printf("%s %s none\n",a.id.c_str(),b.id.c_str());continue;}
        std::printf("%s %s %.2f %.2f %.2f %zu ",a.id.c_str(),b.id.c_str(),k?turned[k]:-1.f,r.length(),r.seconds,r.points.size());
        for(size_t i=0;i<r.turns.size();i++)std::printf("%s%s %d %.2f",i?"/":"",r.turns[i].onto.c_str(),r.turns[i].side,r.turns[i].at);
        std::printf(" %s\n",places::byCar(r.seconds).c_str());
    }
    double clock=0;
    const int count=int(plan.places.size());
    for(int n=0;n<count;n++) {
        const auto &b=plan.places[n],&a=plan.places[(n*5+3)%count];
        if(a.id==b.id)continue;
        const auto whole=streets.route(a.at,nullptr,b.at);
        guide.driving=n%3!=0;guide.miles=n%2==0;
        guide.head({b.at,b.name,n},a.at,0,clock);
        float s=0;
        std::string said;
        while(s<whole.length()+40 && guide.active) {
            size_t i=std::lower_bound(whole.along.begin(),whole.along.end(),s)-whole.along.begin();
            i=std::max<size_t>(1,std::min(i,whole.points.size()-1));
            const V2 p=whole.points[i-1],d=unit(whole.points[i]-p);
            const float off=n%4==1 && s>90 && s<150?30:0;
            guide.update(p+d*std::min(s-whole.along[i-1],whole.along[i]-whole.along[i-1])+V2{d.y,-d.x}*off,std::atan2(d.x,d.y)+(n%5==2 && s<60?3:0),clock);
            const std::string now=guide.road+"|"+guide.hint+"|"+std::to_string(guide.side)+"|"+(guide.about?"true":"false");
            if(now!=said){said=now;std::printf("%s %.2f %s %.2f\n",b.id.c_str(),s,now.c_str(),guide.done);}
            s+=11.f/30;clock+=1./30;
        }
        std::printf("%s end %.2f %s\n",b.id.c_str(),s,guide.active?"false":"true");
    }
}
