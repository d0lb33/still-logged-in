#!/bin/zsh
# people/sheet.sh NAME VIEWS: clay pictures side by side in build/people/look/NAME.png
cd "${0:A:h}/.."; OUT=$1 VIEWS=$2 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/look.py 2>&1 | grep -E "Error|Traceback|line " 
/opt/miniconda3/bin/python3 -c "
import sys;from PIL import Image
n,v=sys.argv[1:];I=[Image.open(f'build/people/look/{n}_{k}.png').convert('RGB') for k in v.split(',')]
W=sum(i.width for i in I);o=Image.new('RGB',(W,I[0].height));x=0
for i in I:o.paste(i,(x,0));x+=i.width
o.save(f'build/people/look/{n}.png')" $1 $2
