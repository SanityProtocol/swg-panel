/* grids.js — the shared peer table.
 *
 * LAYER 8 (see docs/APP-JS-SPLIT-PLAN.md). Above sheets-crud, because a row opens one.
 *
 * PeerGrid is one row per (peer, target) DEPLOYMENT, not per peer, and it is deliberately the same
 * component everywhere it appears — the Peers screen, the Live monitor, a user's expanded grid and the
 * interface detail page — so a deployment reads identically wherever you meet it. `live` swaps the pill
 * badge for an animated dot and drops the row actions; `agg` adds the Server/IF column.
 *
 * It sits here rather than in views.js because it OPENS things: the peer view, the edit sheet, the QR
 * modal. views.js is layer 3 and derives rows; this renders them and acts on them.
 */

import { esc, tkey, seen, dur, fmtBytes, isMobile } from "./util.js";
import { T } from "./i18n.js";
import { Store, api, useStore } from "./store.js";
import { targetType, nodeStale, ghostIface, ifaceIsAll, ifaceMatch, tgtXfer, tgtSeenAge, peerUncategorised, tgtIps } from "./model.js";
import {
  Ic, Tag, Badge, Dropdown, SearchBox, secTitle, footRow, Popover, toast, openModal, openConfirm,
  rowSingle, rowDouble, rowNoSelect, RowError, connDot, endpointCell, rateCell, xferCell, DepBadge,
  gridIfaceTag, gridIfacesTag, gridStatusBadge, uncatPop, badgeWithReason, lifecycleIcon, statusLabel, dlul, rowError, statusReason,
  Portal, Sheet, closeModal,
} from "./ui.js";
import {
  peersView, sortPeerRows, peerSortBy, pageScroll, pageSizeOpts, searchMatch, peerMatchesQ, ifaceOptGroups,
  nodeFilterOptions, ifaceFilterOptions, orphCount, OnlinePeersTag, revealUser,
  dashNodes, dashNodeOn, dashToggleNode, trafficRangeLabel, PEER_DEFDIR,
} from "./views.js";
import {
  UserCombo, assignPeer, confirmUnassign, confirmDeletePeer, confirmRestoreDeployment,
  confirmCorrectDeployment, openRecreateRekey, peerBlockBtn,
} from "./peer-actions.js";
import { PeerTrafficCell } from "./traffic-ui.js";
import { limitHeld, heldTitle, heldCls } from "./limits.js";
import { openPeerConfigs, ReachedByBody } from "./peer-ui.js";
import { openEditPeer, openPeerView, openPeerNetworks } from "./sheets-crud.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

// `live` (the Live monitor): status is the animated connDot (not the pill badge), an Endpoint column is added
// (turn peers show "Local turn-proxy"), the row actions + assign-to-user dropdown are dropped (read-only).
// `sort`/`dir`/`onSort` make every column header a clickable order-by.
// NETWORKS P3 (feature 7) — this peer fronts networks: an icon + count chip beside its interface tag, lit while the deployment
// shown is online; the networks themselves are on hover. Built from the peer record and the row's own online flag, so it
// costs the grid nothing it did not already have. ⚠️ It used to follow the TITLE with the word "network(s)", and a long
// title ran it into the next column (Peers, Online) — the interface tag's cell is sized for chips.
// ⚠️ NO `title`. The caption listed the prefixes and whether the deployment was up; the bubble says that AND who actually
// reaches them, which is the question the chip raises. A native tooltip would also sit on top of the bubble it competes with.
// The chip also opens the device's Networks window (operator, 2026-09-17), and so does the bubble's View — a click on it never
// reaches the row, which `_rowInteractive` skips by this class.
const gwTag = (p, t) => html`<${Popover} hoverOnly cls="grp-pop" popCls="netroute-bub netbub-wide"
  trigger=${html`<span class=${"tg tg-gw" + (t.online ? "" : " muted")} role="button" tabIndex="0" onClick=${() => openPeerNetworks(p)}
    onKeyDown=${e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPeerNetworks(p); } }}
    aria-label=${T("Who reaches the networks behind this device")}>
    <${Ic} i="network"/>${p.routes.length}</span>`}>
  <${ReachedByBody} peer=${p} blocked=${!!(p.selfDisabled || p.userDisabled) || p.status === "expired"} down=${!t.online} onView=${() => openPeerNetworks(p)}/>
<//>`;

