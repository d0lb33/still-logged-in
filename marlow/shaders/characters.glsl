@include local_rays.glsl
@include cabin_windows.glsl
// Actors share the scene depth buffer and the street's HDR film curve.
// All mesh coordinates, even the groom and the eye domes, are in metres.
@block actor_transform
layout(binding=0) uniform actor_pose {
    vec4 eyeTime;
    vec4 camRight;
    vec4 camFront;
    vec4 camUp;
    vec4 frameX;
    vec4 frameY;
    vec4 frameZ;
    vec4 bendX;
    vec4 bendY;
    vec4 bendZ;
    vec4 posture; // breath, lateral and longitudinal inertia, shiver
    vec4 mode;    // head/body/hand/rim, seated, pixel angle, mirror plane
    vec4 lenses[2]; // world-space optical centers, aperture radius
    vec4 airSH[9]; // angular radiance in bind space, vertex count in [0].w
    vec4 lensAxis;  // lens normal, signed diopters
};
@end
@block skin_transfer
layout(binding=12) uniform texture2D transferMap;
layout(binding=1) uniform sampler transferSampler;
vec4 transferAt(int i){
    return texelFetch(sampler2D(transferMap,transferSampler),ivec2(i&1023,i>>10),0);
}
// The artist's visibility integral is in the unposed head frame.
void tissue(float openSky,float pair,out vec4 tissueMask,out vec4 incident){
    float packedMask=round(pair*65535.);
    tissueMask=vec4(mod(packedMask,256.)/255.,floor(packedMask/256.)/255.,0.,openSky);
    incident=vec4(airSH[0].rgb*.282095*openSky,0.);
    if(float(gl_VertexIndex)<airSH[0].w){
        int i=gl_VertexIndex*5;
        vec4 a=transferAt(i),b=transferAt(i+1),c=transferAt(i+2);
        vec3 e=airSH[8].rgb*c.x;
        for(int j=0;j<4;++j)e+=airSH[j].rgb*a[j]+airSH[4+j].rgb*b[j];
        incident=vec4(max(e,vec3(0.)),c.y);
        tissueMask.zw=c.zw;
    }
}
vec2 skinUV(vec2 uv,float mat){
    return vec2(uv.x,mat==2.?.8+.2*uv.y:.8*uv.y);
}
@end
@vs actor_vs
@include_block actor_transform
@include_block skin_transfer
layout(location=0) in vec3 vertex;
layout(location=1) in vec3 axis;
layout(location=2) in vec4 tex;
layout(location=3) in vec2 feel;
out vec3 world;
out vec3 normal;
out vec3 home;
out vec4 localLight;
out vec2 tissueData;
out vec4 skinTangent;
out vec3 bindPoint;
out vec3 headPos;
out vec4 surface;
flat out float material;
void main(){
    vec3 p=vertex;
    vec3 n=axis;
    if(mode.x==0. || mode.x==3.){
        mat3 bend=mat3(bendX.xyz,bendY.xyz,bendZ.xyz);
        float weight=mode.x==0. ? min(1.,abs(tex.w)) : (tex.z<30. ? 1. : smoothstep(.12,.90,tex.w));
        p=mix(p,bend*p+vec3(bendX.w,bendY.w,bendZ.w),weight);
        n=mix(n,bend*n,weight);
    }else if(mode.x==1.){
        // Identical spring and breath displacement to the Swift cabin.
        float lift=mode.y>.5 ? 0. : .49;
        vec3 chest=(p-(mode.y>.5 ? vec3(-.36,.33,.88) : vec3(.03,-.02,1.37)))/vec3(.2,.2,.17);
        float up=smoothstep(.58+lift,1.04+lift,p.z);
        up*=smoothstep(.02,.24,distance(p,vec3(-.654,.285,1.207)));
        float b=exp(-dot(chest,chest))*(1.-smoothstep(.27,.43,p.y));
        p+=vec3((posture.y+posture.w)*up,posture.z*up-.0055*posture.x*b,posture.x*(.002*up+.0022*b));
    }
    mat3 basis=mat3(frameX.xyz,frameY.xyz,frameZ.xyz);
    home=vertex;
    headPos=p;
    vec4 masks=vec4(0.,feel.y,0.,feel.x);
    localLight=vec4(0.);
    skinTangent=vec4(0.);
    bindPoint=vertex;
    if(mode.x==0. && (tex.z==0. || tex.z==2.)){
        tissue(feel.x,feel.y,masks,localLight);
        if(float(gl_VertexIndex)<airSH[0].w){
            vec4 t=transferAt(gl_VertexIndex*5+3);
            bindPoint=transferAt(gl_VertexIndex*5+4).xyz;
            mat3 bend=mat3(bendX.xyz,bendY.xyz,bendZ.xyz);
            skinTangent=vec4(basis*mix(t.xyz,bend*t.xyz,min(1.,abs(tex.w))),t.w);
        }
    }
    if(tex.z==47.){
        vec2 xy=vec2(mod(feel.y,2048.),mod(floor(feel.y/2048.),2048.))/1023.-1.;
        vec3 up=vec3(xy,(feel.y>=4194304.?-1.:1.)*sqrt(max(0.,1.-dot(xy,xy))));
        localLight.xyz=basis*mix(up,mat3(bendX.xyz,bendY.xyz,bendZ.xyz)*up,min(1.,abs(tex.w)));
    }
    tissueData=masks.xz;
    world=basis*p+vec3(frameX.w,frameY.w,frameZ.w);
    normal=basis*n;
    material=tex.z;
    surface=vec4(tex.xy,masks.wy);
    // Thin-lens displacement applies only to facial geometry behind the
    // lenses. Keep the original world position for lighting and occlusion.
    vec3 rel=world-eyeTime.xyz;
    if(mode.x==0. && lensAxis.w!=0. && (tex.z<19. || (tex.z>=47. && tex.z<=49.)) && camUp.w>0.){
        float den=dot(rel,lensAxis.xyz);
        if(abs(den)>1e-6)for(int i=0;i<2;i++){
            vec3 center=lenses[i].xyz-eyeTime.xyz;
            float t=dot(center,lensAxis.xyz)/den;
            if(t>0. && t<1.){
                vec3 radius=t*rel-center;
                float mask=1.-smoothstep(lenses[i].w-.003,lenses[i].w,length(radius));
                rel+=radius*(lensAxis.w*(1.-t)*length(rel)*mask);
            }
        }
    }
    if(camUp.w<0.)rel.z=2.*mode.w-world.z-eyeTime.z;
    float z=dot(rel,camFront.xyz);
    // Near-eye holds get their own short slice of depth, preserving self occlusion.
    float depth=mode.x==2. ? .20*z-.011 : z-.045;
    gl_Position=vec4(dot(rel,camRight.xyz)*camRight.w,dot(rel,camUp.xyz)*camFront.w,depth,z);
}
@end

@block actor_lights
layout(binding=1) uniform actor_light {
    vec4 viewer;     // time in w
    vec4 source;     // local key position and power
    vec4 tint;       // local key colour, presence of roof
    vec4 panel;      // reflected screen or dash light
    vec4 bounce;     // colour of reflected light, first-person
    vec4 lamps[2];   // closest real streetlights
    vec4 finish;     // dampness, glasses, reduced quality, contact photo
    vec4 studioAmbient; // isolated studio ambient and lighting rig+1
    vec4 shadeX[2],shadeY[2],shadeZ[2],shadeMeta[2],shadowInfo;
    vec4 emitter[4],powerRGB[4]; // centre/radius, RGB intensity/exterior
    vec4 rig; // direct count, UV diffusion enabled
    vec4 carX,carY,carZ;
    vec4 city; // local ray tracing, passenger, door opening, dome brightness
    vec4 environment[9]; // incident radiance in world coordinates
    vec4 mouth[8]; // Lip margin in world space. First three w lanes hold face forward.
    vec4 dye; // linear strand pigment and longitudinal roughness
    vec4 gaze[6];
    vec4 crease;    // brow lift, frown, squint and smile
    vec4 play;       // torch, phone, mirror sign and height
};
@end

