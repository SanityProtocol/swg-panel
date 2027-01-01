/* csqtt-guard.js — a csqtt 2.6 server's two protections and its «Calls» way, as the swg panel shows them
 * (docs/CSQTT-26-PANEL-PLAN.md §2.2, §2.4, §2.6).
 *
 * «Only apps that pass the check», before 1.8.14 «DTLS check» (`ice_lock`): the server answers a DTLS hello only from an address a valid ICE check opened — apps without
 * the check are cut on DTLS. «No WRAP connections», before «DTLS only» (`dtls_only`): WRAP-SRTP starts are refused. Both live in the panel's record
 * (absent = off: every server that existed before 1.8.13; a csqtt server created on line 2.5 gets both on), the node writes
 * them into desired.json, and the server reports what it runs in its store, which the node reads into the snapshot row:
 *   row.version            the build the line's slot runs — the section exists from 2.6 on
 *   row.store              {ice_lock, dtls_only, since, unknown, vk_calls, teams_links} — what the server runs and counted
 *   row.passwords[pw].ice  [old_app_at, clock_off_at, wrap_at] — only for a password with a time in the last 7 days
 * A password is a roster device's (`csqtt_password`); the lists name devices by their title and user, never the store's name.
 *
 * Words about WHO is cut never name products (memory no-product-names-in-who-is-cut): «старые приложения».
 */
import { T, Tsplit, plural, locale, srvText } from "./i18n.js";
import { ago, panelNowS } from "./util.js";
import { Store, api, bus } from "./store.js";
import { foRoWhy } from "./model.js";
import { Ic, Sheet, Switch, Dropdown, ConfirmSheet, pushModal, closeModal, toast } from "./ui.js";
import { h, Fragment } from "preact";
import { useState, useEffect } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

export const WEEK = 7 * 86400;

// Russian agrees a verb with its count (1, 21 → «не подключается»; 3, 11 → «не подключаются»): the `one|` key is the singular
// sentence. English has no catalog — both keys strip to one text — so its sentences are worded to read right for 1 too.
const isOne = n => n % 10 === 1 && n % 100 !== 11;
export const Tn = (key, n, noun = "device") => T((isOne(n) ? "one|" : "") + key, { v1: plural(n, noun) });

/** "2.6.0" → true from 2.6 on; "" or an unreadable version → false (a slot of unknown build has no switches). */
export function csqttAtLeast26(ver) {
  const m = /^(\d+)\.(\d+)/.exec(String(ver || ""));
  return !!m && (+m[1] > 2 || (+m[1] === 2 && +m[2] >= 6));
}

/** Does a NEW csqtt server on `node` get a 2.6 build — the panel's current build of line 2.5 (/api/state csqtt_line_names), on
 *  a node whose noded writes the protections (`csqtt_switches`, §2.3; review F13)? The create sheets show the two switches only
 *  then: otherwise a new server runs 2.5.3, which has neither, and the panel stores them off (a hold or a failover partner that
 *  can't take 2.6 does too — the switches then promise more than is stored, never less). */
export const csqttCreates26 = node => csqttAtLeast26((Store.csqttLineNames || {})["2.5"]) && !!(Store.stats[node] || {}).csqtt_switches;

/** The server's report row for one csqtt server, or null. */
export const csqttRow = (node, iface) => (((Store.stats[node] || {}).csqtt || []).filter(Boolean).find(x => x.iface === iface)) || null;

/** Does this server run a build with the protections (the section, the card row, the (i) lists)? */
export const csqttGuardShown = row => !!row && csqttAtLeast26(row.version);

/** Both protections on: such a server answers only apps with the check (catalog csqtt_guarded). With one of them off every app
 *  still gets in over the transport left (run on 2.6.0, docs/CSQTT-LEFTOVERS-1814-PLAN.md §0). "word" — a 2.6.1 server that takes
 *  only new apps or binds: only the apps that say what it asks for (catalog csqtt_word). */
export const csqttGuarded = (row, bind) => { const st = (row && row.store) || {};      // `bind`: the device's own word on binding (csqtt-owner.js bindWord)
  return csqttAtLeast261(row && row.version) && (st.strict_apps === true || (bind ? bind === "on" : st.bind_devices === true)) ? "word" : st.ice_lock === true && st.dtls_only === true; };
/** "2.6.1" → true from 2.6.1 on (the panel's _csqtt_owner_build). */
export function csqttAtLeast261(ver) {
  const m = /^(\d+)\.(\d+)(?:\.(\d+))?/.exec(String(ver || ""));
  if (!m) return false;
  const v = [+m[1], +m[2], +(m[3] || 0)], w = [2, 6, 1];
  const i = v.findIndex((x, k) => x !== w[k]);
  return i < 0 || v[i] > w[i];
}

