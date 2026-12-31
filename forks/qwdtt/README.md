# qWDTT server — swg-panel build

Our patched build of the **qWDTT** server (`SpaceNeuroX/proxy-turn-vk-android`) — a WDTT fork, so it
integrates as one more `kind:"wdtt"` fork, not a new interface type: DTLS + password-HKDF WRAP over its
own userspace WireGuard, a `passwords.json` store, and *a peer is a password*. All the WDTT machinery
(`reconcile_wdtt`, `wdtt_snapshot`, `WdttCard`, Users/Peers, collected relay IPs, overview) applies
unchanged.

Upstream ships no server binary, so we build from a pinned commit and host the result (same pattern as
`wdtt/`).

## Build

```bash
./build.sh [output]          # clones upstream@pin, applies the patch, builds a static binary
GOARCH=arm64 ./build.sh      # cross-build (amd64/arm64 only — same arch gate as turn)
```

- Pinned upstream: **`81179e54`** (`v1.5.1`, "Release 1.5.1", 2026-12-08).
  ⚠️ **Pin a commit, never a tag** — `v1.3.8`/`v1.3.9`/`v1.4.0`/`v1.4.0-beta` all still point at the
  July commit `2dd5d37f`.
- swg-panel build label: **`1.5.1-3`**. That is pin `81179e54` plus this patch, which carries the RAW keyless-gap
  fixes (build `1.4.3-2`), the two fixes under "One config on several devices" (`1.4.3-3`), the downlink crash fix
  (`1.4.3-4`), the RAW store-write fix (`1.4.4-2`), the two `1.5.1-1` hunks (the panel's diagnostics key, no false
  device limit), live streams (`1.5.1-2`) and networks behind a peer (`1.5.1-3`), all below.
  - `wdtt-qwdtt-1.5.1-1` (published 2026-12-09, amd64 `5e9cb43e…`) is `1.5.1-2`'s rollback target: the same source
    without `streams.json`.
  - `wdtt-qwdtt-1.4.4-2` (pin `a296c57e`, v1.4.4; published 2026-10-30, amd64 `22d52c3a…`, arm64 `871f0191…`, Go 1.27.1,
    `golang:1.27.1-bookworm`) is `1.5.1-1`'s rollback target; the store format is the same both ways, and the qWDTT 1.5.1 app
    speaks to it (legacy framing). Its diagnostics say the server is too old only for a password that works: a password
    the server refuses gets no answer to a `dk=` probe, which the 1.5.1 app reports as «server unreachable — the password
    has nothing to do with it» (rig row D below). A link without `dk=` gets `no_reply` there instead.
  - `wdtt-qwdtt-1.4.4-1` (amd64 `c4641fa4…`) is published but never listed by the panel: the same build without the
    store-write fix. Its release says it is superseded.
  - `wdtt-qwdtt-1.4.3-4` (pin `fae121ef`, v1.4.3; amd64 `d90c7501…`, arm64 `85de0e28…`) is `1.4.4-2`'s rollback target. The
    store format is the same both ways. `1.4.3-3` and `1.4.3-2` stay listed too, but both carry the downlink crash.
- What v1.4.4 changed upstream (`d90930ea`, "Fix device rebinding for renewed subscriptions"): the device-owner check
  (`authorizeDeviceOwnerLocked`) is gone from the WG and RAW connect paths and from startup, and a connecting password
  re-stamps the device's owner. None of our fixes is covered by it: the RAW takeover, the downlink race, the AUTH
  exemption and the fixed-config keys all re-anchored unchanged. The only thing dropped is the AUTH save exception for
  an owner stamp (see below), which no longer has anything to save. The patch applies to `a296c57e` with no fuzz.
