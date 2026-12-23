// Included by drive.cpp. Kept in the order of city/Car.swift so the two can
// be read side by side; tests/parity drives both with the same thumbs.
namespace motor {
namespace {
constexpr float disc=.24f;
// tar, paint, setts, slab, grass, boards, metal, water: hold when dry and in
// the rain as a share of dry tar, height of the bumps in metres, drag.
struct Material {float dry,rain,bump,drag;};
constexpr Material materials[]={
    {1,.86f,.0004f,1},{.9f,.66f,.0004f,1},{.88f,.70f,.0034f,1.3f},{.95f,.76f,.0010f,1},
    {.6f,.44f,.0060f,6},{.8f,.58f,.0022f,1.2f},{.75f,.52f,.0004f,1},{.4f,.4f,.0010f,9}};
const Material& material(int s) {return materials[s>=0 && s<8?s:0];}
float hold(int s,float wet) {const auto& m=material(s);return m.dry+(m.rain-m.dry)*wet;}
float lattice(int x,int y) {
    std::uint32_t h=std::uint32_t(x)*374761393u+std::uint32_t(y)*668265263u;
    h=(h^(h>>13))*1274126177u;
    return float((h^(h>>16))&0xffff)/32768-1;
}
float ripple(V2 p) {
    const int i=int(std::floor(p.x)),j=int(std::floor(p.y));
    const V2 f{p.x-i,p.y-j};
    const float u=f.x*f.x*(3-2*f.x),v=f.y*f.y*(3-2*f.y);
    return mix(mix(lattice(i,j),lattice(i+1,j),u),mix(lattice(i,j+1),lattice(i+1,j+1),u),v);
}
float torque(float rpm) {
    constexpr float t[][2]={{0,70},{800,122},{1500,158},{2500,180},{3500,187},
                            {4500,183},{5500,174},{6000,156},{6400,60},{6600,0}};
    if(rpm<0)return 70;
    for(int i=1;i<10;i++)if(rpm<t[i][0])
        return t[i-1][1]+(t[i][1]-t[i-1][1])*(rpm-t[i-1][0])/(t[i][0]-t[i-1][0]);
    return 0;
}
float finite(float x,float lo) {return std::isfinite(x)?clamp(x,lo,1):0;}
}

std::vector<V2> Car::outline(const Spec& spec) {
    std::vector<V2> rings;
    const float r=disc,w=spec.body.x/2-r,l=spec.body.y/2-r;
    const int a=int(std::ceil(2*w/.26f)),b=int(std::ceil(2*l/.32f));
    for(int i=0;i<=a;i++) {const float x=-w+2*w*i/a;rings.push_back({x,-l});rings.push_back({x,l});}
    for(int i=1;i<b;i++) {const float y=-l+2*l*i/b;rings.push_back({-w,y});rings.push_back({w,y});}
    return rings;
}
Car::Car() {
    rings=outline(spec);
    const float front=(spec.axle+spec.wheelbase-spec.middle.y)/spec.wheelbase,m=spec.mass-4*spec.hub;
    rest[0]=front*m*g/2;rest[1]=(1-front)*m*g/2;
    rubber=spec.mass*g/4/spec.tyreSpring;
    put({},0);
}

void Car::put(V3 at,float heading,const Floor* ground) {
    Quat q=Quat::about(pi-heading,{0,0,1});
    V3 p=at;
    if(ground) {
        // Lie on the slope: the plane through the four wheels.
        const V2 f{std::sin(heading),std::cos(heading)},r{f.y,-f.x},c=at.plan();
        auto h=[&](float a,float b){return ground->height(c+f*a+r*b);};
        const float a=-spec.axle,b=spec.wheelbase-a,t=spec.track/2;
        const float fr=h(a,t),fl=h(a,-t),rr=h(-b,t),rl=h(-b,-t);
        const V3 n=unit(V3(f,0)*-((fr+fl-rr-rl)/2/spec.wheelbase)+V3(r,0)*-((fr+rr-fl-rl)/2/spec.track)+V3(0,0,1));
        q=between({0,0,1},n)*q;
        p.z=(fr+fl)/2*b/spec.wheelbase+(rr+rl)/2*a/spec.wheelbase;
    }
    if(metal && metal->awake){metal->settle();folding=false;struck.told=true;fit();} // else the next step would take it back to where it was hit
    q=q.unit();
    pose=last=safe={p+q.act(spec.middle),q};
    velocity=turning={};
    for(int i=0;i<4;i++) {
        const int s=wheels[i].surface;
        wheels[i]=Wheel{};wheels[i].surface=s;wheels[i].load=spec.mass*g/4;
        lastWheels[i]={};
    }
    gear=1;backing=braking=reversing=false;shiftLeft=0;engine=inside?spec.idle*pi/30:0; // or the eye would start by looking back
    thumb=bearing=aid=pedal=mood=stop=0;hand=inside?0:1;
    speed=ahead=aside=slide=room=0;
    tipped=0;scrape=0;rough=0;load=0;
    wake();
    show(1);
}

void Car::launch(V3 v,float spinning) {
    wake();
    velocity=v;turning={0,0,-spinning};
    const float s=dot(v,pose.q.act({0,-1,0}));
    for(auto& w:wheels)w.speed=s/spec.radius;
    backing=s<-1;
    gear=backing?-1:pick(s);
    engine=std::max(spec.idle*pi/30,std::abs(s)/spec.radius*ratio(gear));
}

void Car::step(float dt,const Floor& ground,std::vector<Mover>& movers) {
    if(!(dt>0) || !std::isfinite(dt))return;
    bank+=std::min(dt,.1f);
    for(auto& m:movers)m.struck=0;
    room=0;                                       // the world may have changed since the last picture
    const V3 was=velocity;
    int ticks=0;
    if(asleep) {
        bool go=inside && (controls.throttle>.02f || controls.brake>.1f);
        for(auto& m:movers)go|=len2(m.velocity)>.01f &&
            gap(m.at.plan(),pose.at.plan())<4.5f+len(m.half)+len(m.velocity)*.1f;
        if(go)wake();
    }
    while(bank>=tickTime) {
        bank-=tickTime;
        ticks++;
        last=pose;
        for(int i=0;i<4;i++)lastWheels[i]={wheels[i].steer,wheels[i].turned,wheels[i].travel};
        if(!asleep)tick(tickTime,ground);
        for(auto& m:movers) {
            m.at+=m.velocity*tickTime;
            m.yaw+=m.spin*tickTime;
            if(len2(m.at.plan()-pose.at.plan())<36+len2(m.half)*4)hit(m);
        }
        if(asleep)idle();else settle(ground);
        if(smash) {
            if(metal)metal->stand(pose.at,pose.q,velocity,turning);
            smash->tick(tickTime,ground);
            if(metal && (metal->awake || folding))back();
        }
    }
    if(ticks) {
        const float a=std::min(1.f,ticks*tickTime*14);
        const V3 felt=(velocity-was)/(ticks*tickTime);
        ahead+=(clamp(dot(felt,forward()),-30,30)-ahead)*a;
        aside+=(clamp(dot(felt,right()),-30,30)-aside)*a;
    }
    show(bank/tickTime);
}

// Between two ticks: where the picture is.
void Car::show(float a) {
    const Quat q=blend(last.q,pose.q,a);
    axisX=q.act({1,0,0});axisY=q.act({0,1,0});axisZ=q.act({0,0,1});
    base=mix(last.at,pose.at,a)-q.act(spec.middle);
    for(int i=0;i<4;i++)shown[i]=mix(lastWheels[i],V3(wheels[i].steer,wheels[i].turned,wheels[i].travel),a);
    rpm=engine*30/pi;
    steering=bearing*spec.column;
}

// Standing, engine running: only the steering and the needle move.
void Car::idle() {
    const float dt=tickTime;
    thumb+=clamp((inside?controls.steer:0)-thumb,-dt*4,dt*4);
    bearing+=(std::atan(std::tan(spec.steer)*thumb)-bearing)*std::min(1.f,dt*12);
    for(int i=0;i<2;i++)wheels[i].steer=ackermann(i);
    engine+=((inside?spec.idle*pi/30:0)-engine)*dt*3;
    braking=inside && controls.brake>.04f;
    load*=.98f;rough*=.98f;scrape=0;
    ahead*=.97f;aside*=.97f;
    for(auto& w:wheels)w.spray=w.slip=w.along=w.across=0;
}

V3 Car::turn(V3 t) const {
    const V3 l=pose.q.back().act(t);
    return pose.q.act({l.x/spec.inertia.x,l.y/spec.inertia.y,l.z/spec.inertia.z});
}

void Car::tick(float dt,const Floor& ground) {
    const auto& s=spec;
    const Quat q=pose.q;
    const V3 F=q.act({0,-1,0}),R=q.act({-1,0,0}),U=q.act({0,0,1});
    speed=dot(velocity,F);
    const float side=dot(velocity,R),pace=len(velocity);
    slide=pace>1.5f?std::atan2(side,std::abs(speed)):0;
    drive(dt,side);

    // Suspension, and how each tyre meets the road.
    const float sprung=s.mass-4*s.hub;
    float lift=0,shaking=0;
    V3 push,twist;
    int contacts=0;
    const float bar[2]={(wheels[0].travel-wheels[1].travel)*s.bar[0],(wheels[2].travel-wheels[3].travel)*s.bar[1]};
    float press[4]{};
    V3 normals[4],heads[4];
    for(int i=0;i<4;i++) {
        Wheel w=wheels[i];
        const int end=i/2;
        const float left=i%2==0?1.f:-1.f;
        const V3 arm=q.act(hub(i)+V3(0,0,w.travel)-s.middle),at=pose.at+arm;
        const float mount=dot(velocity+cross(turning,arm),U);
        const V3 head=F*std::cos(w.steer)+R*std::sin(w.steer);
        const V2 flat=unit(head.plan()),beside{flat.y,-flat.x},p=at.plan();
        const float h0=ground.height(p);
        w.surface=ground.surface(p);
        V3 normal=ground.normal(p);
        if(!(normal.z>.9f))normal={0,0,1};
        const auto& tex=material(w.surface);
        const float bump=tex.bump*(ripple(p*7.3f)*.65f+ripple(p*2.9f+V2{9,4})*.9f);
        shaking+=tex.bump*std::min(pace,20.f)*12;
        const float R0=s.radius+rubber;

        // Pressed on the flat, and against any step in front, behind or beside.
        V3 force;
        const float far=s.radius*.93f,slope=-dot(normal.plan(),flat)/normal.z*far;
        const float fore=ground.height(p+flat*far),aft=ground.height(p-flat*far);
        const bool stepped=fore-h0-slope>.05f || aft-h0+slope>.05f || h0-fore+slope>.05f || h0-aft-slope>.05f;
        const float under=stepped?h0:h0*.5f+(fore+aft)*.25f;
        const float deep=R0-(at.z-under-bump)*normal.z;
        if(deep>0)force+=normal*clamp(s.tyreSpring*deep-s.tyreDamper*w.lift,0,26000);
        if(stepped)for(int k=0;k<2;k++) {
            const float d=k?-far:far,h1=k?aft:fore;
            if(!(h1-h0-slope*d/far>.05f))continue; // a step, not just a hill
            float lo=0,hi=d,top=h1;
            for(int n=0;n<5;n++) {
                const float m=(lo+hi)/2,h=ground.height(p+flat*m);
                if(h-h0-slope*m/far>.03f) {hi=m;top=h;}else lo=m;
            }
            const float up=std::max(at.z-top,.02f),length=std::sqrt(hi*hi+up*up),in=R0-length;
            if(in>0) {
                force+=V3(-flat.x*hi,-flat.y*hi,up)/length*std::min(s.tyreSpring*in,24000.f);
                if(pace>1.5f && w.shake<=0) {
                    w.shake=.35f;
                    if(onKerb)onKerb(std::min(std::abs(speed),pace)*std::abs(hi)/length*.6f,i);
                }
            }
        }
        for(float d:{.10f,-.10f}) {
            const float h1=ground.height(p+beside*d);
            if(!(h1-h0>.05f && h1<at.z))continue;
            float lo=0,hi=d;
            for(int n=0;n<4;n++) {
                const float m=(lo+hi)/2;
                if(ground.height(p+beside*m)-h0>.03f)hi=m;else lo=m;
            }
            const float over=dot(velocity+cross(turning,arm),V3(beside,0))*(d>0?1.f:-1.f);
            const float f=clamp(90000*(.10f-std::abs(hi))+1500*std::max(over,0.f),0,9000);
            force-=V3(beside,0)*(d>0?f:-f);
        }
        w.shake-=dt;

        // The spring, the damper, the bar, and rubber at both ends.
        const float give=w.lift-mount;
        float spring=rest[end]+s.spring[end]*w.travel+(give>0?s.bump[end]:s.rebound[end])*give+left*bar[end];
        if(w.travel>s.up) {const float e=w.travel-s.up;spring+=130000*e+1800000*e*e+2500*give;}
        if(w.travel<-s.down) {const float e=-s.down-w.travel;spring-=90000*e-1500*give;}
        spring=clamp(spring,-9000,42000);
        // Links: the road's sideways push leans on the arm as well as the spring.
        const float link=clamp(-w.push.y*(-left)*s.centre/(s.track/2)+(end==0?-w.push.x:w.push.x)*s.dive,-3000,3000);
        const float straight=dot(force,U);
        w.lift+=((straight-spring-link)/s.hub-g*U.z)*dt;
        w.travel=clamp(w.travel+(w.lift-mount)*dt,-s.down-.05f,s.up+.07f);
        lift+=spring+link;
        twist+=cross(arm,U*(spring+link));
        const V3 flatForce=force-U*straight;
        push+=flatForce;
        twist+=cross(arm,flatForce);

        w.load=std::max(0.f,straight);
        w.touching=w.load>40;
        contacts+=w.touching;
        press[i]=w.load;
        w.ground={at.x,at.y,h0};
        normals[i]=normal;heads[i]=unit(head-normal*dot(head,normal));
        wheels[i]=w;
    }

    // Engine, gearbox, wheels, tyres: twice as fine, for they are light and stiff.
    float grips[4],across[4],forth[4];
    for(int i=0;i<4;i++) {
        const auto& w=wheels[i];
        const V3 v=velocity+cross(turning,w.ground-pose.at);
        forth[i]=dot(v,heads[i]);across[i]=dot(v,cross(heads[i],normals[i]));
        grips[i]=s.grip*hold(w.surface,wet)*clamp(1+s.sag*(1-press[i]/(s.mass*g/4)),.72f,1.12f)*press[i];
    }
    for(int n=0;n<2;n++)spin(dt/2,forth,across,grips,press);
    for(int i=0;i<4;i++) {
        const auto& w=wheels[i];
        const V3 f=heads[i]*w.push.x+cross(heads[i],normals[i])*w.push.y;
        push+=f;
        twist+=cross(w.ground-pose.at,f);
    }

    // Air, and the steadying hand.
    push-=velocity*(pace*.5f*1.22f*s.drag);
    // Bushes brush past: they take some of the speed and stop nobody.
    brushed=0;
    if(pace>.2f) {
        const V2 p=pose.at.plan(),f=F.plan()*1.7f;
        const float k=(ground.leaves(p+f)+ground.leaves(p)+ground.leaves(p-f))/3;
        if(k>.01f) {
            const V3 d=velocity/pace;
            push-=V3(d.x,d.y,0)*(s.mass*k*std::min(1.f,pace*.5f)*(.9f+.13f*pace));
        }
        brushed=k;
    }
    rough+=(clamp(shaking/4,0,1)-rough)*std::min(1.f,dt*6);
    steadyHand(dt,contacts,U,F,twist);
    const float hard=dot(push,U);
    velocity+=(V3(0,0,-g)+U*((lift+hard)/sprung)+(push-U*hard)/s.mass)*dt;
    turning+=turn(twist)*dt;
    if(!contacts)turning*=std::exp(-dt*.8f);

    // In the air, and down again.
    if(!contacts) {air+=dt;fall=-velocity.z;}
    else {
        if(air>.12f && onLanding)onLanding(std::max(fall,0.f));
        air=0;
    }
    sinceHit+=dt;
}

// Torque through the driveline, tyres that bend before they slide.
void Car::spin(float dt,const float* forth,const float* across,const float* grips,const float* press) {
    const auto& s=spec;
    const float r=s.radius,I=s.wheelInertia;
    // The engine: pulls, drags, and keeps itself turning.
    const float revs=engine*30/pi;
    float gas=inside?pedal*cut:0;
    if(revs>s.red)gas=0;
    if(shiftLeft>0)gas*=.1f;
    const float full=torque(revs),drag=9+.050f*engine;
    float made=full*gas-drag*(1-gas);
    if(inside)made+=clamp((s.idle*pi/30-engine)*4,0,90);else if(engine<1)made=0;
    load+=(gas*std::min(1.f,full/150)-load)*std::min(1.f,dt*14);
    // The clutch bites as the engine comes up, lets go for a change of gear, a handbrake, or a stop.
    const float G=ratio(gear);
    float bite=340*smooth(s.idle*1.04f,2300,revs)*(1-smooth(.2f,.5f,hand));
    if(shiftLeft>0)bite=0;else bite*=smooth(0,.16f,sinceShift)*.9f+.1f;
    const float axle=(wheels[2].speed+wheels[3].speed)/2,pull=-(wheels[2].push.x+wheels[3].push.x)*r;
    const float behind=(engine+dt*made/s.flywheel)-(axle+dt*pull/(2*I))*G;
    const float through=clamp(behind/(dt*(1/s.flywheel+G*G/(2*I))+1.f/45),-bite,bite);
    engine=std::max(0.f,engine+(made-through)/s.flywheel*dt);
    if(shiftLeft>0)engine+=(std::max(std::abs(axle*G),s.idle*pi/30)-engine)*std::min(1.f,dt*16);
    const float out=through*G*(through*G*axle>0?s.passed:1);
    const float hold=s.lock+std::abs(out)*.12f;
    const float diff=clamp((wheels[2].speed-wheels[3].speed)/(dt*2/I+1.f/60),-hold,hold);

    for(int i=0;i<4;i++) {
        Wheel& w=wheels[i];
        float turn=i<2?0:out/2+(i==2?-diff:diff);
        turn-=w.push.x*r;
        // Brakes hold; they never push.
        float pads=s.brakes/2*(i<2?s.bias:1-s.bias)*stop*w.hold;
        if(i>1)pads+=s.handbrake*hand;
        pads+=s.roll*material(w.surface).drag*press[i]*r;
        float turning=w.speed+turn/I*dt;
        const float most=pads/I*dt;
        turning=std::abs(turning)<=most?0:turning-(turning>0?most:-most);
        w.speed=clamp(turning,-260,260);

        // The tyre: bends with the slip, lets go of the bend as it rolls. At a stand the bend is what holds the car on a hill.
        const V2 peak{s.peakAlong,s.peakAcross*(i<2?1:s.rearPeak)};
        const float roll=std::abs(w.speed)*r;
        const V2 slip{w.speed*r-forth[i],-across[i]};
        const float sliding=len(slip);
        w.bend={(w.bend.x+slip.x*dt)/(1+dt*roll/s.relaxAlong),(w.bend.y+slip.y*dt)/(1+dt*roll/s.relaxAcross)};
        V2 b{w.bend.x/(s.relaxAlong*peak.x),w.bend.y/(s.relaxAcross*peak.y)};
        const float size=len(b);
        if(size>1) {b=b/size;w.bend=w.bend/size;}
        const float over=len(V2{slip.x/peak.x,slip.y/peak.y})/std::max(roll,1.f);
        w.slip=press[i]>40?over:0;
        const float k=std::min(size,1.f),f=std::sin(1.4f*std::atan(2.08f*k))*(1-(1-s.slide)*smooth(1.2f,4.5f,over));
        V2 way=k>1e-5f?b/k:V2{};
        const float gone=smooth(1.5f,5,over);
        if(gone>0 && sliding>.01f) {
            way=mix(way,slip/sliding,gone);
            const float l=len(way);
            if(l>1e-4f)way=way/l;
        }
        V2 push=way*f*grips[i];
        const float slow=1-smooth(.3f,2.5f,std::sqrt(forth[i]*forth[i]+across[i]*across[i]));
        if(slow>0)push+=V2{slip.x*(w.speed==0?4200.f:900.f),slip.y*4200}*slow;
        const float l=len(push);
        if(l>grips[i])push*=grips[i]/l;
        w.push=push;
        w.along=slip.x;w.across=-slip.y;

        // Pads that let go before the wheel stops turning.
        const float lead=forth[i]>=0?-slip.x:slip.x,going=std::abs(forth[i]);
        const float grab=clamp((lead/std::max(going,1.f)/s.peakAlong-.85f)/.7f,0,1)*smooth(1.5f,4,going)*brakeHelp;
        w.hold+=clamp((1-grab)-w.hold,-dt*40,dt*12);
        w.turned+=w.speed*dt;
        if(std::abs(w.turned)>600) {
            const float t=pi*2*std::trunc(w.turned/(pi*2));
            w.turned-=t;lastWheels[i].y-=t;
        }
        const float film=w.surface==4 || w.surface==5?.3f:1;
        w.spray=press[i]>40?wet*film*clamp(smooth(3,26,going)+smooth(1,9,std::abs(slip.x))*.7f+smooth(2,9,std::abs(across[i]))*.4f,0,1):0;
    }
    // Too much foot on a wet road: ease the engine, not all the way.
    const float meant=smooth(.10f,.25f,std::abs(slide))*smooth(.5f,.8f,pedal); // a slide with the foot down is no accident
    const float wild=std::max(slipOf(2,forth[2]),slipOf(3,forth[3]));
    const float goal=1-traction*(1-.65f*meant)*clamp((wild-1)/1.6f,0,1)*(hand>.2f?.3f:1);
    cut+=clamp(goal-cut,-dt*14,dt*3.5f);
}
float Car::slipOf(int i,float v) const {
    const auto& w=wheels[i];
    return w.load>40?std::abs(w.speed*spec.radius-v)/std::max(std::abs(v),2.2f)/spec.peakAlong:1.5f;
}
int Car::pick(float v) const {
    for(int n=1;n<5;n++)if(v/spec.radius*ratio(n)*30/pi<3300)return n;
    return 5;
}

// From thumbs to pedals, gears and road wheels.
void Car::drive(float dt,float side) {
    const auto& s=spec;
    const Hands c=inside?controls:Hands{0,0,0,1};
    const float v=std::abs(speed),gas=finite(c.throttle,0),stopping=finite(c.brake,0);
    auto tell=[&](int n){if(onShift)onShift(n);};
    // Brake at a stand becomes reverse; throttle in reverse brakes, then goes.
    if(backing) {
        if((gas>.1f && speed>-.6f) || speed>1.5f) {backing=false;backWait=0;gear=1;sinceShift=0;tell(1);}
    } else if(stopping>.1f && gas<.1f && v<.4f) {
        backWait+=dt;
        if(backWait>.22f) {backing=true;gear=-1;sinceShift=0;tell(-1);}
    } else backWait=0;
    float foot=backing?stopping:gas,brake=backing?gas:stopping;
    if(backing)foot*=.75f*(1-smooth(7,9.5f,-speed));
    // On the engine's side a foot moves quickly but not at once; so do the brakes.
    pedal+=clamp(foot-pedal,-dt*9,dt*5.5f);
    if(v<.45f && foot<.03f)brake=std::max(brake,.4f);         // it waits for you, on any hill
    mood+=(pedal-mood)*std::min(1.f,dt*(pedal>.9f?8:2.2f));    // the gearbox listens to what you mean
    stop+=clamp(brake-stop,-dt*12,dt*8);
    hand+=clamp(finite(c.handbrake,0)-hand,-dt*9,dt*12);
    sinceHand=hand>.2f?0:sinceHand+dt;
    pulled=hand>.2f?pulled+dt:0;
    braking=inside && (backing?gas:stopping)>.04f;
    reversing=backing && inside;

    sinceShift+=dt;
    if(shiftLeft>0) {shiftLeft-=dt;if(shiftLeft<=0)sinceShift=0;}
    else if(!backing && sinceShift>.45f && hand<.2f) {
        const float revs=speed/s.radius*ratio(gear)*30/pi,turns=engine*30/pi;
        const float mean=pedal>.9f?pedal:mood,up=2350+(s.red-400-2350)*std::pow(mean,1.3f),down=1250+2350*mean*mean;
        const bool leaning=std::abs(aside)>4.5f || std::abs(slide)>.2f;
        if(gear<5 && revs>up && (!leaning || turns>s.red-250))change(gear+1);
        else if(sinceShift>(pedal>.9f?.45f:1.4f)) {
            // Straight to the right one, but never into first in the middle of a bend.
            int n=gear;
            float r=revs;
            while(n>1 && r<(leaning && n<3?1150:down)) {
                const float next=r*ratio(n-1)/ratio(n);
                if(next>up*.86f)break;
                n--;r=next;
            }
            if(n!=gear)change(n);
        }
    }

    // Steering. The thumb asks for a bend; how sharp depends on what the tyres could hold at this speed.
    const float ask=finite(c.steer,-1);
    const float quick=ask*thumb<0 || std::abs(ask)<std::abs(thumb)?7-2*smooth(10,30,v):5-2.2f*smooth(8,30,v);
    thumb+=clamp(ask-thumb,-dt*quick,dt*quick);
    const float most=s.grip*hold(wheels[0].surface,wet)*g;
    const float sharp=std::min(std::tan(s.steer)/s.wheelbase,most*1.02f/std::max(v*v,1.f)),extra=.055f*smooth(4,14,v);
    float goal=std::atan(s.wheelbase*sharp*thumb)+extra*thumb;
    // Help: front wheels turn toward where the car is really going when the tail steps out.
    float help=0;
    if(speed>3) {
        const float tail=side+(s.axle+s.wheelbase-s.middle.y)*turning.z,drift=std::atan2(tail,speed),free=.10f;
        const float extra=std::abs(drift)>free?drift-(drift>0?free:-free):0;
        const float want=thumb*speed*sharp,over=yawRate()-want;
        const float spun=std::abs(yawRate())>std::abs(want) || yawRate()*want<0?over:0;
        help=(extra*.95f-spun*.085f)*steerHelp*smooth(4,9,speed)*(hand>.2f?.25f:1);
    }
    // A blow that folds the car takes the wheel out of Jules's hands for a moment: nobody catches a slide in the
    // middle of a crash, and their arms would fly across the picture.
    if(folding || (metal && metal->awake))shaken=1.3f;else if(shaken>0)shaken=std::max(0.f,shaken-dt);
    if(shaken>0)help*=std::max(0.f,1-shaken);
    aid+=(help-aid)*std::min(1.f,dt*22);
    goal=clamp(goal+aid,-s.steer,s.steer);
    if(hand>.2f)goal=mix(goal,std::atan(std::tan(s.steer*.8f)*thumb),.6f);
    bearing+=clamp((goal-bearing)*std::min(1.f,dt*30),-dt*5.5f,dt*5.5f);
    for(int i=0;i<2;i++)wheels[i].steer=ackermann(i);
}
float Car::ackermann(int i) const {
    const float t=std::tan(bearing);
    if(!(std::abs(t)>1e-4f))return bearing;
    // The left wheel is outside in a right turn.
    return std::atan(spec.wheelbase/(spec.wheelbase/t+(i==0?1:-1)*spec.track/2*.7f));
}
void Car::change(int n) {
    gear=n;shiftLeft=spec.shift;sinceShift=0;
    if(onShift)onShift(n);
}

// Small forces no real car has: enough to forgive a thumb, too little to notice.
void Car::steadyHand(float dt,int contacts,V3 U,V3 F,V3& twist) {
    const float I=spec.inertia.z,rate=yawRate();
    if(contacts>2 && speed>5 && inside) {
        const float most=spec.grip*hold(wheels[2].surface,wet)*g*1.12f/speed;
        const float over=std::abs(rate)>most?rate-(rate>0?most:-most):0;
        const float free=.14f+.26f*smooth(.4f,.8f,pedal),off=std::abs(slide)>free?slide-(slide>0?free:-free):0;
        const float ease=smooth(0,.35f,sinceHand)*stability*smooth(4,9,speed);
        // The nose should not swing faster than the path bends: that is what makes a quick car feel nervous.
        const float swing=(rate-aside/speed)*3*smooth(12,30,speed);
        twist.z+=clamp(over*4-off*4+swing,-4.5f,4.5f)*I*ease;
    }
    // The handbrake turns the car, as everyone expects it to.
    if(hand>.3f && contacts>2 && std::abs(thumb)>.2f && len(velocity)>2.5f && rate*(thumb>0?1:-1)<2.2f)
        twist.z-=thumb*smooth(.35f,.8f,pulled)*1.6f*I;
    // Leaning too far, or lying on its side: come back.
    const V3 lean=cross(U,{0,0,1});
    const float far=1-U.z;
    if(far>.06f)twist+=lean*(smooth(.06f,.4f,far)*spec.inertia.y*7)-V3(turning.x,turning.y,0)*(spec.inertia.y*.8f);
    if(U.z<.6f && contacts<3 && len(velocity)<4)tipped+=dt;else if(U.z>.85f)tipped=0;
    if(tipped>.6f) {
        const V3 way=len(lean)<.15f?F:lean;
        twist+=unit(way)*(spec.inertia.y*34)-turning*(spec.inertia.y*5);
    }
}

// Move, then get out of whatever was run into.
void Car::settle(const Floor& ground) {
    const float dt=tickTime;
    if(metal && metal->awake) {                   // the metal has the car: tell it what wheels, weight and wind did, and it moves by itself
        floor(ground);
        metal->push(velocity-metal->velocity,turning-metal->turning);
        still=0;
        return;
    }
    if(tipped>.6f && velocity.z<1.2f && pose.at.z<ground.height(pose.at.plan())+1)velocity.z+=14*dt;
    pose.at+=velocity*dt;
    const V3 w=turning*dt;
    const float a=len(w);
    if(a>1e-9f)pose.q=(Quat::about(a,w/a)*pose.q).unit();
    walls(ground);
    floor(ground);

    // Never anything stupid: if the numbers go wrong, go back to where they were right.
    const bool fine=std::isfinite(pose.at.x) && std::isfinite(pose.at.y) && std::isfinite(pose.at.z) &&
        std::isfinite(pose.q.x) && len(velocity)<120 && len(turning)<40;
    if(!fine || pose.at.z<ground.height(pose.at.plan())-2) {
        rescues++;
        pose=last=safe;
        velocity=turning={};
        for(int i=0;i<4;i++) {const int f=wheels[i].surface;wheels[i]=Wheel{};wheels[i].surface=f;lastWheels[i]={};}
        engine=spec.idle*pi/30;
        return;
    }
    sinceSafe+=dt;
    if(sinceSafe>.5f && grounded()==4) {sinceSafe=0;safe=pose;}

    // Parked is parked.
    const bool quiet=len2(velocity)<.0025f && len2(turning)<.0016f && !(inside && controls.throttle>.02f) &&
        !(backing && controls.brake>.1f) && grounded()>2 && tipped==0;
    still=quiet?still+dt:0;
    if(still>.7f) {
        asleep=true;velocity=turning={};
        for(auto& w:wheels)w.speed=w.lift=0;
    }
}

void Car::walls(const Floor& ground) {
    room-=(len(velocity)+std::abs(turning.z)*2.6f)*tickTime;
    scrape*=.985f;
    if(room>0)return;
    const Quat q=pose.q;
    const float r=disc,far=spec.body.y/2-spec.body.x/2;
    auto spot=[&](V2 p){return (pose.at+q.act(V3(p.x,p.y,.48f)-spec.middle)).plan();};
    // Three looks along the spine say which parts of the outline can be near anything.
    const V2 spine[3]={{0,-far},{0,0},{0,far}};
    float near[3];
    for(int i=0;i<3;i++)near[i]=ground.clear(spot(spine[i])).distance;
    struct Hit {V2 p,away;float deep;};
    float free=1e9f;
    static thread_local std::vector<Hit> hits;
    hits.clear();
    for(V2 p:rings) {
        float least=0;
        for(int i=0;i<3;i++)least=std::max(least,near[i]-gap(p,spine[i]));
        if(least>r+.02f) {free=std::min(free,least-r);continue;}
        const Clear c=ground.clear(spot(p));
        free=std::min(free,c.distance-r);
        if(c.distance<r && len2(c.away)>.25f)hits.push_back({p,unit(c.away),r-c.distance});
    }
    room=std::max(0.f,free-.02f);
    if(hits.empty()){loose={};return;}
    if(metal && smash) {
        float hard=0;
        for(auto& h:hits)hard=std::max(hard,-dot(velocity+cross(turning,V3(spot(h.p),pose.at.z)-pose.at),V3(h.away,0)));
        if(hard>crash::Smash::from){fold(hard);return;}
    }
    static thread_local std::vector<V2> ways;
    ways.clear();
    for(auto& h:hits)ways.push_back(h.away);
    if(working(ground,ways.data(),ways.size()))return;

    // Out of the wall, deepest first.
    V2 moved;
    for(int n=0;n<4;n++) {
        float worst=.002f;
        V2 way;
        for(auto& h:hits) {const float d=h.deep-dot(moved,h.away);if(d>worst) {worst=d;way=h.away*(d-.001f);}}
        if(way==V2{})break;
        moved+=way;
    }
    // A car with metal never meets a wall fast without folding, so whatever is deeper than a tick can bring it was left behind by a crash: it eases out, and up the slope if there is one.
    const float l=len(moved),most=smash?.012f:.3f;
    const V2 foot=pose.at.plan();
    if(l>most)moved*=most/l;
    pose.at+=V3(moved,0);
    if(l>most)pose.at.z+=clamp(ground.height(pose.at.plan())-ground.height(foot),0,most);

    // Then the blow. Metal folds: the harder the hit, the less comes back.
    struct Touch {V3 at,n;float mass,goal,sum=0,rub=0;};
    static thread_local std::vector<Touch> touches;
    touches.clear();
    for(auto& h:hits) {
        const V3 n(h.away,0);
        const V2 c=spot(h.p)-h.away*r;
        const V3 at(c,pose.at.z-.04f),arm=at-pose.at;
        const float into=-dot(velocity+cross(turning,arm),n);
        touches.push_back({at,n,1/inverseMass(arm,n),into>.6f?into*(.05f+.20f*std::exp(-into/3)):0});
    }
    const V3 before=velocity;
    for(int n=0;n<6;n++)for(auto& t:touches) {
        const V3 arm=t.at-pose.at;
        V3 v=velocity+cross(turning,arm);
        const float j=std::max(0.f,t.sum+(t.goal-dot(v,t.n))*t.mass)-t.sum;
        t.sum+=j;
        shove(t.n*j,arm);
        v=velocity+cross(turning,arm);
        const V3 side(-t.n.y,t.n.x,0);
        const float most=.24f*t.sum,k=clamp(t.rub-dot(v,side)/inverseMass(arm,side),-most,most)-t.rub;
        t.rub+=k;
        shove(side*k,arm);
    }
    turning.z=clamp(turning.z,-3.6f,3.6f);
    const auto& hardest=*std::max_element(touches.begin(),touches.end(),[](auto& a,auto& b){return a.sum<b.sum;});
    const float blow=len(velocity-before);
    if(hardest.sum>0)scrape=std::max(scrape,std::abs(dot(velocity+cross(turning,hardest.at-pose.at),V3(-hardest.n.y,hardest.n.x,0))));
    if(blow>.35f && sinceHit>.09f) {sinceHit=0;if(onImpact)onImpact(blow,hardest.at);}
}

// A crash can leave something thin between two points of the bent outline (a railing, the corner of a house). They then push against each other for good, and no pedal gets the car away.
// Whoever tries anyway works it loose: over to the nearest place where it is free, never to the other side of what it hit.
bool Car::working(const Floor& ground,const V2* away,size_t many) {
    if(!(metal && metal->version>0 && smash && inside && (controls.throttle>.2f || controls.brake>.2f))) {tried=0;loose={};return false;}
    if(loose.left>0) {
        const float k=std::min(loose.left,tickTime*.9f),share=k/std::max(len(loose.by),.05f);
        const V2 foot=pose.at.plan();
        pose.at+=V3(loose.by*share,0);
        pose.at.z+=ground.height(pose.at.plan())-ground.height(foot);
        pose.q=(Quat::about(loose.turn*share,{0,0,1})*pose.q).unit();
        velocity*=.95f;turning*=.95f;
        if(loose.left>k)loose.left-=k;else loose={};
        return true;
    }
    bool pinched=false;
    for(size_t i=0;i<many && !pinched;i++)for(size_t j=0;j<i && !pinched;j++)pinched=dot(unit(away[i]),unit(away[j]))<-.1f;
    tried=pinched && len(velocity)<.25f?tried+tickTime:0;
    if(!(tried>.6f))return false;
    tried=0;
    const float r=disc+.01f;
    const V2 here=pose.at.plan();
    auto open=[&](V2 p,float least){return ground.clear(p).distance>=least;};
    for(int n=0;n<30;n++)for(float w:{0.f,.08f,-.08f,.2f,-.2f,.4f,-.4f})for(int i=0;i<16;i++) {
        const float far=.05f+n*.1f,a=i*pi/8;
        const V2 by=V2{std::cos(a),std::sin(a)}*far;
        if(!open(here+by,.5f))continue;
        bool good=true;
        for(int m=1;good && m*.25f<=far;m++)good=open(here+by*(m*.25f/far),.3f);
        const Quat q=Quat::about(w,{0,0,1})*pose.q;
        for(size_t k=0;good && k<rings.size();k++)good=open(here+by+q.act(V3(rings[k],.48f)-spec.middle).plan(),r);
        if(!good)continue;
        loose={by,w,far};
        return true;
    }
    return false;
}

// Hard enough to bend it: from where it was a tick ago the metal takes over.
void Car::fold(float hard) {
    if(metal->awake)return;
    wake();folding=true;room=0;
    struck={velocity,true,0};
    sinceHit=0;
    if(onImpact)onImpact(hard,pose.at);
    pose=last;
    metal->wake(pose.at,pose.q,velocity,turning,hard);
}
// The outline of the bent car, or of the new one.
void Car::fit() {
    rings=outline(spec);
    trim={};
    if(!metal)return;
    if(metal->version)for(V2& p:rings)p+=metal->pushed(p);
    trim=metal->shorter();
}
void Car::mend() {if(metal)metal->mend();folding=false;struck.told=true;fit();wake();}
// What the metal says the car is doing now.
void Car::back() {
    if(metal->awake && !folding){struck={velocity,false,0};wake();}
    struck.t+=tickTime;
    if(!struck.told && (struck.t>.03f || !metal->awake)) {
        struck.told=true;
        const float k=len(metal->velocity-struck.from);
        if(k>.35f){sinceHit=0;if(onImpact)onImpact(k*1.6f,metal->struckAt);}
    }
    folding=metal->awake;
    pose={metal->place,metal->pose};
    velocity=metal->velocity;turning=metal->turning;
    room=0;
    if(!metal->awake)fit();
}

// The body itself on the ground: a kerb under the sill, a bad landing, lying on the roof.
void Car::floor(const Floor& ground) {
    const V3 U=pose.q.act({0,0,1}),h=spec.body/2;
    float low=wheels[0].ground.z;
    for(auto& w:wheels)low=std::max(low,w.ground.z);
    const int corners=U.z>.8f?4:8;
    for(int i=0;i<corners;i++) {
        const float x=i&1?.08f-h.x:h.x-.08f,y=i&2?.1f-h.y:h.y-.1f;
        const V3 arm=pose.q.act(V3(i<4?x:x*.72f,i<4?y:y*.45f,i<4?spec.belly+.05f:spec.body.z)-spec.middle),at=pose.at+arm;
        if(!(at.z<low+.4f))continue;
        const float deep=ground.height(at.plan())-at.z;
        if(!(deep>0))continue;
        const V3 n{0,0,1},v=velocity+cross(turning,arm);
        const float down=-v.z,j=std::max(0.f,(down+std::min(deep*8,.8f))/inverseMass(arm,n));
        shove(n*j,arm);
        const V3 flat{v.x,v.y,0};
        const float l=len(flat);
        if(l>.01f)shove(flat/-l*std::min(j*.4f,l/inverseMass(arm,flat/l)),arm);
        if(down>1.2f && sinceHit>.15f) {sinceHit=0;if(onImpact)onImpact(down*.5f,at);}
    }
}

// Against another box. Both are moved apart and share the blow; returns its strength in N s.
float Car::hit(Mover& o) {
    const V3 foot=pose.at-pose.q.act(spec.middle);
    if(!(o.at.z<foot.z+spec.body.z && o.at.z+o.half.z*2>foot.z+.1f))return 0;
    if(o.soft && metal && metal->awake)return 0;
    const V3 f=pose.q.act({0,-1,0});
    const V2 a1=unit(f.plan()),a0{a1.y,-a1.x},b1{std::sin(o.yaw),std::cos(o.yaw)},b0{b1.y,-b1.x};
    const V2 ha{spec.body.x/2,(spec.body.y-trim.x-trim.y)/2},hb{o.half.x,o.half.y},ca=trim==V2{}?foot.plan():foot.plan()+a1*((trim.y-trim.x)/2),cb=o.at.plan(),d=ca-cb;
    const V3 v=velocity-o.velocity;
    // The way out that is shortest, counting that a fast one has gone deeper than it looks.
    float best=1e9f,deep=0;
    V2 out;
    for(V2 n:{a0,a1,b0,b1}) {
        const float ra=std::abs(dot(a0,n))*ha.x+std::abs(dot(a1,n))*ha.y,rb=std::abs(dot(b0,n))*hb.x+std::abs(dot(b1,n))*hb.y;
        const float c=dot(d,n),in=ra+rb-std::abs(c);
        if(in<=0)return 0;
        const V2 way=c<0?-n:n;
        const float score=in+std::max(0.f,dot(v.plan(),way))*.02f;
        if(score<best) {best=score;out=way;deep=in;}
    }
    if(o.soft && smash && -dot(v.plan(),out)>crash::Smash::from)return 0;
    // Where: the corners of each that are inside the other, or the middle of them.
    V2 sum;
    float count=0;
    for(int i=0;i<4;i++) {
        const V2 s{i&1?-1.f:1.f,i&2?-1.f:1.f};
        const V2 p=ca+a0*(s.x*ha.x)+a1*(s.y*ha.y),e=p-cb;
        if(std::abs(dot(e,b0))<hb.x+.02f && std::abs(dot(e,b1))<hb.y+.02f) {sum+=p;count++;}
        const V2 r=cb+b0*(s.x*hb.x)+b1*(s.y*hb.y),k=r-ca;
        if(std::abs(dot(k,a0))<ha.x+.02f && std::abs(dot(k,a1))<ha.y+.02f) {sum+=r;count++;}
    }
    const V2 p=count>0?sum/count:(ca+cb)/2;
    wake();
    const float share=o.mass/(o.mass+spec.mass),most=std::min(deep,o.soft && (!(trim==V2{}) || o.trimmed)?.004f:.25f);
    pose.at+=V3(out,0)*(most*share);
    o.at-=V3(out,0)*(most*(1-share));

    const V3 N(out,0),at(p,pose.at.z-.04f),arm=at-pose.at,far(p-cb,0);
    const float I=o.mass*(hb.x*hb.x+hb.y*hb.y)/3;
    auto other=[&](V3 n){const float c=cross(far,n).z;return 1/o.mass+c*c/I;};
    auto closing=[&]{return velocity+cross(turning,arm)-o.velocity-cross({0,0,-o.spin},far);};
    const float into=-dot(closing(),N);
    if(!(into>0))return 0;
    const float j=into*(1.05f+.2f*std::exp(-into/3))/(inverseMass(arm,N)+other(N));
    auto give=[&](V3 k){shove(k,arm);o.velocity-=k/o.mass;o.spin+=cross(far,k).z/I;};
    give(N*j);
    const V3 T(-N.y,N.x,0);
    give(T*clamp(-dot(closing(),T)/(inverseMass(arm,T)+other(T)),-.3f*j,.3f*j));
    if(o.mass<120)o.velocity.z+=std::min(into,14.f)*.16f; // light things hop
    turning.z=clamp(turning.z,-3.6f,3.6f);
    o.spin=clamp(o.spin,-14,14);
    o.struck+=j;
    if(j/spec.mass>.08f && sinceHit>.09f) {sinceHit=0;if(onImpact)onImpact(j/spec.mass,at);}
    return j;
}

// --- the eye

void Rig::step(float dt,const Car& car,const Floor& ground) {
    if(!(dt>0))return;
    const float d=std::min(dt,.1f);
    time+=d;joltAge+=d;looked+=d;
    // The view comes back by itself, a while after the finger has gone. From behind the car it is needed for driving, so sooner there.
    if(held)looked=0;
    const float wait=view==0 && std::abs(car.speed)>2?1.6f:4;
    if(toward){if(looked>1.2f)look+=(*toward-look)*std::min(1.f,d*(steady?1.2f:2));}
    else if(looked>wait)look*=std::exp(-d*3.2f*std::min(1.f,looked-wait));
    if(view!=seen){seen=view;fresh=true;}
    if(view==0)chase(d,car,ground);
    else if(view==1)inside(d,car,{.36f,.18f,1.18f},1);
    else inside(d,car,{0,-.62f,1.16f},.35f);
    cut=fresh;
    fresh=false;
}
V3 Rig::shake(const Car& car) const {
    if(steady)return {};
    const float v=std::abs(car.speed),road=car.rough*std::min(v/14,1.f)*.0030f+smooth(22,48,v)*.0012f;
    return V3(noise(41,0),noise(47,2),noise(37,4)*.7f)*(road+jolt*std::exp(-joltAge*7)*.030f);
}
// How far the eye can go out along `way` before it is in, or behind, something wide. A post does not count, and the
// corner of a house counts little by little, the more of it is in the way: so this never leaps when the eye swings past.
static float freeArm(V3 from,V3 way,float reach,const Floor& ground) {
    constexpr float skin=.45f;
    float t=1,blocked=-1,far=reach;
    auto end=[&](float b,float c) {
        // thick, or thin but going on to both sides, as a garden wall does and a post does not
        const float m=b+c/2;
        const V2 across=V2{way.y,-way.x}*.8f,q{from.x+way.x*m,from.y+way.y*m};
        const float wide=std::max(ground.clear(q+across).distance,ground.clear(q-across).distance);
        far=std::min(far,b+(reach-b)*(1-std::max(smooth(.9f,1.9f,c),1-smooth(.2f,.6f,wide))));
    };
    while(t<reach+.01f) {
        const float c=ground.clear({from.x+way.x*t,from.y+way.y*t}).distance;
        if(c<skin) {
            if(blocked<0)blocked=t;
            if(t-blocked>1.9f)break;
            t+=.10f;
        } else {
            if(blocked>=0)end(blocked,t-blocked);
            blocked=-1;
            t+=std::max(c-skin,.10f);
        }
    }
    if(blocked>=0)far=std::min(far,blocked-.05f);
    return std::max(far,.9f);
}
void Rig::chase(float dt,const Car& car,const Floor& ground) {
    const float v=std::abs(car.speed);
    const V3 f=car.forward(),at=car.position();
    auto out=[](float a){return V3(-std::sin(a),-std::cos(a),0);};
    // Reversing on purpose (not rolling out of a handbrake turn): after a moment the arm swings round to look back, and comes round again when the car goes forward.
    backing=!car.reversing || car.speed>.3f?0:car.speed<-1.2f?backing+dt:backing;
    const bool was=turned;
    if(backing==0)stay=false;
    turned=backing>.8f && !stay;
    if(turned!=was && !fresh) {
        // Swing round on the side with room. Between walls there is none: then it stays where it is.
        auto side=[&](float s){
            float least=1e9f;
            for(int i=1;i<8;i++)least=std::min(least,freeArm({at.x,at.y,0},out(arm+s*.4f*i),along,ground));
            return least;
        };
        const float l=side(-1),r=side(1);
        if(std::max(l,r)<3.2f){if(turned){turned=false;stay=true;}}else round=std::abs(l-r)<.5f?0:l>r?-1:1;
    }
    // Behind the car, but leaning toward where it is really going when it slides.
    const float faces=std::atan2(f.x,f.y);
    float goal=faces+(turned?pi:0);
    if(car.speed>4)goal+=clamp(car.slide,-.9f,.9f)*.45f*smooth(4,10,car.speed);
    if(fresh) {arm=goal;armSpeed=lift=lead=0;shortened=1;along=reach;sink={at.z,0};}
    // A spring that is never late by more than a glance: stiffer with speed, softer when it has a long way to go.
    float gone=turnOf(goal-arm);
    const float k=turned || std::abs(gone)>1.6f?2.1f:4.2f+2.6f*smooth(2,16,v);
    if(std::abs(gone)<1.2f)round=0;
    if(round*gone<0)gone+=round*2*pi;
    const int n=std::max(1,int(std::ceil(dt*120)));
    const float h=dt/n;
    float left=gone;
    for(int i=0;i<n;i++) {
        armSpeed+=(left*k*k-(armSpeed-car.yawRate()*.35f)*2*k)*h;
        armSpeed=clamp(armSpeed,-4.5f,4.5f);
        arm+=armSpeed*h;
        left-=armSpeed*h;
    }
    arm=turnOf(arm);
    // Into the bend: the eye looks past the car to where it will be.
    lead+=(clamp(car.yawRate()*.20f,-.16f,.16f)*smooth(3,12,v)*(turned?0:1)-lead)*std::min(1.f,dt*3.5f);
    wide+=(smooth(6,42,v)-wide)*std::min(1.f,dt*2.2f);
    // Longer when it pulls away, shorter when it brakes: the weight of the car seen from outside.
    along+=(reach+(tall?1.3f:0)+.55f*wide+clamp(car.ahead,-8,5)*.055f-along)*std::min(1.f,dt*3);
    // The car's bouncing stays with the car: the eye follows its height softly.
    for(int i=0;i<n;i++) {sink.y+=((at.z-sink.x)*64-sink.y*16)*h;sink.x+=sink.y*h;}
    if(std::abs(at.z-sink.x)>1.5f)sink.x=at.z-(at.z>sink.x?1.5f:-1.5f);
    // On a hill the arm lies along the hill.
    back+=(clamp(f.z*(turned?-1:1),-.35f,.35f)-back)*std::min(1.f,dt*3);

    // Where a wall leaves no room behind the car, the eye goes round to the nearest side that has some: never onto the roof.
    const float fingers=clamp(turnOf(look.x-looking)/dt,-5,5);
    looking=look.x;
    const float here=arm+look.x;
    const V3 hub{at.x,at.y,sink.x+aim};
    // From the middle of the car to its skin, that way.
    auto skin=[&](float a) {
        const float s=std::abs(std::sin(a-faces)),c=std::abs(std::cos(a-faces));
        return std::min(car.spec.body.x/2/std::max(s,.01f),car.spec.body.y/2/std::max(c,.01f));
    };
    auto open=[&](float a){return freeArm(hub,out(a),along,ground);};
    // How bad it is to stand there: no room behind the car's skin.
    auto bad=[&](float a){return std::max(0.f,1-(open(a)-skin(a)-.4f)/1.6f);};
    if(fresh)swerve=swerveSpeed=aside=0;
    const float need=bad(here);
    if(aside!=0 || need>.35f) {
        // Every 0.2 radians to both sides; what it already does counts for something, and so does what lies on the way there.
        float best=need*4+(aside==0?0:.5f),pick=0;
        for(float s:{1.f,-1.f})for(int i=1;i<=14;i++) {
            const float a=s*float(i)*.2f;
            const float cost=bad(here+a)*4+std::abs(a)*.5f+std::abs(a-swerve)*.35f-(std::abs(a-aside)<.1f && aside!=0?.8f:0);
            if(cost<best){best=cost;pick=a;}
        }
        if(aside!=0 && need<.05f)pick=0;
        aside=pick;
    }
    if(fresh)swerve=aside;
    if(aside!=0 || swerve!=0) {
        const float q=std::abs(aside)>std::abs(swerve)?6.f:2.6f;
        for(int i=0;i<n;i++){swerveSpeed=clamp(swerveSpeed+((aside-swerve)*q*q-swerveSpeed*2*q)*h,-3.2f,3.2f);swerve+=swerveSpeed*h;}
        if(aside==0 && std::abs(swerve)<.002f && std::abs(swerveSpeed)<.01f)swerve=swerveSpeed=0;
    }
    const float way=turnOf(here+swerve),up=clamp(-look.y,-.22f,.6f);
    const V3 ray=out(way);
    const float high=(height-.22f*wide+(tall?.25f:0)-aim)/reach+up*.9f-back*.9f;
    // Walls: draw the eye in when something solid stands between, or where it would be. A post passing by does not count.
    // It is drawn in before the corner comes: by feeling where car and eye will be in a moment, and to both sides,
    // where a wall counts more the nearer it is in angle.
    const float straight=open(way),turning=armSpeed+swerveSpeed+(fresh?0:fingers);
    float free=straight;
    for(float t:{.08f,.16f,.24f})free=std::min(free,freeArm(hub+V3(car.velocity.x,car.velocity.y,0)*t,out(way+turning*t),along,ground));
    for(int i=0;i<8;i++) {
        const float a=float(i/2+1)*.09f,spare=a*13;
        if(spare<along)free=std::min(free,open(way+(i%2?-a:a))+spare);
    }
    free=std::max(free,std::min(straight,skin(way)+.6f)); // what may come is no reason to come over the car
    const float want=std::min(free,along)/std::max(along,.1f);
    // In quickly and out slowly, and never from one picture to the next.
    for(int i=0;i<n;i++){const float q=want<shortened?15.f:2.4f;shortSpeed+=((want-shortened)*q*q-shortSpeed*2*q)*h;shortened+=shortSpeed*h;}
    if(fresh){shortened=want;shortSpeed=0;}
    const float d=along*std::min(shortened,1.f);
    // No room at all, whichever way: then it rises beside the car, little by little.
    const float tight=1-smooth(.05f,.9f,d-skin(way));
    V3 p=hub+ray*d+V3(0,0,high*d+tight*.6f);
    // Beside a wall it slides along it, while it is still on its way in.
    V2 off;
    for(int i=0;i<3;i++){const auto c=ground.clear(p.plan()+off);if(c.distance<.45f && d>1.2f)off+=c.away*(.45f-c.distance);}
    if(len(off)>.7f)off={};
    const V2 shove=off-push;
    const float far=len(shove);
    push=fresh || far<.0001f?off:push+shove*std::min(1.f,std::min(dt*24,dt*4.5f/far));
    p.x+=push.x;p.y+=push.y;
    // Easing or not, a hand's breadth of air always stays.
    const auto air=ground.clear(p.plan());
    if(air.distance<.2f) {
        const V2 o=air.away*std::min(.12f-air.distance>0?9.f:(.2f-air.distance)*dt*30,.2f-air.distance);
        p.x+=o.x;p.y+=o.y;push+=o;
    }
    // Never under the road, nor through the brow of a hill.
    const float floor=ground.height(p.plan())+.45f;
    lift+=(std::max(0.f,floor-p.z)-lift)*std::min(1.f,dt*(floor-p.z>lift?18:3));
    p.z=std::max(p.z+lift,floor-.15f);

    const V3 s=shake(car);
    eye=p+V3(s.x*std::cos(way),-s.x*std::sin(way),s.y)*1.5f;
    const V3 to=hub+V3(0,0,.10f)-p;
    yaw=turnOf(std::atan2(to.x,to.y)+lead+s.z*.4f);
    pitch=std::atan2(to.z,std::max(len(to.plan()),.4f))+.02f+s.y*.5f;
    const float lean=steady?0:clamp(car.aside*.0022f,-.018f,.018f);
    roll+=(-lean-roll)*std::min(1.f,dt*4);
    fov=(tall?60:47)+9*wide;
}
void Rig::inside(float dt,const Car& car,V3 place,float loose) {
    const V3 f=car.forward(),r=car.right(),u=car.up();
    if(fresh) {
        head=headSpeed={};glance=0;tilt={std::asin(clamp(f.z,-1,1)),0};
        lastRise=dot(car.velocity,u);
    }
    const float soft=steady?.3f:loose;
    // The head is a weight on a neck: thrown forward by the brakes, outward by a bend, down by a kerb.
    const float rise=dot(car.velocity,u),jump=clamp((rise-lastRise)/std::max(dt,.004f),-25,25);
    lastRise=rise;
    const V3 push=V3(-clamp(car.aside,-9,9)*.0085f,-clamp(car.ahead,-9,9)*.0095f,-jump*.0016f)*soft;
    const int n=std::max(1,int(std::ceil(dt*120)));
    const float h=dt/n;
    for(int i=0;i<n;i++) {headSpeed+=((push-head)*85-headSpeed*13)*h;head+=headSpeed*h;}
    head={clamp(head.x,-.10f,.10f),clamp(head.y,-.12f,.10f),clamp(head.z,-.05f,.05f)};
    // Eyes go into the bend before the car does.
    const float want=clamp(car.road()*.22f+car.yawRate()*.13f,-.24f,.24f)*loose*smooth(1,6,std::abs(car.speed));
    glance+=(want-glance)*std::min(1.f,dt*4.5f);
    // A person keeps the horizon more level than the car does.
    const V3 flatRight=unit(V3(f.y,-f.x,.00001f)),flatUp=cross(flatRight,f);
    const float nose=std::asin(clamp(f.z,-1,1)),lean=std::atan2(dot(r,flatUp),dot(r,flatRight)),follow=std::min(1.f,dt*14);
    tilt.x+=(nose-tilt.x)*follow;
    tilt.y+=(lean*(steady?.2f:.55f+.45f*(1-loose))-tilt.y)*follow;

    const V3 s=shake(car),b=belt(dt,car)*loose;
    eye=car.world(place+V3(-look.x*.05f*loose,0,0))+r*(head.x+b.x+s.x*.5f)+f*(head.y+b.y)+u*(head.z+b.z-std::max(b.y,0.f)*.35f+s.y*.6f);
    yaw=turnOf(std::atan2(f.x,f.y)+glance+clamp(look.x,-2.5f,2.5f));
    // Looking to the side, the car's nose going down is a lean, not a nod.
    const float c=std::cos(look.x),z=std::sin(look.x);
    pitch=tilt.x*c-tilt.y*z+clamp(look.y,-.6f,.6f)+(loose==1?-.045f:-.03f)-head.y*.12f*loose-b.y*.85f+s.y*.35f;
    roll=tilt.y*c+tilt.x*z+head.x*.10f+b.x*.5f+s.z*.4f;
    wide+=(smooth(8,42,std::abs(car.speed))-wide)*std::min(1.f,dt*2.2f);
    fov=(tall?66:54)+5*wide;
}
// In a crash the belt holds the body and the head flies on. Only from a blow no brake can give; otherwise all of it is zero.
V3 Rig::belt(float dt,const Car& car) {
    const V3 d=known?car.velocity-before:V3{};
    before=car.velocity;known=true;
    if(len(d)>std::max(.35f,32*dt))
        thrownSpeed-=V3(dot(d,car.right())*.30f,dot(d,car.forward())*.36f,dot(d,car.up())*.15f);
    if(len2(thrown)==0 && len2(thrownSpeed)==0)return {};
    const int n=std::max(1,int(std::ceil(dt*240)));
    const float h=dt/n;
    for(int i=0;i<n;i++){thrownSpeed+=(thrown*-150-thrownSpeed*13)*h;thrown+=thrownSpeed*h;}
    thrown={clamp(thrown.x,-.14f,.14f),clamp(thrown.y,-.12f,.21f),clamp(thrown.z,-.05f,.05f)};
    if(len(thrown)<.0004f && len(thrownSpeed)<.004f)thrown=thrownSpeed={};
    return thrown;
}
}
