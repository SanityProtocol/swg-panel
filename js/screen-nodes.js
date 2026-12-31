/* screen-nodes.js — the fleet: the node list, one node's page, its health and its updates.
 *
 * LAYER 10 (see docs/APP-JS-SPLIT-PLAN.md). A screen: nothing imports it except the router table.
 *
 * The host/node update lifecycle lives here rather than in app.js because the pill that reports it IS a
 * node card. hostUpdating/pendingUpdateDone/seenPanelVer are module-level on purpose: an update outlives
 * the component that started it — the panel restarts mid-update on a master — so the state has to sit
 * above any mount.
 */

import { openLogs, NODE_SOURCES } from "./journal.js";   // the node's live logs, from its page
import { $, esc, seen, dur, ago, fmtBytes, tkey, ipOf, portOf, listenAddr, panelNowS, isMobile, isPrivIp, workWord } from "./util.js";
import { Store, api, bus, useStore } from "./store.js";
import { exitGroup, exitPeersNow, groupBadge } from "./exitgroups.js";
import { go } from "./router.js";
import { pickThemed, NODE_COLOR_DEFAULT, toThemed, themeMode } from "./theme.js";
import { kindOf, iTypeOf, targetType, nodeStale, nodeStatusOf, lastHeard, ifaceNotUp, wdttOn, ghostIface, ghostPeers, turnDown,
         turnProxiesFor, ifaceIsAwg, kindLabel, platformLabel, candDialPort, scKindByName, awgDict3, awg3Cls, awg3Tip, tip3, foRoWhy, ifFieldLabel, foServingOn, nodeWork, eitherWork } from "./model.js";
import { turnFork, turnColor, turnForkList, forkLabel, forkProduct, forkPickLabel } from "./turn-catalog.js";
import {
  Ic, ICON, Tag, Panel, Badge, StatusTag, CmdErr, Sheet, footRow, secTitle, SearchBox, Switch, Dropdown,
  Popover, Portal, toast, copy, mutate, openModal, pushModal, closeModal, openConfirm, ConfirmSheet,
  opTag, procTag, procErr, inProc, procFailed, procSuccess, procAborted, isUpdateState, procInClass,
  dismissNodeProc, dismissHostProc, statusLabel, LogBody, logRaw, useReorder, GRIP_SVG,
  orderById, rowSingle, rowDouble, rowNoSelect, RowError, goSettings, ifaceReady, ifaceWasBusy, ifaceFlash, adoptSeen,
  trackIfaceOps, StoreOffBanner, ifaceColor, meshGenColor, meshGenLabel, dlul, ifopBusy, applyThemeMode, paintThemeBtn,
  rate, awgSwitchTag, rateCell, workRuns, workTag, settleTag, WorkLine, RestartLine, procLabel,
} from "./ui.js";
import { T, Trich, Tsplit, plural, pluralWord, srvText, srvVars } from "./i18n.js";
import { Sparkline, MiniArea, MultiRing, RingLegend, TrendArea, TrendSpark, RankBars, RangeTabs,
         RangedHistory, ThroughputChart, OnlineBlocks, cpuColor, histTime, ChartHover, IfaceThroughput,
         RANGE_CAP, axisCap, lossColorMesh } from "./charts.js";
import { orphCount, OnlinePeersTag, OnlineUsersTag, MeshStat, meshHealth, DropsPop, DropsFigure, dropsEnough, LossPop, onlineUserRows, onlinePeerRows,
         serviceIssues, bootUnsure, recentActivity, evItem, evAction, evClick, evDecorate, dashState, DASH_RANGES, reachSkipText, reachStaleText,
         promotedAt, promotedBy, foCountTag } from "./views.js";
import { TurnProxiesBlock, turnEnabled, WdttCard, WDTT_COLOR, ForkTag, ifaceTurnBadges, openEditWdtt, openEditCsqtt,
         openSetupTurn, startErr, fetchOf, FetchTag, wdttRecreateFresh, wdttRestoreIdentity, WdttDeleteSheet, ServerForkTag, DeleteTurnSheet } from "./turn.js";
import { PeerGrid, NodeRail, NodesRailPanel } from "./grids.js";
import { IgnoredIfacesCard, openOnboardIface, openEditIface, openConnectionEdit, OrphanRow,
         AdoptIfaceSheet, AdoptDormantWdttSheet, AdoptCsqttSheet } from "./iface.js";
import { openNodeCreate, openNodeEdit, openNodeRemove, openNodeRecover, openNodeRotate, openNodeRollback, openNodeTransferWatch,
         openNodeMigrate, openNodeTransfer, unflagNode, bootCmd, openFailoverSetup, openFailoverResync, openFailoverDetach,
         FoCopy, foCopyText } from "./sheets-crud.js";
import { ensureVaultUnlocked, ifaceKeyAutoRestore, ifaceKeyRetry, subSKCached, takeOver, TakeOverField } from "./crypto.js";
import { confirmRestoreInterface, confirmRestoreAllInterfaces, openRecreateRekey } from "./peer-actions.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef, useMemo } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

/* Update-dialog prose. Each is ONE sentence with bold runs inside it; {side} is "node's" / "panel's", which
   is itself translated, so the whole thing has to be one key rather than a phrase built around a variable. */
function fullUpdateIntro(side) {
  const [a, b] = Tsplit("For a {what} — including third-party components (docker / wg-awg / turn-proxies) — run this on the {side} box:", "what", { side });
  return html`<${Fragment}>${a}<b>${T("full, controlled update")}</b>${b}<//>`;
}
function autoUpdateIntro(side) {
  const one = T("For an {what}, press {press} below. This also {repairs} the {side} box — reinstalls anything missing, re-enables services, and rebuilds the datapath (e.g. the AmneziaWG kernel module) — so it's worth running even when you're already up to date.", { side });
  const [a, r1] = [one.split("{what}")[0], one.split("{what}").slice(1).join("{what}")];
  const [b, r2] = [r1.split("{press}")[0], r1.split("{press}").slice(1).join("{press}")];
  const [c, d] = [r2.split("{repairs}")[0], r2.split("{repairs}").slice(1).join("{repairs}")];
  return html`<${Fragment}>${a}<b>${T("automatic update of SWG components only")}</b>${b}<b>${T("Update now")}</b>${c}<b>${T("repairs")}</b>${d}<//>`;
}
// The declarative pair. Deliberately does NOT promise the repairs the bootstrap updater performs
// (reinstall what is missing, re-enable services, rebuild the datapath) — a rebuild does none of
// that, it re-realises what the configuration already says, and claiming otherwise is how an
// operator ends up believing a repair ran.
function declUpdateIntro(side, hasCmd) {
  // Without a command to show, the sentence must not end by promising one. That case is real: an
  // operator can declare a host managed without this panel knowing WHAT manages it, and printing the
  // bootstrap command there is the one thing that must never happen.
  const [a, b] = hasCmd
    ? Tsplit("This box's installation comes from its {what}, so an update is a rebuild of it — run this on the {side} box:", "what", { side })
    : Tsplit("This box's installation comes from its {what}, so an update is a rebuild of it — do that on the {side} box, however that configuration is applied.", "what", { side });
  return html`<${Fragment}>${a}<b>${T("own configuration")}</b>${b}<//>`;
}
function declAutoIntro(auto) {
  if (!auto) return html`<${Fragment}>${Trich("There is no rebuild wired to this button on this host, so it can't start one — that is deliberate: a button that reported success and changed nothing would be worse. Set the module's *selfUpdate* option to wire it, or run the command above.")}<//>`;
  return html`<${Fragment}>${Trich("*Update now* asks this host to rebuild itself from that configuration. What it lands on is whatever the configuration's lock pins, so refresh the swg input first if you want a newer version — and the rebuild's own errors come back here if it fails.")}<//>`;
}
function updatedFromTo(from, to) {
  const one = T("The panel was updated from {from} to {to}.");
  const [a, r1] = [one.split("{from}")[0], one.split("{from}").slice(1).join("{from}")];
  const [b, c] = [r1.split("{to}")[0], r1.split("{to}").slice(1).join("{to}")];
  return html`<${Fragment}>${a}<b>v${from}</b>${b}<b>v${to}</b>${c}<//>`;
}
function entryServersRun() {
  const [a, b] = Tsplit("All servers run {daemon}, which syncs to this panel over HTTPS — the node needs no inbound access.", "daemon");
  return html`<${Fragment}>${a}<span class="mono">swg-noded</span>${b}<//>`;
}

/* "The node no longer reports X. <verdict>, so …" — the verdict is COLOURED (green if the key survives, red
   if it doesn't), so it cannot be one text node. One key with a {verdict} marker, split around the span. */
function goneSentence(text, ok, verdict) {
  const [before, after] = [text.split("{verdict}")[0], text.split("{verdict}").slice(1).join("{verdict}")];
  return html`<${Fragment}>${before}<span class=${ok ? "mi-ok" : "mi-bad"}>${verdict}</span>${after}<//>`;
}

// The platform pill and what it says on hover. Two render sites (the node header and the Nodes list) share it
// so they cannot drift. A native `title` was the first version and it was the wrong idiom: it takes about a
// second to appear, cannot be styled, and puts four unrelated facts on one line. This is the app's own bubble
// (.turnwrap/.turnbub), the same one the peer status and "connected via" chips use.
function platformPill(nrec) {
  if (!nrec || !nrec.platform) return null;
  const decl = !!nrec.declarative, i = nrec.platform_info || {};
  const tone = decl ? "nix" : "os";
  const head = i.name || (platformLabel(nrec.platform) + (i.version ? " " + i.version : ""));
  // Popover, not the CSS-only .turnbub: the node card is `overflow:hidden`, so a bubble anchored inside it is
  // CLIPPED — measured, two thirds of it cut off. Popover portals out and positions against the viewport, which
  // is what it exists for. hoverOnly, because this is a label to read, not a menu to operate.
  //
  // The bubble states FACTS about the host and nothing else. "This installation is owned by its own
  // configuration" used to sit under them, and it was explaining NixOS to the only people who ever saw it. The
  // pill's COLOUR already carries that distinction, which is the whole reason it has two.
  return html`<${Popover} hoverOnly cls="platwrap" popCls="osbub" trigger=${html`
      <span class=${"tport " + tone}>${platformLabel(nrec.platform)}</span>`}>
    <span class="osbub-h" style=${"color:var(--tport-" + tone + ")"}>${head}</span>
    ${i.kernel ? html`<span class="osbub-r"><span class="osbub-k">${T("Kernel")}</span><span class="osbub-v">${i.kernel}</span></span>` : null}
    ${nrec.arch ? html`<span class="osbub-r"><span class="osbub-k">${T("Architecture")}</span><span class="osbub-v">${nrec.arch}</span></span>` : null}
  <//>`;
}

export function HealthDot({ issues, i18n }) {
  if (!issues || !issues.length) return null;
  const n = issues.length;
  // The lines were rendered RAW, so the bubble read half-translated: its header went through T() while every
  // sentence under it stayed English. They carry an interface name, so the panel now ships them perr-shaped
  // ({v1} sentence + values) alongside the plain English, and srvText() — the same helper every other server
  // sentence already uses — translates one. Falls back to the English list when the node record predates it.
  const line = i => (i18n && i18n[i]) ? srvText(i18n[i]) : issues[i];
  // plural(), not `issue${n>1?"s":""}` — the badge was the last English word in a bubble whose header and
  // lines are both translated now, and Russian picks between three forms that an English -s cannot express.
  const trigger = html`<span class="badge b-issue ic"><${Ic} i="warn"/>${plural(n, "nom|issue")}</span>`;
  return html`<${Popover} cls="onlinetag bare healthpop" trigger=${trigger}>
    <div class="onpop-h">${T("{v1} on this node", { v1: plural(n, "nom|issue") })}</div>
    ${issues.map((it, i) => html`<div class="onrow hrow"><span class="on-name">${line(i)}</span></div>`)}
  </${Popover}>`;
}
const _CTR_PROC = new Set(["adopted-container", "adopt-container-failed"]);   // one interface's outcome, not the node's

/* §1.2 — the superseded box. A migration leaves TWO boxes alive: the new one, and the old one still
   running and still serving the peers it had, locked out of this panel by a rotated token and nothing
   else. That has to be visible on the node ROW rather than only inside the node, because an operator with
   twenty nodes needs to see at a glance which ones have an old server still out there. On the node's own
   page the same badge is the door to both decisions (roll back to it / it's gone) — a badge nobody can
   act on is a badge nobody reads. */
function supersededTitle(n) {
  const at = (n.superseded_box || {}).at;
  const when = at ? T("{ago} ago", { ago: seen(Math.floor(panelNowS() - at)) }) : T("recently");
  return T("Migrated {v1}. The old server is still running and still serving its devices — it's locked out of this panel by a rotated token, nothing else. Roll back to it in one click, or tell the panel it's gone.", { v1: when });
}
function SupersededTag({ n, onClick }) {
  const inner = html`<${Fragment}><${Ic} i="server"/> ${T("tag|old box alive")}<//>`;
  return onClick
    ? html`<button class="nstat superseded asbtn" title=${supersededTitle(n)} onClick=${onClick}>${inner}</button>`
    : html`<span class="nstat superseded" title=${supersededTitle(n)}>${inner}</span>`;
}

/* T-10's badge, and the same reasoning one operation over: a node on its way to (or now living on) a
   DIFFERENT PANEL is a fact about the fleet, not a detail inside one node. While it is pending the node
   is still fully ours and still syncing here, which is exactly the state an operator would otherwise
   have no way to see; once it is done, the record here is a keepsake and the badge says so. */
function transferTitle(n) {
  const x = n.transfer || {};
  const where = x.target_name || x.url || T("another panel");
  return x.state === "done"
    ? T("This node now reports to {v1}. Its record here no longer controls it — keep it for reference, or remove it.", { v1: where })
    : T("Being handed to {v1}. It keeps syncing here until that panel answers it, so nothing has moved yet.", { v1: where });
}
/* T-16 — the other end of a Transfer, and the only one that is not an alert. The receiving panel has
   recorded where a node came from since T-10 and showed it nowhere, so an operator on the target had no
   way to know that this node's history and its stored baselines are on somebody else's panel — or that a
   split user's other peers still live there. It needs no action and never expires, so it is a quiet pill
   on the node's own page rather than a badge on every row for ever. */
/* The note this panel keeps about a node that came from somewhere else — and, until now, kept for ever:
   nothing cleared `transferred_from`, so a node transferred once wore the badge for the rest of its life,
   long after the fact stopped being news. It cannot expire on a timer either, because how long it stays
   interesting is the operator's judgement and not a constant. So it is DISMISSABLE: the tag opens this,
   which says exactly where and exactly when, and offers to clear it. */
function ArrivedSheet({ n }) {
  useStore();                                   // a take-over below re-renders it without its section
  const x = n.transferred_from || {};
  const [busy, setBusy] = useState(false);
  // The users of THIS node whose keys the take-over could not do alone (docs/TRANSFER-KEYS-PLAN.md §6, option C) — the same
  // count the Users strip shows for the whole panel, narrowed to who has a device here.
  const onNode = p => (p.targets || []).some(t => t.node === n.id);
  const sealedHere = subSKCached() ? takeOver.left.filter(uid => Store.peersOfUser(uid).some(onNode)).length : 0;
  const orphanHere = subSKCached() && takeOver.orphan && Store.unassignedPeers().some(onNode);
  const when = (() => {
    if (!x.at) return T("an unrecorded time");
    const d = new Date(x.at * 1000);
    const p2 = v => String(v).padStart(2, "0");
    return T("{date} at {time}", { date: `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}`,
                                   time: `${p2(d.getHours())}:${p2(d.getMinutes())}` });
  })();
  const clear = async () => {
    if (busy) return;
    setBusy(true);
    const r = await api.nodeArrivedClear({ id: n.id });
    setBusy(false);
    if (r && r.ok) { closeModal(); await Store.poll(); }
    else toast(srvText(r) || T("Couldn't clear it."), "err");
  };
  /* 700, measured rather than picked: "Arrived from <url> on <date> at <time>." runs to ~629px at the
     sheet's 15px face for a normal panel URL, and the body's own padding takes 40 more. At the default
     640 the line broke mid-sentence. The Sheet clamps to the viewport, so this stays sane on a phone. */
  return html`<${Sheet} title=${T("Transferred here")} width=${700} onClose=${closeModal}
    foot=${html`<${Fragment}><button class="btn btn-ghost" disabled=${busy} onClick=${clear}>${busy ? T("Clearing…") : T("Clear")}</button>
      <span class="grow"></span><button class="btn btn-primary" onClick=${closeModal}>${T("Close")}</button><//>`}>
    <p style="margin:0">${Trich("Arrived from *{v1}* on *{v2}*.",
        { v1: x.url || T("another panel"), v2: when })}</p>
    ${x.node_name && x.node_name !== n.name
      ? html`<p class="hint" style="margin:8px 0 0">${T("It was called «{v1}» there.", { v1: x.node_name })}</p>` : null}
    <p class="hint" style="margin:10px 0 0">${T("Anything from before that — its history, its stored baselines — is still on that panel. Clearing this only removes the note here; the node is not touched.")}</p>
    ${sealedHere || orphanHere ? html`<div class="notice warn" style="margin-top:14px"><${Ic} i="warn"/><div style="flex:1;min-width:0">
      <b>${sealedHere ? T("Encryption keys of this node's users still sealed by that panel: {v1}.", { v1: plural(sealedHere, "user") })
                      : T("This node's unassigned devices' configs are still sealed by that panel.")}</b>${" "}${T("Paste its encryption key to take them over.")}
      <div style="margin-top:10px"><${TakeOverField} from=${x.url || ""}/></div></div></div>` : null}
  <//>`;
}

function ArrivedTag({ n }) {
  const x = n.transferred_from || {};
  const when = x.at ? T("{ago} ago", { ago: seen(Math.floor(panelNowS() - x.at)) }) : T("recently");
  const where = x.url || T("another panel");
  const title = x.node_name && x.node_name !== n.name
    ? T("Transferred here from {v1} {v2}, where it was called «{v3}». Anything from before that — its history, its stored baselines — is still on that panel.", { v1: where, v2: when, v3: x.node_name })
    : T("Transferred here from {v1} {v2}. Anything from before that — its history, its stored baselines — is still on that panel.", { v1: where, v2: when });
  return html`<button class="nstat xferdone" title=${title} style="cursor:pointer;border:0"
    onClick=${e => { e.stopPropagation(); openModal(html`<${ArrivedSheet} n=${n}/>`); }}><${Ic} i="server"/> ${T("tag|arrived here")}</button>`;
}

function TransferTag({ n, onClick }) {
  const done = (n.transfer || {}).state === "done";
  const inner = html`<${Fragment}><${Ic} i=${done ? "check" : "clock"}/> ${done ? T("tag|transferred") : T("tag|transferring")}<//>`;
  const cls = "nstat " + (done ? "xferdone" : "superseded");
  return onClick
    ? html`<button class=${cls + " asbtn"} title=${transferTitle(n)} onClick=${onClick}>${inner}</button>`
    : html`<span class=${cls} title=${transferTitle(n)}>${inner}</span>`;
}

