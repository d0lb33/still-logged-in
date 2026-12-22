#!/bin/zsh
# people/cloth/peek.sh POSE [quick]: drop the clothes and look at them in clay
cd "${0:A:h}/../.."; /opt/miniconda3/bin/python3 people/cloth/_j_drape.py $1 $2 | tail -3; POSE=$1 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P people/cloth/peek.py 2>&1 | grep -E "Error|line "
/opt/miniconda3/bin/python3 -c "
from PIL import Image
I=[Image.open(f'build/people/coat/peek{i}.png').convert('RGB') for i in range(4)]; o=Image.new('RGB',(2080,1000)); [o.paste(x,(520*i,0)) for i,x in enumerate(I)]; o.save('build/people/coat/peek.png')"
