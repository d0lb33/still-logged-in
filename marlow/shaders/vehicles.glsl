@include cabin_windows.glsl
@include local_rays.glsl
@include headlamps.glsl
@include bent_skin.glsl
@include bent.glsl
// Rigid parts share a palette. A complete car, cockpit included, costs two
// draws regardless of the number of moving parts and paint materials.
@vs car_body_vs
@include_block car_tags
layout(binding=0) uniform car_transform {
    vec4 eyeTime;
    vec4 camRight;
    vec4 camFront;
    vec4 camUp;
    vec4 plane;
    vec4 joints[69]; // 21 packed joints, driver's glass and window crank
};
layout(location=0) in vec3 position;
layout(location=1) in vec4 axisJoint;
layout(location=2) in vec2 texcoord;
layout(location=3) in vec4 tint;
layout(location=4) in vec4 finish;
layout(location=5) in vec4 tags;
layout(location=6) in vec2 lightCoord;
layout(location=7) in vec4 grain;
out vec2 atlasUV;
flat out vec3 fiber;
out vec4 projected;
out vec3 world;
out vec3 home;
out vec3 normal;
out vec2 uv;
out vec4 paint;
out vec4 surface;
flat out vec4 material;
out vec2 wear;
void main() {
    int i = int(127.0*axisJoint.w+0.5)*3;
    vec4 a=joints[i], b=joints[i+1], c=joints[i+2];
    vec4 p=vec4(position,1);
    world=vec3(dot(p,a),dot(p,b),dot(p,c));
    home=position;
    normal=vec3(dot(axisJoint.xyz,a.xyz),dot(axisJoint.xyz,b.xyz),dot(axisJoint.xyz,c.xyz));
    uv=texcoord;
    atlasUV=lightCoord;
    fiber=grain.xyz;
    paint=tint;
    surface=finish;
    material=tagsOf(tags);
    wear=tags.yw;
    vec3 rel=world-eyeTime.xyz;
    rel.z=(world.z-plane.x)*camUp.w+plane.x-eyeTime.z;
    float z=dot(rel,camFront.xyz);
    gl_Position=vec4(dot(rel,camRight.xyz)*camRight.w,dot(rel,camUp.xyz)*camFront.w,z-0.045,z);
    projected=gl_Position;
}
@end

@block car_light
layout(binding=1) uniform car_light {
    vec4 viewTime;
    vec4 colorBrake;
    vec4 lamp;           // running lights, turn signal, view, speed
    vec4 weather;        // stroke phase, player car, mirror sign, mirror height
    vec4 probes;         // local tracing, driver window opening, second probe weight, history orientation
    vec4 bulbs[4];       // local streetlights + lamp type
    vec4 glassX, glassY, glassZ;  // car axes and translation in w
    vec4 screenX, screenY, screenZ;
    vec4 blade[2];
    vec4 cabinState;         // dome, instruments, driver door angle, mirror orientation
    vec4 bounce[4];      // indirect streetlight entering each window
    vec4 headlamp[4];    // traffic beams facing the car; for the traffic, whose cabins nobody sits in, the driver's own
    vec4 glint[10];      // what burns brightest around: place and size
    vec4 glow[10];       // its colour, as the wet air shows it
    vec4 air[6];         // baked directional lighting at this car
    vec4 probeAt[2], probeLow[2], probeHigh[2];  // probeLow[0].w: light of its own inside; probeHigh[0].w: the passenger's door
};
layout(binding=0) uniform texture2DArray panoramas;
layout(binding=0) uniform sampler wrapped;

// Intersect the reflected ray with the authored probe volume before
// sampling its panorama. Nearby walls now move across the bonnet with
// the car while distant scenery stays anchored in the world.
vec3 boxSample(vec3 p,vec3 d,float lod,int k){
    vec3 inv=1./(d+sign(d)*.00001+.000001);
    vec3 hit=max((probeHigh[k].xyz+.05-p)*inv,(probeLow[k].xyz-.05-p)*inv);
    float t=max(.05,min(hit.x,min(hit.y,hit.z)));
    vec3 ray=normalize(p+d*t-probeAt[k].xyz);
    vec2 q=vec2(.5+atan(ray.x,ray.y)/6.283185,.5-asin(clamp(ray.z,-1.,1.))/3.141593);
    float edge=exp2(ceil(lod))/256.;     // the sampler repeats: not over the pole into the ground
    q.y=clamp(q.y,edge,1.-edge);
    return textureLod(sampler2DArray(panoramas,wrapped),vec3(q,probeAt[k].w),lod).rgb;
}
vec3 sceneAt(vec3 p,vec3 ray,float lod){
    vec3 c=boxSample(p,ray,lod,0);
    if(probes.z>.01)c=mix(c,boxSample(p,ray,lod,1),probes.z);
    return c;
}
vec3 lampColor(float kind) {
    return mix(vec3(1,.32,.03)*40.,vec3(1,.5,.17)*95.,kind);
}
float sat(float a) {return clamp(a,0.,1.);}
vec3 hash3(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yxz+33.33);
    return fract((q.xxy+q.yxx)*q.zyx);
}
@end