export function NodeDetail({ node: rawName }) {
  const name = decodeURIComponent(rawName);   // `name` is the node id (the connector); display uses dname
  const node = Store.node(name);
  const nrec = Store.nodes.find(x => x.id === name) || {};   // full record carries health
  const meta = Store.describe[name] || null;       // interface meta from the consolidated state
  const metaErr = node && !meta;

  // if a node we were viewing gets removed (force-remove, or a flagged node that signed off), bounce
  // to the Nodes list instead of stranding the operator on a dead detail page. A node that was never
  // here (stale link) just shows the message below.
  const seenRef = useRef(false);
  useEffect(() => { if (node) seenRef.current = true; else if (seenRef.current) go("#/nodes"); }, [node]);

  // split the node's interfaces: USER interfaces (operator-created) vs SYSTEM mesh links (node↔node connections).
  // System ifaces are EXCLUDED from the user list by BOTH the reported `system` flag AND the reserved name
  // prefix — a mesh iface mid-delete loses its override flag but keeps its swg_ name, so it must never leak
  // onto the User-interfaces screen as a card.
  const meshPfx = (nrec.mesh_prefix || (Store.panelSettings || {}).reserved?.iface_prefix || "swg_");
  const isSysName = k => k.startsWith(meshPfx) || k.startsWith("swg_");
  const isSysIface = k => (meta[k] && meta[k].system) || isSysName(k);
  const userKeys = meta ? Object.keys(meta).filter(k => !isSysIface(k)) : [];
  /* T-14 — interfaces the NODE runs that this panel has no record of. They used to render as ordinary
     cards, so nothing said that this panel manages neither their peers nor their settings, and that a
     rebuild cannot bring them back. The panel REPORTS them and never adopts one on its own: recording an
     interface because a box runs it would make the sync loop compute a desired peer set for peers it has
     never seen, which converges to zero. Adopting stays the operator's explicit act. */
  const _unmanaged = new Set(nrec.unmanaged_ifaces || []);
  // drag-to-reorder the (user) interface cards — the saved order overlays the node's reported set, and
  // WDTT-owned interfaces reorder alongside the wg/awg ones (same "User interfaces" grid, so one order).
  // `gone` keeps an interface being deleted in the list until the node stops reporting it, so its
  // "deleting" card holds the SLOT the live card had: without it the name left ifaceIds the moment its
  // server died and the card re-rendered outside the ordered grid — jumping to the top mid-teardown.
  const ifaceIds = nodeIfaces(name, { gone: true }).map(x => x.ifn);
  const ifReorder = useReorder(ifaceIds, ids => mutate({
    patch: s => { const nn = (s.nodes || []).find(x => x.id === name); if (nn) nn.iface_order = ids; },
    call: () => api.saveOrder({ kind: "iface", node: name, order: ids }),
  }));

  if (!node) return html`<div class="screen"><div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><b>${name}</b></div>
    <div class="empty"><b>${T("Unknown server")}</b>${T("this server isn't in the fleet.")}</div></div>`;
  const dname = node.name || name;

  const live = Store.recon.nodeStatus[name] === "live";
  // T-24: a migration in flight is ONE fact, and while it is true this page stops offering per-item
  // actions. Every card state below is a truthful symptom of a healthy move — links re-provisioning,
  // interfaces creating, a WDTT server the node has legitimately stopped reporting — and meeting them all
  // at once, each with a button that would make things worse, is how an operator is talked into breaking
  // a migration that was going fine.
  const migrating = !!nrec.migrating;
  const blocked = migrating || !live || inProc(nrec.proc_status);   // node down or mid convert/re-install → only recovery actions (rotate key, delete) stay enabled (a timed-out/failed tag doesn't block)
  const down = !live && !inProc(nrec.proc_status) && !nrec.work;      // genuinely not reporting (not just mid-convert) → offer one-click Recover in place of rotate-token
  // A failover node is a read-only copy of its primary (docs/FAILOVER-PLAN.md §4.7): what EDITS reads `ro` too — the
  // interface cards and their adopt / restore buttons, Migrate, Transfer. Not the header's Update / Check / Settings or the
  // connection cards: those concern its own box, and "Unavailable while the node is down" would be false here.
  const roWhy = foRoWhy(name), ro = !!roWhy;
  const edBlocked = blocked || ro;
  const edWhy = roWhy || (blocked ? T("Unavailable while the node is down / converting") : "");   // why an edit control is off, "" when on
  // the header's "update node to" button (updateNode: the node's own updater) — the one condition both that button and the
  // "from <ref>" / "own update command" label beside the version read, so the label always names what the button runs
  const nodeUpd = nrec.outdated && !(nrec.local && Store.panelOutdated);
  const dhUpdating = nrec.updating || (nrec.local && (hostUpdating || inProc(Store.hostProc) || inProc(nrec.proc_status)));  // the dh-ver pill already shows "updating…" — so suppress a duplicate "updating" proc-tag next to the title
  const snap = Store.stats[name];
  // turn-proxies present (installed, a pending install, or onboarding) → show the Turn-proxies block;
  // none → hide that block and surface a "Setup turn-proxy" button in the Interfaces header instead.
  const hasTurns = !!((snap && (snap.turn_proxies || []).length) || Object.keys(nrec.turn_pending || {}).length || (nrec.turn_onboarding || []).length);
  const wdttIfaces = (snap && snap.wdtt || []).filter(w => w && w.iface);   // WDTT-owned userspace-WG interfaces → shown (flagged) in the interfaces section too
  const hasWdtt = wdttIfaces.length > 0;   // WDTT forks are self-contained turn-family servers → also shown in the Turn-proxies section
  const csqttIfaces = (snap && snap.csqtt || []).filter(c => c && c.iface);   // csqtt-owned raw-TUN interfaces → shown (flagged) in the interfaces section too, like WDTT
  const hasCsqtt = csqttIfaces.length > 0;   // csqtt: self-contained raw-TUN turn server → also shown in the Turn-proxies section
  // nothing for a turn-proxy to forward to → do not offer to create one (see TurnProxiesBlock)
  const canFrontTurn = userKeys.some(k => (meta[k] || {}).listen_port);
  const here = Store.recon.peers.filter(p => p.targets.some(t => t.node === name));
  const onl = here.filter(p => p.targets.some(t => t.node === name && t.online)).length;
  let nrx = 0, ntx = 0; if (snap) for (const blk of Object.values(snap.interfaces || {})) for (const pp of blk.peers || []) { nrx += pp.rx_speed || 0; ntx += pp.tx_speed || 0; }
  if (snap) for (const w of (snap.wdtt || [])) { nrx += w.rx_speed || 0; ntx += w.tx_speed || 0; }   // include WDTT interface throughput in the node-card total
  if (snap) for (const c of (snap.csqtt || [])) { nrx += c.rx_speed || 0; ntx += c.tx_speed || 0; }   // include csqtt interface throughput too
  let syncTxt = T("no snapshot yet");
  // WHEN THE PANEL LAST HEARD FROM IT, on the panel's clock — the same reading the "reporting"/"stale" tag beside it
  // is derived from, so the two can never contradict each other (model.js lastHeard).
  const _seenAt = lastHeard(nrec, snap);
  if (_seenAt) { const a = Math.floor(panelNowS() - _seenAt); syncTxt = live ? T("{ago} ago", { ago: seen(a) }) : nrec.work ? (workRuns(nrec) ? procLabel(nrec.work) : T("Connecting…")) : T("stale for {ago}", { ago: seen(a) }); }

  return html`<div class="screen">
    <${NodeRail} active=${name}/>
    <div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><b>${dname}</b></div>
    <div class="detail-head">
      <div class="title">${(nrec.outdated || (nrec.local && Store.panelOutdated)) && !nrec.updating ? html`<span class="upd-dot" title=${T("Update available")}><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v4h-4"/></svg></span>` : null}<h1>${dname}</h1>${nrec.kind ? html`<span class=${"tport " + nrec.kind}>${kindLabel(nrec.kind, nrec.runtime)}</span>` : null}${platformPill(nrec)}${nrec.uninstalled ? html`<span class="nstat uninst"><${Ic} i="info"/> ${T("tag|uninstalled")}</span>` : live ? html`<span class="reporting">${T("reporting")}</span>` : nrec.status === "dangling" ? html`<span class="nstat enroll"><${Ic} i="clock"/> ${T("awaiting enroll")}</span>` : nrec.work ? (workRuns(nrec) ? null : html`<span class="nstat stale"><${Ic} i="clock"/> ${T("Connecting…")}</span>`)
        : html`<span class="nstat stale"><${Ic} i="info"/> ${T("stale")}</span>`}${nrec.proc_status && !isUpdateState(nrec.proc_status) && !_CTR_PROC.has(nrec.proc_status) ? procTag(nrec.proc_status, () => dismissNodeProc(nrec.id), procErr(nrec), !live && nrec.status === "dangling") : null}${nrec.superseded_box ? html`<${SupersededTag} n=${nrec} onClick=${() => openNodeRollback(nrec)}/>` : null}${nrec.transfer ? html`<${TransferTag} n=${nrec} onClick=${() => openNodeTransferWatch(nrec)}/>` : null}${nrec.transferred_from ? html`<${ArrivedTag} n=${nrec}/>` : null}${nrec.failover ? html`<${FailoverTag} fo=${nrec.failover} nid=${nrec.id}/>` : null}<${HealthDot} issues=${nrec.issues} i18n=${nrec.issues_i18n}/></div>
      <div class="grow"></div>
      <div class="dh-ver">
        ${nrec.version && !nrec.uninstalled ? html`<span class=${"nm-ver" + (nrec.ahead ? " out" : "")} title=${nrec.ahead ? T("Node is running a newer version than the panel — update the panel to catch up") : ""}>v${nrec.version}</span>` : null}
        ${(() => {   /* what the Update button installs when it is not a release. A hand-update from a branch or tag is
              remembered for good. A master's own node updates with the panel host (the host updater's ref,
              Store.panelUpdateRef) — except when the header offers "update node to" below (the node lags a current
              panel): that button runs the node's own updater, its ref or an operator's own update_cmd */
          if (nrec.uninstalled) return null;
          const viaHost = nrec.local && !nodeUpd;
          const ref = viaHost ? Store.panelUpdateRef : nrec.update_ref;
          if (ref) return html`<span class="nm-ver out" title=${viaHost ? T("Update installs {ref}, not the latest release — this host's updater (/usr/local/bin/swg-update) was installed or last updated from it. Run `sudo bash -c \"SWG_REF=main swg-update\"` once to follow releases again.", { ref }) : T("Update installs {ref}, not the latest release — this node was installed or last updated from it. Run its update once with SWG_REF=main to follow releases again.", { ref })}>${T("from {ref}", { ref })}</span>`;
          if (nrec.update_custom && !viaHost) return html`<span class="nm-ver out" title=${T("Update runs this node's own update command (update_cmd in its agent config, /etc/swg-agent/config.json by default), not the release updater. Remove it there and restart swg-noded to follow releases again.")}>${T("own update command")}</span>`;
          return null;
        })()}
        ${nrec.uninstalled ? null : dhUpdating ? html`<span class="livepill upd-busy">${T("updating…")} <svg class="updspin" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v4h-4"/></svg></span>`
          : (nrec.proc_status && isUpdateState(nrec.proc_status)) ? procTag(nrec.proc_status, () => dismissNodeProc(nrec.id), procErr(nrec))
          : (nrec.local && Store.panelOutdated) ? html`<button class="livepill updpill" disabled=${blocked} onClick=${() => updateHost()} title=${T("Update this master (panel + co-located node) to the latest release")}>${T("update to")} <b>${Store.latestRemote || "?"}</b></button>`
          : nodeUpd ? html`<button class="livepill updpill" disabled=${blocked} onClick=${() => updateNode(nrec)} title=${blocked ? T("Unavailable while the node is down / converting") : T("Update this node")}>${T("update node to")} <b>${nrec.latest || "?"}</b></button>`
          : nrec.repairable ? html`<button class="livepill updpill fixpill" disabled=${blocked} onClick=${() => nrec.local ? updateHost() : updateNode(nrec)} title=${(nrec.kind === "docker" ? T("A container or the datapath isn't running on this node — recreating it should fix it. ")
            // D2: repairable no longer means DOWN. A node with the userspace fallback keeps its interfaces up; only
            // datapath_broken (no module AND no fallback — or a node too old to say) keeps the "can't come up" sentence.
            : nrec.datapath_broken ? T("The AmneziaWG kernel module isn't built or loaded on this node — awg interfaces can't come up. ")
            : T("AmneziaWG on this node is running on the slower fallback datapath — its kernel module isn't loaded, or its interfaces haven't moved back to it yet. ")) + (nrec.local ? T("Re-run the updater to repair.") : T("Update this node to repair."))}><${Ic} i="warn"/> ${T("repair node")}</button>`
          : (nrec.local ? (Store.updFlash && Date.now() < Store.updFlash) : (Store.nodeUpdFlash && Store.nodeUpdFlash.id === nrec.id && Date.now() < Store.nodeUpdFlash.until))
          // a phone keeps the Check cell where it is (the row of four): its icon a green check, its word "Up to date"
          ? (isMobile() ? html`<button class="iconbtn m-uptodate" data-lbl=${T("Up to date")} title=${nrec.local ? T("This master is on the latest version") : T("This node is on the latest version")}
                onClick=${e => checkForUpdate(e, nrec.local ? undefined : nrec.id)}><${Ic} i="check"/></button>`
            : html`<span class="livepill upd-uptodate" title=${nrec.local ? T("This master is on the latest version") : T("This node is on the latest version")}><${Ic} i="check"/> ${T("up to date")}</span>`)
          : html`<button class="iconbtn" disabled=${blocked} data-lbl=${T("Check")} title=${blocked ? T("Unavailable while the node is down / converting") : T("Check status")} onClick=${e => checkForUpdate(e, nrec.local ? undefined : nrec.id)}><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v4h-4"/></svg></button>`}
        <span class="dh-sep"></span>
        <button class="iconbtn" disabled=${blocked} data-lbl=${T("Settings")} title=${blocked ? T("Unavailable while the node is down / converting") : T("Node settings")} onClick=${() => openNodeEdit(nrec)}><${Ic} i="gear"/></button>
        <button class="iconbtn" data-lbl=${T("Logs")} title=${T("This node's live logs")} onClick=${() => openLogs({ nodes: [nrec.id], src: NODE_SOURCES })}><${Ic} i="doc"/></button>
        ${/* T-20: shown for a DOWN node too, and that is the point. It used to hide exactly when it was
              needed — a node locked out by a rotate is by definition not reporting — leaving "Restore or
              migrate" as the only door, which arms a whole rebuild for a box whose only problem is its
              credential. Rotating is also the right verb here: the sheet it opens now carries a one-line
              "only fix the credential" command beside the re-install ones. */ null}
        ${/* A phone: these four doors go into the node's More sheet (MOBILE-PLAN hook 8) — their titles are sentences, too
              long to label an icon with */ ""}
        ${isMobile() ? html`<button class="iconbtn" data-lbl=${T("More")} title=${T("More")} onClick=${() => openModal(html`<${NodeMoreSheet} id=${nrec.id}/>`)}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg></button>` : html`<${Fragment}>
        <button class="iconbtn" title=${down ? T("Rotate token — and get a one-line command that fixes only the credential") : T("Rotate token (re-enroll / re-install)")} onClick=${() => openNodeRotate(nrec)}><${Ic} i="key"/></button>
        ${/* The two doors that MOVE a node, on the card as well as in its settings sheet. Both are about
              this node's whole existence — the same class of act as rotating its token or removing it —
              and having to open Settings first to find them made them read as a sub-setting of something.
              Transfer follows the sheet's own rule: while one is in flight the button WATCHES it rather
              than starting a second. */ null}
        ${nrec.failover ? null : html`<button class="iconbtn" disabled=${blocked} title=${blocked ? T("Unavailable while the node is down / converting") : T("Add a failover node — a second server that keeps a live copy of this one, ready to take its clients")} onClick=${() => openFailoverSetup(nrec)}><${Ic} i="shield"/></button>`}
        ${ro ? null : html`<button class="iconbtn" disabled=${blocked} title=${edWhy || T("Move this node to another server — the panel gives you a command that rebuilds it there from what it holds")} onClick=${() => openNodeMigrate(nrec)}><${Ic} i="server"/></button>`}
        ${ro ? null : html`<button class="iconbtn" disabled=${blocked || !!nrec.failover} title=${edWhy || (nrec.failover ? T("Detach its failover node before a transfer") : T("Hand this node to another panel — the box keeps running exactly as it is and starts syncing there instead"))} onClick=${() => (nrec.transfer ? openNodeTransferWatch(nrec) : openNodeTransfer(nrec))}><${Ic} i="link"/></button>`}
        <button class="iconbtn danger" title=${nrec.removing ? T("Force remove node") : T("Remove node")} onClick=${() => openNodeRemove(nrec)}><${Ic} i="trash"/></button>
        <//>`}
        ${/* §3.1: the door for a node that is NOT reporting — and it says "or migrate" because not
              reporting is not the same as gone for good: the same command rebuilds this node on the same
              box, a damaged one, or a brand-new one. The reporting node's door is "Migrate", in its settings. */
          down && !ro ? html`<button class="iconbtn recover" title=${T("Rebuild this node from what the panel holds — a paste-on-the-server command that brings back its interfaces, keys and turn-proxies, on this box or a new one")} onClick=${() => openNodeRecover(nrec)}><${Ic} i="refresh"/> ${T("Restore or migrate")}</button>` : null}
      </div>
    </div>
    ${roWhy ? html`<div class="notice"><${Ic} i="info"/><span>${roWhy}</span></div>` : null}   ${/* a failover node: its controls are hidden (verify F2 of fo-hide-serving) — this says why, once */""}

    ${workWord(nrec) ? html`<${WorkLine} w=${nrec.work} names=${[dname]} first=${nrec.status === "dangling"}/>`
      : nrec.reboot && !(nrec.local && bootUnsure()) ? html`<${RestartLine} r=${nrec.reboot} name=${dname} local=${nrec.local}/>` : null}

    ${!snap ? html`<div class="node-nodata"><${Ic} i="activity"/><p>${T("This node isn't sending any data right now")}</p></div>
      ${/* a failover node never installed still needs its Detach, which lives on this panel */""}
      ${nrec.failover ? html`<${FailoverPanel} nrec=${nrec}/>` : null}` : html`<div class="noderibbon">
      <div class="nr-tags">
        ${/* a phone counts them by kind, as its node card does; each one is in the sections below */""}
        ${isMobile() ? ifaceSummary(name, turnEnabled() ? nodeTurns(name).length : 0) : html`${nodeIfaces(name).map(x => IfaceTag(name, x))}
        ${turnEnabled() ? nodeTurns(name).map(tp => TurnTag(name, tp)) : null}`}
      </div>
      <span class="grow"></span>
      <div class="nr-sync"><span class="when">${syncTxt}</span>${nrec.health && nrec.health.uptime != null ? html`<span class="when">${T("up {v1}", { v1: dur(nrec.health.uptime) })}</span>` : null}</div>
    </div>

    ${nrec.failover ? html`<${FailoverPanel} nrec=${nrec}/>` : null}
    ${nrec.health ? html`<${NodeHealthPanel} name=${name} nrec=${nrec}/>` : null}

    ${nrec.health_history ? html`<${NodeThroughput} name=${name} nrec=${nrec}/>` : null}

    <${NodeLanPanel} nrec=${nrec}/>

    ${(nrec.mesh_peers || []).length ? html`<${Panel} icon="network" title=${T("Node connections")} tone="pending" count=${(nrec.mesh_peers || []).length}
        actions=${html`<${MeshStat} nodeId=${name} mode="in"/>`}>
      <div class="ifgrid">${[...(nrec.mesh_peers || [])].sort((a, b) => Store.byNode(a.peer, b.peer)).map(mp => {
        const peer = mp.peer;
        const ifn = mp.iface;
        const m = (ifn && meta) ? meta[ifn] : null;   // reported stats for the link's CURRENT iface (absent mid-rebuild)
        const col = Store.nodeColor(peer);
        const reprov = !!mp.reprovisioning || (!!ifn && !m);   // staged create, or iface not reported yet → re-provisioning
        // link health → one glowing dot: green up (recent handshake) · amber connecting (never handshook)
        // · red down (handshook then went stale, or either end is dark). reprov takes over the card.
        // BOTH ends must be reporting, the same rule meshHealth() applies — this dot read only the node whose
        // page you are on, so a live node showed a GREEN link to a peer the nodes list simultaneously called
        // offline. Our own handshake age lags up to 180s behind a peer actually going away, so one end alone
        // cannot assert the link is up: that is the exact bug meshHealth's comment records, fixed there and
        // missed here.
        const lk = reprov ? "reprov" : (nodeStale(name) || nodeStale(peer) || (m && m.handshake_age >= 180)) ? (eitherWork(name, peer) ? "connecting" : "down") : (!m || m.handshake_age == null ? "connecting" : "up");
        const lkTitle = { up: T("Link up"), connecting: T("Connecting…"), down: T("Link down") }[lk];
        const muted = lk === "down" || reprov;
        const carried = reprov ? [] : userKeys.filter(k => meta[k].egress_mode === "forward" && exitPeersNow(name, meta[k].egress_node, meta[k].egress_group).includes(peer));   // user iface NAMES forwarded whole (cascade) out through THIS link
        const smartCarried = reprov ? [] : userKeys.filter(k => meta[k].egress_mode === "smart" && (meta[k].routing || []).some(r => r.action === "exit" && exitPeersNow(name, r.node, r.group).includes(peer)));   // ifaces SMART-routing some destinations out via THIS link
        // What the NODE said about this link's interface. The dot could only ever say "down"; the reason
        // ("Address already in use", a port clash) sat in cmd_errors where only the interface cards showed it,
        // so a broken mesh link read as an unexplained 0/3 on the Nodes list. Same CmdErr the other cards use.
        const _lkErr = ifn ? (nrec.cmd_errors || {})[ifn] : null;
        const canOpen = !reprov && !!ifn && !blocked;   // node unavailable (converting / down / mid-proc) → dim + not editable, matching the interface/turn cards
        return html`<div key=${peer} class=${"ifcard tp" + (canOpen ? " clickable" : "") + (muted ? " down" : "") + (blocked ? " locked" : "")} onClick=${canOpen ? () => openConnectionEdit(name, ifn) : null}>
          <div class="ifcard-top"><span class="iftype turn" style=${"--tfc:" + col}><${Ic} i="server"/></span><span class="ifname">${Store.nodeName(peer)}</span><span class="grow"></span>${smartCarried.length ? html`<span class="egb egb-smart" title=${T("Smart cascade: routes selected destinations out via {node}", { node: Store.nodeName(peer) })}><${Ic} i="cascade"/>${T("smart cascade")}</span>` : carried.length ? html`<span class="egb egb-cascade" title=${T("Cascade: relays {v1} out via {v2}", { v1: plural(carried.length, "interface"), v2: Store.nodeName(peer) })}><${Ic} i="cascade"/>${T("tag|cascade")}</span>` : null}${_lkErr ? html`<${CmdErr} err=${_lkErr}/>` : null}${(!reprov && !blocked && (_lkErr || lk === "down")) ? html`<button class="mi-restore" title=${T("Rebuild this link under a new interface name — for a name, address or port that clashes with something else on that server")}
              onClick=${e => { e.preventDefault(); e.stopPropagation(); openConfirm({
                title: T("Re-provision this node's mesh links?"), confirmLabel: T("Re-provision"), warn: true,
                body: T("{v1} will briefly drop off the mesh (and any cascade/smart traffic routed through it pauses) until every node linked to it pulls the new config and reconnects — usually a few seconds. Other nodes' links to each other are unaffected.", { v1: Store.nodeName(name) }),
                onConfirm: async () => { const r = await api.nodeRemesh({ id: name });
                  toast(r && r.ok ? T("Rebuilding this node's mesh links…") : (srvText(r) || T("Couldn't re-provision the mesh links.")), r && r.ok ? "ok" : "err");
                  if (r && r.ok) await Store.poll(); } }); }}><${Ic} i="refresh"/> ${T("Re-provision")}</button>` : null}${reprov ? html`<span class="tg tg-busy" title=${migrating ? T("This node is being migrated — its mesh links are rebuilt automatically") : T("Rebuilding this node's mesh link — it reconnects in a few seconds")}><${Ic} i="clock"/>${T("tag|re-provisioning")}</span>` : html`<span class=${"lkdot " + lk} title=${lkTitle}></span>`}</div>
          <div class="ifcard-rows">
            <div class="ifrow"><span class="l">${T("col|Endpoint")}</span><span class="r addr">${(m && m.peer_endpoint) || "—"}</span></div>
            <div class="ifrow"><span class="l">${T("Tunnel")}</span><span class="r addr">${(m && m.subnet) || "—"}</span></div>
            <div class="ifrow"><span class="l">${T("Type")}</span><span class="r">${mp.type_set || mp.awg_set ? html`<span class="faint" style="margin-right:6px">${mp.type_set && mp.awg_set
              ? T("type and AWG params set on this link") : mp.type_set ? T("set on this link") : T("AWG params set on this link")}</span>` : null}<span class="tg-proto" style=${"--c:" + meshGenColor(mp.type)}>${meshGenLabel(mp.type)}</span></span></div>
            ${(() => {
              // Leg quality, same measurement the mesh bubble shows, on the card that names the link. Latency
              // always (it is the link's defining fact); loss only when it is enough to matter — a "0.0%" row
              // on every healthy card is a row nobody reads, and then the one that matters reads like the rest.
              const _lk = m && m.link;
              if (!_lk || _lk.rtt_ms == null) return null;
              const _ls = typeof _lk.loss === "number" ? _lk.loss : null;
              // The far end's reading of the SAME leg, for the inbound direction — only the receiving end can
              // see what failed to arrive, so the bubble shows both rather than implying one covers both.
              const _pl = ((meshHealth(name).peers.find(x => x.peer === peer)) || {}).plink || null;
              // One row, not two: latency is the link's defining fact and loss is a qualifier ON it, so the
              // card reads "18ms (0.4% loss)" rather than splitting one measurement across two label rows.
              const _warn = _ls != null && _ls > 0;   // ⚠️ MESH IS THE EXCEPTION: a DC-to-DC leg is not a client link: ANY loss on it is worth seeing, so this one shows from the
              // first lost packet rather than at the 0.05% the client-facing counters use.
              const _val = html`<${Fragment}>${Math.round(_lk.rtt_ms)}${T("unit|ms")}${_warn
                ? html` <span class="dp-num" style=${"color:" + lossColorMesh(_ls)}>${T("(Loss {v1}%)", { v1: _ls })}</span>` : null}<//>`;
              // 0.167% is ONE lost packet in half an hour and reads like a persistent fault; the bubble says
              // which packet count, which direction and when. Card click opens the connection sheet, so the
              // figure has to swallow its own click — Popover preventDefaults it.
              return html`<div class="ifrow"><span class="l">${T("col|Latency")}</span><span class="r addr"
                onClick=${e => { e.preventDefault(); e.stopPropagation(); }}><${LossPop} l=${_lk} pl=${_pl}
                  peerName=${Store.nodeName(peer)} node=${name} iface=${ifn} trigger=${_val}/></span></div>`;
            })()}
            ${carried.length ? html`<div class="ifrow"><span class="l">${T("Carrying")}</span><span class="r"><span class="carry-tags">${carried.map(k => html`<span class=${"tg tg-" + ((meta[k].awg_params && Object.keys(meta[k].awg_params).length) ? "awg" : "wg") + awg3Cls(name, k)} ...${awg3Tip(name, k)}>${k}</span>`)}</span></span></div>` : null}
          </div></div>`;
      })}</div>
    <//>` : null}

    <${Panel} icon="globe" title=${T("User interfaces")} tone="ready" count=${userKeys.length + wdttIfaces.length + Object.keys(nrec.wdtt_cfg || {}).filter(ifn => !wdttIfaces.some(w => w.iface === ifn)).length + csqttIfaces.length + Object.keys(nrec.csqtt_cfg || {}).filter(ifn => !csqttIfaces.some(c => c.iface === ifn)).length}
        actions=${html`<${Fragment}>${(() => { const mr = Object.values(nrec.missing_ifaces || {}).filter(mi => mi && mi.ripe).length; return mr && !ro ? html`<button class="btn btn-mini restore" title=${T("Recreate this node's missing interfaces with their original identities — node-rebuild recovery")} onClick=${() => confirmRestoreAllInterfaces(name)}><${Ic} i="refresh"/> ${mr > 1 ? T("Restore {v1}", { v1: plural(mr, "interface") }) : T("Restore interface")}</button>` : null; })()}${!ro && turnEnabled() && nrec.turn_manage && !hasTurns && !hasWdtt && !hasCsqtt && canFrontTurn ? html`<button class="btn btn-mini" disabled=${blocked || nrec.turn_arch_ok === false} title=${edWhy || (nrec.turn_arch_ok === false ? T("No turn-proxy build for this node's architecture{arch} — only amd64 and arm64 are supported.", { arch: nrec.arch ? " (" + nrec.arch + ")" : "" }) : T("Set up the node's first turn-proxy"))} onClick=${() => openSetupTurn(name)}><${Ic} i="plus"/> ${isMobile() ? T("New proxy") : T("Setup turn-proxy")}</button>` : null}${isMobile() ? html`<button class="btn btn-mini ico" title=${T("These interfaces' live logs")} onClick=${() => openLogs({ nodes: [nrec.id], src: ["iface:*"] })}><${Ic} i="doc"/></button>` : null}<button class="btn btn-mini ico" title=${T("Interface defaults in Settings → Interfaces")} onClick=${() => goSettings("defaults")}><${Ic} i="gear"/></button>${ro ? null : html`<button class="btn btn-mini" disabled=${blocked} title=${edWhy} onClick=${() => openOnboardIface(name)}><${Ic} i="plus"/> ${isMobile() ? T("rowact|New") : T("Create new interface")}</button>`}<//>`}>
      ${(() => {
        // server-side pending (no data yet): the simple "waiting…" chip. creating → wg/awg tag; onboarding → "load".
        const pcard = (ifn, label, type) => html`<div class="ifcard pending" key=${label + ":" + ifn}>
          <div class="ifcard-top"><span class=${"iftype " + (type || "turn")}>${type || T("tag|load")}</span><span class="ifname">${ifn}</span><span class="grow"></span>${(() => {
              // Same as the optimistic card below: a create the node REFUSED never arrives, so this card sat on
              // "creating" beside its own error icon for ever. `label` also arrived as a raw English word.
              const _ce = (nrec.cmd_errors || {})[ifn];
              // T-22: HELD, not creating. The node is refusing to mint a replacement identity because the
              // panel holds the original in the vault — so the card must send the operator to unlock it,
              // not leave them watching a spinner that will never finish.
              const _held = (nrec.awaiting_key || []).includes(ifn);
              if (migrating && !_ce && !_held) return html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|migrating")}
                title=${T("This node is being migrated — it comes back with this interface as it was. Nothing to do until it reports.")}/>`;
              return html`<${CmdErr} err=${_ce}/><${StatusTag}
                cls=${_ce ? "tg tg-warn" : _held ? "tg tg-pending" : "tg-busy"} icon=${_ce ? "warn" : _held ? "shield" : "clock"}
                label=${_ce ? T("tag|failed") : _held ? T("tag|needs the vault") : (label === "creating" ? T("tag|creating") : T("tag|onboarding"))}
                title=${_ce ? T("The node could not set it up — open the error for what to do")
                  : _held ? T("The node is waiting rather than minting a new key: unlock the Encryption Vault and restore this interface, and every existing client config keeps working")
                  : T("Setting it up on the node")}/>`;
            })()}</div>
          <div class="ifcard-rows"><div class="ifrow"><span class="l faint">${(nrec.cmd_errors || {})[ifn]
              ? T("the node refused — open the error above")   /* badge says failed; this line must not still say creating */
              : (nrec.awaiting_key || []).includes(ifn) ? T("waiting for the Encryption Vault — its original key is escrowed")
              : migrating ? T("it comes back with the node — nothing to do")
              : label === "creating" ? T("the node is creating it…") : T("the node is adding it…")}</span>${migrating || ro ? null : html`<button class="btn btn-mini warn" title=${T("Drop this pending request")} onClick=${() => mutate({ key: "ifcancel:" + name + "|" + ifn, call: () => api.ifaceCancel({ node: name, iface: ifn }) })}>${T("Cancel")}</button>`}</div>${migrating ? null : html`<${RowError} k=${"ifcancel:" + name + "|" + ifn}/>`}</div></div>`;
        // client-optimistic create: the FULL card with the values just entered, dimmed + "creating" + × in the
        // header — identical layout to the turn-proxy optimistic card. Shown until the node reports the iface.
        const optIfCard = (ifn, e) => html`<div class="ifcard down" key=${"new:" + ifn}>
          <div class="ifcard-top"><span class=${"iftype " + (e.type || "turn") + (e.gen === "3.1" ? " awg3" : "")} ...${tip3(e.gen === "3.1")}>${e.type || T("tag|load")}</span><span class="ifname">${ifn}</span><span class="grow"></span>${(() => {
              // A create that FAILED left this card reading "creating" for ever: the optimistic card clears only
              // when the node reports the interface, and a failed one never arrives — so the card sat in-progress
              // next to its own error icon. If the node reported an error for this name, say so instead.
              // (The label was also passed raw, so it rendered as English "creating" inside a translated page.)
              const _ce = (nrec.cmd_errors || {})[ifn];
              return html`<${CmdErr} err=${_ce}/><${StatusTag}
                cls=${_ce ? "tg tg-warn" : "tg-busy"} icon=${_ce ? "warn" : "clock"}
                label=${_ce ? T("tag|failed") : (e.type ? T("tag|creating") : T("tag|onboarding"))}
                title=${_ce ? T("The node could not set it up — open the error for what to do") : T("Setting it up on the node")}/>`;
            })()}${ro ? null : html`<button class="xbtn" title=${T("Cancel this request")} onClick=${() => { delete Store.ifaceNew[name + "|" + ifn]; mutate({ key: "ifcancel:" + name + "|" + ifn, call: () => api.ifaceCancel({ node: name, iface: ifn }) }); }}><${Ic} i="x"/></button>`}</div>
          <div class="ifcard-rows">
            ${(e.endpoint || e.port) ? html`<div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${(e.endpoint || "") + (e.port ? ":" + e.port : "") || "—"}</span></div>` : null}
            ${e.subnet ? html`<div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${e.subnet}</span></div>` : null}
            <${RowError} k=${"ifcancel:" + name + "|" + ifn}/></div></div>`;
        // DELETING card — the optimistic card for a teardown in flight. Same chrome as the live card it
        // replaces (so the grid doesn't jump), but inert: no pencil, no drag grip, not a link, and no × —
        // unlike a create, a delete already executing on the node isn't cancellable.
        // Rows come from the marker captured at Delete, NOT from the live maps: a WDTT server leaves snap.wdtt
        // the instant its process dies, so reading them here rendered the card as a green "wg" with empty rows
        // for the rest of the teardown. Live data is only the fallback (e.g. a marker from an older tab).
        const delCard = (ifn, g) => { const _m = (meta && meta[ifn]) || {};
          const _w = wdttIfaces.find(w => w.iface === ifn);
          const _t = g.type || (_w ? "wdtt" : (_m.awg_params && Object.keys(_m.awg_params).length) ? "awg" : "wg");
          const _port = _w ? String(_w.listen || "").split(":").pop() : "";
          return html`<div class=${"ifcard pending down"} key=${"del:" + ifn}>
            <div class="ifcard-top"><span class=${"iftype " + _t + (_t === "awg" && (g.gen3 || awgDict3(_m.awg_params)) ? " awg3" : "")} ...${tip3(_t === "awg" && (g.gen3 || awgDict3(_m.awg_params)))}>${_t === "wdtt" ? "WDTT" : _t}</span><span class="ifname">${ifn}</span><span class="grow"></span><${CmdErr} err=${(nrec.cmd_errors || {})[ifn]}/><${StatusTag} cls="tg-del" icon="clock" label="deleting" title=${T("The node tears it down on its next sync")}/></div>
            <div class="ifcard-rows">
              <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${g.listen || (_w
                ? (_w.fork || "wdtt") + (_port ? ":" + _port : "")
                : (_m.endpoint || ((_m.address || "").split("/")[0] + (_m.listen_port ? ":" + _m.listen_port : "")))) || "—"}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${g.subnet || (_w ? _w.wg_addr : _m.subnet) || "—"}</span></div>
              <div class="ifrow"><span class="l faint">${T("the node is tearing it down…")}</span></div>
            </div></div>`; };
        const _pfx = name + "|";
        // drop a client-optimistic entry only once the node REPORTS the iface (meta), or it's gone stale —
        // keep it through the whole "creating" phase so its details stay on the card AND the next form's
        // suggestions (name / subnet / port) account for it.
        // A WDTT interface is REPORTED via stats.wdtt (it owns its own interface), not the wg/awg `meta` map — so
        // its optimistic "creating" card must dedupe against the live WDTT set too, else it lingers as a ghost.
        const _wLive = new Set([...((Store.stats[name] || {}).wdtt || []), ...((Store.stats[name] || {}).csqtt || [])].filter(w => w && w.iface).map(w => w.iface));   // self-contained (WDTT + csqtt) live ifaces — for optimistic create/delete dedup
        const _reported = i => (meta && meta[i]) || _wLive.has(i);
        for (const k of Object.keys(Store.ifaceNew)) {
          if (!k.startsWith(_pfx)) continue;
          const i = k.slice(_pfx.length);
          if (_reported(i)) { ifaceReady[name + "|" + i] = Date.now() + 5000; delete Store.ifaceNew[k]; }   // just created/onboarded → flash green→blue "ready" for 5s
          else if (Date.now() - (Store.ifaceNew[k].at || 0) > 900000) delete Store.ifaceNew[k];
        }
        const optNames = Object.keys(Store.ifaceNew).filter(k => k.startsWith(_pfx)).map(k => k.slice(_pfx.length));
        // client-optimistic DELETE — ifaceNew inverted: it is set the instant Delete is confirmed and cleared
        // once the node STOPS reporting the interface. Without it the card kept every action live on a doomed
        // interface, and a WDTT one then flickered into an adoption CANDIDATE — the panel drops its record at
        // once while the node still reports the device, and a WDTT iface isn't in `meta`, so `_known` said
        // "not ours, adopt it?" about the very server being torn down.
        // Cleared once OUR instance is gone — the live set plus the panel's own record. Deliberately NOT
        // "until the node stops mentioning the name at all": a name can stay on the node under a DIFFERENT
        // owner, and an unmanaged WDTT server is pinned to wdtt0 (upstream compiles the name in), so that
        // reading left the card on "deleting" for ever after deleting the managed instance beside it. The
        // orphan card this used to suppress is now prevented at the source, on the node (_wdtt_remove drops
        // the cached proc walk it was being resurrected from).
        const _stillOnNode = i => _reported(i) || !!(nrec.wdtt_cfg || {})[i] || !!(nrec.csqtt_cfg || {})[i];
        for (const k of Object.keys(Store.ifaceGone)) {
          if (!k.startsWith(_pfx)) continue;
          const i = k.slice(_pfx.length);
          if (!_stillOnNode(i)) delete Store.ifaceGone[k];                                     // really gone → the card goes with it
          else if (Date.now() - (Store.ifaceGone[k].at || 0) > 900000) delete Store.ifaceGone[k];   // stale sweep, same window as ifaceNew
        }
        const goneNames = Object.keys(Store.ifaceGone).filter(k => k.startsWith(_pfx)).map(k => k.slice(_pfx.length));
        // system mesh-link ifaces (swg_*) are created/torn down by the panel during re-provision — they belong
        // to the Node-connections cards, NEVER the User-interfaces list, so exclude them from every pending lane.
        const pendOn = (nrec.onboarding || []).filter(ifn => !_reported(ifn) && !optNames.includes(ifn) && !isSysName(ifn));
        const cr = nrec.creating || {};   // { iface: "wg" | "awg" } — server-side, deduped against the client cards
        const pendCr = Object.keys(cr).filter(ifn => !_reported(ifn) && !optNames.includes(ifn) && !isSysName(ifn));
        const optCards = optNames.filter(ifn => !_reported(ifn)).map(ifn => optIfCard(ifn, Store.ifaceNew[_pfx + ifn]));
        const pending = pendOn.concat(pendCr, optNames);
        pending.forEach(ifn => { ifaceWasBusy[name + "|" + ifn] = true; });   // any in-flight iface (create / onboard / server) → flash "ready" once it appears in meta
        // a delete in flight suppresses the candidate / missing / ghost grids for that name too (that flicker
        // IS the orphan card) — but after the ready-flash arming above: it is not coming back.
        pending.push(...goneNames);
        const pcards = pendOn.map(ifn => pcard(ifn, "onboarding", null))
          .concat(pendCr.map(ifn => pcard(ifn, "creating", cr[ifn])))
          .concat(optCards);
        // MISSING user interfaces: expected (the panel holds a saved config) but the node no longer reports them
        // — a warning card that recreates the interface with its original identity, recovering every peer on it.
        const mcard = (ifn, mi) => { const mtype = (mi.awg_params && Object.keys(mi.awg_params).length) ? "awg" : "wg";
          const sentence = mi.key_source
            ? goneSentence(T("The node no longer reports interface {iface} (subnet {subnet}). {verdict}, so Restore recreates it cleanly — no client changes.",
                { iface: ifn, subnet: mi.subnet || "?" }), true, T("Its original server key is recoverable"))
            : goneSentence(T("The node no longer reports interface {iface} (subnet {subnet}). {verdict}, so Restore recreates it with a new key — clients re-import.",
                { iface: ifn, subnet: mi.subnet || "?" }), false, T("Its original server key can't be recovered"));
          return html`<a class="ifcard missing" key=${"missing:" + ifn} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)} title=${T("Open the interface (read-only) — devices, saved config, and Restore")}>
            <div class="ifcard-top"><span class=${"iftype " + mtype + (awgDict3(mi.awg_params) ? " awg3" : "")} ...${tip3(awgDict3(mi.awg_params))}>${mtype}</span><span class="ifname">${ifn}</span><span class="grow"></span>
              ${ro ? null : html`<button class="mi-restore" disabled=${blocked || !mi.ripe} title=${mi.ripe ? T("Recreate this interface with its original identity — recovers every device on it") : T("Confirming it's really gone (a couple of minutes) before Restore is offered")} onClick=${e => { e.preventDefault(); e.stopPropagation(); confirmRestoreInterface(name, ifn, mi); }}><${Ic} i="refresh"/> ${T("Restore")}</button>`}
              <${StatusTag} cls="tg-del" icon="warn" label="missing" title=${T("This interface is gone from the node")}/></div>
            <div class="ifcard-rows"><div class="mi-text">${sentence}</div></div></a>`; };
        // GHOST card — a lost interface with NO recoverable key (cold: no saved config; or a keyless missing
        // interface). Restore can't help, so it offers "Recreate" (fresh key + rekey every peer). Semi-
        // transparent until hover (it's a phantom), mirroring the .ifcard.down treatment.
        const gcard = (ifn, g) => { const gp = ghostPeers(name, ifn);
          return html`<a class="ifcard ghost" key=${"ghost:" + ifn} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)} title=${T("Open the interface (read-only) — recreate & rekey")}>
            <div class="ifcard-top"><span class="iftype gh">${T("tag|gone")}</span><span class="ifname">${ifn}</span><span class="grow"></span>
              ${ro ? null : html`<button class="mi-restore ghost" disabled=${blocked || !g.ripe} title=${g.ripe ? T("Recreate this interface with a NEW key and rekey every device on it (clients re-import)") : T("Confirming it's really gone (a couple of minutes) before Recreate is offered")} onClick=${e => { e.preventDefault(); e.stopPropagation(); openRecreateRekey(name, ifn); }}><${Ic} i="refresh"/> ${T("Recreate")}</button>`}
              <${StatusTag} cls="tg-del" icon="warn" label="ghost" title=${T("Gone with no recoverable key — recreate fresh + rekey")}/></div>
            <div class="ifcard-rows"><div class="mi-text">${goneSentence(T("The node no longer reports {iface}, and {verdict} — there's nothing to restore. Recreate it with a new key; {count} get fresh configs to re-import.", { iface: ifn, count: plural(gp.length, "device") }), false, T("its server key can't be recovered"))}</div></div></a>`; };
        // MISSING WDTT server: the panel still wants it (wdtt_cfg) but the node reports nothing for it in
        // snap.wdtt — a rebuilt box, or a node running a build without WDTT support. The whole WDTT UI keys off
        // the snapshot, so without this the server simply VANISHED: no card, no hint that its identity is safely
        // escrowed, no way to restore it. Same orange treatment and inline action as a missing wg/awg interface.
        const wmcard = (ifn, wc) => { const vaulted = !!((nrec.wdtt_vault || {})[ifn]);
          const restoring = (nrec.wdtt_restoring || []).includes(ifn);
          // ⚠️ T-24: mid-migration the node has legitimately stopped reporting this server, and the whole
          // "it VANISHED — Restore or Delete" story is a false alarm with two destructive buttons on it.
          // The server is coming back with the node; say that, and offer nothing to press.
          if (migrating) return html`<div class="ifcard down" key=${"wmig:" + ifn}>
            <div class="ifcard-top"><span class="iftype wdtt">WDTT</span><span class="ifname">${ifn}</span><span class="grow"></span>
              <${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|migrating")}
                title=${T("This node is being migrated — the server comes back with it.")}/></div>
            <div class="ifcard-rows"><div class="ifrow"><span class="l faint">${vaulted
              ? T("its identity is escrowed — it comes back unchanged, no user re-imports")
              : T("it comes back with the node")}</span></div></div></div>`;
          const fork = wc.fork || "amurcanov";
          const dtls = String(wc.listen || "").split(":").pop() || "";
          const ifn0 = ifn;   // T-23: the card names the SERVER, not its fork's product name
          const dl = wc.stopped ? undefined : fetchOf(nrec, ifn);
          if (dl !== undefined) return html`<a class="ifcard down" key=${"wdtt-dl:" + ifn} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)}>
            <div class="ifcard-top"><span class="iftype wdtt">WDTT</span><span class="ifname">${ifn}</span><span class="grow"></span><${FetchTag} f=${dl} fresh=${true} own=${startErr(nrec, ifn)}/></div>
            <div class="ifcard-rows">
              <div class="ifrow"><span class="l">${T("Listen (local)")}</span><span class="r addr">${ifn}${dtls ? ":" + dtls : ""}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${wc.wg_addr || "—"}</span></div>
            </div></a>`;
          // A server the node REFUSED to install (no binary for the fork, bad params) never existed, so the
          // "it vanished / its key is gone / recreate with a new identity" story is wrong AND its only actions
          // are impossible. Show what the node actually said, and offer the one thing that works: remove it.
          const nerr = (nrec.cmd_errors || {})[ifn] || "";
          const never = !!nerr && !vaulted;
          const sentence = never
            ? T("The node refused to install WDTT server {iface}: {err}", { iface: ifn, err: T(nerr) })
            : vaulted
            ? goneSentence(T("The node no longer reports WDTT server {iface} (subnet {subnet}). {verdict}, so Restore brings it back unchanged — no user re-imports.",
                { iface: ifn, subnet: wc.wg_addr || "?" }), true, T("Its identity is escrowed in your Encryption Vault"))
            : goneSentence(T("The node no longer reports WDTT server {iface} (subnet {subnet}). {verdict}, so it can only come back with a new key — every user re-imports.",
                { iface: ifn, subnet: wc.wg_addr || "?" }), false, T("No escrowed identity is stored"));
          return html`<a class=${"ifcard missing" + (never ? " failed" : "")} key=${"wdtt-missing:" + ifn} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)} title=${never ? T("This server was never installed — remove it or fix the cause") : T("Open the WDTT server (read-only) — details and Restore")}>
            <div class="ifcard-top"><span class="iftype wdtt">WDTT</span><span class="ifname">${ifn}</span><span class="grow"></span>
              ${never || (ro && !vaulted) ? null : html`<button class="mi-restore" disabled=${blocked || restoring} title=${vaulted ? T("Bring this WDTT server back with its original identity — no user re-imports") : T("Recreate this WDTT server with a NEW identity — every user re-imports")}
                onClick=${e => { e.preventDefault(); e.stopPropagation(); vaulted ? wdttRestoreIdentity(name, ifn) : wdttRecreateFresh(name, ifn); }}><${Ic} i=${vaulted ? "shield" : "refresh"}/> ${restoring ? T("Restoring…") : vaulted ? T("Restore") : T("Recreate")}</button>`}
              ${ro ? null : html`<button class="mi-restore danger" disabled=${blocked} title=${T("Remove this WDTT server from the panel")}
                onClick=${e => { e.preventDefault(); e.stopPropagation(); openModal(html`<${WdttDeleteSheet} node=${name} iface=${ifn}/>`); }}><${Ic} i="trash"/> ${T("Delete")}</button>`}
              <${StatusTag} cls="tg-del" icon="warn" label=${never ? T("not installed") : "missing"} title=${never ? nerr : T("This WDTT server is gone from the node")}/></div>
            <div class="ifcard-rows"><div class="mi-text">${sentence}</div></div></a>`; };
        // ADOPTING card — a take-over in flight, before the node has started the server. Same chrome as the
        // card it becomes, inert: nothing to start, stop or restore yet.
        const wacard = (ifn, wc) => { const fork = wc.fork || "amurcanov";
          const dtls = String(wc.listen || "").split(":").pop() || "";
          const ifn0 = ifn;   // T-23: the card names the SERVER, not its fork's product name
          return html`<div class="ifcard down" key=${"wdtt-adopting:" + ifn}>
            <div class="ifcard-top"><span class="iftype wdtt">WDTT</span><span class="ifname">${ifn}</span><span class="grow"></span>
              ${fetchOf(nrec, ifn) !== undefined ? html`<${FetchTag} f=${fetchOf(nrec, ifn)} fresh=${true} own=${startErr(nrec, ifn)}/>`
                : html`<${ForkTag} fork=${fork}/><${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("The node takes it over on its next sync")}/>`}</div>
            <div class="ifcard-rows">
              <div class="ifrow"><span class="l">${T("Listen (local)")}</span><span class="r addr">${ifn0}${dtls ? ":" + dtls : ""}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${wc.wg_addr || "—"}</span></div>
              <div class="ifrow"><span class="l faint">${T("taking it over…")}</span></div>
            </div></div>`; };
        // An adoption in flight writes the instance into wdtt_cfg immediately, while the node may still report
        // the ORPHAN it is taking over — that orphan card carries the state, so showing this one too would put
        // two cards on screen for one server. But a DORMANT install has no orphan card: the panel drops it from
        // wdtt_dormant the moment it is claimed, and the node hasn't started the server yet — so skipping it
        // here left NO card at all and the server simply vanished until the take-over finished. Skip only when
        // something else is already showing it; otherwise show the take-over itself.
        const _wAdopting = new Set(nrec.wdtt_adopting || []);
        const _wHasOrphanCard = ifn => (nrec.iface_candidates || []).some(c => c && c.name === ifn);
        // The box is being worked on and does not report this one right now: it keeps a quiet card. "Missing, restore it" is
        // for an interface that is still not there when the work is over (the panel holds its own list back the same way).
        const wkcard = (ifn, k) => html`<div class="ifcard locked" key=${"work:" + ifn}><div class="ifcard-top">${k ? html`<span class=${"iftype " + k}>${k === "wdtt" || k === "csqtt" ? k.toUpperCase() : k}</span>` : null}<span class="ifname">${ifn}</span><span class="grow"></span>${workTag(nrec) || settleTag()}</div></div>`;
        const wkcards = Object.entries(nrec.work_ifaces || {}).filter(([ifn]) => !(meta && meta[ifn]) && !pending.includes(ifn) && !isSysName(ifn)).map(([ifn, k]) => wkcard(ifn, k));
        const wmcards = Object.entries(nrec.wdtt_cfg || {})
          .filter(([ifn]) => !wdttIfaces.some(w => w.iface === ifn) && !pending.includes(ifn)
                             && !(_wAdopting.has(ifn) && _wHasOrphanCard(ifn)))
          .map(([ifn, wc]) => nrec.work ? wkcard(ifn, "wdtt") : _wAdopting.has(ifn) ? wacard(ifn, wc || {}) : wmcard(ifn, wc || {}));
        const mcards = Object.entries(nrec.missing_ifaces || {})
          .filter(([ifn, mi]) => mi.key_source && !(meta && meta[ifn]) && !pending.includes(ifn) && !isSysName(ifn))   // RECOVERABLE only — keyless ones fall to gcard below; a recreate/restore in flight shows the "creating" card instead
          .map(([ifn, mi]) => mcard(ifn, mi));
        // Approach-B adoption candidates: wg/awg interfaces the node found but the panel doesn't manage. Orange
        // "found" cards in the same grid → open to Adopt or Ignore. (wdtt_hint → WDTT, not wg/awg-adoptable yet.)
        const ccard = (cd, ig) => { const wd = !!cd.wdtt_hint; const ip0 = (cd.address || "").split("/")[0];
          // wdtt_adopting is the SERVER's word for a WDTT take-over; Store.ifaceNew is the client's optimistic
          // marker for a wg/awg adopt, set the instant Adopt is submitted. Either means "in flight".
          const adopting = _wAdopting.has(cd.name) || !!Store.ifaceNew[name + "|" + cd.name];
          // Ignore is decided on the DETAIL page but lands here — the operator is bounced to this grid the
          // instant they click, so without this the card would sit unchanged until the next poll quietly
          // removed it, and the click would read as having done nothing.
          const _cop = opTag(name + "|" + cd.name);
          // ALIEN vs ORPHAN is about an OWNER, not about containers: alien = something is running this and
          // taking it over means stopping that something first; orphan = nothing is running it, so there is
          // nobody to stop and the panel can simply adopt it. A running WDTT server owns its interface; a bare
          // unmanaged wg/awg interface is kernel state with no daemon behind it. `wctr` only NAMES the owner
          // when it happens to be a container — it is not what decides the word.
          const wctr = (cd.wdtt || {}).container || "";
          const alien = !!cd.wdtt;                    // a server process owns this interface
          // `edBlocked` = the node is converting / re-installing / down, or a failover node's read-only copy. Every managed card dims and disables for
          // it; the candidate cards were the exception, still offering an Adopt that the node cannot act on.
          return html`<a class=${"ifcard candidate" + (ig ? " ignored" : "") + ((adopting || edBlocked || _cop) ? " down" : "") + (edBlocked ? " locked" : "")} key=${(ig ? "ign:" : "cand:") + cd.name}
            onClick=${edBlocked ? (e => e.preventDefault()) : null} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(cd.name)} title=${ro ? T("A failover node runs only {v1}'s interfaces: remove this one on the server", { v1: Store.nodeName(nrec.failover_of) }) : ig ? T("Ignored — the panel isn't managing it. Open to Un-ignore or Adopt.") : T("Found on the node — not managed by the panel. Open to Adopt or Ignore.")}>
            <div class="ifcard-top"><span class=${"iftype " + (wd ? "wdtt" : (cd.type_hint === "awg" ? "awg" : "orph"))}
                title=${wd ? T("A WDTT server is running on it") : cd.type_why ? T("Looks like {v1} — {v2}", { v1: String(cd.type_hint || "wg").toUpperCase(), v2: cd.type_why }) : T("Type not established — you choose it when adopting")}>${wd ? "wdtt" : cd.type_hint === "awg" ? "awg?" : "wg?"}</span><span class="ifname">${cd.name}</span>
              <span class="grow"></span>
              ${(ig || adopting || edBlocked || _cop) ? null : html`<button class="mi-restore" title=${T("Adopt this interface — choose its type, keys and devices are kept")}
                onClick=${e => { e.preventDefault(); e.stopPropagation(); openModal(html`<${AdoptIfaceSheet} node=${name} iface=${cd.name} cand=${cd} nrec=${nrec}/>`); }}><${Ic} i="plus"/> ${alien ? T("Take over") : T("Adopt")}</button>`}
              ${_cop
                ? _cop
                : adopting && wd && fetchOf(nrec, cd.name) !== undefined
                ? html`<${FetchTag} f=${fetchOf(nrec, cd.name)} fresh=${true} own=${startErr(nrec, cd.name)}/>`
                : adopting
                ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("Taking it over — the node applies this on its next sync")}/>`
                : html`<span class=${"tg " + ((ig || alien) ? "tg-ign" : "tg-cand")} title=${ig ? T("Ignored candidate — Settings-style dismissed; open to Un-ignore") : alien ? (wctr ? T("Another program owns this interface — it runs in its own container") : T("Another program is running this server — taking it over stops it first")) : T("Found on the node — the panel doesn't manage it. Adopt to manage, or Ignore.")}><${Ic} i="warn"/>${ig ? T("tag|ignored") : alien ? T("tag|alien") : T("tag|orphan")}</span>`}</div>
            <div class="ifcard-rows">
              ${/* An ALIEN's path is INSIDE its container: it does not exist on the node, so printing it as "Found at"
                    points the operator at a directory they cannot open. The container name is the thing they can
                    act on — show that instead, never both. */
                wctr
                ? html`<div class="ifrow"><span class="l">${T("Container")}</span><span class="r addr">${wctr}</span></div>`
                : html`<div class="ifrow"><span class="l">${T("Found at")}</span><span class="r addr">${(cd.conf ? cd.conf.replace(/\/[^/]*$/, "") : ((cd.wdtt || {}).config_dir || "")) || html`<span class="faint">—</span>`}</span></div>`}
              <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${listenAddr(nrec.endpoint_host, candDialPort(cd))}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${cd.address || "—"}</span></div>
              ${/* A WDTT server's accounts are NOT its device peers: the fork programs a kernel peer at CONNECT
                    time and drops it when a password expires, so a server with five users can show one peer —
                    and the detail page, which lists the accounts, then contradicts this card. Count what the
                    operator is deciding about (and what that page shows). Every other candidate keeps the
                    device count, which is the right number for them. */ ""}
              ${(() => { const _wu = ((cd.wdtt || {}).users || []).length, _n = cd.wdtt ? _wu : cd.peers;
                 return html`<div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${_n
                   ? html`<b>${_n}</b>` : html`<span class="faint">${T("None")}</span>`}</span></div>`; })()}
            </div></a>`; };
        // A name the panel already has for THIS node is not an orphan — it is one of ours the node stopped
        // reporting, which is the missing/ghost card right above. Showing both said "we manage it, it's gone"
        // and "we don't manage it, adopt it?" about the same interface, in the same grid.
        // …but NOT while it is being taken over: adopting writes the instance into wdtt_cfg immediately, so
        // treating that as "known" hid the orphan card at the very moment it is meant to show "adopting" — and
        // wmcards skips it too, leaving the interface with no card at all until the node finished.
        const _known = ifn => !_wAdopting.has(ifn) && !!((meta && meta[ifn]) || (nrec.missing_ifaces || {})[ifn] || (nrec.ghost_ifaces || {})[ifn] || (nrec.wdtt_cfg || {})[ifn]);
        // DORMANT WDTT: an install on disk with nothing running. It owns its TUN, so while stopped there is no
        // interface, no socket and no process — it can't be an interface candidate, and staying silent about it
        // is how a real server goes unnoticed. Adoption STARTS it: we have the binary, its identity and its
        // password store, so "go start it yourself" would be pointless advice from the one thing that can.
        const _claimed = new Set(nrec.wdtt_claimed_dirs || []);
        const dcard = d => { const taking = _claimed.has(d.config_dir);   // an instance already points at this dir
          return html`<div class=${"ifcard candidate" + ((taking || edBlocked) ? " down" : " clickable") + (edBlocked ? " locked" : "")} key=${"dormant:" + d.config_dir}
            title=${taking ? T("Being taken over — the node applies this on its next sync") : T("Adopt this WDTT server — its key and passwords are kept")}
            onClick=${() => { if (!taking && !edBlocked) go("#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(d.config_dir || "")); }}>
          <div class="ifcard-top"><span class="iftype wdtt">wdtt</span><span class="ifname">${(d.config_dir || "").split("/").filter(Boolean).pop() || "wdtt"}</span><span class="grow"></span>
            ${(taking || edBlocked) ? null : html`<button class="mi-restore" title=${T("Adopt this WDTT server — its key and passwords are kept")}
              onClick=${e => { e.preventDefault(); e.stopPropagation(); openModal(html`<${AdoptDormantWdttSheet} node=${name} d=${d} nrec=${nrec}/>`); }}><${Ic} i="plus"/> ${T("Adopt")}</button>`}
            ${taking
              ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("Taking it over — the node applies this on its next sync")}/>`
              : html`<span class="tg tg-cand" title=${T("On the node, not managed by the panel")}><${Ic} i="warn"/>${T("tag|orphan")}</span>`}</div>
          <div class="ifcard-rows">
            <div class="ifrow"><span class="l">${T("Found at")}</span><span class="r addr">${d.config_dir}</span></div>
            <div class="ifrow"><span class="l">${T("Fork")}</span><span class="r">${d.fork ? forkLabel(d.fork) : html`<span class="faint">${T("value|unknown")}</span>`}</span></div>
            <div class="ifrow"><span class="l">${T("Ports")}</span><span class="r addr">${d.listen_port
              ? html`${d.listen_port}${d.wg_port ? " · " + d.wg_port : ""}`
              : html`<span class="faint">${T("set on adopt")}</span>`}</span></div>
            <div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${(d.users || []).length
              ? html`<b>${(d.users || []).length}</b>`
              : html`<span class="faint">${T("None")}</span>`}</span></div>
          </div></div>`; };
        const dcards = (nrec.wdtt_dormant || []).map(dcard);
        // FOREIGN csqtt: a csqtt server running on the box that this panel doesn't manage. It owns its own raw
        // TUN and is a distinct kind, so it never appears among the wg/awg interface candidates — without a card
        // of its own the operator sees nothing where a real server, with real users, is running.
        const _cAdopting = new Set(nrec.csqtt_adopting || []);
        const cqcard = c => { const taking = _cAdopting.has(c.iface);
          return html`<div class=${"ifcard candidate" + ((taking || edBlocked) ? " down" : "") + (edBlocked ? " locked" : "")} key=${"csqcand:" + c.iface}>
          <div class="ifcard-top"><span class="iftype csqtt">CSQTT</span><span class="ifname">${c.iface}</span><span class="grow"></span>
            ${(taking || edBlocked) ? null : html`<button class="mi-restore" title=${T("Adopt this csqtt server — its devices are kept and imported")}
              onClick=${e => { e.preventDefault(); e.stopPropagation(); openModal(html`<${AdoptCsqttSheet} node=${name} c=${c}/>`); }}><${Ic} i="plus"/> ${T("Take over")}</button>`}
            ${taking && fetchOf(nrec, c.iface) !== undefined ? html`<${FetchTag} f=${fetchOf(nrec, c.iface)} fresh=${true} own=${startErr(nrec, c.iface)}/>`
              : taking
              ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("Taking it over — the node applies this on its next sync")}/>`
              : html`<span class=${"tg " + "tg-ign"} title=${c.container ? T("Another program owns this interface — it runs in its own container") : T("Another program is running this server — taking it over stops it first")}><${Ic} i="warn"/>${T("tag|alien")}</span>`}</div>
          <div class="ifcard-rows">
            ${c.container                        /* container-internal path — see the note on the iface card */
              ? html`<div class="ifrow"><span class="l">${T("Container")}</span><span class="r addr">${c.container}</span></div>`
              : html`<div class="ifrow"><span class="l">${T("Found at")}</span><span class="r addr">${c.config_dir}</span></div>`}
            <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${c.listen || "—"}</span></div>
            <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${c.tun_addr || "—"}</span></div>
            ${c.line != null                  /* which csqtt line runs (2.1 / 2.5) — both can sit side by side on one box; the label inside our 2.5.1 says 2.5.0 */
              ? html`<div class="ifrow"><span class="l">${T("Version")}</span><span class="r">${c.line || html`<span class="faint">${T("value|unknown")}</span>`}</span></div>` : null}
            <div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${(c.users || []).length
              ? html`<b>${(c.users || []).length}</b>` : html`<span class="faint">${T("None")}</span>`}</span></div>
          </div></div>`; };
        const cqcards = (nrec.csqtt_candidates || []).map(cqcard);
        const ccards = (nrec.iface_candidates || []).filter(cd => cd && cd.name && !_known(cd.name) && !pending.includes(cd.name) && !isSysName(cd.name)).map(cd => ccard(cd, false));
        const _gset = {};   // dedupe cold (ghost_ifaces) + keyless-missing into one gcard per iface; a recreate in flight (pending) drops the ghost card in favour of its "creating" card
        for (const ifn of Object.keys(nrec.ghost_ifaces || {})) if (!(meta && meta[ifn]) && !pending.includes(ifn) && !isSysName(ifn)) _gset[ifn] = 1;
        for (const [ifn, mi] of Object.entries(nrec.missing_ifaces || {})) if (!mi.key_source && !(meta && meta[ifn]) && !pending.includes(ifn) && !isSysName(ifn)) _gset[ifn] = 1;
        // Interfaces running inside ANOTHER container's network namespace — AmneziaWG's server is the case: its
        // container has its own netns and brings the interface up from a conf on a filesystem we cannot reach, so
        // every scan we have finds nothing and this grid was simply empty. Somebody looking at a working AmneziaWG
        // server reads that as the panel being broken. Say what is there instead.
        // Same chrome as a candidate so it belongs to this grid, minus every affordance that does not apply: no
        // link, because there is no detail page for something we do not manage, and no Adopt, because it cannot be
        // adopted in place — their container brings the interface back up from its own conf on every restart, so
        // peers added here would vanish. Migration is the honest next step, and this is what it will hang off.
        // A pending take-over names ONE interface. Gating every card on it meant a request that never landed
        // (node offline — the panel's sweep only runs on that node's own sync) hid every take-over button on the
        // box with no way back. Each card now answers only for itself, and a pending one can be withdrawn.
        // A take-over's outcome belongs to ONE interface, not to the node — so it lands on the card. On success
        // the interface has just appeared among a dozen others: flash it once so the eye finds it, and let the
        // usual green "ready" tag say what happened. Armed once per outcome (keyed by its timestamp).
        const _adAt = nrec.proc_at || (nrec.proc_status ? String(nrec.proc_status) : "");
        if (nrec.proc_status === "adopted-container" && !adoptSeen.has(name + "|" + _adAt)) {
          adoptSeen.add(name + "|" + _adAt);
          const _got = ((nrec.proc_err_vars || {}).i || "").trim();
          if (_got) { ifaceReady[name + "|" + _got] = Date.now() + 5000; ifaceFlash[name + "|" + _got] = Date.now() + 2400; }
        }
        const _adFail = nrec.proc_status === "adopt-container-failed" ? (nrec.proc_err_vars || {}) : null;
        const _adc = nrec.adopt_container && typeof nrec.adopt_container === "object" ? nrec.adopt_container : null;
        const _clash = x => _known(x.name);
        const _ck = x => name + "|" + x.container + ":" + x.name;
        const _pend = x => {
          const srv = !!_adc && _adc.container === x.container && (!_adc.iface || _adc.iface === x.name);
          const opt = Store.ctrAdopt[_ck(x)];
          if (opt && (srv || Date.now() - (opt.at || 0) > 900000)) delete Store.ctrAdopt[_ck(x)];
          return srv || !!Store.ctrAdopt[_ck(x)];
        };
        const xcards = (nrec.container_ifaces || []).filter(x => x && x.name && x.container).map(x =>
          html`<a class=${"ifcard candidate" + (_pend(x) ? " down" : "") + (edBlocked ? " locked" : "")} key=${"ctr:" + x.container + ":" + x.name}
              href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent("ctr:" + x.container + ":" + x.name)}>
            <div class="ifcard-top"><span class=${"iftype " + (x.proto === "awg" ? "awg" : "wg")}
                title=${T("Running inside container {v1} — swgPanel cannot manage it there", { v1: x.container })}>${x.proto === "awg" ? "awg" : "wg"}</span>
              <span class="ifname">${x.name}</span><span class="grow"></span>
              ${(edBlocked || _pend(x) || (_adFail && _adFail.c === x.container)) ? null : _clash(x) ? html`<${StatusTag} cls="tg-warn tg-click" icon="warn" label=${T("name taken")}
        msg=${T("This node already runs an interface called {v1}, so the take-over cannot recreate this one under that name — it would collide. Free the name first: open {v1} and delete it if you don't need it, or move its devices to another interface. Nothing has been changed here.", { v1: x.name })}
        title=${T("Why this can't be taken over")}/>` : html`<button class="mi-restore" title=${T("Take this interface over: stop that container and run the same server here, keeping its key, port and devices")}
                onClick=${e => { e.preventDefault(); e.stopPropagation(); openConfirm({
                  title: T("Take over {v1}", { v1: x.name }), confirmLabel: T("Take it over"), warn: true,
                  body: T("swgPanel will STOP the container {v1} and run {v2} here instead — same key, same port, same obfuscation, so the configs already on your users' devices keep working, and its devices are imported. That container is only stopped, never deleted: if anything goes wrong the node starts it again, and you can start it yourself to go back. It will not come back on its own afterwards. Give it up to a minute: the container gets a grace period to shut down cleanly, and its runtime takes a moment to clear it away.", { v1: x.container, v2: x.name }),
                  onConfirm: async () => {
                    Store.ctrAdopt[_ck(x)] = { at: Date.now() }; Store.apply();   // show it NOW, not on the next poll
                    const r = await api.containerAdopt({ node: name, container: x.container, iface: x.name });
                    if (!(r && r.ok)) { delete Store.ctrAdopt[_ck(x)]; Store.apply(); }
                    toast(r && r.ok ? T("Taking it over — the node does this on its next sync.") : (srvText(r) || T("Couldn't start the take-over.")), r && r.ok ? "ok" : "err"); } }); }}><${Ic} i="plus"/> ${T("Take over")}</button>`}
              ${_adFail && _adFail.c === x.container
                ? html`<span class="tg tg-warn tg-click" title=${T("Why this can't be taken over")}
                    onClick=${e => { e.preventDefault(); e.stopPropagation();
                      openConfirm({ title: T("container take-over failed"), log: procErr(nrec) || "", confirmLabel: T("Close") }); }}><${Ic} i="warn"/>${T("tag|failed")}<button class="xbtn" title=${T("Dismiss")}
                      onClick=${e => { e.preventDefault(); e.stopPropagation(); dismissNodeProc(nrec.id); }}><${Ic} i="x"/></button></span>`
                : _pend(x)
                ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|taking over")} title=${T("The node does this on its next sync")}/>`
                : html`<span class="tg tg-ign" title=${T("Another program owns this interface: it runs in its own container, from its own config. swgPanel can see it, but a change made here would be undone the next time that container restarts.")}><${Ic} i="warn"/>${T("tag|alien")}</span>`}</div>
            <div class="ifcard-rows">
              <div class="ifrow"><span class="l">${T("Container")}</span><span class="r addr">${x.container}</span></div>
              <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${listenAddr(x.host_port ? nrec.endpoint_host : "", x.host_port || x.listen_port)}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${x.address || "—"}</span></div>
              <div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${x.peers
                ? html`<b>${x.peers}</b>` : html`<span class="faint">${T("None")}</span>`}</span></div>
            </div></a>`);
        const gcards = Object.keys(_gset).map(ifn => [ifn, ghostIface(name, ifn)]).filter(([, g]) => g).map(([ifn, g]) => gcard(ifn, g));
        // WDTT-owned interfaces: a self-contained WDTT fork brings up its OWN userspace-WireGuard interface. Show it
        // here (flagged) so the operator sees the datapath, but it's READ-ONLY for peer/key management — WDTT owns
        // its keys + peers, so it's managed from the Turn-proxies card (click opens that). Routing/blocking applies.
        // WDTT interface card — SAME chrome/behavior as the normal interface card (hover, edit-flash, dimming,
        // status, click→detail), rows identical EXCEPT Listen shows the fork:port instead of the interface IP.
        // The pencil opens the WDTT edit modal (endpoint/fork/ports + routing/filters/egress), like a normal iface.
        const wcard = w => {
          const active = w.active === "active"; const awaiting = !!w.await_restore;
          const restoring = (nrec.wdtt_restoring || []).includes(w.iface);
          const wcfg = (nrec.wdtt_cfg || {})[w.iface] || {};   // desired egress/routing/filters (for the Traffic badge)
          const dtls = String(w.listen || "").split(":").pop() || "";
          const ifn0 = w.iface;   // T-23: name the server, not the fork's product
          const ps = here.filter(p => p.targets.some(t => t.node === name && t.iface === w.iface));
          const onlc = ps.filter(p => p.targets.some(t => t.node === name && t.iface === w.iface && t.online)).length;
          const _wop = Store.ifaceOp[name + "|" + w.iface];   // optimistic save lifecycle (applying/applied/failed), like a normal card
          const _wopTag = opTag(name + "|" + w.iface);
          const wwork = workTag(nrec);   // its box is being worked on — same as the wg/awg + turn cards
          const idim = awaiting || restoring || (!active && !nrec.work) || (_wop && _wop.phase === "busy");   // needs attention / in flight → dim
          const href = "#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(w.iface);
          const it = ifReorder.item(w.iface);
          const badge = html`<span class="iftype wdtt">WDTT</span><span class="ifname">${w.iface}</span>`;
          const wdl = wcfg.stopped || wwork ? undefined : fetchOf(nrec, w.iface);   // its tag and the fork's do not fit one line beside the name: the fork stays below, in Turn proxies
          return html`<a key=${"wdtt-if:" + w.iface} class=${"ifcard" + (idim ? " down" : "") + (edBlocked || wwork ? " locked" : "") + it.cls} href=${href} draggable=${false} data-rid=${it.rid}>
            <div class="ifcard-top">${ro ? null : html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.preventDefault()} ...${ifReorder.grip(w.iface)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>`}${(edBlocked || (_wop && _wop.phase === "busy")) ? badge
              : html`<button class="ifc-edit" title=${T("Edit WDTT server · {v1}", { v1: w.iface })} onClick=${e => { e.preventDefault(); e.stopPropagation(); openEditWdtt(name, w.iface); }}>${badge}<span class="ifc-pic"><${Ic} i="pencil"/></span></button>`}<span class="grow"></span>${wdl === undefined ? html`<${ServerForkTag} kind="wdtt" node=${name} iface=${w.iface}/>` : null}${wwork
                ? wwork
                : _wopTag
                ? _wopTag
                : awaiting
                ? html`<${StatusTag} cls="tg-busy del" icon="shield" label=${T("Restore")} title=${T("Server wiped — its identity is escrowed; open to Restore or Recreate fresh")}/>`
                : restoring ? html`<span class="tg tg-busy"><${Ic} i="clock"/>${T("tag|restoring")}</span>`
                /* T-14, the turn-family half — and it sits ABOVE `active`, which is where the first cut
                   put it wrongly. Being unrecorded has nothing to do with running: `svo-im` runs an ACTIVE
                   wdtt1 and csqtt1 with a user each and no record, and below `active` they got no tag at
                   all. Below it the label only appeared on `nixos`'s INACTIVE pair, where it replaced a
                   "starting" that would never end — true, but the smaller half of the same fact. */
                : !(nrec.wdtt_cfg || {})[w.iface] ? html`<span class="tg tg-pending" title=${T("This panel holds no record of this {v1} server, though the node still has it — so nothing starts it, its devices aren't in the roster, and a rebuild can't bring it back. Open it and Reclaim it to take it back, devices and all.", { v1: "WDTT" })}><${Ic} i="info"/>${T("tag|unclaimed")}</span>`
                : wdl !== undefined ? html`<${FetchTag} f=${wdl} fresh=${!active} own=${startErr(nrec, w.iface)}/>`
                : active ? null
                : wcfg.stopped ? html`<span class="tg-off" title=${T("Stopped by you — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>`
                : startErr(nrec, w.iface) ? html`<${StatusTag} cls="tg-busy del" icon="warn" label=${T("tag|failed")} msg=${startErr(nrec, w.iface)} title=${T("Command failed on the node")}/>`
                : html`<span class="tg tg-busy"><${Ic} i="clock"/>${T("tag|starting")}</span>`}</div>
            <div class="ifcard-rows">
              <div class="ifrow"><span class="l">${T("Listen (local)")}</span><span class="r addr">${ifn0}${dtls ? ":" + dtls : ""}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${w.wg_addr || "—"}</span></div>
              <div class="ifrow"><span class="l">${T("Traffic")}</span><span class="r">${wcfg.egress_mode === "forward" && exitGroup(wcfg.egress_group) ? groupBadge(name, wcfg.egress_group) : wcfg.egress_mode === "forward" && wcfg.egress_node
                ? html`<span class="egb egb-fwd" style=${"color:" + Store.nodeColor(wcfg.egress_node)} title=${T("Exits via {v1}", { v1: Store.nodeName(wcfg.egress_node) + (wcfg.egress_ip ? " (" + wcfg.egress_ip + ")" : "") })}><${Ic} i="server"/>→ ${Store.nodeName(wcfg.egress_node)}</span>`
                : wcfg.egress_mode === "smart"
                ? html`<span class="egb egb-smart" title=${T("{v1} destination rule(s)", { v1: (wcfg.routing || []).filter(r => r.action === "exit" || r.action === "dev").length })}><${Ic} i="cascade"/>${T("tag|smart")}</span>`
                : html`<span class="egb egb-direct" title=${T("Exits directly from this node")}><${Ic} i="globe"/>${T("tag|direct")}</span>`}</span></div>
              <div class="ifrow"><span class="l">${T("Devices reachable by")}</span><span class="r">${reachChip(name, w.iface, wcfg.reach)}</span></div>
              <div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${ps.length
                ? html`<${OnlinePeersTag} nodeId=${name} iface=${w.iface} orphans=${0} orphHref=${href}
                    trigger=${() => html`<b class=${"oncount" + (onlc ? " on" : "")}>${onlc}</b><span class="faint">/${ps.length}</span>`}/>`
                : foCountTag(name, w.iface, "row") || html`<span class="faint">${T("None")}</span>`}</span></div>
            </div></a>`; };
        // csqtt in the node store (csqtt_cfg) but NOT yet reported in snap.csqtt — a just-created instance the node
        // hasn't brought up yet, or a wiped one it will re-establish (csqtt self-heals from panel state, no vault).
        // Shows a syncing card so it doesn't vanish in that window. Same orange treatment as a WDTT missing card.
        const cmcard = (ifn, cc) => (migrating ? html`<div class="ifcard down" key=${"cmig:" + ifn}>
            <div class="ifcard-top"><span class="iftype csqtt">CSQTT</span><span class="ifname">${ifn}</span><span class="grow"></span>
              <${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|migrating")}
                title=${T("This node is being migrated — the server comes back with it.")}/></div>
            <div class="ifcard-rows"><div class="ifrow"><span class="l faint">${T("it comes back with the node")}</span></div></div>
          </div>` : html`<a class="ifcard down" key=${"csqtt-cfg:" + ifn} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)} title=${T("Open the csqtt server — details and settings")}>
          <div class="ifcard-top"><span class="iftype csqtt">CSQTT</span><span class="ifname">${(cc.title || "").trim() || ifn}</span><span class="grow"></span>
            ${_cAdopting.has(ifn) && fetchOf(nrec, ifn) === undefined ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("The node applies the take-over on its next sync")}/>`
              : cc.stopped ? html`<span class="tg-off" title=${T("Stopped by you — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>`
              : fetchOf(nrec, ifn) !== undefined ? html`<${FetchTag} f=${fetchOf(nrec, ifn)} fresh=${true} own=${startErr(nrec, ifn)}/>`
              : html`<${StatusTag} cls="tg tg-pending" icon="clock" label="starting" title=${T("The node brings it up on its next sync")}/>`}</div>
          <div class="ifcard-rows">
            <div class="ifrow"><span class="l">${T("Listen (local)")}</span><span class="r addr">${ifn + (portOf(cc.listen) ? ":" + portOf(cc.listen) : "")}</span></div>
            <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${cc.tun_addr || "—"}</span></div>
            <div class="ifrow"><span class="l faint">${T("waiting for the node to bring it up…")}</span></div>
          </div></a>`);
        // A take-over in flight is already on screen as the foreign server's own card ("adopting") while the node still
        // reports it — as the WDTT grid does, skip this one then, so one server is not shown twice, once as "starting"
        const cmcards = Object.entries(nrec.csqtt_cfg || {})
          .filter(([ifn]) => !csqttIfaces.some(c => c.iface === ifn) && !pending.includes(ifn)
                             && !(_cAdopting.has(ifn) && (nrec.csqtt_candidates || []).some(c => c && c.iface === ifn)))
          .map(([ifn, cc]) => nrec.work ? wkcard(ifn, "csqtt") : cmcard(ifn, cc || {}));
        // csqtt-owned interface card — same chrome as the WDTT card (self-contained kind), but raw-TUN: Listen shows
        // the host:port, Subnet shows the tun_addr, no fork tag, and the pencil opens the csqtt edit modal.
        const csqCard = c => {
          const active = c.active === "active";
          const ccfg = (nrec.csqtt_cfg || {})[c.iface] || {};
          const ps = here.filter(p => p.targets.some(t => t.node === name && t.iface === c.iface));
          const onlc = ps.filter(p => p.targets.some(t => t.node === name && t.iface === c.iface && t.online)).length;
          const _cop = Store.ifaceOp[name + "|" + c.iface];
          const _copTag = opTag(name + "|" + c.iface);
          const cwork = workTag(nrec);
          const idim = (!active && !nrec.work) || (_cop && _cop.phase === "busy");
          const href = "#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(c.iface);
          const it = ifReorder.item(c.iface);
          const badge = html`<span class="iftype csqtt">CSQTT</span><span class="ifname">${c.iface}</span>`;
          const cdl = ccfg.stopped || cwork ? undefined : fetchOf(nrec, c.iface);
          return html`<a key=${"csqtt-if:" + c.iface} class=${"ifcard" + (idim ? " down" : "") + (edBlocked || cwork ? " locked" : "") + it.cls} href=${href} draggable=${false} data-rid=${it.rid}>
            <div class="ifcard-top">${ro ? null : html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.preventDefault()} ...${ifReorder.grip(c.iface)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>`}${(edBlocked || (_cop && _cop.phase === "busy")) ? badge
              : html`<button class="ifc-edit" title=${T("Edit csqtt server · {v1}", { v1: c.iface })} onClick=${e => { e.preventDefault(); e.stopPropagation(); openEditCsqtt(name, c.iface); }}>${badge}<span class="ifc-pic"><${Ic} i="pencil"/></span></button>`}<span class="grow"></span>${cdl === undefined ? html`<${ServerForkTag} kind="csqtt" node=${name} iface=${c.iface}/>` : null}${cwork
                ? cwork
                : _copTag ? _copTag
                : !(nrec.csqtt_cfg || {})[c.iface] ? html`<span class="tg tg-pending" title=${T("This panel holds no record of this {v1} server, though the node still has it — so nothing starts it, its devices aren't in the roster, and a rebuild can't bring it back. Open it and Reclaim it to take it back, devices and all.", { v1: "csqtt" })}><${Ic} i="info"/>${T("tag|unclaimed")}</span>`
                : cdl !== undefined ? html`<${FetchTag} f=${cdl} fresh=${!active} own=${startErr(nrec, c.iface)}/>`
                : active ? null
                : ccfg.stopped ? html`<span class="tg-off" title=${T("Stopped by you — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>`
                : startErr(nrec, c.iface) ? html`<${StatusTag} cls="tg-busy del" icon="warn" label=${T("tag|failed")} msg=${startErr(nrec, c.iface)} title=${T("Command failed on the node")}/>`
                : html`<span class="tg tg-busy"><${Ic} i="clock"/>${T("tag|starting")}</span>`}</div>
            <div class="ifcard-rows">
              <div class="ifrow"><span class="l">${T("Listen (local)")}</span><span class="r addr">${c.iface + (portOf(c.listen) ? ":" + portOf(c.listen) : "")}</span></div>
              <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${c.tun_addr || "—"}</span></div>
              <div class="ifrow"><span class="l">${T("Traffic")}</span><span class="r">${ccfg.egress_mode === "forward" && exitGroup(ccfg.egress_group) ? groupBadge(name, ccfg.egress_group) : ccfg.egress_mode === "forward" && ccfg.egress_node
                ? html`<span class="egb egb-fwd" style=${"color:" + Store.nodeColor(ccfg.egress_node)} title=${T("Exits via {v1}", { v1: Store.nodeName(ccfg.egress_node) + (ccfg.egress_ip ? " (" + ccfg.egress_ip + ")" : "") })}><${Ic} i="server"/>→ ${Store.nodeName(ccfg.egress_node)}</span>`
                : ccfg.egress_mode === "smart"
                ? html`<span class="egb egb-smart" title=${T("{v1} destination rule(s)", { v1: (ccfg.routing || []).filter(r => r.action === "exit" || r.action === "dev").length })}><${Ic} i="cascade"/>${T("tag|smart")}</span>`
                : html`<span class="egb egb-direct" title=${T("Exits directly from this node")}><${Ic} i="globe"/>${T("tag|direct")}</span>`}</span></div>
              <div class="ifrow"><span class="l">${T("Devices reachable by")}</span><span class="r">${reachChip(name, c.iface, ccfg.reach)}</span></div>
              <div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${ps.length
                ? html`<${OnlinePeersTag} nodeId=${name} iface=${c.iface} orphans=${0} orphHref=${href}
                    trigger=${() => html`<b class=${"oncount" + (onlc ? " on" : "")}>${onlc}</b><span class="faint">/${ps.length}</span>`}/>`
                : foCountTag(name, c.iface, "row") || html`<span class="faint">${T("None")}</span>`}</span></div>
            </div></a>`; };
        return metaErr ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("This node hasn't reported in yet — its interfaces will show up here once it runs the installer and syncs.")}<br/><br/>${T("Lost the enrollment token or the install command? Rotate the node's token to generate a fresh install command.")}</span></div>`
          : !meta ? html`<div class="loading"><span class="spin"></span>${T("reading server…")}</div>`
          : (!userKeys.length && !pending.length && !mcards.length && !gcards.length && !wkcards.length && !wdttIfaces.length && !csqttIfaces.length && !wmcards.length && !cmcards.length && !xcards.length && !ccards.length && !dcards.length && !cqcards.length) ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("No managed interfaces reported.")}</span></div>`
          : html`<div class="ifgrid" ...${ifReorder.container()}>${mcards}${wkcards}${wmcards}${cmcards}${gcards}${ifaceIds.map(ifn => {
              if (Store.ifaceGone[_pfx + ifn]) return delCard(ifn, Store.ifaceGone[_pfx + ifn]);   // teardown in flight → the inert "deleting" card, in place
              const _w = wdttIfaces.find(w => w.iface === ifn);   // WDTT interface → its card (reorders in the same grid); else a normal wg/awg card
              if (_w) return wcard(_w);
              const _c = csqttIfaces.find(c => c.iface === ifn);   // csqtt interface → its card (self-contained raw-TUN, like WDTT)
              if (_c) return csqCard(_c);
              const m = meta[ifn];
              if (!m) return null;   // ifaceIds is built before the ifaceGone sweep below, so a marker cleared THIS render can leave a name with nothing behind it — rendering it would read meta of undefined and blank the page
              const it = ifReorder.item(ifn);
              if (ifaceWasBusy[name + "|" + ifn]) { ifaceReady[name + "|" + ifn] = Date.now() + 5000; ifaceWasBusy[name + "|" + ifn] = false; }   // just came up after being pending/creating → "ready" 5s
              const type = (m.awg_params && Object.keys(m.awg_params).length) ? "awg" : "wg";
              const ps = here.filter(p => p.targets.some(t => t.node === name && t.iface === ifn));
              const onlc = ps.filter(p => p.targets.some(t => t.node === name && t.iface === ifn && t.online)).length;
              const orph = Store.recon.orphans.filter(o => o.node === name && o.iface === ifn).length;
              const deleting = (nrec.deleting || []).includes(ifn);
              const istate = (((Store.stats[name] || {}).interfaces || {})[ifn] || {});
              const istopped = !!istate.stopped;   // operator stopped it (a choice, not a failure)
              const idown = !istopped && istate.down;   // genuinely down
              const irestarting = (nrec.restarting || []).includes(ifn);
              const iwork = workTag(nrec);   // its box is being worked on: the card says that, and dims with the page
              const fwdTurns = turnProxiesFor(name, ifn);   // turn-proxies forwarding to this interface (by connect-port == listen_port)
              const iprog = (nrec.cmd_progress || {})[ifn];   // node "what's happening now" (yellow note) for this interface
              const iop = Store.ifaceOp[name + "|" + ifn];   // optimistic start/stop/restart lifecycle (set on click, before the node reflects it)
              const iopBusy = iop && iop.phase === "busy";
              // a wide status badge is showing → keep it on one line by compacting the turn badges (turn→t) and
              // letting the name ellipsize; reverts to full once no such status is shown
              const tight = iopBusy || !!iwork || deleting || idown || irestarting || !!(nrec.cmd_errors || {})[ifn];
              // `.down` = THIS interface needs attention or is in flight. Node-wide states (offline, converting,
              // re-installing, updating) are `.locked` instead — nothing is wrong with the interface, it just
              // can't be edited, and every card on the page gets it at once. `iwork`/`nodeStale` moved out
              // of here into `blocked` for exactly that reason.
              const idim = deleting || (idown && !nrec.work) || istopped || irestarting || iopBusy || !!iprog || !!(nrec.cmd_errors || {})[ifn];
              const iflash = ifaceFlash[name + "|" + ifn] && Date.now() < ifaceFlash[name + "|" + ifn];
              return html`<a key=${ifn} class=${"ifcard" + (deleting ? " pending" : "") + (idim ? " down" : "") + (edBlocked || iwork ? " locked" : "") + (iflash ? " flash" : "") + it.cls} href=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)} draggable=${false} data-rid=${it.rid}>
                <div class="ifcard-top">${ro ? null : html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.preventDefault()} ...${ifReorder.grip(ifn)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>`}${(edBlocked || iopBusy || deleting || irestarting) ? html`<span class=${"iftype " + type + awg3Cls(name, ifn)} ...${awg3Tip(name, ifn)}>${type}</span><span class="ifname">${ifn}</span>` : html`<button class="ifc-edit" title=${T("Edit interface · {v1}", { v1: type.toUpperCase() })} onClick=${e => { e.preventDefault(); e.stopPropagation(); openEditIface(name, ifn); }}><span class=${"iftype " + type + awg3Cls(name, ifn)} ...${awg3Tip(name, ifn)}>${type}</span><span class="ifname">${ifn}</span><span class="ifc-pic"><${Ic} i="pencil"/></span></button>`}<span class="grow"></span>${_unmanaged.has(ifn) ? html`<span class="tg tg-pending" title=${ro ? T("A failover node runs only {v1}'s interfaces: remove this one on the server", { v1: Store.nodeName(nrec.failover_of) }) : T("The node runs this interface, but this panel holds no record of it: nothing here manages its devices or its settings, and a rebuild can't bring it back. Adopt it from Create new interface, giving it this exact name — the node then adds it to what it manages without touching the devices already on it.")}><${Ic} i="info"/>${T("tag|unclaimed")}</span>` : null}${ifaceTurnBadges(name, fwdTurns, tight)}${iprog ? html`<${CmdErr} err=${iprog} cls="warn" title=${T("Working on the node")}/>` : null}${iopBusy ? html`<span class="tg tg-busy"><${Ic} i="clock"/>${ifopBusy(iop.verb)}</span>` : iwork ? iwork : deleting ? html`<${StatusTag} cls="tg-del" icon="clock" label="deleting" msg=${(nrec.cmd_errors || {})[ifn]} title=${T("Command failed on the node")}/>` : istopped ? html`<span class="tg-off" title=${T("Stopped by you — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>` : idown && nrec.work ? settleTag() : idown ? html`<${StatusTag} cls="tg-busy del" icon="warn" label="down" msg=${(nrec.cmd_errors || {})[ifn] || (T("interface is down on the node — awg-quick couldn't bring it up: {v1}", { v1: idown }))} title=${T("Interface down on the node")}/>` : irestarting ? html`<span class="tg tg-busy"><${Ic} i="clock"/>${T("tag|restarting")}</span>` : ((nrec.cmd_errors || {})[ifn] ? html`<${StatusTag} cls="tg-busy del" icon="warn" label="error" msg=${(nrec.cmd_errors || {})[ifn]} title=${T("Command failed on the node")}/>` : awgSwitchTag(name, ifn, true) ? awgSwitchTag(name, ifn, true) : (m.drift && Object.keys(m.drift).length) ? html`<span class="tg tg-pending" title=${T("A setting was edited directly on the server — open to Adopt or Restore")}><${Ic} i="warn"/>${T("tag|modified")}</span>` : (ifaceReady[name + "|" + ifn] && Date.now() < ifaceReady[name + "|" + ifn]) ? html`<span class="tg tg-ready"><${Ic} i="check"/>${T("tag|ready")}</span>` : null)}</div>
                <div class="ifcard-rows">
                  <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${m.endpoint || ((m.address || "").split("/")[0] + (m.listen_port ? ":" + m.listen_port : "")) || "—"}</span></div>
                  <div class="ifrow"><span class="l">${T("Subnet")}</span><span class="r addr">${m.subnet || "—"}</span></div>
                  ${(() => {
                    // The node's OWN errored/dropped share for this interface — its queues and datapath, not
                    // the path to the client. Free (kernel counters), and invisible until now. Shown only when
                    // there is something to see, on the same colour ramp as mesh loss so a percentage means
                    // the same thing wherever it appears in the panel.
                    // ⚠️ CARDS STAY QUIET ON PURPOSE — kept after being questioned, and deliberately NOT
                    // aligned with the interface page, which shows the figure at any value (a count below the
                    // 200-packet floor both share, see dropsEnough) — the card adds a 0.05% cutoff. The
                    // card is scanned across a whole fleet, where a "0.000%" on every healthy interface is
                    // a row the eye learns to skip — and then skips the one that matters. The detail page
                    // is opened about ONE interface, where "we measure this, and it is clean" is the answer.
                    const _d = m.drops;
                    // …and not on too little traffic to carry a rate (dropsEnough): the interface page still shows the count.
                    if (!_d || !dropsEnough(_d) || !(_d.pct >= 0.05)) return null;
                    // The figure carries a bubble: one percentage cannot say whether this is the node's receive
                    // backlog, a link with no session, or a failed send — different faults, different fixes.
                    return html`<div class="ifrow"><span class="l">${T("col|Drops")}</span><span class="r addr"><${DropsPop} d=${_d} iface=${ifn} node=${name}
                      trigger=${html`<${DropsFigure} d=${_d}/>`}/></span></div>`;
                  })()}
                  <div class="ifrow"><span class="l">${T("Traffic")}</span><span class="r">${m.egress_mode === "forward" && exitGroup(m.egress_group) ? groupBadge(name, m.egress_group) : m.egress_mode === "forward" && m.egress_node
                    ? html`<span class="egb egb-fwd" style=${"color:" + Store.nodeColor(m.egress_node)} title=${T("Exits via {v1}", { v1: Store.nodeName(m.egress_node) + (m.egress_ip ? " (" + m.egress_ip + ")" : "") })}><${Ic} i="server"/>→ ${Store.nodeName(m.egress_node)}</span>`
                    : m.egress_mode === "smart"
                    ? html`<span class="egb egb-smart" title=${T("{v1} destination rule(s)", { v1: (m.routing || []).filter(r => r.action === "exit" || r.action === "dev").length })}><${Ic} i="cascade"/>${T("tag|smart")}</span>`
                    : html`<span class="egb egb-direct" title=${T("Exits directly from this node")}><${Ic} i="globe"/>${T("tag|direct")}</span>`}</span></div>
                  <div class="ifrow"><span class="l">${T("Devices reachable by")}</span><span class="r">${reachChip(name, ifn, m.reach)}</span></div>
                  <div class="ifrow"><span class="l">${T("Devices")}</span><span class="r">${ps.length
                    ? html`<${OnlinePeersTag} nodeId=${name} iface=${ifn} orphans=${orph} orphHref=${"#/node/" + encodeURIComponent(name) + "/" + encodeURIComponent(ifn)}
                        trigger=${() => html`<b class=${"oncount" + (onlc ? " on" : "")}>${onlc}</b><span class="faint">/${ps.length}</span>${orph ? html` <span class="ifc-orph" title=${T("{v1} unmanaged (orphan)", { v1: plural(orph, "device") })}>(${orph})</span>` : null}`}/>`
                    : (orph ? html`<span class="ifc-orph" title=${T("{v1} unmanaged (orphan)", { v1: plural(orph, "device") })}>${orph}</span>` : foCountTag(name, ifn, "row") || html`<span class="faint">${T("None")}</span>`)}</span></div>
                </div></a>`;
            })}${pcards}${ccards}${xcards}${dcards}${cqcards}</div>`; })()}
    <//>

    ${(hasTurns || hasWdtt || hasCsqtt) && turnEnabled() ? html`<${TurnProxiesBlock} node=${name} nrec=${nrec} snap=${snap} metas=${meta} title=${T("Turn proxies")}/>` : null}
    `}
  </div>`;
}



// re-resolve on OS scheme change while in Auto
try { matchMedia("(prefers-color-scheme: light)").addEventListener("change", () => { if (themeMode() === "auto") { applyThemeMode(); const b = document.getElementById("theme-btn"); if (b) paintThemeBtn(b); } }); } catch (_) {}


// ═════════════════════════ SCREEN: PEERS (by node) ═════════════════════════




// The shared peers grid — one row per (peer, target) deployment. Reused by the Peers screen and
// the interface-detail screen so they're identical. `agg` adds the Server/IF column; `shownByPeer`
// drives the "+N other deployments" badge; row click opens the peer-view popup.




// DEVICE ACCESS (docs/DEVICE-ACCESS-PLAN.md §10.6) — the level on an interface card, in the egress chip's idiom. Colour says
// exposure: Everyone is the open one; a level the node is not enforcing is the red one, whatever it is set to.
export function reachChip(node, iface, lv) {
  lv = lv || "user";
  const snap = Store.stats[node] || {};
  const st = nodeWork(node) ? null : snap.dev_reach;   // an interface its box's own work holds down cannot be guarded yet: not a refusal
  const live = Store.recon.nodeStatus[node] === "live";
  // ⚠️ A PROMOTED interface has a table though it is still SET to Everyone — a private device on it is guarded by address.
  // Gating the failure states on `lv !== "everyone"` meant a refused or skipped reload there could not be reported at all.
  const promoted = lv === "everyone" && promotedAt(node, iface);
  const guarded = live && (lv !== "everyone" || promoted);
  const off = guarded && !((snap.net_deps || {}).reach >= 2);   // 2: the compact reply (§16 B1); a node below it is sent nothing
  // A refused reload keeps the previous table (§11.2 F3) — not open, not this setting: its own word, still red.
  const stale = guarded && !off && !!(st && st.ok === false && st.stale);
  const failed = guarded && !off && !stale && !!(st && st.ok === false && (st.ifaces || []).includes(iface));
  // The node left this interface out of its table and said why (§11.2 F2): green would claim protection it does not have.
  const skipped = guarded && !off && st && st.skipped ? st.skipped[iface] : null;
  // A keyless build that can't prove a device's owner acts as Nobody at this level (A7): the chip says what is in force, not what
  // is set (§11.2 review R1). A build that proves WG but not RAW keeps the level, and the hover says RAW.
  const nrec = (Store.nodes || []).find(x => x.id === node) || {};
  const unv = lv === "user" && (nrec.reach_unvouched || []).includes(iface);
  const unvRaw = lv === "user" && !unv && (nrec.reach_unvouched_raw || []).includes(iface);
  if (stale) return html`<span class="egb egb-reach-bad" title=${reachStaleText(Store.nodeName(node), st)}><${Ic} i="warn"/>${T("reach|not updated")}</span>`;
  if (off || failed || skipped) return html`<span class="egb egb-reach-bad" title=${off ? T("Not enforced on {node} — update it", { node: Store.nodeName(node) })
    : failed ? T("Couldn't apply on {node}: {detail}", { node: Store.nodeName(node), detail: st.detail || st.why || "" })
    : reachSkipText(Store.nodeName(node), skipped)}><${Ic} i="warn"/>${T("reach|not enforced")}</span>`;
  // Promoted: it IS Everyone for every device but the private ones, so it keeps the Everyone chip — and the hover counts the
  // private devices, which is the one thing that differs and the thing an operator looking at this interface needs to know.
  if (promoted) {
    return html`<span class="egb egb-reach-everyone" title=${T("Everyone on this node can open connections to devices here, except Private ones, which only their user's own devices reach. Private here: {n}",
      { n: promotedBy(node, iface).length })}><${Ic} i="globe"/>${T("reach|everyone")}</span>`;
  }
  return lv === "everyone" ? html`<span class="egb egb-reach-everyone" title=${T("Everyone on this node can open connections to devices here")}><${Ic} i="globe"/>${T("reach|everyone")}</span>`
    : lv === "none" || unv ? html`<span class="egb egb-reach-none" title=${unv ? T("This server build can't prove which user a device belongs to, so no other device can reach any device here.")
      : T("Nobody can open connections to devices here")}><${Ic} i="stop"/>${T("reach|nobody")}</span>`
    : html`<span class="egb egb-reach-user" title=${unvRaw ? T("This server build can't prove which user a device connected over RAW belongs to, so no other device can reach those devices.")
      : T("Only the same user's devices and their groups can open connections to devices here")}><${Ic} i="users"/>${T("reach|user + groups")}</span>`;
}
// Shown while some interface in the fleet has stopped packets, until this browser dismisses it (a per-viewer convenience —
// no server field). The history ("it used to be everyone") is the changelog's: a fresh install never had it (§10.8 Round 7).
const REACH_NOTICE_KEY = "swg_reach_notice_dismissed";
let reachNoticeGone = (() => { try { return localStorage.getItem(REACH_NOTICE_KEY) === "1"; } catch (_) { return false; } })();
function ReachNotice() {
  if (reachNoticeGone) return null;
  const n = (Store.nodes || []).reduce((a, nd) => { const st = (Store.stats[nd.id] || {}).dev_reach;
    return a + (st && (st.ok || st.stale) ? Object.values(st.blocked || {}).reduce((x, v) => x + (v || 0), 0) : 0); }, 0);   // a stale table still stops packets (review R2)
  if (!n) return null;
  const dismiss = () => { reachNoticeGone = true; try { localStorage.setItem(REACH_NOTICE_KEY, "1"); } catch (_) { /* ignore */ } Store.apply(); };
  return html`<div class="notice reach-notice"><${Ic} i="info"/><span>${T("Devices now reach only their own user's devices and their groups' — {n} packets to other devices have been stopped. Put users who should reach each other in a group, or set an interface to Everyone.", { n })}</span>
    <button type="button" class="iconbtn" title=${T("Dismiss")} aria-label=${T("Dismiss")} onClick=${dismiss}><${Ic} i="x"/></button></div>`;
}
export function NodesScreen() {
  useStore();
  const ns = Store.nodes || [];
  // drag-to-reorder the whole fleet (persisted as per-node `pos`)
  const nReorder = useReorder(ns.map(n => n.id), ids => mutate({
    patch: s => { s.nodes = orderById(s.nodes, ids, n => n.id); },
    call: () => api.saveOrder({ kind: "node", order: ids }),
  }), "y");   // nodes stack vertically → top/bottom drop edges
  return html`<div class="screen">
    <div class="section-title" style="margin:6px 2px 16px"><h2>${T("col|Nodes")}</h2><span class="count">${plural(ns.length, "server")}</span>
      <span class="nodehint">${entryServersRun()}</span><span class="grow"></span>
      <button class=${"btn btn-primary" + (isMobile() ? " mfab" : "")} onClick=${openNodeCreate}><span class="plus"><${Ic} i="plus"/></span> ${T("Add node")}</button></div>
    <${ReachNotice}/>
    ${!ns.length ? html`<div class="empty"><b>${T("No nodes yet")}</b>${T("Add your first entry server — you'll get a one-time command to run on it.")}</div>`
      : html`<div class="nodegrid" ...${nReorder.container()}>${ns.map(n => html`<${NodeCard} key=${n.id} n=${n} reorder=${nReorder}/>`)}</div>`}
  </div>`;
}
// load/util tone: green under 70%, amber to 90%, red above.
export function htone(pct) { return pct >= 90 ? "hot" : (pct >= 70 ? "warn" : "ok"); }
   // green→amber→red util ramp (matches hm-fill + the CPU cpuColor ramp)
// Threshold alerts for a node: disk/memory > 90%, CPU saturated, one core pinned, load > 1.5/core.
// CPU and load are separate signals: load counts D-state tasks, so heavy disk I/O raises load while
// the CPU sits idle. Reporting both keeps each honest.
// `work` (nodeWork): the box is being worked on. An update builds a kernel module: its CPU, memory and load are that work.
export function healthAlerts(health, work) {
  const out = [];
  for (const d of (health && health.disk || [])) if (d.total && d.used / d.total > 0.9) out.push({ sev: "hot", msg: "disk " + d.mount + " " + Math.round(d.used / d.total * 100) + "%" });
  const m = health && health.mem;
  if (!work && m && m.total && m.used / m.total > 0.9) out.push({ sev: "hot", msg: "memory " + Math.round(m.used / m.total * 100) + "%" });
  // conntrack's table (node 1.8.12, SCALE-PLAN N2): full, it refuses NEW connections for every user on the node at once.
  // The node raises it from RAM; this is how the operator learns a provider image or another sysctl file held it down.
  const ct = health && health.ct;
  if (Array.isArray(ct) && typeof ct[0] === "number" && typeof ct[1] === "number" && ct[1] > 0 && ct[0] / ct[1] >= 0.8) {
    const p = Math.round(ct[0] / ct[1] * 100);
    out.push({ sev: p >= 95 ? "hot" : "warn", msg: T("connection table {v1}%", { v1: p }) });
  }
  if (work) return out;
  const ncpu = (health && health.ncpu) || 1;
  if (health && typeof health.cpu_pct === "number") {
    // Saturation is described per-CPU, counted from the node's per-vCPU list — never inferred from
    // (max − mean), which can't tell 1 pinned CPU from 5 and goes silent at 6-of-8. The all-saturated case
    // MUST be tested before any mean-based alert: when every CPU is hot the mean is necessarily ≥ SAT_PCT,
    // so a mean-first branch would swallow it and "All … saturated" could never appear.
    const cores = cpuCores(health), hot = hotCores(health), tot = cores.length;
    const pk = tot ? T(" (peak {v1}%)", { v1: Math.max(...cores) }) : "";
    if (!tot) {                                                    // older swg-noded: mean only, no per-CPU list
      if (health.cpu_pct >= SAT_PCT) out.push({ sev: "hot", msg: T("CPU {v1}%", { v1: Math.round(health.cpu_pct) }) });
    } else if (hot && tot === 1) {
      out.push({ sev: "hot", msg: T("1 {v1} saturated{v2}", { v1: cpuName(health), v2: pk }) });
    } else if (hot && hot === tot) {
      out.push({ sev: "hot", msg: T("All {v1} saturated{v2}", { v1: cpuNamePl(health, tot), v2: pk }) });
    } else if (hot) {                                              // plural keyed off the TOTAL: "1 of 2 vCPUs"
      out.push({ sev: health.cpu_pct >= SAT_PCT ? "hot" : "warn",
                 msg: T("{v1} of {v2} {v3} saturated{v4}", { v1: hot, v2: tot, v3: cpuNamePl(health, tot), v4: pk }) });
    }
  }
  // ⚠️ LOAD ALONE IS NOT PRESSURE, AND ON THESE NODES IT IS USUALLY NOT EVEN CPU. Linux counts every
  // short-lived process in the load average, and swg-noded shells out constantly (nft, ip, iptables,
  // systemctl) on its 5s loop — measured on swgt: **22 new processes per second**, load 1.61/1.72/1.74 on
  // 1 vCPU, and at the same instant cpu 11.7%, iowait 0.4%, ONE runnable process. That lit this warning
  // permanently on a box that was 88% idle, which trains an operator to ignore the warning strip.
  // So corroborate with the CPU figures the node already sends. Real saturation is not lost by this: it has
  // its own "N of M saturated" warning above, driven by per-core percentages.
  // A node too old to report cpu_pct sends nothing to corroborate with, so there the load stands alone
  // rather than the warning disappearing.
  const cpuKnown = health && typeof health.cpu_pct === "number";
  const cpuBusy = !cpuKnown || health.cpu_pct >= 50 || (health.cpu_iowait_pct || 0) >= 10;
  if (health && Array.isArray(health.load) && (health.load[0] || 0) / ncpu > 1.5 && cpuBusy)
    out.push({ sev: "warn", msg: "load " + health.load[0].toFixed(1) + " / " + ncpu + " " + cpuNamePl(health, ncpu) });
  return out;
}
export const SAT_PCT = 90;                                     // a logical CPU at/above this is "saturated" (matches CPU_SAT_PCT in swg-panel-server)
export const cpuCores = h => (h && Array.isArray(h.cpu_cores)) ? h.cpu_cores : [];
export const hotCores = h => cpuCores(h).reduce((n, c) => n + (c >= SAT_PCT ? 1 : 0), 0);
// /proc/stat's cpuN are LOGICAL cpus: vCPUs under a hypervisor, hardware threads on bare metal. Never
// "cores" — an 8-core box with hyperthreading lists 16. The node reports `virt`; unknown ⇒ plain "CPU".
export const cpuName = h => (h && h.virt) ? T("vCPU") : T("CPU");
// The COUNTED form. `cpuName() + "s"` appended an English plural to an already-translated word, so a
// Russian panel read «8 vCPUs»; Russian does not decline a borrowed acronym at all («8 vCPU»). The noun
// table answers that with three identical forms, and English still gets its "s" from enPlural because
// PLURALS is only loaded for a translated language.
export const cpuNamePl = (h, n) => pluralWord(n, (h && h.virt) ? "vCPU" : "CPU");

// The CPU bar+number is ALWAYS the hover target — per-vCPU detail is useful on a healthy node too.
// The triangle is only an attention marker, added when at least one vCPU is saturated.
// `idle` is 100 - usage (i.e. it folds in that vCPU's iowait share). Per-CPU iowait is not reported:
// the kernel credits it to whichever CPU was idle when the I/O completed, so only the node-level
// figure in the header is meaningful — and it's the share that used to masquerade as CPU.
export function CpuPop({ health, trigger, alignRight }) {
  const cores = cpuCores(health);
  if (!cores.length) return trigger;                    // older swg-noded: no per-vCPU data, no bubble
  const hot = hotCores(health), iow = health.cpu_iowait_pct;
  const l1 = Array.isArray(health.load) ? (health.load[0] || 0) : null;   // system-wide; the kernel keeps no per-CPU load
  return html`<${Popover} cls="cpupop" popCls="cpu-bubble" alignRight=${alignRight} trigger=${trigger}>
    <div class="onpop-h">${cores.length} ${cpuNamePl(health, cores.length)}${T(" · mean {v1}%", { v1: Math.round(health.cpu_pct) })}${l1 !== null ? T(" · load {v1}", { v1: l1.toFixed(2) }) : ""}${typeof iow === "number" && iow >= 1 ? T(" · iowait {v1}%", { v1: Math.round(iow) }) : ""}${hot ? html` · <b class="cpu-hot-n">${T("{n} saturated", { n: hot })}</b>` : ""}</div>
    ${cores.map((c, i) => html`<div class=${"onrow cpu-row" + (c >= SAT_PCT ? " hot" : "")} key=${i}>
      <span class="on-name">${cpuName(health)} ${i}</span>
      <span class="hm-bar cpu-corebar"><i class="hm-fill" style=${"width:" + Math.min(100, c) + "%;background:" + cpuColor(c)}></i></span>
      <span class="cpu-use" style=${"color:" + cpuColor(c)}>${c}%</span>
      <span class="cpu-idle">${T("idle {n}%", { n: Math.max(0, 100 - c) })}</span>
      <span class="cpu-sat">${c >= SAT_PCT ? html`<${Ic} i="warn"/>` : null}</span>
    </div>`)}
  </${Popover}>`;
}
// The attention triangle itself — rendered inside the trigger, so it hovers with the bar.
export const CpuWarnIc = ({ health }) => hotCores(health) ? html`<span class="cpu-warn" aria-label=${T("{v1} saturated", { v1: cpuNamePl(health, hotCores(health)) })}><${Ic} i="warn"/></span>` : null;


// Inline "x of y" usage bar for table rows — a compact track + count.

// ── one node's interfaces, derived once ──────────────────────────────────────────────────────────
// The ordered, typed, muted-flagged interface list for a node — the single source of truth for every
// place that shows them: the fleet card's badge row, the detail ribbon's badge row, and the order of
// the detail grid's cards. It used to be derived three times, and the copies drifted: a WDTT
// interface lives in snap.wdtt, NOT in `describe`, so a filter over describe alone silently drops it
// however it filters — which is how the ribbon lost its WDTT badges while the card kept them.
//
// Two things the callers must not have to know:
//  · a WDTT interface is reported separately (it owns its own TUN device), but on every one of these
//    surfaces it is simply another interface of this node, so it is merged in — WDTT-coloured — and
//    ordered with the rest. iface_order already carries WDTT names (the grid reorders them together).
//  · `gone: true` also yields interfaces mid-teardown, which the node has stopped reporting: their
//    card must hold its slot until it does. Those have NO `describe` entry, so `type` can never be
//    read off meta[ifn] blind — a member access on a missing entry is the shape of bug that took the
//    node page down in 1.7.0. Anything meta can't answer is classified by NAME instead.
export function nodeIfaces(node, { gone = false } = {}) {
  const meta = Store.describe[node] || {};
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  // the node's own mesh prefix wins over the fleet default (a mid-delete mesh iface loses its system
  // flag but keeps its swg_ name, so both spellings stay excluded)
  const pfx = nrec.mesh_prefix || (Store.panelSettings || {}).reserved?.iface_prefix || "swg_";
  const isSys = k => (meta[k] && meta[k].system) || k.startsWith(pfx) || k.startsWith("swg_");
  const wdtt = new Map(((Store.stats[node] || {}).wdtt || []).filter(w => w && w.iface).map(w => [w.iface, w]));
  const csqtt = new Map(((Store.stats[node] || {}).csqtt || []).filter(c => c && c.iface).map(c => [c.iface, c]));   // csqtt owns its own raw-TUN iface too
  const gonePfx = node + "|";
  const goneOn = gone ? Object.keys(Store.ifaceGone).filter(k => k.startsWith(gonePfx)).map(k => k.slice(gonePfx.length)) : [];
  const names = [...new Set([...Object.keys(meta).filter(k => !isSys(k)), ...wdtt.keys(), ...csqtt.keys(), ...goneOn.filter(k => !isSys(k))])];
  return orderById(names, nrec.iface_order, x => x).map(ifn => {
    const w = wdtt.get(ifn), cc = csqtt.get(ifn), m = meta[ifn];
    return {
      ifn, wdtt: !!w, csqtt: !!cc,
      type: (w || scKindByName(ifn) === "wdtt") ? "wdtt" : (cc || scKindByName(ifn) === "csqtt") ? "csqtt" : (m && m.awg_params && Object.keys(m.awg_params).length) ? "awg" : "wg",
      muted: nodeStale(node) || (w ? (w.active !== "active" && !w.await_restore) : cc ? (cc.active !== "active") : ifaceNotUp(node, ifn)),
    };
  });
}
// One interface badge: protocol-coloured, links to the interface, and shows a start/stop/restart in
// flight in place of the plain name. Every badge row renders through this — two renderers is how the
// rows diverged in the first place.
export const IfaceTag = (node, { ifn, type, muted }) => {
  const op = Store.ifaceOp[node + "|" + ifn];   // op in flight → say so here too (optimistic, set on click)
  const href = "#/node/" + encodeURIComponent(node) + "/" + encodeURIComponent(ifn);
  const stop = e => e.stopPropagation();        // the fleet card is itself a link; the ribbon has nothing to bubble to
  return (op && op.phase === "busy")
    ? html`<a class="tg tg-busy" href=${href} onClick=${stop}><${Ic} i="clock"/>${ifn} ${ifopBusy(op.verb)}</a>`
    : html`<a class=${"tg tg-" + type + (type === "awg" ? awg3Cls(node, ifn) : "") + (muted ? " muted" : "")} ...${type === "awg" ? awg3Tip(node, ifn) : {}} href=${href} onClick=${stop}>${ifn}</a>`;
};
// interface tags for a node: each iface coloured by protocol, linking to its detail.
export const ifaceTags = node => nodeIfaces(node).map(x => IfaceTag(node, x));
// …and on a phone's node card and page, counted by kind instead — one tag per interface ran a dozen deep (operator, 2026-10-29: "too
// crowded and unstructured"); the node's page lists every one. `nTurn`: its turn-proxies, one more count.
function ifaceSummary(node, nTurn) {
  const c = {};
  nodeIfaces(node).forEach(x => { const k = x.type === "awg" && awg3Cls(node, x.ifn) ? "awg3" : x.type; c[k] = (c[k] || 0) + 1; });
  const order = ["wg", "awg", "awg3", "wdtt", "csqtt"];
  const keys = [...order.filter(k => c[k]), ...Object.keys(c).filter(k => !order.includes(k))];
  const tags = keys.map(k => html`<span class=${"tg m-sum tg-" + (k === "awg3" ? "awg awg3" : k)}>${k === "awg3" ? "awg 3.1" : k}${c[k] > 1 ? " ×" + c[k] : ""}</span>`);
  if (nTurn) tags.push(html`<span class="tg m-sum tg-turn">turn${nTurn > 1 ? " ×" + nTurn : ""}</span>`);
  return tags;
}

// The other half of the same badge rows: the node's turn-proxies, in the operator's saved order.
// `turn_order` also holds "wdtt:<iface>" entries, because the Turn-proxies grid it comes from lists
// WDTT servers next to the proxies — those never match a tp.service, so they simply don't place a
// badge here, which is right: a WDTT server is already in the interface half of the row.
export const nodeTurns = node => {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  return orderById(((Store.stats[node] || {}).turn_proxies) || [], nrec.turn_order, tp => tp.service);
};
// One turn-proxy badge: fork-coloured, labelled with the fork's name — forkLabel, never the id in its service name ("hackdiaz",
// not "samosvalishe": q189 V-FEAT-A F5).
export const TurnTag = (node, tp) =>
  html`<span class=${"tg tg-turn tf-" + turnFork(tp.service) + ((nodeStale(node) || turnDown(tp)) ? " muted" : "")}>${forkLabel(turnFork(tp.service))}</span>`;


// Node throughput panel: a Peers/Mesh toggle in the header (right-aligned) splits the graph into client (rx−mrx),
// mesh (mrx), or both. Never both off — turning off the only-selected one switches to the other (like the doughnuts).
// Node health panel: CPU/Mem/Disk meters + the CPU-load history, with the range picker hoisted into the header.
// NETWORKS P2 — the private network this node sits on (docs/NETWORKS-PLAN.md D10, §8 P2). Measured: a client
// already reaches it with nothing built, and nobody chose that. There is no save for this to announce itself at, so
// it is said HERE, unprompted, with the way to close it beside it. A node with no private address (a VPS on public
// addresses only) has nothing to disclose and shows nothing.
function NodeLanPanel({ nrec }) {
  const lans = nrec.lans || [];
  // Switched off panel-wide, this whole subject is settled elsewhere: the networks are closed on every node and the
  // panel does not show them. Drawing a per-node switch here would contradict that — which is exactly what it did.
  if (!lans.length || (Store.panelSettings || {}).show_node_lans === false) return null;
  const share = nrec.lan_share !== false;
  const lb = nrec.lan_block;
  const set = on => mutate({ key: "node:" + nrec.id, call: () => api.nodeUpdate({ id: nrec.id, lan_share: on }),
    onOk: () => toast(on ? T("Clients of this node can reach its local network again.")
                         : T("Clients of this node are now kept off its local network."), "ok") });
  // The node's own word, never the panel's hope: closed only once the node says the table is in.
  const status = share ? null
    : !nrec.net_capable ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("This node runs a version that can't close its local network — update it. Until then its clients still reach it.")}</span></div>`
    : !lb ? html`<div class="lanstat"><${Ic} i="clock"/> ${T("Waiting for the node to close it.")}</div>`
    : lb.ok ? html`<div class="lanstat ok"><${Ic} i="check"/> ${T("Closed on the node.")}</div>`
    : lb.why === "addresses_unreadable" ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("The node couldn't read its own addresses, so it left the block as it was.")}</span></div>`
    : html`<div class="notice warn"><${Ic} i="warn"/><span>${T("The node couldn't close it, so its clients still reach it: {why}", { why: lb.detail || lb.why || "" })}</span></div>`;
  const lanMsg = share
      ? T("Clients of this node can reach the private network it sits on — every device on it, not only this node — and so can clients of other nodes whose traffic leaves through this one. A client whose traffic this node sends on to another node reaches that node's network instead. Nobody set this up: it is what routing does when the node's local network is also its way out.")
      : T("Clients of this node, and of other nodes whose traffic leaves through it, are kept off the private network it sits on. They still reach the internet and this node itself.");
  return html`<${Panel} icon="shield" title=${T("Local network")} tone=${share ? "pending" : "online"}
      actions=${html`<span class="lanswitch">${T("Clients can reach it")}<${Switch} on=${share} onChange=${set} disabled=${Store.isMirror(nrec.id)}
        title=${foRoWhy(nrec.id) || (share ? T("Keep this node's clients off its local network") : T("Let this node's clients reach its local network"))}/></span>`}>
    <div class="lanlist">${lans.map(l => html`<span class="lanaddr"><span class="mono">${l.ip}</span>${l.iface ? html`<span class="faint">${l.iface}</span>` : null}</span>`)}</div>
    ${/* a phone folds the explanation under one line (MOBILE-PLAN P0), the switch and the addresses stay */""}
    ${isMobile() ? html`<details class="lanfold"><summary>${T("What this switch does")}</summary><p class="lanmsg">${lanMsg}</p></details>`
      : html`<p class="lanmsg">${lanMsg}</p>`}
    ${status}
  <//>`;
}

