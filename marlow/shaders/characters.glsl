@include local_rays.glsl
@include headlamps.glsl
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
    float depth=z-.045;
    gl_Position=vec4(dot(rel,camRight.xyz)*camRight.w,dot(rel,camUp.xyz)*camFront.w,depth,z);
}
@end

@block actor_lights
layout(binding=1) uniform actor_light {
    vec4 viewer;     // time in w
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
    vec4 headFrom,headWay,headLeft; // the player's headlamps, as headlamps.glsl has them; z of the last: they fall on this mesh; w: how bright it is inside his car, or for what he wears in the street, how much light his hand gets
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
@include_block headlamps
@include_block beam_light
@include_block sky_response
layout(binding=0) uniform texture2DArray actorMaps;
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
    if(city.x<.2)return soft;
    if(city.y<.5){
        // On foot: from the two places nearest to them, as what they wear has it.
        vec4 two=pairAt(ivec2(clamp(p.xy+vec2(352.,80.),vec2(0.),vec2(703.,519.))));
        float a=distance(captureAt(two.x),p),b=distance(captureAt(two.y),p),w=max(0.,1.-abs(b-a)*.125);
        w=.5*w*w*(3.-2.*w);
        if(b<a)w=1.-w;
        vec3 c=boxReflection(p,d,two.x,rough);
        if(w>.01)c=mix(c,boxReflection(p,d,two.y,rough),w);
        return mix(c,soft,smoothstep(30.,60.,min(a,b)));
    }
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
void main(){
    int k=int(material+.5);
    vec3 v=normalize(viewer.xyz-world);
    vec3 n=normalize(normal+vec3(1e-7));
    vec2 uv=surface.xy;
    float cloth=0.;
    float sky=clamp(surface.z,.035,1.);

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
        if(k>=5){
            float layer=float(k-5);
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
                if(k==2)shape=textureGrad(sampler2D(neckShape,actorLinear),uv,du,dv).rgb;
                else shape=textureGrad(sampler2D(faceShape,actorLinear),uv,du,dv).rgb;
                if(k==0 && skinTangent.w>0.){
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
                if(k==0 && finish.z<.5 && any(greaterThan(crease,vec4(.003)))){
                    vec4 fold=(textureGrad(sampler2D(browFolds,actorLinear),uv,du,dv)-.5)*2.5;
                    vec4 creaseMap=(textureGrad(sampler2D(smileFolds,actorLinear),uv,du,dv)-.5)*2.5;
                    gradient+=fold.xy*crease.x+fold.zw*crease.y+creaseMap.xy*crease.z+creaseMap.zw*crease.w;
                }
                if(skinTangent.w>0.){
                    vec3 t=normalize(skinTangent.xyz-n*dot(n,skinTangent.xyz));
                    n=normalize(n-t*gradient.x-cross(t,n)*gradient.y);
                }else n=relief(n,a,b,du,dv,-gradient);
                {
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
            rough=.48;gloss=.54;cloth=.9;
            if(k<14 && city.y<.5 && headLeft.w>0.){ // he has stood in the rain: most of it on the shoulders
                float soak=mix(.35,1.,smoothstep(-.2,.7,n.z));
                base*=1.-.40*soak;rough=mix(rough,.40,.65*soak);
            }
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
            cloth=max(fabric.b,.1);        // wool does not shine in them, however damp it looks by lamplight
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
    vec3 c=vec3(0.);
    bool faceSkin=k==0 || k==2;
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
    }else{
        c=base*surround(n);
        if(k>=50 && k<=52)c+=reflectedScene(world,reflect(-v,n),rough)*envelope(.035,rough,sat(dot(n,v)));
        for(int i=0;i<int(rig.x);i++){
            Ray ray=lampAt(i,world);
            // The glow of his own phone is for his face. On the jacket it is lost.
            if(k>=5 && k<14 && studioAmbient.w==0. && city.y<.5 && powerRGB[i].w<.5)continue;
            c+=ray.energy*light(n,v,ray.l,base,rough,gloss,soft);
        }
        // Below the windows his clothes take the light of the whole cabin, as the
        // seats round him do, and not only what reaches his head.
        if(k>=5 && k<14 && city.y>.5 && headLeft.w>=0.)c*=vec3(2.2,2.5,2.45);
    }
    if(k==15 && city.y<.5 && headLeft.w>0.)c*=headLeft.w;
    if(!faceSkin && !optical)c+=pow(1.-sat(dot(v,n)),3.)*vec3(.009,.012,.016)*(.2+sat(gloss));
    c*=sky;
    if(headLeft.z>.5 && headFrom.w>0.){
        vec3 l=normalize(headFrom.xyz-world);
        float nl=dot(n,l),power=nl>0.?beamThrough(world+n*.02,headFrom,headWay.xyz,headLeft.xy):0.;
        if(power>0.)c+=TORCH*power*(nl*base+skinGloss(n,v,l,cloth>0.?cloth:max(rough,.1),0.,.04));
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
out vec3 strandHead;
flat out float strandKind;
void main(){
    vec3 origin;
    mat3 local=knot(origin);
    mat3 basis=mat3(frameX.xyz,frameY.xyz,frameZ.xyz);
    mat3 bend=mat3(bendX.xyz,bendY.xyz,bendZ.xyz);
    vec3 point=origin+local*offsetSide.xyz*strandReach();
    vec3 p=bend*point+vec3(bendX.w,bendY.w,bendZ.w);
    strandWorld=basis*p+vec3(frameX.w,frameY.w,frameZ.w);
    strandHead=basis*normalize(p-vec3(0.,0.,.03));
    strandAxis=normalize(basis*bend*local*tangentKind.xyz);
    horizon=vec4(visibility.x,basis*bend*visibility.wyz);
    vec3 to=eyeTime.xyz-strandWorld;
    vec3 side=normalize(cross(strandAxis,to)+vec3(1e-10));
    float rnd=alongRnd.y;
    float r=mix(alongRnd.z,alongRnd.w,alongRnd.x)*(.75+.5*rnd)*(255./4.e6);
    strandKind=round(tangentKind.w*127.);
    r*=mode.y;
    float minimum=.5*mode.z*length(to);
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
in vec3 strandHead;
flat in float strandKind;
out vec4 color;
float sat01(float x){return clamp(x,0.,1.);}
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
    // Wet hair is darker.
    float soak=smoothstep(.24,.42,finish.x);
    if(studioAmbient.w>0.)soak=0.;
    vec3 sum=surround(n)*max(0.,horizon.x)*(hue+.03)*root*(1.-.35*soak);
    hue*=1.-.55*soak;
    for(int i=0;i<int(rig.x);i++){
        vec3 d=emitter[i].xyz-strandWorld;
        sum+=powerRGB[i].rgb/max(.0001,dot(d,d))*strandLight(t,n,v,normalize(d),hue,root);
    }
    if(city.y>.5 && headLeft.w>.08){ // looked at from outside, under the lamp in the roof
        vec3 out_=normalize(strandHead);
        float edge=1.-abs(dot(out_,v));
        sum+=(dye.rgb*1.6+.05)*vec3(1.,.76,.52)*smoothstep(.08,.13,headLeft.w)*2.*edge*edge*(.45+.55*sat01(horizon.x))*sat01(.6+.4*out_.z);
    }
    float taper=1.;
    if(strandKind==1. || strandKind==2.){
        taper=mix(.86,1.,fract(r*5.17))*(1.-.70*smoothstep(.65,1.,alongSide.x));
    }
    float coverage=clamp(alongSide.w*taper+(fract(r*7.31)-.5)*.23,.03,1.);
    if(strandKind==0. || strandKind>=5. || alongSide.w<1.){
        // Alpha-to-coverage can give stacked curls the same sample mask.
        // Distribute opacity across follicles to let dense layers fill in
        // against bright backgrounds. The pattern follows the animated head.
        float f=clamp(alongSide.w*taper,0.,1.);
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
    vec4 tress; // how much wider the few hairs are that throw a shadow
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
    p+=side*offsetSide.w*mix(alongRnd.z,alongRnd.w,alongRnd.x)*(255./4.e6)*tress.x;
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
// Sam on the pavement, and Jules seen over the shoulder, in the way of the
// headlamps: headlamps.glsl.
@vs actor_beam_vs
@include_block headlamp_caster
layout(binding=0) uniform beam_pose {
    vec4 standX;
    vec4 standY;
    vec4 standZ;
    vec4 neckX;
    vec4 neckY;
    vec4 neckZ;
};
layout(location=0) in vec3 casterPos;
layout(location=1) in vec4 casterTex;
void main(){
    vec3 bent=mat3(neckX.xyz,neckY.xyz,neckZ.xyz)*casterPos+vec3(neckX.w,neckY.w,neckZ.w);
    vec3 p=mix(casterPos,bent,min(1.,abs(casterTex.w)));
    gl_Position=beamClip(mat3(standX.xyz,standY.xyz,standZ.xyz)*p+vec3(standX.w,standY.w,standZ.w));
}
@end
@program actor_beam actor_beam_vs headlamp_fs

// The phone's lamp on what is held in it, as it falls on the rooms.
@block held_torch
const vec3 lampWhite=vec3(1.02,.92,.74);
float torchLight(vec3 p,out vec3 l){
    vec3 d=torchAt.xyz-p;
    float r2=max(dot(d,d),1e-6);
    l=d*inversesqrt(r2);
    if(torchAt.w<=0.)return 0.;
    float a=-dot(l,torchWay.xyz),cone=smoothstep(.83867,.91127,a);
    cone=cone*.26+.74*smoothstep(.915,.992,a)*cone;
    float t=torchAt.w*cone/(r2+1.6);
    return t/(1.+1.3*t);
}
@end

// Jules's own arms. The skin arrives posed from src/hands.inl; the coat is
// bent here, over half the elbow's turn first and then the rest.
@block arm_place
layout(binding=3) uniform arm_pose {
    vec4 spaceX,spaceY,spaceZ; // translation in w
    vec4 armEye,armRight,armFront,armUp;
    vec4 armLens; // how much nearer it looks, held close to the eye, _, _
    vec4 fore[3],middle[3],upper[3];
};
vec4 armClip(vec3 p){
    vec3 q=p;
    if(armLens.x!=1.)q.xz*=armLens.x; // about the eye, which is where the space begins then
    vec3 rel=mat3(spaceX.xyz,spaceY.xyz,spaceZ.xyz)*q+vec3(spaceX.w,spaceY.w,spaceZ.w)-armEye.xyz;
    float z=dot(rel,armFront.xyz);
    return vec4(dot(rel,armRight.xyz)*armRight.w,dot(rel,armUp.xyz)*armFront.w,armLens.y>.5?.20*z-.011:z-.045,z);
}
vec3 armWorld(vec3 p){return mat3(spaceX.xyz,spaceY.xyz,spaceZ.xyz)*p+vec3(spaceX.w,spaceY.w,spaceZ.w);}
vec3 armWay(vec3 n){return mat3(spaceX.xyz,spaceY.xyz,spaceZ.xyz)*n;}
vec3 coatAt(vec4 p,float k){
    vec3 w=vec3((1.-k)*(1.-k),2.*k*(1.-k),k*k);
    return w.x*(p*mat4(fore[0],fore[1],fore[2],vec4(0,0,0,1))).xyz
          +w.y*(p*mat4(middle[0],middle[1],middle[2],vec4(0,0,0,1))).xyz
          +w.z*(p*mat4(upper[0],upper[1],upper[2],vec4(0,0,0,1))).xyz;
}
@end
@vs hand_vs
@include_block arm_place
layout(location=0) in vec3 fleshP;
layout(location=1) in vec4 fleshN;
layout(location=2) in vec4 fleshT;
layout(location=3) in vec4 fleshB;
layout(location=4) in vec2 fleshUV;
layout(location=5) in vec4 feel;
out vec3 armAt;
out vec3 armP;
out vec3 armN;
out vec2 armUV;
out vec3 armT;
out vec3 armB;
out vec4 armFeel; // light through, curve, sky, bend
void main(){
    armP=fleshP;armAt=armWorld(fleshP);
    armN=armWay(fleshN.xyz);armT=armWay(fleshT.xyz);armB=armWay(fleshB.xyz);
    armUV=fleshUV;armFeel=vec4(feel.x,feel.y*.6,feel.zw);
    gl_Position=armClip(fleshP);
}
@end
@vs coat_vs
@include_block arm_place
layout(location=0) in vec3 clothP;
layout(location=1) in vec4 clothN; // kind in w
layout(location=2) in vec2 clothUV;
layout(location=3) in vec4 clothMore;
out vec3 armAt;
out vec3 armP;
out vec3 armN;
out vec2 armUV;
out vec2 armFeel; // sky, worn
flat out float armKind;
void main(){
    armP=coatAt(vec4(clothP,1.),clothMore.y);armAt=armWorld(armP);
    armN=armWay(coatAt(vec4(clothN.xyz,0.),clothMore.y));
    armUV=clothUV;armFeel=clothMore.xz;armKind=floor(clothN.w*127.+.5);
    gl_Position=armClip(armP);
}
@end
@vs hand_caster
@include_block caster
layout(location=0) in vec3 fleshP;
out float lightDepth;
void main(){gl_Position=projectBeam(vec4(fleshP,1.),lightDepth);}
@end
@vs coat_caster
@include_block caster
@include_block arm_place
layout(location=0) in vec3 clothP;
layout(location=1) in vec4 clothMore;
out float lightDepth;
void main(){gl_Position=projectBeam(vec4(coatAt(vec4(clothP,1.),clothMore.y),1.),lightDepth);}
@end
@block arm_light
@include_block beam_light
@include_block sky_response
layout(binding=2) uniform arm_look {
    vec4 glowAt;    // the lit screen's middle, half its height
    vec4 glowUp;    // half its width
    vec4 glowOut;
    vec4 glowColor;
    vec4 damp;      // how wet, a bent coat's share of it, held close to the eye, in a room
    vec4 torchAt;   // the phone's lamp in a room: from where, how strong
    vec4 torchWay;
    vec4 torchBack; // what the room throws back of it: from where, how strong
    vec4 armFilm[3]; // the film of the room we are in
};
@include_block held_torch
vec3 develop(vec3 c){return max(vec3(0.),vec3(dot(armFilm[0].xyz,c),dot(armFilm[1].xyz,c),dot(armFilm[2].xyz,c)));}
in vec3 armAt;
in vec3 armP;
in vec3 armN;
in vec2 armUV;
out vec4 color;
float armGloss(float nh,float nv,float nl,float vh,float rough,float size,float f0){
    float a=clamp(max(rough*rough,.003)+size*.3,.003,1.),k=rough*rough*.5,d=nh*nh*(a*a-1.)+1.;
    return (f0+(1.-f0)*pow(1.-vh,5.))*a*a/(d*d)*.25/((nv*(1.-k)+k)*(nl*(1.-k)+k));
}
vec2 split(float rough,float nv){
    vec4 r=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    return vec2(-1.04,1.04)*a+r.zw;
}
// Near the lit screen it is a sheet of light and not a point.
vec3 screenGlow(vec3 p,vec3 n,out vec3 way){
    way=glowOut.xyz;
    if(dot(glowColor.rgb,vec3(1.))<=0.)return vec3(0.);
    vec3 d=p-glowAt.xyz;
    float high=dot(d,glowOut.xyz);
    if(high<=.0002)return vec3(0.);
    vec3 side=cross(glowUp.xyz,glowOut.xyz);
    vec2 size=vec2(glowUp.w,glowAt.w),near=clamp(vec2(dot(d,side),dot(d,glowUp.xyz)),-size,size);
    float e=0.;
    vec3 w=vec3(0.);
    for(int i=0;i<6;i++){
        vec2 c=vec2(i%2==0?-1.:1.,float(i/2)-1.);
        c=mix(c*vec2(.5,.667)*size,near,high<.03?.6:.2);
        vec3 q=glowAt.xyz+side*c.x+glowUp.xyz*c.y-p;
        float r2=dot(q,q),a=4.*size.x*size.y/6.;
        vec3 u=q*inversesqrt(r2);
        float k=sat(dot(u,n)*.92+.08)*sat(-dot(u,glowOut.xyz))*a/(3.14159*r2+a);
        e+=k;w+=u*k;
    }
    way=normalize(w+glowOut.xyz*-1e-4);
    return glowColor.rgb*e;
}
@end
@fs hand_fs
@include_block arm_light
layout(binding=0) uniform texture2D fleshColor;
layout(binding=1) uniform texture2D fleshShape;
layout(binding=2) uniform texture2D fleshMore;
in vec3 armT;
in vec3 armB;
in vec4 armFeel;
float skinSheen(vec3 n,vec3 nc,vec3 v,vec3 l,float rough,float film,float size){
    vec3 h=normalize(l+v);
    float vh=sat(dot(v,h)),nl=dot(n,l),cl=dot(nc,l),nv=sat(dot(n,v))+.02,cv=sat(dot(nc,v))+.02,o=0.;
    if(nl>0.){
        float nh=sat(dot(n,h));
        o=nl*(.85*armGloss(nh,nv,nl,vh,rough*.92,size,.028)+.15*armGloss(nh,nv,nl,vh,min(rough*1.4,1.),size,.028));
    }
    if(cl>0.)o+=cl*film*armGloss(sat(dot(nc,h)),cv,cl,vh,.24,size,.022);
    return o;
}
void main(){
    vec3 v=normalize(viewer.xyz-armAt),ng=normalize(armN);
    float fold=armFeel.w,open=armFeel.z;
    vec4 h=texture(sampler2D(fleshShape,actorLinear),armUV),m=texture(sampler2D(fleshMore,actorLinear),armUV);
    vec3 base=texture(sampler2D(fleshColor,actorLinear),armUV).rgb;
    vec2 xy=(mix(h.rg,h.ba,fold)-.5)*3.2;
    vec3 T=normalize(armT-ng*dot(armT,ng)),B=normalize(armB-ng*dot(armB,ng));
    vec3 n=normalize(ng+T*xy.x+B*xy.y),dn=fwidth(n);
    float rough=clamp(m.r,.12,1.);
    rough=sqrt(min(1.,rough*rough+min(.20,.35*dot(dn,dn))));
    float nail=m.a;
    base*=mix(vec3(1.),vec3(1.06,1.12,1.12),m.b*fold*.8);
    vec3 soft=normalize(mix(n,ng,.72*(1.-nail)));
    rough=mix(rough,.30,nail*.6);
    float curve=armFeel.y*(1.-nail*.7),thin=armFeel.x*.09,cavity=m.g*mix(.35,1.,open),wet=damp.x;
    // What is held close is drawn through a lens that spreads it: seen that way a
    // finger faces the eye more than it does in the room, and does not shine like an edge.
    if(damp.z>.5)v=normalize(v+n*.8);
    // Corners of flesh are filled with red light, not with black.
    vec3 dark=pow(vec3(max(open,.02)),vec3(.72,1.,1.08));
    float nv=sat(dot(n,v))+.02;
    vec2 ab=split(rough,nv);
    float film=.12+.22*wet;
    // A blue night on warm skin comes out as grey metal: flesh keeps its own colour,
    // and only a little of the sky's shine.
    const vec3 Y=vec3(.3,.6,.1);
    vec3 eN=surround(n),eS=surround(soft),image=surround(reflect(-normalize(viewer.xyz-armAt),n));
    eN=mix(vec3(dot(eN,Y)),eN,.42);eS=mix(vec3(dot(eS,Y)),eS,.42);
    image=mix(vec3(dot(image,Y)),image,.6)*mix(.42,.75,nail);
    vec3 c=base*mix(eN,eS,vec3(.7,.38,.2))*dark
          +image*sat(open*1.5)*cavity*(.028*ab.x+ab.y+film*(.022+.6*pow(1.-min(1.,nv),5.)));
    vec3 beam;
    float torch=torchLight(armAt+ng*.004,beam);
    vec3 nc=normalize(mix(soft,n,.62)),w=vec3(.42,.14,.07)*(.25+sat(curve*2.5));
    for(int i=0;i<=int(rig.x);i++){
        Ray ray;
        float lit=1.;
        if(i<int(rig.x)){
            ray=lampAt(i,armAt);
            lit=occlusion(i,armP+vec3(0.),dot(ng,ray.l),ray.size,sat(open*1.7-.1),12).x;
        }else{ // and last the lamp of the phone
            if(torch<=0.)break;
            ray=Ray(beam,lampWhite*torch,.02);
        }
        float gl=dot(soft,ray.l),nl=dot(n,ray.l);
        vec3 x=clamp((vec3(mix(gl,nl,.25),mix(gl,nl,.6),mix(gl,nl,.8))+w)/(1.+w),0.,1.);
        vec3 d=x*x*(1.+.5*w)*pow(vec3(lit),vec3(.62,.9,1.));
        d+=thin*sat(.35-gl)*throughSkin(.002)*.8;
        c+=ray.energy*(base*d+lit*cavity*skinSheen(n,nc,v,ray.l,rough,film,ray.size));
    }
    vec3 way,g=screenGlow(armAt,soft,way);
    g=mix(vec3(dot(g,Y)),g,.35)*vec3(1.10,1.,.90)*mix(.45,1.,open);
    c+=base*g+g*cavity*.22*skinSheen(n,soft,v,way,max(rough,.4),.12,.5);
    if(torchBack.w>0.){
        vec3 q=torchBack.xyz-armAt;
        float r2=dot(q,q);
        c+=base*dark*lampWhite*torchBack.w*sat(dot(n,q*inversesqrt(r2+1e-4))*.6+.4)/(r2+.8);
    }
    // The rooms are pictured for warm lamps, so a white torch comes out blue in
    // them: skin keeps its own colour.
    float lamp=sat(torch*5.),mine=max(damp.w>.5?.45:0.,.88*lamp),y=dot(c,Y);
    vec3 deep=pow(max(base,vec3(1e-5)),vec3(1.+.9*lamp));
    c=mix(c,deep/max(dot(deep,Y),1e-4)*y,mine*(1.-.6*sat(y*1.2-.5)));
    color=vec4(develop(c),1.);
}
@end
@fs coat_fs
@include_block arm_light
in vec2 armFeel;
flat in float armKind;
float hash1(uint n){
    n=(n<<13U)^n;n=n*(n*n*15731U+789221U)+1376312589U;
    return float(n&0x7fffffffU)/2147483647.;
}
// Smooth noise on the cloth. uv in mm, 250 round the arm, where it joins up:
// so many patches round, each so many mm long.
float cloth(vec2 uv,float around,float along){
    vec2 p=vec2(uv.x/250.*around,uv.y/along),i=floor(p),t=p-i;
    t=t*t*(3.-2.*t);
    float x1=mod(i.x+1.+around*4.,around),x0=mod(i.x+around*4.,around);
    uint s=uint(around)*7919U;
    uint a=uint(int(i.y)+512)*131U+s,b=uint(int(i.y)+513)*131U+s;
    return mix(mix(hash1(uint(x0)+a),hash1(uint(x1)+a),t.x),mix(hash1(uint(x0)+b),hash1(uint(x1)+b),t.x),t.y);
}
void main(){
    int kind=int(armKind+.5);
    vec3 v=normalize(viewer.xyz-armAt),n=normalize(armN);
    float open=armFeel.x,rough=.5,sheen=0.,f0=.04,wet=damp.y;
    vec3 base=vec3(.03);
    bool metal=kind==3;
    vec2 q=armUV;
    float w=fwidth(q.x)+fwidth(q.y);
    if(kind==0){
        // Waxed cotton: a fine twill, paler where it folds, darker and shinier
        // where the rain has soaked it. Rain comes down from the shoulder in runs.
        float fine=sat(1.-w*1.5),tw=q.x*6.2831853/.62+q.y*6.2831853/.95;
        float big=cloth(q,3.,110.),mid=cloth(q+40.,9.,24.),wool=cloth(q,60.,3.6);
        float run=cloth(q,34.,78.)*.62+cloth(q+90.,62.,40.)*.38,thin=cloth(q+17.,48.,52.);
        float soak=sat(wet*2.2)*max(smoothstep(170.,360.,q.y+210.*(run-.5)+60.*(big-.5)),.85*smoothstep(58.,12.,q.y+60.*(run-.5)));
        float side=q.x-187.5,near=sat(1.3-w*.7),row=1.-smoothstep(.22,.42,min(abs(side-2.6),abs(side-8.2)));
        float stitch=smoothstep(.30,.42,abs(fract(q.y/3.1)-.5));
        float sewn=q.y>30.?row*(1.-stitch)*near:0.,groove=q.y>1.?exp(-side*side/1.4)*near:0.; // the seam under the arm
        float bulge=(side-5.2)/5.5;
        float lift=sin(tw)*.000022*fine+sewn*.00012-groove*.00030+.00016*exp(-bulge*bulge)*sin(q.y*.55+5.*mid)*near+mid*.00020+wool*.00004*fine;
        vec3 px=dFdx(armAt),py=dFdy(armAt),a=cross(py,n),b=cross(n,px);
        float det=dot(px,a);
        n=normalize(n-(a*dFdx(lift)+b*dFdy(lift))/(abs(det)<1e-12?1e-12:det)*.8);
        float worn=sat(armFeel.y*smoothstep(.25,.75,wool*.6+mid*.4)*.9);
        base=vec3(.083,.080,.043)*(.72+.56*big)*(.80+.40*mid)*(.90+.20*wool)*(1.+.12*sin(tw)*fine);
        base=mix(base,vec3(.150,.138,.085),worn);
        base*=(1.-.52*pow(soak,.8))*vec3(1.,1.-.02*soak,1.+.06*soak)*(1.-.5*groove);
        base=mix(base,vec3(.150,.130,.070)*(1.-.35*soak),sewn*.85);
        rough=clamp(.66+.10*(mid-.5)-soak*(.15+.22*smoothstep(.56,.70,thin))+.10*worn,.26,.9);
        sheen=.12*(1.-soak);
    }else if(kind==1){
        // Ribbed wool: every rib a row of small Vs.
        float x=fract(q.x*.22)-.5,ph=6.2831853*(q.y/1.75-abs(x)*1.25),fine=sat(1.1-w*.9),row=cos(ph)*fine,gap=smoothstep(.30,.5,abs(x));
        base=vec3(.030,.031,.037)*(1.+.55*row)*(1.-.65*gap);
        rough=.95;sheen=.5;f0=.015;open*=1.-.55*gap;
        vec3 up=normalize(cross(n,normalize(cross(vec3(0.,0.,1.),n)+1e-4)));
        n=normalize(n+up*sin(ph)*.35*fine);
    }else if(kind==2){base=vec3(.150,.130,.070)*mix(1.,.65,sat(wet*2.));rough=.8;}
    else if(metal){base=vec3(.42,.38,.31);rough=.34;}
    else if(kind==12){base=vec3(.055,.057,.062);rough=.9;sheen=.2;}
    else{base=vec3(.05);rough=.6;}
    if(dot(n,v)<0.)n=-n;
    vec3 dn=fwidth(n);
    rough=sqrt(min(1.,rough*rough+min(.55,2.*dot(dn,dn))));
    float nv=sat(dot(n,v))+1e-3;
    vec2 ab=split(rough,nv);
    vec3 dif=metal?vec3(0.):base,spec=metal?base:vec3(f0),e=surround(n);
    float rim=pow(1.-min(1.,nv),3.);
    vec3 c=dif*e*open+surround(reflect(-v,n))*(spec*ab.x+ab.y)*sat(open*1.6)+(dif*.5+.012)*sheen*rim*e*open*4.;
    for(int i=0;i<int(rig.x);i++){
        Ray ray=lampAt(i,armAt);
        float nl=sat(dot(n,ray.l));
        if(nl<=0.)continue;
        float lit=occlusion(i,armP,nl,ray.size,sat(open*1.7-.1),12).x;
        vec3 h=normalize(ray.l+v);
        float a=max(rough*rough,.003)+ray.size*.3,k=rough*rough*.5,nh=sat(dot(n,h)),d=nh*nh*(a*a-1.)+1.;
        vec3 shine=(spec+(1.-spec)*pow(1.-sat(dot(h,v)),5.))*a*a/(d*d)*.25/((nv*(1.-k)+k)*(nl*(1.-k)+k));
        c+=ray.energy*nl*lit*(dif+shine+sheen*dif*pow(1.-min(1.,nv),2.));
    }
    vec3 way,g=screenGlow(armAt,n,way);
    c+=dif*g*open;
    vec3 beam;
    float torch=torchLight(armAt+n*.004,beam);
    if(torch>0. && kind!=6){
        vec3 h=normalize(beam+v);
        float a=max(rough,.1);a*=a;
        float k=a*.5,nl=sat(dot(n,beam)),nh=sat(dot(n,h)),d=nh*nh*(a*a-1.)+1.;
        c+=lampWhite*torch*nl*(dif+spec*a*a/(d*d)*.25/((nv*(1.-k)+k)*((nl+1e-3)*(1.-k)+k)));
    }
    if(torchBack.w>0.){
        vec3 q=torchBack.xyz-armAt;
        float r2=dot(q,q);
        c+=dif*open*lampWhite*torchBack.w*sat(dot(n,q*inversesqrt(r2+1e-4))*.6+.4)/(r2+.8);
    }
    color=vec4(develop(c),1.);
}
@end
@program hand hand_vs hand_fs
@program coat coat_vs coat_fs
@program hand_shade hand_caster face_depth
@program coat_shade coat_caster face_depth

// The two telephones of the story and the clamp on the dash, as in Swift's
// HeldScreen.metal: a slab of glass and metal with a live page behind it.
@vs phone_vs
layout(binding=0) uniform phone_pose {
    vec4 phoneX,phoneY,phoneZ,phoneAt; // axes: right, up the phone, out of the glass
    vec4 phoneEye,phoneRight,phoneFront,phoneUp;
};
layout(location=0) in vec3 mould;
layout(location=1) in vec3 facet;
layout(location=2) in vec4 finishUV; // page or millimetres, kind, sky
out vec3 heldAt;
out vec3 heldN;
out vec2 heldUV;
out vec3 heldHome;
flat out float heldKind;
out float heldSky;
void main(){
    heldAt=phoneAt.xyz+phoneX.xyz*mould.x+phoneY.xyz*mould.y+phoneZ.xyz*mould.z;
    heldN=phoneX.xyz*facet.x+phoneY.xyz*facet.y+phoneZ.xyz*facet.z;
    heldUV=finishUV.xy;heldHome=mould*1000.;heldKind=finishUV.z;heldSky=finishUV.w;
    vec3 rel=heldAt-phoneEye.xyz;
    float z=dot(rel,phoneFront.xyz);
    gl_Position=vec4(dot(rel,phoneRight.xyz)*phoneRight.w,dot(rel,phoneUp.xyz)*phoneFront.w,phoneEye.w>.5?.20*z-.011:z-.045,z);
}
@end
@fs phone_fs
layout(binding=1) uniform phone_look {
    vec4 eyeAt;     // seconds
    vec4 axisX,axisY;
    vec4 screenIs;  // 0 Jules, 1 Maya, 2 the clamp; brightness of the page; rain on it; v flip
    vec4 even[4];   // the light from all round, and which way it comes: x, y, z;
                    // w of the first: how much more of it than that stands in the glass
    vec4 lampAt[4]; // radius
    vec4 lampIs[4];
    vec4 heldFilm[3]; // the film of the room we are in
    vec4 torchAt,torchWay; // the phone's lamp in a room
};
@include_block held_torch
layout(binding=0) uniform texture2D page;
layout(binding=1) uniform texture2D crack;
layout(binding=0) uniform sampler pageSampler;
in vec3 heldAt;
in vec3 heldN;
in vec2 heldUV;
in vec3 heldHome;
flat in float heldKind;
in float heldSky;
out vec4 color;
float held1(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}
float heldNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(held1(i),held1(i+vec2(1,0)),f.x),mix(held1(i+vec2(0,1)),held1(i+1.),f.x),f.y);
}
vec3 picture(vec2 uv,float lod){
    if(screenIs.w>.5)uv.y=1.-uv.y;
    vec3 c=(lod<0.?texture(sampler2D(page,pageSampler),uv):textureLod(sampler2D(page,pageSampler),uv,lod)).rgb;
    return pow(c,vec3(2.2));
}
float heldShine(float nh,float nv,float nl,float rough){
    float a=rough*rough,q=nh*nh*(a*a-1.)+1.;
    float k=a*.5;
    return a*a/(3.14159*q*q)*.25/((nl*(1.-k)+k)*(nv*(1.-k)+k));
}
vec3 heldAir(vec3 w){return max(vec3(0),even[0].rgb+even[1].rgb*w.x+even[2].rgb*w.y+even[3].rgb*w.z);}
vec3 envelope(vec3 f0,float rough,float nv){ // Karis's fit of the split-sum table
    vec4 r=rough*vec4(-1,-.0275,-.572,.022)+vec4(1,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    return f0*(-1.04*a+r.z)+1.04*a+r.w;
}
void main(){
    int kind=int(heldKind+.5);
    int whose=int(screenIs.x+.5);
    vec3 v=normalize(eyeAt.xyz-heldAt),n=normalize(heldN);
    vec2 mm=heldHome.xy;
    vec3 base=vec3(.02),f0=vec3(.04),own=vec3(0);
    float rough=.5;
    bool metal=false;
    vec4 mark=vec4(0);
    bool glass=kind==1 || kind==2;
    // worn: how far an edge stands out; grip: where a hand holds it
    float worn=heldUV.x,grip=heldUV.y,fine=heldNoise(mm*6.),broad=heldNoise(mm*.35+7.),z=heldHome.z,up=clamp(heldN.z,0.,1.);
    if(kind==0){
        // Dark metal, and bright where its colour has gone.
        metal=true;f0=vec3(.105,.112,.125);
        rough=.30+.10*heldNoise(vec2(mm.x+mm.y,z)*vec2(.5,5.))+.10*grip*broad;
        float gone=smoothstep(.55,.95,worn*(.55+.75*broad)+.12*fine);
        f0=mix(f0,vec3(.46,.46,.45),gone*.55);rough+=gone*.10;
        float nick=smoothstep(.90,.95,heldNoise(vec2(mm.x+mm.y,z)*vec2(1.1,2.4)+31.))*smoothstep(.2,.6,worn);
        f0=mix(f0,vec3(.6),nick*.7);
    }else if(glass){base=vec3(.003);f0=vec3(.045);rough=.05;}
    else if(kind==3){
        // Soft and rubbed: greasy where the palm lies, paler where a pocket has polished the edge.
        float dirt=heldNoise(mm*.22)*.6+heldNoise(mm*.9)*.4;
        base=mix(vec3(.37,.165,.034),vec3(.19,.095,.034),clamp(smoothstep(.42,.9,dirt)*.55+grip*.35,0.,1.));
        base=mix(base,vec3(.46,.27,.10),smoothstep(.5,1.,worn)*broad*.6);
        rough=.60+.08*fine-.22*grip-.12*smoothstep(.5,1.,worn);
        float line=smoothstep(.80,.86,heldNoise(vec2(dot(mm,vec2(.94,.34))*.16,dot(mm,vec2(-.34,.94))*4.)+3.));
        base*=1.-.25*line;
    }else if(kind==4){ // and dust on what looks up
        base=vec3(.015+.012*smoothstep(.6,1.,worn)*broad+.010*smoothstep(.5,.9,heldNoise(mm*.5+11.))*up);
        rough=.40+.18*heldNoise(mm*1.5)+.05*fine;
    }else if(kind==5 || kind==11){base=vec3(.011+.010*broad*up);rough=.82;}
    else if(kind==6){base=vec3(.002,.002,.005);f0=vec3(.06,.04,.09);rough=.04;}
    else if(kind==8){ // the glass over the cameras
        base=vec3(.010,.014,.018);f0=vec3(.05);
        rough=.24+.25*smoothstep(.25,.7,heldNoise(mm*vec2(.11,.07))*heldNoise(mm*vec2(.4,.2)));
    }else if(kind==9){base=vec3(.001);f0=vec3(.01);rough=.95;}
    else if(kind==10){base=vec3(.5,.46,.34);rough=.3;}
    else{metal=true;f0=vec3(.5,.49,.47);rough=.3+.2*broad;}
    if(glass){
        vec2 uv=kind==2?heldUV:vec2(mm.x/64.3+.5,.5-mm.y/139.6),off=vec2(0);
        float drop=0.;
        float smear=heldNoise(vec2(mm.x*.09+mm.y*.02,mm.y*.05)+3.)*heldNoise(mm*vec2(.5,.16));
        rough+=.22*smoothstep(.22,.6,smear);
        if(screenIs.z>0.)for(int k=0;k<2;k++){ // each drop of rain a little lens
            float cell=k==1?4.2:9.;
            vec2 g=mm/cell+float(k)*5.3,id=floor(g);
            vec2 c=vec2(held1(id+1.7),held1(id+9.1))*.6+.2,d=(fract(g)-c)*cell;
            float R=cell*(.06+.10*held1(id+4.4))*(kind==2?.8:1.2)*step(held1(id+6.6),screenIs.z*(k==1?.30:.26)),q=length(d*vec2(1.,.88));
            if(q<R){
                float bow=sqrt(1.-q*q/(R*R));
                drop=1.;off=-d/vec2(64.3,-139.6)*(.55+.6*bow);
                n=normalize(n+(axisX.xyz*d.x+axisY.xyz*d.y)/R*.75);rough=.05;
            }
        }
        if(whose==0){
            mark=texture(sampler2D(crack,pageSampler),uv);
            vec2 lean=mark.gb-128./255.;
            n=normalize(n+(axisX.xyz*lean.x+axisY.xyz*lean.y)*.05);off+=lean*.004;
            rough=max(rough,mark.r*.5);f0=mix(f0,vec3(.35),mark.r);
        }
        if(kind==2 && screenIs.y>0.){
            own=picture(uv+off,-1.)*(whose==1?vec3(1.12,1.,.84):vec3(1))*screenIs.y*(1.-.25*drop);
            if(whose==0)own=own*(1.-.65*mark.r)+mark.r*(picture(uv,5.)*1.1+.012)*screenIs.y;
            own*=.80+.20*clamp(dot(n,v),0.,1.);
        }
    }
    if(dot(n,v)<0.)n=-n;
    float nv=clamp(dot(n,v),0.,1.)+.001,edge=(1.-min(1.,nv))*(1.-min(1.,nv));
    vec3 dif=metal?vec3(0):base,d=reflect(-v,n);
    vec3 seen=heldAir(d)*envelope(f0,glass?max(rough,.42):rough,nv)*heldSky*(kind==2?even[0].w:1.);
    vec3 c=own+dif*heldAir(n)*heldSky;
    for(int i=0;i<4;i++){
        if(lampAt[i].w<=0.)continue;
        vec3 q=lampAt[i].xyz-heldAt;
        float r2=dot(q,q),far=sqrt(r2);q/=max(far,.001);
        float nl=dot(n,q);
        if(nl<=0.)continue;
        vec3 h=normalize(q+v);
        float wide=clamp(rough+lampAt[i].w/max(far,.01)*.3,.07,1.);
        if(glass)wide=max(wide,.3);
        seen+=lampIs[i].rgb/max(r2,.01)*nl*heldSky*(dif+(f0+(1.-f0)*pow(1.-clamp(dot(h,v),0.,1.),5.))*
            heldShine(clamp(dot(n,h),0.,1.),nv,nl+.001,wide)*3.14159);
    }
    if(kind==2){
        // The words win, whatever stands behind the reader.
        seen*=.30+.7*edge;
        float most=.010+.25*edge+.5*mark.r,y=dot(seen,vec3(.3,.6,.1));
        seen*=most/(most+y);
    }
    c+=seen;
    // The page lights the edge that stands round it.
    if(screenIs.y>0. && kind!=2)
        c+=picture(vec2(.5),8.)*screenIs.y*(dif*.6+f0*.25)*smoothstep(6.,0.,max(abs(mm.x)-32.,abs(mm.y)-70.))*
            clamp(.35+dot(n,normalize(cross(axisX.xyz,axisY.xyz))),0.,1.);
    vec3 beam;
    float torch=torchLight(heldAt+n*.004,beam);
    if(torch>0. && kind!=2)c+=lampWhite*torch*clamp(dot(n,beam),0.,1.)*(dif+f0*.3);
    color=vec4(max(vec3(0.),vec3(dot(heldFilm[0].xyz,c),dot(heldFilm[1].xyz,c),dot(heldFilm[2].xyz,c))),1.);
}
@end
@program phone_thing phone_vs phone_fs

// People drawn in full, as Jules.metal has them: every point of the cloth is
// stored for every picture of the walk and of standing; head, hands and boots
// hang on joints; hair is drawn hair by hair.
@block street_person
layout(binding=0) uniform walking {
    vec4 pEye;      // where from, seconds
    vec4 pRight;
    vec4 pFront;
    vec4 pUp;
    vec4 pOrigin;   // where, yaw
    vec4 pShare;    // how much of each of the four pictures; on joints: how far the left and the right hand are closed
    vec4 pMix;      // on joints 1; how much they stand; the mirror's height; in a car 1
    vec4 pDye;      // the coat's colour; does the picture's y run down
    vec4 pDark[4];  // into the picture the strongest lamp has of them; is there one, 1 / its size, near, deep
    vec4 pLeg[4];   // left, right: how far that boot is from where the picture has it, and its turn; where it turns about, the knee, how far they lean to their left and back
    vec4 joints[27];
};
vec3 boneAt(int id,vec4 v){
    int i=id*3;
    return vec3(dot(v,joints[i]),dot(v,joints[i+1]),dot(v,joints[i+2]));
}
vec3 turnAt(vec3 p){
    float c=cos(pOrigin.w),s=sin(pOrigin.w);
    return vec3(c*p.x-s*p.y,s*p.x+c*p.y,p.z);
}
vec4 onStreet(vec3 p){
    vec3 rel=p-pEye.xyz;
    if(pUp.w<0.)rel.z=2.*pMix.z-p.z-pEye.z;
    float z=dot(rel,pFront.xyz);
    return vec4(dot(rel,pRight.xyz)*pRight.w,dot(rel,pUp.xyz)*pFront.w,z-.045,z);
}
vec4 toLamp(vec3 p,out float depth){
    vec4 q=vec4(p,1.);
    float w=dot(pDark[2],q);
    depth=(w-pDark[3].z)/pDark[3].w;
    // Above 1: into the finished face's picture, which measures early depth by that.
    return vec4(dot(pDark[0],q),dot(pDark[1],q),depth*(pDark[3].x>1.?pDark[3].x:w),w);
}
@end
@block person_cloth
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
    return n;
}
void dressed(out vec3 p,out vec3 n){
    if(pMix.x>.5){
        float hold=cloth0.x>0.?pShare.x:pShare.y;
        vec3 a=mix(cloth0.xyz,cloth1.xyz,hold)*(32767./16000.),b=mix(unpackN(vec2(cloth0.w,axis0.x)),unpackN(vec2(cloth1.w,axis1.x)),hold);
        p=vec3(0.);n=vec3(0.);
        for(int j=0;j<4;j++)if(weights[j]>0.){
            int i=int(jointIDs[j]+.5);
            p+=weights[j]*boneAt(i,vec4(a,1.));
            n+=weights[j]*boneAt(i,vec4(b,0.));
        }
    }else{
        p=(cloth0.xyz*pShare.x+cloth1.xyz*pShare.y+cloth2.xyz*pShare.z+cloth3.xyz*pShare.w)*(32767./16000.);
        n=unpackN(vec2(cloth0.w,axis0.x))*pShare.x+unpackN(vec2(cloth1.w,axis1.x))*pShare.y+
          unpackN(vec2(cloth2.w,axis2.x))*pShare.z+unpackN(vec2(cloth3.w,axis3.x))*pShare.w;
        // The leg, and a little of the coat's skirt, go with a boot that keeps its place.
        for(int k=0;k<2;k++){
            float w=weights[k];
            if(w<=0.)continue;
            vec4 o=pLeg[k*2],a=pLeg[k*2+1];
            float t=o.w*w*w,c=cos(t),s=sin(t);
            vec2 r=p.xy-a.xy,f=vec2(sin(o.w*.5),-cos(o.w*.5));
            p.xy+=vec2(c*r.x-s*r.y,s*r.x+c*r.y)-r+f*a.z*4.*w*(1.-w);
            p+=o.xyz*w;
            n.xy=vec2(c*n.x-s*n.y,s*n.x+c*n.y);
        }
        p.xy+=vec2(pLeg[1].w,pLeg[3].w)*p.z;
    }
    p=turnAt(p)+pOrigin.xyz;
    n=normalize(turnAt(n)+vec3(1e-9));
}
@end
@vs people_vs
@include_block street_person
@include_block person_cloth
out vec3 pWorld;
out vec3 pNormal;
out vec4 pTex;
out vec4 pAlbedo;
void main(){
    vec3 p,n;
    dressed(p,n);
    pWorld=p;pNormal=n;pTex=pattern;
    pAlbedo=vec4(pigment.r<0.?pDye.rgb:pigment.rgb,pigment.a);
    gl_Position=onStreet(p);
}
@end
@vs people_caster
@include_block street_person
@include_block person_cloth
out float lightDepth;
void main(){
    vec3 p,n;
    dressed(p,n);
    gl_Position=toLamp(p,lightDepth);
}
@end

// What of them stands in the way of the headlamps: headlamps.glsl.
@vs people_beam_vs
@include_block headlamp_caster
@include_block street_person
@include_block person_cloth
void main(){
    vec3 p,n;
    dressed(p,n);
    gl_Position=beamClip(p);
}
@end
@program people_beam people_beam_vs headlamp_fs

@block person_hair
layout(binding=2) uniform lock_of_hair {
    vec4 hSkull;    // where the head's joint is at rest; how much wider a hair is drawn, for having fewer
    vec4 hLook;     // root and tip radius, share of light hairs (below 0 not asked for), how alike they are
    vec4 hDye;      // its colour; 1 on the head, 0 brow, lash and beard
    vec4 hPixel;    // one pixel at a metre
    vec4 hPosts[4]; // the nearest lamps
};
layout(location=0) in vec4 walkAt;  // side
layout(location=1) in vec4 standAt; // the hair's own number
layout(location=2) in vec4 shelter; // sky, and which way it lies
layout(location=3) in vec4 walkRun; // how far along
layout(location=4) in vec4 standRun;
vec3 strandAt(float along){
    vec3 p=mix(walkAt.xyz,standAt.xyz,pMix.y)*(32767./60000.);
    float fly=standAt.w*6.283;
    p.xy+=(1.-pMix.y)*.0035*along*along*vec2(sin(pEye.w*5.9+fly),sin(pEye.w*11.8+fly*1.7)*.7); // the ends swing a little with each step
    return turnAt(boneAt(0,vec4(p+hSkull.xyz,1.)))+pOrigin.xyz;
}
@end
@block person_dark
// What the strongest lamp sees of them, in linear depth.
float litAt(vec3 p,vec4 rx,vec4 ry,vec4 rz,vec4 meta,float flip){
    if(meta.x<.5)return 1.;
    vec4 q=vec4(p,1.);
    float w=dot(rz,q);
    vec2 uv=vec2(dot(rx,q),dot(ry,q)*flip)/max(w,.01)*.5+.5;
    if(any(greaterThan(abs(uv-.5),vec2(.497))))return 1.;
    float d=(w-meta.z)/meta.w-.0012,s=0.;
    vec2 at=uv/meta.y-.5,f=fract(at);
    at=(floor(at)+.5)*meta.y;
    // Three by three, weighted by where between the dots it is.
    for(int y=-1;y<=2;y++)for(int x=-1;x<=2;x++){
        vec2 k=vec2(x==-1?1.-f.x:x==2?f.x:1.,y==-1?1.-f.y:y==2?f.y:1.);
        s+=k.x*k.y*smoothstep(-.0009,.0009,shadeAt(at+vec2(x,y)*meta.y)-d);
    }
    return s/9.;
}
@end
@vs people_hair_vs
@include_block street_person
@include_block person_hair
layout(binding=4) uniform texture2D hairShade;
layout(binding=3) uniform sampler hairNearest;
float shadeAt(vec2 uv){vec2 d=textureLod(sampler2D(hairShade,hairNearest),uv,0.).rg;return d.x+d.y/255.;}
@include_block person_dark
out vec3 kP;
out vec3 kT;
out vec4 kLock; // across, root, open, faint
out vec3 kTint;
out vec3 kGlow;
flat out float kRnd;
flat out vec3 kSkull;
vec3 lampLight(float kind){return kind>.5?vec3(95.,47.5,16.15):vec3(40.,12.8,1.2);}
float bell(float x,float b){return exp(-x*x/(2.*b*b))/(b*2.5066);}
// After Marschner and Karis: off the surface, through, and back out.
vec3 hairLight(vec3 t,vec3 l,vec3 v,vec3 tint,float rough){
    float sl=clamp(dot(t,l),-1.,1.),sv=clamp(dot(t,v),-1.,1.),cd=cos(.5*abs(asin(sv)-asin(sl)));
    vec3 lp=l-sl*t,vp=v-sv*t;
    float cp=dot(lp,vp)*inversesqrt(dot(lp,lp)*dot(vp,vp)+1e-5),ch=sqrt(clamp(.5+.5*cp,0.,1.)),b=rough*rough;
    float fr=.0465+.9535*pow(1.-sqrt(clamp(.5+.5*dot(l,v),0.,1.)),5.);
    vec3 c=vec3(.38*ch*fr*bell(sl+sv+.07,.62*rough+.10));
    c+=pow(tint,vec3(.5/max(cd,.3)))*(1.-fr)*(1.-fr)*exp(-3.65*cp-3.98)*bell(sl+sv-.035,max(b*.5,.06))*.5;
    c+=pow(tint,vec3(.8/max(cd,.3)))*fr*exp(17.*cp-16.78)*bell(sl+sv-.14,max(b*2.,.1));
    return c*3.14159265;
}
void main(){
    float along=max(0.,walkRun.w),rnd=standAt.w,side=sign(walkAt.w);
    vec3 p=strandAt(along);
    vec3 t=normalize(turnAt(boneAt(0,vec4(mix(walkRun.xyz,standRun.xyz,pMix.y),0.)))+vec3(1e-9));
    vec3 w=pEye.xyz-p;
    float far=length(w),r=mix(hLook.x,hLook.y,along)*hSkull.w*(.75+.5*rnd);
    float least=.5*hPixel.x*far*(pUp.w<0.?2.2:1.);
    float lit=litAt(p+w/far*.003,pDark[0],pDark[1],pDark[2],pDark[3],pDye.w);
    p+=normalize(cross(t,w)+vec3(1e-9))*side*max(r,least);
    // Dark hair: each keeps its own share of the colour. Or: this share of them is light and the rest dark.
    float own=.16+.75*rnd*rnd*rnd,even=.75+.25*rnd;
    vec3 dye=hDye.rgb*min(1.,.72/max(hDye.r,.01));
    vec3 tint=hLook.z<0.?dye*mix(own,even,hLook.w):
        mix(vec3(.02,.012,.008)*own,dye*even,clamp((hLook.z-fract(rnd*57.31))*5.+.5,0.,1.));
    float sky=max(0.,shelter.x),open=mix(sky,sqrt(sky),clamp(max(hLook.z,hLook.w*.6),0.,1.)); // light finds its way between pale hairs
    float root=hDye.w>.5?mix(.35,1.,smoothstep(0.,.4,along)):1.;
    vec3 v=normalize(pEye.xyz-p),e=normalize(cross(t,v)+vec3(1e-9)),n=normalize(cross(e,t)+e*side*.8),c=vec3(0.);
    if(dot(n,v)<0.)n=-n;
    for(int m=0;m<4;m++){
        vec3 l=hPosts[m].xyz-p;
        float r2=dot(l,l);
        if(r2>900.)continue;
        l/=sqrt(r2);
        // the light in the head's own frame
        float a=-pOrigin.w,cs=cos(a),sn=sin(a);
        vec3 h=vec3(cs*l.x-sn*l.y,sn*l.x+cs*l.y,l.z);
        h=joints[0].xyz*h.x+joints[1].xyz*h.y+joints[2].xyz*h.z;
        float roof=pMix.w>.5?(1.-smoothstep(.62,.90,l.z))*.75:1.;
        float see=clamp(shelter.x+dot(shelter.yzw,h),0.,1.)*(m==0?mix(.2,1.,lit):1.);
        vec3 energy=lampLight(hPosts[m].w)*(1.-smoothstep(500.,900.,r2))/(r2+1.);
        c+=energy*roof*see*root*(hairLight(t,l,v,tint,.22)*.60+tint*.10*clamp(.45+.55*dot(n,l),0.,1.));
    }
    kP=p;kT=t;kTint=tint;kRnd=rnd;
    kSkull=turnAt(boneAt(0,vec4(hSkull.xyz,1.)))+pOrigin.xyz;
    kGlow=min(c,vec3(60.));
    kLock=vec4(side,root,open,min(1.,r/least));
    gl_Position=onStreet(p);
}
@end
@vs people_hair_caster
@include_block street_person
@include_block person_hair
out float lightDepth;
void main(){
    vec3 p=strandAt(max(0.,walkRun.w));
    p+=vec3(.0006,.0004,0.)*sign(walkAt.w);
    gl_Position=toLamp(p,lightDepth);
}
@end
@vs people_hair_beam_vs
@include_block headlamp_caster
@include_block street_person
@include_block person_hair
void main(){
    gl_Position=beamClip(strandAt(max(0.,walkRun.w))+vec3(.0006,.0004,0.)*sign(walkAt.w));
}
@end
@program people_hair_beam people_hair_beam_vs headlamp_fs

@block person_light
layout(binding=1) uniform pedestrian_light {
    vec4 observer;   // where from; what lies below this is not in the mirror
    vec4 posts[4];   // the nearest lamps: where, 1 tall sodium or 0 old lantern
    vec4 around[12]; // the street's own light from six sides, low and high
    vec4 weather;    // seconds, rain, are the original pictures there, is this the mirror
    vec4 seat;       // in a car; how much light of its dials they get; how bright it is in there; the ground
    vec4 heading;    // the way they face; does the picture's y run down
    vec4 place;      // where they are, for the reflections taken nearest to them
    vec4 lampX;
    vec4 lampY;
    vec4 lampZ;
    vec4 lampMeta;
    vec4 beam;       // the player's own headlamps
    vec4 beamWay;
    vec4 beamLeft;   // what is left of each
};
vec3 airAt(vec3 p,vec3 n){
    float up=clamp((p.z-seat.w-.7)/1.9,0.,1.);
    vec3 k=n*n,c;
    int x=n.x>0.?0:1,y=n.y>0.?2:3,z=n.z>0.?4:5;
    c=k.x*mix(around[x].xyz,around[x+6].xyz,up);
    c+=k.y*mix(around[y].xyz,around[y+6].xyz,up);
    c+=k.z*mix(around[z].xyz,around[z+6].xyz,up);
    return c;
}
// In a car light comes through the windows only: not from above, and little of it below them.
float cabinAt(vec3 p,vec3 n){return smoothstep(.55,1.05,p.z-seat.w)*(.62-.38*n.z)+.05;}
vec3 hazeAt(vec3 c,vec3 p){return mix(c,vec3(.043,.058,.085),1.-exp(-.008*distance(observer.xyz,p)));}
float beamAt(vec3 p){return beamThrough(p,beam,beamWay.xyz,beamLeft.xy);}
@end
@fs people_hair_fs
@include_block headlamps
@include_block person_light
in vec3 kP;
in vec3 kT;
in vec4 kLock;
in vec3 kTint;
in vec3 kGlow;
flat in float kRnd;
flat in vec3 kSkull;
out vec4 color;
void main(){
    if(kP.z<observer.w)discard;
    vec3 v=normalize(observer.xyz-kP),t=normalize(kT),a=normalize(cross(t,v)),n=normalize(cross(a,t)+a*kLock.x*.8);
    if(dot(n,v)<0.)n=-n;
    vec3 c=airAt(kP,n)*(seat.x>.5?cabinAt(kP,n):1.)*kLock.z*(kTint*.9+.003)*kLock.y+kGlow;
    if(seat.x>.5 && seat.z>.06){ // looked at from outside: light along the edge
        vec3 out_=normalize(kP-kSkull);
        float edge=1.-abs(dot(out_,v));
        c+=(kTint*1.6+.05)*vec3(1.,.76,.52)*smoothstep(.06,.12,seat.z)*.95*edge*edge*(.35+.65*kLock.z)*clamp(.55+.45*out_.z,0.,1.);
    }
    float power=beamAt(kP);
    if(power>0.)c+=TORCH*power*kTint*kLock.y;
    // Thinner than a dot: only that share of the samples, and not the same ones for every hair.
    float f=clamp(kLock.w,0.,1.);
    color=vec4(hazeAt(c,kP),mix(f,smoothstep(-.08,.08,f-fract(kRnd*73.373+.17)),.76));
}
@end
@fs people_fs
@include_block local_rays
@include_block headlamps
@include_block person_light
layout(binding=0) uniform texture2DArray fabric;
layout(binding=1) uniform texture2D ownColor;
layout(binding=2) uniform texture2D ownShape;
layout(binding=3) uniform texture2D ownShade;
layout(binding=0) uniform sampler weave;
layout(binding=2) uniform sampler nearest;
float shadeAt(vec2 uv){vec2 d=textureLod(sampler2D(ownShade,nearest),uv,0.).rg;return d.x+d.y/255.;}
@include_block person_dark
in vec3 pWorld;
in vec3 pNormal;
in vec4 pTex;
in vec4 pAlbedo;
out vec4 color;
float sat(float x){return clamp(x,0.,1.);}
float hash1(uint n){
    n=(n<<13U)^n;n=n*(n*n*15731U+789221U)+1376312589U;
    return float(n&0x7fffffffU)/2147483647.;
}
vec2 hash22(vec2 p){
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.xx+q.yz)*q.zy);
}
vec3 lampLight(float kind){return kind>.5?vec3(95.,47.5,16.15):vec3(40.,12.8,1.2);}
vec3 envelope(vec3 f0,float rough,float nv){
    vec4 r=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    vec2 ab=vec2(-1.04,1.04)*a+r.zw;
    return f0*ab.x+ab.y;
}
float ggx(float nh,float nv,float nl,float rough){
    float a=max(rough*rough,.004),a2=a*a,d=nh*nh*(a2-1.)+1.,k=a*.5;
    return a2/(3.14159265*d*d)*.25/((nv*(1.-k)+k)*(nl*(1.-k)+k));
}
// Rough cloth sees a wider piece of the street than the smallest of its pictures
// blurs by itself: four looks round the way it goes.
vec3 broadReflection(vec3 p,vec3 d,float id,float rough){
    if(rough<.45)return boxReflection(p,d,id,rough);
    int k=int(id+.5);
    vec3 lo=pairAt(ivec2(176+k,520)).xyz,hi=pairAt(ivec2(352+k,520)).xyz,at=captureAt(id);
    vec3 way=d+mix(vec3(-1e-5),vec3(1e-5),step(vec3(0.),d)),far=max((hi+.05-p)/way,(lo-.05-p)/way);
    vec3 q=normalize(p+d*max(.05,min(far.x,min(far.y,far.z)))-at);
    vec3 a=normalize(vec3(-q.y,q.x,1e-4)),b=cross(q,a);
    float s=.42*smoothstep(.35,.75,rough);
    return .25*(localPanorama(id,normalize(q+a*s+b*s*.4),4.)+localPanorama(id,normalize(q-a*s-b*s*.4),4.)
        +localPanorama(id,normalize(q+b*s-a*s*.4),4.)+localPanorama(id,normalize(q-b*s+a*s*.4),4.));
}
vec3 mirrorAt(vec3 p,vec3 d,float rough){
    // From the two places nearest to them, as for the cars: a ray walked along
    // the street leaves ragged edges in cloth, which only shines softly.
    ivec2 slot=ivec2(clamp(place.xy+vec2(352.,80.),vec2(0.),vec2(703.,519.)));
    vec4 two=pairAt(slot);
    float a=distance(captureAt(two.x),place.xyz),b=distance(captureAt(two.y),place.xyz);
    float w=max(0.,1.-abs(b-a)*.125);
    w=.5*w*w*(3.-2.*w);
    if(b<a)w=1.-w;
    vec3 c=broadReflection(p,d,two.x,rough);
    if(w>.01)c=mix(c,broadReflection(p,d,two.y,rough),w);
    return mix(c,airAt(p,d)*.5,smoothstep(30.,60.,min(a,b)));
}
// Water on the wax: beads that stand, and drops that let go, run down the cloth
// and leave a thread behind them. q: metres on the cloth, y down it.
float beads(vec2 q,float t,float px,float wet,float rain,out vec2 tilt){
    float on=0.;
    tilt=vec2(0.);
    for(int l=0;l<2;l++){
        float s=l==0?105.:230.,seen=1.-smoothstep(.40,.95,px*s);
        if(seen<=0.)continue;
        vec2 g=q*s,cell=floor(g),h=hash22(cell+float(l)*91.),h2=hash22(cell+7.+float(l)*13.);
        if(h.x>wet*(l==0?.42:.62))continue;
        vec2 d=fract(g)-.5-(h2-.5)*.44;
        float r=.13+.17*h.y,x=length(d)/r;
        if(x<1.){float k=sqrt(max(0.,1.-x*x));tilt+=d/r*.9*seen;on=max(on,smoothstep(0.,.25,k)*seen);}
    }
    if(rain>.02){
        float w=58.,col=floor(q.x*w),h=hash1(uint(int(col)+4096)),seen=1.-smoothstep(.45,1.1,px*w);
        if(h<.55*rain*smoothstep(.35,.9,wet) && seen>0.){
            float speed=.05+.13*hash1(uint(int(col)+9000)),run=q.y*1.6+hash1(uint(int(col)+5000))*9.-t*speed*1.6,k=fract(run),id=floor(run);
            float slip=.10*sin(q.y*70.+col)+.16*(hash1(uint(int(id)+int(col)*37+70000))-.5),x=fract(q.x*w)-.5-slip,y=(1.-k)/1.6; // metres behind the drop
            float r=.17,e=length(vec2(x,min(y*w,(1./1.6-y)*w))/vec2(r,r*1.5));
            if(e<1.){tilt=vec2(x/r,.3)*seen;on=max(on,seen);}
            else if(y<.16){
                float b=abs(x)/(r*.45);
                if(b<1.){tilt+=vec2(x/(r*.45)*.6,0.)*seen*(1.-y/.16);on=max(on,.55*seen*(1.-y/.16));}
            }
        }
    }
    return on;
}
void main(){
    if(pWorld.z<observer.w)discard;
    vec3 v=normalize(observer.xyz-pWorld),ng=normalize(pNormal);
    int m=int(pTex.w); // 0 waxed cotton, 1 denim and wool, 2 skin, 3 its own colour, 4 an eye
    bool inside=m<2 && gl_FrontFacing==(weather.w<.5);
    vec2 uv=pTex.xy,dx=dFdx(uv),dy=dFdy(uv),q2=uv*fract(pTex.w)*4.,wide=fwidth(q2);
    vec3 px=dFdx(pWorld),py=dFdy(pWorld),base=pAlbedo.rgb;
    float rough=clamp(-1.-pTex.z,0.,1.),coat=0.,sheen=0.,open=sat(pAlbedo.a),damp=0.;
    // Which way the picture's x and y run over the cloth.
    vec3 u=cross(py,ng),w=cross(ng,px),tx=u*dx.x+w*dy.x,ty=u*dx.y+w*dy.y,n=ng;
    float across=inversesqrt(max(1e-18,max(dot(tx,tx),dot(ty,ty))))*(dot(px,u)>0.?1.:-1.);
    if(pTex.z>=0. && m!=3){
        vec3 s=vec3(.5,.5,.5);
        if(weather.z>.5){
            base*=textureGrad(sampler2D(ownColor,weave),uv,dx,dy).rgb;
            if(m!=4)s=textureGrad(sampler2D(ownShape,weave),uv,dx,dy).rgb;
        }else{
            base*=textureGrad(sampler2DArray(fabric,weave),vec3(uv,floor(pTex.z+.5)),dx,dy).rgb;
            if(m!=4)s=textureGrad(sampler2DArray(fabric,weave),vec3(uv,floor(pTex.z+.5)+1.),dx,dy).rgb;
        }
        if(m==4){rough=.05;coat=1.;}
        else{
            vec2 tilt=(s.rg*2.-1.)*(m==2?.8:1.15);
            n=normalize(ng*sqrt(max(.05,1.-dot(tilt,tilt)))-across*(tx*tilt.x+ty*tilt.y));
            rough=damp=s.b;
        }
    }
    if(dot(ng,v)<0. && m!=4){n=-n;ng=-ng;}
    float nv=max(sat(dot(n,v)),.06),wet=0.,soak=.35+.65*weather.y;
    vec2 tilt=vec2(0.);
    if(m==0){
        // Nothing on it stays dry in this rain; the runs are wetter still.
        wet=max(1.-smoothstep(.40,.66,rough),.45)*soak*(inside?0.:1.);
        float drop=beads(q2,weather.x,max(wide.x,wide.y),wet,weather.y,tilt);
        base*=mix(1.,.62,wet)*mix(1.,.86,drop);
        rough=mix(rough,.50,wet*.5);
        coat=max(drop,wet*(1.-smoothstep(.34,.60,damp))*.40);
        sheen=.12*(1.-wet);
        if(inside){base=vec3(.022,.021,.013);open*=.6;coat=0.;rough=.85;n=ng;}
    }else if(m==1){
        wet=(1.-smoothstep(.42,.68,rough))*soak;
        base*=mix(1.,.8,wet);rough=max(rough,.62);sheen=.35;
        if(inside)base*=.5;
    }else if(m==3){wet=.5*soak;base*=1.-.35*wet;coat=.25*wet;}
    // What turns within one dot cannot glitter.
    vec3 dn=fwidth(n),dg=fwidth(ng);
    float blur=min(.18,.5*dot(dn,dn)+.5*dot(dg,dg));
    rough=sqrt(sqrt(min(1.,rough*rough*rough*rough+blur*.6)));
    bool drops=dot(tilt,tilt)>0.;
    float slick=sqrt(sqrt((m<2 && !drops?.0200:.0010)+blur*.6));

    vec3 soft=m==2?normalize(mix(n,ng,.7)):n,e=airAt(pWorld,n);
    if(m==2){vec3 g=airAt(pWorld,soft);e=vec3(g.r,mix(g.g,e.g,.5),mix(g.b,e.b,.8));}
    e*=open;
    if(m==2)e*=.72*mix(.62,1.,open); // light from one side is what gives a face its shape
    bool car=seat.x>.5;
    float in_=car?cabinAt(pWorld,n):1.;
    e*=in_;
    if(m==4)e*=.55; // an eye lies in the shade of its lids
    // The lamps are in that light already; here is what they lose behind an arm or a hood, and their glint.
    float lit=litAt(pWorld+ng*.006,lampX,lampY,lampZ,lampMeta,heading.w);
    vec3 less=vec3(0.),glint=vec3(0.),side=vec3(0.),nc=n;
    if(coat>0. && drops){vec2 k=clamp(-tilt*vec2(1.,-1.),-.92,.92)*-.8;nc=normalize(ng*sqrt(max(.05,1.-dot(k,k)))-across*(tx*k.x+ty*k.y));}
    float ncv=max(sat(dot(nc,v)),.06);
    for(int i=0;i<4;i++){
        vec3 l=posts[i].xyz-pWorld;
        float r2=dot(l,l);
        if(r2>900.)continue;
        l/=sqrt(r2);
        vec3 h=normalize(l+v),E=lampLight(posts[i].w)*(1.-smoothstep(500.,900.,r2))/(r2+1.);
        float see=sat(open*1.7)*(i==0?lit:1.);
        if(car)E*=(1.-smoothstep(.62,.90,l.z))*.75*min(1.,in_*2.2);
        float nl=sat(dot(n,l)),fr=pow(1.-sat(dot(h,v)),5.),rim=pow(1.-min(1.,nv),3.);
        if(m==2){
            // Red light goes round the edge of the shadow, as it does in skin.
            vec3 k=clamp((vec3(dot(soft,l))+vec3(.30,.13,.08))/vec3(1.30,1.13,1.08),0.,1.);
            side+=E*k*k*.32*(i==0?mix(.12,1.,lit):sat(open*1.5));
        }else if(i==0)less=E*sat(dot(ng,l))*.32*(1.-lit);
        glint+=E*see*nl*((.04+.96*fr)*ggx(sat(dot(n,h)),nv,nl+1e-3,max(rough,.16))*1.5708+sheen*rim*base*1.6);
        if(coat>0.){
            float cl=sat(dot(nc,l));
            glint+=E*see*cl*coat*(.022+.978*fr)*min(ggx(sat(dot(nc,h)),ncv,cl+1e-3,slick),40.)*1.5708;
        }
    }
    vec3 c=base*(max(e-less,e*.28)+side*.82)+glint;
    if(m==2){ // the brightest skin keeps its colour
        float b=dot(c,vec3(.2126,.7152,.0722));
        if(b>.26)c*=(.26+(b-.26)/(1.+(b-.26)*2.4))/b;
    }
    // The street itself, in the wet cloth: the sign, the windows, the sky.
    float shut=sat(open*1.5)*(car?.35:1.);
    c+=mirrorAt(pWorld,reflect(-v,n),rough)*envelope(vec3(m==2?.028:.04),rough,min(1.,nv))*shut*(m==2?.7:1.);
    if(coat>.02){
        float fr=(.022+.978*pow(1.-min(1.,ncv),5.))*coat;
        c=c*(1.-fr)+mirrorAt(pWorld,reflect(-v,nc),slick)*fr*shut;
    }
    if(car)c+=vec3(1.,.80,.58)*smoothstep(.06,.12,seat.z)*pow(1.-min(1.,nv),3.)*.11*open;
    if(car)c+=base*vec3(1.,.93,.80)*seat.z*open*(.65+.35*n.z)
             +base*vec3(1.,.72,.48)*.035*seat.y*open*sat(dot(n,normalize(vec3(heading.xy*.8,-.6)))); // the lit dials
    float power=beamAt(pWorld+ng*.03);
    power/=1.+.12*power;
    if(power>0.){
        vec3 l=normalize(beam.xyz-pWorld),h=normalize(l+v);
        float nl=sat(dot(n,l));
        c+=TORCH*power*nl*(base+.04*ggx(sat(dot(n,h)),nv,nl+1e-3,max(rough,.16))*3.14159265);
    }
    color=vec4(hazeAt(c,pWorld),1.);
}
@end
@program pedestrians people_vs people_fs
@program pedestrian_hair people_hair_vs people_hair_fs
@program pedestrian_shade people_caster face_depth
@program pedestrian_hair_shade people_hair_caster face_depth

// The dark under a boot, the soft shadow of a lamp along the wet ground, and
// the water that leaves the hem. All flat, four corners each, made on the CPU.
@vs patch_vs
layout(binding=0) uniform patch_view {
    vec4 vEye;
    vec4 vRight;
    vec4 vFront;
    vec4 vUp;
};
layout(location=0) in vec3 patchAt;
layout(location=1) in vec4 patchST; // corner; darkness; 1 a drop
layout(location=2) in vec3 patchGlow;
out vec4 st;
out vec3 glow;
void main(){
    vec3 rel=patchAt-vEye.xyz;
    float z=dot(rel,vFront.xyz);
    st=patchST;glow=patchGlow;
    gl_Position=vec4(dot(rel,vRight.xyz)*vRight.w,dot(rel,vUp.xyz)*vFront.w,z-.045-(patchST.w>.5?0.:.00008*z),z);
}
@end
@fs patch_fs
in vec4 st;
in vec3 glow;
out vec4 color;
void main(){
    if(st.w>.5){
        float d=dot(st.xy,st.xy);
        if(d>1.)discard;
        // A drop shows what is round it: bright at the rim, and one glint.
        float up=st.y*.5+.5,a=st.z*.8;
        color=vec4(glow*(.35+.65*(1.-up)+1.6*pow(d,4.)+2.5*(1.-smoothstep(0.,.16,distance(st.xy,vec2(-.3,.45)))))*a,a);
    }else{
        vec2 d=max(abs(st.xy)-vec2(.62,.80),vec2(0.))/vec2(.38,.20);
        color=vec4(0.,0.,0.,(1.-smoothstep(0.,1.,length(d)))*st.z);
    }
}
@end
@program crowd_patch patch_vs patch_fs