// `ranged` (the Peers screen and the Users screen's lists): the Total column is the window's (traffic.js), not the live
// wire counter, which moves into that cell's bubble (O2). `owner`: a user's own list — a device's figure is what it
// carried while it was theirs, so the list adds up to the user's row.
export function PeerGrid({ rows, agg, node, iface, shownByPeer, q, blocked, hideUser, loc, live, grouped, sort, dir, onSort, ranged, owner }) {
  const arrow = c => sort === c ? (dir < 0 ? "↓ " : "↑ ") : "";
  const th = (c, label, cls) => onSort ? html`<th class=${(cls ? cls + " " : "") + "clk"} onClick=${() => onSort(c)}>${arrow(c)}${label}</th>` : html`<th class=${cls || ""}>${label}</th>`;
  // A GROUPED row stands for the peer's deployments THAT THIS VIEW MATCHES, so its count badge must too:
  // under "All AmneziaWG" a peer on awg0 + wdtt3 is one awg deployment here, not two interfaces. The
  // peer's other deployments are not lost — they are what the +N beside the address already covers.
  const matchedOf = p => (p.targets || []).filter(d => (node === "*" || d.node === node) && ifaceMatch(d.iface, iface, d));
  return html`<div class="tablewrap"><table class=${"peergrid" + (live ? " live" : "") + (loc ? " loc" : "")}>
    <thead><tr>${th("status", live ? "" : T("col|Status"), "h-status")}${loc
      ? html`${hideUser ? null : th("user", T("col|User"), "h-user")}${th("title", T("col|Title"), "h-title")}${live ? th("endpoint", T("col|Endpoint"), "h-ep") : null}${th("address", T("col|Address"), "h-addr")}${th("server", T("col|Node"), "h-node")}`
      : html`${hideUser ? null : th("user", T("col|User"), "h-user")}${th("title", T("col|Title"), "h-title")}${agg ? th("server", node === "*" ? T("col|Node") : T("col|IF"), "h-node") : null}${th("address", T("col|Address"), "h-addr")}${live ? th("endpoint", T("col|Endpoint"), "h-ep") : null}`
    }${th("online", T("col|Online"), "h-online")}${th("rate", T("col|Rate") + " ↓↑", "h-rate")}${ranged && !live ? th("rtotal", trafficRangeLabel() + " ↓↑", "h-total") : th("total", T("col|Total") + " ↓↑", "h-total")}${live ? null : html`<th class="h-acts"></th>`}</tr></thead>
    <tbody>
      ${rows.length ? rows.map(({ p, t }) => {
        const obs = t.observed;
        const u = p.user_id ? Store.user(p.user_id) : null;
        const hidden = p.targets.filter(d => !(shownByPeer[p.id] || new Set()).has(tkey(d.node, d.iface)));   // this peer's deployments not shown in the grid
        const fresh = Store.recentlyCreated[p.id] && (Date.now() - Store.recentlyCreated[p.id] < 2500);   // just-created → one-shot glow
        const re = rowError("peer:" + p.id);   // pinned action failure → shown on the status hover bubble, not inline
        const gw = (p.routes || []).length ? gwTag(p, t) : null;   // beside the interface tag, wherever this layout puts it
        return html`<tr key=${p.id + "|" + tkey(t.node, t.iface)} data-peer=${p.id} class=${"clk" + (fresh ? " pcreate" : "")} title=${T("Double-click for QR / configs")} onMouseDown=${rowNoSelect} onClick=${e => rowSingle(e, () => openPeerView(p.id, t.node, t.iface))} onDblClick=${e => rowDouble(e, () => openPeerConfigs(p))}>
          <td data-label=${T("col|Status")} class="c-status">${(() => {
            // ⚠️ THE NETWORKS CHIP IS ITS OWN HOVER BUBBLE, so it must not sit inside the status wrappers below:
            // .turnwrap opens its bubble on any hover in its subtree, and uncatPop is a Popover around whatever it is
            // handed — with the chip inside either, hovering it opened two bubbles at once, anchored differently.
            const ifaceB = loc ? gridIfaceTag(t, live) : null;   // live: inside the status bubbles below — no native tooltip over them
            const gwB = loc ? gw : null;   // the Private tag is not here: it rides the title — see titleCell
            if (!live) return html`${gridStatusBadge(t, p, re)}${ifaceB}${gwB}`;
            const dot = html`<span class=${"condot " + (t.status === "faulty" ? "faulty" : t.status === "blocked" ? "blocked" : t.online ? "on" : "off")}></span>`;
            if (re) {
              return html`<span class="turnwrap" title="">${dot}${ifaceB}
                <span class="turnbub statusbub err"><span class="statusbub-h" style="color:var(--dangling)"><${Ic} i="err"/>${T("Error")}</span>${re.msg}</span></span>${gwB}`;
            }
            // Uncategorised: the live view has no pill to recolour, so the DOT carries it — amber and pulsing,
            // "online, but not being category-routed". Same bubble as the grid badge, shared from ui.js so the
            // sentence exists once. Ranked below a real fault: a faulty/blocked peer has a worse problem.
            if (peerUncategorised(t) && t.status !== "faulty" && t.status !== "blocked") {
              return html`${uncatPop(html`<span class="condot uncat"></span>${ifaceB}`)}${gwB}`;
            }
            // faulty / blocked → the "why" bubble on hovering the dot OR the interface badge (same as the peer-grid badge)
            if (t.status === "faulty" || t.status === "blocked") {
              return html`<span class="turnwrap" title="">${dot}${ifaceB}
                <span class="turnbub statusbub"><span class="statusbub-h" style="color:var(--fault)"><${Ic} i="warn"/>${t.status === "blocked" ? T("status|Restricted") : T("status|Faulty")}</span>${statusReason(t.status)}</span></span>${gwB}`;
            }
            return html`<span class=${"condot " + (t.online ? "on" : "off")} title=${t.online ? T("status|Online") : T("Offline")}></span>${ifaceB}${gwB}`;
          })()}</td>
          ${(() => {
            const titleCell = html`<td data-label=${T("col|Title")} class="c-name">${lifecycleIcon(p, t.status)}${(() => {
              const nm = p.title ? html`<b>${p.title}</b>` : html`<span class="faint">${T("Untitled")}</span>`;
              // ⚠️ PRIVATE WAS INVISIBLE EVERYWHERE BUT ITS OWN EDIT SHEET, so it was given a tag — and the tag first went
              // into the STATUS cell, a fixed-width column already holding a nowrap pill: on the Peers screen it ran 30px
              // into the owner's name ("личное" over "n-anna", measured at 1420px). It belongs to the DEVICE, in every
              // layout, so it sits by the title like the networks chip below: in one row with it, the TITLE truncating
              // and the tags never pushed past the cell's edge.
              const priv = p.private ? html`<span class="tg tg-priv" title=${T("Only this user's own devices reach it and the networks behind it")}>${T("tag|private")}</span>` : null;
              const rtr = p.router ? html`<span class="tg tg-router" title=${T("Several devices share this address — the torrent guard never cuts it as a whole")}>${T("tag|router")}</span>` : null;
              // No interface column in this layout, so the networks chip stays by the title too.
              const chip = !loc && !agg && gw ? gw : null;
              return priv || rtr || chip ? html`<span class="namewrap">${nm}${priv}${rtr}${chip}</span>` : nm;
            })()}</td>`;
            // c-addr / c-ep and the actions' data-lbl are what the phone's card layout reads (m/m.css); nothing styles them on a desktop
            const addrCell = html`<td data-label=${T("col|Address")} class="c-addr"><span class="addr">${t.ip || "—"}</span>${hidden.length ? html`<${DepBadge} others=${hidden}/>` : null}</td>`;
            const epCell = html`<td data-label=${T("col|Endpoint")} class="c-ep">${endpointCell(t)}</td>`;
            const nodeCell = html`<td data-label=${T("col|Node")} class="c-node"><div class="srvcell"><span class="srv-name" style=${"color:" + (Store.nodeColor(t.node) || "var(--ink)")}>${Store.nodeName(t.node)}</span></div></td>`;
            // The row's tooltip advertises "Double-click for QR / configs", but this cell is a SINGLE-click link to
            // the user — so it carries its own title, overriding the row's. A cell whose tooltip describes a
            // different action than the one it performs is worse than no tooltip.
            const userCell = hideUser ? null : html`<td data-label=${T("col|User")} class=${"usercell" + (u ? " linked" : "")}
              title=${u ? T("Click to open this user's details") : (live ? "" : T("Assign this device to a user"))}
              onClick=${u ? (e => { e.stopPropagation(); revealUser(u.id); }) : (e => e.stopPropagation())}>
              ${u ? html`<a class="namecell" href="#/users" onClick=${e => { e.preventDefault(); e.stopPropagation(); revealUser(u.id); }}><span>${u.name}</span><${Ic} i="user"/></a>`
                  : (live ? html`<span class="faint">${T("status|Unassigned")}</span>` : html`<div class="assigncell"><${UserCombo} onPick=${uid => assignPeer(p, uid)}/></div>`)}</td>`;
            // embedded / live-peers: Status · [User] · Title · [Endpoint (live)] · Address · Node — iface badge sits by the status
            if (loc) return html`${userCell}${titleCell}${live ? epCell : null}${addrCell}${nodeCell}`;
            const srvAgg = agg ? html`<td data-label=${node === "*" ? T("col|Node") : T("col|IF")} class="c-node"><div class="srvcell">
              ${node === "*" ? html`<span class="srv-name" style=${"color:" + (Store.nodeColor(t.node) || "var(--ink)")}>${Store.nodeName(t.node)}</span>` : null}
              ${gw ? html`<span class="srvtags">${ifaceIsAll(iface) ? (grouped ? gridIfacesTag(t, matchedOf(p)) : gridIfaceTag(t)) : null}${gw}</span>`
                : (ifaceIsAll(iface) ? (grouped ? gridIfacesTag(t, matchedOf(p)) : gridIfaceTag(t)) : null)}
            </div></td>` : null;
            return html`${userCell}${titleCell}${srvAgg}${addrCell}${live ? epCell : null}`;
          })()}
          <td data-label=${T("col|Online")} class="c-online"><span class="when">${seen(tgtSeenAge(t))}</span></td>
          ${(() => { const xf = tgtXfer(t), held = live ? limitHeld(p, t) : null; return html`
          <td data-label=${T("col|Rate")} class=${"c-rate" + heldCls(held)} title=${held ? heldTitle(held) : null}>${rateCell(xf ? xf.rx_speed : 0, xf ? xf.tx_speed : 0)}</td>
          <td data-label=${T("col|Total")} class="c-total">${ranged && !live
            ? html`<${PeerTrafficCell} pid=${p.id} owner=${owner} wire=${xf} iface=${t.iface}
                ungrouped=${!grouped && !loc && p.targets.length > 1}
                filtered=${(grouped || loc) && matchedOf(p).length < p.targets.length}/>`
            : xferCell(...dlul(xf ? xf.rx_bytes : 0, xf ? xf.tx_bytes : 0))}</td>`; })()}
          ${/* Live draws no controls on a desktop; a phone keeps them behind the row's swipe, as on every list (operator, 2026-10-29) */""}
          ${live && !isMobile() ? null : html`<td data-label="" class="rowacts" onClick=${e => e.stopPropagation()}>
            ${(() => { const gh = ghostIface(t.node, t.iface); return (gh && gh.ripe)
              ? html`<button class="iconbtn ghost" data-lbl=${T("Recreate")} title=${T("Recreate & rekey — {iface} is gone with no recoverable key; recreate it fresh and reissue every client's config", { iface: t.iface })} onClick=${() => openRecreateRekey(t.node, t.iface)}><${Ic} i="refresh"/></button>`
              : t.restorable
                ? html`<button class="iconbtn restore" data-lbl=${T("Restore")} title=${T("Restore interface {iface} (recreate the missing interface with its original identity — recovers every device on it)", { iface: t.iface })} onClick=${() => confirmRestoreDeployment(p, t)}><${Ic} i="refresh"/></button>`
                : t.correctable
                  ? html`<button class="iconbtn correct" data-lbl=${T("Fix")} title=${T("Fix address — {ip} is outside {iface}'s subnet", { ip: t.ip || "?", iface: t.iface })} onClick=${() => confirmCorrectDeployment(p, t)}><${Ic} i="check"/></button>`
                  : html`<button class="iconbtn qr" data-lbl="QR" title=${T("Show QR / configs")} onClick=${() => openPeerConfigs(p)}><${Ic} i="qr"/></button>`; })()}
            <button class="iconbtn" disabled=${blocked} data-lbl=${T("Edit")} title=${blocked ? T("Unavailable while the node is down / converting") : T("Edit device")} onClick=${() => openEditPeer(p, { node: t.node, iface: t.iface })}><${Ic} i="pencil"/></button>
            ${p.unassigned
              ? html`<button class="iconbtn danger" disabled=${blocked} data-lbl=${T("Delete")} title=${blocked ? T("Unavailable while the node is down / converting") : T("Delete device")} onClick=${() => confirmDeletePeer(p)}><${Ic} i="trash"/></button>`
              : html`<button class="iconbtn danger" disabled=${blocked} data-lbl=${T("Unassign")} title=${blocked ? T("Unavailable while the node is down / converting") : T("Unassign device")} onClick=${() => confirmUnassign(p)}><${Ic} i="link"/></button>`}
          </td>`}</tr>`;
      }) : html`<tr><td colspan=${((agg || loc) ? 9 : 8) - (hideUser ? 1 : 0)} class="empty"><b>${q ? T("No matches") : T("No devices here")}</b>${q ? T("Try a different search.") : (!agg ? T("Create one, or copy an existing device onto this interface.") : T("No devices yet."))}</td></tr>`}
    </tbody></table></div>`;
}