// The node's lifecycle doors on a phone (MOBILE-PLAN hook 8): the desktop header's four icons, as labelled rows. Read live by id,
// so a door the node's state closes (converting, down) closes here too.
function NodeMoreSheet({ id }) {
  useStore();
  const nrec = (Store.nodes || []).find(n => n.id === id);
  // the node gone (force-removed, a poll later): closed from an effect, never from render — a render pass may run twice and
  // popped the sheet under this one too (F42)
  useEffect(() => { if (!nrec) closeModal(); }, [!nrec]);
  if (!nrec) return null;
  const blocked = !!nrec.migrating || Store.recon.nodeStatus[id] !== "live" || inProc(nrec.proc_status);   // NodeDetail's own rule
  const roWhy = foRoWhy(id), ro = !!roWhy;                                // a failover node: read-only (§4.7)
  const row = (icon, label, on, off, cls) => html`<button class=${"msheet-it" + (cls ? " " + cls : "")} disabled=${off} onClick=${() => { closeModal(); on(); }}>
    <${Ic} i=${icon}/><span class="msheet-l">${label}</span></button>`;
  return html`<${Sheet} title=${Store.nodeName(id)} noGuard=${true}>
    <div class="msheet"><div class="msheet-g">
      ${row("key", T("Rotate token"), () => openNodeRotate(nrec))}
      ${ro ? null : row("server", T("Migrate"), () => openNodeMigrate(nrec), blocked)}
      ${ro ? null : row("link", T("Transfer"), () => (nrec.transfer ? openNodeTransferWatch(nrec) : openNodeTransfer(nrec)), blocked || !!nrec.failover)}
      ${nrec.failover ? null : row("shield", T("Add failover node"), () => openFailoverSetup(nrec), blocked)}
      ${ro ? row("x", T("Detach"), () => openFailoverDetach(nrec)) : null}
      ${/* flagged for removal: the way back, which the desktop has on the Health panel (F5) */""}
      ${nrec.removing ? row("refresh", T("Cancel removal — keep this node"), () => unflagNode(nrec)) : null}
      ${row("trash", nrec.removing ? T("Force remove node") : T("Remove node"), () => openNodeRemove(nrec), false, "danger")}
    </div>${roWhy || blocked ? html`<p class="hint msheet-note">${roWhy || T("Unavailable while the node is down / converting")}</p>` : null}</div>
  <//>`;
}
/* ── Failover (docs/FAILOVER-PLAN.md §4.6): one status for the pair, on both members' pages. The panel sends codes;
   they are worded here, each with what to do about it. */