/** What the server reported: the switches it runs, its counts, and its devices by reason, named from the roster. */
export function csqttGuardView(row) {
  const st = (row && row.store) || {};
  const peers = Store.recon.peers || [];
  const byPw = new Map(peers.filter(p => p.csqtt_password).map(p => [p.csqtt_password, p]));
  const devs = [];
  for (const [pw, e] of Object.entries((row && row.passwords) || {})) {
    const t = e && Array.isArray(e.ice) ? e.ice : null;
    if (!t) continue;
    const p = byPw.get(pw);
    devs.push({ title: p ? (p.title || p.name || T("(device)")) : T("(device)"), user: p ? (p.name || "") : "",
                old: t[0] || null, clock: t[1] || null, wrap: t[2] || null, last: Math.max(t[0] || 0, t[1] || 0, t[2] || 0) });
  }
  devs.sort((a, b) => b.last - a.last || String(a.title).localeCompare(String(b.title)));
  const since = +st.since || 0;
  return {
    lockOn: st.ice_lock === true, dtlsOn: st.dtls_only === true, reported: "ice_lock" in st,
    dtls: devs.filter(d => d.old || d.clock),          // the ones the DTLS check cuts
    wrap: devs.filter(d => d.wrap),                    // the ones «DTLS only» cuts
    unknown: +st.unknown || 0,
    since, young: since > 0 && panelNowS() - since < WEEK,
  };
}

export const dayOf = sec => { try { return new Date(sec * 1000).toLocaleDateString(locale(), { day: "numeric", month: "long" }); } catch (_) { return ""; } };

/** Line 1 (the DTLS check) and line 2 («DTLS only») as the server runs them — the words of plan §3. */
export function guardLines(v) {
  const l1 = v.lockOn
    ? (v.dtls.length ? { t: Tn("{v1} can't connect over DTLS", v.dtls.length), warn: true }
                     : { t: T("Unknown addresses refused: {v1}", { v1: v.unknown }), ok: true })
    : (v.dtls.length ? { t: Tn("{v1} won't be able to connect over DTLS", v.dtls.length) }
                     : { t: T("No old apps") });
  const l2 = v.dtlsOn
    ? (v.wrap.length ? { t: Tn("{v1} can't connect over WRAP", v.wrap.length), warn: true }
                     : { t: T("Nobody connected over WRAP"), ok: true })
    : (v.wrap.length ? { t: Tn("WRAP works: used by {v1}", v.wrap.length) }
                     : { t: T("WRAP works; nobody connected over it") });
  return [l1, l2];
}

function reasonOf(d, which) {
  if (which === "wrap") return d.old ? T("Old app, connects over WRAP. Needs an update.") : T("Connects over WRAP. Choose DTLS-SRTP in the profile.");
  return d.old ? T("Old app. Needs an update.") : T("Phone clock is off. Turn on automatic time.");
}

const DevRows = ({ devs, which, scroll }) => html`<div class=${"guard-list" + (scroll ? " scroll" : "")}>${devs.map(d => html`
  <div class="guard-row"><${Ic} i="device"/><span class="guard-row-t"><b>${d.title}</b>${d.user && d.user !== d.title ? html`<span class="faint"> ${d.user}</span>` : null}
    <span class="guard-row-s">${reasonOf(d, which)}</span></span><span class="guard-when">${ago(which === "wrap" ? d.wrap : Math.max(d.old || 0, d.clock || 0))}</span></div>`)}</div>`;

/** The (i) of a line: who is (or would be) cut, the unknown addresses (line 1), and from when counting runs. */
export function CsqttGuardWho({ node, iface, which }) {
  const v = csqttGuardView(csqttRow(node, iface));
  const on = which === "wrap" ? v.dtlsOn : v.lockOn;
  const devs = which === "wrap" ? v.wrap : v.dtls;
  const title = which === "wrap" ? (on ? T("Who can't connect over WRAP") : T("Who connects over WRAP"))
    : (on ? T("Who can't connect over DTLS") : T("Who won't be able to connect over DTLS"));
  return html`<${Sheet} title=${title} width=${520} onBack=${closeModal}
    foot=${html`<span class="grow"></span><button class="btn btn-primary" onClick=${closeModal}>${T("Close")}</button>`}>
    <div class="guard-sub">${T("Devices in the last 7 days")}</div>
    ${devs.length ? html`<${DevRows} devs=${devs} which=${which}/>` : html`<div class="guard-list"><div class="guard-row faint">${T("None")}</div></div>`}
    ${which === "wrap" ? null : html`<div class="guard-list"><div class="guard-row"><${Ic} i="exclaim"/><span class="guard-row-t"><b>${T("Unknown addresses: {v1}", { v1: v.unknown })}</b>
      <span class="guard-row-s">${on ? T("Since the server started. Protection didn't answer them: scanners or old apps.")
        : T("Since the server started. They named no device — most likely scanners.")}</span></span></div></div>`}
    ${v.young ? html`<div class="hint guard-since">${T("Counting since {v1} — under 7 days.", { v1: dayOf(v.since) })}</div>` : null}
  <//>`;
}

/** One line under a switch, with its (i). */
export const GuardLine = ({ l, onWho }) => html`<div class=${"ro-field ro-act guard-line" + (l.warn ? " warn" : "")}>
  <${Ic} i=${l.warn ? "warn" : l.ok ? "check" : "info"}/><span class="ro-note">${l.t}</span>
  <button type="button" class="iconbtn guard-q" title=${T("Who exactly")} aria-label=${T("Who exactly")} onClick=${onWho}><${Ic} i="info"/></button></div>`;

