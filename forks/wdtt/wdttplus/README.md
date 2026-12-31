# WDTT server — TARVIS (ex WDTT Plus) fork (swg-panel patched build)

Upstream: https://github.com/Ivan4537/WDTT-Plus — the admin / Telegram-bot / WARP-exit fork of WDTT. Its app is called
**TARVIS** since v21 (the repository, the Android package `com.wdtt.plus` and our fork id `wdttplus` did not change). The
server is the Go package at the repo root; same `wdtt://` wire, WRAP / GETCONF / DTLS protocol as the rest of the WDTT family.
swg-panel is the control plane: the bot, the admin socket and every node-side service reachable from inside the
tunnel are off under our flags.

## Pin and label

| | |
|---|---|
| upstream commit | `d5b1048bf8adceb173bd6bbd6f4b042714a55055` (tag `v22` «TARVIS v22», 2026-12-06; upstream's head on 2026-12-10) |
| our build label | **22-3**: 22-2 + networks behind a peer (`networks.json`, below); 22-2 = 22-1 + live streams (`streams.json`, below). `wdtt-wdttplus-22-2` is its rollback target. |
| 22-1 | v22 plus this patch — the 20-1 patch hand-ported, and two hunks for what v21 changed under the node (below). Local Go 1.27.1 build: amd64 `85c50306…`, arm64 `28d48851…` (a second build from a fresh clone gives the same bytes). `wdtt-wdttplus-20-1` (v20 `d450e132`; amd64 `29d9b791…`, arm64 `0448de1e…`) stays as its rollback target. |
| note | `wdttServerVersion` is `"22"` at this tag, so `--version` prints `22` |

Tags move; the commit is the pin. Earlier pins: v20 `d450e132`, v18 `b3935b94`, v15 `3038b8dd`. Since v21 upstream also
tags its Windows app (`windows-v22.0.0`, the same commit); the server is built from the Android/server tag `v22`.

### The port to v22

Five of the 20-1 patch's ten hunks no longer applied and were ported by hand: the version line, `-no-nat` (v21 moved NAT
into `server_nat.go`: the guard now sits at the top of `setupFullConeNAT` there), the swg-panel flags (before
`flag.Parse`, beside v21's own new ones), `enableBBR` (removed upstream — v21 stopped tuning the host, so the hunk that
skipped it went with it), and the shutdown (v21 removes its own interface and network journal itself; the hunk that ran
`ip link del` there is gone). The rest applied unchanged. Then two new hunks, both only under `-desired`:

- **The node's flags beat the store.** v21's `initDB` reads `-password` (and `-admin`, `-bot-token`) only on the first
  install, and a stored `dns` beats `-dns`. The node passes both at every start, so under v22 as released a fork switch
  onto it died (swg-noded completes a qWDTT store with `"main_password": ""`, which v21 refuses), and an owner password
  or client DNS set in the panel never reached the server. With `-desired`, a given `-password` and `-dns` win, as up to
  v20; without it, upstream's rule. (`-max-passwords` too lost to the store, but only the bot and the admin CLI read it —
  both off under `-no-panel` — so it is left alone.)
- **Our own leftover interface is deleted before start.** v21 refuses to start when its interface exists (both
  backends), and a kernel WireGuard link outlives its process: after a crash, an OOM kill or a SIGKILL the server never
  came back (systemd retries for ever; a Docker node relaunches it into the same refusal). With `-desired` the name is
  the node's, one per instance, so the server runs `ip link del <-iface>` first, as v20 did.

Go tests: upstream's 147 plus ours (`swgpanel_fixed_test.go`, `swgpanel_flags_test.go`) pass with Go 1.27.1; the flags
test goes red with either half of the first hunk taken out. The second is proven by the rig below (it needs root).

### What v21–v22 changed on the server, against the node

- **Start-up checks.** At every start, before anything else, v21 locks `<config-dir>/.database.lock`, makes the config
  dir 0700, and refuses a config dir reached through a symlink, writable by group or others, or **not owned by the user
  the server runs as** (`readServerNetworkLease`). The node lays every config dir itself, as root, and runs the server as
  root, so this holds on bare metal, NixOS and Docker; a hand-made dir owned by someone else stops the server.
- **The store**: every entry gains a `limits` object (quotas, speed limits — the bot's and the admin CLI's, off under
  `-no-panel`); unknown fields are kept on save; an expired password is kept, not purged, until its `purge_after`. The
  node never sets `purge_after`, and its reconcile removes every password the panel dropped, as before. 20-1 reads a v22
  store (its decoder ignores `limits`).
