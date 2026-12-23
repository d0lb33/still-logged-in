@vs hud_vs
layout(location=0) in vec2 pos;
layout(location=1) in vec2 uv;
layout(location=2) in vec4 tint;
out vec2 coord;
out vec4 ink;
void main(){
    coord=uv;ink=tint;gl_Position=vec4(pos,0,1);
}
@end
@fs hud_fs
layout(binding=0) uniform texture2D glyphs;
layout(binding=0) uniform sampler maskSampler;
layout(binding=1) uniform texture2D chart;
layout(binding=2) uniform texture2D localPlan;
layout(binding=1) uniform sampler sheetSampler;
in vec2 coord;
in vec4 ink;
out vec4 color;
void main(){
    if(coord.x>7.5) {
        // The same letter out of focus: the dark that keeps it legible.
        float shade=textureLod(sampler2D(glyphs,maskSampler),coord-vec2(8,0),3.).r;
        color=vec4(ink.rgb,ink.a*clamp(shade*1.7,0.,1.));
    } else if(coord.x>3.5) {
        vec2 uv=coord-vec2(4,0);
        vec3 mapColor=texture(sampler2D(localPlan,sheetSampler),uv).rgb;
        if(any(lessThan(uv,vec2(0))) || any(greaterThan(uv,vec2(1))))mapColor=vec3(.031,.055,.094);
        color=vec4(mapColor,ink.a);
    } else if(coord.x>1.5)color=texture(sampler2D(chart,sheetSampler),coord-vec2(2,0));
    else {
        float coverage=texture(sampler2D(glyphs,maskSampler),coord).r;
        color=vec4(ink.rgb,ink.a*coverage);
    }
}
@end
@program hud hud_vs hud_fs
