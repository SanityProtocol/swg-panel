/* mrtt-calls.js — MRTT calls from the server (docs/STATE.md mrtt_srv, mrtt_calls): who gets them, the node's setup, one device's switch.
 *
 * An MRTT device makes its own call unless the server gives it one. The panel resolves who does (nodes[].mrtt_srv.out, per device:
 * {iface: [calls, from, group id], "": the server its link's grant is for}); the browser keeps no copy of that order. A changed
 * answer is a changed link, and the MRTT app takes a changed link for a new profile its user must choose again — so the panel
 * refuses a save that moves devices (mrtt_calls_move, with the count) and mcSend asks before it sends the save again.
 */
import { T, Trich, plural, srvText } from "./i18n.js";
import { ago } from "./util.js";
import { Store, api, bus, useStore } from "./store.js";
import { foRoWhy } from "./model.js";
import { Ic, Sheet, Dropdown, ConfirmSheet, pushModal, closeModal, toast, copy, sheetSend, footRow } from "./ui.js";
import { WhoPicker, peersOn, whoCount } from "./routing.js";
import { canonWho } from "./rulerows.js";
import { CsqttAccounts } from "./csqtt-guard.js";
import { ArExceptions } from "./turn.js";
import { h, Fragment } from "preact";
import { useState, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

const nodeOf = id => (Store.nodes || []).find(n => n.id === id) || {};
export const mcView = node => nodeOf(node).mrtt_srv || null;
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);     // a reason standing alone starts a sentence; the panel's follow «calls from the server: »
const word = c => (c === "server" ? T("From the server") : T("Own calls"));

// ── the question before a save that moves devices ──
const names = d => { const n = d.names || [], all = (d.to || 0) + (d.off || 0) + (d.cut || 0);
  return n.join("; ") + (all > n.length ? " " + T("and {n} more", { n: all - n.length }) : ""); };
function MoveBody({ d, what }) {
  const stop = what === "remove" || what === "account";
  return html`<div class="mc-move">
    ${d.cut ? html`<p>${T("Stop connecting until they take the new link: {devices}.", { devices: plural(d.cut, "device") })}</p>` : null}
    ${d.to ? html`<p>${T("Switch to calls from the server: {devices}.", { devices: plural(d.to, "device") })}</p>` : null}
    ${d.off ? html`<p>${stop ? T("Stop connecting: {devices}.", { devices: plural(d.off, "device") })
      : T("Go back to their own calls: {devices}.", { devices: plural(d.off, "device") })}</p>` : null}
    <p class="mc-names">${names(d)}</p>
    <p>${what === "account" ? T("They connect again once you give another account here.")
      : what === "remove" ? T("Each of these people opens the subscription page again, adds the new MRTT link to the app and picks the new profile, or chooses “Свой аккаунт” in the app's settings under “Транспорт”.")
      : T("Each of these people opens the subscription page again, adds the new MRTT link to the app and picks the new profile; the old one can be deleted.")}
      ${stop || d.cut ? null : html` ${T("Until then they stay on the calls they have now.")}`}</p>
    ${what === "remove" ? html`<p>${T("To cut nobody off, first switch these devices to their own calls and turn this off later.")}</p>` : null}
  </div>`;
}
/** Send a save; when the panel says it moves devices, ask, and send it again confirmed. Resolves as the call does; a «no» is
 *  {ok: false, cancelled: true}, with words for a sheet's message line. */
export async function mcSend(call, body, what) {
  const r = await call(body);
  if (!r || r.code !== "mrtt_calls_move") return r;
  const yes = await new Promise(done => pushModal(html`<${ConfirmSheet} warn=${true} danger=${what === "remove" || what === "account"}
    title=${what === "remove" ? T("Turn off calls from the server?") : what === "account" ? T("Remove the server's VK account?") : T("Save the change?")} body=${html`<${MoveBody} d=${r.data || {}} what=${what}/>`}
    confirmLabel=${what === "remove" ? T("Turn off") : what === "account" ? T("Remove") : T("Save")} onConfirm=${() => { done(true); }} back=${() => { done(false); closeModal(); }}/>`));
  return yes ? call({ ...body, confirm_calls: true }) : { ok: false, cancelled: true, error: T("Nothing was changed.") };
}

