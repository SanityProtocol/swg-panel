<p align="center"><b>English</b> · <a href="API.ru.md">Русский</a> · <a href="README.technical.md">Technical guide (EN)</a> · <a href="README.technical.ru.md">Техническое руководство (RU)</a></p>

---

# External Integration API

A **read-only** REST + Prometheus surface plus outbound **webhooks**, for wiring swg-panel into
external monitoring and automation — Grafana, Uptime Kuma, Prometheus, Terraform/Ansible, or your
own scripts. It exposes state the panel already collects from node syncs; it never changes the fleet.

- **Read-only.** No API token is accepted on any mutating endpoint. A leaked token can observe, never modify.
- **Panel-only.** Nodes are untouched — they sync exactly as before. The panel serves the API from the
  same in-memory snapshots + roster it already keeps. No extra load on nodes, no change to the sync loop.
- **Cheap.** Off the SPA's poll path; the whole-fleet view is cached ~3s and shared by every endpoint and
  scrape, so an aggressive Prometheus/Grafana setup can't degrade the panel.

Enable it in **Settings → Integrations**: mint a token (shown once), optionally add webhooks.

The **CSQTT app** has a separate API with an access of its own, which can add a node and create a csqtt server on it:
[The CSQTT app's API](#the-csqtt-apps-api). Nothing above or below that section applies to it, and no token of this one opens it.

## Contents

- [Authentication](#authentication)
- [Endpoints](#endpoints)
- [Webhooks](#webhooks)
- [The CSQTT app's API](#the-csqtt-apps-api)
- [Examples](#examples)

## Authentication

Every endpoint except the liveness probes needs a token, sent one of three ways:

| where | how to send it | when to use it |
|---|---|---|
| header | `Authorization: Bearer <token>` | the default |
| header | `X-API-Key: <token>` | tools that reserve `Authorization` for their own auth |
| query | `?token=<token>` | tools that cannot set a header at all |

Tokens are minted in the UI (`swgp_…`); only a SHA-256 hash is stored. An admin session cookie also
authenticates (so the settings page can preview). Turning the API **off** rejects all tokens immediately.

`GET /healthz` and `GET /api/v1/health` are **unauthenticated** liveness probes and expose no secrets.

## Endpoints

### `GET /healthz`
Plain-text `ok` — for uptime probes / load balancers. No auth.

### `GET /api/v1/health`
Liveness + coarse counts. No auth.
```json
{ "status": "ok", "version": "1.8.4-beta",
  "nodes": { "total": 5, "online": 5 },
  "peers": { "total": 27, "online": 20 } }
```

### `GET /api/v1/servers`
Every node with status + counts + throughput. Mesh-link interfaces are excluded — counts are client-facing.
```json
{ "servers": [
  { "id": "1b8e0bcb0b4c", "name": "moscow-1",
    "status": "online", "online": true,          // status: online | offline | never_seen
    "kind": "baremetal", "version": "1.8.4-beta",
    "hostname": "moscow-1", "endpoint_host": "203.0.113.11", "routing_mode": "kernel",
    "interfaces": ["awg0"],
    "peers": 10, "peers_online": 8,
    "rx_bytes_per_sec": 1096290, "tx_bytes_per_sec": 658712,
    "last_seen": 1783620087, "last_seen_age_s": 4,
    "cpu_percent": 59.5, "cpu_max_percent": 97.0, "cpu_saturated_cores": 1, "cpu_cores": [97, 22],
    "cpu_iowait_percent": 1.4, "mem_percent": 52.8, "disk_percent": 45.0, "uptime_s": 3543645 } ] }
```

### `GET /api/v1/servers/{id}`
One server (accepts the node **id or name**). Same shape as an element of `/servers`.

### `GET /api/v1/servers/{id}/peers`
Peers observed on that node, with **last-handshake timing**, enriched from the roster.
```json
{ "node": "1b8e0bcb0b4c", "name": "moscow-1", "peers": [
  { "peer_id": "p_9d40f5665d", "public_key": "1+5Gf…=", "iface": "awg0",
    "user": "bob", "title": null, "address": "10.8.0.10",
    "online": true, "endpoint": "203.0.113.9:51820",
    "last_handshake": 1783620085, "handshake_age_s": 2,
    "rx_bytes": 1771968226, "tx_bytes": 1757010049,
    "rx_bytes_per_sec": 413322, "tx_bytes_per_sec": 247993 } ] }
```

### `GET /api/v1/peers`
Roster-wide peer identities with per-target presence. A peer is `online` if it's online on **any** of its
deployed nodes (matching the panel's most-alive-wins view for multi-node peers).
```json
{ "peers": [
  { "peer_id": "p_9d40f5665d", "public_key": "1+5Gf…=", "title": null,
    "user": "bob", "user_id": "u_…", "online": true, "last_handshake": 1783620085,
    "targets": [ { "node": "1b8e0bcb0b4c", "iface": "awg0", "address": "10.8.0.10",
                   "online": true, "node_live": true } ] } ] }
```

### `GET /api/v1/summary`
Fleet totals.
```json
{ "version": "1.8.4-beta",
  "nodes": { "total": 5, "online": 5 }, "peers": { "total": 27, "online": 20 },
  "throughput": { "rx_bytes_per_sec": 2082447, "tx_bytes_per_sec": 1249463 },
  "generated_at": 1783620181 }
```

### `GET /metrics`
Prometheus text exposition (`v0.0.4`). **Per-node cardinality only** — never per-peer, which would
explode the series count on a large fleet (peer detail lives in the JSON API). Series:

| metric | type | labels | meaning |
|---|---|---|---|
| `swg_panel_up` | gauge | — | 1 whenever the panel answers |
| `swg_panel_build_info` | gauge | `version` | build info (value 1) |
| `swg_nodes_total` / `swg_nodes_online` | gauge | — | fleet node counts |
| `swg_peers_total` / `swg_peers_online` | gauge | — | fleet peer counts |
| `swg_fleet_rx_bytes_per_second` / `…_tx_…` | gauge | — | fleet aggregate throughput |
| `swg_node_up` | gauge | `node`,`name` | 1 online / 0 offline |
| `swg_node_peers` / `swg_node_peers_online` | gauge | `node`,`name` | per-node peer counts |
| `swg_node_rx_bytes_per_second` / `…_tx_…` | gauge | `node`,`name` | per-node throughput |
| `swg_node_last_seen_timestamp_seconds` | gauge | `node`,`name` | last sync (unix) |
| `swg_node_cpu_percent` / `_memory_percent` / `_disk_percent` | gauge | `node`,`name` | host health |
| `swg_node_cpu_max_percent` | gauge | `node`,`name` | busiest single logical CPU |
| `swg_node_cpu_saturated_cores` | gauge | `node`,`name` | count of logical CPUs ≥ 90% |
| `swg_node_cpu_iowait_percent` | gauge | `node`,`name` | time waiting on I/O — **not** CPU |
| `swg_node_uptime_seconds` | gauge | `node`,`name` | host uptime |

`swg_node_cpu_percent` is **CPU utilization, meaned across logical CPUs (0–100)** — a fully busy 8-CPU node
reads `100`, not `800`, so it is directly comparable across differently-sized nodes.
`swg_node_cpu_max_percent` and `swg_node_cpu_saturated_cores` catch what a mean hides: a pinned
single-threaded datapath saturates one CPU, and on 8 CPUs that is a mean of `12.5`. Alert on
`swg_node_cpu_saturated_cores > 0` rather than on the mean.

`swg_node_cpu_iowait_percent` is the share of time blocked on I/O. It **raises the load average but is not
CPU** — alerting on load alone is what makes a busy disk look like a busy processor.

> **Changed in 1.2.12-beta.** `swg_node_cpu_percent` previously reported *load average per core*, which
> counts uninterruptible-sleep tasks — so disk I/O and a brief fork storm (an ssh login) both read as
> "CPU", and the value could exceed 100. Alert thresholds tuned against the old meaning should be
> revisited. A node still running an older `swg-noded` falls back to the old load-per-core value until
> it is updated, and emits neither `swg_node_cpu_saturated_cores` nor `swg_node_cpu_iowait_percent`.

## Webhooks

The panel POSTs a signed JSON body to each configured URL when a subscribed event fires. Events:
`peer.added`, `peer.removed`, `node.online`, `node.offline`.

```json
{ "event": "node.offline", "ts": 1783620181,
  "data": { "id": "1b8e0bcb0b4c", "name": "moscow-1", "last_seen": 1783620090 } }
```

Every delivery carries a signature header so you can verify it came from the panel:

```http
X-SWG-Signature: sha256=<hex HMAC-SHA256(secret, raw_body)>
```

The secret is generated when you add the webhook (shown once). Delivery is best-effort with one retry;
node online/offline is derived from sync staleness, so `node.offline` fires when a node misses syncs past
the offline window (`NODE_OFFLINE`, 30s). A server that goes silent because it is being updated, re-installed, converted or
uninstalled sends nothing while that work runs and for two minutes after a good end: back by then, there is no event; still
silent, or the work failed, `node.offline` goes out then. Work that gives no sign of life for five minutes no longer counts
as running. The panel's own restart sends no events for servers that report back within two minutes, except `node.online` for one it had
announced as offline before. `/api/v1` and `/metrics`
hold nothing back: `swg_node_up` is 0 whenever the node is not reporting. The online/offline watcher does **no work at all** when you have
no webhooks configured.

## The CSQTT app's API

A second, separate surface: ten routes under `/api/app/v1` for the **CSQTT phone app**. The app installs a node (or a
master) on a server over SSH and then asks its panel for five things: which node a box is, a node's record, a csqtt
server on that node, a device for the phone itself, and that server's own VK or Dion sign-in handed over from the phone.
Since 1.8.14 it also restarts and deletes a csqtt server there. Unlike the read-only API above, it **can change the
fleet**, within those things.

- **Its own access, not an API token.** An app is paired with a one-time code and gets a token of its own (`swgat_…`).
  A read-only token (`swgp_…`) opens none of these routes, and an app's token opens nothing else in the panel.
- **The External API switch does not govern it.** A paired app has access until you revoke it:
  **Settings → Integrations → Apps → Revoke**. What the app created stays, and the same phone added again goes on with it.
- **The token travels in `Authorization: Bearer` only**, never in a URL.
- **Every write goes through the same doors as the panel's own screens,** so every rule of theirs applies and the
  activity log names the app ("via the app …").

### Pairing

A code is valid for 15 minutes and works once. There are two ways to get one:

| where | how |
|---|---|
| in the panel | **Nodes → Add node → Code for the app** (also **Settings → Integrations → Apps**): a QR and its text |
| on the panel's own box | `sudo swg-app-code` prints one (Docker: `docker exec swg-panel swg-app-code`) |

The code is `swga1_` and base64url of `{"u": the panel's address, "k": the sha256 of its certificate, "t": the signed part}`;
`u` and `k` are empty in a code printed on the box. The app exchanges it:

```http
POST /api/app/v1/pair
{"code": "swga1_…", "install": "<the app's install id>", "label": "Pixel 8"}

{"ok": true, "panel": {"version": "1.8.12", "url": "https://panel.example"}, "data": {"token": "swgat_…"}}
```

`install` is 16 to 64 characters of `A-Za-z0-9_-`, made by the app once. One record per phone: pairing again with the
same `install` replaces that phone's token, and after a revoke the phone goes on with the nodes and the device it made.
Refusals: `code_invalid` (401), `code_expired` (410), `code_used` (409).

### Routes

Every answer is `{"ok", "panel": {"version", "url"}, "data"}`. A refusal is `{"ok": false, "panel", "code", "field"?, "error"}`
under its HTTP status. A `401` with no `panel` in it comes from a panel older than 1.8.12 — except on the address
nodes dial while the panel's own pages are on an address of their own (**Settings → Panel access**): there a caller with
no app token and no valid code is told nothing of the panel, and its refusal carries `code` but no `panel` (an older
panel answers 404 there).

| route (under `/api/app/v1/`) | does |
|---|---|
| `POST pair` | above |
| `GET nodes/{id}` · `GET nodes?key={hex}` | one node: `id, name, kind, online, synced, endpoint_host, failover_of?, csqtt: {lines, why?}, servers: [{iface, port, line, build, state, reason?, devices?}]` |
| `POST nodes` `{name, vps, endpoint_host?}` | a node's record: `{id, name, token, ref}` |
| `POST nodes/{id}/delete` | removes a record this app made, while no node has ever synced with it |
| `GET nodes/{id}/csqtt/defaults` | `{iface, host, port, subnet, line, build}`: what the panel's own create sheet would propose, moved past anything the create refuses. The host is the first of these the create takes: the node's endpoint, its other names, its reported addresses (public ones first); with none, `0.0.0.0` (every address) |
| `POST nodes/{id}/csqtt` `{iface, host, port, subnet}` | a csqtt server at line 2.5, made as the panel's own create sheet makes one — with both scanner protections on (a server from csqtt 2.6 answers only apps with the check, and takes no WRAP start) |
| `POST nodes/{id}/csqtt/{iface}/device` `{label, hashes?}` | this phone's device there: `{host, port, line, password, hashes, teams?, dion?, calls?, prov?, disabled?}` |
| `POST nodes/{id}/csqtt/{iface}/account` `{kind, cookies? \| token? \| remove?}` | hands the server its own VK or Dion sign-in (`kind`: `vk`, `dion`): `{pending, remove}` |
| `POST nodes/{id}/csqtt/{iface}/restart` | restarts that server: `{iface, online}` (1.8.14) |
| `POST nodes/{id}/csqtt/{iface}/delete` | deletes that server, and the devices that are on no other server: `{iface, online}` (1.8.14) |

- `key` is `sha256("swg-app-node\0" + sha256hex(node token))`, computed on the box. It is never the token's own hash.
- `POST nodes` again with the same `vps`, while no node has synced with the record: the same record with a fresh
  token, and the retry's `name` and (when given) `endpoint_host`. Once a node has synced: `409 node_synced`.
- `POST …/csqtt` creates and never edits: the same request again answers as the first did, other values answer
  `409 exists`.
- `POST …/device` again answers the same device. `hashes` (VK call links or their hashes, VK Teams links and Dion rooms,
  at most 6 of each kind) go to a user made for this phone, after the links the pool gives it; a user the phone already
  has a device under keeps its own. The answer's `hashes` are the device's VK call hashes, as its csqtt:// link carries
  them. On a 2.5-line server the answer also carries what the CSQTT app's link carries, each only when it has a value:
  `teams` and `dion` (whole links: the user's VK Teams links and Dion rooms; a csqtt 2.6 server running «По ссылкам» puts
  its own first), `calls` (`hashes` or `server`, as the 2.6 server runs; absent for the app's own call), `prov` (`dion`;
  absent for VK, and under `server`).
- `POST …/account` gives a server from csqtt 2.6 its own VK account (`cookies` of a sign-in, or a `token` `vk1.a.…`) or
  Dion account (its two cookies `vc-authentication-token=…; vc-refresh-token=…`, or `vc-access-token` for the first, Dion's older name), or takes one away (`remove: true`). The panel
  relays it to the server with the node's next sync and keeps none of it; the server checks it with VK or Dion, and the
  panel's window of that server shows what it reports. A server on an older build: `409 needs_26`.
- `POST …/restart` and `…/delete` work on any csqtt server of the node, whoever made it. `online: false`: the node is not
  reachable now and does it at its next sync. A restart changes no setting. A delete is not asked twice: the app shows the
  server's `devices` first (how many devices lose it; one that is on another server too keeps that one). The same delete
  again answers `404 not_found`. A panel before 1.8.14 has neither route, and its servers carry no `devices`.
- `csqtt.why`, when no 2.5 server can be made on the node: `off`, `not_managed`, `arch` or `old`.
- A server's `state`: `stopped`, `failed` (with `reason`), `running` or `starting`.

| code | status | when |
|---|---|---|
| `unauthorized` | 401 | no token, a wrong one, or an access that was revoked |
| `invalid` (with `field`) | 400 | a field the panel refuses |
| `not_found` | 404 | no such node, server or route |
| `not_yours` | 403 | deleting a node this app did not add |
| `node_synced` | 409 | the record has a node behind it |
| `node_offline` (with `synced`) | 409 | the panel holds no report of the node yet: wait and ask again |
| `needs_26` | 409 | the server runs a csqtt build before 2.6, which takes no account |
| `not_reported` | 409 | the node has not reported that server yet: wait for its next sync and ask again |
| `node_update` | 409 | the node's swg-noded is too old to hand a server its account: update the node |
| `csqtt_unavailable` (with `why`) | 409 | as `csqtt.why` |
| `exists` | 409 | a server of that name with other settings |
| `server_full` | 409 | no address left on that server |
| `stopped` | 409 | a restart of a server that is stopped: start it in the panel |
| `no_proposal` (with `field`) | 409 | `defaults`: nothing is left that the create would take (every subnet held) |
| `bad_request` | 400 | a body that is not a JSON object |
| `too_large` | 413 | a body over 16 KiB |
| `internal` | 500 | the panel failed to answer; its log says why |

A refusal of the door behind a call is passed through with its own code (for example `failover_read_only`,
`system_iface`).

## Examples

**Liveness** — no auth:

```bash
curl -s https://panel.example.com/api/v1/health
```

**The whole fleet** — with a token:

```bash
curl -s -H 'Authorization: Bearer swgp_…' https://panel.example.com/api/v1/servers | jq
```

**One node's peers**, with handshake timing:

```bash
curl -s -H 'Authorization: Bearer swgp_…' https://panel.example.com/api/v1/servers/moscow-1/peers | jq
```

**Prometheus** — scrape config:

```yaml
scrape_configs:
  - job_name: swg-panel
    metrics_path: /metrics
    authorization:
      credentials: swgp_…            # your API token
    static_configs:
      - targets: ['panel.example.com']
```

Uptime Kuma: add an **HTTP(s) - Keyword** monitor on `/api/v1/health`, keyword `"ok"`.

Terraform/Ansible: read `/api/v1/servers` and `/api/v1/peers` to discover fleet state for inventory or
drift checks (the API is read-only — provision through the panel UI/roster).
