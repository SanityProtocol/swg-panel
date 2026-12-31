/* iface.js — the interface page: one screen per (node, interface), and the sheets that manage it.
 *
 * LAYER 9 (see docs/APP-JS-SPLIT-PLAN.md). Near the top: it renders turn cards, peer grids, routing and
 * blocking policy, and opens the CRUD sheets.
 *
 * IfaceDetail is a DISPATCH, and that is the part worth preserving. It routes on what the interface
 * actually is — a WDTT server, an adoption candidate, a dormant one, or a plain wg/awg interface — and
 * each kind gets its own detail component. It keys off CONFIG PRESENCE rather than the interface name,
 * which is why it will survive the TUN-only WDTT: a fourth kind is a fourth branch here plus a kind in
 * model.js, not a rename hunt. See docs/APP-JS-SPLIT-PLAN.md §5.
 */

import { T, Trich, Tsplit, plural, pluralWord, srvText, fmtNum } from "./i18n.js";
import { esc, tkey, seen, dur, ago, fmtBytes, ipOf, ipChoices, portOf, listenAddr, ipPickerVal, HOST_AUTO, V, agoAge, isMobile } from "./util.js";
import { Store, api, bus, useStore } from "./store.js";
import { go } from "./router.js";
import { pickThemed, toThemed, IFACE_COLOR_DEFAULTS } from "./theme.js";
import {
  kindOf, iTypeOf, targetType, nodeStale, ifaceNotUp, wdttOn, ghostIface, ghostPeers, turnProxiesFor,
  suggestIface, suggestSubnet, suggestPort, portHolder, portErrMsg, subnetFleetConflict, subnetServerAddr,
  cidrNet, nextWdttName, nextCsqttName, ifaceIsAwg, candDialPort, turnIfaceNameError, awgDict3, awgGen, awg3Cls, awg3Tip, tip3, awg31No, foRoWhy, foSrcOf, foCountsOf, tgtIps, eitherWork,
} from "./model.js";
import { turnFork, turnColor, turnForkList, forkSupportsAwg, forkOpts, forkLabel, CSQTT_CREATE_LINE } from "./turn-catalog.js";
import { CsqttGuardFields, csqttCreates26, CsqttKeptRows, CsqttAccountsLeft, CsqttOwnerLeft } from "./csqtt-guard.js";
import { Ic, ICON, Tag, Panel, Badge, StatusTag, CmdErr, Sheet, footRow, secTitle, SearchBox, Switch, Dropdown, Disclosure, autoGrow, IpPicker, NodeIpPick, useHostOnNode, Popover, Portal, toast, copy, mutate, sheetSend, openModal, pushModal, closeModal, closeAllModals, openConfirm, ConfirmSheet, opTag, procTag, inProc, statusLabel, LogBody, useReorder, GRIP_SVG, orderById, trackIfaceOps, startOrRestartWdtt, startOrRestartCsqtt, ifaceReady, ifaceWasBusy, RowError, goSettings, rowSingle, rowDouble, rowNoSelect, ifopBusy, ifopDone, ifopFail, STATUS_RANK, adoptOrphanPatch, dlul, rateCell, xferCell, typeToConfirm, LIST_PAGE, pageSlice, ListPager, awgSwitchTag, meshGenLabel, meshGenColor, workRuns, procLabel, procInClass } from "./ui.js";
import { RangedHistory, IfaceThroughput, lossColorMesh } from "./charts.js";
import { AWG_ORDER, SubAutoNote, ensureVaultUnlocked, ivkResealForNode, subSKCached, subFeatureOn } from "./crypto.js";
import { EgressPicker, NatSourcePick, natPinApplies, egressInit, egressSaveBlock, egressBody, ifTrafficBadge, BlockTraffic, blockActiveN, RoutingRules, rulesTitle,
         SMART_CAT_LABEL, defaultBlockFor, loadBlockCatalog, reportDropped, rulesSummary, targetLabel } from "./routing.js";
import { exitGroup, exitPeersNow } from "./exitgroups.js";
import { rulesToRows } from "./rulerows.js";
import { MIMIC_KEYS, MIMIC_PRESETS, MIMIC_BUILTIN_SIZE, mimicOf, mimicCheck, awgFieldCheck, mimicRender, mimicLines, mimicFill, mimicAfter } from "./mimic.js";
import { orphCount, OnlinePeersTag, foCountTag, peersView, searchMatch, DropsPop, DropsFigure, LossPop, meshHealth, ReachField } from "./views.js";
import { confirmRestoreInterface, confirmRestoreAllInterfaces, confirmRebuildInterface, brokenIface, openRecreateRekey, fmtDate } from "./peer-actions.js";
import { TurnProxiesBlock, turnEnabled, WDTT_COLOR, wdttRestoreIdentity, wdttRecreateFresh,
         WdttDeleteSheet, openEditWdtt, CsqttDeleteSheet, openEditCsqtt, ForkTag, shownTitle,
         enabledTurnForks, useListenState, ListenHint, ListenNotice, ListenOnField, turnDialFallback, turnHostInit, turnHostVal, turnAutoLabel, CsqttVersionField, CSQTT_DEFAULT_LINE,
         ServerForkTag, MRTT_DL_BUSY, fetchOf, FetchNote, nodeErrText, startErr, csqttForkLine, csqttForkOfLine, csqttLineName } from "./turn.js";
import { PeerGrid, NodeRail } from "./grids.js";
import { openCreatePeer } from "./sheets-crud.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef, useMemo } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

// ═════════════════════════ SCREEN: ADOPTION CANDIDATE ═════════════════════════
// A wg/awg interface the node reported but the panel doesn't manage (Approach B). Stripped detail: facts +
// Adopt / Ignore only. wdtt_hint ones steer to WDTT (coming soon) / Ignore — never wg/awg-adopt (would break the server).
// Every interface the operator has dismissed, fleet-wide. Ignoring one is a deliberate "the panel doesn't manage
// this" decision, so it does NOT belong on the node's interface grid dimmed at the bottom — that put a permanent
// piece of clutter on the screen the operator looks at most, for interfaces they had already dealt with. This is
// the single place they exist: a plain list, one action, and it disappears again the moment the node stops
// reporting the interface. Adopting is the only way back — that IS the un-ignore.
/* Adopt-sheet intro. The node NAME is a value the code supplies, so it rides in as a marker; the rest of
   the emphasis is the translator's, so it travels as *…* (see Trich in js/i18n.js). */
/* The docker step names a compose KEY (swg-node → ports:) that must stay verbatim and monospace. */
/* "This interface is *down* … The node reported: <code>reason</code>. Use *Start interface* — …" The reason
   is a code-supplied value in a <code>, and the rest of the emphasis is the translator's. Both, so both. */
function ifaceDownNote(reason) {
  const [a, b] = Tsplit("This interface is *down* on the node — its config below is read from the *.conf* (not live). The node reported: {reason}. Use *Start interface* — if the bring-up fails, the exact reason (port clash, a left-over kernel interface of the same name, an unsupported AmneziaWG parameter, …) shows here.", "reason");
  const rich = t => t.split("*").map((p, i) => (i % 2 ? html`<b>${p}</b>` : p));
  // T() on the NODE's sentence: node messages are English by construction, and this page is not. Ours are
  // fixed sentences that sit in the catalogue as keys; anything else falls through unchanged.
  return html`<${Fragment}>${rich(a)}<code>${T(reason)}</code>${rich(b)}<//>`;
}
/* The middle clause differs with whether the key survives, so it arrives as a translated VALUE. */
function ifaceGoneNote(iface, nodeName, verdict) {
  const [a, b] = Tsplit("Interface *{iface}* is gone from {node} — the panel no longer sees it, so this view is *read-only* and shows the panel's saved config. {verdict} The only action here is *Restore interface*.", "verdict", { iface, node: nodeName });
  const rich = t => t.split("*").map((p, i) => (i % 2 ? html`<b>${p}</b>` : p));
  return html`<${Fragment}>${rich(a)}${verdict}${rich(b)}<//>`;
}

function restoreFailed(err) {
  const [a, b] = Tsplit("*Restore failed.* The node couldn't revert to its backed-up key: {err} — try again, or adopt the new key instead.", "err");
  const rich = t => t.split("*").map((p, i) => (i % 2 ? html`<b style="color:var(--dangling)">${p}</b>` : p));
  return html`<${Fragment}>${rich(a)}<span class="mono" style="color:var(--dangling)">${err}</span>${rich(b)}<//>`;
}

function subnetTaken(iface, node) {
  const one = T("Subnet already used by {iface} on {node} — interface subnets must be unique across the fleet.");
  const [a, r1] = [one.split("{iface}")[0], one.split("{iface}").slice(1).join("{iface}")];
  const [b, c] = [r1.split("{node}")[0], r1.split("{node}").slice(1).join("{node}")];
  return html`<${Fragment}>${a}<b>${iface}</b>${b}<b>${node}</b>${c}<//>`;
}

function dockerPortsStep() {
  const [a, b] = Tsplit("1. Add under {key} in the node's docker-compose.yml", "key");
  return html`<${Fragment}>${a}<span class="mono">swg-node → ports:</span>${b}<//>`;
}

function adoptIntro(nodeName) {
  const [a, b] = Tsplit("Start managing this interface on {node}. The panel doesn't know its type — {choose}", "node");
  const [c, d] = [b.split("{choose}")[0], b.split("{choose}").slice(1).join("{choose}")];
  return html`<${Fragment}>${a}<b>${nodeName}</b>${c}<b>${T("choose it below")}</b>${d}<//>`;
}
function adoptPreselect(type, why) {
  const [a, b] = Tsplit(". Preselected {type} because {why}", "type", { why });
  return html`<${Fragment}>${a}<b>${type}</b>${b}<//>`;
}

// An interface's AmneziaWG values: on a phone folded under their heading, a tap away — a dozen lines of numbers pushed the
// rest of the page down (operator, 2026-10-29); a desktop shows them as before
const awgFold = body => isMobile()
  ? html`<details class="iface-amnezia m-awgfold"><summary><span class="ig-l">AmneziaWG</span></summary>${body}</details>`
  : html`<div class="iface-amnezia"><span class="ig-l">AmneziaWG</span>${body}</div>`;

export function IgnoredIfacesCard() {
  useStore();
  const rows = [];
  for (const n of (Store.nodes || [])) {
    for (const cd of (n.ignored_candidates || []))
      // Store.ifaceIsSystem, NOT isSysName: that one is a local of the node screen, and calling it from here
      // threw a ReferenceError on every render of this section — which is exactly why this card appeared to do
      // nothing no matter what was ignored. (Same trap the turn-button comment above warns about.)
      if (cd && cd.name && !Store.ifaceIsSystem(n.id, cd.name) && !Store.ifaceMeta(n.id, cd.name))
        rows.push({ n, id: cd.name, name: cd.name,
                    info: (cd.wdtt_hint ? "WDTT" : (cd.address || "—")) + (candDialPort(cd) ? " · :" + candDialPort(cd) : ""),
                    adopt: () => openModal(html`<${AdoptIfaceSheet} node=${n.id} iface=${cd.name} cand=${cd} nrec=${n}/>`) });
    // A dismissed DORMANT WDTT install belongs here too — it is the same decision about the same kind of thing,
    // and it is addressed by its config dir because a stopped server has no interface name to be listed under.
    for (const d of (n.ignored_dormant || []))
      if (d && d.config_dir)
        rows.push({ n, id: d.config_dir, name: (d.config_dir.split("/").filter(Boolean).pop() || "wdtt"),
                    info: T("WDTT · not running") + (d.listen_port ? " · :" + d.listen_port : ""),
                    adopt: () => openModal(html`<${AdoptDormantWdttSheet} node=${n.id} d=${d} nrec=${n}/>`) });
    for (const x of (n.ignored_containers || []))
      if (x && x.name && x.container)
        rows.push({ n, id: "ctr:" + x.container + ":" + x.name, name: x.name,
                    info: (x.proto === "awg" ? "AWG" : "WG") + " · " + T("in {v1}", { v1: x.container })
                          + (x.address ? " · " + x.address : ""),
                    unignore: true });
  }
  if (!rows.length) return null;
  return html`<div class="card">
    <div class="seclabel" style="margin-top:0">${T("Ignored interfaces")}</div>
    <p class="hint" style="margin:0 0 12px">${Trich("Interfaces found on your nodes that you told the panel to leave alone. They keep running exactly as they are — nothing here is managed, and nothing is shown on the node's page. *Adopt* one to start managing it.")}</p>
    <div class="ignlist">${rows.map(r => html`<div class="ignrow" key=${r.n.id + "/" + r.id}>
      <a class="ignrow-n" href=${"#/node/" + encodeURIComponent(r.n.id) + "/" + encodeURIComponent(r.id)} title=${r.id}>${r.name}</a>
      <span class="ignrow-node">${T("on {v1}", { v1: r.n.name || r.n.id })}</span>
      <span class="grow"></span>
      <span class="ignrow-f">${r.info}</span>
      ${r.unignore
        ? html`<button class="iconbtn" title=${T("Stop ignoring it — show it on the node again")}
            onClick=${() => api.ifaceUnignore({ node: r.n.id, iface: r.id })
              .then(res => toast(res && res.ok ? T("Back on the node screen.") : (srvText(res) || T("Could not restore it.")), res && res.ok ? "ok" : "err"))}><${Ic} i="eye"/></button>`
        : html`<button class="iconbtn" title=${T("Adopt {v1}", { v1: T("{v1} — start managing it from the panel", { v1: r.name }) })}
            onClick=${r.adopt}><${Ic} i="plus"/></button>`}
    </div>`)}</div>
  </div>`;
}
export function CandidateIfaceDetail({ node, iface, cand, nrec, ignored, dorm, ctr }) {
  useStore();
  const dname = nrec.name || node;
  const wd = !!cand.wdtt_hint;
  // ALIEN vs ORPHAN is about an OWNER, not about containers: alien = something is running this and taking
  // it over stops that first; orphan = nothing is running it, so there is nobody to stop. A dormant install
  // is files on disk and can only ever be the latter.
  const alien = !dorm && (wd || !!ctr);
  const _adc = (nrec || {}).adopt_container;
  const _ctrPending = !!ctr && !!_adc && typeof _adc === "object" && _adc.container === ctr.container
                      && (!_adc.iface || _adc.iface === ctr.name);
  // Same pre-flight the node card does: a take-over recreates the server under the SAME interface name, so it
  // cannot run beside one this node already has. Explain it here rather than let the node refuse after a click.
  const _ctrClash = !!ctr && !!Store.ifaceMeta(node, ctr.name);
  const _named = (cand.peer_list || []).some(p => p && p.name);   // only widen the table when there IS a name
  const title = (dorm || ctr) ? cand.name : iface;   // addressed by a config dir / container key; show the name
  const ip0 = (cand.address || "").split("/")[0];
  // Optimistic: the tag flips to "ignoring" on the click and we leave for the node page immediately, so the
  // decision is visible where its result lands (the card) instead of the page sitting still through a round-trip
  // and then vanishing. The request runs underneath; a failure puts the reason back on the card.
  const panelOp = (verb, call, okMsg, leave) => {
    const key = node + "|" + iface;
    Store.ifaceOp[key] = { verb, phase: "busy", started: Date.now() }; Store.apply();
    if (leave) location.hash = "#/node/" + encodeURIComponent(node);
    (async () => {
      let r; try { r = await call(); } catch (e) { r = { ok: false, error: String((e && e.message) || e) }; }
      if (!r || !r.ok) {
        Store.ifaceOp[key] = { verb, phase: "fail", until: Date.now() + 10000, err: srvText(r) || T("request failed") };
        Store.apply(); return toast(srvText(r) || T("Failed"), "err");
      }
      await Store.poll();
      delete Store.ifaceOp[key]; Store.apply();   // the card has moved on its own — no "done" flash to leave behind
      toast(okMsg, "ok");
    })();
  };
  const doIgnore   = () => panelOp("ignore",   () => api.ifaceIgnore({ node, iface }),   T("Interface ignored — listed in Settings → Interfaces."), true);
  const doUnignore = () => panelOp("unignore", () => api.ifaceUnignore({ node, iface }), ctr ? T("Back on the node screen.") : T("Interface un-ignored — back as an adoption candidate."), false);
  // Never disable Adopt: the sheet lets the operator pick a different type, and for WDTT it explains exactly why
  // an identity-less server can't be taken over. A blocked action that says why beats a dead control.
  // Same shape as a managed interface's page — head, "Interface details", "Devices on this interface" — so a
  // candidate reads as the same kind of object, just not managed yet. Only those two sections: throughput,
  // turn-proxies and peer management all describe things the panel doesn't run for it.
  return html`<div class="screen">
    <${NodeRail} active=${node}/>
    <div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><a href=${"#/node/" + encodeURIComponent(node)}>${dname}</a><span class="sep">/</span><b>${title}</b></div>
    <div class="detail-head">
      <div class="title"><h1>${title}</h1><span class=${"iftype " + (wd ? "wdtt" : ctr ? (cand.type_hint === "awg" ? "awg" : "wg") : (cand.type_hint === "awg" ? "awg" : "orph"))}>${wd ? "wdtt" : ctr ? (cand.type_hint === "awg" ? "awg" : "wg") : cand.type_hint === "awg" ? "awg?" : "wg?"}</span>
        ${dorm ? html`<${ForkTag} fork=${dorm.fork || "amurcanov"}/><span class="nstat stopped" title=${T("Installed on disk, nothing running")}><${Ic} i="stop"/> ${T("not running")}</span>` : null}
        <span class=${"tg " + ((ignored || alien) ? "tg-ign" : "tg-cand")} title=${ignored ? T("Dismissed — the panel isn't managing it") : alien ? (ctr ? T("Another program owns this interface — it runs in its own container") : T("Another program is running this server — taking it over stops it first")) : T("On the node, not managed by the panel")}><${Ic} i="warn"/>${ignored ? T("tag|ignored") : alien ? T("tag|alien") : T("tag|orphan")}</span></div>
      <div class="grow"></div>
    </div>
    <div class="notice warn"><${Ic} i="warn"/><span>${Store.ifaceGone[node + "|" + iface]
      ? Trich("This interface is being *deleted* — the node tears it down on its next sync. It still reports the device, which is the only reason this page is showing.")
      : ignored
      ? Trich("This interface is *ignored* — the panel isn't managing it and it's hidden from the node's page. It's listed in *Settings → Interfaces*. *Un-ignore* to bring it back as a candidate, or *Adopt* to start managing it now.")
      : ctr && _ctrClash
      ? T("This node already runs an interface called {v1}, so the take-over cannot recreate this one under that name — it would collide. Free the name first: open {v1} and delete it if you don't need it, or move its devices to another interface. Nothing has been changed here.", { v1: ctr.name })
      : ctr
      ? Trich("This interface runs inside the container *{v1}*, from that container's own config — swgPanel can see it but cannot manage it there, and a change made here would be undone the next time that container restarts. *Take over* stops that container and runs the same server natively, keeping its key, port and devices.", { v1: ctr.container })
      : dorm
      ? html`${Trich("A WDTT server is *installed here but not running*. It owns its own tunnel device, so while it is stopped there is no interface, no socket and no process — this directory is its only trace. *Adopt* takes it over and starts it, keeping its server key and devices, so existing clients keep working; *Ignore* leaves it alone.")}
          ${!dorm.listen_port ? html`<div style="margin-top:8px">${Trich("*Its ports couldn't be identified*, so adoption will offer defaults — replace them with the ports this server was actually listening on. Clients dial the port written into the config they already hold, so adopting on the wrong one leaves every existing device unable to connect until you re-issue and re-distribute the links.")}</div>` : null}`
      : wd
      ? Trich("This is a *WDTT* interface — a userspace tunnel owned by its own server. *Adopt* takes it over keeping its identity and passwords, so existing clients keep working; *Ignore* leaves it alone.")
      : Trich("This interface is on the node but the panel doesn't manage it, so its type isn't established yet — *you choose it while adopting*. *Adopt* to start managing it (its existing devices are kept), or *Ignore* to dismiss it.")}</span></div>

    <${Panel} icon="key" title=${T("Interface details")} tone="orphan"
          actions=${Store.ifaceGone[node + "|" + iface]
            // A teardown in flight lands HERE for a WDTT server: the panel drops its record at once, so this
            // page (the candidate/orphan view) is what the router picks while the node still reports the
            // device. Offering Adopt on the server being deleted is the detail-page half of the orphan flicker.
            ? html`<${StatusTag} cls="tg-del" icon="clock" label="deleting" title=${T("The node tears it down on its next sync")}/>`
            : Store.ifaceNew[node + "|" + iface]
            // Adopt already submitted, node has not reported it yet. Offering the buttons again invites a
            // SECOND onboard for the same interface; show what is happening instead.
            ? html`<${StatusTag} cls="tg-busy" icon="clock" label="onboarding" title=${T("The node takes it over on its next sync")}/>`
            : html`<${Fragment}>
          ${_ctrPending
            ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|taking over")} title=${T("The node does this on its next sync")}/>
                <button class="btn btn-mini" title=${T("Withdraw the request — nothing has happened on the node yet")}
                  onClick=${async () => { delete Store.ctrAdopt[node + "|" + ctr.container + ":" + ctr.name]; Store.apply();
                    const r = await api.containerAdopt({ node, cancel: true, container: ctr.container });
                    toast(r && r.ok ? T("Request withdrawn.") : (srvText(r) || T("Could not withdraw it.")), r && r.ok ? "ok" : "err"); }}>${T("Withdraw")}</button>`
            : ignored
            ? html`<button class="btn btn-mini" onClick=${doUnignore}>${T("Un-ignore")}</button>`
            : html`<button class="btn btn-mini" onClick=${doIgnore}>${T("Ignore")}</button>`}
          ${_ctrPending
            ? null
            : _ctrClash
            ? html`<${StatusTag} cls="tg-warn tg-click" icon="warn" label=${T("name taken")}
                msg=${T("This node already runs an interface called {v1}, so the take-over cannot recreate this one under that name — it would collide. Free the name first: open {v1} and delete it if you don't need it, or move its devices to another interface. Nothing has been changed here.", { v1: ctr.name })}
                title=${T("Why this can't be taken over")}/>`
            : ctr
            ? html`<button class="btn btn-mini btn-primary" onClick=${() => openConfirm({
                title: T("Take over {v1}", { v1: ctr.name }), confirmLabel: T("Take it over"), warn: true,
                body: T("swgPanel will STOP the container {v1} and run {v2} here instead — same key, same port, same obfuscation, so the configs already on your users' devices keep working, and its devices are imported. That container is only stopped, never deleted: if anything goes wrong the node starts it again, and you can start it yourself to go back. It will not come back on its own afterwards. Give it up to a minute: the container gets a grace period to shut down cleanly, and its runtime takes a moment to clear it away.", { v1: ctr.container, v2: ctr.name }),
                onConfirm: async () => {
                  const k = node + "|" + ctr.container + ":" + ctr.name;
                  Store.ctrAdopt[k] = { at: Date.now() }; Store.apply();
                  const r = await api.containerAdopt({ node, container: ctr.container, iface: ctr.name });
                  if (!(r && r.ok)) { delete Store.ctrAdopt[k]; Store.apply(); }
                  toast(r && r.ok ? T("Taking it over — the node does this on its next sync.") : (srvText(r) || T("Couldn't start the take-over.")), r && r.ok ? "ok" : "err");
                  if (r && r.ok) go("#/node/" + encodeURIComponent(node)); } })}>${T("Take over")}</button>`
            : html`<button class="btn btn-mini btn-primary"
                title=${T("Start managing this interface from the panel")}
                onClick=${() => openModal(dorm
                  ? html`<${AdoptDormantWdttSheet} node=${node} d=${dorm} nrec=${nrec}/>`
                  : html`<${AdoptIfaceSheet} node=${node} iface=${iface} cand=${cand} nrec=${nrec}/>`)}>${T("Adopt")}</button>`}
        <//>`}>
      <div class="iface-grid">
        <div class="ig-item"><span class="ig-l">${T("Type")}</span><span class="ig-v">${wd
          ? html`WDTT${(cand.wdtt && cand.wdtt.fork) ? " · " + forkLabel(cand.wdtt.fork) : ""}`
          : cand.type_why
          ? T("looks like {v1}", { v1: (cand.type_hint || "wg").toUpperCase() })
          : ctr
          ? html`${(cand.type_hint || "wg").toUpperCase()}`
          : html`<span class="faint">${T("chosen when you adopt")}</span>`}</span></div>
        ${dorm
          // A stopped install has no endpoint, address or datapath to report — those are properties of a RUNNING
          // server. What it does have is on disk, and that is what decides whether it can be taken over.
          ? html`<${Fragment}>
              <div class="ig-item"><span class="ig-l">${T("Found at")}</span><span class="ig-v">${dorm.config_dir}</span></div>
              <div class="ig-item"><span class="ig-l">${T("Ports")}</span><span class="ig-v">${dorm.listen_port
                ? html`${dorm.listen_port}${dorm.wg_port ? " · " + dorm.wg_port : ""}`
                : html`<span class="faint">${T("set on adopt")}</span>`}</span></div>
              <div class="ig-item"><span class="ig-l">${T("Server identity")}</span><span class="ig-v"><span class="mi-ok">${T("tag|present")}</span></span></div>
            <//>`
          : html`<${Fragment}>
              <div class="ig-item"><span class="ig-l">${T("col|Endpoint")}</span><span class="ig-v">${listenAddr(ctr ? (ctr.host_port ? (nrec || {}).endpoint_host : "") : (nrec || {}).endpoint_host, (ctr && ctr.host_port) || candDialPort(cand))}</span></div>
              <div class="ig-item"><span class="ig-l">${T("Server address")}</span><span class="ig-v">${cand.address || "—"}</span></div>
              ${ctr ? html`<div class="ig-item"><span class="ig-l">${T("Container")}</span><span class="ig-v">${ctr.container}</span></div>` : null}
              ${ctr ? null : html`<div class="ig-item"><span class="ig-l">${T("Found at")}</span><span class="ig-v">${cand.conf || ((cand.wdtt || {}).config_dir) || html`<span class="faint">—</span>`}</span></div>`}
            <//>`}
      </div>
    <//>

    ${wd && ((cand.wdtt || {}).users || []).length ? html`<${Panel} icon="users" title=${T("Devices on this server")} count=${((cand.wdtt || {}).users || []).length} pad=${false}>
      <table><thead><tr><th>${T("col|Device")}</th><th>${T("col|Address")}</th><th>${T("LAST SEEN")}</th><th>${T("EXPIRES")}</th><th>VK</th><th class="num">${T("TRANSFER")}</th></tr></thead>
        <tbody>${((cand.wdtt || {}).users || []).map((u, i) => html`<tr key=${"wu" + i}>
          <td>${u.label || html`<span class="faint">${T("Device {n}", { n: i + 1 })}</span>`}${u.disabled ? html` <span class="tg tg-ign">${T("tag|disabled")}</span>` : null}</td>
          <td class="addr">${u.ip || html`<span class="faint">—</span>`}</td>
          <td>${u.last_seen ? ago(u.last_seen) : u.bound ? html`<span class="faint">${T("connected before")}</span>` : html`<span class="faint">${T("never connected")}</span>`}</td>
          <td>${u.expires_at ? html`<span class=${u.expires_at * 1000 < Date.now() ? "mi-bad" : ""}>${fmtDate(u.expires_at)}</span>` : html`<span class="faint">${T("never")}</span>`}</td>
          <td>${u.vk ? html`<${Ic} i="check"/>` : html`<span class="faint">—</span>`}</td>
          <td class="num">${(u.down_bytes || u.up_bytes) ? html`↓${fmtBytes(u.down_bytes || 0)} ↑${fmtBytes(u.up_bytes || 0)}` : html`<span class="faint">—</span>`}</td>
        </tr>`)}</tbody></table>
    <//>` : null}

    ${wd && ((cand.wdtt || {}).users || []).length ? null : html`<${Panel} icon="users" title=${T("Devices on this interface")} count=${cand.peers || 0} pad=${false}>
      ${(cand.peer_list || []).length
        ? html`<table><thead><tr>${_named ? html`<th>${T("col|Device")}</th>` : null}<th>${T("col|Address")}</th><th>${T("PUBLIC KEY")}</th><th>${T("col|Endpoint")}</th><th>${T("LAST HANDSHAKE")}</th><th class="num">${T("TRANSFER")}</th></tr></thead>
            <tbody>${cand.peer_list.map(p => html`<tr key=${p.public_key}>
              ${_named ? html`<td>${p.name || html`<span class="faint">${T("unnamed")}</span>`}</td>` : null}
              <td class="addr">${p.allowed_ips || "—"}</td>
              <td class="mono faint" title=${p.public_key}>${String(p.public_key || "").slice(0, 16)}…</td>
              <td class="addr">${p.endpoint || html`<span class="faint">${T("never connected")}</span>`}</td>
              ${/* the NODE's own measurement (`handshake_age`, beside the stamp), like every other handshake in the
                    console — wg's `last_handshake` is on the node's clock, so subtracting it here read hours out on a
                    node whose clock drifts. `ago()` on the stamp stays for a node too old to send the age. */""}
              <td>${p.handshake_age != null ? agoAge(p.handshake_age)
                    : p.last_handshake ? ago(p.last_handshake) : html`<span class="faint">${T("never")}</span>`}</td>
              <td class="num">${(p.rx_bytes || p.tx_bytes) ? html`↓${fmtBytes(p.rx_bytes || 0)} ↑${fmtBytes(p.tx_bytes || 0)}` : html`<span class="faint">—</span>`}</td>
            </tr>`)}</tbody></table>
            ${cand.peers > cand.peer_list.length ? html`<div class="hint" style="padding:8px 14px">${T("Showing {n} of {total} — the rest come across on adopt.", { n: cand.peer_list.length, total: cand.peers })}</div>` : null}`
        : html`<div class="empty">${cand.peers
            ? Trich("*{v1} on this interface*The node couldn't read their details — they still come across when you adopt.", { v1: plural(cand.peers, "device") })
            : Trich("*{v1}*Nothing is configured on this interface yet. Adopt it to add devices from the panel.", { v1: T("No devices here") })}</div>`}
    <//>`}
  </div>`;
}
// The adopt modal: confirm/override the type (wg/awg → shows/hides AWG params), optionally tweak endpoint/port, then
// adopt. Subnet is fixed (like Edit). Onboard adds it to the managed set (peers kept); edits go via the normal update
// path afterwards. Existing-peer warning when the port/endpoint would change.
// Adopting a DORMANT install: the identity and password store are on disk, but the runtime parameters only ever
// existed in the process that isn't running — so the operator supplies them and the panel STARTS the server with
// its original key. (Telling them to start it by hand would be odd advice from the one thing that can do it.)
// Adopt a FOREIGN csqtt server the node found running. Far less to ask than a WDTT take-over: csqtt has no
// server keypair — its whole credential is the password — so there is no identity to locate, nothing to vault,
// and no way to break every client by minting a fresh key. What must survive is the password store, and the
// node copies it, serves it through the hand-off, and offers each user up to become a roster peer.
export function AdoptCsqttSheet({ node, c }) {
  useStore();
  const forks = enabledTurnForks().filter(f => f.kind === "csqtt" && !f.line);   // a fork with its own line (MRTT) is never adopted: its app's store is mrtt.db
  const [fork, setFork] = useState((forks[0] || {}).id || "csqtt");
  const [busy, setBusy] = useState(false);
  const n = (c.users || []).length;
  // Did the node manage to READ its password store? Distinct from "it has none": an empty store is fine, but a
  // store we could not reach means adopting drops every client this server has with nothing to re-issue from — so
  // the promise below is withdrawn and the operator has to accept the loss instead of being told the opposite.
  // Undefined = a node older than this signal, whose only working case was a local read; treat as read.
  const storeGone = c.store_found === false;
  // Which csqtt line it runs, so ours starts on the same one ("" = the node couldn't name it: the panel refuses the adopt).
  const lineUnknown = c.line === "";
  // …or names one this panel does not offer (a later csqtt, or a fork's own line — MRTT): the panel refuses that adopt too, so the button says so first
  const lineUnoffered = !!c.line && (Store.csqttLines || []).length > 0 && !(Store.csqttLines || []).includes(c.line);
  // Either way there is no adopt to describe: the version notice stands where the sheet would say what Adopt does
  const lineBlocked = lineUnknown || lineUnoffered;
  const [accept, setAccept] = useState(false);
  const doAdopt = async () => {
    setBusy(true);
    const r = await api.csqttAdopt({ node, iface: c.iface, fork, ...(storeGone ? { accept_no_store: true } : {}) });
    if (!r || !r.ok) { setBusy(false); return toast(srvText(r) || T("Adopt failed"), "err"); }
    closeAllModals(); await Store.poll();
    toast(T("Adopting — the node takes it over on the next sync and its devices keep connecting."), "ok");
    location.hash = "#/node/" + encodeURIComponent(node);
  };
  return html`<${Sheet} title=${T("Adopt csqtt server · {v1}", { v1: c.iface })} width=${620}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Cancel")}</button><button class=${"btn " + (storeGone ? "btn-danger" : "btn-primary")} disabled=${busy || lineBlocked || (storeGone && !accept)} onClick=${doAdopt}>${storeGone ? T("Adopt without its devices") : T("Adopt")}</button></>`}>
    ${lineBlocked ? null : storeGone
      ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Trich("The node *can't read this server's password store* at {v1}, so its devices cannot come across. Adopting stops it and starts ours in its place with *no devices at all* — everyone it is serving right now is dropped, and you have nothing to re-issue their access from.", { v1: c.config_dir })}</span></div>
        <div class="hint" style="margin:-6px 0 14px">${T("This usually means the server runs inside a container of its own, where the node can't reach its files. To keep its devices, stop it and re-create the server from the panel instead.")}</div>`
      : html`<div class="notice ok"><${Ic} i="check"/><span>${Trich("Its *devices are kept* — the panel takes the server over on its own address and port, keeps serving every password it already had, and imports each one as a device you can see and manage.")}</span></div>`}
    <div class="iface-grid" style="margin:0 0 16px">
      <div class="ig-item"><span class="ig-l">${T("Found at")}</span><span class="ig-v">${c.config_dir}</span></div>
      <div class="ig-item"><span class="ig-l">${T("Listen")}</span><span class="ig-v">${c.listen || "—"}</span></div>
      <div class="ig-item"><span class="ig-l">${T("Server address")}</span><span class="ig-v">${c.tun_addr || "—"}</span></div>
      ${c.line != null ? html`<div class="ig-item"><span class="ig-l">${T("Version")}</span><span class="ig-v">${(/^\d/.test(c.line) && (/^\d+\.\d+/.exec(c.version || "") || [])[0]) || c.line || html`<span class="faint">${T("value|unknown")}</span>`}</span></div>` : null}
      <div class="ig-item"><span class="ig-l">${T("Devices")}</span><span class="ig-v">${storeGone ? html`<span class="faint">${T("couldn't be read")}</span>` : (n || html`<span class="faint">${T("none found")}</span>`)}</span></div>
      ${lineBlocked ? null : html`<${CsqttKeptRows} store=${c.store}/>`}
    </div>
    ${lineBlocked ? null : html`<${CsqttAccountsLeft} store=${c.store}/><${CsqttOwnerLeft} store=${c.store}/>`}
    ${lineUnoffered ? html`<div class="notice warn" style="margin:0 0 14px"><${Ic} i="warn"/><span>${csqttForkOfLine(c.line) !== "csqtt"   // a fork's own line (MRTT): the panel runs it, but only a server it created
      ? T("This server runs {v1}, which can't be taken over: create one from the panel instead.", { v1: csqttLineName(c.line) })
      : T("This server runs csqtt {v1}, which this panel doesn't run: taking it over would cut off its clients.", { v1: (c.version || c.line).slice(0, 16) })}</span></div>` : null}
    ${lineUnknown ? html`<div class="notice warn" style="margin:0 0 14px"><${Ic} i="warn"/><span>${T("The node couldn't tell which csqtt version this server runs, and taking it over on a guess could cut off its clients. Refresh in a minute; if it stays unknown, stop that server and create one from the panel.")}</span></div>` : null}
    ${n && !lineBlocked ? html`<div class="hint" style="margin:-6px 0 14px">${Trich("Adopting brings its *{count}* across — each becomes an unassigned device you can hand to a user.", { count: plural(n, "device") })}</div>` : null}
    <div class="field"><label>${T("Server fork")}</label><${Dropdown} value=${fork} onChange=${v => setFork(v)} options=${forkOpts(forks)} ariaLabel=${T("Server fork")}/>
      <div class="hint">${T("Which csqtt server implements this instance")}</div></div>
    ${lineBlocked ? null : storeGone
      ? html`<label class="ivk-esc-row" style="margin-top:12px"><${Switch} on=${accept} onChange=${setAccept}/><span>${T("I understand its current devices will be lost")}</span></label>`
      : html`<div class="notice warn" style="margin-top:12px"><${Ic} i="warn"/><span>${T("The running server is stopped and ours starts in its place, on the same port — clients reconnect within seconds.")}</span></div>`}
  <//>`;
}