- What v1.4.5–v1.5.1 changed upstream (server: +2029/−341 lines in 12 files, no new flag, no store change):
  - a client keepalive (`0xFF`, 2 bytes or more) is answered with one `0xFF`, so the 1.5 app's liveness check drops a dead
    stream — only once the server has answered (an older server leaves the check off);
  - WebRTC-like packets: an RTP header extension (abs-send-time + TWCC), clock-based timestamps, a voice and a video SSRC.
    The client offers it (marker bit on its first packets) and the server switches only when it sees the offer, so a
    client that does not offer it (the 1.4 apps, anton48's WRAP-A) keeps the old framing; the replay window is per SSRC;
  - in-app diagnostics (`netdiag.go`): a probe inside the normal RTP traffic, answered under a password's key or under the
    server's diagnostics key (`<config-dir>/diag.key`, the link's `dk=`), which also answers for a password the server
    refuses and says why;
  - RAW MTU 1300 → 1280 (sent to the client in RAWCONF; the node's MSS clamp follows the path MTU, no change).
- Static (`CGO_ENABLED=0`). Upstream `go.mod` says Go 1.25; the published builds use Go 1.27.1.
- Tests: upstream ships Go tests since v1.5 (`obfs_test.go`, `netdiag_test.go`); ours are `swgpanel_raw_test.go`,
  `swgpanel_diag_test.go`, `swgpanel_streams_test.go` and `swgpanel_networks_test.go`. On `1.5.1-1` all pass (Go 1.27.1), the downlink race test 20 times in a row, and ours pass
  under `-race`. Upstream's `TestDiag*` alone fail `-race` now and then (1 run in 4 with `-count=3` on pristine v1.5.1):
  its test fixture swaps the `db` and `serverDiag` globals while the previous test's server goroutine still reads them —
  a test-only race, not in the server. Before v1.5 upstream shipped no Go tests; Upstream's `go_client` does not build its tests at v1.4.3 or v1.4.4 (`go.sum` lacks
  entries); our patch does not touch the client. The RAW store-write fix (`1.4.4-2`) has no Go test — it needs a full
  connection harness — so re-count it on every rebase as under **RAW store writes** below: the `1.4.4-2` column must hold,
  on a build run with `-fixed-config` as the panel runs it.
- Layout differs from amurcanov's: the server lives under **`server/`** (`SRC_SUBDIR`), not under
  `app/src/main/assets/linux-server`. The amurcanov patch does not apply here.
  ⚠️ **v1.4.3 split the server.** Up to v1.4.1 it was one flat `server.go` (3,413 lines) plus
  `admin_api.go` at the repo ROOT; v1.4.3 moved it to `server/` and split it across 15 files
  (`connections.go`, `raw.go`, `nat.go`, `core.go`, `database_bot.go`, `statistics.go`,
  `optimization.go`, `buffers.go`, …), growing ~940 lines in the process. The patch was re-anchored
  file-by-file. Note that `git apply --check` is USELESS for verifying that here: pointed at a tree
  where the target file no longer exists it prints `Skipped patch` and exits **0**. Verify by running
  `build.sh`, which uses `patch -p1` and fails loudly.

## What the patch adds (`qwdtt-swgpanel.patch` — three new files + hooks, four Go test files)

Almost everything lives in a new **`swgpanel.go`** (live streams in `swgpanel_streams.go`, networks behind a device in `swgpanel_networks.go`); upstream's files carry only small hooks, so upstream
drift is cheap to re-port. Every flag defaults to **stock** behaviour, so an unflagged binary is
upstream (single `wdtt0` on `10.66.66.1/16`, bot-driven, self-managed NAT).

| Flag | Purpose |
|---|---|
| `-iface <name>` | interface name (default `wdtt0`) — **multiple instances per node** |
| `-wg-addr <cidr>` | interface address/subnet; the client IP pool is walked from it (stock hardcodes `10.66.0.0/16`, which cannot host sibling instances) |
| `-mtu <n>` | interface MTU (default 1280) |
| `-max-passwords <n>` | raise the stock 10 generated-password cap |
| `-desired <path>` | **panel-owned `desired.json`**: declarative password set, reconciled on boot + **SIGHUP** + mtime change, **no restart, no tunnel drop**. Runtime state (device bindings, traffic) stays in `passwords.json` (server-owned) → no write race. The panel owns expiry, so the server's janitor is off in this mode (expiry still enforced at WRAP/GETCONF). |
| `-no-nat` | skip BBR sysctls + iptables/nft NAT/forward (WG **and** raw paths) — the node owns them |
| `-fixed-config` | one generated password = one keypair + IP for any device (wg/awg parity), instead of upstream's per-device binding (`MaxDevices`/`DeviceIDs`) |
| `-api-addr <addr>` | bind the HTTP control API here; **empty (the default) = the API never starts** |
| `-raw-iface <name>` | raw-IP TUN name (only with `-listen-raw`) — **per instance** |
| `-raw-addr <cidr>` | raw-IP TUN address/subnet; the raw client pool is walked from it |