// The sortable header line above a users list — same grid columns as .urow-head so the titles (which the rows no
// longer repeat inline) sit over their columns.
export function UsersHeader({ sort, dir, onSort, live }) {
  const arrow = c => sort === c ? (dir < 0 ? "↓ " : "↑ ") : "";
  const th = (c, label, cls) => html`<span class=${"clk" + (cls ? " " + cls : "")} onClick=${() => onSort(c)}>${arrow(c)}${label}</span>`;
  return html`<div class="uhead">
    <span></span>${th("status", T("col|Status"))}${th("name", T("col|User"))}
    <span class=${"u-right" + (live ? " live" : "")}>${th("peers", T("col|Devices"), "uh-pc")}${th("nodes", T("col|Nodes"), "uh-srv")}${th("last", T("col|Online"), "uh-last")}${th("rate", T("col|Rate") + " ↓↑", "uh-r uh-rate")}${live ? th("total", T("col|Total") + " ↓↑", "uh-r") : th("rtotal", trafficRangeLabel() + " ↓↑", "uh-r")}${live ? null : html`<span></span>`}</span>
  </div>`;
}

// A self-contained peers panel (toolbar + shared PeerGrid + pager) over a GIVEN peer set. Reused for the
// unassigned grid and each user's expanded grid, so they look/behave exactly like the Peers screen. The
// server / interface dropdown options are derived from the set itself (only servers/ifaces that have rows).
// A list's toolbar on a phone (MOBILE-PLAN P0): the search stays, the filters go behind one Filters button into a sheet — five
// controls do not fit a 390 px row. A dot on the button while one is set. `controls(redraw)` draws them; each filter's own
// handler re-renders the screen, `redraw` the sheet.
// ⚠️ THE SCREEN'S LATEST CONTROLS, not the ones it opened with: its node and interface dropdowns are built from that render's
// values, so a closure kept from the opening tap showed the old selection and the old node's interfaces after a pick (review
// F6). Every render of the screen hands filterBtn its controls; the open sheet draws those and redraws when they arrive.
// Which button: `key` (a grid's own view object where one screen draws several), else the call site's code.
let _fsCtl = null, _fsRedraw = null, _fsKey = null;
export function FilterSheet({ controls }) {
  useStore();
  const [, redraw] = useState(0);
  useEffect(() => { _fsRedraw = () => redraw(x => x + 1); return () => { _fsRedraw = null; _fsCtl = null; _fsKey = null; }; }, []);
  return html`<${Sheet} title=${T("Filters")} noGuard=${true}
    foot=${html`<button class="btn btn-primary" onClick=${closeModal}>${T("Done")}</button>`}>
    <div class="mfilters">${(_fsCtl || controls)(() => redraw(x => x + 1))}</div>
  <//>`;
}
// …and the list's ORDER there too: a phone draws no column headers to click (operator, 2026-10-29). `view[sk]` / `view[dk]` are
// the same sort and direction the headers set on a desktop; `cols` = [[key, label]].
export function sortField(view, sk, dk, cols, defdir, reset) {
  return html`<div class="msort"><span class="msort-l">${T("Sort by")}</span>
    <${Dropdown} className="selwrap" ariaLabel=${T("Sort by")} value=${view[sk]} options=${cols.map(([value, label]) => ({ value, label }))}
      onChange=${v => { view[sk] = v; view[dk] = defdir[v] || 1; reset(); }}/>
    <button type="button" class="btn btn-ghost msort-dir" aria-label=${view[dk] < 0 ? T("Descending") : T("Ascending")} title=${view[dk] < 0 ? T("Descending") : T("Ascending")}
      onClick=${() => { view[dk] = -(view[dk] || 1); reset(); }}>${view[dk] < 0 ? "↓" : "↑"}</button></div>`;
}
export const PEER_SORT = () => [["status", T("col|Status")], ["title", T("col|Title")], ["user", T("col|User")], ["server", T("col|Node")],
  ["address", T("col|Address")], ["online", T("col|Online")], ["rate", T("col|Rate")], ["total", T("col|Total")]];
