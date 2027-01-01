/* csqtt-owner.js — what the owner of a csqtt server decides for its devices, from csqtt 2.6.1 (docs/OWNER-CONTROLS-PLAN.md §2, §4–§6):
 * how many connections and streams a device may hold, whether only apps that keep to that are taken, whether a key stays on
 * the devices where it was turned on, and which settings of the app the owner fixes. Two places show it: the server's window
 * (CsqttOwnerFields; CsqttFreeBox, CsqttStreamsField, CsqttLanField beside what each is about), the device's (CsqttPeerCaps) and a group's (CsqttGroupCaps). «Required rule» is App routing's own field (turn.js).
 *
 *   cfg.csqtt_devices / strict_apps / bind_devices   the server's record (absent = 3 / off / off)
 *   cfg.client_set {calls, prov, streams, dns, lan}  the settings the owner fixed; a key only when set (absent = the user chooses)
 *   peer|group.csqtt_streams / csqtt_devices / csqtt_bind   a device's own, else its person's groups' (groupCaps), else the server's;
 *                                                    csqtt_bind "on" | "off", kept by a csqtt above 2.6.1 (canBind)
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
import { namedFew } from "./views.js";
import { Ic, Sheet, Switch, Dropdown, ConfirmSheet, pushModal, closeModal, toast } from "./ui.js";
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
  if ((row.line || "2.1") !== "2.5" || !csqttAtLeast261(row.version)) return T("This server takes these settings from csqtt 2.6.1 on.");
  return (Store.stats[node] || {}).csqtt_owner ? "" : T("Update this node first: its swg-noded cannot hand a server these settings yet.");
}

const cfgOf = (node, iface) => ((((Store.nodes || []).find(n => n.id === node) || {}).csqtt_cfg || {})[iface]) || {};
const serverDevices = cfg => +cfg.csqtt_devices || DEVICES_DEFAULT;
// A typed count: "" = none, a whole number from `lo` to 100, or null when it is neither.
const count = (s, lo) => { const t = String(s == null ? "" : s).trim(); if (!t) return ""; const n = /^\d+$/.test(t) ? +t : NaN; return n >= lo && n <= 100 ? n : null; };

// ── a device's own, its groups', the server's ───────────────────────────────────────────────────────

const OWN = ["csqtt_streams", "csqtt_devices", "csqtt_bind"];
/** What a person's groups give their devices: {field: {v, name}}. Of several the strictest — the lowest number, binding on; equal → the
 *  group whose id sorts first. ⚠️ TWIN: swg-panel-server csqtt_group_caps (tests/csqtt_group_caps_selftest.py compares them). */
export function groupCaps(groups) {
  const out = {};
  for (const g of (groups || []).slice().sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))) for (const k of OWN) {
    const v = g[k], w = out[k];
    if (v && (!w || (k === "csqtt_bind" ? v === "on" && w.v === "off" : v < w.v))) out[k] = { v, name: g.name };
  }
  return out;
}
const capsOf = uid => groupCaps(uid ? Store.groupsByUser(uid) : []);
/** A device's word on binding, its own or its groups': "on", "off", "" = the server's switch decides. */
const wordOf = (peer, caps) => peer.csqtt_bind || ((caps || capsOf(peer.user_id)).csqtt_bind || {}).v || "";
/** Does this server keep each link's own word on binding? 2.6.1 has its one switch; the node must hand the word on too. */
const ownBuild = ver => csqttAtLeast261(ver) && !/^2\.6\.1(?!\d)/.test(String(ver));
const canBind = (node, iface) => { const row = csqttRow(node, iface);
  return !!row && (row.line || "2.1") === "2.5" && ownBuild(row.version) && (Store.stats[node] || {}).csqtt_owner >= 2; };
/** The word this server goes by for this device, "" for its own switch. */
export const bindWord = (peer, node, iface) => (canBind(node, iface) ? wordOf(peer) : "");
const bindsHere = (node, iface, word) => (word && canBind(node, iface) ? word === "on" : ((csqttRow(node, iface) || {}).store || {}).bind_devices === true);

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
    next: { csqtt_devices: n && n !== DEVICES_DEFAULT ? n : 0, strict_apps: now.strict, bind_devices: now.bind },   // the record as a save leaves it
  };
}

