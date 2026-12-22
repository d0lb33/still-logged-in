import sys; from PIL import Image; import numpy as np
n=sys.argv[1]; i=Image.open(f'../art/people/{n}_color.png');h=Image.open(f'../art/people/{n}_height.png')
o=Image.new('RGB',(2400,1200));o.paste(i.resize((1200,1200),1),(0,0));o.paste(i.crop((1300,1300,2050,2050)).resize((600,600)),(1200,0));o.paste(i.crop((1500,2250,2250,3000)).resize((600,600)),(1800,0))
a=np.asarray(h).astype(float)/65535-.5
for k,(x,y) in enumerate(((1300,1300),(1500,2250))):o.paste(Image.fromarray(np.uint8(np.clip(a[y:y+600,x:x+600]*700+150,0,255))).convert('RGB'),(1200+600*k,600))
o.save('../build/people/look/skin.png')