export function AdoptDormantWdttSheet({ node, d, nrec }) {
  useStore();
  const forks = enabledTurnForks(d.fork).filter(f => f.kind === "wdtt");
  const [fork, setFork] = useState(d.fork || (forks[0] || {}).id || "amurcanov");
  const [iface, setIface] = useState(nextWdttName(node));
  // Ports the node managed to recover (the unit's ExecStart, the fork's own store) are used as-is, so an
  // adopted server comes back on the SAME ports its existing clients already dial.
  // When NOTHING could be recovered, offer the WDTT DEFAULTS rather than the next free pair: this server was
  // almost certainly on them, since every unpatched build compiles 56000/56001 in. That is the opposite of the
  // CREATE form, which deliberately avoids the defaults — there a collision with an unmanaged server is the
  // risk; here matching what its clients already dial is the whole point. If they are genuinely taken, the
  // usual port validation says so and the operator picks.
  const [host, setHost] = useState("");
  const [dtls, setDtls] = useState(String(d.listen_port || WDTT_DEFAULT_DTLS));
  const [wgPort, setWgPort] = useState(String(d.wg_port || WDTT_DEFAULT_WG));
  const [subnet, setSubnet] = useState(suggestSubnet(node));
  const [busy, setBusy] = useState(false);
  // One error for two fields put the internal-WG conflict under the DTLS box, so changing the port it named
  // could never clear it. Validate each field on its own and show each message where it belongs.
  // portErrMsg's second argument is a SKIP list, so passing dtls there exempts the very collision we care about
  // — every other WDTT form checks the two against each other explicitly first. And a blank port is deliberately
  // not portErrMsg's business, so without a required-check Adopt stayed enabled and posted "host:".
  const dtlsErr = !dtls.trim() ? T("The DTLS port is required.") : portErrMsg(node, dtls, []);
  const wgErr = !wgPort.trim() ? T("The internal WG port is required.")
    : (Number(wgPort) === Number(dtls)) ? T("The DTLS port and internal WG port must differ.")
    : portErrMsg(node, wgPort, [Number(dtls) || 0]);
  const iperr = dtlsErr || wgErr;
  const nameErr = /^[A-Za-z0-9][A-Za-z0-9_-]{0,14}$/.test(iface.trim()) ? "" : T("Letters, digits, _ and -, up to 15 characters.");
  const doAdopt = async () => {
    setBusy(true);
    const r = await api.wdttAdopt({ node, iface: iface.trim(), fork, adopt_config_dir: d.config_dir,
                                    // .0/24 is the NETWORK — the server wants .1/24, same as the create path
                                    wg_addr: subnetServerAddr(subnet.trim()),
                                    listen: (host.trim() || "") + ":" + dtls.trim(),
                                    wg_port: wgPort.trim() });
    if (!r || !r.ok) { setBusy(false); return toast(srvText(r) || T("Adopt failed"), "err"); }
    closeAllModals(); await Store.poll();
    toast(T("Adopting — the node starts this server with its existing key on the next sync."), "ok");
    location.hash = "#/node/" + encodeURIComponent(node);
  };
  return html`<${Sheet} title=${T("Adopt WDTT install · {v1}", { v1: d.config_dir })} width=${640}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Cancel")}</button><button class="btn btn-primary" disabled=${busy || !!iperr || !!nameErr || !forks.length} title=${nameErr || iperr || (forks.length ? "" : T("No WDTT forks are enabled in Settings → Turn proxies"))} onClick=${doAdopt}>${T("Adopt")}</button></>`}>
    <div class="notice ok"><${Ic} i="check"/><span>${Trich("Its *server key and passwords are kept* — the panel installs our build over this config directory and starts it, so any client that already has a config keeps working.")}</span></div>
    <div class="iface-grid" style="margin:0 0 16px">
      <div class="ig-item"><span class="ig-l">${T("Found at")}</span><span class="ig-v">${d.config_dir}</span></div>
      <div class="ig-item"><span class="ig-l">${T("Password store")}</span><span class="ig-v">${d.store || "—"}</span></div>
      <div class="ig-item"><span class="ig-l">${T("Server identity")}</span><span class="ig-v"><span class="mi-ok">${T("tag|present")}</span></span></div>
      <div class="ig-item"><span class="ig-l">${T("Devices")}</span><span class="ig-v">${(d.users || []).length || html`<span class="faint">${T("none found")}</span>`}</span></div>
    </div>
    ${(d.users || []).length ? html`<div class="hint" style="margin:-6px 0 14px">${Trich("Adopting brings its *{count}* across — open the install from its card to see them.", { count: plural((d.users || []).length, "device") })}</div>` : null}
    <div class="hint" style="margin:-6px 0 14px">${d.listen_port
      ? Trich("Ports recovered from its password store — its clients already dial these. The *subnet* is never written to disk, so set that below.")
      : T("Not running, so its ports and subnet can't be read from the server — set them here.")}</div>
    <div class="row2">
      <div class="field"><label>${T("Server fork")}</label><${Dropdown} value=${fork} onChange=${v => setFork(v)} options=${forkOpts(forks)} ariaLabel=${T("Server fork")}/><div class="hint">${d.fork ? Trich("Detected *{v1}* from its files", { v1: forkLabel(d.fork) }) : T("Pick the fork this install is")}</div></div>
      <div class="field"><label>${T("Interface name")}</label><input class=${nameErr ? "bad" : ""} value=${iface} onInput=${e => setIface(e.target.value)} placeholder="wdtt1"/>${nameErr ? html`<div class="hint err">${nameErr}</div>` : null}</div>
    </div>
    <div class="row2">
      <div class="field"><label>${T("Endpoint host / IP")}</label><${NodeIpPick} ips=${ipChoices(nrec)} value=${host} onChange=${setHost} auto=${T("Auto (node's detected address)")} customPlaceholder="IP or hostname"/><div class="hint">${T("What clients dial")}</div></div>
      <div class="field"><label>${T("Tunnel subnet (CIDR)")}</label><input value=${subnet} onInput=${e => setSubnet(e.target.value)} placeholder="10.66.0.1/24"/></div>
    </div>
    <div class="row2">
      <div class="field"><label>${T("Listen port (DTLS)")}</label><input class=${dtlsErr ? "bad" : ""} value=${dtls} onInput=${e => setDtls(e.target.value)}/>${dtlsErr ? html`<div class="hint err">${dtlsErr}</div>` : html`<div class="hint">${T("What clients dial")}</div>`}</div>
      <div class="field"><label>${T("Internal WG port")}</label><input class=${wgErr ? "bad" : ""} value=${wgPort} onInput=${e => setWgPort(e.target.value)}/>${wgErr ? html`<div class="hint err">${wgErr}</div>` : html`<div class="hint">${T("The server's own tunnel port")}</div>`}</div>
    </div>
  <//>`;
}
// First free wdtt<N> name on this node — a dormant install has no interface, so we pick the name.
// Upstream WDTT compiles these in and registers no flag to change them (verified against ildarmaga and
// amurcanov builds), so they are what a foreign server is listening on unless something says otherwise.
export const WDTT_DEFAULT_DTLS = 56000, WDTT_DEFAULT_WG = 56001;
// ONE adopt flow for every interface type. The backends differ — wg/awg is "start managing this conf"
// (ifaceOnboard, add-only, keys untouched), WDTT is a seeded create that reuses the foreign server's identity —
// but to the operator it is a single act: adopt this interface, as this type. So the type pills stay put and
// only the type-specific fields swap underneath; dispatch happens at Adopt, not by swapping the whole sheet.
export function AdoptIfaceSheet({ node, iface, cand, nrec }) {
  useStore();
  const w = cand.wdtt || {};
  const wd = !!cand.wdtt_hint;                                  // the node positively identified a WDTT server here
  const forks = enabledTurnForks(w.fork).filter(f => f.kind === "wdtt");
  // Preselect from the node's EVIDENCE (live obfuscation params / a WDTT server process), never from which tool
  // happened to answer a dump — that lies on a box where the amneziawg module backs plain WireGuard too.
  const [type, setType] = useState(cand.type_hint === "wdtt" ? "wdtt" : cand.type_hint === "awg" ? "awg" : "wg");
  const [fork, setFork] = useState(w.fork || (forks[0] || {}).id || "amurcanov");
  const [host, setHost] = useState("");
  // Prefilled from what the node found — the DTLS port for WDTT (what clients dial), the wg listen port otherwise.
  const wdttDtls = String((w.listen || "").split(":").pop() || "");
  const [port, setPort] = useState(String(cand.listen_port || ""));
  const [dtls, setDtls] = useState(wdttDtls);
  const [wgPort, setWgPort] = useState(String(w.wg_port || ""));
  const iperr = portErrMsg(node, type === "wdtt" ? dtls : port, [cand.listen_port, Number(wdttDtls) || 0]);
  // the internal WG port was never validated here — a clash was accepted and surfaced only when the node failed
  const wgErr = type !== "wdtt" ? ""
    : (Number(wgPort) === Number(dtls)) ? T("The DTLS port and internal WG port must differ.")
    : portErrMsg(node, wgPort, [cand.listen_port, Number(wdttDtls) || 0, Number(dtls) || 0]);
  const [awg, setAwg] = useState({});
  const setAwgK = (k, v) => setAwg(a => ({ ...a, [k]: v }));
  // Collapsed by default: adoption KEEPS the interface's existing parameters, so these 16 fields are an override
  // nobody needs in the common case — and a wall of empty boxes reads as "fill me in" when blank is correct.
  const [awgOpen, setAwgOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [idPath, setIdPath] = useState("");                     // operator-supplied wg-keys.dat, when we couldn't find it
  // Two different questions: does this server need us to be TOLD where its identity is (drives the notice, which
  // holds the input — so it must not vanish the moment they start typing), and is Adopt blocked right now.
  const needsIdentity = !(w && w.adoptable);
  const doAdopt = async () => {
    setBusy(true);
    if (type === "wdtt") {
      const r = await api.wdttAdopt({ node, iface, fork, wg_addr: w.wg_addr || cand.address || "",
                                      listen: (host.trim() || (w.listen || "").split(":")[0] || "") + ":" + dtls.trim(),
                                      wg_port: wgPort.trim(), max_passwords: w.max_passwords || "",
                                      identity_path: idPath.trim() });
      if (!r || !r.ok) { setBusy(false); return toast(srvText(r) || T("Adopt failed"), "err"); }
      closeAllModals(); await Store.poll();
      toast(T("Adopting the WDTT server — the node takes it over on its next sync."), "ok");
      location.hash = "#/node/" + encodeURIComponent(node); return;
    }
    const r = await api.ifaceOnboard({ node, iface, protocol: type, conf: cand.conf, endpoint_host: host.trim() });
    if (!r || !r.ok) { setBusy(false); return toast(srvText(r) || T("Adopt failed"), "err"); }
    const awgClean = AWG_ORDER.reduce((o, k) => { const v = String(awg[k] == null ? "" : awg[k]).trim(); if (v) o[k] = v; return o; }, {});
    const portChanged = port.trim() && port.trim() !== String(cand.listen_port || "");
    if (portChanged || host.trim() || (type === "awg" && Object.keys(awgClean).length)) {   // apply edits via the normal reconfigure path
      const ub = { node, iface, endpoint_host: host.trim(), listen_port: port.trim() };
      if (type === "awg") ub.awg_params = awgClean;
      await api.ifaceUpdate(ub);
    }
    Store.ifaceNew[node + "|" + iface] = { at: Date.now() };   // flash "ready" once it appears as managed
    closeAllModals(); await Store.poll();
    toast(T("Adopting interface — the node will start managing it."), "ok");
      // Stay on the NODE page: the optimistic "onboarding" card (Store.ifaceNew, set just above) lives there, and
      // this interface's own page is still the ORPHAN view until the node reports it — landing on a screen that
      // still offers Adopt/Ignore reads as though the click did nothing. The WDTT branch already stayed put.
      location.hash = "#/node/" + encodeURIComponent(node);
  };
  const blockMsg = (type === "wdtt" && needsIdentity)
    ? (w.has_identity === false || w.fork
        ? T("The node found this server but not its identity (wg-keys.dat), so adopting would mint a new key and break every client. Ignore it instead, or restore its config directory first.")
        : T("No WDTT server was found running on this interface, so there is no identity to take over. Start it and re-check, or adopt it as WireGuard/AmneziaWG."))
    : "";
  const adoptBlocked = type === "wdtt" && needsIdentity && !idPath.trim();
  return html`<${Sheet} title=${T("Adopt interface · {v1}", { v1: iface })} width=${640}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Cancel")}</button><button class="btn btn-primary" disabled=${busy || !!iperr || !!wgErr || adoptBlocked || (type === "wdtt" && !forks.length)} title=${(adoptBlocked ? blockMsg : "") || iperr || wgErr || ((type === "wdtt" && !forks.length) ? T("No WDTT forks are enabled in Settings → Turn proxies") : "")} onClick=${doAdopt}>${T("Adopt")}</button></>`}>
    <div class="iface-intro"><div>${adoptIntro(nrec.name || node)}${cand.type_why ? adoptPreselect((cand.type_hint || "wg").toUpperCase(), cand.type_why) : null}.</div></div>
    <div class="notice ok"><${Ic} i="check"/><span>${type === "wdtt"
      ? Trich("Its *server key and passwords are kept* — a panel-managed instance is built that reuses them, then the old process is stopped. Every client that already has a config keeps working.")
      : Trich("Its *server key and existing devices are kept* (add-only — the panel never removes devices it didn't create), so nothing needs re-distributing.")}</span></div>
    ${cand.peers ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Trich("This interface has {count} existing. Changing the *listen port* or *endpoint* will break their current configs — you'd re-distribute the QR codes.", { count: plural(cand.peers, "device") })}</span></div>` : null}
    <div class="field"><label>${T("Interface type")}</label>
      <div class="typepick">${[["wg", "WireGuard", "var(--online)"], ["awg", "AmneziaWG", "var(--brand)"], ["wdtt", "WDTT", WDTT_COLOR]]
        // WDTT is offered ONLY where the node positively identified one — a server process on this interface, or
        // an install on disk. Both signals are unambiguous, so there is nothing to "maybe" adopt as WDTT: without
        // either the node refuses it anyway, and the option only invites a wrong answer.
        .filter(([id]) => id !== "wdtt" || wd).map(([id, label, col]) => html`
        <button type="button" key=${id} class=${"tp-opt" + (type === id ? " on" : "")} style=${"--tpc:" + col} onClick=${() => setType(id)}>${label}</button>`)}</div>
      ${(wd && type !== "wdtt") ? html`<div class="notice warn" style="margin:8px 0 0"><${Ic} i="warn"/><span>${Trich("A *WDTT server owns this interface* and manages its own devices. Adopting it as {type} leaves both the panel and that server writing the same device list — it appears to work until they disagree. Adopt it as *WDTT* unless you know why you want this.", { type: type.toUpperCase() })}</span></div>` : null}
      <div class="hint">${type === "wdtt" ? T("Managed as a WDTT server — the panel rebuilds it with our patched fork over its existing identity.")
        : type === "awg" ? T("Managed as AmneziaWG (obfuscated) — set its parameters below, or leave blank to keep the interface's existing ones.")
        : T("Managed as plain WireGuard.")}</div>
    </div>
    <div class="iface-grid" style="margin:0 0 16px">
      <div class="ig-item"><span class="ig-l">${T("Datapath")}</span><span class="ig-v">${cand.datapath}${cand.up ? "" : " · " + T("val|down")}</span></div>
      <div class="ig-item"><span class="ig-l">${T("Tunnel subnet")}</span><span class="ig-v">${cand.address || w.wg_addr || "—"}</span></div>
      ${/* For a WDTT server the interface's peer count is the WRONG number: it counts wg peers that have
            CONNECTED, so a server with three issued users nobody has used yet reads "0 existing peers" —
            the opposite of what an operator needs before taking it on. Its store knows what was issued. */ null}
      <div class="ig-item"><span class="ig-l">${T("Existing devices")}</span><span class="ig-v">${(() => {
        const wu = ((cand.wdtt || {}).users || []).length;
        return wu ? html`${wu}${cand.peers ? html` <span class="faint">${T("· {v1} connected", { v1: cand.peers })}</span>` : null}` : (cand.peers || 0);
      })()}</span></div>
      ${cand.conf ? html`<div class="ig-item"><span class="ig-l">${T("Config file")}</span><span class="ig-v">${cand.conf}</span></div>` : null}
      ${type === "wdtt" ? html`<${Fragment}>
        <div class="ig-item"><span class="ig-l">${T("Config directory")}</span><span class="ig-v">${w.config_dir || "—"}</span></div>
        <div class="ig-item"><span class="ig-l">${T("Password store")}</span><span class="ig-v">${w.store || "—"}</span></div>
        <div class="ig-item"><span class="ig-l">${T("Server identity")}</span><span class="ig-v">${w.has_identity ? html`<span class="mi-ok">${T("recoverable")}</span>` : html`<span class="mi-bad">${T("not found")}</span>`}</span></div>
      <//>` : null}
    </div>
    ${blockMsg ? html`<div class="notice warn"><div style="min-width:0">${blockMsg}
      <div class="field" style="margin:10px 0 0"><label>${T("Path to the server's key file")}</label>
        <input value=${idPath} onInput=${e => setIdPath(e.target.value)} placeholder="/etc/wdtt/wg-keys.dat"/>
        <div class="hint">${T("If you know where it lives, point at it — the node checks the file first and adopts only if it can read it. Nothing is stopped or overwritten until that check passes, so a wrong path costs nothing.")}</div>
      </div></div></div>` : null}
    <div class="row2">
      ${type === "wdtt" ? html`<div class="field"><label>${T("Server fork")}</label>
        <${Dropdown} value=${fork} onChange=${v => setFork(v)} options=${forkOpts(forks)} ariaLabel=${T("Server fork")}/>
        <div class="hint">${w.fork ? Trich("Detected *{v1}*{v2} — change only if wrong", { v1: forkLabel(w.fork), v2: w.store ? " (" + w.store + ")" : "" }) : T("Pick the fork this server runs")}</div>
      </div>` : null}
      <div class="field"><label>${T("Endpoint host / IP")}</label><${NodeIpPick} ips=${ipChoices(nrec)} value=${host} onChange=${setHost} auto=${T("Auto (node's detected address)")} customPlaceholder="IP or hostname"/><div class="hint">${T("What clients dial")}</div></div>
      ${type === "wdtt" ? null
        : html`<div class="field"><label>${T("Listen port")}</label><input class=${iperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder=${String(cand.listen_port || "")}/>${iperr ? html`<div class="hint err">${iperr}</div>` : html`<div class="hint">${T("Currently {v1}", { v1: cand.listen_port || "—" })}</div>`}</div>`}
    </div>
    ${type === "wdtt" ? html`<div class="row2">
      <div class="field"><label>${T("Listen port (DTLS)")}</label><input class=${iperr ? "bad" : ""} value=${dtls} onInput=${e => setDtls(e.target.value)} placeholder=${wdttDtls}/>${iperr ? html`<div class="hint err">${iperr}</div>` : html`<div class="hint">${T("What clients dial · currently {v1}", { v1: wdttDtls || "—" })}</div>`}</div>
      <div class="field"><label>${T("Internal WG port")}</label><input class=${wgErr ? "bad" : ""} value=${wgPort} onInput=${e => setWgPort(e.target.value)} placeholder=${String(w.wg_port || "")}/>${wgErr ? html`<div class="hint err">${wgErr}</div>` : html`<div class="hint">${T("The server's own tunnel port — not dialled by clients")}</div>`}</div>
    </div>` : null}
    ${type === "awg" ? html`<div class="field" style="margin-top:4px">
      <${Disclosure} title=${T("AmneziaWG parameters")} open=${awgOpen} onToggle=${() => setAwgOpen(o => !o)}
          summary=${Object.values(awg).some(v => String(v || "").trim()) ? "overridden" : T("keeping the interface's own")}>
        <div class="hint" style="margin:0 0 8px">${T("Rendered into configs/QRs. Leave blank to keep the interface's existing values.")}</div>
        <div class="awg-cols">${[["Jc", "Jmin", "Jmax"], ["S1", "S2", "S3", "S4"], ["H1", "H2", "H3", "H4"], ["I1", "I2", "I3", "I4", "I5"]].map(grp => html`<div class="awg-col">${grp.map(k => html`<label class="awg-f"><span>${k}</span><input value=${awg[k] == null ? "" : awg[k]} onInput=${e => setAwgK(k, e.target.value)}/></label>`)}</div>`)}</div>
      <//></div>` : null}
  <//>`;
}
// ═════════════════════════ SCREEN: INTERFACE DETAIL ═════════════════════════
// A failover node's copy (operator, 2026-11-16): its peers are on this box too, but every target names the primary, so the
// panel lists them there — say so, and link there, never an empty table that reads as a fault.
function FoPeersNote({ node, iface, n }) {   // n: the peers this copy holds, from the failover node's own report (foCountsOf(...).held)
  const a = foSrcOf(node), an = Store.nodeName(a);
  return html`<div class="notice fo-peers-note"><${Ic} i="info"/><span>${n
    ? T("This interface is a copy of {v1}'s, listed there: {v2}. Each one is already on this server and connects here once {v1}'s domain points here.", { v1: an, v2: plural(n, "device") })
    : T("This interface is a copy of {v1}'s. Its devices are listed on {v1}; this server holds none of them yet.", { v1: an })}
    ${" "}<a href=${"#/node/" + encodeURIComponent(a) + "/" + encodeURIComponent(iface)}>${T("Open it on {v1}", { v1: an })}</a></span></div>`;
}