@block wet_glass
layout(binding=6) uniform texture2D waterSheet;
layout(binding=10) uniform texture2D waterSmaller;
// The water at a place on the sheets, at one of the sizes it is there in: src/glass.cpp.
vec4 waterAt(vec2 at,float level){
    if(level<.5)return textureLod(sampler2D(waterSheet,wrapped),at/vec2(3760.,1152.),0.);
    vec2 from=level<1.5?vec2(0.):vec2(1880.-3760.*exp2(1.-level),576.);
    return textureLod(sampler2D(waterSmaller,wrapped),(from+at*exp2(-level))/vec2(1880.,864.),0.);
}
vec4 waterAcross(vec2 at,float level){
    level=clamp(level,0.,4.);
    float low=floor(level);
    vec4 w=waterAt(at,low);
    return level>low?mix(w,waterAt(at,low+1.),level-low):w;
}
// The same millimetre projection as glass_water.hpp. On the A-pillars the
// front and side windows overlap in Y, so test the front's tapered edge.
int glassPlane(vec3 h) {
    if(h.y>1.1)return 1;
    float limit=.75-.40*(h.z-.94);
    if(h.y<-.20 && abs(h.x)<limit)return 0;
    return h.x>0.?2:3;
}
vec2 glassPosition(vec3 h,int k) {
    if(k==0)return vec2(740.+1000.*h.x,dot(h.yz,vec2(730.54,682.87))-120.);
    if(k==1)return vec2(720.-1000.*h.x,dot(h.yz,vec2(-648.45,761.26))+280.);
    return vec2(530.+1000.*h.y,936.*h.z-352.*abs(h.x)-580.);
}
vec2 glassOffset(int k) {
    return k==0?vec2(60,20):k==1?vec2(1680,60):vec2(k==2?10.:1610.,684.);
}
vec2 glassExtent(int k) {
    return k==0?vec2(1480,620):k==1?vec2(1440,540):vec2(1580,440);
}
vec4 glassAt(vec2 p,int k,float level) {
    return waterAcross(glassOffset(k)+clamp(p,vec2(1.),glassExtent(k)-1.),level);
}
float bladeGap(vec2 mm,int k){
    vec2 to=mm-blade[k].xy,ab=blade[k].zw-blade[k].xy;
    return length(to-ab*sat(dot(to,ab)/max(1.,dot(ab,ab))));
}
float cabinDrops(vec3 h,float farM) {
    int k=glassPlane(h);
    vec2 mm=glassPosition(h,k);
    float soft=3.+26.*farM;
    // Water leaves a dark centre and a bright rim under each refracted
    // streetlight on the dash. The blade casts its own soft shadow.
    vec2 up=vec2(0.,soft*.55);
    float level=log2(soft),a=glassAt(mm+up,k,level).a,b=glassAt(mm-up,k,level).a;
    float c=max(.10,1.-1.75*a+1.25*b);
    if(k==0){
        float gap=min(bladeGap(mm,0),bladeGap(mm,1));
        c*=mix(1.,smoothstep(0.,9.+soft,gap+2.),9./(9.+soft*.35));
    }
    // A lowered driver's pane lets light through without a rain shadow.
    return k==2 && h.y<.26 ? mix(c,1.,probes.y) : c;
}
@end

@block car_paint_fs_1
layout(binding=7) uniform texture2DArray cabins;
layout(binding=8) uniform texture2DArray trimNormals;
layout(binding=9) uniform texture2DArray rearStreet;
layout(binding=1) uniform sampler sheeted; // what lies on a shape once, without repeating
in vec2 atlasUV;
flat in vec3 fiber;
layout(binding=1) uniform texture2D coach;
layout(binding=2) uniform texture2D cockpit;
layout(binding=3) uniform texture2D traffic;
layout(binding=4) uniform texture2DArray upholstery;
in vec4 projected;
in vec3 world;
in vec3 home;
in vec3 normal;
in vec2 uv;
in vec4 paint;
in vec4 surface;
flat in vec4 material;
in vec2 wear;
out vec4 frag;
@end
@block car_shine
// Port of the native cabin lighting model. Cabin coordinates are metres:
// +X toward the driver, +Y toward the trunk, +Z toward the headliner.
vec3 localAxis(vec3 v) {
    return vec3(dot(v,glassX.xyz),dot(v,glassY.xyz),dot(v,glassZ.xyz));
}
vec3 ambientAt(vec3 n) {
    vec3 k=n*n;
    return k.x*(n.x>0.?air[0].rgb:air[1].rgb)+k.y*(n.y>0.?air[2].rgb:air[3].rgb)
          +k.z*(n.z>0.?air[4].rgb:air[5].rgb);
}
// The street in something that is not smooth: a level is softened for each roughness.
vec3 softly(vec3 p,vec3 ray,float rough){
    return sceneAt(p,ray,sqrt(sat(rough))*5.);
}
vec3 bend(vec3 n,vec2 slope) {
    vec3 a=cross(dFdy(world),n),b=cross(n,dFdx(world));
    vec2 dx=dFdx(uv),dy=dFdy(uv);
#if SOKOL_GLSL
    dy=-dy;dx=-dx; // rows are counted from below
#endif
    vec3 x=a*dx.x+b*dy.x,y=a*dx.y+b*dy.y;
    float k=inversesqrt(max(max(dot(x,x),dot(y,y)),1e-20));
    return normalize((x*slope.x-y*slope.y)*k+n*sqrt(max(.05,1.-dot(slope,slope))));
}
vec3 envelope(vec3 f,float r,float nv){
    vec4 v=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);
    float a=min(v.x*v.x,exp2(-9.28*nv))*v.x+v.y;
    return max(vec3(0.),f*(v.z-1.04*a)+v.w+1.04*a);
}
float ggx(float nh,float nv,float nl,float rough){
    float a=max(rough*rough,.004),a2=a*a;
    float d=nh*nh*(a2-1.)+1.,k=a*.5;
    return a2*.07957747/(d*d*(nv*(1.-k)+k)*(nl*(1.-k)+k));
}
@end
@block car_beams
vec4 throughPane(vec3 p,vec3 dir,float blur){
    return throughPane(p,dir,blur,vec2(cabinState.z,probeHigh[0].w));
}
float seatShadow(vec3 p,vec3 d,vec3 c,vec3 h){
    vec3 q=p-c;
    if(all(lessThan(abs(q),h+.05)))return 1.;
    vec3 e=abs(q+d*max(0.,dot(-q,d)))-h;
    return smoothstep(-.03,.05,max(e.x,max(e.y,e.z)));
}
float transmission(vec3 p,vec3 d){
    vec4 pane=throughPane(p,d,.012);
    if(pane.w<.002)return 0.;
    float s=pane.w;
    for(int i=0;i<2;i++){
        float x=i==0?.37:-.37;
        s*=seatShadow(p,d,vec3(x,.5,.70),vec3(.2,.07,.27));
        s*=seatShadow(p,d,vec3(x,.585,1.085),vec3(.11,.04,.07));
    }
    return s<.002?0.:s*cabinDrops(pane.xyz,length(pane.xyz-p));
}
@end
@block car_paint_fs_2
vec2 mirrorHash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.xx+q.yz)*q.zy);
}
float mirrorNoise(vec2 p){
    vec2 i=floor(p),f=p-i;
    f=f*f*(3.-2.*f);
    return mix(mix(mirrorHash(i).x,mirrorHash(i+vec2(1,0)).x,f.x),mix(mirrorHash(i+vec2(0,1)).x,mirrorHash(i+1.).x,f.x),f.y);
}
// One of the sizes in which a mirror's picture lies on its slice (src/renderer.cpp).
vec3 behindAt(vec2 a,float glass,float level){
    vec2 size=vec2(640,224)*exp2(-level);
    vec2 at=level<.5?vec2(0):level<1.5?vec2(640,0):vec2(960.-640.*exp2(1.-level),112);
    if(cabinState.w<0.)a.y=1.-a.y;
    return textureLod(sampler2DArray(rearStreet,wrapped),vec3((at+clamp(a*size,vec2(.5),size-.5))/vec2(960,224),glass),0.).rgb;
}
// What the three looking glasses show: Engine/Cabin.metal, looking().
vec3 mirrorGlass(vec3 v,vec3 n,float dist){
    if(cabinState.w==0.)return sceneAt(world,reflect(-v,n),.6+dist*.02)*.8;
    if(cabinState.w>1.5)return vec3(.0039,.0039,.0078);   // a mirror in a mirror
    vec2 a=vec2(uv.x,1.-uv.y);
    float glass=0.;
    if(a.y<.5)a.y*=2.;
    else{glass=a.x<.5?1.:2.;a=vec2(fract(a.x*2.),a.y*2.-1.);}
    float edge=min(min(a.x,1.-a.x)*(glass==0.?3.9:1.75),min(a.y,1.-a.y)),veil=0.;
    vec2 push=vec2(0.);
    if(glass>0.)for(int i=0;i<2;i++){                       // the ones outside have rain on them
        vec2 z=a*vec2(1.75,1.)*(i==0?17.:34.),slot=floor(z),h=mirrorHash(slot+float(i)*31.+glass*7.);
        if(h.x>(i==0?.22:.40))continue;
        vec2 d=(z-slot-.5-.3*(mirrorHash(slot+5.)-.5))/(.18+.26*h.y);
        float r2=dot(d,d);
        if(r2<1.){push=-d*.22;veil=.35*r2;}
    }
    float smear=mirrorNoise(a*vec2(9,5)+glass*5.)*.6+.4*mirrorNoise(a*vec2(31,17));
    vec2 q=clamp(a+push,0.,1.),grow=vec2(640,224);
    float level=clamp(.5*log2(max(dot(dFdx(q)*grow,dFdx(q)*grow),dot(dFdy(q)*grow,dFdy(q)*grow))+1e-8),0.,5.),low=floor(level);
    q.y=1.-q.y;
    vec3 c=behindAt(q,glass,low);
    if(level>low)c=mix(c,behindAt(q,glass,low+1.),level-low);
    c=mix(c*.8,behindAt(vec2(.5),glass,5.),.05+.10*smear)*(1.-veil);
    return c*mix(.25,1.,smoothstep(0.,.035,edge));
}

