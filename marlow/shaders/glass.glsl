// Instanced drops, trails, blade heaps and wipe film on the Halden's glass.
// The positions run in millimetres up and along each pane. Packing all six
// windows in one colour attachment keeps the whole job to one draw.
@vs glass_ink_vs
layout(binding=0) uniform glass_transform {
    vec4 sheet; // clip per mm, vertical sign, mm per texel
};
layout(location=0) in vec4 segment;
layout(location=1) in vec4 shape;
layout(location=2) in vec4 details;
out vec2 st;
flat out vec4 attrs;
flat out vec4 meta;
flat out vec2 way;
out vec2 spot;
void main() {
    way=spot=vec2(0.);
    vec2 side=vec2(float(gl_VertexIndex&1),float(gl_VertexIndex>>1));
    vec2 q=side*2.-1.;
    vec2 p;
    attrs=shape;
    meta=details;
    if (details.w<.5) {
        // A bead is round on its leading edge, and narrows toward the tail.
        way=segment.zw;
        float r=shape.x, pad=1.21+sheet.w/max(.001,r);
        st=q*pad;
        if(q.y<0.)st.y-=shape.y+.12;
        p=segment.xy+r*(st.y*way+st.x*vec2(way.y,-way.x));
        meta.x=r/sheet.w;
    } else if(details.w<1.5) {
        // The film on the path a drop just cleared.
        vec2 v=segment.zw-segment.xy;
        float l=max(.001,length(v));
        st=vec2(q.x,side.y);
        p=segment.xy+v*side.y+vec2(-v.y,v.x)*(q.x*shape.x/l);
    } else if(details.w<2.5) {
        // Each short stretch of rubber pushes its own widening ridge.
        vec2 v=segment.zw-segment.xy;
        vec2 along=v/max(length(v),.001);
        float w=(max(shape.x,shape.y)+sheet.w)*side.x;
        st=vec2(w,side.y);
        p=segment.xy+v*side.y+vec2(-along.y,along.x)*shape.z*w;
        way=along;
    } else if(details.w>3.5 && details.w<5.5) {
        // Fine spray, or the path a run has cleared through it.
        vec2 v=segment.zw-segment.xy, along=vec2(0.,1.);
        float l=length(v), r=shape.x+sheet.w;
        if(l>.001)along=v/l;
        st=vec2(q.x*r,q.y*r+(q.y>0.?l:0.));
        p=segment.xy+along*st.y+vec2(along.y,-along.x)*st.x;
        meta=vec4(l,sheet.w,0.,details.w);
    } else {
        // The exact quadrilateral swept by the rubber since the previous step.
        p=mix(mix(segment.xy,segment.zw,side.x),mix(shape.xy,shape.zw,side.x),side.y);
        st=p-shape.xy;
        // Beads lie where the pattern has them, in texels of the sheet.
        spot=p/sheet.w;
    }
    gl_Position=vec4((p*sheet.xy-1.)*vec2(1.,sheet.z),0.,1.);
}
@end