const copyOf = node => ((Store.nodes || []).find(n => n.failover_of === node) || {}).id;
/** This server's rows: its own, and its failover copy's — a switch goes on at both, and each notes its own old apps. */
const rowsOf = (node, iface) => [node, copyOf(node)].filter(Boolean).map(n => csqttRow(n, iface));
/** Since when all of them count: the latest, 0 while one doesn't. */
const sinceOf = rows => (s => (s.every(Boolean) ? Math.max(...s) : 0))(rows.map(r => +(((r || {}).store || {}).words_since) || 0));

/** Who a switch cuts: this server's devices seen this week with an app that lacks what it asks for (`i`: 0 the word, 1 the id). Not
 *  those whose own word on binding, or their group's, holds instead of the switch. */
function oldApps(rows, i, skip) {
  const byPw = new Map((Store.recon.peers || []).filter(p => p.csqtt_password).map(p => [p.csqtt_password, p])), at = new Map();
  for (const row of rows) for (const [pw, e] of Object.entries((row && row.passwords) || {}))
    if (!(skip && skip(byPw.get(pw))) && e && Array.isArray(e.old) && e.old[i]) at.set(pw, Math.max(at.get(pw) || 0, e.old[i]));
  return [...at].map(([pw, t]) => {
    const p = byPw.get(pw);
    return { title: p ? (p.title || p.name || T("(device)")) : T("(device)"), user: p ? (p.name || "") : "", at: t };
  }).sort((a, b) => b.at - a.at || String(a.title).localeCompare(String(b.title)));
}
const ownWord = (node, iface) => { const can = canBind(node, iface), on = bindsHere(node, iface, "");
  return p => !!p && can && (on ? wordOf(p) === "off" : !!wordOf(p)); };
const Rows = ({ devs, scroll }) => html`<div class=${"guard-list" + (scroll ? " scroll" : "")}>${devs.map(d => html`
  <div class="guard-row"><${Ic} i="device"/><span class="guard-row-t"><b>${d.title}</b>${d.user && d.user !== d.title ? html`<span class="faint"> ${d.user}</span>` : null}</span><span class="guard-when">${ago(d.at)}</span></div>`)}</div>`;

function OldAppsSheet({ node, iface, i }) {
  const devs = oldApps(rowsOf(node, iface), i, i ? ownWord(node, iface) : null);
  return html`<${Sheet} title=${i ? T("Apps that can't be bound") : T("Old apps")} width=${520} onBack=${closeModal}
    foot=${html`<span class="grow"></span><button class="btn btn-primary" onClick=${closeModal}>${T("Close")}</button>`}>
    <div class="guard-sub">${T("Devices in the last 7 days")}</div>
    ${devs.length ? html`<${Rows} devs=${devs}/>` : html`<div class="guard-list"><div class="guard-row faint">${T("None")}</div></div>`}
  <//>`;
}

