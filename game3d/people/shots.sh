#!/bin/zsh
# people/shots.sh OUT LIGHTS VIEWS [RES] [SAMPLES]: lit pictures, side by side in build/people/shots/OUT.png
cd "${0:A:h}/.."; OUT=$1 LIGHT=$2 VIEWS=$3 RES=${4:-1100} SAMPLES=${5:-96} /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/${SCRIPT:-shot.py} 2>&1 | grep -E "Error|Traceback|line [0-9]|SHOT" | grep -v "^SHOT" 
/opt/miniconda3/bin/python3 -c "
import sys;from PIL import Image
n,l,v=sys.argv[1:];I=[Image.open(f'build/people/shots/{n}_{a}_{k}.png').convert('RGB') for a in l.split(',') for k in v.split(',')]
W=sum(i.width for i in I);o=Image.new('RGB',(W,max(i.height for i in I)));x=0
for i in I:o.paste(i,(x,0));x+=i.width
o.save(f'build/people/shots/{n}.png')" $1 $2 $3