export function IfaceDetail({ node: rawNode, iface: rawIface }) {
  useStore();
  const [q, setQ] = useState("");
  const node = decodeURIComponent(rawNode);
  const iface = decodeURIComponent(rawIface);
  const nrec = (Store.nodes || []).find(n => n.id === node);   // FULL record (turn_manage/restarting/cmd_errors/ip_ifaces)
  if (!nrec) return html`<div class="screen"><div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><b>${T("val|server")}</b></div>
    <div class="empty"><b>${T("Unknown server")}</b>${T("this server isn't in the fleet.")}</div></div>`;
  // WDTT owns its interface (reported in snap.wdtt, not describe) → a dedicated detail (server info + users),
  // not the wg/awg config view. Keyed off the read-back so it's never mistaken for a missing/ghost wg iface.
  const _wInst = ((Store.stats[node] || {}).wdtt || []).find(w => w && w.iface === iface);
  // A WDTT server the panel still WANTS but the node no longer reports (rebuilt box, or a node running a build
  // without WDTT support) has no snapshot entry at all — without this it fell through to the wg/awg views and
  // showed up as a ghost interface, or as nothing. Route it here on the desired config alone; WdttIfaceDetail
  // already falls back to cfg for every field, and `missing` puts it in the restore-or-recreate state.
  const _wCfg = !_wInst && ((nrec.wdtt_cfg || {})[iface] || null);
  if (_wInst || _wCfg) return html`<${WdttIfaceDetail} node=${node} iface=${iface} w=${_wInst || { iface }} nrec=${nrec} missing=${!_wInst}/>`;
  // csqtt owns its interface the same way (reported in snap.csqtt, absent from describe), so it takes the same
  // detail rather than falling through to the wg/awg view — where it read as "hasn't been reported in a
  // snapshot yet" for a server that was reporting hundreds of megabytes.
  const _cInst = ((Store.stats[node] || {}).csqtt || []).find(c => c && c.iface === iface);
  const _cCfg = !_cInst && ((nrec.csqtt_cfg || {})[iface] || null);
  if (_cInst || _cCfg) return html`<${WdttIfaceDetail} node=${node} iface=${iface} w=${_cInst || { iface }} nrec=${nrec} missing=${!_cInst} kind="csqtt"/>`;
  // A DORMANT WDTT install has no interface at all — no device, no socket, no process — so it has no interface
  // NAME to be routed by. It is identified by its config dir, which url-encodes into this same slot (a path has
  // no bare "/" once encoded). Its users can run to dozens, which is why they get a screen and not a modal.
  if (iface.startsWith("/")) {
    const _dorm = (nrec.wdtt_dormant || []).find(x => x && x.config_dir === iface)
              || (nrec.ignored_dormant || []).find(x => x && x.config_dir === iface);
    // Shaped as a CANDIDATE so it lands on the SAME screen: the head, the details panel, Ignore/Adopt and the
    // user grid are already there and behave identically — a stopped install is the same decision as a running
    // orphan, minus a running interface.
    if (_dorm) return html`<${CandidateIfaceDetail} node=${node} iface=${iface} nrec=${nrec} dorm=${_dorm}
      ignored=${(nrec.ignored_dormant || []).some(x => x && x.config_dir === iface)}
      cand=${{ name: (_dorm.config_dir || "").split("/").filter(Boolean).pop() || "wdtt", wdtt_hint: true,
               type_hint: "wdtt", datapath: "userspace", address: "", listen_port: _dorm.listen_port || 0,
               peers: 0, peer_list: [], conf: _dorm.config_dir,
               wdtt: { fork: _dorm.fork, config_dir: _dorm.config_dir, store: _dorm.store,
                       has_identity: true, adoptable: true, users: _dorm.users || [] } }}/>`;
    return html`<div class="screen"><div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><a href=${"#/node/" + encodeURIComponent(node)}>${nrec.name || node}</a><span class="sep">/</span><b>${iface}</b></div>
      <div class="empty"><b>${T("Not found")}</b>${T("the node no longer reports a WDTT install at this path — it may have been started (look for it as an interface) or removed.")}</div></div>`;
  }
  if (iface.startsWith("ctr:")) {
    const _cut = iface.indexOf(":", 4);
    const _ctn = iface.slice(4, _cut < 0 ? undefined : _cut), _cif = _cut < 0 ? "" : iface.slice(_cut + 1);
    const _hit = (l) => (l || []).find(x => x && x.container === _ctn && x.name === _cif);
    const _x = _hit(nrec.container_ifaces) || _hit(nrec.ignored_containers);
    if (_x) return html`<${CandidateIfaceDetail} node=${node} iface=${iface} nrec=${nrec} ctr=${_x}
      ignored=${!!_hit(nrec.ignored_containers)}
      cand=${{ name: _x.name, type_hint: _x.proto === "awg" ? "awg" : "wg", address: _x.address || "",
               listen_port: _x.listen_port || 0, peers: _x.peers || 0, peer_list: _x.peer_list || [],
               conf: "" }}/>`;
    return html`<div class="screen"><div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><a href=${"#/node/" + encodeURIComponent(node)}>${nrec.name || node}</a><span class="sep">/</span><b>${_cif || iface}</b></div>
      <div class="empty"><b>${T("Not found")}</b>${T("the node no longer reports this interface inside that container — it may have been stopped, or the container removed.")}</div></div>`;
  }
  const dname = nrec.name || node;
  const meta = Store.ifaceMeta(node, iface);
  // Approach-B adoption candidate: found on the node, not managed by the panel → the stripped Adopt/Ignore view.
  // (ignored candidates land here too — the detail then offers Un-ignore instead of Ignore.)
  const _cand = !meta && ((nrec.iface_candidates || []).find(c => c && c.name === iface) || (nrec.ignored_candidates || []).find(c => c && c.name === iface));
  if (_cand) return html`<${CandidateIfaceDetail} node=${node} iface=${iface} cand=${_cand} nrec=${nrec} ignored=${(nrec.ignored_candidates || []).some(c => c && c.name === iface)}/>`;
  const _rawMiss = (!meta && nrec.missing_ifaces && nrec.missing_ifaces[iface]) || null;
  const missIf = (_rawMiss && _rawMiss.key_source) ? _rawMiss : null;   // RECOVERABLE (key backup/vault) → read-only, only action Restore interface
  const ghostIf = (!meta && !missIf && ghostIface(node, iface)) || null;   // lost + KEYLESS → read-only, only action Recreate and rekey interface
  const live = Store.recon.nodeStatus[node] === "live";
  // a failover node's copy of its primary's interface: read-only like the rest of it (§4.7) — its own mesh links are not copies
  const roWhy = Store.ifaceIsSystem(node, iface) ? "" : foRoWhy(node);
  const blocked = !live || inProc(nrec.proc_status) || !!missIf || !!roWhy;   // missing → fully read-only (every edit/lifecycle button off; only Restore acts)
  const offWhy = roWhy || T("Unavailable while the node is down / converting");   // why a control is off, when `blocked`
  // a pending listen-port change: desired (panel) != reported (node) until the node converges
  const updating = !!(meta && meta.desired_port && meta.listen_port && Number(meta.desired_port) !== Number(meta.listen_port));
  const type = ghostIf   // a ghost has no meta/awg_params → infer the badge from the peers that reference it (else it always reads "wg")
    ? (Store.recon.peers.some(p => (p.targets || []).some(t => t.node === node && t.iface === iface && t.type === "awg")) ? "awg" : "wg")
    : ((((meta && meta.awg_params) || (missIf && missIf.awg_params)) && Object.keys((meta && meta.awg_params) || (missIf && missIf.awg_params) || {}).length) ? "awg" : "wg");
  const peers = Store.recon.peers.filter(p => p.targets.some(t => t.node === node && t.iface === iface));
  const foC = peers.length ? null : foCountsOf(node, iface), foHeld = foC ? foC.held : null;   // a failover node's copy: its peers are listed on the primary
  const onl = peers.filter(p => p.targets.some(t => t.node === node && t.iface === iface && t.online)).length;
  const orphans = Store.recon.orphans.filter(o => o.node === node && o.iface === iface);
  const restarting = (nrec.restarting || []).includes(iface);
  const istate = (((Store.stats[node] || {}).interfaces || {})[iface] || {});
  const istopped = !!istate.stopped;   // operator stopped it → a choice, not a failure (no error notice)
  const work = nrec.work || "";             // its box is being worked on: the page says that, not "down" or "stale"
  const idown = !istopped && !work && istate.down;   // genuinely down (failed to come up) — the node's reason, so it stays last
  const notup = !!istate.down || istopped;  // either way: offer Start + Edit
  const op = Store.ifaceOp[node + "|" + iface];   // start/stop/restart lifecycle (busy/ok/fail flash)
  // AmneziaWG params split into the four header columns: J* under Endpoint, S* under Server
  // address, H* under DNS, and I* (+ anything else) under MTU. The 3.x keys are not "anything else" — HeaderProtectionKey
  // is no H column entry — they have their own row below (Awg3Row, docs/AWG3-PLAN.md §7.5).
  const ap = (meta && meta.awg_params) || (missIf && missIf.awg_params) || {};
  // …and where the record is the whole set (`awg_exact`), a 2.0 field it lacks is NONE — said, faintly, in its column
  const apNone = meta && meta.awg_exact ? AWG_ORDER.filter(k => !AWG3_KEYS.includes(k) && ap[k] == null) : [];
  const awgGrp = pred => [...Object.entries(ap).filter(([k]) => pred(k) && !AWG3_KEYS.includes(k)).map(([k, v]) => k + "=" + v),
    ...apNone.filter(pred).map(k => html`<span class="awg-none-v">${k}=${T("val|none")}</span>`)];
  const awgCols = [awgGrp(k => k[0] === "J"), awgGrp(k => k[0] === "S"), awgGrp(k => k[0] === "H"), awgGrp(k => !"JSH".includes(k[0]))];
  const rows = peers.slice().sort((a, b) => STATUS_RANK[a.status] - STATUS_RANK[b.status] || String(a.name).localeCompare(String(b.name)));
  // one {peer,target} row per peer on this interface, fed to the shared PeerGrid
  const ifaceRows = rows.map(p => ({ p, t: p.targets.find(d => d.node === node && d.iface === iface) || {} }));
  const ifaceShown = {};
  for (const { p, t } of ifaceRows) (ifaceShown[p.id] = ifaceShown[p.id] || new Set()).add(tkey(t.node, t.iface));
  const ql = q.trim().toLowerCase();
  const ifaceFiltered = !ql ? ifaceRows : ifaceRows.filter(({ p, t }) => {
    const u = p.user_id ? Store.user(p.user_id) : null;
    return searchMatch((p.title || "") + " " + (p.name || "") + " " + tgtIps(t).join(" ") + " " + (u ? u.name : ""), ql);
  });

  return html`<div class="screen">
    <${NodeRail} active=${node}/>
    <div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><a href=${"#/node/" + encodeURIComponent(node)}>${dname}</a><span class="sep">/</span><b>${iface}</b></div>
    <div class="detail-head">
      <div class="title"><h1>${iface}</h1><span class=${"iftype " + type + (type === "awg" && awgDict3(ap) ? " awg3" : "")} ...${tip3(type === "awg" && awgDict3(ap))}>${type}</span>${meta ? awgSwitchTag(node, iface) : null}${missIf ? html`<span class="nstat down"><${Ic} i="warn"/> ${T("tag|missing")}</span>` : ghostIf ? html`<span class="nstat down"><${Ic} i="warn"/> ${T("tag|ghost")}</span>` : istopped ? html`<span class="nstat stopped" title=${T("Stopped by you — Start it whenever you're ready")}><${Ic} i="stop"/> ${T("tag|stopped")}</span>` : idown ? html`<span class="nstat down" style="cursor:pointer" title=${(nrec.cmd_errors || {})[iface] || (T("down on the node — {v1}", { v1: idown }))} onClick=${() => openConfirm({ title: T("Interface down on the node"), log: (nrec.cmd_errors || {})[iface] || (T("down on the node — {v1}", { v1: idown })), confirmLabel: T("Close") })}><${Ic} i="warn"/> ${T("tag|down")}</span>` : workRuns(nrec) ? html`<span class=${"nstat " + procInClass(work)}><${Ic} i="clock"/> ${procLabel(work)}</span>` : work && (istate.down || !live) ? html`<span class="nstat stale"><${Ic} i="clock"/> ${T("Connecting…")}</span>` : live ? html`<span class="reporting">${T("reporting")}</span>` : html`<span class="nstat stale"><${Ic} i="info"/> ${T("stale")}</span>`}<span class="when">${foCountTag(node, iface, "head", foC) || html`<${OnlinePeersTag} nodeId=${node} iface=${iface} total=${peers.length} orphans=${orphCount(node, iface)}/>`}</span></div>
      <div class="grow"></div>
    </div>
    ${roWhy ? html`<div class="notice"><${Ic} i="info"/><span>${roWhy}</span></div>` : null}   ${/* a failover node's copy: its controls are not there at all (operator, 2026-11-17: hidden reads cleaner than disabled) — this says why */""}
    ${idown ? html`<div class="notice warn"><${Ic} i="warn"/><span>${ifaceDownNote((nrec.cmd_errors || {})[iface] || idown)}</span>
      ${/* The repair, on the card the operator is already looking at. A down interface whose DEVICE is gone
            used to be a dead end: it is reported, so it never reaches missing_ifaces, /api/iface/recreate
            refused it, and the node retried a doomed set-iface every 5s in silence (§7.5). It is the same
            repair as a missing interface and deliberately the same flow. */
        (() => { const bi = brokenIface(node, iface); return bi ? html`<button class="btn btn-mini restore" style="margin-left:auto;flex:none" disabled=${!bi.ripe}
          title=${bi.ripe ? T("The node still lists the interface, but the system no longer has it — rebuild it from the saved config with its original server key") : T("Confirming it's really down (a couple of minutes) before Rebuild is offered")}
          onClick=${() => confirmRebuildInterface(node, iface, bi)}><${Ic} i="refresh"/> ${T("Rebuild interface")}</button>` : null; })()}
      </div>` : null}

    ${missIf ? html`<${Fragment}>
        <div class="notice warn"><${Ic} i="warn"/><span>${ifaceGoneNote(iface, dname, missIf.key_source
      ? T("Its original server key is recoverable, so Restore recreates it cleanly and every device below reconnects with no changes.")
      : T("Its original server key can't be recovered, so Restore recreates it with a NEW key and the devices below must re-import a fresh config."))}</span></div>
        <${Panel} icon="key" title=${T("Interface details (saved)")} tone=""
          actions=${html`<button class="btn btn-mini restore" disabled=${!missIf.ripe} title=${missIf.ripe ? T("Recreate this interface with its original identity — recovers every device on it") : T("Confirming it's really gone (a couple of minutes) before Restore is offered")} onClick=${() => confirmRestoreInterface(node, iface, missIf)}><${Ic} i="refresh"/> ${T("Restore interface")}</button>`}>
          <div class="iface-grid">
            <div class="ig-item"><span class="ig-l">${T("col|Endpoint")}</span><span class="ig-v">${((missIf.address ? missIf.address.split("/")[0] : "") + (missIf.listen_port ? ":" + missIf.listen_port : "")) || "—"}</span></div>
            <div class="ig-item"><span class="ig-l">${T("Server address")}</span><span class="ig-v">${missIf.address || "—"}</span></div>
            <div class="ig-item"><span class="ig-l">${T("Subnet")}</span><span class="ig-v">${missIf.subnet || "—"}</span></div>
            <div class="ig-item"><span class="ig-l">${T("Listen port")}</span><span class="ig-v">${missIf.listen_port || "—"}</span></div>
          </div>
          ${type === "awg" ? awgFold(html`<div class="iface-grid" style="margin-top:8px">${awgCols.map(g => html`<div class="ig-item"><span class="ig-v">${g.length ? g.map(l => html`<span>${l}</span>`) : "—"}</span></div>`)}</div><${Awg3Row} ap=${ap}/>`) : null}
        <//></>`
      : ghostIf ? html`<${Fragment}>
          <div class="notice danger"><${Ic} i="warn"/><span>${Trich("Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — this view is *read-only*. Recreating it means a *new server key*, and every device below must *re-import* a fresh QR / config. The only action here is *Recreate and rekey interface*.", { iface, node: dname })}</span></div>
        <${Panel} icon="key" title=${T("Interface (lost — no recoverable key)")} tone=""
          actions=${html`<button class="btn btn-mini ghost" disabled=${!ghostIf.ripe} title=${ghostIf.ripe ? T("Recreate this interface with a NEW key and rekey every device on it (clients re-import)") : T("Confirming it's really gone (a couple of minutes) before Recreate is offered")} onClick=${() => openRecreateRekey(node, iface)}><${Ic} i="refresh"/> ${T("Recreate and rekey interface")}</button>`}>
          <div class="iface-grid">
            <div class="ig-item"><span class="ig-l">${T("Subnet")}</span><span class="ig-v">${ghostIf.subnet || "—"}</span></div>
            <div class="ig-item"><span class="ig-l">${T("Devices affected")}</span><span class="ig-v">${ghostPeers(node, iface).length}</span></div>
          </div>
        <//></>`
      : !meta ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("This interface hasn't been reported in a snapshot yet.")}</span></div>`
      : html`<${Panel} icon="key" title=${T("Interface details")} tone=${type === "awg" ? "" : "online"}
          actions=${roWhy ? null : Store.ifaceGone[node + "|" + iface]
            // Delete already submitted, the node has not torn it down yet. Leaving Stop/Restart/Edit live
            // invites commands against an interface that is going away; show what is happening instead.
            ? html`<${StatusTag} cls="tg-del" icon="clock" label="deleting" title=${T("The node tears it down on its next sync")}/>`
            : html`<${Fragment}>${op && op.phase === "busy" ? html`<span class="tg-busy"><${Ic} i="clock"/>${ifopBusy(op.verb)}…</span>` : op && op.phase === "ok" ? html`<span class="tg-ok"><${Ic} i="check"/>${ifopDone(op.verb)}</span>` : op && op.phase === "fail" ? html`<${StatusTag} cls="tg-del" icon="warn" label=${ifopFail(op.verb)} msg=${op.err || T("the action failed on the node")} title=${T("Action failed on the node")}/>` : null}${(op && op.phase === "busy") ? null : notup
              ? html`<button class="btn btn-mini" disabled=${blocked} title=${blocked ? offWhy : T("Bring this interface up on the node")} onClick=${() => startOrRestartIface(node, iface, "start")}><${Ic} i="play"/> ${(isMobile() ? T("rowact|Start") : T("Start service"))}</button>`
              : html`<${Fragment}><button class="btn btn-mini" disabled=${blocked} title=${blocked ? offWhy : T("Take this interface down on the node (stays down until started)")} onClick=${() => startOrRestartIface(node, iface, "stop")}><${Ic} i="stop"/> ${(isMobile() ? T("rowact|Stop") : T("Stop service"))}</button><button class="btn btn-mini" disabled=${blocked} title=${blocked ? offWhy : T("Bounce this interface's service on the node")} onClick=${() => startOrRestartIface(node, iface, "restart")}><${Ic} i="refresh"/> ${(isMobile() ? T("rowact|Restart") : T("Restart service"))}</button><//>`}<button class="btn btn-mini" disabled=${blocked || (op && op.phase === "busy")} title=${blocked ? offWhy : ""} onClick=${() => openEditIface(node, iface)}><${Ic} i="pencil"/>${(isMobile() ? T("Edit") : T("Edit interface"))}</button><button class="btn btn-mini danger" disabled=${blocked || (op && op.phase === "busy")} title=${roWhy || T("Stop + remove this interface and the devices' connections on it")} onClick=${() => openModal(html`<${DeleteIfaceSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button><//>`}>
        <div class="iface-grid">
          <div class="ig-item"><span class="ig-l">${T("col|Endpoint")}</span><span class="ig-v">${meta.endpoint || "—"}</span></div>
          <div class="ig-item"><span class="ig-l">${T("Server address")}</span><span class="ig-v">${meta.address || "—"}</span></div>
          <div class="ig-item"><span class="ig-l">${T("Traffic")}</span><span class="ig-v">${ifTrafficBadge(meta.egress_mode, meta.egress_node, node, meta.exit_id, meta.egress_group)}</span></div>
          ${(() => {
            // MTU used to sit here. It is a create-time constant that never moves on its own and is still on
            // Edit interface; this one changes minute to minute and had nowhere on this page to live.
            const d = meta.drops;
            return html`<div class="ig-item"><span class="ig-l">${T("col|Drops")}</span><span class="ig-v">${d
              ? html`<${DropsPop} d=${d} iface=${iface} node=${node} alignRight=${false}
                  trigger=${html`<${DropsFigure} d=${d}/>`}/>`
              : html`<span class="faint" title=${T("This node hasn't reported drop counters for this interface yet.")}>—</span>`}</span></div>`;
          })()}
        </div>
        ${type === "awg" ? awgFold(html`<div class="iface-grid" style="margin-top:8px">
            ${awgCols.map(g => html`<div class="ig-item"><span class="ig-v">${g.length ? g.map(l => html`<span>${l}</span>`) : "—"}</span></div>`)}
          </div>
          <${Awg3Row} ap=${ap}/>`) : null}
      <//>`}

    ${meta ? html`<${IfaceThroughput} node=${node} iface=${iface}/>` : null}

    ${turnEnabled() ? html`<${TurnProxiesBlock} node=${node} nrec=${nrec} metas=${Store.describe[node] || {}} title=${isMobile() ? T("Reachable via") : T("Reachable via turn-proxy")} iface=${iface}/>` : null}

    <${Panel} icon="users" title=${T("Devices on this interface")} count=${peers.length || foHeld || 0} pad=${false}
        lead=${foHeld != null ? null : html`<div class="search hdr"><${Ic} i="search"/><input placeholder=${T("Search title, user, address…")} value=${q} onInput=${e => setQ(e.target.value)}/></div>`}
        actions=${roWhy || Store.ifaceGone[node + "|" + iface] ? null   // a failover node's copy, or teardown in flight → adding a peer to it is a dead end
          : html`<button class="btn btn-mini" disabled=${blocked} title=${blocked ? offWhy : ""} onClick=${() => openCreatePeer({ node, iface, lock: true })}><${Ic} i="plus"/> ${T("Add device")}</button>`}>
      ${foHeld != null ? html`<${FoPeersNote} node=${node} iface=${iface} n=${foHeld}/>`
        : html`<${PeerGrid} rows=${ifaceFiltered} agg=${false} node=${node} iface=${iface} shownByPeer=${ifaceShown} q=${q} blocked=${blocked}/>`}
    <//>

    ${orphans.length ? html`<div id="iface-orphans"><${Panel} icon="warn" title=${T("Unmanaged on this interface")} tone="warn" pad=${false}
        actions=${html`<button class="btn btn-mini" onClick=${() => orphans.forEach(o => mutate({
          key: "orphan:" + o.node + "|" + o.iface + "|" + o.pubkey,
          patch: adoptOrphanPatch(o),
          call: () => api.peerAdopt({ pubkey: o.pubkey, psk: o.preshared_key || "", target: { node: o.node, iface: o.iface, ip: (o.allowed_ips || "").split("/")[0] } }),
        }))}><${Ic} i="link"/> ${T("Adopt all")}</button>`}>
      <table><tbody>
        ${orphans.map(o => html`<${OrphanRow} key=${o.node + "|" + o.iface + "|" + o.pubkey} o=${o}/>`)}
      </tbody></table>
    <//></div>` : null}
  </div>`;
}

// A WDTT interface's detail page: the self-contained server (info + lifecycle) + its devices (the shared PeerGrid).
// One record — the server's turn-half is edited from its Turn-proxies card; here we manage the interface + peers.
// A turn-family server the node still holds that this panel has no record of. Confirming rather than acting
// straight away, because the operator needs two facts before they can judge it: how many devices are in its
// store (they are kept, and that is the whole reason not to just delete it and start again), and which
// subnet it will come back on — the reported one can be unusable, since a server installed long ago may sit
// on a range something else in the fleet has taken since, and mesh routes by subnet.
export function ReclaimSheet({ node, iface, w, family, onBusy }) {
  const isCsq = family === "csqtt";
  const reported = (isCsq ? w.tun_addr : w.wg_addr) || "";
  const [subnet, setSubnet] = useState(reported);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const stored = Object.keys(w.passwords || {}).length;
  const go = async () => {
    setBusy(true); setErr(""); if (onBusy) onBusy(true);
    const body = { node, family, iface };
    if (subnet.trim() && subnet.trim() !== reported) body.subnet = subnet.trim();
    const r = await api.turnReclaim(body);
    setBusy(false); if (onBusy) onBusy(false);
    if (r && r.ok) {
      const n = ((r.data || {}).users) || 0;
      closeModal();
      toast(n ? T("Reclaimed {v1} — {v2} device(s) kept", { v1: iface, v2: String(n) })
              : T("Reclaimed {v1}", { v1: iface }), "ok");
      await Store.poll();
    } else setErr(srvText(r) || T("Couldn't reclaim {v1}", { v1: iface }));
  };
  return html`<${Sheet} title=${T("Reclaim {v1}", { v1: iface })} width=${520} onClose=${closeModal}
    foot=${footRow({ onCancel: closeModal, onAction: go, action: busy ? T("Reclaiming…") : T("Reclaim"), busy })}>
    <p class="hint" style="margin:0 0 12px">${Trich("The node still runs this server, but this panel holds no record of it — so nothing starts it and nothing manages its devices. Reclaiming writes the record back from what the node reports.")}</p>
    <div class="field"><label>${T("Devices in its store")}</label>
      <div class="ro-field"><span class="mono">${String(stored)}</span></div>
      <div class="hint">${stored ? T("They are imported as devices, so reclaiming does not disconnect them.") : T("This server has no devices yet.")}</div></div>
    <div class="field"><label>${T("Subnet")}</label>
      <input value=${subnet} onInput=${e => setSubnet(e.target.value)} placeholder="10.66.70.1/24"/>
      <div class="hint">${T("Must be free across the fleet. Both kinds hand out client addresses at runtime, so changing it does not invalidate anyone's credentials.")}</div></div>
    ${err ? html`<div class="formmsg err">${err}</div>` : null}
  <//>`;
}