/** Who here has a word of their own on binding: «This is the default. With their own setting here: 1 group, 2 devices.», "" for nobody. */
function ownBinds(node, iface) {
  if (!canBind(node, iface)) return "";
  const here = (Store.recon.peers || []).filter(p => (p.targets || []).some(t => t && t.node === node && t.iface === iface)), users = new Set(here.map(p => p.user_id).filter(Boolean));
  const d = here.filter(p => p.csqtt_bind).length, g = Store.groups().filter(x => x.csqtt_bind && x.users.some(u => users.has(u))).length;
  return !d && !g ? "" : T("This is the default. With their own setting here: {v1}.", { v1: [g ? plural(g, "group") : "", d ? plural(d, "device") : ""].filter(Boolean).join(", ") });
}
export function CsqttOwnerFields({ node, iface, o }) {
  const why = csqttOwnerWhy(node, iface), row = csqttRow(node, iface), rows = rowsOf(node, iface);
  if (why) return html`<div class="field" style="margin:0"><div class="hint" style="margin:0">${why}</div></div>
    ${[["strict", T("Only new apps")], ["bind", T("Bind to device")]].filter(([k]) => o.was[k]).map(([k, title]) => html`<div class="field guard-sw" key=${k} style="margin-top:12px">
      <label class="toggle-row"><${Switch} on=${o.now[k]} onChange=${o.set(k)}/><span>${title}</span></label>
      <div class="hint">${T("Set, but not in force on this server now.")}</div></div>`)}`;
  const since = sinceOf(rows), own = ownBinds(node, iface);
  const sw = (title, hint, k, i, off, on) => {
    const n = oldApps(rows, i, i ? ownWord(node, iface) : null).length, runs = ((row.store || {})[k === "strict" ? "strict_apps" : "bind_devices"]) === true;
    const l = n ? { t: runs ? on(n) : off(n), warn: true } : since ? { t: T("No old apps"), ok: true } : null;   // not counted yet: no line
    return html`<div class="field guard-sw">
      <label class="toggle-row"><${Switch} on=${o.now[k]} onChange=${o.set(k)}/><span>${title}</span></label>
      <div class="hint">${hint}</div>${i && own ? html`<div class="hint">${own}</div>` : null}
      ${l ? html`<${GuardLine} l=${l} onWho=${() => pushModal(html`<${OldAppsSheet} node=${node} iface=${iface} i=${i}/>`)}/>` : null}</div>`;
  };
  return html`<${Fragment}>
    ${sw(T("Only new apps"), T("The server takes only apps that keep to the limits, the required rules and what you fix in people's apps. Old apps won't connect."), "strict", 0,
      n => Tn("{v1} connected with an old app this week", n), n => Tn("{v1} tried to connect with an old app this week", n))}
    ${sw(T("Bind to device"), T("A link works only on the devices that turned it on first, as many as it may have connections at once. To move to another one, unbind the old one in the device's window."), "bind", 1,
      n => Tn("{v1} connected this week with an app that can't be bound", n), n => Tn("{v1} tried to connect this week with an app that can't be bound", n))}
    <div class="field"><label>${T("Connections at once")}</label>
      <input class=${o.err ? "bad" : ""} inputmode="numeric" maxlength="3" value=${o.now.devices} placeholder=${DEVICES_DEFAULT} onInput=${e => o.set("devices")(e.target.value)}/>
      <div class=${"hint" + (o.err ? " err" : "")}>${o.err || T("For every device without a number of its own or its group's: how many phones or computers may use its link at the same time. From 1 to 100; before csqtt 2.6.1 it was always 1.")}</div></div>
    ${since && panelNowS() - since < WEEK ? html`<div class="hint guard-since">${T("Counting since {v1} — under 7 days.", { v1: dayOf(since) })}</div>` : null}
  <//>`;
}

// ── what the owner fixes in every user's app (`client_set`) ─────────────────────────────────────────

const setOf = cfg => cfg.client_set || {};
/** The draft, by useCsqttOwner's rule: only what was changed here is held. "" = the user chooses. */
export function useCsqttClientSet(cfg) {
  const [held, setHeld] = useState({});               // {calls?, prov?, dns?: "" | "srv", streams?: "" | "0" | "n", count?, lan?: "" | "1" | "0"}
  const rec = setOf(cfg), srv = k => (rec[k] ? "srv" : "");
  const was = { calls: srv("calls"), prov: srv("prov"), dns: srv("dns"), streams: "streams" in rec ? (rec.streams ? "n" : "0") : "",
                count: rec.streams ? String(rec.streams) : "", lan: "lan" in rec ? (rec.lan ? "1" : "0") : "" };
  const now = { ...was, ...held }, n = count(now.count, 3), bad = now.streams === "n" && !n;
  const val = { calls: now.calls ? true : null, prov: now.prov ? true : null, streams: now.streams === "" || bad ? null : now.streams === "0" ? 0 : n,
                dns: now.dns ? true : null, lan: now.lan === "" ? null : now.lan === "1" };
  const changed = Object.keys(val).filter(k => val[k] !== (k in rec ? rec[k] : null));
  const next = Object.fromEntries(Object.entries(val).filter(([, v]) => v !== null));
  return {
    was, now, set: k => v => setHeld(o => { const x = { ...o }; if (v === was[k]) delete x[k]; else x[k] = v; return x; }),
    err: bad ? T("Streams: a whole number from 3 to 100") : "", dirty: bad || changed.length > 0,
    offOnly: !bad && changed.every(k => val[k] === null),       // what any build and node may be told
    body: changed.length && !bad ? { client_set: Object.fromEntries(changed.map(k => [k, val[k]])) } : {},
    edited: bad ? [...changed, "streams"] : changed, next,
  };
}
// Each stands beside the server's own setting it is about, in the server's window. `why` (csqttOwnerWhy): this server can't take them
// now — nothing to set, and what is set already stays shown, to be taken off.
const NotInForce = () => html`<div class="hint">${T("Set, but not in force on this server now.")}</div>`;
/** Under «calls», «prov», «dns»: may the user choose their own? Off = everyone's app does as the server is set. */
export function CsqttFreeBox({ s, k, why }) {
  if (why && !s.was[k]) return null;
  return html`<label class="gs-box"><input type="checkbox" checked=${!s.now[k]} onChange=${e => s.set(k)(e.target.checked ? "" : "srv")}/><span>${T("People can change this in their app")}</span></label>${
    why ? html`<${NotInForce}/>` : null}`;
}
const pick = (s, k, why, title, opts, more) => html`<div class="field"><label>${title}</label>
  ${why && !s.was[k] ? html`<div class="hint" style="margin:0">${why}</div>` : html`<${Dropdown} value=${s.now[k]} onChange=${s.set(k)} ariaLabel=${title}
    options=${[{ value: "", label: T("People choose") }, ...opts]}/>${more || null}${why ? html`<${NotInForce}/>` : null}`}</div>`;
