#!/usr/bin/env bash
# Build the csqtt 2.6.0 server (line 2.5's build since 1.8.13) from our csqtt repository at its pinned commit, with that
# source's own recipe: ci/Dockerfile.server (Rust, Zig and cargo-zigbuild pinned) and ci/build-server.sh — the recipe its
# release and the Android app's built-in server cores are made with. There is no patch of ours here: the swg-panel
# integration is in the source. The result must BE the app's core, byte for byte: it is checked against the sha256 the app's
# own manifest (assets/csqtt.server-provenance.json) names, and nothing is left in <out-dir> when it differs.
#
# Usage:  bash forks/csqtt/2.6/build.sh <out-dir> [amd64|arm64]     (default arch: amd64)
# Needs:  git, docker (an amd64 host; both arches are cross-compiled).
# csqtt is PolyForm-Noncommercial-1.0.0 — build only for non-commercial use.
set -euo pipefail
REPO="https://github.com/SanityProtocol/csqtt.git"
PIN="a49780d56b28214cda7feb03c4758980bc4290d3"   # v2.6.0
SHA_amd64="753ba7a2c153b894be80701037488badfdf1213a3e635f84a49f6828f8502c7e"
SHA_arm64="d1632f22f118ed586e4a38cbf062203e8a701a5d0a875f5c753f0b91fa758aff"
IMAGE="swg-csqtt-2.6-build"
OUT="${1:?usage: build.sh <out-dir> [amd64|arm64]}"
ARCH="${2:-amd64}"
case "$ARCH" in
  amd64) WANT="$SHA_amd64" ;;
  arm64) WANT="$SHA_arm64" ;;
  *) echo "arch must be amd64|arm64" >&2; exit 2 ;;
esac

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git init -q "$WORK/csqtt"
git -C "$WORK/csqtt" fetch -q --depth 1 "$REPO" "$PIN"
git -C "$WORK/csqtt" checkout -q --detach "$PIN"
docker build -q -t "$IMAGE" -f "$WORK/csqtt/ci/Dockerfile.server" "$WORK/csqtt/ci" >/dev/null
CSQTT_SERVER_IMAGE="$IMAGE" bash "$WORK/csqtt/ci/build-server.sh" "$WORK/csqtt" "$ARCH" "$WORK/out"

GOT="$(sha256sum "$WORK/out/csqtt-linux-$ARCH" | cut -d' ' -f1)"
if [ "$GOT" != "$WANT" ]; then
  echo "built $GOT, but the app's $ARCH core is $WANT — not the same server, nothing written" >&2; exit 1
fi
mkdir -p "$OUT"
install -m 0755 "$WORK/out/csqtt-linux-$ARCH" "$OUT/csqtt-server-linux-$ARCH"
echo "built: $OUT/csqtt-server-linux-$ARCH = the app's own core ($GOT)"
