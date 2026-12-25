/* turn.js — the turn-proxy family: the proxies themselves, their client apps, and WDTT.
 *
 * LAYER 5 (see docs/APP-JS-SPLIT-PLAN.md). The largest domain in the SPA.
 *
 * WDTT lives here rather than in its own module because it IS a member of this family — a self-contained,
 * key-owning server that an operator reaches through the same cards, the same fork tags and the same
 * lifecycle badges as any other fork. Splitting it out would organise the code by implementation rather
 * than by what the operator is looking at.
 *
 * What is NOT here: the interface PAGE that renders these (iface.js, next), the fork catalog itself
 * (turn-catalog.js), and the shared lifecycle/egress primitives that both this and iface.js need — those
 * were distributed to ui.js and routing.js first, which is what let this come out with a one-way edge.
 */

import { openLogs, TURN_SOURCES } from "./journal.js";   // a turn proxy's live logs
import { T, Trich, Tsplit, plural, pluralWord, srvText } from "./i18n.js";
import { esc, portOf, ipOf, ipChoices, ipPickerVal, HOST_AUTO, seen, ago, dur, fmtBytes, isSelfContainedKind, isPrivIp, isMobile } from "./util.js";
import { Store, api, bus, useStore } from "./store.js";
import { pickThemed, toThemed } from "./theme.js";
import {
  TURN_FORKS_FALLBACK, turnFork, turnOwner, turnForkList, turnForksVisible, forkLabel, forkPickLabel, forkOpts,
  forkSupportsAwg, forkSupportsAwg3, turnColor, turnClientColor, turnClientAuthor, CSQTT_DEFAULT_LINE, CSQTT_CREATE_LINE,
} from "./turn-catalog.js";
import { kindOf, iTypeOf, targetType, nodeStale, ifaceNotUp, turnDown, turnLooping, turnLoopMins, turnProxiesFor, wdttOn, awg3Cls, awg3Tip, awgGen,
         isWdttName, isSelfContainedName, turnIfaceNameError,
         suggestPort, portHolder, portErrMsg, nextWdttName, cidrNet, subnetsOverlap, subnetFleetConflict,
         subnetServerAddr, suggestSubnet, ghostIface, ghostPeers, foRoWhy } from "./model.js";
import { Ic, ICON, Tag, Panel, Badge, StatusTag, CmdErr, Sheet, sheetSend, footRow, secTitle, SearchBox, Switch, Dropdown, Disclosure, autoGrow, IpPicker, NodeIpPick, useHostOnNode, Popover, Portal, toast, copy, mutate, rowError, openModal, pushModal, closeModal, closeAllModals, openConfirm, openChildOrRoot, useReorder, GRIP_SVG, opTag, procTag, inProc, statusLabel, goSettings, goSettingsTurnIps, takePendingTurnIps, trackIfaceOps, startOrRestartWdtt, startOrRestartCsqtt, ifaceReady, ifaceWasBusy, RowError, LogBody, logRaw, logRendered, rowSingle, rowDouble, rowNoSelect, ConfirmSheet, orderById, procLabel, typeToConfirm, workTag, settleTag } from "./ui.js";
import { EgressPicker, NatSourcePick, natPinApplies, egressInit, egressSaveBlock, egressBody, ifTrafficBadge, BlockTraffic, blockActiveN, RoutingRules, rulesTitle, reportDropped, rulesSummary,
  WhoPicker, peersOn, whoCount, whoEntries, whoEntryName } from "./routing.js";
import { canonWho, newGid } from "./rulerows.js";
import { turnConnRows, wdttConnRows, OnlPop, OnlinePeersTag, orphCount, ProxyDropsPop, dropRate, ReachField, namedFew, selfStreams, turnStreams } from "./views.js";
import { IfaceThroughput, RangedHistory, lossColor } from "./charts.js";
import { buildConf, downloadConf, QR, qrDataURL, turnArtifact, subFeatureOn,
         ensureVaultUnlocked, wdttResealForNode } from "./crypto.js";
import { idnHost } from "./idn.js";
import { CsqttOwnerFields, csqttOwnerRollbackNote, csqttOwnerSwitchNote, useCsqttOwner, csqttOwnerWhy, csqttOwnerSummary, askCsqttOwner,
  CsqttClientFields, useCsqttClientSet, csqttClientSummary } from "./csqtt-owner.js";
import { CsqttGuardFields, CsqttCallsField, CsqttProvField, CsqttAccounts, csqttGuardRow, csqttGuardShown, askCsqttGuard, csqttCreates26, csqttGuardState, csqttAtLeast261 } from "./csqtt-guard.js";
import { McFields, mcInit, mcBody, mcSummary, mcSend } from "./mrtt-calls.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef, useMemo } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

// turn create/edit sheet heading: "Turn-proxy · <title> · <fork>" (title omitted when blank)
// A phone: a turn-family sheet's head in two lines — the kind a small tag before the name (and the X); then the fork with its
// version at the left and the version gear with the head's other buttons at the right (operator, 2026-10-29: the one long title
// wrapped onto two lines with its gear stranded at the end)
const mTurnHead = (kind, name, fork, ver, gear, extras) => ({
  title: html`<span class="m-th-kind">${kind}</span>${name}`,
  headExtra: html`<span class="m-th-fork">${fork}${ver ? html` <span class="sheet-ver">${ver}</span>` : ""}</span>${gear}${extras || null}` });
export function turnSheetTitle(fork, title) { return T("Turn-proxy · {v1}", { v1: ((title || "").trim() ? (title.trim() + " · ") : "") + fork }); }
// sheetSend's refusal, said on a sheet's own message line (formmsg) — the line every turn sheet already shows its errors on
const errMsg = setMsg => t => setMsg(t ? { k: "err", t } : null);
// a fresh 64-hex wrap key (browser crypto) — used to pre-fill the create form's params for obfuscation forks
export function randWrapKey() { const a = new Uint8Array(32); crypto.getRandomValues(a); return Array.from(a, b => b.toString(16).padStart(2, "0")).join(""); }

// Which listen address a NEW turn-proxy's form should PRE-SELECT.
//
// ⚠️ THE REPORTED ENDPOINT IS A CANDIDATE, NOT AN ANSWER. `epIp` is read out of the node's own snapshot,
// and that value is built from the node's local config — which the panel never corrects, so it goes stale
// the moment a provider moves the box. This form used to default to it unconditionally, and because
// `ipChoices` also puts it FIRST in the candidate list, the "does this land on this box?" check validated
// it against a list containing itself and always answered yes. Measured 2026-09-16: every proxy created
// after an address change was born binding an address the kernel refused, panicked and crash-looped, and
// the operator saw only clients that connected and carried no traffic.
//
// So: prefer the reported endpoint only when the node's OWN reported addresses corroborate it; otherwise
// prefer an offered address that they do. `nodeIps` empty means the node has not said — no basis to doubt
// anything, so nothing changes. And a bridge node keeps defaulting to `epIp`: its real addresses are
// container-private and filtered out of the picker, so nothing there could ever corroborate, and that
// absence must not be read as "the endpoint is wrong".
//
// A box whose reported addresses hold no public IPv4 at all sits behind NAT (a home server, a cloud 1:1 NAT): none of its
// own addresses is one a client can dial, so the default is the first public host offered — the node's ingress address
// (a DDNS name, say), which the node then listens on every address for (useListenState). A bridge node is exempt: its
// addresses are container-private by construction and say nothing about NAT.
export function listenHostInit(epIp, ips, nodeIps, bridge) {
  const have = (nodeIps || []).filter(Boolean);
  if (have.length && !bridge && !have.some(ip => /^\d+\.\d+\.\d+\.\d+$/.test(ip) && !isPrivIp(ip)))
    return (ips || []).find(ip => !have.includes(ip) && !isPrivIp(ip)) || (ips || [])[0] || "__custom__";
  const own = (ips || []).filter(ip => have.includes(ip));
  if (epIp && (have.includes(epIp) || !own.length)) return epIp;
  if (own.length) return own[0];
  return (ips || [])[0] || "__custom__";
}

/* ── WHERE A TURN LISTENER LISTENS ────────────────────────────────────────────────────────────────────────────────────
   The "Endpoint host / IP" of a WDTT, csqtt or vk-turn-proxy server is what clients DIAL — any of the node's names, any
   host. The node binds it when it lands on the box; otherwise (a DDNS name resolving to the router in front of a box
   behind NAT, an IP the box does not carry) the server listens on every address, as the upstream servers do by default
   (swg-noded turn_bind). A node older than that binds what was typed, and the server crash-loops. What the field says:
     wild    the address itself is the wildcard (an older setup) — clients dial `fallback`
     any     not on this box → every address; `multi` = the interface of its default route carries several IPv4
             addresses, so a reply (sent from that route's source) can leave from one clients did not dial, and the VK
             relay (which accepts only the address it was told) drops it. Addresses on other interfaces — a Tailscale or
             libvirt bridge, a second NIC — never carry replies to the internet, so they do not count
     old     not on this box, and the node binds it as typed → the bind fails
     stale   the node could listen on every address, but this server still binds the host as typed (set up before it
             could) — Restart service rewrites it
   A "Listen on" address (`pin`, ListenOnField) that the node carries overrides all of it: the server binds exactly that one.
     bridge  not on this box on a bridge node, where the listener binds the wildcard inside its container anyway
     {}      on this box, or not known yet — nothing beyond the field's own hint
   For the SAVED host the node's own report answers (`bound`, what it binds); an edit not saved yet is predicted with the
   panel's DNS (useHostOnNode, checked against the node's reported addresses). */
const _WILD = ["0.0.0.0", "::", "[::]", "*"];
export function useListenState(node, host, saved, bound, pin) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const h = String(host || "").trim();
  const pred = useHostOnNode(_WILD.includes(h) ? "" : h, nrec.ips || []);   // a hook: called on every render, before any return
  if (!h) return {};
  if (pin && nrec.turn_bind_any && (nrec.ips || []).includes(pin)) return {};   // Listen on: bound to exactly that address
  if (_WILD.includes(h)) return { wild: true };
  // The node's report beats the panel's DNS: bound to every address → `any`; bound to an address of its own that is not
  // the host itself → it resolved a name to the box, nothing to say; bound to the host as typed → judged like an edit.
  const b = bound && h === String(saved || "").trim() ? ipOf(bound) : "";
  if (b && !_WILD.includes(b) && b !== h.replace(/^\[|\]$/g, "")) return {};
  if (!(_WILD.includes(b) && b) && pred !== "bad") return {};
  if (nrec.kind === "docker" && (nrec.net_mode || "host") === "bridge") return { bridge: true };
  if (!nrec.turn_bind_any) return { old: true };
  if (b && !_WILD.includes(b)) return { stale: true };   // it still binds the host as typed, and the host is not here
  return { any: true, multi: wanV4(nrec).length > 1 };
}

// The IPv4 addresses on the node's default-route interface (`wan_iface`, `ip_ifaces` from its report). Judged by all its
// IPv4 addresses instead, as before, when it does not report them (an older build) or none sit on that interface — a
// default route through a tunnel (WARP), which the panel filters out of `ip_ifaces`, must not hide the warning.
const wanV4 = nrec => {
  const v4 = ip => /^\d+\.\d+\.\d+\.\d+$/.test(ip || "");
  const onWan = nrec.wan_iface ? (nrec.ip_ifaces || []).filter(p => p && p.iface === nrec.wan_iface && v4(p.ip)).map(p => p.ip) : [];
  return onWan.length ? onWan : (nrec.ips || []).filter(v4);
};

// The host a wildcard listener's links fall back to — the same fallback the link builders take. A WDTT/csqtt link: the
// node's ingress address, then its reported public IP (js/peer-ui.js wdttArtInput). A vk-turn-proxy link (`fwdIface`
// given): the Endpoint of the interface it forwards to, which turn-artifacts.js dialListen reads out of its config.
export function turnDialFallback(node, fwdIface) {
  if (fwdIface !== undefined) {
    const ep = String((((Store.describe || {})[node] || {})[fwdIface] || {}).endpoint || "");
    const i = ep.lastIndexOf(":");
    return i >= 0 ? ep.slice(0, i) : ep;
  }
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const pub = (((Store.stats[node] || {}).node_ips) || []).find(ip => ip && !/^(0\.|10\.|127\.|169\.254\.|172\.(1[6-9]|2\d|3[01])\.|192\.168\.)/.test(ip)) || "";
  return (nrec.endpoint_host || "").trim() || pub;
}

// A turn server's "Auto" host: the node's ingress address, else its public IP, else its first address (a node with only LAN
// ones) — swg-panel-server _auto_host, which decides; this is what the sheet shows. Never a bridge node's: those are the
// container's. "" when the node has none to give.
export function turnAutoHost(node) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const bridge = nrec.kind === "docker" && (nrec.net_mode || "host") === "bridge";
  return turnDialFallback(node) || (bridge ? "" : (nrec.ips || []).find(_v4) || "");
}
// What a NEW server's host starts on: Auto — but on a node with only private addresses and no ingress address, a name the form
// would have picked by itself (an interface's endpoint, one of the node's other names) stays: Auto there is a LAN address.
export function turnHostInit(node, named) {
  const own = ((Store.nodes || []).find(n => n.id === node) || {}).ips || [];
  return turnAutoHost(node) && (turnDialFallback(node) || !named || named === "__custom__" || own.includes(named)) ? HOST_AUTO : named || "__custom__";
}
export const turnHostVal = (node, sel, custom) => {
  if (sel !== HOST_AUTO) return ipPickerVal(sel, custom);
  const h = turnAutoHost(node);
  return h.includes(":") && h[0] !== "[" ? "[" + h + "]" : h;   // an IPv6 address joins a port in brackets
};
export const turnAutoLabel = () => T("Auto (node's detected address)");

// A custom Forwards-to (`127.0.0.1:<port>`) is still an interface of this node when the port is one, and so is the
// Endpoint its links fall back to. "" when none — never undefined, which turnDialFallback reads as "not a vk-turn-proxy".
const fwdByPort = (list, hp) => ((list || []).find(i => i.port && i.port === portOf(hp)) || {}).name || "";

const _toIngress = () => html`<button class="linkbtn" onClick=${() => goSettings("mesh")}>${T("Panel settings → Network")}</button>`;

// The hint under the field: the field's own (what clients dial), or where the server listens when that is not the host.
export function ListenHint({ st, hint, fallback, auto }) {
  if (auto) return html`<div class="hint">${auto.host
    ? Trich("Clients dial `{v1}` now", { v1: auto.host })
    : Trich("This node has no address yet — set its ingress address in {v1}, or enter a host here.", { v1: _toIngress() })}</div>`;
  if (st.wild) return html`<div class="hint">${fallback
    ? Trich("Listens on all addresses (0.0.0.0); clients dial `{v1}`.", { v1: fallback })
    : Trich("Listens on all addresses (0.0.0.0), and clients have no host to dial — set the node's ingress address in {v1}.", { v1: _toIngress() })}</div>`;
  if (st.any) return html`<div class="hint">${T("Not an address of this node, so it listens on all addresses (0.0.0.0).")}</div>`;
  return html`<div class="hint">${hint || T("What clients dial")}</div>`;
}

// The notice below the field's row, for the two cases that need more than a hint. `auto` = the node of a server on Auto. An
// address typed for the node, or filled in by an older panel, does not follow the box: said here, or the promise is false.
export function ListenNotice({ st, auto }) {
  const own = listenNoticeOf(st);
  if (!auto) return own;
  const n = (Store.nodes || []).find(x => x.id === auto) || {}, at = (n.endpoint_host || "").trim();
  return html`<${Fragment}><div class="field" style="margin-top:-8px"><div class="hint">${_v4(at) && !n.endpoint_host_auto && (n.ips || []).includes(at)
    ? Trich("This node's address is fixed in its settings, so a new public IP is not picked up by itself. Choose Auto (public IP) in {v1}, and the server and the subscription page will follow it. A link already added to an app has to be added again.", { v1: _toIngress() })
    : T("When the node's address changes, the server and the subscription page follow. A link already added to an app has to be added again.")}</div></div>${own}<//>`;
}
function listenNoticeOf(st) {
  if (st.bridge) return html`<div class="notice" style="margin:-6px 0 16px"><${Ic} i="info"/><span>${Trich("Bridge node: the proxy binds `0.0.0.0` inside the container and this port is published, so enter the node's *public* IP/host (what clients dial) here.")}</span></div>`;
  if (st.old) return html`<div class="notice warn" style="margin:-6px 0 16px"><${Ic} i="warn"/><span>${Trich("Not an address of this node, and this node's version binds it as typed, so the server would fail with `bind: cannot assign requested address`. Update the node, or enter one of its own addresses.")}</span></div>`;
  if (st.stale) return html`<div class="notice warn" style="margin:-6px 0 16px"><${Ic} i="warn"/><span>${Trich("This server still binds the address as typed — it was set up before this node could listen on all addresses — so it cannot start. *Restart service* to apply it.")}</span></div>`;
  if (st.any && st.multi) return html`<div class="notice warn" style="margin:-6px 0 16px"><${Ic} i="warn"/><span>${Trich("This node has several IPv4 addresses. Listening on all of them, a reply can leave from one clients didn't dial, and the VK relay drops it. Pick the address to listen on under *Listen on* — behind NAT, the one your router forwards this port to.")}</span></div>`;
  return null;
}

// "Listen on" (`bind_ip`): the one address of this node a turn server binds, whatever clients dial. Offered only where it
// matters — a node with several IPv4 addresses, private ones included (behind NAT the LAN address the router forwards to
// is exactly the one to pick) — and never on a bridge node (its listener binds the wildcard inside the container) or a
// node too old to honour it. Auto = the node decides (useListenState). An address the node no longer reports stays
// selectable, marked, so a stale choice is visible rather than silently shown as Auto.
const _v4 = ip => /^\d+\.\d+\.\d+\.\d+$/.test(ip || "");
export function ListenOnField({ node, value, onChange }) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const nicOf = ip => ((nrec.ip_ifaces || []).find(p => p && p.ip === ip) || {}).iface || "";   // which card it sits on
  // …never one of the node's own tunnels — its WireGuard / AmneziaWG interfaces and mesh links, a WDTT or csqtt server's devices:
  // a server bound there reaches no client, and on a one-NIC box they made the field appear (q189 V-FEAT-A F4)
  const tun = dev => !!dev && (Store.ifacesOf(node).includes(dev) || isSelfContainedName(dev));
  const v4 = (nrec.ips || []).filter(ip => _v4(ip) && !tun(nicOf(ip)));
  if ((nrec.kind === "docker" && (nrec.net_mode || "host") === "bridge") || !nrec.turn_bind_any) return null;
  if (v4.length < 2 && !value) return null;
  const opts = [{ value: "", label: T("val|Auto") },
    ...v4.map(ip => ({ value: ip, label: [ip, nicOf(ip), isPrivIp(ip) ? T("private") : ""].filter(Boolean).join(" · ") })),
    ...(value && !v4.includes(value) ? [{ value, label: value + " · " + T("not on this node") }] : [])];
  return html`<div class="field"><label>${T("Listen on")}</label>
    <${Dropdown} value=${value || ""} onChange=${onChange} options=${opts} ariaLabel=${T("Listen on")}/>
    <div class="hint">${value
      ? T("Only this address — replies leave from it. Clients still dial the endpoint above.")
      : T("The endpoint's own address when it is on this node, otherwise all addresses.")}</div></div>`;
}








// turn badges for an interface card: one fork-coloured "turn" chip per distinct forwarding fork
// (collapses to one in the common single-fork case), greyed when that fork's proxies are all down / node stale.
// When MORE THAN 3 turn-proxies forward here the per-fork list gets noisy, so collapse to ONE badge in the
// general turn colour + a "×N" count; hovering opens a small portaled bubble listing each proxy as a
// fork-coloured badge + its title.
// hover bubble body for a set of forwarding proxies: one line each — fork badge (own colour) + title.
export function turnListRows(list) {
  return list.map(tp => { const f = turnFork(tp.service); return html`<div class=${"turnlist-row" + (turnDown(tp) ? " muted" : "")}>
    <span class="tg tg-turn" style=${"--tfc:" + turnColor(f)}>${forkLabel(f)}</span>${tp.title ? html`<span class="turnlist-ttl">${tp.title}</span>` : null}</div>`; });
}
// each turn badge on an interface card gets a hover-only bubble listing its proxies; clicks fall through to
// the card link (hoverOnly). ≤3 forwarding proxies → one fork-coloured chip per fork; >3 → collapse to one
// general-colour "turn ×N" badge (the per-fork list gets noisy), same bubble listing all of them.
export function ifaceTurnBadges(node, fwdTurns, compact) {
  if (!fwdTurns || !fwdTurns.length) return null;
  const stale = nodeStale(node);
  const bubble = (trigger, list) => html`<${Popover} hoverOnly cls="turncollwrap" popCls="turnlist" trigger=${trigger}>${turnListRows(list)}<//>`;
  if (fwdTurns.length > 3) {
    const allDown = fwdTurns.every(turnDown);
    const trigger = html`<span class=${"tg tg-turn tf-gen turncoll" + ((stale || allDown) ? " muted" : "") + (compact ? " mini" : "")}>${compact ? "t" : "turn"}<b class="turnx">×${fwdTurns.length}</b></span>`;
    return bubble(trigger, fwdTurns);
  }
  const groups = {};
  fwdTurns.forEach(tp => { const f = turnFork(tp.service); (groups[f] = groups[f] || []).push(tp); });
  return Object.entries(groups).map(([f, list]) => {
    const allDown = list.every(turnDown);
    const trigger = html`<span class=${"tg tg-turn tf-" + f + ((stale || allDown) ? " muted" : "") + (compact ? " mini" : "")}>${compact ? "t" : "turn"}</span>`;
    return bubble(trigger, list);
  });
}

// Optimistic title: a title is a cosmetic panel-side label with no node round-trip, so show the new value on the
// card the instant Save is clicked (pushOptTitle) instead of waiting for the next poll. Cleared once the server
// reports it, or after 20s as a safety net.
const _optTitle = {};   // "kind|node|id" -> { title, at }
export function pushOptTitle(key, title) { _optTitle[key] = { title: (title || "").trim(), at: Date.now() }; Store.apply(); }
export function shownTitle(key, real) {
  const o = _optTitle[key];
  if (!o) return real || "";
  if ((real || "") === o.title || Date.now() - o.at > 20000) { delete _optTitle[key]; return real || ""; }
  return o.title;
}
// A crash-looping proxy, said the same way by its card and its sheet — the first half IS the node card's sentence
// (swg-panel-server `_node_issues`), so the three surfaces cannot tell the operator three different numbers.
export function turnLoopText(tp) {
  return T("{v1}: crash-looping — {v2} restarts in {v3} min", { v1: tp.service, v2: tp.flapping, v3: turnLoopMins(tp) })
    + ". " + T("Clients can reach it, but every session through it is cut each time it dies. Its journal on the node says why.");
}

// One turn-proxy card — shared by the node detail (Forwards-to shown) and the interface detail
// (showForwards=false, that view is already scoped to the fronted iface). Same data, status tags,
// online/down dimming, click-to-manage. `metas` = the node's all-interface metas (Store.describe[node]).
export function TurnCard({ node, tp, nrec, metas, showForwards = true, reorder }) {
  metas = metas || {};
  const it = reorder ? reorder.item(tp.service) : null;
  const lp = portOf(tp.connect);
  const fronted = Object.keys(metas).find(i => String((metas[i] || {}).listen_port) === lp);
  const ftype = (fronted && metas[fronted].awg_params && Object.keys(metas[fronted].awg_params).length) ? "awg" : "wg";
  // A proxy whose app carries AmneziaWG 2.0 only, in front of a 3.1 interface — the panel refuses to make it so, but one taken
  // over as it ran, or pointed by an older panel, can already be there: its clients cannot connect, and nothing else says so.
  const off3 = !!fronted && !forkSupportsAwg3(turnFork(tp.service)) && awgGen(node, fronted) === "3.1";
  const _pendRaw = (nrec.turn_pending || {})[tp.service];
  const pend = _pendRaw === "title" ? undefined : _pendRaw;   // a cosmetic title rename is not a disruptive pending — never dim / "creating" / busy the card for it
  const err = (nrec.cmd_errors || {})[tp.service];
  const prog = (nrec.cmd_progress || {})[tp.service];   // node "what's happening now" (slow GitHub download / retry) → yellow note
  const installing = !!tp.installing;   // actively being downloaded / (re)created right now
  const queued = !!tp.pending;          // not up yet, waiting its turn in the sequential reconcile
  const failed = !!tp.failed;
  const stopped = !!tp.stopped;   // intentionally stopped from the panel (kept down)
  // The node's crash-loop verdict ranks ABOVE plain down: it says why, and a looping proxy reads `running` whenever
  // it is caught between crashes — this card rendered green beside a node card saying "crash-looping".
  const looping = turnLooping(tp) && !nrec.work && !installing && !queued && !failed;
  const settling = !!nrec.work && !stopped && (turnDown(tp) || turnLooping(tp));   // not back yet, its box being worked on or done a moment ago
  const down = turnDown(tp) && !nrec.work && !looping && !installing && !queued && !failed && !stopped;   // not-running, not in any in-flight state
  const work = workTag(nrec);   // its box is being worked on → every card says that
  const k = node + "|" + tp.service;
  const justRestarted = !pend && turnRestarted[k] && Date.now() < turnRestarted[k];
  const updating = pend && turnUpdating[k] && Date.now() < turnUpdating[k];   // a pending reinstall triggered by an "Update" click
  // in-flight label: a fresh install/reinstall reads "creating"; any other queued action (manage/rotate/…) reads its
  // action word. An Update-click reinstall walks pending (queued, node hasn't picked it up) → updating (node is
  // actively downloading/recreating — signalled by the install marker or a live progress note).
  const pendLabel = updating ? ((installing || prog) ? T("updating") : T("turn|pending"))
    : (pend && pend !== "install" && pend !== "reinstall") ? (turnPendLabel(pend) || T("turn|creating")) : T("turn|creating");
  // Two dims (see app.css): `dim` = THIS proxy needs attention or is in flight — dim through the whole
  // 'creating' phase (installing/queued/assigned) plus failed/down/stopped/deleting; only a settled card is
  // full-bright. `nblocked` = the NODE forbids editing (offline / converting / re-installing / updating), which
  // is exactly what disables the buttons — so every card on the page dims together, not just the mesh ones.
  const dim = !justRestarted && (installing || queued || pend || failed || looping || down || stopped || err);
  const nblocked = nodeStale(node) || inProc(nrec.proc_status);
  const _busy = !!(queued || installing || (pend && pend !== "delete"));   // any in-flight create / install / op
  const _bad = !!(failed || looping || down || work || stopped);
  const _settled = !!fronted && !_bad && !_busy;                           // up + healthy
  if (turnWasInstalling[k] && !installing && !_bad) turnReady[k] = Date.now() + 5000;   // OPTIMISTIC: install just ended without failing → "ready" NOW
  if (turnWasBusy[k] && _settled) {                    // settled after any in-flight state
    turnReady[k] = Date.now() + 5000;
    if (turnWasUpd[k]) { turnUpdatedFlash[k] = Date.now() + 5000; delete turnUpdating[k]; }   // it was mid-Update → green "updated" (bare-metal reinstalls set no install marker, so key off the update flag itself)
  }
  turnWasUpd[k] = updating;   // remember for the next render's settle check
  turnWasInstalling[k] = !!installing;
  turnWasBusy[k] = _busy;
  const turnReadyNow = !_bad && !!fronted && !!turnReady[k] && Date.now() < turnReady[k];
  const conn = fronted ? turnConnRows(node, fronted, tp.service) : [];   // online peers via THIS specific proxy → header count
  // a failover node's proxies (docs/FAILOVER-PLAN.md §12.5): its primary's copies, or its own that the Failover panel
  // removes — the sheet opens read-only (its diagnostics are B's own), and a request in flight there is the mirror's, not
  // one to cancel
  const roWhy = foRoWhy(node);
  const canOpen = nrec.turn_manage && !nblocked && !_busy && pend !== "delete";   // clickable only once it settles — NOT while creating/queued/deleting, and never while the node blocks edits (don't open a half-created proxy)
  const xCancel = roWhy ? null : html`<button class="xbtn" title=${T("Cancel this request")} onClick=${e => { e.stopPropagation(); cancelTurn(node, { service: tp.service }); }}><${Ic} i="x"/></button>`;
  return html`<div class=${"ifcard tp" + (canOpen ? " clickable" : "") + (dim ? " down" : "") + (nblocked || work || roWhy ? " locked" : "") + (it ? it.cls : "")} onClick=${canOpen ? () => openTurnManage(node, tp) : null} title=${roWhy || null} data-rid=${it ? it.rid : null}>
    <div class="ifcard-top">${reorder ? html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.stopPropagation()} ...${reorder.grip(tp.service)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>` : null}<span class=${"iftype turn tf-" + turnFork(tp.service)}>${T("val|turn")}</span><span class="ifname">${shownTitle("t|" + node + "|" + tp.service, tp.title) || forkLabel(turnFork(tp.service))}</span><span class="grow"></span>${conn.length ? (s => html`<${OnlPop} peer title=${T("Via this turn-proxy")} cls="ifc-conn" rows=${s ? s.rows : conn} count=${conn.length} st=${s ? s.st : undefined} trigger=${c => html`<b class="oncount on">${c}</b>`}/>`)(turnStreams(node, fronted, tp, conn)) : null}${work
      ? work
      : pend === "delete"
      ? html`<${StatusTag} cls="tg-busy del" label=${T("deleting…")} msg=${err || prog} title=${err ? T("Command failed on the node") : T("Working on the node")}/>${xCancel}`
      : installing ? html`<${StatusTag} cls=${"tg-busy" + (prog ? " warn" : "")} icon="clock" label=${pendLabel} msg=${prog} title=${T("The node is setting it up right now")}/>`
      : turnReadyNow ? html`<span class=${"tg " + ((turnUpdatedFlash[k] && Date.now() < turnUpdatedFlash[k]) ? "tg-ok" : "tg-ready")}><${Ic} i="check"/>${(turnUpdatedFlash[k] && Date.now() < turnUpdatedFlash[k]) ? T("updated") : T("turn|ready")}</span>`
      : (pend || queued) ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${pend ? pendLabel : "creating"} msg=${err} title=${pend ? T("The node is setting it up") : T("Queued — the node creates these one at a time")}/>${pend ? xCancel : null}`
      : failed ? html`<${StatusTag} cls="tg-busy del" icon="warn" label=${T("install failed")} msg=${err || T("the install failed on the node")} title=${T("Command failed on the node")}/>`
      : justRestarted ? html`<span class="tg tg-ok"><${Ic} i="check"/>${T("tag|restarted")}</span>`
      : stopped ? html`<span class="tg-off" title=${T("Stopped from the panel — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>`
      : settling ? settleTag()
      : looping ? html`<${StatusTag} cls="tg-busy del" icon="warn" label=${T("tag|crash-looping")} msg=${err || turnLoopText(tp)} title=${T("Service keeps crashing on the node")}/>`
      : down ? html`<${StatusTag} cls="tg-busy del" label="down" msg=${err || T("service is not running on the node")} title=${T("Service down on the node")}/>`
      : (!fronted ? html`<span class="tg tg-warn" title=${T("Forwards to a port with no managed interface behind it — likely a misconfiguration.")}>${T("tag|unbound")}</span>` : null)}</div>
    <div class="ifcard-rows">
      <div class="ifrow"><span class="l">${T("Turn-proxy fork")}</span><span class="r">${forkLabel(turnFork(tp.service))}</span></div>
      <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${tp.listen || "—"}</span></div>
      ${(() => {
        // The proxy's OWN losses. It has no interface, so nothing else on this page can show them: these
        // packets reached the box and died at the socket before any interface saw them. Shown only when
        // there are some — a "0" on every healthy card is a row nobody reads. Absent (a TCP-mode proxy,
        // where the kernel exposes no per-socket count) stays absent rather than reading as clean.
        const _pd = ((Store.stats[node] || {}).turn_drops || {})[tp.service];
        if (!_pd || !(_pd.win_drops > 0)) return null;
        return html`<div class="ifrow"><span class="l">${T("col|Drops")}</span><span class="r addr"
          onClick=${e => { e.preventDefault(); e.stopPropagation(); }}><${ProxyDropsPop} d=${_pd} service=${tp.service}
            trigger=${html`<span class="dp-num" style=${"color:" + lossColor(Math.min(5, (_pd.per_min || 0) / 20))}>${dropRate(_pd.per_min)}${T("unit|/min")}</span>`}/></span></div>`;
      })()}
      ${showForwards ? html`<div class="ifrow"><span class="l">${T("Forwards to")}</span><span class="r">${fronted ? html`<a class=${"tg tg-" + ftype + awg3Cls(node, fronted) + ((nodeStale(node) || ifaceNotUp(node, fronted)) ? " muted" : "")} ...${awg3Tip(node, fronted)} href=${"#/node/" + encodeURIComponent(node) + "/" + encodeURIComponent(fronted)} onClick=${e => e.stopPropagation()}>${fronted}</a>` : (tp.connect || "—")}${off3 ? html` <span class="tg tg-warn" title=${T("{v1} runs AmneziaWG 3.1, and this proxy's app carries AmneziaWG 2.0 only — its clients cannot connect. Point it at a 2.0 interface.", { v1: fronted })}><${Ic} i="warn"/>${T("tag|2.0 app")}</span>` : null}</span></div>` : null}
    </div></div>`;
}

// The turn-proxies block — ONE component for both the node screen and the interface screen, so the cards
// never drift. Pass `iface` to scope it to one interface: it then (1) uses a different title, (2) shows only
// the proxies that forward to that interface, and (3) drops the "Forwards to" row. Everything else (the
// cards, the Setup button, pending/onboarding chips) is the node view and is omitted when scoped.
export function TurnProxiesBlock({ node, nrec, snap, metas, title, iface }) {
  snap = snap || Store.stats[node] || {}; metas = metas || Store.describe[node] || {}; nrec = nrec || {};
  const all = snap.turn_proxies || [];
  // A turn-proxy fronts a USER wg/awg interface (exactly what SetupTurnSheet offers — never a mesh link, never a
  // WDTT iface, which owns its own transport). With none on the node there is nothing to forward to, so hide the
  // button rather than open a sheet with an empty target list. Inline, not isSysName(): that is a local of the
  // node screen, and calling it here throws at render and takes the whole panel down.
  const _canFrontTurn = Object.entries(metas).some(([n, b]) => (b || {}).listen_port && !((b || {}).system || String(n).startsWith("swg_") || isSelfContainedName(n)));
  const cards = iface ? turnProxiesFor(node, iface) : orderById(all, nrec.turn_order, tp => tp.service);
  // WDTT forks are self-contained turn-family servers (own their interface) — rendered as cards in THIS section
  // (node view only; a WDTT instance doesn't "forward to" an iface, so it never appears in the per-iface subset).
  // On a WDTT interface page the section shows the server that OWNS that interface: a WDTT fork IS a
  // turn-family server, so its card belongs here — it just isn't something a proxy "forwards to", which is
  // why the per-iface list of `cards` is empty for it and the block used to disappear entirely.
  const wdttInsts = !iface ? (snap.wdtt || []).filter(w => w && w.iface)
                           : (snap.wdtt || []).filter(w => w && w.iface === iface);
  const csqttInsts = !iface ? (snap.csqtt || []).filter(c => c && c.iface)
                            : (snap.csqtt || []).filter(c => c && c.iface === iface);
  // drag-to-reorder turn-proxies + WDTT + csqtt instances together (node view only; per-interface view is a
  // filtered subset). Self-contained-kind ids are namespaced ('wdtt:'/'csqtt:'<iface>) so they never clash.
  const _turnOrder = orderById([...cards.map(tp => tp.service), ...wdttInsts.map(w => "wdtt:" + w.iface), ...csqttInsts.map(c => "csqtt:" + c.iface)], nrec.turn_order, x => x);
  // a failover node (docs/FAILOVER-PLAN.md §12.5): its proxies and servers are its primary's copies — no new one, no order
  // of its own (the hook still runs: a hook is never skipped), no request of the mirror's to cancel
  const roWhy = foRoWhy(node);
  const tReorder0 = useReorder(iface ? [] : _turnOrder, ids => mutate({
    patch: s => { const nn = (s.nodes || []).find(x => x.id === node); if (nn) nn.turn_order = ids; },
    call: () => api.saveOrder({ kind: "turn", node, order: ids }),
  }));
  const tReorder = roWhy ? null : tReorder0;
  if (iface && !cards.length && !wdttInsts.length) return null;   // interface view with nothing to show → no block
  const blocked = (Store.recon.nodeStatus[node] !== "live") || inProc(nrec.proc_status);
  // arch gate: grey out "Setup proxy" ONLY when the node explicitly reports no build for its CPU arch (turn_arch_ok===false).
  // Unknown/absent never blocks — the node's own download is the real gate, so a valid box is never wrongly refused.
  const archNo = nrec.turn_arch_ok === false;
  const archTip = T("No turn-proxy build for this node's architecture{v1} — only amd64 and arm64 are supported.", { v1: nrec.arch ? " (" + nrec.arch + ")" : "" });
  // client-optimistic installs: a FULL card with the entered data, dimmed + "installing", shown the instant
  // Install is clicked — until the node reports the real proxy (in `all`) or it goes stale. Keyed by service.
  const _tpfx = node + "|";
  for (const k of Object.keys(Store.turnNew)) { if (!k.startsWith(_tpfx)) continue; const s = k.slice(_tpfx.length); if (all.some(t => t.service === s) || (Date.now() - (Store.turnNew[k].at || 0) > 900000)) delete Store.turnNew[k]; }
  const optTurns = iface ? [] : Object.keys(Store.turnNew).filter(k => k.startsWith(_tpfx)).map(k => ({ svc: k.slice(_tpfx.length), d: Store.turnNew[k] })).filter(o => !all.some(t => t.service === o.svc));
  const optSvcs = new Set(optTurns.map(o => o.svc));
  const optCard = (svc, d) => { const lp = portOf(d.connect); const fronted = Object.keys(metas).find(i => String((metas[i] || {}).listen_port) === lp); const ftype = (fronted && metas[fronted].awg_params && Object.keys(metas[fronted].awg_params).length) ? "awg" : "wg";
    return html`<div class="ifcard tp down" key=${"new:" + svc}>
      <div class="ifcard-top"><span class=${"iftype turn tf-" + turnFork(svc)}>${T("val|turn")}</span><span class="ifname">${d.title || forkLabel(turnFork(svc))}</span><span class="grow"></span>${fetchOf(nrec, svc) !== undefined ? html`<${FetchTag} f=${fetchOf(nrec, svc)} turn=${true}/>` : html`<${CmdErr} err=${(nrec.cmd_errors || {})[svc]}/><${StatusTag} cls="tg-pending" icon="clock" label="pending" title=${T("Assigned — waiting for the node to pick it up and install it")}/>`}${roWhy ? null : html`<button class="xbtn" title=${T("Cancel this request")} onClick=${() => { delete Store.turnNew[node + "|" + svc]; cancelTurn(node, { service: svc }); }}><${Ic} i="x"/></button>`}</div>
      <div class="ifcard-rows">
        <div class="ifrow"><span class="l">${T("Turn-proxy fork")}</span><span class="r">${forkLabel(turnFork(svc))}</span></div>
        <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${d.listen || "—"}</span></div>
        <div class="ifrow"><span class="l">${T("Forwards to")}</span><span class="r">${fronted ? html`<a class=${"tg tg-" + ftype + awg3Cls(node, fronted)} ...${awg3Tip(node, fronted)} href=${"#/node/" + encodeURIComponent(node) + "/" + encodeURIComponent(fronted)} onClick=${e => e.stopPropagation()}>${fronted}</a>` : (d.connect || "—")}</span></div>
      </div></div>`; };
  return html`<${Panel} icon="relay" title=${title} tone="turn" count=${cards.length + optTurns.length + wdttInsts.length + csqttInsts.length}
      actions=${nrec.turn_manage ? html`<${Fragment}>${(() => {
        // Servers on THIS node that are behind. The header badge speaks for the fleet; an operator looking at
        // one node should not have to open it to find out whether this box is the one that is stale. Node view
        // only (`!iface`): an update covers every instance of that fork on the node, so showing it on a single
        // interface would imply a scope it does not have. The sheet opens filtered, so this count is the count
        // you then see. Facts before verbs — it sits left of the gear and the setup button.
        const _u = iface ? [] : (Store.turnUpdates || []).filter(r => r.node === node);
        return _u.length ? html`<button class="btn btn-mini updbtn" title=${T("Deployed servers on this node are behind their newest build — review and update")} onClick=${() => openTurnUpdates(node)}><${Ic} i="download"/> ${plural(_u.length, "update")}</button>` : null;
      })()}<button class="btn btn-mini ico" title=${T("These turn proxies' live logs")} onClick=${() => openLogs({ nodes: [node], src: TURN_SOURCES })}><${Ic} i="doc"/></button><button class="btn btn-mini ico" title=${T("Turn-proxy settings in Settings → Turn proxies")} onClick=${() => goSettings("turn")}><${Ic} i="gear"/></button>${_canFrontTurn && !(iface && isSelfContainedName(iface)) && !roWhy ? html`<button class="btn btn-mini" disabled=${blocked || archNo} title=${blocked ? T("Unavailable while the node is down / converting") : archNo ? archTip : ""} onClick=${() => openSetupTurn(node, iface)}><${Ic} i="plus"/> ${isMobile() ? T("rowact|New") : T("Setup new proxy")}</button>` : null}<//>` : null}>
    ${/* The REASON is not universal, though the symptom is. "No Docker socket was mounted" is the
          bare-metal-installer answer; on a declaratively-managed node it is simply false, and an
          operator sent looking for a socket mount they never made loses an afternoon. Key the reason
          off `platform` — T-P1 shipped it INSTEAD of the `managed_by` field the plan first named. */""}
    ${/* a failover node's read-only sentence: the node page says it once at its top (fo-hide-serving F2) */""}
    ${(!iface && !nrec.turn_manage) ? html`<div class="notice"><${Ic} i="info"/><span>${nrec.declarative
      ? Trich("Turn-proxy management is *off* on this node — its configuration has it off (*turnManage*), so these are read-only here. Turn it on there and rebuild, or manage them on the box directly.")
      : Trich("Turn-proxy management is *off* on this node — no Docker socket was mounted at install (*TURN_MANAGE=manual*), so these are read-only here. Add, edit or restart them on the box directly.")}</span></div>` : null}
    <div class="ifgrid" ...${iface || !tReorder ? {} : tReorder.container()}>${iface
      ? html`<${Fragment}>
          ${wdttInsts.map(w => html`<${WdttCard} key=${"wdtt:" + w.iface} node=${node} w=${w} reorder=${null}/>`)}
          ${csqttInsts.map(c => html`<${CsqttCard} key=${"csqtt:" + c.iface} node=${node} c=${c} reorder=${null}/>`)}
          ${cards.map(tp => html`<${TurnCard} key=${tp.service} node=${node} tp=${tp} nrec=${nrec} metas=${metas} showForwards=${false} reorder=${null}/>`)}
        <//>`
      : _turnOrder.map(id => {
          const w = id.indexOf("wdtt:") === 0 ? wdttInsts.find(x => "wdtt:" + x.iface === id) : null;
          if (w) return html`<${WdttCard} key=${id} node=${node} w=${w} reorder=${tReorder}/>`;
          const c = id.indexOf("csqtt:") === 0 ? csqttInsts.find(x => "csqtt:" + x.iface === id) : null;
          if (c) return html`<${CsqttCard} key=${id} node=${node} c=${c} reorder=${tReorder}/>`;
          const tp = cards.find(t => t.service === id);
          return tp ? html`<${TurnCard} key=${tp.service} node=${node} tp=${tp} nrec=${nrec} metas=${metas} showForwards=${true} reorder=${tReorder}/>` : null;
        })}
    ${optTurns.map(o => optCard(o.svc, o.d))}
    ${!iface ? Object.entries(nrec.turn_pending || {}).filter(([s]) => !all.some(t => t.service === s) && !optSvcs.has(s)).map(([s, act]) => html`<div class="ifcard tp pending"><div class="ifcard-top"><span class="iftype turn">${T("val|turn")}</span><span class="ifname">${forkLabel(turnFork(s))}</span><span class="grow"></span>${fetchOf(nrec, s) !== undefined ? null : html`<${CmdErr} err=${(nrec.cmd_errors || {})[s]}/>`}${act === "delete" ? html`<span class="tg-busy del">${T("deleting…")}</span>` : fetchOf(nrec, s) !== undefined ? html`<${FetchTag} f=${fetchOf(nrec, s)} turn=${true}/>` : html`<span class="tg tg-pending"><${Ic} i="clock"/>${T("tag|pending")}</span>`}${roWhy ? null : html`<button class="xbtn" title=${T("Cancel this request")} onClick=${() => cancelTurn(node, { service: s })}><${Ic} i="x"/></button>`}</div></div>`) : null}
    ${!iface ? (nrec.turn_onboarding || []).map(p => html`<div class="ifcard tp pending"><div class="ifcard-top"><span class="iftype turn">${T("val|turn")}</span><span class="ifname">${T("adopting…")}</span><span class="grow"></span><${CmdErr} err=${(nrec.cmd_errors || {})[p]}/><span class="tg-busy">${T("adopting…")}</span>${roWhy ? null : html`<button class="xbtn" title=${T("Cancel this request")} onClick=${() => cancelTurn(node, { path: p })}><${Ic} i="x"/></button>`}</div><div class="ifcard-rows"><div class="ifrow"><span class="l faint" style="word-break:break-all">${p}</span></div></div></div>`) : null}
    </div>
  <//>`;
}

// master switch: turn-proxy UI is shown unless explicitly disabled in Panel settings → Turn proxies.


const _forkTag = svc => {
  // A self-contained VK-turn server (WDTT/csqtt) collects relay IPs too; its service is `swg-<kind>-<iface>`, which
  // turnFork can't parse. Resolve the running instance to its actual fork (WDTT has several; csqtt is single) so it
  // renders a proper fork tag at parity with the turn-proxies, falling back to the kind's default fork.
  const scm = /^swg-(wdtt|csqtt)-/.exec(String(svc || ""));
  if (scm) {
    const kind = scm[1];
    let fork = "";
    for (const nid of Object.keys(Store.stats || {})) {
      const inst = ((Store.stats[nid] || {})[kind] || []).find(x => x && x.service === svc);
      if (inst) { fork = inst.fork || ""; break; }
    }
    if (!fork) fork = kind === "csqtt" ? "csqtt" : "amurcanov";
    const label = forkLabel(fork);
    return html`<span class="tg tg-turn" style=${"--tfc:" + (turnColor(fork) || WDTT_COLOR)}>${label}</span>`;
  }
  return html`<span class="tg tg-turn" style=${"--tfc:" + turnColor(turnFork(svc))}>${forkLabel(turnFork(svc))}</span>`;
};
const _lastSeen = last => last ? T("{v1} ago", { v1: seen(Math.max(0, Math.floor(Date.now() / 1000) - last)) }) : "—";

// The "Turn IPs" header control on the turn-edit modal: the unique remote peers reaching THIS proxy. A client
// never dials a proxy directly — it goes through a VK TURN server which relays to us — so these are VK relays.
// The active count comes from the live snapshot (no fetch); the hover bubble lists them (green dot = online) with
// a Flush that drops the offline ones. `src_ips` is node-collected (nft); history persists on the panel.
// Socket drops beside the Turn IPs control, on every sheet that fronts a listening server — turn-proxy,
// WDTT and csqtt alike. Shown even at zero: this is a detail sheet an operator opened deliberately, and
// "0" is the answer to "is it dropping?" — the scannable CARD is where a clean row would be noise.
//
// ⚠️ A RATE, NOT A PERCENTAGE. /proc/net/udp reports no received count, so there is no denominator, and
// putting a "%" here would invent one — the exact mistake `peak` made with a 5-second sample. The bubble
// carries the counts.
export function ProxyDropsHeader({ node, svc }) {
  useStore();
  const d = ((Store.stats[node] || {}).turn_drops || {})[svc];
  if (!d) return null;                 // no UDP socket found (TCP-mode, or not listening) → absent, never a false zero
  const r = d.per_min || 0;
  return html`<${ProxyDropsPop} d=${d} service=${svc} alignRight=${true}
    trigger=${html`<span class="turnips-hd pxdrop-hd">${T("Drops")} · <b style=${"color:" + lossColor(Math.min(5, r / 20))}>${
      r ? dropRate(r) + T("unit|/min") : "0"}</b></span>`}/>`;
}

// One proxy's collected VK relay IPs, live: the header's count and bubble, and on a phone the sheet its tap opens, each read it
// for themselves — a sheet built from the header's values at the tap never changed again (review F54: still "No connections seen
// yet" after the list arrived, flushed IPs still listed).
function useTurnIps(node, svc) {
  useStore();
  const [data, setData] = useState(null);
  const load = () => api.turnIps().then(r => setData(r && r.ok ? ((r.data.nodes || {})[node] || {}) : {})).catch(() => setData({}));
  useEffect(() => { load(); }, [node]);
  const _snap = Store.stats[node] || {};
  // a turn-proxy OR a self-contained VK-turn server (WDTT/csqtt) — all key their captured relay IPs off `service`
  const _ent = (_snap.turn_proxies || []).find(t => t.service === svc)
            || (_snap.wdtt || []).find(w => w && w.service === svc)
            || (_snap.csqtt || []).find(c => c && c.service === svc);
  const active = new Set(_ent ? (_ent.src_ips || []) : []);
  const recs = data || {};
  const ips = new Set([...Object.keys(recs).filter(ip => (recs[ip].by || []).includes(svc)), ...active]);
  const all = [...ips].map(ip => ({ ip, last: (recs[ip] || {}).last, on: active.has(ip) }))
    .sort((a, b) => (a.on === b.on ? (b.last || 0) - (a.last || 0) : a.on ? -1 : 1));
  const rows = all.slice(0, 10);   // show at most 10 here — the full list lives in Settings
  const offlineN = all.filter(r => !r.on).length;   // only OFFLINE recorded IPs are flushable (online are kept)
  const flush = () => openConfirm({ title: T("Flush offline recorded IPs"), confirmLabel: T("Flush"), danger: true,
    body: Trich(T("Remove {count} offline recorded for *this turn-proxy only*. Currently-online relays are kept, and other proxies are untouched.", { count: plural(offlineN, "IP") })),
    onConfirm: async () => { await api.turnIpsFlush({ node, service: svc }); load(); } });   // service-scoped on the backend → this proxy's offline IPs only
  const tipRows = () => html`${rows.length ? html`<${Fragment}>
      ${rows.map(r => html`<div class="tipbub-row" key=${r.ip}><span class=${"tipdot" + (r.on ? " on" : "")}></span><span class="tipbub-ip">${r.ip}</span><span class="grow"></span><span class="tipbub-when">${r.on ? T("val|online") : _lastSeen(r.last)}</span></div>`)}
      ${all.length > rows.length ? html`<div class="tipbub-more">${T("+{n} more in Settings", { n: all.length - rows.length })}</div>` : null}
      ${offlineN ? html`<button class=${"tipbub-flush" + (isMobile() ? " btn btn-danger" : "")} onClick=${flush}><${Ic} i="trash"/> ${T("Flush offline recorded IPs")}</button>` : null}
    <//>`
      : html`<div class="tipbub-empty">${data === null ? T("Loading…") : T("No connections seen yet.")}</div>`}`;
  return { active, tipRows };
}
// a phone: the list in a sheet, as the desktop's hover shows it, Settings one button away (operator, 2026-10-29: "don't take me to
// settings directly")
function TurnIpsSheet({ node, svc }) {
  const { tipRows } = useTurnIps(node, svc);
  return html`<${Sheet} title=${T("Collected VK IPs")} noGuard=${true} foot=${html`<button class="btn btn-ghost" onClick=${() => goSettingsTurnIps()}><${Ic} i="gear"/> ${T("Open Settings")}</button>
      <button class="btn btn-ghost" onClick=${closeModal}>${T("Close")}</button>`}>
    <div class="m-tiplist">${tipRows()}</div><//>`;
}
export function TurnIpsHeader({ node, svc }) {
  const { active, tipRows } = useTurnIps(node, svc);
  const label = html`${T("Turn IPs")}${active.size ? html` · <b>${active.size}</b>` : ""}`;
  if (isMobile()) return html`<span class="turnips-wrap"><span class="turnips-hd" role="button" onClick=${() => pushModal(html`<${TurnIpsSheet} node=${node} svc=${svc}/>`)}>${label}</span></span>`;
  const trigger = html`<span class="turnips-hd" onClick=${() => goSettingsTurnIps()}>${label}</span>`;
  return html`<${Popover} hoverOnly cls="turnips-wrap" popCls="turnips-pop" trigger=${trigger}>
    <div class="onpop-h">${T("Collected VK IPs")}</div>
    ${tipRows()}
  <//>`;
}

// The "Collected IPs" grid in Settings → Turn proxies: every unique VK relay IP across the fleet's proxies,
// sorted by Last (online first), with per-row delete and a fleet-wide "Flush …" that keeps the online ones.
export function TurnCollectedIps() {
  const [show, setShow] = useState(false);   // collapsed by default (advtoggle concept) — fetch on first expand
  const [data, setData] = useState(null);
  const secRef = useRef(null);
  const load = () => api.turnIps().then(r => setData(r && r.ok ? (r.data.nodes || {}) : {})).catch(() => setData({}));
  useEffect(() => { if (show && data === null) load(); }, [show]);
  useEffect(() => {   // deep-linked from a "Turn IPs" header → expand + scroll into view
    if (takePendingTurnIps()) { setShow(true); setTimeout(() => secRef.current && secRef.current.scrollIntoView({ behavior: "smooth", block: "center" }), 150); }
  }, []);
  const rows = [];
  for (const [nid, ips] of Object.entries(data || {}))
    for (const [ip, rec] of Object.entries(ips))
      rows.push({ nid, ip, last: rec.last, by: rec.by || [], on: (rec.active_by || []).length > 0 });
  rows.sort((a, b) => (a.on === b.on ? (b.last || 0) - (a.last || 0) : a.on ? -1 : 1));   // default: Last (online first)
  const del = async (nid, ip) => { await api.turnIpsFlush({ node: nid, ip }); load(); };
  const flushAll = () => openConfirm({ title: T("Flush recorded IP history"), confirmLabel: T("Flush"), danger: true,
    body: T("Flush the collected turn-proxy IP history across the fleet? The currently-online IPs are kept."),
    onConfirm: async () => { await api.turnIpsFlush({}); load(); } });
  return html`<${Fragment}>
    <button type="button" ref=${secRef} class="advtoggle" style="margin-top:18px" onClick=${() => setShow(a => !a)}><span class="advcaret">${show ? "▾" : "▸"}</span> ${T("Collected IPs")}${show && rows.length ? html` <span class="count">${rows.length}</span>` : ""}</button>
    ${show ? html`<${Fragment}>
    <p class="hint" style="margin:8px 0 10px">${T("Unique VK server IPs the nodes collected via turn-proxies.")}</p>
    ${data === null ? html`<div class="hint">${T("Loading…")}</div>`
      : rows.length ? html`<${Fragment}>
        <div class="tipgrid">
          <div class="tipgrid-h"><span>${T("Turn IP")}</span><span>${T("Last")}</span><span>${T("Collected by")}</span><span></span></div>
          ${rows.map(r => html`<div class="tiprow" key=${r.nid + "|" + r.ip}>
            <span class="tip-ip"><span class=${"tipdot" + (r.on ? " on" : "")}></span>${r.ip}</span>
            <span class="tip-last">${r.on ? T("val|online") : _lastSeen(r.last)}</span>
            <span class="tip-by">${r.by.map(_forkTag)}</span>
            <button class="xbtn" title=${T("Delete this IP record")} onClick=${() => del(r.nid, r.ip)}><${Ic} i="x"/></button>
          </div>`)}
        </div>
        <div class="tipfoot"><button class="btn btn-mini warn" onClick=${flushAll}><${Ic} i="trash"/> ${T("Flush turn-proxies history")}</button></div>
      <//>`
      : html`<div class="hint">${T("No turn-proxy connections collected yet.")}</div>`}
    <//>` : null}
  <//>`;
}

// ── turn-proxy management (manage modal + onboard) — only on nodes reporting turn_manage ──
// ── turn-proxy management (manage modal + onboard) — only on nodes reporting turn_manage ──
export function openTurnManage(node, tp) { openModal(html`<${TurnManageSheet} node=${node} tp=${tp}/>`); }
export function TurnManageSheet({ node, tp }) {
  const svc = tp.service;
  const lis = tp.listen || "";
  const lh = lis.includes(":") ? lis.slice(0, lis.lastIndexOf(":")) : lis;
  const lp = lis.includes(":") ? lis.slice(lis.lastIndexOf(":") + 1) : "";
  const con = tp.connect || "";
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const snap = Store.stats[node] || {};
  const isBridge = nrec.kind === "docker" && (nrec.net_mode || "host") === "bridge";
  // node's PUBLIC endpoint (what clients dial): on a bridge node the reported nrec.ips are container-private (and
  // filtered out), so surface the public endpoint so the LISTEN-IP dropdown offers it — noded rebinds it to
  // 0.0.0.0 inside the netns, so binding "the public IP" works there despite it not being a local container address.
  const epIp = (() => { for (const b of Object.values(snap.interfaces || {})) { const ep = (b.meta || {}).endpoint || ""; if (ep) return ep.includes(":") ? ep.slice(0, ep.lastIndexOf(":")) : ep; } return ""; })();
  const ips = ipChoices(nrec, epIp);
  const wasAuto = (nrec.turn_auto || []).includes(svc);
  const lInit = wasAuto ? HOST_AUTO : ips.includes(lh) ? lh : "__custom__";
  const [lsel, setLsel] = useState(lInit);
  const [lcustom, setLcustom] = useState(lInit === "__custom__" ? lh : "");
  const [lport, setLport] = useState(lp);
  const tperr = portErrMsg(node, lport, [lp]);   // live listen-port collision check (this proxy's own port doesn't count)
  const allIfaces = Object.entries(snap.interfaces || {})
    .map(([n, b]) => ({ name: n, port: String((b.meta || {}).listen_port || ""), sys: !!(b.meta || {}).system || n.startsWith("swg_") || isSelfContainedName(n), awg: !!Object.keys((b.meta || {}).awg_params || {}).length,
                        awg3: awgGen(node, n) === "3.1" }))   // the version the panel's record gives it — what its clients are handed
    .filter(i => i.port && !i.sys);   // turn proxies forward to USER interfaces only — never the system/mesh link (swg_*)
  // this proxy's fork is fixed here; a WireGuard-only fork can't front an AmneziaWG interface → hide awg ones — and a fork
  // whose app carries AmneziaWG 2.0 only (WINGS-N) can't front a 3.1 one, which the panel refuses (docs/AWG3-PLAN.md D-apps)
  const fork = turnFork(svc);
  const ifaces = allIfaces.filter(i => (forkSupportsAwg(fork) || !i.awg) && (forkSupportsAwg3(fork) || !i.awg3));
  const hideAwg = !forkSupportsAwg(fork) && allIfaces.some(i => i.awg);
  const hideAwg3 = forkSupportsAwg(fork) && !forkSupportsAwg3(fork) && allIfaces.some(i => i.awg3);
  const conPort = con.includes(":") ? con.slice(con.lastIndexOf(":") + 1) : con;
  const conHost = con.includes(":") ? con.slice(0, con.lastIndexOf(":")) : "";
  // only a LOCAL target is one of this node's interfaces: "10.0.0.5:51820" is a custom target that happens to share
  // a port, and must not open as the local wg0 (a Save would have rewritten it to 127.0.0.1)
  const match = /^(127(\.\d{1,3}){3}|localhost|\[::1\]|::1|0\.0\.0\.0)?$/.test(conHost) ? ifaces.find(i => i.port === conPort) : null;
  const [fwd, setFwd] = useState(match ? match.name : "__custom__");
  const [custom, setCustom] = useState(con || "127.0.0.1:");
  const [params, setParams] = useState(tp.params != null ? tp.params : (tp.wrap_key ? "-wrap-key " + tp.wrap_key : ""));   // i18n-keys: CLI flags — the operator types these
  const [openSec, setOpenSec] = useState(null);   // the strip's open section — null | "server" | "version"
  const origParams = tp.params != null ? tp.params : (tp.wrap_key ? "-wrap-key " + tp.wrap_key : "");   // i18n-keys: CLI flags — the operator types these
  const [title, setTitle] = useState(shownTitle("t|" + node + "|" + svc, tp.title));   // honour a just-saved optimistic title
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const blocked = (Store.recon.nodeStatus[node] !== "live") || inProc(nrec.proc_status);   // node down / mid re-install / convert / update → disable every action here, same as the node-detail buttons
  const dis = busy || blocked;
  // a failover node's proxy (§12.5): the sheet shows it (its Turn IPs, drops and throughput are B's own); it edits nothing,
  // but a down copy keeps Reinstall — the updates door B keeps open (R3)
  const roWhy = foRoWhy(node);
  const fail = t => { setBusy(false); setMsg({ k: "err", t }); };
  const isCustom = fwd === "__custom__";
  const isAuto = lsel === HOST_AUTO;
  // still Auto: the saved address stands until the panel moves it, so an untouched sheet has nothing to save
  const lhost = isAuto && wasAuto ? lh : turnHostVal(node, lsel, lcustom);
  // Where it listens for that host — the node's own answer for the saved one (tp.bind), a prediction for an edit.
  const [pin, setPin] = useState(tp.bind_ip || "");   // Listen on ("" = Auto)
  const lst = useListenState(node, lhost, lh, tp.bind, pin);
  const installed = tp.version || "";
  const installing = !!tp.installing;
  const failed = !!tp.failed;
  const stopped = !!tp.stopped;
  const looping = turnLooping(tp);
  const owner = turnOwner(svc);
  const doReinstall = async (verb, tag) => {
    // `verb` stays a CANONICAL id — it is compared below — and is translated only where it is shown. It
    // used to be both at once, so the status line and the toast rendered English inside a Russian panel,
    // via a .toLowerCase() that is itself an English-only assumption about how a word starts a sentence.
    const shown = verb === "update" ? T("val|update") : T("val|reinstall");
    setBusy(true); setMsg({ k: "work", t: shown + "…" });
    if (verb === "update") turnUpdating[node + "|" + svc] = Date.now() + 120000;   // card shows "updating" (not "installing") while it applies
    const r = await api.turnReinstall({ node, service: svc, owner, ...(tag ? { tag } : {}) });
    if (!r.ok) { delete turnUpdating[node + "|" + svc]; return fail(srvText(r) || T("Request failed.")); }
    closeModal(); await Store.poll();
    toast(T("Turn-proxy {verb} requested — applies on the node's next sync.", { verb: shown }), "ok");
  };
  const save = async () => {
    if (!lhost) return fail(isAuto ? T("This node has no address yet — enter a host.") : T("Listen IP is required."));
    if (!/^\d+$/.test(lport.trim())) return fail(T("Listen port must be a number."));
    let connect;
    if (isCustom) { connect = custom.trim(); if (!/:\d+$/.test(connect)) return fail(T("Forward-to must be host:port.")); }
    else {
      const fi = ifaces.find(i => i.name === fwd);
      if (!fi) return fail(T("That interface is no longer on this node — pick another."));   // left the report while the sheet was open
      // the interface it already forwards to keeps its saved spelling ("localhost:51820"), so a title edit stays title-only
      connect = (match && fwd === match.name) ? con : "127.0.0.1:" + fi.port;
    }
    const newListen = lhost + ":" + lport.trim();
    // title-only change → OPTIMISTIC: a cosmetic panel-side label, so close immediately + save in the background
    // (no status, no node round-trip, the proxy keeps running). Other field changes go the proper pending route.
    const titleOnly = newListen === (tp.listen || "") && connect === (tp.connect || "") && params.trim() === origParams.trim() && pin === (tp.bind_ip || "") && isAuto === wasAuto;
    if (titleOnly) {
      if (title.trim() === (tp.title || "")) { closeModal(); return toast(T("No changes."), "ok"); }
      // sent before the sheet closes (q189 SPA-3): a refused title stays here, in the panel's words
      const r = await sheetSend(() => api.turnTitle({ node, service: svc, title: title.trim() }), errMsg(setMsg), setBusy);
      if (!r.ok) return;
      pushOptTitle("t|" + node + "|" + svc, title.trim());   // show the new title on the card immediately
      closeModal(); await Store.poll(); toast(T("Title saved — the proxy keeps running."), "ok");
      return;
    }
    setBusy(true); setMsg({ k: "work", t: T("saving…") });
    const body = { node, service: svc, listen: newListen, host_auto: isAuto, connect, params: params.trim(), title: title.trim(),
                   ...(pin !== (tp.bind_ip || "") ? { bind_ip: pin } : {}) };
    const r = await api.turnManage(body);
    if (!r.ok) return fail(srvText(r) || T("Request failed."));
    closeModal(); await Store.poll();
    toast(T("Turn-proxy update requested — applies on the node's next sync."), "ok");
  };
  const randKey = () => {
    const a = new Uint8Array(32); crypto.getRandomValues(a);
    copy(Array.from(a, b => b.toString(16).padStart(2, "0")).join(""), T("Random 64-hex key copied — paste it into the parameters"));
  };
  // enable Save only when something would actually change (any field, or the inline client picker) — mirrors save()'s own diff
  const _mConnect = isCustom ? custom.trim() : (match && fwd === match.name) ? con   // the same rule save() applies
    : (((ifaces.find(i => i.name === fwd)) || {}).port ? "127.0.0.1:" + ifaces.find(i => i.name === fwd).port : (tp.connect || ""));
  const turnDirty = (lhost + ":" + lport.trim()) !== (tp.listen || "")
    || _mConnect !== (tp.connect || "")
    || params.trim() !== origParams.trim()
    || pin !== (tp.bind_ip || "")
    || isAuto !== wasAuto
    || title.trim() !== (tp.title || "");
  const gear = html`<button class="iconbtn sheet-verset" title=${T("Version, rollback & server defaults for {v1}", { v1: forkLabel(turnFork(svc)) })} onClick=${() => openServerDefaults(turnFork(svc))}><${Ic} i="gear"/></button>`;
  const extras = html`<${ProxyDropsHeader} node=${node} svc=${svc}/><${TurnIpsHeader} node=${node} svc=${svc}/>`;
  const mh = isMobile() ? mTurnHead("TURN", (title || "").trim() || forkLabel(turnFork(svc)), forkLabel(turnFork(svc)), installed, gear, extras) : null;
  return html`<${Sheet} title=${mh ? mh.title : html`${turnSheetTitle(forkLabel(turnFork(svc)), title)}${installed ? html` <span class="sheet-ver">${installed}</span>` : ""}${gear}`} width=${664} headExtra=${mh ? mh.headExtra : extras} noGuard=${!!roWhy}
    foot=${html`<${Fragment}>
      ${roWhy ? null : html`<button class="btn btn-ghost danger" disabled=${dis} onClick=${() => openModal(html`<${DeleteTurnSheet} node=${node} service=${svc} label=${forkLabel(turnFork(svc))}/>`)}><${Ic} i="trash"/>${T("Delete")}</button>`}
      ${stopped
        ? roWhy ? null : html`<button class="btn btn-ghost" disabled=${dis} title=${T("Start the service on the node")} onClick=${() => { startTurn(node, svc); closeModal(); }}><${Ic} i="play"/> ${(isMobile() ? T("rowact|Start") : T("Start service"))}</button>`
        : installing
        ? html`<button class="btn btn-ghost" disabled=${true} title=${T("Installing…")}><${Ic} i="download"/> ${T("Reinstall")}</button>`
        // a looping proxy keeps Stop + Restart however its state flickers between crashes — systemd is still
        // retrying it, so those are the controls that act on it, and a footer that swapped to Reinstall on every
        // crash would blink as badly as the verdict once did
        : ((!turnDown(tp) || looping) && !failed)
        ? roWhy ? null : html`<${Fragment}>
            <button class="btn btn-ghost" disabled=${dis} title=${T("Stop the service on the node (stays down until started)")} onClick=${() => { stopTurn(node, svc); closeModal(); }}><${Ic} i="stop"/> ${(isMobile() ? T("rowact|Stop") : T("Stop service"))}</button>
            <button class="btn btn-ghost" disabled=${dis} title=${T("Restart the service on the node")} onClick=${() => { restartTurn(node, svc); closeModal(); }}><${Ic} i="refresh"/> ${(isMobile() ? T("rowact|Restart") : T("Restart service"))}</button>
          <//>`
        // down and not looping: most often a process that died and that systemd will not start again — a Go server
        // killed by SIGPIPE when its journal stream closed is a CLEAN exit to it (msk-forge 2026-12-02, four proxies
        // down 32 h). Restart starts it again on the binary it has; Reinstall also fetches the fork's latest release
        // into the binary every proxy of that fork shares, so it stays the second choice. A failed install keeps
        // Reinstall alone, and so does a failover copy: the panel takes only a reinstall for one (failover_ro_refusal).
        : html`<${Fragment}>
            ${(failed || roWhy) ? null : html`<button class="btn btn-ghost" disabled=${dis} title=${T("Restart the service on the node")} onClick=${() => { restartTurn(node, svc); closeModal(); }}><${Ic} i="refresh"/> ${(isMobile() ? T("rowact|Restart") : T("Restart service"))}</button>`}
            <button class="btn btn-ghost" disabled=${dis} title=${T("Re-download the binary and start the service on the node")} onClick=${() => doReinstall("reinstall")}><${Ic} i="download"/> ${T("Reinstall")}</button>
          <//>`}
      <span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${roWhy ? T("Close") : T("Cancel")}</button>
      ${roWhy ? null : html`<button class="btn btn-primary" disabled=${dis || !!tperr || !turnDirty} title=${tperr || (!turnDirty ? T("No changes to save") : "")} onClick=${save}>${T("Save")}</button>`}</>`}>
    ${roWhy ? html`<div class="notice" style="margin-bottom:16px"><${Ic} i="info"/><span>${roWhy}</span></div>` : null}
    ${looping ? html`<div class="notice warn" style="margin-bottom:16px"><${Ic} i="warn"/><span>${turnLoopText(tp)}</span></div>` : null}
    ${blocked ? html`<div class="notice warn" style="margin-bottom:16px"><${Ic} i="warn"/><span>${T("This node is busy or offline")}${nrec.proc_status ? html` (${procLabel(nrec.proc_status)})` : ""}${T(" — turn-proxy actions are disabled until it's reporting again.")}</span></div>` : null}
    <${RangedHistory} node=${node} kind="throughput" h=${60} fetch=${r => api.turnSeries(node, turnFork(svc), r).then(x => x && x.ok ? x.data : {})}/>
    <div class="iface-intro" style="margin-top:8px">
      <div>${T("Changing any field rewrites the unit's ExecStart on the node and restarts it.")}</div>
      <div>${Trich("The parameters below are placed verbatim after `-connect` — wrap key, wrap mode, any flags the fork supports.")}</div>
    </div>
    <div class="field"><label>${T("col|Title")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input value=${title} onInput=${e => setTitle(e.target.value)} placeholder=${forkLabel(fork)} autocomplete="off"/></div>
    <div class="row2">
      <div class="field"><label>${T("Endpoint host / IP")}</label>
        <${IpPicker} auto=${turnAutoLabel()} ips=${ips} sel=${lsel} setSel=${setLsel} custom=${lcustom} setCustom=${setLcustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/>
        <${ListenHint} st=${lst} auto=${isAuto && { host: lhost }} fallback=${turnDialFallback(node, isCustom ? fwdByPort(allIfaces, custom) : fwd)}/></div>
      <div class="field"><label>${T("Listen port")}</label><input class=${tperr ? "bad" : ""} value=${lport} onInput=${e => setLport(e.target.value)} placeholder="57000"/>${tperr ? html`<div class="hint err">${tperr}</div>` : null}</div>
    </div>
    <${ListenOnField} node=${node} value=${pin} onChange=${setPin}/>
    <${ListenNotice} st=${lst} auto=${isAuto && node}/>
    <div class="field"><label>${T("Forwards to")}</label>
      <${Dropdown} className="selwrap" value=${fwd} onChange=${v => setFwd(v)} ariaLabel=${T("Forward to")}
        options=${[...ifaces.map(i => ({ value: i.name, label: i.name + " · 127.0.0.1:" + i.port })),
                   { value: "__custom__", label: T("Custom IP:Port…") }]}/>
      ${hideAwg ? html`<div class="hint">${T("{v1} is WireGuard-only — AmneziaWG interfaces are hidden.", { v1: forkLabel(fork) })}</div>` : null}
      ${hideAwg3 ? html`<div class="hint">${T("{v1} serves an app that carries AmneziaWG 2.0 only — AmneziaWG 3.1 interfaces are hidden.", { v1: forkLabel(fork) })}</div>` : null}
    </div>
    ${isCustom ? html`<${Fragment}>
      <div class="field"><input value=${custom} onInput=${e => setCustom(e.target.value)} placeholder="127.0.0.1:51820" autocomplete="off"/></div>
      <div class="notice warn" style="margin:-6px 0 16px"><${Ic} i="warn"/><span>${T("This forwards to a port with no managed interface behind it. Make sure a wg/awg interface is really listening there, or clients reach the proxy but get no tunnel.")}</span></div>
    <//>` : null}
    <${Disclosure} title=${T("Server parameters")} open=${openSec === "server"} onToggle=${() => setOpenSec(s => s === "server" ? null : "server")}>
      <${TurnParamsEditor} fork=${fork} node=${node} value=${params} onChange=${setParams} listen=${(lhost || "server_ip") + ":" + (lport || "port")} connect=${isCustom ? (custom || "interface_ip:port") : ("127.0.0.1:" + (((ifaces.find(i => i.name === fwd)) || {}).port || "port"))}/>
    <//>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}
export function DeleteTurnSheet({ node, service, label }) {
  const [txt, setTxt] = useState(""); const [busy, setBusy] = useState(false);
  const phrase = T("DELETE {v1}", { v1: label });
  const ok = txt === phrase;
  const del = async () => {
    if (!ok || busy) return; setBusy(true);
    const r = await api.turnDelete({ node, service });
    if (!r.ok) { setBusy(false); return toast(srvText(r) || T("Failed."), "err"); }
    closeModal(); await Store.poll();
    toast(T("Turn-proxy removal requested — the node stops + removes it on its next sync."), "ok");
  };
  return html`<${Sheet} title=${T("Delete turn-proxy · {v1}", { v1: label })}
    foot=${footRow({ onCancel: closeModal, danger: true, disabled: !ok || busy, onAction: del, action: T("Delete turn-proxy") })}>
    <div class="notice warn"><${Ic} i="warn"/><span>${Trich("This *stops, disables and removes* the turn-proxy service *{label}* on the node. Clients pointed at it stop connecting. This can't be undone. (To keep the service running and only unlink it from the panel, use *Disconnect*.)", { label })}</span></div>
    <div class="field"><label>${typeToConfirm(phrase)}</label><input autofocus value=${txt} onInput=${e => setTxt(e.target.value)} placeholder=${phrase} autocomplete="off" spellcheck="false"/></div>
  <//>`;
}

// RAW-IP's ONE port, and who holds it. The qWDTT app resolves the raw port from a single app-wide
// preference (default 56003) and REPLACES the link's port with it, so the port is never per-server — but the
// HOST comes from the link untouched. RAW is therefore one listener per ADDRESS: instances on a node's other
// IPs keep theirs. `rawOwnerOn` returns the instance already holding it on `iface`'s address, or "".
export const RAW_PORT = 56003;
const _listenIp = s => { const v = String(s || ""); const i = v.lastIndexOf(":"); const ip = i > 0 ? v.slice(0, i).trim() : ""; return (ip === "0.0.0.0" || ip === "::" || ip === "[::]") ? "" : ip; };
export function rawOwnerOn(node, iface) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const cfgs = nrec.wdtt_cfg || {};
  const snap = ((Store.stats[node] || {}).wdtt || []).filter(Boolean);
  const listenOf = ifn => (cfgs[ifn] || {}).listen || (snap.find(w => w.iface === ifn) || {}).listen || "";
  const mine = _listenIp(listenOf(iface));
  const names = new Set([...Object.keys(cfgs), ...snap.map(w => w.iface)]);
  for (const ifn of names) {
    if (ifn === iface) continue;
    const w = cfgs[ifn] || snap.find(x => x.iface === ifn) || {};
    if (!w.raw_port) continue;
    const theirs = _listenIp(listenOf(ifn));
    if (theirs === mine || !theirs || !mine) return ifn;   // same address, or either is a wildcard bind
  }
  return "";
}
export function turnEnabled() { return !(Store.panelSettings && Store.panelSettings.turn_enabled === false); }
// the forks offered in the "install a fork" picker — toggled in Panel settings → Turn proxies. Disabling a fork
// only hides it here; deployed proxies are untouched. A hidden fork in this list is offered nowhere all the same.
// The forks offered in the install picker before settings load / on a panel with no stored list. MUST mirror
// PANEL_SETTINGS_DEFAULTS["enabled_turn_forks"] server-side; it lived as three separate literals and two of them
// had fallen behind, hiding wdttplus and xxcipherx — two of the four WDTT servers we build and publish.
export const TURN_FORKS_DEFAULT = ["WINGS-N", "MYSOREZ", "samosvalishe", "anton48", "Moroka8",
                            "amurcanov", "ildarmaga", "wdttplus", "xxcipherx", "csqtt", "mrtt", "qwdtt"];
// The enabled fork ids — the stored list (else the default) — and every HIDDEN fork, which has no switch to tick: the
// Overview's traffic-by-fork row reads this, so a proxy of a hidden fork a node still runs keeps its traffic there
// whatever the stored list says. The pickers filter hidden forks out again (enabledTurnForks).
export function enabledTurnForkIds() {
  // Mirror of PANEL_SETTINGS_DEFAULTS["enabled_turn_forks"] server-side — used before settings load, and on a
  // panel with no stored list. It was missing wdttplus and xxcipherx, so two of the four WDTT server forks we
  // build and publish were hidden from every picker until the operator ticked them by hand.
  const ids = new Set((Store.panelSettings && Store.panelSettings.enabled_turn_forks) || TURN_FORKS_DEFAULT);
  for (const f of turnForkList()) if (f.hidden) ids.add(f.id);
  return ids;
}
// `keep` = a fork an adopt sheet detected on the box: offered even when hidden, so adopting keeps the fork it runs.
export function enabledTurnForks(keep) {
  const set = enabledTurnForkIds();
  return turnForkList().filter(f => (set.has(f.id) && !f.hidden) || (keep && f.id === keep));   // hidden (dead) forks never appear in operator pickers
}

// ═══════════ Typed turn-proxy settings (Axis 1) ═══════════
// A fork's `settings` schema (served in the catalog) describes its obfuscation knobs as typed fields; the editor
// renders a form from it and SERIALISES back to the ExecStart params tail (the wire truth the node applies
// verbatim). A raw textarea stays as the escape hatch, so a flag we don't model is never lost. Descriptor:
//   {key, flag, type, default, label, help?, secret?, rotatable?, values?, showIf?}
//   type: bool (bare flag when true) · enum (-flag <value>) · flagenum (mutually-exclusive; value carries its own
//   flag) · hexkey (-flag <64hex> + generate/copy) · string/int (-flag <value>). See TURN-PROXY-OVERHAUL-PLAN.md.
export function forkSettings(forkId) {
  const f = turnForkList().find(x => x.id === forkId);
  return (f && Array.isArray(f.settings)) ? f.settings : [];
}
// opts.key = a fixed hex for hexkey fields (stable across fork switches) · opts.fresh = generate one. Neither (the
// PARSE baseline) → everything empty/false, so the params string is the sole truth.
export function defaultSettingValues(schema, opts) {
  opts = opts || {}; const dflt = !!(opts.fresh || opts.key); const v = {};   // dflt: apply schema defaults (a new install); else the empty PARSE baseline
  for (const d of schema) {
    if (d.type === "hexkey") v[d.key] = opts.key || (opts.fresh ? randWrapKey() : "");
    else if (d.type === "bool") v[d.key] = dflt ? !!d.default : false;
    else v[d.key] = dflt ? (d.default != null ? d.default : "") : "";
  }
  return v;
}
export function settingShown(d, values) {
  return !d.showIf || Object.keys(d.showIf).every(k => values[k] === d.showIf[k]);
}
// options normalised to [{value,label}] for enum (string values) + flagenum (object values).
// A schema parameter's values as Dropdown options, label translated. Two controls render it — the create
// sheet's obfuscation row and the live per-proxy editor — and they must not disagree about how a value is
// spelled. It was two functions, a raw one and a translating wrapper, because the raw one fed the
// `<option>` renderers; those are gone, so it is one.
export const turnOptions = d => (d.values || []).map(o => {
  const [value, raw] = d.type === "flagenum" ? [o.value, o.label] : [o, null];
  return { value, label: raw ? T(raw) : String(value) };
});
// ANY parameter with exactly two states renders as a switch: a bool, or an enum/flagenum with exactly 2 values.
// 3+ values → dropdown. The switch shows the selected value's LABEL so a 2-mode enum (e.g. WRAP/SRTP) is unambiguous.
export function serializeTurnSettings(schema, values) {   // typed values → ExecStart params tail (schema order; skips hidden + empty)
  const parts = [];
  for (const d of schema) {
    if (!settingShown(d, values)) continue;
    const v = values[d.key];
    if (d.type === "bool") { if (v) parts.push(d.flag); }
    else if (d.type === "flagenum") { const o = (d.values || []).find(x => x.value === v); if (o && o.flag) parts.push(o.flag); }
    else if (v !== "" && v != null) { parts.push(d.flag + " " + v); }
  }
  return parts.join(" ");
}
// Does the current obfuscation mode use a key? (false for the keyless values: wrap-mode off / obf none / SRTP plain / -wrap off)
export const TURN_KEYLESS = new Set(["off", "none", "plain", "false"]);
export function turnKeyUsed(schema, vals) {
  const keyField = schema.find(d => d.type === "hexkey"); if (!keyField) return false;
  return schema.filter(d => d.type !== "hexkey").every(d => d.type === "bool" ? (vals[d.key] === true || vals[d.key] === "true") : !TURN_KEYLESS.has(String(vals[d.key])));
}
export function parseTurnSettings(schema, params) {   // params tail → {values, ok, leftover}; ok=false (unknown tokens) → the extra box holds them
  const toks = String(params || "").trim().split(/\s+/).filter(Boolean);
  const values = defaultSettingValues(schema, {});
  const boolFlag = {}, valFlag = {}, feFlag = {};
  for (const d of schema) {
    if (d.type === "bool") boolFlag[d.flag] = d.key;
    else if (d.type === "flagenum") (d.values || []).forEach(o => { if (o.flag) feFlag[o.flag] = { key: d.key, value: o.value }; });
    else valFlag[d.flag] = d.key;
  }
  const leftover = [];
  for (let i = 0; i < toks.length; i++) {
    const t = toks[i];
    if (boolFlag[t] != null) values[boolFlag[t]] = true;
    else if (feFlag[t]) values[feFlag[t].key] = feFlag[t].value;
    else if (valFlag[t] != null && i + 1 < toks.length) values[valFlag[t]] = toks[++i];
    else leftover.push(t);
  }
  return { values, ok: leftover.length === 0, leftover };
}
// Shared server-config form — used by the panel-settings DEFAULTS sheet AND the per-proxy create/edit editor.
// An obfuscation control (+ Generate key, shown only for keyed modes with a live "Not generated yet"), a read-only
// "-listen … -connect … <obf>" line, and a free-entry extra-flags textarea. `template`=true → the placeholder
// (defaults) copy; false → a real proxy's actual listen/connect.
export function TurnServerFields({ schema, vals, setV, extra, setExtra, listen, connect, template, wdtt, noHint }) {
  const keyField = schema.find(d => d.type === "hexkey");
  const obfFields = schema.filter(d => d.type !== "hexkey");
  const keyUsed = turnKeyUsed(schema, vals);
  const obfTail = serializeTurnSettings(schema, (keyUsed || !keyField) ? vals : { ...vals, [keyField.key]: "" });
  // WDTT is SELF-CONTAINED: it owns its WireGuard interface, so its command is nothing like a -connect fork's.
  // Show the real WDTT ExecStart shape (read-only, per-instance values are placeholders) instead of -listen/-connect.
  const autoLine = wdtt
    ? "-iface wdttN -wg-addr 10.66.N.1/24 -listen server_ip:dtls_port -wg-port internal_port -no-nat -fixed-config -password <node-minted>" + (obfTail ? " " + obfTail : "")   // i18n-keys: CLI flags the operator reads verbatim
    : "-listen " + (listen || "server_ip:port") + " -connect " + (connect || "interface_ip:port") + (obfTail ? " " + obfTail : "");   // i18n-keys: CLI flags — the operator types these
  return html`<${Fragment}>
    ${obfFields.length ? html`<div class="field"><label>${T("Obfuscation")}</label>
      <div class="obfrow">
        ${obfFields.map(d => d.type === "bool"
          ? html`<label class="obfctl" key=${d.key}><${Switch} on=${!!vals[d.key]} onChange=${v => setV(d.key, v)}/> <span class="obfctl-lbl">${d.label ? T(d.label) : d.key}</span></label>`
          : html`<label class="obfctl" key=${d.key}><${Dropdown} className="selwrap" value=${vals[d.key]}
              onChange=${v => setV(d.key, v)} options=${turnOptions(d)} ariaLabel=${d.label ? T(d.label) : d.key}/></label>`)}
        ${keyField && keyUsed ? html`<button type="button" class="btn btn-mini" onClick=${() => setV(keyField.key, randWrapKey())}><${Ic} i="refresh"/> ${T("Generate key")}</button>${!vals[keyField.key] ? html`<span class="notgen">${T("Not generated yet")}</span>` : null}` : null}
      </div></div>` : null}
    <div class="field"><label>${T("ExecStart parameters")}</label>
      <div class="execbox">
        <div class="execbox-auto" title=${template ? T("Auto-filled for each real proxy — read-only") : T("This proxy's command — read-only")}>${autoLine}</div>
        <textarea class="execbox-extra" value=${extra} onInput=${e => setExtra(e.target.value)} placeholder=${T("extra flags — appended verbatim, e.g. -debug")} spellcheck="false"></textarea>
      </div>
      ${noHint ? null : html`<div class="hint">${wdtt
        ? Trich("WDTT servers are *self-contained* — each owns its own WireGuard interface. The interface name, subnet, endpoint / DTLS port, internal WG port, egress, routing and filters are set *per interface* (in the interface's create / edit modal), and the WRAP password is minted on the node — everything on the top line is a placeholder. Only the extra flags below pre-fill a new WDTT instance.")
        : template
        ? Trich("You're setting the *default* parameters for the actual turn-proxies you'll create on nodes later — nothing is deployed now. The top line is filled in per real proxy: the node's *listen* address (`server_ip:port`), the *interface* it forwards to (`interface_ip:port`), and the obfuscation you set above — those are placeholders here. Whatever you type below is appended to the command as-is.")
        : Trich("The top line is this proxy's actual command — the *listen* address and *interface* you set above, plus the obfuscation here. Whatever you type below is appended verbatim.")}</div>`}
    </div>
  <//>`;
}
// Controlled per-proxy editor: `value` is the ExecStart params tail (after -connect), `onChange` gets the new one.
// Splits it into typed obfuscation (curated schema) + free extra flags; anything the schema doesn't model rides in
// the extra box (the raw escape hatch). `listen`/`connect` feed the read-only preview line.
export function TurnParamsEditor({ fork, node, value, onChange, listen, connect }) {
  const schema = forkSettings(fork);
  const [obfVals, setObfVals] = useState(() => parseTurnSettings(schema, value).values);
  const [extra, setExtra] = useState(() => (parseTurnSettings(schema, value).leftover || []).join(" "));
  const serialize = (ov, ex) => { const t = serializeTurnSettings(schema, ov); const e = (ex || "").trim(); return t + (e ? (t ? " " : "") + e : ""); };
  useEffect(() => { if (value !== serialize(obfVals, extra)) { const p = parseTurnSettings(schema, value); setObfVals(p.values); setExtra((p.leftover || []).join(" ")); } }, [value, fork]);   // re-sync on an external change (fork switch)
  const setV = (k, v) => { const nv = { ...obfVals, [k]: v }; setObfVals(nv); onChange(serialize(nv, extra)); };
  const onEx = s => { setExtra(s); onChange(serialize(obfVals, s)); };
  return html`<${TurnServerFields} schema=${schema} vals=${obfVals} setV=${setV} extra=${extra} setExtra=${onEx} listen=${listen} connect=${connect} template=${false}/>`;
}
// A typed schema → plain {key:value} form (bool/enum/flagenum/hexkey/int/text), used by the Servers-tab and
// Clients-tab DEFAULTS editors. onSet(key, value) persists one field; `values` are the saved overrides (else schema default).
export function TurnDefaultsForm({ schema, values, onSet, busy }) {
  const cur = d => { const v = (values || {})[d.key]; return (v === undefined || v === null) ? d.default : v; };
  // two fields per row; textarea (raw flags) spans the full width.
  return html`<div class="fld2">${(schema || []).filter(d => settingShown(d, values || {})).map(d => html`<div class=${"field" + (d.type === "textarea" ? " span2" : "")} key=${d.key}>
    <label>${d.label ? T(d.label) : d.key}</label>
    ${d.type === "bool"
      ? html`<div style="display:flex;align-items:center;gap:10px"><${Switch} on=${!!cur(d)} disabled=${busy} onChange=${v => onSet(d.key, v)}/> <span class="faint">${cur(d) ? T("on") : T("off")}</span></div>`
      : (d.type === "enum" || d.type === "flagenum")
      ? html`<${Dropdown} className="selwrap" value=${cur(d)} disabled=${busy} onChange=${v => onSet(d.key, v)}
          options=${turnOptions(d)} ariaLabel=${d.label ? T(d.label) : d.key}/>`
      : d.type === "hexkey"
      ? html`<div style="display:flex;gap:8px;align-items:center">
          <input class="mono" style="flex:1" value=${cur(d)} spellcheck="false" autocomplete="off" placeholder=${T("64 hex chars — blank = a fresh key per proxy")} disabled=${busy} onInput=${e => onSet(d.key, e.target.value.trim())}/>
          <button type="button" class="linkbtn" disabled=${busy} onClick=${() => onSet(d.key, randWrapKey())}>${T("Generate")}</button></div>`
      : d.type === "int"
      ? html`<input type="number" value=${cur(d)} min=${d.min != null ? d.min : undefined} max=${d.max != null ? d.max : undefined} disabled=${busy} placeholder=${d.default === "" ? T("app default") : String(d.default)} onInput=${e => onSet(d.key, e.target.value)}/>`
      : d.type === "textarea"
      ? html`<textarea class="ta" rows="3" value=${cur(d) || ""} disabled=${busy} spellcheck="false" placeholder=${d.placeholder || ""} onInput=${e => onSet(d.key, e.target.value)}></textarea>`
      // A phone keyboard treats these as prose by default: autocapitalise, autocorrect and the space-insertion
      // that fires on punctuation runs, which is how "https://" arrives as "https: /". These fields hold URLs,
      // hostnames and templates, so turn all of it off — the hexkey branch above has always done the same.
      : html`<input value=${cur(d)} disabled=${busy} spellcheck="false" autocomplete="off" autocorrect="off"
          autocapitalize="off" onInput=${e => onSet(d.key, e.target.value)}/>`}
    ${d.help ? html`<div class="hint">${T(d.help)}</div>` : null}
  </div>`)}</div>`;
}
// Servers-tab "Clients" icon → the end-user apps that can connect to this fork's proxies, grouped by device/OS.
// Four OS tabs; a tab with no app for the fork is disabled. Native app sorts first in the per-OS picker; under it,
// how that app takes its config (import scheme, where to get the app, its in-app knobs).
export const _OS_TABS = [["android", "Android"], ["ios", "iOS"], ["linux", "Linux"], ["windows", "Windows"], ["macos", "macOS"]];
const _OS_ICON = { android: "android", ios: "apple", linux: "os_linux", windows: "windows", macos: "finder" };
// A compact styled OS dropdown (glyph + name), matching the Clients-sheet OS tabs. `value` is an os key, `options`
// the os keys to offer (in _OS_TABS order), `onChange(os)`. Closes on outside-click or pick.
// Both pickers close on a press anywhere outside their own box — the other picker's button included, whose wrapper stops the
// click (two lists stayed open, one over the other) — and on the phone guard's eaten tap (m-outside-tap), like usePopup.
function useOutsideClose(open, setOpen) {
  const ref = useRef(null);
  useEffect(() => { if (!open) return;
    // a press or the focus leaving (Tab, then Enter on another button) outside the box closes it
    const out = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); }, tap = () => setOpen(false);
    document.addEventListener("pointerdown", out, true); document.addEventListener("focusin", out, true); document.addEventListener("m-outside-tap", tap);
    return () => { document.removeEventListener("pointerdown", out, true); document.removeEventListener("focusin", out, true);
      document.removeEventListener("m-outside-tap", tap); }; }, [open]);
  return ref;
}
export function OsDropdown({ value, options, onChange }) {
  const [open, setOpen] = useState(false);
  const opts = _OS_TABS.filter(([o]) => (options || []).includes(o));
  const cur = _OS_TABS.find(([o]) => o === value) || opts[0] || _OS_TABS[0];
  const ref = useOutsideClose(open, setOpen);
  return html`<div class="osdd" ref=${ref} onClick=${e => e.stopPropagation()}>
    <button type="button" class=${"osdd-btn" + (open ? " open" : "")} onClick=${() => setOpen(o => !o)}>
      <span class="osdd-ic"><${Ic} i=${_OS_ICON[cur[0]]}/></span><span class="osdd-lbl">${cur[1]}</span><span class="osdd-car">${open ? "▴" : "▾"}</span></button>
    ${open ? html`<div class="osdd-menu">${opts.map(([o, label]) => html`<button key=${o} type="button"
      class=${"osdd-opt" + (o === cur[0] ? " on" : "")} onClick=${() => { onChange(o); setOpen(false); }}>
      <span class="osdd-ic"><${Ic} i=${_OS_ICON[o]}/></span><span class="osdd-lbl">${label}</span>${o === cur[0] ? html`<${Ic} i="check"/>` : null}</button>`)}</div>` : null}
  </div>`;
}
// Name colour by the client's relation to the fork: native (green), friendly (blue), plain (red), CLI (gold).
const _APP_REL_COLOR = { native: "var(--online)", friendly: "#5FA8E0", friendly_core: "#5FA8E0", plain: "var(--dangling)" };
export function appNameColor(rel, isCli) { return isCli ? "#D9B84A" : (_APP_REL_COLOR[rel] || "#5FA8E0"); }
// A client-app picker styled like OsDropdown. options: [{id, name, author, color, nameColor?, plain?}]. The label
// reads "<app name> by <author>" — the name in its relation colour, the author in its own — with a red PLAIN badge
// on an unobfuscated client (the exp note lives under the config, so it's not repeated here).
export function AppDropdown({ value, options, onChange }) {
  const [open, setOpen] = useState(false);
  const opts = options || [];
  const cur = opts.find(o => o.id === value) || opts[0];
  const ref = useOutsideClose(open, setOpen);
  if (!cur) return null;
  // "by <author>" is one translated phrase (the key ClientEntryLabel already uses): a literal " by " stayed English on a RU panel.
  const lbl = o => html`<span class="osdd-lbl"><b style=${o.nameColor ? "color:" + o.nameColor : ""}>${o.name}</b><span class="app-by">${Trich("by {v1}", { v1: html`<span class="app-by-who" style=${"color:" + o.color}>${o.author ? forkLabel(o.author) : "—"}</span>` })}</span>${o.plain ? html`<span class="app-plain">${T("tag|plain").toUpperCase()}</span>` : null}${autostartIcon(o.autostart)}</span>`;
  return html`<div class="osdd appdd" ref=${ref} onClick=${e => e.stopPropagation()}>
    <button type="button" class=${"osdd-btn" + (open ? " open" : "")} onClick=${() => setOpen(o => !o)}>
      ${lbl(cur)}<span class="osdd-car">${open ? "▴" : "▾"}</span></button>
    ${open ? html`<div class="osdd-menu">${opts.map(o => html`<button key=${o.id} type="button"
      class=${"osdd-opt" + (o.id === cur.id ? " on" : "")} onClick=${() => { onChange(o.id); setOpen(false); }}>
      ${lbl(o)}${o.id === cur.id ? html`<${Ic} i="check"/>` : null}</button>`)}</div>` : null}
  </div>`;
}
export function openServerClients(fork, os, line) { pushModal(html`<${ServerClientsSheet} fork=${fork} initialOs=${os} initialLine=${line}/>`); }
export function ServerClientsSheet({ fork, initialOs, initialLine }) {
  const f = turnForkList().find(x => x.id === fork) || {};
  return html`<${Sheet} title=${html`${T("Default client apps")} <span class="faint" style="text-transform:none;letter-spacing:0">— <b style=${"color:" + (turnColor(fork) || "var(--fg)") + ";font-weight:700"}>${f.label}</b></span>`} width=${880} noGuard=${true} onClose=${closeModal} onBack=${closeModal}>
    <${ServerClientsBody} fork=${fork} initialOs=${initialOs} initialLine=${initialLine}/>
  <//>`;
}
// ── Client-picker entry model ── the apps/CLIs that can drive THIS fork's server, each a rich row for the styled
// dropdown. GUI apps come from the compat map; the CLI is expanded into one entry PER author (native build first) so
// the admin picks which binary end-users get. Three independent badge axes: relation (native vs cross), obfuscation
// (the fork's wire, or plain), and kind (app vs CLI). `key` = the client id, or "sidecar@<author>" for a CLI build.
export const TURN_OBF_LABEL = { "Moroka8": "WRAP", "samosvalishe": "rtpopus", "anton48": "SRTP", "MYSOREZ": "WRAP", "WINGS-N": "WRAP",
                         // WDTT family: every client speaks WRAP-A (DTLS + RTP-AEAD). Never "plain".
                         "amurcanov": "WRAP-A", "ildarmaga": "WRAP-A", "wdttplus": "WRAP-A", "xxcipherx": "WRAP-A", "qwdtt": "WRAP-A",
                         "csqtt": "RTP-AEAD" };   // csqtt masks its transport as encrypted VK-call/RTP media — always on
const _FORK_GUI_OBF = { "Moroka8": 1, "samosvalishe": 1, "anton48": 1, "MYSOREZ": 1, "WINGS-N": 1,       // a native/friendly GUI app rides the fork's obfuscation
                        "amurcanov": 1, "ildarmaga": 1, "wdttplus": 1, "xxcipherx": 1, "qwdtt": 1, "csqtt": 1 };   // WDTT apps always obfuscate (WRAP-A); csqtt always obfuscates (RTP-AEAD)
const _FORK_CLI_OBF = { "Moroka8": 1, "samosvalishe": 1, "anton48": 1, "MYSOREZ": 1 };                 // a listed CLI author obfuscates (NOT WINGS — its wrap needs the app's SessionHello)
// "Don't offer on this OS" — a stored choice in turn_client_default[fork][os], alongside a client id or
// "sidecar@<author>". The sub page's turnGetApp() returns nothing for it, and every caller there already hides a
// deployment with no app, so the card simply isn't rendered. NOT a pickerEntries member: it isn't an app, and
// letting it into that list would put it into ranking, system-default and "has any app" logic.
export const NONE_KEY = "none";
export function pickerEntries(f, os, line) {   // `line`: a csqtt line's tab — its apps' own authors (author_by_line)
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  const fork = f.id, compat = f.compat || {}, obfLabel = TURN_OBF_LABEL[fork] || "";
  const out = [];
  Object.keys(cmap).forEach(cid => {
    const cl = cmap[cid] || {};
    if (cid === "sidecar" || cl.encoder === "sidecar") return;                    // the CLI is expanded per-author below
    const rel = compat[cid];
    if (!rel || !(cl.platforms && cl.platforms[os])) return;
    const isCore = rel === "friendly_core", native = rel === "native";
    const obf = ((native || rel === "friendly" || isCore) && _FORK_GUI_OBF[fork]) ? obfLabel : "";
    out.push({ key: cid, cid, isCli: !!cl.cli, native, obf,   // `cli`: a command-line client run with the link (csq-socks) — ranks after the apps
      autostart: !!(((cl.platforms || {})[os] || {}).autostart),   // per-app-per-OS: Start opens the app via its URL scheme
      coreFork: cid === "mysorez" ? fork : null,          // the VK TURN Proxy app is a core-launcher — always name the core it loads (this fork's)
      author: (turnClientAuthor(cid, line) || {}).fork || fork,
      name: ((cl.platforms || {})[os] || {}).name || cl.name || cid,
      color: turnClientColor(cid) || turnColor(fork) });
  });
  // The generic UDP-relay sidecar CLI is a VK-TURN-PROXY-family client — offer it ONLY to forks whose compat
  // declares it (per _TURN_CLIENT_COMPAT). Self-contained kinds (WDTT/csqtt) own their datapath and the sidecar
  // can't front them, so they must NOT get it (they'd else show a bogus "Sidecar by samosvalishe" desktop client).
  const sc = cmap.sidecar;
  if (sc && sc.platforms && sc.platforms[os] && compat.sidecar) (f.cli_authors || ["samosvalishe"]).forEach(author => {
    out.push({ key: "sidecar@" + author, cid: "sidecar", isCli: true, native: author === fork, autostart: false,   // a CLI is a copy-and-run command, never a one-tap open
      obf: _FORK_CLI_OBF[fork] ? obfLabel : "", coreFork: null, author, name: sc.name || "Sidecar", color: turnColor(author) });
  });
  // order: native app · friendly app · native sidecar · friendly sidecar · plain app · plain sidecar (apps before sidecars in every band; obf before plain)
  const rank = e => e.obf ? (e.native ? (e.isCli ? 3 : 1) : (e.isCli ? 4 : 2)) : (e.isCli ? 6 : 5);
  // within a compat band, prefer the apps that OPEN one-tap (register a URL scheme = autostart) over paste/QR-only
  // ones — so the sub hands out a clickable app by default wherever the band offers one. No per-app hardcoding.
  return out.sort((a, b) => rank(a) - rank(b) || ((b.autostart ? 1 : 0) - (a.autostart ? 1 : 0)) || ((b.native ? 1 : 0) - (a.native ? 1 : 0)) || String(a.name).localeCompare(String(b.name)));
}
// pickerEntries for a server: a csqtt-kind fork's apps narrowed to those that speak the line it runs ("" = 2.1), as the
// sub page, the device card and its Alternatives list them. `guard`: a server with both protections on (csqttGuarded) — only
// the apps such a server is offered with (catalog csqtt_guarded; "word": csqtt_word too).
export function appEntries(fork, line, os, guard) {
  const f = turnForkList().find(x => x.id === fork) || { id: fork };
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  const ln = line || CSQTT_DEFAULT_LINE;
  return pickerEntries(f, os).filter(en => f.kind !== "csqtt" || (((cmap[en.cid] || {}).csqtt_lines || [CSQTT_DEFAULT_LINE]).includes(ln)
    && (!guard || (cmap[en.cid] || {}).csqtt_guarded)
    && (guard !== "word" || (cmap[en.cid] || {}).csqtt_word)));
}
// The app a server hands out on an OS — the sub page's turnGetApp(…, "default") (sub.js), so Settings' picker, a device's card
// and the user's page name the same one: for a csqtt line other than 2.1 its own stored choice ("csqtt@<line>") when the list
// holds it; then the fork's ("csqtt" = 2.1's, inherited); NONE_KEY where the operator chose not to offer the server on this
// OS; else the list's first. `entries` = appEntries for that OS.
export function defaultAppKey(fork, line, os, entries) {
  const tcd = (Store.panelSettings || {}).turn_client_default || {};
  const listed = k => entries.some(en => en.key === k);
  if (fork === "csqtt" && line && line !== CSQTT_DEFAULT_LINE) {
    const own = (tcd["csqtt@" + line] || {})[os];
    if (own === NONE_KEY) return NONE_KEY;
    if (own && listed(own)) return own;
  }
  const sd = (tcd[fork] || {})[os];
  if (sd === NONE_KEY) return NONE_KEY;
  return sd && listed(sd) ? sd : ((entries[0] || {}).key || null);
}
// The app a device's WDTT / csqtt card shows (1.8.13 item 5): what the user's page hands out on Android — the first OS of
// every app list and the phone its QR is for — else on the first OS with an app for this server. "Not offered on Android"
// shows the list's first app all the same: the card is the operator's view of a working link. {os, entry} or null.
export function cardApp(fork, line, guard) {
  for (const [os] of _OS_TABS) {
    const es = appEntries(fork, line, os, guard);
    if (!es.length) continue;
    const k = defaultAppKey(fork, line, os, es);
    return { os, entry: es.find(en => en.key === k) || es[0] };
  }
  return null;
}
// The system default (before any operator choice) for a fork/OS is the top-ranked entry — a WDTT fork's own app, as
// on the sub page. (Until 2026-10-14 a WDTT fork whose own app cannot open one-tap handed out XXcipherX's instead; its
// repository is gone, so the operator made each fork's own app the default. The catalog's default_client went with
// it: both forks that set it named their only native app, which the rank already puts first.)
// The OS-picker order (matches the sub page). Each fork row shows one platform button per OS that has a client.
const _TURN_OS = [["android", "Android"], ["ios", "iOS"], ["windows", "Windows"], ["macos", "macOS"], ["linux", "Linux"]];
// For a fork, the BEST client per OS (native app > friendly app > native sidecar > … , from pickerEntries' rank) →
// the flags that colour its platform button: fill = native/crossplatform · border = plain (unobfuscated) · icon =
// sidecar (CLI). OSes with no connectable client are dropped.
export function turnForkPlatforms(f) {
  const defs = ((Store.panelSettings || {}).turn_client_default || {})[f.id] || {};   // the admin's saved per-OS default clients
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  // csqtt's buttons name 2.1's app, as its key ("csqtt") and the picker they open are 2.1's: an app of another line, saved
  // there (FOCSQ, 2.5 only since 1.8.12 item 31a) or ranked first (Rawline), is passed over as a 2.1 server passes it
  // over. An OS with no 2.1 app names its first app (macOS: Rawline, 2.5's).
  const speaks21 = x => f.id !== "csqtt" || (((cmap[x.cid] || {}).csqtt_lines) || [CSQTT_DEFAULT_LINE]).includes(CSQTT_DEFAULT_LINE);
  return _TURN_OS.map(([os, label]) => {
    const es = pickerEntries(f, os);
    if (!es.length) return { os, label, disabled: true };   // no connectable client for this OS → greyed, unclickable (not hidden)
    const sd = defs[os];
    // Deliberately withheld on this OS → ghost the chip like "no app", but keep it CLICKABLE: unlike a platform
    // with nothing to offer, this one has apps and the operator may want to start offering it again.
    if (sd === NONE_KEY) return { os, label, notOffered: true };
    const own = es.filter(speaks21), pool = own.length ? own : es;
    const e = (sd && pool.find(x => x.key === sd)) || pool[0];   // SAVED default (matches the settings picker) · else the top-ranked. e.obf = obf label or "" for plain
    return { os, label, native: !!e.native, obf: !!e.obf, isCli: !!e.isCli, name: e.name, author: e.author, color: e.color, coreFork: e.coreFork || null, obfLabel: e.obf || "" };
  });
}
// One styled dropdown row's label parts (used in the button + the open menu). Left: name · by author · [with <core> core].
export function ClientEntryLabel({ e }) {
  /* "<name> by <author> with <core> core" is ONE sentence, not five spans: Russian puts the author in
     the instrumental and the core clause elsewhere, and neither is expressible once it arrives in pieces. */
  const _auth = html`<span class="ce-auth" style=${"color:" + e.color}>${forkLabel(e.author)}</span>`;
  const _core = html`<span class="ce-auth" style=${"color:" + turnColor(e.coreFork)}>${forkLabel(e.coreFork)}</span>`;
  return html`<span class="ce-name"><b>${e.name}</b> ${e.coreFork
    ? Trich("by {v1} with {v2} core", { v1: _auth, v2: _core })
    : Trich("by {v1}", { v1: _auth })}</span>`;
}
export function ClientEntryBadges({ e }) {
  return html`<span class="ce-badges">
    <span class=${"ce-tag " + (e.obf ? "ce-obf" : "ce-plain")}>${e.obf || T("tag|plain")}</span>
    <span class=${"ce-tag " + (e.native ? "ce-native" : "ce-cross")}>${e.native ? T("tag|Native") : T("tag|crossplatform")}</span>
    <span class=${"ce-tag " + (e.isCli ? "ce-cli" : "ce-app")}>${e.isCli ? "CLI" : T("tag|app")}</span>
    ${autostartIcon(e.autostart)}
  </span>`;
}
// One trailing icon on every app row/option telling the operator how the end-user's Start button behaves:
// ⚡ = opens the app automatically (registers a URL scheme) · ⧉ = manual import (copy the link, then paste/scan).
export function autostartIcon(on) {
  return html`<span class=${"ce-auto " + (on ? "on" : "off")} title=${on ? T("Opens the app automatically") : T("Manual import — copy the link, then paste or scan it in the app")}><${Ic} i=${on ? "bolt" : "copy"}/></span>`;
}
// Reusable Clients body — OS segmented tabs + native-first app dropdown + per-(server,client,OS) config reference &
// default-settings form. Used by the settings modal above AND inline (collapsible) in the create/edit-proxy sheets.
// ── Shared client-picker state: OS tab + selected app + staged in-app settings — one hook so a proxy sheet can show
// the app picker inline (under "Forwards to") and its settings in the "Client parameters" section, both driven off the
// same selection. `commitRef` (embedded) lets the parent sheet's Save commit the staged default+settings (true iff changed). ──
export function useTurnClients(fork, commitRef, initialOs, initialLine) {
  useStore();
  const f = turnForkList().find(x => x.id === fork) || {};
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  // csqtt's lines do not speak to each other, so each has its own default (operator, 2026-10-29): 2.1's is stored under
  // "csqtt", another Version's under "csqtt@<line>" (2.5; MRTT is a fork, its own key). The switch exists only while more than one line is on offer, or a server already runs
  // a line other than 2.1 — a one-line panel sees exactly what it saw before.
  const isCsq = fork === "csqtt";
  const linesOn = isCsq && (csqttLinesOn() || (Store.nodes || []).some(n => Object.values(n.csqtt_cfg || {}).some(c => c && c.line && c.line !== CSQTT_DEFAULT_LINE)));
  const pickLines = [...new Set([CSQTT_DEFAULT_LINE, "2.5", ...(Store.csqttLines || [])])];   // a tab per Version line (MRTT is a fork: its own sheet)
  const [line, setLineRaw] = useState(linesOn && initialLine && initialLine !== CSQTT_DEFAULT_LINE && pickLines.includes(initialLine) ? initialLine : CSQTT_DEFAULT_LINE);
  const dkey = isCsq && line !== CSQTT_DEFAULT_LINE ? "csqtt@" + line : fork;   // the turn_client_default key this line's choice lives under
  const speaks = cid => (((cmap[cid] || {}).csqtt_lines) || [CSQTT_DEFAULT_LINE]).includes(line);
  const byOs = {};
  _OS_TABS.forEach(([o]) => { byOs[o] = pickerEntries(f, o, isCsq ? line : undefined).filter(en => !isCsq || speaks(en.cid)); });   // rich entries, native-first; a csqtt line lists only its apps (one line on offer = 2.1's: no Rawline)
  const first = (_OS_TABS.find(([o]) => byOs[o].length) || [])[0] || "android";
  const [os, setOs] = useState((initialOs && (byOs[initialOs] || []).length) ? initialOs : first);   // opened from a specific OS button → land on that tab
  const [sel, setSel] = useState({});                                          // {os: entry key}
  const [drafts, setDrafts] = useState({});                                    // staged in-app settings, keyed "os|cid"; committed on Save
  const [flash, setFlash] = useState(null); const [busy, setBusy] = useState(false);
  const entries = byOs[os] || [];
  // the admin's saved end-user default (an entry key) for this (fork, OS); falls back to the top-priority entry if unset / stale
  const savedOf = (k, o) => (((Store.panelSettings || {}).turn_client_default || {})[k] || {})[o];
  const savedDefault = (o) => savedOf(dkey, o);
  // 2.5 with no choice of its own hands out what the sub page does: 2.1's choice if it speaks 2.5 (or "not offered"), else
  // the line's top app — shown, so an operator sees what a choice of another line becomes there
  const inherited = (o) => dkey !== fork && savedDefault(o) === undefined;
  // NONE_KEY = "don't offer this server on this OS": a real, storable choice, not the absence of one — so it is
  // valid wherever a client id is, and it round-trips through settings. It has no `cid`, so anything keyed by
  // client id must skip it (see save()).
  const noneEntry = (o) => ({ key: NONE_KEY, cid: null, none: true, isCli: false, native: false, obf: "",
                              autostart: false, coreFork: null, author: "", color: "",
                              name: T("Not offered on {v1}", { v1: (_OS_TABS.find(([x]) => x === o) || [])[1] || o }) });
  const validDefault = (o) => defaultAppKey(fork, line, o, byOs[o] || []);   // the sub page's rule, shared with the device card
  const selEntry = (o) => { const es = byOs[o] || []; if (!es.length) return null; const k = sel[o] !== undefined ? sel[o] : validDefault(o); if (k === NONE_KEY) return noneEntry(o); return es.find(x => x.key === k) || es[0]; };   // the chosen entry for ANY os (each OS button shows its own)
  const selKey = sel[os] !== undefined ? sel[os] : validDefault(os);
  const e = selKey === NONE_KEY ? noneEntry(os) : (entries.find(x => x.key === selKey) || entries[0] || null);
  const cid = e ? e.cid : null; const c = cid ? cmap[cid] : null;
  const cSchema = (cid && f.client_schemas && f.client_schemas[cid]) || (c && c.settings) || [];   // per-(fork,client) knobs — the mysorez app's core differs per fork
  const osLabel = (_OS_TABS.find(([o]) => o === os) || [])[1];
  const cName = e ? e.name : "";
  const appColor = e ? e.color : null;
  // saved DEFAULT VALUES for THIS (server, client, OS) — per-author CLIs share the sidecar schema/value-set
  const savedVals = ((((Store.panelSettings || {}).turn_client_settings || {})[fork] || {})[cid] || {})[os] || {};
  const draftKey = os + "|" + cid;
  const effVals = drafts[draftKey] !== undefined ? drafts[draftKey] : savedVals;                          // staged if edited, else saved
  const stageSetting = (key, value) => setDrafts(m => ({ ...m, [draftKey]: { ...(m[draftKey] !== undefined ? m[draftKey] : savedVals), [key]: value } }));
  const norm = v => JSON.stringify(v || {});
  // A stored choice this tab cannot hand out shows the tab's top app in its place, as the sub page hands that one out. Since
  // 1.8.13 the start-up step moves a choice of another csqtt line to its own line's key and the settings refuse one there
  // (migrate_turn_choices, item 7), so what is left is an app since hidden — whose place the shown app already takes.
  const isDefault = e && e.key === validDefault(os);   // is the shown entry the current end-user default?
  const settingsDirty = drafts[draftKey] !== undefined && norm(drafts[draftKey]) !== norm(savedVals);
  const dirty = !!(e && (!isDefault || settingsDirty));                       // changed the default entry, or edited its settings
  const save = async (close) => {
    setBusy(true);
    const def = { ...((Store.panelSettings || {}).turn_client_default || {}) };
    const dfo = { ...(def[dkey] || {}) }; dfo[os] = e.key; def[dkey] = dfo;    // record this ENTRY (app or CLI-author, or NONE_KEY) as the (fork[@line], OS) default
    const all = { ...((Store.panelSettings || {}).turn_client_settings || {}) };
    if (!e.none) {                                                            // T("not offered") has no client id — writing settings under it would key the map on null
      const fo = { ...(all[fork] || {}) }; const co = { ...(fo[cid] || {}) };
      co[os] = effVals; fo[cid] = co; all[fork] = fo;
    }
    const r = await api.panelSettings({ turn_client_default: def, turn_client_settings: all });
    if (r && r.ok) {
      setDrafts(m => { const n = { ...m }; delete n[draftKey]; return n; }); await Store.poll();
      if (close) { closeModal(); return true; }   // standalone modal: close while STILL "Saving…" so the button never flashes back to "Save"
      setBusy(false); setFlash(T("Saved · {v1} · {v2}", { v1: cName, v2: osLabel })); setTimeout(() => setFlash(null), 2400);
      return true;
    }
    setBusy(false); setFlash(srvText(r) || T("Save failed"));
    return false;
  };
  if (commitRef) commitRef.current = () => (dirty && !busy ? save().then(() => true) : Promise.resolve(false));   // the parent proxy-sheet's Save commits the staged client default/settings; resolves true iff it actually changed something
  // a switch of line drops the staged picks: each line saves its own key, and a pick shown under the other line was never its
  const setLine = l => { setSel({}); setLineRaw(l); };
  return { f, byOs, os, setOs, setSel, selEntry, entries, e, cSchema, osLabel, cName, appColor, effVals, stageSetting, dirty, isDefault, settingsDirty, save, busy, flash,
           linesOn, pickLines, line, setLine, inherited };
}
// The app picker — OS tabs + the styled client dropdown (the app the fork's sub page hands out). Shown inline, right
// under "Forwards to", so the choice is visible without opening a section.
// "<app> by <author> [with <core> core]" — same colouring as the dropdown row (name plain, author + core tinted)
export function clientAppLabel(e) {
  if (!e) return "";
  const _a = html`<span style=${"color:" + e.color}>${forkLabel(e.author)}</span>`;
  const _c = html`<span style=${"color:" + turnColor(e.coreFork)}>${forkLabel(e.coreFork)}</span>`;
  return html`<b>${e.name}</b> ${e.coreFork
    ? Trich("by {v1} with {v2} core", { v1: _a, v2: _c })
    : Trich("by {v1}", { v1: _a })}`;
}
// Per-OS app matrix — one button per OS showing its chosen app (icon · name · author in the author's colour). Hover
// reveals the tags + "offered to <OS> users"; clicking a button makes that OS active (drives the Client-parameters
// body) and expands its app list to pick from. `offered` → phrase the bubble as an end-user offer (proxy sheets).
export function TurnAppsPicker({ ctl, offered }) {
  const { f, byOs, os, setOs, setSel, selEntry, linesOn, pickLines, line, setLine } = ctl;
  const [openOs, setOpenOs] = useState(null);
  useEffect(() => { if (!openOs) return; const h = () => setOpenOs(null); document.addEventListener("click", h); document.addEventListener("m-outside-tap", h);   // a phone eats the outside click (ui.js)
    return () => { document.removeEventListener("click", h); document.removeEventListener("m-outside-tap", h); }; }, [openOs]);
  const anyApp = _OS_TABS.some(([o]) => byOs[o].length);
  const openEntries = openOs ? (byOs[openOs] || []) : [];
  const openLabel = openOs ? (_OS_TABS.find(([o]) => o === openOs) || [])[1] : "";
  const openCur = openOs ? selEntry(openOs) : null;
  const pick = (o, key) => { setSel(m => ({ ...m, [o]: key })); setOs(o); setOpenOs(null); };
  return html`<${Fragment}>
    ${linesOn ? html`<div class="dpsw awgsw csq-linesw" role="radiogroup" aria-label=${T("csqtt version")}>${pickLines.map(l =>
        html`<button type="button" role="radio" aria-checked=${line === l} class=${line === l ? "on" : ""} onClick=${() => { setOpenOs(null); setLine(l); }}>${csqttLineName(l)}</button>`)}</div>
      <div class="hint csq-linehint">${line === "mrtt" ? T("The apps MRTT servers hand out. Where you haven't chosen, the first below that speaks MRTT; csqtt's own choices never apply to it.")
        : line === "2.5"
        ? T("The apps {v1} servers hand out. Where you haven't chosen, {v1} gets 2.1's app if it speaks {v1}, else the first that does — shown below.", { v1: csqttLineTag("2.5") })
          + " " + T("A server with both protections on skips a chosen app it doesn't answer.")
        : T("The apps 2.1 servers hand out — and {v1} servers too, where you haven't chosen for {v1} and the app speaks it.", { v1: csqttLineTag("2.5") })}</div>` : null}
    <div class="osapp-hd">${T("Select an app for each OS")}</div>
    <div class=${"osapp" + (openOs ? " menuopen" : "")} onClick=${ev => ev.stopPropagation()}>
      ${_OS_TABS.map(([o, label]) => {
        const has = byOs[o].length, oe = selEntry(o), many = has > 1;
        return html`<button key=${o} type="button" disabled=${!has}
          class=${"osapp-cell" + (o === os ? " on" : "") + (has ? "" : " off") + (o === openOs ? " open" : "")}
          title=${has ? "" : T("No {v1} app for {v2} yet", { v1: f.label, v2: label })}
          onClick=${() => { if (!has) return; setOs(o); setOpenOs(c => c === o ? null : o); }}>
          <span class="osapp-ic"><${Ic} i=${_OS_ICON[o]}/></span>
          <span class="osapp-col">
            ${oe && oe.none ? html`<span class="osapp-name osapp-dim">${label}</span><span class="osapp-auth osapp-dim">${T("not offered")}</span>`
                 : oe ? html`<span class="osapp-name">${oe.name}</span><span class="osapp-auth"><span style=${"color:" + oe.color}>${forkLabel(oe.author)}</span>${oe.coreFork && oe.coreFork !== oe.author ? html`<span class="ce-by"> · </span><span style=${"color:" + turnColor(oe.coreFork)}>${forkLabel(oe.coreFork)}</span>` : null}</span>`
                 : html`<span class="osapp-name osapp-dim">${label}</span><span class="osapp-auth osapp-dim">${T("no client")}</span>`}
          </span>
          ${many ? html`<span class="osapp-car">▾</span>` : null}
          ${oe && oe.none ? html`<span class="osapp-bub"><span class="osapp-bub-txt"><b>${T("Not offered")}</b><span class="ce-by">${T(" — {os} users get no card for this server", { os: label })}</span></span></span>`
            : oe ? html`<span class="osapp-bub"><span class="osapp-bub-txt"><b>${oe.name}</b>${oe.coreFork ? html`<span class="ce-by"> ${T("val|with")} </span><span style=${"color:" + turnColor(oe.coreFork)}>${forkLabel(oe.coreFork)}</span><span class="ce-by"> ${T("val|core")}</span>` : html`<span class="ce-by"> ${Trich("by {v1}", { v1: html`<span style=${"color:" + oe.color}>${forkLabel(oe.author)}</span>` })}</span>`}${offered ? html`<span class="ce-by">${T(" offered to {v1} users", { v1: label })}</span>` : null}</span><${ClientEntryBadges} e=${oe}/></span>` : null}
        </button>`;
      })}
    </div>
    ${openOs && openEntries.length ? html`<div class="osapp-menu" onClick=${ev => ev.stopPropagation()}>
      <div class="osapp-menu-hd">${T("Choose the {v1} app", { v1: openLabel })}</div>
      ${openEntries.map(en => html`<button key=${en.key} type="button"
        class=${"cpick-opt" + (openCur && en.key === openCur.key ? " on" : "")} onClick=${() => pick(openOs, en.key)}>
        <${ClientEntryLabel} e=${en}/><${ClientEntryBadges} e=${en}/></button>`)}
      ${""/* LAST, and set apart: offering nothing is a deliberate choice, not one more app. Picking it drops this
            server from that OS's subscription pages entirely — no card, rather than a client that can't connect. */}
      <button type="button" class=${"cpick-opt cpick-none" + (openCur && openCur.none ? " on" : "")}
        onClick=${() => pick(openOs, NONE_KEY)}>
        <span><b>${T("Don't offer")}</b><span class="ce-by">${T(" for {os}", { os: openLabel })}</span></span>
        <span class="cpick-none-hint">${T("no card on their page")}</span></button>
    </div>` : null}
    ${!anyApp ? html`<div class="notice" style="margin-top:12px"><${Ic} i="info"/><span>${T("No {v1} client app yet.", { v1: f.label })}</span></div>` : null}
  <//>`;
}
// The "Client parameters" body — the selected app's Default settings for this (server, OS). embedded → the parent
// proxy sheet's Save commits; standalone (fork modal) → its own Save button.
export function TurnClientParams({ ctl, embedded }) {
  const { cSchema, cName, osLabel, effVals, stageSetting, dirty, save, busy, flash, e } = ctl;
  if (!e) return html`<div class="hint">${T("Pick a client app above first.")}</div>`;
  return html`<${Fragment}>
    ${""/* "Not offered" has no settings — but it still has to be SAVEABLE, so this replaces the form only, never
          the footer the Save button lives in (returning early here left the choice unable to be committed). */}
    ${e.none
      ? html`<div class="hint">${T("This server isn't offered on {v1} — those users won't see a card for it, so there's nothing to configure. Pick an app above to start offering it again.", { v1: osLabel })}</div>`
      : (cSchema && cSchema.length)
      ? html`<${TurnDefaultsForm} schema=${cSchema} values=${effVals} onSet=${stageSetting} busy=${busy}/>`
      : html`<div class="hint">${T("{v1} has no settings the panel can preset — its options are set in the app itself.", { v1: cName })}</div>`}
    ${embedded ? null : html`<div style="display:flex;align-items:center;gap:12px;margin-top:16px">
        <span class="faint" style="font-size:12px">${e.none ? T("{v1} users will be offered nothing for this server", { v1: osLabel }) : Trich("{v1} users will be offered {v2}", { v1: osLabel, v2: clientAppLabel(e) })}</span>
        <span class="grow"></span>
        ${flash ? html`<span class="vk-status ok">${flash}</span>` : null}
        <button class="btn btn-primary" disabled=${busy || !dirty} onClick=${() => save(true)}>${busy ? T("Saving…") : T("Save")}</button>
      </div>`}
  <//>`;
}
// Standalone client picker (opened from a fork-row platform button): app picker + its Default settings + a Save.
export function ServerClientsBody({ fork, initialOs, initialLine }) {
  const ctl = useTurnClients(fork, null, initialOs, initialLine);
  return html`<${Fragment}>
    <${TurnAppsPicker} ctl=${ctl}/>
    <div style="margin-top:16px"><${TurnClientParams} ctl=${ctl} embedded=${false}/></div>
  <//>`;
}
// "Check client rosters" → fetch each client app's curated schema SOURCE from GitHub and flag drift vs the last-
// acknowledged commit. Detection only (heterogeneous sources → the schema edit is a code change); "Mark reviewed"
// records that we've caught up to the current upstream.
export function openRosterCheck() { pushModal(html`<${RosterCheckSheet}/>`); }
// Always-on client grid: parseable forks (p4/report) get per-field counters + adopt + Set-version rollback; the
// ack-only forks (Markdown/Kotlin-pending, roster-check) show commit drift + whole-client acknowledge.
export function RosterCheckSheet() {
  const [data, setData] = useState(null); const [err, setErr] = useState(null);
  const [checking, setChecking] = useState(false); const [busy, setBusy] = useState({});
  const load = async (refresh) => {
    setChecking(true); setErr(null);
    try {
      const [p4, p1] = await Promise.all([api.p4Report(refresh), api.rosterCheck()]);
      if (p4 && p4.ok && p1 && p1.ok) setData({ p4: p4.data.clients || {}, p1: p1.data.clients || {} });
      else setErr(srvText(p4) || srvText(p1) || T("check failed"));
    } catch (e) { setErr((e && e.message) || T("check failed")); }
    finally { setChecking(false); }
  };
  useEffect(() => { load(false); }, []);
  const reload = () => load(false);
  const withBusy = async (cid, fn) => { setBusy(m => ({ ...m, [cid]: true })); try { await fn(); } catch (_) {} setBusy(m => { const n = { ...m }; delete n[cid]; return n; }); };
  const ack = (cid) => withBusy(cid, async () => { const r = await api.rosterAck(cid); if (r && r.ok) await load(false); });
  const setVersion = (cid, index) => withBusy(cid, async () => { await api.p4SetVersion(cid, index); await load(false); });
  const p1c = (data && data.p1) || {}, p4c = (data && data.p4) || {};
  const cids = Object.keys(p1c).length ? Object.keys(p1c) : Object.keys(p4c);
  // `unwatched` is a state, not a failure: a client nobody watches used to be dropped from this list entirely,
  // which read as full coverage. Falling back to `unknown` here would have said "couldn't check" — we tried and
  // failed — when the truth is we never look (amurcanov's WDTT: upstream discontinued 2026-08-04).
  const TAG = { up_to_date: ["tg-ready", "check", T("up to date")], changed: ["tg-pending", "warn", T("changed")],
                unknown: ["tg-off", "info", T("couldn't check")], unwatched: ["tg-off", "info", T("not watched")] };
  return html`<${Sheet} title=${T("Client rosters")} width=${740} noGuard=${true} onClose=${closeModal} onBack=${closeModal}
      foot=${footRow({ left: html`<button class="btn btn-mini" disabled=${checking} onClick=${() => load(true)}><span class=${checking ? "ic-spin" : ""}><${Ic} i="refresh"/></span> ${checking ? T("Checking…") : T("Re-check")}</button>`, cancelLabel: T("Close"), onCancel: closeModal })}>
    <p class="hint" style="margin:2px 0 14px">${T("Each client app's config schema vs upstream on GitHub.")} <b style="color:var(--online)">+n</b> ${T("new adoptable fields ·")} <b style="color:var(--ready)">+y</b> ${T("new values ·")} <b style="color:var(--dangling)">−</b> ${T("removed ·")} <b style="color:var(--fault)">+x</b> ${T("new items that need a panel update (encoder wiring) before they work.")} <b>${T("Set version")}</b> ${T("rolls a client back to a previous app version.")}</p>
    ${!data && !err ? html`<div class="loading"><span class="spin"></span>${T("loading…")}</div>`
      : err ? html`<div class="notice warn"><${Ic} i="warn"/><span>${err}</span></div>`
      : html`<${Fragment}>
        ${!data.rate_limited ? null
            : data.watch_via !== "api"
            ? html`<div class="notice warn" style="margin-bottom:12px"><${Ic} i="warn"/><span>${Trich(
                "*GitHub is rate-limiting this panel* for the few sources the published list does not cover, so those rows could not be checked — it is the budget, not the sources. It clears in about {v1} min.",
                { v1: Math.max(1, Math.ceil((data.rate_limited * 1000 - Date.now()) / 60000)) })}</span></div>`
            : html`<div class="notice warn" style="margin-bottom:12px"><${Ic} i="warn"/><span>${Trich(
                "*This panel could not fetch the published client fingerprints*, so it fell back to asking GitHub directly and hit the 60-an-hour limit. Check that the panel can reach *raw.githubusercontent.com* — with it, these rows cost no GitHub budget at all. It clears in about {v1} min.",
                { v1: Math.max(1, Math.ceil((data.rate_limited * 1000 - Date.now()) / 60000)) })}</span></div>`}
        <div class="rosterlist">
          ${cids.map(cid => {
            const p4 = p4c[cid], p1 = p1c[cid], t = p1 ? (TAG[p1.status] || TAG.unknown) : null;
            const color = turnClientColor(cid), author = (turnClientAuthor(cid) || {}).fork;
            const name = (p4 && p4.name) || (p1 && p1.name) || cid;
            const p4has = p4 && rcTotal(p4.counts) > 0;
            return html`<div class="roster-row" key=${cid}>
              <div class="roster-hd">
                <span class="roster-nm" style=${color ? "color:" + color : ""}>${name}</span>${author ? html`<span class="roster-by">${T("by {v1}", { v1: forkLabel(author) })}</span>` : null}
                ${p4 ? RosterCounts(p4.counts) : (t ? html`<span class=${"tg " + t[0]} title=${p1.status === "unwatched" ? T("No upstream source is tracked for this client — a format change here would not raise a flag.") : (p1.status === "unknown" ? T("The tracked file could not be fetched — the check did not run.") : "")}><${Ic} i=${t[1]}/>${t[2]}</span>` : null)}
                <span class="grow"></span>
                ${p4 && (p4.versions || []).length ? SetVersionPicker(p4, i => setVersion(cid, i), busy[cid]) : null}
                ${p4has ? html`<button class="btn btn-mini" disabled=${busy[cid]} onClick=${() => openRosterP4Review(cid, p4, reload)}>${T("Review")}</button>` : null}
                ${!p4 && p1 && p1.status === "changed" ? html`<button class="btn btn-mini" disabled=${busy[cid]} onClick=${() => openRosterReview(cid, p1, ack)}>${busy[cid] ? T("saving…") : T("Review")}</button>` : null}
              </div>
              ${p4 ? null : (p1 ? RosterP1Files(p1) : null)}
            </div>`;
          })}
          <div class="hint faint" style="margin-top:10px">${Trich("Rate-limited by GitHub (60/hour unauthenticated); set `SWG_GH_TOKEN` to lift it. A field tagged \"needs wiring\" becomes usable after a panel update.")}</div>
        </div><//>`}
  <//>`;
}
export function rcTotal(c) { return c ? (c.n + c.x + c.m + (c.y || 0) + (c.z || 0)) : 0; }
export function RosterCounts(c) {
  if (rcTotal(c) === 0) return html`<span class="tg tg-ready"><${Ic} i="check"/>${T("up to date")}</span>`;
  return html`<span class="rc-counts">${c.n ? html`<span class="rc-cnt add" title=${T("new adoptable fields")}>+${c.n}</span>` : null}${c.y ? html`<span class="rc-cnt val" title=${T("new values for existing settings")}>+${c.y}</span>` : null}${c.m ? html`<span class="rc-cnt rem" title=${T("fields removed upstream")}>−${c.m}</span>` : null}${c.z ? html`<span class="rc-cnt rem" title=${T("values removed upstream")}>−${c.z}</span>` : null}${c.x ? html`<span class="rc-cnt wire" title=${T("new fields/values — need a panel update to use")}>+${c.x}</span>` : null}</span>`;
}
export function SetVersionPicker(p4, onPick, busy) {
  const vs = p4.versions || [], pin = p4.pinned_snapshot;
  return html`<${Dropdown} className="rc-ver" disabled=${busy} value=${pin === null || pin === undefined ? "" : pin}
    onChange=${v => onPick(v === "" ? null : v)} title=${T("Roll this client's schema to a previous app version")}
    ariaLabel=${T("Roll this client's schema to a previous app version")}
    options=${[{ value: "", label: T("↻ Track latest") },
               ...vs.map((v, i) => ({ value: i, label: (v.app_version || ("v" + (i + 1))) + (i === vs.length - 1 ? " " + T("(latest)") : "") }))]}/>`;
}
export function RosterP1Files(p1) {
  return html`${(p1.files || []).map(f => html`<div class="roster-file"><span class="mono">${f.path.split("/").pop()}</span>
    ${f.status === "changed" ? html`<a href=${f.compare_url || f.url} target="_blank" rel="noopener">${T("view change → {v1}", { v1: f.latest_commit })}</a>`
      : f.status === "unknown" ? html`<a class="faint" href=${f.url} target="_blank" rel="noopener">${T("couldn't fetch")}</a>`
      : html`<span class="faint">${f.latest_commit || T("file|current")}</span>`}</div>`)}`;
}
// P4 review: adopt green (Add) / red (Remove) via p4/adopt; orange needs-wiring rows are disabled + labelled.
export function openRosterP4Review(cid, rep, onDone) { pushModal(html`<${RosterP4ReviewSheet} cid=${cid} rep=${rep} onDone=${onDone}/>`); }
export function turnClientFieldLabel(cid, key) {
  const cs = ((((Store.turnCatalog || {}).clients || {})[cid] || {}).settings) || [];
  const s = cs.find(x => x.key === key);
  return (s && s.label) || key;
}
export function RosterP4ReviewSheet({ cid, rep, onDone }) {
  const lbl = f => turnClientFieldLabel(cid, f);
  const items = [];
  (rep.added || []).forEach(f => items.push({ key: "a:" + f, kind: "add", field: f, adoptable: true }));
  (rep.removed || []).forEach(f => items.push({ key: "r:" + f, kind: "rem", field: f, adoptable: true }));
  (rep.value_diff || []).forEach(v => {
    (v.added || []).forEach(val => items.push({ key: "va:" + v.field + ":" + val, kind: v.adoptable_add ? "vadd" : "vwire", field: v.field, value: val, adoptable: !!v.adoptable_add }));
    (v.removed || []).forEach(val => items.push({ key: "vr:" + v.field + ":" + val, kind: "vrem", field: v.field, value: val, adoptable: true }));
  });
  (rep.needs_wiring || []).forEach(f => items.push({ key: "w:" + f, kind: "wire", field: f, adoptable: false }));
  const adoptable = items.filter(i => i.adoptable);
  const [checked, setChecked] = useState(() => { const m = {}; adoptable.forEach(i => m[i.key] = true); return m; });
  const [busy, setBusy] = useState(false);
  const allOn = adoptable.length > 0 && adoptable.every(i => checked[i.key]);
  const someOn = adoptable.some(i => checked[i.key]);
  const toggleAll = () => { const v = !allOn; setChecked(() => { const m = {}; adoptable.forEach(i => m[i.key] = v); return m; }); };
  const toggle = k => setChecked(m => ({ ...m, [k]: !m[k] }));
  const adopt = async () => {
    setBusy(true);
    const add = items.filter(i => i.kind === "add" && checked[i.key]).map(i => i.field);
    const remove = items.filter(i => i.kind === "rem" && checked[i.key]).map(i => i.field);
    const vadd = {}, vrem = {};
    items.filter(i => i.kind === "vadd" && checked[i.key]).forEach(i => (vadd[i.field] = vadd[i.field] || []).push(i.value));
    items.filter(i => i.kind === "vrem" && checked[i.key]).forEach(i => (vrem[i.field] = vrem[i.field] || []).push(i.value));
    try { await api.p4Adopt(cid, { add, remove, vadd, vrem }); } finally { closeModal(); onDone && onDone(); }
  };
  const color = turnClientColor(cid);
  return html`<${Sheet} title=${T("Review changes")} width=${580} noGuard=${true} onClose=${closeModal} onBack=${closeModal}
      foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" disabled=${busy} onClick=${closeModal}>${T("Preserve current")}</button><button class="btn btn-primary" disabled=${busy || !adoptable.length} onClick=${adopt}>${busy ? T("adopting…") : T("Adopt changes")}</button><//>`}>
    <p class="hint" style="margin:2px 0 12px">${T("Schema changes for")} <b style=${color ? "color:" + color : ""}>${rep.name || cid}</b>${rep.app_version ? T(" (upstream {ver})", { ver: rep.app_version }) : ""}. <b style="color:var(--fault)">${T("Needs-wiring")}</b> ${T("items can't be adopted until a panel update teaches the encoder to emit them.")}</p>
    <div class="revlist">
      ${adoptable.length ? html`<label class="rev-all"><input type="checkbox" checked=${allOn} ref=${el => el && (el.indeterminate = !allOn && someOn)} onChange=${toggleAll}/><span>${T("Check all")}</span></label>` : null}
      ${items.map(i => html`<label class=${"rev-item " + i.kind + (i.adoptable ? "" : " disabled")} key=${i.key}>
        <input type="checkbox" disabled=${!i.adoptable} checked=${i.adoptable ? !!checked[i.key] : false} onChange=${() => i.adoptable && toggle(i.key)}/>
        ${i.kind === "add" ? html`<span class="fd-sum add">${T("Add {v1}", { v1: i.field })}</span>`
          : i.kind === "rem" ? html`<span class="fd-sum rem">${T("Remove {v1}", { v1: i.field })}</span>`
          : i.kind === "vadd" || i.kind === "vwire" ? html`<span class="fd-sum val">${T("Add {value} to {field}", { value: i.value, field: lbl(i.field) })}</span>`
          : i.kind === "vrem" ? html`<span class="fd-sum rem">${T("Remove {value} from {field}", { value: i.value, field: lbl(i.field) })}</span>`
          : html`<span class="rev-file mono">${i.field}</span>`}
        <span class="grow"></span>
        ${i.kind === "wire" || i.kind === "vwire" ? html`<span class="rc-wtag">${T("Needs wiring")}</span>` : null}
      </label>`)}
    </div>
  <//>`;
}
// Flatten a client's changed files into individual, reviewable changes: one item per added/removed field, or a single
// T("source changed") item for commit-only sources we can't field-parse (Kotlin / Markdown).
export function rosterChanges(client) {
  const items = [];
  for (const f of (client.files || [])) {
    if (f.status !== "changed") continue;
    const fname = f.path.split("/").pop(), fd = f.field_diff;
    const na = fd ? (fd.added || []) : [], nr = fd ? (fd.removed || []) : [];
    if (na.length || nr.length) {
      na.forEach(x => items.push({ key: fname + ":+" + x, file: fname, kind: "add", field: x, assisted: !!fd.assisted }));
      nr.forEach(x => items.push({ key: fname + ":-" + x, file: fname, kind: "rem", field: x, assisted: !!fd.assisted }));
    } else {
      items.push({ key: fname + ":src", file: fname, kind: "src", field: null });
    }
  }
  return items;
}
// "Review" → child modal listing each upstream change with a checkbox. "Adopt changes" records we've caught up
// (rosterAck); "Preserve current" backs out untouched. Field selection is a review aid — ack is whole-client (the
// schema edit itself, when one's needed, stays a code change), so this confirms the operator has seen the drift.
export function openRosterReview(cid, client, onAdopt) { pushModal(html`<${RosterReviewSheet} cid=${cid} client=${client} onAdopt=${onAdopt}/>`); }
export function RosterReviewSheet({ cid, client, onAdopt }) {
  const items = rosterChanges(client);
  const [checked, setChecked] = useState(() => { const m = {}; items.forEach(i => m[i.key] = true); return m; });
  const [busy, setBusy] = useState(false);
  const allOn = items.length > 0 && items.every(i => checked[i.key]);
  const someOn = items.some(i => checked[i.key]);
  const toggleAll = () => { const v = !allOn; setChecked(() => { const m = {}; items.forEach(i => m[i.key] = v); return m; }); };
  const toggle = k => setChecked(m => ({ ...m, [k]: !m[k] }));
  const adopt = async () => { setBusy(true); try { await onAdopt(cid); } finally { closeModal(); } };
  const color = turnClientColor(cid);
  return html`<${Sheet} title=${T("Review changes")} width=${520} noGuard=${true} onClose=${closeModal} onBack=${closeModal}
      foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" disabled=${busy} onClick=${closeModal}>${T("Preserve current")}</button><button class="btn btn-primary" disabled=${busy} onClick=${adopt}>${busy ? T("adopting…") : T("Adopt changes")}</button><//>`}>
    <p class="hint" style="margin:2px 0 12px">${T("Upstream changes to")} <b style=${color ? "color:" + color : ""}>${client.name}</b>${T("'s config schema since you last reviewed it. Adopting records you've caught up — the schema edit itself, if one's needed, is a code change.")}</p>
    ${!items.length
      ? html`<div class="notice"><${Ic} i="info"/><span>${T("The source moved but nothing field-level was parsed — adopt to acknowledge the new commit.")}</span></div>`
      : html`<div class="revlist">
          <label class="rev-all"><input type="checkbox" checked=${allOn} ref=${el => el && (el.indeterminate = !allOn && someOn)} onChange=${toggleAll}/><span>${T("Check all")}</span></label>
          ${items.map(i => html`<label class=${"rev-item " + i.kind} key=${i.key}><input type="checkbox" checked=${!!checked[i.key]} onChange=${() => toggle(i.key)}/>
            <span class="rev-file mono">${i.file}</span>
            ${i.kind === "add" ? html`<span class="fd-sum add">+ ${i.field}</span>` : i.kind === "rem" ? html`<span class="fd-sum rem">− ${i.field}</span>` : html`<span class="faint">${T("source changed")}</span>`}
            ${i.assisted ? html`<span class="fd-approx" title=${T("Best-effort parse (Python/Go source)")}>≈</span>` : null}</label>`)}
        </div>`}
  <//>`;
}
// Servers-tab gear → set a fork's SERVER-flag defaults (turn_server_defaults[fork]) — pre-fills new proxies of that fork.
// Version & rollback for a whole fork, PER NODE. A fork shares ONE binary per node (both -connect and WDTT), so the
// version + rollback hold live per (node, fork) — every instance of the fork on a node moves together. Lives in the
// fork settings modal (not the per-instance sheet) because that's the granularity. -connect rolls back by reinstalling
// each of the fork's services to the pinned tag; WDTT sets the per-fork hold (its reconcile swaps the shared binary).
// Compare version-ish tags numerically (v2.0.1 > v1.8.0 > v11-vs-v2 by segment) → >0 when `a` is newer.
export function verCmp(a, b) {
  const seg = s => String(s).replace(/^v/i, "").split(/[^0-9]+/).filter(x => x !== "").map(Number);
  const pa = seg(a), pb = seg(b);
  for (let i = 0; i < Math.max(pa.length, pb.length); i++) { const d = (pa[i] || 0) - (pb[i] || 0); if (d) return d; }
  return 0;
}
// A build the node undid because it did not stay up (swg-noded _csqtt_update_binary, 1.8.12 item 33 D6): which one, what runs
// instead, and the node's own reason (its log line, English as every node error).
function verFailedText(vf, inst) {
  return T("{v1} did not stay up on the node — it is back on {v2}: {v3}", { v1: vf.ver || "?", v2: inst || "—", v3: vf.why || "" });
}
// MRTT 2.1 keys a device it first sees by the password it came with; an older MRTT does not know that key, so it turns such a
// device away as a second device on its password (rig mrtt13.sh Y, 2026-12-11). Said where a rollback is picked — a note, not a
// block (docs/MRTT-UPSTREAM-UPDATES-PLAN.md risk 2). "" when no listed version is older than that.
const MRTT_DEVICE_KEYS = "mrtt-2.1";
// swg-noded's MRTT_DL_BUSY, word for word: a new MRTT server's error while its node downloads MRTT itself (1.8.13 item 9b) —
// the server page reads it as «downloading», not «never created» (js/iface.js)
export const MRTT_DL_BUSY = "downloading MRTT from GitHub (the panel's mirror does not have it) — the server follows by itself when it is in";
// swg-noded's MRTT_GONE, word for word: the version was removed by its author and nothing else was taken. The words are their own
// catalog key; any other node error stays as the node wrote it.
export const MRTT_GONE = "The author of MRTT removed this version, so it can't be downloaded. Update MRTT in Settings → Turn proxies: press “Check for updates” at the bottom, then “update to …” in the ttrroyy row at the top. If this node is held on a version, pick another one with that row's gear.";
export const nodeErrText = e => e === MRTT_GONE ? T("The author of MRTT removed this version, so it can't be downloaded. Update MRTT in Settings → Turn proxies: press “Check for updates” at the bottom, then “update to …” in the ttrroyy row at the top. If this node is held on a version, pick another one with that row's gear.") : e;
// Why a server that should run does not, or "": the node's error for it — not while its node downloads MRTT, which ends by itself
export const startErr = (nrec, iface) => { const e = ((nrec || {}).cmd_errors || {})[iface] || ""; return e === MRTT_DL_BUSY ? "" : nodeErrText(e); };
// A program on its way to the node (1.8.14 card 17, swg-noded's `fetch`): undefined = none, "" = it downloads, else why the last
// try failed. `key` = a server's interface or a proxy's service. `fresh` = a new one, which waits for it; one that runs goes on.
// `own` = the server's own error, a fact beside it: a card has room for one tag, and one that is down for a reason of its own says that;
// its page says both.
export const fetchOf = (nrec, key) => ((nrec || {}).fetch || {})[key];
const fetchText = (fresh, turn) => turn ? T("The node is downloading this proxy. It starts by itself when the download is done.")
  : fresh ? T("The node is downloading this server. It starts by itself when the download is done.")
  : T("The node is downloading the new version. Until then the server runs the old one and clients stay connected.");
export function FetchTag({ f, fresh, turn, own }) {
  return f === undefined ? null
    : own && fresh ? html`<${StatusTag} cls="tg-busy del" icon="warn" label=${T("tag|failed")} msg=${own} title=${T("Command failed on the node")}/>`
    : f === "" ? html`<${StatusTag} cls="tg tg-pending" icon="clock" label=${T("tag|downloading")} title=${fetchText(fresh, turn)}/>`
    : html`<${StatusTag} cls="tg tg-warn" icon="warn" label=${T("tag|download failed")} msg=${f} title=${T("The node tries again every 5 minutes")}/>`;
}
export function FetchNote({ f, fresh }) {
  f = f && f.replace(/[.\s]+$/, "");      // the sentence around it ends it
  return f ? html`<div class="notice warn"><${Ic} i="warn"/><span>${fresh
      ? Trich("The node could not download this server: *{err}*. It tries again every 5 minutes.", { err: f })
      : Trich("The node could not download the new version: *{err}*. It tries again every 5 minutes.", { err: f })}</span></div>`
    : html`<div class="notice"><${Ic} i="clock"/><span>${fetchText(fresh)}</span></div>`;
}
export function mrttRollbackNote(versions) {
  return (versions || []).some(v => String(v).startsWith("mrtt-") && verCmp(v, MRTT_DEVICE_KEYS) < 0)
    ? T("An MRTT version older than 2.1 turns away each device that first connected on 2.1 or newer (it counts as a second device on the password); they connect again once the server is back on 2.1 or newer.")
    : "";
}
export function ForkVersionPanel({ f, commitRef, onDirty }) {
  useStore();
  const fork = f.id, kind = f.kind, owner = f.owner;
  const wdtt = kind === "wdtt";
  const csqtt = kind === "csqtt";   // panel-hosted single binary (like WDTT), reported under snap.csqtt — its own iface, no fork variance
  // nodes running this fork + the installed version (shared per fork on a node) + the service/iface list to act on
  const running = {};
  for (const [nid, snap] of Object.entries(Store.stats || {})) {
    if ((csqtt || wdtt) && Store.isMirror(nid)) continue;   // a failover node's servers run its primary's held build (§12.4): its
    //                                                  version doors refuse them, as the updates list leaves them out
    // csqtt: one binary per (node, VERSION) — a node running 2.1 and 2.5 is two rows, each with its own build and hold
    if (csqtt) { for (const c of (snap.csqtt || [])) if (c && c.iface && (c.fork || "csqtt") === fork) { const ln = c.line || CSQTT_DEFAULT_LINE, k = ln === CSQTT_DEFAULT_LINE ? nid : nid + "@" + ln;
      const m = running[k] = running[k] || { version: "", ids: [], node: nid, line: ln }; if (c.version) m.version = c.version; if (c.ver_failed) m.failed = c.ver_failed; m.ids.push(c.iface); } }
    else if (wdtt) { for (const w of (snap.wdtt || [])) if (w && w.fork === fork && w.iface) { const m = running[nid] = running[nid] || { version: "", ids: [] }; if (w.version) m.version = w.version; m.ids.push(w.iface); } }
    else { for (const tp of (snap.turn_proxies || [])) if (tp.service && turnFork(tp.service) === fork) { const m = running[nid] = running[nid] || { version: "", ids: [] }; if (tp.version) m.version = tp.version; m.ids.push(tp.service); } }
  }
  const nodeOf = k => (running[k] || {}).node || k;   // a row key is the node id — or "<node>@<line>" for a csqtt version other than 2.1
  const nids = Object.keys(running).sort((a, b) => Store.byNode(nodeOf(a), nodeOf(b)) || a.localeCompare(b));
  const [vmap, setVmap] = useState({});   // nid -> versions[] (newest-first). ONLY the version list loads async.
  const [sel, setSel] = useState({});     // nid -> user override; absent = the actual hold (heldOf) — so the dropdown shows the right value on open, no "latest" flash
  const holdId = csqtt ? "csqtt" : fork;   // every csqtt fork's hold is keyed by its line (_csqtt_hold_svc: csqtt, csqtt@2.5, csqtt@mrtt)
  const heldOf = k => { const r = running[k] || {}; return (Store.turnHolds[nodeOf(k)] || {})[r.line && r.line !== CSQTT_DEFAULT_LINE ? holdId + "@" + r.line : holdId] || ""; };   // sync, from /api/state → correct current selection immediately
  const curSel = nid => (nid in sel ? sel[nid] : heldOf(nid));
  const key = nids.join(",");
  useEffect(() => { let live = true; (async () => {
    const out = {};
    for (const nid of nids) {
      if (csqtt) { const r = await api.csqttVersions({ node: nodeOf(nid), iface: running[nid].ids[0] || "" }); if (r && r.ok) out[nid] = r.data.versions || []; }   // one binary per (node, version): the iface names the version
      else if (wdtt) { const r = await api.wdttVersions({ node: nid, iface: running[nid].ids[0] || "", fork }); if (r && r.ok) out[nid] = r.data.versions || []; }
      else { const r = await api.turnVersions({ owner, node: nid, fork }); if (r && r.ok) out[nid] = (r.data.tags || []).map(t => t.tag); }
    }
    if (live) setVmap(out);
  })(); return () => { live = false; }; }, [key, fork]);
  const dirty = nids.some(nid => curSel(nid) !== heldOf(nid));
  useEffect(() => { if (onDirty) onDirty(dirty); }, [dirty]);
  // The sheet's Save calls this: apply each changed node — pin a version (hold) or "" = release the hold + take latest.
  // Returns a list of human-readable errors (empty = ok) so Save can surface a failure instead of silently "succeeding".
  if (commitRef) commitRef.current = async () => {
    const errs = [];
    for (const nid of nids) {
      const want = curSel(nid), cur = heldOf(nid);
      if (want === cur) continue;
      if (csqtt) { const r = await api.csqttVersion({ node: nodeOf(nid), iface: running[nid].ids[0] || "", ver: want }); if (r && !r.ok) errs.push(Store.nodeName(nodeOf(nid)) + ": " + (srvText(r) || "failed")); }
      else if (wdtt) { const r = await api.wdttVersion({ node: nid, iface: running[nid].ids[0], ver: want }); if (r && !r.ok) errs.push(Store.nodeName(nid) + ": " + (srvText(r) || "failed")); }   // `else`: a csqtt row fell through to the turn-proxy reinstall below, asking to reinstall "csqtt1" as a service
      else { for (const svc of running[nid].ids) { const r = await api.turnReinstall({ node: nid, service: svc, owner, ...(want ? { tag: want } : {}) }); if (r && !r.ok) { errs.push(Store.nodeName(nid) + ": " + (srvText(r) || "failed")); break; } } }
    }
    return errs;
  };
  if (!nids.length) return html`<div class="hint">${T("Not deployed on any node yet — version & rollback appear once a {v1} server is running.", { v1: f.label || fork })}</div>`;
  // A node whose running version doesn't match a pin it was told to install → the reinstall FAILED on the node
  // (e.g. a checksum mismatch); surface it rather than pretend the pin took.
  return html`<div class="fvp">${nids.map(nid => { const versions = vmap[nid] || []; const inst = running[nid].version || "—"; const held = heldOf(nid);
    const sorted = versions.slice().sort((a, b) => verCmp(b, a));   // newest first
    const latest = sorted[0] || "";
    let opts = sorted.filter(x => x !== latest);   // the newest IS "Use latest" — don't list it as a pin too
    if (held && !opts.includes(held)) opts = [held, ...opts].sort((a, b) => verCmp(b, a));   // but keep a held-at-latest pin selectable
    const mismatch = held && inst !== "—" && inst !== held;   // held at X but running Y → the node rejected/failed the swap
    return html`<div class="fvp-node" key=${nid}>
      <div class="fvp-head">
        <span class="fvp-dot" style=${"background:" + (Store.nodeColor(nodeOf(nid)) || "var(--ink)")}></span>
        <b class="fvp-nm">${Store.nodeName(nodeOf(nid))}</b>${csqtt && (csqttLinesOn() || running[nid].line !== CSQTT_DEFAULT_LINE) ? html` <span class="faint">${csqttLineName(running[nid].line)}</span>` : null}
        <span class="fvp-ver">${T("Installed")} <span class="mono">${inst}</span>${running[nid].ids.length > 1 ? html` · <span class="faint">${plural(running[nid].ids.length, "server")}</span>` : ""}</span>
        ${held ? html`<span class="tg" style=${"color:var(--" + (mismatch ? "dangling" : "warn") + ");background:color-mix(in srgb,var(--" + (mismatch ? "dangling" : "warn") + ") 16%,transparent)"}>${T("held · {v1}", { v1: held })}</span>` : null}
      </div>
      <div class="fvp-act">
        <${Dropdown} className="selwrap fvp-sel" value=${curSel(nid)} ariaLabel=${T("Use latest version")}
          onChange=${v => setSel(m => ({ ...m, [nid]: v }))}
          options=${[{ value: "", label: T("Use latest version") }, ...opts.map(x => ({ value: x, label: x }))]}/>
        ${curSel(nid) !== heldOf(nid) ? html`<span class="fvp-pend"><${Ic} i="pencil"/> ${T("tag|unsaved")}</span>` : null}
      </div>
      ${mismatch ? html`<div class="notice warn" style="margin:2px 0 0"><${Ic} i="warn"/><span>${Trich("Pinned to *{held}* but the node is still running *{inst}* — the version swap failed on the node (often a checksum mismatch). Check the proxy's status, then re-try or pick a different version.", { held, inst })}</span></div>` : null}
      ${(() => { const note = csqtt && running[nid].line === "2.5" && curSel(nid) !== heldOf(nid) ? csqttOwnerRollbackNote(nodeOf(nid), running[nid].ids, curSel(nid)) : "";
        return note ? html`<div class="notice warn" style="margin:2px 0 0"><${Ic} i="warn"/><span>${note}</span></div>` : null; })()}
      ${running[nid].failed ? html`<div class="notice warn" style="margin:2px 0 0"><${Ic} i="warn"/><span>${verFailedText(running[nid].failed, inst)}</span></div>` : null}
    </div>`; })}
    ${(() => { const note = csqtt && csqttForkLine(fork) === "mrtt" ? mrttRollbackNote(Object.values(vmap).flat()) : "";
      return note ? html`<div class="notice warn" style="margin:6px 0 0"><${Ic} i="warn"/><span>${note}</span></div>` : null; })()}
  </div>`;
}
// Apply one row of Store.turnUpdates. The action differs by kind because the update UNIT differs: a
// turn-proxy is reinstalled per service, while WDTT and csqtt share one binary per (fork,node) / per node —
// there, releasing the hold is the update, and the node swaps the binary and restarts every instance itself.
// Returns "" on success, else a human-readable error.
export async function applyTurnUpdate(row) {
  const { fork, kind, node, ids = [] } = row || {};
  // MRTT (1.8.12 item 33): one version for every MRTT server on the panel — upstream's newest, downloaded and checked by the
  // panel first; each server that is not held follows on its next sync. The sheet calls it once per run (its rows share it).
  if (kind === "csqtt" && row.line === "mrtt") {
    const r = await api.mrttUpdate();
    if (r && r.ok && r.data && r.data.note) toast(srvText(r.data.note), "ok");   // still downloading: the servers follow when it is in
    return (r && r.ok) ? "" : (srvText(r) || T("failed"));
  }
  if (kind === "csqtt") { const r = await api.csqttVersion({ node, iface: ids[0] || "", ver: "" }); return (r && r.ok) ? "" : (srvText(r) || T("failed")); }
  if (kind === "wdtt")  { const r = await api.wdttVersion({ node, iface: ids[0] || "", ver: "" });  return (r && r.ok) ? "" : (srvText(r) || T("failed")); }
  const owner = (turnForkList().find(x => x.id === fork) || {}).owner || "";
  // No tag — as Settings → Turn proxies' update: a tag is a ROLLBACK the server holds («Держим …», gone from this badge for
  // good). The server installs the newest release (turn_pin re-checks a cached pin that disagrees with this badge's list;
  // if GitHub does not answer it re-installs the last verified release and the badge keeps offering the new one). A
  // user's report, 2026-12-02; card 16b
  for (const svc of ids) {   // one binary per service here — each is its own reinstall
    const r = await api.turnReinstall({ node, service: svc, owner });
    if (r && !r.ok) return srvText(r) || T("failed");
  }
  return "";
}

// Review + apply the turn-family updates the header badge counts. One row per (fork, node) — the update unit,
// so a row that covers three services says so rather than pretending to be three separate jobs.
export function TurnUpdateSheet({ node }) {
  // `node` scopes the sheet to one node — opened from that node's Turn-proxies panel, where the count on the
  // button has to be the count in the sheet. Unset from the header badge, which speaks for the whole fleet.
  const rows = (Store.turnUpdates || []).filter(r => !node || r.node === node);
  const [busy, setBusy] = useState("");          // "" | fork|node key | "*" for Update all
  const [done, setDone] = useState({});          // key -> "" (ok) | error text
  const key = r => r.fork + (r.line ? "@" + r.line : "") + "|" + r.node;   // a csqtt version other than 2.1 is its own update unit (`line`)
  // What restarts, named. A turn-proxy's id is its service (vk-turn-proxy-<fork>-56006); the fork half just
  // repeats the row's own label, so it shows as ":56006" — the same name:port convention turn-catalog.js
  // documents. WDTT and csqtt ids are already the interface name.
  const idLabel = (kind, id) => {
    if (kind !== "turn") return id;
    const m = String(id).match(/-(\d+)$/);
    return m ? ":" + m[1] : id;
  };
  // `tok` names the control that owns this run, so a per-fork "Update all" shows its own progress instead of
  // lighting up the sheet-wide one. Serial either way — two binaries swapping at once is two outages at once.
  // A request that THROWS (a network drop, a front's HTML page where JSON was due) ends its row as a refusal does: its words
  // in the row, and the run goes on — never «Updating…» with every button off until the sheet is closed (1.8.13 item 9a).
  const run = async (list, tok) => {
    let mrtt = null;   // ONE MRTT Update per run: it moves every MRTT server, so its rows share the one answer
    try {
      for (const r of list) {
        setBusy(tok || (list.length > 1 ? "*" : key(r)));
        let err;
        try { err = r.kind === "csqtt" && r.line === "mrtt" ? await (mrtt = mrtt || applyTurnUpdate(r)) : await applyTurnUpdate(r); }
        catch (e) { err = String((e && e.message) || e) || T("failed"); }
        setDone(d => ({ ...d, [key(r)]: err }));
      }
    } finally { setBusy(""); }
    await Store.poll().catch(() => {});
  };
  // A version that did not stay up on the node and was undone there (D6): its Update could do nothing, so the row says why
  // in place of its button, and no «Update all» or fork button sends it.
  const failedOf = r => r.kind === "csqtt" ? (((Store.stats[r.node] || {}).csqtt || []).find(c => c && (r.ids || []).includes(c.iface) && c.ver_failed && c.ver_failed.ver === r.latest) || {}).ver_failed : null;
  const pending = rows.filter(r => done[key(r)] === undefined && !failedOf(r));
  const servers = rows.reduce((n, r) => n + (r.ids || []).length, 0);
  const nodes = new Set(rows.map(r => r.node)).size;
  // Grouped by FORK. A fleet of any size repeats the same fork and, almost always, the same version pair on
  // every node — flat rows spent three lines saying "csqtt 2.0.1 → 2.1.5" and buried the node, the one thing
  // that actually differed, in muted text mid-row. The pair moves up to the fork when every node agrees and
  // drops to the node line when they do not, so a shared fact is stated once and a varying one stays visible.
  const groups = [];
  for (const r of rows) {
    let g = groups.find(x => x.fork === r.fork && x.line === r.line);
    if (!g) groups.push(g = { fork: r.fork, line: r.line, latest: r.latest, rows: [] });
    g.rows.push(r);
  }
  // Ordered by what is READ, not by the key. The server sorts rows by fork id, which was the same string
  // until labels arrived; now "qwdtt" prints as SpaceNeuroX and "wdttplus" as Ivan4537, so an id-ordered list
  // looks shuffled — uppercase ids first, then authors in no visible order. Sorting on the rendered label puts
  // the column back in reading order and keeps one author's servers adjacent (amurcanov · WDTT, · CSQTT).
  groups.sort((a, b) => forkPickLabel(a.fork).localeCompare(forkPickLabel(b.fork), undefined, { sensitivity: "base" }) || String(a.line || "").localeCompare(String(b.line || "")));
  for (const g of groups) {
    // csqtt's `latest` is per node (§2.3: a node that can't take 2.6 yet gets 2.5.3) — the pair moves up only when every
    // node agrees on both halves, else each node line prints its own (review F12)
    g.latest = g.rows.every(r => r.latest === g.rows[0].latest) ? g.rows[0].latest : "";
    g.same = g.latest && g.rows.every(r => r.installed === g.rows[0].installed) ? g.rows[0].installed : "";
    g.pend = g.rows.filter(r => done[key(r)] === undefined && !failedOf(r));   // the fork button disappears once its last node is done
  }
  const pair = (inst, latest) => html`<span class="mono">${inst}</span><span class="verarrow">→</span><span class="mono vernew">${latest}</span>`;
  // The footer button is always there, and it always owns the WIDEST action on screen — so whatever that widest
  // action is, it is not also drawn in the list. Two controls with one blast radius is the pair an operator
  // reads twice and still guesses about; hoisting the top one to the fixed, primary position leaves each
  // remaining button unambiguously narrower than the one below it.
  //   many forks  → footer updates the fleet; every fork keeps its own button
  //   one fork    → footer IS that fork's button; the head loses it, nodes keep theirs
  //   one node    → footer IS that node's button; the row loses it and shows only its result
  const solo = groups.length === 1 && groups[0].rows.length === 1 ? groups[0].rows[0] : null;
  const forkHoisted = groups.length === 1 && groups[0].rows.length > 1;
  // Result still belongs in the row even when the button was hoisted — that is where you look to see which
  // node failed, and the footer has no room to say it.
  // An undone version outranks a click's result: an update the node then undid reads as what happened there, never «updated».
  // …and one whose program its node still downloads (card 17) is not «updated» yet.
  const dlOf = r => r.kind === "turn" ? undefined : (r.ids || []).map(i => fetchOf((Store.nodes || []).find(n => n.id === r.node), i)).find(f => f !== undefined);
  const act = (r, hoisted) => { const dl = dlOf(r); if (dl !== undefined && !failedOf(r)) return html`<${FetchTag} f=${dl}/>`;
    const st = done[key(r)], vf = failedOf(r); return vf ? html`<span class="tf-chk"><${Ic} i="warn"/> ${verFailedText(vf, r.installed)}</span>`
    : st === "" ? html`<span class="tf-chk ok"><${Ic} i="check"/> ${T("updated")}</span>`
    : st ? html`<span class="tf-chk"><${Ic} i="warn"/> ${st}</span>`
    : hoisted ? null
      : html`<button class="btn btn-mini" disabled=${!!busy} onClick=${() => run([r])}>${busy === key(r) ? T("Updating…") : T("Update")}</button>`; };
  return html`<${Sheet} title=${T("Server updates")} width=${640} onClose=${closeModal}
      foot=${footRow({ cancelLabel: T("Close"), onCancel: closeModal,
                       disabled: !!busy || !pending.length,
                       onAction: () => run(pending, "*"),
                       // "all" only when it really is more than one; a lone server gets the plain verb.
                       action: busy === "*" ? T("Updating…") : solo ? T("Update") : T("Update all") })}>
    <p class="hint" style="margin:2px 0 14px">${node
      ? Trich("Each update swaps the server's binary and *restarts it*, which briefly drops that server's clients. This one covers {v1} on {v2} — pick a quiet moment, or update them one at a time.", { v1: plural(servers, "server"), v2: Store.nodeName(node) })
      : Trich("Each update swaps the server's binary and *restarts it*, which briefly drops that server's clients. This one covers {v1} across {v2} — pick a quiet moment, or update them one at a time.", { v1: plural(servers, "server"), v2: plural(nodes, "prep|node") })}</p>
    <div class="fvp">${groups.map(g => html`<div class="fvp-node" key=${g.fork + (g.line || "")} style=${"--tfc:" + turnColor(g.fork)}>
      <div class="fvp-head">
        <span class="fvp-dot" style="background:var(--tfc)"></span>
        ${/* author · product, never the raw id: "csqtt" is the INTERNAL key for amurcanov's csqtt server, and
              two of amurcanov's forks can be behind at once — one WDTT, one CSQTT. The id also mislabels
              wdttplus (Ivan4537), xxcipherx (XXcipherX) and qwdtt (SpaceNeuroX). forkPickLabel is the panel's
              one lookup for exactly this; see the note above forkLabel in turn-catalog.js. */""}
        <b class="fvp-nm" style="color:var(--tfc)">${forkPickLabel(g.fork)}${g.line && g.line !== csqttForkLine(g.fork) ? " " + csqttLineTag(g.line) : ""}</b>
        ${g.rows.length === 1
          ? html`<span class="fvp-ver">${T("on")} ${Store.nodeName(g.rows[0].node)}<span class="verarrow">·</span>${pair(g.rows[0].installed, g.rows[0].latest)}</span>`
          : html`<span class="fvp-ver">${g.same ? pair(g.same, g.latest) : g.latest ? html`<span class="verarrow">→</span><span class="mono vernew">${g.latest}</span>` : null}</span>`}
        <span class="grow"></span>
        ${g.rows.length === 1 ? act(g.rows[0], !!solo)
          : forkHoisted || !g.pend.length ? null
            // Names its own scope. The footer one column away says "Update all" and means the whole fleet — two
            // identical labels with different blast radii is exactly the button an operator presses at 2am and
            // regrets. This one counts the nodes it will restart.
            : html`<button class="btn btn-mini" disabled=${!!busy} onClick=${() => run(g.pend, "g:" + g.fork + (g.line || ""))}>${busy === "g:" + g.fork + (g.line || "") ? T("Updating…") : T("Update {v1}", { v1: plural(g.pend.length, "node") })}</button>`}
      </div>
      ${g.line === "mrtt" ? html`<div class="hint" style="margin:2px 0 4px">${T("Update moves every MRTT server on this panel to {v1}; a node held on a version stays on it.", { v1: g.latest })}</div>` : null}
      ${g.rows.length === 1
        ? html`<div class="tus-ids">${(g.rows[0].ids || []).map(id => html`<span class="iftype tus-id" key=${id}>${idLabel(g.rows[0].kind, id)}</span>`)}</div>`
        : html`<div class="tus-nodes">${g.rows.map(r => html`<div class="tus-node" key=${r.node}>
            <span class="tus-nn"><span class="tus-ndot" style=${"background:" + (Store.nodeColor(r.node) || "var(--muted)")}></span>${Store.nodeName(r.node)}</span>
            ${g.same ? null : html`<span class="fvp-ver">${pair(r.installed, r.latest)}</span>`}
            <span class="tus-ids">${(r.ids || []).map(id => html`<span class="iftype tus-id" key=${id}>${idLabel(r.kind, id)}</span>`)}</span>
            <span class="grow"></span>${act(r)}
          </div>`)}</div>`}
    </div>`)}</div>
    ${!rows.length ? html`<div class="hint">${T("Everything is on its newest build.")}</div>` : null}
  <//>`;
}
export function openTurnUpdates(node) { openModal(html`<${TurnUpdateSheet} node=${typeof node === "string" ? node : undefined}/>`); }

export function openServerDefaults(fork) { pushModal(html`<${ServerDefaultsSheet} fork=${fork}/>`); }
export function ServerDefaultsSheet({ fork }) {
  useStore();
  const f = turnForkList().find(x => x.id === fork) || {};
  const schema = f.settings || [];
  const stored = ((Store.panelSettings || {}).turn_server_defaults || {})[fork] || {};
  const keyField = schema.find(d => d.type === "hexkey");
  const baseTyped = () => { const v = {}; schema.forEach(d => { const s = stored[d.key]; v[d.key] = (s === undefined || s === null) ? (d.default === undefined ? "" : d.default) : s; }); return v; };
  const [vals, setVals] = useState(baseTyped);
  const [extra, setExtra] = useState(stored._extra || "");
  const [busy, setBusy] = useState(false); const [flash, setFlash] = useState(null); const [savedOnce, setSavedOnce] = useState(false);
  const [verOpen, setVerOpen] = useState(true);   // open the Version & rollback section by default (both WDTT and turn-proxies)
  const verCommitRef = useRef(null); const [verDirty, setVerDirty] = useState(false);   // version dropdowns → applied on Save
  const setV = (k, v) => setVals(o => ({ ...o, [k]: v }));
  // RAW-IP: only forks that actually carry a second listener have it, so it belongs in THEIR defaults rather
  // than on the Turn screen where it read as a fleet-wide switch. ⚠️ The stored setting IS still one value for
  // every raw-capable fork — the node reads a single wdtt_raw_default when it creates a server — so the copy
  // below says "raw-capable" rather than naming this fork, and changing it here changes it in the other one too.
  const rawCap = !!f.raw;
  // Per fork, stored beside this fork's other server defaults. `wdtt_raw_default` is the fleet-wide key this
  // used to be — still the fallback, so a panel that set it keeps what it chose until this fork is saved once.
  const rawSaved = typeof stored.raw === "boolean" ? stored.raw : ((Store.panelSettings || {}).wdtt_raw_default !== false);
  const [rawDef, setRawDef] = useState(rawSaved);
  const rawDirty = rawCap && rawDef !== rawSaved;
  const defaultsDirty = JSON.stringify({ ...vals, _extra: extra }) !== JSON.stringify({ ...baseTyped(), _extra: (stored._extra || "") });
  const dirty = defaultsDirty || verDirty || rawDirty;
  const save = async () => {
    setBusy(true); setFlash(null);
    if (defaultsDirty || rawDirty) {
      const keyUsed = turnKeyUsed(schema, vals);
      const all = { ...((Store.panelSettings || {}).turn_server_defaults || {}) };
      const clean = {}; schema.forEach(d => { if (d === keyField && !keyUsed) return; const vv = vals[d.key]; if (vv !== undefined && vv !== null && vv !== "") clean[d.key] = vv; });
      if (extra.trim()) clean._extra = extra.trim();
      // ⚠️ `clean` is rebuilt from the catalog schema every save, and RAW is not a catalog flag — set it here
      // or it is dropped the next time anything else in this modal is saved.
      if (rawCap) clean.raw = rawDef;
      all[fork] = clean;
      const r = await api.panelSettings({ turn_server_defaults: all });
      if (!r.ok) { setBusy(false); setFlash(srvText(r) || T("Save failed")); return false; }
    }
    if (verDirty && verCommitRef.current) {   // apply version pins/rollbacks; surface any per-node error instead of a silent success
      const errs = await verCommitRef.current();
      if (errs && errs.length) { setBusy(false); setFlash(errs.join(" · ")); return false; }
    }
    await Store.poll(); closeModal();
    toast(verDirty ? T("Version change requested — applies on each node's next sync.") : T("Server defaults saved — used when creating new {v1} proxies.", { v1: f.label || fork }), "ok");
    return true;
  };
  return html`<${Sheet} title=${html`${T("Server defaults")} <span class="faint" style="text-transform:none;letter-spacing:0">— ${forkPickLabel(fork)}</span>`} width=${680} noGuard=${true} onClose=${closeModal} onBack=${closeModal}
      foot=${footRow({ left: flash ? html`<span class="vk-status ok savedmsg"><${Ic} i="check"/> ${flash}</span>` : null, cancelLabel: (savedOnce && !dirty) ? T("Close") : T("Cancel"), onCancel: closeModal, disabled: busy || !dirty, onAction: save, action: busy ? T("Saving…") : T("Save") })}>
    <p class="hint" style="margin:2px 0 14px">${isSelfContainedKind(f.kind)
      ? Trich("Extra command-line flags that *pre-fill* a new {v1} server. It's self-contained — its real config lives per interface — so there's little to default here beyond advanced flags.", { v1: f.label || fork })
      : Trich("The ExecStart flags that *pre-fill* a new {v1} proxy. Nothing here changes proxies you've already deployed.", { v1: f.label || fork })}</p>
    <${TurnServerFields} schema=${schema} vals=${vals} setV=${setV} extra=${extra} setExtra=${setExtra} listen="server_ip:port" connect="interface_ip:port" template=${true} wdtt=${isSelfContainedKind(f.kind)}/>
    ${rawCap ? html`<${Fragment}>
      <div class="seclabel" style="margin-top:18px">${T("RAW-IP mode")}</div>
      <p class="hint" style="margin:0 0 10px">${Trich("A second, WireGuard-free listener that is roughly *6x* faster through the same VK relay. The server keeps its normal WireGuard listener either way, so each user picks per device — but RAW has *no forward secrecy and no replay protection*. This only sets what a NEWLY created server starts with; every server can be switched afterwards.")}</p>
      <div class="cl-row" style="margin-bottom:4px"><span class="cl-name">${T("Enable RAW on new servers")}</span><span class="grow"></span>
        <label class="swt" title=${rawDef ? T("New servers start with RAW on") : T("New servers start with RAW off")}><input type="checkbox" checked=${rawDef} onChange=${e => setRawDef(e.target.checked)}/><span class="track"></span><span class="knob"></span></label></div>
    <//>` : null}
    <${Disclosure} title=${T("Version & rollback")} sumCls="route" open=${verOpen} onToggle=${() => setVerOpen(o => !o)}>
      <p class="hint" style="margin:0 0 10px">${(f.kind === "csqtt" || f.kind === "wdtt" ? Trich("{fork} servers share one binary per node, so the version is per node — every {fork} instance on a node moves together. Choosing a version *holds* it there: updates skip it. *Use latest* follows the panel's own build: it moves when the panel updates.", { fork: f.kind === "csqtt" ? (f.product || fork) : (f.label || fork) })   // WDTT / csqtt are not on the turn schedule (card 16b, review F6)
        : Trich("{fork} servers share one binary per node, so the version is per node — every {fork} instance on a node moves together. Choosing a version *holds* it there: updates skip it. *Use latest* takes each new release when you update — from the update badge at the top, or on the schedule in Settings → Turn proxies when it is on.", { fork: f.kind === "csqtt" ? (f.product || fork) : (f.label || fork) }))}</p>
      <${ForkVersionPanel} f=${f} commitRef=${verCommitRef} onDirty=${setVerDirty}/>
    <//>
  <//>`;
}
// What a queued turn-proxy request reads as while the node works on it. Built on first use, not at module
// load, so the words come from the loaded catalog (same rule as ui.js's label tables).
let _turnPend = null;
export function turnPendLabel(act) {
  if (!_turnPend) _turnPend = { install: T("ifop|installing"), manage: T("ifop|applying"), rotate: T("ifop|rotating"), delete: T("ifop|deleting"),
    onboard: T("ifop|adopting"), restart: T("ifop|restarting"), reinstall: T("ifop|installing"), start: T("ifop|starting"), stop: T("ifop|stopping") };
  return _turnPend[act] || "";
}
// turn-proxy restart completion flash: when a queued 'restart' clears, show a green "restarted" tag 5s
const _turnRestartPend = {};   // "node|service" currently mid-restart (last poll)
export const turnRestarted = {};      // "node|service" -> expiry ts for the green flash
export const turnUpdating = {};        // "node|service" -> expiry ts; set on an "Update" click so the pending tag reads "updating" (not "installing")
export const turnUpdateTarget = {};    // forkId -> {ver, until}: the version a fleet-wide Update is driving to, so the version bubble can flag converged nodes "updated" (independent of the transient turnCheck state)
export const turnReady = {};          // "node|service" -> expiry ts for the blue "ready" flash (5s after it settles → then no tag)
export const turnUpdatedFlash = {};   // "node|service" -> expiry ts: settle that FOLLOWED an Update click → green "updated" (not "ready")
export const turnWasUpd = {};         // "node|service" -> was this card update-in-flight last render (→ flash "updated" when it settles)
export const turnWasBusy = {};        // "node|service" -> was it pending/installing/op last render (settle → ready)
export const turnWasInstalling = {};  // "node|service" -> was it INSTALLING last render (install end → "ready" optimistically, never bounce to pending)
export function trackTurnRestarts() {
  const seen = {};
  for (const n of (Store.nodes || [])) {
    for (const [svc, act] of Object.entries(n.turn_pending || {})) if (act === "restart") seen[n.id + "|" + svc] = true;
  }
  for (const k of Object.keys(_turnRestartPend)) if (!seen[k]) {   // was restarting, now cleared → done
    turnRestarted[k] = Date.now() + 5000; delete _turnRestartPend[k];
    setTimeout(() => Store.apply(), 0);      // re-render NOW so the "restarted" flash shows on the current screen
    setTimeout(() => Store.apply(), 5100);   // and again to clear it when the 5s window ends
  }
  for (const k of Object.keys(seen)) _turnRestartPend[k] = true;
}

export async function cancelTurn(node, body) {
  const r = await api.turnCancel({ node, ...body });
  if (!r.ok) return toast(srvText(r) || T("Failed to cancel."), "err");
  await Store.poll(); toast(T("Pending turn-proxy request cancelled."), "ok");
}
export async function restartTurn(node, service) {
  const r = await api.turnRestart({ node, service });
  if (!r.ok) return toast(srvText(r) || T("Failed to restart."), "err");
  await Store.poll(); toast(T("Restart requested — applies on the node's next sync."), "ok");
}
export async function stopTurn(node, service) {
  const r = await api.turnStop({ node, service });
  if (!r.ok) return toast(srvText(r) || T("Failed to stop."), "err");
  await Store.poll(); toast(T("Stop requested — applies on the node's next sync."), "ok");
}
export async function startTurn(node, service) {
  const r = await api.turnStart({ node, service });
  if (!r.ok) return toast(srvText(r) || T("Failed to start."), "err");
  await Store.poll(); toast(T("Start requested — applies on the node's next sync."), "ok");
}
export function openSetupTurn(node, forwardIface) { openModal(html`<${SetupTurnSheet} node=${node} forwardIface=${forwardIface}/>`); }
export function SetupTurnSheet({ node, forwardIface }) {
  const FORKS = enabledTurnForks().filter(f => !isSelfContainedKind(f.kind));   // forks that FRONT an interface; WDTT + csqtt are self-contained (created as their own interface), never added to one
  const [mode, setMode] = useState("new");   // new (install) | existing (adopt)
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const snap = Store.stats[node] || {};
  const isBridge = nrec.kind === "docker" && (nrec.net_mode || "host") === "bridge";
  const allIfaces = Object.entries(snap.interfaces || {})
    .map(([n, b]) => ({ name: n, port: String((b.meta || {}).listen_port || ""), sys: !!(b.meta || {}).system || n.startsWith("swg_") || isSelfContainedName(n), awg: !!Object.keys((b.meta || {}).awg_params || {}).length,
                        awg3: awgGen(node, n) === "3.1" }))   // the version the panel's record gives it — what its clients are handed
    .filter(i => i.port && !i.sys);   // turn proxies forward to USER interfaces only — never the system/mesh link (swg_*)
  // launched from an interface's page → pre-select it as the forwards-to (and, if it's AmneziaWG, start on a fork that can front it)
  const fwdPre = forwardIface ? allIfaces.find(i => i.name === forwardIface) : null;
  const [fork, setFork] = useState(((fwdPre && fwdPre.awg ? FORKS.find(x => forkSupportsAwg(x.id) && (!fwdPre.awg3 || forkSupportsAwg3(x.id))) : null) || FORKS[0] || turnForkList()[0]).id);
  const epIp = (() => {   // the node's PUBLIC endpoint (what clients dial); on bridge the proxy rebinds it to 0.0.0.0
    for (const b of Object.values(snap.interfaces || {})) {
      const ep = (b.meta || {}).endpoint || "";
      if (ep) return ep.includes(":") ? ep.slice(0, ep.lastIndexOf(":")) : ep;
    }
    return "";
  })();
  // include the public endpoint so bridge nodes (whose reported ips are container-private + filtered) still offer it
  const ips = ipChoices(nrec, epIp);
  // a WireGuard-only fork can't front an AmneziaWG interface → hide awg interfaces from its picker; a fork whose app carries
  // AmneziaWG 2.0 only (WINGS-N) can't front a 3.1 one → hide those (the panel refuses it, docs/AWG3-PLAN.md D-apps)
  const fits = (id, i) => (forkSupportsAwg(id) || !i.awg) && (forkSupportsAwg3(id) || !i.awg3);
  const ifaces = allIfaces.filter(i => fits(fork, i));
  const hideAwg = !forkSupportsAwg(fork) && allIfaces.some(i => i.awg);
  const hideAwg3 = forkSupportsAwg(fork) && !forkSupportsAwg3(fork) && allIfaces.some(i => i.awg3);
  const lInit = turnHostInit(node, listenHostInit(epIp, ips, (nrec || {}).ips, isBridge));   // nobody has chosen a host yet
  const [lsel, setLsel] = useState(lInit);
  const [lcustom, setLcustom] = useState(lInit === "__custom__" ? epIp : "");
  const [lport, setLport] = useState(String(suggestPort(node, "turn")));
  const tsperr = portErrMsg(node, lport, []);   // live listen-port collision check (new proxy → no own port)
  const [fwd, setFwd] = useState(fwdPre ? fwdPre.name : (ifaces[0] ? ifaces[0].name : "__custom__"));
  const [custom, setCustom] = useState("127.0.0.1:51820");
  const [title, setTitle] = useState("");
  const [wrapKey] = useState(randWrapKey);            // one fresh key, reused so a fork switch is deterministic
  // default params = the fork's typed schema serialised with the fixed key (byte-identical to the old wrap+keyflag
  // default, but now stable across renders so the pickFork "untouched default" check still fires).
  const dflParams = fk => { const sch = forkSettings(fk.id); const sd = ((Store.panelSettings || {}).turn_server_defaults || {})[fk.id] || {};   // schema defaults (+ a fresh key), the fork's saved obfuscation DEFAULTS on top, then its free-entry extra flags appended
    const base = serializeTurnSettings(sch, { ...defaultSettingValues(sch, { key: wrapKey }), ...sd });   // sd._extra isn't a schema key → serialize ignores it
    return base + (sd._extra ? (base ? " " : "") + sd._extra : ""); };
  const [params, setParams] = useState(dflParams(FORKS[0] || turnForkList()[0]));
  const [openSec, setOpenSec] = useState(null);   // the strip's open section — null | "server"
  const [path, setPath] = useState("");
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);
  const fail = t => { setBusy(false); setMsg({ k: "err", t }); };
  const isCustom = fwd === "__custom__";
  const f = turnForkList().find(x => x.id === fork) || FORKS[0] || turnForkList()[0];
  const isAuto = lsel === HOST_AUTO;
  const lhost = turnHostVal(node, lsel, lcustom);
  const [pin, setPin] = useState("");   // Listen on ("" = Auto)
  const lst = useListenState(node, lhost, "", "", pin);   // a new listener: predicted (useListenState checks the node's reported addresses)
  // WDTT (kind:"wdtt") owns its OWN built-in userspace-WG interface, so there's no Forwards-to. The internals
  // (iface / subnet / internal WG port) are auto-assigned to avoid collisions with this node's existing wdtt
  // instances + interfaces, and stay advanced-editable. Listen IP/port above are the PUBLIC DTLS endpoint.
  // WDTT (kind:"wdtt") is a SELF-CONTAINED server — it owns its built-in userspace-WG interface, so its Setup body
  // (interface/subnet/ports) + submit are entirely different from a -connect fork. Rather than branch turn-shaped
  // code, its fields live in <WdttInstanceBody/> (dispatched in the body below); it registers its save() in
  // wdttSaveRef, which this sheet's shared save() delegates to. Keeps this component turn-only.
  const isWdtt = f.kind === "wdtt";
  const isCsqtt = f.kind === "csqtt";
  const isSelfContained = isWdtt || isCsqtt;   // both create their own interface (no Forwards-to picker)
  const wdttSaveRef = useRef(null);
  const csqttSaveRef = useRef(null);
  const pickFork = id => {   // re-default params for the new fork only if the field is still an untouched default
    const cf = turnForkList().find(x => x.id === fork) || turnForkList()[0];
    const nf = turnForkList().find(x => x.id === id) || turnForkList()[0];
    if (params === dflParams(cf)) setParams(dflParams(nf));
    // switching to a fork that cannot front the selected interface (WG-only onto AmneziaWG, a 2.0-only app onto 3.1) → move to
    // the first interface it can front (or custom)
    if (fwd !== "__custom__" && !allIfaces.some(i => i.name === fwd && fits(id, i))) {
      const first = allIfaces.find(i => fits(id, i)); setFwd(first ? first.name : "__custom__");
    }
    setFork(id);
  };
  const randKey = () => copy(randWrapKey(), T("Random 64-hex key copied — paste it into the parameters"));
  const save = async () => {
    if (mode === "existing") {
      const p = path.trim();
      if (!p.startsWith("/") || !p.endsWith(".service")) return fail(T("Enter the absolute path to the .service unit."));
      setBusy(true); setMsg({ k: "work", t: T("requesting…") });
      const r = await api.turnOnboard({ node, path: p });
      if (!r.ok) return fail(srvText(r) || T("Request failed."));
      closeModal(); await Store.poll();
      return toast(T("Turn-proxy adopt requested — the node reads it on its next sync."), "ok");
    }
    if (!lhost) return fail(isAuto ? T("This node has no address yet — enter a host.") : T("Listen IP is required."));
    if (!/^\d+$/.test(lport.trim())) return fail(T("Listen port must be a number."));
    if (isCsqtt) return csqttSaveRef.current ? csqttSaveRef.current(lhost, lport.trim(), pin, isAuto) : fail(T("csqtt fields aren't ready yet."));
    if (isWdtt) return wdttSaveRef.current ? wdttSaveRef.current(lhost, lport.trim(), pin, isAuto) : fail(T("WDTT fields aren't ready yet."));
    let connect;
    if (isCustom) { connect = custom.trim(); if (!/:\d+$/.test(connect)) return fail(T("Forwards-to must be host:port.")); }
    else { connect = "127.0.0.1:" + ifaces.find(i => i.name === fwd).port; }
    // OPTIMISTIC: seed the card and close NOW — the install takes as long as it takes on the node (binary
    // download), and its progress belongs on the card, not behind a blocked modal. The service id is predictable
    // (vk-turn-proxy-<fork>-<port>); if the panel returns a different one we re-key the placeholder, and if the
    // request is rejected we drop it again and say so.
    const svc = "vk-turn-proxy-" + f.id + "-" + lport.trim();
    const _tkey = node + "|" + svc;
    Store.turnNew[_tkey] = { listen: lhost + ":" + lport.trim(), connect, title: title.trim(), at: Date.now() };
    closeModal(); Store.apply();
    const r = await api.turnInstall({ node, fork: f.id, owner: f.owner, wrap_flags: f.wrap,
      listen: lhost + ":" + lport.trim(), host_auto: isAuto, connect, title: title.trim(), params: params.trim(), ...(pin ? { bind_ip: pin } : {}) });
    if (!r || !r.ok) { delete Store.turnNew[_tkey]; Store.apply(); return toast(srvText(r) || T("Turn-proxy install failed."), "err"); }
    const _real = (r.data && r.data.service) || svc;
    if (_real !== svc) { Store.turnNew[node + "|" + _real] = Store.turnNew[_tkey]; delete Store.turnNew[_tkey]; }
    await Store.poll();
    toast(T("Turn-proxy install requested — the node downloads + starts it on its next sync."), "ok");
  };
  return html`<${Sheet} title=${mode === "new" ? turnSheetTitle(f.label, title) : T("Adopt turn-proxy")} width=${880}
    foot=${footRow({ onCancel: closeModal, disabled: busy || !!tsperr || (mode === "new" && !FORKS.length), title: tsperr || "", onAction: save, action: mode === "existing" ? T("Adopt") : (isSelfContained ? T("Create") : T("Install")) })}>
    <div class="field"><label>${T("Source")}</label>
      <div class="chiprow proto3">
        <button class=${"chip c-awg" + (mode === "new" ? " on" : "")} onClick=${() => setMode("new")}>${T("Install a fork")}</button>
        <button class=${"chip c-ex" + (mode === "existing" ? " on" : "")} onClick=${() => setMode("existing")}>${T("Adopt existing service")}</button>
      </div></div>
    ${mode === "existing" ? html`<${Fragment}>
      <div class="iface-intro big">
        <div>${T("Adopt a turn-proxy already running as a systemd service on this node.")}</div>
        <div>${T("The node reads the unit's ExecStart (listen, forwards-to, wrap key) on its next sync and it shows up here.")}</div>
      </div>
      <div class="field"><label>${T("Service unit path")}</label><input autofocus value=${path} onInput=${e => setPath(e.target.value)} placeholder="/etc/systemd/system/vk-turn-proxy-...service" autocomplete="off"/></div>
    <//>` : html`<${Fragment}>
      <div class="row2">
        <div class="field"><label>${T("col|Title")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input value=${title} onInput=${e => setTitle(e.target.value)} placeholder=${f.label} autocomplete="off"/></div>
        <div class="field"><label>${T("Fork")}</label>
          <${Dropdown} className="selwrap" value=${fork} disabled=${!FORKS.length} onChange=${v => pickFork(v)}
            ariaLabel=${T("Server fork")}
            options=${FORKS.map(x => ({ value: x.id, label: x.label + ((x.wrap || x.keyflag) ? "" : " · " + T("no obfuscation")) }))}/>
          <div class="hint">${FORKS.length ? f.owner : T("No forks enabled — turn them on in Panel settings → Turn proxies.")}</div></div>
      </div>
      <div class="row2">
        <div class="field"><label>${T("Endpoint host / IP")}</label>
          <${IpPicker} auto=${turnAutoLabel()} ips=${ips} sel=${lsel} setSel=${setLsel} custom=${lcustom} setCustom=${setLcustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/>
          <${ListenHint} st=${lst} auto=${isAuto && { host: lhost }} fallback=${turnDialFallback(node, isSelfContained ? undefined : (isCustom ? fwdByPort(allIfaces, custom) : fwd))}/></div>
        <div class="field"><label>${T("Listen port")}</label><input class=${tsperr ? "bad" : ""} value=${lport} onInput=${e => setLport(e.target.value)} placeholder="56000"/>${tsperr ? html`<div class="hint err">${tsperr}</div>` : null}</div>
      </div>
      <${ListenOnField} node=${node} value=${pin} onChange=${setPin}/>
      <${ListenNotice} st=${lst} auto=${isAuto && node}/>
      ${isCsqtt ? html`<${CsqttInstanceBody} node=${node} snap=${snap} saveRef=${csqttSaveRef} setBusy=${setBusy} setMsg=${setMsg} fail=${fail}/>`
       : isWdtt ? html`<${WdttInstanceBody} node=${node} snap=${snap} saveRef=${wdttSaveRef} setBusy=${setBusy} setMsg=${setMsg} fail=${fail}/>` : html`<${Fragment}>
      <div class="field"><label>${T("Forwards to")}</label>
        <${Dropdown} className="selwrap" value=${fwd} onChange=${v => setFwd(v)} ariaLabel=${T("Forward to")}
          options=${[...ifaces.map(i => ({ value: i.name, label: i.name + " · 127.0.0.1:" + i.port })),
                     { value: "__custom__", label: T("Custom IP:Port…") }]}/>
        ${hideAwg ? html`<div class="hint">${T("{v1} is WireGuard-only — AmneziaWG interfaces are hidden.", { v1: forkLabel(fork) })}</div>` : null}
        ${hideAwg3 ? html`<div class="hint">${T("{v1} serves an app that carries AmneziaWG 2.0 only — AmneziaWG 3.1 interfaces are hidden.", { v1: forkLabel(fork) })}</div>` : null}
      </div>
      ${isCustom ? html`<div class="field"><input value=${custom} onInput=${e => setCustom(e.target.value)} placeholder="127.0.0.1:51820" autocomplete="off"/></div>` : null}
      <${Disclosure} title=${T("Server parameters")} summary=${forkSettings(fork).length ? null : html`<span class="faint">${T("val|none")}</span>`} open=${openSec === "server"} onToggle=${() => setOpenSec(s => s === "server" ? null : "server")}>
        <${TurnParamsEditor} fork=${fork} node=${node} value=${params} onChange=${setParams} listen=${(lhost || "server_ip") + ":" + (lport || "port")} connect=${isCustom ? (custom || "interface_ip:port") : ("127.0.0.1:" + (((ifaces.find(i => i.name === fwd)) || {}).port || "port"))}/>
      <//>
    <//>`}
    <//>`}
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

// WDTT (self-contained server) Setup body — the built-in interface/subnet/ports a -connect fork has no concept of.
// Kept OUT of SetupTurnSheet so that sheet stays turn-shaped; it registers its save() in saveRef, which the sheet's
// shared footer triggers. Auto-assigns a free iface + /24 subnet + internal WG port for this node, scanning its
// interfaces, turn-proxies and existing WDTT instances so nothing collides.
export function WdttInstanceBody({ node, snap, saveRef, setBusy, setMsg, fail }) {
  const used = (() => {
    const ifaces = new Set(), subs = new Set(), ports = new Set();
    Object.entries(snap.interfaces || {}).forEach(([n, b]) => {
      if (isWdttName(n)) ifaces.add(n);
      const p = parseInt((b.meta || {}).listen_port, 10); if (p) ports.add(p);
    });
    (snap.turn_proxies || []).forEach(tp => { const p = parseInt(String(tp.listen || "").split(":").pop(), 10); if (p) ports.add(p); });
    (snap.wdtt || []).forEach(w => { if (!w) return;
      if (w.iface) ifaces.add(w.iface);
      if (w.wg_addr) subs.add(String(w.wg_addr).split("/")[0].split(".").slice(0, 3).join("."));
      const wp = parseInt(w.wg_port, 10); if (wp) ports.add(wp);
      const lp = parseInt(String(w.listen || "").split(":").pop(), 10); if (lp) ports.add(lp);
    });
    return { ifaces, subs, ports };
  })();
  const nextIface = (() => { for (let i = 0; i < 100; i++) if (!used.ifaces.has("wdtt" + i)) return "wdtt" + i; return "wdtt0"; })();
  const nextSubnet = (() => { for (let i = 66; i < 230; i++) { const b = "10.66." + i; if (!used.subs.has(b)) return b + ".1/24"; } return "10.66.66.1/24"; })();
  const nextWgPort = (() => { for (let p = 56001; p < 56999; p++) if (!used.ports.has(p)) return String(p); return "56001"; })();
  const [iface, setIface] = useState(nextIface);
  const [subnet, setSubnet] = useState(nextSubnet);
  const [wgPort, setWgPort] = useState(nextWgPort);
  const [adv, setAdv] = useState(false);
  const wgperr = portErrMsg(node, wgPort, []);   // live internal-WG-port collision check (new interface → no own port)
  saveRef.current = async (lhost, lport, pin, auto) => {
    const _ne = turnIfaceNameError(node, iface, "wdtt"); if (_ne) return fail(_ne);
    if (!/^\d{1,3}(\.\d{1,3}){3}\/\d{1,2}$/.test(subnet.trim())) return fail(T("Subnet must be an IPv4 CIDR (e.g. 10.66.66.1/24)."));
    if (!/^\d+$/.test(String(wgPort).trim())) return fail(T("Internal WG port must be a number."));
    if (wgperr) return fail(wgperr);   // caught in the browser (never a node-side "FAILED TO APPLY")
    if (lport && String(lport).trim() === String(wgPort).trim()) return fail(T("The DTLS listen port and internal WG port must differ."));
    setBusy(true); setMsg({ k: "work", t: T("creating WDTT server… (the node installs it on its next sync)") });
    const r = await api.wdttSet({ node, iface: iface.trim(), wg_addr: subnet.trim(),
      listen: lhost + ":" + lport, host_auto: !!auto, wg_port: parseInt(String(wgPort).trim(), 10), max_passwords: 200, stopped: false, ...(pin ? { bind_ip: pin } : {}) });
    if (!r.ok) return fail(srvText(r) || T("Request failed."));
    closeModal(); Store.apply(); await Store.poll();
    toast(T("WDTT server requested — the node installs it on its next sync. Add its devices on the Devices tab."), "ok");
  };
  return html`<${Fragment}>
    <div class="field"><label>${T("Serves")}</label>
      <div class="selwrap" style="display:flex;align-items:center;justify-content:space-between;opacity:.9">
        <span>${T("Built-in userspace WireGuard")}</span>
        <span class="mono faint">${iface} · ${subnet}</span>
      </div>
      <div class="hint">${T("WDTT owns its own WireGuard interface — devices attach to it directly (no forwards-to). WDTT mints each device's key + IP on connect; you add + manage its devices on the Devices tab.")}</div>
    </div>
    <${Disclosure} title=${T("Advanced — built-in interface")} open=${adv} onToggle=${() => setAdv(a => !a)}>
      <div class="row2">
        <div class="field"><label>${T("col|Interface")}</label><input value=${iface} onInput=${e => setIface(e.target.value)} placeholder="wdtt1" autocomplete="off"/></div>
        <div class="field"><label>${T("Internal WG port")}</label><input class=${wgperr ? "bad" : ""} value=${wgPort} onInput=${e => setWgPort(e.target.value)} placeholder="56001" autocomplete="off"/>${wgperr ? html`<div class="hint err">${wgperr}</div>` : null}</div>
      </div>
      <div class="field"><label>${T("Internal subnet")}</label><input value=${subnet} onInput=${e => setSubnet(e.target.value)} placeholder="10.66.66.1/24" autocomplete="off"/>
        <div class="hint">${T("Auto-assigned to avoid collisions with this node's other WDTT servers, interfaces, and ports.")}</div></div>
    <//>
  <//>`;
}

// ── WDTT is a self-contained, key-owning member of the TURN-PROXY fork family: its server card renders inside
//    TurnProxiesBlock (folded there), its interface shows in the interfaces section, and its clients reuse the
//    turn app flow. WDTT-specific bits (keyless peers, built-in interface, vault restore) are kind-dispatched. ──
export const WDTT_COLOR = "#A78BFA";
export function WdttCard({ node, w, reorder }) {
  const active = w.active === "active";
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  // This card had NO node-state handling: while the node was converting (or offline, or re-installing) every
  // other card on the page dimmed and said so, and the WDTT ones sat there bright and clickable, offering to
  // open a manage sheet whose actions are all disabled. Mirror TurnCard exactly.
  const work = workTag(nrec);
  const nblocked = nodeStale(node) || inProc(nrec.proc_status);
  const restoring = (nrec.wdtt_restoring || []).includes(w.iface);
  const awaiting = !!w.await_restore;
  const rid = "wdtt:" + w.iface;   // reorder id, namespaced so it never clashes with a turn service
  const it = reorder ? reorder.item(rid) : null;
  const wstopped = !!((nrec.wdtt_cfg || {})[w.iface] || {}).stopped;   // operator-stopped (desired state), not a startup stage
  const _wop = Store.ifaceOp[node + "|" + w.iface];   // optimistic save lifecycle (applying/applied/failed), like every card
  const _wopTag = opTag(node + "|" + w.iface);
  const deleting = !!Store.ifaceGone[node + "|" + w.iface];   // the SAME server is shown twice (interface card + here) — both must say it is going
  const adopting = (nrec.wdtt_adopting || []).includes(w.iface);   // take-over in flight — same reason as the interface card
  const sw = wdttSwitchState(node, w.iface);   // a fork switch the node has not made yet, or put back (item 23)
  const dl = wstopped ? undefined : fetchOf(nrec, w.iface);
  const tag = deleting ? html`<${StatusTag} cls="tg-del" icon="clock" label="deleting" title=${T("The node tears it down on its next sync")}/>`
    : adopting ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("The node applies the take-over on its next sync")}/>`
    : work ? work
    : _wopTag ? _wopTag
    : restoring ? html`<${StatusTag} cls="tg tg-pending" icon="clock" label="restoring…" title=${T("Restoring the vaulted server identity")}/>`
    : awaiting ? html`<${StatusTag} cls="tg-busy del" icon="shield" label=${T("Restore")} title=${T("A vaulted identity exists — restore it to bring this server back with its original key")}/>`
    : sw.failed ? html`<${StatusTag} cls="tg tg-warn" icon="warn" label=${T("tag|switch failed")} title=${T("Switch to {v1} failed", { v1: forkLabel(sw.want) })} msg=${sw.failed.why || ""}/>`
    : sw.blocked ? html`<${StatusTag} cls="tg tg-warn" icon="warn" label=${T("tag|update node")} title=${T("This node can't run {v1} — update the node", { v1: forkLabel(sw.want) })}/>`
    : dl !== undefined ? html`<${FetchTag} f=${dl} fresh=${!active} own=${startErr(nrec, w.iface)}/>`
    : sw.switching ? html`<${StatusTag} cls="tg tg-pending" icon="clock" label=${T("tag|switching")} title=${T("Moving to {v1} on the node's next sync", { v1: forkLabel(sw.want) })}/>`
    : active ? null   // healthy → no persistent tag (matches normal turn/interface cards; reuse the standard status vocabulary)
    // STOPPED BY THE OPERATOR is not a stage of starting. Without this branch the card fell through to
    // "starting" and sat there for good — beside its own Start button, which only appears when it is stopped.
    // The turn-proxy card and the interface page both already say "stopped"; this is the same vocabulary.
    : wstopped ? html`<span class="tg-off" title=${T("Stopped from the panel — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>`
    : html`<${StatusTag} cls="tg tg-pending" icon="clock" label="starting" title=${T("Installing / starting on the node")}/>`;
  const _wopBusy = _wop && _wop.phase === "busy";   // mid-save → don't let the card re-open the edit modal
  // awaiting restore → the SAME treatment as the interface card for the same server: dimmed with the danger
  // border (.ifcard.down), not a quiet amber pill on a full-brightness card. One server in one state should not
  // look like two different severities depending on which section you happen to be reading.
  // Same reason this covers `starting` (and converting/restoring): the SAME server shows as a dimmed interface
  // card above and, until this, a full-brightness proxy card below — the two sections disagreed about whether
  // anything was happening. This is the interface card's `idim`, term for term.
  const wdim = deleting || adopting || awaiting || restoring || (!active && !nrec.work) || _wopBusy;
  const roWhy = foRoWhy(node);   // a failover node's copy: its page shows it, its primary edits it (§12.5)
  const wCanOpen = !_wopBusy && !nblocked && !deleting && !adopting;   // don't open a sheet whose every action is disabled (on B it opens read-only)
  return html`<div class=${"ifcard tp" + (wCanOpen ? " clickable" : "") + (wdim ? " down" : "") + (nblocked || work || roWhy ? " locked" : "") + (it ? it.cls : "")} title=${roWhy || null} data-rid=${it ? it.rid : null} onClick=${() => { if (!wCanOpen) return; openModal(html`<${WdttManageSheet} node=${node} w=${w}/>`); }}>
    <div class="ifcard-top">${reorder ? html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.stopPropagation()} ...${reorder.grip(rid)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>` : null}
      <span class="iftype wdtt">WDTT</span>
      <span class="ifname">${shownTitle("w|" + node + "|" + w.iface, (((nrec.wdtt_cfg || {})[w.iface] || {}).title || "").trim()) || w.iface}</span><span class="grow"></span>
      ${(() => { const conn = wdttConnRows(node, w.iface); if (!conn.length) return null;
        const s = selfStreams("wdtt", node, w, conn);   // live streams, from this server's own report (card 7)
        return html`<${OnlPop} peer title=${T("Connected to this WDTT server")} cls="ifc-conn" rows=${s ? s.rows : conn} count=${conn.length} st=${s ? s.st : undefined} trigger=${c => html`<b class="oncount on">${c}</b>`}/>`; })()}
      ${tag}
    </div>
    <div class="ifcard-rows">
      <div class="ifrow"><span class="l">${T("WDTT fork")}</span><span class="r">${forkLabel(forkBadge("wdtt", node, w.iface).fork)}</span></div>
      ${/* One address, one row: the RAW listener shares the host and differs only in port, so it reads as
            "…:56012 (56032)" with the raw port in the RAW colour — a second full row said the same thing twice. */ null}
      <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${w.listen || "—"}${w.raw_port
        ? html` <b class="rawport" title=${T("RAW-IP port — no WireGuard, no forward secrecy")}>(${w.raw_port})</b>` : null}</span></div>
      <div class="ifrow"><span class="l">${T("Forwards to")}</span><span class="r"><a class="tg tg-wdtt" href=${"#/node/" + encodeURIComponent(node) + "/" + encodeURIComponent(w.iface)} onClick=${e => e.stopPropagation()}>${w.iface}</a></span></div>
    </div></div>`;
}
// The turn-half management surface, reached from the WDTT turn-proxy card (the interface card goes to the
// full interface detail instead). TODO Phase 2 (fork dimension): reshape this into the real turn modal —
// fork switch + client-apps picker + server params — and let the interface detail own lifecycle/peers, so
// the two views stop overlapping (see docs/WDTT-FORK-FAMILY-PLAN.md §"UI corrections").
// CLIENT DNS for a WDTT / csqtt server (docs/DNS-SETTINGS-PLAN.md §3). The server hands it to every client when it
// connects; it never resolves with it. 1–2 IPv4 — Android's VPN API takes addresses only, and csqtt / wdttplus refuse
// a third. Empty = the fork's own default, read from the catalog (`client_dns`), so the operator sees what clients get.
const _dnsParts = v => String(v || "").split(/[\s,]+/).map(x => x.trim()).filter(Boolean);
// Twin of swg-panel-server `turn_dns_usable`: canonical IPv4, not 0/8, loopback, link-local, multicast or reserved.
const _dnsUsable = x => /^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$/.test(x)
  && !/^(0|127)\./.test(x) && !/^169\.254\./.test(x) && +x.split(".")[0] < 224;
function turnDnsErr(v) {
  const p = [...new Set(_dnsParts(v))];
  if (p.length > 2) return T("Client DNS takes at most two addresses.");
  const bad = p.find(x => !_dnsUsable(x));
  return bad ? T("Client DNS must be IPv4 addresses — {v1} is not one a phone can use.", { v1: bad }) : "";
}
// The value as the server compares it: split, de-duplicated, joined — so retyping the same address twice is no change.
const _dnsNorm = v => [...new Set(_dnsParts(Array.isArray(v) ? v.join(",") : v))].join(",");
const turnDnsDefault = fork => ((turnForkList().find(x => x.id === fork) || {}).client_dns || "").split(",").join(", ");
// What clients get when the panel sets no DNS: the value the server had before the panel first set one (`dns_orig`,
// kept by the panel), else what a server that remembers its own reports holding now (`dns_server`: csqtt, wdttplus),
// else the fork's catalog default. `own` = it came from the server, not from the catalog.
function turnDnsBaseline(cfg, fork, rep) {
  if ((cfg.dns_orig || []).length) return { v: cfg.dns_orig.join(", "), own: true };
  if (!(cfg.dns || []).length && rep && rep.dns_server) return { v: String(rep.dns_server).split(",").join(", "), own: true };
  return { v: turnDnsDefault(fork), own: false };
}
function useTurnDns(cfg, fork, rep) {
  // A stored value EQUAL to the baseline reads as empty: that is what clearing stores (wdttplus and csqtt keep their
  // last value when no flag comes, so the panel sends it explicitly), and it is what clients get.
  const base = turnDnsBaseline(cfg, fork, rep);
  const stored = (cfg.dns || []).join(", ");
  const cur = _dnsNorm(stored) === _dnsNorm(base.v) ? "" : stored;
  const [val, set] = useState(cur);
  const dirty = _dnsNorm(val) !== _dnsNorm(cur);
  return { val, set, dirty, cur: stored, base, err: dirty ? turnDnsErr(val) : "", body: dirty ? { dns: [...new Set(_dnsParts(val))] } : {} };
}
const advSum = eg => "DNS" + (natPinApplies(eg) ? " · NAT" : "");   // i18n-keys: acronyms, as the wg/awg Edit sheet's Advanced summary spells them
function TurnDnsField({ node, fork, rep, dns, params }) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const dflt = dns.base.v;
  // A node too old to know the field doesn't echo `dns` in its report; a fork build that can't take it says so.
  const oldNode = !!rep && ("active" in rep) && !("dns" in rep);   // a real report (every one carries `active`) without dns
  const unsupported = !!(rep && rep.dns_unsupported);
  // The operator's own `-dns` / `--dns` in Extra flags comes LAST on the command line (csqtt: an argument beats
  // CSQTT_DNS), so it wins — say so rather than show a field that does nothing.
  const inParams = /(^|\s)--?dns(\s|=|$)/.test(params || "");
  // The node echoes the value it holds. Until it matches the record, the saved value is not on the server yet
  // (next sync, or a value the node could not use) — say so rather than show it as live.
  const pending = !oldNode && !!rep && ("dns" in rep) && _dnsNorm(rep.dns) !== _dnsNorm(dns.cur);
  const hint = unsupported ? T("This fork's build can't set client DNS yet — its clients get {v1}.", { v1: dflt || "1.1.1.1" })
    : inParams ? T("Extra flags set their own DNS, and that one wins over this field.")
    : oldNode ? T("Saved now, applied once this node updates.")
    : pending ? T("Saved — not on the server yet. The node applies it on its next sync.")
    // Only a hint, not a verdict: the redirect covers the subnets whose routing matches by domain, which the node
    // does not report per interface — so this says when it applies instead of claiming that it does.
    : nrec.routing_mode === "forcedns" ? T("This node runs Force-DNS: if this server's routing matches by domain, the node's own resolver answers its clients' plain DNS instead.")
    : (dflt && dns.base.own) ? T("Given to every client when it connects. Empty = not set by the panel; this server gives {v1}. Saving restarts the server.", { v1: dflt })
    : dflt ? T("Given to every client when it connects. Empty = not set by the panel; this fork's default is {v1}. Saving restarts the server.", { v1: dflt })
    : T("Given to every client when it connects. Saving restarts the server.");
  return html`<div class="field"><label>${T("Client DNS")}</label>
    <input class=${dns.err ? "bad" : ""} value=${dns.val} disabled=${unsupported} onInput=${e => dns.set(e.target.value)} placeholder=${dflt || "1.1.1.1"} autocomplete="off"/>
    <div class=${"hint" + (dns.err ? " err" : "")}>${dns.err || hint}</div></div>`;
}
// ── WDTT FORK SWITCH (1.8.12 item 23) — a server moves to another author's WDTT and keeps its devices, links and apps: every
//    WDTT fork speaks one wire. The node checks the target stays up and puts the server back by itself if not; a node
//    lists the forks it can switch to (snap.wdtt_forks), and the panel asks an older one for none.
// The switch as the node reports it (csqttSwitchState's shape): `want` = the record's fork, `run` = the one it runs,
// `failed` = why the node put it back, `blocked` = asked for a fork this node can't run (it never moves until updated).
export function wdttSwitchState(node, iface) {
  const cfg = (((Store.nodes || []).find(n => n.id === node) || {}).wdtt_cfg || {})[iface] || {};
  const w = ((Store.stats[node] || {}).wdtt || []).filter(Boolean).find(x => x.iface === iface) || {};
  const want = cfg.fork || "amurcanov", run = w.fork || want;
  const failed = w.fork_failed && w.fork_failed.fork === want ? w.fork_failed : null;
  const moving = want !== run && !failed && !!w.iface;
  const blocked = moving && !((Store.stats[node] || {}).wdtt_forks || []).includes(want);
  return { want, run, failed, blocked, switching: moving && !blocked };
}
export function WdttForkField({ node, sw, value, onChange }) {
  // the fork it runs stays a choice even when hidden or turned off: "pick it to stay there" after a failed switch
  const shown = enabledTurnForks(sw.want), run = turnForkList().find(f => f.id === sw.run);
  const forks = (run && !shown.some(f => f.id === sw.run) ? [...shown, run] : shown).filter(f => f.kind === "wdtt");
  if (forks.length < 2) return null;
  const can = (Store.stats[node] || {}).wdtt_forks || [];
  const opts = forkOpts(forks, f => f.id === sw.want || f.id === sw.run ? "" : !(f.wdtt_versions || []).length ? T("no build published yet")
    : !can.includes(f.id) ? T("Update this node to run {v1}.", { v1: forkLabel(f.id) }) : "");
  return html`<div class="field"><label>${T("Server fork")}</label>
    <${Dropdown} value=${value} onChange=${onChange} options=${opts} ariaLabel=${T("Server fork")}/>
    <div class="hint">${T("Devices keep their passwords, links and apps: every WDTT fork speaks the same protocol.")}</div></div>`;
}
// The forks that resume no connection that ran before ANY restart of their own — a switch, an update, a reboot: a device
// online then reconnects once (VPN off and on) and gets its same address and key back. Measured 2026-11-27 on the published
// ildarmaga 1.5.0-4 and wdttplus 20-1 with the qWDTT client; amurcanov 1.2.4-3 and qwdtt 1.4.4-2 resume one in about 16 s.
const WDTT_NO_RESUME = ["ildarmaga", "wdttplus"];
// Ask before a switch: who is affected and what they must do (works-without-user-action) — the extra flags and RAW it drops.
export function confirmWdttSwitch(node, iface, from, to, params, rawOn, go, stopped) {
  const n = ghostPeers(node, iface).length, fl = forkLabel(from), tl = forkLabel(to);
  const rawGone = rawOn && !(turnForkList().find(f => f.id === to) || {}).raw;
  pushModal(html`<${ConfirmSheet} title=${T("Switch to {v1}?", { v1: tl })} confirmLabel=${T("Switch to {v1}", { v1: tl })} warn=${true}
    body=${stopped ? T("The server is stopped: it moves to {v1} now and starts on {v1} when you start it. Nothing checks {v1} before then.", { v1: tl })
      : !n ? T("The server restarts on {v1}. If it won't start, the node puts the server back on {v2} by itself.", { v1: tl, v2: fl })
      : WDTT_NO_RESUME.includes(to) ? T("The server restarts on {v1}. Passwords, links and apps stay the same for its {v2}, but a device online now must turn the VPN off and on once: {v1} does not resume a connection that was running before it restarted. If {v1} won't start, the node puts the server back on {v3} by itself.", { v1: tl, v2: plural(n, "device"), v3: fl })
      : T("The server restarts on {v1}. Passwords, links and apps stay the same for its {v2}: a device online now loses the connection for up to half a minute and carries on by itself. If {v1} won't start, the node puts the server back on {v3} by itself.", { v1: tl, v2: plural(n, "device"), v3: fl })}
    note=${params || rawGone ? html`${params ? html`<p class="hint">${T("Its extra flags ({v1}) are removed: they are {v2}'s.", { v1: params, v2: fl })}</p>` : null}${rawGone
      ? html`<p class="hint">${T("RAW turns off: {v1} has none. A device set to RAW connects again once its app is set back to the normal mode.", { v1: tl })}</p>` : null}` : null}
    onConfirm=${go}/>`);
}
export const WdttForkNotices = ({ sw, ro }) => html`
  ${sw.blocked ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("This node can't run {v1}, so the server stays on {v2}. Update the node, or pick {v2}.", { v1: forkLabel(sw.want), v2: forkLabel(sw.run) })}</span></div>` : null}
  ${sw.failed ? html`<div class="notice warn"><${Ic} i="warn"/><span>${ro
    // a failover copy has no Restart and no field: it follows its primary, and retries on the next published build
    ? T("wdtt|Switching to {v1} failed on this copy: {v2}. It stays on {v3} and tries {v1} again when a new build is published.", { v1: forkLabel(sw.want), v2: sw.failed.why || T("it did not start"), v3: forkLabel(sw.run) })
    : T("wdtt|Switching to {v1} failed: {v2}. The server is back on {v3}. Restart the service to try again, or pick {v3} to stay there.", { v1: forkLabel(sw.want), v2: sw.failed.why || T("it did not start"), v3: forkLabel(sw.run) })}</span></div>` : null}`;
export function WdttManageSheet({ node, w: w0 }) {
  useStore();   // live status / config while open
  const iface = w0.iface;
  // openModal captures the vnode — and therefore this prop — at CLICK time, so `w` is a frozen snapshot of the
  // server as it was when the modal opened. nrec below was already re-read live, but every status came from that
  // stale object: after "Recreate fresh" the node reported a healthy new server and the sheet still showed
  // "This server was wiped… Restore", because await_restore was true in a copy nothing ever updates.
  // Re-read from the live snapshot each render; fall back to the prop until the node reports it.
  const w = ((Store.stats[node] || {}).wdtt || []).find(x => x && x.iface === iface) || w0;
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const cfg = (nrec.wdtt_cfg || {})[iface] || {};
  const fork = w.fork || cfg.fork || "amurcanov";
  const forkLabel = (turnForkList().find(x => x.id === fork) || {}).label || fork;
  const sw = wdttSwitchState(node, iface);
  const [forkPick, setForkPick] = useState(null);   // only a pick that differs from the record is held (useCsqttPick's rule)
  const forkTo = forkPick || sw.want, forkDirty = forkTo !== sw.want;
  const [title, setTitle] = useState(shownTitle("w|" + node + "|" + iface, (cfg.title || "").trim()));   // optional cosmetic label; honour a just-saved optimistic title
  const [params, setParams] = useState((cfg.params || "").trim());   // extra ExecStart flags (advanced)
  const [srvOpen, setSrvOpen] = useState(false);
  const awaiting = !!w.await_restore;
  const restoring = (nrec.wdtt_restoring || []).includes(iface);
  const recreating = (nrec.wdtt_recreating || []).includes(iface);
  const blocked = (Store.recon.nodeStatus[node] !== "live") || inProc(nrec.proc_status);
  const roWhy = foRoWhy(node);   // a failover node's copy (§12.5): shown, its diagnostics B's own; Restore identity stays
  const notup = w.active !== "active" && !awaiting;   // stopped / starting → Start; else Stop + Restart
  // Endpoint + DTLS listen port, EDITABLE — writes to the same place as the interface edit (api.wdttSet).
  const ips = ipChoices(nrec);
  const oldListen = cfg.listen || w.listen || "";
  const lhost = oldListen.includes(":") ? oldListen.slice(0, oldListen.lastIndexOf(":")) : oldListen;
  const lport = oldListen.includes(":") ? oldListen.slice(oldListen.lastIndexOf(":") + 1) : "";
  // ⚠️ `0.0.0.0` is a REAL stored value, not "unset". Discarding it here made the editor open on the
  // node's own IP while the record held the wildcard — so a form that looked untouched would, on Save,
  // silently re-pin the bind to an address §1.5 had deliberately reset after a migration. It selects
  // Custom with the wildcard in the field, which is what the record actually says.
  const initHost = lhost || "";
  const wasAuto = !!cfg.host_auto;
  const [hostSel, setHostSel] = useState(wasAuto ? HOST_AUTO : initHost ? (ips.includes(initHost) ? initHost : "__custom__") : (ips[0] || "__custom__"));
  const isAuto = hostSel === HOST_AUTO;
  const [hostCustom, setHostCustom] = useState(initHost && !ips.includes(initHost) ? initHost : "");
  const hostVal = isAuto && wasAuto ? lhost : turnHostVal(node, hostSel, hostCustom);   // still Auto: the saved address stands until the panel moves it
  // What clients dial; the node binds it when it lands on the box, else every address. The saved host is answered
  // by the node's own report (w.bind), an edit by a prediction checked against the node's reported addresses.
  const pinCur = cfg.bind_ip || w.bind_ip || "";
  const [pin, setPin] = useState(pinCur);   // Listen on ("" = Auto)
  const lst = useListenState(node, hostVal, lhost, w.bind, pin);
  const [port, setPort] = useState(lport || "");
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);   // sheetSend holds Save while it sends (q189 F22)
  // RAW-IP mode — a SECOND listener on the same server, capability-gated (qWDTT + ildarmaga) and off unless
  // the operator asks for it. One per listen ADDRESS across ALL forks: turning it on here takes it from
  // whichever instance held it, because the app resolves one raw port for every server (see rawOwnerOn).
  // On/off only: the port is fixed at RAW_PORT because the app dials that one number and nothing else
  // (TunnelService resolves it from a single app-wide preference and REPLACES the link's port with it), so a
  // custom port would only ever reach users who hand-edit app settings. Same reason it is one per node.
  const rawCapable = !!(turnForkList().find(x => x.id === forkTo) || {}).raw;   // the fork it will run once saved
  const rawCur = String(cfg.raw_port || w.raw_port || "");
  const [rawOn, setRawOn] = useState(!!rawCur);
  const rawHolder = rawOwnerOn(node, iface);          // instance already offering RAW on THIS listen address
  // The server-internal WireGuard port: the DTLS half forwards to 127.0.0.1:<this>, no client ever dials it
  // and no link carries it. Editable because it is the one thing that can squat RAW's fixed port — which is
  // exactly how 56003 was lost on the first fleet — and there was no way to move it without hand-editing state.
  const wgCur = String(cfg.wg_port || w.wg_port || "56001");
  const [wgIn, setWgIn] = useState(wgCur);
  const wgPort = (wgIn.trim() && /^\d+$/.test(wgIn.trim())) ? wgIn.trim() : wgCur;
  const wgDirty = wgPort !== wgCur;
  const wgErr = !wgIn.trim() ? T("The internal WG port is required.")
    : !/^\d+$/.test(wgIn.trim()) ? T("The internal WG port must be a number.")
    : wgIn.trim() === port.trim() ? T("The DTLS port and the internal WG port must differ.")
    : portErrMsg(node, wgIn, [wgCur, lport]);
  const newListen = (hostVal.trim() || "0.0.0.0") + ":" + (port.trim() || "56000");
  const endpointDirty = !!oldListen && newListen !== oldListen;
  const titleDirty = title.trim() !== (cfg.title || "").trim();
  const paramsDirty = params.trim() !== (cfg.params || "").trim();
  const rawWant = !!(rawOn && rawCapable);
  const rawDirty = rawWant !== !!rawCur;
  const autoDirty = isAuto !== wasAuto;   // the same address, now followed (or no longer): nothing to re-issue
  const pinDirty = pin !== pinCur;   // a new bind, same links: no re-issue to confirm
  const anyDirty = autoDirty || forkDirty || endpointDirty || titleDirty || paramsDirty || rawDirty || wgDirty || pinDirty;
  // live DTLS-port check: must differ from this instance's own internal WG port, and not collide with any other
  // port on the node (its own DTLS/WG ports don't count). Blocks Save so a clash never becomes a node "FAILED TO APPLY".
  const wperr = (port.trim() && Number(port) === Number(wgPort)) ? T("The DTLS port and the internal WG port must differ.")
    : portErrMsg(node, port, [lport, wgCur]);
  // The only way RAW can be refused now: this very server is already sitting on the one port RAW needs.
  const rawErr = (!rawOn || !rawCapable) ? ""
    : (port.trim() === String(RAW_PORT) || String(wgPort) === String(RAW_PORT))
      ? T("This server is using port {v1} itself — move its listen or internal WG port before turning RAW on.", { v1: RAW_PORT })
      : "";
  const doSave = async () => {
    // "Listen on" only when the pick changed, as TurnManageSheet does: the field is seeded from the node's report too, which
    // trails a save — resent with every params save, a stale report re-pinned a saved Auto (q189 SPA-7). Sent before the sheet
    // closes (q189 SPA-3): a refusal stays here, in the panel's words, with every edit kept.
    const r = await sheetSend(() => api.wdttSet({ node, iface, listen: newListen, host_auto: isAuto, wg_port: wgPort, fork: forkTo, ...(forkDirty ? { fork_switch: true } : {}), title: title.trim(), params: params.trim(), raw: rawWant, block: cfg.block || [], ...(pinDirty ? { bind_ip: pin } : {}), ...egressBody(egressInit(cfg)) }),
      errMsg(setMsg), setBusy);
    if (!r.ok) return;
    Store.ifaceOp[node + "|" + iface] = { verb: "apply", phase: "busy", started: Date.now() }; Store.apply(); closeAllModals();
    reportDropped(r);   // §5.4
    const mv = ((r.data || {}).raw_moved || "");
    if (mv) toast(T("RAW-IP moved from {v1} to {v2} — one raw listener per address.", { v1: mv, v2: iface }), "ok", 5000);
    Store.poll();
  };
  // A fork switch asks first (who is affected, what goes); going back to the fork that already runs restarts nothing.
  // The confirm closes before save2 runs: a second question (the endpoint, RAW) or a refusal then lands on this sheet, not
  // under a confirm left spinning. Flags typed in this save are for the target and stay, so only untouched ones are named.
  const save = () => forkDirty && forkTo !== sw.run
    ? confirmWdttSwitch(node, iface, sw.run, forkTo, paramsDirty ? "" : (cfg.params || "").trim(), !!rawCur, () => { closeModal(); return save2(); }, !!cfg.stopped)
    : save2();
  const save2 = async () => {
    if (port.trim() && !/^\d+$/.test(port.trim())) return setMsg({ k: "err", t: T("Listen port must be a number.") });
    if (endpointDirty) {   // endpoint / DTLS port is baked into every user's link → confirm the re-issue
      pushModal(html`<${ConfirmSheet} title=${T("Change the endpoint or port?")} confirmLabel=${T("Apply change")} warn=${true}
        body=${T("This rewrites every device's link — the endpoint and DTLS port are part of it. Existing users must re-import from their subscription page. The server key and devices are kept; the server briefly reconnects.")} onConfirm=${doSave}/>`);
      return;
    }
    if (rawErr) return setMsg({ k: "err", t: rawErr });
    if (wgErr) return setMsg({ k: "err", t: wgErr });
    if (rawWant && rawHolder) {   // one RAW listener per ADDRESS — turning it on here takes it from that one
      pushModal(html`<${ConfirmSheet} title=${T("Move RAW-IP to this server?")} confirmLabel=${T("Move RAW here")} warn=${true}
        body=${Trich("*{holder}* offers RAW-IP on this address today. The app dials one fixed port for every server, so an address can only run one raw listener — turning it on here turns it off on *{holder}*. Its devices keep their links and fall back to WireGuard mode. Servers on this node's other IPs are untouched.", { holder: rawHolder })} onConfirm=${doSave}/>`);
      return;
    }
    if (forkDirty || paramsDirty || rawDirty || wgDirty || pinDirty || autoDirty) { doSave(); return; }   // fork / extra ExecStart flags / RAW listener / Listen on → the node rewrites the unit + restarts
    // title-only → a cosmetic panel-side label (no node restart, like a turn-proxy title), sent before the sheet closes (SPA-3)
    const r = await sheetSend(() => api.wdttSet({ node, iface, listen: oldListen, host_auto: !!cfg.host_auto, wg_port: wgPort, fork, title: title.trim(), params: params.trim(), raw: rawWant, block: cfg.block || [], ...egressBody(egressInit(cfg)) }),
      errMsg(setMsg), setBusy);
    if (!r.ok) return;
    pushOptTitle("w|" + node + "|" + iface, title.trim());   // reflect on the card instantly
    closeModal(); Store.poll(); reportDropped(r); toast(T("Title saved."), "ok");   // §5.4: a title-only save re-posts the routing block, so it can drop too
  };
  // a failover node's copy (§12.5): its controls are not there at all (operator, 2026-11-17: hidden reads cleaner than
  // disabled); the notice below says why, and the sheet shows the copy read-only with a Close
  const control = (verb, icon, label, title) => roWhy ? null : html`<button class="btn btn-ghost" style="margin-left:8px" disabled=${blocked || awaiting} title=${title} onClick=${() => { startOrRestartWdtt(node, iface, verb); closeModal(); }}><${Ic} i=${icon}/> ${label}</button>`;
  const gear = html`<button class="iconbtn sheet-verset" title=${T("Version, rollback & server defaults for {v1}", { v1: forkPickLabel(fork) })} onClick=${() => openServerDefaults(fork)}><${Ic} i="gear"/></button>`;
  const extras = w.service ? html`<${ProxyDropsHeader} node=${node} svc=${w.service}/><${TurnIpsHeader} node=${node} svc=${w.service}/>` : null;
  const mh = isMobile() ? mTurnHead("WDTT", title.trim() || iface, forkLabel, w.version, gear, extras) : null;
  return html`<${Sheet}
    title=${mh ? mh.title : html`${T("WDTT-proxy")} · ${(title.trim() || iface)} · ${forkLabel}${w.version ? html` <span class="sheet-ver">${w.version}</span>` : ""}${gear}`}
    width=${664}
    headExtra=${mh ? mh.headExtra : extras}
    noGuard=${!!roWhy}
    foot=${footRow({ left: html`<${Fragment}>
        ${roWhy ? null : html`<button class="btn btn-ghost danger" onClick=${() => openModal(html`<${WdttDeleteSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button>`}
        ${notup ? control("start", "play", (isMobile() ? T("rowact|Start") : T("Start service")), T("Bring this WDTT server up on the node"))
          : html`<${Fragment}>${control("stop", "stop", (isMobile() ? T("rowact|Stop") : T("Stop service")), T("Take this WDTT server down (stays down until started)"))}${control("restart", "refresh", (isMobile() ? T("rowact|Restart") : T("Restart service")), T("Bounce this WDTT server on the node"))}<//>`}
      <//>`, onCancel: closeModal, ...(roWhy ? { cancelLabel: T("Close") } : { disabled: busy || !anyDirty || !!wperr, onAction: save, action: T("Save") }) })}>
    ${roWhy ? html`<div class="notice" style="margin-bottom:12px"><${Ic} i="info"/><span>${roWhy}</span></div>` : null}
    ${awaiting ? html`<div class="notice warn"><${Ic} i="shield"/><span>${Trich("This server was wiped. Its identity (server keypair + owner password) is *escrowed in your Encryption Vault*. *Restore* to bring it back with its original identity — no user re-imports.")}
      <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap">
        <button class="btn btn-primary" disabled=${restoring || recreating} onClick=${() => wdttRestoreIdentity(node, iface)}><${Ic} i="shield"/> ${restoring ? T("Restoring…") : T("Restore server identity")}</button>
        ${roWhy ? null : html`<button class="btn btn-ghost" disabled=${restoring || recreating} onClick=${() => wdttRecreateFresh(node, iface)}>${recreating ? T("Recreating…") : T("Recreate fresh")}</button>`}
      </div></span></div>`
    : html`<${Fragment}>
      <${IfaceThroughput} node=${node} iface=${iface}/>
      <div class="iface-intro" style="margin-top:10px"><div>${T("Changing the endpoint or port rewrites the unit's ExecStart on the node and restarts it — every device's link is re-issued.")}</div></div>
      <div class="field"><label>${T("col|Title")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input value=${title} onInput=${e => setTitle(e.target.value)} placeholder=${iface} autocomplete="off"/></div>
      ${roWhy ? null : html`<${WdttForkField} node=${node} sw=${sw} value=${forkTo} onChange=${v => setForkPick(v === sw.want ? null : v)}/>`}
      ${forkDirty ? null : html`<${WdttForkNotices} sw=${sw} ro=${!!roWhy}/>`}
      <div class="row2">
        <div class="field"><label>${T("Endpoint host / IP")}</label><${IpPicker} auto=${turnAutoLabel()} ips=${ips} sel=${hostSel} setSel=${setHostSel} custom=${hostCustom} setCustom=${setHostCustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/><${ListenHint} st=${lst} auto=${isAuto && { host: hostVal }} fallback=${turnDialFallback(node)}/></div>
        <div class="field"><label>${T("Listen port")}</label><input class=${wperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder="56000"/>${wperr ? html`<div class="hint err">${wperr}</div>` : html`<div class="hint">${T("DTLS listen (outside)")}</div>`}</div>
      </div>
      <${ListenOnField} node=${node} value=${pin} onChange=${setPin}/>
      <${ListenNotice} st=${lst} auto=${isAuto && node}/>
      <div class="field"><label>${T("Forwards to")}</label><div class="ro-field ro-act"><span class="mono">${iface} · 127.0.0.1:${wgPort}</span> <span class="faint ro-note" title=${T("— self-contained (its own userspace-WireGuard)")}>${T("— self-contained (its own userspace-WireGuard)")}</span><button class="btn btn-mini" disabled=${blocked || awaiting || !!roWhy} title=${roWhy || T("Egress, routing & filters")} onClick=${() => pushModal(html`<${EditWdttSheet} node=${node} iface=${iface}/>`)}><${Ic} i="pencil"/> ${T("Edit interface")}</button></div></div>
      ${/* RAW-IP lives INSIDE Server parameters — it is an advanced server capability, not a first-class control.
            When it's on the accordion says so in its header, because the setting is otherwise invisible until opened. */ null}
      <${Disclosure} title=${T("Server parameters")}
        summary=${rawCur ? html`<span class="tg tg-raw">${T("RAW mode on")}</span><span class="faint" style="margin-left:6px">${rawCur}</span>`
                         : html`<span class="faint">${T("tag|advanced")}</span>`}
        open=${srvOpen} onToggle=${() => setSrvOpen(o => !o)}>
        ${rawCapable ? html`<${Fragment}>
          <div class="lbl" style="margin:0 0 6px">${T("RAW-IP mode")}</div>
          <div class="notice warn" style="margin:0 0 12px"><${Ic} i="warn"/><span>${Trich("RAW drops WireGuard's handshake: *no forward secrecy and no replay protection*. Anyone who later learns a device's password can read traffic they recorded earlier. Turn it on for people who need the speed and accept that.")}</span></div>
          <label class="obfctl" style="margin-bottom:10px"><${Switch} on=${rawOn} onChange=${v => setRawOn(v)}/> <span class="obfctl-lbl">${T("Accept RAW connections")}</span> <span class="tg tg-raw" style="margin-left:8px">${T("port {v1}", { v1: RAW_PORT })}</span></label>
          ${rawErr ? html`<div class="hint err" style="margin-bottom:10px">${rawErr}</div>` : null}
          ${rawOn ? html`<div class="notice" style="margin-bottom:10px"><${Ic} i="info"/><span>${Trich("The user switches connection mode to *raw* in the app — nothing else. The port isn't theirs to set: the app dials *{v1}* for every server and no link or subscription can carry another one, which is why the panel fixes it. Their link keeps working for WireGuard mode.", { v1: RAW_PORT })}</span></div>` : null}
          ${(rawOn && rawHolder) ? html`<div class="notice warn" style="margin-bottom:10px"><${Ic} i="warn"/><span>${Trich("*{v1}* offers RAW on this address today. One address can only run one raw listener, so saving moves it here and turns it off there.", { v1: rawHolder })}</span></div>` : null}
        <//>` : null}
        <div class="lbl" style="margin:${rawCapable ? "18px" : "0"} 0 6px">${T("Internal WireGuard port")}</div>
        <div class="field"><input class=${wgErr ? "bad" : ""} value=${wgIn} onInput=${e => setWgIn(e.target.value)} placeholder="56001" autocomplete="off"/>
          ${wgErr ? html`<div class="hint err">${wgErr}</div>` : html`<div class="hint">${T("Where the DTLS half forwards, on loopback. No client dials it and no link carries it, so changing it only restarts the server — but it must not sit on the RAW port.")}</div>`}</div>
        <div class="lbl" style="margin:18px 0 6px">${T("Extra flags")}</div>
        <p class="hint" style="margin:0 0 12px">${T("Extra command-line flags for this {v1} server. It's self-contained — its real config lives per interface — so there's little here beyond advanced flags.", { v1: forkLabel })}</p>
        <${TurnServerFields} schema=${[]} vals=${{}} setV=${() => {}} extra=${params} setExtra=${setParams} template=${false} wdtt=${true} noHint=${true}/>
      <//>
      ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
    <//>`}
  <//>`;
}
export async function wdttRestoreIdentity(node, iface) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const kb = (nrec.wdtt_vault || {})[iface];
  if (!kb) return toast(T("No escrowed identity is stored for this server."), "err");
  // ASK for the key, don't just report that it is missing. The escrowed identity can only be opened with the
  // operator's vault key, so a locked vault is the NORMAL state at the moment they press this — and "Unlock the
  // Encryption Vault first" sent them somewhere else to do it, with nothing to click and no way back. Every
  // other action that needs the key raises this prompt; this one is where the cost of not having it is highest,
  // because the alternative on offer beside it is Recreate fresh, which every user then has to re-import.
  if (!(await ensureVaultUnlocked({
        title: T("Unlock to restore this server's identity"),
        reason: T("This server's original keypair and owner password are escrowed under your encryption key — the panel only ever held the ciphertext. Unlock it to bring the server back exactly as it was, with every existing user config still working."),
        consequence: T("nothing is restored. The server stays down until you unlock the key, or you can Recreate fresh instead — which mints a new server key and makes every user re-import."),
      }))) return;
  try {
    const sealed = await wdttResealForNode(node, kb);
    const r = await api.wdttRestore({ node, iface, sealed_identity: sealed });
    if (!r.ok) return toast(srvText(r) || T("Restore failed."), "err");
    toast(T("Restoring the original server identity — the node applies it on its next sync."), "ok");
    Store.poll();
  } catch (e) { toast(e.message || T("Restore failed."), "err"); }
}
// Escape hatch when the vault can't be unlocked: abandon the escrowed identity, mint a fresh key. Type-to-confirm
// because every existing user has to re-import (their cached server key changes).
export function wdttRecreateFresh(node, iface) {
  openConfirm({ title: T("Recreate with a fresh identity?"), danger: true, requireType: iface, confirmLabel: T("Recreate fresh"),
    body: Trich("This *abandons the vaulted server identity* and generates a NEW server key for *{iface}*. Every existing user must *re-import* their link. Use this only if the Encryption Vault can't be unlocked. Type *{iface}* to confirm.", { iface }),
    onConfirm: async () => { const r = await api.wdttRecreateFresh({ node, iface });
      toast(r && r.ok ? T("Recreating with a fresh identity — users must re-import.") : (srvText(r) || T("Failed.")), r && r.ok ? "ok" : "err");
      await Store.poll(); } });
}
export function WdttDeleteSheet({ node, iface }) {
  // Same gate as every other destructive delete (interface, turn-proxy, node): the typed phrase is
  // "DELETE <name>", not the bare name — see DeleteIfaceSheet.
  const phrase = T("DELETE {v1}", { v1: iface });
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  const del = async () => {
    setBusy(true); setMsg({ k: "work", t: "removing…" });
    const r = await api.wdttDelete({ node, iface });
    if (!r.ok) { setBusy(false); return setMsg({ k: "err", t: srvText(r) || T("Request failed.") }); }
    // Card goes inert + "deleting" NOW. Capture the identity WITH it: the server process dies first, so by the
    // next render it is gone from snap.wdtt and the card had nothing left to render itself from — it flipped to
    // a green "wg" badge with empty rows. Same reason the optimistic CREATE card carries the entered values.
    const _w = ((Store.stats[node] || {}).wdtt || []).find(x => x && x.iface === iface) || {};
    const _c = (((Store.nodes || []).find(n => n.id === node) || {}).wdtt_cfg || {})[iface] || {};
    const _port = String(_w.listen || _c.listen || "").split(":").pop();
    Store.ifaceGone[node + "|" + iface] = { at: Date.now(), type: "wdtt",
      listen: (_w.fork || _c.fork || "wdtt") + (_port ? ":" + _port : ""), subnet: _w.wg_addr || _c.wg_addr || "" };
    closeModal(); Store.apply(); await Store.poll();
    toast(T("WDTT server removed — the node tears it down on its next sync."), "ok");
  };
  return html`<${Sheet} title=${T("Delete WDTT server · {v1}", { v1: iface })}
    foot=${footRow({ onCancel: closeModal, disabled: busy || confirm !== phrase, onAction: del, action: T("Delete server"), danger: true })}>
    <div class="notice warn"><${Ic} i="warn"/><span>${Trich("This stops and removes the WDTT server *{iface}* on this node and disconnects its devices. Each device's credential is a password on *this* server, so the devices go with it (a device that also has connections elsewhere keeps them). Type *{iface}* to confirm.", { iface })}</span></div>
    <div class="field"><label>${typeToConfirm(phrase)}</label><input autofocus value=${confirm} onInput=${e => setConfirm(e.target.value)} placeholder=${phrase} autocomplete="off" spellcheck="false"/></div>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}
export function openEditWdtt(node, iface) { openModal(html`<${EditWdttSheet} node=${node} iface=${iface}/>`); }
// WDTT interface EDIT modal — the interface modal for a WDTT server: endpoint / fork / ports (the 2 extra WDTT
// fields) PLUS the same egress picker + routing rules + Filters & abuse an ordinary interface has. Saves the
// whole instance via /api/wdtt/set (an upsert); the routing/filters ride the SAME subnet-based node datapath.
export function EditWdttSheet({ node, iface }) {
  useStore();   // re-render on each poll so live status / desired config stays current while open
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const cfg = (nrec.wdtt_cfg || {})[iface] || {};                                    // DESIRED config (node store)
  const w = ((Store.stats[node] || {}).wdtt || []).filter(Boolean).find(x => x.iface === iface) || {};   // live readback
  const wgAddr = cfg.wg_addr || w.wg_addr || "";
  const oldListen = cfg.listen || w.listen || "";
  const ips = ipChoices(nrec);
  const emode = nrec.routing_mode || "kernel";   // for smart-rule validation (kernel = IP-only)
  // Take-over in flight: saving here would push a config at a server the node is still replacing.
  const adopting = (nrec.wdtt_adopting || []).includes(iface);
  // `fork` = the record's, which the panel saves DNS against (and the save carries); the label names what RUNS — during
  // a switch that waits or failed the two differ. Switched from the WDTT-proxy sheet.
  const fork = cfg.fork || w.fork || "amurcanov", runFork = wdttSwitchState(node, iface).run;
  const forkLabel = (turnForkList().find(x => x.id === runFork) || {}).label || runFork;
  const [wgPort, setWgPort] = useState(String(cfg.wg_port || "56001"));   // endpoint + listen port are edited from the WDTT-proxy modal now
  const _dtls = oldListen.includes(":") ? oldListen.slice(oldListen.lastIndexOf(":") + 1) : "";
  const wgperr = portErrMsg(node, wgPort, [cfg.wg_port, w.wg_port, _dtls]);   // live collision check (this instance's own WG + DTLS ports don't count)
  const [eg, setEg] = useState(() => egressInit(cfg));
  const [blk, setBlk] = useState(() => [...(cfg.block || [])]);
  const [reach, setReach] = useState(cfg.reach || "user");   // device access (§10.6) — absent is "user"
  const [disc, setDisc] = useState({ routing: true, filters: false });   // Routing opens by default (only shown in Smart mode)
  const tog = k => setDisc(d => ({ ...d, [k]: !d[k] }));
  // Client DNS lives here, with the interface — as a wg/awg interface's DNS does — not with the turn proxies, none of which
  // has one. Checked against the saved Extra flags: a `-dns` there wins (TurnDnsField says so).
  const dns = useTurnDns(cfg, fork, w);
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);
  const doSave = async () => {
    // As the interface edit sheet: sent before the sheet closes (q189 SPA-3) — a refusal stays here, in the panel's words, with
    // every edit kept; once accepted the card flips to "applying" and the sheet closes. trackIfaceOps drives applying → applied.
    const r = await sheetSend(() => api.wdttSet({ node, iface, listen: oldListen, host_auto: !!cfg.host_auto, wg_port: wgPort.trim() || "56001", fork, block: blk, reach, ...dns.body, ...egressBody(eg) }),
      errMsg(setMsg), setBusy);
    if (!r.ok) return;
    Store.ifaceOp[node + "|" + iface] = { verb: "apply", phase: "busy", started: Date.now() };
    Store.apply(); closeAllModals();
    reportDropped(r); Store.poll();   // §5.4
  };
  const save = () => {
    const ee = egressSaveBlock(eg, emode); if (ee) return setMsg({ k: "err", t: ee });
    if (dns.err) return setMsg({ k: "err", t: dns.err });   // before the port confirm, which saves straight through
    if (wgPort.trim() && !/^\d+$/.test(wgPort.trim())) return setMsg({ k: "err", t: T("Internal WG port must be a number.") });
    // the internal WG port is baked into each wdtt:// link → a change re-issues it
    if (!!oldListen && (wgPort.trim() || "56001") !== String(cfg.wg_port || "56001")) {
      pushModal(html`<${ConfirmSheet} title=${T("Change the internal WG port?")} confirmLabel=${T("Apply change")} warn=${true}
        body=${T("This rewrites every device's link — the internal WG port is part of it. Existing users must re-import from their subscription page. The server key and devices are kept; the server briefly reconnects.")}
        onConfirm=${doSave}/>`);
      return;
    }
    doSave();
  };
  // The same Delete / Stop / Restart the WDTT-proxy modal carries. A self-contained server IS its interface,
  // so an operator who opened the interface to change its egress should not have to find the other modal to
  // bounce it — every other interface edit sheet offers these in its footer.
  const blocked = (Store.recon.nodeStatus[node] !== "live") || inProc(nrec.proc_status);
  const awaiting = !!w.await_restore;
  const notup = w.active !== "active" && !awaiting;
  const control = (verb, icon, label, title) => html`<button class="btn btn-ghost" style="margin-left:8px"
    disabled=${blocked || awaiting} title=${title}
    onClick=${() => { startOrRestartWdtt(node, iface, verb); closeModal(); }}><${Ic} i=${icon}/> ${label}</button>`;
  return html`<${Sheet} title=${T("Edit WDTT interface · {v1}", { v1: iface })} width=${720}
    foot=${footRow({ left: html`<${Fragment}>
        <button class="btn btn-ghost danger" onClick=${() => openModal(html`<${WdttDeleteSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button>
        ${notup ? control("start", "play", (isMobile() ? T("rowact|Start") : T("Start service")), T("Bring this WDTT server up on the node"))
          : html`<${Fragment}>${control("stop", "stop", (isMobile() ? T("rowact|Stop") : T("Stop service")), T("Take this WDTT server down (stays down until started)"))}${control("restart", "refresh", (isMobile() ? T("rowact|Restart") : T("Restart service")), T("Bounce this WDTT server on the node"))}<//>`}
      <//>`, onCancel: closeModal, disabled: busy || adopting || !!wgperr || !!egressSaveBlock(eg, emode), title: (adopting ? T("This server is being adopted — wait for the node to finish") : wgperr || egressSaveBlock(eg, emode)) || "", onAction: save, action: T("Save") })}>
    ${adopting ? html`<div class="notice"><${Ic} i="clock"/><span>${Trich("This server is being *taken over* right now — its settings are read-only until the node reports the result.")}</span></div>` : null}
    <div class="iface-intro"><div>${Trich("*WDTT* owns its own *WireGuard* interface *({iface} · {addr})* and mints each device's key on connect.", { iface, addr: wgAddr || "—" })}</div></div>
    <div class="row2">
      <div class="field"><label>${T("WDTT server")}</label>
        <div class="ro-field" style="display:flex;align-items:center;gap:10px"><span class="mono">${forkLabel}</span><span class="grow"></span><span class="mono">${oldListen || "—"}</span></div>
        <div class="hint">${T("Fork, endpoint and listen port are edited from the WDTT-proxy modal.")}</div></div>
      <div class="field"><label>${T("Internal WG port")}</label><input class=${wgperr ? "bad" : ""} value=${wgPort} onInput=${e => setWgPort(e.target.value)} placeholder="56001"/>${wgperr ? html`<div class="hint err">${wgperr}</div>` : html`<div class="hint">${T("Loopback userspace-WG port (server-internal)")}</div>`}</div>
    </div>
    <${EgressPicker} node=${node} value=${eg} onChange=${setEg} noRules=${true}/>
    ${eg.mode === "smart" ? html`<${Disclosure} title=${rulesTitle(node)} sumCls="route"
      summary=${rulesSummary(node, eg.rows, eg.catchAll)}
      open=${disc.routing} onToggle=${() => tog("routing")}>
      <${RoutingRules} node=${node} iface=${iface} blk=${blk} rows=${eg.rows || []} catchAll=${eg.catchAll} exitIps=${eg.exitIps} directIp=${eg.ip || ""} onChange=${(rows, catchAll, exitIps, ip) => setEg({ ...eg, rows, catchAll, exitIps, ip })}/>
    <//>` : null}
    <${ReachField} node=${node} iface=${iface} value=${reach} onChange=${setReach} unvouched=${(nrec.reach_unvouched || []).includes(iface)} unvouchedRaw=${(nrec.reach_unvouched_raw || []).includes(iface)}/>
    <${Disclosure} title=${T("Filters & abuse")} sumCls="on"
      summary=${blockActiveN(node, blk, eg.p2p) ? T("{v1} active", { v1: blockActiveN(node, blk, eg.p2p) }) : html`<span class="faint">${T("val|none")}</span>`}
      open=${disc.filters} onToggle=${() => tog("filters")}>
      <${BlockTraffic} node=${node} value=${blk} onChange=${setBlk} p2p=${eg.p2p} onP2p=${p => setEg(e => ({ ...e, p2p: p }))}/>
    <//>
    ${/* ⚠️ THESE SHEETS HAD NO "Advanced settings" AT ALL, and `wan_iface` is a real per-instance field for
          them — the node runs the same `_egress_des` ladder for a WDTT/csqtt subnet as for an interface.
          Moving the pin under Advanced without giving them one would have deleted the control for this
          whole kind. One section, one control, same framing as the interface sheets. */""}
    ${/* Advanced: the server's client DNS (always), and the NAT pin where the mode stores one. */""}
    <${Disclosure} title=${T("Advanced settings")} summary=${advSum(eg)}
      open=${disc.advanced} onToggle=${() => tog("advanced")}>
      <${TurnDnsField} node=${node} fork=${fork} rep=${w} dns=${dns} params=${cfg.params || ""}/>
      ${natPinApplies(eg) ? html`<${NatSourcePick} node=${node} value=${eg} onChange=${setEg}/>` : null}
    <//>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

// ── csqtt (amurcanov/csqtt) — a SELF-CONTAINED, key-owning member of the fork family like WDTT, but a raw-IP TUN
//    datapath (no WireGuard). Its setup/card/manage/edit mirror the WDTT ones (dedicated, kind-dispatched); it is
//    simpler — no fork/wg-port/vault. Users attach directly (keyless, panel-owned csqtt_password) and get a
//    csqtt:// link (turn-artifacts.js csqttArtifact). ────────────────────────────────────────────────────────────
export const CSQTT_COLOR = "#F97316";

// ── csqtt VERSIONS (docs/CSQTT-LINES-PLAN.md) — which csqtt a server runs (2.1, 2.5 …), switchable both ways while
//    its users stay. Not the build row in "Version, rollback & server defaults": that picks a build WITHIN a version.
//    The panel offers the versions (Store.csqttLines); with one on offer there is no control anywhere — unless a server
//    already runs another one, which stays visible. A node says which it can run (snap.csqtt_lines) — an older one can
//    run only 2.1, and the panel refuses the rest there.
export { CSQTT_DEFAULT_LINE };   // defined in turn-catalog.js (ui.js reads it too)
// A server's version as the PANEL reads its record (swg-panel-server _csqtt_line_of): a line no longer on offer is 2.1, which is
// what the node is sent — so the card never says "switching" to a version nothing moves to (q189 SPA-11: a record left naming
// a stand-in line read "switching" for ever).
export const csqttLineOf = cfg => { const l = String((cfg && cfg.line) || "").trim(); return ((Store.csqttLines || []).includes(l) || csqttFixedLines().includes(l)) ? l : CSQTT_DEFAULT_LINE; };
// A csqtt-kind fork that is its own product (MRTT — operator 2026-11-25: "MRTT is a fork, not a version of csqtt") runs ONE
// fixed line of the node's machinery: the catalog's `line`. The Version control lists amurcanov's lines (Store.csqttLines);
// the Fork field picks the others, and drives the same `line` (a fork switch IS a line switch on the node).
export const csqttForkLine = fork => (turnForkList().find(f => f.id === fork) || {}).line || "";
const csqttFixedLines = () => turnForkList().filter(f => f.kind === "csqtt" && f.line).map(f => f.line);
export const csqttForkOfLine = line => (turnForkList().find(f => f.kind === "csqtt" && f.line && f.line === line) || {}).id || "csqtt";
export const csqttLinesOn = () => (Store.csqttLines || []).length > 1;
// A line as the operator reads it, whole: MRTT by its product name, a csqtt version as "csqtt 2.5" — strings take it as
// one value ("Switch to {v1}?"), so no string reads "csqtt MRTT". csqttLineTag is the short form: beside a fork whose line
// is its product («ttrroyy MRTT») and on the version board — never beside the csqtt fork's own name (forkBadge).
// A line reads as its build (the operator, 2026-12-15: «Version must read 2.6»): the panel's current build names an offered
// line («csqtt 2.6» for line 2.5 once 2.6.0 is its build, Store.csqttLineNames). The line id stays the value everywhere
// (records, holds, the wire).
const csqttLineNum = l => { const line = l || CSQTT_DEFAULT_LINE; return (Store.csqttLineNames || {})[line] || line; };
export const csqttLineName = l => l === "mrtt" ? "MRTT" : "csqtt " + csqttLineNum(l);
export const csqttLineTag = l => l === "mrtt" ? "MRTT" : csqttLineNum(l);
const csqttNodeLines = node => (Store.stats[node] || {}).csqtt_lines || [CSQTT_DEFAULT_LINE];
// What each version means to the people on it.
// csqtt 2.1 and 2.5 do not speak to each other, either way (csqtt25 rig, 2026-10-16): an app connects only to a server
// of its own line. A switch keeps the users and their passwords, but every device needs the app of the new line. The notes
// name a line by its build (csqttLineTag) and no product: who has what changes, and nobody keeps such a list (the operator, 2026-12-15).
const csqttLineNote = l => l === CSQTT_DEFAULT_LINE ? T("Stable. For the csqtt {v1} apps.", { v1: csqttLineTag(l) })
  : l === "mrtt" ? T("MRTT: needs an MRTT app on every device — the MRTT app or RawlineMobile (Android), Rawline (Windows, Linux, macOS). The iPhone app does not connect to it.")
  : T("Needs the csqtt {v1} app on every device. Apps for {v2} do not connect to it.", { v1: csqttLineTag(l), v2: csqttLineTag(CSQTT_DEFAULT_LINE) });
// The switch as the node reports it: `want` = what the panel asked, `run` = what the server runs, `failed` = why the
// node put it back (it reverts a version that will not start, and waits for a Restart or a new build to try again).
// `blocked` = asked for a version this node cannot run (a record carried to an older node): it never moves until the
// node is updated, and "switching" would say otherwise for ever.
export function csqttSwitchState(node, iface) {
  const cfg = (((Store.nodes || []).find(n => n.id === node) || {}).csqtt_cfg || {})[iface] || {};
  const c = ((Store.stats[node] || {}).csqtt || []).filter(Boolean).find(x => x.iface === iface) || {};
  const want = csqttLineOf(cfg), run = c.line || CSQTT_DEFAULT_LINE;
  const failed = c.line_failed && c.line_failed.line === want ? c.line_failed : null;
  const moving = want !== run && !failed && !!c.iface;
  const blocked = moving && !csqttNodeLines(node).includes(want);
  return { want, run, failed, blocked, switching: moving && !blocked };
}
// The line a csqtt server RUNS (the fork it runs follows from it). The badge showed it as «amurcanov 2.5» from 2026-10-16
// until the operator's «just SanityProtocol» (2026-12-15): the version is the Version field's now (forkBadge).
// A server the node does not report (awaiting restore, adopting, a stale node) runs nothing to read: its configured line.
export const csqttRunLine = (node, iface) => {
  const s = csqttSwitchState(node, iface);
  const seen = ((Store.stats[node] || {}).csqtt || []).some(x => x && x.iface === iface);
  return seen ? s.run : s.want;
};
// The fork a WDTT / csqtt server's badge names (1.8.13 item 14 — the operator, 2026-12-12: «make it optimistic»): what the
// panel SAVED, at once, not after the node's next report. `st` marks it: "switching" (the node has not moved yet), "failed"
// (the node put it back: the badge names what runs again), "blocked" (this node can't run the saved one: what runs). Never a
// mark for a server with no record — its switch state compares the report with a default. csqtt's fork is the shown LINE's
// (never the node record's fork beside the running line: «ttrroyy 2.1» half-way). One reader for both cards, the server page
// and the Turn-proxies rows, so no two places disagree.
export function forkBadge(kind, node, iface) {
  const csq = kind === "csqtt";
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const has = !!((csq ? nrec.csqtt_cfg : nrec.wdtt_cfg) || {})[iface];
  const seen = ((Store.stats[node] || {})[csq ? "csqtt" : "wdtt"] || []).some(x => x && x.iface === iface);
  const sw = csq ? csqttSwitchState(node, iface) : wdttSwitchState(node, iface);
  const st = !has ? "" : sw.switching ? "switching" : sw.failed ? "failed" : sw.blocked ? "blocked" : "";
  const id = st === "switching" || !seen ? sw.want : sw.run;
  // The csqtt fork's name stands ALONE (the operator, 2026-12-15 12:19 UTC: «fork name is SanityProtocol 2.6 - I want it to be
  // just SanityProtocol»; ⚠️ it read «amurcanov 2.5», the running line, since 2026-10-16): the version is the Version field's
  // («csqtt 2.6») and the Updates screen's. A fork with a fixed line keeps that as its product's name («ttrroyy MRTT»).
  return csq ? { fork: csqttForkOfLine(id), suffix: csqttFixedLines().includes(id) ? " " + csqttLineTag(id) : "", st, sw } : { fork: id, suffix: "", st, sw };
}
// A mark's words: [its line — the tooltip and the sheet's title, its sentence — the sheet's body], the sentences the edit
// sheet's notices say (CsqttLineNotices / WdttForkNotices).
export function forkMarkWords(kind, node, b) {
  const csq = kind === "csqtt", nm = csq ? csqttLineName : forkLabel, want = nm(b.sw.want), run = nm(b.sw.run);
  const why = b.st === "failed" ? (b.sw.failed.why || T("it did not start")) : "";
  return b.st === "switching"
    ? [T("Moving to {v1} on the node's next sync", { v1: want }), T("The server runs {v1} until the node moves it.", { v1: run })]
    : b.st === "blocked"
    ? [T("This node can't run {v1} — update the node", { v1: want }), T("This node can't run {v1}, so the server stays on {v2}. Update the node, or pick {v2}.", { v1: want, v2: run })]
    : [T("Switch to {v1} failed", { v1: want }), csq
      ? T("Switching to {v1} failed: {v2}. The server is back on {v3}. Restart the service to try again, or pick {v3} to stay there.", { v1: want, v2: why, v3: run })
      : foRoWhy(node)
      ? T("wdtt|Switching to {v1} failed on this copy: {v2}. It stays on {v3} and tries {v1} again when a new build is published.", { v1: want, v2: why, v3: run })
      : T("wdtt|Switching to {v1} failed: {v2}. The server is back on {v3}. Restart the service to try again, or pick {v3} to stay there.", { v1: want, v2: why, v3: run })];
}
// The badge itself. A mark is an icon inside it (the operator's pick, 2026-12-15: variant 3): a clock while switching, a warning
// when it failed or the node must be updated. Its words are the tooltip and — a phone has no hover — a tap's sheet.
export function ServerForkTag({ kind, node, iface }) {
  const b = forkBadge(kind, node, iface);
  if (!b.st) return html`<${ForkTag} fork=${b.fork} suffix=${b.suffix}/>`;
  const [head, body] = forkMarkWords(kind, node, b);
  return html`<${ForkTag} fork=${b.fork} suffix=${b.suffix} mark=${b.st === "switching" ? "clock" : "warn"} title=${head}
    onOpen=${() => openConfirm({ title: head, body, warn: b.st !== "switching", confirmLabel: T("Close") })}/>`;
}
// The fork a csqtt server runs: amurcanov's csqtt (its Version picks 2.1 / 2.5) or a fork with a fixed line (MRTT). It sets
// the same `line` the Version does — users and passwords kept, the switch confirmed first; leaving MRTT lands on 2.5
// (a new csqtt server's line). Shown while more than one csqtt fork is on offer, or the server runs another than the first.
export function CsqttForkField({ node, value, onChange }) {
  const cur = csqttForkOfLine(value);
  const forks = enabledTurnForks(cur).filter(f => f.kind === "csqtt");
  if (forks.length < 2) return null;
  const can = csqttNodeLines(node);
  const opts = forkOpts(forks, f => f.id !== cur && f.line && !can.includes(f.line) ? T("Update this node to run {v1}.", { v1: csqttLineName(f.line) }) : "");
  return html`<div class="field"><label>${T("Server fork")}</label>
    <${Dropdown} value=${cur} onChange=${id => onChange(csqttForkLine(id) || (id === cur ? value : "2.5"))} options=${opts} ariaLabel=${T("Server fork")}/></div>`;
}
// `lines`: the versions offered — every one the panel serves (Store.csqttLines) unless the sheet passes its own (the create
// sheet: no 2.1 for a new server). One version to pick = no field (the operator, 2026-12-16: «if it's just 1 — remove it»): a
// create sheet shows none, and a node too old for that version is named by the save's refusal (node_too_old).
export function CsqttVersionField({ node, value, onChange, lines }) {
  if (csqttFixedLines().includes(value)) return null;   // a fork with its own line (MRTT) has no Version to pick
  if (!csqttLinesOn() && value === CSQTT_DEFAULT_LINE) return null;
  const can = csqttNodeLines(node);
  const offer = lines || Store.csqttLines || [];
  const ids = offer.includes(value) ? offer : [...offer, value];
  if (ids.length < 2) return null;
  const opts = ids.map(id => ({ value: id, label: csqttLineName(id),
    ...(id !== value && !can.includes(id) ? { refuse: T("Update this node to run {v1}.", { v1: csqttLineName(id) }) } : {}) }));
  const old = !can.some(l => l !== CSQTT_DEFAULT_LINE);
  return html`<div class="field"><label>${T("Version")}</label>
    <${Dropdown} value=${value} onChange=${onChange} options=${opts} ariaLabel=${T("Version")}/>
    <div class="hint">${old ? T("Update this node to run another csqtt version.") : csqttLineNote(value)}</div></div>`;
}
// App routing is every line's but 2.1's — as the panel stores it (/api/csqtt/set drops the rule on 2.1). Saving a server
// onto a line without it, where no switch confirmation runs (that line already runs), asks first: the rule is dropped.
export const csqttArLine = line => (line || CSQTT_DEFAULT_LINE) !== CSQTT_DEFAULT_LINE;
export const csqttArDropAsk = (cfg, line) => !csqttArLine(line) && !!(cfg && (cfg.app_routing || (cfg.app_routing_except || []).length));
// Ask before a switch: the server restarts, its devices keep their passwords, and each needs the new line's app.
function confirmCsqttSwitch(node, iface, cfg, from, to, onConfirm) {
  const n = ghostPeers(node, iface).length;
  const arOn = csqttArDropAsk(cfg, CSQTT_DEFAULT_LINE);
  // A stopped server moves at once and unchecked (the node starts nothing to check): no promise of a way back (WDTT's twin)
  const stopped = !!(cfg && cfg.stopped);
  const own = csqttOwnerSwitchNote(node, iface, cfg || {}, from || CSQTT_DEFAULT_LINE, to || CSQTT_DEFAULT_LINE, csqttLineName(to));   // what the owner set that only csqtt 2.6.1 keeps to
  const ownNote = own ? html`<p class="hint">${own}</p>` : null;
  const lineNote = !csqttArLine(to) ? (arOn ? html`<p class="hint">${T("Its App routing is removed: {v1} has none.", { v1: csqttLineName(to) })}</p>` : null)
    : !n || to !== "mrtt" ? null : html`<p class="hint">${T("The iPhone app (Anton48) does not connect to {v1}: iPhone users lose access until you switch back.", { v1: csqttLineName(to) })}</p>`;
  pushModal(html`<${ConfirmSheet} title=${T("Switch to {v1}?", { v1: csqttLineName(to) })} confirmLabel=${T("Switch to {v1}", { v1: csqttLineName(to) })} warn=${true}
    body=${stopped ? T("The server is stopped: it moves to {v1} now and starts on {v1} when you start it. Nothing checks {v1} before then.", { v1: csqttLineName(to) })
      : n && to === "mrtt" ? T("The server restarts on MRTT. Passwords stay the same for its {v1}, but each needs an MRTT app (the MRTT app or RawlineMobile on Android, Rawline on a computer) and a new link. If MRTT won't start, the node puts the server back on {v2} by itself.", { v1: plural(n, "device"), v2: csqttLineName(from) })
      : n && from === "mrtt" ? T("The server restarts on {v1}. Passwords stay the same for its {v2}, but each needs an app for {v1} and a new link: the MRTT app cannot connect to it. If {v1} won't start, the node puts the server back on MRTT by itself.", { v1: csqttLineName(to), v2: plural(n, "device") })
      : n ? T("The server restarts on {v1}. Passwords stay the same for its {v2}, but each needs an app for {v1} and a new link: the {v3} link does not connect to it. If {v1} won't start, the node puts the server back on {v3} by itself.", { v1: csqttLineName(to), v2: plural(n, "device"), v3: csqttLineName(from) })
      : T("The server restarts on {v1}. If it won't start, the node puts the server back on {v2} by itself.", { v1: csqttLineName(to), v2: csqttLineName(from) })}
    note=${stopped && n ? html`<p class="hint">${to === "mrtt" ? T("Passwords stay the same for its {v1}, but each needs an MRTT app (the MRTT app or RawlineMobile on Android, Rawline on a computer) and a new link.", { v1: plural(n, "device") })
      : from === "mrtt" ? T("Passwords stay the same for its {v1}, but each needs an app for {v2} and a new link: the MRTT app cannot connect to it.", { v1: plural(n, "device"), v2: csqttLineName(to) })
      : T("Passwords stay the same for its {v1}, but each needs an app for {v2} and a new link.", { v1: plural(n, "device"), v2: csqttLineName(to) })}</p>${lineNote}${ownNote}` : lineNote || ownNote ? html`${lineNote}${ownNote}` : null}
    onConfirm=${onConfirm}/>`);
}
// The questions a version change asks before `go` saves it — one place for both sheets that offer the Version (the
// csqtt-proxy modal and the csqtt interface sheet). A switch away from what runs asks first; going back to the 2.1 that
// already runs restarts nothing, and asks only when the App routing it cannot keep would go. False = nothing to ask.
// `sw` is the switch state the sheet shows (csqttSwitchState), so the question is about what the operator is looking at;
// `cfg` is the record as the save leaves it (the csqtt interface sheet's App routing draft over the stored one).
export function askCsqttLine(sw, node, iface, cfg, line, go) {
  if (line !== sw.run) { confirmCsqttSwitch(node, iface, cfg, sw.run, line, go); return true; }
  if (csqttArDropAsk(cfg, line)) {
    pushModal(html`<${ConfirmSheet} title=${T("Remove App routing?")} confirmLabel=${T("Remove and save")} warn=${true}
      body=${T("Its App routing is removed: {v1} has none.", { v1: csqttLineName(line) })} onConfirm=${go}/>`);
    return true;
  }
  return false;
}
// The Version a sheet edits. Only what the operator PICKED is held: untouched, the field follows the record as the poll
// moves it (another tab, an adopt), and only a pick that differs from the record is a change to send. Holding the value
// the sheet opened with instead either sent it back over a newer record or kept showing a version the server no longer
// runs. `pick` = a pick handed over from the sheet this one was opened from.
// Choosing the version the record already says is no pick at all (the selected row clicked again, or a pick taken back):
// held, it would read as a change the moment the record moved, and send the old version back over it.
export const csqttPickState = (picked, cfg) => { const cur = csqttLineOf(cfg), line = picked || cur; return { line, lineDirty: line !== cur }; };
export const csqttPickOf = (v, cfg) => (v && v !== csqttLineOf(cfg) ? v : null);
export function useCsqttPick(cfg, pick) {
  const [picked, setPicked] = useState(() => csqttPickOf(pick, cfg));
  return { ...csqttPickState(picked, cfg), setLine: v => setPicked(csqttPickOf(v, cfg)) };
}
// What the node said about the last switch — shown under the Version while nothing new is picked.
export const CsqttLineNotices = ({ sw, dirty }) => dirty ? null : html`
  ${sw.blocked ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("This node can't run {v1}, so the server stays on {v2}. Update the node, or pick {v2}.", { v1: csqttLineName(sw.want), v2: csqttLineName(sw.run) })}</span></div>` : null}
  ${sw.failed ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Switching to {v1} failed: {v2}. The server is back on {v3}. Restart the service to try again, or pick {v3} to stay there.", { v1: csqttLineName(sw.want), v2: sw.failed.why || T("it did not start"), v3: csqttLineName(sw.run) })}</span></div>` : null}`;

export function CsqttInstanceBody({ node, snap, saveRef, setBusy, setMsg, fail }) {
  const used = (() => {
    const ifaces = new Set(), subs = new Set(), ports = new Set();
    Object.entries(snap.interfaces || {}).forEach(([n, b]) => { const p = parseInt((b.meta || {}).listen_port, 10); if (p) ports.add(p); });
    (snap.turn_proxies || []).forEach(tp => { const p = parseInt(String(tp.listen || "").split(":").pop(), 10); if (p) ports.add(p); });
    (snap.wdtt || []).forEach(w => { if (!w) return; if (w.wg_addr) subs.add(String(w.wg_addr).split("/")[0].split(".").slice(0, 3).join(".")); const lp = parseInt(String(w.listen || "").split(":").pop(), 10); if (lp) ports.add(lp); });
    (snap.csqtt || []).forEach(c => { if (!c) return; if (c.iface) ifaces.add(c.iface); if (c.tun_addr) subs.add(String(c.tun_addr).split("/")[0].split(".").slice(0, 3).join(".")); const lp = parseInt(String(c.listen || "").split(":").pop(), 10); if (lp) ports.add(lp); });
    return { ifaces, subs, ports };
  })();
  const nextIface = (() => { for (let i = 0; i < 1000; i++) if (!used.ifaces.has("csqtt" + i)) return "csqtt" + i; return "csqtt0"; })();
  const nextSubnet = (() => { for (let i = 66; i < 230; i++) { const b = "10.66." + i; if (!used.subs.has(b)) return b + ".1/24"; } return "10.66.67.1/24"; })();
  const [iface, setIface] = useState(nextIface);
  const [subnet, setSubnet] = useState(nextSubnet);
  const [adv, setAdv] = useState(false);
  const [guardNew, setGuardNew] = useState({ lock: true, dtls: true });   // a new server: both protections on (operator, 2026-12-15)
  const [line, setLine] = useState(CSQTT_CREATE_LINE);   // a new server is never 2.1 (item 28; the operator, 2026-12-15: «stop offering 2.1 for creation»)
  saveRef.current = async (lhost, lport, pin, auto) => {
    const _ne = turnIfaceNameError(node, iface, "csqtt"); if (_ne) return fail(_ne);
    if (!/^\d{1,3}(\.\d{1,3}){3}\/24$/.test(subnet.trim())) return fail(T("Subnet must be an IPv4 /24 CIDR (e.g. 10.66.67.1/24)."));
    setBusy(true); setMsg({ k: "work", t: T("creating csqtt server… (the node installs it on its next sync)") });
    const r = await api.csqttSet({ node, iface: iface.trim(), tun_addr: subnet.trim(), listen: lhost + ":" + lport, host_auto: !!auto, max_passwords: 500, stopped: false, ...(pin ? { bind_ip: pin } : {}), fork: csqttForkOfLine(line), line,
      ...(csqttForkLine(csqttForkOfLine(line)) || (guardNew.lock && guardNew.dtls) ? {} : { ice_lock: guardNew.lock, dtls_only: guardNew.dtls }) });
    if (!r.ok) return fail(srvText(r) || T("Request failed."));
    closeModal(); Store.apply(); await Store.poll();
    toast(T("csqtt server requested — the node installs it on its next sync. Add its devices on the Devices tab."), "ok");
  };
  return html`<${Fragment}>
    <div class="field"><label>${T("Serves")}</label>
      <div class="selwrap" style="display:flex;align-items:center;justify-content:space-between;opacity:.9">
        <span>${T("Built-in raw-IP tunnel")}</span>
        <span class="mono faint">${iface} · ${subnet}</span>
      </div>
      <div class="hint">${T("csqtt owns its own raw-IP TUN interface — devices attach to it directly (no forwards-to). It mints each device's address on connect; add + manage its devices on the Devices tab.")}</div>
    </div>
    <${CsqttForkField} node=${node} value=${line} onChange=${setLine}/>
    <${CsqttVersionField} node=${node} value=${line} onChange=${setLine} lines=${(Store.csqttLines || []).filter(l => l !== CSQTT_DEFAULT_LINE)}/>
    ${line === "mrtt" || !csqttCreates26(node) ? null : html`<div class="seclabel">${T("Scanner protection")}</div>
      <${CsqttGuardFields} create=${true} lock=${guardNew.lock} dtls=${guardNew.dtls} setLock=${v => setGuardNew(g => ({ ...g, lock: v }))} setDtls=${v => setGuardNew(g => ({ ...g, dtls: v }))}/>`}
    <${Disclosure} title=${T("Advanced — built-in interface")} open=${adv} onToggle=${() => setAdv(a => !a)}>
      <div class="field"><label>${T("col|Interface")}</label><input value=${iface} onInput=${e => setIface(e.target.value)} placeholder="csqtt1" autocomplete="off"/></div>
      <div class="field"><label>${T("Tunnel subnet")}</label><input value=${subnet} onInput=${e => setSubnet(e.target.value)} placeholder="10.66.67.1/24" autocomplete="off"/>
        <div class="hint">${T("Auto-assigned to avoid collisions with this node's other servers, interfaces, and ports. /24 only.")}</div></div>
    <//>
  <//>`;
}

export function CsqttCard({ node, c, reorder }) {
  const active = c.active === "active";
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const work = workTag(nrec);
  const nblocked = nodeStale(node) || inProc(nrec.proc_status);
  const rid = "csqtt:" + c.iface;
  const it = reorder ? reorder.item(rid) : null;
  const _op = Store.ifaceOp[node + "|" + c.iface];
  const _opTag = opTag(node + "|" + c.iface);
  const deleting = !!Store.ifaceGone[node + "|" + c.iface];
  const cstopped = !!((nrec.csqtt_cfg || {})[c.iface] || {}).stopped;   // operator-stopped, same as the WDTT card
  const sw = csqttSwitchState(node, c.iface);
  const dl = cstopped ? undefined : fetchOf(nrec, c.iface);
  const tag = deleting ? html`<${StatusTag} cls="tg-del" icon="clock" label="deleting" title=${T("The node tears it down on its next sync")}/>`
    : work ? work
    : _opTag ? _opTag
    : sw.failed ? html`<${StatusTag} cls="tg tg-warn" icon="warn" label=${T("tag|switch failed")} title=${T("Switch to {v1} failed", { v1: csqttLineName(sw.want) })} msg=${sw.failed.why || ""}/>`
    : sw.blocked ? html`<${StatusTag} cls="tg tg-warn" icon="warn" label=${T("tag|update node")} title=${T("This node can't run {v1} — update the node", { v1: csqttLineName(sw.want) })}/>`
    : dl !== undefined ? html`<${FetchTag} f=${dl} fresh=${!active} own=${startErr(nrec, c.iface)}/>`
    : sw.switching ? html`<${StatusTag} cls="tg tg-pending" icon="clock" label=${T("tag|switching")} title=${T("Moving to {v1} on the node's next sync", { v1: csqttLineName(sw.want) })}/>`
    : active ? null
    : cstopped ? html`<span class="tg-off" title=${T("Stopped from the panel — open to Start it")}><${Ic} i="stop"/>${T("tag|stopped")}</span>`
    : startErr(nrec, c.iface) ? html`<${StatusTag} cls="tg-busy del" icon="warn" label=${T("tag|failed")} msg=${startErr(nrec, c.iface)} title=${T("Command failed on the node")}/>`
    : html`<${StatusTag} cls="tg tg-pending" icon="clock" label="starting" title=${T("Installing / starting on the node")}/>`;
  const _opBusy = _op && _op.phase === "busy";
  const cdim = deleting || (!active && !nrec.work) || _opBusy;
  const roWhy = foRoWhy(node);   // a failover node's copy (§12.5), as the WDTT card
  const canOpen = !_opBusy && !nblocked && !deleting;   // on B it opens read-only
  return html`<div class=${"ifcard tp" + (canOpen ? " clickable" : "") + (cdim ? " down" : "") + (nblocked || work || roWhy ? " locked" : "") + (it ? it.cls : "")} title=${roWhy || null} data-rid=${it ? it.rid : null} onClick=${() => { if (!canOpen) return; openModal(html`<${CsqttManageSheet} node=${node} c=${c}/>`); }}>
    <div class="ifcard-top">${reorder ? html`<span class="drag-grip" title=${T("Drag to reorder")} onClick=${e => e.stopPropagation()} ...${reorder.grip(rid)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>` : null}
      <span class="iftype csqtt">CSQTT</span>
      <span class="ifname">${shownTitle("c|" + node + "|" + c.iface, (((nrec.csqtt_cfg || {})[c.iface] || {}).title || "").trim()) || c.iface}</span><span class="grow"></span>
      ${(() => { const conn = wdttConnRows(node, c.iface); if (!conn.length) return null;
        const s = selfStreams("csqtt", node, c, conn);  // live streams, from this server's own report (card 7)
        return html`<${OnlPop} peer title=${T("Connected to this csqtt server")} cls="ifc-conn" rows=${s ? s.rows : conn} count=${conn.length} st=${s ? s.st : undefined} trigger=${cnt => html`<b class="oncount on">${cnt}</b>`}/>`; })()}
      ${tag}
    </div>
    <div class="ifcard-rows">
      <div class="ifrow"><span class="l">${T("CSQTT fork")}</span><span class="r">${(b => forkLabel(b.fork) + b.suffix)(forkBadge("csqtt", node, c.iface))}</span></div>
      <div class="ifrow"><span class="l">${T("Listen")}</span><span class="r addr">${c.listen || "—"}</span></div>
      ${csqttGuardRow(c)}
      <div class="ifrow"><span class="l">${T("Forwards to")}</span><span class="r"><a class="tg tg-csqtt" href=${"#/node/" + encodeURIComponent(node) + "/" + encodeURIComponent(c.iface)} onClick=${e => e.stopPropagation()}>${c.iface}</a></span></div>
    </div></div>`;
}

export function CsqttManageSheet({ node, c: c0 }) {
  useStore();
  const iface = c0.iface;
  const c = ((Store.stats[node] || {}).csqtt || []).filter(Boolean).find(x => x.iface === iface) || c0;
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const cfg = (nrec.csqtt_cfg || {})[iface] || {};
  const [title, setTitle] = useState(shownTitle("c|" + node + "|" + iface, (cfg.title || "").trim()));
  const [params, setParams] = useState((cfg.params || "").trim());
  const [srvOpen, setSrvOpen] = useState(false);
  const blocked = (Store.recon.nodeStatus[node] !== "live") || inProc(nrec.proc_status);
  const roWhy = foRoWhy(node);   // a failover node's copy (§12.5): shown, its diagnostics B's own, edited on its primary
  const notup = c.active !== "active";
  const ips = ipChoices(nrec);
  const oldListen = cfg.listen || c.listen || "";
  const lhost = oldListen.includes(":") ? oldListen.slice(0, oldListen.lastIndexOf(":")) : oldListen;
  const lport = oldListen.includes(":") ? oldListen.slice(oldListen.lastIndexOf(":") + 1) : "";
  // ⚠️ `0.0.0.0` is a REAL stored value, not "unset". Discarding it here made the editor open on the
  // node's own IP while the record held the wildcard — so a form that looked untouched would, on Save,
  // silently re-pin the bind to an address §1.5 had deliberately reset after a migration. It selects
  // Custom with the wildcard in the field, which is what the record actually says.
  const initHost = lhost || "";
  const wasAuto = !!cfg.host_auto;
  const [hostSel, setHostSel] = useState(wasAuto ? HOST_AUTO : initHost ? (ips.includes(initHost) ? initHost : "__custom__") : (ips[0] || "__custom__"));
  const isAuto = hostSel === HOST_AUTO;
  const [hostCustom, setHostCustom] = useState(initHost && !ips.includes(initHost) ? initHost : "");
  const hostVal = isAuto && wasAuto ? lhost : turnHostVal(node, hostSel, hostCustom);   // still Auto: the saved address stands until the panel moves it
  const pinCur = cfg.bind_ip || c.bind_ip || "";
  const [pin, setPin] = useState(pinCur);   // Listen on ("" = Auto)
  const lst = useListenState(node, hostVal, lhost, c.bind, pin);   // see WdttManageSheet
  const [port, setPort] = useState(lport || "");
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);   // sheetSend holds Save while it sends (q189 F22)
  const newListen = (hostVal.trim() || "0.0.0.0") + ":" + (port.trim() || "46000");
  const endpointDirty = !!oldListen && newListen !== oldListen;
  const titleDirty = title.trim() !== (cfg.title || "").trim();
  const paramsDirty = params.trim() !== (cfg.params || "").trim();
  const autoDirty = isAuto !== wasAuto;   // the same address, now followed (or no longer): nothing to re-issue
  const pinDirty = pin !== pinCur;
  const { line, setLine, lineDirty } = useCsqttPick(cfg);   // the csqtt version — a switch, confirmed before it goes
  const sw = csqttSwitchState(node, iface);
  const g = useCsqttGuard(cfg);                              // the two protections and «Calls» (csqtt-guard.js)
  const gHere = csqttGuardShown(c);                         // a server that runs csqtt 2.6+
  const anyDirty = autoDirty || endpointDirty || titleDirty || paramsDirty || pinDirty || lineDirty || (gHere && g.dirty);   // csqtt IS a raw-IP tunnel — no RAW toggle here
  const wperr = portErrMsg(node, port, [lport]);
  const doSave = async () => {
    // sent before the sheet closes (q189 SPA-3): a refusal stays here, in the panel's words, with every edit kept
    const r = await sheetSend(() => mcSend(b => api.csqttSet(b), { node, iface, listen: newListen, host_auto: isAuto, title: title.trim(), params: params.trim(), block: cfg.block || [], ...(pinDirty ? { bind_ip: pin } : {}), ...(lineDirty ? { line, fork: csqttForkOfLine(line) } : {}), ...(gHere ? g.body : {}), ...egressBody(egressInit(cfg)) }),   // Listen on: as WdttManageSheet's
      errMsg(setMsg), setBusy);
    if (!r.ok) return;
    Store.ifaceOp[node + "|" + iface] = { verb: "apply", phase: "busy", started: Date.now() }; Store.apply(); closeAllModals();
    reportDropped(r); Store.poll();   // §5.4
  };
  const go = () => { closeModal(); return doSave(); };   // from a question: it closes before the save goes, so mcSend's own question, a «no» and a refusal land on this sheet
  // The protections' question comes first (csqtt-guard.js; nothing to ask = straight on), then the sheet's own questions.
  const save = () => askCsqttGuard(node, iface, g.was, gHere ? g.now : g.was, saveRest);
  const saveRest = async () => {
    if (port.trim() && !/^\d+$/.test(port.trim())) return setMsg({ k: "err", t: T("Listen port must be a number.") });
    // A version switch asks first, and carries any other change with it. Going back to what already runs (a switch
    // that failed, or one not landed yet) needs no question: nothing restarts that is not already restarting.
    const askEndpoint = () => pushModal(html`<${ConfirmSheet} title=${T("Change the endpoint or port?")} confirmLabel=${T("Apply change")} warn=${true}
        body=${T("This rewrites every device's link — the endpoint and DTLS port are part of it. Existing users must re-import from their subscription page. The server key and devices are kept; the server briefly reconnects.")} onConfirm=${go}/>`);
    // the version's question closes before the endpoint's opens (as save2 of WdttManageSheet): Cancel or a refusal lands on this sheet
    if (lineDirty && askCsqttLine(sw, node, iface, cfg, line, endpointDirty ? () => { closeModal(); askEndpoint(); } : go)) return;
    if (endpointDirty) { askEndpoint(); return; }
    if (lineDirty) { doSave(); return; }
    if (paramsDirty || pinDirty || autoDirty || (gHere && g.dirty)) { doSave(); return; }
    const r = await sheetSend(() => api.csqttSet({ node, iface, listen: oldListen, host_auto: !!cfg.host_auto, title: title.trim(), params: params.trim(), block: cfg.block || [], ...egressBody(egressInit(cfg)) }),
      errMsg(setMsg), setBusy);   // title-only, sent before the sheet closes (SPA-3)
    if (!r.ok) return;
    pushOptTitle("c|" + node + "|" + iface, title.trim());
    closeModal(); Store.poll(); reportDropped(r); toast(T("Title saved."), "ok");   // §5.4: a title-only save re-posts the routing block, so it can drop too
  };
  const control = (verb, icon, label, title) => roWhy ? null : html`<button class="btn btn-ghost" style="margin-left:8px" disabled=${blocked} title=${title} onClick=${() => { startOrRestartCsqtt(node, iface, verb); closeModal(); }}><${Ic} i=${icon}/> ${label}</button>`;
  const cfork = csqttForkOfLine(csqttRunLine(node, iface));   // the fork it runs (MRTT's panel is its own)
  const gear = html`<button class="iconbtn sheet-verset" title=${T("Version, rollback & server defaults for {v1}", { v1: forkPickLabel(cfork) })} onClick=${() => openServerDefaults(cfork)}><${Ic} i="gear"/></button>`;
  const extras = c.service ? html`<${ProxyDropsHeader} node=${node} svc=${c.service}/><${TurnIpsHeader} node=${node} svc=${c.service}/>` : null;
  const mh = isMobile() ? mTurnHead("CSQTT", title.trim() || iface, "csqtt", c.version, gear, extras) : null;
  return html`<${Sheet}
    title=${mh ? mh.title : html`${T("csqtt-proxy")} · ${(title.trim() || iface)}${c.version ? html` <span class="sheet-ver">${c.version}</span>` : ""}${gear}`}
    width=${664}
    headExtra=${mh ? mh.headExtra : extras}
    noGuard=${!!roWhy}
    foot=${footRow({ left: html`<${Fragment}>
        ${roWhy ? null : html`<button class="btn btn-ghost danger" onClick=${() => openModal(html`<${CsqttDeleteSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button>`}
        ${notup ? control("start", "play", (isMobile() ? T("rowact|Start") : T("Start service")), T("Bring this csqtt server up on the node"))
          : html`<${Fragment}>${control("stop", "stop", (isMobile() ? T("rowact|Stop") : T("Stop service")), T("Take this csqtt server down (stays down until started)"))}${control("restart", "refresh", (isMobile() ? T("rowact|Restart") : T("Restart service")), T("Bounce this csqtt server on the node"))}<//>`}
      <//>`, onCancel: closeModal, ...(roWhy ? { cancelLabel: T("Close") } : { disabled: busy || !anyDirty || !!wperr, onAction: save, action: T("Save") }) })}>
    ${roWhy ? html`<div class="notice" style="margin-bottom:12px"><${Ic} i="info"/><span>${roWhy}</span></div>` : null}
    <${IfaceThroughput} node=${node} iface=${iface}/>
    <div class="iface-intro" style="margin-top:10px"><div>${T("Changing the endpoint or port rewrites the unit's ExecStart on the node and restarts it — every device's link is re-issued.")}</div></div>
    <div class="field"><label>${T("col|Title")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input value=${title} onInput=${e => setTitle(e.target.value)} placeholder=${iface} autocomplete="off"/></div>
    <div class="row2">
      <div class="field"><label>${T("Endpoint host / IP")}</label><${IpPicker} auto=${turnAutoLabel()} ips=${ips} sel=${hostSel} setSel=${setHostSel} custom=${hostCustom} setCustom=${setHostCustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/><${ListenHint} st=${lst} auto=${isAuto && { host: hostVal }} fallback=${turnDialFallback(node)}/></div>
      <div class="field"><label>${T("Listen port")}</label><input class=${wperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder="46000"/>${wperr ? html`<div class="hint err">${wperr}</div>` : html`<div class="hint">${T("DTLS listen (outside)")}</div>`}</div>
    </div>
    <${ListenOnField} node=${node} value=${pin} onChange=${setPin}/>
    <${ListenNotice} st=${lst} auto=${isAuto && node}/>
    <${CsqttForkField} node=${node} value=${line} onChange=${setLine}/>
    <${CsqttVersionField} node=${node} value=${line} onChange=${setLine}/>
    <${CsqttLineNotices} sw=${sw} dirty=${lineDirty}/>
    ${/* here folded, and whole in the interface sheet's Advanced (the operator, 2026-12-15: «B and C both») */""}
    ${gHere ? html`<${Disclosure} title=${T("Scanner protection and calls")} summary=${guardSummary(g)} open=${g.open} onToggle=${() => g.setOpen(o => !o)}>
      ${guardFields(node, iface, g)}<${CsqttCallsField} value=${g.calls} onChange=${g.setCalls}/>${callsMore(node, iface, g, c)}<//>` : null}
    <div class="field"><label>${T("Forwards to")}</label><div class="ro-field ro-act"><span class="mono">${iface} · ${c.tun_addr || "raw TUN"}</span> <span class="faint ro-note" title=${T("— self-contained (its own raw-IP tunnel)")}>${T("— self-contained (its own raw-IP tunnel)")}</span><button class="btn btn-mini" disabled=${blocked || !!roWhy} title=${roWhy || T("Egress, routing & filters")} onClick=${() => pushModal(html`<${EditCsqttSheet} node=${node} iface=${iface} pick=${lineDirty ? line : null} gpick=${gHere && g.dirty ? g.draft : null}/>`)}><${Ic} i="pencil"/> ${T("Edit interface")}</button></div></div>
    ${/* MRTT takes no extra flags (the operator, 2026-12-06): the node never passes them to it; csqtt's stay stored */""}
    ${line === "mrtt" ? null : html`<${Disclosure} title=${T("Server parameters")} summary=${html`<span class="faint">${T("tag|advanced")}</span>`} open=${srvOpen} onToggle=${() => setSrvOpen(o => !o)}>
      <p class="hint" style="margin:0 0 12px">${T("Extra command-line flags for this csqtt server. It's self-contained — its real config lives per interface — so there's little here beyond advanced flags.")}</p>
      <${TurnServerFields} schema=${[]} vals=${{}} setV=${() => {}} extra=${params} setExtra=${setParams} template=${false} wdtt=${true} noHint=${true}/>
    <//>`}
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

export function CsqttDeleteSheet({ node, iface }) {
  const phrase = T("DELETE {v1}", { v1: iface });   // same gate as the other destructive deletes
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  const del = async () => {
    setBusy(true); setMsg({ k: "work", t: "removing…" });
    const r = await api.csqttDelete({ node, iface });
    if (!r.ok) { setBusy(false); return setMsg({ k: "err", t: srvText(r) || T("Request failed.") }); }
    Store.ifaceGone[node + "|" + iface] = { at: Date.now(), type: "csqtt" };
    closeAllModals(); Store.apply(); await Store.poll();
    toast(T("csqtt server removed — the node tears it down on its next sync."), "ok");
  };
  return html`<${Sheet} title=${T("Delete csqtt server · {v1}", { v1: iface })}
    foot=${footRow({ onCancel: closeModal, danger: true, disabled: busy || confirm !== phrase, onAction: del, action: T("Delete server") })}>
    <div class="notice warn"><${Ic} i="shield"/><span>${Trich("This removes the *{iface}* csqtt server and *unassigns + deletes* every device on it — its credential is a password on this server, so it means nothing once the server is gone. Type *{iface}* to confirm.", { iface })}</span></div>
    <div class="field"><label>${typeToConfirm(phrase)}</label><input autofocus value=${confirm} onInput=${e => setConfirm(e.target.value)} placeholder=${phrase} autocomplete="off" spellcheck="false"/></div>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

// ── csqtt 2.5 App routing (docs/CSQTT-APP-ROUTING-PLAN.md) — one rule for every user of the server, which the server
// hands each user's CSQTT app when it connects. "direct" = what is listed bypasses the tunnel; "tunnel" = only what is
// listed uses it. The lists are edited as text, one entry a line; the panel validates and normalises them.
const AR_LINES = s => String(s || "").split(/[\s,;]+/).filter(Boolean);   // the app's list separators (the panel's too)
export const arInit = cfg => { const a = (cfg && cfg.app_routing) || {};
  return { apps_mode: a.apps_mode || "all", domains_mode: a.domains_mode || "direct", ips_mode: a.ips_mode || "direct",
           template_domains: !!a.template_domains, template_apps: !!a.template_apps, forced: !!a.forced,
           packages: (a.packages || []).join("\n"), domains: (a.domains || []).map(idnHost).join("\n"), ips: (a.ips || []).join("\n") }; };
export const arBody = a => ({ apps_mode: a.apps_mode, packages: AR_LINES(a.packages),   // "every app" ignores the list (panel)
  domains_mode: a.domains_mode, domains: AR_LINES(a.domains), template_domains: a.domains_mode === "direct" && !!a.template_domains,
  ips_mode: a.ips_mode, ips: AR_LINES(a.ips), ...(a.apps_mode === "except" && a.template_apps ? { template_apps: true } : {}),
  ...(a.forced && arOn(a).length ? { forced: true } : {}) });        // as the panel stores it
const AR_ANY = s => /[^\s,;.*]/.test(s || "");                     // a list that names something (cheap, every render)
// `tpl` false: an MRTT server, which takes no built-in list (MRTT 1.3 has none; the node sends it off — the operator, 2026-12-04):
// the toggle is hidden and the summary does not count it. The stored value stays for a switch back to csqtt 2.5.
const arOn = (a, tpl = true) => { const on = [];                     // what a rule sets — none = no rule (the panel's reading)
  if (a.apps_mode === "only" || (a.apps_mode === "except" && AR_ANY(a.packages))) on.push(T("Apps"));
  if (a.apps_mode === "except" && a.template_apps) on.push(T("Russian apps"));   // the panel adds them on send: csqtt and MRTT
  if (AR_ANY(a.domains) || a.domains_mode === "tunnel") on.push(T("Domains"));
  if (tpl && a.domains_mode === "direct" && a.template_domains) on.push(T("built-in list"));
  if (AR_ANY(a.ips) || a.ips_mode === "tunnel") on.push(T("Addresses"));
  return on; };
const arSummary = (a, tpl = true) => { const on = arOn(a, tpl);
  if (!on.length) return html`<span class="faint">${T("val|none")}</span>`;
  return tpl && a.forced ? html`${on.join(", ")} · <b>${T("app rule|required")}</b>` : on.join(", "); };
// «Required rule» (csqtt 2.6.1, docs/OWNER-CONTROLS-PLAN.md §3): offered where the server can hold it (`why` empty), shown where it is set
// (it can be taken off anywhere). A rule that sets nothing has nothing to require.
function ArForced({ a, set, why }) {
  const any = arOn(a).length > 0, on = !!a.forced && any;
  if (why && !on) return null;
  return html`<div class="field guard-sw"><label class="toggle-row"><${Switch} on=${on} disabled=${!any} onChange=${set}/><span>${T("Required rule")}</span></label>
    <div class="hint">${why ? T("Set, but not in force on this server now.") : !any ? T("Fill in the rule above first.")
      : T("It holds whatever the user chooses: they can only add their own entries to these lists. Old apps take it as an ordinary rule.")}</div></div>`;
}
/** `why`: why this server can't hold a required rule, "" when it can. */
function AppRoutingFields({ value: a, onChange, tpl = true, why }) {
  const set = (k, v) => onChange({ ...a, [k]: v });
  const list = (k, ph, hint) => html`<textarea class="ta" rows="3" spellcheck="false" autocomplete="off" placeholder=${ph} style="margin-top:8px"
      value=${a[k]} onInput=${e => set(k, e.target.value)}></textarea><div class="hint">${hint}</div>`;
  const where = [{ value: "direct", label: T("These go direct") }, { value: "tunnel", label: T("Only these use the tunnel") }];
  return html`<div class="field"><label>${T("Apps")}</label>
      <${Dropdown} value=${a.apps_mode} onChange=${v => set("apps_mode", v)} ariaLabel=${T("Apps")} options=${[
        { value: "all", label: T("Every app uses the tunnel") }, { value: "except", label: T("Every app except these") },
        { value: "only", label: T("Only these apps") }]}/>
      ${a.apps_mode === "all" ? null : list("packages", "org.telegram.messenger", T("Android app IDs, one per line — the part after id= in the app's Google Play link."))}
      ${a.apps_mode === "except" ? html`<div style="display:flex;align-items:center;gap:10px;margin-top:8px">
        <${Switch} on=${!!a.template_apps} onChange=${v => set("template_apps", v)}/>
        <span title=${T("Apps that usually work better directly: Russian banks, maps, shops, government services.")}>${T("Also the built-in list of Russian apps (about 60 apps)")}</span></div>` : null}</div>
    <div class="field"><label>${T("Domains")}</label>
      <${Dropdown} value=${a.domains_mode} onChange=${v => set("domains_mode", v)} ariaLabel=${T("Domains")} options=${where}/>
      ${list("domains", "ya.ru\ngosuslugi.ru", T("One per line. Subdomains are included."))}
      ${tpl && a.domains_mode === "direct" ? html`<div style="display:flex;align-items:center;gap:10px;margin-top:8px">
        <${Switch} on=${a.template_domains} onChange=${v => set("template_domains", v)}/>
        <span>${T("Also the built-in list of Russian sites (about 500 domains)")}</span></div>` : null}</div>
    <div class="field"><label>${T("Addresses")}</label>
      <${Dropdown} value=${a.ips_mode} onChange=${v => set("ips_mode", v)} ariaLabel=${T("Addresses")} options=${where}/>
      ${list("ips", "149.154.160.0/20\n91.108.4.0-91.108.7.255", T("One IPv4 address, network or range (a-b) per line."))}</div>
    <${ArForced} a=${a} set=${v => set("forced", v)} why=${why}/>`;
}
const arWhy = (node, iface, tpl) => (tpl ? csqttOwnerWhy(node, iface) : "mrtt");   // MRTT has no required rules

// App routing EXCEPTIONS (docs/CSQTT-APP-ROUTING-WHO-PLAN.md): these people get their own rule, or none. The panel resolves
// them per password (a device's beats its user's, a user's a group's, the upper group a lower one), so the browser keeps no
// copy of that order: a row says whom it names and what it gives them, and the hint says how they win.
const AR_EXC_MAX = 20;                                               // the panel's cap
// What one exception's sheet stores: the kinds it names (an empty one left out), and null for "No App routing" — the panel
// sends the server's "no rule" for it; an own rule goes as the form reads (the panel validates it). An own rule that sets
// nothing IS no App routing (the panel stores it so), and the row says so from the start.
export const arxEntry = (sel, own, ar) => ({ who: Object.fromEntries(["users", "groups", "peers"].filter(k => (sel[k] || []).length).map(k => [k, sel[k]])),
  app_routing: own && arOn(ar).length ? arBody(ar) : null });
// …and the server's list as the save sends it: the rows in their order, without the sheet's own keys.
export const arxSend = ax => ax.map(({ who, app_routing }) => ({ who, app_routing }));
// Whom a row names, in words (its tooltip), and as the picker shows them: a group and a device with their icons. Nobody
// when every id it names is gone (the panel keeps such an entry, which applies to nobody, until it is removed).
const arxGone = e => e.k === "g" ? !Store.group(e.id) : e.k === "u" ? !Store.user(e.id) : !Store.peer(e.id);
const arxNobody = who => whoEntries(who || {}).every(arxGone);
const arxWho = who => namedFew(whoEntries(who || {}).map(whoEntryName));
const arxWhoRow = who => { const es = whoEntries(who || {});
  return html`${es.slice(0, 3).map((e, i) => html`${i ? ", " : ""}${e.k === "g" ? html`<${Ic} i="users"/>` : e.k === "p" ? html`<${Ic} i="device"/>` : null}${whoEntryName(e)}`)}${
    es.length > 3 ? html`<span class="faint"> ${T("and {n} more", { n: es.length - 3 })}</span>` : null}`; };
// MRTT's calls (js/mrtt-calls.js) use this list too: `rule` words a row's answer, `sheet` edits one, `hint` says how they win.
export function ArExceptions({ node, iface, value, onChange, tpl = true, rule, sheet, hint }) {
  const One = sheet || ArExceptionSheet;
  const rs = useReorder(value.map(e => e._id), ids => onChange(ids.map(id => value.find(e => e._id === id))), "y", { container: ".arx-list", card: ".arx-row" });
  const edit = e => pushModal(html`<${One} node=${node} iface=${iface} entry=${e} tpl=${tpl}
    onApply=${ne => onChange(e ? value.map(x => x._id === e._id ? { ...ne, _id: e._id } : x) : [...value, { ...ne, _id: newGid() }])}/>`);
  const snap = Store.stats[node];
  return html`<div class="field arx"><label>${T("Exceptions")}</label>
    ${value.length ? html`<div class="arx-list" ...${rs.container()}>${value.map((e, i) => { const it = rs.item(e._id), nobody = arxNobody(e.who);
      return html`<div key=${e._id} class=${"arx-row" + it.cls} data-rid=${it.rid}>
        <span class="drag-grip" title=${T("Drag to reorder")} ...${rs.grip(e._id)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>
        ${/* numbered: the order decides between groups, and the panel names a refused exception by its number */""}
        <span class=${"arx-who" + (nobody ? " none" : "")} title=${nobody ? "" : arxWho(e.who)}><span class="arx-n">${i + 1}.</span>${nobody
          ? T("nobody — they no longer exist") : arxWhoRow(e.who)}</span>
        <span class=${"arx-rule" + (rule || e.app_routing ? "" : " none")}>${rule ? rule(e) : e.app_routing
          ? html`${T("Own rule")}: ${arSummary(arInit({ app_routing: e.app_routing }), tpl)}` : T("No App routing")}</span>
        <button type="button" class="btn btn-ghost btn-mini" title=${T("Edit exception")} aria-label=${T("Edit exception")} onClick=${() => edit(e)}><${Ic} i="pencil"/></button>
        <button type="button" class="btn btn-ghost btn-mini" title=${T("Remove exception")} aria-label=${T("Remove exception")}
          onClick=${() => onChange(value.filter(x => x !== e))}><${Ic} i="x"/></button></div>`; })}</div>` : null}
    <button type="button" class="btn btn-ghost arx-add" disabled=${value.length >= AR_EXC_MAX}
      title=${value.length >= AR_EXC_MAX ? T("At most {v1} exceptions.", { v1: AR_EXC_MAX }) : ""} onClick=${() => edit(null)}><${Ic} i="plus"/>${T("Add exception")}</button>
    <div class="hint">${hint || T("Chosen people get their own rule, or none. A device's exception beats its user's, and a user's beats a group's; a person in two groups gets the upper one. Applies at each user's next connect.")}</div>
    ${value.length && !rule && snap && !snap.csqtt_ar_pw ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Exceptions need a node update — until then everyone gets the server rule.")}</span></div>` : null}
  </div>`;
}
// One exception: whom it names (the routing rules' picker, devices counted on this server) and what they get instead.
function ArExceptionSheet({ node, iface, entry, onApply, tpl = true }) {
  useStore();
  const [sel, setSel] = useState(() => canonWho((entry || {}).who || {}));
  const [own, setOwn] = useState(!!(entry && entry.app_routing));
  const [ar, setAr] = useState(() => arInit({ app_routing: entry && entry.app_routing }));
  // "Discard unsaved changes?" as Rule settings asks it: what changed is the key against the one it opened with (clicks
  // included); typing in the picker's search or filter alone changes nothing.
  const dirtyRef = useRef(false), closeRef = useRef(null), cleanRef = useRef(null), base = useRef(null);
  const key = JSON.stringify(arxEntry(sel, own, ar));   // what Apply would store: a flip to an Own rule that sets nothing is no change
  if (base.current === null) base.current = key;
  dirtyRef.current = key !== base.current;
  const typedOnly = () => { if (cleanRef.current) cleanRef.current(); };
  const here = peersOn(node, iface);
  const empty = !whoCount(sel);
  const apply = () => { if (empty) return;
    onApply(arxEntry(sel, own, ar)); dirtyRef.current = false; if (cleanRef.current) cleanRef.current(); closeModal(); };
  const cell = e => { const m = e.k === "g" ? (Store.group(e.id) || {}).users || [] : null;
    const n = here.filter(p => e.k === "p" ? p.id === e.id : e.k === "u" ? p.user_id === e.id : !!p.user_id && m.includes(p.user_id)).length;
    return html`<span class=${"netdev" + (n ? "" : " none")} title=${n ? T("{devices} on this server", { devices: plural(n, "device") }) : ""}>${n
      ? html`<span class="netdev-n ok">${n}</span>` : T("no device here")}</span>`; };
  return html`<${Sheet} title=${entry ? T("Edit exception") : T("Add exception")} width=${680} dirtyRef=${dirtyRef} closeRef=${closeRef} cleanRef=${cleanRef}
    foot=${footRow({ onCancel: () => (closeRef.current ? closeRef.current() : closeModal()), onAction: apply, action: T("Apply"), disabled: empty,
                     title: empty ? T("Choose at least one person, group or device.") : "" })}>
    <div class="field"><label>${T("For whom")}</label>
      <${WhoPicker} sel=${sel} setSel=${setSel} here=${here} cell=${cell} onTyped=${typedOnly} empty=${T("Choose at least one person, group or device.")}/></div>
    <div class="field"><label>${T("App routing")}</label>
      <div class="dpsw netsw-share" role="radiogroup" aria-label=${T("App routing")}>${[[false, T("No App routing")], [true, T("Own rule")]].map(([v, l]) => html`<button type="button" role="radio"
        aria-checked=${own === v} class=${own === v ? "on" : ""} onClick=${() => setOwn(v)}>${l}</button>`)}</div>
      <div class="hint">${own ? T("Used instead of the server's rule.") : T("Everything they send uses the tunnel, whatever the server's rule says.")}</div></div>
    ${own ? html`<${AppRoutingFields} value=${ar} onChange=${setAr} tpl=${tpl} why=${arWhy(node, iface, tpl)}/>` : null}
  <//>`;
}

// A sheet's draft of the two protections and «Calls» (absent in the record = off / «Own call»), judged against the record as
// the poll moves it. `from` = a draft handed over by the csqtt-proxy sheet that opened this one (its `pick` twin).
// Only what the operator changed here is held — useCsqttPick's rule (review F4): an untouched switch follows the record, so a
// change saved in another tab never reads as this sheet's, a save sends only the keys changed here, and a value set back to
// the record's is no change at all.
function useCsqttGuard(cfg, from) {
  const [held, setHeld] = useState(() => ({ ...(from || {}) }));   // {lock?, dtls?, calls?}
  const s = csqttGuardState(cfg, held);
  const set = k => v => setHeld(h => { const n = { ...h }; if (v === s.was[k]) delete n[k]; else n[k] = v; return n; });
  const [open, setOpen] = useState(false);
  return { ...s, now: { lock: s.lock, dtls: s.dtls }, setLock: set("lock"), setDtls: set("dtls"), setCalls: set("calls"), setProv: set("prov"), open, setOpen };
}
const guardFields = (node, iface, g) => html`<${CsqttGuardFields} node=${node} iface=${iface} lock=${g.lock} dtls=${g.dtls} was=${g.was} setLock=${g.setLock} setDtls=${g.setDtls}/>`;
// card calls: «Провайдер» (the sheet's draft, as «Calls») and the server's own VK / Dion accounts (given at once), after «Calls»
const callsMore = (node, iface, g, row) => html`<${CsqttProvField} value=${g.prov} onChange=${g.setProv} calls=${g.calls} row=${row}/><${CsqttAccounts} node=${node} iface=${iface} row=${row}/>`;
const guardSummary = g => (g.lock && g.dtls ? T("guard|on") : g.lock || g.dtls ? T("guard|partly") : T("guard|off"));

export function openEditCsqtt(node, iface) { openModal(html`<${EditCsqttSheet} node=${node} iface=${iface}/>`); }
// `pick` = a version picked and not yet saved in the csqtt-proxy sheet this one was opened from: it starts there, so a save
// here (which closes both sheets) carries it instead of dropping it.
export function EditCsqttSheet({ node, iface, pick, gpick }) {
  useStore();
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const cfg = (nrec.csqtt_cfg || {})[iface] || {};
  const c = ((Store.stats[node] || {}).csqtt || []).filter(Boolean).find(x => x.iface === iface) || {};
  const tunAddr = cfg.tun_addr || c.tun_addr || "";
  const [reach, setReach] = useState(cfg.reach || "user");   // device access (§10.6) — absent is "user"
  const oldListen = cfg.listen || c.listen || "";
  const emode = nrec.routing_mode || "kernel";
  const [eg, setEg] = useState(() => egressInit(cfg));
  const [blk, setBlk] = useState(() => [...(cfg.block || [])]);
  const [disc, setDisc] = useState({ routing: true, filters: false, advanced: !!gpick });   // a handed-over draft shows where it is
  const tog = k => setDisc(d => ({ ...d, [k]: !d[k] }));
  const dns = useTurnDns(cfg, c.fork || cfg.fork || "csqtt", c);   // Client DNS — see EditWdttSheet
  const [ar, setAr] = useState(() => arInit(cfg));                   // App routing — a 2.5 server's
  const [ax, setAx] = useState(() => (Array.isArray(cfg.app_routing_except) ? cfg.app_routing_except : []).map(e => ({ ...e, _id: newGid() })));   // …and its exceptions
  // The App routing fold is all clicks and child sheets, which the Sheet's own input listener never sees: its draft
  // against the one it opened with is the discard guard, and a save sends the rule and the list only when they changed —
  // re-sending them unchanged would put this tab's old copy back over another tab's newer one.
  const arKey = useRef(null), axKey = useRef(null), dirtyRef = useRef(false), closeRef = useRef(null);
  const arNow = JSON.stringify(arBody(ar)), axNow = JSON.stringify(arxSend(ax));
  if (arKey.current === null) { arKey.current = arNow; axKey.current = axNow; }
  const { line, setLine, lineDirty } = useCsqttPick(cfg, pick);   // the csqtt version, here too (operator, 2026-10-17)
  const [mc, setMc] = useState(() => mcInit(cfg, newGid));          // MRTT: who gets their calls from the server
  const mcKey = useRef(null), mcNow = JSON.stringify(mcBody(mc));
  if (mcKey.current === null) mcKey.current = mcNow;
  const g = useCsqttGuard(cfg, gpick);                     // starts from the csqtt-proxy sheet's unsaved draft, as `pick`
  const gHere = csqttGuardShown(c);
  const own = useCsqttOwner(cfg);                          // connections, old apps, binding (csqtt-owner.js)
  const ownHere = lineDirty ? line === "2.5" : cfg.line === "2.5" || (c || {}).line === "2.5";   // asked for, or still running
  const ownDirty = ownHere && own.dirty && (own.offOnly || !csqttOwnerWhy(node, iface));
  const cs = useCsqttClientSet(cfg);                       // the settings the owner fixes for every client, by the same rules
  const csDirty = ownHere && cs.dirty && (cs.offOnly || !csqttOwnerWhy(node, iface));
  // The sheet's other click-only edits — the egress mode, the Block traffic toggles, Device access, the version — are
  // judged the same way: against what the sheet opened with, so a flip and a flip back asks nothing.
  // `blk` as a SET: the Block toggles re-append an id, so a flip and a flip back reordered it and Cancel asked (F19)
  const clickKey = useRef(null), clickNow = JSON.stringify([reach, egressBody(eg), [...(blk || [])].sort()]);
  if (clickKey.current === null) clickKey.current = clickNow;
  dirtyRef.current = arNow !== arKey.current || axNow !== axKey.current || ownDirty || csDirty || clickNow !== clickKey.current || !!lineDirty || (gHere && g.dirty) || mcNow !== mcKey.current;
  const sw = csqttSwitchState(node, iface);
  const is25 = csqttArLine(lineDirty ? line : cfg.line);              // the line it will run: App routing follows a switch
  const onMrtt = (lineDirty ? line : cfg.line) === "mrtt";            // MRTT: no built-in list (arOn), no extra flags
  const arTpl = !onMrtt;
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);
  const doSave = async () => {
    // sent before the sheet closes (q189 SPA-3): a refusal stays here, in the panel's words, with every edit kept
    const r = await sheetSend(() => mcSend(b => api.csqttSet(b), { node, iface, listen: oldListen, host_auto: !!cfg.host_auto, block: blk, reach, ...dns.body, ...egressBody(eg),
      ...(onMrtt && !lineDirty && mcNow !== mcKey.current ? { mrtt_calls: mcBody(mc) } : {}),
      ...(lineDirty ? { line, fork: csqttForkOfLine(line) } : {}), ...(is25 && arNow !== arKey.current ? { app_routing: arBody(ar) } : {}),
      ...(is25 && axNow !== axKey.current ? { app_routing_except: arxSend(ax) } : {}), ...(gHere ? g.body : {}), ...(ownDirty ? own.body : {}), ...(csDirty ? cs.body : {}) }), errMsg(setMsg), setBusy);
    if (!r.ok) return;
    Store.ifaceOp[node + "|" + iface] = { verb: "apply", phase: "busy", started: Date.now() }; Store.apply(); closeAllModals();
    reportDropped(r); Store.poll();   // §5.4
  };
  const save = () => { const ownWhy = ownHere && own.dirty && !own.offOnly ? csqttOwnerWhy(node, iface) : "";      // a report since the edit took the fields away
    if (ownWhy) { setDisc(d => ({ ...d, owner: true })); return setMsg({ k: "err", t: ownWhy }); }
    if (ownDirty && own.err) { setDisc(d => ({ ...d, owner: true })); return setMsg({ k: "err", t: own.err }); }
    const csErr = ownHere && cs.dirty ? cs.err || (cs.offOnly ? "" : csqttOwnerWhy(node, iface)) : "";
    if (csErr) { setDisc(d => ({ ...d, client: true })); return setMsg({ k: "err", t: csErr }); }
    askCsqttGuard(node, iface, g.was, gHere ? g.now : g.was, () => (ownDirty ? askCsqttOwner(node, iface, own, saveRest) : saveRest())); };   // each switch's question first
  const saveRest = () => { const ee = egressSaveBlock(eg, emode); if (ee) return setMsg({ k: "err", t: ee });
    if (dns.err) return setMsg({ k: "err", t: dns.err });
    if (lineDirty && askCsqttLine(sw, node, iface, { ...cfg, ...(ownDirty ? own.next : {}), ...(csDirty ? { client_set: cs.next } : {}), app_routing: arOn(ar).length ? arBody(ar) : null, app_routing_except: ax }, line, () => { closeModal(); return doSave(); })) return;   // as CsqttManageSheet's `go`
    doSave(); };
  const blocked = (Store.recon.nodeStatus[node] !== "live") || inProc(nrec.proc_status);
  const notup = c.active !== "active";
  const control = (verb, icon, label, title) => html`<button class="btn btn-ghost" style="margin-left:8px"
    disabled=${blocked} title=${title}
    onClick=${() => { startOrRestartCsqtt(node, iface, verb); closeModal(); }}><${Ic} i=${icon}/> ${label}</button>`;
  return html`<${Sheet} title=${T("Edit csqtt interface · {v1}", { v1: iface })} width=${720} dirtyRef=${dirtyRef} closeRef=${closeRef}
    foot=${footRow({ left: html`<${Fragment}>
        <button class="btn btn-ghost danger" onClick=${() => openModal(html`<${CsqttDeleteSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button>
        ${notup ? control("start", "play", (isMobile() ? T("rowact|Start") : T("Start service")), T("Bring this csqtt server up on the node"))
          : html`<${Fragment}>${control("stop", "stop", (isMobile() ? T("rowact|Stop") : T("Stop service")), T("Take this csqtt server down (stays down until started)"))}${control("restart", "refresh", (isMobile() ? T("rowact|Restart") : T("Restart service")), T("Bounce this csqtt server on the node"))}<//>`}
      <//>`, onCancel: () => (closeRef.current ? closeRef.current() : closeModal()), disabled: busy || !!egressSaveBlock(eg, emode), title: egressSaveBlock(eg, emode) || "", onAction: save, action: T("Save") })}>
    <div class="iface-intro"><div>${Trich("*csqtt* owns its own raw-IP tunnel *({iface} · {addr})* and mints each device's address on connect.", { iface, addr: tunAddr || "—" })}</div></div>
    ${/* Same read-only identity row WDTT's edit sheet carries. csqtt has no fork choice and no internal WG
          port — it is a raw-IP datapath — so this is the server and where it listens, and nothing else. */""}
    <div class="row2">
      <div class="field"><label>${T("csqtt server")}</label>
        <div class="ro-field" style="display:flex;align-items:center;gap:10px"><span class="mono">${cfg.title || "csqtt"}</span><span class="grow"></span><span class="mono">${oldListen || "—"}</span></div>
        <div class="hint">${T("Endpoint & listen port are edited from the csqtt-proxy modal.")}</div></div>
      <${CsqttForkField} node=${node} value=${line} onChange=${setLine}/>
      <${CsqttVersionField} node=${node} value=${line} onChange=${setLine}/>
    </div>
    <${CsqttLineNotices} sw=${sw} dirty=${lineDirty}/>
    <${EgressPicker} node=${node} value=${eg} onChange=${setEg} noRules=${true}/>
    ${eg.mode === "smart" ? html`<${Disclosure} title=${rulesTitle(node)} sumCls="route"
      summary=${rulesSummary(node, eg.rows, eg.catchAll)}
      open=${disc.routing} onToggle=${() => tog("routing")}>
      <${RoutingRules} node=${node} iface=${iface} blk=${blk} rows=${eg.rows || []} catchAll=${eg.catchAll} exitIps=${eg.exitIps} directIp=${eg.ip || ""} onChange=${(rows, catchAll, exitIps, ip) => setEg({ ...eg, rows, catchAll, exitIps, ip })}/>
    <//>` : null}
    <${ReachField} node=${node} iface=${iface} value=${reach} onChange=${setReach} unvouched=${(nrec.reach_unvouched || []).includes(iface)}/>
    <${Disclosure} title=${T("Filters & abuse")} sumCls="on"
      summary=${blockActiveN(node, blk, eg.p2p) ? T("{v1} active", { v1: blockActiveN(node, blk, eg.p2p) }) : html`<span class="faint">${T("val|none")}</span>`}
      open=${disc.filters} onToggle=${() => tog("filters")}>
      <${BlockTraffic} node=${node} value=${blk} onChange=${setBlk} p2p=${eg.p2p} onP2p=${p => setEg(e => ({ ...e, p2p: p }))}/>
    <//>
    ${onMrtt && !lineDirty ? html`<${Disclosure} title=${T("Calls")} summary=${mcSummary(mc)} open=${disc.calls} onToggle=${() => tog("calls")}>
      <${McFields} node=${node} iface=${iface} value=${mc} onChange=${setMc}/>
    <//>` : null}
    ${is25 ? html`<${Disclosure} title=${T("App routing")} open=${disc.approuting} onToggle=${() => tog("approuting")}
      summary=${ax.length ? html`${arSummary(ar, arTpl)}<span class="faint"> + ${plural(ax.length, "exception")}</span>` : arSummary(ar, arTpl)}>
      <${AppRoutingFields} value=${ar} onChange=${setAr} tpl=${arTpl} why=${arWhy(node, iface, arTpl)}/>
      <${ArExceptions} node=${node} iface=${iface} value=${ax} onChange=${setAx} tpl=${arTpl}/>
    <//>` : null}
    ${ownHere ? html`<${Disclosure} title=${T("csqtt device access")} open=${disc.owner} onToggle=${() => tog("owner")}
      summary=${csqttOwnerWhy(node, iface) ? html`<span class="faint">${csqttAtLeast261((c || {}).version) ? T("Update the node") : T("from csqtt 2.6.1")}</span>` : csqttOwnerSummary(own)}>
      <${CsqttOwnerFields} node=${node} iface=${iface} o=${own}/>
    <//>
    <${Disclosure} title=${T("Client settings")} open=${disc.client} onToggle=${() => tog("client")}
      summary=${csqttOwnerWhy(node, iface) && !cs.n ? html`<span class="faint">${csqttAtLeast261((c || {}).version) ? T("Update the node") : T("from csqtt 2.6.1")}</span>` : csqttClientSummary(cs)}>
      <${CsqttClientFields} node=${node} iface=${iface} s=${cs} strict=${own.now.strict} calls=${g.calls} prov=${g.prov} dns=${dns.val || dns.base.v}/>
    <//>` : null}
    ${/* ⚠️ THESE SHEETS HAD NO "Advanced settings" AT ALL, and `wan_iface` is a real per-instance field for
          them — the node runs the same `_egress_des` ladder for a WDTT/csqtt subnet as for an interface.
          Moving the pin under Advanced without giving them one would have deleted the control for this
          whole kind. One section, one control, same framing as the interface sheets. */""}
    ${/* Advanced: the server's client DNS (always), and the NAT pin where the mode stores one. */""}
    <${Disclosure} title=${T("Advanced settings")} summary=${advSum(eg)}
      open=${disc.advanced} onToggle=${() => tog("advanced")}>
      <${TurnDnsField} node=${node} fork=${c.fork || cfg.fork || "csqtt"} rep=${c} dns=${dns} params=${onMrtt ? "" : cfg.params || ""}/>
      ${natPinApplies(eg) ? html`<${NatSourcePick} node=${node} value=${eg} onChange=${setEg}/>` : null}
      ${gHere ? html`<div class="seclabel">${T("Scanner protection")}</div>${guardFields(node, iface, g)}<div class="seclabel">${T("Calls")}</div><${CsqttCallsField} value=${g.calls} onChange=${g.setCalls}/>${callsMore(node, iface, g, c)}` : null}
    <//>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}

// A WDTT fork chip: the fork's own colour, with the WDTT colour as the fallback until applyThemeColors has
// injected the tunable one. The style string, the `turnColor(fork) || WDTT_COLOR` fallback and the label lookup
// were written out at four separate sites, which is how they drifted (some showed the raw id, some the label).
export function ForkTag({ fork, suffix, title, mark, onOpen }) {
  if (!fork) return null;
  const col = turnColor(fork) || WDTT_COLOR;
  const fk = turnForkList().find(x => x.id === fork) || {};
  const label = forkLabel(fork);
  // Both amurcanov forks now read "amurcanov"; the kind-specific title (and the fork colour) tell them apart.
  const defTitle = fk.kind === "csqtt" ? T("CSQTT fork: {v1}", { v1: label }) : T("WDTT fork: {v1}", { v1: label });
  const style = "color:" + col + ";background:color-mix(in srgb," + col + " 16%,transparent)";
  // `mark` (ServerForkTag): an icon inside, and the whole badge opens its words — it sits inside a card's link, so the tap
  // stays the badge's
  if (mark) return html`<span class="tg tg-click fbmark" style=${style} title=${title || defTitle}
    onClick=${e => { e.preventDefault(); e.stopPropagation(); if (onOpen) onOpen(); }}><${Ic} i=${mark}/>${label}${suffix || ""}</span>`;
  return html`<span class="tg" style=${style} title=${title || defTitle}>${label}${suffix || ""}</span>`;
}