const foState = st => ({ ready: ["tg-ok", "check", T("fo|Ready")], syncing: ["tg-busy", "clock", T("fo|Syncing")],
  needs_vault: ["tg-pending", "key", T("fo|Waiting for the vault")], offline: ["tg-off", "info", T("fo|Not reporting")] })[st]
  || ["tg-warn", "warn", T("fo|Needs attention")];        // "problem", and any state this build does not know
// A failover node's copy in place of "None" (operator, 2026-11-16: an empty-looking copy read as a fault): the peers it HOLDS,
// from its own report — every target names the primary. None held (or not a copy): null, and "None" stays, the truth then.
// The pair's state as node `nid` shows it: the failover node not reporting ("offline" — failover_view reads B's liveness
// only) is a lost cover on the primary, so it reads as needing attention there (warn tag, red mark), and stays the stale
// grey on the failover node itself, whose card already reads stale (operator, 2026-11-17). One rule for the mark and the
// page tag (verify F6).
// Its server being worked on: it is on its way back, not lost cover.
const foLook = (fo, nid) => (fo.state === "offline" || fo.state === "problem") && nodeWork(fo.failover) ? foState("syncing") : fo.state === "offline" && nid !== fo.failover ? ["tg-warn", "warn", foState("offline")[2]] : foState(fo.state);
// the tone from foState's own tag class — one table of the pair's states (review F2); never a bare .bad (an invalid field's outline)
const FO_TONE = { "tg-ok": "fo-ok", "tg-busy": "fo-wait", "tg-pending": "fo-wait", "tg-off": "fo-off" };
// The pair mark beside a node's name on the Nodes list and the overview (operator, 2026-11-16): one glyph, two slabs — the
// solid one is THIS node, the dashed one its twin, so a primary's is solid on the left and a failover node's on the right.
// Green while the pair is ready; amber while it catches up or waits for the vault; red when it needs attention — on the
// primary, that includes its failover node not reporting; grey on the failover node's own mark then (foLook). The
// bubble (hover, or a tap on a phone — the tap never opens the card under it) says who the twin is.
export function FoMark({ n }) {
  const fo = n && n.failover;
  if (!fo || !fo.primary || !fo.failover) return null;
  const isB = n.id === fo.failover, an = Store.nodeName(fo.primary), bn = Store.nodeName(fo.failover);
  const [cls, , label] = foLook(fo, n.id), tone = FO_TONE[cls] || "fo-bad";   // one lookup a render (F13)
  const head = isB ? T("Failover node of {v1}", { v1: an }) : T("Has a failover node: {v1}", { v1: bn });   // the label and the heading, one string (F3)
  const slab = (x, me) => me ? html`<rect x=${x} y="5" width="8" height="14" rx="1.6" fill="currentColor" fill-opacity=".3"/>`
    : html`<rect x=${x} y="5" width="8" height="14" rx="1.6" stroke-dasharray="2.2 2"/>`;
  const glyph = html`<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true">${slab(3, !isB)}${slab(13, isB)}</svg>`;
  return html`<${Popover} cls=${"fo-mark " + tone} popCls="netroute-bub fo-bub" trigger=${html`<span class="fo-mark-g" role="img"
      aria-label=${head}>${glyph}</span>`}>
    <div class="fo-bub-h">${head}</div>
    <div>${isB ? T("A read-only copy of {v1}. If {v1} goes down, point its domain here.", { v1: an })
      : T("{v1} keeps a live copy of this node. If this node goes down, point its domain at {v1}.", { v1: bn })}</div>
    <div class=${"fo-bub-st " + tone}>${T("Copy's state: {v1}", { v1: label })}</div>
    ${fo.primary_live || fo.state === "offline" || nodeWork(fo.primary) ? null : (() => { const k = foServingOn(fo.primary, fo.failover);   // the primary down, the failover node up
      return html`<div class="fo-bub-sv">${k ? T("{v1} is serving {v2}'s clients — online there now: {v3}.", { v1: bn, v2: an, v3: plural(k, "device") })
        : T("{v1} is not reporting. Point its domain at {v2} so its clients reconnect there.", { v1: an, v2: bn })}</div>`; })()}
  <//>`;
}
function FailoverTag({ fo, nid }) {
  const [cls, icon, label] = foLook(fo, nid);
  return html`<${StatusTag} cls=${cls} icon=${icon} label=${T("Failover · {v1}", { v1: label })}
    title=${T("{v1} keeps a live copy of {v2}", { v1: Store.nodeName(fo.failover), v2: Store.nodeName(fo.primary) })}/>`;
}
// a turn proxy's followed fields as its sheet names them (§12.7 R2: listen, connect, params)
const foTpField = k => ({ listen: T("listen address"), connect: T("forwards to"), params: T("server parameters") })[k] || k;
function foWhy(r, bn, an) {
  const iface = !r.kind || r.kind === "iface";
  switch (r.why) {
    case "no_turn": return T("{v1} can't run turn proxies — turn-proxy management is off there, or there is no build for its CPU", { v1: bn });
    case "name_taken": return T("{v1} has a mesh link by this name, so it is not copied there — its clients have only {v2}", { v1: bn, v2: an });
    case "primary_no_key": return T("the panel holds no confirmed key of {v1}'s for it yet, so the copy on {v2} can't be checked", { v1: an, v2: bn });
    case "no_copy": return T("not on {v1} yet — a copy needs its key in the vault; if this stays, set up or unlock the vault", { v1: bn });
    case "awaiting_key": return T("waiting for its key — unlock the vault in this browser to hand it over");
    case "creating": return T("being created on {v1}", { v1: bn });
    // A's device exit on the failover node (FAILOVER-PLAN §14.3): one B cannot run until it has its own config — a provider's
    // key works on one box only; a dial-in needs the router to dial B as well. Said on both members' cards, as ip_dial is.
    case "exit_unfilled": return r.dialin
      ? T("{v1} needs its own dial-in for this exit — create it in {v1}'s exits, and add the router-side settings it shows to the router", { v1: bn })
      : T("{v1} needs its own config for this exit — a provider's key works on one server only: add a second config from the provider in {v1}'s exits", { v1: bn });
    case "exit_down": return r.err ? T("down on {v1}: {v2}", { v1: bn, v2: r.err }) : T("down on {v1}", { v1: bn });
    case "awg": return T("needs AmneziaWG 3.1 on {v1} — update that node", { v1: bn });
    case "down": return iface ? T("down on {v1} — it is being brought back", { v1: bn }) : T("not running on {v1} — its logs there say why", { v1: bn });
    case "key": return r.resync ? T("{v1} runs it with a different key — re-sync it", { v1: bn })
      : T("{v1} runs it with a different key, and the vault the panel holds can't rebuild {v2}'s — unlock or set up the vault", { v1: bn, v2: an });
    case "subnet": return T("{v1} runs it on a different subnet — re-sync it", { v1: bn });
    case "drift": return r.kind === "turn"
      ? T("being brought in line with {v1}: {v2}", { v1: an, v2: (r.keys || []).map(foTpField).join(", ") })   // the follow is on its way
      : T("changed by hand on {v1}'s server: {v2} — put {v3}'s back", { v1: bn, v2: (r.keys || []).map(ifFieldLabel).join(", "), v3: an });
    case "firewall": return T("UDP {v1} is outside {v2}'s declared firewall range — clients can't reach it there", { v1: r.port, v2: bn });
    case "peers": return T("{v1} still to copy", { v1: plural(r.n || 0, "device") });
    case "port": return T("its port is still changing");
    // the fix differs by kind (review F1): an interface's clients dial its endpoint; a server's or proxy's dial its listen address
    case "ip_dial": return r.via   // a proxy on every address, dialled at the interface it forwards to: that endpoint (F8)
      ? T("its clients dial {v1}, the endpoint of {v2} — an IP address, so a domain change can't move them to {v3}. Give {v2} a domain as its endpoint on {v4}.", { v1: r.host, v2: r.via, v3: bn, v4: an })
      : r.host
      ? (iface ? T("its clients dial {v1}, an IP address — a domain change can't move them to {v2}. Give the interface a domain as its endpoint on {v3}.", { v1: r.host, v2: bn, v3: an })
               : T("its clients dial {v1}, an IP address — a domain change can't move them to {v2}. Give it a domain to listen on, on {v3}.", { v1: r.host, v2: bn, v3: an }))
      : (iface ? T("its clients have no domain to dial — a domain change can't move them to {v1}. Give the interface a domain as its endpoint on {v2}.", { v1: bn, v2: an })
               : T("its clients have no domain to dial — a domain change can't move them to {v1}. Give it a domain to listen on, on {v2}.", { v1: bn, v2: an }));
    default: return r.why;
  }
}
// a drift row's repair: re-assert the record — on a failover node, its primary's value. Never the key: that is Re-sync's
const foPutKeys = r => (r.keys || []).filter(k => k !== "public_key");
let _foPutting = false;
async function foPutBack(b, r) {
  if (_foPutting) return; _foPutting = true;
  try {
    for (const k of foPutKeys(r)) {
      const res = await api.ifaceRestore({ node: b, iface: r.iface, key: k });
      if (!res.ok) return toast(srvText(res) || T("Failed"), "err");
    }
    toast(T("Restoring the panel value on the next sync."), "ok"); Store.poll().catch(() => {});
  } catch (_) { toast(T("Failed"), "err"); }
  finally { _foPutting = false; }
}
function FailoverPanel({ nrec }) {
  const fo = nrec.failover;
  const a = fo.primary, b = fo.failover, an = Store.nodeName(a), bn = Store.nodeName(b);
  const isB = nrec.id === b;
  const bRec = (Store.nodes || []).find(n => n.id === b) || {};
  const bLive = fo.state !== "offline";
  // the primary down and the failover node up: how many of its devices are online there — the repoint took (foServingOn)
  const serving = !fo.primary_live && bLive ? foServingOn(a, b) : 0;
  const waiting = (fo.rows || []).some(r => r.why === "awaiting_key");
  const unlock = async () => {
    const ok = await ensureVaultUnlocked({ always: true, title: T("Unlock to hand over the keys"),
      reason: T("{v1} is waiting for {v2}'s keys. They are sealed to your vault: unlock it, and this browser re-seals each key to {v1} — the panel never sees one.", { v1: bn, v2: an }),
      consequence: T("{v1} keeps waiting, and serves nobody on those copies until the vault is unlocked here.", { v1: bn }) });
    if (!ok) return;
    // a pass that ran while the vault was locked, or before B listed the interface, marked it tried: the press asks again
    ifaceKeyRetry(b); ifaceKeyAutoRestore(); toast(T("Handing the keys to {v1}…", { v1: bn }), "ok");
  };
  // the address to point the domain at: a public one B reports (never a private, CGNAT or link-local one), else none named
  const bAddr = (bRec.ips || []).find(ip => ip && !isPrivIp(ip) && !/^(fe80|fd|fc|::1)/i.test(ip)) || "";
  // each row names its copy as that copy's own page does — a server or a proxy behind its kind's tag (§12.5)
  const rows = (fo.rows || []).map(r => html`<div class="ifrow"><span class="l"><${FoCopy} node=${a} kind=${r.kind} name=${r.iface}/></span><span class="r">${foWhy(r, bn, an)}${r.why === "drift" && (!r.kind || r.kind === "iface") && bLive && foPutKeys(r).length
    ? html` <button class="btn btn-mini" style="margin-left:6px" onClick=${() => foPutBack(b, r)}>${T("Put back")}</button>` : null}</span></div>`);
  // B's own turn proxies — or a copy of one A no longer runs: the mirror never removes a proxy (§12.7 R2), the operator
  // does, here; the panel allows exactly these on B (_fo_turn_b_own)
  const tpDel = svc => openModal(html`<${DeleteTurnSheet} node=${b} service=${svc} label=${foCopyText(b, "turn", svc)}/>`);
  const probs = (fo.problems || []).map(p => p.kind === "unmanaged_turn"
    ? html`<div class="ifrow ifrow-stack"><span class="l">${T("{v1} runs turn proxies {v2} doesn't — remove the ones nothing on {v1} needs", { v1: bn, v2: an })}</span>
        <span class="r fo-own">${(p.services || []).map(svc => html`<span class="fo-own-row"><${FoCopy} node=${b} kind="turn" name=${svc}/>${bLive
          ? html`<button class="btn btn-mini danger" onClick=${() => tpDel(svc)}><${Ic} i="trash"/> ${T("Remove")}</button>` : null}</span>`)}</span></div>`
    : html`<div class="ifrow ifrow-stack"><span class="l">${p.kind === "cmd_errors"
    ? T("{v1} reports commands that failed — its page says which", { v1: bn })
    : T("{v1} runs interfaces or servers the panel doesn't manage — remove them on that server", { v1: bn })}</span><span class="r">${(p.ifaces || []).join(", ")}</span></div>`);
  const actions = html`<div class="panel-tools">
    ${waiting ? html`<button class="btn btn-mini" onClick=${unlock}><${Ic} i="key"/> ${T("Unlock vault")}</button>` : null}
    ${fo.resync ? html`<button class="btn btn-mini" style="margin-left:9px" onClick=${() => openFailoverResync(bRec)}><${Ic} i="refresh"/> ${T("Re-sync")}</button>` : null}
    ${isB ? html`<button class="btn btn-mini" style="margin-left:9px" onClick=${() => openFailoverDetach(nrec)}>${T("Detach")}</button>` : null}
  </div>`;
  return html`<${Panel} icon="shield" title=${T("Failover")} actions=${actions}>
    <p class="hint" style="margin:0 0 10px">${isB
      ? T("This node is a read-only copy of {v1}: the same interfaces, WDTT and csqtt servers, turn proxies, keys, ports and devices. Change settings on {v1}; they follow here.", { v1: an })
      : T("{v1} keeps a live copy of this node: the same interfaces, WDTT and csqtt servers, turn proxies, keys, ports and devices. If this node goes down, point its domain at {v1} and clients reconnect there.", { v1: bn })}
      ${/* who serves, while both report — with A down the notice below says what to do, and the planner's pick would name A */""}
      ${fo.primary_live && bLive ? " " + T("Serving now: {v1}.", { v1: fo.serving === b ? bn : an }) : ""}</p>
    ${fo.primary_live || eitherWork(a, b) ? null : bLive && serving ? html`<div class="notice ok"><${Ic} i="check"/><span>${T("{v1} is not reporting; {v2} is serving its clients — online there now: {v3}.", { v1: an, v2: bn, v3: plural(serving, "device") })}</span></div>`
      : bLive ? html`<div class="notice warn"><${Ic} i="warn"/><span>${bAddr
      ? T("{v1} is not reporting. Point its domain at {v2} ({v3}) so its clients reconnect there.", { v1: an, v2: bn, v3: bAddr })
      : T("{v1} is not reporting. Point its domain at {v2} so its clients reconnect there.", { v1: an, v2: bn })}</span></div>`
      : html`<div class="notice danger"><${Ic} i="err"/><span>${T("Neither {v1} nor {v2} is reporting — bring one of them back before you move the domain.", { v1: an, v2: bn })}</span></div>`}
    ${rows.length || probs.length ? html`<div class="ifcard-rows">${rows}${probs}</div>` : null}
  <//>`;
}
export function NodeHealthPanel({ name, nrec }) {
  const [range, setRange] = useState("live");
  // A phone: the three meters, live — no range and no chart (MOBILE-PLAN hook 4)
  if (isMobile()) return html`<${Panel} icon="activity" title=${T("Health")} tone="online" actions=${html`<span class="faint">${T("range|live")}</span>`}>
    <${HealthAlerts} health=${nrec.health} work=${nrec.work}/><${HealthMeters} health=${nrec.health}/><//>`;
  const removing = nrec.removing ? html`<span class="nstat removing"><${Ic} i="trash"/> ${T("tag|flagged for removal")}</span><button class="btn btn-mini" style="margin-left:9px" title=${T("Cancel removal — keep this node")} onClick=${() => unflagNode(nrec)}>${T("Cancel")}</button>` : null;
  const actions = html`<div class="panel-tools">${removing}${nrec.health_history ? html`<${RangeTabs} range=${range} setRange=${setRange}/>` : null}</div>`;
  return html`<${Panel} icon="activity" title=${T("Health")} tone="online" actions=${actions}>
    <${HealthAlerts} health=${nrec.health} work=${nrec.work}/>
    ${nrec.health_history
      ? html`<${RangedHistory} node=${name} kind="cpu" live=${nrec.health_history} liveFine=${nrec.health_live} h=${52} head=${html`<${HealthMeters} health=${nrec.health}/>`} range=${range} setRange=${setRange}/>`
      : html`<${HealthMeters} health=${nrec.health}/>`}
  <//>`;
}
export function NodeThroughput({ name, nrec }) {
  const [peers, setPeers] = useState(true);
  const [mesh, setMesh] = useState(true);
  const [range, setRange] = useState("live");
  // a phone draws the same chart, range and Peers / Mesh switch as a desktop and an interface's page (operator, 2026-10-29)
  const togP = () => { if (peers && !mesh) { setPeers(false); setMesh(true); } else setPeers(!peers); };
  const togM = () => { if (mesh && !peers) { setMesh(false); setPeers(true); } else setMesh(!mesh); };
  // Peers/Mesh sits on the LEFT (as the header's `lead`, right after the title); the range picker stays on the right.
  const lead = html`<div class="dcard-traf hdr-lead">
    <button class=${"tbadge peers" + (peers ? " on" : "")} onClick=${togP} title=${peers ? T("Hide device traffic") : T("Show device traffic")}>${T("Devices")}</button>
    <button class=${"tbadge mesh" + (mesh ? " on" : "")} onClick=${togM} title=${mesh ? T("Hide mesh (node-to-node relay) traffic") : T("Show mesh (node-to-node relay) traffic")}>${T("Mesh")}</button>
  </div>`;
  return html`<${Panel} icon="gauge" title=${T("Throughput")} lead=${lead} actions=${html`<${RangeTabs} range=${range} setRange=${setRange}/>`}>
    <${RangedHistory} node=${name} kind="throughput" live=${nrec.health_history} liveFine=${nrec.health_live} h=${72} traf=${{ peers, mesh }} range=${range} setRange=${setRange}/>
  <//>`;
}