export function WdttIfaceDetail({ node, iface, w, nrec, missing, kind }) {
  useStore();
  const [q, setQ] = useState("");
  const isCsq = kind === "csqtt";               // same page, two self-contained kinds
  const dname = nrec.name || node;
  const live = Store.recon.nodeStatus[node] === "live";
  // a failover node's copy (docs/FAILOVER-PLAN.md §12.5): read-only as its interface copies are — Restore server identity
  // stays (the door takes the browser's re-seal on B), everything that edits it is its primary's
  const roWhy = foRoWhy(node);
  const blocked = !live || inProc(nrec.proc_status) || !!roWhy;
  const offWhy = roWhy || T("Unavailable while the node is down / converting");
  const cfg = (isCsq ? (nrec.csqtt_cfg || {}) : (nrec.wdtt_cfg || {}))[iface] || {};
  // The node says it holds this server and that THIS panel does not claim it (see swg-noded's _CLAIMED).
  // Older nodes never send the flag; fall back to "we hold no record", which is the same fact seen from
  // this side — the flag exists because only the node can tell that apart from a report we simply lost.
  const unclaimed = w ? (w.unclaimed === true || (w.unclaimed === undefined && !Object.keys(cfg).length)) : false;
  const [reclaiming, setReclaiming] = useState(false);
  const reclaim = () => pushModal(html`<${ReclaimSheet} node=${node} iface=${iface} w=${w}
    family=${isCsq ? "csqtt" : "wdtt"} onBusy=${setReclaiming}/>`);
  const active = w.active === "active";
  // `missing` = the node doesn't report this server at all. Treat it exactly like await_restore: the identity is
  // escrowed, so offer Restore (or Recreate fresh) and keep every other control off — there is nothing running
  // to start, stop or edit.
  // A take-over in flight writes the instance into wdtt_cfg at once, while the node has not reported it yet —
  // which reads exactly like "gone from the box". So this page offered Restore / Recreate fresh for a server
  // being ADOPTED, and "Recreate fresh" there would mint a new key and break the very clients the adoption
  // exists to keep. `adopting` therefore wins over `missing`, and stands down every lifecycle control until
  // the node reports the result.
  const adopting = ((isCsq ? nrec.csqtt_adopting : nrec.wdtt_adopting) || []).includes(iface);   // a csqtt take-over too: same window
  // A new server whose program its node downloads, or tries again to (1.8.14 card 17; a 1.8.13 node says it of MRTT alone, in
  // MRTT_DL_BUSY's fixed words): not «never created» and not «gone from the box» — it comes up by itself once the download is in.
  // …whether its node reports it yet or not (a server whose install waits IS reported, not up)
  const dl = cfg.stopped ? undefined : isCsq && (nrec.cmd_errors || {})[iface] === MRTT_DL_BUSY ? "" : fetchOf(nrec, iface);
  const dlWait = !adopting && !active && dl !== undefined;
  const awaiting = !adopting && !dlWait && !nrec.work && (!!w.await_restore || !!missing);   // while its box is worked on it is not gone, it is not back yet
  const stopped = !!cfg.stopped;
  // The node REFUSED to install this one (no binary for the fork, bad params) — it never existed, so there is
  // no identity to restore, nothing to recreate, and nothing to stop or restart. Its only honest actions are
  // reading the reason and removing it.
  const failErr = nodeErrText((nrec.cmd_errors || {})[iface] || "");
  const never = !adopting && !dlWait && !!missing && !!failErr && !((nrec.wdtt_vault || {})[iface]);   // a take-over's failure is not "never created"
  // csqtt derives every client credential from the panel-owned password — there is no server keypair to escrow,
  // so a missing csqtt server is never "restorable", only recreatable from panel state (which self-heals).
  const restorableK = !isCsq && !!((nrec.wdtt_vault || {})[iface]);
  // reported, not up, and the node said why — beside a download too, and beside the choice a wiped server waits for: each is a fact of its own
  const notStarted = !active && !stopped && !adopting && !never && (isCsq ? !awaiting : dlWait || !missing) ? startErr(nrec, iface) : "";
  const notup = !active && !awaiting;   // stopped / starting → offer Start; else Stop + Restart
  const restoring = (nrec.wdtt_restoring || []).includes(iface);
  const restorable = restorableK;
  const op = Store.ifaceOp[node + "|" + iface];   // start/stop/restart/apply lifecycle (busy/ok/fail flash)
  const peers = Store.recon.peers.filter(p => p.targets.some(t => t.node === node && t.iface === iface));
  const foC = peers.length ? null : foCountsOf(node, iface), foHeld = foC ? foC.held : null;   // a failover node's copy: its peers are listed on the primary
  const rows = peers.slice().sort((a, b) => STATUS_RANK[a.status] - STATUS_RANK[b.status] || String(a.name).localeCompare(String(b.name)));
  const ifaceRows = rows.map(p => ({ p, t: p.targets.find(d => d.node === node && d.iface === iface) || {} }));
  const ifaceShown = {}; for (const { p, t } of ifaceRows) (ifaceShown[p.id] = ifaceShown[p.id] || new Set()).add(tkey(t.node, t.iface));
  const ql = q.trim().toLowerCase();
  const ifaceFiltered = !ql ? ifaceRows : ifaceRows.filter(({ p, t }) => { const u = p.user_id ? Store.user(p.user_id) : null; return searchMatch((p.title || "") + " " + (p.name || "") + " " + tgtIps(t).join(" ") + " " + (u ? u.name : ""), ql); });
  const opFlash = op && op.phase === "busy" ? html`<span class="tg-busy"><${Ic} i="clock"/>${ifopBusy(op.verb)}…</span>`
    : op && op.phase === "ok" ? html`<span class="tg-ok"><${Ic} i="check"/>${ifopDone(op.verb)}</span>`
    : op && op.phase === "fail" ? html`<${StatusTag} cls="tg-del" icon="warn" label=${ifopFail(op.verb)} msg=${op.err || T("the action failed on the node")} title=${T("Action failed on the node")}/>` : null;
  // A JS comment must stay OUT of the template below: inside an html`` literal it is text — one rendered in this
  // page's header ("// i18n-keys: …", 1.8.8 qualification).
  const kindLabel = isCsq ? "CSQTT" : "WDTT";   // i18n-keys: product names, the same in every language
  return html`<div class="screen">
    <${NodeRail} active=${node}/>
    <div class="crumb"><a href="#/nodes">${T("col|Nodes")}</a><span class="sep">/</span><a href=${"#/node/" + encodeURIComponent(node)}>${dname}</a><span class="sep">/</span><b>${iface}</b></div>
    <div class="detail-head">
      <div class="title"><h1>${iface}</h1><span class=${"iftype " + (isCsq ? "csqtt" : "wdtt")}>${kindLabel}</span><${ServerForkTag} kind=${kind} node=${node} iface=${iface}/>${adopting ? html`<span class="tg-busy"><${Ic} i="clock"/>${T("tag|adopting")}</span>` : awaiting ? html`<span class="nstat down"><${Ic} i="shield"/> ${missing ? T("tag|missing") : T("awaiting restore")}</span>` : (op && op.phase === "busy") ? html`<span class="tg-busy"><${Ic} i="clock"/>${ifopBusy(op.verb)}</span>` : stopped ? html`<span class="nstat stopped" title=${T("Stopped by you — Start it whenever you're ready")}><${Ic} i="stop"/> ${T("tag|stopped")}</span>` : active ? html`<span class="reporting">${T("tag|running")}</span>` : notStarted ? html`<span class="nstat down"><${Ic} i="warn"/> ${T("tag|failed")}</span>` : dlWait ? html`<span class="nstat stale"><${Ic} i=${dl ? "warn" : "clock"}/> ${dl ? T("tag|download failed") : T("tag|downloading")}</span>` : html`<span class="nstat stale"><${Ic} i="clock"/> ${T("tag|starting")}</span>`}<span class="when">${foCountTag(node, iface, "head", foC) || html`<${OnlinePeersTag} nodeId=${node} iface=${iface} total=${peers.length} orphans=${0}/>`}</span></div>
      <div class="grow"></div>
    </div>
    ${roWhy ? html`<div class="notice"><${Ic} i="info"/><span>${roWhy}</span></div>` : null}   ${/* a failover node's copy: its controls are not there at all (operator, 2026-11-17: hidden reads cleaner than disabled) — this says why */""}
    ${adopting && failErr   /* the attempt failed and the node retries: say why and how it ends — never "never created" or Remove here */
      ? html`<div class="notice warn"><${Ic} i="warn"/><span>${!isCsq && missing   /* refused before anything of it was taken: stopping it would help nothing */
        ? Trich("The node could not take this server over: *{err}*. You do not need to stop it. The node tries again every minute for 5 minutes; after that you can take it over again.", { err: failErr.replace(/[.\s]+$/, "") })
        : Trich("The node couldn't take this server over yet: *{err}*. It keeps trying — once that server is stopped, the take-over completes; otherwise the panel stops trying 5 minutes after the take-over started.", { err: failErr })}</span></div>`
      : adopting ? html`<div class="notice"><${Ic} i="clock"/><span>${Trich("This server is being *taken over* — the node stops the existing one and brings it back up under the panel with its original identity and devices. Its controls stay disabled until that finishes.")}</span></div>` : null}
    ${notStarted ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Trich("The node could not start this server: *{err}*", { err: notStarted })}</span></div>` : null}
    ${dl !== undefined ? html`<${FetchNote} f=${dl} fresh=${!active}/>`
    : never ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Trich("The node refused to install this server, so it was never created: *{err}*. Fix that and create it again, or remove it — there is no identity to restore and nothing to recreate.", { err: failErr })}
      ${roWhy ? null : html`<div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap"><button class="btn btn-primary danger" onClick=${() => openModal(isCsq ? html`<${CsqttDeleteSheet} node=${node} iface=${iface}/>` : html`<${WdttDeleteSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/> ${T("Remove this server")}</button></div>`}</span></div>`
    : awaiting ? html`<div class="notice warn"><${Ic} i="shield"/><span>${missing ? T("This node isn't reporting this server — it's gone from the box (a rebuild, or a node running a build without WDTT support).") : T("This server was wiped.")} ${restorable
      ? Trich("Its identity is escrowed in your Encryption Vault, so it's held offline rather than coming back with a fresh key that would break every user. *Restore* to bring it back with its original identity, or *Recreate fresh* (every user re-imports).")
      : Trich("*No identity is escrowed for it*, so it can only come back with a new key — every user re-imports.")}
      <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap">${restorable ? html`<button class="btn btn-primary" disabled=${restoring} onClick=${() => wdttRestoreIdentity(node, iface)}><${Ic} i="shield"/> ${restoring ? T("Restoring…") : T("Restore server identity")}</button>` : null}${roWhy ? null : html`<button class=${restorable ? "btn btn-ghost" : "btn btn-primary"} disabled=${restoring} onClick=${() => wdttRecreateFresh(node, iface)}>${T("Recreate fresh")}</button>`}</div></span></div>` : null}
    <${Panel} icon="key" title=${T("Interface details")} tone="online"
        actions=${roWhy ? null : Store.ifaceGone[node + "|" + iface]
          // Delete already submitted, the node has not torn it down yet — same guard as the wg/awg page.
          ? html`<${StatusTag} cls="tg-del" icon="clock" label="deleting" title=${T("The node tears it down on its next sync")}/>`
          : adopting
          // Take-over in flight: Stop/Restart/Edit/Delete would all act on a server that is being replaced.
          ? html`<${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")} title=${T("The node applies the take-over on its next sync")}/>`
          : unclaimed
          // ⚠️ OWNERLESS: the node still holds this server, this panel has no record of it, and so nothing
          // will ever start it — a node runs only what the panel desires. Offering Start here was worse than
          // useless: with no record to submit, it posted an empty instance and came back "wg_addr must be an
          // IPv4 CIDR", which reads as a corrupt server rather than a missing record. Reclaim writes the
          // record from what the node reports, keeping the users already in its store.
          ? html`<button class="btn btn-mini btn-primary" disabled=${blocked || reclaiming} onClick=${reclaim}
              title=${roWhy || T("Take this server back under the panel, keeping the devices in its store")}><${Ic} i="check"/>${
              reclaiming ? T("Reclaiming…") : T("Reclaim")}</button>`
          : html`<${Fragment}>${opFlash}${(op && op.phase === "busy") || awaiting ? null : notup
          ? html`<button class="btn btn-mini" disabled=${blocked || awaiting} title=${blocked ? offWhy : (isCsq ? T("Bring this csqtt server up on the node") : T("Bring this WDTT server up on the node"))} onClick=${() => (isCsq ? startOrRestartCsqtt : startOrRestartWdtt)(node, iface, "start")}><${Ic} i="play"/> ${(isMobile() ? T("rowact|Start") : T("Start service"))}</button>`
          : html`<${Fragment}><button class="btn btn-mini" disabled=${blocked} title=${blocked ? offWhy : (isCsq ? T("Take this csqtt server down (stays down until started)") : T("Take this WDTT server down (stays down until started)"))} onClick=${() => (isCsq ? startOrRestartCsqtt : startOrRestartWdtt)(node, iface, "stop")}><${Ic} i="stop"/> ${(isMobile() ? T("rowact|Stop") : T("Stop service"))}</button><button class="btn btn-mini" disabled=${blocked} title=${blocked ? offWhy : (isCsq ? T("Bounce this csqtt server on the node") : T("Bounce this WDTT server on the node"))} onClick=${() => (isCsq ? startOrRestartCsqtt : startOrRestartWdtt)(node, iface, "restart")}><${Ic} i="refresh"/> ${(isMobile() ? T("rowact|Restart") : T("Restart service"))}</button><//>`}<button class="btn btn-mini" disabled=${blocked || awaiting || (op && op.phase === "busy")} title=${blocked ? offWhy : ""} onClick=${() => (isCsq ? openEditCsqtt(node, iface) : openEditWdtt(node, iface))}><${Ic} i="pencil"/>${(isMobile() ? T("Edit") : T("Edit interface"))}</button><button class="btn btn-mini danger" disabled=${blocked || (op && op.phase === "busy")} title=${roWhy || (isCsq ? T("Stop + remove this csqtt server and disconnect its devices") : T("Stop + remove this WDTT server and disconnect its devices"))} onClick=${() => openModal(isCsq ? html`<${CsqttDeleteSheet} node=${node} iface=${iface}/>` : html`<${WdttDeleteSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button><//>`}>
      <div class="iface-grid">
        <div class="ig-item"><span class="ig-l">${T("col|Endpoint")}</span><span class="ig-v">${w.listen || cfg.listen || "—"}</span></div>
        <div class="ig-item"><span class="ig-l">${T("Server address")}</span><span class="ig-v">${(isCsq ? (w.tun_addr || cfg.tun_addr) : w.wg_addr) || "—"}</span></div>
        <div class="ig-item"><span class="ig-l">${T("Traffic")}</span><span class="ig-v">${ifTrafficBadge(cfg.egress_mode, cfg.egress_node, node, cfg.exit_id, cfg.egress_group)}</span></div>
        <div class="ig-item"><span class="ig-l">${T("Fork")}</span><span class="ig-v"><${ServerForkTag} kind=${kind} node=${node} iface=${iface}/></span></div>
      </div>
    <//>

    <${IfaceThroughput} node=${node} iface=${iface}/>

    ${/* A WDTT fork IS a turn-family server, so this page shows its card in the same section the node screen
          uses — read-only here: no add-proxy button, because a WDTT server owns its own transport
          and nothing can be pointed at this interface. */""}
    ${turnEnabled() ? html`<${TurnProxiesBlock} node=${node} nrec=${nrec} metas=${Store.describe[node] || {}} title=${isCsq ? T("CSQTT proxy") : T("WDTT proxy")} iface=${iface}/>` : null}

    <${Panel} icon="users" title=${T("Devices on this interface")} count=${peers.length || foHeld || 0} pad=${false}
        lead=${foHeld != null ? null : html`<div class="search hdr"><${Ic} i="search"/><input placeholder=${T("Search title, user, address…")} value=${q} onInput=${e => setQ(e.target.value)}/></div>`}
        actions=${roWhy || Store.ifaceGone[node + "|" + iface] ? null   // a failover node's copy, or teardown in flight → adding a peer to it is a dead end
          : html`<button class="btn btn-mini" disabled=${blocked || adopting} title=${adopting ? T("The node applies the take-over on its next sync") : blocked ? offWhy : ""} onClick=${() => openCreatePeer({ node, iface, lock: true })}><${Ic} i="plus"/> ${T("Add device")}</button>`}>
      ${foHeld != null ? html`<${FoPeersNote} node=${node} iface=${iface} n=${foHeld}/>`
        : html`<${PeerGrid} rows=${ifaceFiltered} agg=${false} node=${node} iface=${iface} shownByPeer=${ifaceShown} q=${q} blocked=${blocked}/>`}
    <//>
  </div>`;
}

export function OrphanRow({ o }) {
  return html`<tr>
    <td data-label=${T("col|Status")}><${Badge} s="orphan"/></td>
    <td data-label=${T("Key")} class="addr">${o.pubkey.slice(0, 22)}…</td>
    <td data-label=${T("col|Address")}><span class="addr">${o.iface} · ${o.allowed_ips || "—"}</span></td>
    <td data-label="" style="text-align:right" class="rowacts">
      <button class="btn btn-mini" onClick=${() => mutate({   // server assigns the real id; this is the overlay
        key: "orphan:" + o.node + "|" + o.iface + "|" + o.pubkey,
        patch: adoptOrphanPatch(o),
        call: () => api.peerAdopt({ pubkey: o.pubkey, psk: o.preshared_key || "", target: { node: o.node, iface: o.iface, ip: (o.allowed_ips || "").split("/")[0] } }),
      })}>${T("Adopt")}</button>
      <${RowError} k=${"orphan:" + o.node + "|" + o.iface + "|" + o.pubkey}/>
    </td></tr>`;
}

// Edit an interface: the Endpoint IP (what clients dial — config-facing only) and the Listen
// port (pushed to the node's wgXX.conf — the interface rebinds to it; peers are untouched and
// reconnect via the new port). Default DNS / MTU seed new peers. Interface key shown read-only.
// Ask the node to manage an existing wg/awg interface the panel didn't auto-detect. The node only
// needs the tool (wg/awg) + the .conf path; the public endpoint is a panel-side render override.
export function openOnboardIface(node) { openModal(html`<${LoadIfaceSheet} node=${node}/>`); }
export function BridgePortSheet({ iface, port }) {   // shown after creating an iface on a bridge docker node
  const p = port || "PORT";
  const portsLine = `- "${p}:${p}/udp"`;
  return html`<${Sheet} title=${T("Publish port · {v1}", { v1: iface })}>
    <div class="iface-intro big"><div>${Trich("Creation requested — it applies on the node's next sync. This node runs on `bridge` networking, so this interface's UDP port isn't reachable from outside until you publish it on the host (otherwise devices won't handshake — rx stays 0).")}</div></div>
    <div class="field"><label>${dockerPortsStep()}</label><div class="ipk-field"><span class="ipk-val" style="text-align:left">${portsLine}</span><button class="copybtn" onClick=${() => copy(portsLine, T("Copied"))}><${Ic} i="copy"/></button></div></div>
    <div class="field"><label>${T("2. Apply (in the node's compose dir)")}</label><div class="ipk-field"><span class="ipk-val" style="text-align:left">docker compose up -d</span><button class="copybtn" onClick=${() => copy("docker compose up -d", T("Copied"))}><${Ic} i="copy"/></button></div><div class="hint">${T("Re-installing the node with host networking avoids per-port publishing entirely.")}</div></div>
  <//>`;
}

// Two-dropdown egress: where an interface's traffic exits — Auto, Direct out a NIC, or Forward (cascade)
// to another node — plus the source IP (this node's, or the TARGET node's for forward). value =
// {mode:"auto"|"direct"|"forward", nic, node, ip}; the routing for "forward" is wired in Phase 2.



// ═════════════════════════ AmneziaWG 3.1 (docs/AWG3-PLAN.md §7.7) ═════════════════════════
// The 3.x keys — the tail of AWG_ORDER, the SPA's one list, never a second copy of it.
const AWG3_KEYS = AWG_ORDER.slice(AWG_ORDER.indexOf("HeaderProtectionKey"));
// An interface's 3.x keys on its page (§7.5): the four columns and the pairs the Edit sheet and Settings draw (AWG3_EDIT_COLS),
// under the same caption, written the way the 2.0 columns above them are (key=value); the 44-character HeaderProtectionKey
// never printed — it reads set. A DisableCookies the panel never writes (an onboarded interface) joins the first column.
// Nothing at all for a dict without a 3.x key.
function Awg3Row({ ap }) {
  const has = k => String((ap || {})[k] ?? "").trim() !== "";
  if (!AWG3_KEYS.some(has)) return null;
  // a narrow column (a phone) breaks a line after its "=" or between the words of the key — never inside a value or a word
  const words = k => k.split(/(?=[A-Z])/).flatMap((w, i) => i ? [html`<wbr/>`, w] : [w]);
  const kv = k => html`<span>${words(k)}=<wbr/><span class="awg3-v">${k === "HeaderProtectionKey" ? T("val|set") : k === "RandomTrailers" ? T("val|on") : ap[k]}</span></span>`;
  const cols = [["HeaderProtectionKey", "RandomTrailers", "DisableCookies"], ...AWG3_EDIT_COLS].map(g => g.filter(has).map(kv));   // i18n-keys: conf key names, as the conf spells them
  return html`<div class="awg3-cap">${T("AmneziaWG 3.1")}</div><div class="iface-grid awg3-row">
    ${cols.map(g => html`<div class="ig-item"><span class="ig-v">${g.length ? g : "—"}</span></div>`)}
  </div>`;
}
// The 3.1 set as a fifth group of AWG cells, drawn by the Edit sheet (an interface's own values) and by Settings (the defaults a
// 3.1 create or switch takes). HeaderProtectionKey and RandomTrailers are never typed — `hpk` / `rt` are what they read, in
// read-only inputs so they sit in the same box as their neighbours, and `hpkTip` / `rtTip` say why — and the six the panel
// checks are cells. `placeholders` only where given: Preact writes a null placeholder as placeholder="".
export const AWG3_EDIT_COLS = [["ContentPaddingAddition", "MaxHandshakeAttempts"], ["RekeyAfterTime", "RekeyTimeout"], ["RejectAfterTime", "KeepaliveTimeout"]];   // i18n-keys: conf key names, as the conf spells them
// An AmneziaWG field set to none (docs/AWG-OMIT-AND-MESH-GEN-PLAN.md A7): "-" typed in a cell — no such line. Stored as "-" in
// the templates (Settings), sent as "-" by the Edit sheet (the panel removes the key). The panel checks the rules; these mirror
// the two an operator meets while typing, for the line under the grid (its sentence, not a second rule set).
export const awgIsNone = v => String(v == null ? "" : v).trim() === "-";
// The 2.0 grid's four columns (J / S / H / I), drawn by the Edit sheet and by Settings' templates.
export const AWG_COLS = [["Jc", "Jmin", "Jmax"], ["S1", "S2", "S3", "S4"], ["H1", "H2", "H3", "H4"], ["I1", "I2", "I3", "I4", "I5"]];   // i18n-keys: conf key names, as the conf spells them
export function awgOmitIssue(d, template) {
  const n = AWG_COLS[0].filter(k => awgIsNone((d || {})[k])).length;
  if (n && n < 3) return T("Jc, Jmin and Jmax go together — set all three to -, or none of them.");
  if (template && AWG_ORDER.slice(0, AWG_ORDER.indexOf("HeaderProtectionKey")).every(k => awgIsNone((d || {})[k])))
    return T("Every field is - — leave at least one, or use WireGuard interfaces.");
  return "";
}
// W1 (A2): RandomTrailers on without ContentPaddingAddition is allowed, and pads every small packet about five times over.
export const awgW1 = (d, rtOn) => rtOn && awgIsNone((d || {}).ContentPaddingAddition)
  ? T("ContentPaddingAddition is none while RandomTrailers is on — every small packet is padded about five times over.") : "";
export function Awg3Grid({ value, onKey, hpk, rt, hpkTip, rtTip, hint, placeholders }) {
  const v = value || {};
  return html`<div class="awg3-cap">${T("AmneziaWG 3.1")}</div>${hint ? html`<p class="hint awg3-hint">${hint}</p>` : null}<div class="awg-cols awg3-cols">
    <div class="awg-col"><label class="awg-f"><span>HeaderProtectionKey</span><input class="awg-ro" readonly value=${hpk} title=${hpkTip}/></label>
      <label class="awg-f"><span>RandomTrailers</span><input class="awg-ro" readonly value=${rt} title=${rtTip}/></label></div>
    ${AWG3_EDIT_COLS.map(grp => html`<div class="awg-col">${grp.map(k => html`<label class="awg-f"><span>${k}</span><input value=${v[k] == null ? "" : v[k]}
      class=${awgIsNone(v[k]) ? "awg-none" : null} ...${placeholders ? { placeholder: placeholders[k] || "" } : {}} onInput=${e => onKey(k, e.target.value)}/></label>`)}</div>`)}
  </div>${awgW1(v, !!rt && rt !== "—") ? html`<p class="hint warnish awg-omit-hint">${awgW1(v, true)}</p>` : null}`;
}
// Is an S1–S4 in this AWG dict one the panel re-draws on a switch to 3.1 — set and under 12, or not a number (awg3_full)?
// One test for the switch window and the Edit sheet's 3.1 cells, so the two never say different things about the same values.
const awgLowS = d => ["S1", "S2", "S3", "S4"].some(k => { const v = String((d || {})[k] ?? "").trim(); return v !== "" && (!/^\d+$/.test(v) || +v < 12); });
// The one sentence that says which apps carry 3.1 (docs/AWG3-PLAN.md §3) — in the switch window, where the switch is confirmed,
// and under the switch in the create form, which has no switch window.
const awg3Apps = () => T("Only apps that carry AmneziaWG 3.1 can connect: Amnezia VPN 5.0.1.5 or newer, AmneziaWG from the App Store or from GitHub (not the Google Play build), WG Tunnel 5.6 or newer. WINGS V, Keenetic and MikroTik cannot.");
// The AmneziaWG version switch — the create form, the Edit sheet, and Settings' preset for new interfaces (`label`, `hint`).
// `no3` / `no2` are the panel's own reason a switch that way would be refused here (its sentence, never the rule re-derived),
// which greys that side and is said under it. `was` (the Edit sheet: the saved version) keeps it quiet until the version is being
// changed — an Edit sheet opened for anything else does not explain AmneziaWG versions every time.
// "Load now" (docs/AWG31-LOAD-PLAN.md D5): under the switch of a node where an update installed AmneziaWG 3.1 but the kernel
// module in use is older — the button, then "loading…" until the node answers that press, then its result for an hour. The
// panel decides it can be offered (`awg31_loadable`) and words the result (`awg_load.msg`); nothing is re-derived here.
export function AwgLoadLine({ node, nrec }) {
  const st = (nrec || {}).awg_load || null;
  const name = (nrec || {}).name || node;
  const pending = !!st && st.state === "pending";
  const res = st && st.msg && (st.age || 0) < 3600 ? srvText(st.msg) : "";
  if (!nrec || (!nrec.awg31_loadable && !pending && !res)) return null;
  const ask = () => openConfirm({ title: T("Load AmneziaWG 3.1 · {name}", { name }), confirmLabel: T("Load now"), warn: true,
    body: T("Every AmneziaWG interface on {name} restarts on the new kernel module. Connected devices lose traffic for about 15 seconds while they reconnect; nothing else changes. Or leave it: the module loads at the next reboot if the kernel accepts it; the node page says why when it does not.", { name }),
    onConfirm: async () => { const r = await api.awgLoad({ id: node }); if (!r.ok) return toast(srvText(r) || T("Failed"), "err"); await Store.poll(); } });
  if (pending) return html`<div class="hint warnish">${T("Loading the AmneziaWG module on {name}…", { name })}</div>`;
  return html`<div class="awgload">${res ? html`<div class=${"hint" + (st.state !== "done" ? " err" : "")}>${res}</div>` : null}${nrec.awg31_loadable
    ? html`<div class="hint"><button type="button" class="linkbtn" onClick=${ask}>${T("Load now")}</button></div>` : null}</div>`;
}
export function AwgGenField({ value, onChange, no3, no2, label, hint, was, node, nrec }) {
  label = label || T("AmneziaWG version");
  const why = value === "3.1" ? no2 : no3;
  // ⚠️ THE CREATE FORM NAMES THE APPS (`was == null`: nothing saved yet). The Edit sheet stays quiet on 3.1 because the switch
  // window it opens names them (the operator's request, GUI review round 1); the create form has no such window, so a new 3.1
  // interface would otherwise be made with no word that WINGS V, Keenetic, MikroTik and the Google Play build cannot connect.
  const say = why || hint || ((was == null || value !== was)
    ? (value === "3.1" ? (was == null ? awg3Apps() : "") : T("Every AmneziaWG app can connect.")) : "");
  return html`<div class="field awggen"><label>${label}</label>
    <div class="dpsw awgsw" role="radiogroup" aria-label=${label}>${[["2.0", no2], ["3.1", no3]].map(([g, no]) => html`<button type="button" role="radio" key=${g}
      aria-checked=${value === g} class=${(value === g ? "on" : "") + (g === "3.1" ? " sw-awg3" : "")} disabled=${value !== g && !!no}
      title=${value !== g && no ? no : null} onClick=${() => onChange(g)}>${g}</button>`)}</div>
    ${say ? html`<div class="hint">${say}</div>` : null}
    ${nrec ? html`<${AwgLoadLine} node=${node} nrec=${nrec}/>` : null}
  </div>`;
}
// The devices a switch cuts, in their own window (15 a page, a filter once it pages): a list sized by the fleet never renders inline.
function AwgDevicesSheet({ node, iface }) {
  useStore();
  const [q, setQ] = useState(""), [page, setPage] = useState(1);
  const all = Store.recon.peers.map(p => ({ p, t: p.targets.find(t => t.node === node && t.iface === iface) })).filter(x => x.t)
    .sort((a, b) => ((b.p.routes || []).length ? 1 : 0) - ((a.p.routes || []).length ? 1 : 0) || String(a.p.title || "").localeCompare(String(b.p.title || "")));
  const who = x => { const u = x.p.user_id != null ? Store.user(x.p.user_id) : null; return u ? u.name : ""; };
  const ql = q.trim().toLowerCase();
  const rows = ql ? all.filter(x => ((x.p.title || "") + " " + who(x) + " " + tgtIps(x.t).join(" ")).toLowerCase().includes(ql)) : all;
  const pg = Math.min(page, Math.max(1, Math.ceil(rows.length / LIST_PAGE)));
  return html`<${Sheet} title=${T("Devices on {v1}", { v1: iface })} width=${560} noGuard=${true}
    foot=${html`<span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Back")}</button>`}>
    ${all.length > LIST_PAGE ? html`<input class="reachev-filter awgdev-filter" value=${q} placeholder=${T("Filter by device, user or address…")}
      aria-label=${T("Filter by device, user or address…")} onInput=${e => { setQ(e.target.value); setPage(1); }}/>` : null}
    ${rows.length ? html`<div class="reachev-list">${pageSlice(rows, pg).map(x => html`<div class="reachev-row awgdev" key=${x.p.id}>
        <span class="ifname">${x.p.title || T("Untitled")}</span><span class="faint">${who(x) || T("status|Unassigned")}</span><span class="grow"></span>
        ${(x.p.routes || []).length ? html`<span class="tg tg-warn" title=${(x.p.routes || []).join(", ")}>${T("tag|gateway")}</span>` : null}<span class="mono faint">${x.t.ip || ""}</span></div>`)}</div>`
      : html`<div class="hint">${all.length ? T("No device matches “{q}”.", { q }) : T("No device is on this interface.")}</div>`}
    <${ListPager} page=${pg} setPage=${setPage} total=${rows.length}/>
  <//>`;
}
// What a 2.0 ⇄ 3.1 switch does to everyone on the interface — said BEFORE it happens, never as a toast. Header protection and
// random trailers are per device, so every client of the interface moves together: the window counts devices per deployment
// here ("of U users"), names the network gateways first (the clients least able to follow — a typed name confirms), names each
// turn proxy whose app cannot carry 3.1 (the panel refuses the switch while one points here) and says what follows by itself.
// The request is sent from here and the window stays until the panel answers, so a refusal is read where the choice was made.
const GW_SHOWN = 5;   // gateways named in the switch window; the rest are counted, and listed in the device window
function AwgSwitchSheet({ node, iface, to, commit, sent }) {
  useStore();
  const [busy, setBusy] = useState(false), [err, setErr] = useState(""), [srvBlk, setSrvBlk] = useState(null), [typed, setTyped] = useState("");
  const meta = Store.ifaceMeta(node, iface) || {};
  const peers = Store.recon.peers.filter(p => p.targets.some(t => t.node === node && t.iface === iface));
  const users = new Set(peers.filter(p => p.user_id != null).map(p => p.user_id)).size;
  const gws = peers.filter(p => (p.routes || []).length);
  const fwd = turnProxiesFor(node, iface);
  const cant = svc => (turnForkList().find(f => f.id === turnFork(svc)) || {}).awg3 === false;
  const blk = to !== "3.1" ? [] : (srvBlk || fwd.filter(tp => cant(tp.service)).map(tp => ({ service: tp.service, title: tp.title || "", fork: turnFork(tp.service) })));
  const others = fwd.filter(tp => !blk.some(b => b.service === tp.service)).length;
  const lowS = to === "3.1" && awgLowS({ ...(meta.awg_params || {}), ...(sent || {}) });
  const typeOk = !gws.length || typed.trim() === iface;
  const go = async () => {
    if (busy || blk.length || !typeOk) return;
    setBusy(true); setErr("");
    let r;
    try { r = await commit(); } catch (e) { r = { ok: false, error: String((e && e.message) || e) }; }
    if (r && !r.ok) {   // an accepted switch closed every window; a refusal stays here, naming what blocks it
      setBusy(false);
      if (r.code === "turn_awg3" && Array.isArray(r.turn_proxies)) setSrvBlk(r.turn_proxies);   // the notice above names them and says what to do
      else setErr(srvText(r) || T("save failed"));
    }
  };
  const devBtn = html`<button type="button" class="linkbtn" onClick=${() => pushModal(html`<${AwgDevicesSheet} node=${node} iface=${iface}/>`)}>${plural(peers.length, "device")}</button>`;
  const line = (tone, icon, body) => html`<div class=${"notice" + (tone ? " " + tone : "")}><${Ic} i=${icon}/><span>${body}</span></div>`;
  return html`<${Sheet} title=${to === "3.1" ? T("Switch {v1} to AmneziaWG 3.1", { v1: iface }) : T("Switch {v1} back to AmneziaWG 2.0", { v1: iface })} width=${620} noGuard=${true}
    foot=${html`<span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Cancel")}</button><button class="btn btn-danger"
      disabled=${busy || !!blk.length || !typeOk} title=${blk.length ? T("A turn proxy whose app carries AmneziaWG 2.0 only points here") : !typeOk ? T("Type {phrase} to confirm", { phrase: iface }) : null} onClick=${go}>${busy
        ? html`<span class="spin sm"></span>${T("Working…")}` : to === "3.1" ? T("Switch to 3.1") : T("Switch back to 2.0")}</button>`}>
    ${gws.length ? html`<div class="notice danger awgsw-gw"><${Ic} i="warn"/><div>
      <div>${T("Network gateways on {v1} — the networks behind each one go dark until it imports the new config:", { v1: iface })}</div>
      <ul class="awgsw-list">${gws.slice(0, GW_SHOWN).map(p => html`<li key=${p.id}><b>${p.title || T("Untitled")}</b> <span class="mono faint">${(p.routes || []).join(", ")}</span></li>`)}
        ${gws.length > GW_SHOWN ? html`<li class="awgsw-more"><button type="button" class="linkbtn" onClick=${() => pushModal(html`<${AwgDevicesSheet} node=${node} iface=${iface}/>`)}>${T("…and {v1} more", { v1: gws.length - GW_SHOWN })}</button></li>` : null}</ul></div></div>` : null}
    ${blk.length ? html`<div class="notice danger"><${Ic} i="warn"/><div>
      <div>${T("The panel refuses this switch while these turn proxies point at {v1} — their app carries AmneziaWG 2.0 only:", { v1: iface })}</div>
      <ul class="awgsw-list">${blk.map(b => { const lp = (String(b.service).match(/-(\d+)$/) || [])[1];   // the proxy's own listen port, which its service name ends in
        return html`<li key=${b.service}><b>${b.title || forkLabel(b.fork)}</b> <span class="faint">${forkLabel(b.fork)}${lp ? " · :" + lp : ""}</span></li>`; })}</ul>
      <div>${T("Point each at a 2.0 interface, or delete it, and switch once the node has applied that.")}</div></div></div>` : null}
    ${line("warn", "users", peers.length
      ? html`${T("Every device on {v1} needs the new config and cannot connect until it imports it.", { v1: iface })} ${users
          ? Trich("Affected: {v1} of {v2}.", { v1: devBtn, v2: plural(users, "gen|user") }) : Trich("Affected: {v1}.", { v1: devBtn })}`
      : T("No device is on this interface yet — nothing to re-import."))}
    ${nodeStale(node) ? line("warn", "clock", T("{v1} is not reporting — the switch applies when it is back. Until then its clients keep working on the old config, and new QR codes already show the new one.", { v1: Store.nodeName(node) })) : null}
    ${/* what follows by itself, and what it does not — one notice, a line per fact */""}
    <div class="notice"><${Ic} i="info"/><ul class="awgsw-list awgsw-facts">
      <li>${subFeatureOn() ? T("Subscription pages and the panel's QR codes show the new config at once; each device still has to import it.")
        : T("The panel's QR codes show the new config at once; each device still has to import it.")}</li>
      ${others ? html`<li>${T("Turn proxies forwarding here: {v1} — their links carry the new config, and their users re-import it too.", { v1: others })}</li>` : null}
      ${lowS ? html`<li>${T("One of S1–S4 is below 12, which header protection refuses — the switch draws new ones.")}</li>` : null}
      ${to === "3.1" ? html`<li>${awg3Apps()}</li>` : null}
    </ul></div>
    ${gws.length ? html`<label class="confirm-type"><span>${typeToConfirm(iface)}</span>
      <input class="ctype-input" type="text" spellcheck="false" autocomplete="off" placeholder=${iface} value=${typed}
        onInput=${e => setTyped(e.target.value)} onKeyDown=${e => { if (e.key === "Enter") go(); }}/></label>` : null}
    ${err ? html`<div class="formmsg err">${err}</div>` : null}
  <//>`;
}
const awgTail = " · AWG";   // i18n-keys: a protocol acronym, appended to the already-translated summary
const natTail = " · NAT";   // …and the NAT source card, which now lives in the same section
/* The disguise of an AmneziaWG interface (docs/AWG-MIMICRY-PLAN.md §3.1, §5) — what mimicOf reads from I1–I5, as the picker
   names it, as the Advanced summary names it, and what a failed mimicCheck means. One function per key: a key a ternary picks
   is never a key (memory i18n-bare-gate). */
const MIMIC_NAME = { off: () => T("mimic|Off"), quic: () => "QUIC (HTTP/3)", dns: () => T("DNS query"),   // i18n-keys: a protocol name
  builtin: () => T("Built-in"), custom: () => T("mimic|Custom") };
const MIMIC_TAIL = { off: () => T("disguise: off"), quic: () => T("disguise: QUIC"), dns: () => T("disguise: DNS"),
  builtin: () => T("disguise: built-in"), custom: () => T("disguise: custom") };
const mimicWhy = (k, c) => c.why === "big" ? T("{v1}: a random part is at most 1000 bytes — split it, like <r 1000><r 214>.", { v1: k })
  : c.why === "c" ? T("{v1}: <c> is gone from AmneziaWG 3.x, and apps refuse the whole config.", { v1: k })
  : c.why === "t2" ? T("{v1}: <t> appears twice — once per packet at most.", { v1: k })
  : c.why === "ctl" ? T("{v1}: holds a character apps cannot read — a line break, a tab, or anything outside plain ASCII.", { v1: k })
  : c.why === "huge" ? T("{v1}: more than one UDP packet can carry (65,507 bytes).", { v1: k })
  : c.why === "long" ? T("{v1}: longer than 4096 characters.", { v1: k })
  : T("{v1}: apps cannot read {v2} — use <b 0x…>, <r N>, <rc N>, <rd N> or <t>.", { v1: k, v2: c.tag });
const MIMIC_BIG = 1232;            // a packet above this may be split on a 1280-byte path (plan §5)
const MIMIC_MONTH = 30 * 24 * 30;  // handshakes a month for a device that stays connected: one every 2 minutes
/* The picker and the lines under it. `eff` = the five lines Save would leave (a blank cell keeps the record's: the update
   merges), `was` = the record's, `port` = the listen port in the form. */
export function MimicPick({ eff, was, port, peers, restart, bad, onPick }) {
  const mim = mimicOf(eff), changed = MIMIC_KEYS.some(k => String(eff[k] ?? "") !== String(was[k] ?? ""));
  const size = ([a, b]) => T("1 packet, {v1}–{v2} bytes", { v1: fmtNum(a), v2: fmtNum(b) });
  const opts = [
    { value: "off", label: html`${MIMIC_NAME.off()} <span class="faint">${T("no packets before the handshake")}</span>` },
    { value: "quic", label: html`${MIMIC_NAME.quic()} <span class="faint">${size(MIMIC_PRESETS.quic.sizes)}</span>` },
    { value: "dns", label: html`${MIMIC_NAME.dns()} <span class="faint">${size(MIMIC_PRESETS.dns.sizes)}</span>` },
    { value: "builtin", label: html`${MIMIC_NAME.builtin()} <span class="faint">${plural(MIMIC_BUILTIN_SIZE[0], "packet")}, ${fmtNum(MIMIC_BUILTIN_SIZE[1])} ${pluralWord(MIMIC_BUILTIN_SIZE[1], "byte")}</span>` },
    ...(mim === "custom" ? [{ value: "custom", label: MIMIC_NAME.custom(), disabled: true }] : []),
  ];
  const pk = MIMIC_KEYS.map(k => [k, mimicCheck(eff[k])]).filter(([, c]) => c.ok && c.bytes);
  const bytes = pk.reduce((n, [, c]) => n + c.bytes, 0), big = pk.find(([, c]) => c.bytes > MIMIC_BIG);
  const lp = String(port || "").trim(), fit = MIMIC_PRESETS[mim] && MIMIC_PRESETS[mim].port;
  const line = (t, cls) => html`<p class=${"hint mimic-line" + (cls ? " " + cls : "")}>${t}</p>`;
  // what Save does to the devices (F1: each side sends its own I1–I5, so nobody is cut; a config carries the new set once issued)
  const dev = plural(peers, "device"), preset = mim === "quic" || mim === "dns";   // a protocol it looks like
  const savedLine = () => !peers
    ? (mim === "off" ? T("Configs issued from now on carry no disguise.") : preset ? T("Configs issued from now on are disguised as {v1}.", { v1: MIMIC_NAME[mim]() })
      : T("Configs issued from now on carry the I1–I5 below."))
    : mim === "off" ? T("On Save, devices keep working. Configs issued or re-imported from now on carry no disguise. Devices on this interface keep their current one until re-imported ({v1}).", { v1: dev })
    : preset ? T("On Save, devices keep working. Configs issued or re-imported from now on are disguised as {v1}. Devices on this interface keep their current disguise until re-imported ({v2}).", { v1: MIMIC_NAME[mim](), v2: dev })
    : T("On Save, devices keep working. Configs issued or re-imported from now on carry the I1–I5 below. Devices on this interface keep their current ones until re-imported ({v1}).", { v1: dev });
  return html`<div class="mimic">
    <div class="mimic-row"><span class="mimic-lbl">${T("Disguise as")}</span>
      <${Dropdown} className="selwrap mimic-dd" value=${mim} options=${opts} short=${() => MIMIC_NAME[mim]()} ariaLabel=${T("Disguise as")} onChange=${onPick}/></div>
    ${bad ? line(bad, "err") : html`
      ${line(pk.length ? T("The disguise sends before each handshake: {v1}, {v2} — about {v3} a month for a device that stays connected.",   // the bytes counted as the packets are: «226 байт», «1 232 байта» (q189 RU pass)
        { v1: plural(pk.length, "packet"), v2: fmtNum(bytes) + " " + pluralWord(bytes, "byte"), v3: fmtBytes((bytes + 28 * pk.length) * MIMIC_MONTH) }) : T("No packets before the handshake."))}
      ${big ? line(T("{v1} is {v2} — above 1232 it may be split on a 1280-byte path, and split packets stand out.", { v1: big[0], v2: fmtNum(big[1].bytes) + " " + pluralWord(big[1].bytes, "byte") }), "warnish") : null}
      ${mim === "builtin" ? line(T("The set every swgPanel install ships, the same on every server.")) : null}
      ${fit && lp && +lp !== fit ? line(T("QUIC looks most natural on UDP 443 — this interface listens on {v1}.", { v1: lp })) : null}
      ${mim !== "off" ? line(T("Changes only what the packets before each handshake look like. It does not help where only listed addresses are allowed — a TURN server is the way there.")) : null}
      ${changed ? line(html`${savedLine()}${restart
          ? " " + T("The interface restarts; connected devices reconnect in about 15 seconds.") /* measured 15.2–15.4 s, WireGuard's rekey after silence (q189 V-FEAT-A F6) */ : ""}`, "mimic-save") : null}`}
  </div>`;
}
// «WDTT is switched off in Settings → Turn proxies» — the place is a link there.
function offLine(kind) {
  const [before, after] = Tsplit("{v1} is switched off in {link}. Switch on one of its servers there to create it here.", "link", { v1: kind === "wdtt" ? "WDTT" : "CSQTT" });
  return html`${before}<button type="button" class="linkbtn" onClick=${() => goSettings("turn")}>${T("Settings") + " → " + T("Turn proxies")}</button>${after}`;
}
export function LoadIfaceSheet({ node, pre, ghost, back }) {
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const isBridge = nrec.kind === "docker" && (nrec.net_mode || "host") === "bridge";   // only bridge needs port publishing
  const _defProto = (pre && pre.proto) || "wg";   // WireGuard is the default base for a new interface
  const [proto, setProto] = useState(_defProto);   // wg | awg | wdtt | existing
  const sugAwg = suggestIface(node, "awg"), sugWg = suggestIface(node, "wg");   // auto-suggested names (per base)
  // WDTT name + subnet suggestions (next free wdttN + a free 10.66.N.1/24, avoiding other WDTT instances).
  // Ports use the SHARED suggestPort() — WDTT instances are now counted in usedPortsOn(), so a 2nd wdtt on the
  // node never clashes on its DTLS listen or its internal wg-port (nor with any interface / turn-proxy).
  // nextWdttName(), NOT a local scan of snap.wdtt: the readback only lists servers the node is already RUNNING,
  // so while one is still being created this handed out its name a second time — and /api/wdtt/set is an upsert,
  // so creating a second WDTT back-to-back silently overwrote the first ("the second one never appears"). The
  // ports and subnet below never had the bug because they use the shared suggestPort/suggestSubnet, which
  // already count the desired set and the in-flight ones; the name had a bespoke copy that did not.
  const sugWdtt = nextWdttName(node);
  const sugWdttNet = suggestSubnet(node);   // WDTT takes the SAME subnet form as wg/awg (10.X.0.0/24, fleet-unique); the server .1 is derived on save
  const sugWdttListen = suggestPort(node, "turn");                        // external DTLS (turn-proxy family)
  const sugWdttWg = suggestPort(node, "turn", [sugWdttListen]);           // internal userspace-WG port (≠ the listen)
  const [iface, setIface] = useState((pre && pre.iface) || (_defProto === "wdtt" ? sugWdtt : _defProto === "awg" ? sugAwg : sugWg)); const [subnet, setSubnet] = useState((pre && pre.subnet) || ((pre && pre.proto) === "wdtt" ? sugWdttNet : suggestSubnet(node)));
  // `pre.port` — a RECREATE knows the port the interface actually had; only a fresh create should be handed a
  // suggestion. Without this the sheet ignored what openRecreateRekey passed and offered the next free port,
  // so an interface that had lived on 443 came back on 51821 and every client needed a new endpoint anyway.
  const [host, setHost] = useState(""); const [port, setPort] = useState(String((pre && pre.port) || ((pre && pre.proto) === "wdtt" ? sugWdttListen : suggestPort(node, "iface"))));
  // WDTT server forks the operator has enabled. A fork with no PUBLISHED build has nothing for a node to
  // install, so it is offered but not selectable — visible (it exists, and a build may land) with the reason
  // attached, instead of silently creating a server that can never come up.
  const _wdttForks = enabledTurnForks().filter(f => f.kind === "wdtt");
  const _forkBuildable = f => (f.wdtt_versions || []).length > 0;
  const [wgPort, setWgPort] = useState(String(sugWdttWg)); const [fork, setFork] = useState(((_wdttForks.find(f => (f.wdtt_versions || []).length) || _wdttForks[0] || {}).id) || "amurcanov");   // WDTT: internal userspace-WG port + which server fork (default = first enabled one that has a build)
  // WDTT is a turn-family fork → needs turn management on this node AND at least one WDTT fork enabled (else there's
  // nothing to create) — if every WDTT fork is disabled in Settings, don't offer the WDTT protocol at all.
  const turnHere = turnEnabled() && nrec.turn_manage && nrec.turn_arch_ok !== false;
  const wdttOk = turnHere && enabledTurnForks().some(f => f.kind === "wdtt");
  // A kind missing here only because every fork of it is off in Settings: its chip stays, dimmed, and a tap says where it is
  // switched on — no word unasked, for an owner who switched it off on purpose (docs/CSQTT-LEFTOVERS-1814-PLAN.md §4).
  const forksOff = kind => turnHere && turnForkList().some(f => f.kind === kind && !f.hidden) && !enabledTurnForks().some(f => f.kind === kind);
  const [offKind, setOffKind] = useState("");
  const isWdtt = proto === "wdtt";
  // csqtt — a SELF-CONTAINED raw-IP TUN server, created as its own interface exactly like WDTT (peers target it).
  // Same gate (turn-managed node + csqtt enabled). It takes a subnet like wg/awg (server .1 derived), a UDP DTLS
  // listen, and a password cap — but NO fork (single binary) and NO internal WG port (raw TUN, no WireGuard).
  const sugCsqtt = nextCsqttName(node);
  const sugCsqttNet = suggestSubnet(node);
  const sugCsqttListen = suggestPort(node, "turn");
  const [maxPw, setMaxPw] = useState("500");
  // csqtt fork picker. One fork ships today (amurcanov), but people are building others and the catalog is
  // already fork-shaped — so the instance carries its fork from the start rather than being retrofitted later.
  const _csqttForks = enabledTurnForks().filter(f => f.kind === "csqtt");
  const csqttOk = turnHere && _csqttForks.length > 0;
  const [cfork, setCfork] = useState((_csqttForks[0] || {}).id || "csqtt");
  const [cguard, setCguard] = useState({ lock: true, dtls: true });   // a new csqtt server: both protections on (csqtt-26); sent only when one is off — the panel's create turns both on for a server that starts on 2.6
  const [cline, setCline] = useState(CSQTT_CREATE_LINE);   // csqtt version — a new server is never 2.1 (the Version list below leaves it out). Untouched, the
  // save names no line: /api/csqtt/set makes a new server on 2.5 (APP_LINE), and a name it already holds keeps its line
  const isCsqtt = proto === "csqtt";
  const _idf = (Store.panelSettings || {}).interface_defaults || {};   // panel-wide new-interface defaults
  // `pre.dns` / `pre.keepalive` — a RECREATE knows what the interface was serving; only a fresh create takes
  // the panel-wide default. The sheet posts all three unconditionally, so an unseeded field is not a blank
  // the server ignores, it is the default overwriting what the operator chose. See openRecreateRekey.
  const [dns, setDns] = useState(pre && pre.dns != null ? pre.dns : (_idf.dns || ["1.1.1.1"]).join(", ")); const [mtu, setMtu] = useState(String((pre && pre.mtu) || _idf.mtu || 1280)); const [ka, setKa] = useState(String(pre && pre.keepalive != null ? pre.keepalive : (_idf.keepalive || 25)));
  const [reach, setReach] = useState((pre && pre.reach) || _idf.reach || "user");   // device access (§10.6): a recreate keeps the level it had (§11.2 F1); a fresh create takes the panel-wide default
  // The AmneziaWG version (docs/AWG3-PLAN.md §7.7, D-default): a recreate keeps the one it had; a fresh create starts on the panel-wide
  // preset — 2.0 unless Settings says 3.1, and 2.0 wherever the panel would refuse 3.1 here (its reason is said under the switch).
  const no31 = nrec.awg31_no ? srvText(nrec.awg31_no) : "";
  const [gen, setGen] = useState(() => (pre && pre.gen) || (_idf.awg_gen === "3.1" && !no31 ? "3.1" : "2.0"));
  const [conf, setConf] = useState("");
  const ips = ipChoices(nrec);
  // No creation seed: a new interface starts on AUTO and INHERITS the node's default exit live, exactly as
  // a blank egress IP already inherits the node's default IP. Nothing is copied at creation, so nothing can
  // go stale, and changing the node default moves every interface that never made its own choice.
  const [eg, setEg] = useState(() => egressInit({}));
  const [blk, setBlk] = useState(() => defaultBlockFor(node));   // Filters & abuse — seeded from each category's default_on once the catalog loads
  const blkSeeded = useRef(false);
  useEffect(() => { loadBlockCatalog().then(() => { if (blkSeeded.current) return; blkSeeded.current = true; setBlk(defaultBlockFor(node)); }); }, []);
  const [disc, setDisc] = useState({ routing: true, filters: false, advanced: false });   // collapsible sections; Routing opens by default (only shown in Smart mode)
  const tog = k => setDisc(d => ({ ...d, [k]: !d[k] }));
  // endpoint host: dropdown of the node's known IPs (default the first), last entry = a free-text "Custom IP / Host…"
  const _preEp = pre && pre.endpoint;
  const [hostSel, setHostSel] = useState(_preEp ? (ips.includes(_preEp) ? _preEp : "__custom__") : (ips[0] || "__custom__"));
  // a WDTT / csqtt server's host: Auto until someone picks one (F45: the preselected address used to be bound for good)
  const [srvSel, setSrvSel] = useState(() => _preEp ? hostSel : turnHostInit(node, (nrec.endpoint_hosts || [])[0]));
  const [hostCustom, setHostCustom] = useState(_preEp && !ips.includes(_preEp) ? _preEp : "");
  const srvAuto = srvSel === HOST_AUTO, srvHost = turnHostVal(node, srvSel, hostCustom);
  // A WDTT/csqtt server listens for that host: on it when it lands on the box, else on every address (useListenState) —
  // or on the one address picked under Listen on.
  const [pin, setPin] = useState("");
  const lst = useListenState(node, (isWdtt || isCsqtt) ? srvHost : "", "", "", pin);
  const pickProto = p => { setOffKind("");   // switching base re-suggests the name only if the field is still an untouched suggestion
    const untouched = iface === sugAwg || iface === sugWg || iface === sugWdtt || iface === sugCsqtt || !iface.trim();
    if (p !== "existing" && untouched) setIface(p === "wg" ? sugWg : p === "wdtt" ? sugWdtt : p === "csqtt" ? sugCsqtt : sugAwg);
    if (p === "wdtt") {   // WDTT: seed the subnet + collision-free DTLS listen + internal-WG ports
      if (!subnet.trim() || subnet === suggestSubnet(node)) setSubnet(sugWdttNet);
      if (!port.trim() || port === String(suggestPort(node, "iface"))) setPort(String(sugWdttListen));
      setWgPort(String(sugWdttWg));
    } else if (p === "csqtt") {   // csqtt: seed the subnet + collision-free UDP DTLS listen (no internal WG port)
      if (!subnet.trim() || subnet === suggestSubnet(node)) setSubnet(sugCsqttNet);
      if (!port.trim() || port === String(suggestPort(node, "iface"))) setPort(String(sugCsqttListen));
    } else if (port === String(sugWdttListen) || port === String(sugCsqttListen)) {   // switching away from a turn kind → restore the interface listen port
      setPort(String(suggestPort(node, "iface")));
    }
    setProto(p);
  };
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false);
  // "Adopt existing" is a MODE, not a protocol: the same wg/awg/wdtt row above chooses the type either way.
  // As a fourth chip it forced a second identical type row underneath — the same three names twice, in two
  // different styles, one of them meaning something else.
  const [adoptMode, setAdoptMode] = useState(false);
  const existing = adoptMode;
  // Adopting BY PATH — the same choice the adopt sheet offers, because it is the same decision: what is this
  // interface? "auto" used to be inferred from the conf, which is fine for wg/awg but says nothing about WDTT.
  const exWdtt = existing && proto === "wdtt";
  const fail = t => { setBusy(false); setMsg({ k: "err", t }); };
  const save = async () => {
    setBusy(true); setMsg({ k: "work", t: T("requesting…") });
    /* ONE GATE FOR EVERY BRANCH THAT SHIPS ROUTING. wdtt, csqtt and wg/awg all spread `egressBody(eg)` into
       their create call; only the adopt branch (`existing`) ships none, which is why the foot's `disabled`
       carries the same `!existing` — the two now say it in the same words. This check used to live INSIDE
       the wg/awg branch, so its two neighbours rested entirely on the button being disabled: one edit to
       that expression, or a fifth branch added below, and a wdtt/csqtt create would have shipped the rules
       as they stood BEFORE the operator's unapplied text, silently. Before the vault prompt on purpose —
       a save that is about to be refused should not ask for a passphrase first. */
    if (!existing) { const ee = egressSaveBlock(eg, nrec.routing_mode || "kernel"); if (ee) return fail(ee); }
    // Recreating a ghost rekeys its peers in the background once the fresh interface returns — the ONE moment the
    // browser holds each new private key. Unlock the vault UP FRONT so those fresh configs are captured as they're
    // rekeyed (re-viewable in the panel + served on subscription pages) instead of being lost on the next reload.
    // Proceed either way: if the operator skips, the prompt has already spelled out that the peers will be stranded.
    if (ghost && !existing && Store.storeMode === "encrypted" && (ghost.peers || []).length && !subSKCached()) {
      const n = ghost.peers.length;
      await ensureVaultUnlocked({
        title: T("Unlock to capture the rekeyed configs"),
        reason: T("Recreating {v1} gives its {v2} brand-new keys once it's back. Unlock your encryption key now so each fresh config is captured the moment it's rekeyed — then it stays re-viewable in the panel and is served on the users' subscription pages.", { v1: ghost.iface, v2: plural(n, "device") }),
        consequence: T("the interface is recreated and its devices are rekeyed, but their new configs are NOT captured — they can't be re-viewed or served on subscription pages, and you'd have to hand every client a fresh QR by other means. (Unlock later in this same tab before reloading and they're still saved; after a reload the new keys are gone for good.)"),
      });
      setMsg({ k: "work", t: T("requesting…") });   // the prompt may have taken a while → restore the working state
    }
    let r;
    if (existing) {
      if (proto === "wdtt") {
        // Hand the typed directory to the SAME sheet a discovered dormant install opens: it owns the fork,
        // name, ports and subnet this adoption needs, and posts /api/wdtt/adopt (adopt_config_dir), which is
        // the path that actually seeds a WDTT take-over. The old form posted ifaceOnboard — the wg/awg
        // endpoint — so typing a WDTT directory here never completed an adoption in the first place.
        const c = conf.trim();
        if (!c.startsWith("/")) return fail(T("Enter the absolute path to the server's config directory (the one holding wg-keys.dat)."));
        setBusy(false); closeModal();
        openModal(html`<${AdoptDormantWdttSheet} node=${node} nrec=${nrec}
          d=${{ config_dir: c.replace(/\/+$/, ""), fork: "", store: "", users: [], listen_port: 0, wg_port: 0 }}/>`);
        return;
      }
      // A csqtt server is adopted from its CARD on the node page (the node finds it and reports it), not by
      // typing a path here: it owns its raw TUN, so there is no .conf to point at.
      if (proto === "csqtt") return fail(T("A csqtt server is adopted from its card on the node page — the node finds it and offers it there."));
      const c = conf.trim();
      if (!c.startsWith("/")) return fail(T("Enter the absolute path to the interface's .conf."));
      const base = (c.split("/").pop() || "").replace(/\.conf$/i, "");   // seed the name from the filename
      r = await api.ifaceOnboard({ node, iface: base, protocol: proto, conf: c, endpoint_host: host.trim() });
    } else if (isWdtt) {
      // WDTT interface: ONE record — this writes the same /api/wdtt/set the Turn-proxies card edits.
      const nm = iface.trim();
      const _ne = turnIfaceNameError(node, nm, "wdtt"); if (_ne) return fail(_ne);
      if (!/^\d{1,3}(\.\d{1,3}){3}\/\d{1,2}$/.test(subnet.trim())) return fail(T("Enter the tunnel subnet as CIDR, e.g. 10.8.0.0/24."));
      if (wgPort.trim() && !/^\d+$/.test(wgPort.trim())) return fail(T("Internal WG port must be a number."));
      // Endpoint host/IP + Listen port = the turn-proxy (DTLS) side → compose the WDTT server's -listen from them
      // (blank host → 0.0.0.0, all interfaces). The interface side binds 127.0.0.1:<internal wg port>, not shown.
      // The form takes the SUBNET (10.8.0.0/24) like wg/awg; the server lives on the first host (.1) — derive it here.
      const _dtlsHost = srvHost.trim() || "0.0.0.0";
      r = await api.wdttSet({ node, iface: nm, wg_addr: subnetServerAddr(subnet.trim()), listen: _dtlsHost + ":" + (port.trim() || "56000"), host_auto: srvAuto,
        wg_port: wgPort.trim() || "56001", fork, block: blk, reach, ...(pin ? { bind_ip: pin } : {}), ...egressBody(eg) });   // carry the routing mode + filters chosen at create time (same as edit)
    } else if (isCsqtt) {
      // csqtt interface: ONE record — writes the same /api/csqtt/set the Turn-proxies card edits. Raw-TUN, so no
      // internal WG port and no fork; takes the SUBNET like wg/awg (server .1 derived), a UDP DTLS listen, a pw cap.
      const nm = iface.trim();
      const _ne = turnIfaceNameError(node, nm, "csqtt"); if (_ne) return fail(_ne);
      if (!/\/24$/.test(subnet.trim())) return fail(T("csqtt needs a /24 tunnel subnet, e.g. 10.66.67.0/24."));
      if (maxPw.trim() && !/^\d+$/.test(maxPw.trim())) return fail(T("Max passwords must be a number."));
      const _lHost = srvHost.trim() || "0.0.0.0";
      r = await api.csqttSet({ node, iface: nm, tun_addr: subnetServerAddr(subnet.trim()), listen: _lHost + ":" + (port.trim() || "46000"), host_auto: srvAuto,
        fork: cfork, max_passwords: maxPw.trim() || "500", block: blk, reach, ...(pin ? { bind_ip: pin } : {}), ...(csqttForkLine(cfork) ? { line: csqttForkLine(cfork) } : cline !== CSQTT_CREATE_LINE ? { line: cline } : {}),
        ...(!csqttForkLine(cfork) && !(cguard.lock && cguard.dtls) ? { ice_lock: cguard.lock, dtls_only: cguard.dtls } : {}), ...egressBody(eg) });
    } else {
      const nm = iface.trim();
      if (!nm || /[\s/]/.test(nm)) return fail(T("Interface name is required (no spaces or /)."));
      if (!/^\d{1,3}(\.\d{1,3}){3}\/\d{1,2}$/.test(subnet.trim())) return fail(T("Enter the tunnel subnet as CIDR, e.g. 10.8.0.0/24."));
      if (port.trim() && !/^\d+$/.test(port.trim())) return fail(T("Listen port must be a number."));
      const hostVal = ipPickerVal(hostSel, hostCustom);
      r = await api.ifaceCreate({ node, iface: nm, protocol: proto, subnet: subnet.trim(), endpoint_host: hostVal,
        listen_port: port.trim(), dns: dns.trim(), mtu: mtu.trim(), keepalive: ka.trim(), block: blk, reach, ...egressBody(eg),
        // the AmneziaWG version only when it is not the plain 2.0 create: 3.1 asked for, or a 3.1 interface recreated at 2.0 — by
        // the recreate flow, or by typing the name of a missing one, whose record the panel brings back with it
        ...(proto === "awg" && (gen === "3.1" || (pre && pre.gen === "3.1") || awgDict3(((nrec.missing_ifaces || {})[nm] || {}).awg_params)) ? { awg_gen: gen } : {}) });
    }
    if (!r.ok) return fail(srvText(r) || T("Request failed."));
    reportDropped(r);   // §5.4 — create carries a routing block too (the new-interface sheet has the field)
    // optimistic: show the card — WITH the details just entered — the instant Create is clicked (use the
    // component-scoped state vars, not the else-block locals). Onboarding doesn't know subnet/port yet.
    const _newName = existing ? (conf.trim().split("/").pop() || "").replace(/\.conf$/i, "") : iface.trim();
    if (_newName) Store.ifaceNew[node + "|" + _newName] = existing
      ? { type: null, at: Date.now() }
      : { type: proto, subnet: subnet.trim(), port: port.trim(), endpoint: isWdtt || isCsqtt ? srvHost : ipPickerVal(hostSel, hostCustom), at: Date.now(),
          ...(proto === "awg" && gen === "3.1" ? { gen: "3.1" } : {}) };
    if (ghost && !existing) Store.ghostRekey[node + "|" + _newName] = { peers: ghost.peers || [], at: Date.now() };   // phase 2: rekey these once the fresh iface is live
    closeModal(); Store.apply(); await Store.poll();
    if (!existing && !isWdtt && !isCsqtt && isBridge) { openModal(html`<${BridgePortSheet} iface=${_newName} port=${port.trim()}/>`); return; }
    toast(ghost ? ((ghost.peers || []).length === 1
        ? T("Recreating {v1} — keep this tab open and its 1 device is rekeyed automatically once it's back; otherwise rekey it from its device view. Then hand out the fresh config.", { v1: _newName })
        : T("Recreating {v1} — keep this tab open and its {v2} are rekeyed automatically once it's back; otherwise rekey each from its device view. Then hand out the fresh configs.", { v1: _newName, v2: plural((ghost.peers || []).length, "device") }))
                : (existing ? T("Onboarding requested — applies on the node's next sync.") : T("Interface creation requested — applies on the node's next sync.")), "ok", ghost ? 6000 : 3600);
  };
  // subnets must be UNIQUE across the fleet (the mesh routes by subnet) → warn + block Save on a duplicate. Skip
  // for onboarding (the node reports its own subnet) and for a ghost recreate (same iface, its subnet is expected).
  const _subConflict = (!existing && !ghost && subnet.trim()) ? subnetFleetConflict(subnet.trim(), null, null) : null;
  // The NAME had no collision check at all — only the suggestion avoided taken names, so anything typed (or a
  // name reused deliberately) went straight through. The costly case is an UNMANAGED server already holding it:
  // upstream WDTT compiles in "wdtt0", so creating our own wdtt0 beside one leaves two servers fighting over the
  // interface — ours bound to its port while the device carries the foreign subnet, and neither serving.
  // Skipped for adopt (`existing`, keyed by conf path) and for a ghost recreate, which reuses its name by design.
  const _nameTaken = (!existing && !ghost && iface.trim()) ? (() => { const nm = iface.trim();
    if ((Store.describe[node] || {})[nm] || (nrec.wdtt_cfg || {})[nm] || (nrec.csqtt_cfg || {})[nm]
        || ((Store.stats[node] || {}).wdtt || []).some(w => w && w.iface === nm)
        || ((Store.stats[node] || {}).csqtt || []).some(c => c && c.iface === nm)) return "managed";
    if ((nrec.iface_candidates || []).some(c => c && c.name === nm)) return "unmanaged";
    return null; })() : null;
  const nameErr = _nameTaken === "managed" ? T("An interface named {v1} already exists on this node.", { v1: iface.trim() })
    : _nameTaken === "unmanaged" ? T("{v1} is already on this node but isn't managed by the panel — Adopt it instead (its keys and devices are kept).", { v1: iface.trim() })
    : null;
  // live port-collision checks (new interface → no own ports). WDTT also needs its DTLS ≠ internal WG port.
  const pperr = portErrMsg(node, port, []);
  const wgperr = isWdtt ? ((port.trim() && wgPort.trim() && Number(port) === Number(wgPort)) ? T("The DTLS port and internal WG port must differ.") : portErrMsg(node, wgPort, [])) : null;
  return html`<${Sheet} title=${ghost ? T("Recreate & rekey · {iface}", { iface: ghost.iface }) : T("Create new interface")} onBack=${back || null}
    foot=${footRow({ onCancel: back || closeModal, disabled: busy || !!nameErr || !!_subConflict || !!pperr || !!wgperr || (!existing && !!egressSaveBlock(eg, nrec.routing_mode || "kernel")), title: (nameErr || pperr || wgperr || (_subConflict ? T("This subnet is already in use in the fleet") : (!existing && egressSaveBlock(eg, nrec.routing_mode || "kernel")))) || "", onAction: save, action: ghost ? T("Recreate & rekey") : (existing ? T("Adopt") : T("Create")) })}>
    ${/* ⚠️ THE PROVENANCE LINE HAS TO MATCH WHERE THE VALUES CAME FROM. "(inferred from the peers)" was true
         when this sheet guessed the protocol from a peer's target type and the port from a suggestion. A WARM
         ghost is now pre-filled from the interface's own saved config — port, MTU, DNS, keepalive, endpoint
         and its AmneziaWG band — so that parenthetical told the operator to distrust the one thing they
         should trust, on the very screen that asks them to review it. The COLD path still infers, and still
         says so. And with nothing deployed there is no client to re-import: saying "every client must" of
         zero clients is an instruction nobody can follow. */""}
    ${ghost ? html`<div class="notice danger" style="margin-bottom:16px"><${Ic} i="warn"/><span>${
      ghost.warm && !ghost.total
        ? Trich("Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — only recreated with a *new server key*. No device is on it, so no client is affected. The settings below are its *last saved config* — review them and recreate.", { iface: ghost.iface, node: Store.nodeName(node) })
      : ghost.warm
        ? Trich("Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — only recreated with a *new server key*. Its *{count}* will be rekeyed once it's back, so *every client must re-import* a fresh QR / config. The settings below are its *last saved config* — review them and recreate.", { iface: ghost.iface, node: Store.nodeName(node), count: plural(ghost.total, "device") })
        : Trich("Interface *{iface}* is gone from {node} with *no recoverable key*, so it can't be restored — only recreated with a *new server key*. Its *{count}* will be rekeyed once it's back, so *every client must re-import* a fresh QR / config. Review the settings below (inferred from the devices) and recreate.", { iface: ghost.iface, node: Store.nodeName(node), count: plural(ghost.total, "device") })
    }</span></div>` : null}
    <div class="field"><label>${T("Protocol")}</label>
      <div class=${"chiprow" + (ghost ? "" : " proto3")}>
        <button class=${"chip c-wg" + (proto === "wg" ? " on" : "")} onClick=${() => pickProto("wg")}>WireGuard</button>
        <button class=${"chip c-awg" + (proto === "awg" ? " on" : "")} onClick=${() => pickProto("awg")}>AmneziaWG</button>
        ${ghost || !wdttOk ? null : html`<button class=${"chip c-wdtt" + (proto === "wdtt" ? " on" : "")} onClick=${() => pickProto("wdtt")}>WDTT</button>`}
        ${ghost || !csqttOk ? null : html`<button class=${"chip c-csqtt" + (proto === "csqtt" ? " on" : "")} onClick=${() => pickProto("csqtt")}>CSQTT</button>`}
        ${ghost ? null : [["wdtt", "WDTT"], ["csqtt", "CSQTT"]].filter(([k]) => forksOff(k)).map(([k, l]) => html`<button type="button" key=${"off:" + k}
          class="chip off" aria-expanded=${offKind === k} onClick=${() => setOffKind(o => o === k ? "" : k)}>${l}</button>`)}
        ${ghost ? null : html`<button type="button" class=${"adoptsw" + (adoptMode ? " on" : "")} aria-pressed=${adoptMode}
          title=${adoptMode ? T("Taking over an interface already on the node") : T("Create a new interface — switch on to take over one already on the node")}
          onClick=${() => setAdoptMode(v => !v)}>${T("Adopt existing")}</button>`}
      </div>
      ${offKind ? html`<div class="hint" style="margin-top:8px">${offLine(offKind)}</div>` : null}
      ${adoptMode ? html`<div class="hint" style="margin-top:8px">${T("Taking over an interface already on the node — its keys and devices are kept.")}</div>` : null}
    </div>
    ${proto === "awg" && !existing ? html`<${AwgGenField} value=${gen} onChange=${setGen} no3=${no31} no2="" node=${node} nrec=${nrec}/>` : null}
    ${existing ? html`<${Fragment}>
      ${exWdtt ? html`<div class="notice"><${Ic} i="info"/><span>${Trich("If the node has discovered this server it is quicker to adopt it from its *orphan card* on the node screen — the node has already read its fork, ports and identity. Point at the directory here when it hasn't: an install that was moved, renamed, or is stopped.")}</span></div>` : html`
      <div class="row2">
        <div class="field"><label>${T("Public endpoint host / IP")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input value=${host} onInput=${e => setHost(e.target.value)} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/><div class="hint">${T("What clients dial. Leave blank to use the node's detected address.")}</div></div>
      </div>`}
      <div class="field"><label>${exWdtt ? T("Config directory") : T("Config path")}</label><input autofocus value=${conf} onInput=${e => setConf(e.target.value)} placeholder=${exWdtt ? "/etc/wdtt" : (proto === "awg" ? "/etc/amnezia/amneziawg/awg0.conf" : "/etc/wireguard/wg0.conf")} autocomplete="off"/>${exWdtt ? html`<div class="hint">${T("The directory holding its")} <span class="mono">wg-keys.dat</span> ${T("— for an install the node hasn't discovered (moved, renamed, or stopped).")}</div>` : null}</div>
      ${(!exWdtt && nrec.kind === "docker") ? html`<div class="notice"><${Ic} i="info"/><span>${Trich("This node runs in a container, so it can only read paths inside it — a config elsewhere on the host is invisible from here. *The interface must be running*: the node then adopts it from the live interface (keys, devices, ports and AmneziaWG parameters, all fresher than any file). A stopped interface whose config the node can't read cannot be adopted.")}</span></div>` : null}
    <//>` : html`<${Fragment}>
      <div class="row2">
        <div class="field"><label>${T("Interface name")}</label><input autofocus=${!ghost} class=${nameErr ? "bad" : ""} value=${iface} onInput=${e => { if (!ghost) setIface(e.target.value); }} readOnly=${!!ghost} placeholder=${proto === "wg" ? "wg1" : proto === "wdtt" ? "wdtt1" : proto === "csqtt" ? "csqtt1" : "awg1"} autocomplete="off"/>${ghost ? html`<div class="hint">${T("Fixed — must match the devices that reference it.")}</div>` : nameErr ? html`<div class="hint err">${nameErr}</div>` : null}</div>
        <div class="field"><label>${T("Tunnel subnet (CIDR)")}</label><input class=${_subConflict ? "bad" : ""} value=${subnet} onInput=${e => setSubnet(e.target.value)} placeholder="10.8.0.0/24" autocomplete="off"/>${_subConflict ? html`<div class="hint err">${subnetTaken(_subConflict.iface, Store.nodeName(_subConflict.node))}</div>` : null}</div>
      </div>
      ${(!isWdtt && !isCsqtt) ? html`<div class="row2">
        <div class="field"><label>${T("Endpoint host / IP")}</label>
          <${IpPicker} ips=${ips} sel=${hostSel} setSel=${setHostSel} custom=${hostCustom} setCustom=${setHostCustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/>
          <div class="hint">${T("What clients dial")}</div></div>
        <div class="field"><label>${T("Listen port")}</label><input class=${pperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder="51820"/>${pperr ? html`<div class="hint err">${pperr}</div>` : null}</div>
      </div>` : null}
      ${isCsqtt ? html`<div class="row2">
        <div class="field"><label>${T("Endpoint host / IP")}</label>
          <${IpPicker} auto=${turnAutoLabel()} ips=${ips} sel=${srvSel} setSel=${setSrvSel} custom=${hostCustom} setCustom=${setHostCustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/>
          <${ListenHint} st=${lst} auto=${srvAuto && { host: srvHost }} hint=${T("What clients dial (over the VK relay)")} fallback=${turnDialFallback(node)}/></div>
        <div class="field"><label>${T("Listen port")}</label><input class=${pperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder="46000"/>${pperr ? html`<div class="hint err">${pperr}</div>` : html`<div class="hint">${T("UDP DTLS listen (outside)")}</div>`}</div>
      </div>
      <${ListenOnField} node=${node} value=${pin} onChange=${setPin}/>
      <${ListenNotice} st=${lst} auto=${srvAuto && node}/>
      <div class="row2">
        <div class="field"><label>${T("Server fork")}</label><${Dropdown} value=${cfork} onChange=${v => setCfork(v)} options=${forkOpts(_csqttForks)} ariaLabel=${T("Server fork")}/><div class="hint">${T("Which csqtt server implements this instance")}</div></div>
        <div class="field"><label>${T("Max devices")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— optional")}</span></label><input value=${maxPw} onInput=${e => setMaxPw(e.target.value)} placeholder="500"/><div class="hint">${T("Cap on simultaneous access passwords · blank = 500")}</div></div>
      </div>
      ${csqttForkLine(cfork) ? null : html`<${CsqttVersionField} node=${node} value=${cline} onChange=${setCline} lines=${(Store.csqttLines || []).filter(l => l !== CSQTT_DEFAULT_LINE)}/>
        ${csqttCreates26(node) ? html`<div class="seclabel">${T("Scanner protection")}</div>
        <${CsqttGuardFields} create=${true} lock=${cguard.lock} dtls=${cguard.dtls} setLock=${v => setCguard(g => ({ ...g, lock: v }))} setDtls=${v => setCguard(g => ({ ...g, dtls: v }))}/>` : null}`}` : null}
      ${isBridge ? html`<div class="notice warn" style="margin:-6px 0 16px"><${Ic} i="warn"/><span>${Trich("This docker node uses `bridge` networking — after creating you must publish this port in the node's `docker-compose.yml` ({ports}) and `up -d`, or clients can't reach it. (A host-networking node needs none of this.)", { ports: 'ports: "' + (port || "PORT") + ":" + (port || "PORT") + '/udp"' })}</span></div>` : null}
      ${isWdtt ? html`<div class="row2">
        <div class="field"><label>${T("Server fork")}</label><${Dropdown} value=${fork} onChange=${v => setFork(v)} ariaLabel=${T("Server fork")}
          options=${forkOpts(_wdttForks, f => _forkBuildable(f) ? "" : T("no build published yet"))}/><div class="hint">${T("Which WDTT server implements this instance")}</div></div>
        <div class="field"><label>${T("Endpoint host / IP")}</label>
          <${IpPicker} auto=${turnAutoLabel()} ips=${ips} sel=${srvSel} setSel=${setSrvSel} custom=${hostCustom} setCustom=${setHostCustom} placeholder=${T("vpn.xyz.com or 203.0.113.7")}/>
          <${ListenHint} st=${lst} auto=${srvAuto && { host: srvHost }} fallback=${turnDialFallback(node)}/></div>
      </div>
      <${ListenOnField} node=${node} value=${pin} onChange=${setPin}/>
      <${ListenNotice} st=${lst} auto=${srvAuto && node}/>
      <div class="row2">
        <div class="field"><label>${T("Listen port")}</label><input class=${pperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder="51820"/>${pperr ? html`<div class="hint err">${pperr}</div>` : html`<div class="hint">${T("DTLS listen (outside)")}</div>`}</div>
        <div class="field"><label>${T("Internal WG port")}</label><input class=${wgperr ? "bad" : ""} value=${wgPort} onInput=${e => setWgPort(e.target.value)} placeholder="56001"/>${wgperr ? html`<div class="hint err">${wgperr}</div>` : html`<div class="hint">${T("Loopback userspace-WG port (server-internal)")}</div>`}</div>
      </div>` : null}
      <${Fragment}><${EgressPicker} node=${node} value=${eg} onChange=${setEg} noRules=${true}/>
      ${eg.mode === "smart" ? html`<${Disclosure} title=${rulesTitle(node)} sumCls="route"
        summary=${rulesSummary(node, eg.rows, eg.catchAll)}
        open=${disc.routing} onToggle=${() => tog("routing")}>
        <${RoutingRules} node=${node} iface=${iface} blk=${blk} rows=${eg.rows || []} catchAll=${eg.catchAll} exitIps=${eg.exitIps} directIp=${eg.ip || ""} onChange=${(rows, catchAll, exitIps, ip) => setEg({ ...eg, rows, catchAll, exitIps, ip })}/>
      <//>` : null}
      <${ReachField} value=${reach} onChange=${setReach} create=${true}
        unvouched=${/* the build a create installs, as the catalog vouches for it (§11.2 F4) */ isWdtt ? !(_wdttForks.find(f => f.id === fork) || {}).reach_vouched
          : isCsqtt ? !(_csqttForks.find(f => f.id === cfork) || {}).reach_vouched : false}/>
      <${Disclosure} title=${T("Filters & abuse")} sumCls="on"
        summary=${blockActiveN(node, blk, eg.p2p) ? T("{v1} active", { v1: blockActiveN(node, blk, eg.p2p) }) : html`<span class="faint">${T("val|none")}</span>`}
        open=${disc.filters} onToggle=${() => tog("filters")}>
        <${BlockTraffic} node=${node} value=${blk} onChange=${setBlk} p2p=${eg.p2p} onP2p=${p => setEg(e => ({ ...e, p2p: p }))}/>
      <//>
      ${/* ⚠️ TWO NAMED SECTIONS, ONE ACCORDION. The tunnel settings are named after the PROTOCOL rather
            than left as a nameless run of fields, because the NAT source card now sits beside them and two
            unlabelled groups read as one long list. Sub-accordions were the other option and were not
            taken: only one protocol block can ever apply, so collapsing it would add a click to reach
            settings that are always relevant, and a summary of summaries says less than this one line. */""}
      ${(!isWdtt && !isCsqtt) ? html`<${Disclosure} title=${T("Advanced settings")} summary=${T("MTU · keepalive · DNS") + (natPinApplies(eg) ? natTail : "")}
        open=${disc.advanced} onToggle=${() => tog("advanced")}>
        <div class="field secdiv"><label>${proto === "awg" ? T("AmneziaWG settings") : T("WireGuard settings")}</label></div>
        <div class="row2">
          <div class="field"><label>MTU</label><input value=${mtu} onInput=${e => setMtu(e.target.value)} placeholder="1280"/><div class="hint">${T("Blank = 1280")}</div></div>
          <div class="field"><label>${T("Persistent keepalive (s)")}</label><input value=${ka} onInput=${e => setKa(e.target.value)} placeholder="25"/><div class="hint">${T("0 disables · blank = 25")}</div></div>
        </div>
        <div class="field"><label>DNS</label><input value=${dns} onInput=${e => setDns(e.target.value)} placeholder="1.1.1.1"/><div class="hint">${T("Comma-separated")}</div></div>
        <${NatSourcePick} node=${node} value=${eg} onChange=${setEg}/>
      <//>` : null}<//>
    <//>`}
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}
// Delete an interface — destructive, so gated behind typing "DELETE <iface>" (case-sensitive).
export function DeleteIfaceSheet({ node, iface }) {
  const [txt, setTxt] = useState(""); const [busy, setBusy] = useState(false);
  const phrase = T("DELETE {v1}", { v1: iface });
  const ok = txt === phrase;
  const del = async () => {
    if (!ok || busy) return;
    setBusy(true);
    const r = await api.ifaceDelete({ node, iface });
    if (!r.ok) { setBusy(false); return toast(srvText(r) || T("Failed to delete interface."), "err"); }
    const _m = Store.ifaceMeta(node, iface) || {};   // capture type/rows now — see the WDTT delete above
    Store.ifaceGone[node + "|" + iface] = { at: Date.now(),
      type: (_m.awg_params && Object.keys(_m.awg_params).length) ? "awg" : "wg", gen3: awgDict3(_m.awg_params),
      listen: _m.endpoint || ((_m.address || "").split("/")[0] + (_m.listen_port ? ":" + _m.listen_port : "")), subnet: _m.subnet || "" };
    closeAllModals(); await Store.poll();   // iface is gone → close this + the editor behind it
    toast(T("Interface deletion requested — the node tears it down on its next sync."), "ok");
    go("#/node/" + encodeURIComponent(node));   // this interface's page is going away
  };
  return html`<${Sheet} title=${T("Delete interface · {v1}", { v1: iface })}
    foot=${footRow({ onCancel: closeModal, danger: true, disabled: !ok || busy, onAction: del, action: T("Delete interface") })}>
    <div class="notice warn"><${Ic} i="warn"/><span>${Trich("This permanently tears down *{iface}* on the node: the interface goes *down*, its *.conf and server key are removed*, and *every device's connection on this interface is destroyed*. Devices with no other connection are deleted from the panel and their configs/QRs stop working. This can't be undone.", { iface })}</span></div>
    <div class="field"><label>${typeToConfirm(phrase)}</label><input autofocus value=${txt} onInput=${e => setTxt(e.target.value)} placeholder=${phrase} autocomplete="off" spellcheck="false"/></div>
  <//>`;
}
// start/restart with an inline progress lifecycle on the interface card: busy tag (button hidden)
// → green "started/restarted" 5s or red "failed" 10s (button back). verb = "start" (down) | "restart".
export async function startOrRestartIface(node, iface, verb) {
  const key = node + "|" + iface;
  Store.ifaceOp[key] = { verb, phase: "busy", started: Date.now() }; Store.apply();
  const m = verb === "stop" ? "ifaceStop" : verb === "start" ? "ifaceStart" : "ifaceRestart";   // i18n-keys: api method names
  const r = await api[m]({ node, iface });
  if (!r.ok) {
    Store.ifaceOp[key] = { verb, phase: "fail", until: Date.now() + 10000, err: srvText(r) || T("request failed") };
    Store.apply(); setTimeout(() => Store.apply(), 10100); return;
  }
  await Store.poll();   // queued on the node; trackIfaceOps() watches for completion each poll
}
export function openEditIface(node, iface) { openModal(html`<${EditIfaceSheet} node=${node} iface=${iface}/>`); }

