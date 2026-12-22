/* messages.js — swgPanel writes messages to the users of its csqtt servers (1.8.13 card `messages`, docs/MESSAGES-PLAN.md).
 *
 * The Users tab's third view. A message is written ONCE for the panel: the panel sends it, as desired.json `notices`, to every
 * csqtt server where an addressee has a device, and csqtt 2.6's app shows it (fork card B8). Addressees: everyone, or a union
 * of whole servers, groups, users and single devices (the «for whom» list routing rules use, with servers added).
 *
 * The counts are derived here every render from the roster and the node snapshots, never stored (reconcile.js's rule): a
 * server takes messages when its row reports `store.notices` (a noded with this card AND a csqtt 2.6 store); a device has a
 * message when any row lists its id in that device's password's `na` at the rev the row's server holds.
 */
import { T, plural, srvText } from "./i18n.js";
import { Store, api, useStore } from "./store.js";
import { panelNowS, isMobile } from "./util.js";
import { Ic, Sheet, Dropdown, footRow, secTitle, openModal, closeModal, closeModals, openConfirm, toast, StoreOffBanner } from "./ui.js";
import { WhoPicker, csqttServerOf, whoEntries, whoEntryName, whoEntryHas } from "./routing.js";
import { fmtDate } from "./peer-actions.js";
import { csqttAtLeast26 } from "./csqtt-guard.js";
import { h, Fragment } from "preact";
import { useState, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

export const MSG_LIVE_MAX = 20, MSG_TEXT_MAX = 1000, MSG_DAYS = [1, 3, 7, 14, 30, 90], MSG_DAYS_MAX = 90;
const EMPTY_SEL = () => ({ servers: [], groups: [], users: [], peers: [] });

// ── pure (tests/spa_messages_selftest.mjs) ──────────────────────────────────────────────────────────────────────────────

/** The live messages a roster holds, newest first (the panel's own order), each with its id. */
export const msgList = (roster, now) => Object.entries((roster && roster.messages) || {})
  .filter(([, m]) => m && typeof m === "object" && m.expires_at > now)
  .map(([id, m]) => ({ ...m, id }))
  .sort((a, b) => (b.created_at - a.created_at) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));

/** The panel's csqtt servers an addressee can name, "<node id>|<iface>" — a failover node's copies are not their own servers. */
export const msgServerIds = (nodes, foIds) => {
  const out = [];
  for (const n of nodes || []) if (n && !(foIds && foIds.has(n.id))) for (const i of Object.keys(n.csqtt_cfg || {})) out.push(n.id + "|" + i);
  return out;
};

/** ⚠️ TWIN of swg-panel-server `csqtt_notices_for`: does message `m` reach device `p` through server `sid`? `groupUsers(gid)` → its
 *  members. The rule: everyone; the server named whole; the device named; its user named; a group its user is in. */
export function msgReaches(m, p, sid, groupUsers) {
  if (m.who === "all") return true;
  const w = m.who || {};
  if ((w.servers || []).includes(sid) || (w.peers || []).includes(p.id)) return true;
  const uid = p.user_id;
  return !!uid && ((w.users || []).includes(uid) || (w.groups || []).some(g => (groupUsers(g) || []).includes(uid)));
}

/** What the snapshots say, once per render: the servers that take messages (a failover copy's row speaks for its primary's
 *  server) and, per password, the "<id>:<rev>" it confirmed — at the rev the confirming server holds. */
export function msgIndex(stats, nodes) {
  const primaryOf = {};
  for (const n of nodes || []) if (n && n.failover_of) primaryOf[n.id] = n.failover_of;
  const takes = new Set(), acked = new Map();
  for (const [nid, st] of Object.entries(stats || {})) {
    for (const r of ((st || {}).csqtt || [])) {
      const held = r && r.store && r.store.notices;
      if (!held || typeof held !== "object") continue;
      if (r.version && !csqttAtLeast26(r.version)) continue;   // a 2.6 build that did not stay up was undone to 2.5: its table stays in the store
      takes.add((primaryOf[nid] || nid) + "|" + r.iface);
      for (const [pw, e] of Object.entries(r.passwords || {})) {
        for (const id of (e && Array.isArray(e.na) ? e.na : [])) {
          if (typeof held[id] !== "number") continue;
          (acked.get(pw) || acked.set(pw, new Set()).get(pw)).add(id + ":" + held[id]);
        }
      }
    }
  }
  return { takes, acked };
}

