// reconcile.js — desired-state reconciliation for swg-panel.
//
// Inputs:
//   roster (desired) — the users.json envelope:
//     { version, users:{ "<uid>": {id,name,tag,note,...} },
//                peers:{ "<pid>": {id,user_id,pubkey,psk,overrides?,
//                                  targets:[{node,iface,ip,type,overrides?}], created_at} } }
//   stats  (observed) — node snapshots keyed by node:
//     { "<node>": { generated_at, interfaces:{ "<iface>":{ peers:[
//         { public_key, online, handshake_age, endpoint, allowed_ips } ] } },
//                   turn_proxies:[{connect,...}] } }
//
// A Peer is one credential deployed to one or more TARGETS, where a target is one
// (node, iface, ip). We compute a status PER TARGET and roll it up per peer, then
// per user. Status is derived every refresh, never stored:
//   online   ≥1 target online, and present on every live target
//   ready    present on every live target, none online yet
//   partial  present on some live targets, missing on others — redundancy gap
//   pending  brand new, still inside the grace window, not yet seen anywhere
//   dangling missing on every live target, past grace (the interface is GONE from the node -> Restore recreates it)
//   broken   the interface IS present but the peer's IP is outside its subnet -> the node can't add it; the
//            record is wrong, not the interface (-> Correct fixes the record; distinct from dangling)
//   unknown  every target's node is stale -> can't assert anything
//   working  its server is being updated, re-installed or converted (cfg.work): not seen because of that, not a fault
// A peer with no user (user_id null) is flagged `unassigned` (rendered grey); its
// deployment status is still computed so you can see whether it is live.
// Stale nodes never count as "missing" (they're unknown, not absent), so a peer
// stays "online" while a replica is briefly unreachable.
//
// Every time window here (node staleness, the creating/pending grace, the restoring window, expiry) is measured
// between two readings of the PANEL's clock: `now` is panelNow() and the timestamps come from the panel. Never
// compare a node-stamped time (a snapshot's `generated_at`) with a browser-stamped one — see nodeStatus below.

import { T } from "./js/i18n.js";

const DEFAULTS = { graceMs: 60000, nodeStaleMs: 30000, unblockMs: 300000, restoreGraceMs: 120000 };   // unblockMs: how long "restoring" shows after an unblock before falling back to the real status. restoreGraceMs: how long a peer must stay dangling/broken before Restore/Correct is offered (not a hiccup / mid-create)

// status priority for rolling several targets/peers into one (most-alive wins). faulty (handshake up, no data)
// sits just under online; blocked (reaching but no handshake) is a fault above the plain-missing states.
// disabled/blocking rank BELOW every live state so a single per-peer block never dominates a user that still
// has healthy peers; restoring ranks with the other transitional states.
const RANK = { online: 8, faulty: 7, ready: 6, expiring: 6, blocked: 5, partial: 4, restoring: 3, pending: 3, creating: 3, rotating: 3, dangling: 2, broken: 2, blocking: 1, disabled: 0, expired: 0, unknown: 1, working: 1 };

// IPv4 membership: is `ip` inside `cidr`? Unknown/unparseable -> true (never false-flag "broken"). IPv6 -> true
// (skip; the "broken" check only guards IPv4 subnets). Used to tell a present-but-wrong peer (broken) from a
// gone-interface peer (dangling).
function ipInCidr(ip, cidr) {
  if (!ip || !cidr || String(cidr).indexOf("/") < 0 || String(ip).indexOf(":") >= 0) return true;
  const parts = String(cidr).split("/"); const bits = +parts[1];
  if (!(bits >= 0 && bits <= 32)) return true;
  const toInt = a => { const o = String(a).split("."); if (o.length !== 4) return null; let v = 0; for (let i = 0; i < 4; i++) { const n = +o[i]; if (!(n >= 0 && n <= 255)) return null; v = (v * 256) + n; } return v >>> 0; };
  const a = toInt(ip), b = toInt(parts[0]); if (a === null || b === null) return true;
  const mask = bits === 0 ? 0 : (0xffffffff << (32 - bits)) >>> 0;
  return ((a & mask) >>> 0) === ((b & mask) >>> 0);
}

function ipOf(hostport) {
  if (!hostport) return "";
  const s = String(hostport);
  return s[0] === "[" ? s.slice(1, s.indexOf("]")) : s.split(":")[0];
}
function portOf(hostport) {
  if (!hostport) return "";
  const s = String(hostport); const i = s.lastIndexOf(":");
  return i < 0 ? "" : s.slice(i + 1);
}

// When a deployment was last seen, as an AGE in seconds its node measured: the ONE reader behind a device's «Online» cell,
// its user's row and the online lists (1.8.14, card csqtt-last-online — they read it three ways, and a csqtt or WDTT device
// counted only in the first, as «0» or nothing: a user online through csqtt read the age of another config, «2d»).
// One rule for every kind (card wg-last-online): the age reconcile() puts on the target (`seenAge`, see ageOn there).
// null: never, or nobody knows.
function targetSeenAge(t) {
  return t && t.seenAge != null ? t.seenAge : null;
}