- **GETCONF** adds `# WDTT_TRAFFIC_STATUS=1` and `# WDTT_SERVER_VERSION=22` — comment lines, like v20's
  `# WDTT_TRANSPORTS=uplink2`; every client in the rig below reads the config as before.
- New flags `-network-cleanup`, `-manage-input` (unused by the node), SIGTERM's hard exit 2 s → 30 s (the sessions are
  closed at once, so a stop is still quick), Go modules updated (x/crypto 0.59, x/net 0.62, x/sys 0.50; pion/dtls unchanged).

### What v19–v20 changed on the server, and the v20 app against 18-2

- **A new uplink transport.** The server adds `# WDTT_TRANSPORTS=uplink2` to the GETCONF reply, and a client that
  sees it opens its workers with `WDTT_UPLINK2` (framed, loss-adaptive uplink, `pathprobe/`) instead of `WDTT_MUX1`.
  Every connect is still WG + DTLS + WRAP.
- **The v20 app still works with 18-2.** It always runs in `auto` (`TransportMode.kt`), and `auto` picks `uplink2`
  only when the authenticated GETCONF advertises it (`go_client/transport_modes.go`). Against 18-2, which advertises
  nothing, it falls back to `WDTT_MUX1`, which 18 serves. The changelog says the same ("Приложение и сервер
  сохраняют совместимость с предыдущими версиями"). `compatibility-contract.env` (`WDTT_SERVER_VERSION="20"`) binds
  only the app's own SSH deploy (`deploy.sh` refuses a mismatched binary it installs itself), which never runs
  against a panel-managed node. Proven on the rig below with the real v20 client.
- **No new in-tunnel request makes the node act.** `-no-panel` still refuses the same five (`WDTT_UPDATE1`,
  `WDTT_UPDATE_APK1`, `WDTT_HTTPS_POST1`, `WDTT_DEPLOY1`, `WDTT_DEPLOY_CHUNK1`). The refusal sits right before
  upstream's own handlers, after the uplink unwrap. Where exactly does not change what it catches: an unwrapped uplink
  payload that is not a WireGuard packet ends the session, so a request always arrives unframed (a build with the refusal
  moved before the unwrap refused them too). The rig sends the four requests the client has commands for —
  `WDTT_DEPLOY_CHUNK1` only follows a `WDTT_DEPLOY1` start, which is refused first. `WDTT_TRANSPORT_METRICS` is only an environment switch for the server's
  own log.
- Tests: upstream's 90 server tests plus ours pass on 18-2, its 92 on 20-1 (Go 1.25.14 and 1.27.1), and its `go_client`
  tests on both (Go 1.27.1: the client needs Go ≥ 1.26).

## Build

```bash
./build.sh                 # → ./wdtt-server (static, CGO_ENABLED=0)
GOARCH=arm64 ./build.sh
```

Needs Go ≥ 1.26 (upstream `go.mod` since v21: `go 1.26.0`, `toolchain go1.26.11`). The published builds use Go 1.27.1
(`golang:1.27.1-bookworm`; `go version` on the 18-2, 20-1 and 22-1 binaries says so; locally `GOTOOLCHAIN=go1.27.1`). The
build is reproducible: one image gives the same binary from a fresh clone as from a local tree.

## What the patch adds (`wdtt-wdttplus.patch`: `server.go`, `server_nat.go`, `server_runtime.go`, `wg_backend.go`, `swgpanel_networks.go`, `swgpanel_streams.go` and four test files)

| change | effect |
|---|---|
| `-iface`, `-wg-addr`, `-mtu` | interface name, subnet and MTU become flags, so several instances can run on one node. Stock defaults are kept. The address pool follows `-wg-addr`. |
| `-no-nat` | the node owns NAT, forwarding and sysctls, so the server skips `setupFullConeNAT` (and, up to v20, `enableBBR`) |
| `-fixed-config` | one keypair and one address per password, on any device (the device key is `pw:<password>`) |
| `-desired <file>` | the panel owns the password set. It is reconciled on boot, on SIGHUP and when the file's mtime changes. A password that is gone or deactivated loses its WireGuard peer and device, and its WRAP key, which cuts the live session. Expiry belongs to the panel, so the expiry janitor is off. |
| reconcile skips owner devices | devices of the node-owned `-password` (listed in the admin profile) are never reaped. Before this, every unrelated roster change cut the owner's session. |
| reconcile logs `saveDB()` failures | persistence is strict since v17. A failed save now logs `[DESIRED] … база не сохранена` instead of being ignored. |
| reconcile clears a stale device binding | under `-fixed-config`, GETCONF presents `pw:<password>` and binds it. A password already bound to a client's own device ID (a store from before `-fixed-config`, or adopted from a stock server) was refused with `device_mismatch` on **every** device, that one included. Reconcile now moves such a binding onto `pw:<password>` (18-2), and the old device row goes with it, keeping its address and keys. The only exception is a row the owner or another password still names: then the binding is cleared, the next GETCONF gets a fresh address, and the old row is reaped. Either way the old device is marked unbound in the binding history, as every other unbind path does, and a moved binding is recorded as active on its key. A binding to a `pw:` row is only cleared: that row is another password's fixed-config device. Who holds a row is counted before anything moves, so two passwords sharing one never depend on map order (`migrateFixedBindingsLocked`, test `TestMigrateFixedBindingsKeepsTheAddressAndNeverTakesASharedRow`). |
| `-desired`: flags beat the store (22-1) | a given `-password` and `-dns` win over `passwords.json`, as up to v20 (above) |
| `-desired`: own interface deleted (22-1) | `ip link del <-iface>` before the backend starts, as v20 did (above) |
| `-no-panel` | no admin socket, no Telegram bot. In-tunnel requests that make the **node** act for a client are answered with an error frame and never run: `WDTT_UPDATE1` (GitHub release metadata), `WDTT_UPDATE_APK1` (APK download of up to 200 MB), `WDTT_HTTPS_POST1` (a POST to any public HTTPS host) and `WDTT_DEPLOY1` / `WDTT_DEPLOY_CHUNK1` (the admin relay). Without the flag, upstream behaviour is unchanged. |

The v17+ backup scheduler is left in place. It does nothing unless a backup policy is enabled, and only the admin socket
or the bot can enable one, both of which are off under `-no-panel`.

The node runs it as (`swg-noded` `_wdtt_unit_text` / `_wdtt_argv`):

```bash
wdtt-server -iface wdtt0 -wg-addr 10.66.66.1/24 -listen 0.0.0.0:56000 -wg-port 56001 -config-dir <dir> \
  -desired <dir>/desired.json -no-nat -password <owner> -max-passwords <n> -fixed-config -no-panel
```

### Live streams — `streams.json` (22-2)

Under `-desired` the server keeps `<config-dir>/streams.json`: `{"<password>": <live streams>}`, `{}` when nobody is on.
A stream is one DTLS session in its proxy loop; it is live while its last inbound packet (keepalives included) is under
30 s old. Counted every 5 s; the file (0600, written to `streams.json.tmp` and renamed) is rewritten when a count moves and
at least once a minute, so its age tells the node the server is current. swg-noded believes it only while the unit runs and
the file is under 90 s old, and shows a password's count only if its store lists that password. A stand-alone server
(no `-desired`) writes nothing. Code: `swgpanel_streams.go` (the other three WDTT forks' patches carry the same writer with a registry
of its own; do not copy theirs over this one: here the worker leases are the registry); per packet, the
read loop's existing `time.Now()` is compared with the stream's last second and an atomic store happens once a second — no
lock, no syscall, nothing on the downlink. Ages run on the monotonic clock. Test: `TestStreamsJSON` (live, silent > 30 s,
closed, heartbeat, write-if-changed, not written without `-desired`).

- A stream here is a worker lease (`accessWorkerLease`): every DTLS session is admitted with one under its access identity
  (named by its WRAP key, `wrappedIdentity`) and releases it on exit, so the leases are the registry and the identity's
  password names the stream. A **retired** lease (a replaced transport generation, its connection being closed) is not
  counted. The client→WG loop stamps the lease at its top. Extra test: `TestStreamsRetiredLease`.
- Rig (2026-12-16, local Go 1.27.1 build amd64 `e437cbea…`, arm64 `9ee568d7…`): `.campaign/rigs/streams-live.sh` with the
  qWDTT client — 3 + 2 streams, a frozen device gone at 31 s, a revoke closes its streams within 12 s (that client: the server answers
  the TARVIS app's one-byte keepalive before it checks access, so an idle worker of it closes only at its next other packet), the file rewritten
  once a minute when nothing moves, no file without `-desired`; `keyless-wdttplus.sh t` as on the published 22-1.

## Networks behind a peer — `networks.json` (`22-3`)

Under `-desired -fixed-config` a password in `desired.json` may have `nets`: up to the panel's limit of IPv4 networks its device, a router, leads
to («Сети» in the panel). The server lets their addresses in from that device and sends what goes to them to it. It keeps
`<config-dir>/networks.json`: `{"<password>": {"held": ["192.168.1.0/24"]}}`, `{}` without any, looked at every 5 s and written when it changed or is
gone (0600, written to `networks.json.tmp` and renamed). The node routes only what stands in it, and no file means a server that cannot. A
stand-alone server (no `-desired`) writes nothing. Code: `swgpanel_networks.go` (the same functions in the ildarmaga, TARVIS and qWDTT patches).

- The device's WireGuard peer gets its networks as further `allowed_ip` lines. `replace_allowed_ips` goes with them only when a network was taken
  away, so an unrelated change of `desired.json` never leaves the peer without its address for a moment.
- A password switched off in `desired.json` has no networks. The networks are IPv4 only.
- The kernel WireGuard backend (`wg_backend.go`) kept one `allowed_ip` of a request; it now hands all of them to `wg set`, joined by commas.
- This server gives a peer its addresses at GETCONF alone. A change of `nets` goes to the peers that are there at once (`netsPeers`, at the end of
  `reconcileDesired`), without waiting for the device to connect anew.
- One peer is given its addresses at a time (`netsSet`), so a connection that began before a change never puts the older networks on top. What
  WireGuard refused is given again at the next change or connection.
- Tests: `TestNetsAllowed`, `TestNetsFile`, `TestNetsKernelPeer`, `TestNetsOneAtATime`.
- `22-2` is its rollback target: without the file the node routes no networks to its devices, and everything else works as before.

## Validation: 22-1 (rigs, 2026-12-10)

On the local Go 1.27.1 amd64 build (`85c50306…`) whose bytes the published release is compared against, with the published
20-1 (`29d9b791…`) as the control, and for the two new hunks the port without them (`d2865771…`). Clients: qWDTT 1.5.1 and
1.4.4 unpatched, and the TARVIS v22 and WDTT-Plus v20 clients with the rig-only static-TURN override. Netns only, local
TURN, kernel WireGuard backend; host firewall and links unchanged. The config dir is root's, 0700, as the node lays it.

| rig | check | control | 22-1 |
|---|---|---|---|
| `keyless-wdttplus.sh`, qWDTT 1.5.1 / 1.4.4, v22 and v20 clients | T1 reach, T2 spoof 0, T5 unrelated change, T7 owner device kept, T4 same address, T3 revoke cut 0/3 + reconnect refused | 20-1: pass | pass with all four clients |
| `keyless-wdttplus.sh gate`, the v22 client | `UPDATE_METADATA`, `OPAQUE_HTTPS_POST`, `UPDATE_APK`, `DEPLOY_SAFE` | — | all `ERR … (-no-panel)`, 0 DNS, 0 HTTPS |
| `two-device-wdttplus.sh` | P1 device A / B / A; P2 a store bound to `phone-old` | 20-1: 30/30 each at one address; both at .7 | the same |
| `tarvis22-ops.sh` O1 | a fork switch's store (`main_password` "", a device at .7) | port: **refused to start** | starts; the device at .7, 3/3 |
| O2 | restart with a new owner password and DNS | port: **new owner refused, old one still in, DNS unchanged** | new owner in with the new DNS, old one refused |
| O3 | `kill -9`: the kernel link stays | port: **refused** («интерфейс … уже существует») | comes back, 3/3 |
| O4 | 20-1 started on 22-1's config dir (rollback) | — | starts; the device keeps its address, the new owner gets in |

The GETCONF reply's two new `#` lines sit before `[Interface]` beside 20-1's `# WDTT_TRANSPORTS=uplink2`, the shape every
client in the rig already read. Not run: ildarmaga's PWDTT passes the lines through to its WireGuard config unchanged
(`client/core/wgconfig.go` at 0.3.352, read); VK TURN Proxy (iOS) has read 20-1's line since 2026-10-30.

## Validation: 20-1 (rigs, 2026-10-30)

On the published amd64 bytes (`29d9b791…`), with the published 18-2 (`dffd34f7…`) as the control. Each check also
ran against 20-1 with one defect planted, which it must fail.

| rig | check | 18-2 | 20-1 | planted defect → result |
|---|---|---|---|---|
| `keyless-wdttplus.sh`, qWDTT client | T1 reach, T2 spoof 0, T4 same address, T5 unrelated change | pass | pass | — |
| | T7 owner device kept | pass | pass | owner reaped → **owner 0/3** |
| | T3 revoke: live cut 0/3, reconnect refused | pass | pass | no reload → **3/3, config served**; password never removed → **3/3, config served** |
| `keyless-wdttplus.sh`, the real v20 client | T1–T7, T3 | pass (`WDTT_MUX1`) | pass (`uplink2` advertised) | — |
| `keyless-wdttplus.sh gate`, the real v20 client | `UPDATE_METADATA`, `OPAQUE_HTTPS_POST`, `UPDATE_APK`, `DEPLOY_SAFE` | all `ERR … (-no-panel)`, 0 DNS | the same | refusal switched off → **20 DNS queries, `DEPLOY_SAFE` OK** |
| `two-device-wdttplus.sh` | P1 one password, device A / B / A | 30/30 each, same address | the same | — |
| | P2 a store bound to `phone-old` | both at .7, binding moved | the same | no migration → **refused on both** |

The v20 client against 18-2 is the compatibility answer: 18-2 does not know `WDTT_UPLINK2`, so the session can only have
come up on `WDTT_MUX1`, and every check passed. Kernel WireGuard backend in every run; host firewall and links unchanged.

## Validation (rig, 2026-09-14)

Everything runs in network namespaces: client ↔ local pion TURN ↔ server. The real client needs no VK; the host
firewall was unchanged. Control = v15 + the previous patch; fixed = this build. The server picked the **kernel**
WireGuard backend in both.

| test | v15 control | 18 fixed |
|---|---|---|
| T1 reach from the assigned address | 3/3 | 3/3 |
| T2 spoofed source, packets at the server interface | 0 | 0 |
| T3 revoke: live session / reconnect | cut 0/3 / refused | cut 0/3 / refused |
| T4 same address after reconnect from another device id | same | same |
| T5 unrelated roster change: session and address kept | 3/3, same | 3/3, same |
| T7 owner device after an unrelated reconcile | **reaped, 0/3** | kept, 3/3 |

The fixed build also passes T1–T5 and T7 with the real v18 client, which uses the `WDTT_MUX1` relay path.

In-tunnel requests, sent by the real v18 client over a **generated** password's tunnel. The control is the same v18
build with the refusal switched off.

| request | v18, refusal off | 18 fixed |
|---|---|---|
| `WDTT_UPDATE1`, `WDTT_HTTPS_POST1`, `WDTT_UPDATE_APK1` | the node resolves and fetches (20 DNS queries from the node in 15 s) | `ERR отключено на этом сервере (-no-panel)`, 0 DNS, 0 HTTPS |
| `WDTT_DEPLOY1` `list` (owner password in the payload) | **OK**: the admin listing is returned | `ERR отключено на этом сервере (-no-panel)` |

## Validation: one config on several devices (rig on the published 18-2 asset, 2026-09-25)

`.campaign/rigs/two-device-wdttplus.sh`: two device namespaces ↔ local pion TURN ↔ server with the node's argv, real
unpatched qWDTT client in WG mode. The control is 18.

| test | 18 | 18-2 |
|---|---|---|
| P1 device A, then (A vanished) device B, then A again, same password | same address, 30/30 each | same address, 30/30 each |
| P2 the server's own store, with the password and its row moved to `phone-old` at .7: device A / device B | **refused on both** (`пароль привязан к другому устройству`) | both connect at .7 (the old row, keys kept), 30/30; binding moved to `pw:<password>` |
| keyless T1–T5, T7: reach, spoof, revoke cut + reconnect refused, stable address, unrelated change, owner device kept | pass | pass: 3/3 reach, spoof 0, revoke 0/3 + refused, same address, owner 3/3 |

⚠️ **The address is kept only while the old row still exists.** That covers a store adopted from a stock server, or
one written without `-desired`. A node that has already run 18 with `-desired` is different: 18's own reconcile reaped
every row keyed by a client's device ID on its first pass, because such a key names no password. The binding was left
pointing at a row that no longer exists. 18-2 clears that binding, the user is no longer refused, and the next connect
gets a fresh address. Nothing can bring back a row that is already gone.

The host firewall and links were unchanged by either run.
