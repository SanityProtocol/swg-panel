/* exitgroups.js — exit groups: several nodes under one name, chosen wherever one node is (docs/EXIT-GROUPS-1814-DESIGN.md).
 *
 * LAYER 4 (see docs/APP-JS-SPLIT-PLAN.md). Imports util / store / i18n / ui. Not a screen: the rule editor and the interface
 * sheets (routing.js), the node page and Settings ▸ Mesh all read it.
 *
 * WHO CARRIES A GROUP IS THE ENTRY NODE'S DECISION, made with the panel away too. The panel stores the list; a node reports
 * whom it uses now and who answers it (`exit_groups` on its record: {group id: {via, on, m: {member: {ok, since}}}}, `on` the
 * nodes a spread group's devices are divided over).
 */
import { T, srvText } from "./i18n.js";
import { Store, api, useStore } from "./store.js";
import { nodeStale } from "./model.js";
import { fmtWhen } from "./views.js";
import { Ic, Dropdown, Sheet, footRow, pushModal, openConfirm, closeModal, closeModals, sheetSend, useReorder, GRIP_SVG } from "./ui.js";
import { h, Fragment } from "preact";
import { useState, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);
const nodeRec = id => (Store.nodes || []).find(n => n.id === id) || null;
const names = ids => ids.map(id => Store.nodeName(id)).join(", ");

export const exitGroups = () => (Store.panelSettings || {}).exit_groups || [];
export const exitGroup = id => exitGroups().find(g => g.id === id) || null;
/** The nodes of a group that `node` can use, in order — the panel's `group_members`. */
export const groupMembers = (g, node) => ((g && g.nodes) || []).filter(id => id !== node && nodeRec(id) && !Store.isMirror(id));
/** Does this node run groups? An older one is sent a plain forward to the group's first node. */
export const groupsRunOn = node => !!(((Store.stats || {})[node] || {}).smartroute || {}).grp;

/** What `node` says about a group now → {via, by: [ids at work], down: [{id, since}]}, or null when it says nothing (no report, not reporting). */
export function groupNow(node, gid) {
  const r = ((nodeRec(node) || {}).exit_groups || {})[gid];
  if (!r || typeof r.via !== "string" || nodeStale(node)) return null;
  const m = r.m || {}, given = groupMembers(exitGroup(gid), node).filter(id => m[id]);   // one without a link here is not in the report
  return { via: r.via, first: given[0], by: !r.via ? [] : Array.isArray(r.on) && r.on.length ? r.on : [r.via], down: given.filter(id => m[id].ok === false).map(id => ({ id, since: m[id].since })) };
}
/** Not as chosen: "none" works, "spare" = in order and not on its first node, "part" = spread and without some; else "". */
const groupState = (node, gid) => {
  const now = groupNow(node, gid), g = exitGroup(gid) || {}, first = (now || {}).first;
  return exitGroup(gid) && !groupMembers(g, node).length ? "none" : !now ? "" : !now.via ? "none" : g.mode === "spread" ? (now.down.length ? "part" : "") : g.mode !== "fastest" && now.via !== first && now.down.some(d => d.id === first) ? "spare" : "";
};
/** The nodes a rule or a forward leaves by NOW: a group's, else the one it names. */
export const exitPeersNow = (node, peer, gid) => { const now = gid && groupNow(node, gid); return now ? now.by : [peer || ""]; };
/** What «none works» does on this node: the panel's own word while nobody works (`none`), else what it would: "as if there were no
 *  group" stops it too where the node's own default rules end in Block, or in another group that blocks and has nobody. `gone`: a
 *  node that is about to be removed. */
export const groupBlocks = (g, node, gone) => {
  const r = !gone && ((nodeRec(node) || {}).exit_groups || {})[g.id];
  if (r && r.none) return r.none === "block";
  const all = ((nodeRec(node) || {}).default_routing || []).find(r => r && r.category === "all" && r.enabled !== false) || {};
  const x = all.action === "exit" && all.group !== g.id && exitGroup(all.group);
  const now = x && groupNow(node, x.id);
  return g.none !== "own" || all.action === "block" || !!x && x.none !== "own" && (!groupMembers(x, node).some(id => id !== gone) || !!now && !now.via);
};