/** The section: the two switches (the record's values, as the sheet edits them), each with its line and (i).
 *  `create`: the create sheet — no lines (nothing runs yet), the create words instead. */
export function CsqttGuardFields({ node, iface, lock, dtls, was, setLock, setDtls, create }) {
  const row = create ? null : csqttRow(node, iface);
  const v = row ? csqttGuardView(row) : null;
  // the lines say what the server runs and counted — none from a store not read (this poll, or a stopped server still on its
  // old build's store), whose OFF words would describe a count that never ran (review F5)
  const lines = v && v.reported ? guardLines(v) : [null, null];
  const who = which => pushModal(html`<${CsqttGuardWho} node=${node} iface=${iface} which=${which}/>`);
  // the RECORD (`was`, as saved) against what the server runs — never the sheet's unsaved draft (review F10)
  const applying = v && v.reported && was && (v.lockOn !== !!was.lock || v.dtlsOn !== !!was.dtls) && Object.keys(row.passwords || {}).length > 0;
  const sw = (title, hint, on, set, line, which) => html`<div class="field guard-sw">
    <label class="toggle-row"><${Switch} on=${on} onChange=${set}/><span>${title}</span></label>
    <div class="hint">${hint}</div>${line ? html`<${GuardLine} l=${line} onWho=${() => who(which)}/>` : null}</div>`;
  return html`<${Fragment}>
    ${sw(T("Only apps that pass the check"), create && lock ? T("DTLS check: scanner protection will be on, old apps won't connect over DTLS.")
      : T("DTLS check: over DTLS the server answers only apps with the check. Scanners and old apps get no answer."), lock, setLock, lines[0], "dtls")}
    ${sw(T("No WRAP connections"), create && dtls ? T("DTLS only: WRAP will be off, only DTLS connects.")
      : T("DTLS only: the server won't take WRAP-SRTP connections. Old apps and profiles where it is chosen connect over WRAP."), dtls, setDtls, lines[1], "wrap")}
    ${applying ? html`<div class="guard-apply"><${Ic} i="clock"/> ${T("Applying on the node…")}</div>` : null}
  <//>`;
}

/** The card row's value, ONE line always (the operator, 2026-12-15: «make sure that "защита" always stays just one line»):
 *  «выкл» / «вкл» / «частично», and — only when devices ARE cut — the warning sign and their count in amber; the sentence
 *  is its tooltip, the list is the server's window. */
export function csqttGuardRow(row) {
  if (!csqttGuardShown(row)) return null;
  const v = csqttGuardView(row);
  if (!v.reported) return null;
  const word = v.lockOn && v.dtlsOn ? T("guard|on") : v.lockOn || v.dtlsOn ? T("guard|partly") : T("guard|off");
  const cut = (v.lockOn ? v.dtls.length : 0) + (v.dtlsOn ? v.wrap.filter(d => !(v.lockOn && (d.old || d.clock))).length : 0);
  return html`<div class="ifrow"><span class="l">${T("Protection")}</span><span class=${"r guard-val" + (v.lockOn || v.dtlsOn ? " on" : "")}
    title=${cut ? Tn("{v1} can't connect", cut) : null}>${word}${cut ? html` · <span class="guard-cut"><${Ic} i="warn"/>${cut}</span>` : null}</span></div>`;
}

/** Saving a switch turned ON asks first when the server has listed devices or counted for under 7 days — right after the
 *  update the lists are empty, and a save with no question would cut users nobody counted yet (plan §2.6, review Round 6).
 *  `was` = the record's values; `now` = the sheet's. Each switch turned on asks once, in turn, then `go`. */
export function askCsqttGuard(node, iface, was, now, go) {
  const row = csqttRow(node, iface);
  if (!csqttGuardShown(row)) return go();
  const v = csqttGuardView(row);
  // no counting start reported (a store not read this poll, a stopped server still on its old build's store): nobody was
  // counted, so it asks as a count under 7 days does (review F5)
  const fresh = v.young || !v.since;
  const asks = [];
  if (now.lock && !was.lock && (v.dtls.length || fresh)) asks.push("dtls");
  if (now.dtls && !was.dtls && (v.wrap.length || fresh)) asks.push("wrap");
  const step = i => {
    if (i >= asks.length) return go();
    const which = asks[i], devs = which === "wrap" ? v.wrap : v.dtls;
    const body = which === "wrap"
      ? (devs.length ? Tn("{v1} connected over WRAP in the last 7 days. Without WRAP they won't connect until DTLS-SRTP is chosen in the profile or the app is updated.", devs.length)
         : v.since ? T("Counting started only on {v1}: devices that haven't connected since are not on the list. Devices that connect over WRAP won't connect until DTLS-SRTP is chosen in the profile or the app is updated.", { v1: dayOf(v.since) })
         : T("The server hasn't counted devices yet, so none are on the list. Devices that connect over WRAP won't connect until DTLS-SRTP is chosen in the profile or the app is updated."))
      : (devs.length ? Tn("{v1} connected in the last 7 days with an old app or a phone clock that is off. With the check they won't connect over DTLS until that is fixed.", devs.length)
         : v.since ? T("Counting started only on {v1}: devices that haven't connected since are not on the list. Devices with an old app won't connect over DTLS until it is updated.", { v1: dayOf(v.since) })
         : T("The server hasn't counted devices yet, so none are on the list. Devices with an old app won't connect over DTLS until it is updated."))
        + (now.dtls ? "" : " " + T("Over WRAP they connect while it works."));
    pushModal(html`<${ConfirmSheet} warn=${true}
      title=${which === "wrap" ? T("Turn WRAP off?") : T("Turn on «Only apps that pass the check»?")}
      confirmLabel=${which === "wrap" ? T("Turn WRAP off and save") : T("Turn on and save")}
      body=${body}
      note=${html`${devs.length ? html`<${DevRows} devs=${devs} which=${which} scroll=${true}/>` : null}
        <div class="hint guard-after">${T("Connected devices stay until they reconnect.")}</div>`}
      onConfirm=${() => { closeModal(); return step(i + 1); }}/>`);   // closed first: the next question or the save's error is on top, not under a spinning confirm (review F11)
  };
  step(0);
}