Three upstream behaviours the patch fixes:

- ⚠️ **The HTTP control API was bound to the public DTLS port.** Stock `main()` runs
  `http.ListenAndServe(*listen, mux)` on the very same `ip:port` as the DTLS data path, exposing
  `/admin/*` (auth: the owner deploy password in `X-Admin-Password`) and `/api/profile/{status,unbind}`
  (auth: knowing a user password) to the internet — with `Access-Control-Allow-Origin: *`. Besides the
  admin surface, it makes the port trivially fingerprintable: anything that is supposed to look like a
  VK call answers HTTP. We default it **off** and require an explicit (loopback) `-api-addr`.
  *This is also what made qWDTT's `deploy.sh` open TCP on the DTLS port — an HTTP admin API, never a
  TCP data transport.*
  ⚠️ **v1.4.3 also added device-binding to the RAW path** (v1.4.1 had none), which `-fixed-config` is
  incompatible with by design: one generated password IS one config, so the entry's `DeviceID`/`DeviceIDs`
  are deliberately empty and `bound` could never become true. Every RAW **data** worker was denied with
  `device_mismatch` while the GETCONF worker — which does not take that branch — still registered. The
  session came up, carried DNS, and delivered no downlink: "connected, no internet". The patch now exempts
  fixed-config there, the same way it always did on the WG path in `handleConn`.

  **Partly fixed upstream in v1.4.3**: the `/admin/*` routes moved behind upstream's own
  `-admin-listen` (empty = off, HTTPS, token file), so we no longer gate those — that hunk was
  dropped rather than re-anchored. `/api/profile/{challenge,status,unbind}` is still bound on
  `-listen`, i.e. the public DTLS port, so `-api-addr` still governs it.
- **Stop leak**: upstream's signal handler calls `os.Exit(0)`, skipping the deferred `ip link del`.
  The patch runs one idempotent teardown (interface + `WDTT_MANAGED` rules) before exit.
- ⚠️ **Raw mode was single-instance, destructively.** `rawIfaceName`/`rawServerCIDR` are consts upstream
  (`wdttraw0`, `10.70.66.1/16`) and `newRawRouter()` opens with `ip link del wdttraw0` — so a second
  instance on the same node **deleted the first one's raw TUN**. `-raw-iface`/`-raw-addr` make them
  per-instance, and `getNextRawIP()` walks the configured pool.

Plus one model fix: **raw honours `-fixed-config`.** Upstream's raw path keys its device by `deviceID`
and runs `canConnectAndBind`, so a peer that used both datapaths got *two* device records, its raw
traffic was credited to neither (the flush matches on `DeviceID`/`DeviceIDs`, which fixed-config leaves
empty), and per-device bindings appeared that the panel never asked for. The raw path now uses the same
`pw:<password>` key as the WG path — one password, one device record carrying both a wg IP and a raw IP,
traffic credited to the password.

Two RAW keyless-gap fixes (build `1.4.3-2`, NETWORKS P5 — each proven on the rig with `1.4.3` as the
control, defect red / fix green):

- ⚠️ **RAW device key was not bound to the authenticating password (alias hijack).** An earlier version of
  this patch let the GETCONF_RAW worker remember `device-id → pw:<password>` in a **global map keyed only by
  the client-supplied device id**, and every AUTH (data) worker resolved its key through that map. Because
  the data-path admission check is only `bound := isMainPass || (fixedConfig && isGenPass)` — any valid
  generated password — a worker of password **B** that reused another peer's device id could register at
  **that peer's raw address** and receive its downlink. It requires an AUTH-only worker (a client that stays
  up re-establishes a dropped worker with AUTH, no GETCONF), so the initial connect race hides it, but a
  worker reconnect after a rival GETCONF flipped the alias reproduces it deterministically. The fix removes
  the alias table entirely: **both the GETCONF and the AUTH branch derive the device key from the worker's
  OWN authenticating password** (`getconfDeviceKey`, `"pw:"+password` under `-fixed-config`). A second valid
  password can no longer land on the first's raw address, whatever the timing.