const modeLine = g => { const v1 = names((g.nodes || []).filter(nodeRec)); return !v1 ? T("no nodes in it") : g.mode === "spread" ? T("evenly: {v1}", { v1 }) : g.mode === "fastest" ? T("the fastest: {v1}", { v1 }) : T("in order: {v1}", { v1 }); };

/** The destination lists' section. `prefix` "grp|"; `held` the value the control holds; `more` adds "New group…". A node that
 *  cannot run groups shows them refused, with what to do. */
export function groupOptions(node, held, more) {
  const gs = exitGroups(), hid = String(held || "").startsWith("grp|") ? held.slice(4) : "";
  const others = (Store.nodes || []).filter(n => n.id !== node && !Store.isMirror(n.id));
  if (!gs.length && !hid && others.length < 2) return [];
  const old = !groupsRunOn(node) ? { className: "dim", refuse: !(Store.stats || {})[node]
    ? T("{v1} hasn't reported to this panel yet. Try again once it's online.", { v1: Store.nodeName(node) })
    : T("Update {v1} to choose exit groups on it.", { v1: Store.nodeName(node) }) } : {};
  const items = gs.map(g => {
    const st = groupState(node, g.id), now = st && groupNow(node, g.id);
    const fast = !st && g.mode === "fastest" && groupNow(node, g.id);        // …the fastest has no order to read it from: said always
    return { value: "grp|" + g.id, ...old, label: html`${g.name}<span class="eg-sm">${modeLine(g)}</span>${st ? html`<span class="eg-now">→ ${
      st === "none" ? T("none works") : T("now {v1}", { v1: names(now.by) })}</span>` : fast ? html`<span class="eg-sm">→ ${T("now {v1}", { v1: names(fast.by) })}</span>` : null}` };
  });
  if (hid && !exitGroup(hid)) items.push({ value: held, className: "bad", label: T("An exit group that is no longer here"),
    refuse: T("Choose another destination.") });
  if (more && groupsRunOn(node)) items.push({ value: "grp+", label: T("New group…") });
  return items.length ? [{ group: T("Exit groups"), items }] : [];
}
export const NEW_GROUP = "grp+";
export const openNewGroup = then => pushModal(html`<${ExitGroupSheet} onSaved=${then}/>`);

/** One line under a rule or an interface whose group does not run as chosen, or null. */
export function GroupNote({ node, gid }) {
  const g = exitGroup(gid), st = groupState(node, gid);
  if (!g) return null;
  if (!groupMembers(g, node).length) return html`<div class="hint rrnote warnish">${!groupBlocks(g, node)
    ? T("No other node is in this group: its traffic leaves as if there were no group.") : T("No other node is in this group: its traffic is stopped.")}</div>`;
  if (!st) return null;
  const now = groupNow(node, gid), first = now.first, d = now.down.find(x => x.id === first);
  return html`<div class="hint rrnote warnish">${st === "part"
    ? T("No answer from {v1}. Its devices go through the other nodes, and come back by themselves once it has worked for 5 minutes.", { v1: names(now.down.map(x => x.id)) })
    : st === "spare"
    ? (d && d.since ? T("{v1} has not answered since {when}. The traffic goes back to it by itself once it has worked for 5 minutes.", { v1: Store.nodeName(first), when: fmtWhen(d.since) })
                    : T("{v1} does not answer. The traffic goes back to it by itself once it has worked for 5 minutes.", { v1: Store.nodeName(first) }))
    : !groupBlocks(g, node) ? T("No node of this group answers: its traffic leaves as if there were no group.")
    : T("No node of this group answers: its traffic is stopped until one does.")}</div>`;
}

