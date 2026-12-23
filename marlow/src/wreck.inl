// Included by crash.cpp. In the order of city/Wreck.swift.
namespace crash {
Dice dice;

// Roam.lights.
const Lamps& lampsOf(const std::string& model) {
    static const std::map<std::string,Lamps> lamps=[] {
        const Lamps sedan{{{.505f,-2.11f,.605f},{.686f,-2.08f,.605f},{.655f,2.12f,.705f},{.426f,2.15f,.705f},{.531f,2.14f,.747f}}};
        return std::map<std::string,Lamps>{
            {"halden",{{{.479f,-2.166f,.678f},{.738f,-2.126f,.678f},{.62f,2.16f,.748f},{.738f,2.136f,.748f},{.738f,2.128f,.829f}}}},
            {"sedan",sedan},{"police",sedan},
            {"hatch",{{{.479f,-1.72f,.582f},{.635f,-1.69f,.588f},{.590f,1.71f,.658f},{.590f,1.69f,.801f},{.590f,1.70f,.737f}}}},
            {"estate",{{{.485f,-2.19f,.623f},{.680f,-2.16f,.623f},{.645f,2.22f,.620f},{.645f,2.22f,.722f},{.645f,2.22f,.799f}}}},
            {"taxi",{{{.56f,-2.31f,.682f},{.650f,-2.31f,.530f},{.693f,2.30f,.733f},{.541f,2.32f,.733f},{.421f,2.32f,.768f}}}},
            {"coupe",{{{.40f,-2.09f,.569f},{.525f,-2.05f,.365f},{.545f,2.10f,.675f},{.415f,2.12f,.675f},{.290f,2.13f,.675f}}}},
            {"pickup",{{{.586f,-2.37f,.695f},{.600f,-2.38f,.527f},{.838f,2.40f,.705f},{.838f,2.40f,.814f},{.836f,2.40f,.901f}}}},
            {"van",{{{.585f,-2.38f,.700f},{.757f,-2.34f,.705f},{.851f,2.46f,.770f},{.850f,2.46f,.896f},{.848f,2.46f,.996f}}}},
            {"bus",{{{.85f,-5.36f,.689f},{.780f,-5.38f,.882f},{1.026f,5.37f,.775f},{1.026f,5.37f,.955f},{1.026f,5.37f,1.120f}}}},
            {"lorry",{{{.660f,-3.46f,.570f},{.829f,-3.46f,.570f},{.942f,3.38f,.515f},{.808f,3.38f,.515f},{.665f,3.38f,.515f}}}}};
    }();
    const auto l=lamps.find(model);
    return l==lamps.end()?lamps.at("sedan"):l->second;
}

Wreck::Wreck(Crush& m,const Lamps& l,bool ours):metal(m),places(l),own(ours) {
    dying.fill(-1);
    const Shape& s=metal.bones.shape;
    core={s.half[1]*.4f,s.rows[1]+.17f,.55f};
    // The frame of each pane: how far its corners have gone against each other, and what was hit near it.
    panes={{{{0,-.47f,1.14f},{{{-.70f,-.71f,.93f},{.70f,-.71f,.93f},{-.55f,-.24f,1.34f},{.55f,-.24f,1.34f}}}},
            {{.72f,.2f,1.12f},{{{.78f,-.45f,.93f},{.78f,1,.94f},{.64f,-.1f,1.31f},{.64f,.8f,1.31f}}}},
            {{-.72f,.2f,1.12f},{{{-.78f,-.45f,.93f},{-.78f,1,.94f},{-.64f,-.1f,1.31f},{-.64f,.8f,1.31f}}}},
            {{0,1.36f,1.15f},{{{-.69f,1.54f,.95f},{.69f,1.54f,.95f},{-.55f,1.19f,1.34f},{.55f,1.19f,1.34f}}}}}};
    if(own || s.roof.empty())return;
    const int a=s.roof.begin()->first,b=s.roof.rbegin()->first;
    if(!(a>0 && b+1<int(s.rows.size())))return;
    // Any other car: its glass stands between the rows of its frame.
    auto low=[&](int j,float x){return V3(x*s.half[j]*.9f,s.rows[j],s.top[j]);};
    auto high=[&](int j,float x){const V3 r=s.roof.at(j);return V3(x*r.z,s.rows[j],r.y);};
    auto pane=[](V3 p,V3 q,V3 r,V3 t){return Pane{(p+q+r+t)/4,{{p,q,r,t}}};};
    const int c=std::min(b,a+2);
    panes={{pane(low(a-1,-1),low(a-1,1),high(a,-1),high(a,1)),pane(low(a,1),low(c,1),high(a,1),high(c,1)),
            pane(low(a,-1),low(c,-1),high(a,-1),high(c,-1)),pane(low(b+1,-1),low(b+1,1),high(b,-1),high(b,1))}};
}
void Wreck::mend() {
    metal.mend();
    harm.version=0;harm.joints.clear();harm.rub.clear();harm.lamps.fill(1);harm.cracks.fill({});harm.leaks=false;
    dying.fill(-1);steam=0;leak=-1;
}
// Once a picture.
void Wreck::update(float dt) {
    if(untouched())return;
    if(leak<0)for(float x:{-1.f,0.f,1.f})if(len(metal.moved({core.x*x,core.y,core.z}).xyz())>.10f){leak=0;break;}
    harm.leaks=leak>=0;
    if(leak>=0){leak+=dt;steam=std::min(1.f,std::max(0.f,leak-.25f)/1.6f)*std::max(0.f,1-std::max(0.f,leak-25)/65);}
    if(metal.version!=harm.version) {
        harm.version=metal.version;harm.joints=metal.rest;harm.rub=metal.rub;
        for(int i=0;i<10;i++)if(dying[i]<0) {
            // A lamp goes when its bracket is bent or something has hit it. It sits in rubber and gives a little.
            const V3 p=side(i);
            const float hurt=len(metal.moved(p).xyz())/(i<2?.16f:.12f)+metal.rubbed(p)/.6f;
            if(!(hurt>1))continue;
            dying[i]=0;
            life[i]=i<2?dice.roll(.35f,.9f):dice.roll(.05f,.4f);
            if(i<2)tell({Event::headlight,0,i,!spare && dying[0]>=0 && dying[1]>=0});else tell({Event::lamp,0,i});
        }
        glass();
    }
    for(int i=0;i<10;i++)if(dying[i]>=0) {
        dying[i]+=dt;
        const float t=dying[i],k=std::max(0.f,1-t/life[i]);
        // It stutters, with longer and longer gaps, burns up blue-white once and is gone.
        const float beat=std::sin(t*61+float(i)*2)+std::sin(t*37+float(i))*.8f;
        if(i<2 && spare && dying[1-i]>=0 && (dying[1-i]>t || (dying[1-i]==t && i==1))){harm.lamps[i]=std::max(.55f,k);continue;}
        harm.lamps[i]=k<=0?0:beat>.9f-k*1.7f?.35f+.65f*k:.04f;
    }
}
void Wreck::glass() {
    for(int i=0;i<4;i++) {
        const auto& p=panes[i];
        V3 go[4],mean;
        for(int k=0;k<4;k++){go[k]=metal.moved(p.corners[k]).xyz();mean+=go[k];}
        mean=mean/4;
        float most=-1;
        int worst=0;
        for(int k=0;k<4;k++){const float d=len(go[k]-mean);if(d>most){most=d;worst=k;}}
        const float twist=most/.012f/metal.tough+metal.peak/(metal.tough*metal.tough)/9.81f/(i==0?26:80); // stubborn metal stops harder, but it is still only a knock
        if(!(twist>(i==0?1:2.6f) && twist>harm.cracks[i].w*1.15f))continue;
        if(harm.cracks[i].w==0){harm.cracks[i]={p.middle+(p.corners[worst]-p.middle)*.36f,twist};tell({Event::glass,0,i});}
        else harm.cracks[i].w=twist;
    }
}
}