// ── who gets them: the MRTT server's «Calls» ──
export const mcInit = (cfg, id) => { const m = (cfg && cfg.mrtt_calls) || {};
  return { def: m.def === "server" ? "server" : "own", except: (Array.isArray(m.except) ? m.except : []).map(e => ({ ...e, _id: id() })) }; };
export const mcBody = v => ({ def: v.def, except: v.except.map(({ who, calls }) => ({ who, calls })) });
export const mcSummary = v => html`${word(v.def)}${v.except.length ? html`<span class="faint"> + ${plural(v.except.length, "exception")}</span>` : null}`;
const Seg = ({ value, onChange, disabled, label }) => html`<div class="dpsw netsw-share" role="radiogroup" aria-label=${label}>${["own", "server"].map(k => html`<button type="button" role="radio"
  aria-checked=${value === k} class=${value === k ? "on" : ""} disabled=${disabled && value !== k} onClick=${() => onChange(k)}>${word(k)}</button>`)}</div>`;

function ExceptionSheet({ node, iface, entry, onApply }) {
  useStore();
  const [sel, setSel] = useState(() => canonWho((entry || {}).who || {}));
  const [calls, setCalls] = useState((entry || {}).calls || "server");
  const dirtyRef = useRef(false), closeRef = useRef(null), cleanRef = useRef(null), base = useRef(null);
  const out = { who: Object.fromEntries(["users", "groups", "peers"].filter(k => (sel[k] || []).length).map(k => [k, sel[k]])), calls };
  const key = JSON.stringify(out);
  if (base.current === null) base.current = key;
  dirtyRef.current = key !== base.current;
  const here = peersOn(node, iface), empty = !whoCount(sel);
  const cell = e => { const m = e.k === "g" ? (Store.group(e.id) || {}).users || [] : null;
    const n = here.filter(p => e.k === "p" ? p.id === e.id : e.k === "u" ? p.user_id === e.id : !!p.user_id && m.includes(p.user_id)).length;
    return html`<span class=${"netdev" + (n ? "" : " none")}>${n ? html`<span class="netdev-n ok">${n}</span>` : T("no device here")}</span>`; };
  const apply = () => { if (empty) return; onApply(out); dirtyRef.current = false; if (cleanRef.current) cleanRef.current(); closeModal(); };
  return html`<${Sheet} title=${entry ? T("Edit exception") : T("Add exception")} width=${680} dirtyRef=${dirtyRef} closeRef=${closeRef} cleanRef=${cleanRef}
    foot=${footRow({ onCancel: () => (closeRef.current ? closeRef.current() : closeModal()), onAction: apply, action: T("Apply"), disabled: empty,
                     title: empty ? T("Choose at least one person, group or device.") : "" })}>
    <div class="field"><label>${T("For whom")}</label>
      <${WhoPicker} sel=${sel} setSel=${setSel} here=${here} cell=${cell} onTyped=${() => { if (cleanRef.current) cleanRef.current(); }} empty=${T("Choose at least one person, group or device.")}/></div>
    <div class="field"><label>${T("Calls")}</label><${Seg} value=${calls} onChange=${setCalls} label=${T("Calls")}/></div>
  <//>`;
}

