@include pond_common.glsl
@include local_rays.glsl
// World axes and radiance match the original Marlow bake. All passes share a
// linear HDR working space until the last pass applies the camera response.
@block vertex_frame
layout(binding=0) uniform vertex_frame {
    vec4 eyeTime;
    vec4 camRight; // xyz basis, w horizontal focal length
    vec4 camFront; // xyz basis, w vertical focal length
    vec4 camUp;    // w = -1 for the reflected world
    vec4 extent;
    vec4 motion; // ground height, velocity xy, driving view
};
vec4 project(vec3 position) {
    vec3 d = position * vec3(1,1,camUp.w) - eyeTime.xyz;
    d.z+=motion.x*(1.0-camUp.w);
    float depth = dot(d,camFront.xyz);
    return vec4(dot(d,camRight.xyz)*camRight.w, dot(d,camUp.xyz)*camFront.w, depth-0.045, depth);
}
@end

@block sky_light
const vec3 warm = vec3(1.0,0.402,0.105);
const vec3 red = vec3(1.0,0.012,0.006);
vec3 radiance(vec3 encoded) {
    return (exp2(16.0*encoded)-1.0)/256.0;
}
vec3 haze(vec3 c, vec3 p, vec3 eye) {
    float glow=exp(-length((p-vec3(0,-3,5))*vec3(0.10,0.10,0.16)));
    vec3 air=vec3(0.010,0.017,0.024)+glow*(warm*0.05+red*0.045);
    return mix(air,c,exp(-distance(p,eye)*0.0045));
}
vec2 skyUV(vec3 ray) {
    return vec2(0.5+atan(ray.x,ray.y)/6.283185,0.5-asin(clamp(ray.z,-1.0,1.0))/3.141593);
}
vec3 cityGlow(vec3 ray,vec3 eye){
    vec2 to=vec2(0.,90.)-eye.xy;
    float dist=length(to);
    float facing=dot(normalize(ray.xy+vec2(.0001)),to/max(dist,1.));
    float over=mix(.55+.45*facing,1.,clamp(1.-dist/260.,0.,1.));
    return (vec3(.030,.0165,.0085)*exp(-max(ray.z,0.)*4.2)+vec3(.0042,.0036,.0036))*over;
}
vec3 skyTone(vec3 t) {
    vec3 c=radiance(t);
    return c/(1.0+7.0*dot(c,vec3(.3,.5,.2)));
}
@end

@block headlights
@include_block local_rays
layout(binding=2) uniform headlights {
    vec4 carPose;  // headlamp midpoint, intensity
    vec4 forwardCar;
};
vec3 beam(vec3 p){
    vec3 d=p-carPose.xyz;
    float reach=dot(d,forwardCar.xyz);
    float across=abs(dot(d.xy,vec2(forwardCar.y,-forwardCar.x)));
    float high=d.z-forwardCar.z*reach;
    float side=abs(across-.66)/(.64+.38*max(reach,0.0));
    float cone=(1.0-smoothstep(.34,1.25,side))*(1.0-smoothstep(.0,.18,high/(1.0+abs(reach))));
    cone*=smoothstep(-.05,.6,reach)*(1.0-smoothstep(21.0,42.0,reach));
    if(forwardCar.w>.5 && cone*carPose.w>.01)cone*=mix(.12,1.0,localShadow(p,carPose.xyz));
    return vec3(1.0,.69,.37)*cone*(carPose.w*4.3/(1.0+.012*reach*reach));
}
@end

@vs mesh_vs
@include_block vertex_frame
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec2 uv;
out vec3 world;
out vec3 surface;
out vec2 coord;
void main(){
    world=position; surface=normal; coord=uv;
    gl_Position=project(position);
}
@end

@fs building_fs
@include_block headlights
@include_block sky_light
layout(binding=1) uniform material {
    vec4 observer;
    vec4 mode; // type, tube power, mirror sign
};
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;
void main(){
    if(mode.z<0.0 && world.z<mode.w+.01) discard;
    // The shell's old east storefront would poke through the ticket hall.
    if(world.x>4.40 && world.x<7.80 && world.y>.76 && world.y<6.0 && world.z<3.5)discard;
    vec3 v=normalize(observer.xyz-world);
    vec3 n=normalize(surface+vec3(.00001));
    float facing=clamp(abs(dot(n,v)),0.0,1.0);
    vec3 c;
    if(mode.x<0.5){
        c=radiance(texture(sampler2D(sheet,linearSampler),coord).rgb);
        c=haze(c+beam(world)*(.065+.13*facing)*min(vec3(1.0),c*10.0+.17),world,observer.xyz);
    } else if(mode.x<1.5) {
        c=red*mode.y*mix(0.35,1.0,smoothstep(0.0,0.9,facing))
          +vec3(.05,.035,.035)*(.3+.7*pow(1.0-facing,3.0));
    } else if(mode.x<2.5) {
        float seed=fract(sin(floor(world.x*2.8)*55.0+floor(world.y*2.7))*4375.17);
        float flicker=seed<.055 ? .84+.16*sin(observer.w*(19.0+seed*120.0)) : 1.0;
        c=warm*(3.0+14.0*pow(facing,5.0))*coord.x*flicker*mix(.25,1.0,smoothstep(.15,.45,coord.y));
        c+=vec3(.05,.035,.02)*(1.0-facing)*1.4;
    } else {
        n=normalize(n+.012*sin(world.yzx*7.0));
        vec3 refl=reflect(-v,n);
        vec3 ray=normalize(vec3(refl.xy,abs(refl.z)+.05));
        float signLight=max(dot(refl,normalize(vec3(0,-3.6,5.2)-world)),0.0);
        c=1.6*skyTone(textureLod(sampler2D(sheet,linearSampler),skyUV(ray),0.0).rgb)
          +(warm*1.4+red*1.2)*pow(signLight,60.0);
        if(forwardCar.w>.5 && mode.z>0.0 && distance(world,observer.xyz)<34.0){
            vec3 street=localReflection(world,refl,.055,c);
            c=mix(c,min(street,vec3(6)),.64);
        }
        c*=.05+.95*pow(1.0-facing,5.0);
        if(coord.x>.5) {
            // Beads on the panes catch the amber light of the foyer.
            vec2 p=world.xz*vec2(62,43);
            float h=fract(sin(dot(floor(p),vec2(13.61,41.89)))*3212.317);
            float bead=length(fract(p)-.5-vec2(h-.5,0)*.3);
            c+=vec3(.012,.018,.023)+warm*.28*step(.86,h)*(1.0-smoothstep(.03,.19,bead));
        }
    }
    color=vec4(c,1);
}
@end
@program building mesh_vs building_fs

@vs fullscreen
out vec2 screen;
void main(){
    vec2 p=vec2(gl_VertexIndex==1 ? 3.0:-1.0,gl_VertexIndex==2 ? 3.0:-1.0);
    screen=p;
    gl_Position=vec4(p,1.0,1.0);
}
@end

@fs sky_fs
@include_block sky_light
layout(binding=1) uniform sky_camera {
    vec4 skyEye;
    vec4 skyRight;
    vec4 skyFront;
    vec4 skyUp;
};
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
in vec2 screen;
out vec4 color;
void main(){
    vec3 ray=normalize(skyFront.xyz+skyRight.xyz*(screen.x/skyRight.w)+skyUp.xyz*(screen.y/skyFront.w));
    ray.z=max(ray.z*skyUp.w,.004);
    vec3 night=radiance(textureLod(sampler2D(sheet,linearSampler),skyUV(normalize(ray)),0.).rgb);
    float cloud=dot(night,vec3(.3,.5,.2));
    vec3 c=night/(1.+7.*cloud)+cityGlow(ray,skyEye.xyz)*(.7+.6*smoothstep(.004,.05,cloud));
    vec2 d=(vec2(atan(ray.x,ray.y),ray.z)-vec2(atan(-skyEye.x,-3.0-skyEye.y),.33))*vec2(2.2,2.6);
    c+=(warm*.0035+red*.0045)*exp(-dot(d,d));
    color=vec4(c,1);
}
@end
@program sky fullscreen sky_fs