/** A sheet's draft of the two protections and «Calls» from the record (`cfg`) and what the operator changed there (`held`) —
 *  turn.js useCsqttGuard's state. A held value the record now equals is no change; `draft` = the changed keys only (the
 *  hand-over to the interface sheet), `body` = what a save sends: those keys alone (review F4). */
export function csqttGuardState(cfg, held) {
  const was = { lock: !!cfg.ice_lock, dtls: !!cfg.dtls_only, calls: cfg.vk_calls || "own", prov: cfg.prov === "dion" ? "dion" : "vk", dns: !cfg.net_dns_off };
  const cur = k => (held && k in held ? held[k] : was[k]);
  const lock = cur("lock"), dtls = cur("dtls"), calls = cur("calls"), prov = cur("prov"), dns = cur("dns");
  const draft = { ...(lock !== was.lock ? { lock } : {}), ...(dtls !== was.dtls ? { dtls } : {}), ...(calls !== was.calls ? { calls } : {}),
                  ...(prov !== was.prov ? { prov } : {}), ...(dns !== was.dns ? { dns } : {}) };
  return { was, lock, dtls, calls, prov, dns, draft, dirty: Object.keys(draft).length > 0,
           body: { ...("lock" in draft ? { ice_lock: lock } : {}), ...("dtls" in draft ? { dtls_only: dtls } : {}),
                   ...("calls" in draft ? { vk_calls: calls === "own" ? "" : calls } : {}),
                   ...("prov" in draft ? { prov: prov === "dion" ? "dion" : "" } : {}), ...("dns" in draft ? { net_dns: dns } : {}) } };
}

// «Calls»: how the server's devices get into a VK call (CALL-PROVIDERS §6.2). absent = «Own call», today's behaviour.
const CALLS = ["own", "hashes", "server"];
export const callsLabel = w => w === "hashes" ? T("By links") : w === "server" ? T("From the server") : T("Own call");
export const provLabel = x => (x === "dion" ? "Dion" : "VK");   // absent = VK
const callsHint = w => w === "hashes" ? T("The server keeps two VK Teams links and devices join them. The users' call links go into the connections too.")
  : w === "server" ? T("The server itself hands devices their way into the call. If VK Teams lets no guests in, a device makes its own call.")
  : T("Each device starts its own call, as a VK Teams guest, with no account. This is how it works today.");

/** `free` (here and in the provider's field): what stands right under the choice — may people choose their own (CsqttFreeBox). */
export function CsqttCallsField({ value, onChange, free }) {
  const w = CALLS.includes(value) ? value : "own";
  return html`<div class="field"><label>${T("How devices join the call")}</label>
    <${Dropdown} value=${w} onChange=${onChange} options=${CALLS.map(x => ({ value: x, label: callsLabel(x) }))} ariaLabel=${T("How devices join the call")}/>${free || null}
    <div class="hint">${callsHint(w)}</div></div>`;
}

/** Under «From the server»: the way for a phone whose network lets only DNS through, on unless switched off. Its line is what the
 *  node's check found; the node is asked to look when the window opens, and never by the clock. `was` = the record as saved: the
 *  line is about what runs, so an unsaved draft has none. */
export function CsqttDnsField({ node, iface, on, onChange, calls, was }) {
  const runs = was.calls === "server" && was.dns, v = (((Store.nodes || []).find(n => n.id === node) || {}).csqtt_dns || {})[iface];
  useEffect(() => { if (runs) api.csqttDnsCheck({ node, iface }).then(() => Store.poll()).catch(() => {}); }, [runs]);
  if (calls !== "server") return null;
  const l = !runs || !on || !v ? null : v.can === false ? { i: "info", t: srvText(v.why) }
    : v.checking || !(v.ok || v.why) ? { i: "clock", t: T("Being checked…") }
    : v.ok ? { i: "check", t: T("Works, checked {v1}", { v1: ago(v.at) }) } : { i: "warn", t: srvText(v.why) };
  return html`<div class="field guard-sw"><label class="toggle-row"><${Switch} on=${on} onChange=${onChange}/><span>${T("Backup way through DNS")}</span></label>
    <div class="hint">${T("If a network keeps the app from the server, the app asks for the call through that network's DNS. Whoever runs that DNS then sees the server's address.")}</div>
    ${l ? html`<div class=${"ro-field ro-act guard-line" + (l.i === "warn" ? " warn" : "")}><${Ic} i=${l.i}/><span class="ro-note">${l.t}</span></div>` : null}</div>`;
}