export const CsqttStreamsField = ({ s, why }) => pick(s, "streams", why, T("Streams"), [{ value: "0", label: T("Dynamic") }, { value: "n", label: T("A set number") }], s.now.streams === "n" ? html`
  <input class=${s.err && s.now.count ? "bad" : ""} style="margin-top:8px" inputmode="numeric" maxlength="3" value=${s.now.count} placeholder="3–100" aria-label=${T("Number of streams")} onInput=${e => s.set("count")(e.target.value)}/>
  <div class=${"hint" + (s.err && s.now.count ? " err" : "")}>${(s.now.count && s.err) || T("In total for one connection. With calls «By links» it is divided among the links, at most 10 each.")}</div>` : null);
export const CsqttLanField = ({ s, why }) => pick(s, "lan", why, T("Local network directly"), [{ value: "1", label: T("client settings|On") }, { value: "0", label: T("client settings|Off") }]);
/** Once under a group's fields, while something there is fixed. */
export const CsqttFixedNote = ({ s, keys, why, strict }) => (why || !keys.some(k => s.now[k]) ? null : html`<div class="hint gs-note">${keys.includes("streams") ? T("Where the box is off, or a number of streams is set, the app shows the setting and people can't change it. From the next connection.")
  : T("Where the box is off, or the local network is set, the app shows the setting and people can't change it. From the next connection.")}${
  strict ? null : " " + T("Old apps don't keep to this. To have the server refuse them, turn on «Only new apps».")}</div>`);

// ── what another version puts out of force ─────────────────────────────────────────────────────────

/** What the owner has set on a server that only csqtt 2.6.1 or newer keeps to, by its names on screen: «A», «B»; "" for nothing. */
export function csqttOwnerNames(node, iface, cfg) {
  const own = (Store.recon.peers || []).filter(p => (p.targets || []).some(t => t && t.node === node && t.iface === iface)), forced = r => !!(r && r.forced);
  const has = k => own.some(p => p[k] || capsOf(p.user_id)[k]);
  return [cfg.strict_apps && T("Only new apps"), (cfg.bind_devices || (canBind(node, iface) && own.some(p => wordOf(p) === "on"))) && T("Bind to device"),
    (cfg.csqtt_devices || has("csqtt_devices")) && T("Connections at once"), has("csqtt_streams") && T("Streams, at most"),
    (forced(cfg.app_routing) || (cfg.app_routing_except || []).some(e => forced(e.app_routing))) && T("Required rule"),
    Object.keys(setOf(cfg)).length && T("Fixed in people's apps")].filter(Boolean).map(x => "«" + x + "»").join(", ");
}
const stopsNote = (name, what, where) => T("{v1} has no {v2}: on {v3} this stops applying until csqtt 2.6.1 or newer runs there.", { v1: name, v2: what, v3: where });
/** What a pick of an older build in «Version & rollback» puts out of force on these servers, "" for nothing. */
export function csqttOwnerRollbackNote(node, ifaces, ver) {
  if (!ver || ownBuild(ver)) return "";
  if (csqttAtLeast261(ver)) return (ifaces || []).filter(i => ownBinds(node, i)).map(i => T("csqtt {v1} binds by the server's switch alone: on {v2} what devices and groups have set for themselves stops applying until a newer one runs there.", { v1: ver, v2: i })).join(" ");
  return (ifaces || []).map(i => [i, csqttOwnerNames(node, i, cfgOf(node, i))]).filter(([, w]) => w).map(([i, w]) => stopsNote("csqtt " + ver, w, i)).join(" ");
}
/** The same for a switch between csqtt 2.6 and MRTT or 2.1 — and on the way back, that it applies again. `cfg`: the record as the save
 *  leaves it; `name`: the version it moves to, on screen. */
