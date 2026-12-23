#!/bin/zsh
# people/look.sh NAME [OUT]     somebody walking through the wet street, in the game's own drawing: from the front, both sides and behind -> build/people/shots/OUT.png. Builds the test drive if it is not there (people/app.sh build).
cd "${0:A:h}/.."; n=$1; o=${2:-look_$n}; A=build/people/app; [[ -x $A/drive ]] || people/app.sh build
for r in 20 90 180 -70; do mkdir -p $A/look_$n$r; $A/drive ${PACKS:-packs}/marlow ${PACKS:-packs}/city $A/mac.metallib $A/look_$n$r 700 1200 stand=0,8 turn=0 folk=1 who=$n round=$r near=2.7 every=2 for=6 > $A/look_$n$r/log.txt 2>&1; done
/opt/miniconda3/bin/python3 -c "
import sys; from PIL import Image
I=[Image.open(f'build/people/app/look_{sys.argv[2]}{r}/{k:03d}.png').convert('RGB') for r,k in ((20,2),(90,2),(180,2),(-70,3))]; o=Image.new('RGB',(2800,1200)); [o.paste(i,(700*k,0)) for k,i in enumerate(I)]; o.save(sys.argv[1]); print(sys.argv[1])" build/people/shots/$o.png $n
