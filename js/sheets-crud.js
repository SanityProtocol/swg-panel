/* sheets-crud.js — the create/edit dialogs for users, peers, targets and nodes.
 *
 * LAYER 7 (see docs/APP-JS-SPLIT-PLAN.md). Imported by the roster screens and by iface.js.
 *
 * These are where a peer is BORN: CreatePeerSheet mints the keypair in the browser (crypto.js), hands the
 * private key to the config and the QR, and sends the panel only a public key, an IP and a PSK. The same
 * TargetPicker drives create, add-target and edit, so one peer's several deployments stay one credential.
 */

import { T, Trich, Tsplit, plural, srvText, locale } from "./i18n.js";
import { esc, tkey, V, BASE, seen, panelNow, panelNowS, clock, configErrors, orderedTargets, isPrimaryTarget, useStableOrder,
         isSelfContainedKind, ipOf, portOf, ipPickerVal, isMobile } from "./util.js";
import { Store, api, bus, useStore } from "./store.js";
import { nodeWork } from "./model.js";               // what a node is busy with: its own two lines, apart from the long lists below
import { WorkNote, workSays } from "./ui.js";
import { NODE_COLOR_DEFAULT, NODE_CREATE_DEFAULT, toThemed } from "./theme.js";
import { go } from "./router.js";
import { useCsqttCaps, CsqttPeerCaps, askBindShift, peerShift, askAssign, takesCaps } from "./csqtt-owner.js";
import { targetType, routerCapable, iTypeOf, kindOf, turnSeats, nodeStale, wdttOn, suggestIface, suggestSubnet, suggestPort,
         portHolder, portErrMsg, subnetFleetConflict, subnetServerAddr, cidrNet, ghostIface,
         turnProxiesFor, tgtXfer, tgtSeenAge, kindLabel, platformLabel, peerUncategorised, ifFieldLabel, foRoWhy, portsOf, tgtIps } from "./model.js";
import { turnFork, turnColor, turnForkList, forkLabel, NET_FORKS } from "./turn-catalog.js";
import { exitDefaultTitle, exitLabel, exitOf } from "./routing.js";
import { exitGroups, groupBlocks, groupMembers, groupUses } from "./exitgroups.js";
import { Ic, ICON, Tag, tgt3, Panel, Badge, Sheet, footRow, secTitle, SearchBox, Switch, Dropdown, Disclosure, autoGrow, IpPicker, NodeIpPick, Popover, CapList, capShown, Portal, toast, copy, mutate, sheetSend, openModal, pushModal, closeModal, closeAllModals, openConfirm, openChildOrRoot, ConfirmSheet, subjectBlocked, statusLabel, LogBody, RowError, useAnchoredList, goSettings, ThemedSwatch, modalDepth, rowSingle, rowDouble, rowNoSelect, rateCell, xferCell, gridStatusBadge, uncatPop, badgeWithReason, blockedReason, statusReason, dlul, typeToConfirm, closeModals, ListPager, LIST_PAGE, pageSlice } from "./ui.js";
import {
  genKeys, genPSK, buildConf, parseFullConf, downloadConf, getConfig, configOverrides, clientConf, QR, qrDataURL,
  subFeatureOn, subPublishOrPrompt, ensureVaultUnlocked, subSKCached, VaultPromptSheet, ensurePeerBlob, sealUsersFor, SUB_ORPHAN,
  SubAutoNote, anySessionConf, subAutoGenIfEnabled, subReconcileUser,
} from "./crypto.js";
import {
  confirmDeletePeer, confirmUnassign, peerBlockBtn, userBlockBtn, PeerStatusLine, SubStatusLine,
  fmtDate, expiryInputVal, expiryFromInput, expiryWithin, UserCombo, UserPicker, RoleToggle, assignPeer,
  confirmReassign, confirmCorrectDeployment, confirmRestoreDeployment, openRecreateRekey, rotatePeerKeys, rotateOnePeerKeys, rotateOneLabel, rotateParts, PubTag,
  pubState, pubCls,
} from "./peer-actions.js";
import { searchMatch, usersView, revealUser, privateUnenforced, namedFew, privateOffOpens, clearUserFilters } from "./views.js";
import { turnEnabled, WDTT_COLOR, shownTitle } from "./turn.js";
import { openPeerConfigs, ReachedByBody, openUserEdit, openGroup, VaultUnlockPanel } from "./peer-ui.js";
import { TrafficBlock, goneDevices } from "./traffic-ui.js";
import { trafficTotals, trafficModalView } from "./traffic.js";
import { LimitField, LimitGauge, HeldMark, LimitCell, useLimit, fallbackFor, limitGaps, limSame, limClean, limWords, VolumeField, useVolume } from "./limits.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef, useMemo } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

// New user — identity, then optionally straight into adding peers (one per interface).
export function openCreateUser() { openModal(html`<${CreateUserSheet}/>`); }
export function CreateUserSheet() {
  const [name, setName] = useState(""); const [tag, setTag] = useState(""); const [note, setNote] = useState(""); const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);
  const createUser = async () => {
    if (!name.trim()) { setMsg({ k: "err", t: T("Give the user a name.") }); return null; }
    setBusy(true); setMsg({ k: "work", t: T("creating…") });
    const r = await api.userCreate({ name: name.trim(), tag: tag.trim(), note });
    setBusy(false);
    if (!r.ok) { setMsg({ k: "err", t: srvText(r) || T("couldn't create user") }); return null; }
    Store.recentlyCreated[r.data.id] = Date.now(); subAutoGenIfEnabled(r.data.id); await Store.poll();
    return r.data;
  };
  const stayExpanded = uid => { usersView.mode = "users"; clearUserFilters(); usersView.expanded[uid] = true; usersView.q = ""; usersView.page = 1; closeModal(); go("#/users"); };
  const createOnly = async () => { const u = await createUser(); if (u) stayExpanded(u.id); };
  const createAndAdd = async () => { const u = await createUser(); if (u) openModal(html`<${AddPeersSheet} userId=${u.id} userName=${u.name}/>`); };
  return html`<${Sheet} title=${T("New user")}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Cancel")}</button><button class="btn btn-ghost m-third" disabled=${busy} onClick=${createOnly}>${T("Create only")}</button><button class="btn btn-primary" disabled=${busy} onClick=${createAndAdd}>${T("Add devices ▸")}</button></>`}>
    <div class="field"><label>${T("Name")}</label><input autofocus value=${name} onInput=${e => setName(e.target.value)} placeholder=${T("Alex")}/></div>
    <div class="field"><label>${T("Tag")}</label><input value=${tag} onInput=${e => setTag(e.target.value)} placeholder=${T("Friend")}/></div>
    <div class="field"><label>${T("Note")}</label><input value=${note} onInput=${e => setNote(e.target.value)} placeholder=${T("Uses iPhone and router")}/></div>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

export function openAddPeers(userId, userName) { openModal(html`<${AddPeersSheet} userId=${userId} userName=${userName}/>`); }
// One peer as a bordered block: a deployment row per (node, iface) — status · title (once) · node · iface+address ·
// action. Multi-deployment peers stack their targets under one border with the PRIMARY tagged and backups beneath, so
// the set reads as one identity. `mode` picks the row action: "mine" unassigns (rotates the key), "free" assigns.
export function PeerBlockGrid({ peers, mode, act }) {
  useStore();
  const gridRef = useRef(null);
  const ids = peers.map(p => p.id).join(",");
  useEffect(() => {                                     // cap the grid at 7 peer blocks (styled scrollbar past that) + centre a just-added/moved peer
    const el = gridRef.current; if (!el) return;
    const kids = el.children;
    el.style.maxHeight = kids.length > 7 ? Math.ceil(kids[6].getBoundingClientRect().bottom - el.getBoundingClientRect().top) + "px" : "";
    const hot = peers.find(p => Store.recentlyCreated[p.id] && Date.now() - Store.recentlyCreated[p.id] < 2500);
    if (hot) requestAnimationFrame(() => { const n = el.querySelector('[data-pid="' + hot.id + '"]'); if (!n) return;
      const gr = el.getBoundingClientRect(), pr = n.getBoundingClientRect();
      el.scrollTo({ top: Math.max(0, el.scrollTop + (pr.top - gr.top) - (el.clientHeight - pr.height) / 2), behavior: "smooth" }); });
  }, [ids]);
  if (!peers.length) return html`<div class="pg2-empty">${mode === "mine" ? T("No devices assigned to this user yet.") : T("No unassigned devices to add.")}</div>`;
  return html`<div class="pg2" ref=${gridRef}>${peers.map(p => {
    const ts = orderedTargets(p.targets || []); const multi = ts.length > 1;
    const fresh = Store.recentlyCreated[p.id] && (Date.now() - Store.recentlyCreated[p.id] < 2500);   // reuse the users/peers-grid glow (recentlyCreated + pcreate)
    return html`<div key=${p.id} data-pid=${p.id} class=${"pg2-peer" + (fresh ? " pcreate" : "")}>${(ts.length ? ts : [{}]).map((t, i) => html`
      <div key=${tkey(t.node, t.iface)} class=${"pg2-dep clk" + (multi && i === 0 ? " primary" : "")} title=${T("Double-click for QR / configs")}
        onMouseDown=${rowNoSelect} onClick=${e => rowSingle(e, () => openPeerView(p.id, t.node, t.iface, true))} onDblClick=${e => rowDouble(e, () => openPeerConfigs(p, { child: true }))}>
        <span class="pg2-c pg2-st">${t.node ? gridStatusBadge(t, p) : null}</span>
        <span class="pg2-c pg2-title">${i === 0
          ? html`<${Fragment}><span class="pg2-nm">${(p.title || "").trim() || html`<span class="faint">${T("tag|untitled")}</span>`}</span>${multi ? html`<span class="pg2-rel primary">${T("Primary")}</span>` : null}<//>`
          : html`<span class="pg2-bk">${T("Backup")}</span>`}</span>
        <span class="pg2-c pg2-tags">${t.node ? (mode === "mine"
          // On the user's OWN peers these tags are the publish switches for that kind of config, exactly as
          // they are on the deployment cards — the operator was already used to clicking them there and had
          // to leave this sheet to do it. Left plain in the unassigned pool: publishing is about what a
          // HOLDER is offered, and an unassigned peer has no holder for the switch to mean anything to.
          ? html`<${TargetFrontBadge} node=${t.node} iface=${t.iface} peer=${p} dim=${!t.online}/><${PubTag} peer=${p} src=${targetType(t)} label=${targetType(t)} dim=${!t.online} gen3=${tgt3(t)}/>`
          : html`<${TargetFrontBadge} node=${t.node} iface=${t.iface}/><${Tag} kind=${targetType(t)} label=${targetType(t)} gen3=${tgt3(t)}/>`) : null}</span>
        <span class="pg2-c pg2-ifn">${t.node ? t.iface : ""}</span>
        <span class="pg2-c pg2-ip">${t.node ? (String(t.ip || "").split("/")[0] || "—") : ""}</span>
        <span class="pg2-c pg2-ctl">${i === 0 ? html`<${Fragment}>${mode === "mine" ? html`<button type="button" class="pg2-act add" title=${T("Add or edit connections")} onClick=${() => openAddTarget(p)}><${Ic} i="plus"/></button>` : null}<button type="button" class=${"pg2-act " + mode} title=${mode === "mine" ? T("Unassign from this user") : T("Assign to this user (keeps its key)")} onClick=${() => act(p)}><${Ic} i=${mode === "mine" ? "link" : "plus"}/></button><//>` : null}</span>
      </div>`)}</div>`;
  })}</div>`;
}
// Add peers to a user — two grids: the user's own peers (unassign) and the unassigned pool (assign, key kept). Both
// actions persist immediately (assign is non-destructive; unassign rotates the key, so it confirms). "Create fresh
// peer" opens the normal new-peer flow with this user locked in. No carousel, no staging, no Save.
export function AddPeersSheet({ userId, userName }) {
  useStore();
  const rep = p => orderedTargets(p.targets || [])[0] || {};
  const orderPeers = list => [...list].sort((a, b) =>
    (b.title ? 1 : 0) - (a.title ? 1 : 0) ||                              // named peers first (untitled sink to the bottom)
    String(a.title || "").localeCompare(String(b.title || "")) ||        // then alphabetical by title
    Store.byNode(rep(a).node, rep(b).node) ||
    String(rep(a).ip || "").localeCompare(String(rep(b).ip || ""), undefined, { numeric: true }));
  const mine = orderPeers(userId ? Store.peersOfUser(userId) : []);
  const free = orderPeers(Store.unassignedPeers());

  const doAssign = p => askAssign(p, userId, () => { Store.recentlyCreated[p.id] = Date.now(); return mutate({ key: "peer:" + p.id,   // keep the key, just link — publish the blob (prompts to unlock if locked)
    patch: s => { const pp = s.roster.peers[p.id]; if (pp) pp.user_id = userId; },
    call: () => api.peerUpdate({ peer_id: p.id, user_id: userId }),
    onOk: () => subReconcileUser(userId) }); });
  const doUnassign = p => pushModal(html`<${ConfirmSheet} title=${T("Unassign device") + (userName ? " · " + userName : "")} confirmLabel=${T("Unassign")} danger=${true}
    body=${userName
      ? Trich("Revoke *{v1}* from {v2}? Access is cut immediately and the key changes — re-adding later needs a fresh QR / config.", { v1: (p.title || "").trim() || T("this device"), v2: userName })
      : Trich("Revoke *{v1}* from the user? Access is cut immediately and the key changes — re-adding later needs a fresh QR / config.", { v1: (p.title || "").trim() || T("this device") })}
    onConfirm=${() => { Store.recentlyCreated[p.id] = Date.now(); mutate({ key: "peer:" + p.id,
      patch: s => { const pp = s.roster.peers[p.id]; if (pp) pp.user_id = null; },
      call: () => api.peerUnassign({ peer_id: p.id }),
      onOk: () => { delete Store.sessionConfigs[p.pubkey]; Store.configEpoch++; } }); }}/>`);
  const createFresh = () => openCreatePeer({ user_id: userId, userName, lockUser: true }, true);

  return html`<${Sheet} title=${userName ? T("Add devices · {v1}", { v1: userName }) : T("Add devices")} width=${800}>
    <div class="pg2-sec">
      <div class="pg2-hdr"><label>${T("This user’s devices")}</label><span class="grow"></span>
        <button class="btn btn-mini pg2-fresh" onClick=${createFresh}><${Ic} i="plus"/> ${T("Create new device")}</button></div>
      <${PeerBlockGrid} peers=${mine} mode="mine" act=${doUnassign}/>
    </div>
    <div class="pg2-sec">
      <div class="pg2-hdr"><label>${T("Unassigned devices")}</label></div>
      <${PeerBlockGrid} peers=${free} mode="free" act=${doAssign}/>
    </div>
  <//>`;
}

// All deployable (node, iface) targets known from the consolidated state.
export function allTargets() {
  const out = [];
  // never a failover node (it serves its primary's peers) and never a mesh link (swg_*): neither is a peer target
  for (const node of Object.keys(Store.describe)) for (const iface of Object.keys(Store.describe[node] || {}))
    if (!Store.isMirror(node) && !Store.ifaceIsSystem(node, iface)) out.push({ node, iface });
  // WDTT/csqtt servers own their interface, which isn't a panel-managed WG iface (so it's absent from
  // `describe`) — add each so it is selectable as a (keyless) peer target.
  //
  // ⚠️ From the PANEL'S OWN instance map, not the node's live readback. A node can be running an instance
  // this panel knows nothing about — a box that moved fleets carries its old panel's servers across — and
  // the password set is derived per instance FROM THAT MAP (desired_wdtt_for_node), so a peer deployed to
  // one is inert: no password is ever shipped, while the deployment reports Ready because a keyless target
  // has no wg peer to observe. Offering it was offering a dead end. Such an instance has to be adopted
  // first; the panel's map is also populated the moment one is created, so nothing legitimate is lost.
  // `coming` = one still being taken over (offeredTargets).
  for (const n of (Store.nodes || [])) {
    const coming = [...(n.wdtt_adopting || []), ...(n.csqtt_adopting || [])];
    for (const iface of [...Object.keys(n.wdtt_cfg || {}), ...Object.keys(n.csqtt_cfg || {})])
      if (!out.some(t => t.node === n.id && t.iface === iface)) out.push({ node: n.id, iface, ...(coming.includes(iface) ? { coming: true } : {}) });
  }
  return out;
}
// What the picker lists. A server still being taken over is no new choice: a take-over given up drops the server, and a device made
// on it meanwhile would stay in the roster and come up on whatever server takes the name next. A device that is on it keeps its row.
export const offeredTargets = (all, initial) => all.filter(t => !t.coming || (initial || []).some(i => i.node === t.node && i.iface === t.iface));

// A deployment row's node name ends in an ellipsis when long (app.css .targetopt .nm): its full name as a tooltip then,
// and only then — asked on hover, when the browser has laid it out.
const nmTip = e => { const el = e.currentTarget; el.title = el.scrollWidth > el.clientWidth ? el.textContent : ""; };

// What sits IN FRONT of a target interface, as one badge — so a targets grid says what a peer will actually
// connect through, not just which interface it lands on. Two cases, never both:
//   WDTT  — the server owns the interface: its operator title, else the fork name, in that fork's colour.
//   turn  — one proxy: its title, else the fork name, in that fork's colour. SEVERAL: a neutral "turn" badge
//           (naming one of several would be a lie), with the full list on hover.
// Nothing in front → nothing rendered; a plain wg/awg interface keeps the grid quiet.
// The badge naming what fronts a deployment. For a wg/awg target that is its turn-proxies — and since that IS
// the peer's "turn" config source, passing `peer` makes the badge itself the publish switch for it. One chip:
// a separate TURN toggle beside a "turn ×3" badge said the same thing twice.
export function TargetFrontBadge({ node, iface, peer, dim }) {
  useStore();          // it is a publish switch when `peer` is set — without this it never re-renders after a toggle
  if (!node || !iface) return null;
  if (kindOf(node, iface, null) === "wdtt") {
    const nrec = (Store.nodes || []).find(x => x.id === node) || {};
    const cfg = (nrec.wdtt_cfg || {})[iface] || {};
    const live = ((Store.stats[node] || {}).wdtt || []).find(w => w && w.iface === iface) || {};
    const fork = cfg.fork || live.fork || "";
    const label = shownTitle("w|" + node + "|" + iface, String(cfg.title || live.title || "").trim()) || forkLabel(fork);
    if (!label) return null;
    const col = turnColor(fork) || WDTT_COLOR;
    return html`<span class=${"tg tgt-front" + (dim ? " dim" : "")} style=${"--tgc:" + col} title=${T("WDTT server") + (fork ? " · " + forkLabel(fork) : "")}>${label}</span>`;
  }
  const tps = turnProxiesFor(node, iface);
  if (!tps.length) return null;
  const one = t => shownTitle("t|" + node + "|" + t.service, t.title) || forkLabel(turnFork(t.service));
  const st = peer ? pubState(peer, "turn") : null;
  // Offline dims this the same way it dims the interface badge beside it — they describe one deployment, so
  // one of them fading while the other stays lit read as a difference in state that isn't there.
  const tag = (body, cls, style, title) => st
    ? html`<button type="button" class=${"tg tgt-front " + pubCls(st, ((cls || "") + (dim ? " dim" : "")).trim())} style=${style} title=${st.title}
        aria-pressed=${!st.hidden} onClick=${e => { e.preventDefault(); e.stopPropagation(); st.flip(); }}><span class="tgt-ttl">${body}</span>${st.hidden ? html`<${Ic} i="off"/>` : null}</button>`
    : html`<span class=${"tg tgt-front " + (cls || "") + (dim ? " dim" : "")} style=${style} title=${title}>${body}</span>`;
  if (tps.length === 1) {
    const f = turnFork(tps[0].service);
    return tag(one(tps[0]), "", "--tgc:" + (turnColor(f) || "var(--turn)"), T("Turn-proxy") + (f ? " · " + forkLabel(f) : ""));
  }
  return html`<${Popover} hoverOnly cls="tgt-frontpop" popCls="tgt-frontbub"
    trigger=${tag(html`<${Fragment}>${T("val|turn")}<b class="turnx">×${tps.length}</b><//>`, "tgt-front-many", "",
                  T("{v1} turn-proxies forward to this interface", { v1: tps.length }))}>
    <div class="tgt-frontlist"><span class="tgt-frontlbl">${T("Turn-proxies on this interface")}</span>
      ${tps.map(t => { const f = turnFork(t.service);
        return html`<span class="tg tgt-front" key=${t.service} style=${"--tgc:" + (turnColor(f) || "var(--turn)")}>${one(t)}</span>`; })}</div>
  <//>`;
}

// "n / cap" on a turn server's row (Scale T1): how many users it holds of the addresses it can give. Red when full — the
// panel then refuses one more there, naming the server; the picker never blocks the tick itself (another tab may free one).
// `own`: the row is already this peer's deployment — it holds its seat, so no advice to move it.
function seatChip(t, own) {
  const st = t.missing ? null : turnSeats(t.node, t.iface);
  if (!st) return null;
  const full = st.n >= st.cap;
  return html`<span class=${"topt-cap" + (full ? " full" : "")} title=${!full
    ? T("{v1} of {v2} addresses taken", { v1: st.n, v2: st.cap })
    : own ? T("Full — every address this server can give is taken.")
    : T("Full — every address this server can give is taken. Put this device on another instance, or add one.")}>${st.n} / ${st.cap}</span>`;
}

// Reusable (node,iface) picker with per-target IP allocation. `exclude` is a Set of tkeys
// to hide (interfaces a user is already on); `onChange` receives the chosen target list
// [{node,iface,ip,ipHint}]. Used by the create-peer, create-user and add-peers flows.
export function TargetPicker({ prefill, exclude, onChange, initial, pubPeer }) {
  // `pubPeer` (Targets sheet only): rows that are ALREADY deployments of that peer get their protocol tag as a
  // publish switch. A row you haven't ticked yet is a candidate — there is nothing of it to publish, so it stays
  // a plain tag.
  const pubHave = useMemo(() => new Set(((pubPeer && pubPeer.targets) || []).map(t => tkey(t.node, t.iface))),
                          [pubPeer && pubPeer.targets]);
  // A deployment's own speed limit, marked on its row (docs/LIMITS-PLAN.md R7): it lives on the deployment, so unticking the row
  // drops it. A gauge beside the interface's name, the figures in its title — the badge column has no room for them.
  const ownLims = useMemo(() => new Map(((pubPeer && pubPeer.targets) || []).map(t => [tkey(t.node, t.iface), limClean(t.limits)]).filter(e => e[1])),
                          [pubPeer && pubPeer.targets]);
  const all = useMemo(allTargets, [Store.describe, Store.stats]);
  // locked: launched from one interface — show only that target, no toggling, just the IP.
  const locked = !!(prefill && prefill.lock && prefill.node && prefill.iface);
  const offered = offeredTargets(all, initial);
  const baseAll = locked ? offered.filter(t => t.node === prefill.node && t.iface === prefill.iface)
    : (exclude ? offered.filter(t => !exclude.has(tkey(t.node, t.iface))) : offered);
  // existing deployments whose interface the node no longer reports (dangling/missing) — still list them so the
  // operator can UNCHECK to drop them; otherwise a dangling deployment is stuck on the peer with no way to remove it.
  const missingExisting = (!locked && initial) ? initial.filter(t => !baseAll.some(a => a.node === t.node && a.iface === t.iface))
    .map(t => ({ node: t.node, iface: t.iface, type: t.type, missing: true })) : [];
  const targets = baseAll.concat(missingExisting);
  const [sel, setSel] = useState({});
  const allocIp = async (node, iface) => {
    const k = tkey(node, iface);
    setSel(s => ({ ...s, [k]: { node, iface, ip: "", ipHint: T("finding a free address…") } }));
    const r = await api.nextIp([node], iface);
    setSel(s => s[k] ? { ...s, [k]: { node, iface, ip: r.ok ? String(r.data.next_ip).split("/")[0] : "", ipHint: r.ok ? "" : (srvText(r) || T("no free address")) } } : s);
  };
  const toggle = (node, iface) => {
    const k = tkey(node, iface);
    if (sel[k]) setSel(s => { const n = { ...s }; delete n[k]; return n; });
    else if (iTypeOf(node, iface) === "wdtt") setSel(s => ({ ...s, [k]: { node, iface, ip: "", wdtt: true } }));   // WDTT mints the client IP on connect — no address to pick
    else if (iTypeOf(node, iface) === "csqtt") setSel(s => ({ ...s, [k]: { node, iface, ip: "", csqtt: true } }));   // csqtt mints the address on connect too
    else allocIp(node, iface);
  };
  const setIp = (k, v) => setSel(s => s[k] ? { ...s, [k]: { ...s[k], ip: v } } : s);
  const setOpts = (k, v) => setSel(s => s[k] ? { ...s, [k]: { ...s[k], opts: v } } : s);
  const seeded = useRef(false);
  useEffect(() => {                                  // seed already-deployed targets (their assigned IP, read-only)
    if (seeded.current || !initial || !initial.length || !all.length) return;
    seeded.current = true;
    const seed = {};
    initial.forEach(t => { seed[tkey(t.node, t.iface)] = { node: t.node, iface: t.iface, ip: String(t.ip || "").split("/")[0], existing: true }; });
    setSel(seed);
  }, [all, initial]);
  useEffect(() => {                                  // preselect from prefill once targets are known
    if (!targets.length || Object.keys(sel).length || (initial && initial.length)) return;
    if (prefill && prefill.node && prefill.iface) {
      if (all.some(t => t.coming && t.node === prefill.node && t.iface === prefill.iface)) return;   // not listed, so not picked unseen
      if (iTypeOf(prefill.node, prefill.iface) === "wdtt") setSel({ [tkey(prefill.node, prefill.iface)]: { node: prefill.node, iface: prefill.iface, ip: "", wdtt: true } });   // WDTT: select without allocating an address
      else if (iTypeOf(prefill.node, prefill.iface) === "csqtt") setSel({ [tkey(prefill.node, prefill.iface)]: { node: prefill.node, iface: prefill.iface, ip: "", csqtt: true } });
      else allocIp(prefill.node, prefill.iface);
    } else if (prefill && prefill.node) targets.filter(t => t.node === prefill.node).slice(0, 1).forEach(t => allocIp(t.node, t.iface));
  }, [all]);
  useEffect(() => { onChange(Object.values(sel)); }, [sel]);

  if (!targets.length) return html`<div class="hint">${T("No interfaces available — is a node online?")}</div>`;
  // Steady order — by node, then interface. Ticking a target does NOT move its row (an on-the-fly "checked rows jump
  // to the top" reshuffle read as confusing); the arrangement stays put while you pick, and re-sorts only on re-open.
  // Every interface stays listed whatever is already ticked. A peer used to be locked to ONE kind here —
  // ticking awg0 hid every wg, wdtt and csqtt row — which was a product rule, not a technical limit: the peer
  // record has always held the three credentials side by side and the node reply builders have always been
  // target-driven. One peer may now span wg + awg + wdtt + csqtt, and each row carries its own settings.
  const ordered = [...targets].sort((a, b) =>
    Store.byNode(a.node, b.node) || (a.iface || "").localeCompare(b.iface || ""));
  return html`<div class="targetpick">${ordered.map(t => {
    const k = tkey(t.node, t.iface); const s = sel[k];
    const ity = t.missing ? (t.type || "wg") : iTypeOf(t.node, t.iface);   // wg | awg | wdtt (a WDTT iface isn't in `describe`, so key off the name via iTypeOf)
    const chip = isSelfContainedKind(ity) ? seatChip(t, pubPeer && pubHave.has(k)) : null;   // a turn server's "n / cap", ticked or not
    const ol = ownLims.get(k);
    return html`<div class=${"targetopt " + (s ? "sel " : "") + (locked ? "locked" : "") + (t.missing ? " missing" : "")}>
      <label class="topt-main" onClick=${locked ? null : () => toggle(t.node, t.iface)}>
        <span class="box">${s ? html`<${Ic} i="check"/>` : ""}</span>
        <span class="nm" style=${"color:" + (Store.nodeColor(t.node) || "var(--ink)")} onMouseEnter=${nmTip}>${Store.nodeName(t.node)}</span>
        <span class="tp">${t.iface}</span>
        ${ol ? html`<span class=${"tp-lim" + (s ? "" : " gone")} title=${s ? T("This connection's own speed limit: {lim}", { lim: limWords(ol) })
            : T("Saving removes this connection and its own speed limit ({lim}).", { lim: limWords(ol) })}><${Ic} i="gauge"/></span>` : null}
        ${t.missing ? html`<span class="topt-missing" title=${T("This interface is gone from the node — uncheck to remove this connection from the device")}>${T("tag|missing")}</span>` : null}</label>
      <div class="topt-right hasprim">
        ${(pubPeer && pubHave.has(k)) ? html`<${PubTag} peer=${pubPeer} src=${ity} label=${ity} gen3=${tgt3(t)}/>` : html`<${Tag} kind=${ity} label=${ity} gen3=${tgt3(t)}/>`}
        ${t.missing ? null : html`<${TargetFrontBadge} node=${t.node} iface=${t.iface} peer=${(pubPeer && pubHave.has(k)) ? pubPeer : null}/>`}
        ${(s && (s.wdtt || s.csqtt || isSelfContainedKind(ity)))
          // `ity` (the interface's real type), not just the flag set when a row is TOGGLED: an already-deployed
          // target is seeded straight from the peer, so it never went through toggle and rendered an editable
          // address box for a self-contained server — which mints the client IP itself on connect and can't be told one.
          ? html`<span class="topt-ip faint" title=${T("The server assigns the address on connect")}>${T("val|auto IP")}${chip}</span>`
          : (s ? html`<input class=${"topt-ip " + (s.ip && !V.ipv4(s.ip) ? "bad" : "")} value=${s.ip} placeholder=${s.ipHint || T("address")} title=${s.ip && !V.ipv4(s.ip) ? T("not a valid IPv4 address") : ""} onInput=${e => setIp(k, e.target.value)}/>`
            : (chip ? html`<span class="topt-ip faint topt-seat">${chip}</span>` : null))}
        ${/* a phone shows no title: the reason goes under the field (MOBILE-PLAN hook 5) */""}
        ${s && isMobile() && s.ip && !V.ipv4(s.ip) ? html`<span class="hint err topt-err">${T("not a valid IPv4 address")}</span>` : null}
        ${(s && !t.missing) ? html`<${TargetGear} node=${t.node} iface=${t.iface} kind=${ity} opts=${s.opts} onSave=${v => setOpts(k, v)} readOnly=${!!s.existing}/>` : null}
      </div>
    </div>`;
  })}</div>`;
}

// CONTROLLED interfaces grid for the Add-peers carousel: `value` = {tkey:{node,iface,ip,existing?}}; `onChange`
// takes a functional updater so an async IP allocation merges against the LATEST selection. `lockExisting` keeps
// already-deployed rows checked + read-only (removing a live deployment isn't done here). Scrolls past 5 rows.

// ── ONE DEPLOYMENT's client-config settings ─────────────────────────────────────────────────────
// AllowedIPs / DNS / MTU / keepalive used to be ONE block at the bottom of the peer sheet, applying to the
// whole peer. That worked only while a peer was all of one kind. Now that a peer can hold wg + awg + wdtt +
// csqtt at once, a single block would show fields that are meaningless for some of that same peer's
// deployments — WDTT and csqtt mint the client address on connect and have no client config at all — so the
// settings moved to where they were always true: the individual deployment, behind the gear on its row.
// wdtt/csqtt rows have no gear, which is the whole confusion designed out. A side effect worth having: two
// deployments of one peer can now route differently (full tunnel on one interface, split on another).
export const tgtDefaults = (meta) => ({
  dns: ((meta || {}).dns || []).join(", "), mtu: String((meta || {}).mtu || 1280),
  // keepalive reads the interface like dns/mtu do. It used to be a hardcoded "25", so the gear seeded 25
  // over an interface set to something else and configOverrides then stored that 25 as a customisation.
  keepalive: String((meta || {}).keepalive != null ? (meta || {}).keepalive : 25),
  allowed: "0.0.0.0/0, ::/0",   // an interface has no AllowedIPs to inherit — routing belongs to the client
});
// Does this deployment differ from its interface's defaults? Drives the gear's "customised" dot, so an
// operator can see which rows carry settings without opening each one.
export const tgtCustomised = (opts, meta) => !!(opts && Object.keys(configOverrides(opts, meta)).length);

export function openTargetSettings({ node, iface, opts, meta, onSave, readOnly }) {
  pushModal(html`<${TargetSettingsSheet} node=${node} iface=${iface} opts=${opts} meta=${meta} onSave=${onSave} readOnly=${readOnly}/>`);
}
export function TargetSettingsSheet({ node, iface, opts, meta, onSave, readOnly }) {
  const d = tgtDefaults(meta);
  const [dns, setDns] = useState((opts && opts.dns != null) ? opts.dns : d.dns);
  const [mtu, setMtu] = useState((opts && opts.mtu != null) ? opts.mtu : d.mtu);
  const [keepalive, setKa] = useState((opts && opts.keepalive != null) ? opts.keepalive : d.keepalive);
  const [allowed, setAllowed] = useState((opts && opts.allowed != null) ? opts.allowed : d.allowed);
  const cur = { dns, mtu, keepalive, allowed };
  const errs = configErrors(cur);
  const awgOn = !!(meta && meta.awg_params && Object.keys(meta.awg_params).length);
  const fld = (k, fallback) => html`<div class=${"hint" + (errs[k] ? " err" : "")}>${errs[k] || fallback}</div>`;
  const save = () => { if (Object.keys(errs).length) return; onSave(cur); closeModal(); };
  return html`<${Sheet} title=${T("Settings — {v1}", { v1: iface })} width=${560} onBack=${closeModal}
    foot=${readOnly ? footRow({ onCancel: closeModal, cancelLabel: T("Close"), action: null })
      : footRow({ left: html`<button class="btn btn-ghost m-wide" onClick=${() => { setDns(d.dns); setMtu(d.mtu); setKa(d.keepalive); setAllowed(d.allowed); }}>${T("Reset to interface defaults")}</button>`,
                  onCancel: closeModal, onAction: save, action: T("Apply"), disabled: !!Object.keys(errs).length })}>
    <div class="hint" style="margin-bottom:10px">${T("These apply to this connection only — {v1} on {v2}. The device's other connections keep their own.", { v1: iface, v2: Store.nodeName(node) })}</div>
    <div class="field"><label>${T("Client allowed IPs (routing)")}</label>
      <input class=${errs.allowed ? "bad" : ""} disabled=${readOnly} value=${allowed} onInput=${e => setAllowed(e.target.value)}/>${fld("allowed", T("Full tunnel by default. Narrow for split tunnel."))}</div>
    <div class="field"><label>DNS</label>
      <input class=${errs.dns ? "bad" : ""} disabled=${readOnly} value=${dns} onInput=${e => setDns(e.target.value)} placeholder=${T("from server, or e.g. 1.1.1.1")}/>${fld("dns", T("Comma-separated IPs. Blank = no DNS line."))}</div>
    <div class="row2">
      <div class="field"><label>MTU</label><input class=${errs.mtu ? "bad" : ""} disabled=${readOnly} value=${mtu} onInput=${e => setMtu(e.target.value)} placeholder="1280"/>${fld("mtu", T("Blank = 1280."))}</div>
      <div class="field"><label>${T("Persistent keepalive (s)")}</label><input class=${errs.keepalive ? "bad" : ""} disabled=${readOnly} value=${keepalive} onInput=${e => setKa(e.target.value)} placeholder="25"/>${fld("keepalive", T("0 disables · blank = 25."))}</div>
    </div>
    <div class="hint">${awgOn
      ? T("AmneziaWG obfuscation parameters come from the interface itself and are the same for every client on it — change them in the interface's settings.")
      : T("This is a plain WireGuard interface, so it carries no AmneziaWG obfuscation parameters.")}</div>
  <//>`;
}
// The gear that opens the sheet above, for ONE wg/awg row. Returns null for a self-contained kind — WDTT and
// csqtt have no client config to open, and that absence IS the affordance.
export function TargetGear({ node, iface, kind, opts, onSave, readOnly }) {
  if (isSelfContainedKind(kind)) return null;
  const meta = Store.ifaceMeta(node, iface);
  const on = tgtCustomised(opts, meta);
  return html`<button type="button" class=${"btn btn-mini ico topt-gear" + (on ? " on" : "")}
    title=${on ? T("Settings for this connection (customised)") : T("Settings for this connection (DNS, MTU, routing)")}
    onClick=${e => { e.preventDefault(); e.stopPropagation(); openTargetSettings({ node, iface, opts, meta, onSave, readOnly }); }}><${Ic} i="gear"/></button>`;
}

// Mint ONE peer per chosen target (own keypair + PSK each), assigned to userId. Builds each
// config in-browser, stashes it in sessionConfigs (so the QR shows), and creates the peer via
// the Phase-2 endpoint. Returns { ok, made, fails:[...] }.

// New peer (mint a fresh keypair) deployed to one OR MORE (node,iface) targets as ONE
// credential (redundancy / failover). For per-interface devices, use a user's "Add devices".
export function openCreatePeer(prefill, child) { (child ? pushModal : openModal)(html`<${CreatePeerSheet} prefill=${prefill || {}}/>`); }
export function CreatePeerSheet({ prefill }) {
  const [chosen, setChosen] = useState([]);
  const [title, setTitle] = useState("");
  const [userId, setUserId] = useState(prefill.user_id || "");
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  // One peer, ANY mix of kinds. Each chosen target is classified on its own and gets what IT needs: a wg/awg
  // target an address, a client config and the shared keypair; a wdtt/csqtt target neither (its server mints
  // the address on connect, and the panel-owned access password is its whole credential). The client-config
  // fields that used to sit at the bottom of this sheet now live behind each wg/awg row's gear — see
  // TargetSettingsSheet for why a peer that may not be wholly WireGuard can't have one shared block.
  const kindFor = t => (t.wdtt ? "wdtt" : t.csqtt ? "csqtt" : iTypeOf(t.node, t.iface));
  const keyed = chosen.filter(t => !isSelfContainedKind(kindFor(t)));
  const caps = useCsqttCaps({}), capped = { targets: chosen.map(t => ({ node: t.node, iface: t.iface, type: kindFor(t) })) };
  const capsOn = takesCaps(capped.targets);      // typed, and its connection unpicked again: neither checked nor sent

  const validate = () => {
    if (!chosen.length) return T("Pick at least one connection.");
    if (capsOn && !caps.body) return caps.errS || caps.errD;
    const badIp = keyed.find(t => !V.ipv4(String(t.ip || "").trim()));
    if (badIp) return T("Invalid address for {v1}.", { v1: Store.nodeName(badIp.node) + "/" + badIp.iface });
    for (const t of keyed) {                      // each deployment's own settings, validated on its own
      const ce = configErrors(t.opts || tgtDefaults(Store.ifaceMeta(t.node, t.iface)));
      const k = Object.keys(ce)[0];
      if (k) return T("{v1}: {v2}", { v1: t.iface, v2: ce[k] });
    }
    return null;
  };

  const create = async () => {
    const err = validate(); if (err) return setMsg({ k: "err", t: err });
    setBusy(true); setMsg({ k: "work", t: keyed.length ? T("generating key…") : T("creating device…") });
    let keys = null, pskV = "", tgts, configs, body;
    try {                                            // browser-side crypto/config build is the only awaited part
      if (keyed.length) {
        keys = await genKeys();
        pskV = genPSK();   // PSK is panel-owned & auto-minted; change it via a peer's Rotate keys
      }
      tgts = []; configs = {};
      for (const t of chosen) {
        const kind = kindFor(t);
        if (isSelfContainedKind(kind)) {            // no address, no key, no client config — the server owns all three
          tgts.push({ node: t.node, iface: t.iface, ip: "", type: kind });
          continue;
        }
        const m = Store.ifaceMeta(t.node, t.iface); if (!m) continue;
        const ipClean = String(t.ip).trim().split("/")[0];
        const o = t.opts || tgtDefaults(m);
        const tg = { node: t.node, iface: t.iface, ip: ipClean, type: (m.awg_params && Object.keys(m.awg_params).length) ? "awg" : "wg" };
        const ov = configOverrides(o, m);           // only what differs from THIS interface's defaults is stored
        if (Object.keys(ov).length) tg.overrides = ov;
        tgts.push(tg);
        configs[tkey(t.node, t.iface)] = buildConf({ privkey: keys.priv, address: ipClean + "/32", dns: o.dns.split(",").map(x => x.trim()).filter(Boolean), mtu: String(o.mtu).trim() || 1280, awg_params: m.awg_params, server_pubkey: m.public_key, psk: pskV, endpoint: m.endpoint, allowed: String(o.allowed).trim() || "0.0.0.0/0, ::/0", keepalive: String(o.keepalive).trim() });
      }
      body = { user_id: userId || null, title: title.trim(), pubkey: keys ? keys.pub : "", psk: pskV, targets: tgts, ...(capsOn ? caps.body : {}) };
      // No plaintext to the server: the key stays in the browser (session config for the immediate QR) and is
      // encrypted into the blob by subMaybePublish (below, after the create POST succeeds).
    } catch (e) { setBusy(false); return setMsg({ k: "err", t: T("Error: {v1}", { v1: e.message })}); }
    // Optimistic: stash the config, drop a "creating" peer onto the grid, close the modal NOW, and let
    // the create POST run in the background (mutate reverts + toasts on failure; the next poll supersedes).
    if (keys) Store.sessionConfigs[keys.pub] = Object.assign(Store.sessionConfigs[keys.pub] || {}, configs);
    const tempId = "tmp_" + (keys ? keys.pub.slice(0, 14) : String(Math.random()).slice(2, 16));
    const optimistic = { id: tempId, pubkey: keys ? keys.pub : "", user_id: userId || null, title: title.trim(), psk: pskV,
      targets: tgts.map(t => ({ node: t.node, iface: t.iface, ip: t.ip, type: t.type })),
      created_at: panelNowS(), _creating: true };   // panel clock: reconcile judges the "creating" grace against it
    closeModal();
    if (prefill.lock && prefill.node && prefill.iface) go("#/node/" + encodeURIComponent(prefill.node) + "/" + encodeURIComponent(prefill.iface));
    else if (userId) revealUser(userId, tempId);
    mutate({
      patch: s => { s.roster.peers[tempId] = optimistic; },        // shows instantly with status "creating"
      call: () => api.peerCreate(body),
      onOk: r => { if (r && r.data && r.data.id) { Store.recentlyCreated[r.data.id] = Date.now();
        if (keys) subPublishOrPrompt(userId || null, r.data.id, keys.priv, pskV); } },   // encrypt {k,p} → blob (prompt to unlock if locked)
    });
  };

  return html`<${Sheet} title=${T("New device")} width=${620}
    foot=${footRow({ onCancel: closeModal, disabled: busy, onAction: create, action: T("Create device") })}>
    ${prefill.lockUser
      ? html`<div class="field"><label>${T("col|User")}</label><div class="lockeduser">${prefill.userName || (Store.recon.users.find(u => u.id === userId) || {}).name || "—"}</div></div>`
      : html`<div class="field"><label>${T("col|User")}</label>
      <${UserPicker} value=${userId} allowUnassigned=${true} onChange=${setUserId}/></div>`}
    <div class="field"><label>${T("col|Title")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional, to tell devices apart")}</span></label>
      <input value=${title} onInput=${e => setTitle(e.target.value)} maxlength="64" placeholder=${T("iPhone, Router, Laptop…")}/></div>
    <div class="field"><label>${T("label|Connections")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— one, or several for redundancy (same credential)")}</span></label>
      <${TargetPicker} prefill=${prefill} onChange=${setChosen}/>
      ${keyed.length ? html`<div class="hint">${T("Use the gear on a row for that connection's DNS, MTU and routing.")}</div>` : null}</div>
    <${CsqttPeerCaps} peer=${capped} caps=${caps} uid=${userId || null} fresh=${true}/>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

// Copy peer interface→interface (same key + PSK, new target). Needs the client's
// private key (session config, or stored) to build the new client config / QR.
// `back` = where Cancel / Save / Esc returns to (e.g. reopen the device view); default just closes.
export function openAddTarget(peer, back) {
  // The live device, not the caller's copy: Edit device's Connections button holds the device as the Edit sheet opened, so after a
  // Save from it a second Connections would open on the old interfaces — and every Save from it is "changed — reopen it" (F28 review F1).
  peer = Store.peer(peer.id) || peer;
  const child = modalDepth() > 0;   // opened from another modal (peer view / edit) → child; Cancel pops back to it
  (child ? pushModal : openModal)(html`<${AddTargetSheet} peer=${peer} back=${back || closeModal} child=${child}/>`);
}
export function AddTargetSheet({ peer, back, child }) {
  back = back || closeModal;
  const [chosen, setChosen] = useState([]);
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);
  // source config (holds the client's private key) so NEW targets can rebuild a QR: session first,
  // then the panel's stored copy when store_configs is on. Any target's config carries the same key.
  const [srcConf, setSrcConf] = useState(() => anySessionConf(peer.pubkey));
  const freshKey = useRef(null);   // a first key minted here: a retry after a partial failure sends it again, never a second
  const [confLoaded, setConfLoaded] = useState(() => !!anySessionConf(peer.pubkey) || !Store.storeConfigs);
  useEffect(() => {
    if (srcConf || !Store.storeConfigs) { setConfLoaded(true); return; }
    let ok = true;
    (async () => {
      for (const t of peer.targets) { const c = await getConfig(peer.pubkey, t.node, t.iface); if (c) { if (ok) setSrcConf(c); break; } }
      if (ok) setConfLoaded(true);
    })();
    return () => { ok = false; };
  }, [peer.id]);

  const initial = useMemo(() => peer.targets.map(t => ({ node: t.node, iface: t.iface, ip: t.ip, type: t.type })), [peer.id]);
  const haveKeys = new Set(peer.targets.map(t => tkey(t.node, t.iface)));
  const origIp = {}; peer.targets.forEach(t => origIp[tkey(t.node, t.iface)] = String(t.ip || "").split("/")[0]);
  const chosenKeys = new Set(chosen.map(c => tkey(c.node, c.iface)));
  const added = chosen.filter(c => !haveKeys.has(tkey(c.node, c.iface)));         // newly checked
  const removed = peer.targets.filter(t => !chosenKeys.has(tkey(t.node, t.iface))); // unchecked existing
  const ipChanged = chosen.filter(c => haveKeys.has(tkey(c.node, c.iface)) && c.ip && String(c.ip).split("/")[0] !== origIp[tkey(c.node, c.iface)]);  // existing whose address was edited
  // A peer may now hold a mix of kinds, so a newly-ticked row is only asked for an address when its interface
  // HAS one to give — a wdtt/csqtt server mints the client address on connect.
  const kindFor = c => (c.wdtt ? "wdtt" : c.csqtt ? "csqtt" : iTypeOf(c.node, c.iface));
  const needsIp = c => !isSelfContainedKind(kindFor(c));
  const badIp = added.concat(ipChanged).filter(needsIp).some(c => !c.ip || !V.ipv4(String(c.ip).split("/")[0]));
  const nochange = !added.length && !removed.length && !ipChanged.length;
  // A device that carries networks carries them on EVERY node it is deployed to — so a node added here opens them to that
  // node too, and a node removed takes them away from everyone there. Neither was said.
  const nets = peer.routes || [];
  const netDev = peer.title || ((peer.user_id && Store.user(peer.user_id)) || {}).name || T("This device");
  const { opens: netsAdded, gone: netsGone } = nets.length ? netsChange(peer.targets, added.map(c => ({ ...c, type: kindFor(c) })), removed) : { opens: false, gone: [] };
  const netsMove = nets.length ? netsMoving(peer.targets, added.filter(needsIp)) : [];
  // an open port closes with the connection it names, or with the device's last connection on its server
  const portsGone = portsOf(peer).filter(r => removed.some(t => t.node === r.node)
    && !chosen.some(c => c.node === r.node && (!r.iface || c.iface === r.iface)));
  const limGone = removed.filter(t => limClean(t.limits));   // R7: a deployment's own limit goes with it; added back, it has none

  // a refusal as the operator reads it: which deployment, which change, and why
  const failText = f => Store.nodeName(f.node) + "/" + T(f.op === "remove" ? "{v1} (remove)" : f.op === "address" ? "{v1} (address)" : "{v1} (add)", { v1: f.iface })
    + ((f.refusals || []).length ? " — " + f.refusals.map(x => netWhy(x, Store.nodeName(x.node))).join(" ") : srvText(f) ? " — " + srvText(f) : "");
  // ⚠️ ONE CALL, APPLIED WHOLE OR NOT AT ALL (1.8.12 Scale F28). Deploy was every add, then every address edit, then every removal,
  // each its own write, so a refused add (a full turn server) still ran the removals and a move left the peer on neither — and every
  // partial state after that was one the sheet could not see. /api/peers/targets checks all of it against the stored peer and
  // writes all or nothing; a Deploy whose answer was lost is answered as done when sent again, and a sheet whose picture of the
  // peer is stale (another tab, a reopen before the poll) is told to reopen. Nothing here guesses what the panel holds.
  const doSave = async () => {
    setBusy(true); setMsg({ k: "work", t: T("applying…") });
    // A peer with no key yet (every deployment csqtt / WDTT) gets one with its first WireGuard deployment, minted here as a new
    // peer's is; its csqtt / WDTT links stay as they are. Kept across a retry, so a Deploy sent again never mints a second.
    // ⚠️ THE SHEET SENDS THE KEY IT BUILDS WITH, ALWAYS (F28 review F42, the operator 2026-11-12): the minted one, else the key the
    // peer had when the sheet opened — the one srcConf holds. A key rotated (or a first key given) in another tab since is then
    // the panel's key_changed, "reopen it", not adds applied with no QR and no reason. So this sheet's own copy decides whether
    // to mint, not the live store: minting against a key that appeared since is refused the same way.
    const keyedAdd = added.some(needsIp);
    const fresh = freshKey.current || (!peer.pubkey && keyedAdd ? { keys: await genKeys(), psk: genPSK() } : null);
    freshKey.current = fresh;
    const sheetKey = fresh && keyedAdd ? fresh.keys.pub : peer.pubkey;
    const confs = {};                                  // {pubkey: {target: config}} — filed only once the panel holds that key
    const file = (key, t, conf) => { (confs[key] = confs[key] || {})[tkey(t.node, t.iface)] = conf; };
    const add = added.map(t => {
      const kind = kindFor(t);
      // A keyless deployment brings no address and no client config; if this is the peer's first of that kind, the panel
      // mints its access password server-side (mint_keyless_secrets).
      if (isSelfContainedKind(kind)) return { node: t.node, iface: t.iface, ip: "", type: kind };
      const info = Store.ifaceMeta(t.node, t.iface);
      const ipClean = String(t.ip || "").split("/")[0];
      const o = t.opts || null;                  // settings the operator set behind this row's gear
      const target = { node: t.node, iface: t.iface, ip: ipClean, type: info.awg_params && Object.keys(info.awg_params).length ? "awg" : "wg" };
      const ov = o ? configOverrides(o, info) : {};
      if (Object.keys(ov).length) target.overrides = ov;
      if (srcConf && !fresh) { const s = parseFullConf(srcConf);   // a minted key's configs are built from the panel's answer, below
        file(peer.pubkey, t, buildConf({ privkey: s.privkey, address: ipClean + "/32", dns: o ? String(o.dns).split(",").map(x => x.trim()).filter(Boolean) : s.dns, mtu: o ? (String(o.mtu).trim() || 1280) : s.mtu, awg_params: info.awg_params, server_pubkey: info.public_key, psk: s.psk || peer.psk, endpoint: info.endpoint, allowed: o ? (String(o.allowed).trim() || "0.0.0.0/0, ::/0") : s.allowed, keepalive: o ? String(o.keepalive).trim() : s.keepalive })); }
      return target;
    });
    const address = ipChanged.map(t => {
      const info = Store.ifaceMeta(t.node, t.iface);
      const ipClean = String(t.ip || "").split("/")[0];
      // address lives in the roster (rendered live); rebuild the session config for the QR, but send no plaintext.
      if (srcConf) { const s = parseFullConf(srcConf); file(peer.pubkey, t, buildConf({ privkey: s.privkey, address: ipClean + "/32", dns: s.dns, mtu: s.mtu, awg_params: info.awg_params, server_pubkey: info.public_key, psk: s.psk || peer.psk, endpoint: info.endpoint, allowed: s.allowed, keepalive: s.keepalive })); }
      return { node: t.node, iface: t.iface, ip: ipClean };
    });
    let r;
    try {
      r = await api.peerTargets({ peer_id: peer.id, base: initial.map(t => ({ node: t.node, iface: t.iface })), add, address,
        remove: removed.map(t => ({ node: t.node, iface: t.iface })), ...(sheetKey ? { pubkey: sheetKey } : {}), ...(fresh && keyedAdd ? { psk: fresh.psk } : {}) });
    } catch (e) { r = { ok: false, error: (e && e.message) || "" }; }
    setBusy(false);
    // The key is decided by the answer, the QR by the address: a config is filed, and a minted key kept, exactly when the peer the
    // panel answered with holds that key (k6c F18 — a lost answer's retry is answered with the peer as it stands). "changed" carries
    // the peer too: an earlier Deploy whose answer was lost may have taken this sheet's key before the draft changed, and that key is
    // kept even though this Deploy is refused — the sheet that reopens has no other copy of it. Its QR configs go into the session
    // (whatever store_configs is, F49), built from the peer the panel answered with, not this draft: the earlier lost Deploy may have
    // written another one (F56). The key is published to the user the answer names (F50), once it has been (F57: a failed publish is
    // tried again by the next Deploy; a skipped unlock is queued by subPublishOrPrompt itself).
    const held = (r.data && r.data.pubkey) || "";
    const keep = fresh && held === fresh.keys.pub;
    if (keep) {
      for (const t of r.data.targets || []) { const m = Store.ifaceMeta(t.node, t.iface);
        if (m && !isSelfContainedKind(targetType(t))) (Store.sessionConfigs[held] = Store.sessionConfigs[held] || {})[tkey(t.node, t.iface)] = clientConf(r.data, t, m, fresh.keys.priv, fresh.psk); }
    } else if (r.ok && held && confs[held]) Object.assign(Store.sessionConfigs[held] = Store.sessionConfigs[held] || {}, confs[held]);
    // kept as a new peer's key is. A locked vault asks first, in a sheet over this one that closes before this one does.
    if (keep && !fresh.kept) { if (!(await subPublishOrPrompt(r.data.user_id || null, peer.id, fresh.keys.priv, fresh.psk))) fresh.kept = true; }
    if (!r.ok) {
      // refused → nothing was written, every reason said; changed / key_changed → the panel's "reopen it"; a lost answer → the
      // error, and Deploy again is safe (the panel answers a change already made as done).
      setMsg({ k: "err", t: r.code === "refused" ? T("Nothing was changed: {v1}", { v1: (r.fails || []).map(failText).join(", ") })
        : T("Error: {v1}", { v1: srvText(r) || r.code || T("Failed") }) });
      return false;
    }
    toast(T("Connections updated."), "ok"); await Store.poll(); return true;
  };
  const save = () => {
    if (nochange) { back(); return; }
    if (badIp) return setMsg({ k: "err", t: T("A connection has an invalid address.") });
    if (chosen.length === 0) {                       // a peer must live on at least one interface — none left = delete it
      pushModal(html`<${ConfirmSheet} title=${T("Delete this device?")} confirmLabel=${T("Yes, delete")} danger=${true}
        body=${T("You've unchecked every interface, so there's nothing left to connect this device to — saving will completely delete it. Its access is revoked everywhere and its config / QR stops working. This action is irreversible. Are you sure you want to continue?")
          + (nets.length ? " " + T("{device} carries {nets} — everyone who reaches them through it loses access.", { device: netDev, nets: nets.join(", ") }) : "")}
        onConfirm=${async () => {
          if (peer.user_id != null) { const u = await api.peerUnassign({ peer_id: peer.id }); if (!u.ok) return setMsg({ k: "err", t: T("Delete failed: {v1}", { v1: srvText(u) || u.code || "" }) }); }
          const r = await api.peerDelete({ peer_id: peer.id });
          if (!r.ok) return setMsg({ k: "err", t: T("Delete failed: {v1}", { v1: srvText(r) || r.code || "" }) });
          closeModal(); back(); toast(T("Device deleted."), "ok"); await Store.poll();
        }}/>`);
      return;
    }
    if (removed.length || ipChanged.length) {
      const parts = [];
      if (removed.length) {
      const where = removed.map(t => Store.nodeName(t.node) + "/" + t.iface).join(", ");
      parts.push(removed.length > 1
        ? T("Remove the device from {v1} — those tunnels drop immediately and the client can no longer connect through them.", { v1: where })
        : T("Remove the device from {v1} — that tunnel drops immediately and the client can no longer connect through it.", { v1: where }));
      if (netsGone.length) parts.push(T("{device} stops carrying {nets} on {where} — everyone who reaches them there loses access.",
        { device: netDev, nets: nets.join(", "), where: [...new Set(netsGone.map(t => Store.nodeName(t.node)))].join(", ") }));
    }
      if (ipChanged.length) {
      const where = ipChanged.map(c => Store.nodeName(c.node) + "/" + c.iface).join(", ");
      parts.push(ipChanged.length > 1
        ? T("Change the device's address on {v1} — the config / QR already handed out for those interfaces stops connecting, so you'll need to re-issue and re-distribute them.", { v1: where })
        : T("Change the device's address on {v1} — the config / QR already handed out for that interface stops connecting, so you'll need to re-issue and re-distribute it.", { v1: where }));
    }
      const title = removed.length && ipChanged.length ? T("Apply these changes?")
        : removed.length ? T("Remove from {v1}?", { v1: plural(removed.length, "interface") })
        : T("Change {v1}?", { v1: plural(ipChanged.length, "address") });
      pushModal(html`<${ConfirmSheet} title=${title} confirmLabel=${T("Save changes")} danger=${true} body=${parts.join(" ") + " " + T("This can't be undone.")}
        note=${ipChanged.length ? html`<${SubAutoNote}/>` : null}
        onConfirm=${async () => { if (await doSave()) { closeModal(); back(); } }}/>`);
    } else doSave().then(ok => { if (ok) back(); });
  };

  return html`<${Sheet} title=${T("Device connections")} width=${620} onClose=${back} onBack=${child ? back : null} subject=${{ kind: "peer", id: peer.id }}
    foot=${footRow({ onCancel: back, actionCls: "btn " + (chosen.length === 0 ? "btn-danger" : "btn-primary"), disabled: busy || !confLoaded || nochange, onAction: save, action: chosen.length === 0 ? T("Delete device") : ((removed.length || ipChanged.length) ? T("Save changes") : T("Save")) })}>
    ${!confLoaded ? html`<div class="loading"><span class="spin"></span>${T("loading config…")}</div>`
      : html`<${Fragment}>
        ${/* ⚠️ NO ADVICE TO ROTATE HERE. A locked vault, a failed read, an interface gone and a key really lost all reach this line
              with no config, and rotating breaks a working client in every one but the last. Saving loses nothing (the peer's
              blob covers a new target), and the next step is the QR card's: it tells a locked vault, a failed read and a
              sealed config apart. A keyless target has no key or QR to miss, and a peer with no key yet gets one on Save. */""}
        ${added.some(c => !isSelfContainedKind(kindFor(c))) && !srcConf && !freshKey.current && peer.pubkey ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Store.storeConfigs
            ? T("This device's private key isn't available here, so new connections get the same key + PSK but a fresh QR / config can't be generated.")
            : T("store_configs is off, so the client's private key isn't kept — new connections get the same key + PSK, but a fresh QR can't be shown.")}</span></div>` : null}
        <div class="field"><label>${T("label|Connections")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— check to connect, uncheck to remove")}</span></label>
          <${TargetPicker} initial=${initial} pubPeer=${peer} onChange=${setChosen}/></div>
        ${limGone.length ? html`<div class="notice warn"><${Ic} i="gauge"/><span>${limGone.length === 1
            ? T("Removing {target} removes its own speed limit. Added again, it starts without one.", { target: limGone[0].iface + " · " + Store.nodeName(limGone[0].node) })
            : T("Removing {targets} removes their own speed limits. Added again, they start without one.", { targets: limGone.map(t => t.iface + " · " + Store.nodeName(t.node)).join(", ") })}</span></div>` : null}
        ${portsGone.length ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Open ports that close with this: {list}.", { list: portsGone.map(r => r.port + " · " + Store.nodeName(r.node)).join(", ") })}</span></div>` : null}
        ${netsAdded ? html`<div class="notice warn"><${Ic} i="network"/><span>${peer.share
            ? T("{device} carries {nets}. On a node you add, they're carried there too — for the same people as now.", { device: netDev, nets: nets.join(", ") })
            : T("{device} carries {nets}. On a node you add, they're carried there too, and every device on that node can reach them. Open Networks to limit who.", { device: netDev, nets: nets.join(", ") })}</span></div>` : null}
        ${netsMove.length ? html`<div class="notice warn"><${Ic} i="network"/><span>${T("Its networks on {list} go through the WireGuard / AmneziaWG connection as soon as it is added: nobody reaches them until the device has connected with that config.",
          { list: netsMove.map(n => Store.nodeName(n)).join(", ") })}</span></div>` : null}
        ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
      </>`}
  <//>`;
}

// Edit a peer's client-config settings (DNS / MTU / keepalive / AllowedIPs) and re-issue
// the config for every target. The private key only lives in the existing config, so this
// rebuilds from it — available right after creation, or whenever store_configs is on.
// (Address / interface / server are deployment moves — use copy + remove for those.)
// Read-only peer view: all the peer's info + actions (edit / unassign|delete / close).
export function openPeerView(pid, node, iface, child) { (child ? pushModal : openModal)(html`<${PeerViewSheet} pid=${pid} node=${node} iface=${iface}/>`); }
export function PeerViewSheet({ pid, node, iface }) {
  useStore();
  const p = Store.peer(pid);
  const depsOrdered = useStableOrder(p ? p.targets : []);   // frozen at open — toggling ★ won't re-shuffle the cards
  if (!p) return html`<${Sheet} title=${T("sheet|Device")} foot=${html`<button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button>`}><div class="empty"><b>${T("Device not found")}</b>${T("It may have been removed.")}</div><//>`;
  const u = p.user_id ? Store.user(p.user_id) : null;
  // Editing is peer-WIDE (keys, AmneziaWG params, DNS, address apply to every deployment), so it's locked while any
  // deployment is on a missing (dangling) or misconfigured (broken) interface — a change there can't reach that
  // deployment and would leave the peer inconsistent. The operator must Restore/Fix the interface, or drop it from Targets.
  const editLocked = p.targets.some(t => t.status === "dangling" || t.status === "broken");
  // Same status treatment as the peer QR modal: in a subscription → subscription status in the header (right) + the
  // peer's own status on a line under it; not in a subscription → the peer's own status takes the header slot.
  const headExtra = u ? html`<${SubStatusLine} user=${u} pos="hr"/>` : html`<${PeerStatusLine} peer=${p} pos="hr"/>`;
  // ⚠️ MEASURED in Russian, the tight case: Close · QR · Connections · Edit · Block/Unblock · Unassign/Delete need 679px of
  // footer with the 16px spacer (Unblock the widest; «Подключения» since item 25, re-measured 2026-12-01: 39px to spare at 760), so at
  // 640 the last button fell to a second row. A 722px sheet is the least that holds one row; 760 also keeps the traffic block's tabs
  // and a custom window's two dates on the Traffic line (the peer, user and group windows share that width). A narrower window still
  // wraps (the sheet caps itself at calc(100vw - 32px)).
  return html`<${Sheet} title=${p.title || (u ? u.name : T("Unassigned device"))} width=${760} headExtra=${headExtra} subject=${{ kind: "peer", id: pid }}
    foot=${html`<${Fragment}>
      <button class="btn btn-ghost btn-dismiss m-pvclose" onClick=${closeModal}>${T("Close")}</button><span class="grow"></span>
      <button class="btn btn-ghost" onClick=${() => openPeerConfigs(p, { child: true })}><${Ic} i="qr"/>QR</button>
      <button class="btn btn-ghost" onClick=${() => openAddTarget(p)}><${Ic} i="copy"/> ${T("label|Connections")}</button>
      ${editLocked
        ? html`<button class="btn btn-ghost" disabled title=${T("Fix or remove the problem interface first — see the note above")}><${Ic} i="pencil"/> ${T("Edit")}</button>`
        : html`<button class="btn btn-ghost" onClick=${() => openEditPeer(p, node && iface ? { node, iface } : null)}><${Ic} i="pencil"/> ${T("Edit")}</button>`}
      ${peerBlockBtn(p)}
      ${p.unassigned ? html`<button class="btn btn-danger" onClick=${() => confirmDeletePeer(p, null, true)}>${T("Delete")}</button>`
        : html`<button class="btn btn-danger" onClick=${() => confirmUnassign(p)}>${T("Unassign")}</button>`}
      ${/* a phone: the device's keys from its view, amber as everywhere (operator, 2026-10-29) */""}
      ${isMobile() && !rotateParts(p).none ? html`<button class="btn btn-warn m-pvrot" onClick=${() => rotateOnePeerKeys(p)}><${Ic} i="key"/> ${rotateOneLabel(p)}</button>` : null}<//>`}>
    ${u ? html`<${PeerStatusLine} peer=${p} pos="bar"/>` : null}
    <div class="pv-head">
      <div class="pv-id"><div class="pv-sub">${u ? html`<a class="pv-user" href="#/users" onClick=${e => { e.preventDefault(); closeModal(); revealUser(u.id); }}>${u.name}</a>`
          : html`<${UserCombo} onPick=${uid => assignPeer(p, uid)} placeholder=${T("Assign to a user…")}/>`}</div></div>
      ${(p.routes || []).length && p.targets.some(netsCapable) ? html`<${NetworksBadge} peer=${p}/>` : null}
      ${badgeWithReason(p.unassigned ? "unassigned" : p.status, p.reason)}</div>
    <div class="lbl" style="margin:16px 2px 4px">${T("Connections · {n}", { n: p.targets.length })}</div>
    <div class="pv-deps">${depsOrdered.map(t => {
      const obs = t.observed;
      const xfer = tgtXfer(t);            // wire counters for wg/awg, per-password byte deltas for a keyless server
      const proto = targetType(t);
      return html`<div class=${"pv-dep" + (node === t.node && iface === t.iface ? " hl" : "")} key=${tkey(t.node, t.iface)}>
        <div class="pv-dep-top">${peerUncategorised(t) && t.status !== "blocked" && t.status !== "faulty"
          // same treatment as the grid and the QR card: the status word goes amber with a warning triangle and
          // the bubble explains, rather than a green pill that says everything is fine about a peer whose
          // traffic is not being category-routed.
          ? uncatPop(html`<span class="badge b-uncat ic"><${Ic} i="warn"/>${statusLabel(t.status)}</span>`)
          : badgeWithReason(t.status, t.status === "blocked" ? blockedReason(t.type) : statusReason(t.status))}
          <span class="tags">
            <${PubTag} peer=${p} src=${proto} label=${proto} dim=${!t.online} gen3=${tgt3(t)}/>
            ${turnEnabled() ? html`<${TargetFrontBadge} node=${t.node} iface=${t.iface} peer=${p} dim=${!t.online}/>` : null}
          </span>
          <span class="grow"></span>
          <${RoleToggle} peer=${p} t=${t}/>
          ${(() => { const gh = ghostIface(t.node, t.iface); return (gh && gh.ripe)
            ? html`<button class="btn btn-ghost gh" title=${T("Recreate this interface with a NEW key and rekey every device on it — clients re-import")} onClick=${() => openRecreateRekey(t.node, t.iface)}><${Ic} i="refresh"/> ${T("Recreate & rekey interface")}</button>`
            : t.restorable ? html`<button class="btn btn-ghost restore" title=${T("Recreate this missing interface with its original identity — recovers every device on it")} onClick=${() => confirmRestoreDeployment(p, t)}><${Ic} i="refresh"/> ${T("Restore interface")}</button>`
            : t.correctable ? html`<button class="btn btn-ghost correct" title=${T("Assign the next free in-subnet address ({ip} is out of range)", { ip: t.ip || "?" })} onClick=${() => confirmCorrectDeployment(p, t)}><${Ic} i="check"/> ${T("Fix address")}</button>` : null; })()}</div>
        <div class="pv-dep-grid">
          <span><span class="k">${T("col|Node")}</span> <span style=${"color:" + (Store.nodeColor(t.node) || "var(--ink)")}>${Store.nodeName(t.node)}</span></span>
          <span><span class="k">${T("col|Interface")}</span> ${t.iface}</span>
          ${/* A qWDTT instance running RAW gives the peer a SECOND address, on its own TUN — it holds both at
                once, so this sits BESIDE the wg address rather than replacing it. Absent for every other kind. */""}
          <span class=${t.raw_ip ? "pv-addr-raw" : ""}><span class="k">${T("col|Address")}</span> <span class="addr">${t.ip || "—"}</span>${t.raw_ip
            ? html` <span class="tg tg-raw" title=${T("This device's address on the RAW datapath — it holds both at once")}>RAW ${t.raw_ip}</span>`
            : null}</span>
          <span><span class="k">${T("col|Rate")}</span> ${rateCell(xfer ? xfer.rx_speed : 0, xfer ? xfer.tx_speed : 0)}<${HeldMark} peer=${p} t=${t}/></span>
          <span><span class="k">${T("col|Total")}</span> ${xferCell(...dlul(xfer ? xfer.rx_bytes : 0, xfer ? xfer.tx_bytes : 0))}</span>
          <span><span class="k">${T("col|Online")}</span> ${seen(tgtSeenAge(t))}</span>
          ${/* last, so the phone's nth-child layout of the six above holds; it spans the row, so "which group won" is never cut */""}
          <${LimitCell} peer=${p} t=${t}/>
        </div></div>`;
    })}</div>
    ${editLocked ? html`<div class="notice warn" style="margin-top:14px"><${Ic} i="warn"/><span>${T("Editing is off while a connection sits on a missing or misconfigured interface. A device edit (keys, AmneziaWG params, DNS, address) applies to every connection, so it would leave this device inconsistent. To edit it, either Restore / Fix the interface above, or open Connections and remove that interface from this device.")}</span></div>` : null}
    <${TrafficBlock} by="peer" id=${pid}/>
  <//>`;
}

// Read-only user view (O12): the user-level twin of the peer view — the user's graph over the shared window, and every
// device they held in it with what it carried while it was theirs. A device deleted or handed on stays in the list (and
// in the sum), so the list adds up to the Users grid's figure. Paged at 15, for a user with two devices or two hundred.
export function openUserView(uid, child) { (child ? pushModal : openModal)(html`<${UserViewSheet} uid=${uid}/>`); }
export function UserViewSheet({ uid }) {
  useStore();
  const [page, setPage] = useState(1);
  const u = Store.user(uid);
  const e = trafficTotals(trafficModalView);
  const d = e && e.data;
  const rows = ((d && d.rows.get(uid)) || []).slice().sort((a, b) => (b.rx + b.tx) - (a.rx + a.tx) || String(a.name).localeCompare(String(b.name)));
  // devices the user holds now but that carried nothing in the window still belong on the list
  const inRows = new Set(rows.map(r => r.id));
  const quiet = u ? Store.peersOfUser(uid).filter(p => !inRows.has(p.id)).map(p => ({ id: p.id, name: p.title || "", rx: 0, tx: 0, quiet: true })) : [];
  const all = rows.concat(quiet);
  const pages = Math.max(1, Math.ceil(all.length / LIST_PAGE));
  const pg = Math.min(page, pages);
  const gone = d ? goneDevices(uid, d) : 0;
  const status = r => {
    const p = Store.peer(r.id);
    if (!p) return html`<span class="tg tg-gone">${T("deleted")}</span>`;
    if (p.user_id !== uid) { const o = p.user_id ? Store.user(p.user_id) : null;
      return html`<span class="tg tg-gone" title=${T("Its traffic from before the handover is still this user's")}>${o ? T("now {v1}'s", { v1: o.name }) : T("unassigned")}</span>`; }
    return null;
  };
  const title = u ? u.name : (rows[0] && rows[0].owner_name) || T("Deleted user");
  return html`<${Sheet} title=${title} width=${760}
    foot=${html`<${Fragment}><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button><span class="grow"></span>
      ${u ? html`<button class="btn btn-ghost" onClick=${() => { closeModal(); openUserEdit(u); }}><${Ic} i="pencil"/> ${T("Edit user")}</button>` : null}<//>`}>
    <${TrafficBlock} by="user" id=${uid}/>
    <div class="lbl" style="margin:18px 2px 6px">${T("Devices · {n}", { n: all.length })}${gone ? html` <span class="faint">${T("({n} no longer theirs)", { n: gone })}</span>` : null}</div>
    ${!all.length ? html`<div class="empty"><b>${T("No devices yet")}</b>${T("Add a device for this user and its traffic appears here.")}</div>`
      : html`<div class="uv-list">${pageSlice(all, pg).map(r => {
        const p = Store.peer(r.id);
        const open = p ? () => openPeerView(r.id, null, null, true) : null;
        return html`<div class=${"uv-row" + (open ? " clk" : "")} key=${r.id} onClick=${open}>
          <span class="uv-nm">${(p && p.title) || r.name || html`<span class="faint">${T("Untitled")}</span>`}${status(r)}</span>
          <span class="u-total">${xferCell(...dlul(r.rx || 0, r.tx || 0))}</span>
        </div>`; })}</div>
        <${ListPager} page=${pg} setPage=${setPage} total=${all.length}/>`}
  <//>`;
}

// Read-only group view: the group's graph (its members' slots added together) over the windows' own window, and each member
// with what they carried in it — the list adds up to the figure above. A member opens their own view. Paged like the devices.
// child: over the sheet it was opened from (the group editor's Traffic on a phone), which stays under it with its edits and comes
// back when this closes — openModal replaced the editor and its unsaved changes with no question (review F53). Its Edit group is
// then that editor itself: a second one pushed over it brought the stale one back after a save (F65).
export function openGroupView(gid, child) { (child ? pushModal : openModal)(html`<${GroupViewSheet} gid=${gid} child=${!!child}/>`); }
export function GroupViewSheet({ gid, child }) {
  useStore();
  const [page, setPage] = useState(1);
  const g = Store.group(gid);
  const e = trafficTotals(trafficModalView);
  const d = e && e.data;
  const rows = (g ? g.users : []).map(uid => { const a = d && d.user.get(uid); return { uid, name: (Store.user(uid) || {}).name || "", rx: a ? a.rx : 0, tx: a ? a.tx : 0 }; })
    .sort((a, b) => (b.rx + b.tx) - (a.rx + a.tx) || a.name.localeCompare(b.name));
  const pages = Math.max(1, Math.ceil(rows.length / LIST_PAGE));
  const pg = Math.min(page, pages);
  return html`<${Sheet} title=${g ? g.name : T("Deleted group")} width=${760} 
    foot=${html`<${Fragment}><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button><span class="grow"></span>
      ${g ? html`<button class="btn btn-ghost" onClick=${() => { closeModal(); if (!child) openGroup(gid); }}><${Ic} i="pencil"/> ${T("Edit group")}</button>` : null}<//>`}>
    ${g ? html`<${Fragment}>
      <${TrafficBlock} by="group" id=${gid}/>
      <div class="lbl" style="margin:18px 2px 6px">${T("Members · {n}", { n: rows.length })}</div>
      ${!rows.length ? html`<div class="empty"><b>${T("No members yet")}</b>${T("Add people to this group and their traffic appears here.")}</div>`
        : html`<div class="uv-list">${pageSlice(rows, pg).map(r => html`<div class="uv-row clk" key=${r.uid} onClick=${() => openUserView(r.uid, true)}>
            <span class="uv-nm">${r.name || html`<span class="faint">${T("Untitled")}</span>`}</span>
            <span class="u-total">${xferCell(...dlul(r.rx, r.tx))}</span>
          </div>`)}</div>
          <${ListPager} page=${pg} setPage=${setPage} total=${rows.length}/>`}
    <//>` : html`<div class="empty"><b>${T("This group was deleted")}</b></div>`}
  <//>`;
}

// Edit a peer: title (peer-wide), the focused target's address, and the client-config settings
// (DNS/MTU/keepalive/AllowedIPs, applied to every target with a known config). Also offers copy
// → another interface and key rotation (keeps the PSK). `focus` = the {node,iface} to edit IP for.
// `done` = where Cancel / Save returns to (reopen the peer view when edit came from it, else close).
export function openEditPeer(peer, focus, done, flash) {
  const child = modalDepth() > 0;   // opened from another modal (peer view) → child; closing pops back to it
  (child ? pushModal : openModal)(html`<${EditPeerSheet} peer=${peer} focus=${focus} done=${done || closeModal} flash=${flash} child=${child}/>`);
}
// Edit device's address fields against the live deployments (see EditPeerSheet): a new one gets a field, an untouched one follows
// the live address, one typed in (`typed`, a Set of keys) is kept while it differs from the live address — a revert to the
// opening address after a move elsewhere included (verify F11) — and follows again once they are equal. Equal the way Save reads
// a field (ipNorm: trimmed, no /32 — verify F18). Exported for the gate (spa_limits_selftest [10]).
export const ipNorm = v => String(v || "").trim().split("/")[0];
export function followIps(prev, targets, typed) {
  const next = { ...prev }; let ch = false;
  for (const t of targets || []) {
    const k = tkey(t.node, t.iface), ip = ipNorm(t.ip);
    if (!(k in next)) { next[k] = ip; ch = true; }
    else if (typed.has(k)) { if (ipNorm(next[k]) === ip) typed.delete(k); }
    else if (ipNorm(next[k]) !== ip) { next[k] = ip; ch = true; }   // the same address half-typed ("10.0.0.5/") is left alone (F24)
  }
  return ch ? next : prev;
}
// A keystroke in a field: typed only while it differs from the live address — a character typed and deleted again leaves it
// untouched, so a Fix address from the sheet is still followed (verify F19: Save sent the old address back, undoing it).
export function markIpTyped(typed, k, v, liveIp) { if (ipNorm(v) === ipNorm(liveIp)) typed.delete(k); else typed.add(k); }
export function EditPeerSheet({ peer, focus, done, flash, child }) {
  done = done || closeModal;
  useStore();                                        // re-render on poll so a target added via the Targets sheet shows up live
  const live = Store.peer(peer.id) || peer;          // LIVE peer (the `peer` prop is a snapshot from open) — used for the target list
  const targetsOrdered = useStableOrder(live.targets);   // frozen at open — the primary ★ won't re-shuffle rows mid-edit
  const [title, setTitle] = useState(peer.title || "");
  const [ips, setIps] = useState(() => Object.fromEntries(live.targets.map(t => [tkey(t.node, t.iface), ipNorm(t.ip)])));
  const ipTyped = useRef(new Set());                 // the fields typed in here whose value has not landed live yet
  // A newly-added target appears live → give it an IP field. ⚠️ AN ADDRESS MOVED ELSEWHERE (Fix address from this sheet, a
  // Restore, another tab) is followed while its field is untouched: the field kept the old one, so Save sent it back — undoing
  // the fix — and the close guard (the Save gate since limits-f14raw) asked about an edit nobody made. "Untouched" is a fact,
  // never guessed from values (verify F8/F11): typed in here and not yet live is kept, a revert to the opening address included;
  // once the live address equals what was typed, the edit has landed and the field follows again.
  useEffect(() => { setIps(prev => followIps(prev, live.targets, ipTyped.current)); },
    [live.targets.map(t => tkey(t.node, t.iface) + "=" + (t.ip || "")).join(",")]);
  const setIpFor = (k, v) => {
    const t = (live.targets || []).find(x => tkey(x.node, x.iface) === k);
    markIpTyped(ipTyped.current, k, v, t ? t.ip : null); setIps(m => ({ ...m, [k]: v }));
  };
  const [loaded, setLoaded] = useState(false);
  const [confs, setConfs] = useState({});            // "node|iface" -> conf text (those we can rebuild)
  // "node|iface" -> {dns,mtu,keepalive,allowed} for THAT deployment. Was one set for the whole peer, which
  // stopped being expressible once a peer could span kinds — see TargetSettingsSheet.
  const [topts, setTopts] = useState({});
  const setOptsFor = (k, v) => setTopts(m => ({ ...m, [k]: v }));
  const [userId, setUserId] = useState(peer.user_id || "");   // staged owner (applied on Save for an unassigned peer)
  const [priv, setPriv] = useState(peer.private === true);
  const [router, setRouter] = useState(peer.router === true);   // several devices behind this address (S11b)
  const [expDate, setExpDate] = useState(expiryInputVal(peer.ownExpiry || 0));   // this peer's OWN expiry (blank = inherit the subscription's)
  const lim = useLimit(peer.limits);                // the device's own speed limit (docs/LIMITS-PLAN.md §3.4)
  const vol = useVolume(peer.volume);               // …and its own volume limit (§3.5)
  const caps = useCsqttCaps(live);                  // its streams and connections on csqtt servers (csqtt-owner.js)
  const [tlims, setTlims] = useState({});           // "node|iface" -> a deployment's own limit as staged by its gauge (R7); absent = as stored
  const tlimChanged = t => { const k = tkey(t.node, t.iface); return k in tlims && !limSame(tlims[k], t.limits); };
  const [msg, setMsg] = useState(flash || null); const [busy, setBusy] = useState(false);
  const [orig, setOrig] = useState(null);          // the loaded config values — Save stays off until one differs
  const [rotating, setRotating] = useState(false); // Rotate in flight → the button disables + says so
  // reopening THIS sheet with a new flash (e.g. rotate: orange "Rotating…" → green "Keys rotated")
  // reuses the instance, so the useState initial above is ignored — sync the prop into state.
  useEffect(() => { if (flash) setMsg(flash); }, [flash]);

  useEffect(() => {
    let ok = true;
    (async () => {
      const found = {};
      // LIVE pubkey, not the `peer` prop's: a Rotate mints a new keypair and stores the config under the NEW
      // pubkey while the prop stays the snapshot from when the sheet opened. Looking it up by the stale key found
      // nothing, so the sheet kept saying "the client's private key isn't available" even after a good rotate.
      const _pk = (live && live.pubkey) || peer.pubkey;
      for (const t of (live.targets || peer.targets)) { const c = await getConfig(_pk, t.node, t.iface); if (c) found[tkey(t.node, t.iface)] = c; }
      if (!ok) return;
      setConfs(found); setLoaded(true);
      // Each deployment's own config is the source of its own fields. The old code read ONE config (the focused
      // target's, else whichever came first) and applied its values to every target on Save — so opening the
      // sheet on one interface and saving quietly pushed that interface's DNS/MTU onto all the others.
      const seed = {};
      for (const k of Object.keys(found)) { const c = parseFullConf(found[k]);
        seed[k] = { dns: (c.dns || []).join(", "), mtu: String(c.mtu), keepalive: String(c.keepalive), allowed: c.allowed }; }
      setTopts(seed); setOrig(seed);   // baseline for the "anything changed?" Save gate
    })();
    return () => { ok = false; };
  }, [peer.id, live && live.pubkey, Store.configEpoch]);   // LIVE pubkey / epoch change (e.g. after Rotate) re-reads the now-available config

  const editable = Object.keys(confs).length;
  // Never a csqtt / WDTT deployment: its server mints the address and the live one is the read-back, keyed by the access
  // password — a Rotate blanks it until the next sync, which nobody edited, and the panel refuses an address there.
  const ipChangedFor = t => { if (isSelfContainedKind(targetType(t))) return false; const v = ipNorm(ips[tkey(t.node, t.iface)]); return !!v && v !== ipNorm(t.ip); };   // read as Save sends it
  const ipBadFor = t => { const v = ipNorm(ips[tkey(t.node, t.iface)]); return !!v && !V.ipv4(v); };
  const anyIpBad = peer.targets.some(ipBadFor);
  const optsErr = Object.keys(topts).map(k => { const e = configErrors(topts[k]); const f = Object.keys(e)[0];
    return f ? { k, msg: T("{v1}: {v2}", { v1: k.split("|")[1], v2: e[f] }) } : null; }).find(Boolean);
  const optsChanged = k => !!orig && !!orig[k] && JSON.stringify(topts[k]) !== JSON.stringify(orig[k]);
  // Save is only offered when something would actually change — otherwise it rewrites the peer with identical
  // values (and, for a user change, walks the operator into a confirm for a no-op).
  const _dirty = (title.trim() !== (peer.title || "").trim())
    || (priv !== (peer.private === true))          // ⚠️ or Save stays disabled: this sheet computes dirty from its OWN
    || (router !== (peer.router === true))
    || ((userId || "") !== (peer.user_id || ""))   //    fields, it does not watch input events
    || (expDate !== expiryInputVal(peer.ownExpiry || 0))
    || (live.targets || []).some(ipChangedFor)
    || Object.keys(topts).some(optsChanged)
    || caps.changed || lim.changed || vol.changed || (live.targets || []).some(tlimChanged);
  const ownerExp = userId ? +(((Store.recon.users || []).find(u => u.id === userId) || {}).expiry || 0) : 0;
  const save = async () => {
    if (anyIpBad) return setMsg({ k: "err", t: T("Each address must be a valid IPv4.") });
    if (optsErr) return setMsg({ k: "err", t: optsErr.msg });
    const expSec = expiryWithin(expDate, ownerExp);
    // A peer can't outlive its subscription (the server enforces it too — check here for a clean message).
    if (expSec && ownerExp && expSec > ownerExp) return setMsg({ k: "err", t: T("Expiry can't be later than the subscription's (") + fmtDate(ownerExp) + ")." });
    const limits = lim.changed ? lim.take() : undefined;   // the field shows why when it does not parse
    const volume = vol.changed ? vol.take() : undefined;
    if (limits === null || volume === null) return;
    if (!caps.body) return setMsg({ k: "err", t: caps.errS || caps.errD });
    // Given to somebody for the first time it keeps its key, and its bindings with it. Taken from somebody it gets a new key, but only after
    // the question that follows: until then what is set here holds for the one who has it.
    return askBindShift(peerShift(live, caps, peer.user_id || userId || null), () => write(expSec, limits, volume));
  };
  const write = async (expSec, limits, volume) => {
    setBusy(true); setMsg({ k: "work", t: T("saving…") });
    let fails = 0, limErr = "";   // a refused limit keeps the sheet open with the panel's reason (everything else is saved)
    try {
      if (title.trim() !== (peer.title || "")) {
        const r = await api.peerUpdate({ peer_id: peer.id, title: title.trim() }); if (!r.ok) fails++;
      }
      if (expSec !== (peer.ownExpiry || 0)) {   // this peer's own expiry date (independent of the subscription's)
        const r = await api.peerUpdate({ peer_id: peer.id, expiry: expSec }); if (!r.ok) { fails++; if (r.error) setMsg({ k: "err", t: srvText(r) }); }
      }
      if (priv !== (peer.private === true)) {
        const r = await api.peerUpdate({ peer_id: peer.id, private: priv }); if (!r.ok) fails++;
      }
      if (router !== (peer.router === true)) {
        const r = await api.peerUpdate({ peer_id: peer.id, router }); if (!r.ok) fails++;
      }
      if (limits || volume) {                        // the device's own speed and volume limits; {} clears one
        const r = await api.peerUpdate({ peer_id: peer.id, ...(limits ? { limits } : {}), ...(volume ? { volume } : {}) });
        if (!r.ok) limErr = srvText(r) || T("A limit wasn't saved.");
      }
      if (caps.changed) {
        const r = await api.peerUpdate({ peer_id: peer.id, ...caps.body });
        if (!r.ok) limErr = srvText(r) || T("A limit wasn't saved.");
      }
      for (const t of (live.targets || peer.targets)) {   // a deployment's own limit: update-target is its only door (R7)
        if (!tlimChanged(t)) continue;
        const r = await api.peerUpdateTarget({ peer_id: peer.id, node: t.node, iface: t.iface, limits: tlims[tkey(t.node, t.iface)] });
        if (!r.ok) limErr = srvText(r) || T("A limit wasn't saved.");
      }
      // persist the roster copy of the non-secret overrides (custom DNS/MTU/AllowedIPs/keepalive), so a
      // blob-only render (encrypted store / the sub page) reproduces this peer's config faithfully. Written
      // per DEPLOYMENT now: each target carries its own, and the peer-wide block stays only as the fallback
      // for peers written before per-target settings existed.
      for (const t of (live.targets || peer.targets)) {
        const k = tkey(t.node, t.iface);
        if (!topts[k] || !optsChanged(k)) continue;
        const ovNew = configOverrides(topts[k], Store.ifaceMeta(t.node, t.iface));
        const r = await api.peerUpdateTarget({ peer_id: peer.id, node: t.node, iface: t.iface, overrides: ovNew });
        if (!r.ok) fails++;
      }
      // staged assignment of a previously-unassigned peer — keep the key, just set the owner
      if (peer.unassigned && userId && userId !== (peer.user_id || "")) {
        const r = await api.peerUpdate({ peer_id: peer.id, user_id: userId }); if (!r.ok) fails++;
      }
      // rebuild + persist each target's config; any target whose address changed moves on its iface
      for (const t of (live.targets || peer.targets)) {
        const k = tkey(t.node, t.iface); const cur = confs[k];
        const changed = ipChangedFor(t);
        const newIP = ipNorm(ips[k]);   // the one reading of a field: the Save gate, the follow and Save agree (F26)
        if (!cur) {                                  // no config to rebuild — a keyed deployment's IP can still move (a keyless one's is never `changed`)
          if (changed) { const r = await api.peerUpdateTarget({ peer_id: peer.id, node: t.node, iface: t.iface, ip: newIP }); if (!r.ok) fails++; }
          continue;
        }
        const s = parseFullConf(cur);
        const o = topts[k] || { dns: (s.dns || []).join(", "), mtu: String(s.mtu), keepalive: String(s.keepalive), allowed: s.allowed };
        const addr = (changed ? newIP : (s.address || "").split("/")[0]) + "/32";
        const conf = buildConf({ privkey: s.privkey, address: addr, dns: String(o.dns).split(",").map(x => x.trim()).filter(Boolean), mtu: (String(o.mtu).trim() || 1280), awg_params: s.awg_params, server_pubkey: s.server_pubkey, psk: s.psk, endpoint: s.endpoint, allowed: (String(o.allowed).trim() || "0.0.0.0/0, ::/0"), keepalive: String(o.keepalive).trim() });
        (Store.sessionConfigs[peer.pubkey] = Store.sessionConfigs[peer.pubkey] || {})[k] = conf;
        // No plaintext to the server: the address moves via the roster, and the DNS/MTU/AllowedIPs edits are
        // persisted as roster overrides (the peerUpdate above); the key is unchanged, so the blob still holds it.
        if (changed) { const r = await api.peerUpdateTarget({ peer_id: peer.id, node: t.node, iface: t.iface, ip: newIP }); if (!r.ok) fails++; }
      }
    } catch (e) { setBusy(false); return setMsg({ k: "err", t: String(e.message || e) }); }
    setBusy(false); Store.configEpoch++;
    if (limErr) { await Store.poll(); return setMsg({ k: "err", t: limErr }); }
    // an already-assigned peer changing owner is destructive (keys rotate) — confirm it now, on
    // Save (so cancelling keeps the previous owner). Title/config above are already persisted.
    const oldUid = peer.user_id || "", newUid = userId || "";
    if (oldUid && newUid !== oldUid) {
      await Store.poll();
      const fresh = (Store.recon.peers.find(x => x.id === peer.id)) || peer;
      return newUid ? confirmReassign(fresh, newUid) : confirmUnassign(fresh);   // stacks over this sheet; Cancel pops back
    }
    toast(fails ? T("Saved (some changes couldn't be persisted).") : T("Device updated."), fails ? "info" : "ok");
    done(); await Store.poll();
  };

  // A peer can hold a MIX of kinds, so "is this a WDTT peer?" is no longer one question with one answer.
  // What each control actually needs is narrower: does this peer HAVE a wdtt deployment (→ offer Rotate link),
  // a csqtt one, and does it have any KEYED deployment at all (→ offer Rotate keys / QR). The old `isKeyless`
  // read "has any keyless deployment", which on a mixed peer hid its WireGuard addresses and its QR.
  const { hasWdtt, hasCsqtt, hasKeyed } = rotateParts(peer);   // the live peer's, one copy with the phone's Rotate (review F72)
  const isKeyless = !hasKeyed;   // EVERY deployment is self-contained: panel-owned password, no browser keypair
  const isWdttPeer = hasWdtt, isCsqttPeer = hasCsqtt;   // (rotate-link wording below)
  const rotate = () => {
    // A MIXED peer holds several independent credentials — a keypair for its wg/awg deployments and one access
    // password per keyless kind — so rotating it means rotating all of them, cumulatively (the same shape the
    // bulk rotate in peer-actions.js uses). The single-kind cases below are what that reduces to.
    if (hasKeyed && (hasWdtt || hasCsqtt)) {
      openConfirm({ title: T("Rotate credentials"), confirmLabel: T("Rotate credentials"), warn: true,
        body: T("This device holds several credentials — a WireGuard keypair and an access password per turn server. All of them are replaced: every config, QR and link this device already handed out stops working and must be re-imported."),
        onConfirm: () => {
          setRotating(true);
          (async () => {
            try {
              if (hasCsqtt) await api.csqttPeerRotate({ peer_id: peer.id });
              if (hasWdtt) await api.wdttPeerRotate({ peer_id: peer.id });
              await rotatePeerKeys(peer);   // LAST: this changes the pubkey, and the two above address by id
              await Store.poll();
              const re = Store.rowErrors["peer:" + peer.id];
              toast(re ? (re.msg || T("Rotate failed.")) : T("Credentials rotated — send the user their new QR and links; the old ones no longer work."), re ? "err" : "ok");
            } catch (e) { toast(T("Rotate failed."), "err"); }
            finally { setRotating(false); }
          })();
        } });
      return;
    }
    if (isKeyless) {   // keyless turn peer: no browser keypair — rotate the panel-owned access password (revokes the old link)
      // Called ON the api object, never pulled off it: these are shorthand methods that do `this.post(...)`, so a
      // detached reference loses `this` and the call throws SYNCHRONOUSLY — before .then/.catch are attached, so
      // the catch never runs, the button sits on "Rotating link…" for ever and the request never leaves the
      // browser. The password was never rotated either, so retrying the same button looked equally dead.
      const rotateApi = b => (isCsqttPeer ? api.csqttPeerRotate(b) : api.wdttPeerRotate(b));
      openConfirm({ title: T("Rotate link"), confirmLabel: T("Rotate link"), warn: true,
        body: isCsqttPeer
          ? T("A fresh access password is generated. The current csqtt link stops working — send the user their new link (from the subscription page) to re-import.")
          : T("A fresh access password is generated. The current WDTT link stops working — send the user their new link (from the subscription page) to re-import."),
        // try/finally, not .catch: a .catch only runs on a REJECTED promise, so anything that throws before one
        // exists leaves the button stuck. finally clears it whatever happened — and the operator is told, rather
        // than left watching a disabled button that will never change.
        // Deliberately NOT an async onConfirm: ConfirmSheet awaits it, which would hold the dialog open for the
        // whole request. The design here (and on the keypair path below) is that the confirm closes at once and
        // the BUTTON carries the progress. So: fire-and-forget, but with the clearing guaranteed on all three
        // routes out — a synchronous throw, a rejection, and success. `.catch` alone covered only the middle one.
        onConfirm: () => {
          setRotating(true);
          try {
            rotateApi({ peer_id: peer.id })
              .then(async r => {
                await Store.poll();
                toast(r && r.ok ? T("Link rotated — the old one no longer works.") : (srvText(r) || T("Rotate failed.")),
                      r && r.ok ? "ok" : "err");
              })
              .catch(() => toast(T("Rotate failed."), "err"))
              .finally(() => setRotating(false));
          } catch (e) {
            setRotating(false);
            toast(T("Rotate failed."), "err");
          }
        } });
      return;
    }
    openConfirm({ title: T("Rotate keys"), confirmLabel: T("Rotate keys"), warn: true,
      body: T("A fresh keypair and preshared key are generated. The current config stops working — you'll need to send out the fresh QR / config to re-import. Useful if a config may have leaked."),
      onConfirm: () => {
        // confirm pops back to the edit sheet (its parent); the rotate runs and reports via a toast. The button
        // reads "Rotating keys…" meanwhile, and the poll refreshes the LIVE pubkey — which re-runs the config
        // load, clearing the "private key isn't available" notice and filling in the real form fields.
        setRotating(true);
        rotatePeerKeys(peer).then(async () => {
          await Store.poll();
          setRotating(false);
          const re = Store.rowErrors["peer:" + peer.id];
          toast(re ? (re.msg || T("Rotate failed.")) : T("Keys rotated — send the user the new QR / config; the old one no longer works."), re ? "err" : "ok");
        }).catch(() => setRotating(false));
      } });
  };

  // A dangling / broken deployment replaces "Rotate keys" with its fix (Restore recreates the missing
  // interface; Correct reassigns an in-subnet IP) — targeting the deployment the edit is focused on, or the
  // first problem deployment when it's not target-scoped. Otherwise the normal Rotate-keys button shows.
  const _rp = Store.peer(peer.id) || peer;
  const _isGhostT = t => { const g = t && ghostIface(t.node, t.iface); return !!(g && g.ripe); };
  const _fixT = (focus && (_rp.targets || []).find(t => t.node === focus.node && t.iface === focus.iface))
             || (_rp.targets || []).find(t => t.restorable || t.correctable || _isGhostT(t)) || null;
  const fixBtn = _isGhostT(_fixT)
    ? html`<button class="btn btn-ghost gh" onClick=${() => openRecreateRekey(_fixT.node, _fixT.iface)}><${Ic} i="refresh"/> ${T("Recreate & rekey interface")}</button>`
    : (_fixT && _fixT.restorable)
      ? html`<button class="btn btn-ghost restore" onClick=${() => confirmRestoreDeployment(_rp, _fixT)}><${Ic} i="refresh"/> ${T("Restore interface")}</button>`
      : (_fixT && _fixT.correctable)
        ? html`<button class="btn btn-ghost correct" onClick=${() => confirmCorrectDeployment(_rp, _fixT)}><${Ic} i="check"/> ${T("Fix address")}</button>`
        : html`<button class="btn btn-ghost m-rotate" disabled=${rotating} onClick=${rotate}><${Ic} i="key"/> ${
            (hasKeyed && (hasWdtt || hasCsqtt)) ? (rotating ? T("Rotating credentials…") : T("Rotate credentials"))
            : isKeyless ? (rotating ? T("Rotating link…") : T("Rotate link"))
            : (rotating ? T("Rotating keys…") : T("Rotate keys"))}</button>`;
  // ⚠️ MEASURED, not eyeballed, and measured in RUSSIAN because that is the tight case: the seven footer controls (QR,
  // Connections, Networks · 12, Rotate keys, Unblock, Cancel, Save) hold one row from an 882px sheet, 890 with Rotate credentials
  // («Подключения» since item 25, re-measured 2026-12-01; «Цели» needed 832 / 840), so 900; English needs at most 882. 780 fitted
  // six labels and nothing more. A fix button in Rotate's place (Restore interface 942, Recreate & rekey 970) wraps, as at 880.
  // Sheet still caps itself at calc(100vw - 32px), so this is a ceiling and not a floor.
  // dirtyRef: `_dirty`, the Save gate — the switches, a limit's pills and a deployment's staged limit are clicks the input listener
  // never sees, and an edit undone on a data-tracked field asks nothing (limits-l5 F14)
  return html`<${Sheet} title=${T("Edit device")} width=${900} onClose=${done} onBack=${child ? done : null} subject=${{ kind: "peer", id: peer.id }}
    dirtyRef=${{ current: _dirty }}
    foot=${footRow({ left: html`${editable && hasKeyed ? html`<button class="btn btn-ghost" onClick=${() => openPeerConfigs(peer, { child: true })}><${Ic} i="qr"/>QR</button>` : null}<button class="btn btn-ghost" onClick=${() => openAddTarget(peer)}><${Ic} i="copy"/> ${T("label|Connections")}</button><button class="btn btn-ghost" onClick=${() => openPeerNetworks(live)}><${Ic} i="network"/> ${(live.routes || []).length ? T("Networks · {n}", { n: live.routes.length }) : T("Networks")}</button>${fixBtn}${peerBlockBtn(peer)}`, onCancel: done, disabled: busy || !_dirty, title: _dirty ? "" : T("No changes to save"), onAction: save, action: T("Save") })}>
    <${PeerStatusLine} peer=${peer} pos="bar"/>
    <div class="field"><label>${T("col|Title")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input autofocus data-tracked value=${title} maxlength="64" onInput=${e => setTitle(e.target.value)} placeholder=${T("e.g. iPhone, Work laptop")}/></div>
    <div class="field" data-tracked><label>${T("col|User")}</label>
      <${UserPicker} value=${userId} allowUnassigned=${!peer.unassigned} onChange=${setUserId}/>
      <div class=${"hint"}>${
        peer.unassigned ? T("Pick a user to assign this device to — the existing key and config are kept, applied when you Save.")
        : (userId || "") === (peer.user_id || "") ? T("Reassigning rotates the keys; you'll confirm on Save and the new user needs a fresh config.")
        : !userId ? T("On Save you'll confirm unassigning — access is revoked and the keys rotate.")
        : T("On Save you'll confirm reassigning — the current user loses access for good and the new user needs a fresh config.")
      }</div></div>
    <div class="field"><label>${T("Access expires")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— this device only; blank = {fallback}", { fallback: ownerExp ? T("follows the subscription") : T("never") })}</span></label>
      <div class="daterow"><input type="date" class="datein" data-tracked max=${ownerExp ? expiryInputVal(ownerExp) : ""} value=${expDate} onInput=${e => setExpDate(e.target.value)}/>${expDate ? html`<button class="btn btn-ghost btn-mini" onClick=${() => setExpDate("")}>${T("Clear")}</button>` : null}</div>
      <div class=${"hint"}>${T("On this date the device stops working (it reappears if you extend it).")}${ownerExp ? T(" Can't be later than the subscription's expiry ({v1}).", { v1: fmtDate(ownerExp) }) : ""}</div></div>
    <${LimitField} draft=${lim.draft} onChange=${lim.set} err=${lim.err} level="device"
      fallback=${fallbackFor("device", { user_id: userId || null })} gaps=${() => limitGaps(live.targets)}/>
    <${VolumeField} draft=${vol.draft} onChange=${vol.set} err=${vol.err} level="device" kind="peer" id=${peer.id}/>
    <${CsqttPeerCaps} peer=${live} caps=${caps} uid=${userId || null}/>
    ${/* ⚠️ Reuses `Switch` and the .toggle-row label shape the panel already uses for a boolean with an explanation
          under it, rather than drawing a new control. The hint is the whole promise in one line, because "private"
          on its own would leave an operator guessing whether it hides the device or only its networks. */""}
    <div class="field"><label class="toggle-row" data-tracked><${Switch} on=${priv} onChange=${v => setPriv(v)}/><span>${T("Private")}</span></label>
      <div class="hint">${T("Only this user's own devices reach it and the networks behind it — not the people they share a group with, and not everyone on the node, whatever the interface allows.")}</div>
      ${priv && portsOf(live).length ? html`<div class="notice warn portsnote"><${Ic} i="warn"/><span>${T("It has open ports, and those let others in all the same: {list}.", { list: namedFew(portsOf(live).map(r => Store.nodeName(r.node) + " " + r.port)) })}</span></div>` : null}
      ${/* ⚠️ The switch promises "not everyone on the node, whatever the interface allows". On a node too old to enforce,
            or one not reporting now, that promise is not kept and NOTHING said so — and this file's own rule is that
            claiming isolation a box does not have is the one answer worse than no answer. */""}
      ${(us => html`${us.filter(u => !workHides(u)).map(u => html`<div class="notice warn" key=${"nx" + u.node + (u.iface || "")}>
        <${Ic} i="warn"/><span>${u.why === "old"
          ? T("Not enforced on {node} — it runs an older version, or hasn't reported yet. Devices there still reach this one.", { node: Store.nodeName(u.node) })
          : u.why === "no_user"
          ? T("Not enforced for {iface} on {node} — the device has no user, so every device there still reaches it.", { iface: u.iface, node: Store.nodeName(u.node) })
          : u.why === "raw"
          ? T("Not enforced over RAW for {iface} on {node} — this server build can't prove which device connected over RAW, so while this one connects over RAW every device there still reaches it.", { iface: u.iface, node: Store.nodeName(u.node) })
          : T("Not enforced for {iface} on {node} — this server build can't prove which address the device has, so every device there still reaches it.",
              { iface: u.iface, node: Store.nodeName(u.node) })}</span></div>`)}<${WorkNote} ids=${us.filter(workHides).map(u => u.node)}/>`)(priv ? privateUnenforced(live || peer) : [])}
      ${/* ⚠️ THE DIRECTION THAT OPENS SOMETHING. Turning Private OFF hands the device back to whatever its stored share
            says — and for a device that never had one that means everyone on the node, which is invisible from here.
            The ON direction got a warning because consent belongs to the person clicking; so does this one. */""}
      ${!priv && peer.private === true ? (o => html`<div class="notice warn">
        <${Ic} i="warn"/><span>${[T("Saving this opens it again."),
          o.everyoneAt.length
            ? T("The device opens to everyone on {nodes}.", { nodes: namedFew(o.everyoneAt.map(n => Store.nodeName(n))) })
            : T("The device opens as its interface allows."),
          !o.nets ? ""
            : o.nets.mode === "everyone" ? T("The networks behind it open to everyone on the node.")
            : o.nets.mode === "shared" ? T("The networks behind it open to {who}.",
                { who: namedFew([...o.nets.users.map(u => u.name), ...o.nets.groups.map(g => g.name)]) })
            : T("The networks behind it stay with this user's own devices.")].filter(Boolean).join(" ")}</span></div>`)(privateOffOpens(live || peer)) : null}</div>
    ${/* S11b: a router is several devices behind one address — a torrent flag on it cut every other device's high ports
          (a user's report: a NAT router's OpenVPN). Only where it can mean something: a wg/awg deployment; a keyless one
          is not a router. The hint says the cost in the same breath as the gain. */""}
    ${router || routerCapable(live) ? html`<div class="field">
      <label class="toggle-row" data-tracked><${Switch} on=${router} onChange=${v => setRouter(v)}/><span>${T("Router — several devices share this address")}</span></label>
      <div class="hint">${T("Torrents are still blocked connection by connection, but one device's torrent no longer cuts the other devices' VPNs, calls and games. The cost: an encrypted torrent behind it with DHT off gets through.")}</div></div>` : null}
    <div class="field"><label>${T("label|Connections")}</label>
      <div class="targetpick">${targetsOrdered.map(t => {
        const k = tkey(t.node, t.iface);
        // ONE list for every kind. It used to be two mutually-exclusive lists chosen by whether the peer was
        // "a WDTT peer", which on a mixed peer showed only one of its halves. Each row now asks its OWN kind
        // what it should offer: an address box and a settings gear for wg/awg, "auto" and no gear for a
        // self-contained server that mints the address on connect.
        const ity = targetType(t);
        const sc = isSelfContainedKind(ity);
        return html`<div class="targetopt sel locked" key=${k}>
          <div class="topt-main"><span class="box"><${Ic} i="check"/></span><span class="nm" style=${"color:" + (Store.nodeColor(t.node) || "var(--ink)")} onMouseEnter=${nmTip}>${Store.nodeName(t.node)}</span><span class="tp">${t.iface}</span></div>
          <div class="topt-right hasprim">
            ${/* a phone has no hover for the star's title, so its word stays (MOBILE-PLAN hook 9) */""}
            <${RoleToggle} peer=${peer} t=${t} compact=${!isMobile()}/>
            <${PubTag} peer=${live} src=${ity} label=${ity} dim=${!t.online} gen3=${tgt3(t)}/>
            <${TargetFrontBadge} node=${t.node} iface=${t.iface} peer=${live}/>
            ${sc
              ? html`<span class="topt-ip faint" title=${ity === "csqtt" ? T("csqtt assigns the address on connect") : T("WDTT assigns the address on connect")}>${T("val|auto IP")}</span>`
              : html`<input class=${"topt-ip " + (ipBadFor(t) ? "bad" : "")} data-tracked value=${ips[k] || ""} onInput=${e => setIpFor(k, e.target.value)}/>`}
            <${LimitGauge} peer=${{ ...live, user_id: userId || null, limits: lim.cur }} t=${t} value=${k in tlims ? tlims[k] : t.limits} onApply=${v => setTlims(m => ({ ...m, [k]: v }))}/>
            ${(!sc && confs[k]) ? html`<${TargetGear} node=${t.node} iface=${t.iface} kind=${ity} opts=${topts[k]} onSave=${v => setOptsFor(k, v)}/>` : null}
          </div>
        </div>`;
      })}</div>
      <div class="hint">${hasKeyed
        // The gear renders only where a stored config exists (`!sc && confs[k]`), so a keyed peer whose
        // config we cannot rebuild used to be told about a control that was never drawn. `editable` is the
        // same signal the warning below uses.
        ? (editable
            ? T("Changing an address moves the device on that interface. The gear holds that connection's DNS, MTU and routing.")
            : T("Changing an address moves the device on that interface."))
        : T("These servers assign each address on connect; the user's link per server is on their subscription. There's no client config (key/DNS/MTU) — the server owns the datapath.")} ${T("The gauge sets that connection's own speed limit.")}</div>
    </div>
    ${(hasKeyed && !loaded) ? html`<div class="loading"><span class="spin"></span>${T("loading config…")}</div>` : null}
    ${(hasKeyed && loaded && !editable) ? html`<${VaultUnlockPanel}/><div class="notice warn"><${Ic} i="warn"/><span>${T("The client's private key isn't available, so DNS / MTU / routing can't be rebuilt")}${Store.storeConfigs ? "" : T(" (enable store_configs, or edit right after creating)")}${T(". Title and address can still change.")}</span></div>` : null}
    <${PortsField} pid=${peer.id}/>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

// ── networks behind a peer (docs/NETWORKS-PLAN.md §4.5, §4.6, §5, D8) ──────────────────────────────
// A peer can front networks — the office LAN behind a router, a NAS behind a home box. The field declares
// them; the report under it is what matters. WHO can now reach the network: everyone on the node, because the
// node cannot tell peers apart — an exposure disclosure, not a detail. Which narrowed peers still can't. And
// the far side's setup, which nothing the panel does can make exist. The draft is judged by the server as it
// is typed and nothing is written until "Save networks", so all of that is on screen BEFORE the save.
const netList = s => String(s || "").split(/[\s,]+/).map(x => x.trim()).filter(Boolean);
// The ranges home routers hand out by default (TP-Link/D-Link/Asus, Netgear, Huawei, Xiaomi, MikroTik, ISP boxes). A network
// overlapping one is unreachable from any home that uses it — the home LAN's own route wins on the user's device.
const HOME_RANGES = ["192.168.0.0/24", "192.168.1.0/24", "192.168.2.0/24", "192.168.8.0/24", "192.168.31.0/24",
  "192.168.88.0/24", "192.168.100.0/24", "10.0.0.0/24"];
const v4Range = s => {                                        // "a.b.c.d[/n]" → [first, last] as integers, or null
  const m = /^(\d{1,3}(?:\.\d{1,3}){3})(?:\/(\d{1,2}))?$/.exec(String(s).trim());
  if (!m || !V.ipv4(m[1]) || (m[2] !== undefined && +m[2] > 32)) return null;
  const size = 2 ** (32 - (m[2] === undefined ? 32 : +m[2])), a = m[1].split(".").reduce((n, o) => n * 256 + +o, 0);
  const lo = Math.floor(a / size) * size;
  return [lo, lo + size - 1];
};
const homeClash = list => list.filter(p => { const r = v4Range(p);
  return r && HOME_RANGES.some(h => { const q = v4Range(h); return r[0] <= q[1] && q[0] <= r[1]; }); });
// "Runs an older version, or hasn't reported" about a server being worked on is that work, not a reason to act on: WorkNote says it.
const workHides = u => u.why === "old" && !!nodeWork(u.node);
const NET_WORK_WHY = new Set(["node_too_old", "node_keyless_old", "no_snapshot", "panel_unknown", "resolver_unknown"]);
// Can the server of this deployment carry the networks behind a device at all, now or after an update? (keyless_net_refusal, the panel's)
const netsCapable = t => {
  const kind = targetType(t), nr = (Store.nodes || []).find(x => x.id === t.node) || {};
  return kind === "csqtt" ? ((nr.csqtt_cfg || {})[t.iface] || {}).line !== "mrtt"
    : kind === "wdtt" ? NET_FORKS.includes(((nr.wdtt_cfg || {})[t.iface] || {}).fork) : true;
};
// The connections that carry a device's networks, one a node, as the panel picks them (_net_target): WireGuard / AmneziaWG first.
export const netCarriers = ts => [...new Set(ts.map(t => t.node))].map(n => { const l = ts.filter(t => t.node === n);
  return l.find(t => !isSelfContainedKind(targetType(t))) || l.find(t => t.nets_on) || l.find(netsCapable); }).filter(Boolean);
// The nodes where a WireGuard connection being added takes the networks over from the csqtt / WDTT one that carries them now.
export const netsMoving = (have, added) => [...new Set(added.map(c => c.node))].filter(n => netCarriers(have.filter(t => t.node === n)).some(t => isSelfContainedKind(targetType(t)) && t.nets_on));
// What a change of the connections does to the networks: `opens` them to a node where nothing carried them, or takes them from one (`gone`).
// Another connection there counts only when it carries them as things are: one that waits for an update carries nothing. A removed one
// counts too when its server only doesn't run at the moment: they would have come back with it.
export const netsChange = (have, added, removed) => {
  const row = t => ((Store.stats[t.node] || {})[targetType(t)] || []).find(x => x && x.iface === t.iface) || {};
  const holds = t => !isSelfContainedKind(targetType(t)) || !!row(t).nets;
  const sleeps = t => !!row(t).active && row(t).active !== "active" && netsCapable(t);
  const left = have.filter(t => !removed.includes(t)).concat(added);
  return { opens: added.some(c => netsCapable(c) && !have.some(t => t.node === c.node && holds(t))),
           gone: removed.filter(t => (holds(t) || sleeps(t)) && !left.some(c => c.node === t.node && holds(c))) };
};
const netPeerName = id => {
  const q = Store.peer(id);
  return q ? ([q.name, q.title].filter(Boolean).join(" / ") || T("an unnamed device")) : T("another device");
};
// Every reason a network is not carried, in words. The tokens come from the panel (network_subnet_refusal,
// node_networks) and from the node (network_route_refusal, net_route_install); one missing here falls through
// to the last line rather than printing a token.
export function netWhy(r, node) {
  const v = { p: r.prefix, a: r.addr || "", node: node || "", by: r.by ? netPeerName(r.by) : "" };
  switch (r.why) {
    case "invalid": return T("{p} isn't a network address.", v);
    case "not_v4": return T("{p} is IPv6 — only IPv4 networks can be carried.", v);
    case "default_route": return T("{p} would send all of the node's internet traffic into this device.", v);
    case "reserved": return T("{p} is a reserved range — loopback, link-local, multicast or cloud metadata.", v);
    // ⚠️ TRUE ONLY WHILE THE NODE SHARES ITS LAN. With "Clients can reach it" off (NETWORKS P2) its clients reach nothing on
    // that network, and the sentence told the operator the opposite. The refusal still stands — the node is the provider —
    // so the closed case names the switch that lets them in. `node` is a display name here; names are unique per panel.
    case "node_lan": return ((Store.nodes || []).find(n => n.name === node) || {}).lan_share === false
      ? T("{node} is already on {p} ({a}), but it keeps its clients off that network. Turn on “Clients can reach it” under Local network on {node} to let them in.", v)
      : T("{node} is already on {p} ({a}), so its clients reach it without a gateway device.", v);
    case "fleet_subnet":
    case "iface_subnet": return T("{p} overlaps a tunnel subnet on {node} ({a}).", v);
    case "mesh": return T("{p} overlaps a mesh link on {node} ({a}).", v);
    case "node_gateway": return T("{p} contains {a}, the gateway {node} reaches the internet through.", v);
    case "node_panel": return T("{p} contains {a}, the address {node} reaches this panel by.", v);
    case "node_resolver": return T("{p} contains {a}, the DNS server {node} depends on — it could no longer find this panel.", v);
    case "resolver_unknown": return T("{node} can't tell which DNS server it depends on, so it carries no networks.", v);
    case "node_too_old": return T("{node} runs a version that can't check a route is safe — update it to carry networks.", v);
    case "no_snapshot": return T("{node} hasn't reported yet; the network waits until it does.", v);
    case "panel_unknown": return T("{node} hasn't finished a sync yet; the network waits.", v);
    case "self_contained": return r.addr === "mrtt" ? T("MRTT can't carry home networks yet.")
      : T("The device's WDTT server ({fork}) can't carry networks. Those of {list} can.", { fork: forkLabel(r.addr || "amurcanov"), list: NET_FORKS.map(forkLabel).join(", ") });
    case "node_keyless_old": return T("{node} runs a version that can't carry networks through csqtt and WDTT — update it, they won't work without that.", v);
    case "server_too_old": return /^2\.1\./.test(r.addr || "") ? T("csqtt {a} on {node} can't carry networks, and no update of it will. Switch that server to csqtt 2.6: each of its devices then needs the app for it and a new link.", v)
      : r.addr ? T("The device's server on {node} (version {a}) can't carry networks. Update it, they won't work without that.", v)
      : T("The device's server on {node} can't carry networks. Update it, they won't work without that.", v);
    case "taken": return T("{by} already carries {a} on {node} — a network has one device per node.", v);
    case "takes": return T("{by} carries {p} on {node}, and connecting this device there would take it over. Remove that network from this device first, or choose another node.", v);
    case "overlap": return T("{p} overlaps {a}, which this device already lists.", v);
    case "cap": return T("A device can front at most 8 networks.", v);
    case "blocked": return T("This device is blocked or expired, so it carries nothing.", v);
    case "rolled_back": return T("{node} installed the route and took it straight back out — it moved the path to {a}.", v);
    case "route_exists": return T("{node} already routes {p} through {a}, and leaves that route alone.", v);
    case "share_unsupported": return T("{node} runs a version that can't restrict who reaches a network, so it carries this one for nobody — update it.", v);
    default: return T("{node} couldn't check the route to {p} safely, so it didn't install it.", v);
  }
}

// ── P5: who can reach these networks (docs/NETWORKS-PLAN.md §15) ─────────────────────────────────────────────────────
// `share` null = everyone on the node, as before. An object = the device's owner, always, plus the people named, each
// until a day or for good. The panel refuses with tokens (share_clean); the words are here.
// THREE AUDIENCES, ONE STORED SHAPE: `null` = everyone on the node, `{users: {}}` = the owner only, `{users: {...}}` = the
// owner and the people named. "Only the owner" was always storable — as "people you choose" with nobody chosen, which read
// as a half-finished form — so it is a mode of the draft, not a new field.
// GROUPS (docs/GROUPS-PLAN.md G4, G6): the same shape names groups beside people. The draft carries both, and the body always SENDS
// `groups` — the panel refuses a save without it for a device whose share names groups, because that is what a tab opened before
// groups existed sends. ⚠️ A deleted group's id is KEPT here, exactly as stored: filtering it changed the stored key the moment
// someone deleted a group, and an open Networks window then claimed "someone changed these networks" (G7). It grants nothing,
// the panel drops a stored one quietly on the next save, and `shownGroups` decides what is on screen.
const shareOf = s => {
  if (!(s && typeof s === "object" && s.users && typeof s.users === "object")) return { mode: "everyone", users: {}, groups: {} };
  const groups = s.groups && typeof s.groups === "object" ? { ...s.groups } : {};
  return { mode: Object.keys(s.users).length || Object.keys(groups).length ? "chosen" : "owner", users: { ...s.users }, groups };
};
const storedGroupsOf = peer => (peer && peer.share && peer.share.groups && typeof peer.share.groups === "object") ? peer.share.groups : {};
// The draft's groups to SHOW: every group that exists, and a deleted one only when this draft added it — the panel refuses that one
// until it is removed, so it has to be on screen to remove. A deleted group the device already had is dropped by the next save.
const shownGroups = (draftGroups, stored) => Object.keys(draftGroups || {}).filter(id => Store.group(id) || !(id in stored));
// Does the draft let anyone besides the owner in right now? A group counts only while it exists and has members.
const draftReaches = (userIds, draftGroups) => userIds.length > 0
  || Object.keys(draftGroups || {}).some(id => ((Store.group(id) || {}).users || []).length > 0);
const shareBody = d => d.mode === "everyone" ? null
  : { users: d.mode === "chosen" ? d.users : {}, groups: d.mode === "chosen" ? (d.groups || {}) : {} };
const signOf = m => Object.keys(m || {}).sort().map(k => k + "=" + (m[k] || 0)).join(",");
const shareKey = d => d.mode === "everyone" ? "off" : "on:" + (d.mode === "chosen" ? signOf(d.users) + "|" + signOf(d.groups) : "");
function shareRefused(why) {
  switch (why) {
    case "unknown_user": return T("One of these people no longer exists — remove them and save again.");
    case "date_passed": return T("A date has already passed — pick a later day or leave it empty.");
    case "unknown_group": return T("One of these groups no longer exists — remove it and save again.");
    case "groups_missing": return T("This page is out of date — reload it, then save again.");
    case "too_many": return T("A network can be shared with at most 500 people and groups.");
    default: return T("Access wasn't saved.");
  }
}
const shareUser = id => { const u = Store.user(id); return u ? u.name : T("a user who no longer exists"); };
// Why a grantee's turn-server devices do not reach it (swg-panel-server keyless_sources, docs/NETWORKS-PLAN.md §16).
function shareKeyless(why, name, devices) {
  const o = { name, devices };
  switch (why) {
    case "unenforced": return T("{name}: {devices} on a turn server whose build can't prove who is sending — they can't reach it.", o);
    case "not_connected": return T("{name}: {devices} not connected yet — they reach it once connected.", o);
    case "not_running": return T("{name}: {devices} on a turn server that isn't running.", o);
    case "raw_excluded": return T("{name}: {devices} in ildarmaga's raw mode, which can't reach a restricted network.", o);
    default: return T("{name}: {devices} not reported by the node yet.", o);
  }
}

function NetShare({ peer, draft, setDraft, nodes, noShare, routes }) {
  const owner = peer.user_id ? Store.user(peer.user_id) : null;
  // The owner is in regardless and never stored as a grantee; after a reassignment the new owner can still sit in the stored
  // list, and was shown twice — once as the owner, once as someone chosen.
  const ids = Object.keys(draft.users).filter(id => id !== peer.user_id).sort((a, b) => shareUser(a).localeCompare(shareUser(b)));
  const gids = shownGroups(draft.groups, storedGroupsOf(peer));
  const reaches = draftReaches(ids, draft.groups);
  const everyone = nodes.length === 1 ? T("Everyone on {node}", { node: nodes[0] }) : T("Everyone on its nodes");
  // ONE control, the panel's pill switch (the link datapath's Forward | Relay): the narrowest, the widest, then the one that
  // needs a list. ⚠️ The list lived here, one row per person, and a network shared with 100 people is not a form field — it
  // opens in its own window (ShareListSheet), searched and paged; here it is a count.
  const modes = [...(owner ? [["owner", T("Only {name}", { name: owner.name })]] : []), ["everyone", everyone], ["chosen", T("People you choose")]];
  const label = T("Who can reach these networks");
  const openList = () => pushModal(html`<${ShareListSheet} peer=${peer} users=${draft.users} groups=${draft.groups || {}} routes=${routes}
    onApply=${(u, g) => setDraft(d => ({ ...d, mode: "chosen", users: u, groups: g }))}/>`);
  const pick = m => { setDraft(d => ({ ...d, mode: m })); if (m === "chosen" && !ids.length && !gids.length) openList(); };
  // ⚠️ PRIVATE OVERRIDES THIS ENTIRELY, so the control must not go on offering an audience it cannot deliver. Without
  // this an operator could pick people here, see them listed as having access, and `share_grants` would hand them
  // nothing — the panel saying one thing while the node does another, which is the contradiction this codebase keeps
  // paying for. Shown, not hidden: the way OUT is naming the flag that is overriding it.
  if (peer && peer.private) {
    return html`<div class="netshare">
      <label class="netshare-l">${label}</label>
      <div class="notice warn"><${Ic} i="warn"/><span>${T("This device is Private, so these networks are its owner's alone. Turn Private off in the device's own settings to share them.")}</span></div>
      ${/* ⚠️ "Its owner's alone" and it has NO owner: share_grants hands out nothing, so these networks reach no one at
            all. The sentence that used to explain an empty audience lives in the control this guard replaces, so
            without it the operator met a Save button that had silently greyed out and no reason anywhere on screen. */""}
      ${!owner ? html`<div class="hint">${T("This device has no owner yet, so nobody reaches these networks. Assign it to a user, or turn Private off.")}</div>` : null}
    </div>`;
  }
  return html`<div class="netshare">
    <label class="netshare-l">${label}</label>
    <div class="netshare-row">
      <div class="dpsw netsw-share" role="radiogroup" aria-label=${label}>${modes.map(([m, l]) => html`<button type="button" role="radio"
        aria-checked=${draft.mode === m} class=${draft.mode === m ? "on" : ""} onClick=${() => pick(m)}>${l}</button>`)}</div>
      ${draft.mode === "chosen" ? html`<button type="button" class=${"netshare-count" + (!reaches && !owner ? " bad" : "")} onClick=${openList}>
        <${Ic} i="users"/><span>${gids.length && ids.length ? T("Shared with {groups} and {users}", { groups: plural(gids.length, "group"), users: plural(ids.length, "user") })
          : gids.length ? T("Shared with {groups}", { groups: plural(gids.length, "group") })
          : ids.length ? T("Shared with {users}", { users: plural(ids.length, "user") }) : T("Choose people")}</span></button>` : null}
    </div>
    ${/* NETWORKS P5 S8: a node that can't enforce a restriction carries a restricted network for NOBODY. Said at the choice,
          before the save — further down it was one reason line among many, and "Only Alice" read as simply broken. */""}
    ${draft.mode !== "everyone" && noShare.length ? html`<div class="notice warn"><${Ic} i="warn"/><span>${owner
        ? T("{nodes} runs an older version that can't limit who reaches a network, so with this choice nobody reaches them there — {name} included. Update {nodes}, or choose “{everyone}”.", { nodes: noShare.join(", "), name: owner.name, everyone })
        : T("{nodes} runs an older version that can't limit who reaches a network, so with this choice nobody reaches them there. Update {nodes}, or choose “{everyone}”.", { nodes: noShare.join(", "), everyone })}</span></div>` : null}
    ${draft.mode === "owner" && owner ? html`<div class="hint">${T("Only {name}'s own devices on the same node reach them.", { name: owner.name })}</div>` : null}
    ${draft.mode === "everyone" ? html`<div class="hint">${T("Every device on the same node reaches them — the report below says how many.")}</div>` : null}
    ${draft.mode === "chosen" ? html`<div class=${"hint" + (!reaches && !owner ? " err" : "")}>${owner
        ? T("{name} always has access, as the owner, and so do the people you choose.", { name: owner.name })
        : reaches ? T("Only the people you choose have access.")
        : T("Nobody has access yet — choose people, or pick “{everyone}”.", { everyone })}</div>` : null}
  </div>`;
}

// ── a list sized by the fleet, not by the operator ──────────────────────────────────────────────────────────────────────────
// Everything here must read as well with 2 rows as with 200 (operator, 2026-09-14): a long list is paged, 15 rows at a time,
// with the panel's own pager markup (Activity's).
const NET_PAGE = LIST_PAGE, pageOf = pageSlice, NetPager = ListPager;   // the shared pager (js/ui.js), also the user sheet's
// Rows inside a disclosure, paged; `total` is the server's count when it capped the list it sent.
function NetPagedRows({ rows, total, render }) {
  const [page, setPage] = useState(1);
  const pages = Math.max(1, Math.ceil(rows.length / NET_PAGE)), pg = Math.min(page, pages);
  return html`${pageOf(rows, pg).map(render)}
    ${total > rows.length && pg === pages ? html`<div class="hint">${T("…and {v1} more", { v1: total - rows.length })}</div>` : null}
    <${NetPager} page=${pg} setPage=${setPage} total=${rows.length}/>`;
}

// The people a network is shared with, in their own window: add by search, filter, a paged grid. Each person's devices are a
// colour-coded count — green reach it, amber will once connected, red can't — with the per-node detail on hover. The window
// asks the panel what its own draft would mean (the same preview the Networks window uses), so the counts follow edits.
function ShareListSheet({ peer, users: initial, groups: initialGroups, routes, onApply }) {
  useStore();          // a group deleted while this window is open must turn into its "no longer exists" row on the next poll
  const owner = peer.user_id ? Store.user(peer.user_id) : null;
  const [users, setUsers] = useState(() => { const u = { ...(initial || {}) }; delete u[peer.user_id]; return u; });
  const [groups, setGroups] = useState(() => ({ ...(initialGroups || {}) }));
  const [q, setQ] = useState(""), [page, setPage] = useState(1), [rep, setRep] = useState(null), [err, setErr] = useState("");
  const dirtyRef = useRef(false), closeRef = useRef(null), cleanRef = useRef(null), base = useRef(null);
  const key = signOf(users) + "|" + signOf(groups);
  if (base.current === null) base.current = key;
  dirtyRef.current = key !== base.current;
  // The draft is unchanged when someone ELSE deletes one of its groups, so the preview is asked again on that too — the panel's
  // refusal is what tells the operator to remove the row before Apply, instead of the Networks window failing after it.
  const goneKey = Object.keys(groups).filter(id => !Store.group(id)).sort().join(",");
  useEffect(() => {
    let ok = true;
    const h = setTimeout(async () => {
      try {
        const r = await api.peerNetworks({ peer_id: peer.id, routes, share: { users, groups } });
        if (!ok) return;
        if (r && r.ok) { setRep(r.data); setErr(""); } else setErr(r && r.code === "share_refused" ? shareRefused(r.why) : (srvText(r) || T("Couldn't check these networks.")));
      } catch (e) { if (ok) setErr(T("Couldn't check these networks.")); }
    }, 350);
    return () => { ok = false; clearTimeout(h); };
  }, [key, goneKey]);
  const reach = {};                                      // uid → devices that reach it, summed over the device's nodes
  for (const t of (rep && rep.targets) || []) for (const g of ((t.share || {}).grants || [])) {
    const w = g.keyless_why || {}, soon = w.not_connected || 0;
    const r = reach[g.user_id] = reach[g.user_id] || { ok: 0, soon: 0, no: 0, nodes: [] };
    r.ok += g.devices || 0; r.soon += soon; r.no += Math.max(0, (g.keyless || 0) - soon);
    r.nodes.push({ node: Store.nodeName(t.node), g });
  }
  const byName = (a, b) => shareUser(a).localeCompare(shareUser(b));
  const all = Object.keys(users).sort(byName);
  // GROUPS (docs/GROUPS-PLAN.md G11): a group is a row of its own, first; a deleted one is not shown (it grants nothing)
  const gname = id => { const g = Store.group(id); return g ? g.name : T("a group that no longer exists"); };
  const byGroup = (a, b) => gname(a).localeCompare(gname(b));
  const allG = shownGroups(groups, storedGroupsOf(peer)).sort(byGroup);   // a deleted group this window added stays, to be removed
  const list = [...allG.map(id => ({ g: true, id })), ...all.map(id => ({ g: false, id }))];
  const ql = q.trim().toLowerCase();
  const rows = ql ? list.filter(r => (r.g ? gname(r.id) : shareUser(r.id)).toLowerCase().includes(ql)) : list;
  const pages = Math.max(1, Math.ceil(rows.length / NET_PAGE)), pg = Math.min(page, pages);
  const add = id => {
    if (!id || id === peer.user_id || id in users) return;
    setUsers(u => ({ ...u, [id]: 0 })); setQ("");
    setPage(Math.floor((allG.length + [...all, id].sort(byName).indexOf(id)) / NET_PAGE) + 1);   // to the page the new person lands on
  };
  const addGroup = id => {
    if (!id || id in groups) return;
    setGroups(g => ({ ...g, [id]: 0 })); setQ("");
    setPage(Math.floor([...allG, id].sort(byGroup).indexOf(id) / NET_PAGE) + 1);
  };
  const drop = r => (r.g ? setGroups : setUsers)(m => { const n = { ...m }; delete n[r.id]; return n; });
  const apply = () => { onApply(users, groups); dirtyRef.current = false; if (cleanRef.current) cleanRef.current(); closeModal(); };
  // Sheet marks itself dirty on ANY input event, so typing in the filter or the person search — which change nothing — asked
  // "Discard unsaved changes?" on close. What changed is known exactly (`dirtyRef`, the list's key against the one it
  // opened with), so every input here hands the guard back to that: this handler runs after Sheet's capture listener.
  const typedOnly = () => { if (cleanRef.current) cleanRef.current(); };
  const devices = id => {
    const r = reach[id];
    if (!rep) return html`<span class="faint">…</span>`;
    if (!r) return html`<span class="faint">—</span>`;
    const parts = [[r.ok, "ok"], [r.soon, "soon"], [r.no, "no"]].filter(([n]) => n);
    const trigger = html`<span class=${"netdev" + (parts.length ? "" : " none")}>${parts.length
      ? parts.map(([n, c]) => html`<span class=${"netdev-n " + c}>${n}</span>`) : T("no device")}<${Ic} i="info"/></span>`;
    return html`<${Popover} hoverOnly cls="netdev-pop" popCls="netroute-bub" trigger=${trigger}>
      <span class="netroute-h">${shareUser(id)}</span>
      ${r.nodes.map(({ node, g }) => html`<div class="netbub-row"><b>${node}</b> — ${g.devices
          ? T("{devices} with access",{ devices: plural(g.devices, "device") }) : (g.keyless ? T("no device reaches it yet") : T("no device here"))}</div>
        ${Object.entries(g.keyless_why || {}).map(([w, n]) => html`<div class="netbub-row sub">${shareKeyless(w, shareUser(id), plural(n, "device"))}</div>`)}`)}
    <//>`;
  };
  // A group's devices: the sum over its members, and the members on hover — ten named, the rest counted.
  const groupDevices = id => {
    if (!Store.group(id)) return html`<span class="faint">—</span>`;
    if (!rep) return html`<span class="faint">…</span>`;
    const mem = (Store.group(id) || { users: [] }).users;
    let ok = 0, soon = 0, no = 0;
    const withDev = [], without = [];
    for (const u of mem) {
      const r = reach[u];
      if (r && r.ok + r.soon + r.no) { ok += r.ok; soon += r.soon; no += r.no; withDev.push([u, r]); } else without.push(u);
    }
    const parts = [[ok, "ok"], [soon, "soon"], [no, "no"]].filter(([n]) => n);
    const trigger = html`<span class=${"netdev" + (parts.length ? "" : " none")}>${parts.length
      ? parts.map(([n, c]) => html`<span class=${"netdev-n " + c}>${n}</span>`) : T("no device")}<${Ic} i="info"/></span>`;
    return html`<${Popover} hoverOnly cls="netdev-pop" popCls="netroute-bub" trigger=${trigger}>
      <span class="netroute-h">${gname(id)}</span>
      ${!mem.length ? html`<div class="netbub-row sub">${T("No members yet.")}</div>` : null}
      <${CapList} items=${withDev} cap=${10} row=${([u, r]) => html`<div class=${"netbub-row nb-dot " + (r.ok ? "ok" : r.soon ? "soon" : "no")} key=${u}><b>${shareUser(u)}</b> — ${r.ok
        ? T("{devices} with access",{ devices: plural(r.ok, "device") }) : T("no device reaches it yet")}</div>`}/>
      ${without.length ? html`<div class="netbub-row sub">${T("{users} with no device here", { users: plural(without.length, "user") })}</div>` : null}
    <//>`;
  };
  return html`<${Sheet} title=${T("People with access")} width=${680} dirtyRef=${dirtyRef} closeRef=${closeRef} cleanRef=${cleanRef}
    subject=${{ kind: "peer", id: peer.id }}
    foot=${html`<${Fragment}><span class="faint">${allG.length && all.length ? T("{groups} and {users} chosen", { groups: plural(allG.length, "group"), users: plural(all.length, "user") })
        : allG.length ? T("{groups} chosen", { groups: plural(allG.length, "group") }) : T("{users} chosen", { users: plural(all.length, "user") })}</span><span class="grow"></span>
      <button class="btn btn-ghost btn-dismiss" onClick=${() => (closeRef.current ? closeRef.current() : closeModal())}>${T("Cancel")}</button>
      <button class="btn btn-primary" disabled=${!!err} onClick=${apply}>${T("Apply")}</button><//>`}>
    ${owner ? html`<div class="hint sharelead">${T("{name} always has access, as the owner.", { name: owner.name })}</div>` : null}
    <div class="sharebar" onInput=${typedOnly} onChange=${typedOnly}>
      <div class="sharebar-add"><${UserPicker} value=${null} placeholder=${T("Add a person or group…")} exclude=${[peer.user_id, ...all].filter(Boolean)}
        groups=${Store.groups().filter(g => !(g.id in groups))} onGroup=${addGroup} onChange=${add}/></div>
      ${list.length > NET_PAGE ? html`<input class="sharebar-filter" value=${q} data-enter="self" placeholder=${T("Filter the list…")}
          aria-label=${T("Filter the list…")} onInput=${e => { setQ(e.target.value); setPage(1); }}/>` : null}
    </div>
    ${err ? html`<div class="formmsg err">${err}</div>` : null}
    ${list.length ? html`<div class="sharegrid" role="table" onInput=${typedOnly} onChange=${typedOnly}>
        <div class="sharegrid-h" role="row"><span>${allG.length ? T("col|User or group") : T("col|User")}</span><span>${T("Devices")}</span><span>${T("Access until")}</span><span></span></div>
        ${pageOf(rows, pg).map(r => { const nm = r.g ? gname(r.id) : shareUser(r.id), m = r.g ? groups : users;
          const gone = r.g && !Store.group(r.id);
          return html`<div class=${"sharegrid-r" + (r.g ? " grp" : "") + (gone ? " gone" : "")} role="row" key=${(r.g ? "g:" : "u:") + r.id}>
          <span class="nm">${r.g ? html`<${Ic} i="users"/>${nm}${gone ? null : html`<span class="faint sharegrid-sub">${plural(Store.group(r.id).users.length, "member")}</span>`}` : nm}</span>
          <span>${r.g ? groupDevices(r.id) : devices(r.id)}</span>
          <span><input type="date" class="datein" value=${expiryInputVal(m[r.id])} data-enter="self" data-noautofocus
            aria-label=${T("Last day {name} can reach them — leave empty for no end", { name: nm })}
            onInput=${e => { const v = expiryFromInput(e.target.value); (r.g ? setGroups : setUsers)(x => ({ ...x, [r.id]: v })); }}/></span>
          <span><button type="button" class="btn btn-ghost btn-mini" title=${T("Stop sharing with {name}", { name: nm })}
            aria-label=${T("Stop sharing with {name}", { name: nm })} onClick=${() => drop(r)}><${Ic} i="x"/></button></span></div>`; })}
        ${!rows.length ? html`<div class="sharegrid-empty">${T("Nobody on the list matches “{q}”.", { q })}</div>` : null}
      </div>
      <${NetPager} page=${pg} setPage=${setPage} total=${rows.length}/>
      <div class="hint">${T("A date is the last day they can reach these networks; leave it empty for no end.")}</div>`
    : html`<div class="sharegrid-empty">${T("Nobody yet — add people or groups with the search above.")}</div>`}
  <//>`;
}

// Who can reach it on one node, as four numbers on the networks' line — all, green (reach it), amber (will, once they fix their
// routing or connect), red (can't) — and the sentences on hover. ⚠️ These were six lines under every network plus one row per
// person; with 100 people that buried the node's block. Per-person detail lives in the People window.
function NetCounts({ t, node }) {
  const s = t.share, c = (s && s.cut_off) || {}, st = s && s.node;
  let soonKl = 0, noKl = 0;
  for (const g of (s && s.grants) || []) { const w = g.keyless_why || {}; soonKl += w.not_connected || 0; noKl += Math.max(0, (g.keyless || 0) - (w.not_connected || 0)); }
  const widen = t.widen_total || 0;
  const ok = Math.max(0, (t.audience.peers || 0) - widen), soon = widen + soonKl, no = (s ? c.peers || 0 : 0) + noKl;
  const au = { node, peers: plural(t.audience.peers || 0, "device"), users: plural(t.audience.users || 0, "gen|user") };
  const lines = [["ok", s ? (t.audience.peers ? T("{peers} of {users} can reach it", au) : T("Nobody on {node} can reach it yet", au))
    : (t.audience.peers ? T("Every client on {node} can reach it: {peers} of {users}", au) : T("No other client is on {node} yet — anyone added there will reach it", au))]];
  if (widen) lines.push(["soon", T("{peers} route around it — see “Narrowed routing” below", { peers: plural(widen, "device") })]);
  if (soonKl) lines.push(["soon", T("{devices} not connected yet — they reach it once connected", { devices: plural(soonKl, "device") })]);
  if (s && c.peers) lines.push(["no", T("{peers} aren't among the people with access", { peers: plural(c.peers, "device") })]);
  if (noKl) lines.push(["no", T("{devices} on turn servers that can't reach a restricted network", { devices: plural(noKl, "device") })]);
  // Site to site: a device that fronts a network is a source too, so the devices on ITS network reach this one only when its
  // owner has access. Named, with its networks and the reason — the first three; the rest counted.
  const provs = c.providers || [];
  const provShown = capShown(provs.length, 3);   // four named rather than three and "…and 1 more"
  provs.slice(0, provShown).forEach(o => { const q = Store.peer(o) || {};
    const v = { device: netPeerName(o), nets: (q.routes || []).join(", "), owner: q.user_id ? shareUser(q.user_id) : "" };
    lines.push(["no", q.user_id
      ? T("Devices on the network behind {device} ({nets}) can't reach it either — {owner} isn't among the people with access.", v)
      : T("Devices on the network behind {device} ({nets}) can't reach it either — that device has no owner, so it can't be given access.", v)]); });
  if (provs.length > provShown) lines.push(["no", T("…and {v1} more", { v1: provs.length - provShown })]);
  if (s && (s.lapsed || []).length) lines.push(["off", T("Access has ended for {users}", { users: plural(s.lapsed.length, "user") })]);
  if (s && (s.lapsed_groups || []).length) lines.push(["off", T("Access has ended for {groups}", { groups: plural(s.lapsed_groups.length, "group") })]);
  if (s && !st) lines.push(["off", T("{node} hasn't confirmed the restriction yet — it does on its next sync.", { node })]);
  const aria = T("{total} other devices on {node}: {ok} can reach it, {soon} not yet, {no} can't", { total: ok + soon + no, node, ok, soon, no });
  return html`<${Popover} hoverOnly cls="netcount-pop" popCls="netroute-bub" trigger=${html`<span class="netcount" aria-label=${aria}>
      ${ok ? html`<span class="n ok">${ok}</span>` : null}${soon ? html`<span class="n soon">${soon}</span>` : null}${no ? html`<span class="n no">${no}</span>` : null}${ok + soon + no ? null : html`<span class="n zero">0</span>`}</span>`}>
    <span class="netroute-h">${T("Who can reach it on {node}", { node })}</span>
    ${lines.map(([cls, txt]) => html`<div class=${"netbub-row nb-dot " + cls}>${txt}</div>`)}
  <//>`;
}

// The device's networks badge on the peer view — the way in to the Networks window, shown only once the device HAS networks:
// an empty "Networks" button on every phone read as something left to set up. New ones are added from Edit. Amber while
// nothing can reach them through it — blocked, expired, or connected on no node — since a lit badge said "working".
function NetworksBadge({ peer }) {
  const n = (peer.routes || []).length;
  const blocked = !!(peer.selfDisabled || peer.userDisabled) || peer.status === "expired";
  const down = blocked || !netCarriers(peer.targets).some(t => isSelfContainedKind(targetType(t)) ? t.nets_on : t.online);
  // ⚠️ NO `title`. The caption said what the bubble now says, and better — and a native tooltip on a hover target is the
  // one thing guaranteed to sit on top of the bubble it competes with. Everything it carried (the prefixes, and the
  // blocked / offline caveats) is a line in `ReachedByBody`.
  return html`<${Popover} hoverOnly cls="grp-pop" popCls="netroute-bub netbub-wide"
    trigger=${html`<button type="button" class=${"badge ic b-nets " + (down ? "warn" : "on")} onClick=${() => openPeerNetworks(peer)}
      aria-label=${T("Who reaches the networks behind this device")}>
      <${Ic} i=${down ? "warn" : "network"}/>${T("Networks · {n}", { n })}</button>`}>
    <${ReachedByBody} peer=${peer} blocked=${blocked} down=${down} onView=${() => openPeerNetworks(peer)}/>
  <//>`;
}

export function openPeerNetworks(peer) { (modalDepth() > 0 ? pushModal : openModal)(html`<${NetworksSheet} pid=${peer.id}/>`); }

// NETWORKS — the networks behind one device, who reaches them, and what that means on each node, in its own window. One
// Save writes the networks and their audience together (one request, one roster write), so a network never lands open
// to everyone for the moment before its restriction does. Removing them is its own, confirmed, action.
function NetworksSheet({ pid }) {
  useStore();
  const found = Store.peer(pid);
  const peer = found || { id: pid, routes: [], targets: [] };
  const owner = peer.user_id ? Store.user(peer.user_id) : null;
  const stored = peer.routes || [];
  const storedKey = stored.join(",");
  const [draft, setDraft] = useState(stored.join(", "));
  const [rep, setRep] = useState(null);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState({});
  const [rk, setRk] = useState(0);                             // bumped when a deployment's routing is saved from a node's line
  const dirtyRef = useRef(false), closeRef = useRef(null), cleanRef = useRef(null), base = useRef(null);
  const toggle = k => setOpen(o => ({ ...o, [k]: !o[k] }));
  const want = netList(draft);
  const wantKey = want.join(",");
  // A NEW network starts private to its owner: open to everyone on the node the moment it is saved was the old default,
  // and the report explaining the exposure arrived only after the fact. A stored network keeps its stored audience.
  const [share, setShare] = useState(() => {
    const d = stored.length ? shareOf(peer.share) : { mode: owner ? "owner" : "chosen", users: {}, groups: {} };
    return (!owner && d.mode === "owner") ? { ...d, mode: "chosen" } : d;
  });
  const shareDraftKey = shareKey(share);
  const shareStoredKey = stored.length ? shareKey(shareOf(peer.share)) : "";
  const shareDirty = want.length > 0 && shareDraftKey !== shareStoredKey;
  const nodes = [...new Set((peer.targets || []).filter(netsCapable).map(t => Store.nodeName(t.node)))];
  const works = (peer.targets || []).map(t => nodeWork(t.node)).join();      // the report is asked again as the work on a server ends
  const reqKey = wantKey + "|" + shareDraftKey;                // the draft a report answers — anything else on screen is stale
  useEffect(() => {
    if (!want.length && !stored.length) { setRep(null); return; }
    let ok = true;
    const h = setTimeout(async () => {
      try {
        const r = await api.peerNetworks({ peer_id: pid, routes: want, ...(want.length ? { share: shareBody(share) } : {}) });
        if (ok) setRep(r && r.ok ? { ...r.data, _for: wantKey, _key: reqKey } : { targets: [], refusals: [], _key: reqKey,
          error: r && r.code === "share_refused" ? shareRefused(r.why) : (srvText(r) || T("Couldn't check these networks.")) });
      } catch (e) {
        if (ok) setRep({ targets: [], refusals: [], _key: reqKey, error: T("Couldn't check these networks.") });
      }
    }, 350);
    return () => { ok = false; clearTimeout(h); };
  }, [wantKey, pid, storedKey, shareDraftKey, rk, works]);
  const refusals = (rep && rep.refusals) || [];
  // Compared NORMALISED: the operator types `172.30.9.9`, the roster stores `172.30.9.9/32`.
  const normKey = (rep && rep.routes && rep._for === wantKey) ? rep.routes.join(",") : wantKey;
  const dirty = normKey !== storedKey || shareDirty;
  dirtyRef.current = dirty;
  if (base.current === null) base.current = storedKey + "|" + shareStoredKey;
  // Someone else saved these networks while this window was open (another operator, another tab): saving now would put the
  // old list back over theirs without a word. Caught on the poll that brings their change, before anything is written.
  const stale = storedKey + "|" + shareStoredKey !== base.current;
  // A device with no owner, restricted to nobody: a network no one can reach, saved as if it were a choice.
  // A group counts only while it exists and has members — an empty or deleted one lets nobody in either.
  // ⚠️ NOT for a private device: its audience is not chosen by this control at all, so the control's own "nobody has
  // access yet" gate does not apply — and for an unassigned private device it fired on every render, greying out Save
  // with its explanation hidden inside the control the private guard replaces. The guard states that case itself now.
  const nobody = want.length > 0 && !owner && !peer.private && share.mode === "chosen" && !draftReaches(Object.keys(share.users), share.groups);
  const noShare = ((rep && rep.targets) || []).filter(x => x.can_share === false && !nodeWork(x.node)).map(x => Store.nodeName(x.node));
  const clash = homeClash(want);
  const checking = (want.length > 0 || stored.length > 0) && (!rep || rep._key !== reqKey);
  const name = peer.title || (owner ? owner.name : T("Unassigned device"));
  const save = async () => {
    setBusy(true);
    try {
      const r = await api.peerUpdate({ peer_id: pid, routes: want, share: shareBody(share) });
      if (r && r.ok) {
        dirtyRef.current = false; if (cleanRef.current) cleanRef.current();
        toast(T("Networks saved."), "ok");
        closeModal(); Store.poll();
      }
      else if (r && r.refusals) setRep(x => ({ ...(x || { targets: [] }), refusals: r.refusals }));
      else toast(r && r.code === "share_refused" ? shareRefused(r.why) : (srvText(r) || T("Networks weren't saved.")), "err");
    } finally { setBusy(false); }
  };
  const remove = () => pushModal(html`<${ConfirmSheet} title=${T("Remove networks?")} confirmLabel=${T("Remove networks")} danger=${true}
    body=${T("{device} stops routing {nets}. Everyone who reaches them through it loses access.", { device: name, nets: stored.join(", ") })}
    onConfirm=${async () => {
      const r = await api.peerUpdate({ peer_id: pid, routes: [], share: null });
      if (r && r.ok) { dirtyRef.current = false; toast(T("Networks removed."), "ok"); closeModals(2); Store.poll(); }
      else toast(srvText(r) || T("Networks weren't saved."), "err");
    }}/>`);
  if (!found) return html`<${Sheet} title=${T("Networks")} foot=${html`<button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button>`}><div class="empty"><b>${T("Device not found")}</b>${T("It may have been removed.")}</div><//>`;
  return html`<${Sheet} title=${T("Networks · {name}", { name })} width=${680} dirtyRef=${dirtyRef} closeRef=${closeRef} cleanRef=${cleanRef}
    subject=${{ kind: "peer", id: pid }}
    foot=${html`<${Fragment}>
      ${stored.length ? html`<button class="btn btn-danger" disabled=${busy} onClick=${remove}>${T("Remove networks")}</button>` : null}
      <span class="grow"></span>
      <button class="btn btn-ghost btn-dismiss" onClick=${() => (closeRef.current ? closeRef.current() : closeModal())}>${T("Cancel")}</button>
      ${/* An emptied field saves as a removal, through the same confirm — Save used to just grey out, which read as broken. */""}
      <button class="btn btn-primary" disabled=${busy || !dirty || stale || nobody || (!want.length && !stored.length) || refusals.length > 0}
        onClick=${want.length ? save : remove}>${busy ? T("saving…") : T("Save")}</button><//>`}>
    <div class="field netfield">
      <label>${T("Networks behind this device")}</label>
      <input class=${"mono" + (refusals.length ? " bad" : "")} value=${draft} onInput=${e => setDraft(e.target.value)}
        placeholder="192.168.1.0/24, 10.20.0.0/16" autocomplete="off" spellcheck="false" autofocus/>
      <div class="hint">${T("Networks this device routes for, like the office LAN behind a router. Clients on the same node reach them through it.")}</div>
      ${/* Feature 11: peer-to-peer needs nothing built — two devices on a node reach each other — and operators do not know
            that. Said here, where someone reaching for "connect devices" will look. ⚠️ DEVICE ACCESS (§10.6): only TRUE where
            every interface this device is on is at Everyone; anywhere else its interface decides, and the sentence says so.
            A device deployed nowhere is on no interface, so it gets no peer-to-peer claim either (§11.2 F7). */""}
      <div class="hint">${(ts => ts.length > 0 && ts.every(t => {
          const nr = (Store.nodes || []).find(x => x.id === t.node) || {};
          const c = (nr.wdtt_cfg || {})[t.iface] || (nr.csqtt_cfg || {})[t.iface];
          // ⚠️ …and not for a PRIVATE device: on an Everyone interface every other device still reaches its neighbours, but
          // this one is reached only by its user's own devices, which is not what the claim below promises.
          return ((c ? c.reach : (Store.ifaceMeta(t.node, t.iface) || {}).reach) || "user") === "everyone"; }))(
          peer.private ? [] : (peer.targets || []).filter(t => t && t.node && t.iface))
        ? T("Devices on the same node already reach each other at their tunnel addresses — that needs nothing here.")
        : T("Other devices reach this one at its tunnel address only as its interface allows — “Who can open connections to devices here”, in the interface's settings.")}</div>
      ${!want.length && stored.length ? html`<div class="hint">${T("Saving with no networks removes them — you'll be asked first.")}</div>` : null}
      ${stale ? html`<div class="formmsg err">${T("Someone changed these networks while this window was open. Cancel and open it again to see the latest.")}</div>` : null}
      ${rep && rep.error ? html`<div class="formmsg err">${rep.error}</div>` : null}
      ${refusals.length ? html`<div class="netref">${refusals.map(r => html`<div><${Ic} i="warn"/><span>${netWhy(r, r.node ? Store.nodeName(r.node) : "")}</span></div>`)}</div>` : null}
      ${/* The trap nobody on the panel side can see: a user whose home LAN uses the same range reaches their own printer, not
            the office — "works on mobile data, not at home". Only the common home-router ranges; a hint, never a refusal. */""}
      ${clash.length ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Many home routers use {list}. Anyone whose home network uses the same addresses can't reach it from home — their own network wins — though it still works on mobile data. If you can, renumber this network to something rarer, like 10.57.20.0/24.", { list: clash.join(", ") })}</span></div>` : null}
      ${want.length ? html`<${NetShare} peer=${peer} draft=${share} setDraft=${setShare} nodes=${nodes} noShare=${noShare} routes=${want}/>` : null}
      ${checking ? html`<div class="loading"><span class="spin"></span>${T("Checking these networks…")}</div>` : null}
      ${((rep && rep.targets) || []).map(t => html`<${NetNode} key=${t.node} t=${t} open=${open} toggle=${toggle} stored=${stored} onSaved=${() => setRk(x => x + 1)}
          kaOff=${((rep && rep.keepalive_off) || []).includes(t.node)} pid=${pid} testable=${normKey === storedKey && !shareDirty}/>`)}
    </div>
  <//>`;
}

// ── P4: the reachability test (docs/NETWORKS-PLAN.md §8 P4) ────────────────────────────────────────────────────────
// Carried and connected is not the same as working: the device behind may never pass a packet on. So the node sends
// one probe into the network THROUGH this device and says what came back (swg-noded net_probe_run). The panel and the
// node send tokens; every sentence is here. → [dot, sentence, a second line or null].
export function netProbeSays(v, node, srv) {
  // A csqtt / WDTT server has no handshake for the node to read, so of a device that is off it hears only silence
  const r = srv && !srv.online && (v.result || {}).verdict === "no_answer" ? { ...v.result, verdict: "gateway_offline" } : v.result || {};
  const o = { addr: v.addr, node, port: v.port || "", ms: r.ms, from: r.from || "", dev: r.dev || "", detail: r.detail || "" };
  switch (r.verdict) {
    // Measured on the rig: this device's OWN address on its network answers with forwarding off, so an answer is
    // only proof when it came from something behind it. Said with the answer, the one moment it could mislead.
    case "answered": return ["on", T("{addr} answered through {node} in {ms} ms.", o),
      T("That proves the path only if {addr} is a device on the network — this device's own address there answers even when it passes nothing on.", o)];
    case "refused_port": return ["on", T("{addr} answered through {node} in {ms} ms — port {port} is closed, but the network is reachable.", o), null];
    case "unreachable": return ["blocked", r.from ? T("The device passed it on, and {from} replied that nothing is at {addr}. Check the address.", o)
      : T("The device passed it on, but nothing is at {addr}. Check the address.", o), null];
    case "no_answer": return ["blocked", T("{node} sent it through the device, which is connected, and nothing came back. The device has to pass traffic on to its network and send the answers back — see “Set up the device's side”.", o),
      v.port ? null : T("Some devices ignore pings. If {addr} might, test a port it listens on.", o)];
    case "gateway_offline": if (srv && srv.online) return ["off", T("The device is connected, but nobody can reach its networks yet."), null];   // csqtt: the link's device is there, and no router of it carries them
      return ["off", T("The device isn't connected to {node}, so nothing reaches {addr} through it.", o), null];
    case "no_route": return ["off", T("{node} doesn't carry this network, so nothing was sent.", o),
      netWhy({ prefix: v.prefix, why: r.why, addr: r.raddr }, node)];
    case "route_elsewhere": return ["off", r.dev ? T("{node} would send {addr} out through {dev}, not through this device, so nothing was sent — clients on this interface can't reach it either.", o)
      : T("{node} has no route to {addr} yet, so nothing was sent.", o), null];
    case "no_acl": return ["off", T("{node} doesn't let this device carry {addr} yet, so nothing was sent. It catches up within a sync — test again in a moment.", o), null];
    case "not_carried": return ["off", T("{node} isn't sending {addr} through this device, so it didn't test it.", o), null];
    case "network_address": return ["off", T("{addr} is the network's own address or its broadcast — test a device on it.", o), null];
    case "no_source": return ["off", T("{node} can't read its own address on this interface, so it had nothing to send from.", o), null];
    case "expired": return ["off", r.collected ? T("{node} took the test but never answered — it may run a version that can't test networks. Update it.", o)
      : T("{node} didn't pick up the test in time. Check it's online, then test again.", o), null];
    default: return ["off", r.detail ? T("{node} couldn't run the test: {detail}", o) : T("{node} couldn't run the test.", o), null];
  }
}

// Why the panel would not arm a test (net_probe_refusal), in words. → lines.
function netProbeRefused(b, node, addr) {
  const d = b.detail || {};
  const o = { addr, node, p: d.prefix || "" };
  switch (b.why) {
    case "bad_address": return [T("{addr} isn't an IPv4 address.", o)];
    case "bad_port": return [T("A port is a number from 1 to 65535.", o)];
    case "not_deployed": return [T("This device isn't on {node}.", o)];
    case "node_offline": return [T("{node} isn't syncing, so it can't run a test right now.", o)];
    case "network_address": return [T("{addr} is the network's own address or its broadcast — test a device on it.", o)];
    case "busy": return [T("{node} is already running a test — try again in a few seconds.", o)];
    case "not_carried": return d.because ? [T("{addr} is in {p}, which this device doesn't carry:", o), netWhy({ prefix: d.prefix, ...d.because }, node)]
      : [T("{addr} isn't in a network this device carries on {node}, so it can't be tested from there.", o)];
    default: return [srvText(b) || T("Couldn't start the test.", o)];
  }
}

// One node's test for this device: armed, polled until it answers — the Networks window and an open port's both drive it.
function useProbe(pid, nid) {
  const [test, setTest] = useState(null);       // the panel's view of the latest test on this node
  const [msg, setMsg] = useState(null);          // why a test was not armed, as lines
  const mineId = useRef("");                     // the test this window started
  const pending = !!test && test.state === "pending";
  useEffect(() => {                              // a test still running, or just answered, when the sheet opens
    let ok = true;
    api.peerNetworkProbe({ peer_id: pid }).then(r => {
      const x = r && r.ok ? (r.data || []).find(q => q.node === nid) : null;
      if (ok && x) setTest(x);
    }).catch(() => {});
    return () => { ok = false; };
  }, [pid, nid]);
  useEffect(() => {                              // the answer arrives within a couple of syncs; the panel expires it at 45 s
    if (!pending) return;
    let ok = true, n = 0;
    const h = setInterval(async () => {
      if (++n > 60) { clearInterval(h); return; }
      try {
        const r = await api.peerNetworkProbe({ peer_id: pid, id: test.id });
        if (!ok) return;
        if (r && r.ok) setTest(r.data);
        else if (r && r.why === "unknown") { setTest(null); setMsg([T("The panel no longer has that test — run it again.")]); }
      } catch (e) { /* the next tick asks again */ }
    }, 1500);
    return () => { ok = false; clearInterval(h); };
  }, [pending, test && test.id]);
  const arm = async (a, port) => {
    const node = Store.nodeName(nid);
    setMsg(null);
    try {
      const r = await api.peerNetworkProbe({ peer_id: pid, node: nid, addr: a, ...(port ? { port } : {}) });
      if (r && r.ok) { mineId.current = r.data.id; setTest(r.data); return; }
      // ⚠️ A refused attempt clears the last answer. Left on screen, "nothing is at 192.168.50.99" sat directly above
      // "192.168.1.1 isn't in a network…" and read as the new address's result — seen in the real sheet, not predicted.
      if (!(r && r.why === "busy")) setTest(null);
      setMsg(r && r.why ? netProbeRefused(r, node, a) : [srvText(r) || T("Couldn't start the test.")]);
    } catch (e) { setTest(null); setMsg([T("Couldn't start the test.")]); }
  };
  return { test, pending, msg, arm, mineId };
}

function NetProbe({ pid, nid, node, nets, restricted, srv }) {
  const [addr, setAddr] = useState("");
  const [port, setPort] = useState("");
  const { test: last, pending, msg, arm, mineId } = useProbe(pid, nid);
  const test = last && (last.id === mineId.current || !portOwn(pid, nid).some(a => a.slice(1).includes(last.addr))) ? last : null;     // an open port's test of the device itself is no answer about a network
  const run = () => arm(addr.trim(), port.trim());
  // The sheet turns Enter into Save unless an input owns the key (data-enter="self"): here Enter runs the test.
  const key = e => { if (e.key === "Enter") { e.preventDefault(); if (!pending && addr.trim()) run(); } };
  const says = test && !pending ? netProbeSays(test, node, srv) : null;
  return html`<div class="netprobe">
    <div class="netprobe-h">${T("Test that the network answers — {node} sends it through this device:", { node })}</div>
    ${restricted ? html`<div class="hint">${T("It's sent by {node} itself, so it answers the same whoever this is shared with.", { node })}</div>` : null}
    <div class="netrow">
      <input class="mono" value=${addr} onInput=${e => setAddr(e.target.value)} onKeyDown=${key} data-enter="self" data-noautofocus
        placeholder=${T("an address on {p}", { p: nets[0] || "" })} aria-label=${T("Address to test")} autocomplete="off" spellcheck="false"/>
      <input class="mono netprobe-port" value=${port} onInput=${e => setPort(e.target.value)} onKeyDown=${key} data-enter="self" data-noautofocus
        inputmode="numeric" placeholder=${T("port")} aria-label=${T("Port to connect to — leave empty to ping")} autocomplete="off"/>
      <button class="btn btn-ghost" disabled=${pending || !addr.trim()} onClick=${run}>${pending ? T("testing…") : T("Test from the node")}</button>
    </div>
    ${pending ? html`<div class="netgw"><span class="condot"></span><span>${T("Waiting for {node} to send it and report back — a few seconds.", { node })}</span></div>` : null}
    ${says ? html`<div class=${"netgw t-" + says[0]}><span class=${"condot " + says[0]}></span><span>${says[1]}</span></div>` : null}
    ${says && says[2] ? html`<div class="netwhy">${says[2]}</div>` : null}
    ${msg ? msg.map(m => html`<div class="netwhy">${m}</div>`) : null}
  </div>`;
}

// ── OPEN PORTS (docs/PORT-FORWARD-1814-DESIGN.md): a port of a server that leads to this device, or to an address in a network behind it ──
// The rows come from /api/peers/forwards while a sheet that shows them is open, never on the 5 s poll. The server that does the
// work is the one that says how a port stands, so the window stays open after «Open port» and shows its answer.
function usePorts(pid, on) {
  const [d, setD] = useState(null);
  const load = async () => {
    try { const r = await api.peerForwards({ peer_id: pid }); if (r && r.ok) { setD(r.data); return r.data; } } catch (_) { /* the next tick asks again */ }
  };
  useEffect(() => { if (!on) return; load(); const h = setInterval(() => { if (document.visibilityState !== "hidden") load(); }, 3000); return () => clearInterval(h); }, [pid, on]);
  return [d, load];
}
const portKey = r => r.node + "|" + r.port + "|" + r.proto;
const PORT_PROTO = { tcp: "TCP", udp: "UDP", both: "TCP + UDP" };   // i18n-keys: protocol names
const portTo = (r, d) => html`${r.to || (r.iface && (((d.nodes.find(n => n.node === r.node) || {}).conns || []).find(c => c[0] === r.iface) || [])[1]) || r.iface || T("this device")}<wbr/>:${r.to_port}`;   // on a phone it breaks before the port, never inside it

// What usually answers on this port of the computer — only the ones that are guessed at once they are open to everyone.
export const portRisk = p => ({ 22: "SSH", 23: "Telnet", 139: T("shared folders"), 445: T("shared folders"), 1433: T("a database"), 3306: T("a database"),
  5432: T("a database"), 6379: T("a database"), 27017: T("a database"), 3389: T("remote desktop"), 5900: T("remote desktop"),
  21118: T("remote desktop") })[p] || "";

// The device's connections on a server, [[interface, address, …]], WireGuard / AmneziaWG first (the panel's _fwd_conns): with two, the
// window lets you choose which one a port leads to. A csqtt / WDTT one has every address its server gave it, and none before it first connects.
const portOwn = (pid, node) => (((Store.peer(pid) || {}).targets) || []).filter(t => t.node === node && (t.ip || isSelfContainedKind(targetType(t))))
  .sort((a, b) => isSelfContainedKind(targetType(a)) - isSelfContainedKind(targetType(b)))
  .map(t => [t.iface, ...tgtIps(t), ...(t.raw_ip ? [String(t.raw_ip).split("/")[0]] : [])]);

// → [dot, sentence, amber?] for one row. «Open on this server»: a hosting firewall, or a forward someone made by hand there, is
// out of the panel's sight — the hint in the window says to try it from outside.
// Programs of ours the node names by their file; the panel names the rest of ours itself (st "own").
const portOurs = by => ({ "swg-panel-server": T("the panel"), "swg-sub": T("the subscription page"), "swg-relay": T("the relay") })[by] || "";

// What the work on a server causes by itself (an update, a re-install…): said as that, in place of the warning.
const PORT_WORK = new Set(["offline", "old", "down", "no_route", "no_addr", "not_carried", "failed", "opening"]);

export function portSays(r) {
  const ours = r.st === "own" || r.st === "taken" ? portOurs(r.by) : "";
  const o = { node: Store.nodeName(r.node), port: r.port, by: ours || (r.by && r.by.error ? srvText(r.by) : r.by) || "", addr: r.to || "" };
  const mirs = (l, say) => (l = (l || []).filter(n => !nodeWork(n))).length ? " " + say(namedFew(l.map(n => Store.nodeName(n)))) : "";
  const mir = mirs(r.mirror, nodes => T("On the failover node {nodes} it is not open.", { nodes })) + mirs(r.mirror_open, nodes => T("On the failover node {nodes} it is open.", { nodes }))
    + mirs(r.mirror_off, nodes => T("The failover node {nodes} isn't syncing, so how the port stands there isn't known.", { nodes }));
  const work = PORT_WORK.has(r.st) && workSays((Store.nodes || []).find(n => n.id === r.node));
  if (work) return ["off", work + mir, !!mir];
  switch (r.st) {
    case "open": return r.src === "any" ? ["on", T("Open on the server to anyone on the internet.") + mir, true]
      : ["on", T("Open on the server for {who}.", { who: namedFew(r.src || []) }) + mir, !!mir];
    case "own": case "taken": return ["blocked", (r.st === "own" || ours ? T("Closed: port {port} on {node} is used by {by}. Choose another port.", o)
      : r.by ? T("Closed: port {port} on {node} is used by {by}. Free it, and the port opens within a minute, or choose another.", o)
      : T("Closed: port {port} on {node} is used by another program. Free it, and the port opens within a minute, or choose another.", o)) + mir, true];
    case "failed": return ["blocked", T("Closed: {node} couldn't open it. Its log says why.", o) + mir, true];
    case "down": return ["blocked", T("Closed: the device's interface on {node} is not running.", o) + mir, true];
    case "no_route": return ["blocked", T("Closed: {node} can't reach {addr} through this device now. See Networks.", o) + mir, true];
    case "cut": return ["off", T("Closed while the device is blocked, expired or out of traffic.") + mir, !!mir];
    case "no_conn": return ["blocked", T("Closed: the connection this port led to was removed from {node}. Choose another one.", o) + mir, true];
    case "bad": return ["blocked", T("Closed: this entry is damaged. Close the port and open it again."), true];
    case "no_addr": return ["off", T("Closed until the device connects: it gets its address then.") + mir, !!mir];
    case "two_tunnels": return ["blocked", T("Closed: the device has an address in each of two tunnels on {node}, and this version of WDTT can't say which one it is on. Update WDTT on {node}.", o) + mir, true];
    case "not_carried": return ["blocked", T("Closed: this device doesn't carry {addr} on {node} now. See Networks.", o), true];
    case "dup": return ["blocked", T("Closed: port {port} on {node} already leads to {by}.", o), true];
    case "old": case "bridge": return ["blocked", portNodeWhy(r.st, o.node), true];
    case "offline": return ["blocked", T("{node} isn't syncing: until it does, the port stays there as it was, unless the server was restarted.", o) + mir, true];
    default: return ["off", T("{node} picks this up in a few seconds.", o) + mir, false];
  }
}
const portNodeWhy = (why, node) => why === "offline" ? T("{v1} hasn't reported to this panel yet. Try again once it's online.", { v1: node })
  : why === "bridge" ? T("{v1} runs in Docker without host networking: Docker gives out its ports, so none can be opened from here.", { v1: node })
  : why === "old" ? T("{v1} runs an older version that can't open ports. Update it.", { v1: node }) : "";

// The section in Edit device, under its connections.
function PortsField({ pid }) {
  const [d] = usePorts(pid, true);
  const rows = (d && d.rows) || [];
  return html`<div class="field"><label>${T("Open ports")}</label>
    ${rows.length ? html`<div class="ports">${rows.map(r => { const s = portSays(r); return html`<div class="portrow" key=${portKey(r)}>
      <span class=${"condot " + s[0]}></span>
      <div class="portway"><span style=${"color:" + (Store.nodeColor(r.node) || "var(--ink)")}>${Store.nodeName(r.node)}</span><span>${T("port {port}", { port: r.port })}</span><span class="faint">${PORT_PROTO[r.proto]}</span><span class="portto"><${Ic} i="arrow"/><span class="mono">${portTo(r, d)}</span></span></div>
      <button type="button" class="btn btn-ghost btn-mini" onClick=${() => openPort(pid, r)}>${T("Edit")}</button>
      <div class=${"portsay" + (s[2] ? " warn" : "")}>${s[1]}</div></div>`; })}</div>` : null}
    <button type="button" class="btn btn-ghost btn-mini" disabled=${!d} onClick=${() => openPort(pid, null)}><${Ic} i="plus"/> ${T("Open port")}</button>
    <div class="hint">${T("A connection to a port of the server arrives at this device, or at an address in a network behind it. Whoever connects needs no VPN.")}</div></div>`;
}

function openPort(pid, row) { pushModal(html`<${PortSheet} pid=${pid} row=${row}/>`); }

function PortSheet({ pid, row }) {
  useStore();
  const [d, load] = usePorts(pid, true);
  const [was, setWas] = useState(row);                        // the stored row this window edits; null = a new one
  const blank = { node: "", port: "", proto: "tcp", net: false, own: "", to: "", to_port: "", any: false, src: "" };
  const from = r => r ? { node: r.node, port: String(r.port), proto: r.proto, net: !!r.to, own: r.iface || "", to: r.to || "", to_port: String(r.to_port),
    any: r.src === "any", src: Array.isArray(r.src) ? r.src.join(", ") : "" } : blank;
  const [f, setF] = useState(() => from(row));
  const [err, setErr] = useState(null);                       // {field, text}
  const [busy, setBusy] = useState(false);
  const [gone, setGone] = useState(false);                    // closed: this window goes, once the question above it has
  useEffect(() => { if (!gone) return; dirtyRef.current = false; const h = setTimeout(closeModal, 50); return () => clearTimeout(h); }, [gone]);
  const dirtyRef = useRef(false), cleanRef = useRef(null), closeRef = useRef(null), first = useRef("");
  const set = o => { setErr(null); setF(x => ({ ...x, ...o })); };
  const nodes = (d && d.nodes) || [];
  if (!first.current) first.current = (nodes.find(n => !n.why) || nodes[0] || {}).node || "";     // once: a later answer must not move the form to another server
  const nid = f.node || first.current;
  const here = nodes.find(n => n.node === nid) || { why: "", nets: [], via: "", conns: [], at: "" };
  const owns = portOwn(pid, nid).map(a => here.conns.find(c => c[0] === a[0]) || a), own = f.own || (owns[0] || [""])[0];      // a connection that is gone stays named: nothing is chosen for the operator
  const lost = !f.net && !!own && !owns.some(a => a[0] === own), pickOwn = owns.length > 1 || lost;
  const conn = here.conns.find(c => c[0] === own) || [];
  const name = Store.nodeName(nid);
  const dirty = JSON.stringify(f) !== JSON.stringify(from(was));
  dirtyRef.current = dirty;
  const live = was && ((d && d.rows) || []).find(r => portKey(r) === portKey(was));
  const says = live ? portSays(live) : null;
  const risk = portRisk(+f.to_port);
  const wasKey = was ? { node: was.node, port: was.port, proto: was.proto, iface: was.iface || "", to: was.to || "", to_port: was.to_port, src: was.src } : null;   // the whole row: the panel refuses when it has changed since
  const send = async () => {
    setBusy(true); setErr(null);
    const next = { node: nid, port: f.port.trim(), proto: f.proto, iface: !f.net && owns.length > 1 ? own : "", to: f.net ? f.to.trim() : "", to_port: f.to_port.trim(),
      src: f.any ? "any" : f.src.split(/[\s,;]+/).filter(Boolean) };
    if (f.net && !next.to) { setBusy(false); setErr({ field: "to", text: T("Enter the address of the computer behind this device.") }); return; }
    if (lost) { setBusy(false); setErr({ field: "to", text: T("Closed: the connection this port led to was removed from {node}. Choose another one.", { node: name }) }); return; }
    const mine = l => (l || []).find(x => x.node === nid && x.port === +next.port && x.proto === next.proto);
    const saved = k => { setWas(k); setF(from(k)); if (cleanRef.current) cleanRef.current(); load(); Store.poll(); };
    try {
      const r = await api.peerUpdate({ peer_id: pid, forward: { was: wasKey, row: next } });
      const kept = r && r.ok && mine((r.data || {}).forwards);
      if (kept) saved(kept);
      else setErr({ field: (r && r.field) || "", text: srvText(r) || T("The port wasn't saved.") });
    } catch (_) {                                              // it may have been saved all the same: sent again, the panel takes it as done
      setErr({ field: "", text: was ? T("The panel didn't answer, so this may not be saved. Press Save again.") : T("The panel didn't answer. Check the connection and try again.") });
    }
    finally { setBusy(false); }
  };
  const away = !!live && live.st === "offline";
  const shut = () => pushModal(html`<${ConfirmSheet} title=${T("Close port {port}?", { port: was.port })} confirmLabel=${T("Close port")} danger=${true}
    body=${away ? T("{node} isn't syncing: the port closes there once it does.", { node: Store.nodeName(was.node) }) : T("Connections open through it now are cut within a few seconds.")}
    onConfirm=${async () => {
      let r; try { r = await api.peerUpdate({ peer_id: pid, forward: { was: wasKey, row: null } }); } catch (_) { r = null; }
      if (r && r.ok) { toast(away ? T("The port closes once {node} syncs.", { node: Store.nodeName(was.node) }) : T("Port closed."), "ok"); setGone(true); Store.poll(); }
      else toast(srvText(r) || T("The panel didn't answer. The port may still be open."), "err");
    }}/>`);
  const pick = (opts, on, fn, label) => html`<div class="dpsw netsw" role="radiogroup" aria-label=${label}>${opts.map(([k, w]) => html`<button type="button" role="radio" disabled=${busy}
    aria-checked=${on === k} class=${on === k ? "on" : ""} onClick=${() => fn(k)}>${w}</button>`)}</div>`;
  const bad = k => err && err.field === k ? " bad" : "";
  const say = (...ks) => err && ks.includes(err.field) ? html`<div class="formmsg err portmsg">${err.text}</div>` : null;
  return html`<${Sheet} title=${was ? T("Port {port} · {node}", { port: was.port, node: Store.nodeName(was.node) }) : T("Open port")} width=${620} dirtyRef=${dirtyRef} cleanRef=${cleanRef} closeRef=${closeRef}
    subject=${{ kind: "peer", id: pid }}
    foot=${html`<${Fragment}>${was ? html`<button class="btn btn-danger" disabled=${busy} onClick=${shut}>${T("Close port")}</button>` : null}<span class="grow"></span>
      <button class="btn btn-ghost btn-dismiss" onClick=${() => (closeRef.current ? closeRef.current() : closeModal())}>${was && !dirty ? T("Close") : T("Cancel")}</button>
      ${was && !dirty ? null : html`<button class="btn btn-primary" disabled=${busy || !d || !!here.why || !f.port.trim() || !f.to_port.trim()} onClick=${send}>${busy ? T("saving…") : was ? T("Save") : T("Open port")}</button>`}<//>`}>
    ${says ? html`<div class=${"portlive" + (says[2] ? " warn" : "")}><span class=${"condot " + says[0]}></span><span>${says[1]}</span></div>` : null}
    <div class="field portfield" data-tracked><label>${T("Port on the server")}</label>
      ${nodes.length > 1 ? pick(nodes.map(n => [n.node, Store.nodeName(n.node)]), nid, k => set({ node: k, own: was && was.node === k ? was.iface || "" : "" }), T("Node")) : null}
      <div class="portline"><span class="portat"><span style=${"color:" + (Store.nodeColor(nid) || "var(--ink)")}>${name}</span><span class="mono faint">${here.at}</span></span>
        <input disabled=${busy} class=${"mono portnum" + bad("port")} value=${f.port} inputmode="numeric" placeholder="8081" aria-label=${T("Port on the server")} autofocus=${!was} onInput=${e => set({ port: e.target.value })}/>
        ${pick([["tcp", "TCP"], ["udp", "UDP"], ["both", T("Both")]], f.proto, k => set({ proto: k }), T("Protocol"))}</div>
      ${say("port", "node", "proto")}
      ${here.why && here.why !== "bridge" && nodeWork(nid) ? html`<${WorkNote} ids=${[nid]}/>` : here.why ? html`<div class="notice warn"><${Ic} i="warn"/><span>${portNodeWhy(here.why, name)}</span></div>`
        : (here.miss || []).length ? html`<div class="hint">${T("The port doesn't answer at {addrs}: it is open only on the addresses of the server's main network card.", { addrs: namedFew(here.miss) })}</div>` : null}</div>
    <div class="field portfield" data-tracked><label>${T("Where it leads")}</label>
      ${pick([[false, T("To this device")], [true, T("To an address behind it")]], f.net, k => set({ net: k }), T("Where it leads"))}
      <div class="portline">${f.net ? html`<input disabled=${busy} class=${"mono" + bad("to")} value=${f.to} placeholder=${(here.nets[0] || "192.168.1.0/24").replace(/\.\d+\/\d+$/, ".10")} aria-label=${T("Address")} autocomplete="off" spellcheck="false" onInput=${e => set({ to: e.target.value })}/>`
        : pickOwn ? pick(owns.map(a => [a[0], a[1] ? a[0] + " · " + a[1] : a[0]]), own, k => set({ own: k }), T("Connection"))
        : html`<span class="portat mono">${(owns[0] || [])[1] || (owns.length ? T("val|auto IP") : "")}</span>`}
        <input disabled=${busy} class=${"mono portnum" + bad("to_port")} value=${f.to_port} inputmode="numeric" placeholder="80" aria-label=${T("Port on the computer")} onInput=${e => set({ to_port: e.target.value })}/></div>
      ${say("to", "to_port")}
      ${f.net ? html`<div class="hint">${d && !here.nets.length ? T("This device carries no network on {node}. Add one in Networks first.", { node: name })
        : T("Give the computer this address for good in its router, or one day the port leads to another device.")}</div>`
        : owns.length > 1 ? html`<div class="hint">${T("This device has several connections to {node}. Choose the one it uses: the port leads to that one only.", { node: name })}</div>` : null}
      ${!f.net && conn[3] && conn[3].many && conn[1] ? html`<div class="hint">${T("This link is on several devices. The port leads to the one that has {ip} now.", { ip: conn[1] })}</div>` : null}
      ${conn[3] && conn[3].raw_out ? html`<div class="hint">${netRawOut()}</div>` : null}</div>
    <div class="field portfield" data-tracked><label>${T("Who may connect")}</label>
      ${pick([[false, T("Only these addresses")], [true, T("Anyone on the internet")]], f.any, k => set({ any: k }), T("Who may connect"))}
      ${f.any ? html`<div class="notice warn"><${Ic} i="warn"/><span>${risk ? html`<b>${T("Port {port} is usually {what}.", { port: f.to_port.trim(), what: risk })}</b> ` : null}${
          T("Programs all over the internet look for open ports and guess passwords. Let in only the addresses you need; another port number on the server doesn't protect.")}</span></div>`
        : html`<input disabled=${busy} class=${"mono" + bad("src")} value=${f.src} placeholder="198.51.100.7, 203.0.113.0/28" aria-label=${T("Only these addresses")} autocomplete="off" spellcheck="false" onInput=${e => set({ src: e.target.value })}/>
          <div class="hint">${T("IPv4 addresses or networks, separated by commas: the public address of the place they connect from.")}</div>`}
      ${say("src", "")}</div>
    <div class="field"><div class="hint">${T("The computer sees the connection coming from the server, not the visitor's own address. If the hosting has a firewall of its own, open the port there too: the panel can't. IPv4 only.")}</div></div>
    ${was && !dirty && live && live.st === "open" ? html`<${PortProbe} pid=${pid} row=${was} at=${here.at} conn=${here.conns.find(c => c[0] === (was.to ? here.via : was.iface)) || here.conns[0] || []}/>` : null}
  <//>`;
}

// «Test from the node» for one port: the same test as in Networks, to the row's own address and port. The node sends it from the
// address a visitor's connection arrives from, so it proves the way from the server to the computer.
function PortProbe({ pid, row, at, conn }) {
  const node = Store.nodeName(row.node), net = !!row.to, addr = row.to || conn[1], sub = conn[2], port = row.proto === "udp" ? null : row.to_port;
  const { test, pending, msg, arm } = useProbe(pid, row.node);
  const [how, setHow] = useState(false);
  const mine = test && test.addr === addr && (test.port || null) === port ? test : null;
  const got = mine && mine.state !== "pending" ? (mine.result || {}).verdict : "", srv = conn[3];
  const v = got === "no_answer" && srv && !srv.online ? "gateway_offline" : got;
  const o = { node, addr, port: port || "" };
  const says = !v ? null
    : v === "answered" ? ["on", port ? T("{addr}:{port} answered through {node}.", o) : T("{addr} answered a ping through {node}. A UDP port itself can't be tested.", o)]
    : v === "refused_port" ? ["blocked", T("{node} reaches {addr}, but nothing there listens on port {port}. Start the program, or correct the port.", o)]
    : v === "no_answer" && net ? ["blocked", T("{node} sent it through the device, which is connected, and {addr} didn't answer. Most often the router doesn't let connections from the tunnel into its network: a Keenetic needs a “Permit” rule for this connection.", o)]
    : v === "no_answer" && srv ? ["blocked", T("{node} reaches the device, but it didn't answer. A firewall on it may be blocking connections from the tunnel.", o)]
    : v === "no_answer" ? ["blocked", T("{node} reaches the device, but it didn't answer. A firewall on it may be blocking connections from the tunnel, or AllowedIPs in its config leave out the tunnel's network {sub}.", { ...o, sub })]
    : netProbeSays(mine, node, srv);
  return html`<div class="field portfield" data-tracked><label>${T("Connection test")}</label><div class="netprobe">
    <button type="button" class="btn btn-ghost" disabled=${pending} onClick=${() => arm(addr, port ? String(port) : "")}>${pending ? T("testing…") : T("Test from the node")}</button>
    ${says ? html`<div class=${"netgw t-" + says[0]}><span class=${"condot " + says[0]}></span><span>${says[1]}</span></div>` : null}
    ${msg ? msg.map(m => html`<div class="netwhy">${m}</div>`) : null}
    ${net && says && says[0] !== "on" ? html`<${Disclosure} title=${T("Set up the device's side")} open=${how} onToggle=${() => setHow(x => !x)}>${conn[3] ? html`<${NetServerSetup} s=${conn[3]} address=${conn[1]}/>` : html`<${NetSetup} sub=${sub || "<tunnel-subnet>"}/>`}<//>` : null}
    <div class="hint">${T("This tests the way from the server to the computer. To check the rest, connect to {at} from outside.", { at: (at || node) + ":" + row.port })}</div></div></div>`;
}

// ── the far side, per kind of device (docs/NETWORKS-PLAN.md §18) ────────────────────────────────────────────────────────
// ⚠️ The first version was one `sysctl -w` + one `iptables -A` for every device: gone at the router's first reboot, and no
// `iptables` at all on current OpenWrt (fw4/nftables). Each recipe below survives a reboot: UCI commits to flash; RouterOS saves as
// you go; Keenetic saves from its web UI; wg-quick re-runs its PostUp on every start and starts at boot. Where the tunnel runs ON
// the network's router, nothing needs translating — the LAN already answers through it. Commands and config lines, never prose.
// ⚠️ ONE SUBNET IS ENOUGH, because the node makes it so: clients of its other interfaces reach a network translated to the gateway
// interface's own address (swg-noded reconcile_net_snat). Before that a router set up exactly this way answered only that subnet —
// measured through a real Keenetic on swgt, 2026-09-17. Re-checked the same day against each vendor's current docs (KeeneticOS 5.x
// labels, fw4, RouterOS 7) and, for Linux, in namespaces: wg-quick fails to start on a `DNS =` line where resolvconf is missing
// (Debian, Raspberry Pi OS), `iptables` is often not installed there, and `enable --now` does not reload a tunnel already up.
// "Route on the router" is gone: it needs the router to pass replies that bypass its connection tracking, which the stock
// firewalls of MikroTik and pfSense drop.
const netAddrMask = sub => {                        // Keenetic asks for the network address and the mask separately
  const m = /^(\d+\.\d+\.\d+\.\d+)\/(\d+)$/.exec(sub || "");
  if (!m || +m[2] > 32) return [sub, ""];
  const bits = +m[2], mask = bits ? (0xffffffff << (32 - bits)) >>> 0 : 0;
  return [m[1], [24, 16, 8, 0].map(sh => (mask >>> sh) & 255).join(".")];
};
const netSetupSnips = sub => ({
  openwrt: ["uci -q delete network.<peer-section>.allowed_ips",   // i18n-keys: shell commands, not prose
    "uci add_list network.<peer-section>.allowed_ips='" + sub + "'",   // i18n-keys: shell commands, not prose
    "uci set network.<peer-section>.route_allowed_ips='1'", "uci commit network",   // i18n-keys: shell commands, not prose
    "uci -q delete firewall.swg", "uci -q delete firewall.swg_lan",   // i18n-keys: shell commands, not prose
    "uci set firewall.swg=zone", "uci set firewall.swg.name='swg'",   // i18n-keys: shell commands, not prose
    "uci set firewall.swg.input='REJECT'", "uci set firewall.swg.output='ACCEPT'", "uci set firewall.swg.forward='REJECT'",   // i18n-keys: shell commands, not prose
    "uci add_list firewall.swg.network='<wg-interface>'",   // i18n-keys: shell commands, not prose
    "uci set firewall.swg_lan=forwarding", "uci set firewall.swg_lan.src='swg'", "uci set firewall.swg_lan.dest='lan'",   // i18n-keys: shell commands, not prose
    "uci commit firewall", "ifup <wg-interface>", "service firewall reload"].join("\n"),   // i18n-keys: shell commands, not prose
  mikrotik: ["/interface wireguard peers set [find interface=<wg-interface>] allowed-address=" + sub,   // i18n-keys: RouterOS commands, not prose
    "/ip route add dst-address=" + sub + " gateway=<wg-interface>"].join("\n"),   // i18n-keys: RouterOS commands, not prose
  linuxConf: ["# under [Interface]", "# (delete the DNS = line)",   // i18n-keys: config lines, not prose
    "PostUp = iptables -t nat -A POSTROUTING -s " + sub + " -o <lan-device> -j MASQUERADE",   // i18n-keys: config lines, not prose
    "PostUp = iptables -I FORWARD -i %i -o <lan-device> -j ACCEPT",   // i18n-keys: config lines, not prose
    "PostUp = iptables -I FORWARD -i <lan-device> -o %i -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT",   // i18n-keys: config lines, not prose
    "PostDown = iptables -t nat -D POSTROUTING -s " + sub + " -o <lan-device> -j MASQUERADE",   // i18n-keys: config lines, not prose
    "PostDown = iptables -D FORWARD -i %i -o <lan-device> -j ACCEPT",   // i18n-keys: config lines, not prose
    "PostDown = iptables -D FORWARD -i <lan-device> -o %i -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT",   // i18n-keys: config lines, not prose
    "# under [Peer]", "AllowedIPs = " + sub].join("\n"),   // i18n-keys: config lines, not prose
  linuxOnce: ["apt install -y iptables",   // i18n-keys: shell commands, not prose
    "echo 'net.ipv4.ip_forward = 1' > /etc/sysctl.d/99-swg-forward.conf",   // i18n-keys: shell commands, not prose
    "sysctl -p /etc/sysctl.d/99-swg-forward.conf",   // i18n-keys: shell commands, not prose
    "wg-quick down <wg-interface> 2>/dev/null", "systemctl enable wg-quick@<wg-interface>",   // i18n-keys: shell commands, not prose
    "systemctl restart wg-quick@<wg-interface>"].join("\n"),   // i18n-keys: shell commands, not prose
});

function NetSetup({ sub }) {
  const [kind, setKind] = useState("openwrt");
  const S = netSetupSnips(sub);
  const [addr, mask] = netAddrMask(sub);
  // Commands go in as variables: T() reads everything before a "|" as a context prefix and would cut the sentence there.
  const uciPeers = "uci show network | grep -E 'wireguard_|amneziawg_'", uciZones = "uci show firewall | grep <wg-interface>";   // i18n-keys: shell commands
  const box = s => html`<div class="netsnip"><pre class="mono nixblock">${s}</pre><button type="button" class="btn btn-ghost btn-mini" onClick=${() => copy(s)}><${Ic} i="copy"/> ${T("Copy")}</button></div>`;
  const kinds = [["openwrt", T("OpenWrt router")], ["mikrotik", "MikroTik"], ["keenetic", "Keenetic"],   // i18n-keys: brand names
    ["linux", T("Linux computer")]];
  return html`<div class="netsetup">
    <div class="hint">${T("The node sends traffic to this device; the device has to pass it on to its network and send the answers back. Where does the tunnel run?")}</div>
    <div class="hint">${T("Every client arrives from {subnet} — the node gives clients of its other interfaces its own address there — so the device only needs to send {subnet} back.", { subnet: sub })}</div>
    <div class="dpsw netsw" role="radiogroup" aria-label=${T("Where the tunnel runs")}>${kinds.map(([k, label]) => html`<button type="button" role="radio"
      aria-checked=${kind === k} class=${kind === k ? "on" : ""} onClick=${() => setKind(k)}>${label}</button>`)}</div>
    ${kind === "openwrt" ? html`
      <div class="hint">${T("On the OpenWrt router itself (22.03 or newer). Put the section name that “{cmd}” prints in place of <peer-section>, and the tunnel's interface name in place of <wg-interface>. Nothing needs translating — the router is already its network's gateway.", { cmd: uciPeers })}</div>
      ${box(S.openwrt)}
      <div class="hint">${T("Saved to the router's memory, so it survives a reboot, and safe to run again. The tunnel must be in no other firewall zone, wan or lan — “{cmd}” should name only swg.", { cmd: uciZones })}</div>` : null}
    ${kind === "mikrotik" ? html`
      <div class="hint">${T("On the MikroTik itself (RouterOS 7), with its WireGuard interface in place of <wg-interface>. Nothing needs translating, and RouterOS saves changes as you make them.")}</div>
      ${box(S.mikrotik)}
      <div class="hint">${T("Keep the tunnel out of the WAN interface list. The stock firewall then lets it reach the network; if yours isn't the stock one, allow forwarding from <wg-interface> to the LAN.")}</div>` : null}
    ${kind === "keenetic" ? html`
      <div class="hint">${T("In the Keenetic web interface (KeeneticOS 5), no commands:")}</div>
      <ol class="netsteps">
        <li>${T("Internet → Other connections → open this WireGuard connection. Check that “Use for accessing the Internet” is off, and in the peer's settings set “Allowed v4 IPs” to {subnet}. Save.", { subnet: sub })}</li>
        <li>${T("Network Rules → Routing → IPv4 routes → Create: “Route to network”, destination network address {addr}, subnet mask {mask}, Interface: this WireGuard connection, “Add automatically” ticked. Save.", { addr, mask })}</li>
        <li>${T("Network Rules → Firewall → IPv4 → Add rule: Interface: this WireGuard connection, Action “Permit”, Source and Destination “Any”, Protocol “IPV4”. Save. The tunnel blocks incoming traffic until it has this rule.")}</li>
      </ol>` : null}
    ${kind === "linux" ? html`
      <div class="hint">${T("On a Linux computer on that network that runs the tunnel with wg-quick — a Raspberry Pi, a NAS, a server; NetworkManager ignores these lines. Add them to its tunnel config, with its network card (the name after “dev” in “ip route show default”) in place of <lan-device>:")}</div>
      ${box(S.linuxConf)}
      <div class="hint">${T("Then run this once, as root, with the tunnel's name in place of <wg-interface>:")}</div>
      ${box(S.linuxOnce)}
      <div class="hint">${T("The rules come back every time the tunnel starts, and the tunnel starts at boot; the computer's own internet stays off the tunnel. If it runs ufw, also run “ufw allow in on <wg-interface>”.")}</div>` : null}
    ${kind !== "linux" ? html`<div class="hint">${T("Devices on the network see these connections come from {subnet}. Some answer only their own network — Windows file sharing and ping, for example — and a computer running its own VPN may send its answers into that VPN. If one doesn't answer, allow {subnet} in its firewall, or route {subnet} to the router on it.", { subnet: sub })}</div>` : null}
    <div class="hint">${T("Windows and macOS can be set up as the gateway, but not with a few lines that survive a restart — use a router or a Linux computer.")}</div>
  </div>`;
}

// The device's side of a csqtt / WDTT connection: there is no config of its own to change, only the router's firewall. ⚠️ Nothing to fill in:
// csq-socks hears the networks from the server, and the OpenWrt command finds the tunnel by the address this server gave the device.
// ⚠️ A FORWARDING OPENS THE HOME TO THE WHOLE ZONE, so it is made only from a zone the tunnel has to itself: with the internet's card in it
// the home would be open to the internet. One section a zone: a second tunnel on the same router must not take the first one's.
export const openLanCmd = addr => [`d=$(ip -o -4 addr | awk '{split($4,a,"/")} a[1]=="${addr}"{print $2; exit}')`,   // i18n-keys: shell commands, not prose
  'z=$(fw4 -q device "$d" 2>/dev/null)',   // i18n-keys: shell commands, not prose
  's=swg_$(echo "$z" | tr -c "A-Za-z0-9\\n" _)_lan',   // i18n-keys: shell commands, not prose
  'if [ -z "$d" ]; then', '  echo "' + T("The tunnel {addr} is not up on this router. Connect it, then copy the command from the panel again.", { addr }) + '"',   // i18n-keys: shell commands, not prose
  'elif [ -z "$z" ]; then', '  echo "' + T("The tunnel is not in the firewall, nothing was changed.") + '"',   // i18n-keys: shell commands, not prose
  'elif [ "$z" = lan ]; then', '  echo "' + T("The tunnel is already in the zone lan, nothing to change.") + '"',   // i18n-keys: shell commands, not prose
  'elif [ "$z" = wan ] || [ "$(fw4 -q zone "$z" | sort -u)" != "$d" ]; then',   // i18n-keys: shell commands, not prose
  '  echo "' + T("Other connections are in the tunnel's firewall zone too, so nothing was changed. Give the tunnel a zone of its own, then run this again.") + '"',   // i18n-keys: shell commands, not prose
  "else", "  uci set firewall.$s=forwarding", '  uci set firewall.$s.src="$z"', "  uci set firewall.$s.dest=lan",   // i18n-keys: shell commands, not prose
  "  uci commit firewall", "  service firewall reload", '  echo "' + T("Done: the home network is open to the tunnel.") + '"', "fi"].join("\n");   // i18n-keys: shell commands, not prose

function NetServerSetup({ s, address }) {
  const [kind, setKind] = useState("openwrt");
  const on = "csq-socks set -networks on", off = "csq-socks set -networks off";   // i18n-keys: shell commands
  const box = c => html`<div class="netsnip"><pre class="mono nixblock">${c}</pre><button type="button" class="btn btn-ghost btn-mini" onClick=${() => copy(c)}><${Ic} i="copy"/> ${T("Copy")}</button></div>`;
  if (s.kind === "csqtt") return html`<div class="netsetup">
    <div class="hint">${T("On the router with csq-socks run one command over SSH. The server tells the router the rest by itself, and it needn't be repeated when the networks change.")}</div>
    ${box(on)}
    <div class="hint">${T("Only the networks set in this device's Networks window are opened. To close them again: {cmd}.", { cmd: off })}</div></div>`;
  return html`<div class="netsetup">
    <div class="hint">${T("The router has to let connections from the tunnel into its home network. Where does the program that connects to this server run?")}</div>
    <div class="dpsw netsw" role="radiogroup" aria-label=${T("Where the tunnel runs")}>${[["openwrt", T("OpenWrt router")], ["keenetic", "Keenetic"]].map(([k, label]) => html`<button type="button" role="radio"
      aria-checked=${kind === k} class=${kind === k ? "on" : ""} onClick=${() => setKind(k)}>${label}</button>`)}</div>
    ${kind === "keenetic" ? html`<div class="hint">${T("Network Rules → Firewall → IPv4 → Add rule: Interface: the tunnel's connection, Action “Permit”, Source and Destination “Any”, Protocol “IPV4”. Save. The tunnel blocks incoming traffic until it has this rule.")}</div>`
      : !address ? html`<div class="hint">${T("Connect the router to this server first: the command appears here once it has an address.")}</div>`
      : html`<div class="hint">${T("Paste it on the router (OpenWrt 22.03 or newer) over SSH as it is, nothing needs changing.")}</div>
        ${box(openLanCmd(address))}
        <div class="hint">${T("It stays after a reboot.")}</div>`}</div>`;
}

const netRawOut = () => T("On this server it works only while the device's app connects in WireGuard mode, not in RAW.");

// Is the router there, and does it carry them? csqtt says which device does; WDTT has no word for it, so only the test can tell.
function NetServerState({ s, node, blocked }) {
  const line = (on, text, tail) => html`<div class=${"netgw" + (on ? " on" : "")}><span class=${"condot " + (on ? "on" : "off")}></span><span>${text}</span>${tail || null}</div>`;
  const rate = rateCell(s.rx_speed, s.tx_speed);
  if (blocked) return null;
  if (s.off) return line(false, T("The device's server on {node} is stopped, so nothing reaches these networks until it runs again.", { node }));
  if (!s.online) return line(false, T("The device is offline, so nothing reaches these networks until it reconnects."));
  if (s.kind === "csqtt" && s.can && s.by) return line(true, T("The router carries these networks, traffic through it:"), rate);
  if (s.kind === "wdtt" && s.can) return html`${line(true, T("The device is connected — traffic through it:"), rate)}
    <div class="netwhy">${T("Whether the router is set up can't be seen from here. “Connection test” shows whether traffic reaches the home network.")}${s.raw_out ? " " + netRawOut() : ""}</div>`;
  return html`${line(true, T("The device is connected, but nobody can reach its networks yet."))}
    ${s.can ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Only a router with OpenWrt and csq-socks 1.3.0 or newer can carry networks; a phone or a computer can't. If this is such a router, allow it once, as described below.")}</span></div>` : null}`;
}

// The device's own routing on this node, as a VALUE on the node's line: the config's AllowedIPs, what it means on hover, and
// the gear that opens the same per-deployment settings as Edit device's. ⚠️ A full tunnel was a yellow warning box on every
// gateway, and it is the normal setup for a phone — it read as "something needs your attention". Only a config that leaves
// the tunnel subnet out (answers never come back) is still a warning, under the line.
function NetRouting({ t, node, sub, pid, onSaved }) {
  const g = t.gateway, p = Store.peer(pid);
  const tg = p && (p.targets || []).find(x => x.node === t.node && x.iface === t.iface);
  const meta = Store.ifaceMeta(t.node, t.iface);
  const fromOv = o => { const r = {}; if (!o) return r;              // roster overrides → the settings sheet's string fields
    if (Array.isArray(o.dns)) r.dns = o.dns.join(", ");
    if (o.mtu != null) r.mtu = String(o.mtu);
    if (o.keepalive != null) r.keepalive = String(o.keepalive);
    if (o.allowed) r.allowed = o.allowed;
    return r; };
  const opts = { ...tgtDefaults(meta), ...fromOv(p && p.overrides), ...fromOv(tg && tg.overrides) };   // target over peer over interface
  const save = async cur => {
    const r = await api.peerUpdateTarget({ peer_id: pid, node: t.node, iface: t.iface, overrides: configOverrides(cur, meta) });
    if (!(r && r.ok)) { toast(srvText(r) || T("Settings weren't saved."), "err"); return; }
    // The QR this panel shows is rebuilt from the stored config, as Edit device does, so it carries the new routing.
    try {
      const c = p && await getConfig(p.pubkey, t.node, t.iface);
      if (c) { const s = parseFullConf(c);
        (Store.sessionConfigs[p.pubkey] = Store.sessionConfigs[p.pubkey] || {})[tkey(t.node, t.iface)] = buildConf({ privkey: s.privkey, address: s.address,
          dns: String(cur.dns).split(",").map(x => x.trim()).filter(Boolean), mtu: String(cur.mtu).trim() || 1280, awg_params: s.awg_params,
          server_pubkey: s.server_pubkey, psk: s.psk, endpoint: s.endpoint, allowed: String(cur.allowed).trim() || "0.0.0.0/0, ::/0", keepalive: String(cur.keepalive).trim() }); }
    } catch (_) { /* the roster copy is saved; only this browser's QR stays as it was */ }
    Store.configEpoch++;
    toast(T("Saved. The device uses the new settings once its config is re-imported."), "ok");
    await Store.poll();
    if (onSaved) onSaved();
  };
  const says = g.no_return
    ? T("This device's config doesn't route {subnet}, so its answers to clients leave through its own internet connection and never arrive. Add {subnet} with the gear, then re-import its config.", { subnet: sub })
    : g.full_tunnel
      ? T("This device's config sends all its traffic into the tunnel — the usual setup for a phone or laptop.") + " " + T("To carry only this device's networks, set the routing to {subnet}.", { subnet: sub })
      : T("This device's config sends only {allowed} into the tunnel; everything else uses its own internet connection.", { allowed: g.allowed });
  return html`<span class="netroute">
    ${/* left-anchored, not alignRight: only that placement is clamped into the viewport, and on a phone the value sits at the
          right edge — alignRight hung the bubble off the left side. */""}
    <${Popover} hoverOnly cls="netroute-pop" popCls="netroute-bub"
      trigger=${html`<span class=${"netroute-v mono" + (g.no_return ? " bad" : "")}>${g.allowed}</span>`}>
      <span class="netroute-h">${T("Client allowed IPs (routing)")}</span>${says}<//>
    <button type="button" class="btn btn-mini ico topt-gear" title=${T("Settings for this connection (DNS, MTU, routing)")}
      aria-label=${T("Settings for this connection (DNS, MTU, routing)")} onClick=${() => openTargetSettings({ node: t.node, iface: t.iface, opts, meta, onSave: save })}><${Ic} i="gear"/></button>
  </span>`;
}

function NetNode({ t, open, toggle, kaOff, pid, testable, stored = [], onSaved }) {
  const node = Store.nodeName(t.node);
  // `pending` = sent to the node and not routed there yet (swg-noded net_carried). It still counts as what saving means —
  // who can reach it, whose routing leaves it out, the far-side setup — just not as "carried".
  const active = t.networks.filter(n => n.state === "active" || n.state === "pending");
  const sub = t.subnet || "<tunnel-subnet>";
  const srv = t.server || null;                          // a csqtt / WDTT device: its server's word stands where the gateway's row does
  const off = !!(srv && srv.off), waits = off || !!(srv && srv.can && srv.kind === "csqtt" && !srv.by);
  return html`<div class="netnode">
    <div class="netnode-h"><span class="nm" style=${"color:" + (Store.nodeColor(t.node) || "var(--ink)")}>${node}</span><span class="tp">${t.iface}</span>${t.address
        ? html`<span class="tp netaddr" title=${T("This device's address on {node}", { node })}>${t.address}</span>` : null}
      ${t.gateway && t.gateway.allowed != null ? html`<span class="grow"></span><${NetRouting} t=${t} node=${node} sub=${sub} pid=${pid} onSaved=${onSaved}/>` : null}</div>
    ${/* P3 evidence: is the gateway there to carry anything? Its traffic is the device's own and its networks'
          together — wg counts per peer — so it is labelled as traffic THROUGH the device. */""}
    ${srv ? html`<${NetServerState} s=${srv} node=${node} blocked=${t.networks.some(n => n.why === "blocked")}/>` : null}
    ${t.gateway ? html`<div class=${"netgw" + (t.gateway.online ? " on" : "")}>
      <span class=${"condot " + (t.gateway.online ? "on" : "off")}></span>
      <span>${!t.gateway.reported ? T("{node} doesn't list this device yet.", { node })
        : t.gateway.online ? T("The device is connected — traffic through it:")
        : T("The device is offline, so nothing reaches these networks until it reconnects.")}</span>
      ${t.gateway.online ? html`${rateCell(t.gateway.rx_speed, t.gateway.tx_speed)}${xferCell(...dlul(t.gateway.rx_bytes, t.gateway.tx_bytes))}` : null}
    </div>` : null}
    ${kaOff ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("This device's config for {node} sends no keepalive, so {node} loses its session when the device goes quiet — and these networks with it. Set a keepalive on that connection.", { node })}</span></div>` : null}
    ${/* Only a config that cannot work stays a warning (network_report gateway.no_return); the routing itself is on the line
          above, with its meaning on hover and the gear to change it. */""}
    ${t.gateway && t.gateway.no_return ? html`<div class="notice warn"><${Ic} i="warn"/><span>${
        T("This device's config for {node} doesn't route {subnet}, so its answers to clients leave through its own internet connection and never arrive. Add {subnet} to its routing with the gear above and re-import its config.", { node, subnet: sub })}</span></div>` : null}
    ${/* What a router with that routing needs for the devices behind it; to a phone it says nothing wrong. WireGuard / AmneziaWG alone
          have a gateway row. */""}
    ${t.gateway && t.gateway.full_tunnel ? html`<div class="hint netnat">${
        T("Turn on NAT (masquerading) for this tunnel on the router, otherwise devices behind it have no internet through {node}, or bypass blocking and routing.", { node })}</div>` : null}
    <div class="netlist">${t.networks.map(n => html`<span class=${"nettag s-" + n.state}><span class="mono">${n.prefix}</span><em>${
      waits && stored.includes(n.prefix) && (n.state === "active" || n.state === "pending") ? (off ? T("waiting for the server") : T("waiting for the router"))
      : n.state === "active" ? (srv && srv.kind === "wdtt" ? T("server ready") : T("carried"))
      : n.state === "pending" ? (stored.includes(n.prefix) ? T("waiting for {node}", { node }) : T("carried once saved"))
      : n.state === "refused_by_node" ? T("refused by the node") : T("not carried")}</em></span>`)}
      ${active.length && !waits ? html`<span class="grow"></span><${NetCounts} t=${t} node=${node}/>` : null}</div>
    ${/* A restriction the node could not apply is not a number — nobody reaches the networks there, so it stays a line. */""}
    ${t.share && t.share.node && t.share.node.ok === false ? html`<div class="netref"><div><${Ic} i="warn"/><span>${T("{node} couldn't apply the restriction, so nobody reaches these networks there until it can: {detail}",
        { node, detail: t.share.node.detail || t.share.node.why || "" })}</span></div></div>` : null}
    ${!waits && t.networks.some(n => n.state === "pending" && stored.includes(n.prefix))
      ? html`<div class="netwhy">${T("{node} hasn't routed it yet — it does on its next sync, usually within a minute.", { node })}</div>` : null}
    ${/* One line per REASON, not per network: two networks refused for the same node-wide reason ("can't restrict") printed
          the identical sentence twice, under a warning that had already said it. */""}
    ${/* `share_unsupported` is left to the warning at "Who can reach these networks", which names the node and the way out;
          repeated here it was the same news twice in one window. */""}
    <${WorkNote} ids=${[t.node]}/>
    ${[...new Set(t.networks.filter(n => n.state !== "active" && n.state !== "pending" && n.why !== "share_unsupported" && !(nodeWork(t.node) && NET_WORK_WHY.has(n.why)))
        .map(n => netWhy(n, node)))].map(s => html`<div class="netwhy">${s}</div>`)}
    ${/* NETWORKS §17 F1: the device is blocked or expired, so its networks go nowhere — and the people who used them are
          not told by anything on their side. Said here, where the block is visible, with the list one click away. */""}
    ${t.lost ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Blocked, so {peers} of {users} lose these networks until it is unblocked — their devices keep sending that traffic into the tunnel, where nothing answers.",
        { peers: plural(t.lost.peers, "device"), users: plural(t.lost.users, "gen|user") })}</span></div>
      <${Disclosure} title=${T("Who loses these networks: {peers}", { peers: plural(t.lost.total, "device") })}
        open=${!!open[t.node + "|l"]} onToggle=${() => toggle(t.node + "|l")}>
        <${NetPagedRows} rows=${t.lost.list} total=${t.lost.total}
          render=${w => html`<div class="netwiden" key=${w.peer_id}><span class="grow">${netPeerName(w.peer_id)}</span><span class="tp">${w.iface}</span></div>`}/>
      <//>` : null}
    ${/* NETWORKS §17 F5: Force DNS on this node answers every lookup itself; the node lets DNS to this network through, so
          names on it resolve — and a client that uses a resolver there skips Force DNS for everything it looks up. */""}
    ${t.force_dns ? t.force_dns.exempt.map(p => html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Clients of {ifaces} on {node} that use a DNS server on {p} skip Force DNS: those lookups aren't blocked or routed by name.",
        { ifaces: t.force_dns.ifaces.join(", "), node, p })}</span></div>`) : null}
    ${t.widen_total ? html`<${Disclosure} title=${T("Narrowed routing, can't reach it: {peers}", { peers: plural(t.widen_total, "device") })}
        open=${!!open[t.node + "|w"]} onToggle=${() => toggle(t.node + "|w")}>
      <${NetPagedRows} rows=${t.widen} total=${t.widen_total}
        render=${w => html`<div class="netwiden" key=${w.peer_id + "|" + w.iface}><span class="grow">${netPeerName(w.peer_id)}</span><span class="tp">${w.iface}</span>
          <span class="mono faint">${w.allowed}</span>
          <button class="btn btn-ghost btn-mini" onClick=${() => { const q = Store.peer(w.peer_id); if (q) openEditPeer(q, { node: t.node, iface: w.iface }); }}>${T("Edit routing")}</button></div>`}/>
      <div class="hint">${T("A widened device reaches these networks only after its user re-imports the config or refreshes their subscription.")}</div>
    <//>` : null}
    ${active.length ? html`<${Disclosure} title=${T("Set up the device's side")} open=${!!open[t.node + "|s"]} onToggle=${() => toggle(t.node + "|s")}>
      ${srv ? html`<${NetServerSetup} s=${srv} address=${t.address}/>` : html`<${NetSetup} sub=${sub}/>`}
    <//>` : null}
    ${/* The test is a tool, not a status: it lives last, folded, after the setup it checks. Only for what is SAVED (a draft
          network is carried nowhere, so the panel would refuse the test), and only where something can carry it. */""}
    ${testable && (t.gateway || (srv && srv.can)) && t.networks.some(n => n.state !== "inert") ? html`<${Disclosure} title=${T("Connection test")}
        open=${!!open[t.node + "|t"]} onToggle=${() => toggle(t.node + "|t")}>
      <${NetProbe} pid=${pid} nid=${t.node} node=${node} nets=${t.networks.filter(n => n.state !== "inert").map(n => n.prefix)} restricted=${!!t.share} srv=${srv}/>
    <//>` : null}
  </div>`;
}

// ── node sheets ──
export function openNodeCreate() { openModal(html`<${NodeCreateSheet}/>`); }
/* Sentences with a styled run (a bold name, a bold warning, a link) inside them. Each is ONE key with a
   marker, split around the styled element — see Tsplit in js/i18n.js. */
function recoversAs(name, method) {
  const [a, r1] = Tsplit("This recovers {name} as {method} — the method it was already running, so its turn-proxies and interfaces are kept. To switch methods, convert the node instead.", "name");
  const [b, c] = [r1.split("{method}")[0], r1.split("{method}").slice(1).join("{method}")];
  return html`<${Fragment}>${a}<b>${name}</b>${b}<b>${method}</b>${c}<//>`;
}
function meshElsewhere() {
  const [a, b] = Tsplit("Mesh settings (ingress address, subnet, port, prefix, AWG) for this node are configured in {where} — select this node there.", "where");
  return html`<${Fragment}>${a}<a href="#/panel/settings">${T("Panel settings → Network")}</a>${b}<//>`;
}
function migrateIntro(name) {
  const [a, r1] = Tsplit("This gives you a one-line command to run on the {newbox}. It pulls everything the panel holds for {name} — its interfaces with their original keys and settings, its turn-proxies, its place in the mesh — so the node comes back as itself.", "newbox");
  const [b, c] = [r1.split("{name}")[0], r1.split("{name}").slice(1).join("{name}")];
  return html`<${Fragment}>${a}<b>${T("new box")}</b>${b}<b>${name}</b>${c}<//>`;
}
/* T-10's opening line, and it exists to say the one thing that surprises people: NOTHING HAPPENS TO THE
   BOX. Migrate rebuilds the node somewhere else; Transfer leaves it exactly where it is and changes only
   which panel it answers to. */
function transferIntro(name) {
  const [a, r1] = Tsplit("This hands {name} to another panel. The server itself is {untouched} — same box, same interfaces, same addresses — it just starts syncing over there. Its users, their devices and their stored configs go with it.", "name");
  const [b, c] = [r1.split("{untouched}")[0], r1.split("{untouched}").slice(1).join("{untouched}")];
  return html`<${Fragment}>${a}<b>${name}</b>${b}<b>${T("not touched at all")}</b>${c}<//>`;
}
function restoreOrMigrateIntro(name) {
  const [a, r1] = Tsplit("{name} isn't reporting. This gives you a one-line command that rebuilds it from what the panel holds — run it on the {either}. Either way the node comes back as itself, with its interfaces, keys and turn-proxies.", "name");
  const [b, c] = [r1.split("{either}")[0], r1.split("{either}").slice(1).join("{either}")];
  return html`<${Fragment}>${a}<b>${name}</b>${b}<b>${T("same box, a damaged one, or a brand-new one")}</b>${c}<//>`;
}
function oldBoxLive(name, when) {
  // ⚠️ no `vars` here: passing {when} through T would interpolate it, leaving nothing to split on — the
  // whole remainder becomes `b` and the value renders TWICE. A marker is either a variable or a split point.
  const [a, r1] = Tsplit("{name} was migrated {when}. The old box is still running and still serving the devices it had — it simply stopped syncing with this panel. Nothing on it was changed.", "name");
  const [b, c] = [r1.split("{when}")[0], r1.split("{when}").slice(1).join("{when}")];
  return html`<${Fragment}>${a}<b>${name}</b>${b}<b>${when}</b>${c}<//>`;
}

/* What the arming actually did, shown ABOVE the command that must not be run until it has been read.
   There is no dry-run: arming IS how these lists are computed, so this is the only moment they exist —
   after the token is rotated and before the box is wiped, which is exactly when they are useful.
   `no_escrow` is the one that costs a user something, so it is the one that shouts. (T-11 refines the
   presentation; it does not own whether the operator is told.) */
export function RebuildOutcome({ d, preview }) {
  /* TWO BLOCKS, and every line names the thing before its fate.
     The first version wrote each fact as a sentence ending in a list of names — "The panel holds no config
     for these …: awg9, awg1, wg0" — which never said what the names WERE, and folded three different
     reasons into one wording that fitted none of them. So: what will not survive, then what will, each as
     labelled rows in the `ifrow` form this sheet already uses for addresses. The label is the category and
     the value is the thing it happened to, which is the question an operator actually has.

     `preview` = shown by T-11's pre-flight, before anything is armed. Every line reads as a prediction
     either way; only the rollback block below is past tense, and both confirm sheets already say that in
     their own words, so the preview drops it rather than repeating it wrongly. */
  if (!d) return null;
  const armed = d.armed || [], ne = d.no_escrow || [], un = d.unrestorable || [];
  const turn = d.turn || [], addr = (d.address || []).filter(a => a && a.action);
  const fam = d.turn_family || [];
  const exits = d.exits || [], signins = d.signins || [];
  const orph = d.orphan_escrow || [], incomp = d.incomplete || [], tdead = d.turn_dead || [];
  const row = (label, value) => html`<div class="ifrow"><span class="l">${label}</span><span class="r">${value}</span></div>`;

  /* WHAT COMES BACK — three rows, named the way the node names them. The first cut had six, and they were
     six ANSWERS to questions nobody asked: which keys came out of the vault, that csqtt regenerates its own
     owner password, that a WDTT server takes its config from the panel and its users from the roster. All
     true, all mechanism, and between them they buried the only thing an operator is reading this box for —
     WHICH INTERFACES COME BACK. A turn-family server is an interface here because that is what it is on the
     node page and on the box; splitting it out was the panel explaining its own internals. */
  const kept = [
    (armed.length || fam.length)
      ? [T("Interfaces"), [...armed, ...fam.map(x => x.iface)].join(", ")] : null,
    turn.length ? [T("Turn proxies"), turn.join(", ")] : null,
    exits.some(x => x.fate === "back") ? [T("restore|Exits"), exits.filter(x => x.fate === "back").map(x => exitLabel(x, null)).join(", ")] : null,
    /* Names, not "2 links" — a count is the one row that cannot be matched to anything on the box. */
    (d.mesh_ifaces || []).length ? [T("Mesh links"), (d.mesh_ifaces || []).join(", ")] : null,
  ].filter(Boolean);

  /* WHAT DOESN'T — the same three sections, but per ITEM and with the reason, because here the reason is
     the whole message. One name can carry several (unrestorable AND no escrow AND missing its MTU), so
     they are collected by name and joined rather than listed as three separate rows about one interface. */
  const lostBy = new Map();      // name -> { proxy: bool, why: [reason, ...] }
  const note = (name, why, proxy) => {
    if (!name || !why) return;
    const e = lostBy.get(name) || { proxy: !!proxy, why: [] };
    if (proxy) e.proxy = true;
    if (!e.why.includes(why)) e.why.push(why);
    lostBy.set(name, e);
  };
  /* The reason is phrased HERE, from the structured fields, not taken from the server's `why`. Two reasons,
     and the second is the one that decided it: these render beside a name, so they have to be a clause and
     not a paragraph — the server's `why` is a full explanation written for the API; and the server's copy
     is not translatable (the i18n extractor cannot take `"why":` wholesale, because the same key carries
     the fingerprint diff's `%s`-formatted diagnostics, which its own gate rejects). An unknown shape still
     falls back to `why`, so a category added server-side reads as English rather than vanishing. */
  const famNames = new Set(fam.map(x => x && x.iface));
  const REASON = {
    unrecorded_turn: x => (x.users
      ? T("no record here — neither it nor its {v1} come back", { v1: plural(x.users, "device") })
      : T("no record here — it does not come back")),
    unrecorded: () => T("no record here — it comes back only if the box's own configuration recreates it"),
    no_config: () => T("the panel never captured a config for it — it can only be recreated fresh"),
    turn: () => T("unknown fork or unreadable bind — re-add this proxy by hand"),
  };
  for (const x of un) {
    if (!x || !x.iface) continue;
    note(x.iface, (REASON[x.kind] || (() => x.why))(x), x.kind === "turn");
  }
  for (const x of ne) {
    note(x && x.iface, famNames.has(x && x.iface)
      ? T("no usable escrow for its identity — it comes back holding, and recreating it re-keys every user")
      : T("no escrow and no key backup — it comes back with a new key, so its clients re-import"));
  }
  for (const x of orph) note(x && x.iface, T("its escrowed key opens for nobody — re-seal it before the box is wiped"));
  for (const x of incomp) {
    note(x && x.iface, T("comes back without its {v1}", {
      v1: (x.missing || []).map(ifFieldLabel).join(", ") }));
  }
  for (const x of tdead) {
    note(x && x.service, T("forwards to {v1}, which is not coming back", { v1: x && x.iface }), true);
  }
  const lostRows = kind => [...lostBy.entries()].filter(([, e]) => !!e.proxy === kind)
    .map(([name, e]) => html`<div class="ifrow" style="align-items:baseline">
      <span class="l" style="font-weight:600;white-space:nowrap">${name}</span>
      <span class="r" style="text-align:left;opacity:.85">${e.why.join(" · ")}</span></div>`);
  const lostIf = lostRows(false), lostTp = lostRows(true);
  // what only the server itself holds: an exit's device or account, a sign-in for calls
  const EXIT_FATE = {
    device: T("its device was set up on the server by hand — on a new server, set it up again"),
    gone: T("the panel knows only its name — on a new server, add it again"),
    account: T("a new server gets a new Cloudflare account, so another address"),
    account_kept: T("a new server gets a new Cloudflare account, so another address — the old account can be put back in the exit's settings"),
  };
  const own = (name, why) => html`<div class="ifrow" style="display:block">
      <div style="font-weight:600">${name}</div><div style="opacity:.85">${why}</div></div>`;
  const lostEx = exits.filter(x => EXIT_FATE[x.fate]).map(x => own(exitLabel(x, null), EXIT_FATE[x.fate]));
  const lostIn = signins.map(x => own(x.iface || T("Calls from the server"), x.kind === "dion"
    ? T("signed in to Dion — on a new server, sign in again") : T("signed in to VK — on a new server, sign in again")));
  const lost = lostIf.length || lostTp.length || lostEx.length || lostIn.length;

  /* Two boxes, and the colour is still the summary: DANGER when something comes back re-keyed or a server
     the panel never recorded does not come back at all — the two cases with a guaranteed cost to the people
     using them. */
  const danger = ne.length || un.some(x => x && x.kind === "unrecorded_turn");
  const box = (cls, icon, heading, rows, tail) => html`<div class=${"notice " + cls}>
    <${Ic} i=${icon}/>
    <div style="flex:1;min-width:0">
      <b>${heading}</b>
      <div class="ifcard-rows" style="margin-top:7px">${rows.map(([l, v]) => row(l, v))}</div>
      <div style="margin-top:8px">${tail}</div>
    </div>
  </div>`;
  const sect = (title, rows) => (rows.length ? html`<${Fragment}>
      <div class="seclabel" style="margin:10px 0 4px">${title}</div>
      <div class="ifcard-rows">${rows}</div><//>` : null);
  /* ADDRESSES BELONG IN HERE, not in a bare section of their own below the green box. They are the same
     KIND of thing as the rows above them — something to notice before you go, not a blocker — and putting
     them outside every box left them reading as body text nobody had classified, after two boxes that had
     been. The heading follows the tone: a genuine loss still says so. */
  /* ONE ROW PER THING, but only the things that CHANGE — which is what makes naming them worth the room
     again. Everything derived (a hostname endpoint, a wildcard bind, an auto source) is silent, so a row
     here is always an address somebody typed. Name it, put the port with the name where it never changes,
     and keep the mapping to hosts alone. The earlier version fought a dotted record path against a quoted
     sentence in two columns and both wrapped; the one before this collapsed to the address and lost which
     server it belonged to. */
  const hostOf = v => String(v == null ? "" : v).replace(/:\d+$/, "");
  const portOfAddr = v => { const m = String(v == null ? "" : v).match(/:(\d+)$/); return m ? ":" + m[1] : ""; };
  const addrLabel = a => {
    const p = String(a.path || "").split(".");
    const port = portOfAddr(a.from);
    const svc = n => forkLabel(turnFork(String(n || "")));   // the fork's name, never the id in its service name
    if (p[0] === "turn" && p.length >= 3) return svc(p.slice(1, -1).join(".")) + port + " " + T("word|endpoint");
    if ((p[0] === "wdtt" || p[0] === "csqtt") && p.length >= 3) return p[1] + port + " " + T("word|endpoint");
    if (p[0] === "ifaces" && p[2] === "endpoint_host") return p[1] + port + " " + T("word|endpoint");
    if (p[0] === "ifaces" && p[2] === "egress_ip") return p[1] + " " + T("word|egress");
    // another server's rules chose to leave THIS node by that address (`pin.<server>.<interface|default>`)
    if (p[0] === "pin" && p.length >= 3)
      return Store.nodeName(p[1]) + " · " + (p[2] === "default" ? T("Default exit") : p[2]) + " · " + T("As address");
    // a mesh link's own dial setting naming the old box (`mesh.<server>.<peer>.<dial_src|dial_endpoint>`), the link sheet's words
    if (p[0] === "mesh" && p.length >= 4)
      return Store.nodeName(p[1]) + " → " + Store.nodeName(p[2]) + " · " + (p[3] === "dial_src" ? T("Dial source IP") : T("Dial endpoint IP"));
    return { default_egress_ip: T("this node") + " " + T("word|egress"),
             panel_ip: T("word|panel source"),
             mesh_egress_ip: T("word|mesh source"),
             endpoint_host: T("this node") + " " + T("word|endpoint") }[a.path] || a.path;
  };
  const addrRows = (addr || []).map(a => html`<div class="ifrow addrrow">
    <span class="l addr">${addrLabel(a)}</span>
    <span class="r addr">${a.from !== undefined
      ? html`${hostOf(a.from) || T("val|auto")} <span class="faint">→</span> ${hostOf(a.to) || T("val|auto")}`
      : a.action}</span></div>`);
  const lostBody = html`<div style="margin-top:2px">
    ${sect(T("Interfaces"), lostIf)}${sect(T("Turn proxies"), lostTp)}${sect(T("restore|Exits"), lostEx)}${sect(T("Accounts for calls"), lostIn)}${sect(T("Addresses"), addrRows)}
    ${addr.length ? html`<div style="margin-top:6px">${T("The panel changes these for you when the node comes back. An address of the old box cannot be bound on the new one, and its address is not known yet — so a listener becomes 0.0.0.0, which is every address the new box turns out to have, and a source address becomes auto. Clients are unaffected either way: a wildcard listener is what tells the panel to advertise this node's ingress name, exactly as a wg/awg interface already does. Anything not listed keeps what it has.")}</div>` : null}
  </div>`;
  return html`<${Fragment}>
    ${lost || addr.length ? html`<div class=${"notice " + (danger ? "danger" : "warn")}>
      <${Ic} i="warn"/>
      <div style="flex:1;min-width:0">
        <b>${danger ? T("What the panel can't bring back") : T("Worth knowing before you do this")}</b>
        ${lostBody}
        ${/* No closing sentence. Every row already carries its own reason — that is what made a blanket
              one wrong twice over: it first claimed nothing could be restored while the list above it said
              otherwise, and then, reworded, restated what each line had just said. A description in this
              box belongs to a SECTION, in the box's own colour; there is nothing left to say about all of
              them at once. */''}
      </div>
    </div>` : null}
    ${kept.length ? box("ok", "check", T("What comes back as it is"), kept,
        T("The configs your users already have keep working — nothing has to be re-sent.")) : null}

    ${preview ? null : d.superseded
      ? html`<div class="notice"><${Ic} i="info"/><span>${T("The old box keeps running and keeps serving its devices — it just stops syncing here. One click rolls this panel back to it, from the badge on the node, for as long as you keep it.")}</span></div>`
      : html`<div class="notice warn"><${Ic} i="warn"/><span>${T("No rollback point was kept: this node wasn't reporting, so there was nothing running to roll back to. The command below is the way back.")}</span></div>`}
  <//>`;
}

/* The count is bold and its clause changes with the number, so English needs two whole sentences (a plural
   table cannot fix "1 peers is dropped"); Russian gets its three forms from plural() inside one of them. */
function forceRemoveWarn(name, onlyHere) {
  const dropped = onlyHere
    ? T("{n} that live only here are dropped", { n: plural(onlyHere, "device") })
    : T("devices that live only here are dropped");
  const [a, r1] = Tsplit("This cuts {name} off {now} without waiting for it to confirm — {dropped}. Use this only when the server is unreachable. This can't be undone.", "name", { dropped });
  const [b, c] = [r1.split("{now}")[0], r1.split("{now}").slice(1).join("{now}")];
  return html`<${Fragment}>${a}<b>${name}</b>${b}<b>${T("immediately")}</b>${c}<//>`;
}
function flaggedForRemoval() {
  const [a, r1] = Tsplit("{flagged} Run the command below on the node — it'll sign off and disappear here automatically. If you've lost access to the server, use {force} to cut it off.", "flagged");
  const [b, c] = [r1.split("{force}")[0], r1.split("{force}").slice(1).join("{force}")];
  return html`<${Fragment}>${a}<b>${T("Flagged for removal.")}</b>${b}<b>${T("Force remove now")}</b>${c}<//>`;
}

export function NodeCreateSheet() {
  const [name, setName] = useState(""); const [color, setColor] = useState({ ...NODE_CREATE_DEFAULT }); const [msg, setMsg] = useState(null);
  const nameBad = name.trim() && !V.nodeName(name);
  const create = async () => {
    if (!name.trim()) return setMsg({ k: "err", t: T("Give the node a name.") });
    if (!V.nodeName(name)) return setMsg({ k: "err", t: T("Name: 1–40 chars, letters/digits/-/_ only.") });
    setMsg({ k: "work", t: T("creating…") });
    const r = await api.nodeCreate({ name: name.trim(), endpoint_host: "", color });
    if (!r.ok) return setMsg({ k: "err", t: srvText(r) || T("couldn't create node") });
    await Store.poll(); openModal(html`<${NodeTokenSheet} name=${r.data.name} token=${r.data.token} isNew=${true}/>`);
  };
  return html`<${Sheet} title=${T("Add node")}
    foot=${footRow({ onCancel: closeModal, onAction: create, action: T("Create node") })}>
    <div class="field"><label>${T("Name")}</label>
      <div class="namerow"><input autofocus class=${nameBad ? "bad" : ""} value=${name} onInput=${e => setName(e.target.value)} placeholder="msk-edge1" autocomplete="off"/>
        <${ThemedSwatch} val=${color} title=${T("Node colour")} onChange=${setColor} sample=${(c) => html`<span class="tg" style=${"background:color-mix(in srgb," + c + " 16%,transparent);color:" + c}>${name.trim() || T("tag|node")}</span>`}/></div>
      <div class=${"hint" + (nameBad ? " err" : "")}>${nameBad ? T("1–40 chars: letters, digits, - or _ only.") : T("A label for this node — you can rename it anytime. The swatches set its colour per theme.")}</div></div>
    <p class="hint appcode-ask">${T("Setting up from the CSQTT app?")} <button type="button" class="linkbtn" onClick=${() => openModal(html`<${AppCodeSheet}/>`)}>${T("Code for the app")}</button></p>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}
/* «Code for the app» — the one-time code that pairs the CSQTT app with this panel (1.8.12 item 27). The PANEL builds the
   string (it knows its certificate and the address nodes dial; a browser on a tunnel knows neither) and stores nothing.
   · a fresh code each time the sheet opens, and again by itself when the code's time is up — one timer per code, nothing
     ticks — so an open sheet never shows a dead code
   · it says when it worked: an app that appears in the panel's list while the sheet is open is the one that used the
     code. The admin sees which phone it was; a name they do not know is revoked in Settings → Integrations → Apps.
   No node record is made by opening it. */
export function AppCodeSheet() {
  useStore();
  const apps = (((Store.panelSettings || {}).api) || {}).apps || [];
  const idOf = a => a.id + "|" + a.created;                   // a phone that pairs AGAIN keeps its id: `created` is that pairing's
  const had = useRef(null); if (had.current === null) had.current = new Set(apps.map(idOf));
  const added = apps.find(a => !had.current.has(idOf(a)));
  const [st, setSt] = useState({ k: "work" });                // work · code {code, expires} · err {t}
  const live = useRef(true);
  const ask = async () => {
    let r;
    try { r = await api.appCode(); } catch (e) { r = { ok: false }; }   // a network error, the request's timeout, a proxy's own page
    if (live.current) setSt(r.ok ? { k: "code", code: r.data.code, expires: r.data.expires } : { k: "err", t: srvText(r) || T("Request failed.") });
  };
  useEffect(() => { ask(); return () => { live.current = false; }; }, []);
  useEffect(() => {                                           // this code's own end → the next one, asked once; a failed ask → again in 10 s
    if (added || (st.k !== "code" && st.k !== "err")) return;
    const id = setTimeout(ask, st.k === "err" ? 10000 : Math.max(1000, st.expires * 1000 - panelNow()));
    return () => clearTimeout(id);
  }, [st, !!added]);
  // The code in the box every config and subscription link is shown in (.turncfg-tawrap): whole, full width, and a click
  // or a tap on it copies it. Where that box has its corner icon, this one has a Copy button (operator, 2026-11-27).
  const ta = useRef(null);
  useEffect(() => { autoGrow(ta.current); }, [st.code || ""]);   // as tall as the wrapped code: no scroll, as every link box
  const copyCode = () => copy(st.code, T("Code copied"));
  // the code's last minute on THIS screen's clock (`expires` is the panel's)
  const until = st.k === "code" ? new Date(st.expires * 1000 + clock.skewMs).toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit" }) : "";
  return html`<${Sheet} title=${T("Code for the app")} foot=${footRow({ onCancel: closeModal, cancelLabel: T("Close") })}>
    ${added ? html`<div class="notice ok"><${Ic} i="check"/><span>${T("App added: {v1}", { v1: added.label })}</span></div>`
      : st.k === "err" ? html`<div class="formmsg err">${st.t}</div>`
      : st.k === "work" ? html`<div class="turncfg-qr qr-pending">${T("generating…")}</div>`
      : html`<div class="turncfg-qr appcode-qr"><${QR} conf=${st.code} label=${esc(T("Code for the app"))}/></div>
          <div class="turncfg-tawrap appcode-box"><textarea class="turncfg-ta" readonly spellcheck="false" data-noautofocus ref=${ta}
              onClick=${e => { e.target.select(); copyCode(); }}>${st.code}</textarea>
            <button class="btn btn-mini" onClick=${copyCode}><${Ic} i="copy"/> ${T("Copy")}</button></div>
          <p class="hint">${T("Scan it in the CSQTT app, or copy it there.")} ${T("Valid until {v1}, once.", { v1: until })}</p>`}
    <p class="hint">${T("The app will be able to add nodes, and create, restart and delete CSQTT servers.")}</p>
  <//>`;
}
export const BOOTSTRAP_URL = "https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh";
// The one-liner every screen hands out: `sudo bash -c "$(curl …)" -- <args>`, never `curl … | sudo bash -s <args>`. Under the
// pipe, sudo-rs (Ubuntu 26.04's sudo) runs the script in the background of the terminal and its first question freezes it
// (bootstrap.sh _swg_tty_fg; client report 2026-10-06). Handed to `bash -c`, sudo's stdin is the terminal — with sudo-rs
// and classic sudo alike, root or not. transfer_parse (the panel) reads both shapes, so commands already copied still work.
export const bootCmd = args => `sudo bash -c "$(curl -fsSL ${BOOTSTRAP_URL})" -- ${args}`;

/* Enrolment for a node whose installation is its configuration's. NOT a command — the installer is
   the wrong shape here twice over: it would write into /opt on a host whose own tooling cannot see
   that, and re-running it is not how such a node is re-enrolled anyway.

   ⚠️ The token is NOT in the snippet, and that is the point rather than an omission. A Nix option's
   value lands in the world-readable store, so the module takes a PATH to a file it reads at runtime
   and asserts against a path literal for exactly this reason. Printing `environmentFile = "…"` beside
   the token, with the token shown separately, is the only shape that stays true to that. */
/* The declarative install as a copy-paste SEQUENCE of commands, not a lone config block with
   comments nobody can act on. Each entry is [label, code]; a fresh node gets all three steps, a
   recovery just re-writes the token file and rebuilds (its flake already exists).

   ⚠️ The token goes into a FILE by command (step 1), so the config only ever names a PATH — a value
   written into a Nix option lands in the world-readable store. That is what the old "# NODE_TOKEN"
   comment was trying, and failing, to convey. The flake names its config `swg` and points
   `selfUpdate.flakeRef` at it, so the panel's Update button works with nothing else to set. */
export function nixNodeSteps(host, endpoint, token, recovery, mode, reserved) {
  const ep = endpoint || "203.0.113.10";
  const podman = mode === "podman";
  /* ⚠️ THE FIREWALL. NixOS filters INPUT by default and fixes its rules at BUILD time, while every port this node serves is
     picked by the panel at RUN time — interfaces, turn servers, mesh links. Without `udpPortRanges` an interface created
     from the panel syncs, reports healthy and is unreachable, and nothing says so. Measured on a fresh NixOS 26.05 native
     node (1.8.7 qualification PART 4, A1): a laptop client never handshook until the range was declared. The three bands are
     the ones the panel hands out: user interfaces from 51820 (suggestPort), turn-family servers from 56000, dial-in exits from
     42821 (S9e — a node that leaves it out gets theirs from what it declares), and the system mesh band from these settings —
     leave that one out and the node's own mesh link raises a firewall issue. */
  const rsv = reserved || {};
  const mBase = Number(rsv.mesh_port_base) || 9999, mSpan = Number(rsv.port_span) || 100;
  const ports = `            udpPortRanges = [ { from = 51820; to = 51899; } { from = 56000; to = 56099; } { from = 42821; to = 42899; } { from = ${mBase}; to = ${mBase + mSpan - 1}; } ];   # interfaces · turn servers · dial-in exits · mesh links`;
  // Native takes the raw token via LoadCredential; the container arm reads NODE_TOKEN= from an env
  // file, because a host credential cannot cross into a container (node.nix's tokenFile assertion).
  const tokenCmd = podman ? [
    "sudo install -d -m 700 /etc/swg-secrets",
    `printf 'NODE_TOKEN=%s\\n' '${token}' | sudo tee /etc/swg-secrets/swg-node.env >/dev/null`,
    "sudo chmod 600 /etc/swg-secrets/swg-node.env",
  ].join("\n") : [
    "sudo install -d -m 700 /etc/swg-secrets",
    `printf %s '${token}' | sudo tee /etc/swg-secrets/swg-node-token >/dev/null`,
    "sudo chmod 600 /etc/swg-secrets/swg-node-token",
  ].join("\n");
  // The one block that differs between the arms — the engine + which token option. The container arm
  // runs the published image via podman (nixpkgs flags the docker package insecure; podman is not),
  // and everything else it needs (the runtime, host sysctls, tmpfiles) the module turns on itself.
  // ⚠️ native REQUIRES delivery = "native": tokenFile is rejected on the container default, so
  // omitting it is a build failure, not a silent fallback.
  const svc = podman ? [
    "        { services.swg-node = {",   // i18n-keys: generated Nix — file text, copied verbatim
    "            enable = true;",   // i18n-keys: generated Nix — file text, copied verbatim
    '            delivery = "container";',
    "            # nixpkgs flags docker insecure on 25.11",   // i18n-keys: generated Nix — file text, copied verbatim
    '            backend = "podman";',
    `            panelUrl = "${host}";`,
    `            endpoint = "${ep}";   # the public IP CLIENTS dial`,
    ports,
    '            environmentFile = "/etc/swg-secrets/swg-node.env";',
    '            selfUpdate.flakeRef = "/etc/nixos#swg";',
    "        }; }",
  ] : [
    "        { services.swg-node = {",   // i18n-keys: generated Nix — file text, copied verbatim
    "            enable = true;",   // i18n-keys: generated Nix — file text, copied verbatim
    '            delivery = "native";',
    `            panelUrl = "${host}";`,
    `            endpoint = "${ep}";   # the public IP CLIENTS dial`,
    ports,
    '            tokenFile = "/etc/swg-secrets/swg-node-token";',
    '            selfUpdate.flakeRef = "/etc/nixos#swg";',
    "        }; }",
  ];
  const flake = [
    "{",
    '  inputs.nixpkgs.url   = "github:NixOS/nixpkgs/nixos-25.11";   # ← the channel `nixos-version` prints: any other one changes the whole OS',
    '  inputs.swg-panel.url = "github:SanityProtocol/swg-panel";',
    "  outputs = { self, nixpkgs, swg-panel }: {",   // i18n-keys: generated Nix — file text, copied verbatim
    "    nixosConfigurations.swg = nixpkgs.lib.nixosSystem {",   // i18n-keys: generated Nix — file text, copied verbatim
    '      system = "x86_64-linux";',
    "      modules = [",   // i18n-keys: generated Nix — file text, copied verbatim
    "        ./configuration.nix",
    "        swg-panel.nixosModules.swg-node",
    ...svc,
    "      ];",
    "    };",
    "  };",
    "}",
  ].join("\n");
  const buildCmd = podman ? [
    "[ -d /etc/nixos/.git ] && sudo git -C /etc/nixos add flake.nix   # a git-tracked /etc/nixos: nix reads tracked files only",   // i18n-keys: a shell command the operator runs verbatim
    "sudo nixos-rebuild switch --flake /etc/nixos#swg",
  ].join("\n") : [
    "[ -d /etc/nixos/.git ] && sudo git -C /etc/nixos add flake.nix   # a git-tracked /etc/nixos: nix reads tracked files only",   // i18n-keys: a shell command the operator runs verbatim
    "sudo nixos-rebuild switch --flake /etc/nixos#swg",
    "sudo reboot   # once, so the AmneziaWG kernel module loads",
  ].join("\n");
  if (recovery) return [
    [T("① Replace the token file on the node"), tokenCmd],
    [T("② Rebuild to pick it up"), "sudo nixos-rebuild switch --flake /etc/nixos#swg"],
  ];
  return [
    [T("① Save the enrolment token on the node"), tokenCmd],
    [T("② Create /etc/nixos/flake.nix"), flake],
    [podman ? T("③ Build and switch") : T("③ Build, switch, then reboot for the kernel datapath"), buildCmd],
  ];
}

/* THE TRANSFER TOKEN. One value carrying the two things a transfer needs — this panel's address and a
   token valid here — so the other panel's Transfer window can ask for ONE thing instead of "the whole
   enrolment command". The command was always the wrong artifact to ask for: it is a carrier for these
   two values, and for a declarative (NixOS) node there is no `-key` in it at all, so an operator had
   nothing to copy and no way to tell which of the offered commands was the right kind.

   Minted here, in the browser, from the same address the commands use (NodeTokenSheet's `host`), so the token and the
   commands can never name two different panels.

   It does NOT replace the enrolment token, and the commands below are byte-identical to before: every
   bootstrap.sh already published passes `-key` through verbatim, so a compound value there would fail
   authentication on every existing installer. Two fields, two jobs. */
function transferToken(host, token) {
  const json = JSON.stringify({ u: host, t: token, k: "" });
  const b64 = btoa(String.fromCharCode(...new TextEncoder().encode(json)));
  return "swgx1_" + b64.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function NodeTokenSheet({ name, token, isNew, kind, platform, endpoint, rebuild }) {
  // the address a node dials: the panel's confirmed public one (what every sync tells the fleet), this tab's own only when none is
  // set — a panel reached through an SSH tunnel or another name handed out a command that pointed nowhere (OE, 1.8.9)
  const host = String(Store.panelPublicUrl || "").trim().replace(/\/+$/, "") || `${location.origin}${BASE}`;
  const bare = bootCmd(`node -key ${token} -host ${host}`);
  const docker = bootCmd(`docker node -key ${token} -host ${host}`);
  const nixos = platform === "nixos";
  const fresh = !kind && !nixos;                       // brand-new node → offer BOTH styles as tabs
  /* …and so does a MIGRATION, which is the one moment changing run model is free. The command used to be
     pinned to the kind the node has now — right for a rotate (same box, same install) and needlessly
     narrow here: a migration installs onto a DIFFERENT box, nothing in what it carries is run-model
     specific (keys, peers, escrow, turn identities all restore either way), and the panel adopts whatever
     the new node reports on its first sync. So offer both, with the current kind preselected. Declarative
     hosts keep their own arm: a bash install there would fight the configuration that owns the box. */
  const bothWays = !nixos && !!rebuild;
  const [tab, setTab] = useState(nixos ? "nix" : "std");
  const [armedOpen, setArmedOpen] = useState(false);   // the pre-flight, folded — see below
  /* THREE SHEETS SHARE THIS ONE, and they do not ask the same question:
       create   — a node that does not exist yet: how do I install it?
       migrate  — a node that exists: how do I stand it up on a NEW box? (rebuild is armed)
       rotate   — a node that exists and is fine: its credential changed, how do I tell it?
     Only the last one has an answer that is not an install command, and it was being shown the install
     commands anyway — under a sentence about "restoring" a node nobody is restoring. */
  const rotate = !isNew && !rebuild;
  const [nmode, setNmode] = useState("native");   // Declarative tab: which arm — kernel (native) or the published image via podman
  const nixSteps = nixNodeSteps(host, endpoint, token, !!kind, nmode, (Store.panelSettings || {}).reserved);

  const copyBlock = (label, code, block) => html`<div class="field"><label>${label}</label>
    <div class="cmdrow"><div class=${"tokenbox" + (block ? " block" : "")}>${code}</div>
      <button class="copyaction" onClick=${() => copy(code, T("Copied"))}><${Ic} i="copy"/> ${T("Copy")}</button></div></div>`;

  /* T-20 — THE CREDENTIAL ALONE. Every command on this sheet re-installs the node; none of them just fixes
     its token. Measured the hard way twice in one session: a rotate landed on the wrong node and on the
     wrong panel, and both times the only doors were a full re-install or "Restore or migrate", which arms a
     rebuild — a baseline, a create request per interface, a mesh re-provision — for a box that is perfectly
     healthy and merely holding the wrong credential.

     Per run-model, because where the token LIVES differs and nothing detects it reliably from inside a
     one-liner: bare-metal swg-noded reads /etc/swg-agent/config.json directly, while docker and NixOS launch
     through node-entrypoint.sh, which prefers the /var/lib/swg-noded/panel-token mirror — and that mirror is
     on the bind mount (survives a container recreate) and outranks the flake's token file (survives a
     nixos-rebuild), which is exactly why the entrypoint reads it first.

     It changes the TOKEN and nothing else. Not the URL, not `verify`, not the pinned fingerprint: the node
     is already reaching this panel on that posture, and rewriting it is how you turn a locked-out node into
     an unreachable one. A node that must move to a different ADDRESS is a re-point, which has its own verb. */
  const fixBare = `sudo python3 -c 'import json,sys;p="/etc/swg-agent/config.json";c=json.load(open(p));c.setdefault("panel",{})["token"]=sys.argv[1];json.dump(c,open(p,"w"),indent=2)' ${token} && sudo systemctl restart swg-noded`;
  const fixCtr = `sudo docker exec swg-node sh -c 'printf %s "$1" > /var/lib/swg-noded/panel-token; chmod 600 /var/lib/swg-noded/panel-token' sh ${token} && sudo docker restart swg-node`;
  const fixNix = `sudo sh -c 'printf %s "$1" > /var/lib/swg-noded/panel-token; chmod 600 /var/lib/swg-noded/panel-token' sh ${token} && sudo systemctl restart swg-noded`;
  const fixCmd = nixos ? fixNix : kind === "docker" ? fixCtr : fixBare;
  /* …and NOT on a migration. "Fix only the credential" repairs a node whose install is fine and whose
     token is stale — which is not the situation on a box that does not have the node yet. It was the last
     thing on the screen and the longest command on it, answering a question this step never asks. */
  const fixBlock = ((kind || nixos) && !rebuild) ? html`<div class="field"><label>${T("Only fix the credential — no re-install")}</label>
    <div class="cmdrow"><div class="tokenbox">${fixCmd}</div>
      <button class="copyaction" onClick=${() => copy(fixCmd, T("Copied"))}><${Ic} i="copy"/> ${T("Copy")}</button></div>
    <div class="hint">${T("Run this when the node is healthy and only its token is wrong — after a rotate that landed somewhere unexpected, say. It changes the token and restarts the node; it installs nothing, touches no interface, and leaves the panel address and TLS settings exactly as they are.")}</div>
  </div>` : null;

  // The imperative install — bare-metal / Docker, a one-line command each.
  const runLabel = (col, l) => html`${T("Run on the node —")} <span style=${"color:" + col + ";font-weight:700"}>${l}</span>`;
  const standardTab = html`<${Fragment}>
    ${copyBlock(runLabel("#60a5fa", kindLabel("baremetal")), bare, false)}
    ${copyBlock(runLabel("#c084e8", kindLabel("docker")), docker, false)}
    <div class="hint">${T("Pick the one this node runs. Each fetches the installer and prompts for the endpoint.")}</div>
  <//>`;

  // The declarative install — a command sequence for NixOS.
  // The declarative install differs by arm in more than one line — delivery, the token file, and
  // whether a reboot is needed — so it gets its own switch rather than a single flake with a caveat.
  // The two arms ride on the tab row itself, right-aligned — they are a property OF the declarative
  // install, not a second choice of equal weight, and a second full-width tablist under the first read
  // as one. Each side wears the colour its run-model wears everywhere else in the panel (the bare-metal
  // and docker pills), so the switch says which datapath it means before the label is read.
  const armSwitch = html`<div class="armsw" role="tablist" aria-label=${T("Delivery")}>
    <button role="tab" aria-selected=${nmode === "native"} class=${"bare" + (nmode === "native" ? " on" : "")} onClick=${() => setNmode("native")}>${T("Bare-metal (kernel)")}</button>
    <button role="tab" aria-selected=${nmode === "podman"} class=${"ctr" + (nmode === "podman" ? " on" : "")} onClick=${() => setNmode("podman")}>${T("Podman (container)")}</button>
  </div>`;
  const nixTab = html`<${Fragment}>
    ${nixSteps.map(([label, code]) => copyBlock(label, code, true))}
    <div class="hint">${kind
      ? T("This node's configuration already declares it — the two steps above just refresh the token and rebuild.")
      : nmode === "podman"
        ? T("Runs the published image via podman (nixpkgs flags the docker package insecure; podman is not), no reboot. Replace the endpoint with this server's public IP — the panel's Update button then works with nothing else to set.")
        : T("Fresh box shown; if you already use a flake, add the swg-panel input and the services.swg-node block to yours instead. Replace the endpoint with this server's public IP — the panel's Update button then works with nothing else to set.")}</div>
  <//>`;

  return html`<${Sheet} title=${(isNew ? T("Node created")
      : rebuild ? (rebuild.was_reporting ? T("Migrate") : T("Restore or migrate"))
      : T("New token")) + " · " + name}
    noSwipe=${true} foot=${html`<button class="btn btn-primary" onClick=${closeModal}>${T("Done")}</button>`}>
    ${/* THE SUBJECT OF THIS STEP IS THE COMMAND. Everything below used to arrive at once: the whole
          pre-flight again, the enrolment token, the transfer token, both commands and the credential-only
          repair — on a screen whose one job is "run this on the new box". The operator read the outcome on
          the previous step and pressed Prepare; repeating it in full pushed the command off the fold.
          It stays reachable, folded, because it is the record of what was armed. */ null}
    ${rebuild ? html`<${Disclosure} title=${T("What was armed")} open=${armedOpen} onToggle=${() => setArmedOpen(!armedOpen)}>
        <${RebuildOutcome} d=${rebuild}/><//>
      <div class="seclabel">${T("Run this on the box")}</div>` : null}
    ${/* …and the warning says what to copy. With the standalone token field gone from a migration, "copy
          it now" pointed at nothing on screen; the token is inside the command below, so that is what has
          to leave this sheet with the operator. */ null}
    <div class="notice warn"><${Ic} i="warn"/><span><b>${T("Shown once.")}</b> ${rebuild && !nixos
      ? T("The command below carries a token that authenticates the node to this panel — copy the command now. You can rotate the token later if it leaks.")
      : T("This token authenticates the node to the panel — copy it now. You can rotate it later if it leaks.")}</span></div>
    ${/* `recoversAs` said "restores this node as <method> — to change it, convert the node". A ROTATE
          restores nothing, and a MIGRATION now offers both methods a few lines below, so the sentence
          contradicted the screen it was on in both places. The hint under the two commands says the true
          version of it in one line. */ null}
    ${/* …and the token by itself only where something actually needs it typed: the declarative arm writes
          it into a tokenFile. Everywhere else the command below carries it, so the field was a second copy
          of a secret for no one. */ null}
    ${/* Both credentials, and each only where it is the answer to something.
          · the ENROLMENT token by itself: only the declarative arm needs it typed (into a tokenFile).
            Everywhere else the command below already carries it, so the field was a second copy of a
            secret for nobody.
          · the TRANSFER token: for handing this node to ANOTHER PANEL. On a migration — a new box, same
            panel — it answers a question nobody asked, and it is the longest string on the screen. */ null}
    ${nixos || !rebuild ? html`<div class="field" style="margin-top:15px"><label>${T("Enrollment token")}</label><div class="cmdrow"><div class="tokenbox">${token}</div><button class="copyaction" onClick=${() => copy(token, T("Copied"))}><${Ic} i="copy"/> ${T("Copy")}</button></div></div>` : null}
    ${/* …and the transfer token only where a record is WAITING TO RECEIVE one. It says "this panel, and a
          node key valid here", which is an invitation — meaningful for a record nothing is running behind
          yet, and meaningless on a live node, where accepting it would mean pushing somebody else's node
          into a record that already has interfaces and peers. `kind` is the discriminator: the panel only
          learns it from a node that has actually reported. So: Add node, yes; a rotate on a placeholder
          whose token was lost, yes — that is the one rotate where this is the point; a rotate on a running
          node, no; a migration, no (it has reported, by definition). */ null}
    ${(kind || rebuild) ? null : html`<div class="field"><label>${T("Transfer token")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— to move an existing node here")}</span></label>
      <div class="cmdrow"><div class="tokenbox">${transferToken(host, token)}</div>
        <button class="copyaction" onClick=${() => copy(transferToken(host, token), T("Copied"))}><${Ic} i="copy"/> ${T("Copy")}</button></div>
      <div class="hint">${T("Carries this panel's address and this token together. On the panel that has the node now: its Transfer window, and paste this — nothing is installed.")}</div></div>`}
    ${rotate && !nixos ? null
      : nixos ? html`<${Fragment}>
          <div class="rltabs" style="margin:18px 0 14px;gap:0">${armSwitch}</div>
          ${nixTab}
        <//>`
      : bothWays ? html`<${Fragment}>
          ${copyBlock(runLabel(kind === "docker" ? "#c084e8" : "#60a5fa", kindLabel(kind || "baremetal")),
                      kind === "docker" ? docker : bare, false)}
          ${copyBlock(runLabel(kind === "docker" ? "#60a5fa" : "#c084e8", kindLabel(kind === "docker" ? "baremetal" : "docker")),
                      kind === "docker" ? bare : docker, false)}
          <div class="hint">${T("Either works: the first is what this node runs today, and the panel follows whichever the new box reports.")}</div>
        <//>`
      : (kind === "docker" || kind === "baremetal") ? copyBlock(runLabel(kind === "docker" ? "#c084e8" : "#60a5fa", kindLabel(kind)), kind === "docker" ? docker : bare, false)
      : html`<${Fragment}>
          <div class="rltabs" role="tablist" style="margin-top:18px;gap:0">
            <div class="rltab-group" style="margin-left:0">
              <button role="tab" aria-selected=${tab === "std"} class=${"rltab" + (tab === "std" ? " on" : "")} onClick=${() => setTab("std")}>${T("Standard")}</button>
              <button role="tab" aria-selected=${tab === "nix"} class=${"rltab" + (tab === "nix" ? " on" : "")} onClick=${() => setTab("nix")}>${T("Declarative (NixOS)")}</button>
            </div>
            ${tab === "nix" ? armSwitch : null}
          </div>
          ${tab === "std" ? standardTab : nixTab}
        <//>`}
    ${fixBlock}
  <//>`;
}
export function openNodeEdit(node) { openModal(html`<${NodeEditSheet} node=${node}/>`); }

// THE FAST LANE'S START (docs/DATAPATH-PLAN.md D3, §11 decisions 10 and 11): Off, or the CPU load at which this node hands its
// established connections to the kernel's flowtable; it stops 20 points lower. /api/nodes/update takes an exact int from these
// steps and refuses anything else — "80" included — so the values are numbers, the server's FAST_LANE_STEPS and its default.
export const FAST_LANE_DEFAULT = 70, FAST_LANE_STEPS = [0, 50, 60, 70, 80, 90];
export const fastLaneOptions = () => FAST_LANE_STEPS.map(v => ({ value: v, label: v === 0 ? T("Off")
  : v === FAST_LANE_DEFAULT ? T("Starts at {v1}% CPU (default)", { v1: v }) : T("Starts at {v1}% CPU", { v1: v }) }));
export function FastLaneField({ value, onChange }) {
  return html`<div class="field"><label>${T("Fast lane")}</label>
    <${Dropdown} value=${value} onChange=${onChange} options=${fastLaneOptions()} ariaLabel=${T("Fast lane")}/>
    <div class="hint">${T("When forwarding keeps this node's CPU at or above this load, its established connections move to the kernel's fast path, which skips the per-packet rules. The node switches back once its CPU stays 20 points lower for about a minute. While the fast lane is on, traffic by category and Top destinations are read from short samples, and a new block can take a few seconds to cut a connection that is already open.")}</div></div>`;
}

export function NodeEditSheet({ node }) {
  const rsv = (Store.panelSettings || {}).reserved || {};   // panel-wide defaults (used when the node has no override)
  const dSub = rsv.mesh_subnet || "10.255.0.0/16", dPort = String(rsv.mesh_port_base || 9999), dPfx = rsv.iface_prefix || "swg_";
  const [name, setName] = useState(node.name || ""); const [color, setColor] = useState(() => toThemed(node.color, NODE_COLOR_DEFAULT)); const [msg, setMsg] = useState(null);
  // mesh fields show the EFFECTIVE value in use (the node's override, else the panel default). Leaving it at
  // the default normalizes to "inherit" on save (no spurious override / re-provision).
  const [meshPort, setMeshPort] = useState(node.mesh_port ? String(node.mesh_port) : dPort);
  const [meshSubnet, setMeshSubnet] = useState(node.mesh_subnet || dSub);
  const [meshPrefix, setMeshPrefix] = useState(node.mesh_prefix || dPfx);
  const [defEgress, setDefEgress] = useState(node.default_egress_ip || "");
  const [panelIp, setPanelIp] = useState(node.panel_ip || "");
  const [meshEgress, setMeshEgress] = useState(node.mesh_egress_ip || "");
  // /api/state publishes it on every node record (70 when none is stored); it is sent only when changed, so a save of the
  // other fields never writes it
  const fl0 = node.fast_lane ?? FAST_LANE_DEFAULT;
  const [fastLane, setFastLane] = useState(fl0);
  // The Sheet's own guard hears typed fields only; the colour, the three egress pickers and the fast lane are clicks. So the
  // sheet hands it what differs from the opened state, as the interface sheet does, and its Cancel goes through the guard.
  const dirtyRef = useRef(false), closeRef = useRef(null), base = useRef(null);
  const editKey = JSON.stringify([name, color, defEgress, panelIp, meshEgress, fastLane]);
  if (base.current === null) base.current = editKey;
  dirtyRef.current = editKey !== base.current;
  const ips = node.ips || [];
  const ovSub = meshSubnet.trim() === dSub ? "" : meshSubnet.trim();   // normalized overrides (default → inherit)
  const ovPort = meshPort.trim() === dPort ? "" : meshPort.trim();
  const ovPfx = meshPrefix.trim() === dPfx ? "" : meshPrefix.trim();
  const nameBad = name.trim() && !V.nodeName(name);
  // Only a subnet or PREFIX change re-provisions (re-addresses / renames the iface → rebuild). A port-only
  // change is applied LIVE (the node re-ports in place + peers re-dial), so it needs no re-provision confirm.
  const reprovChanged = ovSub !== (node.mesh_subnet || "") || ovPfx !== (node.mesh_prefix || "");
  const [busy, setBusy] = useState(false);
  const doSave = async () => {
    // Sent before the sheet closes (q189 SPA-3): a refusal stays here, in the panel's words, with every edit kept — it used to
    // close the sheet (and the re-provision confirm on top) first and lose them all. Accepted, both close.
    const r = await sheetSend(() => api.nodeUpdate({ id: node.id, name: name.trim(), color, mesh_port: ovPort,   // no ingress address: this sheet does not show it, and an echo would end Auto
        mesh_egress_ip: meshEgress, mesh_subnet: ovSub, mesh_prefix: ovPfx, default_egress_ip: defEgress, panel_ip: panelIp,
        ...(fastLane !== fl0 ? { fast_lane: fastLane } : {}) }),
      t => setMsg(t ? { k: "err", t } : null), setBusy);
    if (!r.ok) return;
    closeAllModals(); Store.poll().catch(() => {});
  };
  const save = async () => {
    if (!name.trim() || !V.nodeName(name)) return setMsg({ k: "err", t: T("Name: 1–40 chars, letters/digits/-/_ only.") });
    if (reprovChanged) {   // re-provisioning bounces this node's mesh links → confirm first
      return pushModal(html`<${ConfirmSheet} title=${T("Re-provision this node's mesh links?")} confirmLabel=${T("Re-provision")} warn=${true}
        body=${T("Changing the mesh subnet / port / prefix of {v1} rebuilds all of its node-to-node links with the new settings.", { v1: node.name }) + " " + T("{v1} will briefly drop off the mesh (and any cascade/smart traffic routed through it pauses) until every node linked to it pulls the new config and reconnects — usually a few seconds. Other nodes' links to each other are unaffected.", { v1: node.name })}
        onConfirm=${doSave}/>`);
    }
    doSave();
  };
  const [showAwg, setShowAwg] = useState(false);
  return html`<${Sheet} title=${T("Node settings · {v1}", { v1: node.name })} dirtyRef=${dirtyRef} closeRef=${closeRef}
    foot=${footRow({ left: html`<${Fragment}>
        <button class="btn btn-ghost" title=${T("Rotate this node's enrollment token (re-enroll / re-install)")} onClick=${() => openNodeRotate(node)}><${Ic} i="key"/> ${T("Rotate key")}</button>
        ${/* §3.1: the door for a node that IS reporting — the old box is alive, so this one supersedes it
              and keeps a rollback point. The other door ("Restore or migrate") lives on the details header
              and only appears when the node is silent. T-10's Transfer lands next to this one. */
          /* ⚠️ THE SERVER'S OWN VERDICT, deliberately — not recon's (see model.js nodeStatusOf). This door is not
             asking "is this node live enough to act on", it is asking what the PANEL will do when the plan is
             armed: plan_rebuild sets `supersede = live` from `node_seen` against its fixed NODE_OFFLINE
             (swg-panel-server, §3.1). Read through the operator's own stale window instead and a wider window
             opens this door for a node silent past NODE_OFFLINE — the sheet promising a one-click rollback while
             the server arms the plan with supersede=False, so no rollback point is made and the tag never comes
             (caught in review). Two clocks would be a bug; two QUESTIONS, each answered by the side that acts. */
          foRoWhy(node.id) ? null   // a failover node: no Migrate / Transfer at all (operator, 2026-11-17: hidden, not disabled)
          : node.status === "online" ? html`<${Fragment}>
          <button class="btn btn-ghost" title=${T("Move this node to another server — the panel gives you a command that rebuilds it there from what it holds")} onClick=${() => openNodeMigrate(node)}><${Ic} i="server"/> ${T("Migrate")}</button>
          <button class="btn btn-ghost" disabled=${!!node.failover} title=${(node.failover ? T("Detach its failover node before a transfer") : T("Hand this node to another panel — the box keeps running exactly as it is and starts syncing there instead"))} onClick=${() => (node.transfer ? openNodeTransferWatch(node) : openNodeTransfer(node))}><${Ic} i="link"/> ${T("Transfer")}</button>
          <//>` : null}
      <//>`, onCancel: () => (closeRef.current ? closeRef.current() : closeModal()), disabled: busy, onAction: save, action: T("Save") })}>
    <div class="field"><label>${T("Name")}</label>
      <div class="namerow"><input autofocus class=${nameBad ? "bad" : ""} value=${name} onInput=${e => setName(e.target.value)} autocomplete="off"/>
        <${ThemedSwatch} val=${color} title=${T("Node colour")} onChange=${setColor} sample=${(c) => html`<span class="tg" style=${"background:color-mix(in srgb," + c + " 16%,transparent);color:" + c}>${name.trim() || node.name || T("tag|node")}</span>`}/></div>
      <div class=${"hint" + (nameBad ? " err" : "")}>${nameBad ? T("1–40 chars: letters, digits, - or _ only.") : T("A label for this node — rename anytime, nothing else changes. The swatches set its colour per theme.")}</div></div>
    <div class="seclabel">${T("Egress")}</div>
    <div class="field"><label>${T("Default egress IP")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— direct internet exit")}</span></label>
      <${NodeIpPick} ips=${ips} value=${defEgress} onChange=${setDefEgress} auto=${T("Auto (MASQUERADE)")}/>
      <div class="hint">${T("The fallback source IP this node SNATs to when traffic exits to the internet here — applied to any interface (and traffic received from other nodes) that doesn't set its own egress IP. Interfaces with their own egress IP, and cascading traffic that exits elsewhere, are unaffected.")}</div></div>
    <div class="field"><label>${T("Panel egress connection IP")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— source to reach the panel")}</span></label>
      <${NodeIpPick} ips=${ips} value=${panelIp} onChange=${setPanelIp} auto=${T("Auto (default route)")}/>
      <div class="hint">${T("Source IP this node uses to reach the panel. Ignored on same-server installs; falls back to auto if it can't connect.")}</div></div>
    ${/* The third outbound role, beside the other two rather than under Mesh: an operator asking "which of
          this box's addresses does it go OUT from?" wants all three answers in one place. It is a node-level
          DEFAULT because the per-connection override cannot be one — re-provisioning wipes `links` wholesale
          and rebuilds them without it, so a value set on a single card is dropped by the next migration. */ null}
    <div class="field"><label>${T("Mesh egress IP")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— source to dial other nodes")}</span></label>
      <${NodeIpPick} ips=${ips} value=${meshEgress} onChange=${setMeshEgress} auto=${T("Auto (default route)")}/>
      <div class="hint">${T("Which of this node's addresses it dials the other nodes' mesh links from. A single connection can still override it on its own card.")}</div></div>
    <div class="seclabel">${T("Datapath")}</div>
    <${FastLaneField} value=${fastLane} onChange=${setFastLane}/>
    <div class="hint" style="margin-top:14px">${meshElsewhere()}</div>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}
/* ── Restore / migrate: one verb, two doors ──────────────────────────────────────────────────────────
   The DOOR is the answer to the one question nobody can answer for the operator — "is the old box still
   alive?" — so neither sheet asks it (plan §3.1):

     reporting      -> "Migrate", from the node's settings. The old box keeps running and is marked
                       superseded, which is what makes the one-click rollback possible.
     not reporting  -> "Restore or migrate", from the details header. No marker: there may be nothing
                       out there to supersede, and the sheet says so rather than implying a way back.

   Both emit the same thing — a rotated token and a paste-on-the-server command that pulls whatever the
   panel holds. "or migrate" is load-bearing: not reporting is not the same as gone for good.

   NOT api.nodeRotate. That rotates a token and nothing else — no baseline, no armed interface restores,
   no turn capture, no rollback point. §3.1 called this "already mostly built" back when rotation was all
   there was; the rebuild adapter is what makes the command mean "be this node again". */
async function armRebuild(node) {
  const r = await api.nodeRebuild({ node: node.id });
  if (!r.ok) { toast(srvText(r) || T("couldn't prepare the command"), "err"); return; }
  await Store.poll();               // the node row picks up its superseded badge before the sheet swaps
  openModal(html`<${NodeTokenSheet} name=${node.name} token=${r.data.token} isNew=${false}
    kind=${node.kind} platform=${node.platform} endpoint=${node.endpoint_host} rebuild=${r.data}/>`);
}
/* T-11 — the PRE-FLIGHT. Both doors ask the panel what this rebuild WOULD do and show it while the
   operator can still walk away. T-9 shipped these lists but could only show them AFTER the token had
   rotated, which is a report about a decision that can no longer be taken: `nixos/wdtt2` is a live example
   — a WDTT server whose identity cannot be unsealed, worth knowing BEFORE the box is wiped, not after.

   The answer comes from `rebuild_plan` on the server, the same call the arming applies, so the preview and
   the act cannot disagree. A pre-flight that FAILS never blocks the rebuild: the box may be broken, which
   is exactly when this is needed most, so it degrades to a note and the button still works. */
function usePreflight(ask, key) {                   // asked again whenever `key` changes; the last answer stays shown meanwhile
  const [pf, setPf] = useState(undefined);          // undefined = still asking · null = unavailable
  useEffect(() => {
    let live = true;
    ask().then(r => { if (live) setPf(r && r.ok ? r.data : null); }).catch(() => { if (live) setPf(null); });
    return () => { live = false; };
  }, [key]);
  return pf;
}
const useRebuildPreflight = node => usePreflight(() => api.nodeRebuildPreflight(node.id), node.id);
function PreflightBlock({ pf }) {
  if (pf === undefined) return html`<div class="hint">${T("Checking what this would do…")}</div>`;
  if (!pf) return html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Couldn't check what this would do. The rebuild still works — it reports the same list once it runs.")}</span></div>`;
  return html`<${Fragment}>
    ${/* No heading of its own: RebuildOutcome now brings its own two, and "What this will do" stacked
          straight on top of "What the panel can't bring back" was two headings saying one thing.
          §4's limit — that this predicts the PANEL's half and nothing has been asked of the box — used to
          be a sentence here. It was meta-commentary an operator has to decode, and the block headings now
          carry it concretely: "What the panel can't bring back" IS the limit, said about actual names. */''}
    <${RebuildOutcome} d=${pf} preview=${true}/>
  <//>`;
}
export function openNodeRecover(node) { openModal(html`<${NodeRecoverSheet} node=${node}/>`); }
export function NodeRecoverSheet({ node }) {
  const [busy, setBusy] = useState(false);
  const pf = useRebuildPreflight(node);
  const go = async () => { if (busy) return; setBusy(true); try { await armRebuild(node); } finally { setBusy(false); } };
  return html`<${Sheet} title=${T("Restore or migrate · {v1}", { v1: node.name })}
    foot=${footRow({ onCancel: closeModal, onAction: go, disabled: busy, action: busy ? T("Preparing…") : T("Prepare the command") })}>
    <div class="notice"><${Ic} i="info"/><span>${restoreOrMigrateIntro(node.name)}</span></div>
    <div class="notice warn"><${Ic} i="warn"/><span>${T("The node's current token stops working immediately — so if the box is only briefly unreachable rather than broken, wait for it instead. The command below is then the only way it gets back in.")}</span></div>
    <${PreflightBlock} pf=${pf}/>
  <//>`;
}
export function openNodeMigrate(node) { openModal(html`<${NodeMigrateSheet} node=${node}/>`); }
export function NodeMigrateSheet({ node }) {
  const [busy, setBusy] = useState(false);
  const pf = useRebuildPreflight(node);
  const go = async () => { if (busy) return; setBusy(true); try { await armRebuild(node); } finally { setBusy(false); } };
  return html`<${Sheet} title=${T("Migrate · {v1}", { v1: node.name })}
    foot=${footRow({ onCancel: closeModal, onAction: go, disabled: busy, action: busy ? T("Preparing…") : T("Prepare the migration") })}>
    <div class="notice"><${Ic} i="info"/><span>${migrateIntro(node.name)}</span></div>
    <div class="notice warn"><${Ic} i="warn"/><span>${T("This node is reporting, so the box it runs on now is left alone: it keeps running, keeps its devices connected, and only stops syncing with this panel. You can roll back to it in one click until you tell the panel it's gone.")}</span></div>
    <${PreflightBlock} pf=${pf}/>
    <div class="hint">${T("Nothing is destroyed and nothing is sent to either box — the panel can only hand you a command to run. Prepare it, then run it on the new server.")}</div>
  <//>`;
}

/* ── Failover nodes (docs/FAILOVER-PLAN.md §4.1, §4.6, §4.8) ─────────────────────────────────────
   A failover node is a second server running a read-only copy of one node — the same interfaces, keys, ports and peers —
   so pointing that node's domain at it is the whole failover. Set up from the primary's page (a preview, a name, the
   install command), detached from the mirror's. The panel sends codes; the words are here. */
// A copy's name as its own page says it (§12.5): an interface by name; a WDTT or csqtt server by its title, else its name,
// behind its kind's tag; a turn proxy by its title, else its fork, and its port. `node` is the box that reports it — the
// primary for a copy (its report names every proxy the mirror copies), the failover node for one of its own.
const FO_TAG = { wdtt: ["wdtt", "WDTT"], csqtt: ["csqtt", "CSQTT"], turn: ["turn", ""], exit: ["muted", ""] };   // exit: A's device exit, by its id (§14.3)
export function foCopyText(node, kind, name) {
  if (kind === "turn") {
    const tp = ((Store.stats[node] || {}).turn_proxies || []).find(x => x && x.service === name) || {};
    return (tp.title || forkLabel(turnFork(name))) + " :" + (portOf(tp.listen || "") || String(name).split("-").pop());
  }
  if (kind === "wdtt" || kind === "csqtt")
    return String(((((Store.nodes || []).find(n => n.id === node) || {})[kind + "_cfg"] || {})[name] || {}).title || "").trim() || name;
  if (kind === "exit") {                               // `name` is the exit's id (§14.3): named as the exits grid names it
    const x = exitOf(node, name);
    return x ? (String(x.label || "").trim() || exitDefaultTitle(x)) : name;
  }
  return name;
}
export const FoCopy = ({ node, kind, name }) => FO_TAG[kind]
  ? html`<span class="fo-copy"><span class=${"iftype " + FO_TAG[kind][0] + (kind === "turn" ? " tf-" + turnFork(name) : "")}>${FO_TAG[kind][1] || (kind === "exit" ? T("val|exit") : T("val|turn"))}</span>${foCopyText(node, kind, name)}</span>`   // a proxy's fork colour, as its card
  : name;

export function openFailoverSetup(node) { openModal(html`<${FailoverSetupSheet} node=${node}/>`); }
// the preview's ports, one row per family: a proxy's port is in its own name (`… :56000`)
const FO_PORT_ROWS = [[["iface"], () => T("interfaces")], [["wdtt", "csqtt"], () => T("WDTT and csqtt servers")], [["turn"], () => T("turn proxies")]];
function FailoverSetupSheet({ node }) {
  useStore();
  const [name, setName] = useState(""); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  // asked again on each of the node's syncs while the answer is a refusal or no answer: "its key is not in the vault yet"
  // clears on the sync that seals it, and Create must not stay off until the sheet is reopened
  const seen = ((Store.nodes || []).find(n => n.id === node.id) || {}).last_seen;
  const [pfKey, setPfKey] = useState(node.id + "|0");
  const pf = usePreflight(() => api.failoverPreflight(node.id), pfKey);
  const refused = (pf && pf.refused) || [];
  useEffect(() => { if (pf === null || refused.length) setPfKey(node.id + "|" + seen); }, [seen]);
  const nameBad = name.trim() && !V.nodeName(name);
  const w = (pf && pf.warn) || {};
  const create = async () => {
    if (busy) return;
    setBusy(true); setMsg({ k: "work", t: T("creating…") });
    let r;
    try { r = await api.failoverCreate({ node: node.id, name: name.trim() }); }
    catch (_) { r = null; }
    finally { setBusy(false); }
    if (!r || !r.ok) {
      if (r && r.data && r.data.refused) setPfKey(node.id + "|create|" + Date.now());   // the preview shows what refused it
      return setMsg({ k: "err", t: (r && srvText(r)) || T("couldn't create node") });
    }
    // the token is shown once and only its hash is kept: open it before anything else can fail
    openModal(html`<${NodeTokenSheet} name=${r.data.name} token=${r.data.token} isNew=${true}/>`);
    Store.poll().catch(() => {});
  };
  const nm = w.not_mirrored || [];
  const exitish = nm.filter(x => x.kind === "exit" || x.kind === "default_exit");
  const p2p = nm.filter(x => x.kind === "p2p");
  const row = (label, value) => html`<div class="ifrow ifrow-stack"><span class="l">${label}</span><span class="r">${value}</span></div>`;
  const nmOf = x => html`<${FoCopy} node=${node.id} kind=${x.kind} name=${x.iface}/>`;   // an entry without a kind is an interface
  const warns = [
    ...(w.ip_endpoint || []).map(x => {
      const nm_ = foCopyText(node.id, x.kind, x.iface), iface = !x.kind || x.kind === "iface";
      return row(x.host ? (iface ? T("Clients of {v1} dial an IP address, {v2} — a domain change can't move them. Give the interface a domain as its endpoint first.", { v1: x.iface, v2: x.host })
                                 : T("Clients of {v1} dial an IP address, {v2} — a domain change can't move them. Give it a domain to listen on first.", { v1: nm_, v2: x.host }))
                        : (iface ? T("Clients of {v1} have no domain to dial — give the interface a domain as its endpoint first.", { v1: x.iface })
                                 : T("Clients of {v1} have no domain to dial — give it a domain to listen on first.", { v1: nm_ })), nmOf(x));
    }),
    ...(w.dns || []).map(x => row(T("{v1} does not point at {v2} — check the record. A proxied record cannot carry WireGuard.", { v1: x.host, v2: node.name }), nmOf(x))),
    ...((w.pinned || []).length ? [row(T("Pinned to one of {v1}'s own addresses — on the failover node they leave by its default way out", { v1: node.name }), w.pinned.join(", "))] : []),
    ...(exitish.length ? [row(T("A device of {v1}'s own can't be copied: what leaves through these leaves by the failover node's own address", { v1: node.name }),
                              exitish.map(x => x.kind === "default_exit" ? T("the node's default exit") : x.name).join(", "))] : []),
    ...((w.exit_fill || []).length ? [row(T("Until you give the failover node its own config for these — a provider's key works on one server only — they carry nothing there: their traffic leaves another way, and a torrent route set through them is blocked"),
                                          w.exit_fill.map(id => foCopyText(node.id, "exit", id)).join(", "))] : []),
    ...(p2p.length ? [row(T("Torrents sent through a device of {v1}'s own are blocked on the failover node", { v1: node.name }), p2p.map(x => x.name || T("the node's torrent route")).join(", "))] : []),
  ];
  return html`<${Sheet} title=${T("Add failover node · {v1}", { v1: node.name })}
    foot=${footRow({ onCancel: closeModal, onAction: create, disabled: busy || !pf || refused.length > 0 || !name.trim() || nameBad,
                     action: busy ? T("creating…") : T("Create failover node") })}>
    <div class="notice"><${Ic} i="info"/><span>${T("A failover node is a second server that keeps a live copy of {v1}: the same interfaces, WDTT and csqtt servers, turn proxies, keys, ports and devices. If {v1} goes down, point its domain at the failover node and clients reconnect there — nobody re-imports a config.", { v1: node.name })}</span></div>
    ${pf === undefined ? html`<div class="hint">${T("Checking what this would do…")}</div>`
      : pf === null ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Couldn't check whether {v1} can have a failover node. Try again in a moment.", { v1: node.name })}</span></div>`
      : refused.length ? html`<div class="notice danger"><${Ic} i="err"/><div style="flex:1;min-width:0"><b>${T("Not possible yet")}</b>
          <div class="ifcard-rows" style="margin-top:7px">${refused.map(x => row(T(x.why), x.iface ? nmOf(x) : ""))}</div></div></div>`
      : null}
    ${/* the panel cannot see the spare's firewall: these ports must be open there, or "Ready" serves nobody (rig drill
          2026-11-15). Every pair needs it, so it is its own plain notice — in the amber box it would be there every time */""}
    ${pf && (w.ports || []).length ? html`<div class="notice"><${Ic} i="info"/><div style="flex:1;min-width:0">${T("Open these UDP ports on the spare server's firewall — clients reach the copies on the same ports")}
        <div class="ifcard-rows" style="margin-top:7px">${FO_PORT_ROWS.map(([ks, label]) => {
          const xs = w.ports.filter(x => ks.includes(x.kind || "iface"));
          return xs.length ? row(label(), xs.map(x => foCopyText(node.id, x.kind, x.iface) + (x.kind === "turn" ? "" : " " + x.port)).join(", ")) : null;
        })}${(w.mesh_ports || []).length === 2
          ? row(T("mesh links"), w.mesh_ports[0] + "–" + w.mesh_ports[1]) : null}</div></div></div>` : null}
    ${pf && warns.length ? html`<div class="notice warn"><${Ic} i="warn"/><div style="flex:1;min-width:0"><b>${T("Worth knowing before you do this")}</b>
        <div class="ifcard-rows" style="margin-top:7px">${warns}</div></div></div>` : null}
    <div class="field"><label>${T("Name of the failover node")}</label>
      <input autofocus class=${nameBad ? "bad" : ""} value=${name} onInput=${e => setName(e.target.value)} placeholder=${node.name + "-b"} autocomplete="off"/>
      <div class=${"hint" + (nameBad ? " err" : "")}>${nameBad ? T("1–40 chars: letters, digits, - or _ only.") : T("Then run the command the panel gives you on the spare server. It follows {v1} from then on: change settings on {v1}, never on the copy.", { v1: node.name })}</div></div>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

export function openFailoverResync(b) { openModal(html`<${FailoverResyncSheet} id=${b.id}/>`); }
function FailoverResyncSheet({ id }) {
  useStore();                                       // the list below is the status as it is now, not as it was at the press
  const [busy, setBusy] = useState(false);
  const b = (Store.nodes || []).find(n => n.id === id);
  const fo = (b && b.failover) || {};
  useEffect(() => { if (!b || !b.failover) closeModal(); }, [!(b && b.failover)]);
  if (!b || !b.failover) return null;
  const aname = Store.nodeName(fo.primary);
  const ifs = (fo.rows || []).filter(r => r.resync).map(r => foCopyText(fo.primary, r.kind, r.iface));
  const go = async () => {
    if (busy) return; setBusy(true);
    try {
      const r = await api.failoverResync({ id: b.id });
      if (!r.ok) return toast(srvText(r) || T("couldn't re-sync"), "err");
      const d = r.data || {}, done = d.ifaces || [], nv = d.vault_needed || [];
      closeModal();
      if (done.length) toast(T("Re-syncing {v1}", { v1: done.join(", ") }), "ok");
      if (nv.length) toast(T("{v1}'s key for {v2} is not in the vault the panel holds now, so nothing can rebuild it on {v3} — unlock or set up the vault", { v1: aname, v2: nv.join(", "), v3: b.name }), "warn");
      if (!done.length && !nv.length) toast(T("Nothing to re-sync: {v1} already runs {v2}'s copies", { v1: b.name, v2: aname }), "ok");
      Store.poll().catch(() => {});
    } catch (_) { toast(T("couldn't re-sync"), "err"); }
    finally { setBusy(false); }
  };
  return html`<${Sheet} title=${T("Re-sync · {v1}", { v1: b.name })}
    foot=${footRow({ onCancel: closeModal, onAction: go, danger: true, disabled: busy || !ifs.length, action: T("Re-sync") })}>
    <div class="notice warn"><${Ic} i="warn"/><span>${T("{v1} runs {v2} with a key or subnet that isn't {v3}'s. Re-sync deletes those copies on {v1} and builds them again from {v3}; any client connected to them there drops until they are back.", { v1: b.name, v2: ifs.join(", ") || "—", v3: aname })}</span></div>
  <//>`;
}

function detachSaid(d, aname, take) {
  const moved = (d.moved || []).join(", ") || "—", left = (d.left || []).join(", "), gone = (d.removed || []).join(", ");
  if (!take) return T("devices kept on {v1}; copies removed: {v2}", { v1: aname, v2: gone || "—" });
  if (left && gone) return T("took over {v1}; left on {v2}: {v3}; old copies removed: {v4}", { v1: moved, v2: aname, v3: left, v4: gone });
  if (left) return T("took over {v1}; left on {v2}: {v3}", { v1: moved, v2: aname, v3: left });
  if (gone) return T("took over {v1}; old copies removed: {v4}", { v1: moved, v4: gone });
  return T("took over {v1}", { v1: moved });
}
export function openFailoverDetach(b) { openModal(html`<${FailoverDetachSheet} id=${b.id}/>`); }
function FailoverDetachSheet({ id }) {
  useStore();
  const b = (Store.nodes || []).find(n => n.id === id);
  const fo = (b && b.failover) || {};
  const [mode, setMode] = useState(fo.primary_live === false ? "move" : "keep");
  const [txt, setTxt] = useState(""); const [busy, setBusy] = useState(false);
  const [asked, setAsked] = useState(false);       // the act asked for the typed name the preview did not (a client came online since)
  // the preview is the door's own dry run — the same checks on the same reading as the act, never a guess from the status:
  // asked again when the mode or what the take-over reads changes — each interface's code, not the peer counts a syncing pair
  // changes every poll. {data} what it would do · {err} what it refuses · undefined asking
  const [pv, setPv] = useState(undefined);
  const foKey = JSON.stringify([fo.state, fo.primary_live, (fo.rows || []).map(r => [r.iface, r.why, !!r.resync]), fo.problems]);
  useEffect(() => {
    if (!b || !b.failover) return;
    let live = true;
    api.failoverDetach({ id, take_over: mode === "move", dry_run: true })
      .then(r => { if (live) setPv(r.ok ? { data: r.data || {} } : { err: srvText(r) || T("couldn't detach") }); })
      .catch(() => { if (live) setPv({ err: T("Couldn't check what this would do. Try again in a moment.") }); });
    return () => { live = false; };
  }, [mode, foKey]);
  useEffect(() => { if (!b || !b.failover) closeModal(); }, [!(b && b.failover)]);   // the pair is gone: detached elsewhere, removed
  if (!b || !b.failover) return null;
  const aname = Store.nodeName(fo.primary);
  const d = (pv && pv.data) || null;
  const need = !!(d && d.confirm) || asked;
  const go = async () => {
    if (busy || !d || (need && txt !== b.name)) return; setBusy(true);
    try {
      const r = await api.failoverDetach({ id, take_over: mode === "move", confirm: txt });
      if (!r.ok) {
        if (r.code === "confirm_required" && !need) return setAsked(true);   // the field below says why; nothing failed
        return toast(srvText(r) || T("couldn't detach"), "err");
      }
      closeModal(); toast(T("{v1} is an ordinary node now", { v1: b.name }) + " — " + detachSaid(r.data || {}, aname, mode === "move"), "ok");
      Store.poll().catch(() => {});
    } catch (_) { toast(T("couldn't detach"), "err"); }
    finally { setBusy(false); }
  };
  const seg = (v, label) => html`<button type="button" role="radio" aria-checked=${mode === v} class=${"seg" + (mode === v ? " on" : "")}
    onClick=${() => { setMode(v); setTxt(""); setAsked(false); setPv(undefined); }}>${label}</button>`;
  const j = xs => (xs || []).join(", ");
  return html`<${Sheet} title=${T("Detach · {v1}", { v1: b.name })}
    foot=${footRow({ onCancel: closeModal, onAction: go, danger: true, disabled: busy || !d || (need && txt !== b.name), action: T("Detach") })}>
    <div class="segrow" role="radiogroup" aria-label=${T("Detach")}>${seg("keep", T("Keep the devices on {v1}", { v1: aname }))}${seg("move", T("Move the devices to {v1}", { v1: b.name }))}</div>
    <div class="notice"><${Ic} i="info"/><span>${mode === "keep"
      ? T("The copies on {v1} are removed and the devices stay on {v2}. {v1} becomes an ordinary node.", { v1: b.name, v2: aname })
      : T("For every interface and WDTT or csqtt server {v1} runs as {v2}'s, the devices move to {v1} and {v2}'s copy is removed. Clients that dial a domain keep their configs: point it at {v1}. Use this when {v2} is gone for good.", { v1: b.name, v2: aname })}
      ${/* a turn proxy is never removed by the mirror (§12.7 R2): either way the ones on B stay, and are B's to remove */""}
      ${((Store.stats[id] || {}).turn_proxies || []).length ? " " + T("Turn proxies on {v1} stay either way — remove the ones nothing needs on its page.", { v1: b.name }) : ""}</span></div>
    ${pv === undefined ? html`<div class="hint">${T("Checking what this would do…")}</div>`
      : pv.err ? html`<div class="notice danger"><${Ic} i="err"/><span>${pv.err}</span></div>`
      : mode === "move" ? html`
        ${(d.ip_dial || []).length ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Clients of {v1} dial {v2}'s IP address, not a domain: after the move they still dial {v2}, and need new configs to reach {v3}", { v1: j(d.ip_dial), v2: aname, v3: b.name })}</span></div>` : null}
        ${(d.left || []).length ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("{v1} has no usable copy of these, so they stay on {v2} with their devices: {v3}", { v1: b.name, v2: aname, v3: j(d.left) })}</span></div>` : null}` : null}
    ${need ? html`<div class="field"><label>${typeToConfirm(b.name)}</label><input autofocus value=${txt} onInput=${e => setTxt(e.target.value)} placeholder=${b.name} autocomplete="off" spellcheck="false"/>
      <div class="hint">${T("{v1} is serving clients right now: they lose their connection there.", { v1: mode === "move" ? aname : b.name })}</div></div>` : null}
  <//>`;
}

/* ── T-10 · Transfer: hand this node to ANOTHER panel ────────────────────────────────────────────
   The other half of §3's pair, and the opposite operation to Migrate in every way that matters:
   Migrate moves a node to a new BOX and the panel under it never changes; Transfer moves the PANEL
   and the box never changes. Nothing is installed, no address moves, and the only thing that happens
   on the node is that it starts dialling somewhere else.

   The operator pastes the TRANSFER TOKEN the other panel shows under Add node — one value carrying that
   panel's address and a node key valid there. It used to ask for the whole enrolment command, which is a
   carrier for those same two values and a confusing one: for a declarative (NixOS) node the command has
   no `-key` in it at all, so there was nothing to copy, and with two commands offered there was no way to
   know which kind was even wanted. Nothing is installed by a transfer, so the kind never mattered. A
   pasted command is still accepted, for anyone who already has one.

   This panel reaches that address, pushes everything the node needs, and then offers it to the node as a
   CANDIDATE. The node keeps syncing HERE until the far panel answers it, so
   a wrong or unreachable target costs a wait rather than a server. */
export function TransferOutcome({ d, preview }) {
  if (!d) return null;
  const strip = d.strip || [], split = d.split || [], un = d.unrestorable || d.unrecorded || [];
  const vkfb = d.vk_fallback || [], fam = d.turn_family || [], ifaces = d.ifaces || [];
  const users = d.users || [], subs = d.sub_links || [], esc = d.escrow || [], rk = d.router_keys || [];
  /* THE USERS' KEYS (docs/TRANSFER-KEYS-PLAN.md). They go when the other panel has a vault to seal them for and the way there
     is HTTPS with a publicly trusted certificate: this browser seals them at «Transfer», and that panel takes them over by
     itself. A self-signed certificate is identified, not trusted — whoever answered the check named the vault key — so they
     don't go to one. Otherwise they stay sealed by this panel's vault, and the row says what to do — the other panel can
     still take them over later with this panel's encryption key pasted there. */
  const vp = (d.target || {}).vault_pub, https = /^https:\/\//i.test((d.target || {}).url || "");
  const trusted = https && !!(d.target || {}).verified;
  const keysGo = esc.length && vp && trusted;
  const nEsc = esc.filter(u => u !== SUB_ORPHAN).length;
  const escVal = nEsc ? plural(nEsc, "user") : T("unassigned devices");
  const keysStay = !esc.length || keysGo ? ""
    : !https ? T("Over plain HTTP these users' encryption keys don't go — their stored configs open on the other panel only once you paste this panel's encryption key there")
    : !trusted ? T("The other panel's certificate is self-signed, so these users' encryption keys don't go — their stored configs open there only once you paste this panel's encryption key there")
    : vp === "" ? T("These users' encryption keys can't go yet: the other panel's Encryption Vault isn't set up, or hasn't been unlocked there since its update. Unlock it there and check again — otherwise their stored configs open there only once you paste this panel's encryption key there")
    : T("These users' encryption keys can't go yet: the other panel is older. Update it and check again — otherwise their stored configs open there only once you paste this panel's encryption key there");
  const names = xs => xs.map(x => (typeof x === "string" ? x : (x.iface || x.title || x.peer))).join(", ");
  /* A row is label-left / value-right, which is right for "5 configs" and wrong for a sentence: the
     sentence wraps to two lines while one name sits alone in the right-hand column. Such a row STACKS —
     the sentence on its own line, what it applies to underneath — by passing a third element. */
  const row = (label, value, stack) => html`<div class=${"ifrow" + (stack ? " ifrow-stack" : "")}><span class="l">${label}</span><span class="r">${value}</span></div>`;

  /* WHAT STAYS BEHIND. Every row is something no field list would have caught, which is why each is
     named rather than summarised: an escrow sealed to THIS panel's vault, a user whose peers straddle
     two panels, an interface this panel never recorded, a call link that is the operator's and not the
     node's. None of them stops a client connecting; all of them are things an operator has to know
     BEFORE the roster is on someone else's panel. */
  const lost = [
    split.length ? [T("Some of these users' devices also have connections on other nodes here — only this node moves, so those connections stay"),
                    [...new Set(split.map(x => x.user_name || x.user))].join(", "), "stack"] : null,

    (d.exit_groups || []).length ? [T("Exit groups stay on this panel. Over there the traffic sent to them leaves by this node's own address until you choose another way out"),
                                    d.exit_groups.join(", "), "stack"] : null,
    vkfb.length ? [T("Devices on the panel-wide call link — the other panel resolves its own"), names(vkfb)] : null,
    un.length ? [T("Never set up through this panel — nothing to hand over"), names(un)] : null,
    keysStay ? [keysStay, escVal, "stack"] : null,
    rk.length ? [T("Dial-in exits' router configs are sealed to this panel's vault, so they stay here — open them here first, or regenerate one there"),
                 rk.map(x => x.title || T("Dial-in exit :{v1}", { v1: x.port })).join(", "), "stack"] : null,
    /* Nothing is lost here (operator, 2026-12-16): the links already handed out name THIS panel's subscription address
       (docs/NODE-TRANSFER-PLAN.md D24) — they need re-sending only if the other panel's address is different, and not at
       all when this address is pointed at that panel. */
    subs.length ? [T("The links your users already hold carry this panel's subscription address. If the other panel's is different, send them their links from there — or point this address at that panel, and the old links keep working"),
                   plural(subs.length, "sub link"), "stack"] : null,
    d.declarative ? [T("Managed by its own configuration — it will point itself back"),
                     T("update panelUrl and the token file there too")] : null,
  ].filter(Boolean);

  const kept = [
    ifaces.length ? [T("Interfaces, with their keys and settings"), ifaces.join(", ")] : null,
    fam.length ? [T("WDTT / csqtt servers, with their configuration"), names(fam)] : null,
    users.length ? [T("Users, and every device on this node"),
                    plural(users.length, "user") + " · " + plural(d.peers || 0, "device")] : null,
    d.blobs ? [T("Stored configs — the links your users already hold keep opening them"),
               plural(d.blobs, "config")] : null,
    d.mesh_links ? [T("Mesh links — the other panel builds its own"), plural(d.mesh_links, "link")] : null,
    /* ⚠️ ESCROW BELONGS HERE, not in the red box it used to sit in. The ciphertext genuinely cannot
       travel — a blob is sealed to THIS panel's vault, so the far panel would hold something openable by
       nobody, which is why transfer_strip clears it. But the ESCROW is not lost with it: the identity
       (`public_key`) does travel, the box is not touched and still holds its own key backups, so the far
       panel asks for a sealed copy on its first syncs and the node seals one to ITS vault. Listing that
       under "what stays with this panel — only you can put right there" described a repair the operator
       neither has to make nor can make, next to a genuine one (a split user), which is what made a
       healthy transfer read as damage. */
    strip.length ? [T("Escrowed server keys — re-sealed to the other panel's vault, not carried"),
                    names(strip)] : null,
    keysGo ? [T("Users' encryption keys — sealed for the other panel's vault; it takes them over by itself once its vault is open"),
              escVal, "stack"] : null,
  ].filter(Boolean);

  const box = (cls, icon, heading, rows, tail) => html`<div class=${"notice " + cls}>
    <${Ic} i=${icon}/>
    <div style="flex:1;min-width:0">
      <b>${heading}</b>
      <div class="ifcard-rows" style="margin-top:7px">${rows.map(([l, v, st]) => row(l, v, st))}</div>
      <div style="margin-top:8px">${tail}</div>
    </div>
  </div>`;
  return html`<${Fragment}>
    ${/* Always the WARN tone. This box used to turn red exactly when it held a split user — the mildest
          row in it, and a consequence of transferring one node out of several rather than a fault. These
          are things to be aware of before the roster is on someone else's panel, not damage. */ null}
    ${lost.length ? box("warn", "warn", T("Worth knowing before you do this"), lost,
        T("Nothing here disconnects anybody — every device keeps working. It is what the other panel will not know about, so you know where to look afterwards.")) : null}
    ${/* With subscription links the row above may ask for them to be re-sent, so this line promises only the configs then. */ null}
    ${kept.length ? box("ok", "check", T("What moves to the other panel"), kept, subs.length
        ? T("The node keeps running throughout — it is not reinstalled, its addresses don't change, and the configs your users hold don't have to be re-sent.")
        : T("The node keeps running throughout — it is not reinstalled, its addresses don't change, and nothing your users hold has to be re-sent.")) : null}
  <//>`;
}

export function openNodeTransfer(node) { openModal(html`<${NodeTransferSheet} node=${node}/>`); }
const TOKEN_PREFIX_HINT = "swgx1_…";   // i18n-keys: the literal prefix every transfer token starts with
export function NodeTransferSheet({ node }) {
  const [paste, setPaste] = useState("");
  const [pf, setPf] = useState(null);          // the checked target + what would move
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState("");

  /* TWO STEPS, deliberately. The paste is an address this panel has never spoken to, so "check" is a
     real action with a real answer — it reaches the target, proves the token works there, and reports
     what would move — and only then is there anything to confirm. Checking writes nothing. */
  const check = async () => {
    if (busy) return;
    setBusy("check"); setMsg(null);
    const r = await api.nodeTransferPreflight({ node: node.id, paste });
    setBusy("");
    if (!r.ok) { setPf(null); return setMsg({ k: "err", t: srvText(r) || T("couldn't reach that panel") }); }
    setPf(r.data);
  };
  const go = async () => {
    if (busy || !pf) return;
    setBusy("go"); setMsg(null);
    /* The users' keys go sealed for the other panel's vault, sealed HERE — this panel's vault key never leaves this browser
       (docs/TRANSFER-KEYS-PLAN.md). That needs the vault open; skipped, the node still moves and the other panel takes the
       keys over later with this panel's key pasted there. Only when the row said they can go: a vault there, and HTTPS with a
       publicly trusted certificate. */
    const esc = pf.escrow || [], vp = (pf.target || {}).vault_pub;
    let sealed = null;
    if (esc.length && vp && /^https:\/\//i.test((pf.target || {}).url || "") && (pf.target || {}).verified) {
      const n = esc.filter(u => u !== SUB_ORPHAN).length;
      const ok = await ensureVaultUnlocked({ always: true, title: T("Unlock to send the users' keys"),
        reason: T("The encryption keys of {v1} on this node are sealed for the other panel right here, in this browser — this panel's vault key goes nowhere. The vault has to be open for that.", { v1: n ? plural(n, "user") : T("unassigned devices") }),
        consequence: T("the node moves and nothing changes for its users, but the other panel won't open their stored configs until you paste this panel's encryption key there.") });
      // a read that failed stops here: the check promised the keys, and moving the node without them would say nothing
      if (ok && subSKCached()) { try { sealed = await sealUsersFor(vp, esc); } catch (e) { setBusy(""); return setMsg({ k: "err", t: String((e && e.message) || e) }); } }
    }
    const r = await api.nodeTransfer({ node: node.id, paste,
      ...(sealed && Object.keys(sealed).length ? { sealed, seal_to: vp } : {}) });
    setBusy("");
    if (!r.ok && r.code === "vault_changed") { setPf(null); return setMsg({ k: "err", t: srvText(r) }); }   // check again: the field comes back
    if (!r.ok) return setMsg({ k: "err", t: srvText(r) || T("the transfer didn't start") });
    await Store.poll();
    openModal(html`<${NodeTransferWatch} node=${node}/>`);
  };

  const tgt = (pf || {}).target || {};
  return html`<${Sheet} title=${T("Transfer · {v1}", { v1: node.name })}
    foot=${footRow({ onCancel: closeModal, disabled: !!busy || (pf && !paste.trim()),
      onAction: pf ? go : check,
      action: busy === "check" ? T("Checking…") : busy === "go" ? T("Transferring…")
              : pf ? T("Transfer to {v1}", { v1: tgt.name || tgt.url }) : T("Check the other panel") })}>
    <div class="notice"><${Ic} i="info"/><span>${transferIntro(node.name)}</span></div>
    ${/* ONLY WHILE IT IS STILL BEING ASKED. Once the pre-flight has run, the token has served its whole
          purpose — the panel it names has been reached and answered, and the box below says so by name.
          Leaving the field up made the confirm step re-present its own input, above three boxes that had
          already moved past it. Editing it resets the pre-flight (that is what onInput does), so the way
          back is to change it — which the link below the result offers explicitly. */ null}
    ${!pf ? html`<div class="field"><label>${T("The other panel's transfer token")}</label>
      <textarea class="ta" rows="3" spellcheck="false" autocomplete="off" value=${paste}
        placeholder=${TOKEN_PREFIX_HINT}
        onInput=${e => { setPaste(e.target.value); setPf(null); setMsg(null); }}></textarea>
      <div class="hint">${T("On the other panel: Nodes → Add node, then copy its Transfer token — it carries that panel's address and the new node's key together. An enrolment command still works if you have one; nothing is ever run.")}</div></div>` : null}
    ${pf ? html`<${Fragment}>
      ${/* THREE postures, not two. The first version said "self-signed" for anything not CA-verified, which
            over a plain-HTTP address is simply false — there is no certificate at all there, and the one
            thing an operator must be told is that the token and every config cross in the clear. Found by
            pasting an http:// address at it. */''}
      ${(() => {
        const plain = /^http:\/\//i.test(tgt.url || "");
        const cls = plain ? "danger" : tgt.verified ? "ok" : "warn";
        const icon = plain ? "warn" : tgt.verified ? "check" : "shield";
        const text = plain
          ? T("Reached {v1} — over plain HTTP. Everything in this transfer, the other panel's token included, crosses unencrypted, and the node will dial it the same way.", { v1: tgt.url })
          : tgt.verified
          ? T("Reached {v1} — its certificate is publicly trusted, and the node will check the same thing before it moves.", { v1: tgt.url })
          : T("Reached {v1}. Its certificate is self-signed, so the node will accept it only if it presents the exact certificate this panel just saw.", { v1: tgt.url });
        return html`<div class=${"notice " + cls}><${Ic} i=${icon}/><span>${text}</span></div>`;
      })()}
      <${TransferOutcome} d=${pf} preview=${true}/>
      <button class="btn btn-ghost btn-mini" style="margin-top:10px"
        onClick=${() => { setPf(null); setMsg(null); }}>${T("Use a different token")}</button>
    <//>` : null}
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

/* The wait, and it is a real one. The node learns the new address on its next sync, verifies it, and
   only then moves; until it does, this panel is still its panel and nothing has been lost. So the
   question this screen answers is the one G1 asks — "is it Reporting on the target panel?" — and it
   answers it by ASKING that panel, not by noticing our own silence, which cannot tell a node that moved
   from a node that died. */
export function openNodeTransferWatch(node) { openModal(html`<${NodeTransferWatch} node=${node}/>`); }
export function NodeTransferWatch({ node }) {
  const [st, setSt] = useState(undefined);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true, timer = 0;
    const tick = async () => {
      const r = await api.nodeTransferStatus(node.id);
      if (!live) return;
      setSt(r && r.ok ? r.data : null);
      if (!(r && r.ok && r.data && r.data.state === "done")) timer = setTimeout(tick, 4000);
      else Store.poll();
    };
    tick();
    return () => { live = false; clearTimeout(timer); };
  }, [node.id]);
  const done = (st || {}).state === "done";
  const drop = async () => {
    if (busy) return;
    setBusy(true);
    const r = await api.nodeTransferCancel({ node: node.id });
    setBusy(false);
    if (!r.ok) { toast(srvText(r) || T("couldn't cancel"), "err"); return; }
    await Store.poll();
    toast(done ? T("Cleared.") : T("Transfer withdrawn — the node stays on this panel."), "ok");
    closeModal();
  };
  return html`<${Sheet} title=${T("Transfer · {v1}", { v1: node.name })}
    foot=${footRow({ left: html`<button class="btn btn-ghost" disabled=${busy} onClick=${drop}>
        ${done ? T("Clear this") : T("Withdraw the transfer")}</button>`,
      onCancel: closeModal, cancelLabel: T("Close") })}>
    ${done
      ? html`<div class="notice ok"><${Ic} i="check"/><span>${T("{v1} is now reporting on {v2}. This panel has discarded the token it was given, and this node's record here is yours to keep or remove.", { v1: node.name, v2: (st || {}).url || T("the other panel") })}</span></div>`
      : html`<${Fragment}>
        <div class="notice"><${Ic} i="clock"/><span>${T("Waiting for {v1} to appear on {v2}. It learns the new address on its next sync, checks that panel's identity, and only then moves — so until it does, it is still fully yours.", { v1: node.name, v2: (st || {}).url || T("the other panel") })}</span></div>
        ${st && st.reachable === false ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("The other panel isn't answering this panel right now ({v1}). The node will keep trying; nothing is lost while it can't get through.", { v1: st.error || "" })}</span></div>` : null}
      <//>`}
    <div class="hint">${T("Withdrawing takes the address back. The node never left, so there is nothing to roll back — it simply stops being offered somewhere else.")}</div>
  <//>`;
}

/* The other end of the migration: the old box is still out there, and both of the operator's decisions
   about it are one click. Rolling back puts its own unmodified token back — it needs no shell on either
   box. Discarding forgets the credential, so the badge stops claiming a box that no longer exists;
   removing the old box was never the panel's call to make (G14). */
export function openNodeRollback(node) { openModal(html`<${NodeRollbackSheet} node=${node}/>`); }
export function NodeRollbackSheet({ node }) {
  const [busy, setBusy] = useState("");
  const at = (node.superseded_box || {}).at;
  const run = async (discard) => {
    if (busy) return;
    setBusy(discard ? "forget" : "back");
    const r = await api.nodeRebuildRollback(discard ? { node: node.id, discard: true } : { node: node.id });
    if (!r.ok) { toast(srvText(r) || T("couldn't roll back"), "err"); setBusy(""); return; }
    await Store.poll();
    toast(discard ? T("Old box forgotten.") : T("Rolled back — the old box resumes on its next sync."), "ok");
    closeModal();
  };
  return html`<${Sheet} title=${T("The old box · {v1}", { v1: node.name })}
    foot=${footRow({
      left: html`<button class="btn btn-ghost" disabled=${!!busy} title=${T("Forget the old box's token — the badge goes away and this panel keeps the new box")} onClick=${() => run(true)}>${busy === "forget" ? T("Working…") : T("It's gone — forget it")}</button>`,
      onCancel: closeModal, disabled: !!busy, onAction: () => run(false),
      action: busy === "back" ? T("Working…") : T("Roll back to it") })}>
    <div class="notice"><${Ic} i="info"/><span>${oldBoxLive(node.name, at ? T("{ago} ago", { ago: seen(Math.floor(panelNowS() - at)) }) : T("recently"))}</span></div>
    <div class="notice warn"><${Ic} i="warn"/><span>${T("Rolling back hands this panel back to the old box: its own token starts working again and it picks up on its next sync, devices and all. Whatever you installed on the new box stops syncing instead — nothing on it is touched, and you can migrate again whenever you like.")}</span></div>
    <div class="hint">${T("If the migration went fine and the old server is decommissioned, forget it instead — that only drops the panel's copy of its old token.")}</div>
  <//>`;
}
export function openNodeRotate(node) { openModal(html`<${NodeRotateSheet} node=${node}/>`); }
export function NodeRotateSheet({ node }) {
  const go2 = async () => { const r = await api.nodeRotate({ id: node.id }); if (!r.ok) { toast(srvText(r) || T("rotate failed"), "err"); return; } openModal(html`<${NodeTokenSheet} name=${node.name} token=${r.data.token} isNew=${false} kind=${node.kind} platform=${node.platform} endpoint=${node.endpoint_host}/>`); };
  return html`<${Sheet} title=${T("Rotate token · {v1}", { v1: node.name })}
    foot=${footRow({ onCancel: closeModal, onAction: go2, action: T("Rotate") })}>
    <div class="notice warn"><${Ic} i="warn"/><span>${T("The current token stops working immediately. Re-enroll the node with the new token or it will go offline.")}</span></div>
  <//>`;
}
export function openNodeRemove(node) { openModal(html`<${NodeRemoveSheet} node=${node}/>`); }
export function unflagNode(n) {   // cancel a pending soft removal — keep the node
  mutate({
    key: "node:" + n.id,
    patch: s => { const x = s.nodes.find(y => y.id === n.id); if (x) { delete x.removing; delete x.removing_at; } },
    call: () => api.nodeUnflagRemove({ id: n.id }),
  });
}
// Force-remove a node — destructive (cuts it off immediately + drops peers that live only here), so gated behind typing "DELETE <name>" (case-sensitive), like deleting an interface/turn-proxy.
export function ForceRemoveNodeSheet({ node }) {
  const [txt, setTxt] = useState(""); const [busy, setBusy] = useState(false);
  const phrase = T("DELETE {v1}", { v1: node.name });
  const ok = txt === phrase;
  const here = Store.recon.peers.filter(p => p.targets.some(t => t.node === node.id));
  const foB = node.failover && node.failover.primary === node.id ? node.failover.failover : "";   // its failover node takes them over
  const onlyHere = foB ? 0 : here.filter(p => new Set(p.targets.map(t => t.node)).size === 1).length;
  const del = () => {
    if (!ok || busy) return;
    setBusy(true); closeAllModals();
    mutate({
      key: "node:" + node.id,
      patch: s => {                                  // optimistic: drop the node + purge its targets (mirrors the cascade)
        s.nodes = s.nodes.filter(x => x.id !== node.id);
        if (foB) return;                             // the take-over moves them: the next poll shows where
        for (const id of Object.keys(s.roster.peers)) {
          const p = s.roster.peers[id]; p.targets = p.targets.filter(t => t.node !== node.id);
          if (!p.targets.length) delete s.roster.peers[id];
        }
      },
      call: () => api.nodeDelete({ id: node.id }),
    });
    toast(T("Node force-removed."), "ok");
  };
  return html`<${Sheet} title=${T("Force remove · {v1}", { v1: node.name })}
    foot=${footRow({ onCancel: closeModal, danger: true, disabled: !ok || busy, onAction: del, action: T("Force remove") })}>
    <div class="notice warn"><${Ic} i="warn"/><span>${forceRemoveWarn(node.name, onlyHere)}</span></div>
    ${foB ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("{v1} keeps a copy of this node: when it goes, {v1} takes over the devices of every interface and WDTT or csqtt server it holds a copy of, and the rest go with this node. To remove this node and its devices on purpose, remove {v1} first.", { v1: Store.nodeName(foB) })}</span></div>` : null}
    <div class="field"><label>${typeToConfirm(phrase)}</label><input autofocus value=${txt} onInput=${e => setTxt(e.target.value)} placeholder=${phrase} autocomplete="off" spellcheck="false"/></div>
  <//>`;
}
export function NodeRemoveSheet({ node }) {
  const [flagged, setFlagged] = useState(!!node.removing);
  const here = Store.recon.peers.filter(p => p.targets.some(t => t.node === node.id));
  const onlyHere = here.filter(p => new Set(p.targets.map(t => t.node)).size === 1).length;
  const fo = node.failover || {}, isA = fo.primary === node.id, isB = !!fo.primary && !isA;
  const note = isB ? T("It is {v1}'s failover node: removing it removes its copies and the devices stay on {v1}. Clients connected here right now lose their connection.", { v1: Store.nodeName(fo.primary) })
    : isA && here.length ? T("{v1} reference it.", { v1: plural(here.length, "device") })
    : !here.length ? T("No devices reference it.")
    : onlyHere ? T("{v1} reference it; {n} live only here and will be dropped.", { v1: plural(here.length, "device"), n: onlyHere })
    : T("{v1} reference it.", { v1: plural(here.length, "device") });
  // A declaratively-managed node cannot be uninstalled by `bootstrap.sh uninstall` — that command
  // REFUSES on such a host (it would write into /opt the configuration cannot see). And removing the
  // module does NOT tell the panel (nothing calls /api/node/goodbye), so the node does not sign off
  // on its own — it lingers until Force-removed here. Both facts change the instructions below.
  const declarative = !!node.declarative;
  const nixos = node.platform === "nixos";
  const uninstall = declarative
    ? (nixos ? "services.swg-node.enable = false;   # then: sudo nixos-rebuild switch" : "")   // i18n-keys: generated Nix — file text, copied verbatim
    : bootCmd("uninstall");
  const flag = () => { setFlagged(true); mutate({
    key: "node:" + node.id,
    patch: s => { const n = s.nodes.find(x => x.id === node.id); if (n) n.removing = true; },
    call: () => api.nodeFlagRemove({ id: node.id }),
  }); };
  const force = () => pushModal(html`<${ForceRemoveNodeSheet} node=${node}/>`);   // typed "DELETE <name>" confirmation (matches interface/turn-proxy deletes)
  return html`<${Sheet} title=${T("Remove {v1}", { v1: node.name })}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button>
      ${flagged ? null : html`<button class="btn btn-primary" onClick=${flag}>${T("Flag for removal")}</button>`}
      <button class="btn btn-danger" onClick=${force}>${T("Force remove now")}</button></>`}>
    ${flagged
      ? html`<div class="notice"><${Ic} i="info"/><span>${flaggedForRemoval()}</span></div>`
      : html`<div class="notice"><${Ic} i="info"/><span>${declarative
          ? T("This node is managed declaratively. Remove it from the configuration that declares it and rebuild — it won't sign off on its own, so Force-remove it here afterwards. It keeps serving its {v1} until then.", { v1: plural(here.length, "device") })
          : T("Clean removal: flag the node, then run the uninstall command on the server. The node keeps serving its {v1} until it confirms, then drops itself from the panel.", { v1: plural(here.length, "device") })} ${note}</span></div>`}
    ${isA ? html`<div class="notice warn" style="margin-top:14px"><${Ic} i="warn"/><span>${T("{v1} keeps a copy of this node: when it goes, {v1} takes over the devices of every interface and WDTT or csqtt server it holds a copy of, and the rest go with this node. To remove this node and its devices on purpose, remove {v1} first.", { v1: Store.nodeName(fo.failover) })}</span></div>` : null}
    ${(() => {                                            // …and the exit groups: who is left in each, on every node that uses it
      const left = (g, at) => groupMembers(g, at).some(id => id !== node.id), mine = exitGroups().filter(g => g.nodes.includes(node.id));
      const alone = mine.map(g => [g, groupUses(g.id).map(u => u.node).filter(n => n !== node.id && !left(g, n))]).filter(([, at]) => at.length);
      const on = mine.filter(g => left(g, "") && !alone.some(([x]) => x === g));
      return html`${on.length ? html`<div class="notice" style="margin-top:14px"><${Ic} i="info"/><span>${T("It leaves the exit groups it is in: {v1}. Their traffic goes through the other nodes of each.", { v1: on.map(g => g.name).join(", ") })}</span></div>` : null}
        ${alone.length ? html`<div class="notice warn" style="margin-top:14px"><${Ic} i="warn"/><span>${alone.flatMap(([g, at]) => [true, false].map(b => [g, b, at.filter(n => groupBlocks(g, n, node.id) === b)]))
          .filter(([, , at]) => at.length).map(([g, b, at]) => html`<div>${b ? T("After that the exit group {v1} has no node left for {v2}: its traffic there stops.", { v1: g.name, v2: at.map(n => Store.nodeName(n)).join(", ") })
            : T("After that the exit group {v1} has no node left for {v2}: its traffic there leaves as if there were no group.", { v1: g.name, v2: at.map(n => Store.nodeName(n)).join(", ") })}</div>`)}</span></div>` : null}`;
    })()}
    ${uninstall ? html`<div class="field" style="margin-top:14px"><label>${declarative ? T("Set in the node's configuration, then rebuild") : T("Run on the node to uninstall + sign off")}</label>
      <div class="cmdrow"><div class=${"tokenbox" + (declarative ? " block" : "")}>${uninstall}</div><button class="copyaction" onClick=${() => copy(uninstall, T("Copied"))}><${Ic} i="copy"/> ${T("Copy")}</button></div>
      <div class="hint">${declarative ? T("Removing the module stops swg-noded / swg-agent but does not tell the panel — Force remove clears it here.") : T("Removes swg-noded / swg-agent and tells the panel it's gone. Force remove is for when the server is unreachable.")}</div></div>` : null}
  <//>`;
}
