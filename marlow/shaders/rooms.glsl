// The same world-space geometry participates in street depth testing. Doors
// rotate around their original hinges without sliding the baked UVs.
@block room_lens
layout(binding=0) uniform room_camera {
    vec4 roomEye;
    vec4 roomRight;
    vec4 roomForward;
    vec4 roomUp;
    vec4 hinge;
    vec4 lift;
    vec4 destination;
    vec4 rotation;
};
vec3 heldDirection(vec3 v){
    vec4 q=normalize(rotation);
    return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);
}
vec3 turned(vec3 p) {
    if(lift.w>0.)return mix(lift.xyz,destination.xyz,lift.w)+heldDirection(p-lift.xyz);
    mat2 rot=mat2(hinge.zw,vec2(-hinge.w,hinge.z));
    return vec3(hinge.xy+rot*(p.xy-hinge.xy),p.z);
}
vec4 projectRoom(vec3 p) {
    vec3 d=p-roomEye.xyz;
    float depth=dot(d,roomForward.xyz);
    return vec4(dot(d,roomRight.xyz)*roomRight.w,dot(d,roomUp.xyz)*roomForward.w,depth-.045,depth);
}
@end

// Pack linear metres for the comparison pass. A real depth attachment
// selects the nearest surface, including the two rotating front leaves.
@vs torch_vs
@include_block room_lens
layout(location=0) in vec3 position;
out float metres;
void main(){
    gl_Position=projectRoom(turned(position));
    metres=gl_Position.w;
}
@end
@fs torch_fs
in float metres;
out vec4 color;
void main(){
    float z=min(metres/24.0,1.0)*255.0;
    color=vec4(floor(z)/255.0,fract(z),0,1);
}
@end
@program torch_depth torch_vs torch_fs

@vs room_vs
@include_block room_lens
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec2 uv;
layout(location=3) in vec2 lightUV;
out vec3 world;
out vec3 projected;
out vec3 n;
out vec2 st;
out vec2 lm;
flat out int volume;
flat out float lifted;
void main(){
    mat2 turn=mat2(hinge.zw,vec2(-hinge.w,hinge.z));
    world=turned(position);
    lifted=lift.w;
    n=lift.w>0.?heldDirection(normal.xyz):vec3(turn*normal.xy,normal.z);
    st=vec2(uv.x,1.0-uv.y);
    lm=vec2(lightUV.x,1.0-lightUV.y);
    volume=int(clamp(normal.w*127.0+.5,0.0,3.0));
    gl_Position=projectRoom(world);
    projected=gl_Position.xyw;
}
@end

@fs room_fs
layout(binding=1) uniform room_light {
    vec4 viewer;
    vec4 torch;
    vec4 signal;
    vec4 state;  // upstairs, phone glow, time, exposure
    vec4 encoding; // ASTC HDR, mirror mode, floor height, vertical UV sign
    vec4 handset;  // lamp origin, shadow enabled
    vec4 beamX;    // lamp right and up axes with projection scales
    vec4 beamY;
    vec4 origin[4];
    vec4 lower[4];
    vec4 upper[4];
};
layout(binding=2) uniform room_material {
    vec4 tint;   // color, kind
    vec4 finish; // roughness range, metal, normal scale
    vec4 layers; // clearcoat, sheen, metal map, emission
    vec4 maps;
};
layout(binding=0) uniform texture2D roomNight;
layout(binding=1) uniform texture2D roomDirection;
layout(binding=2) uniform texture2D roomLamps;
layout(binding=3) uniform texture2D roomBooth;
layout(binding=4) uniform texture2D roomPan0;
layout(binding=5) uniform texture2D roomPan1;
layout(binding=6) uniform texture2D roomPan2;
layout(binding=7) uniform texture2D roomPan3;
layout(binding=8) uniform texture2D roomColor;
layout(binding=9) uniform texture2D roomShape;
layout(binding=10) uniform texture2D roomAge;
layout(binding=11) uniform texture2D roomOccluders;
layout(binding=12) uniform texture2D roomFloor;
layout(binding=0) uniform sampler linearClamp;
layout(binding=1) uniform sampler linearTile;
in vec3 world;
in vec3 projected;
in vec3 n;
in vec2 st;
in vec2 lm;
flat in int volume;
flat in float lifted;
out vec4 color;

vec3 hdr(vec3 q) { return (exp2(q*16.0)-1.0)/256.0; }
vec3 irradiance(vec3 q) { return encoding.x>.5?q:hdr(q); }
float unit(float x) { return clamp(x,0.0,1.0); }