- ⚠️ **Password removal / deactivation did not cut a LIVE raw session.** `reconcileDesired` removed the wg
  peer (which cuts a WireGuard tunnel), but a raw-IP session carries no wg peer — it is a live `directConn`
  registered in the raw router and tracked in `credentialConnections` — so a revoked or deactivated
  password kept passing raw traffic until it idled out. `swgDropDevices` now calls upstream's own
  `disconnectCredentialConnections(password)` (keyed by `wrapKeyID(password)`), which closes the credential's
  live connections at every removal/deactivation site in `reconcileDesired`. This also belts the WG path.
- ⚠️ **A closed direct/RAW conn no longer spins a core.** `directConn.Read` retried every error that is not a
  `net.Error`, and pion's packetio buffer answers every read after `Close()` with `io.EOF` — so the session goroutine
  a disconnect closed looped forever. Measured on the rig: one revoked RAW session (4 workers) held the server at
  **~5 cores** (4994 ticks/10 s, still there 30 s later); with `io.EOF`/`net.ErrClosed` treated as terminal, **0–1
  ticks**. Upstream's own admin/bot deletes reach the same close; the WG (DTLS) path never spun.

### One config on several devices (build `1.4.3-3`, published 2026-09-25)

Under `-fixed-config` a generated password is one device, `pw:<password>`, whatever device ID the client sends. The
config worker's `GETCONF` and both RAW paths already honoured that. Two places did not:

- ⚠️ **WG `AUTH:` workers were refused on every device.**
  - In `-mode vpn`, only one worker fetches the config. Every other worker opens with `AUTH:<device>|<password>`.
  - The `AUTH:` branch (`connections.go`) still required the device ID to be *bound* to the password. Under
    `-fixed-config` nothing ever binds, so each of those workers got `DENIED:device_mismatch` and was closed.
  - The client never reads that reply (`go_client` `SendAuth`) and keeps redialling. The tunnel ran on its config
    worker alone.
  - The branch now carries the exemption the RAW data path already had: `bound := isMainPass || (fixedConfig &&
    isGenPass)`.
  - Those workers are no longer refused, so they all reach the branch's `saveDB()`, which writes the whole store
    under `dbMutex`. For a fixed-config generated password the AUTH has nothing to save, so it skips the write.
    (Up to `1.4.3-4` it still saved when upstream's `authorizeDeviceOwnerLocked` might stamp an owner on a row keyed
    by the client's own ID. v1.4.4 removed that check from every connect path, so the exception went with it.)
- ⚠️ **In RAW mode, a second device inherited the first one's dead workers.**
  - One password is one RAW address, and `pickDownlinkConn` round-robins that address's downlink across every
    registered worker.
  - A device that vanished without `DISCONNECT_RAW` left its workers registered until each idled out (`idleTimeout`,
    90 s). The next device on the same config lost the share of downlink that was still striped onto them.
  - Each downlink worker now records the device ID its client sent.
  - When a device **starts a session** (its `GETCONF_RAW` worker registers), `register` takes the workers of every
    *other* device on that address out of the rotation, under the router lock, and closes their connections. Those
    devices are now *displaced*. Each closed worker's own `unregister` finds nothing to remove and stops it as before.
  - A displaced device's `AUTH` worker is refused. It can't rejoin the rotation, where it would split the new
    session's downlink, and it can't evict, which would bounce the address between two phones left on. It takes the
    address back only by starting a session of its own.
  - Any other `AUTH` worker joins as before: the same device reconnecting, or a new device whose `AUTH` workers
    arrive ahead of its own `GETCONF_RAW`. The rig client always sent `GETCONF_RAW` first, about 100 ms ahead, but
    across two TURN paths the order isn't guaranteed.
  - It all resets when the address's last worker leaves. So a displaced device whose rival really vanished gets the
    address back within `idleTimeout`, even through `AUTH` alone.
  - A client that sends an empty device ID counts as one more ID, not as an exemption.
  - A takeover also restarts the rotation's chunk timer.
  - Test: `TestRawAddressFollowsTheLatestSession` (`swgpanel_raw_test.go`).
  - ⚠️ The displaced device's app keeps showing "connected" but carries nothing until the user reconnects it. The
    server's close reaches the client as silence on the direct path, and the rig's evicted client never redialled.
  - The same device reconnecting keeps its workers, as before. Using both devices at once means each replaces the
    other, like one WireGuard key on two phones.

Rig (`.campaign/rigs/two-device-qwdtt.sh`: two device namespaces ↔ local pion TURN ↔ server with the node's argv and
a RAW listener, real unpatched qWDTT client, 4 workers). The control is `1.4.3-2`.

| test | `1.4.3-2` | `1.4.3-3` |
|---|---|---|
| W1 WG, one device: workers up (client stats) | **1/4** (the other 3 redial: `попытка 15` after 10 min) | 4/4, 0 worker errors |
| W2 WG, A vanishes, device B, same password | same address, 50/50 | same address, 50/50 |
| W3 WG, A back while B is live | A 50/50, B 0/10 | A 50/50, B 0/10 |
| R2 RAW, A vanishes, device B: replies in the first 10 s | **26/50** | 50/50 (server: `новое устройство, закрыто 4 воркер(ов) прежнего`) |
| R3 RAW, A back while B is live | **A 18/50, B still 4/10** | A 50/50, B 0/10 |
| S RAW, both devices kept on for 60 s | — | no storm: 0 re-evictions, 6 ticks / 60 s; the device that connected last keeps working (A 25/25), the other stays replaced (B 0/25) |
| server CPU after each switch | ≤ 1 tick / 5 s | ≤ 1 tick / 5 s |

WG two-device use already worked on `1.4.3-2`: the WireGuard peer simply roams to the newer device. The host firewall
and links were unchanged by either run.

### A downlink packet can no longer crash the server (build `1.4.3-4`, published 2026-09-25)

⚠️ **A RAW downlink packet could crash the whole server.** This race was inherited from upstream and was present in
every earlier build; `1.4.3-3`'s takeover made it easy to hit.
- **The race:** `downlinkLoop` picked a worker under the router lock, released the lock, then queued the packet. A
  worker removed and stopped in between had its send channel closed. A worker is removed by `unregister`, after its
  connection closes: a takeover, a revoke or an idle timeout.
- **The failure:** the send panicked with `send on closed channel` in an unrecovered goroutine, and that ends the
  process: every client of the server drops.
- **Measured:** a stress test with downlink flowing through repeated takeovers panics `1.4.3-3` within 18 ms.
- **The fix:** `deliverDownlink` picks the worker and queues a pooled copy under the same lock. `unregister` removes a
  worker under that lock before stopping it, so a stopped worker can never be picked. The queueing never blocks, so
  the lock is held for one pick and one non-blocking send.
- **Result:** no panic in repeated runs.
- **Test:** `TestRawDownlinkSurvivesTakeoversUnderTraffic`.

### Live streams — `streams.json` (build `1.5.1-2`)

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

- A WG stream enters the count after its WG dial, under the password it authenticated with (`authenticatedPassword`);
  the client→WG loop stamps at its top. A RAW stream enters after `router.register`, under its `password`, and is stamped
  after each successful read (`lastActivity`), so it counts from its first packet after AUTH: its loop top re-arms a 20 s read timeout, so a stamp there would keep an idle
  stream live.
- Rig (2026-12-16, local Go 1.27.1 build amd64 `09fdfae9…`, arm64 `2ed6b8ef…`): `.campaign/rigs/streams-live.sh` — WG
  3 + 2 streams, a frozen device gone at 35 s, a revoke closes its streams within 12 s, the file rewritten once a minute
  when nothing moves, no file without `-desired`; the keyless RAW rig left 4 RAW streams for its second client; keyless
  WG, RAW and T6 rigs as on the published `1.5.1-1`.

### Rebased onto v1.5.1 (build `1.5.1-1`, 2026-12-09)

Every hunk re-anchored onto `81179e54` but `core.go`'s const block, rewritten by hand because upstream's comment lines
around it changed; `patch -p1` applies with no offset or fuzz. That rewrite did not carry over the block's two comments:
why the interface names are vars (each instance sets its own from flags) and why the raw ones must stay so (upstream's
`newRawRouter()` runs `ip link del wdttraw0`) — both are under «Raw mode was single-instance» above. Keep them vars on
every rebase. Two new hunks:

- **The panel's diagnostics key.** Upstream reads `<config-dir>/diag.key` only at start and makes one if it is absent.
  Under swg-panel the panel owns the key (`gen_wdtt_diag_key`, one per WDTT record, carried in every qwdtt:// link as
  `dk=`); swg-noded writes the file before the first start and HUPs a running server when it changes, and the SIGHUP
  handler re-reads it (`swgReloadDiagKey`) — before its "WireGuard not up yet" skip, so a HUP in the start window is not
  lost. A missing or malformed file keeps the loaded key. **Test:** `TestDiagKeyReloadTakesThePanelsKey`.
- **No false device limit.** Under `-fixed-config` the connect paths never bind a device to a generated password, but
  upstream's diagnostics (`diagPasswordStatusLocked` → `wouldBindDevice`) read `DeviceIDs` — and a store from our early
  builds (RAW before A2) or an adopted server carries such bindings, so the app would have said «device limit» for a
  password that connects. The check is skipped exactly where connect skips it. **Test:**
  `TestDiagStatusUnderFixedConfigIgnoresStaleBindings`.

Rigs on the local Go 1.27.1 amd64 build (`5e9cb43e…`), with the published `1.4.4-2` (`22d52c3a…`) as the control and
upstream's own clients unpatched, v1.4.4 (`a296c57e`) and v1.5.1 (`81179e54`); local pion TURN, namespaces only.

| rig | check | `1.4.4-2` (control) | `1.5.1-1` + 1.4.4 client | `1.5.1-1` + 1.5.1 client |
|---|---|---|---|---|
| `keyless-qwdtt-wg.sh` | T1 reach, T2 spoof 0, T4 same address, T5 churn kept, T7 owner kept | pass | pass | pass |
| | T3 revoke: live tunnel cut, fresh connect refused, same server process | pass | pass | pass |
| `keyless-qwdtt-raw.sh` | reach, spoof 0, T6 0, same address, T3-raw revoke (uplink delta 0) | pass | pass | pass |
| `keyless-qwdtt-t6.sh` | T6 alias hijack | — | 0/0 | 0/0 |
| `two-device-qwdtt.sh` | W1 4/4 workers; W2/W3 WG two devices; R1–R3 RAW takeover; S 60 s, evictions 0 | — | pass (R2 50/50) | pass (R2 50/50) |
| `qwdtt-raw-writes.sh` | store writes per RAW session start: new password / same device / other device ID | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 |
| `qwdtt151-wire.sh` E | server packets carrying the RTP extension (X bit) / without | 0 / 33 (both clients) | **0 / 33** (legacy) | **35 / 0** |
| L | the server's replies cut 25 s: the stream reconnects; the tunnel answers after | 1.5.1 client: 0, **dead after** | — | **2, answers** |
| D | a `dk=` probe under the panel's key: expired / deactivated / unknown / live password | 1.5.1 client: no answer (`server_unreachable`; live: `server_old`) | — | expired / deactivated / unknown / path ok |
| | the expired password with no `dk=` | 1.5.1 client: `no_reply` | — | `no_reply` |
| H | a new diag.key + HUP: the new key answers, the old one does not; same process | — | — | pass |
| Go tests | ours under `-race`; `TestRawDownlinkSurvivesTakeoversUnderTraffic` ×20 | — | — | pass |

The L row is the point of 1.5's liveness: with the replies gone, a 1.4.4-2 server dropped the session and nothing told
the client, so its tunnel stayed dead; 1.5.1-1 answers keepalives, the client saw the silence and rebuilt the stream.
The D row is why links carry `dk=`: an expired or deactivated password has no key of its own on the server, so without
the server's key its user's probe is never answered. The control column ran the 1.4.4 client in the keyless rows and
both clients in E. The host's firewall hash was the same before and after every run that checks it (all but the
store-write count); server CPU after a revoke 0–1 ticks/10 s on every build. Logs: `.campaign/rigs/results-qwdtt-151-1/` (local).

