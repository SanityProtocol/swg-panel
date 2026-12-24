/* backup.js — Settings → Backup: one file with everything the panel knows, and the copies the panel makes every night.
 *
 *   GET  /api/backup                {copies: [{id, made, version, size, counts, bad?}], keep, night_err, pw_min, days}
 *   POST /api/backup/make           {password?, copy?} -> {id}; the panel makes the file, the browser saves it from a plain link
 *   GET  /api/backup/job?id=        {phase: making|ready|failed, name, size, err}
 *   GET  /api/backup/download/<id>  the file
 *
 * The words are shared with csqttPanel: «копия» / "backup", never «архив», «экспорт», «дамп».
 */
import { T, Trich, plural, srvText, locale } from "./i18n.js";
import { Store, api, bus } from "./store.js";
import { fmtBytes } from "./util.js";
import { Ic, Sheet, pushModal, closeModal } from "./ui.js";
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

const when = s => { try { return new Date(s * 1000).toLocaleString(locale(), { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }); } catch (_) { return ""; } };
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
        const j = await api.get("/api/backup/job?id=" + r.data.id);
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
    <dl class="bk-in"><dt>${T("In the backup")}</dt><dd>${holds(c)}, ${T("subscriptions, routes, settings, traffic by day")}</dd>
      <dt>${T("Not included")}</dt><dd>${T("the panel's sign-in and 2FA codes, the nodes' own keys (they stay on the nodes), detailed graphs older than {v1}", { v1: plural(days, "day") })}</dd></dl>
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

export function BackupCard() {
  useEffect(() => { load(); }, []);
  const d = BK.data, copies = (d && d.copies) || [], shown = BK.all ? copies : copies.slice(0, SHOWN);
  return html`<div class="card">
    <div class="seclabel" style="margin-top:0">${T("sec|Backup")}</div>
    <p class="bk-p">${T("One file with everything the panel knows. The panel can be brought back from it on this server, or set up again on a new one.")}</p>
    <div class="bk-act"><button class="btn btn-primary" onClick=${() => pushModal(html`<${SaveSheet}/>`)}>${T("Save a backup")}</button></div>
    <div class="bk-sub">${T("Copies on this server")}</div>
    <p class="bk-p">${T("The panel makes a copy every night and keeps the last {v1}. They help when something broke in the panel, but are lost together with the server.", { v1: (d && d.keep) || 7 })}</p>
    ${d && d.night_err ? html`<div class="notice danger"><${Ic} i="warn"/><span>${T("Last night's copy was not made.")} ${failText(d.night_err)}</span></div>` : null}
    ${BK.err && !d ? html`<div class="formmsg err">${T("The list of copies could not be read.")}</div>` : null}
    ${d && !copies.length ? html`<p class="bk-p">${T("None yet. The first one is made tonight.")}</p>` : null}
    ${shown.map(c => html`<div class="bk-row" key=${c.id}><span class="g">${when(c.made)}</span>
      <span class="q">${c.bad ? T("damaged") : holds(c.counts || {}) + ", " + fmtBytes(c.size)}</span>
      ${c.bad ? null : html`<button class="btn btn-mini" onClick=${() => pushModal(html`<${SaveSheet} copy=${c}/>`)}>${T("Download")}</button>`}</div>`)}
    ${copies.length > shown.length ? html`<div class="bk-row"><button type="button" class="linkbtn" onClick=${() => { BK.all = true; bus.emit(); }}>${T("{v1} more", { v1: copies.length - shown.length })}</button></div>` : null}
  </div>`;
}
