# WDTT server — ildarmaga fork (swg-panel patched build)

Second server fork in the WDTT family (alongside `../` = amurcanov). Same `wdtt://` wire, same
WRAP/GETCONF/DTLS protocol, **byte-identical crypto** — so the same client apps (anton48 iOS,
WDTT/qWDTT Android, PWDTT desktop) work against either fork.

Upstream: https://github.com/ildarmaga/wdtt — a Go workspace (`.` + `./panel` + `./server`). We build
**only** `server/cmd` (the standalone datapath server); the bundled web panel (`:2860`), subscription
server (`:2096`), SQLite panel, and Xray routing are NOT built or used — the swg-panel is the control
plane.

## Build label: `1.5.0-6` — and an honest word on the source

`1.5.0-6` = `1.5.0-5` + networks behind a peer (`networks.json`, below); `1.5.0-5` = `1.5.0-4` + live streams (`streams.json`, below).
`wdtt-ildarmaga-1.5.0-5` stays as its rollback target.


⚠️ **ildarmaga publishes no source past `ef69799`.** Its tags `1.5.40`, `1.5.55` and `1.5.61` all point
at that single docs commit, and the shipped `1.5.x` binaries were built from commits that were never
pushed (the `1.5.61` binary's `vcs.revision` is not on GitHub). So the newest *buildable* source is the
`v1.5.0` tree at `ef69799`. We build **that**, plus our patch, and label the result **`1.5.0-3`** rather
than borrow a `1.5.40`/`1.5.61` number we cannot reproduce. What an earlier note called "1.5.40-2" was in
truth source `1.5.0` + our patch; `1.5.0-3` is the same source with the K5 revocation/source fixes below, and
`1.5.0-4` adds the `-dns` flag (below).
`wdtt-ildarmaga-1.5.0-3` was published 2026-09-17, amd64 + arm64, and rig-proven on the published amd64 bytes.
`wdtt-ildarmaga-1.5.0-4` was published 2026-09-25 (Go 1.27.1, reproducible; amd64 `28aba26f…`, arm64 `4813aaf9…`).
It was rig-proven on the published amd64 bytes with `.campaign/rigs/keyless-ildarmaga-wg-q.sh` and 1.5.0-3 as the control:
T1–T7 pass on both, and the `-dns` value reaches a real client's config at start and after a SIGHUP. The original
rig's client (`kildrv`) was never saved, so this rig drives the server with the unpatched qWDTT client, which speaks
the same wire. The properties are the server's either way.

## `-dns` (`1.5.0-4`)

Upstream reads the client DNS only from `panel.db`'s inbound row, which swg-panel never writes, so every
client got `1.1.1.1` with no way to change it. `-dns a[,b]` (1–2 IPv4) sets it, with the same flag name as
the other WDTT forks. swg-noded passes it only to a build whose `-h` lists it (`_wdtt_takes_dns` in `swg-noded`).

- The override is re-applied **inside `applyInboundRuntimeSettings`**, not only at startup: every SIGHUP (one
  per password change) runs `reloadDBFromDisk → loadInboundSettings → applyInboundRuntimeSettings`, which
  resets `clientDNS` to the DB value or the default. Unit test `TestDNSOverrideSurvivesReload`; proven on the
  built bytes in a netns with a `panel.db` row saying `8.8.8.8`: the reload logged
  `DNS клиентов: 9.9.9.9,149.112.112.112`.
- Under the panel that reload never applies anything: our `panel.db` lacks `wg_keepalive_sec`, so the load
  errors. The startup line `[CFG] DNS клиентов (-dns): …` is therefore the one that shows the DNS in effect.
- An invalid value is logged as ignored and the server keeps running on the DB value or default; it does not exit.
- `go test` in `server/`: `TestGetNextRawIPUnique` and `TestRawSubnetCIDR` fail, exactly as they do on
  `1.5.0-3`'s source. They are upstream tests that assume the stock RAW subnet, which this patch makes a flag.

## Live streams — `streams.json` (`1.5.0-5`)

Under `-desired` the server keeps `<config-dir>/streams.json`: `{"<password>": <live streams>}`, `{}` when nobody is on.
A stream is one client connection in its proxy loop (a DTLS session, or a RAW one); it is live while its last inbound packet (keepalives included) is under
30 s old. Counted every 5 s; the file (0600, written to `streams.json.tmp` and renamed) is rewritten when a count moves and
at least once a minute, so its age tells the node the server is current. swg-noded believes it only while the unit runs and
the file is under 90 s old, and shows a password's count only if its store lists that password. A stand-alone server
(no `-desired`) writes nothing. Code: `swgpanel_streams.go` (the same file in the amurcanov, ildarmaga and qWDTT patches; TARVIS's has the same writer
and counts its own worker leases); per packet, the
read loop's existing `time.Now()` is compared with the stream's last second and an atomic store happens once a second — no
lock, no syscall, nothing on the downlink. Ages run on the monotonic clock. Test: `TestStreamsJSON` (live, silent > 30 s,
closed, heartbeat, write-if-changed, not written without `-desired`).

- A stream is named by its **WRAP key's password** (`lookupWrapAuth`, the map set when the key is selected), looked up
  when the stream starts proxying — not from `wrapAuthPass`, which `handleConn` reads before the handshake selects the
  key. Not by its device: `onlineUsers` and `relaySessions` take a worker that sent no GETCONF only once its WG endpoint
  port resolves to the device, a race against the device's other workers. A RAW stream enters in `runRawRelay` under its
  `password`. Both loops stamp at their top.
- A revoked password's open WG streams stay open (upstream: the per-second check goes on for a password it no longer
  knows); they carry nothing — the WG peer is gone — and are counted until the app lets them go.