/** One message's figures: `m` the live devices it reaches through a server that takes messages, `n` those of them that have
 *  it at its current rev, `servers` how many such servers, `off` the servers it reaches that take none (sorted ids) and
 *  `offOnly` the live devices it reaches only there. `peers` = Store.recon.peers (blocked / expired known), `pwOf(pid)` → the
 *  device's csqtt password, `serverIds` = msgServerIds. */
export function msgCounts(msg, peers, pwOf, serverIds, idx, groupUsers) {
  const known = new Set(serverIds), on = new Set(), off = new Set();
  let M = 0, N = 0, offOnly = 0;
  for (const p of peers || []) {
    const pw = pwOf(p.id);
    if (!pw) continue;
    let reach = false, taken = false;
    const sids = [];
    for (const t of p.targets || []) {
      const sid = t && t.node + "|" + t.iface;
      if (!sid || !known.has(sid) || !msgReaches(msg, p, sid, groupUsers)) continue;
      reach = true;
      if (idx.takes.has(sid)) taken = true;
      sids.push(sid);
    }
    if (!reach || p.disabled || p.expired) continue;     // a blocked or expired device is no addressee (the server counts it so)
    for (const sid of sids) (idx.takes.has(sid) ? on : off).add(sid);   // …nor are its servers (review F8)
    if (!taken) { offOnly++; continue; }
    M++;
    if (msg.id && (idx.acked.get(pw) || new Set()).has(msg.id + ":" + msg.rev)) N++;
  }
  return { m: M, n: N, servers: on.size, off: [...off].sort(), offOnly };
}

/** The text as the panel will keep it: line ends made "\n", the trailing whitespace trimmed (the server's own cleaning). The
 *  set is Rust's White_Space (swg-panel-server _RUST_WS), not JS's `\s`: that one also strips U+FEFF and lacks U+0085. */
