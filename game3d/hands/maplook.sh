#!/bin/zsh
# pictures of the maps: colour, and the height lit from one side, whole and a corner at full size.  hands/maplook.sh WHO x y NAME -> build/hands/shots/NAME.png
cd "${HANDS_OUT:-$(dirname $0)/../build/hands}/maps" && /opt/miniconda3/bin/python3 -c "
import sys; from PIL import Image; import numpy as np; w=sys.argv[1]
c=Image.open(f'{w}_color.png'); a=c.resize((1100,1100),Image.LANCZOS); h=np.load(f'{w}_h.npy').astype(np.float32); gy,gx=np.gradient(h); s=(0.5+(-gx*8+gy*8)*1.2).clip(0,1); im=Image.fromarray((s*255).astype(np.uint8)).convert('RGB'); o=Image.new('RGB',(2200,2200)); o.paste(a,(0,0)); o.paste(im.resize((1100,1100),Image.LANCZOS),(1100,0)); x,y=map(int,sys.argv[2:4]); o.paste(c.crop((x,y,x+1100,y+1100)),(0,1100)); o.paste(im.crop((x,y,x+1100,y+1100)),(1100,1100)); o.save(f'../shots/{sys.argv[4]}.png')" $@
