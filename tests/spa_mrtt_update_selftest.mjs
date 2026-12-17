/* Self-test — MRTT from upstream in the SPA (1.8.12 item 33, docs/MRTT-UPSTREAM-UPDATES-PLAN.md D3, D6).
 *
 *  [1] an MRTT row's Update (Server updates) calls the panel's MRTT update — one version for every MRTT server — and never
 *      releases the node's hold as a csqtt row does; ok → ""; a refusal → its sentence; "downloading" → "" and a toast
 *      naming the version; a csqtt 2.5 row still releases its node's hold
 *  [2] the sheet's MRTT group says the Update moves every MRTT server on the panel, and is labelled by the fork alone
 *      (no "mrtt" after MRTT); a 2.5 group keeps its line in the label
 *  [3] a row whose node undid that very version (ver_failed for the row's newest) shows why, in place of a button that
 *      could do nothing; a ver_failed for another version leaves the button; the same note on a csqtt 2.5 row; such a row
 *      is never sent by «Update all» (all failed → the footer is off), the undone note outranks a click's «updated»; one
 *      «Update all» asks the panel's MRTT update ONCE however many MRTT rows it has
 *  [4] the fork's Version panel shows the node's ver_failed under the node
 *  [6] the MRTT Version control warns where a rollback is picked: a listed version older than 2.1 turns away each device that
 *      first connected on 2.1 or newer (rig mrtt13.sh Y) — said only then, and only for MRTT
 *  [5] Settings → Turn proxies, Update on MRTT: the panel's MRTT update, stopping on its refusal — and NO hold released
 *      (a hold keeps its node back, Q1; the sheet releases none either); said, not followed: «already on» when the panel
 *      answers current, no «updating» that would wait for a held node (read from the source: Settings has hooks); the
 *      «already» words name the PANEL's version and every reason a node may lag (1.8.13 item 9c, verify F34 F35)
 *  [7] a request that THROWS (a network drop, a front's HTML page — 1.8.13 item 9a): in the sheet its row ends as a refusal
 *      does and the run goes on to the next row, nothing left busy; in Settings it is said and the row offers the update
 *      again, and a poll failing after the requests went through is no failed update
 *
 * Run: node tests/spa_mrtt_update_selftest.mjs     --perturb <rowcall|rowhold|rowtext|rowlabel|vfbutton|vfany|vfpanel|setcall|setstop|sethold|curmsg|follow|notealways|noteshown|vfpend|vflast|permrow|throwstop|busyleft|setcatch|setoffer|setpoll> plants one regression, expects RED.
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  rowcall: ["turn.js", '  if (kind === "csqtt" && row.line === "mrtt") {\n    const r = await api.mrttUpdate();', '  if (false) {\n    const r = await api.mrttUpdate();'],
  rowhold: ["turn.js", "    const r = await api.mrttUpdate();\n", "    await api.csqttVersion({ node, iface: ids[0] || \"\", ver: \"\" }); const r = await api.mrttUpdate();\n"],
  rowtext: ["turn.js", '      ${g.line === "mrtt" ? html`<div class="hint"', '      ${false ? html`<div class="hint"'],
  rowlabel: ["turn.js", '${g.line && g.line !== csqttForkLine(g.fork) ? " " + g.line : ""}', '${g.line ? " " + g.line : ""}'],
  vfbutton: ["turn.js", "vf = failedOf(r); return vf ? html", "vf = failedOf(r); return false ? html"],
  vfany: ["turn.js", " && c.ver_failed && c.ver_failed.ver === r.latest) || {}).ver_failed", " && c.ver_failed) || {}).ver_failed"],
  vfpanel: ["turn.js", "if (c.ver_failed) m.failed = c.ver_failed; ", ""],
  notealways: ["turn.js", '  return (versions || []).some(v => String(v).startsWith("mrtt-") && verCmp(v, MRTT_DEVICE_KEYS) < 0)', '  return (versions || []).length'],
  noteshown: ["turn.js", '    ${(() => { const note = csqtt && csqttForkLine(fork) === "mrtt" ? mrttRollbackNote(', '    ${(() => { const note = false ? mrttRollbackNote('],
  setcall: ["screen-settings.js", '      if (csqttForkLine(fid) === "mrtt") {   // MRTT', '      if (false) {   // MRTT'],
  setstop: ["screen-settings.js", '        if (!r || !r.ok) { toast(srvText(r) || T("failed"), "err"); return; }\n', ""],
  sethold: ["screen-settings.js", "        setTurnCheck(c => ({ ...c, [fid]: {} }));\n",
            "        setTurnCheck(c => ({ ...c, [fid]: {} }));\n        for (const t of ct) await api.csqttVersion({ node: t.node, iface: t.iface, ver: \"\" });\n"],
  curmsg: ["screen-settings.js", 'd.state === "current" ? T("The panel already has MRTT', 'false ? T("The panel already has MRTT'],
  follow: ["screen-settings.js", "        setTurnCheck(c => ({ ...c, [fid]: {} }));\n",
           "        setTurnCheck(c => ({ ...c, [fid]: { status: \"updating\", latest: to, until: Date.now() + 120000 } }));\n        turnUpdateTarget[fid] = { ver: to, until: Date.now() + 120000 };\n"],
  vfpend: ["turn.js", "  const pending = rows.filter(r => done[key(r)] === undefined && !failedOf(r));", "  const pending = rows.filter(r => done[key(r)] === undefined);"],
  vflast: ["turn.js", "return vf ? html`<span class=\"tf-chk\"><${Ic} i=\"warn\"/> ${verFailedText(vf, r.installed)}</span>`\n    : st === \"\" ? html`<span class=\"tf-chk ok\"><${Ic} i=\"check\"/> ${T(\"updated\")}</span>`\n",
           "return st === \"\" ? html`<span class=\"tf-chk ok\"><${Ic} i=\"check\"/> ${T(\"updated\")}</span>`\n    : vf ? html`<span class=\"tf-chk\"><${Ic} i=\"warn\"/> ${verFailedText(vf, r.installed)}</span>`\n"],
  permrow: ["turn.js", 'try { err = r.kind === "csqtt" && r.line === "mrtt" ? await (mrtt = mrtt || applyTurnUpdate(r)) : await applyTurnUpdate(r); }',
            "try { err = await applyTurnUpdate(r); }"],
  throwstop: ["turn.js", '        try { err = r.kind === "csqtt" && r.line === "mrtt" ? await (mrtt = mrtt || applyTurnUpdate(r)) : await applyTurnUpdate(r); }\n        catch (e) { err = String((e && e.message) || e) || T("failed"); }\n',
              '        err = r.kind === "csqtt" && r.line === "mrtt" ? await (mrtt = mrtt || applyTurnUpdate(r)) : await applyTurnUpdate(r);\n'],
  busyleft: ["turn.js", '    } finally { setBusy(""); }\n', '    } finally { }\n'],
  setcatch: ["screen-settings.js", "    try { await updateForkRun(fid, latest); }\n    catch (e) {\n", "    try { await updateForkRun(fid, latest); }\n    finally {\n"],
  setoffer: ["screen-settings.js", '      setTurnCheck(c => ({ ...c, [fid]: { status: "update", latest } }));\n    }\n  };', '    }\n  };'],
  setpoll: ["screen-settings.js", "\n    setTurnCheck(c => ({ ...c, [fid]: { status: \"updating\", latest, until: Date.now() + 120000 } }));   // i18n-keys\n    await Store.poll().catch(() => {});",
            "\n    setTurnCheck(c => ({ ...c, [fid]: { status: \"updating\", latest, until: Date.now() + 120000 } }));   // i18n-keys\n    await Store.poll();"],
};
const made = [];
let TU, ST, SSRC;
try {
  if (MODE && PLANTS[MODE][0] === "turn.js") {
    const [, old, nu] = PLANTS[MODE];
    const src = fs.readFileSync(path.join(ROOT, "js", "turn.js"), "utf8");
    if (src.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
    const p = path.join(ROOT, "js", "__perturbed_" + process.pid + "_turn.js"); fs.writeFileSync(p, src.replace(old, nu)); made.push(p);
    TU = await import(pathToFileURL(p).href);
  } else TU = await import(pathToFileURL(path.join(ROOT, "js", "turn.js")).href);
  ST = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);
  SSRC = fs.readFileSync(path.join(ROOT, "js", "screen-settings.js"), "utf8");
  if (MODE && PLANTS[MODE][0] === "screen-settings.js") {
    if (SSRC.split(PLANTS[MODE][1]).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
    SSRC = SSRC.replace(PLANTS[MODE][1], PLANTS[MODE][2]);
  }
} finally { for (const p of made) fs.rmSync(p, { force: true }); }
const { Store, api } = ST;
Store.poll = async () => {};                     // the sheet polls after a run: no panel here
const { options } = await import("preact");

Store.turnCatalog = { servers: [
  { id: "mrtt", label: "ttrroyy", product: "MRTT", kind: "csqtt", line: "mrtt", owner: "ttrroyy/MRTT" },
  { id: "csqtt", label: "amurcanov", product: "CSQTT", kind: "csqtt", owner: "amurcanov/csqtt" }] };
Store.nodes = [{ id: "n1", name: "node-one" }, { id: "n2", name: "node-two" }];
Store.turnHolds = {};
const CALLS = [];
api.mrttUpdate = async () => { CALLS.push(["mrtt"]); return REPLY.mrtt; };
api.csqttVersion = async b => { CALLS.push(["csqtt", b]); return { ok: true, data: {} }; };
const REPLY = {};
const TOASTS = [];
document.querySelector = sel => sel === "#toasts" ? { appendChild: t => TOASTS.push(t.innerHTML) } : null;

// [1]
const MR = { fork: "mrtt", kind: "csqtt", node: "n1", installed: "mrtt-2.1", latest: "mrtt-2.3", ids: ["m1"], line: "mrtt" };
REPLY.mrtt = { ok: true, data: { version: "mrtt-2.3", state: "updated" } };
let e = await TU.applyTurnUpdate(MR);
check("[1] an MRTT row's Update calls the panel's MRTT update, and nothing else", e === "" && JSON.stringify(CALLS) === '[["mrtt"]]', { e, CALLS });
CALLS.length = 0; REPLY.mrtt = { ok: false, error: "GitHub did not answer, so the newest MRTT is not known — nothing changed" };
e = await TU.applyTurnUpdate(MR);
check("[1] a refusal comes back as its sentence", e.startsWith("GitHub did not answer"), e);
CALLS.length = 0;
REPLY.mrtt = { ok: true, data: { version: "mrtt-2.3", state: "downloading", note: { error: "Downloading MRTT mrtt-2.3 — the servers follow when it is in",
  error_key: "Downloading MRTT {v1} — the servers follow when it is in", error_vars: { v1: "mrtt-2.3" } } } };
e = await TU.applyTurnUpdate(MR);
check("[1] still downloading: no error, and a toast naming the version", e === "" && TOASTS.some(t => t.includes("Downloading MRTT mrtt-2.3")), { e, TOASTS });
CALLS.length = 0;
e = await TU.applyTurnUpdate({ fork: "csqtt", kind: "csqtt", node: "n2", installed: "2.5.1-2", latest: "2.5.3", ids: ["c1"], line: "2.5" });
check("[1] a csqtt 2.5 row still releases its node's hold", e === "" && JSON.stringify(CALLS) === '[["csqtt",{"node":"n2","iface":"c1","ver":""}]]', CALLS);

// render a hooks component outside a DOM (spa_conf_names' way)
const render = (C, props) => { if (options.__r) options.__r({ __c: { setState() {}, props } }); return C(props); };
const text = v => { const out = []; const w = x => { if (x == null || x === false) return; if (Array.isArray(x)) return x.forEach(w);
  if (typeof x === "object") { if (x.props) w(x.props.children); return; } out.push(String(x)); }; w(v); return out.join(""); };
const buttons = (v, out = []) => { if (!v || typeof v !== "object") return out; if (Array.isArray(v)) { v.forEach(x => buttons(x, out)); return out; }
  if (v.props) { if (v.type === "button") out.push(text(v.props.children)); buttons(v.props.children, out); } return out; };
const C25 = { fork: "csqtt", kind: "csqtt", node: "n2", installed: "2.5.1-2", latest: "2.5.3", ids: ["c1"], line: "2.5" };
const sheet = () => render(TU.TurnUpdateSheet, {}).props.children;   // the Sheet's body (its foot is a prop)

// [2] [3]
Store.turnUpdates = [MR, C25];
Store.stats = { n1: { csqtt: [{ iface: "m1", fork: "mrtt", line: "mrtt", version: "mrtt-2.1" }] },
                n2: { csqtt: [{ iface: "c1", fork: "csqtt", line: "2.5", version: "2.5.1-2" }] } };
let body = text(sheet()), btn = buttons(sheet());
check("[2] the MRTT group says its Update moves every MRTT server on the panel, and a held node stays",
      body.includes("Update moves every MRTT server on this panel to mrtt-2.3; a node held on a version stays on it."), body.slice(0, 600));
check("[2] labelled by the fork alone, the 2.5 group by its line", body.includes("ttrroyy · MRTT") && !body.includes("ttrroyy · MRTT mrtt")
      && body.includes("amurcanov · CSQTT 2.5"), body.slice(0, 600));
check("[3] with no failure each row has its Update", btn.filter(b => b === "Update").length === 2, btn);
Store.stats.n1.csqtt[0].ver_failed = { ver: "mrtt-2.3", why: "the server exited within seconds of starting — flag provided but not defined: -x" };
Store.stats.n2.csqtt[0].ver_failed = { ver: "2.5.3", why: "the server is running but never brought up its tunnel c1" };
body = text(sheet()); btn = buttons(sheet());
check("[3] a node that undid the row's version: why, in place of a button that could do nothing (MRTT and 2.5 alike)",
      btn.filter(b => b === "Update").length === 0
      && body.includes("mrtt-2.3 did not stay up on the node — it is back on mrtt-2.1: the server exited within seconds of starting")
      && body.includes("2.5.3 did not stay up on the node — it is back on 2.5.1-2: the server is running but never brought up its tunnel c1"),
      { btn, body: body.slice(0, 900) });
const btnProps = (v, out = []) => { if (!v || typeof v !== "object") return out; if (Array.isArray(v)) { v.forEach(x => btnProps(x, out)); return out; }
  if (v.props) { if (v.type === "button") out.push(v.props); btnProps(v.props.children, out); } return out; };
const footAction = () => btnProps(render(TU.TurnUpdateSheet, {}).props.foot).pop() || {};
check("[3] every row undone → the footer's Update all is off (nothing it could do)", footAction().disabled === true, footAction());
delete Store.stats.n2.csqtt[0].ver_failed; CALLS.length = 0; REPLY.mrtt = { ok: true, data: { version: "mrtt-2.3", state: "current" } };
await footAction().onClick();
check("[3] «Update all» skips the undone MRTT row and sends the 2.5 one", JSON.stringify(CALLS) === '[["csqtt",{"node":"n2","iface":"c1","ver":""}]]', CALLS);
const TSRC0 = fs.readFileSync(path.join(ROOT, "js", "turn.js"), "utf8");   // as planted, when a turn.js plant runs
const TP = (MODE && PLANTS[MODE][0] === "turn.js") ? TSRC0.replace(PLANTS[MODE][1], PLANTS[MODE][2]) : TSRC0;
check("[3] the undone note outranks a click's «updated» (an update the node then undid reads as what happened there)",
      TP.includes("vf = failedOf(r); return vf ? html"));
Store.stats.n1.csqtt[0].ver_failed = { ver: "mrtt-2.2", why: "x" };
btn = buttons(sheet());
check("[3] a failure of ANOTHER version leaves the row's Update (the newest is still worth a try)", btn.filter(b => b === "Update").length === 2, btn);
const MR3 = { ...MR, node: "n2", ids: ["m3"] };
Store.turnUpdates = [MR, MR3]; delete Store.stats.n1.csqtt[0].ver_failed;
Store.stats.n2.csqtt.push({ iface: "m3", fork: "mrtt", line: "mrtt", version: "mrtt-2.1" });
CALLS.length = 0; TOASTS.length = 0;
REPLY.mrtt = { ok: true, data: { version: "mrtt-2.3", state: "downloading", note: { error: "Downloading MRTT mrtt-2.3 — the servers follow when it is in",
  error_key: "Downloading MRTT {v1} — the servers follow when it is in", error_vars: { v1: "mrtt-2.3" } } } };
await footAction().onClick();
check("[3] one «Update all» over two MRTT nodes asks the panel's MRTT update ONCE (one toast)",
      JSON.stringify(CALLS) === '[["mrtt"]]' && TOASTS.filter(t => t.includes("Downloading MRTT")).length === 1, { CALLS, TOASTS });
Store.stats.n2.csqtt.pop(); Store.turnUpdates = [MR, C25];

// [4]
Store.stats.n1.csqtt[0].ver_failed = { ver: "mrtt-2.3", why: "the server exited within seconds of starting" };
const fvp = text(render(TU.ForkVersionPanel, { f: { id: "mrtt", kind: "csqtt", owner: "ttrroyy/MRTT", label: "ttrroyy" } }));
check("[4] the fork's Version panel says it under the node", fvp.includes("mrtt-2.3 did not stay up on the node — it is back on mrtt-2.1"), fvp.slice(0, 600));

// [6]
check("[6] a version older than 2.1 on the list → the note; none older (or a non-MRTT list) → nothing",
      TU.mrttRollbackNote(["mrtt-2.1", "mrtt-1.9"]).includes("older than 2.1") && TU.mrttRollbackNote(["mrtt-2.3", "mrtt-2.1"]) === ""
      && TU.mrttRollbackNote(["2.5.3", "2.5.1-2"]) === "" && TU.mrttRollbackNote([]) === "");
const TSRC = fs.readFileSync(path.join(ROOT, "js", "turn.js"), "utf8");
const fvpSrc = (MODE && PLANTS[MODE][0] === "turn.js") ? TSRC.replace(PLANTS[MODE][1], PLANTS[MODE][2]) : TSRC;
const fvpBody = fvpSrc.slice(fvpSrc.indexOf("export function ForkVersionPanel("), fvpSrc.indexOf("export async function applyTurnUpdate("));
check("[6] the fork's Version panel shows it, for MRTT only, from the versions it lists",
      fvpBody.includes('const note = csqtt && csqttForkLine(fork) === "mrtt" ? mrttRollbackNote(Object.values(vmap).flat()) : "";'));

// [5]
const i = SSRC.indexOf("  const updateForkRun = async (fid, latest) => {"), upd = SSRC.slice(i, SSRC.indexOf("    if (fork.kind === \"wdtt\")", i));
const bi = upd.indexOf('if (csqttForkLine(fid) === "mrtt") {'), blk = bi < 0 ? "" : upd.slice(bi, upd.indexOf("\n      }\n", bi));
check("[5] Settings' Update on MRTT: the panel's MRTT update, and then it is done — no hold released (a hold keeps its node back)",
      blk.includes("api.mrttUpdate()") && !blk.includes("csqttVersion") && /\n        return;$/.test(blk), blk.slice(-300));
check("[5] …said, not followed: an «already on» answer when the panel is current, and no «updating» (a held node never moves)",
      blk.includes('toast(d.state === "current" ? T("The panel already has MRTT {v1}; there is nothing newer. Every other MRTT server moves to it at its node\'s next sync — except on a node held on another version, offline, or unable to download MRTT."')
      && !blk.includes('status: "updating"') && !blk.includes("turnUpdateTarget") && blk.includes("setTurnCheck(c => ({ ...c, [fid]: {} }));"), blk.slice(-500));
check("[5] …the words call {v1} the panel's own, not «upstream's newest» (F35), and name more than a hold as why a node lags (F34)",
      !SSRC.includes('T("MRTT is already on') && /a node held on another version, offline, or unable to download MRTT/.test(blk));
check("[5] …a refusal said and stopped there", /const r = await api\.mrttUpdate\(\);\n        if \(!r \|\| !r\.ok\) \{ toast\(srvText\(r\) \|\| T\("failed"\), "err"\); return; \}/.test(blk));

// [7]
Store.turnUpdates = [MR, C25];
Store.stats = { n1: { csqtt: [{ iface: "m1", fork: "mrtt", line: "mrtt", version: "mrtt-2.1" }] },
                n2: { csqtt: [{ iface: "c1", fork: "csqtt", line: "2.5", version: "2.5.1-2" }] } };
const mrttUpdate0 = api.mrttUpdate;
api.mrttUpdate = async () => { CALLS.push(["mrtt"]); throw new SyntaxError("Unexpected token '<', \"<html>\" is not valid JSON"); };
CALLS.length = 0;
let threw = null; try { await footAction().onClick(); } catch (x) { threw = x; }
check("[7] a row whose request throws: the run ends, and the next row is still sent",
      !threw && JSON.stringify(CALLS) === '[["mrtt"],["csqtt",{"node":"n2","iface":"c1","ver":""}]]', { threw: String(threw), CALLS });
api.mrttUpdate = mrttUpdate0;
const runSrc = TP.slice(TP.indexOf("  const run = async (list, tok) => {"), TP.indexOf("  // A version that did not stay up on the node"));
check("[7] …its words in its row as a refusal's (setDone), and the buttons free again whatever happened (finally)",
      runSrc.includes('catch (e) { err = String((e && e.message) || e) || T("failed"); }\n        setDone(d => ({ ...d, [key(r)]: err }));')
      && runSrc.includes('} finally { setBusy(""); }') && runSrc.includes("await Store.poll().catch(() => {});"), runSrc);
const wrap = SSRC.slice(SSRC.indexOf("  const updateFork = async (fid, latest) => {"), SSRC.indexOf("  // Security (panel login)"));
check("[7] Settings: a throw is said, and the row offers the update again (never «updating…» for good)",
      wrap.includes("    try { await updateForkRun(fid, latest); }\n    catch (e) {\n") && wrap.includes('toast(String((e && e.message) || e) || T("failed"), "err");')
      && wrap.includes('setTurnCheck(c => ({ ...c, [fid]: { status: "update", latest } }));'), wrap);
const run0 = SSRC.slice(SSRC.indexOf("  const updateForkRun = async (fid, latest) => {"), SSRC.indexOf("  const updateFork = async (fid, latest) => {"));
check("[7] …and a poll that fails after the requests went through is no failed update (every poll in it is caught)",
      run0.split("await Store.poll().catch(() => {});").length === 5 && !run0.includes("await Store.poll();"), run0.length);
done(MODE, MODE || "");