@block randoms
vec2 hash22(vec2 p) {
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.xx+q.yz)*q.zy);
}
float noise1(uint n) {
    n=(n<<13u)^n;
    n=n*(n*n*15731u+789221u)+1376312589u;
    return float(n&2147483647u)/2147483647.0;
}
vec3 noise3(uint n) { return vec3(noise1(n),noise1(n+57131u),noise1(n+91711u)); }
@end

// A cell emits a falling drop, a crown or a stone burst, flying beads, then
// a train of capillary waves. Both passes use the same ID and contact time.
@block hit_grid
vec2 poolOrigin(vec2 eye,vec2 ahead){
    return floor((eye+ahead*3.5)*8.0)/8.0-vec2(6.0);
}
vec4 landing(int i,vec2 origin){
    vec2 cell=floor(origin*8.0)+vec2(i%96,i/96);
    uvec2 ij=uvec2(ivec2(cell));
    uint hash=ij.x*7349u+ij.y*9151u;
    float rate=.68+.36*noise1(hash+1297u);
    float phase=eyeTime.w*rate+noise1(hash);
    vec3 spill=noise3(hash*3571u+uint(floor(phase))*751u);
    return vec4((cell+.05+spill.xy*.90)*.125,(fract(phase)-.26)/rate,.45+.92*spill.z*spill.z);
}
@end

@vs ring_vs
@include_block vertex_frame
@include_block randoms
@include_block hit_grid
out vec2 dropDelta;
out vec2 dropAge;
void main(){
    vec2 origin=poolOrigin(eyeTime.xy,vec2(-camRight.y,camRight.x));
    vec4 hit=landing(gl_InstanceIndex,origin);
    gl_Position=vec4(2,2,2,1);dropDelta=vec2(0);dropAge=vec2(0);
    if(hit.z<0.0 || hit.z>.82 || hit.w<.63)return;
    vec2 corner=vec2((gl_VertexIndex&1)==1?1.0:-1.0,(gl_VertexIndex&2)==2?1.0:-1.0);
    dropDelta=corner*(.022+.40*hit.z*(.8+.2*hit.w));
    dropAge=vec2(max(.004,hit.z),hit.w);
    vec2 uv=(hit.xy-origin+dropDelta)/12.0;
    gl_Position=vec4((uv*2.0-1.0)*vec2(1,-motion.w),0,1);
}
@end
@fs ring_fs
in vec2 dropDelta;
in vec2 dropAge;
out vec4 color;
void main(){
    float age=dropAge.x,r=length(dropDelta)+.00001,c=r/age;
    float train=smoothstep(.13,.20,c)*exp(-pow(max(c-.22,0.0),2.0)*160.0);
    float wave=1560.0*c*c;
    float s=cos(520.0*c*c*r)*exp(-wave*wave*age*.00004)*train*.30/(1.0+r*11.0);
    s*=exp(-age*2.4)*smoothstep(0.0,.05,age);
    float dent=r/.012;
    s+=.9*dent*exp(-dent*dent*.7-age*26.0);
    s*=.30*pow(dropAge.y,4.0)*(1.0-smoothstep(.57,.82,age));
    color=vec4(dropDelta/r*s,0,0);
}
@end
@program rings ring_vs ring_fs


// A passing car lights the same streaks, splashes, mist and wet pavement.
// Use the model's lamp midpoint and half-spacing to resolve the two beams.
@block passing_lights
vec3 passingBeam(vec3 point,vec4 lamp,vec4 axis){
    vec3 d=point-lamp.xyz;
    float along=dot(d.xy,axis.xy);
    if(along<=0.0 || along>21.0)return vec3(0);
    float y=abs(dot(d.xy,vec2(axis.y,-axis.x)));
    float z=d.z-axis.z*along;
    float spread=.28+.31*along;
    float side=abs(y-axis.w)/spread;
    float spot=(1.0-smoothstep(.24,1.26,side))*(1.0-smoothstep(.2,.6+.089*along,z));
    spot*=smoothstep(.0,.7,along)*(1.0-smoothstep(11.0,21.0,along));
    return vec3(1,.80,.58)*spot*lamp.w/(1.0+.032*along*along);
}
@end

@fs ground_fs
@include_block passing_lights
@include_block headlights
@include_block sky_light
@include_block pond_common
layout(binding=1) uniform road_frame {
    vec4 roadEye;
    vec4 roadRight;
    vec4 roadAhead;
    vec4 viewport; // reciprocal dimensions, Y orientation, rear camera
    vec4 roadWind;
    vec4 pavement; // material, mirror height, quality, active passing cars
    vec4 roadLamps[2];
    vec4 roadAxes[2];
};
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D water;
layout(binding=2) uniform texture2D tarColor;
layout(binding=3) uniform texture2D tarShape;
layout(binding=4) uniform texture2D slabColor;
layout(binding=5) uniform texture2D slabShape;
layout(binding=6) uniform texture2D waves;
layout(binding=7) uniform texture2D mirrored;
layout(binding=8) uniform texture2D marlowGround;
layout(binding=9) uniform texture2D terrain;
layout(binding=11) uniform texture2D pond;
layout(binding=12) uniform texture2D windField;
layout(binding=13) uniform texture2D broadLights;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform sampler repeatSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;