// Per-node health: CPU / Memory / Disk on one row (each a third), with the CPU-load history
// charted below. `history=false` omits the inline chart (node detail uses RangedHistory instead).
// The CPU/Memory/Disk meter row — reused standalone (as the head of the node-detail Health
// chart row) and inside NodeHealth (overview cards).
export function healthCols(health) {
  const cols = [];
  const ncpu = health.ncpu || 1;
  const l1 = Array.isArray(health.load) ? (health.load[0] || 0) : null;
  const loadTxt = () => l1.toFixed(2) + " / " + ncpu + " " + cpuNamePl(health, ncpu);
  if (typeof health.cpu_pct === "number") {
    // Only bounded percentages get a bar. Load is unbounded and system-wide, so a bar clamped at 100%
    // would erase the one thing load adds over utilization: how DEEP the run queue is (util reads 100%
    // at load 1.0 and at load 8.0 alike). It lives as a plain number in the CPU hover bubble instead.
    cols.push({ label: T("CPU"), heat: true, cpu: true, pct: health.cpu_pct, text: Math.round(health.cpu_pct) + "%" });
  } else if (l1 !== null) {
    cols.push({ label: T("CPU load"), heat: true, pct: l1 / ncpu * 100, text: loadTxt() });   // older swg-noded: no cpu_pct, load-per-core as before
  }
  const m = health.mem;
  if (m && m.total) cols.push({ label: T("Memory"), pct: m.used / m.total * 100, text: fmtBytes(m.used) + " / " + fmtBytes(m.total) });
  const d0 = (health.disk || [])[0];
  if (d0 && d0.total) cols.push({ label: T("Disk"), pct: d0.used / d0.total * 100, text: fmtBytes(d0.used) + " / " + fmtBytes(d0.total) });
  return cols;
}
export function HealthMeters({ health }) {
  return html`<div class="health-cols">${healthCols(health).map(c => {
    const p = Math.min(100, Math.max(0, c.pct || 0));
    const heat = !!c.heat;                               // CPU bar+number: continuous green→red, like the graph
    const col = heat ? cpuColor(c.pct) : null;          // uncapped pct → an old node's overloaded load-per-core reads full red
    const body = html`<div class="hcol">
      <div class="hcol-top"><span class="hcol-l">${c.label}</span><span class="hcol-v" style=${col ? "color:" + col : ""}>${c.text}${c.cpu ? html`<${CpuWarnIc} health=${health}/>` : null}</span></div>
      <div class="hm-bar"><i class=${"hm-fill" + (heat ? "" : " " + htone(p))} style=${"width:" + p + "%" + (col ? ";background:" + col : "")}></i></div>
    </div>`;
    // the whole CPU meter (number + bar) is the hover target, saturated or not
    return c.cpu ? html`<${CpuPop} health=${health} trigger=${body}/>` : body;
  })}</div>`;
}
export function HealthAlerts({ health, work }) {
  const alerts = healthAlerts(health, work);
  return alerts.length ? html`<div class="halerts">${alerts.map(a => html`<span class=${"halert " + a.sev}><${Ic} i="warn"/> ${a.msg}</span>`)}</div>` : null;
}
export function NodeHealth({ health, node, compact, history, range, nodeHist }) {
  if (!health) return compact ? null : html`<div class="hint" style="margin:2px">${T("No health data reported yet.")}</div>`;
  const hh = (node && (Store.nodes || []).find(n => n.id === node) || {}).health_history || null;  // server-side RRD (node = id)
  // CPU history follows the dashboard range. `range` here is the range the passed nodeHist is FOR (the Overview passes
  // rangeHist.range) — it LAGS the just-clicked range while a fetch is in flight, so the chart keeps showing the last
  // loaded range's data until the new one lands (no flick to empty or to live).
  const useRanged = range && range !== "live" && nodeHist && Array.isArray(nodeHist.cpu) && nodeHist.cpu.some(x => x != null);
  const liveCpu = (hh && Array.isArray(hh.cpu) && hh.cpu.length > 1) ? hh.cpu : null;
  const cpuHist = useRanged ? nodeHist.cpu : liveCpu;
  const cpuTimes = useRanged ? nodeHist.t : (hh ? hh.t : null);
  // a custom window's axis holds its buckets (the node-history reply's `axis`), the same as the Overview's throughput chart
  const cpuRange = useRanged ? range : "live", cpuCap = useRanged ? (RANGE_CAP[range] || axisCap(nodeHist.axis) || 0) : 0;
  const showHist = history !== false && !!cpuHist;
  return html`<div class="health">
    <${HealthAlerts} health=${health} work=${nodeWork(node)}/>
    <${HealthMeters} health=${health}/>
    ${showHist ? html`<div class="health-hist">
      <span class="hist-cap">${T("CPU history")}</span>
      <${MiniArea} points=${cpuHist} h=${compact ? 36 : 52} times=${cpuTimes} range=${cpuRange} cap=${cpuCap}/>
    </div>` : null}
  </div>`;
}