// own: its colour before any wear, for what shines. worn: 1 where nothing is.
vec3 cabin(vec3 v,vec3 ng,vec3 n,vec3 own,float worn,float metal,float rough,float coat){
    vec3 base=own*worn;
    const vec3 dome=vec3(10.,6.2,3.);
    const vec3 dial=vec3(1.,.66,.34);
    vec3 p=localAxis(world-vec3(glassX.w,glassY.w,glassZ.w));
    vec3 cn=localAxis(n),cg=localAxis(ng);
    vec3 a=texture(sampler2DArray(cabins,sheeted),vec3(atlasUV,0.)).rgb;
    vec3 b=texture(sampler2DArray(cabins,sheeted),vec3(atlasUV,1.)).rgb;
    vec4 sees=vec4(a,b.x);
    vec3 e=dome*cabinState.x*b.y+dial*cabinState.y*b.z*7.;
    e*=1.+.5*(cn.z-cg.z);
    // Each channel was baked separately, including interreflection.
    vec3 soft=sees.x*bounce[0].rgb+sees.y*bounce[1].rgb+sees.z*bounce[2].rgb+sees.w*bounce[3].rgb;
    // In the dark the eye loses some of the colour, and gets used to the rest.
    soft=mix(vec3(dot(soft,vec3(.30,.59,.11))),soft,.72)*11.;
    soft*=1.+.4*(1.-smoothstep(.72,.98,p.z))*max(smoothstep(.58,.68,abs(p.x)),1.-smoothstep(-.25,-.05,p.y));
    float sum=dot(sees,vec4(1.));
    vec3 way=vec3(sees.y-sees.z,sees.w-sees.x,.35*sum)/max(sum,.0001);
    e+=soft*max(.25,1.+.9*dot(cn-cg,way));

    vec3 f0=mix(vec3(.04),base,metal),spec=vec3(0.);
    float nv=sat(abs(dot(n,v)))+.0001;
    for(int i=0;i<8;i++){
        vec4 lampAt=i<4?bulbs[i&3]:headlamp[i&3];
        if(i>=4 && lampAt.w<=0.)continue;
        vec3 l=lampAt.xyz-world;
        float r2=max(.01,dot(l,l));
        if(r2>900.)continue;
        l*=inversesqrt(r2);
        float nl=dot(n,l);
        if(nl<.01)continue;
        float pass=transmission(p,localAxis(l));
        if(pass<.003)continue;
        vec3 source=i<4?lampColor(lampAt.w):vec3(1.,.86,.66)*lampAt.w;
        vec3 energy=source*(1.-smoothstep(500.,900.,r2))/(r2+1.)*pass*nl;
        e+=energy*.55;
        vec3 h=normalize(l+v);
        float fr=pow(1.-sat(dot(h,v)),5.);
        spec+=energy*mix(f0,vec3(1.),fr)*ggx(sat(dot(n,h)),nv,nl,max(rough,.12));
    }
    vec3 c=base*(1.-metal)*e+spec;
    vec3 dim=e*.1+dome*cabinState.x*.006;
    vec3 d=reflect(-v,n);
    float aperture=throughPane(p,localAxis(d),.02+rough*.30).w;
    vec3 seen=dim;
    if(aperture>.01)seen=mix(dim,softly(world,d,max(rough,.18)),aperture*(.85-.35*rough));
    // Without this sheen the top of the dash and the wheel's rim are black by night.
    c+=seen*envelope(f0,rough,nv)*sat(3.*sum+.25+cabinState.x);
    if(coat>.05){
        vec3 g=reflect(-v,ng);
        float fr=(.045+.955*pow(1.-sat(dot(ng,v)),5.))*coat;
        float visible=throughPane(p,localAxis(g),.02).w;
        c=mix(c,visible>.01?mix(dim,softly(world,g,.05),visible*.85):dim,fr);
    }
    if(material.w==3.)c+=dome*cabinState.x*(.42+.40*pow(sat(1.-length((p.xy-vec2(-.012,.22))*vec2(16.,30.))),2.))*worn;
    if(material.y==1.)c+=own*paint.w*vec3(.50,.41,.29)*cabinState.y;
    if(material.y==3. && lamp.y!=0.)c+=own*paint.w;
    return c;
}