vec3 flowNoise(vec2 uv){
    vec3 n=textureLod(sampler2D(windField,repeatSampler),uv,0.0).rgb;
    return vec3(n.xy*2.0-1.0,n.z);
}
// Cross-fade two advected sheets so downhill water never snaps back in place.
vec3 running(vec2 p,vec2 drift,float time,float span){
    vec2 k=fract(time*.9+vec2(0,.5));
    return mix(flowNoise((p-drift*((k.x-.5)/.9))/span),
               flowNoise((p-drift*((k.y-.5)/.9))/span+.37),abs(1.0-2.0*k.x));
}
float bank(vec2 uv){
    return textureLod(sampler2D(terrain,linearSampler),uv,0.0).z;
}
void main(){
    vec2 p=world.xy;
    // The city pavement runs beneath the Marlow. The terrazzo owns this
    // patch of the shared kerb plane, including on the reflected view.
    if(p.x> -4.4 && p.x<7.8 && p.y>.70 && p.y<6.0 && abs(world.z-.16)<.04)discard;
    vec3 v=roadEye.xyz-world;
    float dist=max(.01,length(v));
    v/=dist;
    float t=roadEye.w;
    vec2 uv=gl_FragCoord.xy*viewport.xy;
    if(world.z < -.5) {
        float shimmer=sin(p.x*1.8+p.y*2.5+t)*sin(p.y*6.1-t*.72);
        vec2 drift=(texture(sampler2D(water,repeatSampler),p*.05+t*.006).xy-.5)*.04;
        vec3 sea=textureLod(sampler2D(mirrored,linearSampler),uv+drift+vec2(0,shimmer*.008),0.0).rgb;
        color=vec4(haze(vec3(.001,.004,.008)+sea*.36,world,roadEye.xyz),1.0);
        return;
    }
    Puddles lie=puddles(p);
    vec3 w=texture(sampler2D(water,repeatSampler),lie.a).rgb;
    w.r=mix(w.r,texture(sampler2D(water,repeatSampler),lie.b).r,lie.mix_);
    int style=int(pavement.x+.5);
    bool slab=style==4, setts=style==3, paint=style==1 || style==2;
    vec2 mapUV=(p+vec2(352,80))/vec2(704,520);
    vec4 field=textureLod(sampler2D(terrain,linearSampler),mapUV,0.0);
    float openAir=1.0-smoothstep(.35,1.3,field.y-world.z);
    if(abs(p.x)<9.5 && p.y<-.8 && p.y> -5.0){
        float edge=length(max(vec2(abs(p.x)-3.8,-2.51-p.y),vec2(0.0)));
        openAir=smoothstep(1.19,1.27,edge);
    }
    vec2 a=p/(slab ? 2.7:setts?5.0:3.0);
    vec2 b=mat2(-.5885,.8085,-.8085,-.5885)*a*.91+vec2(.37,.61);
    float pick=smoothstep(.44,.56,w.g);
    a.y=-a.y; b.y=-b.y;
    vec3 col,shape;
    if(slab){
        col=texture(sampler2D(slabColor,repeatSampler),a).rgb;
        shape=texture(sampler2D(slabShape,repeatSampler),a).rgb;
    }else{
        col=texture(sampler2D(tarColor,repeatSampler),a).rgb;
        shape=texture(sampler2D(tarShape,repeatSampler),a).rgb;
        if(setts)shape.b=clamp(dot(col,vec3(1.6)),0.0,1.0);
        else{
            col=mix(col,texture(sampler2D(tarColor,repeatSampler),b).rgb,pick);
            shape=mix(shape,texture(sampler2D(tarShape,repeatSampler),b).rgb,pick);
        }
    }
    vec2 stone=shape.rg*2.0-1.0;
    vec3 ng=normalize(surface);
    vec2 offset=abs(p-roadEye.xy);
    float weight=1.0-smoothstep(.44,.50,max(offset.x,offset.y)/24.0);
    vec4 live=textureLod(sampler2D(pond,repeatSampler),p/24.0,0.0)*weight;
    float stir=length(live.xy);
    vec2 center=floor((roadEye.xy+vec2(-roadRight.y,roadRight.x)*3.5)*8.0)/8.0;
    vec2 q=(p-center)/12.0+.5;
    float nearRing=1.0-smoothstep(.42,.50,max(abs(q.x-.5),abs(q.y-.5)));
    vec2 slope=textureLod(sampler2D(waves,repeatSampler),q,0.0).rg*mix(.24,1.0,nearRing);
    // A soft wind on otherwise still water. Foot and tyre impulses are
    // persistent, pinned to world metres and damped at the water's edge.
    slope=(slope+flowNoise(p/3.1-roadWind.xy*.05).xy*.010)*openAir+live.xy*3.4;
    float steep=length(ng.xy);
    float lift=live.z;
    if(steep>.02 && dist<48.0 && viewport.w<.5){
        vec2 down=ng.xy/steep;
        vec3 n=running(p,down*(.5+4.0*steep),t,.62);
        vec3 m=running(p,down*(.8+6.0*steep),t*1.13+.3,2.3);
        float k=smoothstep(.02,.07,steep);
        slope+=k*(n.xy*.16+m.xy*.10-down*smoothstep(.50,.62,m.z)*.05);
        lift+=k*(.010*(m.z-.45)+.006*(n.z-.45));
    }
    float gutter=slab?0.0:gutterAt(field.z);
    if(gutter>.01 && dist<45.0 && viewport.w<.5){
        vec2 e=.3/vec2(704,520);
        vec2 dx=vec2(bank(mapUV+vec2(e.x,0))-bank(mapUV-vec2(e.x,0)),bank(mapUV+vec2(0,e.y))-bank(mapUV-vec2(0,e.y)));
        vec2 along=normalize(vec2(dx.y,-dx.x)+1e-5);
        float way=clamp(dot(along,ng.xy)*60.0+.9,-1.6,1.6);
        vec3 n=running(p,along*way*.42,t,.42);
        vec3 m=running(p,along*way*.55,t*1.21,1.2);
        slope+=min(gutter,1.0)*(n.xy*.15+m.xy*.09);
        lift+=min(gutter,1.0)*.010*(m.z-.5);
    }
    float depth=poolLevel(w.r,shape.b,slab,setts,clamp((1.0-ng.z)*40.0,0.0,1.0))
                 +gutter+lift*55.0+eavesAt(p)*2.2-(1.0-openAir)*2.5;
    float pool=max(smoothstep(-.7,.5,depth),min(stir*14.0,1.0)*smoothstep(-2.6,-.6,depth));
    float damp=smoothstep(-2.6,-.2,depth);
    vec3 dry=col*(slab ? vec3(.5,.48,.46):setts?vec3(.42,.41,.41):vec3(.12,.125,.135));
    if(paint)dry=mix(style==1?vec3(.42,.41,.38):vec3(.46,.24,.025),dry,smoothstep(.30,.62,shape.b+.70*(w.g-.5))*.75);
    vec3 c=mix(dry,dry*vec3(.22,.22,.25),mix(.45,.93,damp)*(paint?.5:1.0));
    if(!slab&&!setts&&!paint)c=mix(c,vec3(.004),w.b*.6);
    vec4 bake=texture(sampler2D(sheet,linearSampler),coord);
    vec3 glow=radiance(bake.rgb);
    float local=1.0-smoothstep(8.0,19.0,length(p*vec2(1,.74)));
    vec4 hero=texture(sampler2D(marlowGround,linearSampler),lie.a);
    glow=mix(glow,max(glow,radiance(hero.rgb)),local);
    c+=vec3(.0015,.0018,.002);
    c*=glow*max(.15,1.0+1.6*dot(stone,normalize(vec2(0,-2)-p+.001))*(1.0-pool));
    float flatN=clamp(dot(v,ng),0.0,1.0);
    float graze=pow(1.0-flatN,3.0);
    c+=glow*(slab?.022:.075)*(.25+graze)*mix(.35,1.0,w.g)*(1.0-pool)*mix(1.0,.45,damp)*(.55+.9*shape.b);

    vec2 wave=slope*max(smoothstep(-.8,.5,depth),pool)/(1.0+dist*.03);
    vec2 skin=mix(stone*.30,wave,pool);
    vec3 normalWet=normalize(ng+vec3(skin,0));
    float nv=clamp(dot(normalWet,v),0.0,1.0);
    float fresnel=.02+.98*pow(1.0-mix(flatN,nv,.5),5.0);
    float film=mix(mix(.16,.55,w.g)*(.4+.6*damp),1.0,pool);
    vec2 push=.7*vec2(dot(skin,roadRight.xy)*roadRight.w,dot(skin,roadAhead.xy)*roadAhead.w);
    push.y=clamp(push.y,-.22,.22)*viewport.z;
    float level=(1.0-smoothstep(.18,.92,abs(world.z-pavement.y)))*(1.0-viewport.w);
    float beaten=clamp(dist*.045-.12,0.0,1.0)*.030;
    vec3 ambient=vec3(.007,.012,.021)+glow*.055;
    if(pavement.z>.5 && level<.995 && dist<55.0 && film*fresnel>.025){
        vec3 ray=reflect(-v,normalWet);
        ambient=localReflection(world,ray,mix(.36,.05,pool),ambient);
    }
    vec3 image=ambient;
    // Resolve neon lettering and thin lines against a prefiltered reflection,
    // to stop the brightest pixels flashing as subpixel rings pass through.
    vec2 footprint=fwidth(uv+push)*vec2(textureSize(sampler2D(mirrored,linearSampler),0));
    float soft=clamp(.16*(max(footprint.x,footprint.y)-1.2)+length(wave)*2.2,0.0,1.0);
    if(level>0.0){
        vec3 sharp=textureLod(sampler2D(mirrored,linearSampler),uv+push,0.0).rgb;
        float smear=mix(.11,beaten,pool);
        if(pool>.98 && beaten<.002){
            image=mix(sharp,textureLod(sampler2D(broadLights,linearSampler),uv+push,0.0).rgb,soft);
        }else{
            float jitter=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
            int samples=pavement.z>.5 ? 8:5;
            image=vec3(0);
            for(int i=0;i<samples;++i){
                float k=(float(i)+jitter)*2.0/float(samples)-1.0;
                vec2 shift=push*vec2(.35,.55+.45*pool)+vec2(0,k*smear);
                image+=textureLod(sampler2D(broadLights,linearSampler),uv+shift,0.0).rgb;
            }
            image=mix(image/float(samples),sharp,pool*(1.0-soft)*.66);
        }
        image=mix(ambient,image,level);
    }
    c=mix(c,image,fresnel*film);
    c+=(glow+image)*.10*live.w*smoothstep(.35,.75,w.g*.4+shape.b*.8)*(.3+.7*pool);
    vec3 halfDir=normalize(v+normalize(carPose.xyz-world));
    c+=beam(world)*(dry*(paint?2.6:1.5)+pow(max(0.0,dot(normalWet,halfDir)),mix(24.0,400.0,pool))*mix(.10,.9,pool));
    if(dist<42.0){
        for(int i=0;i<int(pavement.w);++i){
            vec3 poolLight=passingBeam(world,roadLamps[i],roadAxes[i]);
            if(poolLight.r>.001){
                vec3 h=normalize(v+normalize(roadLamps[i].xyz-world));
                float spec=pow(max(0.0,dot(normalWet,h)),mix(18.0,220.0,pool));
                poolLight*=mix(.08,1.0,localShadow(world,roadLamps[i].xyz));
                c+=poolLight*(dry*(paint?2.1:1.3)+spec*mix(.22,.86,pool))*(1.0-smoothstep(28.0,42.0,dist));
            }
        }
    }
    vec2 dcar=world.xy-carPose.xy;
    float contact=length(vec2(dot(dcar,forwardCar.xy)+2.2,dot(dcar,vec2(forwardCar.y,-forwardCar.x)))*vec2(.37,.83));
    c*=.29+.71*smoothstep(.63,1.27,contact);
    color=vec4(haze(c,world,roadEye.xyz),1);
}
@end
@program road mesh_vs ground_fs

