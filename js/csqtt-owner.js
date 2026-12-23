/* csqtt-owner.js — what the owner of a csqtt server decides for its devices, from csqtt 2.6.1 (docs/OWNER-CONTROLS-PLAN.md §2, §5, §6):
 * how many connections and streams a device may hold, whether only apps that keep to that are taken, and whether a key stays on
 * the devices where it was turned on. Two places show it: the server's window (CsqttOwnerFields) and the device's (CsqttPeerCaps).
 *
 *   cfg.csqtt_devices / strict_apps / bind_devices   the server's record (absent = 3 / off / off)
 *   peer.csqtt_streams / csqtt_devices               a device's own (absent = no cap / its server's)
 *   row.store {strict_apps, bind_devices, words_since}   what the server runs, and since when it notes old apps
 *   row.passwords[pw].old    [no_word_at, no_id_at] this week: an app that doesn't keep to the limits / can't be bound
 *   row.passwords[pw].bound  [[device id, bound_at, last_at]] while binding is on
 *
 * Words about WHO is cut never name products (as csqtt-guard.js): «старые приложения».
 */
import { T, plural, srvText } from "./i18n.js";
import { ago, panelNowS } from "./util.js";
import { Store, api, bus } from "./store.js";
import { targetType } from "./model.js";
import { Ic, Sheet, Switch, ConfirmSheet, pushModal, closeModal, toast } from "./ui.js";
import { csqttRow, csqttAtLeast261, GuardLine, Tn, dayOf, WEEK } from "./csqtt-guard.js";
import { h, Fragment } from "preact";
import { useState } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

export const DEVICES_DEFAULT = 3;

/** Why this server can't take these settings now, "" when it can: its own build, then the node that hands them on. */
export function csqttOwnerWhy(node, iface) {
  const row = csqttRow(node, iface);
  if (!row) return T("The node has not reported this server yet — try again after its next sync.");
  if (!csqttAtLeast261(row.version)) return T("This server takes these settings from csqtt 2.6.1 on.");
  return (Store.stats[node] || {}).csqtt_owner ? "" : T("Update this node first: its swg-noded cannot hand a server these settings yet.");
}

const cfgOf = (node, iface) => ((((Store.nodes || []).find(n => n.id === node) || {}).csqtt_cfg || {})[iface]) || {};
const serverDevices = cfg => +cfg.csqtt_devices || DEVICES_DEFAULT;
// A typed count: "" = none, a whole number from `lo` to 100, or null when it is neither.
const count = (s, lo) => { const t = String(s == null ? "" : s).trim(); if (!t) return ""; const n = /^\d+$/.test(t) ? +t : NaN; return n >= lo && n <= 100 ? n : null; };

// ── the server's window ─────────────────────────────────────────────────────────────────────────────

/** The sheet's draft. Only what was changed here is held (useCsqttGuard's rule): an untouched field follows the record. */
export function useCsqttOwner(cfg) {
  const [held, setHeld] = useState({});               // {devices?, strict?, bind?}
  const was = { devices: String(serverDevices(cfg)), strict: !!cfg.strict_apps, bind: !!cfg.bind_devices };
  const now = { ...was, ...held };
  const n = count(now.devices, 1);
  const changed = { devices: (n || DEVICES_DEFAULT) !== +was.devices, strict: now.strict !== was.strict, bind: now.bind !== was.bind };
  return {
    was, now, set: k => v => setHeld(o => { const x = { ...o }; if (v === was[k]) delete x[k]; else x[k] = v; return x; }),
    err: n === null ? T("Connections at once: a whole number from 1 to 100, or empty") : "",
    dirty: n === null || changed.devices || changed.strict || changed.bind,
    offOnly: !changed.devices && n !== null && !(changed.strict && now.strict) && !(changed.bind && now.bind),   // what any build and node may be told
    body: { ...(changed.devices ? { csqtt_devices: n || null } : {}), ...(changed.strict ? { strict_apps: now.strict } : {}),
            ...(changed.bind ? { bind_devices: now.bind } : {}) },
  };
}

export const csqttOwnerSummary = o => [o.now.strict ? T("old apps refused") : "", o.now.bind ? T("binding on") : ""].filter(Boolean).join(", ")
  || T("connections: {v1}", { v1: String(o.now.devices).trim() || DEVICES_DEFAULT });

const copyOf = node => ((Store.nodes || []).find(n => n.failover_of === node) || {}).id;
/** This server's rows: its own, and its failover copy's — a switch goes on at both, and each notes its own old apps. */
const rowsOf = (node, iface) => [node, copyOf(node)].filter(Boolean).map(n => csqttRow(n, iface));
/** Since when all of them count: the latest, 0 while one doesn't. */
const sinceOf = rows => (s => (s.every(Boolean) ? Math.max(...s) : 0))(rows.map(r => +(((r || {}).store || {}).words_since) || 0));

