// The counterpart of tests/city/forget/main.swift, and what forgetting costs.
#include "drive.hpp"
#include "ours.hpp"
#include <chrono>
#include <cstdio>
int main() {
    CityGround g;
    if(!g.load())return 1;
    double worst=0;
    std::vector<float> first;
    auto look=[&](bool print) {
        std::vector<float> all;
        int k=0;
        for(auto& e:crash::uproot()) {
            if(print)std::printf("%d",k++);
            for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){all.push_back(g.clear(e.at.plan()+space::V2{float(x),float(y)}*.8f).distance);if(print)std::printf(" %.3f",all.back());}
            if(print)std::puts("");
        }
        return all;
    };
    first=look(false);
    for(auto& e:crash::uproot()) {
        const auto a=std::chrono::steady_clock::now();
        g.forget(e.at.plan(),e.r);
        worst=std::max(worst,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-a).count());
    }
    look(true);
    g.recall();
    std::fprintf(stderr,"forgetting a post: %.2f ms at most; %s\n",worst,look(false)==first?"all of it comes back":"NOT ALL COMES BACK");
    return look(false)!=first;
}
