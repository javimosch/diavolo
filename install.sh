#!/bin/sh
# Install diavolo (static Linux x86-64 binary), checksum verified.
#   curl -fsSL https://github.com/javimosch/diavolo/releases/latest/download/install.sh | sh
# DIAVOLO_DIR   where to put it (default ~/.local/bin)
# DIAVOLO_VERSION  a tag such as v0.5.0 (default: latest release)
set -eu
die() { echo "diavolo install: $1" >&2; exit 1; }
[ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ] || die "only Linux x86-64 binaries are published; build from source (see README)"
command -v curl >/dev/null || die "curl is required"
command -v sha256sum >/dev/null || die "sha256sum is required"
repo=https://github.com/javimosch/diavolo/releases
if [ -n "${DIAVOLO_VERSION:-}" ]; then base=$repo/download/$DIAVOLO_VERSION; else base=$repo/latest/download; fi
dir=${DIAVOLO_DIR:-$HOME/.local/bin}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL -o "$tmp/diavolo-linux-amd64" "$base/diavolo-linux-amd64" || die "download failed"
curl -fsSL -o "$tmp/SHA256SUMS.txt" "$base/SHA256SUMS.txt" || die "download failed"
(cd "$tmp" && sha256sum -c SHA256SUMS.txt >/dev/null) || die "checksum mismatch"
mkdir -p "$dir"
# rename into place, so a running diavolo is never overwritten
cp "$tmp/diavolo-linux-amd64" "$dir/.diavolo.new"
chmod 755 "$dir/.diavolo.new"
mv "$dir/.diavolo.new" "$dir/diavolo"
echo "installed $("$dir/diavolo" version) at $dir/diavolo"
case ":$PATH:" in *":$dir:"*) ;; *) echo "note: $dir is not on PATH" ;; esac
