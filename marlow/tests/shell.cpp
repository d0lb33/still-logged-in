// The same strokes of a finger as the Swift phone was given, and what became of
// them: springs, lists and gestures against its numbers.
// Usage: shell numbers.txt   (without the file it only checks what must hold)
#include "shell.hpp"
#include <fstream>
#include <iostream>
#include <sstream>

using namespace handset;
static std::vector<std::string> out;
static int bad=0;
static void ok(bool yes,const char* what){if(!yes){std::cerr<<"FAILED "<<what<<'\n';++bad;}}
template<class... A> static void say(const char* f,A... a){char s[400];std::snprintf(s,sizeof s,f,a...);out.push_back(s);}
static void log(const Shell& s,const char* n,int i){
    std::string l=s.layer();
    for(auto& c:l)if(c==' ')c='_';
    say("%s %d %s y %.3f front %.4f drift %.3f %.3f deep %.4f lock %.4f sheet %.4f drop %.4f",n,i,l.c_str(),
        s.y("list"),s.front.at,s.driftX.at,s.driftY.at,s.depth(s.app).at,s.lock.at,s.sheet.at,s.drop.at);
}
static void stroke(const char* n,Shell& s,P2 a,P2 b,int steps,int after=60){
    double c=100;
    s.down(a,c);
    for(int i=1;i<=steps;i++){
        c+=1/60.;
        float f=float(i)/steps;
        s.move({a.x+(b.x-a.x)*f,a.y+(b.y-a.y)*f},c);s.step(1/60.f);log(s,n,i);
    }
    s.up(b,c);
    for(int i=0;i<after;i++){s.step(1/60.f);log(s,n,steps+1+i);}
}
static Shell fresh(App a,bool deep=false,bool locked=false){
    Shell s(locked,a);
    s.open(a,deep,true);
    Spot list;list.id="list";list.layer=s.layer();list.rect={0,72,172,280};list.act.kind=Act::area;
    s.spots={list};s.measured("list",700,280);
    return s;
}
static void strokes(){
    Glide g;
    g.goal=1;for(int i=0;i<40;i++){g.step(1/60.f);say("glide %d %.5f %.4f",i,g.at,g.speed);}
    g=Glide(0,14);
    g.goal=1;for(int i=0;i<20;i++){g.step(.033f);say("slow %d %.5f %.4f",i,g.at,g.speed);}
    auto one=[](const char* n,Shell s,P2 a,P2 b,int steps,int after=60){stroke(n,s,a,b,steps,after);};
    const App m=App::messages,p=App::phone;
    one("fling",fresh(m),{86,300},{86,200},8,150);one("slow-pull",fresh(m),{86,300},{80,250},40);one("over-top",fresh(m),{86,150},{86,250},12,90);
    auto e=fresh(m);e.scroll("list",400);stroke("over-end",e,{86,300},{86,120},6,120);
    one("home",fresh(m),{86,368},{100,250},10);one("home-not",fresh(m),{86,368},{90,340},30);
    one("back",fresh(m,true),{6,180},{100,190},10);one("back-not",fresh(m,true),{6,180},{40,182},30);
    one("unlock",fresh(p,false,true),{86,300},{86,200},8);
    auto sh=fresh(p);sh.sheet.set(1);stroke("sheet",sh,{86,200},{86,240},10);
    auto ba=fresh(p);ba.notify({p,"a","b",{}});for(int i=0;i<60;i++)ba.step(1/60.f);
    stroke("banner",ba,{86,60},{86,30},6);
}
// What PhoneTest asks of the thing itself.
static void rules(){
    Shell s(false,App::phone);
    int did=0,no=0;
    auto key=[&](const char* id,Box r,bool on,const char* area=""){
        Spot k;k.id=id;k.layer=s.layer();k.rect=r;k.on=on;k.area=area;k.act.go=[&]{did++;};s.spots.push_back(k);
    };
    s.refused=[&]{no++;};
    key("one",{20,100,50,44},true);key("grey",{100,100,50,44},false);
    auto tap=[&](P2 p){s.down(p,0);s.up(p,.05);};
    tap({40,120});ok(did==1,"a key answers");
    tap({74,120});ok(did==2 && s.met=="one","a thumb is wider than a key");
    tap({120,120});ok(did==2 && no==1 && s.no==1 && s.missed==0,"a grey key keeps its touch and says no");
    tap({86,300});tap({86,300});ok(s.missed==2,"touches that meet nothing are counted");
    s.down({40,120},0);s.move({47,133},.1);s.up({47,133},.2);ok(did==3,"a rolling thumb still presses");
    s.down({40,120},0);s.move({40,190},.1);s.up({40,190},.2);ok(did==3,"a finger that leaves does not");
    s.down({40,120},0);s.up({40,120},.1,false);ok(did==3,"a finger taken away does not");
    // a list: what is scrolled out of it cannot be pressed, and a running one is only stopped
    s.spots.clear();
    Spot v;v.id="l";v.layer=s.layer();v.rect={0,72,172,200};v.act.kind=Act::area;s.spots.push_back(v);
    s.measured("l",900,200);key("row",{0,250,172,44},true,"l");
    tap({86,285});ok(did==3,"below the list nothing is pressed");
    tap({86,260});ok(did==4,"in the list it is");
    s.down({86,200},0);s.move({86,120},.05);s.up({86,120},.06);s.step(.016f);
    ok(s.y("l")>70,"it runs");tap({86,260});ok(did==4,"the touch that stops it presses nothing");
    s.scroll("l",9999);ok(s.y("l")==700,"it ends where it ends");
    Sum c;
    for(auto k:{"7","×","6","="})c.press(k);
    ok(c.shown=="42","seven times six");
    for(auto k:{"C","1","÷","0","="})c.press(k);
    ok(c.shown=="Error","nothing by nothing");
    for(auto k:{"C","1","÷","3","="})c.press(k);
    ok(c.shown=="0.333333","a third");
    for(auto k:{"C","2","+","3","+","4","="})c.press(k);
    ok(c.shown=="9","one after another");
    Shell w(false,App::recorder);
    w.wide=true;P2 q=w.upright(w.turned(P2{30,90}));
    ok(std::abs(q.x-30)<1e-4 && std::abs(q.y-90)<1e-4,"there and back on its side");
    Glide still;still.goal=1;for(int i=0;i<200;i++)still.step(1/60.f);
    ok(!still.moves() && still.at==1,"a drawer comes to rest");
    Glide slow;slow.goal=1;float most=0;for(int i=0;i<30;i++){slow.step(.1f);most=std::max(most,slow.at);}
    ok(most<=1,"never past its end");
}
int main(int n,char** a){
    rules();strokes();
    if(n>1){
        std::ifstream f(a[1]);
        std::string line;
        size_t i=0;double worst=0;int off=0;
        for(;std::getline(f,line);i++){
            if(i>=out.size()){ok(false,"more lines than ours");break;}
            std::istringstream x(line),y(out[i]);
            std::string p,q;
            bool same=true;
            while(x>>p){
                if(!(y>>q)){same=false;break;}
                char *e1,*e2;double u=std::strtod(p.c_str(),&e1),v=std::strtod(q.c_str(),&e2);
                if(*e1 || *e2)same&=p==q;
                else{worst=std::max(worst,std::abs(u-v));same&=std::abs(u-v)<=.02+.0005*std::abs(u);}
            }
            if(!same && ++off<6)std::cerr<<"swift "<<line<<"\nours  "<<out[i]<<'\n';
        }
        ok(!off && i==out.size(),"the numbers of the Swift phone");
        std::cout<<i<<" lines against Swift, furthest apart "<<worst<<", "<<off<<" differ\n";
    }
    std::cout<<(bad?"FAILED":"shell ok")<<'\n';
    return bad!=0;
}
