"""Draws one part of the light alone, to find which one differs from Swift: writes a changed copy of a shader.
  terms.py swift Room.metal OUT.metal TERM    terms.py cpp shaders/street.glsl OUT.glsl TERM   (then cpp.sh with OVERLAY=)
TERM: diffuse lit base seen image mean env n way (cpp has no mean)"""
import sys,re
kind,src,dst,term=sys.argv[1:]
s=open(src).read()
if kind=='swift':
    old="    return half4(half3(fog(c, in.world, r, f)), 1);\n}\n\n// ---------------------------------------------------------------- things that shine"
    assert s.count(old)==1
    t={'diffuse':'base * (1 - metal) * lit.e','lit':'lit.e','base':'base*.1','seen':'float3(seen)*.1','image':'image','mean':'around','env':'env*.3','n':'(n*.5+.5)*.1','way':'(lit.way*.5+.5)*.1'}[term]
    s=s.replace(old,"    c = "+t+";\n    return half4(half3(c), 1);\n}\n\n// ---- things")
else:
    old="    color=vec4(kind==5 ? c:distant(c,world,blockEye.xyz),veil);\n}"
    assert s.count(old)==1
    t={'diffuse':'base*(1.0-metal)*e','lit':'e','base':'base*.1','seen':'vec3(shown-.3)/.7*.1','image':'whole','env':'env*.3','n':'(n*.5+.5)*.1','way':'(lean*.5+.5)*.1'}[term]
    s=s.replace("        c+=image*env;\n","        c+=image*env; vec3 part="+t+";\n",1)
    i=s.index("            c+=TORCH*torch*nl*(base*(1.0-metal)+spec);\n        }\n")+len("            c+=TORCH*torch*nl*(base*(1.0-metal)+spec);\n        }\n")
    s=s[:i]+"        color=vec4(part,1); return;\n"+s[i:]
open(dst,'w').write(s)