export let hostUpdating = false;                 // once Update is clicked, lock the header pill into "updating"
export let hostUpdRepairing = false;             // that update was a REPAIR (triggered while up to date) → pill says "repairing…"
export let pendingUpdateDone = null;             // [from,to] of a panel version bump, held until the WHOLE host update finishes (a master's panel restarts mid-update, before the node phase — don't pop the "updated" dialog yet)
// the circular-arrow glyph (same as the check icon), spun in yellow while an update runs
export const UPD_SPIN_SVG = `<svg class="updspin" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v4h-4"/></svg>`;
export const WARN_SVG = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.7 18-8-14a2 2 0 0 0-3.4 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>`;
export const X_SVG = `<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>`;
export const CHECK_SVG = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>`;
export const INFO_SVG = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>`;
// The App header drives this from the poll: an imported binding is read-only, so the version-bump
// bookkeeping goes through setters rather than assignment at a distance.
export function noteHostUpdateDone(from, to) { hostUpdating = false; pendingUpdateDone = [from, to]; }
export function setSeenPanelVer(v) { seenPanelVer = v; }
export function takePendingUpdateDone() { const u = pendingUpdateDone; pendingUpdateDone = null; return u; }

export function setHostUpdating() {
  hostUpdating = true;
  hostUpdRepairing = !Store.panelOutdated;   // up to date when triggered ⇒ it's a repair (Fix / re-run), not a version update
  const slot = $("#updslot");
  if (slot) slot.innerHTML = `<span class="livepill upd-busy">${esc(hostUpdRepairing ? T("repairing…") : T("updating…"))} ${UPD_SPIN_SVG}</span>`;
  Store.apply();   // re-render the whole SPA so a co-located (local) node tile flips at the SAME instant, not on the next poll
}
export let seenPanelVer = null;   // detect the panel coming back on a new version (after an update), to prompt a hard reload
export function openUpdateDone(from, to) {
  openModal(html`<${Sheet} title=${T("Panel updated")}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-primary" onClick=${() => location.reload()}>${T("Reload now")}</button></>`}>
    <div class="updone">
      <p>${updatedFromTo(from, to)}</p>
      <p>${T("To be sure every change takes effect, give the panel a hard reload — it drops the cached app so the new version loads cleanly.")}</p>
      <p class="updone-hint">${T("Press")} <kbd>Ctrl</kbd><kbd>Shift</kbd><kbd>R</kbd></p>
    </div>
  <//>`);
}
// One consistent update modal for both a node and the panel header: the full (third-party-included) command to
// run by hand, plus an "Update now" button that kicks off the automatic swg-only update.
// `declarative` is not a styling flag here. The command in this dialog is shown BEFORE anything is
// clicked, and on a host whose installation comes from its configuration the bootstrap one-liner is
// not merely inert: it appears to work, writes into /opt, and leaves an install the configuration
// cannot see. So the command comes from the server (env.update_cmd) and the surrounding prose says
// what an update actually is there. `auto` says whether "Update now" can do anything at all.
export function openUpdateModal({ title, side, onConfirm, declarative, cmd, auto }) {
  // `cmd` undefined = "no opinion, use the default"; cmd === "" = "there is no command I can honestly
  // print here", which is not the same thing and must not fall back to the bootstrap one.
  const full = cmd === undefined ? bootCmd("update") : cmd;   // the sudo-rs-safe one-liner, built in one place
  const go = async () => { closeModal(); await onConfirm(); };
  openModal(html`<${Sheet} title=${title}
    foot=${declarative && !auto
      ? footRow({ onCancel: closeModal, cancelLabel: T("Close") })
      : footRow({ onCancel: closeModal, onAction: go, action: T("Update now") })}>
    <div class="iface-intro" style="font-size:14px;line-height:1.55"><div>${declarative ? declUpdateIntro(side, !!full) : fullUpdateIntro(side)}</div></div>
    ${full ? html`<div class="field"><div class="ipk-field"><span class="ipk-val" style="text-align:left">${full}</span><button class="copybtn" onClick=${() => copy(full, T("Command copied"))}><${Ic} i="copy"/></button></div></div>` : null}
    <div class="iface-intro" style="font-size:14px;line-height:1.55;margin-top:26px;margin-bottom:2px"><div>${declarative ? declAutoIntro(auto) : autoUpdateIntro(side)}</div></div>
  <//>`);
}
export function updateNode(n) {
  // The panel knows this node is declaratively managed, and knows from `update_auto` whether its
  // Update button can do anything — but it does NOT know its flake ref, so the command is the
  // generic one its own daemon names when it refuses. A declarative node whose platform we cannot
  // name gets no command block at all rather than the bootstrap one, which on such a host appears
  // to work and leaves an install the configuration cannot see.
  const cmd = n.declarative ? (n.platform === "nixos" ? "sudo nixos-rebuild switch" : "") : undefined;
  openUpdateModal({
    title: T("Update {name}", { name: n.name }), side: T("node's"),
    declarative: !!n.declarative, cmd, auto: n.update_auto !== false,
    onConfirm: async () => {
      const r = await api.nodeSelfUpdate({ node: n.id });
      if (!r.ok) return toast(srvText(r) || T("Failed to request update."), "err");
      if (r.data && r.data.manual) return toast(srvText(r) || T("This node can't be updated from the panel — run the command shown in the dialog on the box."), "err");
      await Store.poll(); toast(T("Update requested — applies on the node's next sync."), "ok");
    },
  });
}
export function updateHost() {
  const env = Store.env || {};
  openUpdateModal({
    title: T("Update this server"), side: T("panel's"),
    declarative: !!env.declarative, cmd: env.update_cmd, auto: !!env.update_auto,
    onConfirm: async () => {
      const r = await api.hostUpdate();
      if (!r.ok) return toast(srvText(r) || T("Failed to start update."), "err");
      if (r.data && r.data.manual) return toast(T("Automatic update isn't wired on this install — run the command shown in the dialog on the host."), "err");
      setHostUpdating();
      // The panel now fans the update out to every node that can take it, so SAY so — an operator
      // told only about the panel has no reason to think the fleet moved, and would go and press
      // Update on each node by hand.
      const _n = ((r.data || {}).nodes || {}).started || [];
      toast(_n.length
        // ⚠️ THE COUNT IS IN PARENTHESES — a count can never be the subject of a verb that will not
        // inflect for it. «1 нода обновятся» is wrong for exactly 1, the same shape as 091ac8e's
        // «1 пир получат»; the subject is "the nodes", the number sits beside it.
        ? T("Update started — the panel will restart shortly. The nodes ({v1}) follow on their next sync.", { v1: plural(_n.length, "node") })
        : T("Update started — the panel will restart shortly."), "ok");
    },
  });
}
export async function checkForUpdate(e, nodeId) {
  const btn = e && e.currentTarget;                  // spin + cyan it while we poll, so it reads as "searching"
  if (btn) btn.classList.add("checking");
  if (!nodeId) { Store.hostChecking = true; Store.apply(); }   // panel-header check → show a "checking…" pill
  try {
    const r = await api.checkUpdate();
    await Store.poll();
    if (!r.ok) toast(srvText(r) || T("Couldn't check for updates."), "err");
    // The panel now says WHY it could not reach the repo — no DNS, an unverifiable certificate, a reset, a
    // rate limit — because the bare sentence was a dead end: it named no cause and left nothing behind, so a
    // panel being supported from the outside could not be diagnosed at all. The generic line stays as the
    // fallback for a panel too old to send a reason.
    else if (r.data && !r.data.checked) toast(r.data.why_key ? T(r.data.why_key, srvVars(r.data.why_vars))
                                                             : T("Couldn't reach the repo to check for updates."), "err");
    else if (nodeId) {                               // invoked from a NODE header → show the result THERE, not on the panel header
      const n = (Store.nodes || []).find(x => x.id === nodeId);   // outdated → its "update node" button appears; up-to-date → flash on the node row
      if (!(n && n.outdated)) { Store.nodeUpdFlash = { id: nodeId, until: Date.now() + 5000 }; Store.apply(); setTimeout(() => Store.apply(), 5100); }
    }
    else if (r.data && r.data.panel_outdated) toast(T("Update available — v{ver}", { ver: r.data.latest_remote }), "ok");
    else if (serviceIssues().some(i => i.fix !== false)) toast(T("{v1} can be repaired — click “Fix”", { v1: plural(serviceIssues().filter(i => i.fix !== false).length, "issue") }), "ok");   // up to date, but self-heals are pending
    else { Store.updFlash = Date.now() + 15000; Store.apply(); setTimeout(() => Store.apply(), 15100); }   // panel up to date + healthy → T("up to date") pill (clickable to re-run/repair) for 15s
  } finally { if (btn) btn.classList.remove("checking"); if (!nodeId) { Store.hostChecking = false; Store.apply(); } }
}
// ⚠️ TOUCH HAS NO MOUSEOUT, AND THESE BUBBLES ONLY HID ON ONE. On a phone the tap that opens the
// update badge can never be undone: the bubble is body-level and covers the update modal, and the
// only way out — a tap elsewhere — lands on the sheet's own backdrop, which closes the MODAL and
// leaves you with neither. So the topmost layer must CONSUME the dismissing tap: hide the bubble and
// swallow the click that follows it, so whatever is underneath survives to be used.
// Returns a detach function; every caller must run it when the bubble goes away, or the listener
// outlives the element it was guarding.
function dismissOnOutsideTap(el, anchor, hide) {
  const onDown = ev => {
    if (el.contains(ev.target) || (anchor && anchor.contains(ev.target))) return;
    hide();
    // pointerdown is not what the overlay listens to — eat the click it precedes, exactly once, and
    // never leave that armed (a pointerdown with no click, e.g. a scroll, must not swallow the next one).
    const eat = e2 => { e2.stopPropagation(); e2.preventDefault(); };
    document.addEventListener("click", eat, true);
    setTimeout(() => document.removeEventListener("click", eat, true), 350);
  };
  document.addEventListener("pointerdown", onDown, true);
  return () => document.removeEventListener("pointerdown", onDown, true);
}
/* The bubble IS the caption, so nothing else may caption the same hover. A `title=` anywhere on the hover
   path — the anchor, anything inside it, or any wrapper AROUND it — makes the browser raise its own tooltip a
   second later, unstyled, on top of a bubble that already says strictly more. Two captions for one gesture.
   Park them while the bubble is up and put them back on drop, so the tooltip still names the control for AT
   and for any hover that produces no bubble at all.

   This is the non-Preact twin of useNoNativeTitle in js/ui.js — same rule, same three places to look; these
   header widgets are innerHTML-driven and have no ref/effect to hang it on. Keep the two in step. */