@block air
@include_block passing_lights
@include_block vertex_frame
@include_block randoms
out vec2 across;
out vec3 lighting;
layout(binding=3) uniform storm {
    vec4 lamps[12];
    vec4 car;
    vec4 axle;
    vec4 signals[32];
    vec4 halos[8];
    vec4 gust; // world displacement, wind velocity
    vec4 impacts; // contact and splash instance count, active passing cars
    vec4 passing[2];
    vec4 axes[2];
};
layout(binding=10) uniform texture2D rainMap;
layout(binding=2) uniform sampler rainSample;
vec4 field(vec2 xy){
    vec2 uv=(xy+vec2(352,80))/vec2(704,520);
    vec4 f=textureLod(sampler2D(rainMap,rainSample),uv,0.0);
    f.y=texelFetch(sampler2D(rainMap,rainSample),clamp(ivec2(uv*vec2(1408,1040)),ivec2(0),ivec2(1407,1039)),0).y;
    if(abs(xy.x)<9.5 && xy.y> -5.0 && xy.y<-.8){
        float lip=length(max(vec2(abs(xy.x)-3.8,-2.51-xy.y),vec2(0.0)));
        f.y=lip<1.25 ? 5.7:f.x;
    }
    return f;
}
vec3 airLight(vec3 p) {
    vec3 v=normalize(p-eyeTime.xyz);
    // In open shadow the brightest source is the sky. Forward scatter
    // reveals the drops against a dark building as a lamp passes behind.
    vec3 c=vec3(.005,.009,.014)*(.84+.42*v.z);
    if(dot(p.xy,p.xy)<2500.0){
        vec2 d=max(abs(p.xy-vec2(0,-1.9))-vec2(4.6,1.8),vec2(0));
        vec3 s=max(abs(p-vec3(0,-3.5,6))-vec3(4.4,.1,1.2),vec3(0));
        float bright=.35+1.6*pow(max(0.0,dot(v,normalize(vec3(clamp(p.x,-4.0,4.0),-2,4.6)-p))),3.0);
        c+=bright*(vec3(1,.402,.105)*.85*(p.z<3.7 ? 1.0:.12)/(1.0+.8*dot(d,d))
                   +vec3(1,.03,.018)*.60/(1.0+.9*dot(s,s)));
    }
    for(int i=0;i<6;++i){
        vec3 q=lamps[i].xyz-p;
        float r=dot(q,q);
        if(r<600.0){
            vec3 dir=q*inversesqrt(.001+r);
            float gain=.45+3.2*pow(max(0.0,dot(v,dir)),5.0);
            c+=vec3(1,.36,.085)*gain*(lamps[i].w>.5?2.1*smoothstep(.05,.55,dir.z):1.0)/(.4+r);
        }
    }
    for(int i=0;i<int(impacts.y);++i){
        vec3 l=passingBeam(p,passing[i],axes[i]);
        float back=max(0.0,-dot(v.xy,axes[i].xy));
        c+=l*(.16+.61*back*back);
    }
    vec3 diff=p-car.xyz;
    float reach=dot(diff.xy,axle.xy);
    float side=abs(dot(diff.xy,vec2(axle.y,-axle.x)));
    c+=vec3(.49,.35,.21)*axle.w*smoothstep(1.0,3.0,reach)*(1.0-smoothstep(4.0,19.0,reach))*
       (1.0-smoothstep(.25,1.4,side/max(.2,reach*.32+1.5)))*(1.0-smoothstep(.8,2.0,abs(diff.z-.65)));
    return c;
}
bool inside(vec3 p) {
    vec3 q=p-car.xyz;
    return motion.w==1.0 && abs(dot(q.xy,axle.xy))<2.35 &&
        abs(dot(q.xy,vec2(axle.y,-axle.x)))<1.0 && q.z<1.68;
}
vec2 quadCorner() {
    return vec2((gl_VertexIndex&1)==1 ? 1.0:-1.0,(gl_VertexIndex&2)==2 ? 1.0:-1.0);
}
void stroke(vec3 p,vec3 velocity,float width,float exposure,float gain){
    vec3 endPoint=p-(velocity-vec3(motion.yz,0))*exposure;
    if(inside(p) || inside(endPoint))return;
    vec4 a=project(p), b=project(endPoint);
    if(min(a.w,b.w)<.12)return;
    if(any(greaterThan(abs(a.xy),vec2(a.w*1.03+length(endPoint-p)*max(camRight.w,camFront.w)))))return;
    vec2 delta=(b.xy/b.w-a.xy/a.w)*extent.xy;
    vec2 dir=normalize(delta+.00001);
    float radius=width*camRight.w/a.w*extent.x*.5;
    // Close droplets defocus into softer, wider glints at street focus.
    float defocus=1.0-smoothstep(.45,3.9,a.w);
    float coc=defocus*defocus*min(3.6,extent.y*.0034);
    float drawn=sqrt(radius*radius+coc*coc+.95);
    vec4 c=across.y>0.0 ? b:a;
    c.xy+=(vec2(-dir.y,dir.x)*across.x+dir*across.y)*drawn*extent.zw*2.0*c.w;
    gl_Position=c;
    // Energy of a bead is spread along the camera exposure. Allow a little
    // glint on fast drops, but never a full-intensity line across the lens.
    // Integrate light over the streak. A droplet crossing the entire
    // frame cannot leave the same energy in each pixel as a distant bead.
    float span=.5*length(delta);
    float exposureGain=.19+1.2*drawn/(span+1.75*drawn);
    float nearFade=smoothstep(.28,1.55,a.w);
    vec3 light=airLight(p)*min(1.0,radius/drawn)*exposureGain*gain*nearFade;
    // Compress extreme backlight so rain passing a bulb retains its colour.
    lighting=light/(1.0+3.5*max(light.r,max(light.g,light.b)));
}
@end
@vs rain_vs
@include_block air
@include_block pond_common
@include_block hit_grid
layout(binding=13) uniform texture2D impactWater;
layout(binding=11) uniform texture2D sheets;
layout(binding=12) uniform texture2D reflectedLight;
layout(binding=3) uniform sampler airRepeat;
out vec2 fogUV;
out vec2 curtain;
void main(){
    int k=gl_InstanceIndex;
    vec2 corner=quadCorner();
    fogUV=vec2(0);
    curtain=vec2(0);
    across=corner;
    gl_Position=vec4(2,2,2,1);
    lighting=vec3(0);
    if(k<52){
        vec4 lamp;
        float size=1.1;
        if(k<12) {
            lamp=lamps[k]; lighting=-vec3(1.0,.38,.09);
        }else if(k<44) {
            lamp=signals[k-12];
            if(lamp.w<0.0)return;
            size=.16;
            lighting=lamp.w<.5 ? vec3(-1,-.014,-.004):lamp.w<1.5?vec3(-1,-.45,-.025):vec3(-.014,-1,-.39);
            lighting*=260.0;
        }else{
            lamp=halos[k-44];
            if(lamp.w==0.0)return;
            size=lamp.w>0.0 ? 1.28:.60;
            lighting=lamp.w>0.0 ? vec3(-3.4,-2.3,-1.4):vec3(-2.8,-.05,-.01);
        }
        vec4 c=project(lamp.xyz);
        if(c.w<.1)return;
        c.z-=.014/max(.5,c.w);
        c.xy+=corner*size*vec2(camRight.w,camFront.w);
        gl_Position=c;
        return;
    }
    vec3 h=noise3(uint(k)*3u+11u), h2=noise3(uint(k)*3u+5003u);
    vec2 ahead=vec2(-camRight.y,camRight.x);
    if(k<64){
        // Veils of fine spray scatter light just below each street lantern.
        // They stay vertical as the player looks up or down. The breeze bends
        // the lower edge and advects both scales of density noise.
        vec4 lamp=lamps[k-52];
        vec3 pos=lamp.xyz;
        float tall=lamp.w>.5?4.4:2.85;
        float below=tall*(.5-.5*corner.y);
        pos.z-=below;
        pos.xy+=gust.zw*below*.065+camRight.xy*corner.x*(.66+below*.60);
        vec4 clip=project(pos);
        float dist=length(lamp.xyz-eyeTime.xyz);
        if(dist<1.0 || dist>50.0)return;
        gl_Position=clip;
        lighting=vec3(.053,.018,.0038)*smoothstep(1.0,3.0,dist)*(1.0-smoothstep(27.0,50.0,dist));
        fogUV=vec2(4.0+h.z,eyeTime.w+lamp.x);
        return;
    }
    if(k<172){
        // Low spatter stays pinned to the pavement even when turning the camera.
        vec2 center=eyeTime.xy+ahead*9.0;
        vec2 xy=center+(fract(h.xy-center/32.0)-.5)*32.0;
        vec4 f=field(xy);
        if(f.y>f.x+.45)return;
        float billow=.5+.5*sin(eyeTime.w*.8+xy.x*.24+h.z*5.0);
        vec3 p=vec3(xy+gust.zw*.13*billow,f.x+.075+.08*billow);
        if(inside(p))return;
        vec4 c=project(p);
        if(c.w<1.5)return;
        c.xy+=corner*vec2(camRight.w,camFront.w)*vec2(2.50,.24+.32*billow);
        gl_Position=c;
        float surge=.5+.5*sin(eyeTime.w*.55+xy.x*.21+xy.y*.13+2.0*h.z);
        lighting=airLight(p)*(.075+.12*surge)*smoothstep(1.5,4.0,c.w)*(1.0-smoothstep(15.0,24.0,c.w));
        fogUV=vec2(1.0+h.z,eyeTime.w);
        return;
    }
    if(k<368){
        // Distant rain smaller than one pixel. Place soft volumes in the
        // street, anchored to world cells. Individual streaks fall through
        // them, backlit by lamps. Depth testing keeps walls in front.
        int i=k-172;
        vec2 cell=floor((eyeTime.xy+ahead*15.0)/5.0)+vec2(i%14,i/14)-7.0;
        vec2 seed=hash22(cell);
        vec2 xy=(cell+.13+.74*seed)*5.0;
        float dist=length(xy-eyeTime.xy);
        if(dist<5.5 || dist>39.0 || dot(xy-eyeTime.xy,ahead)<-3.0)return;
        vec4 f=field(xy);
        float phase=seed.y*10.0;
        float height=(.5+.5*corner.y)*(10.0+6.0*seed.x);
        float speed=4.5+seed.y*2.6;
        float span=2.9+seed.y*1.55;
        vec2 shear=gust.zw*(1.0+.22*sin(phase+eyeTime.w*.8))/speed;
        vec2 offset=corner.x*span*camRight.xy-shear*(height-2.);
        vec3 p=vec3(xy+offset,max(f.x,f.y)+height);
        gl_Position=project(p);
        vec3 lower=airLight(vec3(xy,max(f.x,f.y)+2.4));
        vec3 source=mix(lower/(1.0+4.5*lower),vec3(.009,.016,.025),.72*max(0.,corner.y));
        float fade=smoothstep(5.5,11.0,dist)*(1.0-smoothstep(28.0,39.0,dist));
        float density=textureLod(sampler2D(sheets,airRepeat),(xy-gust.xy*1.7)*.036,0.0).b;
        lighting=source*fade*(.08+.36*density);
        curtain=vec2(corner.x*span+phase,height+eyeTime.w*speed);
        fogUV=vec2(6.0+seed.x,phase);
        return;
    }
    if(k<368+int(impacts.x)){
        int id=(k-368)%9216;
        int shape=(k-368)/9216;
        vec2 origin=poolOrigin(eyeTime.xy,ahead);
        vec4 drop=landing(id,origin);
        float age=drop.z, big=drop.w;
        if(age>.27 || (shape!=0 && (age<.008 || age>.25 || big<.76)))return;
        vec4 f=field(drop.xy);
        if(f.y>f.x+.50)return;
        vec3 at=vec3(drop.xy,f.x+.004);
        vec4 c=project(at);
        if(c.w<.36 || c.w>11.0 || abs(c.x)>c.w+1.8 || inside(at))return;
        if(age<0.0){
            // Approach the contact point at a size-dependent terminal speed.
            // Crossfade into the suspended rain rather than starting every
            // falling streak at the same height above the ground.
            float mass=smoothstep(.45,1.37,big);
            vec3 go=vec3(gust.zw*(1.25-.51*mass),-4.35-4.9*mass);
            float weight=1.0-smoothstep(.135,.248,-age);
            stroke(at+go*age,go,.00070*big,.011+.003*mass,weight*(1.25+2.2*mass));
            return;
        }
        if(big<.64)return;
        Puddles poolUV=puddles(at.xy);
        float low=mix(textureLod(sampler2D(impactWater,airRepeat),poolUV.a,0.0).r,
                      textureLod(sampler2D(impactWater,airRepeat),poolUV.b,0.0).r,poolUV.mix_);
        bool pool=poolLevel(low,.42,f.z>.35,false,0.0)+gutterAt(f.z)+eavesAt(at.xy)*2.2>-.15;
        vec2 reflUV=c.xy/c.w*vec2(.5,-.5*axle.z)+.5;
        vec3 bounce=min(textureLod(sampler2D(reflectedLight,rainSample),reflUV,0.0).rgb,vec3(2.4));
        vec3 flash=airLight(at)*.67+bounce*.20;
        flash/=1.0+1.8*max(flash.r,max(flash.g,flash.b));
        uvec2 cell=uvec2(ivec2(floor(drop.xy*8.0)));
        uint key=cell.x*3911u+cell.y*16453u;
        float seed=noise1(key);
        h=noise3(key*3u+uint(shape));
        h2=noise3(key*53u+uint(shape));
        if(shape!=0){
            // Ballistic beads from the lip. A hard stone splays them flatter.
            float angle=6.283185*(seed+.5*float(shape)+h2.x*.35);
            vec3 go=vec3(vec2(cos(angle),sin(angle))*(pool?.18+.55*h.z:.35+1.15*h.z),
                         pool?.45+1.03*h.y:.26+.82*h.y*h.y)*sqrt(big);
            float t=age-.008;
            vec3 travel=go*t-vec3(0,0,4.905*t*t);
            if(travel.z<-.002)return;
            c=project(at+travel);
            if(c.w<.25)return;
            float r=(.0007+.0011*h2.x*h2.x*big)*camRight.w/c.w*extent.x*.5;
            c.xy+=corner*max(.68,r)*extent.zw*2.0*c.w;
            gl_Position=c;
            fogUV=vec2(-1.0,0);
            lighting=flash*(.65+1.35*h2.z)*min(1.0,r/.68)*(1.0-smoothstep(.16,.25,age));
            return;
        }
        bool jet=age>.085;
        if(jet && (!pool || big<1.0 || age>.24))return;
        float u=jet?(age-.085)/.155:age/.085;
        float wide=jet?.0022*big:(.0035+.009*sqrt(u))*min(big*big,1.9);
        float tall=(jet?.022:pool?.012:.004)*big*sin(3.14159*min(1.0,.18+.82*u));
        float high=clamp((eyeTime.z-at.z)/length(eyeTime.xyz-at),0.0,1.0);
        float px=wide*camRight.w*extent.x*.5/c.w;
        c.xy+=vec2(corner.x*max(wide,1.25*c.w/(extent.x*camRight.w)),
                   corner.y*wide*high+(.5+.5*corner.y)*tall*sqrt(1.0-high*high))*vec2(camRight.w,camFront.w);
        c.z-=.045*wide/c.w;
        gl_Position=c;
        fogUV=vec2(jet?-3.0:pool?-2.0:-4.0,seed*32.0);
        lighting=flash*min(1.0,px/.7)*(jet?.95:(pool?2.6:1.15)*(.35+1.5*seed)*(1.0-u)*(1.0-u));
        return;
    }
    // Fine, medium and heavy drops share the storm's world-space wind.
    // Small rain follows eddies more closely. The tangent of this same
    // trajectory determines the direction of the optical streak.
    uint layer=uint(k)%16u;
    bool nearDrop=layer==0u, farDrop=layer>=9u;
    float span=nearDrop?6.0:farDrop?68.0:23.0;
    float tall=nearDrop?6.0:farDrop?25.0:14.0;
    float mass=h2.x*h2.x;
    float speed=4.0+5.45*mass;
    float response=1.32-.58*mass;
    float phase=h.x*7.1+h.y*4.7+eyeTime.w*(1.5+h2.z*2.5);
    vec2 eddy=.14*response*vec2(sin(phase),cos(phase));
    vec2 flow=gust.xy*response+eddy;
    vec2 velocity=gust.zw*response+vec2(eddy.y,-eddy.x)*(1.5+h2.z*2.5);
    vec2 home=eyeTime.xy+ahead*span*.43;
    vec2 xy=home+(fract(h.xy+(flow-home)/span)-.5)*span;
    float mid=eyeTime.z+tall*.10;
    float z=mid+(fract(h.z-(eyeTime.w*speed+mid)/tall)-.5)*tall;
    vec3 p=vec3(xy,z);
    float dist=length(p-eyeTime.xyz);
    vec4 clip=project(p);
    if(clip.w<.30 || abs(clip.x)>clip.w+.65 || abs(clip.y)>clip.w+.72)return;
    vec4 base=field(xy);
    if(abs(xy.x)<8.4 && xy.y>.65 && xy.y<13.0 && z<11.5)return;
    if(z<max(base.y,base.x) || (motion.w==1.0 && dist<1.0))return;
    float n=textureLod(sampler2D(sheets,airRepeat),(xy-gust.xy*1.58)*.044+z*.003,0.0).b;
    float gustWeight=.33+1.2*smoothstep(.24,.69,n+.13*(h2.z-.5));
    float fade=nearDrop?smoothstep(.44,1.8,dist):farDrop?smoothstep(6.5,15.0,dist):smoothstep(1.65,5.0,dist);
    fade*=1.0-smoothstep(.43,.54,abs(z-mid)/tall);
    fade*=exp(-.019*dist)*(.5+1.0*h2.y)*gustWeight;
    float radius=(.00037+.00071*mass)*(farDrop?1.75:1.0);
    float exposure=(.010+.006*h2.z)*(farDrop?1.38:1.0);
    float gain=nearDrop?2.15:farDrop?18.0:7.8;
    stroke(p,vec3(velocity,-speed),radius,exposure,gain*fade);
}
@end