/** Who a switch cuts: this server's devices seen this week with an app that lacks what it asks for (`i`: 0 the word, 1 the id). */
function oldApps(rows, i) {
  const byPw = new Map((Store.recon.peers || []).filter(p => p.csqtt_password).map(p => [p.csqtt_password, p])), at = new Map();
  for (const row of rows) for (const [pw, e] of Object.entries((row && row.passwords) || {}))
    if (e && Array.isArray(e.old) && e.old[i]) at.set(pw, Math.max(at.get(pw) || 0, e.old[i]));
  return [...at].map(([pw, t]) => {
    const p = byPw.get(pw);
    return { title: p ? (p.title || p.name || T("(device)")) : T("(device)"), user: p ? (p.name || "") : "", at: t };
  }).sort((a, b) => b.at - a.at || String(a.title).localeCompare(String(b.title)));
}
const Rows = ({ devs, scroll }) => html`<div class=${"guard-list" + (scroll ? " scroll" : "")}>${devs.map(d => html`
  <div class="guard-row"><${Ic} i="device"/><span class="guard-row-t"><b>${d.title}</b>${d.user && d.user !== d.title ? html`<span class="faint"> ${d.user}</span>` : null}</span><span class="guard-when">${ago(d.at)}</span></div>`)}</div>`;

function OldAppsSheet({ node, iface, i }) {
  const devs = oldApps(rowsOf(node, iface), i);
  return html`<${Sheet} title=${i ? T("Apps that can't be bound") : T("Old apps")} width=${520} onBack=${closeModal}
    foot=${html`<span class="grow"></span><button class="btn btn-primary" onClick=${closeModal}>${T("Close")}</button>`}>
    <div class="guard-sub">${T("Devices in the last 7 days")}</div>
    ${devs.length ? html`<${Rows} devs=${devs}/>` : html`<div class="guard-list"><div class="guard-row faint">${T("None")}</div></div>`}
  <//>`;
}

export function CsqttOwnerFields({ node, iface, o }) {
  const why = csqttOwnerWhy(node, iface), row = csqttRow(node, iface), rows = rowsOf(node, iface);
  if (why) return html`<div class="field" style="margin:0"><div class="hint" style="margin:0">${why}</div></div>
    ${[["strict", T("Only new apps")], ["bind", T("Bind to device")]].filter(([k]) => o.was[k]).map(([k, title]) => html`<div class="field guard-sw" key=${k} style="margin-top:12px">
      <label class="toggle-row"><${Switch} on=${o.now[k]} onChange=${o.set(k)}/><span>${title}</span></label>
      <div class="hint">${T("Set, but not in force on this server now.")}</div></div>`)}`;
  const since = sinceOf(rows);
  const sw = (title, hint, k, i, off, on) => {
    const n = oldApps(rows, i).length, runs = ((row.store || {})[k === "strict" ? "strict_apps" : "bind_devices"]) === true;
    const l = n ? { t: runs ? on(n) : off(n), warn: true } : since ? { t: T("No old apps"), ok: true } : null;   // not counted yet: no line
    return html`<div class="field guard-sw">
      <label class="toggle-row"><${Switch} on=${o.now[k]} onChange=${o.set(k)}/><span>${title}</span></label>
      <div class="hint">${hint}</div>
      ${l ? html`<${GuardLine} l=${l} onWho=${() => pushModal(html`<${OldAppsSheet} node=${node} iface=${iface} i=${i}/>`)}/>` : null}</div>`;
  };
  return html`<${Fragment}>
    <div class="field"><label>${T("Connections at once")}</label>
      <input class=${o.err ? "bad" : ""} inputmode="numeric" maxlength="3" value=${o.now.devices} placeholder=${DEVICES_DEFAULT} onInput=${e => o.set("devices")(e.target.value)}/>
      <div class=${"hint" + (o.err ? " err" : "")}>${o.err || T("For every device without a number of its own: how many phones or computers may use its link at the same time. From 1 to 100; before csqtt 2.6.1 it was always 1.")}</div></div>
    ${sw(T("Only new apps"), T("The server takes only apps that keep to the limits, the required rules and the client settings. Old apps won't connect."), "strict", 0,
      n => Tn("{v1} connected with an old app this week", n), n => Tn("{v1} tried to connect with an old app this week", n))}
    ${sw(T("Bind to device"), T("A link works only on the devices that turned it on first, as many as it may have connections at once. To move to another one, unbind the old one in the device's window."), "bind", 1,
      n => Tn("{v1} connected this week with an app that can't be bound", n), n => Tn("{v1} tried to connect this week with an app that can't be bound", n))}
    ${since && panelNowS() - since < WEEK ? html`<div class="hint guard-since">${T("Counting since {v1} — under 7 days.", { v1: dayOf(since) })}</div>` : null}
  <//>`;
}

