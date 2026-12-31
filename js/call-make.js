/* call-make.js — «Create link» (docs/CREATE-LINKS-1814-DESIGN.md): one button with a list, in the shared pool and in a user's call links.
 *
 * A VK Teams link the panel makes itself, and it comes with the answer. A VK link and a Dion room need an account, and only a csqtt
 * server has one: the panel passes the wish on, and the link comes with a later poll. What became of a wish is the panel's to say
 * (nodes[].call_rooms: {iface: {why, vk, check, wish, uid, kind}}: `why` is Dion's, `vk` is there for a server with a VK account);
 * the browser keeps only which place is waiting for VK Teams.
 */
import { T, srvText } from "./i18n.js";
import { Store, api, bus, useStore } from "./store.js";
import { Ic, Portal, usePopup, toast } from "./ui.js";
import { KindChip, normVkLink } from "./peer-ui.js";   // a cycle (peer-ui draws the button): used only while drawing, after both have loaded
import { h, Fragment } from "preact";
import htm from "htm";

const html = htm.bind(h);
const asking = new Set();                              // the places VK Teams is being asked for: "" = the pool, else a user's id

/** The csqtt servers that can make a link, or were asked for one. A node with several names the interface too. */
export function callRooms() {
  return (Store.nodes || []).flatMap(n => { const rs = Object.entries(n.call_rooms || {});
    return rs.map(([iface, r]) => ({ ...r, node: n.id, iface, name: Store.nodeName(n.id) + (rs.length > 1 ? " · " + iface : "") })); });
}

/** Whether a csqtt server can ask VK about links now: VK rows of the pool are checked as the others are. */
export const vkChecker = () => callRooms().some(r => r.check);

/** The list's rows. A server that cannot make a link now stays in it with the reason; no server at all is one row that says what it takes. */
export function callChoices() {
  const rows = (kind, none) => {
    const l = callRooms().map(r => ({ ...r, no: kind === "vk" ? r.vk ?? "account" : r.why })).filter(r => r.no !== "version" && r.no !== "account").map(r => {
      const busy = r.wish === "making", v = { v1: r.name };
      return { kind, key: kind + "|" + r.node + "|" + r.iface, node: r.node, iface: r.iface, off: !!r.no || busy,
               label: r.no === "offline" ? T("csqtt server “{v1}” is offline", v) : r.no ? T("update the node “{v1}” first", v)
                 : busy ? (r.kind === "vk" ? T("csqtt server “{v1}” is already making a link", v) : T("csqtt server “{v1}” is already making a room", v))
                 : kind === "vk" ? T("made by the csqtt server “{v1}” with its own VK account", v) : T("made by the csqtt server “{v1}”", v) }; });
    return l.length ? l : [{ kind, key: kind, off: true, label: none }]; };
  return [{ kind: "teams", key: "teams", label: T("made by the panel, no account needed") },
          ...rows("vk", T("needs a csqtt 2.6.1 server with a VK account")), ...rows("dion", T("needs a csqtt 2.6.1 server with a Dion account"))];
}

/** What became of the links asked for this place ("" = the pool). */
export const callWishes = uid => callRooms().filter(r => r.wish && (r.uid || "") === uid);
const vkText = w => { const v = { v1: w.name };
  return w.wish === "account" ? T("The link is not created: VK did not accept the account of the server “{v1}”. Give it another one.", v)
    : w.wish === "confirm" ? T("The link is not created: VK asks to confirm the account of the server “{v1}”. Sign in to that account in a browser, confirm it and try again.", v)
    : w.wish === "no_answer" ? T("The link is not created: VK did not answer the server “{v1}”. Try again.", v)
    : w.wish === "wait" ? T("The link is not created: VK asks to wait. Try again in a few minutes.")
    : w.wish === "restarted" ? T("The link is not created: the server “{v1}” restarted. Try again.", v)
    : w.wish === "no_disk" ? T("The link is not created: the server “{v1}” cannot write to its disk.", v)
    : w.wish === "late" ? T("The server “{v1}” did not answer. If the link is created, it appears here.", v)
    : T("The link is not created: VK refused. Try again later."); };
const wishText = w => { if (w.kind === "vk") return vkText(w);
  const v = { v1: w.name };
  return w.wish === "no_answer" ? T("The room is not created: Dion did not answer the server “{v1}”. Try again.", v)
    : w.wish === "wait" ? T("The room is not created: Dion asks to wait. Try again in a minute.")
    : w.wish === "sign_in" ? T("The room is not created: the Dion sign-in has ended. Give the server “{v1}” its Dion account again.", v)
    : w.wish === "restarted" ? T("The room is not created: the server “{v1}” restarted. Try again.", v)
    : w.wish === "no_disk" ? T("The room is not created: the server “{v1}” cannot write to its disk.", v)
    : w.wish === "late" ? T("The server “{v1}” did not answer. If the room is created, it appears here.", v)
    : T("The room is not created: Dion refused. Try again later."); };