@vs spray_vs
@include_block air
@include_block pond_common
layout(location=0) in vec4 originKind;
layout(location=1) in vec4 attributes;
layout(location=2) in vec4 goFloor;
layout(binding=13) uniform texture2D puddleMap;
layout(binding=3) uniform sampler airRepeat;
out vec2 fogUV;
out vec2 curtain;
void main(){
    across=quadCorner();
    fogUV=vec2(0);
    curtain=vec2(0);
    lighting=vec3(0);
    gl_Position=vec4(2,2,2,1);
    vec3 p=originKind.xyz;
    float kind=originKind.w,seed=attributes.w;
    float t=eyeTime.w;
    float dist=length(p-eyeTime.xyz);
    if(dist<.2)return;
    if(kind<1.5){
        float size=attributes.z,opacity=attributes.y,k=attributes.x;
        if(kind<.5){
            float age=t-k;
            k=age/1.25;
            if(k>=1.0 || k<0.0)return;
            p+=goFloor.xyz*(1.0-exp(-2.2*age))/2.2+vec3(gust.zw*.5*age,-.35*age*age);
            size=.09+1.10*sqrt(k);
        }
        if(inside(p))return;
        vec4 c=project(p);
        if(c.w<.45)return;
        float angle=seed*6.28+k*.8;
        vec2 r=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*across;
        c.xy+=r*size*vec2(camRight.w,camFront.w);
        gl_Position=c;
        fogUV=vec2(2.0+seed,t);
        lighting=(airLight(p)+vec3(.028,.035,.045))*opacity*pow(1.0-k,1.5)*smoothstep(0.0,.09,k)
                *smoothstep(.45,2.2,dist)*exp(-dist*.018);
        return;
    }
    if(kind<2.5){
        float age=attributes.x;
        if(age<0.0){
            float rope=attributes.y>5.0?.012*attributes.y*(1.0+.3*sin(t*31.0+seed*60.0)):.006+.012*attributes.z*attributes.z;
            stroke(p-vec3(0,0,rope),vec3(motion.yz,-rope*60.0),.00175,1.0/60.0,4.0*exp(-dist*.06));
        }else{
            vec2 drift=vec2(seed-.5,.3*seed-.15)+gust.zw*.11;
            p+=vec3(drift*age,-4.905*age*age);
            stroke(p,vec3(drift,-9.81*age),.0018+.0006*seed,1.0/60.0,5.0*exp(-dist*.06));
        }
        return;
    }
    float age=t-attributes.x;
    float speed=min(22.0,attributes.y);
    bool foot=kind>3.5;
    vec3 h=noise3(uint(1048576.0*seed));
    vec4 land=field(p.xy);
    Puddles poolUV=puddles(p.xy);
    float low=mix(textureLod(sampler2D(puddleMap,airRepeat),poolUV.a,0.0).r,
                  textureLod(sampler2D(puddleMap,airRepeat),poolUV.b,0.0).r,poolUV.mix_);
    float pool=smoothstep(-.65,.6,poolLevel(low,.42,land.z>.35,false,0.0)+gutterAt(land.z));
    if(seed>.18+.82*pool)return;
    vec2 dir=normalize(goFloor.xy+.0001),side=vec2(dir.y,-dir.x);
    vec3 go;
    if(foot){
        vec2 outDir=vec2(cos(6.28*h.x),sin(6.28*h.x));
        go=vec3(outDir*(.35+.9*h.y)+dir*.35,(.45+1.15*h.z*h.z)*(.6+.7*pool));
        p+=vec3(outDir*.06,.004);
    }else if(pool>.5 && h.x<.72){
        vec2 outDir=side*(seed<.5?-1.0:1.0);
        go=vec3(outDir*speed*(.16+.34*h.y)+dir*speed*(.1+.25*h.z),speed*(.07+.17*h.y*(.4+.6*h.z))+.3);
        p+=vec3(outDir*.10,.02);
    }else{
        float a=.25+h.y;
        go=vec3(dir*speed*.45*(1.0-cos(a))-dir*.4+side*(h.x-.5)*(.8+.05*speed),speed*.33*sin(a));
        p+=vec3(-dir*.31*sin(a),.31*(1.0-cos(a))+.01);
    }
    float drag=exp(-1.4*age);
    p+=go*(1.0-drag)/1.4-vec3(0,0,4.905*age*age*(1.0-.3*age));
    if(p.z<goFloor.w-.02)return;
    stroke(p,go*drag-vec3(0,0,9.81*age),.001+.0016*h.z,.009,(4.0+6.0*h.x)*exp(-dist*.03));
}
@end
@fs rain_fs
in vec2 across;
in vec3 lighting;
in vec2 fogUV;
in vec2 curtain;
layout(binding=9) uniform texture2D steamNoise;
layout(binding=1) uniform sampler cloudRepeat;
out vec4 color;
void main(){
    if(fogUV.x<0.0){
        float x=across.x,y=across.y*.5+.5;
        float k;
        if(fogUV.x> -1.5){
            vec2 glint=across-vec2(.25,.35);
            k=(1.0-smoothstep(.55,1.0,dot(across,across)))*(.85+2.6*exp(-9.0*dot(glint,glint)));
        }else if(fogUV.x> -2.5){
            vec2 lip=vec2(x,(y-.70)/.3);
            float a=atan(lip.y,x+.00001);
            float broken=.55+.45*sin(a*3.0+fogUV.y)*sin(a*5.0+fogUV.y*1.9);
            float r=length(lip),line=(r-.86)/max(.13,fwidth(r));
            k=exp(-line*line)*(.12+1.35*broken*broken)+.10*(1.0-smoothstep(.5,.82,abs(x)));
        }else if(fogUV.x> -3.5){
            float a=x/(1.0-.7*smoothstep(0.0,.7,y)+.10*sin(y*14.0+fogUV.y));
            k=max(0.0,1.0-a*a)*(1.0-.8*y);
        }else{
            float a=atan(across.y,x+.00001);
            k=pow(.5+.5*sin(a*7.0+fogUV.y+sin(a*2.0)),3.0)*(1.0-smoothstep(.34,1.0,length(across)));
        }
        color=vec4(lighting*k,1);
    }else if(fogUV.x>5.5){
        // Integrate narrow streaks at their pixel footprint. Seed each
        // column independently so the spray never forms a regular lattice.
        vec2 uv=curtain*vec2(15.,1.8);
        uv.y+=fract(floor(uv.x)*.618034+fogUV.y);
        vec3 n=fract(floor(uv).xyx*vec3(.1031,.1030,.0973));
        n+=dot(n,n.yzx+33.33);
        vec3 id=fract((n.xxy+n.yzz)*n.zyx);
        vec2 d=fract(uv)-(.2+.60*id.xy);
        float r=clamp(fwidth(curtain.x)*10.5,.067,.36);
        float fine=exp(-d.x*d.x/(r*r)-d.y*d.y*110.)*(.13/r)*id.z*id.z;
        float edges=1.0-smoothstep(.25,1.,dot(across,across));
        float mist=textureLod(sampler2D(steamNoise,cloudRepeat),curtain*vec2(.063,.019)+fogUV.y,0.0).b;
        color=vec4(lighting*edges*(fine*(.25+mist)+.008*mist),1.);
    }else if(fogUV.x>3.5){
        float y=across.y*.5+.5;
        vec2 uv=across*vec2(.22,.15)+fogUV.x;
        float time=fogUV.y;
        float v=textureLod(sampler2D(steamNoise,cloudRepeat),uv+vec2(.02,.13)*time,0.0).b;
        float m=textureLod(sampler2D(steamNoise,cloudRepeat),uv*vec2(4.1,.9)+vec2(.07,.48)*time,0.0).b;
        float veil=exp(-across.x*across.x*5.5)*smoothstep(0.0,.78,y)*(1.0-smoothstep(.83,1.0,y));
        color=vec4(lighting*veil*(.08+v*m),1);
    }else if(fogUV.x>0.0){
        float body=max(0.0,1.0-dot(across,across));
        bool low=fogUV.x<2.0;
        vec2 uv=across*(low?vec2(.42,.13):vec2(.17))+fogUV.x*vec2(7.3,3.9);
        float n=textureLod(sampler2D(steamNoise,cloudRepeat),uv+vec2(.02,-.07)*fogUV.y,0.0).b;
        float m=textureLod(sampler2D(steamNoise,cloudRepeat),uv*2.3+vec2(-.03,-.07)*fogUV.y+n*.12,0.0).b;
        float k=body*body*smoothstep(.30,.74,n*.62+m*.38+.22*body);
        if(low)k*=smoothstep(-.32,.1,across.y)*exp(-max(.0,across.y)*1.5);
        color=vec4(lighting*k,1);
    }else if(lighting.r<0.0) color=vec4(-lighting*.022*exp(-dot(across,across)*6.0),1);
    else {
        // Soft transverse point-spread profile with a brief bright leading
        // edge and a fainter tail during the shutter interval.
        float y=across.y;
        float edge=1.0-smoothstep(.54,1.0,abs(y));
        float peak=exp(-14.0*(y+.42)*(y+.42));
        float optical=exp(-3.4*across.x*across.x)*edge*(.60+.66*peak-.12*y);
        color=vec4(lighting*optical,1);
    }
}
@end
@program rain rain_vs rain_fs
@program spray spray_vs rain_fs

