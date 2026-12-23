namespace network {
Area::Area(const std::vector<Plan::Shape>& shapes) {
    std::vector<Plan::Ring> rings;
    for(auto& s:shapes)rings.insert(rings.end(),s.rings.begin(),s.rings.end());
    fill(rings);
}
void Area::fill(const std::vector<Plan::Ring>& rings) {
    float lo=forever,hi=-forever;
    for(auto& r:rings)for(V2 p:r){lo=std::min(lo,p.y);hi=std::max(hi,p.y);}
    if(lo>hi)return;
    y0=lo;
    rows.resize(size_t((hi-lo)/row)+1);
    for(auto& r:rings) {
        if(r.size()<3)continue;
        V2 a=r.back();
        for(V2 b:r) {
            const int from=int((std::min(a.y,b.y)-y0)/row),to=int((std::max(a.y,b.y)-y0)/row);
            for(int i=from;i<=to;i++)rows[i].push_back({a.x,a.y,b.x,b.y});
            a=b;
        }
    }
}
bool Area::holds(V2 p) const {
    const float r=std::floor((p.y-y0)/row);
    if(!(r>=0 && r<float(rows.size())))return false;
    bool odd=false;
    for(auto& e:rows[size_t(r)])if((e.y>p.y)!=(e.w>p.y))
        if(p.x<e.x+(p.y-e.y)/(e.w-e.y)*(e.z-e.x))odd=!odd;
    return odd;
}
float Area::edge(V2 p,float reach) const {
    float best=reach*reach;
    const int i0=std::max(0,int(std::floor((p.y-reach-y0)/row)));
    const int i1=std::min(int(rows.size())-1,int(std::floor((p.y+reach-y0)/row)));
    for(int i=i0;i<=i1;i++)for(auto& e:rows[i]) {
        const V2 a{e.x,e.y},d=V2{e.z,e.w}-a;
        const float l=len2(d),t=l>0?clamp(dot(p-a,d)/l,0,1):0;
        best=std::min(best,len2(p-a-d*t));
    }
    return std::sqrt(best);
}
bool Area::cuts(V2 a,V2 b) const {
    const int i0=std::max(0,int(std::floor((std::min(a.y,b.y)-y0)/row)));
    const int i1=std::min(int(rows.size())-1,int(std::floor((std::max(a.y,b.y)-y0)/row)));
    const V2 d=b-a;
    for(int i=i0;i<=i1;i++)for(auto& e:rows[i]) {
        const V2 p{e.x,e.y},q{e.z,e.w};
        if((side(d,p-a)>0)!=(side(d,q-a)>0) && (side(q-p,a-p)>0)!=(side(q-p,b-p)>0))return true;
    }
    return false;
}

Thread::Thread(std::vector<V2> q):p(std::move(q)),t{0} {
    for(size_t i=1;i<p.size();i++)t.push_back(t[i-1]+gap(p[i-1],p[i]));
}
V2 Thread::at(float s) const {
    size_t i=1;
    while(i<t.size()-1 && t[i]<s)i++;
    return p[i-1]+(p[i]-p[i-1])*((s-t[i-1])/std::max(t[i]-t[i-1],1e-6f));
}
float Thread::near(V2 q) const {
    float best=forever,s=0;
    for(size_t i=1;i<p.size();i++) {
        const V2 d=p[i]-p[i-1];
        const float u=clamp(dot(q-p[i-1],d)/std::max(len2(d),1e-9f),0,1),e=len2(q-p[i-1]-d*u);
        if(e<best){best=e;s=t[i-1]+(t[i]-t[i-1])*u;}
    }
    return s;
}
// How far off a place is. The tar runs on a little where one road meets another.
float Thread::far(V2 q) const {
    const float s=near(q);
    if(s>.01f && s<length()-.01f)return gap(q,at(s));
    const V2 d=s>.01f?dir(length()):-dir(0),e=at(s);
    return gap(q,e+d*clamp(dot(q-e,d),0,5));
}

namespace {
constexpr float grip=2.3f,gentle=1.7f,bay=2.25f;
// Lane centres from the middle of the road.
std::vector<float> offsets(float w,int lanes) {
    if(lanes==0)return {0};
    if(lanes==2)return {2.05f,5.6f};
    return {w>=11.5f?(w/2-bay)/2:w<9.9f?(w/2-.45f)/2:w/4};
}
bool has(const std::vector<int>& v,int x) {return std::find(v.begin(),v.end(),x)!=v.end();}
V2 bezier(V2 a,V2 b,V2 c,V2 d,float t) {
    const float u=1-t;
    return a*(u*u*u)+b*(3*u*u*t)+c*(3*u*t*t)+d*(t*t*t);
}
// The shape a wheel draws when it is turned steadily, held, and let go.
struct Bow {std::vector<V2> points;float reach;};
Bow bow(float angle) {
    constexpr float ramp=.32f;
    constexpr int n=40;
    const float top=angle/(1-ramp);
    V2 p;
    float h=0;
    std::vector<V2> out{p};
    for(int i=0;i<n;i++) {
        const float u=(i+.5f)/n,k=top*std::min(1.f,std::min(u,1-u)/ramp);
        h+=k/n/2;p+=dirOf(h)/float(n);h+=k/n/2;
        out.push_back(p);
    }
    return {out,std::abs(std::sin(angle))>.01f?p.x-p.y/std::sin(angle)*std::cos(angle):0};
}
}

void Lanes::make(const Plan& plan) {
    *this=Lanes{};
    for(auto& r:plan.roads){key.push_back(r.key);threads.emplace_back(r.line);}
    road=Area(plan.road);
    for(auto& n:plan.nodes) {
        int big=0;
        for(int r:n.roads)big+=plan.roads[r].lanes>0;
        nodes.push_back({n.at,n.roads,n.signals?Rule::signal:big>1?Rule::sign:Rule::open,{},{},{}});
    }
    auto edges=plan.edges;
    for(int k=0;k<int(plan.roads.size());k++) { // loose ends
        const Thread& t=threads[k];
        int last=-1;
        float most=-forever;
        for(auto& e:edges)if(e.road==k)for(int n:{e.a,e.b}) {
            const float s=t.near(nodes[n].at);
            if(s>most){most=s;last=n;}
        }
        if(last<0 || t.length()-most<=20)continue;
        int n=-1;
        float best=14;
        for(int i=0;i<int(nodes.size());i++)if(i!=last) {
            const float d=gap(nodes[i].at,t.p.back());
            if(d<best){best=d;n=i;}
        }
        if(n<0)continue;
        const auto& r=plan.roads[k];
        edges.push_back({k,last,n,r.width,r.lanes,r.speed,{V3(nodes[last].at,0),V3(nodes[n].at,0)}});
        if(!has(nodes[n].roads,k))nodes[n].roads.push_back(k);
    }
    for(auto& e:edges) {
        const Thread& t=threads[e.road];
        std::vector<V2> flat;
        std::vector<float> zs;
        for(V3 p:e.points){flat.push_back(p.plan());zs.push_back(p.z);}
        stretches.push_back({e.road,e.a,e.b,t.near(nodes[e.a].at),t.near(nodes[e.b].at),e.width,e.lanes,e.speed/3.6f,Thread(flat),zs});
    }
    for(auto& s:plan.stops) { // the stop position is 3.4 m before the middle of the bars
        const Thread& t=threads[s.road];
        const float width=plan.roads[s.road].width,m=s.s+s.way*3.4f;
        const V2 c=t.at(m),d=t.dir(m);
        int n=-1;
        float best=forever;
        for(int i=0;i<int(nodes.size());i++)if(has(nodes[i].roads,s.road)) {
            const float g=gap(nodes[i].at,c);
            if(g<best){best=g;n=i;}
        }
        if(n<0)continue;
        bool ends=true;
        for(float k:{1.f,-1.f}) {
            const V2 q=c+rightOf(d)*k*(width/2+.7f);
            ends=ends && !road.holds(q) && !road.holds(q+d) && !road.holds(q-d);
        }
        zebras.push_back({c,d,s.road,width/2,n,nodes[n].rule,ends});
    }
    for(int i=0;i<int(stretches.size());i++)lay(i,plan);
    for(int n=0;n<int(nodes.size());n++)join(n);
    measure();
}

// Where a stretch's lanes begin and end at one of its crossroads.
float Lanes::cut(const Stretch& e,bool atB,bool arriving,const Plan& plan) const {
    const int n=atB?e.b:e.a;
    const float s=atB?e.s1:e.s0,inward=atB?-1:1;
    const Thread& t=threads[e.road];
    std::vector<int> others;
    for(int r:nodes[n].roads)if(r!=e.road)others.push_back(r);
    auto wide=[&](int k) {
        for(auto& q:stretches)if(q.road==k)return q.width/2;
        return 5.f;
    };
    for(auto& p:plan.stops)if(p.road==e.road && p.way==(atB?1:-1) && p.s>e.s0 && p.s<e.s1) {
        // A line painted out in the crossing itself is no use.
        const V2 q=t.at(p.s);
        if(std::all_of(others.begin(),others.end(),[&](int k){return threads[k].far(q)>wide(k)*.8f;}))
            return arriving?p.s:p.s-inward*1.4f;
        break;
    }
    if(others.empty())return s+inward*2;
    // No paint: far enough back to be clear of every other road here.
    float back=2;
    const auto off=offsets(e.width,e.lanes);
    const float hand=arriving==atB?1:-1; // which side of the line, seen along it
    while(back<std::min(34.f,(e.s1-e.s0)*.6f)) {
        const float u=s+inward*back;
        const V2 d=t.dir(u);
        bool free=true;
        for(float o:off) {
            const V2 q=t.at(u)+rightOf(d)*hand*o;
            for(int k:others)free=free && threads[k].far(q)>wide(k)+1.6f;
        }
        if(free)break;
        back+=.5f;
    }
    return s+inward*back;
}
float Lanes::height(const Stretch& e,V2 p) const {
    const float s=e.z.near(p);
    size_t i=1;
    while(i<e.z.t.size()-1 && e.z.t[i]<s)i++;
    return mix(e.zs[i-1],e.zs[i],clamp((s-e.z.t[i-1])/std::max(e.z.t[i]-e.z.t[i-1],1e-6f),0,1));
}
void Lanes::lay(int i,const Plan& plan) {
    const Stretch e=stretches[i];
    const Thread& t=threads[e.road];
    for(int way:{1,-1}) {
        float a=cut(e,way<0,false,plan),b=cut(e,way>0,true,plan);
        if((b-a)*way<1){const float m=(a+b)/2;a=m-way*.5f;b=m+way*.5f;}
        const auto offs=offsets(e.width,e.lanes);
        for(int k=0;k<int(offs.size());k++) {
            Way w;
            w.road=w.out=e.road;w.from=way>0?e.a:e.b;w.node=way>0?e.b:e.a;
            w.edge=i;w.way=way;w.index=k;w.shared=e.lanes==0;w.traffic=e.lanes>0;
            w.speed=e.speed;w.off=offs[k];w.half=e.width/2;
            const int n=std::max(2,int(std::abs(b-a)/.7f));
            std::vector<V3> pts;
            for(int j=0;j<=n;j++) {
                const float s=a+(b-a)*j/n;
                const V2 d=t.dir(s)*float(way),q=t.at(s)+rightOf(d)*offs[k];
                pts.push_back(V3(q,height(e,q)));
            }
            const int id=add(w,pts);
            if(k>0){ways[id].beside=id-1;ways[id-1].beside=id;}
            nodes[w.node].ins.push_back(id);nodes[w.from].outs.push_back(id);
        }
    }
}
int Lanes::add(Way w,const std::vector<V3>& q) {
    std::vector<float> t{0};
    for(size_t i=1;i<q.size();i++)t.push_back(t[i-1]+gap(q[i].plan(),q[i-1].plan()));
    const float length=std::max(t.back(),.01f);
    const int n=std::max(4,int(std::ceil(length/.7f)));
    std::vector<V3> even;
    size_t j=1;
    for(int i=0;i<=n;i++) {
        const float s=length*i/n;
        while(j<t.size()-1 && t[j]<s)j++;
        even.push_back(q[j-1]+(q[j]-q[j-1])*((s-t[j-1])/std::max(t[j]-t[j-1],1e-6f)));
    }
    w.id=int(ways.size());w.first=int(spot.size());w.count=n+1;w.length=length;w.step=length/n;
    float last=0;
    for(int i=0;i<=n;i++) {
        const V3 d=even[std::min(i+1,n)]-even[std::max(i-1,0)];
        float h=std::atan2(d.y,d.x);
        if(i)h=last+turnOf(h-last);
        last=h;
        spot.push_back({even[i].x,even[i].y,even[i].z,h});
    }
    ways.push_back(std::move(w));
    return ways.back().id;
}
std::vector<V2> Lanes::curve(V2 a,float ha,V2 b,float hb,Turn turn) const {
    const V2 da=dirOf(ha),db=dirOf(hb);
    std::vector<V2> out;
    if(turn==Turn::back) { // round the end of a dead road
        const float span=side(db,a-b),wide=11; // span: how far across the way back lies
        out.push_back(a);
        V2 p=a;
        if(span<wide) {
            const V2 q=a+da*9.5f+rightOf(da)*(wide-span); // no longer than this: the barriers stand 20 m on
            for(int i=1;i<=12;i++)out.push_back(bezier(a,a+da*4.2f,q-da*4.2f,q,i/12.f));
            p=q;
        } else {p=a+da*2;out.push_back(p);}
        const auto s=bow(pi).points;
        const float size=std::max(span,wide)/s.back().y;
        for(V2 u:s)out.push_back(p+(da*u.x-rightOf(da)*u.y)*size);
        out.push_back(b);
        return out;
    }
    const float angle=turnOf(hb-ha),c=side(da,db);
    if(std::abs(angle)>.2f) {
        const float u=side(b-a,db)/c,v=side(b-a,da)/c; // a + da u  =  b - db v
        if(u>1.5f && (-v>1.5f || v>1.5f)) {
            const V2 x=a+da*u;
            const float back=dot(b-x,db);
            if(back>1.5f) {
                const Bow s=bow(angle);
                float d=std::min(u,back);
                if(turn==Turn::left)d=std::min(d,24.f);
                while(true) {
                    const float size=d/s.reach;
                    const V2 p=x-da*d;
                    out.clear();
                    for(V2 q:s.points)out.push_back(p+(da*q.x-rightOf(da)*q.y)*size);
                    if(turn!=Turn::right || d<4.5f ||
                       std::all_of(out.begin(),out.end(),[&](V2 q){return road.holds(q) && road.edge(q,2.2f)>=2.15f;}))break;
                    d*=.93f;
                }
                if(d<u-.05f)out.insert(out.begin(),a);
                if(d<back-.05f)out.push_back(b);
                return out;
            }
        }
    }
    const float l=gap(a,b)*.38f;
    for(int i=0;i<=24;i++)out.push_back(bezier(a,a+da*l,b-db*l,b,i/24.f));
    return out;
}
void Lanes::join(int n) {
    const auto ins=nodes[n].ins;
    for(int i:ins) {
        const Way w=ways[i];
        const Spot e=spot[w.first+w.count-1];
        const float h=e.w;
        std::vector<int> outs;
        for(int o:nodes[n].outs)if(ways[o].edge!=w.edge)outs.push_back(o);
        const bool dead=outs.empty();
        int ahead=-1;
        float least=forever;
        std::vector<int> seen;
        for(int o:outs)if(!has(seen,ways[o].edge)) {
            seen.push_back(ways[o].edge);
            const float off=std::abs(turnOf(spot[ways[o].first].w-h))+(ways[o].road==w.road?0:.05f);
            if(off<least || (off==least && ways[o].edge<ahead)){least=off;ahead=ways[o].edge;}
        }
        const int lanes=w.beside<0?1:2;
        for(int o:dead?std::vector<int>(nodes[n].outs):outs) {
            const Way v=ways[o];
            const Spot s=spot[v.first];
            const float angle=turnOf(s.w-h);
            const Turn turn=dead?Turn::back:std::abs(angle)<.7f && v.edge==ahead?Turn::straight:angle>0?Turn::left:Turn::right;
            const int many=v.beside<0?1:2;
            if(turn==Turn::right){if(w.index!=lanes-1 || v.index!=many-1)continue;}
            else if(turn==Turn::left){if(w.index!=0 || v.index!=0)continue;}
            else if(turn==Turn::back){if(v.index!=many-1)continue;}
            else if(v.index!=std::min(w.index,many-1) && !(lanes==1 && many==2 && v.index==0))continue;
            Way t;
            t.turn=turn;t.road=v.road;t.out=w.road;t.from=t.node=n;t.edge=v.edge;t.way=v.way;t.index=v.index;
            t.shared=v.shared || w.shared;t.traffic=!t.shared;
            t.speed=std::min(std::max(w.speed,v.speed),turn==Turn::straight?20.f:9.f);t.off=v.off;t.half=v.half;
            const auto q=curve(e.plan(),h,s.plan(),s.w,turn);
            std::vector<float> at{0};
            for(size_t k=1;k<q.size();k++)at.push_back(at[k-1]+gap(q[k],q[k-1]));
            std::vector<V3> pts;
            for(size_t k=0;k<q.size();k++)pts.push_back(V3(q[k],mix(e.z,s.z,at[k]/std::max(at.back(),.01f))));
            const int id=add(t,pts);
            float& start=spot[ways[id].first].w; // ends lie exactly along the lanes they join
            start+=turnOf(h-start);
            ways[id].next={o};ways[id].back={i};
            ways[i].next.push_back(id);ways[o].back.push_back(id);nodes[n].turns.push_back(id);
        }
    }
}
void Lanes::measure() {
    bend.assign(spot.size(),0);cap=bend;
    for(auto& w:ways) {
        const int n=w.count;
        std::vector<float> raw(n);
        for(int k=0;k<n;k++) {
            const int a=std::max(k-1,0),b=std::min(k+1,n-1);
            raw[k]=turnOf(spot[w.first+b].w-spot[w.first+a].w)/((b-a)*w.step);
        }
        float top=0;
        for(int k=0;k<n;k++) {
            float sum=0;
            int many=0;
            for(int j=std::max(0,k-2);j<=std::min(n-1,k+2);j++){sum+=raw[j];many++;}
            const float b=std::abs(bend[w.first+k]=sum/many);
            top=std::max(top,b);
            cap[w.first+k]=std::min(w.speed,std::sqrt(grip/std::max(b,1e-4f)));
        }
        w.tight=1/std::max(top,1e-4f);
        for(int k=n-2;k>=0;k--) {
            const float v=cap[w.first+k+1];
            cap[w.first+k]=std::min(cap[w.first+k],std::sqrt(v*v+2*gentle*w.step));
        }
        float time=0;
        for(int k=0;k<n;k++)time+=w.step/std::max(cap[w.first+k],1.f);
        if(w.turn!=Turn::lane) {
            const Rule rule=nodes[w.node].rule;
            time+=rule==Rule::signal?7:rule==Rule::sign?4:0;
            time+=w.turn==Turn::left?3:w.turn==Turn::back?8:0;
            if(w.tight<4.6f)w.traffic=false; // no car gets round that in one go
            for(int z=0;z<int(zebras.size());z++)if(zebras[z].node==w.node) {
                const Zebra& q=zebras[z];
                float a=forever,b=-forever;
                for(int k=0;k<n;k++) {
                    const V2 d=spot[w.first+k].plan()-q.at;
                    if(std::abs(dot(d,q.along))<1.45f && std::abs(side(q.along,d))<q.half+.3f)
                        {a=std::min(a,k*w.step);b=std::max(b,k*w.step);}
                }
                if(a<=b)w.over.push_back({z,a,b});
            }
            std::stable_sort(w.over.begin(),w.over.end(),[](const Over& x,const Over& y){return x.a<y.a;});
        }
        w.time=time;
    }
    // Where two turns through the same crossroads come too close for two cars.
    for(auto& n:nodes)for(int i:n.turns)for(int j:n.turns)if(i!=j && ways[i].back!=ways[j].back) {
        const Way &a=ways[i],&b=ways[j];
        Cross c{j,forever,-1,forever,-1};
        for(int k=0;k<a.count;k++)for(int l=0;l<b.count;l++)
            if(len2(spot[a.first+k].plan()-spot[b.first+l].plan())<3.3f*3.3f) {
                const float s=k*a.step,t=l*b.step;
                c.a0=std::min(c.a0,s);c.a1=std::max(c.a1,s);c.b0=std::min(c.b0,t);c.b1=std::max(c.b1,t);
            }
        if(c.a1>=0)ways[i].cross.push_back(c);
    }
}
Lanes::Near Lanes::near(int i,V2 p) const {
    const Way& w=ways[i];
    float best=forever;
    int at=0;
    for(int k=0;k<w.count;k++) {
        const float d=len2(p-spot[w.first+k].plan());
        if(d<best){best=d;at=k;}
    }
    const Spot& q=spot[w.first+at];
    return {clamp(at*w.step+dot(p-q.plan(),dirOf(q.w)),0,w.length),std::sqrt(best)};
}

void Paths::make(const Lanes& roads,const Plan& plan) {
    *this=Paths{};
    const Area land(std::vector<Plan::Ring>{plan.land}),canal(std::vector<Plan::Ring>{plan.canal});
    std::vector<Plan::Shape> all;
    for(auto& b:plan.blocks)all.insert(all.end(),b.lots.begin(),b.lots.end());
    const Area lots(all);
    auto offset=[&](int road,float width) {
        const auto& k=roads.key[road];
        return width/2+(k=="harbour"?2.2f:k=="station"?2.f:1.75f);
    };
    struct Arm {int stretch;bool atB;float angle,s,away;};
    // stretch * 4 + end * 2 + side: where the straight part starts, and half the corner.
    std::unordered_map<int,std::pair<float,std::vector<V2>>> trims;
    std::unordered_map<int,int> tips;
    for(int n=0;n<int(roads.nodes.size());n++) {
        std::vector<Arm> arms;
        for(int i=0;i<int(roads.stretches.size());i++) {
            const auto& e=roads.stretches[i];
            if(e.lanes>0)for(bool atB:{false,true})if((atB?e.b:e.a)==n) {
                const float s=atB?e.s1:e.s0,away=atB?-1:1;
                const Thread& t=roads.threads[e.road];
                const V2 d=t.at(s+away*14)-t.at(s);
                arms.push_back({i,atB,std::atan2(d.y,d.x),s,away});
            }
        }
        std::stable_sort(arms.begin(),arms.end(),[](const Arm& a,const Arm& b){return a.angle<b.angle;});
        if(arms.size()<2)continue;
        for(size_t k=0;k<arms.size();k++) {
            const Arm a=arms[k],b=arms[(k+1)%arms.size()];
            float f=b.angle-a.angle;
            if(f<=0)f+=2*pi;
            const auto &ea=roads.stretches[a.stretch],&eb=roads.stretches[b.stretch];
            const float oa=offset(ea.road,ea.width),ob=offset(eb.road,eb.width);
            const Thread &ta=roads.threads[ea.road],&tb=roads.threads[eb.road];
            // Along a on its left meets along b on its right.
            struct Ray {V2 p,d;};
            auto left=[&](float u){const V2 d=ta.dir(a.s+a.away*u)*a.away;return Ray{ta.at(a.s+a.away*u)-rightOf(d)*oa,d};};
            auto right=[&](float u){const V2 d=tb.dir(b.s+b.away*u)*b.away;return Ray{tb.at(b.s+b.away*u)+rightOf(d)*ob,d};};
            float u=0,v=0,bow=0;
            if(f<2.8f) {
                const Ray p=left(8),q=right(8);
                const float c=side(p.d,q.d);
                u=8+side(q.p-p.p,q.d)/c;v=8+side(q.p-p.p,p.d)/c;
                const float r=f<1.2f?2.7f:std::max(1.8f,5-(oa-ea.width/2+ob-eb.width/2)/2),tl=r/std::tan(f/2);
                u+=tl;v+=tl;bow=4.f/3*std::tan((pi-f)/4)*r;
            } else if(f>3.5f)bow=4.f/3*std::tan((f-pi)/4)*(oa+ob)/2;
            const Ray p=left(u),q=right(v);
            if(bow==0)bow=gap(p.p,q.p)*.3f;
            std::vector<V2> half[2];
            for(int j=0;j<=16;j++) {
                const V2 c=bezier(p.p,p.p-p.d*bow,q.p-q.d*bow,q.p,j/16.f);
                if(j<=8)half[0].push_back(c);
                if(j>=8)half[1].push_back(c);
            }
            const int tip=corner(half[0][8]);
            const int ka=a.stretch*4+(a.atB?3:0),kb=b.stretch*4+(b.atB?2:1); // side 0 is the left of the stretch
            std::reverse(half[0].begin(),half[0].end());
            trims[ka]={a.s+a.away*u,half[0]};tips[ka]=tip;
            trims[kb]={b.s+b.away*v,half[1]};tips[kb]=tip;
        }
    }
    for(int i=0;i<int(roads.stretches.size());i++) {
        const auto& e=roads.stretches[i];
        if(e.lanes<=0 || roads.key[e.road]=="hill")continue; // that one is a path one person wide
        const Thread& t=roads.threads[e.road];
        for(int hand=0;hand<2;hand++) {
            const float k=hand==0?-1:1,o=offset(e.road,e.width);
            const auto a=trims.find(i*4+hand),b=trims.find(i*4+2+hand);
            const float s0=a!=trims.end()?a->second.first:e.s0,s1=b!=trims.end()?b->second.first:e.s1;
            if(!(s1-s0>4))continue;
            std::vector<V2> line;
            if(a!=trims.end())line=a->second.second;
            const int n=int((s1-s0)/.6f);
            for(int j=0;j<=n;j++){const float s=s0+(s1-s0)*j/n;line.push_back(t.at(s)+rightOf(t.dir(s))*k*o);}
            if(b!=trims.end())line.insert(line.end(),b->second.second.rbegin(),b->second.second.rend());
            const int size=int(line.size());
            // 0 pavement, 1 not for walking, 2 the mouth of a narrow lane
            std::vector<int> kind;
            for(V2 p:line) {
                if(roads.road.holds(p) || roads.road.edge(p,.6f)<.4f) {
                    bool mouth=false;
                    for(auto& q:roads.nodes)mouth=mouth || (q.rule==Rule::open && gap(q.at,p)<14);
                    kind.push_back(mouth?2:1);
                } else kind.push_back(!land.holds(p) || canal.holds(p) || canal.edge(p,.8f)<.7f ||
                                      (lots.holds(p) && lots.edge(p,.4f)>.3f)?1:0);
            }
            std::vector<int> cuts(size,-1); // where a zebra begins
            for(int z=0;z<int(roads.zebras.size());z++) {
                const Zebra& q=roads.zebras[z];
                if(q.road!=e.road || !q.usable)continue;
                const V2 there=q.at+rightOf(q.along)*k*o;
                int j=0;
                for(int m=1;m<size;m++)if(len2(line[m]-there)<len2(line[j]-there))j=m;
                if(gap(line[j],there)<1.2f && kind[j]==0)cuts[j]=z;
            }
            auto tip=[&](int which,V2 p) {
                const auto f=tips.find(i*4+which+hand);
                return f!=tips.end()?f->second:corner(p);
            };
            int j=0,at=tip(0,line[0]);
            while(j<size-1) {
                int m=j+1;
                const int what=std::max(kind[j],kind[j+1]);
                while(m<size-1 && cuts[m]<0 && std::max(kind[m],kind[m+1])==what)m++;
                const int to=m==size-1?tip(2,line[m]):corner(line[m]);
                if(what!=1)link(at,to,what==2?Kind::mouth:Kind::pavement,-1,e.road,{line.begin()+j,line.begin()+m+1},-k);
                if(cuts[m]>=0) {
                    auto f=std::find_if(foot.begin(),foot.end(),[&](auto& x){return x.first==cuts[m];});
                    if(f==foot.end())foot.push_back({cuts[m],{to}});else f->second.push_back(to);
                }
                at=to;j=m;
            }
        }
    }
    std::stable_sort(foot.begin(),foot.end(),[](auto& a,auto& b){return a.first<b.first;});
    const auto feet=foot;
    for(auto& f:feet)if(f.second.size()==2) {
        const V2 a=corners[f.second[0]].at,b=corners[f.second[1]].at;
        link(f.second[0],f.second[1],Kind::zebra,f.first,roads.zebras[f.first].road,{a,a+(b-a)/2,b},0);
    }
    foot.clear();
}
void Paths::link(int a,int b,Kind kind,int zebra,int road,const std::vector<V2>& q,float wall) {
    std::vector<float> t{0};
    for(size_t i=1;i<q.size();i++)t.push_back(t[i-1]+gap(q[i],q[i-1]));
    const float length=t.back();
    if(!(length>.4f)) { // too short to be a stretch of its own: the two ends are one
        for(int l:std::vector<int>(corners[b].links)) {
            if(links[l].a==b)links[l].a=a;
            if(links[l].b==b)links[l].b=a;
            corners[a].links.push_back(l);
        }
        for(auto& f:foot)for(int& c:f.second)if(c==b)c=a;
        return;
    }
    const int n=std::max(2,int(length/.6f)),id=int(links.size());
    size_t j=1;
    std::vector<V2> even;
    for(int i=0;i<=n;i++) {
        const float s=length*i/n;
        while(j<t.size()-1 && t[j]<s)j++;
        even.push_back(q[j-1]+(q[j]-q[j-1])*((s-t[j-1])/std::max(t[j]-t[j-1],1e-6f)));
    }
    links.push_back({id,a,b,kind,zebra,road,int(spot.size()),n+1,length/n,length,wall});
    float last=0;
    for(int i=0;i<=n;i++) {
        const V2 d=even[std::min(i+1,n)]-even[std::max(i-1,0)];
        float h=std::atan2(d.y,d.x);
        if(i)h=last+turnOf(h-last);
        last=h;
        spot.push_back({even[i].x,even[i].y,h});
    }
    corners[a].links.push_back(id);corners[b].links.push_back(id);
}

void Signals::make(const Plan& plan) {
    sets.clear();
    const char* rank[]={"harbour","station","park","ferry","exchange","lantern","mill","bell"};
    auto order=[&](int r) {
        for(int i=0;i<8;i++)if(plan.key(r)==rank[i])return i;
        return 99;
    };
    for(auto& n:plan.nodes) {
        Set p;
        if(n.signals) {
            float width=0;
            for(int r:n.roads)if(plan.roads[r].lanes>0){p.roads.push_back(r);width=std::max(width,plan.roads[r].width);}
            if(width==0)width=10;
            std::stable_sort(p.roads.begin(),p.roads.end(),[&](int a,int b){
                return order(a)!=order(b)?order(a)<order(b):plan.key(a)<plan.key(b);
            });
            const int many=int(p.roads.size());
            p.wide=width/1.3f+4.5f;
            const float left=cycle-p.wide-1-many*(amber+spare);
            float t=0;
            for(int i=0;i<many;i++) {
                const float g=left*(i==0?.58f:.42f/std::max(1,many-1))/(many==1?.58f:1);
                p.start.push_back(t);p.green.push_back(g);t+=g+amber+spare;
            }
            p.walk=t;p.shift=(n.at.x+n.at.y)/11; // green runs ahead of the traffic
        }
        sets.push_back(std::move(p));
    }
    // Two crossings a few car lengths apart on one street are one set of lights.
    for(size_t i=0;i<sets.size();i++)for(size_t j=0;j<i;j++)
        if(gap(plan.nodes[i].at,plan.nodes[j].at)<40 && !sets[i].roads.empty() && !sets[j].roads.empty() &&
           sets[i].roads[0]==sets[j].roads[0])sets[i].shift=sets[j].shift;
}
int Signals::light(int node,int road,float time) const {
    if(node<0 || node>=int(sets.size()))return 2;
    const Set& p=sets[node];
    for(size_t i=0;i<p.roads.size();i++)if(p.roads[i]==road) {
        const float t=clock(p,time)-p.start[i];
        return t<0 || t>=p.green[i]+amber?0:t<p.green[i]?2:1;
    }
    return 2;
}
float Signals::walk(int node,float time) const {
    if(node<0 || node>=int(sets.size()) || sets[node].roads.empty())return 0;
    const Set& p=sets[node];
    const float t=clock(p,time)-p.walk;
    return t>0 && t<p.wide?p.wide-t:0;
}
}