// Project the ray onto the walls of the local probe box. This keeps the
// reflected doors anchored to the terrazzo as the player walks past them.
vec3 reflection(vec3 ray, float rough){
    vec3 lo=lower[volume].xyz,hi=upper[volume].xyz;
    vec3 point=clamp(world,lo+.005,hi-.005);
    vec3 side=mix(lo,hi,step(vec3(0),ray));
    vec3 span=abs(side-point)/max(abs(ray),vec3(.0001));
    vec3 at=point+ray*min(span.x,min(span.y,span.z));
    vec3 r=normalize(at-origin[volume].xyz+vec3(.00001));
    vec2 uv=vec2(.5+atan(r.x,r.y)/6.283185,.5-asin(clamp(r.z,-1.0,1.0))/3.141593);
    float lod=rough*6.5;
    vec3 q;
    if(volume==0) q=textureLod(sampler2D(roomPan0,linearTile),uv,lod).rgb;
    else if(volume==1) q=textureLod(sampler2D(roomPan1,linearTile),uv,lod).rgb;
    else if(volume==2) q=textureLod(sampler2D(roomPan2,linearTile),uv,lod).rgb;
    else q=textureLod(sampler2D(roomPan3,linearTile),uv,lod).rgb;
    return hdr(q);
}

// Tangents follow each mesh's texture coordinates, including mirrored labels.
vec3 perturb(vec3 normal, vec2 bump) {
    vec3 u=cross(dFdy(world),normal),v=cross(normal,dFdx(world));
    vec2 a=dFdx(st),b=dFdy(st);
    vec3 x=u*a.x+v*b.x,y=u*a.y+v*b.y;
    float scale=inversesqrt(max(1e-18,max(dot(x,x),dot(y,y))));
    return normalize(normal+scale*(x*bump.x+y*bump.y));
}

// A small tent of depth comparisons softens moving edges without filtering
// unrelated near/far depths together. Increase receiver bias at grazing angles.
float unblocked(vec3 p,float facing) {
    vec3 d=p-handset.xyz;
    float z=dot(d,torch.xyz);
    if(handset.w<.5 || z<.06 || z>23.9)return 1.0;
    vec2 uv=vec2(dot(d,beamX.xyz)*beamX.w,dot(d,beamY.xyz)*beamY.w*encoding.w)*(.5/z)+.5;
    ivec2 size=textureSize(sampler2D(roomOccluders,linearClamp),0);
    vec2 pixel=uv*vec2(size);
    ivec2 center=ivec2(floor(pixel));
    if(any(lessThan(center,ivec2(1))) || any(greaterThanEqual(center,size-1)))return 1.0;
    float slope=sqrt(max(0.0,1.0-facing*facing))/max(facing,.24);
    float bias=.0025+(1.25+1.85*slope)*2.0*z/(beamX.w*float(size.x));
    float sum=0.0, total=0.0;
    for(int y=-1;y<=1;++y)for(int x=-1;x<=1;++x){
        ivec2 cell=center+ivec2(x,y);
        vec2 weights=max(vec2(0),vec2(1.5)-abs(vec2(cell)+.5-pixel));
        float w=weights.x*weights.y;
        vec2 depth=texelFetch(sampler2D(roomOccluders,linearClamp),cell,0).rg;
        float metres=24.0*(depth.x+depth.y/255.0);
        sum+=w*smoothstep(z-bias-.002,z-bias+.002,metres);
        total+=w;
    }
    return sum/total;
}

// The floor and its virtual image coincide at the mirror plane. Retain the
// parallax probe at screen edges where the reflected view runs out.
vec3 polished(vec3 probe,vec3 bump,float rough) {
    vec2 uv=.5+.5*projected.xy/projected.z*vec2(1,encoding.w);
    uv+=.018*vec2(dot(bump,beamX.xyz),dot(bump,beamY.xyz)*encoding.w);
    vec2 margin=min(uv,1.0-uv);
    float weight=smoothstep(0.0,.055,min(margin.x,margin.y));
    vec2 blur=vec2(.014,.026)*rough;
    vec3 live=textureLod(sampler2D(roomFloor,linearClamp),uv,0.0).rgb*4.0;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv+blur,0.0).rgb;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv-blur,0.0).rgb;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv+vec2(blur.x,-blur.y),0.0).rgb;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv+vec2(-blur.x,blur.y),0.0).rgb;
    return mix(probe,live*(.125/state.w),weight*.94);
}

