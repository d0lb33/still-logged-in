// Included by crash.cpp. In the order of city/Shards.swift.
namespace crash {
Shards::Shards() {
    const auto data=readAsset("uproot.dat");
    const std::string text(data.begin(),data.end());
    const auto from=text.rfind("bits ");
    if(from==std::string::npos)return;
    std::istringstream in(text.substr(from+5));
    in.imbue(std::locale::classic());
    int many=0;
    in>>many;
    for(int i=0;i<many && i<200;i++){Shape s;if(in>>s.name>>s.high)shapes.push_back(s);}
}
void Shards::spill(const char* what,int n,V3 at,V3 v,float spread,float burst) {
    int kinds[32],many=0;
    for(int i=0;i<int(shapes.size()) && many<32;i++)if(!shapes[i].name.compare(0,std::strlen(what),what))kinds[many++]=i;
    if(!many || n<1)return;
    if(bits.empty() || gap(home,at)>400){bits.clear();home=at;}
    auto any=[](float lo) {const float a=dice.roll(-1,1),b=dice.roll(-1,1),c=dice.roll(lo,1);return V3(a,b,c);};
    for(int i=0;i<n;i++) {
        const int s=kinds[std::min(many-1,int(dice.roll()*float(many)))];
        Piece b{s,at,{},{},{},shapes[s].high};
        V3 off=any(-1);off.z*=.5f;
        b.at+=off*spread;
        b.q=Quat::about(dice.roll(0,6.28f),unit(any(-1)+V3(0,0,.01f)));
        const float along=dice.roll(.25f,1);
        V3 out=any(0);out.z=.1f+out.z;
        b.v=v*along+out*burst;
        b.w=any(-1)*18;
        b.light=!std::strcmp(what,"leaf");
        bits.push_back(b);
    }
    if(bits.size()>160)bits.erase(bits.begin(),bits.end()-160);
    version++;
}
void Shards::crumbs(V3 at,float size,float much) {
    const float yaw=dice.roll(0,6.28f);
    stains.push_back({at,yaw,size,much,dice.roll(),false,0});
    trim();
}
// It runs out under the car: a pool where it stands, drops along the way where it goes.
void Shards::leak(V3 at,float speed,float hard,float dt) {
    if(!(hard>0))return;
    if(speed<.4f) {
        const auto s=std::find_if(stains.rbegin(),stains.rend(),[&](auto& p){return p.wet && p.grow>0 && gap(p.at,at)<.5f;});
        if(s!=stains.rend()){s->size=std::min(.62f,s->size+dt*.020f*hard);s->much=std::min(1.f,s->much+dt*.12f);return;}
        const float yaw=dice.roll(0,6.28f);
        stains.push_back({at,yaw,.16f,.3f,dice.roll(),true,1});
    } else {
        drip+=dt*hard*(1.5f+std::min(6.f,speed)*.4f);
        if(!(drip>1))return;
        drip=0;
        const float x=dice.roll(-.2f,.2f),y=dice.roll(-.2f,.2f),yaw=dice.roll(0,6.28f),size=dice.roll(.05f,.16f),much=dice.roll(.5f,.9f);
        stains.push_back({at+V3(x,y,0),yaw,size,much,dice.roll(),true,0});
    }
    trim();
}
void Shards::step(float dt,const Floor& ground) {
    bool any=false;
    for(auto& b:bits) {
        if(!b.flies)continue;
        any=true;
        b.age+=dt;
        if(b.light){b.v*=std::exp(-dt*2.6f);b.v.z+=6*dt;} // the air carries it
        b.v.z-=9.81f*dt;b.at+=b.v*dt;
        const float s=len(b.w);
        if(s>1e-3f)b.q=(Quat::about(s*dt,b.w/s)*b.q).unit();
        const V2 g=b.at.plan();
        const float z=ground.height(g)+b.high+.002f;
        if(b.at.z<z) {
            b.at.z=z;
            const float into=b.v.z;
            b.v={b.v.x*.72f,b.v.y*.72f,into<-.7f?-into*.28f:0};b.w*=.6f;
            if(len(b.v)<.5f || b.age>5) {           // lies flat on whichever side is nearer
                const V3 n=ground.normal(g),up=b.q.act({0,0,1});
                b.q=(space::between(up,dot(up,n)<0?-n:n)*b.q).unit();b.flies=false;b.v={};
            }
        }
        const Clear c=ground.clear(g);
        if(c.distance<.03f) {
            const float into=dot(b.v.plan(),c.away);
            if(into<0)b.v-=V3(c.away*(into*1.3f),0);
        }
        if(!(len2(b.at)<1e12f)){b.flies=false;b.at=home;}
    }
    if(any)version++;
}
}