/** The interface card's badge for a whole interface on a group. */
export function groupBadge(node, gid) {
  const g = exitGroup(gid), st = groupState(node, gid), now = groupNow(node, gid);
  if (!g) return null;
  const via = (now || {}).via || "", by = (now || {}).by || [];
  return html`<span class=${"egb egb-fwd" + (st ? " eg-warn" : "")} style=${!st && by.length === 1 ? "color:" + Store.nodeColor(via) : ""}
    title=${T("Exit group {v1}", { v1: g.name }) + " · " + modeLine(g)}><${Ic} i=${st ? "warn" : "server"}/>${g.name}${
    via ? " → " + names(by.slice(0, 2)) + (by.length > 2 ? " +" + (by.length - 2) : "") : st === "none" ? " → " + T("none works") : ""}</span>`;
}

/** Where a group is used: [{node, what: [names]}] — the panel's `group_uses`, read from what this page already holds. */
export function groupUses(gid) {
  const has = o => !!o && ((o.egress_mode === "forward" && o.egress_group === gid) || (o.routing || []).some(r => r && r.group === gid));
  return (Store.nodes || []).filter(n => !Store.isMirror(n.id)).map(n => ({ node: n.id, what: [
    ...((n.default_routing || []).some(r => r && r.group === gid) ? [T("default exit")] : []),
    ...[Store.describe[n.id], n.wdtt_cfg, n.csqtt_cfg].flatMap(m => Object.keys(m || {}).filter(k => !(m[k] || {}).system && has(m[k]))),
  ] })).filter(u => u.what.length);
}
const usesLine = us => us.map(u => T("{node} ({what})", { node: Store.nodeName(u.node), what: [...new Set(u.what)].join(", ") })).join(", ");

/** What is different about a node as a way out: how it sends traffic on by default. */
function wayOut(n) {
  if (Array.isArray(n.default_routing) && n.default_routing.length) return T("leaves by its own default rules");
  const x = (n.exits || []).find(e => String(e.id) === String(n.default_exit || ""));
  return x && x.enabled !== false ? T("leaves through {v1}", { v1: x.label || x.device }) : T("leaves by its own address");
}
/** …and how it is doing for the nodes that use the group. */
function memberSays(n, gid) {
  const rows = gid ? (Store.nodes || []).filter(x => x.id !== n.id).map(x => [x.id, groupNow(x.id, gid)]).filter(([, r]) => r) : [];
  const no = rows.filter(([, r]) => r.down.some(d => d.id === n.id)).map(([id]) => id);
  if (no.length) return { bad: true, text: T("does not answer {v1}", { v1: names(no) }) };
  const by = rows.filter(([, r]) => r.by.includes(n.id)).map(([id]) => id);
  return { text: wayOut(n) + (by.length ? " · " + T("works now for {v1}", { v1: names(by) }) : "") };
}

const MODES = () => [["order", T("In order"), T("The first node that works, from the top, carries everything. If it stops answering, the traffic moves to the next one within about a minute, and goes back once the first has worked for 5 minutes. Open connections break at each move.")],
  ["spread", T("Evenly"), T("All of them work at once, and each device has its own node. One person's phone and laptop may show sites different addresses. If a node stops answering, only its devices move to the others within about a minute, and come back once it has worked for 5 minutes.")],
  ["fastest", T("The fastest"), T("One node carries everything: the one with the least delay and loss on the way to it. The way from it to the sites is not measured. It changes rarely, only for a node that has been clearly better for 10 minutes, because open connections break at each change. If it stops answering, the next best takes over within about a minute.")]];