- Rig (2026-12-16, local Go 1.27.1 build amd64 `d2385f06…`, arm64 `6242311c…`): `.campaign/rigs/streams-live.sh` — 9 + 9
  streams with amurcanov's own client, 1 + 1 with the qWDTT client (its extra workers ask for RAW, which this server refuses
  over DTLS); ildarmaga's own «Сессий» line agrees; a frozen device gone at 30–35 s; no file without `-desired`.
  `keyless-ildarmaga-wg-q.sh` T1–T7 + T5b as on the published `1.5.0-4`.

## Networks behind a peer — `networks.json` (`1.5.0-6`)

Under `-desired -fixed-config` a password in `desired.json` may have `nets`: up to the panel's limit of IPv4 networks its device, a router, leads
to («Сети» in the panel). The server lets their addresses in from that device and sends what goes to them to it. It keeps
`<config-dir>/networks.json`: `{"<password>": {"held": ["192.168.1.0/24"]}}`, `{}` without any, looked at every 5 s and written when it changed or is
gone (0600, written to `networks.json.tmp` and renamed). The node routes only what stands in it, and no file means a server that cannot. A
stand-alone server (no `-desired`) writes nothing. Code: `swgpanel_networks.go` (the same functions in the ildarmaga, TARVIS and qWDTT patches).

- The device's WireGuard peer gets its networks as further `allowed_ip` lines. `replace_allowed_ips` goes with them only when a network was taken
  away, so an unrelated change of `desired.json` never leaves the peer without its address for a moment.
- A password switched off in `desired.json` has no networks. The networks are IPv4 only.
- Over WireGuard only. RAW stays out of networks here, as it always was (below): a RAW session's packets from another source address are still dropped.
- Networks count as held only once every user of `desired.json` is written to the store: WireGuard gets them from the store's reload.
- Tests: `TestNetsAllowed`, `TestNetsFile`, `TestNetsPeerAddress`, `TestNetsHeldAfterItsUsers`.
- `1.5.0-5` is its rollback target: without the file the node routes no networks to its devices, and everything else works as before.

## Build

```bash
./build.sh                 # → wdtt-ildarmaga-server-amd64 (static)
GOARCH=arm64 ./build.sh    # → wdtt-ildarmaga-server-arm64
```

Requires Go 1.25 or newer (the published build used 1.27.1). `CGO_ENABLED=0` static build (pure-Go `modernc.org/sqlite`).

## Patch (`wdtt-ildarmaga.patch`, pinned to upstream `ef69799` — `v1.5.0`)

Across `server/{config,panel_db,server,server_bot,server_conn,server_raw,server_util,server_wg}.go`, `cmd/wdtt/main.go`, and
new files `server/desired_ingest.go`, `server/swgpanel_networks.go` and `server/swgpanel_streams.go` (+ tests). Adds these flags (defaults keep stock behavior when
absent):