@block sky_response
vec3 surround(vec3 d){
    vec3 e=environment[0].xyz*.282095;
    e+=.85*.488603*(environment[1].xyz*d.y+environment[2].xyz*d.z+environment[3].xyz*d.x);
    e+=.55*(1.092548*(environment[4].xyz*d.x*d.y+environment[5].xyz*d.y*d.z+environment[7].xyz*d.x*d.z)
        +.315392*environment[6].xyz*(3.*d.z*d.z-1.)+.546274*environment[8].xyz*(d.x*d.x-d.y*d.y));
    return max(vec3(0.),e);
}
@end
@block beam_light
@include_block actor_lights
layout(binding=9) uniform texture2D faceShade;
layout(binding=10) uniform texture2D otherShade;
layout(binding=0) uniform sampler actorLinear;
float sat(float x){return clamp(x,0.,1.);}
@include_block cabin_windows
mat3 cabinAxes(){return transpose(mat3(carX.xyz,carY.xyz,carZ.xyz));}
vec3 cabinPoint(vec3 p){return cabinAxes()*(p-vec3(carX.w,carY.w,carZ.w));}
struct Ray { vec3 l; vec3 energy; float size; };
Ray lampAt(int i,vec3 p){
    vec3 d=emitter[i].xyz-p;
    float r2=max(dot(d,d),.0001);
    vec3 dir=d*inversesqrt(r2);
    float radius=emitter[i].w*inversesqrt(r2),visibility=1.;
    if(city.y>.5 && powerRGB[i].w>.5){
        // Sample the actual pane per surface point. The edge of a pillar
        // can now cross a cheek while leaving the other eye in the light.
        float pane=throughPane(cabinPoint(p),cabinAxes()*dir,.015+.35*radius,city.z).w;
        visibility=mix(.14,1.,pane);
    }
    return Ray(dir,powerRGB[i].rgb*visibility/r2,radius);
}
float depthAt(int k,vec2 uv){
    uv=clamp(uv,.001,.999);
    vec2 d=k==0?textureLod(sampler2D(faceShade,actorLinear),uv,0.).rg:
                textureLod(sampler2D(otherShade,actorLinear),uv,0.).rg;
    return (d.x+d.y/255.-.5)*.6;
}
// Blocker search and a contact-hardening disc. Depth is relative to the
// head centre in metres, with perspective from the actual emitter.
vec2 occlusion(int k,vec3 p,float nl,float size,float openSky,int taps){
    if(float(k)>=shadowInfo.x)return vec2(openSky,.03);
    vec4 q=vec4(p,1.);
    float z=dot(shadeZ[k],q),scale=shadeMeta[k].x/max(.01,shadeMeta[k].x+z);
    vec2 uv=vec2(dot(shadeX[k],q),dot(shadeY[k],q)*shadowInfo.y)*scale*.5+.5;
    if(any(greaterThan(abs(uv-.5),vec2(.498))))return vec2(1.,.03);
    float thick=max(0.,z-depthAt(k,uv)+.0004);
    float angle=6.283*fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    vec2 ring=vec2(cos(angle),sin(angle));
    mat2 turn=mat2(-.73737,.67549,-.67549,-.73737);
    float texel=shadeMeta[k].y,wide=scale*2.4;
    float reach=clamp(size*.03*wide,2.*texel,14.*texel);
    float hold=0.,count=0.;
    for(int i=0;i<5;i++){
        float h=z-depthAt(k,uv+ring*(reach*sqrt((float(i)+.5)/5.)));
        if(h>.0009){hold+=h;count+=1.;}
        ring=turn*ring;
    }
    if(count==0.)return vec2(1.,thick);
    float radius=clamp(.5*size*wide*hold/count,.9*texel,26.*texel);
    float bias=.00048+(.00048+.15*radius/wide)*(1.-sat(nl));
    float seen=0.;
    for(int i=0;i<12;i++){
        if(i>=taps)break;
        vec2 offset=ring*sqrt((float(i)+.5)/float(taps))*radius;
        seen+=smoothstep(-.00020,.00020,depthAt(k,uv+offset)-z+bias);
        ring=turn*ring;
    }
    return vec2(seen/float(taps),thick);
}
vec3 throughSkin(float thickness){
    vec3 r=thickness*1000./vec3(3.2,1.05,.52);
    return exp(-r*r)*vec3(1.,.62,.45);
}
@end

@vs skin_flat
@include_block actor_transform
@include_block skin_transfer
layout(location=0) in vec3 vertex;
layout(location=1) in vec3 axis;
layout(location=2) in vec4 tex;
layout(location=3) in vec2 feel;
out vec3 headPoint;
out vec3 skinPosition;
out vec3 skinNormal;
out vec4 skinMask;
out vec4 skylight;
void main(){
    float weight=min(1.,abs(tex.w));
    mat3 bend=mat3(bendX.xyz,bendY.xyz,bendZ.xyz);
    mat3 basis=mat3(frameX.xyz,frameY.xyz,frameZ.xyz);
    headPoint=mix(vertex,bend*vertex+vec3(bendX.w,bendY.w,bendZ.w),weight);
    skinPosition=basis*headPoint+vec3(frameX.w,frameY.w,frameZ.w);
    skinNormal=basis*mix(axis,bend*axis,weight);
    tissue(feel.x,feel.y,skinMask,skylight);
    vec2 xy=skinUV(tex.xy,tex.z)*2.-1.;
    gl_Position=vec4(xy.x,xy.y*mode.w,.5,1.);
    if(tex.z!=0. && tex.z!=2.)gl_Position=vec4(3.,3.,3.,1.);
}
@end
@fs skin_gather
@include_block beam_light
in vec3 headPoint;
in vec3 skinPosition;
in vec3 skinNormal;
in vec4 skinMask;
in vec4 skylight;
layout(location=0) out vec4 irradiance;
layout(location=1) out vec4 metric;
void main(){
    vec3 n=normalize(skinNormal),e=skylight.rgb;
    for(int i=0;i<int(rig.x);i++){
        Ray ray=lampAt(i,skinPosition);
        float nl=dot(n,ray.l);
        if(nl<=0. && skinMask.x<=.001)continue;
        vec2 a=occlusion(i,headPoint,nl,ray.size,skinMask.w,6);
        e+=ray.energy*(sat(nl)*a.x*(1.-.8*skylight.w)+.8*skinMask.x*sat(.35-nl)*throughSkin(a.y));
    }
    irradiance=vec4(e,1.);
    // Millimetres per texel, on the deformed face, in each UV direction.
    metric=vec4(length(dFdx(headPoint))*1000.,length(dFdy(headPoint))*1000.,0.,1.);
}
@end
@program skin_light skin_flat skin_gather

@vs spread_vs
layout(binding=0) uniform spread_axis { vec4 direction; };
out vec2 here;
flat out vec2 axis;
void main(){
    here=vec2((gl_VertexIndex<<1)&2,gl_VertexIndex&2);
    axis=direction.xy;
    gl_Position=vec4((here*2.-1.)*vec2(1.,direction.z),.5,1.);
}
@end
@fs spread_fs
layout(binding=0) uniform texture2D irradianceMap;
layout(binding=1) uniform texture2D metricMap;
layout(binding=0) uniform sampler spreadSampler;
in vec2 here;
flat in vec2 axis;
out vec4 color;
void main(){
    vec4 mid=textureLod(sampler2D(irradianceMap,spreadSampler),here,0.);
    if(mid.a<.004){color=vec4(0.);return;}
    float mm=max(.05,dot(axis,textureLod(sampler2D(metricMap,spreadSampler),here,0.).rg));
    vec2 stride=axis/(vec2(textureSize(sampler2D(irradianceMap,spreadSampler),0))*mm);
    vec3 weight=vec3(1.42,1.20,1.10)*.24,sum=mid.rgb*weight;
    // Integrate two Gaussians per wavelength. Alpha measures chart coverage,
    // so unoccupied texels cannot form black seams at the ears or eyelids.
    for(int i=1;i<=7;i++){
        float t=float(i)/7.,r=(float(i)-.35)*.657*(.45+.55*t);
        vec3 w=(exp(-.5*r*r/vec3(.36,.055,.020))+
            vec3(.42,.20,.10)*exp(-.5*r*r/vec3(3.6,.55,.16)))*.657*(.45+1.1*t);
        vec2 a=here+stride*r,b=here-stride*r;
        vec4 pair=textureLod(sampler2D(irradianceMap,spreadSampler),a,0.)*float((a.y<.8)==(here.y<.8))
                 +textureLod(sampler2D(irradianceMap,spreadSampler),b,0.)*float((b.y<.8)==(here.y<.8));
        sum+=pair.rgb*w;
        weight+=pair.a*w;
    }
    color=vec4(sum/weight,1.);
}
@end
@program skin_spread spread_vs spread_fs

@fs actor_fs
@include_block local_rays
@include_block beam_light
@include_block sky_response
layout(binding=0) uniform texture2DArray actorMaps;
layout(binding=1) uniform texture2D contactAtlas;
layout(binding=11) uniform texture2D scattered;
layout(binding=2) uniform texture2D faceColor;
layout(binding=3) uniform texture2D faceShape;
layout(binding=4) uniform texture2D neckColor;
layout(binding=5) uniform texture2D neckShape;
layout(binding=6) uniform texture2D irisMap;
layout(binding=7) uniform texture2D browFolds;
layout(binding=8) uniform texture2D smileFolds;
in vec3 world;
in vec3 normal;
in vec3 home;
in vec4 localLight;
in vec2 tissueData;
in vec4 skinTangent;
in vec3 bindPoint;
in vec3 headPos;
in vec4 surface;
flat in float material;
out vec4 color;