/** Open the RIGHT editor for an interface whose KIND the caller does not know.
 *
 * ⚠️ THREE KINDS, THREE SHEETS, and `openEditIface` is only one of them. A csqtt or WDTT server owns its own
 * raw-IP/userspace tunnel and its settings live under the node's `csqtt`/`wdtt` map, not under `ifaces` — so
 * the WireGuard sheet opened on one finds nothing: no tunnel IP (it renders "—"), an empty external port,
 * and an egress mode of "Auto (MASQUERADE)" for a server that is stored as `smart` with rules. Nothing is
 * broken on the node; the editor is simply reading the wrong half of the record, and Save would then write
 * that emptiness back.
 *
 * Reported from the Routing-lists screen, whose interface chips open "the interface that asked for this
 * list" and could not know which kind it was. The two pages that DO know (the WG interface detail and
 * WdttIfaceDetail) dispatch inline and are unaffected; this exists for every caller that does not.
 */
export function openIfaceEditor(node, iface) {
  const k = iTypeOf(node, iface);
  if (k === "csqtt") return openEditCsqtt(node, iface, "traffic");   // both callers come from its routing or its reach
  if (k === "wdtt") return openEditWdtt(node, iface);
  return openEditIface(node, iface);
}
// The 2.0 set — what Settings edits: the interface defaults and mesh_awg stay AmneziaWG 2.0 (docs/AWG3-PLAN.md D-default,
// D-mesh). Derived from AWG_ORDER, the SPA's one list, instead of a second copy of it.
export const AWG_KEYS = AWG_ORDER.slice(0, AWG_ORDER.indexOf("HeaderProtectionKey"));
// client-side AmneziaWG obfuscation generator — mirrors the panel's gen_awg_params (for the "Generate" button)
export function genAwg() {
  const r = n => Math.floor(Math.random() * n), w = 15;
  let s1 = 15 + r(135), s2 = 15 + r(135);
  while (s2 === s1 || s2 === s1 + 56) s2 = 15 + r(135);
  const b = [5, 1e9, 2e9, 3e9].map(base => base + r(9e8));
  return { Jc: 4, Jmin: 40, Jmax: 70, S1: s1, S2: s2, S3: 15 + r(85), S4: 15 + r(85),
    H1: `${b[0]}-${b[0] + w}`, H2: `${b[1]}-${b[1] + w}`, H3: `${b[2]}-${b[2] + w}`, H4: `${b[3]}-${b[3] + w}`,
    I1: "<b 0xc000000001><r 64><t>", I2: "<r 24><t>", I3: "<r 32>",
    I4: "<b 0xc000000001><r 32><t>", I5: "<t><r 48>" };
}
/* Placeholder text for an EMPTY cell — what that field becomes when a new interface is created. Derived from
   genAwg() so the shown constants can never drift from the ones we actually emit. S1-S4 and H1-H4 are the
   exception: the node rolls those fresh FOR EACH interface, which is a property worth keeping — two
   interfaces never share a fingerprint, so a censor who learns one server's headers does not thereby
   recognise the rest. Hence "blank = random" rather than a value. */
