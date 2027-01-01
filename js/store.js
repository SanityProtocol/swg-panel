/* store.js — the data spine: the API client, the Store, and the reactive bus.
 *
 * LAYER 1 (see docs/APP-JS-SPLIT-PLAN.md). Imports util + theme and NOTHING above itself: every screen
 * imports the Store, so if the Store imported a screen the graph would cycle.
 *
 * `hooks` is how it stays that way. Store.apply() has to trigger six pieces of work that live in higher
 * layers — repaint the theme, accumulate the dashboard's trend series, raise the service-issue modal,
 * finish a ghost rekey, and consult the encryption vault. Rather than importing upward, each is a NAMED
 * slot the owning module fills in. Named rather than a generic list because they fire at three different
 * points of apply() and the ORDER is load-bearing.
 *
 * Every slot is scaffolding with a known end: when the module that owns a callback is extracted, its
 * assignment moves there, and the slot can go away once nothing above the Store needs to be called back.
 *
 * A 401 is the same shape of problem — the fetch layer must not import the login screen — so the handler
 * is injected too. The default THROWS, matching require401's contract, so an unwired build fails loudly
 * rather than treating an expired session as an empty response.
 */

import { url, clock, panelNow, esc, workWord } from "./util.js";
import { T, lang } from "./i18n.js";
import { pickThemed, NODE_COLOR_DEFAULT } from "./theme.js";
import { reconcile } from "../reconcile.js";
import { useState, useEffect } from "preact/hooks";

export const hooks = {
  themeColors: null,      // applyThemeColors  — re-inject the accent + per-kind colours
  forkColors: null,       // applyForkColors   — turn-fork tints
  dashTick: null,         // recordDashTick    — dashboard live trend series
  alertServices: null,    // maybeAlertServices— critical panel-service modal
  rekeyGhosts: null,      // maybeRekeyGhosts  — phase 2 of a ghost recreate
  vaultKeyCached: null,   // subSKCached       — is the encryption vault unlocked this session?
  vaultAutoHeal: null,    // subAutoHeal       — re-issue blobs after an unlock
  ifaceKeyAutoRestore: null,  // ifaceKeyAutoRestore — put a migrated interface's escrowed key back (T-22)
  escrowAutoVerify: null,     // escrowAutoVerify — prove an unstamped escrow blob opens, which only the browser can
};

let _on401 = () => { throw new Error("unauthorized"); };   // i18n-keys: a control-flow sentinel, never displayed
export const setUnauthorizedHandler = fn => { _on401 = fn; };

// ───────────────────────── api ─────────────────────────
// Every request has a ceiling so a wedged/overloaded panel rejects instead of hanging a modal open forever (a save
// modal used to await a dead request with no exit). 90s is generous — a save's HTTP round-trip returns once state is
// written; the node reconcile that "takes a minute" happens asynchronously on the node, not in this request.
export const REQ_TIMEOUT = 90000;
/* Every request carries the UI language. The panel does not translate anything itself — but a few answers
   are fetched from OUTSIDE it (the changelog lives in the repo, in one file per language), and the server
   is the one holding the outbound connection. One header here beats a query parameter on each endpoint:
   it applies to calls that already exist, and it cannot be forgotten by the next endpoint someone adds. */