// Small beads cling to lacquer. Larger drops slip down vertical panels
// in uneven runs, leaving trails. Airflow pushes them back over the roof.
float lacquer(vec2 q,float px,float flow,out vec2 tilt){
    tilt=vec2(0.);
    float wet=0.;
    for(int i=0;i<2;i++){
        float size=i==0?62.:145.;
        float visible=1.-smoothstep(.35,.75,px*size);
        if(visible<=0.)continue;
        vec2 g=q*size;
        vec3 h=hash3(floor(g)+float(i)*91.);
        if(h.x>(i==0?.55:.70))continue;
        float rad=i==0?.10+.20*h.y*h.y:.12+.16*h.y;
        vec2 d=(fract(g)-.5-.44*(hash3(floor(g)+7.+float(i)*13.).xy-.5))/rad;
        d.x*=1.+.25*(h.z-.5);
        float r=length(d),aa=max(px*size/rad,.08);
        float k=(1.-smoothstep(1.-aa*.5,1.+aa*.5,r))*visible;
        tilt=mix(tilt,d*(.30+.45*r*r),k);
        wet=max(wet,k);
    }
    if(flow>0. && px<.009){
        float lane=floor(q.x/.04);
        vec3 h=hash3(vec2(lane,17.)),h2=hash3(vec2(lane,43.));
        float pace=(.05+.22*h.x)*flow, span=1.3+h2.x, trip=viewTime.w*pace/span+h.y;
        vec3 place=hash3(vec2(lane,mod(floor(trip),512.)+3.));
        float f=fract(trip),y=(1.-f-.02*sin(f*40.+place.y*6.))*span+h2.y-.8;
        float centre=(lane+.3+.4*place.x)*.04+.0025*sin(q.y*31.+place.y*6.28)+.0012*sin(q.y*83.+place.x*6.28);
        float up=q.y-y, visible=(1.-smoothstep(.003,.009,px))*step(place.y,.7);
        vec2 d=vec2(q.x-centre,up<0.?up:up*.45)/(.0022+.0014*h2.x);
        float r=length(d),k=(1.-smoothstep(.85,1.15,r))*visible;
        float w=(q.x-centre)/.0014;
        float trail=up>0.?(1.-smoothstep(.6,1.4,abs(w)))*exp(-up*7.)*visible:0.;
        tilt=mix(tilt,vec2(w*.25,0.),trail*.8);
        tilt=mix(tilt,d*(.3+.45*r*r),k);
        wet=max(wet,max(k,trail*.7));
    }
    return wet;
}
void main(){
#ifdef CUT
    if(weather.z<0. && world.z<weather.w+.004)discard;
#endif
    vec4 map=vec4(1.),shape=vec4(.5);
    if(material.z==1.)map=texture(sampler2D(coach,wrapped),uv);
    if(material.z==2.)map=texture(sampler2D(cockpit,wrapped),uv);
    if(material.z==3.)map=texture(sampler2D(traffic,wrapped),uv);
    if(material.z>3.){
        map=texture(sampler2DArray(upholstery,wrapped),vec3(uv,material.z-4.));
        shape=texture(sampler2DArray(trimNormals,wrapped),vec3(uv,material.z-4.));
    }
#ifdef CUT
    if(map.a<.45) discard;
#endif
    vec3 v=viewTime.xyz-world;
    float dist=length(v);
    v/=max(.001,dist);
    vec3 ng=normalize(normal+vec3(.00001));
#ifdef BENT
    ng=bentNormal(home,ng);
#endif
    if(dot(ng,v)<-.02)ng=-ng;
    if(material.x==4.){
        frag=vec4(mirrorGlass(v,ng,dist),1.);
        return;
    }
    // How worn it is and, in the car everybody looks at, the shade at this very spot rather than between corners.
    vec3 age=weather.y>.5?vec3(texture(sampler2DArray(cabins,sheeted),vec3(atlasUV,2.)).rg,texture(sampler2DArray(cabins,sheeted),vec3(atlasUV,3.)).g):vec3(wear,surface.w);
    vec3 base=(material.x==1. && colorBrake.r>=0.?colorBrake.rgb:paint.rgb*map.rgb)*age.x*2.;
    vec3 n=ng;
    if(fiber.z>0.)n=bend(ng,(shape.rg*2.-1.)*fiber.z*2.);
    float rough=clamp(mix(fiber.x,fiber.y,shape.z)+age.y-.5,.04,1.);
    vec3 dn=fwidth(n);
    rough=sqrt(min(1.,rough*rough+min(.18,.4*dot(dn,dn))));
    float metal=surface.y,coat=surface.z,ao=age.z;
    if(material.w>.5 && weather.y>.5){
        frag=vec4(cabin(v,ng,n,paint.rgb*map.rgb,age.x*2.,metal,rough,coat),1.);
        return;
    }
#ifdef BENT
    if(hurtKind.x>.5)metal*=shape.a;
    if(coat>.9 && material.x!=1. && lensGone(home))discard;
    if(dot(made,made)>.2){
        int leaf=leafOf(home);
        vec4 hurt=textureLod(sampler2DArray(skinHurt,leafed),vec3(leafAt(leaf,home),float(leaf)),0.);
        ao*=1.-.58*hurt.w; // the bottom of a fold sees little of the street
        if(material.x==1.){
            vec2 gone=paintGone(home,leaf,hurt);
            base=mix(base,vec3(.105,.088,.078),gone.x);
            base=mix(base,vec3(.30,.295,.29),gone.y);
            metal=mix(metal,.85,gone.y);
            rough=mix(rough,.62,max(gone.x,gone.y*.5));
            coat*=1.-gone.x;
        }else rough=min(1.,rough+.25*sat(hurt.z+hurt.y*.4));
    }
#endif
    float nv=sat(abs(dot(n,v)))+.0001;
    vec3 f0=mix(vec3(.04),base,metal);
    float openLight=sat(ao*1.6);
    vec3 color=base*(1.-metal)*(ambientAt(n)+probeLow[0].w*vec3(1.,.75,.45))*ao; // lamps inside: a bus, a dashboard
    color+=softly(world,reflect(-v,n),rough)*envelope(f0,rough,nv)*openLight;
    vec3 nc=ng;
    if(coat>.01){
        float close=sat(1.6-dist*.16);
        if(close>0. && weather.z>0.){
            vec3 face=abs(normalize(cross(dFdx(home),dFdy(home))));
            bool top=face.z>.6;
            vec2 q=top?home.xy:(face.x>face.y?home.yz:home.xz);
            if(top)q.y=-q.y;
            vec2 tilt;
            float wet=lacquer(q,length(fwidth(home))*.55,top?smoothstep(12.,26.,abs(lamp.w)):1.,tilt)*close;
            if(top)tilt.y=-tilt.y;
            vec3 local=top?vec3(tilt,0.):(face.x>face.y?vec3(0.,tilt):vec3(tilt.x,0.,tilt.y));
            nc=normalize(ng+(glassX.xyz*local.x+glassY.xyz*local.y+glassZ.xyz*local.z)*wet);
        }
        float fr=(.045+.955*pow(1.-sat(abs(dot(nc,v))),5.))*coat;
        vec3 enamel=softly(world,reflect(-v,nc),.03);
        color=mix(color,enamel*openLight,fr);
    }
    for(int i=0;i<4;i++){
        vec3 l=bulbs[i].xyz-world;
        float r2=max(.01,dot(l,l));
        if(r2>900.) continue;
        l*=inversesqrt(r2);
        vec3 h=normalize(l+v);
        float nl=sat(dot(n,l)),cl=sat(dot(nc,l)),fr=pow(1.-sat(dot(h,v)),5.);
        vec3 e=lampColor(bulbs[i].w)*(1.-smoothstep(500.,900.,r2))/(1.+r2)*openLight;
        color+=e*nl*mix(f0,vec3(1.),fr)*ggx(sat(dot(n,h)),nv,nl+.001,max(rough,.12))*1.5708;
        if(coat>.01)color+=e*cl*coat*(.04+.96*fr)*min(ggx(sat(dot(nc,h)),nv,cl+.001,.09),60.)*1.5708;
    }
    if(weather.y<.5 && headlamp[0].w>0.){ // the driver's own headlamps
        vec3 l=normalize(headlamp[0].xyz-world);
        float nl=dot(n,l),power=nl>0.?beamThrough(world+ng*.03,headlamp[0],headlamp[1].xyz,headlamp[2].xy):0.;
        if(power>0.){
            vec3 h=normalize(v+l);
            color+=TORCH*power*nl*(base*(1.-metal)+(f0+coat*.05)*ggx(sat(dot(n,h)),nv,nl+.001,max(rough,.1))*3.1416);
        }
    }
    if(paint.w>0.){
        float intensity=lamp.x;
        if(material.y==2.) intensity=colorBrake.a;
        // The traffic says when its indicators shine. The bar on a police
        // car's roof has the same lenses and stays dark.
        if(material.y==3.) intensity=home.z<1.42 && (lamp.y>1.5 || lamp.y*home.x<0.)?1.:0.;
#ifdef BENT
        if(hurtKind.x>.5)intensity=1.;
        intensity*=lampLeft(int(material.y),home);
#endif
        color+=base*paint.w*(.002+intensity);
    }
    frag=vec4(mix(vec3(.010,.017,.024),color,exp(-dist*.0045)),1.);
}
@end
@fs car_paint_fs
@include_block local_rays
@include_block headlamps
@include_block car_light
@include_block wet_glass
@include_block car_paint_fs_1
@include_block car_shine
@include_block cabin_windows
@include_block car_beams
@include_block car_paint_fs_2
@end
// A shader that may discard cannot be sorted behind what hides it, so only what
// has holes is drawn with this one.
@fs car_paint_cut_fs
#define CUT 1
@include_block local_rays
@include_block headlamps
@include_block car_light
@include_block wet_glass
@include_block car_paint_fs_1
@include_block car_shine
@include_block cabin_windows
@include_block car_beams
@include_block car_paint_fs_2
@end

