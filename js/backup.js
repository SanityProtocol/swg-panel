/* backup.js — Settings → Backup: one file with everything the panel knows, and the copies the panel makes every night.
 *
 *   GET  /api/backup                {copies: [{id, made, version, size, counts, bad?}], keep, night_err, pw_min, days}
 *   POST /api/backup/make           {password?, copy?} -> {id}; the panel makes the file, the browser saves it from a plain link
 *   GET  /api/backup/job?id=        {phase: making|ready|failed, name, size, err}
 *   GET  /api/backup/download/<id>  the file
 *   POST /api/backup/upload?size=&at=&id=   the file in pieces -> {id, at}, after the last one as /open · POST /api/backup/open {copy | undo: true}: start looking at a copy -> {id, enc, made, version}
 *   POST /api/backup/check          {id, password?}, then GET /api/backup/look?id=: {phase, err, view: {rows, settings}, hash, vault}
 *   POST /api/backup/restore        {id, hash, password}: the panel starts again with the copy
 *   POST /api/backup/hide           {}: the notice of the last restore and its list of nodes go off the page
 *
 * The words are shared with csqttPanel: «копия» / "backup", never «архив», «экспорт», «дамп».
 */
import { T, Trich, plural, srvText, locale } from "./i18n.js";
import { Store, api, bus } from "./store.js";
import { fmtBytes, url, panelNowS } from "./util.js";
import { Ic, Sheet, pushModal, closeModal, copy as copyText } from "./ui.js";
import { bootCmd } from "./sheets-crud.js";
import { exitDefaultTitle } from "./routing.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

const BK = { data: null, err: false, all: false };          // survives the poll's re-render; read again each time the page opens
const SHOWN = 3;

async function load() {
  try { const r = await api.get("/api/backup"); BK.err = !(r && r.ok); if (r && r.ok) BK.data = r.data; }
  catch (_) { BK.err = true; }
  bus.emit();
}