export const msgTextClean = t => String(t || "").replace(/\r\n?/g, "\n")
  .replace(/[\t\n\v\f\r \u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/u, "");
/** Its length as the server counts it (Rust `chars().count()`, Python `len`): characters, so an emoji is one, not two. */
export const msgTextLen = t => [...t].length;
// A control character but a line end: the panel refuses it (csqtt would skip the whole message).
export const msgHasControl = t => /[\u0000-\u0009\u000b-\u001f\u007f-\u009f]/.test(t);
// Half of an emoji (a lone surrogate — with /u a whole emoji is one code point, so only a lone half matches): csqtt's JSON reader
// refuses the whole file over one, and the panel refuses it (review F1).
export const msgHasBroken = t => /[\ud800-\udfff]/u.test(t);

// ── the view ────────────────────────────────────────────────────────────────────────────────────────────────────────────

// The draft outlives a re-render, a poll and a trip to another tab (the SPA's module-level view rule)
export const msgView = { text: "", all: true, sel: EMPTY_SEL(), days: 7 };

const groupUsers = gid => (Store.group(gid) || {}).users || [];
const pwOf = pid => (((Store.roster || {}).peers || {})[pid] || {}).csqtt_password || "";
const serverIds = () => msgServerIds(Store.nodes, Store.foIds);
const csqttPeers = () => Store.recon.peers.filter(p => pwOf(p.id));
const dayLabel = n => plural(n, "day");
const untilLabel = ts => T("until {v1}", { v1: fmtDate(ts) });
// A server by its title AND its node: untitled ones are all «csqtt1» (review F11) — the picker shows the node beside it too
const serverName = sid => { const s = csqttServerOf(sid); return s ? s.name + " · " + s.sub : T("a server that no longer exists"); };

/** Is there a csqtt server on the panel at all — the Users tab's messages icon shows only then. */
export const msgShown = () => serverIds().length > 0;

function whoText(m) {
  if (m.who === "all") return T("Everyone");
  const names = whoEntries(m.who || {}).map(e => (e.k === "s" ? serverName(e.id) : whoEntryName(e)));
  return names.length > 3 ? T("{v1} and {v2} more", { v1: names.slice(0, 3).join(", "), v2: names.length - 3 }) : names.join(", ");
}

// Under the form: who will get it, and the servers that will not show it (named, never silent)
function Outlook({ c }) {
  const lines = [];
  if (c.m) lines.push(html`<div class="msg-sum"><${Ic} i="info"/><span>${T("Will get it: {v1} on {v2}.", { v1: plural(c.m, "device"), v2: plural(c.servers, "on|server") })}</span></div>`);
  else if (!c.off.length) lines.push(html`<div class="msg-sum"><${Ic} i="info"/><span>${T("Nobody to get it yet: they have no active device on a csqtt server.")}</span></div>`);
  const names = c.off.map(s => "«" + serverName(s) + "»").join(", ");
  if (c.off.length) lines.push(html`<div class="msg-sum amber"><${Ic} i="warn"/><span>${c.off.length === 1
    ? T("No messages on server {v1}: it needs csqtt 2.6.", { v1: names }) : T("No messages on servers {v1}: they need csqtt 2.6.", { v1: names })}${c.offOnly
    ? " " + T("Won't get it until then: {v1}.", { v1: plural(c.offOnly, "device") }) : ""}</span></div>`);
  return html`<${Fragment}>${lines}<//>`;
}

// The text box: the panel's own themed textarea (`ta` — the operator, 2026-12-16: «should not be white in dark mode»)
function TextField({ value, onInput }) {
  const n = msgTextLen(msgTextClean(value));
  return html`<div class="field"><label>${T("Text")}</label>
    <textarea class="ta msg-ta" rows="4" value=${value} placeholder=${T("What to tell your users")} onInput=${e => onInput(e.target.value)}></textarea>
    <div class="msg-under"><span class="hint">${T("Plain text: links in the app can't be tapped.")}</span><span class=${"msg-cnt" + (n > MSG_TEXT_MAX ? " over" : "")}>${n} / ${MSG_TEXT_MAX}</span></div>
    <div class="hint msg-old"><${Ic} i="info"/><span>${T("Only new versions of the app show it: on old ones the message won't be delivered.")}</span></div></div>`;
}

function WhoField({ all, setAll, sel, setSel }) {
  const here = csqttPeers();
  const servers = serverIds().map(id => ({ id, ...csqttServerOf(id) }));
  const devHere = e => here.filter(p => whoEntryHas(e, p.id)).length;
  return html`<div class="field"><label>${T("msg|To")}</label>
    <div class="dpsw netsw-share msg-seg" role="radiogroup" aria-label=${T("msg|To")}>${[[true, T("Everyone")], [false, T("msg|Chosen")]].map(([v, l]) => html`<button type="button" role="radio"
      aria-checked=${all === v} class=${all === v ? "on" : ""} onClick=${() => setAll(v)}>${l}</button>`)}</div>
    ${all ? null : html`<${WhoPicker} sel=${sel} setSel=${setSel} here=${here} servers=${servers} placeholder=${T("Add a server, group, person or device…")}
      cell=${e => html`<span class="netdev"><span class="netdev-n ok">${devHere(e)}</span></span>`}
      empty=${T("Choose a server, group, person or device.")}/>`}</div>`;
}

function DaysField({ days, setDays, keepTs }) {
  const opts = [...(keepTs ? [{ value: 0, label: T("as before — {v1}", { v1: untilLabel(keepTs) }) }] : []),
                ...MSG_DAYS.map(d => ({ value: d, label: dayLabel(d) }))];
  return html`<div class="field"><label>${T("Show for")}</label>
    <${Dropdown} className="selwrap msg-days" ariaLabel=${T("Show for")} value=${days} options=${opts} onChange=${v => setDays(+v)}/>
    <div class="hint">${keepTs ? T("at most 90 days from when it was first sent") : T("at most 90 days")}</div></div>`;
}

const selEmpty = s => !(s.servers.length || s.groups.length || s.users.length || s.peers.length);
const whoOf = (all, sel) => (all ? "all" : Object.fromEntries(Object.entries(sel).filter(([, v]) => v.length).map(([k, v]) => [k, [...v].sort()])));

function NewMessage({ live, idx, redraw }) {
  const v = msgView;
  const [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const set = patch => { Object.assign(v, patch); setErr(""); redraw(); };
  const text = msgTextClean(v.text);
  const c = msgCounts({ who: whoOf(v.all, v.sel), id: "" }, csqttPeers(), pwOf, serverIds(), idx, groupUsers);
  const full = live >= MSG_LIVE_MAX;
  const why = full ? T("Already 20 live messages — delete one to send a new one")
    : !text ? "" : msgTextLen(text) > MSG_TEXT_MAX ? T("The message is longer than 1000 characters")
    : msgHasControl(text) ? T("The message holds a control character (a tab, say) — only line breaks are allowed")
    : msgHasBroken(text) ? T("The message holds a broken character (half of an emoji, say) — delete it and type it again")
    : !v.all && selEmpty(v.sel) ? T("Choose a server, group, person or device.") : "";
  const send = async () => {
    setBusy(true); setErr("");
    let r = null;
    try { r = await api.messageCreate({ text, who: whoOf(v.all, v.sel), days: v.days }); } catch (e) { r = null; }
    setBusy(false);
    if (!r || !r.ok) { setErr(srvText(r) || T("The message wasn't sent.")); return; }
    Object.assign(v, { text: "", all: true, sel: EMPTY_SEL(), days: 7 });
    toast(T("Message sent. Phones get it with the nodes' next sync."), "ok"); redraw(); Store.poll();
  };
  return html`<div class="msg-card msg-form"><div class="msg-card-h">${T("New message")}</div>
    <${TextField} value=${v.text} onInput=${t => set({ text: t })}/>
    <${WhoField} all=${v.all} setAll=${a => set({ all: a })} sel=${v.sel} setSel=${f => set({ sel: typeof f === "function" ? f(v.sel) : f })}/>
    <${DaysField} days=${v.days} setDays=${d => set({ days: d })}/>
    ${v.all || !selEmpty(v.sel) ? html`<${Outlook} c=${c}/>` : null}
    ${why && (full || text) ? html`<div class="formmsg warn">${why}</div>` : null}
    ${err ? html`<div class="formmsg err">${err}</div>` : null}
    <div class="msg-act"><button class="btn btn-primary" disabled=${busy || !!why || !text} onClick=${send}><${Ic} i="msg"/> ${T("msg|Send")}</button></div>
  </div>`;
}

function MessageCard({ m, idx }) {
  const c = msgCounts(m, csqttPeers(), pwOf, serverIds(), idx, groupUsers);
  return html`<div class="msg-item">
    <div class="msg-text">${m.text}</div>
    <div class="msg-meta">${T("msg|To")}: <b>${whoText(m)}</b> · ${untilLabel(m.expires_at)} · ${c.m
      ? html`${T("delivered to {v1} of {v2}", { v1: c.n, v2: plural(c.m, "device") })}` : T("nobody on csqtt 2.6 yet")}</div>
    <div class="msg-item-act">
      <button class="btn btn-ghost btn-mini" onClick=${() => openModal(html`<${EditMessageSheet} id=${m.id}/>`)}><${Ic} i="pencil"/> ${T("Edit")}</button>
      <button class="btn btn-ghost btn-mini danger" onClick=${() => confirmDeleteMessage(m)}><${Ic} i="trash"/> ${T("Delete")}</button>
    </div></div>`;
}

export function confirmDeleteMessage(m, inSheet) {
  openConfirm({ title: T("Delete message"), confirmLabel: T("Delete"), danger: true,
    body: T("It disappears from your users' apps: at once on a connected phone, on the others at their next connection."),
    onConfirm: async () => {
      let r = null;
      try { r = await api.messageDelete({ id: m.id }); } catch (e) { r = null; }
      // only a delete that happened closes the message's window too — a failed one keeps it, and its edits
      if (r && r.ok) { closeModals(inSheet ? 2 : 1); toast(T("Message deleted."), "ok"); }
      else { closeModal(); toast(srvText(r) || T("The message wasn't deleted."), "err"); }
      Store.poll();
    } });
}

/** The Users tab's «Messages» view. `modes` = the tab's icon pair (+ this one), drawn by screen-roster.js. */
export function MessagesView({ modes }) {
  useStore();
  const [, force] = useState(0);
  const redraw = () => force(x => x + 1);
  const list = msgList(Store.roster, panelNowS());
  const idx = msgIndex(Store.stats, Store.nodes);
  return html`<div class="screen">
    <${StoreOffBanner}/>
    <div class=${"toolbar" + (isMobile() ? " mtoolbar" : "")}>${modes}<span class="grow"></span></div>
    <div class="section-title"><h2>${T("Messages")}</h2><span class="nodehint">${T("to the users of csqtt servers — in their app")}</span></div>
    ${!msgShown() ? html`<div class="empty"><b>${T("No csqtt servers")}</b>${T("Messages reach the users of csqtt 2.6 servers. This panel has none.")}</div>`
      : html`<div class="msg-cols">
        <${NewMessage} live=${list.length} idx=${idx} redraw=${redraw}/>
        <div class="msg-list">${secTitle(T("Live messages"), T("{v1} of {v2}", { v1: list.length, v2: MSG_LIVE_MAX }), false)}
          ${list.length ? list.map(m => html`<${MessageCard} key=${m.id} m=${m} idx=${idx}/>`)
            : html`<div class="msg-empty"><b>${T("No messages yet")}</b>${T("What you send shows here: to whom, until when, and how many devices already have it.")}</div>`}
        </div></div>`}
  </div>`;
}

/** Edit one message: only what is changed here is sent (a stale tab never puts its old text back); a changed text makes it new
 *  again on the phones that had it (the operator's decision for the app, 2026-12-16). */
function EditMessageSheet({ id }) {
  useStore();
  const m0 = useRef(null);
  const live = msgList(Store.roster, panelNowS()).find(x => x.id === id);
  if (m0.current === null && live) m0.current = live;
  const base = m0.current || {};
  const [text, setText] = useState(base.text || "");
  const [all, setAll] = useState(base.who === "all");
  const [sel, setSel] = useState(() => ({ ...EMPTY_SEL(), ...(base.who && base.who !== "all" ? base.who : {}) }));
  const [days, setDays] = useState(0);
  const [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const dirtyRef = useRef(false), closeRef = useRef(null);
  const clean = msgTextClean(text);
  const textChanged = clean !== base.text;
  const whoNow = whoOf(all, sel), whoChanged = JSON.stringify(whoNow) !== JSON.stringify(base.who === "all" ? "all" : whoOf(false, { ...EMPTY_SEL(), ...(base.who || {}) }));
  dirtyRef.current = textChanged || whoChanged || days !== 0;
  const idx = msgIndex(Store.stats, Store.nodes);
  const c = msgCounts(live || base, csqttPeers(), pwOf, serverIds(), idx, groupUsers);
  const cNew = msgCounts({ ...(live || base), who: whoNow }, csqttPeers(), pwOf, serverIds(), idx, groupUsers);
  const why = !clean ? T("The message has no text") : msgTextLen(clean) > MSG_TEXT_MAX ? T("The message is longer than 1000 characters")
    : msgHasControl(clean) ? T("The message holds a control character (a tab, say) — only line breaks are allowed")
    : msgHasBroken(clean) ? T("The message holds a broken character (half of an emoji, say) — delete it and type it again")
    : !all && selEmpty(sel) ? T("Choose a server, group, person or device.") : "";
  const save = async () => {
    setBusy(true); setErr("");
    let r = null;
    try { r = await api.messageUpdate({ id, ...(textChanged ? { text: clean } : {}), ...(whoChanged ? { who: whoNow } : {}), ...(days ? { days } : {}) }); } catch (e) { r = null; }
    setBusy(false);
    if (!r || !r.ok) { setErr(srvText(r) || T("The message wasn't saved.")); return; }
    dirtyRef.current = false; toast(T("Message saved."), "ok"); closeModal(); Store.poll();
  };
  if (!live) return html`<${Sheet} title=${T("Edit message")} width=${600} foot=${footRow({ onCancel: closeModal })}>
    <div class="empty"><b>${T("This message is gone — it was deleted or has expired")}</b></div><//>`;
  return html`<${Sheet} title=${T("Edit message")} width=${600} dirtyRef=${dirtyRef} closeRef=${closeRef} err=${err}
    foot=${footRow({ left: html`<button class="btn btn-ghost danger" onClick=${() => confirmDeleteMessage(live, true)}><${Ic} i="trash"/>${T("Delete")}</button>`,
      onCancel: () => (closeRef.current ? closeRef.current() : closeModal()), action: T("Save"), onAction: save,
      disabled: busy || !!why || !dirtyRef.current, title: why || "" })}>
    <${TextField} value=${text} onInput=${setText}/>
    <${WhoField} all=${all} setAll=${setAll} sel=${sel} setSel=${setSel}/>
    <${DaysField} days=${days} setDays=${setDays} keepTs=${base.expires_at}/>
    ${textChanged && c.n ? html`<div class="msg-sum"><${Ic} i="info"/><span>${T("Delivered to {v1} of {v2}. Edited, the text replaces the old one on their phones and shows as new again.", { v1: c.n, v2: plural(c.m, "device") })}</span></div>` : null}
    ${whoChanged && (all || !selEmpty(sel)) ? html`<${Outlook} c=${cNew}/>` : null}
    ${why && clean ? html`<div class="formmsg warn">${why}</div>` : null}
  <//>`;
}