@fs glass_ink_fs
in vec2 st;
flat in vec4 attrs;
flat in vec4 meta;
flat in vec2 way;
in vec2 spot;
layout(binding=0) uniform texture2D breaks;
layout(binding=0) uniform sampler exactly;
out vec4 frag;
float glassHash(float p) {
    p=fract(p*.1031);
    p*=p+33.33;
    return fract(p*(p+p));
}
float glassNoise(float x) {
    float i=floor(x),k=x-i;
    return mix(glassHash(i+700.),glassHash(i+701.),k*k*(3.-2.*k));
}
// What the rubber leaves is not equally thick all along: faint arcs.
float filmAt(float r,float k) {
    return .50+.26*glassNoise(r*.11+k)+.22*pow(glassNoise(r*.9+k*3.),3.);
}
// Where it is nicked it takes nothing with it.
float nicked(float r,vec2 worn) {
    return max(1.-smoothstep(.64,1.6,abs(r-worn.x)),1.-smoothstep(.44,1.1,abs(r-worn.y)));
}
void main() {
    // Premultiplied bend, film, cover. Unsigned RGBA8 works on GLES and Metal.
    if(meta.w<.5) {
        vec2 q=st;
        if(q.y<0.){
            q.y/=1.12+attrs.y;
            q.x/=1.-.42*min(1.,attrs.y)*smoothstep(0.,1.,-q.y);
        }
        float big=smoothstep(1.2,3.5,attrs.w);
        float seed=attrs.z*40.;
        float a=atan(q.y,q.x+.00001);
        float rim=1.+big*(.10*sin(2.*a+seed)+.07*sin(3.*a+seed*2.3)+.04*sin(5.*a+seed*1.7));
        float l=length(q)/rim;
        float cover=clamp((1.-l)*meta.x+.5,0.,1.);
        vec2 n=q/rim*(.55+.45*l)*mix(1.,l,.5*big);
        vec2 slope=(way*n.y+vec2(way.y,-way.x)*n.x)*.92;
        frag=vec4(clamp(slope*.5+.5,0.,1.)*cover,0.,cover);
    } else if(meta.w<1.5) {
        frag=vec4(0.,0.,attrs.y*clamp((1.-abs(st.x))*attrs.x+.5,0.,1.),0.);
    } else if(meta.w<2.5) {
        // Up from the rubber, a long smooth back, a round steep front.
        float w=mix(attrs.x,attrs.y,st.y);
        if(w<.5)discard;
        float s=meta.x+st.y*attrs.w,d=st.x,t=meta.y,fast=min(meta.z*.5,1.);
        float p=clamp(d/w,0.,1.),cover=clamp(w-d+.5,0.,1.);
        vec2 n=vec2((attrs.x-attrs.y)/attrs.w*p*1.2,mix(-.22,.30,smoothstep(0.,.7,p))+.72*pow(p,5.));
        n+=.07*vec2(sin(s*.11+t*13.+d*.16),1.3*sin(d*.30-t*19.+s*.05))*fast*(1.-p*p);
        vec2 slope=way*n.x+vec2(-way.y,way.x)*attrs.z*n.y;
        frag=vec4(clamp(slope*.5+.5,0.,1.)*cover,0.,cover);
    } else if(meta.w<3.5) {
        float r=length(st)-3.,which=floor(meta.z/1000.);
        float k=floor(which*.5)*57.+fract(which*.5)*26.;
        float film=mix(filmAt(r,k),1.,nicked(r,vec2(meta.y,meta.z-which*1000.)));
        frag=vec4(0.,0.,max(0.,film-meta.x),0.);
    // On the sheet that stays, blue is the cover: blending can take that
    // away again, and only ever adds to alpha.
    } else if(meta.w<5.5) {
        vec2 d=vec2(st.x,st.y-clamp(st.y,0.,meta.x));
        float cover=clamp((attrs.x-length(d))/meta.y+.5,0.,1.);
        if(meta.w>4.5)frag=vec4(0.,0.,0.,cover);
        else {
            cover*=mix(.55,.95,smoothstep(.5,1.,attrs.x));
            // It is drawn upright, across running to the right.
            frag=vec4(clamp(d/attrs.x*.4+.5,0.,1.),1.,1.)*cover;
        }
    } else if(meta.w<6.5) {
        frag=vec4(0.,0.,0.,1.-.75*nicked(length(st)-3.,meta.xy));
    } else {
        // The film has thinned: beads form wherever it is thin enough by now.
        vec4 p=texelFetch(sampler2D(breaks,exactly),ivec2(spot)&511,0);
        float now=meta.x,was=meta.y;
        if(meta.z>999.){
            float film=filmAt(length(st)-3.,meta.z-1000.);
            now=max(0.,film-meta.x);was=film-meta.y;
        }
        if(p.b<=0. || p.a<now || p.a>=was)discard;
        float k=meta.y>1.5?1.:p.b;     // the first of all are simply there
        frag=vec4((p.rg*2.-1.+p.b)*.5*k,p.b*k,k);
    }
}
@end
@program glass_ink glass_ink_vs glass_ink_fs

@vs glass_copy_vs
layout(binding=0) uniform glass_copy {
    vec4 flip;
};
out vec2 st;
void main() {
    st=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
    gl_Position=vec4((st*2.-1.)*vec2(1.,flip.z),0.,1.);
}
@end
@fs glass_copy_fs
layout(binding=0) uniform texture2D fineSheet;
layout(binding=0) uniform sampler fineNear;
in vec2 st;
out vec4 frag;
void main() {
    vec3 w=textureLod(sampler2D(fineSheet,fineNear),st,0.).rgb;
    frag=vec4(w.rg,0.,w.b);
}
@end
@program glass_fine glass_copy_vs glass_copy_fs

// The sheet once more, smaller: every texel the mean of all it covers.
@fs glass_less_fs
layout(binding=0) uniform texture2D whole;
layout(binding=0) uniform sampler between;
layout(binding=1) uniform glass_less { vec4 how; }; // a texel of the whole, how many pairs of them each way, 1 = the top row comes first
in vec2 st;
out vec4 frag;
void main() {
    int n=int(how.z+.5);
    vec2 at=how.w>.5?vec2(st.x,1.-st.y):st;
    vec4 sum=vec4(0.);
    for(int y=0;y<n;y++)for(int x=0;x<n;x++)
        sum+=textureLod(sampler2D(whole,between),at+(vec2(float(x),float(y))*2.+1.-float(n))*how.xy,0.);
    frag=sum/float(n*n);
}
@end
@vs glass_less_vs
out vec2 st;
void main() {
    st=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
    gl_Position=vec4(st*2.-1.,0.,1.);
}
@end
@program glass_less glass_less_vs glass_less_fs
