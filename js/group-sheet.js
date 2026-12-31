/* group-sheet.js — one window for everything one server has: a menu of groups, each with a line saying how it is set now, one draft and
 * one Save for all of them. On a phone (or a narrow window) the menu is the first screen and a group its own, with a way back.
 * The csqtt server's window (turn.js CsqttServerSheet) is its first user; the other interfaces and turn proxies are to follow it.
 *
 * The caller holds the draft: this only shows it. A group = {id, name, intro?, state, mark?, body}: `state` its line in the menu;
 * `mark` {edited: true} — a change not saved, {warn: "…"} — what is wrong there; `body` a function, called from the group's first
 * opening on. An opened group is then hidden, never taken down: what is typed inside its fields (a rule's text, a picker's own
 * address) lives in them, and a group nobody opened costs nothing.
 */
import { T } from "./i18n.js";
import { isMobile } from "./util.js";
import { Ic, Sheet, footRow } from "./ui.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useLayoutEffect, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);
const NARROW = "(max-width:720px)";

function useNarrow() {
  const [n, set] = useState(() => isMobile() || matchMedia(NARROW).matches);
  useEffect(() => { if (isMobile()) return;
    const q = matchMedia(NARROW), f = () => set(q.matches);
    q.addEventListener("change", f); return () => q.removeEventListener("change", f); }, []);
  return n;
}

const Mark = ({ m }) => (!m ? null : html`${m.edited ? html`<span class="gs-dot" role="img" title=${T("Not saved yet")} aria-label=${T("Not saved yet")}></span>` : null}${
  m.warn ? html`<span class="gs-warn" role="img" title=${m.warn} aria-label=${m.warn}><${Ic} i="warn"/></span>` : null}`);

/** `name`: the window's short name (a group's way back on a phone), `title` its whole head. `at` / `setAt`: the open group, null = the
 *  menu. `left`: the footer's own actions. `ro`: why nothing can be changed here — shown on top, no field and no Save works. */
export function GroupSheet({ name, title, headExtra, groups, at, setAt, left, dirty, busy, onSave, msg, ro, dirtyRef, width = 880 }) {
  const list = groups.filter(Boolean), narrow = useNarrow();
  const seen = useRef({}), root = useRef(null), closeRef = useRef(null), was = useRef(null);
  const cur = list.find(g => g.id === at) || (narrow ? null : list[0]), id = cur ? cur.id : "";
  if (cur) seen.current[id] = true;
  useEffect(() => { const first = was.current === null; was.current = id;
    if (first || !root.current) return;
    const sc = root.current.closest(".sheet-body"); sc.scrollTop = 0;                    // another group starts at its top
    if (sc.getBoundingClientRect().top < 0) sc.scrollIntoView();
    if (narrow) { const t = root.current.querySelector(id ? ".gs-p:not([hidden]) .gs-h" : ".gs-i"); if (t) t.focus(); }
  }, [id]);
  useLayoutEffect(() => { if (ro && root.current) root.current.querySelectorAll(".gs-p :is(input, select, textarea, button):not(.guard-q, .disc, .rangetabs *)").forEach(e => { e.disabled = true; }); });
  const close = () => closeRef.current();
  const save = { onCancel: close, disabled: busy || !dirty, onAction: onSave, action: T("Save") };
  const foot = html`${msg ? html`<div class=${"formmsg gs-msg " + msg.k} role=${msg.k === "err" ? "alert" : "status"}>${msg.t}</div>` : null}${
    ro ? footRow({ onCancel: close, cancelLabel: T("Close") })
    : !narrow ? footRow({ left, ...save })
    : cur ? footRow(save)
    : dirty ? footRow({ left, ...save }) : footRow({ left, onCancel: close, cancelLabel: T("Close") })}`;
  return html`<${Sheet} title=${narrow && cur ? html`<button type="button" class="gs-back" onClick=${() => setAt(null)}><${Ic} i="back"/><span>${name}</span></button>` : title}
    headExtra=${narrow && cur ? null : headExtra} width=${width} dirtyRef=${dirtyRef} closeRef=${closeRef} noGuard=${!!ro} foot=${foot}
    step=${narrow && cur ? () => setAt(null) : null}>
    <div class=${"gs" + (narrow ? " narrow" : "")} ref=${root}>
      ${narrow && cur ? null : html`<nav class="gs-nav" aria-label=${name}><div class="gs-list">${list.map(g => html`<button type="button" key=${g.id} data-g=${g.id}
        class=${"gs-i" + (g.id === id ? " on" : "")} aria-current=${g.id === id ? "true" : null} onClick=${() => setAt(g.id)}>
        <span class="gs-n">${g.name}<${Mark} m=${g.mark}/></span><span class="gs-s">${g.state}</span></button>`)}</div></nav>`}
      <div class="gs-panels">${list.map(g => (!seen.current[g.id] ? null : html`<section class="gs-p" key=${g.id} data-g=${g.id} hidden=${g.id !== id}>
        <h4 class="gs-h" tabindex="-1">${g.name}</h4>${g.intro ? html`<p class="gs-intro">${g.intro}</p>` : null}
        ${ro ? html`<div class="notice" style="margin-bottom:14px"><${Ic} i="info"/><span>${ro}</span></div>` : null}
        ${g.body()}</section>`))}</div>
    </div><//>`;
}
