// The car is crashed in the real city, by the game's own steps, without
// pictures: game3d/App/CrashTour.swift. Then two hundred pile-ups at random.
#include "crash.hpp"
#include "drive.hpp"
#include "ours.hpp"
#include "roads.hpp"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string>
using namespace space;
static int bad=0;
static void check(const std::string& what,bool ok) {std::printf("%s  %s\n",ok?"  ok ":"  BAD",what.c_str());bad+=!ok;}
static double now() {return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();}
struct Other {const char* model;V2 at;float yaw,mph;};
constexpr float mph=.44704f,degrees=pi/180;

struct Play {
    Drive game;
    Roads roads;
    float clock=0;
    double slowest=0,all=0;
    int steps=0;
    std::vector<crash::Broke> broke;
    std::vector<crash::News> news;
    std::vector<std::string> knocks;
    void tick(Controls c={}) {
        clock+=1/60.f;
        const double a=now();
        roads.update(game,1/60.f,clock);
        game.update(1/60.f,c);
        roads.after(game);
        const double took=now()-a;
        slowest=std::max(slowest,took);all+=took;steps++;
        auto& s=crash::sounds;
        for(auto& b:s.broke)broke.push_back(b);
        for(auto& n:s.news)news.push_back(n);
        for(auto& k:s.knocks)knocks.push_back(k.sound);
        s.broke.clear();s.news.clear();s.knocks.clear();
    }
    void pass(float s,Controls c={}) {for(int i=0;i<int(s*60);i++)tick(c);}
    crash::Ours& ours() {return *game.metal;}
    // Hits p on its way turn at v, whatever stands there.
    void run(V2 p,float turn,float v,const std::vector<Other>& cars={},float lead=1.1f) {
        const V2 way{std::sin(turn),std::cos(turn)},from=p-way*(v*lead);
        roads.travel(game,{from.x,from.y});
        pass(.5f);
        roads.clear({p.x,p.y},45);
        for(auto& c:cars)if(roads.put(c.model,{c.at.x,c.at.y},c.yaw*degrees,c.mph*mph)<0){std::printf("no %s\n",c.model);bad++;}
        game.launch(from.x,from.y,turn,v);
        broke.clear();news.clear();knocks.clear();slowest=all=0;steps=0;
    }
    bool sound() {
        auto fine=[](float x){return std::isfinite(x);};
        bool ok=ours().metal.fine() && fine(game.car.x) && fine(game.car.y) && fine(game.car.z) && fine(game.camera.x) && fine(game.camera.pitch);
        for(auto& g:roads.others()->guests) {
            ok&=g->metal.fine() && fine(g->car->at.x) && fine(g->car->z) && fine(g->car->heading);
            for(int i=0;i<g->metal.n;i++)ok&=gap(g->metal.rest[i].xyz(),g->metal.bones.at[i])<3;
        }
        for(auto& c:roads.visible)ok&=fine(c.x) && fine(c.z) && fine(c.yaw) && fine(c.pitch) && fine(c.roll);
        for(auto& d:ours().posts.downs)ok&=fine(d.at.x) && fine(d.q.w) && fine(d.v.x) && d.at.z>d.foot.z-3;
        for(auto& b:ours().shards.bits)ok&=fine(b.at.x) && fine(b.q.w);
        return ok;
    }
    int hurt() {int n=0;for(auto& g:roads.others()->guests)n+=g->hurt();return n;}
    void tell(const char* name) {
        std::string s;
        const char* parts[]={"headlamp","lamp","windscreen","pane"};
        for(auto& b:broke)s+=std::string(b.id==-1?" own ":" other ")+parts[int(b.what)]+std::to_string(b.side)+(b.both?"!":"");
        for(auto& n:news)if(n.kind==crash::News::post)s+=" post "+std::to_string(n.id)+" ("+crash::kindNames[crash::uproot()[n.id].kind]+")";
        for(auto& k:knocks)s+=" "+k;
        // What the native tour prints (tests/city/pileups/main.swift), word for word.
        std::string lamps,cut,down;
        for(int i=0;i<10;i++)lamps+=ours().wreck.harm.lamps[i]>.5f?'1':'0';
        std::vector<std::string> cuts,posts;
        for(auto& a:roads.streetLife()->autos)if(!(a->cut==V2{})){char w[80];std::snprintf(w,sizeof w,"%s %.2f %.2f%s",traffic::kindNames[a->kind],a->cut.x,a->cut.y,a->wrecked?" wrecked":"");cuts.push_back(w);}
        for(auto& d:ours().posts.downs)if(d.loose)posts.push_back(std::to_string(d.post));
        std::sort(cuts.begin(),cuts.end());std::sort(posts.begin(),posts.end());
        for(auto& w:cuts)cut+=(cut.empty()?"":", ")+w;
        for(auto& w:posts)down+=(down.empty()?"":" ")+w;
        std::printf("%s ends at %.1f %.1f, shorter %.2f %.2f, steam %.2f, lamps %s others hurt %d cut %s down %s step %.2f slowest %.2f\n",name,game.car.x,game.car.y,
            ours().metal.shorter().x,ours().metal.shorter().y,ours().wreck.steam,lamps.c_str(),hurt(),cut.c_str(),down.c_str(),all/std::max(1,steps),slowest);
        std::printf("%s:%s\n  own metal %d, shorter %.2f %.2f, steam %.2f, others hurt %d, drawn %zu; step %.2f ms on average, %.2f the slowest\n",name,s.c_str(),game.damage(),
            ours().metal.shorter().x,ours().metal.shorter().y,ours().wreck.steam,hurt(),crash::scene.cars.size(),all/std::max(1,steps),slowest);
    }
    void crash(const char* name,V2 at,float turn,float v,const std::vector<Other>& cars={},float lead=1.1f) {
        const int was=game.damage();
        run(at,turn*degrees,v*mph,cars,lead);
        for(int i=0;i<150 && game.damage()==was && !ours().metal.awake;i++)tick();
        pass(3.6f);
        tell(name);
        check("it bent",game.damage()>0);
        check("so did the other",cars.empty() || hurt()>0);
        check("the numbers are sound",sound());
    }
};