// And what has been in a crash.
@fs car_paint_bent_fs
#define CUT 1
#define BENT 1
@include_block local_rays
@include_block headlamps
@include_block car_light
@include_block wet_glass
@include_block car_paint_fs_1
@include_block car_shine
@include_block cabin_windows
@include_block car_beams
@include_block bent_harm
@include_block bent_paint
@include_block car_paint_fs_2
@end

@block car_windows_1
@include_block car_light
@include_block wet_glass
layout(binding=5) uniform texture2D lastScene;
layout(binding=11) uniform texture2D grime;
layout(binding=12) uniform texture2D broadScene;
in vec2 atlasUV;
flat in vec3 fiber;
in vec4 projected;
in vec3 world;
in vec3 home;
in vec3 normal;
in vec2 uv;
in vec4 paint;
in vec4 surface;
flat in vec4 material;
in vec2 wear;
out vec4 frag;
@end

@block car_windows_2
// Fold refraction back onto the previous resolved scene. Outside the image
// and after a camera cut, use the reflection probes rather than edge streaks.
vec2 projectGlass(vec3 d) {
    float z=max(.001,dot(d,screenZ.xyz));
    return .5+.5*vec2(dot(d,screenX.xyz)*screenX.w,dot(d,screenY.xyz)*screenZ.w*probes.w)/z;
}
vec3 roadAt(vec2 coord) {
    vec3 col=textureLod(sampler2D(lastScene,wrapped),clamp(coord,.002,.998),0.).rgb;
    return min(col,vec3(24.));
}
vec3 refractStreet(vec3 d) {
    if(probes.w==0.)return sceneAt(world,d,1.12)*.8;
    vec2 coord=projectGlass(d);
    vec2 edge=smoothstep(vec2(0.),vec2(.08),min(coord,1.-coord));
    float k=edge.x*edge.y*step(.05,dot(d,screenZ.xyz));
    vec3 color=roadAt(coord);
    if(k<1.)color=mix(sceneAt(world,d,1.12)*.8,color,k);
    return color;
}
void main(){
    if(weather.z<0.0 && world.z<weather.w+.004)discard;
#ifdef BENT
    if(lensGone(home))discard;
#endif
    vec3 n=normalize(normal+vec3(.00001));
    vec3 v=viewTime.xyz-world;
    float dist=length(v);
    v/=max(.001,dist);
    if(dot(n,v)<0.)n=-n;
    bool mine=weather.y>.5, seated=mine && lamp.z==1.;
    bool glass=material.x==2.;
    float nv=sat(dot(n,v)),fr=.04+.96*pow(1.-nv,5.);
    float alpha=(glass?(mine?.117:.279):.045)+fr*.6; // (1-green)*.9 of each glass: hers is the clearest
    vec3 color=sceneAt(world,reflect(-v,n),.87)*fr*1.4*sat(surface.w*1.8); // a pane deep in its frame sees less of the street
    // Our own car from outside, with somebody in it: the panes give back less, and one sees who sits there.
    float seen=mine && !seated && glass && dist>1.8?smoothstep(.06,.12,probeLow[0].w):0.;
    color*=1.-.6*seen;
    int k=glassPlane(home);
    vec2 mm=glassPosition(home,k);
    vec3 x=k==0?glassX.xyz:k==1?-glassX.xyz:glassY.xyz;
    vec3 y=k==0?glassY.xyz*.73054+glassZ.xyz*.68287:
           k==1?-glassY.xyz*.64845+glassZ.xyz*.76126:
           glassZ.xyz*.936+glassX.xyz*(k==2?-.352:.352);
    if(!mine){ // somebody else's pane: along its own plane, whichever that is
        vec3 face=normalize(cross(dFdx(home),dFdy(home))+vec3(0.,0.,1e-9)),up=abs(face.z)>.8?vec3(0.,1.,0.):vec3(0.,0.,1.);
        vec3 ly=normalize(up-face*dot(up,face)),lx=cross(ly,face);
        mm=vec2(dot(home,lx),dot(home,ly))*1000.;
        x=glassX.xyz*lx.x+glassY.xyz*lx.y+glassZ.xyz*lx.z;
        y=glassX.xyz*ly.x+glassY.xyz*ly.y+glassZ.xyz*ly.z;
    }
    float cover=0.,film=0.;
    vec2 slope=vec2(0.);
    if(glass && weather.z>0. && dist<30.){
        vec4 w;
        if(mine){
            // The eye looks at the road: a little soft.
            float px=max(length(dFdx(home)),length(dFdy(home)))*1000.;
            w=glassAt(mm,k,log2(max(px,.001))+.85);
        }else{
            // All of them have the one endless pane, 600 mm of it on 512 texels.
            vec2 at=mm/600.,a=dFdx(mm)*.8533,b=dFdy(mm)*.8533;
            float la=length(a),lb=length(b);
            vec2 far=la>lb?a:b;
            float most=max(la,lb),least=max(min(la,lb),most*.125),level=log2(max(least,.001));
            w=vec4(0.);
            // Seen aslant a pixel is long: several looks along it.
            int looks=int(clamp(ceil(most/least-.25),1.,4.));
            level=max(level,log2(max(most/float(looks),.001)));
            for(int i=0;i<looks;i++){
                vec2 q=at+far*((float(i)+.5)/float(looks)-.5)/512.;
                w+=waterAcross(vec2(3224.,16.)+fract(q)*512.,level);
            }
            w/=float(looks);
        }
        cover=w.a*(1.-.45*seen);
        film=w.b*(1.-cover);
        slope=(2.*w.rg-w.aa)/max(.06,w.a);
    }
    vec3 bend=x*slope.x+y*slope.y;
    if(cover>.012){
        // Focus stays on the street. Integrate a small cone of rays around
        // the lens bend, reducing tiny hot pixels from the previous frame.
        float edge=sat(dot(slope,slope));
        vec3 ray=normalize(-v-bend*.85);
        float turned=max(length(dFdx(ray)),length(dFdy(ray)));
        vec3 through=refractStreet(ray);
        if(seated && probes.w!=0.){
            vec2 middle=projectGlass(ray),radius=min(vec2(screenX.w,screenZ.w)*turned*.25+.002,.04);
            vec2 a=radius*vec2(.98,.2),b=radius*vec2(-.2,.98);
            vec2 safe=smoothstep(vec2(.01),vec2(.07),min(middle,1.-middle));
            vec3 neighborhood=.25*(roadAt(middle+a)+roadAt(middle-a)+roadAt(middle+b)+roadAt(middle-b));
            through=mix(through,neighborhood,.80*safe.x*safe.y);
        }
        // Every lamp about is a point of light in every drop.
        float sharp=max(.028,turned*.8);
        for(int i=0;i<10;i++){
            vec3 l=glint[i].xyz-world;
            float len=length(l),a=length(cross(l/len,ray));
            if(glint[i].w>0. && dot(l,ray)>0. && a<sharp*2.)
                through+=glow[i].rgb*7.*exp(-len*.012-2.*a*a/(sharp*sharp))*min(1.,.045/sharp);
        }
        color=color*(1.-.7*cover)+through*cover*(.80-.35*edge);
        alpha=mix(alpha,1.,cover*.93);
        if(seated){
            // The upper part of each run catches diffuse incident light
            // from its own opening, including red signage and passing cars.
            vec3 light=bounce[k==0?0:k==1?3:k-1].rgb;
            float ridge=smoothstep(.04,.47,-slope.y)*smoothstep(.02,.27,edge);
            color+=light/(1.+4.*light)*(.115*cover*ridge);
        }else if(dot(mine?cross(x,y)*(k==3?-1.:1.):dist>1.8?n:-n,v)>0.){
            // From the street: its round face throws back the sky and the lamps.
            vec3 h=normalize(n+bend*1.1);
            float shine=.03+.97*pow(1.-sat(dot(h,v)),5.);
            vec3 mirror=reflect(-v,h),back=sceneAt(world,mirror,1.41)*1.5;
            float wide=max(.05,2.*max(length(dFdx(h)),length(dFdy(h))));
            for(int i=0;i<10;i++){
                vec3 l=glint[i].xyz-world;
                float len=length(l),a=length(cross(l/len,mirror));
                if(glint[i].w>0. && dot(l,mirror)>0.)
                    back+=glow[i].rgb*26.*exp(-len*.012-2.*a*a/(wide*wide))*min(1.,.09/wide);
            }
            color+=back*(shine*cover);
        }
    }
    if(seated && glass){
        vec2 extent=glassExtent(k),e=min(mm,extent-mm);
        float border=min(e.x*(k==0?.55:1.),k==0?extent.y-mm.y:e.y);
        border+=26.*sin(mm.x*.021+1.3*sin(mm.y*.017))*sin(mm.y*.026+.7);
        float mist=.45*(1.-smoothstep(0.,105.,border));
        if(film>.02 && k==0 && probes.w!=0.) { // it is grooved: lamps smear along the blade
            float a=bladeGap(mm,0),b=bladeGap(mm,1);
            vec2 along=normalize(mm-(a<b?blade[0].xy:blade[1].xy)+vec2(.001));
            vec3 way=-x*along.y+y*along.x;
            vec3 smear=vec3(0.);
            float all=0.;
            for(int i=-3;i<=3;i++){
                float s=float(i)*.024,e=exp(-s*s*330.);
                smear+=e*roadAt(projectGlass(normalize(-v+way*s)));all+=e;
            }
            // A little unblurred room around the rubber prevents doubling it.
            float strength=film*.62*smoothstep(12.,26.,min(a,b));
            color=mix(color,smear/all*1.06,strength);
            alpha=mix(alpha,1.,strength);
        }
        // All the light of the street hangs in the dirt, and in the breath where the heater does not reach.
        vec3 haze=probes.w!=0.?textureLod(sampler2D(broadScene,wrapped),clamp(projectGlass(-v),.002,.998),0.).rgb:sceneAt(world,-v,5.)*.3;
        vec2 dirt=texture(sampler2D(grime,wrapped),mm*vec2(.001,-.002)).rg;
        color+=haze*(dirt.r*.05+dirt.g*.07);
        color=mix(color,color*.6+haze*.75+vec3(.0012,.0014,.0017),mist*.55);
        alpha+=mist*.42*(1.-alpha);
    }
#ifdef BENT
    broken(home,v,color,alpha);
#endif
    frag=vec4(color,sat(alpha));
}
@end
@fs car_windows_fs
@include_block car_windows_1
@include_block car_windows_2
@end
@fs car_windows_bent_fs
#define BENT 1
@include_block car_windows_1
@include_block bent_harm
@include_block bent_glass
@include_block car_windows_2
@end

