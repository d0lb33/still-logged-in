#!/bin/zsh
# people/clip.sh OUT LIGHT VIEW STEP RES SAMPLES: a strip in build/people/shots/OUT.png
cd "${0:A:h}/.."; export FRAMES=${FRAMES:-build/people/clip}; export PICS=$FRAMES/pic_$1; LIGHT=$2 VIEWS=$3 STEP=$4 RES=$5 SAMPLES=$6 LOOK=${LOOK:-14,0} /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/clip_shot.py 2>&1 | grep -E "Error|line [0-9]"
/opt/miniconda3/bin/python3 -c "
import sys, glob; from PIL import Image
I=[Image.open(p).convert('RGB') for p in sorted(glob.glob(sys.argv[1]+'/*.png'))]; w,h=I[0].size; c=8; o=Image.new('RGB',(c*w,-(-len(I)//c)*h))
for k,i in enumerate(I): o.paste(i,((k%c)*w,(k//c)*h))
o.save(f'build/people/shots/{sys.argv[2]}.png'); print(len(I), o.size)" $PICS $1