vec2 beadHash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.xx+q.yz)*q.zy);
}
vec3 relief(vec3 n,vec3 a,vec3 b,vec2 da,vec2 db,vec2 gradient){
    vec3 s=cross(b,n), t=cross(n,a);
    vec3 u=s*da.x+t*db.x, v=s*da.y+t*db.y;
    return normalize(n+(u*gradient.x+v*gradient.y)*inversesqrt(max(1e-18,max(dot(u,u),dot(v,v)))));
}
vec3 light(vec3 n,vec3 v,vec3 l,vec3 base,float rough,float gloss,float soft){
    float nl=dot(n,l);
    vec3 h=normalize(v+l);
    float nh=sat(dot(n,h));
    float fresnel=pow(1.-sat(dot(v,h)),5.);
    float spec=pow(nh,min(360.,2./(rough*rough)))*(.35+.075/(rough*rough));
    vec3 diffuse=base*max(0.,(nl+soft)/(1.+soft));
    return diffuse+gloss*(.05+.8*fresnel)*spec*sat(nl);
}
// The two rough skin lobes, water film and wavelength-dependent terminator
// from the original Skin.h, evaluated locally for the portable renderer.
float skinGloss(vec3 n,vec3 v,vec3 l,float rough,float size,float f0){
    vec3 h=normalize(l+v);
    float nh=sat(dot(n,h)),nl=sat(dot(n,l)),nv=sat(dot(n,v))+.02;
    float a=clamp(max(.003,rough*rough)+size*.3,.003,1.),k=rough*rough*.5;
    float d=nh*nh*(a*a-1.)+1.;
    float spec=f0+(1.-f0)*pow(1.-sat(dot(v,h)),5.);
    return nl*spec*a*a*.25/(d*d*mix(nv,1.,k)*mix(nl,1.,k));
}
float skinShine(vec3 n,vec3 v,vec3 l,float rough,float film,float size){
    // Surface oil and water fractionally cover the rougher skin below.
    // Do not add a full clear coat to every point on a damp face.
    float dry=.57*skinGloss(n,v,l,rough*.91,size,.025)+
              .43*skinGloss(n,v,l,min(1.,rough*1.42),size,.026);
    return mix(dry,skinGloss(n,v,l,.255,size,.022),film);
}
float envelope(float f0,float rough,float nv){
    vec4 r=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    return f0*(r.z-1.04*a)+1.04*a+r.w;
}
// Skin patterns live in millimetres on the undeformed head. They follow the
// rig through speech, without crossing UV islands or sliding with the camera.
float patchAt(vec3 p,vec3 radius){
    vec3 q=p/radius;
    return exp(-dot(q,q));
}
vec4 skinHash(vec4 x){
    x=fract(x*.1031);
    x*=x+33.33;
    return fract(x*(x+x));
}
float skinField(vec3 p){
    vec3 c=floor(p),u=fract(p);
    u=u*u*(3.-2.*u);
    vec4 i=dot(c,vec3(1.,37.,113.))+vec4(0.,1.,37.,38.);
    vec4 a=mix(skinHash(i),skinHash(i+113.),u.z);
    return mix(mix(a.x,a.y,u.x),mix(a.z,a.w,u.x),u.y)-.5;
}
struct Epidermis {vec3 tint;float oil;float lip;float recess;float lid;};
Epidermis regions(vec3 bind,float mm,vec3 albedo,vec3 localAvg,vec3 broadAvg,float wet){
    vec3 p=bind*1000.,q=vec3(abs(p.x),-p.y,p.z);
    float nose=patchAt(q-vec3(4.,22.,-30.),vec3(14.,19.,18.));
    float cheek=patchAt(q-vec3(42.,0.,-27.),vec3(20.,22.,18.));
    float brow=patchAt(q-vec3(16.,8.,37.),vec3(44.,18.,26.));
    float lid=patchAt(q-vec3(31.,0.,-10.),vec3(15.,11.,5.8));
    float lip=sat(wet+patchAt(q-vec3(7.,14.,-63.),vec3(16.,11.,8.5)));
    float fade=smoothstep(-55.,-18.,q.y);
    float pigment=skinField(p/11.+13.);
    float marbling=skinField(p/3.4+47.)*(1.-smoothstep(1.,3.,mm));
    float fleck=skinField(p/.88+5.)*(1.-smoothstep(.19,.65,mm));
    // Recover pigment differences at two scales from the original colour
    // plate. Bound the contrast at nostrils, hair roots and the vermilion edge.
    vec3 fine=clamp((albedo-localAvg)/(.026+localAvg),-.26,.22);
    vec3 mid=clamp((localAvg-broadAvg)/(.036+broadAvg),-.18,.18);
    vec3 tint=clamp(1.+fine*.52+mid*.46,vec3(.72),vec3(1.22));
    float vessel=(.65*cheek+.80*nose+.18*brow)*(1.+.75*pigment+.52*marbling);
    tint*=1.+vec3(.065,-.062,-.048)*vessel;
    tint*=1.+vec3(-.105,-.155,-.075)*lid*(1.+.55*marbling);
    tint*=1.+vec3(.10,.135,.16)*pigment+vec3(.095,.15,.17)*marbling+fleck*.10;
    tint*=1.+lip*vec3(.068,-.025,.035);
    float recess=sat(-dot(fine,vec3(.24,.64,.12))*3.);
    float oil=sat(.12+.72*nose+.46*brow+.14*cheek+.29*marbling+.22*fleck);
    return Epidermis(mix(vec3(1.),tint,fade),oil*fade,lip,recess,lid);
}
// Project an emitter onto the corneal reflection ray. A close softbox has
// a resolved silhouette. A moving point lamp needs a filtered subpixel footprint.
float catchlight(vec3 r,vec3 l,float radius,float footprint,bool panelLight){
    vec3 across=normalize(cross(l,abs(l.z)<.99?vec3(0.,0.,1.):vec3(0.,1.,0.)));
    vec2 d=vec2(dot(r,across),dot(r,cross(across,l)));
    float width=max(.002,footprint+radius*(panelLight?.135:.03));
    float size=max(radius*.58,.001);
    vec2 card=abs(d)*vec2(.88,1.36);
    float rim=panelLight?length(max(card-.68*size,vec2(0.)))+.68*size:length(d);
    float cover=1.-smoothstep(size-width,size+width,rim);
    return step(0.,dot(r,l))*cover*min(48.,.013/(size*size+width*width));
}
vec3 reflectedScene(vec3 p,vec3 d,float rough){
    vec3 soft=surround(d);
    if(studioAmbient.w==6.)return localPanorama(0.,d,min(4.,rough*5.))*(.24*studioAmbient.x);
    if(city.x<.5)return soft;
    float aperture=1.;
    if(city.y>.5){
        vec3 axis=cabinAxes()*d;
        aperture=throughPane(cabinPoint(p),axis,.015+.23*rough,city.z).w*.84;
        // The headliner hides the sky. The cloth roof and instrument panel
        // reflect the interior lights on their own sides of the horizon.
        soft*=mix(vec3(.38,.51,.56),vec3(.70,.52,.39),smoothstep(-.5,.5,axis.z));
        soft+=city.w*vec3(.10,.063,.032)*sat(axis.z);
        if(aperture<.01)return soft;
    }
    vec3 image=localReflection(p,d,rough,soft);
    return mix(soft,image,aperture*(1.-.55*rough));
}
float pill(vec2 point,vec2 halfSize,float radius,float aa){
    vec2 d=abs(point)-halfSize+radius;
    return 1.-smoothstep(-aa,aa,length(max(d,vec2(0.)))+min(max(d.x,d.y),0.)-radius);
}
// A second view of the call on the actual prop. Coordinates measured in
// screen widths preserve the circular portrait and round handset button.
vec3 handset(vec2 uv,vec2 du,vec2 dv){
    vec2 q=(uv-vec2(.5,0.))*vec2(1.,2.17);
    float aa=clamp(max(length(du),length(dv)),.003,.025);
    vec3 display=mix(vec3(.021,.023,.031),vec3(.004,.006,.010),uv.y);
    vec3 ink=vec3(.67,.50,.34);
    float bar=0.;
    for(int i=0;i<4;i++){
        float h=.009+float(i)*.005;
        bar+=pill(q-vec2(.176+float(i)*.025,.110-h),vec2(.007,h),.005,aa);
    }
    vec2 battery=q-vec2(.357,.085);
    float cell=pill(battery,vec2(.057,.024),.009,aa)-pill(battery,vec2(.046,.014),.003,aa);
    display+=bar*ink*.52+vec3(.68,.045,.012)*(cell+pill(battery+vec2(.036,0.),vec2(.006,.013),.003,aa));
    display+=.57*ink*pill(q-vec2(0.,2.105),vec2(.178,.007),.007,aa);
    if(play.y>.5){
        bool live=play.y>1.5;
        vec2 avatar=(q-vec2(0.,.563))/.205;
        vec2 crop=clamp(avatar*.5+.5,.003,.997);
        vec3 picture=textureGrad(sampler2D(contactAtlas,actorLinear),
                                 (vec2(2.,0.)+crop)/3.,du*vec2(.813,1.764),dv*vec2(.813,1.764)).rgb;
        picture=pow(picture,vec3(2.1))*ink;
        if(finish.w<.5){
            float head=1.-smoothstep(.31,.35,length(avatar+vec2(0.,.24)));
            float shoulder=1.-smoothstep(.73,.77,length(avatar-vec2(0.,1.03)));
            picture=ink*(.09+.42*(head+shoulder));
        }
        display=mix(display,picture,1.-smoothstep(.97,1.03,length(avatar)));
        // Small voice-level bars sit below the photograph.
        for(int i=0;i<7;i++){
            float x=float(i)-3.;
            float h=live?.029+.018*cos(x*1.85+viewer.w*6.):.013+.014*cos(x*.69);
            display+=ink*.49*pill(q-vec2(.033*x,.886),vec2(.009,h),.008,aa);
        }
        vec2 icon=q-vec2(0.,1.795);
        display=mix(display,live?vec3(.69,.020,.009):vec3(.027,.32,.08),
                    1.-smoothstep(.126-aa,.126+aa,length(icon)));
        if(!live)icon=mat2(.707,-.707,.707,.707)*icon;
        icon.y-=3.8*icon.x*icon.x-.014;
        float receiver=pill(icon,vec2(.072,.013),.012,aa);
        float ends=pill(vec2(abs(icon.x)-.055,icon.y-.011),vec2(.018,.019),.011,aa);
        display+=ink*max(receiver,ends);
    }else display*=.38;
    return display;
}
void main(){
    int k=int(material+.5);
    vec3 v=normalize(viewer.xyz-world);
    vec3 n=normalize(normal+vec3(1e-7));
    vec2 uv=surface.xy;
    float sky=clamp(surface.z,.035,1.);

    bool player=bounce.w>.5;
    bool skin=k==0 || k==2 || k==14 || k==15;
    vec3 dome=n,irisNormal=n;
    float pupilMix=0.,irisRadius=0.;
    vec3 irisRadial=vec3(0.);
    if(k==4){
        int start=home.x>0.?0:3;
        mat3 eye=mat3(gaze[start].xyz,gaze[start+1].xyz,gaze[start+2].xyz);
        // Use the actual corneal bulge instead of projecting onto a sphere.
        float globe=rig.z;
        vec3 q=transpose(eye)*n*globe;
        q.xz=surface.xy*1000.;
        float radial=length(q.xz);
        float edge=sqrt(globe*globe-36.),cap=edge-sqrt(7.8*7.8-36.);
        if(radial<6.5)q.y=-mix(cap+sqrt(max(0.,7.8*7.8-radial*radial)),
            sqrt(globe*globe-radial*radial),smoothstep(5.4,6.5,radial));
        vec3 cornea=normalize(mix(normalize(q),normalize(q+vec3(0.,cap,0.)),1.-smoothstep(5.3,6.5,radial)));
        dome=eye*cornea;
        vec3 ray=refract(-(transpose(eye)*v),cornea,1./1.376);
        vec2 hit=q.xz;
        if(radial<6.6 && ray.y>.02){
            for(int i=0;i<3;i++){
                float y=-(edge-.75-.55*(1.-sat(dot(hit,hit)/33.6)));
                hit=q.xz+ray.xz*max(0.,(y-q.y)/ray.y);
            }
            hit=mix(q.xz,hit,1.-smoothstep(5.7,6.6,radial));
        }
        float radius=length(hit),pupil=gaze[0].w;
        irisRadius=radius;
        irisRadial=eye*vec3(hit.x,0.,hit.y)/max(radius,.001);
        float imageRadius=radius<pupil ? radius*2.35/pupil :
            radius<5.75 ? 2.35+(radius-pupil)*(5.75-2.35)/(5.75-pupil) : radius;
        uv=clamp(.5+hit*vec2(1.,-1.)*(imageRadius/max(.0001,radius))/26.,.005,.995);
        pupilMix=1.-smoothstep(5.25,6.15,radius);
        vec3 bowl=normalize(vec3(hit.x*.045,-1.,hit.y*.045));
        irisNormal=mix(dome,eye*bowl,pupilMix);
    }
    vec2 du=dFdx(uv),dv=dFdy(uv);
    // Use head-local coordinates so world-space translation cannot erase
    // submillimetre differences at the far end of the city.
    vec3 a=dFdx(world),b=dFdy(world);
    float referenceArea=length(cross(dFdx(bindPoint),dFdy(bindPoint)));
    float posedArea=length(cross(dFdx(headPos),dFdy(headPos)));
    vec3 softNormal=dot(n,v)<0.?-n:n;
    vec3 normalWidth=fwidth(n);
    vec3 reflectedEye=reflect(-v,dome);
    float eyePixel=.45*length(fwidth(reflectedEye));
    float footprint=1000.*max(length(dFdx(bindPoint)),length(dFdy(bindPoint)));
    float curve=length(normalWidth)*.001/max(length(fwidth(world)),1e-6);
    if(k==46 && studioAmbient.w==0.)discard;
    if(finish.y<.5 && k>=19 && k<=21)discard;
    if(play.z<0. && world.z<play.w)discard;
    // Tear meniscus and rain trails are separate transparent surfaces.
    // Only their reflected radiance is added over the underlying skin.
    if(k==48 || k==49){
        if(dot(n,v)<0.)n=-n;
        vec3 sheen=reflectedScene(world,reflect(-v,n),.08)*(.018+.74*pow(1.-sat(dot(v,n)),5.));
        for(int i=0;i<int(rig.x);++i){
            Ray ray=lampAt(i,world);
            float vis=occlusion(i,headPos,dot(n,ray.l),ray.size,.6,5).x;
            sheen+=ray.energy*vis*min(5.,skinGloss(n,v,ray.l,k==48?.16:.23,ray.size,.020));
        }
        float strength=k==48?.80:.32*smoothstep(.10,.32,finish.x);
        color=vec4(sheen*strength,0.);
        return;
    }
    Epidermis tissueLayer=Epidermis(vec3(1.),.12,0.,0.,0.);
    vec3 base=vec3(.02,.015,.011);
    float rough=.57, gloss=.3, soft=.06;
    if(k<=15){
        if(player || k>=5){
            float layer=player?0.:float(k-5);
            base=textureGrad(sampler2DArray(actorMaps,actorLinear),vec3(uv,layer),du,dv).rgb;
        }else if(k==4)base=textureGrad(sampler2D(irisMap,actorLinear),uv,du,dv).rgb;
        else if(k==2)base=textureGrad(sampler2D(neckColor,actorLinear),uv,du,dv).rgb;
        else base=textureGrad(sampler2D(faceColor,actorLinear),uv,du,dv).rgb;
        if(skin){
            soft=.34;
            rough=.45;
            gloss=.9+surface.w;
            if(k==0 || k==2){
                vec3 shape;
                if(player)shape=textureGrad(sampler2DArray(actorMaps,actorLinear),vec3(uv,1.),du,dv).rgb;
                else if(k==2)shape=textureGrad(sampler2D(neckShape,actorLinear),uv,du,dv).rgb;
                else shape=textureGrad(sampler2D(faceShape,actorLinear),uv,du,dv).rgb;
                if(!player && k==0 && skinTangent.w>0.){
                    float mip=max(0.,log2(max(1.,4096.*max(length(du),length(dv)))));
                    vec3 localAvg=textureLod(sampler2D(faceColor,actorLinear),uv,max(3.,mip)).rgb;
                    vec3 broadAvg=textureLod(sampler2D(faceColor,actorLinear),uv,max(5.2,mip)).rgb;
                    tissueLayer=regions(bindPoint,footprint,base,localAvg,broadAvg,surface.w);
                    base*=tissueLayer.tint;
                }
                vec2 gradient=shape.rg*2.-1.;
                gradient*=1.25*inversesqrt(max(.08,1.-dot(gradient,gradient)));
                if(skinTangent.w>0.){
                    float pull=clamp(skinTangent.w*posedArea/max(referenceArea,1.e-13),.25,4.);
                    gradient*=clamp(1.-.55*(pull-1.),.35,1.9);
                }
                if(k==0 && !player && finish.z<.5 && any(greaterThan(crease,vec4(.003)))){
                    vec4 fold=(textureGrad(sampler2D(browFolds,actorLinear),uv,du,dv)-.5)*2.5;
                    vec4 creaseMap=(textureGrad(sampler2D(smileFolds,actorLinear),uv,du,dv)-.5)*2.5;
                    gradient+=fold.xy*crease.x+fold.zw*crease.y+creaseMap.xy*crease.z+creaseMap.zw*crease.w;
                }
                if(skinTangent.w>0.){
                    vec3 t=normalize(skinTangent.xyz-n*dot(n,skinTangent.xyz));
                    n=normalize(n-t*gradient.x-cross(t,n)*gradient.y);
                }else n=relief(n,a,b,du,dv,player?gradient*.48:-gradient);
                if(!player){
                    rough=clamp(shape.b+.048-.065*tissueLayer.oil+.046*tissueLayer.recess
                              +.045*tissueLayer.lip+.03*tissueLayer.lid,.25,.83);
                    if(finish.z<.5){
                        // Droplet geometry is attached to the original skin
                        // vertices. The diffuse surface under it stays damp.
                        base*=1.-.14*finish.x;
                    }else soft=.11;
                }
            }
        }else if(k==4){
            rough=.08;gloss=.9;soft=.36;
            float inset=length(surface.xy);
            float upper=smoothstep(-.6,3.6,surface.z*1000.);
            float lower=smoothstep(-.5,2.,surface.w*1000.);
            sky=(.22+.78*upper*lower)*(1.-.78*smoothstep(.0075,.012,inset));
            float corners=smoothstep(.0055,.011,inset);
            float pink=sat(.7*corners+.44*(1.-lower)+.23*(1.-upper));
            base*=mix(vec3(1.),vec3(1.045,.68,.62),pink*(1.-pupilMix));
            // Preserve the original dark iris and bring out its radial fibres.
            float irisReflectance=dot(base,vec3(.30,.59,.11));
            vec3 fibres=mix(vec3(1.30,1.27,1.20),vec3(.67,.71,.76),smoothstep(.018,.12,irisReflectance));
            base*=mix(vec3(.87,.90,.94),fibres,pupilMix);
        }else{
            // Damp twill loses some diffuse colour and catches grazing light.
            base*=.9;
            rough=.48;gloss=.54;
        }
    }else if(k<=18){
        base=k==18 ? (mouth[3].w>.5?surface.xyz:vec3(.48,.33,.22)) : vec3(.22,.047,.034);
        rough=.23;gloss=.11;sky=k==16?.035:(k==18?1.:.27);
    }else if(k<=21){
        base=k==19 ? vec3(.027,.022,.018) : (k==21 ? vec3(.36,.25,.20) : vec3(.02,.014,.01));
        rough=.20;gloss=k==19 ? 1.4 : .8;
    }else if(k>=50 && k<=53){
        if(k==53){
            base=vec3(surface.xy,surface.w);
            rough=.57;
        }else{
            float layer=float(k-50)*2.;
            base=textureGrad(sampler2DArray(actorMaps,actorLinear),vec3(uv,layer),du,dv).rgb;
            vec3 fabric=textureGrad(sampler2DArray(actorMaps,actorLinear),vec3(uv,layer+1.),du,dv).rgb;
            vec2 slope=fabric.rg*2.-1.;
            n=relief(n,a,b,du,dv,-slope*inversesqrt(max(.12,1.-dot(slope,slope))));
            float soak=1.-smoothstep(.40,.68,fabric.b);
            if(k==50){
                soak=max(.45,soak);
                base*=mix(1.,.62,soak);
                rough=mix(fabric.b,.50,.5*soak);
                gloss=.88+soak;
            }else{
                base*=1.-.20*soak;
                rough=max(k==51?.62:.35,fabric.b);gloss=.62;
            }
            rough=sqrt(min(1.,rough*rough+.30*dot(normalWidth,normalWidth)));
        }
    }else if(k>=30){
        if(k<=32){
            float twill=sin((uv.x+uv.y)*520.);
            base=vec3(.037,.040,.046)*(.93+twill*.07+.25*surface.w);
            rough=.67;
        }else if(k==33 || k==34 || k==38 || k==39){
            base=k==34 && play.y>3.5?vec3(.12,.25,.23):vec3(.48,.33,.15);
            rough=.27;gloss=3.;
        }else if(k==46){
            // The studio bust includes Sam's original ribbed jersey collar.
            vec2 q=vec2(atan(home.x,-home.y+.09)*62.,home.z*1000.)*1.7;
            float detail=.5/max(length(fwidth(q)),.5);
            n=normalize(n+.35*detail*vec3(cos(q.x*6.283),0.,sin(q.y*6.283+2.*abs(fract(q.x)-.5))));
            base=vec3(.50,.50,.48);rough=.8;
        }else if(k==45){
            base=vec3(.42,.27,.14)*(.9+.1*sin(uv.x*150.));
        }else{
            base=vec3(.006,.007,.009);rough=.12;gloss=1.8;
        }
    }
    if(dot(skinTangent.w>0.?normal:n,v)<0.)n=-n;
    vec3 d=source.xyz-world;
    vec3 l=normalize(d);
    vec3 key=tint.rgb*source.w/(.20+dot(d,d));
    vec3 spill=panel.xyz-world;
    vec3 reflected=panel.w*bounce.rgb/(.05+dot(spill,spill));
    vec3 ambient=mix(vec3(.038,.055,.09),vec3(.17,.21,.30),.5+.5*n.z);
    vec3 c=vec3(0.);
    bool faceSkin=!player && (k==0 || k==2);
    bool optical=k==4 || k==17 || k==18 || k==47 || k==19 || k==20 || k==21 || k==46;
    if(faceSkin){
        float scalp=sat(localLight.w*2.5);
        rough=mix(rough,.62,scalp*.8);
        float film=sat(.035+.20*tissueLayer.oil+.48*surface.w+
                       finish.x*(.28+.75*tissueLayer.oil+.33*tissueLayer.lip));
        film*= (1.-.90*scalp)*(1.-.72*tissueLayer.recess);
        float specMask=(1.-.85*scalp)*(1.-.46*tissueLayer.recess);
        vec3 crisp=localLight.rgb,flatLit=crisp,glow=vec3(0.),spec=vec3(0.),rounded=vec3(0.);
        for(int i=0;i<int(rig.x);i++){
            Ray ray=lampAt(i,world);
            float nl=dot(n,ray.l),gl=dot(softNormal,ray.l);
            vec2 a=occlusion(i,headPos,gl,ray.size,sky,12);
            float lit=a.x*(1.-.8*localLight.w);
            vec3 incoming=ray.energy*lit;
            crisp+=incoming*sat(nl);
            flatLit+=incoming*sat(gl);
            glow+=ray.energy*tissueData.x*sat(.35-gl)*throughSkin(a.y)*.8;
            spec+=incoming*specMask*skinShine(n,v,ray.l,rough,film,ray.size);
            if(rig.y<.5){
                vec3 w=vec3(.42,.14,.07)*(.25+sat(curve*2.5));
                vec3 x=clamp((mix(vec3(gl),vec3(nl),vec3(.25,.6,.8))+w)/(1.+w),0.,1.);
                rounded+=ray.energy*x*x*(1.+.5*w)*pow(vec3(lit),vec3(.62,.9,1.));
            }
        }
        vec3 e=localLight.rgb+rounded+glow;
        if(rig.y>.5){
            vec2 at=vec2(uv.x,k==2?.8+uv.y*.2:uv.y*.8);
            vec4 spread=textureLod(sampler2D(scattered,actorLinear),at,0.);
            vec3 smoothLit=mix(flatLit+glow,spread.rgb/max(spread.a,.02),smoothstep(.02,.5,spread.a));
            e=max(mix(smoothLit,flatLit+glow,vec3(0.,.30,.55))+(crisp-flatLit)*vec3(.30,.62,.80),vec3(0.));
        }
        float nv=sat(dot(n,v));
        float visible=sat(pow(max(nv+sky,.0001),exp2(-16.*rough-1.))-1.+sky);
        spec+=surround(reflect(-v,n))*visible*specMask*
              mix(envelope(.026,rough,nv+.02),envelope(.022,.255,nv+.02),film);
        vec3 bounceBack=1./(1.-base*(1.-sky)*.8);
        c=(base*e*bounceBack+spec)*(1.-.9*tissueData.y*tissueData.y);
        sky=1.;
    }else if(optical){
        float opening=sky;
        vec3 forward=vec3(mouth[0].w,mouth[1].w,mouth[2].w);
        vec3 f0=k==19?vec3(.62,.55,.42):vec3(.04);
        float nv=sat(dot(n,v))+.02;
        vec3 outside=surround(n);
        float brim=0.;
        vec3 tear=dome;
        if(k==4){
            float rim=(surface.w*1000.-.22)/.20;
            brim=exp(-rim*rim);
            int start=home.x>0.?0:3;
            tear=normalize(dome+(gaze[start+2].xyz-.3*gaze[start+1].xyz)*brim*1.1);
            c=base*sky*.85*surround(irisNormal);
            c+=reflectedScene(world,reflect(-v,normalize(mix(dome,tear,brim))),.035)*(.025+.975*pow(1.-sat(dot(dome,v)),5.))*sky;
        }else if(k==17 || k==18){
            opening=.03+.36*shadowInfo.w;
            if(mouth[3].w>.5){
                vec3 toward=.002*forward,f=vec3(0.);
                vec3 previous=normalize(mouth[7].xyz-world);
                for(int j=0;j<8;j++){
                    vec3 offset=mouth[j].xyz-world;
                    toward+=offset*.125;
                    vec3 current=normalize(offset),axis=cross(previous,current);
                    f+=axis*(acos(clamp(dot(previous,current),-1.,1.))/max(1e-5,length(axis)));
                    previous=current;
                }
                f*=dot(f,toward)<0.?-.15915494:.15915494;
                opening=sat(max(dot(f,n),0.)+.12*length(f));
            }
            // Light through the moving lips is the only source of indirect
            // illumination on the enamel. Deep recesses pick up warm bounce.
            if(k==17)opening*=.58;
            base*=mix(vec3(.71,.49,.40),vec3(.98,.965,.94),sqrt(opening));
            c=surround(forward)*opening*(base+envelope(.03,.2,nv)*(k==17?.32:1.));
        }else if(k==47){
            // Actual lit surface under the droplet supplies the transmitted
            // colour. Add the reflection and the focused light at the far rim.
            if(dot(normal,v)<=0.)discard;
            base=vec3(.17,.145,.125);
            c=reflectedScene(world,reflect(-v,n),.06)*(.02+.98*pow(1.-sat(nv),5.))*.7;
        }else{
            if(k==19)base=vec3(0.);
            if(k==21)rough=.12;
            rough=sqrt(min(rough*rough+.35*dot(normalWidth,normalWidth),.5));
            c=k==46?outside*(.6*base+.02):.8*(base*outside+reflectedScene(world,reflect(-v,n),rough)*vec3(
                envelope(f0.r,rough,nv),envelope(f0.g,rough,nv),envelope(f0.b,rough,nv)));
        }
        for(int i=0;i<int(rig.x);++i){
            Ray ray=lampAt(i,world);
            vec3 dir=ray.l;
            float nl=dot(n,dir);
            float lit=occlusion(i,headPos,nl,ray.size,k==4?sky:.7,10).x;
            vec3 energy=ray.energy*lit;
            if(k==4){
                vec3 li=-refract(-dir,dome,1./1.376);
                vec3 wrap=clamp((dot(dome,dir)+vec3(.24,.17,.14))/vec3(1.24,1.17,1.14),0.,1.);
                // The cornea focuses incoming light on the far side of the iris.
                float focus=sat(-dot(irisRadial,li))*smoothstep(gaze[0].w,5.75,irisRadius);
                float iris=sat(dot(irisNormal,li))*(.74+1.75*focus)*mix(.47,1.,smoothstep(.13,.90,sky));
                vec3 diffuse=mix(wrap*(.54+.46*sky),vec3(iris),pupilMix);
                diffuse*=mix(.58,1.,smoothstep(0.,.78,sky));
                float shine=.30*min(skinGloss(dome,v,dir,.055,ray.size*.8,.025),60.);
                shine+=catchlight(reflectedEye,dir,ray.size,eyePixel,studioAmbient.w==4. || studioAmbient.w==6.);
                shine*=smoothstep(.03,.65,sky);
                shine+=brim*min(skinGloss(tear,v,dir,.16,ray.size,.02),40.);
                shine+=.4*skinGloss(irisNormal,v,dir,.45,ray.size,.03);
                // Integrate the diffuse part over the area of the source.
                // Preserve the sharp lash silhouette only in the reflection.
                vec3 filtered=ray.energy*mix(lit,sky,smoothstep(.05,.32,ray.size)*.36);
                c+=filtered*base*diffuse+energy*shine;
            }else if(k==17 || k==18){
                if(powerRGB[i].w<.5)continue;
                // A shadow texel can span the entire slit between the lips.
                // Bound the transmitted area by the measured aperture.
                float vis=shadowInfo.x>.5?lit*smoothstep(.0,.26,opening):opening;
                float wrap=.52*vis*sat((nl+.35)/1.35)+.30*opening*sat(.3+dot(dir,forward));
                if(k==17)vis*=.48;
                c+=ray.energy*(base*wrap+vis*skinGloss(n,v,dir,k==17?.29:.20,ray.size,.035));
            }else if(k==47){
                vec3 up=normalize(localLight.xyz);
                vec3 away=-normalize(dir-up*dot(dir,up)+vec3(.0001));
                vec3 foot=normalize(n-up*dot(n,up)+vec3(.0001));
                c+=energy*(min(60.,skinGloss(n,v,dir,.13,ray.size,.02))+
                    base*sat(dot(up,dir)+.15)*pow(sat(dot(foot,away)),3.)*smoothstep(.30,.85,surface.z));
            }else{
                c+=energy*(sat(nl)*base+f0*25.*skinGloss(n,v,dir,rough,ray.size,.04));
            }
        }
        sky=1.;
    }else if(!player){
        c=base*surround(n);
        if(k>=50 && k<=52)c+=reflectedScene(world,reflect(-v,n),rough)*envelope(.035,rough,sat(dot(n,v)));
        for(int i=0;i<int(rig.x);i++){
            Ray ray=lampAt(i,world);
            c+=ray.energy*light(n,v,ray.l,base,rough,gloss,soft);
        }
    }else{
        c=ambient*base;
        c+=key*light(n,v,l,base,rough,gloss,soft);
        c+=reflected*light(n,v,normalize(spill),base,rough,gloss,soft);
        for(int i=0;i<2;i++){
            vec3 to=lamps[i].xyz-world;
            vec3 q=lamps[i].w>.5?vec3(95.,47.5,16.15):vec3(40.,12.8,1.2);
            c+=q*((tint.w>.5?.16:.56)/(dot(to,to)+2.))*light(n,v,normalize(to),base,rough,gloss,soft);
        }
    }
    if(!faceSkin && !optical)c+=pow(1.-sat(dot(v,n)),3.)*vec3(.009,.012,.016)*(.2+sat(gloss));
    c*=sky;
    if(k==36){
        float edge=max(abs(uv.x-.5),abs(uv.y-.5));
        if(play.y<2.5)c+=handset(uv,du,dv)*(1.-smoothstep(.48,.51,edge));
    }
    if(k==22){
        // Two scales of rain locked to the lens, in the artist's millimetre UVs.
        float wet=0.,rim=0.,footprint=length(abs(du)+abs(dv));
        vec2 tilt=vec2(0.);
        for(int layer=0;layer<2;layer++){
            float cell=layer==0?7.:3.4;
            vec2 grid=uv/cell+17.3*float(layer+1)+sign(home.x)*5.;
            vec2 id=floor(grid),hash=beadHash(id+float(layer)*31.);
            if(hash.x>(layer==0?.05:.06)*sat(finish.x*4.))continue;
            vec2 q=fract(grid)-.5-.42*(beadHash(id+9.)-.5);
            q.y*=.86;
            q/=.07+.13*hash.y;
            float r=length(q),aa=max(.001,footprint*.5/(cell*(.07+.13*hash.y)));
            float hit=1.-smoothstep(1.-aa,1.+aa,r);
            if(hit>wet){wet=hit;tilt=q;rim=r;}
        }
        vec3 side=normalize(vec3(-n.y,n.x,.00001));
        vec3 turn=side*tilt.x+cross(n,side)*tilt.y;
        vec3 nd=normalize(n+turn*(1.1*wet));
        float fr=pow(1.-sat(dot(nd,v)),5.);
        vec3 coat=mix(vec3(.010,.020,.030),vec3(.030),wet)+.97*fr;
        float veil=sat(.03+.8*fr);
        vec3 fill=reflectedScene(world,reflect(-v,nd),.025+.08*wet);
        vec3 lensLight=fill*coat*(2.-wet);
        if(wet>0.){
            float edge=smoothstep(.55,1.,rim);
            lensLight+=fill*.35*wet*(1.-edge);
            veil=max(veil,wet*(.12+.55*edge));
        }
        float roughLens=mix(.09,.16,wet);
        for(int i=0;i<int(rig.x);i++){
            Ray ray=lampAt(i,world);
            float lit=occlusion(i,headPos,dot(n,ray.l),ray.size,.7,8).x;
            lensLight+=coat/.03*ray.energy*lit*min(120.,skinGloss(nd,v,ray.l,roughLens,ray.size,.03));
            if(wet>0.){
                vec3 across=normalize(ray.l-n*dot(ray.l,n)+vec3(1e-6));
                float glint=pow(sat(dot(normalize(turn+vec3(1e-6)),-across)),6.);
                lensLight+=ray.energy*lit*wet*.35*glint*smoothstep(.35,.80,rim)*(1.-smoothstep(.85,1.,rim));
            }
        }
        color=vec4(lensLight,veil);
    }else if(k==47){
        float fresnel=.02+.98*pow(1.-sat(dot(n,v)),5.);
        float rim=smoothstep(.48,1.,surface.z);
        color=vec4(c,min(.83,.06+.47*rim+.49*fresnel));
    }else color=vec4(c,1.);
}
@end
@program actor actor_vs actor_fs

