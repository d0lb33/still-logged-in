#include "crash.hpp"
#include "assets.hpp"
#include "ours.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <locale>
#include <memory>
#include <set>
#include <sstream>
#include <utility>

#include "crush.inl"
#include "smash.inl"
#include "wreck.inl"
#include "posts.inl"
#include "shards.inl"
#include "ours.inl"

namespace crash {
Scene scene;
int wrecks=4;
Sounds sounds;
const char* const kindNames[kinds]={"tall","old","signal","mast","sign","meter","box","bin","papers","hydrant","phone","chair","table"};

const Bones* bones(const std::string& model) {
    if(model=="halden")return &halden();
    // A kind is put together when somebody first needs it, and shared from then on.
    static const auto shapes=traffic(readAsset("frames.dat"));
    static std::map<std::string,std::unique_ptr<Bones>> made;
    const auto s=shapes.find(model);
    if(s==shapes.end())return nullptr;
    auto& b=made[model];
    if(!b)b.reset(new Bones(assemble(s->second,rate)));
    return b.get();
}
V4 moved(const Bones& b,const Harm& h,V3 p) {
    if(h.joints.size()!=b.at.size())return {};
    return between(b,p,[&](int i){return h.joints[i]-V4(b.at[i],0);});
}

const Make& make(Kind k) {
    static const Make makes[kinds]={
        {105000,.3f,.021f,.16f,0,.10f,118,.12f,"post_hit","post_fall",1},
        {135000,.1f,.205f,.315f,0,0,125,.06f,"post_iron",nullptr,.95f},
        {62000,.2f,.215f,.335f,0,.08f,95,.12f,"post_hit","post_fall",1.15f},
        {130000,.3f,.04f,-1,0,.10f,210,.12f,"post_hit","post_fall",.85f},
        {6500,.20f,.015f,.24f,0,.14f,14,.2f,"post_hit","knock_sign",1.6f},
        {22000,.12f,.045f,.24f,0,.07f,34,.12f,"post_hit","post_fall",1.45f},
        {24000,.06f,.01f,.1f,0,0,85,.12f,"car_crash_light",nullptr,.9f},
        {7000,.05f,-1,-1,0,0,48,.12f,"knock_bin",nullptr,.8f},
        {5000,.05f,-1,-1,0,0,90,.12f,"car_crash_light",nullptr,1.15f},
        {85000,.05f,.0335f,.115f,0,0,68,.1f,"post_iron",nullptr,1.2f},
        {40000,.12f,.04f,-1,0,0,210,.12f,"car_crash_light",nullptr,.8f},
        {400,.01f,-1,-1,0,0,6,.25f,"knock_sign",nullptr,1.25f},
        {700,.01f,-1,-1,0,0,14,.2f,"knock_sign",nullptr,1}};
    return makes[k];
}
const std::vector<Entry>& uproot() {
    static const auto list=[] {
        std::vector<Entry> out;
        const auto data=readAsset("uproot.dat");
        std::istringstream in(std::string(data.begin(),data.end()));
        in.imbue(std::locale::classic());
        std::string word;
        int many=0;
        if(!(in>>word>>many) || word!="uproot" || many<0 || many>10000)return out;
        for(int i=0;i<many;i++) {
            Entry e;
            std::string kind;
            int n=0;
            in>>e.block>>kind>>e.look>>e.at.x>>e.at.y>>e.at.z>>e.r>>e.high>>e.lamp>>n;
            const auto k=std::find(kindNames,kindNames+kinds,kind);
            if(!in || k==kindNames+kinds || n<0 || n>16)return std::vector<Entry>{};
            e.kind=Kind(k-kindNames);
            if(e.look=="-")e.look.clear();
            e.signals.resize(n);
            for(int& s:e.signals)in>>s;
            for(Lift* l:{&e.whole,&e.broken}) {
                int points=0;
                if(!(in>>points) || points<0 || points>200)return std::vector<Entry>{};
                l->touch.resize(points);
                for(auto& p:l->touch)in>>p.x>>p.y>>p.z;
                if(!points)continue;
                in>>l->middle.x>>l->middle.y>>l->middle.z;
                for(float& t:l->turn)in>>t;
                in>>l->near;
            }
            out.push_back(std::move(e));
        }
        return in?out:std::vector<Entry>{};
    }();
    return list;
}
}
