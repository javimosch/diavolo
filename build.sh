#!/bin/sh
# needs machin (https://github.com/javimosch/machin) >= 0.152.0, a C compiler and zlib headers
set -e
cd "$(dirname "$0")"
machin encode src/*.src > diavolo.mfl
machin build diavolo.mfl -o diavolo