/** The take-over sheet's rows (AdoptCsqttSheet) for the settings that come across with a csqtt 2.6 server — `store` = the node
 *  candidate's — and what does not: its sign-ins. Nothing for a node or a server that has none to say. */
export function CsqttKeptRows({ store }) {
  if (!store || !("ice_lock" in store)) return null;
  const on = [store.ice_lock, store.dtls_only].filter(x => x === true).length;
  const row = (l, v) => html`<div class="ig-item"><span class="ig-l">${l}</span><span class="ig-v">${v}</span></div>`;
  return html`<${Fragment}>
    ${row(T("Scanner protection"), on === 2 ? T("guard|on") : on ? T("guard|partly") : T("guard|off"))}
    ${row(T("How devices join the call"), callsLabel(store.vk_calls))}
    ${row(T("Provider"), provLabel(store.prov))}
    ${store.net_dns === false ? row(T("Backup way through DNS"), T("guard|off")) : null}
    ${store.strict_apps ? row(T("Only new apps"), T("guard|on")) : null}
    ${store.bind_devices ? row(T("Bind to device"), T("guard|on")) : null}
    ${store.devices ? row(T("Connections at once"), store.devices) : null}
    ${store.client_set ? row(T("Fixed in people's apps"), T("client settings|{v1} set", { v1: Object.keys(store.client_set).length })) : null}
  </>`;
}
/** What a server that takes only new apps, or binds, does differently after the take-over. */
export function CsqttOwnerLeft({ store }) {
  const s = store || {};
  if (!s.strict_apps && !s.bind_devices) return null;
  return html`<div class="notice warn" style="margin:0 0 14px"><${Ic} i="warn"/><span>${[
    s.bind_devices ? T("The bindings don't come across: each link is bound again to the devices that connect first.") : "",
    T("The server's main password becomes an ordinary device: an old app can't connect with it any more.")].filter(Boolean).join(" ")}</span></div>`;
}
export function CsqttAccountsLeft({ store }) {
  const a = (store && store.accounts) || [];
  if (!a.length) return null;
  return html`<div class="notice warn" style="margin:0 0 14px"><${Ic} i="warn"/><span>${a.length > 1
    ? T("The server's VK and Dion accounts don't come across. After the take-over, give both again in the server's settings.")
    : a[0] === "dion" ? T("The server's Dion account doesn't come across. After the take-over, give it again in the server's settings.")
    : T("The server's VK account doesn't come across. After the take-over, give it again in the server's settings.")}</span></div>`;
}

// ── «Провайдер» and the server's own accounts (card calls, docs/CALLS-PLAN.md §2.9–§2.10; the operator's layout A) ──────────
// The provider is part of the sheet's draft (saved with it, as «Calls»). An account is given at once, its own action as in
// csqttPanel: the panel relays it to the server with the node's next sync and keeps none of it — what shows is the server's
// own report (its store), and «Передаётся на сервер…» while the server has not taken it.
const PROVS = ["vk", "dion"];
const acctOf = (row, k) => (((row || {}).store || {})[k + "_account"]) || null;
export function CsqttProvField({ value, onChange, calls, row, free }) {
  const v = value === "dion" ? "dion" : "vk";
  const dion = acctOf(row, "dion");
  // the server's own Dion account serves «По ссылкам» (its room) and «С сервера» (its logins); under «Свой звонок» each
  // phone's own Dion account decides, so nothing here can be said
  const noDion = v === "dion" && (calls === "hashes" || calls === "server") && !(dion && dion.state === "ok");
  return html`<div class="field"><label>${T("Provider")}</label>
    <${Dropdown} value=${v} onChange=${onChange} options=${PROVS.map(x => ({ value: x, label: provLabel(x) }))} ariaLabel=${T("Provider")}/>${free || null}
    <div class="hint">${v === "dion" ? T("Dion first. VK is the reserve.") : T("VK first. Dion is the reserve when the server has a Dion room.")}</div>
    ${noDion ? html`<div class="hint vk-warn acct-amber"><${Ic} i="warn"/> ${dion && dion.state === "broken"
      ? T("The server's Dion sign-in has ended — calls go through VK.") : T("The server has no Dion account — calls go through VK.")}</div>` : null}
  </div>`;
}

const PASTE = { vk: () => "https://oauth.vk.ru/blank.html#access_token=…", dion: () => "vc-authentication-token=…; vc-refresh-token=…" };

