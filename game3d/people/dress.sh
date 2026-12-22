#!/bin/zsh
# people/dress.sh NAME OUT LIGHT VIEWS K RES SAMPLES -> build/people/shots/OUT.png
cd "${0:A:h}/.."; NAME=$1 OUT=$2 LIGHT=$3 VIEWS=$4 K=$5 RES=$6 SAMPLES=$7 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/dress_shot.py 2>&1 | grep -E "Error|line [0-9]"
/opt/miniconda3/bin/python3 -c "
import sys; from PIL import Image
n,v,k=sys.argv[1:]; I=[Image.open(f'build/people/shots/{n}_{a}_{int(b):02d}.png').convert('RGB') for b in k.split(',') for a in v.split(',')]; o=Image.new('RGB',(sum(i.width for i in I),I[0].height)); x=0
for i in I: o.paste(i,(x,0)); x+=i.width
o.save(f'build/people/shots/{n}.png'); print(o.size)" $2 $4 $5