function parkTitles(anchor) {
  const parked = [];
  const park = el => {
    if (el && el.hasAttribute && el.hasAttribute("title")) { parked.push([el, el.getAttribute("title")]); el.removeAttribute("title"); }
  };
  for (let el = anchor; el && el !== document.body; el = el.parentElement) park(el);
  anchor.querySelectorAll("[title]").forEach(park);
  return () => parked.forEach(([el, v]) => { try { el.setAttribute("title", v); } catch (_) { /* gone with a re-render */ } });
}
// Rich hover bubble for the innerHTML header update widget (no Preact there) — right-aligned under the anchor;
// contentFn() returns HTML (empty string → no bubble). Replaces the plain title= tooltip.
export function hostHoverBubble(anchor, contentFn, onAction) {
  // A phone has no hover: the tap that opens the badge's own sheet would also raise this bubble over it (MOBILE-PLAN hook 1).
  if (isMobile()) return;
  // SINGLETON, self-hiding bubble. The header is innerHTML-driven and re-renders every poll, replacing `anchor` —
  // so the anchor's own mouseleave can't be trusted to clean up. Guard against orphans (remove any stray bubble
  // before showing) and hide when the pointer leaves the BUBBLE too, so it never gets stuck or stacks a glow.
  let bub = null, t = null, detach = null, untitle = null;
  const drop = () => { if (untitle) { untitle(); untitle = null; } if (detach) { detach(); detach = null; } if (bub) { bub.remove(); bub = null; } };
  const hide = () => {                                   // a poll re-render removes the anchor → its mouseleave fires; if the
    if (bub && bub.matches(":hover")) { later(); return; }   // pointer is actually over the BUBBLE, keep it (don't vanish mid-read)
    clearTimeout(t); drop();
  };
  const later = () => { clearTimeout(t); t = setTimeout(hide, 140); };   // grace to travel between anchor and bubble
  const show = () => {
    clearTimeout(t);
    if (bub && bub.isConnected) return;                                   // already showing → don't stack
    document.querySelectorAll(".hostupd-bub").forEach(x => x.remove());   // kill any orphan left by a re-render
    // `repaint`: a content function that loads what it shows (the update bubble's changelog) calls it when that lands
    const bind = () => { if (onAction && bub) bub.querySelectorAll(".hub-act").forEach(b => b.addEventListener("click", ev => {
      ev.stopPropagation(); ev.preventDefault(); clearTimeout(t); drop(); onAction(); })); };
    const repaint = () => { if (!bub || !bub.isConnected) return; const h = contentFn(repaint); if (h) { bub.innerHTML = h; bind(); } };
    const inner = contentFn(repaint); if (!inner) return;   // no bubble → the anchor keeps its own tooltip
    untitle = parkTitles(anchor);
    bub = document.createElement("div");
    bub.className = "deppop hostupd-bub";
    bub.innerHTML = inner;
    document.body.appendChild(bub);
    const r = anchor.getBoundingClientRect();
    bub.style.top = Math.round(r.bottom + 8) + "px";
    bub.style.left = Math.round(r.right) + "px";
    bub.style.transform = "translateX(-100%)";   // right edge aligns under the button
    bub.addEventListener("mouseenter", () => clearTimeout(t));
    bub.addEventListener("mouseleave", later);
    // the in-bubble primary action (e.g. Update) — the whole point on touch, where the anchor's own
    // click is unreachable once the bubble covers it
    bind();
    detach = dismissOnOutsideTap(bub, anchor, () => { clearTimeout(t); drop(); });
  };
  anchor.addEventListener("mouseenter", show);
  anchor.addEventListener("mouseleave", later);
  // Clicking the anchor takes the action the bubble was previewing — and usually opens a sheet over it. The
  // anchor is then behind an overlay, so it never gets the mouseleave that would hide the bubble, and
  // dismissOnOutsideTap does not fire for a tap on the anchor itself: the bubble hung above the sheet until
  // the next re-render. Dropping it here closes that for every header badge.
  anchor.addEventListener("click", () => { clearTimeout(t); drop(); });
}
// Panel-version changelog bubble — an EXACT copy of the update-to-version hover bubble (same .hub-* markup + the same
// self-hiding, hover-safe singleton mechanism, so it stays open while the pointer is over it), plus ‹ older / › newer
// buttons to browse releases. Changelog fetched once and cached.
// ⚠️ THIS USED TO BE FETCHED ONCE PER PAGE LOAD AND NEVER AGAIN. `if (!_changelogCache) fetch()` meant
// that whatever text was live when you first opened the bubble was the text you saw for the rest of the
// session — so a changelog published wrong and then corrected stayed wrong until a hard reload, which
// looks exactly like "the panel only ever pulled once". A short TTL fixes it at no cost: the refetch is
// one request to OUR OWN panel (which does its own ~1h upstream caching), and only when an operator
// actually opens the bubble. Nothing polls in the background.
const CHANGELOG_TTL = 5 * 60 * 1000;
const CHANGELOG_WANT_RETRY = 30 * 1000;   // a copy without the badge's version is asked for again at most this often
let _changelogCache = null;   // {entries:[{version,date,notes[]}], current}
let _changelogAt = 0;         // when it was fetched — stale after CHANGELOG_TTL
let _changelogIdx = 0;
let _changelogReq = null;     // the request in flight — both bubbles share it
// ONE loader for both bubbles. `want` = the version on the update badge: a cached copy that lacks it is fetched again
// (the panel then asks GitHub again too), so a changelog read before the CDN caught up is not what the bubble keeps
// showing. Resolves when the cache is as fresh as it is going to get.
export function loadChangelog(want) {
  const es = (_changelogCache && _changelogCache.entries) || [];
  const age = Date.now() - _changelogAt;
  const has = !want || es.some(e => e.version === want);
  if (_changelogCache && age <= CHANGELOG_TTL && (has || age < CHANGELOG_WANT_RETRY)) return Promise.resolve(_changelogCache);
  if (!_changelogReq) _changelogReq = api.changelog(want).then(res => {
    _changelogCache = (res && res.ok) ? res.data : (_changelogCache || { entries: [] });
    _changelogAt = Date.now();
    return _changelogCache;
  }).finally(() => { _changelogReq = null; });
  return _changelogReq;
}
// The entry for exactly this version, or null — the update bubble never shows "the newest entry" under a version it
// is not (that was 1.8.8's publish-day bug: the previous release's notes under the new version).
export const changelogEntry = (version) => ((_changelogCache && _changelogCache.entries) || []).find(e => e.version === version) || null;
export function versionHoverBubble(anchor) {
  if (isMobile()) return;   // the version is a line of the More sheet on a phone (MOBILE-PLAN hook 1)
  let bub = null, t = null, detach = null, untitle = null;
  const drop = () => { if (untitle) { untitle(); untitle = null; } if (detach) { detach(); detach = null; } if (bub) { bub.remove(); bub = null; } };
  const hide = () => { if (bub && bub.matches(":hover")) { later(); return; } clearTimeout(t); drop(); };
  const later = () => { clearTimeout(t); t = setTimeout(hide, 140); };
  const paint = () => {
    if (!bub) return;
    if (!_changelogCache) { bub.innerHTML = `<div class="hub-list"><div class="hub-row faint"><span class="hub-txt">${esc(T("Loading changelog…"))}</span></div></div>`; return; }
    const es = _changelogCache.entries || [];
    if (!es.length) { bub.innerHTML = `<div class="hub-h"><span class="hub-title">${esc(T("Changelog"))}</span></div><div class="hub-list"><div class="hub-row faint"><span class="hub-txt">${esc(T("No changelog available."))}</span></div></div>`; return; }
    _changelogIdx = Math.max(0, Math.min(_changelogIdx, es.length - 1));
    const e = es[_changelogIdx], cur = _changelogCache.current || "";
    bub.innerHTML = hubEntryHtml({
      titleHtml: `<b>${esc(e.version)}</b>${e.version === cur ? ` <span class="hub-cur">${esc(T("installed"))}</span>` : ""}`,
      date: e.date, notes: e.notes, nav: { older: _changelogIdx < es.length - 1, newer: _changelogIdx > 0 } });
    bub.querySelectorAll(".hub-nav").forEach(b => b.addEventListener("click", ev => { ev.stopPropagation(); if (b.disabled) return; _changelogIdx += (+b.dataset.nav); paint(); }));
  };
  const show = () => {
    clearTimeout(t);
    if (bub && bub.isConnected) return;
    document.querySelectorAll(".hostupd-bub.verbub").forEach(x => x.remove());   // kill any orphan from a header re-render
    untitle = parkTitles(anchor);
    bub = document.createElement("div"); bub.className = "deppop hostupd-bub verbub";
    document.body.appendChild(bub);
    const r = anchor.getBoundingClientRect();
    bub.style.top = Math.round(r.bottom + 8) + "px";
    bub.style.left = Math.round(r.left) + "px";
    bub.addEventListener("mouseenter", () => clearTimeout(t));
    bub.addEventListener("mouseleave", later);
    detach = dismissOnOutsideTap(bub, anchor, () => { clearTimeout(t); drop(); });   // see the note there — touch has no mouseout
    // Every open starts at the INSTALLED version — the cache may have been filled by the update bubble, which never sets this
    const atInstalled = () => { const i = ((_changelogCache || {}).entries || []).findIndex(x => x.version === ((_changelogCache || {}).current || ""));
      _changelogIdx = i >= 0 ? i : 0; };
    if (_changelogCache) atInstalled();
    paint();
    if (!_changelogCache || Date.now() - _changelogAt > CHANGELOG_TTL) loadChangelog().then(() => { atInstalled(); if (bub) paint(); });
  };
  anchor.addEventListener("mouseenter", show);
  anchor.addEventListener("mouseleave", later);
}
// Bold the "lead" of a changelog line — the phrase up to its first sentence period, colon, or em-dash (capped so a
// long clause can't bold half the row); otherwise the first few words. Returns [lead, rest].
export function noteLead(n) {
  n = String(n).trim();
  const dot = n.indexOf(". "), dash = n.search(/\s[—–-]\s/);
  let cut = -1, keep = 0;
  if (dot >= 0 && dot <= 54 && (dash < 0 || dot < dash)) { cut = dot; keep = 1; }        // include the '.'
  else if (dash >= 0 && dash <= 54) { cut = dash; keep = 0; }
  if (cut < 0) { const w = n.split(" "); return [w.slice(0, 3).join(" "), w.slice(3).join(" ")]; }
  return [n.slice(0, cut + keep).trim(), n.slice(cut + keep).replace(/^\s*[—–-]\s*/, "").trim()];
}
// ONE renderer for the changelog hover bubbles — the update-to-version pill AND the panel-version bubble show the
// SAME changelog, so they share this. opts.nav={older,newer} adds ‹ older / › newer; opts.footer adds a CTA row.
export function hubEntryHtml({ titleHtml, date, notes, emptyNote, footer, nav, action }) {
  const rows = (notes && notes.length) ? notes.map(n => { const [lead, rest] = noteLead(n);
      return `<div class="hub-row"><span class="hub-bul"></span><span class="hub-txt"><b>${esc(lead)}</b>${rest ? " " + esc(rest) : ""}</span></div>`; }).join("")
    : `<div class="hub-row faint"><span class="hub-txt">${esc(emptyNote || T("No notes for this release."))}</span></div>`;
  const navGroup = nav ? `<span class="hub-nav-group"><button class="hub-nav" data-nav="1"${nav.older ? "" : " disabled"} title="${esc(T("Older release"))}">${esc(T("‹ Prev"))}</button><button class="hub-nav" data-nav="-1"${nav.newer ? "" : " disabled"} title="${esc(T("Newer release"))}">${esc(T("Next ›"))}</button></span>` : "";
  // The header's end cell normally holds just the date. With an action it holds both, so the button
  // sits in the top-right corner — reachable on touch, where the anchor underneath the bubble is not.
  const dateHtml = date ? `<span class="hub-date">${esc(date)}</span>` : "";
  const endCell = action
    ? `<span class="hub-end">${dateHtml}<button class="hub-act" data-act="1" title="${esc(action.title || action.label)}">${esc(action.label)}</button></span>`
    : dateHtml;
  return `<div class="hub-h"><span class="hub-title">${titleHtml}</span>${navGroup}${endCell}</div>`
    + `<div class="hub-list">${rows}</div>`
    + (footer ? `<div class="hub-foot">${esc(footer)}</div>` : "");
}
export function updBubbleHtml(repaint) {
  const want = Store.latestRemote || "";
  const e = changelogEntry(want);
  // Not in hand yet: ask (the shared loader decides whether that is a fetch), and repaint when it lands. Until then
  // the bubble says it is loading; if the changelog still has no entry for this version, it points to the changelog.
  let loading = false;
  if (!e && want) { loading = !_changelogCache || _changelogReq != null || Date.now() - _changelogAt >= CHANGELOG_WANT_RETRY;
    if (loading) loadChangelog(want).then(() => { if (repaint) repaint(); }); }
  // ⚠️ no `footer` here any more. It read "Click to update this server." — which described the ANCHOR,
  // and the anchor is exactly what this bubble covers on a phone. The button says what it does.
  // ONE translatable sentence with the version bolded in it — split on its own {v} marker so each language keeps its word order
  const [wnA, wnB] = Tsplit("What's new in {v}", "v");
  return hubEntryHtml({ titleHtml: `${esc(wnA)}<b>${esc(want || "?")}</b>${esc(wnB)}`, date: e ? e.date : "",
    notes: e ? e.notes : [], emptyNote: loading ? T("Loading changelog…") : T("See the changelog for what's new."),
    // reuse the keys the catalogue already carries — "Update now" and "Update this server" are both
    // translated, and keeping the wording identical to the rest of the update flow matters more than
    // saving a word in a header ([[panel-i18n-plan]]: sentence = key, so a new phrasing = a new key).
    action: { label: T("Update now"), title: T("Update this server") } });
}
export function fixBubbleHtml() {
  const iss = serviceIssues().filter(i => i.fix !== false); if (!iss.length) return "";   // only what the repair repairs
  const head = `<div class="hub-h">${T("{v1} to fix", { v1: plural(iss.length, "issue") })}</div>`;
  const body = iss.map(i => `<div class="hub-row"><span class="hub-dot ${i.sev}"></span><span><b>${esc(i.label)}</b> — ${esc(i.msg)}</span></div>`).join("");
  return head + body + `<div class="hub-foot">${esc(T("Click to review & run the repair."))}</div>`;
}
// Hover content for the header's turn-family update badge. Same shape as fixBubbleHtml — one row per thing
// you can act on, then what clicking does. A row is a (fork, node): csqtt and WDTT share one binary there, so
// listing interfaces would show three lines for one action.
export function turnUpdBubbleHtml() {
  const rows = Store.turnUpdates || []; if (!rows.length) return "";
  // Grouped by fork, one line each, so the bubble's height tracks how many FORKS are behind and not how big
  // the fleet is — twenty nodes on one stale csqtt is one line here, and the node breakdown waits in the sheet.
  const groups = [];
  for (const r of rows) {
    let g = groups.find(x => x.fork === r.fork);
    if (!g) groups.push(g = { fork: r.fork, latest: r.latest, nodes: [], same: r.installed });
    if (!g.nodes.includes(r.node)) g.nodes.push(r.node);
    if (g.same !== r.installed) g.same = "";
    if (g.latest !== r.latest) g.latest = g.same = "";   // csqtt's differs per node and per line (§2.3; review F12): the sheet says which
  }
  // Ordered by what is READ, not by the key. The server sorts rows by fork id, which was the same string
  // until labels arrived; now "qwdtt" prints as SpaceNeuroX and "wdttplus" as Ivan4537, so an id-ordered list
  // looks shuffled — uppercase ids first, then authors in no visible order. Sorting on the rendered label puts
  // the column back in reading order and keeps one author's servers adjacent (amurcanov · WDTT, · CSQTT).
  groups.sort((a, b) => forkPickLabel(a.fork).localeCompare(forkPickLabel(b.fork), undefined, { sensitivity: "base" }));
  const head = `<div class="hub-h">${esc(T("{v1} available", { v1: plural(groups.length, "update") }))}</div>`;
  // The dot carries the FORK's own colour — the same cue the fork tags, iface cards and settings rows already
  // use, so a row is identifiable before the name is read. A generic dot would spend that signal on nothing.
  const body = groups.map(g => {
    // Where it is, then what changes. One node is worth naming; several are worth counting, because a list of
    // names in a hover bubble is unreadable and the sheet is one click away.
    const where = g.nodes.length === 1 ? esc(Store.nodeName(g.nodes[0])) : esc(plural(g.nodes.length, "node"));
    const ver = !g.latest ? "" : g.same
      ? `<span class="verarrow">\u00b7</span><span class="mono">${esc(g.same)}</span><span class="verarrow">\u2192</span><span class="mono vernew">${esc(g.latest)}</span>`
      : `<span class="verarrow">\u00b7</span><span class="verarrow">\u2192</span><span class="mono vernew">${esc(g.latest)}</span>`;
    return `<div class="hub-row"><span class="hub-dot" style="background:${esc(turnColor(g.fork))}"></span><span><b style="color:${esc(turnColor(g.fork))}">${esc(forkPickLabel(g.fork))}</b> <span class="dim">${where}</span>${ver}</span></div>`;
  }).join("");
  // The foot IS the action, not an instruction about one — hostHoverBubble wires any .hub-act inside the
  // bubble and drops the bubble on the way. It matters on touch especially, where the anchor sits underneath.
  return head + body + `<button class="hub-foot hub-act hub-foot-act" data-act="1">${esc(T("Review & update"))}</button>`;
}
export function NodeCard({ n, reorder }) {
  const it = reorder ? reorder.item(n.id) : null;
  const st = nodeStatusOf(n);   // recon decides live/not (one window, one clock) — see model.js; the server still says "never synced"
  const here = Store.recon.peers.filter(p => p.targets.some(t => t.node === n.id));
  const onl = here.filter(p => p.targets.some(t => t.node === n.id && t.online)).length;
  const snap = Store.stats[n.id];
  const tps = nodeTurns(n.id);      // turn-proxies in the operator's order (same list the ribbon shows)
  const ifTags = ifaceTags(n.id);   // every interface tag, one wrapping line
  const h = n.health, cpuUtil = h && typeof h.cpu_pct === "number";
  const hasCpu = cpuUtil || (h && Array.isArray(h.load));
  const l1 = (h && Array.isArray(h.load)) ? (h.load[0] || 0) : 0;
  // Utilization when the node reports it; load-per-core for an older swg-noded (which can exceed 100).
  const cpctRaw = cpuUtil ? h.cpu_pct : l1 / ((h && h.ncpu) || 1) * 100, cpct = Math.min(100, cpctRaw);   // cpctRaw (uncapped) colours the bar+number green→red like the graph; cpct caps the bar width
  const cpuLabel = cpuUtil ? T("CPU") : T("CPU load"), cpuText = cpuUtil ? Math.round(cpctRaw) + "%" : l1.toFixed(2);
  const removing = n.removing;
  const nblocked = st !== "online" || inProc(n.proc_status);  // down OR mid convert/re-install
  // list-card update tag: a co-located node updates WITH the panel (its "updating" comes from hostUpdating, not
  // its own proc_status) — mirror the detail's dh-ver so the LIST shows "updating" too, while a terminal wins.
  const wRuns = workRuns(n);
  const nUpdating = n.updating || (n.local && (hostUpdating || inProc(Store.hostProc)));
  const _proc0 = _CTR_PROC.has(n.proc_status) ? null : n.proc_status;   // one interface's outcome, not the node's
  const procEff = (_proc0 && !inProc(_proc0)) ? _proc0 : (wRuns ? n.work : nUpdating ? "updating" : _proc0);   // i18n-keys
  const nav = () => go("#/node/" + encodeURIComponent(n.id));
  return html`<div class=${"ncard clk" + (removing ? " removing" : "") + (it ? it.cls : "")} onClick=${nav} data-rid=${it ? it.rid : null}>
    <div class="nc-gutter">${reorder ? html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.stopPropagation()} ...${reorder.grip(n.id)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>` : null}</div>
    <div class="nc-name">
      ${!n.uninstalled && (n.outdated || (n.local && Store.panelOutdated)) && !n.updating ? html`<span class="upd-dot" title=${T("Update available — open the node to update")}><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v4h-4"/></svg></span>` : null}
      <span class="nname">${n.name}</span><${FoMark} n=${n}/>
      ${n.kind ? html`<span class=${"tport " + n.kind}>${kindLabel(n.kind, n.runtime)}</span>` : null}
      ${platformPill(n)}
      ${n.uninstalled ? html`<span class="nstat uninst"><${Ic} i="info"/> ${T("tag|uninstalled")}</span>`
        : st === "online" ? html`<span class="reporting">${T("reporting")}</span>`
        : st === "offline" && n.work ? (wRuns ? null : html`<span class="nstat offline"><${Ic} i="clock"/> ${T("Connecting…")}</span>`)
        : st === "offline" ? html`<span class="nstat offline"><${Ic} i="info"/> ${T("tag|offline")}</span>`
        : html`<span class="nstat enroll"><${Ic} i="clock"/> ${T("awaiting enroll")}</span>`}${procEff ? procTag(procEff, e => { e.stopPropagation(); e.preventDefault(); dismissNodeProc(n.id); }, procErr(n), st !== "online" && st !== "offline") : null}
      <span style="margin-left:8px"><${HealthDot} issues=${n.issues} i18n=${n.issues_i18n}/></span>
      ${n.superseded_box ? html`<span style="margin-left:14px"><${SupersededTag} n=${n}/></span>` : null}
      ${n.transfer ? html`<span style="margin-left:14px"><${TransferTag} n=${n}/></span>` : null}
      ${removing ? html`<span class="nstat removing" style="margin-left:14px"><${Ic} i="trash"/> ${T("tag|flagged for removal")}</span>` : null}
    </div>
    <div class="nc-mesh nm-item">${(n.mesh_peers || []).length ? html`<${MeshStat} nodeId=${n.id} mode="both"/>` : null}</div>
    <div class="nc-cpu nm-item"><span class="nm-l">${cpuLabel}</span>${hasCpu ? html`<${CpuPop} health=${h} alignRight=${true} trigger=${html`<span class="nm-cpu"><span class="hm-bar"><i class="hm-fill" style=${"width:" + cpct + "%;background:" + cpuColor(cpctRaw)}></i></span><span class="nm-v" style=${"color:" + cpuColor(cpctRaw)}>${cpuText}</span><${CpuWarnIc} health=${h}/></span>`}/>` : html`<span class="nm-v faint">—</span>`}</span>
    <button class="iconbtn nc-ctl" disabled=${nblocked} title=${nblocked ? T("Unavailable while the node is down / converting") : T("Node settings")} onClick=${e => { e.stopPropagation(); openNodeEdit(n); }}><${Ic} i="gear"/></button>

    <span class="nc-peers nm-item">${here.length
      ? html`<${OnlinePeersTag} nodeId=${n.id} orphans=${orphCount(n.id, null)} cls="nm-peerpop"
          trigger=${() => html`<span class="nm-l">${T("Devices")}</span><span class="nm-v nm-peers"><b class=${"oncount" + (onl ? " on" : "")}>${onl}</b><small>/${here.length}</small></span>`}/>`
      : html`<span class="nm-l">${T("Devices")}</span>${foCountTag(n.id, "", "card") || html`<span class="nm-v nm-peers faint">${T("val|none")}</span>`}`}</span>
    <div class="nc-ifaces nm-item"><span class="nm-l">${T("Interfaces")}</span><span class="tags">${isMobile() ? ifaceSummary(n.id, turnEnabled() ? tps.length : 0)
      : ifTags.length ? ifTags : html`<span class="nm-v faint">—</span>`}</span></div>
    <span class="nc-thru nm-thru"><span class="nm-l">${T("Throughput")}</span>${st === "online"
      ? html`<span class=${"nm-v thru" + ((n.rx_speed || 0) + (n.tx_speed || 0) > 0 ? "" : " idle")}><span class="down">↓ ${rate(dlul(n.rx_speed, n.tx_speed)[0])}</span><span class="up">↑ ${rate(dlul(n.rx_speed, n.tx_speed)[1])}</span></span>`
      : html`<span class="nm-v faint">—</span>`}</span>
    <button class="iconbtn nc-ctl danger" title=${removing ? T("Force remove") : T("Remove node")} onClick=${e => { e.stopPropagation(); openNodeRemove(n); }}><${Ic} i="trash"/></button>

    ${turnEnabled() && tps.length && !isMobile() ? html`<div class="nc-turn nm-item"><span class="nm-l">${T("Turn-proxies")}</span><span class="tags">${tps.map(tp => TurnTag(n.id, tp))}</span></div>` : null}
    ${workWord(n) ? html`<div class="nc-work"><${WorkLine} w=${n.work} bare=${true} first=${st === "dangling"}/></div>` : null}
  </div>`;
}

