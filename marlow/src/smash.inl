// Included by crash.cpp. In the order of city/Smash.swift.
namespace crash {
namespace {
struct Near {int a,b;float t;V2 n;float gap;};
// The nearest place on an outline: which edge, how far along it, the way out, and how far outside (less than none: inside).
template<class At> Near edge(const std::vector<int32_t>& ring,V2 p,At&& at) {
    float best=INFINITY;
    bool inside=false;
    int ia=ring.back();
    Near out{ia,ia,0,{1,0},0};
    V2 off,face,a=at(ia);
    for(int ib:ring) {
        const V2 b=at(ib),e=b-a,d=p-a;
        if((a.y>p.y)!=(b.y>p.y) && p.x<e.x*(p.y-a.y)/e.y+a.x)inside=!inside;
        const float l=std::max(len2(e),1e-6f),t=clamp(dot(d,e)/l,0,1);
        const V2 r=d-e*t;
        const float q=len2(r);
        if(q<best){best=q;out.a=ia;out.b=ib;out.t=t;off=r;face=V2{e.y,-e.x}/std::sqrt(l);}
        a=b;ia=ib;
    }
    // On an edge the way out is square to it; past a corner it leads from the corner.
    const float far=std::sqrt(best);
    out.n=inside || far<1e-4f?face:off/far;
    out.gap=inside?-far:far;
    return out;
}
float square(float x) {return x*x;}
// The speed two things may still have toward each other: as much as there is room for; if they are already in each other, a little apart.
float room(float gap,float h) {return gap<0?std::min(-gap*.12f/h,1.2f):-gap/h;}
// How fast a corner of c comes in, if it would be at the outline of d within the next tick; else less than none.
float reaches(const Crush& c,const Crush& d,V3 u,float dt,float from) {
    const Quat there=d.pose.back();
    const V3 m=d.bones.shape.middle,way=there.act(u);
    const float reach=len(u)*dt*1.5f+.02f;
    for(int i:c.bones.rings[1]) {
        const V3 w=c.place+c.pose.act(c.rest[i].xyz()-c.bones.shape.middle),l=there.act(w-d.place)+m;
        if(!(std::abs(l.x)<1.6f && std::abs(l.y)<std::max(3.6f,d.bones.length+1)))continue;
        const Near e=edge(d.bones.rings[1],l.plan(),[&](int q){return d.rest[q].xyz().plan();});
        if(e.gap<reach && dot(way.plan(),e.n)<-from)return -dot(way.plan(),e.n);
    }
    return -1;
}
// How far it is from p, against n, to the other side of a thin wall; less than none if it is not thin.
float behind(const Floor& ground,V2 p,V2 n) {
    float t=0,least=INFINITY;                       // a fence is thinner than the cells of the plan: there it only gets near to nothing
    while(t<.8f) {
        const float d=ground.wall(p-n*t).distance;
        if(d>std::max(least,0.f)+.05f && least<.2f)return t-.05f;
        least=std::min(least,d);t+=.04f;
    }
    return -1;
}
}

void Smash::tick(float dt,const Floor& ground) {
    if(before)before(dt);
    meet(dt);
    live.clear();
    for(auto* c:cars)if(c->awake)live.push_back(c);
    const size_t n=live.size();
    if(!n)return;
    if(walls.size()<n){walls.resize(n);edges.resize(n);}
    was.clear();
    for(size_t k=0;k<n;k++){look(*live[k],ground,dt,walls[k]);look(*live[k],dt,edges[k]);was.push_back(live[k]->velocity);}
    size_t many=0;
    for(auto* c:live)for(auto* d:live)if(c!=d && len2(c->place-d->place)<170) {
        if(pairs.size()==many)pairs.emplace_back();
        auto& p=pairs[many];
        look(*c,*d,dt,p.list);
        if(!p.list.empty()){p.c=c;p.d=d;many++;}
    }
    // It brushed something first, and now comes the real thing: then it folds like the real thing.
    for(size_t k=0;k<n;k++)if(live[k]->tough>1) {
        Crush& c=*live[k];
        float v=0;
        for(auto& w:walls[k])if(std::abs(w.n.z)<.5f)v=std::max(v,-dot(c.velocity,w.n));
        for(auto& e:edges[k])if(!posts[e.post].broken)v=std::max(v,dot(c.velocity,e.n));
        for(size_t m=0;m<many;m++)if(pairs[m].c==&c || pairs[m].d==&c) {
            const V3 u=pairs[m].c->velocity-pairs[m].d->velocity;
            for(auto& x:pairs[m].list)v=std::max(v,std::abs(dot(u,x.n))*.8f);
        }
        c.loosen(v);
    }
    const float h=dt/looks;
    for(int l=0;l<looks;l++) {
        for(auto& p:posts)p.left=p.hold*h;
        for(auto* c:live)c->strain(h);
        for(size_t k=0;k<n;k++){against(*live[k],walls[k],h);against(*live[k],edges[k],h);}
        for(size_t k=0;k<many;k++)against(*pairs[k].c,*pairs[k].d,pairs[k].list,h);
        for(auto* c:live)c->move(h);
    }
    for(size_t k=0;k<n;k++) {
        Crush& c=*live[k];
        c.read(dt);
        if(len(c.velocity-was[k])>.4f)c.again();
        c.ease(dt);
    }
}

// Stiff cars about to run into something hard enough to bend become soft, and so does what they run into.
void Smash::meet(float dt) {
    for(size_t k=0;k<cars.size();k++) {
        Crush& c=*cars[k];
        const float fast=len(c.velocity);
        if(!c.awake && fast>from) {
            const Quat back=c.pose.back();
            const V3 m=c.bones.shape.middle,u=back.act(c.velocity);
            const float reach=fast*dt*1.5f+.02f,far=std::max(9.f,square(c.bones.length+.6f));
            for(auto& q:posts) {
                if(q.broken || !(len2(q.at-c.place.plan())<far))continue;
                const V3 l=back.act(V3(q.at+q.gone,c.place.z)-c.place)+m;
                for(auto& ring:c.bones.rings) {
                    const Near e=edge(ring,l.plan(),[&](int i){return c.rest[i].xyz().plan();});
                    if(e.gap-q.r<reach && dot(u.plan(),e.n)>from){c.wake(dot(u.plan(),e.n));break;}
                }
                if(c.awake)break;
            }
        }
        for(size_t j=k+1;j<cars.size();j++) {
            Crush& d=*cars[j];
            if(c.awake && d.awake)continue;
            const V3 u=c.velocity-d.velocity;
            const float least=c.awake || d.awake?.6f:from; // what is soft already pushes softly at anything
            if(!(len2(c.place-d.place)<std::max(36.f,square(c.bones.length+d.bones.length+.5f)) && len2(u)>least*least))continue;
            float v=reaches(c,d,u,dt,least);
            if(v<0)v=reaches(d,c,-u,dt,least);
            if(v>=0){c.wake(v*.8f);d.wake(v*.8f);}  // each takes its share
        }
    }
}

// MARK: what is close

void Smash::look(const Crush& c,const Floor& ground,float dt,std::vector<Wall>& out) {
    out.clear();
    const float reach=.05f+len(c.velocity)*dt*1.5f;
    const V2 p=c.place.plan();
    const bool wide=c.bones.length>2.7f || ground.clear(p).distance<std::min(ground.reach()-.01f,3.3f);
    const float floor=ground.height(p);
    const V3 up=ground.normal(p);
    close.clear();
    if(wide)for(auto& q:posts)if(len2(q.at-p)<std::max(12.f,square(c.bones.length+1)))close.push_back(&q);
    for(int i=0;i<c.n;i++) {
        const V3 s=c.point(i);
        const V2 g=s.plan();
        if(wide) {
            const Clear w=ground.wall(g);
            if(w.distance<reach && len2(w.away)>.25f &&
               std::none_of(close.begin(),close.end(),[&](auto* q){return std::abs(gap(g,q->at)-q->r-w.distance)<.17f;})) { // a post is not a wall: it answers for itself
                V3 n=unit(V3(w.away,0));
                float far=w.distance;
                // Something thin that has got between this point and the middle of the car: the nearest way out would draw the car on through it. The way out is the way it came.
                const V3 r=c.rest[i].xyz();
                const V2 home=(c.place+c.pose.act(V3(r.x*.2f,clamp(r.y,-1.2f,1.2f),r.z)-c.bones.shape.middle)).plan()-g;
                const float l=len(home);
                if(l>.1f && dot(home,n.plan())<-.15f*l) {
                    const float deep=behind(ground,g,n.plan());
                    if(deep>=0){n=-n;far=-deep;}
                }
                out.push_back({i,n,far-dot(c.spot(i),n)});
            }
        }
        if(s.z<floor+.5f) {                         // the road, for a car on its side or a bumper on the ground
            const float z=ground.height(g);
            if(s.z-z<.08f+reach)out.push_back({i,up,(s.z-z)*up.z-dot(c.spot(i),up)});
        }
    }
}
void Smash::look(const Crush& c,float dt,std::vector<Edge>& out) {
    out.clear();
    if(posts.empty())return;
    const V2 p=c.place.plan();
    const V3 o=c.origin();
    const float reach=.06f+len(c.velocity)*dt*1.5f,far2=std::max(10.f,square(c.bones.length+.7f));
    for(int k=0;k<int(posts.size());k++) {
        const Post& q=posts[k];
        if(q.broken || !(len2(q.at-p)<far2))continue;
        const V2 at=q.at+q.gone-o.plan();
        for(auto& ring:c.bones.rings) {
            const Near e=edge(ring,at,[&](int i){return c.spot(i).plan();});
            if(!(e.gap-q.r<reach))continue;
            auto touch=[&](int a,int b,float t,V2 w,float gap) {
                const V3 s=c.spot(a)*(1-t)+c.spot(b)*t,n(w,0); // n points out of the car, toward the post
                const float z=s.z+o.z;
                if(z>q.low && z<q.high)out.push_back({a,b,t,n,gap-q.r+dot(s,n)-dot(q.gone,w),k});
            };
            if(e.gap<=0){touch(e.a,e.b,e.t,e.n,e.gap);continue;}
            // The metal wraps round it, so every edge that is close holds it, not only the nearest.
            int ia=ring.back();
            for(int ib:ring) {
                const V2 a=c.spot(ia).plan(),d=c.spot(ib).plan()-a;
                const float t=clamp(dot(at-a,d)/std::max(len2(d),1e-6f),0,1);
                const V2 off=at-a-d*t;
                const float far=len(off);
                if(far-q.r<reach && far>1e-4f && t<1)touch(ia,ib,t,off/far,far); // a joint belongs to the edge after it
                ia=ib;
            }
        }
        // and the engine, the firewall, the floor behind it: folded metal is a hand thick, and there it ends
        constexpr float thick=.10f;
        for(auto& line:c.bones.inner)for(size_t m=1;m<line.size();m++) {
            const int a=line[m-1],b=line[m];
            const V3 s=c.spot(a),u=c.spot(b);
            const V2 d=(u-s).plan();
            const float l=std::max(len(d),1e-3f),t=dot(at-s.plan(),d)/(l*l);
            if(!(t>=0 && t<1))continue;
            const V2 face=V2{d.y,-d.x}/l;
            const float gap=dot(at-s.plan(),face)-q.r-thick;
            if(!(gap<reach && gap>-.35f && s.z+o.z>q.low && s.z+o.z<q.high))continue;
            const V3 w=s*(1-t)+u*t,n(face,0);
            out.push_back({a,b,t,n,gap+dot(w,n)-dot(q.gone,face),k});
        }
    }
}
void Smash::look(const Crush& c,const Crush& d,float dt,std::vector<Meet>& out) {
    out.clear();
    const float reach=.05f+len(c.velocity-d.velocity)*dt*1.5f;
    const V3 shift=c.origin()-d.origin();
    V2 lo{1e9f,1e9f},hi{-1e9f,-1e9f};
    for(auto& r:d.bones.rings)for(int i:r) {
        const V3 s=d.spot(i);
        lo={std::min(lo.x,s.x),std::min(lo.y,s.y)};hi={std::max(hi.x,s.x),std::max(hi.y,s.y)};
    }
    lo-={reach,reach};hi+={reach,reach};
    for(auto& r:c.bones.rings)for(int i:r) {
        const V3 s=c.spot(i)+shift;
        const V2 p=s.plan();
        if(!(p.x>lo.x && p.y>lo.y && p.x<hi.x && p.y<hi.y))continue;
        int ring=0;
        float off=INFINITY;                         // the outline of the other that is nearest in height
        for(int m=0;m<int(d.bones.rings.size());m++) {
            const auto& q=d.bones.rings[m];
            const float z=std::abs(d.spot(q[q.size()/4]).z-s.z);
            if(z<off){off=z;ring=m;}
        }
        const Near e=edge(d.bones.rings[ring],p,[&](int q){return d.spot(q).plan();});
        if(!(e.gap<reach))continue;
        const V3 t=d.spot(e.a)*(1-e.t)+d.spot(e.b)*e.t,n(e.n,0);
        out.push_back({i,e.a,e.b,e.t,n,e.gap-dot(c.spot(i)-t,n)});
    }
}

// MARK: what gives way to what

void Smash::against(Crush& c,const std::vector<Wall>& list,float h) {
    for(auto& w:list) {
        const int i=w.i;
        const float gap=dot(c.spot(i),w.n)+w.gap;
        const V3 u=c.speed(i);
        const float into=dot(u,w.n),out=room(gap,h);
        if(!(into<out))continue;
        const float m=c.bones.mass[i],j=(out-into)*m;
        const V3 flat=u-w.n*into;
        const float l=len(flat);
        V3 k=w.n*j;
        if(l>1e-3f)k-=flat/l*std::min(l*m,j*(w.n.z>.5f?.45f:.32f));
        c.give(i,k);
        if(gap<.01f)c.felt(i,j,l);
    }
}
void Smash::against(Crush& c,const std::vector<Edge>& list,float h) {
    for(auto& e:list) {
        Post& post=posts[e.post];
        if(post.broken)continue;
        const V3 n=e.n,s=c.spot(e.a)*(1-e.t)+c.spot(e.b)*e.t,u=c.speed(e.a)*(1-e.t)+c.speed(e.b)*e.t;
        const float gap=e.gap-dot(s,n)+dot(V3(post.gone,0),n),into=dot(u,n),out=-room(gap,h);
        if(!(into>out))continue;
        const float m=1/((1-e.t)*(1-e.t)*c.light(e.a)+e.t*e.t*c.light(e.b)),can=post.left;
        float j=(into-out)*m;
        if(j>can) {
            // The foot gives: the post goes with the car for as far as it bends, then lets go.
            j=can;
            const float go=std::max(0.f,into-j/m)*h;
            if(post.given==0 && onTouch)onTouch(e.post);
            post.gone+=n.plan()*go;post.given+=go;
            if(post.given>post.way){post.broken=true;if(onBreak)onBreak(e.post,u.plan());}
        }
        post.left-=j;
        const V3 flat=u-n*into;
        const float l=len(flat);
        V3 g=n*-j;
        if(l>1e-3f)g-=flat/l*std::min(l*m,j*.25f);
        c.give(e.a,g*(1-e.t));c.give(e.b,g*e.t);
        if(gap<.01f)c.felt(e.a,j,l);
    }
}
void Smash::against(Crush& c,Crush& d,const std::vector<Meet>& list,float h) {
    for(auto& e:list) {
        const V3 n=e.n,t=d.spot(e.a)*(1-e.t)+d.spot(e.b)*e.t,u=c.speed(e.i)-d.speed(e.a)*(1-e.t)-d.speed(e.b)*e.t;
        const float gap=e.gap+dot(c.spot(e.i)-t,n),into=dot(u,n);
        const float out=gap<0 && c.old() && d.old()?0:room(gap,h); // two that have come to rest in each other stay so
        if(!(into<out))continue;
        const float m=1/(c.light(e.i)+(1-e.t)*(1-e.t)*d.light(e.a)+e.t*e.t*d.light(e.b)),j=(out-into)*m;
        const V3 flat=u-n*into;
        const float l=len(flat);
        V3 k=n*j;
        if(l>1e-3f)k-=flat/l*std::min(l*m,j*.3f);
        c.give(e.i,k);d.give(e.a,k*-(1-e.t));d.give(e.b,k*-e.t);
        if(gap<.01f){c.felt(e.i,j,l);d.felt(e.a,j,l);}
    }
}
}