// Each strand retains the authored knots in its own root frame. Only the
// small table of root frames changes during speech and blinking.
@block root_data
layout(binding=0) uniform texture2D rootFrames;
layout(binding=0) uniform sampler rootSampler;
layout(location=0) in vec4 offsetSide;
layout(location=1) in vec4 tangentKind;
layout(location=2) in vec4 visibility;
layout(location=3) in vec4 alongRnd;
layout(location=4) in float rootIndex;
float strandReach(){
    float kind=round(tangentKind.w*127.);
    return kind==5.?.25:(kind==6.?.09:.03);
}
vec4 frameSample(int i){
    return texelFetch(sampler2D(rootFrames,rootSampler),ivec2(i&1023,i>>10),0);
}
mat3 knot(out vec3 origin){
    int i=int(rootIndex)*3;
    vec4 a=frameSample(i),b=frameSample(i+1),c=frameSample(i+2);
    origin=(a.xyz+vec3(a.w,b.xy)/256.)*.51-.255;
    vec3 t=normalize(vec3(b.zw,c.x)*2.-1.);
    vec3 n=normalize(c.yzw*2.-1.);
    return mat3(t,cross(t,n),n);
}
@end
@vs strand_vs
@include_block actor_transform
@include_block root_data
out vec3 strandWorld;
out vec3 strandAxis;
out vec4 alongSide;
out vec4 horizon;
flat out float strandKind;
void main(){
    vec3 origin;
    mat3 local=knot(origin);
    mat3 basis=mat3(frameX.xyz,frameY.xyz,frameZ.xyz);
    mat3 bend=mat3(bendX.xyz,bendY.xyz,bendZ.xyz);
    vec3 point=origin+local*offsetSide.xyz*strandReach();
    vec3 p=bend*point+vec3(bendX.w,bendY.w,bendZ.w);
    strandWorld=basis*p+vec3(frameX.w,frameY.w,frameZ.w);
    strandAxis=normalize(basis*bend*local*tangentKind.xyz);
    horizon=vec4(visibility.x,basis*bend*visibility.wyz);
    vec3 to=eyeTime.xyz-strandWorld;
    vec3 side=normalize(cross(strandAxis,to)+vec3(1e-10));
    float rnd=alongRnd.y;
    float r=mix(alongRnd.z,alongRnd.w,alongRnd.x)*(.75+.5*rnd)*(255./4.e6);
    strandKind=round(tangentKind.w*127.);
    r*=mode.y*(strandKind==0.?1.68:(strandKind==3.?1.12:1.));
    float minimum=.41*mode.z*length(to);
    float wide=max(r,minimum);
    alongSide=vec4(alongRnd.xy,offsetSide.w,r/max(wide,1.e-8));
    strandWorld+=side*offsetSide.w*wide;
    vec3 rel=strandWorld-eyeTime.xyz;
    rel.z=(strandWorld.z-mode.w)*camUp.w+mode.w-eyeTime.z;
    float z=dot(rel,camFront.xyz);
    gl_Position=vec4(dot(rel,camRight.xyz)*camRight.w,dot(rel,camUp.xyz)*camFront.w,z-.045,z);
}
@end