async function _fetch(u, opts, ms) {
  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), ms || REQ_TIMEOUT);   // `ms`: the one call that legitimately outlasts it (docker-confirm)
  const o = { ...(opts || {}), signal: ac.signal, headers: { ...((opts || {}).headers || {}), "X-SWG-Lang": lang() } };
  try { return await fetch(u, o); }
  catch (e) { if (e && e.name === "AbortError") throw new Error(T("the panel didn't respond in time"));
    // no HTTP answer at all: fetch throws a TypeError with the browser's own words («NetworkError when attempting to fetch resource.»)
    if (e && e.name === "TypeError") throw new Error(T("No connection to the panel. Check the network and try again."));
    throw e; }
  finally { clearTimeout(t); }
}
// A range key as a query: a named range, or a custom window's key "custom:YYYYMMDD-YYYYMMDD" (views.js dashKey) → its
// panel days. The ranged endpoints answer a custom window with the axis they used (`axis`), which the Overview reads.
// The custom-key grammar lives HERE, the lowest module, once: views.js re-exports it.
export const isCustomKey = k => typeof k === "string" && /^custom:\d{8}-\d{8}$/.test(k);
const _iso = d => d.slice(0, 4) + "-" + d.slice(4, 6) + "-" + d.slice(6, 8);
export function customKeyWindow(k) { const [f, t] = k.slice(7).split("-"); return { range: "custom", from: _iso(f), to: _iso(t) }; }
export function rangeQ(k) {
  if (!isCustomKey(k)) return "range=" + encodeURIComponent(k);
  const w = customKeyWindow(k);
  return "range=custom&from=" + w.from + "&to=" + w.to;
}
export const api = {
  async get(p) { const r = await _fetch(url(p)); if (r.status === 401) return _on401(); return r.json(); },
  async post(p, b, ms) { const r = await _fetch(url(p), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b || {}) }, ms); if (r.status === 401 && !/\/api\/login$/.test(p)) return _on401(); return r.json(); },
  login(b) { return this.post("/api/login", b); },
  logout() { return this.post("/api/logout", {}); },
  state() { return this.get("/api/state"); },
  roster(rev) { return this.get("/api/roster?rev=" + encodeURIComponent(rev)); },   // the roster of the revision /api/state named
  events(limit) { return this.get("/api/events?limit=" + (limit || 15)); },
  eventDelete(eid) { return this.post("/api/events/delete", { eid }); },
  eventsClear() { return this.post("/api/events/clear", {}); },
  nodeHistory(node, range) { return this.get("/api/node-history?node=" + encodeURIComponent(node) + "&" + rangeQ(range)); },
  meshHistory(range) { return this.get("/api/mesh-history?" + rangeQ(range)); },
  categoryHistory(range) { return this.get("/api/category-history?" + rangeQ(range)); },
  turnHistory(range) { return this.get("/api/turn-history?" + rangeQ(range)); },
  exitHistory(range) { return this.get("/api/exit-history?" + rangeQ(range)); },
  blockStats(range) { return this.get("/api/block-stats?" + rangeQ(range)); },
  // DISTINCT peers/users seen online over a range — set-union of per-bucket presence bitmaps, never a mean
  // and never a traffic proxy (so an idle-but-connected peer counts). One call feeds the bars, the node
  // cards and the doughnuts' "online" figure, so they can no longer disagree.
  presence(range, blocks, step, nodes) {
    return this.get("/api/presence?" + rangeQ(range) + "&blocks=" + blocks + "&step=" + step
      + (nodes && nodes.length ? "&nodes=" + encodeURIComponent(nodes.join(",")) : ""));
  },
  ifaceSeries(node, iface, range) { return this.get("/api/iface-series?node=" + encodeURIComponent(node) + "&iface=" + encodeURIComponent(iface) + "&range=" + encodeURIComponent(range)); },
  turnSeries(node, fork, range) { return this.get("/api/turn-series?node=" + encodeURIComponent(node) + "&fork=" + encodeURIComponent(fork) + "&range=" + encodeURIComponent(range)); },
  meshSeries(node, peer, range) { return this.get("/api/mesh-series?node=" + encodeURIComponent(node) + "&peer=" + encodeURIComponent(peer) + "&range=" + encodeURIComponent(range)); },
  turnIps() { return this.get("/api/turn-ips"); },
  turnIpsFlush(body) { return this.post("/api/turn-ips/flush", body || {}); },   // {node?, ip?, service?}: ip → delete one; service → this proxy's offline; else node/fleet inactive (keep online)
  catalog(search, page) { return this.get("/api/catalog?search=" + encodeURIComponent(search || "") + "&page=" + (page || 0)); },
  catalogIndex() { return this.get("/api/catalog/index"); },
  catalogRefresh() { return this.post("/api/catalog/refresh", {}); },
  blockCatalog() { return this.get("/api/block-catalog"); },                       // block-list categories + providers + pickable lists (Routing & Blocking → Blocking tab)
  blockCatalogSave(body) { return this.post("/api/block-catalog/save", body || {}); },   // staged commit: category deltas + provider toggles
  // `retry` clears the panel's failure cooldown for this list — the operator pressing "not ready" is the one
  // signal that should reach upstream sooner than the cooldown would allow.
  listInfo(cat, retry) { return this.get("/api/list-info?cat=" + encodeURIComponent(cat) + (retry ? "&retry=1" : "")); },
  geoUpdate() { return this.post("/api/geo/update", {}); },
  geoProviderRetry(provider) { return this.post("/api/geo/provider-retry", { provider }); },
  // Cancel also turns the provider off, server-side: a cancelled download was started by enabling it, so
  // leaving it enabled would have the next settings save start the same fetch again.
  geoProviderCancel(provider) { return this.post("/api/geo/provider-cancel", { provider }); },
  nextIp(nodes, iface) { return this.get("/api/next-ip?nodes=" + encodeURIComponent(nodes.join(",")) + "&iface=" + encodeURIComponent(iface)); },
  config(pubkey, node, iface) { return this.get("/api/config?pubkey=" + encodeURIComponent(pubkey) + "&node=" + encodeURIComponent(node) + "&iface=" + encodeURIComponent(iface)); },
  account() { return this.get("/api/account"); },
  accountSave(b) { return this.post("/api/account", b); },
  twofaSetup() { return this.post("/api/account/2fa/setup", {}); },
  twofaEnable(code) { return this.post("/api/account/2fa/enable", { code }); },
  twofaDisable(b) { return this.post("/api/account/2fa/disable", b); },
  nodes() { return this.get("/api/nodes"); },
  nodeCreate(b) { return this.post("/api/nodes/create", b); },
  // `only` (a Set): send just these fields and the id — a failover node's own (screen-settings FO_NODE_OWN)
  nodeUpdate(b, only) { return this.post("/api/nodes/update", only ? Object.fromEntries(Object.entries(b).filter(([k]) => k === "id" || only.has(k))) : b); },
  nodeArrivedClear(b) { return this.post("/api/nodes/arrived/clear", b); },   // dismiss the "arrived here" note
  turnReclaim(b) { return this.post("/api/turn/reclaim", b); },   // a wdtt/csqtt server the node holds and no panel claims
  escrowVerified(b) { return this.post("/api/iface/escrow/verified", b); },   // the browser opened the blob: it is for THIS vault
  resolveHost(h) { return this.get("/api/resolve?host=" + encodeURIComponent(h)); },   // does this name land on this node?
  // is this device an exit on that node, and may it be one? (tri-state `known` + a role verdict — §11.3)
  exitCheck(node, dev, iface) { return this.get("/api/exit/check?node=" + encodeURIComponent(node)
    + "&dev=" + encodeURIComponent(dev) + (iface ? "&iface=" + encodeURIComponent(iface) : "")); },
  // decision 8: relay a vault-escrowed exit key back to its node, re-sealed by the BROWSER to the node's
  // transport key — the panel never sees plaintext, which is the property that makes the escrow worth having.
  exitRestore(node, id, key_blob, pub) { return this.post("/api/exit/restore", { node, id, key_blob, pub }); },
  exitEscrowForget(node, id) { return this.post("/api/exit/escrow/forget", { node, id }); },
  connectionUpdate(b) { return this.post("/api/connection/update", b); },
  panelSettings(b) { return this.post("/api/panel/settings", b); },
  exitGroup(b) { return this.post("/api/exit-groups", b); },   // {group} saves one exit group, {delete: id} removes it
  vkPool(pool, rev) { return this.post("/api/vk-pool", { pool, rev, pool_v: 2 }); },   // pool_v: built from GET /api/vk-pool, not the poll (a pre-S12b tab is refused)     // save the whole shared VK pool (cascades to holders server-side; rev guards a stale overwrite)
  vkPoolPerUser(n) { return this.post("/api/vk-pool/per-user", { n }); },   // how many pool links a NEW user gets
  callMake(b) { return this.post("/api/calls/make", b); },   // a new link: VK Teams' comes with the answer, a Dion room with a later poll (js/call-make.js)
  vkPoolGet() { return this.get("/api/vk-pool"); },                        // the pool itself + the check's answers (the poll carries only its rev and a live count)
  vkPoolResults() { return this.get("/api/vk-pool/results"); },            // the check's answers alone, while a run is going
  vkCheck(id) { return this.post("/api/vk-pool/check", id ? { id } : {}); },   // check one link (VK Teams or Dion, dead included), or start "Check all"
  vkCheckAuto(on) { return this.post("/api/vk-pool/check-auto", { on }); },    // the every-6-hours switch
  userVkPoolAdd(id) { return this.post("/api/user/vk-pool-add", { id }); },  // give this user one more link from the pool
  subVault() { return this.get("/api/sub/vault"); },
  subVaultSet(b) { return this.post("/api/sub/vault", b); },
  subReset() { return this.post("/api/sub/reset", {}); },
  subUsers() { return this.get("/api/sub/users"); },
  subUserEnable(b) { return this.post("/api/sub/user/enable", b); },
  subUserRotate(b) { return this.post("/api/sub/user/rotate", b); },
  subUserDisable(b) { return this.post("/api/sub/user/disable", b); },
  subBlob(b) { return this.post("/api/sub/blob", b); },
  subBlobGet(pid) { return this.get("/api/sub/blob?peer_id=" + encodeURIComponent(pid)); },   // read one peer's ciphertext for in-browser Show-QR decrypt
  subExitBlob(b) { return this.post("/api/sub/exitblob", b); },   // keep a dial-in exit's router key (ciphertext)
  subExitBlobGet(node, exit) { return this.get("/api/sub/exitblob?node=" + encodeURIComponent(node) + "&exit=" + encodeURIComponent(exit)); },
  subSettle(b) { return this.post("/api/sub/escrow/settle", b); },   // take over one arrived key (docs/TRANSFER-KEYS-PLAN.md)
  subEscrow(b) { return this.post("/api/sub/escrow", b); },   // ensure a user holds an encryption unlock-key (encrypted config storage, no subscription)
  purgePlaintext(b) { return this.post("/api/config/purge-plaintext", b || {}); },   // migration: delete legacy plaintext where a blob exists
  plaintextPeers() { return this.get("/api/config/plaintext-peers"); },   // migration: exactly which peers still hold plaintext (+ orphan count)
  refreshGeo() { return this.post("/api/panel/refresh-geo", {}); },
  // external integration API (Settings → Integrations): read-only tokens + webhooks
  apiTokenCreate(label) { return this.post("/api/integrations/token", { label }); },
  apiTokenRevoke(id) { return this.post("/api/integrations/token/revoke", { id }); },
  appCode() { return this.post("/api/integrations/app-code", {}); },            // a one-time code that pairs the CSQTT app: built by the panel, stored nowhere
  appRevoke(id) { return this.post("/api/integrations/app/revoke", { id }); },   // a paired app's off switch — what it made stays
  controlAccess(act, b) { return this.post("/api/integrations/access/" + act, b); },   // the control API's accesses: save | renew | revoke | switch
  apiWebhookSave(b) { return this.post("/api/integrations/webhook", b); },
  apiWebhookDelete(id) { return this.post("/api/integrations/webhook/delete", { id }); },
  apiWebhookTest(id) { return this.post("/api/integrations/webhook/test", { id }); },
  routingReset(b) { return this.post("/api/node/routing-reset", b); },   // per-node: wipe + rebuild + re-pull all smart-routing state
  awgLoad(b) { return this.post("/api/node/awg-load", b); },   // "Load now": swap in the AmneziaWG module an update installed
  asnCount(n) { return this.get("/api/asn?n=" + encodeURIComponent(n)); },   // resolve an ASN → prefix count (live editor feedback)
  nodeRotate(b) { return this.post("/api/nodes/rotate", b); },
  // Restore / migrate: arms the rebuild (baseline, interface restores, turn capture, mesh re-provision)
  // and rotates the token, which is BOTH the handle for the new box and the lockout of the old one.
  // NOT nodeRotate — that rotates a token and nothing else. See the plan's §3.1.
  nodeRebuild(b) { return this.post("/api/nodes/rebuild", b); },
  // T-11: the SAME analysis, read-only and before the token rotates. It writes nothing, so the confirm
  // sheets can show what a rebuild would do while the operator can still decide not to.
  nodeRebuildPreflight(nid) { return this.get("/api/nodes/rebuild/preflight?node=" + encodeURIComponent(nid)); },
  // Failover nodes (docs/FAILOVER-PLAN.md §4.1, §4.6, §4.8): the preview, set-up, re-sync and detach
  failoverPreflight(nid) { return this.get("/api/nodes/failover/preflight?node=" + encodeURIComponent(nid)); },
  failoverCreate(b) { return this.post("/api/nodes/failover", b); },
  failoverResync(b) { return this.post("/api/nodes/failover/resync", b); },
  failoverDetach(b) { return this.post("/api/nodes/failover/detach", b); },
  nodeRebuildRollback(b) { return this.post("/api/nodes/rebuild/rollback", b); },   // {discard:true} = forget the old box instead
  nodeRemesh(b) { return this.post("/api/nodes/remesh", b); },   // rebuild THIS node's mesh links on demand
  // T-10 — Transfer to ANOTHER panel. One endpoint in two modes so the preview and the act cannot answer
  // different questions: the pre-flight parses the paste, reaches the target and reports what would move;
  // the commit does the same and then pushes. Neither touches the box.
  nodeTransferPreflight(b) { return this.post("/api/nodes/transfer/preflight", b); },
  nodeTransfer(b) { return this.post("/api/nodes/transfer", b); },
  // "is it Reporting on the target panel yet" — asked OF the target, not inferred from our silence.
  nodeTransferStatus(nid) { return this.get("/api/nodes/transfer/status?node=" + encodeURIComponent(nid)); },
  nodeTransferCancel(b) { return this.post("/api/nodes/transfer/cancel", b); },   // withdraw the candidate; the node never left
  nodeFlagRemove(b) { return this.post("/api/nodes/flag-remove", b); },
  nodeUnflagRemove(b) { return this.post("/api/nodes/unflag-remove", b); },
  nodeDelete(b) { return this.post("/api/nodes/delete", b); },
  saveOrder(b) { return this.post("/api/order", b); },   // drag-to-reorder: {kind:"node"|"iface"|"turn", node?, order:[ids]}
  // users
  userCreate(b) { return this.post("/api/users/create", b); },
  userUpdate(b) { return this.post("/api/users/update", b); },
  userDelete(b) { return this.post("/api/users/delete", b); },
  // user groups (docs/GROUPS-PLAN.md) — membership travels as a delta: {id, name?, add?: [uid], remove?: [uid]}
  groupCreate(b) { return this.post("/api/groups/create", b); },
  groupUpdate(b) { return this.post("/api/groups/update", b); },
  groupDelete(b) { return this.post("/api/groups/delete", b); },
  // messages to the users of csqtt servers (docs/MESSAGES-PLAN.md §2.2) — an update sends only what changed
  messageCreate(b) { return this.post("/api/messages/create", b); },   // {text, who: "all" | {servers, groups, users, peers}, days}
  messageUpdate(b) { return this.post("/api/messages/update", b); },   // {id, text?, who?, days?}
  messageDelete(b) { return this.post("/api/messages/delete", b); },
  userBlock(b) { return this.post("/api/user/block", b); },       // revoke WG + suspend the subscription URL
  userUnblock(b) { return this.post("/api/user/unblock", b); },   // restore both
  // peers
  peerCreate(b) { return this.post("/api/peers/create", b); },
  peerUpdate(b) { return this.post("/api/peers/update", b); },
  peerNetworks(b) { return this.post("/api/peers/networks", b); },   // {peer_id, routes?} — routes = a draft, judged and reported, never saved
  routingWho(b) { return this.post("/api/routing/who", b); },   // {node, iface, rows:[who]} — what each per-person selection covers there
  userNetworks(b) { return this.post("/api/users/networks", b); },   // {user_id} — what that user's devices can reach; on demand, never per poll
  peerForwards(b) { return this.post("/api/peers/forwards", b); },   // {peer_id} — its open ports and how each stands, asked while a window shows them
  peerNetworkProbe(b) { return this.post("/api/peers/networks/probe", b); },   // {peer_id, node, addr, port?} arms one reachability test from that node · {peer_id, id} reads it · {peer_id} lists this peer's
  exitTest(b) { return this.post("/api/exit/test", b); },   // {node, exit_id?, socks_text, socks_pass} tests a SOCKS5 proxy from that node · {node, id} reads it
  peerUpdateTarget(b) { return this.post("/api/peers/update-target", b); },
  peerTargets(b) { return this.post("/api/peers/targets", b); },   // Peer targets' Deploy: adds, address edits and removals, all or none
  peerSetRole(b) { return this.post("/api/peers/set-role", b); },   // role: "primary" | "backup" | "" (clear)
  peerDelete(b) { return this.post("/api/peers/delete", b); },
  peerUnassign(b) { return this.post("/api/peers/unassign", b); },
  peerRekey(b) { return this.post("/api/peers/rekey", b); },
  peerBlock(b) { return this.post("/api/peers/block", b); },      // drop this peer from every node's desired set
  peerUnblock(b) { return this.post("/api/peers/unblock", b); },
  peerAdopt(b) { return this.post("/api/peers/adopt", b); },
  peerCorrect(b) { return this.post("/api/peers/correct", b); },   // broken: reassign an in-subnet IP
  ifaceUpdate(b) { return this.post("/api/iface/update", b); },
  ifaceOnboard(b) { return this.post("/api/iface/onboard", b); },
  ifaceIgnore(b) { return this.post("/api/iface/ignore", b); },       // dismiss an adoption candidate
  ifaceUnignore(b) { return this.post("/api/iface/unignore", b); },   // bring an ignored candidate back
  ifaceCreate(b) { return this.post("/api/iface/create", b); },
  ifaceCancel(b) { return this.post("/api/iface/cancel", b); },
  ifaceDelete(b) { return this.post("/api/iface/delete", b); },
  ifaceRestart(b) { return this.post("/api/iface/restart", b); },   // bounce the iface service on the node
  ifaceStop(b) { return this.post("/api/iface/stop", b); },         // stop (down + disable) the iface
  ifaceStart(b) { return this.post("/api/iface/start", b); },       // start (up + enable) the iface
  ifaceAdopt(b) { return this.post("/api/iface/adopt", b); },     // drift: pull the node's server-edited value
  ifaceRestore(b) { return this.post("/api/iface/restore", b); }, // drift: re-assert the panel's value
  ifaceRecreate(b) { return this.post("/api/iface/recreate", b); }, // restore a MISSING iface with its original identity
  turnManage(b) { return this.post("/api/turn/manage", b); },     // edit listen/connect (+ wrap key)
  turnTitle(b) { return this.post("/api/turn/title", b); },       // set the display title only — no restart/bounce
  turnRotate(b) { return this.post("/api/turn/rotate", b); },     // regenerate the wrap key
  turnDelete(b) { return this.post("/api/turn/delete", b); },         // stop + remove the service
  turnRestart(b) { return this.post("/api/turn/restart", b); },       // restart the service
  turnStop(b) { return this.post("/api/turn/stop", b); },             // stop the service (kept down, survives reconcile)
  turnStart(b) { return this.post("/api/turn/start", b); },           // start a stopped service
  turnReinstall(b) { return this.post("/api/turn/reinstall", b); },   // re-download the binary (fix a failed install / update) + (re)start
  turnInstall(b) { return this.post("/api/turn/install", b); },       // install a new turn-proxy (download + unit)
  turnOnboard(b) { return this.post("/api/turn/onboard", b); },       // adopt a host .service by path
  turnCancel(b) { return this.post("/api/turn/cancel", b); },
  turnCheckUpdates(b) { return this.post("/api/turn/check-updates", b); },   // resolve each fork's latest release tag
  wdttSet(b) { return this.post("/api/wdtt/set", b); },                      // create/update a WDTT instance on a node (declarative)
  wdttDelete(b) { return this.post("/api/wdtt/delete", b); },                // remove a WDTT instance
  wdttAdopt(b) { return this.post("/api/wdtt/adopt", b); },                  // adopt a FOREIGN WDTT server (seeded create: reuses its identity + passwords)
  wdttPeerCreate(b) { return this.post("/api/wdtt-peer/create", b); },       // keyless WDTT peer (mints the WRAP password). UNUSED by the SPA since a peer may hold any mix of kinds — peerCreate takes a keyless target set and mints the password itself. The endpoint stays for API consumers.
  wdttPeerRotate(b) { return this.post("/api/wdtt-peer/rotate", b); },       // rotate a WDTT peer's password (revoke the old link)
  wdttRestore(b) { return this.post("/api/wdtt/restore", b); },              // restore a WDTT server's vaulted identity (owner pw + keypair)
  wdttRecreateFresh(b) { return this.post("/api/wdtt/recreate-fresh", b); }, // abandon the vaulted identity → mint a fresh key (users re-import)
  wdttVersions(q) { return this.get("/api/wdtt/versions?node=" + encodeURIComponent(q.node || "") + "&iface=" + encodeURIComponent(q.iface || "") + "&fork=" + encodeURIComponent(q.fork || "")); },   // our published builds (rollback targets) + any hold
  wdttVersion(b) { return this.post("/api/wdtt/version", b); },              // roll a WDTT instance to a build (ver) or release the hold (ver="")
  csqttVersions(q) { return this.get("/api/csqtt/versions?node=" + encodeURIComponent(q.node || "") + (q.iface ? "&iface=" + encodeURIComponent(q.iface) : "")); },   // our published csqtt builds (rollback targets) + any hold — per (node, version): the iface names the version, none = 2.1
  csqttVersion(b) { return this.post("/api/csqtt/version", b); },            // roll a node's csqtt to a build (ver) or release the hold (ver="")
  mrttUpdate() { return this.post("/api/mrtt/update", {}); },               // MRTT: upstream's newest becomes the panel's version — every MRTT server not held follows (1.8.12 item 33)
  csqttSet(b) { return this.post("/api/csqtt/set", b); },                    // create/update a csqtt instance on a node (declarative)
  csqttDnsCheck(b) { return this.post("/api/csqtt/dns-check", b); },          // its calls through DNS: the node looks once
  mrttCalls(b) { return this.post("/api/mrtt/calls", b); },                    // MRTT calls from the server: a node's setup
  mrttCallsAccount(b) { return this.post("/api/mrtt/calls/account", b); },     // …its VK account (relayed once, kept nowhere)
  mrttCallsDevice(b) { return this.post("/api/mrtt/calls/device", b); },       // …and one device's own answer
  csqttAccount(b) { return this.post("/api/csqtt/account", b); },            // card calls: give a csqtt 2.6 server its VK / Dion sign-in (relayed once, kept nowhere)
  containerAdopt(b) { return this.post("/api/container/adopt", b); },   // take a wg/awg server over from another container (Amnezia)
  csqttAdopt(b) { return this.post("/api/csqtt/adopt", b); },                // adopt a FOREIGN csqtt server (its users come across)
  csqttDelete(b) { return this.post("/api/csqtt/delete", b); },              // remove a csqtt instance
  csqttPeerCreate(b) { return this.post("/api/csqtt-peer/create", b); },     // keyless csqtt peer (mints the access password). UNUSED by the SPA — see wdttPeerCreate above.
  csqttPeerUnbind(b) { return this.post("/api/csqtt-peer/unbind", b); },     // free one bound device's place on one server (csqtt 2.6.1)
  csqttPeerRotate(b) { return this.post("/api/csqtt-peer/rotate", b); },     // rotate a csqtt peer's password (revoke the old link)
  rosterCheck() { return this.get("/api/turn/roster-check"); },              // client-app schema drift vs upstream GitHub (P1 ack-only clients)
  rosterAck(client) { return this.post("/api/turn/roster-ack", { client }); },   // acknowledge a client's current upstream as the baseline
  p4Report(refresh) { return this.get("/api/turn/p4/report" + (refresh ? "?refresh=1" : "")); },  // P4a versioned per-field roster (parseable forks)
  p4Adopt(client, body) { return this.post("/api/turn/p4/adopt", { client, ...(body || {}) }); },   // adopt {add,remove,vadd,vrem}
  p4SetVersion(client, index) { return this.post("/api/turn/p4/setversion", { client, index }); },     // rollback to an observed version (index=null → latest)
  turnVersions(q) { return this.get("/api/turn/versions?owner=" + encodeURIComponent(q.owner || "") + "&node=" + encodeURIComponent(q.node || "") + "&service=" + encodeURIComponent(q.service || "") + "&fork=" + encodeURIComponent(q.fork || "")); },   // mirrored (rollback-able) versions + any per-(node,fork) hold
  changelog(want) { return this.get("/api/changelog" + (want ? "?want=" + encodeURIComponent(want) : "")); },   // full panel changelog (newest-first) for the version info bubble
  nodeSelfUpdate(b) { return this.post("/api/node/update", b); },   // flag a node to self-update (≠ nodeUpdate, which renames)
  hostUpdate() { return this.post("/api/host/update", {}); },
  checkUpdate() { return this.post("/api/update/check", {}); },
  procClearNode(node) { return this.post("/api/node/proc-clear", { node }); },   // dismiss a stuck/failed re-install/convert/update tag
  procClearHost() { return this.post("/api/host/proc-clear", {}); },
};