// Whoever sits beside the driver: the native cabin shader's figure in a seat. He
// has no painted light, so what each window sends to him is worked out on the spot.
@vs car_rider_vs
layout(binding=0) uniform rider_pose {
    vec4 eyeTime;
    vec4 camRight;
    vec4 camFront;
    vec4 camUp;
    vec4 seatX,seatY,seatZ; // the car
    vec4 posture;           // breath, sway to his left and backward, shiver
    vec4 plane;
};
layout(location=0) in vec3 position;
layout(location=1) in vec3 axis;
layout(location=2) in vec2 texcoord;
layout(location=3) in vec2 lightCoord;
out vec3 world;
out vec3 normal;
out vec2 uv;
out vec2 atlasUV;
void main(){
    vec3 p=position,chest=(p-vec3(-.36,.33,.88))/vec3(.2,.2,.17);
    // The belt's upper end stays in its guide.
    float up=smoothstep(.58,1.04,p.z)*smoothstep(.02,.24,distance(p,vec3(-.654,.285,1.207)));
    float b=exp(-dot(chest,chest))*(1.-smoothstep(.27,.43,p.y));
    p+=vec3((posture.y+posture.w)*up,posture.z*up-.0055*posture.x*b,posture.x*(.002*up+.0022*b));
    world=vec3(dot(p,seatX.xyz)+seatX.w,dot(p,seatY.xyz)+seatY.w,dot(p,seatZ.xyz)+seatZ.w);
    normal=vec3(dot(axis,seatX.xyz),dot(axis,seatY.xyz),dot(axis,seatZ.xyz));
    uv=texcoord;atlasUV=lightCoord;
    vec3 rel=world-eyeTime.xyz;
    rel.z=(world.z-plane.x)*camUp.w+plane.x-eyeTime.z;
    float z=dot(rel,camFront.xyz);
    gl_Position=vec4(dot(rel,camRight.xyz)*camRight.w,dot(rel,camUp.xyz)*camFront.w,z-0.045,z);
}
@end
@fs car_rider_fs
@include_block car_light
@include_block wet_glass
layout(binding=1) uniform texture2D wornColor;
layout(binding=2) uniform texture2D wornShape;
layout(binding=3) uniform texture2D wornFolds;
layout(binding=1) uniform sampler sheeted;
in vec3 world;
in vec3 normal;
in vec2 uv;
in vec2 atlasUV;
out vec4 frag;
layout(binding=2) uniform rider_look { vec4 wornKind; }; // 1: some of it is metal
@include_block car_shine
@include_block cabin_windows
@include_block car_beams
void main(){
    vec4 tex=texture(sampler2D(wornColor,wrapped),uv),s=texture(sampler2D(wornShape,wrapped),uv);
    float deep=sat(texture(sampler2D(wornFolds,sheeted),atlasUV).g*1.15); // how far down in a fold of their clothes
    vec3 v=normalize(viewTime.xyz-world),ng=normalize(normal);
    if(dot(ng,v)<-.02)ng=-ng;
    vec3 n=bend(ng,s.rg*2.-1.),dn=fwidth(n);
    if(tex.a<.5)discard;
    vec3 base=tex.rgb;
    float metal=wornKind.x*s.a,rough=clamp(s.b,.05,1.);
    rough=sqrt(min(1.,rough*rough+min(.18,.4*dot(dn,dn))));
    const vec3 dome=vec3(10.,6.2,3.),dial=vec3(1.,.66,.34);
    vec3 p=localAxis(world-vec3(glassX.w,glassY.w,glassZ.w)),cn=normalize(localAxis(n));
    float nv=sat(abs(dot(n,v)))+.0001;
    // The four openings, by how much of each this spot sees.
    vec4 sees;
    for(int i=0;i<4;i++){
        vec3 d=(i==0?vec3(0.,-.45,1.14):i==1?vec3(.71,.05,1.13):i==2?vec3(-.71,.05,1.13):vec3(0.,1.36,1.15))-p;
        float r2=dot(d,d);
        sees[i]=(i==0?.62:i==3?.42:.36)*sat(dot(cn,d)*inversesqrt(r2)*.7+.3)/(3.14*(r2+.22));
    }
    sees*=deep;
    // The lamp in the roof, the dials, and what the dash throws on his front.
    vec3 a=vec3(0.,.22,1.355)-p,b=vec3(.33,-.43,.90)-p,c=vec3(-.02,-.44,.83)-p,to=vec3(-.02,-.44,.86)-p;
    float ra=dot(a,a),rb=dot(b,b),rc=dot(c,c),rt=dot(to,to);
    a*=inversesqrt(ra);b*=inversesqrt(rb);c*=inversesqrt(rc);
    vec3 e=dome*cabinState.x*(.115*sat(dot(cn,a)*.85+.15)*sat(a.z)/(ra+.05)+.055*(.6-.4*cn.z));
    e+=dial*cabinState.y*(.0042*sat(dot(cn,b)*.8+.2)*sat(-b.y)/(rb+.03)+.0014*sat(dot(cn,c)*.8+.2)*sat(-c.y)/(rc+.03));
    e+=dial*cabinState.y*.22*sat(dot(cn,to)*inversesqrt(rt)*.65+.35)/(rt+.10);
    e*=deep;
    vec3 soft=bounce[0].rgb*sees.x+bounce[1].rgb*sees.y+bounce[2].rgb*sees.z+bounce[3].rgb*sees.w;
    soft=mix(vec3(dot(soft,vec3(.30,.59,.11))),soft,.72)*11.; // as cabin() has it
    soft*=1.+.4*(1.-smoothstep(.72,.98,p.z))*max(smoothstep(.58,.68,abs(p.x)),1.-smoothstep(-.25,-.05,p.y));
    e+=soft;
    vec3 f0=mix(vec3(.04),base,metal),spec=vec3(0.);
    for(int i=0;i<8;i++){
        vec4 lampAt=i<4?bulbs[i&3]:headlamp[i&3];
        if(i>=4 && lampAt.w<=0.)continue;
        vec3 l=lampAt.xyz-world;
        float r2=max(.01,dot(l,l));
        if(r2>900.)continue;
        l*=inversesqrt(r2);
        float nl=dot(n,l);
        if(nl<.01)continue;
        float pass=transmission(p,localAxis(l));
        if(pass<.003)continue;
        vec3 source=i<4?lampColor(lampAt.w):vec3(1.,.86,.66)*lampAt.w,h=normalize(l+v);
        vec3 energy=source*(1.-smoothstep(500.,900.,r2))/(r2+1.)*pass*nl;
        e+=energy*.55;
        spec+=energy*mix(f0,vec3(1.),pow(1.-sat(dot(h,v)),5.))*ggx(sat(dot(n,h)),nv,nl,max(rough,.12));
    }
    vec3 seen=e*.1+dome*cabinState.x*.006,d=reflect(-v,n);
    float aperture=throughPane(p,localAxis(d),.02+rough*.30).w;
    if(aperture>.01)seen=mix(seen,softly(world,d,max(rough,.18)),aperture*(.85-.35*rough));
    frag=vec4(base*(1.-metal)*e+spec+seen*envelope(f0,rough,nv)*.8*sat(deep*1.6),1.);
}
@end
@program auto_rider car_rider_vs car_rider_fs