// Match the native film path. Cap hot samples only on the first reduction,
// then reconstruct the six weighted levels from coarse to fine.
@fs down_fs
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform blur_frame { vec4 scale; };
in vec2 screen;
out vec4 color;
vec3 sourceAt(vec2 p){
    vec3 v=texture(sampler2D(sheet,linearSampler),p).rgb;
    return scale.w>.5?min(v,vec3(40.)):v;
}
void main(){
    vec2 uv=vec2(screen.x,screen.y*scale.z)*.5+.5;
    vec2 d=scale.xy, other=vec2(d.x,-d.y);
    vec3 corners=sourceAt(uv-d)+sourceAt(uv+d)+sourceAt(uv-other)+sourceAt(uv+other);
    color=vec4(.25*sourceAt(uv)+.1875*corners,1);
}
@end
@program down fullscreen down_fs

@fs restore_fs
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform reconstruct_frame { vec4 stepUV; vec4 weights; };
in vec2 screen;
out vec4 color;
vec3 bloomSample(vec2 p){
    return texture(sampler2D(sheet,linearSampler),p).rgb;
}
void main(){
    vec2 uv=vec2(screen.x,screen.y*stepUV.z)*.5+.5;
    vec2 a=vec2(stepUV.x,0.), b=vec2(0.,stepUV.y);
    vec3 nearAxis=bloomSample(uv-a)+bloomSample(uv+a)+bloomSample(uv-b)+bloomSample(uv+b);
    vec3 corners=bloomSample(uv-a-b)+bloomSample(uv+a+b)+bloomSample(uv-a+b)+bloomSample(uv+a-b);
    color=vec4((4.*bloomSample(uv)+2.*nearAxis+corners)*(weights.x/16.),weights.y);
}
@end
@program restore_bloom fullscreen restore_fs