export function awgBlankHints() {
  const g = genAwg();
  const out = {};
  for (const k of AWG_KEYS) out[k] = /^[SH][1-4]$/.test(k) ? T("blank = random") : String(g[k]);
  return out;
}
// labelled grid of the 12 AWG fields — read-only display (node settings) or editable (panel settings). A template: `omit` is
// the line under it — what "-" means there (docs/AWG-OMIT-AND-MESH-GEN-PLAN.md A7) — replaced by the rule a typed "-" breaks.
export function AwgGrid({ value, onChange, readOnly, placeholders, omit }) {
  const v = value || {};
  const issue = !readOnly && omit ? awgOmitIssue(v, true) : "";
  // J / S / H / I as columns, fields stacked — same layout as the interface AWG display
  return html`<div class="awg-cols">${AWG_COLS.map(grp => html`<div class="awg-col">${grp.map(k => html`<label class="awg-f"><span>${k}</span>${readOnly
    ? (awgIsNone(v[k]) ? html`<span class="awg-val awg-none">${T("val|none")}</span>`
      : html`<span class="awg-val">${v[k] != null && v[k] !== "" ? v[k] : "—"}</span>`)
    : html`<input value=${v[k] ?? ""} placeholder=${(placeholders || {})[k] || ""} class=${awgIsNone(v[k]) ? "awg-none" : null}
        onInput=${e => onChange({ ...v, [k]: e.target.value })} spellcheck="false"/>`}</label>`)}</div>`)}</div>${omit
    ? html`<p class=${"hint awg-omit-hint" + (issue ? " err" : "")}>${issue || omit}</p>` : null}`;
}

/* The mesh AWG params, in Settings → Mesh (the fleet's default) and on a link's sheet (its own), drawn for the TYPE selected there (`eff`, the
   draft — so it follows the switch before a Save): WG — no block at all; AWG 2.0 — the 2.0 grid; AWG 3.1 — the 2.0 grid and the
   six 3.1 fields a 3.1 link takes (plan §8 round 11; a blank cell takes the next layer down, shown as its background text,
   `ph3`). Values the template holds for fields the type does not use are kept, and one line says so (operator, 2026-10-06:
   show only what the selected type uses). Generate MERGES: it draws the 2.0 set and, for 3.1, fills the 3.1 cells with what
   they inherit — it never drops a field it does not draw. */