### Rebased onto v1.4.4 (builds `1.4.4-1` and `1.4.4-2`, 2026-10-30)

Rigs on the published amd64 bytes of `1.4.4-1` (`c4641fa4…`) and of `1.4.4-2` (`22d52c3a…`), with the published `1.4.3-4`
(`d90c7501…`) as the control and the unpatched v1.4.4 qWDTT client. Each check also ran against a build with one defect
planted, which it must fail. `1.4.4-2` gave the same result as `1.4.4-1` on every row of this table.

| rig | check | `1.4.3-4` | `1.4.4-1` / `-2` | planted defect → result |
|---|---|---|---|---|
| `keyless-qwdtt-wg.sh` | T1 reach, T2 spoof 0, T4 same address | pass | pass | — |
| | T5 unrelated change (SIGHUP): session and address kept | pass | pass | — |
| | T7 owner device kept through that reconcile (new) | pass | pass | owner reaped → **owner cut** |
| | T3 revoke: live tunnel cut, fresh connect refused, same server process | pass | pass | no reload on SIGHUP/mtime → **still answers, config served** |
| `keyless-qwdtt-raw.sh` | reach, spoof 0, T6 0, same address | pass | pass | — |
| | T3-raw revoke: live session cut (uplink delta 0) | pass | pass | reap a no-op → **still answers, delta 5** |
| `keyless-qwdtt-t6.sh` | T6 alias hijack | 0/0 | 0/0 | published `1.4.3` → **4 workers, 40 packets** |
| `two-device-qwdtt.sh` | W1 one device: workers up | 4/4 | 4/4 | no AUTH exemption → **1/4** |
| | W2/W3 WG two devices; R2/R3/S RAW takeover | pass (R2 50/50) | pass (R2 50/50) | no takeover → **R2 26/50, R3 A 18/50** |
| Go test | `TestRawDownlinkSurvivesTakeoversUnderTraffic` | pass | pass ×20 | the old pick-then-send → **panic: send on closed channel** |

