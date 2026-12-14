#!/bin/sh
# tools/build-draco.sh <prefix>: a pinned static libdraco (distro packages lag behind fixes)
set -e
mkdir -p "$1/lib" "$1/include"
prefix=$(cd "$1" && pwd)
[ -f "$prefix/lib/libdraco.a" ] && exit 0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q --depth 1 --branch 1.5.7 https://github.com/google/draco.git "$work/draco"
test "$(git -C "$work/draco" rev-parse HEAD)" = 8786740086a9f4d83f44aa83badfbea4dce7a1b5
cmake -S "$work/draco" -B "$work/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$work/build" --target draco_static -j"$(nproc)" >/dev/null
(cd "$work/draco/src" && find draco -name '*.h' -exec cp --parents {} "$prefix/include" \;)
cp "$work/build/draco/draco_features.h" "$prefix/include/draco/"
cp "$work/build/libdraco.a" "$prefix/lib/"