export function ExitGroupSheet({ group, onSaved }) {
  useStore();
  const g0 = group || { id: "", name: "", mode: "order", nodes: [], none: "block" };
  const [name, setName] = useState(g0.name), [ids, setIds] = useState(() => (g0.nodes || []).filter(nodeRec));
  const [mode, setMode] = useState(g0.mode), [none, setNone] = useState(g0.none);
  const [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const first = useRef(JSON.stringify([name, ids, mode, none])), dirtyRef = useRef(false), closeRef = useRef(null), cleanRef = useRef(null);
  const changed = JSON.stringify([name, ids, mode, none]) !== first.current;
  dirtyRef.current = changed;
  const rs = useReorder(ids, setIds, "y", { container: ".eg-list", card: ".eg-row" });
  const move = (i, d) => { const a = [...ids]; [a[i], a[i + d]] = [a[i + d], a[i]]; setIds(a); };
  const left = (Store.nodes || []).filter(n => !Store.isMirror(n.id) && !ids.includes(n.id));
  const uses = g0.id ? groupUses(g0.id) : [], ranked = mode === "order";     // evenly, the fastest: no node is before another
  const why = !name.trim() ? T("Give the group a name") : !ids.length ? T("Add at least one node") : "";
  const call = async (body, then) => {
    const r = await sheetSend(() => api.exitGroup(body), setErr, setBusy);
    if (!r.ok) {                                          // …a delete refused names every place, also one this page does not hold
      if (Array.isArray(r.uses) && r.uses.length) setErr(srvText(r) + ": " + usesLine(r.uses.map(u => ({ node: u.node, what: [u.kind === "default" ? T("default exit") : u.name] }))));
      return;
    }
    const gs = exitGroups().filter(g => g.id !== (body.delete || (r.group || {}).id));
    Store.panelSettings = { ...(Store.panelSettings || {}), exit_groups: body.delete ? gs : exitGroups().some(g => g.id === r.group.id)
      ? exitGroups().map(g => g.id === r.group.id ? r.group : g) : [...gs, r.group] };   // shown now; the next answer replaces it
    dirtyRef.current = false; if (cleanRef.current) cleanRef.current();
    if (body.delete) closeModals(2); else closeModal();   // the question and the window under it
    if (then) then(r.group);
    Store.poll().catch(() => {});
  };
  // what was not touched here goes as it is stored now: another tab may have changed it since this window opened
  const save = () => { const [n0, i0, m0, o0] = JSON.parse(first.current), now = (g0.id && exitGroup(g0.id)) || g0;
    return call({ group: { ...(g0.id ? { id: g0.id } : {}), name: name === n0 ? now.name : name.trim(), mode: mode === m0 ? now.mode : mode,
      nodes: JSON.stringify(ids) === JSON.stringify(i0) ? now.nodes : ids, none: none === o0 ? now.none : none } }, onSaved && (g => onSaved(g.id))); };
  const del = () => openConfirm({ title: T("Delete the group {v1}?", { v1: g0.name }), danger: true, confirmLabel: T("Delete"),
    body: T("Nothing uses it. The nodes in it stay as they are."), onConfirm: () => call({ delete: g0.id }) });
  const pick = (cur, set, opts) => html`<div class="eg-pick" role="radiogroup">${opts.map(([v, l, d]) => html`<button type="button" role="radio" key=${v}
    aria-checked=${cur === v} class=${cur === v ? "on" : ""} onClick=${() => set(v)}><span class="eg-r"></span><b>${l}</b><small>${d}</small></button>`)}</div>`;
  return html`<${Sheet} title=${g0.id ? T("Exit group") : T("New exit group")} width=${640} dirtyRef=${dirtyRef} closeRef=${closeRef} cleanRef=${cleanRef} err=${err}
      foot=${footRow({ left: g0.id ? html`<button class="btn btn-danger" disabled=${busy || uses.length > 0} title=${uses.length ? T("Choose another way out there first") : ""} onClick=${del}>${T("Delete")}</button>` : null,
        onCancel: () => (closeRef.current ? closeRef.current() : closeModal()), action: T("Save"), onAction: save, disabled: busy || !!why || !changed, title: why || (changed ? "" : T("No changes to save")) })}>
    <div class="field"><label for="eg-name">${T("Name")}</label>
      <input id="eg-name" value=${name} maxlength="40" autocomplete="off" spellcheck="false" onInput=${e => setName(e.target.value)}/></div>
    <div class="field"><label>${T("Nodes")}</label>
      ${ids.length ? html`<div class="eg-list" ...${rs.container()}>${ids.map((id, i) => { const n = nodeRec(id) || { id }, s = memberSays(n, g0.id), it = rs.item(id);
        return html`<div key=${id} class=${"eg-row" + it.cls} data-rid=${it.rid}>
          ${ranked ? html`<span class="drag-grip" title=${T("Drag to reorder")} ...${rs.grip(id)} dangerouslySetInnerHTML=${{ __html: GRIP_SVG }}></span>
          <span class="eg-n">${i + 1}</span>` : null}<span class="ndot" style=${"--c:" + Store.nodeColor(id)}></span><b class="eg-nm">${Store.nodeName(id)}</b>
          <span class=${"eg-say" + (s.bad ? " no" : "")}>${s.text}</span>
          <span class="eg-mv">${ranked ? html`<button type="button" class="xbtn" disabled=${!i} title=${T("Move up")} aria-label=${T("Move up")} onClick=${() => move(i, -1)}>↑</button>
          <button type="button" class="xbtn" disabled=${i === ids.length - 1} title=${T("Move down")} aria-label=${T("Move down")} onClick=${() => move(i, 1)}>↓</button>` : null}
          <button type="button" class="xbtn" title=${T("Remove from the group")} aria-label=${T("Remove from the group")} onClick=${() => setIds(ids.filter(x => x !== id))}><${Ic} i="x"/></button></span>
        </div>`; })}</div>` : null}
      ${left.length ? html`<div class="eg-add"><${Dropdown} value="" placeholder=${T("Add a node")} ariaLabel=${T("Add a node")} onChange=${v => setIds([...ids, v])}
        options=${left.map(n => ({ value: n.id, label: n.name }))}/></div>` : null}
      <div class="hint">${T("Only these nodes. A new node never joins by itself.")}</div></div>
    <div class="field"><label>${T("How a node is chosen")}</label>${pick(mode, setMode, MODES())}</div>
    <div class="field"><label>${T("If none works")}</label>${pick(none, setNone, [
      ["block", T("Block"), T("The group's traffic stops until one of its nodes works again.")],
      ["own", T("As if there were no group"), T("The traffic takes the default exit of the node the device is connected to. If none is set, it leaves by the node's own address.")]])}</div>
    ${uses.length ? html`<div class="field"><div class="hint">${T("Used by {v1}. A change here applies to all of them.", { v1: usesLine(uses) })}</div></div>` : null}
  <//>`;
}

/** Settings ▸ Mesh: every group of the fleet, with who uses it. */
export function ExitGroupsCard() {
  useStore();
  const gs = exitGroups();
  return html`<div class="card eg-card">
    <div class="seclabel" style="margin-top:0">${T("Exit groups")}</div>
    <p class="hint" style="margin:0 0 10px">${T("Several nodes under one name. If one stops working, the traffic moves to another by itself. A group is chosen wherever a node is: in a rule, for an interface, in a node's default exit.")}</p>
    ${gs.length ? html`<div class="eg-list">${gs.map(g => { const us = groupUses(g.id); return html`<div class="eg-row" key=${g.id}><b>${g.name}</b>
      <span class="eg-say">${modeLine(g)}. ${us.length ? T("Used by {v1}.", { v1: us.map(u => Store.nodeName(u.node)).join(", ") }) : T("Not used yet.")}</span>
      <button class="btn btn-ghost btn-mini" onClick=${() => pushModal(html`<${ExitGroupSheet} group=${g}/>`)}>${T("Edit")}</button></div>`; })}</div>` : null}
    <button class="btn btn-mini" style="margin-top:10px" onClick=${() => openNewGroup()}><${Ic} i="plus"/> ${T("New group")}</button>
  </div>`;
}