/** What a pick of an older build in «Version & rollback» puts out of force on these servers, "" for nothing. */
export function csqttOwnerRollbackNote(node, ifaces, ver) {
  if (!ver || csqttAtLeast261(ver)) return "";
  const on = (ifaces || []).filter(i => { const c = cfgOf(node, i); return c.strict_apps || c.bind_devices; });
  return on.length ? T("csqtt {v1} has no «Only new apps» and no «Bind to device». On {v2} old apps will connect again and links will work on any device, until 2.6.1 or newer runs there.", { v1: ver, v2: on.join(", ") }) : "";
}

/** Turning a switch on asks first when it cuts somebody seen this week, or when the server has noted apps for under 7 days (its list
 *  can't be whole yet). `go` once each is answered. */
export function askCsqttOwner(node, iface, o, go) {
  const rows = rowsOf(node, iface), since = sinceOf(rows);
  const fresh = !since || panelNowS() - since < WEEK;
  const asks = [["strict", 0], ["bind", 1]].filter(([k, i]) => o.now[k] && !o.was[k] && (fresh || oldApps(rows, i).length));
  if (o.was.bind && !o.now.bind) asks.push(["unbind"]);        // off forgets every binding: the last question
  const step = at => {
    if (at >= asks.length) return go();
    const [k, i] = asks[at], next = () => { closeModal(); return step(at + 1); };
    if (k === "unbind") return pushModal(html`<${ConfirmSheet} warn=${true} title=${T("Turn off binding?")} confirmLabel=${T("Turn off and save")}
      body=${T("The server forgets every binding: the links work on any device. Turned on again, the places go to those who connect first.")} onConfirm=${next}/>`);
    const devs = oldApps(rows, i);
    const partial = since ? T("Counting started only on {v1}: devices that haven't connected since are not on the list.", { v1: dayOf(since) })
      : T("The server hasn't counted devices yet, so none are on the list.");
    const who = !devs.length ? "" : k === "bind" ? Tn("{v1} connected in the last 7 days with an app that can't be bound: they won't connect until it is updated.", devs.length)
      : Tn("{v1} connected in the last 7 days with an old app: they won't connect until it is updated.", devs.length);
    pushModal(html`<${ConfirmSheet} warn=${true}
      title=${k === "bind" ? T("Turn on binding?") : T("Take only new apps?")}
      confirmLabel=${T("Turn on and save")}
      body=${[who, fresh ? partial : ""].filter(Boolean).join(" ")}
      note=${html`${devs.length ? html`<${Rows} devs=${devs} scroll=${true}/>` : null}
        <div class="hint guard-after">${k === "bind" ? T("Each link is bound to the devices that connect first, as many as it may have at once.")
          : T("Devices connected with an old app right now lose access at once, though the app may show «connected» for a few more minutes.")}</div>`}
      onConfirm=${next}/>`);
  };
  step(0);
}

// ── the device's window ─────────────────────────────────────────────────────────────────────────────

/** The device's own two caps as its sheet edits them: only a typed field is held, the other follows the record. `body`: what a save sends, null while a field can't be read. */
export function useCsqttCaps(peer) {
  const was = { streams: String(peer.csqtt_streams || ""), devices: String(peer.csqtt_devices || "") };
  const [held, setHeld] = useState({}), v = { ...was, ...held };
  const s = count(v.streams, 3), d = count(v.devices, 1);
  const cs = s === null || String(s) !== was.streams, cd = d === null || String(d) !== was.devices;
  return { v, set: k => e => { const x = e.target.value; setHeld(o => ({ ...o, [k]: x })); }, changed: cs || cd,
           errS: s === null ? T("Streams: a whole number from 3 to 100, or empty") : "",
           errD: d === null ? T("Connections at once: a whole number from 1 to 100, or empty") : "",
           body: s === null || d === null ? null : { ...(cs ? { csqtt_streams: s || null } : {}), ...(cd ? { csqtt_devices: d || null } : {}) } };
}

const csqttTargets = peer => (peer.targets || []).filter(t => targetType(t) === "csqtt" && [cfgOf(t.node, t.iface).line, (csqttRow(t.node, t.iface) || {}).line].includes("2.5"));   // asked for, or still running

