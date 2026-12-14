#!/bin/sh
# tools/release-notes.sh <version>: install lines, then that version's changelog section
set -e
cat <<NOTES
Check and look at glTF models without Blender or a GPU. Linux x86-64, static.

    curl -fsSL https://github.com/javimosch/diavolo/releases/latest/download/install.sh | sh
    diavolo guide

To pin this version: \`curl -fsSL https://github.com/javimosch/diavolo/releases/download/v$1/install.sh | DIAVOLO_VERSION=v$1 sh\`

## Changes
NOTES
awk -v v="## $1" '$0==v{on=1;next} /^## /{on=0} on' "$(dirname "$0")/../CHANGELOG.md"