@fs strand_fs
@include_block actor_lights
@include_block sky_response
in vec3 strandWorld;
in vec3 strandAxis;
in vec4 alongSide;
in vec4 horizon;
flat in float strandKind;
out vec4 color;
float bell(float x,float b){return exp(-x*x/(2.*b*b))/(b*2.5066);}
// Three paths: surface reflection, transmitted light and one internal bounce.
vec3 strandLight(vec3 t,vec3 n,vec3 v,vec3 l,vec3 hue,float root){
    float sl=clamp(dot(t,l),-1.,1.),sv=clamp(dot(t,v),-1.,1.);
    float cosine=cos(.5*abs(asin(sv)-asin(sl)));
    vec3 a=l-sl*t,b=v-sv*t;
    float cp=dot(a,b)*inversesqrt(dot(a,a)*dot(b,b)+1.e-5);
    float f=.0465+.9535*pow(1.-sqrt(clamp(.5+.5*dot(l,v),0.,1.)),5.);
    vec3 lobes=vec3(.38*sqrt(clamp(.5+.5*cp,0.,1.))*f*bell(sl+sv+.07,dye.w+.016));
    lobes+=pow(hue,vec3(.5/max(cosine,.3)))*(1.-f)*(1.-f)*exp(-3.65*cp-3.98)*bell(sl+sv-.035,.072)*.5;
    lobes+=pow(hue,vec3(.8/max(cosine,.3)))*f*exp(17.*cp-16.78)*bell(sl+sv-.14,.289);
    float see=clamp((horizon.x+dot(horizon.yzw,l))*1.05-.05,0.,1.);
    return root*see*(lobes*(strandKind>.5 && strandKind<3.5?2.26:3.142)+hue*.5*clamp(.45+.55*dot(n,l),0.,1.));
}
void main(){
    if(play.z<0. && strandWorld.z<play.w)discard;
    vec3 v=normalize(viewer.xyz-strandWorld),t=normalize(strandAxis);
    vec3 side=normalize(cross(t,v));
    vec3 n=normalize(cross(side,t)+side*alongSide.z*.8);
    float r=alongSide.y;
    vec3 hue=dye.rgb*(.10+r*r*r)*(strandKind>.5 && strandKind<2.5?1.6:1.);
    float root=strandKind<1.5?mix(.30,1.,smoothstep(0.,.55,alongSide.x)):1.;
    if(strandKind==1. || strandKind==2.){
        // Vary melanin by strand. The variation follows the follicle.
        hue*=mix(vec3(.76,.72,.70),vec3(1.85,1.60,1.40),fract(r*13.77));
    }
    vec3 sum=surround(n)*max(0.,horizon.x)*(hue+.03)*root;
    for(int i=0;i<int(rig.x);i++){
        vec3 d=emitter[i].xyz-strandWorld;
        sum+=powerRGB[i].rgb/max(.0001,dot(d,d))*strandLight(t,n,v,normalize(d),hue,root);
    }
    float taper=1.;
    if(strandKind==1. || strandKind==2.){
        taper=mix(.86,1.,fract(r*5.17))*(1.-.70*smoothstep(.65,1.,alongSide.x));
    }
    float coverage=clamp(alongSide.w*taper+(fract(r*7.31)-.5)*.23,.03,1.);
    if(strandKind==0. || strandKind>=5.){
        // Alpha-to-coverage can give stacked curls the same sample mask.
        // Distribute opacity across follicles to let dense layers fill in
        // against bright backgrounds. The pattern follows the animated head.
        float f=clamp(alongSide.w,0.,1.);
        float solid=smoothstep(-.08,.08,f-fract(r*73.373+.17));
        coverage=mix(f,solid,.76);
    }
    color=vec4(sum,coverage);
}
@end
@program strands strand_vs strand_fs