export function MeshAwgParams({ title, eff, value, onChange, placeholders, about, ph3 }) {
  const v = value || {};
  const set2 = AWG_KEYS.some(k => String(v[k] ?? "").trim() !== ""), set3 = AWG3_EDIT_COLS.flat().some(k => String(v[k] ?? "").trim() !== "");
  const show3 = eff === "3.1";
  // what this template still holds that the selected type does not use — kept, and said, never silently in effect
  const keptLine = eff === "2.0" && set3
    ? html`<div class="hint">${T("The AmneziaWG 3.1 values set here are kept for AWG 3.1 links — select AWG 3.1 to see them.")}</div>` : null;
  if (eff === "wg") return null;                 // plain WireGuard has nothing to set: no block at all (operator, 2026-10-06)
  const isSet = set2 || (show3 && set3);
  return html`<div style="margin-top:6px"><button type="button" class="advtoggle" onClick=${e => { const d = e.currentTarget.nextElementSibling; d.style.display = d.style.display === "none" ? "" : "none"; }}><span class="advcaret">▸</span> ${title}${isSet ? "" : html` <span class="faint" style="font-weight:400">${T("(auto)")}</span>`}</button>
    <div class="field" style="display:none;margin-top:8px">
      <${AwgGrid} value=${v} onChange=${onChange} placeholders=${placeholders}
        omit=${T("Type - in a cell for no such line on the links made from these; a blank cell stays automatic.")}/>
      <div class="hint" style="margin:8px 0 0">${about}</div>${keptLine}
      ${show3 ? html`<div style="margin-top:14px"><${Awg3Grid} value=${v} onKey=${(k, x) => onChange({ ...v, [k]: x })} placeholders=${ph3}
        hpk=${T("val|per link")} rt=${T("val|on")} hpkTip=${T("Each link gets a key of its own.")} rtTip=${T("On for every AmneziaWG 3.1 link.")}
        hint=${T("What AmneziaWG 3.1 links add to the fields above. A blank cell takes the value shown in it — the mesh default, or the 3.1 defaults in Settings → Interfaces; - for no such line.")}/></div>` : null}
      <div style="margin-top:12px;display:flex;gap:8px;justify-content:flex-end"><button type="button" class="btn btn-mini"
        title=${show3 ? T("S and H are drawn fresh; the 3.1 fields take what they inherit (the values shown in them), whose ranges the protocol randomises on its own.") : null}
        onClick=${() => onChange({ ...v, ...genAwg(), ...(show3 ? Object.fromEntries(AWG3_EDIT_COLS.flat()
          .filter(k => String(v[k] ?? "").trim() === "" && String((ph3 || {})[k] ?? "").trim())
          .map(k => [k, ph3[k] === T("val|none") ? "-" : String(ph3[k])])) : {}) })}><${Ic} i="refresh"/>${T("Generate a set")}</button>${isSet ? html`<button type="button" class="btn btn-mini" onClick=${() => onChange(Object.fromEntries(Object.entries(v)
          .filter(([k]) => !AWG_KEYS.includes(k) && !(show3 && AWG3_EDIT_COLS.flat().includes(k)))))}>${T("Clear (auto)")}</button>` : null}</div>
    </div></div>`;
}
/* A blank 3.1 cell of a mesh template, as background text: the next layer down, field by field — for a node, the panel's mesh
   template; then the interface 3.1 defaults; then Amnezia's set (the panel's mesh_awg3 walks the same layers). */
export function mesh3Hints(fromPanel) {
  const ps = Store.panelSettings || {}, pm = fromPanel ? (ps.mesh_awg || {}) : {}, d = (ps.interface_defaults || {}).awg3_params || {};
  const one = k => [pm[k], d[k], (ps.awg31_builtin || {})[k]].map(x => String(x ?? "").trim()).find(Boolean) || "";
  return Object.fromEntries(AWG3_EDIT_COLS.flat().map(k => [k, awgIsNone(one(k)) ? T("val|none") : one(k)]));
}
/* A blank cell of a link's mesh AWG grid, as background text: what it is made with — the panel's mesh template where it sets
   the field (none where it sets "-"), else what the link actually carries (`live`, its record's params), else nothing: auto. */
export function meshAwgHints(live) {
  const pt = (Store.panelSettings || {}).mesh_awg || {}; live = live || {};
  return Object.fromEntries(AWG_KEYS.map(k => [k, awgIsNone(pt[k]) ? T("val|none")
    : String(pt[k] ?? "").trim() || String(live[k] ?? "").trim()]));
}
/** A mesh link type switch (docs/AWG-OMIT-AND-MESH-GEN-PLAN.md B1, §8 round 12): AmneziaWG 2.0, 3.1 or plain WireGuard — the
 *  fleet's default in Settings → Mesh, and one link's own on its connection sheet, where `inherit` (the default) adds a
 *  "Default (…)" button, "" in the draft. Each type in its protocol's own colour. The server decides what a link can be. */
export function MeshGenField({ value, onChange, inherit, hint, label, after }) {
  const opts = [...(inherit ? [["", T("Default ({v1})", { v1: meshGenLabel(inherit) })]] : []), ...["wg", "2.0", "3.1"].map(g => [g, meshGenLabel(g)])];
  const eff = value || inherit || "2.0";
  label = label || T("Mesh link type");
  return html`<div class="field awggen meshgen"><label>${label}</label>
    <div class="dpsw awgsw" role="radiogroup" aria-label=${label}>${opts.map(([g, l]) => html`<button type="button" role="radio" key=${g || "inherit"}
      aria-checked=${value === g} class=${(value === g ? "on " : "") + "sw-proto"} style=${"--c:" + meshGenColor(g || inherit || "2.0")}
      onClick=${() => onChange(g)}>${l}</button>`)}</div>
    <div class="hint">${hint}${eff === "3.1" ? " " + T("A pair where either node cannot run AmneziaWG 3.1 is linked at 2.0, and its node says why.") : ""}${
      eff === "wg" ? " " + T("No obfuscation — DPI can block it across borders.") : ""}</div>${after || null}
  </div>`;
}

