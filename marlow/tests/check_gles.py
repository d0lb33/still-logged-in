"""Compile and link the GLES shaders using a tiny offscreen EGL surface on macOS."""
from ctypes import (CDLL, CFUNCTYPE, byref, c_int, c_void_p, c_char_p, create_string_buffer)
import os
from pathlib import Path
import re,sys
path=Path(os.environ.get('ANDROID_HOME',Path.home()/'Library/Android/sdk'))/'emulator/lib64/gles_angle'
sdk = 'libswiftshader_lib' if 'swift' in sys.argv else 'lib'
e=CDLL(str(path/(sdk+'EGL.dylib')))
g=CDLL(str(path/(sdk+'GLESv2.dylib')))
i,p,s=c_int,c_void_p,c_char_p
def f(lib,name,result,*args):
    fn=getattr(lib,name)
    fn.restype=result
    fn.argtypes=list(args)
    return fn
def attrs(*items):
    return (i*(len(items)+1))(*items,0x3038)
if sdk=='lib':
    addr=f(e,'eglGetProcAddress',p,s)(b'eglGetPlatformDisplayEXT')
    display=CFUNCTYPE(p,i,p,p)(addr)(0x3202,None,attrs(0x3203,0x33ae))
else:
    display=f(e,'eglGetDisplay',p,p)(None)
assert display and f(e,'eglInitialize',i,p,p,p)(display,None,None), hex(e.eglGetError())
cfg=p()
n=i()
assert f(e,'eglChooseConfig',i,p,p,p,i,p)(display,attrs(0x3033,1,0x3040,0x40),byref(cfg),1,byref(n)) and n.value
ctx=f(e,'eglCreateContext',p,p,p,p,p)(display,cfg,None,attrs(0x3098,3))
assert ctx
surf=f(e,'eglCreatePbufferSurface',p,p,p,p)(display,cfg,attrs(0x3057,2,0x3056,2))
assert surf and f(e,'eglMakeCurrent',i,p,p,p,p)(display,surf,surf,ctx)
for token in (0x1f01,0x1f02):
    print(f(g,'glGetString',s,i)(token),flush=True)
text='\n'.join(Path('build/generated/'+name+'.glsl.h').read_text() for name in ['street','vehicles','hud','pond','glass','story_ui','rooms','characters'])
programs=re.findall(r'desc.vertex_func.source = \(const char\*\)(\w+)_source_glsl300es;.*?desc.fragment_func.source = \(const char\*\)(\w+)_source_glsl300es;',text,re.S)
assert programs
ids={}
def check(kind,index,operation):
    result=i()
    f(g,'glGet'+kind+'iv',None,i,i,p)(index,operation,byref(result))
    if not result:
        message=create_string_buffer(4096)
        f(g,'glGet'+kind+'InfoLog',None,i,i,p,p)(index,4096,None,message)
        raise RuntimeError((name,message.value.decode()))
for name,raw in re.findall(r'static const uint8_t (\w+)_source_glsl300es\[\d+\] = \{(.*?)\};',text,re.S):
    shader=bytes(int(x,16) for x in re.findall(r'0x([a-f0-9A-F]{2})',raw)).rstrip(b'\0')
    assert shader.startswith(b'#version 300 es')
    code=s(shader)
    index=g.glCreateShader(0x8b30 if any(fs==name for _,fs in programs) else 0x8b31)
    f(g,'glShaderSource',None,i,i,p,p)(index,1,byref(code),None)
    g.glCompileShader(index)
    check('Shader',index,0x8b81)
    ids[name]=index
for v,name in programs:
    program=g.glCreateProgram()
    g.glAttachShader(program,ids[v])
    g.glAttachShader(program,ids[name])
    g.glLinkProgram(program)
    check('Program',program,0x8b82)
    print('Linked',v,name)
print('Validated',len(ids),'stages and',len(programs),'programs.')
