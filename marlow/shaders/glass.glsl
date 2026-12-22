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
void main() {
    vec2 side=vec2(float(gl_VertexIndex&1),float(gl_VertexIndex>>1));
    vec2 q=side*2.-1.;
    vec2 p;
    attrs=shape;
    meta=details;
    if (details.w<.5) {
        // A bead is round on its leading edge, and narrows toward the tail.
        vec2 way=segment.zw;
        float r=shape.x, pad=1.21+sheet.w/max(.001,r);
        st=q*pad;
        if(q.y<0.)st.y-=shape.y+.12;
        p=segment.xy+r*(st.y*way+st.x*vec2(way.y,-way.x));
        meta.xy=way;
        meta.z=r/sheet.w;
    } else if(details.w<1.5) {
        // A thin run on the path a drop just cleared.
        vec2 v=segment.zw-segment.xy;
        float l=max(.001,length(v));
        meta.xy=vec2(-v.y,v.x)/l;
        st=vec2(q.x,side.y);
        p=segment.xy+v*side.y+vec2(-v.y,v.x)*(q.x*shape.x/l);
    } else if(details.w<2.5) {
        // Each short stretch of rubber pushes its own widening ridge.
        vec2 v=segment.zw-segment.xy;
        vec2 along=v/max(length(v),.001);
        float w=mix(shape.x,shape.y,side.y);
        st=vec2(side.x,side.y);
        p=segment.xy+v*side.y+vec2(-along.y,along.x)*shape.z*w*side.x;
        meta.xy=along;
    } else {
        // The exact quadrilateral swept by the rubber since the previous step.
        p=mix(mix(segment.xy,segment.zw,side.x),mix(shape.xy,shape.zw,side.x),side.y);
        st=side;
    }
    gl_Position=vec4((p*sheet.xy-1.)*vec2(1.,sheet.z),0.,1.);
}
@end

@fs glass_ink_fs
in vec2 st;
flat in vec4 attrs;
flat in vec4 meta;
out vec4 frag;
void main() {
    // Premultiplied bend, film, cover. Unsigned RGBA8 works on GLES and Metal.
    if(meta.w<.5) {
        vec2 q=st;
        if(q.y<0.){
            q.y/=1.12+attrs.y;
            q.x/=1.-.42*min(1.,attrs.y)*smoothstep(0.,1.,-q.y);
        }
        float big=smoothstep(.9,3.4,attrs.x);
        q.x+=.095*big*min(1.,attrs.y)*sin(4.7*q.y+attrs.z*44.)*smoothstep(0.,.8,-q.y);
        float seed=attrs.z*40.;
        float a=atan(q.y,q.x+.00001);
        float rim=1.+big*(.10*sin(2.*a+seed)+.07*sin(3.*a+seed*2.3)+.04*sin(5.*a+seed*1.7));
        float l=length(q)/rim;
        // Street focus softens submillimetre drops and the rim of large runs.
        float cover=clamp((1.-l)*meta.z*.68+.5,0.,1.)*attrs.w;
        vec2 n=q/rim*(.55+.45*l)*mix(1.,l,.5*big);
        vec2 slope=(meta.xy*n.y+vec2(meta.y,-meta.x)*n.x)*.92;
        frag=vec4(clamp(slope*.5+.5,0.,1.)*cover,0.,cover);
    } else if(meta.w<1.5) {
        float t=1.-abs(st.x);
        float cover=.34*t*attrs.y;
        vec2 slope=meta.xy*st.x*.36;
        frag=vec4((slope*.5+.5)*cover,.28*t*attrs.y,cover);
    } else if(meta.w<2.5) {
        float p=st.x;
        float rise=mix(-.22,.30,smoothstep(0.,.7,p))+.72*pow(p,5.);
        float cover=min(1.,mix(attrs.x,attrs.y,st.y)*.6)*(1.-smoothstep(.87,1.,p));
        vec2 slope=meta.xy*((attrs.x-attrs.y)*.09*p)+vec2(-meta.y,meta.x)*attrs.z*rise;
        frag=vec4(clamp(slope*.5+.5,0.,1.)*cover,0.,cover);
    } else {
        float r=st.x*465.;
        float groove=.56+.075*sin(r*.78)+.065*sin(r*2.1+1.5*sin(r*.1))+.083*sin(r*.26);
        float worn=min(abs(r-meta.y),abs(r-meta.z));
        float film=clamp(groove+.4*(1.-smoothstep(.6,2.,worn))-meta.x,0.,1.);
        frag=vec4(0.,0.,film,0.);
    }
}
@end
@program glass_ink glass_ink_vs glass_ink_fs