@fs film_fs
@include_block randoms
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D glow1;
layout(binding=2) uniform texture3D response;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform lens_frame {
    vec4 lens; // time, origin, width, height
    vec4 pad;  // normalized thumbstick origin + current position
    vec4 held;
    vec4 picture;
};
in vec2 screen;
out vec4 color;
void main(){
    vec2 uv=vec2(screen.x,screen.y*lens.y)*.5+.5;
    vec3 c=texture(sampler2D(sheet,linearSampler),uv).rgb;
    if(held.z>0.){
        vec2 delta=abs(vec2(screen.x,-screen.y)*.5+.5-held.xy)-held.zw*.5;
        float radius=smoothstep(.08,.42,length(max(delta,vec2(0.))*vec2(lens.z/lens.w,1.)));
        if(picture.z>.5){
            // The existing full-color bloom pyramid gives a soft defocus
            // without twelve more scene samples per mobile background pixel.
            vec3 soft=textureLod(sampler2D(glow1,linearSampler),uv,0.).rgb;
            c=mix(c,soft,radius*.85);
        }else if(radius>.01){
            float a=noise1(uint(gl_FragCoord.x)+uint(gl_FragCoord.y)*4099u)*6.283;
            for(int i=0;i<12;i++){
                a+=2.39996;
                vec2 d=.0105*radius*sqrt((float(i)+.5)/12.)*vec2(cos(a)*lens.w/lens.z,sin(a));
                c+=min(textureLod(sampler2D(sheet,linearSampler),uv+d,0.).rgb,vec3(6.));
            }
            c/=13.;
        }
    }
    vec3 glow=texture(sampler2D(glow1,linearSampler),uv).rgb;
    if(picture.y>.5){
        // A stable frosted backdrop from the retained HDR frame.
        vec2 d=vec2(5.)/lens.zw;
        c=(texture(sampler2D(glow1,linearSampler),uv-d).rgb+
           texture(sampler2D(glow1,linearSampler),uv+d).rgb+
           texture(sampler2D(glow1,linearSampler),uv+d*vec2(1,-1)).rgb+
           texture(sampler2D(glow1,linearSampler),uv+d*vec2(-1,1)).rgb)*.25;
    }
    c=mix(c,glow,.085)*(1.0-.125*dot(screen,screen));
    uvec2 px=uvec2(gl_FragCoord.xy);
    float g=noise1(px.x+px.y*4099u+uint(lens.x*24.0)*7919u)
           +noise1(px.x*3u+px.y*8191u+uint(lens.x*24.0)*104729u)-1.0;
    c=c*picture.x*(1.0+g*.022)+g*.0006;
    vec3 e=(log2(max(c,vec3(1e-6)))+11.0)/17.0;
    e=clamp(e,0.0,1.0)*(47.0/48.0)+.5/48.0;
    vec3 result=texture(sampler3D(response,linearSampler),e).rgb;
    result+=(noise1(px.x*7u+px.y*5003u)-.5)/255.0;
    if(pad.x>=0.0){
        vec2 measure=lens.zw/min(lens.z,lens.w);
        vec2 top=vec2(screen.x,-screen.y)*.5+.5;
        float r=length((top-pad.xy)*measure);
        float k=length((top-pad.zw)*measure);
        float edge=1.0-smoothstep(.0006,.0026,abs(r-.14));
        result*=1.0-.2*(1.0-smoothstep(.135,.14,r));
        result=mix(result,vec3(.98,.92,.83),.36*edge+.48*(1.0-smoothstep(.041,.044,k)));
    }
    color=vec4(result,1);
}
@end
@program film fullscreen film_fs