export function McFields({ node, iface, value, onChange }) {
  const v = mcView(node) || {}, live = !!v.live, why = Object.values(v.why || {})[0];
  const state = !v.can ? { tone: "", icon: "info", text: T("Update this node first: its version cannot give calls yet.") }
    : !v.domain ? { tone: "", icon: "info", text: T("Not set up on this node") }
    : why ? { tone: live ? "err" : "run", icon: live ? "warn" : "clock", text: cap(srvText(why)) }
    : v.wait ? { tone: "run", icon: "clock", text: cap(srvText(v.wait)) }
    : live ? { tone: "ok", icon: "check", text: T("Ready on this node") } : { tone: "run", icon: "clock", text: T("Being checked…") };
  const rule = e => word(e.calls);
  return html`<div class="field"><label>${T("Calls from the server")}</label>
      <div class=${"ro-field ro-act acct-state " + state.tone}><${Ic} i=${state.icon}/><span class="ro-note">${state.text}</span>
        ${v.can || v.domain ? html`<button type="button" class="btn btn-ghost btn-mini" onClick=${() => pushModal(html`<${McSetupSheet} node=${node}/>`)}>${v.domain ? T("Setup") : T("Set up…")}</button>` : null}</div>
      <div class="hint">${T("An MRTT app makes its own VK call to connect. With this the server makes it, with a VK account of its own, so the phone needs neither VK's site nor a sign-in there; it must still reach VK's call servers. You need a name in a domain you own and a separate VK account.")}</div></div>
    ${live || value.def === "server" || value.except.length ? html`<div class="field"><label>${T("For everyone on this server")}</label>
      <${Seg} value=${value.def} onChange=${def => onChange({ ...value, def })} disabled=${!live} label=${T("For everyone on this server")}/>
      <div class="hint">${T("Except the people below.")}</div></div>
    <${ArExceptions} node=${node} iface=${iface} value=${value.except} onChange=${except => onChange({ ...value, except })} rule=${rule} sheet=${ExceptionSheet}
      hint=${T("A device's exception beats its user's, and a user's beats a group's; a person in two groups gets the upper one.")}/>` : null}`;
}

// ── the node's setup ──
const Row = ({ ok, why, wait, text }) => { const tone = ok ? "ok" : why ? "err" : "run";
  return html`<div class=${"ro-field ro-act acct-state " + tone}><${Ic} i=${ok ? "check" : why ? "warn" : "clock"}/><span class="ro-note">${ok ? text : why ? cap(srvText(why)) : wait}</span></div>`; };
const acctLine = (v, pend) => pend === "give" ? { tone: "run", icon: "clock", text: T("Being handed to the server…") }
  : pend === "remove" ? { tone: "run", icon: "clock", text: T("Being removed on the server…") }
  : (v.why || {}).vk ? { tone: v.acct ? "err" : "", icon: v.acct ? "warn" : "info", text: cap(srvText(v.why.vk)) }
  : v.note ? { tone: "warn", icon: "warn", text: cap(srvText(v.note)) }
  : v.acct ? { tone: v.ok.vk ? "ok" : "run", icon: v.ok.vk ? "check" : "clock", text: v.ok.vk ? T("Signed in, VK gives calls") : T("Signed in, being checked…") }
  : { tone: "", icon: "info", text: T("None yet") };
const Account = ({ node, v, label, hint }) => html`<${CsqttAccounts} node=${node} iface=".calls" only="vk" how="mrtt" label=${label} acct=${{ state: v.acct ? "ok" : "none" }}
  line=${(a, p) => acctLine(v, p)} post=${b => mcSend(x => api.mrttCallsAccount(x), b, "account")}
  hint=${hint || T("A separate account, not your own: VK may close it. Kept on the node, encrypted; the panel keeps none of it.")}/>`;

