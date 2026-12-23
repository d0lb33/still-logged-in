// tools/cook_cars.py, tagged(): what a face is, which lamp it is, its picture and
// what of the cabin it is. How worn a point is lies between them.
@block car_tags
vec4 tagsOf(vec4 tags){
    vec2 t=round(tags.xz*255.);
    return vec4(mod(t.x,8.),floor(t.x/8.),floor(t.y/4.),mod(t.y,4.));
}
@end
@include bent_noise.glsl
// What every pixel of a car that has been in a crash asks for: bent.glsl
// writes the sheets, vehicles.glsl uses this. Bent.h and City.metal.
@block bent_harm
@include_block bent_noise
layout(binding=4) uniform bent_harm {
    vec4 hurtBox;        // as box, look, arch and pane of bent.glsl
    vec4 hurtLook;
    vec4 hurtPane;       // w: the way up of the last picture, 0 without one
    vec4 hurtLamp[3];    // what is left of each: head left, right, front indicators; tails, brakes; rear indicators, spare, 0 from far off
    vec4 hurtCrack[4];   // where a pane was hit, and how badly: windscreen, left, right, back
    vec4 hurtKind;       // 1: what lies under the bonnet
};
in vec3 made;            // which way the skin faced when new: twice as long on the bonnet, none on what is stiff
// Only splinters are left in the frame of a front lamp that was hit.
bool lensGone(vec3 h){
    if(hurtLook.y<.5 || h.y>-2.02 || h.z<.56 || h.z>.80)return false;
    float x=abs(h.x);
    vec2 left=x<.62?hurtLamp[0].xy:hurtLamp[0].zw;
    if(hurtLamp[2].w<.5 || (h.x>0.?left.x:left.y)>.001)return false; // from far off the old lamp is still in the mesh
    vec2 c=vec2(x-(x<.62?.479:.738),h.z-.678);
    return length(c)<(.60+.55*bentNoise(vec2(atan(c.y,c.x)*2.4+(h.x>0.?0.:9.),h.x>0.?0.:3.)))*.085;
}
@end

@block bent_paint
layout(binding=17) uniform texture2D scuffs;
layout(binding=18) uniform texture2DArray skinWay;
layout(binding=19) uniform texture2DArray skinHurt;
layout(binding=5) uniform sampler leafed;
vec3 openWay(vec2 e){
    vec3 n=vec3(e,1.-abs(e.x)-abs(e.y));
    if(n.z<0.)n.xy=(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);
    return normalize(n);
}
// The skin laid flat, in six sheets: from above, the bonnet by itself, left, right, front, back.
int leafOf(vec3 h){
    if(dot(made,made)>2.25)return 1;
    vec3 a=abs(made);
    if(a.y>a.x && a.y>a.z && abs(h.y)>hurtLook.z)return made.y<0.?4:5;
    return a.x>a.z?(h.x>0.?2:3):0;
}
vec2 leafAt(int leaf,vec3 p){
    if(leaf==0)return vec2(p.y/hurtBox.x+.5,p.x/hurtBox.y+.5);
    if(leaf==1)return vec2((p.y+2.20)/1.60,p.x/1.60+.5);
    if(leaf<4)return vec2(p.y/hurtBox.x+.5,(p.z-hurtBox.z)/hurtBox.w);
    return vec2(p.x/hurtBox.y+.5,(p.z-hurtBox.z)/hurtLook.x);
}
// Which way the bent skin faces: the way it faced, turned as the sheet there has turned.
vec3 bentNormal(vec3 h,vec3 n){
    if(dot(made,made)<.2)return n; // a wheel, a mirror: stiff
    int leaf=leafOf(h);
    vec3 c=leaf<2?vec3(0.,0.,1.):leaf==2?vec3(1.,0.,0.):leaf==3?vec3(-1.,0.,0.):vec3(0.,leaf==4?-1.:1.,0.);
    vec3 to=openWay(textureLod(sampler2DArray(skinWay,leafed),vec3(leafAt(leaf,h),float(leaf)),0.).rg),m=normalize(made),v=cross(c,to);
    float k=dot(c,to);
    m=m*k+cross(v,m)+v*dot(v,m)/max(1.+k,.05);
    return normalize(glassX.xyz*m.x+glassY.xyz*m.y+glassZ.xyz*m.z);
}
// Broken paint: how much of it is down to the primer, and to bare steel.
vec2 paintGone(vec3 p,int leaf,vec4 hurt){
    vec2 q=leaf<2?p.yx:leaf<4?p.yz:p.xz; // dragged along: the scratches run the long way
    vec3 near=texture(sampler2D(scuffs,wrapped),q*vec2(.9,2.6)).rgb,wide=texture(sampler2D(scuffs,wrapped),q*.37+.3).rgb;
    float flakes=hurt.x*smoothstep(.35,.62,wide.b); // it does not flake all along a crease
    float chips=smoothstep(.60,.72,flakes*.80+(near.r-.5)*.6);
    float rubbed=smoothstep(.25,1.,hurt.z)*smoothstep(.30,.70,wide.b),scratch=smoothstep(1.-rubbed*.55,1.06-rubbed*.40,near.g)*smoothstep(.02,.2,rubbed);
    return vec2(max(chips,scratch*.55),max(smoothstep(.78,.90,flakes*.80+(near.r-.5)*.6),scratch*.35*step(.6,near.r)));
}
float lampLeft(int k,vec3 h){
    bool front=h.y<0.;
    vec2 left=k==1?(front?hurtLamp[0].xy:hurtLamp[1].xy):k==2?hurtLamp[1].zw:k==3?(front?hurtLamp[0].zw:hurtLamp[2].xy):vec2(1.);
    return h.x>0.?left.x:left.y;
}
@end