static void tour(Play& p) {
    Drive& g=p.game;
    p.roads.travel(g,{41.4f,55});p.pass(2);
    if(!g.driving){check("somebody is at the wheel",false);return;}
    p.crash("car",{41.4f,62},-31,36,{{"sedan",{41.4f,62},59,0}});
    check("the picture knows our car",!crash::scene.cars.empty() && crash::scene.cars[0].id==-1);
    p.roads.recover(g);
    p.pass(3);
    bool lamps=true;for(float x:p.ours().wreck.harm.lamps)lamps&=x==1;
    check("whole again from the pause page",g.damage()==0 && lamps && p.ours().wreck.steam==0);
    check("nothing of ours is left in the picture",crash::scene.cars.empty() || crash::scene.cars[0].id!=-1);
    p.crash("lamp",{-48.5f,-4.35f},90,32);
    check("a lamp post came down",!p.ours().posts.downs.empty() && !crash::scene.deadLamps.empty());
    for(auto& d:p.ours().posts.downs){const V3 a=crash::uproot()[d.post].at;std::printf("  %s %d %s at %.2f %.2f: %.2f m of room\n",crash::kindNames[d.kind],d.post,d.loose?"down":"leaning",a.x,a.y,g.ground.clearance(a.x,a.y));}
    bool open=true;
    for(auto& d:p.ours().posts.downs)if(d.loose)open&=g.ground.clearance(d.foot.x,d.foot.y)>1;
    check("the walls forgot what is down",open);
    p.crash("many",{41.4f,62},-31,60,{{"coupe",{41.4f,62},-31,15},{"police",{38.6f,67},60,0},{"estate",{34,75},149,40},{"bus",{46,65},-90,30}},.5f);
    int drawn=0;for(auto& c:crash::scene.cars)drawn+=c.id!=-1;
    check("no more bent than there is room for",drawn<=crash::wrecks);

    // The story: a whole car at its beginning, one lamp that lasts, and always a way on.
    g.ownEyes(true);
    check("the story begins with a whole car",g.damage()==0);
    p.crash("story",{41.4f,62},-31,45,{{"sedan",{41.4f,62},59,0},{"taxi",{38,66},100,0}});
    const auto& l=p.ours().wreck.harm.lamps;
    check("a headlamp burns",std::max(l[0],l[1])>.5f);
    Controls foot{};foot.throttle=.8f;
    V2 from{g.car.x,g.car.y};
    auto gone=[&]{return gap(from,V2{g.car.x,g.car.y});};
    int helped=p.roads.rescues,t=0;
    while(t<60*25 && gone()<15 && p.roads.rescues==helped){p.tick(foot);t++;}
    std::printf("  foot down: %d s, gone %.1f m, helped %d\n",t/60,gone(),p.roads.rescues-helped);
    check("the story can go on",gone()>=15 || p.roads.rescues>helped);
    p.pass(3);
    from={g.car.x,g.car.y};helped=p.roads.rescues;t=0;foot.throttle=.6f;
    while(t<60*12 && gone()<25){p.tick(foot);t++;}
    check("and it drives",gone()>=25 || p.roads.rescues>helped);
    // Wedged for good: help comes.
    p.roads.clear({g.car.x,g.car.y},45);
    {
        const V2 at{g.car.x,g.car.y},f{std::sin(g.car.yaw),std::cos(g.car.yaw)};
        for(float s:{-1.f,1.f}){const V2 q=at+f*(s*4.9f);p.roads.put("lorry",{q.x,q.y},g.car.yaw+pi/2);}
        helped=p.roads.rescues;foot.throttle=1;p.roads.dark=0;
        for(t=0;t<60*25 && p.roads.rescues==helped;t++)p.tick(foot);
        std::printf("  wedged: helped after %d s\n",t/60);
        check("whoever is wedged is helped",p.roads.rescues>helped && p.roads.dark==1);
    }
    g.ownEyes(false);
    g.renew();p.pass(.1f);
    check("a new visit: everything stands",g.damage()==0 && crash::scene.downs.empty() && crash::scene.deadLamps.empty() && crash::scene.bits.empty() && crash::scene.stains.empty());
}

