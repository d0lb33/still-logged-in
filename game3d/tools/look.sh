#!/bin/bash
# tools/look.sh NAME [key=value ...]   one live picture to build/live/NAME.png
cd "$(dirname "$0")/.."; n=$1; shift
exec build/harness packs/marlow build/mac.metallib "build/live/$n.png" ${SIZE:-1600 900} "$@"