@block bent_glass
layout(binding=20) uniform texture2D cracks;
layout(binding=21) uniform texture2D crumbs;
layout(binding=5) uniform sampler leafed;
// What is left of a pane: the splinters of the windscreen, which stays, and the
// crumbs round the edge of any other.
void broken(vec3 h,vec3 v,inout vec3 color,inout float alpha){
    vec3 flat_=normalize(cross(dFdx(h),dFdy(h)));
    // Taken before any way out, so that the picture knows how small it is.
    vec3 d=h-hurtCrack[0].xyz;
    vec2 at=vec2(d.x,-sign(d.z)*length(d.yz))/vec2(1.6,.8);
    vec3 star=texture(sampler2D(cracks,leafed),at+.5,-.8).rgb;
    bool front=h.y<.275,own=hurtLook.y>.5;
    vec3 door=texture(sampler2D(crumbs,leafed),vec2((h.y-(front?-.60:.275))/(front?.875:.83),1.-(h.z-.925)/.44)).rgb;
    vec4 k=vec4(0.);
    float share=1.;
    int side=h.x>0.?1:2;
    if(hurtCrack[0].w>0. && h.z>hurtPane.x && h.y<hurtPane.y && abs(h.x)<hurtPane.z && abs(flat_.y)>.4){
        k=all(lessThan(abs(at),vec2(.5)))?vec4(star,1.):vec4(0.,0.,.5,0.);
        if(!own){share=.45;k.g*=.35;k.b=.5;} // somebody sits behind it, and is to be seen
    }else if(!own && abs(flat_.x)>.6 && h.z>hurtPane.x){
        if(hurtCrack[side].w>0. && abs(hurtCrack[side].y-h.y)<.75){ // out of its frame but for a few crumbs along the edge
            if(h.z>hurtPane.x+.075+.05*bentNoise(h.yz*23.))discard;
            k=vec4(1.,0.,.5,1.);share=.5;
        }
    }else if(own && abs(flat_.x)>.6 && h.z>.90){ // a door's window: it goes to crumbs, and most of them fall
        if(hurtCrack[side].w>0. && abs(hurtCrack[side].y-(front?-.16:.69))<.62){
            if(door.g<.5)discard;
            k=vec4(door.r,0.,door.b,1.);share=.55;
        }
    }
    if(k.w<=0.)return;
    // Every splinter has moved a little: what is behind it stands beside where it was, and it catches another lamp.
    float lean=(k.b-.5)*2.;
    vec2 here=.5+.5*vec2(projected.x,projected.y*hurtPane.w)/projected.w;
    bool seen=hurtPane.w!=0.;
    vec3 e=v*v;
    vec3 street=e.x*(v.x<0.?air[0].rgb:air[1].rgb)+e.y*(v.y<0.?air[2].rgb:air[3].rgb)+e.z*(v.z<0.?air[4].rgb:air[5].rgb),glow=street*.3;
    if(seen){
        // The picture is the last one, with these cracks in it: whatever is taken
        // from it must come back weaker, or it would feed on itself.
        vec3 sum=vec3(0.);
        vec2 mid=vec2(here.x+lean*.12,hurtPane.w<0.?here.y*.55:1.-(1.-here.y)*.55);
        for(int i=0;i<9;i++)sum+=min(textureLod(sampler2D(lastScene,wrapped),clamp(mid+vec2(float(i%3)-1.,float(i/3)-1.)*vec2(.020,.034),.002,.998),0.).rgb,vec3(.6));
        glow=min(sum/9.,vec3(.35))*.45+street*.12;
        if(abs(lean)>.04){
            vec2 to=here+vec2(lean,lean*(hurtPane.w<0.?.5:-.5))*.022;
            vec3 moved=min(textureLod(sampler2D(lastScene,wrapped),clamp(to,.002,.998),0.).rgb,vec3(24.));
            color=mix(color,moved*.94+glow*abs(lean)*.10,.36);alpha=mix(alpha,1.,.36); // less than half, or picture after picture it smears
        }
    }
    float turn=.45+1.2*bentNoise(h.xz*23.); // each length of a crack catches something else
    color=mix(color,glow*1.25*turn+.012,k.r*share);alpha=mix(alpha,.97,k.r*share);
    color=mix(color,glow*1.3+.010,k.g*.9);alpha=mix(alpha,1.,k.g*.9);
}
@end

