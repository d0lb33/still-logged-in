#!/bin/zsh
# people/cloth/walk_peek.sh NAME: four moments of a fallen walk in clay -> build/people/coat/wpeek.png
cd "${0:A:h}/../.."; for a in 0 16 32 48; do AT=$a POSE=walk_$1 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/cloth/peek.py 2>&1 | grep -E "Error|line "; for i in 0 1 2 3; do mv build/people/coat/peek$i.png build/people/coat/w${a}_$i.png; done; done
/opt/miniconda3/bin/python3 -c "
from PIL import Image; import os
o=Image.new('RGB',(2000,1124))
for n,a in enumerate((0,16,32,48)):
    for i in range(4): p=f'build/people/coat/w{a}_{i}.png'; x=Image.open(p).convert('RGB').crop((60,60,460,960)).resize((250,562)); o.paste(x,((n%2)*1000+i*250,(n//2)*562)); os.remove(p)
o.save('build/people/coat/wpeek.png')"