/** The panel put links at the end of a user's list while their sheet is open → the sheet's rows with those links added, or null.
 *  Unsaved edits stay; any other change of the list is not joined (the sheet's save refuses over it). */
export function rowsJoined(rows, was, now) {
  if (now.length <= was.length || was.some((u, i) => now[i] !== u)) return null;
  const have = new Set(rows.map(r => normVkLink(r.url)));
  return [...(rows.some(r => r.url.trim()) ? rows : []), ...now.slice(was.length).filter(u => !have.has(u)).map(url => ({ url }))];
}

/** Before a save that writes a user's whole list: a link being made for them may have been saved since the last poll, so look once.
 *  → [the rows, with a link that came joined, the list they stand on]; `now()` reads the list the panel holds. */
export async function rowsBeforeSave(uid, rows, was, now) {
  if (callBusy(uid) || callWishes(uid).some(w => w.wish === "late")) await Store.poll().catch(() => {});
  const cur = now(), more = rowsJoined(rows, was, cur);
  return more ? [more, cur] : [rows, was];
}

/** Whether this place waits for a link already: its button is off. */
export const callBusy = uid => asking.has(uid) || callWishes(uid).some(w => w.wish === "making");

export async function callMake(uid, c, onMade) {
  const teams = c.kind === "teams", who = uid ? { user: uid } : {};
  if (teams) { asking.add(uid); bus.emit(); }
  let r = null;
  try { r = await api.callMake({ kind: c.kind, ...who, ...(teams ? {} : { node: c.node, iface: c.iface }) }); } catch (_) { r = null; }
  if (!r || !r.ok) toast(srvText(r) || T("Couldn't create the link"), "err");
  else if (teams) { toast(T("Link created."), "ok"); if (onMade) onMade(); }
  await Store.poll().catch(() => {});                  // the new link, or «waiting» under the list
  asking.delete(uid); bus.emit();                      // only now: a save pressed on the toast still looks first (rowsBeforeSave)
}

export function CallMakeButton({ uid = "", cls = "", disabled, onMade }) {
  useStore();
  const P = usePopup({ clampW: 400 });
  const busy = callBusy(uid), rows = P.open && !busy ? callChoices() : [];
  // the button itself is the footer's child, not a wrapper: the phone lays a footer out by its buttons (m/m.css)
  return html`<${Fragment}>
    <button type="button" ref=${P.ref} class=${"btn btn-ghost callmake" + cls + (P.open ? " on" : "")} disabled=${disabled || busy} aria-haspopup="menu" aria-expanded=${P.open ? "true" : "false"}
      onKeyDown=${P.onBtnKey} onClick=${P.toggle}><${Ic} i="link"/> ${asking.has(uid) ? T("Creating…") : T("Create link")} <span class="catpick-caret">▾</span></button>
    ${P.open && P.pos && !busy ? html`<${Portal}><div ref=${P.popRef} role="menu" onKeyDown=${P.onPopKey} class=${"ddpop callmake-pop" + (P.pos.flip ? " flip" : "")}
        style=${"left:" + P.pos.left + "px;top:" + P.pos.top + "px;--ddmaxh:" + P.pos.maxh + "px"}>
      ${rows.map(c => html`<button type="button" role="menuitem" key=${c.key} class=${"ddopt" + (c.off ? " off" : "")} disabled=${c.off}
        onClick=${() => { P.close(true); callMake(uid, c, onMade); }}><${KindChip} k=${c.kind}/><span>${c.label}</span></button>`)}
      ${rows.some(c => c.kind === "vk" && !c.off) ? html`<div class="hint callmake-note">${T("VK may restrict an account that creates calls: better a separate one, not your own.")}</div>` : null}
    </div><//>` : null}
  <//>`;
}

/** Under the links: the link being waited for, or why there is none. */
export function CallMakeLine({ uid = "" }) {
  const ws = callWishes(uid);
  return ws.length ? html`<${Fragment}>${ws.map(w => w.wish === "making"
    ? html`<div class="hint callmake-line" role="status" key=${w.node + w.iface}><${KindChip} k=${w.kind || "dion"}/> ${w.kind === "vk" ? T("Waiting for a link from the server “{v1}”…", { v1: w.name }) : T("Waiting for a room from the server “{v1}”…", { v1: w.name })}</div>`
    : html`<div class="hint err callmake-line" role="status" key=${w.node + w.iface}>${wishText(w)}</div>`)}<//>` : null;
}
