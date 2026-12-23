@vs story_vertex
layout(location=0) in vec2 pos;
layout(location=1) in vec2 uv;
layout(location=2) in vec4 bounds;
layout(location=3) in vec2 shape;
layout(location=4) in vec4 tint;
out vec2 coord;
out vec3 field;
out vec4 box;
out vec2 style;
out vec4 ink;
void main() {
    gl_Position=vec4(pos,0,1);
    coord=uv; box=bounds; style=shape; ink=tint;
    field=vec3(pos*vec2(.5,-.5)+.5,step(9.,shape.y));
    style.y-=10.*field.z;
}
@end
@fs story_fragment
layout(binding=0) uniform texture2D letters;
layout(binding=1) uniform texture2D album;
layout(binding=2) uniform texture2D fingerMask;
layout(binding=0) uniform sampler smoothInk;
in vec2 coord;
in vec3 field;
in vec4 box;
in vec2 style;
in vec4 ink;
out vec4 color;
void main() {
    color=ink;
    if(style.y<.5) {
        color.a*=texture(sampler2D(letters,smoothInk),coord).r;
    } else {
        if(style.y>1.5 && style.y<2.5) color*=texture(sampler2D(album,smoothInk),coord);
        vec2 q=abs(box.xy)-box.zw+style.x;
        float d=length(max(q,0.))+min(max(q.x,q.y),0.)-style.x;
        float px=max(fwidth(d),.001);
        if(style.y>3.5)color.a*=smoothstep(-1.4-px,-1.,d);
        else if(style.y>2.5){
            // One physical pixel of edge light, strongest on the upper rim.
            float top=clamp(.5-.5*box.y/box.w,0.,1.);
            float rim=smoothstep(-max(1.2*px,1.),-.16*px,d);
            color.rgb=mix(color.rgb,vec3(1.),rim*(.09+.25*top));
            color.a+=rim*.1*(1.-color.a);
        }
        color.a*=clamp(.5-d/px,0.,1.);
    }
    if(field.z>.5)color.a*=1.-textureLod(sampler2D(fingerMask,smoothInk),field.xy,0.).r;
}
@end
@program story_ui story_vertex story_fragment
