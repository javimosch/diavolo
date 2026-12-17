#!/bin/sh
# ./build.sh [output] [cflags]
# needs machin >= 0.153.0, cc and c++, and the zlib, libpng, libjpeg, libwebp and libdraco headers
# and libraries. DRACO=<prefix> takes libdraco from a tools/build-draco.sh build instead of the system.
set -e
cd "$(dirname "$0")"
obj=$(mktemp --suffix=.o)
img=$(mktemp --suffix=.o)
trap 'rm -f "$obj" "$img"' EXIT
c++ -O2 -std=c++11 -Ic ${DRACO:+-I"$DRACO/include"} -c c/draco_shim.cc -o "$obj"
cc -O2 -Ic ${DRACO:+-I"$DRACO/include"} -c c/image_shim.c -o "$img"
machin encode src/*.src > diavolo.mfl
machin build diavolo.mfl -o "${1:-diavolo}" --cflags "$2" --ldflags "$img $obj ${DRACO:+-L$DRACO/lib} -ldraco -lpng -ljpeg -lwebp -lz -lstdc++ -lm"
