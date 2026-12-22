#!/bin/zsh
# people/mouths.sh OUT LIGHT VIEWS RES SAMPLES "shape=w ..." "shape=w ..." ...: one row of pictures for each expression
cd "${0:A:h}"; O=$1 L=$2 V=$3 R=$4 N=$5; shift 5; i=0; W=${NAME:-sam}
for a in "$@"; do i=$((i+1)); /opt/miniconda3/bin/python3 cast.py $W ${=a} >/dev/null || exit 1; FROM=pose NAME=$W SCRIPT=cast_shot.py ./shots.sh ${O}_$i $L $V $R $N; done
/opt/miniconda3/bin/python3 -c "
import sys, math; from PIL import Image
o, n, c = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = [Image.open(f'../build/people/shots/{o}_{i+1}.png') for i in range(n)]; w, h = I[0].size; P = Image.new('RGB', (c * w, math.ceil(n / c) * h))
for k, i in enumerate(I): P.paste(i, ((k % c) * w, (k // c) * h))
P.save(f'../build/people/shots/{o}.png')" $O $i ${COLS:-2}