// Card vk-url (the operator, 2026-12-16: «paste the entire URL», as csq-socks; layout B; «make that link clickable»): the VK
// sign-in csq-socks uses (its VKURL; fork card p3-vk-url's csqttPanel links the same), opened apart from the panel
// (noopener noreferrer). It ends on oauth.vk.ru/blank.html#access_token=…: the owner pastes that whole address and the token is
// taken out HERE — only the token leaves the browser (the fork server reads an address too, vk_server pasted_token).
export const VK_SIGN_IN = "https://oauth.vk.ru/authorize?client_id=7793118&scope=1073737727&redirect_uri=https%3A%2F%2Foauth.vk.ru%2Fblank.html&display=page&response_type=token&revoke=1&v=5.199";
const VK_TOKEN = /^vk1\.a\.[A-Za-z0-9_.-]{20,}$/;
const unpct = v => { try { return decodeURIComponent(v); } catch (_) { return v; } };
const VK_ADDR = "https://oauth.vk.ru/blank.html#access_token=";
// The token of a pasted VK sign-in → { token } or { err } (an English key, shown through T()), by the fork server's rules
// (pasted_token; csq-socks link.py `token`): whitespace anywhere dropped (an address may wrap); a bare token; else the address's
// first access_token, which has the bare token's shape; a silent_token (VK ID's first answer) → open the sign-in again; a term
// (expires_in > 0) → refused: the server keeps a pasted token as it is and never renews it. A refusal never repeats the text.
export function vkSignIn(text) {
  const t = String(text || "").replace(/\s+/g, "");
  if (VK_TOKEN.test(t)) return { token: t };
  const q = {};
  for (const kv of (t.includes("#") ? t.slice(t.indexOf("#") + 1) : "").split("&")) {
    const i = kv.indexOf("=");
    if (i > 0 && !(kv.slice(0, i) in q)) q[kv.slice(0, i)] = unpct(kv.slice(i + 1));
  }
  if (!("access_token" in q)) return { err: unpct(t).includes("silent_token")
    ? "VK gave an in-between address (silent_token), not one with access_token. Open the VK sign-in again in the same browser — the second time VK gives the right one."
    : "This is not a VK sign-in address. Copy the whole address from the address bar: it starts with " + VK_ADDR };
  if (!VK_TOKEN.test(q.access_token)) return { err: "The address holds no VK token. Copy the whole address from the address bar: it starts with " + VK_ADDR };
  if (/^\d+$/.test(q.expires_in || "") && +q.expires_in > 0)
    return { err: "This sign-in has a term, and a permanent one is needed: open the VK sign-in again — the address must hold expires_in=0." };
  return { token: q.access_token };
}
// What a VK paste is: a sign-in (a token, an address — VK's cookies carry neither name — or any web address: VK's «deny» page,
// the sign-in link itself, whose refusal then says what the address must be; the fork review's F2) or a Cookie header.
const isVkSignIn = text => /^vk1\.a\.|access_token=|silent_token|^https?:\/\//.test(String(text || "").replace(/\s+/g, ""));
const vkLink = label => html`<a class="acct-link" href=${VK_SIGN_IN} target="_blank" rel="noopener noreferrer">${label}</a>`;
// One translated sentence with the sign-in link in it ({link}: the link's words, also translated)
function withVkLink(key, label) {
  const [before, after] = Tsplit(key, "link");
  return html`${before}${vkLink(label)}${after}`;
}
// How to get a server's sign-in (the operator, 2026-12-16: «so that users know how to get those tokens»): the browser path,
// in the words csqttPanel's own (i) uses (fork card B, web_panel.rs vkAccountInfoDlg / dionAccountInfoDlg). VK: the Cookie
// header a browser sends to login.vk.ru — what the server mints its token from, as the app's sign-in does (VkWebToken.
// COOKIE_ORIGIN). Dion: the two cookies the server's give takes, vc-authentication-token (vc-access-token before Dion renamed
// it) and vc-refresh-token. VK's in an ordinary window (the operator, 2026-12-16 ~08:07, via card B: a private window may
// block login.vk.ru's cookies, another site's); Dion's in a private one. The phone's «Перенести» is not here: for a swg
// server it is fork card H's, not built yet.
// Card vk-url: the VK sign-in first (its link clickable), the cookie as «Another way», and what the address is worth — csqttPanel's
// own (?) in the same words (fork card p3-vk-url), without its «From the phone» (the phone's «Move» is not offered for a swg server).
const HOW = {
  vk: () => [[T("Through the VK sign-in — the easiest."), withVkLink("Open the {link}, sign in with the account for the server and allow access (if your own VK is open in this browser, open the link in another browser). VK opens oauth.vk.ru/blank.html, asking you not to copy its address. Copy the whole address from the address bar — it starts with https://oauth.vk.ru/blank.html#access_token= — and paste it into the field. If the address has silent_token instead of access_token, open the VK sign-in again in the same browser.", T("VK sign-in"))],
              [T("Another way: a cookie from the browser."), T("Open vk.com in an ordinary browser window and sign in. Open the developer tools (F12) → Network, type login.vk.ru in the filter and reload the page. Pick any request to login.vk.ru and copy the value of Cookie from its request headers — paste that. Don't sign out of VK in this browser: signing out ends the server's sign-in too.")],
              [T("Which account?"), T("Better a separate one, not your own: the server joins calls with it when VK lets no guests in. The address after the sign-in is full access to the account: never pass it on. A vk1.a.… token works too, if you already have one.")]],
  dion: () => [[T("From a computer's browser."), T("Open dion.vc in a private window and sign in. Open the developer tools (F12) → Application → Cookies, copy vc-authentication-token (older sign-ins: vc-access-token) and vc-refresh-token, and paste them as one line: «vc-authentication-token=…; vc-refresh-token=…». Close the window without «Sign out».")],
               [T("One sign-in, one server."), T("The same sign-in in a browser or on another server ends this one. The server makes its Dion room itself.")]],
};
// MRTT calls from the server: the same two ways in; what the account does there is another thing.
HOW.mrtt = () => [...HOW.vk().slice(0, 2), [T("Which account?"), T("A separate one, not your own: the server makes the calls of all these devices with it, and VK may close it. The address after the sign-in is full access to the account: never pass it on.")]];
export function CsqttAcctHow({ kind }) {
  return html`<${Sheet} title=${kind !== "dion" ? T("A VK account for the server") : T("A Dion sign-in for the server")} width=${520} onBack=${closeModal}
    foot=${html`<span class="grow"></span><button class="btn btn-primary" onClick=${closeModal}>${T("Close")}</button>`}>
    <ul class="acct-how">${HOW[kind]().map(([b, t]) => html`<li><b>${b}</b> ${t}</li>`)}</ul>
  <//>`;
}
// Card vk-url: why VK refused the server's account, from its store's `refused` (VK's code and words: «API 18: User was deleted or
// banned»; a pasted token VK called stale: «токен устарел»), and when VK asked it for a captcha (`captcha`, Unix s; the server
// has no one to solve it and waits) — csqttPanel's words (fork web_panel.rs vkRefusedText / vkCaptchaText).
function vkRefused(why) {
  const code = (/API (\d+)/.exec(why || "") || [])[1];
  if (code === "18") return T("Not working: VK says the account is deleted or banned (API 18). Sign in with another account.");
  if (code === "5" || code === "1116" || why === "токен устарел")
    return T("Not working: VK no longer takes this sign-in — the account signed out on all devices, changed its password or took the access back. Sign in again.");
  if (code === "17") return T("Not working: VK asks to confirm the account (API 17) — sign in to vk.com with it and do what it asks, then sign in again.");
  return T("Not working: sign in again and give the new one.") + (why ? " (" + why + ")" : "");
}
function vkCaptcha(at) {
  if (!at) return "";
  const when = new Date(at * 1000);
  // another day's captcha says its date, so the line stays true on a reserve account VK has let guests back to (fork review F4)
  const hhmm = when.toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit" });
  const time = when.toDateString() === new Date().toDateString() ? T("at {v1}", { v1: hhmm })
    : T("on {v1} at {v2}", { v1: when.toLocaleDateString(locale(), { day: "numeric", month: "long" }), v2: hhmm });
  return " · " + T("VK asked for a captcha {v1} — the server will wait and try again; if it repeats, sign in to vk.com with this account", { v1: time });
}
export const csqttAcctLine = (kind, a, pending) => acctLine(kind, a, pending);
function acctLine(kind, a, pending) {
  if (pending) return { tone: "run", icon: "clock", text: pending === "remove" ? T("Being removed on the server…") : T("Being handed to the server…") };
  if (!a || a.state === "none" || !a.state) return { tone: "", icon: "info",
    text: kind === "vk" ? T("None. The server joins calls as a guest — no account needed.") : T("None. The server does not use Dion.") };
  if (a.state === "broken") return { tone: "err", icon: "warn", text: kind === "vk" ? vkRefused(a.refused)
    : T("The Dion sign-in has ended — give a new one. One sign-in, one server: the same sign-in on another server or in a browser ends this one.") };
  if (kind === "vk") return { tone: a.captcha ? "warn" : "ok", icon: a.captcha ? "warn" : "check", text: (a.user_id ? "id " + a.user_id + " · " : "") +
    (a.guests === "closed" ? T("in use: VK lets no guests in") : T("reserve, not in use")) + vkCaptcha(a.captcha) };
  return { tone: "ok", icon: "check", text: T("Working") + (a.guests === "closed" ? " · " + T("Dion lets no guests in; the server tries again in an hour") : "") };
}
// MRTT's calls (js/mrtt-calls.js) give their one VK account by this form too: `only` the kind, `post` its door, `acct` / `line` its state,
// `label`, `hint` and `how` its words. A failover node takes its own there, so the copy's rule below is the csqtt server's only.
export function CsqttAccounts({ node, iface, row, only, post, acct, line, label, hint, how }) {
  const [open, setOpen] = useState("");          // the kind whose paste box is open
  const [val, setVal] = useState("");
  const [busy, setBusy] = useState(false);
  const nrec = (Store.nodes || []).find(n => n.id === node) || {};
  const pend = ((nrec.csqtt_gives || {})[iface]) || [];
  // a failover copy shows its server's state and no action: the door refuses there (failover_read_only), and an account is
  // never copied from its primary (review F12)
  const ro = !post && !!foRoWhy(node);
  const send = async (kind, body) => {
    setBusy(true);
    let r = null;
    try { r = post ? await post({ node, ...body }) : await api.csqttAccount({ node, iface, kind, ...body }); } catch (_) { r = null; }
    setBusy(false);
    if (r && r.cancelled) return;
    if (!r || !r.ok) { toast(srvText(r) || T("Couldn't send it"), "err"); return; }
    setOpen(""); setVal("");
    toast(body.remove ? T("The server will remove the account with the node's next sync.") : T("The account goes to the server with the node's next sync."), "ok");
    Store.poll().catch(() => {}); bus.emit();
  };
  const give = kind => {
    const raw = val.trim();
    if (!raw || busy) return;
    if (kind !== "vk" || !isVkSignIn(raw)) return send(kind, { cookies: raw });
    const got = vkSignIn(raw);                  // card vk-url: only the token leaves the browser
    if (got.err) { toast(T(got.err), "err"); return; }
    send(kind, { token: got.token });
  };
  // the panel keeps no copy: a misclick would cost a new sign-in in a private window (review F14)
  const remove = kind => pushModal(html`<${ConfirmSheet} warn=${true}
    title=${kind === "vk" ? T("Remove the server's VK account?") : T("Remove the server's Dion account?")}
    confirmLabel=${T("Remove")}
    body=${T("The server signs out of it with the node's next sync. The panel keeps no copy: to give it again, sign in again and paste it.")}
    onConfirm=${() => { closeModal(); return send(kind, { remove: true }); }}/>`);
  const one = kind => {
    const a = acct || acctOf(row, kind);
    const p = pend.includes(kind) ? "give" : pend.includes(kind + "-remove") ? "remove" : "";
    const l = line ? line(a, p) : acctLine(kind, a, p);
    const has = a && a.state && a.state !== "none";
    const room = kind === "dion" && ((row || {}).store || {}).dion_room;
    return html`<div class="field acct">
      <label class="acct-label">${label || (kind === "vk" ? T("Server's VK account") : T("Server's Dion account"))}<button type="button" class="iconbtn acct-q"
        title=${kind === "vk" ? T("How to get a VK account for the server") : T("How to get a Dion sign-in for the server")}
        aria-label=${kind === "vk" ? T("How to get a VK account for the server") : T("How to get a Dion sign-in for the server")}
        onClick=${() => pushModal(html`<${CsqttAcctHow} kind=${how || kind}/>`)}><${Ic} i="info"/></button></label>
      <div class=${"ro-field ro-act acct-state " + l.tone}><${Ic} i=${l.icon}/><span class="ro-note">${l.text}${room && has && !p ? html` · <span class="mono">${room.replace(/^https:\/\//, "")}</span>` : null}</span>
        <span class="grow"></span>
        ${ro ? null : html`<span class="acct-btns">
          ${open === kind || p === "remove" ? null : html`<button class="btn btn-ghost btn-mini" disabled=${busy} onClick=${() => { setOpen(kind); setVal(""); }}>${has || p ? T("Replace…") : T("Give…")}</button>`}
          ${!p && has ? html`<button class="btn btn-ghost btn-mini danger" disabled=${busy} onClick=${() => remove(kind)}>${T("Remove")}</button>` : null}</span>`}
      </div>
      ${a && a.given_err && !p ? html`<div class="hint err acct-err"><${Ic} i="warn"/> ${T("Last try: refused — «{v1}».", { v1: a.given_err })}${a.state === "ok" ? " " + T("The account before it still works.") : ""}</div>` : null}
      ${open === kind && !ro ? html`<div class="acct-paste" data-nodirty>${kind === "vk" ? html`<ol class="acct-steps">
          <li>${withVkLink("Open the {link}, sign in with the account for the server and allow access.", T("VK sign-in") + " ↗")}</li>
          <li>${T("VK opens a page asking you not to copy its address. Copy the whole address from the address bar and paste it here:")}</li></ol>` : null}<div class="vkbox"><${Ic} i="key"/>
          <input class="vkbox-input" data-noautofocus data-enter="self" autocomplete="off" spellcheck="false" placeholder=${PASTE[kind]()} value=${val}
            onInput=${e => setVal(e.target.value)}
            onKeyDown=${e => { if (e.key === "Enter") { e.preventDefault(); give(kind); } else if (e.key === "Escape") { e.preventDefault(); setOpen(""); setVal(""); } }}/></div>
        <div class="hint">${kind === "vk" ? T("The address must start with https://oauth.vk.ru/blank.html#access_token=. If it has silent_token, open the VK sign-in again in the same browser. A vk1.a.… token or the Cookie header work too — other ways under the (i).")
          : T("The two cookies on one line: vc-authentication-token=…; vc-refresh-token=…. How to get them: the (i) beside the name.")}</div>
        <div class="acct-paste-btns"><span class="grow"></span><button class="btn btn-ghost btn-mini" onClick=${() => { setOpen(""); setVal(""); }}>${T("Cancel")}</button>
          <button class="btn btn-primary btn-mini" disabled=${busy || !val.trim()} onClick=${() => give(kind)}>${T("Hand to the server")}</button></div></div>` : null}
      ${open !== kind ? html`<div class="hint">${hint ? hint : kind === "vk" ? T("The reserve for «From the server»: the server signs in with it when VK closes guest entry. Kept on the server, encrypted; the panel keeps none of it.")
        : T("So the server can make its own Dion room and hand out Dion calls. Kept on the server, encrypted; the panel keeps none of it. One sign-in, one server.")}</div>` : null}
    </div>`;
  };
  return only ? one(only) : html`${one("vk")}${one("dion")}`;
}