| flag | effect |
|---|---|
| `-iface <name>` | WG interface name (multi-instance per node) |
| `-wg-addr <cidr>` | server WG address/subnet, e.g. `10.66.70.1/24` |
| `-mtu <n>` | WG MTU |
| `-max-users <n>` | per-instance password/user cap (else stock default; subnet is the real ceiling) |
| `-no-nat` | node owns host NAT/sysctls → skip `setupFullConeNAT` + `syncVPNLocalServices` + `enableBBR` (all host mutation). Under `-no-nat` the server touches only its own TUN; a clean stop self-removes the iface. |

Headless run (server-only, no panel/SQLite — falls back to flags when there's no `panel.db`):

```bash
wdtt-ildarmaga-server -iface wdtt0 -wg-addr 10.66.66.1/24 -listen 0.0.0.0:56000 \
  -wg-port 56001 -config-dir /opt/swg-wdtt/wdtt0 -password <owner> -no-nat -max-users 200
```

## Security fixes in `1.5.0-3` (NETWORKS §16 · K5)

The patch also closes the keyless-fork revocation/source defects, each proven on a namespace rig
(`cli ↔ local pion TURN ↔ server`) with the pre-fix build (`ef69799` + the flags patch only) as control:

- **WG revocation now cuts access (the key defect).** `ingestDesiredFile` used `DeleteUser(sdb, pw, nil)`,
  which left the `pw:<password>` row in `wdtt_devices`; on reload the leftover device resolved to no user,
  `bindOrphanDeviceToMainLocked` re-homed it to the **owner** password, and its WG peer was re-added — the
  revoked client kept its tunnel. Now `DeleteUser` is given the password's device rows (`pw:<password>` under
  `-fixed-config`, plus any `wdtt_user_devices` bindings), and `passwordForDeviceLocked` /
  `bindOrphanDeviceToMainLocked` resolve a `pw:<password>` device to exactly that password — never the owner —
  so a revoked password's device becomes an orphan the reload drops. Measured: live session ping after
  revoke went **3→0**; the address stays stable across reconnects and an unrelated roster change.
- **RAW source check no longer skipped for qWDTT sessions.** The relay loop skipped
  `rawIPv4SourceMatches` for `GETCONF_RAW` (qWDTT-protocol) sessions, letting such a client write any source
  into the TUN. The check now applies to every session. Measured: spoofed-source packets reaching the server
  RAW TUN went **3→0**, legit traffic unaffected.
- **RAW revocation cuts live sessions + frees the address.** Removing a password now cancels its live RAW
  sessions (`cancelRawSessionsForPassword`) and returns its pool address (`freeRawIPsForPassword`). Measured:
  live RAW session ping after revoke went **3→0**.
- **A revoke never deletes a device row another password still binds.** `wdtt_user_devices` is keyed
  `(password, device_id)`, so one `wdtt_devices` row can belong to several passwords; the revocation fix hands
  `DeleteUser` only the bindings no other password shares (unit test `TestRevokeKeepsSharedDeviceRow`, red on the
  first version of this fix). Under `-fixed-config` — how the node runs it — generated passwords get no stock bindings,
  so this guards stores that picked some up before.
- Server CPU after a WG or RAW revoke stays at idle (3–6 ticks/10 s, control 4–5): the session cancel does not leave a
  spinning reader behind.

⚠️ **ildarmaga RAW stays excluded from network shares regardless** (fail-closed policy); its WG path and its
revocation are fixed here so a revoked user loses access on every path.

## Validation (Phase 0 · R1, 2026-07-28)

Boot-verified headless on a live node under `-no-nat`: interface up on the parameterized subnet,
DTLS + WG listeners bound, **zero host mutation** (`WDTT_MANAGED` iptables count and TCP congestion
control unchanged from baseline), clean teardown (TUN self-clears, no rules to remove). The initial
`-no-nat` missed `syncVPNLocalServices`/`enableBBR`; the patch now guards all three host-mutation
paths at the function level.

Remaining Phase 0 gates for this fork: R3 (fixed-config device-agnostic peer — needs the fixed-config
patch + a GETCONF client harness) and R2 (routing/blocking datapath on a wdtt interface). Declarative
reconcile (the swg-noded integration) is deferred — ildarmaga exposes a localhost admin API
(`127.0.0.1:2861` `POST /admin/reload`) which is the likely hook, vs a `-desired` file patch.