export const USER_SORT = live => [["status", T("col|Status")], ["name", T("col|User")], ["peers", T("col|Devices")], ["nodes", T("col|Nodes")],
  ["last", T("col|Online")], ["rate", T("col|Rate")], ...(live ? [["total", T("col|Total")]] : [])];
export const GROUP_SORT = () => [["name", T("col|Group")], ["members", T("col|Members")], ["peers", T("col|Devices")], ["nodes", T("col|Nodes")],
  ["nets", T("col|Networks")], ["rate", T("col|Rate")]];
export const filterBtn = (on, controls, key) => {
  const k = key || String(controls);
  if (_fsRedraw && _fsKey === k && _fsCtl !== controls) { _fsCtl = controls; queueMicrotask(_fsRedraw); }
  return html`<button class=${"iconbtn mfilter-btn" + (on ? " on" : "")} title=${T("Filters")} aria-label=${T("Filters")}
    onClick=${() => { _fsKey = k; _fsCtl = controls; openModal(html`<${FilterSheet} controls=${controls}/>`); }}><${Ic} i="sliders"/></button>`; };

export function EmbeddedPeers({ peers, view, onNew, newLabel, hideUser, hideToolbar, collapse, live, onlineOnly, freezeKey, owner }) {
  const [, force] = useState(0);
  const bump = () => force(x => x + 1);
  const nodeSet = new Set(), ifByNode = {};
  for (const p of peers) for (const t of p.targets) { nodeSet.add(t.node); (ifByNode[t.node] = ifByNode[t.node] || new Set()).add(t.iface); }
  const nodes = [...nodeSet].sort((a, b) => Store.byNode(a, b));
  const multiServer = nodes.length > 1;
  if (view.node && view.node !== "*" && !nodeSet.has(view.node)) view.node = "";
  if (!view.node) view.node = multiServer ? "*" : (nodes[0] || "*");
  // with no toolbar (a user's expanded grid) there's no way to change the filter, so always show ALL the
  // set's peers — never let a stale single-server view hide peers on another node.
  const node = hideToolbar ? "*" : view.node;
  const ifaceOpts = node === "*"
    ? [...new Set(Object.values(ifByNode).flatMap(s => [...s]))].sort()
    : [...(ifByNode[node] || [])].sort();
  const ifaceDefault = () => (node === "*" || ifaceOpts.length > 1) ? "*" : (ifaceOpts[0] || "*");
  if (!view.iface) view.iface = ifaceDefault();
  if (!ifaceIsAll(view.iface) && !ifaceOpts.includes(view.iface)) view.iface = ifaceDefault();
  const iface = hideToolbar ? "*" : view.iface;
  const agg = node === "*" || ifaceIsAll(iface);
  const q = (view.q || "").toLowerCase();

  let rows = [];
  const shownByPeer = {};
  if (collapse) {
    // one row PER PEER (a representative deployment); the peer's other interfaces surface as a +N badge
    for (const p of peers) {
      let ts = p.targets.filter(t => (node === "*" || t.node === node) && ifaceMatch(t.iface, iface, t));
      if (onlineOnly) ts = ts.filter(t => t.online);   // Online filter → only the peer's online deployments
      if (!ts.length) continue;
      if (!searchMatch((p.title || "") + " " + (p.name || "") + " " + p.targets.map(t => tgtIps(t).join(" ") + " " + Store.nodeName(t.node) + " " + t.iface).join(" "), q)) continue;
      const rep = ts.slice().sort((a, b) => (b.online ? 1 : 0) - (a.online ? 1 : 0))[0];   // prefer an online deployment
      rows.push({ p, t: rep, o: owner });   // `o`: PEER_SORT.rtotal reads what the device carried while it was the owner's
      shownByPeer[p.id] = new Set([tkey(rep.node, rep.iface)]);   // only the rep is "shown" → the rest become +N
    }
  } else {
    for (const p of peers) for (const t of p.targets) {
      if (node !== "*" && t.node !== node) continue;
      if (!ifaceMatch(t.iface, iface, t)) continue;
      if (onlineOnly && !t.online) continue;
      rows.push({ p, t, o: owner });
    }
    if (q) rows = rows.filter(({ p, t }) => searchMatch((p.title || "") + " " + (p.name || "") + " " + tgtIps(t).join(" ") + " " + Store.nodeName(t.node) + " " + t.iface, q));
    for (const { p, t } of rows) (shownByPeer[p.id] = shownByPeer[p.id] || new Set()).add(tkey(t.node, t.iface));
  }
  if (!view.sort) { view.sort = "status"; view.dir = -1; }
  // freeze the order so an edit/rotate (a status change) doesn't make the row jump out of view
  rows = sortPeerRows(rows, view.sort, view.dir, freezeKey ? freezeKey + "|" + node + "|" + iface : null);

  const pageSize = view.pageSize || 20;
  const totalPages = Math.max(1, Math.ceil(rows.length / pageSize));
  const page = Math.min(Math.max(1, view.page || 1), totalPages);
  const pageRows = rows.slice((page - 1) * pageSize, page * pageSize);
  const setPage = p => { view.page = p; bump(); };

  return html`<div class="peerspanel">
    ${hideToolbar ? null : html`<div class=${"toolbar sub" + (isMobile() ? " mtoolbar" : "")}>
      <${SearchBox} placeholder=${T("Search title, address…")} value=${view.q || ""} onInput=${e => { view.q = e.target.value; view.page = 1; bump(); }}/>
      ${(() => { const dd = r => html`${multiServer ? html`<${Dropdown} className="selwrap" ariaLabel=${T("All nodes")} value=${node}
        onChange=${v => { view.node = v; view.iface = ""; view.page = 1; bump(); if (r) r(); }}
        options=${[{ value: "*", label: T("All nodes") }, ...nodes.map(n => ({ value: n, label: Store.nodeName(n) }))]}/>` : null}
      ${ifaceOpts.length > 1 ? html`<${Dropdown} className="selwrap" ariaLabel=${T("All interfaces")} value=${iface}
        onChange=${v => { view.iface = v; view.page = 1; bump(); if (r) r(); }}
        options=${[{ value: "*", label: T("All interfaces") }, ...ifaceOptGroups(ifaceOpts)]}/>` : null}`;
        // a phone: the search, and the filters (and the order) behind the Filters button, as on every list there
        return isMobile() ? filterBtn(node !== (multiServer ? "*" : (nodes[0] || "*")) || iface !== ifaceDefault(), r => html`${dd(r)}${sortField(view, "sort", "dir", PEER_SORT(), PEER_DEFDIR, () => { view.page = 1; bump(); r(); })}`, view) : dd(); })()}
      ${onNew ? html`<span class="grow"></span><button class="btn btn-primary btn-mini" onClick=${onNew}><${Ic} i="plus"/> ${newLabel || T("New device")}</button>` : null}
    </div>`}
    <${PeerGrid} rows=${pageRows} agg=${agg} node=${node} iface=${iface} shownByPeer=${shownByPeer} q=${view.q} hideUser=${hideUser} loc=${collapse} live=${live} ranged=${!live && !isMobile()} owner=${owner} sort=${view.sort} dir=${view.dir} onSort=${c => { peerSortBy(view, c); view.page = 1; bump(); }}/>
    ${rows.length > pageSize ? html`<div class="pager">
      <label class="pager-size">${T("Rows per page")}
        <${Dropdown} className="selwrap" ariaLabel=${T("Rows per page")} value=${pageSize} options=${pageSizeOpts()}
          onChange=${v => { view.pageSize = v; view.page = 1; bump(); }}/></label>
      <span class="pager-info">${T("{from}–{to} of {total}", { from: (page - 1) * pageSize + 1, to: Math.min(page * pageSize, rows.length), total: rows.length })}</span>
      <button class="btn btn-ghost" disabled=${page <= 1} onClick=${e => { setPage(page - 1); pageScroll(e, -1); }}>${T("‹ Prev")}</button>
      <span class="pager-pg">${page} / ${totalPages}</span>
      <button class="btn btn-ghost" disabled=${page >= totalPages} onClick=${e => { setPage(page + 1); pageScroll(e, 1); }}>${T("Next ›")}</button>
    </div>` : null}
  </div>`;
}