On WG the "reap a no-op" plant still cut the live tunnel: dropping the password's WRAP key already ends a WG session,
which is why the disconnect is load-bearing for RAW only. Host firewall and links unchanged by every run; server CPU after
a revoke 0–2 ticks/10 s on every build.

**RAW store writes (build `1.4.4-2`).** v1.4.4 re-stamps a device's owner on every RAW session start (`GETCONF_RAW`) and
marks it changed unconditionally, so the whole store — serialised, fsynced, renamed, under `dbMutex` — was written again
for a device the server already knew, on top of the write upstream keeps for `canConnectAndBind`, which `-fixed-config`
skips. 1.4.4-2 skips that write under `-fixed-config` and stamps and saves only what differs. Counted with strace on the
server on a namespace rig (renames onto `passwords.json`, one per write):

| store writes per RAW session start | `1.4.3-4` | `1.4.4-1` | `1.4.4-2` |
|---|---|---|---|
| a new password's first session (the record is created) | 2 | 2 | 1 |
| the same device, a new session | 1 | **2** | 0 |
| the same password from another device ID (the same record) | 1 | **2** | 0 |

A password first used over WG has a record with no RAW address yet, so its first RAW session writes once too, as a new
password's does (read from the code, not counted on the rig).

A burst of RAW reconnects (a node restart, a network blip) no longer queues full-store writes behind the lock every
connect waits on.

### `desired.json` schema (panel writes; the server reads)