function reconcile(roster, stats, now, cfg) {
  now = now || Date.now();
  cfg = Object.assign({}, DEFAULTS, cfg || {});
  roster = roster || {};
  stats = stats || {};
  const users = roster.users || {};
  const peerStore = roster.peers || {};

  // ⚠️ ONE CLOCK, AND IT IS THE PANEL'S. `cfg.nodeSeen` is when the PANEL received each node's last sync, by the
  // panel's own clock (`node_seen`), and `now` is this browser's clock corrected onto that same clock (panelNow,
  // from `panel_now` in /api/state). Both ends of the subtraction therefore come from one machine's clock.
  // It used to subtract the snapshot's `generated_at` — stamped by the NODE — from the browser's Date.now(),
  // so an operator whose PC clock differed from a node's by more than nodeStaleMs saw that node as stale
  // while it was syncing every 5 s: the node list (server-side, receipt time) said reporting, this said stale,
  // and `blocked` on the node page greyed out every action, interface creation included (client report,
  // 2026-09-22). `generated_at` stays as the fallback for a panel too old to send either field.
  // nodeLag: for a node that is NOT live, the whole seconds since it last reported — a figure in its last snapshot stopped
  // there; 0 for a live node, null when nothing says when it last reported (ageOn below adds it)
  const nodeStatus = {}, nodeLag = {};
  for (const node of Object.keys(stats)) {
    const seen = (cfg.nodeSeen || {})[node];   // Number.isFinite, not != null: a non-numeric would go NaN below,
    const gen = Number.isFinite(seen) ? seen : (stats[node] && stats[node].generated_at);   // and NaN reads "stale" — fall back instead
    nodeStatus[node] = (gen && (now - gen * 1000) <= cfg.nodeStaleMs) ? "live" : "stale";   // i18n-keys: internal states
    nodeLag[node] = nodeStatus[node] === "live" ? 0 : (Number.isFinite(gen) && gen > 0 ? Math.max(0, Math.round(now / 1000 - gen)) : null);
  }

  // When node `n` last saw a device, as an age, from its own entry `d` for it (a wg/awg peer; a WDTT / csqtt password):
  // WireGuard's handshake, else the `seen_age` the node keeps — when a password's bytes last moved, or the handshake WireGuard
  // forgot with its interface (a reboot, a Docker node's recreate). `seen_age` is for this display only: online, Restricted
  // and a link's state read `handshake_age`. A node that stopped reporting adds the time since its last report: its figure
  // stopped there, and a device on a node that died mid-session read «3s» for days. An entry with no age (a node too old to
  // send one; a value that is not a whole age) says «just now» while the device is online on it and nothing otherwise: the
  // rule there was before ages. null: never seen, or nobody knows.
  const ageOn = (n, d) => {
    const a = d ? [d.handshake_age, d.seen_age].find(v => Number.isFinite(v) && v >= 0) : undefined;
    if (a !== undefined) return nodeLag[n] != null ? a + nodeLag[n] : null;
    return d && d.online && nodeStatus[n] === "live" ? 0 : null;
  };
  // On a failover pair the fresher of the two members', so a device that just went offline on the failover node does not jump
  // to the primary's older time — every other figure of the row stays the serving member's. ageOn is asked PER MEMBER: on a
  // pair with one member updated, a device online on the other read the updated member's old time.
  // A server being worked on (cfg.work {node: word}, the panel's box_work): a device not seen on it is not missing,
  // restricted or misplaced, it is waiting for its server. What is seen and works keeps its own word.
  const WORK_HIDES = { unknown: 1, dangling: 1, broken: 1, blocked: 1 };
  const worked = (n, st, on) => (cfg.work && cfg.work[n] && WORK_HIDES[st]) ? (on && st === "blocked" ? "online" : "working") : st;
  const freshest = ages => ages.reduce((m, a) => a == null ? m : (m == null ? a : Math.min(m, a)), null);

  // observed peers, keyed node|iface|pubkey  (+ interfaces the node reports as DOWN, so we can say why)
  const observed = {}, ifDown = {};
  for (const node of Object.keys(stats)) {
    const ifaces = (stats[node] && stats[node].interfaces) || {};
    for (const iface of Object.keys(ifaces)) {
      if (ifaces[iface] && ifaces[iface].down) ifDown[node + "|" + iface] = ifaces[iface].down;
      for (const p of (ifaces[iface].peers || [])) observed[node + "|" + iface + "|" + p.public_key] = p;
    }
  }

  // turn-proxy attribution per node. A turn-proxied client reaches wg THROUGH the local proxy, so wg sees its
  // endpoint IP as the proxy's connect IP (typically 127.0.0.1) — that only says it came via SOME proxy, not
  // which. We attribute a turn-online peer to a proxy that forwards to the peer's OWN interface (proxy connect
  // port == the iface's wg listen port); several such proxies (redundancy) → pick the first, so exactly ONE
  // proxy claims the connection.
  const turnConnIps = {}, turnByPort = {}, turnSportSvc = {};   // node → {connectIP:true} · {wgPort:[svc]} · {wgSourcePort:svc}
  for (const node of Object.keys(stats)) {
    const ips = {}, byPort = {}, sportSvc = {};
    for (const tp of ((stats[node] && stats[node].turn_proxies) || [])) {
      const ip = ipOf(tp && tp.connect); if (ip) ips[ip] = true;
      const port = portOf(tp && tp.connect); if (port) (byPort[port] = byPort[port] || []).push((tp && tp.service) || "turn");
      // exact attribution: a peer whose endpoint is 127.0.0.1:<sport> came in through THIS proxy (disambiguates
      // several proxies fronting one interface). Nodes < the wg_sports change won't send these → we fall back below.
      for (const sp of ((tp && tp.wg_sports) || [])) sportSvc[String(sp)] = (tp && tp.service) || "turn";
    }
    turnConnIps[node] = ips; turnByPort[node] = byPort; turnSportSvc[node] = sportSvc;
  }

  const managed = {};
  const peers = Object.keys(peerStore).map(function (pid) {
    const p = peerStore[pid] || {};
    const pubkey = p.pubkey || "";
    const user = (p.user_id != null) ? (users[p.user_id] || null) : null;
    const createdMs = (p.created_at || 0) * 1000;
    const targetsIn = Array.isArray(p.targets) ? p.targets : [];

    const wpass = p.wdtt_password || "";
    const cpass = p.csqtt_password || "";
    const targets = targetsIn.map(function (t) {
      // Self-contained keyless target (WDTT or csqtt — authoritative from the roster target `type`): status comes
      // from the server's OWN read-back (stats[node].wdtt / stats[node].csqtt), NOT WG observed peers. The
      // panel-owned password is shipped to the server (present in the read-back once synced) and binds to a device
      // once the client connects. `online`: WDTT = a recent WG handshake; csqtt (raw TUN, no handshake) = a
      // byte-delta (recent traffic) — so an idle-but-connected csqtt peer reads `ready`, not `online`.
      if (t.type === "wdtt" || t.type === "csqtt") {
        const src = t.type === "csqtt" ? "csqtt" : "wdtt";
        const pass = t.type === "csqtt" ? cpass : wpass;
        const instOn = n => ((stats[n] || {})[src] || []).filter(Boolean).find(w => w.iface === t.iface) || null;
        // A FAILOVER PAIR (docs/FAILOVER-PLAN.md §12.5): as the wg/awg branch below — the member this password is online
        // on, else a live one that runs the server, else the primary; every read here takes it, and the target says it
        const smb = cfg.mirrors ? cfg.mirrors[t.node] : null;
        let ssn = t.node;
        if (smb) {
          const pair = [t.node, smb];
          const onl = n => { const i = nodeStatus[n] === "live" ? instOn(n) : null; return !!(i && ((i.passwords || {})[pass] || {}).online); };
          const has = n => { const i = nodeStatus[n] === "live" ? instOn(n) : null; return !!(i && (i.active == null || i.active === "active")); };
          ssn = pair.find(onl) || pair.find(has) || t.node;
        }
        const inst = instOn(ssn);
        const dev = inst ? (inst.passwords || {})[pass] : null;   // the password's read-back entry (online + server-minted IP)
        const seenAge = freshest((smb ? [t.node, smb] : [t.node]).map(n => ageOn(n, ((instOn(n) || {}).passwords || {})[pass])));
        let st;
        if (nodeStatus[ssn] !== "live") st = "unknown";
        else if (!inst) st = ((now - createdMs) <= cfg.graceMs) ? "creating" : "dangling";   // the server is gone
        else st = !dev ? (((now - createdMs) <= cfg.graceMs) ? "creating" : "ready")   // password not shipped yet
                       : (dev.online ? "online" : "ready");                            // shipped/provisioned = ready; recent traffic/handshake = online
        st = worked(ssn, st, false);
        return { node: t.node, iface: t.iface, ip: (dev && dev.ip) || "", type: t.type, primary: t.primary || false,   // "primary" | "backup" | true (pre-backup rosters) | false
                 // A qWDTT instance running RAW gives the peer a SECOND address on its own TUN. It is not an
                 // alternative to `ip` — the peer holds both at once — so it rides alongside rather than
                 // replacing it. "" whenever the instance runs no raw datapath.
                 raw_ip: (dev && dev.raw_ip) || "",
                 extra_ips: (dev && dev.extra_ips) || [],   // csqtt 2.6.1: an address for each further phone of the key
                 limits: t.limits || null,   // its own speed limit (R7), as the wg/awg branch below carries it
                 status: st, online: st === "online", observed: null, via: null, viaTurn: null,
                 // what its server says of the networks behind it: whether its device is there to carry them. A router nobody uses
                 // moves no bytes, so `online` cannot tell; and a server that names no networks carries none.
                 nets_on: !!(inst && inst.nets && dev && (dev.online || (inst.nets[pass] || {}).by || (inst.nets[pass] || {}).dev)),
                 // keyless per-peer speed (byte-delta the node computes per password) — no wg wire counter exists, so
                 // this is a SEPARATE field from `observed` (which carries wg semantics 8+ widgets read). Overview
                 // top-talkers reads it to include WDTT/csqtt peers; nothing else touches it.
                 kwSpeed: dev ? { rx: dev.rx_speed || 0, tx: dev.tx_speed || 0 } : null,
                 // …and the same numbers in WG's shape, so the rate/total cells can render a keyless deployment
                 // without every widget learning what a password-keyed server is. `up_bytes` is client→server
                 // (server rx), `down_bytes` the reverse — the node documents that in _pw_speed. NOT `observed`:
                 // that field means "a wg wire peer" to a dozen call sites (handshake age, endpoint, faulty
                 // detection) and a keyless server has none of it.
                 kwXfer: dev ? { rx_speed: dev.rx_speed || 0, tx_speed: dev.tx_speed || 0,
                                 rx_bytes: dev.up_bytes || 0, tx_bytes: dev.down_bytes || 0 } : null,
                 seenAge: seenAge,   // targetSeenAge reads it
                 restorable: false, correctable: false, problemMs: 0, down: null,
                 ...(smb ? { served: ssn } : {}) };
      }
      // A FAILOVER PAIR (docs/FAILOVER-PLAN.md §4.6): `cfg.mirrors` {primary: failover node}. The target keeps `node` (every
      // door names the primary) and gains `served`, the member every per-node read below takes: the one this device is
      // online on, else a live one that reports the interface up, else the primary. Both count as managed: never orphans.
      const mb = cfg.mirrors ? cfg.mirrors[t.node] : null;
      let sn = t.node;
      if (mb) {
        managed[t.node + "|" + t.iface + "|" + pubkey] = managed[mb + "|" + t.iface + "|" + pubkey] = true;
        const pair = [t.node, mb];
        const onl = n => nodeStatus[n] === "live" && !!(observed[n + "|" + t.iface + "|" + pubkey] || {}).online;
        const has = n => nodeStatus[n] === "live" && !!(((stats[n] || {}).interfaces || {})[t.iface]) && !ifDown[n + "|" + t.iface];
        sn = pair.find(onl) || pair.find(has) || t.node;
      }
      const key = sn + "|" + t.iface + "|" + pubkey;
      managed[key] = true;
      const obs = observed[key] || null;
      let st, faultKind = null;   // which RESTRICTED signature fired: "churn" (session won't hold) | "nohs" (never got in)
      if (nodeStatus[sn] !== "live") st = "unknown";
      else if (obs) {
        if (obs.online) {
          st = "online";
          // FAULTY: the session will not HOLD. WireGuard renews a live session every 120s (REKEY_AFTER_TIME)
          // and a session dies at 180s, which is what `online` is measured against. So the INTERVAL between
          // handshakes reads directly on whether the tunnel is healthy: ~120s is a peer renewing on schedule,
          // and a much shorter interval means the session keeps collapsing and the client keeps rebuilding it.
          //
          // ⚠️ THIS REPLACES A RULE THAT COULD ONLY EVER FIRE ON A FALSE POSITIVE. The old test was "handshake
          // still valid but rx has been flat for 45s". WireGuard has no disconnect, so a client that closes its
          // tunnel leaves a valid handshake behind for up to 180s with rx flat — the rule's exact signature.
          // That produced the reported online → faulty → ready flicker on every single disconnect. Worse, it
          // could not detect anything else: sampling a production node showed a re-handshaking peer moving rx
          // on 18 of its 19 handshakes, so handshake traffic itself advances rx_bytes and "rx is flat" is
          // exactly equivalent to "the client is sending nothing at all" — idle or gone, never a fault.
          //
          // The node measures the cadence now (see _session_health), so it works with no browser open and
          // survives a reload; the browser-side rx history it replaces did neither. An older node sends no
          // cadence, and then nothing is flagged — a missing measurement must never invent a fault.
          // ⚠️ CHURN ALONE IS NOT EVIDENCE OF FILTERING. A session rebuilt every 15s reads the same whether a
          // middlebox is killing a working tunnel or the peer is connected and idle: neither moves data,
          // because a client that cannot get through is not sending any and one that is not trying is not
          // either. Measured on the production node — the operator's own router, working fine but with
          // nobody behind it, churned at 15s moving 180 B rx / 229 tx per interval and was shown as
          // Restricted; EVERY peer the rule flagged there was idle. So the fault is claimed only when
          // something was actually trying to flow between the handshakes. Healthy peers there moved
          // 65 KB–78 MB per interval, idle ones 180 B–2.8 KB, so the floor is nowhere near either edge.
          if (cfg.detectChurn !== false && obs.hs_gap_med != null
              && obs.hs_seen >= (cfg.churnMin || 3)
              && obs.hs_gap_med <= (cfg.churnGapS || 60)
              && (obs.hs_bytes_med || 0) >= (cfg.churnBytes || 16384)
              && !obs.ep_moves) { st = "blocked"; faultKind = "churn"; }   // a ROAMING client rehandshakes legitimately — its endpoint moved
        } else if (cfg.detectBlocked !== false && obs.endpoint && (obs.rx_bytes || 0) > 0
                   && obs.handshake_age == null && (now - createdMs) > cfg.graceMs) {
          // BLOCKED: the client IS sending packets (rx moved) but no handshake ever completed — it reaches the
          // server and the tunnel won't come up (DPI on the handshake, MTU, wrong params). The endpoint alone
          // does not prove that: a server conf can carry one, and then nothing has arrived at all.
          st = "blocked"; faultKind = "nohs";
        } else st = "ready";
      }
      else {
        // Not observed on a LIVE node. If the interface is still present but the peer's IP is outside its
        // subnet, the node CAN'T add it — that's a record mismatch ("broken", → Correct), NOT the interface
        // being gone ("dangling", → Restore recreates it).
        const ifm = ((stats[sn] || {}).interfaces || {})[t.iface];
        const sub = ifm && ifm.meta && ifm.meta.subnet;
        if (sub && t.ip && !ipInCidr(t.ip, sub)) st = "broken";
        else st = (now - createdMs) <= cfg.graceMs ? "creating" : "dangling";
      }
      const _w = worked(sn, st, !!(obs && obs.online));
      if (_w !== st) { st = _w; faultKind = null; }
      // Per-deployment Restore/Correct ripeness. A PARTIAL peer has individually dangling/broken targets that
      // must each ripen on their own before we offer to act, so the gate is keyed per deployment (not per peer).
      // Same persistence rule as the rollup below: only a sustained problem (not a hiccup / mid-create) qualifies.
      const _tk = pid + "|" + t.node + "|" + t.iface;
      const _tprob = (st === "dangling" || st === "broken");
      if (cfg.probSince) {
        if (_tprob) { if (!cfg.probSince[_tk]) cfg.probSince[_tk] = now; }
        else if (cfg.probSince[_tk]) delete cfg.probSince[_tk];
      }
      const _tms = (cfg.probSince && cfg.probSince[_tk]) ? (now - cfg.probSince[_tk]) : 0;
      const _trip = _tms >= (cfg.restoreGraceMs || 120000);
      const epIp = (obs && obs.endpoint) ? ipOf(obs.endpoint) : "";
      const via = epIp ? ((turnConnIps[sn] || {})[epIp] ? "turn" : "direct") : null;
      let viaTurn = null;
      if (via === "turn") {
        // Prefer the EXACT proxy: the wg endpoint's source port maps 1:1 to the proxy that opened it (node-reported).
        const eport = portOf(obs && obs.endpoint);
        const bySport = (turnSportSvc[sn] || {})[String(eport)];
        // Fall back (old nodes without wg_sports): attribute to a proxy forwarding to THIS iface (connect port ==
        // iface listen port); if several share it we can only guess the first.
        const lp = ((((((stats[sn] || {}).interfaces || {})[t.iface] || {}).meta) || {}).listen_port);
        const svcs = (turnByPort[sn] || {})[String(lp)] || [];
        viaTurn = bySport || (svcs.length ? svcs[0] : null);
      }
      return { node: t.node, iface: t.iface, ip: t.ip, type: t.type, primary: t.primary || false,   // "primary" | "backup" | true (pre-backup rosters) | false
               // THIS deployment's non-secret render overrides, carried through untouched (not derived — the
               // roster's own). effectiveClientParams needs them to rebuild a config from the encrypted blob,
               // and dropping them here is what made the panel's QR disagree with the peer's subscription page.
               overrides: t.overrides || null,
               limits: t.limits || null,   // THIS deployment's own speed limit (docs/LIMITS-PLAN.md R7), carried as stored
               status: st, fault: faultKind, online: !!(obs && obs.online), observed: obs, via: via,
               seenAge: freshest((mb ? [t.node, mb] : [t.node]).map(n => ageOn(n, observed[n + "|" + t.iface + "|" + pubkey]))),   // targetSeenAge reads it
               viaTurn: viaTurn,   // the SPECIFIC turn-proxy service the peer came in through (one per connection)
               restorable: (st === "dangling") && _trip,   // this deployment's interface is gone long enough → offer Restore
               correctable: (st === "broken") && _trip,     // this deployment's IP is out-of-subnet long enough → offer Correct
               problemMs: _tprob ? _tms : 0,                // how long THIS deployment has been a problem (confirm-modal copy)
               down: ifDown[sn + "|" + t.iface] || null,
               ...(mb ? { served: sn } : {}) };
    });

    const live = targets.filter(d => nodeStatus[d.served || d.node] === "live" && d.status !== "working");   // a device's other servers speak for it
    // "present" = the peer is realised on that server. A WG target proves it by being observed on the wire; a WDTT
    // target has no WG peer to observe, so its own read-back status (provisioned → online/ready) stands in for it.
    const present = live.filter(d => (d.type === "wdtt" || d.type === "csqtt") ? (d.status === "online" || d.status === "ready") : d.observed);
    const onlineAny = targets.some(d => d.online);
    let status;
    if (p._creating) status = "creating";          // optimistic: the create POST is still in flight
    else if (targets.length === 0 || live.length === 0) status = targets.length && targets.every(d => d.status === "working") ? "working" : "unknown";
    else if (present.length === 0) status = (live.length && live.every(d => d.status === "broken")) ? "broken"
                                            : ((now - createdMs) <= cfg.graceMs ? "creating" : "dangling");   // broken record vs gone interface
    else if (present.length < live.length) status = "partial";
    // All present → the most-alive of the targets' states, so a peer that still works somewhere is not
    // alarmed about a node it also lives on. ⚠️ SEEDED FROM A REAL TARGET, not from the literal "ready":
    // `blocked` RANKS BELOW `ready` (it is a fault, not an aliveness level), so seeding "ready" meant a
    // single-target peer whose one target was blocked rolled up to "ready" and the status could never be
    // seen. That was the second, independent reason "restricted" never appeared in the UI — the condition
    // could fire and the roll-up would still throw it away.
    else { status = present[0].status; present.forEach(d => { if ((RANK[d.status] || 0) > (RANK[status] || 0)) status = d.status; }); }

    // a key rotation in flight: the new key isn't on the wire yet — show "rotating", not dangling
    if (cfg.rotating && cfg.rotating.has(pid) && (status === "dangling" || status === "creating" || status === "unknown")) status = "rotating";

    // ACCESS LIFECYCLE (block / expiry) — DISPLAY rule. Priority: blocked > expired > about-to-expire > restoring.
    // Enforcement (dropping the peer from the node's desired set) is separate — this only decides the badge.
    //   • blocked / expired INTENTIONALLY remove the peer, so a resulting OFF-interface status (dangling, unknown,
    //     creating, broken, partial) is EXPECTED — show Blocked/Expired, NOT "dangling". A dangling peer that ISN'T
    //     blocked/expired is a real gone-interface fault and stands (→ Restore). The connected states (online/faulty)
    //     always stand — the block just hasn't propagated to the wire yet.
    //   • expiring / restoring don't remove the peer, so they overwrite only the neutral "ready".
    const blocked = !!(p.disabled || (user && user.disabled));
    const nowSec = now / 1000;
    const peerExp = +p.expiry || 0, userExp = (user && +user.expiry) || 0;
    const effExpiry = (peerExp && userExp) ? Math.min(peerExp, userExp) : (peerExp || userExp);   // the earlier binding date
    // A volume limit used up (/api/state `vol`, docs/LIMITS-PLAN.md R10) is expiry: the panel drops the device just the same.
    const vol = cfg.vol || null;
    const selfDate = peerExp > 0 && nowSec >= peerExp, userDate = userExp > 0 && nowSec >= userExp;
    const selfExpired = selfDate || (!!vol && vol[pid] === "cut");
    const userExpired = userDate || (!!vol && !!p.user_id && vol[p.user_id] === "cut");
    const expired = !blocked && (selfExpired || userExpired);
    const warnS = (cfg.expiryWarnDays != null ? cfg.expiryWarnDays : 3) * 86400;
    const expiring = !blocked && !expired && effExpiry > 0 && nowSec >= (effExpiry - warnS);   // inside the warn window, not yet past
    // UNBLOCK transient: `unblock_at` reads "restoring" briefly after an unblock, until the peer is back everywhere.
    const ublkAt = Math.max(p.unblock_at || 0, (user && user.unblock_at) || 0);
    const restoring = !blocked && ublkAt && (now - ublkAt * 1000) < cfg.unblockMs && !(live.length > 0 && present.length === live.length);
    const lifecycle = blocked ? "disabled" : expired ? "expired" : expiring ? "expiring" : restoring ? "restoring" : null;
    const removedByAccess = blocked || expired;   // these DROP the peer from the interface → its off-interface state is intended
    const OFF_STATES = { dangling: 1, unknown: 1, working: 1, creating: 1, broken: 1, partial: 1 };
    const takesLifecycle = s => s === "ready" || (removedByAccess && OFF_STATES[s]);   // online/faulty always stand
    if (lifecycle && takesLifecycle(status)) status = lifecycle;
    targets.forEach(d => {
      if (lifecycle && takesLifecycle(d.status)) d.status = lifecycle;   // per-target: same rule (the grid reads t.status)
      // a blocked/expired peer is intentionally off the node — never offer Restore/Correct, even when a removed
      // deployment reads "dangling".
      if (removedByAccess) { d.restorable = d.correctable = false; d.problemMs = 0; }
    });

    let reason = null;   // why a peer isn't healthy — surfaced on the status badge (incl. a DOWN interface)
    if (status === "dangling" || status === "partial" || status === "creating") {
      const dt = targets.find(d => d.down);
      reason = dt ? T("interface {v1} is down — {v2}", { v1: dt.iface, v2: dt.down })
                  : (status === "dangling" ? T("missing on every server")
                     : status === "partial" ? T("missing on some live servers") : T("created — not seen on a node yet"));
    } else if (status === "working") {
      reason = T("its server is being worked on — the device comes back with it");
    } else if (status === "blocked") {
      // name the datapath the peer's blocked interface(s) actually run (Wireguard vs AmneziaWG), so the "wrong
      // params" hint points at the right knobs; mixed / unknown → name both.
      const bt = new Set(targets.filter(d => d.status === "blocked").map(d => d.type));
      // datapath NAMES, not language — they are what the operator sees in wg/awg output   // i18n-keys
      const proto = (bt.has("awg") && bt.has("wg")) ? "Wireguard or AmneziaWG" : bt.has("awg") ? "AmneziaWG" : bt.has("wg") ? "Wireguard" : "Wireguard or AmneziaWG";   // i18n-keys
      // Two very different failures wear this badge, and they need different fixes: one never got in at all,
      // the other gets in and cannot stay. Churn wins when both are present — it is the more specific finding.
      reason = targets.some(d => d.fault === "churn")
        ? T("the tunnel keeps collapsing and being rebuilt — the session won't hold, which is what a filtered or DPI'd connection looks like")
        : T("reaching the server but the handshake never completes — likely DPI / MTU / wrong {v1} params", { v1: proto });
    }
    else if (status === "broken") reason = T("the interface is up but this device's IP is outside its subnet — the record needs correcting, not the interface");
    else if (status === "expired") reason = selfDate ? T("this device's access date has passed") : userDate ? T("the subscription's access date has passed") : T("its volume limit is used up");   // a date first: raising the volume would not bring it back

    // Restore/Correct is a REAL-PROBLEM affordance, not a hiccup: each deployment tracks how long it has been
    // dangling/broken (per-target block above, gated by restoreGraceMs) so a just-created peer, a brief node
    // blip, or a re-provision in flight never prompts it. The peer rolls up to "any deployment ripe".
    const restorable = targets.some(d => d.restorable);
    const correctable = targets.some(d => d.correctable);
    const problemMs = targets.reduce((m, d) => Math.max(m, d.problemMs || 0), 0);

    let lastAge = null;   // the freshest of its deployments, whatever their kind
    targets.forEach(d => {
      const a = targetSeenAge(d);
      if (a != null) lastAge = (lastAge == null) ? a : Math.min(lastAge, a);
    });

    return {
      id: pid, pubkey: pubkey, psk: p.psk || "", title: p.title || "",
      wdtt_password: p.wdtt_password || "", csqtt_password: p.csqtt_password || "", vk_hash: p.vk_hash || "",   // self-contained credentials (panel-owned) + optional VK hash — needed to build the client link
      user_id: (p.user_id != null) ? p.user_id : null,
      name: user ? (user.name || "") : "", tag: user ? (user.tag || "") : "",
      unassigned: !user,
      sub_hide: Array.isArray(p.sub_hide) ? p.sub_hide : [],   // config kinds the operator keeps OFF this peer's subscription page
      routes: Array.isArray(p.routes) ? p.routes : [],         // networks behind this device (docs/NETWORKS-PLAN.md §6)
      forwards: Array.isArray(p.forwards) ? p.forwards : [],   // ports of its nodes that lead here (docs/PORT-FORWARD-1814-DESIGN.md)
      share: (p.share && typeof p.share === "object" && !Array.isArray(p.share)) ? p.share : null,   // who may reach them (§15); null = everyone on the node
      // ⚠️ CARRIED OR THE BROWSER HALF IS DEAD. This rebuild is a whitelist, exactly like peer_set's on the panel, and a
      // field it does not name simply does not exist in the SPA — every `peer.private` test read undefined, so the
      // sharing guard never fired and a private device's own sheet showed the switch OFF. The server was right the whole
      // time, which is what made it look like it worked.
      private: p.private === true,      // the owner keeps this device and its networks to themselves (§18.6)
      router: p.router === true,        // a router: several devices behind this address — the torrent guard never flags it (S11b)
      limits: p.limits || null,         // the device's own speed limit (docs/LIMITS-PLAN.md §3.4) — read by js/limits.js
      volume: p.volume || null,         // …and its own volume limit (§3.5)
      csqtt_streams: p.csqtt_streams || 0, csqtt_devices: p.csqtt_devices || 0, csqtt_bind: p.csqtt_bind || "",   // its own on csqtt servers (js/csqtt-owner.js); 0, "" = none
      overrides: p.overrides || null,   // peer-wide render overrides (the fallback under each target's own) — see the target field
      targets: targets, created_at: p.created_at || null, modified_at: p.modified_at || null,
      status: status, reason: reason, online: onlineAny, lastHandshakeAge: lastAge,
      presentCount: present.length, liveCount: live.length,
      restorable: restorable,     // any deployment dangling long enough to be a real problem, not a hiccup → offer Restore
      correctable: correctable,   // any deployment broken long enough → offer Correct
      problemMs: problemMs,       // longest a deployment has been a problem (for the confirm modal copy)
      disabled: blocked, selfDisabled: !!p.disabled, userDisabled: !!(user && user.disabled),
      disabledAt: p.disabled_at || 0,   // when THIS peer was blocked (for "Peer was blocked on <date>")
      expired: expired, selfExpired: selfExpired, userExpired: userExpired, expiring: expiring,
      expiry: effExpiry,          // the binding expiry date (epoch s; peer's own, else the subscription's) — for "until <date>"
      ownExpiry: peerExp,         // the peer's OWN expiry date (0 if it only inherits the subscription's) — for the edit field + peer status
    };
  });

  // roll peers up to their user
  const byUser = {};
  peers.forEach(pr => { if (pr.user_id != null) (byUser[pr.user_id] = byUser[pr.user_id] || []).push(pr); });
  const userList = Object.keys(users).map(function (uid) {
    const u = users[uid] || {};
    const mine = byUser[uid] || [];
    let status = "empty", online = false;
    mine.forEach(pr => {
      if (pr.online) online = true;
      if (status === "empty" || (RANK[pr.status] || 0) > (RANK[status] || 0)) status = pr.status;
    });
    // The user's own access lifecycle overwrites ONLY a neutral rollup — "ready" (peers configured, none connected)
    // or "empty" (no peers). A meaningful rollup (online / dangling / …) stands, the same rule as per-peer.
    const uExp = +u.expiry || 0, nowSecU = now / 1000, warnSU = (cfg.expiryWarnDays != null ? cfg.expiryWarnDays : 3) * 86400;
    const uExpired = !u.disabled && ((uExp > 0 && nowSecU >= uExp) || (!!cfg.vol && cfg.vol[uid] === "cut"));
    const uExpiring = !u.disabled && !uExpired && uExp > 0 && nowSecU >= (uExp - warnSU);
    if (status === "ready" || status === "empty") {
      if (u.disabled) status = "disabled";
      else if (uExpired) status = "expired";
      else if (uExpiring) status = "expiring";
    }
    return {
      id: uid, name: u.name || "", tag: u.tag || "", note: u.note || "", vk_link: u.vk_link || "",
      vk_links: Array.isArray(u.vk_links) ? u.vk_links : (u.vk_link ? [u.vk_link] : []),   // full ordered set (primary first) — the VK-links manager reads all of these
      vk_pool: u.vk_pool || {},   // pool-id → URL for the links that came from the shared pool, so Manage can mark them apart from personal ones
      limits: u.limits || null,   // the user's own speed limit (§3.4) — a group's is read from Store.groups()
      volume: u.volume || null,   // …and volume limit (§3.5)

      created_at: u.created_at || null, modified_at: u.modified_at || null,
      peerIds: mine.map(pr => pr.id),
      peerCount: mine.length, onlineCount: mine.filter(pr => pr.online).length,
      status: status, online: online, disabled: !!u.disabled,
      disabledAt: u.disabled_at || 0,   // when the subscription was blocked (for "Subscription was blocked on <date>")
      expired: uExpired, expiring: uExpiring, expiry: uExp,
    };
  });

  // peers on a node that the roster doesn't own — adoptable
  const retiring = cfg.retiring || null;   // pubkeys the panel is actively dropping (e.g. a rotated key
  const systemIfaces = cfg.systemIfaces || null;   // node|iface mesh-link interfaces (swg_*): their peers are
  const orphans = [];                       // managed via nodes.json links, not the roster — never orphans
  for (const key of Object.keys(observed)) {
    if (managed[key]) continue;
    const parts = key.split("|");
    if (nodeStatus[parts[0]] !== "live") continue;
    if (systemIfaces && systemIfaces.has(parts[0] + "|" + parts[1])) continue;
    if (retiring && retiring.has(parts[2])) continue;
    orphans.push(Object.assign({ node: parts[0], iface: parts[1], pubkey: parts[2], status: "orphan" }, observed[key]));
  }

  return { nodeStatus: nodeStatus, peers: peers, users: userList, orphans: orphans };
}

export { reconcile, DEFAULTS, targetSeenAge };