// ───────────────────────── store + reactive bus ─────────────────────────
export const bus = { subs: new Set(), emit() { this.subs.forEach(f => { try { f(); } catch (e) { console.error(e); } }); }, sub(f) { this.subs.add(f); return () => this.subs.delete(f); } };
export function useStore() { const [, set] = useState(0); useEffect(() => bus.sub(() => set(x => x + 1)), []); }

const _idMaps = { peers: [null, null], users: [null, null] };   // kind → [the array it was built from, Map id → item]
function _byId(store, kind) {
  const arr = (store.recon && store.recon[kind]) || [], c = _idMaps[kind];
  if (c[0] !== arr) {
    const m = new Map();
    for (const x of arr) if (x && !m.has(x.id)) m.set(x.id, x);
    c[0] = arr; c[1] = m;
  }
  return c[1];
}
export const Store = {
  fleet: [], storeConfigs: false, env: {}, versions: {},
  roster: { version: 1, users: {}, peers: {} }, stats: {}, nodes: [], describe: {}, events: [],
  recon: { peers: [], users: [], orphans: [], nodeStatus: {} },
  sessionConfigs: {},        // pubkey -> { "node|iface" -> confText }   (built at creation, in-memory)
  configEpoch: 0,            // bumps when a config is re-issued, so QR cards re-read it
  recentlyCreated: {},       // id -> ts (row flash)
  rotating: {},              // peer id -> ts — key rotation in flight; grid shows "rotating" until the new key is live
  ifaceOp: {},               // "node|iface" -> { verb:start|restart, phase:busy|ok|fail, started, until, err }
  ifaceNew: {},              // "node|iface" -> { type } — optimistic "creating/onboarding" card shown the instant Create is clicked (until the server's own pending/meta picks it up)
  ctrAdopt: {},              // "node|container:iface" -> { at } — optimistic "taking over" the instant it is
                             // confirmed, until /api/state carries the node's adopt_container back (or it ages out)
  ifaceGone: {},             // "node|iface" -> { at } — ifaceNew's mirror image: optimistic "deleting" card shown the instant Delete is confirmed (until the node stops reporting the interface)
  ghostRekey: {},            // "node|iface" -> { peers:[id], at } — a ghost recreate staged its peers; maybeRekeyGhosts() rekeys them once the fresh interface reports its new key (phase 2)
  turnNew: {},               // "node|service" -> { listen, connect, ... } — optimistic "installing" turn card (full entered data), shown until the node reports the real proxy
  pending: {},               // opId -> { apply(store), done }  — optimistic overlay (Model B)
  rowErrors: {},             // entityKey -> { msg, at }        — explained failure, shown on the row
  async init() {
    await this.poll();
    // Poll every 5s, but SKIP while the tab is HIDDEN — a background tab needs no live data, and each poll
    // makes the (often 1-CPU) panel rebuild the /api/state bundle. Resume with an immediate poll the moment
    // the operator returns, so they never look at stale numbers.
    setInterval(() => { if (document.visibilityState === "hidden") return;
      if (++this.missed > 3) bus.emit();                // nothing answers here: a tab whose panel moved says where to (app.js AddrDead)
      this.poll().catch(() => {}); }, 5000);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") this.poll().catch(() => {}); });
  },
  // /api/state bundles nodes (incl. health_history) + per-node interface meta + raw snapshots, and NAMES the roster's
  // revision; the roster itself comes from /api/roster only when that moves (SCALE-PLAN K4: it was 6 of the 12.9 MB every
  // poll moved and parsed at 10,000 users, and it changes only on a save). Status is still derived in the browser via
  // reconcile.js.
  _server: { roster: { version: 1, users: {}, peers: {} }, nodes: [] },   // pristine, last fetched
  _rosterRev: null,                                                        // the revision _server.roster is
  missed: 0,                                                               // polls in a row that brought nothing
  _pollSeq: 0, _pollApplied: 0,                                            // polls started / the last one applied
  async poll() {
    const seq = ++this._pollSeq;
    const [s, ev] = await Promise.all([api.state(), api.events().catch(() => null)]);
    const d = (s && s.data) || {};
    // Fetched BEFORE apply(): a mutation's own poll must see its record before apply() drops the done patch. A failed
    // fetch fails the poll, as a failed /api/state does — nothing applied, the last roster kept (its identity too: K3's
    // memos key on it) and its revision unrecorded, so the next poll asks again. An unchanged revision keeps the SAME
    // object; a state without one (an error reply) keeps the held roster. Polls overlap (the interval's, a mutation's, a
    // tab coming back): each waits only on its own requests — never on another poll's fetch, which may have stalled
    // (scale-k4 F14) — and a poll that lands after a LATER-started poll was applied applies nothing: its state and roster
    // are an older pair, and a newer pair is already on screen (F3 F9 F10). Only a good state takes its place in that
    // order, so an error reply never drops an earlier poll that brings a good one (F15).
    let roster = null, rev = null;
    if (typeof d.roster_rev === "string" && d.roster_rev !== this._rosterRev) {
      const r = await api.roster(d.roster_rev);
      if (!r || !r.ok || typeof r.rev !== "string" || !r.data) throw new Error(T("request failed"));
      roster = r.data; rev = r.rev;
    }
    if (seq < this._pollApplied) return;
    if (s && s.ok) { this._pollApplied = seq; this.missed = 0; }
    if (roster) this._rosterRev = rev;
    this._server = { roster: roster || this._server.roster, nodes: d.nodes || [] };
    this.describe = d.describe || {};
    this.stats = d.snapshots || {};
    // How far ahead of the PANEL this browser's clock reads — every age the SPA measures or prints is read on the
    // panel's clock through it (util.js `clock`). `panel_now` is stamped while the (memoized, ≤ STATE_CACHE_TTL)
    // bundle is built, so the reading is that old by the time it arrives: the offset comes out BIGGER by the
    // bundle's age plus the round trip, panelNow() therefore reads a beat behind the panel's true now, and every
    // age comes out a beat SMALL. That is the safe direction here — a node is called live for a second or two
    // past its window, never greyed out early, which is the failure this whole change exists to prevent. Re-measured
    // every poll, so a corrected panel clock is picked up in one round. A panel too old to send it → 0 → the
    // behaviour before this existed. Not a number (a proxy's error page, a truncated body) → keep the last good
    // offset: a NaN here would silently poison every window and every "x ago" in the console.
    if (Number.isFinite(d.panel_now) && d.panel_now > 0) clock.skewMs = Date.now() - d.panel_now * 1000;
    trackInstance(d.instance, d.panel_now, d.nodes || []);
    // store_configs is now an enum: "encrypted" (blob at rest) | "off". storeConfigs stays a convenience bool
    // meaning "the panel keeps configs" (now encrypted). configsPlaintext = legacy plaintext files awaiting migration.
    this.storeMode = (d.store_configs === "off" || d.store_configs === false) ? "off" : "encrypted";
    // The placeholder a stored profile's PrivateKey line carries in the editor. Comes from the SERVER so the
    // two ends can never disagree about the exact string — it is what says "keep the key you already hold".
    this.exitKeyKeep = d.exit_key_keep || "";
    this.exitPskKeep = d.exit_psk_keep || "";   // the same sentinel trick for the peer's preshared key
    this.exitPassKeep = d.exit_pass_keep || "";   // …and for a SOCKS5 exit's password, which the browser never sees
    this.storeConfigs = this.storeMode !== "off";
    this.configsPlaintext = d.configs_plaintext || 0;
    this.panelSettings = d.panel_settings || this.panelSettings || {};
    this.subCert = d.sub_cert || {};              // subscription TLS health; {} behind a reverse proxy (admin's own)
    this.servicesHeld = d.panel_services === null;   // the panel's own box is being worked on: no reading, which is not "all well" (maybeAlertServices)
    this.hostReboot = d.host_reboot || null;      // the panel's own server waits for a restart, and no live node on it says so (ui.js RestartLine)
    this.panelServices = d.panel_services || {};   // THIS host's own swg units (active/enabled/present) → service-health needs-attention. {} on docker/older panels
    // Non-empty = the panel could not persist its session-signing secret, so every operator is signed
    // out on each restart. "" on a healthy panel and on older ones that do not report it.
    this.sessionEphemeral = d.session_ephemeral || "";
    this.datapath = d.datapath || {};              // THIS host's kernel datapath health (awg module loadable?) → healable "Fix" issue
    this.turnCatalog = d.turn_catalog || this.turnCatalog || null;   // single-source turn fork/client catalog (server-owned); turnForks() falls back to TURN_FORKS_FALLBACK when absent (mixed-version safe)
    this.turnHolds = d.turn_holds || this.turnHolds || {};   // {node: {fork: held_version}} → fork-row "held" flag
    this.csqttLineNames = d.csqtt_line_names || this.csqttLineNames || {};   // {"2.5": "2.6"}: a line named by its current build (csqtt-26)
    this.csqttLines = d.csqtt_lines || this.csqttLines || [];   // ["2.1", "2.5"] csqtt versions on offer (docs/CSQTT-LINES-PLAN.md) — one entry = no Version control (unless a server runs another)
    this.panelPublicUrl = d.panel_public_url || this.panelPublicUrl || "";   // CONFIRMED canonical address → flag a tab on an old panel address
    this.panelMigrateRevertable = !!d.panel_migrate_revertable;   // a still-gracing panel-controlled move → the ribbon offers an instant "cancel the move" (server auto-clears at grace end)
    this.accessCooldown = d.access_cooldown || { secs: 0, reason: "" };   // one-at-a-time: while a change verifies/graces, Access&TLS disables Save + shows the cooldown
    if (s && s.ok) {      // an address change that is not finished (its times on this browser's clock), and why the last one did not happen
      const c = d.access_pending, now = Date.now();
      this.accessPending = c ? { ...c, until: c.left ? now + c.left * 1000 : 0, armed: c.arm ? now + c.arm * 1000 : 0 } : null;
      this.accessLast = d.access_last || null;
      this.openPort = d.open_port || 0;      // the panel's own port open past the owner's proxy (Overview)
    }
    hooks.forkColors && hooks.forkColors();   // keep every .tf-<fork> tag/badge in sync with the picker override
    hooks.themeColors && hooks.themeColors();  // keep wg/awg/blocked/faulty colours + the --brand theme in sync with the pickers
    this.smartCaps = d.smart_caps || this.smartCaps || {};   // per-category {ip,host} → [IP]/[Host] grouping + kernel-mode greying
    this.catDomains = d.cat_domains || this.catDomains || {};   // curated domains per host category → hover tooltip
    this.catLabels = d.cat_labels || this.catLabels || {};   // custom_<hash> → custom-list title (for the destination bars)
    this.catalogProviders = d.catalog_providers || this.catalogProviders || [];   // Geo-data provider registry [{id,label,url,tiers,enabled,error}]
    this.catalogGen = d.catalog_gen || "";   // moves whenever the panel's catalog index changes → loadCatalogIndex refetches exactly then
    this.catSizes = d.cat_sizes || this.catSizes || {};   // {cat:{ip,host}} resolved-list record counts → list-size display
    this.env = d.env || this.env || {};
    this.versions = d.versions || this.versions;
    this.tls = d.tls || this.tls || {};   // cert expiry + renewal health → the Access & TLS card

    this.latestRemote = d.latest_remote; this.panelOutdated = !!d.panel_outdated;
    this.vol = d.vol || null;                          // volume limits at their end: {id: "cut" | "slow"}, absent when none
    this.panelUpdateRef = d.panel_update_ref || "";   // the host updater's branch when not main (swg-update's baked ref)
    this.turnUpdates = d.turn_updates || this.turnUpdates || [];   // [{fork,kind,node,installed,latest,ids}] — deployed turn-family servers behind their newest build, one row per (fork, node). Held forks are already excluded server-side.
    if (s && s.ok) { this.hostProc = d.host_proc || null; this.hostProcErr = d.host_proc_err || null; }   // only on a clean poll → the tag HOLDS through the panel's own re-install downtime
    if (ev && Array.isArray(ev.data)) this.events = ev.data;
    this.apply();
    // Silent auto-heal net: catch peers that ended up unpublished (created/assigned while locked, or in another
    // session) and publish them once the key is available. Gated on a cheap signature — the peer/user counts plus
    // lock state — so the extra /api/sub/users round-trip fires on a roster change or an unlock, not every idle poll.
    // …and a node that arrived by a transfer: its users' keys come with it, to take over, and a second node of the same users
    // adds no user or device to count (docs/TRANSFER-KEYS-PLAN.md). With config storage off there is nothing to take over for
    // — no stored configs, and no links (the panel refuses subscriptions without it); turning it on changes this signature.
    try {
      const arrived = (this.nodes || []).filter(n => n && n.transferred_from).map(n => n.id + "@" + (n.transferred_from.at || "")).join(",");
      const hk = ((hooks.vaultKeyCached && hooks.vaultKeyCached()) && this.storeMode === "encrypted")
        ? Object.keys(this.roster.peers || {}).length + ":" + Object.keys(this.roster.users || {}).length + "|" + arrived
        : "off";
      if (hk !== this._healKey) { this._healKey = hk; if (hk !== "off") hooks.vaultAutoHeal && hooks.vaultAutoHeal(); }
    } catch (_) {}
    // T-22: and the same net for a MIGRATED node's server keys. Its own signature — the set of interfaces
    // any node is holding for the vault — because that set changes on a migration, not on a roster edit,
    // and it must not be gated on `storeMode === "encrypted"`: the interface-key vault is a separate thing
    // and is commonly on when subscription encryption is not.
    try {
      const heldList = [];
      for (const n of (this.nodes || [])) {
        for (const i of (n.awaiting_key || [])) heldList.push(n.id + "|" + i);
        for (const w of (((this.stats[n.id] || {}).wdtt) || [])) if (w && w.await_restore && w.iface) heldList.push(n.id + "|w:" + w.iface);
      }
      const held = heldList.sort().join(",") + (heldList.length && hooks.vaultKeyCached && hooks.vaultKeyCached() ? "|open" : "");   // unlocking the vault hands them over too
      if (held !== this._heldKey) { this._heldKey = held; if (heldList.length) hooks.ifaceKeyAutoRestore && hooks.ifaceKeyAutoRestore(); }
      // …and escrow the panel is holding but cannot classify. Keyed on the SET of unverified interfaces,
      // not on the ciphertext: an unstamped node re-seals every five seconds, so the blob changes
      // constantly while the thing worth acting on — which interfaces are unproved — does not.
      const unver = [];
      for (const n of (this.nodes || [])) {
        const ifs = (this.describe || {})[n.id] || {};
        for (const [ifn, m] of Object.entries(ifs)) if (m && m.escrow_unverified) unver.push(n.id + "|i|" + ifn);
        // …and the WDTT twin, which is escrowed the same way and would otherwise never wake this
        for (const ifn of Object.keys(n.wdtt_escrow_unverified || {})) unver.push(n.id + "|w|" + ifn);
      }
      const uk = unver.sort().join(",");
      if (uk !== this._unverKey) { this._unverKey = uk; if (unver.length) hooks.escrowAutoVerify && hooks.escrowAutoVerify(); }
    } catch (_) {}
  },
  // Re-derive everything the UI reads from a PRISTINE copy of server data + the optimistic
  // overlay. Confirmed ops (done) are dropped first — fresh server data already reflects them
  // — then still-pending patches are layered on a fresh clone, so re-applying is idempotent and
  // an in-flight change never blinks out between polls.
  apply() {
    for (const id of Object.keys(this.pending)) if (this.pending[id].done) delete this.pending[id];
    // A pending patch writes into roster / nodes, so it gets a CLONE of the fetched data — dropped with the patch, the fetched
    // copy untouched. With none pending the screens read the fetched objects themselves: nothing writes them outside a patch
    // (reconcile() is pure), and at 10,000 users the clone was ~140 ms of every poll at a mid laptop's speed (SCALE-PLAN K3).
    const pend = Object.keys(this.pending).length > 0;
    const snap = !pend ? this._server : (typeof structuredClone === "function") ? structuredClone(this._server)
                                                                               : JSON.parse(JSON.stringify(this._server));
    this.roster = snap.roster; this.nodes = snap.nodes;
    for (const id of Object.keys(this.pending)) { try { this.pending[id].apply(this); } catch (_) {} }
    // fleet entries carry the stable id (the connector everywhere) + the mutable name (display)
    this.fleet = this.nodes.map(n => ({ id: n.id, name: n.name, color: n.color, transport: "https" }));
    const retiring = new Set();   // pubkeys mid-removal (rotation/delete) — keep them out of the orphans grid
    for (const n of this.nodes) for (const pk of (n.retiring || [])) retiring.add(pk);
    const systemIfaces = new Set();   // node|iface that are panel-managed mesh links (swg_*) — their peers
    for (const nid of Object.keys(this.describe || {}))   // are managed via nodes.json, NOT the roster: not orphans
      for (const ifn of Object.keys(this.describe[nid] || {}))
        if (this.describe[nid][ifn] && this.describe[nid][ifn].system) systemIfaces.add(nid + "|" + ifn);
    const _adv = (this.panelSettings || {}).advanced || {};   // operator-tunable stale/grace thresholds
    this._probSince = this._probSince || {};   // {pid: firstProblemMs} — persists so Restore/Correct only offers after a real, sustained problem (not a hiccup / mid-create)
    const _sc = (this.panelSettings || {}).status_conditions || {};   // peer-health detection toggles (default on)
    // `nodeSeen`: when the PANEL received each node's last sync (its own clock, `node_seen` → nodes_view). Paired with
    // panelNow() this is one machine's clock at both ends of every window reconcile measures — see reconcile.js.
    const nodeSeen = {}; for (const n of (this.nodes || [])) if (n && n.last_seen != null) nodeSeen[n.id] = n.last_seen;
    // Failover pairs {primary: failover node} (docs/FAILOVER-PLAN.md §4.6) — empty with none, so reconcile runs as before.
    const mirrors = {}; for (const n of (this.nodes || [])) if (n && n.failover_of) mirrors[n.failover_of] = n.id;
    const work = {}; for (const n of (this.nodes || [])) if (workWord(n)) work[n.id] = n.work;   // servers being worked on: their devices are waiting, not missing
    this.foIds = new Set(Object.values(mirrors));   // the failover nodes: read-only copies, nobody's target or way out (isMirror)
    this.recon = reconcile(this.roster, this.stats, panelNow(), { retiring, systemIfaces, nodeSeen, rotating: new Set(Object.keys(this.rotating)),
      vol: this.vol, mirrors, work,
      probSince: this._probSince,
      ...(_adv.churn_gap_s ? { churnGapS: _adv.churn_gap_s } : {}), ...(_adv.churn_min ? { churnMin: _adv.churn_min } : {}),
      // Both detectors raise the SAME badge ("restricted") from different evidence, and each stays
      // independently switchable. `_sc.faulty` keeps its stored name: it gated the flat-rx rule that the
      // churn detector replaced, and renaming the key would silently re-enable it for anyone who turned it off.
      detectBlocked: _sc.blocked !== false, detectChurn: _sc.faulty !== false,
      expiryWarnDays: (this.panelSettings || {}).expiry_warn_days,   // "about to expire" warn window (days) for the derived status
      ...(_adv.restore_grace_ms ? { restoreGraceMs: _adv.restore_grace_ms } : {}),
      ...(_adv.node_stale_ms ? { nodeStaleMs: _adv.node_stale_ms } : {}), ...(_adv.peer_grace_ms ? { graceMs: _adv.peer_grace_ms } : {}) });
    // Missing-interface Restore gate: the node view carries `missing_ifaces` but the server doesn't stamp WHEN
    // each went missing, so track first-sight client-side (like the peer probSince) and mark each ripe once it
    // has stayed missing past the grace window — so the node screen offers Restore only for a real outage.
    this._missIfSince = this._missIfSince || {};
    { const _now = Date.now(), _grace = _adv.restore_grace_ms || 120000, _seen = new Set();
      for (const n of (this.nodes || [])) { const mi = n.missing_ifaces || {}, gi = n.ghost_ifaces || {};
        for (const ifn of Object.keys(mi)) { const k = n.id + "|" + ifn; _seen.add(k);
          if (!this._missIfSince[k]) this._missIfSince[k] = _now;
          mi[ifn].problemMs = _now - this._missIfSince[k];
          mi[ifn].ripe = mi[ifn].problemMs >= _grace; }
        for (const ifn of Object.keys(gi)) { const k = n.id + "|g|" + ifn; _seen.add(k);   // ghosts get the SAME grace (a briefly-lost iface isn't a ghost yet)
          if (!this._missIfSince[k]) this._missIfSince[k] = _now;
          gi[ifn].problemMs = _now - this._missIfSince[k];
          gi[ifn].ripe = gi[ifn].problemMs >= _grace; }
        // BROKEN (reported but down) gets the same grace for the same reason: an interface is briefly down
        // during any restart, and a Repair button that flashes on every bounce is one nobody trusts.
        const bi = n.broken_ifaces || {};
        for (const ifn of Object.keys(bi)) { const k = n.id + "|b|" + ifn; _seen.add(k);
          if (!this._missIfSince[k]) this._missIfSince[k] = _now;
          bi[ifn].problemMs = _now - this._missIfSince[k];
          bi[ifn].ripe = bi[ifn].problemMs >= _grace; } }
      for (const k of Object.keys(this._missIfSince)) if (!_seen.has(k)) delete this._missIfSince[k]; }
    // a rotation is "done" once the new key shows up live (or after a 45s safety cap) — drop the marker
    for (const id of Object.keys(this.rotating)) {
      const pr = this.recon.peers.find(p => p.id === id);
      // Keep the marker for ≥4s even if the peer still reads ready — an optimistic "Rotating" (set the instant you
      // confirm) must survive the poll that lands before the rekey has actually taken the peer not-ready.
      if ((pr && (pr.status === "online" || pr.status === "ready" || pr.status === "partial") && Date.now() - this.rotating[id] > 4000) || (Date.now() - this.rotating[id] > 45000)) delete this.rotating[id];
    }
    // auto-clear a peer's pinned action error once it's no longer true — no manual dismiss needed. A
    // "<node> hasn't reported <iface> yet" error resolves the instant that iface's meta arrives; a generic
    // action failure clears once the peer reconciles healthy. A long age cap sweeps anything else (e.g. the
    // peer was deleted, or a one-off failure on a row that never settles). Runs every apply(), so the bubble
    // disappears on the same poll the condition clears.
    for (const k of Object.keys(this.rowErrors)) {
      if (!k.startsWith("peer:")) continue;
      const e = this.rowErrors[k];
      const pr = this.recon.peers.find(p => p.id === k.slice(5));
      const resolved = e.iface ? !!this.ifaceMeta(e.node, e.iface)
                               : (pr && (pr.status === "online" || pr.status === "ready"));
      if (!pr || resolved || Date.now() - (e.at || 0) > 120000) delete this.rowErrors[k];
    }
    try { hooks.dashTick && hooks.dashTick(); } catch (_) {}   // accumulate the dashboard's live-only trend series (online counts)
    bus.emit();
    hooks.alertServices && hooks.alertServices();   // raise the on-load modal for an un-silenced CRITICAL panel-service issue (guarded: once per incident, never over an open modal)
    try { hooks.rekeyGhosts && hooks.rekeyGhosts(); } catch (_) {}   // phase 2 of a ghost recreate: rekey its peers once the fresh interface is live
  },
  node(id) { return this.fleet.find(n => n.id === id); },              // lookup by stable id
  nodeName(id) { const n = this.node(id); return (n && n.name) || id; }, // display title (falls back to id)
  isMirror(id) { return !!(this.foIds && this.foIds.has(id)); },        // a failover node (docs/FAILOVER-PLAN.md §4.7)
  // ⚠️ THE FLEET HAS AN ORDER AND IT IS THE OPERATOR'S. The Nodes screen is drag-reorderable and the
  // position is persisted per node (`pos`, POST /api/order); the server sorts every node list it builds by
  // it, so `Store.nodes` — and this projection — arrive in that order. Screens that grouped by node then
  // re-sorted the groups ALPHABETICALLY, which silently threw that away: an operator who had put their
  // busiest server at the top found it third in the peer sheet, the interface picker and the turn list,
  // with nothing on screen explaining why those disagreed with the Nodes screen they had just arranged.
  //
  // `nodeRank` is the position; `byNode` is the comparator to sort by. A node the projection has not seen
  // sorts AFTER every known one (rather than to the front, where an unloaded record would look deliberate)
  // and ties break on the display name, so the order stays stable while /api/state is still arriving.
  nodeRank(id) { const i = this.fleet.findIndex(n => n.id === id); return i < 0 ? Number.MAX_SAFE_INTEGER : i; },
  // ⚠️ THE `|| ""` GUARDS WERE LOAD-BEARING AND THIS DROPPED THEM. `nodeName(id)` is `(n && n.name) || id`,
  // so an id of `undefined` comes back `undefined` and `.localeCompare` on it throws. The call sites this
  // replaced all wrote `(Store.nodeName(x) || "")`, and one of them needs it: `AddPeersSheet` sorts by
  // `rep(p).node` where `rep = p => orderedTargets(p.targets || [])[0] || {}` — an UNASSIGNED peer has no
  // deployment, so `.node` is undefined. Two of those in one list tie on rank (both unknown), the tiebreak
  // runs, and `Array.sort` throws inside the comparator: the Add-peers sheet renders nothing.
  //
  // ⚠️ WHAT IS AND IS NOT DEMONSTRATED. The throw is: `byNode(undefined, undefined)` raises, measured. That
  // a peer can reach it with no targets at all is NOT — the swgt fleet has 28 peers and none of them is
  // target-less, so that screen would not have crashed there. ("Free" peers, of which it has 21, are peers
  // with no USER; they still have deployments. Do not confuse the two — an earlier version of this comment
  // did, and inflated the severity.) The guard goes back because the call sites this comparator replaced
  // all wrote `|| ""` deliberately and the reconciler tolerates `targets: []`; removing a guard whose case
  // you have not disproved is the regression, whether or not today's data reaches it.
  // [[review-your-own-fixes]] (check the CALLERS of what you changed).
  byNode(a, b) {
    return this.nodeRank(a) - this.nodeRank(b)
        || String(this.nodeName(a) || "").localeCompare(String(this.nodeName(b) || ""));
  },
  nodeColor(id) { const n = this.node(id); return pickThemed(n && n.color, NODE_COLOR_DEFAULT.dark, NODE_COLOR_DEFAULT.light); },
  ifacesOf(node) { return Object.keys(this.describe[node] || {}); },   // node = id (describe keyed by id)
  ifaceMeta(node, iface) { return (this.describe[node] || {})[iface] || null; },
  // a panel-managed inter-node mesh link (swg_*): never a user-peer target / egress NIC. Authoritative
  // signal is the backend `.system` flag; fall back to the reserved prefix for un-updated nodes.
  ifaceIsSystem(node, iface) {
    if (!iface) return false;
    const m = (this.describe[node] || {})[iface] || {};
    const pfx = (this.panelSettings || {}).reserved?.iface_prefix || "swg_";
    // NB: wdtt* is NOT system — it IS a valid peer target (for keyless WDTT peers). Peer-create dispatches on the
    // target's kind (iTypeOf → "wdtt"), so a wdtt* target mints a WDTT peer, not a broken WG one. Only the turn
    // Forwards-to pickers exclude wdtt* (their own filter), since a -connect fork can't front a WDTT interface.
    return !!m.system || String(iface).startsWith(pfx) || String(iface).startsWith("swg_");
  },
  userIfacesOf(node) {   // wg/awg from describe + WDTT + csqtt ifaces (self-contained kinds own their iface, absent from describe → pulled from the readback)
    const base = this.ifacesOf(node).filter(i => !this.ifaceIsSystem(node, i));
    const wd = ((this.stats[node] || {}).wdtt || []).map(w => w && w.iface).filter(Boolean);
    const cs = ((this.stats[node] || {}).csqtt || []).map(c => c && c.iface).filter(Boolean);
    return Array.from(new Set([...base, ...wd, ...cs]));
  },
  // By id, through a Map built on first use per ARRAY — a linear find a call made a list that asks per row O(rows · peers), and
  // the reach index asks per peer (SCALE-PLAN K3: 4 s of 25 on the Users screen at 10,000). Keyed on the array, not the recon:
  // a replaced `recon.peers` is a new array. The first of two equal ids wins, as find() did.
  peer(id) { return _byId(this, "peers").get(id); },
  user(id) { return _byId(this, "users").get(id); },
  // A user GROUP as the screens read it (docs/GROUPS-PLAN.md G1): the members that still exist — a deleted user stays in the stored
  // list and is filtered here, where it is read. Sorted by name.
  // Built ONCE per roster: apply() replaces the roster object on every poll and every optimistic patch, so its identity is the
  // cache key. group(id) is called inside sort comparators and per row — a rebuild per call was O(groups · members) each time.
  groups() {
    if (this._groupsOf !== this.roster) {
      const g = (this.roster && this.roster.groups) || {}, us = (this.roster && this.roster.users) || {};
      this._groupsList = Object.keys(g).filter(id => g[id] && typeof g[id] === "object")
        .map(id => ({ id, name: String(g[id].name || ""), users: (Array.isArray(g[id].users) ? g[id].users : []).filter(u => us[u]),
                      limits: g[id].limits || null, volume: g[id].volume || null,
                      csqtt_streams: g[id].csqtt_streams || 0, csqtt_devices: g[id].csqtt_devices || 0, csqtt_bind: g[id].csqtt_bind || "" }))   // the group's speed limit (docs/LIMITS-PLAN.md §3.4)
        .sort((a, b) => a.name.localeCompare(b.name) || a.id.localeCompare(b.id));
      this._groupsById = new Map(this._groupsList.map(x => [x.id, x]));
      this._groupsOf = this.roster;
    }
    return this._groupsList;
  },
  group(id) { this.groups(); return this._groupsById.get(id) || null; },
  // A user's groups, keyed by MEMBER and built once per roster beside groups(). The users list asks this per row on every poll
  // (5 s), and filtering every group per row was O(rows · groups · members) each time — the reason the sheet's field kept it off
  // the list until now (docs/GROUPS-PLAN.md G11).
  groupsByUser(id) {
    if (this._gByUserOf !== this.roster) {
      const m = new Map();
      for (const g of this.groups()) for (const u of g.users) (m.get(u) || m.set(u, []).get(u)).push(g);
      this._gByUser = m;
      this._gByUserOf = this.roster;
    }
    return this._gByUser.get(id) || [];
  },
  peersOfUser(id) { return this.recon.peers.filter(p => p.user_id === id); },
  // The devices whose networks are shared with a group, keyed by GROUP and built once per recon (the peers' private flag and
  // share live there): the Groups grid reads it per row on every poll, and a walk over every peer per group was
  // O(groups · peers) each time. ⚠️ A PRIVATE device grants a group nothing, whatever its stored share still says — see
  // groupShares() in views.js.
  sharesByGroup(gid) {
    if (this._sByGroupOf !== this.recon) {
      const m = new Map();
      for (const p of this.recon.peers) {
        if (p.private || !(p.routes || []).length || !p.share || !p.share.groups || typeof p.share.groups !== "object") continue;
        for (const g of Object.keys(p.share.groups)) (m.get(g) || m.set(g, []).get(g)).push(p);
      }
      this._sByGroup = m;
      this._sByGroupOf = this.recon;
    }
    return this._sByGroup.get(gid) || [];
  },
  // The same, by OWNER, built once per RECON (not per roster: these are the reconciled peers, rebuilt on every poll, and a stale
  // map would hand back devices with last poll's online state). peersOfUser() walks every peer per call — fine for one sheet,
  // O(users · peers) for a list that asks per row.
  peersByUser(id) {
    if (this._pByUserOf !== this.recon) {
      const m = new Map();
      for (const p of this.recon.peers) if (p.user_id) (m.get(p.user_id) || m.set(p.user_id, []).get(p.user_id)).push(p);
      this._pByUser = m;
      this._pByUserOf = this.recon;
    }
    return this._pByUser.get(id) || [];
  },
  unassignedPeers() { return this.recon.peers.filter(p => p.unassigned); },
};


