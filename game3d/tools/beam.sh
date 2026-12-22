#!/bin/bash
# tools/beam.sh   the projector's beam from three places in the auditorium, to build/live/beam.png
cd "$(dirname "$0")/.."; bash tools/harness.sh >/dev/null 2>&1; i=0
for v in "0,13.7,1.76 0,37,3.6" "5,14,1.76 -2,30,4" "1,24,0.9 0,11.6,8"; do set -- $v; tools/look.sh beam-$i rooms=house levels=1,0,1 beam=1 eye=$1 look=$2 | tail -1; i=$((i+1)); done
/opt/miniconda3/bin/python3 -c "
from PIL import Image
o=Image.new('RGB',(900,1518)); [o.paste(Image.open(f'build/live/beam-{i}.png').convert('RGB').resize((900,506)),(0,506*i)) for i in range(3)]; o.save('build/live/beam.png')"