// Shadow depth in linear metres, packed into two colour channels so the
// same soft blocker search works without float render targets on WebGL2.
@block caster
layout(binding=0) uniform cast_rows {
    vec4 shadowRight;
    vec4 shadowUp;
    vec4 shadowDepth;
    vec4 flags;
    vec4 rotateX,rotateY,rotateZ;
};
vec4 projectBeam(vec4 p,out float depth){
    float z=dot(shadowDepth,p);
    depth=z/.6+.5;
    // Perspective depth for early Z, linear depth for the penumbra.
    float w=1.+z/flags.z;
    return vec4(dot(shadowRight,p),dot(shadowUp,p),depth*flags.w,w);
}
@end
@vs face_caster
@include_block caster
layout(location=0) in vec3 casterPos;
layout(location=1) in vec4 casterTex;
out float lightDepth;
void main(){
    vec3 bent=mat3(rotateX.xyz,rotateY.xyz,rotateZ.xyz)*casterPos+vec3(rotateX.w,rotateY.w,rotateZ.w);
    vec4 p=vec4(mix(casterPos,bent,min(1.,abs(casterTex.w))),1.);
    gl_Position=projectBeam(p,lightDepth);
    if((casterTex.z==46. && flags.x<.5) || (casterTex.z>=19. && casterTex.z<=21. && flags.y<.5))
        gl_Position=vec4(3.,3.,3.,1.);
}
@end
@vs strand_caster
@include_block caster
@include_block root_data
out float lightDepth;
void main(){
    vec3 origin;
    mat3 local=knot(origin);
    mat3 bend=mat3(rotateX.xyz,rotateY.xyz,rotateZ.xyz);
    vec3 p=bend*(origin+local*offsetSide.xyz*strandReach())+vec3(rotateX.w,rotateY.w,rotateZ.w);
    vec3 axis=bend*local*tangentKind.xyz;
    vec3 side=normalize(cross(axis,shadowDepth.xyz)+vec3(1.e-8));
    // A stable stratified prefix of every clump casts a wider ribbon.
    float r=mix(alongRnd.z,alongRnd.w,alongRnd.x)*(.75+.5*alongRnd.y)*(255./4.e6);
    p+=side*offsetSide.w*max(.00009,r*2.);
    gl_Position=projectBeam(vec4(p,1.),lightDepth);
}
@end
@fs face_depth
in float lightDepth;
out vec4 color;
void main(){
    float d=clamp(lightDepth,0.,1.)*255.;
    color=vec4(floor(d)/255.,fract(d),0.,1.);
}
@end
@program face_shadow face_caster face_depth
@program groom_shadow strand_caster face_depth