@program auto_paint car_body_vs car_paint_fs
@program auto_paint_cut car_body_vs car_paint_cut_fs
@program auto_glass car_body_vs car_windows_fs
@program bent_paint car_bent_vs car_paint_bent_fs
@program bent_glass car_bent_vs car_windows_bent_fs

// What of a car stands in the way of the driver's headlamps: headlamps.glsl.
// The metal, not the glass.
@vs car_beam_vs
@include_block headlamp_caster
layout(binding=0) uniform car_transform {
    vec4 eyeTime;
    vec4 camRight;
    vec4 camFront;
    vec4 camUp;
    vec4 plane;
    vec4 joints[69];
};
layout(location=0) in vec3 position;
layout(location=1) in vec4 axisJoint;
void main(){
    int i=int(127.0*axisJoint.w+0.5)*3;
    vec4 p=vec4(position,1);
    gl_Position=beamClip(vec3(dot(p,joints[i]),dot(p,joints[i+1]),dot(p,joints[i+2])));
}
@end
@vs bent_beam_vs
@include_block headlamp_caster
@include_block bent_place
layout(location=0) in vec3 position;
layout(location=1) in vec4 axisJoint;
layout(location=2) in vec4 grain;
void main(){
    int i=int(127.0*axisJoint.w+0.5)*3;
    vec4 p=vec4(position+goneTo(int(grain.w*255.+.5)),1);
    gl_Position=beamClip(vec3(dot(p,bentJoints[i]),dot(p,bentJoints[i+1]),dot(p,bentJoints[i+2])));
}
@end
@program auto_beam car_beam_vs headlamp_fs
@program bent_beam bent_beam_vs headlamp_fs