export function csqttOwnerSwitchNote(node, iface, cfg, from, to, name) {
  const row = csqttRow(node, iface) || {};
  if ((from === "2.5") === (to === "2.5") || (from === "2.5" && row.version && !csqttAtLeast261(row.version))) return "";
  const what = csqttOwnerNames(node, iface, to === "2.1" ? { ...cfg, app_routing: null, app_routing_except: null } : cfg);   // 2.1: the rule itself goes, said apart
  return !what ? "" : to === "2.5" ? T("From csqtt 2.6.1 on, this applies on {v1} again: {v2}.", { v1: iface, v2: what }) : stopsNote(name, what, iface);
}

/** Turning a switch on asks first when it cuts somebody seen this week, or when the server has noted apps for under 7 days (its list
 *  can't be whole yet). `go` once each is answered. */
export function askCsqttOwner(node, iface, o, go) {
  const rows = rowsOf(node, iface), since = sinceOf(rows);
  const fresh = !since || panelNowS() - since < WEEK;
  const asks = [["strict", 0], ["bind", 1]].filter(([k, i]) => o.now[k] && !o.was[k] && (fresh || oldApps(rows, i, i ? ownWord(node, iface) : null).length));
  if (o.was.bind && !o.now.bind) asks.push(["unbind"]);        // off forgets every binding: the last question
  const step = at => {
    if (at >= asks.length) return go();
    const [k, i] = asks[at], next = () => { closeModal(); return step(at + 1); };
    if (k === "unbind") return pushModal(html`<${ConfirmSheet} warn=${true} title=${T("Turn off binding?")} confirmLabel=${T("Turn off and save")}
      body=${ownBinds(node, iface) ? T("The server forgets every binding of the devices that follow this setting: their links work on any device. Turned on again, the places go to those who connect first.")
        : T("The server forgets every binding: the links work on any device. Turned on again, the places go to those who connect first.")} onConfirm=${next}/>`);
    const devs = oldApps(rows, i, i ? ownWord(node, iface) : null);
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

// ── a change of binding asks first ─────────────────────────────────────────────────────────────────

/** What saving a group (`next`: {users, csqtt_…}, null = deleted) does to its people's devices, as askBindShift takes it. `uids`: whose. */
export function groupShift(gid, next, uids) {
  return uids.flatMap(uid => { const gs = Store.groupsByUser(uid), after = gs.filter(g => g.id !== gid);
    if (next && next.users.includes(uid)) after.push({ ...next, id: gid });
    const was = groupCaps(gs), now = groupCaps(after);
    return wordOf({}, was) === wordOf({}, now) ? [] : Store.peersByUser(uid).map(p => ({ peer: p, was: wordOf(p, was), now: wordOf(p, now) })); });
}
/** Where a change of word turns binding on for a device seen this week with an app that can't be bound, or ends it where devices are
 *  bound: one question each, then `go`. `moves`: [{peer, was, now}] (words); `label`: the button, where the save is not a save. */
export function askBindShift(moves, go, label) {
  const cut = new Map(), ends = new Set(), old = new Map();
  for (const { peer, was, now } of moves) for (const t of was === now ? [] : peer.targets || []) for (const n of [t.node, copyOf(t.node)]) {
    const e = n && (((csqttRow(n, t.iface) || {}).passwords || {})[peer.csqtt_password]), b = bindsHere(n, t.iface, was), a = bindsHere(n, t.iface, now);
    if (!e || a === b) continue;
    if (b && (e.bound || []).length) ends.add(peer.id);
    if (a && Array.isArray(e.old) && e.old[1]) cut.set(peer.id, Math.max(cut.get(peer.id) || 0, e.old[1])), old.set(peer.id, peer);
  }
  const asks = [];
  if (cut.size) asks.push({ title: T("Turn on binding?"), confirmLabel: label || T("Turn on and save"),
    body: Tn("{v1} connected in the last 7 days with an app that can't be bound: they won't connect until it is updated.", cut.size),
    note: html`<${Rows} scroll=${true} devs=${[...cut].map(([id, at]) => { const p = old.get(id); return { title: p.title || p.name || T("(device)"), user: p.name || "", at }; }).sort((a, b) => b.at - a.at)}/>
      <div class="hint guard-after">${T("Each link is bound to the devices that connect first, as many as it may have at once.")}</div>` });
  if (ends.size) asks.push({ title: T("Turn off binding?"), confirmLabel: label || T("Turn off and save"),
    body: Tn("{v1} will no longer be bound: the links work on any phone or computer. Turned on again, the places go to those who connect first.", ends.size) });
  const step = () => { const a = asks.shift(); if (!a) return go();
    pushModal(html`<${ConfirmSheet} warn=${true} ...${a} onConfirm=${() => { closeModal(); return step(); }}/>`); };
  return step();
}

// ── the device's window and its group's ─────────────────────────────────────────────────────────────

/** A device's or a group's own three values as its sheet edits them: only what was changed is held, the rest follows the record.
 *  `body`: what a save sends, null while a field can't be read. */
export function useCsqttCaps(rec) {
  const was = { streams: String(rec.csqtt_streams || ""), devices: String(rec.csqtt_devices || ""), bind: rec.csqtt_bind || "" };
  const [held, setHeld] = useState({}), v = { ...was, ...held };
  const s = count(v.streams, 3), d = count(v.devices, 1);
  const cs = s === null || String(s) !== was.streams, cd = d === null || String(d) !== was.devices, cb = v.bind !== was.bind;
  return { v, set: k => e => { const x = e.target.value; setHeld(o => ({ ...o, [k]: x })); }, setBind: x => setHeld(o => ({ ...o, bind: x })), changed: cs || cd || cb,
           errS: s === null ? T("Streams: a whole number from 3 to 100, or empty") : "",
           errD: d === null ? T("Connections at once: a whole number from 1 to 100, or empty") : "",
           body: s === null || d === null ? null : { ...(cs ? { csqtt_streams: s || null } : {}), ...(cd ? { csqtt_devices: d || null } : {}), ...(cb ? { csqtt_bind: v.bind || null } : {}) },
           next: { csqtt_streams: s || 0, csqtt_devices: d || 0, csqtt_bind: v.bind } };
}

const csqttTargets = peer => (peer.targets || []).filter(t => targetType(t) === "csqtt" && [cfgOf(t.node, t.iface).line, (csqttRow(t.node, t.iface) || {}).line].includes("2.5"));   // asked for, or still running
const at = t => Store.nodeName(t.node) + " " + t.iface;
const one = xs => { const u = [...new Set(xs)]; return u.length === 1 ? u[0] : null; };   // what all of them say, else null

function CapFields({ caps, streamsPh, streamsHint, devicesPh, devicesHint }) {
  return html`<div class="row2 capsrow">
    <div class="field"><label>${T("Streams, at most")}</label>
      <input data-tracked class=${caps.errS ? "bad" : ""} inputmode="numeric" maxlength="3" value=${caps.v.streams} placeholder=${streamsPh || T("streams|no limit")} onInput=${caps.set("streams")}/>
      <div class=${"hint" + (caps.errS ? " err" : "")}>${caps.errS || streamsHint}</div></div>
    <div class="field"><label>${T("Connections at once")}</label>
      <input data-tracked class=${caps.errD ? "bad" : ""} inputmode="numeric" maxlength="3" value=${caps.v.devices} placeholder=${devicesPh || ""} onInput=${caps.set("devices")}/>
      <div class=${"hint" + (caps.errD ? " err" : "")}>${caps.errD || devicesHint}</div></div>
  </div>`;
}
/** The three pills. `hint`: what the choice means now; `on`: the servers it is about — none of them can keep an own word: the line says so
 *  instead, and what is set stays shown, to be taken back. */
function BindField({ caps, hint, on }) {
  const off = on.filter(t => !canBind(t.node, t.iface)), none = on.length > 0 && off.length === on.length, v = caps.v.bind;
  const pill = (x, l) => html`<button type="button" role="radio" aria-checked=${v === x} class=${"seg" + (v === x ? " on" : "")} onClick=${() => caps.setBind(x)}>${l}</button>`;
  return html`<div class="field bindfield" data-tracked><label>${T("Bind to device")}</label>
    ${none && !v ? null : html`<div class="segrow" role="radiogroup" aria-label=${T("Bind to device")}>${pill("", T("bind|By default"))}${pill("on", T("bind|On"))}${pill("off", T("bind|Off"))}</div>`}
    <div class="hint">${none && !v ? T("As on the server. To set it here, the server needs csqtt newer than 2.6.1 and an updated node.") : hint}</div>
    ${v && off.length ? html`<div class="hint warnish">${T("Not in force on {v1}: csqtt newer than 2.6.1 and an updated node are needed there.", { v1: namedFew(off.map(at)) })}</div>` : null}</div>`;
}

/** Does one of these connections take the three: are their fields on the screen? */
export const takesCaps = targets => csqttTargets({ targets }).some(t => !csqttOwnerWhy(t.node, t.iface));
/** `uid`: whose the device is, or will be after this save. `peer.targets`: its connections. `fresh`: it is being made. */
export function CsqttPeerCaps({ peer, caps, uid, fresh }) {
  const on = csqttTargets(peer);
  if (!on.length) return null;
  const can = on.filter(t => !csqttOwnerWhy(t.node, t.iface));
  if (!can.length) return fresh ? null : html`<div class="field"><label>${T("Streams and connections")}</label><div class="hint" style="margin:0">${csqttOwnerWhy(on[0].node, on[0].iface)}</div></div>`;
  const g = capsOf(uid === undefined ? peer.user_id : uid), gs = g.csqtt_streams, gd = g.csqtt_devices, gb = g.csqtt_bind;
  const num = one(can.map(t => serverDevices(cfgOf(t.node, t.iface)))), sb = one(can.map(t => !!cfgOf(t.node, t.iface).bind_devices));
  const asGroup = x => T("Empty: as in the group «{v2}», {v1}.", { v1: x.v, v2: x.name });
  const bind = caps.v.bind ? T("For this device only: the default doesn't apply.")
    : gb ? (gb.v === "on" ? T("By default it is on now: set in the group «{v1}».", { v1: gb.name }) : T("By default it is off now: set in the group «{v1}».", { v1: gb.name }))
    : sb === null ? T("By default: as on each of its servers.") : sb ? T("By default it is on now: set on the server.") : T("By default it is off now: set on the server.");
  return html`<${Fragment}>
    <${CapFields} caps=${caps} streamsPh=${gs && gs.v} streamsHint=${[T("For each connection, from 3 to 100. The phone may take fewer."), gs ? asGroup(gs) : ""].filter(Boolean).join(" ")}
      devicesPh=${gd ? gd.v : num} devicesHint=${gd ? asGroup(gd) : num ? T("Empty: as on the server, {v1}.", { v1: num }) : T("Empty: as on each of its servers.")}/>
    <${BindField} caps=${caps} hint=${bind} on=${can}/>
    ${fresh ? null : can.map(t => html`<${BoundDevices} key=${t.node + "|" + t.iface} peer=${peer} t=${t} many=${can.length > 1}/>`)}
  <//>`;
}

/** A group's own three, for its people's links on csqtt servers. `targets`: () => their connections, asked for only with a word on binding set. */
export function CsqttGroupCaps({ caps, targets }) {
  const fleet = (Store.nodes || []).filter(n => !n.failover_of).flatMap(n => Object.keys(n.csqtt_cfg || {}).map(iface => ({ node: n.id, iface }))).filter(t => !csqttOwnerWhy(t.node, t.iface));
  if (!fleet.length && !caps.v.streams && !caps.v.devices && !caps.v.bind) return null;
  const here = caps.v.bind ? [...new Map(targets().filter(t => targetType(t) === "csqtt").map(t => [t.node + "|" + t.iface, t])).values()] : [];
  return html`<div class="capsgroup"><h5 class="gs-h2">${T("Links on csqtt servers")}</h5>
    <${CapFields} caps=${caps} streamsHint=${T("For each connection, from 3 to 100.")} devicesPh=${T("caps|as on the server")} devicesHint=${T("Phones and computers on one link, from 1 to 100.")}/>
    <${BindField} caps=${caps} on=${caps.v.bind && here.length ? here : fleet} hint=${caps.v.bind ? T("For this group's devices: the server's setting doesn't apply.") : T("By default: as on the server.")}/>
    <div class="field"><div class="hint">${T("What is set for a device itself counts first. A person in several groups gets the strictest: the lowest number, and binding.")}</div></div></div>`;
}

// The devices one server keeps for this link, with «Unbind». Only while that server binds it. A failover copy keeps its own.
function BoundDevices({ peer, t, many }) {
  const copy = copyOf(t.node);
  return [t.node, copy].filter(Boolean).map(node => {
    const row = csqttRow(node, t.iface);
    if (!row || !bindsHere(node, t.iface, wordOf(peer))) return null;
    const bound = (((row.passwords || {})[peer.csqtt_password] || {}).bound) || [];
    if (node !== t.node && !bound.length) return null;
    const places = +peer.csqtt_devices || (capsOf(peer.user_id).csqtt_devices || {}).v || serverDevices(cfgOf(t.node, t.iface));
    const asked = (((Store.nodes || []).find(n => n.id === node) || {}).csqtt_unbinds || {})[t.iface] || [];
    const going = ([id, at]) => asked.includes(id + "@" + at), free = bound.filter(b => !going(b)).length;
    return html`<div class="field" key=${node}><div class="bound-h field"><label>${T("Bound devices: {v1} of {v2}", { v1: bound.length, v2: places })}${many || copy ? html` <span class="faint" style="text-transform:none;letter-spacing:0">${Store.nodeName(node)} ${t.iface}</span>` : null}</label>${bound.length > 1 && free ? html`
        <button type="button" class="btn btn-ghost btn-mini" onClick=${() => askUnbindAll(peer, node, t.iface, bound.length)}>${T("Unbind all")}</button>` : null}</div>
      <div class="guard-list">${bound.length ? bound.map(([id, at, last]) => html`<div class="guard-row bound-row" key=${id}><${Ic} i="device"/>
          <span class="guard-row-t"><b>${T("Device {v1}", { v1: id.slice(0, 8) })}</b>
            <span class="guard-row-s">${T("bound {v1}, last turned on {v2}", { v1: dayOf(at), v2: ago(last) })}</span></span>
          ${going([id, at]) ? html`<span class="guard-when">${T("Unbinding…")}</span>`
            : html`<button type="button" class="btn btn-ghost btn-mini" onClick=${() => askUnbind(peer, node, t.iface, id, at)}>${T("Unbind")}</button>`}</div>`)
        : html`<div class="guard-row faint">${T("None yet: the first device to connect takes a place.")}</div>`}</div>
      ${bound.length ? html`<div class="hint">${T("When every place is taken, a new device connects only after you unbind one of these, or more if the number was lowered. The time is when a device last turned the VPN on: it may still be on. An app installed again counts as a new device.")}</div>` : null}</div>`;
  });
}

function askUnbind(peer, node, iface, id, at) {
  pushModal(html`<${ConfirmSheet} warn=${true} title=${T("Unbind device {v1}?", { v1: id.slice(0, 8) })} confirmLabel=${T("Unbind")}
    body=${T("It loses access at once, though its app may show «connected» for a few more minutes, and it can't connect for 10 minutes. Connect the new phone within that time, or switch the VPN off on the old one: otherwise the old one can take the place back.")}
    onConfirm=${() => sendUnbind({ peer_id: peer.id, node, iface, device: id, bound_at: at }, T("The server unbinds it with the node's next sync."))}/>`);
}
function askUnbindAll(peer, node, iface, n) {
  pushModal(html`<${ConfirmSheet} warn=${true} title=${T("Unbind all {v1}?", { v1: plural(n, "device") })} confirmLabel=${T("Unbind all")}
    body=${T("They lose access at once, though their apps may show «connected» for a few more minutes, and can't connect for 10 minutes. Connect the phones you need within that time: after it the old ones can take the places back.")}
    onConfirm=${() => sendUnbind({ peer_id: peer.id, node, iface, all: true }, T("The server unbinds them with the node's next sync."))}/>`);
}
async function sendUnbind(body, done) {
  let r = null;
  try { r = await api.csqttPeerUnbind(body); } catch (_) { r = null; }
  if (!r || !r.ok) toast(srvText(r) || T("Couldn't send it"), "err"); else toast(done, "ok");
  Store.poll().catch(() => {}); bus.emit();
}
/** What a device's save asks first: its own word, and its groups' when it is given to another person with its key. */
export const peerShift = (peer, caps, uid) => [{ peer, was: wordOf(peer), now: wordOf(caps ? caps.next : peer, capsOf(uid)) }];
/** An unassigned device given to somebody keeps its key and its bindings, and gets their groups' word: asked about before `go`. */
export const askAssign = (peer, uid, go) => askBindShift(peerShift(peer, null, uid), go, T("Continue"));