// City pedestrians. Cloth uses the recorded frames, stiff parts and the
// roots of the guide hairs share the nine animated joints.
@block street_person
layout(binding=0) uniform walking {
    vec4 pEye;
    vec4 pRight;
    vec4 pFront;
    vec4 pUp;
    vec4 pOrigin;
    vec4 pMix;
    vec4 pDye;
    vec4 joints[27];
};
out vec3 pWorld;
out vec3 pNormal;
out vec4 pTex;
out vec4 pAlbedo;
vec3 boneAt(int id,vec4 v){
    int i=id*3;
    return vec3(dot(v,joints[i]),dot(v,joints[i+1]),dot(v,joints[i+2]));
}
vec3 turnAt(vec3 p){
    float c=cos(pOrigin.w),s=sin(pOrigin.w);
    return vec3(c*p.x-s*p.y,s*p.x+c*p.y,p.z);
}
void onStreet(vec3 p){
    pWorld=p;
    vec3 rel=p-pEye.xyz;
    if(pUp.w<0.)rel.z=2.*pMix.z-p.z-pEye.z;
    float z=dot(rel,pFront.xyz);
    gl_Position=vec4(dot(rel,pRight.xyz)*pRight.w,dot(rel,pUp.xyz)*pFront.w,z-.045,z);
}
@end
@vs people_vs
@include_block street_person
layout(location=0) in vec4 pattern;
layout(location=1) in vec4 pigment;
layout(location=2) in vec4 jointIDs;
layout(location=3) in vec4 weights;
layout(location=4) in vec4 cloth0;
layout(location=5) in vec2 axis0;
layout(location=6) in vec4 cloth1;
layout(location=7) in vec2 axis1;
layout(location=8) in vec4 cloth2;
layout(location=9) in vec2 axis2;
layout(location=10) in vec4 cloth3;
layout(location=11) in vec2 axis3;
vec3 unpackN(vec2 q){
    vec3 n=vec3(q,1.-abs(q.x)-abs(q.y));
    if(n.z<0.)n.xy=(1.-abs(q.yx))*mix(vec2(-1.),vec2(1.),step(vec2(0.),q));
    return normalize(n);
}
void main(){
    vec3 p=cloth0.xyz*(32767./16000.),n=unpackN(vec2(cloth0.w,axis0.x));
    if(pMix.y>.5){
        vec3 a=p,b=n;p=vec3(0.);n=vec3(0.);
        for(int j=0;j<4;j++)if(weights[j]>0.){
            int i=int(jointIDs[j]+.5);
            p+=weights[j]*boneAt(i,vec4(a,1.));
            n+=weights[j]*boneAt(i,vec4(b,0.));
        }
    }else{
        p=mix(mix(cloth0.xyz,cloth1.xyz,pMix.x),mix(cloth2.xyz,cloth3.xyz,pDye.w),pMix.w)*(32767./16000.);
        n=mix(mix(n,unpackN(vec2(cloth1.w,axis1.x)),pMix.x),
            mix(unpackN(vec2(cloth2.w,axis2.x)),unpackN(vec2(cloth3.w,axis3.x)),pDye.w),pMix.w);
    }
    pNormal=turnAt(n);
    pTex=pattern;
    pAlbedo=vec4(pigment.r<0.?pDye.rgb:pigment.rgb,pigment.a);
    onStreet(turnAt(p)+pOrigin.xyz);
}
@end
@vs people_hair_vs
@include_block street_person
layout(location=0) in vec3 root;
layout(location=1) in vec3 fibre;
layout(location=2) in vec3 tintHair;
layout(location=3) in vec3 widthSky;
void main(){
    vec3 p=turnAt(boneAt(0,vec4(root,1.)))+pOrigin.xyz;
    vec3 t=normalize(turnAt(boneAt(0,vec4(fibre,0.))));
    vec3 across=normalize(cross(t,pEye.xyz-p)+vec3(1.e-8));
    float radius=max(abs(widthSky.y)*pMix.y,.45*length(pEye.xyz-p)*pMix.x);
    pNormal=cross(across,t);
    pTex=vec4(0.,0.,-1.,5.);
    pAlbedo=vec4(tintHair,widthSky.x);
    onStreet(p+across*radius*sign(widthSky.y));
}
@end
@fs people_fs
layout(binding=1) uniform pedestrian_light {
    vec4 observer;
    vec4 posts[4];
};
layout(binding=0) uniform texture2DArray fabric;
layout(binding=0) uniform sampler weave;
in vec3 pWorld;
in vec3 pNormal;
in vec4 pTex;
in vec4 pAlbedo;
out vec4 color;
void main(){
    if(pWorld.z<observer.w)discard;
    vec3 n=normalize(pNormal),v=normalize(observer.xyz-pWorld);
    if(dot(v,n)<0.)n=-n;
    int kind=int(pTex.w+.5);
    vec3 base=pAlbedo.rgb;
    float rough=kind==4?.11:kind==5?.36:.55;
    vec2 uv=pTex.xy;
    vec2 dx=dFdx(uv),dy=dFdy(uv);
    vec3 a=dFdx(pWorld),b=dFdy(pWorld);
    if(pTex.z>=0.){
        base*=textureGrad(sampler2DArray(fabric,weave),pTex.xyz,dx,dy).rgb;
        if(kind<3){
            vec3 s=textureGrad(sampler2DArray(fabric,weave),vec3(uv,pTex.z+1.),dx,dy).rgb;
            vec3 u=cross(b,n),w=cross(n,a),t=u*dx.x+w*dy.x,h=u*dx.y+w*dy.y;
            vec2 tilt=(s.rg*2.-1.)*(kind==2?.8:1.15);
            n=normalize(n+(t*tilt.x+h*tilt.y)*inversesqrt(max(1.e-16,max(dot(t,t),dot(h,h)))));
            rough=clamp(s.b,.18,.88);
        }
    }
    float sky=clamp(pAlbedo.a,0.,1.);
    vec3 c=base*vec3(.19,.24,.32)*(.72+.28*n.z)*sqrt(sky);
    for(int i=0;i<4;i++){
        vec3 l=posts[i].xyz-pWorld;
        float d=dot(l,l);
        l*=inversesqrt(max(.001,d));
        vec3 e=(posts[i].w>.5?vec3(95.,47.5,16.15):vec3(40.,12.8,1.2))/(1.+d);
        float nl=dot(n,l);
        vec3 diffuse=kind==2?clamp((nl+vec3(.30,.13,.08))/vec3(1.3,1.13,1.08),0.,1.):vec3(max(nl,0.));
        float power=min(120.,2./(rough*rough));
        float glint=pow(max(0.,dot(n,normalize(l+v))),power)*(power+2.)*.006;
        c+=e*(base*diffuse+max(0.,nl)*glint)*min(1.,sky*1.4);
    }
    if(kind==2){
        float y=dot(c,vec3(.2126,.7152,.0722));
        if(y>.26)c*=(.26+(y-.26)/(1.+(y-.26)*2.4))/y;
    }
    color=vec4(mix(c,vec3(.043,.058,.085),1.-exp(-.008*distance(observer.xyz,pWorld))),1.);
}
@end
@program pedestrians people_vs people_fs
@program pedestrian_hair people_hair_vs people_fs