@block bent_place
layout(binding=3) uniform bent_transform {
    vec4 bentEye;
    vec4 bentRight;
    vec4 bentFront;
    vec4 bentUp;
    vec4 bentPlane;      // the mirror's height; how wide the texture of places is
    vec4 bentJoints[99]; // as joints of car_transform, and what is bolted to the body besides
};
layout(binding=22) uniform texture2D places;
@sampler_type placed nonfiltering
layout(binding=6) uniform sampler placed;
// Where the crash took this point. soft: 0 what is stiff.
vec3 goneTo(int soft){
    int w=int(bentPlane.y);
    return soft==0?vec3(0.):texelFetch(sampler2D(places,placed),ivec2(gl_VertexIndex%w,gl_VertexIndex/w),0).xyz;
}
// Whoever sits at the wheel keeps room for their head: what was close to the eye
// when the car was new hardly moves, for this eye only. e: the eye, in the car's own space.
vec3 roomy(vec3 at,vec3 gone,vec3 e){
    float sits=(1.-smoothstep(.62,.85,abs(e.x)))*smoothstep(-.9,-.6,e.y)*(1.-smoothstep(1.,1.3,e.y))*smoothstep(.85,1.,e.z)*(1.-smoothstep(1.33,1.46,e.z));
    return gone*mix(1.,smoothstep(.55,1.45,distance(at,e)),sits);
}
@end
// As car_body_vs, but each point also goes where the crash took it, and
// remembers where it was when the car was new: its lamps, its rain and its
// scratches are kept there.
@vs car_bent_vs
@include_block car_tags
@include_block bent_place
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
out vec3 made;
void main(){
    int i=int(127.0*axisJoint.w+0.5)*3,soft=int(grain.w*255.+.5);
    vec4 a=bentJoints[i],b=bentJoints[i+1],c=bentJoints[i+2];
    vec3 seat=bentEye.xyz-vec3(a.w,b.w,c.w),e=seat.x*a.xyz+seat.y*b.xyz+seat.z*c.xyz;
    vec4 p=vec4(position+roomy(position,goneTo(soft),e),1);
    // From the seat a folded bonnet may be seen, but never hides the road: what
    // stands up higher than that is pressed down, for this eye only. Not the cabin.
    if(tagsOf(tags).w==0. && p.y<-.62 && abs(e.x)<.7 && e.y>-.80 && e.y<1.2 && e.z>.95 && e.z<1.36){
        float most=e.z-.045-.135*(e.y-p.y)-.035*smoothstep(0.,.5,e.y-p.y);
        if(p.z>most)p.z=most+(p.z-most)*.10;
    }
    world=vec3(dot(p,a),dot(p,b),dot(p,c));
    home=position;
    normal=vec3(dot(axisJoint.xyz,a.xyz),dot(axisJoint.xyz,b.xyz),dot(axisJoint.xyz,c.xyz));
    made=soft==0?vec3(0.):axisJoint.xyz*(soft==2?2.:1.);
    uv=texcoord;
    atlasUV=lightCoord;
    fiber=grain.xyz;
    paint=tint;
    surface=finish;
    material=tagsOf(tags);
    wear=tags.yw;
    vec3 rel=world-bentEye.xyz;
    rel.z=(world.z-bentPlane.x)*bentUp.w+bentPlane.x-bentEye.z;
    float z=dot(rel,bentFront.xyz);
    gl_Position=vec4(dot(rel,bentRight.xyz)*bentRight.w,dot(rel,bentUp.xyz)*bentFront.w,z-0.045,z);
    projected=gl_Position;
}
@end
