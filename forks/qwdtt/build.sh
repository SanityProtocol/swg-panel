#!/usr/bin/env bash
# Build our patched qWDTT server (SpaceNeuroX/proxy-turn-vk-android) for swg-panel.
#
# qWDTT is a WDTT fork whose server was rewritten into ONE flat `server.go` at the
# repo root (upstream WDTT keeps db/net/types/main under app/src/main/assets/linux-server),
# so it needs its own patch — the amurcanov one does not apply. Same model though:
# upstream ships no server binary, we build from a PINNED COMMIT and host the result.
#
# ⚠️ PIN A COMMIT, NEVER A TAG: qWDTT's v1.3.8 / v1.3.9 / v1.4.0 / v1.4.0-beta tags all
# still point at the July commit 2dd5d37f, long behind master.
#
# Usage:  ./build.sh [output-path]           (default: ./qwdtt-server)
# Env:    GOARCH=amd64|arm64  (default: host)   — same arch gate as turn.
set -euo pipefail

UPSTREAM_REPO="https://github.com/SpaceNeuroX/proxy-turn-vk-android"
UPSTREAM_SHA="81179e5476d5a761872479383e82a7404f64beb0"   # v1.5.1, 2026-12-08; our build label 1.5.1-3 (1.5.1-2 + networks.json, README «Networks behind a peer»). Bump deliberately + re-test the patch
# ⚠️ v1.4.3 MOVED the server out of the repo root into server/ and split it across a dozen files
# (buffers/connections/core/nat/obfs/optimization/...). Our 9 hunks were untouched by that split and
# apply unchanged from inside server/ — the only edit this bump needed was this path. The flag surface
# only GAINED flags (admin-cert/-key/-listen/-token-file, bot-token-file, password-file), so a unit
# written by an older node still parses.
SRC_SUBDIR="server"       # was "." — server.go + admin_api.go moved here in v1.4.3
# v1.4.4 dropped the device-owner check (authorizeDeviceOwnerLocked) from the WG and RAW connect paths. Our AUTH hunk
# no longer needs its owner-stamp save exception; every other hunk re-anchored with no fuzz. 1.4.4-2: GETCONF_RAW
# writes the store only when something differs (v1.4.4 wrote it twice per RAW session start).
# v1.5.1 (build 1.5.1-1) changed obfs/connections/raw/core and added netdiag.go + rtp_streams.go with no new flag and no
# store change; every hunk re-anchored but core.go's const block (rewritten by hand: upstream's comments around it
# changed; the interface names stay per-instance vars — README «Raw mode was single-instance»). Two new hunks: SIGHUP re-reads the
# panel-owned diag.key, and diagnostics never report a device limit under -fixed-config.

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/qwdtt-server}"
PATCH="$HERE/qwdtt-swgpanel.patch"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "[qwdtt] cloning $UPSTREAM_REPO @ $UPSTREAM_SHA"
git clone --quiet "$UPSTREAM_REPO" "$WORK/src"
git -C "$WORK/src" checkout --quiet "$UPSTREAM_SHA"

cd "$WORK/src/$SRC_SUBDIR"
echo "[qwdtt] applying qwdtt-swgpanel.patch"
patch -p1 < "$PATCH"

echo "[qwdtt] building static binary (GOARCH=${GOARCH:-host})"
export CGO_ENABLED=0 GOOS=linux
[ -n "${GOARCH:-}" ] && export GOARCH
go build -trimpath -ldflags="-s -w" -o "$OUT" .

echo "[qwdtt] built: $OUT"
"$OUT" -h 2>&1 | grep -E '^\s+-(iface|wg-addr|desired|no-nat|max-passwords|fixed-config|api-addr|raw-iface|raw-addr)' || true