export function CsqttPeerCaps({ peer, caps }) {
  const on = csqttTargets(peer);
  if (!on.length) return null;
  const can = on.filter(t => !csqttOwnerWhy(t.node, t.iface));
  if (!can.length) return html`<div class="field"><label>${T("Streams and connections")}</label><div class="hint" style="margin:0">${csqttOwnerWhy(on[0].node, on[0].iface)}</div></div>`;
  const nums = [...new Set(can.map(t => serverDevices(cfgOf(t.node, t.iface))))];
  return html`<${Fragment}>
    <div class="row2 capsrow">
      <div class="field"><label>${T("Streams, at most")}</label>
        <input data-tracked class=${caps.errS ? "bad" : ""} inputmode="numeric" maxlength="3" value=${caps.v.streams} placeholder=${T("streams|no limit")} onInput=${caps.set("streams")}/>
        <div class=${"hint" + (caps.errS ? " err" : "")}>${caps.errS || T("For each connection, from 3 to 100. The phone may take fewer.")}</div></div>
      <div class="field"><label>${T("Connections at once")}</label>
        <input data-tracked class=${caps.errD ? "bad" : ""} inputmode="numeric" maxlength="3" value=${caps.v.devices} placeholder=${nums.length === 1 ? nums[0] : ""} onInput=${caps.set("devices")}/>
        <div class=${"hint" + (caps.errD ? " err" : "")}>${caps.errD || (nums.length === 1 ? T("Empty: as on the server, {v1}.", { v1: nums[0] }) : T("Empty: as on each of its servers."))}</div></div>
    </div>
    ${can.map(t => html`<${BoundDevices} key=${t.node + "|" + t.iface} peer=${peer} t=${t} many=${can.length > 1}/>`)}
  <//>`;
}

// The devices one server keeps for this link, with «Unbind». Only while that server binds. A failover copy keeps its own.
function BoundDevices({ peer, t, many }) {
  const copy = copyOf(t.node);
  return [t.node, copy].filter(Boolean).map(node => {
    const row = csqttRow(node, t.iface);
    if (!row || !(row.store || {}).bind_devices) return null;
    const bound = (((row.passwords || {})[peer.csqtt_password] || {}).bound) || [];
    if (node !== t.node && !bound.length) return null;
    const places = +peer.csqtt_devices || serverDevices(cfgOf(t.node, t.iface));
    const asked = (((Store.nodes || []).find(n => n.id === node) || {}).csqtt_unbinds || {})[t.iface] || [];
    return html`<div class="field" key=${node}><label>${T("Bound devices: {v1} of {v2}", { v1: bound.length, v2: places })}${many || copy ? html` <span class="faint" style="text-transform:none;letter-spacing:0">${Store.nodeName(node)} ${t.iface}</span>` : null}</label>
      <div class="guard-list">${bound.length ? bound.map(([id, at, last]) => html`<div class="guard-row bound-row" key=${id}><${Ic} i="device"/>
          <span class="guard-row-t"><b>${T("Device {v1}", { v1: id.slice(0, 8) })}</b>
            <span class="guard-row-s">${T("bound {v1}, last turned on {v2}", { v1: dayOf(at), v2: ago(last) })}</span></span>
          ${asked.includes(id + "@" + at) ? html`<span class="guard-when">${T("Unbinding…")}</span>`
            : html`<button type="button" class="btn btn-ghost btn-mini" onClick=${() => askUnbind(peer, node, t.iface, id, at)}>${T("Unbind")}</button>`}</div>`)
        : html`<div class="guard-row faint">${T("None yet: the first device to connect takes a place.")}</div>`}</div>
      ${bound.length ? html`<div class="hint">${T("When every place is taken, a new device connects only after you unbind one of these, or more if the number was lowered. The time is when a device last turned the VPN on: it may still be on. An app installed again counts as a new device.")}</div>` : null}</div>`;
  });
}

function askUnbind(peer, node, iface, id, at) {
  pushModal(html`<${ConfirmSheet} warn=${true} title=${T("Unbind device {v1}?", { v1: id.slice(0, 8) })} confirmLabel=${T("Unbind")}
    body=${T("It loses access at once, though its app may show «connected» for a few more minutes, and it can't connect for 10 minutes. Connect the new phone within that time, or switch the VPN off on the old one: otherwise the old one can take the place back.")}
    onConfirm=${async () => {
      let r = null;
      try { r = await api.csqttPeerUnbind({ peer_id: peer.id, node, iface, device: id, bound_at: at }); } catch (_) { r = null; }
      if (!r || !r.ok) toast(srvText(r) || T("Couldn't send it"), "err");
      else toast(T("The server unbinds it with the node's next sync."), "ok");
      Store.poll().catch(() => {}); bus.emit();
    }}/>`);
}
