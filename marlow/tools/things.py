"""Import the Marlow's interactive props from the story author's Swift table."""
import json
import re
from pathlib import Path

def load(game):
    text=(game/'Slice/Things.swift').read_text()
    sounds=json.loads((game/'Engine/sounds.json').read_text())['sounds']
    voices=json.loads((game/'Slice/voices.json').read_text())
    props={}
    for key,body in re.findall(r'^\s*"([^"]+)": \.init\((.+)\),?\s*$',text,re.M):
        def string(field):
            m=re.search(field+r': ("(?:[^"\\]|\\.)*")',body)
            return json.loads(m[1]) if m else ''
        def number(field,default):
            m=re.search(field+r': ([0-9.]+)',body)
            return float(m[1]) if m else default
        name=string('sound')
        sound=sounds.get(name,{})
        files=sound.get('files',[sound['file']] if name else [])
        lines=re.search(r'lines: (\[[^\]]*\])',body)
        lines=json.loads(lines[1]) if lines else []
        late=re.search(r'late: \("([^"]+)", "([^"]+)"\)',body)
        after,line=late.groups() if late else ('','')
        assert all(k in voices for k in lines+[line] if k),key
        assert len(lines)<=2 and string('caption'),key
        props[key]=(files,string('caption'),*(lines+['',''])[:2],after,line,
                    number('volume',1.),number('close',2. if string('lift') else 0.),
                    number('hold',5.),number('pause',.55))
    if len(props)<35: raise ValueError("Incomplete theater prop data")
    return props

def generate(game,target):
    props=load(game)
    labels={}
    for room in ['lobby','upstairs']:
        meta=json.loads((game/f'packs/marlow/rooms/{room}/room.json').read_text())['meta']
        for o in meta['uses']: labels[room+'/'+o['id']]=o['label']
    out=['#pragma once','namespace props {',
         'struct Thing { const char *key,*label,*sound,*caption,*first,*second,*after,*late; float volume,zoom,hold,pause; };',
         'inline constexpr Thing all[]={']
    for key,(files,*values) in props.items():
        label=labels.get(key,key.split('.')[-1].capitalize()+' door')
        params=[key,label,Path(files[0]).stem if files else '',*values]
        out.append('    {'+', '.join(json.dumps(x,ensure_ascii=False) for x in params)+'},')
    out+=['};','}']
    data='\n'.join(out)+'\n'
    if not target.exists() or data!=target.read_text():target.write_text(data)
    print(f'{len(props)} interactive props')