export function McSetupSheet({ node }) {
  useStore();
  const v = mcView(node) || {}, nm = Store.nodeName(node);
  const [dom, setDom] = useState(v.domain || "");
  const [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  const cleanRef = useRef(null), closeRef = useRef(null);
  const fo = (Store.nodes || []).find(n => n.failover_of === node && (n.mrtt_srv || {}).domain);
  const clean = dom.trim().toLowerCase().replace(/\.$/, ""), changed = !v.live && !!clean && clean !== (v.domain || "");
  const ro = foRoWhy(node), bridge = nodeOf(node).kind === "docker" && nodeOf(node).net_mode === "bridge";
  const why = v.why || {};
  const send = async (body, what, ok) => {
    const r = await sheetSend(() => mcSend(b => api.mrttCalls(b), { node, ...body }, what), setErr, setBusy);
    if (r.ok) { if (cleanRef.current && body.domain) cleanRef.current(); toast(ok, "ok"); Store.poll().catch(() => {}); bus.emit(); }
    return r;
  };
  const save = () => send({ domain: clean }, "", v.domain ? T("The new name is being checked.") : T("Saved. Now the record and the VK account."));
  const off = async () => { const r = await send({ remove: true }, "remove", T("Calls from the server are turned off.")); if (r.ok) closeModal(); };
  return html`<${Sheet} title=${T("Calls from the server · {v1}", { v1: nm })} width=${600} cleanRef=${cleanRef} closeRef=${closeRef}
    foot=${html`<${Fragment}>${v.domain && !ro ? html`<button class="btn btn-danger" disabled=${busy} onClick=${off}>${T("Turn off")}</button>` : null}<span class="grow"></span>
      ${v.domain ? html`<button class="btn btn-ghost" disabled=${busy || v.checking || !!ro} onClick=${() => send({ check: true }, "", T("The node checks now."))}>${v.checking ? T("Being checked…") : T("Check now")}</button>` : null}
      <button class="btn btn-ghost btn-dismiss" onClick=${() => (closeRef.current ? closeRef.current() : closeModal())}>${T("Close")}</button>
      ${changed && !ro ? html`<button class="btn btn-primary" disabled=${busy} onClick=${save}>${T("Save")}</button>` : null}<//>`}>
    ${ro ? html`<div class="notice"><${Ic} i="info"/><span>${ro}</span></div>` : null}
    ${v.live && v.n && Object.keys(why).length ? html`<div class="notice danger"><${Ic} i="warn"/><span>${T("Cannot connect until this is fixed: {devices}.", { devices: plural(v.n, "device") })}</span></div>` : null}
    <div class="field"><label>${T("Name for the calls")}</label>
      <input value=${v.live || dom} disabled=${!!ro || !!v.live} placeholder="t.example.com" autocomplete="off" spellcheck="false" autocapitalize="off" onInput=${e => { setDom(e.target.value); setErr(""); }}
        onKeyDown=${e => { if (e.key === "Enter" && changed && !busy && !ro) { e.preventDefault(); save(); } }}/>
      <div class="hint">${v.domain && !changed ? T("Add this where the domain is managed:") : T("A name inside a domain you own, used for nothing else. After you save it, the panel shows the record to add.")}</div>
      ${v.domain && !changed ? (v.records || []).map(([n, t, x]) => html`<div class="ro-field ro-act mc-rec"><span class="ro-note mono"><b>${n}</b> <span class="faint">${t}</span> ${x || T("the server's public address")}</span>
        ${x ? html`<button type="button" class="btn btn-ghost btn-mini" onClick=${() => copy(x, T("Copied"))}><${Ic} i="copy"/> ${T("Copy")}</button>` : null}</div>`) : null}
      ${v.live ? html`<div class="hint">${T("The links already given carry this name, so it stays. For another one turn this off and set it up again.")}</div>` : null}</div>
    ${bridge && v.domain ? html`<div class="notice warn"><${Ic} i="warn"/><span>${Trich("This docker node uses `bridge` networking — publish port 53 in the node's `docker-compose.yml` ({ports}) and `up -d`, or no question reaches it.", { ports: 'ports: "53:53/udp", "53:53/tcp"' })}</span></div>` : null}
    ${v.domain ? html`<${Account} node=${node} v=${v} label=${T("VK account")}/>
    ${fo ? html`<${Account} node=${fo.id} v=${fo.mrtt_srv} label=${T("VK account of the failover node {v1}", { v1: Store.nodeName(fo.id) })}
      hint=${T("Its own account, another one: one sign-in works on one server. Without it these devices cannot connect after a switch to that node.")}/>` : null}
    <div class="field"><label>${T("Checks")}</label><div class="mc-rows">
      ${why.node ? html`<${Row} why=${why.node}/>` : v.wait ? html`<${Row} wait=${cap(srvText(v.wait))}/>` : null}
      <${Row} ok=${v.ok.port} why=${why.port} wait=${T("Port 53: not checked yet")} text=${T("The DNS tunnel runs on port 53")}/>
      <${Row} ok=${v.ok.arr} why=${why.dns} wait=${T("The record: not checked yet")} text=${T("The record leads here, and questions arrive")}/>
      <${Row} ok=${v.ok.vk} why=${why.vk} wait=${T("VK: not checked yet")} text=${T("VK gives calls")}/></div>
      <div class="hint">${v.live ? "" : T("Devices can use it as soon as every check is green.") + " "}${v.at ? T("Checked {v1}.", { v1: ago(v.at) }) : ""}</div></div>` : null}
    ${err ? html`<div class="formmsg err">${err}</div>` : null}
  <//>`;
}

// ── the Overview's line: devices that cannot connect, or that could not after a switch ──
export const mcIssues = sel => (Store.nodes || []).filter(n => { const v = n.mrtt_srv; return !n.work && (!sel || sel.has(n.failover_of || n.id)) && v && v.live && v.n && Object.keys(v.why || {}).length; })
  .map(n => { const v = n.mrtt_srv, y = Object.values(v.why)[0], w = cap(srvText(y));      // the key: what it says and for how many (screen-overview.js ATTN_KEY)
    return { id: n.failover_of || n.id, key: "mc" + n.id + ":" + (y.error_key || y.error) + ":" + v.n, sev: n.failover_of ? "warn" : "critical", name: T("{v1}: calls from the server", { v1: Store.nodeName(n.id) }),
      msg: n.failover_of ? T("{v1}. After a switch to this node these cannot connect: {devices}", { v1: w, devices: plural(v.n, "device") })
        : T("{v1}. Cannot connect: {devices}", { v1: w, devices: plural(v.n, "device") }) }; });

// ── one device's switch, on its MRTT card ──
export function McDeviceField({ peer, t }) {
  const v = mcView(t.node) || {}, o = (v.out || {})[peer.id], a = o && o[t.iface];
  const [busy, setBusy] = useState(false);
  if (!v.live || !a) return null;
  const [calls, from, gid] = a, own = from === "device";
  const by = from === "user" ? T("Set for the user, in the server's exceptions.") : from === "group" ? T("Set for the group {v1}, in the server's exceptions.", { v1: (Store.group(gid) || {}).name || "?" }) : "";
  const change = async x => { if (busy || x === (own ? calls : "")) return;
    const r = await sheetSend(() => mcSend(b => api.mrttCallsDevice(b), { node: t.node, iface: t.iface, peer: peer.id, calls: x }), null, setBusy);
    if (r.ok) toast(T("Saved. The link of this device follows."), "ok"); else if (!r.cancelled) toast(srvText(r) || T("save failed"), "err");
    Store.poll().catch(() => {}); };
  const ro = foRoWhy(t.node), other = calls === "server" && o[""] !== t.iface;
  return html`<div class="field mc-dev"><label>${T("Calls")}</label>
    <${Dropdown} value=${own ? calls : ""} disabled=${busy || !!ro} onChange=${change} ariaLabel=${T("Calls")} options=${[
      { value: "", label: own ? T("As the server says") : T("As the server says (now: {v1})", { v1: word(calls).toLowerCase() }) },
      { value: "own", label: T("Own calls") }, { value: "server", label: T("From the server") }]}/>
    ${by ? html`<div class="hint">${by}</div>` : null}
    ${other ? html`<div class="hint">${T("This device gets them on {v1}: one MRTT server of a node can give a device its calls.", { v1: o[""] })}</div>` : null}</div>`;
}