static void random(Play& p,int runs) {
    uint64_t seed=11;
    auto f=[&](float a,float b){seed=seed*6364136223846793005ull+1442695040888963407ull;return a+(b-a)*float(seed>>40)/float(1<<24);};
    const char* models[]={"sedan","coupe","estate","hatch","pickup","taxi","police","van","bus","lorry"};
    const auto& stand=crash::uproot();
    int bent=0,wrong=0,posts=0,others=0,out=0,most=0;
    double worst=0,sum=0;
    long steps=0;
    for(int n=0;n<runs;n++) {
        V2 at{41.4f,62};
        float turn=-31*degrees;
        const bool post=n%2==0;
        if(post){const auto& e=stand[size_t(f(0,float(stand.size()-.01f)))];at=e.at.plan();turn=f(0,2*pi);}
        std::vector<Other> cars;
        for(int k=int(f(post?0:1,5));k-->0;){const char* m=models[int(f(0,9.99f))];const float x=f(-8,8),y=f(-8,8),h=f(0,360),v=f(0,1)<.4f?0:f(0,45);cars.push_back({m,at+V2{x,y},h,v});}
        const float v=f(6,58)*mph;
        p.run(at,turn,v,cars,.35f);
        const bool ok0=p.sound();
        bool ok=ok0;
        for(int i=0;i<300 && ok;i++){p.tick();ok=p.sound();int now=0;for(auto* c:p.ours().smash.cars)now+=c->awake;most=std::max(most,now);}
        if(!ok){wrong++;std::printf("run %d at %.1f %.1f not sound\n",n,at.x,at.y);}
        bent+=p.game.damage()>0;
        for(auto& e:p.news)posts+=e.kind==crash::News::post;
        others+=p.hurt();
        // under the street, or thrown over the roofs
        const float z=p.game.car.z-p.game.ground.height(p.game.car.x,p.game.car.y);
        if(!(std::abs(z)<2.5f)){out++;std::printf("run %d ends %.1f m from the ground\n",n,z);}
        worst=std::max(worst,p.slowest);sum+=p.all;steps+=p.steps;
        if(n%25==24)p.game.renew();else p.game.mend();
    }
    std::printf("%d pile-ups: ours bent in %d, %d others hurt, %d posts down, at most %d folding at once; %d not sound, %d off the ground; step %.2f ms on average, %.2f the slowest\n",runs,bent,others,posts,most,wrong,out,sum/steps,worst);
    check("nothing ran away",!wrong && !out);
}
int main(int argc,char** argv) {
    static Play p;
    if(!p.game.load()){std::printf("no city\n");return 1;}
    p.roads.load();p.roads.exploring=true;p.roads.begin(p.game);
    tour(p);
    random(p,argc>1?std::atoi(argv[1]):200);
    std::printf(bad?"%d BAD\n":"crash tour: all well\n",bad);
    return bad>0;
}
