#!/bin/sh
# ./build.sh [output] [cflags]
# needs machin >= 0.152.0, cc and c++, and the zlib, libwebp and libdraco headers and libraries.
# DRACO=<prefix> uses a libdraco built by tools/build-draco.sh instead of the system one.
set -e
cd "$(dirname "$0")"
obj=$(mktemp --suffix=.o)
trap 'rm -f "$obj"' EXIT
c++ -O2 -std=c++11 -Ic ${DRACO:+-I"$DRACO/include"} -c c/draco_shim.cc -o "$obj"
machin encode src/*.src > diavolo.mfl
machin build diavolo.mfl -o "${1:-diavolo}" --cflags "$2" --ldflags "$obj ${DRACO:+-L$DRACO/lib} -ldraco -lstdc++ -lm"