// Soft contact patch, the red of the tail lamps on the wet road and the pool of
// the headlamps. These sit just above the road, so walls occlude them.
@vs car_mark_vs
layout(binding=2) uniform car_marks {
    vec4 markEye;
    vec4 markRight;
    vec4 markFront;
    vec4 markUp;
    vec4 origin;
    vec4 side;
    vec4 ahead;
    vec4 energy;
};
out vec2 coord;
out vec3 spot;
out vec3 away;
flat out vec4 level;
void main(){
    coord=vec2(float(gl_VertexIndex&1),float(gl_VertexIndex>>1))*2.-1.;
    int which=gl_InstanceIndex;
    level=vec4(energy.xyz,float(which));
    vec2 scale=vec2(side.w*1.5,ahead.w*1.2);
    float offset=0.;
    if(which==1){ scale=vec2(1.5); offset=-ahead.w-.9; }
    if(which==2){ scale=vec2(4.2,8.); offset=ahead.w+8.; }
    vec3 p=origin.xyz+coord.x*scale.x*side.xyz+(offset+coord.y*scale.y)*ahead.xyz;
    vec3 rel=p-markEye.xyz;
    spot=p;away=rel;
    float z=dot(rel,markFront.xyz);
    gl_Position=vec4(dot(rel,markRight.xyz)*markRight.w,dot(rel,markUp.xyz)*markFront.w,z-.045,z);
}
@end

@fs car_mark_fs
in vec2 coord;
in vec3 spot;
in vec3 away;
flat in vec4 level;
out vec4 frag;
void main() {
    if(level.w==0.) {
        float shadow=1.-smoothstep(0.,1.,length(max(abs(coord)-vec2(.62,.80),vec2(0.))/vec2(.38,.20)));
        frag=vec4(0.,0.,0.,shadow*level.z);
        return;
    }
    vec3 light;
    if(level.w==1.) {
        float pool=max(0.,1.-dot(coord,coord));
        light=vec3(1.,.05,.02)*pool*pool*(.012+.10*level.y);
    } else { // from the bumper to sixteen metres ahead, wider as it goes
        float u=coord.y*.5+.5,x=coord.x/(.22+.78*u);
        light=vec3(1.,.86,.62)*.22*level.x*exp(-x*x*3.)*smoothstep(.02,.16,u)*pow(max(0.,1.-u),1.6);
    }
    // The road is not even, and wet air takes its share.
    float grain=.88+.12*sin(spot.x*9.1+2.*sin(spot.y*5.3))*sin(spot.y*7.7);
    frag=vec4(light*grain*exp(-length(away)*.006),0.);
}
@end
@program auto_mark car_mark_vs car_mark_fs