void main() {
    if(encoding.y<-.5 && world.z<encoding.z+.007)discard;
    vec4 tex=texture(sampler2D(roomColor,linearTile),st);
    vec4 shape=texture(sampler2D(roomShape,linearTile),st);
    vec4 light=texture(sampler2D(roomNight,linearClamp),lm);
    vec3 lean=texture(sampler2D(roomDirection,linearClamp),lm).rgb*2.0-1.0;
    vec2 age=encoding.x>.5?texture(sampler2D(roomAge,linearClamp),lm).rg:vec2(.5,light.a);
    vec3 lamps=irradiance(texture(sampler2D(roomLamps,linearClamp),lm).rgb);
    vec3 cabinet=irradiance(texture(sampler2D(roomBooth,linearClamp),lm).rgb);
    vec3 toEye=viewer.xyz-world;
    float dist=max(.001,length(toEye));
    vec3 v=toEye/dist;
    vec3 ng=normalize(n);
    if(dot(ng,v)<-.02) ng=-ng;
    vec3 normal=perturb(ng,(shape.rg*2.0-1.0)*finish.w*maps.y);
    vec3 dn=fwidth(normal);
    float rough=clamp(mix(finish.x,finish.y,shape.b)+age.g-.5,.03,1.0);
    rough=sqrt(min(1.0,rough*rough+min(.18,.4*dot(dn,dn))));
    float nv=unit(abs(dot(normal,v)));
    vec3 base=tint.rgb*(age.r*2.0)*mix(vec3(1),tex.rgb,maps.x);
    int kind=int(tint.w+.5);
    if(kind==1 && tex.a<.50) discard;
    float fresnel=pow(1.0-nv,5.0);
    float metal=finish.z*mix(1.0,shape.a,layers.z);
    vec3 f0=mix(vec3(.04),base,metal);
    vec3 f=mix(f0,vec3(1),fresnel);
    vec3 lit=irradiance(light.rgb)*clamp(1.0+dot(normal-ng,lean)*1.4,.38,1.85);
    // The marquee spills under the doors. Its diffuse bounce follows the
    // lobby light bake and falls off towards the locked stalls.
    if(state.x<.5){
        float door=exp(-.42*max(0.0,world.y-.75));
        lit+=cabinet+lamps*(vec3(.37,.19,.12)*door+.20);
        lit+=vec3(1.0,.49,.18)*door*.25*unit(dot(normal,normalize(vec3(0,-3,2)-world)));
    } else {
        // Emergency light in the switchbacks, fading to moonlight in the booth.
        lit+=lamps*mix(.026,.12,smoothstep(3.0,6.0,world.x));
    }
    lit+=vec3(.003,.004,.006);
    vec3 ray=reflect(-v,normal);
    vec3 env=reflection(ray,rough*(1.0-.55*layers.x));
    if(encoding.y>.5 && state.x<.5 && abs(world.z-encoding.z)<.006 &&
       ng.z>.97 && layers.x>.25 && finish.y<.25)
        env=polished(env,normal-ng,rough);
    vec3 c=base*((1.0-metal)*lit+layers.w);
    c+=env*(f+.065*layers.x)*(1.0-.64*rough);
    c+=layers.y*base*lit*pow(1.0-nv,3.0);
    // Warm rows of canopy bulbs reflect in the lacquer and metal outside.
    if(state.x<.5 && world.y<1.1 && normal.y<-.05){
        float spill=(1.0-smoothstep(.70,1.10,world.y))*unit(-normal.y);
        vec3 warm=vec3(1.0,.55,.27);
        float catchLight=pow(unit(dot(ray,normalize(vec3(0,-2,2)))),8.0);
        c+=spill*warm*(.034+.19*base+f*(.16+.82*catchLight));
    }
    // The phone LED has a softly feathered hotspot and a wider spill.
    vec3 l=handset.xyz-world;
    float range=max(length(l),.01);
    l/=range;
    float a=dot(-l,torch.xyz);
    float beam=(.25*smoothstep(.54,.96,a)+.75*smoothstep(.885,.996,a));
    float energy=beam*torch.w/(range*range+.65);
    if(energy>.00015)energy*=unblocked(world,abs(dot(ng,l)));
    vec3 h=normalize(l+v);
    float highlight=pow(unit(dot(h,normal)),mix(160.0,3.0,rough));
    vec3 flash=vec3(.82,.91,1.0)*energy*unit(dot(l,normal));
    c+=flash*(base*(1.0-metal)+f*highlight*(1.0-rough)*2.7);
    // Ring light on the desk and its cool bounce through the booth doorway.
    vec3 q=signal.xyz-world;
    float falloff=signal.w/(dot(q,q)+.14);
    c+=base*vec3(.31,.62,1.0)*falloff*(.24+.76*unit(dot(normal,normalize(q))));
    // Desk occlusion is baked into the resting pose. Restore the cool
    // window bounce on the raised prop, with a soft rim along its silhouette.
    if(lifted>0.0){
        float sky=unit(dot(normal,normalize(vec3(-.4,.2,.8)+v*.62)));
        c+=.12*lifted*vec3(.74,.86,1.)*(base*(.11+.42*sky)+f0*(.08+.42*sky*sky)+.06*fresnel);
    }
    float alpha=1.0;
    if(kind==2){
        alpha=.14+.71*fresnel;
        c=env*base+.03*lit+flash*.055;
    }
    if(kind==3) c=base*(layers.w+.018);
    if(kind==4) c=vec3(.27,.62,1.0)*(.075+state.y*3.7);
    float air=1.0-exp(-dist*mix(.005,.012,state.x));
    c=mix(c,vec3(.011,.012,.016),air);
    color=vec4(c*state.w,alpha);
}
@end
@program interior room_vs room_fs