export function openConnectionEdit(node, iface) { openModal(html`<${ConnectionEditSheet} node=${node} iface=${iface}/>`); }
// A node↔node mesh link (system interface). Mesh-managed (no create/delete/egress here) — mostly status;
// the only operator knob is whether this link can carry forwarded user traffic (reserved for Phase 2).
export function ConnectionEditSheet({ node, iface }) {
  useStore();
  const meta = Store.ifaceMeta(node, iface) || {};
  const peer = meta.link_node;
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const prec = (Store.nodes || []).find(n => n.id === peer) || {};
  const [dialSrc, setDialSrc] = useState(meta.dial_src || "");
  const [dialEp, setDialEp] = useState(meta.dial_endpoint || "");
  const relayOn0 = ((meta.relay || {}).mode || "forward") === "relay";
  const quota0 = String(((nrec.relay || {}).quota_pct) || 50);
  // ⚠️ FOLLOW THE SERVER UNTIL THE OPERATOR TOUCHES IT — do not seed useState from the store and freeze.
  // The sheet can mount before /api/state has landed, and a frozen seed then shows "Forward" for the life
  // of the sheet on a link that is relaying: a control that lies about the current state is worse than no
  // control. `null` means "not touched", so a later poll corrects the display; once touched, the operator's
  // choice owns it and polling can no longer clobber it (the same rule as every other live-updating editor).
  const [relayPick, setRelayPick] = useState(null);
  const [quotaPick, setQuotaPick] = useState(null);
  const relayOn = relayPick === null ? relayOn0 : relayPick;
  // This LINK's own type (plan §8 round 12): "" = the fleet's default. Followed from the server until touched, like the relay.
  const typeSet0 = ((nrec.mesh_peers || []).find(p => p.peer === peer) || {}).type_set || "";
  const [typePick, setTypePick] = useState(null);
  const typeSet = typePick === null ? typeSet0 : typePick;
  const typeDflt = (Store.panelSettings || {}).mesh_awg_gen || "2.0";
  // …and its own AWG params (plan §8 round 13): {} = the fleet's default. Same follow-until-touched rule.
  const awgSet0 = ((nrec.mesh_peers || []).find(p => p.peer === peer) || {}).awg_set || {};
  const [awgPick, setAwgPick] = useState(null);
  const awgSet = awgPick === null ? awgSet0 : awgPick;
  const tplKey = o => JSON.stringify(Object.entries(o || {}).map(([k, x]) => [k, String(x ?? "").trim()]).filter(([, x]) => x).sort());
  const awgChanged = tplKey(awgSet) !== tplKey(awgSet0);
  const relink = typeSet !== typeSet0 || awgChanged;             // either rebuilds the link on both ends
  const live = meta.awg_params || {};                            // what the link carries now: a blank cell's background text
  const ph3 = (() => { const h = mesh3Hints(true); return Object.fromEntries(AWG3_EDIT_COLS.flat().map(k => [k, String(live[k] ?? "").trim() || h[k]])); })();
  const quota = quotaPick === null ? quota0 : quotaPick;
  const setRelayOn = setRelayPick, setQuota = setQuotaPick;
  const nodeDown = nodeStale(node) || inProc(nrec.proc_status);   // node not reporting / mid re-install → can't apply a dial change
  const lk = nodeStale(node) || meta.handshake_age >= 180 ? (eitherWork(node, peer) ? "connecting" : "down") : (meta.handshake_age == null ? "connecting" : "up");
  const lkLabel = { up: "connected", connecting: "connecting", down: "down" }[lk];
  const proto = (meta.awg_params && Object.keys(meta.awg_params).length) ? "awg" : "wg";
    const Cell = (l, v) => html`<div class="conn-cell"><span class="cl">${l}</span><span class="cv">${v}</span></div>`;
  // Sent before the sheet closes (q189 SPA-3): a refusal stays here, in the panel's words, with the type, AWG, dial and relay
  // edits kept — the sheet used to close first, and the refusal took them all with it.
  const [busy, setBusy] = useState(false), [saveErr, setSaveErr] = useState("");
  const saveDial = async () => {
    const r = await sheetSend(() => api.connectionUpdate({ node, peer, dial_src: dialSrc, dial_endpoint: dialEp,
                                         relay_mode: relayOn ? "relay" : "forward", relay_quota_pct: Number(quota) || 50,
                                         ...(typeSet !== typeSet0 ? { mesh_awg_gen: typeSet } : {}),   // only a change rebuilds the link
                                         ...(awgChanged ? { mesh_awg: Object.fromEntries(JSON.parse(tplKey(awgSet))) } : {}) }), setSaveErr, setBusy);
    if (!r.ok) return;
    closeModal();
    Store.poll().catch(() => {});
  };
  // ⚠️ 90, not 100. The relay is a single event loop, so one core is its structural ceiling anyway; what
  // 100 would mean on a 1-vCPU node is "the relay may have the whole machine". CPUQuota is the only hard
  // reservation in the design, so the last tenth of a core is not the operator's to give away.
  const QUOTA_MAX = 90;
  const quotaErr = (() => { const q = Number(quota); return (!Number.isInteger(q) || q < 5 || q > QUOTA_MAX) ? T("CPU cap must be between {v1} and {v2}", { v1: "5", v2: String(QUOTA_MAX) }) : ""; })();
  const connDirty = dialSrc !== (meta.dial_src || "") || dialEp !== (meta.dial_endpoint || "")
    || relayOn !== relayOn0 || quota !== quota0 || relink;   // enable Save only when something actually changed
  // user interfaces on THIS node whose traffic is forwarded out through this link (egress → peer)
  const allMeta = Store.describe[node] || {};
  const carried = Object.keys(allMeta).filter(k => !allMeta[k].system
    && allMeta[k].egress_mode === "forward" && exitPeersNow(node, allMeta[k].egress_node, allMeta[k].egress_group).includes(peer))
    .map(k => ({ iface: k, subnet: allMeta[k].subnet, ip: allMeta[k].egress_ip }));
  // interfaces that SMART-route some destination categories out through this link (not the whole iface)
  const _listTitle = Object.fromEntries((Store.panelSettings?.custom_lists || []).map(l => [l.id, l.title]));
  const smartCarried = Object.keys(allMeta).filter(k => !allMeta[k].system && allMeta[k].egress_mode === "smart")
    .map(k => ({ iface: k, cats: (allMeta[k].routing || []).filter(r => r.action === "exit" && exitPeersNow(node, r.node, r.group).includes(peer))
      // A custom rule is said the way its BADGES say it, not by joining two of the four arrays it can hold:
      // that left out `asns` and `patterns` (a rule carrying only `*.ru` read as the word "custom") and
      // printed punycode where the field shows the name the operator typed. One display path, one answer.
      .map(r => r.category === "custom"
        ? ((rulesToRows([r]).rows[0] || {}).badges || []).map(b => targetLabel(b.kind, b.value)).join(", ") || "custom"
        : (SMART_CAT_LABEL[r.category] || _listTitle[r.category] || r.category)) }))
    .filter(x => x.cats.length);
  const ifBadge = k => html`<span class=${"tg tg-" + ((allMeta[k].awg_params && Object.keys(allMeta[k].awg_params).length) ? "awg" : "wg") + awg3Cls(node, k)} ...${awg3Tip(node, k)}>${k}</span>`;
  const peerNm = html`<b style=${"color:" + Store.nodeColor(peer)}>${Store.nodeName(peer)}</b>`;
  return html`<${Sheet} title=${T("Connection to {v1}", { v1: Store.nodeName(peer) })} width=${680} onClose=${closeModal} err=${saveErr}
      foot=${footRow({ onCancel: closeModal, disabled: busy || nodeDown || !connDirty || !!quotaErr, title: nodeDown ? T("{v1} isn't reporting — reconnect it before changing this link", { v1: Store.nodeName(node) }) : (quotaErr || (!connDirty ? T("No changes to save") : "")), onAction: saveDial, action: T("Save") })}>
    <div class="conncard">
      <div class="conncard-top">
        <span class=${"iftype " + proto}>${T("System {v1}", { v1: proto.toUpperCase() })}</span>
        <span class=${"lkpill " + lk}><span class=${"lkdot " + lk}></span>${lkLabel}</span>
      </div>
      <div class="conn-grid">
        ${Cell(T("Node"), html`<a href=${"#/node/" + encodeURIComponent(peer)} onClick=${closeModal}>${Store.nodeName(peer)}</a>`)}
        ${Cell(T("This end"), meta.address || "—")}
        ${Cell(T("col|Endpoint"), meta.peer_endpoint || T("— (not dialed yet)"))}
        ${Cell(T("col|Rate"), rateCell(meta.rx_speed, meta.tx_speed))}
        ${meta.rx_bytes != null || meta.tx_bytes != null ? Cell(T("col|Total"), xferCell(...dlul(meta.rx_bytes, meta.tx_bytes))) : null}
        ${Cell(T("col|Latency"), (() => {
          // Same reading, same rendering, same bubble as this link's card on the node page — this sheet is
          // where an operator decides what to do about a leg, so it should not be the one place that shows
          // only whether it handshook. The handshake age it replaces already drives the status pill at the
          // top of this card, so nothing is lost.
          const _lk = meta.link;
          if (!_lk || _lk.rtt_ms == null) return "—";
          const _ls = typeof _lk.loss === "number" ? _lk.loss : null;
          const _pl = ((meshHealth(node).peers.find(x => x.peer === peer)) || {}).plink || null;
          const _warn = _ls != null && _ls > 0;   // ⚠️ MESH IS THE EXCEPTION: a DC-to-DC leg is not a client link: ANY loss on it is worth seeing, so this one shows from the
              // first lost packet rather than at the 0.05% the client-facing counters use.
          const _val = html`<${Fragment}>${Math.round(_lk.rtt_ms)}${T("unit|ms")}${_warn
            ? html` <span class="dp-num" style=${"color:" + lossColorMesh(_ls)}>${T("(Loss {v1}%)", { v1: _ls })}</span>` : null}<//>`;
          return html`<${LossPop} l=${_lk} pl=${_pl} peerName=${Store.nodeName(peer)} node=${node} iface=${iface} trigger=${_val}/>`;
        })())}
      </div>
    </div>
    <div style="margin-top:12px"><${RangedHistory} node=${node} kind="throughput" h=${60} fetch=${r => api.meshSeries(node, peer, r).then(x => x && x.ok ? x.data : {})}/></div>
    <div style="margin-top:16px"><${MeshGenField} label=${T("Link type")} value=${typeSet} onChange=${setTypePick} inherit=${typeDflt}
      hint=${relink ? T("Saving rebuilds this link on both ends — it drops for a few seconds while they reconnect.")
        : T("This link only, both ends. Default follows the fleet's type in Settings → Mesh.")}
      after=${(nrec.mesh_gen_reasons || []).filter(r => r.iface === iface).map(r => html`<div class="hint warnish" key=${r.iface}>${srvText(r.msg)}</div>`)}/>
      <${MeshAwgParams} title=${T("This link's AWG params")} eff=${typeSet || typeDflt} value=${awgSet} onChange=${setAwgPick}
        placeholders=${meshAwgHints(live)} ph3=${ph3}
        about=${T("Both ends of this link use these. A blank cell takes the fleet's default in Settings → Mesh, else a fresh value when the link is rebuilt.")}/></div>
    <div class="row2" style="margin-top:14px">
      <div class="field"><label>${T("Dial source IP")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— {node}'s IP", { node: Store.nodeName(node) })}</span></label>
        <${NodeIpPick} ips=${nrec.ips || []} value=${dialSrc} onChange=${setDialSrc} auto=${T("Auto (default route)")}/></div>
      <div class="field"><label>${T("Dial endpoint IP")} <span class="faint" style="text-transform:none;letter-spacing:0">${T("— {node}'s IP", { node: Store.nodeName(peer) })}</span></label>
        <${NodeIpPick} ips=${prec.ips || []} value=${dialEp} onChange=${setDialEp} auto=${T("Auto ({v1}'s ingress)", { v1: Store.nodeName(peer) })}/></div>
    </div>
    ${(carried.length || smartCarried.length) ? html`<div style="margin-top:16px">
      ${carried.length ? html`<div class="fwd-head"><span class="egb egb-cascade"><${Ic} i="cascade"/>${T("tag|cascade")}</span><span class="fwd-to">${T("fwd|to")}</span>${peerNm}</div>
        <div class="fwd-ifaces">${carried.map(c => ifBadge(c.iface))}</div>` : null}
      ${smartCarried.length ? html`<div class="fwd-head" style=${carried.length ? "margin-top:14px" : ""}><span class="egb egb-smart"><${Ic} i="cascade"/>${T("smart cascade")}</span><span class="fwd-to">${T("fwd|to")}</span>${peerNm}</div>
        <div class="fwd-list">${smartCarried.map(s => html`<div class="fwd-row">${ifBadge(s.iface)} <span class="faint">(${s.cats.map(c => SMART_CAT_LABEL[c] || c).join(", ")})</span></div>`)}</div>` : null}
      <div class="hint" style="margin-top:16px">${Trich("These interfaces' client traffic exits the fleet through *{node}*{smart}.", { node: Store.nodeName(peer), smart: smartCarried.length ? T(" — smart-routed by destination") : "" })}</div>
    </div>` : null}
    ${(() => {
      // ── Datapath for this leg (RELAY-FEATURE-PLAN §4) ────────────────────────────────────────────────
      // The mode is the operator's INTENT; the line under it is what the node is actually doing. Those are
      // not the same thing and the difference is the whole point of the control: the node arms the divert
      // only while it has just re-proven the relay is serving, and drops it otherwise. A switch that showed
      // only its own position would be the one thing this feature must never ship.
      const rst = ((Store.stats[node] || {}).relay) || {};
      // Keyed by relay INSTANCE (`<iface>` for a whole-interface cascade, `<iface>.<peer>` for one leg of
      // a smart one), which is also the key the node reports each leg's health under — so `rst.ifaces[k]`
      // needs no translation. `mark` is what separates the two kinds: 0 is the whole interface.
      const elig = Object.entries(((nrec.relay || {}).eligibility) || {}).filter(([, e]) => (e.vias || [e.via]).includes(peer));   // a group's traffic may take any of its links
      const canRelay = elig.filter(([, e]) => !e.why).map(([k]) => k);
      const barred = elig.filter(([, e]) => e.why);
      const smartLegs = elig.filter(([, e]) => !e.why && e.mark);
      // ⚠️ FROM THE SMART LEGS, NOT FROM ALL OF THEM. This is the subject of a sentence that says only
      // SELECTED destinations are relayed — true of a smart leg and false of a whole-interface cascade, where
      // every packet the interface sends over this link is relayed. One link can carry both (one interface
      // forwarding to the peer, another smart-routing to it), and built from `elig` the sentence named the
      // forward interface too and told the operator something untrue about it.
      const legIfaces = [...new Set(smartLegs.map(([k, e]) => e.iface || k))];
      // ⚠️ NO CHOICE IS NOT NO ANSWER. This returned null, so a leg with nothing to accelerate showed
      // NOTHING — and the card above it says "cascade" for BOTH kinds, so an operator comparing two legs
      // sees the same badge with the control on one and not the other, with no way to find out why.
      // Reported from the fleet as "the Forward/Relay switch is gone". It has three reachable causes and
      // each has a different answer, so each gets its own sentence rather than a shared shrug.
      if (!elig.length) {
        // Does the FAR end forward to us? Then the choice exists — on their side, because the mode belongs
        // to whoever sends the traffic. Read from the peer's own eligibility, the same field ours comes
        // from, so the two ends cannot disagree about who owns the switch.
        // `prec` is the same lookup, already in scope at the top of the sheet — a second copy is one
        // more thing that can drift from the first.
        const _fromPeer = Object.entries(((prec.relay || {}).eligibility) || {}).filter(([, e]) => (e.vias || [e.via]).includes(node));
        const _why = _fromPeer.length
          ? Trich("The traffic on this leg comes from *{peer}*, so its datapath is chosen there — open this link from {peer}'s page.",
                  { peer: Store.nodeName(peer) })
          : smartCarried.length
            // ⚠️ THIS USED TO SAY "only an interface that sends ALL its traffic through this link can be
            // accelerated", which stopped being true the moment a smart leg could be relayed. What is
            // actually true when smart rules name this peer and no leg is offered is that the panel has
            // not planned one — it works the legs out on a node sync, so the usual cause is that none has
            // landed since the panel started. If it stays empty the node's own card says why (a node that
            // routes to more destinations than it has tables for drops the extras).
            ? Trich("The panel hasn't worked out this link's routes yet, so there is nothing to accelerate here. The choice appears after *{node}*'s next sync.",
                    { node: Store.nodeName(node) })
            : Trich("Nothing sends its whole traffic through this link yet. Set an interface's egress to *Forward to {peer}* and the datapath choice appears here.",
                    { peer: Store.nodeName(peer) });
        return html`<div class="dp-sec">
          <div class="dp-row"><span class="dp-l">${T("Datapath")}</span>
            <span class="faint">${T("Forward")}</span></div>
          <div class="hint" style="margin-top:6px">${_why}</div>
        </div>`;
      }
      const live = canRelay.map(k => [k, ((rst.ifaces || {})[k]) || null]);
      const running = live.filter(([, v]) => v && v.ok);
      const stalled = live.map(([, v]) => (v && !v.ok && v.why) || "").filter(Boolean)[0] || rst.why || "";
      const conns = running.reduce((a, [, v]) => a + (v.live || 0), 0);
      const down = running.reduce((a, [, v]) => a + (v.bytes_down || 0), 0);
      const up = running.reduce((a, [, v]) => a + (v.bytes_up || 0), 0);
      return html`<div class="dp-sec">
        <div class="dp-row">
          <span class="dp-l">${T("Datapath")}</span>
          <div class="dpsw" role="radiogroup" aria-label=${T("Datapath")}>
            <button type="button" role="radio" aria-checked=${!relayOn} class=${!relayOn ? "on" : ""}
              onClick=${() => setRelayOn(false)}>${T("Forward")}</button>
            <button type="button" role="radio" aria-checked=${relayOn} disabled=${!canRelay.length}
              title=${!canRelay.length ? T("No interface on this link can be relayed") : ""}
              class=${"sw-relay" + (relayOn ? " on" : "")} onClick=${() => setRelayOn(true)}>${T("Relay")}</button>
          </div>
          ${relayOn ? html`<div class="dp-cpu">
            <span class="dp-l">${T("CPU cap")}</span>
            <input type="number" min="5" max=${QUOTA_MAX} value=${quota} onInput=${e => setQuota(e.target.value)}/>
            <span class="u">%</span>
          </div>` : null}
        </div>
        ${(() => {
          // The choice turns entirely on ONE measured fact — is this leg losing packets — and the panel has
          // it. Saying "on a healthy link it buys nothing" without saying whether THIS link is healthy makes
          // the operator go and look, several blocks up. Stated as of now, because it is a live reading and
          // a leg that is clean this minute may not be clean tonight.
          const _l = (meta.link || {});
          const _ls = typeof _l.loss === "number" ? _l.loss : null;
          if (_l.rtt_ms == null || _ls === null) return null;
          return _ls > 0
            ? html`<div class="hint dp-verdict warn"><${Ic} i="warn"/> ${Trich("This leg is losing *{v1}%* right now — that is the case for Relay.", { v1: String(_ls) })}</div>`
            : html`<div class="hint dp-verdict ok"><${Ic} i="check"/> ${Trich("This leg is clean right now — *Forward* is the cheaper choice.")}</div>`;
        })()}
        ${relayOn && smartLegs.length ? html`<div class="hint" style="margin-top:9px">${
          // Said only under Relay: under Forward nothing is relayed, and the note read as if something were.
          // ⚠️ UNDER A CASCADE "accelerated" READS AS "THIS INTERFACE" AND UNDER SMART IT DOES NOT. Only the
          // destinations these interfaces route over THIS link are relayed; everything else they send is
          // untouched. And the relay terminates TCP, so half a rule's traffic staying on the forwarding
          // path is a thing the sheet has to say out loud rather than leave to be discovered.
          Trich("Only the destinations *{ifaces}* routes over this link are relayed — the rest of that traffic is untouched. And the relay terminates TCP, so UDP keeps forwarding either way.",
                { ifaces: legIfaces.join(", ") })}</div>` : null}
        <div class="hint dp-why">${relayOn
          // ⚠️ THE CAP IS NOT THIS LEG'S. It is written into one slice that every relay on the node shares,
          // and one switch here can start several instances — a leg can carry smart rules from more than
          // one interface. Measured on a 1-vCPU node at a 50% cap: two loaded legs together took 13% of a
          // core with zero throttled periods, so the number defends the node's control plane rather than
          // rationing throughput.
          ? Trich("*{node}* answers the client itself and opens its own connection to {peer}. Loss on the link stops reaching the client, so a bad leg costs the user far less. In exchange it uses noticeably more CPU, and on a link that is already healthy it buys nothing. The cap is {node}'s whole relay budget, shared by every leg it accelerates.", { node: Store.nodeName(node), peer: Store.nodeName(peer) })
          : Trich("Packets cross this link untouched. The simplest and cheapest option — *{node}* barely spends CPU on them and there is nothing in the path to fail. Right while the link to {peer} is healthy.", { node: Store.nodeName(node), peer: Store.nodeName(peer) })}</div>
        ${!relayOn ? elig.filter(([, e], i) => !e.why && e.grp && elig.findIndex(([, x]) => !x.why && x.grp === e.grp) === i).map(([, e]) => { // a group is relayed on every link of it once ONE is on Relay
          const by = (e.vias || []).find(v => v !== peer && Object.values(allMeta).some(m => m.link_node === v && (m.relay || {}).mode === "relay"));
          return by ? html`<div class="hint" style="margin-top:9px">${Trich("Except the exit group *{v1}*: its traffic is relayed here too, because the link to {v2} is set to Relay.", { v1: (exitGroup(e.grp) || {}).name || e.grp, v2: Store.nodeName(by) })}</div>` : null; }) : null}
        ${relayOn0 ? html`<div class="conncard" style="margin-top:11px"><div class="conn-grid">
            ${Cell(T("col|State"), running.length
              ? html`<span class="lkpill up"><span class="lkdot up"></span>${T("relaying")}</span>`
              : html`<span class="lkpill down"><span class="lkdot down"></span>${T("not relaying")}</span>`)}
            ${running.length
              ? Cell(T("Connections"), String(conns))
              : Cell(T("Reason"), html`<span class="faint">${stalled || T("waiting for the node")}</span>`)}
            ${running.length ? Cell(T("Carried"), fmtBytes(down) + " ↓  " + fmtBytes(up) + " ↑") : null}
            ${(() => {
              // The cap the KERNEL reports, not the one we asked for. A transient `systemctl set-property`
              // drop-in outranks the unit file silently, and showing the configured number would display a
              // limit nothing was enforcing.
              const eff = live.map(([, v]) => v && v.quota_pct).find(v => v != null);
              return (eff != null && String(eff) !== quota0)
                ? Cell(T("CPU cap"), html`<span class="dp-num" style="color:var(--warn)">${T("{v1}% enforced, {v2}% set", { v1: eff, v2: quota0 })}</span>`)
                : null;
            })()}
        </div></div>` : null}
        ${barred.length ? html`<div class="notice warn" style="margin-top:11px"><${Ic} i="warn"/><span>
          ${/* the key is the relay INSTANCE id (`<iface>.<peer>` for a smart leg); the operator knows the interface */
            barred.map(([k, e]) => html`<div>${Trich("*{v1}* can't be relayed — {v2}. It keeps forwarding.", { v1: e.iface || k, v2: e.why })}</div>`)}
        </span></div>` : null}
        ${quotaErr ? html`<div class="notice err" style="margin-top:9px"><${Ic} i="warn"/><span>${quotaErr}</span></div>` : null}
        ${relayOn !== relayOn0 ? html`<div class="notice warn" style="margin-top:11px"><${Ic} i="warn"/><span>
          ${Trich("Saving this drops every TCP connection currently crossing this link. Clients reconnect on their own.")}</span></div>` : null}
      </div>`;
    })()}
    <div class="hint" style="margin-top:14px">${(Store.panelSettings || {}).mesh_effective === "demand"
      ? Trich("This is a panel-managed mesh link to *{node}*. On demand, a link exists while a forward, a smart rule or its own settings use it, and is removed an hour after nothing does. To route a user interface's traffic out through this node, set that interface's egress to *Forward to {node}*.", { node: Store.nodeName(peer) })
      : Trich("This is a panel-managed mesh link to *{node}*. It's created and torn down automatically as nodes are added or removed. To route a user interface's traffic out through this node, set that interface's egress to *Forward to {node}*.", { node: Store.nodeName(peer) })}</div>
  <//>`;
}
export function EditIfaceSheet({ node, iface }) {
  useStore();   // re-render on each poll so live meta (drift appearing/clearing, cmd_errors) stays current while the sheet is open
  const meta = Store.ifaceMeta(node, iface) || {};
  const emode = ((Store.nodes || []).find(n => n.id === node) || {}).routing_mode || "kernel";   // for smart-rule validation (kernel = IP-only)
  const ep = meta.endpoint || "";
  const epHost = ep.includes(":") ? ep.slice(0, ep.lastIndexOf(":")) : ep;
  const [host, setHost] = useState(epHost);
  const [port, setPort] = useState(String(meta.desired_port || meta.listen_port || ""));
  const iperr = portErrMsg(node, port, [meta.listen_port, meta.desired_port]);   // live port-collision check (this iface's own port doesn't count)
  const [dns, setDns] = useState((meta.dns || []).join(", "));
  const [mtu, setMtu] = useState(String(meta.mtu || 1280));
  const [ka, setKa] = useState(String(meta.keepalive || 25));
  const [disc, setDisc] = useState({ routing: true, filters: false, advanced: false });   // collapsible sections; Routing opens by default (only shown in Smart mode)
  const tog = k => setDisc(d => ({ ...d, [k]: !d[k] }));
  const [driftDone, setDriftDone] = useState(null);   // after resolving a server-key drift: "adopted" | "restoring" — the warning becomes a terminal confirmation (no buttons) until the drift clears on a later sync
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const [eg, setEg] = useState(() => egressInit(meta));
  const [blk, setBlk] = useState(() => [...(meta.block || [])]);   // active block-category ids (Block-traffic section)
  const [reach, setReach] = useState(meta.reach || "user");         // device access (§10.6) — absent is "user"
  const isAwg = !!(meta.awg_params && Object.keys(meta.awg_params).length);
  const [awg, setAwg] = useState(() => Object.assign({}, meta.awg_params || {}));
  const setAwgK = (k, v) => setAwg(a => ({ ...a, [k]: v }));
  // The disguise (docs/AWG-MIMICRY-PLAN.md §3.1): read back from I1–I5, never stored by name. A pick fills the five cells once,
  // here — a render on every poll would redraw its random parts under the operator. A line the record holds goes with "-";
  // one it never had stays blank. `mimEff` = the lines Save would leave: a blank cell keeps the record's (the update merges).
  const pickMimic = id => { const f = mimicFill(mimicRender(id), meta.awg_params); setAwg(a => ({ ...a, ...f })); };
  const mimWas = mimicLines(meta.awg_params), mimEff = mimicAfter(awg, meta.awg_params);
  // A value the operator changed that the panel would refuse — said under the picker, and Save waits instead of closing on a
  // save that then fails (F9: an app refuses the whole config; code review 2026-10-08): an I line some app cannot read, any
  // field outside printable ASCII, and a line taken off ("-") on a node that cannot hold an empty field yet, or before the
  // node has reported an interface whose set is not whole — the panel's own two refusals (awg_exact_refusal), in its words.
  const _apT = k => String((meta.awg_params || {})[k] ?? "").trim();
  const mimBad = isAwg ? AWG_ORDER.filter(k => { const d = String(awg[k] ?? "").trim(); return d && !awgIsNone(d) && d !== _apT(k); })
    .map(k => [k, awgFieldCheck(k, awg[k])]).find(([, c]) => !c.ok) : null;
  const _rm = isAwg && AWG_ORDER.some(k => awgIsNone(awg[k]) && (meta.awg_params || {})[k] != null);
  const _snapN = Store.stats[node] || {};
  const omitNo = !_rm ? "" : (((_snapN.datapath || {}).awg || {}).exact !== 1)
    ? T("{v1} cannot hold an empty AmneziaWG field yet — it is offline or needs an update", { v1: Store.nodeName(node) })
    : !meta.awg_exact && !Object.keys(((((_snapN.interfaces || {})[iface] || {}).meta || {}).awg_params) || {}).length
      ? T("{v1}: wait for the node to report this interface, then set a field to none", { v1: iface }) : "";
  // The AmneziaWG version (docs/AWG3-PLAN.md §7.7): an AmneziaWG interface that is not a mesh link. Flipping it and pressing Save
  // opens the switch window; the reason the panel would refuse either way greys that side (an older node can do neither).
  const genWas = awgGen(node, iface) || "2.0";
  const genSw = isAwg && !meta.system && (meta.tool || "awg") === "awg";
  const [gen, setGen0] = useState(genWas);
  const genChanged = genSw && gen !== genWas;
  const mimErr = mimBad ? mimicWhy(mimBad[0], mimBad[1]) : omitNo;
  // Flipped to 3.1 before a Save: the 3.1 cells appear at once, holding what the switch would give them (Settings' 3.1
  // defaults over Amnezia's), so they are set in the same Save — never saved, reopened and saved again. A cell the operator
  // already typed is kept. Header protection and trailers stay the panel's: the key is born on the node's switch.
  const setGen = g => { setGen0(g);
    // Flipped back before a Save: the 3.1 cells the flip filled go with it (a 2.0 save never sends them), so the sheet is as
    // it was and does not ask about unsaved changes that were never the operator's.
    if (g !== "3.1" && genWas !== "3.1") return setAwg(a => Object.fromEntries(Object.entries(a).filter(([k]) => !AWG3_KEYS.includes(k))));
    if (g !== "3.1" || genWas === "3.1") return;
    setDisc(d => ({ ...d, advanced: true }));   // where the 3.1 cells are — opened, so the flip shows them
    const ps = Store.panelSettings || {}, d = { ...(ps.awg31_builtin || {}), ...((ps.interface_defaults || {}).awg3_params || {}) };
    setAwg(a => AWG3_EDIT_COLS.flat().reduce((o, k) => (String(o[k] ?? "").trim() || d[k] == null ? o : { ...o, [k]: String(d[k]) }), a)); };
  const no3 = awg31No(nrec, iface) ? srvText(awg31No(nrec, iface)) : "";
  const no2 = (((Store.stats[node] || {}).datapath || {}).awg || {}).gen ? "" : no3;
  const ist = (((Store.stats[node] || {}).interfaces || {})[iface] || {});
  const istopped = !!ist.stopped;            // operator stopped it (not a failure)
  const idown = !istopped && ist.down;       // genuinely down
  const notup = !!idown || istopped;         // either way: Save brings it up; footer offers Start
  const [msg, setMsg] = useState(null); const [busy, setBusy] = useState(false); const [saveErr, setSaveErr] = useState("");
  const doSave = async (switched) => {
    const body = { node, iface, endpoint_host: host.trim(), listen_port: port.trim(), dns: dns.trim(), mtu: mtu.trim(), keepalive: ka.trim(), block: blk, reach, ...egressBody(eg) };
    if (isAwg) body.awg_params = AWG_ORDER.reduce((o, k) => { const v = String(awg[k] == null ? "" : awg[k]).trim();
      if (v && (gen === "3.1" || !AWG3_KEYS.includes(k))) o[k] = v; return o; }, {});
    // The panel answers BEFORE the sheet closes (q189 SPA-3): a refusal stays here, in the panel's words, with every edit kept —
    // it used to close first and lose them all. A generation switch is sent from its own window, which shows its refusal there.
    const r = switched ? await api.ifaceUpdate({ ...body, awg_gen: gen }) : await sheetSend(() => api.ifaceUpdate(body), setSaveErr, setBusy);
    if (!r || !r.ok) return r;
    // Accepted: down → "start" (real bring-up); up → "apply" live (no restart) — the lifecycle flips and the sheet closes now.
    const key = node + "|" + iface, verb = notup ? "start" : "apply";
    // A switch is a recreate on the node, whenever it gets there: its tag (awgSwitchTag) stays until the node reports the new
    // version, so it gets no "apply" lifecycle — that one says "applied" after 6 s whatever the node has done.
    if (!(switched && !notup)) Store.ifaceOp[key] = { verb, phase: "busy", started: Date.now() };
    Store.apply(); closeAllModals();
    const fail = (m) => { Store.ifaceOp[key] = { verb, phase: "fail", until: Date.now() + 5000, err: m }; Store.apply(); setTimeout(() => Store.apply(), 5100); };
    reportDropped(r);   // §5.4: the panel keeps what it can and names what it could not

    if (notup) { const r2 = await api.ifaceStart({ node, iface }); if (!r2.ok) return fail(srvText(r2) || T("start failed")); }
    await Store.poll();   // trackIfaceOps drives busy → done
    toast(notup ? T("Interface saved — starting…") : T("Interface saved."), "ok");
  };
  const save = () => {
    const ee = egressSaveBlock(eg, emode); if (ee) return toast(ee, "err");
    if (genChanged) return pushModal(html`<${AwgSwitchSheet} node=${node} iface=${iface} to=${gen} commit=${() => doSave(true)} sent=${awg}/>`);
    const portChanged = port.trim() !== String(meta.desired_port || meta.listen_port || "");
    const epChanged = host.trim() !== epHost;
    // …and a line taken off (a cell set to "-") breaks every client the same way (A7) — named in the same window
    // — but not I1–I5: each side sends its own, so taking one off cuts no device (docs/AWG-MIMICRY-PLAN.md F1; the line under
    // the disguise picker says what does happen)
    const awgRm = isAwg ? AWG_ORDER.filter(k => awgIsNone(awg[k]) && (meta.awg_params || {})[k] != null && !MIMIC_KEYS.includes(k)) : [];
    if (portChanged || epChanged || awgRm.length) {           // client-breaking → confirm first (the editor stays open behind it)
      const what = portChanged && epChanged ? T("endpoint and listen port") : portChanged ? T("listen port") : "endpoint";
      const title = !awgRm.length ? T("Change {what}?", { what }) : (portChanged || epChanged)
        ? T("Change {what} and remove {v1}?", { what, v1: awgRm.join(", ") }) : T("Remove {v1}?", { v1: awgRm.join(", ") });
      pushModal(html`<${ConfirmSheet} title=${title} confirmLabel=${T("Apply change")} warn=${true}
        body=${T("This reconfigures the interface on the node. Existing devices will NOT be able to connect using their old configs — you'll need to re-issue and re-distribute the QR codes. The interface's keys and devices are kept.")}
        note=${html`<${SubAutoNote}/>`}
        onConfirm=${() => doSave()}/>`);
      return;
    }
    doSave();
  };
  // enable Save only when something would change — mirror doSave()'s body; a down/stopped iface always allows Save (= bring-up)
  const _ifBody = { endpoint_host: host.trim(), listen_port: port.trim(), dns: dns.trim(), mtu: mtu.trim(), keepalive: ka.trim(), reach, ...egressBody(eg) };
  const _ifOrig = { endpoint_host: epHost, listen_port: String(meta.desired_port || meta.listen_port || ""), dns: (meta.dns || []).join(", "), mtu: String(meta.mtu || 1280), keepalive: String(meta.keepalive || 25), reach: meta.reach || "user", ...egressBody(egressInit(meta)) };
  const _awgTrim = src => AWG_ORDER.reduce((o, k) => { const v = String((src || {})[k] == null ? "" : (src || {})[k]).trim(); if (v) o[k] = v; return o; }, {});
  const edited = JSON.stringify(_ifBody) !== JSON.stringify(_ifOrig)
    || JSON.stringify([...blk].sort()) !== JSON.stringify([...(meta.block || [])].sort())
    // …a cell typed into, not one cleared: the update keeps what a body leaves out (it merges), so a blank cell changes nothing
    // and must not light Save — "-" is how a line is removed, and the line under the grid says so
    || (isAwg && Object.entries(_awgTrim(awg)).some(([k, v]) => v !== (_awgTrim(meta.awg_params)[k] || ""))) || genChanged;
  const ifaceDirty = notup || edited;
  // ⚠️ WHAT WAS CHANGED BY A CLICK COUNTS AS A CHANGE TO LOSE. The sheet's own guard sees typed fields only (input/change), so the
  // AmneziaWG version switch, the access level, the exit and its routing rules, the filter chips — all clicks — closed on
  // Escape, ✕ or a click outside with no word, and the footer's Cancel bypassed the guard altogether (1.8.8 qualification: a
  // pending 2.0 → 3.1 switch vanished on Escape while a changed port asked). `edited` is the same test that enables Save;
  // a down interface's bring-up (`notup`) is not an edit.
  const dirtyRef = useRef(false), closeRef = useRef(null);
  dirtyRef.current = edited;
  return html`<${Sheet} title=${T("Edit {v1} interface · {v2}", { v1: kindOf(node, iface).toUpperCase(), v2: iface })} width=${720} dirtyRef=${dirtyRef} closeRef=${closeRef} err=${saveErr}
    foot=${html`<${Fragment}><button class="btn btn-ghost danger" onClick=${() => pushModal(html`<${DeleteIfaceSheet} node=${node} iface=${iface}/>`)}><${Ic} i="trash"/>${T("Delete")}</button>
      ${notup
        ? html`<button class="btn btn-ghost" style="margin-left:8px" disabled=${busy} title=${T("Bring this interface up on the node")} onClick=${() => { closeModal(); startOrRestartIface(node, iface, "start"); }}><${Ic} i="play"/> ${(isMobile() ? T("rowact|Start") : T("Start service"))}</button>`
        : html`<${Fragment}><button class="btn btn-ghost" style="margin-left:8px" disabled=${busy} title=${T("Take this interface down on the node (stays down until started)")} onClick=${() => { closeModal(); startOrRestartIface(node, iface, "stop"); }}><${Ic} i="stop"/> ${(isMobile() ? T("rowact|Stop") : T("Stop service"))}</button><button class="btn btn-ghost" style="margin-left:8px" disabled=${busy} title=${T("Bounce this interface's service on the node (down then up)")} onClick=${() => { closeModal(); startOrRestartIface(node, iface, "restart"); }}><${Ic} i="refresh"/> ${(isMobile() ? T("rowact|Restart") : T("Restart service"))}</button><//>`}
      <span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${() => (closeRef.current ? closeRef.current() : closeModal())}>${T("Cancel")}</button><button class="btn btn-primary" disabled=${busy || !!egressSaveBlock(eg, emode) || !!iperr || !!mimErr || !ifaceDirty} title=${iperr || egressSaveBlock(eg, emode) || mimErr || (!ifaceDirty ? T("No changes to save") : "")} onClick=${save}>${T("Save")}</button></>`}>
    <div class="iface-intro"><div>${Trich("Changing the *endpoint* or *port* will break the existing clients' connections; you will need to re-distribute the configs / QR codes.")}</div></div>
    ${idown ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Trich("This interface is *down* on the node. Change the *Listen port* to a free one and *Save* — the panel will write the new port and restart the interface to bring it up.")}</span></div>` : null}
    ${((meta.drift && meta.drift.public_key) || driftDone) ? (() => {
      // Once the operator acts, this area becomes a terminal confirmation (no buttons), kept for the life of the
      // sheet via driftDone so the stale Adopt/Restore buttons never linger. ADOPT is instant (panel-side) → one
      // terminal "adopted". RESTORE is two-phase (request → node reverts on its next sync) → restoring →
      // restored (drift cleared) OR restore-failed (the node reported an error via cmd_errors — retry below).
      const rerr = driftDone === "restoring" ? (nrec.cmd_errors || {})[iface] : null;
      if (driftDone === "adopted") return html`<div class="notice ok"><${Ic} i="check"/><span>${Trich("*New server key adopted.* Re-issue and re-distribute the QR codes / configs — *subscribed users update automatically*.")}</span></div>`;
      if (driftDone === "restoring" && !rerr) {
        return (meta.drift && meta.drift.public_key)
          ? html`<div class="notice ok"><${Ic} i="check"/><span>${Trich("*Restoring the original key…* The node reverts to its backed-up key on its next sync — existing clients keep working, no re-distribution.")}</span></div>`
          : html`<div class="notice ok"><${Ic} i="check"/><span>${Trich("*Original key restored.* The node reverted to its backed-up key — existing clients keep working, no re-distribution needed.")}</span></div>`;
      }
      // else: the drift warning + buttons — also the RESTORE-FAILED retry surface (driftDone==="restoring" && rerr).
      // Restore only helps if the node's key BACKUP is the blessed key. `drift_restorable === false` means the
      // node reported a backup that can't restore it (a re-created node whose backup IS the new key) → hide
      // Restore, steer to Adopt. Unknown (old node not reporting a backup pubkey) → keep offering Restore.
      const canRestore = meta.drift_restorable !== false;
      // ⚠️ T-22 ②: and when the BOX cannot restore it, the VAULT still can. This is the state a migration
      // lands in — the node minted a key on its first sync and backed THAT up, so reverting to the backup
      // is a no-op, while the original sits in the operator's Encryption Vault, openable. Until now the
      // panel hid Restore here and steered to Adopt, i.e. re-key every client, with the real key in reach.
      const vaultRestore = !canRestore && !!meta.drift_key_blob;
      const vaultAct = html`<div class="kd-act">
        <button type="button" class="kd-btn kd-restore" onClick=${async () => {
          // Unseal with the vault, RE-seal to this node's transport key, relay ciphertext — the exact path
          // /api/iface/recreate has always used for a wiped box. The panel never sees the key.
          let sealed;
          try {
            await ensureVaultUnlocked();
            sealed = await ivkResealForNode(node, { key_source: "vault", key_blob: meta.drift_key_blob });
          } catch (e) { return toast((e && e.message) || T("Failed"), "err"); }
          if (!sealed) return toast(T("No escrowed key is stored for this interface."), "err");
          const r = await api.ifaceRestore({ node, iface, key: "public_key", sealed_key: sealed });
          if (!r.ok) return toast(srvText(r) || T("Failed"), "err");
          setDriftDone("restoring"); await Store.poll();
        }}>${T("Restore from the vault")}</button>
        <span class="faint kd-hint">${T("Puts the original key back from your Encryption Vault — existing clients keep working, no re-distribution.")}</span>
      </div>`;
      const restoreAct = html`<div class="kd-act">
        <button type="button" class="kd-btn kd-restore" onClick=${async () => { const r = await api.ifaceRestore({ node, iface, key: "public_key" }); if (!r.ok) return toast(srvText(r) || T("Failed"), "err"); setDriftDone("restoring"); await Store.poll(); openConfirm({ title: T("Restoring the original key"), confirmLabel: T("Got it"), body: T("The node is reverting this interface to its backed-up original server key on its next sync. Existing clients keep working — no re-distribution needed.") }); }}>${T("Restore original key")}</button>
        <span class="faint kd-hint">${T("Reverts to the backed-up key — existing clients keep working, no re-distribution.")}</span>
      </div>`;
      const adoptAct = html`<div class="kd-act">
        <button type="button" class="kd-btn kd-adopt" onClick=${() => pushModal(html`<${ConfirmSheet} title=${T("Adopt the new server key?")} confirmLabel=${T("Adopt new key")} warn=${true} body=${T("Every client on this interface will stop connecting with their current config. You must re-issue and re-distribute every QR code / config. The original key is discarded.")} onConfirm=${async () => { const r = await api.ifaceAdopt({ node, iface, key: "public_key" }); if (!r.ok) return toast(srvText(r) || T("Failed"), "err"); setDriftDone("adopted"); await Store.poll(); openModal(html`<${ConfirmSheet} title=${T("New server key adopted")} confirmLabel=${T("Got it")} note=${html`<${SubAutoNote}/>`} body=${T("The node's new server key is now the panel's key for this interface. Every client's existing config / QR for this interface has stopped working — re-issue and re-distribute the new QR codes / configs to them.")}/>`); }}/>`)}>${T("Adopt new key")}</button>
        <span class="faint kd-hint">${canRestore ? T("Accept the node's new key — you'll re-distribute every QR.")
            : vaultRestore ? T("Accept the node's new key instead of restoring the original — you'll re-distribute every QR.")
            : T("The node was re-created and no longer holds the original key, so Restore can't recover it — Adopt is the only option. You'll re-distribute every QR.")}</span>
      </div>`;
      return html`<div class="notice warn">
        <${Ic} i="warn"/><span>${rerr
          ? restoreFailed(rerr)
          : html`${Trich("*Server key changed on the node.* This interface's server keypair was rotated directly on the server, so *every client's existing config / QR for this interface no longer connects*.")} ${canRestore ? T("The node kept a backup of the original key.")
             : vaultRestore ? Trich("*The box no longer holds the original key* (it was re-created), but your *Encryption Vault does* — restore it from there and every existing config keeps working.")
             : Trich("*The node no longer holds the original key* (it was re-created), so it can't be restored — only adopted.")}`}
          <div class=${"keydrift-acts" + ((canRestore || vaultRestore) ? "" : " one")}>
            ${canRestore ? restoreAct : vaultRestore ? vaultAct : null}
            ${adoptAct}
          </div>
        </span></div>`;
    })() : null}
    ${Object.entries(meta.drift || {}).filter(([k]) => k !== "public_key").length ? html`<div class="notice warn">
      <${Ic} i="warn"/><span>${Trich("*Edited directly on the server.* The panel paused pushing these so your change survives — Adopt to keep the server value, or Restore to re-apply the panel's:")}
      ${Object.entries(meta.drift).filter(([k]) => k !== "public_key").map(([k, v]) => html`<div style="margin-top:7px"><span class="mono">${k === "awg_params" ? T("AWG params") : k}</span> ${T("on node =")} <span class="mono">${k === "awg_params" ? Object.entries(v).map(([a, b]) => a + "=" + b).join(" ") : v}</span>
        <button type="button" class="linkbtn" style="margin-left:8px" onClick=${async () => { const r = await api.ifaceAdopt({ node, iface, key: k }); if (!r.ok) return toast(srvText(r) || T("Failed"), "err"); closeModal(); await Store.poll(); toast(T("Adopted the server value."), "ok"); }}>${T("Adopt")}</button>
        · <button type="button" class="linkbtn" onClick=${async () => { const r = await api.ifaceRestore({ node, iface, key: k }); if (!r.ok) return toast(srvText(r) || T("Failed"), "err"); closeModal(); await Store.poll(); toast(T("Restoring the panel value on the next sync."), "ok"); }}>${T("Restore panel value")}</button></div>`)}
      </span></div>` : null}
    <div class="field ipk-field subnet-row"><label>${T("Host tunnel IP")}</label><span class="ipk-val"><b>${(meta.address || "").split("/")[0] || meta.subnet || "—"}</b> <span class="faint">${T("(set at creation — delete & recreate to change)")}</span></span></div>
    <div class="row2">
      <div class="field"><label>${T("Endpoint host / IP")}</label>
        <${NodeIpPick} ips=${ipChoices(nrec)} value=${host} onChange=${setHost} auto=${T("Auto (node's detected address)")} customPlaceholder=${T("IP or hostname — e.g. vpn.example.com")}/>
        <div class="hint">${T("What clients dial — config-facing only")}</div></div>
      <div class="field"><label>${T("Listen port")}</label><input class=${iperr ? "bad" : ""} value=${port} onInput=${e => setPort(e.target.value)} placeholder=${String(meta.listen_port || "")}/>${iperr ? html`<div class="hint err">${iperr}</div>` : html`<div class="hint">${T("Applied to the node (currently {v1})", { v1: meta.listen_port || "—" })}</div>`}</div>
    </div>
    ${genSw ? html`<${AwgGenField} value=${gen} onChange=${setGen} no3=${no3} no2=${no2} was=${genWas} node=${node} nrec=${nrec}/>` : null}
    <${EgressPicker} node=${node} value=${eg} onChange=${setEg} noRules=${true}/>
    ${eg.mode === "smart" ? html`<${Disclosure} title=${rulesTitle(node)} sumCls="route"
      summary=${rulesSummary(node, eg.rows, eg.catchAll)}
      open=${disc.routing} onToggle=${() => tog("routing")}>
      <${RoutingRules} node=${node} iface=${iface} blk=${blk} rows=${eg.rows || []} catchAll=${eg.catchAll} exitIps=${eg.exitIps} directIp=${eg.ip || ""} onChange=${(rows, catchAll, exitIps, ip) => setEg({ ...eg, rows, catchAll, exitIps, ip })}/>
    <//>` : null}
    <${ReachField} node=${node} iface=${iface} value=${reach} onChange=${setReach}/>
    <${Disclosure} title=${T("Filters & abuse")} sumCls="on"
      summary=${blockActiveN(node, blk, eg.p2p) ? T("{v1} active", { v1: blockActiveN(node, blk, eg.p2p) }) : html`<span class="faint">${T("val|none")}</span>`}
      open=${disc.filters} onToggle=${() => tog("filters")}>
      <${BlockTraffic} node=${node} value=${blk} onChange=${setBlk} p2p=${eg.p2p} onP2p=${p => setEg(e => ({ ...e, p2p: p }))}/>
    <//>
    <${Disclosure} title=${T("Advanced settings")} summary=${T("MTU · keepalive · DNS") + (isAwg ? awgTail + " · " + MIMIC_TAIL[mimicOf(mimEff)]() : "") + (natPinApplies(eg) ? natTail : "")}
      open=${disc.advanced} onToggle=${() => tog("advanced")}>
      <div class="field secdiv"><label>${isAwg ? T("AmneziaWG settings") : T("WireGuard settings")}</label></div>
      <div class="row2">
        <div class="field"><label>MTU</label><input value=${mtu} onInput=${e => setMtu(e.target.value)} placeholder="1280"/><div class="hint">${T("Default for new devices")}</div></div>
        <div class="field"><label>${T("Persistent keepalive (s)")}</label><input value=${ka} onInput=${e => setKa(e.target.value)} placeholder="25"/><div class="hint">${T("0 disables · blank = 25")}</div></div>
      </div>
      <div class="field"><label>DNS</label><input value=${dns} onInput=${e => setDns(e.target.value)} placeholder=${T("https://8.8.8.8/dns-query, 1.1.1.1")}/><div class="hint">${T("Comma-separated")}</div></div>
      ${isAwg ? html`<div class="field"><label>${T("AmneziaWG parameters")}</label>
        <div class="hint" style="margin:0 0 8px">${T("Pushed to the node's interface and rendered into configs/QRs. Existing devices must re-import after a change, except a change of disguise: each side sends its own.")}</div>
        <${MimicPick} eff=${mimEff} was=${mimWas} port=${port} bad=${mimErr} onPick=${pickMimic}
          peers=${Store.recon.peers.filter(p => p.targets.some(t => t.node === node && t.iface === iface)).length}
          restart=${gen === "3.1" || AWG_ORDER.some(k => awgIsNone(awg[k]) && (meta.awg_params || {})[k] != null)}/>
        <div class="awg-cols">${AWG_COLS.map(grp => html`<div class="awg-col">${grp.map(k => html`<label class="awg-f"><span>${k}</span><input value=${awg[k] == null ? "" : awg[k]}
          class=${awgIsNone(awg[k]) ? "awg-none" : null} ...${meta.awg_exact && (meta.awg_params || {})[k] == null ? { placeholder: T("val|none") } : {}}
          onInput=${e => setAwgK(k, e.target.value)}/></label>`)}</div>`)}</div>
        <p class=${"hint awg-omit-hint" + (awgOmitIssue(awg) ? " err" : "")}>${awgOmitIssue(awg) || T("Type - in a cell to remove that line — every device re-imports, as with any change here outside I1–I5.")}</p>
        ${/* The 3.1 set as a fifth group — while the sheet says 3.1, the moment the switch is flipped too (setGen fills it), so
              one Save switches with the values wanted. HeaderProtectionKey and RandomTrailers
              change only through the switch (an editable key was a one-keystroke way to cut every client with no window), so
              they read set / on and ride along unchanged; the panel checks the rest (S ≥ 12, timings that do not cross). */
          gen === "3.1" ? html`<${Awg3Grid} value=${awg} onKey=${setAwgK}
            hpk=${awg.HeaderProtectionKey ? T("val|set") : genChanged ? T("val|new on switch") : "—"} rt=${awg.RandomTrailers || genChanged ? T("val|on") : "—"}
            hpkTip=${T("Changes only through the version switch — every device has to re-import after it.")}
            rtTip=${T("Changes only through the version switch — every device has to re-import after it.")}
            hint=${genChanged && awgLowS(awg)
              ? T("One of S1–S4 is below 12, which header protection refuses — the switch draws new ones.") : null}/>` : null}</div>` : null}
      <${NatSourcePick} node=${node} value=${eg} onChange=${setEg}/>
    <//>
    ${msg ? html`<div class=${"formmsg " + msg.k}>${msg.t}</div>` : null}
  <//>`;
}