The one of every WDTT build (`swg-noded`'s `_wdtt_desired_body`); `nets` stands only beside a password that has networks (below):

```json
{ "passwords": {
    "<generated-password>": {
      "expires_at": 0,                 // unix secs, 0 = never
      "vk_hash": "<vk call hash>",     // TURN credential
      "ports": "56000,56001,9000",
      "is_deactivated": false,         // soft block
      "nets": ["192.168.1.0/24"]       // the networks behind its device
    }
} }
```

The **owner** password stays the `-password` flag (server identity) — never in `desired.json`.

## Networks behind a peer — `networks.json` (`1.5.1-3`)

Under `-desired -fixed-config` a password in `desired.json` may have `nets`: up to the panel's limit of IPv4 networks its device, a router, leads
to («Сети» in the panel). The server lets their addresses in from that device and sends what goes to them to it. It keeps
`<config-dir>/networks.json`: `{"<password>": {"held": ["192.168.1.0/24"], "dev": "wg"}}`, `{}` without any (`dev`: the tunnel the device is on, said of every
password that is connected but the owner's, which the panel never holds), looked at every 5 s and written when it changed or is
gone (0600, written to `networks.json.tmp` and renamed). The node routes only what stands in it, and no file means a server that cannot. A
stand-alone server (no `-desired`) writes nothing. Code: `swgpanel_networks.go` (the same functions in the ildarmaga, TARVIS and qWDTT patches).

- The device's WireGuard peer gets its networks as further `allowed_ip` lines. `replace_allowed_ips` goes with them only when a network was taken
  away, so an unrelated change of `desired.json` never leaves the peer without its address for a moment.
- A password switched off in `desired.json` has no networks. The networks are IPv4 only.
- **RAW has no WireGuard to check and to look up addresses.** A packet whose source is not the device's own address is let in when it lies in one of its
  networks and goes to the server's own RAW subnet, nowhere else (the node puts everybody who enters a network behind that subnet, and judges the
  rest by it); a downlink address that no device holds is looked up in the networks. Both are asked only after the usual look has failed, so a
  packet of an ordinary device costs what it cost.
- `"dev": "wg" | "raw"` stands beside `held` here: this server has two tunnels, and the node routes the networks into the one the device is on now.
  A RAW session without a packet for 30 s doesn't count: it only waits for its idle timeout, and the device may be on WireGuard meanwhile.
  Every device with a live stream has a record for it, `"held": []` without networks: an open port of the node may lead to the device itself.
- Tests: `TestNetsAllowed`, `TestNetsFile`, `TestNetsRaw`.
- `1.5.1-2` is its rollback target: without the file the node routes no networks to its devices, and everything else works as before.

## Validation (A0, live on svo-im, 2026-08-17)

One instance `wdtt9` / `10.77.0.1/24` / DTLS `:56750` / internal wg `:56751`, run with
`-no-nat -fixed-config -desired`:

- boots on our flags; interface created from `-wg-addr`; **no TCP listener on the DTLS port** and an
  HTTP probe of it gets nothing (the `-api-addr` fix);
- **host firewall byte-identical while running** and `ip_forward` untouched (`-no-nat`);
- `desired.json` reconcile: two passwords added at boot; then remove-one + change-a-field via **SIGHUP
  with the same PID** (no restart), plus the mtime watcher firing independently;
- **a real qWDTT client connected end-to-end through a VK relay**: DTLS handshakes on 9 workers, a wg
  peer at `10.77.0.2/32` (from our pool), device stored as `pw:<password>` (fixed-config), and traffic
  through the tunnel egressing at the server's public IP;
- clean **SIGTERM** exit: interface gone, firewall identical to the pre-run snapshot, and the box's
  protected services (nginx/mongod/swg-noded) untouched throughout.

## Raw mode (A2), live-validated 2026-08-17

Proven end to end with a real client. `rawtun_provider.py` (in the campaign scratchpad) supplies the TUN
fd the client expects from Android's VpnService, which is what made a headless raw test possible at all.

- raw TUN comes up under `-no-nat` (the server skips its own NAT; the node owns it), and the host
  firewall stays byte-identical;
- a real client tunnels through it: TLS to a pinned target returns the **server's** public IP, and bulk
  transfers run clean;
- **two instances side by side** (`-raw-iface wdttraw9 -raw-addr 10.70.9.1/24` and `…raw7 10.70.10.1/24`)
  keep four live interfaces and neither deletes the other's TUN;
- the raw client lands on the **same** device record as the WG path (`pw:<password>`, carrying `ip` and
  `raw_ip`) and its bytes are credited to the password.

**Throughput, same box, same relay, same 20 MB file** (this is why raw exists):

| path | throughput | 20 MB took |
|---|---|---|
| no tunnel (baseline) | ~48 MB/s | 0.4 s |
| WG — DTLS + userspace WireGuard | 0.32–0.45 MB/s | 45–63 s |
| **raw — no DTLS, no WireGuard** | **1.95–2.26 MB/s** | 8.8–10.2 s |

≈**6×** the WG path. ⚠️ The trade: raw is WRAP AEAD keyed by `HKDF(password)` and nothing else — no
forward secrecy, no replay protection. Keep it opt-in per instance, never a default, and label it.
