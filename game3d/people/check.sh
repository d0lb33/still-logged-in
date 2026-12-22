#!/bin/zsh
# people/check.sh OUT WHAT: a plain look at a grip from four sides -> build/people/shots/OUT.png
cd "${0:A:h}/.."; CHECK=1 OUT=$1 WHAT=$2 SAMPLES=24 RES=600 ASPECT=0.9 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/fp.py 2>&1 | grep -E "Error|Trace|line "
/opt/miniconda3/bin/python3 -c "
import sys;from PIL import Image
I=[Image.open(f'build/people/shots/{sys.argv[1]}_{k}.png').convert('RGB') for k in range(4)];o=Image.new('RGB',(sum(i.width for i in I),I[0].height));x=0
for i in I:o.paste(i,(x,0));x+=i.width
o.save(f'build/people/shots/{sys.argv[1]}.png')" $1