// ── TWO PANELS BEHIND ONE ADDRESS (see _INSTANCE in swg-panel-server) ─────────────────────────────────────────────
// Every /api/state names the panel process that built it. This browser remembers each one it has been served by and
// how long it saw it alive — on the servers' own clocks, never this PC's. A restart or an update is a new process
// whose life starts after the old one's last answer: nothing to say. Two processes alive AT THE SAME TIME behind the
// same address is the failure: the fleet, the settings and the saves go to whichever answers, and the one the nodes
// sync to may not be the one being edited. Judged across page loads, not between polls: the panel keeps connections
// alive, so a single page often talks to ONE of the two for its whole life and only a reload lands on the other.
// Keyed by the panel's mount path too: browser storage is per ORIGIN, and two separate panels under one domain
// (`/swg` and `/swg2` behind a proxy) are two fleets, not one panel answering twice.
const INST_KEY = "swg.panelInstances:" + url(""), INST_DISMISS = "swg.panelTwinsDismissed:" + url("");
const INST_MARGIN = 120;          // seconds of clock disagreement tolerated between two servers' clocks
// The other one must have answered within this window to still count. Short on purpose: once the operator stops the
// stray, the notice must go away soon, or it reads as "stopping it did not work" (code review 09-24; was 6 h).
const INST_RECENT = 30 * 60;
// Pure: the remembered instance whose life overlaps `cur`'s and that answered recently, or null.
export function panelTwin(list, cur) {
  return (list || []).find(o => o && cur && o.id !== cur.id
    && cur.started + INST_MARGIN < o.last && o.started + INST_MARGIN < cur.last
    && cur.last - o.last < INST_RECENT) || null;
}
function trackInstance(inst, now, nodes) {
  if (!inst || !inst.id || !Number.isFinite(now)) return;   // a panel too old to say → nothing to compare
  let list = [];
  try { list = JSON.parse(localStorage.getItem(INST_KEY) || "[]"); } catch (_) {}
  if (!Array.isArray(list)) list = [];
  // `reporting` = servers syncing to THIS panel right now — the one to keep is the one they report to
  const cur = { id: String(inst.id), started: Number(inst.started) || now, last: now, nodes: nodes.length,
                reporting: nodes.filter(n => n && n.status === "online").length,
                version: inst.version || "", method: inst.method || "", state_dir: inst.state_dir || "" };
  list = [cur, ...list.filter(o => o && o.id !== cur.id && now - (Number(o.last) || 0) < 7 * 86400)].slice(0, 8);
  try { localStorage.setItem(INST_KEY, JSON.stringify(list)); } catch (_) {}
  const twin = panelTwin(list.slice(1), cur);
  let dismissed = "";
  try { dismissed = localStorage.getItem(INST_DISMISS) || ""; } catch (_) {}
  const pair = twin ? [cur.id, twin.id].sort().join("|") : "";
  showTwinBanner(twin && pair !== dismissed ? { cur, twin, pair } : null);
}
function showTwinBanner(t) {
  let b = document.getElementById("panel-twin-banner");
  if (!t) { if (b) b.remove(); return; }
  const sig = t.pair + "|" + t.cur.nodes + "|" + t.cur.reporting;
  if (b && b.dataset.sig === sig) return;
  if (!b) { b = document.createElement("div"); b.id = "panel-twin-banner"; b.className = "twin-banner"; document.body.insertBefore(b, document.body.firstChild); }
  b.dataset.sig = sig;
  const since = ts => new Date(ts * 1000).toLocaleString();
  const who = o => T("{v1} · version {v2} · state {v3} · {v4} · running since {v5}", {
    v1: o.method || "?", v2: o.version || "?", v3: o.state_dir || "?", v4: T("nodes: {n}, reporting here: {r}", { n: o.nodes, r: o.reporting == null ? "?" : o.reporting }), v5: since(o.started) });
  b.innerHTML = `<b>${esc(T("Two different panels are answering at this address."))}</b> `
    + esc(T("Each keeps its own servers, settings and lists, and the page shows whichever one answered — so what you see can change between reloads, and changes saved on the one your servers don't sync to never reach them. Keep the one your servers report to; stop the other."))
    + `<div class="twin-rows"><div><span class="twin-tag">${esc(T("this page"))}</span>${esc(who(t.cur))}</div>`
    + `<div><span class="twin-tag">${esc(T("also answered"))}</span>${esc(who(t.twin))} · ${esc(T("last seen {v1}", { v1: since(t.twin.last) }))}</div></div>`
    + `<button type="button" class="twin-x">${esc(T("Dismiss"))}</button>`;
  b.querySelector(".twin-x").onclick = () => { try { localStorage.setItem(INST_DISMISS, t.pair); } catch (_) {} b.remove(); };
}