@vs city_vs
@include_block vertex_frame
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec2 uv;
layout(location=3) in vec2 lightUV;
out vec3 world;
out vec3 surface;
out vec2 coord;
out vec2 lightCoord;
void main(){
    world=position; surface=normal.xyz; coord=uv;
    lightCoord=lightUV;
    gl_Position=project(world);
}
@end
@fs block_fs
@include_block sky_light
@include_block headlights
layout(binding=1) uniform block_material {
    vec4 blockEye;
    vec4 tint;
    vec4 roughness;
    vec4 info;
    vec4 flags;
};
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D albedo;
layout(binding=2) uniform texture2D normals;
layout(binding=3) uniform texture2D horizon;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform sampler repeatSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
in vec2 lightCoord;
out vec4 color;

vec3 windowLight(vec3 n,vec3 view){
    vec2 grid=vec2(coord.x,1.0-coord.y);
    vec2 slot=floor(grid);
    vec3 dir=vec3(dot(view,normalize(cross(vec3(0,0,1),n))),view.z,max(.001,-dot(view,n)));
    vec3 origin=vec3(fract(grid)*vec2(1,.75),0);
    vec3 edge=step(vec3(0),dir)*vec3(1,.75,1);
    vec3 t=(edge-origin)/(dir+mix(vec3(-.0001),vec3(.0001),step(vec3(0),dir)));
    vec3 hit=origin+dir*min(min(t.x,t.y),t.z);
    vec2 uv=clamp((hit.xy*vec2(1,1.333333)-.5)/(1.0+hit.z)+.5,.007,.993);
    vec2 tex=(vec2(mod(slot.x,8.0),floor(slot.x*.125))+vec2(uv.x,1.0-uv.y))*.125;
    vec3 c=textureLod(sampler2D(albedo,linearSampler),tex,0.0).rgb;
    return (c*c+c*.35)*max(.012,slot.y*.30);
}
void main(){
    if(flags.z<0.0 && world.z<flags.w+.005)discard;
    if(world.x> -4.4 && world.x<7.8 && world.y>.70 && world.y<6.0 && abs(world.z-.16)<.04)discard;
    vec4 lm=texture(sampler2D(sheet,linearSampler),lightCoord);
    vec3 lit=radiance(lm.rgb);
    int kind=int(tint.w+.5);
    vec3 n=normalize(surface+vec3(.00001));
    vec3 v=normalize(blockEye.xyz-world);
    vec4 tex=texture(sampler2D(albedo,repeatSampler),coord);
    vec4 shape=texture(sampler2D(normals,repeatSampler),coord);
    if(flags.x<.5)tex=vec4(1);
    if(flags.y<.5)shape=vec4(.5,.5,.52,1);
    float nv=clamp(abs(dot(v,n)),0.0,1.0);
    vec3 c;
    if(kind==6)c=lit;
    else if(kind==4)c=windowLight(n,-v);
    else if(kind==3)c=(flags.x>.5 && info.x>0.0)?tex.rgb*info.x:tint.rgb*(.55+.45*sqrt(nv));
    else if(kind==5){
        vec3 r=reflect(-v, n);
        vec3 sky=skyTone(textureLod(sampler2D(horizon,linearSampler),skyUV(r),0.0).rgb);
        if(forwardCar.w>.5 && flags.z>0.0 && distance(blockEye.xyz,world)<48.0)
            sky=localReflection(world,r,.045,sky);
        c=(sky+.003)*(.13+.87*pow(1.0-nv,4.0));
    } else {
        if(kind==1 && tex.a<.5)discard;
        vec3 base=tex.rgb*tint.rgb;
        float rough=clamp(mix(roughness.x,roughness.y,shape.b)+lm.a-.5,.03,1.0);
        vec2 bump=(shape.rg*2.0-1.0)*roughness.w;
        float grain=clamp(1.0+dot(bump,vec2(.62,.8)),.45,1.55);
        float fresnel=pow(1.0-nv,4.0);
        vec3 env=vec3(.012,.019,.026)+lit*.15;
        if(forwardCar.w>.5 && flags.z>0.0 && distance(blockEye.xyz,world)<28.0 &&
           (roughness.z>.5 || (rough<.24 && fresnel>.08))){
            vec3 ray=reflect(-v,normalize(n+vec3(bump*.03,0)));
            env=mix(env,min(vec3(3),localReflection(world,ray,rough,env)),.60);
        }
        c=base*grain*(lit+vec3(.003,.005,.008))+
          env*(.055+fresnel+.25*roughness.z)*(1.0-rough*.73);
        c+=base*info.x;
        c+=beam(world)*(base+.018)*(.28+.72*abs(dot(n,forwardCar.xyz)));
    }
    color=vec4(kind==5 ? c:haze(c,world,blockEye.xyz),1);
}
@end
@program city city_vs block_fs

// Positions in phone space, in metres. The glass plane is y=0. Flip the
// offscreen projection on GL so the overlay always reads from top left.
@vs grip_vertex
layout(location=0) in vec3 point;
layout(location=1) in float material;
layout(binding=0) uniform grip_frame {
    vec4 projection;
    vec4 offset;
};
out float distanceToGlass;
void main(){
    vec2 q=point.xz*projection.xy+offset.xy;
    gl_Position=vec4(q.x,q.y*projection.w,0.,projection.z+point.y);
    distanceToGlass=point.y+material;
}
@end
@fs grip_fragment
in float distanceToGlass;
out vec4 color;
void main(){
    if(distanceToGlass>0.)discard;
    color=vec4(1.);
}
@end
@program grip_mask grip_vertex grip_fragment
