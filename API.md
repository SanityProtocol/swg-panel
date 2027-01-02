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

To let another program **change** things, such as a bot that creates users, use the [Control API](#control-api) (since 1.8.15): it has its
own accesses and tokens, and no token of the read-only API opens it.

The **CSQTT app** has a separate API with an access of its own, which can add a node and create a csqtt server on it:
[The CSQTT app's API](#the-csqtt-apps-api). Nothing above or below that section applies to it, and no token of this one opens it.

## Contents

- [Authentication](#authentication)
- [Endpoints](#endpoints)
- [Webhooks](#webhooks)
- [Control API](#control-api)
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

## Control API

Since 1.8.15. Another program manages the panel: a Telegram bot, a site, a script. It creates users, sets their end date
and limits, puts them into groups, blocks and renews them, and gives them devices on your servers. Nothing above this section applies to it: it has accesses of
its own, and it **can change things**.

### Start

1. **Settings → Integrations → Control API → Add access.** Give it a name and choose what it may do. «Only its own users»
   suits a bot or a site that sells access; «The whole panel» suits your own scripts.
2. Copy the token (`swgc_…`). It is shown once; the panel keeps only its hash.
3. Ask what it may do:

```bash
curl -H "Authorization: Bearer $TOKEN" https://panel.example.com/api/v2/me
```

The address is your panel's, with its path if it has one (`https://example.com/swg/api/v2/…`). The token goes in
`Authorization: Bearer` only, never in a URL. Without a valid token the API does not answer at all: you get what the
panel answers on any unknown path (`401` or `404`), so a wrong token and a wrong address look the same.

It answers on every address of the panel, the one your nodes dial included, also when you moved the panel's pages to a
private one (**Settings → Panel access**). Keep a token as you would keep the panel's password, and revoke one you no longer use.

Any change to an access holds from its next call. **New token** ends the old one at once and keeps everything else.
**Revoke** ends the access; what it created stays. The switch on the card stops every access and keeps them.

### What an access may do

Four areas, each **no access**, **read** or **change**. This version of the API has routes in the first, and in the second for reading.

| area in `/me` | what it covers |
|---|---|
| `people` | users, groups, devices, their limits |
| `servers` | nodes, interfaces, turn proxies |
| `rules` | routing, blocking |
| `panel` | events, statistics, settings |

- **Only what it created** (`only_own`): users, groups and devices it did not create do not exist for it; of a
  user it created it sees every device. Asking for one answers
  `not_found`, lists leave them out, and it cannot put them into a group. What it can still notice: a group name somebody else
  uses is refused, and when you put a user of yours into its group, that group's `volume` counts them.
- **Only chosen nodes** (`only_nodes`): other nodes and their interfaces do not exist for it. A device's connections there are not
  shown, `other_connections` says how many there are, and a device that has one cannot be deleted, reissued or taken from its
  user, only blocked or changed. A user who has a device on another node cannot be deleted either. Users and groups themselves
  belong to the whole panel: it can change, block and renew any it sees, wherever their devices are. Add «Only what it
  created» to keep it to its own.

No access can change the panel's password, its address, or any access, and none can clear the event log.

### Answers

```json
{ "ok": true, "data": { "id": "4f1c…", "name": "Anna" } }
{ "ok": false, "code": "invalid", "field": "expires_at", "error": "expires_at must be a whole number from 1 to 32503680000" }
```

Decide by `code`; `error` is for people and may change. `field` names the field it is about. `reason`, when present, says
more: with `no_access` the right that is missing (`people:read`, `people:change`), with `confirm` what would change
(`mrtt_calls_move`).

| code | status | what to do |
|---|---|---|
| `invalid` | 400 | fix the field named in `field` |
| `no_access` | 403 | the access may not do this: change it in the panel |
| `not_found` | 404 | no such user, group, device, server, interface or route, or not one this access may see |
| `conflict` | 409 | it clashes with what is there; `reason` says with what, see below. Without one: the `external_id` belongs to another record, or another access made this one and keeps its number |
| `confirm` | 409 | the change alters how some devices get their calls: `devices` says how many move and how many stop working until they take a new link (`cut`). To do it, send it again with `confirm: true`, a `DELETE` with `?confirm=true` |
| `too_large` | 413 | a body over 256 KiB |
| `busy` | 429 | your previous change is still under way; wait `Retry-After` seconds and send it again |
| `unavailable` | 503 | the panel is about to restart, or cannot read its history right now; try again in a minute |
| `internal` | 500 | an error in the panel; its log says more |

With `conflict`, `reason` may be: `exists` (the address, the key or the connection is taken), `subnet_full` and `turn_full` (no
room on that interface), `no_report` (the server has not said yet which addresses it has), `assigned` (the device is another
user's), `last_target` (a device keeps at least one connection), `not_running` (the panel is still taking that server over), `failover_read_only` (a failover node takes no devices of its
own), `not_bound` (that phone is not bound any more), `node_update` (the node is too old for it).

**Send changes one at a time.** An access has one change under way at once; a second gets `busy`. Reads are not limited.

Times are seconds since 1970 (UTC). Traffic is in bytes, speed in Mbit/s. `download` is what the user receives. In a
`PATCH`, a field you leave out stays as it is, and `null` clears it (a name cannot be cleared). A limit is replaced whole. An
unknown field, or a filter given twice, is refused, so a typo is never silently ignored.

### Your own numbers: `external_id`

Give each user, group and device the number it has in your program (up to 128 characters). Then:

- **A create can be repeated.** If an answer got lost, send the same create again: a number this access has used before answers
  `200` with the record it already has, and changes nothing, whatever else the call says. A new one answers `201`.
- **You can find it:** `GET /api/v2/users?external_id=1042`.
- **You can take over users you already had:** `PATCH` a user created in the panel with an `external_id`, and from then on
  it counts as created by this access. An access limited to «Only what it created» does not see them yet: switch that off for
  it, send the `PATCH` with its own token, and switch it on again. Users another access created cannot be taken over while that
  access exists.

Each access has numbers of its own. They belong to the access, not to the token, so a new token keeps them; an access
that was revoked and added again starts without them.

### Lists

A list answers up to `limit` rows (100, at most 1000) and `next`. While `next` is not `null`, ask again with
`cursor=<next>` and the same filters. Records created or deleted meanwhile do not disturb it: every record that was there the
whole time comes exactly once.

### Routes

`openapi.json` holds all of this for programs: every route, field and limit.

| route | needs | what it does |
|---|---|---|
| `GET /api/v2/me` | any access | what this access may do, the panel's version, and `utc_offset`: how many seconds the panel's clock is ahead of UTC right now |
| `GET /api/v2/openapi.json` | any access | this list, OpenAPI 3.1 |
| `GET /api/v2/users` | people: read | users. Filters: `q`, `external_id`, `group`, `state`, `online`, `expires_before`, `expires_after` |
| `POST /api/v2/users` | people: change | a new user |
| `GET /api/v2/users/{user}` | people: read | one user |
| `PATCH /api/v2/users/{user}` | people: change | changes what is sent |
| `DELETE /api/v2/users/{user}` | people: change | deletes the user. `?devices=delete` deletes their devices too; otherwise they stay without an owner, and their configs stop working |
| `POST /api/v2/users/{user}/block` | people: change | cuts the user off and changes nothing else |
| `POST /api/v2/users/{user}/unblock` | people: change | lets them back |
| `POST /api/v2/users/{user}/renew` | people: change | a later end date, and the volume counted anew |
| `GET /api/v2/users/{user}/usage` | people: read | traffic by `day` or `month` (`by`), `from` and `to` as `YYYY-MM-DD`, at most 366 days. A day begins at midnight of the panel's time zone |
| `GET /api/v2/groups` | people: read | groups. Filter: `external_id` |
| `POST /api/v2/groups` | people: change | a new group, with `members` |
| `GET /api/v2/groups/{group}` | people: read | one group |
| `PATCH /api/v2/groups/{group}` | people: change | changes what is sent; `add` and `remove` are lists of user ids; one in `remove` that is gone already is left out |
| `DELETE /api/v2/groups/{group}` | people: change | deletes the group; its users stay |
| `GET /api/v2/devices` | people: read | devices. Filters: `user`, `server`, `kind`, `state`, `online`, `external_id`, `q` |
| `GET /api/v2/users/{user}/devices` | people: read | a user's devices, with the same filters |
| `POST /api/v2/users/{user}/devices` | people: change | a new device of this user, with `connections` |
| `GET /api/v2/devices/{device}` | people: read | one device |
| `PATCH /api/v2/devices/{device}` | people: change | changes what is sent. `user: null` takes the device from its user, and its configs stop working |
| `DELETE /api/v2/devices/{device}` | people: change | deletes the device |
| `POST /api/v2/devices/{device}/block` | people: change | cuts the device off and changes nothing else |
| `POST /api/v2/devices/{device}/unblock` | people: change | lets it back |
| `POST /api/v2/devices/{device}/reissue` | people: change | new keys and passwords: every config and link given out before stops working |
| `POST /api/v2/devices/{device}/forget-phones` | people: change | csqtt: frees the places of bound phones, one or all |
| `GET /api/v2/devices/{device}/usage` | people: read | traffic, as of a user |
| `POST /api/v2/devices/{device}/connections` | people: change | one more connection |
| `PATCH /api/v2/devices/{device}/connections/{server}/{interface}` | people: change | changes a connection, or moves it to another server or interface |
| `DELETE /api/v2/devices/{device}/connections/{server}/{interface}` | people: change | removes a connection |
| `GET /api/v2/servers` | servers: read | servers |
| `GET /api/v2/servers/{server}` | servers: read | one server |
| `GET /api/v2/servers/{server}/interfaces` | servers: read | its interfaces |
| `GET /api/v2/servers/{server}/interfaces/{interface}` | servers: read | one interface |
| `GET /api/v2/interfaces` | servers: read | the interfaces of every server. Filters: `kind`, `accepts` |

### A user

```json
{ "id": "4f1c0a9be2d7", "external_id": "1042", "own": true,
  "name": "Anna", "note": "", "tag": "", "state": "active", "slowed": false,
  "expires_at": 1801526400, "created_at": 1798848000,
  "speed_limit": { "download": 50, "upload": 20 },
  "volume_limit": { "total": 100000000000, "period": "month", "at_limit": "block" },
  "volume": { "download": 7340032, "upload": 1048576, "counted_from": 1798761600, "resets_at": 1801440000, "reached": null },
  "groups": [], "call_links": [], "online": true, "devices_count": 1, "devices": ["9b20c4d1e7aa"] }
```

- `state`: `active`, `blocked`, `expired` or `over_limit` (their own volume or a group's is used up). `slowed`: a volume limit
  that slows down instead of blocking has been reached.
- `speed_limit`: `{download, upload}`, either or both, or one `{total}` for both directions together.
- `volume_limit`: `{download, upload}` or `{total}`, at least 100 MB; `period` is `day`, `week`, `month` or `total` (never resets);
  `at_limit` is `block` or `slow`; both are always given. `volume` is what has been counted against it; its `download` and
  `upload` are `null` while the panel cannot read its history.
- Periods follow the calendar of the panel's time zone: a `month` begins on the 1st, a `week` on Monday, whatever day the user
  was created. For a paid month with an amount of its own, use `total` and `renew`, as below.
- `call_links`: at most 16 of each kind (VK, VK Teams, Dion). Left out when a user is created, the panel gives links from its
  own list, if it has any; sent, they are exactly the ones you send.
- `own` says whether this access created the user. Another access's `external_id` is shown as `null`.

A group has `id`, `external_id`, `own`, `name`, `members`, `speed_limit`, `volume_limit`, `volume` and `csqtt`. Its volume is one amount shared by all
members, and so is its speed limit: all members together get that speed on each node. A member with a speed limit of their
own has that one instead. To give every customer the same speed, set it on each user.

`csqtt` is what the group gives its members' links on csqtt servers: `{"streams": 20, "connections": 2, "bind_phones": true}`. `streams`
(3–100) is the most for each connection, `connections` (1–100) how many phones and computers may use one link at once, `bind_phones`
whether a link works only on the devices that connected first. `null` means the group says nothing and the server decides. In a PATCH a
key left out stays, `null` clears it, and `"csqtt": null` clears all three. What is set for a device itself comes first; of several groups
the lowest number holds, and `true` before `false`. `bind_phones` takes effect on csqtt newer than 2.6.1.

### A device

```json
{ "id": "9b20c4d1e7aa", "external_id": "1042-phone", "own": true, "user": "4f1c0a9be2d7", "title": "Phone",
  "state": "active", "blocked": false, "slowed": false, "expires_at": null, "created_at": 1798848000,
  "speed_limit": null, "volume_limit": null, "volume": null,
  "csqtt": { "streams": null, "connections": null, "bind_phones": null },
  "online": true, "last_seen": 1798850000, "public_key": "3p7b…=",
  "connections": [
    { "server": "a1b2c3", "interface": "awg0", "kind": "amneziawg", "address": "10.8.0.5", "role": "primary",
      "settings": null, "speed_limit": null, "online": true, "last_seen": 1798850000, "endpoint": "198.51.100.7:51000", "applied": "yes" } ],
  "other_connections": 0, "phones": [] }
```

- `state` counts its user's too: a device of a blocked user is `blocked`. `blocked` is the device's own block.
- `online`: a server that carries it is heard from and reports it online. `last_seen` is when it was last seen, `endpoint` the address
  it came from, when the server can tell.
- `kind`: `wireguard`, `amneziawg`, `csqtt`, `wdtt` or `mrtt`. A device may have connections of several kinds, on several servers.
- `role`: `primary` or `backup`, the mark the user sees; `null` for none.
- `settings`: `{dns, mtu, allowed_ips, keepalive}`, what this connection's config says instead of its interface (WireGuard and
  AmneziaWG). Replaced whole; `null` removes them.
- `csqtt` is the device's own values for links on csqtt servers, as a group has them: `streams`, `connections`, `bind_phones`. `null` means
  it follows its user's groups, and after them the server.
- **`applied`: whether the server does already what you asked.** `yes`; `waiting`, a server asks the panel every few seconds; `server_offline`, it
  will when it is back. For a device that is blocked, expired or over its volume, `yes` means it has been cut off. It speaks of
  access and address, not of speed limits.

```bash
# where there is room
curl -H "$H" "$API/interfaces?kind=amneziawg&accepts=true"

# a phone for Anna
curl -H "$H" $API/users/4f1c0a9be2d7/devices -d '{"title": "Phone", "external_id": "1042-phone",
  "keys": {"public": "3p7b…="}, "connections": [{"server": "a1b2c3", "interface": "awg0"}]}'
```

`keys.public` is needed with WireGuard and AmneziaWG: your program makes the pair and keeps the private half, the panel never asks
for it. `keys.preshared` is optional; left out, the panel makes one. csqtt, WDTT and MRTT take no key and no address. Without
`address` the panel gives a free one. No answer here holds a pre-shared key or a password.

- **Move a connection:** `PATCH …/connections/a1b2c3/awg0` with another `server`, `interface` or both. It moves whole or not at all, and its role,
  settings and speed limit go along; the address is a new one unless you send it. The user needs the new config. A device that had
  csqtt, WDTT or MRTT only needs `keys.public` for its first WireGuard or AmneziaWG connection.
- **Reissue** needs a new `keys.public` when the device has a WireGuard or AmneziaWG connection. If the panel kept its config for the
  user's subscription page, that config is removed: only your program has the new key.
- **Give a device to another user** in two steps, `user: null` and then `user: "<id>"`; then reissue it. An access with «Only what it created»
  cannot take a device that it did not make: give it an `external_id` first.
- **Free phones:** `POST …/forget-phones` with `{"all": true}` or `{"phone": "<id from phones>"}`, always one of the two. Each phone freed is refused for
  10 minutes, so that another can take its place. The answer says how many were asked (`asked`) and which servers refused; until a
  server has done it, the phone is listed with `freeing: true`.

### Servers and interfaces

A server has `id`, `name`, `state` (`online`, `offline`, `never_seen`), `working` (what is being done on it right now), `last_seen`, `version`,
`update_available`, `restart_recommended`, `load` in percent, `kinds` (what an interface there could be), `address`, `created_at`, `failover_of`, and
how many `interfaces` and `devices`.

An interface has `server`, `server_name`, `name`, `title`, `kind`, `state` (`creating`, `running`, `stopped`, `failed`, `unknown`) with `reason`, `port`, `subnet`,
`free_addresses` (`null` when it has no fixed number), `devices`, `load`, and `accepts`: whether a device made there now would work. If not, `why_not`
says `read_only` (a failover node), `server_offline`, `not_running` or `full`. Links between your nodes are not listed.

### A month sold by a bot

```bash
API=https://panel.example.com/api/v2
H="Authorization: Bearer $TOKEN"

# paid: a user for 30 days with 100 GB for the whole term
curl -H "$H" $API/users -d '{"name": "Anna", "external_id": "1042", "expires_at": 1801526400,
  "volume_limit": {"total": 100000000000, "period": "total", "at_limit": "block"}}'

# paid again: a later end date, and another 100 GB from this moment
curl -H "$H" $API/users/4f1c0a9be2d7/renew -d '{"expires_at": 1804204800}'

# who ends within three days
curl -H "$H" "$API/users?expires_after=1801526400&expires_before=1801785600"
```

`renew` takes an absolute date, not «30 more days», so sending it twice does not give two months: the same `expires_at`
again changes nothing. The date must be later than now and not before the one the user has. To move a date back, use
`PATCH`. `null` removes the end date and counts the volume anew each time it is sent. A blocked user stays blocked.

A device with an end date of its own keeps it, and a user cannot end before their device: such a date is refused. `renew`
starts only the user's own volume anew. When a group's volume or a device's own limit is used up, that one still holds, and
after a renewal a user in such a group stays `over_limit`.

### If you go back to an older panel

1.8.14 has no control API: every call is refused (`401`, `404` or `501`). The accesses are kept and work again after an update.

- **Renewals are not known there.** It counts a renewed user from the start of the period, or from the very beginning with
  `total`, so users who renewed may be cut off. Raise or remove their volume limits before you go back.
- A user, group or device changed there loses its `external_id`, and a user their renewal too, and no longer counts as created by your
  access. Set the `external_id` again with `PATCH` and the same access, with «Only what it created» switched off for it meanwhile.

## The CSQTT app's API

A separate surface: ten routes under `/api/app/v1` for the **CSQTT phone app**. The app installs a node (or a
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
drift checks. `/api/v1` is read-only: to create and change users, use the [control API](#control-api).