const when = s => { try { const d = new Date(s * 1000); return d.toLocaleString(locale(), { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", ...(d.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) }); } catch (_) { return ""; } };
/** The page anew, and on it this section again (app.js): what became of the restore is said here. */
const reopen = () => { try { sessionStorage.setItem("__backup", "1"); } catch (_) {} location.reload(); };
/** A request that may be sent again: one that does not get through is, a few times, before it counts as failed. */
async function firm(ask, left = 4) {
  for (;;) {
    try { return await ask(); } catch (e) { if (!left--) throw e; }
    await new Promise(ok => setTimeout(ok, 1500));
  }
}
const holds = c => plural(c.users || 0, "user") + ", " + plural(c.devices || 0, "device") + ", " + plural(c.nodes || 0, "node");

// why a file was not made, by the panel's code
const failText = code => ({
  disk: T("The disk of the panel's server is too full for a backup."),
  busy: T("A backup is being made already. Try again in a minute."),
  openssl: T("The panel's server has no working openssl, so it cannot set a password. Save the backup without one, or install openssl."),
  damaged: T("This copy is damaged. Take another one."),
  gone: T("This copy is no longer there."),
}[code] || T("The backup could not be made. The panel's log says why."));   // i18n-keys: codes

/** The window behind «Save a backup» and behind «Download» of a nightly copy: the password, then the file. */
function SaveSheet({ copy }) {
  const [lock, setLock] = useState(true);
  const [pw, setPw] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [done, setDone] = useState("");
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; }, []);
  const min = (BK.data || {}).pw_min || 8, days = (BK.data || {}).days || 33;
  const c = copy ? copy.counts || {} : { users: Object.keys(Store.roster.users || {}).length, devices: Object.keys(Store.roster.peers || {}).length, nodes: (Store.nodes || []).length };
  const short = lock && pw.length < min;

  const go = async () => {
    if (busy || short) return;
    setBusy(true); setErr("");
    let code = "failed";
    try {
      const r = await api.post("/api/backup/make", { password: lock ? pw : "", ...(copy ? { copy: copy.id } : {}) });
      if (!(r && r.ok)) { if (r && r.code === "bad_request") { setErr(srvText(r)); setBusy(false); return; } code = (r && r.code) || code; }
      else for (;;) {
        await new Promise(ok => setTimeout(ok, 700));
        if (!alive.current) return;
        const j = await firm(() => api.get("/api/backup/job?id=" + r.data.id));
        const v = (j && j.data) || {};
        if (v.phase === "making") continue;                                   // i18n-keys: the panel's phase ids
        if (v.phase === "ready") {                                            // i18n-keys
          const a = document.createElement("a");
          a.href = "api/backup/download/" + r.data.id; a.download = v.name;
          document.body.appendChild(a); a.click(); a.remove();
          setDone(v.name); setBusy(false);
          return;
        }
        code = v.err || (j && j.code) || code;
        break;
      }
    } catch (_) { }
    if (alive.current) { setErr(failText(code)); setBusy(false); }
  };

  const opt = (v, title, note) => html`<button type="button" role="radio" aria-checked=${lock === v} class=${"bk-opt" + (lock === v ? " on" : "")} disabled=${busy}
      onClick=${() => setLock(v)}><i></i><b>${title}</b><span>${note}</span></button>`;
  if (done) return html`<${Sheet} title=${T("Save a backup")} noGuard onClose=${closeModal}
      foot=${html`<span class="grow"></span><button class="btn btn-primary" onClick=${closeModal}>${T("Done")}</button>`}>
    <div class="notice ok"><${Ic} i="check"/><span>${T("{v1} is in your browser's downloads.", { v1: done })}</span></div>
    <div class="notice"><${Ic} i="info"/><span>${T("Keep the backup somewhere other than this server.")}</span></div>
  <//>`;
  return html`<${Sheet} title=${copy ? T("Save the backup of {v1}", { v1: when(copy.made) }) : T("Save a backup")} noGuard onClose=${closeModal}
      foot=${html`<span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Cancel")}</button>
        <button class="btn btn-primary" disabled=${busy || short} onClick=${go}>${busy ? html`<span class="spin sm"></span> ${T("Making the file…")}` : T("Download")}</button>`}>
    <dl class="bk-in"><dt>${T("In the backup")}</dt><dd>${holds(c)}, ${T("subscriptions, routes, settings, traffic by day")}${
        (BK.data || {}).keys ? ", " + T("the nodes' own keys, encrypted: they open with the panel's password or the encryption key") : ""}</dd>
      <dt>${T("Not included")}</dt><dd>${T("the panel's sign-in and 2FA codes")}${(BK.data || {}).keys ? "" : ", " + T("the nodes' own keys (they stay on the nodes)")}, ${T("graphs of the nodes' load, detailed traffic graphs older than {v1} days, downloaded lists of sites (a new server downloads them again)", { v1: days })}${
        (Store.nodes || []).some(n => n.mrtt_srv) ? ", " + T("the VK account for MRTT calls (it stays on its node)") : ""}</dd></dl>
    <div role="radiogroup" aria-label=${T("Password on the file")}>
      ${opt(true, T("With a password"), T("Without the password nobody can open the backup, you included. A forgotten password cannot be recovered."))}
      ${lock ? html`<div class="field bk-pw"><div class="bk-pwrow"><input type=${show ? "text" : "password"} value=${pw} disabled=${busy} autocomplete="new-password" aria-label=${T("Password on the file")}
          placeholder=${T("At least {v1} characters", { v1: min })} onInput=${e => setPw(e.target.value)} onKeyDown=${e => { if (e.key === "Enter") go(); }}/>
        <button type="button" class="btn btn-ghost" onClick=${() => setShow(s => !s)}>${show ? T("pw|Hide") : T("pw|Show")}</button></div></div>` : null}
      ${opt(false, T("Without a password"), T("Whoever gets the file gets access to every node and device in it."))}
    </div>
    <div class="notice"><${Ic} i="info"/><span>${T("Keep the backup somewhere other than this server. Write down today's panel password or the encryption key too: on a new server, saved configs and subscription links cannot be opened without one of them.")}</span></div>
    ${err ? html`<div class="formmsg err" role="alert">${err}</div>` : null}
  <//>`;
}

// ── restoring ────────────────────────────────────────────────────────────────────────────────────────────────
const refuse = (code, say) => (code === "product"
  ? (say === "csqttPanel" ? T("This is a csqttPanel backup. Restore it in csqttPanel.") : T("This is not a swgPanel backup."))
  : ({
    damaged: T("The file is damaged or was not downloaded completely. Use another backup."),
    newer: T("The backup was made by a newer version ({v1}). Update the panel first.", { v1: say || "?" }),
    password: T("Wrong password."),
    too_large: T("The file is larger than {v1}: it is not a backup of this panel.", { v1: fmtBytes((BK.data || {}).up_max || 0) }),
    disk: T("The disk of the panel's server is too full to restore."),
    busy: T("A backup or a restore is under way. Try again in a minute."),
    gone: T("This copy is no longer there."),
    address: T("The panel's address is being changed right now. Wait until that is done or cancel it, then restore."),
    update: T("The panel's server is being updated or reinstalled right now. Try again when that is done."),
    transfer: T("Node {v1} is being transferred to another panel. Wait until that is done or cancel the transfer, then restore.", { v1: say || "?" }),
    moving: T("Node {v1} is being moved to another server or removed right now. Wait until that is done or cancel it on the node's page, then restore.", { v1: say || "?" }),
  }[code] || T("The restore failed. The panel's log says why."))) + " " + T("Nothing has changed.");   // i18n-keys: codes

const ROWN = { users: () => T("Users"), devices: () => T("Devices"), nodes: () => T("Nodes"), servers: () => T("restore|Interfaces and servers"),
               routes: () => T("restore|Routes"), exits: () => T("restore|Exits"), ports: () => T("Open ports"),
               groups: () => T("Groups"), links: () => T("Subscription links") };
// what each list of a row says, the loss first
const LISTS = [["lost", "m", n => T("lose access: {v1}", { v1: n })], ["astray", "m", n => T("lose their way out through another node: {v1}", { v1: n })], ["gone", "m", n => T("will be gone: {v1}", { v1: n })], ["left", "w", n => T("keep running without this panel: {v1}", { v1: n })],
               ["off", "w", n => T("stay, switched off: {v1}", { v1: n })], ["kept", "", n => T("stay on their nodes: {v1}", { v1: n })],
               ["remake", "w", n => T("have to be created again on the node's page, their devices may need new connections: {v1}", { v1: n })],
               ["rekey", "w", n => T("come back, but their users need new connections: {v1}", { v1: n })],
               ["shut", "w", n => T("will close: {v1}", { v1: n })], ["open", "w", n => T("will open: {v1}", { v1: n })],
               ["stop", "m", n => T("will stop opening: {v1}", { v1: n })], ["work", "w", n => T("will open again: {v1}", { v1: n })],
               ["swap", "w", n => T("get their earlier link back, the present one stops opening: {v1}", { v1: n })],
               ["back", "p", n => T("come back: {v1}", { v1: n })], ["changed", "", n => T("change: {v1}", { v1: n })]];
const NAMED = 3, PIECE = 900 * 1024;                     // a proxy in front of the panel lets 1 MB through as it is installed

function Change({ kind, list, say }) {
  const [open, setOpen] = useState(false);
  const all = list.names.length <= NAMED || open, more = list.n - list.names.length;
  return html`<div class="bk-ch"><span class=${kind}>${say(list.n)}</span>${" "}<span class="n">${all
    ? list.names.join(", ") + (more > 0 ? " " + T("and {v1} more", { v1: more }) : "")
    : html`<button type="button" class="linkbtn" onClick=${() => setOpen(true)}>${T("bk|show")}</button>`}</span></div>`;
}

/** The window of a restore: the file (unless a copy was chosen), its password, what would change, the button. */
function RestoreSheet({ start, sections }) {
  const [r, setR] = useState(null);                           // the panel's answer about this copy
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [pw, setPw] = useState("");
  const [own, setOwn] = useState("");
  const [wait, setWait] = useState("");                       // "" | "going" | "slow"
  const alive = useRef(true), file = useRef(null);
  const d = BK.data || {};
  useEffect(() => { if (start) begin(() => api.post("/api/backup/open", start)); return () => { alive.current = false; }; }, []);

  const fail = x => { setErr(refuse((x && x.code) || "failed", x && x.say)); setBusy(false); };
  async function begin(ask) {
    setBusy(true); setErr(""); setR(null);
    try {
      const x = await ask();
      if (!alive.current) return;
      if (!(x && x.ok)) return fail(x);
      setR(x.data);
      if (x.data.enc) { setBusy(false); return; }
      await check(x.data.id, "");
    } catch (_) { if (alive.current) fail(null); }
  }
  async function check(id, password) {
    setBusy(true); setErr("");
    try {
      let x = await api.post("/api/backup/check", { id, password });
      while (x && x.ok && x.data.phase === "checking") {        // i18n-keys: the panel's phase ids
        await new Promise(ok => setTimeout(ok, 700));
        if (!alive.current) return;
        x = await firm(() => api.get("/api/backup/look?id=" + id));
      }
      if (!alive.current) return;
      if (!(x && x.ok)) return fail(x);
      setR(x.data);
      if (x.data.err) return fail({ code: x.data.err, say: x.data.say });
      setBusy(false);
    } catch (_) { if (alive.current) fail(null); }
  }
  const pick = f => {
    if (!f) return;
    if (d.up_max && f.size > d.up_max) { setErr(refuse("too_large")); return; }
    begin(async () => {
      for (let at = 0, id = ""; ;) {
        const v = await firm(async () => {                     // its answer too: a proxy in between has pages of its own
          const x = await fetch(url("/api/backup/upload?size=" + f.size + "&at=" + at + "&id=" + id),
            { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f.slice(at, at + PIECE) });
          return x.status === 401 ? null : x.json();
        });
        if (!v) { location.reload(); return null; }
        if (!v.ok || v.data.at === undefined || !alive.current) return v;
        ({ id, at } = v.data);
      }
    });
  };
  const go = async () => {
    setBusy(true); setErr("");
    let sure = true;                                          // the panel said yes; without its answer it may still have heard ours
    try {
      const x = await api.post("/api/backup/restore", { id: r.id, hash: r.hash, password: own });
      if (!(x && x.ok)) {
        setBusy(false);
        if (x && x.code === "changed") { setR(x.data); setErr(T("Something changed on the panel while you were looking. Here is the new list.")); }
        else if (x && x.code === "bad_password") setErr(T("That is not the panel's password. Nothing has changed."));
        else fail(x);
        return;
      }
    } catch (_) { sure = false; }
    setWait("going");
    const from = Date.now();
    let down = 0;                                             // since when nothing answers
    for (;;) {
      await new Promise(ok => setTimeout(ok, 1500));
      // the old process still knows this restore; the new one does not (404), or asks for a sign-in (401)
      try {
        const h = await fetch(url("/api/backup/look?id=" + r.id), { cache: "no-store" }); down = 0;
        if (h.status === 404 || h.status === 401) { reopen(); return; }
        if (!sure && h.ok && (await h.json()).data.phase === "shown") { setWait(""); fail(null); return; }   // i18n-keys: it never came to the panel
      }
      catch (_) { down = down || Date.now(); }
      // the old certificate is back: the browser refuses every request until it has asked, and only a page load asks
      if (r.cert && down && Date.now() - down > 20000) { reopen(); return; }
      if (Date.now() - from > 90000) setWait("slow");
    }
  };

  const v = r && r.phase === "shown" ? r.view : null;          // i18n-keys
  const same = v && v.same, named = v && (v.settings.length || v.rows.some(x => LISTS.some(([k]) => x[k])));
  const loses = v && v.rows.some(x => x.lost || x.stop);
  const title = start && start.undo ? T("Undo the restore") : T("Restore from a backup");
  if (wait) return html`<${Sheet} title=${title} noGuard onClose=${() => {}}>
    <div class="notice"><span class="spin sm"></span><span>${wait === "slow"                            // i18n-keys
      ? T("This takes longer than it should. If the panel cannot start with the backup, it puts everything back by itself. Leave this page open.")
      : T("The panel is starting again. This page opens by itself in a moment.")}</span></div>
  <//>`;
  return html`<${Sheet} title=${title} width=${680} noGuard onClose=${closeModal}
      foot=${html`<span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${same ? T("Close") : T("Cancel")}</button>
        ${r && r.enc && !v && r.phase === "open" ? html`<button class="btn btn-primary" disabled=${busy || !pw} onClick=${() => check(r.id, pw)}>${T("Open")}</button>` : null}
        ${v && !same ? html`<button class=${"btn " + (loses ? "btn-danger" : "btn-primary")} disabled=${busy || !BK.data || (d.login && !own)} onClick=${go}>${busy ? html`<span class="spin sm"></span> ` : null}${start && start.undo ? T("Put it back") : T("Restore")}</button>` : null}`}>
    ${!start && !v ? html`<p class="bk-p">${T("Choose the file. First you will see what will change; nothing changes until you press Restore.")}</p>
      <input ref=${file} type="file" hidden onChange=${e => { const f = e.target.files[0]; e.target.value = ""; pick(f); }}/>
      <div class="bk-act"><button class=${"btn " + (r ? "btn-ghost" : "btn-primary")} disabled=${busy} onClick=${() => file.current && file.current.click()}>${r ? T("Choose another file") : T("Choose a file")}</button></div>` : null}
    ${r && r.enc && !v && r.phase === "open" ? html`<div class="field" style="margin-top:16px"><label>${T("Password of the backup")}</label>
      <input type="password" value=${pw} disabled=${busy} autocomplete="off" onInput=${e => setPw(e.target.value)} onKeyDown=${e => { if (e.key === "Enter" && pw && !busy) check(r.id, pw); }}/></div>` : null}
    ${busy && !v ? html`<p class="bk-p" style="margin-top:14px"><span class="spin sm"></span> ${T("Checking the whole file. This can take a minute.")}</p>` : null}
    ${v ? html`<p class="bk-p">${start && start.undo ? Trich("The panel as it was before the restore, *{v1}*. Nothing has changed yet.", { v1: when(r.made) })
        : Trich("Backup of *{v1}*, made by version {v2}. Nothing has changed yet.", { v1: when(r.made), v2: r.version })}</p>
      ${same ? html`<div class="notice ok"><${Ic} i="check"/><span>${T("Everything is already as in the backup.")}</span></div>` : html`
      <table class="bk-tb"><thead><tr><th></th><th>${T("bk|Now")}</th><th>${T("In the backup")}</th><th>${T("What will happen")}</th></tr></thead><tbody>
        ${v.rows.filter(x => x.now || x.copy || LISTS.some(([k]) => x[k])).map(x => html`<tr key=${x.k}><td>${ROWN[x.k] ? ROWN[x.k]() : x.k}</td><td data-label=${T("bk|Now")}>${x.now}</td><td data-label=${T("In the backup")}>${x.copy}</td>
          <td>${LISTS.filter(([k]) => x[k]).map(([k, kind, say]) => html`<${Change} key=${k} kind=${kind} list=${x[k]} say=${say}/>`)}</td></tr>`)}
        ${v.settings.length ? html`<tr><td>${T("Settings")}</td><td></td><td></td><td>${T("change: {v1}", { v1: v.settings.map(sections).join(", ") })}</td></tr>` : null}
      </tbody></table>
      ${named ? null : html`<div class="notice"><${Ic} i="info"/><span>${T("Nothing with a name of its own changes, only smaller things do. The restore puts them back as in the backup.")}</span></div>`}
      ${v.novault ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("Encryption of saved configs was set up after this backup. Configs saved since then will be gone, and it has to be set up again.")}</span></div>` : null}
      ${r.vault && !(start && start.undo) ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("You will sign in again with this panel's password. Then the panel asks once for the old panel's password or the encryption key, to open the saved configs and subscription links.")}</span></div>` : null}
      ${r.cert ? html`<div class="notice warn"><${Ic} i="warn"/><span>${T("The old panel's certificate comes back too, so the nodes return by themselves. The browser will warn about it once, as it did on the old panel.")}</span></div>` : null}
      <p class="bk-p">${T("The panel starts again and is away for some seconds. Nobody is disconnected by that.")} ${v.own
        ? T("The panel's sign-in, the activity history and everything in “Integrations” stay as they are now.") : T("The panel's sign-in stays as it is now.")}</p>
      ${d.login ? html`<div class="field" style="margin:0"><label>${T("The panel's password")}</label>
        <input type="password" value=${own} disabled=${busy} autocomplete="current-password" onInput=${e => setOwn(e.target.value)} onKeyDown=${e => { if (e.key === "Enter" && own && !busy) go(); }}/></div>` : null}`}` : null}
    ${err ? html`<div class="notice danger" role="alert" style="margin-top:14px"><${Ic} i="warn"/><span>${err}</span></div>` : null}
  <//>`;
}

// ── how to restore ───────────────────────────────────────────────────────────────────────────────────────────
// The same four cases, in the same words, as README.md / README.ru.md "Backups".
const HELP = [
  [() => T("I broke something"), [
    () => T("Under “Copies on this server” press “Restore” next to the last good copy. If you have the copy as a file, press “Restore from a backup”."),
    () => T("Look at what will change and press “Restore”."),
    () => T("Changed your mind: “Undo the restore”.")]],
  [() => T("The panel's server is gone, the new one has the same address"), [
    () => T("If the old server is still alive, stop the panel on it."),
    () => T("Point the domain at the new server."),
    () => T("Install the panel only, with the same address and port, and sign in."),
    () => T("“Restore from a backup”. The nodes come back by themselves within a minute, and users do nothing."),
    () => T("Sign in again: the panel asks for the old password or the encryption key, to open the saved configs.")]],
  [() => T("The new panel has another address"), [
    () => T("The same, but without the domain."),
    () => T("A minute after the restore this page shows a command. Run it on each node."),
    () => T("Users' connections lead to the nodes and go on working. Only subscription links have to be given out again, if they led to the old address.")]],
  [() => T("The server of a node is gone too, or it was the same server"), [
    () => T("First bring the panel back, as described above."),
    () => T("Open the node, press “Restore or migrate” and run its command on the new server."),
    () => T("When the panel asks for the old password or the encryption key, enter it: the node's keys come back with it. Without it everyone on that node needs a new connection."),
    () => T("If connections lead to the server's address, not to a domain, and the address is new, give them out again.")]],
];

function RestoreHelp() {
  return html`<div class="card bk-help">
    <div class="seclabel" style="margin-top:0">${T("How to restore")}</div>
    <p class="bk-p">${T("Check a backup beforehand: choose the file and look at the list. Nothing changes until you press “Restore”.")}</p>
    ${HELP.map(([title, steps]) => html`<h4>${title()}</h4><ol>${steps.map(s => html`<li>${s()}</li>`)}</ol>`)}
  </div>`;
}

/** After a restore: which nodes are back, the one command for the others, and the devices the copy did not have. */
function AfterRestore({ o }) {
  const [open, setOpen] = useState(false);
  const away = o.nodes.filter(n => !n.back).length, slow = panelNowS() - (o.at || 0) > 60;   // a minute to come back by themselves
  useEffect(() => { if (!away) return undefined; const t = setInterval(load, 5000); return () => clearInterval(t); }, [!away]);
  const cmd = bootCmd("panel-address " + o.url + (o.pin ? " --pin " + o.pin : ""));
  return html`${away && slow ? html`<div class="bk-sub">${T("Nodes back: {v1} of {v2}", { v1: o.nodes.length - away, v2: o.nodes.length })}</div>
    ${o.nodes.map((n, i) => html`<div class="bk-row" key=${i}><span class=${"bk-dot" + (n.back ? " on" : "")}></span><span class="g">${n.name}</span><span class="q">${n.back ? T("bk|connected") : T("not back yet")}</span></div>`)}
    ${o.url ? html`<p class="bk-p" style="margin-top:12px">${T("The others look for the panel at its old address. Run one command on each of them, it is the same for all:")}</p>
      <div class="bk-cmd">${cmd}</div><div class="bk-act"><button class="btn btn-mini" onClick=${() => copyText(cmd)}>${T("Copy")}</button></div>
      <p class="bk-p" style="margin-top:12px">${T("Is a node's own server gone too? Then open the node and press “Restore or migrate”.")}</p>` : null}` : null}
    ${(o.cut || []).length ? html`<div class="notice warn" style="margin-top:16px"><${Ic} i="warn"/><span>${T("These devices worked until the restore, but in the backup they are blocked, their term is over or their traffic is used up, so they are off now: {v1}.", { v1: o.cut.join(", ") })}</span></div>` : null}
    ${(o.again || []).length ? html`<div class="notice warn" style="margin-top:16px"><${Ic} i="warn"/><span>${T("These devices were off on their nodes and work again, as in the backup: {v1}. If you blocked or deleted one after the backup, do it again.", { v1: o.again.join(", ") })}</span></div>` : null}
    ${(o.calls || []).length ? html`<div class="notice warn" style="margin-top:16px"><${Ic} i="warn"/><span>${T("MRTT calls from the server: the backup does not know who gets them. Choose it again on {v1}.", { v1: o.calls.join(", ") })}</span></div>` : null}
    ${(o.exits || []).length ? html`<div class="notice warn" style="margin-top:16px"><${Ic} i="warn"/><span>${T("Exits found on the nodes that are not in the backup. They are switched off, you can switch them on in “WARP & exits”.")}
      ${o.exits.map((x, i) => html`<div key=${i} style="margin-top:4px">${x.node} / ${x.label || exitDefaultTitle(x)}${x.bare ? ": " + T("enter its settings again") : ""}</div>`)}</span></div>` : null}
    ${(o.ports || []).length ? html`<div class="notice warn" style="margin-top:16px"><${Ic} i="warn"/><span>${T("Open ports that are not in the backup were closed: {v1}. If they are needed, open them again on their devices.", { v1: o.ports.join(", ") })}</span></div>` : null}
    ${o.found.n ? html`<div class="notice" style="margin-top:16px"><span>${T("Devices found on the nodes that are not in the backup: {v1}. They work and were added without a user.", { v1: o.found.n })}${" "}${open
      ? o.found.names.join(", ") : html`<button type="button" class="linkbtn" onClick=${() => setOpen(true)}>${T("Show")}</button>`}</span></div>` : null}
    ${!away && !(BK.data || {}).last ? html`<div class="bk-act"><button class="btn btn-mini" onClick=${() => api.post("/api/backup/hide", {}).then(load, load)}>${T("Hide")}</button></div>` : null}`;
}

/** `sections`: a settings section's id -> its name in the sidebar (screen-settings.js). */
export function BackupCard({ sections }) {
  const restore = start => pushModal(html`<${RestoreSheet} start=${start} sections=${sections}/>`);
  useEffect(() => { load(); }, []);
  const d = BK.data, copies = (d && d.copies) || [], shown = BK.all ? copies : copies.slice(0, SHOWN);
  return html`<div class="card">
    <div class="seclabel" style="margin-top:0">${T("sec|Backup")}</div>
    <p class="bk-p">${T("One file with everything the panel knows. The panel can be brought back from it on this server, or set up again on a new one.")}</p>
    ${d && d.last ? html`<div class=${"notice " + (d.last.failed ? "danger" : "ok")}><${Ic} i=${d.last.failed ? "warn" : "check"}/><span>${d.last.failed
        ? T("The panel could not start with the backup of {v1}. Everything was put back as it was.", { v1: when(d.last.made) })
        : d.last.undo ? T("The restore was undone: the panel is as it was on {v1}.", { v1: when(d.last.made) }) : T("Restored from the backup of {v1}.", { v1: when(d.last.made) })}${" "}<button type="button" class="linkbtn" onClick=${() => api.post("/api/backup/hide", {}).then(load, load)}>${T("Hide")}</button></span></div>` : null}
    ${d && d.open ? html`<${AfterRestore} o=${d.open}/>` : null}
    <div class="bk-act"><button class="btn btn-primary" onClick=${() => pushModal(html`<${SaveSheet}/>`)}>${T("Save a backup")}</button>
      <button class="btn btn-ghost" onClick=${() => restore(null)}>${T("Restore from a backup")}</button></div>
    ${d && d.undo ? html`<p class="bk-p" style="margin-top:16px">${T("The panel kept what was here before the restore: {v1}. You can go back to it.", { v1: when(d.undo) })}</p>
      <div class="bk-act"><button class="btn btn-ghost" onClick=${() => restore({ undo: true })}>${T("Undo the restore")}</button></div>` : null}
    <div class="bk-sub">${T("Copies on this server")}</div>
    <p class="bk-p">${T("The panel makes a copy every night and keeps the last {v1}. They help when something broke in the panel, but are lost together with the server.", { v1: (d && d.keep) || 7 })}</p>
    ${d && d.night_err ? html`<div class="notice danger"><${Ic} i="warn"/><span>${T("Last night's copy was not made.")} ${failText(d.night_err)}</span></div>` : null}
    ${BK.err && !d ? html`<div class="formmsg err">${T("The list of copies could not be read.")}</div>` : null}
    ${d && !copies.length ? html`<p class="bk-p">${T("None yet. The first one is made by itself, tonight at the latest.")}</p>` : null}
    ${shown.map(c => html`<div class="bk-row" key=${c.id}><span class="g">${when(c.made)}</span>
      <span class="q">${c.bad ? T("damaged") : holds(c.counts || {}) + ", " + fmtBytes(c.size)}</span>
      ${c.bad ? null : html`<button class="btn btn-mini" onClick=${() => pushModal(html`<${SaveSheet} copy=${c}/>`)}>${T("Download")}</button>
        <button class="btn btn-mini" onClick=${() => restore({ copy: c.id })}>${T("Restore")}</button>`}</div>`)}
    ${copies.length > shown.length ? html`<div class="bk-row"><button type="button" class="linkbtn" onClick=${() => { BK.all = true; bus.emit(); }}>${T("{v1} more", { v1: copies.length - shown.length })}</button></div>` : null}
  </div>
  <${RestoreHelp}/>`;
}
