#!/usr/bin/env bash
# Build our patched wdttplus WDTT server (Ivan4537/WDTT-Plus — admin/bot/WARP fork; server at repo root) for swg-panel.
# Same model as forks/wdtt/build.sh: pinned upstream SHA + our patch, hosted in our mirror. Usage: ./build.sh [out]  Env: GOARCH
set -euo pipefail
UPSTREAM_REPO="https://github.com/Ivan4537/WDTT-Plus"
UPSTREAM_SHA="d5b1048bf8adceb173bd6bbd6f4b042714a55055"   # tag v22 «TARVIS v22» (wdttServerVersion "22"); our build label: 22-3 (22-2 + networks.json, README «Networks behind a peer»). Upstream head = the tag (2026-12-10). Patch hand-ported from 20-1 (v21 moved NAT to server_nat.go) + two hunks: under -desired the flags beat the store, and our own leftover interface is deleted before start (README)
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="${1:-$HERE/wdtt-server}"; PATCH="$HERE/wdtt-wdttplus.patch"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
git clone --quiet "$UPSTREAM_REPO" "$WORK/src"; git -C "$WORK/src" checkout --quiet "$UPSTREAM_SHA"
cd "$WORK/src"; git apply "$PATCH"
export CGO_ENABLED=0 GOOS=linux; [ -n "${GOARCH:-}" ] && export GOARCH
go build -trimpath -ldflags="-s -w" -o "$OUT" .
echo "[wdttplus] built: $OUT"; "$OUT" -h 2>&1 | grep -E '^\s+-(iface|wg-addr|desired|no-nat|no-panel)' || true