// Quick node→node nav as a pinned SIDE RAIL — the exact Overview node rail (reused via NodesRailPanel), in nav
// mode: the current node highlighted, click navigates. Same markup/CSS as the dashboard's node selector.
// Once you scroll the dashbar out of view, the SAME node selector + range dock as a compact vertical rail pinned to the
// right edge, vertically centred and travelling with the scroll. It shrinks further when the pointer leaves it (a "peek")
// and grows back on hover; scrolling back to the top slides it away and the inline dashbar takes over again. Self-contained
// scroll state (rAF-throttled, no-op when the boolean doesn't flip) so it never taxes the poll path.
// The node rail panel — shared by the Overview rail (nav=false: toggle a node in/out of the dashboard) and the
// node/interface-detail rail (nav=true: jump to a node). Identical markup/CSS; only the per-row behaviour differs.
export function NodesRailPanel({ nav, active }) {
  const ns = Store.nodes || [];
  return html`<div class="railpanel railmenu railmenu-nodes">
    ${ns.map(n => {
      const down = Store.recon.nodeStatus[n.id] !== "live" && !n.work;   // being worked on: not a node that went silent
      const on = nav ? (n.id === active) : dashNodeOn(n.id);
      const cls = "railmenu-b node" + (on ? " on" : (nav ? "" : " off")) + (down ? " down" : "");
      const styl = "--c:" + Store.nodeColor(n.id);   // on the button so BOTH the dot glow and the selected name can use the node colour
      const inner = html`<span class="railmenu-ic"><span class="railnode-dot"></span></span><span class="railmenu-t">${n.name}</span>`;
      // The node NAME is interpolated, not concatenated: "Hide msk-1" and "Скрыть msk-1" put it in the
      // same place, but the two prefixes are not interchangeable words — a language may need a case ending.
      const notRep = down ? " · " + T("not reporting") : "";
      if (!nav)
        return html`<button key=${n.id} class=${cls} style=${styl} onClick=${() => dashToggleNode(n.id)} title=${(on ? T("Hide {v1}", { v1: n.name }) : T("Show {v1}", { v1: n.name })) + notRep}>${inner}</button>`;
      return on
        ? html`<span key=${n.id} class=${cls} style=${styl} title=${n.name + notRep}>${inner}</span>`
        : html`<a key=${n.id} class=${cls} style=${styl} href=${"#/node/" + encodeURIComponent(n.id)} title=${down ? T("Down — {v1}", { v1: n.name }) : T("Go to {v1}", { v1: n.name })}>${inner}</a>`;
    })}
  </div>`;
}

export function NodeRail({ active }) {
  if ((Store.nodes || []).length < 2 || isMobile()) return null;   // a phone has no room for a rail: the Nodes tab is the way (MOBILE-PLAN hook 4)
  // Render at <body> (Portal) so the fixed rail escapes the .screen "rise" transform — otherwise a fixed child of a
  // transformed ancestor is positioned relative to THAT ancestor and rides the 0.32s enter animation into place.
  return html`<${Portal}><div class="dashrail noderail"><div class="dashrail-stack">
    <${NodesRailPanel} nav=${true} active=${active}/>
  </div></div><//>`;
}
