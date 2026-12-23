// The player's headlamps, for everything they fall on: the road, walls, other
// cars, people. What stands in their way is in a picture of 1024 by 1024, taken
// from between them, 88 degrees wide (src/renderer.cpp, cast()). While they are
// off there is no picture. Common.h, torchLight() of the native game.
@block headlamps
layout(binding=15) uniform texture2D beamDepth;
layout(binding=7) uniform samplerShadow beamSampler;
const vec3 TORCH=vec3(1.02,.92,.74);
// from: between the lamps, how much of them burns. left: what is left of the left one and the right one.
// Dipped beams: wide and low, cut off above, with a kick toward the kerb.
float beamThrough(vec3 p,vec4 from,vec3 toward,vec2 left){
    if(from.w<.01)return 0.0;
    vec3 way=normalize(toward),side=normalize(vec3(way.y,-way.x,0)),top=cross(side,way);
    vec3 d=p-from.xyz;
    float reach=dot(d,way);
    if(reach<.05 || reach<.55*length(d))return 0.0;
    vec2 q=vec2(dot(d,side),dot(d,top))/(reach*.965689);
    if(max(abs(q.x),abs(q.y))>.99)return 0.0;
    float power=0.0;
    for(int k=0;k<2;++k){
        vec3 e=d-side*(k==0?-.56:.56);
        float along=max(dot(e,way),.05),x=dot(e,side)/along,y=dot(e,top)/along;
        float edge=.012+.10*clamp(x*1.2,0.0,1.0);
        float b=exp(-x*x*3.6)*(.16+.84*exp(-x*x*26.0))*(1.0-smoothstep(edge-.03,edge+.045,y))
                *(.12+.88*exp(-(y+.02)*(y+.02)*95.0));
        b+=.010*exp(-(x*x+y*y)*5.0);                        // what leaks over the top
        power+=b/(dot(e,e)+2.5)*(k==0?left.x:left.y);       // each for itself: one can be broken
    }
    // It dies away in front of the bumper and at the sides, where the picture ends.
    power*=620.0*from.w*(1.0-smoothstep(.55,.99,-q.y))*(1.0-smoothstep(.84,.99,abs(q.x)));
    if(power<.0005)return 0.0;
    float z=(1.0-.3/reach)*(90.0/89.7)-.0004-.0012/reach,open=0.0;
    vec2 uv=vec2(.5+.5*q.x,.5-.5*q.y);
    for(int k=0;k<4;k++)
        open+=textureLod(sampler2DShadow(beamDepth,beamSampler),vec3(uv+(vec2(float(k&1),float(k>>1))-.5)*(1.6/1024.0),z),0.0);
    return power*open*.25;
}
@end

@block headlamp_caster
layout(binding=7) uniform headlamp_view {
    vec4 lampAt;      // w: -1 where the first row of a picture is its lowest
    vec4 lampWay;     // w: half the width of what is seen from straight above, for the rain (src/renderer.cpp, cover()); 0: the headlamps
};
vec4 beamClip(vec3 p){
    if(lampWay.w>0.0){ // z: how deep that picture goes. What stands higher lies flat on its lid
        vec2 q=(p.xy-lampAt.xy)/lampWay.w;
        float deep=clamp((lampAt.z-p.z)/lampWay.z,0.0,1.0);
        return vec4(q.x,q.y*lampAt.w,lampAt.w<0.0?deep*2.0-1.0:deep,1);
    }
    vec3 side=normalize(vec3(lampWay.y,-lampWay.x,0)),top=cross(side,lampWay.xyz),d=p-lampAt.xyz;
    float reach=dot(d,lampWay.xyz);
    vec4 p4=vec4(dot(d,side)/.965689,dot(d,top)/.965689*lampAt.w,(reach-.3)*(90.0/89.7),reach);
    if(lampAt.w<0.0)p4.z=p4.z*2.0-reach; // there depth runs from -1
    return p4;
}
@end
@fs headlamp_fs
void main(){}
@end
